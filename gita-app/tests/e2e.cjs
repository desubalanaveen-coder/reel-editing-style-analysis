// node tests/e2e.cjs [folder for pictures]   needs Playwright with Chromium
const { chromium, devices } = require("playwright"), http = require("http"), fs = require("fs"), path = require("path"), assert = require("assert/strict");
const ROOT = path.join(__dirname, ".."), OUT = process.argv[2];
const TYPE = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".mp3": "audio/mpeg", ".jpg": "image/jpeg", ".png": "image/png", ".woff2": "font/woff2", ".webmanifest": "application/manifest+json" };
const server = http.createServer((q, r) => {
  const f = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]).replace(/\/$/, "/index.html"));
  if (!f.startsWith(ROOT) || !fs.existsSync(f)) return r.writeHead(404).end();
  const b = fs.readFileSync(f), h = { "Content-Type": TYPE[path.extname(f)] ?? "text/plain", "Accept-Ranges": "bytes" }, m = /bytes=(\d+)-(\d*)/.exec(q.headers.range ?? "");
  if (!m) return r.writeHead(200, { ...h, "Content-Length": b.length }).end(b);
  const a = +m[1], z = m[2] ? +m[2] : b.length - 1;
  r.writeHead(206, { ...h, "Content-Range": `bytes ${a}-${z}/${b.length}`, "Content-Length": z - a + 1 }).end(b.subarray(a, z + 1));
});
const says = async (p, f, name = "పార్థ") => { // first the name, then the answer
  const id = JSON.parse(require("fs").readFileSync(__dirname + "/../data/names.json")).find(x => x.n === name).id;
  await p.waitForFunction(id => heard.includes(`names/${id}`), id); await p.waitForFunction(f => sounds[0].src.endsWith(f) && !sounds[0].paused && sounds[0].currentTime > 0, f);
};
// sounds[0] is Krishna, sounds[1] is the sloka player
const track = () => { window.sounds = []; window.heard = []; const A = Audio; window.Audio = function (...a) { const x = new A(...a); sounds.push(x); x.addEventListener("playing", () => heard.push(x.src.startsWith("blob:") ? "names/" + x.dataset.name : x.src.split("/audio/")[1])); return x; }; };
const nearEnd = (p, i) => p.evaluate(async i => { const a = sounds[i]; while (!(a.duration > 0) || a.paused) await new Promise(r => setTimeout(r, 50)); a.currentTime = a.duration - 0.25; }, i);
const src = (p, i = 1) => p.evaluate(i => sounds[i].src.split("/audio/")[1], i);
const playing = (p, i = 1) => p.waitForFunction(i => { const a = sounds[i]; return !a.paused && a.currentTime > 0.05; }, i);

