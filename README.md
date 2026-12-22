<p align="center">
  <img src="assets/jarvis.png" width="120" alt="JARVIS arc-reactor icon">
</p>

<h1 align="center">J.A.R.V.I.S.</h1>
<p align="center"><b>Just A Rather Very Intelligent System</b><br>
A personal voice assistant for Windows, inspired by Tony Stark's AI.</p>

Say **"Hey Jarvis"**, give a command in plain English, and JARVIS acts on your PC and answers in a British voice. The wake word, speech recognition and AI brain all run **locally**: no subscriptions, no API keys, and your voice never leaves the PC.

> 📘 The full design (architecture, every library and why, measured performance, bugs solved) is in **[JARVIS_Blueprint.pdf](JARVIS_Blueprint.pdf)**.

## What it can do

| Area | Examples |
|---|---|
| Apps & windows | "open Claude", "minimise Spotify", "maximise Chrome", "close Notepad", "show desktop" |
| Music & video | "play Kesariya" (Spotify), "play lofi on YouTube", "pause", "next song" |
| Files | "find my resume", "where is the projects folder", "open my downloads folder" |
| WhatsApp | "message Mum saying I'll be late" → "yes please" |
| System | "volume up", "set volume to 40", "battery", "take a screenshot", "lock my computer" |
| Info | "what time is it", "weather in Delhi", any general question |
| Memory | "remember my exam is on Friday", "what do you remember", "forget my exam" |

## How it works

```
Mic ─▶ Wake word ─▶ Speech detector ─▶ Speech to text ─▶ Brain ─▶ Skills ─▶ Voice ─▶ Speakers
       openWakeWord   Silero VAD         Whisper (GPU)     keywords   apps,     edge-tts
       + Whisper                                           + Ollama   Spotify,  (Sonia, en-GB)
       2nd chance                                          (Qwen 2.5) files...
```

| Part | Technology |
|---|---|
| Wake word | [openWakeWord](https://github.com/dscripka/openWakeWord) `hey_jarvis` model; near misses double-checked by Whisper |
| Speech detection | Silero VAD (tells voice apart from music and noise) |
| Speech to text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) `small.en` on CUDA; Google as backup |
| Brain | Keyword fast path for clear commands, then [Ollama](https://ollama.com) running `qwen2.5:3b` with tool calling. Optional Claude brain (Anthropic API) |
| Voice | [edge-tts](https://github.com/rany2/edge-tts) `en-GB-SoniaNeural`; offline fallback with pyttsx3 |
| PC control | ctypes/pywin32, uiautomation, pycaw, pyautogui, psutil, Windows Search index |
| App | pystray tray icon, `Jarvis.exe` launcher (PyInstaller) |

## Requirements

- Windows 10/11 with a microphone
- Python 3.14
- [Ollama](https://ollama.com)
- An NVIDIA GPU is recommended (tested on an RTX 3050 with 4 GB); without one, Whisper falls back to the CPU
- Optional: Spotify desktop app, WhatsApp Desktop, the YouTube app (Chrome web app)

## Setup

```powershell
git clone https://github.com/MrErr0r404/JARVIS.git
cd JARVIS
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen2.5:3b
```

1. Copy `memory/contacts.example.json` to `memory/contacts.json` and add your WhatsApp contacts (country code + number, digits only).
2. Build the launcher: `.\build_exe.ps1`
3. Start JARVIS: double-click **`Jarvis.exe`**, or run `.\.venv\Scripts\python.exe main.py` to see its output in a terminal.

The Whisper model (~480 MB) downloads into `models/` on first start.

## Using it

- Say **"Hey Jarvis"**, wait for *"Yes, sir?"*, and give a command, or say it all in one breath: *"Hey Jarvis, open YouTube"*.
- After each answer JARVIS listens for 5 more seconds, so follow-ups don't need "Hey Jarvis".
- **Tray icon** (by the clock): Pause listening, Start with Windows, Open log, Quit JARVIS.
- Say **"goodbye"** to quit.

## Configuration

Everything is in [`config.py`](config.py). The most useful settings:

| Setting | Default | Purpose |
|---|---|---|
| `BRAIN` | `"local"` | `"local"` (Ollama), `"claude"` (needs `ANTHROPIC_API_KEY`) or `"keywords"` |
| `SPEECH_ENGINE` | `"whisper"` | `"whisper"` (offline) or `"google"` (online) |
| `NEURAL_VOICE` | `"en-GB-SoniaNeural"` | JARVIS's voice |
| `DEFAULT_MUSIC_APP` | `"spotify"` | Where "play &lt;song&gt;" goes |
| `WAKE_WORD_THRESHOLD` | `0.5` | Lower if it misses you, raise if it wakes by itself |
| `USER_TITLE` | `"sir"` | How JARVIS addresses you |

## Project structure

```
main.py            the loop: wake → listen → think → speak
app.py             tray app (what Jarvis.exe starts)
config.py          all settings
voice/             wake word, listener, Whisper, voice, music ducking
brain/             router, keyword brain, local AI, Claude brain, tools
skills/            apps, windows, spotify, web, files, whatsapp, system, weather, memory
memory/            contacts.json and memory.json (private, not in Git)
```

### Adding a skill

1. Write a function in `skills/` that does the job and returns a short sentence to speak.
2. Wrap it with a clear docstring in `brain/tools.py` and add it to `TOOLS`. The AI can now use it.
3. Optionally add a pattern in `brain/keywords.py` for instant matching.

## Privacy & safety

- **Stays on your PC:** your voice, the wake word, speech-to-text and the AI brain.
- **Leaves your PC:** the text of JARVIS's replies (sent to Microsoft to generate the neural voice; set `USE_NEURAL_VOICE = False` to keep it offline), plus whatever you ask Google, YouTube, Spotify or the weather service for.
- WhatsApp messages are only sent after a spoken **"yes please"**.
- File skills are **read-only**: JARVIS never deletes, moves or renames files.
- `contacts.json`, `memory.json` and logs are excluded from Git.

## Known limits

- The small local AI can get facts wrong; switch `BRAIN` to `"claude"` for better answers.
- Spotify auto-play relies on Spotify's button labels, so a big Spotify redesign could break it.
- Windows only.
