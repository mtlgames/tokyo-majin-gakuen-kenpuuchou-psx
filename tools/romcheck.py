"""Phase-7 ROM-level checks on the built discs (run after tools/build.py). Exit 1 on any failure.

    python -X utf8 tools/romcheck.py

- Overflow: build/overflow.txt (lines the encoders refused as too wide/long, left Japanese) must be empty.

- Disc leaves: dump build/tmgk-en-disc{1,2}.bin; the file set equals the original's, unchanged files are byte-identical,
  changed files equal build/files/ (what the build meant to write). ARCs keep their entry count; a scenario ARC changes
  only its text and flow entries, plus redrawn pictures (TIM).
- Scenario control codes: per script, the command lines (ASCII-only) are the same sequence, the name variables the
  same multiset, every terminator kind but the added box break 'wc' the same count; a flow changes only inside its
  choice slots.
- EXE: romdiff.py with build/writes-exe.txt (no overlapping or stray writes; direct writers log through font.put() with
  the bytes they expect, the string repacker and armips as their changed runs) and per-writer allowed regions
  (writer_regions(): tables, hook sites, namepairs.asm's armips listing; strings: pools, spare glyph slots, pointer
  immediates). No original branch or jump lands strictly inside a code write (TARGET_OK: checked by hand).
- Fails when build/ is older than script/en or tools/ (a stale build would pass).
"""
import bisect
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


def str_body(b):
    """A mixed-mode file (2336-byte sectors) without form-1 EDC/ECC: jPSXdec leaves them stale, mkpsxiso rewrites them."""
    return b''.join(b[i:i + 2056] if not b[i + 2] & 0x20 else b[i:i + 2332] for i in range(0, len(b), 2336))


