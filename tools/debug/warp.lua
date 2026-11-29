-- Warp: New Game loads scenario part PART (index in the file-name table at 0x800FA904) of chapter CHAPTER
-- (file number - 1; picks A1/SUB/A2/EX) instead of 01_1. Run through tools/debug/warp.py, which maps scene names.
-- Writes at the title what the scenario loader (0x800659D8, docs/re/text.md) reads: game state [0x801053B4] +0x34
-- chapter, +0x72 part. New Game keeps both, and its disc check reads the chapter (scenes 14-23 boot disc 2).
local chapter = assert(CHAPTER, "set --var CHAPTER=N --var PART=N")
local part = assert(PART, "set --var PART=N")
local mem = PCSX.getMemPtr()
local at = WARP_AT or 5500   -- title screen
-- PARTY: bitmask of character ids (0 hero, 1 京一, 2 美里, 3 醍醐, 4 桜井 ..) to put in the party. Character table
-- at [0x80105454], 26 entries of 0x19C; byte +0 bit 0x80 = in party (the schedule screen and its 【話】 read it).
-- Set every frame from the warp on, since New Game rebuilds the table.
local party = PARTY or 0
local function rd32(a) local v = 0; for i = 0, 3 do v = v | (mem[a + i] << (8 * i)) end; return v end
L.on_frame(function(n)
  if party == 0 or n < at then return end
  local t = rd32(0x105454)
  if (t >> 21) & 0x7FF ~= 0x400 then return end   -- not yet a RAM pointer (bit ops are signed 32-bit here)
  t = t & 0x1FFFFF
  for k = 0, 25 do
    if (party >> k) & 1 == 1 then mem[t + k * 0x19C] = mem[t + k * 0x19C] | 0x80 end
  end
end)
L.on_frame(function(n)
  if n ~= at then return end
  local st = rd32(0x1053B4) & 0x1FFFFF
  mem[st + 0x34] = chapter
  mem[st + 0x72] = part
  -- RECAP=1: word 0x80104D80 makes the scenario loader read OL\S%02d_A.ARC (Old School "story so far")
  if RECAP then mem[0x104D80] = 1 end
  L.log(string.format("f%d warp: chapter %d, part %d", n, chapter, part))
end)
