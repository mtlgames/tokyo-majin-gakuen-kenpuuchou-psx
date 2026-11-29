"""Status screen panel labels in a tiny pixel font (D33): 射界 / 耐性 / 弱点 / 強弱 (callback 0x8002E020).

射界 and 耐性 are '射\\r界' strings drawn in 12-px cells as one 12x23 column (row 11 is the gap between the cells):
RANGE / RESIST in 3x5 letters turned sideways, read bottom to top. 強弱点 is drawn in 8-px cells (0x80021D74 packs
each 12-px glyph row to 8 px) at VRAM x 0x2B3 and blitted three times: bar left = cell 0 (u 0xCC), bar right = cell 1
(u 0xD4, register s7), 弱点 = cells 1-2 (u s7, 16 px). The bar's right end and the label share s7, so the English
string has 4 cells (S, W, WE, AK), moves to a spare slot, and the label's u comes from a 3-instruction cave.
"""
ADDR_RANGE, ADDR_RESIST, ADDR_MARKS = 0x80103C30, 0x80103C40, 0x80103C38
MARKS_LUI = 0x8002E288      # lui a0, 0x8010 / addiu a0, a0, 0x3c38: the 強弱点 string
LABEL_U = 0x8002E2CC        # sh s7, 0x20(sp): the 弱点 blit's u

LETTERS = {  # 3x5, '#' = ink
    'A': '.#.|#.#|###|#.#|#.#', 'E': '###|#..|###|#..|###', 'G': '.##|#..|#.#|#.#|.##',
    'I': '###|.#.|.#.|.#.|###', 'K': '#.#|#.#|##.|#.#|#.#', 'N': '#.#|###|###|#.#|#.#',
    'R': '##.|#.#|##.|#.#|#.#', 'S': '.##|#..|.#.|..#|##.', 'T': '###|.#.|.#.|.#.|.#.',
}
BIG = {      # 5x7 for the bar ends
    'S': '.###.|#...#|#....|.###.|....#|#...#|.###.',
    'W': '#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#',
}


def column(word):
    """12x23 column: letters sideways (top to the left), first letter at the bottom; 3-row bands that skip row 11."""
    g = [['.'] * 12 for _ in range(23)]
    for ch, y0 in zip(word, (20, 16, 12, 8, 4, 0)):
        for r, row in enumerate(LETTERS[ch].split('|')):
            for c, p in enumerate(row):
                if p == '#':
                    g[y0 + 2 - c][4 + r] = '#'
    assert all(p == '.' for p in g[11]), word
    rows = [''.join(r) for r in g]
    return tuple(rows[:11]), tuple(rows[12:])


def small(pattern):
    """8x11 pattern -> the 12x11 glyph 0x80022344 packs to it (px 2k = col 3k | 3k+1, px 2k+1 = col 3k+2)."""
    out = []
    for row in pattern:
        cols = ['.'] * 12
        for j, p in enumerate(row):
            cols[3 * (j // 2) + (2 if j % 2 else 0)] = p
        out.append(''.join(cols))
    return tuple(out)


def big(ch):
    """8x11 cell, one 5x7 letter."""
    g = [['.'] * 8 for _ in range(11)]
    for r, row in enumerate(BIG[ch].split('|')):
        for c, p in enumerate(row):
            g[2 + r][1 + c] = p
    return small([''.join(r) for r in g])


# 弱点 label, 16 px: a 3-px W reads as H, so W is 5 px and E 2 px (W5 E2 A3 K3 + 3 gaps = 16)
WEAK = ('#...#.##.' '.#..#.#', '#...#.#..#.#.#.#', '#.#.#.##.###.##.', '#.#.#.#..#.#.#.#', '.#.#..##.#.#.#.#')


def label(rows):
    """16x5 label (rows 3-7) -> two 8x11 cells."""
    g = [['.'] * 16 for _ in range(11)]
    for r, row in enumerate(rows):
        assert len(row) == 16, row
        g[3 + r] = list(row)
    return tuple(small([''.join(r[8 * k:8 * k + 8]) for r in g]) for k in (0, 1))


GLYPHS = [*column('RANGE'), *column('RESIST'), big('S'), big('W'), *label(WEAK)]


def patch(exe: bytearray, codes, slots):
    """codes: glyphs.pair_code(g) for g in GLYPHS (taken before the spare glyphs go to strings); slots: 2 spare glyph
    slots (file offsets, 22 bytes each) for the 4-cell string and the cave."""
    from font import EXE_BASE
    for addr, ja, (a, b) in ((ADDR_RANGE, '射\r界', codes[0:2]), (ADDR_RESIST, '耐\r性', codes[2:4])):
        o = addr - EXE_BASE
        assert exe[o:o + 5].decode('cp932') == ja, f'{ja!r} moved'
        exe[o:o + 5] = f'{a}\r{b}'.encode('cp932')
    o = ADDR_MARKS - EXE_BASE
    assert exe[o:o + 7].decode('cp932') == '強弱点\0'
    s = slots[0]
    exe[s:s + 9] = ''.join(codes[4:8]).encode('cp932') + b'\0'
    _hilo(exe, MARKS_LUI, 4, s + EXE_BASE)
    c = (slots[1] + 3) & ~3
    assert c + 12 <= slots[1] + 22
    for i, w in enumerate((0x240300DC, 0x03E00008, 0xA7A30020)):   # addiu v1, zero, 0xdc / jr ra / sh v1, 0x20(sp)
        exe[c + 4 * i:c + 4 * i + 4] = w.to_bytes(4, 'little')
    o = LABEL_U - EXE_BASE
    assert exe[o:o + 4] == (0xA7B70020).to_bytes(4, 'little')      # sh s7, 0x20(sp) -> jal cave (v1 is free here)
    exe[o:o + 4] = (0x0C000000 | (c + EXE_BASE) >> 2 & 0x3FFFFFF).to_bytes(4, 'little')


def _hilo(exe, at, reg, addr):
    """Repoint a lui reg / addiu reg, reg pair at `at` to addr."""
    from font import EXE_BASE
    o = at - EXE_BASE
    assert exe[o + 2:o + 4] == bytes([reg, 0x3C]) and exe[o + 6:o + 8] == bytes([0x84 if reg == 4 else 0, 0x24])
    exe[o:o + 4] = (0x3C000000 | reg << 16 | (addr + 0x8000) >> 16 & 0xFFFF).to_bytes(4, 'little')
    exe[o + 4:o + 8] = (0x24000000 | reg << 21 | reg << 16 | addr & 0xFFFF).to_bytes(4, 'little')


if __name__ == '__main__':      # preview: python tools/statlabels.py
    for g in GLYPHS:
        print('\n'.join(g), end='\n\n')
