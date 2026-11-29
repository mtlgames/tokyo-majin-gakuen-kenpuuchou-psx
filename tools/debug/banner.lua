-- Battle banner poke: the battle-start card is SYSTEM.ARC entry 0x76 + a0 of FUN_8005a76c (called at battle start with
-- byte [0x801053B4]+0x3E2), i.e. sweep TIM 1530 + n. BANNER=n sets a0 on entry, so battle 1 shows banner n
-- (poking the byte itself every frame sends the game to the Hall of Battle instead). Needs emu.py --debugger.
-- python -X utf8 tools/debug/banners.py (runs all 40 from work/states/01_formation-fresh.sstate)
L.on_exec(0x8005A76C, function()
  PCSX.getRegisters().GPR.n.a0 = BANNER
end)
