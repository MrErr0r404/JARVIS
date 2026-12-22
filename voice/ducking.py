"""Turn other apps' sound down while JARVIS listens ("ducking"), then put it back.

Music playing next to the mic is one of the main reasons commands get missed.
Only other apps are lowered (Spotify, YouTube, games...), each to DUCK_LEVEL of
its own volume; JARVIS's own voice and the main Windows volume are untouched.
"""

import os

from pycaw.pycaw import AudioUtilities

import config

_saved: dict[int, tuple[object, float]] = {}  # process id -> (volume control, original level)


def duck() -> None:
    """Lower every other app's volume (safe to call twice)."""
    if not config.DUCK_MUSIC or _saved:
        return
    try:
        for session in AudioUtilities.GetAllSessions():
            if session.Process is None or session.ProcessId == os.getpid():
                continue
            volume = session.SimpleAudioVolume
            level = volume.GetMasterVolume()
            _saved[session.ProcessId] = (volume, level)
            volume.SetMasterVolume(level * config.DUCK_LEVEL, None)
    except Exception as error:  # never let ducking break listening
        print(f"[ducking] {error}")


def unduck() -> None:
    """Put every app back to the volume it had before."""
    for volume, level in _saved.values():
        try:
            volume.SetMasterVolume(level, None)
        except Exception:
            pass  # that app closed meanwhile
    _saved.clear()
