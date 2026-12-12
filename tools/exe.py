r"""Strings in the executable (SLPS_014.32; docs/re/text.md): C literals in the pools at 0x80010000-0x800187FF and
0x80103800-, 4-byte aligned, NUL-padded, reached by pointer tables (a few by lui/addiu). English goes back in place,
so each fits its slot (the bytes up to the next string). Rows split by CR or LF as in the Japanese.

Messages: EXE-<RAM address>.

    python -X utf8 tools/exe.py extract      # -> script/ja/EXE.json
    python -X utf8 tools/exe.py roundtrip    # re-encoding the Japanese gives the original EXE
"""
import bisect
import functools
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = 'SLPS_014.32'
BASE = 0x8000F800                                   # RAM address = file offset + BASE
GP = 0x80103A58                                     # set at 0x800B1F3C
POOLS = ((0x800, 0x9000), (0xF4000, 0xF5800))       # file offsets (the second runs to the end of the EXE)
STR = re.compile(rb'[^\0]+\0')
FULL = re.compile(r'[　-ヿ一-鿿！-～]')
HALF_KANA = re.compile(r'[｡-ﾟ]')
VAR = re.compile(r'pm|pn')                          # name variables, shown {pm} {pn} as in the scenario
# item names (equipment box measured 7 cells, the widest Japanese name; status screen 2026-10-26)
ITEMS = ((0x80015764, 0x800169F0), (0x80103E38, 0x8010474C))
ITEM_CELLS = 7
# one-line names that may become condensed strips: items, battle places, character name labels
STRIPS = ITEMS + ((0x800169F0, 0x80016BFC), (0x80016FD4, 0x80016FD8))     # + the Old School history title
# never drawn: 0x800776B0 strcmps the dialogue speaker tag (copied up to its space by 0x8006B9C4) against these 37
# names, so each must be the speaker tag's bytes exactly; build.py fills them from the glossary Speakers table
SPEAKERS = (0x80104C18, 0x80104D38)
# pointer-table lists (terrain, nicknames, equipment types): every entry is as wide as the list's widest Japanese one.
# shortcut: assumes each list is drawn left-aligned in one field; check each screen when it is reached
TABLES = ((0x80103D60, 0x80103DF8), (0x80104E50, 0x80104EDC))
# measured fields {(lo, hi): cells}: club names (table 0x800F6464 + 4*club) are centred on the 320 px screen
# by 0x8002B9C4 (x = (320 - 12n) / 2)
# how each character addresses the hero (0x800FAA38 + 4*(3*char + form), read by 0x80067240) is dialogue's prNN,
# which the scenario budgets at glyphs.PR_CELLS
FIELDS = {(0x80103B48, 0x80103BD0): 20, (0x80010C6C, 0x80010C70): 20, (0x80104AF4, 0x80104B84): 7}
# drawn as many cells as the Japanese (all padded with 　): shorter English is space-padded, or the bytes after its
# NUL show as stray glyphs (hometown list "Akita り", seen 2026-10-27): prefectures, hometown/birthday tabs
# + newspaper issue picker 拾伍..拾壱 (2 cells; "12" left "12oo", seen 2026-11-30)
# + status names 魅了状態..戦闘不能: 0x80041664 copies 8 bytes of one over ？？？？ in EXE-80011654 (a NUL among
# them cut the warning short)
# + battle command menu 待機..移動 (3 cells blitted: "Item" showed "Iteml", "Wait" "Waitus", playtest 2026-12-11)
# + level-up panel labels 精神力..生命力 (0x8004F49C: label 　 number rows blitted as wide as the widest, so "Life"
# left stale cells after its number, "Life 35 ee"): 3 cells as the Japanese; 4 pushed the units digit past the
# 7-cell row ("Life 3", 2026-12-11)
# + status screen tab 装備変更 (4 cells blitted: "Equip" left a stale "k", playtest 2026-12-11)
PADDED = ((0x80017AEC, 0x80017D20), (0x80017D2C, 0x80017D68), (0x80104838, 0x80104860), (0x800118EC, 0x80011934),
          (0x80103CE8, 0x80103D18), (0x8010476C, 0x8010478C), (0x80010FE8, 0x80010FF4))
