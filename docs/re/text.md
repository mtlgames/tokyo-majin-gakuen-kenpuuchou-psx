# Text engine

## Encoding - verified (decoded known strings)

Shift-JIS (cp932) throughout. No compression found in any text container.

## Scenario scripts - verified by decode; edit safety a guess

The last entry of each scenario ARC is a plain SJIS, CRLF script in **the same dialect as the NDS port** (NDS
`tools/scenario.py` parses it; PS1 `S01_1` text = NDS `s002`). ASCII letters are commands, so text must stay
2-byte SJIS:
- `/N` labels (scoped: `/2` occurs twice in S01_1), `[ speaker ]` tags, `r` row break, `wc`/`wc_`/`wNc` waits,
  `l<base>(<reading>)` ruby, `pm/pn/pa/prNN` name variables, `fi..foc` captions, effect/command lines
  (`ef01x+000...`, `w90`, `si0se001`, `xa5f60c1`, `mi0mu30`).
- Differences from NDS: PS1 writes `・・・` where NDS has `…`, and dakuten in ruby as `と゛`.
- Second-last entry = **flow** bytecode: u16 BE count (0x141 in S01_1), then 6-byte records (u16 BE id, u32 BE
  offset into the flow itself). **Guess:** keyed by label id, not by text offset (as on NDS), so text may change
  length. Prove in the engine spike.
- **Choice menus are in the flow, not the text** (verified 2026-10-25, 07_2 Voodoo menu): each option is
  `00 02 00 nn` (nn = option index) then NUL-padded SJIS in a 36-byte slot; 710 options in 40 flows, longest 34
  bytes. Replaced in place, no relocation (`scenario.choices` / `patch_choices`, script/ja/CHOICE.json); the
  menu shows ~22 cells, the slot caps English at 34 letters.
- RAM (S01_1, prologue): text at 0x8017BB10, flow right after at 0x80195B14 (heap blocks; a 2-word header precedes
  the text). Largest text entry: S08_1 125 KB. **Unknown:** heap room for grown text; measure in the spike.

## Message box - verified (disasm + screenshot)

- 2 rows x 23 cells (0x17) of 12 px; row 2 is indented with full-width spaces under the speaker tag.
- A row shows at most 22 chars, and each ASCII byte of `[ name ]` counts as one (Japanese rows top out at 22 by
  that count; English packed to 24 lost its last 2 pairs, playtest 2026-10-26). scenario.py wraps tag rows 2 cells
  shorter.
- Parser 0x8006BCxx copies each SJIS char as a halfword into a 512-entry backlog ring (2 x 23 halfwords = 92 B per
  entry; base `[0x801054C0] + 0x156EA`, index at +0x20EEE). Select shows the backlog.
- Dialogue advance in emu.py: **R1** (circle and cross did nothing in the prologue; check in DuckStation).

## Font - verified (disasm)

12 x 11 px, 1 bpp, 22 bytes per glyph (11 rows of u16, top 12 bits), **in the EXE**:
- 0x800D0C24: non-kanji (SJIS 0x8140-0x84BE), index from `0x800228D4` (row 0x81/0x82/0x83/0x84 sub-ranges)
- 0x800D392C: JIS level 1 kanji (SJIS 0x889F-), 0x800E37FC: level 2 (0x989F-)
- `0x8002281C` SJIS -> glyph pointer; `0x80022478` draws one char: expands 1 bpp to 4 bpp and LoadImages a 12x11
  glyph (3 VRAM words wide) into a ring of glyph slots (`$gp+0x1568` index, `$gp+0x1560` count), then a sprite
  draws it. No full font sheet in VRAM.
- `0x8007E3AC`: leftover font viewer (walks SJIS codes from 0x989F); may help the debug tool.
- A small 8 px ASCII/number font (menus, battle) sits in VRAM near (640,250); its source is not traced yet.
- Plan (phase 5): NDS-style digraphs (two letters per 12 px cell) by overwriting level-2 kanji glyphs the English
  doesn't use: no renderer change, 46 letters per row. VWF hook as the alternative.

## Other text (`tools/jpinv.py` inventory, chars of SJIS with kana)

| Where | Chars | What |
|---|---|---|
| scenario scripts (A1, A2, SUB, EX) | ~800k | dialogue, see above |
| `DATA/TALK.ARC` (50 MSCD entries) | 164k | chat with choices: `【京一】` tags, 8-space indent rows, choice lines |
| `DATA/ITEM.ARC` | 30k | item/equipment descriptions |
| `SLPS_014.32` | 10.6k | menus, save/memory card messages, technique and item names and descs, shop prompts |
| `DATA/OL/Sxx_A.ARC` | 8.8k | battle lines per stage (e.g. 東に、少陽青龍！) |
| `DATA/SYSTEM.ARC` 80-116 | 5.3k | plain SJIS line lists (battle quotes / incantations) |
| `DATA/EVENT.ARC` (MSCD) | 5.2k | enemy technique names, battle goals (全ての敵を倒せ！) |
| `DATA/MAP.ARC` | small | mostly false hits in images; check |

## MSCD message sets (`tools/mscd.py`) - TALK verified by roundtrip; EVENT parse verified, edit safety a guess

Block: `MSCD`, u32 2, u32 size (whole block), u32 0, then 4-aligned records `u16 op, u16 id, ...`:
op 8 = `u16 n` + n bytes SJIS incl. NUL (padded to 4); op 7 = `u16 0, u16 0, u32 value` (12 B); in EVENT also
op 0/10/11/12 (4 B), op 9 (12 B), op 5 = `u16 0, u32 target` (8 B), target = offset from the first record
(all 96 jumps land on a record start, all backward). So EVENT text can grow if op-5 targets are relocated.

