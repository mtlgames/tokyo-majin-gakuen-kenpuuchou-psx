-- Newspaper issue pick (N_SYS): FUN_80063884 loads N_SYS entries 0xF + 3*i .. +2 for issue i = byte [[0x80105488]+0x122F]
-- (0-based). ISSUE=n (1-15) sets that byte on entry, so opening issue 1 (the only one at chapter 1) shows issue n.
-- With tools/debug/mode.lua MODE=8 (newspaper club room). Needs emu.py --debugger. Runner: tools/debug/newsview.py.
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
L.on_exec(0x80063884, function()
  local ctx = rd32(0x105488) & 0x1FFFFF
  if ctx ~= 0 then mem[ctx + 0x122F] = ISSUE - 1 end
end)
