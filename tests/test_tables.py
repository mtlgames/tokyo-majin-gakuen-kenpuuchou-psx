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
# a moved string equal to one written in place points at that copy
same = b'z' * (big['slot'] + 1)
assert len(same) < small['slot']
out = exe.rebuild(orig, {big['id']: same, small['id']: same})
assert int.from_bytes(out[p:p + 4], 'little') - exe.BASE == exe.offset(small['id'])
# with no freed space, a long string goes to a spare run (unused pair glyphs in the build: not zeroed, so the NUL
# must be written; a missing one ran the unit list's weapon names into glyph bytes)
huge = b'x' * 3000
out = exe.rebuild(orig + b'\xff' * 4096, {big['id']: huge}, spare=[(len(orig) + 1, 4095)])
to = int.from_bytes(out[p:p + 4], 'little') - exe.BASE
assert to == ((len(orig) + 4) & ~3) and out[to:to + 3001] == huge + b'\0'

# speaker-lookup names are strcmp'd against the dialogue tag: same bytes, no width limit
import scenario as sc
m = next(m for m in exe.parse(orig) if m['id'] == 'EXE-80104D0C')    # 高見沢, a 3-cell slot
name = sc.speakers()[m['text']]
assert sc.encode_en(sc.Message('T', 'dialog', 0, 0, m['text'], 'x', 'wc', ''), 'x', {m['text']: name})[0].startswith(
    b'[ ' + exe.encode_en(m, name) + b' ]')

# 福袋・ + a god is strcat'd into a 16-byte stack buffer (0x80092660)
import json
en = json.loads((ROOT / 'script/en/EXE.json').read_text('utf-8'))
ms = {m['id']: m for m in exe.parse(orig)}
pre = len(exe.encode_en(ms['EXE-80104DC0'], en['EXE-80104DC0']))
for g in ('EXE-80104DC8', 'EXE-80104DD0', 'EXE-80104DD8', 'EXE-80104DE0'):
    assert pre + len(exe.encode_en(ms[g], en[g])) < 16, g

# ロード is copied by $gp loads (lw/lh/lb, 7 bytes) at 0x80029B84: it stays in place and keeps its NUL inside 7 bytes
m = ms['EXE-80103AEC']
assert m['fixed'] and m['copy'] == 7 and len(exe.encode_en(m, 'Loading')) < 7     # a 3-cell strip
try:
    exe.encode_en(dict(m, copy=4), 'Load')
    raise AssertionError('4 bytes into a 4-byte inline copy')
except ValueError:
    pass

# packed labels keep every label on its cells (the code blits fixed 12 px slices)
m = next(m for m in exe.parse(orig) if m['id'] == 'EXE-800112F0')
assert len(exe.encode_en(m, 'Details|Close|Select unit')) == len(m['text'].encode('cp932'))
assert len(exe.encode_en(m, 'Detailsxx|Close|Select unit')) == len(m['text'].encode('cp932'))  # strip fallback
for bad in ('Details|Close', 'Details of the unit|Close|Select unit'):
    try:
        exe.encode_en(m, bad)
        assert False, bad
    except ValueError:
        pass

# the battle AP warning: 0x8003xxxx writes the 2 full-width AP digits over string bytes 0x1D..0x20 (playtest
# 2026-12-11: they covered "AP!"); the English must hold spaces there
import glyphs
b = exe.encode_en(ms['EXE-80011878'], en['EXE-80011878'])
assert b[0x1D:0x21] == glyphs.encode('    '), b
# 0x80041664 copies 8 bytes of a status name over the ？？？？ of EXE-80011654: no NUL among them
for a in range(0x800118EC, 0x80011934, 12):
    mid = f'EXE-{a:08X}'
    assert len(exe.encode_en(ms[mid], en[mid])) == 8, mid
assert exe.encode_en(ms['EXE-80011654'], en['EXE-80011654'])[:8] == glyphs.encode('????????')
print('ok')