# strips whose draw drops each cell's last pixel column like dialogue. The destination plaque 新聞部 does too ("News
# Clut", 2026-11-30): only "Press" fits its 3 cells that way, as pairs, so it needs no entry here.
DROP_COL = set()
TABS = (0x80017D2C, 0x80017D68)     # the PADDED tab labels (Hometown, Done, Blood, Day, Month): centred in the tab
# battle map menu (pointer table 0x800F65E8) and its row widths in px (bytes; build.py sets them from the English)
MAP_MENU = ('EXE-80011340', 'EXE-80011334', 'EXE-80103CE0', 'EXE-80011328', 'EXE-8001131C')
MAP_MENU_WIDTHS = 0x80103D18
# stay Japanese whatever script/en holds: name-entry kana/A-Z grids (typing reads the code under the cursor), the
# digit table, column grids laid out with full-width spaces (birthday, history headers) until each is traced
KEEP_JP = ((0x8001778C, 0x80017AD8), (0x80018338, 0x8001833C), (0x80016FF0, 0x80016FF4),
           (0x80017D68, 0x80017E10))     # blood types (EXE-80017E10) in English: ＯＡＢ read "OAB" (kps1)
# label sets drawn whole into VRAM, then blitted in 12 px slices: {id: cells of each label}. English is the labels
# joined by '|', each padded to its cells. Untraced ones (None) stay Japanese.
PACKED = {'EXE-800112D4': (7, 4, 2),       # 敵味方切り替え 並び替え 終了 (unit list footer, 0x800379B0)
          'EXE-800112F0': (4, 3, 6),       # 詳細表示 閉じる ユニット選択
          'EXE-8001130C': (4, 3),          # 並び替え 閉じる
          'EXE-800110E0': (4, 4, 2),       # 【属性】【種別】なし
          'EXE-80011188': (4, 4),          # 【属性】【種別】
          'EXE-80018060': (2, 2),          # 下取 購入 (shop)
          'EXE-80017734': (2, 5, 2, 4),    # 苗字, 名前: the name-entry boxes sit on the spaces after each label
          'EXE-80017718': (3, 10),         # あだ名 (nickname entry)
          'EXE-800176E0': (3, 10),         # 出身地 (hometown entry)
          'EXE-800176FC': (13,),           # 　　月　　日生まれ　　　型: month/day/blood boxes on cells 0-1, 3-4, 9-11
          # 　武器 装飾品１ 装飾品２ header, values drawn on the spaces; an icon covers each label's first cell
          'EXE-80011218': (4, 5, 4, 4, 4),
          'EXE-80016D80': (2, 3),          # はい いいえ
          'EXE-80011090': (2, 4),          # 決定 取り消し (pitch window 0x8002FE88: blits u 0 w 24, u 24 w 48)
          'EXE-80017578': None,            # 愛同喜友悩悲怒冷無 emotion row
          # 0x80092660 strcpys 福袋・ then strcats a god into a 16-byte stack buffer, drawn in a 7-cell field:
          # 4 + 3 cells keep it to 14 bytes
          'EXE-80104DC0': (4,), 'EXE-80104DC8': (3,), 'EXE-80104DD0': (3,), 'EXE-80104DD8': (3,),
          'EXE-80104DE0': (3,),
          # save-slot panel (0x80029A1C, square held on the load/save screen): rows strcat'd into 8-px cells and
          # blitted at fixed cell offsets, so each string keeps its Japanese cells. 出身地, 所持金￥, 回方陣技,
          # 種類習得 未習得, 回戦闘やり直し, 回 (ロード/セーブ: 3 cells, also the screen header)
          'EXE-80103B3C': (3,), 'EXE-80010AF8': (3, 1), 'EXE-80010B04': (1, 3), 'EXE-80010B10': (4, 3),
          'EXE-80010B20': (1, 6), 'EXE-80103B44': (1,),
          # 部活勉強休息遊び話, 8-px cells into VRAM (0x280, 12) by state 3 (0x8002C370): icon k blits cell 2k (w 8),
          # the stat-change row blits cells 2k..2k+1 (w 16, not for 話). Each cell its own strip: icon "Cl", row "Club"
          'EXE-80010F0C': (1,) * 9, 'EXE-80017178': None,
          # 自動遅速ログ, 12-px into VRAM (0x250, 0x100) at dialogue init; ログ = the dialogue log screen's plate
          # (select in dialogue). 遅/速 (speed, not seen): "Lo"/"Hi", 1 cell holds 12 px
          'EXE-8001758C': (2, 1, 1, 2), 'EXE-80103C38': None}
