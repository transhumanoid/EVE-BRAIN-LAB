# Progression Entry 09 — Nuance Layer (radar orb, timeline scrubber, Mac single-file app, weights, capture journal)

| Field | Value |
|---|---|
| Entry | 09 |
| Date / time | 2026-12-17 02:55 AEDT (UTC+11) |
| Builds on | [Entry 08 — integration layer](progression-entry-08-integration-layer.md) (tag `v1.1`, commit 894d3e8) |
| Tag | `v1.2` |
| New files | `core/nuance.py`, `core/train_model.py`, `core/infer.py`, `core/capture.py`, `core/personality_stub.json`, `api/eve_engine.js`, `api/eve_viz.js`, `tools/build_mac.py`, `docs/mac/EveBrainLab.html`, `docs/mac/README.md`, `models/*` (5 files + README), `capture_journal/` (README + sample) |
| Extended in place | `api/dashboard.html` (246 → 459 lines), `api/server.py` (additive routes; `/recall` unchanged), `.gitignore` |
| Unchanged | `core/bipolar_v1_stable.py` (blob 9ba4008c, identical to `v1-stable`), `core/modern_hopfield.py` (used only via import) |
| Prepared by | Sandbox Report Archivist |

> Every number here is a measured output of the committed code on the lab box (numpy 2.5.5, Python 3.13, Node 24 / headless Chromium for the JS side), with fixed seeds. Illustrative content is labelled as such. Scratch scripts: `/workspace/sra-work/nuance/` (not committed).

---

## 1. Before and after

