#!/usr/bin/env python3
"""Build the game with the mods, and when the build fails because of one of the mods' places in the game's code,
build it again without that place (Apply.bat runs this, also after an update of the game).

  repatch.py [project folder]           build; on a failure caused by the mods: leave that place out, build again
  repatch.py [project folder] --why LOG which places of the mods the compiler errors in LOG point at (no build)

The build's output goes to the screen as always and to mods/system/bin/build.log. A failed build is read like this:
  - an error in a marked place of the game's file (/* >>> mods ... <<< mods */): that place
  - an error in one of the mods' own files in runtime/ (mod_cheats.c, mod_menu.c, lowexp.c ...): the place they come with
  - an error in the recompiled code (build/...): the live code mods (their lines in wrap.txt)
  - "undefined reference to `x'": the place whose lines call x
That place is written to mods/system/bin/sites-off.txt (apply_runtime_mod.py leaves it out until the game's file changes,
e.g. with the next update), the mods are put in again without it and the game is built again; at most four times.
An error that isn't the mods' (the game itself) stops it: nothing of the game's own code is touched.

Exit code: 0 = the game is built, 1 = it isn't.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_runtime_mod as arm

OWN = {f: "input" for f in arm.FILES}
OWN.update({f: "act" for f in arm.MENU_FILES})
OWN.update({f: "hud" for f in arm.HUD_FILES})
OWN.update({f: "wrap" for f in arm.WRAP_FILES + ["mod_livepatch_tab.c"]})
OWN["mod_ui_sdl.h"] = "ui"                             # (a game whose window changed: only the menu's place is left out)
BEGIN_KEY = {}
for _i, (_n, _o, _p, _b, _w) in enumerate(arm.SITES):
    BEGIN_KEY[_b.strip()] = arm.SITE_KEYS[_i]
for _k, _vs in arm.VARIANTS.items():
    for _o, _p, _b in _vs:
        BEGIN_KEY[_b.strip()] = _k


def key_at(root, name, line):
    """the place of the mods whose marked lines hold line `line` of runtime/name, or None"""
    try:
        lines = open(os.path.join(root, "runtime", name), encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return None
    for k in range(min(line, len(lines)) - 1, -1, -1):
        t = lines[k].strip()
        if t.startswith("/* <<< mods") and k != line - 1:
            return None                                 # a marked block ended above it: the line is the game's own
        if t.startswith("/* >>> mods:"):
            return BEGIN_KEY.get(t)
    return None


def key_calling(root, symbol):
    """the place whose marked lines (or own files) use this name"""
    for i, (name, *_rest) in enumerate(arm.SITES):
        try:
            text = open(os.path.join(root, "runtime", name), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for block in re.findall(r"/\* >>> mods:.*?/\* <<< mods \*/", text, re.S):
            if re.search(r"\b" + re.escape(symbol) + r"\b", block):
                return BEGIN_KEY.get(block.splitlines()[0].strip(), arm.SITE_KEYS[i])
    for f, key in OWN.items():
        try:
            if re.search(r"\b" + re.escape(symbol) + r"\b", open(os.path.join(root, "runtime", f), encoding="utf-8", errors="replace").read()):
                return key
        except OSError:
            pass
    return None


def why(root, log):
    """-> (places of the mods to leave out, errors that are the game's own)"""
    keys, other = [], []
    for line in log.splitlines():
        m = re.search(r"(?:^|[\s/])(runtime|build)/([\w./-]+?\.[ch]):(\d+):(?:\d+:)? (?:fatal )?error", line)
        if m:
            where, f, n = m.group(1), m.group(2), int(m.group(3))
            base = os.path.basename(f)
            k = OWN.get(base) if where == "runtime" else "wrap"
            if k is None and where == "runtime":
                k = key_at(root, base, n)
            (keys if k else other).append(k or line.strip())
            continue
        m = re.search(r"undefined reference to `([A-Za-z_]\w*)'", line)
        if m:
            k = key_calling(root, m.group(1))
            (keys if k else other).append(k or line.strip())
    return list(dict.fromkeys(keys)), other


def win(p):
    """a Windows path with backslashes (the MSYS2 Python writes C:/...; cmd reads "/x" as a switch)"""
    return os.path.abspath(p).replace("/", chr(92))


def build_command(root):
    """the game's own build: BUILD.bat on Windows, BUILD.sh (it takes the ROM of the last time) elsewhere. -> (command, folder)"""
    if arm.is_linux():
        try:                                       # the ROM of the last build: without it BUILD.sh takes the first one in rom/
            with open(os.path.join(root, "rom", "last-rom.txt"), encoding="utf-8") as f:
                rom = f.read().strip()
        except OSError:
            rom = ""
        return ["sh", os.path.join(root, "BUILD.sh")] + ([rom] if os.path.isfile(rom) else []), root
    cmd = win(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "cmd.exe"))
    return [cmd, "/d", "/c", "call", win(os.path.join(root, "BUILD.bat"))], win(root)


IDLE_LIMIT = 20 * 60                           # a build that prints nothing for this long is hung: it is stopped (the biggest file compiles in about a minute)


