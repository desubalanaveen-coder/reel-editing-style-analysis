import { chatLetters, wordAt, load, rollDay, byDate, finish, doneToday, localDay, reminder } from "./core.js";
import { leave, retell, savedName, setName, startAsk, stopSpeaking } from "./ask.js";
import { page, switchLanguage, tr } from "./lang.js";
import { cosmos } from "./cosmos.js";
import { flute, fluteButton } from "./flute.js";

const $ = id => document.getElementById(id);
const KEY = "gita.v1", CH = "01";
const store = {
  get() { try { return localStorage.getItem(KEY); } catch { return null; } },
  set(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private mode: works, forgets */ } },
};
const getJSON = async f => { const r = await fetch(f); if (!r.ok) throw new Error(`${f} ${r.status}`); return r.json(); };

let verses, state, at = 0, part = "s", repeat = false, wanted = false, under = 0, savedLabel = () => {};
const audio = new Audio();
audio.preload = "auto";
const src = (i, p) => `audio/${CH}/${String(verses[i].n).padStart(2, "0")}${p}.mp3`;

// Inside another site, or in private mode, saved progress can vanish between visits.
const keeps = window === window.top && (() => { try { localStorage.setItem("gita.try", "1"); localStorage.removeItem("gita.try"); return true; } catch { return false; } })();
const roll = (...a) => (keeps ? rollDay : byDate)(...a);

function save(s) { if (s !== state) { state = s; store.set(s); } }

function status(text) { $("status").textContent = text && tr(text); }

/** Text as separate words, numbered from `n`, so the highlight can follow the voice. */
function wordsInto(e, text, n = 0) {
  e.replaceChildren(...text.split(/(\s+)/).filter(Boolean).map(w => {
    if (!w.trim()) return w;
    const b = document.createElement("span"); b.className = "w"; b.dataset.n = n++; b.textContent = w; return b;
  }));
  return n;
}
let lit = "", handScroll = -1e9;
for (const e of ["wheel", "touchmove"]) addEventListener(e, () => handScroll = performance.now(), { passive: true });
/** Light the word being said, in Telugu and in English letters. */
function follow() {
  const times = verses?.[at]?.[part === "s" ? "st" : "mt"], begun = wanted || audio.currentTime > 0;
  const k = times && begun ? wordAt(times, audio.currentTime + 0.04) : -1, key = `${at}${part}${k}`;
  if (key !== lit) {
    lit = key;
    document.querySelectorAll(".w.now").forEach(e => e.classList.remove("now"));
    const now = k < 0 ? [] : [...document.querySelectorAll(part === "s" ? "#sloka .w,#slokaChat .w" : "#meaning .w,#meaningChat .w")].filter(e => +e.dataset.n === k);
    now.forEach(e => e.classList.add("now"));
    // Keep the word on screen, unless the listener is scrolling by hand.
    const seen = e => { const r = e.getBoundingClientRect(); return r.top > 70 && r.bottom < innerHeight - 90; };
    if (now.length && !$("listen").hidden && !now.some(seen) && performance.now() - handScroll > 5000)
      now[0].scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }
  if (wanted && !document.hidden) requestAnimationFrame(follow); else following = false;
}
let following = false;
const startFollow = () => { if (!following) { following = true; requestAnimationFrame(follow); } };

function draw() {
  const v = verses[at], today = at === state.today;
  $("heading").textContent = today ? tr("నేటి శ్లోకం") : tr("శ్లోకం {}", v.n);
  $("where").textContent = today ? tr("అధ్యాయం 1, శ్లోకం {}", v.n) : tr("అధ్యాయం 1");
  let n = 0; lit = "";
  $("sloka").replaceChildren(...[v.speaker, ...v.lines].filter(Boolean).map((l, i) => {
    const p = document.createElement("p"); n = wordsInto(p, l, n);
    if (v.speaker && !i) p.className = "who";
    return p;
  }));
  wordsInto($("slokaChat"), v.lines.map(chatLetters).join("\n"), v.speaker ? v.speaker.split(/\s+/).length : 0);
  wordsInto($("meaning"), v.meaning); wordsInto($("meaningChat"), chatLetters(v.meaning));
  $("prev").disabled = at === 0; $("next").disabled = at === verses.length - 1;
  $("goToday").hidden = today;
  [...$("list").children].forEach((b, i) => {
    b.classList.toggle("on", i < state.next);
    if (i === at) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  });
  if ("mediaSession" in navigator && self.MediaMetadata)
    navigator.mediaSession.metadata = new MediaMetadata({
      title: `శ్లోకం 1.${v.n}`, artist: "భగవద్గీత", album: "అర్జున విషాద యోగం",
      artwork: [{ src: "icons/icon-512.png", sizes: "512x512", type: "image/png" }],
    });
  drawPlay();
}

