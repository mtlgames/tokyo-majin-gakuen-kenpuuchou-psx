-- Battle units ([0x801054e0], count [0x80105448], 0x29C B each): log x (+0x258), y (+0x25A), data ptr (+4) char id
-- (+0x59), alive (+0x5A), flags (+0); current actor [0x8010512c]. Once per 60 frames.
-- emu.py --state-in <battle> --script tools/debug/units.lua
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
local function rd16(a) local v = mem[a] | (mem[a + 1] << 8); return v >= 0x8000 and v - 0x10000 or v end
L.on_frame(function(n)
  if n % 60 ~= 0 then return end
  local base, cnt = rd32(0x1054E0) & 0x1FFFFF, rd32(0x105448)
  if cnt <= 0 or cnt > 40 then return end
  local s = {string.format('f%d actor %08x n=%d', n, rd32(0x10512C), cnt)}
  for i = 0, cnt - 1 do
    local u = base + i * 0x29C
    local d = rd32(u + 4) & 0x1FFFFF
    s[#s + 1] = string.format('[%d %08x x%d y%d id%d hp%d f%02x]', i, 0x80000000 | u, rd16(u + 0x258),
      rd16(u + 0x25A), mem[d + 0x59], mem[d + 0x5A], mem[d])
  end
  L.log(table.concat(s, ' '))
end)
