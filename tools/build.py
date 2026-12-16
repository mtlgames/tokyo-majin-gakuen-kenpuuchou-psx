"""Build the patched discs: build/tmgk-en-disc{1,2}.bin/.cue.

    python -X utf8 tools/build.py [--disc 1|2] [--identity]
Steps: check rom.sha1; unpack each disc once (dumpsxiso -> work/discN/tree + layout.xml); write changed files to
build/files/discN/<path>; rebuild with mkpsxiso from a layout whose changed files point at build/files.
--identity builds with no changes and asserts the original SHA-1 (phase 3 test; ~1 min per disc).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import check_rom
import fmv
import shutil

MKPSX = ROOT / 'tools/mkpsxiso/mkpsxiso-2.30-win64'
CUE = {1: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).cue',
       2: 'rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 2) (In).cue'}
SHA1 = {1: 'd070def2df83851bcd6ba9b906e631eb7fb679a4', 2: 'b52c7a92c156e0561f2762c4680ab7a090facc82'}
# (RAM address, original word, new word) in SLPS_014.32 (docs/re/text.md)
EXE_PATCH = [
    # Scene captions (fi..foc) drawn across the top instead of down the right edge (docs/re/text.md).
    # Shadow band: quad (c, r) of char k was x = 278 + 8c, y = 14 + 7r + 14k, 8x7; now transposed:
    (0x800666E8, 0x24420116, 0x2442000C),   # addiu v0, v0, 0x116 -> addiu v0, v0, 12   y = 12 + 8c
    (0x800666F0, 0xA7A20038, 0xA7A2003A),   # sh v0, 0x38(sp)     -> sh v0, 0x3a(sp)
    (0x800666F4, 0x000310C0, 0x00031023),   # sll v0, v1, 3       -> negu v0, v1
    (0x800666F8, 0x00431023, 0x30420006),   # subu v0, v0, v1     -> andi v0, v0, 6     6r (r is 0 or 1)
    (0x800666FC, 0x2442000E, 0x24420008),   # addiu v0, v0, 14    -> addiu v0, v0, 8    x = 8 + 6r + 12k
    (0x80066704, 0xA7A2003A, 0xA7A20038),   # sh v0, 0x3a(sp)     -> sh v0, 0x38(sp)
    (0x80066708, 0x24020008, 0x24020006),   # addiu v0, zero, 8   -> 6                  w
    (0x80066710, 0x24020007, 0x24020008),   # addiu v0, zero, 7   -> 8                  h
    (0x8006679C, 0x26B5000E, 0x26B5000C),   # addiu s5, s5, 14    -> 12                 per char
    (0x800685F8, 0x0C007AF3, 0x0C007B08),   # jal set rgb1        -> set rgb2: corner colours transpose too
    (0x8006863C, 0x0C007B08, 0x0C007AF3),   # jal set rgb2        -> set rgb1
    # Glyphs: char k was x = 0x118, y = 30 + 14k; now x = 20 + 12k, y = 14
    (0x80068CC8, 0x3C15001E, 0x3C150014),   # lui s5, 30          -> lui s5, 20
    (0x80068D84, 0x24040118, 0x00152403),   # addiu a0, zero, 0x118 -> sra a0, s5, 16
    (0x80068D88, 0x00152C03, 0x2405000E),   # sra a1, s5, 16      -> addiu a1, zero, 14
    (0x80068DB4, 0x3C02000E, 0x3C02000C),   # lui v0, 14          -> lui v0, 12
    # Recaps (ls..le, full-screen tategaki): line c / char k was x = 0x127 - 18c - wipe, y = 40 + 14k;
    # now rows: x = 70 + 12k + 11 - wipe (half-width 5), y = 12 + 14c
    (0x80068BC4, 0x24040127, 0x26840051),   # addiu a0, zero, 0x127 -> addiu a0, s4, 81
    (0x80068C0C, 0x24040121, 0x2684004B),   # addiu a0, zero, 0x121 -> addiu a0, s4, 75
    (0x80068C14, 0x00962023, 0x00000000),   # subu a0, a0, s6     -> nop
    (0x80068C20, 0x00152C03, 0x26C5000C),   # sra a1, s5, 16      -> addiu a1, s6, 12
    (0x80068C70, 0x25080012, 0x2508000E),   # addiu t0, t0, 18    -> 14                 per line
    # Portrait caption (0x8002B7B4) on two rows, up to 10 cells (namepairs.asm long_draw12): club name VRAM slot
    # x 0x295 -> 0x2A0; caption VRAM slot (0x280, 0) -> (0x280, 24), 24 rows (y 12-23 holds the club/stat panel's
    # 部活.. labels, unit names start at 48)
    (0x8002B99C, 0x24020295, 0x240202A0),   # addiu v0, zero, 0x295 -> 0x2a0          VRAM x
    (0x8002BA00, 0x24020054, 0x24020080),   # addiu v0, zero, 0x54  -> 0x80           sprite u
    (0x8002B928, 0xA7A00024, 0x24030018),   # sh zero, 0x24(sp)   -> addiu v1, zero, 24   (w, h: set by 0x80041664)
    (0x8002B92C, 0xA7A00026, 0xA7A30022),   # sh zero, 0x26(sp)   -> sh v1, 0x22(sp)      VRAM y
    (0x800416A4, 0x2402000C, 0x24020018),   # addiu v0, zero, 12  -> 24              ClearImage h
    (0x8002B960, 0x2413000B, 0x24130018),   # addiu s3, zero, 11  -> 24              caption sprite h
    (0x8002B968, 0xA7A00022, 0xA7B30022),   # sh zero, 0x22(sp)   -> sh s3, 0x22(sp)     sprite v
    (0x8002BA10, 0xA7B30026, 0x00000000),   # sh s3, 0x26(sp)     -> nop             club h stays 11 (glyph draw sets it)
    # Status screen header (D27): the name is the caption above, drawn at VRAM (0x280, 0) and blitted 84x11 (its
    # first row, the surname only; row 2 at y 12 is the equipment name's slot). Now drawn at (0x280, 128) (free on
    # this screen and its Select map-record overlay, which renders at y 48-107: VRAM dumps work/qa/vd0000, vd0001),
    # where namepairs.asm stat_draw writes one row "given surname" (status_names), blitted
    # STATUS_PX wide in the middle of the box. The half-width-kana readings over it are dropped.
    # kps1: the Equip details item picture (64x64 4bpp, VRAM x 0x280-0x28F, y ~96-160) showed the name drawn at
    # (0x280, 128) over its art ("Tatsuma Hiy"): x 0x290 (u 64 in the same texture page) clears its column.
    (0x8002DB98, 0x24020280, 0x24020290),   # addiu v0, zero, 0x280 -> 0x290         caption VRAM x
    (0x8002DBA0, 0xA7A00022, 0x24020080),   # sh zero, 0x22(sp)   -> addiu v0, zero, 128 caption VRAM y
    (0x8002DBA4, 0xA7A00024, 0xA7A20022),   # sh zero, 0x24(sp)   -> sh v0, 0x22(sp)     (w, h: set by 0x80041664)
    (0x8002DBA8, 0xA7A00026, 0x24060010),   # sh zero, 0x26(sp)   -> addiu a2, zero, 16  ClearImage w = a2*7/4 = 28
                                            # halfwords (112 px; a2 was inherited: 84 px, a longer name's tail stayed)
    (0x8002DCE0, 0x0C009AFC, 0x00000000),   # jal 0x80026bf0      -> nop             surname reading
    (0x8002DD08, 0x0C009AFC, 0x00000000),   # jal 0x80026bf0      -> nop             given reading
    (0x8002DD20, 0x24020054, 0x3C02000B),   # addiu v0, zero, 0x54 -> lui v0, 11     sprite RECT {u 0, v 64, w 108, h 11}
    (0x8002DD24, 0xA7A20024, 0x3442006C),   # sh v0, 0x24(sp)     -> ori v0, v0, 108 (STATUS_PX)
    (0x8002DD28, 0x2402000B, 0xAFA20024),   # addiu v0, zero, 11  -> sw v0, 0x24(sp)     w, h
    (0x8002DD2C, 0xA7A00020, 0x3C020080),   # sh zero, 0x20(sp)   -> lui v0, 0x80        v 128
    (0x8002DD30, 0xA7A00022, 0x34420040),   # sh zero, 0x22(sp)   -> ori v0, v0, 0x40    u 64 (VRAM x 0x290)
    (0x8002DD38, 0xA7A20026, 0xAFA20020),   # sh v0, 0x26(sp)     -> sw v0, 0x20(sp)     u, v (GetTPage delay slot)
    (0x8002DD40, 0x26650007, 0x26650003),   # addiu a1, s3, 7     -> s3 + 3          name y (box shows s3-2..s3+19)
    # Battle unit info panel (D31, window 0x8004D72C, contents 0x8004DA58): name was 8-px cells, surname first, in a
    # 64 px field. Now stat_draw's "given surname" in 12-px (size arg 16), window 88 -> 136 px, field 64 -> 112.
    (0x8004DAC4, 0x24060008, 0x24060010),   # addiu a2, zero, 8   -> 16              12-px path, ClearImage 112 px
    (0x8004DAF4, 0x24020038, 0x00000000),   # addiu v0, zero, 0x38 -> nop            sprite w = returned px
    (0x8004DB6C, 0x24060040, 0x24060070),   # addiu a2, zero, 0x40 -> 0x70           name field w (both sides)
    (0x8004DB8C, 0x24060040, 0x24060070),
    (0x8004D758, 0x24020058, 0x24020088),   # addiu v0, zero, 0x58 -> 0x88           window w
    (0x8004D8CC, 0x240200E0, 0x240200B0),   # addiu v0, zero, 0xe0 -> 0xb0           window x on the right
    (0x8004D9AC, 0x240200E0, 0x240200B0),
    (0x8004D8C4, 0x28A20060, 0x28A20090),   # slti v0, a1, 0x60   -> 0x90            cursor x: panel right
    (0x8004D9A4, 0x28A20060, 0x28A20090),
    (0x8004D9D4, 0x28A200E1, 0x28A200B1),   # slti v0, a1, 0xe1   -> 0xb1            cursor x: panel left
    (0x8004D910, 0x240300B2, 0x2403008C),   # addiu v1, zero, 0xb2 -> 0x8c           left panel y 178 -> 140: the
    (0x8004D9F8, 0x240300B2, 0x2403008C),   # wider panel reached over the "Left" move counter (y 192-228)
    # The raised panel overlaps the command menu, which shares its OT slot and was added later (drawn first). Panel
    # goes one slot deeper (ClearOTagR: higher slot drawn earlier), so the menu draws over it.
    (0x8004D820, 0x02203021, 0x26260004),   # move a2, s1         -> addiu a2, s1, 4   OT slot (FUN_8001f950)
    (0x8004DA30, 0x02203021, 0x26260004),
    # Its stats spread over the 48 px: grid x+0x3E -> +0x6E, second stat column +24, HP bar 50 -> 98 px (EXP bar
    # 68 -> 112: namepairs.asm exp_wide)
    (0x8004DE9C, 0x000738C0, 0x00073900),   # sll a3, a3, 3       -> 4               HP bar = HP * 49 * 2 / max
    (0x8004DF18, 0x24070032, 0x24070062),   # addiu a3, zero, 0x32 -> 0x62           HP bar back
    (0x8004DFF8, 0x2624003E, 0x2624006E),   # addiu a0, s1, 0x3e  -> 0x6e            grid (two paths)
    (0x8004E02C, 0x2624003E, 0x2624006E),
    (0x8004E074, 0x2445003E, 0x2445006E),   # addiu a1, v0, 0x3e  -> 0x6e
    (0x8004E20C, 0x25290022, 0x2529003A),   # addiu t1, t1, 0x22  -> 0x3a            2nd column icons
    (0x8004E298, 0x2524002A, 0x25240042),   # addiu a0, t1, 0x2a  -> 0x42            2nd column number, row 4
    (0x8004E3A4, 0x25240030, 0x25240048),   # addiu a0, t1, 0x30  -> 0x48            2nd column number, row 5
    # Battle HUD turn label (0x8004172C): 第 + number + ターン -> "Turn" + number (2 digits, space-padded: "Turn 1"). The 第 prefix (3-byte inline
    # copy from gp+0x2F0, not an extracted string) is blanked; the suffix strcat runs before the number's.
    (0x80103D48, 0x0000E691, 0x00000000),   # "第\0\0" -> empty
    # Item card (item get / list, 0x8005CXXX): the half-width kana reading over the name ("こうぎょく" over Ruby
    # Ring, QA tour 13_1) is not drawn, as D26/D27 dropped the technique and status readings. Readings stay in the
    # EXE (the record table at 0x800F9xxx may feed the kana sort).
    (0x8005CD78, 0x0C009AFC, 0x00000000),   # jal 0x80026bf0      -> nop             reading (2nd table)
    (0x8005CE3C, 0x0C009AFC, 0x00000000),   # jal 0x80026bf0      -> nop             reading (item record +4)
    # strcat leaves a0 at the string's end, so a0 is reloaded before each call and the draw (s0 is not read again).
    (0x8004177C, 0x27B00028, 0x27A40028),   # addiu s0, sp, 0x28  -> addiu a0, sp, 0x28
    (0x80041780, 0x02002021, 0xAFA2001C),   # move a0, s0         -> sw v0, 0x1c(sp)   number ptr
    (0x80041784, 0x0C02CA62, 0x3C058010),   # jal strcat          -> lui a1, 0x8010
    (0x80041788, 0x00402821, 0x0C02CA62),   # move a1, v0         -> jal strcat
    (0x8004178C, 0x3C058010, 0x24A53D4C),   # lui a1, 0x8010      -> addiu a1, a1, 0x3d4c  "Turn"
    (0x80041790, 0x24A53D4C, 0x8FA5001C),   # addiu a1, a1, 0x3d4c -> lw a1, 0x1c(sp)
    (0x80041798, 0x02002021, 0x27A40028),   # move a0, s0         -> addiu a0, sp, 0x28
    (0x8004179C, 0x02002021, 0x27A40028),   # move a0, s0         -> addiu a0, sp, 0x28  the draw's string
    # Status header birthday / blood (0x8002DD5C, 6-px ASCII font whose { | } are 月 日 型): "%2d{%2d|" -> "%2d/%d"
    # ending where the Japanese did (x+0x94); blood (BLOOD) 7 chars from x+0x6A, same right edge
    (0x80010FDC, 0x7B643225, 0x2F643225),   # "%2d{"  -> "%2d/"
    (0x80010FE0, 0x7C643225, 0x00006425),   # "%2d|"  -> "%d"
    (0x80103C10, 0x207B3F20, 0x202F3F20),   # " ?{ ?|" (no birthday) -> " ?/ ?"
    (0x80103C14, 0x00007C3F, 0x0000003F),
    # Shop Buy footer: the square label blits 4 cells from VRAM (0x30, 0xE0) but "Sell" is 2: "SellBuy" (kps1)
    (0x800994B4, 0x2402002F, 0x24020017),   # addiu v0, zero, 0x2f -> 0x17           square label w
    # Skill range "%1d_ﾏｽ" (squares; drawn by 0x80026BF0 at 0x80030828 / 0x800403E0) -> "%1d_": that font has no
    # lowercase (s q drew kana), so the range is the number after the type icon
    (0x80103C70, 0x0000BDCF, 0x00000000),
    (0x80103D40, 0x0000BDCF, 0x00000000),
    (0x8002DD94, 0x26840070, 0x26840076),   # addiu a0, s4, 0x70  -> 0x76            date x (both paths)
    (0x8002DDA8, 0x26840070, 0x26840076),
    (0x8002DDE4, 0x26840082, 0x2684006A),   # addiu a0, s4, 0x82  -> 0x6a            blood x
    # Skill learned (0x8004F5B0): 「 + name + 」を覚えた！！ -> EXE-80016CB8 ("Learned ") + name. An odd-length name ends
    # on a half-empty pair, so any text after it showed a gap ('Hakkei " learned!!', playtest 2026-12-11). strcpy
    # keeps a2 (the name's offset).
    (0x8004F610, 0x87820D38, 0x27A40030),   # lh v0, 0xd38(gp)    -> addiu a0, sp, 0x30
    (0x8004F614, 0x83830D3A, 0x3C058001),   # lb v1, 0xd3a(gp)    -> lui a1, 0x8001
    (0x8004F618, 0xA7A20030, 0x0C02CAAA),   # sh v0, 0x30(sp)     -> jal strcpy
    (0x8004F61C, 0xA3A30032, 0x24A56CB8),   # sb v1, 0x32(sp)     -> addiu a1, a1, 0x6cb8
    (0x8004F654, 0x0C02CA62, 0x00000000),   # jal strcat (suffix) -> nop
]
# blood strings (table 0x800F6504 by type, 4 = unknown via lui/addiu at 0x8002DE10): " B型" -> " Type B"
BLOOD = (' Type A', ' Type B', ' Type O', 'Type AB', ' Type ?')
BLOOD_TABLE, BLOOD_OLD = 0x800F6504, (0x80103C04, 0x80103C00, 0x80103BFC, 0x80103BF8)


def blood(exe: bytearray, slots):
    """Write BLOOD into spare glyph slots (2 per 22-byte slot) and point the status header at them."""
    import font
    at = []
    for i, s in enumerate(BLOOD):
        o = slots[i // 2] + 8 * (i % 2)
        font.put(exe, o, s.encode('ascii').ljust(8, b'\0'), 'blood')
        at.append(o + font.EXE_BASE)
    for i, (old, new) in enumerate(zip(BLOOD_OLD, at)):
        font.put(exe, BLOOD_TABLE - font.EXE_BASE + 4 * i, new.to_bytes(4, 'little'), 'blood',
                 expect=old.to_bytes(4, 'little'))
    font.put(exe, 0x8002DE10 - font.EXE_BASE, (0x3C060000 | (at[4] + 0x8000) >> 16).to_bytes(4, 'little') +
             (0x24C60000 | at[4] & 0xFFFF).to_bytes(4, 'little'), 'blood',
             expect=bytes.fromhex('1080063c183cc624'))      # lui a2, 0x8010 / addiu a2, a2, 0x3c18
STATUS_PX = 108                 # status header name sprite (9 cells from x+10; the date starts just after)


def name_pairs(exe: bytearray, captions: bytes, cards: bytes, status: bytes, split: bytes) -> bytes:
    """Typed names pack two letters per cell (tools/namepairs.asm): letter-half table, then armips patches the code;
    portrait caption, unit card, status header and split enemy name tables (long_names, card_names, status_names,
    split_givens)."""
    assert len(cards) == 25 * 12
    import font, glyphs
    letters = ' ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    o = font.NAME_REGION - font.EXE_BASE
    exe[o:o + 11 * len(letters)] = bytes(sum(1 << 7 - x for x, c in enumerate(r) if c == '#')
                                         for ch in letters for r in glyphs.LATIN[ch])
    o = font.LONG_REGION + 256 - font.EXE_BASE
    exe[o:o + LONG_TAB] = captions.ljust(LONG_TAB, b'\0')
    o = font.CARD_REGION + CARDTAB - font.EXE_BASE
    exe[o:o + len(cards)] = cards
    o = font.STAT_REGION + STATTAB - font.EXE_BASE
    exe[o:o + STAT_TAB] = status.ljust(STAT_TAB, b'\0')
    o = font.LONG_REGION + SPLITTAB - font.EXE_BASE
    exe[o:o + 902 - SPLITTAB] = split.ljust(902 - SPLITTAB, b'\0')
    f = ROOT / 'work/namepairs.exe'
    f.write_bytes(exe)
    (ROOT / 'build').mkdir(exist_ok=True)
    # -temp: the listing (address per emitted line) romcheck.py takes namepairs' allowed regions from
    r = subprocess.run([ROOT / 'tools/armips/armips.exe', ROOT / 'tools/namepairs.asm', '-strequ', 'EXE', f.as_posix(),
                        '-equ', 'REGION', hex(font.NAME_REGION), '-equ', 'CODE', hex(font.NAME_CODE),
                        '-equ', 'LONG', hex(font.LONG_REGION), '-equ', 'CARDS', hex(font.CARD_REGION),
                        '-equ', 'STAT', hex(font.STAT_REGION), '-equ', 'UL', hex(font.UL_REGION),
                        '-equ', 'DIGITS', hex(font.DIGIT_REGION), '-equ', 'HALF', hex(font.HALF_REGION),
                        '-temp', ROOT / 'build/namepairs.lst'],
                       capture_output=True, text=True)
    assert r.returncode == 0 and 'warning' not in r.stdout + r.stderr, 'armips: ' + r.stdout + r.stderr
    return f.read_bytes()


SPLITTAB = 704                  # split enemy name table in the caption glyph run (namepairs.asm split_sep), to 902
LONG_TAB = SPLITTAB - 256       # LONGTAB room in the caption glyph run (namepairs.asm)
STATTAB = 272                  # status name table offset in its glyph run (namepairs.asm)
STAT_TAB = 748 - STATTAB
CARDTAB = 192                   # card table offset in the card glyph run (namepairs.asm), 300 B
CAPTION_CELLS = 10              # caption VRAM slot 0x280..0x29E; the club name moved to 0x2A0 (EXE_PATCH)


GIVEN_FIRST = {'Marie', 'Alan'}  # kps1: their surname record holds the given name (マリィ・クレア, アラン蔵人)
FULL_NAMES = {'Takamiz.': 'Takamizawa'}   # D9 short form of the 6-byte EVENT record; these tables have room


def party_names() -> list:
    """[(surname, given)] English per character id (EVENT entry 0 order); '' where untranslated."""
    import event, mscd
    f = ROOT / 'script/en/EVENT.json'
    en = json.loads(f.read_text('utf-8')) if f.exists() else {}
    ents = event.load()[0]
    ids = {(m['field'], m['text']): m['id'] for m in event.parse(ents)}
    names, surname = [], ''
    for op, rid, pay in mscd.parse(ents[0]):
        if op == 8 and rid == 6:
            surname = pay.decode('cp932')
        elif op == 8 and rid == 7:
            names.append(tuple(FULL_NAMES.get(n, n) for n in (en.get(ids.get((k, t)), '').replace('|', '') if t else '' for k, t in
                               (('surname', surname), ('given', pay.decode('cp932'))))))
    assert len(names) == 26, len(names)
    return names


# characters whose unit card shows the given name: record +0x2E bit 0x80 (read from RAM, fresh formation state)
GIVEN_CARD = {1, 4, 12, 13, 24}


CARD_PX = 54                    # wide card name area x+9..x+63 (namepairs.asm card layout), 9 letters


def card_names() -> bytes:
    """CARDTAB for namepairs.asm card_name: characters 1-25, 12 bytes each: width in px (0 = keep the record),
    then the name in full letter pairs + NUL. A name over CARD_PX shows the other one."""
    import glyphs
    out = b''
    for k, (sur, giv) in enumerate(party_names()[1:], 1):
        names = [n for n in ((giv, sur) if k in GIVEN_CARD else (sur, giv)) if 6 * len(n) <= CARD_PX]
        if not all((sur, giv)) or not names:
            out += bytes(12)
            continue
        b = glyphs.encode(names[0])
        out += bytes([6 * len(glyphs.normalize(names[0]))]) + b + bytes(11 - len(b))
    return out


def long_names() -> bytes:
    """LONGTAB for namepairs.asm long_draw12: per character id (EVENT entry 0 order), the portrait caption as
    given CR surname (D13) in full letter pairs, the shorter row padded with spaces to centre it (6 px steps)."""
    import glyphs
    caps = [(rows if rows[0] in GIVEN_FIRST else rows[::-1]) if all(rows) else None for rows in party_names()]
    caps[0] = None                                  # the hero: typed name, from the record
    tab, strs = b'', b''
    for rows in caps:
        if rows is None:
            tab += b'\0\0'
            continue
        w = max(map(len, rows))
        enc = [glyphs.encode(' ' * ((w - len(r)) // 2) + r) for r in rows]
        assert max(map(len, enc)) // 2 <= CAPTION_CELLS, f'caption {rows}: over {CAPTION_CELLS} cells'
        tab += (52 + len(strs)).to_bytes(2, 'little')
        strs += enc[0] + b'\r' + enc[1] + b'\0'
    data = tab + strs
    assert len(data) <= LONG_TAB, f'caption table {len(data)} B, room {LONG_TAB}'
    return data


def status_names() -> bytes:
    """STATTAB for namepairs.asm stat_draw: per character id, "given surname" on one row in full letter pairs
    (D27: the Japanese header shows the two names side by side); 0 = the hero's typed name or an incomplete one."""
    import glyphs
    tab, strs = b'', b''
    for k, (sur, giv) in enumerate(party_names()):
        if k == 0 or not (sur and giv):
            tab += b'\0\0'
            continue
        name = f'{sur} {giv}' if sur in GIVEN_FIRST else f'{giv} {sur}'
        enc = glyphs.encode(name)
        assert len(enc) // 2 * 12 <= STATUS_PX, f'status name {name!r}: over {STATUS_PX} px'
        tab += (52 + len(strs)).to_bytes(2, 'little')
        strs += enc + b'\0'
    data = tab + strs
    assert len(data) <= STAT_TAB, f'status name table {len(data)} B, room {STAT_TAB}'
    return data


