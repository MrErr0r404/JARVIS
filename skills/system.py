"""System skills: time, date, volume, battery, screenshot, lock screen."""

import ctypes
from datetime import datetime
from pathlib import Path

import psutil
import pyautogui
from pycaw.pycaw import AudioUtilities

import config


# ---- Time & date ----

def tell_time() -> str:
    """Current time, e.g. 'It's 4:05 PM.'"""
    return "It's " + datetime.now().strftime("%I:%M %p").lstrip("0") + "."


def tell_date() -> str:
    """Today's date, e.g. 'Today is Sunday, 22 November 2026.'"""
    now = datetime.now()
    return f"Today is {now.strftime('%A')}, {now.day} {now.strftime('%B %Y')}."


# ---- Volume ----

def _speakers():
    return AudioUtilities.GetSpeakers().EndpointVolume


def get_volume() -> int:
    return round(_speakers().GetMasterVolumeLevelScalar() * 100)


def set_volume(level: int) -> str:
    """Set the PC volume to a percentage from 0 to 100."""
    level = max(0, min(100, int(level)))
    speakers = _speakers()
    speakers.SetMute(0, None)
    speakers.SetMasterVolumeLevelScalar(level / 100, None)
    return f"Volume set to {level} percent."


def adjust_volume(action: str) -> str:
    """'up' / 'down' change volume by 10%; 'mute' / 'unmute' toggle sound."""
    action = action.lower().strip()
    speakers = _speakers()
    if action == "mute":
        speakers.SetMute(1, None)
        return "Muted."
    if action == "unmute":
        speakers.SetMute(0, None)
        return f"Sound is back on, at {get_volume()} percent."
    if action in ("up", "down"):
        step = 10 if action == "up" else -10
        return set_volume(get_volume() + step)
    return f"I can turn the volume up, down, mute or unmute, not '{action}'."


# ---- Battery ----

def battery_status() -> str:
    """Battery percentage and whether it's charging."""
    battery = psutil.sensors_battery()
    if battery is None:
        return "This PC doesn't report a battery."
    if battery.power_plugged:
        return f"Battery is at {battery.percent} percent and plugged in."
    hours, minutes = divmod(max(battery.secsleft, 0) // 60, 60)
    left = f", about {hours} hours {minutes} minutes left" if battery.secsleft > 0 else ""
    return f"Battery is at {battery.percent} percent{left}."


# ---- Screen ----

def take_screenshot() -> str:
    """Save a screenshot of the whole screen to the screenshot folder."""
    folder = Path(config.SCREENSHOT_FOLDER).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"screenshot_{datetime.now():%Y%m%d_%H%M%S}.png"
    pyautogui.screenshot(str(path))
    return f"Screenshot saved in your Pictures, JARVIS folder."


def lock_pc() -> str:
    """Lock Windows (same as pressing Win + L)."""
    ctypes.windll.user32.LockWorkStation()
    return "Locking the PC."


if __name__ == "__main__":
    print(tell_time(), tell_date())
    print("Volume:", get_volume(), "%")
    print(battery_status())
