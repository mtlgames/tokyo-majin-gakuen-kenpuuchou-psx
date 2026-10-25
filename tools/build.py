"""Build the patched discs: build/tmgk-en-disc{1,2}.bin/.cue.

    python -X utf8 tools/build.py [--disc 1|2] [--identity]
Steps: check rom.sha1; unpack each disc once (dumpsxiso -> work/discN/tree + layout.xml); write changed files to
build/files/discN/<path>; rebuild with mkpsxiso from a layout whose changed files point at build/files.
--identity builds with no changes and asserts the original SHA-1 (phase 3 test; ~1 min per disc).
"""
import argparse
import hashlib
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


def unpack(n):
    work = ROOT / f'work/disc{n}'
    if not (work / 'layout.xml').is_file():
        work.mkdir(parents=True, exist_ok=True)
        subprocess.run([MKPSX / 'dumpsxiso.exe', '-x', work / 'tree', '-s', work / 'layout.xml', ROOT / CUE[n]],
                       check=True, capture_output=True)
    return work


def changes(n, tree):
    """{disc path ('DATA/A1/S01_1.ARC'): new bytes}. Patchers plug in here."""
    return {}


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
    a = ap.parse_args()
    check_rom.check()
    for n in [a.disc] if a.disc else [1, 2]:
        build(n, a.identity)
