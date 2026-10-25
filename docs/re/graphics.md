# Graphics text survey (preliminary)

Seen in the first boot and prologue (2026-10-25). Every row is in scope (D10). The NDS repo's `docs/re/graphics.md`
lists the same game's picture text and its English (`script/bgtext.json` there): reuse the wording.

| Element | Where seen | Source | State |
|---|---|---|---|
| Title logo 東京魔人學園剣風帖 + TOKYO MA-JIN HIGHSCHOOL | title, VRAM (0,256) 4bpp | TIM, file not traced | todo |
| Title menu 始めから / 続きから | title, VRAM (192,256) | TIM | todo |
| Opening narration, vertical red text (風水――中国古来より伝わる地相占術。), "1997年 東京 秋" card | after New Game, f6000-f9000 | not SJIS anywhere in RAM while on screen (2026-10-26), so not script text; guess: MAJINKOU.STR video (92 MB) | todo |
| Battle labels 味方/敵方 行動, 残り, 能力覚醒, Lv, EXP, big digits | VRAM (576,256) area | TIM (N_SYS/S_SYS?) | todo |
| Chapter title cards, save-screen cards, transition verses | not reached yet | ? | todo |
| Flaming battle banners, victory/defeat verses | not reached yet | ? | todo |
| Videos (ASMIK15, MAJINOP, MAJINKOU .STR) | boot | STR | check for on-screen text |
