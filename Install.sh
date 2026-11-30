#!/bin/sh
# Installer for DQIX Enhanced AR (cheats for DQIX Enhanced) on Linux and the Steam Deck.
# In a terminal, in this folder:  sh Install.sh
# It starts "installer/install.py" (next to this file), which asks where your DQIX Enhanced folder is,
# puts the files in it and builds the cheats into the game. Nothing else is needed.
here=$(cd "$(dirname "$0")" && pwd) || exit 1
if [ ! -f "$here/installer/install.py" ] || [ ! -f "$here/mods/Apply.sh" ]; then
    echo "The installer cannot find its files (\"installer/install.py\" and the \"mods\" folder next to this file)."
    echo "Extract the whole zip into a folder first, then run Install.sh from there."
    exit 1
fi
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is needed. Install it with your system's package manager (package \"python3\"), then run this again."; exit 1; }
exec python3 "$here/installer/install.py" "$@"
