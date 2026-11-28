# Visual-QA reviewer brief - Tokyo Majin Gakuen Kenpuuchou (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- The original discs' sheets: `work/qa/tour_jp/<scene>/sheet.png` (the id is the scene, e.g. `08_1`), and
  `glossary.md`.

## How to look
- Read each sheet whole first. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>.png` and read that
  (`$SKILL`: `python tools/skill.py` prints it; scratch files go in your scratchpad, not the repo).
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every choice box, menu row and dialogue box: a few pixels of misalignment don't show at sheet scale.
  To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except the standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label, a caption;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a list whose entries open a detail view with no opened entry on the sheet ("detail view not toured");
- a name that differs from `glossary.md`.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp; the warp skips earlier story, so flags, party and names may be odd;
- anything identical in the original's sheet;
- an English line running on into one more box than the Japanese, even mid-sentence or with a 1-row last box
  (D32); a lone word on a row, or a `<term>` split across boxes, is still an issue;
- English is letter pairs in fixed 12-px cells: an odd-length word leaves a half-cell gap (before `]` in speaker
  tags, before "-kun" after a typed name) - not a bug;
- in 512-px-wide screens the capture squeezes the image to 642 px, so some letters look wrong ("Hone" for None,
  "Γatsuma" for Tatsuma): judge the word, not those pixels;
- kept Japanese on purpose (D20): talismans, crests, decorative kanji in art, 陽/陰 marks, destination signboards in
  the scenery; the half-width kana readings of technique names are blanked on purpose (D26);
- flagged short forms (D9): "Takamiz." and "Musashiy." on narrow name slots, "News Club".

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
