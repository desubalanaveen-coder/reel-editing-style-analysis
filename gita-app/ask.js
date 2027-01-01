// Recorded answers and names are on the phone. Only with the family's own key (online.js) is a doubt sent out for a new answer.
import { chatLetters, findName, matchDoubt, toldName, typedInEnglishLetters } from "./core.js";
import { english, tr } from "./lang.js";
import { flute } from "./flute.js";
import * as online from "./online.js";
const $ = id => document.getElementById(id);

const NAME = "gita.name", HIDDEN = ["crisis", "other", "name"];
let ready, slokas, doubts, names, figure, pausePlayer = () => {}, hearing = null, turn = 0, all = false, latin = false, myName = "";
try { myName = localStorage.getItem(NAME) ?? ""; } catch { /* private mode */ }
const voice = new Audio();
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
const button = (text, fn) => { const b = el("button", "", text); b.type = "button"; b.onclick = fn; return b; };
const upper = s => s.replace(/(^|\s)[a-z]/g, c => c.toUpperCase());

/** Whom Krishna calls: the recording to play, and the name in both kinds of letters. */
function called() {
  const known = myName && findName(myName, names), partha = names[0];
  return { clip: known || partha, te: known ? known.c : myName || partha.c,
    en: !myName ? "Partha" : typedInEnglishLetters(myName) ? upper(myName) : upper(chatLetters(known ? known.n : myName)), silent: !!myName && !known };
}
export const savedName = () => myName;
export function setName(text) {
  myName = text.trim().slice(0, 40);
  try { if (myName) localStorage.setItem(NAME, myName); else localStorage.removeItem(NAME); } catch { /* private mode */ }
  nameLook();
}
function nameLook() {
  if (!names) return; // the Krishna screen is not open yet
  const c = called();
  $("nameText").textContent = myName ? (english() ? `Hey ${c.en}` : `హే ${c.te}`) : tr("మీ పేరు చెప్పండి");
  $("nameNote").textContent = c.silent ? tr("ఈ పేరు ఇంకా రికార్డు చేయలేదు. అందుకే రాతలో మీ పేరు, గొంతులో 'పార్థా' వస్తుంది.") : "";
}

/** Leaving the screen: stop hearing as well as speaking. */
export function leave() { hush(false); stopSpeaking(); flute(0); }

export function stopSpeaking() {
  turn++; self.speechSynthesis?.cancel(); voice.pause(); flute(hearing ? 0 : 0.5); figure?.speaking(null); figure?.mood("rest");
}
let pack; // all the recorded names in one file
const nameClip = async who => {
  const b = await (pack ??= fetch("audio/names.mp3").then(r => { if (!r.ok) throw new Error("names"); return r.blob(); }).catch(e => { pack = null; throw e; }));
  return who.url ??= URL.createObjectURL(b.slice(who.at, who.at + who.size, "audio/mpeg"));
};

