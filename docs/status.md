# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **v1.0 published (2026-12-17, private repo):** GitHub release v1.0 on mtlgames/tokyo-majin-gakuen-kenpuuchou-psx
  (PRIVATE): TMGK_EN_v1.0.zip 146,171,963 B + docs/extras.zip. Build 4c4131b: disc 1 b60cd549, disc 2 860c9038; log
  work/qa/release_ps1_r3.log. D53 (row 2 under row 1 for every tag) checked in emulator on the longest tags. qa_gate
  waived for b60cd549 (user; D52 crash-checked 72/72); 01_1 sheets re-reviewed ok. patchaudit local fix re-applied.

- **Name entry fixes (2026-12-16, D52):** katakana page garbled + "OK愛": font.py put small
  digits / Greek spare / HALF_REGION 64 glyphs low (over katakana シ..ヶ); now Greek 378-425 / Cyrillic 426-491 per the
  game's table 0x800F5B50 (build.py asserts it). Item card digits were reading half-cell code bytes before this: glyphs
  378-387 now the small digits (static render; no item with an Effect value in the 01 battle). EXP bars SEEN on a
  fresh cold-boot battle (`work/play/v52`, EXP poked via unit data +0x5B): panel and status bar half at 50, full at
  99 (`work/qa/exp_check.png`). Equip card (Wristband +4 / +0) SEEN. Item card "Effect 100" SEEN (kps1 ch20b2/0005
  state + exe_refresh, `work/qa/ic_ch20b2`; other letters garbled = stale pair codes in RAM). Crash checks on this
  build: smoke both discs ok, cold-boot entry route to birthday ok (`work/qa/entry_d52`), warp tour 72/72 ok
  (`work/qa/tour_d52`). kps1 ch21/0022 and ch14q/0074 states crash PCSX-Redux on load with any disc (their own
  included): unusable states, not the build. Name screen cursor stays on a typed half cell, 6 letters then Given:
  namepairs.asm cursor_hold / del_hold / `held` (SEEN: over the default name, 5 + R1, 5 + Del; `work/qa/name_t6`,
  `name_t5`, `name_td`). Nickname screen the same (SEEN: 12 letters over "Hi-chan", 5 + Del; `work/qa/nick_n12`,
  `nick_nd`; state `work/states/01_1-nick-cold.sstate`). Cold-boot name screen state:
  `work/states/01_1-nameentry-cold.sstate` (route: boot + mash R1 to f26400 with work/qa/blank.mcd). The v1.0 release
  build predates this: rebuild the release.
- **Hometown screen left-aligned (2026-12-16):** EXE nudged all but the 4-kanji prefectures (index
  0x11/0x20/0x2E) right: list +6 px (English overran the red cursor box), input box +1 VRAM u (8-letter picks
  clipped). namepairs.asm zeroes the 4 nudges. SEEN cold boot `work/qa/home4` (list), `home7` ("Kanagawa" in box).

- **v1.0 release gate passes (2026-12-14, not published, not pushed):** `release.py --version 1.0 --force` rc=0 on
  9d0ad22: release/1.0/TMGK_EN_v1.0.zip 146,217,708 bytes; disc 1 sha1 a1baf2db.. (carries 57.1 MB, patch 49.4 MB),
  disc 2 sha1 740392bf.. (carries 85.1 / limit 88 MB, patch 90.0 MB); log work/qa/release_ps1_r2.log. This stretch:
  D49/D50/D51 style sweeps (--. / --, / laughs by kana), NDS/Oboro carries (D43, same line number only: S17_2-0492 and
  S15_1-1423 had been carried to the wrong duplicate, reverted), polish passes 4-6, story delta gate passed, tour with
  `--cue build/tmgk-en-disc{n}.cue` 144/144 ok (05_1 long-tag row 2 at the left = LONG_TAG by design).
  patchaudit (shared skill, local fix, uncommitted): CHUNK = 2352*2048*4 and blocks of <= 2 byte values count as
  fill (the SYSTEM.ARC 0x33 sector). The skill folder gets reset to upstream: re-apply before release.py.