def kill_tree(p):
    """stop a build and everything it started"""
    try:
        if os.name == "nt":
            subprocess.run([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tas" + "kkill.exe"), "/F", "/T", "/PID", str(p.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        else:
            import signal
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        p.kill()
    except Exception:
        pass


def build(root):
    """the game's build, its output on the screen and in mods/system/bin/build.log. -> (exit code, the output).
    Nothing waits for a key (DQIX_NOPAUSE, no stdin) and a build that goes quiet for IDLE_LIMIT is stopped: exit code 124."""
    import threading, time
    env = {k: v for k, v in os.environ.items() if k.upper() != "NODEFAULTCURRENTDIRECTORYINEXEPATH"}
    env["DQIX_NOPAUSE"] = "1"
    command, folder = build_command(root)
    log_path = os.path.join(root, "mods", "system", "bin", "build.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    out, last, hung = [], [time.time()], [False]
    with open(log_path, "wb") as log:
        p = subprocess.Popen(command, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **({} if os.name == "nt" else {"start_new_session": True}))

        def watch():
            while p.poll() is None:
                time.sleep(5)
                if time.time() - last[0] > IDLE_LIMIT and p.poll() is None:
                    hung[0] = True
                    kill_tree(p)
                    return
        threading.Thread(target=watch, daemon=True).start()
        for raw in p.stdout:
            last[0] = time.time()
            log.write(raw)
            sys.stdout.buffer.write(raw); sys.stdout.buffer.flush()
            out.append(raw.decode("utf-8", "replace"))
        p.wait()
        if hung[0]:
            msg = f"\n   The build printed nothing for {IDLE_LIMIT // 60} minutes and was stopped (it was hung). Run Apply.bat again; if it hangs again, see mods\\system\\bin\\build.log.\n"
            log.write(msg.encode()); sys.stdout.write(msg); out.append(msg)
            return 124, "".join(out)
    return p.returncode, "".join(out)


def put_in(root, off=None):
    args = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "apply_runtime_mod.py"), root]
    if off:
        args += ["--off", ",".join(off)]
    return subprocess.run(args).returncode


def last_resort(root):
    """Every try failed. The mods may still be the cause (a clash the compiler's message doesn't point at): one build with none of the mods' places.
    If that builds, the player has a working game (without the cheats, said clearly, tried again after the next update); if not, it is the game's own error."""
    print("\n   Trying once more without any of the mods' places, so that the game itself is at least playable...\n", flush=True)
    keys = list(arm.SITE_KEYS) + ["wrap"]
    if put_in(root, keys) == 1:
        return 1
    rc, out = build(root)
    if rc == 0:
        print("\n   The game is built WITHOUT the cheats: this version of the game doesn't build with them yet.\n"
              "   They are tried again after the next update (or when you run Apply.bat after the mods were updated).", flush=True)
        return 0
    with open(os.path.join(root, "mods", "system", "bin", "build-failed-plain.log"), "w", encoding="utf-8") as f:
        f.write(out)
    print("\n   It doesn't build without the mods either: the game's own files are the problem (mods\\system\\bin\\build-failed-plain.log).", flush=True)
    return 1


def main():
    a = [x for x in sys.argv[1:]]
    root = os.path.abspath(a[0] if a and not a[0].startswith("--") else os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    if "--why" in a:
        keys, other = why(root, open(a[a.index("--why") + 1], encoding="utf-8", errors="replace").read())
        print("places of the mods:", ", ".join(keys) or "none")
        for o in other[:10]:
            print("the game's own:", o)
        return 0
    bindir = os.path.join(root, "mods", "system", "bin")
    for f in os.listdir(bindir) if os.path.isdir(bindir) else []:      # the failed builds of an earlier run
        if re.fullmatch(r"build-failed-\d+\.log", f):
            os.remove(os.path.join(bindir, f))
    for attempt in range(5):
        rc, out = build(root)
        if rc == 0:
            left = sorted(arm.off_list(root))
            if left:
                print("\n   The game is built, but these places of the mods are left out (this version of the game doesn't build with them): " + ", ".join(left)
                      + ".\n   Everything else works; they are tried again after the next update.", flush=True)
            return 0
        kept = os.path.join(bindir, f"build-failed-{attempt + 1}.log")   # build.log is overwritten by the next try: keep this one
        with open(kept, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"\n   (this failed build's output is kept in mods\\system\\bin\\build-failed-{attempt + 1}.log)", flush=True)
        if rc == 124:                                         # hung and stopped: once more (a stuck tool of the build is usually gone the second time)
            if attempt >= 1:
                return 1
            continue
        keys, other = why(root, out)
        keys = [k for k in keys if k not in arm.off_list(root)]
        if not keys or attempt == 4:
            if other:
                sys.stdout.flush(); print("\n   The build failed in the game's own code, not in the mods' places:")
                for o in other[:6]:
                    print("     " + o[:200])
            return last_resort(root)
        print("\n   The build failed in the mods' part: " + ", ".join(keys) + ". Leaving that out and building again...\n", flush=True)
        if put_in(root, keys) == 1:
            return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
