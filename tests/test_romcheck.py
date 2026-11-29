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
print('ok')
