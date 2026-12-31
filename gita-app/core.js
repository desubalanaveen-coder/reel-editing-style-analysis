// Daily progress. No screen or storage code here, so it can be tested on its own.
export const localDay = d =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

const index = (v, total) => Number.isInteger(v) && v >= 0 && v < total;

/** next: first sloka not yet heard. today: the sloka chosen for `day`. */
export function load(raw, total) {
  let s = null;
  try { s = JSON.parse(raw); } catch { /* damaged: start fresh */ }
  if (!s || !(index(s.next, total) || s.next === total) || !index(s.today, total)) s = {};
  return {
    next: s.next ?? 0, today: s.today ?? 0,
    day: typeof s.day === "string" ? s.day : "",
    slow: s.slow === true,
  };
}

/** A new date moves on to the first unheard sloka. After the last one, begin again. */
export function rollDay(s, day, total) {
  if (s.day === day) return s;
  const next = s.next >= total ? 0 : s.next;
  return { ...s, day, next, today: next };
}

export const finish = (s, i) => (i === s.next ? { ...s, next: i + 1 } : s);
export const doneToday = s => s.next > s.today;

/** Check Claude's reply before showing it. Only references to real slokas survive. */
export const HEY = "హే పార్థా, ";
/** Krishna always begins the same way, whatever opening the AI chose. */
const greet = a => HEY + a.replace(/^((హే|ఓ|ప్రియమైన|మిత్రమా|పార్థా|అర్జునా)[\s,.!…]+)+(?=\S)/, "");

export function cleanReply(v, slokas) {
  const said = typeof v?.answer === "string" ? v.answer.trim() : "";
  if (!said) throw new Error("empty reply");
  const answer = greet(said);
  const refs = (Array.isArray(v.refs) ? v.refs : [])
    .map(r => String(r).trim()).filter((r, i, a) => Object.hasOwn(slokas, r) && a.indexOf(r) === i);
  return { answer, refs: refs.slice(0, 2), mood: ["joy", "tender", "firm"].includes(v.mood) ? v.mood : "gentle" };
}

/** Speech is limited to 2000 characters, and short pieces start sooner. */
export function sentences(text, max = 220) {
  const out = [];
  for (const p of text.match(/[^.!?।\n]+[.!?।]*\s*/g) ?? []) {
    const last = out.at(-1);
    if (last && last.length + p.length <= max) out[out.length - 1] += p;
    else out.push(p);
  }
  return out.map(x => x.trim()).filter(Boolean);
}

const CONS = { క: "k", ఖ: "kh", గ: "g", ఘ: "gh", ఙ: "n", చ: "ch", ఛ: "ch", జ: "j", ఝ: "jh", ఞ: "n", ట: "t", ఠ: "th", డ: "d", ఢ: "dh", ణ: "n",
  త: "t", థ: "th", ద: "d", ధ: "dh", న: "n", ప: "p", ఫ: "f", బ: "b", భ: "bh", మ: "m", య: "y", ర: "r", ఱ: "r", ల: "l", ళ: "l", వ: "v", శ: "sh", ష: "sh", స: "s", హ: "h" };
const VOWEL = { అ: "a", ఆ: "aa", ఇ: "i", ఈ: "ee", ఉ: "u", ఊ: "oo", ఋ: "ru", ఎ: "e", ఏ: "e", ఐ: "ai", ఒ: "o", ఓ: "o", ఔ: "au" };
const SIGN = { "ా": "aa", "ి": "i", "ీ": "ee", "ు": "u", "ూ": "oo", "ృ": "ru", "ె": "e", "ే": "e", "ై": "ai", "ొ": "o", "ో": "o", "ౌ": "au" };

/** Telugu written the way people type it in chat: కోపం వచ్చింది -> kopam vachindi */
export function chatLetters(text) {
  const t = text.normalize("NFC").replace(/[\u200b-\u200d]/g, "").replace(/జ్ఞ/g, "గ్న").replace(/హే పార్థా/g, "Hey Partha");
  let out = "";
  for (let i = 0; i < t.length; i++) {
    const c = t[i], n = t[i + 1];
    if (CONS[c]) {
      out += CONS[c];
      if (SIGN[n]) { out += SIGN[n]; i++; } else if (n === "్") i++; else out += "a";
    } else if (c === "ం") out += !n || !CONS[n] || "పఫబభమ".includes(n) ? "m" : "n";
    else if (c === "ః") out += "h";
    else out += VOWEL[c] ?? c;
  }
  return out.replace(/chch/g, "ch").replace(/shsh/g, "sh").replace(/aa(?![a-z])/g, "a")
    .replace(/(^|[.!?]\s+)([a-z])/g, (_, a, b) => a + b.toUpperCase());
}
export const typedInEnglishLetters = q => !/[\u0c00-\u0c7f]/.test(q) && /[a-z]/i.test(q);

// Everyone spells differently (baadha, badha, bhada): compare a simplified spelling.
const plain = s => s.toLowerCase().replace(/w/g, "v").replace(/ee/g, "i").replace(/oo/g, "u").replace(/([a-z])\1+/g, "$1").replace(/([bcdgjkpst])h/g, "$1").replace(/([a-z])\1+/g, "$1");
const words = q => " " + q.toLowerCase().normalize("NFC").replace(/[\u200b-\u200d.,!?;:"'()।-]/g, " ").replace(/\s+/g, " ").trim() + " ";

// "Afraid of exams" is about exams: a feeling only decides when nothing more specific was said.
const FEELINGS = ["sad", "fear", "worry", "peace"];

/** Find the stored doubt closest to a question typed in Telugu, English, or Telugu in English letters. */
export function matchDoubt(q, doubts) {
  const text = words(q), loose = plain(text);
  let best = null, top = 0;
  for (const d of doubts) {
    let score = 0;
    for (const k of d.keys) {
      const latin = /[a-z]/.test(k), whole = latin && k.length <= 4; // "sin" is not "since"
      const p = plain(latin ? k : chatLetters(k));
      if (text.includes(` ${k}${whole ? " " : ""}`) || (!whole && p.length >= 4 && loose.includes(" " + p))) score = Math.max(score, p.length + (FEELINGS.includes(d.id) ? 0 : 100));
    }
    if (score && d.id === "crisis") return d;
    if (score > top) { top = score; best = d; }
  }
  return best;
}
