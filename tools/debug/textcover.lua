-- Text coverage: logs "TEXT <key>" for each scenario-script line the parser starts (key = scenario.cover_key:
-- script length, byte sum, line offset), for $SKILL/scripts/textcover.py against build/strings.tsv. Needs
-- emu.py --debugger. 0x8006A0B0 handles the script byte at [b+0x21790] + [[b+0x156B8] + [b+0x156DE]*4 + 4]
-- + [b+0x156C0] (b = [0x801054C0]; docs/re/text.md); [b+0x21790] = the heap copy of the script text.
local mem = PCSX.getMemPtr()
local function rd32(a) a = a & 0x1FFFFF; return mem[a] | (mem[a + 1] << 8) | (mem[a + 2] << 16) | (mem[a + 3] << 24) end
local function rd16s(a) a = a & 0x1FFFFF; local v = mem[a] | (mem[a + 1] << 8); return v >= 0x8000 and v - 0x10000 or v end
local text, name, seen = nil, nil, {}
L.on_exec(0x8006A0B0, function()
  local b = rd32(0x801054C0)
  local t = rd32(b + 0x21790) & 0x1FFFFF
  if t ~= text then   -- new script: name it by length and byte sum (it ends at the NUL padding)
    local n, s = 0, 0
    while mem[t + n] >= 9 do s = s + mem[t + n]; n = n + 1 end
    text, name = t, string.format("%05X%04X", n, s % 0x10000)
  end
  local off = rd32(rd32(b + 0x156B8) + rd16s(b + 0x156DE) * 4 + 4) + rd32(b + 0x156C0)
  if off < 0 or off >= 0x100000 then return end
  if (off == 0 or mem[t + off - 1] == 0x0A) and not seen[name .. off] then
    seen[name .. off] = true
    L.log(string.format("TEXT %s%05X", name, off))
  end
end)
