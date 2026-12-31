import test from "node:test";
import assert from "node:assert/strict";
import { load, rollDay, finish, doneToday, localDay, cleanReply, sentences, matchDoubt, chatLetters, typedInEnglishLetters } from "../core.js";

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
test("unheard sloka waits for tomorrow", () =>
  assert.equal(rollDay(rollDay(fresh(), "a", T), "b", T).today, 0));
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
test("reply keeps only real slokas", () => {
  const S = { "2.47": [], "6.5": [], "3.1": [] };
  assert.deepEqual(cleanReply({ answer: " a ", refs: ["2.47", "99.1", "2.47", "toString", "6.5", "3.1"] }, S),
    { answer: "హే పార్థా, a", refs: ["2.47", "6.5"], mood: "gentle" });
  assert.deepEqual(cleanReply({ answer: "a", refs: null }, S).refs, []);
  assert.throws(() => cleanReply({ answer: "  " }, S)); assert.throws(() => cleanReply(null, S));
});
test("speech pieces keep every word", () => {
  const t = "ఒకటి. రెండు! మూడు? ".repeat(40) + "చివర";
  assert.equal(sentences(t).join("").replace(/\s/g, ""), t.replace(/\s/g, ""));
  assert.ok(sentences(t).every(x => x.length <= 220));
});

import { readFileSync } from "node:fs";
const D = JSON.parse(readFileSync(new URL("../data/doubts.json", import.meta.url)));
test("every stored question finds its own answer, in both kinds of letters", () => {
  for (const d of D.filter(d => d.id !== "crisis")) {
    assert.equal(matchDoubt(d.q, D)?.id, d.id, d.q);
    assert.equal(matchDoubt(chatLetters(d.q), D)?.id, d.id, chatLetters(d.q));
  }
});
test("everyday questions reach the right answer", () => {
  for (const [q, id] of [["నాకు చాలా కోపం వస్తోంది", "anger"], ["naaku chala kopam vastundi", "anger"], ["naku kopamga undi", "anger"],
    ["i get angry with my kids", "anger"], ["exam ante bhayam ga undi", "exam"], ["naku bayanga undi", "fear"], ["job tension ga undi", "worry"],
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

test("Krishna always begins with హే పార్థా, exactly once", () => {
  for (const a of ["భయపడకు.", "మిత్రమా, భయపడకు.", "హే పార్థా, భయపడకు.", "హే పార్థా! భయపడకు.", "పార్థా, భయపడకు."]) assert.equal(cleanReply({ answer: a }, {}).answer, "హే పార్థా, భయపడకు.");
  for (const d of D) assert.ok(d.answer.startsWith("హే పార్థా, ") && !d.answer.includes("మిత్రమా"), d.id);
  assert.equal(chatLetters("హే పార్థా, కోపం"), "Hey Partha, kopam");
});
