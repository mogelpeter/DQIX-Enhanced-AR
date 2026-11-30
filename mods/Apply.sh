#!/bin/sh
# The patcher for DQIX Enhanced on Linux and the Steam Deck: puts the cheats into the game and builds it. Install.sh runs it,
# and the cheat menu runs it when a built-in code mod was switched. Run it yourself any time: after every update of the game
# (it puts the Cheats menu back), or after you changed a cheat file. (Windows: Apply.bat.)
#
#   sh mods/Apply.sh            = apply
#   sh mods/Apply.sh apply      = the same
#   sh mods/Apply.sh catalog    = only make the cheat list again
#
# What "apply" does:
#   1. works the cheat list out against your ROM (mods/system/tools/catalog.py)
#   2. puts the code mods that are on, and the cheats' own part of the game, into the game's build
#   3. rebuilds the game if they changed (only what changed: a few minutes)
# Then start the game as always (game/play.sh), open its menu (Esc, or Select + Start): Cheats > Cheats...
# Exit code: 0 done, 1 it failed, 3 the game is running.
cd "$(dirname "$0")/.." || exit 1
fail() { echo; echo "$*"; exit 1; }
[ -f BUILD.sh ] && [ -f patches.txt ] || fail "The \"mods\" folder has to be inside the DQIX Enhanced folder (the one with BUILD.sh)."
WHAT=${1:-apply}
GAME="$(pwd -P)/game/dqix"

running() {
    for p in /proc/[0-9]*; do
        e=$(readlink "$p/exe" 2>/dev/null) || continue
        case "$e" in "$GAME" | "$GAME (deleted)") return 0 ;; esac
    done
    return 1
}
game_running() { echo; echo "The mods changed and the game has to be rebuilt, but it is still running. Close the game, then try again."; exit 3; }

# ---- the build tools: the system's when it has them all (as BUILD.sh decides), else the game's own in build-tools/
system_tools() {
    for t in gcc make python3 sdl2-config; do command -v $t >/dev/null 2>&1 || return 1; done
    python3 -c "import yaml" 2>/dev/null
}
if [ -n "$DQIX_OWN_TOOLS" ] || ! system_tools; then
    sh BUILD.sh --tools || fail "The build tools aren't ready (see above)."
    PATH="$(pwd)/build-tools/env/bin:$PATH"
    export PATH
fi
# the ROM of the last build (without it BUILD.sh takes the first one in rom/, which may be another version of the game)
rom=$(cat rom/last-rom.txt 2>/dev/null)
[ -f "$rom" ] || rom=

# ---- the game has to be built once first (the mods are checked against its code)
if [ ! -x game/dqix ] || [ ! -f build/extract/arm9/arm9.bin ] || [ ! -f build/recomp/dispatch_table.c ]; then
    running && game_running
    echo "The game isn't built yet: building it first."
    # (after a build that failed the mods are still in: this patcher puts its part in anew first, it may have the cure)
    if grep -q ">>> mods" wrap.txt 2>/dev/null; then python3 mods/system/tools/apply_runtime_mod.py .; fi
    sh BUILD.sh ${rom:+"$rom"} || fail "The build failed (see above)."
fi

echo "Reading the cheat list..."
python3 mods/system/tools/catalog.py . || fail "The cheat list couldn't be made (see above)."
[ "$WHAT" = catalog ] && exit 0

sh mods/system/tools/put_in.sh
case $? in
0) ;;
10)
    running && game_running
    echo
    echo "Rebuilding the game with the mods (only what changed)..."
    # (repatch.py: BUILD.sh, and when the build fails in one of the mods' places, the same without that place)
    python3 mods/system/tools/repatch.py . || fail "The build failed (see above; all of it is in mods/system/bin/build.log). To go back to the game without code mods, switch them all off and start this again."
    python3 mods/system/tools/build_stamp.py . write
    python3 mods/system/tools/catalog.py . >/dev/null 2>&1
    ;;
*) fail "The mods couldn't be put in (see above). The game wasn't changed." ;;
esac
echo
echo "Done. Start the game (game/play.sh), then its menu (Esc, or Select + Start): Cheats > Cheats..."
exit 0
