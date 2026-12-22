r"""JARVIS as a background app with a tray icon (no terminal window).

Run:  .\.venv\Scripts\pythonw.exe app.py      (or double-click Jarvis.exe)

Tray menu (right-click the arc-reactor icon by the clock):
    Pause / Resume listening, Start with Windows, Open log, Open JARVIS folder, Quit
Everything JARVIS prints goes to logs/jarvis.log instead of a terminal.
"""

import ctypes
import os
import sys
import threading
import time
import traceback
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
os.chdir(PROJECT)
sys.path.insert(0, str(PROJECT))

LOG_DIR = PROJECT / "logs"
LOG_FILE = LOG_DIR / "jarvis.log"


def _send_output_to_log() -> None:
    """No terminal in background mode, so print() writes to logs/jarvis.log."""
    LOG_DIR.mkdir(exist_ok=True)
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 2_000_000:  # keep it from growing forever
        LOG_FILE.replace(LOG_DIR / "jarvis.old.log")
    log = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    log.write(f"\n===== JARVIS started {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    sys.stdout = sys.stderr = log


def main() -> None:
    from single_instance import already_running
    if already_running():
        ctypes.windll.user32.MessageBoxW(None, "JARVIS is already running.\nLook for its icon by the clock.",
                                         "JARVIS", 0x40)
        return
    _send_output_to_log()

    import pystray

    import autostart
    import main as jarvis
    from make_icon import tray_image

    stop, paused = threading.Event(), threading.Event()
    state = {"status": "Starting"}
    icon = pystray.Icon("JARVIS", tray_image(), "JARVIS - Starting")

    def set_status(text: str) -> None:
        state["status"] = text
        icon.title = f"JARVIS - {text}"[:127]
        icon.update_menu()

    def run_jarvis() -> None:
        try:
            jarvis.run(stop=stop, paused=paused, on_status=set_status)
            print("JARVIS stopped (goodbye).")
        except Exception:
            traceback.print_exc()
            set_status("Stopped by an error, see Open log")
            icon.notify("JARVIS stopped because of an error. Right-click the icon > Open log.", "JARVIS")
            return
        quit_app(icon)

    def toggle_pause(icon_, _item) -> None:
        if paused.is_set():
            paused.clear()
            icon_.icon = tray_image()
            set_status("Waiting for Hey Jarvis")
        else:
            paused.set()
            icon_.icon = tray_image(paused=True)
            set_status("Paused (not listening)")

    def toggle_autostart(_icon, _item) -> None:
        autostart.disable() if autostart.is_enabled() else autostart.enable()
        icon.update_menu()

    def quit_app(icon_, _item=None) -> None:
        stop.set()
        from voice import ducking
        ducking.unduck()  # never leave other apps turned down
        icon_.stop()
        sys.stdout.flush()
        os._exit(0)  # the mic may be mid-listen; don't wait for it

    icon.menu = pystray.Menu(
        pystray.MenuItem(lambda _item: f"Status: {state['status']}", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Pause listening", toggle_pause, checked=lambda _item: paused.is_set()),
        pystray.MenuItem("Start with Windows", toggle_autostart, checked=lambda _item: autostart.is_enabled()),
        pystray.MenuItem("Open log", lambda: os.startfile(LOG_FILE)),
        pystray.MenuItem("Open JARVIS folder", lambda: os.startfile(PROJECT)),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit JARVIS", quit_app),
    )

    def on_ready(icon_) -> None:
        icon_.visible = True
        threading.Thread(target=run_jarvis, daemon=True, name="jarvis").start()

    icon.run(setup=on_ready)


if __name__ == "__main__":
    main()
