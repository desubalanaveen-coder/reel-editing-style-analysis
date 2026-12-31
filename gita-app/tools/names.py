"""Krishna's greeting for each name in names.txt: python tools/names.py"""
import asyncio, json, tempfile
from pathlib import Path
import edge_tts
import numpy as np
from build import APP, HZ, bare, pcm
from doubts import finish, KRISHNA

PER = 6
PACK, LIST = APP / "audio/names.mp3", APP / "data/names.json"  # every greeting in one file; the list says where each one is
new = {}


def calling(n):
    """The way a name is called out: వర్షిత -> వర్షితా, రవి -> రవీ."""
    last = n[-1]
    if "\u0c15" <= last <= "\u0c39": return n + "ా"
    return n[:-1] + "ీ" if last == "ి" else n


async def batch(group, gate):
    text = " ".join(f"హే {calling(n)}!" for _, n in group)
    async with gate:
        for attempt in range(10):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    marks = []
                    async def record():
                        with open(f"{tmp}/t.mp3", "wb") as f:
                            async for c in edge_tts.Communicate(text, KRISHNA, rate="-9%", boundary="WordBoundary").stream():
                                if c["type"] == "audio": f.write(c["data"])
                                else: marks.append((c["offset"] / 1e7, c["duration"] / 1e7, bare(c["text"])))
                    await asyncio.wait_for(record(), 40)
                    heys = [i for i, m in enumerate(marks) if m[2] == "హే"]
                    assert len(heys) == len(group), f"{len(heys)} greetings for {len(group)} names"
                    x = pcm(f"{tmp}/t.mp3")
                    for k, i in enumerate(heys):
                        end = marks[heys[k + 1]][0] - 0.03 if k + 1 < len(heys) else len(x) / HZ
                        piece = x[max(0, int((marks[i][0] - 0.05) * HZ)):int(end * HZ)]
                        assert len(piece) > 0.4 * HZ
                        out = Path(tmp) / f"{k}.mp3"; finish(piece, out, lead=0.12, tail=0.35)
                        new[group[k][1]] = (out.read_bytes(), out.with_suffix(".lips").read_text())
                return
            except Exception as e:
                print(group[0][1], f"attempt {attempt + 1}: {str(e)[:90]!r}", flush=True); await asyncio.sleep(2 * (attempt + 1))
        raise SystemExit("names failed: " + text)


async def main():
    names = []
    for line in (APP / "tools/names.txt").read_text().splitlines():
        if line and line[0] != "#": names += [w for w in line.split() if w not in names]
    # File names stay the same when names are added: the letters themselves, in hex.
    ids = {n: "".join(f"{ord(c) & 0x7f:02x}" for c in n) for n in names}
    if LIST.exists() and PACK.exists():  # keep what is recorded already
        pack = PACK.read_bytes()
        for o in json.loads(LIST.read_text()): new[o["n"]] = (pack[o["at"]:o["at"] + o["size"]], o["lips"])
    todo = [(ids[n], n) for n in names if n not in new]
    gate = asyncio.Semaphore(3)
    await asyncio.gather(*(batch(todo[i:i + PER], gate) for i in range(0, len(todo), PER)))
    out, pack = [], b""
    for n in names:
        mp3, lips = new[n]
        out.append({"n": n, "c": calling(n), "id": ids[n], "at": len(pack), "size": len(mp3), "lips": lips}); pack += mp3
    PACK.write_bytes(pack)
    LIST.write_text("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]\n")
    print(len(out), "names")

if __name__ == "__main__":
    asyncio.run(main())
