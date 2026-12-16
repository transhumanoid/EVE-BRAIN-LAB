# Eve Brain Lab — Fractal Seed Architecture: Inaugural Sandbox Report

| Field | Value |
|---|---|
| Run date | 16 December 2026 |
| Report generated | 2026-12-16 21:16 AEDT (UTC+11) |
| Architecture | Fractal Seed Architecture — FractalBlock prototype (Stage 1 skeleton; see [`docs/FRACTAL-SEED-ARCHITECTURE.md`](../FRACTAL-SEED-ARCHITECTURE.md)) |
| Run | 100 passes across 10 question–answer pairs |
| Status | **Baseline established** — skeleton forward pass done; training loop **not yet wired** |
| Prepared by | Sandbox Report Archivist |
| Index | [docs/reports/INDEX.md](INDEX.md) |

---

## 1. Executive summary

The first sandbox run of the Fractal Seed Architecture prototype completed 100 passes across 10 question–answer pairs in a total runtime of 1.5 ms. Drift held flat at 0.198 across all ten passes with zero trend, and cosine similarity stayed near zero, which is the expected behaviour for random, untrained weights. Compute load split 74% forward pass / 26% reflection pass. Estimated throughput is approximately 65,000 passes per second on a single CPU core. These figures are a **performance and stability baseline**, not a learning result: no training signal has been applied yet. The report also records the five-stage roadmap and the open question of whether the fragrance bank's compression ratio should drive pruning or only be reported.

## 2. Run metrics

| Metric | Reported value | Notes |
|---|---|---|
| Passes | 100 | Across 10 question–answer pairs |
| Question–answer pairs | 10 | 100 ÷ 10 = 10 passes per pair (derived) |
| Total runtime | 1.5 ms | As reported |
| Time per pass (stated) | ≈ 0.01 ms | As reported ("roughly 0.01 ms") |
| Time per pass (derived) | 0.015 ms | 1.5 ms ÷ 100 passes. The stated "≈ 0.01 ms" is the same order of magnitude but rounded down; 0.015 ms is the exact arithmetic. |
| Throughput implied by runtime (derived) | ≈ 66,667 passes/s | 100 passes ÷ 0.0015 s = 66,667 passes/s, consistent with the ≈ 65,000 estimate |
| Compute load — forward pass | 74% | |
| Compute load — reflection pass | 26% | |
| Drift | 0.198 | Flat across all ten passes (one value per Q&A pair), zero trend |
| Cosine similarity | Near zero | Qualitative; random weights, no learning signal yet. No numeric value was reported. |
| Estimated throughput | ≈ 65,000 passes/s | Single CPU core, as reported |
| Training loop | Not wired | |

## 3. Architecture under test

| Component | Configuration / role in this run |
|---|---|
| FractalBlock | 64 dimensions, 3 recursion levels, 64 KB weights. Self-similar unit: the same weight pattern recurses at finer scale at each level. |
| Reflection pass (fold-over) | Blends 30% of the output back through a second weight set before the step completes. |
| Ant-consensus circadian gating | Global clock gates when reflection passes fire. |
| Seed bank | Stores completed runs as seeds (weights hash, reward curve, parameters, parent link) for replay and genealogy. |
| Fragrance bank | Distils seeds to their "irreducible note"; includes a compression-integrity checker (compress → decompress → measure reconstruction drift). |
| Training loop | **Not yet wired.** Weights are random. |

Note: the design paper lists seed bank, fragrance bank, ant consensus and circadian gating under Stages 3–4 of the build plan. This report treats them as parts of the architecture design under test as described for this run; the run data itself covers the forward and reflection passes.

## 4. FractalBlock recursion diagram

```mermaid
flowchart TD
    IN["Input (question)"] --> L1["FractalBlock Level 1<br/>64 dims"]
    L1 --> L2["FractalBlock Level 2<br/>finer scale"]
    L2 --> L3["FractalBlock Level 3<br/>finest scale"]
    L3 --> FO["Forward output<br/>(74% of compute load)"]

    FO --> BLEND{"Reflection blend<br/>30% of output"}
    W2["Second weight set"] --> BLEND
    GATE["Ant-consensus<br/>circadian gating"] -. "gates reflection passes" .-> BLEND
    BLEND --> RP["Reflection pass<br/>(26% of compute load)"]
    FO --> OUT["Step output"]
    RP --> OUT

    OUT --> SB["Seed bank<br/>deposit seed + parent link"]
    SB --> FB["Fragrance bank<br/>distil irreducible note"]
    FB --> CIC["Compression-integrity checker<br/>compress → decompress → drift"]
    CIC -->|"within tolerance"| KEEP["Faithful essence retained"]
    CIC -->|"too lossy"| MORE["Retain more base"]

    TRAIN["Training loop<br/>NOT YET WIRED"] -.-> L1

    classDef pending stroke-dasharray: 5 5,fill:#f5f5f5,color:#666;
    class TRAIN pending;
```

## 5. Charts

### 5.1 Compute load breakdown

![Compute load breakdown: forward pass 74%, reflection pass 26%](assets/2116_compute_load_breakdown.png)

*Figure 1. Share of compute load between the forward pass (74%) and the reflection pass (26%), as reported for the 16 December 2026 run.*

