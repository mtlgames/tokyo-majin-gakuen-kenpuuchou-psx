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

-- START=i: once, when the first scene's parser runs, jump to text label i ([b+0x156DE] = i, [b+0x156C0] = 0), to
-- reach text behind a battle or a flag without playing it. A text segment runs from label table entry
-- [b+0x156B8]+4+4i to its "_"; the flow block for label i (FUN_80077724) then picks the next label. Scene state
-- (portraits, party) may not match: proves the line was read, not that it drew right. Every script logs
-- "TAB <name> i offset" per label once its parser runs (tools/debug/cover_runs.py maps lines to labels with it).
local tabbed, jumped = false, false
local function start(b, tab)
  if tabbed then return end
  local idx = rd16s(b + 0x156DE)
  local f = (rd32(b + 0x156B0) - 2) & 0x1FFFFF   -- flow record count, u16 BE before the records
  local nlab = mem[f] * 256 + mem[f + 1]
  if idx < 0 or idx >= nlab then return end      -- parser not started yet
  tabbed = true
  for k = 0, nlab - 1 do local o = rd32(tab + k * 4 + 4); if o < len then L.log(string.format("TAB %s %d %X", name, k, o)) end end
  if START and not jumped and START ~= idx then
    local a = (b + 0x156DE) & 0x1FFFFF
    mem[a] = START % 256; mem[a + 1] = math.floor(START / 256)
    local c = (b + 0x156C0) & 0x1FFFFF
    mem[c], mem[c + 1], mem[c + 2], mem[c + 3] = 0, 0, 0, 0
    L.log(string.format("START %d -> %d", idx, START))
    last = nil
  end
  jumped = true
end

-- CHOICE=k: scenario choice menus (flow op 2, FUN_80077724) take option k, the last present one when k is past it;
-- CHOICE=-s: a pseudo-random option per menu from seed s. Cursor [b+0x25655], slots [b+0x2556E + 0x26 i] (0 =
-- absent, 5 slots), menu open [b+0x256C8], input step [b+0x256C4] = 1; circle (pad edge bit 0x20 at
-- [0x801053A8]+4) is forced too.
local choice, menus, picked = CHOICE or 0, 0, nil
local function pick(b)
  local n = {}
  for i = 0, 4 do if mem[(b + 0x2556E + 0x26 * i) & 0x1FFFFF] ~= 0 or mem[(b + 0x2556F + 0x26 * i) & 0x1FFFFF] ~= 0 then n[#n + 1] = i end end
  if #n == 0 then return nil end
  if choice >= 0 then return n[math.min(choice + 1, #n)] end
  local r = ((menus + 1) * 1103515245 + (-choice) * 12345) % 2147483648
  return n[(r >> 16) % #n + 1]
end

L.on_frame(function()
  if not ptr(0x801054C0) then return end
  local b = rd32(0x801054C0)
  if mem[(b + 0x256C8) & 0x1FFFFF] ~= 0 and mem[(b + 0x256C4) & 0x1FFFFF] == 1 then
    if not picked then picked = pick(b); menus = menus + 1; if picked then L.log(string.format("CHOICE menu %d -> %d", menus, picked)) end end
    if picked then
      mem[(b + 0x25655) & 0x1FFFFF] = picked
      local pad = (rd32(0x801053A8) + 4) & 0x1FFFFF
      mem[pad] = mem[pad] | 0x20
    end
  else
    picked = nil
  end
  if not ptr(b + 0x21790) then return end
  local t = rd32(b + 0x21790) & 0x1FFFFF
  -- the heap copy can be reloaded at the same address: re-name when its end or first bytes moved
  if t ~= text or len == 0 or mem[t + len] >= 9 or mem[t + len - 1] < 9 or rd32(t) ~= head then
    head = rd32(t)
    local n, s = 0, 0
    while n < 0x100000 and mem[t + n] >= 9 do s = s + mem[t + n]; n = n + 1 end
    text, name, len, last, seen = t, string.format("%05X%04X", n, s % 0x10000), n, nil, {}
    tabbed = false
  end
  if not ptr(b + 0x156B8) then return end
  local tab = rd32(b + 0x156B8)
  start(b, tab)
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
