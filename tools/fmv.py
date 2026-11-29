"""Text baked into the FMVs (opening credits, title logo ...): redraw those frames in English, patch the STR.

  fmv.py frames NAME [--disc N]   original frames -> work/fmv/discN/NAME/orig/NNNN.png (jPSXdec, ~1 min)
  fmv.py make [NAME]              new frames + replace.xml -> patched work/fmv/discN/NAME (jPSXdec -replaceframes)
  fmv.py check NAME               patched STR decoded at 3 points of each card -> work/fmv/discN/NAME/check.png

Spec: script/fmv.json {"files": {"MAJINOP.STR": {"disc": 1, "cards": [card ...]}}}. A card: "frames" [first, last]
(inclusive, jPSXdec frame index), "box" [x0, y0, x1, y1] (the Japanese letters, all wiped), "lines" (English),
optional "text_box" (where the English goes, default box), "role" (smaller first line), "size", "gap", "font",
"kind" (letter colour test, default red), "erase" (rects wiped whole: labels in another colour). Per frame the English fades with the Japanese it replaces (letter energy / the card's peak).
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
from PIL import Image, ImageFilter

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
    return json.loads(SPEC.read_text(encoding='utf-8'))['files']


def stamp(name, entry):
    h = hashlib.sha1(json.dumps(entry, sort_keys=True, ensure_ascii=False).encode())
    h.update(Path(__file__).read_bytes())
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


def load(o, k):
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
    imgs = {k: load(o, k) for k in range(first, last + 1)}
    h, w, _ = imgs[first].shape
    inbox = np.zeros((h, w), bool)
    inbox[y0:y1 + 1, x0:x1 + 1] = True
    letters = {k: test(*im.transpose(2, 0, 1)) & inbox for k, im in imgs.items()}
    hole = dilate(np.logical_or.reduce(list(letters.values())), 2) & inbox
    for ex0, ey0, ex1, ey1 in card.get('erase', ()):     # labels in another colour: wiped whole
        hole[ey0:ey1 + 1, ex0:ex1 + 1] = True
    energy = {k: float((im[..., 0] - np.maximum(im[..., 1], im[..., 2]) if card.get('kind', 'red') == 'red'
                        else im.min(axis=2))[hole].clip(0).sum()) for k, im in imgs.items()}
    # the card's full strength: median of the frames that show letters (a max would pick a flash or a cut)
    ref = float(np.median([e for e in energy.values() if e > 0]))
    peak = min(energy, key=lambda k: abs(energy[k] - ref))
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
    mask = bgtext.render(lines, fl, tb, (w, h), gap=card.get('gap', 0))
    a_txt = np.asarray(mask, dtype=np.float64) / 255
    a_glow = np.asarray(mask.filter(ImageFilter.GaussianBlur(card.get('glow', 2.5))), dtype=np.float64) / 255
    a_glow = np.clip(a_glow * 1.6, 0, 1) * 0.55
    out = {}
    for k, im in imgs.items():
        base = inpaint(im, hole)
        t = min(1.0, energy[k] / energy[peak]) if energy[peak] else 0
        for a, col in ((a_glow, ink * 0.45), (a_txt, ink)):
            a = (a * t)[..., None]
            base = base * (1 - a) + col * a
        out[k] = np.clip(base.round(), 0, 255).astype(np.uint8)
    return out


def make(name, entry):
    disc = entry['disc']
    o = frames(name, disc)
    d = out_dir(name, disc)
    new = d / 'new'
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir()
    rows = []
    for card in entry['cards']:
        x0, y0, x1, y1 = card['box']
        tb = card.get('text_box', card['box'])
        rx0, ry0, rx1, ry1 = min(x0, tb[0]) - 8, min(y0, tb[1]) - 8, max(x1, tb[2]) + 8, max(y1, tb[3]) + 8
        rx0, ry0 = max(rx0, 0), max(ry0, 0)
        for k, im in card_frames(o, card).items():
            Image.fromarray(im).save(new / f'{k:04d}.png')
            h, w, _ = im.shape
            rect = f'{rx0},{ry0},{min(rx1, w - 1) - rx0 + 1},{min(ry1, h - 1) - ry0 + 1}'
            rows.append(f'  <partial-replace frame="{k}" rect="{rect}" tolerance="6">new/{k:04d}.png</partial-replace>')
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
    got = {int(p.stem.rsplit('[', 1)[1].rstrip(']')): p for p in (d / 'chk').rglob('*.png')}
    im = Image.new('RGB', (320 * len(at), 224 * len(rows)))
    for i, ks in enumerate(rows):
        for j, k in enumerate(ks):
            im.paste(Image.open(got[k]).convert('RGB'), (320 * j, 224 * i))
    im.save(d / 'check.png')
    print(d / 'check.png')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('frames', 'make', 'check'))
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
    else:
        check(a.name, sp[a.name])
