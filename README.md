# reel-editing-style-analysis

An original animated reel, "Don't Make a Sound", built from an analysis of how two aura-style reels are cut.

- `SCRIPT.md`: shot-by-shot script, post text and next episode ideas
- `rough_cut_v1.mp4`: first full cut, 720x1280, for review
- `soundtrack_voices_38s.wav`: soundtrack with spoken dialogue (`source/voices.py`, [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) voices, Apache-2.0)
- `reel_final_1080x1920.mp4`: **the finished 38 s reel**, 1080×1920 with voices, ready to post
- Episode 2, "It Eats the Light" (16 s): `aura_reel_v1_720x1280.mp4`, made with `source/aura.py` (scene), `source/aura_sound.py` (sound and voices), `source/post_aura.py` (finishing), `aura_soundtrack_16s.wav`
- `rough_cut_v2.mp4`: full 38 s rough cut with the new hero (`source/reel.py`, then `source/post_reel.py`)
- `powerup_test_v1.mp4`, `nox_v2_hero.jpg`: new adult hero and anime power-up look (`source/hero.py`, `powerup.py`, `post_powerup.py`)
- `style_board.png`: key shots, colours and caption styles
- `nox_hero.png`: hero image / cover
- `soundtrack_38s`, `signature_sting`: original audio (WAV and M4A)
- `source/`: the Blender scene and the Python that builds everything

## Rebuild

Needs Python 3.13 and ffmpeg.

```bash
pip install bpy numpy scipy pillow
```

```bash
python source/soundtrack.py .
```

```bash
python source/animate.py frames 40 8 0 38
```

```bash
python source/post.py frames soundtrack_38s.wav reel.mp4 720
```

`animate.py` takes: output folder, resolution (% of 1080x1920), samples, start second, end second. It skips frames that already exist, so an interrupted render can be resumed.

Caption fonts are in `source/fonts` with their licences.
