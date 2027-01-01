"""Finds out which records of the example belong together, as the real atlas does it: the model for meaning (Ollama, embeddinggemma) lays
pairs beside each other, and Claude reads every pair. The answer is kept in near.json, so the example needs neither of them.

Run it again after the records in story.py and story_tr.py changed: python demo/near.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import story  # noqa: E402
import story_tr  # noqa: E402
from backend import atlas, meaning  # noqa: E402


found = {}
for language, told in (('en', story), ('tr', story_tr)):
    notes = [{'project': r[0], 'kind': r[1], 'title': r[2], 'body': r[3]} for r in told.RECORDS] + [{'project': r[0], 'kind': r[1], 'title': r[3], 'body': r[3] + '.'} for r in told.MORE]
    notes = {n['title']: {**n, 'id': n['title']} for n in notes}
    vectors, titles = [], list(notes)
    for at in range(0, len(titles), meaning.BATCH):
        vectors += meaning.ask([meaning.text_of(notes[t]) for t in titles[at:at + meaning.BATCH]], 120)
    near = sorted(atlas.Near().pairs({t: ('', vector) for t, vector in zip(titles, vectors, strict=True)}), reverse=True)[:180]
    words = {'en': 'English', 'tr': 'Turkish'}[language]
    kept = []
    for at in range(0, len(near), atlas.TOGETHER):
        pairs = [(a, b) for _, a, b in near[at:at + atlas.TOGETHER]]
        kept += [[a, b, kind, why] for (a, b), (kind, why) in atlas.read(pairs, notes, words).items()]
    found[language] = kept
    print(language, len(notes), 'records,', len(near), 'pairs read,', len(kept), 'belong together', flush=True)
(HERE / 'near.json').write_text(json.dumps(found, ensure_ascii=False, indent=0) + '\n', encoding='utf-8', newline='\n')
