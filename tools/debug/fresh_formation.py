"""Cold boot -> chapter 1's first formation screen on a build, for screens that need a state made on that build
(a savestate keeps the EXE: font, pair glyphs and EXE strings; docs/status.md Gotcha).

    python -X utf8 tools/debug/fresh_formation.py [--cue build/tmgk-en-disc1.cue]
-> work/states/01_formation-fresh.sstate (~10 min). Entry screens are passed with Start, circle, left, circle and
R1 only between them: circle on a name grid types into the name.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(subprocess.run([sys.executable, str(ROOT / 'tools/skill.py')], capture_output=True, text=True).stdout.strip())
ENTRY = '60 -;20 start;60 -;20 circle;60 -;20 left;60 -;20 circle;200 -'
CONFIRM = '20 left;60 -;20 circle;400 -'
STEPS = [  # (mash frames with R1, route) in order from the 01_1 warp
    (9000, None), (None, f'{ENTRY};{ENTRY};400 -'),           # name, reading
    (1000, None), (None, f'{ENTRY};600 -'),                     # nickname
    (500, None), (None, f'{ENTRY};{ENTRY};300 -'),              # hometown
    (500, None), (None, f'{ENTRY};{CONFIRM}'),                  # birthday
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cue', default='build/tmgk-en-disc1.cue')
    ap.add_argument('--save', default='work/states/01_formation-fresh.sstate',
                    help='e.g. work/states/01_formation-jp.sstate with the original disc as --cue')
    a = ap.parse_args()
    out = ROOT / 'work/qa/fresh' / Path(a.save).stem
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    keep = ROOT / 'work/states/01_1.sstate'   # warp --state-out writes here: keep the build's copy
    if keep.exists():
        shutil.copy(keep, out / 'keep.sstate')
    subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'tools/debug/warp.py'), '01_1', '--cue', a.cue,
                    '--state-out'], cwd=ROOT, check=True, capture_output=True)
    state = out / '01_1.sstate'
    shutil.move(keep, state)
    if (out / 'keep.sstate').exists():
        shutil.move(out / 'keep.sstate', keep)
    steps = STEPS + [(100000, 'r1+circle')]
    for k, (frames, route) in enumerate(steps):
        nxt = out / f'{k}.sstate'
        cmd = [sys.executable, '-X', 'utf8', str(SKILL / 'scripts/emu.py'), a.cue, '--out', str(out / str(k)),
               '--state-in', str(state), '--state-out', str(nxt), '--timeout', '1800']
        if route and frames is None:
            cmd += ['--route-str', route]
        else:
            cmd += ['--frames', str(frames), '--mash', '30', '--mash-key', route or 'r1']
        subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
        state = nxt
    shutil.copy(state, ROOT / a.save)
    print(a.save, '(check', out / f'{len(steps) - 1}' / 'final.png', ')')


if __name__ == '__main__':
    main()
