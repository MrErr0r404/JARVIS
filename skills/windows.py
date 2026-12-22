"""Window skills: minimize, maximize, close and bring back app windows.

    window_action("minimize", "spotify")   -> minimizes Spotify
    window_action("maximize", "this")      -> the window you're using right now
    window_action("restore", "chrome")     -> brings Chrome back to the front
    minimize_all()                         -> shows the desktop

Windows are matched by their program (spotify.exe, code.exe...) or their title
("YouTube", "Calculator"), so it works for normal apps, Store apps and web apps.
"""

import ctypes
import time
from ctypes import wintypes

import psutil
import pyautogui

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SW_MAXIMIZE, SW_MINIMIZE, SW_RESTORE = 3, 6, 9
WM_CLOSE = 0x0010
WS_EX_TOOLWINDOW = 0x00000080
GWL_EXSTYLE = -20

# Spoken name -> program name (without .exe) when they differ
PROGRAMS = {
    "vs code": "code", "visual studio code": "code", "vscode": "code", "code": "code",
    "word": "winword", "ms word": "winword", "microsoft word": "winword",
    "powerpoint": "powerpnt", "ppt": "powerpnt", "excel": "excel",
    "edge": "msedge", "microsoft edge": "msedge", "browser": "chrome",
    "chrome": "chrome", "google chrome": "chrome",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "task manager": "taskmgr", "command prompt": "cmd", "cmd": "cmd",
    "terminal": "windowsterminal", "notepad": "notepad", "paint": "mspaint",
    "spotify": "spotify", "whatsapp": "whatsapp", "firefox": "firefox",
}
THIS_WINDOW = {"this", "this window", "current", "current window", "it", "this app", "the window", "window"}


def _title(hwnd) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _program(hwnd) -> str:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower().removesuffix(".exe")
    except psutil.Error:
        return ""


def _app_windows() -> list[int]:
    """Visible, titled top-level windows: the ones you see on the taskbar."""
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def check(hwnd, _):
        if (user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd)
                and not user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW):
            found.append(hwnd)
        return True

    user32.EnumWindows(check, 0)
    return found


def _is_jarvis(hwnd) -> bool:
    """JARVIS's own console window shouldn't count as 'this window'."""
    return hwnd == kernel32.GetConsoleWindow()


def find_windows(app: str) -> list[int]:
    """Windows belonging to an app, by program name first, then by title."""
    name = app.lower().strip()
    if name.startswith("the "):
        name = name[4:]
    name = name.removesuffix(" app").removesuffix(" window").strip()
    if name in THIS_WINDOW:
        front = user32.GetForegroundWindow()
        if front and not _is_jarvis(front):
            return [front]
        # JARVIS's console is in front: use the next app window behind it
        others = [h for h in _app_windows() if not _is_jarvis(h)]
        return others[:1]

    program = PROGRAMS.get(name, name.replace(" ", ""))
    windows = _app_windows()
    by_program = [h for h in windows if _program(h) == program and not _is_jarvis(h)]
    if by_program and name != "youtube":
        return by_program
    return [h for h in windows if name in _title(h).lower() and not _is_jarvis(h)]


def _bring_to_front(hwnd) -> None:
    pyautogui.press("alt")  # Windows only lets the active program change focus; this counts
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)


def window_action(action: str, app: str = "this") -> str:
    """Minimize, maximize or restore (bring back) an app's windows."""
    action = action.lower().strip()
    if action in ("bring back", "show", "switch to", "open", "unminimize", "focus"):
        action = "restore"
    if action in ("quit", "exit", "shut"):
        action = "close"
    if action not in ("minimize", "maximize", "restore", "close"):
        return f"I can minimize, maximize, close or bring back a window, not {action}."

    windows = find_windows(app)
    if not windows:
        return f"I can't find an open {app} window."
    label = "the window" if app.lower().strip() in THIS_WINDOW else app

    for hwnd in windows:
        if action == "close":
            # Same as clicking the X: apps with unsaved work still ask you to save first
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        elif action == "minimize":
            user32.ShowWindow(hwnd, SW_MINIMIZE)
        elif action == "maximize":
            _bring_to_front(hwnd)
            user32.ShowWindow(hwnd, SW_MAXIMIZE)
        else:
            _bring_to_front(hwnd)
        time.sleep(0.05)
    if action == "restore":
        return f"Here's {label}."
    done = {"minimize": "Minimized", "maximize": "Maximized", "close": "Closed"}[action]
    return f"{done} {label}."


def minimize_all() -> str:
    """Minimize every window and show the desktop (same as Win + D)."""
    pyautogui.hotkey("win", "d")
    return "Showing the desktop."
