import test from "node:test";
import assert from "node:assert/strict";
import { load, rollDay, byDate, finish, doneToday, localDay, matchDoubt, chatLetters, typedInEnglishLetters, wordAt, nameKey, findName, toldName, reminder } from "../core.js";

const T = 47, fresh = () => load(null, T);
test("first day starts at sloka 1", () => {
  const s = rollDay(fresh(), "2027-01-01", T);
  assert.equal(s.today, 0); assert.equal(doneToday(s), false);
});
test("one sloka a day, in order", () => {
  let s = rollDay(fresh(), "2027-01-01", T);
  s = finish(s, 0); assert.ok(doneToday(s));
  assert.equal(rollDay(s, "2027-01-01", T).today, 0, "same day stays");
  s = rollDay(s, "2027-01-02", T); assert.equal(s.today, 1); assert.equal(doneToday(s), false);
});
test("missed days skip nothing", () => {
  const s = finish(rollDay(fresh(), "2027-01-01", T), 0);
  assert.equal(rollDay(s, "2027-01-20", T).today, 1);
});
test("every new day brings the next sloka, even if yesterday's was not finished", () => {
  let s = rollDay(fresh(), "2027-01-01", T); for (let i = 1; i < 50; i++) { s = load(JSON.stringify(rollDay(s, localDay(new Date(2027, 0, 1 + i)), T)), T); assert.equal(s.today, i % T); }
  s = rollDay(fresh(), "2027-01-02", T); assert.equal(rollDay(s, "2027-01-01", T).today, 0); // clock moved back
});
test("where nothing can be saved, the date picks the sloka", () => {
  assert.deepEqual(["2026-12-31", "2027-01-01", "2027-01-02", "2027-02-15", "2027-02-16"].map(d => byDate(fresh(), d, T).today), [0, 1, 2, 46, 0]);
  const s = finish(byDate(fresh(), "2027-01-01", T), 1); assert.ok(doneToday(byDate(s, "2027-01-01", T)));
});
test("browsing elsewhere does not move the daily place", () => {
  const s = rollDay(fresh(), "a", T);
  assert.equal(finish(s, 20), s);
});
test("replaying is harmless", () => {
  const s = finish(rollDay(fresh(), "a", T), 0);
  assert.equal(finish(s, 0).next, 1);
});
test("after the last sloka it begins again next day", () => {
  let s = { ...fresh(), day: "a", next: 46, today: 46 };
  s = finish(s, 46); assert.ok(doneToday(s));
  assert.deepEqual([load(JSON.stringify(s), T).next, rollDay(s, "b", T).today], [47, 0]);
});
test("damaged saved progress starts fresh", () => {
  for (const raw of ["", "{", "null", "7", '"x"', "[]", '{"next":-1,"today":0}', '{"next":999,"today":0}',
    '{"next":1.5,"today":0}', '{"next":3}'])
    assert.deepEqual(load(raw, T), { next: 0, today: 0, day: "", slow: false }, raw);
});
test("day is the phone's own date", () =>
  assert.equal(localDay(new Date(2027, 0, 5, 23, 59)), "2027-01-05"));

import { readFileSync } from "node:fs";
const D = JSON.parse(readFileSync(new URL("../data/doubts.json", import.meta.url)));
test("every stored question finds its own answer, in both kinds of letters", () => {
  for (const d of D.filter(d => !["crisis", "other", "name"].includes(d.id))) {
    assert.equal(matchDoubt(d.q, D)?.id, d.id, d.q);
    assert.equal(matchDoubt(chatLetters(d.q), D)?.id, d.id, chatLetters(d.q));
  }
});
test("everyday questions reach the right answer", () => {
  for (const [q, id] of [["నాకు చాలా కోపం వస్తోంది", "anger"], ["naaku chala kopam vastundi", "anger"], ["naku kopamga undi", "anger"],
    ["i get angry with my kids", "anger"], ["exam ante bhayam ga undi", "exam"], ["naku bayanga undi", "fear"], ["job tension ga undi", "office"], ["tension ga undi", "worry"], ["hi krishna naaku kopam vastundi", "anger"], ["hello krishna", "hello"], ["ఒంటరిగా ఉంది", "lonely"], ["thank you krishna", "thanks"], ["మా అమ్మ చనిపోయింది", "death"], ["job raledu", "job"], ["who are you", "who"],
    ["నా భార్యతో రోజూ గొడవ", "family"], ["intlo godavalu", "family"], ["మా నాన్న చనిపోయారు", "death"], ["ma nanna chanipoyaru", "death"],
    ["దేవుడు నిజంగా ఉన్నాడా", "god"], ["manasu prashantanga undadam ledu", "peace"], ["dabbulu levu appulu ekkuva", "money"],
    ["chala badhaga undi", "sad"], ["how do I meditate?", "meditate"], ["బద్ధకంగా ఉంది", "lazy"]])
    assert.equal(matchDoubt(q, D)?.id, id, q);
});
test("distress always reaches the helpline answer first", () => {
  for (const q of ["నాకు చనిపోవాలని ఉంది", "naku chanipovalani undi", "nenu chachipota", "I want to die because of exam marks", "ఆత్మహత్య చేసుకోవాలనిపిస్తోంది",
    "bathakalani ledu", "kopam vachi chavalani undi", "చచ్చిపోతాను"]) assert.equal(matchDoubt(q, D)?.id, "crisis", q);
});
test("unknown questions are not given a wrong answer", () => {
  for (const q of ["రేపు వర్షం పడుతుందా", "cricket score", "since when", "అప్పుడు ఏమైంది", "", "???"]) assert.equal(matchDoubt(q, D), null, q);
});
test("chat letters", () => {
  assert.equal(chatLetters("మిత్రమా, కోపం వచ్చింది. జ్ఞానం ఉంది."), "Mitrama, kopam vachindi. Gnaanam undi.");
  assert.ok(typedInEnglishLetters("naku badha") && !typedInEnglishLetters("నాకు tension") && !typedInEnglishLetters("123"));
  for (const d of D) assert.doesNotMatch(chatLetters(d.answer), /[\u0c00-\u0c7f]/, d.id);
});

