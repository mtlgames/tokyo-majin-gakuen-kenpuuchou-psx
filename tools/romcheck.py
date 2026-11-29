"""Phase-7 ROM-level checks on the built discs (run after tools/build.py). Exit 1 on any failure.

    python -X utf8 tools/romcheck.py

- Overflow: build/overflow.txt (lines the encoders refused as too wide/long, left Japanese) must be empty.

- Disc leaves: dump build/tmgk-en-disc{1,2}.bin; the file set equals the original's, unchanged files are byte-identical,
  changed files equal build/files/ (what the build meant to write). ARCs keep their entry count; a scenario ARC changes
  only its text and flow entries, plus redrawn pictures (TIM).
- Scenario control codes: per script, the command lines (ASCII-only) are the same sequence, the name variables the
  same multiset, every terminator kind but the added box break 'wc' the same count; a flow changes only inside its
  choice slots.
- EXE: romdiff.py with build/writes-exe.txt (no overlapping or stray writes) and per-writer regions: string pools and
  spare glyph slots for strings, code writes only inside one word (pointer immediates) for the string repointer.
"""
import collections
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arc        # noqa: E402
import exe        # noqa: E402
import font       # noqa: E402
import glyphs     # noqa: E402
import scenario as sc   # noqa: E402
from bgtext import tim  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MKPSX = ROOT / 'tools/mkpsxiso/mkpsxiso-2.30-win64'
SK = subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip()
ERR = []


def files(tree):
    return {p.relative_to(tree).as_posix(): p for p in tree.rglob('*') if p.is_file()}


def leaves(n):
    orig, built = ROOT / f'work/disc{n}/tree', ROOT / f'work/romcheck/disc{n}'
    if built.exists():
        subprocess.run(['cmd', '/c', 'rmdir', '/s', '/q', str(built)], check=True)
    subprocess.run([MKPSX / 'dumpsxiso.exe', '-x', built, ROOT / f'build/tmgk-en-disc{n}.cue'], check=True,
                   capture_output=True)
    a, b = files(orig), files(built)
    ERR.extend(f'disc{n}: file set differs: {sorted(set(a) ^ set(b))[:5]}' for _ in [0] if set(a) != set(b))
    changed = 0
    for p in sorted(set(a) & set(b)):
        want = ROOT / f'build/files/disc{n}' / p
        new = b[p].read_bytes()
        if not want.is_file():
            if new != a[p].read_bytes():
                ERR.append(f'disc{n}:{p}: changed but the build did not write it')
            continue
        changed += 1
        if new != want.read_bytes():
            ERR.append(f'disc{n}:{p}: differs from build/files')
        if p.endswith('.ARC'):
            arc_leaves(f'disc{n}:{p}', a[p].read_bytes(), new)
    print(f'disc{n}: {len(b)} files, {changed} changed as built')


def arc_leaves(name, old, new):
    (eo, ho), (en, hn) = arc.parse(old), arc.parse(new)
    if len(eo) != len(en) or ho != hn:
        ERR.append(f'{name}: {len(eo)} -> {len(en)} entries')
        return
    if not re.match(r'S\d\d_[0-9A-Z]+$', Path(name).stem):
        return      # text tables (EVENT, ITEM, TALK, COMBO): every entry may hold text
    text = {len(eo) - 1, len(eo) - 2}
    for i, (x, y) in enumerate(zip(eo, en)):
        if x.rstrip(b'\0') != y.rstrip(b'\0') and i not in text and not tim.scan(x):
            ERR.append(f'{name}: entry {i} changed (not text, flow or picture)')


VAR = re.compile(r'pr\d+|pm|pn|pa')


def codes(text):
    cmd, var, end = [], collections.Counter(), collections.Counter()
    for s, eol in sc._lines(text):
        if s is not None and re.fullmatch(r'wc|w\d+c', s):
            end[s] += 1     # an empty padding row ending a narration box (D32 box break), not a command
            continue
        if s is None or s.isascii():
            cmd.append(s)
            continue
        var.update(VAR.findall(re.sub(r'[^\x00-\x7f]+', ' ', s)))
        e = sc.END.search(s)
        if e and not s.endswith('r'):
            end[e.group(0)] += 1
    return cmd, var, end


