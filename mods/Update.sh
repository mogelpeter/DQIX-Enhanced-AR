#!/bin/sh
# Updates DQIX Enhanced AR on Linux: looks on GitHub for a newer version and, when you say yes, downloads and installs it
# (your settings, cheat choices and save are kept). In a terminal, in the game folder:  sh mods/Update.sh
# It needs the internet. The download of releases/latest is used only when its sha256 is the one GitHub states
# (mods/system/installer/install.py).
mods=$(cd "$(dirname "$0")" && pwd) || exit 1
updater="$mods/system/installer/install.py"
if [ ! -f "$updater" ]; then
    echo "The updater's files are missing ($updater)."
    echo "Download the newest release from https://github.com/mogelpeter/DQIX-Enhanced-AR/releases/latest and run its Install.sh."
    exit 1
fi
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is needed (package \"python3\")."; exit 1; }
# (a copy runs: the update replaces the file in the game folder)
tmp=$(mktemp -d) || exit 1
mkdir -p "$tmp/system/installer" && cp "$updater" "$tmp/system/installer/install.py" || exit 1
python3 "$tmp/system/installer/install.py" --update --game "$mods/.." "$@"
rc=$?
rm -rf "$tmp"
exit $rc
