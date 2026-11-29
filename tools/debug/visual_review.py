"""Visual QA without subagents: one review_agent.py run per qa_gate chunk -> work/qa/verdicts/<chunk>.tsv.

    python -X utf8 tools/debug/visual_review.py work/qa/chunks/chunk_<round>_000.txt ...   (qa_gate.py todo --out-dir)

The reviewer (claude, read-only: Read/Grep/Glob) follows docs/visual-qa-brief.md, but can't run sheet.py/inkbox.py,
so it reads the sheets at full size. Its last message must be the verdict TSV; lines that aren't "id<TAB>ok|issue<TAB>
note" for an id of the chunk are dropped, and a chunk with a missing id exits 1 (re-run it).
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip()
OUT = ROOT / 'work/qa/verdicts'
PROMPT = """You are the visual-QA reviewer for this fan translation (repo root = cwd). Follow docs/visual-qa-brief.md,
with two changes: you cannot run scripts (read sheets at full size with the Read tool; Read the JP sheet
work/qa/tour_jp/<scene>/sheet.png to compare when something looks wrong), and you cannot write files: your FINAL
message must be the verdict file itself, nothing else: one line per id below, `id<TAB>ok|issue<TAB>what and where`,
no header, no summary, no code fence.

Sheets (id<TAB>path):
{chunk}
"""


def review(chunk):
    chunk = Path(chunk)
    ids = [line.split('\t')[0] for line in chunk.read_text('utf-8').splitlines() if line.strip()]
    raw = OUT / f'{chunk.stem}.raw'
    with open(OUT / f'{chunk.stem}.log', 'w', encoding='utf-8') as log:
        subprocess.run([sys.executable, '-X', 'utf8', f'{SK}/scripts/review_agent.py', 'claude', '--out', str(raw)],
                       input=PROMPT.format(chunk=chunk.read_text('utf-8')), text=True, encoding='utf-8', stdout=log,
                       stderr=subprocess.STDOUT, cwd=ROOT)
    text = raw.read_text('utf-8') if raw.exists() else ''
    got = {}
    for line in text.splitlines():
        f = re.split(r'\t| {2,}', line.strip().strip('`'), maxsplit=2)
        if len(f) >= 2 and f[0] in ids and f[1] in ('ok', 'issue'):
            got[f[0]] = (f[1], f[2] if len(f) > 2 else '')
    (OUT / f'{chunk.stem}.tsv').write_text(''.join(f'{i}\t{v}\t{n}\n' for i, (v, n) in got.items()), 'utf-8')
    missing = [i for i in ids if i not in got]
    issues = [f'{i}: {n}' for i, (v, n) in got.items() if v == 'issue']
    print(chunk.stem, f'{len(got)}/{len(ids)}', 'missing ' + ','.join(missing) if missing else '',
          *issues, sep='\n  ', flush=True)
    return not missing


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:  # 4 at once hit 0xC0000142 (process start failed) on Windows
        sys.exit(0 if all(ex.map(review, sys.argv[1:])) else 1)
