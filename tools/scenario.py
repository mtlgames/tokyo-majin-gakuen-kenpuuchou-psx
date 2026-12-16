r"""Scenario scripts: the last entry of each scenario ARC (docs/re/text.md). Shift-JIS, CRLF lines; same dialect as the
NDS port, whose tools/scenario.py this follows (same Message fields, so NDS script JSON lines up).

Dialogue:  '[ speaker ]row1r' CRLF '<full-width-space indent>row2wc'
  a row ending in 'r' continues on the next line; the message ends with wc / wc_ / wNc.
Narration: a line starting with a non-ASCII char and no tag.  Caption: 'fi<text>foc'.
Inline codes: l<base>(<reading>) ruby; pm / pn / pa / prNN name variables.

    python -X utf8 tools/scenario.py extract      # -> script/ja/Sxx_n.json + CHOICE.json (never touches script/en)
    python -X utf8 tools/scenario.py roundtrip    # every script: re-encoding the Japanese gives the original bytes
"""
import codecs
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import arc

ROOT = Path(__file__).resolve().parents[1]
FW_SPACE = '　'
TAG = re.compile(r'\[ (.*?) \]')
END = re.compile(r'(wc_?|w\d+c|w|c|_)$')     # bare w / c / _ also occur (_ ends 6.5k lines before a choice)
RUBY = re.compile(r'l([^(]+)\(([^)]*)\)')
VAR = re.compile(r'pr\d+|pm|pn|pa')
RECAP = re.compile(r'(ls\d\d)(.*)le$')       # Old School "story so far" lines (OL/), 13 cells each


@dataclass
class Message:
    id: str
    kind: str           # dialog | narration | caption
    first: int          # line range [first, last]
    last: int
    speaker: str | None
    text: str           # display form: ruby as ¦base«reading» (marks not in cp932, so never literal), vars as {pm}
    end: str            # terminator code of the last row
    eol: str            # '\r' if the last line ended in '\r\r\n'
    indent: list = field(default_factory=list)   # leading full-width spaces of rows 2.. (layout, not text)
    code: str = ''      # recap: its 'lsNN' line code


def _display(s):
    return VAR.sub(lambda m: '{%s}' % m.group(0), RUBY.sub(r'¦\1«\2»', s))


def _raw(s):
    return re.sub(r'\{(pr\d+|pm|pn|pa)\}', r'\1', re.sub(r'¦([^«]*)«([^»]*)»', r'l\1(\2)', s))


def _name_code(e):
    """A name pair code (lead 0xEB-0xF9, namepairs.asm; glyphs.half_code puts them in English lines) is not cp932:
    read it as one placeholder char."""
    if isinstance(e, UnicodeDecodeError) and 0xEB <= e.object[e.start] <= 0xF9 and e.start + 1 < len(e.object):
        return '〓', e.start + 2
    raise e


codecs.register_error('namecode', _name_code)


def _lines(data):
    out = []
    for b in data.split(b'\r\n'):
        eol = '\r' if b.endswith(b'\r') else ''
        try:
            out.append((b[:len(b) - len(eol)].decode('cp932', 'namecode'), eol))
        except UnicodeDecodeError:
            out.append((None, eol))
    return out


def parse(data: bytes, sid: str) -> list:
    lines = _lines(data)
    msgs = []
    i = 0
    while i < len(lines):
        s, eol = lines[i]
        mid = f'{sid}-{len(msgs) + 1:04d}'
        recap = s and RECAP.match(s)
        if s and s.startswith('fi') and s.endswith('foc') and not s.isascii():
            msgs.append(Message(mid, 'caption', i, i, None, _display(s[2:-3]), '', eol))
        elif recap:
            msgs.append(Message(mid, 'recap', i, i, None, _display(recap.group(2)), 'le', eol, code=recap.group(1)))
        elif s and (s.startswith('[ ') or s[0] > '\x7f' or (RUBY.match(s) and not s[1].isascii())):
            tag = TAG.match(s)
            rows = [s[tag.end():] if tag else s]
            first, indent = i, []
            while rows[-1].endswith('r') and i + 1 < len(lines) and lines[i + 1][0] is not None:
                rows[-1] = rows[-1][:-1]
                i += 1
                row = lines[i][0].lstrip(FW_SPACE)
                indent.append(len(lines[i][0]) - len(row))
                rows.append(row)
            e = END.search(rows[-1])
            end = e.group(0) if e else ''
            rows[-1] = rows[-1][:len(rows[-1]) - len(end)]
            msgs.append(Message(mid, 'dialog' if tag else 'narration', first, i,
                                tag.group(1) if tag else None, '\n'.join(map(_display, rows)),
                                end, lines[i][1], indent))
        i += 1
    return msgs


