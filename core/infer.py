#!/usr/bin/env python3
"""
Eve Brain Lab - standalone inference on a saved bipolar v1-stable network (tag v1.2).

Loads an .npz written by core/train_model.py (np.savez, uncompressed) and exposes:
  load(path)                          -> model dict {W, patterns, n, m, mode, seed, version, ...}
  train(patterns=None, n_nodes=None, n_patterns=None, seed=7, mode="orthogonal", save=None)
                                      -> model dict (W = P^T P / m via the v1 core; cheap, explicit)
  recall(cue, model=None, seed=0, rng="numpy", max_sweeps=100, trace=False)
                                      -> {settled, sweeps, steps, converged, matched_index,
                                          matched_overlap, exact, final_energy, [snapshots]}
  noisy_cue(k, noise=0.15, model=None, seed=0) -> +1/-1 list
Nothing is loaded or computed at import time; the default model
(models/bipolar_v1_stable_64n.npz) is loaded lazily on the first call that needs it.

rng="numpy" settles exactly like v1.settle (np.random.default_rng(seed));
rng="mulberry32" uses the portable RNG shared with the in-browser JS engine, so the
browser and Python produce the same visiting order for the same seed.

CLI:
  python3 core/infer.py info
  python3 core/infer.py noisy --k 3 --noise 0.15 --seed 1
  python3 core/infer.py recall --k 3 --noise 0.15 --seed 1 --settle-seed 0
  python3 core/infer.py recall --cue "+-+-..." --rng mulberry32 --fields integer   # browser-identical
  python3 core/infer.py --model models/bipolar_v1_stable_256n_slim.json recall --k 5 --noise 0.2
  python3 core/infer.py train --nodes 64 --patterns 8 --seed 7 --save /tmp/my_model
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
DEFAULT_MODEL = _HERE.parent / "models" / "bipolar_v1_stable_64n.npz"
_cache: dict = {}


def _v1():
    sys.path.insert(0, str(_HERE))
    import bipolar_v1_stable as v1
    return v1


def load(path=None) -> dict:
    """Load a model: .npz (train_model.py) or *_slim.json / full .json sidecar."""
    path = str(path or DEFAULT_MODEL)
    if path.endswith(".json") and path not in _cache:
        sys.path.insert(0, str(_HERE))
        import train_model as tm
        j = json.loads(Path(path).read_text())
        if j.get("format") == tm.SLIM_FORMAT:
            P, W, j = tm.load_slim(path)
        else:
            P = np.asarray(j["patterns"], dtype=float)
            W = np.asarray(j["W_numerators"], dtype=float).reshape(j["n"], j["n"]) / j["W_denominator"]
        _cache[path] = {"W": W, "patterns": P, "path": path,
                        **{k: j[k] for k in ("n", "m", "seed", "mode", "version", "format", "w_sha256", "created") if k in j}}
    if path not in _cache:
        with np.load(path, allow_pickle=False) as z:
            m = {k: z[k] for k in z.files}
        model = {"W": m["W"].astype(float), "patterns": m["patterns"].astype(float),
                 "path": path}
        for k in ("n", "m", "seed", "mode", "version", "format", "w_sha256", "created"):
            if k in m:
                model[k] = m[k].item()
        _cache[path] = model
    return _cache[path]


def train(patterns=None, n_nodes=None, n_patterns=None, seed=7, mode="orthogonal", save=None) -> dict:
    v1 = _v1()
    if patterns is None:
        if n_nodes is None or n_patterns is None:
            raise ValueError("give patterns, or n_nodes and n_patterns")
        P = v1.bipolar_patterns(n_nodes, n_patterns, np.random.default_rng(seed), mode=mode)
    else:
        P = np.asarray(patterns, dtype=float)
    W = v1.train_hebbian(P)
    model = {"W": W, "patterns": P, "n": int(P.shape[1]), "m": int(P.shape[0]), "seed": seed, "mode": mode}
    if save:
        import train_model as tm  # noqa: E402  (same folder)
        tm.save(P, W, save, seed, mode, tm.selfcheck(P, W))
    return model


def _model(model):
    if model is None:
        return load()
    if isinstance(model, (str, Path)):
        return load(model)
    return model


def _parse_cue(cue, n):
    if isinstance(cue, str):
        s = cue.strip()
        toks = s.replace(",", " ").split() if (" " in s or "," in s) else list(s)
        cue = [1 if t in ("+", "1", "+1") else -1 for t in toks if t]
    a = np.asarray(cue, dtype=float)
    if a.shape != (n,) or not np.all(np.isin(a, (-1.0, 1.0))):
        raise ValueError(f"cue must have {n} entries of +1/-1")
    return a


def noisy_cue(k, noise=0.15, model=None, seed=0):
    md = _model(model)
    return _v1().add_noise(md["patterns"][k], noise, np.random.default_rng(seed)).astype(int).tolist()


def recall(cue, model=None, seed=0, rng="numpy", max_sweeps=100, trace=False, snap_every=None,
           fields="float") -> dict:
    """fields="float": v1's float W (faithful to v1.settle). fields="integer": exact integer
    numerators m*W, so ties (field exactly 0) are detected exactly, as in the JS engine. The two
    differ only when float rounding turns a true tie into a tiny nonzero field (m not a power of 2)."""
    md = _model(model)
    W, P = md["W"], md["patterns"]
    scale = 1.0
    if fields == "integer":
        scale = float(P.shape[0])
        W = np.rint(W * scale)
    x = _parse_cue(cue, P.shape[1])
    sys.path.insert(0, str(_HERE))
    import nuance
    tr = nuance.trace_bipolar(x, W, P, seed=seed, max_sweeps=max_sweeps, snap_every=snap_every, rng=rng,
                              check=(fields == "float"))
    if scale != 1.0:
        for sn in tr["snapshots"]:
            sn["energy"] /= scale
    s = tr["settled"]
    ov = P @ s / P.shape[1]
    k = int(np.argmax(ov))
    out = {"settled": s.astype(int).tolist(), "sweeps": tr["sweeps"], "steps": tr["steps"],
           "converged": tr["converged"], "matched_index": k, "matched_overlap": float(ov[k]),
           "exact": bool(ov[k] == 1.0), "final_energy": tr["snapshots"][-1]["energy"], "rng": rng, "fields": fields,
           "summary": nuance.summarise(tr["snapshots"])}
    if trace:
        out["snapshots"] = tr["snapshots"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Eve Brain Lab bipolar inference")
    ap.add_argument("--model", default=None, help="path to .npz (default models/bipolar_v1_stable_64n.npz)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info")
    t = sub.add_parser("train")
    t.add_argument("--nodes", type=int, default=64); t.add_argument("--patterns", type=int, default=8)
    t.add_argument("--seed", type=int, default=7); t.add_argument("--mode", default="orthogonal")
    t.add_argument("--save", default=None)
    nz = sub.add_parser("noisy")
    nz.add_argument("--k", type=int, default=0); nz.add_argument("--noise", type=float, default=0.15)
    nz.add_argument("--seed", type=int, default=0)
    r = sub.add_parser("recall")
    r.add_argument("--cue", default=None, help="+/- string or 1/-1 list; default: noisy pattern k")
    r.add_argument("--k", type=int, default=0); r.add_argument("--noise", type=float, default=0.15)
    r.add_argument("--seed", type=int, default=0, help="noise seed")
    r.add_argument("--settle-seed", type=int, default=0)
    r.add_argument("--rng", choices=["numpy", "mulberry32"], default="numpy")
    r.add_argument("--fields", choices=["float", "integer"], default="float")
    r.add_argument("--trace", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "info":
        md = load(a.model)
        print(json.dumps({k: v for k, v in md.items() if k not in ("W", "patterns")}, indent=1))
    elif a.cmd == "train":
        md = train(n_nodes=a.nodes, n_patterns=a.patterns, seed=a.seed, mode=a.mode, save=a.save)
        print(json.dumps({"n": md["n"], "m": md["m"], "seed": md["seed"], "mode": md["mode"], "saved": a.save}))
    elif a.cmd == "noisy":
        print("".join("+" if v > 0 else "-" for v in noisy_cue(a.k, a.noise, a.model, a.seed)))
    else:
        cue = a.cue if a.cue else noisy_cue(a.k, a.noise, a.model, a.seed)
        res = recall(cue, a.model, seed=a.settle_seed, rng=a.rng, trace=a.trace, fields=a.fields)
        res["settled"] = "".join("+" if v > 0 else "-" for v in res["settled"])
        print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
