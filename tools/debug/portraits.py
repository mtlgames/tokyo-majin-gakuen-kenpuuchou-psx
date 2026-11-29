"""Load-screen portraits (SYSTEM 1477-1502, one per chapter) seen in game.

    python -X utf8 tools/debug/portraits.py [1,5,24]     (chapter numbers 1-26; default all) -> work/qa/portraits/loadNN.png

Boots build disc 1 with work/qa/mc_saved.mcd (a chapter-1 save), Continue loads it, chap.lua pokes the chapter byte
([0x801053B4]+0x34 = k) before the chapter menu, Save over slot 1 (the game writes its own checksum: editing the card
gives "The data may be corrupted!"), then Load: slot 1 shows chapter k's portrait. Card data +0x34 (card offset
0x234 in the save block) holds the chapter byte. Side stories (k = 23, 24) have the menu Save, Load, Config, Battle, Team.
A card made here (work/qa/portraits/saveNN/memcard1.mcd) is a save at that chapter: booting it auto-loads it and,
chapter != 1, plays MAJINOP.STR first (seen in game this way).
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = subprocess.run([sys.executable, 'tools/skill.py'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
LUA = str(Path(__file__).with_name('chap.lua'))
OUT = ROOT / 'work/qa/portraits'
BOOT = '5600 -;6 down;20 -;6 down;20 -;6 circle;150 -;900 -'
MENU = BOOT + ';6 up;30 -;6 circle;120 -;6 circle;120 -;6 circle;1500 -'
SAVE = ';6 circle;1300 -;6 circle;300 -;12 left;60 -;6 circle;1500 -'   # slot 1, overwrite? Yes


def emu(out, route, frames, *extra):
    return subprocess.run([sys.executable, '-X', 'utf8', f'{SKILL}/scripts/emu.py', 'build/tmgk-en-disc1.cue',
                           '--out', str(out), '--sav', str(ROOT / 'work/qa/mc_saved.mcd'), '--route-str', route,
                           '--frames', str(frames), '--timeout', '900', *extra],
                          cwd=ROOT, capture_output=True, text=True).returncode


def one(k):
    n = f'{k + 1:02d}'
    s = OUT / f'save{n}'
    side = k in (23, 24)
    # chapter menu Team, Synopsis, Save, Load, Config, Battle; the cursor is back on the first item after the save
    route = MENU + (SAVE + ';6 down;30 -;6 circle;1400 -' if side else
                    ';6 down;20 -;6 down;20 -' + SAVE + ';6 down;30 -;6 down;30 -;6 down;30 -;6 circle;1400 -')
    rc = emu(s, route, 14000, '--script', LUA, '--var', f'CHAP={k}', '--var', 'FROM=8000')
    ok = (s / 'memcard1.mcd').read_bytes()[0x4234] == k
    shutil.copy(s / 'final.png', OUT / f'load{n}.png')
    return k, ok, rc


if __name__ == '__main__':
    ks = [int(a) - 1 for a in sys.argv[1].split(',')] if len(sys.argv) > 1 else range(26)
    with ThreadPoolExecutor(6) as ex:
        for k, ok, rc in ex.map(one, ks):
            print(k + 1, 'saved' if ok else 'NOT SAVED', rc, flush=True)
