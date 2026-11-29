r"""Combo (方陣技) incantations: DATA/SYSTEM.ARC entries 80-116 (docs/re/text.md). Plain SJIS, one CRLF line per
spoken box, 'r' = row break inside a box, 'e' ends the last line.

Messages: COMBO-eee-ll (entry, line), rows joined by '\n'.

    python -X utf8 tools/combo.py extract      # -> script/ja/COMBO.json
    python -X utf8 tools/combo.py roundtrip    # re-encoding the Japanese gives the original SYSTEM.ARC
"""
import json
import sys
from pathlib import Path

import arc

ROOT = Path(__file__).resolve().parents[1]
PATH = 'DATA/SYSTEM.ARC'
ENTRIES = range(80, 117)
ROW_CELLS = 21         # widest Japanese row; centred, a 21-cell row x3 seen in game (docs/boxes/combo.png)


def load(tree=ROOT / 'work/disc1/tree'):
    return arc.parse((tree / PATH).read_bytes())


def lines(entry):
    body = entry.rstrip(b'\0')
    assert body.endswith(b'e\r\n'), body[-8:]
    return body[:-3].split(b'\r\n')


def parse(ents):
    return [{'id': f'COMBO-{ei:03d}-{li:02d}', 'text': ln.decode('cp932').replace('r', '\n')}
            for ei in ENTRIES if ents[ei].strip(b'\0') for li, ln in enumerate(lines(ents[ei]))]


def encode_en(m, en):
    import glyphs
    try:
        rows = glyphs.wrap(en, ROW_CELLS)
    except ValueError as e:
        raise ValueError(f'{m["id"]}: {e}') from None
    return b'r'.join(glyphs.encode(r) for r in rows)


def rebuild(ents, new):
    """new: {message id: line bytes} -> the SYSTEM.ARC bytes."""
    ents = list(ents)
    for ei in ENTRIES:
        if not ents[ei].strip(b'\0'):
            continue
        ls = lines(ents[ei])
        out = [new.get(f'COMBO-{ei:03d}-{li:02d}', ln) for li, ln in enumerate(ls)]
        if out != ls:
            ents[ei] = b'\r\n'.join(out) + b'e\r\n'
    return arc.build(ents, arc.SECTOR)


def _cli():
    ents, hs = load()
    assert hs == arc.SECTOR
    msgs = parse(ents)
    if sys.argv[1] == 'extract':
        (ROOT / 'script/ja/COMBO.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8',
                                                   newline='\n')
        print('wrote script/ja/COMBO.json', len(msgs), 'lines')
    elif sys.argv[1] == 'roundtrip':
        new = {m['id']: m['text'].replace('\n', 'r').encode('cp932') for m in msgs}
        ok = all(ents[ei].rstrip(b'\0') == b'\r\n'.join(v for k, v in new.items() if k[6:9] == f'{ei:03d}') +
                 b'e\r\n' for ei in ENTRIES if ents[ei].strip(b'\0'))
        print('roundtrip', 'ok' if ok else 'FAIL')
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    _cli()
