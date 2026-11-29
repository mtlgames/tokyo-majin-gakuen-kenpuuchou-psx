"""Warp to a scenario part from a cold boot (no save, no playthrough): New Game loads SCENE instead of 01_1.

    python -X utf8 tools/debug/warp.py 08_1 [--frames 12000] [--cue BUILD.cue] [--state-out] [--every 600]
    python -X utf8 tools/debug/warp.py all [-j 4]       # every scene, shots + sheet each (regenerates work/states)
    python -X utf8 tools/debug/warp.py all --cue "build/tmgk-en-disc{disc}.cue"    # the build ({disc}: 1 or 2)
    python -X utf8 tools/debug/warp.py all --out work/qa/tour_jp                    # original discs, no states
    python -X utf8 tools/debug/warp.py --list
    python -X utf8 tools/debug/warp.py 01_2 --party 0,1,2,3,4    # party for the schedule screen / chats
-> work/qa/warp/<scene>/sheet.png (+ work/states/<scene>.sstate with --state-out, taken at the last frame).
Scenes 14_x-23_x boot disc 2. Dialogue advances with R1 (mashed). Chapter cards play: the warp enters at the part's
first line, the way the game does.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from skill import SKILL

# file-name table at 0x800FA904 (index = PART)
SCENES = ('01_1 01_2 02_1 02_2 02_3 03_1 03_2 04_1 04_2 04_3 05_1 05_2 06_1 06_2 06_3 07_1 07_2 07_3 08_1 08_2 '
          '08_3 09_1 09_2 09_3 10_1 10_2 11_1 11_2 11_3 12_1 12_2 12_3 13_1 13_2 13_3 13_4 14_1 14_2 14_3 15_1 15_2 '
          '15_3 16_1 16_2 16_3 17_1 17_2 17_3 18_1 18_2 18_3 19_1 19_2 19_3 20_1 20_2 20_3 21_1 21_2 21_3 22_1 22_2 '
          '23_1 23_2 23_3 23_4 24_1 24_2 25_1 25_2 26_1 26_2').split()
DISC = {1: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).cue',
        2: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In).cue'}


def disc(scene):
    return 2 if 14 <= int(scene[:2]) <= 23 else 1


def blank_card(path=ROOT / 'work/qa/blank.mcd'):
    """A formatted, empty memory card: with a save on the shared tools/pcsx card, New Game takes another path."""
    if not path.exists():
        def frame(b):
            b = bytearray(b.ljust(127, b'\0'))
            x = 0
            for c in b:
                x ^= c
            return bytes(b) + bytes([x])
        card = frame(b'MC')
        card += b''.join(frame(b'\xA0\0\0\0' + b'\0' * 4 + b'\xFF\xFF') for _ in range(15))
        card += b''.join(frame(b'\xFF\xFF\xFF\xFF' + b'\0' * 4 + b'\xFF\xFF') for _ in range(20))
        card = card.ljust(63 * 128, b'\0') + frame(b'MC')   # frame 63 = copy of the header
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(card.ljust(128 * 1024, b'\0'))
    return path


def run(scene, frames=12000, cue=None, state_out=False, every=600, party=(), out='work/qa/warp', recap=False, cover=False,
        choice=None, start=None):
    out = ROOT / out / (scene + ('_A' if recap else '') + (f'_c{choice}' if choice is not None else '')
                        + (f'_L{start}' if start is not None else ''))
    cue = cue.format(disc=disc(scene)) if cue else DISC[disc(scene)]
    cmd = [sys.executable, '-X', 'utf8', f'{SKILL}/scripts/emu.py', cue, '--out', str(out),
           '--route', 'tools/routes/boot.txt', '--script', 'tools/debug/warp.lua',
           # cover: side stories (25/26) as chapter 23 (same EX folder): their own chapter opens on a pre-battle
           # menu that a circle mash loops on (Save -> overwrite? -> No)
           '--var', f'CHAPTER={min(int(scene[:2]) - 1, 23) if cover and not recap else int(scene[:2]) - 1}',
           '--var', f'PART={SCENES.index(scene)}',
           '--mash', '16' if cover else '60', '--mash-key', 'r1+circle' if cover else 'r1', '--frames', str(frames), '--shot-every', str(every),
           '--sheet', '--timeout', '1800', '--sav', str(blank_card())]
    if party:
        cmd += ['--var', f'PARTY={sum(1 << k for k in party)}']
    if recap:
        cmd += ['--var', 'RECAP=1']
    if cover:   # TEXT lines in log.txt for textcover.py (polled once a frame: no debugger, dynarec speed)
        cmd += ['--script', 'tools/debug/textcover_poll.lua', '--var', f'CHOICE={choice or 0}']
        if start is not None:
            cmd += ['--var', f'START={start}']
    if state_out:
        (ROOT / 'work/states').mkdir(parents=True, exist_ok=True)
        cmd += ['--state-out', str(ROOT / 'work/states' / f'{scene}.sstate')]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    ok = r.returncode == 0 and 'warp:' in (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
    return scene, ok, (r.stdout + r.stderr).strip().splitlines()[-1:]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('scene', nargs='?')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--frames', type=int, default=12000)
    ap.add_argument('--every', type=int, default=600)
    ap.add_argument('--cue', help='a built disc instead of the original; {disc} is replaced by the scene\'s disc '
                                  '(all: --cue "build/tmgk-en-disc{disc}.cue")')
    ap.add_argument('--state-out', action='store_true')
    ap.add_argument('--party', type=lambda s: [int(k) for k in s.split(',')], default=(),
                    help='character ids to add to the party, e.g. 0,1,2,3,4 (0 hero, 1 京一 ..; table in warp.lua)')
    ap.add_argument('--recap', action='store_true', help='Old School "story so far" (OL/Sxx_A, xx = chapter byte = '
                                                          'scene chapter - 1): 02_1 -> S01_A, full page ~f9000')
    ap.add_argument('--cover', action='store_true', help='log scenario lines read (tools/debug/textcover_poll.lua)')
    ap.add_argument('--choice', type=int, help='with --cover: choice menus take option k (last present if fewer); '
                                               '-s = pseudo-random per menu, seed s. Out dir gets _c<k>')
    ap.add_argument('--start', type=int, help='with --cover: jump to text label i at the scene start (past battles '
                                              'and flags; textcover_poll.lua START); out dir gets _L<i>')
    ap.add_argument('-j', type=int, default=4)
    ap.add_argument('--out', help='sheets dir instead of work/qa/warp; no savestates (e.g. the original-disc tour)')
    a = ap.parse_args()
    if a.list or not a.scene:
        print(' '.join(SCENES)); sys.exit()
    todo = SCENES if a.scene == 'all' else a.scene.split(',')
    assert all(s in SCENES for s in todo), f'unknown scene {a.scene}'
    with ThreadPoolExecutor(a.j) as ex:
        res = list(ex.map(lambda s: run(s, a.frames, a.cue, not a.out and (a.state_out or a.scene == 'all'),
                                        a.every, a.party, a.out or 'work/qa/warp', a.recap, a.cover, a.choice, a.start), todo))
    bad = [r for r in res if not r[1]]
    for s, ok, tail in res:
        print(s, 'ok' if ok else 'FAIL', *tail)
    sys.exit(1 if bad else 0)
