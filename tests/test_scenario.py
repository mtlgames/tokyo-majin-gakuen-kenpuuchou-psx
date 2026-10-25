"""Scenario scripts: re-encoding every extracted message gives the original bytes, every non-command line is covered
(scenario.py roundtrip), and ruby/variables survive the display form. Skips without the unpacked discs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import scenario as sc

s = 'l喧嘩(けんか)売ったpmか、『｜《》』'
assert sc._display(s) == '¦喧嘩«けんか»売った{pm}か、『｜《》』' and sc._raw(sc._display(s)) == s
# English over one box spills into a second box with the same tag; only the last box keeps the original end
m = sc.Message('T-0001', 'dialog', 0, 1, '京一', '', '_', '', [6])
lines = sc.encode_en(m, 'word ' * 20, {'京一': 'Kyouichi'})     # 16 cells = 32 letters a row -> 4 rows
assert len(lines) == 4 and lines[1].endswith(b'wc') and lines[2].startswith(b'[ ') and lines[3].endswith(b'_'), lines
# the engine shows ROW_CELLS chars a row and counts each ASCII byte of '[ name ]' as one (S01_1-0091 lost "Aoi,")
m = sc.Message('T-0002', 'dialog', 0, 1, '美里', '', '_', '', [6])
for line in sc.encode_en(m, 'Misato, "beautiful hometown." Aoi, the hollyhock--', {'美里': 'Misato'}):
    body = line.rstrip(b'_').removesuffix(b'r')
    chars = sum(1 for b in body if b < 0x80) + sum(1 for b in body if b >= 0x80) // 2
    assert chars <= sc.ROW_CELLS, (line, chars)
# choice slots: replaced in place, NUL-padded; over CHOICE_MAX bytes is refused
flow = b'\x00\x02\x00\x00' + 'はい'.encode('cp932') + b'\0' * 32 + b'\x00\x02\x00\x01' + 'いいえ'.encode('cp932') + b'\0' * 30
assert [c[2] for c in sc.choices(flow, 'T')] == ['はい', 'いいえ']
new = sc.patch_choices(flow, 'T', lambda cid, _: b'YES' if cid == 'T-C01' else None)
assert len(new) == len(flow) and new[4:8] == b'YES\0' and new[40:] == flow[40:]
try:
    sc.patch_choices(flow, 'T', lambda *_: b'x' * 35)
    assert False
except ValueError:
    pass
if not (ROOT / 'work/disc1/tree').is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / 'tools/scenario.py', 'roundtrip'], capture_output=True, text=True)
assert r.returncode == 0, r.stdout[-2000:] + r.stderr
print('ok')
