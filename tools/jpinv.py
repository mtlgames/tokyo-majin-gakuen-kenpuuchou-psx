"""Inventory Shift-JIS text across the unpacked discs, per ARC entry (or per plain file).

    python -X utf8 tools/jpinv.py [work/disc1/tree ...] [--min 4] [--show PATH:ENTRY]
Prints path, entry, size, run count, total chars and a sample; --show dumps every run of one entry.
"""
import argparse
import re
import sys
from pathlib import Path

import arc

RUN = re.compile(rb'(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){%d,}')


def runs(data, n):
    out = []
    for m in re.finditer(RUN.pattern % n, data):
        try:
            s = m.group().decode('cp932')
        except UnicodeDecodeError:
            continue
        # image data also falls in the SJIS ranges; real text has kana or Japanese punctuation
        if sum('ぁ' <= c <= 'ヶ' or c in '、。・！？「」ー…―　' for c in s) * 3 >= len(s):
            out.append((m.start(), s))
    return out


def entries(path):
    data = path.read_bytes()
    if path.suffix.upper() == '.ARC':
        try:
            return [(i, e) for i, e in enumerate(arc.parse(data)[0]) if e[:4] != b'\x10\0\0\0']  # skip TIMs
        except Exception:
            pass
    return [(None, data)]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('roots', nargs='*', default=['work/disc1/tree', 'work/disc2/tree'])
    ap.add_argument('--min', type=int, default=4)
    ap.add_argument('--show')
    a = ap.parse_args()
    if a.show:
        p, _, i = a.show.rpartition(':')
        ents = dict(entries(Path(p)))
        for off, s in runs(ents[int(i) if i != 'None' else None], a.min):
            print(f'{off:06x} {s}')
        sys.exit()
    for root in a.roots:
        for p in sorted(Path(root).rglob('*')):
            if not p.is_file() or p.suffix.upper() in ('.XA', '.STR') or 'SOUND' in p.parts:
                continue
            for i, e in entries(p):
                r = runs(e, a.min)
                if r:
                    chars = sum(len(s) for _, s in r)
                    print(f'{p.relative_to(root)}:{i} {len(e):#x} runs={len(r)} chars={chars} | {r[0][1][:20]}')
