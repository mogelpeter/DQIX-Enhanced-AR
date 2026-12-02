# Multiplayer fix + live autosave

A patch for the game itself (DQIX Enhanced **v36.3**, Windows), separate from the cheats. It adds:

- **Reconnect** - when a session breaks (a friend's game closed, the connection dropped) the game offers to start the session again with the same code or address. Both players press Reconnect.
- **Cheats > Autosave** (a checkmark, off until you tick it) - a live snapshot of the *running* game, like an emulator's savestate: where you are, your party, the battle, the story. Taken a few seconds after each battle, cutscene and new place, after a save at a church and at least every 5 minutes, alone or together. A small floppy disk in the window's top right corner shows only while one is being written. **Cheats > Autosave > Save editor: the save in the newest autosave** opens the save the autosave holds in the save editor (Export makes it your save; older autosaves are then put aside). At start the game asks whether to continue from the newest one. Your save file is copied to `backups\` before a snapshot is loaded.
- **The autosave is also a real save** - with every autosave the game's own save routine runs (the one a priest uses), so the save file itself holds your current progress and place, not only the snapshot. It runs when every game thread is waiting (not in a battle or cutscene), the old save file is kept once per run in `backupsefore-autosave-*.sav`. Playing together, each console writes its own save at the resume points, at the same frame on all consoles. The question at start names the map code of the place (e.g. "place T01M01"). A church save after an autosave is the newer one and wins at start, as before. Set `DQIX_REALSAVE=0` to turn the real save off (USA game only; other builds keep the snapshots only).
- **Resume points while playing together** - when the host has Autosave on, every PC snapshots every console at the same moment once a minute. After a Reconnect both games continue from the newest point both PCs have, so at most about a minute is lost instead of everything since the last church.
- The "STUCK 6933 s" lines in `session\front.log` were wrong (a counter read twice from two threads); fixed.
- Hides the game's built-in USA "Cheats" tab; the cheats of this project stay in their own Cheats tab (Autosave is at its bottom).
- Checks your multiplayer setup: Tailscale (direct or relayed), the firewall rule for the game, the address to give a friend.

## Install

1. Install (or update) the cheats with `Install.bat` from the release zip: it puts this folder (`multiplayer-fix`) **into your DQIX Enhanced folder** by itself. (Without the installer: put the folder there yourself, next to `BUILD.bat`.)
2. Close the game.
3. In your DQIX Enhanced folder open `multiplayer-fix` and double-click **`Optimize multiplayer.bat`**. It patches the game's source and rebuilds it (a few minutes).

**It stays up to date by itself:** the fix is part of the cheats' release. *Cheats > Check for update...* (or `Install.bat` of a newer zip) brings the newest fix and applies it; and after an update of the game itself (Help > Check for updates) the cheats' `Apply.bat` puts the fix in again before it builds (its output is in `mods\system\bin\multiplayer-fix.log`). The fix is built so that leftovers of an older version can never break a build: if the game's author replaces the files it hooks into, its own files simply do nothing until it is applied again.

Once it is in, installing or updating the cheats keeps it: the installer runs it again before it builds, and the fix also patches the copies the cheats' `Apply.bat` makes the game's files from.

**Both players need it** (the same version), or the session goes out of sync.

Options (PowerShell): `-NoBuild` patches without rebuilding, `-Build` rebuilds anyway, `-Peer <friend's Tailscale name>` checks whether the Tailscale link to them is direct, `-Root <folder>` names the game folder.

## Good to know

- Run it again after an update of the game: an update replaces the game's source. If the patch doesn't fit a newer version, the script says so and changes nothing.
- A snapshot fits only the build that made it: after a rebuild or an update older snapshots are not offered.
- Snapshots are about 25 MB each: `autosave.snap` (+ `.prev`) in the game folder, `session\resume-*` while playing together.
- Run the cheats' `Apply.bat` first if you use them, then this.
- Windows only (snapshots need the Windows build).
