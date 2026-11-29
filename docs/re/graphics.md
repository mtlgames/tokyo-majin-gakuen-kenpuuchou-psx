# Graphics text survey

Every row is in scope (D10). The NDS repo's `docs/re/graphics.md` and `script/bgtext.json` (chapter cards, poems,
opening narration, date screens, battle banners, victory/defeat verses, help maps, card fonts) hold the same game's
picture text with English: reuse the wording and style.

## Done

- 2026-10-27: full-screen pictures in scenario ARCs (`tools/bgtext.py`, `script/bgtext.json`, build patches every
  copy by pixels): opening narration, 1997/1998 cards, 半年後/翌日/目醒めよ, whispers, dates/times, Gaiden dates, S08
  poems (one English line per Japanese row; deprofundis + lead share a screen), つづく, 26 chapter cards. Opening
  narration and 1997 card checked in game (`work/qa/opening`). Gaiden dates 4/8 and 10/28 (NDS) don't exist here.
- 2026-10-27: 完 end cards, staff credits (D16; unsure readings as initials, like the NDS staff roll), 26 portrait
  chapter cards (SYSTEM 1477-1502, white text inpainted from the art), 40 battle-start cards (SYSTEM 1530-1569 =
  NDS banner sets 1-23, 25-35, 39-43, 57; plaques refilled from a texture plate = per-pixel mode of all cards).
  Battle card checked in game (`work/qa/banner2`). The build asserts no redrawn picture is back to the original
  (the COMBO pass rebuilt SYSTEM.ARC after bgtext once).
- 2026-10-27: 鬪戦之間 card (1430) and victory/defeat verse screens (1437-1438) with NDS cell wording; sheets only,
  not seen in game. Vertical Japanese runs through the box gaps: keep wipe boxes contiguous.
- 2026-10-27: 1439 battle label sheet (4bpp; bgtext unpacks it): Battle Start, Ally/Enemy Phase, Left, Awakening,
  status icons as 3-letter tags (PSN PET PAR SLP CNF CHM BLD CRS RAS KON KUJ BLS). Battle Start and Left seen in game
  (`work/qa/labels2`); the game shows only each Japanese label's cell, so boxes follow the Japanese extents.
- 2026-10-27: title menu 1474 (New Game / Continue, seen in game `work/qa/title`), memory-card warning 1429 (+ the
  two speech bubbles), disc-swap prompts 1431-1436 (red text inpainted from the art: `inpaint` box option).
- Kept Japanese, as the NDS port: title logo 1427, 剣風帖 plaque 1476, the big 陽 / 陰, destination signboards
  1467-1471 (vertical calligraphy on photos).
- 2026-10-27: battle help pages 1732-1735 (character window, skill window, status, controls): white text inpainted
  (random nearby art pixel, never a grey), English drawn unsmoothed 11 px Liberation Narrow at the Japanese line
  pitch; page 2's 25 attribute/type icons copied into a grid beside their names (`erase` + `copies`). Seen in game
  2026-10-27: SYSTEM.ARC entries 450-453, opened by L2 during the ally phase (help menu), not on the formation screen.
- 2026-10-27: newspaper N_SYS (D18), 15 issues: `script/news/NN.json` + shared `template.json` (masthead, logo,
  In This Issue bar, three ads, moved per issue by a measured shift); format in template.json `_`; drafting aid
  `tools/debug/news.py` (page grid, `restack` = vertical print re-laid as rows, `preview` with fit report), brief
  `docs/news-brief.md`. Body 11 px Liberation Narrow unsmoothed; speech bubbles widened over the art with a 1 px
  frame (`border`); 6 px ad addresses left. Sheets only: the viewer is behind the destination menu (not reached).
- 2026-10-27: in-story art: graduation blackboard 1116 (Patrick Hand chalk, `inpaint: chalk`; the 相合傘 and a
  crossed-out scribble stay), Eri Amano's business card 177 and the kidnapper's letter 1399 (`angle`: print drawn
  level then turned; `within`: paper outline, inpaint and drawing clipped to it, so lines run under the photo),
  ADV_SYS 750 もじがはいる placeholder. Left: newspaper clipping 670 and magazine 1390 inner page (print blurred to
  grey dots, nothing legible), S07_1 Dr. Faust ransom letters 310/313/316 (collage of cut-out kanji; the text is
  also the dialogue, in English): todo.

