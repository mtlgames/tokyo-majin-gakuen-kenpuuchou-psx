"""School newspaper drafting aid (D18; format in script/news/template.json). Output PNGs in work/gfx/news/.

    news.py page N [x y w h zoom]   original page with a 10 px grid (page coords), or a zoomed region of it
    news.py restack N x0 y0 x1 y1   vertical text block -> rows: column k (right to left) on row k, upright
    news.py preview N [DRAFT]       fit report + original | English with a grid (DRAFT: a file instead of NN.json)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bgtext  # noqa: E402

OUT = Path('work/gfx/news')
INDEX = {int(r.split('\t')[0]): r.split('\t') for r in Path('work/gfx/sweep/index.tsv').read_text('utf8').splitlines()
         if r[:1].isdigit()}


def keys(n):
    return [INDEX[k][1].split('/DATA/')[1] + '@' + INDEX[k][2] for k in range(1313 + 3 * (n - 1), 1316 + 3 * (n - 1))]


def page(n, pix=None):
    """The page as one RGB image; pix: new pixel bytes per TIM (preview)."""
    ims = []
    for k, key in enumerate(keys(n)):
        t = bgtext.find(key)
        ims.append(bgtext.tim.image(dict(t, pix=pix[k]) if pix else t).convert('RGB'))
    out = Image.new('RGB', (480, sum(i.height for i in ims)))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height
    return out


def grid(im, x0=0, y0=0, z=2):
    im = im.resize((im.width * z, im.height * z), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for gx in range((x0 + 9) // 10 * 10, x0 + im.width // z, 10):
        d.line(((gx - x0) * z, 0, (gx - x0) * z, im.height), fill=(255, 0, 0) if gx % 50 == 0 else (0, 200, 255))
        if gx % 50 == 0:
            d.text(((gx - x0) * z + 2, 2), str(gx), fill=(255, 0, 0))
    for gy in range((y0 + 9) // 10 * 10, y0 + im.height // z, 10):
        d.line((0, (gy - y0) * z, im.width, (gy - y0) * z), fill=(255, 0, 0) if gy % 50 == 0 else (0, 200, 255))
        if gy % 50 == 0:
            d.text((2, (gy - y0) * z + 2), str(gy), fill=(255, 0, 0))
    return im


def restack(n, x0, y0, x1, y1):
    """Columns found by ink gaps; rows on the 11 px character grid, phase = the one crossing the least ink."""
    blk = page(n).convert('L').crop((x0, y0, x1 + 1, y1 + 1))
    w, h = blk.size
    p = blk.load()
    dark = [[p[x, y] < 110 for x in range(w)] for y in range(h)]
    cols, s = [], None
    for x in range(w + 1):
        ink = x < w and any(dark[y][x] for y in range(h))
        if ink and s is None:
            s = x
        if not ink and s is not None:
            if cols and s - cols[-1][1] <= 2 and x - 1 - cols[-1][0] < 12:     # a gap inside one character
                cols[-1] = (cols[-1][0], x - 1)
            else:
                cols.append((s, x - 1))
            s = None
    cols = cols[::-1]
    prof = [sum(r) for r in dark]
    ph = (min(range(11), key=lambda s: sum(prof[y] for y in range(s, h, 11))) + 1) % 11
    rows = [(y, y + 10) for y in range(ph - 11 if ph > 3 else ph, h - 4, 11)]
    cw = max(b - a + 1 for a, b in cols) + 3
    out = Image.new('L', (40 + cw * len(rows), 16 * len(cols)), 255)
    d = ImageDraw.Draw(out)
    for k, (a, b) in enumerate(cols):
        d.text((0, 16 * k + 2), str(k + 1), fill=0)
        for j, (r0, r1) in enumerate(rows):
            out.paste(blk.crop((a, r0, b + 1, r1 + 1)), (40 + j * cw, 16 * k + 1))
    return out.resize((out.width * 3, out.height * 3), Image.LANCZOS)


def fit(blocks):
    """Body blocks whose English doesn't fit: (en, lines, room, words too wide)."""
    bad = []
    for b in blocks:
        if 'size' in b or not b['en']:
            continue
        x0, y0, x1, y1 = b['box']
        if b.get('border'):
            x0, y0, x1, y1 = x0 + 2, y0 + 2, x1 - 2, y1 - 1
        f = bgtext._font(b.get('font', bgtext.NARROW if 'px' in b else bgtext.NARROW_REG), b.get('px', 11))
        lines = [ln for p in b['en'].split('\n') for ln in bgtext.wrap(p, f, x1 - x0 + 1)]
        room = (y1 - y0 + 2) // b.get('lh', b.get('px', 11))
        wide = [ln for ln in lines if f.getlength(ln) > x1 - x0 + 1]
        if len(lines) > room or wide:
            bad.append((b['en'][:40], len(lines), room, wide))
    return bad


def main():
    cmd, n, *rest = sys.argv[1:]
    n = int(n)
    OUT.mkdir(parents=True, exist_ok=True)
    if cmd == 'page':
        im = page(n)
        if rest:
            x, y, w, h, z = map(int, rest)
            im = grid(im.crop((x, y, x + w, y + h)), x, y, z)
        else:
            im = grid(im)
        im.save(OUT / f'{n:02}_page.png')
        print(OUT / f'{n:02}_page.png')
    elif cmd == 'restack':
        restack(n, *map(int, rest)).save(OUT / f'{n:02}_restack.png')
        print(OUT / f'{n:02}_restack.png')
    elif cmd == 'preview':
        blocks = bgtext.news_blocks(n, rest[0] if rest else None)
        bad = fit(blocks)
        for b in bad:
            print('OVER: %r %d lines, room %d, too wide %s' % b)
        if bad:
            sys.exit(1)
        spec = {'screens': []}
        pix = [bgtext.redraw(s, spec)[1] for s in bgtext.news(blocks, keys(n), f'真神新聞 {n}')]
        both = Image.new('RGB', (960, 712))
        both.paste(page(n), (0, 0))
        both.paste(page(n, pix), (480, 0))
        both.save(OUT / f'{n:02}_both.png')
        grid(page(n, pix), 0, 0, 2).save(OUT / f'{n:02}_en.png')
        print('fit ok;', OUT / f'{n:02}_both.png', OUT / f'{n:02}_en.png (2x, grid)')


if __name__ == '__main__':
    main()
