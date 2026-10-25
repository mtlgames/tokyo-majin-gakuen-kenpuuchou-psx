"""Engine spike: rebuild disc 1 with every S01_1 dialogue row doubled where it fits (row text repeated up to 23 cells),
growing the script, to test that the flow entry doesn't key on text offsets and that the heap takes a bigger script.

    python -X utf8 tools/debug/spike_grow.py [FACTOR]   -> build/tmgk-en-disc1.bin (debug only; never ship)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import arc
import build
import scenario as sc

PAD = 'ー'
factor = float(sys.argv[1]) if len(sys.argv) > 1 else 1.6


def grow(m):
    if m.kind != 'dialog':
        return None
    m.text = '\n'.join(r + PAD * int(len(r) * (factor - 1)) for r in m.text.split('\n'))
    return sc.encode_ja(m)


def changes(n, tree):
    p = 'DATA/A1/S01_1.ARC'
    ents, hs = arc.parse((tree / p).read_bytes())
    t = sc.text_of(ents[-1])
    new = sc.rebuild(t, 'S01_1', grow)
    print(f'S01_1 text {len(t)} -> {len(new)} bytes')
    ents[-1] = new
    return {p: arc.build(ents, hs)}


build.changes = changes
build.check_rom.check()
build.build(1)
