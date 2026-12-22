"""Make sure only one JARVIS runs at a time (two would both answer every command)."""

import ctypes

_handle = None  # kept for the life of the program; Windows frees it when JARVIS exits


def already_running() -> bool:
    """Claim the JARVIS lock. True if another JARVIS (tray or terminal) already holds it."""
    global _handle
    _handle = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\JARVIS_voice_assistant")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS
