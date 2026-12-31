# భగవద్గీత: daily sloka and talking Krishna

One sloka a day (Sanskrit, then Telugu meaning), and a second screen where Krishna answers doubts in Telugu. Plain web files, no build step.

- `core.js` daily progress, question matching, Telugu in English letters · `app.js` listening screen · `ask.js` questions · `krishna.js` animates the picture · `flute.js` music · `lang.js` Telugu/English interface · `sw.js` offline use
- `tools/build.py CH verse.json`, `tools/slokas.py verse.json`, `tools/doubts.py`, `tools/flute.py` make text and audio (`pip install edge-tts numpy`, ffmpeg). `verse.json` is from [gita/gita](https://github.com/gita/gita) (Unlicense), as are the recitations.
- To add a chapter: write `tools/chNN_explain.txt`, run `build.py`, and extend `app.js`, which plays chapter 1 only.
- Tests: `node --test tests/*.test.mjs` and `node tests/e2e.cjs`

`art/` and `icons/` are not in git: the pictures were supplied for family use and their owner is unknown. The app needs `art/krishna.jpg` (1119x1348), `art/smile.jpg` (835x1395, by ai.raasverse) and `art/arjuna.jpg`; face positions in `krishna.js` belong to those exact pictures.
The Telugu meanings and Krishna's answers are newly written and should be read by someone who knows the Gita.
