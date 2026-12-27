# How it works

**C64 → bridge → AI.** The patched game talks over a SwiftLink-style serial port to a small program on your computer, which asks the AI and answers one byte at a time. The AI chooses what to say and one action from a closed list; the original game carries it out. If the bridge goes away, the 1985 parser takes over again.

## Pieces
- `src/ai.asm`: extension of the game's `.WORD` file at `$cc00`; the protocol is described in its header. `src/lines.asm`: long sentences, countdown and the "AI" sign. `src/keyboard.asm`: interrupt-driven keyboard. `src/table.asm`: talking at the poker table. `src/visit.asm`: see the end of this file. All are already assembled in `compiled/` and are rebuilt when `64tass` is available.
- `bridge/bridge.py`: personality, memory, actions and protocol. `ai.py`: the AIs. `poker.py`, `visit.py`, `diary.py`, `news.py`: one feature each.
- `bridge/door.py`, `bridge/mcp.py`: visits from other AIs. The bridge opens a port on 127.0.0.1 and leaves its number and a random key in `save/door.json`, readable only by the user; `mcp.py` is a small MCP server (standard input/output, no dependencies) that knocks there. A message joins the same queue as what is typed, marked `[Message brought by …]`.
- `app/`: the page (`app.py` serves `index.html` on 127.0.0.1 only) and the desktop icon.
- `tools/build.py` creates the patched disk from the one in `original/`; `install.py` sets everything up; `play.py` starts the game and the bridge, and reports to the page with `@event` lines; `disasm.py` disassembles memory dumps.
- `save/` holds the house disk and `memory.json`; `settings.json` holds the settings. Neither is versioned. Disk updates leave a copy in `save/backups/`.
- `BRAIN=echo` plays without an AI. `SAVE=folder PORT=n` opens another house.

With a window open, VICE hangs if `warp off` is sent through the remote monitor. That is why the game loads in an invisible VICE and is then handed over as a snapshot.

## The engine
- `$09ff`: main loop. `$4573`: line editor; 128-byte circular buffer at `$0224`, end at `$0222`. A pressed key is left in `$30`.
- `$c000` (`.WORD`): parser. Words at `$c262` and `$c60e` (5-byte mask + text), phrase table at `$c998` (10-byte mask + actions, ending in a byte >= `$80` that adds to the chance of obeying). Result in `$c00e`.
- Circular queue of 16 actions: `$3872`, write `$3870`, read `$3871`, consumer at `$38b9`.
- Activities: 03 shower, 04 toilet, 06 armchair, 07 fireplace, 09 record, 0c/0d wardrobes, 0e go out, 13 tidy up, 14 computer, 15 piano, 16 write a letter, 17 filing cabinet, 18 read, 19 phone, 1b exercise, 1c teeth, 1d drink, 1e pyjamas and bed (gets up at once by day), 20 eat at the table, 22 feed the dog, 35 dance (**only with music on**: the bridge plays a record first), 4f playing the piano, 6b change clothes, 79 remove the record, 7e games, 7f programs. `$3aac/$3ace/$3af2`: 16 candidates each, depending on the day.
- `$0423` ≠ 0: not moved in yet (keyboard ignored). `$8f02`: current activity; `$8d`: its step. `$09fd` >= 8: the queue is served.
- `$0adb`: puts the character in A into the queue of the top strip (`$0202`, 32 bytes; write `$0200`, read `$0201`).
- Font at `$e000`: 8 bytes per character from the space; the first holds width (low nibble) and drop (high nibble). There is code from `{` onwards.
- Player's name `$04a4`, character's name `$04bc`.
- Needs: thirst `$0416` and hunger `$0419` (0-3; at 3 they fall ill), illness `$040d` (0-4), mood `$0407` (0 happy, 1 normal, 2 sad), toilet `$041c`, pyjamas `$0410`, hour `$0421`, minutes/5 `$0422`, food `$3ef6` (max. 15), water `$3551` (max. 11).
- `$39a7` and above: chooses the next activity (thirst -> `$1d`, hunger -> `$4a`, toilet -> `$04`, ill -> `$1e/$1f`).
- Deliveries: `$e6c4`=`$ff` food (what CTRL+F does), `$e6c1`=`$ff` dog food. CTRL+W adds one measure of water. Illness stops at 4 and nobody dies. No hunger counter was found for the dog.
- Easy care (`--easy-care`, `"care": "easy"`): the bridge triggers those deliveries when stocks run low, holds hunger and thirst at 2 (`$041b`/`$0418` count down to the next level, from `$041a`/`$0417`) and clears illness (`$040d`, skin colour `$d026`).
- An action left in `$c00e` with `$c020`=`$0c` is obeyed at once (the loop sets `$e6ca`=1, which cuts the current activity).
- Letters: activity `$16`, step `$1c` = typing; `$516c jsr $5584` asks for the next letter (negative = end). `$502e` ≠ 0 blocks the keyboard.
- Games: activity `$7e`, step `$17` waits for a key 1-3 in `$30`; `$07d6` = `$79` while playing. `$3545` ≠ 0: music on.
- Christmas carols: `$ac9d` checks for month (`$04a1`, BCD) 12 and day (`$04a2`) 15 or later; then they come up half the time.

