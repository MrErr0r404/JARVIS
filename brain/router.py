"""Picks which brain answers, based on config.BRAIN.

    "local"    -> brain/local_ai.py  (Ollama on this PC, free)
    "claude"   -> brain/ai.py        (Claude API, needs ANTHROPIC_API_KEY)
    "keywords" -> brain/keywords.py  (offline patterns only)

Every brain falls back to keywords on its own if it can't run.
"""

import config


def think(text: str) -> str:
    # Clear, known commands run instantly and exactly as said, whatever the brain.
    if config.BRAIN in ("local", "claude"):
        from brain.keywords import match
        reply = match(text)
        if reply is not None:
            return reply

    if config.BRAIN == "local":
        from brain.local_ai import think as local_think
        return local_think(text)
    if config.BRAIN == "claude":
        from brain.ai import think as claude_think
        return claude_think(text)
    from brain.keywords import think as keyword_think
    return keyword_think(text)
