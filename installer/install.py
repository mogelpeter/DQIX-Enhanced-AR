#!/usr/bin/env python3
"""Installer for DQIX Enhanced AR (cheats for DQIX Enhanced) on Linux and the Steam Deck. Started by "Install.sh" (and
"mods/Update.sh"); Windows has installer/Install.ps1, which does the same.

  1. finds your DQIX Enhanced folder (asks when it isn't sure)
  2. puts the files of this download into its "mods" folder (your settings stay)
  3. builds the cheats into the game ("mods/Apply.sh")
Before that it looks on GitHub for a newer version of itself. "mods/Update.sh" in the game folder runs just the update.

  --game <folder>      skip the question
  --no-apply           only copy the files, do not build
  --yes                no questions (the answers are the default ones)
  --update             only look for a newer version and install it
  --auto               the game asked for the update: no questions, starts the game again at the end
  --no-update-check    do not look for a newer version
  --pause              wait for Enter before the window closes (Install-Linux.desktop)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

# this file is in the folder 'installer'; the download's own folder (with Install.sh and mods) is the one around it
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "mogelpeter/DQIX-Enhanced-AR"
GAME_ZIP = "https://github.com/sackchief/dqix-enhanced/archive/HEAD.zip"
KEEP = {"mods/settings.txt"}           # the player's: never replaced when there, never removed
ARGS = None


class Stop(Exception):
    def __init__(self, text, code=1):
        super().__init__(text)
        self.code = code


def say(text=""):
    print(text, flush=True)


def ask(question, default=True):
    if ARGS.yes or ARGS.auto:
        return default
    a = input("%s %s " % (question, "[Y/n]" if default else "[y/N]")).strip().lower()
    return default if not a else a[0] in "yj"


def state_dir():
    return os.environ.get("DQIX_AR_STATE_DIR") or os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "dqix-enhanced-ar")


def read_line(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.readline().strip()
    except OSError:
        return ""


def version_of(path):
    v = read_line(path)
    return v if re.fullmatch(r"\d+\.\d+\.\d+", v) else None


def numbers(v):
    return tuple(int(x) for x in v.split("."))


# ---------------------------------------------------------------- the DQIX Enhanced folder
def is_game(folder):
    return bool(folder) and os.path.isfile(os.path.join(folder, "BUILD.sh")) and os.path.isfile(os.path.join(folder, "patches.txt"))


def resolve_game(folder):
    """the folder itself, or the one folder inside it that is one"""
    folder = os.path.expanduser((folder or "").strip().strip("'\""))
    if not folder or not os.path.isdir(folder):
        return None
    folder = os.path.realpath(folder)
    if is_game(folder):
        return folder
    inside = [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if is_game(os.path.join(folder, n))]
    return inside[0] if len(inside) == 1 else None


def candidates():
    tries = [read_line(os.path.join(state_dir(), "game-folder.txt")), HERE, os.path.dirname(HERE)]
    home = os.path.expanduser("~")
    data = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    for base in (home, os.path.join(home, "Documents"), os.path.join(home, "Games"), os.path.join(home, "Downloads"), os.path.join(home, "Desktop")):
        tries += [os.path.join(base, n) for n in ("DQIX-Enhanced", "DQIX Enhanced", "dqix-enhanced", "dqix-enhanced-main", "DQIX")]
    tries.append(os.path.join(data, "dqix-enhanced-linux", "workspace"))        # the AppImage builder's folder
    found = []
    for t in tries:
        if is_game(t) and os.path.realpath(t) not in found:
            found.append(os.path.realpath(t))
    return sorted(found, key=lambda f: version_of(os.path.join(f, "mods", "system", "version.txt")) is None)


def search(seconds=30):
    """the game's folder anywhere under the home folder or on a card / drive (a launcher's folder, a Steam Deck's SD card):
    not found where it usually is. Level by level, without following links."""
    media = os.environ.get("DQIX_AR_MEDIA")
    todo = [(os.path.expanduser("~"), 0)] + [(m, 0) for m in ([media] if media else ["/run/media", "/media", "/mnt"])]
    skip = {".cache", ".git", ".steam", "node_modules", "compatdata", "shadercache", "proton", "build", "build-tools", "__pycache__", ".Trash"}
    found, end, i = [], time.time() + seconds, 0
    while i < len(todo) and time.time() < end:
        folder, depth = todo[i]
        i += 1
        if is_game(folder) and os.path.isfile(os.path.join(folder, "tools", "build-game.sh")):
            if os.path.realpath(folder) not in found:
                found.append(os.path.realpath(folder))
            continue
        if depth >= 6:
            continue
        try:
            with os.scandir(folder) as entries:
                todo += sorted((e.path, depth + 1) for e in entries if e.name not in skip and e.is_dir(follow_symlinks=False))
        except OSError:
            pass
    return found


def download_game():
    dest = os.path.expanduser("~/DQIX-Enhanced")
    n = 2
    while os.path.exists(dest):
        dest = os.path.expanduser("~/DQIX-Enhanced-%d" % n)
        n += 1
    with tempfile.TemporaryDirectory(prefix="dqix-game-") as tmp:
        z = os.path.join(tmp, "game.zip")
        say("  Downloading DQIX Enhanced from github.com/sackchief/dqix-enhanced ...")
        fetch_file(GAME_ZIP, z)
        unzip(z, os.path.join(tmp, "x"))
        inner = resolve_game(os.path.join(tmp, "x"))
        if not inner:
            raise Stop("The download does not look like DQIX Enhanced (no BUILD.sh in it).")
        shutil.move(inner, dest)
    say("  DQIX Enhanced is now in " + dest)
    return dest


def target_folder():
    if ARGS.game:
        r = resolve_game(ARGS.game)
        if not r:
            raise Stop("The folder '%s' is not a DQIX Enhanced folder (no BUILD.sh in it)." % ARGS.game)
        return r
    found = candidates()
    if not found:
        say("  Not in the usual places: looking for it...")
        found = search()
    if found:
        if ask("Found your DQIX Enhanced folder:\n  %s\nUse this folder?" % found[0]):
            return found[0]
    elif ARGS.yes:
        raise Stop("No DQIX Enhanced folder found. Give one with --game <folder>.")
    elif ask("No DQIX Enhanced folder was found (the game these cheats go into). Download it now?", False):
        return download_game()
    while True:
        a = input("Folder of DQIX Enhanced (the one with BUILD.sh; empty: cancel): ")
        if not a.strip():
            return None
        r = resolve_game(a)
        if r:
            return r
        say("  That is not a DQIX Enhanced folder (no BUILD.sh in it).")


# ---------------------------------------------------------------- downloads, updates
def fetch(url, timeout=60):
    """the bytes of an address; curl when this Python can't (a Python without certificates)"""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DQIX-Enhanced-AR-installer"}), timeout=timeout) as r:
            return r.read()
    except OSError as e:
        if shutil.which("curl") and url.startswith("https://"):
            p = subprocess.run(["curl", "-fsSL", "--max-time", str(timeout), "-A", "DQIX-Enhanced-AR-installer", url], capture_output=True)
            if p.returncode == 0:
                return p.stdout
        raise Stop("The download failed: %s (%s)" % (url, e))


