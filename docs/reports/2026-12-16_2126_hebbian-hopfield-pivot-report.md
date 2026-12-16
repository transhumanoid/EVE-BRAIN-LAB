# Eve Brain Lab — Hebbian/Hopfield Pivot: Stage 2 Learning Layer Replaced

| Field | Value |
|---|---|
| Document date | 16 December 2026 |
| Report generated | 2026-12-16 21:26 AEDT (UTC+11) |
| Type | Design / pivot document (no new test run) |
| Architecture | Fractal Seed Architecture → Hebbian/Hopfield learning layer (proposed) |
| Status | **Proposal for review** — replaces Stage 2 of the five-stage roadmap |
| Prepared by | Sandbox Report Archivist |
| Previous report | [Inaugural Fractal Seed sandbox report (2026-12-16 21:16 AEDT)](2026-12-16_2116_fractal-seed-sandbox-report.md) |
| Index | [docs/reports/INDEX.md](INDEX.md) |

> **About the figures in this report.** No new measurements were taken. Every chart, the animation, and every number quoted from them comes from an **illustrative toy simulation** written for this document (details in Section 7). They show how the proposed mechanism behaves in miniature; they are not lab results.

---

## 1. Executive summary

Michael proposes dropping LLM-style weight matrices entirely and replacing them with **local Hebbian association**. Under this pivot the Stage 2 learning layer is no longer gradient descent: it becomes **Hebbian local potentiation plus sparse attractor dynamics**, governed by **three homeostasis rules** (a global scaling cap, weak-link pruning, and circadian consolidation) that keep the system self-smoothing instead of letting connection strengths run away. Patterns are stored as attractors in an energy landscape, and recall means settling downhill into the nearest one, Hopfield-style. The protein analogy is binding affinity: a molecule fits or it doesn't, and the fit itself is the answer. This maps onto the fragrance bank, where the essence is the binding site and the compression-integrity (reconstruction) test becomes the check of whether the molecule locks in. Stages 1, 3, 4 and 5 are unchanged in name; Stage 1 (skeleton forward pass) remains done.

For contrast with the previous baseline, see the [inaugural Fractal Seed sandbox report](2026-12-16_2116_fractal-seed-sandbox-report.md), which recorded the untrained dense-weight prototype (flat drift 0.198, cosine similarity near zero, training loop not wired).

## 2. The pivot in brief

| Principle | What it means here |
|---|---|
| **"Neurons that fire together wire together"** | Connection updates are **local**: a link changes based on the activity of the two nodes it joins. **No backpropagation and no global gradient.** |
| **Sparse activation** | Only a handful of nodes fire per input, like the brain's sparse codes. |
| **Attractors and energy** | Stored patterns become **attractors in an energy landscape**. Recall is **sliding downhill** to the nearest attractor (Hopfield-style energy). |
| **Use, not passes** | Connection strengths **grow from use**, not from repeated training passes over a dataset. |
| **Protein analogy: binding affinity** | A molecule fits or it doesn't, and **the fit itself is the answer**. |
| **Fragrance bank mapping** | The **essence is the binding site**; the **reconstruction test** (compression-integrity checker: compress → decompress → measure drift) becomes the test of **whether the molecule locks in**. |

## 3. Old vs new: FractalBlock dense weights vs Hebbian node graph

```mermaid
flowchart LR
    subgraph OLD["Old: FractalBlock dense weight matrices"]
        O1["Input"] --> O2["Level 1: dense W1<br/>64 dims"]
        O2 --> O3["Level 2: dense W1<br/>finer scale"]
        O3 --> O4["Level 3: dense W1<br/>finest scale"]
        O4 --> O5["Forward output"]
        O5 --> O6["Reflection: 30% blend<br/>through second dense set W2"]
        O6 --> O7["Step output"]
        O8["Training: global gradient<br/>via backpropagation<br/>(not wired)"] -.-> O2
    end
    subgraph NEW["New: Hebbian node graph"]
        N1["Input"] --> N2["Sparse activation:<br/>a handful of nodes fire"]
        N2 --> N3["Local co-firing edges<br/>dw = eta * xi * xj"]
        N3 --> N4["Stored patterns =<br/>attractor basins"]
        N4 --> N5["Recall: slide downhill<br/>by energy descent"]
        N6["Homeostasis governors:<br/>scaling cap, weak-link pruning,<br/>circadian consolidation"] -.-> N3
        N5 --> N7["Fragrance bank:<br/>essence = binding site"]
        N7 --> N8["Lock-in test:<br/>reconstruction /<br/>compression-integrity check"]
    end
    OLD -. "pivot: replace dense matrices<br/>with local association" .-> NEW
```

## 4. Updated five-stage roadmap

**This pivot replaces Stage 2 (learning layer).** The learning layer is now Hebbian local potentiation plus sparse attractor dynamics, governed by the three homeostasis rules, **not gradient descent**.

