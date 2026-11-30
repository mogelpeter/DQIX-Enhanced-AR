#!/usr/bin/env python3
"""The save editor's helper on Linux (no window): what src/editor/EditorHost.cs is on Windows.

  editor_host.py <DQIX Enhanced folder> [--editor <tab>]

Started by the game (Cheats > Save editor...). It serves the DQIX project's browser editor
(https://github.com/dqix/editor, downloaded on first use into mods/system/bin/editor-cache) on 127.0.0.1, hands it your
game save, writes the exported save back (after a copy into mods/system/save-backups), and opens the page in your
browser. It leaves by itself when the page has been closed for a few minutes. While the game runs, the exported save is
handed to the game (mod_menu.c), which takes it and starts again.

The scripts put into the editor's page are read from EditorHost.cs, so both systems serve the very same page."""
import http.server
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ORIGIN = "https://dqix.github.io"
LANGS = ("en", "de", "fr", "es", "it")
HERE = os.path.dirname(os.path.abspath(__file__))
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".png": "image/png",
        ".ico": "image/x-icon", ".svg": "image/svg+xml", ".json": "application/json", ".webmanifest": "application/json", ".woff2": "font/woff2", ".woff": "font/woff"}
ANSWERS = {"ok": (200, "Saved: the game starts again with the edited save. The old save is in the save-backups folder next to the game."),
           "cancel": (409, "Not saved: you kept the save of the game."),
           "session": (409, "Not saved: leave the session first (Wireless menu), then press export again."),
           "bad": (400, "Not saved: the game says this isn't a Dragon Quest IX save."),
           "nobackup": (500, "Not saved: the game couldn't keep a copy of the current save in save-backups.")}


def page_scripts():
    """Inject, TranslatorJs and FixCss: the C# verbatim strings of EditorHost.cs ("" is one quote)"""
    with open(os.path.join(HERE, "..", "src", "editor", "EditorHost.cs"), encoding="utf-8-sig") as f:
        text = f.read().replace("\r\n", "\n")
    out = {}
    for name in ("Inject", "TranslatorJs", "FixCss"):
        m = re.search(r'const string %s = @"((?:[^"]|"")*)";' % name, text)
        if not m:
            raise RuntimeError("EditorHost.cs has no text called " + name)
        out[name] = m.group(1).replace('""', '"')
    return out


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def norm_key(s):
    k = norm(s)
    return k + ":" if k and s.rstrip().endswith(":") else k


