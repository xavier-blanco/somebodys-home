# Somebody's Home

**An unofficial AI mod for *Little Computer People* (Commodore 64, 1985).** The person living in your computer finally talks back, through the AI you already have. No API keys, no sign-up.

They answer in whatever language you type, remember what you tell them, get hungry, write letters, keep a diary, gossip about you on the phone and may bluff at poker.

![A real conversation: the character answers, then goes and lights the fire](docs/images/demo.gif)

*A real, unscripted conversation, sped up 1.5×.*

**The game is not included.** The mod patches a copy of your own disk; the original is never changed.

> **Early release.** Tested on one Mac, with the VICE emulator and Claude Code. Windows, Linux, the other AIs and real C64 hardware are supported in the code but have not been tried for real. Reports are welcome.

## What you need
- **Your game disk** as a `.d64` file: the American Activision edition.
- **An installed AI**: Claude Code, Codex, Gemini CLI, Ollama or LM Studio. Chat websites won't work.
- **Somewhere to play**: this computer, with the free [VICE](https://vice-emu.sourceforge.io) emulator, or a C64 Ultimate, Ultimate 64 or C64 with an Ultimate II+ (these don't need VICE).
- **Python 3.9 or later** ([download](https://www.python.org/downloads/)).

## Getting started
[Download the project](https://github.com/xavier-blanco/somebodys-home/archive/refs/heads/main.zip) to a permanent folder and open **"Somebody's Home"** (`.command` on Mac, `.bat` on Windows; on Linux, `python3 app/app.py`).
A page opens in your browser, in English or Spanish, and guides you through three steps. At the end it offers to put an icon on your desktop; you can also do that later in *Settings*.

On a Mac you may see a warning the first time: System Settings → Privacy & Security → "Open Anyway". On Windows: "More info" → "Run anyway".

Or tell Claude Code or Codex: `install this for me: https://github.com/xavier-blanco/somebodys-home`

## Playing
Press **Play**. When it says "You can talk now", type a sentence and press RETURN.

- **On the computer:** the first time takes about a minute, while they move in. To finish, close the game window.
- **On a real C64:** the computer calls the C64 and must stay on. Loading takes about 2 minutes and moving in about 8.
- "AI" in the sky means you're connected; without it, it's the 1985 game. A countdown appears there when you have 60 letters or fewer left.

### Things to try
![Talking over a hand of poker](docs/images/poker.png)

- **Chat about anything**: `hi, who are you?`, `how do I boil an egg?`, `what do you know about me?`
- **Ask for things**: `light the fire`, `play the piano`, `put on something green`, `write me a letter`, `fancy some poker?`
- **Talk about today**: `what happened today?` They see the headlines on TV and have opinions.
- **Eavesdrop**: `call your mother`, and read what they say about you.
- **Snoop**: read their diary on the page after each game.
- **Look after them** as in 1985: CTRL+F brings food, CTRL+W water, CTRL+D food for the dog (CTRL is the Tab key in VICE). If you only want the company, choose *Easy* care in *Settings* and they will never fall ill.

And give it time. They say that once they really trust you, **something wonderful** may happen.

The full list, with the original 1985 commands and keys: **[GUIDE.md](GUIDE.md)**.

## Let your own AI visit them
Your little person can also get visitors from outside the C64. Connect the game to Claude Code once:

```
claude mcp add --scope user somebodys-home -- python3 "/full/path/to/somebodys-home/bridge/mcp.py"
```

Then, with the game open, say things like these in any new Claude Code chat:

- `tell Ian to play the piano`
- `how is Ian? If he needs anything, take it to him`
- `when you finish this job, let Ian know and ask him to put a record on`
- `what did he write in his diary yesterday?` (works with the game closed too)

They still have a will of their own: your AI passes the message, and they decide. Other assistants that support local MCP servers (the Claude desktop app, Codex, Gemini CLI) should work with the same command, `python3 …/bridge/mcp.py`, but have not been tried yet. A chat on a website can't reach your computer, so it won't work from there.

## Privacy
The page is only visible from your computer. What you say goes to the AI you choose and nowhere else. The mod downloads public BBC headlines every three hours so your little person can comment on them; you can turn that off in *Settings*. Your house, memories and diary live in `save/`. If you connect your own AI assistant, it can read the diary and the conversations when you ask it about them.

## If something goes wrong
- The page says what is happening, with the full message under "Details".
- `python3 tools/install.py --status` shows what is there and what is missing.
- `python3 bridge/ai.py --test claude` checks the AI on its own.

## For developers
How it works, the memory map and the tests: **[docs/engine.md](docs/engine.md)**.

## Legal
This is a fan project, not affiliated with, authorised or endorsed by Activision or the game's authors. *Little Computer People* and other names belong to their respective owners and are used only to say what the mod works with. No game disk or program is distributed here; the pictures above are screenshots of the mod running.

The mod's own code is released under the [MIT License](LICENSE), © 2026 Xavier Blanco. The license does not cover the original game.