## Seen in game (phase 8 gate)

Scenario pictures: `warp.py <scenes> --cue "build/tmgk-en-disc{disc}.cue" --every 20 --frames 40000 --out work/qa/gfx -j 4`
(the 35 parts whose ARC holds a picture), then `tools/debug/gfxseen.py work/qa/gfx/<scene>..` matches every frame
against each English and original picture (text pixels only: overlays and black whisper screens can't fool it) ->
`work/qa/gfx/seen.tsv` (en / JP / unseen) + `work/qa/gfx/pairs/<key>.png` (frame | English, 2x). It assumes a
full-screen picture 8 px down; pictures drawn elsewhere (one-line poem TIMs, battle overlays, banners, portraits)
need an eye check. SYSTEM.ARC pictures: `--keys SYSTEM.ARC` on any run dir.

- Run 2026-11-30 on build d9c94ad3 (35 parts): 92/134 scenario pictures matched English, 0 Japanese (the one "JP",
  S25_1@0x241000, is a dim fade of another English date card: the JP test needs a not-dark frame). All chapter cards
  whose part ran, opening narration, whispers, dates, S13_4 credits + end card seen. Unseen (not reached in 40k frames
  or drawn off the 8-px geometry): S02_2@0x7f000 (CHINESE FOOD sign, seen 2026-10-27), S05_1 map/0x19f000, S05_2
  whispers x4, S07_1 ransom letters x3 (seen 2026-10-27), S08_1 one-line poems x17 (eye-checked below), S10_1 compass,
  S15_1 x4 (ICE flags seen 2026-10-27), S17_1 x3 (Ikebukuro seen 2026-10-27), S22_1 x5, S26_1@0x145000. Next: look at
  the S22_1 / S05_2 / S26_1 pairs, run those parts longer (`--frames 80000`), and check each chapter card (26) is
  in seen.tsv as en.
- Defeat / game over verse 1438 "Song of the Road to Yomi": SEEN 2026-11-30 from `work/states/01_battle-fresh.sstate`
  (remade this day from the cold-boot `fresh_formation.py` state) with `tools/debug/hp.lua --var HERO=1` and End Turn
  x5 (route in docs/status.md): `work/qa/defeat/f006000.png`, zoomed, English. Then back to the title.
- Victory verse 1437: SEEN 2026-11-30 (`tools/debug/victory.lua`: battle state [0x80105418] = 0x2D victory / 0x2B
  defeat, from `01_battle-fresh.sstate`, verse ~f1700: `work/qa/verse_0x2D`, `work/qa/verse_0x2B`). FIXED: the
  battle snapshot covers x 8..188, y 16..146; both verses' English started at x 170 and lost letters under it.
  Text boxes now x 192..319 (JP columns start at 190), verse size 12, defeat title on 2 lines.
- 40 battle banners 1530-1569: ALL SEEN 2026-11-30 (`tools/debug/banners.py` + `banner.lua`: the banner is
  SYSTEM.ARC entry 0x76 + a0 of FUN_8005a76c (arg = byte [0x801053B4]+0x3E2); setting a0 on entry shows banner n
  in battle 1; poking the byte itself sends New Game to the Hall of Battle). Sheets `work/qa/banners/sheet_0..3.png`.
- Disc-swap prompts 1431-1436: ALL 6 SEEN 2026-11-30 (`tools/debug/discprompt.lua`, routes in its header): per disc,
  insert / wrong disc / please wait, Yang on the disc-2 cue, Yin on the disc-1 cue via warp.lua CHAPTER=13.
  Shots `work/qa/discprompt/{01_1,14_1}/final.png`, `work/qa/discp_show{1,2}`, `work/qa/discp_yin{1,2}`.
- S08_1 poems (one TIM per line, drawn at their own y): eye check `work/qa/gfx/08_1/f008240.png` (Baudelaire, full),
  `f014160.png` (2nd poem), chapter 8 card `f013500.png`.
- Run 2026-11-30 (2) on build 18a15b2f+: `warp.py 26_1,05_2,22_1,05_1,10_1,15_1,17_1,02_2 --cover --every 20 --frames
  80000 --out work/qa/gfx2 -j 8` (--cover: side stories warp as chapter 23 and the mash is faster) -> 107/134. ALL 26
  chapter cards now en (26_1 card seen). Still unseen: S05_1@0x19f000, S05_2 whispers x4 (not reached in 80k),
  S07_1 ransom x3 (seen 2026-10-27), S08_1 one-line poems x17 (eye-checked above), S10_1 compass; S25_1@0x241000 "JP" =
  dim fade of an English date card (false positive).
- Portraits 1477-1502: ALL 26 SEEN in English on the Load screen, `tools/debug/portraits.py` (pokes the chapter byte,
  the game saves at that chapter, then Load): `work/qa/portraits/loadNN.png`, sheet `work/qa/portraits/sheet.png`.
- 鬪戦之間 1430 "Hall of Battle": SEEN (`work/qa/hall/final.png`): chapter menu > Battle (route in status.md); it goes
  straight into a free battle (no banner shot yet: frames every 40 in `work/qa/hall2`, not looked at).
- MAJINOP.STR: SEEN in game, whole OP in English (Director .. Music cards, title logo, Produced by): a card whose save
  has chapter != 1 plays the OP at boot before auto-loading (`work/qa/discp1`, card `work/qa/portraits/save14/memcard1.mcd`).
  Then the chapter synopsis waits (circle does not advance it): disc-swap prompt not reached that way yet.
- S05_2 whispers x4 (Sagano's farewell): ALL SEEN 2026-11-30 (`warp.py 05_2 --cover --start 9 --every 20 --frames
  30000 --out work/qa/gfx4`, gfxseen 4/4 en, f8320-f10540). Finding a picture's scene: script command
  `ef01..s3bi<n>bg<id>` shows picture `bg<id>`; ARC entry k (offset table index, 0 = 0x800) = the k-th distinct
  bg id in script order (S05_2 entry 5 = bg1568); map the command's text offset to a flow label with the run log's
  `TAB` lines, then `--start <label>`.
- S05_1@0x19f000 墨田区 map and S10_1@0x1e7000 compass: SEEN 2026-11-30 by eye (gfxseen misses them: the scene
  draws them sepia-tinted). Map: `work/qa/gfx/pairs/A1_S05_1.ARC_0x19f000.png` (SUMIDA, gfx2 run f71480);
  compass: `warp.py 10_1 --cover --start 110`, `work/qa/gfx4/10_1_L110/f007240.png` (N/W/E/S; small kanji = D20 art).
  With these every graphics row of the survey is seen in game except the FMV parts noted in status.md.
- Newspaper N_SYS: viewer reached 2026-11-30: top-level mode [0x80104FDC] = 8 (`tools/debug/mode.lua`) opens the
  newspaper club room from a formation state; `tools/debug/news.lua` swaps the issue loaded by FUN_80063884
  ([[0x80105488]+0x122F]); runner `tools/debug/newsview.py` (all 15 issues, 5 pan shots each). ALL 15 SEEN in
  English 2026-11-30 (`work/qa/newsview/sheet_0..4.png`; L1 Wide / R1 Zoom hints English). Fixed on the way: issue
  picker "12oo"/"14 |" (2-cell numbers now padded, exe.PADDED), club plaque "News Clut" (fixed 3-cell plaque that
  drops each cell's last column: now "Press", pairs).

## Static sweep (2026-10-26, `tools/tim.py sweep work/gfx/sweep`)

2,031 unique TIMs (6,892 with copies) in both discs' DATA, 85 numbered sheets + `index.tsv` (number, file, offset,
bpp, size, VRAM, copies); reviewer findings per sheet range in `work/gfx/sweep/found_*.txt`. Not swept (no TIM
headers, formats unknown): UNIT.ARC / EFFECT.ARC (`0MTA` / `1MTA` sprite sets), MAP.ARC (`CELL` / `@MAP`), SKILL.ARC
(offset table, not ARC): check them if a tour shows Japanese the sweep didn't list. Font-drawn text is not here.

| Sweep # | Source | Text | Kind |
|---|---|---|---|
| 0-12, 35, 34, 101, 121 | S01_1, S02_2/3 | opening narration 風水―― (red vertical, one TIM per column step), 1997年 東京――秋, 1998年 東京――春, short red lines | narration card |
| 54, 97, 148, 170, 222, 258, 329, 434, 525, 597, 643, 686, 706, 1741, 1803, 1835, 1865, 1887, 1901, 1937, 1955, 2002, 2021, 1085, 1112, 1131 | scenario ARCs | chapter cards 第壱話 転校生 .. 第弐拾参話 咆哮, 外伝壱/弐, 最終話 (red brush, full screen) | chapter card |
| 1477-1502 | SYSTEM | the same 26 chapter titles on portraits (save/load or chapter select) | chapter card |
| 195-198, 240-243, 378-427, 617, 1979-2000, 1100-1111 | S05, S08, S10_2, S21_3/S22_1, S25_1 | white whisper lines (おいで・・・), S08 poem growing line by line, つづく, date/time captions (1999年12月31日, 午後10時03分), Gaiden dates with moon age (月齢) | narration card |
| 749, 1135, 2030 | S13_4, S26_2, S23_4 | 完 end cards (+ title line) | end card |
| 736-748 | S13_4 | staff/cast credit cards with sepia art (D16: translate) | credits |
| 1530-1569 | SYSTEM | battle-start cards: left place name, right 勝利条件 + goal (40 maps) | battle banner |
| 1439 | SYSTEM | battle label sheet: 戦闘開始, 味方/敵方 行動, 能力覚醒, digits, ailment kanji, 残り? | UI sheet |
| 1430, 1437, 1438 | SYSTEM | 鬪戦之間-like heading; victory/defeat verse screens (勝鬨之祝詠 / 黄泉国行之詠, 獲得金 ..) | UI |
| 1732-1735 | SYSTEM | battle help pages: キャラクターウインドウ, 技ウインドウ, キャラクターの状態, controller diagram | help screen |
| 1427, 1468, 1470, 1473, 1476, 1475 | SYSTEM | title logo 魔人學園 / 劍風帖 plaque, logo fragments, copyright (Latin) | logo |
| 1474 | SYSTEM | 初めから / 続きから | title menu |
| 1429 | SYSTEM | 警告: no memory card, save/load unavailable (+ あっ!) | UI |
| 1431-1436 | SYSTEM | 陽 / 陰 disc art with red insert-disc prompt line | disc swap |
| 1467, 1469, 1471 | SYSTEM | destination plaques 真神學園新聞部 / 如月骨董品店 / 真神學園旧校舎 | UI |
| 750 | ADV_SYS | AUTO + もじがはいる placeholder strip | UI |
| 1313-1357 | N_SYS | school newspaper 真神新聞, 15 issues x (masthead + headline, body, ads) | newspaper |
| 310, 313, 316 | S07_1 | letters with large vertical text (plot) | sign-in-art, DONE (ransom collage, seen in game) |
| 177, 1116, 670, 1390, 1399 | S04_2, S26_1, S12_1, OL | business card, graduation blackboard, newspaper clipping, magazine, note | sign-in-art |
| 104-105, 158-165, 213-214, 266-269, 303-305, 566, 578, 1790-1796, 1848-1850, 1866-1868, 1892-1896, 1916, 1928, 1200-1311, 820-822, 1899, 1403, 1512-1513 | various | photo-background shop signs, map labels, talismans, item icons, 華 on a jacket | minor art text, D20: legible ones DONE (104, 213-214, 566, 1790-1792, 1796, 1848-1850; `bgtext.photo`), rest kept (list in gen_bgtext.py) |

Earlier tour notes: title logo at VRAM (0,256), title menu (192,256); battle labels at VRAM (576,256); the opening
narration is TIMs in S01_1 (not the STR video). Videos (ASMIK15, MAJINOP, MAJINKOU .STR): check for on-screen text.
