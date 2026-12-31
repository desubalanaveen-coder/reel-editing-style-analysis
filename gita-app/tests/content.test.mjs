import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";
import { execFileSync } from "node:child_process";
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
