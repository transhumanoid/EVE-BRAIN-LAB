#!/usr/bin/env python3
"""
Build mobile-hopfield/index.html (v1.2-mobile): a single offline HTML file.

  mobile-hopfield/template.html                     markup, CSS, UI, modern-Hopfield JS port
  api/eve_engine.js                                 bipolar v1-stable JS port + nuance metrics (v1.2)
  models/bipolar_v1_stable_64n.json                 embedded inline (64 nodes, 8 patterns)
  models/bipolar_v1_stable_256n_slim.json           embedded inline (256 nodes, 20 patterns, lossless)

  python3 mobile-hopfield/build_mobile.py           write mobile-hopfield/index.html
  python3 mobile-hopfield/build_mobile.py --check   exit 1 if index.html is out of date
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "index.html"


def build() -> str:
    html = (HERE / "template.html").read_text(encoding="utf-8")
    eng = (ROOT / "api" / "eve_engine.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    html = html.replace("/*EVE_ENGINE*/", "/* inlined from api/eve_engine.js */\n" + eng)
    w64 = json.loads((ROOT / "models" / "bipolar_v1_stable_64n.json").read_text())
    w256 = json.loads((ROOT / "models" / "bipolar_v1_stable_256n_slim.json").read_text())
    emb = json.dumps({"full64": w64, "slim256": w256}, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*EMBEDDED_WEIGHTS*/", "const EMBEDDED = " + emb + ";")
    for bad in (r"<script[^>]+src=", r"<link[^>]+href=", r"@import", r"url\("):
        if re.search(bad, html):
            raise SystemExit("external reference left in build: " + bad)
    if len(html.encode()) >= 500_000:
        raise SystemExit("size budget exceeded")
    return html


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args(argv)
    html = build()
    if a.check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == html
        print("up to date" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(html.encode())} bytes)")


if __name__ == "__main__":
    main()
