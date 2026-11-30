"""Story pass: one review_agent.py run per chapter file, 4 at a time -> work/qa/story/reports/<id>.md.

    python -X utf8 tools/debug/story_review.py S01-1 S01-2 ...    (ids = qa_gate.py todo output)
"""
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


def review(i):
    old = REP / f'{i}.md'
    if old.exists():  # keep earlier passes' reports (their Importants) as <id>.rN.md
        n = 1
        while (REP / f'{i}.r{n}.md').exists():
            n += 1
        old.rename(REP / f'{i}.r{n}.md')
    for attempt in range(5):  # 0xC0000142 = process start failed (Windows, busy machine): wait and retry
        with open(REP / f'{i}.log', 'w', encoding='utf-8') as log:
            r = subprocess.run([sys.executable, '-X', 'utf8', f'{SK}/scripts/review_agent.py', 'claude',
                                '--out', str(REP / f'{i}.md')], input=(PROMPT + (RE if (REP.parent / f'diffs/{i}.diff').exists() else '')).format(id=i), text=True,
                               encoding='utf-8', stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        if r.returncode != 0xC0000142:
            break
        time.sleep(60)
    print(i, 'exit', r.returncode, flush=True)


if __name__ == '__main__':
    REP.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:  # 3-4 at once hit 0xC0000142 (process start failed) on Windows
        list(ex.map(review, sys.argv[1:]))