- **Polish pass after the story review (2026-12-13, uncommitted):** all 163 open polish.md items ticked (157 fixed,
  6 waived: S10_1-0204/0477/0550/0677, S15_2-0028, S18_1-1613); ~70 D43 regressions restored to the pre-16e9273
  wording. Sweeps: D34 Inugami "you lot", ケケケ = "Kekeke", D35 nee-chan; laughs per the D44 note (Fufufu = Maria
  only; others' ふふ = "Hee hee", one spelling per character; 127 lines). The 140 NDS hard
  breaks 16e9273 copied into PS1 dialogue dropped (PS1 wraps; the 46 older hand-set breaks, S01_2 etc., kept).
  Other-repo copies of every reworded line: work/qa/d43_restore.tsv (ps1_id, nds:/oboro: id, new English; PS1 text,
  so NDS needs its own breaks) for the next cross-version sync; the NDS and Oboro repos were not edited.

- **Visual-QA fixes (2026-12-13, round chunk_72f66ebf1bd4):** (1) half-cell state leaked across messages:
  namepairs.asm `half_draw` kept a RECT's phase/carry after the RECT moved on (new row/message), so a later message
  in the same box resumed it when its text reached the saved x, y: last letter of a word lost, a stray half cell
  ("begi n", "eve rything", "tr i", "Ryuumei>- no", "won't you  trust", S23_1-0022, S13_4-0065, S14_1-0025,
  S22_2-0004, S19_2-0028). Now a same-RECT call at another x, y drops the saved state. SEEN fixed on all five.
  (2) `scenario._fit` balance shrank every row alike, so long tags (>= LONG_TAG) left row 1 ~3 cells ("[ Chinese Youth
  ] Where"); now a common cap: 1322 long-tag lines re-wrapped (row 1 fuller), no other line changed. SEEN S17_1-0030,
  S24_1-0045. Full tour re-run on the new build (72/72, smoke ok), qa_gate init: 45 of 144 sheets changed and need
  verdicts, work/qa/chunks/chunk_fa5a98cb4e7d_000.txt and _001.txt.
  Not changed: rows 2+ under a long tag start at the box's left (kps1 ruling); unselected choice rows spread their
  cells ("He ad", "Ce me te ry", 08_2) - a different drawer, not looked into; even-length speaker names drop the space
  before "]" ("[ Sagaya]", pre-existing). Pair pool: 2658 of 2664 used.

- **Release v1.0 prep (2026-12-13, not published):** release.py gained the skill gates (story chapters regenerated +
  qa_gate init, manifest .build check, template placeholders in both READMEs, unfilled `{x}` fields, xdelta -B on
  re-apply, patchaudit MAX_CARRY_MB 16); README.md got Playing / Known issues / Credits. `release.py --version 1.0
  --force` passes build, check, smoke x2, jp_left, textcover (47108/47108), polish, debug-off; STOPS at qa_gate:
  visual tour 144 sheets stale (ran on 9c20bbce, build now 196b2edd), story pass 48/49 chapters without a verdict.
  D47 (user): carry limit per disc just above the movies (MAX_CARRY_MB {1: 60, 2: 88}; carries 57.1 / 85.1 MB, patches
  49.4 / 90.0 MB); full QA re-run. "Verbatim original data" 8.2 / 12.4 MB was mostly patchaudit's own miscount: its
  CHUNK (16 MiB) is not a multiple of 2352, so per-sector counts drift a sector per chunk and unchanged STR sectors
  next to re-encoded ones get flagged (sector-aligned recount: disc 1 1 sector, disc 2 67). xdelta -W 16 MiB takes
  disc 2 to 1. Left: 1 sector per disc, SYSTEM.ARC entry 13 (redrawn TIM) solid 0x33 fill moved a sector, which
  xdelta encodes as runs; patchaudit counts it (fails on any verbatim byte). Needs a skill fix (CHUNK multiple of
  2352; near-uniform blocks not verbatim) before release.py can pass. QA re-run: tour started 2026-12-13 on
  196b2edd (`warp.py all -j 4`); story chunks work/qa/story/chunks (48, one chapter each). release/1.0 still holds
  the 1 Dec build.

- **Done (2026-12-12, playtest kps1 `work/playtest/kps1/report.md`):** High 1 half cells (no gap around the hero's
  name, namepairs.asm `half_draw`, Cyrillic glyphs as HALF_REGION); High 2 formation count digit on the English
  "? " cell; High 3 narration wraps at 20 cells; High 4 Talk replies 21 cells/row (talk.py); High 6 item card
  digits on Greek glyphs (`item_digits`); High 7 status header name VRAM (0x280,128) -> (0x290,128), clear of the
  Equip details item art (x 0x280-0x28F) - SEEN in a VRAM dump (`work/qa/eq7`, sched21 + RAM poke, --debugger);
  High 8 shop "N owned." (EXE-80018324): the panel blits cell 0 after the count and cells 1-7 on row 2, so the
  string is padded to 8 cells ("  owned.        ") - SEEN in VRAM (`work/qa/vshop.png`), not on the Sell panel
  (no sellable item in the test card). 130 wording lines (kps1-a/b/c batches, verdicts in work/tl/*.verdicts.md);
  Juroujin item names, "[Study]", "Weapon can't be removed.", Marie Claire / Alan Kuroudo order in status and
  caption tables (build.GIVEN_FIRST); skill range "%1d_ﾏｽ" -> "%1d_" (EXE_PATCH; the 0x80026BF0 font has no
  lowercase: "sq" drew kana, SEEN `work/qa/sk`; the suffix-less build not re-checked in game).
  Then (same day): 8-px labels (0x80022344 packs 12 px to 8: M/N read H, m reads w; W and lowercase else fine):
  Money/None/Sum/KOs -> Cash/----/Total/KO, "Limited stock." -> "Few in stock.", "Can hold more." -> "Fits [N]
  extra." (count after cell 2), terrain Mat/Marble -> Padded/Stone ("-3AP Hat"); shop footer Buy square label 47 ->
  23 px (EXE_PATCH 0x800994B4, "SellBuy" - SEEN); battle unit list UL_FIELD 24 + info panel name; Song of Victory
  verse boxes x 192 (clear of the thumbnail); detour plaques in English (bgtext "brush" inpaint) and the title strip
  split at the panel seam ("Tokyo Majin Gakuen" | "Kenpuuchou", the seam has a 2 px frame: "Gak uen"); "Continue";
  "Retry" padded to 4 cells (stale cell = the red "icon"); blood types in English pairs (" A   B   O   AB ", out of
  KEEP_JP: ＯＡＢ read "OAB"); digit runs of 5+ (birthday grid) kerned in pairs from the run's end
  (namepairs.asm long_run); Misa Urami cast-reel erase box widened (fmv_kou.json, 裏 was left); long speaker tags
  (>= 7 cells, scenario.LONG_TAG): rows 2+ start at the box's left.
  Not bugs: formation "?" (D42), map banner text "into flames" = the burn-out animation, Ch3 synopsis dot row = the
  line reveal, school gate dark plate (picture untouched), item card description indent (as the Japanese).
  Open from kps1: High 5 (timed lines wiped, likely skip-press artifact, unconfirmed); shop "250x o" price field;
  item names drawn 8-px in the shop party panel keep M/N -> H (12-px pairs, no room for condensed strips: 7 pair
  codes left); wording items the translators kept (work/qa/kept.txt reasons).
  Note: memory-card saves keep typed names and some records as pair codes, which move between builds: an old card
  shows garbled names ("Hi'ou", shop party panel) - test with fresh saves.

- **Done (2026-12-11, playtest Ch1-2 fixes, `work/play/run1/report.md` ticked with notes):** AP warning
  "Not enough AP! / Skill requires 10 AP." (EXE-80011878); full-width digit kerning in the 12-px drawer
  (namepairs.asm `digit_glyph`, run 3302-3318: "10" not "1 0"); "Learned <skill>" (EXE_PATCH 0x8004F5B0);
  PADDED: status names (8 B, no NUL in the ？？？？ copy), command menu 待機..移動, level-up labels (3 cells as JP:
  4 cut the units digit, "Life 3"), status tab 装備変更; banners "Magami Academy"; hero caption given CR surname
  (D13, `hero_caption`); chapter card 20 px side margin, victory / game-over `text_box` 14 px margin; S01_2-0031
  rewrite, `_fit` keeps words across hard breaks; item box "Effect" in JP order (icon in the 2 blank cells).
  SEEN on cold-boot states (`work/play/fix1`, `fix2`, `fix6`; scratch lvl.lua = EXP 99 + enemy HP 1 per step):
  command menus, banner, Config digits, AP warning, skill-learned, level-up panel, item box, Equip tab (`fix3`).
  EXE string space is FULL (0-8 B spare): 4 technique descriptions trimmed back into their slots
  (EXE-80011B40/BB8/E7C/F7C); " Frames" did not fit. Any longer EXE string needs a trim elsewhere first
  (find candidates: relocated strings whose length is 1-2 pairs over their slot). exe_refresh.lua pokes only
  below 0x80100000: labels at 0x8010xxxx stay stale on an old state (level-up showed item names).

- **Done (2026-12-09, D45 one-column unit list):** schedule + formation unit list show only the cursor's column
  (13 cards, x 8), Left / Right flip pages, "1/2" / "2/2" marker; Plan/Stat/Back menu, activity panel + stat strip,
  portrait and caption moved to the free right half (namepairs.asm, docs/re/text.md). SEEN: cold boot of the build
  with `work/cards/maxstats.mcd` -> Schedule, both pages, panel, portraits (`work/qa/mcdval3`); formation from
  01_formation-fresh (`work/qa/form1`). Chat text was hidden under the portrait since D23 (portrait OT entry 1):
  portrait back to entry 51, SEEN full text (`work/qa/t21_fix`). User's "Talk freezes": test-card artifact (the
  ch 1 interval has Kyouichi's chat only, docs/re/text.md); new card `work/cards/maxstats21.mcd` (disc 2, ch 21
  interval, all 25 chats) SEEN: cold boot, Talk on page 2 (`work/qa/ms21val`). New `tools/debug/exe_refresh.py`: pokes the current build's EXE into an old
  savestate (run with emu.py --debugger: the JIT keeps old code blocks otherwise). Remake the cards? Not needed (no
  name change). Not checked: real formation before a battle with a full roster (only RAM-poked party), small
  party where page 2 is empty (shows empty plates, as the original's right column did).

- **Done (2026-12-09, playtest cards):** `tools/debug/cards.py` -> `work/cards/schedule.mcd` (ch 1->2 interval,
  party of 5) and `work/cards/maxstats.mcd` (same + all 26 in party, Lv 99, HP 999, stats 255/255/99/99 via
  `maxstats.lua`), written by the game's own Save on build of 2026-12-09. SEEN: cold boot auto-loads, Start skips
  OP + narration -> interval menu -> Schedule (`work/cards` run dirs). Remake after builds (names in pair codes).
  Not checked: 3-digit stats on the unit plates look tight (999/999, 255) on maxstats.

- **Done (2026-12-06, bug):** status screen Select (map record, 0x80034F00): its scratch text (VRAM x 0x280,
  y 48-107) overwrote the D27 header name at y 64 -> name moved to y 128 (build.py EXE_PATCH, VRAM dumps
  `work/qa/vd0000`/`vd0001`). "Retry" -> "Retries" (blit is 4 cells; 3 left a stale cell "Sa"). 第N話 -> "Ch 1"
  (第 = "Ch" pair, build.py "chapter label"; 話 ""; lint allows "" on EXE ids). Map menu (Unit List..Retry): all
  rows share the widest label's width -> left-aligned, centred block. SEEN: `work/play/sel2` 0007 (cold-boot
  fresh_formation), menu via RAM poke on 01_battle-fresh (`work/play/bm60`). "?" over "1" left of names: original
  UI (D42, kept).

- **Done (2026-12-06, guide archive):** `docs/extras.zip` (83.1 MB decimal) contains only
  `perfect-guide.pdf` (88.9 MB). ZIP integrity and SHA-256 equality with the validated smaller PDF checked.
  Both standalone guide PDFs removed at the user's request (D40). Searchable text and all 99 pages
  are preserved unchanged inside the archive. Archive committed at the user's request; not published.

- **Done (2026-12-06, smaller guide PDF):** the compressed guide is 88.9 MB (decimal),
  below the user's 100 MB limit (D39). All 99 pages use JPEG quality 84, 4:4:4 color and a 3000-pixel
  long edge. Text content/positions, 99 bookmarks and page labels match the lossless master exactly;
  searches pass on every page. Dense-table, character and walkthrough previews checked for readability.
  Rebuild the master first with `python -X utf8 tools/guide_pdf.py`, then run
  `python -X utf8 tools/guide_pdf_small.py`; report/previews: `work/qa/guide-pdf-small`.
  Public distribution has not been cleared with the book/art rights holders.

- **Done (2026-12-06, searchable guide PDF):** generated lossless master (99 pages, 514.6 MiB),
  with lossless original-resolution English images, aligned invisible text, 99 bookmarks and printed-page labels.
  Rebuild: `python -X utf8 tools/guide_pdf.py`; validate: append `--validate-only`. Uses PyMuPDF (local install
  in `work/guide-pdf-deps`). All 9,433 text lines extract correctly; searches tested on all 99 pages, including
  hyphens and retained gameplay kanji. Embedded PNG image payloads verified byte-identical to all 99 inputs.
  QA report/previews: `work/qa/guide-pdf`. Explicit ToUnicode maps prevent font aliases turning ordinary
  hyphens into soft hyphens and breaking searches. Standalone master later removed per D40; rebuildable
  from the retained original-resolution English images and layouts.

- **Done (2026-12-06, Perfect Guide images):** all 99 `work/ref/perfect-guide-hires` scans typeset from
  `work/ref/perfect-guide-en.md`; 99 original-resolution PNGs (~514 MiB) and audits in
  `work/ref/perfect-guide-hires-en`. D38 permits fit rephrasing and Python typesetting. Rebuild:
  `python -X utf8 tools/guide_typeset.py` (73 JSON layouts) and `python -X utf8 tools/guide_characters.py`
  (26 profiles). Layouts in `work/ref/guide-layout/pages`; reviewed previews/verdicts in `work/ref/guide-layout`.
  All 99 source/translation/renderer hashes and dimensions checked; zero text overflow or changed pixels
  outside declared rectangles. All pages visually reviewed. Equipment/item table coverage: 3,414 cells;
  character numeric/area cells: 1,872. Original character diagrams independently verified pixel-identical.
  Gameplay kanji on p6–7 retained with English keys; unprovided decorative/illegible scenery text remains.
  AI cover trial retained separately under `guide-layout`, not among final PNGs. `tools/check.py` passes;
  ROM check skips the already-stale game build (this work changes no game data).

- **Done (2026-12-06, Codex review):** "babes"/"older girls" -> nee-chan(s) everywhere (D35, 41 lines). Codex
  reviewed S01-S03, S13, S18, S24-S26 (logs `work/qa/codex_review*.tsv`): 20 edits, 10 kept (S13_2-0110,
  S18_1-0481/1613, El = him S18_3-0110 + TALK-17-06-37, Alan "prison" malapropism TALK-17-10-37, S25_1-0668/0670,
  S26_1-0069/0070), 10 reverted. S26 quiz + S18_2 method names settled (D37); tm_ps1.json re-exported (was stale
  since 11-15). Open: S18_1-0240 (Codex unsure, unreviewed). check.py ok; not built since.

- **Done (2026-12-06, review notes, pictures):** SYSTEM.ARC@0x4c800 logo kept Japanese (D36); SYSTEM.ARC@0x991000
  help page letters set by a real VWF (`vwf` key: ink width + 1 px; opt-in, the font's own hinted advances glued
  "T h"/"AT K"); tilted print (`angle` boxes) now drawn 4x, turned, shrunk and blended over the card: business card
  (A1/S04_2@0x13000) laid along the card edge at -36.2, TEL "03-3235-XXXX" (fonts lack △); challenge letter
  (OL/S18_A@0x25000) PatrickHand 11 re-broken into 8 lines below the photo (same words); noren (A1/S02_2@0x7f000)
  one "CHINESE FOOD" line, bigger, less blur; Ikebukuro "STN" (D36). Not done: the photo's shadow on the letter
  still speckles where the wipe meets it (was so before). VWF also on help pages 0x9ad000 (3 lines reworded to fit)
  and 0x9bb000 (whole screen), 0x99f000 (descriptions + headers only: the icon-grid words overflow by 1-4 px, keep
  the old spacing); newspapers (N_SYS) keep it too (463 lines would overflow).

- **Done (2026-11-29, perfect guide):** official strategy guide (99 scans, `work/ref/perfect-guide/`) translated:
  per page `work/ref/perfect-guide-en/*.md`, combined `work/ref/perfect-guide-en.md` (gitignored). Names from
  glossary/game script; guide misprints marked [sic], unsure readings [?]. Guide 第N話 = Chapter N, 第N章 = Section N.
  ~23 system/enemy/place rows added to glossary.md Terms (and NDS glossary). Item tables p.86-95 use EXE English.

- **Done (2026-11-29, remaining Japanese, part 2):** 種類習得未習得 is not the technique list: 0x80029A1C is the
  save-slot info panel (load/save screen, shown while square is held). SEEN (`work/qa/ldpanel`: `emu.py --sav
  work/qa/mc_saved.mcd --route-str "5600 -;6 down;20 -;6 down;20 -;6 circle;150 -;900 -;120 square"`; cold boot
  with that card lands on the Team/Save/Load menu). Its rows are strcat'd into 8-px cells and blitted at fixed cell
  offsets: "Load"/"Save" (2 cells vs ロード 3) shifted every row ("0 Com|bos"). Now " Load "/" Save " (header
  checked, same box) and the other strings keep their Japanese cells as `exe.PACKED` + new `exe.SMALL`: condensed
  strips laid out at 8 px a cell (`glyphs.strip(cell=8)`; pairs turned "m" into "H": "Honey"). Reads From / Money /
  Load 0x / Combo None / Save 1x / Retries 0x. Not seen: "n learned" (save with a Combo). Save card header name
  "AexyX omu>t." on that card = card saved on an older build (pair codes moved), not checked on a fresh save.

- **Done (2026-11-29, remaining Japanese, part 1):** status screen (SEEN from a cold boot, `work/play/st4`; route
  from `01_formation-fresh`: cross*10, cross*10, right circle, down*10, circle, circle). Header birthday/blood: the
  6-px ASCII font (0x80026B7C) has 月 日 型 on `{ | }`; now "1/24" and " Type B" (build.py EXE_PATCH + `blood`,
  strings in spare glyph slots; "Type AB" starts 6 px left, may touch a 9-cell name's tail: not seen). D33 panel
  labels (`tools/statlabels.py`): RANGE / RESIST sideways, WEAK, S / W. Pitch window 決定取り消し = PACKED (2, 4)
  "OK|Cancel" (blits traced, screen not seen). 8-px labels: 0x80022344 packs each 12-px row to 8 px (px 2k = col
  3k|3k+1, px 2k+1 = col 3k+2), `statlabels.small` designs glyphs through it: reuse for the 8-px sets below.
  Left Japanese (all `exe.PACKED` None or not extracted), with what was traced:
  - 部活勉強休息遊び話 (EXE-80010F0C): 8-px into VRAM (0x280, 12) by 0x8002B7B4 (formation club/stat panel, state 3);
    blits not traced (use `exe.SMALL` once traced). History header 回数 開始→終了 .. (EXE-80016FF0, KEEP_JP): 8-px at 0x80060D6C (0x80060C68).
  - 自動遅速ログ (EXE-8001758C): 12-px into VRAM (0x250, 0x100) by 0x80072DDC (dialogue init); its blits are not
    0x80026AEC (none in 0x80068000-0x80076000; a draw log on `01_chat` saw none either).
  - Emotion rows EXE-80017178/80017578: D28 icons replace the glyphs, nothing left. 如月骨董品店 (EXE-80018300):
    pointer at 0x800FB6EC, screen unknown. "3マス" not found.

- **Done (2026-11-29, full visual QA):** warp tour of all 72 scenes on the build + JP reference tour
  (`work/qa/tour_jp`), 4 reviewer rounds; `qa_gate.py check` passes (144 sheets ok, build abfa754+). Fixed: dialogue
  rows wrap to 20 cells (engine drops cells 21-22), balanced rows + one-word last rows pulled up (`scenario._fit`),
  D32 box spills accepted with sentence-end box breaks, schedule help (EXE-80010D60) in the JP 3/2/2/2/3 row layout,
  no kana reading on item cards (0x8005CD78/0x8005CE3C nop), hero name strip clear of the dialogue's dropped 12th
  pixel column (`glyphs.strip(dialogue=True)`), a few long lines shortened. Re-run the tour + gate after text or
  layout changes (`warp.py all --cue "build/tmgk-en-disc{disc}.cue" -j 4`, then qa_gate init/todo/check).
  Open: "3マス" range label still not found; odd-length strings sit a half cell left of centre (known non-bug).

- **Done (2026-11-15, user reports):** opening narration (fengshui) clipped at top in DuckStation: block moved to
  ink y 16..~212 like the Japanese (top 14, lh 12); no poem screen has ink within 12 px of an edge. Birthday/hometown
  tab labels centred (`exe.TABS`: the tab box is the string's cells + ~half a cell right; the Hometown tab box
  starts 9 px left of its string and clips at 4 cells, so "Hometown" is a 3 px condensed strip, `strip(max_px=36)`). Save-screen portrait
  chapter titles (`bgtext.portrait`): Regular, 1-bit, ink-spaced letters, 1 px embolden (even 2 px stems, 1 px
  gaps), card `save` line breaks. SEEN cold boot: narration `work/qa/intro-top` f8700, tabs `work/qa/bday-cold`
  (route `tools/debug/entry_route.py`, state `work/states/01_1-bday-tabs.sstate`). Portraits: sheets only (save
  screen needs a memory-card save).

- **Done (2026-11-30, textcover + ending FMV):** `textcover.py work/qa/cover build/strings.tsv` = 47,108/47,108, exit
  0 (no waivers): the 70 pass-3 labels that ran out of frames re-run at 30k frames (old dirs kept in
  `work/qa/cover_p3`), and S01_1 0051-0077 (behind name entry) by a cold-boot entry route + `textcover_poll.lua`
  (`work/qa/entry_cover.txt` = `entry_route.py` + 3 more entries + r1 mash; out `work/qa/cover/01_1_entry`).
  MAJINEND.STR (disc 2 ending staff roll) DONE: `fmv.py roll` (scroll mode, docstring) measured 274 lines ->
  `script/fmv_roll/MAJINEND.json`, English in `script/fmv_roll/MAJINEND.tsv` (cast from glossary/NDS staff roll,
  unsure given names as initials; Latin lines like "(ASMIK)" and art kept); logo card (move -5 px/frame) + final
  Director card. `fmv.py check MAJINEND.STR` checked (decoded patched STR). OP: "S. Tetsu" -> "Tetsu Suzuki", "A. Kono" ->
  "A. Kouno" (the roll's own "TETSU SUZUKI DESIGNROOM"). Left: logo flash frames 835-840 (dark logo on white, 6
  frames) still Japanese; ending not seen in game (needs the last scene's warp to play through). Build d9c94ad3,
  romcheck ok, smoke ok.

- **Done (2026-11-30, gate + MAJINPRM):** tour re-run on d9c94ad3; 01_2/sheet_3-4 were leftovers of an old run
  (the tour no longer reaches the OP; moved to work/qa/stale, dropped from the manifest): `qa_gate.py check` exit 0
  (144 sheets). Movie triggers traced (docs/re/disc.md): MAJINPRM = the disc-2 "opening" after loading a save;
  MAJINKOU = chapter 25 (side story) node G. MAJINPRM DONE (`script/fmv.json`, 15 cards): fengshui poem (bgtext
  English, `reveal`: lines appear as the JP columns do), 3 white taglines scrolling right-to-left at ~8.9 px/frame
  (new `scroll` card mode in fmv.py: rigid-line stack vote, fill from nearby frames of the same shot), staff cards
  as the OP, "A Juvenile of / Light and Shadow", "Enfolding Tokyo, / a grand scroll of / dark legend", title logo,
  Produced by / Published by ASMIK Co., Ltd. Checked by decoding (`work/fmv/disc2/MAJINPRM_STR/check.png`), NOT
  seen in game (needs a disc-2 save to load). Left as art: emblem/kanji cards (気, fire, bird), in-game footage
  with Japanese dialogue boxes (1800-1920), the 東京を包む card's rotate-in frames 2520-2539 (Japanese, ~0.7 s).
  Build: disc1 d9c94ad3 (same), disc2 1c9b8fc3; romcheck, check.py, smoke both discs ok.

- **Done (2026-11-30, MAJINKOU):** character promo (disc 1, plays at chapter 25 'G') in English: `script/fmv_kou.json`
  (55 cards, referenced from fmv.json by `cards_file`; hand-edit it from now on, it was generated once by
  `work/fmv/scan/kou/gen.py` from per-character frame/bbox measures in `work/fmv/scan/kou/cards.tsv`). "Cast" card,
  26 white name cards (glossary names, Cosmo sub-lines), 26 `quotes` cards (new fmv.py mode `quote_frames`: the
  dim yellow in-picture dialogue box can't be colour-masked over the art, so both text rows are wiped whole per
  frame, darkened like a box, and the English types in after "[Speaker]"; quote frame ranges from tag on/off
  detection + 10-frame sheets), Produced/Published cards as PRM. Cards may now share frames (make composes them).
  Quotes are paraphrases of game lines, read off blurry video: S01_1/S03_1/S04_2.. lines reused where matched,
  the rest translated from the reading (Komaki q3, Yukino, Murasame q2, Hinano q2 least sure). Plaque = art (D20).
  NOT seen in game (chapter 25 node G). Check: `fmv.py check MAJINKOU.STR` -> work/fmv/disc1/MAJINKOU_STR/check.png
  (looked at: names, quotes, end cards ok). Open: check frame ~3543 (Fuyou, 0.9) decodes blocky (name box grey,
  quote smeared): likely jPSXdec bit budget on that frame; inspect frames 3530-3566. Any fmv.py edit stales all
  STRs (stamp hashes the script): `fmv.py make` all four (~40 min) before build. Build ok, romcheck, check.py, smoke ok.
- **Done (2026-11-30, graphics gate start):** `tools/debug/gfxseen.py` finds which redrawn pictures a warp run showed
  (frame vs English/original on text pixels) -> work/qa/gfx/seen.tsv; scenario run results, unseen list and next
  steps in docs/re/graphics.md "Seen in game". Game over (defeat verse 1438) SEEN via `tools/debug/hp.lua` (battle HP
  poke, HP at unit data +0x18E, max +0x36) on `01_battle-fresh.sstate` (remade from a cold-boot fresh_formation this
  day): emu.py --var HERO=1, route "60 -;6 triangle;40 -;6 down;40 -;6 circle;40 -;6 circle;2500 -" then x4 "6 up;30
  -" x4 + "6 triangle;40 -;6 circle;40 -;6 circle;2500 -" (map menu remembers End Turn) -> verse ~f6000. Victory 1437
  NOT reached. Remaining Japanese: dialogue log plate ログ (select in dialogue) was Japanese: 自動遅速ログ now PACKED
  "Auto|Lo|Hi|Log", Log SEEN (`work/qa/dlglog`, cold-boot warp state); 如月骨董品店 -> "Antique Shop" (unseen).
  Build 18a15b2f (romcheck, smoke, check.py ok); qa_gate waived for this EXE-only change (08_1 re-run identical).
- **Done (2026-11-30, graphics gate 2):** all 26 chapter cards seen en (gfx2 run), all 26 load-screen portraits SEEN
  (`tools/debug/portraits.py` + `chap.lua`: poke chapter byte [0x801053B4]+0x34 on the chapter menu, the game's own
  Save writes the save (card edits fail its checksum), then Load), Hall of Battle 1430 SEEN, MAJINOP OP SEEN in game
  in English (boot a card saved at chapter != 1). Chapter menu (from mc_saved: route MENU in portraits.py): Team,
  Synopsis, Save, Load, Config, Battle; side stories: Save, Load, Config, Battle, Team. Details: docs/re/graphics.md.
- **Done (2026-11-30, graphics gate 3):** all 40 battle banners SEEN (`tools/debug/banners.py`), victory verse SEEN
  (`tools/debug/victory.lua`), all 6 disc prompts SEEN (`tools/debug/discprompt.lua`). FIXED: victory/defeat verse
  English ran under the battle snapshot (lost first letters); boxes moved to x 192. Build f456b670 / 8a09f550,
  check/romcheck/smoke both discs ok, qa_gate waived (verse-only change). Details docs/re/graphics.md.
- **Done (2026-11-30, newspaper + schedule warnings):** newspaper viewer reached (`tools/debug/mode.lua` MODE=8 from
  the formation state, `news.lua` + `newsview.py`): all 15 issues SEEN in English. FIXED: issue picker stray glyphs
  after 12/14 (PADDED), club plaque "News Clut" -> "Press". Schedule warning window (EXE-80010F20..F90) is sized from
  the string but the text starts after a warning icon, so the last ~1.5 cells clip (JP too: "できませ|"): the
  one-row warnings now end in 2 blank cells and fit (SEEN "Hero can't make plans!" `work/qa/warnen`, "Unit is
  required!" `work/qa/news4`). Route to that warning: `warp.py 05_2 --cover --start 28`, ~f12000. Build 9c20bbce /
  fbd43ea1: smoke both discs, check, romcheck ok; qa_gate waived (EXE strings only). Formation state remade on it.
- **Done (2026-11-30, graphics gate end + stress):** S05_2 whispers x4 SEEN (flow label 9; how to find a picture's
  label: docs/re/graphics.md), S05_1 map + S10_1 compass SEEN by eye (sepia-drawn). Max-length name
  (`tools/debug/maxname.lua`, docs/stress.md) shot on status + recap. Full tour re-run on 9c20bbce/fbd43ea1
  (`work/qa/tour_final.log`, 72/72 ok), qa_gate init --build (2 changed 13_2 sheets reviewed ok by the claude
  review agent): `qa_gate.py check` exit 0 with no waiver; textcover 47,108/47,108 exit 0; check.py ok. PHASE 8 DONE.
- **Done (2026-12-01, phase 9 release gates):** polish pass done (docs/polish.md 0 unticked; tools/polish.py
  split/tick). Story re-review rounds r13-r18 (`work/qa/story/chapters.rNN` = text each round reviewed, diffs in
  `diffs.rNN`): 49/49 current ok. Fixes forced by gates: TALK-02-03-05 "Just us two!" (choice 7 cells),
  TALK-19-05-23 trimmed (chat 3 rows), S22_1-0017/1413 "I... you......" (echo of the closing confession),
  S23_2-0014 "<Bodhisattva Eye Girl>" (longer form split across boxes), S23_2-0015 singular <Chosen One> (lint),
  S04_2-0246/0663 "Amano... Eri-chan... huh." (lint needs Amano), S01_1-0644/0693 no {pm} (romcheck: no name
  variable the JP lacks). Tour re-run on adc27e62 (18 changed sheets reviewed); later fixes re-shot 01_1/04_2/23_2,
  gate waived for build 867dbafd with that reason. textcover: logs hold addresses of their build, so release.py
  checks them against `work/qa/strings_cover.tsv` (HEAD a18c4ac build's table, 47,108/47,108) and stops if message
  ids differ. check.py prints lint ERROR lines (notes buried them). Reviews: `review_agent.py claude` sign-in
  expires 2026-12-02..05 (`claude auth login`).
- **Phase:** 9. Release. DONE 2026-12-01: `release.py --version 1.0 --force` exit 0, every gate passed ->
  `release/1.0/TMGK_EN_v1.0.zip` (146.6 MB: Disc1 52 MB + Disc2 95 MB xdelta (re-encoded FMVs) + README.txt).
  Patched SHA-1 disc1 867dbafd.., disc2 2cfbc4c2.. (in README). NOT published: user decides. Background jobs get
  killed on low memory: start Claude Code with CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1.
  Phase 8 history (older list):
  (c) remaining Japanese list below; then the done-when items not yet met: graphics rows (chapter cards, game
  over, credits/ending) seen in a zoomed cold-boot shot reached by warping; stress saves' menu sheets. Done this phase so far:
  smoke ok (English opening, build 4b04f57+); warp tour of all 72 scenes re-run on the current build, `qa_gate.py
  check work/qa/manifest.tsv work/qa/verdicts` passes (144 sheets; 6 changed sheets re-reviewed by the claude review
  agent via `tools/debug/visual_review.py <chunk files>`, 03_1 "missing lines" = tour timing, re-checked at 120-frame
  steps in `work/qa/w031`). Box gate: `tools/boxes_export.py` + `docs/boxes.tsv` + shots in `docs/boxes/`: every
  English line fits; fails only on the combo cut-in shot (item, place, goal, recap shots taken 2026-11-29).
  Battle 1 from `01_formation-fresh`: play.py presses cross*20 cross*20 right*10 right*10 cross*20 up*10 circle*20
  circle*20 (gap 60, wait 2400) -> place/goal panels at ~f2500, player turn after +300 (state
  `work/states/01_battle-fresh.sstate`, this build). Item window: circle > Status > down to Wristband > square.
  Recap: `warp.py 02_1 --recap` (S01_A; chapter byte = scene chapter - 1). Next, in order:
  1. DONE 2026-11-29 (session 2): combo cut-in shot `docs/boxes/combo.png`; box gate passes and runs in check.py.
     Member table found (0x800F6808, docs/re/battle.md). `tools/debug/combo_stage.lua` (play.py --script, state
     01_battle-fresh, `--var ACTOR=id --var PARTNER=id`) stands hero + Kyouichi next to an enemy with poked char ids
     -> Combo in the command menu (down down circle, circle, circle, circle). Combo 23 + 27 performed; 3 rows of 42
     units fit; rows draw over portraits as in JP (`work/qa/combo/jp_107.png`, JP state
     `work/states/01_formation-jp.sstate` from `fresh_formation.py --save`). "LeH" counter there = stale state.
  2. DONE 2026-11-29: schedule icons + stat-change row label (EXE-80010F0C, `exe.PACKED` (1,)*9 + SMALL: icon k
     blits 8-px cell 2k, the row cells 2k..2k+1; "Cl St Re Pl Ta" / "Play", SEEN cold-boot warp `work/qa/sched2`);
     battle "Left" counter (SYSTEM.ARC@0x10a800, Anton read "Lefl") now LiberationSansNarrow-Bold, SEEN
     `work/qa/battle2`. Left: "3マス" (never seen on any screen).
     Choice centring DONE 2026-11-29: menus and chat choices are centred by whole cells, so odd-length English sat
     3 px off centre. Batch `work/tl/c01` (858 lines: 328 scenario choices + 530 TALK choices, 204 + 210 distinct)
     reworded every odd choice to an even letter count (no new trailing periods: they mixed punctuation inside a
     menu); now 0 odd choices in CHOICE.json / TALK.json -03..-05. Chat sample SEEN + inkbox ok (`work/qa/talke`:
     margins 15/15 and 3/3, were 20/1 and 9/4 in `work/qa/talkc`). Scenario choice menus not shot (same cell
     centring). The engine path that draws chat text is not 0x8002281C / the EXE font (a font-read watch during the
     chat saw no reads): unknown. 28 story chapters lost their verdict by this; re-reviewed (see story gate).
  0. FMV text. MAJINOP.STR (opening) DONE 2026-11-29: `tools/fmv.py` + `script/fmv.json` (cards: frame range, JP
     box wiped by colour mask + `erase` rects + onion-peel inpaint, English in Pagella/Anton fading with the JP
     letter energy, jPSXdec `-replaceframes` partial-replace; `fmv.py frames|make|check`, ~3 min per make).
     build.py copies the patched STR (`fmv.patched(n)`, refuses a stale one); romcheck compares STRs without
     form-1 EDC/ECC (jPSXdec leaves them stale, mkpsxiso rewrites them). 10 cards: Director .. Music, title logo
     "TOKYO / MAJIN GAKUEN / KENPUUCHOU" (D19), "Produced by SHOUT! DESIGNWORKS Co., Ltd. / Majin Project".
     Checked by decoding the patched STR (`work/fmv/disc1/MAJINOP_STR/check.png`), NOT seen in game: warp 01_2
     without a memcard save goes straight to dialogue; with the save (tools/pcsx/memcard1.mcd) the OP starts after
     "Loading the last saved data" but stops at video frame ~300 (original disc too) before the credits. The old
     tour (sheet_3) did show the credits: find that path (load a save made at a chapter end?). Faint residue of the
     logo's red glow (partial-replace tolerance 6: try 2). 気 殺 闘 single kanji (video 1940-1980) left as art.
     LEFT: MAJINKOU.STR (disc 1, 3935 frames) = character promo: school plaque 真神学園高等学校, per character a
     name (美里 葵, 桜井 小蒔, 蓬莱寺 京一 ..) + a quote in a box inside the picture, ends 発売 株式会社アスミック;
     where it plays is unknown (title idle 16k frames shows nothing). Disc 2: MAJINEND.STR (ending), MAJINPRM.STR
     not indexed yet (`fmv.py frames NAME --disc 2` after adding the spec entry). ASMIK15.STR = ASMIK logo only.
     SCANNED 2026-11-29 (frames extracted to work/fmv/disc*/NAME_STR/orig, sheets every 60th frame
     `work/fmv/scan/{end,prm}/sheet.png`): MAJINEND.STR (6,860 frames) = scrolling staff roll over a rotating red
     dragon mandala from ~frame 600 to the end: ~100 screens (cast + CV, staff roles, songs 「風読みて水流れし都」,
     companies, 監督 今井秋芳 last). D16 = translate: needs a scrolling mode in fmv.py (per-line y(t) tracking;
     onion-peel works since text moves) and the full credit list transcribed + romanized. MAJINPRM.STR (2,990)
     = promo trailer: vertical poem, taglines (呪法の御龍脈の力, 陽と陰のジュヴナイル, 東京を包む壮大なる傳奇繪巻),
     staff/cast cards, title logo; where it plays unknown (title attract?). MAJINKOU frames extracting/extracted.
  3. DONE 2026-11-30 (see top: 47,108/47,108). `textcover.py`: PASS 2 (2026-11-29 night): warp runs now boot with a blank formatted card
     (`warp.blank_card()` -> work/qa/blank.mcd): tools/pcsx/memcard1.mcd holds a save now, and with it New Game took
     another path (team screen, no scenario text). textcover_poll.lua: `CHOICE=k` / `-s` forces scenario choice
     menus (cursor [b+0x25655], slots [b+0x2556E+0x26i], open [b+0x256C8], step [b+0x256C4]=1; flow interpreter
     FUN_80077724, op 2 = menu slot, op 5 = next-label slots [b+0x25548]); `START=i` jumps to text label i at scene
     start ([b+0x156DE]=i, [b+0x156C0]=0) and every script logs `TAB <script> i offset`. Battles sit between label
     segments (formation screen loops under the mash), so `tools/debug/cover_runs.py` maps each unshown line to its
     label and runs `warp.py SCENE --cover --start L` rounds (-> work/qa/cover/<scene>_L<L>; `--plan` lists the next
     round). Side stories 25/26: their chapter opens on a pre-battle menu (circle mash loops Save/overwrite?/No);
     cover runs warp them as chapter 23 (same EX folder) and the text plays. Recaps: `warp.py 02_1,.. --recap
     --cover` (dirs <scene>_A). Report: `textcover.py work/qa/cover build/strings.tsv`.
     PASS 2 RESULT (build 9d1dde9 keys = pass-1 keys; 6 rounds `--per 4 --frames 20000 -j 8`, ~714 runs, plus all 24
     recaps): 4,088 / 47,108 unshown (was 17,453), report `work/qa/cover_report.txt`. All recaps shown. Left by
     part: S21_2 930, S01_1 846, S21_1 659, S04_1 233, S03_1 212, S15_1 209, S20_1 175, S14_1 165, S08_1 157,
     S17_1 144, S11_1 122, S17_2 64, S22_1 46, S06_1 44, S14_2 44, S10_1 26, S19_1 8, S09_2 4. `--plan --per 99`
     = 609 untried labels (S01_1 133-167 ..: short segments), so NEXT: `cover_runs.py --rounds 10 --per 12
     --frames 8000 -j 10`, then look at what still won't show (a START run whose label logs no TEXT: check its
     sheet; segments may need the scene state or end in a battle at once) and waive only real dead text in
     docs/text_unshown.tsv with a reason. 26_1_L12-14 runs "FAIL" (no warp line? check log). Old pass-1 dirs
     (work/qa/cover/<scene>) still count. Hook history: 2026-11-29 later: `tools/debug/textcover_poll.lua` replaces the exec
     hook (warp.py --cover): reads the parser state once a frame, no --debugger (dynarec), logs every line start
     passed since the last frame, and skips `wNN` script waits ([b+0x156CE] = tick counter, set to NN-1). 08_1
     20k frames: 102 messages (exec hook: 55). What's left per message (~140 frames): XA voice + CD loads (`mi`/`si`
     lines). Cover mash = r1+circle every 16.
     COVERAGE PASS 1 (2026-11-29, build 25dd4aa, `warp.py all --cover --out work/qa/cover --frames 150000 -j 4`,
     ~1.5 h; keys `work/qa/strings_cover1.tsv`, report `work/qa/cover_report.txt`): 29,655 / 47,108 shown. Full:
     most _2/_3/_4 parts, S23, S24. Gaps: S01_1 50/1466 (stops at name entry: start from an entry state), all
     `_A` recaps 0 (OL "story so far": `warp.py --recap` runs, not --cover yet), S25_1/S25_2/S26_1/S26_2 0 (check
     why: wrong disc, key mismatch or stuck), S21_1-3 / S19_3 / S20_3 low (battles or choices block: final.png per
     run dir). The rest = branches not taken: force each choice option per run (flow choice records) next. Then
     CHOICE / TALK / EXE keys in strings.tsv. build.py writes `build/strings.tsv` (47,108 scenario messages; key =
     `scenario.cover_key`: script length 5 hex + byte sum 4 hex + first-line offset 5 hex, from `rebuild(keys=)`);
     `tools/debug/textcover.lua` (exec hook 0x8006A0B0, script byte = [b+0x21790] + flow offset + [b+0x156C0])
     logs the same keys; `warp.py SCENE --cover --cue "build/tmgk-en-disc{disc}.cue" --out work/qa/cover` (adds
     --debugger, mash 16), then `textcover.py work/qa/cover build/strings.tsv`. Verified: 08_1 20,000 frames -> 55
     messages (~260 frames each whatever the mash rate; ~117 fps under the interpreter) = far too slow for 47k.
     01_1 stops at name entry after message 1. NEXT: make text instant (find the typewriter/wait counters, or the
     config text-speed byte 自動遅速, and poke them in textcover.lua), skip `wNN`/effect waits, then force each
     choice option (flow choice records) per run; battles/name entry block warps (use states). Not covered yet:
     CHOICE lines, TALK chats, EXE/table strings (need their own keys in strings.tsv).
     PASS 3 (2026-11-29 session 2, `cover_runs.py --rounds 10 --per 12 --frames 8000 -j 10`, then the last 50
     labels `--rounds 3 --per 25`): 46,417 / 47,108 (691 left: S01_1 164, S21_2 84, S21_1 77, S11_1 74, S08_1 68,
     S03_1 61, S14_1 32, S04_1 25, S17_1 24, S20_1 22, S22_1 19, ...; `--plan` has no untried labels). NEXT: per leftover label, check its run's final.png / log (TAB logged
     but no TEXT = segment needs scene state or opens a battle) and waive real dead text in docs/text_unshown.tsv.
  4. DONE 2026-11-29 (session 2): stress cases in `docs/stress.md` (no save editor: fixed pair cells make max
     names = JP max; encoders + box gate cover lengths). inkbox: scenario choice 07_2 centred (75/73, 53/53,
     `--ink 255,255,255`, `work/qa/choice72r`). Not shot: a max-length typed name on a fresh build.
  2,662 of 2,720 letter pairs (pool nearly full). States 01_formation-fresh, 01_battle-fresh, sched_party remade
  on the 2026-11-29 late build. Schedule state with party: `work/states/sched_party.sstate`
  (warp 01_2 --party 0,1,2,3,4 --frames 30000, this build). Chat route from it: circle (help), circle (Plan), down,
  L1/R1 to 話, circle; the chat opens ~300 frames later.
