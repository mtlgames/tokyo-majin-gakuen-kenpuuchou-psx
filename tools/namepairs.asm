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
.if . > CODE + 550
    .error "namepairs code overruns its glyph run"
.endif

.close
