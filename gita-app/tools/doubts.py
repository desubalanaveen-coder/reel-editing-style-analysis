"""Krishna's stored answers, voice and lip movement: python tools/doubts.py"""
import asyncio, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from build import APP, HZ, pcm, speak

FPS = 15
AGAIN = "again" in sys.argv  # record over the old voice
KRISHNA = "en-US-BrianMultilingualNeural"  # a soft, warm voice that speaks Telugu
rng = np.random.default_rng(7)


def temple_echo():
    """A long soft hall: fading noise that loses its brightness, after a short gap."""
    n = int(2.4 * HZ); t = np.arange(n) / HZ
    x = rng.standard_normal(n) * np.exp(-t * 2.6)
    for _ in range(3): x = np.convolve(x, np.ones(7) / 7, "same")
    x[:int(0.03 * HZ)] = 0
    return x / np.sqrt(np.sum(x ** 2))


ECHO, MOUTH = temple_echo(), {}


def finish(src, dst, lead=0.15, tail=1.5):
    x = (src if isinstance(src, np.ndarray) else pcm(src)).astype(np.float64) / 32768
    loud = np.flatnonzero(np.abs(x) > 0.006); cut = max(0, loud[0] - 800); x = x[cut:loud[-1] + 2400]
    # Warmth: lift below 200 Hz a little, soften harsh treble
    f = np.fft.rfftfreq(len(x), 1 / HZ); X = np.fft.rfft(x)
    x = np.fft.irfft(X * (1 + 0.25 * np.exp(-((f - 140) / 90) ** 2)) * (1 - 0.12 / (1 + np.exp(-(f - 5200) / 500))), len(x))
    x *= 0.09 / np.sqrt(np.mean(x ** 2))
    dry = np.concatenate([np.zeros(int(lead * HZ)), x, np.zeros(int(tail * HZ))]); n = len(dry)
    size = 2 ** int(np.ceil(np.log2(n + len(ECHO))))
    wet = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(ECHO, size), size)[:n]
    fade = np.clip(np.minimum(np.arange(n) / (0.05 * HZ), (n - np.arange(n)) / (min(1.2, tail) * HZ)), 0, 1)
    mix = (dry + 0.11 * wet) * np.minimum(1, fade * 4)
    part = Path(str(dst) + ".part")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-i", "-", "-af", "alimiter=limit=0.9:level=0",
                    "-b:a", "64k", "-f", "mp3", str(part)], input=(np.clip(mix * 1.5, -1, 1) * 32767).astype(np.int16).tobytes(), check=True, timeout=60)
    # Loudness of the plain voice 15 times a second, as digits 0-9, moves the lips.
    step = HZ // FPS; rms = np.array([np.sqrt(np.mean(dry[i:i + step] ** 2)) for i in range(0, n, step)])
    v = np.clip(9.4 * np.clip(rms / np.percentile(rms[rms > 0.01], 90) - 0.08, 0, None) ** 0.85, 0, 9)
    part.replace(dst)
    dst.with_suffix(".lips").write_text("".join(str(int(a)) for a in v))
    return cut / HZ - lead


async def main():
    slokas = json.load(open(APP / "data/slokas.json"))
    folder = APP / "audio/krishna"; folder.mkdir(parents=True, exist_ok=True)
    out, gate = [], asyncio.Semaphore(4)

    async def record(answer, mp3):
        async with gate:
            with tempfile.TemporaryDirectory() as tmp:
                await speak(answer, KRISHNA, mp3, tmp, finish, rate="-9%")

    rows = []
    for line in (APP / "tools/doubts.txt").read_text().splitlines():
        if not line or line[0] == "#": continue
        id, mood, q, keys, refs, answer = line.split("|")
        refs = [r for r in refs.split(",") if r]; assert all(r in slokas for r in refs), id
        mp3 = folder / f"{id}.mp3"
        rows.append((id, mood, q, keys, refs, answer, mp3))
    await asyncio.gather(*(record(r[5], r[6]) for r in rows if AGAIN or not r[6].exists()))
    for id, mood, q, keys, refs, answer, mp3 in rows:
        out.append({"id": id, "mood": mood, "q": q, "keys": [k for k in keys.split(",") if k], "refs": refs, "answer": answer,
                    "lips": mp3.with_suffix(".lips").read_text()})
    (APP / "data/doubts.json").write_text("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in out) + "\n]\n")

if __name__ == "__main__":
    asyncio.run(main())
