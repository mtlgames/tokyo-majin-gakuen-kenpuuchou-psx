# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | disc layout, identity rebuild, ARC container, scenario archives | verified |
| `text.md` | script dialect, flow entry, message box, font in EXE, draw routines, text inventory | partly guessed (flow keying, heap room) |
| `graphics.md` | picture-text survey | preliminary |
| `battle.md` | battle units, command states, combo table | verified (combo cut-ins staged) |

Helpers: `tools/arc.py` (ARC), `tools/jpinv.py` (SJIS inventory), `tools/vramview.py` (VRAM dump viewer),
`tools/lua/dump.lua` (VRAM + RAM dump at a frame), `tools/debug/ghidra_dump.sh` (headless Ghidra 12.1.4 + ghidra_psx_ldr
decompile of the EXE to C, script `tools/debug/DumpC.java`; project `work/ghidra`, `--import` once, ~4 min with PsyQ
signatures; full dump `work/ghidra/exe.c`, 2,134 functions; REA's Ghidra provider can't open PS1 MIPS).
