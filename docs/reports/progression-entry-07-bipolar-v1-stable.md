# Progression Entry 07 — Bipolar v1-stable Hopfield Core

| Field | Value |
|---|---|
| Entry | 07 |
| Date / time | 2026-12-17 00:33 AEDT (UTC+11) |
| Type | Core implementation + reproduction of the user's live numpy CPU run |
| Code | [`core/bipolar_v1_stable.py`](../../core/bipolar_v1_stable.py) |
| Tag | `v1-stable` |
| Prepared by | Sandbox Report Archivist |
| Earlier reports | [Inaugural Fractal Seed sandbox report](2026-12-16_2116_fractal-seed-sandbox-report.md) · [Hebbian/Hopfield pivot report](2026-12-16_2126_hebbian-hopfield-pivot-report.md) |
| Index | [docs/reports/INDEX.md](INDEX.md) |

> **Sources of numbers.** "User-reported" figures are from the user's own live numpy CPU run, recorded as reported. "Reproduction" figures are the actual output of `core/bipolar_v1_stable.py` in this commit (50 trials per case, fixed seeds, base seed 1000). Where they differ, both are shown.

---

## 1. What failed before, and the fix

- **Before (as reported by the user):** the sparse-binary format (few active nodes set to 1, the rest 0) **failed recall, scoring zero across epochs**, because of **cross-talk between overlapping active nodes**.
- **Fix:** store patterns as **bipolar (+1 / −1)** vectors instead of sparse binary. The user describes bipolar patterns as "orthogonal by construction".

## 2. Training and recall rules

**Patterns.** `bipolar_patterns(n_nodes, n_patterns, rng, mode)` has two modes:

- `mode="orthogonal"` (**default**): distinct rows of a Sylvester–Hadamard matrix, with random column sign flips and a random row selection and row sign flips. Any two distinct rows satisfy p<sub>μ</sub> · p<sub>ν</sub> = 0 **exactly**. Requires n_nodes to be a power of 2 (64 and 256 are).
- `mode="random"`: i.i.d. ±1 entries. These are only **approximately** orthogonal; the expected absolute normalised overlap of two distinct patterns is about 1/√N.

**Training (Hebbian):**

`W = Pᵀ P / n_patterns`, with `W_ii = 0`

**Recall (asynchronous sign-settling):** nodes are visited one at a time in random order and each is set to the sign of its field:

`x_i ← sign( Σ_j W_ij x_j )`  (a zero field keeps the current sign)

**Step counting.** A **step** is one single-node update. A **sweep** is one full pass over all n_nodes nodes in a new random order. Settling stops after the first sweep with no change, or after 100 sweeps.

**Recall score.** `recall_score` is the **fraction of cues whose settled state equals the target pattern exactly**. The harness also reports the mean normalised overlap.

**Noise.** "Noisy X%" flips **exactly round(X% × n_nodes) bits**, chosen uniformly at random (default, `--noise-model fixed`). The alternative `--noise-model bernoulli` flips each bit independently with probability X/100. Both are reported below.

## 3. Results: user-reported vs reproduction

Reproduction: mean exact recall over 50 trials per case; default noise model (fixed count of flipped bits).

| Experiment | Case | User-reported | Reproduction: orthogonal (default) | Reproduction: random |
|---|---|---|---|---|
| A | 64 nodes, 6 patterns, clean | 1.00 | **1.000** | 0.997 |
| A | 64 nodes, 6 patterns, noisy 20% | 1.00 | **0.997** | 0.900 |
| B | 256 nodes, 20 patterns, clean | 1.00 | **1.000** | 0.969 |
| B | 256 nodes, 20 patterns, noisy 20% | 0.95 | **1.000** | 0.957 |
| C | 64 nodes, 4 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 1.000** | 1.000 / 0.985 |
| C | 64 nodes, 5 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 1.000** | 1.000 / 0.980 |
| C | 64 nodes, 6 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 1.000** | 0.987 / 0.960 |
| C | 64 nodes, 7 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 1.000** | 0.969 / 0.869 |
| C | 64 nodes, 8 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 0.998** | 0.925 / 0.887 |
| C | 64 nodes, 9 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 0.989** | 0.909 / 0.789 |
| C | 64 nodes, 10 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 0.992** | 0.806 / 0.606 |
| C | 64 nodes, 11 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 0.980** | 0.780 / 0.507 |
| C | 64 nodes, 12 patterns, clean / noisy 15% | 1.00 / 1.00 | **1.000 / 0.970** | 0.670 / 0.420 |

**Bernoulli noise (each bit flipped with probability X/100), mean exact recall over 50 trials:**

| Case | Orthogonal | Random |
|---|---|---|
| 64 nodes, 6 patterns, noisy 20% | 0.977 | 0.867 |
| 256 nodes, 20 patterns, noisy 20% | 1.000 | 0.957 |
| 64 nodes, 4 → 12 patterns, noisy 15% | 1.000, 1.000, 0.997, 0.991, 0.995, 0.984, 0.978, 0.969, 0.953 | 0.990, 0.964, 0.963, 0.911, 0.870, 0.782, 0.616, 0.516, 0.458 |

Clean cases are identical under both noise models.

**Convergence (reproduction, fixed noise):**

| Case | Sweeps, mean / max | Single-node steps, mean / max |
|---|---|---|
| Orthogonal, clean (all cases) | 1.00 / 1 | N / N (64 or 256) |
| Orthogonal, 64 nodes, noisy | about 2.0–2.2 / 4 | about 128–142 / 256 |
| Orthogonal, 256 nodes, noisy 20% | 2.10 / 3 | 536.8 / 768 |
| Random, noisiest case (64 nodes, 12 patterns, 15%) | 3.58 / 11 | 229.1 / 704 |

