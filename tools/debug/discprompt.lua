-- Disc-swap prompt pictures (SYSTEM.ARC 1431-1436: per disc, entries 6+3d..8+3d loaded to VRAM (320,0) (0,256)
-- (320,256) by FUN_80025670, shown with FUN_8005b8a8(x, y, ..)). The wrong-disc / done pictures need a real swap, so
-- SHOW=1 redirects every show to (320,256), SHOW=2 to (0,256). Needs emu.py --debugger.
-- Yang (disc-1) prompts: emu.py build/tmgk-en-disc2.cue --debugger --sav work/qa/blank.mcd --route-str
--   "5600 -;6 start;120 -;6 circle;3000 -" --script tools/debug/discprompt.lua --var SHOW=1   (prompt ~f6200..)
-- Yin (disc-2): emu.py build/tmgk-en-disc1.cue --debugger --sav work/qa/blank.mcd --route tools/routes/boot.txt
--   --script tools/debug/warp.lua --var CHAPTER=13 --var PART=36 --mash 60 --mash-key r1 --frames 6300
--   --script tools/debug/discprompt.lua --var SHOW=1   (prompt at f6200)
local pos = {[1] = {0x140, 0x100}, [2] = {0, 0x100}}
local active = false            -- only inside the prompt: the title screen shows its pictures through the same call
L.on_exec(0x80025670, function() active = true end)
L.on_exec(0x8005B8A8, function()
  local p = pos[SHOW]
  if p and active then
    local r = PCSX.getRegisters().GPR.n
    r.a0 = p[1]; r.a1 = p[2]
  end
end)
