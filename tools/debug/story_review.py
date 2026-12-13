"""Story pass: one review_agent.py run per chapter file, 4 at a time -> work/qa/story/reports/<id>.md.

    python -X utf8 tools/debug/story_review.py S01-1 S01-2 ...    (ids = qa_gate.py todo output)
    Delta recheck (D48): add `--since <commit>` (lines whose English changed since then; none: verdict ok, no review);
    `--dry-run` prints each chapter's DELTA block instead.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip()
REP = ROOT / 'work/qa/story/reports'
PROMPT = """You are the story reviewer for this fan translation (repo root = cwd). Follow docs/story-reviewer-brief.md exactly.
Chapter file: work/qa/story/chapters/{id}.txt
Also read docs/synopsis.md, docs/style-reference.md and the rulings at the top of glossary.md.
Read the WHOLE chapter file (in passes with offset/limit) before judging. Return the report in the brief's format as
your final message, ending with the Assessment line.
"""
# re-review after a polish pass: work/qa/story/diffs/<id>.diff (diff -U1 old new chapter file) narrows the Minors
RE = """
This is a RE-REVIEW after a polish pass. work/qa/story/diffs/{id}.diff lists the lines changed since your last
review (- old, + new). Read the whole chapter as before, but report Minors ONLY for changed lines (a fix that reads
worse, breaks continuity, voice, a setup or callback, or a term). Critical/Important: anywhere in the chapter.
"""
DELTA = """
DELTA RECHECK (ruling D48): this chapter passed review at {since}, so judge only the lines changed since then (below,
id: old EN -> new EN): Critical/Important only for these lines, anything you notice on untouched lines under Minor,
and Assessment ok unless a changed line has a Critical or Important problem.
{rows}
"""


def changed(since):
    """id -> (old EN, new EN) for every script/en line whose English differs between <since> and the working tree."""
    names = subprocess.run(['git', 'diff', '--name-only', since, '--', 'script/en'], capture_output=True, text=True,
                           cwd=ROOT, check=True).stdout.split()
    out = {}
    for n in names:
        old = subprocess.run(['git', 'show', f'{since}:{n}'], capture_output=True, cwd=ROOT)
        old = json.loads(old.stdout) if old.returncode == 0 else {}
        new = json.loads((ROOT / n).read_text('utf-8')) if (ROOT / n).exists() else {}
        out.update({k: (old.get(k), new.get(k)) for k in old.keys() | new.keys() if old.get(k) != new.get(k)})
    return out


def delta_rows(i, ch):
    """`id: old -> new` for the changed lines of chapter file <i> (choice and TALK appendices too), in file order."""
    text = (REP.parent / 'chapters' / f'{i}.txt').read_text('utf-8')
    ids = dict.fromkeys(re.findall(r'^>> (\S+) \|', text, re.M))
    flat = lambda s: '(none)' if s is None else str(s).replace('\n', ' / ')
    return '\n'.join(f'{k}: {flat(ch[k][0])} -> {flat(ch[k][1])}' for k in ids if k in ch)


def review(i, since=None, ch=None, dry=False):
    extra = RE.format(id=i) if (REP.parent / f'diffs/{i}.diff').exists() else ''
    if since:  # D48: the delta block replaces the polish-pass re-review
        rows = delta_rows(i, ch)
        if dry:
            print(i, DELTA.format(since=since, rows=rows or '(no changed lines: verdict ok, no review)'), flush=True)
            return
        if not rows:
            (REP.parent / f'verdicts/{i}.tsv').write_text(f'{i}\tok\tdelta: no changed lines since {since}\n', 'utf-8')
            print(i, 'ok (no changed lines)', flush=True)
            return
        extra = DELTA.format(since=since, rows=rows)
    old = REP / f'{i}.md'
    if old.exists():  # keep earlier passes' reports (their Importants) as <id>.rN.md
        n = 1
        while (REP / f'{i}.r{n}.md').exists():
            n += 1
        old.rename(REP / f'{i}.r{n}.md')
    for attempt in range(5):  # 0xC0000142 = process start failed (Windows, busy machine): wait and retry
        with open(REP / f'{i}.log', 'w', encoding='utf-8') as log:
            r = subprocess.run([sys.executable, '-X', 'utf8', f'{SK}/scripts/review_agent.py', 'claude',
                                '--out', str(REP / f'{i}.md')], input=PROMPT.format(id=i) + extra, text=True,
                               encoding='utf-8', stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        if r.returncode != 0xC0000142:
            break
        time.sleep(60)
    print(i, 'exit', r.returncode, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--since', help='D48 delta recheck: review only lines changed since this commit')
    ap.add_argument('--dry-run', action='store_true', help='with --since: print the DELTA blocks, run nothing')
    a = ap.parse_args()
    if a.dry_run and not a.since:
        ap.error('--dry-run needs --since')
    since = a.since and subprocess.run(['git', 'rev-parse', '--short', a.since], capture_output=True, text=True,
                                       cwd=ROOT, check=True).stdout.strip()
    ch = changed(since) if since else None
    REP.mkdir(parents=True, exist_ok=True)
    (REP.parent / 'verdicts').mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as ex:  # 3-4 at once hit 0xC0000142 (process start failed) on Windows
        list(ex.map(lambda i: review(i, since, ch, a.dry_run), a.ids))
