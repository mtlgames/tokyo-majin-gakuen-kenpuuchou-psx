r"""strcpy / strcat call sites in the EXE: where each copies from and to, and whether English made any source longer.

For every jal to strcpy (0x800B2AA8) or strcat (0x800B2988) it runs the 14 instructions before the call and the delay
slot, tracking lui / addiu / ori / addu / lw, and resolves the source (a1): a literal (lui+addiu), a table entry
(lui + index + lw: every entry of the table is checked) or a register it can't follow (a record, an argument).
Lengths compare the original EXE with the built one (build/files/disc1, run build.py first).

    python -X utf8 tools/debug/copysites.py [--all]     # growth and unresolved sites; --all lists every site
"""
import re
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import exe as exe_mod  # noqa: E402

CALLS = {0x800B2AA8: 'strcpy', 0x800B2988: 'strcat', 0x800B3538: 'sprintf'}     # sprintf: a1 = the format
BACK = 14
BASE = exe_mod.BASE
GP = exe_mod.GP
REG = re.compile(r'\$(\w+)')


def cstr(data, addr):
    o = addr - BASE
    if not 0 <= o < len(data):
        return None
    return data[o:data.index(b'\0', o)]


def word(data, addr):
    o = addr - BASE
    return struct.unpack_from('<I', data, o)[0] if 0 <= o <= len(data) - 4 else None


def imm(s):
    return int(s, 16) if s.lstrip('-').startswith('0x') else int(s)


def track(insns):
    """Register values after running insns: ('k', value) | ('sp', off) | ('idx', base) | ('tab', addr) |
    ('ptr', addr) (word loaded from a fixed address) | ('?', why)."""
    reg = {'zero': ('k', 0), 'gp': ('k', GP)}
    for i in insns:
        ops = [o.strip() for o in i.op_str.split(',')]
        m = i.mnemonic
        rd = ops[0].lstrip('$') if ops and ops[0].startswith('$') else None
        get = lambda r: reg.get(r.lstrip('$'), ('?', r))  # noqa: E731
        if m == 'lui':
            reg[rd] = ('k', imm(ops[1]) << 16)
        elif m in ('addiu', 'ori') and len(ops) == 3:
            src = ops[1].lstrip('$')
            v = get(ops[1])
            if src == 'sp':
                reg[rd] = ('sp', imm(ops[2]))
            elif v[0] == 'k':
                reg[rd] = ('k', (v[1] + imm(ops[2]) if m == 'addiu' else v[1] | imm(ops[2])) & 0xFFFFFFFF)
            elif v[0] == 'idx' and m == 'addiu':
                reg[rd] = ('idx', v[1] + imm(ops[2]))
            else:
                reg[rd] = ('?', f'{m} {i.op_str}')
        elif m in ('addu', 'or', 'move') and rd:
            a = get(ops[1])
            b = get(ops[2]) if len(ops) > 2 else ('k', 0)
            if b == ('k', 0):
                reg[rd] = a
            elif a == ('k', 0):
                reg[rd] = b
            elif a[0] == 'k':
                reg[rd] = ('idx', a[1])
            elif b[0] == 'k':
                reg[rd] = ('idx', b[1])
            else:
                reg[rd] = ('?', f'{m} {i.op_str}')
        elif m == 'lw' and rd:
            mm = re.match(r'(-?\w*)\(\$(\w+)\)', ops[1])
            off, base = imm(mm[1] or '0'), get('$' + mm[2])
            if base[0] == 'k':
                reg[rd] = ('ptr', base[1] + off)
            elif base[0] == 'idx':
                reg[rd] = ('tab', base[1] + off)
            else:
                reg[rd] = ('?', f'lw {i.op_str} [{mm[2]}={base}]')
        elif rd and m not in ('sw', 'sh', 'sb', 'jal', 'jalr', 'jr', 'j', 'nop') and not m.startswith('b'):
            reg[rd] = ('?', f'{m} {i.op_str}')
    return reg


def table(orig, new, addr):
    """[(entry addr, ja bytes, en bytes)] for the pointer table entries from addr on (while they point at strings)."""
    out = []
    while True:
        po, pn = word(orig, addr), word(new, addr)
        if po is None or not BASE <= po < BASE + len(orig) or not BASE <= pn < BASE + len(new):
            return out
        ja, en = cstr(orig, po), cstr(new, pn)
        if ja is None or en is None or not ja:
            return out
        out.append((addr, ja, en))
        addr += 4


def frame(md, orig, at):
    """Stack frame size of the function holding `at` (the addiu sp, sp, -N before it)."""
    for a in range(at, max(at - 0x4000, BASE), -4):
        w = word(orig, a)
        if w >> 16 == 0x27BD and w & 0x8000:
            return 0x10000 - (w & 0xFFFF), a
    return None, None


def sites(orig, new):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
    words = struct.unpack_from(f'<{len(orig) // 4}I', orig)
    for n, w in enumerate(words):
        if w >> 26 != 3 or (0x80000000 | (w & 0x3FFFFFF) << 2) not in CALLS:
            continue
        fn = CALLS[0x80000000 | (w & 0x3FFFFFF) << 2]
        at = BASE + 4 * n
        # from the function's frame setup when it is near (s registers are set there), else BACK instructions
        start = frame(md, orig, at)[1]
        lo = start if start and at - start <= 4 * 400 else at - 4 * BACK
        code = orig[lo - BASE:at - BASE] + orig[at + 4 - BASE:at + 8 - BASE]      # window + delay slot
        insns = list(md.disasm(code, lo))
        reg = track(insns)
        yield at, fn, reg.get('a0', ('?', 'a0')), reg.get('a1', ('?', 'a1')), frame(md, orig, at)[0]


def desc(v):
    return f'{v[0]} {v[1]:08X}' if isinstance(v[1], int) else f'{v[0]} {v[1]}'


def main():
    orig = exe_mod.load()
    new = (ROOT / 'build/files/disc1' / exe_mod.PATH).read_bytes()
    show_all = '--all' in sys.argv
    unresolved = grown = 0
    for at, fn, a0, a1, fr in sites(orig, new):
        dst = (f'sp+{a0[1]:#x} (frame {fr:#x})' if a0[0] == 'sp' else desc(a0))
        rows = []
        if a1[0] == 'k':
            ja, en = cstr(orig, a1[1]), cstr(new, a1[1])
            rows = [(a1[1], ja, en)] if ja is not None else []
            src = f'literal {a1[1]:08X}'
        elif a1[0] == 'tab':
            rows = table(orig, new, a1[1])
            src = f'table {a1[1]:08X} ({len(rows)} entries)'
        else:
            src = desc(a1)
        worse = [(a, ja, en) for a, ja, en in rows if len(en) > len(ja)]
        if not rows:
            unresolved += 1
        grown += bool(worse)
        if show_all or worse or not rows:
            tag = 'GROWN' if worse else 'UNRESOLVED' if not rows else 'ok'
            print(f'{at:08X} {fn} {tag:10} dst {dst:24} src {src}')
            for a, ja, en in worse:
                print(f'    {a:08X} {len(ja):2} -> {len(en):2} B  {ja.decode("cp932", "replace")}')
    print(f'{unresolved} unresolved, {grown} with a longer source')


if __name__ == '__main__':
    main()
