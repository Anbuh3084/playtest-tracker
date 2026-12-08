"""Chillout Playtest Tracker - LAN server.

Run this (or the packaged exe) on one PC. Everyone on the same network opens
the printed http://<ip>:<port> address in a browser to view and edit.
Data is saved to playtest_data.json next to the exe.
"""
import datetime
import json
import os
import shutil
import socket
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

APP_NAME = "Chillout Playtest Tracker"
DEFAULT_PORT = 8787

PLATFORMS = ("PC", "Mobile")
PRIORITIES = ("Critical", "High", "Medium", "Low")
STATUSES = ("Open", "In Progress", "Fixed", "Verified", "Won't Fix")
LIST_NAMES = ("deps", "categories")
PALETTE = ["#4f8cff", "#22c55e", "#f59e0b", "#ef4444", "#a855f7",
           "#14b8a6", "#ec4899", "#84cc16", "#f97316", "#64748b"]


def app_dir():
    """Folder holding the exe (frozen) or this script (dev)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


DATA_DIR = app_dir()
DATA_FILE = os.path.join(DATA_DIR, "playtest_data.json")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")


def new_id():
    return uuid.uuid4().hex[:12]


def today():
    return datetime.date.today().isoformat()


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def default_data():
    deps = ["Unity", "Unreal Engine", "Android SDK", "iOS / Xcode", "DirectX",
            "Vulkan", "Steamworks", "Google Play Services", "Firebase", "Network / Netcode"]
    cats = ["Bug", "Crash", "Performance", "UI / UX", "Gameplay", "Audio",
            "Visual", "Balance", "Controls", "Network"]
    return {
        "games": [],
        "entries": [],
        "lists": {
            "deps": [{"id": new_id(), "label": d, "color": PALETTE[i % len(PALETTE)]}
                     for i, d in enumerate(deps)],
            "categories": [{"id": new_id(), "label": c, "color": PALETTE[i % len(PALETTE)]}
                           for i, c in enumerate(cats)],
        },
    }


class Store:
    def __init__(self):
        self.lock = threading.Lock()
        self.version = 1
        self.data = self._load()
        self.presence = {}  # client id -> {"name", "seen"}

    def _load(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                base = default_data()
                d.setdefault("games", [])
                d.setdefault("entries", [])
                d.setdefault("lists", {})
                for k in LIST_NAMES:
                    d["lists"].setdefault(k, base["lists"][k])
                return d
            except Exception as e:  # keep the bad file, start fresh
                bad = DATA_FILE + ".corrupt-" + datetime.datetime.now().strftime("%Y%m%d%H%M%S")
                shutil.copy2(DATA_FILE, bad)
                print(f"[!] Could not read data file ({e}). Saved a copy to {bad}")
        d = default_data()
        self._write(d)
        return d

    def _write(self, d):
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, DATA_FILE)
        try:  # one backup per day
            os.makedirs(BACKUP_DIR, exist_ok=True)
            daily = os.path.join(BACKUP_DIR, f"playtest_data_{today()}.json")
            shutil.copy2(DATA_FILE, daily)
        except Exception:
            pass

    def snapshot(self):
        return {"version": self.version, "data": self.data}

    def touch(self, cid, name):
        if cid:
            self.presence[cid] = {"name": (name or "Guest")[:40], "seen": time.time()}

    def online(self):
        cutoff = time.time() - 12
        for k in [k for k, v in self.presence.items() if v["seen"] < cutoff]:
            del self.presence[k]
        return sorted({v["name"] for v in self.presence.values()})

    def apply(self, op, user):
        with self.lock:
            result = _apply(self.data, op, (user or "Guest")[:40])
            self.version += 1
            self._write(self.data)
            return result


def _s(v, n=200):
    return str(v if v is not None else "").strip()[:n]


def _date(v, fallback):
    try:
        return datetime.date.fromisoformat(str(v)).isoformat()
    except Exception:
        return fallback


def _apply(d, op, user):
    t = op.get("type")
    if t == "game.save":
        g = op.get("game") or {}
        gid = g.get("id")
        existing = next((x for x in d["games"] if x["id"] == gid), None) if gid else None
        rec = {
            "id": gid if existing else new_id(),
            "name": _s(g.get("name"), 120) or "Untitled game",
            "platform": g.get("platform") if g.get("platform") in PLATFORMS else "PC",
            "build": _s(g.get("build"), 60),
            "date": _date(g.get("date"), today()),
            "notes": _s(g.get("notes"), 4000),
            "createdAt": existing["createdAt"] if existing else now_iso(),
            "updatedAt": now_iso(),
            "updatedBy": user,
        }
        if existing:
            existing.update(rec)
        else:
            d["games"].append(rec)
        return {"id": rec["id"]}

    if t == "game.delete":
        gid = op.get("id")
        d["games"] = [x for x in d["games"] if x["id"] != gid]
        d["entries"] = [x for x in d["entries"] if x["gameId"] != gid]
        return {}

    if t == "entry.save":
        e = op.get("entry") or {}
        eid = e.get("id")
        existing = next((x for x in d["entries"] if x["id"] == eid), None) if eid else None
        if not any(g["id"] == e.get("gameId") for g in d["games"]):
            raise ValueError("Pick a game for this entry")
        valid_deps = {x["id"] for x in d["lists"]["deps"]}
        valid_cats = {x["id"] for x in d["lists"]["categories"]}
        status = e.get("status") if e.get("status") in STATUSES else "Open"
        fixed_date = existing.get("fixedDate", "") if existing else ""
        if status in ("Fixed", "Verified") and not fixed_date:
            fixed_date = today()
        if status not in ("Fixed", "Verified"):
            fixed_date = ""
        rec = {
            "id": eid if existing else new_id(),
            "gameId": e["gameId"],
            "title": _s(e.get("title"), 200) or "Untitled issue",
            "details": _s(e.get("details"), 8000),
            "fix": _s(e.get("fix"), 8000),
            "category": e.get("category") if e.get("category") in valid_cats else "",
            "priority": e.get("priority") if e.get("priority") in PRIORITIES else "Medium",
            "status": status,
            "deps": [x for x in (e.get("deps") or []) if x in valid_deps][:20],
            "build": _s(e.get("build"), 60),
            "reporter": _s(e.get("reporter"), 60),
            "assignee": _s(e.get("assignee"), 60),
            "date": _date(e.get("date"), today()),
            "fixedDate": fixed_date,
            "createdAt": existing["createdAt"] if existing else now_iso(),
            "createdBy": existing.get("createdBy", user) if existing else user,
            "updatedAt": now_iso(),
            "updatedBy": user,
        }
        if existing:
            existing.update(rec)
        else:
            d["entries"].append(rec)
        return {"id": rec["id"]}

    if t == "entry.patch":  # quick inline edits from the table
        e = next((x for x in d["entries"] if x["id"] == op.get("id")), None)
        if not e:
            raise ValueError("Entry no longer exists")
        field, value = op.get("field"), op.get("value")
        if field == "status" and value in STATUSES:
            e["status"] = value
            if value in ("Fixed", "Verified"):
                e["fixedDate"] = e.get("fixedDate") or today()
            else:
                e["fixedDate"] = ""
        elif field == "priority" and value in PRIORITIES:
            e["priority"] = value
        else:
            raise ValueError("Bad field")
        e["updatedAt"], e["updatedBy"] = now_iso(), user
        return {"id": e["id"]}

    if t == "entry.delete":
        d["entries"] = [x for x in d["entries"] if x["id"] != op.get("id")]
        return {}

    if t == "list.save":
        name = op.get("name")
        if name not in LIST_NAMES:
            raise ValueError("Unknown list")
        items, seen = [], set()
        for it in op.get("items") or []:
            label = _s(it.get("label"), 80)
            if not label or label.lower() in seen:
                continue
            seen.add(label.lower())
            color = it.get("color") if isinstance(it.get("color"), str) and it["color"].startswith("#") else PALETTE[len(items) % len(PALETTE)]
            items.append({"id": it.get("id") or new_id(), "label": label, "color": color[:9]})
        d["lists"][name] = items
        ids = {x["id"] for x in items}
        for e in d["entries"]:  # drop references to deleted options
            if name == "deps":
                e["deps"] = [x for x in e.get("deps", []) if x in ids]
            elif e.get("category") and e["category"] not in ids:
                e["category"] = ""
        return {"items": items}

    raise ValueError(f"Unknown operation: {t}")


STORE = None
INDEX_HTML = b""


class Handler(BaseHTTPRequestHandler):
    server_version = "ChilloutPlaytest/1.0"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            return self._send(200, INDEX_HTML, "text/html; charset=utf-8")
        if u.path == "/api/ping":
            return self._send(200, {"app": "chillout-playtest", "urls": SHARE_URLS})
        if u.path == "/api/state":
            STORE.touch(q.get("cid", [""])[0], q.get("who", [""])[0])
            since = q.get("v", ["0"])[0]
            out = {"version": STORE.version, "online": STORE.online(), "urls": SHARE_URLS}
            if since != str(STORE.version):
                with STORE.lock:
                    out["data"] = json.loads(json.dumps(STORE.data))
            return self._send(200, out)
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/api/op":
            return self._send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 2_000_000:
                return self._send(413, {"error": "too large"})
            op = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            res = STORE.apply(op, op.get("user"))
            with STORE.lock:
                snap = json.loads(json.dumps(STORE.snapshot()))
            return self._send(200, {"ok": True, "result": res, **snap})
        except ValueError as e:
            return self._send(400, {"ok": False, "error": str(e)})
        except Exception as e:
            return self._send(500, {"ok": False, "error": f"Server error: {e}"})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows reuse would let two copies share one port

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


# ---------------------------------------------------------------- helpers

IS_WIN = os.name == "nt"
FROZEN = getattr(sys, "frozen", False)
SETTINGS_FILE = os.path.join(DATA_DIR, "tracker_settings.json")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "ChilloutPlaytestTracker"
FW_RULE = "Chillout Playtest Tracker"
NO_WINDOW = 0x08000000 if IS_WIN else 0
SHARE_URLS = []


def setup_logging():
    """A windowless exe has no console: send prints to a log file instead."""
    if sys.stdout is None or sys.stderr is None or FROZEN:
        try:
            f = open(os.path.join(DATA_DIR, "tracker.log"), "a", encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr = f
        except Exception:
            pass
    print(f"\n--- start {now_iso()} ---")


def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    except Exception as e:
        print("settings save failed:", e)


def lan_ips():
    ips = []
    try:  # UDP "connect" sends no packets; it only picks the outbound interface
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except Exception:
        pass
    return ips


def running_copy(port):
    """True if a tracker is already answering on this port."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8")).get("app") == "chillout-playtest"
    except Exception:
        return False


