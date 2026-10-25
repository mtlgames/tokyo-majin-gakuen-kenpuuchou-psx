# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `font/latin.txt` | drawn for the NDS sister project (same author) | MIT, same as repo | yes | dialogue letter pairs (glyphs.py) | copied as is; build drops blank row 0 for the 11-row PS1 glyph |
| `font/reserved.txt` | generated (`tools/jpinv.py --reserved`) | - | n/a | kanji the pair codes must not take | - |
