"""Memory cards for playtests (DuckStation: Settings > Memory Cards, card 1 = the .mcd), saved by the game's own Save.

    python -X utf8 tools/debug/cards.py      -> work/cards/schedule.mcd, maxstats.mcd, maxstats21.mcd

schedule / maxstats: slot 1, chapter 1 -> 2 interval (Schedule / Synopsis / Detour / Save .. menu; Schedule = the club / study /
rest / play / talk screen), party hero, Kyouichi, Misato, Daigo, Komaki. maxstats: all 26 characters in the party,
level 99, HP 999, stats 255 / 255 / 99 / 99 (tools/debug/maxstats.lua). Remake after a build (a card keeps the
names in that build's letter-pair codes). Start state work/states/01_interval.sstate = end of
`warp.py 01_2 --party 0,1,2,3,4 --frames 30000 --cue build/tmgk-en-disc1.cue --state-out` (schedule help showing).
Talk hangs there for anyone but Kyouichi: TALK.ARC entry 0 (this interval) has his chat only, the engine reads
block id - 1 past the table (original data). maxstats21 (disc 2): the chapter 21 -> 22 interval, whose TALK entry
has all 25 chats; start state work/states/21_3.sstate = `warp.py 21_3 --party 0,1,..,25 --frames 30000
--cue build/tmgk-en-disc2.cue --state-out`.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = subprocess.run([sys.executable, 'tools/skill.py'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
OUT = ROOT / 'work/cards'
# close help, Start = interval menu, down x3 = Save, circle; empty card -> slot 1 at once
ROUTE = '60 -;6 circle;120 -;6 start;200 -;6 down;30 -;6 down;30 -;6 down;30 -;6 circle;1300 -;6 circle;1500 -'


def card(name, *extra, state='01_interval', disc=1):
    run = OUT / f'run_{name}'
    shutil.copy(ROOT / 'work/qa/blank.mcd', OUT / 'blank.mcd')
    rc = subprocess.run([sys.executable, '-X', 'utf8', f'{SKILL}/scripts/emu.py', f'build/tmgk-en-disc{disc}.cue',
                         '--out', str(run), '--state-in', str(ROOT / f'work/states/{state}.sstate'),
                         '--sav', str(OUT / 'blank.mcd'), '--route-str', ROUTE, '--frames', '3400', *extra],
                        cwd=ROOT).returncode
    mcd = (run / 'memcard1.mcd').read_bytes()
    assert rc == 0 and mcd[0x80:0x81] == b'Q', f'{name}: no save in slot 1 (rc {rc})'   # directory frame 1 in use
    (OUT / f'{name}.mcd').write_bytes(mcd)
    print(OUT / f'{name}.mcd')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    card('schedule')
    card('maxstats', '--script', 'tools/debug/maxstats.lua')
    card('maxstats21', '--script', 'tools/debug/maxstats.lua', state='21_3', disc=2)
