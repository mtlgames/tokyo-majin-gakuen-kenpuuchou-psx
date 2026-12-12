"""English in full-screen pictures: chapter title cards and transition screens (dates, times, whispers, poems, the
opening feng-shui narration, end cards). Text: script/bgtext.json, wording shared with the NDS repo (D14).

Each picture is an 8bpp TIM (320x224, colour 0x0000 = transparent) inside a scenario ARC, keyed
"DIR/FILE.ARC@offset" (offset in the original file). The Japanese is wiped and English drawn with a TrueType font
from font/, anti-aliased against black and mapped to the nearest colour of the TIM's own CLUT, so palettes and
sizes stay as they were. The build replaces each TIM's pixels wherever the same pixels occur (copies).

    python -X utf8 tools/bgtext.py [OUT_DIR]   -> before/after PNG sheets for review (default work/gfx/bgtext)
"""
import json
import random
import re
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tim  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / 'script' / 'bgtext.json'
FONTS = ROOT / 'font'
SCALE = 1.15            # NDS sizes are for a 256 px screen; the PS1 one is 320


def _font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def find(key):
    """'A1/S01_1.ARC@0x1000' -> the TIM dict from whichever disc holds it."""
    path, off = key.split('@')
    for d in (1, 2):
        f = ROOT / f'work/disc{d}/tree/DATA' / path
        if f.is_file():
            t = tim.parse(f.read_bytes(), int(off, 16))
            assert t and t['bpp'] in (4, 8), key
            return t
    raise FileNotFoundError(key)


def as8(t):
    """A 4bpp TIM as an 8bpp one (a pixel per byte, first 16 colours) so every path below works on it."""
    c = t['clut']
    pix = bytes(v for b in t['pix'] for v in (b & 15, b >> 4))
    return dict(t, w=t['w'] * 2, pix=pix, clut=(c[0], c[1], 16, *c[3:]))


def pack4(px):
    return bytes(a | b << 4 for a, b in zip(px[::2], px[1::2]))


def palette(t):
    raw = struct.unpack_from(f'<{t["clut"][2]}H', t['clut'][4])
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in raw], raw


def background(t):
    """(the picture's background index = its most common one, every index that draws nothing or the background)."""
    _, raw = palette(t)
    bg = max(set(t['pix']), key=t['pix'].count)
    return bg, {i for i, c in enumerate(raw) if c == raw[bg] or c == 0}


def text_mask(t):
    """1 where the picture has ink, 0 on its background: input for bands()."""
    _, empty = background(t)
    return bytes(0 if v in empty else 1 for v in t['pix'])


def nearest(cols, rgb, allowed):
    return min(allowed, key=lambda i: sum((a - b) ** 2 for a, b in zip(cols[i], rgb)))


def ink_of(cols, px, w, skip=(0,)):
    """Brightest frequent colour of the Japanese text."""
    count = {}
    for i in px:
        if i not in skip:
            count[i] = count.get(i, 0) + 1
    lum = {i: sum(cols[i]) for i in count}
    top = max(lum.values())
    return max((i for i in lum if lum[i] >= top * 0.8), key=lambda i: count[i])


def bands(px, w, h):
    """(first row, last row) runs of rows holding any non-transparent pixel."""
    rows = [y for y in range(h) if any(px[y * w:(y + 1) * w])]
    out, start = [], rows[0] if rows else 0
    for a, b in zip(rows, rows[1:] + [None]):
        if b != a + 1:
            out.append((start, a))
            start = b
    return out


def layout(lines, font_name, size, width):
    """Shrink the font until every line fits width; returns the font and line height."""
    while True:
        f = _font(font_name, size)
        if all(f.getlength(t) <= width for t in lines) or size <= 8:
            asc, desc = f.getmetrics()
            return f, asc + desc
        size -= 1