def encode_ja(m: Message) -> list:
    """The original lines of a message, rebuilt from its fields (roundtrip check)."""
    if m.kind == 'caption':
        return [('fi' + _raw(m.text) + 'foc' + m.eol).encode('cp932')]
    if m.kind == 'recap':
        return [(m.code + _raw(m.text) + 'le' + m.eol).encode('cp932')]
    rows = [_raw(r) for r in m.text.split('\n')]
    out = []
    for k, row in enumerate(rows):
        head = (f'[ {m.speaker} ]' if m.kind == 'dialog' else '') if k == 0 else FW_SPACE * m.indent[k - 1]
        tail = 'r' if k < len(rows) - 1 else m.end + m.eol
        out.append((head + row + tail).encode('cp932'))
    return out


ROW_CELLS = 22          # widest Japanese row incl. the speaker tag (measured over all scripts); the box has 23
MAX_ROWS = 2
LONG_TAG = 99           # tag cells from which rows under the tag start at the box's left edge (kps1: 7; D53: never)
MAX_BOXES = 4          # shortcut: a style cap, not an engine limit (S01_1 grown 1.9x plays); raise if lines need it
# caption: 21 shadow quads hold 19 chars + 2 fade ends (build.py EXE_PATCH draws them across); recap: widest JP line
LIMIT = {'caption': 19, 'recap': 15}


def _fit(en, width):
    """Rows of at most width cells (an int, or a function of the row index), balanced, no one-word last row where
    the row above can give a word."""
    import glyphs
    wf = width if callable(width) else lambda k: width
    rows = glyphs.wrap(en, wf)
    # balance: the narrowest common cap that needs no more rows, so no row is left with one word. A cap, not every
    # row shrunk alike: a long tag's narrow first row kept ~3 cells ("[ Chinese Youth ] Where", QA 2026-12-13)
    top = max(wf(k) for k in range(len(rows)))
    for d in range(12, 0, -1):
        try:
            if top - d >= 1 and len(alt := glyphs.wrap(en, lambda k: min(wf(k), top - d))) == len(rows):
                rows = alt
                break
        except ValueError:
            pass
    # greedy fill still leaves one word last ("high / schoolers?"): move the row above's last word down if it fits;
    # never across a written line break ("That'll / do, Sakuma......", playtest 2026-12-11)
    last = ' '.join(glyphs.normalize(en).split('\n')[-1].split())
    if len(rows) > 1 and ' ' not in rows[-1] and ' ' in rows[-2] and ' '.join(rows[-2:]) in last:
        head, word = rows[-2].rsplit(' ', 1)
        if glyphs.cells(word + ' ' + rows[-1]) <= wf(len(rows) - 1):
            rows[-2:] = [head, word + ' ' + rows[-1]]
    return rows


# Source speaker-tag bugs (story pass): Amano's line tagged 如月 before Kisaragi enters the scene
SPEAKER_FIX = {'S08_2-0220': '天野', 'S02_1-0231': '京一'}  # source tag slips (voice + reply order)


