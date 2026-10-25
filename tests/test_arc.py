"""ARC parse -> build is byte-identical for the system archives and one scenario archive (needs work/disc1, from
dumpsxiso; skips without it). SE.ARC, SKILL.ARC and XA/ALLXSZ.ARC use other formats and are left out."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import arc

TREE = ROOT / 'work/disc1/tree/DATA'
if not TREE.is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
names = ['ADV_SYS', 'EVENT', 'ITEM', 'N_SYS', 'S_SYS', 'SYSTEM', 'TALK', 'UNIT', 'A1/S01_1', 'OL/S01_A']
for n in names:
    data = (TREE / f'{n}.ARC').read_bytes()
    ents, hs = arc.parse(data)
    assert arc.build(ents, hs) == data, n
# growing an entry moves the later ones and keeps sector alignment
ents, hs = arc.parse((TREE / 'ADV_SYS.ARC').read_bytes())
ents[0] = ents[0] + b'x'
out = arc.build(ents, hs)
again, _ = arc.parse(out)
assert again[0][:len(ents[0])] == ents[0] and again[1] == ents[1] and len(out) % arc.SECTOR == 0
print('ok')
