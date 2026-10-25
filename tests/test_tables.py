"""Chats (TALK.ARC), item descriptions (ITEM.ARC), combo incantations (SYSTEM.ARC 80-116): re-encoding every
extracted message gives the original bytes (talk/item/combo.py roundtrip; talk also checks every text record is
covered). Skips without the unpacked discs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import event

# EVENT names are strcpy'd into 7-byte record fields (a longer one crashed the formation screen on Kyouichi)
assert len(event.encode_en({'id': 'T', 'field': 'given'}, 'Kyouichi')) <= 6
a, b = event.encode_en({'id': 'T', 'field': 'surname'}, 'Wicked Spirit')
assert len(a) <= 6 and len(b) <= 6
for field, en in (('given', 'Takamizawa'), ('place', 'x' * 40)):
    try:
        event.encode_en({'id': 'T', 'field': field}, en)
        assert False, en
    except ValueError:
        pass
if not (ROOT / 'work/disc1/tree').is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
for tool in ('talk', 'item', 'combo'):
    r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / f'tools/{tool}.py', 'roundtrip'], capture_output=True,
                       text=True)
    assert r.returncode == 0, tool + ': ' + r.stdout[-2000:] + r.stderr
print('ok')
