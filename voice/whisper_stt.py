"""Offline speech-to-text with Whisper (faster-whisper), on the GPU when possible.

Interface:
    transcribe(audio_int16: numpy array at 16 kHz) -> str

Why: Google's free recognizer misheard names and commands ("open Cloud" for Claude,
"spoiler Explorer" for "minimise File Explorer") and ignored short words like "yes".
Whisper is given a hint list of the words JARVIS expects (apps, contacts, commands),
which makes it far more likely to pick the right spelling.
"""

import json
import os
import re
import sys
from pathlib import Path

import numpy as np

import config

PROJECT = Path(__file__).resolve().parent.parent

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # harmless Windows-only warning

# NVIDIA's CUDA libraries were installed with pip; tell Windows where their DLLs are
_nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
for _bin in _nvidia.glob("*/bin"):
    os.add_dll_directory(str(_bin))
    os.environ["PATH"] = str(_bin) + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel  # noqa: E402  (needs the DLL paths above)

# Things Whisper sometimes "hears" in silence or noise
HALLUCINATIONS = {"thank you", "thanks for watching", "you", "bye", "thank you for watching",
                  "subtitles by the amara.org community", ".", ""}

_model = None


def _hint() -> str:
    """Words JARVIS expects, so Whisper spells them right."""
    words = ["Hey Jarvis", "YouTube", "Spotify", "WhatsApp", "Chrome", "VS Code", "File Explorer",
             "Notepad", "Claude", "minimise", "maximise", "volume", "screenshot", "yes please",
             "no thank you", "send a message to"]
    try:
        contacts = json.loads((PROJECT / "memory" / "contacts.json").read_text(encoding="utf-8"))
        words += [name.title() for name in contacts if not name.startswith("_")]
    except (OSError, json.JSONDecodeError):
        pass
    return "Commands for Jarvis, a voice assistant: " + ", ".join(words) + "."


def load() -> None:
    """Load the model (first time: downloads it into models/). GPU if available, else CPU."""
    global _model
    if _model is not None:
        return
    root = str(PROJECT / "models")
    try:
        _model = WhisperModel(config.WHISPER_MODEL, device="cuda", compute_type="int8_float16",
                              download_root=root)
        print(f"[whisper] {config.WHISPER_MODEL} on GPU")
    except Exception as error:
        print(f"[whisper] GPU not available ({error}); using CPU")
        _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8", download_root=root)


def transcribe(audio: np.ndarray, hint: bool = True) -> str:
    """Turn 16 kHz int16 audio into text ('' if no real words).

    hint=False for the wake-word double-check, so the hint list (which mentions
    "Hey Jarvis") can't nudge Whisper into hearing "Jarvis" in random noise.
    """
    load()
    samples = audio.astype(np.float32) / 32768.0
    segments, _info = _model.transcribe(
        samples, language="en", beam_size=5, initial_prompt=_hint() if hint else None,
        condition_on_previous_text=False, without_timestamps=True, vad_filter=False,
    )
    parts = [s.text for s in segments if s.no_speech_prob < 0.6]
    text = " ".join(" ".join(parts).split()).strip()
    if re.sub(r"[^\w\s.]", "", text.lower()).strip(" .") in HALLUCINATIONS:
        return ""
    return text
