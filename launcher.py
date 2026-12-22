"""Source of Jarvis.exe: a tiny launcher that starts JARVIS in the background.

It runs app.py with this project's own Python (.venv), from the folder Jarvis.exe sits in,
so config.py, contacts and memory stay editable files. Rebuild with build_exe.ps1.
"""

import ctypes
import subprocess
import sys
from pathlib import Path

folder = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
pythonw = folder / ".venv" / "Scripts" / "pythonw.exe"
app = folder / "app.py"

if not pythonw.exists() or not app.exists():
    ctypes.windll.user32.MessageBoxW(
        None, f"Jarvis.exe must stay in the JARVIS project folder.\nMissing: "
              f"{pythonw if not pythonw.exists() else app}", "JARVIS", 0x10)
    sys.exit(1)

subprocess.Popen([str(pythonw), str(app)], cwd=str(folder),
                 creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