# PACKED sets drawn in 8-px cells (0x80021D74 packs each 12-px glyph): letter pairs lose columns there ("m" read
# "H"), so each label is a condensed strip laid out at 8 px a cell (glyphs.strip cell=8)
SMALL = {'EXE-80103B3C', 'EXE-80010AF8', 'EXE-80010B04', 'EXE-80010B10', 'EXE-80010B20', 'EXE-80103B44',
         'EXE-80010F0C'}


def load(tree=ROOT / 'work/disc1/tree'):
    return (tree / PATH).read_bytes()


def refs(exe):
    """{RAM address: number of references}: 32-bit words pointing at it plus lui/addiu (ori) pairs."""
    out = {a: len(o) for a, o in pointers(exe).items()}
    for a in code_refs(exe):
        out[a] = out.get(a, 0) + 1
    return out


def pointers(exe):
    """{RAM address: [file offsets of the aligned words holding it]}."""
    out = {}
    for i, w in enumerate(struct.unpack_from(f'<{len(exe) // 4}I', exe)):
        if 0x80010000 <= w < 0x80010000 + len(exe):
            out.setdefault(w, []).append(4 * i)
    return out


def code_refs(exe):
    """Addresses built by a lui then an addiu/ori on the same register (within 11 instructions), and string starts
    reached by $gp + offset (addiu, or the loads of an inlined `char buf[] = "..."` copy: 0x80029B84 copies ロード)."""
    words = struct.unpack_from(f'<{len(exe) // 4}I', exe)
    out = []
    for i, w in enumerate(words):
        if w >> 26 in (0x09, 0x23) and (w >> 21) & 31 == 28:
            a = GP + (w & 0xFFFF) - (0x10000 if w & 0x8000 else 0)
            if POOLS[1][0] + BASE <= a < BASE + len(exe) and a % 4 == 0 and exe[a - BASE - 1] == 0:
                out.append(a)
        if w >> 26 != 0x0F:
            continue
        rt = (w >> 16) & 31
        for x in words[i + 1:i + 12]:
            op = x >> 26
            if op in (0x09, 0x0D) and (x >> 21) & 31 == rt:
                lo = x & 0xFFFF
                out.append((((w & 0xFFFF) << 16) + (lo - 0x10000 if op == 0x09 and lo & 0x8000 else lo)) & 0xFFFFFFFF)
                break
            if op == 0x0F and (x >> 16) & 31 == rt:
                break
    return out


