"""The tools every AI brain can use: thin wrappers around the skills.

The AI reads each function's name, type hints and docstring to decide when to
call it, so the docstrings are written for the AI. To give JARVIS a new ability:
write the skill in skills/, add a wrapper here, and add it to TOOLS.
"""

from skills import apps, files, memory, spotify, system, weather, web, whatsapp, windows


def open_website(site: str) -> str:
    """Open a website in the browser.

    Args:
        site: A site name like "youtube" or "gmail", or an address like "github.com".
    """
    return web.open_website(site)


def google_search(query: str) -> str:
    """Search Google and show the results in the browser.

    Args:
        query: What to search for.
    """
    return web.google_search(query)


def play_youtube(query: str) -> str:
    """Find and play the top YouTube video for a song, artist, topic or video name.
    Use this for videos, or for music only when the user says YouTube.

    Args:
        query: What to play, e.g. "Arijit Singh songs" or "lofi hip hop".
    """
    return web.play_youtube(query)


def play_spotify(query: str = "") -> str:
    """Play music in the Spotify app. Use this for songs, artists and music in general,
    unless the user asks for YouTube or a video.

    Args:
        query: Song, artist, album or playlist to play, e.g. "Shape of You". Leave empty to
            just continue the user's own music on Spotify.
    """
    return spotify.play_spotify(query) if query.strip() else spotify.resume_spotify()


def media_control(action: str) -> str:
    """Control whatever music or video is playing (Spotify, YouTube, ...).

    Args:
        action: One of "pause", "resume", "next" or "previous".
    """
    return spotify.media_key(action)


def open_app(name: str) -> str:
    """Open an installed Windows app: notepad, calculator, paint, command prompt, terminal,
    file explorer, task manager, settings, camera, chrome, edge, firefox, vs code, word,
    excel, powerpoint, whatsapp, spotify.

    Args:
        name: The app's name from the list above.
    """
    if not apps.knows_app(name) and (name.lower() in web.SITES or "." in name):
        return web.open_website(name)  # small models often say "open_app youtube"
    return apps.open_app(name)


def control_window(action: str, app: str = "this") -> str:
    """Minimize, maximize, close or bring back (restore) an open app's window.

    Args:
        action: One of "minimize", "maximize", "close" or "restore".
        app: The app's name, e.g. "spotify", "chrome", "youtube", "notepad",
            or "this" for the window the user is using right now.
    """
    return windows.window_action(action, app)


def find_file(name: str, kind: str = "any") -> str:
    """Find a file or folder on the PC and show it in File Explorer.

    Args:
        name: Part of the file or folder name, e.g. "resume" or "physics notes".
        kind: "file", "folder" or "any".
    """
    return files.find_file(name, kind)


def open_file(name: str) -> str:
    """Find a file on the PC by name and open it with its usual app.

    Args:
        name: Part of the file name, e.g. "resume" or "budget.xlsx".
    """
    return files.open_file(name)


def open_folder(name: str) -> str:
    """Open a folder in File Explorer: downloads, documents, desktop, pictures, music,
    videos, or any folder by name.

    Args:
        name: The folder, e.g. "downloads" or "college projects".
    """
    return files.open_folder(name)


def show_desktop() -> str:
    """Minimize all windows and show the desktop."""
    return windows.minimize_all()


def tell_time() -> str:
    """Get the current local time."""
    return system.tell_time()


def tell_date() -> str:
    """Get today's date and day of the week."""
    return system.tell_date()


def send_whatsapp(contact: str, message: str) -> str:
    """Prepare a WhatsApp message to a saved contact. It is NOT sent yet: the user will be
    asked to confirm with yes or no first.

    Args:
        contact: The contact's name as the user said it, e.g. "mom" or "rahul".
        message: The exact message text to send.
    """
    return whatsapp.prepare_whatsapp(contact, message)


def set_volume(level: int) -> str:
    """Set the PC's sound volume to an exact percentage.

    Args:
        level: Volume from 0 to 100.
    """
    return system.set_volume(level)


def adjust_volume(action: str) -> str:
    """Change the PC's sound without an exact number.

    Args:
        action: One of "up", "down", "mute" or "unmute".
    """
    return system.adjust_volume(action)


def battery_status() -> str:
    """Get the laptop's battery percentage and whether it's charging."""
    return system.battery_status()


def get_weather(city: str = "") -> str:
    """Get the current weather and today's high and low temperature.

    Args:
        city: The city name. Leave empty to use the user's home city.
    """
    return weather.get_weather(city)


def take_screenshot() -> str:
    """Take a screenshot of the whole screen and save it."""
    return system.take_screenshot()


def lock_pc() -> str:
    """Lock the Windows PC. Only when the user says "lock": NOT for shut down, restart or sleep."""
    return system.lock_pc()


def remember_fact(fact: str) -> str:
    """Save something the user wants you to remember for later, even after a restart.

    Args:
        fact: The thing to remember, in the user's words, e.g. "My exam is on Friday".
    """
    return memory.remember(fact)


TOOLS = [open_website, google_search, play_youtube, play_spotify, media_control, open_app,
         control_window, show_desktop, find_file, open_file, open_folder, tell_time, tell_date,
         send_whatsapp, set_volume, adjust_volume, battery_status, get_weather,
         take_screenshot, lock_pc, remember_fact]
