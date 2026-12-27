; Keyboard reading, in place of the original ($0689-$0755). The game looked at the keys once per pass of its loop, and while
; drawing characters it took up to 6 frames: keystrokes were lost. Now the interrupt ($08e4) calls it on every frame, and if the
; previous key ($30) has not been read yet, the new one waits in "held". The loop no longer calls it ($0a12).
key     = $30
last    = $33
best    = $32
ctrl    = $31
keycode = $0756         ; $21: ignored key; 0: types nothing, but its position reaches "best", where the games look for the function keys
bits    = $0796
columns = $079e
        * = $0689
shift   .byte 0
held    .byte 0
poll    inc $04d8       ; what the interrupt used to do here
        lda $0423       ; nobody lives here yet
        bne _end
        ldx $dc03       ; the loop is reading the joysticks
        bne _end
        lda key
        bne +
        lda held
        sta key
        stx held
+       dex
        stx $dc00
        cpx $dc01       ; a joystick can be mistaken for keys
        bne _end
        cpx $dc00
        bne _end
        stx best
        inx
        stx $dc00
        stx shift
        stx ctrl
        lda $dc01
        cmp #$ff
        bne _pressed
_none   lda #0
        sta last
_end    rts
_pressed stx $2c        ; someone is there: reset the idle clock
        stx $2d
        ldy #63         ; the lowest-numbered one wins
_next   tya
        and #7
        tax
        lda columns,x
        sta $dc00
        tya
        lsr a
        lsr a
        lsr a
        tax
        lda $dc01
        and bits,x
        bne _skip
        lda keycode,y
        cmp #$21
        beq _skip
        cmp #$23
        bne +
        inc shift
        bne _skip
+       cmp #$24
        bne +
        inc ctrl
        bne _skip
+       sty best
_skip   dey
        bpl _next
        ldx best
        bmi _none
        lda keycode,x
        ldy shift
        cmp #$61
        bcc _digit
        cpy #0
        beq +
        and #$df
+       ldx ctrl
        beq _ready
        and #$1f
_digit  cpy #0
        beq _ready
        cmp #$30
        bcc _sign
        cmp #$3a
        bcs _sign
        and #$2f
_sign   cmp #$2f
        bne +
        lda #$3f
+       cmp #$3a
        bne +
        lda #$5b
+       cmp #$3b
        bne _ready
        lda #$5d
_ready  cmp last
        beq _end
        sta last
        ldx key
        beq _put
        ldx held
        beq +
        stx key
+       sta held
        rts
_put    sta key
        rts
        .cerror * > $0756, "does not fit at 0689"
