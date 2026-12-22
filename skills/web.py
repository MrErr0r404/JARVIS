"""Web skills: open websites, search Google, play YouTube videos.

YouTube links open in the installed YouTube app (a Chrome web app) when it exists,
instead of a browser tab. Turn that off with YOUTUBE_IN_APP in config.py.
"""

import os
import re
import subprocess
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

import config


def _youtube_app() -> tuple[str, str] | None:
    """(chrome_proxy.exe path, app id) of the installed YouTube app, read from its
    Start menu shortcut. None if the app isn't installed."""
    import win32com.client  # comes with pywin32 (installed alongside pyttsx3)
    start_menu = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs"
    for link in start_menu.rglob("YouTube.lnk"):
        shortcut = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(link))
        if m := re.search(r"--app-id=(\w+)", shortcut.Arguments):
            return shortcut.TargetPath, m.group(1)
    return None


_youtube_app_cache: tuple[str, str] | None | bool = False  # False = not looked yet


def _open_url(url: str) -> None:
    """Open a link: YouTube links in the YouTube app if installed, everything else in the browser."""
    global _youtube_app_cache
    if config.YOUTUBE_IN_APP and "youtube.com" in url:
        if _youtube_app_cache is False:
            try:
                _youtube_app_cache = _youtube_app()
            except Exception:
                _youtube_app_cache = None
        if _youtube_app_cache:
            proxy, app_id = _youtube_app_cache
            subprocess.Popen([proxy, "--profile-directory=Default", f"--app-id={app_id}",
                              f"--app-launch-url-for-shortcuts-menu-item={url}"])
            return
    webbrowser.open(url)

# Short names you can say instead of full addresses
SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "whatsapp": "https://web.whatsapp.com",
    "instagram": "https://www.instagram.com",
    "linkedin": "https://www.linkedin.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "wikipedia": "https://www.wikipedia.org",
    "amazon": "https://www.amazon.in",
    "netflix": "https://www.netflix.com",
}


def _to_url(site: str) -> str:
    """Turn 'youtube', 'github.com' or a full URL into something a browser can open."""
    name = site.strip().lower()
    if name in SITES:
        return SITES[name]
    if name.startswith(("http://", "https://")):
        return site.strip()
    if "." not in name:
        name += ".com"  # "reddit" -> "reddit.com"
    return "https://" + name.replace(" ", "")


def open_website(site: str) -> str:
    """Open a website by name ('youtube') or address ('github.com')."""
    url = _to_url(site)
    _open_url(url)
    return f"Opening {site}."


def google_search(query: str) -> str:
    """Search Google for the query."""
    webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote_plus(query))
    return f"Here are the Google results for {query}."


def find_youtube_video(query: str) -> str | None:
    """Return the watch URL of the top YouTube result, or None if it can't be found."""
    search_url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    request = urllib.request.Request(search_url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            page = response.read().decode("utf-8", errors="ignore")
    except OSError:
        return None
    match = re.search(r'"videoId":"([\w-]{11})"', page)
    return f"https://www.youtube.com/watch?v={match.group(1)}" if match else None


def play_youtube(query: str) -> str:
    """Play the top YouTube video for the query (falls back to the search page)."""
    video = find_youtube_video(query)
    if video:
        _open_url(video)
        return f"Playing {query} on YouTube."
    _open_url("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query))
    return f"I couldn't pick a video, so here are YouTube results for {query}."


if __name__ == "__main__":
    # Live test (opens your browser):  python -m skills.web
    print(open_website("youtube"))
    print(google_search("weather today"))
    print(play_youtube("lofi hip hop"))