def control_codes():
    n = 0
    for sid, path, ents, ti in sc.scripts():
        f = next((p for p in (ROOT / 'build/files/disc1' / path, ROOT / 'build/files/disc2' / path) if p.is_file()),
                 None)
        if f is None:
            continue
        new, _ = arc.parse(f.read_bytes())
        (c0, v0, e0), (c1, v1, e1) = codes(sc.text_of(ents[ti])), codes(sc.text_of(new[ti]))
        if c0 != c1:
            k = next(i for i, (x, y) in enumerate(zip(c0 + [0], c1 + [1])) if x != y)
            ERR.append(f'{sid}: command line {k} differs ({c0[k:k + 1]} -> {c1[k:k + 1]})')
        if v0 != v1:
            ERR.append(f'{sid}: name variables {dict(v0 - v1)} lost, {dict(v1 - v0)} added')
        for k in set(e0) | set(e1):
            # extra boxes end in 'wc', or in the message's own auto-advance 'wNNc'
            if (e1[k] < e0[k]) if re.fullmatch(r'w\d*c', k) else (e1[k] != e0[k]):
                ERR.append(f'{sid}: terminator {k!r} {e0[k]} -> {e1[k]}')
        old_flow, new_flow = ents[ti - 1], new[ti - 1]
        slots = [range(o, o + sc.CHOICE_MAX + 1) for _, o, _ in sc.choices(old_flow, sid)]
        if len(old_flow) != len(new_flow) or any(
                x != y and not any(i in r for r in slots) for i, (x, y) in enumerate(zip(old_flow, new_flow))):
            ERR.append(f'{sid}: flow changed outside its choice slots')
        n += 1
    print(f'control codes: {n} scripts')


def exe_writes():
    orig, new = ROOT / 'work/disc1/tree/SLPS_014.32', ROOT / 'build/files/disc1/SLPS_014.32'
    r = subprocess.run([sys.executable, '-X', 'utf8', f'{SK}/scripts/romdiff.py', orig, new, '--writes',
                        ROOT / 'build/writes-exe.txt'], capture_output=True, text=True)
    if r.returncode:
        ERR.append('romdiff: ' + (r.stdout + r.stderr).strip()[-600:])
    offs = [font.offset(int.from_bytes(c.encode('cp932'), 'big')) for c in glyphs.POOL]
    glyph = range(min(offs), max(offs) + font.SIZE)
    data = orig.read_bytes()
    n = 0
    for line in (ROOT / 'build/writes-exe.txt').read_text('utf-8').splitlines():
        o, a, _, by = line.split(' ', 3)
        o, k = int(o, 16), len(a) // 2
        pool = any(p <= o and (q is None or o + k <= q) for p, q in exe.POOLS)
        in_glyphs = o in glyph and o + k - 1 in glyph
        if by == 'exe strings' and not (pool or in_glyphs):
            w = int.from_bytes(data[o & ~3:(o & ~3) + 4], 'little')
            # a repointed reference: lui/addiu/ori immediate, or a pointer word in a table
            if o // 4 != (o + k - 1) // 4 or not (w >> 26 in (0x0F, 0x09, 0x0D, 0x08) or w >> 24 == 0x80):
                ERR.append(f'exe strings: write at {o:X} (+{k}) is not a string, glyph slot or pointer')
        if by == 'pair glyphs' and not in_glyphs:
            ERR.append(f'pair glyphs: write at {o:X} outside the glyph table')
        n += 1
    print(f'EXE: {n} logged writes')


if __name__ == '__main__':
    if sys.argv[1:]:
        sys.exit(__doc__)
    ERR += [f'overflow (left Japanese): {e}' for e in (ROOT / 'build/overflow.txt').read_text('utf-8').splitlines()]
    for d in (1, 2):
        leaves(d)
    control_codes()
    exe_writes()
    for e in ERR[:40]:
        print('ERROR', e)
    print('romcheck ok' if not ERR else f'{len(ERR)} errors')
    sys.exit(1 if ERR else 0)
