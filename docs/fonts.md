# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

The local Perfect Guide scan typesetter (`tools/guide_typeset.py`) also uses the existing Liberation Sans Narrow,
Anton and TeX Gyre Pagella faces below. Gameplay-significant kanji on p.7 are copied from the original scan;
no system font or new font dependency is used.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `font/latin.txt` | drawn for the NDS sister project (same author) | MIT, same as repo | yes | dialogue letter pairs (glyphs.py) | copied as is; build drops blank row 0 for the 11-row PS1 glyph |
| `font/reserved.txt` | generated (`tools/jpinv.py --reserved`) | - | n/a | kanji the pair codes must not take | - |
| `font/LiberationSansNarrow-Regular.ttf`, `-Bold.ttf` | Liberation Fonts (copied from the NDS repo) | GPL-2.0 (`font/LICENSE-Liberation.txt`; Liberation 1.x also grants a font exception, not in that file: verify before release) | yes, as rendered glyphs | chapter card heads and readings, feng-shui narration (tools/bgtext.py) | - |
| `font/Anton-Regular.ttf` | https://github.com/googlefonts/AntonFont (copied from the NDS repo) | OFL 1.1 (`font/LICENSE-Anton.txt`) | yes, as rendered glyphs | chapter card titles (tools/bgtext.py) | - |
| `font/PatrickHand-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/patrickhand (1.003, fetched 2026-10-27) | OFL 1.1 (`font/LICENSE-PatrickHand.txt`) | yes, as rendered glyphs | handwriting in pictures: chalkboard, notes (tools/bgtext.py) | - |
| `font/texgyrepagella-bold.otf` | TeX Gyre Pagella, GUST (copied from the NDS repo) | GUST Font License 1.0 (`font/LICENSE-TeXGyre.txt`) | yes, as rendered glyphs | dates, whispers, poems (tools/bgtext.py) | - |