- **Done (2026-11-29, phase 7 review fixes):** EXE writes go through `font.put()` (offset, clean-original bytes, new
  bytes, writer; `expect=` asserts the replaced bytes against the original); only the string repacker and armips are
  logged as diff runs. romcheck: per-writer allowed regions (`writer_regions()`, namepairs.asm from armips' `-temp`
  listing build/namepairs.lst), branch-target check (`TARGET_OK` 0x8002B61C by hand), fails on a stale build/,
  dumpsxiso `-s` (no stray XMLs). check.py (pre-commit): tests + lint over batches of changed script/en files
  (`--full`: all, ~10 min) + romcheck when build/ is fresh. Build fails on armips warnings (load-delay nop added).
  Not done (review Minors): disc-leaf check still compares against build/files (intended-files list), per-table
  "all entries written" counts.
- **Done (2026-11-29, phase 7):** `tools/romcheck.py` (after build.py; exit 0): build/overflow.txt empty (encoders'
  width/row limits), dumped build discs = original except the files the build wrote, scenario ARCs change only
  text/flow/TIM entries, control codes matched per script (command lines, name vars, terminators; flows only in
  choice slots), EXE `romdiff.py --writes build/writes-exe.txt` (per-stage write log, no overlaps) + per-writer
  regions. Text lint on current script/en: `batches.py check <batches> --current` = 0 errors over b001-b397
  (false positives waived in `script/lint_ok.txt`; slow, ~10 min). Smoke ok (English opening narration).
