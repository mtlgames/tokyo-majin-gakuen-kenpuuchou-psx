"""Story pass: turn reports into verdicts and polish lines.

    python -X utf8 tools/debug/story_collect.py S01-1 ...   (ids with a report in work/qa/story/reports)

Writes work/qa/story/verdicts/<id>.tsv (`id<TAB>ok|issue<TAB>note`, from the Assessment), appends the Minors to
docs/polish.md as `- [ ] <line>` under "## Story pass", and prints the Critical/Important sections to fix.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ST = ROOT / 'work/qa/story'
ID = re.compile(r'(S\d\d_[0-9A-Z]+|TALK|ITEM|COMBO|EVENT|CHOICE|EXE)-|\b\d{4}\b')


def section(text, name):
    m = re.search(rf'#### {name}[^\n]*\n(.*?)(?=\n####|\n##+ |\Z)', text, re.S)
    return [l[2:].strip() for l in (m.group(1) if m else '').splitlines() if l.startswith('- ')]


def main(ids):
    polish = (ROOT / 'docs/polish.md').read_text('utf-8')
    add = []
    (ST / 'verdicts').mkdir(exist_ok=True)
    for i in ids:
        t = (ST / f'reports/{i}.md').read_text('utf-8')
        a = re.search(r'##+ Assessment\s*\n+\s*`?(ok|issue)`?\s*[-:]*\s*(.*)', t)
        assert a, f'{i}: no Assessment'
        word = a.group(1)
        print(f'== {i}: {word} - {a.group(2)[:150]}')
        for sev in ('Critical', 'Important'):
            for l in section(t, sev):
                if not l.lower().startswith('none'):
                    print(f'  {sev[0]} {l}')
        for l in section(t, 'Minor'):
            # no line id = the reviewer's praise/summary bullet, not a task
            # re-reviews also list changed lines that read fine: a task has `ID - JP - problem - fix` or a "Suggest"
            if (l.lower().startswith('none') or l in polish or not ID.search(l)
                    or not re.search(r' [-—] |Suggest', l)):
                continue
            add.append(f'- [ ] {l}')
        (ST / f'verdicts/{i}.tsv').write_text(f'{i}\t{word}\t{a.group(2).strip()[:200]}\n', 'utf-8')
    if add:
        if '## Story pass' not in polish:
            polish = polish.rstrip('\n') + '\n\n## Story pass (Minors from the chapter reviews)\n'
        (ROOT / 'docs/polish.md').write_text(polish.rstrip('\n') + '\n' + '\n'.join(add) + '\n', 'utf-8',
                                             newline='\n')
    print(f'{len(add)} Minors -> docs/polish.md')


if __name__ == '__main__':
    main(sys.argv[1:])
