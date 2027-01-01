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

/** Every new date brings the next sloka, heard or not. Days the app was not opened skip nothing. After the last one, begin again. */
export function rollDay(s, day, total) {
  if (s.day === day) return s;
  if (day < s.day) return { ...s, day }; // the clock went back, as when travelling
  const next = s.day ? (s.today + 1) % total : s.next >= total ? 0 : s.next;
  return { ...s, day, next, today: next };
}
/** Where the phone may forget what was saved, the date alone decides: sloka 1 on `first`, then one more each day. */
export function byDate(s, day, total, first = "2026-12-31") {
  const n = Math.round((Date.parse(day) - Date.parse(first)) / 864e5), today = ((n % total) + total) % total;
  return s.day === day && s.today === today ? s : { ...s, day, today, next: today };
}

export const finish = (s, i) => (i === s.next ? { ...s, next: i + 1 } : s);
export const doneToday = s => s.next > s.today;


const CONS = { క: "k", ఖ: "kh", గ: "g", ఘ: "gh", ఙ: "n", చ: "ch", ఛ: "ch", జ: "j", ఝ: "jh", ఞ: "n", ట: "t", ఠ: "th", డ: "d", ఢ: "dh", ణ: "n",
  త: "t", థ: "th", ద: "d", ధ: "dh", న: "n", ప: "p", ఫ: "f", బ: "b", భ: "bh", మ: "m", య: "y", ర: "r", ఱ: "r", ల: "l", ళ: "l", వ: "v", శ: "sh", ష: "sh", స: "s", హ: "h" };
const VOWEL = { అ: "a", ఆ: "aa", ఇ: "i", ఈ: "ee", ఉ: "u", ఊ: "oo", ఋ: "ru", ఎ: "e", ఏ: "e", ఐ: "ai", ఒ: "o", ఓ: "o", ఔ: "au" };
const SIGN = { "ా": "aa", "ి": "i", "ీ": "ee", "ు": "u", "ూ": "oo", "ృ": "ru", "ౄ": "roo", "ె": "e", "ే": "e", "ై": "ai", "ొ": "o", "ో": "o", "ౌ": "au" };

/** Telugu written the way people type it in chat: కోపం వచ్చింది -> kopam vachindi */
export function chatLetters(text) {
  const t = text.normalize("NFC").replace(/[\u200b-\u200d]/g, "").replace(/జ్ఞ/g, "గ్న").replace(/హే పార్థా/g, "Hey Partha").replace(/ఽ/g, "'")
    .replace(/(?<=[\u0c00-\u0c7f]{3})ం(?=(తో|గా)(?![\u0c00-\u0c7f]))/g, "m"); // duhkhamto, siddhamga
  let out = "";
  for (let i = 0; i < t.length; i++) {
    const c = t[i], n = t[i + 1];
    if (CONS[c]) {
      out += CONS[c];
      if (SIGN[n]) { out += SIGN[n]; i++; } else if (n === "్") i++; else out += "a";
    } else if (c === "ం") out += !n || !CONS[n] || "పఫబభమయరలవశషసహ".includes(n) ? "m" : "n";
    else if (c === "ః") out += "h";
    else out += VOWEL[c] ?? c;
  }
  return out.replace(/chch/g, "ch").replace(/shsh/g, "sh").replace(/(?<=[a-z]{2})aa(?![a-z])/g, "a").replace(/krushn/g, "krishn")
    .replace(/(^|[.!?]\s+)([a-z])/g, (_, a, b) => a + b.toUpperCase())
    .replace(/\b(shreekrishn|krishn|arjun|sanjay|duryodhan|dhrutaraashtr|paandav|paandu|kaurav|bheeshm|dron|karn|bheem|hanumant|kurukshetr|dharmaraaj|yudhishthir|nakul|sahadev|drupad|abhimany|draupad|ashvatthaam|kunti|bhagavadg|geeta)/g, x => x[0].toUpperCase() + x.slice(1));
}
export const typedInEnglishLetters = q => !/[\u0c00-\u0c7f]/.test(q) && /[a-z]/i.test(q);

