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
- RAM (S01_1, prologue): text at 0x8017BB10, flow right after at 0x80195B14 (heap blocks; a 2-word header precedes
  the text). Largest text entry: S08_1 125 KB. **Unknown:** heap room for grown text; measure in the spike.

## Message box - verified (disasm + screenshot)

- 2 rows x 23 cells (0x17) of 12 px; row 2 is indented with full-width spaces under the speaker tag.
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
