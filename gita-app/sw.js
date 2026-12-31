const SHELL = "gita-shell-3", AUDIO = "gita-audio-1";
const FILES = ["./", "index.html", "app.css", "app.js", "core.js", "ask.js", "krishna.js", "flute.js", "lang.js", "cosmos.js", "online.js", "manifest.webmanifest",
  "data/ch01.json", "data/slokas.json", "data/doubts.json", "data/names.json", "art/krishna.jpg", "art/smile.jpg", "art/arjuna.jpg",
  "fonts/serif-te-600.woff2", "fonts/sans-te-400.woff2", "fonts/sans-te-700.woff2", "fonts/sans-la-400.woff2", "fonts/sans-la-700.woff2",
  "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png"];
self.addEventListener("install", e => e.waitUntil(
  caches.open(SHELL).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "no-cache" })))).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("gita-") && k !== SHELL && k !== AUDIO).map(k => caches.delete(k)))).then(() => self.clients.claim())));

// iPhone audio always asks for a byte range and refuses a plain 200 reply.
async function audio(req) {
  const hit = await (await caches.open(AUDIO)).match(req.url);
  if (!hit) return fetch(req);
  const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get("range") ?? "");
  if (!m || (!m[1] && !m[2])) return hit;
  const buf = await hit.arrayBuffer(), size = buf.byteLength;
  const from = m[1] ? +m[1] : Math.max(0, size - m[2]), to = m[1] && m[2] ? Math.min(+m[2], size - 1) : size - 1;
  if (from > to) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
  return new Response(buf.slice(from, to + 1), { status: 206, headers: {
    "Content-Type": "audio/mpeg", "Accept-Ranges": "bytes", "Content-Range": `bytes ${from}-${to}/${size}`, "Content-Length": `${to - from + 1}` } });
}

// Newest copy when online, saved copy when offline or slow.
async function shell(req) {
  const cache = await caches.open(SHELL);
  const saved = await cache.match(req, { ignoreSearch: true });
  const net = fetch(req).then(r => { if (r.ok) cache.put(req, r.clone()); return r; });
  if (!saved) return net;
  net.catch(() => {});
  return Promise.race([net.then(r => (r.ok ? r : saved), () => saved), new Promise(r => setTimeout(r, 3000, saved))]);
}

self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (e.request.cache === "no-cache" && u.pathname.endsWith(".mp3")) return; // the download button
  e.respondWith(u.pathname.endsWith(".mp3") ? audio(e.request) : shell(e.request));
});
