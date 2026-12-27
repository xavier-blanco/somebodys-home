; Extension of .WORD: talks to the bridge over SwiftLink ($de00) from the main loop, without interrupts.
; Protocol: the C64 asks and the bridge ALWAYS answers a single byte (so nothing gets lost).
;   $04 -> $06            greeting (not connected)
;   $05 -> 0 nothing | $0d,$20-$7f text | $05 has finished thinking
;          | $01 action | $02 low high: returns the 32 bytes found there | $03 low high n, and n bytes: writes them there
;            (the data of each command is requested with further $05s; the command code is also how many it takes)
;   $07 -> like $05, while playing cards; the text is drawn by table.asm
;   $06 -> letter-writing: next character to type | 0 not yet | $ff end
;   $02 text $0d          the player's phrase (gets no answer)
; This way almost everything is decided in the bridge, and only what cannot wait stays here.
acia    = $de00
end     = $0222         ; end of what has been typed
line    = $0224         ; circular buffer of 128
seen    = $c00c         ; how far the parser has read
putc    = $0adb         ; A to the text queue of the top strip
random1 = $3ab6         ; random activities. $ff: the computer's program menu
random2 = $3afc         ; $fe: games menu
light   = $7f78         ; in lines.asm: turns "AI" on or off
; $cbd9-$cbff: 1985 padding at the end of .WORD
        * = $cbd9
sky     = $6000+3*320+37*8+1
; drawings of 3x5 dots, row by row from bit 15: 0-9, A, I, blank
digits  = [%111101101101111,%010110010010111,%111001111100111,%111001111001111,%101101111001001,%111100111001111,%111100111101111,%111001001001001,%111101111101111,%111101111001111,%111101111101101,%111010010010111,0]
digitl  .byte <(digits<<1)
digith  .byte >(digits<<1)
rearm   lda #1
        sta timeout2
        lsr a
        sta timeout
        rts
        .cerror * > $cc00, "does not fit before $cc00"
        * = $cc00
start   jsr notice
        lda present
        bmi original    ; no SwiftLink
        bne +
        jsr init
        bne original    ; always
+       jsr scene
        jsr dots
        jsr serial
        lda link
        beq original
        jmp phrase
original jmp $c04c

inmenu  lda $8f02       ; C=1 if in the games menu or playing
        cmp #$7e
        clc
        bne +
        lda $8d
        cmp #$10
        bcc +
        cmp #$18
        bcc _yes
        lda $07d6       ; $79: already dealing
        eor #$79
        cmp #1
        rts
_yes    sec
+       rts

; --- moving-in notices ---
notice  ldx msg
        beq _none
        jsr queued       ; one character each time the queue is empty
        bne _end
        inc msg
        lda texts-1,x
        beq _done
        jmp putc
_done   sta msg
_end    rts
_none   lda $0423
        beq _living
        sta moving
        dec count
        bne _end
        dec count2
        bne _end
        lda #9          ; repeats every minute or so
        sta count2
        lda #1
        bne _put
_living lda moving
        beq _end
        lda #0
        sta moving
        lda #text2-texts+1
_put    sta msg
        rts

; --- asterisks that come and go while thinking ---
dots    lda $07d6       ; no strip while playing
        bne _end
        jsr queued
        bne _end
        lda $0ac4
        bne _end
        jsr typing
        bne _leave      ; the player is already typing something else: they stay there
        lda thinking
        beq _remove
        dec rhythm
        bne _end
        lda #12
        sta rhythm
        lda falling
        bne _remove
        inc ndots
        lda ndots
        cmp #3
        bne +
        sta falling
+       lda #'*'
        jmp putc
_remove lda ndots
        beq _rise
        dec ndots
        lda #1          ; repainting a character with this flag erases it
        sta $0ac3
        lda #'*'
        jmp putc
_leave  lda #0
        sta ndots
_rise   sta falling     ; here A = 0
_end    rts

; --- depending on what they are doing ---
scene   ldy $8f02
        cpy #$16
        beq _letter
_over   lda #0
        sta cut
        sta mailbox
        ldx $502e       ; once the letter is finished or cut short, one can be written again right away
        beq +
        sta $502e
        lda #$0d
        jmp putc
