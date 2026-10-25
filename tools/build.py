"""Build the patched discs: build/tmgk-en-disc{1,2}.bin/.cue.

    python -X utf8 tools/build.py [--disc 1|2] [--identity]
Steps: check rom.sha1; unpack each disc once (dumpsxiso -> work/discN/tree + layout.xml); write changed files to
build/files/discN/<path>; rebuild with mkpsxiso from a layout whose changed files point at build/files.
--identity builds with no changes and asserts the original SHA-1 (phase 3 test; ~1 min per disc).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import check_rom

MKPSX = ROOT / 'tools/mkpsxiso/mkpsxiso-2.30-win64'
CUE = {1: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).cue',
       2: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In).cue'}
SHA1 = {1: 'd070def2df83851bcd6ba9b906e631eb7fb679a4', 2: 'b52c7a92c156e0561f2762c4680ab7a090facc82'}
# (RAM address, original word, new word) in SLPS_014.32 (docs/re/text.md)
EXE_PATCH = []


def unpack(n):
    work = ROOT / f'work/disc{n}'
    if not (work / 'layout.xml').is_file():
        work.mkdir(parents=True, exist_ok=True)
        subprocess.run([MKPSX / 'dumpsxiso.exe', '-x', work / 'tree', '-s', work / 'layout.xml', ROOT / CUE[n]],
                       check=True, capture_output=True)
    return work


MARKER = False      # --marker: untranslated messages show their id (phase 5 marker build)
_ALL = None


def _all():
    """{disc path: bytes} for every changed file on either disc, computed once so both discs share pair codes."""
    global _ALL
    if _ALL is not None:
        return _ALL
    import arc
    import font
    import glyphs
    import scenario as sc
    sp, out, errors = sc.speakers(), {}, []
    f = ROOT / 'script/en/CHOICE.json'
    choice_en = json.loads(f.read_text('utf-8')) if f.exists() else {}

    def enc_choice(cid, _):
        text = choice_en.get(cid) or (cid[-3:] if MARKER else None)
        return None if text is None else glyphs.encode(text)
    for sid, path, ents, ti in sc.scripts():
        f = ROOT / 'script/en' / f'{sid}.json'
        en = json.loads(f.read_text('utf-8')) if f.exists() else {}

        def enc(m):
            text = en.get(m.id) or (f'{m.id[-4:]} {sid} marker text' if MARKER else None)
            if text is None:
                return None
            try:
                return sc.encode_en(m, text, sp)
            except ValueError as e:
                errors.append(str(e))
                return None
        old = sc.text_of(ents[ti])
        new = sc.rebuild(old, sid, enc)
        try:
            flow = sc.patch_choices(ents[ti - 1], sid, enc_choice)
        except ValueError as e:
            errors.append(str(e))
            flow = ents[ti - 1]
        if new != old or flow != ents[ti - 1]:
            ents = list(ents)
            ents[ti], ents[ti - 1] = new, flow
            out[path] = arc.build(ents, arc.SECTOR)       # every scenario ARC header is one sector
    import combo
    import event
    import item
    import talk
    tables = [  # (module, script/en name, marker text, encoder)
        (talk, 'TALK', lambda m: m['id'][5:] if m['kind'] == 'choice' else f'{m["id"]} marker',
         lambda m, t: talk.rows_en(m, t, sp)),
        # shortcut: the half-width-kana readings stay Japanese until a screen showing them is found
        (event, 'EVENT', lambda m: None if m['field'].endswith('kana') else m['id'][-4:], event.encode_en),
        (item, 'ITEM', lambda m: f'{m["id"]} marker', item.encode_en),
        (combo, 'COMBO', lambda m: f'{m["id"][6:]} marker', combo.encode_en)]
    for mod, name, marker, encode in tables:
        f = ROOT / 'script/en' / f'{name}.json'
        en = json.loads(f.read_text('utf-8')) if f.exists() else {}
        (ents, _), new = mod.load(), {}
        for m in mod.parse(ents):
            text = en.get(m['id']) or (marker(m) if MARKER else None)
            if text is not None:
                try:
                    new[m['id']] = encode(m, text)
                except ValueError as e:
                    errors.append(str(e))
        if new:
            out[mod.PATH] = mod.rebuild(ents, new)
    if errors:
        print(f'{len(errors)} messages left Japanese (overflow):', *errors[:20], sep='\n  ')
    exe = bytearray((ROOT / 'work/disc1/tree/SLPS_014.32').read_bytes())
    for addr, old, new in EXE_PATCH:
        o = addr - font.EXE_BASE
        assert exe[o:o + 4] == old.to_bytes(4, 'little'), hex(addr)
        exe[o:o + 4] = new.to_bytes(4, 'little')
    for pair, ch in glyphs.PAIRS.items():
        o = font.offset(int.from_bytes(ch.encode('cp932'), 'big'))
        exe[o:o + font.SIZE] = font.pack(glyphs.pair_rows(pair))
    out['SLPS_014.32'] = out['SLPS_014.33'] = bytes(exe)
    print(len(glyphs.PAIRS), 'letter pairs of', len(glyphs.POOL))
    _ALL = out
    return out


def changes(n, tree):
    """{disc path ('DATA/A1/S01_1.ARC'): new bytes} for the files this disc holds."""
    return {p: d for p, d in _all().items() if (tree / p).is_file()}


def layout(work, files):
    """The dumped layout with each changed file's source pointed at its built copy."""
    xml = (work / 'layout.xml').read_text(encoding='utf-8')
    xml = xml.replace('source="tree"', f'source="{(work / "tree").as_posix()}"')
    xml = re.sub(r'<license file="tree/', f'<license file="{(work / "tree").as_posix()}/', xml)
    stack, out = [], []
    for line in xml.splitlines():
        m = re.match(r'\s*<dir name="([^"]+)"', line)
        if m:
            stack.append(m.group(1))
        elif re.match(r'\s*</dir>', line):
            stack.pop()
        m = re.match(r'(\s*<file name="([^"]+)")(.*)', line)
        if m and '/'.join(stack + [m.group(2)]) in files:
            line = f'{m.group(1)} source="{files["/".join(stack + [m.group(2)])].as_posix()}"{m.group(3)}'
        out.append(line)
    return '\n'.join(out) + '\n'


def build(n, identity=False):
    work = unpack(n)
    out = ROOT / 'build'
    out.mkdir(exist_ok=True)
    files = {}
    for path, data in ({} if identity else changes(n, work / 'tree')).items():
        f = out / f'files/disc{n}' / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        files[path] = f
    xml = out / f'disc{n}.xml'
    xml.write_text(layout(work, files), encoding='utf-8')
    name = 'identity' if identity else 'tmgk-en'
    bin_, cue = out / f'{name}-disc{n}.bin', out / f'{name}-disc{n}.cue'
    subprocess.run([MKPSX / 'mkpsxiso.exe', '-y', '-q', '-o', bin_, '-c', cue, xml], check=True, cwd=work)
    if identity:
        with open(bin_, 'rb') as f:
            got = hashlib.file_digest(f, 'sha1').hexdigest()
        assert got == SHA1[n], f'disc {n} identity build differs: {got}'
        print(f'disc {n}: identical')
    print(bin_, len(files), 'files changed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--disc', type=int, choices=(1, 2))
    ap.add_argument('--identity', action='store_true')
    ap.add_argument('--marker', action='store_true', help='untranslated messages show their id (debug only)')
    a = ap.parse_args()
    MARKER = a.marker
    check_rom.check()
    for n in [a.disc] if a.disc else [1, 2]:
        build(n, a.identity)
