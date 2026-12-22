"""WhatsApp skill: send a message through WhatsApp Desktop, ONLY after you say "yes".

Flow:
    1. prepare_whatsapp("mom", "I'll be late")  -> looks up the number, stores it as pending
    2. JARVIS asks: "Send 'I'll be late' to Mom? Say yes or no."
    3. Your next words go to resolve_pending(): "yes" sends it, anything else cancels.

Contacts live in memory/contacts.json:  {"mom": "919876543210", ...}
(country code + number, digits only, no "+" or spaces)
"""

import difflib
import json
import os
import re
import time
import urllib.parse
from pathlib import Path

import pyautogui

import config

CONTACTS_FILE = Path(__file__).resolve().parent.parent / "memory" / "contacts.json"
YES_WORDS = {"yes", "yeah", "yep", "yup", "ya", "yah", "yas", "s", "sure", "send", "ok", "okay",
             "confirm", "correct", "absolutely", "definitely", "haan", "han", "ha"}
YES_PHRASES = ("go ahead", "do it", "send it")
NO_WORDS = {"no", "nope", "nah", "don't", "dont", "cancel", "stop", "wait", "nahi", "na", "never"}
MAX_TRIES = 2  # ask twice; if JARVIS still can't hear yes or no, it cancels

_pending: dict | None = None  # {"name", "phone", "message", "tries"} waiting for your yes/no


def load_contacts() -> dict[str, str]:
    """Read contacts fresh each time, so edits to the file apply without restarting."""
    try:
        data = json.loads(CONTACTS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {name.lower().strip(): str(phone) for name, phone in data.items()
            if not name.startswith("_")}


def find_contact(name: str) -> tuple[str, str] | None:
    """Exact name first, then the closest spelling (speech recognition isn't perfect)."""
    contacts = load_contacts()
    key = name.lower().strip()
    if key in contacts:
        return key, contacts[key]
    # Loose on purpose ("lavesh" -> lovish): JARVIS always says the matched name
    # in the yes/no question, so a wrong guess gets caught before anything is sent.
    close = difflib.get_close_matches(key, contacts, n=1, cutoff=0.6)
    return (close[0], contacts[close[0]]) if close else None


def prepare_whatsapp(contact: str, message: str) -> str:
    """Get a message ready. Nothing is sent until the user confirms."""
    global _pending
    found = find_contact(contact)
    if found is None:
        return (f"I don't have a number saved for {contact}. "
                f"Add them to the contacts file first.")
    name, phone = found
    digits = "".join(ch for ch in phone if ch.isdigit())
    _pending = {"name": name, "phone": digits, "message": message, "tries": 0}
    return confirmation_question()


def has_pending() -> bool:
    return _pending is not None


def confirmation_question() -> str:
    # Google's free recognizer often ignores a lone "yes" or "no", so ask for a short phrase.
    return (f"Send '{_pending['message']}' to {_pending['name'].title()}? "
            f"Say yes please, or no thank you.")


def classify(answer: str) -> str:
    """'yes', 'no' or 'unclear'. Any 'no' word wins, so "no, don't send" never sends."""
    words = set(re.findall(r"[a-z']+", answer.lower()))
    if words & NO_WORDS:
        return "no"
    if words & YES_WORDS or any(phrase in answer.lower() for phrase in YES_PHRASES):
        return "yes"
    return "unclear"


def resolve_pending(answer: str) -> str:
    """Handle the user's reply to the confirmation question ("" = nothing was heard)."""
    global _pending
    decision = classify(answer)
    print(f"   [whatsapp] answer heard: {answer!r} -> {decision}")
    if decision == "unclear":
        _pending["tries"] += 1
        if _pending["tries"] < MAX_TRIES:
            return "Sorry, I didn't catch that. Say yes please, or no thank you."
        decision = "no"  # still unclear: never send without a clear yes

    pending, _pending = _pending, None
    if decision == "yes":
        return _send(pending)
    return f"Okay {config.USER_TITLE}, I won't send it."


def _send(pending: dict) -> str:
    link = (f"whatsapp://send?phone={pending['phone']}"
            f"&text={urllib.parse.quote(pending['message'])}")
    try:
        os.startfile(link)  # opens WhatsApp Desktop on that chat with the text typed in
    except OSError as error:
        print(f"   [whatsapp] couldn't open the link: {error}")
        return "I couldn't open WhatsApp. Is WhatsApp Desktop installed?"
    print(f"   [whatsapp] opened chat, waiting {config.WHATSAPP_WAIT_SECONDS}s before pressing Enter")
    time.sleep(config.WHATSAPP_WAIT_SECONDS)  # give WhatsApp time to open the chat
    print(f"   [whatsapp] window in front: {pyautogui.getActiveWindowTitle()!r}")
    pyautogui.press("enter")
    return f"Message sent to {pending['name'].title()}."
