#!/usr/bin/env python3
"""
Eve Brain Lab - build and save a bipolar v1-stable network (tag v1.2).

Builds the network from scratch with the UNMODIFIED core/bipolar_v1_stable.py:
  patterns = v1.bipolar_patterns(n, m, np.random.default_rng(seed), mode)   (default orthogonal/Hadamard)
  W        = v1.train_hebbian(patterns)                                      (W = P^T P / m, zero diagonal)
then runs the settle routine (v1.settle) on every stored pattern (clean) and on noisy cues
as a self-check, and saves a portable, UNcompressed numpy .npz (np.savez) plus a JSON
sidecar that a browser can load without unzipping.

npz keys:  W (n x n float64), patterns (m x n int8, +1/-1), n, m, mode, seed, version,
           format, w_sha256 (sha256 of W as float64 C-order bytes, same convention as the API
           /train hash), created (ISO time, Australia/Sydney), selfcheck_* (recall numbers).
JSON:      the same metadata plus "patterns" (rows of +1/-1) and the same weights stored exactly
           as integers: W = W_numerators / W_denominator, W_numerators = P^T P with zero
           diagonal (row-major n x n list), W_denominator = m.

Usage:
  python3 core/train_model.py                                   # 64 nodes, 8 patterns, orthogonal, seed 7
  python3 core/train_model.py --nodes 256 --patterns 20 --seed 7 --slim   # + models/bipolar_v1_stable_256n_slim.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bipolar_v1_stable as v1  # noqa: E402

VERSION = "v1.2"
FORMAT = "eve-bipolar-weights/1"


def build(n_nodes: int, n_patterns: int, seed: int = 7, mode: str = v1.DEFAULT_MODE):
    P = v1.bipolar_patterns(n_nodes, n_patterns, np.random.default_rng(seed), mode=mode)
    W = v1.train_hebbian(P)
    return P, W


def selfcheck(P, W, noise=0.15, seed=1000):
    rng = np.random.default_rng(seed)
    clean = [v1.settle(p, W, np.random.default_rng(seed + i))[0] for i, p in enumerate(P)]
    noisy = [v1.settle(v1.add_noise(p, noise, rng), W, np.random.default_rng(seed + i))[0] for i, p in enumerate(P)]
    return {"clean_exact_recall": v1.recall_score(np.array(clean), P),
            "noisy_exact_recall": v1.recall_score(np.array(noisy), P), "noise": noise, "seed": seed}


def w_sha256(W) -> str:
    return hashlib.sha256(np.ascontiguousarray(W, dtype=np.float64).tobytes()).hexdigest()


def save(P, W, out: str, seed: int, mode: str, check: dict):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    n, m = P.shape[1], P.shape[0]
    created = dt.datetime.now(dt.timezone(dt.timedelta(hours=11))).isoformat(timespec="seconds")
    meta = {"format": FORMAT, "version": VERSION, "core": "bipolar_v1_stable", "n": n, "m": m, "mode": mode,
            "seed": seed, "w_sha256": w_sha256(W), "created": created,
            "rule": "W = P^T P / m, zero diagonal; async sign settling (v1.settle)"}
    np.savez(out.with_suffix(".npz"), W=W.astype(np.float64), patterns=P.astype(np.int8),
             n=np.int64(n), m=np.int64(m), mode=np.str_(mode), seed=np.int64(seed),
             version=np.str_(VERSION), format=np.str_(FORMAT), w_sha256=np.str_(meta["w_sha256"]),
             created=np.str_(created), selfcheck_clean=np.float64(check["clean_exact_recall"]),
             selfcheck_noisy=np.float64(check["noisy_exact_recall"]))
    num = (P.T.astype(np.int64) @ P.astype(np.int64))
    np.fill_diagonal(num, 0)
    assert np.array_equal(num / m, W), "integer numerators do not reproduce W"
    js = dict(meta, selfcheck=check, patterns=P.astype(int).tolist(),
              W_denominator=m, W_numerators=num.reshape(-1).tolist())
    out.with_suffix(".json").write_text(json.dumps(js, separators=(",", ":")))
    return out.with_suffix(".npz"), out.with_suffix(".json"), meta


SLIM_FORMAT = "eve-bipolar-weights-slim/1"


def save_slim(P, W, out: str, seed: int, mode: str, meta: dict | None = None):
    """Slim JSON: integer numerators of P^T P (int8 if m <= 127, else int16), upper triangle only,
    base64; patterns bit-packed. Dequantisation W = num / m is EXACT (lossless) because v1
    computes W = (P^T P) / m and P^T P is integer-valued."""
    import base64
    n, m = P.shape[1], P.shape[0]
    num = (P.T.astype(np.int64) @ P.astype(np.int64))
    np.fill_diagonal(num, 0)
    dtype = np.int8 if m <= 127 else np.int16
    iu = np.triu_indices(n, k=1)
    tri = num[iu].astype(dtype)
    assert np.array_equal(tri.astype(np.int64), num[iu])
    bitsP = np.packbits((P > 0).astype(np.uint8), axis=None)
    md = dict(meta or {})
    md.update({"format": SLIM_FORMAT, "version": VERSION, "core": "bipolar_v1_stable", "n": n, "m": m,
               "mode": mode, "seed": seed, "w_sha256": w_sha256(W),
               "dequantisation": "W[i][j] = W[j][i] = num[k] / W_denominator for i<j (k = row-major upper-triangle index), W[i][i] = 0",
               "W_denominator": m, "numerators_dtype": np.dtype(dtype).name + " little-endian",
               "numerators_layout": "upper triangle i<j, row-major", "numerators_b64": base64.b64encode(tri.astype(np.dtype(dtype).newbyteorder("<")).tobytes()).decode(),
               "patterns_layout": "np.packbits of (P > 0), row-major, MSB first; bit 1 = +1, 0 = -1", "patterns_shape": [m, n],
               "patterns_b64": base64.b64encode(bitsP.tobytes()).decode(), "lossless": True})
    path = Path(out).with_suffix(".json")
    path.write_text(json.dumps(md, separators=(",", ":")))
    return path


def load_slim(path):
    """Inverse of save_slim -> (P float +/-1, W float64)."""
    import base64
    j = json.loads(Path(path).read_text())
    n, m = j["n"], j["m"]
    dt_ = np.dtype(j["numerators_dtype"].split()[0]).newbyteorder("<")
    tri = np.frombuffer(base64.b64decode(j["numerators_b64"]), dtype=dt_).astype(np.int64)
    num = np.zeros((n, n), dtype=np.int64)
    iu = np.triu_indices(n, k=1)
    num[iu] = tri
    num = num + num.T
    bitsP = np.unpackbits(np.frombuffer(base64.b64decode(j["patterns_b64"]), dtype=np.uint8))[: m * n]
    P = np.where(bitsP.reshape(m, n) > 0, 1.0, -1.0)
    return P, num / j["W_denominator"], j


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nodes", type=int, default=64)
    ap.add_argument("--patterns", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--mode", choices=["orthogonal", "random"], default=v1.DEFAULT_MODE)
    ap.add_argument("--noise", type=float, default=0.15, help="noise level for the self-check")
    ap.add_argument("--out", default=None, help="output path without extension (default models/bipolar_v1_stable_<n>n)")
    ap.add_argument("--slim", action="store_true", help="also write <out>_slim.json (int8 numerators, base64, lossless)")
    a = ap.parse_args(argv)
    out = a.out or str(Path(__file__).resolve().parent.parent / "models" / f"bipolar_v1_stable_{a.nodes}n")
    P, W = build(a.nodes, a.patterns, a.seed, a.mode)
    chk = selfcheck(P, W, a.noise)
    npz, js, meta = save(P, W, out, a.seed, a.mode, chk)
    res = {"npz": str(npz), "json": str(js), **meta, "selfcheck": chk}
    if a.slim:
        res["slim"] = str(save_slim(P, W, out + "_slim", a.seed, a.mode, {"created": meta["created"], "selfcheck": chk}))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
