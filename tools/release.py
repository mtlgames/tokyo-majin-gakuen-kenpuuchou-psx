"""Release: build, gate, patch, verify, zip. Stops at the first failure. Never publishes.

    python -X utf8 tools/release.py [--version 1.0] [--force] [--skip-smoke]

Steps: build both discs -> tools/check.py (tests, lint, box gate, romcheck) -> smoke both discs -> jp_left.py on every
changed file (Japanese left must be listed in docs/jp_left.tsv) -> story chapters regenerated (tools/story.py, qa_gate
init) -> qa_gate.py check on every work/qa/**/manifest.tsv (its .build record must name build/) -> textcover.py ->
boxes (check.py) -> docs/polish.md fully ticked -> no template placeholder in README.md / docs/release-readme.txt -> no
marker text in the build (debug off) -> xdelta3 per .bin -> re-apply to the original, compare SHA-1 -> patchaudit.py
(no original data carried) -> zip (patches + README.txt, stored) in release/. Refuses to overwrite release/<version>
without --force.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from skill import SKILL  # noqa: E402

ROMS = {1: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You)',
        2: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In)'}
PY = [sys.executable, '-X', 'utf8']
# what each disc's patch may carry of its own (patchaudit.py). D47: the re-encoded movies with English captions are
# allowed (2026-12-13: disc 1 57.1 MB, MAJINKOU/MAJINOP; disc 2 85.1 MB, MAJINEND/MAJINPRM), so just above that
MAX_CARRY_MB = {1: 60, 2: 88}


def step(name, cmd, **kw):
    print(f'== {name}', flush=True)
    r = subprocess.run(cmd, cwd=ROOT, **kw)
    if r.returncode:
        sys.exit(f'release stopped: {name} failed (exit {r.returncode})')


def hashes(p):
    data = Path(p).read_bytes()
    return {'size': len(data), 'crc32': f'{zlib.crc32(data):08x}', 'md5': hashlib.md5(data).hexdigest(),
            'sha1': hashlib.sha1(data).hexdigest()}


def jp_left():
    """Both EXEs vs the original: Japanese runs left untouched must be listed in docs/jp_left.tsv (why only the EXEs:
    see its header)."""
    known = {}
    for row in (ROOT / 'docs/jp_left.tsv').read_text(encoding='utf8').splitlines():
        if row and not row.startswith('#'):
            path, n, _ = row.split('\t', 2)
            known[path] = int(n)
    bad = []
    for f in sorted((ROOT / 'build/files').glob('disc*/SLPS_*')):
        rel = f.relative_to(ROOT / 'build/files').as_posix()
        disc, sub = rel.split('/', 1)
        orig = ROOT / 'work' / disc / 'tree' / sub
        r = subprocess.run(PY + [f'{SKILL}/scripts/jp_left.py', f, '--orig', orig, '--sjis', '--limit', '0'],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf8')
        n = sum(1 for ln in r.stdout.splitlines() if re.match(r'\s*0x[0-9a-fA-F]+', ln))
        if n > known.get(rel, 0):
            bad.append(f'{rel}: {n} runs (allowed {known.get(rel, 0)})')
    if len(known) != len(list((ROOT / 'build/files').glob('disc*/SLPS_*'))):
        bad.append('docs/jp_left.tsv and build/files disagree on the EXE list')
    if bad:
        sys.exit('release stopped: unlisted Japanese left:\n  ' + '\n  '.join(bad))
    print('== jp_left ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--version', default='1.0')
    ap.add_argument('--force', action='store_true', help='overwrite an existing release/<version>')
    ap.add_argument('--skip-smoke', action='store_true', help='(dry runs only) skip the emulator boots')
    a = ap.parse_args()
    out = ROOT / 'release' / a.version
    if out.exists() and not a.force:
        sys.exit(f'{out} exists: pass --force to overwrite')

    step('build', PY + ['tools/build.py'])
    step('check', PY + ['tools/check.py'])
    if not a.skip_smoke:
        for n in (1, 2):
            step(f'smoke disc {n}', PY + [f'{SKILL}/scripts/emu.py', f'build/tmgk-en-disc{n}.cue', '--out',
                                          f'work/qa/release-smoke{n}', '--route', 'tools/routes/boot.txt', '--smoke'])
    jp_left()
    # story pass: regenerate the chapter files from the current script, so a chapter edited since review fails
    if (ROOT / 'work/qa/story/manifest.tsv').exists():
        step('story chapters', PY + ['tools/story.py'])
        step('story manifest', PY + [f'{SKILL}/scripts/qa_gate.py', 'init', 'work/qa/story/manifest.tsv',
                                     'work/qa/story/chapters', '--glob', '*.txt'])
    builds = {(ROOT / f'build/tmgk-en-disc{n}{x}').resolve() for n in (1, 2) for x in ('.bin', '.cue')}
    for m in sorted((ROOT / 'work/qa').rglob('manifest.tsv')):
        rec = m.with_name('manifest.tsv.build')  # a tour recorded on a frozen ROM copy would pass every later build
        if rec.exists():
            named = (m.parent / rec.read_text(encoding='utf8').rstrip('\n').split('\t', 1)[-1]).resolve()
            if named not in builds:
                sys.exit(f'release stopped: {rec.relative_to(ROOT)} names {named}, not build/tmgk-en-disc*.bin')
        step(f'qa_gate {m.relative_to(ROOT).as_posix()}',
             PY + [f'{SKILL}/scripts/qa_gate.py', 'check', m, m.parent / 'verdicts'])
    # the cover logs hold addresses of the build they ran on; text edits since move addresses, not reachability,
    # so check them against that build's table (work/qa/strings_cover.tsv) and require the same message ids
    ids = lambda p: {l.split('\t')[0] for l in (ROOT / p).read_text(encoding='utf8').splitlines() if l.strip()}
    if ids('work/qa/strings_cover.tsv') != ids('build/strings.tsv'):
        sys.exit('release stopped: message ids differ from the coverage build: re-run coverage')
    step('textcover', PY + [f'{SKILL}/scripts/textcover.py', 'work/qa/cover', 'work/qa/strings_cover.tsv'])
    step('polish', PY + ['-c', 'import sys; sys.path.insert(0, "tools"); import polish; '
                         'n = len(polish.unticked()); print(n, "unticked"); sys.exit(n > 0)'])
    sys.path.append(f'{SKILL}/scripts/hooks')
    from guard_bash import PLACEHOLDER  # the template's placeholders, kept in one place by the skill
    for name in ('README.md', 'docs/release-readme.txt'):
        left = sorted(set(PLACEHOLDER.findall((ROOT / name).read_text(encoding='utf8'))))
        if left:
            sys.exit(f'release stopped: {name} still has template placeholders: {left[:8]}')
    if 'marker text' in (ROOT / 'build/strings.tsv').read_text(encoding='utf8'):
        sys.exit('release stopped: marker text in the build (built with --marker?)')

    out.mkdir(parents=True, exist_ok=True)
    patches, info = [], {}
    for n in (1, 2):
        orig, built = ROOT / f'{ROMS[n]}.bin', ROOT / f'build/tmgk-en-disc{n}.bin'
        patch = out / f'TMGK_EN_v{a.version}_Disc{n}.xdelta'
        patch.unlink(missing_ok=True)
        size = orig.stat().st_size
        # -W 16 MiB (max input window): with the default 8 MiB, disc 2 re-added 67 SYSTEM.ARC sectors the original holds
        step(f'xdelta disc {n}', ['xdelta3', '-e', '-9', '-W', str(1 << 24), '-B', str(size), '-s', orig, built, patch])
        check = out / f'check{n}.bin'
        step(f're-apply disc {n}', ['xdelta3', '-d', '-f', '-B', str(size), '-s', orig, patch, check])
        info[n] = (hashes(orig), hashes(built))
        if hashes(check)['sha1'] != info[n][1]['sha1']:
            sys.exit(f'release stopped: disc {n} patch does not reproduce the build')
        check.unlink()
        # no original data in the patch, verbatim or moved and re-encoded; raising the limit is the owner's ruling
        step(f'patchaudit disc {n}', PY + [f'{SKILL}/scripts/patchaudit.py', orig, patch, '--built', built,
                                           '--max-carry', str(MAX_CARRY_MB[n]), '--xdelta', shutil.which('xdelta3')])
        patches.append(patch)

    text = (ROOT / 'docs/release-readme.txt').read_text(encoding='utf8').replace('{version}', a.version)
    for n, (o, b) in info.items():
        for k in o:
            text = text.replace(f'{{orig{n}_{k}}}', str(o[k])).replace(f'{{built{n}_{k}}}', str(b[k]))
    if left := sorted(set(re.findall(r'\{[A-Za-z][A-Za-z0-9_]*\}|@[A-Z][A-Z0-9_]*@', text))):
        sys.exit(f'release stopped: docs/release-readme.txt has unfilled fields {left}')
    (out / 'README.txt').write_text(text, encoding='utf8', newline='\r\n')
    z = out / f'TMGK_EN_v{a.version}.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as zf:
        for p in patches + [out / 'README.txt']:
            zf.write(p, p.name)
    with zipfile.ZipFile(z) as zf:
        assert sorted(zf.namelist()) == sorted(p.name for p in patches + [out / 'README.txt']), zf.namelist()
    for n, (o, b) in info.items():
        print(f'disc {n}: built sha1 {b["sha1"]} crc32 {b["crc32"]}')
    print(f'release ok: {z} ({z.stat().st_size:,} bytes). Not published.')


if __name__ == '__main__':
    main()
