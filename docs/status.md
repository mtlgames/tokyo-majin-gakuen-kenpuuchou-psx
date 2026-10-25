# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5 done for scenario text (marker build boots, English renders); next is 4/5 for the other text sources,
  then 6 (translate). Last build: marker build 2026-10-25 (`build.py --marker`, smoke ok).
- **Done (2026-10-25):**
  - Step 0, recon (`docs/re/`), D1-D17.
  - Phase 2: `tools/debug/warp.py` reaches all 72 scenario parts from a cold boot (disc 2 for 14-23), shots checked.
    Not yet in the scene list: Old School (OL/) floors, battles, menus/shops, endings, credits.
  - Phase 3: `build.py --identity` rebuilds both discs byte-identical (tests/test_identity.py).
  - Phase 4 (scenarios): 97 scripts, 47,108 messages in script/ja; roundtrip + coverage test. Ruby shown as
    `¦base«reading»`; kinds dialog/narration/caption/recap (OL "story so far" `lsNN..le` lines).
  - D14 TM: script/tm_nds.json from the NDS repo (1103 lines); 3,588 PS1 messages filled into script/en from it.
  - Phase 5: letter pairs on level-2 kanji codes not used by any original text (font/reserved.txt, 2,892 codes;
    875 used so far), glyphs written into the EXE font. Box 22 cells x 2 rows incl. tag (measured). Script growth
    spike: S01_1 at 203 KB (1.9x) plays through, so flow entries key on labels, not offsets.
- **Next:**
  1. Extract the other text: TALK.ARC (MSCD chats, 164k chars), ITEM.ARC descriptions, EXE strings (menus,
     techniques, items, save messages), EVENT.ARC (MSCD), SYSTEM.ARC 80-116 lines, name entry. Each needs its own
     renderer check (EXE menus may use other fonts/widths).
  2. Phase 6: translate the ~43.5k scenario messages without English (translator agents, `.claude/agents/`),
     glossary from NDS; feed new English back to NDS (D14: write a PS1->NDS TM export).
  3. Graphics survey with warps (`docs/re/graphics.md`); name entry screen (削除/取消/決定/終了 seen).
- **Known limits:** odd-length speaker names leave a half-cell gap before `]` (fixed 12 px cells). Pair pool may run
  short for the full script (~2,892 codes): fallback = free level-1 kanji codes.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
- **Gotcha:** in emu.py, R1 advances dialogue; circle/cross did nothing there (title accepts Start + circle).