def tsv(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return [line.rstrip("\r\n").split("\t") for line in f]
    except OSError:
        return None


def game_is_running(root):
    game = os.path.realpath(os.path.join(root, "game", "dqix"))
    for p in os.listdir("/proc") if os.path.isdir("/proc") else []:
        if p.isdigit():
            try:
                if os.readlink("/proc/%s/exe" % p) in (game, game + " (deleted)"):
                    return True
            except OSError:
                pass
    return False


class Host:
    GRAB_SECONDS = 10          # how long the game has to take the handed-over save

    def __init__(self, root, game_running=None):
        system = os.path.join(root, "mods", "system")
        self.cache = os.path.join(system, "bin", "editor-cache")
        self.hand = os.path.join(system, "bin")
        self.save = os.path.join(root, "game", "dqix.sav")
        self.backups = os.path.join(system, "save-backups")
        self.lang_dir = os.path.join(system, "lang")
        self.lang_file = os.path.join(system, "editor-lang.txt")
        self.game_running = game_running or (lambda: game_is_running(root))
        self.token = secrets.token_hex(16)
        self.error = ""
        self.last_seen = time.time()
        self.served = b""                  # the save the page got: the game compares it with its own
        self.lock = threading.Lock()
        self.cached = {}
        self.scripts = page_scripts()
        self.server = None
        self.port = 0
        try:
            with open(self.lang_file, encoding="utf-8-sig") as f:
                self.lang = f.read().strip()
        except OSError:
            self.lang = "en"
        if self.lang not in LANGS:
            self.lang = "en"

    @property
    def base(self):
        return "http://127.0.0.1:%d/editor/" % self.port

    def start(self):
        host = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                host.handle(self, "GET")

            def do_POST(self):
                host.handle(self, "POST")

        class Server(http.server.ThreadingHTTPServer):
            allow_reuse_address = False
            daemon_threads = True

        for port in range(47231, 47260):
            try:
                self.server = Server(("127.0.0.1", port), Handler)
            except OSError:
                continue
            self.port = port
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
            return True
        self.error = "No free local port for the editor."
        return False

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    @staticmethod
    def fetch(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dqix-editor"}), timeout=15) as r:
            return r.read()

    def cache_path(self, rel):
        """only plain relative names, and only inside the cache folder"""
        if not rel or len(rel) > 200 or not re.fullmatch(r"[A-Za-z0-9_\-][A-Za-z0-9_\-./]*", rel) or ".." in rel or "//" in rel:
            return None
        root = os.path.realpath(self.cache) + os.sep
        full = os.path.realpath(os.path.join(root, rel))
        return full if full.startswith(root) else None

    def file_of(self, rel, fresh=False):
        """a file of the editor, from the cache; the start page is looked up fresh when the internet is there"""
        f = self.cache_path(rel)
        if f is None:
            self.error = "Not a file of the editor."
            return None
        have = os.path.isfile(f)
        if have and not fresh:
            with open(f, "rb") as h:
                return h.read()
        try:
            data = self.fetch(ORIGIN + "/editor/" + rel)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, "wb") as h:
                h.write(data)
            return data
        except Exception as e:                  # no internet, a page that is gone, a broken certificate store: the cached one
            if have:
                with open(f, "rb") as h:
                    return h.read()
            self.error = "Couldn't download the editor (%s). It needs the internet once." % e
            return None

    def prepare(self):
        """before the browser opens: the start page and the files it names"""
        index = self.file_of("index.html", fresh=True)
        if index is None:
            return False
        for rel in re.findall(r'(?:src|href)="/editor/([^"]+)"', index.decode("utf-8", "replace")):
            if self.file_of(rel) is None:
                return False
        return True

    def rom_names(self, lang):
        rows = tsv(os.path.join(self.lang_dir, "rom-itemname-%s.tsv" % lang))
        if rows is None:
            return None
        return {int(c[0]): c[1] for c in rows if len(c) >= 2 and c[0].isdigit()}

    def localize(self, js, rel):
        """the editor's item list has English names; a name is swapped only where the ROM's English name for that id is the same one"""
        lang = self.lang
        if lang == "en":
            return js
        en, loc = self.rom_names("en"), self.rom_names(lang)
        if en is None or loc is None:
            return js
        if (lang, rel) in self.cached:
            return self.cached[(lang, rel)]

        def swap(m):
            try:
                i = int(float(m.group(1)))
            except (ValueError, OverflowError):
                return m.group(0)
            e, name = en.get(i), loc.get(i)
            if e is None or not name or norm(m.group(3)) != norm(e):
                return m.group(0)
            name = (name[0].upper() + name[1:]).replace("\\", "\\\\").replace('"', '\\"')
            return '{id:%s,%sname:"%s"' % (m.group(1), m.group(2), name)

        text = re.sub(r'\{id:([0-9]+(?:\.[0-9]+)?(?:e[0-9]+)?),([^{}]*?)name:"((?:[^"\\]|\\.)*)"', swap, js.decode("utf-8", "replace"))
        out = text.encode("utf-8")
        self.cached[(lang, rel)] = out
        return out

    def translator(self, lang):
        """{"normalised english": "translation"} for the language (the editor's own file wins over the ROM glossary) and the script that applies it"""
        if lang == "en":
            return ""
        col = LANGS.index(lang)
        words = {}
        for name in ("rom-glossary.tsv", "editor.tsv"):
            for c in tsv(os.path.join(self.lang_dir, name)) or []:
                if not c[0] or c[0].startswith("#") or len(c) <= col or not c[col]:
                    continue
                k = norm_key(c[0])
                if len(k) > 1:
                    words[k] = c[col]
        data = json.dumps(words, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        return "<script>window.__DQIX_TR=" + data + ";</script>" + self.scripts["FixCss"] + self.scripts["TranslatorJs"]

    def hand_over(self, body):
        """to the running game: it takes the files and answers in editor-export.txt"""
        with self.lock:
            new, loaded, answer = (os.path.join(self.hand, n) for n in ("editor-export.sav", "editor-loaded.sav", "editor-export.txt"))
            os.makedirs(self.hand, exist_ok=True)
            self.forget(answer)
            with open(loaded, "wb") as f:
                f.write(self.served)
            with open(new + ".tmp", "wb") as f:
                f.write(body)
            os.replace(new + ".tmp", new)           # the game looks for this one: it appears whole
            t0 = time.time()
            while os.path.exists(new) and time.time() - t0 < self.GRAB_SECONDS:
                time.sleep(0.1)
            if os.path.exists(new):
                self.forget(new)
                self.forget(loaded)
                return 409, "The game didn't take the save (it may be busy in a menu, or built before this editor). Close the game, then press export again."
            said = None
            while said is None and time.time() - t0 < 600:      # the game may ask first: wait for the answer
                time.sleep(0.15)
                try:
                    with open(answer, encoding="utf-8") as f:
                        said = f.read().strip() or None
                except OSError:
                    if not self.game_running():
                        break
            self.forget(answer)
            if said == "ok":
                self.served = body
            return ANSWERS.get(said, (504, "The game didn't answer. Check whether it started again with the edited save."))

    @staticmethod
    def forget(path):
        try:
            os.remove(path)
        except OSError:
            pass

    def handle(self, req, method):
        try:
            code, kind, body = self.answer(req, method)
        except Exception as e:
            code, kind, body = 500, "text/plain; charset=utf-8", str(e).encode("utf-8")
        try:
            req.send_response(code)
            if code == 302:
                req.send_header("Location", "/editor/")
            req.send_header("Content-Type", kind)
            req.send_header("Content-Length", str(len(body)))
            req.end_headers()
            req.wfile.write(body)
        except OSError:
            pass

    def answer(self, req, method):
        """-> (status, content type, body)"""
        def say(code, text):
            return code, "text/plain; charset=utf-8", text.encode("utf-8")

        n = int(req.headers.get("Content-Length") or 0)
        if n < 0 or n > 1 << 22:
            return say(413, "Too big.")
        data = req.rfile.read(n) if n else b""
        me = "127.0.0.1:%d" % self.port
        if req.headers.get("Host") != me:      # a page of another name that points here must not talk to the editor
            return say(403, "No.")
        path = req.path.split("?", 1)[0].split("#", 1)[0]
        origin = req.headers.get("Origin")
        allowed = (origin is None or origin == "http://" + me) and secrets.compare_digest(req.headers.get("X-Token") or "", self.token)
        self.last_seen = time.time()
        if path == "/__ping":
            return say(200 if allowed else 403, "ok")
        if path == "/__lang" and method == "POST":
            if not allowed:
                return say(403, "No.")
            lang = data.decode("utf-8", "replace").strip()
            if lang not in LANGS:
                return say(400, "Unknown language.")
            self.lang = lang
            with open(self.lang_file, "w", encoding="utf-8") as f:
                f.write(lang)
            return say(200, "ok")
        if path == "/":
            return 302, "text/plain", b""
        if path == "/__save" and method == "GET":
            if not allowed:
                return say(403, "No.")
            if not os.path.isfile(self.save):
                return say(404, "No save.")
            with open(self.save, "rb") as f:
                self.served = f.read()
            return 200, "application/octet-stream", self.served
        if path == "/__export" and method == "POST":
            if not allowed:
                return say(403, "No.")
            want = os.path.getsize(self.save) if os.path.isfile(self.save) else 65536
            if len(data) != want:
                return say(400, "That isn't a save of this size (%d bytes, expected %d). Nothing was written." % (len(data), want))
            if self.game_running():            # a save written under the running game would be overwritten: the game takes it itself
                if req.headers.get("X-Restart") != "1":
                    return say(428, "The game starts again with the edited save.\n\nAnything since you last saved in the game is lost. Go on?")
                return say(*self.hand_over(data))
            os.makedirs(self.backups, exist_ok=True)
            if os.path.isfile(self.save):
                with open(self.save, "rb") as f, open(os.path.join(self.backups, time.strftime("dqix-editor-%Y%m%d-%H%M%S.sav")), "wb") as b:
                    b.write(f.read())
            with open(self.save + ".tmp", "wb") as f:
                f.write(data)
            os.replace(self.save + ".tmp", self.save)
            return say(200, "ok")
        if path.startswith("/editor/") and method == "GET" and ".." not in path:
            rel = path[len("/editor/"):] or "index.html"
            body = self.file_of(rel)
            if body is None:
                return say(404, self.error or "Not found.")
            if rel == "index.html":
                html = body.decode("utf-8", "replace")
                add = self.scripts["Inject"].replace("@T@", self.token).replace("@L@", self.lang) + self.translator(self.lang)
                at = html.lower().rfind("</body>")
                body = (html[:at] + add + html[at:] if at >= 0 else html + add).encode("utf-8")
            if rel.endswith(".js"):
                body = self.localize(body, rel)
            return 200, MIME.get(os.path.splitext(rel)[1].lower(), "application/octet-stream"), body
        return say(404, "Not found.")


def complain(root, text):
    try:
        os.makedirs(os.path.join(root, "mods", "system", "bin"), exist_ok=True)
        with open(os.path.join(root, "mods", "system", "bin", "editor-error.log"), "a", encoding="utf-8") as f:
            f.write("%s\n%s\n\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))
    except OSError:
        pass
    print("Dragon Quest IX - save editor: " + text, file=sys.stderr)
    for tool in (["notify-send", "Dragon Quest IX - save editor", text], ["zenity", "--error", "--text", text]):
        try:
            subprocess.Popen(tool)
            break
        except OSError:
            pass


def open_page(url):
    try:
        subprocess.Popen(["xdg-open", url])
        return True
    except OSError:
        return webbrowser.open(url)


def main():
    args = sys.argv[1:]
    root = os.path.abspath(args[0] if args and not args[0].startswith("--") else os.path.join(HERE, "..", "..", ".."))
    tab = args[args.index("--editor") + 1] if "--editor" in args and args.index("--editor") + 1 < len(args) else "party"
    host = Host(root)
    if not host.start() or not host.prepare():
        complain(root, host.error)
        return 1
    url = host.base + "#tab=" + re.sub(r"[^a-z]", "", tab)
    if not open_page(url):
        complain(root, "The browser couldn't be opened. The page is " + url)
    while time.time() - host.last_seen < 180:      # the page pings every 20 s while it is open
        time.sleep(2)
    host.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
