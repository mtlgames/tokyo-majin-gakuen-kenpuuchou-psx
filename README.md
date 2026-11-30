# Tokyo Majin Gakuen Kenpuuchou (PS1) English translation

Unofficial English fan translation of **Tokyo Majin Gakuen Kenpuuchou** (東京魔人學園剣風帖; PlayStation, Asmik Ace,
1998, Japan only): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story dialogue, choices, chats (47,108 lines) | English |
| Menus, battle, items, techniques, status screens | English |
| Name entry | English (two letters per cell) |
| Chapter cards, battle banners, newspaper, signs, title logo | English (redrawn graphics) |
| Opening, promo and ending videos | English captions and staff credits |
| Voices, songs | Japanese audio |

Left as art: emblem/kanji video cards, in-game footage with Japanese boxes inside the videos. Details: `docs/status.md`.

## Base images (Redump: Tokyo Majin Gakuen - Kenpuuchou (Japan))

| Disc | File | Size | SHA-1 |
|---|---|---|---|
| 1 | `Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).bin` | 664,228,320 | `d070def2df83851bcd6ba9b906e631eb7fb679a4` |
| 2 | `Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In).bin` | 722,183,952 | `b52c7a92c156e0561f2762c4680ab7a090facc82` |

CRC32, MD5 and the patched hashes are in the release zip's README.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | Test suite (disc-dependent tests skip when the discs are absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched discs

Needs Python 3.12+, mkpsxiso/dumpsxiso 2.30 and armips 0.11.0 (see `AGENTS.md` for where they go), and your own dump
of both Japanese discs.

```sh
git clone https://github.com/mtlgames/tokyo-majin-gakuen-kenpuuchou-psx
cd tokyo-majin-gakuen-kenpuuchou-psx
# copy both .bin/.cue pairs to rom/ (names and SHA-1s above; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/tmgk-en-disc1.bin/.cue, build/tmgk-en-disc2.bin/.cue
python -X utf8 tools/check.py                          # tests + text lint
python -X utf8 tools/release.py                        # gates + xdelta patches + zip in release/
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Asmik Ace's and is included only so
the translation can be checked against it. Tokyo Majin Gakuen Kenpuuchou is (c) Asmik Ace and its rights holders;
this project is not affiliated with them. Do not share patched images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
