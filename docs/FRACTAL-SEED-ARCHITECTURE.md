# Fractal Seed Architecture — Eve Brain Lab

**Date:** 2026-12-16
**Status:** Design draft — Stage 1 skeleton implemented, Stages 2-5 pending

---

## 1. Core Principle

The architecture is built on **self-similarity across scale**: the same weight pattern recurses at half the dimension at each level, so the structure at scale 64 mirrors the structure at 32 and 16. This is procedural generation over storage — the detail exists only at the resolution being evaluated, exactly as early flight simulators stored terrain-generation rules rather than terrain data (Blinn's level-of-detail work).

## 2. The FractalBlock

The self-similar computational unit:
- Same weight matrix structure at every recursion level
- Each level evaluates the pattern finer than the level above
- Local reflection at small scale, global reflection at the top — same mechanism all the way down
- No separate copy of the parent pattern; the child *is* the parent evaluated deeper

## 3. The Reflection Pass (Fold-Over)

Modeled on the looped-parameter approach (Grok 1.8T looped architecture, Dec 2026): the model's own output is run back through a second weight set before the step completes, blended at ~30% with the forward pass. This is latent reasoning — extra compute spent *inside* rather than ballooning parameter count.

## 4. The Seed Bank

Each completed run deposits a **seed**:
- Weights hash
- Reward curve
- Cloud-seeding parameters that produced it
- Parent link for genealogy tracing

Top performers are replayed as warm starts instead of random initialization. **Cross-pollinate** blends two high-scoring seeds from different propagation channels (Mandelbrot-boundary perturbation). Pruning removes the bottom 20% to bound disk growth.

## 5. The Fragrance Bank (Distillation Layer)

Compression applied to seeds, not just weights:
- Reduce a propagation to its **irreducible note** — the essence that made it work
- **Integrity checker**: compress, then fully decompress and measure drift between reconstruction and original. Within tolerance = faithful essence. Blocky = note too thin, retain more base.
- Quantifiable compression ratio per seed — the bank ranks itself: best seeds compress hardest and still reconstruct clean
- Aristotle: the whole is something besides the parts. Strip too far and you lose the context that made the note meaningful.

## 6. Ant Consensus & Stigmergy

No single unit holds the map. Pheromone trails are the memory — pathways that get used reinforce, unused ones atrophy. Information flows in every direction. The "program" is the shape of the network, not a sequence of steps.

**Circadian rhythm**: a global clock gates when reflection passes fire. The colony pulses — idle time between pulses is free compute. Collective only spends when the rhythm says so.

## 7. Fibonacci Distribution

Two modes:
- **Fixed ratio**: perfect reproducibility, every run identical — the control group for debugging
- **Evolving/drifting ratio**: the system learns which depths deserve more compression vs expansion; the learned ratio becomes part of the seed

Replication solves itself by storing the **ratio trajectory** alongside weights — cloning the path, not the final state. Drift provides a natural pruning signal.

## 8. Mycelial Substrate

The biological analog: a fungal web with no fixed inputs or outputs, nodes reinforcing used pathways. The **spore** is the compressed dormant version of the entire organism — plant it and the network reconstitutes, or it doesn't. That is the seed bank with the decompression test built in.

## 9. Model Philosophy: Small, Not Frontier

Not a traditional LLM. A few million parameters, narrow vocabulary, trained on conversational turns. Reflection pass and seed bank matter *because* every cycle is cheap enough to afford the second look. Ant logic gives consensus without attention heads everywhere.

Training data: two feeds compared head-to-head —
1. **PubMed Q&A pairs** (control group, external corpus)
2. **Agent-vs-agent conversation logs** (self-generating distribution, mirrors the roundtable architecture)

## 10. Dashboard

Real-time visual matrix of key parameters:
- Seed count
- Top-five efficiency trendline
- Genealogy depth indicator
- Compression ratios per seed
- Reward curve per channel
- Circadian pulse timing

## 11. Staged Build Plan

| Stage | Component | Status |
|-------|-----------|--------|
| 1 | FractalBlock skeleton + reflection pass + step function | Done — 64 dims, 3 levels, 64KB weights, ~33K steps/sec on CPU |
| 2 | Learning layer (next-token/next-state objective) + both data feeds | Pending |
| 3 | Reward system + seed bank + fragrance bank + integrity checker | Pending |
| 4 | Ant consensus + circadian gating + Fibonacci ratio evolution | Pending |
| 5 | Dashboard + full integration | Pending |

## 12. Open Questions

- Does the fractal recursion ratio stay constant across depths or drift? (If it drifts, that's the pruning signal.)
- Which training feed produces higher reward per reflection cycle — PubMed or agent-vs-agent?
- At what recursion depth does subdivision stop being cheaper than storing the leaf?
- Can the fragrance bank's compression ratio serve as a fitness function for the seed bank's pruning?

---

*This document captures the design conversation of 2026-12-16. Implementation follows the staged plan above.*