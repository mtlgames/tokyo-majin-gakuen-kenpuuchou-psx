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
for tool in ('talk', 'item', 'combo', 'exe'):
    r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / f'tools/{tool}.py', 'roundtrip'], capture_output=True,
                       text=True)
    assert r.returncode == 0, tool + ': ' + r.stdout[-2000:] + r.stderr

# an EXE string too long for its slot moves into space a shortened one freed, and its pointers follow it
import exe
orig = exe.load()
ms = [m for m in exe.parse(orig) if not m['fixed'] and exe.pointers(orig).get(exe.offset(m['id']) + exe.BASE)]
big, small = ms[0], max(ms[1:], key=lambda m: m['slot'])
long = b'x' * (big['slot'] + 3)
out = exe.rebuild(orig, {big['id']: long, small['id']: b'y'})
p = exe.pointers(orig)[exe.offset(big['id']) + exe.BASE][0]
to = int.from_bytes(out[p:p + 4], 'little') - exe.BASE
assert out[to:to + len(long) + 1] == long + b'\0' and out[exe.offset(small['id']):][:2] == b'y\0'

# packed labels keep every label on its cells (the code blits fixed 12 px slices)
m = next(m for m in exe.parse(orig) if m['id'] == 'EXE-800112F0')
assert len(exe.encode_en(m, 'Details|Close|Select unit')) == len(m['text'].encode('cp932'))
for bad in ('Details|Close', 'Detailsxx|Close|Select unit'):
    try:
        exe.encode_en(m, bad)
        assert False, bad
    except ValueError:
        pass
print('ok')
