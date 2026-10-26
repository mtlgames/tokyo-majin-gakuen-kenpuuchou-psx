"""PS1 TIM images: find them anywhere in a file (raw, inside ARCs) and render them to PNG for the graphics sweep.

    python -X utf8 tools/tim.py scan FILE..                 # offset, bpp, size, VRAM position per TIM
    python -X utf8 tools/tim.py render OUTDIR FILE..        # one PNG per TIM (first CLUT row), index.tsv
    python -X utf8 tools/tim.py sweep OUTDIR                # every unique TIM on both discs -> numbered sheets
"""
import hashlib
import struct
import sys
from pathlib import Path

BPP = {0: 4, 1: 8, 2: 16, 3: 24}


def parse(data, o):
    """TIM at data[o:] -> dict, or None if the header doesn't hold together."""
    if o + 20 > len(data) or struct.unpack_from('<I', data, o)[0] != 0x10:
        return None
    flags = struct.unpack_from('<I', data, o + 4)[0]
    if flags & ~0xB or (flags & 3) == 3 or bool(flags & 8) != ((flags & 3) < 2):
        return None
    p, clut = o + 8, None
    if flags & 8:
        n, cx, cy, cw, ch = struct.unpack_from('<I4H', data, p)
        if not (12 < n <= 0x20000 and n == 12 + 2 * cw * ch and cw and ch and p + n <= len(data)):
            return None
        clut = (cx, cy, cw, ch, data[p + 12:p + n])
        p += n
    if p + 12 > len(data):
        return None
    n, x, y, w, h = struct.unpack_from('<I4H', data, p)
    if not (w and h and n == 12 + 2 * w * h and p + n <= len(data) and x < 1024 and y < 512):
        return None
    return {'off': o, 'end': p + n, 'bpp': BPP[flags & 3], 'x': x, 'y': y, 'w': w, 'h': h, 'clut': clut,
            'pix': data[p + 12:p + n]}


def scan(data):
    out, o = [], data.find(b'\x10\0\0\0')
    while o >= 0:
        t = parse(data, o) if o % 4 == 0 else None
        if t:
            out.append(t)
        o = data.find(b'\x10\0\0\0', t['end'] if t else o + 1)
    return out


def rgb(c):
    return (c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3, 0 if c == 0 else 255


def image(t, row=0):
    from PIL import Image
    w = t['w'] * {4: 4, 8: 2, 16: 1}[t['bpp']]
    im = Image.new('RGBA', (w, t['h']))
    if t['bpp'] == 16:
        im.putdata([rgb(c) for c in struct.unpack(f'<{t["w"] * t["h"]}H', t['pix'])])
        return im
    cx, cy, cw, ch, cd = t['clut']
    pal = [rgb(c) for c in struct.unpack_from(f'<{cw}H', cd, 2 * cw * min(row, ch - 1))]
    if t['bpp'] == 4:
        idx = [b >> s & 15 for b in t['pix'] for s in (0, 4)]
    else:
        idx = list(t['pix'])
    im.putdata([pal[i] if i < len(pal) else (255, 0, 255, 255) for i in idx])
    return im


def sweep(out, per=24, cell=(208, 160)):
    """Unique TIMs (by pixels) of both discs' DATA -> OUTDIR/sheet_NNN.png, 6 x 4 numbered tiles each, at 1x
    (larger images scaled down to the tile), and index.tsv: number, file, offset, bpp, size, VRAM, copies."""
    from PIL import Image, ImageDraw
    root = Path(__file__).resolve().parents[1]
    seen = {}
    for p in sorted(p for d in (1, 2) for p in (root / f'work/disc{d}/tree/DATA').rglob('*') if p.is_file()):
        for t in scan(p.read_bytes()):
            seen.setdefault(hashlib.sha1(t['pix']).digest(), []).append((p, t))
    out.mkdir(parents=True, exist_ok=True)
    rows, items = [], list(seen.values())
    for s in range(0, len(items), per):
        sheet = Image.new('RGB', (cell[0] * 6, cell[1] * 4), (40, 40, 60))
        d = ImageDraw.Draw(sheet)
        for k, copies in enumerate(items[s:s + per]):
            n, (p, t) = s + k, copies[0]
            im = image(t)
            im.thumbnail((cell[0] - 4, cell[1] - 14))
            x, y = cell[0] * (k % 6), cell[1] * (k // 6)
            sheet.paste(im, (x + 2, y + 12), im)
            d.text((x + 2, y), f'{n} {p.stem} {im.width}x{im.height}', fill=(255, 255, 0))
            rows.append(f'{n}\t{p.relative_to(root).as_posix()}\t{t["off"]:#x}\t{t["bpp"]}\t'
                        f'{t["w"] * {4: 4, 8: 2, 16: 1}[t["bpp"]]}x{t["h"]}\t{t["x"]},{t["y"]}\t{len(copies)}')
        sheet.save(out / f'sheet_{s // per:03d}.png')
    (out / 'index.tsv').write_text('\n'.join(rows) + '\n', 'utf-8')
    print(len(items), 'unique TIMs,', -(-len(items) // per), 'sheets ->', out)


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'scan':
        for f in args:
            for t in scan(Path(f).read_bytes()):
                print(f, hex(t['off']), t['bpp'], t['w'], t['h'], t['x'], t['y'], sep='\t')
    elif cmd == 'render':
        out = Path(args[0])
        out.mkdir(parents=True, exist_ok=True)
        rows = []
        for f in args[1:]:
            for i, t in enumerate(scan(Path(f).read_bytes())):
                name = f'{Path(f).stem}_{i:04d}_{t["off"]:x}.png'
                image(t).save(out / name)
                rows.append(f'{name}\t{f}\t{t["off"]:#x}\t{t["bpp"]}\t{t["x"]},{t["y"]}')
        (out / 'index.tsv').write_text('\n'.join(rows) + '\n', 'utf-8')
        print(len(rows), 'TIMs ->', out)
    elif cmd == 'sweep':
        sweep(Path(args[0]))


if __name__ == '__main__':
    main()
