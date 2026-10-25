"""MSCD message sets (DATA/TALK.ARC, DATA/EVENT.ARC; docs/re/text.md).

Block: 'MSCD', u32 2, u32 size (from 'MSCD' to the end), u32 0, then 4-aligned records 'u16 op, u16 id, ...':
  op 8: u16 n, n bytes of SJIS text incl. its NUL.   op 7: u16 0, u16 0, u32 value.   op 9: 12 bytes.
  op 5: u32 target (offset from the first record: a jump).   ops 0, 10, 11, 12: 4 bytes.
TALK.ARC entries hold several blocks behind a u32 LE offset list (first = list size, last = entry end);
EVENT.ARC entries are one bare block.

    python -X utf8 tools/mscd.py dump FILE.ARC [entry]
"""
import struct
import sys

SIZE = {0: 4, 5: 8, 7: 12, 9: 12, 10: 4, 11: 4, 12: 4}
BODY = 16


def parse(block):
    """[(op, id, payload)]: text without NUL/padding; a jump's payload is the index of its target record."""
    assert block[:4] == b'MSCD', block[:4]
    size = struct.unpack_from('<I', block, 8)[0]
    out, starts, p = [], {}, BODY
    while p < size:
        op, rid = struct.unpack_from('<2H', block, p)
        starts[p - BODY] = len(out)
        if op == 8:
            n = struct.unpack_from('<H', block, p + 4)[0]
            body = block[p + 6:p + 6 + n]
            assert body[-1:] == b'\0', (hex(p), body)
            out.append((op, rid, body[:-1]))
            p += -(-(6 + n) // 4) * 4
        else:
            assert op in SIZE, (hex(p), op)
            out.append((op, rid, block[p + 4:p + SIZE[op]]))
            p += SIZE[op]
    assert p == size, (p, size)
    for i, (op, rid, pay) in enumerate(out):
        if op == 5:
            out[i] = (op, rid, starts[struct.unpack('<I', pay)[0]])
    return out


def build(records):
    offs, p = [], 0
    for op, rid, pay in records:
        offs.append(p)
        p += -(-(6 + len(pay) + 1) // 4) * 4 if op == 8 else SIZE[op]
    body = b''
    for op, rid, pay in records:
        if op == 8:
            r = struct.pack('<3H', op, rid, len(pay) + 1) + pay + b'\0'
            r = r.ljust(-(-len(r) // 4) * 4, b'\0')
        elif op == 5:
            r = struct.pack('<2HI', op, rid, offs[pay])
        else:
            r = struct.pack('<2H', op, rid) + pay
        body += r
    return b'MSCD' + struct.pack('<3I', 2, BODY + len(body), 0) + body


def blocks(entry):
    """MSCD blocks of an ARC entry, and whether it had an offset list."""
    if entry[:4] == b'MSCD':
        return [entry], False
    head = struct.unpack_from('<I', entry)[0]
    offs = struct.unpack_from(f'<{head // 4}I', entry)
    return [entry[a:b] for a, b in zip(offs, offs[1:])], True


def join(blks, listed):
    if not listed:
        return blks[0]
    head = 4 * (len(blks) + 1)
    offs = [head]
    for b in blks:
        offs.append(offs[-1] + len(b))
    return struct.pack(f'<{len(offs)}I', *offs) + b''.join(blks)


if __name__ == '__main__':
    import arc
    ents, _ = arc.parse(open(sys.argv[2], 'rb').read())
    for ei, e in enumerate(ents):
        if len(sys.argv) > 3 and ei != int(sys.argv[3]):
            continue
        for bi, b in enumerate(blocks(e)[0]):
            for op, rid, pay in parse(b):
                print(ei, bi, op, rid, pay.decode('cp932') if op == 8 else pay if op == 5 else pay.hex(' '))
