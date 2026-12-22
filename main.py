r"""JARVIS main loop.

ears (listen) -> brain (think) -> hands (skills) -> mouth (speak)
config.BRAIN picks the brain (local Ollama, Claude, or keywords); see brain/router.py.
Phase 8: JARVIS sleeps until "Hey Jarvis" (turn off with USE_WAKE_WORD in config.py).

Run:  .\.venv\Scripts\python.exe main.py
Stop: say "goodbye" (or "exit" / "stop jarvis"), or press Ctrl + C.
"""

import re

import config
from brain.router import think
from skills import whatsapp
from voice import ducking
from voice.listener import calibrate, listen
from voice.speaker import speak

EXIT_WORDS = ["goodbye", "good bye", "bye", "exit", "stop jarvis", "shut down jarvis", "goodbye jarvis"]


def handle(text: str) -> bool:
    """Respond to one command. Returns False when JARVIS should stop."""
    # Just "Hey Jarvis" while already talking: answer, but don't treat it as a command
    # (or as the yes/no answer to a WhatsApp question).
    if re.fullmatch(r"(?:hey|hi|ok|okay)?\s*jarvis[.!?]*", text.strip(), flags=re.I):
        speak(whatsapp.confirmation_question() if whatsapp.has_pending()
              else f"Yes, {config.USER_TITLE}?")
        return True

    # A WhatsApp message is waiting for yes/no: this reply is the answer, not a new command.
    if whatsapp.has_pending():
        speak(whatsapp.resolve_pending(text))
        return True

    # Only a goodbye on its own ("goodbye", "exit", "stop jarvis") ends JARVIS,
    # so "exit chrome" closes Chrome instead of JARVIS.
    lowered = re.sub(r"[^\w\s]", "", text.lower()).strip()
    lowered = re.sub(r"^(?:ok |okay |hey )?jarvis\s+|\s+jarvis$", "", lowered)
    if lowered in EXIT_WORDS or text.lower().strip(" .!") in EXIT_WORDS:
        speak(f"Goodbye, {config.USER_TITLE}.")
        return False

    try:
        reply = think(text)
    except Exception as error:  # a broken skill shouldn't crash JARVIS
        print(f"[error] {type(error).__name__}: {error}")
        reply = "Sorry, something went wrong doing that."

    # Always ask the confirmation ourselves, word for word, so the AI can't skip it
    # or claim the message was already sent.
    if whatsapp.has_pending():
        reply = whatsapp.confirmation_question()
    speak(reply)
    return True


def run(stop=None, paused=None, on_status=None) -> None:
    """Run JARVIS until "goodbye" (or until `stop` is set by the tray app).

    stop / paused: optional threading.Events. on_status: optional callback(text) that
    the tray app uses to show "Listening", "Thinking"... in its tooltip.
    """
    status = on_status or (lambda _text: None)
    if config.BRAIN == "local":
        from brain.local_ai import warm_up
        warm_up()  # loads the AI model while JARVIS says hello
    calibrate()  # measure room noise now, so your first command isn't clipped

    if not config.USE_WAKE_WORD:
        speak(f"{config.ASSISTANT_NAME} online. How can I help, {config.USER_TITLE}?")
        while True:
            text = listen()
            if text and not handle(text):
                return

    from voice.wakeword import wait_for_wake_word
    # (Don't say "Hey Jarvis" here: the mic would hear it and JARVIS would wake itself up.)
    speak(f"{config.ASSISTANT_NAME} online. Call me whenever you need me, {config.USER_TITLE}.")
    while True:
        status("Waiting for Hey Jarvis" if not (paused and paused.is_set()) else "Paused")
        if not wait_for_wake_word(stop, paused):
            return  # tray app asked JARVIS to quit
        status("Listening")
        ducking.duck()  # turn music down so JARVIS can hear you
        try:
            # "Hey Jarvis, open YouTube" in one breath: catch the command straight away.
            # Only if you paused does JARVIS say "Yes, sir?" and wait for it.
            text = listen(config.ONE_BREATH_SECONDS)
            if not text:
                speak(f"Yes, {config.USER_TITLE}?")
                text = listen()

            # Conversation: after each answer, keep listening briefly for a follow-up,
            # so you don't need "Hey Jarvis" again for "yes", "also open notepad", etc.
            while text or whatsapp.has_pending():
                if text:
                    status("Working")
                    if not handle(text):
                        return
                    status("Listening")
                else:
                    # Didn't hear the yes/no answer: ask again once, then cancel (never send).
                    speak(whatsapp.resolve_pending(""))
                wait = config.WAIT_FOR_SPEECH_SECONDS if whatsapp.has_pending() else config.FOLLOW_UP_SECONDS
                text = listen(wait)
        finally:
            ducking.unduck()  # music back to normal

        print("(going back to sleep)")


if __name__ == "__main__":
    from single_instance import already_running
    if already_running():
        print("JARVIS is already running (check the tray icon by the clock). Not starting a second one.")
        raise SystemExit(1)
    try:
        run()
    except KeyboardInterrupt:
        print("\nStopped with Ctrl + C.")
