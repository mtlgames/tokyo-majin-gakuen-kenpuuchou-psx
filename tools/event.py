"""Battle and character data strings (DATA/EVENT.ARC, MSCD bytecode; docs/re/text.md).

Entry 0 = character table (ids 6-10: surname, given name, their half-width-kana readings, nickname) and the
technique table (70 name, 71 reading); entries 1-85 = one battle each (3 goal, 4 place, 6-9 unit names and
readings, 70/71 techniques again). The same string recurs in many battles, so the text is keyed by
(field, Japanese): one message per distinct pair, applied to every occurrence.

    python -X utf8 tools/event.py extract      # -> script/ja/EVENT.json
"""
import json
import sys
from pathlib import Path

import arc
import glyphs
import mscd

ROOT = Path(__file__).resolve().parents[1]
PATH = 'DATA/EVENT.ARC'
FIELD = {3: 'goal', 4: 'place', 6: 'surname', 7: 'given', 8: 'surname-kana', 9: 'given-kana', 10: 'nickname',
         70: 'tech', 71: 'tech-kana'}


def load(tree=ROOT / 'work/disc1/tree'):
    return arc.parse((tree / PATH).read_bytes())


def parse(ents):
    """[{id, field, text, count}] in order of first use; empty strings left out."""
    seen = {}
    for e in ents:
        for op, rid, pay in mscd.parse(e):
            if op == 8 and pay:
                key = (FIELD[rid], pay.decode('cp932'))
                seen[key] = seen.get(key, 0) + 1
    return [{'id': f'EVENT-{k:04d}', 'field': f, 'text': t, 'count': n} for k, ((f, t), n) in enumerate(seen.items())]


def encode_en(m, en):
    return glyphs.encode(en)


def rebuild(ents, new):
    """new: {message id: bytes} -> the EVENT.ARC bytes."""
    new = {(m['field'], m['text']): new[m['id']] for m in parse(ents) if m['id'] in new}
    out = []
    for e in ents:
        recs = mscd.parse(e)
        nr = [(op, rid, new.get((FIELD.get(rid), pay.decode('cp932')), pay) if op == 8 and pay else pay)
              for op, rid, pay in recs]
        out.append(mscd.build(nr) if nr != recs else e)
    return arc.build(out, arc.SECTOR)


if __name__ == '__main__' and sys.argv[1:] == ['extract']:
    msgs = parse(load()[0])
    (ROOT / 'script/ja/EVENT.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print('wrote script/ja/EVENT.json', len(msgs), 'strings')
