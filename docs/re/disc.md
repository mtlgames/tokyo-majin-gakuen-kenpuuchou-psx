# Disc layout and containers

Two discs, Mode 2/2352, one data track each (no CDDA). `dumpsxiso -x work/discN/tree -s work/discN/layout.xml`.

- **Identity: verified** for disc 1: `mkpsxiso -y layout.xml` (cwd `work/disc1`) rebuilds a .bin with the original
  SHA-1 (2026-10-25). Disc 2: not yet run.
- Exe: `SLPS_014.32` (disc 1) / `SLPS_014.33` (disc 2), **byte-identical** content. PS-X EXE, text loads at
  0x80010000 (file offset 0x800), size 0xF5000; file offset = addr - 0x8000F800.
- Disc 2 holds the same data files as disc 1 (cmp: 115 shared files identical; only SYSTEM.CNF differs) plus its own
  `DATA/A2/*` scenarios. Patch shared files identically on both discs.
- Videos: `ASMIK15.STR` (logo), `MAJINOP.STR` (opening), `MAJINKOU.STR`; XA voice/music in `XA/`. `DUMMY` = 34 MB
  padding file.
- Movie player FUN_800255bc(i), table 0x800F5CE4 (7 words each: path, ...): 0 ASMIK15, 1 MAJINOP, 2 MAJINKOU,
  3 MAJINEND, 4 MAJINPRM. Callers (main loop ~0x80024A08, exe.c): 0 at boot; after the title, Continue/load of a
  save with chapter byte [0x801053B4+0x34] != 0 plays 1 on disc 1 and 4 (MAJINPRM, the promo) on disc 2
  (DAT_801053B8 != 0); in play, chapter 1 + node [+0x72] 2 -> 1 (OP), chapter 0x17 + 'B' -> 3 (ending),
  chapter 0x19 (25, side story) + 'G' -> 2 (MAJINKOU character promo).

## ARC container (`tools/arc.py`) - verified

Header: u32 LE byte offsets, zero-terminated, header padded to 0x800 (= first offset). Entry i spans
`off[i]..off[i+1]`; the last offset equals the file size. Entries are 0x800-aligned; padding sits inside the entry.
`arc.build` re-lays entries sector-aligned, so an entry may grow. `tests/test_arc.py` roundtrips 10 archives.
Not this format: `DATA/SE.ARC`, `DATA/SKILL.ARC` (last offset 0x49f800 vs size 0x4a0800), `XA/ALLXSZ.ARC`.

Entry kinds by first word: `10 00 00 00` TIM image; `41 54 4D 30/31` ("0MTA"/"1MTA", sprite/anim sets);
`44 43 53 4D` "MSCD" (TALK/EVENT message sets); `50 41 4D 40` "@MAP"; `4C 4C 45 43` "CELL".

## Scenario archives

`DATA/A1/S01_1..S10_2`, `A1/SUB/S11..S13`, `EX/S24..S26`, `OL/S01_A..S25_A` (disc 1), `DATA/A2/S14..S23` (disc 2):
122 scripts, ~3.4 MB of script text in all. Each archive = entry 0 (index: u32 count, then pairs; holds the
flow and text entry numbers), TIM entries, then the **flow** entry (second-last) and the **text** entry (last).
Details: `text.md`.
