"""Phase 3 identity: both discs rebuild byte-identical (~10 s), and a changed file's layout entry points at its built
copy. Skips without the discs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import build

if not (ROOT / build.CUE[1]).is_file():
    print('skip: no rom'); sys.exit()
work = build.unpack(1)
xml = build.layout(work, {'DATA/A1/S01_1.ARC': Path('X:/new.ARC')})
assert '<file name="S01_1.ARC" source="X:/new.ARC" type="data"' in xml, 'changed file not redirected'
assert xml.count('source="X:/new.ARC"') == 1
for n in (1, 2):
    build.build(n, identity=True)
print('ok')