def parse(exe, debug=False):
    """[{id, text, slot, fixed}]: text strings (full-width Japanese, referenced, aligned); slot = bytes up to the
    next one; fixed = code builds its address (lui/addiu), so it can't move. debug: the LF-terminated printf lines
    instead (memory card TTY output, never on screen: their slots are free space)."""
    code, out = set(code_refs(exe)), []
    r = refs(exe)

    def text(o, end):
        if o % 4 or not r.get(o + BASE):
            return None
        try:
            s = exe[o:end].decode('cp932')
        except UnicodeDecodeError:
            return None
        if not FULL.search(s) or HALF_KANA.search(s) or re.search(r'[\0-\x09\x0b\x0c\x0e-\x1f\x7f-]', s) \
                or ('\n' in s) != debug:
            return None
        return s

    for lo, hi in POOLS:
        for m in STR.finditer(exe, lo, hi or len(exe)):
            # a string right after a pointer table shares its run of non-NUL bytes: then try each word in the run
            o = next((o for o in [m.start()] + list(range(m.start() + 4 - m.start() % 4, m.end() - 1, 4))
                      if text(o, m.end() - 1)), None)
            if o is None:
                continue
            s = VAR.sub(r'{\g<0>}', text(o, m.end() - 1))
            # the slot stops at the next byte in use or the next referenced word (an empty string, a zero datum)
            end = m.end()
            while end < len(exe) and exe[end] == 0 and not (end % 4 == 0 and r.get(end + BASE)):
                end += 1
            out.append({'id': f'EXE-{o + BASE:08X}', 'text': s, 'slot': end - o, 'fixed': o + BASE in code})
    if not debug:
        for m, n in zip(out, inline_copies(exe, out)):
            if n:
                m['copy'], m['fixed'] = n, True
    return out


LOADS = {0x20: 1, 0x21: 2, 0x23: 4, 0x24: 1, 0x25: 2, 0x22: 'lwl', 0x26: 'lwr'}


def inline_copies(exe, msgs):
    """[bytes copied or 0] per message: `char buf[] = "..."` initialisers, which the compiler turns into lw/lh/lb
    (lwl/lwr) from a literal built by lui (+addiu) or $gp + offset. They copy the Japanese size, NUL included, so
    the English needs its NUL inside that."""
    spans = []
    for m in msgs:
        o = offset(m['id'])
        spans.append((o + BASE, o + BASE + (exe.index(b'\0', o) - o + 4 & ~3)))
    starts = [lo for lo, _ in spans]
    out = [0] * len(msgs)
    words = struct.unpack_from(f'<{len(exe) // 4}I', exe)

    def load(x, base):
        off = x & 0xFFFF
        ea = base + off - (0x10000 if off & 0x8000 else 0)
        n = LOADS[x >> 26]
        end = ea + 1 if n == 'lwl' else (ea | 3) + 1 if n == 'lwr' else ea + n
        k = bisect.bisect_right(starts, ea) - 1
        if k >= 0 and ea < spans[k][1]:
            out[k] = max(out[k], end - spans[k][0])

    for i, w in enumerate(words):
        op = w >> 26
        if op in LOADS and (w >> 21) & 31 == 28:
            load(w, GP)
        if op != 0x0F:
            continue
        r, base = (w >> 16) & 31, (w & 0xFFFF) << 16
        for x in words[i + 1:i + 13]:
            xo = x >> 26
            if xo in LOADS and (x >> 21) & 31 == r:
                load(x, base)
            if xo == 0x09 and (x >> 21) & 31 == r and (x >> 16) & 31 == r:
                lo = x & 0xFFFF
                base += lo - (0x10000 if lo & 0x8000 else 0)
                continue
            if ((x >> 11) & 31 if xo == 0 else (x >> 16) & 31 if 0x08 <= xo < 0x28 else None) == r:
                break
    return out


def offset(mid):
    return int(mid[4:], 16) - BASE


def width(m):
    """Widest Japanese row in cells (a name variable counts as glyphs.NAME_CELLS)."""
    import glyphs
    var = re.compile(r'\{(pm|pn)\}')
    return max(len(var.sub('', r)) + len(var.findall(r)) * glyphs.NAME_CELLS['pm'] for r in m['text'].split('\r'))


