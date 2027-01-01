import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { chatLetters } from "../core.js";
const root = new URL("../", import.meta.url).pathname;
const ch = JSON.parse(readFileSync(root + "data/ch01.json")), all = JSON.parse(readFileSync(root + "data/slokas.json"));
test("chapter 1 is whole", () => {
  assert.deepEqual(ch.map(v => v.n), Array.from({ length: 47 }, (_, i) => i + 1));
  for (const v of ch) {
    assert.ok(v.lines.length >= 2 && v.meaning.length > 60, `sloka ${v.n}`);
    assert.doesNotMatch([v.speaker, ...v.lines, v.meaning].join(), /[\u0900-\u0963A-Za-z]/, `sloka ${v.n}: other script`);
    assert.deepEqual(all[`1.${v.n}`], [v.speaker, ...v.lines].filter(Boolean));
  }
});
test("all 701 slokas are present", () => {
  const counts = [47,72,43,42,29,47,30,28,34,42,55,20,35,27,20,24,28,78];
  assert.deepEqual(Object.keys(all), counts.flatMap((n, c) => Array.from({ length: n }, (_, i) => `${c + 1}.${i + 1}`)));
});
test("every word has its time, in order, within the recording", () => {
  const count = t => t.split(/\s+/).filter(Boolean).length;
  for (const v of ch) for (const [k, key, text] of [["s", "st", [v.speaker, ...v.lines].join(" ")], ["t", "mt", v.meaning]]) {
    const f = `${root}audio/01/${String(v.n).padStart(2, "0")}${k}.mp3`, t = v[key].filter(x => x !== null);
    assert.equal(v[key].length, count(text), `${v.n} ${key}`); assert.equal(count(chatLetters(text)), count(text), `${v.n} English letters`);
    assert.ok(t.every((x, i) => !i || x >= t[i - 1]), `${v.n} ${key} order`);
    assert.ok(t.at(-1) < +execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]), `${v.n} ${key} end`);
  }
});
test("every audio file plays and is a sensible length", () => {
  for (const v of ch) for (const k of "st") {
    const f = `${root}audio/01/${String(v.n).padStart(2, "0")}${k}.mp3`;
    assert.ok(statSync(f).size > 20000, f);
    execFileSync("ffmpeg", ["-v", "error", "-xerror", "-i", f, "-f", "null", "-"]);
    const d = +execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]);
    if (k === "s") assert.ok(d > 8 && d < 60, `${f} ${d}s`);
    else { const rate = v.meaning.length / d; assert.ok(rate > 7 && rate < 22, `${f} ${rate} letters a second`); }
  }
});

test("Krishna's answers and names are all recorded, with lips to match", () => {
  const D = JSON.parse(readFileSync(root + "data/doubts.json")), N = JSON.parse(readFileSync(root + "data/names.json"));
  for (const [f, x] of [...D.map(d => [`krishna/${d.id}`, d]), ...N.map(n => [null, n])]) {
    const probe = ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0"];
    const s = f ? +execFileSync("ffprobe", [...probe, `${root}audio/${f}.mp3`]) : x.size / 8000; // 64 kbit/s
    assert.ok(Math.abs(s - x.lips.length / 15) < 0.3 && /[4-9]/.test(x.lips), `${f} ${s}s`);
    if (x.answer) { const r = x.answer.length / s; assert.ok(r > 6 && r < 20, `${f} ${r} letters a second`); } else assert.ok(s > 0.8 && s < 4, `${x.n} ${s}s`);
  }
  const pack = readFileSync(root + "audio/names.mp3"); assert.equal(N.at(-1).at + N.at(-1).size, pack.length);
  for (const x of N) assert.ok(pack.subarray(x.at, x.at + 3).toString() === "ID3" || pack[x.at] === 255, x.n);
  for (const d of D) for (const r of d.refs) assert.ok(all[r], d.id);
});
test("only the online answers can reach outside the phone", () => {
  for (const f of ["index.html", "app.css", "app.js", "ask.js", "core.js", "lang.js", "krishna.js", "flute.js", "cosmos.js", "sw.js"])
    assert.doesNotMatch(readFileSync(root + f, "utf8"), /https?:\/\/|claude\.|sendBeacon|WebSocket|XMLHttp/i, f);
});
test("online answers go to one service, with the key out of the address", async () => {
  const s = readFileSync(root + "online.js", "utf8"); assert.deepEqual(s.match(/https?:\/\/[^/"]+/g), ["https://generativelanguage.googleapis.com", "https://aistudio.google.com"]); assert.doesNotMatch(s, /[?&]key=/);
  const { pick, clean, lipsOf } = await import("../online.js"), m = n => ({ name: "models/" + n, supportedGenerationMethods: ["generateContent"] });
  assert.deepEqual(pick(["gemini-2.5-flash", "gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-2.5-flash-preview-tts", "gemini-3.8-flash-tts", "gemini-3.8-flash-image"].map(m)), { text: ["gemini-3.8-flash", "gemini-2.5-flash"], voice: ["gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts"] });
  assert.throws(() => clean({ answer: "" }, {})); assert.throws(() => clean({ answer: "only English" }, {})); assert.throws(() => clean(null, {}));
  assert.deepEqual(clean({ answer: "**శాంతి**", refs: ["2.47", "2.47", "toString"], mood: "x" }, { "2.47": [] }), { answer: "శాంతి", heard: "", danger: false, refs: ["2.47"], mood: "gentle" });
  assert.equal(lipsOf(new Int16Array(24000), 24000), "0".repeat(15));
});
