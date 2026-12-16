"""Dialogue font in the EXE (docs/re/text.md): 12x11 px, 1 bpp, 22 bytes per glyph (11 big-endian u16 rows, pixel
x = bit 15-x). Kanji tables are JIS-ordered: level 1 (SJIS 0x889F-) at 0x800D392C, level 2 (0x989F-) at 0x800E37FC.

    python -X utf8 tools/font.py show TEXT OUT.png      # render kanji from the original EXE (checks the index)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE_BASE = 0x8000F800           # RAM address of file offset 0
LEVEL1, LEVEL2 = 0x800D392C, 0x800E37FC
W, H, SIZE = 12, 11, 22
# level-2 glyphs no text uses, kept out of the pair pool for tools/namepairs.asm: data (902 B), code (550 B),
# portrait captions (902 B: code, buffer, table), wide unit cards (682 B: code, table), status header names
# (748 B: code, buffer, table; D27), battle unit list scrolling name (858 B: code, variables; D41; even start: 4-aligned),
# full-width digit kerning + hero caption order (374 B: code; even start; each glyph more here is one less for strings)
NAME_RUNS = (range(3228, 3269), range(3276, 3301), range(3040, 3081), range(2854, 2885), range(2618, 2652),
             range(2814, 2853), range(3302, 3319))
NAME_REGION, NAME_CODE, LONG_REGION, CARD_REGION, STAT_REGION, UL_REGION, DIGIT_REGION = (LEVEL2 + r.start * SIZE
                                                                                          for r in NAME_RUNS)
# The pair pool is full, so half cells (namepairs.asm half_draw: state, buffers, code) use the Cyrillic capitals
# and small letters А..я (non-kanji glyphs 426-491 of the 0x8140-0x84BE table at 0x800D0C24, 1452 B): no game text
# uses them (script/ja has none). Glyph index = the game's table at 0x800F5B50 (0x839F -> 378, katakana 0x8340 -> 292);
# until 2026-12-16 these sat 64 glyphs low, over katakana シ..ヶ (garbled name-entry katakana page).
NONKANJI = 0x800D0C24
HALF_REGION, HALF_SIZE = NONKANJI + 426 * SIZE, 66 * SIZE
# Greek capitals Α-Κ (SJIS 0x839F-0x83A8, glyphs 378-387): digits shaped for 8-px cells (item card value, kps1)
SMALL_DIGITS = NONKANJI + 378 * SIZE
# the other Greek letters (glyphs 388-425, 836 B) hold relocated EXE strings, after the spare pair-pool slots
GREEK_SPARE = (NONKANJI + 388 * SIZE - EXE_BASE, 38 * SIZE)
ORIG = b''      # the clean original EXE (build.py sets it): put() logs against it, never the work buffer
WRITES = []     # build/writes-exe.txt lines (romdiff.py --writes)


def put(exe: bytearray, off: int, data: bytes, by: str, expect: bytes = None):
    """Every direct EXE write: logs offset, the original's bytes, the new bytes and the writer. expect: the bytes the
    writer means to replace, checked against the clean original (a moved or already-patched site fails here)."""
    old = ORIG[off:off + len(data)]
    assert len(old) == len(data), f'{by}: write at {off:X} past the end'
    assert expect is None or old == expect, f'{by}: {off:X} holds {old.hex()}, expected {bytes(expect).hex()}'
    WRITES.append(f'{off:X} {old.hex()} {bytes(data).hex()} {by}')
    exe[off:off + len(data)] = data


def jis_index(code: int) -> tuple:
    """SJIS kanji code -> (table address, glyph index)."""
    lead, trail = code >> 8, code & 0xFF
    row = (lead - 0x81 if lead < 0xA0 else lead - 0xC1) * 2 + (trail >= 0x9F)   # 0-based ku - 1
    ten = trail - (0x9F if trail >= 0x9F else 0x40 if trail < 0x7F else 0x41)
    ku = row + 1
    if 16 <= ku <= 47:
        return LEVEL1, (ku - 16) * 94 + ten
    if 48 <= ku <= 84:
        return LEVEL2, (ku - 48) * 94 + ten
    raise ValueError(f'{code:04x} is not a kanji')


def offset(code: int) -> int:
    table, i = jis_index(code)
    return table - EXE_BASE + i * SIZE


def read(exe: bytes, code: int) -> list:
    o = offset(code)
    return [int.from_bytes(exe[o + 2 * y:o + 2 * y + 2], 'big') for y in range(H)]


def pack(rows) -> bytes:
    """rows: H strings of W chars ('#' = ink) -> 22 glyph bytes."""
    out = bytearray()
    for r in rows:
        v = sum(1 << (15 - x) for x, c in enumerate(r) if c == '#')
        out += v.to_bytes(2, 'big')
    return bytes(out)


if __name__ == '__main__':
    if sys.argv[1] == 'show':
        from PIL import Image
        exe = (ROOT / 'work/disc1/tree/SLPS_014.32').read_bytes()
        text = sys.argv[2]
        im = Image.new('L', (W * len(text), H), 0)
        for k, ch in enumerate(text):
            for y, v in enumerate(read(exe, int.from_bytes(ch.encode('cp932'), 'big'))):
                for x in range(W):
                    if v >> (15 - x) & 1:
                        im.putpixel((k * W + x, y), 255)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[3])
