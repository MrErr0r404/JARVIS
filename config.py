"""Central settings for JARVIS. Change values here, not inside the modules."""

ASSISTANT_NAME = "JARVIS"
USER_TITLE = "sir"  # how JARVIS addresses you

# --- Voice (speaker) ---
# Neural voice (realistic, needs internet; the text JARVIS says is sent to Microsoft's
# free Edge voice service). British female options: "en-GB-SoniaNeural", "en-GB-LibbyNeural".
USE_NEURAL_VOICE = True
NEURAL_VOICE = "en-GB-SoniaNeural"
NEURAL_RATE = "+5%"         # speed: "-10%" slower ... "+20%" faster

# Offline backup voice (used when there's no internet). First installed match wins.
PREFERRED_VOICES = ["Hazel", "Susan", "Zira"]
SPEECH_RATE = 175    # words per minute (default ~200)
SPEECH_VOLUME = 1.0  # 0.0 to 1.0
AFTER_SPEAKING_PAUSE = 0.4  # seconds of quiet after JARVIS talks, so it doesn't hear itself

# --- Ears (listener) ---
SPEECH_ENGINE = "whisper"   # "whisper" = offline on your PC (more accurate), "google" = online
WHISPER_MODEL = "small.en"  # "base.en" is lighter/faster, "small.en" more accurate
LANGUAGE = "en-IN"          # for Google: "en-IN" understands Indian English; "hi-IN" for Hindi
MIC_DEVICE = None           # None = Windows default mic; or a number from the device list
WAIT_FOR_SPEECH_SECONDS = 8 # give up if you say nothing for this long
MAX_PHRASE_SECONDS = 12     # longest single command
SILENCE_TO_STOP = 1.0       # seconds of quiet that mean "you finished talking"
DUCK_MUSIC = True           # turn other apps (Spotify, YouTube...) down while JARVIS listens
DUCK_LEVEL = 0.2            # ...to 20% of their volume, restored when JARVIS goes back to sleep

# --- Wake word ---
USE_WAKE_WORD = True        # False = JARVIS listens to everything, like before Phase 8
WAKE_WORD_THRESHOLD = 0.5   # 0-1. Lower if it misses you; raise if it wakes up by itself
WAKE_NEAR_MISS = 0.1        # scores between this and the threshold get double-checked by Whisper
FOLLOW_UP_SECONDS = 5       # after answering, keep listening this long for a follow-up
ONE_BREATH_SECONDS = 0.8    # right after "Hey Jarvis": if you keep talking within this time,
                            # JARVIS takes it as the command without saying "Yes, sir?"

# --- Skills ---
YOUTUBE_IN_APP = True       # open YouTube in the installed YouTube app instead of a browser tab
DEFAULT_MUSIC_APP = "spotify"  # where "play <song>" goes when you don't say: "youtube" or "spotify"
WHATSAPP_WAIT_SECONDS = 5   # time WhatsApp Desktop needs to open a chat before pressing Enter
DEFAULT_CITY = ""           # your city for "what's the weather" (e.g. "Delhi"); empty = JARVIS asks
SCREENSHOT_FOLDER = "~/Pictures/JARVIS"

# --- Brain ---
BRAIN = "local"             # "local" = Ollama (free), "claude" = Claude API, "keywords" = patterns only
MEMORY_TURNS = 10           # how many recent exchanges JARVIS remembers

# Local AI (Ollama)
LOCAL_MODEL = "qwen2.5:3b"  # fits fully on a 4 GB GPU; answers directly (no long reasoning)
OLLAMA_HOST = "http://localhost:11434"

# Claude API (only used when BRAIN = "claude")
AI_MODEL = "claude-opus-5-5"
AI_EFFORT = "low"           # low = fastest replies; medium/high = more careful thinking
