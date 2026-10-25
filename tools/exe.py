r"""Strings in the executable (SLPS_014.32; docs/re/text.md): C literals in the pools at 0x80010000-0x800187FF and
0x80103800-, 4-byte aligned, NUL-padded, reached by pointer tables (a few by lui/addiu). English goes back in place,
so each fits its slot (the bytes up to the next string). Rows split by CR or LF as in the Japanese.

Messages: EXE-<RAM address>.

    python -X utf8 tools/exe.py extract      # -> script/ja/EXE.json
    python -X utf8 tools/exe.py roundtrip    # re-encoding the Japanese gives the original EXE
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = 'SLPS_014.32'
BASE = 0x8000F800                                   # RAM address = file offset + BASE
POOLS = ((0x800, 0x9000), (0xF4000, None))          # file offsets
STR = re.compile(rb'[^\0]+\0')
FULL = re.compile(r'[　-ヿ一-鿿！-～]')
HALF_KANA = re.compile(r'[｡-ﾟ]')
VAR = re.compile(r'pm|pn')                          # name variables, shown {pm} {pn} as in the scenario
# label sets drawn whole into VRAM, then blitted in 12 px slices: {id: cells of each label}. English is the labels
# joined by '|', each padded to its cells. Untraced ones (None) stay Japanese.
PACKED = {'EXE-800112D4': (7, 4, 2),       # 敵味方切り替え 並び替え 終了 (unit list footer, 0x800379B0)
          'EXE-800112F0': (4, 3, 6),       # 詳細表示 閉じる ユニット選択
          'EXE-8001130C': (4, 3),          # 並び替え 閉じる
          'EXE-800110E0': (4, 4, 2),       # 【属性】【種別】なし
          'EXE-80011188': (4, 4),          # 【属性】【種別】
          'EXE-80018060': (2, 2),          # 下取 購入 (shop)
          'EXE-80010B10': None, 'EXE-80010F0C': None, 'EXE-80011090': None, 'EXE-80017178': None,
          'EXE-8001758C': None, 'EXE-80103C38': None}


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
    """Addresses built by a lui then an addiu/ori on the same register (within 11 instructions)."""
    words = struct.unpack_from(f'<{len(exe) // 4}I', exe)
    out = []
    for i, w in enumerate(words):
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


def parse(exe):
    """[{id, text, slot, fixed}]: text strings (full-width Japanese, referenced, aligned); slot = bytes up to the
    next one; fixed = code builds its address (lui/addiu), so it can't move."""
    code, out = set(code_refs(exe)), []
    r = refs(exe)
    for lo, hi in POOLS:
        for m in STR.finditer(exe, lo, hi or len(exe)):
            o = m.start()
            if o % 4 or not r.get(o + BASE):
                continue
            try:
                s = m.group()[:-1].decode('cp932')
            except UnicodeDecodeError:
                continue
            # LF-terminated ones are printf debug lines (memory card), never on screen
            if not FULL.search(s) or HALF_KANA.search(s) or re.search(r'[\0-\x0c\x0e-\x1f\x7f]', s):
                continue
            s = VAR.sub(r'{\g<0>}', s)
            # the slot stops at the next byte in use or the next referenced word (an empty string, a zero datum)
            end = m.end()
            while end < len(exe) and exe[end] == 0 and not (end % 4 == 0 and r.get(end + BASE)):
                end += 1
            out.append({'id': f'EXE-{o + BASE:08X}', 'text': s, 'slot': end - o, 'fixed': o + BASE in code})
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
    import glyphs
    if m['id'] in PACKED:
        cells, labels = PACKED[m['id']], en.split('|')
        if cells is None or len(labels) != len(cells) or any(glyphs.cells(t) > c for t, c in zip(labels, cells)):
            raise ValueError(f'{m["id"]}: packed labels of {cells} cells, got {en!r}')
        return b''.join(glyphs.encode(t.ljust(2 * c)) for t, c in zip(labels, cells))
    try:
        rows = glyphs.wrap(en, width(m))
    except ValueError as e:
        raise ValueError(f'{m["id"]}: {e}') from None
    n = m['text'].count('\r') + 1
    if len(rows) > n:
        raise ValueError(f'{m["id"]}: needs {len(rows)} rows, holds {n}')
    b = b'\r'.join(glyphs.encode(r) for r in rows)
    if len(b) >= m['slot'] and m['fixed']:
        raise ValueError(f'{m["id"]}: {len(b) + 1} bytes, the slot holds {m["slot"]} (code-referenced, cannot move)')
    return b


def marker(m):
    return m['id'][-min(4, 2 * width(m)):]


def rebuild(exe, new):
    """new: {message id: bytes (no NUL)} -> the EXE bytes. Each string is written over its slot, NUL-padded; one
    too long for it moves to the space the others freed (4-aligned, best fit) and its pointers are repointed."""
    msgs = {m['id']: m for m in parse(exe)}
    ptrs, exe = pointers(exe), bytearray(exe)
    free, moving = [], []
    for mid, b in new.items():
        o, n = offset(mid), msgs[mid]['slot']
        if len(b) < n:
            exe[o:o + n] = b.ljust(n, b'\0')
            used = (len(b) + 4) & ~3
        else:
            assert not msgs[mid]['fixed'], mid
            exe[o:o + n] = bytes(n)
            used = 0
            moving.append((mid, b))
        if n - used >= 4:
            free.append([o + used, n - used])
    for mid, b in sorted(moving, key=lambda x: -len(x[1])):
        need = (len(b) + 4) & ~3
        gap = min((g for g in free if g[1] >= need), key=lambda g: g[1], default=None)
        if gap is None:
            raise ValueError(f'{mid}: no free space left for {need} bytes')
        o = gap[0]
        exe[o:o + len(b)] = b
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
