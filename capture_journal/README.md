# capture_journal/ — Eve Brain Lab capture layer (v1.2)

An **append-only lab instrument log** of interesting settled states from the Hopfield cores. It is **not** a personal or project journal and has no connection to any other journal folder. It holds only network statistics: state sparklines, metric values and template sentences.

| File | Committed? | What |
|---|---|---|
| `entries.jsonl` | **no** (git-ignored) | Runtime log, one JSON object per line, appended by `core/capture.py`, which the API runs on `POST /recall_trace` |
| `JOURNAL.md` | **no** (git-ignored) | The same entries as readable Markdown, with NOVEL findings highlighted |
| `sample_entries.jsonl`, `SAMPLE_JOURNAL.md` | yes | 8 entries from measured test runs on `models/bipolar_v1_stable_64n.npz` (default thresholds) |

Override the folder with `EVE_CAPTURE_DIR`. Turn capture off with `EVE_CAPTURE=0`. Tune it with `EVE_CAPTURE_CONFIG='{"arousal_min":0.5,"capture_all_locks":false,"capture_non_exact":true,"novel_frac":0.2}'`. The API serves `GET /journal?limit=N` and `GET /journal/novel?limit=N`. The in-browser (Mac, local) mode keeps entries in localStorage under `eve-capture-journal-v1` and exports them as JSONL or MD.

## When a run is captured ("interesting")

A run is captured if any of these hold:

- the event is `settled` (converged, but not onto a stored pattern) or `max_sweeps` (`capture_non_exact`)
- peak arousal ≥ `arousal_min` (default 0.5)
- the run is NOVEL
- every `lock`, but only if `capture_all_locks` is set

Clean cues (zero arousal, instant lock) are not captured by default.

**NOVEL**: `div_nearest_signed ≥ novel_frac × n` (default 0.20). The settled state then differs in at least 20% of nodes from every stored pattern **and** from each pattern's mirror image −p. Mirror states are known spurious attractors, so they are flagged `mirror` instead.

## Entry schema (`eve-capture/1`)

`ts` (AEDT ISO), `source`, `core`, `version`, `n`, `m`, `cue` {`nearest`, `div_nearest`, `corruption_pct`, `state` sparkline}, `settled` {`state` sparkline, `matched_index`, `matched_overlap`}, `arousal_peak`, `arousal_trace` (sparkline over ticks), `entropy_final`, `entropy_peak`, `div_cue`, `div_nearest`, `div_nearest_signed`, `sweeps`, `event`, `novel`, `mirror`, `reasons`, `novel_threshold`, `summary` (a fixed English template, the same in Python and JS).

Sparklines: the **state** line has one character per 4-node block, showing how many of the 4 are +1, from `.` (0) to `#` (4), using `.:-=#`. The **arousal** line has one character per tick at 10 levels, using `" .:-=+*#%@"`.
