; The player enters the house. The bridge uploads it when the visit starts and afterwards restores what was there: $c998 is the
; phrase table of the 1985 interpreter, unused with AI. The figure takes the 4 sprites of the dog and the two loose objects, and the
; drawings (those of the character) go in the 8 blocks of those three: it draws in 4 while the other 4 are on show.
link    = $0335
body    = $0433         ; posture of actor X; 4 is the head of 0
first   = $0475         ; first sprite of the character; the four are consecutive
decode  = $14bf         ; draws the frame of actor X
        * = $c998
mode    .byte 0         ; 1 present
level   .byte 0         ; 0 nothing ... 32 whole
direction .byte 0       ; 1 appearing, $ff dissolving, 0 still
repaint .byte 0         ; <>0: change posture
pose    .byte $22,$11,8,8   ; body, head and whether they are flipped
xpos    .byte 34,1      ; column (and ninth bit)
color   .byte 3,7,0,0   ; shirt, hair and the two outlines
heights .byte 222,201,222,201
blocks  .byte $20,$28,$21,$29
face    .byte 0         ; 0 or 2: which ones are on show
seed    .byte $5a
sparks  .byte 1,3,14,15
ones    .byte 1,2,4,8,16,32,64,128

hook    lda mode        ; at $18f5, before copying the sprite tables to the VIC
        beq _end
        lda link
        bne +
        jsr leave       ; the line has been cut
_end    lda #$fa        ; what was at $18f5
-       cmp $d012
        bne -
        jmp $18fc
+       lda direction
        beq _still
        clc
        adc level
        sta level
        beq _finish
        cmp #32
        bne +
        lda #0
        sta direction
        sta $d412
        beq _clean      ; the last one, without static
+       jsr draw
        jsr dust
        jmp _place
_finish sta direction
        sta $d412
        jsr leave
        jmp _end
_still  lda repaint
        beq _place
        lda #0
        sta repaint
_clean  jsr draw
_place  jsr place
        jmp _end
place   ldx #0          ; X = sprite, Y = piece of the figure
        ldy #0
_one    txa
        sec
        sbc first
        cmp #4
        bcc _next       ; belongs to the character
        lda blocks,y
        clc
        adc face
        sta $13d6,x
        lda color,y
        sta $13ce,x
        lda direction
        beq +
        jsr dice
        and #3
        stx $1a02
        tax
        lda sparks,x
        ldx $1a02
        sta $13ce,x
+       lda ones,x
        ora $13bb
        sta $13bb
        lda ones,x
        eor #$ff
        and $13cd
        pha
        lda xpos+1
        beq +
        pla
        ora ones,x
        pha
+       pla
        sta $13cd
        lda ones,x
        ora $13bc
        cpy #2
        bcc +
        eor ones,x
+       sta $13bc
        lda ones,x      ; in front of the furniture
        eor #$ff
        and $13de
        sta $13de
        txa
        asl a
        tax
        lda xpos
        sta $13bd,x
        lda heights,y
        sta $13be,x
        txa
        lsr a
        tax
        iny
        cpy #4
        beq _done
_next   inx
        cpx #8
        bcs _done
        jmp _one
_done   rts

dice    lda seed
        asl a
        bcc +
        eor #$1d
+       adc $d012
        sta seed
        rts

draw    lda face
        eor #2
        sta face
        ldx #7          ; saves theirs, puts ours and the other way round
-       ldy slots,x
        lda $0400,y
        pha
        dex
        bpl -
        lda $13e6
        pha
        lda $13ea
        pha
        lda face        ; decode uses the other one of the pair
        ora #$20
        sta $13ea
        ora #$28
        sta $13e6
        ldx #3
-       ldy slots,x
        lda pose,x
        sta $0400,y
        dex
        bpl -
        lda #0
        sta $0429
        sta $042d
        tax
        jsr decode
        ldx #4
        jsr decode
        pla
        sta $13ea
        pla
        sta $13e6
        ldx #0
-       pla
        ldy slots,x
        sta $0400,y
        inx
        cpx #8
        bne -
        rts
slots   .byte $33,$37,$42,$46,$29,$2d,$2e,$32

dust    lda #$81        ; hiss
        sta $d412
        lda level
        eor #$ff
        sta $d40f
        lda #$f0
        sta $d414
        lda #15
        sta $d418
        ldy #127
        lda face
        beq _dot
        ldy #255
_dot    jsr dice
        sta $1a03
        jsr dice
        ldx level
        cpx #24
        bcs _almost
        cpx #16
        bcs _place      ; half
        and $1a03       ; a quarter
        cpx #8
        bcs _place
        sta $1a03
        jsr dice
        and $1a03
        jmp _place
_almost ora $1a03
_place  sta $1a03
        and $4800,y
        sta $4800,y
        lda $1a03
        and $4a00,y
        sta $4a00,y
        tya
        dey
        and #$7f
        bne _dot
        rts

still   cpx #1          ; at $1696: neither the dog nor the objects are drawn
        bcc +
        cpx #4
        bcs +
        rts
+       jmp decode
leave   lda #0
        sta mode
        lda #<decode
        sta $1697
        lda #>decode
        sta $1698
        lda #$20        ; decide again what to do
        sta $0aa3
        ldx #2          ; and the dog and the objects, to be drawn again
-       lda $046d,x
        ora #2
        sta $046d,x
        dex
        bpl -
        rts
bottom  .cerror * > $cbd9, "does not fit"
