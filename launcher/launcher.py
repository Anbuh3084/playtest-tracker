"""Chillout Playtest Tracker - desktop launcher.

Opens the online tracker in its own app window (no browser tabs or address bar).
Nothing runs in the background and no data is stored on this PC: everything lives online.
"""
import os
import shutil
import subprocess
import webbrowser

URL = "https://anbuh3084.github.io/playtest-tracker/"


def find_app_browser():
    """Edge ships with Windows 10/11; Chrome or Brave also support --app windows."""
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
