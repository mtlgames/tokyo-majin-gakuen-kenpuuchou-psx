-- Stage a combo in battle 1 (state work/states/01_battle-fresh.sstate): hero (unit 0) and Kyouichi (unit 1, char id
-- poked to PARTNER, default 2 -> combo 23 = ids {0, 2}) stand on combo slots 3 and 4 of enemy unit TARGET (default
-- 5 at 4,15). Combo table 0x800F6808, 11 B: count, extra, 8 member ids, slot mask (slots from FUN_8004836c).
-- Pokes only in battle state 0xE (actor command menu). Then the actor's command menu offers Combo (cursor index 2).  emu.py --script tools/debug/combo_stage.lua
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
local function wr16(a, v) mem[a] = v & 0xFF; mem[a + 1] = (v >> 8) & 0xFF end
local partner = PARTNER or 2
local target = TARGET or 5
L.on_frame(function(n)
  local base, cnt = rd32(0x1054E0) & 0x1FFFFF, rd32(0x105448)
  if cnt <= target or cnt > 40 then return end
  if mem[0x105418] ~= 0x0E then return end   -- only in the actor's command menu: the cursor picks the hero first
  local t = base + target * 0x29C
  local x, y = mem[t + 0x258], mem[t + 0x25A]
  local e = (x % 2 == 0) and 1 or 0
  -- slot 3 = (x-1, y-e), slot 4 = (x+1, y+(1-e))
  wr16(base + 0x258, x - 1); wr16(base + 0x25A, y - e)
  wr16(base + 0x29C + 0x258, x + 1); wr16(base + 0x29C + 0x25A, y + 1 - e)
  mem[(rd32(base + 0x29C + 4) & 0x1FFFFF) + 0x59] = partner
  if ACTOR then mem[(rd32(base + 4) & 0x1FFFFF) + 0x59] = ACTOR end   -- e.g. --var ACTOR=23 --var PARTNER=24
end)
