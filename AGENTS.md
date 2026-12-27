# If you are asked to install this

This is a mod for *Little Computer People* (Commodore 64, 1985): the character talks through the AI the person already has on their computer.
**Everything is done**: there is nothing to program, compile or study. The installer does the work; you run it and ask for whatever is missing.

1. Clone or download the project to a permanent folder (not a temporary one), such as `~/somebodys-home`.
2. `python3 tools/install.py --status` (on Windows, `py`): shows which AI, emulator and disk are there. It changes nothing.
3. Ask the person, in their language and all at once:
   - where their `.d64` game disk is. The game is copyrighted: **do not look for it or download it from the internet**;
   - whether they will play in the emulator or on a C64 with an Ultimate. If the latter, the IP address shown in its menu;
   - whether they want a desktop icon, and which AI they prefer if there are several.
4. If VICE or Python is missing, offer to install it and wait for them to agree.
5. `python3 tools/install.py --disk "PATH" --ai AI --mode emulator --icon`, or `--mode c64 --c64 IP`.
   If anything is missing it stops with `MISSING: …` and the options. Fix it and run it again, as many times as needed.
6. When it says `READY`, explain how to play: open the icon, press "Play" on the page, wait for "You can talk now", click the game window, type and press RETURN.
   In c64 mode, also pass on the modem settings it prints.

If you are Claude Code, offer (do not do it unasked) to connect yourself to the game, so the person can send messages to the character from any chat: `claude mcp add --scope user somebodys-home -- python3 "FOLDER/bridge/mcp.py"`.

Do not change anything in `src/`, `compiled/`, `tools/`, `app/` or `bridge/` to install it. If it fails, show the message as it is and see "If something goes wrong" in `README.md`.
