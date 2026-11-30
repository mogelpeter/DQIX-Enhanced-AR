<div align="center">

# DQIX Enhanced AR

**An Action Replay style cheat menu, built into DQIX Enhanced.**

[![Release](https://img.shields.io/github/v/release/mogelpeter/DQIX-Enhanced-AR?style=flat-square&color=2b6cb0)](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/mogelpeter/DQIX-Enhanced-AR/total?style=flat-square&color=2f855a)](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases)
[![License: GPL v3](https://img.shields.io/github/license/mogelpeter/DQIX-Enhanced-AR?style=flat-square&color=718096)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20Steam%20Deck-4a5568?style=flat-square)](#linux-and-steam-deck)
[![Last commit](https://img.shields.io/github/last-commit/mogelpeter/DQIX-Enhanced-AR?style=flat-square&color=718096)](https://github.com/mogelpeter/DQIX-Enhanced-AR/commits/main)
[![Built for](https://img.shields.io/badge/built%20for-DQIX%20Enhanced-b7791f?style=flat-square)](https://github.com/sackchief/dqix-enhanced)

[Download](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest) &nbsp;|&nbsp; [Quick install](#quick-install) &nbsp;|&nbsp; [Linux](#linux-and-steam-deck) &nbsp;|&nbsp; [Beginner guide](#step-by-step-for-complete-beginners) &nbsp;|&nbsp; [Troubleshooting](#troubleshooting)

</div>

---

A cheat list and code mods for [DQIX Enhanced](https://github.com/sackchief/dqix-enhanced) (Dragon Quest IX on PC), in the style of an R4 / Action Replay cheat menu, built into the game's own menu bar. Switch a cheat on while you play: no restart, no rebuild.

## Highlights

| | |
|---|---|
| **218 live cheats** | Code mods included, none needs a rebuild. Launch options such as *Battle any monster you want* (288 monsters). Every cheat is checked against your own ROM before it can run, so it cannot crash the game, and every shipped one was tried out in the game (*untested* marks only codes you add yourself or a newer R4 list). |
| **A Cheats tab in the game** | *Cheats...* opens the list in a window of the game itself. There is no separate cheat program. The tab is put back automatically after the game updates itself. |
| **Solo or with friends** | Cheats travel with the buttons, so every PC in a session stays in sync. |
| **Save editor and Treasure maps** | The DQIX project's browser editor opens with your save already loaded (downloaded on first use, needs the internet once, not part of this repo), plus the map search website. |
| **Five languages** | The save editor speaks English, Deutsch, Francais, Espanol and Italiano. Game words, item names included, come from your own ROM. |
| **Your save is protected** | The editor copies your save to `mods\system\save-backups` before it writes (the last 30 are kept). |

The ROM and the game itself are never part of this repo.

> **New here?** Download the zip from the [latest release](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest) and open **`USER GUIDE.txt`** in it: the full manual, install included.

---

## Contents

1. [Quick install (if you already have DQIX Enhanced)](#quick-install)
- [Linux and Steam Deck](#linux-and-steam-deck)
2. [Step by step for complete beginners](#step-by-step-for-complete-beginners)
3. [Using the cheats](#using-the-cheats)
4. [How the Cheats tab works, and why it survives updates](#how-the-cheats-tab-works)
5. [Playing with friends](#playing-with-friends)
6. [Why the cheats can't break your game](#why-the-cheats-cant-break-your-game)
7. [Settings](#settings)
8. [Troubleshooting](#troubleshooting)
9. [Uninstall](#uninstall)
10. [For development](#for-development)

---

## Quick install

Windows; for Linux see [below](#linux-and-steam-deck).

1. Build DQIX Enhanced once (its installer, or its `BUILD.bat`, with your own ROM).
2. Download **`release-<version>.zip`** from the [latest release](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest), extract it and double-click **`Install.bat`**. It asks where your DQIX Enhanced folder is (the one with `BUILD.bat` in it; it usually finds it itself), puts the files in and builds the **Cheats** tab into the game (a few minutes the first time).
3. Start the game as always with `game\dqix.exe`. Whether you want cheats is up to you: open **Cheats > Cheats...** in the menu bar and switch on what you like.

The installer checks the requirements first (Windows, free space, your ROM, the build tools, the C# compiler for the save editor) and offers to fix what is missing; it remembers that it checked. It also looks for a newer version on GitHub and installs it for you. The game itself tells you when a new version is out (a box a few seconds after the start): confirm it and the game closes, updates and starts again.

Trouble? `mods\system\dev.bat doctor` says what is missing and how to fix it.

---

## Linux and Steam Deck

The same cheats, in the game's own menu, on the Steam Deck and on 64-bit Linux (x86_64 or ARM64 with glibc: SteamOS, Ubuntu, Debian, Fedora, Arch, immutable systems...). You need Python 3 (SteamOS and nearly every Linux have it) and DQIX Enhanced built once with your own ROM (`./BUILD.sh <your ROM>`, or its launcher). No root, no `pacman` / `apt`: on a system without a compiler the game's own `BUILD.sh` downloads its build tools into the game folder (about 400 MB, once).

1. Download **`release-<version>.zip`** from the [latest release](https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest) and extract it.
2. **Steam Deck:** switch to **Desktop Mode**, open the extracted folder and double-click **`Install-Linux.desktop`** (confirm *Execute* / *Continue* if asked). **Any Linux:** or run `sh Install.sh` in a terminal in that folder. The installer finds your DQIX Enhanced folder (the one with `BUILD.sh`, also on an SD card or in a launcher's folder), puts the files in and builds the cheats into the game.
3. Start the game as you always do (`game/play.sh`, your launcher, or Steam), open its menu (**Esc**, **Select + Start** or the **Guide** button) and choose **Cheats > Cheats...**.

| | |
|---|---|
| Update the cheats | `sh mods/Update.sh` (in the game folder) |
| After an update of the game | `sh mods/Apply.sh` (puts the Cheats menu back) |
| Remove | `sync_cheats = no` in `mods/settings.txt`, `sh mods/Apply.sh`, delete `mods` |

Different from Windows: the cheat list is part of the in-game menu (usable with a controller), not a window of its own; playing alone, the game waits while it is open. The save editor and the treasure maps open in your browser (`xdg-open`). In Steam Deck Game Mode the clipboard, the web pages and updating from inside the game may not work: use Desktop Mode for those.

---

## Step by step for complete beginners

This guide assumes nothing. You need a Windows 10 or 11 PC (64-bit), about 4 GB of free space and an internet connection. Everything below is done by double-clicking files; you never have to type anything.

> **About the ROM.** The game is *not* included, and neither this project nor DQIX Enhanced can give it to you. You need a ROM file (ending in `.nds`) that you made yourself from **your own Dragon Quest IX cartridge**. The USA and European versions work. Your ROM stays on your PC; nothing is uploaded.

### Step 1: Get DQIX Enhanced (the game itself)

1. Open <https://github.com/sackchief/dqix-enhanced> in your browser.
2. Click the green **Code** button, then **Download ZIP**.
3. Open your **Downloads** folder, right-click the ZIP file and choose **Extract All...**, then **Extract**. Move the extracted folder to your **Documents** folder and rename it to something short, for example `DQIX-Enhanced`. (Avoid putting it on the Desktop or in OneDrive: syncing can disturb the build.)

### Step 2: Build the game from your ROM

1. Open the folder and double-click **`Install Dragon Quest IX.bat`**.
2. Windows may show a blue box **"Windows protected your PC"**. This is normal for files from the internet. Click **More info**, then **Run anyway**.
3. A window walks you through it: it asks for your ROM file, where to put the game (Documents is fine) and whether you want shortcuts. Just follow it.
4. The first time it installs free build tools (called MSYS2) and builds the game. **This takes 10 to 20 minutes.** Black windows with scrolling text are normal: leave them alone until they close on their own.
5. At the end press **Play now** to check that the game starts. Close the game again (Esc, or the X of the window).

If it says it can't find your ROM, copy the `.nds` file (or a `.zip` that has it inside) into the **`rom`** folder inside the DQIX Enhanced folder and double-click **`BUILD.bat`** instead.

### Step 3: Get the cheats

1. Open <https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest> and download **`release-<version>.zip`**.
2. Right-click the ZIP in Downloads, **Extract All...**, **Extract**. You can leave the extracted folder where it is.

### Step 4: Install the cheats

1. Open the extracted folder and double-click **`Install.bat`**. If Windows says **"Windows protected your PC"**: **More info**, then **Run anyway**.
2. A window asks whether the DQIX Enhanced folder it found is the right one (the one with `BUILD.bat` in it, from Step 1). If it found none, or you say *No*, a folder window opens: pick the folder.
3. Wait. The installer puts the files into that folder's `mods` folder and builds the **Cheats** tab into your game. **A few minutes the first time.** Do not close the window; it says *"Done."* when it is finished and offers to start the game.

Make sure the game is **closed** while installing. If it is still running the installer tells you so; close the game and press *Retry*. Your choices in the game and your save are kept.

### Step 5: Play with cheats

Start the game (`game\dqix.exe`). In the menu bar at the top of the window open **Cheats > Cheats...**. A window opens (the game keeps running): pick a page, tick a cheat, and it is on at once. *Use* carries out a "once" cheat. Choices (experience x2, x4...) are a drop-down with *Off* and the options. Cheats that use buttons say which ones to hold ("hold L+R"). The **Enabled** page lists everything that is on, and the search box finds any cheat. What you tick is saved and sent again by itself the next time the game starts. *Cheats > Save editor...* and *Treasure maps...* open the editor / the map search in your browser; the editor's language box is in the page.

The very first time after an update of the cheats the game is built once (a few minutes). After that, switching cheats, including almost all code mods, needs no rebuild. (Options for the *next start*, like "Battle any monster", are applied when the game starts; the window offers to restart it.)

### If something goes wrong

- A black window shows an error: take a photo or copy the text, and see [Troubleshooting](#troubleshooting).
- The game does something odd: press **F10** in the game. It saves a bug report and can open GitHub for you.
- Your save: don't worry, copies are in `mods\system\save-backups`.

---

## Using the cheats

The cheat window has pages on the left: **Enabled** (everything that is on), then Speed & comfort, Camera, Experience & gold, Party, Battle, Items, Treasure maps, Alchemy, World, Unlocks, Records & quests, Fun and Miscellaneous. Big pages are folded into sections you click open (Party: Whole party, Hero, Player 2-4; Battle: Party buffs, Enemy debuffs, Monster AI, Encounters). The search box above them looks through every page (all words must fit; inside a choice like *Battle any monster you want* only the fitting options are offered; the first 60 hits are shown). Keep the window open while you play and switch cheats on the fly. The grey line under a cheat says who needs it in a session (*One player* in yellow, *All players* in pink), the buttons to hold (in blue) and its labels; hover a row for a longer explanation of what the cheat does.

Each cheat is one of these:

| Kind | What it does |
|---|---|
| **Switch** | On = it works from now on, every frame, like a ticked code on an R4. |
| **Use** | Carries the code out one time, now (99 of every shield, all Zoom places...). |
| **Button** (Vanish) | Press it to switch the cheat on; the button shows the state ("Vanished · show up") and pressing it again switches it off. |
| **Choice** | Experience x2 / x4 / ... / x128, movement speed, a vocation: only one can be on. |
| **With buttons** ("hold SELECT", "hold L+R"...) | Works like on a DS: switch it on, then hold those buttons in the game. *Use* does it right away without the buttons. |

The labels in the grey line:

| Label | Meaning |
|---|---|
| `untested` | From the R4 list and checked as far as a program can, but not tried here. **Save first.** |
| `needs a rebuild` | A code mod that can't switch while the game runs. None of the shipped cheats needs it; it can appear for a code of your own or from a newer R4 list. The window offers to rebuild the game (a few minutes) and start it again. |
| `next start` | Takes effect the next time the game starts ("Battle any monster you want", "Metal slimes only", "Instant loading"...). The window offers to restart the game. |

The Fun cheats (big head, size, hidden party) put the game back the moment they are switched off.

**Share** copies what you have on as one line of text to the clipboard; paste it to your friends. They copy it and press **Import** to get exactly the same cheats on (what they had on before is switched off).

You can also add your own cheats: put a text file in `mods\system\cheats` (see `USER GUIDE.txt`, section "Make your own").

---

## How the Cheats tab works

The game's menu bar (Game, Graphics, Screen, View, Wireless, Modern, Mods, **Cheats**, Help) gets one more entry with **Cheats...** (the window inside the game), **Save editor...** and **Treasure maps...**. Under the hood the window sends the cheats through a mailbox in the game, so they also work in a session with friends. Code mods work because the game is built once with a wrapper around every function a code mod touches; while a mod is on, that function runs in the game's ARM interpreter with the mod's instruction in it (`mods\system\src\runtime\livepatch.c`).

### Why it survives updates of the game

The tab is not a copy of the game's files: it is a handful of small, clearly marked changes (`>>> mods ... <<< mods`) that `mods\system\tools\apply_runtime_mod.py` puts into the game's source before it is built. An update of the game replaces those files, so:

- **Update from inside the game (Help > Check for updates):** the updater also runs `mods\Apply.bat apply` (the patcher) before it rebuilds, so the new game comes out with the tab, the cheats and your switches again. Nothing to do.
- **Update the cheats:** double-click **`mods\Update.bat`** in the game folder (or just run `Install.bat` again: it asks first). It looks for a newer release on GitHub, downloads it and installs it; your settings, cheat choices and save are kept. Or do it by hand: download the new `release-<version>.zip`, extract it and run its **`Install.bat`**; the files are replaced (the ones that are not in it any more are removed), every change is put back and the game is rebuilt.
- **A place the new version wrote differently:** it is skipped with a message and the rest still works.
- The update never deletes the `mods` folder, so what you switched on stays (`mods\system\menu-state.txt`).

To take everything out of the game again see [Uninstall](#uninstall).

---

## Playing with friends

The cheats work in sessions as long as every player's game has them built in.

In a session every PC runs every player's DS, and they must all compute exactly the same. So a cheat can't just be written into your PC's memory. It travels with your button presses instead: your game sends it to the others like a button, and every PC carries it out for your DS in the same frame.

1. Give every player this download; each extracts it and runs `Install.bat` once.
2. Host and join as usual (Wireless > Play with friends).
3. Use the cheats as when alone. **Only the host needs to switch cheats on:** a friend who joins gets the host's cheats automatically. While the session runs, the Cheats window of every guest shows the host's cheats as switched on and sends them for the guest's own DS (a note in the window says so); changes the host makes later follow. A guest can switch any of them off again. When the session ends the guest's own switches are back exactly as they were (they are never changed). Turn the automatic part off with the environment variable `DQIX_AR_NO_HOST_CHEATS=1`.

Notes:

- **When a session breaks** (out of sync, a player lost): the game logs it with the cheats that were on in `mods\system\session-incidents.txt` (send that file when something goes wrong).
- **Locked during a session** (greyed out, with the reason in the grey line): everything that would put the PCs out of sync if one PC had it different: the options that take effect at the next start (*next start*, e.g. the Nuzlocke randomizers, Metal slimes only, Battle any monster, Instant loading) and code mods that need a rebuild. Change those before the session. Every live cheat can be switched on and off during a session: it travels in your input stream, so every PC carries out the same change on the same frame.
- **Instant loading** only works alone; in a session the game keeps the cartridge's real timing by itself.
- If one player's game doesn't have the cheats in it, the first cheat puts the session out of sync (the title bar says so). Without cheats such a session plays normally.

---

## Why the cheats can't break your game

An Action Replay code is written for a real DS, where it may change anything at any moment. Here the game's program is compiled PC code. So before the cheat window shows a code, `mods\system\tools\catalog.py` runs it against a copy of **your own ROM's** program and sorts it:

- **Live cheat:** it only changes data. The game carries it out itself at one fixed point of each frame. A code can only write the DS's main memory, and a code that would loop forever is cut off.
- **Code mod:** it changes instructions. Every instruction was found in your ROM where the code says it is, and only those words are ever used. The game is built once with a wrapper around every function a code mod touches; while a mod is on, that function runs in the game's ARM interpreter with the mod's instruction in it. A code mod that can't run this way goes into the build instead (`needs a rebuild`); none of the shipped ones.
- **Not available:** it can't work here or can't be checked (adds its own routine, jumps out of the program, writes into the program, mixes program and data, DS hardware, doesn't fit your ROM, anti-piracy and Wi-Fi codes). It is left out of the cheat window and can't be switched on.

What a program can't check is what a data cheat does to your *save* ("Max everything" codes can make a save odd): that is what `UNTESTED` warns about and what the save backups are for.

The cheat list comes from the community's R4 database (DeadSkullzJr's NDS(i) Cheat Databases): 216 codes for the European version, 271 for the USA one, plus hand-made ones. Both ROM versions work; the game takes the list for your ROM's game code (YDQP or YDQE).

---

## Settings

`mods\settings.txt` (yes / no):

| Setting | Default | Meaning |
|---|---|---|
| `sync_cheats` | `yes` | Build the part that makes cheats work with friends (and the **Cheats** tab) into the game. `no`: leave it all out (no Cheats tab). |

---

## Is it safe? Windows warnings

The installer and the cheats are plain, readable scripts and C source: nothing is obfuscated or encoded, and you can read every line in this repo.

- **What the installer does:** copies the files into your DQIX Enhanced folder's `mods` folder, runs `mods\Apply.bat` to build the game, and keeps a few small text files in `%LOCALAPPDATA%\DQIX-Enhanced-AR` (the remembered folder and the requirement check). It needs no administrator rights and changes no registry entries, services or startup items.
- **What it downloads, and from where:** only from `github.com` / `api.github.com`: the newest release of this project (its SHA-256 is checked against the checksum GitHub states before anything is run), and, only if you say yes, DQIX Enhanced itself. MSYS2 (the build tools) comes through the game's own installer.
- **"Windows protected your PC" (SmartScreen):** shows for every program that is not code-signed by a paid certificate, whatever it does. *More info*, then *Run anyway*.
- **Check the download yourself:** every release page states the SHA-256 of the zip: `(Get-FileHash .\release-X.Y.Z.zip).Hash` in PowerShell must give the same. Every release is scanned with Windows Defender before it is published, and you can upload the zip to virustotal.com.
- **Defender flags something anyway?** That is a false positive: please report the file at <https://www.microsoft.com/wdsi/filesubmission> (and open an issue here).

---

## Troubleshooting

| Problem | What to do |
|---|---|
| *"Windows protected your PC"* | Click **More info**, then **Run anyway**. The files are plain batch scripts you can open in Notepad. |
| The installer says *"cannot find its files"* | You started it from inside the ZIP. Extract the whole ZIP first (right-click, **Extract All...**). |
| The installer says *"This is not a DQIX Enhanced folder"* | Pick the folder with `BUILD.bat` in it. The game is built the first time by the installer (it asks for your ROM). |
| *"The game is still running"* | Close the game, run `Install.bat` again. |
| The **Cheats** tab is missing in the game | The game was built without it (for example after a hand-made update). Run `Install.bat` or `mods\Apply.bat` once, wait for the build. |
| *"cmp: command not found"* at the end of a build | Harmless. To silence it: open the MSYS2 UCRT64 terminal and run `pacman -S diffutils`. |
| The build fails | Read the last lines of the black window; run `mods\system\dev.bat doctor`; check that you have ~4 GB free and the internet on. |
| *Cheats > Save editor* does nothing | The editor helper needs the C# compiler that comes with Windows 10/11 (.NET Framework 4); run `Install.bat` again. The cheat list works without it. |
| A friend's session says OUT OF SYNC | Everyone needs the same version of these cheats (and the same `needs a rebuild` mods, if you added any). See [Playing with friends](#playing-with-friends). |
| Something else | Press **F10** in the game: it saves a bug report and can open GitHub for you. |

---

## Uninstall

1. Switch your cheats off (the **Enabled** page lists everything that is on) and close the game.
2. Set `sync_cheats = no` in `mods\settings.txt` and double-click `mods\Apply.bat`: it takes the Cheats tab and everything else out of the game's source and rebuilds it.
3. Delete the `mods` folder.

Your save (`game\dqix.sav`) is never touched.

---

## For development

See [docs/WORKFLOW.md](docs/WORKFLOW.md) (fast loop, which test for which change, moving to another PC) and [docs/NOTES.md](docs/NOTES.md) (change notes). `USER GUIDE.txt` is the full user manual (it is in the release zip next to `Install.bat`).

Layout:

```
USER GUIDE.txt       the full manual (also first in the release zip)
Install.bat, installer\Install.ps1  the installer (asks for the game folder, copies mods\, runs Apply.bat); release\ builds release.zip
Install.sh, installer/install.py, mods/Apply.sh, Update.sh   the same on Linux
mods\Apply.bat       the patcher: cheat list for your ROM, cheats into the game's source, build, save editor helper
                            (also run by the game's updater and by the Cheats window for a rebuild)
mods\settings.txt           sync_cheats
mods\system\src\runtime\    mod_cheatwin.c (the cheat window), mod_cheats.c, ar_engine.h, mod_menu.c, livepatch.c, ... (built into the game)
mods\system\src\editor\     EditorHost.cs (save editor helper)
mods\system\tools\          catalog.py, apply_runtime_mod.py, apply_code_mods.py, build_stamp.py, dev.py, dqre.py, ...
mods\system\tests\          headless regression tests (run with dev.py test ...)
mods\system\dev.bat         developer helper (dev.py): doctor, deploy, test, scratch
docs\                       WORKFLOW.md (developer loop), NOTES.md (change notes)
mods\system\cheats\         the cheat lists (R4 database + hand-made, yours too)
```

The marked places in the game's source are listed in `SITES` in `apply_runtime_mod.py`; `mods\system\tests\test_runtime_patch.py` checks that they go in, out and in again identically.

---

## Credits

- <img src="https://github.com/Duwang2.png?size=48" width="24" height="24" align="top"> **[Duwang2](https://github.com/Duwang2)** helped with the battle and spell features. He shared the source of his own DQIX trainer (`cheats.c`) and the skill table generator (`gen_skills.py`): where a character's learned spells and abilities are kept, which game functions decide what each vocation may use, and how a fighter's buffs and debuffs are laid out in memory. That is what the "Every vocation can use every spell and ability" cheats and the corrected "Effects last all battle" switch are built on. A later set of changes from Duwang2 added "Battle any monster you want" (including legacy bosses at a chosen level), the real-battle-state versions of "Always high tension" and "Coup de Grace always ready", and the update to "Any vocation, all spells". The code here is written for this project and checked in the game.
- <img src="https://github.com/sackchief.png?size=48" width="24" height="24" align="top"> [DQIX Enhanced](https://github.com/sackchief/dqix-enhanced) by sackchief is the game port all of this is built into.

---

## License

The mods and tools in this repo are licensed under the **GNU General Public License v3.0 or later** (see [`LICENSE`](LICENSE)), the same license as [DQIX Enhanced](https://github.com/sackchief/dqix-enhanced), which they are built into.

- The JetBrains Mono fonts in `mods/system/fonts` are under the SIL Open Font License (see `LICENSE-JetBrainsMono.txt` next to them).
- The save editor is the DQIX project's own editor. It is downloaded on first use and is not part of this repo or this license.
- The ROM and the game itself are never part of this repo.