/** Play one recording with moving lips. Resolves "ended", "stopped" or "bad". */
async function clip(src, lips, on) {
  voice.onended = voice.onpause = voice.onerror = null; voice.src = src;
  const end = new Promise(res => { voice.onended = () => res("ended"); voice.onpause = () => { if (!voice.ended) res("stopped"); }; voice.onerror = () => res("bad"); });
  await voice.play();
  on(() => { // the mouth follows the loudness of the recording
    const x = voice.currentTime * 15, i = Math.floor(x), a = +(lips[i] ?? 0), b = +(lips[i + 1] ?? 0);
    return (a + (b - a) * (x - i)) / 9;
  });
  return end;
}
const rhythm = () => { const t = performance.now() / 1000; return 0.42 + 0.35 * Math.sin(t * 13) + 0.25 * Math.sin(t * 7.3 + 1); }; // for voices we cannot measure
/** The phone's own Telugu voice, if the better one is not available. */
async function phoneVoice(text, on, mine) {
  const v = self.speechSynthesis?.getVoices().find(x => /^te/i.test(x.lang)); if (!v) return "bad";
  for (const t of text.match(/[^.?!।]+[.?!।]*/g) ?? []) {
    if (mine !== turn) return "stopped";
    await new Promise(res => { const u = new SpeechSynthesisUtterance(t); u.voice = v; u.lang = v.lang; u.rate = 0.85; u.onstart = () => on(rhythm); u.onend = u.onerror = res; speechSynthesis.speak(u); });
  }
  return "ended";
}
/** "హే వర్షితా", then the answer. Resolves false only if the sound could not play. */
async function speak(reply) {
  stopSpeaking(); pausePlayer();
  const mine = turn, on = fn => { if (mine === turn) { flute(fn ? 0.17 : 0.5); figure?.speaking(fn); if (fn) figure?.mood(reply.mood); else figure?.mood("rest"); } };
  try {
    const who = called().clip, src = reply.id && `audio/krishna/${reply.id}.mp3`;
    if (!src) (reply.sound ??= online.voiceFor(reply.answer)).catch(() => { reply.sound = null; });
    else fetch(src).catch(() => {}); // so the answer follows the name without a gap
    let r = "bad";
    try { const url = await nameClip(who); if (mine !== turn) return true; voice.dataset.name = who.id; r = await clip(url, who.lips, on); } catch (e) { if (mine !== turn) return true; }
    if (r !== "stopped" && mine === turn) {
      if (src) r = await clip(src, reply.lips, on); // without the name if it could not play
      else {
        on(null); const s = await Promise.resolve(reply.sound).catch(() => null);
        if (mine !== turn) return true;
        r = s ? await clip(s.url, s.lips, on) : await phoneVoice(reply.answer, on, mine);
      }
    }
    on(null); return r !== "bad";
  } catch (e) { on(null); return mine !== turn || e?.name === "AbortError"; }
}

function showReply(box, reply) {
  box.replaceChildren(...reply.refs.map(r => {
    const v = el("div", "verse"); v.append(el("small", "", tr("భగవద్గీత {}", r)), document.createTextNode(slokas[r].join("\n"))); return v;
  }), el("p", "", ""));
  const words = box.lastChild, letters = button("", () => { latin = !latin; write(); });
  function write() {
    const c = called();
    words.textContent = latin ? `Hey ${c.en}, ${chatLetters("ఆ, " + reply.answer).slice(4)}` : `హే ${c.te}, ${reply.answer}`;
    letters.textContent = latin ? "తెలుగు అక్షరాల్లో" : "Telugu in English letters";
  }
  write();
  const again = button(tr("మళ్లీ వినండి"), say);
  async function say() { if (!await speak(reply)) { again.textContent = tr("గొంతు రాలేదు. మళ్లీ నొక్కండి"); } }
  box.append(again, letters);
  if (reply.id === "crisis") {
    const a = el("a", "call", tr("14416 కు ఫోన్ చేయండి")); a.href = "tel:14416"; box.append(a);
  }
  if (!$("krishna").hidden) say();
}

const byId = id => doubts.find(d => d.id === id);

function ask(q, known) {
  q = q.trim(); if (!q || !doubts) return;
  hush(false);
  latin = known ? english() : typedInEnglishLetters(q);
  stopSpeaking(); $("doubt").value = ""; $("doubt").blur();
  const box = el("div", "him"); $("chat").replaceChildren(el("p", "me", q), box);
  scrollTo({ top: 0, behavior: "smooth" });
  let reply = known ?? matchDoubt(q, doubts);
  const told = !known && reply?.id !== "crisis" && toldName(q);
  if (told) { setName(told); reply = byId("name"); }
  if (!known && !told && reply?.id !== "crisis" && online.usable()) return think(box, { text: q }, reply);
  finish(box, reply);
}
const openKey = () => { $("keyForm").hidden = false; $("key").scrollIntoView({ block: "start", behavior: "smooth" }); };
function finish(box, reply) {
  if (!reply) { reply = byId("other"); all = true; topics(); }
  showReply(box, reply);
  if (reply.id === "other" && !online.hasKey() && self === top) box.append(button(tr("ఏ ప్రశ్నకైనా సమాధానం కావాలా? ఇంటర్నెట్ సమాధానాలు ఆన్ చేయండి"), openKey));
}

