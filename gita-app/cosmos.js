// The night sky behind every screen: slow stars, nebulae and a turning galaxy on one small canvas.
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const TINT = ["255,255,255", "207,224,255", "255,231,184"];

function glow(size, stops) { // a soft round light, drawn once and reused
  const c = document.createElement("canvas"); c.width = c.height = size;
  const g = c.getContext("2d"), r = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [at, colour] of stops) r.addColorStop(at, colour);
  g.fillStyle = r; g.fillRect(0, 0, size, size); return c;
}
function spiral(size) {
  const c = document.createElement("canvas"); c.width = c.height = size; const g = c.getContext("2d"); g.translate(size / 2, size / 2);
  const dot = glow(32, [[0, "rgba(190,200,255,.5)"], [1, "rgba(150,130,255,0)"]]);
  for (let i = 0; i < 420; i++) {
    const a = Math.random() * 7, r = size * 0.05 * Math.exp(a * 0.31), w = 0.35 * Math.random(), t = a + (i % 2) * Math.PI + w, s = 5 + Math.random() * 14;
    g.globalAlpha = 0.5 * Math.random() * Math.max(0, 1 - r / (size / 2)); g.drawImage(dot, Math.cos(t) * r - s / 2, Math.sin(t) * r - s / 2, s, s);
  }
  g.globalAlpha = 0.6; g.drawImage(glow(64, [[0, "rgba(255,226,170,.9)"], [1, "rgba(255,190,110,0)"]]), -size * 0.09, -size * 0.09, size * 0.18, size * 0.18);
  return c;
}

export function cosmos(canvas) {
  const g = canvas.getContext("2d", { alpha: false }); if (!g) return;
  const clouds = [["91,47,160", 0.4, 0.25, 0.3, 1.1], ["31,95,174", 0.34, 0.8, 0.62, 1.0], ["168,100,31", 0.22, 0.45, 0.95, 0.8]]
    .map(([rgb, a, x, y, s], i) => ({ x, y, s, i, pic: glow(128, [[0, `rgba(${rgb},${a})`], [1, `rgba(${rgb},0)`]]) }));
  const galaxy = spiral(360), spark = TINT.map(c => glow(24, [[0, `rgba(${c},1)`], [0.25, `rgba(${c},.7)`], [1, `rgba(${c},0)`]]));
  // Near stars are larger and move faster than far ones, like depth.
  const stars = Array.from({ length: 130 }, () => { const z = Math.random() ** 3; return { x: Math.random(), y: Math.random(), z, r: 1.1 + 3.6 * z, c: spark[Math.floor(Math.random() * 3)], p: Math.random() * 6.3 }; });
  let W = 0, H = 0, last = -1e9;
  function draw(ms) {
    if (!still) requestAnimationFrame(draw);
    if (ms - last < 45 && !still) return; // about 20 pictures a second is plenty for slow movement
    last = ms; const t = ms / 1000, k = Math.min(1.5, devicePixelRatio || 1), w = innerWidth, h = innerHeight;
    if (W !== w || H !== h) { W = w; H = h; canvas.width = Math.round(w * k); canvas.height = Math.round(h * k); }
    g.setTransform(k, 0, 0, k, 0, 0); g.globalAlpha = 1; g.fillStyle = "#05050f"; g.fillRect(0, 0, w, h);
    const big = Math.max(w, h);
    for (const c of clouds) { const s = big * c.s; g.drawImage(c.pic, w * c.x + 40 * Math.sin(t * 0.05 + c.i * 2) - s / 2, h * c.y + 46 * Math.cos(t * 0.041 + c.i) - s / 2, s, s); }
    g.save(); g.globalAlpha = 0.75; g.translate(w * 0.74, h * 0.58); g.scale(1, 0.62); g.rotate(t * 0.03); g.drawImage(galaxy, -180, -180); g.restore();
    for (const s of stars) {
      const v = 2 + 9 * s.z, x = ((s.x * w - t * v) % (w + 10) + w + 10) % (w + 10) - 5, y = ((s.y * h - t * v * 0.6) % (h + 10) + h + 10) % (h + 10) - 5, r = s.r;
      g.globalAlpha = 0.62 + 0.35 * Math.sin(t * 0.9 + s.p); g.drawImage(s.c, x - r, y - r, r * 2, r * 2);
    }
  }
  if (still) { draw(0); addEventListener("resize", () => draw(0)); } else requestAnimationFrame(draw);
}