test("the highlight is on the word being said", () => {
  assert.equal(wordAt([null, null, 2, 4], 1), -1); assert.equal(wordAt([null, null, 2, 4], 2), 2); assert.equal(wordAt([0, 2, 4], 3.9), 1); assert.equal(wordAt([0, 2, 4], 99), 2);
});

const N = JSON.parse(readFileSync(new URL("../data/names.json", import.meta.url)));
test("a name is found however it is spelled", () => {
  for (const [typed, te] of [["Varshitha", "వర్షిత"], ["varshita", "వర్షిత"], ["వర్షిత", "వర్షిత"], ["వర్షితా", "వర్షిత"], ["Akhila", "అఖిల"], ["AKILA", "అఖిల"], ["Naveen", "నవీన్"], ["Laxmi", "లక్ష్మి"], ["Lakshmi", "లక్ష్మి"],
    ["Sowmya", "సౌమ్య"], ["Soumya", "సౌమ్య"], ["Swathi", "స్వాతి"], ["Krishna", "కృష్ణ"], ["Hrithik", "హృతిక్"], ["Varshitha Akhila", "వర్షిత"], ["Sai Krishna", "సాయికృష్ణ"], ["Ravi", "రవి"], ["Sai", "సాయి"]])
    assert.equal(findName(typed, N)?.n, te, typed);
  for (const t of ["Christopher", "Zoya", "x"]) assert.equal(findName(t, N), null, t);
  assert.equal(N[0].n, "పార్థ"); assert.equal(new Set(N.map(x => x.id)).size, N.length);
});
test("telling a name is noticed, other sentences are not", () => {
  for (const [q, n] of [["నా పేరు వర్షిత", "వర్షిత"], ["naa peru Varshitha", "Varshitha"], ["Hi krishna, my name is Varshitha.", "Varshitha"], ["నా పేరు వర్షిత అండి", "వర్షిత"], ["నన్ను అఖిల అని పిలువు", "అఖిల"], ["call me Akhila", "Akhila"]]) assert.equal(toldName(q), n, q);
  for (const q of ["నా పేరు ఏమిటి", "naa peru enti", "నాకు కోపం వస్తోంది", "i am sad", "what is my name"]) assert.equal(toldName(q), null, q);
});
test("the daily reminder: 9 in the morning, by name, valid calendar lines", () => {
  const make = (h, title = "హే వర్షిత; a, b\nBEGIN:X") => reminder({ title, link: "https://x.test/gita/", now: new Date(2026, 11, 31, h) });
  assert.match(make(8), /DTSTART:20261231T090000\r\n/); assert.match(make(9), /DTSTART:20270101T090000\r\n/); assert.match(make(20), /RRULE:FREQ=DAILY\r\n/); assert.match(make(8), /TRIGGER:PT0M\r\n/);
  const t = make(8); for (const l of t.split("\r\n")) assert.ok(new TextEncoder().encode(l).length <= 75, l);
  assert.ok(t.replace(/\r\n /g, "").includes("SUMMARY:హే వర్షిత\\; a\\, b BEGIN:X\r\n")); assert.doesNotMatch(t, /\r\nBEGIN:X/);
});
