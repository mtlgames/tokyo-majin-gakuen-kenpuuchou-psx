"""Readable previews of the JPEG guide scans (sheet.py accepts PNG only)."""
from pathlib import Path
import argparse
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('names', nargs='+')
    p.add_argument('--width', type=int, default=900)
    p.add_argument('--grid', action='store_true')
    a = p.parse_args()
    dest = ROOT / 'work/ref/guide-layout/previews'
    dest.mkdir(parents=True, exist_ok=True)
    for name in a.names:
        path = Path(name)
        if not path.exists():
            path = next((ROOT / 'work/ref/perfect-guide-hires').glob(name + '*'))
        im = Image.open(path).convert('RGB')
        im = ImageOps.contain(im, (a.width, 2000))
        if a.grid:
            d = ImageDraw.Draw(im)
            for x in range(0, im.width, 100):
                d.line((x, 0, x, im.height), fill='#00bfff', width=1)
                d.text((x+2, 15), str(x), fill='blue', stroke_width=1, stroke_fill='white')
            for y in range(0, im.height, 100):
                d.line((0, y, im.width, y), fill='#00bfff', width=1)
                d.text((2, y+2), str(y), fill='blue', stroke_width=1, stroke_fill='white')
        out = dest / (path.stem + ('-grid' if a.grid else '') + '.png')
        im.save(out)
        print(out)

if __name__ == '__main__':
    main()
