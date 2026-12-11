<div align="center">

# DQIX Enhanced AR

**An Action Replay style cheat menu, built into DQIX Enhanced.**

[![Release](https://img.shields.io/github/v/release/mogelpeter/DQIX-Enhanced-AR?style=flat-square&color=2b6cb0)](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/mogelpeter/DQIX-Enhanced-AR/total?style=flat-square&color=2f855a)](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases)
[![License: GPL v3](https://img.shields.io/github/license/mogelpeter/DQIX-Enhanced-AR?style=flat-square&color=718096)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20Steam%20Deck-4a5568?style=flat-square)](#install)
[![Status](https://img.shields.io/badge/status-stable-b7791f?style=flat-square)](#)
[![Written in](https://img.shields.io/badge/written%20in-C%20%2B%20Python-b7791f?style=flat-square)](#)
[![Built for](https://img.shields.io/badge/built%20for-DQIX%20Enhanced-b7791f?style=flat-square)](https://github.com/sackchief/dqix-enhanced)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/Vb48qwrg9B)
[![Discord user](https://img.shields.io/badge/Discord-%40mogelpeter-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/Vb48qwrg9B)

[Download](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest) &nbsp;|&nbsp; [Install](#install) &nbsp;|&nbsp; [Using the cheats](#using-the-cheats) &nbsp;|&nbsp; [With friends](#playing-with-friends) &nbsp;|&nbsp; [Troubleshooting](#troubleshooting)

</div>

---

Cheats for [DQIX Enhanced](https://github.com/sackchief/dqix-enhanced) (Dragon Quest IX on PC), in the style of an R4 / Action Replay menu and part of the game itself. Switch a cheat on while you play: no restart, no rebuild, no second program.

| | |
|---|---|
| **Over 100 cheats** | Speed, camera, gold and experience, party, battle, items, treasure maps, alchemy, unlocks, records and more. |
| **Battle any monster** | All 288 monsters, the 55 bosses, and the legacy bosses at Lv 50 and Lv 99, chosen while you play. Also how many of it. |
| **Battle cheats** | A live list of everyone in the current fight: heal, buff, never go down, put an enemy to sleep, defeat it. |
| **Challenges** | Change the difficulty (monster strength and shop prices x0.5 to x3), no spells, no abilities, random encounters and bosses. |
| **Windows, Linux, Steam Deck** | A window of its own on Windows; part of the in-game menu on Linux and the Deck (controller, keyboard, mouse). |
| **Playing with friends** | Cheats travel with your button presses, so every PC in a session stays in sync. |
| **Save editor and treasure maps** | The DQIX project's browser editor opens with your save loaded (downloaded on first use), plus the map search website. |

The ROM and the game itself are never part of this repo. Both the European and the USA version work.

## Contents

[Install](#install) · [Using the cheats](#using-the-cheats) · [Playing with friends](#playing-with-friends) · [Updating](#updating) · [How cheats are checked](#how-cheats-are-checked) · [Is it safe?](#is-it-safe) · [Troubleshooting](#troubleshooting) · [Uninstall](#uninstall) · [For development](#for-development)

---

## Install

You need DQIX Enhanced **built once with your own ROM**, then this download: **`release-<version>.zip`** from the [latest release](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest). Close the game before installing.

### Windows

1. Extract the whole zip (right-click, **Extract All...**).
2. Double-click **`Install.bat`**. It asks where your DQIX Enhanced folder is (the one with `BUILD.bat`; it usually finds it), puts the files in and builds the cheats into the game. The first time takes a few minutes.
3. Start the game (`game\dqix.exe`) and open **Cheats > Cheats...** in the menu bar.

If Windows says **"Windows protected your PC"**: **More info**, then **Run anyway**.

<details>
<summary><b>Never built DQIX Enhanced? Step by step from zero</b></summary>

<br>

You need a Windows 10 or 11 PC (64-bit), about 4 GB free and an internet connection. Everything is done by double-clicking.

> **About the ROM.** The game is *not* included, and neither this project nor DQIX Enhanced can give it to you. You need a `.nds` file made from **your own Dragon Quest IX cartridge**. It stays on your PC.

1. Open <https://github.com/sackchief/dqix-enhanced>, click the green **Code** button, then **Download ZIP**.
2. Extract the ZIP, move the folder to **Documents** and give it a short name such as `DQIX-Enhanced` (not on the Desktop or in OneDrive: syncing can disturb the build).
3. In that folder double-click **`Install Dragon Quest IX.bat`**. It asks for your ROM, installs free build tools (MSYS2) and builds the game. **10 to 20 minutes**; black windows with scrolling text are normal.
4. Press **Play now** to check that the game starts, then close it.
5. Now install the cheats as above.

If it can't find your ROM, copy the `.nds` file (or a zip with it inside) into the folder's **`rom`** folder and double-click **`BUILD.bat`**.

</details>

### Linux and Steam Deck

For SteamOS and 64-bit Linux (x86_64 or ARM64 with glibc: Ubuntu, Debian, Fedora, Arch, immutable systems...). You need Python 3, which SteamOS and nearly every Linux have, and DQIX Enhanced built once (`./BUILD.sh <your ROM>`, or its launcher). No root rights: on a system without a compiler the game's own `BUILD.sh` downloads its build tools into the game folder (about 400 MB, once).

1. Extract the zip.
2. **Steam Deck:** in **Desktop Mode** double-click **`Install-Linux.desktop`** (confirm *Execute* / *Continue* if asked).
   **Any Linux:** or run `sh Install.sh` in a terminal in that folder.
   The installer finds your DQIX Enhanced folder (the one with `BUILD.sh`, also on an SD card or in a launcher's folder).
3. Start the game as you always do, open its menu (**Esc**, **Select + Start** or the **Guide** button) and choose **Cheats > Cheats...**.

---

## Using the cheats

The **Cheats** menu in the game:

| Entry | What it opens |
|---|---|
| **Cheats...** | The cheat list. On Windows a window next to the game; on Linux lists in the in-game menu. |
| **Battle cheats...** | Only what is in the current fight, per party member and enemy. |
| **Save editor...** | Your save in the editor website. **Export** puts the edited save into the game, which restarts with it. |
| **Treasure maps...** | The treasure map search website. |
| **What is this?** · **Check for update...** | A short explanation, and a look for a newer version. |

**Pages:** Enabled (everything that is on), Speed & comfort, Camera, Experience & gold, Party, Battle, Challenges, Items, Treasure maps, Alchemy, World, Unlocks, Records & quests, Fun, Miscellaneous (only what you add yourself). The search finds a cheat on any page (all words must fit). What you switch on is saved and comes back the next time you start the game. Nothing is on until you switch it on.

| Kind | What it does |
|---|---|
| **Switch** | Works from now on, until you switch it off. |
| **Use** | Does it once, now (99 of every shield, all Zoom places...). |
| **Choice** | One of several: experience x2 ... x128, movement speed, a vocation, a monster. |
| **With buttons** | Switch it on, then hold the buttons in the game ("hold L+R"). *Use* does it without them. |

| Label | Meaning |
|---|---|
| `untested` | Not fully tried in the game. **Save first.** |
| `next start` | Takes effect when the game starts again (*Always fast forward*, *Instant loading*, *Metal slimes only*). The menu offers the restart. |
| `needs a rebuild` | A code mod that can't switch while playing. No included cheat needs it; one of your own or from a newer R4 list might. |

- **Battle cheats:** for the party *Never go down*, HP/MP 999, revive, high tension, Coup de Grace ready, effects that last the whole battle, all buffs, all debuffs, invincible; for enemies defeat, HP 1, MP 0, refill, buffs, debuffs, sleep, poison, stun, confuse. Only who is really in the fight is listed.
- **Share / Import:** *Share* copies what you have on as one line of text; a friend copies it and presses *Import* to get the same cheats.
- **Your own cheats:** put an Action Replay code in a text file in `mods/system/cheats`, see [`USER GUIDE.txt`](USER%20GUIDE.txt), "Make your own".

On Linux, playing alone, the game waits while the menu is open. In Steam Deck **Game Mode** the clipboard (Share / Import), the web pages and updating from inside the game may not work: use Desktop Mode for those.

---

## Playing with friends

Every player needs the cheats installed (same version).

1. Host and join as usual (**Wireless > Play with friends**).
2. Use the cheats as when alone. **Only the host has to switch them on:** guests get the host's cheats for their own character automatically and can switch any of them off. Their own switches come back when the session ends. `DQIX_AR_NO_HOST_CHEATS=1` turns the automatic part off.

- Live cheats can be switched during a session. Options that need a restart or a rebuild are locked until it ends.
- *Instant loading* only works alone.
- If one player's game lacks the cheats (or has another version), the first cheat puts the session out of sync.
- A broken session is written to `mods/system/session-incidents.txt` with the cheats that were on: send that file when reporting it.

Why it works this way: in a session every PC computes every player's DS and all must agree, so a cheat is sent like a button press and carried out on every PC in the same frame.


---

## Updating

| | Windows | Linux / Steam Deck |
|---|---|---|
| New version of the cheats | Confirm the box in the game, or run `mods\Update.bat` | Confirm the box in the game, or `sh mods/Update.sh` |
| After an update of the game | Nothing (its updater puts the cheats back). If the game no longer builds with them, a box offers to go back to the version the cheats were tested with (`mods\Downgrade.bat`) | `sh mods/Apply.sh` |

Your settings, switches and save are kept. The cheats are a few small, marked changes (`>>> mods ... <<< mods`) that are put into the game's source before it is built; if a newer game wrote one of those places differently, that part is skipped with a message and the rest still works.

---

## How cheats are checked

An Action Replay code is written for a real DS, where it may change anything. Here the game's program is compiled PC code, so before a code is offered it is checked against **your own ROM**:

- **Changes data:** carried out by the game at one fixed point of each frame. It can only write the DS's main memory, and a code that would loop forever is cut off.
- **Changes instructions:** every instruction must be in your ROM where the code says. While the cheat is on, that one function runs in the game's ARM interpreter with the change in it.
- **Can't be checked** (own routines, jumps outside the program, self-writing code, DS hardware, anti-piracy and Wi-Fi codes): left out.

These checks can't tell what a data cheat does to your **save**: "max everything" codes can make a save odd. Keep backups.

The list comes from the community's R4 database (DeadSkullzJr's NDS(i) Cheat Databases, 217 codes for the European version, 272 for the USA one) plus hand-made cheats.

---

## Is it safe?

The installer and the cheats are plain scripts and C source: nothing is obfuscated, and every line is in this repo.

- **What the installer does:** copies the files into your game folder's `mods` folder and builds the game. It keeps a few small text files in `%LOCALAPPDATA%\DQIX-Enhanced-AR` (Windows) or `~/.local/state/dqix-enhanced-ar` (Linux). No administrator or root rights, no registry entries, services or startup items.
- **What it downloads:** from GitHub, the newest release of this project (its SHA-256 is checked before anything runs) and, only if you say yes, DQIX Enhanced. Build tools come through the game's own installer.
- **Check the download:** every release page states the zip's SHA-256 (`Get-FileHash` in PowerShell, `sha256sum` on Linux). Releases are scanned with Windows Defender before publishing.
- **Windows warns or Defender flags it?** SmartScreen warns about every unsigned program. If Defender flags a file, please [report it to Microsoft](https://www.microsoft.com/wdsi/filesubmission) and open an issue here.

---

## Troubleshooting

| Problem | What to do |
|---|---|
| The installer *"cannot find its files"* | Extract the whole zip first. |
| *"This is not a DQIX Enhanced folder"* | Pick the folder with `BUILD.bat` / `BUILD.sh`. |
| *"The game is still running"* | Close the game and run the installer again. |
| No **Cheats** in the game's menu | Run `mods\Apply.bat` (Linux: `sh mods/Apply.sh`) and wait for the build. |
| The build fails | Read the last lines of the window and `mods/system/bin/build.log`; check ~4 GB free space and the internet. |
| *Save editor* does nothing | Windows: run `Install.bat` again (it needs the .NET Framework 4 compiler). Linux: `xdg-open` must be there. |
| A session is OUT OF SYNC | Everyone needs the same version of the cheats. |
| *Windows:* `cmp: command not found` after a build | Harmless. |
| Something else | Press **F10** in the game: it saves a bug report and can open GitHub. |

Copies of your save made by the save editor are in `mods/system/save-backups` (the last 30).

---

## Uninstall

1. Close the game. Set `sync_cheats = no` in `mods/settings.txt`.
2. Run `mods\Apply.bat` (Linux: `sh mods/Apply.sh`): everything is taken out of the game and it is rebuilt.
3. Delete the `mods` folder. Your save is never touched.

---

## For development

[docs/NOTES.md](docs/NOTES.md) has the change notes.

```
Install.bat, installer/Install.ps1       Windows installer
Install.sh, installer/install.py         Linux installer
mods/Apply.*, mods/Update.*              build the cheats into the game; update them
mods/system/src/runtime/                 built into the game: mod_cheats.c (engine), mod_cheatwin.c (Windows window),
                                         mod_cheatmenu.c (Linux menu), mod_cheatcore.h (what both share), ...
mods/system/src/editor/EditorHost.cs     save editor helper (Linux: tools/editor_host.py)
mods/system/tools/                       catalog.py, apply_runtime_mod.py, ...
mods/system/cheats/                      the cheat lists
release/make_release.py                  builds and publishes the release zip
```

---

## Credits

- <img src="https://github.com/Duwang2.png?size=48" width="24" height="24" align="top"> **[Duwang2](https://github.com/Duwang2)** shared the source of his own DQIX trainer and skill table generator, which showed where learned spells and abilities are kept, what decides which a vocation may use, and how buffs and debuffs are laid out. "Every vocation can use every spell and ability" and "Effects last all battle" are built on that. Later changes from Duwang2 added "Battle any monster you want" (with the legacy bosses), better "Always high tension" and "Coup de Grace always ready", and the update to "Any vocation, all spells".
- <img src="https://github.com/sackchief.png?size=48" width="24" height="24" align="top"> [DQIX Enhanced](https://github.com/sackchief/dqix-enhanced) by sackchief is the game port all of this is built into.

## License

**GNU General Public License v3.0 or later** (see [`LICENSE`](LICENSE)), the same as DQIX Enhanced.

- The JetBrains Mono fonts in `mods/system/fonts` are under the SIL Open Font License (see the file next to them).
- The save editor is the DQIX project's own editor, downloaded on first use; it is not part of this repo or license.
- The ROM and the game itself are never part of this repo.
