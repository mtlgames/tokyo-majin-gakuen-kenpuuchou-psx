"""Chats (TALK.ARC), item descriptions (ITEM.ARC), combo incantations (SYSTEM.ARC 80-116): re-encoding every
extracted message gives the original bytes (talk/item/combo.py roundtrip; talk also checks every text record is
covered). Skips without the unpacked discs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / 'work/disc1/tree').is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
for tool in ('talk', 'item', 'combo'):
    r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / f'tools/{tool}.py', 'roundtrip'], capture_output=True,
                       text=True)
    assert r.returncode == 0, tool + ': ' + r.stdout[-2000:] + r.stderr
print('ok')
