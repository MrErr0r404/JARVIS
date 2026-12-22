"""AI brain (Phase 6).

Interface (same as the keyword brain, so main.py doesn't care which one runs):
    think(text: str) -> str    # does the action(s), returns what JARVIS should say

Claude gets a list of "tools" (our skills). From what you said, it decides which
tool to call and with what arguments, the SDK's tool runner calls our Python
function, and Claude turns the result into a short spoken reply.

If there's no API key, no internet, or the API fails, it falls back to the
offline keyword brain automatically.
"""

import os

import anthropic
from anthropic import beta_tool

import config
from brain import keywords
from brain import tools
from skills import memory

SYSTEM_PROMPT = f"""You are {config.ASSISTANT_NAME}, a witty, loyal British AI assistant running on \
the user's Windows PC, like Tony Stark's JARVIS. Address the user as "{config.USER_TITLE}".

Use the tools to carry out requests on the PC. You may call several tools for one request.
For questions you can answer yourself, just answer.

Everything you write is read aloud by a text-to-speech voice, so:
- Reply in one or two short sentences.
- No markdown, lists, emojis, URLs or code.
- If a tool reports it couldn't do something, say so honestly."""


# Same tools as the local brain (brain/tools.py), wrapped for the Claude SDK
TOOLS = [beta_tool(fn) for fn in tools.TOOLS]

# ---- Conversation memory (plain text only, so old turns can be trimmed safely) ----
_history: list[dict] = []
_client = None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    return _client


def _remember(role: str, text: str) -> None:
    _history.append({"role": role, "content": text})
    del _history[:-config.MEMORY_TURNS * 2]  # keep only the most recent exchanges


def _ask_claude(text: str) -> str:
    runner = _get_client().beta.messages.tool_runner(
        model=config.AI_MODEL,
        max_tokens=16000,
        system="\n\n".join(filter(None, [SYSTEM_PROMPT, memory.facts_for_prompt()])),
        tools=TOOLS,
        messages=_history + [{"role": "user", "content": text}],
        output_config={"effort": config.AI_EFFORT},
        # If Claude declines for safety reasons, the API retries on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        max_iterations=6,
    )
    final = runner.until_done()

    if final.stop_reason == "refusal":
        reply = f"I'm afraid I can't help with that one, {config.USER_TITLE}."
    else:
        reply = " ".join(b.text for b in final.content if b.type == "text").strip() or "Done."

    _remember("user", text)
    _remember("assistant", reply)
    return reply


_warned = False


def _fallback(text: str, why: str) -> str:
    global _warned
    if not _warned:
        print(f"[brain] {why} Using the offline keyword brain.")
        _warned = True
    return keywords.think(text)


def think(text: str) -> str:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return _fallback(text, "No ANTHROPIC_API_KEY set.")

    try:
        return _ask_claude(text)
    except anthropic.AuthenticationError:
        return _fallback(text, "The API key was rejected. Check ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        return keywords.think(text)  # busy for a moment: answer offline this time
    except anthropic.APIConnectionError:
        print("[brain] Can't reach the AI (internet?). Answering offline.")
        return keywords.think(text)
    except anthropic.APIStatusError as error:
        print(f"[brain] AI error {error.status_code}: {error.message}")
        return keywords.think(text)


if __name__ == "__main__":
    # Type commands instead of speaking them:  python -m brain.ai
    print("Type a command (empty line to quit).")
    while line := input("You: ").strip():
        print("JARVIS:", think(line))