+       lda game
        cpy #$7e
        bne _no
        tax
        beq _own
        ldx $8d
        cpx #$17        ; the games menu is waiting: answer for the player, who has already said it
        bne _no
        asl a           ; only once: answered = $40 (the keys are $31-$33)
        bmi _no
        lsr a
        sta $30
        lda #$40
        sta game
_no     rts
_own    lda $8d         ; with AI it is not their own idea (random draw): the menu was opened before connecting
        eor #$10
        cmp #8
        bcs _no         ; still walking to the table ($0x) or already playing ($18...)
        jmp $91b8       ; does not respond to interruptions: end of the activity, on to another
_letter lda $8d
        cmp #$1c        ; typing: any key interrupts it
        bcc _no
        bne _over
        lda $502e       ; no letter typed yet (or already interrupted): the key belongs to a phrase
        beq _no
        lda $30         ; left there: with $502e at 0 it will be the first letter of the player's phrase
        cmp #$0d
        beq +
        cmp #$20
        bcc _no
+       inc cut
        lda #$34        ; stands up and waves
send_to sta $c00e       ; as if the parser had understood it...
        lda #0
        sta $c00f
        sta $502e
        sta action
        lda #$0c        ; ...and in the mood to obey
        sta $c020
        rts

dictate lda link        ; tools/build.py puts it at $516c instead of $5584: A = next character, negative = end
        bne +
        jmp $5584
+       ldx #0
        lda cut
        beq +
        stx cut         ; interrupted: the letter is over
        stx mailbox
        lda #$ff
        rts
+       lda mailbox
        beq +
        stx mailbox
        rts
+       pla             ; not here yet: no typing this time round
        pla
        rts

init
        lda #$ff
        sta present
        sta acia+1      ; resets the 6551: hangs up and forgets whatever was pending
        jsr rearm
        lda #$0b        ; no interrupts, DTR and RTS active
        sta acia+2
        ldx #$1f        ; 38400 8N1
        stx acia+3
        cmp acia+2
        bne +
        cpx acia+3
        bne +
        lda #0          ; if a byte was lost while the line was closed, the 6551 does not say
        sta acia        ; "ready to send" again until it is given another (the bridge ignores zeros)
        lda #1
        sta present
+       rts

phrase  lda sending
        bne _no
        jsr typing
        beq _no
        tax
        dex
        txa
        and #$7f
        tax
        lda line,x
        cmp #$0d
        bne _no
        jsr length
        tax
        lda seen
        sta pos
        lda end
        sta upto
        sta seen        ; the original parser will no longer see it
        dex             ; RETURN alone: nothing to send
        beq _no
        jsr inmenu
        bcs _no         ; it was meant for the games menu
        lda #2
        sta sending
        sta thinking
_no     rts

serial  lda waiting
        beq _free
        lda acia+1
        and #$08
        bne _arrived
_late   dec timeout
        bne _end
        dec timeout2
        bne _end
_drop   lda #0          ; the bridge does not answer: back to the original game
        sta link
        sta waiting
        sta sending
        sta action
        sta thinking
        sta game
        sta ndata
        sta present     ; and the line gets reopened
        lda #50
        sta pause
        ldx #$ff
        stx random1
        dex
        stx random2
        jmp light       ; and turns it off
_end    rts
_arrived ldx waiting
        lda #0
        sta waiting
        lda acia
        dex
        beq +
_mailbox sta mailbox    ; character of the letter
        rts
+
        ldx link
        beq _greet
        ldx action
        bne _data
        tax
        beq _none
        cmp #5
        bcc _coming
        beq _thought
        ldx asked
        cpx #7
        beq _table
        jmp putc
_table  ldx $07d6
        cpx #$79
        bne _end
        jmp table
_thought lda #0
        sta thinking
        rts
_none   lda #12
        sta pause
        rts
_coming sta action
        rts
_data   ldx ndata       ; X = command already started: collect its data
        sta data,x
        inx
        stx ndata
        cpx action
        bne _end
        ldy #0
        sty ndata
        sty action
        dex
        beq send_to     ; 1: do this
        dex
        beq _look
-       lda acia+1      ; 3: writes a block, requesting each byte
        and #$10
        beq -
        lda #5
        sta acia
        ldx #0
        stx timeout
