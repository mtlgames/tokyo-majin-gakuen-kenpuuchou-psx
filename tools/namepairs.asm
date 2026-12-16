; Typed English names, two letters per cell (docs/re/text.md §Name pairs). Assembled by build.py (armips) into
; the EXE copy; build.py writes the letter table first. From the command line: EXE, REGION (data), CODE (font.py).
; Code k = L*53 + R (L 1-52 = A-Z a-z, R 0-52, 0 = empty right half) is SJIS lead 0xEB + k/188, trail
; 0x40 + k%188 (skipping 0x7F). Its glyph is composed from the 6-px halves at draw time, so a name needs no pair code.
.psx
.open EXE, 0x8000F800

TABLE equ REGION              ; 53 letters x 11 rows, 1 byte per row (pixel x at bit 7-x); letter 0 blank
GLYPH equ REGION + 584        ; 22-byte composed glyph (every caller expands it before the next lookup)

; SJIS -> glyph pointer (a0 = the 2 bytes; 4 callers, all draw at once)
.org 0x8002281C
    j       glyph_hook
    nop

; 12-px string drawer (a0 SJIS ptr, a1 RECT*): half cells, see half_draw
.org 0x80022478
    j       half_draw
    nop

.org 0x8005C80C                 ; item card: jal strcat (label + value), see item_digits
    jal     item_digits

; Two insert functions, each with two paths: grid pages read the char into sp+0x18, table pages (page type 0:
; kana, letters) point a register at it. Name screen (0x8007BC00..): cursor obj+0x578 0-6, surname cells
; obj+0x4F2 + 2c, given cells obj+0x4F9 + 2(c-3), s0 = cursor-3. Six-cell screen (0x8007C2DC): obj+0x52A + 2c.
.org 0x8007BD38
    j       name_insert
    nop
.org 0x8007BF40
    j       name_insert_table
    nop
.org 0x8007C268                 ; name screen cursor++ (move v1, v0 / slti v0, v0, 6), see cursor_hold
    j       cursor_hold
    nop
.org 0x8007C7FC                 ; name screen Del: lbu v0, 0x4EB(a0) / nop, see del_hold
    j       del_hold
    nop
.org 0x8007C6E0                 ; six-cell screen cursor++ (move v1, v0 / slti v0, v0, 6), see cursor_hold
    j       cursor_hold6
    nop
.org 0x8007CD08                 ; six-cell screen Del: lbu v0, 0x4EB(v1) / nop, see del_hold
    j       del_hold6
    nop
.org 0x8007C414
    j       pair_insert
    nop
.org 0x8007C534
    j       pair_insert_table
    nop

.org GLYPH + 24
pair_glyph:
    lbu     v0, 0(a0)
    lbu     t1, 1(a0)           ; load delay: v0 is ready from the next instruction on
    sltiu   t0, v0, 0xEB
    bnez    t0, @@orig
    nop
    move    t9, ra
    jal     decode              ; v0 lead, t1 trail -> v0 = L, v1 = R
    nop
    move    ra, t9
    sll     t3, v0, 3           ; x 11 by shifts: no mult right after decode's mflo/mfhi (R3000 hazard)
    sll     t2, v0, 1
    addu    t3, t3, t2
    addu    t3, t3, v0
    sll     t4, v1, 3
    sll     t2, v1, 1
    addu    t4, t4, t2
    addu    t4, t4, v1
    la      t5, TABLE
    addu    t3, t3, t5          ; left rows
    addu    t4, t4, t5          ; right rows
    la      v0, GLYPH
    move    t6, v0
    addiu   t7, t3, 11
@@row:
    lbu     t0, 0(t3)
    lbu     t1, 0(t4)
    addiu   t3, t3, 1
    addiu   t4, t4, 1
    srl     t2, t1, 6
    or      t0, t0, t2
    sb      t0, 0(t6)
    sll     t1, t1, 2
    sb      t1, 1(t6)
    bne     t3, t7, @@row
    addiu   t6, t6, 2
    jr      ra
    nop
@@orig:
    addiu   sp, sp, -0x18
    j       0x80022824
    sw      ra, 0x14(sp)

; v0 lead (>= 0xEB), t1 trail -> v0 = k / 53, v1 = k % 53
decode:
    addiu   v0, v0, -0xEB
    li      t2, 188
    multu   v0, t2
    addiu   t1, t1, -0x40
    sltiu   t2, t1, 0x40
    xori    t2, t2, 1
    subu    t1, t1, t2
    mflo    v0
    addu    v0, v0, t1
    li      t2, 53
    divu    v0, t2
    mflo    v0
    jr      ra
    mfhi    v1

page_mark:                      ; D45 cards: "1/2" / "2/2" right of the last card (6-px font 0x80026BF0), s1 = OT
    lh      t0, 0x15E8(gp)      ; cursor column = page - 1
    la      a2, @@pages
    sll     t0, t0, 2
    addu    a2, a2, t0
    addiu   a0, zero, 148
    addiu   a1, zero, 212
    move    a3, zero
    addiu   t0, zero, 7
    sw      t0, 0x10(sp)
    jal     0x80026BF0          ; (x, y, str, 0, 7, OT) as the stat strip calls it
    sw      s1, 0x14(sp)
    j       0x80032450          ; 0x8003230C epilogue
    nop
@@pages:
    .asciiz "1/2"
    .asciiz "2/2"

.if . > REGION + 902
    .error "namepairs glyph code overruns the data run"
.endif

.org CODE
name_insert:
    jal     pair_letter
    li      t9, 0x4F2
    lui     a1, 0x8010
    j       0x8007BD40
    lw      a1, 0x54C0(a1)

name_insert_table:              ; a3 = char, replaces the surname / given split
    lbu     v0, 0(a3)
    lbu     v1, 1(a3)
    sb      v0, 0x18(sp)
    sb      v1, 0x19(sp)
    jal     pair_letter
    li      t9, 0x4F2
    addiu   a3, sp, 0x18
    lui     a1, 0x8010
    lw      a1, 0x54C0(a1)
    lui     at, 2
    addu    at, a1, at
    lw      a2, 0x56CC(at)
    nop
    lb      v1, 0x578(a2)
    nop
    slti    v0, v1, 3
    bnez    v0, @@surname
    sll     v0, v1, 1
    j       0x8007C07C
    nop
@@surname:
    j       0x8007BF4C
    nop

pair_insert:
    jal     pair_letter
    li      t9, 0x52A
    lui     v1, 0x8010
    j       0x8007C41C
    lw      v1, 0x54C0(v1)

pair_insert_table:
    lbu     v0, 0(t0)
    lbu     v1, 1(t0)
    sb      v0, 0x18(sp)        ; this path leaves sp+0x18 unused
    sb      v1, 0x19(sp)
    jal     pair_letter
    li      t9, 0x52A
    addiu   t0, sp, 0x18
    sll     a3, s0, 1
    lui     a1, 0x8010
    lw      a1, 0x54C0(a1)
    lui     at, 2
    j       0x8007C53C
    addu    at, a1, at

