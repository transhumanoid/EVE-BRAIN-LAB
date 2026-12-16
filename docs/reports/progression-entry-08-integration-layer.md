# Progression Entry 08 — Integration Layer (modern Hopfield core, Docker API, dashboard)

| Field | Value |
|---|---|
| Entry | 08 |
| Date / time | 2026-12-17 00:49 AEDT (UTC+11) |
| Builds on | [Progression entry 07 — bipolar v1-stable](progression-entry-07-bipolar-v1-stable.md) (tag `v1-stable`, commit 2226dce) |
| Tag | `v1.1` |
| New files | `core/modern_hopfield.py`, `api/server.py`, `api/dashboard.html`, `docker/Dockerfile`, `docker/entrypoint.sh`, `docker-compose.yml`, `requirements.txt` |
| Unchanged | `core/bipolar_v1_stable.py` (blob 9ba4008, identical to `v1-stable`) |
| Prepared by | Sandbox Report Archivist |
| Earlier reports | [Inaugural Fractal Seed report](2026-12-16_2116_fractal-seed-sandbox-report.md) · [Hebbian/Hopfield pivot](2026-12-16_2126_hebbian-hopfield-pivot-report.md) · [Entry 07](progression-entry-07-bipolar-v1-stable.md) |

> All numbers in this entry are measured outputs of the committed code on the lab box (numpy 2.5.5, Python 3.13, CPU), with fixed seeds. Docker itself was **not** available on the box, so the container was validated but not built (Section 7).

---

## 1. How the pieces connect

- **Engine:** the bipolar v1-stable core (`core/bipolar_v1_stable.py`) is the default. The modern Hopfield core (`core/modern_hopfield.py`) is a swappable sibling with the same function names and call order.
- **Deployment target:** Docker. `docker compose up --build` builds the image `eve-brain-lab:v1-stable` locally and serves the FastAPI app on port 8000. `EVE_CORE=bipolar|modern` (or the entrypoint flag `--core`) picks the core.
- **Local control surface:** `api/dashboard.html`, a single HTML file opened directly in a browser. Its base URL defaults to `http://localhost:8000`, and it can point at **either localhost or the friend's server** (e.g. `http://HOST:8000`) by editing the URL box or opening `dashboard.html?api=http://HOST:8000`.

```mermaid
flowchart LR
    subgraph MAC["Local machine: browser"]
        D["api/dashboard.html<br/>control panel, cue grid,<br/>settling animation, energy chart"]
    end
    subgraph TARGET["Docker container: eve-brain-lab:v1-stable<br/>(localhost or the friend's server, port 8000)"]
        E["entrypoint.sh<br/>EVE_CORE or --core"]
        A["FastAPI app: api/server.py<br/>CORS enabled"]
        B["Engine: bipolar v1-stable<br/>W = P^T P / n, async sign-settling"]
        M["Swappable: modern Hopfield<br/>softmax retrieval, lse energy"]
        E --> A
        A -- "EVE_CORE=bipolar (default)" --> B
        A -. "EVE_CORE=modern" .-> M
    end
    D -- "GET /health" --> A
    D -- "POST /train" --> A
    D -- "POST /noisy_cue" --> A
    D -- "POST /recall" --> A
    D -- "POST /evaluate" --> A
```

## 2. Modern Hopfield core

Ramsauer et al. 2020, "Hopfield Networks is All You Need":

- **Energy:** E(ξ) = −lse(β, Xᵀξ) + ½ ξᵀξ + β⁻¹ log M + ½ M_max², with lse(β, z) = β⁻¹ log Σᵢ exp(β zᵢ). X holds the M stored patterns as columns; M_max is the largest pattern norm (√n for bipolar patterns). The two constant terms only shift E.
- **Retrieval:** ξ_new = X · softmax(β · Xᵀξ), iterated to a fixed point; the output is sign-binarised (+1/−1) for comparison with bipolar patterns.
- **β = 1.0** (default) on raw ±1 dot products. A β sweep (below) shows recall breaks down at small β for 64 nodes, and is stable from β = 0.25 upward in the tested cases.

