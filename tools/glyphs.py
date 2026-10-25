"""English text -> script bytes, widths and word wrap (port of the NDS repo's glyphs.py).

The renderer steps a fixed 12 px cell per SJIS character and reads 12x11 glyphs from the EXE (font.py), so English is
drawn as letter pairs: each pair gets a glyph (two 6 px letters from font/latin.txt) under a JIS level-2 kanji code
that no original game text uses (font/reserved.txt). ASCII letters in a script line are commands, so English never
goes in as ASCII; name variables ({pm}) stay commands.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATIN_TXT = ROOT / 'font/latin.txt'
RESERVED_TXT = ROOT / 'font/reserved.txt'
CELL = 12
TOKEN = re.compile(r'\{(pr\d+|pm|pn|pa)\}')
_SPLIT = re.compile(r'(\{(?:pr\d+|pm|pn|pa)\})')
NAME_CELLS = {'pm': 4, 'pn': 4, 'pa': 4}     # shortcut: player names assumed <= 4 full-width chars; check name entry
PR_CELLS = 7                                 # shortcut: longest cast name 7 chars (as NDS)
NORMALIZE = str.maketrans({'‘': "'", '’': "'", '“': '"', '”': '"', '—': '--', '–': '-', '…': '...', ' ': ' '})


def load_latin(path=LATIN_TXT) -> dict:
    """'=<hex> <advance>' then 12 rows (NDS format); row 0 is blank in every glyph and is dropped -> 11 rows."""
    out, lines, i = {}, path.read_text().splitlines(), 0
    while i < len(lines):
        if lines[i].startswith('='):
            code = lines[i][1:].split()[0]
            rows = lines[i + 1:i + 13]
            assert len(rows) == 12 and '#' not in rows[0] and all(len(r) <= 6 for r in rows), code
            out[chr(int(code, 16))] = [r.ljust(6, '.') for r in rows[1:]]
            i += 13
        else:
            i += 1
    return out


def _pool():
    reserved = set(RESERVED_TXT.read_text('utf-8')) if RESERVED_TXT.exists() else set()
    pool = []
    for code in range(0x989F, 0xEAA5):
        lead, trail = code >> 8, code & 0xFF
        if 0xA0 <= lead <= 0xDF or not 0x40 <= trail <= 0xFC or trail == 0x7F:
            continue
        try:
            ch = bytes([lead, trail]).decode('cp932')
        except UnicodeDecodeError:
            continue
        if ch not in reserved:
            pool.append(ch)
    return pool


LATIN = load_latin() if LATIN_TXT.exists() else {}
POOL = _pool()
PAIRS = {}                  # 'ab' -> borrowed kanji, in order of first use (build-time)


def pair_code(pair: str) -> str:
    if pair not in PAIRS:
        if len(PAIRS) >= len(POOL):
            raise ValueError(f'out of pair codes ({len(POOL)})')
        PAIRS[pair] = POOL[len(PAIRS)]
    return PAIRS[pair]


def pair_rows(pair: str) -> list:
    a, b = (LATIN[c] for c in pair)
    return [ra + rb for ra, rb in zip(a, b)]


def normalize(text: str) -> str:
    return text.translate(NORMALIZE)


def _segments(text):
    for part in _SPLIT.split(normalize(text)):
        m = TOKEN.fullmatch(part)
        if m:
            yield m.group(1), None
        elif part:
            bad = [c for c in part if c not in LATIN]
            if bad:
                raise ValueError(f'unsupported character {bad[0]!r}')
            yield None, part


def encode(text: str) -> bytes:
    out = bytearray()
    for tok, lit in _segments(text):
        if tok:
            out += tok.encode('ascii')
            continue
        lit += ' ' * (len(lit) % 2)
        for i in range(0, len(lit), 2):
            out += pair_code(lit[i:i + 2]).encode('cp932')
    return bytes(out)


def cells(text: str) -> int:
    return sum(NAME_CELLS.get(tok, PR_CELLS) if tok else (len(lit) + 1) // 2 for tok, lit in _segments(text))


def wrap(text: str, max_cells) -> list:
    """max_cells: an int, or a function of the row index (rows that carry a tag are narrower)."""
    width = max_cells if callable(max_cells) else lambda k: max_cells
    rows = []
    for para in normalize(text).split('\n'):
        row = ''
        for word in para.split():
            cand = f'{row} {word}' if row else word
            if cells(cand) <= width(len(rows)):
                row = cand
                continue
            if not row:
                raise ValueError(f'word too wide for row: {word!r}')
            rows.append(row)
            row = word
            if cells(word) > width(len(rows)):
                raise ValueError(f'word too wide for row: {word!r}')
        rows.append(row)
    return rows
