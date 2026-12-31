"""All slokas in Telugu script: python tools/slokas.py verse.json"""
import json, sys
from build import APP, parse

verses = sorted(json.load(open(sys.argv[1])), key=lambda v: (v["chapter_number"], v["verse_number"]))
out = {}
for v in verses:
    speaker, lines = parse(v["text"])
    out[f'{v["chapter_number"]}.{v["verse_number"]}'] = ([speaker] if speaker else []) + lines
(APP / "data/slokas.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('],"', '],\n"'))
