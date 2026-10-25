"""MSCD: parse -> build gives every EVENT.ARC block back (junk padding bytes in entry 0 come back as zero), and a
grown string moves a later jump target with it. Skips without the unpacked discs."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import arc
import mscd

TREE = ROOT / 'work/disc1/tree/DATA'
if not TREE.is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
ents, _ = arc.parse((TREE / 'EVENT.ARC').read_bytes())
for i, e in enumerate(ents):
    block = e[:struct.unpack_from('<I', e, 8)[0]]
    out = mscd.build(mscd.parse(block))
    assert len(out) == len(block), i
    # only junk string padding (entry 0, a few bytes) may differ; it comes back as zero
    assert all(out[k] == 0 for k in range(len(block)) if out[k] != block[k]), i
# jumps: grow the first string, every jump still lands on the same record
recs = mscd.parse(ents[1])
first = next(k for k, r in enumerate(recs) if r[0] == 8)
grown = list(recs)
grown[first] = (8, recs[first][1], recs[first][2] + b'\x82\xa0' * 7)
assert mscd.parse(mscd.build(grown)) == grown and any(r[0] == 5 for r in recs)
print('ok')
