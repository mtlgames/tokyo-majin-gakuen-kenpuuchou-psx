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
if not (ROOT / 'work/disc1/tree').is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / 'tools/scenario.py', 'roundtrip'], capture_output=True, text=True)
assert r.returncode == 0, r.stdout[-2000:] + r.stderr
print('ok')