/** A new answer from the internet. If that fails, the recorded one. */
async function think(box, doubt, spare) {
  const mine = turn; box.replaceChildren(el("p", "note", tr("కృష్ణుడు ఆలోచిస్తున్నాడు…"))); figure?.mood("listening");
  let a; try { a = await online.answer(doubt, slokas); } catch (e) { console.warn("online answer", e.status ?? e.message); }
  if (mine !== turn || !box.isConnected) return;
  figure?.mood("rest");
  if (doubt.sound) {
    if (!a?.heard) { $("chat").replaceChildren(); return micLook(false, a ? "వినబడలేదు. మళ్లీ నొక్కండి" : "ఇంటర్నెట్ సమాధానం రాలేదు. మళ్లీ నొక్కండి"); }
    latin = false; box.before(el("p", "me", a.heard)); spare = matchDoubt(a.heard, doubts);
    const told = spare?.id !== "crisis" && toldName(a.heard); if (told) { setName(told); return showReply(box, byId("name")); }
  }
  if (a?.danger || spare?.id === "crisis") return finish(box, byId("crisis"));
  finish(box, a ?? spare);
  if (!a) box.append(el("p", "note", tr("ఇంటర్నెట్ సమాధానం రాలేదు. ఇది ఫోన్‌లో ఉన్న సమాధానం.")));
}

/** The app's language changed. */
export function retell() { if (doubts) { topics(); nameLook(); if (!hearing) micLook(false); } }

function topics() {
  const list = doubts.filter(d => !HIDDEN.includes(d.id));
  keyLook();
  $("starters").replaceChildren(...(all ? list : list.slice(0, 5)).map(d => button(tr(d.q), () => ask(tr(d.q), d))));
  if (!all) $("starters").append(button(tr("మరిన్ని సందేహాలు"), () => { all = true; topics(); }));
}

const keyLook = text => { $("key").hidden = self !== top; /* shown inside another site, outside answers are blocked */ $("keyText").textContent = tr(online.hasKey() ? "ఇంటర్నెట్ సమాధానాలు: ఆన్" : "ఇంటర్నెట్ సమాధానాలు: ఆఫ్"); $("keyNote").textContent = text ? tr(text) : ""; };

/* Speaking a doubt. The best way differs by phone, so try in this order:
   a recording for the online answer (if there is a key), the phone's own speech recognition, then the keyboard's mic. */
let keyboardOnly = self !== top; // another site around the app blocks the mic
const SILENCE = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";
const Recognition = self.SpeechRecognition ?? self.webkitSpeechRecognition;

function micLook(on, text) { $("mic").classList.toggle("on", on); $("micText").textContent = tr(text ?? (on ? "వింటున్నాను… మాట్లాడండి" : "మాట్లాడి అడగండి")); }

