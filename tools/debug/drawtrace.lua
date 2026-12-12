-- Trace every call of the 12-px string drawer 0x80022478 (a0 SJIS ptr, a1 RECT*): frame, the char's 2 bytes,
-- RECT x/y (VRAM halfwords), ra. With emu.py --debugger --script tools/debug/drawtrace.lua.
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
L.on_exec(0x80022478, function()
  local r = PCSX.getRegisters().GPR.n
  local a0, a1 = r.a0 % 2^32, r.a1 % 2^32
  L.log(string.format("DRAW f%d %02X%02X rect %08X x %d y %d ra %08X ring %d/%d", L.frame, u8(a0), u8(a0 + 1), a1,
                      u16(a1), u16(a1 + 2), r.ra % 2^32, u16(0x80104FC0), u16(0x80104FB8)))
end)