- **Done (2026-11-29, phase 6 review fixes):** polish.md pre-story Minors ticked, praise bullets removed (collector
  skips id-less bullets); D34 "you lot"; S02_1-0231 SPEAKER_FIX 京一; S08_1-0856 Sword Palm: Whirl; story gate 49/49
  after re-review of S02, S03-1, S05-1, S08-1, S14-1 (old reports kept as `reports/<id>.r1.md`).
- **Done (2026-11-29, story pass = end of phase 6):** all 49 chapter files (`tools/story.py`, 26 chapters) reviewed
  by the claude review agent (`tools/debug/story_review.py` ids -> reports, `tools/debug/story_collect.py` ->
  verdicts + Minors under "## Story pass" in `docs/polish.md`); Importants fixed; `qa_gate.py check
  work/qa/story/manifest.tsv work/qa/story/verdicts` passes (49 ok). Any script edit: `tools/story.py`, `qa_gate.py
  init`, re-review the changed chapters (release gate checks it). Story-pass Minors in polish.md are unticked: phase 9
  needs them ticked.
- **Phase 6 notes:** ALL scenario (47,106/47,108; the 2 others are empty JP), choice menus, TALK
  chats, ITEM, COMBO, EVENT (battle goals/places/unit + technique names; 629 from NDS skills/units.json via
  `tm.py fill-event`, 59 in b380) English and merged. Left Japanese: EVENT kana readings, EXE strings, graphics,
  disc-swap prompt (陽之盤(DISC 1)を入れて下さい). Reviews: ALL batches b001-b379 reviewed (2026-10-26);
  Importants fixed, Minors in `docs/polish.md`. Polish pass DONE 2026-10-26: p01-p27 (scenario, TALK,
  ITEM/COMBO) + wave-1 re-review q01-q10 (b005-b044, whose Minors were never logged). `work/tl/`,
  `tools/batches.py split|check|merge|pairs|stats|unify`. After each merge run `unify`: branch repeats + TALK
  chapter repeats -> first English (lines under 12 chars skipped; chat choices unify only under the same question),
  plus house style (JP ！？ = "!?", captions "X -- Y" where they fit). `tm.py export` -> script/tm_ps1.json
  (36,619 PS1 lines for the NDS repo, D14). Build warnings ("needs 4 rows", "holds 7 cells") = overflow: fix them.
  Last build 2026-10-27: 2,608 of 2,826 letter pairs used (66 codes went to the name-pair code).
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
  - Phase 4/5 (tables, 2026-10-25): extract + roundtrip + marker build for chats (`tools/talk.py`, 2,646 msgs),
    EVENT.ARC strings (`tools/event.py`, 1,143 distinct: techniques, char/unit names, battle goals/places; MSCD
    bytecode, jumps relocated by `tools/mscd.py`), item descriptions (`tools/item.py`, 654), combo incantations
    (`tools/combo.py`, SYSTEM.ARC 80-116, 196 lines). Widths are the widest Japanese row, not yet measured in game.