-       lda acia+1
        and #$08
        bne +
        inx
        bne -
        dec timeout
        bne -
        beq _drop       ; a second without an answer
+       lda acia
        sta (data),y
        iny
        cpy data+2
        bne --
        jmp rearm
_look   lda acia+1      ; 2: reads
        and #$10
        beq _look
        lda (data),y
        sta acia
        iny
        cpy #32
        bne _look
        rts
_greet  cmp #6
        bne _none
        sta link
        ; the menus interrupted the chat: with AI they suggest them by talking (bridge.py) and in the draw they sit by the fire (A = 6)
        sta random1
        sta random2
        jmp light       ; turns on "AI" in the sky

_free   lda acia+1
        and #$10
        beq _late       ; the chip has not finished sending
        ldx sending
        beq _ask
        dex
        beq text
        lda #2
        sta acia
        dec sending
        rts
_ask    jsr typing      ; the player is halfway through a phrase: no text, and no letter begun
        bne _noask
        lda $8f02
        cmp #$16
        bne +
        lda $8d
        cmp #$1c
        bne +
        lda link
        beq +
        lda mailbox     ; typing a letter
        bne _noask
        lda acia
        lda #6
        ldx #2
        bne _send
_noask  rts
+       jsr inmenu
        bcs _noask
        lda $0423       ; nobody lives here yet
        ora msg
        ldx thinking
        bne +
        ora ndots       ; before talking, the dots must be erased
+       ldx $07d6       ; or the strip is busy, and not because of the cards
        cpx #$79
        beq +
        ora $07d6
+       tax
        bne _noask
        jsr queued       ; or there is text left to paint
        bne _noask
        lda pause
        beq +
        dec pause
        rts
+       lda acia        ; discard leftovers
        lda #4
        ldx link
        beq +
        lda #5
        ldx $07d6
        beq +
        lda #7
+       sta asked
        ldx #1
_send   sta acia
        stx waiting
        jmp rearm
text    ldx pos
        lda #$0d
        cpx upto
        beq _close
        lda line,x
        sta acia
        inx
        txa
        and #$7f
        sta pos
        cmp upto
        beq _zero
        rts
_close  sta acia
_zero   lda #0
        sta sending
        sta pause
        rts

rhythm  .byte 1
count2  .byte 1
; more variables, in gaps that are zero since power-on and nobody uses
rest    = $02cc         ; and $02cd
mailbox = $02d3
cut     = $02d4
thinking = $02d5
ndots   = $02d6
falling = $02d7
msg     = $02d8
moving  = $02d9
count   = $02da
; 12 bytes nobody uses ($0340 already belongs to the game); zero since power-on
present = $0334  ; 0 not checked, 1 yes, $ff no
link    = $0335  
waiting = $0336  
sending = $0337  ; 2 header, 1 text
action  = $0338  
pause   = $0339  
timeout = $033a  
timeout2 = $033b  
pos     = $033c  
upto    = $033d  
ndata   = $033e  
asked   = $fe           ; last request: 5 or 7
game    = $033f         ; set by the bridge: menu key ($31-$33) | $40 answered
table   = $8d1f         ; in table.asm
data    = $fb           ; up to $fd; nobody uses them
; characters typed but not sent; C=1 if no more fit
length  lda end
        sec
        sbc seen
        and #$7f
        cmp #120        ; the circular buffer holds 128 (same as "limit" in lines.asm)
        bcc +
        ldx #0          ; dropped, or the key that does not fit would hold back the RETURN after it
        stx $30
+       rts
queued  lda $0200       ; Z=0: characters left to paint
        cmp $0201
        rts
typing  lda end         ; Z=0: a phrase half typed
        cmp seen
        rts
; draws digit X in the corner of the sky, starting at Y
digit   lda digitl,x
        sta rest
        lda digith,x
        sta rest+1
        ldx #5
_row    lda #1
_dot    asl a
        asl a
        asl rest
        rol rest+1
        adc #1          ; 01 sky, 10 white
        cmp #$40
        bcc _dot
        sta sky,y
        iny
        dex
        bne _row
        rts
texts   .text "Mudanza/Moving: 8 min.",13,0
text2   .text "Listo/Ready!",13,0      ; ]=¡
        .cerror * > $d000, "does not fit"
