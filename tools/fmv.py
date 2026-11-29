"""Text baked into the FMVs (opening credits, title logo ...): redraw those frames in English, patch the STR.

  fmv.py frames NAME [--disc N]   original frames -> work/fmv/discN/NAME/orig/NNNN.png (jPSXdec, ~1 min)
  fmv.py make [NAME]              new frames + replace.xml -> patched work/fmv/discN/NAME (jPSXdec -replaceframes)
  fmv.py check NAME               patched STR decoded at 3 points of each card -> work/fmv/discN/NAME/check.png
  fmv.py roll NAME                scrolling credits: measure every line -> script/fmv_roll/STEM.json + strips to read
                                  (work/fmv/discN/NAME/strips/); English goes in script/fmv_roll/STEM.tsv (i, ja, en)

Scrolling text ("roll": [first, last] frames in the spec): white letters scroll up at a constant speed per section
(sections = runs of frames with letters, split at blank gaps). Per section the speed is the median of the tracked
lines' speeds; stacking the frames shifted by it gives one sharp strip, cut into lines (section, speed, y in the
strip, x extent). A line with English is wiped in every frame it crosses (holes filled from the nearest frame where
that pixel has no letters, the background moves slowly) and redrawn on the same path; lines with no English (Latin
already, art) stay.

Spec: script/fmv.json {"files": {"MAJINOP.STR": {"disc": 1, "cards": [card ...]}}}. A card: "frames" [first, last]
(inclusive, jPSXdec frame index), "box" [x0, y0, x1, y1] (the Japanese letters, all wiped), "lines" (English),
optional "text_box" (where the English goes, default box), "role" (smaller first line), "size", "gap", "font",
"kind" (letter colour test, default red), "erase" (rects wiped whole: labels in another colour), "move" (vertical
px per frame, the card scrolls), "letters_from" [a, b] (frames whose letters set the wiped pixels and the peak:
when the others sit on a bright flash), "top" (first line's y instead of centred), "reveal" (the Japanese appears a
column at a time: English lines appear in order until the peak frame). Per frame the English fades with the
Japanese it replaces (letter energy / the card's peak).
A "scroll" card (px per frame, refined to the sharpest stack) is one white line running right to left across the
band "box" (full width, ruby rows included): see scroll_frames; "centre_y" places the English.
A "quotes" card is an in-picture dialogue box typing quotes too faint to mask (MAJINKOU): see quote_frames.
Cards may share frames (a name card and a quotes card): each works on the frame as the earlier cards left it.
build.py takes the patched STRs (patched(n)) and refuses stale ones (spec or this file changed since make).
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bgtext  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / 'script' / 'fmv.json'
WORK = ROOT / 'work' / 'fmv'
JAR = ROOT / 'tools' / 'jpsxdec' / 'jpsxdec_v2.0' / 'jpsxdec.jar'

# letter colour tests on int arrays r, g, b -> bool array
KIND = {
    'red': lambda r, g, b: (r - np.maximum(g, b) >= 18) & (r >= 36),
    'white': lambda r, g, b: np.minimum(np.minimum(r, g), b) >= 60,
}


def spec():
    files = json.loads(SPEC.read_text(encoding='utf-8'))['files']
    for entry in files.values():    # "cards_file": cards kept in their own file (many, generated once)
        if 'cards_file' in entry:
            entry['cards'] = entry.get('cards', []) + json.loads((ROOT / entry['cards_file']).read_text(
                encoding='utf-8'))
    return files


def stamp(name, entry):
    h = hashlib.sha1(json.dumps(entry, sort_keys=True, ensure_ascii=False).encode())
    h.update(Path(__file__).read_bytes())
    if 'roll' in entry:
        for p in roll_files(name):
            h.update(p.read_bytes())
    h.update(name.encode())
    return h.hexdigest()


def src(name, disc):
    return ROOT / 'work' / f'disc{disc}' / 'tree' / name


def out_dir(name, disc):
    return WORK / f'disc{disc}' / name.replace('.', '_')


def jpsx(*args, cwd):
    r = subprocess.run(['java', '-jar', str(JAR), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if r.returncode or 'SEVERE' in r.stdout + r.stderr:
        raise SystemExit(f'jPSXdec {args}: {r.stdout[-2000:]}{r.stderr[-2000:]}')
    return r.stdout


def index(name, disc):
    """jPSXdec index of the original STR (copied next to it so the index paths stay relative)."""
    d = out_dir(name, disc)
    d.mkdir(parents=True, exist_ok=True)
    if not (d / 'orig.STR').exists():
        shutil.copyfile(src(name, disc), d / 'orig.STR')
    if not (d / 'orig.idx').exists():
        jpsx('-f', 'orig.STR', '-x', 'orig.idx', cwd=d)
    return d


def frames(name, disc):
    d = index(name, disc)
    o = d / 'orig'
    if not o.is_dir() or not any(o.iterdir()):
        jpsx('-x', 'orig.idx', '-i', 0, '-vf', 'png', '-noaud', '-dir', 'orig_raw', cwd=d)
        o.mkdir(exist_ok=True)
        for p in (d / 'orig_raw').rglob('*.png'):     # "?[0][0123].png" -> 0123.png
            p.replace(o / (p.stem.rsplit('[', 1)[1].rstrip(']') + '.png'))
        shutil.rmtree(d / 'orig_raw')
    return o


EDITED = {}     # frame -> image already redrawn by an earlier card of this make (cards can share frames)


def load(o, k):
    if k in EDITED:
        return EDITED[k].astype(np.int32)
    return np.asarray(Image.open(o / f'{k:04d}.png').convert('RGB')).astype(np.int32)


def inpaint(img, hole):
    """Fill hole pixels from their known neighbours, ring by ring (onion peel)."""
    img = img.astype(np.float64)
    hole = hole.copy()
    while hole.any():
        known = ~hole
        acc = np.zeros_like(img)
        n = np.zeros(hole.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                acc += np.roll(np.roll(img * known[..., None], dy, 0), dx, 1)
                n += np.roll(np.roll(known, dy, 0), dx, 1)
        ring = hole & (n > 0)
        img[ring] = acc[ring] / n[ring][:, None]
        hole &= ~ring
    return img


def dilate(m, r):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def card_frames(o, card):
    """{frame: new RGB uint8 array} for one card."""
    x0, y0, x1, y1 = card['box']
    first, last = card['frames']
    test = KIND[card.get('kind', 'red')]
    # "move": the card scrolls (px per frame, vertical); each frame is shifted back to the first frame's position,
    # worked on there and shifted again (rows that came from above the screen stay black)
    shift = {k: round(card.get('move', 0) * (k - first)) for k in range(first, last + 1)}
    orig = {k: load(o, k) for k in range(first, last + 1)}
    imgs = {k: np.roll(im, -shift[k], axis=0) for k, im in orig.items()}
    for k, im in imgs.items():
        if shift[k] < 0:
            im[:-shift[k]] = 0
    h, w, _ = imgs[first].shape
    inbox = np.zeros((h, w), bool)
    inbox[y0:y1 + 1, x0:x1 + 1] = True
    letters = {k: test(*im.transpose(2, 0, 1)) & inbox for k, im in imgs.items()}
    la, lb = card.get('letters_from', card['frames'])   # letters only from these frames (others: bright background)
    hole = dilate(np.logical_or.reduce([m for k, m in letters.items() if la <= k <= lb]), 2) & inbox
    for ex0, ey0, ex1, ey1 in card.get('erase', ()):     # labels in another colour: wiped whole
        hole[ey0:ey1 + 1, ex0:ex1 + 1] = True
    energy = {k: float((im[..., 0] - np.maximum(im[..., 1], im[..., 2]) if card.get('kind', 'red') == 'red'
                        else im.min(axis=2))[hole].clip(0).sum()) for k, im in imgs.items()}
    # the card's full strength: median of the frames that show letters (a max would pick a flash or a cut)
    ref = float(np.median([e for k, e in energy.items() if e > 0 and la <= k <= lb]))
    peak = min((k for k in energy if la <= k <= lb), key=lambda k: abs(energy[k] - ref))
    # ink: the brightest tenth of the peak frame's letters, and a darker glow
    pk = imgs[peak][letters[peak]]
    lum = pk.sum(axis=1)
    ink = pk[lum >= np.percentile(lum, 90)].mean(axis=0)
    tb = card.get('text_box', card['box'])
    font, size, width = card.get('font', 'texgyrepagella-bold.otf'), card.get('size', 18), tb[2] - tb[0] + 1
    lines = card['lines']
    fl = [bgtext.layout(lines, font, size, width)] * len(lines)
    if 'role' in card:      # role line above the names, smaller, like the Japanese
        lines = [card['role']] + lines
        fl = [bgtext.layout([card['role']], font, card.get('role_size', round(size * 0.7)), width)] + fl
    def alphas(only=None):
        ls = lines if only is None else [t if i == only else '' for i, t in enumerate(lines)]
        mask = bgtext.render(ls, fl, tb, (w, h), top=card.get('top'), gap=card.get('gap', 0))
        a_txt = np.asarray(mask, dtype=np.float64) / 255
        a_glow = np.asarray(mask.filter(ImageFilter.GaussianBlur(card.get('glow', 2.5))), dtype=np.float64) / 255
        return a_txt, np.clip(a_glow * 1.6, 0, 1) * 0.55
    a_txt, a_glow = alphas()
    # "reveal": the Japanese appears a column at a time; the English lines appear in order as its energy grows
    per_line = [alphas(i) for i in range(len(lines))] if card.get('reveal') else None
    out = {}
    for k, im in imgs.items():
        base = inpaint(im, hole)
        t = min(1.0, energy[k] / energy[peak]) if energy[peak] else 0
        if card.get('move'):    # a scrolling card loses letters off the screen edge, not strength
            t = 1.0
        layers = ((a_glow * t, ink * 0.45), (a_txt * t, ink))
        if per_line and k < peak:
            n = len(lines)
            ts = [min(1.0, max(0.0, t * n - j)) for j in range(n)]
            layers = ((sum(g * tj for (_, g), tj in zip(per_line, ts)), ink * 0.45),
                      (sum(a * tj for (a, _), tj in zip(per_line, ts)), ink))
        for a, col in layers:
            a = np.clip(a, 0, 1)[..., None]
            base = base * (1 - a) + col * a
        base = np.roll(base, shift[k], axis=0)
        if shift[k] < 0:
            base[shift[k]:] = orig[k][shift[k]:]
        out[k] = np.clip(base.round(), 0, 255).astype(np.uint8)
    return out


def quote_frames(o, card):
    """{frame: new RGB uint8 array} for a "quotes" card: an in-picture dialogue box whose letters are too faint to
    mask (dim yellow over the art). "box" (speaker tag + both rows) is wiped whole in every frame and darkened like
    a box; each quote [first, last, text] types in at "cps" letters a frame after "[tag]", wrapped to two rows."""
    x0, y0, x1, y1 = card['box']
    f = bgtext._font(card.get('font', 'LiberationSansNarrow-Regular.ttf'), card.get('size', 11))
    ink = np.array(card.get('ink', (150, 150, 60)), dtype=np.float64)
    tag = f'[{card["tag"]}] '
    tx = x0 + 2 + round(f.getlength(tag))
    rows_of = {}
    for _, _, text in card['quotes']:
        rows_of[text] = bgtext.wrap(text, f, x1 - tx)
        assert len(rows_of[text]) <= 2, (text, rows_of[text])
    first, last = card['frames']
    hole = np.zeros((FH, FW), bool)
    hole[y0:y1 + 1, x0:x1 + 1] = True
    out = {}
    cy0, cy1, cx0, cx1 = max(0, y0 - 2), y1 + 3, max(0, x0 - 2), x1 + 3     # inpaint only around the box (speed)
    for k in range(first, last + 1):
        im = load(o, k)
        base = im.astype(np.float64)
        base[cy0:cy1, cx0:cx1] = inpaint(im[cy0:cy1, cx0:cx1], hole[cy0:cy1, cx0:cx1])
        base[y0:y1 + 1, x0:x1 + 1] *= card.get('dim', 0.55)
        mask = Image.new('L', (im.shape[1], im.shape[0]), 0)
        d = ImageDraw.Draw(mask)
        for a, b, text in card['quotes']:
            if a <= k <= b:
                d.text((x0 + 2, y0 + 1), tag, font=f, fill=255)
                # typed by 60% of the quote's time at the latest, so it can be read before it goes
                n = round((k - a + 1) * max(card.get('cps', 1.0), len(text) / (0.6 * (b - a + 1))))
                for r, line in enumerate(rows_of[text]):
                    d.text((tx, y0 + 1 + r * card.get('pitch', 14)), line[:max(0, n)], font=f, fill=255)
                    n -= len(line) + 1
        al = (np.asarray(mask, dtype=np.float64) / 255)[..., None]
        out[k] = np.clip((base * (1 - al) + ink * al).round(), 0, 255).astype(np.uint8)
    return out


def scroll_frames(o, card):
    """{frame: new RGB uint8 array} for a white line scrolling left ("scroll": px per frame; box = its band).

    The line is rigid: frames are stacked in strip coordinates (screen x + v * (k - first)) and a pixel is a letter
    where most frames see white there (backgrounds move at other speeds and lose the vote). v is refined around the
    given value to the sharpest strip. Holes are filled from nearby frames of the same shot, the rest inpainted."""
    first, last = card['frames']
    x0, y0, x1, y1 = card['box']
    imgs = {k: load(o, k) for k in range(first, last + 1)}
    h, w, _ = imgs[first].shape
    def pale(im):       # white letters and their greyer ruby
        mn, mx = im.min(axis=2), im.max(axis=2)
        return (mn >= 80) & (mx - mn <= 40)        # pink blossoms have more spread
    band = {k: pale(im[y0:y1 + 1]) for k, im in imgs.items()}

    def strip(v):
        off = {k: round(v * (k - first)) for k in imgs}
        width = w + max(off.values()) + 1
        acc, cnt = np.zeros((y1 - y0 + 1, width)), np.zeros(width)
        for k, m in band.items():
            acc[:, off[k]:off[k] + w] += m
            cnt[off[k]:off[k] + w] += 1
        return off, np.where(cnt >= 15, acc / np.maximum(cnt, 1), 0)    # strip ends seen by few frames: no vote

    v = max(np.arange(card['scroll'] - 0.3, card['scroll'] + 0.31, 0.02), key=lambda v: (strip(v)[1] ** 2).sum())
    off, vote = strip(v)
    sure = vote >= 0.5
    cols = np.nonzero(sure.sum(axis=0) >= 2)[0]
    runs = np.split(cols, np.nonzero(np.diff(cols) > 45)[0] + 1)    # the line = the widest run (gaps < 45 px)
    run = max(runs, key=lambda r: r[-1] - r[0])
    sure[:, :run[0]] = sure[:, run[-1] + 1:] = False
    letters = dilate(sure, 2)
    cols = np.nonzero(letters.any(axis=0))[0]
    rows = np.nonzero(sure.any(axis=1))[0]
    # English: one line centred on the Japanese, letters as tall as the Japanese (ruby rows excluded by size)
    font = card.get('font', 'texgyrepagella-bold.otf')
    f, lh = bgtext.layout(card['lines'], font, card.get('size', 24), 10 ** 4)
    tw = f.getlength(card['lines'][0])
    m = Image.new('L', (letters.shape[1], y1 - y0 + 1), 0)
    cy = (rows[0] + rows[-1]) / 2 if card.get('centre_y') is None else card['centre_y'] - y0
    bb = f.getbbox(card['lines'][0])
    ImageDraw.Draw(m).text((round((cols[0] + cols[-1]) / 2 - tw / 2), round(cy - (bb[1] + bb[3]) / 2)),
                           card['lines'][0], font=f, fill=255)
    txt = np.asarray(m, np.float64) / 255
    rim = np.asarray(m.filter(ImageFilter.MaxFilter(3)), np.float64) / 255
    ink = ROLL_INK
    holes = {k: letters[:, off[k]:off[k] + w] for k in imgs}
    out = {}
    for k, im in imgs.items():
        hole = holes[k]
        base = im[y0:y1 + 1].astype(np.float64)
        left = hole.copy()
        for d in range(1, 9):       # same shot only: a frame that differs a lot is across a cut
            for g in (k - d, k + d):
                if g in imgs and left.any() and np.abs(imgs[g] - im).mean() < 20:
                    take = left & ~holes[g]
                    base[take] = imgs[g][y0:y1 + 1][take]
                    left &= ~take
        if left.any():
            base = inpaint(base, left)
        for a, col in ((rim[:, off[k]:off[k] + w] * 0.8, ROLL_EDGE), (txt[:, off[k]:off[k] + w], ink)):
            base = base * (1 - a[..., None]) + col * a[..., None]
        new = im.copy()
        new[y0:y1 + 1] = base.round()
        out[k] = np.clip(new, 0, 255).astype(np.uint8)
    print(f'scroll {card["frames"]}: v {v:.2f}, letters x {cols[0]}..{cols[-1]} rows {y0 + rows[0]}..{y0 + rows[-1]}')
    return out


ROLL = ROOT / 'script' / 'fmv_roll'
FH, FW = 224, 320
ROLL_INK = np.array([214, 210, 189], np.float64)      # brightest tenth of the Japanese roll letters
ROLL_EDGE = np.array([16, 6, 4], np.float64)          # their dark rim


def roll_files(name):
    stem = name.split('.')[0]
    return ROLL / f'{stem}.json', ROLL / f'{stem}.tsv'


def white(im):
    mn, mx = im.min(axis=2), im.max(axis=2)
    return (mn >= 110) & (mx - mn <= 90)


def row_bands(m, min_px=2):
    """Row bands of letters in a mask (gaps under 3 rows join): [[y0, y1, x0, x1]]."""
    rows = m.sum(axis=1) >= min_px
    out, y, n = [], 0, len(rows)
    while y < n:
        if rows[y]:
            y0 = y
            while y < n and rows[y:y + 3].any():
                y += 1
            cols = np.nonzero(m[y0:y].sum(axis=0))[0]
            out.append([y0, y - 1, int(cols[0]), int(cols[-1])])
        y += 1
    return out


def measure(name, entry):
    """Scrolling lines -> script/fmv_roll/STEM.json, strips of the stacked roll (numbered) for transcription."""
    disc = entry['disc']
    o = frames(name, disc)
    first, last = entry['roll']
    skip = [range(a, b + 1) for a, b in entry.get('roll_skip', ())]     # art moving on its own (no letters)
    per, count = {}, {}
    for f in range(first, last + 1):
        m = white(load(o, f))
        per[f], count[f] = row_bands(m), int(m.sum())
    # track each band frame to frame: 1..8 px higher, same x extent (+-6); a track's speed = fit of its tops
    tracks, live = [], []
    for f in range(first, last + 1):
        nxt, used = [], set()
        for t in live:
            _, y0, y1, x0, x1 = t[-1]
            for i, b in enumerate(per[f]):
                if i in used:
                    continue
                dy = (y1 - b[1]) if b[1] < FH - 1 and y1 < FH - 1 else (y0 - b[0])
                if 1 <= dy <= 8 and abs(b[2] - x0) <= 6 and abs(b[3] - x1) <= 6:
                    used.add(i)
                    t.append((f, *b))
                    nxt.append(t)
                    break
        for i, b in enumerate(per[f]):
            if i not in used:
                t = [(f, *b)]
                tracks.append(t)
                nxt.append(t)
        live = nxt
    speeds = []
    for t in tracks:
        full = [p for p in t if p[1] > 0 and p[2] < FH - 1]
        if len(t) >= 45 and len(full) >= 3:
            speeds.append((t[0][0], t[-1][0], -np.polyfit([p[0] for p in full], [p[1] for p in full], 1)[0]))
    present = [f for f in range(first, last + 1) if count[f] >= 30 and not any(f in r for r in skip)]
    segs = []
    for f in present:
        if segs and f - segs[-1][1] <= 2:
            segs[-1][1] = f
        else:
            segs.append([f, f])
    segs = [s for s in segs if s[1] - s[0] >= 20]
    lines, crops = [], []
    for a, b in segs:
        vs = [v for f0, f1, v in speeds if a <= f0 and f1 <= b + 1]
        v = float(np.median(vs if vs else [v for _, _, v in speeds]))
        n = int(v * (b - a)) + FH + 2
        acc, cnt = np.zeros((n, FW)), np.zeros((n, 1))
        for f in range(a, b + 1):
            k = round(v * (f - a))
            acc[k:k + FH] += load(o, f).min(axis=2)
            cnt[k:k + FH] += 1
        img = acc / np.maximum(cnt, 1)
        for y0, y1, x0, x1 in row_bands(img >= 95):
            if y1 - y0 >= 4:
                lines.append(dict(seg=[a, b], v=round(v, 4), y=y0, y1=y1, x0=x0, x1=x1))
                crops.append(np.clip(img[max(0, y0 - 2):y1 + 3] * 1.6, 0, 255).astype(np.uint8))
    pj, _ = roll_files(name)
    pj.parent.mkdir(exist_ok=True)
    pj.write_text('[\n' + ',\n'.join(json.dumps(x) for x in lines) + '\n]\n', encoding='utf-8')
    sd = out_dir(name, disc) / 'strips'
    shutil.rmtree(sd, ignore_errors=True)
    sd.mkdir()
    for p in range(0, len(crops), 30):
        ch = crops[p:p + 30]
        im = Image.new('L', (60 + 2 * FW, sum(c.shape[0] * 2 for c in ch)))
        dr = ImageDraw.Draw(im)
        yy = 0
        for i, c in enumerate(ch):
            im.paste(Image.fromarray(c).resize((2 * FW, c.shape[0] * 2)), (60, yy))
            dr.text((2, yy + 2), str(p + i), fill=255)
            yy += c.shape[0] * 2
        im.save(sd / f'L{p:03d}.png')
    print(pj, len(lines), 'lines;', sd)


def roll_lines(name):
    """Measured lines that have English, each with 'i' and 'en'."""
    pj, pt = roll_files(name)
    lines = json.loads(pj.read_text(encoding='utf-8'))
    # i<TAB>ja<TAB>en; a line kept as it is (Latin already, art) has no en (editors drop the trailing tab)
    rows = [(r.split('\t') + [''])[:3] for r in pt.read_text(encoding='utf-8').splitlines()[1:] if r.strip()]
    assert [int(r[0]) for r in rows] == list(range(len(lines))), f'{pt}: one row per measured line, in order'
    return [dict(lines[int(i)], i=int(i), en=en) for i, ja, en in rows if en]


def roll_frames(o, name, entry):
    """{frame: new RGB uint8 array} for every frame a translated roll line crosses."""
    font = entry.get('roll_font', 'texgyrepagella-bold.otf')
    lines = roll_lines(name)
    for ln in lines:
        big = ln['y1'] - ln['y'] >= 12           # names / roles vs the small character names and companies
        f, lh = bgtext.layout([ln['en']], font, entry.get('roll_size', [12, 17])[big], FW - 16)
        m = Image.new('L', (FW, lh + 8), 0)
        cx = min(max((ln['x0'] + ln['x1']) / 2, 8 + f.getlength(ln['en']) / 2), FW - 8 - f.getlength(ln['en']) / 2)
        ImageDraw.Draw(m).text((round(cx - f.getlength(ln['en']) / 2), 4), ln['en'], font=f, fill=255)
        a = np.asarray(m, np.float64) / 255
        ink = np.nonzero(a.max(axis=1) > 0.3)[0]
        ln['mask'] = a
        ln['dy'] = round((ln['y1'] - ln['y']) / 2 - (ink[0] + ink[-1]) / 2)   # mask row at the band top: ink centred
        ln['rim'] = np.asarray(m.filter(ImageFilter.MaxFilter(3)), np.float64) / 255
    at = {}         # frame -> [(line, top of the Japanese band in that frame)]
    for ln in lines:
        a, v = ln['seg'][0], ln['v']
        for f in range(a + int((ln['y'] - FH - 8) / v) - 1, a + int((ln['y1'] + 8) / v) + 2):
            top = ln['y'] - round(v * (f - a))
            if top + (ln['y1'] - ln['y']) >= -4 and top <= FH + 4:
                at.setdefault(f, []).append((ln, top))
    last = max(int(p.stem) for p in o.glob('*.png'))
    cache = {}

    def get(k):
        if k not in cache:
            im = load(o, k)
            cache[k] = (im, dilate(white(im), 2))
            for old in [j for j in cache if j < k - 20]:
                del cache[old]
        return cache[k]

    out = {}
    for f in sorted(at):
        im, txt = get(f)
        zone = np.zeros((FH, FW), bool)
        for ln, top in at[f]:
            zone[max(0, top - 3):max(0, top + ln['y1'] - ln['y'] + 4), max(0, ln['x0'] - 3):ln['x1'] + 4] = True
        hole = txt & zone
        base = im.astype(np.float64)
        left = hole.copy()
        for k in range(1, 16):              # the background moves slowly: take each pixel from the nearest clear frame
            for g in (f - k, f + k):
                if 0 <= g <= last and left.any():
                    gi, gt = get(g)
                    take = left & ~gt
                    base[take] = gi[take]
                    left &= ~take
        if left.any():
            base = inpaint(base, left)
        for ln, top in at[f]:
            y = top + ln['dy']
            h = ln['mask'].shape[0]
            r0, r1 = max(0, y), min(FH, y + h)
            if r0 >= r1:
                continue
            for a, col in ((ln['rim'] * 0.8, ROLL_EDGE), (ln['mask'], ROLL_INK)):
                a = a[r0 - y:r1 - y][..., None]
                base[r0:r1] = base[r0:r1] * (1 - a) + col * a
        out[f] = np.clip(base.round(), 0, 255).astype(np.uint8)
    return out


def make(name, entry):
    disc = entry['disc']
    o = frames(name, disc)
    d = out_dir(name, disc)
    new = d / 'new'
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir()
    rows = []
    EDITED.clear()
    rects = {}
    for card in entry['cards']:
        x0, y0, x1, y1 = card['box']
        tb = card.get('text_box', card['box'])
        rx0, ry0, rx1, ry1 = min(x0, tb[0]) - 8, min(y0, tb[1]) - 8, max(x1, tb[2]) + 8, max(y1, tb[3]) + 8
        rx0, ry0 = max(rx0, 0), max(ry0, 0)
        if card.get('move') or card.get('scroll'):
            rx0, ry0, rx1, ry1 = 0, 0, FW - 1, FH - 1
        fn = scroll_frames if card.get('scroll') else quote_frames if 'quotes' in card else card_frames
        for k, im in fn(o, card).items():
            EDITED[k] = im
            h, w, _ = im.shape
            r = rects.get(k, (rx0, ry0, rx1, ry1))
            rects[k] = (min(r[0], rx0), min(r[1], ry0), min(max(r[2], rx1), w - 1), min(max(r[3], ry1), h - 1))
    for k in sorted(EDITED):
        Image.fromarray(EDITED[k]).save(new / f'{k:04d}.png')
        rx0, ry0, rx1, ry1 = rects[k]
        rows.append(f'  <partial-replace frame="{k}" rect="{rx0},{ry0},{rx1 - rx0 + 1},{ry1 - ry0 + 1}" '
                    f'tolerance="6">new/{k:04d}.png</partial-replace>')
    if 'roll' in entry:
        done = {int(r.split('frame="')[1].split('"')[0]) for r in rows}
        for k, im in roll_frames(o, name, entry).items():
            assert k not in done, f'{name}: frame {k} is in a card and the roll'
            Image.fromarray(im).save(new / f'{k:04d}.png')
            rows.append(f'  <partial-replace frame="{k}" rect="0,0,{FW},{FH}" tolerance="6">new/{k:04d}.png'
                        '</partial-replace>')
    (d / 'replace.xml').write_text('<?xml version="1.0"?>\n<str-replace version="0.3">\n' + '\n'.join(rows)
                                   + '\n</str-replace>\n', encoding='utf-8')
    shutil.copyfile(d / 'orig.STR', d / 'patched.STR')
    shutil.copyfile(d / 'orig.idx', d / 'patched.idx')
    idx = (d / 'patched.idx').read_text(encoding='utf-8').replace('Filename:orig.STR', 'Filename:patched.STR')
    (d / 'patched.idx').write_text(idx, encoding='utf-8')
    log = jpsx('-x', 'patched.idx', '-i', 0, '-replaceframes', 'replace.xml', cwd=d)
    (d / 'replace.log').write_text(log, encoding='utf-8')
    assert (d / 'patched.STR').stat().st_size == (d / 'orig.STR').stat().st_size
    (d / 'patched.stamp').write_text(stamp(name, entry))
    print(name, len(rows), 'frames replaced')


def patched(n):
    """{disc path: patched STR} for disc n; raises when one is missing or stale."""
    got = {}
    for name, entry in spec().items():
        if entry['disc'] != n:
            continue
        d = out_dir(name, n)
        s = d / 'patched.stamp'
        if not s.exists() or s.read_text() != stamp(name, entry):
            raise SystemExit(f'{name}: patched STR missing or stale, run python -X utf8 tools/fmv.py make {name}')
        got[name] = d / 'patched.STR'
    return got


def check(name, entry, at=(0.1, 0.5, 0.9)):
    """Decode the patched STR at points through each card -> check.png, one row per card (what the game plays)."""
    d = out_dir(name, entry['disc'])
    shutil.rmtree(d / 'chk', ignore_errors=True)
    rows = []
    for card in entry['cards']:
        first, last = card['frames']
        ks = [round(first + (last - first) * t) for t in at]
        for k in ks:
            jpsx('-x', 'patched.idx', '-i', 0, '-vf', 'png', '-noaud', '-start', k, '-end', k, '-dir', 'chk', cwd=d)
        rows.append(ks)
    if 'roll' in entry:         # 3 rows through the roll
        first, last = entry['roll']
        for r in range(3):
            ks = [round(first + (last - first) * (r * len(at) + j + 0.5) / (3 * len(at))) for j in range(len(at))]
            for k in ks:
                jpsx('-x', 'patched.idx', '-i', 0, '-vf', 'png', '-noaud', '-start', k, '-end', k, '-dir', 'chk', cwd=d)
            rows.append(ks)
    got ={int(p.stem.rsplit('[', 1)[1].rstrip(']')): p for p in (d / 'chk').rglob('*.png')}
    im = Image.new('RGB', (320 * len(at), 224 * len(rows)))
    for i, ks in enumerate(rows):
        for j, k in enumerate(ks):
            im.paste(Image.open(got[k]).convert('RGB'), (320 * j, 224 * i))
    im.save(d / 'check.png')
    print(d / 'check.png')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('frames', 'make', 'check', 'roll'))
    ap.add_argument('name', nargs='?')
    ap.add_argument('--disc', type=int, default=1)
    a = ap.parse_args()
    sp = spec()
    if a.cmd == 'frames':
        print(frames(a.name, sp[a.name]['disc'] if a.name in sp else a.disc))
    elif a.cmd == 'make':
        for name, entry in sp.items():
            if a.name in (None, name):
                make(name, entry)
    elif a.cmd == 'roll':
        measure(a.name, sp[a.name])
    else:
        check(a.name, sp[a.name])
