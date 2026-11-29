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
    j       pair_glyph
    nop

; Two insert functions, each with two paths: grid pages read the char into sp+0x18, table pages (page type 0:
; kana, letters) point a register at it. Name screen (0x8007BC00..): cursor obj+0x578 0-6, surname cells
; obj+0x4F2 + 2c, given cells obj+0x4F9 + 2(c-3), s0 = cursor-3. Six-cell screen (0x8007C2DC): obj+0x52A + 2c.
.org 0x8007BD38
    j       name_insert
    nop
.org 0x8007BF40
    j       name_insert_table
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

; the char at sp+0x18: a letter becomes a pair code, merged into the previous cell when that holds one letter
; (then s0 and the cursor step back one). t9 = first cell's offset (0x4F2 name screen, 0x52A six-cell screen).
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
    addiu   a3, a3, -1
    bltz    a3, @@encode
    li      t2, 2
    bne     a3, t2, @@prev
    li      t2, 0x4F2
    beq     t9, t2, @@encode    ; name screen: never merge across the surname / given boundary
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
exp_back:                       ; a3 = the bar's back width
    lui     a3, hi(EXPW)
    jr      ra
    lw      a3, lo(EXPW)(a3)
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
    addiu   s6, s6, 0xA8        ; column step 0xC8
; OT (ClearOTagR, s6 = entry 1): the portrait went in entry 51, under the cards (entry 1, added after it, so
; drawn under it); now entry 1 too. The caption and club name (entry 1, inside the portrait) move to entry 0.
.org 0x8002B8CC
    addiu   v0, s6, 0           ; addiu v0, s6, 0xC8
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

portrait_at:                    ; a0 = portrait x: right of the left column (cursor there) or left of the right one
    lh      t0, 0x15E8(gp)      ; cursor column
    addiu   a0, zero, 152
    beqz    t0, @@go
    nop
    addiu   a0, zero, 72
@@go:
    j       0x800328F4
    nop

caption_mid:                    ; s4 = 2 * the portrait's centre x (caption and club name centre on it)
    addiu   t0, s6, -4          ; OT entry 0 for both sprite copies (7-arg calls only read sp+0x18)
    sw      t0, 0x18(sp)
    lh      t0, 0x15E8(gp)
    addiu   s4, zero, 2 * (152 + 48)
    beqz    t0, @@ret
    nop
    addiu   s4, zero, 2 * (72 + 48)
@@ret:
    jr      ra
    nop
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
    la      t5, LONGBUF
@@next:
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    beqz    t0, @@done
    addiu   a0, a0, 2
    addiu   t2, zero, 0x81
    bne     t0, t2, @@put
    addiu   t2, zero, 0x40
    bne     t1, t2, @@put
    addiu   t3, zero, 0x0D
    sb      t3, 0(t5)
    b       @@next
    addiu   t5, t5, 1
@@put:
    sb      t0, 0(t5)
    sb      t1, 1(t5)
    b       @@next
    addiu   t5, t5, 2
@@done:
    sb      zero, 0(t5)
    la      a0, LONGBUF
    j       0x80021E54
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

; Status screen header (D27; build.py EXE_PATCH points its caption at VRAM y 64): one row "given surname", like the
; Japanese's two side-by-side names. STATTAB (build.status_names): 26 u16 LE offsets from STATTAB (0 = the typed
; name), then the NUL-terminated names. The hero's "surname　given" from 0x80041664 is reordered into STATBUF.
STATBUF equ STAT + 256          ; given (6 B) + 　 + surname (6 B) + NUL
STATTAB equ STAT + 272

.org STAT
stat_draw:                      ; a0 "surname　given", a1 RECT*, s2 the character record
    lbu     t0, 0x59(s2)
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
    j       0x80021E54
    addu    a0, t1, t2
@@typed:                        ; t4 -> the 　 (2-byte codes)
    lbu     t0, 0(t4)
    lbu     t1, 1(t4)
    beqz    t0, @@plain
    xori    t0, t0, 0x81
    xori    t1, t1, 0x40
    or      t0, t0, t1
    beqz    t0, @@sep
    nop
    b       @@typed
    addiu   t4, t4, 2
@@plain:
    j       0x80021E54
    nop
@@sep:
    lbu     t0, 2(t4)
    nop
    beqz    t0, @@plain         ; no given name ("Thug　"): as is
    nop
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
@@space:
    addiu   t0, zero, 0x81
    sb      t0, 0(t5)
    addiu   t0, zero, 0x40
    sb      t0, 1(t5)
    addiu   t5, t5, 2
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
    j       0x80021E54
    nop
.if . > STATBUF
    .error "stat_draw overruns its buffer"
.endif

.close