; the char at sp+0x18: a letter becomes a pair code, merged into the cell under the cursor when cursor_hold kept
; a letter typed just now there (`held`). t9 = first cell's offset (0x4F2 name screen, 0x52A six-cell screen).
; Uses a0-a3, t0-t3, t8, v0, v1.
pair_letter:
    move    t8, ra
    lbu     t0, 0x18(sp)
    lbu     t1, 0x19(sp)
    li      t2, 0x82
    bne     t0, t2, @@done
    addiu   a0, t1, -0x60       ; A-Z 0x8260-79 -> 1-26
    sltiu   t2, a0, 26
    bnez    t2, @@letter
    addiu   a0, a0, 1
    addiu   a0, t1, -0x81 + 27  ; a-z 0x8281-9A -> 27-52
    addiu   t2, a0, -27
    sltiu   t2, t2, 26
    beqz    t2, @@done
    nop
@@letter:
    move    t3, a0              ; L (decode leaves t3 alone)
    lui     a1, 0x8010
    lw      a1, 0x54C0(a1)
    lui     at, 2
    addu    at, a1, at
    lw      a1, 0x56CC(at)      ; entry object
    li      a2, 53
    multu   a0, a2
    lb      a3, 0x578(a1)       ; cursor 0-6 (3 = first given-name cell)
    mflo    a0                  ; k = L*53
    lui     t2, hi(held)
    lb      t2, lo(held)(t2)    ; the cell under the cursor, only when cursor_hold kept a letter typed just now
    addiu   t0, a3, 1           ; there (a default name's lone "u" is overwritten, not merged)
    bne     t2, t0, @@encode
    nop
@@prev:
    sll     t2, a3, 1
    addu    t2, t2, a1
    addu    t2, t2, t9
    li      t0, 0x4F2
    bne     t9, t0, @@cell
    sltiu   t0, a3, 3
    xori    t0, t0, 1
    addu    t2, t2, t0          ; name screen: given cells sit one byte further (7-byte name records)
@@cell:
    lbu     v0, 0(t2)
    lbu     t1, 1(t2)
    move    a2, t2              ; the previous cell (decode leaves a2 alone)
    sltiu   t0, v0, 0xEB
    bnez    t0, @@encode
    nop
    jal     decode
    nop
    bnez    v1, @@encode        ; previous cell already holds two letters
    nop
    sll     t0, v0, 6           ; merge: k = prev L*53 + L, written into the previous cell (53 = 64 - 8 - 2 - 1)
    sll     t2, v0, 3
    subu    t0, t0, t2
    sll     t2, v0, 1
    subu    t0, t0, t2
    subu    t0, t0, v0
    addu    a0, t0, t3
    sb      zero, 0(a2)         ; an empty cell takes a plain draw, not the overwrite animation (which kept the
    sb      zero, 1(a2)         ; old glyph on screen)
    sb      a3, 0x578(a1)       ; the insert's cursor++ brings it back
    li      t0, 0x4F2
    bne     t9, t0, @@encode
    move    s0, a3
    addiu   s0, a3, -3          ; name screen: s0 = cursor - 3
@@encode:
    li      t2, 188
    divu    a0, t2
    mflo    t0
    mfhi    t1
    addiu   t0, t0, 0xEB
    sltiu   t2, t1, 0x3F
    xori    t2, t2, 1
    addu    t1, t1, t2
    addiu   t1, t1, 0x40
    sb      t0, 0x18(sp)
    sb      t1, 0x19(sp)
@@done:
    jr      t8
    nop

; EXP bar width (D31, exp_wide): v0 = exp -> v1 = 68 * exp, or 112 * exp for the battle panel. Uses t1, t2.
exp_scale:
    lui     t1, hi(EXPW)
    lw      t1, lo(EXPW)(t1)
    sll     v1, v0, 4
    addu    v1, v1, v0
    addiu   t2, zero, 0x44
    beq     t1, t2, @@ret
    sll     v1, v1, 2
    sll     v1, v0, 3
    subu    v1, v1, v0
    sll     v1, v1, 4
@@ret:
    jr      ra
    nop
.if . > CODE + 550
    .error "namepairs code overruns its glyph run"
.endif

; Portrait caption (docs/re/text.md §Name containers, D21). 0x80041664 builds surname + 　 + given from the
; 7-byte records (long names there are condensed strips) and draws it in one row, which ran over the right unit
; column. Its draw call goes through long_draw12: characters 1-25 draw a prebuilt two-row caption (full letter
; pairs, surname CR given, rows centred by build.long_names); the hero's typed name is copied with 　 -> CR.
; build.py EXE_PATCH clears and shows 24 rows. LONGTAB: 26 u16 LE offsets from LONGTAB (0 = typed name), then
; the NUL-terminated captions.
LONGBUF equ LONG + 240          ; typed name: 3 + 3 cells, CR, NUL
LONGTAB equ LONG + 256

.org 0x800416FC                 ; jal 0x80021E54 (draw string, 12-px cells)
    jal     long_draw12

; Hometown screen: every prefecture but the 4-kanji ones (index 0x11/0x20/0x2E, 神奈川/和歌山/鹿児島) was nudged
; right to centre 3 kanji: list +6 px (English overran the red cursor box), input box VRAM u +1. English: no nudge.
.org 0x80085140                 ; addiu s4, zero, 6 (cursor item)
    addiu   s4, zero, 0
.org 0x80085318                 ; addiu s4, zero, 6 (list items)
    addiu   s4, zero, 0
.org 0x80084840                 ; addiu s0, zero, 1 (chosen hometown in the input box)
    addiu   s0, zero, 0
.org 0x80087948                 ; addiu s0, zero, 1 (same, screen init)
    addiu   s0, zero, 0

.org 0x8004DFA8                 ; battle panel: jal 0x8004E83C (EXP row)
    jal     exp_wide
.org 0x8004E8C4                 ; sll v1, v0, 4 / addu v1, v1, v0 / sll v1, v1, 2   (68 * exp)
    jal     exp_scale
    nop
    nop
.org 0x8004E964                 ; addiu a3, zero, 0x44 (the next instruction runs in the delay slot)
    jal     exp_back

; Wide unit cards (formation screen, D22; docs/re/text.md §Name containers). Plates 104 -> 136 px, right column
; x 208 -> 176; the stats move right 32 px, the name area becomes x+9..x+63 (build.CARD_PX) in 12-px letters.
; The portrait (96 px) and its caption / club name sit over the column the cursor is NOT in.
.org 0x8002B588                 ; card name VRAM u (px) = 24 * slot -> 60 * slot (5 cells)
    sll     v0, v1, 4           ; sll v0, v1, 1
    subu    v0, v0, v1          ; addu v0, v0, v1
    sll     v0, v0, 2           ; sll v0, v0, 3
.org 0x8002B5C0
    addiu   t0, zero, 0x88      ; plate w 0x68
.org 0x8002B5E4
    addiu   t0, zero, 0x88      ; plate w 0x68 (slide-in start rect)
.org 0x8002B610                 ; stone texture u = rand() % 128 -> % 64: u + 136 stays inside the texture
    sra     v0, v0, 6
    addiu   v0, v1, 0x3F
    sra     v0, v0, 6
    sll     v0, v0, 6
.org 0x8002B6A8
    addiu   s6, s6, 0           ; column step 0xC8 (D45: one column, the cursor's; Left / Right flip it)
; D45: draw only the cursor column's 13 plates (0x8003230C draw branch; plates 0x48 B, column 1 from plate 13).
; Hidden plates skip their slide-in step too and play it on the first flip.
.org 0x80032410
    lw      s2, 0x15F0(gp)      ; plates
    lh      v0, 0x15E8(gp)      ; cursor column
    addiu   s0, zero, 13
    beqz    v0, @@plate
    nop
    addiu   s2, s2, 13 * 0x48
@@plate:
    move    a0, s2
    lui     a1, 0x8003
    addiu   a1, a1, 0x1E78
    jal     0x8001F950
    move    a2, s1
    addiu   s0, s0, -1
    bnez    s0, @@plate
    addiu   s2, s2, 0x48
    j       page_mark           ; then 0x80032450 (epilogue)
    nop
; D45: Plan / Stat / Back menu (state 1) and the activity panel (state 3) sat in the old column gap (x 0x73,
; 90 px); now centred over the portrait in the free right half (x 144-320): +72 px.
.org 0x8002C0C8
    addiu   s5, zero, 0x77 + 72 ; menu labels
.org 0x8002C15C
    addiu   a0, a0, 0x76 + 72   ; menu highlight
.org 0x8002C160
    addiu   a0, zero, 0x73 + 72 ; menu box
.org 0x8002C39C
    addiu   a1, zero, 0x76 + 72 ; L1 icon
.org 0x8002C3AC
    addiu   a1, zero, 0xBB + 72 ; R1 icon
.org 0x8002C4D0
    addiu   s5, zero, 0x7B + 72 ; activity labels
    addiu   s4, zero, 0x73 + 72 ; activity icons
.org 0x8002C598
    addiu   a0, a0, 0x74 + 72   ; activity highlight
    addiu   a0, zero, 0x73 + 72 ; activity box
; the stat-change strip under it (y 0x2F..): every x is an "addiu a0, zero, x"
.macro shift_a0, addr, x
.org addr
    addiu   a0, zero, x + 72
.endmacro
shift_a0 0x8002C62C, 0x75       ; activity name
shift_a0 0x8002C66C, 0x87       ; stat icons
shift_a0 0x8002C690, 0xB7
shift_a0 0x8002C6B4, 0x87
shift_a0 0x8002C6DC, 0x9F
shift_a0 0x8002C710, 0xB7
shift_a0 0x8002C734, 0x90       ; +n / -n values
shift_a0 0x8002C780, 0xC0
shift_a0 0x8002C7CC, 0x90
shift_a0 0x8002C818, 0xA8
shift_a0 0x8002C864, 0xC0
shift_a0 0x8002C8B0, 0x73       ; strip box
; OT (ClearOTagR, s6 = entry 1): the portrait stays in its entry 51 (0x8002B8CC addiu v0, s6, 0xC8). D23 had
; moved it to entry 1 over the cards, which also put it over the chat text; with D45 it no longer meets the cards.
; The caption and club name (entry 1, inside the portrait) move to entry 0.
.org 0x8002B8D0
    jal     portrait_at         ; jal 0x800328F4 (portrait at x 0x70)
.org 0x8002B93C
    jal     caption_mid         ; move s2, v0
    move    s2, v0              ; addiu s4, zero, 0x140 (caption / club name centre * 2)
.org 0x8002B97C
    nop                         ; sw s6, 0x18(sp): caption_mid stores the OT arg
.org 0x8002BA20
    nop                         ; sw s6, 0x18(sp)
; D25: the two-row caption ran 12 px under the portrait (y 60..220); both rows now end on its bottom edge.
.org 0x8002B954
    addiu   a1, zero, 0xC4      ; caption y 0xD0
.org 0x8002B9F4
    addiu   a1, zero, 0xB6      ; club name y 0xC2 (state 3, above the caption)
; D25: the "n/m" count (0x800331B0, 16x12 sprites) sat at y 24 from x 132 to 202, over the right column.
; Now stacked in the 32 px column gap above the portrait: n at y 16, "/" at y 30, m at y 44.
.org 0x80033320
    addiu   a1, zero, 0x92      ; n tens x 0x84
    addiu   a2, zero, 0x10      ; y 0x18
.org 0x80033424
    addiu   a1, zero, 0x9E      ; n units x 0x90
    addiu   a2, zero, 0x10
.org 0x80033520
    addiu   a1, zero, 0x98      ; slash x 0xA0
    addiu   a2, zero, 0x1E
.org 0x800335D4
    addiu   a1, zero, 0x92      ; m tens x 0xAE
    addiu   a2, zero, 0x2C
.org 0x800336CC
    addiu   a1, zero, 0x9E      ; m units x 0xBA
    addiu   a2, zero, 0x2C
.org 0x8003209C
    addiu   a0, zero, 54        ; name area 0x18
.org 0x800320C8
    addiu   s3, s6, 0x40        ; HP / fist icons x+0x20
.org 0x80032114
    addiu   s2, s6, 0x48        ; numbers x+0x28
.org 0x80032190
    addiu   a0, s6, 0x5A        ; icons x+0x3A
.org 0x800321DC
    addiu   a0, s6, 0x62        ; numbers x+0x42
.org 0x800321F4
    addiu   s3, s6, 0x74        ; icons x+0x54
.org 0x8003223C
    addiu   s2, s6, 0x7C        ; numbers x+0x5C
.org 0x800322CC
    addiu   a2, zero, 0x88      ; cursor highlight w 0x68
.org 0x8003237C                 ; card name VRAM x = 0x280 + 6 * slot -> 15 * slot (halfwords)
    sll     v0, v1, 4           ; sll v0, v1, 1
    subu    v0, v0, v1          ; addu v0, v0, v1
    nop                         ; sll v0, v0, 1
.org 0x800323D4
    jal     card_name           ; jal 0x80021D74 (8-px cells)
.org 0x800323DC
    nop                         ; sll v0, v0, 3: card_name returns the width

; "Must take part" box (formation state 0, 0x8002BA50 case): the forced units' tags were 8-px strips in 28 px
; plates, 6 a row, box 188 px at x 66. Now the card names (12-px pairs, <= 54 px) in 58 px plates, 4 a row at a
; 63 px pitch, box 256 px at x 32. Tag VRAM: u = 60 * i (4 a row), v 0x24 + 16 * row (was u 24 * i + 144 * row).
.org 0x8002BD60
    addiu   a0, zero, 0x24      ; text sprite x 0x46
.org 0x8002BE04
    sra     v0, s3, 2           ; VRAM x = 0x1C0 + u / 4
    addiu   v0, v0, 0x1C0
    sh      v0, 0x20(sp)
    sll     v0, s5, 4
    addiu   v0, v0, 0x124       ; VRAM y = 0x124 + 16 * row
    sh      v0, 0x22(sp)
    nop
    nop
    nop
    nop
    nop
    nop
.org 0x8002BE5C
    jal     tag_name            ; jal 0x80021D74 (8-px cells)
.org 0x8002BE64
    nop                         ; sll v0, v0, 3: tag_name returns the width
.org 0x8002BE84
    sll     t3, s5, 4           ; sll v0, v0, 4
    move    v0, s3              ; addu v0, s3, v0: sprite u
    addiu   s3, s3, 60          ; u step 0x18
    sll     s0, s4, 6           ; x step 31 -> 63
.org 0x8002BEA0
    addiu   v0, t3, 0x24        ; sprite v 0x24 (+ 16 * row)
.org 0x8002BEB8
    addiu   t2, zero, 0x20      ; box x 0x42
.org 0x8002BEC8
    addiu   a0, zero, 0x3A      ; centre in 58 px (0x1C)
.org 0x8002BEF8
    addiu   a2, zero, 0x3A      ; plate w 0x1C
.org 0x8002BF1C
    addiu   t2, zero, 4         ; tags a row 6
.org 0x8002BF50                 ; "must take part" x = box + 4 + 30 * tags -> 63 * tags
    sll     a0, s4, 6
    subu    a0, a0, s4
    nop
.org 0x8002BF60
    addiu   t3, zero, 0x20      ; box x 0x42
.org 0x8002BFB0
    addiu   a0, zero, 0x20      ; box x 0x42
.org 0x8002BFC0
    addiu   a2, zero, 0x100     ; box w 0xBC

; Save slot name line (0x80027B78 builds 名前　 + surname + 　 + given into the card header +0x1F): its 8-px cells
; squeezed the letter pairs (N read as H). The label is dropped (EXE-80103B28 = "") and the line drawn in 12-px
; cells, on the save screen and in the load list.
.org 0x80027BA0                 ; D13 given name first: strcat given (record +8), 　, then surname (+1)
    addiu   a1, a1, 8           ; addiu a1, a1, 1
.org 0x80027BC4
    addiu   a1, a1, 1           ; addiu a1, a1, 8
.org 0x80027BE0
    jal     0x80021E54          ; jal 0x80021D74 (8-px cells)
.org 0x80027F8C
    jal     0x80021E54

CARDTAB equ CARDS + 192        ; build.card_names: 25 x (width px, letter pairs + NUL, 11 B)

.org CARDS
tag_name:                       ; "must take part" tags: record = [0x80105454] + s7 (fills the lw delay below)
    lw      t0, 0x19FC(gp)      ; 0x80105454 (gp 0x80103A58)
    b       name12
    addu    t0, t0, s7
card_name:                      ; a0 name (record +1 or +8), a1 RECT*, [s1-8] the character record -> v0 width
    lw      t0, -8(s1)
name12:                         ; t0 = the character record
    addiu   sp, sp, -8
    lbu     t0, 0x59(t0)
    sw      ra, 0(sp)
    beqz    t0, @@typed         ; the hero: typed name
    sll     t2, t0, 3
    sll     t0, t0, 2
    addu    t2, t2, t0          ; id * 12
    la      t1, CARDTAB - 12
    addu    t2, t2, t1
    lbu     t3, 0(t2)
    nop
    beqz    t3, @@typed
    nop
    sw      t3, 4(sp)
    jal     0x80021E54
    addiu   a0, t2, 1
    b       @@ret
    lw      v0, 4(sp)
@@typed:
    jal     0x80021E54
    nop
    sll     v1, v0, 1
    addu    v0, v1, v0
    sll     v0, v0, 2           ; cells * 12
@@ret:
    lw      ra, 0(sp)
    nop
    jr      ra
    addiu   sp, sp, 8

PORTRAIT_X equ 184             ; D45: centred in the free right half (x 144-320), the cards' column is always left

portrait_at:                    ; a0 = portrait x
    j       0x800328F4
    addiu   a0, zero, PORTRAIT_X

caption_mid:                    ; s4 = 2 * the portrait's centre x (caption and club name centre on it)
    addiu   t0, s6, -4          ; OT entry 0 for both sprite copies (7-arg calls only read sp+0x18)
    sw      t0, 0x18(sp)
    jr      ra
    addiu   s4, zero, 2 * (PORTRAIT_X + 48)
.if . > CARDTAB
    .error "card code overruns its table"
.endif

.org LONG
long_draw12:                    ; a0 string, a1 RECT*, s2 the character record; tail-calls the draw
    nop
    addiu   t1, zero, 16        ; size arg (s1 in 0x80041664): 16 = status header and battle info panel (EXE_PATCH)
    beq     s1, t1, stat_draw
    lbu     t0, 0x59(s2)        ; character id
    la      t1, LONGTAB
    sll     t0, t0, 1
    addu    t0, t0, t1
    lbu     t2, 0(t0)
    lbu     t3, 1(t0)
    nop
    sll     t3, t3, 8
    or      t2, t2, t3
    beqz    t2, @@typed
    nop
    j       0x80021E54
    addu    a0, t1, t2
@@typed:
    j       hero_caption
    nop

; Battle info panel EXP bar (D31): 0x8004E83C draws it 68 px wide for the panel and the status screen; the panel's
; call goes through exp_wide, which sets EXPW to 112 for that call (exp_scale / exp_back read it).
.align 4
EXPW:
    .word   0x44
EXPSAVE:
    .word   0
exp_wide:                       ; args and stack as 0x8004E83C (reads 0x10(sp) as 0x68 after its frame)
    la      t0, EXPW
    addiu   t1, zero, 0x70
    sw      t1, 0(t0)
    sw      ra, 4(t0)           ; not in the jal's delay slot: ra already holds the new return address there
    jal     0x8004E83C
    nop
    la      t0, EXPW
    addiu   t1, zero, 0x44
    sw      t1, 0(t0)
    lw      ra, 4(t0)
    nop                         ; load delay: jr would read the stale ra
    jr      ra
    nop
.if . > LONGBUF
    .error "long_draw12 overruns its buffer"
.endif

; Status screen header (D27; build.py EXE_PATCH points its caption at VRAM y 128): one row "given surname", like the
; Japanese's two side-by-side names. STATTAB (build.status_names): 26 u16 LE offsets from STATTAB (0 = the typed
; name), then the NUL-terminated names. The hero's "surname　given" from 0x80041664 is reordered into STATBUF.
; stat_str only picks the string (stat_draw, in the UL run, draws it; the unit list's scrolling name uses it too).
STATBUF equ STAT + 256          ; given (6 B) + 　 + surname (6 B) + NUL
STATTAB equ STAT + 272
SPLITTAB equ LONG + 704         ; build.split_givens: given halves of split enemy names ("Kuda|gitsune", "Black
                                ; Dragon"), kept in record order; 7 B each (NUL-padded), then a 0 byte

.org STAT
stat_str:                       ; a0 "surname　given", t8 the character record -> a0 the name to draw. Uses t0-t6.
    lbu     t0, 0x59(t8)
    la      t1, STATTAB
    sltiu   t3, t0, 26          ; enemies (battle panel, D31) have ids past the table: reorder their record
    beqz    t3, @@typed
    move    t4, a0
    sll     t0, t0, 1
    addu    t0, t0, t1
    lbu     t2, 0(t0)
    lbu     t3, 1(t0)
    nop
    sll     t3, t3, 8
    or      t2, t2, t3
    beqz    t2, @@typed
    move    t4, a0
    jr      ra
    addu    a0, t1, t2
@@typed:                        ; t4 -> the 　 (2-byte codes)
    lbu     t0, 0(t4)
    lbu     t1, 1(t4)
    beqz    t0, stat_plain
    xori    t0, t0, 0x81
    xori    t1, t1, 0x40
    or      t0, t0, t1
    beqz    t0, split_sep       ; at the 　: no given name, or a split one: stat_plain; else stat_reorder
    nop
    b       @@typed
    addiu   t4, t4, 2
stat_plain:
    jr      ra
    nop
stat_reorder:
    la      t5, STATBUF
    addiu   t6, t4, 2
@@given:
    lbu     t0, 0(t6)
    addiu   t6, t6, 1
    beqz    t0, @@space
    nop
    sb      t0, 0(t5)
    b       @@given
    addiu   t5, t5, 1
@@space:                        ; a given ending in a half code already ends in 6 px of blank: no 　 after it
    move    t3, ra              ; ("Tatsuma  Hiyuu" had 18 px between, kps1)
    jal     is_half
    nop
    move    ra, t3
    beqz    t0, @@nosep
    addiu   t0, zero, 0x81
    sb      t0, 0(t5)
    addiu   t0, zero, 0x40
    sb      t0, 1(t5)
    addiu   t5, t5, 2
@@nosep:
    move    t6, a0
@@surname:
    beq     t6, t4, @@end
    lbu     t0, 0(t6)
    nop
    sb      t0, 0(t5)
    addiu   t6, t6, 1
    b       @@surname
    addiu   t5, t5, 1
@@end:
    sb      zero, 0(t5)
    la      a0, STATBUF
    jr      ra
    nop
.if . > STATBUF
    .error "stat_str overruns its buffer"
.endif

; Battle unit list (D41; docs/re/text.md §Battle unit list). The list (0x8003713C) draws every row each frame: the
; name with 0x80021D74 (8-px cells) into VRAM (0x1C0, 0x10C + 12 * row), then a sprite centred in a 26 px field
; (0x80026AEC). ul_name draws every row's stat_str full name in 12-px cells into the free column (0x1F4-0x1FF) of
; the same texture page, 4 cells (48 px) a VRAM row, and returns its cells; ul_sprite shows a 26 px window over it.
; Other rows: at the row's own y (s3), only its first 4 cells shown (its 2nd/3rd rows land on the next rows' y, which
; draw later; the header owns y 0x100-0x10B). Cursor row (caller 0x48(sp) = 7): all at y 0x188-0x1AB, and the
; window pauses, scrolls 1 px every 2 frames to the end, pauses, and starts again.
ULVAR equ UL + 844              ; +4 frame count, +8 the record shown (to 856 of the run's 858 B)
UL_X equ 0x1F4                  ; VRAM halfwords; texture page x 0x1C0, so u = 4 * (0x1F4 - 0x1C0) = 208
UL_Y equ 0x188
UL_FIELD equ 24                 ; of the 26 px plate: 4 whole 6-px letters (26 cut a 5th: "Kyou:", kps1)
UL_PAUSE equ 60

.org 0x800376FC
    jal     ul_name             ; jal 0x80021D74
.org 0x80037754
    jal     ul_sprite           ; jal 0x80026AEC

.org UL
stat_draw:                      ; long_draw12's size-16 path (status header, battle info panel)
    move    t7, ra
    jal     stat_str
    move    t8, s2
    j       0x80021E54
    move    ra, t7

split_sep:                      ; stat_str at the 　 (t4): enemies are reordered given first, except none / split
    lbu     t0, 2(t4)
    la      t1, SPLITTAB
    beqz    t0, stat_plain      ; no given name ("Thug　"): as is
    nop
@@entry:
    lbu     t2, 0(t1)
    addiu   t5, t4, 2
    beqz    t2, stat_reorder    ; not a split name
    move    t6, t1
@@cmp:
    lbu     t2, 0(t6)
    lbu     t3, 0(t5)
    addiu   t6, t6, 1
    bne     t2, t3, @@next
    addiu   t5, t5, 1
    bnez    t2, @@cmp
    nop
    j       stat_plain          ; "Kuda　gitsune": record order
    nop
@@next:
    b       @@entry
    addiu   t1, t1, 7

ul_name:                        ; a0 name, a1 RECT*; caller: s0 the unit record, s3 row y, 0x48(sp) 7 on the cursor row
    lhu     t0, 0x48(sp)
    la      t1, ULVAR
    beqz    t0, @@same
    lw      t0, 8(t1)
    nop
    beq     t0, s0, @@same
    nop
    sw      s0, 8(t1)
    sw      zero, 4(t1)         ; another unit: scroll from the start
@@same:                         ; frame: 0x10 RECT, 0x18 "surname　given" (6 + 2 + 6 + NUL), 0x2C the name in rows
    addiu   sp, sp, -0x50       ; of 4 cells (9 cells + 2 CR + NUL)
    sw      ra, 0x4C(sp)
    addiu   t5, sp, 0x18
    addiu   t6, s0, 1
@@sur:
    lbu     t0, 0(t6)
    addiu   t6, t6, 1
    beqz    t0, @@sur_end
    nop
    sb      t0, 0(t5)
    b       @@sur
    addiu   t5, t5, 1
@@sur_end:
    lbu     t0, 8(s0)
    addiu   t6, s0, 8
    beqz    t0, @@nul           ; no given name ("Thug"): no trailing
    addiu   t0, zero, 0x81
    sb      t0, 0(t5)
    addiu   t0, zero, 0x40
    sb      t0, 1(t5)
    addiu   t5, t5, 2
@@giv:
    lbu     t0, 0(t6)
    addiu   t6, t6, 1
    sb      t0, 0(t5)
    bnez    t0, @@giv
    addiu   t5, t5, 1
@@nul:
    sb      zero, 0(t5)
    addiu   a0, sp, 0x18
    jal     stat_str
    move    t8, s0
    addiu   t5, sp, 0x2C
    move    t2, zero            ; cells
@@cell:
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    beqz    t0, @@rows
    andi    t3, t2, 3
    bnez    t3, @@put
    nop
    beqz    t2, @@put
    addiu   t3, zero, 0x0D      ; CR before cells 4, 8
    sb      t3, 0(t5)
    addiu   t5, t5, 1
@@put:
    sb      t0, 0(t5)
    sb      t1, 1(t5)
    addiu   t5, t5, 2
    addiu   a0, a0, 2
    b       @@cell
    addiu   t2, t2, 1
@@rows:
    sb      zero, 0(t5)
    sw      t2, 0x48(sp)        ; cells, returned (the caller makes the RECT w cells * 8)
    addiu   a0, sp, 0x10
    lhu     t1, 0x98(sp)        ; the caller's 0x48: cursor row
    move    t0, s3
    beqz    t1, @@y
    nop
    addiu   t0, zero, UL_Y
@@y:
    sh      t0, 2(a0)
    addiu   t0, zero, UL_X
    sh      t0, 0(a0)
    li      t0, (36 << 16) | 12 ; 3 rows x 48 px
    sw      t0, 4(a0)
    move    a1, zero
    move    a2, zero
    jal     0x800B5948          ; ClearImage
    move    a3, zero
    addiu   a0, sp, 0x2C
    jal     0x80021E54
    addiu   a1, sp, 0x10        ; x, y as cleared
    lw      ra, 0x4C(sp)
    lw      v0, 0x48(sp)
    jr      ra
    addiu   sp, sp, 0x50

ul_sprite:                      ; 0x80026AEC's args (a0 x, a1 y, a2 RECT*, a3, 3 on the stack); caller s4 = row x
    addiu   sp, sp, -0x40
    sw      ra, 0x3C(sp)
    lw      t0, 0x50(sp)        ; the caller's stack args (its 0x10-0x18)
    lw      t1, 0x54(sp)
    lw      t2, 0x58(sp)
    sw      t0, 0x10(sp)
    sw      t1, 0x14(sp)
    sw      t2, 0x18(sp)
    sw      a1, 0x28(sp)
    sw      a3, 0x2C(sp)
    lhu     t4, 4(a2)           ; ul_name's cells * 8
    lhu     t1, 0x88(sp)        ; the caller's 0x48: cursor row
    sw      s3, 0x1C(sp)        ; the name's VRAM y
    beqz    t1, @@slot
    addiu   t0, zero, UL_Y
    sw      t0, 0x1C(sp)
@@slot:
    srl     t4, t4, 3
    sll     t0, t4, 3
    sll     t4, t4, 2
    addu    t4, t0, t4          ; width px (shortcut: a last half-empty cell scrolls 6 blank px)
    la      t3, ULVAR
    lw      t5, 4(t3)           ; frames on this unit
    addiu   t6, t4, -UL_FIELD   ; scroll distance
    blez    t6, @@centre
    move    t7, zero            ; offset
    beqz    t1, @@field         ; other rows: the start of the name
    addiu   t0, t5, 1
    sw      t0, 4(t3)
    addiu   t7, t5, -UL_PAUSE
    bgez    t7, @@go
    sra     t7, t7, 1
    move    t7, zero
@@go:
    slt     t0, t6, t7
    beqz    t0, @@lap
    nop
    move    t7, t6              ; hold at the end
@@lap:
    sll     t0, t6, 1
    addiu   t0, t0, 2 * UL_PAUSE
    slt     t0, t5, t0
    bnez    t0, @@field
    nop
    sw      zero, 4(t3)
@@field:
    addiu   t4, zero, UL_FIELD
@@centre:                       ; x = s4 + 2 + (26 - shown) / 2
    addiu   t0, zero, UL_FIELD
    subu    t0, t0, t4
    sra     t0, t0, 1
    addiu   t0, t0, 2
    addu    t0, s4, t0
    sw      t0, 0x30(sp)
    sw      t4, 0x34(sp)        ; px left to show
    sw      t7, 0x38(sp)
@@piece:                        ; the window may span two 48 px rows: one sprite each
    lw      t7, 0x38(sp)
    lw      t4, 0x34(sp)
    addiu   t1, zero, 48
    divu    t7, t1
    mflo    t2                  ; row
    mfhi    t3                  ; u in the row
    subu    t5, t1, t3
    slt     t0, t4, t5
    beqz    t0, @@w
    nop
    move    t5, t4
@@w:
    addiu   t0, t3, 4 * (UL_X - 0x1C0)
    sh      t0, 0x20(sp)
    sll     t0, t2, 3
    sll     t2, t2, 2
    addu    t0, t0, t2
    lw      t2, 0x1C(sp)
    nop
    addu    t0, t0, t2
    sh      t0, 0x22(sp)
    sh      t5, 0x24(sp)
    addiu   t0, zero, 11
    sh      t0, 0x26(sp)
    addu    t7, t7, t5
    sw      t7, 0x38(sp)
    subu    t4, t4, t5
    sw      t4, 0x34(sp)
    lw      a0, 0x30(sp)
    nop
    addu    t0, a0, t5
    sw      t0, 0x30(sp)
    lw      a1, 0x28(sp)
    addiu   a2, sp, 0x20
    jal     0x80026AEC
    lw      a3, 0x2C(sp)
    lw      t4, 0x34(sp)
    nop
    bgtz    t4, @@piece
    nop
    lw      ra, 0x3C(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x40
.if . > ULVAR
    .error "unit list code overruns its variables"
.endif

; Full-width digits (FUN_80022590 numbers: "Turn １０", AP warning, Config) sit at x 2-7 of their 12-px cell, so two
; read "1 0" (playtest 2026-12-11). In the 12-px string drawer (0x80022478, returns to 0x800224A8) a digit followed
; by a digit moves 3 px right, one after a digit 2 px left: a pair touches, a middle digit stays put.
.org DIGITS
digit_glyph:
    lbu     v0, 0(a0)
    lbu     t1, 1(a0)
    li      t0, 0x800224A8
    bne     ra, t0, pair_glyph
    li      t0, 0x82
    bne     v0, t0, pair_glyph
    addiu   t2, t1, -0x4F
    sltiu   t2, t2, 10
    beqz    t2, pair_glyph
    lbu     t3, 2(a0)           ; next char
    lbu     t4, 3(a0)
    xori    t3, t3, 0x82
    sltiu   t3, t3, 1
    addiu   t4, t4, -0x4F
    sltiu   t4, t4, 10
    and     t5, t3, t4          ; t5 = next is a digit
    lbu     t3, -2(a0)          ; previous char (a CR in between leaves a trail of 0x0D: not a digit)
    lbu     t4, -1(a0)
    xori    t3, t3, 0x82
    sltiu   t3, t3, 1
    addiu   t4, t4, -0x4F
    sltiu   t4, t4, 10
    and     t6, t3, t4          ; t6 = previous is a digit
    j       long_run            ; HALF run (no room here): alone, in the middle or in a long run: as drawn
    nop
digit_kern:
    addiu   sp, sp, -0x30       ; our 0x18 frame + the original lookup's (its prologue, replaced by the j, inline)
    sw      ra, 0x2C(sp)
    sw      t5, 0x28(sp)
    jal     0x80022824
    sw      ra, 0x14(sp)        ; delay slot: its saved ra = our return point; it pops its 0x18 on return
    lw      t5, 0x10(sp)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    la      t6, GLYPH
    addiu   t8, v0, 22
@@row:
    lbu     t0, 0(v0)
    lbu     t1, 1(v0)
    sll     t0, t0, 8
    or      t0, t0, t1
    beqz    t5, @@put
    sll     t1, t0, 2           ; after a digit: 2 px left
    srl     t1, t0, 3           ; before a digit: 3 px right
@@put:
    srl     t0, t1, 8
    sb      t0, 0(t6)
    sb      t1, 1(t6)
    addiu   v0, v0, 2
    bne     v0, t8, @@row
    addiu   t6, t6, 2
    la      v0, GLYPH
    jr      ra
    nop

; Hero portrait caption (long_draw12, typed name): the record holds surname 　 given; draw given CR surname (D13,
; as build.long_names does for the cast). No full-width space: drawn as recorded.
hero_caption:
    move    t6, a0
@@find:
    lbu     t0, 0(t6)
    lbu     t1, 1(t6)
    beqz    t0, @@plain
    addiu   t6, t6, 2
    xori    t0, t0, 0x81
    xori    t1, t1, 0x40
    or      t0, t0, t1
    bnez    t0, @@find
    move    t9, ra
    la      t5, LONGBUF
    jal     @@copy              ; given: after the space
    move    t7, t6
    addiu   t0, zero, 0x0D
    sb      t0, 0(t5)
    addiu   t5, t5, 1
    jal     @@copy              ; surname: up to the space
    move    t7, a0
    sb      zero, 0(t5)
    move    ra, t9
    la      a0, LONGBUF
@@plain:
    j       0x80021E54
    nop
@@copy:                         ; t7 -> t5 up to a NUL or a full-width space
    lbu     t0, 0(t7)
    lbu     t1, 1(t7)
    beqz    t0, @@ret
    xori    t2, t0, 0x81
    xori    t3, t1, 0x40
    or      t2, t2, t3
    beqz    t2, @@ret
    sb      t0, 0(t5)           ; on the space too: the CR / NUL written after each copy goes over it
    sb      t1, 1(t5)
    addiu   t7, t7, 2
    b       @@copy
    addiu   t5, t5, 2
@@ret:
    jr      ra
    nop
.if . > DIGITS + 374
    .error "digit kerning code overruns its glyph run"
.endif

; Half cells (playtest kps1, High 1): a typed name with an odd letter count ends in a one-letter cell, and the
; literal before a name variable is padded to whole cells, so "Hey, {pn}!" drew "Hey,  Hiyuu !". A half cell is a
; name code with an empty right half (k % 53 == 0: a name's odd last letter, or glyphs.encode's half space / letter
; before a variable, k = 0 / L * 53). From a half cell on, each glyph is drawn 6 px left: its left half fills the
; open half of the current cell, its right half opens the next cell (carry). Another half cell closes the gap.
; The phase lives while the same RECT is where the last call left it (a new row or message moves it: phase 0, and
; the saved state is dropped).
; State: +0 RECT*, +4 x, +6 y (h), +8 phase, +12 glyph override (glyph_hook returns it once), +16 carry, +38 A,
; +60 behind (cells the text runs short of the chars drawn), +64 blank glyph. Calls in step with nothing behind
; take the game's path and leave the state alone (another RECT's text between two dialogue chars keeps it).
.org HALF
    .fill 88
.org HALF + 88
glyph_hook:                     ; 0x8002281C
    la      t0, HALF
    lw      v0, 12(t0)
    nop
    bnez    v0, @@override
    nop
    j       digit_glyph         ; out of branch range
    nop
@@override:
    jr      ra
    sw      zero, 12(t0)

orig_draw:                      ; 0x80022478's two replaced instructions, then its body
    lhu     v0, 0x1568(gp)
    j       0x80022480
    addiu   sp, sp, -0x20

half_draw:
    addiu   sp, sp, -0x30
    sw      ra, 0x2C(sp)
    sw      s0, 0x28(sp)
    sw      s1, 0x24(sp)
    sw      s2, 0x20(sp)
    sw      s3, 0x1C(sp)
    sw      s4, 0x18(sp)
    move    s0, a0
    move    s1, a1
    lbu     v0, 0(a0)
    lbu     t1, 1(a0)
    sltiu   t0, v0, 0xEB
    bnez    t0, @@kind
    move    s2, zero
    jal     decode              ; v1 = R
    nop
    sltiu   s2, v1, 1           ; s2 = a half cell
@@kind:                         ; s3 phase, s4 behind: the saved ones if this RECT is where the last call left it
    la      t0, HALF
    move    s3, zero
    move    s4, zero
    lw      t1, 0(t0)
    lhu     t3, 0(s1)
    bne     t1, s1, @@go
    lhu     t4, 4(t0)
    nop
    bne     t3, t4, @@stale
    lhu     t3, 2(s1)
    lhu     t4, 6(t0)
    nop
    bne     t3, t4, @@stale
    nop
    lw      s3, 8(t0)
    b       @@go
    lw      s4, 60(t0)
@@stale:                        ; this RECT moved on (new row or message): forget the saved phase, or a later message
    sw      zero, 0(t0)         ; resumed it where its text passed the same x, y ("begi n", "Ryuumei>- no": QA 12-13)
@@go:
    bnez    s3, @@phase1
    nop
    bnez    s2, @@open
    nop
    bnez    s4, @@short
    nop
    move    a0, s0              ; in step: draw as the game does
    move    a1, s1
    lw      ra, 0x2C(sp)
    lw      s0, 0x28(sp)
    lw      s1, 0x24(sp)
    lw      s2, 0x20(sp)
    lw      s3, 0x1C(sp)
    lw      s4, 0x18(sp)
    j       orig_draw
    addiu   sp, sp, 0x30
@@short:                        ; in step, but cells short of the game's count
    move    a1, s1
    jal     orig_draw
    move    a0, s0
    b       @@keep
    nop
@@open:                         ; draw the half cell, stay on it, keep it as the carry
    move    a1, s1
    jal     orig_draw
    move    a0, s0
    lhu     t0, 0(s1)
    nop
    addiu   t0, t0, -3
    sh      t0, 0(s1)
    la      t1, GLYPH           ; pair_glyph composed it (a half cell is a name code)
    la      t2, HALF + 16
    addiu   t3, t1, 22
@@copy:
    lbu     t4, 0(t1)
    addiu   t1, t1, 1
    sb      t4, 0(t2)
    bne     t1, t3, @@copy
    addiu   t2, t2, 1
    addiu   s4, s4, 1
    b       @@keep
    addiu   s3, zero, 1
@@phase1:
    jal     0x8002281C          ; v0 = this glyph (no digit kerning off the drawer's own call)
    move    a0, s0
    la      t0, HALF
    addiu   t1, t0, 16          ; carry: read as A's left half, then replaced by this glyph's right half
    addiu   t2, t0, 38          ; A
    addiu   t8, v0, 22
@@row:
    lbu     t4, 0(v0)
    lbu     t5, 1(v0)
    sll     t4, t4, 8
    or      t4, t4, t5
    lbu     t5, 0(t1)
    lbu     t6, 1(t1)
    sll     t5, t5, 8
    or      t5, t5, t6
    andi    t5, t5, 0xFC00
    srl     t6, t4, 6
    andi    t6, t6, 0x03F0
    or      t5, t5, t6
    srl     t6, t5, 8
    sb      t6, 0(t2)
    sb      t5, 1(t2)
    sll     t4, t4, 6
    andi    t4, t4, 0xFC00
    srl     t6, t4, 8
    sb      t6, 0(t1)
    sb      t4, 1(t1)
    addiu   v0, v0, 2
    addiu   t1, t1, 2
    bne     v0, t8, @@row
    addiu   t2, t2, 2
    la      t0, HALF
    addiu   t1, t0, 38
    sw      t1, 12(t0)          ; A: carry + this glyph's left half, on the current cell
    move    a1, s1
    jal     orig_draw
    move    a0, s0
    bnez    s2, @@keep          ; a half cell filled the gap: back in step, a cell short
    move    s3, zero
    la      t0, HALF
    addiu   t1, t0, 16
    sw      t1, 12(t0)          ; the carry on the next cell, which stays current
    move    a1, s1
    jal     orig_draw
    move    a0, s0
    lhu     t0, 0(s1)
    nop
    addiu   t0, t0, -3
    sh      t0, 0(s1)
    addiu   s3, zero, 1         ; still a half cell out (the bnez delay slot cleared it)
@@keep:
    ; The box shows as many cells as the game drew chars: the last of them past the text (behind > phase) still
    ; holds the previous message's glyph ("Hiyuu--!!!", kps1 test) -> blank it at x + 3 * (behind - 1).
    slt     t0, s3, s4
    beqz    t0, @@save
    lhu     t1, 0(s1)
    addiu   t2, s4, -1
    sh      t1, 0x10(sp)
    sll     t3, t2, 1
    addu    t2, t2, t3
    addu    t2, t1, t2
    sh      t2, 0(s1)
    la      t0, HALF
    addiu   t1, t0, 64
    sw      t1, 12(t0)          ; the blank glyph
    move    a1, s1
    jal     orig_draw
    move    a0, s0
    lhu     t1, 0x10(sp)
    nop
    sh      t1, 0(s1)
@@save:
    la      t0, HALF
    sw      s1, 0(t0)
    lhu     t1, 0(s1)
    lhu     t2, 2(s1)
    sw      s3, 8(t0)
    sw      s4, 60(t0)
    sh      t1, 4(t0)
    sh      t2, 6(t0)
    lw      ra, 0x2C(sp)
    lw      s0, 0x28(sp)
    lw      s1, 0x24(sp)
    lw      s2, 0x20(sp)
    lw      s3, 0x1C(sp)
    lw      s4, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x30

; Item card (0x8005C7F4): value = 0x80022590 full-width digits, strcat'd after "<Foe>  Effect" and drawn in 8-px
; cells, which squeezed ０ to "[]" (kps1). Swap ０-９ for Α-Κ, whose glyphs build.py draws for 8-px cells.
item_digits:                    ; strcat's args: a0 the label buffer, a1 the number
    move    t0, a1
@@loop:
    lbu     t1, 0(t0)
    lbu     t2, 1(t0)
    beqz    t1, @@done
    xori    t3, t1, 0x82
    bnez    t3, @@next
    addiu   t3, t2, -0x4F
    sltiu   t4, t3, 10
    beqz    t4, @@next
    addiu   t3, t3, 0x9F
    addiu   t4, zero, 0x83
    sb      t4, 0(t0)
    sb      t3, 1(t0)
@@next:
    b       @@loop
    addiu   t0, t0, 2
@@done:
    j       0x800B2988          ; strcat
    nop

is_half:                        ; stat_reorder: t5 -> just past a name; t0 = 0 if its last code is a half code
    lbu     t0, -2(t5)          ; (name code k = (lead - 0xEB) * 188 + trail index, k % 53 == 0: glyphs.half_code).
    lbu     t1, -1(t5)          ; Uses t0-t2 only.
    sltiu   t2, t0, 0xEB
    bnez    t2, @@no
    addiu   t0, t0, -0xEB
    addiu   t2, zero, 188
    multu   t0, t2
    addiu   t1, t1, -0x40
    sltiu   t2, t1, 0x40        ; trails past 0x7F skip it
    xori    t2, t2, 1
    subu    t1, t1, t2
    mflo    t0
    addu    t0, t0, t1
    addiu   t2, zero, 53
    divu    t0, t2
    mfhi    t0
    jr      ra
    nop
@@no:
    jr      ra
    addiu   t0, zero, 1

; digit_glyph: t5 / t6 = next / previous is a digit. A run of 5+ digits is a column grid of 2-digit items
; (birthday "９１０１１１２"): kerning only its ends read "91011 12" (kps1 ch01 0060), so pair its digits from the
; run's end ("9 10 11 12"). Shorter runs: ends only, as before. t5 out: 1 = 3 px right, 0 = 2 px left.
long_run:
    move    t7, zero            ; t7 = digits after a0
    move    t8, a0
@@after:
    lbu     t3, 2(t8)
    lbu     t4, 3(t8)
    xori    t3, t3, 0x82
    sltiu   t3, t3, 1
    addiu   t4, t4, -0x4F
    sltiu   t4, t4, 10
    and     t3, t3, t4
    beqz    t3, @@back
    addiu   t8, t8, 2
    b       @@after
    addiu   t7, t7, 1
@@back:
    move    t9, zero            ; t9 = digits before a0
    move    t8, a0
@@before:
    lbu     t3, -2(t8)
    lbu     t4, -1(t8)
    xori    t3, t3, 0x82
    sltiu   t3, t3, 1
    addiu   t4, t4, -0x4F
    sltiu   t4, t4, 10
    and     t3, t3, t4
    beqz    t3, @@got
    addiu   t8, t8, -2
    b       @@before
    addiu   t9, t9, 1
@@got:
    addu    t3, t7, t9
    sltiu   t3, t3, 4
    beqz    t3, @@grid
    nop
    beq     t5, t6, @@plain     ; alone or in the middle
    nop
    j       digit_kern
    nop
@@grid:
    andi    t5, t7, 1           ; odd count after: an item's first digit
    bnez    t5, @@kern
    nop
    beqz    t9, @@plain         ; an odd run's first digit: a 1-digit item
    nop
@@kern:
    j       digit_kern
    nop
@@plain:
    j       pair_glyph
    nop

exp_back:                       ; (exp_scale's) a3 = the bar's back width; here for room in CODE
    lui     a3, hi(EXPW)
    jr      ra
    lw      a3, lo(EXPW)(a3)

; a0 = entry object, t3 = first cell (0x4F2 name screen, 0x52A six-cell screen) -> v0 = 1 when the cell under the
; cursor (0-5) holds one letter (a pair code with an empty right half), else 0. Uses v1, t0-t2, t8 (ra).
lone_cell:
    lb      v1, 0x578(a0)
    move    t8, ra
    sltiu   t0, v1, 6
    beqz    t0, @@no
    sll     t0, v1, 1
    addu    t0, t0, a0
    addu    t0, t0, t3
    li      t1, 0x4F2
    bne     t3, t1, @@cell
    slti    t1, v1, 3
    xori    t1, t1, 1
    addu    t0, t0, t1          ; name screen: given cells sit one byte further (7-byte name records)
@@cell:
    lbu     t1, 1(t0)
    lbu     v0, 0(t0)
    nop
    sltiu   t0, v0, 0xEB
    bnez    t0, @@no
    nop
    jal     decode
    nop
    move    ra, t8
    jr      ra
    sltiu   v0, v1, 1           ; right half empty
@@no:
    jr      ra
    move    v0, zero

; Insert tails (name screen 0x8007C268, six-cell screen 0x8007C6E0; v0 = cursor, a0 = entry object): cursor++ up
; to 6, except that a lone letter keeps the cursor on its cell, and the next letter merges into it (pair_letter):
; the cursor moves on (and from the surname to the given name) once a cell holds two letters. R1 moves on by hand
; (a 5-letter surname). held = cursor + 1 of that cell (0: none), so only a letter typed just now merges.
cursor_hold:
    li      t4, 0x8007C27C
    b       hold_go
    li      t3, 0x4F2
cursor_hold6:
    li      t4, 0x8007C6F4
    li      t3, 0x52A
hold_go:
    jal     lone_cell
    nop
    lb      v1, 0x578(a0)
    lui     t0, hi(held)
    beqz    v0, @@step
    addiu   t1, v1, 1
    jr      t4
    sb      t1, lo(held)(t0)
@@step:
    sb      zero, lo(held)(t0)
    slti    v0, v1, 6
    beqz    v0, @@done
    nop
    sb      t1, 0x578(a0)
@@done:
    jr      t4
    nop

; Del (name screen 0x8007C7FC, a0 = entry object; six-cell screen 0x8007CD08, v1 = entry object) is a backspace
; (clears the cell before the cursor; mode obj+0x4EB = 1 clears the cell under it). A lone letter under the cursor
; (cursor_hold) is the one to delete: step the cursor onto the next cell first, so the backspace clears it and
; comes back. Leaves v1 = entry object (the six-cell code goes on with it).
del_hold:
    li      t4, 0x8007C80C
    li      t5, 0x8007C910
    b       del_go
    li      t3, 0x4F2
del_hold6:
    move    a0, v1
    li      t4, 0x8007CD18
    li      t5, 0x8007CDE8
    li      t3, 0x52A
del_go:
    lbu     v0, 0x4EB(a0)
    nop
    bnez    v0, @@cur
    lui     t0, hi(held)
    jal     lone_cell
    nop
    lb      v1, 0x578(a0)
    lui     t0, hi(held)
    lb      t2, lo(held)(t0)
    addiu   v1, v1, 1
    beqz    v0, @@back
    sb      zero, lo(held)(t0)
    bne     t2, v1, @@back      ; a lone letter not typed just now (default name): plain backspace
    nop
    sb      v1, 0x578(a0)
@@back:
    jr      t4
    move    v1, a0
@@cur:
    sb      zero, lo(held)(t0)
    jr      t5
    move    v1, a0
held:
    .byte   0
.align 4
.if . > HALF + 1452
    .error "half cell code overruns the Cyrillic glyphs"
.endif

.close
