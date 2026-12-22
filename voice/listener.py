"""JARVIS's ears.

Interface (the only thing other modules need to know):
    listen(wait_seconds=None) -> str     # what you said, or "" if nothing was understood

How it works:
    1. A speech detector (Silero VAD, runs offline) checks every 30 ms whether the
       sound is a human voice. Unlike a loudness check, music, fans and clicks
       don't count as speech, so it doesn't drift out of tune when music is playing.
    2. Recording starts when you start talking (keeping 0.4 s from just before,
       so the first word isn't clipped) and stops after a short silence.
    3. Whisper (offline, on your GPU) turns it into text. Google is the backup.

Uses `sounddevice` for the mic (PyAudio has no ready-made build for Python 3.14).
"""

import time
from collections import deque

import numpy as np
import sounddevice as sd
import speech_recognition as sr
from openwakeword.vad import VAD

import config

SAMPLE_RATE = 16000          # 16 kHz mono is what speech recognizers expect
CHUNK = 480                  # 30 ms pieces: the size the speech detector works with
CHUNK_SECONDS = CHUNK / SAMPLE_RATE
PRE_ROLL_CHUNKS = 14         # keep ~0.4 s from just before you start talking
START_CHUNKS = 3             # ~90 ms of voice in a row = you started talking
SPEECH_PROB = 0.5            # detector's confidence that a chunk is a voice
STILL_SPEECH_PROB = 0.3      # lower bar while already recording (soft word endings)

_recognizer = sr.Recognizer()
_vad = None


def _get_vad() -> VAD:
    global _vad
    if _vad is None:
        _vad = VAD()
    return _vad


def _reset_vad() -> None:
    vad = _get_vad()
    vad._h = np.zeros_like(vad._h)  # the detector has memory; clear it for each phrase
    vad._c = np.zeros_like(vad._c)


def calibrate() -> None:
    """Load the speech detector and speech-to-text model at startup (so the first command is fast)."""
    _get_vad()
    if config.SPEECH_ENGINE == "whisper":
        try:
            from voice import whisper_stt
            whisper_stt.load()
        except Exception as error:
            print(f"[listener] Whisper unavailable ({error}); using Google")


def _record_phrase(wait_seconds: float) -> np.ndarray | None:
    """Record one spoken phrase as 16-bit audio, or None if you stayed silent."""
    vad = _get_vad()
    _reset_vad()
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                        blocksize=CHUNK, device=config.MIC_DEVICE) as stream:
        print("Listening...")
        frames: list[np.ndarray] = []
        pre_roll = deque(maxlen=PRE_ROLL_CHUNKS)
        voiced_in_a_row = 0
        started = False
        quiet = 0.0
        waited = 0.0
        recorded = 0.0

        while True:
            chunk = stream.read(CHUNK)[0][:, 0].copy()
            prob = vad.predict(chunk, frame_size=CHUNK)

            if not started:
                waited += CHUNK_SECONDS
                pre_roll.append(chunk)
                voiced_in_a_row = voiced_in_a_row + 1 if prob >= SPEECH_PROB else 0
                if voiced_in_a_row >= START_CHUNKS:
                    started = True
                    frames.extend(pre_roll)
                elif waited >= wait_seconds:
                    return None
                continue

            frames.append(chunk)
            recorded += CHUNK_SECONDS
            quiet = 0.0 if prob >= STILL_SPEECH_PROB else quiet + CHUNK_SECONDS
            if quiet >= config.SILENCE_TO_STOP or recorded >= config.MAX_PHRASE_SECONDS:
                break

    return np.concatenate(frames)


def _to_text(audio: np.ndarray) -> str | None:
    """Text for the audio; '' if there were no words; None if recognition is unavailable."""
    if config.SPEECH_ENGINE == "whisper":
        try:
            from voice import whisper_stt
            return whisper_stt.transcribe(audio)
        except Exception as error:
            print(f"[listener] Whisper failed ({error}); trying Google")
    try:
        return _recognizer.recognize_google(sr.AudioData(audio.tobytes(), SAMPLE_RATE, 2),
                                            language=config.LANGUAGE)
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as error:
        print(f"[listener] Speech service unreachable (check internet): {error}")
        return None


def listen(wait_seconds: float | None = None) -> str:
    """Listen for one command and return it as text ("" if nothing understood).

    wait_seconds: how long to wait for you to start talking (default from config).
    """
    deadline = time.monotonic() + (wait_seconds or config.WAIT_FOR_SPEECH_SECONDS)
    while (remaining := deadline - time.monotonic()) > 0:
        audio = _record_phrase(remaining)
        if audio is None:
            return ""  # you stayed silent the whole time

        print("Recognizing...")
        text = _to_text(audio)
        if text is None:
            return ""
        if not text:
            # A sound with no words (a cough, a click): keep listening for the rest of the time
            print("   (no words in that sound, still listening)")
            continue

        print(f"You: {text}")
        return text
    return ""


def list_mics() -> None:
    """Show input devices (put a number in config.MIC_DEVICE to pick one)."""
    for index, device in enumerate(sd.query_devices()):
        if device["max_input_channels"] > 0:
            print(f"{index}: {device['name']}")


if __name__ == "__main__":
    # Run this file directly to test it:  python -m voice.listener
    print("Microphones on this PC:")
    list_mics()
    calibrate()
    print("\nSay something after 'Listening...' (3 tries).\n")
    for attempt in range(3):
        heard = listen()
        print(f"  -> heard: {heard!r}\n" if heard else "  -> didn't catch anything\n")