**Interface compatibility with v1-stable** (v1 was read first and matched):

| Function | v1-stable | modern_hopfield | Note |
|---|---|---|---|
| `bipolar_patterns(n_nodes, n_patterns, rng, mode)` | defined | **imported from v1** | identical |
| `train_hebbian(P, ...)` | returns W (n × n, zero diagonal) | returns memory `{"X": P, "beta": β}` | no W exists in a modern Hopfield net; the memory is the pattern matrix plus β |
| `settle(x, W_or_memory, rng, max_sweeps=100)` | returns `(state, sweeps, steps)` | returns `(state, sweeps, steps)` | same order and return convention as v1. Modern: one sweep = one softmax update of all nodes; steps = sweeps × n_nodes (node updates, comparable with v1). `return_trace=True` adds `{"energy", "states"}` |
| `recall_score(final, targets)` | fraction recovered exactly | **imported from v1** | identical |

## 3. Capacity and comparison results

**Setup:** random bipolar patterns (`mode="random"`), both cores run on **identical** pattern sets and identical cues. Noisy = 15% of bits flipped (fixed count). 20 trials per point, base seed 2000; when M > 32, a random subset of 32 cues per trial is evaluated (to bound v1's pure-Python settling time). Exact recall = fraction of cues whose settled state equals the target pattern exactly. Command: `python3 core/modern_hopfield.py capacity --trials 20` (41.8 s wall time on the box).

| Nodes | Patterns M | Load M/n | Bipolar v1-stable clean | Bipolar v1-stable noisy 15% | Modern clean | Modern noisy 15% |
|---|---|---|---|---|---|---|
| 64 | 4 | 0.062 | 1.000 | 1.000 | 1.000 | 1.000 |
| 64 | 8 | 0.125 | 0.956 | 0.906 | 1.000 | 1.000 |
| 64 | 9 | 0.141 | 0.828 | 0.667 | 1.000 | 1.000 |
| 64 | 12 | 0.188 | 0.646 | 0.404 | 1.000 | 1.000 |
| 64 | 16 | 0.250 | 0.366 | 0.106 | 1.000 | 1.000 |
| 64 | 24 | 0.375 | 0.046 | 0.004 | 1.000 | 1.000 |
| 64 | 32 | 0.500 | 0.003 | 0.000 | 1.000 | 1.000 |
| 64 | 48 | 0.750 | 0.000 | 0.000 | 1.000 | 1.000 |
| 64 | 64 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 |
| 64 | 96 | 1.500 | 0.000 | 0.000 | 1.000 | 1.000 |
| 64 | 128 | 2.000 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 8 | 0.031 | 1.000 | 1.000 | 1.000 | 1.000 |
| 256 | 16 | 0.062 | 0.991 | 0.991 | 1.000 | 1.000 |
| 256 | 32 | 0.125 | 0.636 | 0.573 | 1.000 | 1.000 |
| 256 | 35 | 0.137 | 0.597 | 0.505 | 1.000 | 1.000 |
| 256 | 48 | 0.188 | 0.133 | 0.061 | 1.000 | 1.000 |
| 256 | 64 | 0.250 | 0.005 | 0.000 | 1.000 | 1.000 |
| 256 | 96 | 0.375 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 128 | 0.500 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 192 | 0.750 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 256 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 384 | 1.500 | 0.000 | 0.000 | 1.000 | 1.000 |
| 256 | 512 | 2.000 | 0.000 | 0.000 | 1.000 | 1.000 |

![Exact recall vs stored pattern count for both cores at 64 and 256 nodes, with the 0.138n line](assets/progression-08_capacity_comparison.png)

*Figure 1. Mean exact recall over 20 trials per point; identical random pattern sets for both cores; β = 1; grey line = classical capacity 0.138n (8.8 at 64 nodes, 35.3 at 256 nodes). Modern clean and noisy lines coincide at 1.0.*

**Reading the results**

- **Bipolar v1-stable** shows the classical cliff on random patterns: at 64 nodes, recall falls from 0.956 clean at 8 patterns to 0.646 at 12 and 0.046 at 24; at 256 nodes it falls from 0.991 at 16 patterns to 0.597 at 35 and 0.005 at 64.
- **Modern Hopfield** recalled every cue exactly, clean and noisy 15%, at every tested count up to **2n** (128 patterns at 64 nodes, 512 at 256 nodes). Mean settling was 2.0 softmax updates for noisy cues. **Within this range no capacity limit was reached, so these runs do not show a scaling curve (linear or otherwise) for the modern core**; they show recall holding far past 0.138n.
- **Stress test** (64 nodes, 5 trials, 32 cues, `--sizes 64 --counts 256,1024,4096`): with 15% noise, modern recall stayed at 1.000 for 256, 1,024 and 4,096 patterns (4n to 64n). With 30% noise it fell to 0.894, 0.606 and 0.087. With 40% noise it was 0.000 at all three counts. Clean recall was 1.000 throughout. The limit therefore depends strongly on cue noise: the noisy cue must stay closer to its pattern than any of the M random patterns does.

**Comparison harness** (`python3 core/modern_hopfield.py compare ...`, 20 trials, identical pattern sets, seed 3000):

| Case | Bipolar clean | Bipolar noisy | Modern clean | Modern noisy |
|---|---|---|---|---|
| 64 nodes, 6 patterns, noisy 15% | 0.983 | 0.967 | 1.000 | 1.000 |
| 64 nodes, 6 patterns, noisy 20% | 0.983 | 0.933 | 1.000 | 1.000 |
| 64 nodes, 12 patterns, noisy 15% | 0.579 | 0.333 | 1.000 | 1.000 |
| 256 nodes, 20 patterns, noisy 20% | 0.965 | 0.950 | 1.000 | 1.000 |

These use random patterns; entry 07's default orthogonal (Hadamard) mode gives the bipolar core much higher recall at the same loads.

**β sweep** (modern core, noisy 15%, 10 trials, 32 cues; `python3 core/modern_hopfield.py beta-sweep`):

| β | 64 nodes, 64 patterns | 64 nodes, 128 | 256 nodes, 256 | 256 nodes, 512 |
|---|---|---|---|---|
| 0.05 | 0.000 | 0.000 | 1.000 | 1.000 |
| 0.1 | 0.000 | 0.000 | 1.000 | 1.000 |
| 0.25 | 1.000 | 1.000 | 1.000 | 1.000 |
| 0.5 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1 | 1.000 | 1.000 | 1.000 | 1.000 |
| 2 | 1.000 | 1.000 | 1.000 | 1.000 |

## 4. API contract

| Method | Route | Request (JSON) | Response (main fields) |
|---|---|---|---|
| GET | `/health` | — | `status`, `core` (bipolar or modern), `version`, `trained`, `n_nodes`, `n_patterns`, `hash` |
| POST | `/train` | `patterns` (list of ±1 rows) **or** `n_nodes` + `n_patterns` (+ `seed`, `mode` random/orthogonal); `beta` (modern only) | `core`, `sha256` of the weight/memory bytes, `hashed` (what was hashed), `shapes`, `beta`, `patterns` |
| POST | `/recall` | `cue` (±1 list), `seed`, `max_sweeps`, `include_states` | `settled`, `sweeps`, `steps`, `energy_trace`, `final_energy`, `energy_definition`, `matched_index`, `matched_overlap`, `exact`, `converged`, `flips` (per-step changes: node, new value, step), `sweep_states` (snapshot per sweep) |
| POST | `/noisy_cue` | `k`, `noise` (fraction of bits), `seed` | `cue`, `flipped` |
| POST | `/evaluate` | `noise`, `seed`, `max_cues` | clean and noisy `exact_recall`, `mean_overlap`, `mean_sweeps`, `cues` |

Hash definitions: bipolar = sha256 of W as float64, C order; modern = sha256 of X as float64, C order, followed by β as float64. Both were checked against an independent computation. Errors: 409 when recalling before training; 422 for malformed cues or patterns. CORS allows all origins, so the dashboard works when opened from `file://`.

**Energy trace:** bipolar records E = −½ sᵀWs after each single-node flip, with the trace's per-flip record generated by an adapter that replays v1's algorithm and is cross-checked against the unmodified `v1.settle` (same seed, same final state, sweeps and steps) on every call. Modern records the Ramsauer energy after each softmax update.

## 5. Dashboard

`api/dashboard.html`: 246 lines, no build step, no external dependencies (vanilla canvas for the energy chart). Controls: base URL and Connect; node count, pattern count, seed and pattern mode; Generate & train (shows the memory hash); cue grid with click-to-flip bits, typed cues, "noisy cue from pattern k", clean pattern k, random cue; Recall with animation speed and settle seed. The settling animation replays every single-node flip (bipolar) or every softmax update (modern) on a node grid, alongside a progressive energy curve and the matched stored pattern. After each run it calls `/evaluate` and shows clean vs noisy exact recall, mean overlap and mean sweeps. A header pill shows the core from `/health`.

## 6. Run instructions

```bash
# from the repository root
docker compose up --build                 # bipolar core (default), http://localhost:8000
EVE_CORE=modern docker compose up --build # modern Hopfield core
# then open api/dashboard.html in a browser
# (or api/dashboard.html?api=http://FRIENDS-SERVER:8000 to use the friend's server)

# without Docker
pip install -r requirements.txt
EVE_CORE=bipolar uvicorn api.server:app --host 0.0.0.0 --port 8000

# core experiments (matplotlib only needed for --chart)
python3 core/modern_hopfield.py capacity --trials 20 --chart capacity.png
python3 core/modern_hopfield.py compare --n-nodes 64 --n-patterns 12
```

## 7. Testing performed and limitations

**Tested on the lab box (2026-12-17 AEDT):**

- **API:** ran `docker/entrypoint.sh` with uvicorn for both cores (bipolar default; modern via `--core modern`), and exercised every route with curl: health before and after training, recall before training (409), generated and explicit-pattern training, noisy cue, recall with traces, evaluate, malformed cue and pattern (422), and the CORS preflight.
- **Container contents:** recreated the image's `/app` layout in a clean Python 3.13 virtualenv, installed only `requirements.txt` (all pinned wheels resolved), started the entrypoint with `EVE_CORE=modern`, and ran train and evaluate.
- **Static checks:** `hadolint` on the Dockerfile (clean), `sh -n` on the entrypoint, and the compose file validated against the official compose-spec JSON schema.
- **Dashboard:** driven by headless Google Chrome via Playwright against both running APIs: connect, train, noisy cue, cell click, recall animation to settled, stats table, typed cue (valid and invalid), and an unreachable base URL. No console or page errors.

**Limitations**

- **Docker was not built or run:** the box has no Docker engine or CLI. The image has not actually been built, so the first `docker compose up --build` on the Mac is the real build test.
- **"Pullable" image:** not done. A pullable image needs a push to a registry (e.g. Docker Hub or GHCR), which was not authorised. The compose file builds `eve-brain-lab:v1-stable` locally from the repo.
- **Build context:** compose builds from the repository root with `dockerfile: docker/Dockerfile`, because the image needs `core/` and `api/` from the root; a context of `docker/` alone could not copy them.
- **Single shared state:** the API keeps one trained memory per process in RAM. It is not persisted across restarts and is shared by all clients; there is no authentication. Exposing it on a friend's server means anyone who can reach port 8000 can retrain it.
- **Capacity table:** for M > 32, each trial evaluates a random subset of 32 cues; means are over 20 trials.
- **Modern core:** no capacity limit was reached at 15% noise within the tested counts, so a scaling rate was not measured.

---

*Progression entry 08. Numbers are measured outputs of the committed code with fixed seeds.*