def msgbox(text, yes_no=False):
    if not IS_WIN:
        print(text)
        return True
    import ctypes
    flags = 0x40 | 0x40000 | (0x04 if yes_no else 0)  # info icon, topmost, yes/no
    return ctypes.windll.user32.MessageBoxW(0, text, APP_NAME, flags) in (1, 6)


def run_hidden(args):
    import subprocess
    return subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          creationflags=NO_WINDOW)


# ---------------------------------------------------------------- start with Windows

def autostart_enabled():
    if not IS_WIN:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(on):
    if not (IS_WIN and FROZEN):
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, f'"{sys.executable}" --autostart')
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except OSError:
                pass


# ---------------------------------------------------------------- firewall

def firewall_ok():
    if not (IS_WIN and FROZEN):
        return True
    try:
        r = run_hidden(["netsh", "advfirewall", "firewall", "show", "rule", f"name={FW_RULE}", "verbose"])
        return r.returncode == 0 and sys.executable.lower() in r.stdout.lower()
    except Exception:
        return True  # can't tell; don't nag


def fix_firewall():
    """Adds an inbound allow rule for this exe. Windows shows its own admin (UAC) prompt."""
    import ctypes
    exe = sys.executable
    cmd = (f'/c netsh advfirewall firewall delete rule name="{FW_RULE}" & '
           f'netsh advfirewall firewall delete rule name="{os.path.basename(exe).lower()}" & '
           f'netsh advfirewall firewall add rule name="{FW_RULE}" dir=in action=allow '
           f'program="{exe}" enable=yes profile=private,domain')
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", cmd, None, 0)
    if rc <= 32:
        return False  # admin prompt declined
    for _ in range(60):
        time.sleep(1)
        if firewall_ok():
            return True
    return False


