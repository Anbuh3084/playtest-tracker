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


TASK_NAME = "Chillout Playtest Tracker - 5 PM reminder"
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW: no console flash


def reminder_task(install):
    """Create (or remove) the per-user scheduled task that opens the end-of-day summary at 5 PM.

    Uses task XML so it also runs on battery power (schtasks' plain /SC DAILY would skip it then).
    """
    import sys
    import tempfile
    if not install:
        subprocess.run(["schtasks", "/Delete", "/F", "/TN", TASK_NAME], creationflags=NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    from xml.sax.saxutils import escape
    xml = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Shows what is done and not done in the Chillout Playtest Tracker at 5 PM.</Description></RegistrationInfo>
  <Triggers><CalendarTrigger><StartBoundary>2026-01-01T17:00:00</StartBoundary><Enabled>true</Enabled>
    <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger></Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>false</StartWhenAvailable><ExecutionTimeLimit>PT5M</ExecutionTimeLimit><Enabled>true</Enabled></Settings>
  <Actions Context="Author"><Exec><Command>{escape(sys.executable)}</Command><Arguments>--reminder</Arguments></Exec></Actions>
</Task>"""
    path = os.path.join(tempfile.gettempdir(), "chillout_tracker_task.xml")
    with open(path, "w", encoding="utf-16") as f:
        f.write(xml)
    try:
        subprocess.run(["schtasks", "/Create", "/F", "/TN", TASK_NAME, "/XML", path], creationflags=NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def main():
    global URL
    import sys
    import time
    if "--install-reminder" in sys.argv[1:]:
        reminder_task(True)
        return
    if "--remove-reminder" in sys.argv[1:]:
        reminder_task(False)
        return
    # --reminder (run daily at 5 PM by the installer's scheduled task) opens the end-of-day summary
    reminder = "--reminder" in sys.argv[1:]
    URL = f"{URL}?v={int(time.time())}"  # always load the newest version, never a cached copy
    if reminder:
        URL += "&reminder=1"
    size = "1100,860" if reminder else "1440,900"
    exe = find_app_browser()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={URL}", f"--window-size={size}"], close_fds=True)
            return
        except OSError:
            pass
    webbrowser.open(URL)


if __name__ == "__main__":
    main()