def encode_en(m: Message, en: str, speakers: dict) -> list:
    """English for one message -> its script lines (pair-encoded, wrapped). Raises ValueError when it doesn't fit."""
    import glyphs
    if m.kind in LIMIT:
        if '\n' in en or glyphs.cells(en) > LIMIT[m.kind]:
            raise ValueError(f'{m.id}: {m.kind} holds one line of {LIMIT[m.kind]} cells')
        body = glyphs.encode(en)
        return [b'fi' + body + b'foc' + m.eol.encode()] if m.kind == 'caption' else \
            [m.code.encode() + body + b'le' + m.eol.encode()]
    tag, tag_cells = b'', 0
    if m.kind == 'dialog':
        spk = SPEAKER_FIX.get(m.id, m.speaker)
        name = speakers.get(spk)
        tag = b'[ ' + (glyphs.encode(name) if name else spk.encode('cp932')) + b' ]'
        tag_cells = 2 + (glyphs.cells(name) if name else len(spk))
    try:
        # Tag rows: 22 chars, each ASCII byte of '[ name ]' counted. Indented rows hold 20 chars incl. the indent (the
        # Japanese never passes 20; the engine dropped the 21st-22nd: QA tour 2026-11-29). Both = 20 - tag cells.
        # Narration (no tag) too: its Japanese rows stop at 20, and 22 lost "and st|ake" (kps1, Side Story 2).
        width = ROW_CELLS - tag_cells - 2
        if tag_cells >= LONG_TAG:   # kps1: a long tag left ~10 cells a row; its 2nd rows start at the left instead
            width = lambda k, w=width: w if k % MAX_ROWS == 0 else ROW_CELLS - 2
        rows = _fit(en, width)
        # D32: a line over one box ends box 1 at a sentence end when that costs no extra box (a 1-row sentence pads
        # box 1 with an empty row)
        if len(rows) > MAX_ROWS:
            for mt in re.finditer(r'[.!?]+["\']?\s+', en):
                try:
                    a, b = _fit(en[:mt.end()].rstrip(), width), _fit(en[mt.end():], width)
                except ValueError:
                    continue
                a += [''] * (MAX_ROWS - len(a))
                if len(a) == MAX_ROWS and -(-len(a + b) // MAX_ROWS) == -(-len(rows) // MAX_ROWS):
                    rows = a + b
                    break
    except ValueError as e:
        raise ValueError(f'{m.id}: {e}') from None
    if len(rows) > MAX_ROWS * MAX_BOXES:
        raise ValueError(f'{m.id}: needs {len(rows)} rows, {MAX_BOXES} boxes hold {MAX_ROWS * MAX_BOXES}')
    # English longer than one box goes on in more boxes (same tag), each but the last waiting for a press
    more = (m.end if re.fullmatch(r'w\d+c', m.end) else 'wc').encode()
    out = []
    for k, row in enumerate(rows):
        head = tag if k % MAX_ROWS == 0 else b'' if tag_cells >= LONG_TAG else (FW_SPACE * tag_cells).encode('cp932')
        tail = (m.end + m.eol).encode() if k == len(rows) - 1 else b'r' if k % MAX_ROWS < MAX_ROWS - 1 else more
        out.append(head + glyphs.encode(row) + tail)
    return out


def speakers():
    """glossary.md Speakers table: JP -> EN."""
    text = (ROOT / 'glossary.md').read_text('utf-8')
    sec = text.split('## Speakers', 1)[1].split('\n## ', 1)[0]
    return {a.strip(): b.strip() for a, b, *_ in (l.strip('|').split('|') for l in sec.splitlines()
                                                  if l.startswith('|') and not l.startswith('|---'))
            if a.strip() != 'JP'}


def rebuild(data: bytes, sid: str, encode, keys=None) -> bytes:
    """keys: a list to append (message id, cover_key of its first line in the result) to."""
    lines, firsts = data.split(b'\r\n'), []
    for m in reversed(parse(data, sid)):
        new = encode(m)
        if new is not None:
            lines[m.first:m.last + 1] = new
        firsts.append((m, m.last + 1 - m.first if new is None else len(new)))
    out = b'\r\n'.join(lines)
    if keys is not None:
        off, line, shift, name = 0, 0, 0, cover_key(out, 0)[:9]
        for m, n in reversed(firsts):     # forward order; shift = lines added by earlier messages
            for k in range(line, m.first + shift):
                off += len(lines[k]) + 2
            line = m.first + shift
            keys.append((m.id, f'{name}{off:05X}'))
            shift += n - (m.last + 1 - m.first)
    return out


# Choice menus live in the flow (second-last entry): '00 02 00 nn' then the text in a NUL-padded 36-byte slot
CHOICE = re.compile(rb'\x00\x02\x00[\s\S]((?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc])+)\x00')
CHOICE_MAX = 34         # text bytes; the longest original, + its NUL, stays clear of the next slot's head


def choices(flow, sid):
    """[(id 'S07_2-C01', offset, display text)] of the choice lines in one flow."""
    out = []
    for m in CHOICE.finditer(flow):
        try:
            text = m.group(1).decode('cp932')
        except UnicodeDecodeError:
            continue
        out.append((f'{sid}-C{len(out) + 1:02d}', m.start(1), text))
    return out


def patch_choices(flow, sid, encode):
    """encode(id, text) -> bytes or None (keep). Raises ValueError for a line over CHOICE_MAX bytes."""
    new = bytearray(flow)
    for cid, o, text in choices(flow, sid):
        b = encode(cid, text)
        if b is None:
            continue
        if len(b) > CHOICE_MAX:
            raise ValueError(f'{cid}: choice holds {CHOICE_MAX} letters, got {len(b)}')
        new[o:o + CHOICE_MAX + 1] = b.ljust(CHOICE_MAX + 1, b'\0')
    return bytes(new)


def scripts(trees=(ROOT / 'work/disc1/tree', ROOT / 'work/disc2/tree')):
    """(sid 'S01_1', disc path, arc entries, text index) for every scenario script; OL/ (Old School) included."""
    seen = set()
    for tree in trees:
        for p in sorted((tree / 'DATA').rglob('S*_*.ARC')):
            if p.name in seen or p.parent.name == 'DATA':          # DATA/S_SYS.ARC is not a scenario
                continue
            seen.add(p.name)
            ents, _ = arc.parse(p.read_bytes())
            yield p.stem, p.relative_to(tree).as_posix(), ents, len(ents) - 1


def text_of(entry):
    return entry.rstrip(b'\0')


def cover_key(text, off):
    """Coverage key of the line at OFF: script length, byte sum and offset, as tools/debug/textcover.lua logs it
    (the Lua side only sees the heap copy, so it names the script by its length and sum)."""
    assert len(text) < 0x100000 and off < 0x100000
    return f'{len(text):05X}{sum(text) & 0xFFFF:04X}{off:05X}'


def _cli():
    cmd = sys.argv[1]
    if cmd == 'extract':
        out = ROOT / 'script' / 'ja'
        out.mkdir(parents=True, exist_ok=True)
        n, ch = 0, []
        for sid, _, ents, ti in scripts():
            msgs = [asdict(m) for m in parse(text_of(ents[ti]), sid)]
            n += len(msgs)
            (out / f'{sid}.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
            ch += [{'id': cid, 'text': t} for cid, _, t in choices(ents[ti - 1], sid)]
        (out / 'CHOICE.json').write_text(json.dumps(ch, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
        print('wrote', out, n, 'messages', len(ch), 'choices')
    elif cmd == 'roundtrip':
        bad = 0
        for sid, _, ents, ti in scripts():
            t = text_of(ents[ti])
            if rebuild(t, sid, encode_ja) != t:
                bad += 1
                print('MISMATCH', sid)
            fl = ents[ti - 1]
            if patch_choices(fl, sid, lambda _, s: s.encode('cp932')) != fl:
                bad += 1
                print('CHOICE MISMATCH', sid)
            covered = {k for m in parse(t, sid) for k in range(m.first, m.last + 1)}
            for k, (s, _) in enumerate(_lines(t)):
                # text the parser missed; '/N comment' labels and 'command/comment' lines are dev notes, not shown
                if k not in covered and (s is None or not s.split('/')[0].isascii()):
                    bad += 1
                    print('UNCOVERED', sid, k, s)
        print('roundtrip', 'ok' if not bad else f'{bad} bad')
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    _cli()
