"""
Eve Brain Lab integration API (FastAPI).

Serves one Hopfield core per process, chosen by the EVE_CORE environment variable:
  EVE_CORE=bipolar  (default) -> core/bipolar_v1_stable.py   (tag v1-stable)
  EVE_CORE=modern             -> core/modern_hopfield.py     (Ramsauer et al. 2020)

Routes
  GET  /health     status, core name, whether a memory is trained, shapes
  POST /train      store patterns (given explicitly, or generated from n_nodes/n_patterns/seed);
                   returns sha256 of the weight/memory bytes, shapes, core, and the patterns
  POST /recall     settle a cue; returns settled pattern, sweeps, steps, energy trace,
                   matched pattern index/overlap, and per-step states for animation
  POST /noisy_cue  helper: pattern k with X% of bits flipped
  POST /evaluate   clean vs noisy exact recall over all stored patterns
  POST /recall_trace  (v1.2, additive) settle a cue and return per-tick nuance snapshots
                   (energy, entropy, divergence, arousal, flipped nodes, state bits) from
                   core/nuance.py; /recall is unchanged. Interesting runs are appended to the
                   capture journal (core/capture.py -> capture_journal/, git-ignored)
  GET  /version       (v1.2) {"version": tag, "w_sha256": hash of the loaded weights or null}
  GET  /journal       (v1.2) most recent capture-journal entries (?limit=20)
  GET  /journal/novel (v1.2) most recent NOVEL entries (?limit=20)

Run locally:  EVE_CORE=bipolar uvicorn api.server:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import hashlib
import os
import sys
import threading
from pathlib import Path
from typing import List, Literal, Optional

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core"))
import bipolar_v1_stable as v1  # noqa: E402
import modern_hopfield as mh  # noqa: E402
import nuance  # noqa: E402  (v1.2 nuance layer; imports v1, never modifies it)
import capture  # noqa: E402  (v1.2 capture journal)

CORE = os.environ.get("EVE_CORE", "bipolar").strip().lower()
if CORE not in ("bipolar", "modern"):
    raise RuntimeError(f"EVE_CORE must be 'bipolar' or 'modern', got {CORE!r}")
VERSION = "v1.2"
MAX_NODES = 1024
MAX_PATTERNS = 4096

app = FastAPI(title="Eve Brain Lab Hopfield API", version=VERSION)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_lock = threading.Lock()
_journal = capture.CaptureJournal()
_state: dict = {"P": None, "memory": None, "hash": None}


# ----------------------------------------------------------------------------------
# Core adapters
# ----------------------------------------------------------------------------------
def _train(P: np.ndarray, beta: float):
    if CORE == "bipolar":
        W = v1.train_hebbian(P)
        return W, np.ascontiguousarray(W, dtype=np.float64).tobytes()
    mem = mh.train_hebbian(P, beta=beta)
    blob = np.ascontiguousarray(mem["X"], dtype=np.float64).tobytes() + np.float64(mem["beta"]).tobytes()
    return mem, blob


def _bipolar_energy(s, W):
    return float(-0.5 * s @ W @ s)


def _bipolar_trace(x, W, seed, max_sweeps):
    """Same algorithm and RNG consumption as v1.settle, recording every flip."""
    rng = np.random.default_rng(seed)
    s = np.array(x, dtype=float).copy()
    n = s.shape[0]
    flips, energies, snaps = [], [_bipolar_energy(s, W)], [s.astype(int).tolist()]
    steps, sweeps = 0, 0
    for sweeps in range(1, max_sweeps + 1):
        changed = False
        for i in rng.permutation(n):
            h = W[i] @ s
            new = 1.0 if h > 0 else (-1.0 if h < 0 else s[i])
            steps += 1
            if new != s[i]:
                s[i] = new
                changed = True
                flips.append([int(i), int(new), steps])
                energies.append(_bipolar_energy(s, W))
        snaps.append(s.astype(int).tolist())
        if not changed:
            break
    # cross-check against the unmodified v1 core with the same seed
    ref, ref_sweeps, ref_steps = v1.settle(x, W, np.random.default_rng(seed), max_sweeps=max_sweeps)
    if not (np.array_equal(ref, s) and ref_sweeps == sweeps and ref_steps == steps):
        raise RuntimeError("trace diverged from v1.settle")
    return s, sweeps, steps, flips, energies, snaps


def _settle_with_trace(cue, seed, max_sweeps):
    mem = _state["memory"]
    if CORE == "bipolar":
        s, sweeps, steps, flips, energies, snaps = _bipolar_trace(cue, mem, seed, max_sweeps)
        unit = "energy after each single-node flip (index 0 = cue): E = -1/2 s^T W s"
        return s, sweeps, steps, flips, energies, snaps, unit
    s, sweeps, steps, tr = mh.settle(cue, mem, np.random.default_rng(seed), max_sweeps=max_sweeps, return_trace=True)
    snaps = [st.astype(int).tolist() for st in tr["states"]]
    flips = []
    for k in range(1, len(tr["states"])):
        changed = np.nonzero(tr["states"][k] != tr["states"][k - 1])[0]
        flips += [[int(i), int(tr["states"][k][i]), k * len(cue)] for i in changed]
    unit = "energy after each softmax update (index 0 = cue): E = -lse(beta, X^T xi) + 1/2 xi^T xi + const"
    return s, sweeps, steps, flips, [float(e) for e in tr["energy"]], snaps, unit


def _settle_plain(cue, seed, max_sweeps=100):
    mem = _state["memory"]
    if CORE == "bipolar":
        return v1.settle(cue, mem, np.random.default_rng(seed), max_sweeps=max_sweeps)
    return mh.settle(cue, mem, np.random.default_rng(seed), max_sweeps=max_sweeps)


def _require_trained():
    if _state["P"] is None:
        raise HTTPException(status_code=409, detail="not trained: POST /train first")
    return _state["P"]


def _bipolar_vec(v: List[float], n: int, what: str) -> np.ndarray:
    a = np.asarray(v, dtype=float)
    if a.shape != (n,) or not np.all(np.isin(a, (-1.0, 1.0))):
        raise HTTPException(status_code=422, detail=f"{what} must be a list of {n} values, each +1 or -1")
    return a


# ----------------------------------------------------------------------------------
# Schemas
# ----------------------------------------------------------------------------------
class TrainRequest(BaseModel):
    patterns: Optional[List[List[int]]] = Field(None, description="explicit +1/-1 patterns (rows)")
    n_nodes: Optional[int] = Field(None, ge=2, le=MAX_NODES)
    n_patterns: Optional[int] = Field(None, ge=1, le=MAX_PATTERNS)
    seed: int = 0
    mode: Literal["random", "orthogonal"] = "random"
    beta: float = Field(mh.DEFAULT_BETA, gt=0, description="modern core only")


class RecallRequest(BaseModel):
    cue: List[int]
    seed: int = 0
    max_sweeps: int = Field(100, ge=1, le=1000)
    include_states: bool = True


class RecallTraceRequest(BaseModel):
    cue: List[int]
    seed: int = 0
    max_sweeps: int = Field(100, ge=1, le=1000)
    snap_every: Optional[int] = Field(None, ge=1, le=MAX_NODES, description="steps per snapshot (default: one per sweep); bipolar only")
    capture: bool = Field(True, description="append to the capture journal if the run is interesting")


class NoisyCueRequest(BaseModel):
    k: int = Field(0, ge=0)
    noise: float = Field(0.15, ge=0, le=1)
    seed: int = 0


class EvaluateRequest(BaseModel):
    noise: float = Field(0.15, ge=0, le=1)
    seed: int = 0
    max_cues: int = Field(256, ge=1, le=MAX_PATTERNS)


# ----------------------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------------------
@app.get("/health")
def health():
    P = _state["P"]
    return {"status": "ok", "core": CORE, "version": VERSION, "trained": P is not None,
            "n_nodes": None if P is None else int(P.shape[1]),
            "n_patterns": None if P is None else int(P.shape[0]),
            "hash": _state["hash"]}


@app.post("/train")
def train(req: TrainRequest):
    if req.patterns is not None:
        P = np.asarray(req.patterns, dtype=float)
        if P.ndim != 2 or P.shape[0] < 1 or P.shape[1] < 2 or not np.all(np.isin(P, (-1.0, 1.0))):
            raise HTTPException(status_code=422, detail="patterns must be a non-empty 2-D list of +1/-1 values")
        if P.shape[1] > MAX_NODES or P.shape[0] > MAX_PATTERNS:
            raise HTTPException(status_code=422, detail="too many nodes or patterns")
    else:
        if req.n_nodes is None or req.n_patterns is None:
            raise HTTPException(status_code=422, detail="give patterns, or n_nodes and n_patterns")
        try:
            P = v1.bipolar_patterns(req.n_nodes, req.n_patterns, np.random.default_rng(req.seed), mode=req.mode)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
    memory, blob = _train(P, req.beta)
    digest = hashlib.sha256(blob).hexdigest()
    with _lock:
        _state.update(P=P, memory=memory, hash=digest)
    if CORE == "bipolar":
        shapes = {"patterns": list(P.shape), "W": list(memory.shape)}
        hashed = "W as float64, C order"
    else:
        shapes = {"patterns": list(P.shape), "X": list(memory["X"].shape)}
        hashed = "X as float64, C order, followed by beta as float64"
    return {"core": CORE, "sha256": digest, "hashed": hashed, "shapes": shapes,
            "beta": None if CORE == "bipolar" else memory["beta"],
            "patterns": P.astype(int).tolist()}


@app.post("/recall")
def recall(req: RecallRequest):
    P = _require_trained()
    cue = _bipolar_vec(req.cue, P.shape[1], "cue")
    s, sweeps, steps, flips, energies, snaps, unit = _settle_with_trace(cue, req.seed, req.max_sweeps)
    ov = P @ s / P.shape[1]
    k = int(np.argmax(ov))
    out = {"core": CORE, "settled": s.astype(int).tolist(), "sweeps": int(sweeps), "steps": int(steps),
           "energy_trace": energies, "final_energy": energies[-1], "energy_definition": unit,
           "matched_index": k, "matched_overlap": float(ov[k]), "exact": bool(ov[k] == 1.0),
           "converged": bool(sweeps < req.max_sweeps)}
    if req.include_states:
        out["flips"] = flips
        out["sweep_states"] = snaps
    return out


@app.post("/noisy_cue")
def noisy_cue(req: NoisyCueRequest):
    P = _require_trained()
    if req.k >= P.shape[0]:
        raise HTTPException(status_code=422, detail=f"k must be < {P.shape[0]}")
    cue = v1.add_noise(P[req.k], req.noise, np.random.default_rng(req.seed))
    return {"k": req.k, "noise": req.noise, "flipped": int(np.sum(cue != P[req.k])),
            "cue": cue.astype(int).tolist()}


@app.post("/evaluate")
def evaluate(req: EvaluateRequest):
    P = _require_trained()
    rng = np.random.default_rng(req.seed)
    idx = np.arange(P.shape[0])
    if len(idx) > req.max_cues:
        idx = np.sort(rng.choice(len(idx), req.max_cues, replace=False))
    res = {}
    for kind, nz in (("clean", 0.0), ("noisy", req.noise)):
        finals, sweeps = [], []
        for j, i in enumerate(idx):
            cue = P[i].copy() if nz == 0 else v1.add_noise(P[i], nz, rng)
            s, sw, _ = _settle_plain(cue, req.seed + j)
            finals.append(s); sweeps.append(sw)
        F, T = np.array(finals), P[idx]
        res[kind] = {"exact_recall": v1.recall_score(F, T), "mean_overlap": v1.mean_overlap(F, T),
                     "mean_sweeps": float(np.mean(sweeps))}
    return {"core": CORE, "noise": req.noise, "cues": int(len(idx)), **res}


@app.post("/recall_trace")
def recall_trace(req: RecallTraceRequest):
    """v1.2 nuance layer: per-tick snapshots for the radar orb and timeline scrubber."""
    import time
    P = _require_trained()
    cue = _bipolar_vec(req.cue, P.shape[1], "cue")
    mem = _state["memory"]
    if CORE == "bipolar":
        tr = nuance.trace_bipolar(cue, mem, P, seed=req.seed, max_sweeps=req.max_sweeps, snap_every=req.snap_every)
        s, sweeps, steps, converged = tr["settled"], tr["sweeps"], tr["steps"], tr["converged"]
        unit = "E = -1/2 s^T W s, sampled every snap_every single-node steps and at the end of each sweep"
    else:
        s, sweeps, steps, raw = mh.settle(cue, mem, np.random.default_rng(req.seed), max_sweeps=req.max_sweeps, return_trace=True)
        depth = mh.energy(np.zeros(P.shape[1]), mem) - float(np.mean([mh.energy(p, mem) for p in P]))
        tr = nuance.trace_from_states(cue, raw["states"], raw["energy"], P, depth)
        n_last = tr["snapshots"][-1]
        n_last["event"] = ("lock" if n_last["div_nearest"] == 0 else "settled") if sweeps < req.max_sweeps else "max_sweeps"
        converged = sweeps < req.max_sweeps
        unit = "E = -lse(beta, X^T xi) + 1/2 xi^T xi + const, one snapshot per softmax update"
    ov = P @ s / P.shape[1]
    k = int(np.argmax(ov))
    entry = None
    if req.capture:
        entry = _journal.record(tr["snapshots"], {"source": "api", "core": CORE, "version": VERSION, "m": int(P.shape[0]),
                                                  "sweeps": int(sweeps), "matched_index": k, "matched_overlap": float(ov[k])})
    return {"core": CORE, "version": VERSION, "ts": int(time.time() * 1000), "capture": entry,
            "settled": s.astype(int).tolist(), "sweeps": int(sweeps), "steps": int(steps),
            "converged": bool(converged), "matched_index": k, "matched_overlap": float(ov[k]),
            "exact": bool(ov[k] == 1.0), "energy_definition": unit,
            "depth": tr["depth"], "entropy_window": tr["window"], "snap_every": tr["snap_every"],
            "kappa": nuance.KAPPA, "summary": nuance.summarise(tr["snapshots"]),
            "snapshots": tr["snapshots"]}


@app.get("/version")
def version():
    return {"version": VERSION, "core": CORE, "w_sha256": _state["hash"]}


@app.get("/journal")
def journal(limit: int = 20):
    limit = max(1, min(limit, 500))
    return {"version": VERSION, "config": vars(_journal.cfg),
            "entries": _journal.recent(limit)}


@app.get("/journal/novel")
def journal_novel(limit: int = 20):
    limit = max(1, min(limit, 500))
    return {"version": VERSION, "novel_frac": _journal.cfg.novel_frac, "entries": _journal.recent(limit, novel_only=True)}
