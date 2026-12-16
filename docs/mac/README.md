# Eve Brain Lab — Mac app (single file)

**File:** `docs/mac/EveBrainLab.html` (one self-contained HTML file, about 62 KB, tag `v1.2`).

## Install and run (no terminal)

1. Download `EveBrainLab.html` (on GitHub: open the file, then **Download raw file**).
2. Drag it to your **Desktop** or into **Applications**.
3. **Double-click** it. It opens in Safari or Chrome. That's it.

No server, Docker, Homebrew or command line is needed. Everything (the bipolar v1-stable engine, the nuance metrics, the radar orb, the timeline scrubber and the capture journal) runs inside the page.

## What it does on open

- **Local mode** (default): it tries to download the trained 256-node network (`models/bipolar_v1_stable_256n_slim.json`, about 45 KB) from GitHub for tag v1.2. If you are offline or the download is blocked, it falls back to a small **embedded demo network** that it generates in the page, and the green or amber "weights:" badge says which one is active. The weights menu also offers the full-fat 256-node and 64-node files, or the embedded demo only (no network use at all).
- **API mode**: pick "API server" in the first menu and type the server address, or open the file with `?api=http://HOST:8000` added to the address. Use `http://localhost:8000` for the Docker container on this Mac, or the friend's server address. The page checks the server's `/version` and shows a warning banner if it is not v1.2.
- **Capture journal**: interesting runs are saved in this browser (localStorage). A web page opened from a file cannot write files, so use **Export journal (JSONL / MD)** to save a copy.

## How this file relates to `api/dashboard.html`

The Mac file is **generated**, not hand-edited: `python3 tools/build_mac.py` takes `api/dashboard.html` and inlines `api/eve_engine.js` and `api/eve_viz.js` into it, then switches the default mode to local. `python3 tools/build_mac.py --check` confirms the committed file is up to date. So the dashboard served next to the API and the Mac app are the same code.

## Optional .app wrapper: skipped

A native `.app` wrapper (nativefier or Electron) was **not** built. The brief preferred the single-file route first: zero dependencies, nothing to install, and nothing for macOS Gatekeeper to quarantine. A wrapper can be added later if a Dock icon is wanted.

## Caveats

- Tested in headless Chromium on Linux (Playwright). Not yet opened in Safari on a real Mac.
- The in-browser engine uses its own seeded RNG (mulberry32). For the same seed, its node visiting order differs from the Python server's numpy RNG. Easy cues land on the same pattern either way, but hard cues can settle differently. `core/infer.py --rng mulberry32 --fields integer` reproduces the browser exactly.
