"""Build one chapter: python tools/build.py 1 verse.json   (needs edge-tts, ffmpeg)"""
import asyncio, json, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path
import edge_tts
import numpy as np

APP = Path(__file__).resolve().parent.parent
RECITE = "https://raw.githubusercontent.com/gita/gita/main/data/verse_recitation/{}/{}.mp3"
VOICE, RATE = "te-IN-ShrutiNeural", "-8%"
HZ = 24000
# Slips in the source text, corrected before converting to Telugu script.
FIX = [("ृ़", "ॄ"), ("श्चशुराः", "श्वशुराः"), ("श्रृ", "शृ"), ("शङ्खान्दध्मुः", "शङ्खान् दध्मुः")]
NASAL = {"ङ": "कखगघ", "ञ": "चछजझ", "ण": "टठडढ", "न": "तथदध", "म": "पफबभ"}


def to_telugu(s):
    for a, b in FIX:
        s = s.replace(a, b)
    for n, stops in NASAL.items():  # Telugu books write these as sunna: పాండవ, not పాణ్డవ
        s = re.sub(f"{n}्(?=[{stops}])", "ं", s)
    return "".join(chr(ord(c) + 0x300) if 0x900 <= ord(c) <= 0x963 else c for c in s)


SPEAKER = re.compile(r"^\s*((?:धृतराष्ट्र|सञ्जय|संजय|अर्जुन|श्री\s*भगवान)\s*[उु]वाच)")


def parse(text):
    """-> (speaker or '', [line, ...])"""
    text = re.sub(r"[।॥\s]*\d+\s*\.\s*\d+\s*[।॥]*\s*$", "", text.strip())
    text = re.sub("्ि([क-ह])", r"्\1ि", text)  # vowel sign typed before its consonant
    m = SPEAKER.match(text)
    speaker = " ".join(m[1].split()) if m else ""
    body = text[m.end():] if m else text
    lines = [" ".join(l.split()) for l in re.split(r"[।॥\n]+", body) if l.strip()]
    return to_telugu(speaker), [to_telugu(l) for l in lines]


def pcm(src):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-ac", "1", "-ar", str(HZ),
                          "-f", "s16le", "-"], check=True, capture_output=True, timeout=60).stdout
    return np.frombuffer(raw, np.int16)


def encode(src, dst):
    """Trim silent ends, even out loudness, and only leave a finished file behind."""
    x = pcm(src)
    loud = np.flatnonzero(np.abs(x.astype(np.int32)) > 200)
    x = x[max(0, loud[0] - HZ // 6):loud[-1] + HZ // 3]
    part = Path(str(dst) + ".part")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-i", "-",
                    "-af", "loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", str(HZ), "-b:a", "48k", "-f", "mp3", str(part)],
                   input=x.tobytes(), check=True, timeout=60)
    part.replace(dst)


async def speak(text, voice, dst, tmp, finish=encode, **how):
    for attempt in range(5):
        try:
            await asyncio.wait_for(edge_tts.Communicate(text, voice, **{"rate": RATE, **how}).save(f"{tmp}/t.mp3"), 60)
            return finish(f"{tmp}/t.mp3", dst)
        except Exception as e:
            print(f"{dst.name} attempt {attempt + 1}: {e!r}", flush=True)
            await asyncio.sleep(5 * (attempt + 1))
    raise SystemExit(f"{dst}: speech failed")


async def main(ch, verse_file):
    verses = [v for v in json.load(open(verse_file)) if v["chapter_number"] == ch]
    verses.sort(key=lambda v: v["verse_number"])
    explain = dict(l.split("|", 1) for l in
                   (APP / f"tools/ch{ch:02}_explain.txt").read_text().splitlines() if l)
    out, audio = [], APP / f"audio/{ch:02}"
    audio.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for v in verses:
            n = v["verse_number"]
            speaker, lines = parse(v["text"])
            meaning = explain[str(n)].strip()
            out.append({"n": n, "speaker": speaker, "lines": lines, "meaning": meaning})
            s, t = audio / f"{n:02}s.mp3", audio / f"{n:02}t.mp3"
            if not s.exists():
                urllib.request.urlretrieve(RECITE.format(ch, n), f"{tmp}/s.mp3")
                encode(f"{tmp}/s.mp3", s)
            if not t.exists():
                await speak(meaning, VOICE, t, tmp)
    (APP / f"data/ch{ch:02}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), sys.argv[2]))
