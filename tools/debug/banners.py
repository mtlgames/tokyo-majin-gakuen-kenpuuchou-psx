"""All 40 battle-start banners (SYSTEM.ARC sweep 1530-1569) seen in game: battle 1 from a formation state with
tools/debug/banner.lua setting the banner number at load.

    python -X utf8 tools/debug/banners.py [--cue build/tmgk-en-disc1.cue] [--only 0,5] [-j 4]
-> work/qa/banners/NN/f003000.png and work/qa/banners/sheet_K.png (both plaques of each banner, 2x, labelled).
State: work/states/01_formation-fresh.sstate (make it on the build with fresh_formation.py after EXE changes).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip())
OUT = ROOT / 'work/qa/banners'
ROUTE_STR = (  # formation -> battle 1 start (banner up at ~f2900-3050)
'30 -;20 start;60 -;20 circle;60 -;20 circle;60 -;20 cross;60 -;10 right;15 -;10 right;30 -;20 circle;'
             '90 -;30 circle;180 -;10 down;15 -;10 down;15 -;10 down;15 -;10 down;30 -;20 circle;600 -;600 -;'
             '20 circle;400 -;1000 -')
SHOT = 3000
PLAQUES = [(6, 46, 76, 180), (238, 14, 76, 180)]   # left place / right goal on screen (x, y, w, h)


def run(n, cue):
    d = OUT / f'{n:02d}'
    cmd = [sys.executable, '-X', 'utf8', str(SKILL / 'scripts/emu.py'), cue, '--debugger', '--out', str(d),
           '--route-str', ROUTE_STR, '--state-in', str(ROOT / 'work/states/01_formation-fresh.sstate'),
           '--shots', str(SHOT), '--frames', str(SHOT + 100), '--script', str(ROOT / 'tools/debug/banner.lua'),
           '--var', f'BANNER={n}']
    r = subprocess.run(cmd, capture_output=True, text=True)
    return n, r.returncode, d / f'f{SHOT:06d}.png'


def sheet(shots, per=10):
    cw, ch = 2 * (76 + 76 + 4), 2 * 180 + 16
    for k in range(0, len(shots), per):
        part = shots[k:k + per]
        im = Image.new('RGB', (cw * 5, ch * ((len(part) + 4) // 5)), 'black')
        dr = ImageDraw.Draw(im)
        for i, (n, png) in enumerate(part):
            x, y = (i % 5) * cw, (i // 5) * ch
            src = Image.open(png).convert('RGB')
            for j, (px, py, w, h) in enumerate(PLAQUES):
                im.paste(src.crop((px, py, px + w, py + h)).resize((2 * w, 2 * h), Image.NEAREST),
                         (x + j * 2 * (w + 2), y + 16))
            dr.text((x + 4, y + 2), f'banner {n} (sweep {1530 + n})', fill='white')
        im.save(OUT / f'sheet_{k // per}.png')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cue', default=str(ROOT / 'build/tmgk-en-disc1.cue'))
    ap.add_argument('--only')
    ap.add_argument('-j', type=int, default=4)
    a = ap.parse_args()
    ns = [int(x) for x in a.only.split(',')] if a.only else list(range(40))
    with ThreadPoolExecutor(a.j) as ex:
        res = sorted(ex.map(lambda n: run(n, a.cue), ns))
    bad = [n for n, rc, png in res if rc or not png.exists()]
    sheet([(n, png) for n, rc, png in res if png.exists()])
    print(f'{len(res) - len(bad)}/{len(res)} shot; failed: {bad or "none"}; sheets in {OUT}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
