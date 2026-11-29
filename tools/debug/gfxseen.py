"""Which redrawn pictures (script/bgtext.json screens) a warp run actually showed, found by matching frames.

    python -X utf8 tools/debug/gfxseen.py RUNDIR.. [--keys PREFIX] [--out work/qa/gfx/seen.tsv]

RUNDIR = a warp/emu.py shot dir (f<frame>.png, best with --every 20). Each picture whose ARC is that dir's scene
(05_1 -> */S05_1.ARC; --keys: by key prefix instead) is compared with every frame, both shrunk to 64x48 grey: a frame
shows the English picture when its distance to the English image is small (< MAX) and clearly below its distance
to the original (Japanese) one. Appends/updates one row per picture: key, frame png, d_en, d_jp, verdict
(en / JP / unseen), and writes a frame | reference pair per seen picture to work/qa/gfx/pairs/ for the zoomed look.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import bgtext  # noqa: E402
import tim  # noqa: E402

MAX = 40          # mean RGB difference (0-255) over the text pixels at 160x120 that still counts as shown
SIZE = (160, 120)


def small(img):
    if img.mode == 'RGBA':                    # a 320x224 picture sits 8 px down on the 320x240 screen
        bg = Image.new('RGB', (img.width, img.height + 16))
        bg.paste(img, (0, 8), mask=img.split()[3])
        img = bg
    return img.convert('RGB').resize(SIZE, Image.BILINEAR)


def dist(a, b, mask):
    """Mean RGB difference inside mask; 255 when the mask is empty."""
    if not mask.getbbox():
        return 255.0
    return sum(ImageStat.Stat(ImageChops.difference(a, b), mask).mean) / 3


def opaque(img):
    """Where the picture has its own pixels (colour 0 is transparent: chapter cards are overlays on a scene)."""
    bg = Image.new('L', (img.width, img.height + 16))
    bg.paste(img.split()[3], (0, 8))
    return bg.resize(SIZE, Image.BILINEAR).point(lambda v: 255 if v > 0 else 0)


def only(a, b, own):
    """Pixels where picture a differs from b and has its own pixels: a's text."""
    return ImageChops.multiply(ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 24 else 0), own)


def refs(scene=None, prefix=None):
    spec = json.loads(bgtext.SPEC.read_text('utf-8'))
    for item in spec['screens']:
        key = item['tim']
        if prefix is not None and not key.startswith(prefix):
            continue
        if prefix is None and Path(key.split('@')[0]).stem != 'S' + scene:
            continue
        t, new = bgtext.redraw(item, spec)
        yield key, tim.image(t), tim.image(dict(t, pix=new))


def match(run, prefix=None):
    frames = sorted(run.glob('f*.png'))
    shots = [(f, small(Image.open(f))) for f in frames]
    for key, jp, en in refs(run.name, prefix):
        sj, se = small(jp), small(en)
        oe, oj = opaque(en), opaque(jp)
        me, mj = only(se, sj, oe), only(sj, se, oj)
        be, bj = ImageChops.subtract(oe, me), ImageChops.subtract(oj, mj)   # the picture's own non-text pixels

        def score(s, ref, other, m, b):
            # near the picture on its text pixels (and its own background), far from what lies there without it
            d = max(dist(s, ref, m), dist(s, ref, b) if b.getbbox() else 0)
            return d, dist(s, other, m)
        best = min((score(s, se, sj, me, be) + (f,) for f, s in shots), default=None)
        if best is None:
            yield key, '', '', '', 'unseen', en
            continue
        de, dj, f = best
        verdict = 'en' if de < MAX and de < 0.5 * dj else 'unseen'
        dj2, dn2, f2 = min(score(s, sj, se, mj, bj) + (f,) for f, s in shots)
        if dj2 < MAX and dj2 < 0.5 * dn2:
            verdict, f, de, dj = 'JP', f2, dn2, dj2   # the original text is on screen somewhere
        yield key, f, round(de, 1), round(dj, 1), verdict, en


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('runs', nargs='+')
    ap.add_argument('--keys', help="match pictures whose key starts with this (e.g. SYSTEM.ARC; '' = all) "
                                   "instead of the run dir's scene ARC")
    ap.add_argument('--out', default='work/qa/gfx/seen.tsv')
    a = ap.parse_args()
    out = Path(a.out)
    rows = {}
    if out.is_file():
        rows = {r[0]: r for r in csv.reader(out.open(encoding='utf-8'), delimiter='\t')}
    pairs = out.parent / 'pairs'
    pairs.mkdir(parents=True, exist_ok=True)
    for run in map(Path, a.runs):
        for key, f, de, dj, verdict, en in match(run, a.keys):
            old = rows.get(key)
            if old and old[4] == 'en' and verdict != 'en':
                continue                      # keep an earlier sighting
            rows[key] = [key, str(f), str(de), str(dj), verdict]
            print(*rows[key], sep='\t')
            if f:                             # unseen too: the best guess shows why
                shot = Image.open(f).convert('RGB')
                ref = en.convert('RGB')
                h = max(shot.height, ref.height)
                pair = Image.new('RGB', (shot.width + ref.width + 4, h), (255, 0, 255))
                pair.paste(shot, (0, 0))
                pair.paste(ref, (shot.width + 4, 0))
                pair.resize((pair.width * 2, pair.height * 2), Image.NEAREST).save(
                    pairs / (key.replace('/', '_').replace('@', '_') + '.png'))
    with out.open('w', encoding='utf-8', newline='') as fh:
        csv.writer(fh, delimiter='\t', lineterminator='\n').writerows(sorted(rows.values()))
    n = sum(r[4] == 'en' for r in rows.values())
    print(f'{n}/{len(rows)} seen in English -> {out}')


if __name__ == '__main__':
    main()