| | v1.1 (entry 08) | v1.2 (this entry) |
|---|---|---|
| Dashboard | API-only control panel: node grid, energy line, recall table | Same panel, extended: **radar orb** (arousal / entropy / divergence rings + node ring + flip-heat band), **3 traces on the energy chart**, **ticker-tape scrubber** with rewind, click-a-node forensic jump, **capture journal** with a novel-finding card, version banner |
| Where it runs | Needs the Docker/FastAPI server | **Local mode** (JS port of v1-stable in the page, no server) or **API mode** (same file, `?api=http://HOST:8000`) |
| Mac | — | `docs/mac/EveBrainLab.html`: one self-contained file. Double-click to run, no install |
| Weights | Regenerated per run from a seed | Committed artifacts in `models/` (npz + JSON + lossless slim JSON), fetched by the browser with offline fallback |
| Palette | Navy / cyan | Dark ink with ember (#ff6a1a) and gold (#f2b544) accents, Canopy-style. System fonts only |

![before: v1.1 dashboard](assets/progression-09_dashboard_before_v1.1.png)

*Before: v1.1 dashboard (entry 08 test screenshot).*

![after: Mac file, local mode, slim 256n weights](assets/progression-09_dashboard_after_mac_local_slim256.png)

*After: Mac single file in local mode with the slim 256-node weights (Playwright, headless Chromium). The fetch was served from the repo's own files before the push; see §7 for the real fetch.*

![radar orb close-up](assets/progression-09_dashboard_radar_orb.png)

*Radar orb mid-settle: hot inner orb (arousal 0.98), thickened breathing entropy ring, cyan divergence ring, gold/ink node ring with ember outlines on nodes that still differ from the nearest pattern, and the ember flip-heat band. The white segment is the node the test clicked.*

More screenshots: [API mode, bipolar core](assets/progression-09_dashboard_after_api_bipolar.png) · [local mode with a NOVEL finding card](assets/progression-09_dashboard_after_mac_novel.png) · [offline fallback to the embedded demo network](assets/progression-09_dashboard_mac_offline_fallback.png) · [version-mismatch banner](assets/progression-09_dashboard_version_mismatch.png)

## 2. Data flow

```mermaid
flowchart LR
    subgraph PY["Python (server side / CLI)"]
        V1["core/bipolar_v1_stable.py<br/>(unmodified, tag v1-stable)"]
        MH["core/modern_hopfield.py<br/>(import only)"]
        NU["core/nuance.py<br/>sweep-by-sweep settle wrapper<br/>entropy · divergence · arousal<br/>cross-checked vs v1.settle"]
        TM["core/train_model.py → models/*.npz / *.json / *_slim.json"]
        IN["core/infer.py<br/>load · train · recall · noisy_cue"]
        CA["core/capture.py<br/>interesting / NOVEL rules"]
        API["api/server.py (FastAPI :8000)<br/>/recall_trace · /version · /journal · /journal/novel<br/>(+ v1.1 routes unchanged)"]
        CJ[("capture_journal/<br/>entries.jsonl · JOURNAL.md<br/>(git-ignored)")]
        V1 --> NU; V1 --> TM; TM --> IN; NU --> IN
        NU --> API; MH --> API; CA --> API; API --> CJ
    end
    subgraph BR["Browser: api/dashboard.html = docs/mac/EveBrainLab.html (built by tools/build_mac.py)"]
        EN["api/eve_engine.js<br/>JS port of v1-stable + nuance + capture template"]
        BUF["Snapshot buffer<br/>300 JSON snapshots keyed ts:tick"]
        RAD["Radar orb<br/>inner: arousal · middle: entropy · outer: divergence<br/>node ring + flip-heat band"]
        SCR["Ticker-tape scrubber<br/>rewind · play · click node → last flip"]
        LS[("localStorage journal<br/>Export JSONL / MD")]
        EN --> BUF; BUF --> RAD; BUF --> SCR; SCR --> RAD; EN --> LS
    end
    GH["raw.githubusercontent.com/…/v1.2/models/<br/>slim (default) · full-fat"]
    GH -- "Local mode: fetch weights<br/>(offline/blocked → embedded demo)" --> EN
    API -- "API mode: /recall_trace snapshots,<br/>/version handshake, /journal" --> BUF
```

## 3. Metric definitions (exact)

Snapshots ("ticks") are taken every `snap_every` single-node steps and always at the end of each sweep. `snap_every = n` gives one snapshot per sweep, which is the API default. The dashboard asks for `n/16` so the orb animates smoothly within a sweep. Bipolar energy is E = −½ sᵀWs.

| Signal | Definition | Range | Visual |
|---|---|---|---|
| **ENTROPY (primary)** | Windowed per-node binary entropy: H_win(t) = (1/n) Σᵢ H₂(pᵢ), where pᵢ is the fraction of the last L snapshots in which node i is +1, H₂(p) = −p log₂p − (1−p) log₂(1−p), and L = 2·⌈n/snap_every⌉ + 1 (about two sweeps of history plus now) | 0 … 1 bit/node | Middle ring: breathing amplitude, thickness and wobble grow with H |
| Entropy (secondary) | *marginal* H₂(fraction of +1 nodes); *block-4* = Shannon entropy of non-overlapping 4-node blocks ÷ 4 | 0 … 1 | Readout only |
| **DIVERGENCE** | div_cue = Hamming(cue, state). div_nearest = min over stored patterns of Hamming(state, p_μ). div_nearest_signed also allows −p_μ (mirror-aware) | 0 … n (also shown as a fraction) | Outer ring: stretches overall with div_nearest and bulges at the nodes that differ from the nearest pattern |
| **AROUSAL** | slope = (E(t−1) − E(t)) / depth × n / Δsteps, the energy drop per sweep in units of the well depth, where depth = E(0) − mean_μ E(p_μ) (= |E at a stored pattern| for the bipolar core). arousal = 1 − exp(−max(slope, 0) / κ), κ = 0.25 | 0 … 1 | Inner orb: colour blends cool blue (#3d7fd1, flat) to hot orange (#ff6a1a, steep). Glow and pulse rate rise with arousal |
| Events | `cue`, `settling`, `lock` (converged exactly onto a stored pattern), `settled` (converged elsewhere: spurious or mixture), `max_sweeps` | — | Gold shockwave on lock. Gold/ember caps on the ticker tape |

**Why windowed per-node entropy is primary.** The marginal entropy of the +1 fraction is trivial here: every Hadamard row except the all-ones row is exactly balanced, so it reads 1.000 for every stored pattern and barely moves during settling (measured 0.990–1.000 in the screenshots). The windowed per-node measure is 0 when every node has held its value for the whole window, and it rises while nodes are still undecided. That is the "is it still thinking" signal the middle ring needs. Block entropy captures spatial texture rather than settling, so it stays a readout.

**Arousal mapping.** A drop of a quarter of the well depth in one sweep maps to 0.632. With asynchronous updates on a symmetric, zero-diagonal W, energy never rises, so slope ≥ 0 for the bipolar core: "wandering" shows as flat (cool). A negative slope (possible in principle for other cores) is kept in `arousal_raw` and never clipped there. At sub-sweep resolution, a tick with no flips has slope 0, so the per-tick arousal trace is spiky (see chart). The orb eases toward the target with a 0.45 s time constant, so changes read as mood shifts rather than jumps.

**Measured (40 runs per condition, models/bipolar_v1_stable_64n and _256n, snapshot every n/16 steps):**

| Network | Cue | Mean sweeps | Peak arousal | Peak entropy | Final entropy | Final div. to cue (frac) | Final div. to nearest (frac) | Lock rate | NOVEL rate |
|---|---|---|---|---|---|---|---|---|---|
| 64n | clean | 1.00 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| 64n | noisy 15% | 2.02 | 0.997 | 0.125 | 0.110 | 0.156 | 0.003 | 0.975 | 0.000 |
| 64n | noisy 30% | 2.35 | 0.999 | 0.237 | 0.150 | 0.291 | 0.053 | 0.725 | 0.150 |
| 64n | random cue | 2.92 | 1.000 | 0.318 | 0.069 | 0.387 | 0.259 | 0.150 | 0.475 |
| 256n | clean | 1.00 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| 256n | noisy 15% | 2.00 | 0.987 | 0.120 | 0.109 | 0.148 | 0.000 | 1.000 | 0.000 |
| 256n | noisy 30% | 2.92 | 0.996 | 0.253 | 0.043 | 0.301 | 0.003 | 0.975 | 0.000 |
| 256n | random cue | 4.72 | 0.991 | 0.350 | 0.027 | 0.421 | 0.306 | 0.050 | 0.800 |

![nuance traces](assets/progression-09_nuance_traces.png)

![nuance summary](assets/progression-09_nuance_summary.png)

Reading it: clean cues stay at zero arousal and zero entropy and lock in 1 sweep. Noisy cues run hot (peak arousal ≥ 0.987) for about one sweep. Entropy climbs while nodes flip and then decays. Divergence to the cue rises to the noise level while divergence to the nearest pattern falls to 0. Random cues run longest (2.9 sweeps at 64n, 4.7 at 256n), peak highest in entropy (0.32 / 0.35), and mostly end in non-stored states (final div. to nearest 0.26 / 0.31 of n), which is what the outer ring shows.

## 4. API changes (additive)

| Method | Route | New in v1.2 | Response |
|---|---|---|---|
| POST | `/recall_trace` | yes | `cue`, `seed`, `max_sweeps`, `snap_every` (bipolar), `capture` (default true) → `snapshots` (per tick: `t`, `sweep`, `step`, `energy`, `entropy`, `entropy_marginal`, `entropy_block4`, `div_cue`, `div_cue_frac`, `nearest`, `div_nearest`, `div_nearest_frac`, `div_nearest_signed`, `arousal_raw`, `arousal`, `flipped`, `bits`, `event`), `summary`, `depth`, `entropy_window`, `kappa`, `capture` (the journal entry or null), plus matched index, overlap, sweeps, steps |
| GET | `/version` | yes | `{"version": "v1.2", "core": …, "w_sha256": hash of loaded weights or null}` |
| GET | `/journal`, `/journal/novel` | yes | most recent capture entries (`?limit=`, max 500), novel-only variant |
| — | `/health`, `/train`, `/recall`, `/noisy_cue`, `/evaluate` | unchanged | `/recall` still returns the same 13 keys. `/health` now reports `"version": "v1.2"` |

Bipolar `/recall_trace` runs `nuance.trace_bipolar`, which replays v1's update rule and RNG consumption and **raises if the final state, sweeps or steps differ from `v1.settle`** on the same seed. The modern core gets one snapshot per softmax update via `nuance.trace_from_states`, with depth = E(0) − mean E(p_μ) under the modern energy.

**curl tests (both cores, 64 nodes, 8 orthogonal patterns, seed 7):** /health, /version, /train, /noisy_cue, /recall, /recall_trace, /journal, /journal/novel and /evaluate all returned 200. A malformed cue returned 422. The bipolar `/train` hash `08410f08…` equals the committed `models/bipolar_v1_stable_64n` w_sha256, so the server and the artifact hold the same W. Noisy-15% cue on pattern 3: bipolar locked in 2 sweeps (33 ticks at snap_every 4, peak arousal 1.000, final entropy 0.100). Modern locked in 2 updates (3 ticks, peak arousal 0.931). Both were captured with the reason `high_arousal`.

## 5. Visual layer and timeline scrubber

- **Radar orb** (`api/eve_viz.js`, canvas 2D, 60 fps loop). Radii as fractions of R: inner orb ≤ 0.30 (arousal), middle ring 0.46 (entropy), outer ring 0.66 + bulges (divergence), topography heat band 0.78–0.85, node ring 0.86–0.96 (one segment per node, node 0 at 12 o'clock, clockwise). Idle shows a slow breathing cadence of about 4.5 s. Lock-in fires a 0.9 s gold shockwave. All three signals ease with τ = 0.45 s.
- **Two audiences.** A mood word at top left ("calm · breathing", "curious", "excited!", "locked in!", "found something new-ish") and the living orb serve a child. Three labelled readouts (value, slope in well-depths per sweep, marginal and block-4 entropy, Hamming to cue and to nearest with pattern index and mirror-aware distance) serve a scientist.
- **Stub fidelity (working, visible):** the topography heatmap is the ember band of recent flip heat per node (exp(−Δticks/10) within the current run). Arousal colouring is applied to the orb, to the energy-line segments on the chart and to the ticker-tape bars.
- **Chart:** energy (left axis, coloured by arousal per segment) plus entropy (amber), divergence to cue (cyan) and divergence to nearest (cyan dashed) on a 0..1 right axis.
- **Ticker tape:** a rolling buffer of **300** JSON snapshots. Each is keyed `ts:tick` and holds the full ring state, the state bits and the flipped node list. Under the radar sits a thin filmstrip canvas: bar height = entropy, colour = arousal, cyan tick = divergence to nearest, gold/ember caps = lock/settled, gold rule = run boundary. A range slider sits under it, with ◀◀ rewind (replays the mood in reverse), ▶ play, pause and latest controls, and a monospace terminal line (`[run 1 · t 016 · sweep 1.000 · step 0256] E=… H=… A=… Dcue=… Dnear=…(#k) flipped:…`).
- **Forensic rewind:** clicking a node-ring segment, or a cell in the live grid, jumps to the snapshot where that node last flipped.

## 6. Mac-native single file

- `docs/mac/EveBrainLab.html` (61,903 bytes) is **generated** by `tools/build_mac.py` from `api/dashboard.html` + `api/eve_engine.js` + `api/eve_viz.js`. The build inlines the two scripts, flips `EVE_CONFIG.mode` to `local`, and refuses to build if any `<script src>` or `<link href>` remains. `--check` verifies the committed file matches. There is no CDN and no web font, only system font stacks. The only URLs in the file are the API default (`http://localhost:8000`) and the optional weights base (`https://raw.githubusercontent.com/transhumanoid/EVE-BRAIN-LAB/v1.2/models/`).
- **Install:** drag it to the Desktop or Applications and double-click. See [docs/mac/README.md](../mac/README.md). The optional `.app` wrapper (nativefier/Electron) was skipped in favour of the single file, per the brief.
- **Modes:** Local (default for the Mac file) or API (default for `api/dashboard.html`, kept backward-compatible). `?api=http://HOST:8000` forces API mode, `?local=1` forces local, `?wsrc=slim256|full256|full64|embedded` picks the weights source.
- **JS engine** (`api/eve_engine.js`): W from integer numerators (PᵀP, zero diagonal) ÷ m. Asynchronous sign settling with the tie rule "field 0 keeps the current sign". Stops after a sweep with no change. Orthogonal Sylvester–Hadamard patterns (random column signs, random rows, random row signs) by default, plus random mode. Metrics and the capture template are identical to Python.
- **Seeds and RNG:** numpy's PCG64 is not ported. The JS side uses **mulberry32**, which `core/nuance.py` (`Mulberry32`) implements bit for bit. Python `rng="mulberry32"` therefore reproduces the browser's visiting order exactly. Embedded demo patterns generated in the browser are **not** the numpy patterns for the same seed. Load the GitHub weights for identical networks.

### JS ↔ Python parity (measured)

| Test | Result |
|---|---|
| mulberry32 stream and Fisher–Yates permutation, Python vs JS | identical |
| 64n (m = 8), 60 cues (clean, 15/30/40% noise, random), same seed, mulberry32 order, v1 float W in Python | settled state **60/60**, sweeps and steps 60/60, every snapshot field equal in **60/60** runs (3,384 snapshots), max float diff 1.7e-16 |
| 256n (m = 20), 60 cues, same setup | settled state 57/60, sweeps and steps 56/60, all snapshots equal 46/60 |
| 256n with exact integer fields in Python (`infer.py --fields integer`) | settled state and steps **60/60** |
| Cause of the 256n differences | with m = 20, 1/20 is not exact in float64. In 2,000 random states, 2.31% of fields are exact ties (integer field 0), and v1's float W leaves a nonzero residual at 97.9% of them (max 6.8e-15). v1 therefore breaks those ties by rounding noise, while JS applies the stated rule (keep sign). At m = 8 (64n), ties are 7.37% of fields with zero residual, so there is no difference. |
| numpy order (server) vs mulberry32 order (browser), same cue | exact-recall agreement: clean and low-noise cues identical (64n: 13/13 clean, 13/13 at 15%. 256n: 17/17 clean, 17/17 at 20%). Hard cues differ as expected (64n 30%: 9 vs 8 exact. 256n 35%: 13 vs 16) |
| Browser (Playwright) vs `infer.py`: same cue (pattern 5, 25% noise), settle seed 11, on slim256 / full256 / full64 | identical settled state and matched pattern #5 in all three, with `--rng mulberry32` (integer and float fields). That cue also gave the same state with numpy order |

## 7. Trained weights, train/infer, fetch with fallback

**Artifacts** (`models/`, details in [models/README.md](../../models/README.md)):

| File | Bytes | SHA-256 |
|---|---|---|
| `models/bipolar_v1_stable_64n.npz` | 36,776 | `ffb2984f63e0909a582a173a6572302dbd45dfa01a96f677e26f6abe9f2fc526` |
| `models/bipolar_v1_stable_64n.json` | 11,250 | `059a8a3f479868eb495bdf004da3b166114e29cea00c81d5ead3370b6c390789` |
| `models/bipolar_v1_stable_256n.npz` | 532,904 | `06f532f662b2e614b43e280de94b2fa30993fd5e4745e226d426eb07e57005ba` |
| `models/bipolar_v1_stable_256n.json` | 174,581 | `6e2034dd0f30038f3922038e9c7d3f56c47eca8cbae74c79d55d48cb66154f25` |
| `models/bipolar_v1_stable_256n_slim.json` | 45,104 | `bb22e2e6cfd99199113c40e3f660fe40657dbb4ceaad74ee6c6cc3e4e6051c31` |

W fingerprints (float64, C order): 64n `08410f084555664170e0eea91560e4617dc5e78ed7be7d55783c8f4197886bed` · 256n `a4616bc78e21da2bcaef8d4ef4951c96f0ad2fead0b848bc1eb054b449b17344`. Both are orthogonal, seed 7: 64n has 8 patterns and 256n has 20. Self-check exact recall is 1.000 clean and 1.000 at 15% noise for both.

**Format.** The npz is `np.savez` (uncompressed) with `W`, `patterns` (int8), `n`, `m`, `mode`, `seed`, `version`, `format`, `w_sha256`, `created` and the self-check values. The JSON sidecar holds the same metadata plus exact integer weights (`W = W_numerators / W_denominator`). The slim JSON holds base64 int8 upper-triangle numerators and bit-packed patterns.

**Slim vs full (quantisation):** the slim file is **exactly lossless**, not approximately. PᵀP is integer-valued and |PᵀP|ᵢⱼ ≤ m = 20 fits int8, so the dequantised W is bit-identical to v1's float64 W (max |ΔW| = 0, same w_sha256) at 26% of the full JSON size. Recall over 300 cues (60 each: clean, 10/20/30% noise, plus 30 at 40% and 30 random), same seeds: **Python 300/300 identical, JS 300/300 identical**. For comparison, a genuinely reduced-precision **float16** W (measured, not committed) had max |ΔW| = 1.95e-4 and only 269/300 identical settled states, with the exact-recall outcome changed on 7/300 cues. It was rejected, because float16 changes the dynamics through tie-breaking.

**Usage:**

```bash
python3 core/train_model.py                                              # 64n, 8 patterns, orthogonal, seed 7 → models/bipolar_v1_stable_64n.{npz,json}
python3 core/train_model.py --nodes 256 --patterns 20 --seed 7 --slim    # + models/bipolar_v1_stable_256n_slim.json
python3 core/infer.py info
python3 core/infer.py noisy --k 3 --noise 0.15 --seed 1
python3 core/infer.py recall --k 3 --noise 0.15 --seed 1                 # locked onto #3 in 2 sweeps (measured)
python3 core/infer.py --model models/bipolar_v1_stable_256n_slim.json recall --k 5 --noise 0.2
python3 core/infer.py recall --cue "+-+-…" --rng mulberry32 --fields integer   # browser-identical settle
python3 -c "import sys; sys.path.insert(0,'core'); import infer; print(infer.recall(infer.noisy_cue(2, 0.15))['exact'])"
```

`import infer` does no work at import (measured 0.08 s including numpy, with an empty model cache). The model loads lazily on first use.

**Fetch with fallback (browser, local mode):** the default source is the slim 256n file from `https://raw.githubusercontent.com/transhumanoid/EVE-BRAIN-LAB/v1.2/models/`, with full-fat 256n and full-fat 64n as alternatives. The request has an 8 s timeout. Any failure (offline, CORS, HTTP error, timeout) falls back to the embedded demo network, which is generated in the page from the Nodes/Patterns/Seed/Mode fields (default 64 × 8, orthogonal, seed 7). The "weights:" badge shows the active source and the reason for any fallback. Loaded files are verified before use: the JSON numerators must equal PᵀP recomputed from the patterns, and slim numerators are checked entry by entry.

## 8. Version handshake

- The UI embeds `EVE_CONFIG.version = "v1.2"`. In API mode it calls `GET /version` after `/health`. If the version differs, or the route is missing (a pre-v1.2 server), it shows a banner: **"Version mismatch: embedded v1.2 vs server vX. Results not comparable."**
- When a fetched weights file's `version` differs from the embedded version, it shows the banner "Weights file version vX differs from embedded v1.2. Results not comparable."
- Tested: a matching server (no banner, pill "ui v1.2 · server v1.2"). A mismatch faked with a test-only launcher that monkeypatched `VERSION = "v1.1-fake"` (not committed; banner shown). A weights file rewritten in flight to `"v1.1-fake"` (banner shown).

## 9. Capture layer (capture journal)

- `core/capture.py` is used by `/recall_trace`. It appends one JSON line per interesting run to `capture_journal/entries.jsonl` and a Markdown block to `capture_journal/JOURNAL.md`. Both are git-ignored, written only by appending, and kept in their own folder separate from any personal or project journal. Format and schema: [capture_journal/README.md](../../capture_journal/README.md).
- **Interesting (tunable via `EVE_CAPTURE_CONFIG`):** event `settled`/`max_sweeps` (`capture_non_exact`, default on), peak arousal ≥ `arousal_min` (0.5), NOVEL, or every lock (`capture_all_locks`, default off). Clean cues are therefore not logged.
- **NOVEL:** `div_nearest_signed ≥ novel_frac × n`, default **0.20**. The state must differ in at least 20% of nodes from every stored pattern and every mirror −p. Mirror states are flagged `mirror`, not novel. For reference, a 3-pattern mixture of orthogonal patterns sits at exactly 25% of n. NOVEL entries get a highlighted `> **NOVEL FINDING.**` block in JOURNAL.md and a gold card in the dashboard.
- **Summary template** (no model, no free text), for example: *"A cue 16% corrupted from pattern 0 locked onto pattern 0 in 2 sweeps; arousal high (0.99), entropy settled to 0.12 bits."* Each entry also carries a state sparkline (one character per 4-node block) and an arousal sparkline over the run. Python and JS produce identical entries: 60/60 on the same traces, every field except the timestamp.
- **Measured NOVEL behaviour (default thresholds):**

| Network | Cue | Runs | NOVEL | Notes |
|---|---|---|---|---|
| 64n orthogonal, 8 patterns | clean | 40 | 0 | 0 captured (not interesting) |
| | noisy 15% | 80 | 0 | all locked; all captured for high arousal |
| | noisy 30% | 80 | 15 | 31 settled off-pattern (16 at 8/64, 15 at 16/64) |
| | random | 200 | 107 | 180 settled off-pattern: 26 mirrors, 42 at 8/64 (below threshold), 102 at 16/64 |
| 256n orthogonal, 20 patterns | noisy 20% | 60 | 0 | all locked |
| | random | 60 | 55 | mostly at 64/256 (25%) and 72–92/256 |
| 64n **random mode**, 12 patterns | noisy 15% | 120 | 26 | 80 settled off-pattern (beyond capacity, consistent with entry 08) |
| | random | 120 | 46 | |

- **API:** `GET /journal?limit=N` and `GET /journal/novel?limit=N`. In the browser tests, random cues produced a NOVEL card within 1–3 runs in every mode tested (local, API bipolar, API modern).
- **Mac local mode:** entries go to `localStorage` (`eve-capture-journal-v1`, capped at 2,000) and show the same novel-finding card. **Export journal (JSONL / MD)** downloads them, because a page opened from file:// cannot write files. Tested: the export produced `eve_capture_journal.jsonl` (2 lines) and `EVE_CAPTURE_JOURNAL.md`.
- **Committed sample:** `capture_journal/sample_entries.jsonl` and `SAMPLE_JOURNAL.md` hold 8 entries from measured runs on the 64n model: 2 locks, 2 plain off-pattern settles, 3 NOVEL, 1 mirror. They contain no personal data.

## 10. Testing performed

| Test | Result |
|---|---|
| `core/bipolar_v1_stable.py` blob | `9ba4008c80ac28cf47fd98f7a201750a4cb6fbe4` at both `v1-stable` and HEAD (unchanged). `core/modern_hopfield.py` unchanged |
| nuance ↔ v1.settle cross-check | built into every numpy-RNG trace (raises on divergence). It ran on every API call and every chart run without raising |
| curl, both cores | all routes 200. A bad cue returned 422 (§4) |
| Playwright A: Mac file, **all network blocked** | fell back to the embedded demo (badge: "fetch failed: Failed to fetch"). Train, noisy cue, settle, evaluate (clean 1.000, noisy 1.000) and scrubber rewind all worked. Clicking node 13 jumped to tick 16, its last flip ✔. A NOVEL card appeared after 1 random cue. JSONL/MD export worked. The only request was the blocked weights fetch. The only console error is the browser's own `net::ERR_FAILED` line for that blocked request |
| Playwright A2: Mac file, `?wsrc=embedded` | **zero network requests**, zero console errors |
| Playwright B: weights fetch served from the repo files (slim256, full256, full64) | loaded and verified, matched #5, no banner, no console errors. Browser = infer.py (§6) |
| Playwright B2: weights file with a different version | banner shown |
| Playwright C: `api/dashboard.html` → bipolar :8720, modern :8721, and the Mac file in API mode → :8720 | version pill "ui v1.2 · server v1.2", no banner. Train, noisy cue, `/recall_trace` playback, evaluate (clean 1.000, noisy 1.000), journal, node-click jump ✔, rewind ✔, NOVEL card ✔. Zero console errors |
| Playwright C: mismatch server (VERSION monkeypatched, test only) | banner "Version mismatch: embedded v1.2 vs server v1.1-fake. Results not comparable." |
| Playwright D: real fetch from raw.githubusercontent.com after the push | slim256, full256 and full64 all loaded from the v1.2 tag URL (one request each, no console errors, no banner). Browser = infer.py on the same cue in 3/3 (see the post-push note) |
| `tools/build_mac.py --check` | up to date |

## 11. Radar.html migration (honest note)

Google Drive search found **`radar.html`** (199,573 bytes, modified 2023-07-03 16:40 AEST). It was downloaded read-only to scratch. It turned out to be a **saved Chrome error page**: `chrome-error://chromewebdata/`, titled "radar.cedexis.com", showing "radar.cedexis.com is blocked" (ERR_BLOCKED_BY_CLIENT), with Chrome's built-in offline-game script. It contains no circular radar, no ring geometry and no expand/shrink logic, and it is unrelated to the lab (and not sensitive). Nothing from it was reused and it is not committed. **The polar structure (concentric rings, node segments, breathing/stretch logic) was built from scratch** in `api/eve_viz.js`. The file is credited only as the intended inspiration named in the brief.

## 12. Creativity / psychometric metrics — SPEC STUB, TODO, user input pending

**Not implemented. Definition is a design conversation.** Candidates to discuss:

1. **Novel recombination distance:** `div_nearest_signed / n` of the settled state. It already exists as the NOVEL flag, which could be graded rather than thresholded. Open question: should mixtures of k patterns (25% for k = 3 orthogonal) count as "creative" or as "confused"?
2. **Cross-pattern node signature:** nodes whose settled value agrees with several unrelated stored patterns more often than chance (per-node agreement histogram across the patterns participating in a mixture), as a creativity signature.
3. **Productive struggle:** high peak entropy followed by a lock (or a stable non-stored state) within k sweeps, separating "searching then resolving" from "stuck".
4. **Arousal under novelty:** arousal response to random or out-of-distribution cues relative to noisy in-distribution cues (the "excited about new challenges" signal).
5. **Stability of novelty:** whether a NOVEL state is a true fixed point under re-settling with other visiting orders (multiple seeds), or an order artefact.

TODO (user): choose the metrics, thresholds and any psychometric framing. Nothing in v1.2 computes these beyond the NOVEL flag.

**Personality distillation stub:** `core/personality_stub.json` is config only, with no code. Its status is "STUB — seed for future work, to be grown later" and its version is v1.2. Its purpose is to hold cue categories for future personality distillation into bipolar cue encodings. It defines four categories (`banter`, `technical_pivot`, `personal_turn`, `zero_hesitation`), each with a one-line description and 2–3 example phrases. The phrases are illustrative and were written fresh; none are quotes from any conversation, journal or personal data, and no such sources were read. A `future_encoding` TODO suggests reserving one orthogonal Hadamard row per category in a dedicated node block. The file parses as JSON in Python and Node.

## 13. Known limits

- **The API still has no authentication.** CORS is `*`. `/journal` exposes the lab capture log to anyone who can reach port 8000. Keep it on localhost or a trusted network until auth is added.
- Capture runs only on `/recall_trace`. The v1.1 `/recall` stays side-effect-free for backward compatibility.
- The browser uses mulberry32, not numpy PCG64, so local and server runs with the same seed use different visiting orders (§6). At m values that are not powers of two, v1's float W breaks exact ties by rounding noise and the JS engine does not (§6).
- Windowed entropy depends on snapshot resolution (`L = 2·ticks_per_sweep + 1`). Compare values only at the same `snap_every`. At sub-sweep resolution, arousal is spiky by construction.
- The modern core is traced per softmax update (whole-state), so its entropy window covers about 2 updates.
- Local-mode evaluation is capped at 64 cues. The localStorage journal is per browser and per file location.
- Only headless Chromium on Linux was tested. **Safari on macOS has not been tested.**
- Model files embed a creation timestamp, so re-running `train_model.py` changes their SHA-256 even though W (w_sha256) is identical.

## 14. File tree (changed in v1.2)

```text
.gitignore                                   (+ capture_journal runtime files)
api/
  dashboard.html                             (extended 246 → 459 lines)
  eve_engine.js                              NEW  JS port of v1-stable + nuance + slim loader + capture template
  eve_viz.js                                 NEW  radar orb, snapshot buffer, filmstrip, nuance chart
  server.py                                  (additive: /recall_trace, /version, /journal, /journal/novel; VERSION v1.2)
capture_journal/
  README.md                                  NEW  format, thresholds
  SAMPLE_JOURNAL.md                          NEW  8 sample entries (measured)
  sample_entries.jsonl                       NEW
core/
  capture.py                                 NEW  capture layer
  infer.py                                   NEW  load / train / recall / noisy_cue (CLI + import, lazy)
  nuance.py                                  NEW  metrics + sweep-by-sweep settle wrapper + Mulberry32
  personality_stub.json                      NEW  config-only stub (4 categories)
  train_model.py                             NEW  build + save npz / JSON / slim JSON
  bipolar_v1_stable.py                       unchanged (9ba4008c)
  modern_hopfield.py                         unchanged
docs/
  mac/EveBrainLab.html                       NEW  generated single-file Mac app
  mac/README.md                              NEW
  reports/INDEX.md                           (+ row 5)
  reports/progression-entry-09-nuance-layer.md   NEW  this entry
  reports/assets/progression-09_*.png        NEW  2 charts + 7 dashboard screenshots
models/
  README.md                                  NEW
  bipolar_v1_stable_64n.npz / .json          NEW
  bipolar_v1_stable_256n.npz / .json         NEW
  bipolar_v1_stable_256n_slim.json           NEW
tools/
  build_mac.py                               NEW
```

---

## Post-push note (added on main after tag `v1.2`, 2026-12-17 03:05 AEDT)

- Tag `v1.2` (annotated, object f29346b) points at commit `42a4a6773761d63f61495523639617368a60b45c`. This note is a follow-up commit on `main` and is not inside the tag.
- `https://raw.githubusercontent.com/transhumanoid/EVE-BRAIN-LAB/v1.2/models/bipolar_v1_stable_256n_slim.json` returned HTTP 200, 45,104 bytes, SHA-256 `bb22e2e6…` (matches), with `access-control-allow-origin: *`. The 64n JSON returned 200 with 11,250 bytes and `059a8a3f…` (matches).
- **Playwright D (real fetch, no routing):** the Mac file in local mode loaded **slim 256n**, **full-fat 256n** and **full-fat 64n** from the tag URL, each with exactly one request, zero console errors and no version banner. In all three, the browser's settled state on the test cue (noisy cue from pattern k = 5 at 25%, settle seed 11) was identical to `core/infer.py recall --rng mulberry32 --fields integer` on the same cue and model, including sweep count. The cue is noise-seeded at random per run. On the 64n run it settled onto pattern #0, identically in both.
- API-mode tests were repeated against the same servers with the same results as §10.
- **GitHub Release** [v1.2](https://github.com/transhumanoid/EVE-BRAIN-LAB/releases/tag/v1.2) carries the five model files and `EveBrainLab.html` (61,903 bytes, SHA-256 `49ba60bae4538a56629a52eb1ca6822e804d14deb93173c871d71246306ee3f3`). GitHub's asset digests match the checksums in §7.

![real fetch, slim 256n](assets/progression-09_dashboard_mac_realfetch_slim256.png)