def encode_en(m, en):
    """English -> slot bytes (pair-encoded, rows CR-joined, no wider or taller than the Japanese). ValueError if not.
    shortcut: window widths are the Japanese ones until measured in game"""
    b = _encode_en(m, en)
    if len(b) >= m.get('copy', len(b) + 1):
        raise ValueError(f'{m["id"]}: {len(b) + 1} bytes, code copies {m["copy"]} (inline initialiser)')
    return b


def _encode_en(m, en):
    import glyphs
    if m['id'] in PACKED:
        cells, labels = PACKED[m['id']], en.split('|')
        if cells is None or len(labels) != len(cells):
            raise ValueError(f'{m["id"]}: packed labels of {cells} cells, got {en!r}')
        try:        # a label too wide for pairs becomes a condensed strip on its cells
            if m['id'] in SMALL:
                return b''.join((glyphs.strip(t, c, cell=8) if t else '').ljust(c, '　').encode('cp932')
                                for t, c in zip(labels, cells))
            return b''.join(glyphs.encode(t.ljust(2 * c)) if glyphs.cells(t) <= c else
                            glyphs.strip(t, c).ljust(c, '　').encode('cp932') for t, c in zip(labels, cells))
        except ValueError as e:
            raise ValueError(f'{m["id"]}: {e}') from None
    w, a = width(m), int(m['id'][4:], 16)
    if SPEAKERS[0] <= a < SPEAKERS[1]:
        return glyphs.encode(en)
    if any(lo <= a < hi for lo, hi in ITEMS):
        w = max(w, ITEM_CELLS)
    for lo, hi in TABLES:
        if lo <= a < hi:
            w = max(w, _table_width(lo, hi))
    w = max([w] + [c for (lo, hi), c in FIELDS.items() if lo <= a < hi])
    try:
        # rows that already fit stay as written: spaces line labels up with numbers and icons the game draws
        rows = en.split('\n') if all(glyphs.cells(r) <= w for r in en.split('\n')) else glyphs.wrap(en, w)
    except ValueError as e:
        rows = [None, e]
    if len(rows) > 1 and (w <= 4 or any(lo <= a < hi for lo, hi in STRIPS)) and '\r' not in m['text']:
        # item / place name too wide for pairs: one condensed strip (unique codes per cell, so only these)
        try:
            b = glyphs.strip(en, w, dialogue=m['id'] in DROP_COL).encode('cp932')
        except ValueError as e:
            raise ValueError(f'{m["id"]}: {e}') from None
        if len(b) >= m['slot'] and m['fixed']:
            raise ValueError(f'{m["id"]}: {len(b) + 1} bytes, the slot holds {m["slot"]} (code-referenced)')
        return b
    if rows[0] is None:
        raise ValueError(f'{m["id"]}: {rows[1]}')
    if TABS[0] <= a < TABS[1] and len(rows) == 1 and len(rows[0]) >= 2 * w - 1:
        # a tab label with no room for a margin ("Hometown"): condensed; its 54 px tab box starts 9 px left of the
        # string and clips at w cells, so a <= 36 px strip from the origin sits centred (seen 2026-11-15)
        return glyphs.strip(rows[0], w, max_px=36).encode('cp932')
    if any(lo <= a < hi for lo, hi in PADDED):
        # the tab box spans the string's cells + ~half a cell to the right (seen 2026-11-15): centre over 2w+1
        pad = [min((2 * w + 2 - len(r)) // 2, 2 * w - len(r)) if TABS[0] <= a < TABS[1] else 0 for r in rows]
        rows = [(' ' * p + r).ljust(2 * w) for p, r in zip(pad, rows)]
    n = m['text'].count('\r') + 1
    if len(rows) > n:
        raise ValueError(f'{m["id"]}: needs {len(rows)} rows, holds {n}')
    b = b'\r'.join(glyphs.encode(r) for r in rows)
    if len(b) >= m['slot'] and m['fixed']:
        raise ValueError(f'{m["id"]}: {len(b) + 1} bytes, the slot holds {m["slot"]} (code-referenced, cannot move)')
    return b


@functools.cache
def _table_width(lo, hi):
    ja = json.loads((ROOT / 'script/ja/EXE.json').read_text('utf-8'))
    return max(width(m) for m in ja if lo <= int(m['id'][4:], 16) < hi)


def marker(m):
    return m['id'][-min(4, 2 * width(m)):]


def rebuild(exe, new, pack=False, spare=()):
    """new: {message id: bytes (no NUL)} -> the EXE bytes. Each string is written over its slot, NUL-padded; one
    too long for it moves to the space the others freed (4-aligned, best fit) and its pointers are repointed.
    When the freed tails are too fragmented, pack: every movable new string gives up its slot (adjacent free runs
    merge) and all of them are placed again, largest first. spare: more (file offset, bytes) runs nothing reads."""
    try:
        return _rebuild(exe, new, pack, spare)
    except ValueError:
        if pack:
            raise
        return _rebuild(exe, new, True, spare)


def _rebuild(exe, new, pack, spare):
    msgs = {m['id']: m for m in parse(exe)}
    debug = parse(exe, debug=True)
    ptrs, exe = pointers(exe), bytearray(exe)
    free, moving = [[(o + 3) & ~3, n - ((o + 3) & ~3) + o] for o, n in spare], []
    for m in debug if any(len(b) >= msgs[i]['slot'] for i, b in new.items()) else ():
        # printf then prints whatever moved in (SJIS letter pairs, no '%'), only to the TTY
        o = offset(m['id'])
        exe[o:o + m['slot']] = bytes(m['slot'])
        free.append([o, m['slot']])
    for mid, b in new.items():
        o, n = offset(mid), msgs[mid]['slot']
        if len(b) < n and (msgs[mid]['fixed'] or not pack):
            exe[o:o + n] = b.ljust(n, b'\0')
            used = (len(b) + 4) & ~3
        else:
            assert not msgs[mid]['fixed'], mid
            exe[o:o + n] = bytes(n)
            used = 0
            moving.append((mid, b))
        if n - used >= 4:
            free.append([o + used, n - used])
    merged = []
    for g in sorted(free):
        if merged and merged[-1][0] + merged[-1][1] == g[0]:
            merged[-1][1] += g[1]
        else:
            merged.append(g)
    free = merged
    # same English already in place ("Back", "None"): moved copies point at it (literals are never written to)
    placed = {b: offset(mid) for mid, b in new.items() if (mid, b) not in moving}
    for mid, b in sorted(moving, key=lambda x: -len(x[1])):
        need = (len(b) + 4) & ~3
        if b in placed:
            o = placed[b]
        else:
            gap = min((g for g in free if g[1] >= need), key=lambda g: g[1], default=None)
            if gap is None:
                raise ValueError(f'{mid}: no free space left for {need} bytes')
            o = placed[b] = gap[0]
            exe[o:o + need] = b.ljust(need, b'\0')     # spare runs are glyph slots, not zeroed: write the NUL
            gap[0] += need
            gap[1] -= need
        for p in ptrs.get(offset(mid) + BASE, []):
            exe[p:p + 4] = (o + BASE).to_bytes(4, 'little')
    return bytes(exe)


def _cli():
    exe = load()
    msgs = parse(exe)
    if sys.argv[1] == 'extract':
        (ROOT / 'script/ja/EXE.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1), 'utf-8',
                                                 newline='\n')
        print('wrote script/ja/EXE.json', len(msgs), 'strings')
    elif sys.argv[1] == 'roundtrip':
        ok = rebuild(exe, {m['id']: re.sub(r'\{(pm|pn)\}', r'\1', m['text']).encode('cp932') for m in msgs}) == exe
        print('roundtrip', 'ok' if ok else 'FAIL')
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    _cli()