- **TALK.ARC** (`tools/talk.py`, `script/ja/TALK.json`): 25 entries, each a u32 offset list (first = list size,
  last = end) of MSCD blocks; 378 chats, every one the same shape: ids 0-2 opening (3 rows, `【name】` on row 1,
  rows 2-3 indented by the tag width), 3-5 the choices (<= 7 cells), 9-11 / 23-25 / 37-39 the replies, op 7 =
  affinity changes. Only ops 7 and 8, no inline codes; the engine reads by id (guess: length-safe; check in game).
  Shown from the between-chapter schedule screen, option 【話】 (talk with a party member). A warped chapter has no
  party (only the hero, who can't be scheduled): `warp.py 01_2 --party 0,1,2,3,4` sets it.
- **Character table** - verified (warp with party, schedule screen lists them; chat opens): `[0x80105454]`
  (0x80145B5C), 26 entries of 0x19C, id at +0x59 (0 hero, 1 京一 ... 25 比良坂), name SJIS at +1, byte +0 bit 0x80 =
  in party (played state: 0x90; 0x10 unknown), +0x198 = chosen schedule + 1. Schedule code 0x8002C93C (EXE).
  Stats (2026-12-09, status screen vs dump + EXE clamps): +0x36 max HP u16 (999), +0x18E HP, +0x39 / +0x3A (255),
  +0x38 (5-99), +0x3B AP (99), +0x58 level, +0x5B EXP (level-up at 100). Join = 0x8004A7A0 (levels to party avg).
- **Schedule screen** (route): circle (予定), circle, down to the member, L1/R1 pick the activity (L1 once from 部 =
  話), circle; the chat opens ~300 frames later. Chat choices: circle picks.
- **EVENT.ARC**: 86 entries, one bare block each: technique table (entry 0: name + half-width-kana reading, ids
  0x46/0x47), per-battle scripts with goals (全ての敵を倒せ！).
- **EVENT field sizes - verified (disasm + crash, 2026-10-26).** The loader keeps a pointer per MSCD id at
  `$gp+0x1808` (+4*id). `0x8004D130` strcpys ids 6-10 into the unit record: +1 surname, +8 given (7 bytes each:
  6 + NUL), +0xF / +0x18 kana, +0x21 nickname. `0x8004D390` copies tech 70/71 into 23-byte fields. `0x8004C68C`
  copies the place (id 4) into the 40-byte buffer `0x8010BE60`; the goal (id 3) is kept as a pointer
  (`$gp+0x1a64`). `0x80041660` (formation portrait caption) builds surname + 　 + given in a 16-byte stack
  buffer: "Houraiji　Kyouichi" (19 B) overwrote $ra and crashed (PC 8004172C). event.py enforces the sizes; long
  names are condensed strips (glyphs.strip), enemy names may spill into an empty given record.
- **Name entry slots** (verified, watch + disasm 2026-10-26): 6 halfword slots at `[[0x801054C0]+0x256CC]+0x52A`
  in a heap block that is not cleared (it held a CD sector). Init (`0x8008703C`, also `0x80088900`) copies the
  record's name (+0x21 for the nickname) until a NUL slot; confirm (`0x80089AFC`) packs every slot that is not 0
  or 0x8140 back into the record. A 4-code English default left slot 6 stale -> "Hi-chan 園"; event.py pads
  nicknames with 0x8140 to all 6 slots.
- **Name containers - verified (Ghidra decompile `tools/debug/ghidra_dump.sh` + emulator draw log, 2026-10-27).** Text goes
  to VRAM first, then a sprite copies it out: `0x80021D74` (8-px cells, `0x80022344` packs 12-px glyphs to 8) and
  `0x80021E54` (12-px cells) take (sjis, RECT*), return the widest row in cells. Formation unit list: `0x8003230C`
  writes surname (+1), or given (+8) when record +0x2E bit 0x80, 8-px font into VRAM slots of 6 halfwords (24 px,
  3 cells) at x 0x280 + 6*(col + 2*(i%2)), y 0x30 + 11*(i/2); width*8 kept at plate +0x40. Plate callback
  `0x80031E78` (plate 104 x 13 px): name sprite centred in x+9..x+33 row 1, HP icon at x+32, numbers x+40, icons
  x+84 / numbers x+92; row 1 x+1 (0x80031FE0): record +0x198 (schedule + 1) != 0 -> 7x7 activity icon (0x80021100,
  u (n-1)*8, v 0xF0), 0 -> " ?" (0x80103C08, 6-px font; not the hero); row 2: level x+1 ("%2d", 0x80103C0C), fist icon x+32 (the name, 11 px tall, spans both rows, so its slot
  can't grow past x+32). Card flag: record +0x2E bit 0x80 = given name (ids 1, 4, 12, 13, 24; static, read from
  RAM). D23 wide cards (`namepairs.asm`, replaces the D22 24 px strips): plates 104 -> 136 px (card setup
  `0x8002B4FC`: plate w at 0x8002B5C0/E4, column step 0xC8 -> 0xA8 at 0x8002B6A8, stone texture u % 64), stats
  and icons +32 px (0x800320C8..0x8003223C), name area x+9..x+63; card_name (jal at 0x800323D4) draws
  `build.card_names` in full letter pairs with `0x80021E54` (12-px cells) into 5-cell VRAM slots (x 0x280 + 15 *
  slot, 0x8002B588 / 0x8003237C). Formation help box (state 0, jump table 0x800111C4 -> 0x8002BA50): forced units
  (record flags & 0x90) get tags at 0x8002BE04 (8-px names, VRAM 0x1C0 + u/4, y 0x124; 28 px plates, 6 a row); D24
  draws them with card_name (tag_name) in 58 px plates, 4 a row, box 256 px at x 32. On the cards, a name over 54 px shows the other name; the hero keeps the typed record.
  D45 (one column, 2026-12-09): column step 0 (0x8002B6A8), the draw branch 0x80032410 draws only plates
  13*col..+12 (col = 0x80105040) then `page_mark` ("1/2", 0x80026BF0 at 148,212); unseen plates skip their slide-in
  until first shown. Fixed-x boxes +72: state 1 menu (0x8002C0C8/15C/160), state 3 panel (L1/R1 0x8002C39C/3AC,
  0x8002C4D0/4D4/598/59C) and its stat strip (y 0x2F, the `shift_a0` list 0x8002C62C..8B0). Portrait x 184 always,
  back in its original OT entry 51: D23's entry 1 drew it over the chat text (chat runs inside 0x80032AEC, state 6).
  Chat hang (not a bug of ours): TALK.ARC entry = interval (chapter - 1), block = character id - 1; entry 0 has
  Kyouichi only, so Talk with a member who joined early (warp --party, test cards) runs a missing block forever.
  Plate object (0x48 B, 0x8001F7D0): +0 target rect, +8 current rect (drawn; culled at x > 320), +0x18 duration,
  +0x1C elapsed, +0x38 record, +0x3C VRAM name slot; 0x8001FC18 steps it. Old text below (before D45):
  Portrait (`0x800328F4`, 96 px) and caption/club centre (s4 at 0x8002B93C) follow the cursor column
  (`0x80105040` = gp+0x15E8): x 152 when the cursor is in the left column, 72 in the right. OT (ClearOTagR,
  s6 = entry 1 = cards): portrait 51 -> 1 (0x8002B8CC; added before the cards, so drawn over them), caption and
  club name 1 -> 0 (caption_mid writes the arg; 0x8002B97C / 0x8002BA20 nop). Portrait caption `0x80041664` (called by `0x8002B7B4`): VRAM
  slot cleared to 7 cells (x 0x280, 21 halfwords; club name slot follows at 0x295), sprite width from the return,
  centred at (320-w)/2, y 0xD0 (D25: 0xC4 at 0x8002B954; club y 0xC2 -> 0xB6 at 0x8002B9F4; portrait 96x160 at
  y 60, dark band y 180-220; "n/m" count `0x800331B0`, 16x12 sprites, x/y immediates at 0x80033320/3424/3520/35D4/36CC); shown while the cursor is on a unit (formation state byte 0x80105054 = 4; 3 =
  club/stat panel, club name above it; the panel's 8-px 部活勉強休息遊び話 labels sit in VRAM (0x280, 12)). D21
  (`namepairs.asm` long_draw12, glyph run 3040-3080): the caption's draw call (0x800416FC) reads the character id
  (s2+0x59) and draws a prebuilt "surname CR given" in full letter pairs, rows centred (`build.long_names`); the
  hero (id 0, typed) gets 　 -> CR. `EXE_PATCH`: caption VRAM slot (0x280, 24) x 24 rows, sprite 24 high; club slot
  0x295 -> 0x2A0. Seen (fresh state + RAM poke of the new code, interpreter): "Houraiji / Kyouichi" inside the
  portrait; state 3 (poked) "Kendo Club" above it intact. Technique / unit info headers `0x8003EE78` / `0x8003F1A0`: VRAM (0x280, 0x74), width
  from the return.
- **Status header - verified (trace + emulator, 2026-11-15).** 0x8002DB60 (record [[gp+0x19D8]+0x38]): calls the
  portrait caption 0x80041664 with RECT (0x280, 0) (0x8002DBB4), the kana readings (record +0xF / +0x18) through
  the shadowed half-width-kana draw 0x80026BF0 (0x8002DCE0 / 0x8002DD08; given at x + 22 + 12*(strlen(surname)/2)),
  then blits the caption sprite 84x11 from (0x280, 0) at (s4 + 10, s3 + 7) with 0x80026AEC (0x8002DD54). VRAM
  (0x280, 12..47) holds the equipment names here; y 60-95 was free (dump). D27: caption at y 64, where long_draw12
  branches to stat_draw (one row "given surname": build.status_names, typed hero name reordered at 　); sprite
  108x11 at s3 + 3 (the box shows s3-2..s3+19; two 12-px rows did not fit). 0x80041664 clears a2*7/4
  halfwords (a2 = its 3rd arg); the status caller never set a2, so it is forced to 16 (0x8002DBA8).
  Other 0x80041664 callers: 0x8002B934 (formation, y 24, size arg 12), 0x8004DAD4 (battle info panel, below).
  long_draw12 sends size arg 16 (status, panel) to stat_draw; ids >= 26 (enemies) take its reorder path, except
  names split over both records (split_sep, table build.split_givens).
- **Battle unit info panel - verified (trace + emulator, 2026-11-29, D31).** Window `0x8004D72C` (88x50, x 0xE0 when
  the cursor x < 0x60, else x 8 / y 0xB2; second panel (attack target) 0x36 lower / higher); contents callback
  `0x8004DA58`: 0x80041664 with size arg 8 (8-px cells) into VRAM (0x280, 48) / (0x280, 60) for the second panel,
  sprite 56x11 (fixed w at 0x8004DAF4) at x+0x16, y+3; name field 0x8001FF08 at x+0x14, 64x14 (colour 3 if record
  byte 0 bit 0x80, else 4). Record +0x59: hero 0, enemies 67 etc. D31 (build.py EXE_PATCH): size arg 16, sprite w =
  returned px, field 112, window 136 at x 0xB0 (cursor thresholds 0x90 / 0xB1), left-side y 0x8C (the wide panel
  covered the "Left" move counter at y 192-228). Lower rows (callback, X = window x): Lv label X+5 / number X+4;
  icons X+4 and X+0x22 (2nd column, from sp+0x48), numbers X+0xC and X+0x2A / X+0x30; HP bar X+0xC, Y+0x1A,
  HP*50/max (back 50); grid 0x8004EBD4 / 0x8004F450 at X+0x3E, Y+0x11; EXP 0x8004E83C (X+3, Y+0x2B: label, bar
  x+16 68 px; also called by the status screen at 0x8002EE9C). D31 spread: grid +48, 2nd column +24, HP bar 98,
  EXP bar 112 for the panel only (namepairs.asm exp_wide sets EXPW around the call; exp_scale / exp_back read it).
- **Battle unit list - disasm + VRAM dump (2026-12-06, D41).** Setup 0x80036908 (units with record +0x5A > 1 and
  id != 'a' into 0x801074A8, count 0x80107524; cursor 0x80107530, first row 0x8010752C); list 0x8003713C redraws
  every frame: ClearImage (0x1C0, 0x10C, 64 hw, 0x78), then per row (s0 record, s3 = VRAM y 0x10C + 12 * row, s4
  / s5 list x / y, fp unit index): page stats (0x169C: 0-3) as 8-px cells at x 0x1C6.., name (record +1, or +8 if
  +0x2E bit 0x80) 0x80021D74 at (0x1C0, s3) (0x800376FC), sprite 0x80026AEC at x s4 + 2 + (26 - w) / 2, y s5 +
  16 * row + 3 (0x80037754; sp+0x48 = 7 on the cursor row unless 0x16B0, else 0), plate 0x8001FF08 26x13 after
  it, stats sprite 0xB8 wide at s4 + 0x21. Header row 0x80036F58 (labels 0x800F6558 by page). Texture page (0x1C0,
  0x100): rows use halfwords 0x1C0-0x1F3 at most; 0x1F4-0x1FF free for y 0x100-0x1FF (dump, page 0). D41
  (namepairs.asm ul_name / ul_sprite): every row draws stat_str's name in 12-px cells at x 0x1F4, 4 cells a row (other
  rows at y s3, first 26 px shown; the header overwrites y 0x100-0x10B), the cursor row at y 0x188 with a scrolling
  26 px window (one or two sprites).
- **Display widths** (playtest 2026-10-26): formation list name ~3 cells, status header surname / given 3 cells
  each, enemy panel ~5.3 cells (surname + given), technique menu ~11 cells.
- **Scene captions (`fi..foc`)** - verified (disasm + emulator, 2026-10-26). The parser (`fi` at 0x8006B5E4)
  calls put-char 0x8006764C per char: glyph into a VRAM column (pen base+0x139B0, x 0x220, y += 12), count at
  base+0x213C9 (base = [0x801054C0]). Drawn by 0x800687A4 tail (0x80068CA4..): glyph k from texture (0x80, 12k,
  11x11) to screen (0x118, 30 + 14k); behind it a dark gouraud band, 21 chars x 4 POLY_G4 quads (8x7) built at
  0x800666A8 (x 278, y 14 + 14k), corner colours set per frame by 0x8006845C (fade via base+0x139C0). Original
  is tategaki down the right edge; `build.py EXE_PATCH` draws text at (20 + 12k, 14) and transposes the band
  (quads 6x8, rgb1/rgb2 setters swapped). Room: 21 quads = 19 chars + the 2 fade ends (also the VRAM column,
  21 x 12 rows, and the 23-halfword backlog row with its two ■ marks).
- **Recaps (`lsNN..le`, DATA/OL/Sxx_A.ARC)** - verified 2026-10-26. Command `l` (jump table 0x80017300 + 4*(c -
  'a'), handler 0x8006B3AC): `ls` sets mode byte base+0x217A1 (full-screen tategaki, 16 lines x 20 chars, grids
  base+0x210F4 / 0x21244, per-line wipe base+0x213A9), `le` next line (VRAM pen base+0x139B8, x 0x180, y += 12),
  `lo` ends. Drawn by 0x800687A4 (0x80068B24 loop): line c at x 0x127 - 18c, char k at y 40 + 14k, red.
  `build.py EXE_PATCH` lays lines out as rows: x 70 + 12k, y 12 + 14c (15 cells, centred). The scenario loader
  0x80065944 reads OL\S%02d_A.ARC (chapter byte) when word 0x80104D80 is set; to see one, set it at the warp
  (sprintf with the chapter byte, which is scene chapter - 1: `warp.py 02_1 --recap` shows S01_A, full page
  ~f9000; byte 0 -> S00_A, no such file, black screen).

## ITEM.ARC - guess (structure only)

362 entries: ~190 bare SJIS descriptions (CR = row break, rows ~17 chars), ~170 TIMs, ~20 sub-archives (u32
offset list, 0x800-aligned) of description + TIM pairs (equipment). 304 unique sub-archive texts.

## EXE strings (`tools/exe.py`) - roundtrip verified; insert verified in emulator 2026-10-26

C literal pools at file 0x800-0x9000 (RAM 0x80010000-) and 0xF4000- (0x80103800-), 4-byte aligned, NUL-padded.
1,204 on-screen strings (full-width text, referenced): ~1,080 by data pointers (tables), 126 by lui/addiu in code
(pinned: must fit their slot). LF-terminated strings are memory-card printf debug lines, not shown. Rows split by CR
(technique descriptions: 2 rows of 16 cells under a 【属性】【種別】 header, box measured = the Japanese width).
`{pn}`/`{pm}` name variables appear (nickname suffix forms at 0x80104AF4-). Packed label sets drawn by substring
(`部活勉強休息遊び話`, `無愛悩喜友同悲冷怒`, `敵味方切り替え並び替え終了`.. `exe.PACKED`) are not translated until
their readers are traced. Status screen: equipment name box ~13 cells ("Wristband" fits; JP リストバンド is 6).
Second glyph indexer `0x800228D4` (status screen, name entry; table-driven per half-row, tables 0x800F5B9C /
0x800F5C1C) agrees with `font.jis_index` for every pool code (checked).
- Name entry: pressing circle on the grid types the char under the cursor: an r1+circle mash across a name screen
  fills slots with 亜. Mash R1 only up to each entry screen.
- **Name pairs - verified (emulator, 2026-10-27; `tools/namepairs.asm`).** Two insert functions, entry object
  `[[0x801054C0]+0x256CC]`, cursor +0x578 (0-6), each with a grid path (char in sp+0x18) and a table path (page
  type +4 = 0: kana and A-Z pages, char via a register). Name screen 0x8007BC00..0x8007C2D8: surname cells
  +0x4F2 + 2c, given +0x4F9 + 2(c-3) (7-byte records), s0 = cursor-3; writes at 0x8007BDC8 / 0x8007BEE8 (grid),
  0x8007BFB0 / 0x8007C0D0 (table). Six-cell screen (nickname) 0x8007C2DC: cells +0x52A + 2c. Filling a non-empty
  cell runs an overwrite animation that leaves the old glyph on screen. The patch turns a typed full-width letter
  into code k = L*53 + R (L 1-52 A-Z a-z, R 0 = empty), SJIS lead 0xEB + k/188, trail 0x40 + k%188 skipping 0x7F,
  and merges the next letter into a one-letter cell before the cursor (not across the surname/given split): 6
  letters per name, 12 per nickname. Insert tail 0x8007C268 (cursor++ to 6 at most; at 6 obj+0 = 4) goes through
  cursor_hold: a typed lone letter keeps the cursor on its cell (`held` = cursor + 1) and the next letter merges
  into the cell under the cursor; the cursor moves on (surname -> given after 6) once a cell holds two. A default
  name's lone "u" is not `held`: overwritten. R1 moves on by hand (L1/R1 move the cursor). Del (0x8007C7FC, a
  backspace; obj+0x4EB = 1 clears the current cell) goes through del_hold: a held lone letter is the one cleared.
  Six-cell (nickname) screen the same: tail 0x8007C6E0 (cursor_hold6), Del 0x8007CD08 (del_hold6, obj in v1).
  Before 2026-12-16 the cursor ran one cell ahead (merge into the previous cell) and the 6th surname letter went
  to the given name. The glyph lookup 0x8002281C (all 4 draw routines, each expands at once)
  composes lead >= 0xEB from 6-px letter halves into one 22-byte buffer, so any pair draws with no pool code and
  survives save/load. Code + table sit in level-2 glyph runs no text uses (`font.NAME_RUNS`, out of the pool).
  Del clears a whole cell (both letters). Seen: name screen, nickname screen, dialogue ("KLMNO -kun").
