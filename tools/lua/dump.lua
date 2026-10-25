-- Dump VRAM (<out>/vram.vram.bin, 1024x512 16-bit) and main RAM (<out>/ram.bin, 2 MB) at frame DUMP_AT (default 60).
-- python -X utf8 $SKILL/scripts/emu.py DISC.cue --out D --state-in S --script tools/lua/dump.lua --var DUMP_AT=60
local at = DUMP_AT or 60
L.on_frame(function(n)
  if n == at then L.dump_ppu("vram"); L.dump_ram("ram.bin"); L.log("dumped at " .. n) end
end)
