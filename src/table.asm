; Chat during poker. Not on the disk: the bridge (bridge/poker.py) uploads it when the game starts, into two gaps of
; Poker itself: its start-up code ($8d1f, already used) and the end of its messages, which the bridge rewrites shorter.
; Lines 6 and 7 of the panel: the character's voice (blue) or what the player types (black). Line 8, the game's messages.
end     = $0222
line    = $0224
seen    = $c00c
place   = $0361         ; pen: A and X = dot column, Y = row
where   = $035e
draw    = $0373
readkey = $035b         ; A = character, X = function key, Y = last one
idle    = $8d1e         ; countdown until they get up out of boredom

        * = $8d1f
emit    cmp #$0c        ; character coming from the bridge (ai.asm jumps here): $0c clears, $0d moves down
        bne +
        lda #$6c
        bne clear
+       cmp #$0d
        beq down
        pha
        lda #$20
        sta idle
        lda xh
        ldx xl
        ldy yy
        jsr place
        pla
        jsr draw
        jsr where
        sta xh
        stx xl
        rts
clear   ldx #79
-       sta $5c00+6*40,x
        dex
        bpl -
        inx
        txa
-       sta $6780,x
        sta $6880,x
        sta $6900,x
        inx
        bne -
        lda #48
        bne +
down    lda #56
+       sta yy
        lda #0
        sta xh
        lda #8
        sta xl
        rts
store   ldx end         ; into the player's line, the usual one: ai.asm sends it on seeing the RETURN
        sta line,x
        inx
advance txa
        and #$7f
        sta end
        rts
xh      .byte 0
xl      .byte 0
yy      .byte 0
end1    .cerror * > $8d9c, "does not fit at $8d1f"

        * = $8b9c-(end2-sit)
sit     lda end         ; at $8003, on start: the key used to choose the game does not count as typed
        sta seen
        jmp $8d1f
key     jsr readkey     ; at $8043, where poker reads the keyboard
        ldx end
        cpx seen
        bne _more
        cmp #$20
        bcc _game
        cmp #'6'
        bcs _open
        cmp #'1'
        bcc _open
        ldx $ea
        cpx #5          ; while choosing cards, the numbers belong to the game
        beq _game
_open   pha
        lda #$0c
        jsr clear
        pla
_more   cmp #$0d
        beq _close
        cmp #$08
        beq _erase
        cmp #$20
        bcc _game
        ldx yy
        cpx #56
        bne _fits
        ldx xh
        beq _fits
        ldx xl
        cpx #40
        bcs _none       ; no more fit
_fits   pha
        jsr store
        pla
        jsr wrap
_none   jsr readkey     ; again: it may have changed while drawing
        lda #0
        rts
_close  jsr store
        jmp _none
_erase  ldx end
        dex
        jsr advance
        lda #$0c
        jsr clear
        ldx seen
-       cpx end
        beq _none
        lda line,x
        stx $02
        jsr wrap
        ldx $02
        inx
        txa
        and #$7f
        tax
        bpl -
_game   jmp readkey
wrap    ldx xh          ; draws A; if needed, on the second line: at a space, or on reaching the edge
        beq _here
        ldx yy
        cpx #56
        beq _here
        cmp #$20
        beq _down
        ldx xl
        cpx #48
        bcc _here
_down   pha
        jsr down
        pla
_here   jmp emit
end2