| Stage | Component | Status |
|---|---|---|
| 1 | Skeleton forward pass | **Done** |
| 2 | **Hebbian learning layer (revised):** Hebbian local potentiation + sparse attractor dynamics + three homeostasis rules | Revised — proposed, not yet built |
| 3 | Reward system | Pending |
| 4 | Access-database-style reflection with growing efficiency | Pending |
| 5 | Real-time dashboard | Pending |

### 4.1 Effect on the existing FractalBlock

The current FractalBlock uses 64 dimensions, 3 recursion levels, 64 KB of weights, and a reflection pass that blends 30% of the output back through a second weight set. Under the pivot:

- The dense weight sets (the forward set and the second reflection set) would be replaced by sparse node graphs whose links are set by co-firing.
- The recursion across levels could be kept as a structural layout (the same local rule applied at each level), but what is stored at each level would be associations rather than learned matrices.
- The 30% reflection blend would need re-interpreting, for example as a second settling step or a re-entry of the partially recalled state into the attractor dynamics. This is not decided.
- The Stage 1 skeleton remains the reference point for comparison; nothing in it has been changed by this document.

### 4.2 Effect on the earlier open question (compression-ratio pruning)

The [inaugural report](2026-12-16_2116_fractal-seed-sandbox-report.md) left open whether the fragrance bank's compression ratio should drive pruning or only be reported. With Hebbian strengths that grow from use, **use itself becomes a natural pruning signal**: links that keep firing stay strong, links that fall idle decay. Rule 2 below makes this concrete. This is a **consideration, not a decision**; compression ratio could still be reported alongside it, or combined with it.

## 5. Homeostasis: Stage 2 governors

Hebbian potentiation on its own is unstable: strengths only grow, and heavily used links can saturate and dominate recall (saturation drift). The three homeostasis rules are the governor that makes Stage 2 self-smoothing rather than a free-for-all. The pseudo-formulas are schematic; constants are not yet chosen.

| Rule | Trigger | Effect | Saturation risk it prevents | Pseudo-formula |
|---|---|---|---|---|
| **1. Global scaling cap** | Total connection strength across the network exceeds the cap C | All strengths scale down proportionally (brain-style homeostatic synaptic scaling), preserving relative strengths | Runaway growth of total strength; a few strong links saturating and dominating | `if sum(w) > C: w ← w · C / sum(w)` |
| **2. Weak-link pruning** | A connection has not fired within a defined window | The link decays toward zero and is eventually removed | Build-up of unused or incidental links; clutter that creates interference and spurious associations | `if idle(w_ij) > window: w_ij ← w_ij · d; if w_ij < θ_remove: remove w_ij` |
| **3. Circadian consolidation** | The quiet pulse between active cycles (existing ant-consensus circadian gating) | Weak links decay further while strong links consolidate | Drift during idle periods; weakly held associations persisting and competing with well-used ones | `on quiet pulse: w ← w · d_q if w < θ_weak; w ← w · g (g > 1) if w ≥ θ_weak`, then apply Rule 1 |

Rule 3 ties homeostasis to the circadian rhythm already in the design: the quiet time between pulses, described in the design paper as free compute, becomes the consolidation window.

## 6. Considerations and open questions

- **Capacity.** Classic Hopfield networks with dense ±1 patterns store on the order of **0.14·N** patterns for N units before recall degrades. **Sparse codes raise capacity** substantially. The usable capacity of the proposed sparse design would need to be measured.
- **Spurious attractors.** Hopfield-type networks can settle into mixtures or other states that were never stored. Sparse coding and pruning reduce but do not remove this risk.
- **Normalisation or decay.** Without a bound, Hebbian strengths can grow without limit. This concern is **now addressed by the three homeostasis rules** in Section 5 (the scaling cap, plus decay through pruning and consolidation), which play the role that mechanisms such as Oja's rule or weight decay would otherwise play. The constants (cap, window, decay rates) remain to be chosen.
- **Reward modulation.** A reward signal could modulate Hebbian updates, as in **three-factor (neuromodulated) Hebbian learning**, where the local co-activity term is gated by a third, global neuromodulatory factor. This is a natural bridge to the Stage 3 reward system.
- **Pruning.** Rule 2 gives pruning a concrete use-based mechanism, which bears on the earlier question of whether compression ratio should drive pruning or only be reported (Section 4.2).
- **Reflection.** How the 30% reflection blend carries over to attractor dynamics is open (Section 4.1).

## 7. Illustrative toy simulation

A small numpy simulation was written to illustrate the proposal. **It is not a lab run and its numbers are not measurements.**

