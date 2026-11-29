-- Victory / defeat verse (SYSTEM.ARC 1437 via FUN_800507ac / 1438 via FUN_80051334): poke the battle state
-- [0x80105418] to STATE (default 0x2D victory; 0x2B defeat; battle switch at 0x8003ad40) once at frame AT (default 60),
-- from a battle state in a player turn. Verse up at ~f1700.
-- emu.py build/tmgk-en-disc1.cue --state-in work/states/01_battle-fresh.sstate --script tools/debug/victory.lua
local mem = PCSX.getMemPtr()
local at, state = AT or 60, STATE or 0x2D
L.on_frame(function(n)
  if n == at then mem[0x105418] = state end
end)
