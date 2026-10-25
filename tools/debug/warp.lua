-- Warp: New Game loads scenario part PART (index in the file-name table at 0x800FA904) of chapter CHAPTER
-- (file number - 1; picks A1/SUB/A2/EX) instead of 01_1. Run through tools/debug/warp.py, which maps scene names.
-- Writes at the title what the scenario loader (0x800659D8, docs/re/text.md) reads: game state [0x801053B4] +0x34
-- chapter, +0x72 part. New Game keeps both, and its disc check reads the chapter (scenes 14-23 boot disc 2).
local chapter = assert(CHAPTER, "set --var CHAPTER=N --var PART=N")
local part = assert(PART, "set --var PART=N")
local mem = PCSX.getMemPtr()
local at = WARP_AT or 5500   -- title screen
L.on_frame(function(n)
  if n ~= at then return end
  local st = 0
  for i = 0, 3 do st = st | (mem[(0x1053B4 + i)] << (8 * i)) end
  st = st & 0x1FFFFF
  mem[st + 0x34] = chapter
  mem[st + 0x72] = part
  L.log(string.format("f%d warp: chapter %d, part %d", n, chapter, part))
end)
