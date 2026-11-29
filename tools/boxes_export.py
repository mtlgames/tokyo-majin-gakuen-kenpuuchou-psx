"""Box gate: export every string with the box it is drawn in, then run $SKILL/scripts/boxes.py on docs/boxes.tsv.

    python -X utf8 tools/boxes_export.py          # writes work/boxes/text.tsv, runs boxes.py, exit = its exit

English is exported as the encoders wrap it (scenario._fit, glyphs.wrap at each encoder's width), one line per row, in
boxes.py units: a 12-px cell = 2 (one kanji, or one letter pair: so a letter counts 1), the speaker tag or indent
included. Name variables count at their longest English (glyphs.NAME_CELLS / PR_CELLS). Ruby readings are dropped
(drawn above the row).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glyphs           # noqa: E402
import scenario as sc   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'work/boxes/text.tsv'


def en_units(row):
    """An English row in boxes.py units (2 per cell): tokens at their longest name."""
    return ''.join('#' * 2 * glyphs.NAME_CELLS.get(tok, glyphs.PR_CELLS) if tok else lit
                   for tok, lit in glyphs._segments(row))


def jp_units(row):
    row = re.sub(r'¦([^«]*)«[^»]*»', r'\1', row)
    # Japanese names: entry boxes as NAME_CELLS, cast names (pr) at most 4 kanji (緋勇龍麻)
    return re.sub(r'\{(pr\d+|pm|pn|pa)\}', lambda m: '名' * glyphs.NAME_CELLS.get(m.group(1), 4), row)


def tsv(s):
    return s.replace('\t', ' ').replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\\n')


def rows():
    """(id, group, jp, en) per drawn box line group."""
    sp = sc.speakers()
    en_of = lambda name: json.loads((ROOT / f'script/en/{name}.json').read_text('utf-8'))   # noqa: E731
    for sid, _, ents, ti in sc.scripts():
        en = en_of(sid)
        for m in sc.parse(sc.text_of(ents[ti]), sid):
            if not en.get(m.id):
                continue
            if m.kind in sc.LIMIT:
                yield m.id, m.kind, jp_units(m.text), en_units(en[m.id])
                continue
            name = sp.get(sc.SPEAKER_FIX.get(m.id, m.speaker)) if m.kind == 'dialog' else None
            tag = 2 + (glyphs.cells(name) if name else len(m.speaker)) if m.kind == 'dialog' else 0
            jr = m.text.split('\n')
            jtag = len(m.speaker) + 2 if m.speaker else 0
            # the encoder's rows (same width rule as scenario.encode_en; sentence-end box breaks only move rows)
            er = sc._fit(en[m.id], sc.ROW_CELLS - tag - (2 if tag else 0))
            if m.kind == 'narration':
                yield m.id, 'narration', '\n'.join(map(jp_units, jr)), '\n'.join(map(en_units, er))
                continue
            yield m.id, 'dialog-tag', '　' * jtag + jp_units(jr[0]), '#' * 2 * tag + en_units(er[0])
            ind_jp = ['　' * n + jp_units(r) for n, r in zip(m.indent, jr[1:])]
            ind_en = ['#' * 2 * tag + en_units(r) for r in er[1:]]
            if ind_jp or ind_en:
                yield m.id + '#2', 'dialog-indent', '\n'.join(ind_jp), '\n'.join(ind_en)
    ch = en_of('CHOICE')
    for sid, _, ents, ti in sc.scripts():
        for cid, _, jp in sc.choices(ents[ti - 1], sid):
            if ch.get(cid):
                yield cid, 'choice', jp, en_units(ch[cid])
    import combo
    import event
    import item
    import talk
    t = en_of('TALK')
    for m in talk.parse(talk.load()[0]):
        e = t.get(m['id'])
        if not e:
            continue
        if m['kind'] == 'choice':
            yield m['id'], 'talk-choice', m['text'], en_units(e)
            continue
        name = sp.get(m['speaker']) if m['speaker'] else None
        tag = 2 + (glyphs.cells(name) if name else len(m['speaker'])) if m['speaker'] else 0
        jr = m['text'].split('\n')
        jp = ['【' + m['speaker'] + '】' + jr[0] if m['speaker'] else jr[0]] + \
            ['　' * n + r for n, r in zip(m['indent'], jr[1:])]
        yield m['id'], 'talk', '\n'.join(jp), '\n'.join('#' * 2 * tag + en_units(r)
                                                       for r in glyphs.wrap(e, talk.ROW_CELLS - tag))
    for mod, name, group, width in ((item, 'ITEM', 'item', item.ROW_CELLS), (combo, 'COMBO', 'combo', combo.ROW_CELLS)):
        t = en_of(name)
        for m in mod.parse(mod.load()[0]):
            if t.get(m['id']):
                yield m['id'], group, m['text'], '\n'.join(map(en_units, glyphs.wrap(t[m['id']], width)))
    t = en_of('EVENT')
    for m in event.parse(event.load()[0]):
        if t.get(m['id']) and not m['field'].endswith('kana'):
            yield m['id'], 'event-' + m['field'], m['text'], en_units(t[m['id']].replace('|', ' '))
    t = en_of('EXE')
    import exe
    for m in exe.parse(exe.load()):
        if t.get(m['id']):
            yield m['id'], 'exe', m['text'], t[m['id']]


if __name__ == '__main__':
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(''.join('\t'.join(map(tsv, r)) + '\n' for r in rows()), 'utf-8')
    sk = subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip()
    sys.exit(subprocess.run([sys.executable, '-X', 'utf8', f'{sk}/scripts/boxes.py', OUT, ROOT / 'docs/boxes.tsv',
                             '--root', ROOT]).returncode)
