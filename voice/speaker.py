"""JARVIS's mouth.

Interface (the only thing other modules need to know):
    speak(text: str) -> None

Main voice: a realistic British neural voice (Microsoft Edge's free voices, via edge-tts).
It needs internet. If that fails, JARVIS speaks with the offline Windows voice instead.
Short phrases ("Yes, sir?") are cached on disk so they play instantly next time.
"""

import asyncio
import hashlib
import tempfile
import time
from pathlib import Path

import edge_tts
import numpy as np
import pyttsx3
import sounddevice
import soundfile
from scipy.signal import resample_poly

import config

CACHE_DIR = Path(tempfile.gettempdir()) / "jarvis_voice_cache"
CACHE_MAX_CHARS = 60  # only cache short, repeated phrases

_engine = None
_neural_failed_logged = False


# ---------- Neural voice ----------

_stream = None  # one speaker connection, opened once and kept open (opening costs ~1 s)


def _get_stream():
    """Open the default Windows speaker output once. (DirectSound looked faster, but played
    silence on this PC, so this uses the default output that's proven to make sound.)"""
    global _stream
    if _stream is None:
        rate = int(sounddevice.query_devices(kind="output")["default_samplerate"])
        _stream = sounddevice.OutputStream(samplerate=rate, channels=1, dtype="float32")
        _stream.start()
    return _stream


def _play_mp3(path: Path) -> None:
    """Decode the mp3 and play it through the speakers; blocks until it finishes."""
    audio, rate = soundfile.read(str(path), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    # Cut the silence Microsoft adds before and after the speech (about 0.9 s in total)
    loud = np.flatnonzero(np.abs(audio) > 0.01)
    if loud.size:
        audio = audio[max(loud[0] - int(0.03 * rate), 0): loud[-1] + int(0.1 * rate)]

    stream = _get_stream()
    device_rate = int(stream.samplerate)
    if device_rate != rate:
        audio = resample_poly(audio, device_rate, rate)
    audio = (audio * config.SPEECH_VOLUME).astype(np.float32)

    duration = len(audio) / device_rate
    start = time.monotonic()
    stream.write(audio.reshape(-1, 1))
    # write() returns once the audio is queued; wait for the queued part to finish playing
    time.sleep(max(0.0, duration - (time.monotonic() - start)) + stream.latency + 0.05)


async def _synthesize(text: str, path: Path) -> None:
    await edge_tts.Communicate(text, config.NEURAL_VOICE, rate=config.NEURAL_RATE).save(str(path))


def _speak_neural(text: str) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    key = hashlib.sha1(f"{config.NEURAL_VOICE}|{config.NEURAL_RATE}|{text}".encode()).hexdigest()
    cached = CACHE_DIR / f"{key}.mp3"
    if len(text) <= CACHE_MAX_CHARS and cached.exists():
        _play_mp3(cached)
        return
    path = cached if len(text) <= CACHE_MAX_CHARS else CACHE_DIR / "latest.mp3"
    asyncio.run(_synthesize(text, path))
    _play_mp3(path)


# ---------- Offline backup voice ----------

def _pick_voice(engine):
    """Return the id of the first installed voice matching PREFERRED_VOICES."""
    voices = engine.getProperty("voices")
    for wanted in config.PREFERRED_VOICES:
        for voice in voices:
            if wanted.lower() in voice.name.lower():
                return voice.id
    return voices[0].id if voices else None


def _get_engine():
    """Create the offline speech engine once and reuse it."""
    global _engine
    if _engine is None:
        _engine = pyttsx3.init()
        voice_id = _pick_voice(_engine)
        if voice_id:
            _engine.setProperty("voice", voice_id)
        _engine.setProperty("rate", config.SPEECH_RATE)
        _engine.setProperty("volume", config.SPEECH_VOLUME)
    return _engine


def _speak_offline(text: str) -> None:
    engine = _get_engine()
    engine.say(text)
    engine.runAndWait()


# ---------- Public ----------

def speak(text: str) -> None:
    """Print the text and say it out loud. Blocks until speaking finishes."""
    global _neural_failed_logged
    if not text:
        return
    print(f"{config.ASSISTANT_NAME}: {text}")
    try:
        if not config.USE_NEURAL_VOICE:
            raise RuntimeError("neural voice turned off in config")
        _speak_neural(text)
    except Exception as error:  # no internet, service down, playback problem...
        if not _neural_failed_logged:
            print(f"[speaker] Neural voice unavailable ({error}). Using the offline voice.")
            _neural_failed_logged = True
        _speak_offline(text)
    # The speakers keep playing for a moment after playback ends. Pausing here
    # stops the mic from picking up the end of JARVIS's own sentence as your reply.
    time.sleep(config.AFTER_SPEAKING_PAUSE)


def list_voices() -> None:
    """Show the offline voices installed on this PC."""
    for voice in _get_engine().getProperty("voices"):
        print(f"- {voice.name}")


if __name__ == "__main__":
    # Hear the British female voices:  python -m voice.speaker
    for name in ["en-GB-SoniaNeural", "en-GB-LibbyNeural"]:
        config.NEURAL_VOICE = name
        speak(f"Hello {config.USER_TITLE}, I'm {name.split('-')[2].replace('Neural', '')}. "
              f"All systems are online and ready.")
    config.NEURAL_VOICE = "en-GB-SoniaNeural"
