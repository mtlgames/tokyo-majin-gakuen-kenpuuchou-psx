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


# bytes a field holds without its NUL: 0x8004D130 strcpys names into the unit record at +1/+8 (7 bytes each),
# techniques at 0x8004D390 (23), the place at 0x8004C68C into the 40-byte buffer 0x8010BE60; the goal is kept as a
# pointer (no copy). Nickname: shortcut, the longest Japanese (its field size not traced).
LIMIT = {'surname': 6, 'given': 6, 'nickname': 12, 'tech': 22, 'place': 39}


def _name(en):
    """A name as letter pairs, or as a condensed strip when pairs need more than the 6-byte field."""
    b = glyphs.encode_name(en)
    return b if len(b) <= LIMIT['surname'] else glyphs.strip(en, LIMIT['surname'] // 2, dialogue=True).encode('cp932')


def encode_en(m, en):
    """bytes; a too-wide surname -> (surname, given) split at '|' or the last space/hyphen that fits, for units
    whose given record is empty (the panels draw surname + space + given)."""
    if m['field'] not in ('surname', 'given'):
        b = glyphs.encode_name(en) if m['field'] == 'nickname' else glyphs.encode(en)
        if m['field'] == 'nickname':
            # name entry (0x8008703C) loads the 6 slots up to the NUL and keeps stale ones after it, which the
            # confirm loop packs in ("Hi-chan 園"); full-width spaces fill every slot and count as empty
            b += '　'.encode('cp932') * ((LIMIT['nickname'] - len(b)) // 2)
        if len(b) > LIMIT.get(m['field'], len(b)):
            raise ValueError(f'{m["id"]}: {len(b)} bytes, the {m["field"]} field holds {LIMIT[m["field"]]}')
        return b
    if '|' in en:
        a, b = en.split('|')
        return _name(a), _name(b)
    try:
        return _name(en)
    except ValueError:
        if m['field'] == 'surname':
            for k in reversed([k for k, c in enumerate(en) if c in ' -']):
                try:
                    return _name(en[:k]), _name(en[k + 1:])
                except ValueError:
                    continue
        raise ValueError(f'{m["id"]}: {en!r} fits no {LIMIT[m["field"]]}-byte name field') from None


def rebuild(ents, new):
    """new: {message id: bytes, or (surname, given) for a split name} -> the EVENT.ARC bytes."""
    new = {(m['field'], m['text']): new[m['id']] for m in parse(ents) if m['id'] in new}
    out = []
    for e in ents:
        recs = mscd.parse(e)
        nr = [(op, rid, new.get((FIELD.get(rid), pay.decode('cp932')), pay) if op == 8 and pay else pay)
              for op, rid, pay in recs]
        for i, (op, rid, pay) in enumerate(nr):
            if isinstance(pay, tuple):
                nop, nrid, npay = nr[i + 1]
                if (nop, nrid, npay) != (8, 7, b''):
                    raise ValueError(f'split name {pay!r}: the unit has a given name')
                nr[i], nr[i + 1] = (op, rid, pay[0]), (8, 7, pay[1])
        out.append(mscd.build(nr) if nr != recs else e)
    return arc.build(out, arc.SECTOR)


if __name__ == '__main__' and sys.argv[1:] == ['extract']:
    msgs = parse(load()[0])
    (ROOT / 'script/ja/EVENT.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print('wrote script/ja/EVENT.json', len(msgs), 'strings')
