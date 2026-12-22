"""Keyword brain.

Interface:
    match(text) -> str | None   # does the action if it's a clear, known command; None otherwise
    think(text) -> str          # same, but always returns something to say

It matches simple patterns like "open X", "volume up" or "message mom saying ...".
It's instant, exact and works offline, but only understands phrasings written here.

The AI brains call match() FIRST: clear commands run exactly as said (the small
local model sometimes rewords messages or skips tools), and the AI handles the rest.
"""

import re
from pathlib import Path

import config
from skills import apps, files, memory, spotify, system, weather, web, whatsapp, windows

# Polite filler that doesn't change the meaning
FILLER = r"\b(hey |ok |okay )?jarvis\b|\bplease\b|\bcan you\b|\bcould you\b|\bwould you\b|\bfor me\b"


def _clean(text: str, lower: bool = True) -> str:
    text = re.sub(FILLER, " ", text, flags=re.I)
    if lower:
        text = text.lower()
    text = re.sub(r"[^\w\s.,'?!-]", " ", text)  # keep dots (github.com) and normal punctuation
    return re.sub(r"\s+", " ", text).strip(" ,")


def match(text: str) -> str | None:
    """Run the command if it's one we clearly recognise; otherwise return None."""
    # WhatsApp first, on the original-case text, so the message is sent exactly as spoken.
    # "send a message to mom saying I'll be late" / "message rahul that I'm here"
    original = _clean(text, lower=False)
    if m := re.match(r"(?:send\s+(?:a\s+)?(?:whatsapp\s+)?message|message|text|whatsapp)"
                     r"(?:\s+to)?\s+(.+?)\s+(?:saying|that)\s+(.+)$", original, flags=re.I):
        return whatsapp.prepare_whatsapp(m.group(1), m.group(2).strip())

    # Memory, also on original-case text so names are saved as spoken
    if m := re.match(r"remember\s+(?:that\s+)?(.+)$", original, flags=re.I):
        return memory.remember(m.group(1))
    if m := re.match(r"my name is\s+(.+)$", original.strip(" .!"), flags=re.I):
        memory.remember(f"My name is {m.group(1)}")
        return f"Nice to meet you, {m.group(1)}. I'll remember that."

    t = _clean(text).strip(" .?!")

    if re.search(r"what do you (?:remember|know about me)|what have you (?:remembered|saved)", t):
        return memory.recall()
    if m := re.match(r"forget\s+(?:about\s+)?(.+)$", t):
        return memory.forget(m.group(1))

    # Several tasks in one sentence ("open youtube and notepad"): leave it to the AI.
    if re.search(r"\b(and|then|also)\b", t):
        return None

    # Files & folders: "find my resume", "where is the projects folder",
    # "search my pc for invoices", "open my downloads folder"
    on_pc = r"(?:\s+(?:on|in)\s+(?:my|the)\s+(?:pc|computer|laptop|files|file explorer|file manager))?"
    if m := re.fullmatch(r"search\s+(?:my|the)\s+(?:pc|computer|laptop|files)\s+for\s+(.+)", t):
        return files.search_in_explorer(m.group(1))
    if m := re.fullmatch(r"(?:find|locate|look for|where(?:'s| is| are))\s+(?!me\b|out\b)(?:my\s+|the\s+)?(.+?)"
                         r"(?:\s+(file|folder))?" + on_pc, t):
        return files.find_file(m.group(1), m.group(2) or "any")
    if m := re.fullmatch(r"search\s+(?:for\s+)?(?:my\s+|the\s+)?(.+?)\s+(file|folder)" + on_pc, t):
        return files.find_file(m.group(1), m.group(2))
    if m := re.fullmatch(r"open\s+(?:my\s+|the\s+)?(.+?)\s+folder", t):
        return files.open_folder(m.group(1))
    if m := re.fullmatch(r"open\s+(?:my\s+)?(downloads|documents|desktop|pictures|photos|music|videos)", t):
        return files.open_folder(m.group(1))
    if m := re.fullmatch(r"open\s+(?:the\s+|my\s+)?file\s+(.+)|open\s+(?:the\s+|my\s+)?(.+\.(?:pdf|docx?|xlsx?|"
                         r"pptx?|txt|csv|png|jpe?g|gif|mp[34]|mkv|zip|py|java|cpp|c|js|html))", t):
        return files.open_file(m.group(1) or m.group(2))

    # Windows: minimize / maximize / bring back
    if re.fullmatch(r"(?:minimi[sz]e|hide)\s+(?:all|everything|all(?: the)? windows)|show(?: me)?(?: the)? desktop", t):
        return windows.minimize_all()
    if m := re.fullmatch(r"(?:minimi[sz]e|hide)(?:\s+(.+))?|(?:get|move|put)\s+(.+?)\s+out of (?:the|my) way", t):
        return windows.window_action("minimize", m.group(1) or m.group(2) or "this")
    if m := re.fullmatch(r"(?:close|quit|exit)\s+(?:the\s+)?(.+?)(?:\s+app|\s+window)?", t):
        return windows.window_action("close", m.group(1))
    if m := re.fullmatch(r"(?:maximi[sz]e|make\s+(.+?)\s+(?:full\s*screen|bigger))(?:\s+(.+))?", t):
        return windows.window_action("maximize", m.group(1) or m.group(2) or "this")
    if m := re.fullmatch(r"(?:switch to|bring back|bring up|restore|unminimi[sz]e|go to)\s+(?:the\s+)?(.+)", t):
        if windows.find_windows(m.group(1)):
            return windows.window_action("restore", m.group(1))
        t = "open " + m.group(1)  # not open yet: open it instead

    # "play my favourite singer" needs memory to know who that is: leave it to the AI.
    personal = re.search(r"\b(my|mine|usual)\b", t)

    # Media controls for whatever is playing (Spotify, YouTube, ...)
    if re.fullmatch(r"(?:pause|stop)(?: the)?(?: music| song| video| it)?", t):
        return spotify.media_key("pause")
    if re.fullmatch(r"(?:resume|continue|unpause)(?: the)?(?: music| song| video| playing)?", t):
        return spotify.media_key("resume")
    if re.fullmatch(r"(?:next|skip)(?: this)?(?: song| track)?|play (?:the )?next (?:song|track)", t):
        return spotify.media_key("next")
    if re.fullmatch(r"(?:previous|last|go back)(?: song| track)?|play (?:the )?previous (?:song|track)", t):
        return spotify.media_key("previous")

    # play X (on spotify / on youtube). Without a name, DEFAULT_MUSIC_APP decides.
    if m := re.match(r"(?:play|put on)\s+(.+?)(?:\s+(?:on|in|from|using)?\s*(youtube|spotify))?$", t):
        query, where = m.group(1), (m.group(2) or config.DEFAULT_MUSIC_APP)
        generic = re.fullmatch(r"(?:some |a )?(?:music|songs?|something)", query)
        if where == "spotify" and generic:
            return spotify.resume_spotify()  # "play music on Spotify": continue your music
        if not personal and not generic:
            return spotify.play_spotify(query) if where == "spotify" else web.play_youtube(query)

    # search / google X  ("search for cats", "google cats", "search cats on google")
    if (m := re.match(r"(?:search(?:\s+google)?(?:\s+for)?|google|look up)\s+(.+?)(?:\s+on\s+google)?$", t)) \
            and not personal:
        return web.google_search(m.group(1))

    # open / launch / start X
    if m := re.match(r"(?:open|launch|start|run)\s+(?:the\s+|my\s+)?(.+?)(?:\s+app)?$", t):
        target = m.group(1)
        if apps.knows_app(target):
            return apps.open_app(target)
        if "." in target and not target.startswith("www."):
            # "open notes.md" / "open report.pdf": a file with that exact name wins over a website
            hits = files.search(target, "file")
            if hits and Path(hits[0]).name.lower() == target.replace(" ", ""):
                return files.open_file(target)
        if target in web.SITES or "." in target:
            return web.open_website(target)
        return None

    # Volume
    if m := re.search(r"(?:set\s+)?(?:the\s+)?volume\s+(?:to\s+)?(\d{1,3})", t):
        return system.set_volume(int(m.group(1)))
    if re.search(r"\bunmute\b", t):
        return system.adjust_volume("unmute")
    if re.search(r"\bmute\b", t):
        return system.adjust_volume("mute")
    if re.search(r"volume\s+up|turn\s+(?:it\s+|the\s+volume\s+)?up|louder|too\s+(?:quiet|soft)|can'?t\s+hear", t):
        return system.adjust_volume("up")
    if re.search(r"volume\s+down|turn\s+(?:it\s+|the\s+volume\s+)?down|quieter|softer|too\s+loud", t):
        return system.adjust_volume("down")

    if re.search(r"\bbattery\b", t):
        return system.battery_status()
    if re.search(r"\bweather\b", t):
        m = re.search(r"\b(?:in|at|for)\s+(.+?)(?:\s+(?:today|now|right now))?$", t)
        return weather.get_weather(m.group(1) if m else "")
    if re.search(r"\bscreenshot\b|screen\s*shot", t):
        return system.take_screenshot()
    if re.search(r"\block\s+(?:the\s+|my\s+)?(?:pc|computer|laptop|screen)\b", t):
        return system.lock_pc()

    if re.search(r"\bwhat(?:'s| is)? the time\b|\bwhat time is it\b|\btell me the time\b|^time$", t):
        return system.tell_time()
    if re.search(r"\bwhat(?:'s| is)? (?:the |today's )?date\b|\bwhat day is (?:it|today)\b|^date$", t):
        return system.tell_date()

    if re.fullmatch(r"(hi|hello|hey|good (morning|afternoon|evening))( there)?", t) or t == "":
        return f"Hello, {config.USER_TITLE}. What can I do for you?"

    return None


def think(text: str) -> str:
    """Keyword-only mode: always reply, even when the command isn't recognised."""
    return match(text) or "Sorry, I don't know how to do that yet."