def split_givens() -> bytes:
    """SPLITTAB for namepairs.asm split_sep: the given-record halves of enemy names split over both records
    ("Kuda|gitsune", event.encode_en), 7 bytes each, then 0. stat_str keeps these in record order (it shows other
    enemies given name first)."""
    import event
    f = ROOT / 'script/en/EVENT.json'
    en = json.loads(f.read_text('utf-8')) if f.exists() else {}
    givens, real = set(), set()
    for m in json.loads((ROOT / 'script/ja/EVENT.json').read_text('utf-8')):
        if m['field'] in ('surname', 'given') and en.get(m['id']):
            b = event.encode_en(m, en[m['id']])
            if isinstance(b, tuple):
                givens.add(b[1])
            elif m['field'] == 'given':
                real.add(b)
    assert not givens & real, 'a split name half equals a real given name: stat_str would not reorder that unit'
    data = b''.join(g.ljust(7, b'\0') for g in sorted(givens)) + b'\0'
    assert len(data) <= 902 - SPLITTAB, f'split name table {len(data)} B, room {902 - SPLITTAB}'
    return data


def unpack(n):
    work = ROOT / f'work/disc{n}'
    if not (work / 'layout.xml').is_file():
        work.mkdir(parents=True, exist_ok=True)
        subprocess.run([MKPSX / 'dumpsxiso.exe', '-x', work / 'tree', '-s', work / 'layout.xml', ROOT / CUE[n]],
                       check=True, capture_output=True)
    return work


