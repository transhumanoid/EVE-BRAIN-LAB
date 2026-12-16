/* Eve Brain Lab - in-browser bipolar v1-stable engine + nuance metrics (tag v1.2).
 * Faithful JS port of core/bipolar_v1_stable.py (W = P^T P / m, zero diagonal, asynchronous
 * sign settling, tie keeps the current sign, stop after a sweep with no change) and of the
 * metrics in core/nuance.py. Zero dependencies; works in a browser (window.EveEngine) and in
 * Node (module.exports) so the Python parity test can run it.
 * RNG: numpy's PCG64 is not ported. Visiting orders, pattern signs and noise use mulberry32,
 * which core/nuance.py also implements bit-for-bit (rng="mulberry32"), so a given seed gives
 * the same visiting order in Python and in the browser.
 * Fields are computed on the exact integer numerators of W (W = Wnum / m), so ties (field 0)
 * are detected exactly. */
(function (root) {
  "use strict";
  const KAPPA = 0.25, BLOCK = 4;
  function mulberry32(seed) {
    let a = seed >>> 0;
    const random = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const permutation = n => { const p = Array.from({ length: n }, (_, i) => i);
      for (let i = n - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); const x = p[i]; p[i] = p[j]; p[j] = x; } return p; };
    return { random, permutation };
  }
  function hadamard(n) {
    if (n < 1 || (n & (n - 1))) throw new Error("orthogonal mode needs nodes = power of 2, got " + n);
    let H = [[1]];
    while (H.length < n) H = H.map(r => r.concat(r)).concat(H.map(r => r.concat(r.map(v => -v))));
    return H;
  }
  function patterns(n, m, seed, mode) {
    const g = mulberry32(seed), sg = () => (g.random() < 0.5 ? -1 : 1);
    if (mode === "random") return Array.from({ length: m }, () => Array.from({ length: n }, sg));
    if (m > n) throw new Error("orthogonal mode: cannot have more patterns than nodes");
    const H = hadamard(n), col = Array.from({ length: n }, sg), rows = g.permutation(n).slice(0, m);
    return rows.map(r => { const rs = sg(); return H[r].map((v, j) => v * col[j] * rs); });
  }
  function train(P, meta) {
    const m = P.length, n = P[0].length, num = new Int32Array(n * n);
    for (const p of P) for (let i = 0; i < n; i++) { const pi = p[i]; if (!pi) continue; const o = i * n; for (let j = 0; j < n; j++) num[o + j] += pi * p[j]; }
    for (let i = 0; i < n; i++) num[i * n + i] = 0;
    return Object.assign({ n, m, P: P.map(r => r.slice()), num, den: m, source: "embedded" }, meta || {});
  }
  function fromJSON(j, source) {
    if (j.format !== "eve-bipolar-weights/1") throw new Error("unknown weights format " + j.format);
    const md = train(j.patterns, { source: source || "json", meta: { version: j.version, seed: j.seed, mode: j.mode, w_sha256: j.w_sha256 } });
    if (j.W_denominator !== md.den || j.W_numerators.length !== md.num.length) throw new Error("weights shape mismatch");
    for (let k = 0; k < md.num.length; k++) if (j.W_numerators[k] !== md.num[k]) throw new Error("weights do not equal P^T P (index " + k + ")");
    return md;
  }
  function fieldNum(md, s, i) { let h = 0; const o = i * md.n; for (let j = 0; j < md.n; j++) h += md.num[o + j] * s[j]; return h; }
  function energy(md, s) { let e = 0; for (let i = 0; i < md.n; i++) e += s[i] * fieldNum(md, s, i); return -0.5 * e / md.den; }
  function depth(md) { let d = 0; for (const p of md.P) d -= energy(md, p); return d / md.P.length; }
  const h2 = p => (p <= 0 || p >= 1) ? 0 : -(p * Math.log2(p) + (1 - p) * Math.log2(1 - p));
  function marginalEntropy(s) { let c = 0; for (const v of s) if (v > 0) c++; return h2(c / s.length); }
  function blockEntropy(s, k) { k = k || BLOCK; const m = Math.floor(s.length / k), cnt = new Map();
    if (!m) return 0; for (let b = 0; b < m; b++) { let c = 0; for (let j = 0; j < k; j++) c = c * 2 + (s[b * k + j] > 0 ? 1 : 0); cnt.set(c, (cnt.get(c) || 0) + 1); }
    let H = 0; for (const v of cnt.values()) { const q = v / m; H -= q * Math.log2(q); } return H / k; }
  function windowedEntropy(win) { const n = win[0].length, L = win.length; let H = 0;
    for (let i = 0; i < n; i++) { let c = 0; for (const w of win) if (w[i] > 0) c++; H += h2(c / L); } return H / n; }
  function hamming(a, b) { let d = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) d++; return d; }
  function nearest(P, s) { let k = 0, best = Infinity, signed = Infinity; const n = s.length;
    P.forEach((p, i) => { const d = hamming(p, s); if (d < best) { best = d; k = i; } signed = Math.min(signed, d, n - d); }); return { k, d: best, signed }; }
  const arousal = rate => 1 - Math.exp(-Math.max(rate, 0) / KAPPA);
  function recorder(md, cue, snapEvery) {
    const n = md.n, L = 2 * Math.ceil(n / snapEvery) + 1, dep = depth(md) || 1, hist = [], snaps = [];
    let prevE = null, prevStep = 0;
    return { L, dep, snaps, add(s, e, step, flipped, event) {
      hist.push(s.slice()); if (hist.length > L) hist.shift();
      const nn = nearest(md.P, s), rate = prevE === null ? 0 : (prevE - e) / dep * (n / Math.max(step - prevStep, 1)), dc = hamming(cue, s);
      snaps.push({ t: snaps.length, sweep: Math.round(step / n * 1e6) / 1e6, step, energy: e, entropy: windowedEntropy(hist),
        entropy_marginal: marginalEntropy(s), entropy_block4: blockEntropy(s), div_cue: dc, div_cue_frac: dc / n,
        nearest: nn.k, div_nearest: nn.d, div_nearest_frac: nn.d / n, div_nearest_signed: nn.signed,
        arousal_raw: rate, arousal: arousal(rate), flipped: flipped.slice(), bits: s.map(v => v > 0 ? "1" : "0").join(""), event });
      prevE = e; prevStep = step; } };
  }
  function trace(md, cue, opt) {
    opt = opt || {}; const n = md.n, seed = opt.seed || 0, maxSweeps = opt.maxSweeps || 100, snapEvery = opt.snapEvery || n;
    const g = mulberry32(seed), s = cue.slice(), rec = recorder(md, cue, snapEvery);
    rec.add(s, energy(md, s), 0, [], "cue");
    let steps = 0, sweeps = 0, converged = false, pending = [];
    for (sweeps = 1; sweeps <= maxSweeps; sweeps++) {
      let changed = false; const order = g.permutation(n);
      for (let pos = 0; pos < n; pos++) {
        const i = order[pos], h = fieldNum(md, s, i), nv = h > 0 ? 1 : (h < 0 ? -1 : s[i]); steps++;
        if (nv !== s[i]) { s[i] = nv; changed = true; pending.push(i); }
        if ((pos + 1) % snapEvery === 0 || pos === n - 1) { rec.add(s, energy(md, s), steps, pending, "settling"); pending = []; }
      }
      if (!changed) { converged = true; break; }
    }
    if (sweeps > maxSweeps) sweeps = maxSweeps;
    const last = rec.snaps[rec.snaps.length - 1];
    last.event = !converged ? "max_sweeps" : (last.div_nearest === 0 ? "lock" : "settled");
    let k = 0, best = -Infinity; md.P.forEach((p, i) => { let o = 0; for (let j = 0; j < n; j++) o += p[j] * s[j]; o /= n; if (o > best) { best = o; k = i; } });
    return { core: "bipolar", engine: "js", settled: s, sweeps, steps, converged, matched_index: k, matched_overlap: best, exact: best === 1,
      depth: rec.dep, entropy_window: rec.L, snap_every: snapEvery, kappa: KAPPA, snapshots: rec.snaps };
  }
  function addNoise(p, noise, seed) { const g = mulberry32(seed), x = p.slice(), k = Math.round(noise * x.length);
    g.permutation(x.length).slice(0, k).forEach(i => { x[i] = -x[i]; }); return x; }

  // ---- slim weights (eve-bipolar-weights-slim/1): int8/int16 upper-triangle numerators, base64 ----
  function b64bytes(b64) { if (typeof atob === "function") { const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return u; }
    return new Uint8Array(Buffer.from(b64, "base64")); }
  function fromSlim(j, source) {
    if (j.format !== "eve-bipolar-weights-slim/1") throw new Error("unknown slim format " + j.format);
    const n = j.n, m = j.m, raw = b64bytes(j.numerators_b64), dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const w16 = /int16/.test(j.numerators_dtype), pb = b64bytes(j.patterns_b64), P = [];
    for (let r = 0; r < m; r++) { const row = []; for (let c = 0; c < n; c++) { const b = r * n + c; row.push((pb[b >> 3] >> (7 - (b & 7))) & 1 ? 1 : -1); } P.push(row); }
    const md = train(P, { source: source || "slim", meta: { version: j.version, seed: j.seed, mode: j.mode, w_sha256: j.w_sha256, slim: true } });
    let k = 0;
    for (let i = 0; i < n; i++) for (let jj = i + 1; jj < n; jj++, k++) {
      const v = w16 ? dv.getInt16(2 * k, true) : dv.getInt8(k);
      if (v !== md.num[i * n + jj] || v !== md.num[jj * n + i]) throw new Error("slim numerators do not equal P^T P at " + i + "," + jj);
    }
    if (j.W_denominator !== m) throw new Error("slim denominator mismatch");
    return md;
  }
  function load(j, source) { return j.format === "eve-bipolar-weights-slim/1" ? fromSlim(j, source) : fromJSON(j, source); }

  // ---- capture journal (same template and thresholds as core/capture.py) ----
  const CAPTURE_DEFAULTS = { enabled: true, arousal_min: 0.5, capture_all_locks: false, capture_non_exact: true, novel_frac: 0.20 };
  const STATE_CHARS = ".:-=#", LEVEL_CHARS = " .:-=+*#%@", FENCE = "\x60\x60\x60";
  const r2 = x => Math.floor(x * 100 + 0.5) / 100, pct = x => Math.floor(x * 100 + 0.5);
  const stateSpark = (bits, k) => { k = k || 4; let o = ""; for (let i = 0; i + k <= bits.length; i += k) { let c = 0; for (let j = 0; j < k; j++) if (bits[i + j] === "1") c++; o += STATE_CHARS[c]; } return o; };
  const levelSpark = (vals, w) => { w = w || 48; const st = Math.max(1, Math.ceil(vals.length / w)); let o = ""; for (let i = 0; i < vals.length; i += st) o += LEVEL_CHARS[Math.min(9, Math.floor(Math.max(0, Math.min(1, vals[i])) * 9 + 0.5))]; return o; };
  const lvl = a => a >= 0.66 ? "high" : (a >= 0.33 ? "medium" : "low");
  function aedtISO(d) { const t = new Date(d.getTime() + 11 * 3600e3).toISOString().slice(0, 19); return t + "+11:00"; }
  function buildEntry(snaps, meta, cfg, now) {
    cfg = Object.assign({}, CAPTURE_DEFAULTS, cfg || {});
    const n = snaps[0].bits.length, first = snaps[0], last = snaps[snaps.length - 1];
    const peak = snaps.length > 1 ? Math.max(...snaps.slice(1).map(s => s.arousal)) : 0;
    const novel = last.div_nearest_signed >= cfg.novel_frac * n, mirror = last.div_nearest_signed === 0 && last.div_nearest > 0, reasons = [];
    if (novel) reasons.push("novel");
    if (cfg.capture_non_exact && (last.event === "settled" || last.event === "max_sweeps")) reasons.push("non_exact");
    if (peak >= cfg.arousal_min) reasons.push("high_arousal");
    if (cfg.capture_all_locks && last.event === "lock") reasons.push("lock");
    if (!reasons.length || !cfg.enabled) return { entry: null, reasons };
    const d0 = first.div_nearest, k0 = first.nearest, sw = meta.sweeps, sws = sw + " sweep" + (sw === 1 ? "" : "s");
    const cueTxt = d0 === 0 ? "A clean cue (pattern " + k0 + ")" : (d0 / n < 0.4 ? "A cue " + pct(d0 / n) + "% corrupted from pattern " + k0 : "A near-random cue (closest pattern " + k0 + ", " + pct(d0 / n) + "% different)");
    let outTxt;
    if (last.event === "lock") outTxt = "locked onto pattern " + last.nearest + " in " + sws;
    else if (last.event === "settled") { outTxt = "settled in " + sws + " into a state " + last.div_nearest + "/" + n + " nodes (" + pct(last.div_nearest / n) + "%) from the nearest stored pattern " + last.nearest;
      if (mirror) outTxt += " (the mirror image of pattern " + last.nearest + ")";
      else if (last.div_nearest_signed < last.div_nearest) outTxt += " (" + last.div_nearest_signed + "/" + n + " counting mirror images)"; }
    else outTxt = "did not converge within " + sws;
    let text = cueTxt + " " + outTxt + "; arousal " + lvl(peak) + " (" + r2(peak).toFixed(2) + "), entropy settled to " + r2(last.entropy).toFixed(2) + " bits.";
    if (novel) text += " NOVEL: at least " + pct(cfg.novel_frac) + "% of nodes differ from every stored pattern and its mirror (" + last.div_nearest_signed + "/" + n + ").";
    const entry = { schema: "eve-capture/1", ts: aedtISO(now || new Date()), source: meta.source || "local", core: meta.core || "bipolar", version: meta.version, n, m: meta.m,
      cue: { nearest: k0, div_nearest: d0, corruption_pct: pct(d0 / n), state: stateSpark(first.bits) },
      settled: { state: stateSpark(last.bits), matched_index: meta.matched_index, matched_overlap: meta.matched_overlap },
      arousal_peak: peak, arousal_trace: levelSpark(snaps.map(s => s.arousal)), entropy_final: last.entropy, entropy_peak: Math.max(...snaps.map(s => s.entropy)),
      div_cue: last.div_cue, div_nearest: last.div_nearest, div_nearest_signed: last.div_nearest_signed, sweeps: sw, event: last.event, novel, mirror, reasons,
      novel_threshold: cfg.novel_frac, summary: text };
    return { entry, reasons };
  }
  function entryMarkdown(e) {
    const head = "### " + e.ts.replace("T", " ") + " — " + e.event.toUpperCase() + (e.novel ? " — NOVEL" : "");
    return [head, "", e.novel ? "> **NOVEL FINDING.** " + e.summary : e.summary, "", FENCE + "text", "cue     " + e.cue.state, "settled " + e.settled.state, "arousal [" + e.arousal_trace + "]",
      "n=" + e.n + " m=" + e.m + " core=" + e.core + " " + e.version + " sweeps=" + e.sweeps + " div_cue=" + e.div_cue + " div_nearest=" + e.div_nearest + " (signed " + e.div_nearest_signed + ") match=#" + e.settled.matched_index + " overlap=" + e.settled.matched_overlap + " reasons=" + e.reasons.join(","),
      FENCE, ""].join("\n") + "\n";
  }
  const JOURNAL_HEADER = "# Eve Brain Lab — capture journal\n\nAppend-only log of interesting settled states (lab instrument data only; not a personal journal). Times are AEDT (UTC+11). Format: capture_journal/README.md\n\n";
  const api = { fromSlim, load, CAPTURE_DEFAULTS, buildEntry, entryMarkdown, JOURNAL_HEADER, stateSpark, levelSpark, KAPPA, mulberry32, hadamard, patterns, train, fromJSON, energy, depth, h2, marginalEntropy, blockEntropy, windowedEntropy, hamming, nearest, arousal, trace, addNoise };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.EveEngine = api;
})(typeof window !== "undefined" ? window : this);
