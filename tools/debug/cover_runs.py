"""Text-coverage gap runs: start a cover warp at the text label of each line not shown yet.

    python -X utf8 tools/debug/cover_runs.py [--rounds 3] [--per 4] [--frames 20000] [-j 4] [--scenes 21_3,21_1]
    python -X utf8 tools/debug/cover_runs.py --plan            # print the runs the next round would make

Reads every log.txt under work/qa/cover* ("TEXT <key>" lines, "TAB <script> <label> <offset>" from
textcover_poll.lua) against build/strings.tsv. Per scene, the unshown lines map to labels (last TAB offset <= the
line's); each round runs up to --per untried labels per scene (`warp.py SCENE --cover --start L`, out
work/qa/cover/<scene>_L<L>), then re-reads the logs. A label is tried once (its run dir exists). Scenes whose script
never logged a TAB (parser never ran: S25/S26 side stories) are listed and skipped.
"""
import argparse
import re
import sys
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/debug'))
import warp  # noqa: E402

OUT = 'work/qa/cover'


def logs():
    shown, tabs = set(), defaultdict(dict)
    for p in ROOT.glob('work/qa/cover*/*/log.txt'):
        for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('TEXT '):
                shown.add(line[5:].strip().upper())
            elif line.startswith('TAB '):
                _, name, k, off = line.split()
                tabs[name.upper()][int(k)] = int(off, 16)
    return shown, tabs


def plan(per):
    shown, tabs = logs()
    todo, notab = {}, set()
    for line in (ROOT / 'build/strings.tsv').read_text(encoding='utf-8').splitlines():
        sid, key = line.split('\t')[:2]
        m = re.match(r'S(\d\d)_(\d)-', sid)
        if not m or key.upper() in shown:
            continue
        scene = f'{m[1]}_{m[2]}'
        name, off = key[:9].upper(), int(key[9:], 16)
        if name not in tabs:   # no TAB yet: label 0 (the scene's own start) logs it
            if not (ROOT / OUT / f'{scene}_L0').exists():
                todo[scene] = [0]
            notab.add(scene)
            continue
        labs = sorted(tabs[name].items(), key=lambda kv: kv[1])
        i = bisect_right([o for _, o in labs], off) - 1
        if i < 0:
            continue
        lab = labs[i][0]
        if (ROOT / OUT / f'{scene}_L{lab}').exists():
            continue
        todo.setdefault(scene, [])
        if lab not in todo[scene] and len(todo[scene]) < per:
            todo[scene].append(lab)
    return todo, notab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--per', type=int, default=4)
    ap.add_argument('--frames', type=int, default=20000)
    ap.add_argument('--scenes', help='comma list, default every scene with gaps')
    ap.add_argument('-j', type=int, default=4)
    ap.add_argument('--plan', action='store_true')
    a = ap.parse_args()
    for r in range(a.rounds):
        todo, notab = plan(a.per)
        if a.scenes:
            todo = {s: v for s, v in todo.items() if s in a.scenes.split(',')}
        jobs = [(s, k) for s, ks in sorted(todo.items()) for k in ks]
        print(f'round {r + 1}: {len(jobs)} runs over {len(todo)} scenes; no TAB (parser never ran): '
              f'{" ".join(sorted(notab)) or "-"}', flush=True)
        if a.plan or not jobs:
            print(' '.join(f'{s}:{k}' for s, k in jobs))
            return
        with ThreadPoolExecutor(a.j) as ex:
            for s, ok, tail in ex.map(lambda j: warp.run(j[0], a.frames, 'build/tmgk-en-disc{disc}.cue', every=a.frames // 4,
                                                         out=OUT, cover=True, start=j[1]), jobs):
                if not ok:
                    print(s, 'FAIL', *tail, flush=True)


if __name__ == '__main__':
    main()
