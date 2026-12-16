#!/usr/bin/env python3
"""
Eve Brain Lab - capture layer (append-only capture journal), tag v1.2.

Records "interesting" settled states from the nuance layer. This is a lab instrument log,
completely separate from any personal or project journal. It lives in its own folder,
capture_journal/ (override with EVE_CAPTURE_DIR), and only ever APPENDS:
  capture_journal/entries.jsonl   one JSON object per line (machine-readable)
  capture_journal/JOURNAL.md      the same entries as human-readable Markdown blocks
Both runtime files are git-ignored; only sample files from measured test runs are committed.

Interesting (tunable, CaptureConfig / EVE_CAPTURE_CONFIG JSON env var):
  - event is "settled" (converged, but not onto a stored pattern)  [capture_non_exact]
  - event is "max_sweeps" (did not converge)                       [capture_non_exact]
  - peak arousal >= arousal_min (default 0.5: the network did real descent work)
  - every "lock" when capture_all_locks=True (default False, so clean cues are not logged)
  - NOVEL (always captured)
NOVEL: div_nearest_signed >= novel_frac * n (default novel_frac = 0.20), i.e. the settled
state differs from EVERY stored pattern and from every pattern's mirror image (-p) in at
least 20% of nodes. Mirror states (-p) are known spurious attractors, so they are labelled
"mirror" rather than novel. 3-pattern mixture states of orthogonal patterns sit at 25% of n.

The plain-English summary is produced by a fixed template (no model, no free text), and the
same template is implemented in api/eve_engine.js for the in-browser (localStorage) journal.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import threading
from dataclasses import dataclass
from pathlib import Path

AEDT = dt.timezone(dt.timedelta(hours=11), "AEDT")
STATE_CHARS = ".:-=#"          # popcount of each 4-node block, 0..4
LEVEL_CHARS = " .:-=+*#%@"     # 10 levels for a 0..1 signal
SCHEMA = "eve-capture/1"
FENCE = "\x60\x60\x60"


@dataclass
class CaptureConfig:
    enabled: bool = True
    arousal_min: float = 0.5
    capture_all_locks: bool = False
    capture_non_exact: bool = True
    novel_frac: float = 0.20

    @classmethod
    def from_env(cls):
        raw = os.environ.get("EVE_CAPTURE_CONFIG")
        c = cls(**json.loads(raw)) if raw else cls()
        if os.environ.get("EVE_CAPTURE", "1") == "0":
            c.enabled = False
        return c


def r2(x: float) -> float:
    """Round half up to 2 decimals (same rule as the JS engine)."""
    return math.floor(x * 100 + 0.5) / 100


def pct(x: float) -> int:
    return int(math.floor(x * 100 + 0.5))


def state_sparkline(bits: str, k: int = 4) -> str:
    return "".join(STATE_CHARS[bits[i:i + k].count("1")] for i in range(0, len(bits) - len(bits) % k, k))


def level_sparkline(vals, width: int = 48) -> str:
    vals = list(vals)
    stride = max(1, math.ceil(len(vals) / width))
    return "".join(LEVEL_CHARS[min(9, int(math.floor(max(0.0, min(1.0, v)) * 9 + 0.5)))] for v in vals[::stride])


def level(a: float) -> str:
    return "high" if a >= 0.66 else ("medium" if a >= 0.33 else "low")


def build_entry(snaps, meta: dict, cfg: CaptureConfig, now: dt.datetime | None = None):
    """Return (entry, reasons). entry is None when nothing makes the run interesting."""
    n = len(snaps[0]["bits"])
    first, last = snaps[0], snaps[-1]
    peak_a = max([s["arousal"] for s in snaps[1:]] or [0.0])
    novel = last["div_nearest_signed"] >= cfg.novel_frac * n
    mirror = last["div_nearest_signed"] == 0 and last["div_nearest"] > 0
    reasons = []
    if novel:
        reasons.append("novel")
    if cfg.capture_non_exact and last["event"] in ("settled", "max_sweeps"):
        reasons.append("non_exact")
    if peak_a >= cfg.arousal_min:
        reasons.append("high_arousal")
    if cfg.capture_all_locks and last["event"] == "lock":
        reasons.append("lock")
    if not reasons or not cfg.enabled:
        return None, reasons
    d0, k0 = first["div_nearest"], first["nearest"]
    if d0 == 0:
        cue_txt = f"A clean cue (pattern {k0})"
    elif d0 / n < 0.4:
        cue_txt = f"A cue {pct(d0 / n)}% corrupted from pattern {k0}"
    else:
        cue_txt = f"A near-random cue (closest pattern {k0}, {pct(d0 / n)}% different)"
    sw = meta["sweeps"]
    sws = f"{sw} sweep" + ("" if sw == 1 else "s")
    if last["event"] == "lock":
        out_txt = f"locked onto pattern {last['nearest']} in {sws}"
    elif last["event"] == "settled":
        out_txt = (f"settled in {sws} into a state {last['div_nearest']}/{n} nodes "
                   f"({pct(last['div_nearest'] / n)}%) from the nearest stored pattern {last['nearest']}")
        if mirror:
            out_txt += f" (the mirror image of pattern {last['nearest']})"
        elif last["div_nearest_signed"] < last["div_nearest"]:
            out_txt += f" ({last['div_nearest_signed']}/{n} counting mirror images)"
    else:
        out_txt = f"did not converge within {sws}"
    text = (f"{cue_txt} {out_txt}; arousal {level(peak_a)} ({r2(peak_a):.2f}), "
            f"entropy settled to {r2(last['entropy']):.2f} bits.")
    if novel:
        text += (f" NOVEL: at least {pct(cfg.novel_frac)}% of nodes differ from every stored pattern "
                 f"and its mirror ({last['div_nearest_signed']}/{n}).")
    now = now or dt.datetime.now(AEDT)
    entry = {
        "schema": SCHEMA, "ts": now.astimezone(AEDT).isoformat(timespec="seconds"),
        "source": meta.get("source", "api"), "core": meta.get("core", "bipolar"), "version": meta.get("version"),
        "n": n, "m": meta.get("m"),
        "cue": {"nearest": k0, "div_nearest": d0, "corruption_pct": pct(d0 / n), "state": state_sparkline(first["bits"])},
        "settled": {"state": state_sparkline(last["bits"]), "matched_index": meta.get("matched_index"),
                    "matched_overlap": meta.get("matched_overlap")},
        "arousal_peak": peak_a, "arousal_trace": level_sparkline([s["arousal"] for s in snaps]),
        "entropy_final": last["entropy"], "entropy_peak": max(s["entropy"] for s in snaps),
        "div_cue": last["div_cue"], "div_nearest": last["div_nearest"], "div_nearest_signed": last["div_nearest_signed"],
        "sweeps": sw, "event": last["event"], "novel": novel, "mirror": mirror, "reasons": reasons,
        "novel_threshold": cfg.novel_frac, "summary": text,
    }
    return entry, reasons


def entry_markdown(e: dict) -> str:
    head = f"### {e['ts'].replace('T', ' ')} — {e['event'].upper()}" + (" — NOVEL" if e["novel"] else "")
    lines = [head, ""]
    lines += [f"> **NOVEL FINDING.** {e['summary']}" if e["novel"] else e["summary"], ""]
    lines += [FENCE + "text",
              f"cue     {e['cue']['state']}",
              f"settled {e['settled']['state']}",
              f"arousal [{e['arousal_trace']}]",
              f"n={e['n']} m={e['m']} core={e['core']} {e['version']} sweeps={e['sweeps']} "
              f"div_cue={e['div_cue']} div_nearest={e['div_nearest']} (signed {e['div_nearest_signed']}) "
              f"match=#{e['settled']['matched_index']} overlap={e['settled']['matched_overlap']} "
              f"reasons={','.join(e['reasons'])}",
              FENCE, "", ""]
    return "\n".join(lines)


JOURNAL_HEADER = ("# Eve Brain Lab — capture journal\n\n"
                  "Append-only log of interesting settled states (lab instrument data only; "
                  "not a personal journal). Times are AEDT (UTC+11). Format: capture_journal/README.md\n\n")


class CaptureJournal:
    def __init__(self, folder=None, cfg: CaptureConfig | None = None):
        root = Path(__file__).resolve().parent.parent
        self.dir = Path(folder or os.environ.get("EVE_CAPTURE_DIR") or root / "capture_journal")
        self.cfg = cfg or CaptureConfig.from_env()
        self._lock = threading.Lock()

    @property
    def jsonl(self):
        return self.dir / "entries.jsonl"

    @property
    def md(self):
        return self.dir / "JOURNAL.md"

    def record(self, snaps, meta: dict):
        entry, _ = build_entry(snaps, meta, self.cfg)
        if entry is None:
            return None
        with self._lock:
            self.dir.mkdir(parents=True, exist_ok=True)
            new_md = not self.md.exists()
            with open(self.jsonl, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, separators=(",", ":")) + "\n")
            with open(self.md, "a", encoding="utf-8") as f:
                if new_md:
                    f.write(JOURNAL_HEADER)
                f.write(entry_markdown(entry))
        return entry

    def recent(self, limit: int = 20, novel_only: bool = False):
        if not self.jsonl.exists():
            return []
        rows = [json.loads(x) for x in self.jsonl.read_text(encoding="utf-8").splitlines() if x.strip()]
        if novel_only:
            rows = [r for r in rows if r.get("novel")]
        return rows[-limit:][::-1]
