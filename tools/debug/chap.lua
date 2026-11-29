-- Poke the chapter byte ([0x801053B4] + 0x34) to CHAP every frame from frame FROM on (tools/debug/portraits.py: the
-- game's own Save then writes a save at that chapter).
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
L.on_frame(function(n)
  if n < FROM then return end
  local p = rd32(0x1053B4) & 0x1FFFFF
  if p ~= 0 then mem[p + 0x34] = CHAP end
end)