**Setup**
- 64 sparse binary nodes; 4 stored patterns with 6 active nodes each (6/64 ≈ 9.4% active).
- Storage by the sparse (covariance) Hebbian rule: each pattern adds (xᵢ − a)(xⱼ − a) to wᵢⱼ, with a = 6/64 and zero diagonal. This is the local co-firing rule with the mean activity subtracted.
- Recall by asynchronous updates sᵢ ← 1 if Σⱼ wᵢⱼ(sⱼ − a) > 0, otherwise 0, using the energy E = −½ Σᵢⱼ wᵢⱼ (sᵢ − a)(sⱼ − a).
- Each noisy cue is a stored pattern with 2 active nodes dropped and 2 inactive nodes switched on.
- Homeostasis phase: 40 cycles. Each cycle one stored pattern is reused (round robin) and its links are potentiated. 36 weak "incidental" links were added to represent stray co-firing that is never reused. Toy parameters: cap C = 45, pruning window 6 cycles, quiet pulse every 5th cycle.

**Results (toy simulation)**

| Observation | Toy result |
|---|---|
| Recall | All 4 noisy cues settled exactly into their target stored pattern, in 4 asynchronous updates each |
| Energy | Decreased at every update; e.g. cue 1 went from −4.88 to −13.10, the energy of the stored pattern |
| Overlap with target | Rose from 0.67 to 1.00 for every cue |
| After homeostasis | All 4 cues were still recalled correctly |
| Connections alive | 876 positive connections after storage (60 strong co-firing links, 780 weak links between jointly inactive nodes produced by the covariance rule, 36 incidental links) → 60 at the end; all 60 strong links survived, all incidental links were removed |
| Total positive strength | 79.94 after storage; scaled to the cap (45) in cycle 1; dipped during pruning; held at the cap from cycle 15 onward by repeated Rule 1 scaling |

### 7.1 Animation

![Animation: toy Hebbian/Hopfield simulation with storage, recall on the energy landscape, and homeostasis](assets/2126_hebbian_hopfield_simulation.gif)

*Animation (illustrative toy simulation, 15 s). Storage: sparse patterns light up and co-firing edges strengthen. Recall: four noisy cues (glowing marbles) slide down the illustrative energy landscape into their attractor basins while the web shows sparse activation and the energy trace falls. Homeostasis: total strength is held at the cap, weak incidental links fade and are pruned, and quiet pulses dim the web. An MP4 version is at [assets/2126_hebbian_hopfield_simulation.mp4](assets/2126_hebbian_hopfield_simulation.mp4).*

### 7.2 Energy landscape

![3D energy landscape with marble trajectories from noisy cues into attractor basins](assets/2126_hebbian_energy_landscape.png)

*Figure 1 (illustrative toy simulation). The surface is a smooth illustrative landscape with one well per stored pattern (P1–P4). Each trajectory is the sequence of simulated recall states, placed on the plane by its overlap with the four patterns (low overlap sits near the central ridge, full overlap at the pattern's well). White dots are noisy cues; stars are settled states.*

### 7.3 Hebbian web before and after homeostasis

![Hebbian mycelial web after storage and after homeostasis](assets/2126_hebbian_web_final.png)

*Figure 2 (illustrative toy simulation). Left: after storage, with strong co-firing edges and weak incidental links (dashed lavender). Right: after 40 homeostasis cycles, the weak links have been pruned and the strong links kept. Edge brightness and thickness scale with Hebbian strength. Grey threads are faint background links drawn for the mycelial look only.*

### 7.4 Energy descent and recall overlap

![Energy descent and recall overlap per cue over asynchronous update steps](assets/2126_hebbian_energy_descent.png)

*Figure 3 (illustrative toy simulation). Left: Hopfield energy per cue at each asynchronous update; every update lowers the energy. Right: overlap with the target pattern, rising from 0.67 to 1.00.*

### 7.5 Sparsity

![Active nodes per pattern, noisy cue and recalled state](assets/2126_hebbian_sparsity.png)

*Figure 4 (illustrative toy simulation). Active nodes out of 64. Stored patterns, noisy cues and recalled states each have 6 active nodes; the cues keep 6 because 2 active nodes were dropped and 2 inactive ones switched on.*

### 7.6 Homeostasis

![Total connection strength vs cycle with cap line, and connections alive over cycles](assets/2126_hebbian_homeostasis.png)

*Figure 5 (illustrative toy simulation, toy parameters). Top: total positive connection strength per cycle, with the Rule 1 cap, scaling events, removal events and quiet pulses marked. Bottom: number of connections alive (log scale), falling as weak links are pruned.*

## 8. Next steps

1. Review and decide on the pivot, including how recursion levels and the 30% reflection blend carry over.
2. If adopted, prototype Stage 2 as Hebbian local potentiation plus sparse attractor dynamics with the three homeostasis rules, and choose the cap, window and decay constants.
3. Measure capacity and spurious-attractor rates on sparse patterns.
4. Decide how compression-ratio reporting relates to use-based pruning (Rule 2).
5. Define how a reward signal would modulate Hebbian updates ahead of Stage 3.

---

*Design document. Toy-simulation figures are illustrative only. Contrast baseline: [inaugural Fractal Seed sandbox report](2026-12-16_2116_fractal-seed-sandbox-report.md).*
