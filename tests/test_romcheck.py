"""romcheck.codes: command lines, name variables and terminators are what the control-code match compares."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import romcheck as rc

jp = '[ 京一 ]pmか。wc\r\nw30\r\n[ 京一 ]よし。c'.encode('cp932')
en = '[ 京一 ]亜亜r\r\n　　亜wc\r\n[ 京一 ]亜pm亜wc\r\nw30\r\n[ 京一 ]亜c'.encode('cp932')     # one extra box: ok
assert rc.codes(jp)[0] == rc.codes(en)[0] == ['w30']
assert rc.codes(jp)[1] == rc.codes(en)[1] and rc.codes(jp)[2]['c'] == rc.codes(en)[2]['c'] == 1
lost = '[ 京一 ]亜wc\r\nw30\r\n[ 京一 ]亜c'.encode('cp932')
assert rc.codes(lost)[1] != rc.codes(jp)[1]                                              # variable dropped
assert rc.codes('亜wc\r\nwc'.encode('cp932'))[0] == []                                   # D32 padding row

# a hook over 0x80C..0x814 swallows the target 0x810 of the beq at 0x800 (offset 3 words); one starting at it doesn't
data = bytearray(0x1000)
data[0x800:0x804] = (0x10000003).to_bytes(4, 'little')
rc.ERR.clear()
rc.branch_targets(bytes(data), [(0x80C, 8, 'EXE_PATCH')], [])
assert len(rc.ERR) == 1 and 'inside a code write at 80010010' in rc.ERR[0], rc.ERR
rc.ERR.clear()
rc.branch_targets(bytes(data), [(0x810, 8, 'EXE_PATCH')], [])
rc.branch_targets(bytes(data), [(0x800, 4, 'EXE_PATCH'), (0x80C, 8, 'EXE_PATCH')], [])   # the branch is rewritten
assert not rc.ERR, rc.ERR

import font  # noqa: E402
font.ORIG, font.WRITES = bytes(4), []
buf = bytearray(4)
font.put(buf, 0, b'\1\2', 'x', expect=b'\0\0')
assert buf == b'\1\2\0\0' and font.WRITES == ['0 0000 0102 x']
try:
    font.put(buf, 2, b'\1', 'x', expect=b'\7')
    raise SystemExit('put accepted bytes the original does not hold')
except AssertionError:
    pass
print('ok')
