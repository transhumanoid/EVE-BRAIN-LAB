#!/usr/bin/env python3
"""
Eve Brain Lab - nuance layer metrics (progression entry 09, tag v1.2).

Pure-numpy metrics computed from the bipolar (+1/-1) state vector while a Hopfield core
settles, plus a sweep-by-sweep wrapper around the bipolar v1-stable settle loop.

This module does NOT modify core/bipolar_v1_stable.py. It imports it and re-runs the same
update rule externally (same visiting order, same tie rule, same RNG consumption), then
cross-checks the final state, sweep count and step count against the unmodified
v1.settle() for every numpy-seeded run.

Metric definitions (see docs/reports/progression-entry-09-nuance-layer.md)
---------------------------------------------------------------------------
Snapshots ("ticks") are taken every snap_every single-node steps and always at the end of
each sweep. snap_every = n_nodes gives exactly one snapshot per sweep.

ENTROPY (primary)    windowed per-node binary entropy, in bits, range 0..1:
                     H_win(t) = (1/n) sum_i H2(p_i),  p_i = fraction of the last L snapshots
                     in which node i is +1, H2(p) = -p log2 p - (1-p) log2 (1-p),
                     L = 2 * ticks_per_sweep + 1 (about two sweeps of history, plus now).
                     0 = every node has held its value for the whole window (frozen);
                     higher = nodes still undecided / flipping.
ENTROPY (secondary)  marginal: H2(fraction of +1 nodes). Trivial: 1.0 for every balanced
                     pattern (all Hadamard rows except the all-ones row), so not primary.
                     block4: Shannon entropy of the distribution of non-overlapping 4-bit
                     blocks, divided by 4 (bits per node, 0..1) - spatial structure.
DIVERGENCE           div_cue = Hamming(cue, state) (count and fraction of n).
                     div_nearest = min_mu Hamming(state, p_mu) over stored patterns
                     (not their negations; div_nearest_signed also allows -p_mu).
AROUSAL              energy-slope signal. rate(t) = (E(t-1) - E(t)) / depth * (n / steps
                     between the two snapshots), i.e. energy drop per sweep as a fraction of
                     the well depth, depth = E(0 vector) - mean_mu E(p_mu)
                     (bipolar: E(0) = 0, so depth = -mean_mu E(p_mu) = |E at a stored pattern|).
                     arousal = 1 - exp(-max(rate, 0) / KAPPA), KAPPA = 0.25, range 0..1.
                     0 = flat (cool blue), -> 1 = steep descent (hot orange). A drop of a
                     quarter of the well depth in one sweep maps to 0.632.
                     For the bipolar core with zero-diagonal symmetric W, async updates never
                     raise E, so rate >= 0; negative rate (wandering) is flagged, not clipped,
                     in arousal_raw.
EVENTS               cue (tick 0), settling, lock (converged onto a stored pattern exactly),
                     settled (converged, not a stored pattern - spurious/mixture state),
                     max_sweeps (did not converge).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bipolar_v1_stable as v1  # noqa: E402  (imported, never modified)

KAPPA = 0.25
BLOCK = 4
NUANCE_VERSION = "v1.2"
M32 = 0xFFFFFFFF


# ----------------------------------------------------------------------------------
# Portable RNG shared with the JavaScript engine (api/eve_engine.js)
# ----------------------------------------------------------------------------------
class Mulberry32:
    """mulberry32, bit-identical to the JS implementation in api/eve_engine.js."""

    def __init__(self, seed: int):
        self.a = int(seed) & M32

    def random(self) -> float:
        self.a = (self.a + 0x6D2B79F5) & M32
        a = self.a
        t = ((a ^ (a >> 15)) * (1 | a)) & M32
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296.0

    def permutation(self, n: int) -> np.ndarray:
        """Fisher-Yates, same loop as the JS engine."""
        p = list(range(n))
        for i in range(n - 1, 0, -1):
            j = int(self.random() * (i + 1))
            p[i], p[j] = p[j], p[i]
        return np.array(p)


# ----------------------------------------------------------------------------------
# Pure metric functions
# ----------------------------------------------------------------------------------
def h2(p):
    """Binary Shannon entropy in bits (elementwise), H2(0) = H2(1) = 0."""
    p = np.clip(np.asarray(p, dtype=float), 0.0, 1.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        h = -(p * np.log2(p) + (1 - p) * np.log2(1 - p))
    return np.nan_to_num(h, nan=0.0)


def marginal_entropy(s) -> float:
    return float(h2(np.mean(np.asarray(s) > 0)))


def block_entropy(s, k: int = BLOCK) -> float:
    b = (np.asarray(s) > 0).astype(int)
    m = (b.shape[0] // k) * k
    if m == 0:
        return 0.0
    codes = b[:m].reshape(-1, k) @ (1 << np.arange(k)[::-1])
    _, counts = np.unique(codes, return_counts=True)
    q = counts / counts.sum()
    return float(-(q * np.log2(q)).sum() / k)


def windowed_entropy(window) -> float:
    """Mean per-node binary entropy over a window of states (rows)."""
    Wn = np.atleast_2d(np.asarray(window))
    return float(np.mean(h2(np.mean(Wn > 0, axis=0))))


def hamming(a, b) -> int:
    return int(np.sum(np.asarray(a) != np.asarray(b)))


def nearest_pattern(s, P):
    d = np.sum(np.asarray(P) != np.asarray(s)[None, :], axis=1)
    k = int(np.argmin(d))
    n = P.shape[1]
    return k, int(d[k]), int(min(d.min(), (n - d).min()))


def bipolar_energy(s, W) -> float:
    return float(-0.5 * s @ W @ s)


def bipolar_depth(W, P) -> float:
    """E(0) - mean_mu E(p_mu); E(0) = 0 for the bipolar energy."""
    return float(np.mean([-bipolar_energy(p, W) for p in P]))


def arousal_from_rate(rate: float) -> float:
    return float(1.0 - math.exp(-max(rate, 0.0) / KAPPA))


def bits(s) -> str:
    return "".join("1" if x > 0 else "0" for x in s)


# ----------------------------------------------------------------------------------
# Snapshot builder (shared by both cores)
# ----------------------------------------------------------------------------------
class _Recorder:
    def __init__(self, cue, P, depth, n, snap_every):
        self.cue = np.array(cue, dtype=float)
        self.P = np.asarray(P, dtype=float)
        self.depth = depth if depth > 0 else 1.0
        self.n = n
        tps = math.ceil(n / snap_every)
        self.L = 2 * tps + 1
        self.hist = []
        self.snaps = []
        self.prev_e = None
        self.prev_step = 0

    def add(self, s, energy, step, flipped, event):
        self.hist.append(s.copy())
        if len(self.hist) > self.L:
            self.hist.pop(0)
        k, dn, dns = nearest_pattern(s, self.P)
        if self.prev_e is None:
            rate = 0.0
        else:
            dsteps = max(step - self.prev_step, 1)
            rate = (self.prev_e - energy) / self.depth * (self.n / dsteps)
        dc = hamming(self.cue, s)
        snap = {
            "t": len(self.snaps), "sweep": round(step / self.n, 6), "step": int(step),
            "energy": float(energy),
            "entropy": windowed_entropy(self.hist),
            "entropy_marginal": marginal_entropy(s), "entropy_block4": block_entropy(s),
            "div_cue": dc, "div_cue_frac": dc / self.n,
            "nearest": k, "div_nearest": dn, "div_nearest_frac": dn / self.n, "div_nearest_signed": dns,
            "arousal_raw": float(rate), "arousal": arousal_from_rate(rate),
            "flipped": [int(i) for i in flipped], "bits": bits(s), "event": event,
        }
        self.snaps.append(snap)
        self.prev_e, self.prev_step = energy, step
        return snap


def _finish(rec, converged):
    last = rec.snaps[-1]
    if not converged:
        last["event"] = "max_sweeps"
    else:
        last["event"] = "lock" if last["div_nearest"] == 0 else "settled"


def trace_bipolar(cue, W, P, seed: int = 0, max_sweeps: int = 100, snap_every: int | None = None,
                  rng: str = "numpy", check: bool = True) -> dict:
    """Run the v1-stable async settle loop sweep by sweep and record nuance snapshots.

    rng="numpy": np.random.default_rng(seed).permutation(n) per sweep, exactly as v1.settle;
                 the result is cross-checked against v1.settle (check=True).
    rng="mulberry32": the portable RNG shared with the in-browser JS engine.
    """
    W = np.asarray(W, dtype=float)
    s = np.array(cue, dtype=float).copy()
    n = s.shape[0]
    snap_every = int(snap_every or n)
    g = np.random.default_rng(seed) if rng == "numpy" else Mulberry32(seed)
    rec = _Recorder(cue, P, bipolar_depth(W, P), n, snap_every)
    rec.add(s, bipolar_energy(s, W), 0, [], "cue")
    steps, sweeps, converged, pending = 0, 0, False, []
    for sweeps in range(1, max_sweeps + 1):
        changed = False
        order = g.permutation(n)
        for pos, i in enumerate(order):
            h = W[i] @ s
            new = 1.0 if h > 0 else (-1.0 if h < 0 else s[i])
            steps += 1
            if new != s[i]:
                s[i] = new
                changed = True
                pending.append(int(i))
            if (pos + 1) % snap_every == 0 or pos == n - 1:
                rec.add(s, bipolar_energy(s, W), steps, pending, "settling")
                pending = []
        if not changed:
            converged = True
            break
    _finish(rec, converged)
    if check and rng == "numpy":
        ref, rsw, rst = v1.settle(cue, W, np.random.default_rng(seed), max_sweeps=max_sweeps)
        if not (np.array_equal(ref, s) and rsw == sweeps and rst == steps):
            raise RuntimeError("nuance trace diverged from v1.settle")
    return {"settled": s, "sweeps": sweeps, "steps": steps, "converged": converged,
            "depth": rec.depth, "window": rec.L, "snap_every": snap_every, "snapshots": rec.snaps}


def trace_from_states(cue, states, energies, P, depth, steps_per_state=None) -> dict:
    """Nuance snapshots for a core that reports whole-state updates (e.g. modern Hopfield)."""
    n = len(cue)
    sp = steps_per_state or n
    rec = _Recorder(cue, P, depth, n, n)
    prev = np.array(states[0], dtype=float)
    for k, (st, e) in enumerate(zip(states, energies)):
        st = np.array(st, dtype=float)
        flipped = [] if k == 0 else np.nonzero(st != prev)[0].tolist()
        rec.add(st, float(e), k * sp, flipped, "cue" if k == 0 else "settling")
        prev = st
    return {"depth": rec.depth, "window": rec.L, "snap_every": sp, "snapshots": rec.snaps}


def summarise(snaps) -> dict:
    a = [x["arousal"] for x in snaps[1:]] or [0.0]
    return {"ticks": len(snaps), "peak_arousal": max(a), "peak_entropy": max(x["entropy"] for x in snaps),
            "final_entropy": snaps[-1]["entropy"], "cue_div_nearest": snaps[0]["div_nearest"],
            "final_div_nearest": snaps[-1]["div_nearest"], "final_div_cue": snaps[-1]["div_cue"],
            "event": snaps[-1]["event"]}


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    P = v1.bipolar_patterns(64, 8, rng, mode="orthogonal")
    W = v1.train_hebbian(P)
    cue = v1.add_noise(P[2], 0.15, np.random.default_rng(1))
    tr = trace_bipolar(cue, W, P, seed=0, snap_every=8)
    for x in tr["snapshots"]:
        print(f"t={x['t']:3d} sweep={x['sweep']:.3f} E={x['energy']:9.3f} H={x['entropy']:.3f} "
              f"dcue={x['div_cue']:3d} dnear={x['div_nearest']:3d} A={x['arousal']:.3f} {x['event']}")
