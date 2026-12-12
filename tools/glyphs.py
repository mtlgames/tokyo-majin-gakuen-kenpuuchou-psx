"""English text -> script bytes, widths and word wrap (port of the NDS repo's glyphs.py).

The renderer steps a fixed 12 px cell per SJIS character and reads 12x11 glyphs from the EXE (font.py), so English is
drawn as letter pairs: each pair gets a glyph (two 6 px letters from font/latin.txt) under a JIS level-2 kanji code
that no original game text uses (font/reserved.txt). ASCII letters in a script line are commands, so English never
goes in as ASCII; name variables ({pm}) stay commands.
"""
import re
from pathlib import Path

import font

ROOT = Path(__file__).resolve().parents[1]
LATIN_TXT = ROOT / 'font/latin.txt'
RESERVED_TXT = ROOT / 'font/reserved.txt'
CELL = 12
TOKEN = re.compile(r'\{(pr\d+|pm|pn|pa)\}')
_SPLIT = re.compile(r'(\{(?:pr\d+|pm|pn|pa)\})')
NAME_CELLS = {'pm': 3, 'pn': 3, 'pa': 6}     # name entry boxes: surname 3, given 3, nickname 6 (seen 2026-10-26)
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
        if ch not in reserved and not any(font.jis_index(code)[1] in r for r in font.NAME_RUNS):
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


def pair_rows(pair) -> list:
    if isinstance(pair, tuple):         # a cell of a condensed strip (strip())
        return list(pair)
    a, b = (LATIN[c] for c in pair)
    return [ra + rb for ra, rb in zip(a, b)]


def _condensed(c: str, ink: int) -> list:
    """Glyph c trimmed to its ink, inner columns OR-merged down to `ink` wide (capitals keep 4, m/w theirs, i/l
    and punctuation 1)."""
    g = LATIN[c]
    cols = [x for x in range(6) if any(r[x] == '#' for r in g)]
    if not cols:
        return ['.' * 2 for _ in g]             # space: 2 px
    x0, x1 = cols[0], cols[-1]
    rows = [r[x0:x1 + 1] for r in g]
    w = x1 - x0 + 1
    if c in "il!|.,:;'":
        return ['#' if '#' in r else '.' for r in rows]
    ink = 4 if c.isupper() else ink
    if w > ink and c not in 'mwMW':
        k = w - ink + 1                          # merge columns 1..k into one
        rows = [r[0] + ('#' if '#' in r[1:1 + k] else '.') + r[1 + k:] for r in rows]
    return rows


def small(pattern):
    """8x11 pattern -> the 12x11 glyph 0x80022344 / 0x80021D74 pack to it (px 2k = col 3k | 3k+1, px 2k+1 = col
    3k+2): labels the game draws in 8-px cells."""
    out = []
    for row in pattern:
        cols = ['.'] * 12
        for j, p in enumerate(row):
            cols[3 * (j // 2) + (2 if j % 2 else 0)] = p
        out.append(''.join(cols))
    return tuple(out)


def strip(text: str, max_cells: int, max_px: int = 0, dialogue: bool = False, cell: int = CELL) -> str:
    """text drawn as one condensed proportional strip (1 px gaps) over <= max_cells codes (and <= max_px if
    given), for name fields too short for letter pairs. Tries 4 px letters, then 3 px. Raises ValueError when even
    that is too wide. dialogue: names the dialogue also draws ({pm}): keep each cell's last column blank (_layout).
    cell=8: laid out for an 8-px cell draw (small())."""
    text = normalize(text)
    limit = max_px or max_cells * cell
    for ink, avoid in ((4, True), (3, True), (4, False), (3, False)) if dialogue else ((4, False), (3, False)):
        glyphs = [_condensed(c, ink) for c in text]
        xs = _layout([len(g[0]) for g in glyphs], limit, avoid)
        if xs:
            break
    else:
        width = sum(len(g[0]) for g in glyphs) + len(glyphs) - 1
        raise ValueError(f'{text!r}: {width} px, a {max_cells}-cell name field holds {max_cells * cell}')
    width = xs[-1] + len(glyphs[-1][0])
    rows = [''.join('.' * (x - (xs[k - 1] + len(glyphs[k - 1][0]) if k else 0)) + g[y] for k, (x, g) in
                    enumerate(zip(xs, glyphs))) for y in range(11)]
    n = -(-width // cell)
    rows = [r.ljust(n * cell, '.') for r in rows]
    chunks = (tuple(r[k * cell:(k + 1) * cell] for r in rows) for k in range(n))
    return ''.join(pair_code(small(c) if cell == 8 else c) for c in chunks)


def _layout(widths, limit, avoid=True):
    """Letter x positions in a strip, fewest px: 1 px gaps, or with avoid 1-3 px gaps chosen so no letter covers a
    cell's last column (the dialogue draw drops column 11 of each 12-px cell: "Tatsuma" read "Ta:svma",
    QA tour 2026-11-29). None if it can't fit in limit px."""
    best = {0: (0, [])}         # end x of the letters so far -> (px of gaps, their x)
    for k, w in enumerate(widths):
        nxt = {}
        for end, (cost, xs) in best.items():
            for g in ((0,) if k == 0 else (1, 2, 3) if avoid else (1,)):
                x = end + g
                if x + w > limit or avoid and any(c % CELL == CELL - 1 for c in range(x, x + w)):
                    continue
                if x + w not in nxt or cost + g < nxt[x + w][0]:
                    nxt[x + w] = (cost + g, xs + [x])
        best = nxt
    return min(best.values())[1] if best else None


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


NAME_LETTERS = ' ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'    # namepairs.asm letter table order


def half_code(c: str):
    """c alone in a half cell: name code k = L * 53 (empty right half; k = 0 a half space). namepairs.asm half_draw
    draws the glyphs after it 6 px left, so a padded literal leaves no gap before a name. None: not a letter/space."""
    if c not in NAME_LETTERS:
        return None
    k = NAME_LETTERS.index(c) * 53
    trail = 0x40 + k % 188
    return bytes([0xEB + k // 188, trail + (trail >= 0x7F)])


def encode_name(text: str) -> bytes:
    """A unit record name: an odd last letter in a half cell, as a typed name ends (dialogue {pn} draws no gap)."""
    half = len(text) % 2 and half_code(text[-1])
    return encode(text[:-1]) + half if half else encode(text)


def encode(text: str) -> bytes:
    out = bytearray()
    segs = list(_segments(text))
    for n, (tok, lit) in enumerate(segs):
        if tok:
            out += tok.encode('ascii')
            continue
        half = len(lit) % 2 and n + 1 < len(segs) and half_code(lit[-1])
        if half:
            lit = lit[:-1]
        lit += ' ' * (len(lit) % 2)
        for i in range(0, len(lit), 2):
            out += pair_code(lit[i:i + 2]).encode('cp932')
        out += half or b''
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
