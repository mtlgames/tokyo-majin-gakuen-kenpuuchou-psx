"""The one-command check (the pre-commit hook runs this). Usage: python -X utf8 tools/check.py [--full]

1. tests/test_*.py
2. text lint (`batches.py check --current`) over the batches holding a script/en file changed against HEAD (staged
   or not); --full: all batches (~10 min).
3. box gate (tools/boxes_export.py: every line per text group within its measured box, docs/boxes.tsv)
4. tools/romcheck.py when build/ is newer than script/en and tools/ (else it says the build is stale and is skipped:
   build, then run it).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))


def run(*cmd):
    return subprocess.run([sys.executable, '-X', 'utf8', *map(str, cmd)], cwd=ROOT, capture_output=True, text=True)


for t in sorted((ROOT / 'tests').glob('test_*.py')):
    r = run(t)
    if r.returncode:
        sys.exit(f'{t.relative_to(ROOT)} failed:\n{r.stdout}{r.stderr}')

import batches  # noqa: E402

names = sorted(p.stem for p in (ROOT / 'work/tl').glob('b*.tsv') if p.stem[1:].isdigit())
if '--full' not in sys.argv:
    diff = subprocess.run(['git', 'diff', 'HEAD', '--name-only', '--', 'script/en'], cwd=ROOT, capture_output=True,
                          text=True).stdout.split()
    changed = {Path(p).stem for p in diff}
    names = [b for b in names if changed & {batches.file_of(row[0]) for row in batches.read_in(b)}]
if names:
    r = run(ROOT / 'tools/batches.py', 'check', *names, '--current')
    if r.returncode:
        errs = '\n'.join(l for l in r.stdout.splitlines() if l.startswith('ERROR'))  # notes bury them
        sys.exit(f'text lint failed:\n{errs or r.stdout[-3000:]}\n{r.stderr[-2000:]}')
print(f'lint: {len(names)} batches')

r = run(ROOT / 'tools/boxes_export.py')
if r.returncode:
    sys.exit(f'box gate failed:\n{r.stdout[-3000:]}{r.stderr[-2000:]}')
print('boxes ok')

if (ROOT / 'build/tmgk-en-disc2.bin').exists():
    r = run(ROOT / 'tools/romcheck.py')
    if r.returncode and 'older than' in r.stdout + r.stderr:
        print('romcheck skipped: build/ is stale (run tools/build.py, then tools/romcheck.py)')
    elif r.returncode:
        sys.exit(f'romcheck failed:\n{r.stdout[-3000:]}{r.stderr[-2000:]}')
    else:
        print('romcheck ok')
print('check ok')
