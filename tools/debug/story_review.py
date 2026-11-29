"""Story pass: one review_agent.py run per chapter file, 4 at a time -> work/qa/story/reports/<id>.md.

    python -X utf8 tools/debug/story_review.py S01-1 S01-2 ...    (ids = qa_gate.py todo output)
"""
import subprocess
import sys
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


def review(i):
    old = REP / f'{i}.md'
    if old.exists():  # keep earlier passes' reports (their Importants) as <id>.rN.md
        n = 1
        while (REP / f'{i}.r{n}.md').exists():
            n += 1
        old.rename(REP / f'{i}.r{n}.md')
    with open(REP / f'{i}.log', 'w', encoding='utf-8') as log:
        r = subprocess.run([sys.executable, '-X', 'utf8', f'{SK}/scripts/review_agent.py', 'claude',
                            '--out', str(REP / f'{i}.md')], input=PROMPT.format(id=i), text=True,
                           encoding='utf-8', stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
    print(i, 'exit', r.returncode, flush=True)


if __name__ == '__main__':
    REP.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:  # 4 at once hit 0xC0000142 (process start failed) on Windows
        list(ex.map(review, sys.argv[1:]))