### 5.2 Drift stability

![Drift stability: flat at 0.198 across passes 1–10 with zero-slope trend line](assets/2116_drift_stability.png)

*Figure 2. Drift across the ten Q&A pairs, one value per pair, all at 0.198. The dashed line is a least-squares linear fit; its slope is 0.000 per pass, confirming zero trend.*

### 5.3 Throughput projection

![Throughput projection: 65,000 passes/s on 1 core with hypothetical linear scaling to 16 cores, and projected time-to-complete](assets/2116_throughput_projection.png)

*Figure 3. Left: throughput by core count. Only the 1-core bar (≈ 65,000 passes/s) is an estimate from the run; the 2/4/8/16-core bars are a **projection that assumes linear scaling and is not measured**. Right: projected time-to-complete on one core (passes ÷ 65,000), with the observed point of 100 passes in 1.5 ms.*

| Cores | Throughput (passes/s) | Basis |
|---|---|---|
| 1 | ≈ 65,000 | Estimated from run |
| 2 | 130,000 | Projection, linear scaling, not measured |
| 4 | 260,000 | Projection, linear scaling, not measured |
| 8 | 520,000 | Projection, linear scaling, not measured |
| 16 | 1,040,000 | Projection, linear scaling, not measured |

| Passes | Projected time on 1 core (passes ÷ 65,000) |
|---|---|
| 100 | 1.54 ms (observed: 1.5 ms) |
| 1,000 | 15.4 ms |
| 10,000 | 154 ms |
| 100,000 | 1.54 s |
| 1,000,000 | 15.4 s |
| 10,000,000 | 154 s |

*All times other than the observed 1.5 ms are projections.*

## 6. Interpretation

- **Flat drift (0.198, zero trend).** With random, untrained weights and no learning loop, nothing updates the model between passes, so a constant drift value is expected. It shows the pipeline runs deterministically and stably; it does not show learning or convergence toward any target.
- **Cosine similarity near zero.** Random weights produce outputs with no systematic alignment to the expected answers, so a near-zero cosine similarity is the expected baseline. It becomes meaningful only once the learning layer (Stage 2) is wired and the value can be tracked over training.
- **Runtime.** At 1.5 ms for 100 passes the prototype is cheap per step, which supports the design premise that a second look (the reflection pass) is affordable. The per-pass figure is 0.015 ms by direct division; the stated "≈ 0.01 ms" is a rounded estimate.
- **Load split.** The reflection pass accounts for about a quarter (26%) of compute, a useful baseline for judging the cost of reflection once circadian gating decides when it fires.

In short, this run establishes the **baseline** against which later, trained runs will be compared.

## 7. Five-stage roadmap

| Stage | Component | Status |
|---|---|---|
| 1 | Skeleton forward pass | **Done** |
| 2 | Learning layer | Pending |
| 3 | Reward system | Pending |
| 4 | Access-database-style reflection with growing efficiency | Pending |
| 5 | Real-time dashboard | Pending |

## 8. Open question: should compression ratio drive pruning, or only be reported?

The fragrance bank records a compression ratio per seed and checks reconstruction integrity. The question is whether that ratio should actively decide which seeds are pruned.

| Option | Advantages | Risks / trade-offs |
|---|---|---|
| **A. Compression ratio drives pruning** (e.g. prune seeds that compress poorly, or weight pruning by compressibility) | Automatic, cheap signal that needs no external labels; favours seeds whose "essence" is compact and reproducible; bounds disk growth without manual review. | Compressibility is not the same as quality: a seed may compress well because it is simple or degenerate, and a valuable but context-rich seed may compress poorly and be lost. With no learning or reward signal yet, there is nothing to validate the proxy against. Couples pruning to the integrity-checker's tolerance settings. |
| **B. Compression ratio is only reported** (pruning uses other criteria, e.g. reward or fixed bottom-percentage rules) | Keeps pruning decisions tied to task performance; preserves seeds that are useful but hard to compress; lets the ratio be studied as a diagnostic first. | Pruning needs another signal, which does not exist until the reward system (Stage 3) is built; disk growth must be managed by cruder rules meanwhile. |
| **C. Hybrid** (report now; consider driving pruning only after correlation with reward is measured) | Safe during the untrained phase; gathers the data needed to decide. | Delays automation; requires logging compression ratio alongside reward once rewards exist. |

No decision is recorded here; this is for the lab owner to settle.

## 9. Next steps

1. Wire the training loop and add the Stage 2 learning layer, then re-run the same 10 Q&A pairs to see whether drift and cosine similarity move away from the baseline.
2. Record cosine similarity as a numeric value in future runs so it can be charted over time.
3. Log per-pass timing precisely so the stated and derived per-pass figures agree.
4. Add the reward system (Stage 3) and start logging fragrance-bank compression ratios to gather evidence for the open question in Section 8.
5. Measure multi-core throughput to test the linear-scaling projection.
6. Build the Access-database-style reflection (Stage 4) and the real-time dashboard (Stage 5).

---

*Data source: figures supplied for the 16 December 2026 test run. Derived values are labelled as derived; projections are labelled as projections. Charts generated with matplotlib.*
