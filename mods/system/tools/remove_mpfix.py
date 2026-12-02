#!/usr/bin/env python3
"""Takes the old multiplayer fix (Reconnect, Cheats > Autosave, snapshots, real save) out of a game folder again.

The fix was withdrawn in 1.0.30 (a loaded autosave could leave a player unable to talk to NPCs). A game folder that got it
keeps it in its source, so mods/system/tools/put_in.sh runs this before the cheats are put in: every version of the fix
(mods/system/legacy-fix/*.patch) is reversed file by file, the fix's own files are deleted, the cheats' kept copies are
dropped (they carry the fix), the autosave files are removed. A file that doesn't fit is left as it was.

  python3 remove_mpfix.py [--root <game folder>]
Exit code: 0 = nothing to do, 10 = it changed the game's source (rebuild), 1 = failed."""
import argparse
import glob
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATCHES = os.path.join(HERE, "..", "legacy-fix")


# ---------------------------------------------------------------- unified diffs
def pieces_of(text):
    """The patch cut into one piece per file ("diff -ruN a/<path> b/<path>")."""
    parts = re.split(r"(?m)^(?=diff -ruN )", text.replace("\r\n", "\n"))
    return [p for p in parts if p.startswith("diff -ruN ")]


def path_of(piece):
    m = re.search(r"(?m)^\+\+\+ b/(\S+)", piece)
    return m.group(1) if m else None


def hunks_of(piece):
    out = []
    cur = None
    for line in piece.split("\n"):
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            cur = {"old_start": int(m.group(1)), "new_start": int(m.group(3)), "lines": []}
            out.append(cur)
            continue
        if cur is None or line.startswith("\\"):
            continue
        if line[:1] in (" ", "+", "-"):
            cur["lines"].append((line[0], line[1:]))
        elif line == "":
            cur["lines"].append((" ", ""))
    return out


def norm(s):
    return "".join(s.split())


def apply_hunks(lines, hunks, reverse=False):
    """lines: the file's lines (no line ends). Returns the new lines, or None when a hunk doesn't fit
    (whitespace is ignored, a hunk may be some lines off, up to 3 lines of context may be missing at each end)."""
    lines = list(lines)
    delta = 0
    for h in hunks:
        old_tag, new_tag = ("+", "-") if reverse else ("-", "+")
        hl = h["lines"]
        done = False
        for trim in range(0, 4):
            # context trimmed from both ends (GNU patch's fuzz)
            a, b = 0, len(hl)
            ta = tb = 0
            while ta < trim and a < b and hl[a][0] == " ":
                a += 1; ta += 1
            while tb < trim and b > a and hl[b - 1][0] == " ":
                b -= 1; tb += 1
            seg = hl[a:b]
            old = [t for tag, t in seg if tag in (" ", old_tag)]
            new = [t for tag, t in seg if tag in (" ", new_tag)]
            if not old:
                continue
            want = [norm(t) for t in old]
            expect = (h["new_start"] if reverse else h["old_start"]) - 1 + delta + a
            if not any(tag in ("+", "-") for tag, _ in seg):
                continue
            best = None
            for dist in range(0, len(lines) + 1):
                for pos in ((expect - dist, expect + dist) if dist else (expect,)):
                    if pos < 0 or pos + len(old) > len(lines):
                        continue
                    if all(norm(lines[pos + i]) == want[i] for i in range(len(old))):
                        best = pos
                        break
                if best is not None:
                    break
            if best is None:
                continue
            lines[best:best + len(old)] = new
            delta += len(new) - len(old) + (best - expect)
            done = True
            break
        if not done:
            return None
    return lines


def read_lines(path):
    with open(path, "rb") as f:
        data = f.read().decode("utf-8", errors="surrogateescape")
    crlf = data.count("\r\n") > data.count("\n") / 2
    text = data.replace("\r\n", "\n")
    lines = text.split("\n")
    final_nl = lines and lines[-1] == ""
    if final_nl:
        lines = lines[:-1]
    return lines, crlf, final_nl


def write_lines(path, lines, crlf, final_nl):
    eol = "\r\n" if crlf else "\n"
    data = eol.join(lines) + (eol if final_nl else "")
    with open(path, "wb") as f:
        f.write(data.encode("utf-8", errors="surrogateescape"))


def distinctive(lines):
    h = {}
    for l in lines:
        t = l.strip()
        if len(t) >= 30:
            h[t] = h.get(t, 0) + 1
    return h


def piece_marks(piece):
    """The lines only this piece adds -> how often it adds each."""
    add, other = {}, set()
    for l in piece.split("\n"):
        if re.match(r"^(\+\+\+|---) [ab]/", l) or not l:
            continue
        t = l[1:].strip()
        if len(t) < 30:
            continue
        if l[0] == "+":
            add[t] = add.get(t, 0) + 1
        elif l[0] in (" ", "-"):
            other.add(t)
    for t in list(add):
        if t in other:
            del add[t]
    return add


def load_known():
    known = {}
    for sf in sorted(glob.glob(os.path.join(PATCHES, "*.patch"))):
        with open(sf, encoding="utf-8", errors="surrogateescape") as f:
            for pc in pieces_of(f.read()):
                k = path_of(pc)
                if k:
                    known.setdefault(k, []).append(pc)
    return known


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    own = [os.path.join(root, f) for f in ("runtime/snapshot.c", "runtime/snapshot.h", "runtime/realsave.c", "runtime/coro_win64.c")]
    if not os.path.isdir(os.path.join(root, "runtime")):
        return 0
    changed = False
    known = load_known()
    for rel, pcs in known.items():
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            continue
        lines, crlf, nl = read_lines(p)
        work = lines
        for _ in range(8):
            did = False
            for kp in pcs:
                r = apply_hunks(work, hunks_of(kp), reverse=True)
                if r is not None and r != work:
                    work = r
                    did = True
            if not did:
                break
        if work != lines:
            write_lines(p, work, crlf, nl)
            print("   [fix removed] " + rel)
            changed = True
    for p in own:
        if os.path.exists(p):
            os.remove(p)
            print("   [fix removed] " + os.path.relpath(p, root).replace(os.sep, "/"))
            changed = True
    if changed:                                         # the cheats' kept copies carry the fix: made anew by Apply
        shutil.rmtree(os.path.join(root, "mods", "system", "bin", "pristine"), ignore_errors=True)
    for f in glob.glob(os.path.join(root, "game", "autosave.*")) + glob.glob(os.path.join(root, "autosave.*")):
        try:
            os.remove(f)
            print("   [autosave file removed] " + os.path.basename(f))
        except OSError:
            pass
    old = os.path.join(root, "multiplayer-fix")
    if os.path.isdir(old):
        shutil.rmtree(old, ignore_errors=True)
        print("   [old folder multiplayer-fix removed]")
    for f in ("optimize-multiplayer.patch", "optimize-multiplayer.ps1", "Optimize multiplayer.bat"):
        try:
            os.remove(os.path.join(root, f))
        except OSError:
            pass
    return 10 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