/** End listening. With `send`, what was heard goes to Krishna at once. */
function hush(send) {
  const h = hearing; if (!h) return;
  hearing = null; clearTimeout(h.timer); clearTimeout(h.guard); micLook(false); flute(0.5); figure?.mood("rest"); h.stop(send);
  if (send && $("doubt").value.trim()) ask($("doubt").value);
}
function hear() {
  if (hearing) return hush(true);
  if (!doubts) return;
  stopSpeaking(); pausePlayer(); $("doubt").value = "";
  // iPhones only let a page speak later if it made a sound during the tap itself.
  voice.onended = voice.onpause = voice.onerror = null; voice.src = SILENCE; voice.play().catch(() => {});
  const h = hearing = { stop() {}, timer: 0 }, mine = () => hearing === h;
  // Send by itself after a pause in speaking.
  const heard = (text, wait) => { if (!mine()) return; $("doubt").value = text; clearTimeout(h.timer); if (text.trim()) h.timer = setTimeout(() => mine() && hush(true), wait); };
  const keyboard = () => {
    if (!mine()) return;
    keyboardOnly = true; micLook(true, "కింది పెట్టెను నొక్కి, కీబోర్డ్ మైక్‌తో మాట్లాడండి");
    const typed = () => heard($("doubt").value, 2500);
    $("doubt").addEventListener("input", typed); h.stop = () => $("doubt").removeEventListener("input", typed);
    $("doubt").focus();
  };
  micLook(true); flute(0); figure?.mood("listening");
  if (online.usable() && self.MediaRecorder && navigator.mediaDevices) {
    h.stop = online.record(sound => {
      if (hearing && !mine()) return;
      hearing = null; flute(0.5); figure?.mood("rest");
      if (!sound || $("krishna").hidden) return micLook(false, sound ? undefined : "వినబడలేదు. మళ్లీ నొక్కండి");
      micLook(false); stopSpeaking(); const box = el("div", "him"); $("chat").replaceChildren(box); scrollTo({ top: 0, behavior: "smooth" }); think(box, { sound });
    }, () => { h.stop = () => {}; listenHere(); });
    return;
  }
  listenHere();
  function listenHere() {
  if (keyboardOnly || !Recognition || navigator.onLine === false) return keyboard();
  const r = new Recognition(); r.lang = "te-IN"; r.interimResults = true; r.continuous = false;
  // Some phones and in-app browsers start listening and then never say anything back.
  h.guard = setTimeout(() => { if (mine() && !$("doubt").value.trim()) { h.stop(); keyboard(); } }, 7000);
  h.stop = () => { clearTimeout(h.guard); r.onresult = r.onerror = r.onend = null; try { r.stop(); } catch { /* already stopped */ } };
  r.onresult = e => { const all = [...e.results]; heard(all.map(x => x[0].transcript).join(" ").trim(), all.at(-1).isFinal ? 700 : 3000); };
  r.onerror = e => { if (mine() && !["no-speech", "aborted"].includes(e.error)) { h.stop(); keyboard(); } };
  r.onend = () => { if (mine()) { if ($("doubt").value.trim()) hush(true); else { hush(false); micLook(false, "వినబడలేదు. మళ్లీ నొక్కండి"); } } };
  try { r.start(); } catch { h.stop(); keyboard(); }
  }
}

export function startAsk(pause) {
  pausePlayer = pause;
  return ready ??= (async () => {
    $("send").disabled = true;
    import("./krishna.js").then(async m => { figure = await m.create($("figure")); $("figure").dataset.ready = "yes"; })
      .catch(() => { $("figure").hidden = true; }); // the still picture behind it remains
    try {
      const get = async f => { const r = await fetch(f); if (!r.ok) throw new Error(f); return r.json(); };
      [slokas, names, doubts] = await Promise.all(["slokas", "names", "doubts"].map(f => get(`data/${f}.json`)));
    } catch { ready = null; $("starters").replaceChildren(el("p", "", tr("తెరవలేకపోయాం. మళ్లీ ప్రయత్నించండి."))); return; }
    $("ask").onsubmit = e => { e.preventDefault(); ask($("doubt").value); };
    $("doubt").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(pointer:fine)").matches) { e.preventDefault(); ask($("doubt").value); } };
    $("mic").onclick = hear; micLook(false); topics(); $("send").disabled = false;
    nameLook(); nameClip(called().clip).catch(() => {});
    $("name").onclick = () => { $("nameForm").hidden = !$("nameForm").hidden; $("nameBox").value = myName; if (!$("nameForm").hidden) $("nameBox").focus(); };
    $("key").onclick = () => { $("keyForm").hidden = !$("keyForm").hidden; if (!$("keyForm").hidden) $("keyBox").focus(); };
    $("getKey").href = online.KEY_PAGE;
    $("keyForm").onsubmit = async e => {
      e.preventDefault(); $("keyBox").blur(); keyLook("చూస్తున్నాం…");
      const r = await online.setKey($("keyBox").value);
      if (r === "ok") { $("keyBox").value = ""; $("keyForm").hidden = true; }
      keyLook({ bad: "ఈ కీ పని చేయలేదు. సరిగ్గా కాపీ చేసి మళ్లీ పెట్టండి.", net: "ఇంటర్నెట్ చూసి మళ్లీ ప్రయత్నించండి." }[r]);
    };
    $("nameForm").onsubmit = e => {
      e.preventDefault(); $("nameForm").hidden = true; $("nameBox").blur(); setName($("nameBox").value);
      latin = english(); const box = el("div", "him"); $("chat").replaceChildren(box); showReply(box, byId("name"));
    };
  })();
}
