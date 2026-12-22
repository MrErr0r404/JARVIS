"""App skills: open Windows apps by name."""

import difflib
import os

# What you say -> what Windows should launch.
# ".exe" names are found through Windows' "App Paths" registry, like the Run box (Win + R).
# "xyz:" entries are app links that Windows opens with the right app.
APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "command prompt": "cmd.exe",
    "terminal": "wt.exe",
    "file explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
    "camera": "microsoft.windows.camera:",
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "vs code": "code.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "powerpoint": "powerpnt.exe",
    "whatsapp": "whatsapp:",
    "spotify": "spotify:",
}

# Other ways people say the same app
ALIASES = {
    "calc": "calculator",
    "cmd": "command prompt",
    "files": "file explorer",
    "explorer": "file explorer",
    "my computer": "file explorer",
    "google chrome": "chrome",
    "browser": "chrome",
    "microsoft edge": "edge",
    "vscode": "vs code",
    "visual studio code": "vs code",
    "code": "vs code",
    "ms word": "word",
    "microsoft word": "word",
    "ppt": "powerpoint",
}


def _resolve(name: str) -> str | None:
    """Turn a spoken app name into a launch target, or None if unknown."""
    key = name.strip().lower().strip(" .")
    key = ALIASES.get(key, key)
    if key in APPS:
        return APPS[key]
    # Not on the list above: look for it among the apps in the Start menu
    app_id = _start_menu_app(key)
    return f"shell:AppsFolder\\{app_id}" if app_id else None


_start_apps: dict[str, str] | None = None  # Start menu name (lowercase) -> app id


def _start_menu_app(name: str) -> str | None:
    """App id of an installed app whose Start menu name matches what was said
    ("claude" -> Claude, "chatgpt" -> ChatGPT). Exact or near-exact names only,
    so "open google" still opens the website rather than Google Chrome."""
    global _start_apps
    if _start_apps is None:
        _start_apps = {}
        try:
            import win32com.client
            folder = win32com.client.Dispatch("Shell.Application").NameSpace("shell:AppsFolder")
            for item in folder.Items():
                _start_apps.setdefault(item.Name.lower(), item.Path)
        except Exception as error:
            print(f"[apps] couldn't read the Start menu: {error}")
    if name in _start_apps:
        return _start_apps[name]
    close = difflib.get_close_matches(name, _start_apps, n=1, cutoff=0.85)
    return _start_apps[close[0]] if close else None


def knows_app(name: str) -> bool:
    """True if `name` is an app JARVIS knows how to open."""
    return _resolve(name) is not None


def open_app(name: str) -> str:
    """Open an installed Windows app by name, e.g. 'notepad', 'chrome', 'vs code'."""
    target = _resolve(name)
    if target is None:
        return f"I don't know an app called {name} yet."
    try:
        os.startfile(target)
    except OSError:
        return f"I couldn't open {name}. It may not be installed."
    return f"Opening {name}."


if __name__ == "__main__":
    # Live test (opens real apps):  python -m skills.apps
    print(open_app("notepad"))
    print(open_app("calculator"))
    print(open_app("teleporter"))  # unknown app: should politely refuse
