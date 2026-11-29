# Stress cases (phase 8, emulator-qa.md §Stress saves)

No save editor: each case is covered by a fixed-width rule, an encoder check or a shot. Re-check a case when its
rule changes (font, pair cells, menu code).

| Case | Covered by | Evidence |
|---|---|---|
| Longest player names | typed names pack 2 letters per 12-px cell into the Japanese slots (surname 3, given 3, nickname 6 cells), so a full English name is exactly as wide as the widest Japanese one; dialogue wraps budget `glyphs.NAME_CELLS` (the max) for `{pm}` `{pn}` `{pa}` | "Hiyuu Shinya" (5+6 letters) seen on unit list, status, save slot, dialogue (2026-10-27, status.md); name screens |
| Longest item / technique / unit names | encoders fit each slot in px (`exe.encode_en`, `event.py`, `glyphs.strip`) and fail the build otherwise; box gate `docs/boxes.tsv` | build/overflow.txt empty; boxes shots item / event-tech / event-name |
| Longest descriptions, incantations, chats | box gate per group (`tools/boxes_export.py`, in check.py) | docs/boxes/*.png, combo.png = 3 rows of 42 units |
| Max numbers (money, HP, stats, counts) | digits use the game's own digit glyphs and slots (unchanged); labels beside them are fixed English strips sized to the Japanese cells | status screen, battle panels, save-slot panel shots (status.md) |
| Choice menus | even letter counts (centred by whole cells); `inkbox.py` | chat `work/qa/talke` 15/15, 3/3; scenario 07_2 `work/qa/choice72r/f012000.png` 75/73, 53/53 (`--ink 255,255,255`) |
| Combos (2..8 members) | `tools/debug/combo_stage.lua` stages any combo in battle 1 (ACTOR / PARTNER ids) | combo 23, 27 performed; JP compare `work/qa/combo/jp_107.png` |
