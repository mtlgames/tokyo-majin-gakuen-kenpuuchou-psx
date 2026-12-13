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
# indented rows show 20 chars incl. the indent (S17_1-0013 lost " ya." at 22, QA tour 2026-11-29)
for jp, name, en in (('美里', 'Misato', 'Misato, "beautiful hometown." Aoi, the hollyhock--'),
                     ('中国人青年', 'Chinese Youth', 'Good chance. Lemme knock some sense into ya.')):
    m = sc.Message('T-0002', 'dialog', 0, 1, jp, '', '_', '', [6])
    for line in sc.encode_en(m, en, {jp: name}):
        body = line.rstrip(b'_').removesuffix(b'r').removesuffix(b'wc')
        chars, i = 0, 0
        while i < len(body):        # SJIS: a lead byte >= 0x80 takes the next byte along
            i, chars = i + (2 if body[i] >= 0x80 else 1), chars + 1
        assert chars <= (sc.ROW_CELLS if body.startswith(b'[') else sc.ROW_CELLS - 2), (line, chars)
# the wrap is balanced: no last row of one word when the rows before it can give one up
m = sc.Message('T-0003', 'dialog', 0, 1, '美里', '', '_', '', [6])
rows = sc.encode_en(m, 'But after he fell, from behind him and from among the people...', {'美里': 'Misato'})
last = rows[-1].rstrip(b'_')
cells = (len(last) - len(b'[ ') - 3 * 2 - len(b' ]')) // 2     # "Misato" = 3 pair codes in the tag
assert cells > 5, (rows, cells)                                  # greedy left "people..." (5 cells) alone
# narrowing alone keeps "...strange / techniques." (S06_2-0014): the word above moves down when it fits
m = sc.Message('T-0004', 'dialog', 0, 1, '雹', '', '_', '', [6])
rows = sc.encode_en(m, 'And you use strange techniques.', {'雹': 'Woman in a Suit'})
body = rows[-1].rstrip(b'_').replace(sc.FW_SPACE.encode('cp932'), b'')
assert len(rows) == 2 and len(body) > 12, rows     # "techniques." alone = 6 cells = 12 bytes
# D32: over one box, box 1 ends at a sentence end when the box count stays the same
en = 'I came here to drink sake in peace. Nearly spilled it all over myself, you know.'
rows = sc.encode_en(m, en, {'雹': 'Kyouichi'})
import glyphs
assert len(rows) == 4 and rows[2].split(b' ]', 1)[1].startswith(glyphs.encode('Nearly')), rows
# long tag (narrow row 1, wide row 2): balancing caps the rows, it doesn't leave row 1 one word (QA 2026-12-13)
w = lambda k: 11 if k % sc.MAX_ROWS == 0 else 20
assert sc._fit('Where on earth is he...', w) == ['Where on earth', 'is he...']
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
# coverage keys follow each message's first line through re-encodes that change its line count
t = '/1\r\n[ 京一 ]あ\r\nwc\r\n[ 京一 ]い\r\nう'.encode('cp932')
keys = []
out = sc.rebuild(t, 'T', lambda m: [b'[ A ]x', b'[ A ]y'] if m.id == 'T-0001' else None, keys)
assert [int(k[9:], 16) for _, k in keys] == [out.index(b'[ A ]x'), out.index('[ 京一 ]い'.encode('cp932')), out.index('う'.encode('cp932'))], keys
if not (ROOT / 'work/disc1/tree').is_dir():
    print('skip: no work/disc1/tree'); sys.exit()
r = subprocess.run([sys.executable, '-X', 'utf8', ROOT / 'tools/scenario.py', 'roundtrip'], capture_output=True, text=True)
assert r.returncode == 0, r.stdout[-2000:] + r.stderr
print('ok')
