"""Spotify skill: search the Spotify desktop app and play the top result.

How it works (no Spotify account keys needed):
    1. Open the link  spotify:search:<what you asked for>  -> Spotify shows its search page.
    2. Ask Windows' accessibility interface for Spotify's buttons. On the search page they
       have names like "Play Shape of You", so we can find the first result's Play button
       by its name, at any window size, without clicking screen coordinates.
    3. Press it. If that fails, Spotify is left open on the search page instead.
"""

import ctypes
import os
import time
import urllib.parse
from ctypes import wintypes

import psutil
import uiautomation as auto

user32 = ctypes.windll.user32

# Buttons that start with "Play" but aren't search results
NOT_RESULTS = {"play", "pause", "play next", "play all"}


def _spotify_window() -> int | None:
    """Handle of Spotify's main window, or None if it isn't open."""
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def check(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            try:
                if psutil.Process(pid.value).name().lower() == "spotify.exe":
                    found.append(hwnd)
            except psutil.Error:
                pass
        return True

    user32.EnumWindows(check, 0)
    return found[0] if found else None


def _result_play_buttons(window) -> list:
    """All 'Play <something>' buttons in the search results, top-left first."""
    buttons = []
    for control, _depth in auto.WalkControl(window, maxDepth=60):
        name = control.Name.strip()
        if (control.ControlTypeName == "ButtonControl" and name.lower().startswith("play ")
                and name.lower() not in NOT_RESULTS):
            rect = control.BoundingRectangle
            if rect.width() > 0:
                buttons.append((rect.top, rect.left, name, control))
    return [(name, control) for _top, _left, name, control in sorted(buttons, key=lambda b: (b[0], b[1]))]


def _search_box_text(window) -> str:
    """What's typed in Spotify's search box (normalised), or ''."""
    for control, _depth in auto.WalkControl(window, maxDepth=40):
        # The search box is a combo box named "What do you want to play?"
        # (there's also a hidden browser address bar, which we skip)
        if control.ControlTypeName in ("ComboBoxControl", "EditControl") \
                and control.ClassName != "OmniboxViewViews":
            try:
                value = control.GetValuePattern().Value
            except Exception:
                continue
            if value:
                return " ".join(value.replace("+", " ").lower().split())
    return ""


def _top_result_name(hwnd) -> str | None:
    buttons = _result_play_buttons(auto.ControlFromHandle(hwnd)) if hwnd else []
    return buttons[0][0] if buttons else None


def play_spotify(query: str) -> str:
    """Search Spotify for a song, artist, album or playlist and play the top result."""
    query = " ".join(query.strip().split())
    if not query:
        return "What should I play on Spotify?"

    # Remember what the page showed before, so we never press a stale result
    hwnd = _spotify_window()
    old_top = _top_result_name(hwnd)

    try:
        os.startfile("spotify:search:" + urllib.parse.quote(query))
    except OSError:
        return "I couldn't open Spotify. Is the Spotify app installed?"

    # Wait until the search box shows OUR search, then until the results have refreshed.
    # (Spotify only turns on its accessibility info once something asks, so keep asking.)
    deadline = time.monotonic() + 15
    matched_at = None
    while time.monotonic() < deadline:
        time.sleep(0.5)
        hwnd = _spotify_window()
        if not hwnd:
            continue
        window = auto.ControlFromHandle(hwnd)
        if matched_at is None:
            if _search_box_text(window) == query.lower():
                matched_at = time.monotonic()
            continue
        buttons = _result_play_buttons(window)
        if not buttons:
            continue
        name, button = buttons[0]
        # Same top result as before? It may still be the old page: give it 2 s to change.
        if name == old_top and time.monotonic() - matched_at < 2.0:
            continue
        print(f"   [spotify] pressing {name!r}")
        try:
            button.GetInvokePattern().Invoke()
        except Exception:
            button.Click(simulateMove=False)
        return f"Playing {query} on Spotify."
    return f"I opened Spotify and searched for {query}, but couldn't press play. It's on screen for you."


def resume_spotify() -> str:
    """Open Spotify and continue whatever was playing last ("play music on Spotify")."""
    try:
        os.startfile("spotify:")
    except OSError:
        return "I couldn't open Spotify. Is the Spotify app installed?"
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        time.sleep(0.5)
        hwnd = _spotify_window()
        if not hwnd:
            continue
        for control, _depth in auto.WalkControl(auto.ControlFromHandle(hwnd), maxDepth=40):
            if control.ControlTypeName == "ButtonControl":
                if control.Name == "Pause":
                    return "Spotify is already playing."
                if control.Name == "Play":  # the main player button
                    control.GetInvokePattern().Invoke()
                    return "Playing your music on Spotify."
    return "I opened Spotify, but couldn't press play."


def media_key(action: str) -> str:
    """Media keys work for Spotify, YouTube and most players: pause, resume, next, previous."""
    import pyautogui
    key = {"pause": "playpause", "resume": "playpause", "next": "nexttrack",
           "previous": "prevtrack"}.get(action)
    if key is None:
        return f"I can pause, resume, skip to next or go to previous, not '{action}'."
    pyautogui.press(key)
    return {"pause": "Paused.", "resume": "Resuming.", "next": "Next track.",
            "previous": "Previous track."}[action]


if __name__ == "__main__":
    print(play_spotify("shape of you ed sheeran"))