- **Done (2026-11-15, D26):** status screen skill list: tech-kana readings blanked (build.py), 208 romanized
  technique names translated (b396, `script/en/EVENT.json`). SEEN cold boot (`work/play/d26`, kyou route replay ->
  Team/Stat): Palm Strike / Dragon Star Kick / Lotus Meditation, Two-Hand Overhead / Parry. b397: 25 lines that
  named a technique by its old romanization (combo cut-ins, EXE descriptions, S08_1-0853) use the D26 names; the
  ritual "tsuina" (mask, item text) kept. `tm.py export` now also writes technique names (`tech|<ja>` keys); the
  NDS repo has no reader for tm_ps1.json yet. Widest (22-char) names not seen on screen.
- **Done (2026-11-15, D27):** status screen header shows the full name on one row, given first, no kana
  (build.py EXE_PATCH 0x8002DBA0..0x8002DD40 + status_names, namepairs.asm stat_draw in a 5th reserved glyph run
  2618-2651, pair pool 2754 -> 2720; docs/re/text.md §Status header). SEEN cold boot (`work/play/d27d`): "Tatsuma
  Hiyuu", "Kyouichi Houraiji" (108 px, the widest; ends just before the date). Not checked: the third caption
  caller 0x8004DAD4 (RECT from a struct; stat_draw runs only when RECT y = 64). FIXED 2026-11-15 (user report): a
  longer name's tail ("iji") stayed after switching unit: ClearImage width came from an inherited a2 (84 px); now
  a2 = 16 (112 px), seen Hiyuu -> Kyouichi -> Hiyuu. User's "0xDhTal Hiyuu": their DuckStation state holds the
  default given name as pair codes of an older build (E2B6..; this build's Tatsuma is E2B8..): stale state, a fresh
  game shows "Tatsuma Hiyuu". Same risk for memory-card saves across builds (default names are pool pair codes).
- **Done (2026-11-15, D29, user report):** save slot name line read "Hawe Hiyuu Tatsuma": 0x80021D74 draws 8-px
  cells, squeezing letter pairs (N -> H, m -> w). Label "Name" blanked, line drawn with 0x80021E54 (12-px) at save
  (0x80027BE0) and in the load list (0x80027F8C), namepairs.asm. SEEN (fresh formation state, saved to slot 1, Load
  list `work/qa/slot2/final.png`): "Tatsuma  Hiyuu" clear, inside the plaque, given name first (D13: strcat order
  swapped at 0x80027BA0/0x80027BC4). Old saves keep their card line (label, surname first, may run past the plaque).
- **Done (2026-11-29, D31):** battle unit info panel (top right / left, Lv + HP) name was 8-px cells, surname first
  ("Hiyuu  Γatsuma"): now "given surname" in 12-px pairs (stat_draw, size arg 16), panel 88 -> 136 px; enemies
  reordered from their record ("Izou Sakuma", "Thug"). SEEN (cold-boot formation state -> battle,
  `work/states/01_battle-fresh.sstate`, session `work/play/panel2`/`panel3`): hero, Kyouichi Houraiji (108 px, widest),
  Thug, Izou Sakuma on the left-side panel, two panels at once (attack target), status header unchanged. Left-side
  panel raised to y 140 (it covered the "Left" counter): seen via RAM poke (`work/qa/poke_paneldy.lua`), not from a
  cold boot. Not seen: formation portrait caption after the long_draw12 dispatch change (size arg 12 falls through).
  Stats spread over the wider panel (user ask): grid to the right edge, 2nd stat column +24 px, HP bar 98 px, EXP
  bar 112 px (status screen EXP bar unchanged). SEEN from a cold-boot state (`work/play/panel5`, `panel6`): hero,
  hero + Thug (two panels), Izou Sakuma on the left-side panel at y 140 with "Left" visible, status screen.
- **Done (2026-12-06, user ask):** the raised left-side panel covered the command menu's corner (same OT slot, panel
  added first so drawn last). Panel now goes one OT slot deeper (EXE_PATCH 0x8004D820/0x8004DA30, a2 = s1 + 4), so the
  menu draws over it. SEEN `work/play/menuz3/0001.png` (state predates the build: poked via `work/qa/poke_panelleft.lua`,
  which also forces the panel left; before: `menuz2/0001.png`). Not seen from a cold boot.
