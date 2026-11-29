-- Game mode poke: [0x80104FDC] is the top-level mode, switched by FUN_800245c8 when it differs from [0x80104FE0]
-- (0 scenario, 2 battle, 8 newspaper viewer FUN_800643e4, 10 Hall of Battle ..). MODE=n is written once at frame AT
-- (default 60). Newspaper: emu.py CUE --state-in work/states/01_formation-fresh.sstate --script tools/debug/mode.lua
-- --var MODE=8
local mem = PCSX.getMemPtr()
local at = AT or 60
L.on_frame(function(n)
  if n == at then mem[0x104FDC] = MODE end
end)
