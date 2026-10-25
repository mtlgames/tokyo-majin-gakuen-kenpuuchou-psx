"""ARC container (DATA/*.ARC): header = u32 LE byte offsets, zero-terminated, padded to 0x800; entry i spans
off[i]..off[i+1]; the last offset is the file size. Entries are 0x800-aligned (padding inside the entry).

    python -X utf8 tools/arc.py list FILE.ARC
"""
import struct
import sys

SECTOR = 0x800


def parse(data):
    offs = []
    head = struct.unpack_from('<I', data)[0]
    for (o,) in struct.iter_unpack('<I', data[:head]):
        if o == 0:
            break
        offs.append(o)
    assert offs[-1] == len(data), (hex(offs[-1]), hex(len(data)))
    return [data[a:b] for a, b in zip(offs, offs[1:])], offs[0]


def build(entries, header_size):
    offs, pos = [], header_size
    for e in entries:
        offs.append(pos)
        pos += -(-len(e) // SECTOR) * SECTOR
    offs.append(pos)
    head = struct.pack(f'<{len(offs)}I', *offs).ljust(header_size, b'\0')
    assert len(head) == header_size, 'header overflow'
    return head + b''.join(e.ljust(-(-len(e) // SECTOR) * SECTOR, b'\0') for e in entries)


if __name__ == '__main__':
    if sys.argv[1:2] == ['list']:
        ents, hs = parse(open(sys.argv[2], 'rb').read())
        print(f'header {hs:#x}, {len(ents)} entries')
        for i, e in enumerate(ents):
            print(f'{i:3} {len(e):#8x} {e[:16].hex(" ")}')