- **Done (2026-12-06, D41):** battle unit list cursor row scrolls the full name (battle panel's "given surname",
  12-px letters) in its 26 px field; other rows keep the short name (namepairs.asm ul_name / ul_sprite, new glyph
  run 2818-2852; docs/re/text.md §Battle unit list). SEEN from a cold-boot state (`work/states/01_formation-d40.sstate`
  + ul route -> `work/states/unitlist-d41.sstate`; shots `work/qa/d41`, `d41b`): "Tatsuma Hiyuu", "Kyouichi
  Houraiji", "Izou Sakuma". Long one-field enemy names are condensed strips in the record, so they scroll as the
  strip. Pages 2-4 not checked (same name path). User follow-up: same font on every row: other rows now show the
  start of the same 12-px full name (first 26 px, VRAM at the row's own y), only the cursor row scrolls. SEEN
  `work/qa/d42/crop.png` (state `work/states/unitlist-d42.sstate`, UL run poked via `work/qa/poke_ul.lua`).
- **Done (2026-12-06, bug):** stat_str (D31 panel, status header, unit list) put every enemy given-first, so the 40
  enemy names event.encode_en splits over both records ("Kuda|gitsune", "Black Dragon", "Water Genin"...) read
  reversed. build.split_givens lists their given halves (caption run, LONG + 704; build asserts none equals a real
  given name); namepairs.asm split_sep keeps those in record order. SEEN on the unit list with two Thug records
  poked to "Yata|garasu" / "Black Dragon" (`work/qa/poke_split.lua`, shots `work/qa/d41s`, `d41t`), state
  `work/states/unitlist-d41.sstate` (cold boot on this build). Battle panel not looked at (same stat_str).
- **Done (2026-11-29):** battle HUD "第1 Turn" -> "Turn 1": 第 was a 3-byte inline copy (gp+0x2F0 = 0x80103D48, never
  extracted), blanked; 0x8004172C strcats "Turn" before the number (2 digits, space-padded, so "Turn10" from turn
  10). SEEN via RAM poke on `work/states/01_battle-fresh.sstate` (`work/qa/poke_turn.lua`), not from a cold boot.
- **Done (2026-11-29, bug):** battle unit list equipment page ran weapon names into garbage ("Brass Knuckles" +
  glyph bytes, stale text after short names): exe.py wrote strings moved into spare pair-glyph slots without their
  NUL (those slots are not zeroed). Fixed in `exe._rebuild` (test_tables now uses a non-zero spare run); affects
  every string relocated to a spare slot since 2026-10-27. SEEN from a cold boot (`work/play/ul`): all rows clean.
  Equipment cells are 64 px (16 letters, 8-px pairs): longer equipment names not checked. "3マス" not found on any
  screen seen so far (unit list, skill cards, panels); not text on disc 1 either, likely a graphic.
- **Next:**
  1. Renderer checks for the tables in the marker build: battle goal/place/unit names, item and equipment
     windows, combo cut-in. Kana readings (EVENT *-kana) left Japanese until a screen shows them.
     Battle windows 2026-10-26 (playtest `work/play/itemwin`, route replayable with `play.py --route`): command
     menu, skill list, technique and equipment descriptions, unit list, unit/terrain info boxes all fit. FIXED: map
     menu rows blit a per-row px width (bytes 0x80103D18, `exe.MAP_MENU`): build sets them from the English
     ("Gath" -> "Gather", stray glyph after Retry gone); unit-list header icon covers cell 0 ("  Weapon").
     Not checked: item list / item descriptions (hero has no items in battle 1). Still Japanese: "3マス" range unit (not in EXE), 弱点/強弱
     (PACKED None), birthday/blood. "Hone"/"Γatsuma" in shots = 512-px mode squeezed to 642 px by the capture.
     Chat: DONE 2026-10-25 (marker shows tag, opening, 3 choices, reply; schedule list shows EVENT name ids):
     `warp.py 01_2 --party 0,1,2,3,4 --frames 30000 --state-out` ends on the schedule screen, route in
     `docs/re/text.md` §Character table; states `work/states/{sched_party,01_chat}[-marker].sstate`. Chat box
     widths not measured yet (choice box looks ~7 cells, opening rows full width).
     Chapter 1 played from cold boot reaches the first battle's formation screen (`work/states/01_formation.sstate`,
     hero + 京一) after four entry screens (name, reading, nickname, hometown, birthday: Start, circle, left,
     circle each; states `work/states/01_1-{named,nick,born,bday}.sstate`) and a floor menu; mashing
     `--mash-key r1+circle` gets through menus. The battle needs real input.
  2. EXE strings: tooling DONE 2026-10-26 (`tools/exe.py`, docs/re/text.md §EXE strings): 1,204 strings, in-place
     insert + relocation of data-pointed ones into freed space, verified in emulator (status screen equipment,
     technique descriptions, "This unit is required!"). TRANSLATED 2026-10-26: batches b381-b395 merged (~1,160
     English; build 2,603 pairs of 2,892); unit list, pre-battle menu, formation verified from a cold boot.
     `exe.SPEAKERS` (37 names strcmp'd against the speaker tag, 0x800776B0) are filled by the build from the
     glossary Speakers table (they were mismatched before; runtime hit of the lookup not yet seen). `exe.TABLES`
     lists take their widest entry's width: UNVERIFIED on screen (terrain, nicknames, equipment types).
     `exe.FIELDS` (traced): club names centred on the screen (20 cells); address forms (table 0x800FAA38, = prNN,
     7 cells). glyphs.NAME_CELLS from the entry boxes: pm/pn 3, pa 6. FIXED: 福袋・+god strcat into a 16-byte
     stack buffer (0x80092660) overflowed with "Lucky Bag"+"Byakko"; now packed 4+3 cells, test guards it.
     Copy-site audit DONE 2026-10-26 (`tools/debug/copysites.py`, docs/re/text.md §Copy sites): 186 strcpy/strcat/
     sprintf calls, all safe. FIXED: inline `char buf[] = "..."` copies via $gp: "Load"/"Save" had moved away from
     where 0x80029B84 copies them (save screen header); `exe.inline_copies` now pins such strings and caps their
     English at the copied size. 8 $gp-only labels newly extracted; translated Name (verified on a fresh save),
     From, Detour, <Ally>/<Foe> (item-drop box, with "  Effect "), B (Old School floor): the last four not yet seen
     on screen; ＬＶ, －－－ kept. Still Japanese (射界/耐性 done 2026-11-29, D33):
     如月骨董品店 (6 cells), emotion row, 6 untraced `exe.PACKED` sets, KEEP_JP grids. Short forms (D9 flagged):
     "News Club" (新聞部, 3-cell VRAM label), "Enter Old School?". EXE string pools full: since 2026-10-27
     relocated strings also go into pair-pool glyph slots no pair took (build.py `spare`; ~219 codes x 22 B now),
     so more pairs shrink that space and vice versa.
  2. Phase 6 rest. Battle playtest 2026-10-26 (`work/play/battle-en2`, `work/play/kyou`): FIXED the formation
     crash on Kyouichi (EVENT names overflowed 7-byte record fields, docs/re/text.md) and clipped dialogue row
     ends (tag counted 2 short). Names over 6 letters are condensed strips; flagged short forms (D9 last resort)
     Takamiz. / Musashiy. (party / named-enemy surnames with no room). 2026-10-27: Ghidra set up
     (`tools/debug/ghidra_dump.sh`); name containers mapped (docs/re/text.md §Name containers). D21 DONE + SEEN
     (fresh formation state): portrait caption draws the full name on two centred rows inside the portrait
     ("Houraiji / Kyouichi"; one row ran over the right unit column) from a per-character table; club slot moved.
     D22 replaced by D23 (2026-10-28) DONE + SEEN: cards 136 px wide, names in full 12-px letter pairs (9
     letters; longer -> other name), stats +32 px; portrait + caption over the column the cursor is not in (OT
     reordered so the portrait draws over the cards). Seen on a fresh state + RAM poke: left column; right
     column forced in Lua (no right-column units this early). Not seen: club name (state 3) on the moved
     caption, a real right-column unit (needs >13 party members). 2026-11-15 (D24): "must take part" tags in
     the formation help box use the card names (12-px, 58 px plates, 4 a row), box 188 -> 256 px; SEEN (RAM poke
     state 0). Not seen: 2 tag rows (>4 forced units). D25: portrait caption y 196 (inside
     the portrait), club name 182, "n/m" count stacked in the column gap (0x800331B0 sprite x/y). NEXT: other 12-px screens
     with room (unit info panel DONE D31; technique / unit info headers 0x8003EE78 / 0x8003F1A0 not checked). DONE 2026-11-15: portrait caption + status header
     spell out "Takamizawa" (build.FULL_NAMES); her unit card shows "Maiko" (10 letters > 9, D23); NOT SEEN on
     screen (she joins later). Musashiyama is an enemy, in none of these tables. Still open from that playtest:
     a) FIXED 2026-10-26: scene captions and OL recaps drew tategaki; EXE_PATCH (build.py) lays both out
        horizontally (verified in emulator; docs/re/text.md). Captions now 19 cells (38 letters), all 171
        retranslated in p28/p29; recaps still 15 cells (could go to 20). b) battle-start banner (place + goal) is graphics, Japanese;
     c) formation message "は強制参加です。", item-drop box (item name, <味方用> 効果力), status panel
        labels and kana readings, command menus: EXE strings / graphics; d) battle map ally info box empty
        (not compared with the original); e) FIXED stray 園 after the nickname (stale name-entry slot); f) name order on panels is surname first (JP), D13 wants given first: the list shows one
        field, so swapping needs the readers traced. Opening narration (red vertical 風水―― text after New Game)
        is not SJIS in RAM: likely the MAJINKOU.STR video (docs/re/graphics.md). NDS repo to read script/tm_ps1.json.
  3. Graphics (D10), IN PROGRESS 2026-10-27: static sweep done (`tools/tim.py sweep`, 2,031 unique TIMs, survey
     table in `docs/re/graphics.md`). `tools/bgtext.py` + `script/bgtext.json` (regenerate with
     `tools/debug/gen_bgtext.py`, reads the sweep index and the NDS repo's bgtext.json) redraw TIMs in place; the
     build patches every copy and asserts none is left original. DONE: opening narration, chapter cards (full +
     portrait), dates, whispers, poems, credits, end cards, 40 battle-start cards (seen in game); 2026-10-27 later:
     Hall of Battle + victory/defeat verses, battle label sheet (Battle Start / Left seen in game; status icons
     as 3-letter tags PSN..BLS = D9 abbreviation, flagged: 32 px cells), title menu (seen), memory-card warning,
     disc-swap prompts (Yang/Yin Disc), help pages 1732-1735 (sheets only). Kept Japanese like the NDS: title logo,
     剣風帖 plaques, 陽/陰, destination signboards. D19: redraw the title logo + 剣風帖 plaques in English.
     DONE 2026-10-27 (sheets only): title logo + plaques + seal (D19, title seen in game), newspaper N_SYS all 15
     issues (D18, script/news/, docs/news-brief.md; viewer not reached in the emulator: it sits behind the
     destination menu after the schedule screen, which looped on a warning when mashed), blackboard 1116, business
     card 177, kidnapper's letter 1399, ADV_SYS 750. DONE 2026-10-27 (sheets only, D20 readable signs only): photo
     signs 中華料理 104, 墨田区 map 213-214, compass 566, 氷 flags 1790-1792, おみくじ 1796, 池袋駅 1848-1850
     (`bgtext.photo`: diffusion fill + softened text; warps to 15_1/17_1 stop at a choice before them). DONE + SEEN
     IN GAME 2026-10-27: S07_1 Dr. Faust letters 310/313/316 (`bgtext.ransom`: paper regenerated, English collage;
     reached by `warp.py 07_1 --state-out` then emu.py `--state-in work/states/07_1.sstate --mash-key r1+circle`,
     letters at ~f12400-14800). DONE 2026-10-27: name entry (`tools/namepairs.asm`, docs/re/text.md §Name pairs):
     typed English names pack two letters per cell (6 per name, 12 per nickname), glyphs composed at draw time;
     seen on the name + nickname screens and in dialogue. Tabs " Kanji  " / "  Done  " / "    Done" padded to the
     Japanese 4 cells (reading screen showed "Donegana"). SEEN 2026-10-27 with a typed name ("Hiyuu Shinya"
     poked into the entry cells, `work/states/01_formation-typed.sstate`): unit list, status screen (its indexer
     0x800228D4 is only called from the hooked 0x8002281C), save slot "Name" (read back from the card). Load itself
     not run. Status screen kana readings over the name stay Japanese (ひゆう/たつま). FIXED + SEEN 2026-10-27 (cold boot): hometown list showed stale name-grid glyphs after
     short names ("Akita り"): `exe.PADDED` pads prefectures + hometown/birthday tabs to the Japanese 4 cells;
     birthday row 月日生まれ型 now English "[1] / [1]  Blood: [A]" (PACKED 13 cells). The "Done" tab
     hiding while the cursor is in the hometown list is original behaviour (checked 2026-10-27,
     `work/states/01_1-hometown-jp.sstate` = original disc on that screen).
     SEEN 2026-10-27: business card 177 (`warp.py 04_2 --frames 5800 --state-out`, then r1 mash every 90 frames,
     card at ~f2700); blackboard 1116 (`warp.py 26_1 --frames 8000`, ~f7200; warps need >= ~6000 frames or the
     state is still on the title). Help pages 1732-1735 SEEN 2026-10-27 (all 4, English, `work/qa/help-p0..3`):
     in battle (`--state-in work/states/01_battle-en.sstate`, stale EXE but TIMs load from disc) L2 opens the help
     menu, down xN, circle. SEEN 2026-10-27: memory-card warning 1429 (`--script tools/debug/nocard.lua` = slots
     empty for that run, boot route; ~f4200, `work/qa/nocard4`) and "Please insert the Yang Disc (DISC 1)" 1431
     (disc 2 build cue, boot route = New Game; ~f6200, `work/qa/disc2new2`); "TOKYO MAJIN HIGHSCHOOL" mid-fade
     on the title is original art. Other 5 disc prompts (wait / wrong disc / insert Yin) not seen: need the
     chapter 13 -> 14 swap. In-game checks still missing for the newspaper viewer, letter (OL/S18_A),
     D20 photo signs (墨田区 map not reached in 05_1 by f80000, compass 566 not in 10_1 by f80000) except 中華料理 104 (seen 2026-10-27 "CHINESE FOOD" noren: `warp.py 02_2 --frames 8000 --state-out`, r1+circle mash every 90, ~f21000), the 氷 flags (ICE seen in 15_1 via the state + r1+circle mash route, ~f20400) and
     池袋駅 (seen 2026-10-27: same route on 17_1, ~f66000 after the warp state; `--timeout 1800`, chunk it with
     `--state-every`).
- **Known limits:** odd-length speaker names leave a half-cell gap before `]` (fixed 12 px cells); so do odd-length
  typed names before "-kun". Name entry Del clears a whole cell (two letters). Grid presses closer than ~40 frames
  apart drop in emu.py routes (use `8 right;45 -`). Pair pool may run
  short for the full script (~2,892 codes): fallback = free level-1 kanji codes.
- **Open bugs:** minor, `work/play/run1/report.md` `[ ]`: name-entry "Family" label touches its box, long 2nd
  dialogue rows touch the R1 icon. Not re-seen yet: turn counter at 10+, status warning "Can't be controlled!",
  schedule caption order. Saves: `work/play/run1c/card.mcd` (slot 1 = Ch2 start, slot 2 = Ch3 start).
- **Waiting on the user:** (not blocking) OP credit ムービー監修 name (video frame 1660, blurry: 鞘?木 哲?) shown
  as "Movie Supervisor / S. Tetsu", a guess: correct reading welcome. jPSXdec ran fine this session. Earlier: D18
  newspaper full pages, D19 logo redrawn in English.
- **Gotcha:** a savestate keeps the EXE in RAM (font, pair glyphs, EXE strings): one made on an older build shows
  wrong glyphs (pair codes move between builds) and old menus. Test from a cold boot: `warp.py 01_1 --cue
  build/... --state-out`, mash R1 only to each entry screen (circle types into name slots), there Start, circle,
  left, circle (+ left, circle on the confirm), then r1+circle mash to the formation (~100k frames);
  `work/states/01_formation-fresh.sstate` is one (stale again after the next build that changes pairs).
- **Gotcha:** formation screen: cross opens Team/Stat/Back, Back -> pre-battle menu (Team/Save/Load/Config/
  Battle). Save shows "Checking the Memory Card." ~2,000 frames after a state load before the slots (plaques
  KEN PUU CHOU seen there): wait, it is not hung. Saving writes tools/pcsx/memcard1.mcd: back it up first.
- **Gotcha:** in emu.py, R1 advances dialogue; circle/cross did nothing there (title accepts Start + circle).
  PCSX-Redux Lua bit ops are signed 32-bit: `x & 0xFFE00000 ~= 0x80000000` is always true; compare shifted bits.
- **Gotcha:** emu.py runs without `--sav` use `tools/pcsx/memcard{1,2}.mcd`, which persist: an r1+circle mash can
  save the game, and then New Game boots into "Loading the last saved data" (warp 01_1 skips name entry). Fix:
  move the cards away (2026-10-26 copies in `work/states/memcard*-autosaved.mcd`).
- **Verified 2026-10-26 (cold boot):** name / nickname / hometown entry labels English and clear of the boxes
  ("Family", "Given", "Nickname", "Hometown"); default nickname "Hi-chan" correct (the earlier 亜 was stale state).