function drawPlay() {
  document.querySelector(".scene").classList.toggle("lit", wanted);
  const soft = wanted && part === "t" ? 0.17 : 0; // under the Telugu meaning, never under the chanting
  if (!$("listen").hidden && soft !== under) flute(under = soft);
  $("playicon").setAttribute("d", wanted ? "M7 5h4v14H7zM13 5h4v14h-4z" : "M8 5v14l11-7z");
  $("play").setAttribute("aria-label", tr(wanted ? "ఆపండి" : "వినండి"));
  const f = audio.duration ? 100 * audio.currentTime / audio.duration : 0;
  $("barS").style.width = (part === "s" ? f : 100) + "%";
  $("barT").style.width = (part === "t" ? f : 0) + "%";
}

function cue(i, p) { at = i; part = p; audio.src = src(i, p); audio.playbackRate = audio.defaultPlaybackRate = state.slow ? 0.8 : 1; }

function play() {
  wanted = true; stopSpeaking(); status("");
  if (audio.error || !audio.src) cue(at, part);
  audio.play().catch(e => { if (e.name !== "AbortError") failed(); });
  drawPlay();
}
function pause() { wanted = false; audio.pause(); drawPlay(); }
function failed() {
  if (!wanted) return;
  wanted = false; drawPlay();
  status("ఆడియో రాలేదు. ఇంటర్నెట్ చూసి మళ్లీ నొక్కండి.");
}
function show(i, start = wanted) {
  if (i < 0 || i >= verses.length) return;
  status(""); cue(i, "s"); draw();
  if (start) play();
}

audio.addEventListener("ended", () => {
  if (part === "s") { cue(at, "t"); play(); return; }
  save(finish(state, at));
  if (repeat) { show(at, true); return; }
  wanted = false; const heardToday = at === state.today && doneToday(state);
  cue(at, "s"); draw();
  status(heardToday ? (state.next >= verses.length ? "ఈ అధ్యాయం పూర్తయింది!" : "నేటి శ్లోకం పూర్తయింది. రేపు మళ్లీ కలుద్దాం.") : "");
});
audio.addEventListener("error", failed);
audio.addEventListener("timeupdate", drawPlay);
for (const e of ["playing", "seeked", "timeupdate", "emptied"]) audio.addEventListener(e, startFollow);
document.addEventListener("visibilitychange", startFollow);
// A phone call or another app paused us: show the play button again.
audio.addEventListener("pause", () => { if (!audio.ended && !audio.error && audio.readyState > 2 && wanted) { wanted = false; drawPlay(); } });
audio.addEventListener("playing", () => { if (!wanted) { wanted = true; drawPlay(); } });

function newDay() {
  const old = state.day;
  save(roll(state, localDay(new Date()), verses.length));
  if (state.day !== old && !wanted) show(state.today, false);
}

