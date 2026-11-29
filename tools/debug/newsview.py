"""All 15 school-newspaper issues (N_SYS, D18) seen in the game's viewer: tools/debug/mode.lua MODE=8 opens the
newspaper club room from a formation state, tools/debug/news.lua swaps issue 1 for issue n at load.

    python -X utf8 tools/debug/newsview.py [--cue build/tmgk-en-disc1.cue] [--only 1,5] [-j 4]
-> work/qa/newsview/NN/f*.png (top, down x2, right, back up) and work/qa/newsview/sheet_K.png.
State: work/states/01_formation-fresh.sstate (made on the build).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip())
OUT = ROOT / 'work/qa/newsview'
# club room menu: Newspaper, issue list (cursor on 1), open; then pan: hold down, down, right, up
ROUTE = '1500 -;6 circle;300 -;6 circle;300 -;6 circle;900 -;120 down;60 -;120 down;60 -;120 right;60 -;240 up;60 -'
SHOTS = [2700, 2880, 3060, 3240, 3480]


def run(n, cue):
    d = OUT / f'{n:02d}'
    cmd = [sys.executable, '-X', 'utf8', str(SKILL / 'scripts/emu.py'), cue, '--debugger', '--out', str(d),
           '--route-str', ROUTE, '--state-in', str(ROOT / 'work/states/01_formation-fresh.sstate'),
           '--shots', ','.join(map(str, SHOTS)), '--script', str(ROOT / 'tools/debug/mode.lua'), '--var', 'MODE=8',
           '--script', str(ROOT / 'tools/debug/news.lua'), '--var', f'ISSUE={n}']
    r = subprocess.run(cmd, capture_output=True, text=True)
    return n, r.returncode, [d / f'f{s:06d}.png' for s in SHOTS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cue', default=str(ROOT / 'build/tmgk-en-disc1.cue'))
    ap.add_argument('--only')
    ap.add_argument('-j', type=int, default=4)
    a = ap.parse_args()
    ns = [int(x) for x in a.only.split(',')] if a.only else list(range(1, 16))
    with ThreadPoolExecutor(a.j) as ex:
        res = sorted(ex.map(lambda n: run(n, a.cue), ns))
    bad = [n for n, rc, pngs in res if rc or not all(p.exists() for p in pngs)]
    for k in range(0, len(res), 3):                      # 3 issues per sheet, one row of 5 shots each
        part = [r for r in res[k:k + 3] if r[0] not in bad]
        im = Image.new('RGB', (5 * 320, len(part) * 256), 'black')
        dr = ImageDraw.Draw(im)
        for i, (n, _, pngs) in enumerate(part):
            for j, p in enumerate(pngs):
                im.paste(Image.open(p).convert('RGB'), (j * 320, i * 256 + 16))
            dr.text((4, i * 256 + 2), f'issue {n}', fill='white')
        im.save(OUT / f'sheet_{k // 3}.png')
    print(f'{len(res) - len(bad)}/{len(res)} issues shot; failed: {bad or "none"}; sheets in {OUT}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