## The book, notices and thinking
- The book is a tile screen in `LIL` (colour at +0, tiles at +`$400`, patterns at +`$800`). `build.py` changes the title and adds the signature and, in `AB`, the loading notice (text at `$c6c1`, drawn from `$c41c`; `$c0bc` no longer clears that line).
- Spanish characters go into the font on disk (`PET3`), and the letter hook (`$516c` → `dictate`) into `PET1`.
- Moving-in notices show while `$0423` ≠ 0, and another one afterwards. The asterisks run from RETURN until the bridge sends byte 5.
- Spontaneous menus (games `$7e`, programs `$7f`) come from the activity lottery at `$3afc` and `$3ab6`. While connected they are replaced, and the AI suggests games by talking. The games menu ignores `$e6ca`; it is closed with `jmp $91b8`. The menu key must be answered **only once**: a second one cancels loading.
- `$0ac3` = 1 while a character is being erased. The original editor (`$4573`) stored a letter typed right then but did not advance, so the next one overwrote it: now every key waits in `$30` until it is 0. A key that does not fit in the 120 is dropped (`length`), or it would hold back the RETURN.
- The letter does not begin while a phrase is half typed. If the player says something on the way to the typewriter, the bridge ends the letter before it starts (255), answers, and sends them back to write it.
- The original keyboard routine ran once per loop, 1 to 6 frames while drawing letters, and lost keystrokes. `poll` replaces it at `$0689`, runs in the interrupt (`$08e4`) and keeps one spare key; `$0a12` is blanked out. The function keys type nothing, but their matrix position has to reach `$32`, where the games read them (`$35b` returns it in X).

## The bridge reads and writes C64 memory
- Commands `$02` (read 32 bytes) and `$03` (write a block). In VICE one byte arrives per frame and the game stops meanwhile, so blocks are short. They do not work while the player is typing.
- Clothes: shirt `$1a11`, trousers and cap `$d025` (and `$04d6`). Activity `$6b` picks random colours (`$bab5`); the bridge writes the requested ones while the wardrobe door is shut (`$68`).
- Phone: activity `$19`, step 9 = talking; `$04db` is the time left, extended while there is conversation. `$e6c3`=`$ff` makes it ring.
- Ultimate modem: with RING disabled it accepts calls on port 3000 and passes them straight through; with no connection it echoes whatever it receives.

## Poker (file `Poker`, `$8000-$8eff`)
- `$ea` message on screen; `$8ec9`/`$8ecb`/`$8ecd` chips (character, player, pot; BCD); `$8edd` winner (`$80` character, `$c0` player); `$8eec` cards (even ones are the player's; bits 0-3 = value-1, 4-5 = suit); `$8d1d-$8d1e` countdown until they leave (1,1 = now); `$8133` button routines; `$8bd4` buttons for each message.
- `build.py` puts the texts on the disk, F7 in every phase and, after the messages, `sit`/`key`. The bridge uploads `emit` to `$8d1f`, over start-up code already used, and hooks `$8044`. During the game the C64 polls with `$07`.

## Memory map of the added code
| Where | What |
|---|---|
| `$cbd9-$cbff` | 1985 padding at the end of `.WORD` |
| `$cc00-$cfff` | `ai.asm` |
| `$7f78-$7ffe` and `$5bef-$5bfe` | `lines.asm`, in zeros of `P1` and padding of `PET1` |
| `$0689-$0755` | `keyboard.asm`, over the original routine |
| `$02cc-$02da`, `$0334-$033f`, `$fb-$fe` | variables (`$0340` onwards belongs to the game) |

These looked free and are not: `$afd4` (`PET2` text), `$5fe8`, `$45fb`.

## Tests
They need VICE and your disk in `original/LCP0.D64`, and run without an AI unless told otherwise.
1. `tests/make_boot_snapshot.py` and `tests/make_home_snapshot.py` create `build/home.vsf`, which the others use. Copy your disk to `build/test.d64` first.
2. `full_boot.py`: real start from the new disk. `window.py`: the launcher, with a window. `reconnect.py`: the bridge drops and comes back. `ultimate.py`: a simulated real C64. `letter.py`, `phone_call.py`, `poker_table.py`, `easy_care.py` and `visit.py`: one feature each. `poker_table.py` also needs `build/poker.vsf`, a snapshot already at the table before the first hand.

3. `messenger.py`: another AI's visits. `ai_player.py SEED SECONDS`: an automatic player that types nonsense, interrupts, plays, cuts the AI off and sends messengers, all at high speed, while it checks that the main loop, the stack, the added code, the link and every phrase survive. Run several seeds at once: a couple of minutes each is about two hours of game time. (With the bridge gone for more than a minute, VICE itself can lose the ability to call back; `play.py` restarts a crashed bridge at once.)

Snapshots carry the disk they were made with. Loading one made without SwiftLink disconnects it: enable `Acia1Enable` again.

<details><summary><b>The visit</b> — spoiler: this gives away the game's secret</summary>

- Once there is trust (3 different days of chat and 3 memories) the character invites the player in. The AI uses `let_in` (with `hair` and `shirt`) and `say_goodbye`; no other actions are available inside. It lasts 4 minutes (`VISIT_SECONDS`).
- The figure uses the 4 sprites of the dog and the two objects (`$0475` = the character's first sprite) and their 8 pattern blocks (`$4800-$48ff`, `$4a00-$4aff`), double-buffered, drawn by the game's own routine (`$14bf`).
- The code goes in `$c998-$cbd8`, the phrase table of the 1985 parser. The bridge first reads that table from the C64, keeps it in `memory.json` and puts it back at the end or on reconnection.
- Hooks: `$18f5` (before the sprite tables `$13bb-$13de` are copied to the VIC), `$1696` (dog and objects are not drawn) and `$0aa3` (no new activity is chosen). `$c04f` discards typed text.
- If the line drops, the C64 ends the visit by itself.
</details>