- **Half cells - verified (emulator, 2026-12-12; namepairs.asm half_draw).** 0x80022478 (a0 SJIS ptr, a1 RECT*)
  LoadImages one 12x11 glyph at RECT.x (VRAM halfwords, 4 px each: no 6-px step), RECT.x += 3, ring of 100 slots
  reset each frame. Dialogue calls it from 0x8006C16C, RECT [0x801054C0]+0x139B8, one char per 2 frames; the box
  shows as many cells as chars drawn. A name code with an empty right half (k % 53 == 0; k = 0 = half space) shifts
  the following glyphs 6 px left in 1 bpp (carry), so odd names and padded literals before {pn} leave no gap;
  glyphs.encode / encode_name emit them. Code lives in the Cyrillic glyphs (font.HALF_REGION): the pair pool is full.
- **Non-kanji glyph index - verified (disasm 0x800228D4, 2026-12-16).** Table 0x800F5B50: (base SJIS, base glyph)
  halfword pairs per run, glyph = code - base + glyph: hiragana 0x829F -> 209, katakana 0x8340 -> 292, Greek 0x839F
  -> 378, Cyrillic 0x8440 -> 426, box drawing to 523. Until 2026-12-16 font.py put small digits, Greek spare and
  HALF_REGION at 314-427 (katakana シ..ヶ + Greek): the name entry katakana page drew code bytes; build.py now
  asserts the regions against this table.
