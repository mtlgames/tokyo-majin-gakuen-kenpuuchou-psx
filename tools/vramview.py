"""Render a region of a PS1 VRAM dump (1024x512 16-bit words) as 16-bit colour, 4bpp or 8bpp grey indices.

    python -X utf8 tools/vramview.py VRAM.bin OUT.png [--x 0 --y 0 --w 1024 --h 512] [--bpp 16|8|4] [--zoom N]
x and w are in 16-bit VRAM words; a 4bpp region shows 4 pixels per word.
"""
import argparse
import struct

from PIL import Image


def render(d, x, y, w, h, bpp):
    per = 16 // bpp
    im = Image.new('RGB' if bpp == 16 else 'L', (w * per, h))
    px = im.load()
    for yy in range(h):
        row = struct.unpack_from(f'<{w}H', d, ((y + yy) * 1024 + x) * 2)
        for xx, v in enumerate(row):
            if bpp == 16:
                px[xx, yy] = ((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3)
            else:
                for k in range(per):
                    i = (v >> (k * bpp)) & ((1 << bpp) - 1)
                    px[xx * per + k, yy] = i * 255 // ((1 << bpp) - 1)
    return im


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('vram'); ap.add_argument('out')
    ap.add_argument('--x', type=int, default=0); ap.add_argument('--y', type=int, default=0)
    ap.add_argument('--w', type=int, default=1024); ap.add_argument('--h', type=int, default=512)
    ap.add_argument('--bpp', type=int, default=16); ap.add_argument('--zoom', type=int, default=1)
    a = ap.parse_args()
    im = render(open(a.vram, 'rb').read(), a.x, a.y, a.w, a.h, a.bpp)
    if a.zoom > 1:
        im = im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
    im.save(a.out)
