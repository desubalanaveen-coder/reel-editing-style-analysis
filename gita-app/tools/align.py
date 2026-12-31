"""When is each chanted word sung? python tools/align.py 1 MODEL_FOLDER [part parts]   (needs torch, torchaudio, transformers)
MODEL_FOLDER holds MahmoudAshraf/mms-300m-1130-forced-aligner."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np, torch
from torchaudio.functional import forced_align
from transformers import Wav2Vec2ForCTC

APP = Path(__file__).resolve().parent.parent
ch, folder = int(sys.argv[1]), sys.argv[2]; part, parts = map(int, sys.argv[3:5] or (0, 1))
torch.set_num_threads(2)
vocab = json.load(open(f"{folder}/vocab.json")); model = Wav2Vec2ForCTC.from_pretrained(folder).eval()
CONS = dict(zip("కఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరలళవశషసహ", "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l l v sh sh s h".split()))
VOW = dict(zip("అఆఇఈఉఊఋఎఏఐఒఓఔ", "a a i i u u ri e e ai o o au".split())); SIGN = dict(zip("ాిీుూృౄెేైొోౌ", "a i i u u ri ri e e ai o o au".split()))


def latin(w):
    o = ""
    for i, c in enumerate(w):
        n = w[i + 1:i + 2]
        if c in CONS: o += CONS[c] + ("" if n and (n in SIGN or n == "్") else "a")
        else: o += SIGN.get(c) or VOW.get(c) or {"ం": "m", "ః": "h"}.get(c, "")
    return o


for v in json.load(open(APP / f"data/ch{ch:02}.json"))[part::parts]:
    src = APP / f"audio/{ch:02}/{v['n']:02}s.mp3"
    a = np.frombuffer(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout, np.int16).astype(np.float32) / 32768
    with torch.inference_mode(): lp = model(torch.from_numpy((a - a.mean()) / a.std())[None]).logits.log_softmax(-1)
    step = len(a) / 16000 / lp.shape[1]
    star = torch.full((1, lp.shape[1], 1), -2.0)   # "anything": lets unwritten singing or a speaker line pass
    lp = torch.cat([lp, star], -1)

    def fit(words):
        ids, owner = [], []
        for k, w in enumerate(words):
            for c in latin(w): ids.append(vocab[c]); owner.append(k)
        ids = [31] + ids + [31]; owner = [-1] + owner + [-1]
        path, score = forced_align(lp, torch.tensor([ids]), blank=0)
        path, score = path[0].tolist(), score[0]
        at, k, prev = {}, -1, 0
        sc = [[] for _ in words]
        for f, p in enumerate(path):
            if p and p != prev: k += 1; at.setdefault(owner[k], f)
            if p and owner[k] >= 0: sc[owner[k]].append(score[f].item())
            prev = p
        return [round(at[i] * step, 2) for i in range(len(words))], [float(np.mean(x)) for x in sc]

    said = v["speaker"].split(); body = " ".join(v["lines"]).split()
    times, sc = fit(said + body)
    if said and np.mean(sc[:len(said)]) < -4:          # the reciter does not sing the speaker's name here
        rest, sc2 = fit(body); times = [None] * len(said) + rest; sc = [0] * len(said) + sc2
    src.with_suffix(".words").write_text(json.dumps(times))
    print(v["n"], f"{len(a)/16000:.1f}s mean {np.mean(sc):.2f} weakest {min(sc):.2f} speaker {np.mean(sc[:len(said)]) if said else 0:.1f} first {times[0]} last {times[-1]}", flush=True)
