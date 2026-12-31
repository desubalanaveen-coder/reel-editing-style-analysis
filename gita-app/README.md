# భగవద్గీత: daily sloka and talking Krishna

One sloka a day (Sanskrit, then Telugu meaning), and a second screen where Krishna answers doubts in Telugu. Plain web files, no build step.

- `core.js` daily progress, question matching, Telugu in English letters · `app.js` listening screen · `ask.js` questions · `krishna.js` animates the picture · `flute.js` music · `lang.js` Telugu/English interface · `sw.js` offline use
- `tools/build.py CH verse.json`, `tools/slokas.py verse.json`, `tools/doubts.py`, `tools/flute.py` make text and audio (`pip install edge-tts numpy`, ffmpeg). `verse.json` is from [gita/gita](https://github.com/gita/gita) (Unlicense), as are the recitations.
- To add a chapter: write `tools/chNN_explain.txt`, run `build.py`, and extend `app.js`, which plays chapter 1 only.
- Tests: `node --test tests/*.test.mjs` and `node tests/e2e.cjs`

The pictures in `art/` and `icons/` were supplied by the family for this app; except `smile.jpg`, their owner is unknown, so do not reuse them. The app needs `art/krishna.jpg` (1119x1348), `art/smile.jpg` (835x1395, by ai.raasverse) and `art/arjuna.jpg`; face positions in `krishna.js` belong to those exact pictures.
The Telugu meanings and Krishna's answers are newly written and should be read by someone who knows the Gita.

## Voices, names and word times
- `python tools/build.py 1 verse.json` records the meanings and their word times; `python tools/align.py 1 MODEL_FOLDER` finds when each chanted word is sung. Run build.py again after align.py.
- `python tools/doubts.py` records Krishna's answers (`again` records over existing ones).
- The daily 9 AM reminder is a calendar file made on the phone (`reminder` in `core.js`), because a web app cannot wake itself without a server.
- To add a name: put it in `tools/names.txt`, then `python tools/names.py`.
- Online answers (`online.js`) are off until someone pastes their own Gemini API key in the app. The key stays in that phone's storage. Without a key nothing is sent out; `tests/content.test.mjs` checks this. Doubts that match the distress words are always answered from the phone.
