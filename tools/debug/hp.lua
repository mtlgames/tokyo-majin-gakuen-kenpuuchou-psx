-- Battle HP poke, to reach the victory / defeat verse screens (SYSTEM.ARC 1437/1438) from a battle state.
-- Each frame caps current HP (unit data +0x18E, 16 bit; max HP is +0x36) of battle units: HERO=n -> unit 0 (the hero) to n,
-- GOD=1 -> allies at max HP, FOES=n -> every enemy (unit index >= ALLIES, default 2) to n. Units: [0x801054e0], count [0x80105448], 0x29C B each,
-- data ptr at +4 (tools/debug/units.lua).
-- play.py SESSION --rom build/tmgk-en-disc1.cue --script tools/debug/hp.lua --var HERO=1
local mem = PCSX.getMemPtr()
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
local hero, foes, allies = HERO, FOES, ALLIES or 2
L.on_frame(function(n)
  local base, cnt = rd32(0x1054E0) & 0x1FFFFF, rd32(0x105448)
  if cnt <= 0 or cnt > 40 or base == 0 then return end
  for i = 0, cnt - 1 do
    local d = rd32(base + i * 0x29C + 4) & 0x1FFFFF
    if d ~= 0 and GOD and i < allies then   -- GOD=1: allies stay at max HP
      mem[d + 0x18E] = mem[d + 0x36]; mem[d + 0x18F] = mem[d + 0x37]
    end
    local v = (i == 0 and hero) or (i >= allies and foes) or nil
    if d ~= 0 and v and (mem[d + 0x18E] | (mem[d + 0x18F] << 8)) > v then
      mem[d + 0x18E] = v & 0xFF; mem[d + 0x18F] = v >> 8
    end
  end
end)
