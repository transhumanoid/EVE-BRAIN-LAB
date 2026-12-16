#!/usr/bin/env python3
"""
Eve Brain Lab - bipolar v1-stable Hopfield core.

Background: the sparse-binary encoding (few active +1 nodes, the rest 0) failed recall
(zero across epochs, as reported by the user) because overlapping active nodes caused
cross-talk. This core stores patterns as BIPOLAR vectors (+1 / -1).

Core functions (numpy only):
  bipolar_patterns(n_nodes, n_patterns, rng, mode)  pattern generation
      mode="orthogonal": rows of a Sylvester-Hadamard matrix (exact orthogonality by
          construction; requires n_nodes to be a power of 2), with random column sign
          flips and a random row selection / row sign flips. Distinct rows satisfy
          p_mu . p_nu = 0 exactly.
      mode="random": i.i.d. +/-1 entries. Only APPROXIMATELY orthogonal: the expected
          absolute overlap between two distinct patterns is about 1/sqrt(n_nodes)
          (in normalised terms).
  train_hebbian(P)    W = P.T @ P / n_patterns, zero diagonal
  settle(x, W, rng)   asynchronous sign-settling: nodes visited one at a time in random
                      order (one full pass = one SWEEP), each set to sign(field), where
                      field_i = sum_j W_ij x_j; field 0 keeps the current sign. Stops when
                      a full sweep makes no change, or at max_sweeps.
  recall_score(final, targets)  fraction of cues whose settled state equals the target
                      pattern exactly (exact recovery).

Noise: "noisy X%" means each bit of the stored pattern is flipped independently with
probability X/100.

Step counting: a STEP is one single-node update. A SWEEP is one pass over all n_nodes
nodes in random order. The harness reports both.

Opt-in modules (NOT part of the inner loop, off by default):
  frequency_filter(tokens, ...)   removes stopwords / over-frequent tokens from a token stream
  dual_decay(traces, dt, ...)     fast (session-scale) and slow (cross-session) half-life decay

Usage:
  python3 core/bipolar_v1_stable.py                     # both modes, 50 trials each
  python3 core/bipolar_v1_stable.py --mode orthogonal --trials 20
  python3 core/bipolar_v1_stable.py --chart out.png     # also writes the recall chart (matplotlib)
  python3 core/bipolar_v1_stable.py --json results.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter

import numpy as np

DEFAULT_MODE = "orthogonal"  # matches the user's description "orthogonal by construction"


# ----------------------------------------------------------------------------------
# Core
# ----------------------------------------------------------------------------------
def hadamard(n: int) -> np.ndarray:
    """Sylvester-Hadamard matrix of order n (n must be a power of 2), entries +/-1."""
    if n < 1 or (n & (n - 1)) != 0:
        raise ValueError(f"Hadamard (Sylvester) construction needs a power of 2, got {n}")
    H = np.array([[1.0]])
    while H.shape[0] < n:
        H = np.block([[H, H], [H, -H]])
    return H


def bipolar_patterns(n_nodes: int, n_patterns: int, rng: np.random.Generator,
                     mode: str = DEFAULT_MODE) -> np.ndarray:
    """Return an (n_patterns, n_nodes) array of +/-1 patterns."""
    if mode == "random":
        return rng.choice([-1.0, 1.0], size=(n_patterns, n_nodes))
    if mode == "orthogonal":
        if n_patterns > n_nodes:
            raise ValueError("orthogonal mode: cannot have more patterns than nodes")
        H = hadamard(n_nodes)
        col_signs = rng.choice([-1.0, 1.0], size=n_nodes)
        rows = rng.permutation(n_nodes)[:n_patterns]
        row_signs = rng.choice([-1.0, 1.0], size=n_patterns)
        return (H[rows] * col_signs) * row_signs[:, None]
    raise ValueError(f"unknown mode {mode!r}; use 'orthogonal' or 'random'")


def train_hebbian(P: np.ndarray) -> np.ndarray:
    """W = P.T @ P / n_patterns with zero diagonal."""
    P = np.asarray(P, dtype=float)
    W = P.T @ P / P.shape[0]
    np.fill_diagonal(W, 0.0)
    return W


def settle(x: np.ndarray, W: np.ndarray, rng: np.random.Generator,
           max_sweeps: int = 100) -> tuple[np.ndarray, int, int]:
    """Asynchronous sign-settling.

    Returns (final_state, sweeps_run, steps_run). Each full pass over the nodes in a new
    random order is one sweep; each single-node update is one step. Stops after the first
    sweep with no change, or after max_sweeps sweeps.
    """
    s = np.array(x, dtype=float).copy()
    n = s.shape[0]
    steps = 0
    for sweep in range(1, max_sweeps + 1):
        changed = False
        for i in rng.permutation(n):
            h = W[i] @ s
            new = 1.0 if h > 0 else (-1.0 if h < 0 else s[i])
            steps += 1
            if new != s[i]:
                s[i] = new
                changed = True
        if not changed:
            return s, sweep, steps
    return s, max_sweeps, steps


def recall_score(final: np.ndarray, targets: np.ndarray) -> float:
    """Fraction of cues recovered exactly (settled state == target pattern)."""
    final = np.atleast_2d(final)
    targets = np.atleast_2d(targets)
    return float(np.mean(np.all(final == targets, axis=1)))


def mean_overlap(final: np.ndarray, targets: np.ndarray) -> float:
    """Mean normalised overlap <final, target> / n_nodes (1.0 = exact)."""
    final = np.atleast_2d(final)
    targets = np.atleast_2d(targets)
    return float(np.mean(np.sum(final * targets, axis=1) / final.shape[1]))


def add_noise(p: np.ndarray, noise: float, rng: np.random.Generator,
              model: str = "fixed") -> np.ndarray:
    """Corrupt a bipolar pattern by flipping bits.

    model="fixed" (default): flip exactly round(noise * n_nodes) bits chosen uniformly at
        random, i.e. "flipping X% of bits".
    model="bernoulli": flip each bit independently with probability `noise`.
    """
    x = np.array(p, dtype=float).copy()
    if model == "fixed":
        k = int(round(noise * x.shape[0]))
        if k:
            x[rng.choice(x.shape[0], k, replace=False)] *= -1.0
    elif model == "bernoulli":
        x[rng.random(x.shape) < noise] *= -1.0
    else:
        raise ValueError(f"unknown noise model {model!r}")
    return x


def max_abs_offdiag_overlap(P: np.ndarray) -> float:
    """Largest |p_mu . p_nu| / n_nodes over distinct pattern pairs (0 = exactly orthogonal)."""
    if P.shape[0] < 2:
        return 0.0
    G = np.abs(P @ P.T) / P.shape[1]
    np.fill_diagonal(G, 0.0)
    return float(G.max())


# ----------------------------------------------------------------------------------
# Opt-in modules - outside the inner loop, off by default
# ----------------------------------------------------------------------------------
DEFAULT_STOPWORDS = frozenset("""
a an the and or but if then else of to in on at by for from with without into onto
about over under again further is are was were be been being am do does did doing
have has had having i you he she it we they me him her us them my your his its our
their this that these those as so than too very can could should would will shall
may might must not no nor only own same such there here what which who whom why how
all any both each few more most other some up down out off just also
""".split())


def frequency_filter(tokens, stopwords=DEFAULT_STOPWORDS, max_doc_fraction=None,
                     documents=None, enabled=False):
    """OPT-IN data-prep filter for token streams. Returns tokens unchanged unless enabled=True.

    Removes stopwords (default: a small standard English list) and, if max_doc_fraction is
    given together with `documents` (a list of token lists), also removes tokens that occur
    in more than that fraction of documents.
    """
    if not enabled:
        return list(tokens)
    drop = set(stopwords or ())
    if max_doc_fraction is not None and documents:
        df = Counter()
        for d in documents:
            df.update(set(d))
        drop |= {t for t, c in df.items() if c / len(documents) > max_doc_fraction}
    return [t for t in tokens if t not in drop]


def dual_decay(traces: dict, dt: float, fast_half_life: float, slow_half_life: float,
               fast_weight: float = 0.5, enabled: bool = False) -> dict:
    """OPT-IN dual-decay of connection traces. Returns traces unchanged unless enabled=True.

    traces: {key: (fast_component, slow_component)}
    fast component: session-scale half-life; slow component: cross-session half-life.
    Each component decays as c <- c * 0.5 ** (dt / half_life).
    Effective strength = fast_weight * fast + (1 - fast_weight) * slow.
    """
    if not enabled:
        return dict(traces)
    ff = 0.5 ** (dt / fast_half_life)
    fs = 0.5 ** (dt / slow_half_life)
    return {k: (f * ff, s * fs) for k, (f, s) in traces.items()}


# ----------------------------------------------------------------------------------
# Harness
# ----------------------------------------------------------------------------------
def run_case(n_nodes, n_patterns, noise, mode, seed, cues_per_pattern=1, max_sweeps=100,
             noise_model="fixed"):
    rng = np.random.default_rng(seed)
    P = bipolar_patterns(n_nodes, n_patterns, rng, mode)
    W = train_hebbian(P)
    finals, targets, sweeps, steps, conv = [], [], [], [], []
    for mu in range(n_patterns):
        for _ in range(cues_per_pattern):
            x = P[mu] if noise == 0 else add_noise(P[mu], noise, rng, noise_model)
            s, sw, st = settle(x, W, rng, max_sweeps=max_sweeps)
            finals.append(s); targets.append(P[mu]); sweeps.append(sw); steps.append(st)
            # converged = a sweep with no change happened before the cap
            conv.append(sw < max_sweeps or _stable(s, W))
    return dict(exact=recall_score(np.array(finals), np.array(targets)),
                overlap=mean_overlap(np.array(finals), np.array(targets)),
                sweeps=sweeps, steps=steps,
                orth=max_abs_offdiag_overlap(P))


def _stable(s, W):
    h = W @ s
    return bool(np.all(np.where(h > 0, 1.0, np.where(h < 0, -1.0, s)) == s))


def evaluate(mode, trials, base_seed=1000, max_sweeps=100, noise_model="fixed"):
    cases = [
        ("A", "64 nodes, 6 patterns, clean", 64, 6, 0.0),
        ("A", "64 nodes, 6 patterns, noisy 20%", 64, 6, 0.2),
        ("B", "256 nodes, 20 patterns, clean", 256, 20, 0.0),
        ("B", "256 nodes, 20 patterns, noisy 20%", 256, 20, 0.2),
    ]
    for k in range(4, 13):
        cases.append(("C", f"64 nodes, {k} patterns, clean", 64, k, 0.0))
        cases.append(("C", f"64 nodes, {k} patterns, noisy 15%", 64, k, 0.15))
    out = []
    for ci, (exp, label, n, p, noise) in enumerate(cases):
        ex, ov, sw, st, orth = [], [], [], [], []
        for t in range(trials):
            r = run_case(n, p, noise, mode, seed=base_seed + 100000 * ci + t, max_sweeps=max_sweeps,
                           noise_model=noise_model)
            ex.append(r["exact"]); ov.append(r["overlap"]); sw += r["sweeps"]; st += r["steps"]; orth.append(r["orth"])
        out.append(dict(exp=exp, label=label, n_nodes=n, n_patterns=p, noise=noise, mode=mode,
                        trials=trials, exact_mean=float(np.mean(ex)), exact_min=float(np.min(ex)),
                        exact_max=float(np.max(ex)), exact_std=float(np.std(ex)),
                        overlap_mean=float(np.mean(ov)),
                        sweeps_mean=float(np.mean(sw)), sweeps_max=int(np.max(sw)),
                        steps_mean=float(np.mean(st)), steps_max=int(np.max(st)),
                        max_offdiag_overlap=float(np.max(orth))))
    return out


def print_table(results, mode, noise_model):
    print(f"\nMode: {mode}   noise model: {noise_model}   (trials per case: {results[0]['trials']})")
    hdr = f"{'Exp':<4}{'Case':<36}{'Exact recall':>13}{'  [min, max]':>14}{'Overlap':>9}{'Sweeps mean/max':>17}{'Steps mean/max':>16}{'Max|offdiag|':>14}"
    print(hdr); print("-" * len(hdr))
    for r in results:
        print(f"{r['exp']:<4}{r['label']:<36}{r['exact_mean']:>13.3f}"
              f"  [{r['exact_min']:.2f}, {r['exact_max']:.2f}]"
              f"{r['overlap_mean']:>9.3f}{r['sweeps_mean']:>10.2f}/{r['sweeps_max']:<6}"
              f"{r['steps_mean']:>9.1f}/{r['steps_max']:<6}{r['max_offdiag_overlap']:>14.3f}")


def make_chart(all_results, path):
    import matplotlib  # lazy import: the core itself needs numpy only
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=150)
    styles = {("orthogonal", 0.0): ("#2f6fb5", "o", "-"), ("orthogonal", 0.15): ("#2f6fb5", "s", "--"),
              ("random", 0.0): ("#e08a2e", "o", "-"), ("random", 0.15): ("#e08a2e", "s", "--")}
    for key, results in all_results.items():
        mode = key.split("/")[0]
        nm = key.split("/")[1] if "/" in key else "fixed"
        rows = [r for r in results if r["exp"] == "C"]
        for noise, name in [(0.0, "clean"), (0.15, "noisy 15%")]:
            rr = [r for r in rows if r["noise"] == noise]
            ks = [r["n_patterns"] for r in rr]
            ys = [r["exact_mean"] for r in rr]
            c, m, ls = styles[(mode, noise)]
            if nm == "bernoulli":
                ls = ":"
            ax.plot(ks, ys, marker=m, ls=ls, color=c, lw=2, ms=6,
                    label=f"{mode}, {name} (mean of {rr[0]['trials']} trials)" + ("" if noise == 0 else f", {nm} noise"))
    ax.axhline(1.0, color="#3a9d5d", lw=1, ls=":")
    ax.text(12.0, 1.015, "dotted green: user-reported clean and noisy 15% = 1.00 at every count 4-12", color="#2d7a4a", fontsize=8, ha="right")
    ax.axvline(0.138 * 64, color="#999999", lw=1)
    ax.text(0.138 * 64 + 0.1, 0.05, "classic capacity\n~0.138 x 64 ≈ 8.8", color="#666666", fontsize=8)
    ax.set_xticks(range(4, 13))
    ax.set_xlabel("Number of stored patterns (64 nodes)")
    ax.set_ylabel("Exact recall (fraction of cues recovered exactly)")
    ax.set_ylim(-0.03, 1.06)
    ax.set_title("Bipolar v1-stable: clean vs noisy recall across 4-12 patterns, 64 nodes")
    ax.grid(alpha=0.25)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(0.0, 0.36), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bipolar v1-stable Hopfield core - reproduction harness")
    ap.add_argument("--mode", choices=["orthogonal", "random", "both"], default="both")
    ap.add_argument("--trials", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1000, help="base seed")
    ap.add_argument("--max-sweeps", type=int, default=100)
    ap.add_argument("--noise-model", choices=["fixed", "bernoulli", "both"], default="fixed",
                    help="fixed = flip exactly round(X%% of bits); bernoulli = each bit flipped with prob X/100")
    ap.add_argument("--chart", default=None, help="write recall chart PNG (needs matplotlib)")
    ap.add_argument("--json", default=None, help="write results as JSON")
    a = ap.parse_args(argv)
    modes = ["orthogonal", "random"] if a.mode == "both" else [a.mode]
    all_results = {}
    print("Bipolar v1-stable reproduction harness")
    print("Exact recall = fraction of cues whose settled state equals the target pattern exactly.")
    print("Noise X%: fixed = exactly round(X% of bits) flipped; bernoulli = each bit flipped independently with probability X/100. Sweep = one full pass over all nodes; step = one single-node update.")
    noise_models = ["fixed", "bernoulli"] if a.noise_model == "both" else [a.noise_model]
    for nm in noise_models:
        for m in modes:
            key = m if len(noise_models) == 1 else f"{m}/{nm}"
            all_results[key] = evaluate(m, a.trials, base_seed=a.seed, max_sweeps=a.max_sweeps, noise_model=nm)
            print_table(all_results[key], m, nm)
    if a.chart:
        make_chart(all_results, a.chart)
        print(f"\nchart written: {a.chart}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(all_results, f, indent=2)
        print(f"json written: {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
