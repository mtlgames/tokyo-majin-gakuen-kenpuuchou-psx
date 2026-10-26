# Newspaper brief - Magami News (真神新聞), D18

The school paper (N_SYS, 15 issues) is shown as one 480 x 712 picture per issue: masthead, a photo with caption,
vertical headlines, 2-3 articles in vertical print, a "主な紙面" (In This Issue) list, a 4-panel manga, three ads.
D18: every article, headline, manga bubble and ad is translated and retypeset in English. Your output is
`script/news/NN.json` for each issue named in your dispatch, nothing else (no tools/, no template, no other issue,
no build, no git). Run commands from the repo root with `python -X utf8`.

## Read first
1. `script/news/template.json` - the file format (its `_`) and the shared pieces (masthead name, logo, In This Issue
   head, the three ads) with issue 1's positions.
2. `script/news/01.json` - the finished worked example; `work/gfx/news/01_both.png` (`news.py preview 1`) shows it.
3. `glossary.md` - binding names and terms (given name first; long vowels ou/uu: Kyouichi, Tohno). `docs/style-reference.md`
   for voices in the manga.

## Tools (`tools/debug/news.py`, PNGs in `work/gfx/news/`)
- `page N` - the original page, 2x, grid every 10 px (red every 50, labelled): page coordinates for boxes.
  `page N x y w h zoom` - a zoomed region with the same coordinates.
- `restack N x0 y0 x1 y1` - a vertical text block re-laid as rows: row k = column k from the right, characters
  upright, top to bottom. Read it left to right, row 1 first. Crop only the body print (leave out a headline
  column or picture in the same area, or the grid goes wrong).
- `preview N [DRAFT]` - fit report (exits 1 listing every block that overflows), then `NN_both.png` (original |
  English) and `NN_en.png` (English, 2x with the grid). Look at both after every change.

## Per issue
1. `page N`; list every text block: masthead number (第X号 -> "No. X"), photo caption, headlines, each article
   body, In This Issue list, manga title/credit/number, every bubble and caption, ads.
2. Shifts: the template groups are issue 1's positions. Your dispatch gives each issue's measured shift; check in
   the preview that the logo, In This Issue bar and ads sit exactly (no Japanese edges left); adjust by 1 px if not.
   An ad that differs from issue 1's: leave its group out of `shift` and write its own blocks.
3. Transcribe each block with `restack` into `ja` (whole text; a few unreadable characters: put ？). Translate into
   natural, compact English: a school paper written by Kyouko Tohno (the News Club). Keep facts, names, dates,
   bylines `(Kyouko Tohno)` etc. Bracketed datelines 【真神学園＝十五日】 -> "[Magami Academy, the 15th]".
4. Boxes: cover all Japanese of the block and nothing else - not frame lines, rules, photos. Vertical headlines
   become horizontal: a black bar keeps `fill [8, 8, 8]` + `ink [232, 232, 232]`; a narrow headline column may be
   wiped (en "") and its English put as a heading over the article (01.json: "A Grudge to Blame?"). Body text is
   the 11 px face (~4.6 px a letter, 11 px a line): English must fit the box; shorten wording, never the facts.
   Bubbles are narrow: `bubble: 1, border: 1` and widen the box over the art (to ~45-55 px) rather than cut text.
   Bubble/caption boxes must stay inside their panel frame.
5. `preview N` until the fit report is clean and the English page shows no Japanese remnant, no text over a frame,
   no clipped letters. Check `NN_en.png` region by region (`page`-style zoom is not available for the preview:
   read the 2x image).

## Report (final message)
Per issue: done or not, any `ja` with ？ (unreadable), any block left Japanese and why, names you were unsure of.
