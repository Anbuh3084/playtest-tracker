"""Chillout Playtest Tracker - desktop launcher.

Opens the online tracker in its own app window (no browser tabs or address bar).
Nothing runs in the background and no data is stored on this PC: everything lives online.
"""
import os
import shutil
import subprocess
import webbrowser

URL = "https://anbuh3084.github.io/playtest-tracker/"


CHROMIUM = ("brave.exe", "chrome.exe", "msedge.exe", "vivaldi.exe", "opera.exe", "chromium.exe")


def default_browser_exe():
    """The user's default browser, so the tracker shares its Google sign-in."""
    try:
        import shlex
        import winreg
        base = r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations"
        progid = None
        for sub in (r"https\UserChoice", r"https\UserChoiceLatest\ProgId", r"https\UserChoiceLatest",
                    r"http\UserChoice", r"http\UserChoiceLatest\ProgId"):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + "\\" + sub) as k:
                    progid = winreg.QueryValueEx(k, "ProgId")[0]
                if progid:
                    break
            except OSError:
                continue
        if not progid:
            return None
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r"\shell\open\command") as k:
            cmd = winreg.QueryValueEx(k, "")[0]
        exe = shlex.split(cmd, posix=False)[0].strip('"')
        return exe if os.path.isfile(exe) else None
    except Exception:
        return None


def find_app_browser():
    """Default browser first (if it supports app windows), else Edge/Chrome/Brave."""
    d = default_browser_exe()
    if d and os.path.basename(d).lower() in CHROMIUM:
        return d
    if d:  # default is Firefox etc.: just open it there
        return None
    pf = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    candidates = []
    for base in pf:
        if not base:
            continue
        candidates += [
            os.path.join(base, r"Microsoft\Edge\Application\msedge.exe"),
            os.path.join(base, r"Google\Chrome\Application\chrome.exe"),
            os.path.join(base, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
        ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return shutil.which("msedge") or shutil.which("chrome")


def main():
    global URL
    import time
    URL = f"{URL}?v={int(time.time())}"  # always load the newest version, never a cached copy
    exe = find_app_browser()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={URL}", "--window-size=1440,900"], close_fds=True)
            return
        except OSError:
            pass
    webbrowser.open(URL)


if __name__ == "__main__":
    main()
