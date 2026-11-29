-- Text coverage without --debugger (dynarec speed): same "TEXT <key>" lines as textcover.lua, but read once a
-- frame from the parser state instead of an exec hook. Every line start the parser passed since the last frame is
-- logged when it moved forward a little (sequential parse); after a jump only the line it sits in now.
local mem = PCSX.getMemPtr()
local function rd32(a) a = a & 0x1FFFFF; return mem[a] | (mem[a + 1] << 8) | (mem[a + 2] << 16) | (mem[a + 3] << 24) end
local function rd16s(a) a = a & 0x1FFFFF; local v = mem[a] | (mem[a + 1] << 8); return v >= 0x8000 and v - 0x10000 or v end
local text, name, len, last, seen, head = nil, nil, 0, nil, {}, nil
local function mark(off)
  if not seen[off] then seen[off] = true; L.log(string.format("TEXT %s%05X", name, off)) end
end
local function ptr(a) a = a & 0x1FFFFF; return mem[a + 3] == 0x80 and mem[a + 2] < 0x20 end  -- KSEG0 RAM pointer
L.on_frame(function()
  if not ptr(0x801054C0) then return end
  local b = rd32(0x801054C0)
  if not ptr(b + 0x21790) then return end
  local t = rd32(b + 0x21790) & 0x1FFFFF
  -- the heap copy can be reloaded at the same address: re-name when its end or first bytes moved
  if t ~= text or len == 0 or mem[t + len] >= 9 or mem[t + len - 1] < 9 or rd32(t) ~= head then
    head = rd32(t)
    local n, s = 0, 0
    while n < 0x100000 and mem[t + n] >= 9 do s = s + mem[t + n]; n = n + 1 end
    text, name, len, last, seen = t, string.format("%05X%04X", n, s % 0x10000), n, nil, {}
  end
  if not ptr(b + 0x156B8) then return end
  local tab = rd32(b + 0x156B8)
  local off = rd32(tab + rd16s(b + 0x156DE) * 4 + 4) + rd32(b + 0x156C0)
  if off < 0 or off >= len then return end
  local from = off
  while from > 0 and mem[t + from - 1] ~= 0x0A do from = from - 1 end
  if last and last < from and from - last < 0x800 then
    for o = last + 1, from - 1 do if mem[t + o - 1] == 0x0A then mark(o) end end
  end
  mark(from)
  last = from
  -- skip "wNN" script waits (NN ticks of 2 frames; [b+0x156CE] counts the ticks up): tick count = NN - 1
  if mem[t + from] == 0x77 and mem[t + from + 1] >= 0x30 and mem[t + from + 1] <= 0x39 then
    local n, k = 0, from + 1
    while mem[t + k] >= 0x30 and mem[t + k] <= 0x39 do n = n * 10 + mem[t + k] - 0x30; k = k + 1 end
    local c = (b + 0x156CE) & 0x1FFFFF
    if n > 1 and mem[c] + mem[c + 1] * 256 < n - 1 then mem[c] = (n - 1) % 256; mem[c + 1] = math.floor((n - 1) / 256) end
  end
end)
