"""Typed-name pair codes (tools/namepairs.asm): the glyph runs holding its code and table are drawn by no text, and the
code scheme (lead 0xEB + k/188, trail skips 0x7F) stays clear of the font tables for every letter pair."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import font
import glyphs

def level2(chars):
    codes = (int.from_bytes(c.encode('cp932', 'ignore'), 'big') for c in chars)
    return {font.jis_index(c)[1] for c in codes if 0x989F <= c <= 0xEAA4}


used, pool = level2(glyphs.RESERVED_TXT.read_text('utf-8')), level2(glyphs.POOL)
for r in font.NAME_RUNS:
    assert not used & set(r), f'name-pair run {r} overlaps glyphs the game text uses'
    assert not pool & set(r), f'name-pair run {r} is still in the pair pool'
assert font.NAME_RUNS[0].stop - font.NAME_RUNS[0].start >= (53 * 11 + 24 + 4 * 45) // font.SIZE   # table, glyph, code

codes = set()
for k in range(53, 53 * 53):        # L 1-52, R 0-52
    lead, t = 0xEB + k // 188, k % 188
    trail = 0x40 + t + (t >= 0x3F)
    assert lead <= 0xFC and trail != 0x7F and trail <= 0xFC
    codes.add(lead << 8 | trail)
    back = (lead - 0xEB) * 188 + trail - 0x40 - (trail >= 0x80)
    assert back == k
assert len(codes) == 53 * 52 and min(codes) > 0xEAA4      # above every level-2 kanji (the pair pool)

# a condensed strip (7-letter given name in the 6-byte record) leaves each cell's last column blank: dialogue drops it
s = glyphs.strip('Tatsuma', 3, dialogue=True)
pairs = {v: k for k, v in glyphs.PAIRS.items()}
for c in s:
    assert all(r[glyphs.CELL - 1] == '.' for r in pairs[c]), pairs[c]

# an 8-px strip (save-slot panel) only inks the columns the 12->8 px pack keeps: 3k and 3k+2, never 3k+1
s = glyphs.strip('Combo', 3, cell=8)
pairs = {v: k for k, v in glyphs.PAIRS.items()}
assert len(s) == 3 and all(r[x] == '.' for c in s for r in pairs[c] for x in range(1, 12, 3))
assert any('#' in r for r in pairs[s[2]])     # 'Combo' (22 px) reaches the third cell
