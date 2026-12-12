r"""Chats (DATA/TALK.ARC, MSCD; docs/re/text.md). 25 entries x blocks = 378 chats, all the same shape:
records 0-2 = opening line (3 rows, '【name】' on row 1, rows 2-3 indented 4 full-width spaces), 3-5 = the three
choices, 9+14c .. 11+14c = the reply to choice c (3 rows), plus int records (affinity changes). No inline codes.

Messages: TALK-ee-bb-rr (entry, block, first record), kind 'talk' (speaker + rows joined by '\n') or 'choice'.

    python -X utf8 tools/talk.py extract      # -> script/ja/TALK.json
    python -X utf8 tools/talk.py roundtrip    # re-encoding the Japanese gives the original TALK.ARC
"""
import json
import re
import sys
from pathlib import Path

import arc
import mscd

ROOT = Path(__file__).resolve().parents[1]
PATH = 'DATA/TALK.ARC'
FW = '　'
TAG = re.compile(r'【(.*?)】')
OPEN, CHOICES, REPLIES = 0, (3, 4, 5), (9, 23, 37)
ROW_CELLS = 21          # the text buffer is 256 px: 22 cells clipped "put up wit|h" (kps1, ch17x 0026)
CHOICE_CELLS = 7        # widest Japanese choice


def load(tree=ROOT / 'work/disc1/tree'):
    return arc.parse((tree / PATH).read_bytes())


def parse(ents):
    out = []
    for ei, e in enumerate(ents):
        for bi, b in enumerate(mscd.blocks(e)[0]):
            text = {r: p.decode('cp932') for k, r, p in mscd.parse(b) if k == 8}
            for r in (OPEN,) + REPLIES:
                rows = [text[r + i] for i in range(3)]
                m = TAG.match(rows[0])
                body = [x.lstrip(FW) for x in rows[1:]]
                out.append({'id': f'TALK-{ei:02d}-{bi:02d}-{r:02d}', 'kind': 'talk',
                            'speaker': m.group(1) if m else None,
                            'text': '\n'.join([rows[0][m.end():] if m else rows[0]] + body),
                            'indent': [len(x) - len(y) for x, y in zip(rows[1:], body)]})
            for r in CHOICES:
                out.append({'id': f'TALK-{ei:02d}-{bi:02d}-{r:02d}', 'kind': 'choice', 'speaker': None,
                            'text': text[r]})
    return out


def rows_ja(m):
    """{record id: text} for one message, as stored."""
    r0 = int(m['id'][-2:])
    if m['kind'] == 'choice':
        return {r0: m['text']}
    rows = m['text'].split('\n')
    head = f'【{m["speaker"]}】' if m['speaker'] else ''
    return {r0: head + rows[0], **{r0 + i: FW * n + rows[i] for i, n in zip((1, 2), m['indent'])}}


def rows_en(m, en, speakers):
    """English for one message -> {record id: bytes}. Raises ValueError when it doesn't fit."""
    import glyphs
    r0 = int(m['id'][-2:])
    if m['kind'] == 'choice':
        if '\n' in en or glyphs.cells(en) > CHOICE_CELLS:
            raise ValueError(f'{m["id"]}: a choice holds {CHOICE_CELLS} cells')
        return {r0: glyphs.encode(en)}
    tag, tag_cells = b'', 0
    if m['speaker']:
        name = speakers.get(m['speaker'])
        tag = '【'.encode('cp932') + (glyphs.encode(name) if name else m['speaker'].encode('cp932')) + \
            '】'.encode('cp932')
        tag_cells = 2 + (glyphs.cells(name) if name else len(m['speaker']))
    # row 1 follows the tag; rows 2-3 start flush left (the Japanese indents them under its 4-cell tag: English tags
    # run to 10 cells, and indented, 259 replies needed a 4th row)
    rows = glyphs.wrap(en, lambda k: ROW_CELLS - tag_cells if k == 0 else ROW_CELLS)
    if len(rows) > 3:
        raise ValueError(f'{m["id"]}: needs {len(rows)} rows, a chat holds 3')
    rows += [''] * (3 - len(rows))
    return {r0: tag + glyphs.encode(rows[0]), **{r0 + i: glyphs.encode(rows[i]) for i in (1, 2)}}


def rebuild(ents, new):
    """new: {message id: {record id: bytes}} -> the TALK.ARC bytes."""
    out = []
    for ei, e in enumerate(ents):
        blks, listed = mscd.blocks(e)
        nb = []
        for bi, b in enumerate(blks):
            sub = {}
            for k, v in new.items():
                if k.startswith(f'TALK-{ei:02d}-{bi:02d}-'):
                    sub.update(v)
            recs = [(k, r, sub.get(r, p) if k == 8 else p) for k, r, p in mscd.parse(b)]
            nb.append(mscd.build(recs) if sub else b)
        out.append(mscd.join(nb, listed))
    return arc.build(out, arc.SECTOR)


def _cli():
    ents, hs = load()
    assert hs == arc.SECTOR
    cmd = sys.argv[1]
    if cmd == 'extract':
        msgs = parse(ents)
        (ROOT / 'script/ja/TALK.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8',
                                                  newline='\n')
        print('wrote script/ja/TALK.json', len(msgs), 'messages')
    elif cmd == 'roundtrip':
        orig = (ROOT / 'work/disc1/tree' / PATH).read_bytes()
        msgs = parse(ents)
        new = {m['id']: {r: s.encode('cp932') for r, s in rows_ja(m).items()} for m in msgs}
        ok = rebuild(ents, new) == orig
        # every text record is in a message
        seen = {(m['id'][:10], r) for m in msgs for r in rows_ja(m)}
        missing = [(ei, bi, r) for ei, e in enumerate(ents) for bi, b in enumerate(mscd.blocks(e)[0])
                   for k, r, _ in mscd.parse(b) if k == 8 and (f'TALK-{ei:02d}-{bi:02d}', r) not in seen]
        print('roundtrip', 'ok' if ok and not missing else f'FAIL (bytes {ok}, uncovered {missing[:5]})')
        sys.exit(0 if ok and not missing else 1)


if __name__ == '__main__':
    _cli()
