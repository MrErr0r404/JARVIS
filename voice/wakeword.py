"""Wake word: JARVIS waits quietly until you say "Hey Jarvis".

Interface:
    wait_for_wake_word(stop=None, paused=None) -> bool   # True once "Hey Jarvis" is heard

Two stages, both offline:
    1. openWakeWord's "hey_jarvis" model checks the mic every 80 ms.
       A score of WAKE_WORD_THRESHOLD or more wakes JARVIS straight away.
    2. Second chance: a near miss (score between WAKE_NEAR_MISS and the threshold), which
       happens with some accents or with music in the background, gets the last 2 seconds
       of audio checked by Whisper. If Whisper hears "Jarvis", JARVIS wakes up.
       Look-alikes such as "hey Travis" are still rejected, because Whisper reads the words.
"""

import re
from collections import deque

import numpy as np
import sounddevice as sd
from openwakeword.model import Model

import config

SAMPLE_RATE = 16000
FRAME = 1280                 # 80 ms of audio: the chunk size the model expects
BUFFER_FRAMES = 25           # last 2 s of audio, for the second-chance check
CHECK_DELAY_FRAMES = 5       # wait 0.4 s after a near miss so the whole word is in the buffer
JARVIS_WORD = re.compile(r"\b(?:jarvis|jervis|jarvi|jarves|jaarvis|javis|charvis)\b", re.I)

_model = None


def _get_model() -> Model:
    global _model
    if _model is None:
        _model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    return _model


def score(frame: np.ndarray) -> float:
    """How sure the model is (0 to 1) that the latest audio ends with "Hey Jarvis"."""
    return float(_get_model().predict(frame)["hey_jarvis"])


def _whisper_heard_jarvis(audio: np.ndarray) -> bool:
    if config.SPEECH_ENGINE != "whisper":
        return False
    try:
        from voice import whisper_stt
        text = whisper_stt.transcribe(audio, hint=False)
    except Exception as error:
        print(f"   [wake] second-chance check failed: {error}")
        return False
    print(f"   [wake] second chance heard: {text!r}")
    return bool(JARVIS_WORD.search(text))


def wait_for_wake_word(stop=None, paused=None) -> bool:
    """Listen continuously and return True as soon as "Hey Jarvis" is heard.

    stop / paused: optional threading.Events from the tray app. While `paused` is set the
    mic is ignored; when `stop` is set this returns False so JARVIS can shut down.
    """
    model = _get_model()
    model.reset()  # forget audio from before, so an old "Hey Jarvis" doesn't re-trigger
    print('Waiting for "Hey Jarvis"...')
    buffer = deque(maxlen=BUFFER_FRAMES)
    check_in = None   # frames until a pending second-chance check
    best_near = 0.0
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                        blocksize=FRAME, device=config.MIC_DEVICE) as stream:
        # Skip the first ~0.6 s: the speakers may still be echoing JARVIS's last sentence
        for _ in range(8):
            stream.read(FRAME)
        while True:
            frame = stream.read(FRAME)[0][:, 0].copy()
            if stop is not None and stop.is_set():
                return False
            if paused is not None and paused.is_set():
                model.reset()
                buffer.clear()
                check_in = None
                continue

            buffer.append(frame)
            s = score(frame)
            if s >= config.WAKE_WORD_THRESHOLD:
                model.reset()
                return True

            if s >= config.WAKE_NEAR_MISS:
                best_near = max(best_near, s)
                if check_in is None:
                    check_in = CHECK_DELAY_FRAMES
            if check_in is not None:
                check_in -= 1
                if check_in <= 0:
                    print(f"   [wake] near miss (score {best_near:.2f}), double-checking with Whisper")
                    heard = _whisper_heard_jarvis(np.concatenate(buffer))
                    check_in, best_near = None, 0.0
                    if heard:
                        model.reset()
                        return True


if __name__ == "__main__":
    # Test:  python -m voice.wakeword   (say "Hey Jarvis" a few times, Ctrl + C to stop)
    count = 0
    while True:
        wait_for_wake_word()
        count += 1
        print(f"  -> heard 'Hey Jarvis' ({count})")