// Everyone spells differently (baadha, badha, bhada): compare a simplified spelling.
const plain = s => s.toLowerCase().replace(/w/g, "v").replace(/ee/g, "i").replace(/oo/g, "u").replace(/([a-z])\1+/g, "$1").replace(/([bcdgjkpst])h/g, "$1").replace(/([a-z])\1+/g, "$1");
const words = q => " " + q.toLowerCase().normalize("NFC").replace(/[\u200b-\u200d.,!?;:"'()।-]/g, " ").replace(/\s+/g, " ").trim() + " ";

// "Afraid of exams" is about exams: a feeling only decides when nothing more specific was said.
const FEELINGS = ["sad", "fear", "worry", "peace"], POLITE = ["hello", "thanks"];

/** Find the stored doubt closest to a question typed in Telugu, English, or Telugu in English letters. */
export function matchDoubt(q, doubts) {
  const text = words(q), loose = plain(text);
  let best = null, top = 0;
  for (const d of doubts) {
    let score = 0;
    for (const k of d.keys) {
      const latin = /[a-z]/.test(k), whole = latin && k.length <= 4; // "sin" is not "since"
      const p = plain(latin ? k : chatLetters(k));
      if (text.includes(` ${k}${whole ? " " : ""}`) || (!whole && p.length >= 4 && loose.includes(" " + p))) score = Math.max(score, POLITE.includes(d.id) ? 0.5 : p.length + (FEELINGS.includes(d.id) ? 0 : 100));
    }
    if (score && d.id === "crisis") return d;
    if (score > top) { top = score; best = d; }
  }
  return best;
}

/** Which word is being spoken: the last one that has started. -1 before the first. */
export function wordAt(times, t) {
  let k = -1;
  for (let i = 0; i < times.length; i++) if (times[i] !== null && times[i] <= t) k = i;
  return k;
}

/** Names are spelled many ways in English letters: Varshitha, Varshita, వర్షిత. */
export const nameKey = s => plain(chatLetters(s.trim()).toLowerCase().replace(/x/g, "ks").replace(/[^a-z]/g, "").replace(/y$/, "i").replace(/o[uw]|aw/g, "au").replace(/a+yi/g, "ai"))
  .replace(/([bcdfghjkpstv])ru/g, "$1ri");

/** The recorded name for what someone typed: the whole name first, then any part of it. */
export function findName(text, names) {
  const by = k => k && names.find(n => nameKey(n.n) === k || nameKey(n.c) === k);
  return by(nameKey(text)) ?? text.trim().split(/\s+/).map(w => w.length > 1 && by(nameKey(w))).find(Boolean) ?? null;
}

/** "నా పేరు వర్షిత", "naa peru Varshitha", "my name is Varshitha" -> the name, else null. */
export function toldName(q) {
  const t = q.normalize("NFC").replace(/[.,!?।"']/g, " ").replace(/\s+/g, " ").trim();
  const m = t.match(/(?:^|\s)(?:నా పేరు|naa? peru|my name is|my name's|call me)\s+(.+)$/i) ?? t.match(/^(?:నన్ను|nannu)\s+(.+?)\s+(?:అని|ani)(?:\s|$)/i);
  if (!m) return null;
  const w = m[1].split(" ").filter(x => !/^(అండి|అండీ|అని|andi|andee|ani|krishna garu)$/i.test(x)).slice(0, 2);
  return !w.length || /^(ఏమిటి|ఏంటి|ఏమి|ఏం|చెప్పు|తెలుసా|enti|emiti|em|cheppu|telusa|what)/i.test(w[0]) ? null : w.join(" ");
}

/** A calendar file that alerts every morning at 9 by the phone's own clock, starting with the next 9 o'clock. */
export function reminder({ title, link, now = new Date() }) {
  const d = new Date(now); if (d.getHours() >= 9) d.setDate(d.getDate() + 1);
  const day = localDay(d).replace(/-/g, ""), safe = t => t.replace(/[\r\n]+/g, " ").replace(/[\\;,]/g, "\\$&");
  const fold = line => { // calendar lines may be at most 75 bytes long
    let out = "", size = 0;
    for (const c of line) { const n = new TextEncoder().encode(c).length; if (size + n > 74) { out += "\r\n "; size = 1; } out += c; size += n; }
    return out;
  };
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Daily Gita//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT", "UID:daily-sloka@gita-app",
    `DTSTAMP:${now.toISOString().replace(/[-:]|\.\d+/g, "")}`, `DTSTART:${day}T090000`, `DTEND:${day}T091000`, "RRULE:FREQ=DAILY", "TRANSP:TRANSPARENT",
    `SUMMARY:${safe(title)}`, `DESCRIPTION:${safe(link)}`, `URL:${link}`, "BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:${safe(title)}`, "TRIGGER:PT0M", "END:VALARM", "END:VEVENT", "END:VCALENDAR", ""].map(fold).join("\r\n");
}
