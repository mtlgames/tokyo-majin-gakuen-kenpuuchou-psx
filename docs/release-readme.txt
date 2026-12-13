Tokyo Majin Gakuen Kenpuuchou (PlayStation) - English translation v{version}
===========================================================================

Unofficial fan translation of Tokyo Majin Gakuen Kenpuuchou (Asmik Ace, 1998, Japan only) into English.
This zip holds patches only. You need your own dump of both Japanese discs. Do not ask for, or share,
pre-patched images.

What you need (Redump, "Tokyo Majin Gakuen - Kenpuuchou (Japan)"), BIN/CUE, one track per disc:

  Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).bin
    size {orig1_size} bytes
    CRC32 {orig1_crc32}
    MD5   {orig1_md5}
    SHA-1 {orig1_sha1}
  Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In).bin
    size {orig2_size} bytes
    CRC32 {orig2_crc32}
    MD5   {orig2_md5}
    SHA-1 {orig2_sha1}

How to patch
------------
1. Get an xdelta3 patcher: xdelta3 (command line) or Delta Patcher / xdelta UI (Windows), or the online
   patcher at https://www.marcrobledo.com/RomPatcher.js/ .
2. Apply TMGK_EN_v{version}_Disc1.xdelta to the Disc 1 .bin, and TMGK_EN_v{version}_Disc2.xdelta to the
   Disc 2 .bin. Command line:
     xdelta3 -d -s "...(Disc 1) (You).bin" TMGK_EN_v{version}_Disc1.xdelta "Disc 1 EN.bin"
3. Keep your own .cue files: copy each .cue next to its patched .bin and edit the FILE line to the new
   .bin name (the track layout does not change).

Patched images:
  Disc 1: size {built1_size}, CRC32 {built1_crc32}, SHA-1 {built1_sha1}
  Disc 2: size {built2_size}, CRC32 {built2_crc32}, SHA-1 {built2_sha1}

Start a new game from a cold boot. Savestates made with other builds or the Japanese game can show
garbled text (the English font lives in the loaded program). Memory card saves keep typed names in
codes that change between versions: a card made with another version can show garbled names.

Tested in PCSX-Redux (automated QA) and DuckStation (playtests).

What is translated
------------------
  Story dialogue, choices, chats            English
  Menus, battle, items, techniques, status  English
  Name entry                                English (two letters per cell)
  Chapter cards, banners, newspaper, signs  English (redrawn graphics)
  Opening, promo and ending videos          English captions and credits
  Title logo                                English
  Voices and songs                          Japanese audio (not subtitled)

Style: Japanese honorifics kept (-kun, -san, -sensei), given name first (Tatsuma Hiyuu).

Known issues
------------
- Odd-length names leave a half-cell gap before the closing bracket of the speaker tag (fixed 12-px cells).
- A few long surnames are shortened where the battle field holds 3 cells ("Takamiz.", "Musashiy.").
- Labels drawn in the game's 8-px cells squeeze letter pairs: M/N can read as H, m as w (item names in the
  shop party panel).
- Video frames left as art: emblem and kanji cards, in-game footage with Japanese dialogue boxes, a few
  frames of logo flashes.

Report bugs (a savestate or memory card file helps most):
  https://github.com/mtlgames/tokyo-majin-gakuen-kenpuuchou-psx/issues

Credits
-------
Translation, tools and hacking: mtlgames, made with extensive AI assistance (Claude by Anthropic).
Corrections are very welcome. Tokyo Majin Gakuen Kenpuuchou is (c) Asmik Ace and its rights holders. This
project is not affiliated with them.