MARKER = False      # --marker: untranslated messages show their id (phase 5 marker build)
_ALL = None


def _all():
    """{disc path: bytes} for every changed file on either disc, computed once so both discs share pair codes."""
    global _ALL
    if _ALL is not None:
        return _ALL
    import arc
    import font
    import glyphs
    import scenario as sc
    sp, out, errors = sc.speakers(), {}, []
    f = ROOT / 'script/en/CHOICE.json'
    choice_en = json.loads(f.read_text('utf-8')) if f.exists() else {}

    def enc_choice(cid, _):
        text = choice_en.get(cid) or (cid[-3:] if MARKER else None)
        return None if text is None else glyphs.encode(text)
    cover = []      # (message id, key) for textcover.py: build/strings.tsv
    for sid, path, ents, ti in sc.scripts():
        f = ROOT / 'script/en' / f'{sid}.json'
        en = json.loads(f.read_text('utf-8')) if f.exists() else {}

        def enc(m):
            text = en.get(m.id) or (f'{m.id[-4:]} {sid} marker text' if MARKER else None)
            if text is None:
                return None
            try:
                return sc.encode_en(m, text, sp)
            except ValueError as e:
                errors.append(str(e))
                return None
        old = sc.text_of(ents[ti])
        new = sc.rebuild(old, sid, enc, cover)
        try:
            flow = sc.patch_choices(ents[ti - 1], sid, enc_choice)
        except ValueError as e:
            errors.append(str(e))
            flow = ents[ti - 1]
        if new != old or flow != ents[ti - 1]:
            ents = list(ents)
            ents[ti], ents[ti - 1] = new, flow
            out[path] = arc.build(ents, arc.SECTOR)       # every scenario ARC header is one sector
    import combo
    import event
    import item
    import talk
    tables = [  # (module, script/en name, marker text, encoder)
        (talk, 'TALK', lambda m: m['id'][5:] if m['kind'] == 'choice' else f'{m["id"]} marker',
         lambda m, t: talk.rows_en(m, t, sp)),
        # shortcut: the half-width-kana readings stay Japanese until a screen showing them is found
        (event, 'EVENT', lambda m: None if m['field'].endswith('kana') else m['id'][-4:], event.encode_en),
        (item, 'ITEM', lambda m: f'{m["id"]} marker', item.encode_en),
        (combo, 'COMBO', lambda m: f'{m["id"][6:]} marker', combo.encode_en)]
    for mod, name, marker, encode in tables:
        f = ROOT / 'script/en' / f'{name}.json'
        en = json.loads(f.read_text('utf-8')) if f.exists() else {}
        (ents, _), new = mod.load(), {}
        for m in mod.parse(ents):
            text = en.get(m['id']) or (marker(m) if MARKER else None)
            if m.get('field') == 'tech-kana':
                text = ''       # the status screen's skill list draws this reading over the name: blank it (D26)
            if text is not None:
                try:
                    new[m['id']] = encode(m, text)
                except ValueError as e:
                    errors.append(str(e))
        if new:
            out[mod.PATH] = mod.rebuild(ents, new)
    # picture text last: the table passes above rebuild their ARCs from the original files
    import bgtext
    table = bgtext.patches()
    for n in (1, 2):
        tree = unpack(n) / 'tree'
        for p in sorted((tree / 'DATA').rglob('*.ARC')):
            path = p.relative_to(tree).as_posix()
            data = out.get(path) or p.read_bytes()
            new = bgtext.apply(data, table)
            if new != data:
                out[path] = new
    import emotions
    import exe as exe_str
    f = ROOT / 'script/en/EXE.json'
    en, new, exe = json.loads(f.read_text('utf-8')) if f.exists() else {}, {}, exe_str.load()
    for m in exe_str.parse(exe):
        a = int(m['id'][4:], 16)
        if exe_str.PACKED.get(m['id'], ()) is None or any(lo <= a < hi for lo, hi in exe_str.KEEP_JP):
            continue
        if exe_str.SPEAKERS[0] <= a < exe_str.SPEAKERS[1]:
            text = sp.get(m['text'])        # must equal the speaker tag; untranslated tags stay Japanese
        else:
            # "" blanks a label (save slot 名前); only a missing id stays Japanese
            text = en[m['id']] if m['id'] in en else (exe_str.marker(m) if MARKER else None)
        if text is not None:
            try:
                new[m['id']] = exe_str.encode_en(m, text)
            except ValueError as e:
                errors.append(str(e))
    if errors:
        print(f'{len(errors)} messages left Japanese (overflow):', *errors[:20], sep='\n  ')
    (ROOT / 'build').mkdir(exist_ok=True)
    (ROOT / 'build/overflow.txt').write_text(''.join(e + '\n' for e in errors), 'utf-8')     # romcheck.py fails on it
    names = {k[:9]: i[:i.rindex('-')] for i, k in cover}
    assert len(names) == len({i[:i.rindex('-')] for i, _ in cover}), 'two scripts share a coverage key (cover_key)'
    (ROOT / 'build/strings.tsv').write_text(''.join(f'{i}\t{k}\n' for i, k in cover), 'utf-8', newline='\n')
    captions, cards, status, split = long_names(), card_names(), status_names(), split_givens()  # take pair codes:
                                                                            # before the spare
                                                                            # glyphs go to strings
    emo = [glyphs.pair_code(r) for r in emotions.ROWS]
    # Status Select map record (0x80034F00): 第 + 2-digit number + 話 -> "Ch" + " 1" (話, EXE-80103C8C, is "").
    # 第 is a 3-byte inline copy (not an extracted string), so it gets its pair code here.
    chap = glyphs.encode('Ch')
    assert len(chap) == 2
    import statlabels
    marks = [glyphs.pair_code(g) for g in statlabels.GLYPHS]
    # pair-pool glyphs no pair took this build hold relocated strings (the EXE string pools are full)
    spare =[[font.offset(int.from_bytes(c.encode('cp932'), 'big')), font.SIZE] for c in glyphs.POOL[len(glyphs.PAIRS):]]
    blood_slots, mark_slots, spare = [o for o, _ in spare[-3:]], [o for o, _ in spare[-5:-3]], spare[:-5]
    runs = []
    for o, n in spare:
        if runs and runs[-1][0] + runs[-1][1] == o:
            runs[-1][1] += n
        else:
            runs.append([o, n])
    runs.append(list(font.GREEK_SPARE))
    pairs = len(glyphs.PAIRS)
    font.ORIG, font.WRITES = bytes(exe), []

    def diffed(before, by):
        """Log a black-box stage (string repacker, armips) as its changed runs; romcheck.py checks them against the
        stage's allowed regions. Every other writer logs itself through font.put()."""
        cur = bytes(exe)
        k = 0
        while k < len(cur):
            if cur[k] == before[k]:
                k += 1
                continue
            e = k
            while e < len(cur) and cur[e] != before[e]:
                e += 1
            font.WRITES.append(f'{k:X} {font.ORIG[k:e].hex()} {cur[k:e].hex()} {by}')
            k = e
    exe = bytearray(exe_str.rebuild(exe, new, spare=runs))
    diffed(font.ORIG, 'exe strings')
    assert len(glyphs.PAIRS) == pairs, 'a pair code was taken after its glyph slot went to EXE strings'
    emotions.patch(exe, emo)
    # map menu (0x8003E88C): each row blits this many px of its label, centred in 72; 集合し showed only 集合.
    # One width for every row (the widest label's) left-aligns the labels as a centred block: per-row centring
    # went ragged, as pair cells end in a half-empty cell or a space.
    menu_w = min(72, max((len(new[mid]) // 2 * 12 for mid in exe_str.MAP_MENU if mid in new), default=0))
    for i, mid in enumerate(exe_str.MAP_MENU):
        if mid in new:
            font.put(exe, exe_str.MAP_MENU_WIDTHS - font.EXE_BASE + i, bytes([menu_w]), 'map menu widths')
    # formation help (0x8002B440): the count digit (full width) goes over bytes +0x23/+0x24, the ？ of the
    # Japanese; English "? more" left "? mo5" (kps1). Point both stores at the English "? " cell.
    count = new.get('EXE-80010D18')
    if count:
        k = count.index(b'\r') + 1
        assert count[k:k + 2] == glyphs.pair_code('? ').encode('cp932'), 'formation help row 2 must open with "? "'
        for addr, old, off in ((0x8002B454, 0xA0620023, k), (0x8002B464, 0xA0500024, k + 1)):   # sb v0 / sb s0
            font.put(exe, addr - font.EXE_BASE, (old & ~0xFFFF | off).to_bytes(4, 'little'), 'formation count',
                     expect=old.to_bytes(4, 'little'))
    for addr, old, new in EXE_PATCH:
        font.put(exe, addr - font.EXE_BASE, new.to_bytes(4, 'little'), 'EXE_PATCH', expect=old.to_bytes(4, 'little'))
    font.put(exe, 0x80103C88 - font.EXE_BASE, chap + b'\0', 'chapter label', expect='第\0'.encode('cp932'))
    blood(exe, blood_slots)
    statlabels.patch(exe, marks, mark_slots)
    # the game's non-kanji index table (0x800F5B50: base code, base glyph): Greek Α / Cyrillic А start the regions
    t = 0x800F5B50 - font.EXE_BASE
    for i, (code, region) in ((13, (0x839F, font.SMALL_DIGITS)), (15, (0x8440, font.HALF_REGION))):
        assert int.from_bytes(exe[t + 4 * i:t + 4 * i + 2], 'little') == code
        assert font.NONKANJI + 22 * int.from_bytes(exe[t + 4 * i + 2:t + 4 * i + 4], 'little') == region, hex(code)
    # item card value (namepairs.asm item_digits swaps ０-９ for Α-Κ): the 8-px draw squeezed ０ to "[]", 999 to "g g g"
    for d in range(10):
        font.put(exe, font.SMALL_DIGITS - font.EXE_BASE + d * font.SIZE,
                 font.pack(glyphs.small(['.' + r + '.' for r in glyphs.LATIN[str(d)]])), 'small digits')
    for pair, ch in glyphs.PAIRS.items():
        font.put(exe, font.offset(int.from_bytes(ch.encode('cp932'), 'big')), font.pack(glyphs.pair_rows(pair)),
                 'pair glyphs')
    before = bytes(exe)
    exe = bytearray(name_pairs(exe, captions, cards, status, split))
    diffed(before, 'namepairs.asm')
    (ROOT / 'build').mkdir(exist_ok=True)
    (ROOT / 'build/writes-exe.txt').write_text('\n'.join(font.WRITES) + '\n', 'utf-8')
    out['SLPS_014.32'] = out['SLPS_014.33'] = bytes(exe)
    print(len(glyphs.PAIRS), 'letter pairs of', len(glyphs.POOL))
    left = {t['pix'] for d in out.values() for t in bgtext.tim.scan(d)} & set(table)
    assert not left, f'{len(left)} redrawn pictures back to the original (a pass rebuilt their file after bgtext)'
    _ALL = out
    return out


def changes(n, tree):
    """{disc path ('DATA/A1/S01_1.ARC'): new bytes} for the files this disc holds."""
    return {p: d for p, d in _all().items() if (tree / p).is_file()}


def layout(work, files):
    """The dumped layout with each changed file's source pointed at its built copy."""
    xml = (work / 'layout.xml').read_text(encoding='utf-8')
    xml = xml.replace('source="tree"', f'source="{(work / "tree").as_posix()}"')
    xml = re.sub(r'<license file="tree/', f'<license file="{(work / "tree").as_posix()}/', xml)
    stack, out = [], []
    for line in xml.splitlines():
        m = re.match(r'\s*<dir name="([^"]+)"', line)
        if m:
            stack.append(m.group(1))
        elif re.match(r'\s*</dir>', line):
            stack.pop()
        m = re.match(r'(\s*<file name="([^"]+)")(.*)', line)
        if m and '/'.join(stack + [m.group(2)]) in files:
            line = f'{m.group(1)} source="{files["/".join(stack + [m.group(2)])].as_posix()}"{m.group(3)}'
        out.append(line)
    return '\n'.join(out) + '\n'


def build(n, identity=False):
    work = unpack(n)
    out = ROOT / 'build'
    out.mkdir(exist_ok=True)
    files = {}
    for path, data in ({} if identity else changes(n, work / 'tree')).items():
        f = out / f'files/disc{n}' / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        files[path] = f
    for path, p in ({} if identity else fmv.patched(n)).items():     # FMVs with English text (tools/fmv.py make)
        f = out / f'files/disc{n}' / path
        f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, f)
        files[path] = f
    xml = out / f'disc{n}.xml'
    xml.write_text(layout(work, files), encoding='utf-8')
    name = 'identity' if identity else 'tmgk-en'
    bin_, cue = out / f'{name}-disc{n}.bin', out / f'{name}-disc{n}.cue'
    subprocess.run([MKPSX / 'mkpsxiso.exe', '-y', '-q', '-o', bin_, '-c', cue, xml], check=True, cwd=work)
    if identity:
        with open(bin_, 'rb') as f:
            got = hashlib.file_digest(f, 'sha1').hexdigest()
        assert got == SHA1[n], f'disc {n} identity build differs: {got}'
        print(f'disc {n}: identical')
    print(bin_, len(files), 'files changed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--disc', type=int, choices=(1, 2))
    ap.add_argument('--identity', action='store_true')
    ap.add_argument('--marker', action='store_true', help='untranslated messages show their id (debug only)')
    a = ap.parse_args()
    MARKER = a.marker
    check_rom.check()
    for n in [a.disc] if a.disc else [1, 2]:
        build(n, a.identity)
