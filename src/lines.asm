; Player phrases longer than one line, countdown and "AI" sign. In gaps the game does not use:
; $7f78-$7ffe: zeros at the end of P1; $5bef-$5bfe: padding at the end of PET1.
; PET1 calls here from $458d (is the character accepted?) and $45c8 (paint it).
; link, digit and length are passed by build.py from ai.asm
end     = $0222
seen    = $c00c
inline  = $4572         ; characters on the line: how far back it lets you delete
putc    = $0adb
limit   = 120           ; the circular buffer holds 128

        * = $5bef
pair    pha             ; X = drawing on the left, A = on the right
        ldy #0
        jsr digit
        pla
        tax
        ldy #8
        jmp digit
end1    .cerror * > $5bff, "does not fit at 5bef"

        * = $7f78       ; ai.asm relies on "light" being here
light   ldx #10         ; "AI" if connected; otherwise, nothing
        lda #11
        ldy link
        bne topair
        ldx #12
        txa
topair  jmp pair
countdown cmp #$0d      ; characters left, if 60 or fewer
        beq light
        jsr length
        eor #$ff        ; 255 - characters
        clc
        adc $0ac3       ; when deleting, "end" is already decremented; when typing, not incremented yet
        sbc #255-limit-1 ; with C=0 it subtracts one more: leaves what remains + 1
        cmp #62
        bcs light
        ldx #$ff        ; and C=0 makes up for it in the first subtraction
-       inx
        sbc #10
        bcs -
        adc #10
        bcs topair      ; always
accepts ldx link        ; C=1: does not fit
        bne +
        lda $56         ; without AI, as in 1985: a single line (C = bit 0)
        lsr a
        rts
+       jmp length
paint   ldx link        ; without AI it does not wrap
        beq _done
        pha
        jsr countdown
        pla
        ldx $0ac3       ; deleting
        bne _done
        cmp #$20
        bcc _done       ; RETURN
        bne _char
        ldx $56
        bne _break
        ldx $55
        cpx #$e0        ; space near the edge: the line ends here
        bcc _done
_break  lda #$ff
        sta inline
        lda #$0d
_done   jmp putc
_char   ldx end
        cpx seen
        bne +
        ldx $55
        cpx $51
        bne _split      ; the first character, always on a clean line
+       ldx $56
        beq _done
        ldx $55
        cpx #$28        ; very long word: it is split
        bcc _done
_split  pha
        jsr _break
        inc inline
        pla
        bne _done       ; always
end2    .cerror * > $7fff, "does not fit at 7f78"