Counted in **sweeps**, every run converged in well under 100 (the largest observed was 15 sweeps, in random mode). Counted in **single-node steps**, noisy runs exceed 100 steps, because even one sweep is 64 or 256 node updates. The user's "under 100 steps" matches the sweep count, not the single-node count.

### Reading the comparison

- **Orthogonal mode** reproduces the user's figures closely: clean recall is 1.000 in every case, and noisy recall is between 0.970 and 1.000. It does **not** reproduce them exactly: noisy 20% at 64 nodes / 6 patterns is 0.997 rather than 1.00, and noisy 15% at 8–12 patterns is 0.970–0.998 rather than 1.00.
- **256 nodes, 20 patterns, noisy 20%:** the user reported **0.95**; orthogonal mode gives **1.000**, and random mode gives **0.957**. In 200 single random-mode trials (separate check), 0.95 was a common single-trial outcome, so a single run of random patterns could plausibly give 0.95; this is an observation, not a claim about what the user ran.
- **Random mode** does not reproduce the 4–12 pattern scaling: recall drops steadily from about 8 patterns, reaching 0.670 clean and 0.420 noisy 15% at 12 patterns.

## 4. Chart

![Clean vs noisy 15% exact recall across 4–12 patterns at 64 nodes, orthogonal and random modes](assets/progression-07_bipolar_recall_vs_patterns.png)

*Figure 1. Mean exact recall over 50 trials per point, 64 nodes, fixed-count noise. Blue: orthogonal (default). Orange: random. The dotted green line marks the user-reported 1.00. The grey vertical line marks the classic Hopfield capacity ≈ 0.138 × 64 ≈ 8.8 patterns.*

## 5. Architecture

```mermaid
flowchart LR
    subgraph OPT_A["Optional, off by default: data prep"]
        F1["Token stream"] --> F2["Frequency / stopword filter"]
    end
    IN["Input pattern"] --> ENC["Bipolar encoding<br/>+1 / -1 per node"]
    F2 -. "optional pre-processing" .-> ENC
    ENC --> TR["Hebbian training<br/>W = P^T P / n_patterns<br/>zero diagonal"]
    TR --> W["Weight matrix W"]
    CUE["Cue: clean or noisy<br/>noisy X% = X% of bits flipped"] --> R1["Async sign-settling<br/>x_i = sign of field<br/>random node order"]
    W --> R1
    R1 --> Q{"Sweep with<br/>no change?"}
    Q -- "no" --> R1
    Q -- "yes" --> OUT["Recalled pattern"]
    OUT --> SC["recall_score:<br/>fraction recovered exactly"]
    subgraph OPT_B["Optional, off by default: trace decay"]
        D1["Dual decay:<br/>fast half-life, session scale<br/>slow half-life, cross-session"]
    end
    D1 -. "optional, outside inner loop" .-> W
```

## 6. Opt-in modules

Both are carried over as **opt-in modules, not part of the inner loop**, and are **off by default** (`enabled=False` returns the input unchanged).

| Module | Function | Behaviour |
|---|---|---|
| Frequency / stopword filter | `frequency_filter(tokens, stopwords, max_doc_fraction, documents, enabled=False)` | Data-prep step on token streams. Removes a small standard English stopword list ("the", "and", "of", …) and, optionally, tokens occurring in more than a given fraction of documents. |
| Dual decay | `dual_decay(traces, dt, fast_half_life, slow_half_life, fast_weight=0.5, enabled=False)` | Each trace holds a fast (session-scale) and a slow (cross-session) component; each decays as c ← c · 0.5^(dt / half-life). |

**Frequency-filter question.** This entry resolves the earlier question of whether the frequency filter is a permanent architectural addition or a data-prep shim: per the user's spec, it is an **opt-in data-prep module**, applied before encoding and not part of the inner loop.

## 7. Capacity and orthogonality notes

- **Random bipolar patterns are not exactly orthogonal.** Their pairwise overlap is typically around 1/√N in normalised terms (about 0.125 at N = 64). In the reproduction, the largest absolute normalised off-diagonal overlap among the random patterns in a case reached 0.53 at 64 nodes.
- **Classic Hopfield capacity** for random patterns is about **0.138 N**, i.e. about 8–9 patterns at N = 64. The random-mode results are consistent with this: recall is high up to about 6–7 patterns and falls clearly from 8 onward.
- **Exact orthogonality "by construction"** holds for Hadamard rows, and the orthogonal mode uses them. With exactly orthogonal patterns, all stored patterns were stable under clean recall (1.000 in every orthogonal case). Noisy recall stayed high but was not exactly 1.000 at higher loads (0.970 at 12 patterns, 15% noise), so even orthogonal storage shows a small decline with noise as the load grows.
- **Default mode: `orthogonal`.** It matches the user's description "orthogonal by construction", and it is the mode that reproduces the user's figures most closely. The results do not argue otherwise.

## 8. Reproducing

```bash
python3 core/bipolar_v1_stable.py                          # both modes, 50 trials, fixed noise
python3 core/bipolar_v1_stable.py --noise-model both        # also bernoulli noise
python3 core/bipolar_v1_stable.py --chart recall.png        # chart (needs matplotlib)
python3 core/bipolar_v1_stable.py --mode orthogonal --trials 20 --seed 1000
```

The core needs numpy only; matplotlib is imported only inside the chart function.

---

*Progression entry 07. User-reported results are recorded as reported; reproduction results are the measured output of the committed script.*
