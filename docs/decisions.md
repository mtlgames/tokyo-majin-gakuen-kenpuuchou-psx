# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D13 come from the NDS sister project (`docs/decisions.md` there, same numbers); the user asked to follow the same
style and glossary (2026-10-25). Engine-specific parts of them (digraph font, pair codes) don't carry over.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-10-07 | Target language | - | English. Don't assume Vietnamese from the username. |
| D2 | 2026-10-07 | How to translate | API script, in-session | Claude translates in-session (no API script); the user reviews. |
| D3 | 2026-10-07 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep the Japanese flavour: honorifics (-kun/-san/-senpai/-sensei), given name first (Tatsuma Hiyuu). |
| D4 | 2026-10-07 | Romanization source for names | official art, earlier patch, Hepburn | Anime romanization (Kyouichi, Daigo). Technique names romanized, English gloss where it helps. Technique names: replaced by D26. |
| D7 | 2026-10-20 | Address terms | English, romaji | Anime-fansub style: romaji address terms (nee-chan, onee-san, onii-chan, -chan, Senpai, sensei, Transfer-kun); family nouns stay English. Details in `glossary.md`. |
| D9 | 2026-10-25 | Abbreviations | engine work first (default), abbreviate | Default: full names and terms; engine work (wider box, VWF, relocation) before shortening; abbreviate only as a flagged last resort. |
| D10 | 2026-10-25 | Graphics text left in Japanese | none (default), list | None: translate title, banners, cards and "those alike" too. |
| D12 | 2026-10-25 | Boss/enemy panel name | given name, surname, full | Stay true to the original: show what the Japanese shows (full name when it fits). |
| D13 | 2026-10-25 | Name order on status panels and save slots | keep, given first | Given name first everywhere (as D3 and dialogue). |
| D14 | 2026-10-25 | Reuse the NDS English | shared memory, copy one-way, fresh | Shared translation memory: where the Japanese line matches, use the NDS English; new PS1 translations go into a memory the NDS repo can read too, so both stay in sync. |
| D15 | 2026-10-25 | Specs and plans | need approval, pre-approved | Pre-approved: run through checkpoints, report at phase ends. |
| D16 | 2026-10-25 | Staff credits | stay Japanese, translate | Translate: romanized staff names, English roles. |
| D17 | 2026-10-25 | Playtest emulator, saves | - | DuckStation, no memory card: the debug tool must reach every scene. |
| D18 | 2026-10-27 | School newspaper (N_SYS, 15 issues x 3 pages) | full pages, headlines only, leave | Full pages: every article, manga bubble and ad translated and retypeset (D10). |
| D19 | 2026-10-27 | Title logo 魔人學園 / 劍風帖 and 剣風帖 plaques (NDS kept them) | keep, add English subtitle, redraw | Redraw in English. |
| D20 | 2026-10-27 | Minor art text (photo shop signs, map labels, talismans, item icons, 華 on a jacket) | readable signs/labels only, all, none | Readable signs/labels only: redraw shop signs and map labels a player reads; talismans, crests and decorative kanji in art stay Japanese. |
| D21 | 2026-10-27 | Room for long names (7-byte records, fixed name slots) | full-name table swapped in per screen + wider slots, shift unit-list stats, narrower letters | Full-name table drawn where a screen has room (portrait caption first, slot 7 -> 10 cells); unit list keeps its 24 px slot with narrow letters (its stats fill the 104 px row). Caption on two centred rows (one row ran over the right unit column). |
| D22 | 2026-10-27 | Unit card names blurred (8-px font squashes 12-px glyphs into a 24 px slot) | crisp + 32 px, crisp only, shorter card names, leave | Crisp + 32 px chosen first; then the slot turned out to hit a second icon (fist, row 2) too: re-asked, crisp in 24 px, icons kept. Replaced by D23. |
| D25 | 2026-11-15 | Unit list: 2-row caption ran 12 px under the portrait; "n/m" count sat over the right column | count in the bottom strip (y 224, CRT overscan risk) | Caption y 208 -> 196 (ends on the portrait edge), club name 194 -> 182; count stacked n / "/" / m in the 32 px column gap, y 16-56. Portrait stays over the other column (cards need D23 width). User: "go". |
| D24 | 2026-11-15 | "Must take part" tags squashed (8-px strips in 28 px plates) | card names in wider tags + wider box, names as plain text | Card names (D23, 12-px pairs) in 58 px plates, 4 a row; box 188 -> 256 px (x 32). User: keep full names, box may grow. |
| D23 | 2026-10-28 | Card names still squeezed; caption covers cards | wider cards (intrusive EXE layout hack), keep D22 | User asked for the intrusive hack: plates 136 px with full 12-px letter-pair names (9 letters), stats shifted right; portrait + caption move to the side away from the cursor column. |
| D26 | 2026-11-15 | Status screen skill list: kana reading over each technique; romanized names | - | User: remove the Japanese above the skill name, translate names instead of romanizing. tech-kana blanked in build; 208 EVENT technique names translated (b396). Glossary proper nouns stay (Kouryuu, Four Gods names, Hakkei, Kikei, Kidou, Hisui, Kusanagi); 奥義 = "Secret:", 四神覚醒 = "Four Gods: X", 鳴弦 = "Bowstring:", 式役 = "Familiar:", 式招来 = "Summon:". |
| D27 | 2026-11-15 | Status screen header: kana readings over the name; only the surname shown | - | User: show the full name, remove the kana. First done as two rows (surname / given); user asked why not side by side like the Japanese, then: one row, given name first ("Kyouichi Houraiji", D13). Kana draw calls removed. Technique names in dialogue/combos/descriptions follow D26; script/tm_ps1.json carries the technique names (`tech|` keys). |
| D28 | 2026-11-15 | Emotion-input row 愛同喜友悩悲怒冷無 still kanji | keep kanji, English words (no room) | User: icons, as NDS. tools/emotions.py: heart, rings, smiley, two figures, spiral, drop, flame, snowflake, slashed circle (無) on 9 pair-pool codes. |
| D29 | 2026-11-15 | Save slot name line: "Name" read "Hawe" (8-px cells squeeze letter pairs, N->H, m->w) | short label (ID/By), no label, custom half-width cells, longer label via RE | User: sacrifice "Name", rest in a wider font. Label EXE-80103B28 = "" (blank, build keeps "" as blank), line drawn in 12-px cells (0x80021E54) at save (0x80027BE0) and in the load list (0x80027F8C); then given name first (D13, user). Saves made before keep their old line (label included) on the card. |
| D30 | 2026-11-28 | Terms shared with the NDS Kenpuuchou project (Oboro Kitan D15) | Occult Research Society / Occult Club / Reiken; Arsene Lupin / Phantom Thief Lupin | Owner: オカルト研究会 = "Occult Research Club" (short 霊研 stays Occult Club; EXE map label EXE-80010CA8 kept as Occult Club for space), 真神の快盗ルパン = "Magami's Phantom Thief Lupin". Same in all three repos. |
| D31 | 2026-11-29 | Battle unit info panel: name squeezed in 8-px cells, surname first, 64 px field | card name in 12-px (no layout change); full name kept squeezed, given first; widen the panel for the full 12-px name | User: widen. Panel 88 -> 136 px, field 112, "given surname" from the status-name table (D27), enemies' records reordered too; left-side panel raised to y 140 so it clears the "Left" move counter. User then: spread the stats out (grid to the right edge, 2nd stat column +24 px, HP / EXP bars widened). |