def fetch_file(url, dest):
    data = fetch(url, 600)
    if len(data) < 100:
        raise Stop("The download failed: " + url)
    with open(dest, "wb") as f:
        f.write(data)


def unzip(path, dest):
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/"):
                raise Stop("The zip has a file that points outside it (%s): not used." % n)
        z.extractall(dest)


def latest_release():
    try:
        r = json.loads(fetch(os.environ.get("DQIX_AR_API") or "https://api.github.com/repos/%s/releases/latest" % REPO, 15))
        tag = str(r["tag_name"]).lstrip("v")
        asset = next(a for a in r["assets"] if re.fullmatch(r"release-.*\.zip", a["name"]))
        if not re.fullmatch(r"\d+\.\d+\.\d+", tag):
            return None
        return {"version": tag, "url": asset["browser_download_url"], "page": r.get("html_url", ""), "digest": str(asset.get("digest") or "")}
    except (Stop, ValueError, KeyError, StopIteration, TypeError):
        return None


def update_check(target, current):
    """looks for a newer release; when there is one and the player agrees, downloads it and lets ITS installer do the job.
    -> the new installer's exit code, or None when this one goes on"""
    rel = latest_release()
    if not rel:
        if ARGS.update:
            say("Could not look for a newer version (no internet?).")
        return None
    if numbers(rel["version"]) <= numbers(current):
        say("  Up to date: you have version %s, the newest is %s." % (current, rel["version"]))
        return None
    say("  A newer version is available: %s (you have %s).  %s" % (rel["version"], current, rel["page"]))
    if not ask("Download and install it now? Your settings, your cheat choices and your save are kept."):
        say("  Staying with the version you have.")
        return None
    with tempfile.TemporaryDirectory(prefix="dqix-ar-update-") as tmp:
        try:
            z = os.path.join(tmp, "release.zip")
            say("  Downloading version %s ..." % rel["version"])
            fetch_file(rel["url"], z)
            # what GitHub says the file is (sha256) must be what arrived; nothing of it runs otherwise
            want = rel["digest"].replace("sha256:", "").strip().lower()
            if re.fullmatch(r"[0-9a-f]{64}", want):
                with open(z, "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest() != want:
                        raise Stop("The downloaded file does not match the checksum GitHub states for it. It was not used.")
                say("  Checksum (SHA-256) of the download is correct.")
            elif not os.environ.get("DQIX_AR_API"):
                raise Stop("GitHub gave no checksum for the download, so it was not used.")
            new = os.path.join(tmp, "new")
            unzip(z, new)
            installer = os.path.join(new, "installer", "install.py")
            if not os.path.isfile(installer) or not os.path.isfile(os.path.join(new, "mods", "Apply.sh")):
                raise Stop("The newest release has no Linux installer, so it was not used.")
            if version_of(os.path.join(new, "VERSION")) != rel["version"]:
                raise Stop("The downloaded update says it is another version than %s. It was not used." % rel["version"])
            say("  Installing version %s ..." % rel["version"])
            args = [sys.executable, installer, "--game", target, "--no-update-check"]
            args += [flag for flag, on in (("--no-apply", ARGS.no_apply), ("--yes", ARGS.yes), ("--auto", ARGS.auto)) if on]
            return subprocess.call(args)
        except (Stop, zipfile.BadZipFile) as e:
            say("  The update did not work: %s" % e)
            say("  Keeping the version you have.")
            if ARGS.update:
                raise Stop("Not updated.")
            return None


# ---------------------------------------------------------------- requirements, the game must not run
def game_running(target):
    game = os.path.realpath(os.path.join(target, "game", "dqix"))
    for p in os.listdir("/proc") if os.path.isdir("/proc") else []:
        if p.isdigit():
            try:
                if os.readlink("/proc/%s/exe" % p) in (game, game + " (deleted)"):
                    return True
            except OSError:
                pass
    return False


def have_rom(target):
    d = os.path.join(target, "rom")
    if os.path.isdir(d) and any(n.lower().endswith((".nds", ".zip")) for n in os.listdir(d)):
        return True
    return os.path.isfile(read_line(os.path.join(d, "last-rom.txt")))


def requirements(target, built):
    free = shutil.disk_usage(target).free / 1e9
    if not built and free < 2:
        say("  Only %.1f GB free: the build needs about 2 GB." % free)
        if not ask("Go on anyway?", False):
            return False
    for tool, why in (("curl", "the game's look for a new version of the cheats"), ("xdg-open", "opening the save editor and the treasure maps in your browser")):
        if not shutil.which(tool):
            say("  Note: '%s' isn't installed; it is needed for %s. The cheats work without it." % (tool, why))
    if built or ARGS.no_apply:
        return True
    if not have_rom(target):
        if ARGS.yes or ARGS.auto:
            say("  No ROM: put your own Dragon Quest IX .nds into %s and run this again." % os.path.join(target, "rom"))
            return False
        while True:
            a = os.path.expanduser(input("Your own Dragon Quest IX ROM (.nds, or a .zip with it; empty: cancel): ").strip().strip("'\""))
            if not a:
                return False
            if os.path.isfile(a) and a.lower().endswith((".nds", ".zip")):
                os.makedirs(os.path.join(target, "rom"), exist_ok=True)
                shutil.copy(a, os.path.join(target, "rom"))
                break
            say("  That is not a .nds or .zip file.")
    return True


# ---------------------------------------------------------------- the files
def same(a, b):
    try:
        with open(a, "rb") as f, open(b, "rb") as g:
            return f.read() == g.read()
    except OSError:
        return False


def install_files(target):
    src = os.path.join(HERE, "mods")
    if not os.path.isfile(os.path.join(src, "Apply.sh")):
        raise Stop("The 'mods' folder is missing next to the installer: " + src)
    new = []
    for base, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        new += ["mods/" + os.path.relpath(os.path.join(base, n), src).replace(os.sep, "/") for n in sorted(files)]
    copies = [(os.path.join(HERE, rel), rel) for rel in new]
    if os.path.isfile(os.path.join(HERE, "VERSION")):
        copies.append((os.path.join(HERE, "VERSION"), "mods/system/version.txt"))
    # the updater (mods/Update.sh) runs this very file from the game folder: always leave a copy there
    copies.append((os.path.abspath(__file__), "mods/system/installer/install.py"))
    copied = already = kept = removed = 0
    for source, rel in copies:
        dst = os.path.join(target, *rel.split("/"))
        if rel in KEEP and os.path.exists(dst):
            kept += 1
            continue
        if same(source, dst):
            already += 1
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(source, dst)
            copied += 1
        if rel.endswith(".sh"):
            os.chmod(dst, os.stat(dst).st_mode | 0o755)
    # files an older download had and this one has not (copying never deletes by itself)
    names = {rel for _, rel in copies}
    manifest = os.path.join(target, "mods", "system", "installed-files.txt")
    try:
        with open(manifest, encoding="utf-8-sig") as f:
            old = [line.strip().replace("\\", "/") for line in f]
    except OSError:
        old = []
    for rel in old:
        if not rel.startswith("mods/") or ".." in rel.split("/") or rel in names or rel in KEEP:
            continue
        p = os.path.join(target, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            removed += 1
    for base, dirs, files in os.walk(os.path.join(target, "mods"), topdown=False):
        if not os.listdir(base):
            os.rmdir(base)
    with open(manifest, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(rel + "\n" for rel in sorted(names)))
    say("  %d files put in, %d were already up to date, %d removed (not in this download any more), %d of yours left as they are." % (copied, already, removed, kept))


# ---------------------------------------------------------------- main
def install():
    own = version_of(os.path.join(HERE, "VERSION"))
    say()
    say("  DQIX Enhanced AR - installer for Linux   (version %s)" % (own or "?"))
    say("  Cheats for DQIX Enhanced: put into your game and built in.")
    say()
    say("[1/5] Looking for your DQIX Enhanced folder...")
    target = target_folder()
    if not target:
        raise Stop("Cancelled: no folder chosen. Nothing was changed.", 2)
    say("  " + target)
    os.makedirs(state_dir(), exist_ok=True)
    with open(os.path.join(state_dir(), "game-folder.txt"), "w", encoding="utf-8") as f:
        f.write(target + "\n")
    installed = version_of(os.path.join(target, "mods", "system", "version.txt"))
    mine = installed if ARGS.update else own
    say("  The cheats are installed here: version %s." % installed if installed else "  The cheats are not installed here yet.")
    current = max((v for v in (installed, mine) if v), key=numbers, default=None)
    if current and not ARGS.no_update_check:
        say("[2/5] Looking for a newer version...")
        rc = update_check(target, current)
        if rc is not None:
            return rc
    if ARGS.update:
        return 0
    if installed and mine and numbers(installed) > numbers(mine):
        if ask("Version %s of the cheats is already installed, newer than this download (%s). Keep the installed version?" % (installed, mine)):
            say("  Keeping the installed version. Nothing was changed.")
            return 0
    built = os.path.isfile(os.path.join(target, "game", "dqix"))
    say("[3/5] Checking the requirements...")
    if not requirements(target, built):
        raise Stop("Stopped: a requirement is missing. Nothing was changed.", 2)
    if not built and not ARGS.no_apply:
        if not ask("The game in this folder is not built yet. Build it now together with the cheats (10 to 20 minutes the first time)?"):
            raise Stop("Cancelled. Nothing was changed.", 2)
    say("[4/5] Putting the files in...")
    while game_running(target):
        if ARGS.yes or ARGS.auto or not ask("The game is running. Close it, then answer yes. Try again?"):
            raise Stop("The game is still running. Close it and run this again. Nothing was changed.", 2)
        time.sleep(1)
    install_files(target)
    if ARGS.no_apply:
        say("[5/5] Building skipped (--no-apply).")
        return 0
    say("[5/5] Building the cheats into the game (the first time this takes a few minutes)...")
    rc = subprocess.call(["sh", os.path.join(target, "mods", "Apply.sh"), "apply"], cwd=target)
    if rc == 3:
        raise Stop("The game was started while it was being built. Close it and run this again.")
    if rc != 0:
        raise Stop("Building the cheats into the game failed (code %d). The details are above and in:\n%s" % (rc, os.path.join(target, "mods", "system", "bin", "build.log")))
    say()
    say("Done. The cheats are installed.")
    say("Start the game with game/play.sh. In its menu (Esc, or Select + Start on a controller): Cheats > Cheats...")
    say("To update later: sh mods/Update.sh in the game folder.")
    play = os.path.join(target, "game", "play.sh")
    if os.path.isfile(play) and (ARGS.auto or (not ARGS.yes and ask("Start the game now?"))):
        subprocess.Popen(["sh", play], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0


def main():
    global ARGS
    p = argparse.ArgumentParser(description="DQIX Enhanced AR installer (Linux)")
    p.add_argument("--game")
    for flag in ("--no-apply", "--yes", "--update", "--auto", "--no-update-check", "--pause"):
        p.add_argument(flag, action="store_true")
    ARGS = p.parse_args()
    rc = run()
    if ARGS.pause and sys.stdin and sys.stdin.isatty():      # started by a double click: the window stays to be read
        try:
            input("\nPress Enter to close this window.")
        except (KeyboardInterrupt, EOFError):
            pass
    return rc


def run():
    try:
        if not (ARGS.yes or ARGS.auto) and not (sys.stdin and sys.stdin.isatty()):
            raise Stop("The installer asks questions: run it in a terminal (sh Install.sh), or add --yes.", 2)
        return install()
    except Stop as e:
        say()
        say(str(e))
        return e.code
    except (KeyboardInterrupt, EOFError):
        say("\nCancelled.")
        return 2
    except Exception as e:
        say("\nSomething went wrong: %s: %s" % (type(e).__name__, e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