def render(lines, fonts, box, size, top=None, gap=0):
    """Greyscale mask of size with lines centred inside box. fonts: one (font, line height) per line."""
    x0, y0, x1, y1 = box
    mask = Image.new('L', size, 0)
    d = ImageDraw.Draw(mask)
    total = sum(lh for _, lh in fonts) + gap * (len(lines) - 1)
    y = top if top is not None else (y0 + y1 + 1 - total) // 2
    for t, (f, lh) in zip(lines, fonts):
        x = x0 + (x1 - x0 + 1 - f.getlength(t)) / 2
        # a run of dashes is one solid rule (the fonts leave gaps between em dashes)
        for k, part in enumerate(t.split('—')):
            if k:
                dw = f.getlength('—')
                bb = f.getbbox('x')
                mid = y + bb[1] + (bb[3] - bb[1]) // 2
                d.line((round(x), mid, round(x + dw), mid), fill=255, width=max(2, f.size // 10))
                x += dw
            d.text((round(x), y), part, font=f, fill=255)
            x += f.getlength(part)
        y += lh + gap
    return mask


def paint(cols, px, mask, ink, allowed, edge_from=0, over=False):
    """Mask alpha blends ink over black (over: over the pixel already there); each pixel takes the nearest allowed
    palette colour."""
    cache = {}
    for i, a in enumerate(mask.tobytes()):
        if a <= edge_from:
            continue
        rgb = tuple((c * a + (b * (255 - a) if over else 0)) // 255 for c, b in zip(ink, cols[px[i]]))
        if rgb not in cache:
            cache[rgb] = nearest(cols, rgb, allowed)
        px[i] = cache[rgb]


# Colour tests for the letters a box's inpaint removes. 'red': pure red letters (+ the black shadow touching them,
# text_pixels) on the disc-swap prompts; 'bright': help-page greys, faint edges ~(80, 60, 60), over dark red or brown
# art (blue low); 'light': grey letters on a mid red plaque (189, 74, 74); 'reddish': red brush kanji with their dark
# red edges on grey art; 'white': white letters on bright art (the seal on the disc screens); 'dark': newspaper print;
# 'chalk': any chalk colour on the dark blackboard.
TEXT = {'red': lambda r, g, b: r >= 150 and g <= 70 and b <= 70, 'bright': lambda r, g, b: g >= 45 <= b,
        'light': lambda r, g, b: g >= 100 <= b, 'reddish': lambda r, g, b: r - max(g, b) >= 30,
        'brush': lambda r, g, b: r - max(g, b) >= 50,
        'white': lambda *c: min(c) >= 170, 'dark': lambda *c: max(c) <= 150, 'chalk': lambda *c: sum(c) >= 180}


def text_pixels(cols, px, w, box, kind):
    """The (x, y) in box whose colour passes TEXT[kind]."""
    x0, y0, x1, y1 = box
    test = TEXT[kind]
    ink = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if test(*cols[px[y * w + x]])}
    if kind == 'brush':     # outlined brush kanji (detour plaques): the red, its blended edge and the dark outline
        return {(x + dx, y + dy) for x, y in ink for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)
                if x0 <= x + dx <= x1 and y0 <= y + dy <= y1}
    if kind != 'red':
        return ink
    return ink | {(x + dx, y + dy) for x, y in ink for dx in (0, 1, 2) for dy in (0, 1, 2)
                  if x + dx <= x1 and y + dy <= y1 and sum(cols[px[(y + dy) * w + x + dx]]) <= 40}


_glyphs = {}


def _glyph(f, ch):
    """(1-bit glyph image cropped to its ink, its y offset) for ch at f, drawn unsmoothed."""
    key = (f.path, f.size, ch)
    if key not in _glyphs:
        im = Image.new('L', (f.size * 3, f.size * 3), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = '1'
        d.text((f.size, 0), ch, font=f, fill=255)
        bb = im.getbbox()
        _glyphs[key] = (im.crop(bb), bb[1]) if bb else (None, 0)
    return _glyphs[key]


def vwf(f, text):
    """[(x, char)] and total width: each letter's ink, then 1 px, a space 3 px. The font's own advances, hinted
    to whole pixels at 11 px, glue some pairs together and leave gaps in others (T h, AT K)."""
    x, out = 0, []
    for ch in text:
        g, _ = _glyph(f, ch)
        if g is None:
            x += 3
            continue
        out.append((x, ch))
        x += g.width + 1
    return out, max(0, x - 1)


def small(lines, box, size, font, lh, align='l', px=11, even=False):
    """Small text (help pages) unsmoothed, a fixed line pitch, top line's caps from the box top: smoothing turns
    11 px letters to mush once mapped to the palette. even: letters set by vwf() (wider: room permitting)."""
    f = _font(font, px)
    x0, y0, x1, y1 = box
    mask = Image.new('L', size, 0)
    d = ImageDraw.Draw(mask)
    d.fontmode = '1'
    cap = _glyph(f, 'H')[1]
    for k, text in enumerate(lines):
        placed, width = vwf(f, text) if even else (None, f.getlength(text))
        assert width <= x1 - x0 + 1, (text, width)
        x = round({'l': x0, 'c': x0 + (x1 - x0 + 1 - width) / 2, 'r': x1 + 1 - width}[align])
        if not even:
            d.text((x, y0 + k * lh - f.getbbox('H')[1]), text, font=f, fill=255)
        for dx, ch in placed or ():
            g, top = _glyph(f, ch)
            mask.paste(255, (x + dx, y0 + k * lh + top - cap), g)
    return mask


def inpaint(px, w, h, gone, bad=frozenset()):
    """Each pixel of gone (grown by 1) copies a random kept pixel near it, never a palette index in bad (frames,
    letters): keeps the art's grain, where a mean flattens noisy art into blobs and copying the nearest pixel
    smears streaks."""
    gone = {(x + dx, y + dy) for x, y in gone for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            if 0 <= x + dx < w and 0 <= y + dy < h}
    src, rnd = bytes(px), random.Random(0)
    for x, y in sorted(gone, key=lambda p: (p[1], p[0])):
        for r in (2, 4, 7, 12, 20):
            near = [v * w + u for v in range(max(0, y - r), min(h, y + r + 1))
                    for u in range(max(0, x - r), min(w, x + r + 1))
                    if (u, v) not in gone and src[v * w + u] not in bad]
            if len(near) >= 6:
                px[y * w + x] = src[rnd.choice(near)]
                break


def redraw(item, spec):
    """item from spec['screens'] -> (original TIM, new pixel bytes)."""
    if 'banner' in item:
        return banner(item, spec)
    if 'portrait' in item:
        return portrait(item, spec)
    if 'photo' in item:
        return photo(item, spec)
    if 'ransom' in item:
        return ransom(item, spec)
    orig = t = find(item['tim'])
    if t['bpp'] == 4:
        t = as8(t)
    w, h = t['w'] * 2, t['h']
    cols, raw = palette(t)
    px = bytearray(t['pix'])
    clear, empty = background(t)
    opaque = [i for i in range(len(cols)) if i not in empty]
    ink = cols[ink_of(cols, px, w, skip=empty)]
    rows = bands(text_mask(t), w, h)
    px[:] = bytes([clear]) * len(px)
    mask = Image.new('L', (w, h), 0)
    if 'boxes' in item:         # text beside a picture (credits, end cards): wipe and redraw only inside each box
        px[:] = t['pix']
        # every wipe before any drawing, one inpaint for all boxes: it must sample neither new letters nor old ones
        # in a neighbouring box
        # erase: whole rects (icons that move, decorations) filled from the art too
        # one pass per letter colour, never copying that colour (kanji just outside a box, white frames) into a hole
        erase = {(x, y) for x0, y0, x1, y1 in item.get('erase', ()) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}

        def within(b, pts):     # within: polygon the letters lie in (a tilted card: the box corners are table)
            if 'within' not in b:
                return pts
            m = Image.new('1', (w, h))
            ImageDraw.Draw(m).polygon([tuple(p) for p in b['within']], fill=1)
            return {p for p in pts if m.getpixel(p)}
        for kind in sorted({b.get('inpaint') for b in item['boxes']} - {None}):
            inpaint(px, w, h, {p for b in item['boxes'] if b.get('inpaint') == kind
                               for p in within(b, text_pixels(cols, px, w, b['box'], kind))} | erase,
                    {i for i, c in enumerate(cols) if TEXT[kind](*c)})
            erase = set()
        for sx, sy, cw, ch, dx, dy in item.get('copies', ()):   # icons re-laid beside their English names
            for y in range(ch):
                px[(dy + y) * w + dx:(dy + y) * w + dx + cw] = t['pix'][(sy + y) * w + sx:(sy + y) * w + sx + cw]
        for b in item['boxes']:
            x0, y0, x1, y1 = b['box']
            if not b.get('inpaint'):    # fill: a flat colour (newspaper bubbles, headline bars), else the background
                c = nearest(cols, b['fill'], opaque) if 'fill' in b else clear
                for y in range(y0, y1 + 1):
                    px[y * w + x0:y * w + x1 + 1] = bytes([c]) * (x1 - x0 + 1)
            if 'border' in b:           # 1 px dark frame: speech bubbles widened over the art; rect may run past the TIM
                dark = min(opaque, key=lambda i: sum(cols[i]))
                bx0, by0, bx1, by1 = b['border']
                for y in range(max(by0, 0), min(by1, h - 1) + 1):
                    for x in ((bx0, bx1) if by0 < y < by1 else range(bx0, bx1 + 1)):
                        px[y * w + x] = dark
        for b in item['boxes']:
            x0, y0, x1, y1 = b['box']
            ink = cols[ink_of(cols, [t['pix'][y * w + x] for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)],
                              w, skip=empty)]
            # text_box: where the text is laid out, when it runs on into the next TIM (default: box)
            if 'lh' in b:
                mask = small(b['lines'], b.get('text_box', b['box']), (w, h), b['font'], b['lh'], b.get('align', 'l'),
                             b.get('px', 11), b.get('vwf', item.get('vwf', False)))
                mask.paste(0, (0, 0, w, y0))        # clip to the box: the rest belongs to the TIM above / below
                mask.paste(0, (0, y1 + 1, w, h))
            else:
                tb = b.get('text_box', b['box'])
                f, lh = layout(b['lines'], b.get('font', 'texgyrepagella-bold.otf'), b.get('size', 16), tb[2] - tb[0] + 1)
                if 'angle' in b:    # degrees anticlockwise about the text box centre (print on a tilted card):
                    S = 4           # drawn 4x, turned, then shrunk, so the slanted strokes stay smooth and whole
                    f4 = _font(b.get('font', 'texgyrepagella-bold.otf'), f.size * S)
                    mask = render(b['lines'], [(f4, lh * S)] * len(b['lines']), [v * S for v in tb], (w * S, h * S),
                                  gap=b.get('gap', 0) * S)
                    mask = mask.rotate(b['angle'], Image.BICUBIC,
                                       center=((tb[0] + tb[2] + 1) * S / 2, (tb[1] + tb[3] + 1) * S / 2))
                    mask = mask.resize((w, h), Image.BOX)
                else:
                    mask = render(b['lines'], [(f, lh)] * len(b['lines']), tb, (w, h), gap=b.get('gap', 0))
            if 'within' in b:   # text running under a photo lying on the paper stops at its edge
                m = Image.new('L', (w, h))
                ImageDraw.Draw(m).polygon([tuple(p) for p in b['within']], fill=255)
                mask = Image.composite(mask, Image.new('L', (w, h)), m)
            ink = tuple(b.get('ink', ink))
            if b.get('outline') or b.get('shadow'):     # a dark outline (sprite labels) or drop shadow, as the Japanese
                dark = min(opaque, key=lambda i: sum(cols[i]))
                edge = mask.point(lambda a: 255 if a >= 40 else 0)
                edge = edge.transform(edge.size, Image.AFFINE, (1, 0, -1, 0, 1, -1)) if b.get('shadow') \
                    else edge.filter(ImageFilter.MaxFilter(3))
                for i, a in enumerate(edge.tobytes()):
                    if a:
                        px[i] = dark
            paint(cols, px, mask, ink, [clear] + opaque, edge_from=39 if b.get('outline') or b.get('shadow') else 0,
                  over='angle' in b)
    elif 'card' in item:
        c, style = spec['cards'][item['card']], spec['card_style']
        # 第壱話 over the title, no furigana: the romaji reading goes in the gap between them when it fits
        head, title = rows[0], (rows[1][0], rows[-1][1])
        reading = (head[1] + 2, title[0] - 2) if title[0] - head[1] >= 16 else None
        if reading is None:
            c = dict(c, reading='')
        for text, band, font_name, size in ((c['head'], head, style['head_font'], style['head_size']),
                                             (c.get('reading', ''), reading, style['reading_font'],
                                              style['reading_size']),
                                             (c['title'], title, style['title_font'], style['title_size'])):
            if text:    # 20 px each side: TV overscan ("The Transfer Student" ran to 7 px, playtest 2026-12-11)
                f, lh = layout([text], font_name, round(size * SCALE), w - 40)
                mask.paste(255, mask=render([text], [(f, lh)], (0, band[0], w - 1, band[1]), (w, h)))
        # dark outline, as on the Japanese cards, so the red reads over the art behind
        edge = mask.point(lambda a: 255 if a >= 40 else 0).filter(ImageFilter.MaxFilter(3))
        dark = min(opaque, key=lambda i: sum(cols[i]))
        for i, a in enumerate(edge.tobytes()):
            if a:
                px[i] = dark
        paint(cols, px, mask, ink, opaque, edge_from=39)
    else:
        if 'poem' in item:      # a list joins poems shown on one screen; item keys override the layout
            names = item['poem'] if isinstance(item['poem'], list) else [item['poem']]
            poem = dict(spec['poems'][names[0]], **{k: item[k] for k in ('size', 'gap', 'top', 'lh') if k in item})
            lines, shown = [ln for n in names for ln in spec['poems'][n]['lines']], item['show']
        else:
            poem, lines = item, item['lines']
            shown = len(lines)
        # one font size for the whole block, from the full text, so partial reveals keep line positions
        f, lh = layout(lines, poem.get('font', 'texgyrepagella-bold.otf'), round(poem.get('size', 14) * SCALE),
                       w - 20)
        fl = [(f, round(poem.get('lh', lh) * SCALE) if 'lh' in poem else lh)] * len(lines)
        gap = round(poem.get('gap', 0) * SCALE)
        total = sum(x for _, x in fl) + gap * (len(lines) - 1)
        top = poem.get('top')
        if top is None:     # centred on the Japanese text (whole screen when it fills the height)
            y0, y1 = (rows[0][0], rows[-1][1]) if rows and rows[-1][1] - rows[0][0] < h * 0.6 else (0, h - 1)
            top = (y0 + y1 + 1 - total) // 2
        else:
            top = round(top * SCALE)
        mask = render(lines[:shown], fl[:shown], (0, 0, w - 1, h - 1), (w, h), top=top, gap=gap)
        paint(cols, px, mask, ink, [clear] + opaque)
    return orig, pack4(px) if orig['bpp'] == 4 else bytes(px)


def photo(item, spec):
    """Signs in blurry photos (D20): each box's letters (inpaint kind, else the whole box) filled by diffusion from
    the edge, a smooth fill that matches the blur where random copies look pasted on; the English softened by
    'blur' px. Changed pixels take the nearest palette colour."""
    orig = t = find(item['tim'])
    if t['bpp'] == 4:
        t = as8(t)
    w, h = t['w'] * 2, t['h']
    cols, _ = palette(t)
    _, empty = background(t)
    opaque = [i for i in range(len(cols)) if i not in empty]
    px = bytearray(t['pix'])
    img = Image.new('RGB', (w, h))
    img.putdata([cols[i] for i in px])
    hole, filled = Image.new('L', (w, h), 0), Image.new('L', (w, h), 0)
    for b in item['photo']:
        x0, y0, x1, y1 = b['box']
        m = Image.new('L', (w, h), 0)
        if 'within' in b:
            ImageDraw.Draw(m).polygon([tuple(p) for p in b['within']], fill=255)
        else:
            m.paste(255, (x0, y0, x1 + 1, y1 + 1))
        if 'inpaint' in b:
            ink = text_pixels(cols, px, w, b['box'], b['inpaint'])
            letters = Image.new('L', (w, h), 0)
            letters.putdata([255 if (i % w, i // w) in ink else 0 for i in range(w * h)])
            m = ImageChops.multiply(letters.filter(ImageFilter.MaxFilter(5)), m)
        if 'fill' in b:     # sharp drawn art (compass discs): one flat colour, diffusion would smudge it
            img.paste(tuple(b['fill']), mask=m)
            filled.paste(255, mask=m)
        else:
            if b.get('inpaint') == 'brush':     # wide strokes: the blur alone keeps their red at the centre
                from PIL import ImageStat
                keep = ImageChops.subtract(Image.new('L', (w, h), 0).point(lambda _: 255), m).crop((x0, y0, x1 + 1, y1 + 1))
                img.paste(tuple(round(v) for v in ImageStat.Stat(img.crop((x0, y0, x1 + 1, y1 + 1)), keep).mean),
                          mask=m)
            hole.paste(255, mask=m)
    for _ in range(300):
        img.paste(img.filter(ImageFilter.BoxBlur(1)), mask=hole)
    text = Image.new('L', (w, h), 0)
    for b in item['photo']:
        tb = b.get('text_box', b['box'])
        f, lh = layout(b['lines'], b.get('font', 'Anton-Regular.ttf'), b.get('size', 14), tb[2] - tb[0] + 1)
        mask = render(b['lines'], [(f, lh)] * len(b['lines']), tb, (w, h), gap=b.get('gap', 0))
        if b.get('blur', 0.6):
            mask = mask.filter(ImageFilter.GaussianBlur(b.get('blur', 0.6)))
        img.paste(Image.new('RGB', (w, h), tuple(b['ink'])), mask=mask)
        text.paste(255, mask=mask.point(lambda a: 255 if a else 0))
    changed, cache = ImageChops.lighter(ImageChops.lighter(hole, filled), text).tobytes(), {}
    for i, rgb in enumerate(img.getdata()):
        if changed[i]:
            if rgb not in cache:
                cache[rgb] = nearest(cols, rgb, opaque)
            px[i] = cache[rgb]
    return orig, pack4(px) if orig['bpp'] == 4 else bytes(px)


PLAQUES = ((1, 68), (73, 140))      # battle-start card: left plaque = place, right = victory goal (x ranges)
_plate = None


def plate(spec):
    """The battle cards' bare background (RGB rows): each pixel's most common colour over every card, left plaque;
    the right plaque is the same texture 72 px on."""
    global _plate
    if _plate is None:
        from collections import Counter
        ims = [tim.image(find(i['tim'])).convert('RGB').load() for i in spec['screens'] if 'banner' in i]
        w, h = 144, 176
        _plate = [[Counter(im[x, y] for im in ims).most_common(1)[0][0] for x in range(w)] for y in range(h)]
        for y in range(h):
            for x in range(PLAQUES[1][0], PLAQUES[1][1] + 1):
                _plate[y][x] = _plate[y][x - 72]
    return _plate


def banner(item, spec):
    """Battle-start card: both plaques back to the bare texture, then the English lines (one word or part per line,
    '' = a gap) in a bold narrow face, unsmoothed, coloured down the plaque like the Japanese (red to yellow), with
    a 1 px dark outline. Colours map to the card's own CLUT."""
    t = find(item['tim'])
    w, h = t['w'] * 2, t['h']
    cols, raw = palette(t)
    orig = tim.image(t).convert('RGB').load()
    bare = plate(spec)
    rgb = [[orig[x, y] for x in range(w)] for y in range(h)]
    # the Japanese ink per row: the brightest saturated colours that differ from the bare texture
    ink = {}
    for y in range(h):
        hot = [orig[x, y] for x0, x1 in PLAQUES for x in range(x0, x1 + 1)
               if sum(abs(a - b) for a, b in zip(orig[x, y], bare[y][x])) > 90 and orig[x, y][0] > 150
               and orig[x, y][0] > orig[x, y][2] + 120]
        if hot:
            ink[y] = tuple(sum(c[i] for c in hot) // len(hot) for i in range(3))
    known = sorted(ink)
    for y in range(h):
        if y not in ink:
            ink[y] = ink[min(known, key=lambda k: abs(k - y))]
    b = item['banner']
    for (x0, x1), lines in zip(PLAQUES, (b['left'], b.get('right', spec['banner_right']))):
        for y in range(h):
            for x in range(x0, x1 + 1):
                rgb[y][x] = bare[y][x]
        words = [ln for ln in lines if ln]
        size = 17
        while size > 9 and max(_font('LiberationSansNarrow-Bold.ttf', size).getlength(ln) for ln in words) > x1 - x0 - 3:
            size -= 1
        f = _font('LiberationSansNarrow-Bold.ttf', size)
        lh = size + 1
        total = sum(lh if ln else lh // 2 for ln in lines)
        mask = Image.new('1', (w, h), 0)
        d = ImageDraw.Draw(mask)
        d.fontmode = '1'
        y = max(4, (h - total) // 2)
        for ln in lines:
            if ln:
                d.text((round(x0 + (x1 - x0 + 1 - f.getlength(ln)) / 2), y), ln, font=f, fill=1)
            y += lh if ln else lh // 2
        m = mask.load()
        on = {(x, y) for y in range(h) for x in range(x0, x1 + 1) if m[x, y]}
        for x, y in {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on:
            if x0 <= x <= x1 and 0 <= y < h:
                rgb[y][x] = (16, 8, 0)
        for x, y in on:
            rgb[y][x] = ink[y]
    allowed = [i for i in range(len(cols)) if raw[i] != 0]
    cache, px = {}, bytearray(t['pix'])
    for y in range(h):
        for x in range(w):
            if rgb[y][x] != orig[x, y]:
                c = rgb[y][x]
                if c not in cache:
                    cache[c] = nearest(cols, c, allowed)
                px[y * w + x] = cache[c]
    return t, bytes(px)


def wrap(text, f, width, length=None):
    length = length or f.getlength
    lines = []
    for word in text.split():
        if lines and length(lines[-1] + ' ' + word) <= width:
            lines[-1] += ' ' + word
        else:
            lines.append(word)
    return lines


def portrait(item, spec):
    """Chapter card on a portrait (save/load list, 96 px wide): the white Japanese at the bottom is painted over
    with the average of the art around it, then 'Chapter N' and the title (wrapped) are drawn white, unsmoothed,
    with a 1 px dark outline, bottom-aligned where the Japanese was."""
    t = find(item['tim'])
    w, h = t['w'] * 2, t['h']
    cols, raw = palette(t)
    orig = tim.image(t).convert('RGB').load()
    rgb = [[orig[x, y] for x in range(w)] for y in range(h)]
    white = {(x, y) for y in range(h // 2, h) for x in range(w)
             if min(orig[x, y]) >= 200 and max(orig[x, y]) - min(orig[x, y]) <= 40}
    gone = {(x + dx, y + dy) for x, y in white for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            if 0 <= x + dx < w and 0 <= y + dy < h}
    top = min(y for _, y in gone)
    for x, y in sorted(gone, key=lambda p: (p[1], p[0])):
        for r in (2, 4, 7, 12, 20):
            near = [orig[u, v] for v in range(max(0, y - r), min(h, y + r + 1))
                    for u in range(max(0, x - r), min(w, x + r + 1)) if (u, v) not in gone]
            if len(near) >= 6:
                break
        rgb[y][x] = tuple(sum(c[i] for c in near) // len(near) for i in range(3))
    c = spec['cards'][item['portrait']]
    # Regular weight, 1-bit, each letter placed by its own ink 1 px after the last one's (after the 1 px embolden
    # below), so every stem is 2 px and every gap 1 px: the bold TTF unsmoothed gave uneven stems and glued letters.
    ink = {}

    def glyph(ch, f):       # (ink left offset, ink width incl. embolden)
        if (ch, f) not in ink:
            g = Image.new('1', (40, 40), 0)
            gd = ImageDraw.Draw(g)
            gd.fontmode = '1'
            gd.text((10, 10), ch, font=f, fill=1)
            b = g.getbbox()
            ink[ch, f] = (b[0] - 10, b[2] - b[0] + 1) if b else (0, 2)     # space: 2 px (+ the 1 px gaps)
        return ink[ch, f]

    def adv(ch, f):
        return glyph(ch, f)[1] + 1

    def length(s, f):
        return sum(adv(ch, f) for ch in s) - 1

    def lines(f):       # 'save': the card's own line breaks for this screen
        return c['save'].split('\n') if 'save' in c else wrap(c['title'], f, w - 6, lambda s: length(s, f))

    fh, ft = _font('LiberationSansNarrow-Regular.ttf', 12), _font('LiberationSansNarrow-Regular.ttf', 14)
    title = lines(ft)
    if len(title) > 2 or any(length(ln, ft) > w - 6 for ln in title):
        ft = _font('LiberationSansNarrow-Regular.ttf', 12)
        title = lines(ft)
    assert all(length(ln, ft) <= w - 4 for ln in title), (c['title'], title)
    rows = [(c['head'], fh, 13)] + [(ln, ft, 15) for ln in title]
    y = max(top, h - 4 - sum(lh for _, _, lh in rows))
    mask = Image.new('1', (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.fontmode = '1'
    for text, f, lh in rows:
        x = (w - length(text, f)) // 2
        for ch in text:
            d.text((x - glyph(ch, f)[0], y), ch, font=f, fill=1)
            x += adv(ch, f)
        y += lh
    m = mask.load()
    on = {(x, y) for y in range(h) for x in range(w) if m[x, y]}
    on |= {(x + 1, y) for x, y in on if x + 1 < w}
    for x, y in {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on:
        if 0 <= x < w and 0 <= y < h:
            rgb[y][x] = (24, 16, 8)
    for x, y in on:
        rgb[y][x] = (248, 248, 248)
    allowed = [i for i in range(len(cols)) if raw[i] != 0]
    cache, px = {}, bytearray(t['pix'])
    for y in range(h):
        for x in range(w):
            if rgb[y][x] != orig[x, y]:
                k = rgb[y][x]
                if k not in cache:
                    cache[k] = nearest(cols, k, allowed)
                px[y * w + x] = cache[k]
    return t, bytes(px)


def paper(img):
    """Lit paper under a page that is nearly all text (S07_1 letters), as greys: the light is a high-rank local
    filter of the luminance (letters are always darker than the paper), black patches pulled out over a few passes;
    grain is noise."""
    w, h = img.size
    small = img.convert('L').resize((w // 2, h // 2), Image.BILINEAR)
    for _ in range(3):
        env = small.filter(ImageFilter.RankFilter(15, 15 * 15 * 3 // 4)).filter(ImageFilter.GaussianBlur(4))
        small.putdata([e if v < e - 25 else v for v, e in zip(small.getdata(), env.getdata())])
    env = env.resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
    rnd = random.Random(0)
    return env, [(c, c, c) for v in env.getdata() for c in [max(0, min(255, v + rnd.randint(-6, 6)))]]


RANSOM = {      # style code -> (text colour, patch colour or None); patches are cut-out letters glued on
    '': ((40, 40, 40), None), 'r': ((215, 30, 30), None), 'g': ((30, 140, 40), None), 'b': ((40, 50, 190), None),
    'p': ((140, 40, 150), None), 'B': ((240, 240, 240), (10, 10, 10)), 'K': ((60, 200, 60), (10, 10, 10)),
    'R': ((230, 40, 40), (10, 10, 10)), 'G': ((25, 25, 25), (150, 150, 150)), 'Y': ((30, 30, 30), (240, 235, 190)),
    'W': ((30, 30, 30), (250, 250, 250))}


def ransom(item, spec):
    """A ransom-note collage over regenerated paper: item['ransom'] lines of words flowing left to right; {X:words}
    styles them (RANSOM codes: colour, or a tilted patch in a random font), {rep:WORD} is a block of the word in
    tiny print, as the Japanese pages' 事件事件 grids. Shading follows the paper's light."""
    orig = find(item['tim'])
    assert orig['bpp'] == 8, item['tim']
    w, h = orig['w'] * 2, orig['h']
    cols, raw = palette(orig)
    img = Image.new('RGB', (w, h))
    img.putdata([cols[i] for i in orig['pix']])
    light, grey = paper(img)
    page = Image.new('RGB', (w, h))
    page.putdata(grey)
    layer = Image.new('RGBA', (w, h))
    rnd = random.Random(item['tim'])
    # the game shades the page's bottom ~50 px under the dialogue box: the text must end above y ~175
    size, lh, x0 = item.get('size', 12), item.get('lh', 18), item.get('x', 8)
    body = _font('texgyrepagella-bold.otf', size)
    tiny = _font('LiberationSansNarrow-Regular.ttf', 8)
    x, y = x0, item.get('y', 4)
    for line in item['ransom']:
        # a styled run's trailing punctuation ("{B:word}.") follows it with no space, in body print
        for m in re.finditer(r'\{(\w+):([^}]*)\}([^\s{]*)|\S+', line):
            style, text = (m[1], m[2]) if m[1] is not None else ('', m[0])
            tail = m[3] if m[1] is not None else ''
            if style in ('rep', 'repr'):    # 3 rows of the word in tiny print, repr in red
                row = ' '.join([text] * item.get('rep', 3))
                tile = Image.new('RGBA', (round(tiny.getlength(row)) + 1, 3 * 7 + 2))
                d = ImageDraw.Draw(tile)
                d.fontmode = '1'
                for k in range(3):
                    d.text((0, k * 7 - 1), row, font=tiny, fill=RANSOM['r' if style == 'repr' else ''][0])
            elif RANSOM[style][1] is None:
                tile = Image.new('RGBA', (round(body.getlength(text)) + 1, lh))
                ImageDraw.Draw(tile).text((0, lh // 2), text, font=body, fill=RANSOM[style][0], anchor='lm')
            else:
                f = _font(rnd.choice(['Anton-Regular.ttf', 'texgyrepagella-bold.otf', 'LiberationSansNarrow-Bold.ttf']),
                          size + rnd.choice((2, 4, 6)))
                tw, (a, b) = round(f.getlength(text)), (f.getbbox('Hg')[1], f.getbbox('Hg')[3])
                tile = Image.new('RGBA', (tw + 6, b - a + 6), RANSOM[style][1] + (255,))
                ImageDraw.Draw(tile).text((3, 3 - a), text, font=f, fill=RANSOM[style][0])
                tile = tile.rotate(rnd.uniform(-7, 7), Image.BICUBIC, expand=True)
            if tail:
                both = Image.new('RGBA', (tile.width + round(body.getlength(tail)) + 1, max(tile.height, lh)))
                both.alpha_composite(tile, (0, (both.height - tile.height) // 2))
                ImageDraw.Draw(both).text((tile.width, both.height // 2), tail, font=body, fill=RANSOM[''][0],
                                          anchor='lm')
                tile = both
            if x + tile.width > w - 4 and x > x0:
                x, y = x0, y + lh
            layer.alpha_composite(tile, (x, y + (lh - tile.height) // 2))
            x += tile.width + round(body.getlength(' '))
        x, y = x0, y + lh
    peak = max(light.getdata())
    shade = light.point(lambda v: min(255, v * 255 // peak + 40))      # ink and patches dim in the dark corners
    lit = ImageChops.multiply(layer.convert('RGB'), Image.merge('RGB', [shade] * 3))
    page.paste(lit, mask=layer.getchannel('A'))
    cache, px, opaque = {}, bytearray(orig['pix']), [i for i, c in enumerate(raw) if c]
    for i, rgb in enumerate(page.getdata()):
        if rgb not in cache:
            cache[rgb] = nearest(cols, rgb, opaque)
        px[i] = cache[rgb]
    return orig, bytes(px)


NEWS = ROOT / 'script' / 'news'
NARROW, NARROW_REG = 'LiberationSansNarrow-Bold.ttf', 'LiberationSansNarrow-Regular.ttf'


def news_blocks(issue, path=None):
    """School newspaper issue (D18): template.json groups moved by the issue's shift, then the issue's own blocks
    (path: a draft instead of script/news/NN.json). Format: script/news/template.json '_'."""
    groups = json.loads((NEWS / 'template.json').read_text('utf-8'))['groups']
    d = json.loads(Path(path or NEWS / f'{issue:02}.json').read_text('utf-8'))
    return [dict(b, box=[b['box'][0] + dx, b['box'][1] + dy, b['box'][2] + dx, b['box'][3] + dy])
            for g, (dx, dy) in d.get('shift', {}).items() for b in groups[g]] + d['blocks']


def news(blocks, keys, ja):
    """Page blocks -> one screens item per TIM (keys: the page's TIMs top to bottom; a block may span two)."""
    items, top = [], 0
    for key in keys:
        h = find(key)['h']
        boxes = []
        for b in blocks:
            x0, y0, x1, y1 = b['box']
            if y1 < top or y0 >= top + h:
                continue
            e = {k: v for k, v in b.items() if k not in ('box', 'ja', 'en', 'bubble')}
            e.update(box=[x0, max(y0, top) - top, x1, min(y1, top + h - 1) - top])
            e.setdefault('ink', [0, 0, 0])
            if b.get('bubble'):     # white, text centred both ways
                e.update(fill=[255, 255, 255], align='c')
            if b.get('border'):
                e['border'] = [x0, y0 - top, x1, y1 - top]
                x0, y0, x1, y1 = x0 + 2, y0 + 2, x1 - 2, y1 - 1
            if 'size' in b:
                e.update(lines=b['en'].split('|'), font=e.get('font', NARROW))
            else:
                # px: an unsmoothed size above 11 (small headings), bold by default
                e['font'] = e.get('font', NARROW if 'px' in b else NARROW_REG)
                lh = e.setdefault('lh', b.get('px', 11))
                e['lines'] = [ln for p in b['en'].split('\n')
                              for ln in wrap(p, _font(e['font'], b.get('px', 11)), x1 - x0 + 1)]
                spare = y1 - y0 + 2 - len(e['lines']) * lh
                assert spare >= 0, (ja, b['en'][:30], len(e['lines']), (y1 - y0 + 2) // lh)
                if b.get('bubble') or b.get('align') == 'c':
                    y0 += spare // 2
            e['text_box'] = [x0, y0 - top, x1, y1 - top]
            boxes.append(e)
        items.append({'tim': key, 'ja': ja, 'boxes': boxes})
        top += h
    return items


def patches(spec=None):
    """{original pixel bytes: new pixel bytes} for every picture in the spec."""
    spec = spec or json.loads(SPEC.read_text('utf-8'))
    out = {}
    for item in spec['screens']:
        t, new = redraw(item, spec)
        out[t['pix']] = new
    return out


def apply(data, table):
    """Replace the pixels of every TIM in data whose pixels are a key of table; returns the new bytes."""
    data = bytearray(data)
    for t in tim.scan(bytes(data)):
        new = table.get(t['pix'])
        if new is not None:
            data[t['end'] - len(new):t['end']] = new
    return bytes(data)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'work/gfx/bgtext')
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads(SPEC.read_text('utf-8'))
    pairs = []
    for item in spec['screens']:
        t, new = redraw(item, spec)
        pairs.append((item['tim'], tim.image(t), tim.image(dict(t, pix=new))))
    per = 6
    for s in range(0, len(pairs), per):
        sheet = Image.new('RGB', (2 * 324, per * 240), (40, 40, 60))
        d = ImageDraw.Draw(sheet)
        for k, (key, a, b) in enumerate(pairs[s:s + per]):
            sheet.paste(a, (0, k * 240 + 14), a)
            sheet.paste(b, (324, k * 240 + 14), b)
            d.text((2, k * 240), key, fill=(255, 255, 0))
        sheet.save(out / f'bg_{s // per:02d}.png')
    print(len(pairs), 'pictures ->', out)


if __name__ == '__main__':
    main()
