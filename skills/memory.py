"""Long-term memory: facts you ask JARVIS to remember, kept across restarts.

Stored in memory/memory.json (private, ignored by Git):  {"facts": ["...", "..."]}
The AI brains see these facts in every conversation, so JARVIS can use them.
"""

import json
import re
from pathlib import Path

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory" / "memory.json"
MAX_FACTS = 50  # keep the AI's prompt small


def _load() -> list[str]:
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8")).get("facts", [])
    except (OSError, json.JSONDecodeError):
        return []


def _save(facts: list[str]) -> None:
    MEMORY_FILE.parent.mkdir(exist_ok=True)
    MEMORY_FILE.write_text(json.dumps({"facts": facts[-MAX_FACTS:]}, indent=2), encoding="utf-8")


def remember(fact: str) -> str:
    """Save a fact in the user's own words, e.g. 'My exam is on Friday'."""
    fact = fact.strip(" .")
    if not fact:
        return "What should I remember?"
    fact = fact[0].upper() + fact[1:]
    facts = _load()
    if fact.lower() not in (f.lower() for f in facts):
        facts.append(fact)
        _save(facts)
    return "Got it. I'll remember that."


def recall() -> str:
    """Say everything remembered."""
    facts = _load()
    if not facts:
        return "I don't have anything saved yet. Say remember, followed by what to keep."
    if len(facts) == 1:
        return f"I remember one thing: {facts[0]}."
    return f"I remember {len(facts)} things. " + ". ".join(facts) + "."


def forget(topic: str) -> str:
    """Forget facts mentioning the topic, or everything."""
    topic = topic.strip(" .").lower()
    facts = _load()
    if topic in ("everything", "all", "all of it", "it all"):
        _save([])
        return f"Done. I've forgotten all {len(facts)} things." if facts else "There was nothing to forget."
    words = [w for w in re.findall(r"[a-z0-9']+", topic) if w not in {"that", "the", "my", "about", "a"}]
    keep = [f for f in facts if not (words and all(w in f.lower() for w in words))]
    removed = len(facts) - len(keep)
    if not removed:
        return f"I don't have anything saved about {topic}."
    _save(keep)
    return f"Forgotten. I removed {removed} thing{'s' if removed > 1 else ''} about {topic}."


def facts_for_prompt() -> str:
    """The facts as a block of text for the AI's instructions ('' if none)."""
    facts = _load()
    if not facts:
        return ""
    return ("FACTS ABOUT THE USER (they told you these; in their words, so 'my' means the user's).\n"
            "Use them to answer personal questions and to fill in requests like "
            "'my favourite singer':\n" + "\n".join(f"- {f}" for f in facts))
