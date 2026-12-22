"""Local AI brain (Phase 6, free version).

Interface (same as the other brains):
    think(text: str) -> str

Runs a small AI model on your own PC through Ollama: free, private, works offline.
The model gets our skills as tools (brain/tools.py), decides which to call, and we run them.
If Ollama isn't running, it falls back to the keyword brain.
"""

import json
import re
import threading

import ollama

import config
from brain import keywords
from brain.tools import TOOLS
from skills import memory

SYSTEM_PROMPT = f"""You are {config.ASSISTANT_NAME}, a witty, loyal British AI assistant on the \
user's Windows PC, like Tony Stark's JARVIS. Address the user as "{config.USER_TITLE}".

When the user asks you to do something on the PC, call the matching tool.
Websites like YouTube or Gmail use open_website; installed programs use open_app.
For general knowledge questions (history, sport, science), answer directly from what you know.

Rules:
- To DO anything (volume, screenshot, lock, weather, messages, opening things) you MUST call
  the tool. Never say you did something unless a tool result in this conversation says so.
- If no tool does exactly what was asked, say you can't do that yet. Never use a different
  tool as a stand-in (for example, locking is not shutting down).
- Messages: pass the user's words exactly. Do not add, polish or translate anything.
- Your reply is read aloud: one or two short sentences, no markdown, lists, emojis, links or images."""

TOOL_MAP = {fn.__name__: fn for fn in TOOLS}

_history: list[dict] = []  # plain-text memory of recent exchanges
_client = ollama.Client(host=config.OLLAMA_HOST)


def _remember(role: str, text: str) -> None:
    _history.append({"role": role, "content": text})
    del _history[:-config.MEMORY_TURNS * 2]


def _run_tool(name: str, args: dict) -> str:
    fn = TOOL_MAP.get(name)
    if fn is None:
        return f"There is no tool called {name}."
    try:
        return fn(**args)
    except Exception as error:  # bad arguments from the model, or a skill failed
        return f"The {name} tool failed: {error}"


# A command to the PC ("close chrome", "maximize spotify", "turn off wifi")...
COMMAND = re.compile(r"^\s*(?:(?:hey |ok )?jarvis,?\s+)?(?:please\s+|can you\s+|could you\s+)?"
                     r"(?:open|close|quit|exit|launch|start|stop|run|play|pause|minimi[sz]e|maximi[sz]e|"
                     r"restore|switch|show|hide|turn|set|increase|decrease|mute|unmute|send|message|"
                     r"text|call|delete|remove|move|copy|create|make|shut|restart|lock|take|change|"
                     r"enable|disable|connect|disconnect|install|uninstall|empty|rename|save)\b", re.I)
# ...answered with a claim that it happened ("Chrome has been maximized", "Done!")
CLAIM = re.compile(r"\b(?:has been|have been|is now|are now|i(?:'ve| have)|done|opened|closed|"
                   r"maximi[sz]ed|minimi[sz]ed|launched|started|stopped|turned|set|sent|deleted|"
                   r"locked|playing|paused|muted|switched|restarted|shut)\b", re.I)


# Tool results that mean "it didn't work" (every skill words its failures like this)
FAILED = re.compile(r"\s*(?:I can't|I can |I couldn't|I don't|Sorry|There is no tool|The \w+ tool failed|"
                    r"What should|Which city|I opened .* but couldn't)", re.I)


def _parse_written_call(content: str) -> tuple[str, dict] | None:
    """Spot a tool call the model typed out as text, e.g.
    'control_window {"action": "minimize", "app": "spotify"}' or {"name": ..., "arguments": {...}}."""
    text = content.strip().strip("`").strip()
    m = re.fullmatch(r"(\w+)\s*(\{.*\})", text, flags=re.S)
    try:
        if m and m.group(1) in TOOL_MAP:
            return m.group(1), json.loads(m.group(2))
        data = json.loads(text)
        if isinstance(data, dict) and data.get("name") in TOOL_MAP:
            return data["name"], data.get("arguments") or data.get("parameters") or {}
    except (json.JSONDecodeError, TypeError):
        pass
    return None


def _garbled(reply: str) -> bool:
    """Replies that would sound broken out loud: Chinese characters (the model is Chinese-trained),
    or tool-call fragments like 'control_window action: restore'."""
    return bool(re.search(r"[぀-ヿ一-鿿]", reply)
                or re.search(r"\w+_(?:window|volume|app|youtube|spotify|website|search|whatsapp|"
                             r"fact|pc|screenshot|status|date|time|desktop|control)\b", reply)
                or re.search(r"[{}]", reply))


def _claims_action(user_text: str, reply: str) -> bool:
    """True if the AI says it did something on the PC without calling any tool.
    (The small model sometimes does this instead of admitting it has no such skill.)"""
    return bool(COMMAND.search(user_text) and CLAIM.search(reply))


def _ask_local(text: str) -> str:
    system_prompt = "\n\n".join(filter(None, [SYSTEM_PROMPT, memory.facts_for_prompt()]))
    messages = [{"role": "system", "content": system_prompt}, *_history,
                {"role": "user", "content": text}]

    reply = ""
    used_tool = False
    failures = []  # tool results saying something couldn't be done
    for _ in range(5):  # at most 5 rounds of tool calls per command
        response = _client.chat(model=config.LOCAL_MODEL, messages=messages, tools=TOOLS,
                                keep_alive="30m",           # keep the model loaded between commands
                                options={"num_predict": 300})  # cap reply length so it can't ramble
        message = response.message
        calls = [(c.function.name, dict(c.function.arguments or {})) for c in message.tool_calls or []]
        if not calls:
            # Small models sometimes WRITE the tool call as text instead of making it
            if written := _parse_written_call(message.content or ""):
                calls = [written]
                message = {"role": "assistant", "content": "", "tool_calls": [
                    {"function": {"name": written[0], "arguments": written[1]}}]}
        messages.append(message)
        if not calls:
            reply = message.content or ""
            break
        used_tool = True
        for name, args in calls:
            print(f"   [tool] {name}({args})")
            result = _run_tool(name, args)
            if FAILED.match(result):
                failures.append(result)
            messages.append({"role": "tool", "content": result, "tool_name": name})

    reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip() or "Done."
    if failures:
        # Say what really happened, never the AI's version ("Chrome has been closed")
        reply = " ".join(failures)
    elif not used_tool and _claims_action(text, reply):
        print(f"   [guard] AI claimed an action without doing it: {reply!r}")
        reply = f"Sorry {config.USER_TITLE}, I can't do that yet."
    elif _garbled(reply):
        print(f"   [guard] garbled AI reply: {reply!r}")
        reply = f"Sorry {config.USER_TITLE}, I didn't quite get that. Could you say it another way?"
    _remember("user", text)
    _remember("assistant", reply)
    return reply


def warm_up() -> None:
    """Load the model into GPU memory in the background, so the first command is fast."""
    def _load():
        try:
            _client.chat(model=config.LOCAL_MODEL, messages=[], keep_alive="30m")
        except Exception:
            pass  # think() reports problems when it's actually used

    threading.Thread(target=_load, daemon=True).start()


def think(text: str) -> str:
    try:
        return _ask_local(text)
    except (ConnectionError, ollama.ResponseError) as error:
        print(f"[brain] Ollama unavailable ({error}). Using the offline keyword brain.")
        return keywords.think(text)


if __name__ == "__main__":
    # Type commands instead of speaking them:  python -m brain.local_ai
    print("Type a command (empty line to quit).")
    while line := input("You: ").strip():
        print("JARVIS:", think(line))