- **Copy sites - verified (disasm, 2026-10-26; `tools/debug/copysites.py`).** $gp = 0x80103A58 (set at 0x800B1F3C).
  strcpy 0x800B2AA8, strcat 0x800B2988, sprintf 0x800B3538: 186 calls. Literal and table sources: only the lucky-bag
  gods grew (handled). The 58 with runtime sources are all safe: number strings from 0x80022590 (value, digits, buf
  -> v0), ;1 / \DATA\%s.ARC file names, %3d formats, EVENT records (unit names 7 B, combo / technique records at
  [0x801053F0] (37 x 62 B) / [0x801053F8], sized by event.py), hero surname / given (record +1 / +8, 6 B),
  the memory-card title template 0x800F5D70 (data, never translated). Rule that keeps buffers safe: each source class
  stays within its longest Japanese entry. Exceptions: speaker names 0x800FADB8 (strcmp only, 0x800776B0) and
  address forms 0x800FAA38 (expanded byte by byte into dialogue, budgeted by the scenario).
- **Inline initialisers** (`char buf[] = "..."`): the compiler copies the literal with lw/lh/lb (lwl/lwr) from
  lui(+addiu) or $gp + offset, the Japanese size with its NUL (0x80029B84 copies ロード as 7 bytes; 0x80035384 9 bytes
  from 0x80011164). `exe.inline_copies` finds them: such strings are pinned and their English needs its NUL inside
  `copy` bytes. Before 2026-10-26 the $gp ones were movable: "Load" / "Save" moved and the save screen header read
  other strings' bytes. 8 labels reached only by $gp joined the extraction then (ＬＶ, 名前, 出身地, 寄り道, －－－,
  ＜味方, ＜攻撃, 地下).
