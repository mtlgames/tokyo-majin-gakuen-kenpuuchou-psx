# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon) nearly done; graphics survey waits on the debug tool (phase 2). No build yet.
- **Done:**
  - Step 0 (2026-10-25): discs pinned; PCSX-Redux, SCPH-5500, mkpsxiso 2.30, armips 0.11 in tools/; smoke boots the
    original (title ~f5400); guard hook and pre-commit gate proven. Rulings D1-D17 (NDS ones inherited).
  - Recon (2026-10-25), notes in `docs/re/`: disc 1 rebuild byte-identical; ARC container + roundtrip test; scenario
    scripts are plain SJIS in the NDS dialect (S01_1 = NDS s002); 12x11 1bpp font in the EXE at 0x800D0C24 etc.;
    box 2 x 23 cells; text inventory (scripts ~800k chars, TALK 164k, ITEM 30k, EXE 10k, OL/SYSTEM/EVENT small).
  - Savestate in the first prologue line: `work/qa/newgame/s024000.sstate` (regenerate: boot route + circle mash).
- **Next:**
  1. Phase 2 debug tool: warp to any script/label from a cold boot. Leads: script loader (find who loads the last
     ARC entry), the flow entry's label ids, NDS `tools/debug/warp.py` approach (copy target script into the
     New-Game slot). Leftover font viewer at 0x8007E3AC.
  2. Finish the graphics survey with warps (`docs/re/graphics.md`), disc 2 identity rebuild.
  3. Phase 3/4: build.py (dumpsxiso tree -> patched files -> mkpsxiso, both discs), port NDS `scenario.py` parser,
     map PS1 scripts to NDS scripts and build the shared TM (D14).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
- **Gotcha:** in emu.py, R1 advances dialogue; circle/cross did nothing there (title accepts Start + circle).