# ---------------------------------------------------------------- tray

def copy_text(text):
    try:
        import subprocess
        subprocess.run(["clip"], input=text.encode("utf-8"), creationflags=NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def run_tray(httpd, port, settings, quiet):
    import pystray
    from PIL import Image

    local = f"http://localhost:{port}"
    link = SHARE_URLS[0] if SHARE_URLS else local
    fw = {"ok": firewall_ok()}

    def open_tracker(icon=None, item=None):
        webbrowser.open(local)

    def copy_link(icon, item):
        copy_text(link)
        icon.notify(f"Copied {link}\nSend it to people on the same network.", APP_NAME)

    def toggle_autostart(icon, item):
        on = not autostart_enabled()
        set_autostart(on)
        settings["autostart"] = on
        save_settings(settings)

    def firewall(icon, item):
        if fw["ok"]:
            icon.notify("Other devices on your network are already allowed.", APP_NAME)
            return

        def work():
            fw["ok"] = fix_firewall()
            icon.notify("Network access allowed. Other devices can open the link now."
                        if fw["ok"] else "Network access was not changed.", APP_NAME)
            icon.update_menu()
        threading.Thread(target=work, daemon=True).start()

    def open_folder(icon, item):
        os.startfile(DATA_DIR)

    def quit_app(icon, item):
        if msgbox("Stop the Playtest Tracker?\n\nNobody on the network can open it until you start it again.", yes_no=True):
            icon.visible = False
            threading.Thread(target=httpd.shutdown, daemon=True).start()
            icon.stop()

    Item = pystray.MenuItem
    menu = pystray.Menu(
        Item("Open tracker", open_tracker, default=True),
        Item("Copy network link", copy_link),
        Item(f"Link:  {link}", lambda i, it: None, enabled=False),
        pystray.Menu.SEPARATOR,
        Item("Start with Windows", toggle_autostart, checked=lambda it: autostart_enabled()),
        Item("Allow other devices (firewall)", firewall, checked=lambda it: fw["ok"]),
        Item("Open data folder", open_folder),
        pystray.Menu.SEPARATOR,
        Item("Quit tracker", quit_app),
    )
    try:
        image = Image.open(resource_path("icon.ico"))
    except Exception:
        image = Image.new("RGB", (64, 64), (91, 108, 240))
    icon = pystray.Icon(RUN_NAME, image, f"{APP_NAME}\n{link}", menu)

    def setup(ic):
        ic.visible = True
        if not quiet:
            ic.notify(f"Running in the background (tray, bottom-right).\nShare: {link}", APP_NAME)

    icon.run(setup=setup)


# ---------------------------------------------------------------- main

def main():
    global STORE, INDEX_HTML, SHARE_URLS
    setup_logging()
    port = next((int(a) for a in sys.argv[1:] if a.isdigit()), DEFAULT_PORT)
    autostarted = "--autostart" in sys.argv
    quiet = autostarted or "--no-browser" in sys.argv

    # Already running? Just open it. Keeps one copy and one fixed link.
    if running_copy(port):
        if not quiet:
            webbrowser.open(f"http://localhost:{port}")
        return

    with open(resource_path("index.html"), "rb") as f:
        INDEX_HTML = f.read()
    STORE = Store()
    settings = load_settings()

    if IS_WIN and FROZEN and not settings.get("firewall_asked") and not firewall_ok():
        settings["firewall_asked"] = True
        save_settings(settings)
        if msgbox("Let other PCs and phones on your network open the tracker?\n\n"
                  "Windows will ask for admin permission once.", yes_no=True):
            fix_firewall()

    httpd = None
    try:
        httpd = Server(("0.0.0.0", port), Handler)
    except OSError:
        if running_copy(port):  # another copy won the race
            if not quiet:
                webbrowser.open(f"http://localhost:{port}")
            return
        msgbox(f"Port {port} is used by another program.\n\n"
               f"Start the tracker with another port, e.g.:\nChilloutPlaytestTracker.exe {port + 1}")
        return

    SHARE_URLS = [f"http://{ip}:{port}" for ip in lan_ips()]
    try:
        SHARE_URLS.append(f"http://{socket.gethostname()}:{port}")
    except Exception:
        pass
    print("Serving on", port, SHARE_URLS)
    print("Data file:", DATA_FILE)

    # Start with Windows: on by default, and keep the path current if the exe moved.
    if IS_WIN and FROZEN and settings.get("autostart", True):
        try:
            set_autostart(True)
        except Exception as e:
            print("autostart failed:", e)

    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    if not quiet:
        threading.Timer(0.6, lambda: webbrowser.open(f"http://localhost:{port}")).start()

    try:
        run_tray(httpd, port, settings, quiet)
    except Exception as e:  # no tray available: keep serving until the process is killed
        print("tray unavailable:", e)
        while True:
            time.sleep(3600)
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()


