r"""Item and equipment descriptions (DATA/ITEM.ARC; docs/re/text.md). Entries 0-21 are ARC-format sub-archives
(equipment kinds) of description + TIM pairs; the later entries are the same pairs flat. A description is plain
SJIS, rows split by CR (CRLF in some), NUL-padded to its 0x800-byte slot.

Messages: ITEM-eee (flat) or ITEM-eee-ss (sub-archive entry, slot), rows joined by '\n'.

    python -X utf8 tools/item.py extract      # -> script/ja/ITEM.json
    python -X utf8 tools/item.py roundtrip    # re-encoding the Japanese gives the original ITEM.ARC
"""
import json
import sys
from pathlib import Path

import arc

ROOT = Path(__file__).resolve().parents[1]
PATH = 'DATA/ITEM.ARC'
ROW_CELLS = 17          # widest Japanese row; shortcut: window width not yet measured in game


def load(tree=ROOT / 'work/disc1/tree'):
    return arc.parse((tree / PATH).read_bytes())


def _is_text(b):
    return b[:1] >= b'\x81' and b[:4] != b'\x10\0\0\0'


def slots(ents):
    """(message id, entry index, sub index or None, bytes) for every description."""
    for ei, e in enumerate(ents):
        if e[:4] == b'\0\x08\0\0':
            for si, s in enumerate(arc.parse(e)[0]):
                if _is_text(s):
                    yield f'ITEM-{ei:03d}-{si:02d}', ei, si, s
        elif _is_text(e):
            yield f'ITEM-{ei:03d}', ei, None, e


def parse(ents):
    """[{id, text, eol}]: eol is the row break the slot uses, CRLF or CR (never mixed in one description)."""
    out = []
    for mid, _, _, b in slots(ents):
        s = b.rstrip(b'\0').decode('cp932')
        eol = '\r\n' if '\r\n' in s else '\r'
        assert eol == '\r' or s.count('\r') == s.count('\r\n'), mid
        out.append({'id': mid, 'text': s.replace(eol, '\n'), 'eol': eol})
    return out


def encode_en(m, en):
    """English for one description -> slot bytes (pair-encoded, wrapped). Raises ValueError when it doesn't fit."""
    import glyphs
    try:
        rows = glyphs.wrap(en, ROW_CELLS)
    except ValueError as e:
        raise ValueError(f'{m["id"]}: {e}') from None
    if len(rows) > 3:
        raise ValueError(f'{m["id"]}: needs {len(rows)} rows, a description holds 3')
    return m['eol'].encode().join(glyphs.encode(r) for r in rows)


def rebuild(ents, new):
    """new: {message id: bytes (rows CR-joined, no NUL)} -> the ITEM.ARC bytes."""
    ents = list(ents)
    subs = {}
    for mid, ei, si, b in slots(ents):
        if mid not in new:
            continue
        data = new[mid] + b'\0'
        if si is None:
            ents[ei] = data
        else:
            subs.setdefault(ei, arc.parse(ents[ei])[0])[si] = data
    for ei, s in subs.items():
        ents[ei] = arc.build(s, arc.SECTOR)
    return arc.build(ents, arc.SECTOR)


def _cli():
    ents, hs = load()
    assert hs == arc.SECTOR
    msgs = parse(ents)
    if sys.argv[1] == 'extract':
        (ROOT / 'script/ja/ITEM.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8',
                                                  newline='\n')
        print('wrote script/ja/ITEM.json', len(msgs), 'descriptions')
    elif sys.argv[1] == 'roundtrip':
        new = {m['id']: m['text'].replace('\n', m['eol']).encode('cp932') for m in msgs}
        ok = rebuild(ents, new) == (ROOT / 'work/disc1/tree' / PATH).read_bytes()
        print('roundtrip', 'ok' if ok else 'FAIL')
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    _cli()
