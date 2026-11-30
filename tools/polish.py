r"""Polish pass helper for docs/polish.md (unticked `- [ ]` lines).

  split N   -> work/polish/gNN.txt: the unticked lines, grouped by the script file they name (a line with no
              file id takes the previous line's), whole files per group, ~equal sizes. Each line keeps its
              polish.md line number: `L<n>\t<text>`.
  tick F..  -> apply verdict files (`L<n>\tfixed: ...` or `L<n>\twaived: ...`, one per line) to polish.md.
  stats     -> unticked count.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POLISH = ROOT / 'docs/polish.md'
OUT = ROOT / 'work/polish'
FILE_RE = re.compile(r'\b(S\d\d_[\dA]|TALK|ITEM|COMBO|EVENT|EXE|CHOICE)\b')


def unticked():
    lines = POLISH.read_text(encoding='utf8').split('\n')
    cur, out = None, []
    for n, line in enumerate(lines, 1):
        m = FILE_RE.search(line)
        if m and line.startswith('- ['):
            cur = m.group(1)
        if line.startswith('- [ ]'):
            out.append((n, cur, line))
    return out


def split(k):
    by = {}
    for n, f, line in unticked():
        by.setdefault(f, []).append((n, line))
    groups = [[] for _ in range(k)]
    for f in sorted(by, key=lambda f: -len(by[f])):
        min(groups, key=len).extend(by[f])
    OUT.mkdir(parents=True, exist_ok=True)
    for i, g in enumerate(groups, 1):
        files = sorted({f for n, f, _ in unticked() if n in {x for x, _ in g}}, key=str)
        (OUT / f'g{i:02d}.txt').write_text(
            f'# files: {" ".join(map(str, files))}\n' + ''.join(f'L{n}\t{t}\n' for n, t in sorted(g)), encoding='utf8')
        print(f'g{i:02d}: {len(g)} lines, files {" ".join(map(str, files))}')


def tick(paths):
    lines = POLISH.read_text(encoding='utf8').split('\n')
    done = 0
    for p in paths:
        for row in Path(p).read_text(encoding='utf8').splitlines():
            m = re.match(r'L(\d+)\t((?:fixed|waived)\b.*)', row)
            if not m:
                continue
            i = int(m.group(1)) - 1
            assert lines[i].startswith('- [ ] '), (p, row)
            lines[i] = f'- [x] {m.group(2).strip()} -- ' + lines[i][6:]
            done += 1
    POLISH.write_text('\n'.join(lines), encoding='utf8')
    print(f'ticked {done}; {len(unticked())} left')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'split':
        split(int(sys.argv[2]))
    elif cmd == 'tick':
        tick(sys.argv[2:])
    else:
        print(len(unticked()), 'unticked')
