// The quiet flute behind everything. Web Audio, because iPhones ignore volume on ordinary players.
const KEY = "gita.flute";
let on = true, ctx, gain, starting, want = 0, badge;
try { on = localStorage.getItem(KEY) !== "off"; } catch { /* private mode */ }

function apply() {
  const v = on ? want : 0;
  if (badge) { badge.setAttribute("aria-pressed", on); badge.dataset.level = v; }
  if (!ctx) return;
  if (v) ctx.resume().catch(() => {});
  gain.gain.cancelScheduledValues(ctx.currentTime);
  gain.gain.setTargetAtTime(v, ctx.currentTime, v ? 0.8 : 0.25);
}
async function begin() {
  const C = self.AudioContext ?? self.webkitAudioContext; if (!C) return;
  ctx = new C(); gain = ctx.createGain(); gain.gain.value = 0; gain.connect(ctx.destination); apply();
  const r = await fetch("audio/flute.mp3"); if (!r.ok) throw new Error("flute");
  const s = ctx.createBufferSource(); s.buffer = await ctx.decodeAudioData(await r.arrayBuffer());
  s.loop = true; s.connect(gain); s.start(); if (badge) badge.dataset.ready = "yes";
}
/** 0 silent, 1 full. Call from a tap the first time. */
export function flute(level) {
  want = level;
  if (on && level && !starting) starting = begin().catch(() => { ctx?.close?.(); ctx = null; starting = null; });
  apply();
}
export function fluteButton(b) {
  badge = b; apply();
  b.onclick = () => { on = !on; try { localStorage.setItem(KEY, on ? "on" : "off"); } catch { /* private mode */ } flute(want); };
}
document.addEventListener("visibilitychange", () => { if (!ctx) return; if (document.hidden) ctx.suspend().catch(() => {}); else if (on && want) ctx.resume().catch(() => {}); });
