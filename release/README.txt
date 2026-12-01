DQIX Enhanced AR - cheats for DQIX Enhanced
===========================================

You need DQIX Enhanced (github.com/sackchief/dqix-enhanced), installed and built once
with your own Dragon Quest IX ROM. Close the game before installing.

Windows 10 / 11
---------------
  1. Right-click the downloaded zip, choose "Extract All...", then Extract.
  2. Open the new folder and double-click "Install.bat".
     (If Windows says "Windows protected your PC": More info, then Run anyway.)
  3. It asks where your DQIX Enhanced folder is (the one with BUILD.bat in it).
     It usually finds it by itself and only asks you to confirm.
  4. Wait. The first time takes a few minutes; black windows with scrolling text are
     normal.
  5. Start the game. In its menu bar: Cheats > Cheats...

Linux and Steam Deck
--------------------
  1. Extract the zip into a folder.
  2. Steam Deck: in Desktop Mode double-click "Install-Linux.desktop"
     (confirm "Execute" if asked).
     Any Linux: or open a terminal in that folder and type:   sh Install.sh
  3. Answer its questions (it finds your DQIX Enhanced folder, also on an SD card).
     The first time takes a few minutes, longer when the game's build tools have to be
     downloaded first. No root rights are needed.
  4. Start the game. Open its menu with Esc, or Select + Start / the Guide button on a
     controller: Cheats > Cheats...

  After an update of the game run in the game folder:   sh mods/Apply.sh

Good to know
------------
  Nothing is switched on until you switch it on. Save your game first.
  To update the cheats run the new download's installer (or mods\Update.bat,
  sh mods/Update.sh). Your switches and your save are kept.

Multiplayer fix and live autosave (Windows, optional)
-----------------------------------------------------
  The folder multiplayer-fix: put it into your DQIX Enhanced folder, close the game and
  double-click "Optimize multiplayer.bat" (after Install.bat). It adds Reconnect after a
  dropped session and Cheats > Autosave (live snapshots of the running game, resume
  points while playing together). Both players need it. Details: multiplayer-fix\README.md

Something went wrong?
  Installer log:  Windows: %TEMP%\dqix-cheats-install.log
  Build log:      <your DQIX Enhanced folder>/mods/system/bin/build.log

The full manual is "USER GUIDE.txt". More: github.com/mogelpeter/DQIX-Enhanced-AR
