"""Savestates keep the EXE of the build they were made on. This writes work/qa/exe_refresh.lua: on frame 3 (a --state-in lands after frame 1) it pokes
every byte where the current build's EXE differs from the original (patched code and EXE text, up to 0x80100000;
runtime variables above are left alone), so an old state runs the new patches.
shortcut: a byte the new build restores to the original is not poked; remake the state (warp.py) for such a change.

    python -X utf8 tools/debug/exe_refresh.py [disc]   then emu.py ... --state-in S --script work/qa/exe_refresh.lua
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
disc = sys.argv[1] if len(sys.argv) > 1 else '1'
name = {'1': 'SLPS_014.32', '2': 'SLPS_014.33'}[disc]
old = (ROOT / f'work/disc{disc}/tree' / name).read_bytes()
new = (ROOT / f'build/files/disc{disc}' / name).read_bytes()
assert len(old) == len(new)
BASE, END = 0x8000F800, 0x80100000
runs, i = [], 0x800                           # skip the PS-X EXE header
while i < min(len(new), END - BASE):
    if new[i] != old[i]:
        j = i
        while j < len(new) and new[j] != old[j]:
            j += 1
        runs.append((i, new[i:j]))
        i = j
    else:
        i += 1
lines = ['local mem = PCSX.getMemPtr()', 'local runs = {']
lines += [f'  {{0x{(BASE + o) & 0x1FFFFF:X}, "{b.hex()}"}},' for o, b in runs]
lines += ['}', 'L.on_frame(function(n)', '  if n ~= 3 then return end', '  for _, r in ipairs(runs) do',  # a state loads late
          '    local a, h = r[1], r[2]', '    for k = 0, #h / 2 - 1 do mem[a + k] = tonumber(h:sub(2 * k + 1, 2 * k + 2), 16) end',
          '  end', 'end)']
out = ROOT / 'work/qa/exe_refresh.lua'
out.write_text('\n'.join(lines) + '\n')
print(out, len(runs), 'runs', sum(len(b) for _, b in runs), 'bytes')
