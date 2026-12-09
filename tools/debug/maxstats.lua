-- All 26 characters in the party at max stats, every frame from AT on (then the game's own Save writes a test card).
-- Character table [0x80105454], 26 x 0x19C: +0 bit 0x80 party (played 0x90), +0x36 max HP u16 (cap 999), +0x18E HP,
-- +0x38 (cap 99), +0x39 / +0x3A (cap 255), +0x3B AP (cap 99), +0x58 level, +0x5B EXP (level-up at 100). Caps from
-- the EXE's clamps (level-up 0x800337F4, items 0x8004A8D8..). Card: tools/debug/cards.py.
local mem = PCSX.getMemPtr()
local function wr16(a, v) mem[a] = v & 0xFF; mem[a + 1] = v >> 8 end
L.on_frame(function(n)
  if n < (AT or 30) or mem[0x105457] ~= 0x80 then return end
  local t = (mem[0x105454] | (mem[0x105455] << 8) | (mem[0x105456] << 16)) & 0x1FFFFF
  for k = 0, 25 do
    local r = t + k * 0x19C
    mem[r] = mem[r] | 0x90
    wr16(r + 0x36, 999); wr16(r + 0x18E, 999)
    mem[r + 0x38] = 99; mem[r + 0x39] = 255; mem[r + 0x3A] = 255; mem[r + 0x3B] = 99
    mem[r + 0x58] = 99; mem[r + 0x5B] = 0
  end
end)
