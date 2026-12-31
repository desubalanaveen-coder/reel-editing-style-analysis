"""Krishna's stored answers, voice and lip movement: python tools/doubts.py"""
import asyncio, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from build import APP, HZ, pcm, speak

FPS, LEAD, TAIL = 15, 0.7, 2.6
rng = np.random.default_rng(7)


def temple_echo():
    """A long soft hall: fading noise that loses its brightness, after a short gap."""
    n = int(2.4 * HZ); t = np.arange(n) / HZ
    x = rng.standard_normal(n) * np.exp(-t * 2.6)
    for _ in range(3): x = np.convolve(x, np.ones(7) / 7, "same")
    x[:int(0.03 * HZ)] = 0
    return x / np.sqrt(np.sum(x ** 2))


def tanpura(seconds):
    """Quiet drone (Pa, Sa, Sa, low Sa) with the buzzing overtones that bloom after each pluck."""
    n = int(seconds * HZ); out = np.zeros(n + 5 * HZ); t = np.arange(5 * HZ) / HZ; sa = 116.54
    for k, start in enumerate(np.arange(0, seconds, 1.1)):
        f = sa * [0.75, 1, 1, 0.5][k % 4]; note = np.zeros_like(t)
        for h in range(1, 13):
            note += np.sin(2 * np.pi * f * h * t + h) / h ** 0.9 * np.exp(-t * (0.55 + 0.08 * h)) * (1 - np.exp(-t * (30 / h)))
        i = int(start * HZ); out[i:i + len(note)] += note[:len(out) - i]
    return out[:n] / np.abs(out).max()


ECHO, MOUTH = temple_echo(), {}


def finish(src, dst):
    x = pcm(src).astype(np.float64) / 32768
    loud = np.flatnonzero(np.abs(x) > 0.006); x = x[max(0, loud[0] - 800):loud[-1] + 2400]
    # Warmth: lift below 200 Hz a little, soften harsh treble
    f = np.fft.rfftfreq(len(x), 1 / HZ); X = np.fft.rfft(x)
    x = np.fft.irfft(X * (1 + 0.55 * np.exp(-((f - 140) / 90) ** 2)) * (1 - 0.35 / (1 + np.exp(-(f - 5200) / 500))), len(x))
    x *= 0.09 / np.sqrt(np.mean(x ** 2))
    dry = np.concatenate([np.zeros(int(LEAD * HZ)), x, np.zeros(int(TAIL * HZ))]); n = len(dry)
    size = 2 ** int(np.ceil(np.log2(n + len(ECHO))))
    wet = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(ECHO, size), size)[:n]
    fade = np.clip(np.minimum(np.arange(n) / (0.8 * HZ), (n - np.arange(n)) / (2.2 * HZ)), 0, 1)
    mix = (dry + 0.30 * wet) * np.minimum(1, fade * 3) + 0.022 * tanpura(n / HZ + 1)[:n] * fade
    part = Path(str(dst) + ".part")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-i", "-", "-af", "alimiter=limit=0.9:level=0",
                    "-b:a", "56k", "-f", "mp3", str(part)], input=(np.clip(mix * 1.5, -1, 1) * 32767).astype(np.int16).tobytes(), check=True, timeout=60)
    # Loudness of the plain voice 15 times a second, as digits 0-9, moves the lips.
    step = HZ // FPS; rms = np.array([np.sqrt(np.mean(dry[i:i + step] ** 2)) for i in range(0, n, step)])
    v = np.clip(9.4 * np.clip(rms / np.percentile(rms[rms > 0.01], 90) - 0.08, 0, None) ** 0.85, 0, 9)
    dst.with_suffix(".lips").write_text("".join(str(int(a)) for a in v))
    part.replace(dst)


async def main():
    slokas = json.load(open(APP / "data/slokas.json"))
    folder = APP / "audio/krishna"; folder.mkdir(parents=True, exist_ok=True)
    out, gate = [], asyncio.Semaphore(4)

    async def record(answer, mp3):
        async with gate:
            with tempfile.TemporaryDirectory() as tmp:
                await speak(answer, "te-IN-MohanNeural", mp3, tmp, finish, rate="-17%", pitch="-16Hz")

    rows = []
    for line in (APP / "tools/doubts.txt").read_text().splitlines():
        if not line or line[0] == "#": continue
        id, mood, q, keys, refs, answer = line.split("|")
        refs = refs.split(","); assert all(r in slokas for r in refs), id
        mp3 = folder / f"{id}.mp3"
        rows.append((id, mood, q, keys, refs, answer, mp3))
    await asyncio.gather(*(record(r[5], r[6]) for r in rows if not r[6].exists()))
    for id, mood, q, keys, refs, answer, mp3 in rows:
        out.append({"id": id, "mood": mood, "q": q, "keys": keys.split(","), "refs": refs, "answer": answer,
                    "lips": mp3.with_suffix(".lips").read_text()})
    (APP / "data/doubts.json").write_text("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in out) + "\n]\n")

asyncio.run(main())
