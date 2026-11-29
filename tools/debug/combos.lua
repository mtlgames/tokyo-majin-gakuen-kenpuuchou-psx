-- All 37 combos known: the combo list (0x80035888, 0x80030B0C) counts combo k when game state [0x801053B4]
-- +0x4FE + 2k (halfword) or +0x4D9 + k (byte, "trigger condition learned" in the Old School) is nonzero.
-- emu.py/play.py --script tools/debug/combos.lua
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
L.on_frame(function(n)
  local st = rd32(0x1053B4)
  if (st >> 21) & 0x7FF ~= 0x400 then return end   -- not yet a RAM pointer
  st = st & 0x1FFFFF
  for k = 0, 36 do mem[st + 0x4D9 + k] = 1 end
end)