def leaves(n):
    orig, built = ROOT / f'work/disc{n}/tree', ROOT / f'work/romcheck/disc{n}'
    if built.exists():
        subprocess.run(['cmd', '/c', 'rmdir', '/s', '/q', str(built)], check=True)
    # -s: the layout XML goes under work/, not into the cwd
    subprocess.run([MKPSX / 'dumpsxiso.exe', '-x', built, '-s', ROOT / f'work/romcheck/disc{n}.xml',
                    ROOT / f'build/tmgk-en-disc{n}.cue'], check=True, capture_output=True)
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
        if (str_body if p.endswith('.STR') else bytes)(new) != (str_body if p.endswith('.STR') else bytes)(
                want.read_bytes()):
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
    ti = TEXT_INDEX[Path(name.split(':', 1)[1]).as_posix()]
    text = {ti, ti - 1}     # text and flow (control_codes() reads the same indices)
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
    data = orig.read_bytes()
    slots = {font.offset(int.from_bytes(c.encode('cp932'), 'big')) for c in glyphs.POOL}
    base = font.LEVEL2 - font.EXE_BASE    # pool slots are level-2 glyphs: a write may span adjacent spare slots
    in_slot = lambda o, k: all(x - (x - base) % font.SIZE in slots for x in range(o, o + k))     # noqa: E731
    allowed = {by: merged(r) for by, r in writer_regions().items()}
    log = [(int(o, 16), len(a) // 2, by) for o, a, _, by in
           (line.split(' ', 3) for line in (ROOT / 'build/writes-exe.txt').read_text('utf-8').splitlines())]
    for o, k, by in log:
        if by == 'exe strings':
            g, n = font.GREEK_SPARE
            if any(p <= o and o + k <= q for p, q in exe.POOLS + ((g, g + n),)) or in_slot(o, k):
                continue
            w = int.from_bytes(data[o & ~3:(o & ~3) + 4], 'little')
            # a repointed reference: lui/addiu/ori immediate, or a pointer word in a table
            if o // 4 != (o + k - 1) // 4 or not (w >> 26 in (0x0F, 0x09, 0x0D, 0x08) or w >> 24 == 0x80):
                ERR.append(f'exe strings: write at {o:X} (+{k}) is not a string, glyph slot or pointer')
        elif by not in allowed:
            ERR.append(f'{by}: writer has no allowed regions in romcheck.py')
        elif not (any(p <= o and o + k <= q for p, q in allowed[by]) or by in SLOT_WRITERS and in_slot(o, k)):
            ERR.append(f'{by}: write at {o + font.EXE_BASE:X} (+{k}) outside its allowed regions')
    branch_targets(data, log, allowed['namepairs.asm'])
    print(f'EXE: {len(log)} logged writes, {len(allowed)} writers region-checked')


def merged(regions):
    out = []
    for p, q in sorted(regions):
        if out and p <= out[-1][1]:
            out[-1][1] = max(out[-1][1], q)
        else:
            out.append([p, q])
    return out


SLOT_WRITERS = {'pair glyphs', 'blood', 'statlabels'}   # writers that may fill spare pair-pool glyph slots


def writer_regions():
    """{writer: [(start, end) file offsets]}: the tables and hook sites each EXE writer may touch."""
    import build
    import emotions
    import statlabels as sl
    f = lambda a, n: (a - font.EXE_BASE, a - font.EXE_BASE + n)      # noqa: E731
    np = [f(font.LEVEL2 + r.start * font.SIZE, len(r) * font.SIZE) for r in font.NAME_RUNS] + \
         [f(font.HALF_REGION, font.HALF_SIZE)]
    # namepairs.asm: its glyph runs, plus every instruction armips emitted outside them (build/namepairs.lst)
    for line in (ROOT / 'build/namepairs.lst').read_text('utf-8-sig').splitlines():
        m = re.match(r'([0-9A-F]{8}) {4}(\S+)', line)
        if not m:
            continue
        a = int(m.group(1), 16)
        if not any(p <= a - font.EXE_BASE < q for p, q in np):
            if m.group(2).startswith('.'):
                ERR.append(f'namepairs.asm: data directive at {a:X} outside its glyph runs')
            np.append(f(a, 4))
    return {
        'emotions': [f(emotions.ADDR, 18)],
        'statlabels': [f(sl.ADDR_RANGE, 5), f(sl.ADDR_RESIST, 5), f(sl.MARKS_LUI, 8), f(sl.LABEL_U, 4)],
        'blood': [f(build.BLOOD_TABLE, 4 * len(build.BLOOD_OLD)), f(0x8002DE10, 8)],
        'map menu widths': [f(exe.MAP_MENU_WIDTHS, len(exe.MAP_MENU))],
        'chapter label': [f(0x80103C88, 3)],
        'formation count': [f(0x8002B454, 4), f(0x8002B464, 4)],
        'small digits': [f(font.SMALL_DIGITS, 10 * font.SIZE)],
        'EXE_PATCH': [f(a, 4) for a, _, _ in build.EXE_PATCH],
        'pair glyphs': [],
        'namepairs.asm': np,
    }


# branch targets inside a write span checked by hand: the span keeps an instruction at each target
TARGET_OK = {0x8002B61C: 'namepairs.asm stone texture u: instruction-for-instruction rewrite'}


def branch_targets(data, log, asm):
    """A code hook must not swallow a branch target: no branch or jump in the original EXE whose own word is kept may
    land strictly inside a code write span (not its first word)."""
    # string repointing rewrites single immediates; from the font tables (LEVEL1) on, the EXE is data. armips is
    # logged per changed byte run, so its spans are its listing's instruction blocks instead
    code = [(o, o + k) for o, k, by in log if by not in ('exe strings', 'namepairs.asm')] + \
        [tuple(r) for r in asm]
    code = [(o, e) for o, e in code if o < font.LEVEL1 - font.EXE_BASE]
    written = set()
    for o, k, _ in log:
        written.update(range(o // 4, (o + k + 3) // 4))
    starts = sorted(code)
    data_start = font.LEVEL1 - font.EXE_BASE
    hits = set()
    for pc in range(0x800, data_start, 4):
        if pc // 4 in written:
            continue
        w = int.from_bytes(data[pc:pc + 4], 'little')
        op = w >> 26
        if op in (2, 3):
            t = ((pc + font.EXE_BASE + 4) & 0xF0000000 | (w & 0x3FFFFFF) << 2) - font.EXE_BASE
        elif op in (1, 4, 5, 6, 7, 20, 21, 22, 23):
            t = pc + 4 + ((w & 0xFFFF) ^ 0x8000) * 4 - 0x20000
        else:
            continue
        i = bisect.bisect_left(starts, (t, 0)) - 1     # the last span starting strictly before t
        if i >= 0 and t < starts[i][1]:
            hits.add((t + font.EXE_BASE, pc + font.EXE_BASE))
    for t, pc in sorted(hits):
        if t not in TARGET_OK:
            ERR.append(f'branch at {pc:X} lands inside a code write at {t:X} (hook swallows a target)')
    print(f'branch targets: {len(hits)} inside code writes, all checked' if all(t in TARGET_OK for t, _ in hits)
          else f'branch targets: {len(hits)} inside code writes')


if __name__ == '__main__':
    if sys.argv[1:]:
        sys.exit(__doc__)
    TEXT_INDEX = {path: ti for _, path, _, ti in sc.scripts()}
    built = min((ROOT / f'build/tmgk-en-disc{d}.bin').stat().st_mtime for d in (1, 2))
    src = max(p.stat().st_mtime for g in ('script/en/*.json', 'tools/*.py', 'tools/*.asm', 'tools/*.tbl')
              for p in ROOT.glob(g) if p.name not in ('romcheck.py', 'check.py'))
    if src > built:
        sys.exit('romcheck: build/ is older than script/en or tools/: run tools/build.py first')
    ERR += [f'overflow (left Japanese): {e}' for e in (ROOT / 'build/overflow.txt').read_text('utf-8').splitlines()]
    for d in (1, 2):
        leaves(d)
    control_codes()
    exe_writes()
    for e in ERR[:40]:
        print('ERROR', e)
    print('romcheck ok' if not ERR else f'{len(ERR)} errors')
    sys.exit(1 if ERR else 0)
