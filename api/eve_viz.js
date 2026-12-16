/* Eve Brain Lab - nuance layer visuals (tag v1.2): radar orb, timeline buffer + filmstrip scrubber,
 * nuance chart. Zero dependencies (canvas 2D). Polar structure built from scratch: the Drive file
 * "radar.html" (2023-07-03) turned out to be a saved Chrome error page, not a radar (see entry 09).
 * Radii (fraction of R): inner orb <= 0.30 (AROUSAL) | middle ring 0.46 (ENTROPY) |
 * outer ring 0.66 + bulges (DIVERGENCE) | topography heat band 0.78-0.85 | node ring 0.86-0.96. */
(function (root) {
  "use strict";
  const TAU = Math.PI * 2, COOL = [61, 127, 209], HOT = [255, 106, 26], GOLD = "242,181,68", CYAN = "127,208,216";
  const lerp = (a, b, t) => a + (b - a) * t, mix = (c1, c2, t) => c1.map((v, i) => Math.round(lerp(v, c2[i], t)));
  const rgb = (c, a) => "rgba(" + c.join(",") + "," + (a === undefined ? 1 : a) + ")";
  function arousalColor(a, alpha) { return rgb(mix(COOL, HOT, Math.max(0, Math.min(1, a))), alpha); }
  function mood(a, h, ev) {
    if (ev === "lock") return "locked in!";
    if (ev === "settled") return "found something new-ish";
    if (a > 0.66) return "excited!";
    if (a > 0.33 || h > 0.15) return "curious";
    return "calm · breathing";
  }

  class Radar {
    constructor(canvas, onNode) {
      this.c = canvas; this.ctx = canvas.getContext("2d"); this.onNode = onNode;
      this.tgt = { A: 0, H: 0.04, D: 0, Dc: 0 }; this.disp = { A: 0, H: 0.04, D: 0, Dc: 0 };
      this.n = 64; this.bits = null; this.mm = null; this.heat = null; this.sel = -1; this.event = "idle";
      this.shock = null; this.last = performance.now(); this.t = 0;
      canvas.addEventListener("click", e => this.click(e));
      const loop = now => { this.frame(now); requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    }
    set(snap, ctx) {
      this.tgt = { A: snap.arousal, H: snap.entropy, D: snap.div_nearest_frac, Dc: snap.div_cue_frac };
      this.n = snap.bits.length; this.bits = snap.bits; this.mm = ctx.mismatch || null; this.heat = ctx.heat || null;
      if (snap.event === "lock" && this.event !== "lock") this.pulse();
      this.event = snap.event;
    }
    pulse() { this.shock = { t0: performance.now() }; }
    geom() { const W = this.c.width, H = this.c.height; return { W, H, cx: W / 2, cy: H / 2, R: Math.min(W, H) / 2 - 6 }; }
    click(e) {
      const r = this.c.getBoundingClientRect(), g = this.geom();
      const x = (e.clientX - r.left) * this.c.width / r.width - g.cx, y = (e.clientY - r.top) * this.c.height / r.height - g.cy;
      const rr = Math.hypot(x, y) / g.R; if (rr < 0.76 || rr > 0.98) return;
      let a = Math.atan2(y, x) + Math.PI / 2; if (a < 0) a += TAU;
      const i = Math.floor(a / TAU * this.n) % this.n; this.sel = i; if (this.onNode) this.onNode(i);
    }
    nodeAngle(i) { return -Math.PI / 2 + TAU * i / this.n; }
    frame(now) {
      const dt = Math.min(0.1, (now - this.last) / 1000); this.last = now; this.t += dt;
      const k = 1 - Math.exp(-dt / 0.45);   // eased: mood changes, not number jumps
      for (const key in this.disp) this.disp[key] += (this.tgt[key] - this.disp[key]) * k;
      const { A, H, D } = this.disp, ctx = this.ctx, g = this.geom(), R = g.R, n = this.n, t = this.t;
      ctx.save(); ctx.clearRect(0, 0, g.W, g.H);
      const bg = ctx.createRadialGradient(g.cx, g.cy, R * 0.05, g.cx, g.cy, R * 1.05);
      bg.addColorStop(0, "#1a140e"); bg.addColorStop(1, "#070605"); ctx.fillStyle = bg; ctx.fillRect(0, 0, g.W, g.H);
      ctx.strokeStyle = "rgba(" + GOLD + ",0.09)"; ctx.lineWidth = 1;
      for (const f of [0.3, 0.46, 0.66, 0.78, 0.86, 0.96]) { ctx.beginPath(); ctx.arc(g.cx, g.cy, R * f, 0, TAU); ctx.stroke(); }
      for (let s = 0; s < 12; s++) { const a = TAU * s / 12; ctx.beginPath(); ctx.moveTo(g.cx + Math.cos(a) * R * 0.3, g.cy + Math.sin(a) * R * 0.3); ctx.lineTo(g.cx + Math.cos(a) * R * 0.96, g.cy + Math.sin(a) * R * 0.96); ctx.stroke(); }
      const seg = TAU / n, gap = n > 128 ? 0 : seg * 0.12;
      // topography heatmap (stub fidelity): recent flip heat per node
      for (let i = 0; i < n; i++) { const h = this.heat ? this.heat[i] : 0; if (h < 0.02) continue; const a0 = this.nodeAngle(i);
        ctx.fillStyle = "rgba(255,106,26," + (0.15 + 0.75 * h).toFixed(3) + ")"; ctx.beginPath(); ctx.arc(g.cx, g.cy, R * 0.85, a0, a0 + seg - gap); ctx.arc(g.cx, g.cy, R * 0.78, a0 + seg - gap, a0, true); ctx.fill(); }
      // node ring: activations (+1 gold), mismatch vs nearest stored pattern outlined in ember
      for (let i = 0; i < n; i++) { const a0 = this.nodeAngle(i), on = this.bits ? this.bits[i] === "1" : false;
        ctx.fillStyle = on ? "rgba(" + GOLD + ",0.9)" : "#2a2118"; ctx.beginPath(); ctx.arc(g.cx, g.cy, R * 0.96, a0, a0 + seg - gap); ctx.arc(g.cx, g.cy, R * 0.86, a0 + seg - gap, a0, true); ctx.closePath(); ctx.fill();
        if (this.mm && this.mm[i]) { ctx.strokeStyle = "rgba(255,106,26,0.95)"; ctx.lineWidth = 1.5; ctx.stroke(); }
        if (i === this.sel) { ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.stroke(); } }
      // outer ring: DIVERGENCE (stretches where the state wanders from the nearest stored pattern)
      ctx.beginPath();
      const steps = Math.max(n * 2, 128);
      for (let s = 0; s <= steps; s++) { const u = s / steps, i = Math.floor(u * n) % n; let m = 0;
        if (this.mm) for (let d = -2; d <= 2; d++) m += (this.mm[(i + d + n) % n] ? 1 : 0) * (1 - Math.abs(d) / 3);
        const r = R * (0.66 + 0.05 * D + 0.035 * m * Math.min(1, D * 6) + 0.004 * Math.sin(t * 1.3 + u * TAU * 3)), a = -Math.PI / 2 + u * TAU;
        s ? ctx.lineTo(g.cx + Math.cos(a) * r, g.cy + Math.sin(a) * r) : ctx.moveTo(g.cx + Math.cos(a) * r, g.cy + Math.sin(a) * r); }
      ctx.strokeStyle = "rgba(" + CYAN + "," + (0.45 + 0.5 * Math.min(1, D * 4)).toFixed(3) + ")"; ctx.lineWidth = 2 + 4 * Math.min(1, D * 4); ctx.stroke();
      // middle ring: ENTROPY (breathing; amplitude, thickness and wobble grow with entropy)
      const breath = Math.sin(TAU * t / (4.5 - 2.5 * Math.min(1, H * 3)));
      ctx.beginPath();
      for (let s = 0; s <= 180; s++) { const a = -Math.PI / 2 + TAU * s / 180;
        const r = R * (0.46 + (0.012 + 0.05 * H) * breath + 0.03 * H * Math.sin(a * 7 + t * 2.1)); s ? ctx.lineTo(g.cx + Math.cos(a) * r, g.cy + Math.sin(a) * r) : ctx.moveTo(g.cx + Math.cos(a) * r, g.cy + Math.sin(a) * r); }
      ctx.strokeStyle = "rgba(232,163,61," + (0.45 + 0.5 * Math.min(1, H * 3)).toFixed(3) + ")"; ctx.lineWidth = 2 + 12 * Math.min(1, H * 2); ctx.stroke();
      // inner orb: AROUSAL (cool blue when flat, hot orange on steep energy descent; glow + pulse rate rise with it)
      const pr = R * (0.15 + 0.1 * A + (0.012 + 0.02 * A) * Math.sin(TAU * t * (0.22 + 2.3 * A)));
      const col = mix(COOL, HOT, A), og = ctx.createRadialGradient(g.cx, g.cy, pr * 0.1, g.cx, g.cy, pr);
      og.addColorStop(0, "rgba(255,244,222,0.95)"); og.addColorStop(0.35, rgb(col, 0.95)); og.addColorStop(1, rgb(col, 0.12));
      ctx.shadowColor = rgb(col, 0.9); ctx.shadowBlur = 12 + 60 * A; ctx.fillStyle = og; ctx.beginPath(); ctx.arc(g.cx, g.cy, pr, 0, TAU); ctx.fill(); ctx.shadowBlur = 0;
      // lock-in: sharp gold shockwave
      if (this.shock) { const u = (performance.now() - this.shock.t0) / 900; if (u > 1) this.shock = null; else {
        ctx.strokeStyle = "rgba(" + GOLD + "," + (1 - u).toFixed(3) + ")"; ctx.lineWidth = 6 * (1 - u) + 1; ctx.beginPath(); ctx.arc(g.cx, g.cy, R * (0.2 + 0.8 * u), 0, TAU); ctx.stroke(); } }
      ctx.font = Math.round(R * 0.045) + "px ui-monospace, Menlo, monospace"; ctx.fillStyle = "rgba(" + GOLD + ",0.75)";
      ctx.fillText("AROUSAL", g.cx - R * 0.09, g.cy + R * 0.36); ctx.fillText("ENTROPY", g.cx - R * 0.09, g.cy + R * 0.56); ctx.fillText("DIVERGENCE", g.cx - R * 0.12, g.cy + R * 0.76);
      ctx.font = "bold " + Math.round(R * 0.06) + "px system-ui, -apple-system, sans-serif"; ctx.fillStyle = arousalColor(A, 0.95);
      ctx.fillText(mood(A, H, this.event), 10, Math.round(R * 0.08) + 6);
      ctx.restore();
    }
  }

  class Buffer {
    constructor(max) { this.max = max || 300; this.items = []; this.runs = 0; }
    pushRun(res, meta) { const run = ++this.runs, ts = res.ts || Date.now(), out = [];
      for (const s of res.snapshots) { const it = Object.assign({ key: ts + ":" + s.t, ts: ts + s.t, run, n: s.bits.length }, meta || {}, s); this.items.push(it); out.push(it); }
      while (this.items.length > this.max) this.items.shift();
      return out; }
    lastFlip(node, before) { for (let j = Math.min(before === undefined ? this.items.length - 1 : before, this.items.length - 1); j >= 0; j--) if (this.items[j].flipped.indexOf(node) >= 0) return j; return -1; }
    heatAt(idx, n) { const h = new Float64Array(n), it = this.items[idx]; if (!it) return h;
      for (let j = idx; j >= 0 && idx - j < 40; j--) { const x = this.items[j]; if (x.run !== it.run) break; for (const i of x.flipped) if (i < n && !h[i]) h[i] = Math.exp(-(idx - j) / 10); }
      return h; }
    runSnaps(idx) { const it = this.items[idx]; return it ? this.items.filter(x => x.run === it.run) : []; }
  }

  function drawFilm(canvas, buf, cur) {
    const ctx = canvas.getContext("2d"), W = canvas.width, H = canvas.height, L = buf.items.length;
    ctx.fillStyle = "#070605"; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = "rgba(242,181,68,0.12)"; for (let y = 0.5; y < H; y += 6) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    if (!L) { ctx.fillStyle = "#9b8b72"; ctx.font = "11px ui-monospace, Menlo, monospace"; ctx.fillText("ticker tape empty: run a recall", 8, H / 2 + 4); return; }
    const bw = W / Math.max(L, 60);
    buf.items.forEach((it, j) => { const x = j * bw, h = 4 + (H - 10) * Math.min(1, it.entropy * 3);
      ctx.fillStyle = arousalColor(it.arousal, 0.9); ctx.fillRect(x, H - h, Math.max(1, bw - 0.5), h);
      ctx.fillStyle = "rgba(127,208,216,0.95)"; ctx.fillRect(x, 2 + (H - 8) * (1 - Math.min(1, it.div_nearest_frac * 2)), Math.max(1, bw - 0.5), 2);
      if (j && buf.items[j - 1].run !== it.run) { ctx.fillStyle = "rgba(242,181,68,0.8)"; ctx.fillRect(x, 0, 1, H); }
      if (it.event === "lock") { ctx.fillStyle = "#f2b544"; ctx.fillRect(x, 0, Math.max(2, bw), 4); }
      if (it.event === "settled" || it.event === "max_sweeps") { ctx.fillStyle = "#ff6a1a"; ctx.fillRect(x, 0, Math.max(2, bw), 4); } });
    if (cur >= 0) { ctx.fillStyle = "#fff"; ctx.fillRect(cur * bw + bw / 2 - 1, 0, 2, H); }
  }

  function drawNuance(canvas, snaps, upto) {
    const ctx = canvas.getContext("2d"), W = canvas.width, H = canvas.height, p = 40;
    ctx.clearRect(0, 0, W, H); if (!snaps || !snaps.length) return;
    const E = snaps.map(s => s.energy), lo = Math.min(...E), hi = Math.max(...E), span = (hi - lo) || 1, nT = Math.max(snaps.length - 1, 1);
    const X = i => p + (W - 2 * p) * i / nT, YE = e => H - p + 10 - (H - 2 * p) * (e - lo) / span, YF = f => H - p + 10 - (H - 2 * p) * f;
    ctx.strokeStyle = "#2c241a"; ctx.fillStyle = "#9b8b72"; ctx.font = "11px ui-monospace, Menlo, monospace"; ctx.lineWidth = 1;
    for (let k = 0; k <= 4; k++) { const y = YF(k / 4); ctx.beginPath(); ctx.moveTo(p, y); ctx.lineTo(W - p, y); ctx.stroke();
      ctx.fillText((lo + span * k / 4).toFixed(1), 2, y + 4); ctx.fillText((k / 4).toFixed(2), W - p + 4, y + 4); }
    ctx.fillText("energy (left) · arousal-coloured", p, 12); ctx.fillText("sweep →  " + snaps[snaps.length - 1].sweep.toFixed(2), W - p - 110, H - 4);
    const j = Math.min(upto, snaps.length - 1);
    ctx.lineWidth = 3; for (let i = 1; i <= j; i++) { ctx.strokeStyle = arousalColor(snaps[i].arousal, 1); ctx.beginPath(); ctx.moveTo(X(i - 1), YE(E[i - 1])); ctx.lineTo(X(i), YE(E[i])); ctx.stroke(); }
    const line = (f, col, dash) => { ctx.setLineDash(dash || []); ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath();
      for (let i = 0; i <= j; i++) i ? ctx.lineTo(X(i), YF(f(snaps[i]))) : ctx.moveTo(X(i), YF(f(snaps[i]))); ctx.stroke(); ctx.setLineDash([]); };
    line(s => s.entropy, "#e8a33d"); line(s => s.div_cue_frac, "#7fd0d8"); line(s => s.div_nearest_frac, "#7fd0d8", [5, 4]);
    const lg = [["entropy bits (R)", "#e8a33d"], ["div. to cue (R)", "#7fd0d8"], ["- - div. to nearest (R)", "#7fd0d8"]];
    lg.forEach((l, i) => { ctx.fillStyle = l[1]; ctx.fillText(l[0], p + 260 + i * 170, 12); });
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(X(j), YE(E[j]), 4, 0, 7); ctx.fill();
  }

  root.EveViz = { Radar, Buffer, drawFilm, drawNuance, arousalColor, mood };
})(typeof window !== "undefined" ? window : this);
