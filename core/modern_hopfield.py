#!/usr/bin/env python3
"""
Eve Brain Lab - modern (dense / continuous) Hopfield core.

Sibling of core/bipolar_v1_stable.py (which is NOT modified). Implements the modern
Hopfield network of Ramsauer et al. 2020, "Hopfield Networks is All You Need":

  energy     E(xi) = -lse(beta, X^T xi) + 1/2 xi^T xi + beta^-1 log M + 1/2 M_max^2
             lse(beta, z) = beta^-1 * log(sum_i exp(beta * z_i))
  retrieval  xi_new = X softmax(beta X^T xi)

Here X has the M stored patterns as columns (n_nodes x M). In code the patterns are kept as
rows (P, shape M x n_nodes, the same layout as v1-stable), so X^T xi == P @ xi and
X softmax(.) == P.T @ softmax(.). M_max is the largest pattern norm (sqrt(n_nodes) for
bipolar patterns); the two constant terms only shift E and keep it >= 0.

Swappable interface (same names and argument order as v1-stable):
  bipolar_patterns(...)            re-exported from bipolar_v1_stable (imported, not copied)
  train_hebbian(P, beta=...)       returns the stored MEMORY, not a weight matrix:
                                   {"X": P (M x n_nodes float array), "beta": beta}.
                                   There is no W in a modern Hopfield net; the memory is the
                                   pattern matrix itself plus the inverse temperature beta.
  settle(x, memory, rng, max_sweeps=100)
                                   same call order and return convention as v1-stable:
                                   returns (final_state, sweeps_run, steps_run).
                                   final_state is sign-binarised (+1/-1) for bipolar
                                   comparison (a zero component keeps the cue's sign).
                                   SWEEP = one softmax retrieval update (updates all nodes
                                   at once). STEPS = sweeps * n_nodes, i.e. node updates, so
                                   the count is comparable with v1's single-node steps.
                                   Stops after the first update that changes neither the sign
                                   state nor the continuous state by more than tol.
                                   rng is accepted for interface compatibility; retrieval is
                                   deterministic. Pass return_trace=True to also get
                                   {"energy": [...], "states": [...]} (one entry per sweep,
                                   index 0 = the cue).
  recall_score(final, targets)     identical definition to v1 (fraction recovered exactly);
                                   re-exported from v1.

Default beta = 1.0 on raw +/-1 dot products (X^T xi ranges over [-n, n]). See the
capacity notes printed by the CLI and docs/reports/progression-entry-08-integration-layer.md.

CLI:
  python3 core/modern_hopfield.py capacity [--trials T] [--noise 0.15] [--json f] [--chart f]
  python3 core/modern_hopfield.py compare --n-nodes 64 --n-patterns 12 [--trials T]
  python3 core/modern_hopfield.py beta-sweep
  python3 core/modern_hopfield.py demo
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

try:  # works as core.modern_hopfield and as a plain script in core/
    from core import bipolar_v1_stable as v1
except ImportError:  # pragma: no cover
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bipolar_v1_stable as v1

bipolar_patterns = v1.bipolar_patterns
recall_score = v1.recall_score
mean_overlap = v1.mean_overlap
add_noise = v1.add_noise

DEFAULT_BETA = 1.0


# ----------------------------------------------------------------------------------
# Core
# ----------------------------------------------------------------------------------
def train_hebbian(P: np.ndarray, beta: float = DEFAULT_BETA) -> dict:
    """Store the patterns. Returns memory = {"X": P (M x n_nodes), "beta": beta}.

    Signature-compatible with v1.train_hebbian(P); "training" a modern Hopfield net is just
    storing the patterns (one-shot), so the memory is the pattern matrix plus beta.
    """
    X = np.array(P, dtype=float)
    if X.ndim != 2:
        raise ValueError("patterns must be a 2-D array (n_patterns x n_nodes)")
    return {"X": X, "beta": float(beta)}


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def lse(beta: float, z: np.ndarray) -> float:
    m = float(np.max(z))
    return m + math.log(float(np.sum(np.exp(beta * (z - m))))) / beta


def energy(xi: np.ndarray, memory: dict) -> float:
    """E = -lse(beta, X^T xi) + 1/2 xi^T xi + beta^-1 log M + 1/2 M_max^2."""
    X, beta = memory["X"], memory["beta"]
    m_max = float(np.max(np.linalg.norm(X, axis=1)))
    return (-lse(beta, X @ xi) + 0.5 * float(xi @ xi)
            + math.log(X.shape[0]) / beta + 0.5 * m_max ** 2)


def retrieve(xi: np.ndarray, memory: dict) -> np.ndarray:
    """One update: xi_new = X softmax(beta X^T xi)."""
    X, beta = memory["X"], memory["beta"]
    return X.T @ _softmax(beta * (X @ xi))


def _sign(v: np.ndarray, fallback: np.ndarray) -> np.ndarray:
    return np.where(v > 0, 1.0, np.where(v < 0, -1.0, fallback))


def settle(x: np.ndarray, memory: dict, rng: np.random.Generator | None = None,
           max_sweeps: int = 100, tol: float = 1e-3, return_trace: bool = False):
    """Softmax retrieval to a fixed point; see the module docstring for conventions."""
    cue = np.array(x, dtype=float)
    n = cue.shape[0]
    xi = cue.copy()
    s = _sign(xi, cue)
    trace = {"energy": [energy(xi, memory)], "states": [s.copy()]}
    sweeps = 0
    for sweeps in range(1, max_sweeps + 1):
        new = retrieve(xi, memory)
        s_new = _sign(new, cue)
        done = np.array_equal(s_new, s) and float(np.max(np.abs(new - xi))) < tol
        xi, s = new, s_new
        trace["energy"].append(energy(xi, memory))
        trace["states"].append(s.copy())
        if done:
            break
    out = (s, sweeps, sweeps * n)
    return out + (trace,) if return_trace else out


# ----------------------------------------------------------------------------------
# Evaluation helpers (shared by the capacity test and the comparison harness)
# ----------------------------------------------------------------------------------
def run_both(n_nodes, n_patterns, noise, seed, beta=DEFAULT_BETA, max_cues=None,
             max_sweeps=100, noise_model="fixed"):
    """Run v1-stable and modern Hopfield on the SAME random pattern set and the SAME cues."""
    rng = np.random.default_rng(seed)
    P = bipolar_patterns(n_nodes, n_patterns, rng, mode="random")
    idx = np.arange(n_patterns)
    if max_cues is not None and n_patterns > max_cues:
        idx = np.sort(rng.choice(n_patterns, max_cues, replace=False))
    cues = [P[i].copy() if noise == 0 else add_noise(P[i], noise, rng, noise_model) for i in idx]
    W = v1.train_hebbian(P)
    mem = train_hebbian(P, beta=beta)
    out = {}
    for name in ("bipolar", "modern"):
        crng = np.random.default_rng(seed + 7)
        finals, sweeps = [], []
        for c in cues:
            if name == "bipolar":
                s, sw, _ = v1.settle(c, W, crng, max_sweeps=max_sweeps)
            else:
                s, sw, _ = settle(c, mem, crng, max_sweeps=max_sweeps)
            finals.append(s); sweeps.append(sw)
        F, T = np.array(finals), P[idx]
        out[name] = dict(exact=recall_score(F, T), overlap=mean_overlap(F, T),
                         sweeps_mean=float(np.mean(sweeps)), sweeps_max=int(np.max(sweeps)))
    out["cues"] = int(len(idx))
    return out


def sweep_counts(n_nodes):
    base = {64: [4, 8, 9, 12, 16, 24, 32, 48, 64, 96, 128],
            256: [8, 16, 32, 35, 48, 64, 96, 128, 192, 256, 384, 512]}
    return base.get(n_nodes, sorted({max(2, int(f * n_nodes)) for f in
                                     (0.0625, 0.138, 0.25, 0.5, 1.0, 1.5, 2.0)}))


def capacity_test(trials=10, noise=0.15, beta=DEFAULT_BETA, base_seed=2000, max_cues=32,
                  sizes=(64, 256), progress=True, counts=None):
    rows = []
    for n in sizes:
        for M in (counts or sweep_counts(n)):
            agg = {(c, k): [] for c in ("bipolar", "modern") for k in ("clean", "noisy")}
            sw = {c: [] for c in ("bipolar", "modern")}
            cues = 0
            for t in range(trials):
                seed = base_seed + 1000 * n + 10 * M + t
                for k, nz in (("clean", 0.0), ("noisy", noise)):
                    r = run_both(n, M, nz, seed, beta=beta, max_cues=max_cues)
                    for c in ("bipolar", "modern"):
                        agg[(c, k)].append(r[c]["exact"])
                        if k == "noisy":
                            sw[c].append(r[c]["sweeps_mean"])
                    cues = r["cues"]
            row = dict(n_nodes=n, n_patterns=M, load=M / n, trials=trials, cues_per_trial=cues,
                       noise=noise, beta=beta)
            for (c, k), v in agg.items():
                row[f"{c}_{k}"] = float(np.mean(v))
            for c in sw:
                row[f"{c}_noisy_sweeps"] = float(np.mean(sw[c]))
            rows.append(row)
            if progress:
                print(f"  n={n:<4} M={M:<4} load={M/n:5.3f}  bipolar clean {row['bipolar_clean']:.3f} "
                      f"noisy {row['bipolar_noisy']:.3f} | modern clean {row['modern_clean']:.3f} "
                      f"noisy {row['modern_noisy']:.3f}", flush=True)
    return rows


def capacity_chart(rows, path):
    import matplotlib  # lazy: the core needs numpy only
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sizes = sorted({r["n_nodes"] for r in rows})
    fig, axes = plt.subplots(1, len(sizes), figsize=(6.2 * len(sizes), 4.8), dpi=150)
    axes = np.atleast_1d(axes)
    for ax, n in zip(axes, sizes):
        rr = [r for r in rows if r["n_nodes"] == n]
        M = [r["n_patterns"] for r in rr]
        for key, col, ls, mk, lab in [("bipolar_clean", "#e08a2e", "-", "o", "bipolar v1-stable, clean"),
                                      ("bipolar_noisy", "#e08a2e", "--", "s", "bipolar v1-stable, noisy"),
                                      ("modern_clean", "#2f6fb5", "-", "o", "modern Hopfield, clean"),
                                      ("modern_noisy", "#7fb3ff", ":", "s", "modern Hopfield, noisy")]:
            ax.plot(M, [r[key] for r in rr], ls=ls, color=col, marker=mk, ms=4 if mk == "o" else 6,
                    mfc="none" if mk == "s" else col, lw=2, label=lab)
        ax.axvline(0.138 * n, color="#777", lw=1)
        ax.text(0.138 * n * 1.06, 0.55, f"classical\n0.138n = {0.138 * n:.1f}", color="#555", fontsize=8)
        ax.set_xscale("log", base=2)
        near = {m for m in M if any(o != m and o < m < o * 1.2 for o in M)}
        ax.set_xticks(M); ax.set_xticklabels(["" if m in near else str(m) for m in M], fontsize=7)
        ax.set_ylim(-0.03, 1.05)
        ax.set_xlabel("stored random bipolar patterns (log scale)")
        ax.set_ylabel("exact recall (fraction of cues recovered exactly)")
        ax.set_title(f"{n} nodes")
        ax.grid(alpha=0.25)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    r0 = rows[0]
    axes[-1].legend(fontsize=8, frameon=False, loc="center right")
    fig.suptitle(f"Capacity: bipolar v1-stable vs modern Hopfield (beta = {r0['beta']:g}); "
                 f"noisy = {int(round(r0['noise'] * 100))}% of bits flipped; "
                 f"{r0['trials']} trials per point, identical pattern sets for both cores", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Modern Hopfield core: capacity test and comparison with v1-stable")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capacity", help="capacity sweep at 64 and 256 nodes, both cores")
    c.add_argument("--trials", type=int, default=10)
    c.add_argument("--noise", type=float, default=0.15)
    c.add_argument("--beta", type=float, default=DEFAULT_BETA)
    c.add_argument("--seed", type=int, default=2000)
    c.add_argument("--max-cues", type=int, default=32, help="cues evaluated per trial (random subset when M is larger)")
    c.add_argument("--sizes", default="64,256")
    c.add_argument("--counts", default=None, help="comma-separated pattern counts (overrides the default sweep)")
    c.add_argument("--json"); c.add_argument("--chart")
    k = sub.add_parser("compare", help="both cores on identical random pattern sets")
    k.add_argument("--n-nodes", type=int, default=64)
    k.add_argument("--n-patterns", type=int, default=12)
    k.add_argument("--noise", type=float, default=0.15)
    k.add_argument("--trials", type=int, default=20)
    k.add_argument("--beta", type=float, default=DEFAULT_BETA)
    k.add_argument("--seed", type=int, default=3000)
    b = sub.add_parser("beta-sweep", help="modern core only: noisy recall vs beta")
    b.add_argument("--betas", default="0.05,0.1,0.25,0.5,1,2")
    b.add_argument("--trials", type=int, default=10)
    b.add_argument("--noise", type=float, default=0.15)
    b.add_argument("--max-cues", type=int, default=32)
    b.add_argument("--seed", type=int, default=4000)
    sub.add_parser("demo", help="single retrieval with energy trace")
    a = ap.parse_args(argv)

    if a.cmd == "capacity":
        sizes = tuple(int(s) for s in a.sizes.split(","))
        print(f"Capacity test: random bipolar patterns, beta={a.beta}, noise={a.noise:.0%} of bits flipped, "
              f"{a.trials} trials per point, up to {a.max_cues} cues per trial, base seed {a.seed}")
        counts = [int(x) for x in a.counts.split(",")] if a.counts else None
        rows = capacity_test(a.trials, a.noise, a.beta, a.seed, a.max_cues, sizes, counts=counts)
        if a.json:
            with open(a.json, "w") as f:
                json.dump(rows, f, indent=2)
        if a.chart:
            capacity_chart(rows, a.chart)
            print(f"chart written: {a.chart}")
    elif a.cmd == "compare":
        res = {"bipolar": {"clean": [], "noisy": []}, "modern": {"clean": [], "noisy": []}}
        for t in range(a.trials):
            for kind, nz in (("clean", 0.0), ("noisy", a.noise)):
                r = run_both(a.n_nodes, a.n_patterns, nz, a.seed + t, beta=a.beta)
                for core in res:
                    res[core][kind].append(r[core]["exact"])
        print(f"Identical random pattern sets: n_nodes={a.n_nodes}, n_patterns={a.n_patterns}, "
              f"noise={a.noise:.0%}, trials={a.trials}, beta={a.beta}")
        print(f"{'core':<20}{'clean recall':>14}{'noisy recall':>14}")
        for core in res:
            print(f"{core:<20}{np.mean(res[core]['clean']):>14.3f}{np.mean(res[core]['noisy']):>14.3f}")
    elif a.cmd == "beta-sweep":
        betas = [float(x) for x in a.betas.split(",")]
        cases = [(64, 64), (64, 128), (256, 256), (256, 512)]
        print(f"Modern core, noisy recall ({a.noise:.0%} of bits flipped) vs beta; {a.trials} trials, "
              f"{a.max_cues} cues per trial, base seed {a.seed}")
        print(f"{'beta':>6} " + " ".join(f"{f'n={n},M={M}':>14}" for n, M in cases))
        for beta in betas:
            vals = []
            for n, M in cases:
                v = []
                for t in range(a.trials):
                    rng = np.random.default_rng(a.seed + t)
                    P = bipolar_patterns(n, M, rng, mode="random")
                    mem = train_hebbian(P, beta)
                    idx = rng.choice(M, min(a.max_cues, M), replace=False)
                    F = [settle(add_noise(P[i], a.noise, rng), mem, rng)[0] for i in idx]
                    v.append(recall_score(np.array(F), P[idx]))
                vals.append(float(np.mean(v)))
            print(f"{beta:>6g} " + " ".join(f"{x:>14.3f}" for x in vals))
    else:
        rng = np.random.default_rng(1)
        P = bipolar_patterns(64, 32, rng, mode="random")
        mem = train_hebbian(P)
        cue = add_noise(P[0], 0.2, rng)
        s, sw, st, tr = settle(cue, mem, rng, return_trace=True)
        print(f"64 nodes, 32 patterns, 20% noise: exact={bool(np.array_equal(s, P[0]))} sweeps={sw} steps={st}")
        print("energy trace:", [round(e, 4) for e in tr["energy"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