function view(name) {
  for (const id of ["listen", "krishna"]) $(id).hidden = id !== name;
  document.querySelectorAll("nav button").forEach(b =>
    b.dataset.view === name ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  if (name === "krishna") { pause(); under = 0; startAsk(pause); flute(0.5); } else leave();
  scrollTo(0, 0);
}

async function offline() {
  // A preview frame has no service worker, so the button stays hidden.
  if (!("serviceWorker" in navigator) || window !== window.top) return;
  try { await navigator.serviceWorker.register("sw.js"); await navigator.serviceWorker.ready; } catch { return; }
  const doubts = await getJSON("data/doubts.json").catch(() => []);
  const files = ["audio/flute.mp3", "audio/names.mp3", ...verses.flatMap((_, i) => [src(i, "s"), src(i, "t")]), ...doubts.map(d => `audio/krishna/${d.id}.mp3`)], b = $("download");
  const cache = await caches.open("gita-audio-1");
  const missing = async () => { const out = []; for (const f of files) if (!await cache.match(f)) out.push(f); return out; };
  const done = () => { b.dataset.saved = "yes"; b.disabled = true; b.textContent = tr("భద్రపరచబడింది. ఇంటర్నెట్ లేకుండా వినవచ్చు."); };
  savedLabel = () => { if (b.dataset.saved) done(); };
  b.hidden = false;
  b.onclick = async () => {
    b.disabled = true;
    try {
      navigator.storage?.persist?.();
      const todo = await missing(); let n = files.length - todo.length;
      for (const f of todo) {
        const r = await fetch(f, { cache: "no-cache" });
        if (r.status !== 200) throw new Error(f);
        await cache.put(f, r); b.textContent = tr("భద్రపరుస్తోంది: {}%", Math.round(100 * ++n / files.length));
      }
      done();
    } catch { b.disabled = false; b.textContent = tr("పూర్తి కాలేదు. మళ్లీ ప్రయత్నించండి"); }
  };
  // Everything is kept on the phone by itself, the first time it opens with internet.
  if ((await missing()).length) b.click(); else done();
}

function build() {
  verses.forEach((v, i) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = v.n;
    
    b.onclick = () => { show(i, true); scrollTo({ top: 0, behavior: "smooth" }); };
    $("list").append(b);
  });
}

cosmos($("cosmos"));
fluteButton($("flute"));
page(document.body);
const langFace = () => { const en = document.documentElement.lang === "en"; $("lang").textContent = en ? "తె" : "EN"; $("lang").setAttribute("aria-label", en ? "తెలుగులోకి మార్చండి" : "Change to English"); };
// A web app cannot wake itself without a server, so the phone's own calendar gives the daily alert.
$("remind").hidden = window !== window.top; // files cannot be saved from inside another site
$("remind").onclick = () => { $("remindForm").hidden = !$("remindForm").hidden; $("remindName").value = savedName(); $("remindNote").textContent = ""; };
$("remindForm").onsubmit = e => {
  e.preventDefault(); setName($("remindName").value); $("remindName").blur();
  const title = savedName() ? tr("హే {}, నేటి శ్లోకం వినండి", savedName()) : tr("నేటి శ్లోకం వినండి");
  const url = URL.createObjectURL(new Blob([reminder({ title, link: location.origin + location.pathname })], { type: "text/calendar" })), a = document.createElement("a");
  a.href = url; a.download = "daily-sloka.ics"; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000);
  $("remindForm").hidden = true; $("remindNote").textContent = tr("తెరుచుకున్న క్యాలెండర్‌లో 'Add' నొక్కండి. ఆ తర్వాత రోజూ ఉదయం 9 గంటలకు గుర్తు చేస్తుంది.");
};
$("lang").onclick = () => { switchLanguage(); langFace(); if (verses) { status(""); draw(); savedLabel(); } retell(); };
langFace();
$("play").onclick = () => (wanted ? pause() : play());
$("prev").onclick = () => show(at - 1);
$("next").onclick = () => show(at + 1);
$("goToday").onclick = () => { show(state.today, false); scrollTo(0, 0); };
$("repeat").onclick = e => { repeat = !repeat; e.currentTarget.setAttribute("aria-pressed", repeat); };
$("slow").onclick = () => {
  save({ ...state, slow: !state.slow }); audio.playbackRate = audio.defaultPlaybackRate = state.slow ? 0.8 : 1;
  $("slow").setAttribute("aria-pressed", state.slow);
};
document.querySelectorAll("nav button").forEach(b => (b.onclick = () => view(b.dataset.view)));
document.addEventListener("visibilitychange", () => { if (!document.hidden && verses) newDay(); });

async function start() {
  $("play").disabled = true;
  try { verses = await getJSON(`data/ch${CH}.json`); }
  catch { status("తెరవలేకపోయాం. ఇంటర్నెట్ చూసి మళ్లీ తెరవండి."); return; }
  state = load(store.get(), verses.length);
  save(roll(state, localDay(new Date()), verses.length));
  build(); $("slow").setAttribute("aria-pressed", state.slow);
  show(state.today, false); $("play").disabled = false;
  if ("mediaSession" in navigator) for (const [k, f] of Object.entries({
    play, pause, previoustrack: () => show(at - 1, true), nexttrack: () => show(at + 1, true),
  })) try { navigator.mediaSession.setActionHandler(k, f); } catch { /* not offered on this phone */ }
  offline();
}
start();