let browser, url;
async function open(opts = {}, init) {
  const { english, ...o } = opts, c = await browser.newContext({ ...devices["Pixel 7"], serviceWorkers: "block", ...o }), p = await c.newPage(), errs = [];
  if (!english) await p.addInitScript(() => { try { localStorage.getItem("gita.lang") ?? localStorage.setItem("gita.lang", "te"); } catch { /* blocked */ } });
  p.on("pageerror", e => errs.push(e.message)); await p.addInitScript(track); if (init) await p.addInitScript(init);
  await p.goto(url); await p.waitForSelector("#list button"); p.errs = errs; p.setDefaultTimeout(8000); return p;
}
const T = {
  async "daily sloka: Sanskrit, meaning, done, resumes next day"() {
    const p = await open(); await p.clock.install({ time: new Date(2027, 0, 1, 8) }); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForSelector("#list button");
    assert.match(await p.textContent("#where"), /శ్లోకం 1$/); await p.clock.resume();
    await p.click("#play"); await playing(p); assert.equal(await src(p), "01/01s.mp3");
    await nearEnd(p, 1); await p.waitForFunction(() => sounds[1].src.includes("01t")); await playing(p); assert.equal(await p.getAttribute("#flute", "data-level"), "0.17");
    await nearEnd(p, 1); await p.waitForFunction(() => document.querySelector("#status").textContent.includes("పూర్తయింది"));
    assert.equal(await p.getAttribute("#play", "aria-label"), "వినండి");
    await p.reload(); await p.waitForSelector("#list button"); assert.match(await p.textContent("#where"), /శ్లోకం 1$/);
    await p.clock.setSystemTime(new Date(2027, 0, 5, 8)); // the app stayed open; four days pass
    await p.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
    assert.match(await p.textContent("#where"), /శ్లోకం 2$/); return p;
  },
  async "controls: next, previous, repeat, slow, browse, rapid taps"() {
    const p = await open();
    assert.ok(await p.isDisabled("#prev")); await p.click("#next"); assert.equal(await p.textContent("#heading"), "శ్లోకం 2"); await p.click("#prev");
    await p.click("#slow"); await p.click("#play"); await playing(p); assert.equal(await p.evaluate(() => sounds[1].playbackRate), 0.8);
    for (let i = 0; i < 6; i++) await p.click("#next", { noWaitAfter: true });
    await playing(p); assert.equal(await src(p), "01/07s.mp3"); assert.equal(await p.evaluate(() => sounds[1].playbackRate), 0.8);
    assert.equal(await p.evaluate(() => sounds.filter(a => !a.paused).length), 1);
    await p.click("#repeat"); await nearEnd(p, 1); await p.waitForFunction(() => sounds[1].src.includes("07t")); await playing(p); await nearEnd(p, 1);
    await p.waitForFunction(() => sounds[1].src.includes("07s")); await playing(p);
    for (let i = 0; i < 5; i++) await p.click("#play"); assert.equal(await p.evaluate(() => sounds[1].paused), true);
    await p.locator("#list button").nth(46).click(); await playing(p); assert.equal(await src(p), "01/47s.mp3"); assert.ok(await p.isDisabled("#next"));
    await p.click("#goToday"); assert.equal(await p.textContent("#heading"), "నేటి శ్లోకం"); return p;
  },
  async "broken audio says so and recovers"() {
    const p = await open(); await p.route("**/*.mp3", r => r.abort());
    await p.reload(); await p.waitForSelector("#list button"); await p.click("#play"); await p.waitForFunction(() => document.querySelector("#status").textContent.includes("ఆడియో రాలేదు"));
    await p.unroute("**/*.mp3"); await p.click("#play"); await playing(p); return p;
  },
  async "damaged or blocked storage still opens"() {
    const p = await open({}, () => { Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } }); });
    await p.click("#play"); await playing(p); return p;
  },
  async "Krishna answers by himself, lips move, listening stops"() {
    const p = await open(); await p.click("#play"); await playing(p);
    await p.click("[data-view=krishna]"); assert.equal(await p.evaluate(() => sounds[1].paused), true);
    await p.waitForSelector("#figure[data-ready]"); await p.waitForSelector("#send:enabled");
    await p.fill("#doubt", "naaku chala kopam vastundi"); await p.click("#send"); await says(p, "krishna/anger.mp3");
    assert.equal(await p.getAttribute("#figure", "data-speaking"), "true");
    assert.match(await p.textContent(".him"), /భగవద్గీత 2.62/); assert.match(await p.textContent(".him > p"), /^Hey Partha, kopam/);
    await p.click("text=తెలుగు అక్షరాల్లో"); assert.match(await p.textContent(".him > p"), /^హే పార్థా/);
    await p.waitForFunction(() => document.querySelector("#figure").dataset.scene === "smile"); assert.equal(await p.getAttribute("#flute", "data-level"), "0.17"); await p.waitForSelector("#flute[data-ready]");
    await p.click("#flute"); assert.equal(await p.getAttribute("#flute", "data-level"), "0"); await p.click("#flute");
    if (OUT) for (let i = 0; i < 4; i++) { await p.waitForTimeout(900); await p.locator(".stage").screenshot({ path: `${OUT}/talk${i}.png` }); }
    await p.click("[data-view=listen]"); assert.equal(await p.evaluate(() => sounds[0].paused), true); assert.equal(await p.getAttribute("#figure", "data-speaking"), "false"); assert.equal(await p.getAttribute("#flute", "data-level"), "0"); return p;
  },
  async "distress gets the helpline; unknown questions are honest"() {
    const p = await open(); await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled");
    await p.fill("#doubt", "naku chanipovalani undi"); await p.click("#send"); assert.equal(await p.getAttribute(".call", "href"), "tel:14416");
    await p.waitForFunction(() => document.querySelector("#figure").dataset.mood === "tender");
    await p.fill("#doubt", "cricket score <img src=x onerror=alert(1)>"); await p.click("#send");
    assert.match(await p.textContent(".him"), /naa daggara ippudu ledu/); assert.equal(await p.locator("#chat img").count(), 0); assert.equal(await p.locator("#starters button").count(), 54); return p;
  },
  async "Krishna calls the listener by name, and remembers it"() {
    const p = await open(); await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); await p.click("#name"); await p.fill("#nameBox", "Varshitha"); await p.keyboard.press("Enter");
    await says(p, "krishna/name.mp3", "వర్షిత"); assert.match(await p.textContent(".him > p"), /^హే వర్షితా, నీ పేరు/); assert.equal(await p.textContent("#nameText"), "హే వర్షితా");
    await p.reload(); await p.waitForSelector("#list button"); await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled");
    await p.fill("#doubt", "naaku bhayam ga undi"); await p.click("#send"); await says(p, "krishna/fear.mp3", "వర్షిత"); assert.match(await p.textContent(".him > p"), /^Hey Varshitha, /);
    await p.fill("#doubt", "naa peru Akhila"); await p.click("#send"); await says(p, "krishna/name.mp3", "అఖిల"); assert.match(await p.textContent(".him > p"), /^Hey Akhila, /);
    if (OUT) await p.screenshot({ path: `${OUT}/name.png` });
    await p.fill("#doubt", "my name is Zoya"); await p.click("#send"); await says(p, "krishna/name.mp3"); assert.match(await p.textContent(".him > p"), /^Hey Zoya, /); assert.match(await p.textContent("#nameNote"), /రికార్డు/);
    await p.click("#name"); await p.fill("#nameBox", ""); await p.click("#nameForm button"); assert.match(await p.textContent(".him > p"), /^హే పార్థా, /); assert.equal(await p.textContent("#nameNote"), ""); return p;
  },
  async "nothing leaves the phone, even when Claude is there"() {
    const p = await open({}, () => { window.touched = 0; window.claude = new Proxy({}, { get() { window.touched++; } }); }); const away = []; p.on("request", r => { if (!/^(data|blob):/.test(r.url()) && new URL(r.url()).hostname !== "localhost") away.push(r.url()); });
    await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); await p.fill("#doubt", "my boss shouts at me"); await p.click("#send"); await says(p, "krishna/office.mp3");
    await p.fill("#doubt", "I want to die"); await p.click("#send"); await p.waitForSelector(".call"); assert.equal(await p.evaluate(() => touched), 0); assert.deepEqual(away, []); return p;
  },
  async "spoken doubt is sent by itself and answered aloud"() {
    const p = await open({}, () => { window.SpeechRecognition = undefined; window.webkitSpeechRecognition = class { start() { window.lang = this.lang; const say = (t, f) => this.onresult?.({ results: [Object.assign([{ transcript: t }], { isFinal: f })] });
      setTimeout(() => say("నాకు చాలా", false), 100); setTimeout(() => say("నాకు చాలా కోపం వస్తోంది", true), 300); } stop() {} }; });
    await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); await p.click("#mic"); assert.match(await p.textContent("#micText"), /వింటున్నాను/); assert.equal(await p.getAttribute("#flute", "data-level"), "0");
    await p.waitForSelector(".verse"); assert.equal(await p.evaluate(() => lang), "te-IN"); await says(p, "krishna/anger.mp3");
    assert.match(await p.textContent("#micText"), /మాట్లాడి/); return p;
  },
  async "online answers: spoken doubt, new voice, failures, bad key"() {
    const p = await open({}, () => {
      navigator.mediaDevices.getUserMedia = async () => { const c = new AudioContext(), o = c.createOscillator(), g = c.createGain(), d = c.createMediaStreamDestination(); g.gain.value = window.silent ? 0 : 0.4; o.connect(g).connect(d); o.start(); setTimeout(() => (g.gain.value = 0), 900); window.track = d.stream.getTracks()[0]; return d.stream; };
    });
    const sent = []; let mode = "ok";
    await p.route("https://generativelanguage.googleapis.com/**", r => {
      const u = r.request().url(), h = { "access-control-allow-origin": "*", "access-control-allow-headers": "*" }, json = (x, status = 200) => r.fulfill({ status, headers: h, contentType: "application/json", body: JSON.stringify(x) });
      if (r.request().method() === "OPTIONS") return r.fulfill({ status: 200, headers: h });
      assert.doesNotMatch(u, /good-key/); if (r.request().headers()["x-goog-api-key"] !== "good-key") return json({}, 400);
      if (u.includes("models?")) return json({ models: ["gemini-flash-latest", "gemini-9-flash", "gemini-9-flash-tts"].map(n => ({ name: "models/" + n, supportedGenerationMethods: ["generateContent"] })) });
      const b = r.request().postDataJSON(); sent.push(b); if (mode === "down") return json({}, 503);
      const part = x => json({ candidates: [{ content: { parts: [x] } }] });
      if (u.includes("tts")) { if (mode === "novoice") return json({}, 429); const n = new Int16Array(24000).map((_, i) => 9000 * Math.sin(i / 20)); return part({ inlineData: { mimeType: "audio/L16;codec=pcm;rate=24000", data: Buffer.from(n.buffer).toString("base64") } }); }
      return part({ text: JSON.stringify(mode === "danger" ? { heard: "x", answer: "x", refs: [], mood: "gentle", danger: true } : { heard: "నా కుక్క పారిపోయింది", answer: "నీ బాధ నాకు తెలుసు. ధైర్యంగా వెతుకు.", refs: ["2.14", "99.1"], mood: "tender", danger: false }) });
    });
    await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); assert.match(await p.textContent("#keyText"), /ఆఫ్/);
    await p.click("#key"); await p.fill("#keyBox", "wrong"); await p.press("#keyBox", "Enter"); await p.waitForFunction(() => /పని చేయలేదు/.test(document.querySelector("#keyNote").textContent)); assert.match(await p.textContent("#keyText"), /ఆఫ్/);
    await p.fill("#keyBox", " good-key "); await p.press("#keyBox", "Enter"); await p.waitForFunction(() => /ఆన్/.test(document.querySelector("#keyText").textContent)); assert.ok(await p.isHidden("#keyForm"));
    await p.click("#mic"); await p.waitForSelector(".him .verse"); assert.equal(await p.textContent(".me"), "నా కుక్క పారిపోయింది"); assert.equal(await p.locator(".verse").count(), 1);
    assert.match(sent[0].contents[0].parts[0].inlineData.mimeType, /^audio\/(webm|m4a)$/); assert.ok(sent[0].contents[0].parts[0].inlineData.data.length > 500); assert.equal(await p.evaluate(() => track.readyState), "ended");
    await p.waitForFunction(() => heard.length >= 2 && sounds[0].src.startsWith("blob:") && sounds[0].duration < 1.1); // the new voice, after the name
    if (OUT) await p.screenshot({ path: `${OUT}/online.png` });
    mode = "novoice"; await p.fill("#doubt", "enduku?"); await p.click("#send"); await p.waitForFunction(() => document.querySelector(".me").textContent === "enduku?" && document.querySelector(".him .verse")); assert.equal(sent.filter(b => b.systemInstruction).at(-1).contents.length, 3);
    mode = "down"; await p.fill("#doubt", "naku kopam vastundi"); await p.click("#send"); await p.waitForSelector(".him .note:last-child"); await says(p, "krishna/anger.mp3");
    const n = sent.length; mode = "ok"; await p.fill("#doubt", "I want to die"); await p.click("#send"); await p.waitForSelector(".call"); assert.equal(sent.length, n); // never sent out
    mode = "danger"; await p.fill("#doubt", "evaro nannu kodutunnaru"); await p.click("#send"); await p.waitForFunction(() => document.querySelector(".me").textContent.startsWith("evaro") && document.querySelector(".call"));
    await p.evaluate(() => (window.silent = true)); mode = "ok"; const k = sent.length; await p.click("#mic"); await p.waitForTimeout(300); await p.click("#mic"); await p.waitForFunction(() => /వినబడలేదు/.test(document.querySelector("#micText").textContent)); assert.equal(sent.length, k);
    await p.reload(); await p.waitForSelector("#list button"); await p.click("[data-view=krishna]"); await p.waitForFunction(() => /ఆన్/.test(document.querySelector("#keyText").textContent));
    await p.click("#key"); await p.press("#keyBox", "Enter"); await p.waitForFunction(() => /ఆఫ్/.test(document.querySelector("#keyText").textContent)); assert.equal(await p.evaluate(() => localStorage.getItem("gita.key")), null); return p;
  },
  async "a mic that never answers does not leave you waiting"() {
    const p = await open({}, () => { window.SpeechRecognition = undefined; window.webkitSpeechRecognition = class { start() {} stop() {} }; });
    await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); await p.click("#mic"); await p.waitForFunction(() => document.querySelector("#micText").textContent.includes("కీబోర్డ్"), null, { timeout: 12000 }); return p;
  },
  async "daily 9 o'clock reminder uses the name and remembers it"() {
    const p = await open({ english: true }); await p.click("#remind"); await p.fill("#remindName", " Akhila "); if (OUT) await p.screenshot({ path: `${OUT}/remind.png`, fullPage: true });
    const [d] = await Promise.all([p.waitForEvent("download"), p.click("#remindForm button")]); assert.equal(d.suggestedFilename(), "daily-sloka.ics");
    const t = fs.readFileSync(await d.path(), "utf8"); assert.match(t, /SUMMARY:Hey Akhila\\, listen to today's sloka/); assert.match(t, /T090000/); assert.match(await p.textContent("#remindNote"), /Add/);
    await p.reload(); await p.waitForSelector("#list button"); await p.click("#remind"); assert.equal(await p.inputValue("#remindName"), "Akhila");
    await p.click("[data-view=krishna]"); await p.waitForFunction(() => document.querySelector("#nameText").textContent === "Hey Akhila"); return p;
  },
  async "the next day brings the next sloka, even half heard"() {
    const p = await open(); await p.clock.install({ time: new Date(2027, 0, 1, 9) }); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForSelector("#list button"); await p.clock.resume();
    await p.click("#play"); await playing(p); await p.click("#play");
    for (const d of [2, 3]) { await p.clock.setSystemTime(new Date(2027, 0, d, 9)); await p.reload(); await p.waitForSelector("#list button"); assert.match(await p.textContent("#where"), new RegExp(`శ్లోకం ${d}$`)); }
    await p.click("#play"); await playing(p); assert.equal(await src(p), "01/03s.mp3"); return p;
  },
  async "inside another site: sloka by date, typing box opens at once"() {
    const p = await open(); await p.clock.install({ time: new Date(2027, 0, 1, 9) }); await p.evaluate(u => { document.body.innerHTML = `<iframe src="${u}" style="width:400px;height:800px"></iframe>`; }, url);
    const f = p.frameLocator("iframe"); await f.locator("#list button").first().waitFor(); assert.match(await f.locator("#where").textContent(), /శ్లోకం 2$/);
    await f.locator("[data-view=krishna]").click(); await f.locator("#send:enabled").waitFor(); await f.locator("#mic").click(); assert.match(await f.locator("#micText").textContent(), /కీబోర్డ్/);
    assert.equal(await f.locator("#doubt").evaluate(e => document.activeElement === e), true); return p;
  },
  async "without a usable mic, keyboard speech is sent by itself"() {
    const p = await open({}, () => { window.SpeechRecognition = undefined; window.webkitSpeechRecognition = class { start() { setTimeout(() => this.onerror?.({ error: "not-allowed" }), 50); setTimeout(() => this.onend?.(), 60); } stop() {} }; });
    await p.click("[data-view=krishna]"); await p.waitForSelector("#send:enabled"); await p.click("#mic"); await p.waitForFunction(() => document.querySelector("#micText").textContent.includes("కీబోర్డ్"));
    assert.equal(await p.evaluate(() => document.activeElement.id), "doubt"); await p.keyboard.insertText("నాకు"); await p.waitForTimeout(600); await p.keyboard.insertText(" భయంగా ఉంది");
    await p.waitForSelector(".verse"); await says(p, "krishna/fear.mp3");
    await p.click("#mic"); await p.keyboard.insertText("కోపం"); await p.click("[data-view=listen]"); await p.waitForTimeout(2900); assert.equal(await p.evaluate(() => sounds[0].paused), true); return p;
  },
  async "everything works with no internet after saving"() {
    const p = await open({ serviceWorkers: "allow" }); await p.waitForSelector("#download:not([hidden])"); // saves by itself
    await p.waitForFunction(() => document.querySelector("#download").textContent.startsWith("భద్రపరచబడింది"), null, { timeout: 60000 });
    await p.context().setOffline(true); server.blocked = true; await p.reload(); await p.waitForSelector("#list button"); await p.waitForFunction(() => navigator.serviceWorker.controller);
    const r = await p.evaluate(async () => { const x = await fetch("audio/01/20t.mp3", { headers: { Range: "bytes=100-299" } }); return [x.status, (await x.arrayBuffer()).byteLength]; }); assert.deepEqual(r, [206, 200]);
    await p.click("#play"); await playing(p); await nearEnd(p, 1); await p.waitForFunction(() => sounds[1].src.includes("t.mp3")); await playing(p);
    await p.click("[data-view=krishna]"); await p.waitForSelector("#figure[data-ready]"); await p.waitForSelector("#starters button"); await p.locator("#starters button").nth(2).click(); await playing(p, 0); return p;
  },
  async "the lit word moves with the voice, in both kinds of letters"() {
    const p = await open(); await p.waitForSelector("#list button"); assert.equal(await p.locator(".w.now").count(), 0);
    const V = JSON.parse(require("fs").readFileSync(__dirname + "/../data/ch01.json"))[0];
    await p.click("#play"); await playing(p);
    const at = async (t, box, text, n) => { await p.evaluate(t => { sounds[1].currentTime = t; }, t); await p.waitForFunction(([b, n]) => document.querySelector(`#${b} .w.now`)?.dataset.n == n, [box, n]);
      assert.equal(await p.locator(".w.now").count(), 2); assert.equal(await p.textContent(`#${box} .w.now`), text.split(/\s+/)[n]); assert.equal(await p.getAttribute(`#${box}Chat .w.now`, "data-n"), String(n)); };
    const sl = [V.speaker, ...V.lines].join(" "); for (const n of [3, 6, 4]) await at(V.st[n] + 0.1, "sloka", sl, n);
    const a = await p.getAttribute("#sloka .w.now", "data-n"); await p.waitForFunction(a => document.querySelector("#sloka .w.now").dataset.n !== a, a, { timeout: 9000 }); // moves by itself
    if (OUT) await p.screenshot({ path: `${OUT}/word1.png` });
    await nearEnd(p, 1); await p.waitForFunction(() => sounds[1].src.includes("t.mp3")); await playing(p); for (const n of [8, 20]) await at(V.mt[n] + 0.05, "meaning", V.meaning, n);
    await p.waitForTimeout(900); assert.ok(await p.evaluate(() => [...document.querySelectorAll(".w.now")].some(e => { const r = e.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; })));
    if (OUT) await p.screenshot({ path: `${OUT}/word2.png` });
    await p.evaluate(() => document.querySelector("#next").click()); await p.waitForFunction(() => sounds[1].src.includes("02s")); await p.waitForFunction(() => document.querySelectorAll("#meaning .now").length === 0); return p;
  },
  async "English interface: all words switch, slokas stay Telugu, choice is remembered"() {
    const p = await open({ english: true }); assert.equal(await p.textContent("#heading"), "Today's sloka"); await p.click("[data-view=krishna]"); await p.waitForSelector("#starters button");
    const left = v => p.evaluate(v => { document.querySelectorAll("#sloka,#meaning,#lang,.verse,.him > p").forEach(e => e.dataset.skip = 1); const out = []; const w = document.createTreeWalker(document.getElementById(v), NodeFilter.SHOW_TEXT);
      for (let n; (n = w.nextNode());) if (/[\u0c00-\u0c7f]/.test(n.data) && !n.parentElement.closest("[data-skip]")) out.push(n.data); return out; }, v);
    await p.click("text=More doubts"); assert.deepEqual(await left("krishna"), []); assert.deepEqual(await left("listen"), []);
    await p.click("text=How do I meditate?"); await says(p, "krishna/meditate.mp3"); assert.match(await p.textContent(".him > p"), /^Hey Partha/);
    await p.reload(); await p.waitForSelector("#list button"); assert.equal(await p.textContent("#heading"), "Today's sloka"); assert.match(await p.textContent("#sloka"), /ధర్మక్షేత్రే/); assert.match(await p.textContent("#slokaChat"), /^Dharmakshetre Kurukshetre/); assert.match(await p.textContent("#meaning"), /ధృతరాష్ట్రుడు/); assert.match(await p.textContent("#meaningChat"), /^Dhrutaraashtrudu Sanjayunni/);
    if (OUT) await p.screenshot({ path: `${OUT}/en.png` }); for (const v of ["krishna", "listen"]) { await p.click(`[data-view=${v}]`); assert.equal(await p.evaluate(() => [...document.querySelectorAll("button")].filter(b => b.offsetWidth && b.scrollWidth > b.clientWidth + 1).length), 0); }
    await p.click("#lang"); assert.equal(await p.textContent("#heading"), "నేటి శ్లోకం"); assert.equal(await p.textContent("#next"), "తర్వాతది"); return p;
  },
  async "fits small and large screens"() {
    for (const [width, height] of [[320, 568], [390, 844], [820, 1180], [1280, 800]]) {
      const p = await open({ viewport: { width, height } });
      for (const v of ["listen", "krishna"]) { await p.click(`[data-view=${v}]`); await p.waitForTimeout(400);
        const over = await p.evaluate(() => [document.documentElement.scrollWidth - innerWidth, ...[...document.querySelectorAll("button")].filter(b => b.offsetWidth && (b.scrollWidth > b.clientWidth + 1 || b.offsetHeight < 44)).map(b => b.textContent)]);
        assert.deepEqual(over, [0], `${width} ${v}`); if (OUT) await p.screenshot({ path: `${OUT}/${width}-${v}.png` }); }
      assert.deepEqual(p.errs, []); await p.context().close();
    }
  },
};
(async () => {
  await new Promise(r => server.listen(0, r)); url = `http://localhost:${server.address().port}/`;
  browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=user-gesture-required"] });
  let bad = 0; const jobs = Object.entries(T);
  await Promise.all([0, 1, 2].map(async () => { for (let j; (j = jobs.shift());) try { const p = await j[1](); if (p) { assert.deepEqual(p.errs, []); await p.context().close(); } console.log("ok  ", j[0]); } catch (e) { bad++; console.log("FAIL", j[0], "\n    ", String(e.message).slice(0, 500), e.stack.match(/e2e\.cjs:\d+/)?.[0]); } }));
  await browser.close(); server.close(); process.exit(bad ? 1 : 0);
})();
