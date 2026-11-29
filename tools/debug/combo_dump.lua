-- Log the 37 combo records ([0x801053F0], 62 B each: name SJIS, then data) as hex, once. emu.py --state-in <battle>
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
local done = false
L.on_frame(function(n)
  if done then return end
  local t = rd32(0x1053F0)
  if (t >> 21) & 0x7FF ~= 0x400 then return end
  t = t & 0x1FFFFF
  for k = 0, 36 do
    local s = {}
    for i = 0, 61 do s[#s + 1] = string.format('%02x', mem[t + k * 62 + i]) end
    L.log(string.format('combo %02d %s', k, table.concat(s)))
  end
  done = true
end)
