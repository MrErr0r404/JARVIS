"""Start JARVIS with Windows: a shortcut in your personal Startup folder.

Same thing Windows does when an app has "Run at startup" switched on; you can also
see and turn it off in Task Manager > Startup apps. Nothing system-wide is changed.
"""

from pathlib import Path

import win32com.client
from win32com.shell import shell, shellcon

PROJECT = Path(__file__).resolve().parent
SHORTCUT = Path(shell.SHGetKnownFolderPath(shellcon.FOLDERID_Startup)) / "JARVIS.lnk"


def launch_target() -> tuple[str, str]:
    """(program, arguments) that start JARVIS in the background: Jarvis.exe if it's
    been built, otherwise the windowless Python running app.py."""
    exe = PROJECT / "Jarvis.exe"
    if exe.exists():
        return str(exe), ""
    return str(PROJECT / ".venv" / "Scripts" / "pythonw.exe"), f'"{PROJECT / "app.py"}"'


def is_enabled() -> bool:
    return SHORTCUT.exists()


def enable() -> None:
    program, arguments = launch_target()
    link = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(SHORTCUT))
    link.TargetPath = program
    link.Arguments = arguments
    link.WorkingDirectory = str(PROJECT)
    icon = PROJECT / "assets" / "jarvis.ico"
    if icon.exists():
        link.IconLocation = str(icon)
    link.Description = "Start JARVIS voice assistant"
    link.Save()


def disable() -> None:
    SHORTCUT.unlink(missing_ok=True)
