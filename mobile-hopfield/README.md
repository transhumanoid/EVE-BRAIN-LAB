# Eve Brain Lab · Hopfield Mobile (v1.2-mobile)

A light, phone-runnable version of the Eve Brain Lab Hopfield project. It is **one self-contained HTML file** that works **fully offline**.

**File:** `mobile-hopfield/index.html` (about 89 KB, under the 500 KB budget)

## Use

1. Download `index.html` to your phone. On GitHub, open the file and choose **Download raw file**, or send it to yourself.
2. Open it in your phone's browser (Safari, Chrome).
3. Done. There is nothing to install.

- **Cue:** tap nodes to flip them, or use **Noisy cue from pattern k** (with k and a noise %), **Clean pattern k** or **Random cue**.
- **Network:** 64 nodes with 8 patterns (default) or 256 nodes with 20 patterns.
- **Recall path:** **Bipolar v1-stable** (asynchronous sign settling) or **Modern Hopfield** (Ramsauer softmax retrieval, β = 1).
- **Result:** a plain verdict plus two big scores.
  - **Arousal** (0–1) is the peak energy-descent speed. 1.00 means it locked on fast; 0.00 means nothing changed.
  - **Novelty** (0–1) is how far the settled state is from the nearest stored pattern or its mirror image, as a fraction of the nodes. It is flagged **NOVEL** at 0.20 or more, the same threshold as the v1.2 capture journal.
- Below the scores are the settled state (ember outlines mark nodes that differ from the nearest stored pattern) and the nearest stored pattern.

## Offline and self-contained

- All CSS and JS are inline, and only system fonts are used. There is no CDN and no server.
- The app makes **no network requests** when it loads or runs.
- The trained v1.2 weights are **embedded in the file**:
  - `models/bipolar_v1_stable_64n.json`
  - `models/bipolar_v1_stable_256n_slim.json`, the lossless slim format, which is the default 256-node source
- The file is checked on load: the weights must equal PᵀP recomputed from the patterns.
- The bipolar engine is the v1.2 port `api/eve_engine.js`, inlined unchanged. The modern path is a JS port of `core/modern_hopfield.py`.

## Optional server check (version handshake)

The app carries the version string **v1.2-mobile** and uses the **v1.2** weights format.

Open **Optional: check a server version**, type a server URL (for example `http://HOST:8000`) and press **Check**. Only then does the app call that server's `GET /version`.

- If the server reports `v1.2`, it is shown as compatible.
- Any other version shows the warning "Version mismatch: app v1.2-mobile vs server vX. Results not comparable."
- If the server can't be reached, the app says so and keeps working offline.

A phone browser may refuse to call a plain `http://` server from a file opened locally. That depends on the browser.

## Rebuild

`python3 mobile-hopfield/build_mobile.py` regenerates `index.html` from `template.html`, `api/eve_engine.js` and the two model files. `--check` verifies that the committed file is up to date. The build fails if the file reaches 500 KB or contains an external reference.

## Caveats

- Tested in headless Chromium with iPhone 13 and Pixel 5 emulation, loaded from `file://`. It has not been tested on a real phone.
- On the 256-node grid each node is about 18 px wide, which is small for tapping.
- **Modern path:** when a component of the modern state is mathematically zero (mixture states), numpy and JavaScript can round it to tiny values of opposite sign. `core/modern_hopfield.py` then keeps or flips the cue's sign differently from the browser. Measured: the settled state matched on 143, 140 and 141 of 150 cues at 64 nodes, and on 149, 147 and 147 of 150 at 256 nodes (seeds 4242, 777 and 31337). The bipolar path matched on all cues.
- The bipolar settle order uses the portable mulberry32 RNG with seed 0, the same as `core/infer.py --rng mulberry32 --fields integer`.
