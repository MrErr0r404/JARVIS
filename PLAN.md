# JARVIS build plan

## Done
- [x] Phase 1: Mouth (`voice/speaker.py`, `speak(text)`)

- [x] Phase 2: Ears (`voice/listener.py`, `listen() -> str`)
- [x] Phase 3: Echo loop (`main.py`), say "goodbye" to stop

- [x] Phase 4: Skills without voice (`skills/web.py`, `skills/apps.py`, `skills/system.py`)

- [x] Phase 5: Keyword brain (`brain/keywords.py`, `think(text) -> reply`)

- [x] Phase 6: Smart brain. Default is local & free: `brain/local_ai.py` (Ollama, qwen2.5:3b, 100% GPU).
      `brain/router.py` picks the brain from `config.BRAIN`; `brain/ai.py` (Claude) is optional
      and needs ANTHROPIC_API_KEY. Every brain falls back to keywords if it can't run.

- [x] Phase 7: More skills: WhatsApp (asks yes/no first), volume, battery, weather, screenshot, lock.
      Tools shared by both AI brains in `brain/tools.py`. Clear commands go through the keyword
      brain first (exact + instant); the AI only handles the rest.

- [x] Phase 8: "Hey Jarvis" wake word (`voice/wakeword.py`, openWakeWord, offline). After each answer
      JARVIS listens 5 s for a follow-up, then sleeps. `USE_WAKE_WORD = False` turns it off.

- [x] Phase 9: British female neural voice (edge-tts, en-GB-SoniaNeural; offline fallback Zira),
      long-term memory (`skills/memory.py`, memory/memory.json), "Hey Jarvis, <command>" in one breath.

- [x] Fixes before Phase 10: YouTube opens in the YouTube app (Chrome web app) instead of Edge;
      Spotify skill (`skills/spotify.py`) searches and presses the top result's Play button via
      Windows accessibility; "play music on Spotify" resumes your music; pause / resume / next /
      previous via media keys; screenshot skill fixed (needed Pillow).
- [x] Window control (`skills/windows.py`): minimize / maximize / bring back any app or "this"
      window, "show desktop". "Switch to X" opens X if it isn't open yet. "close X" (apps still ask
      to save unsaved work). "exit X" no longer quits JARVIS; only "goodbye"/"exit" alone does.
- [x] Files (`skills/files.py`): "find X", "where is X", "search my PC for X", "open my downloads
      folder", "open the file X" / "open notes.pdf". Uses the Windows Search index (fast), falls
      back to scanning folders and other drives. Read-only: no delete / move / rename by voice.
- [x] AI honesty guards (`brain/local_ai.py`): tool failures are spoken as-is; "I did it" claims
      without a tool become "I can't do that yet"; typed-out tool calls are run; garbled replies
      (Chinese text, tool fragments) become "say it another way".

- [x] Phase 10: `app.py` runs JARVIS in the background with a tray icon (Pause listening,
      Start with Windows, Open log, Open folder, Quit); output goes to logs/jarvis.log;
      only one JARVIS can run (`single_instance.py`). `Jarvis.exe` = small launcher for app.py
      (rebuild: `.\build_exe.ps1`); it must stay in this folder. Start with Windows = shortcut
      in your Startup folder (`autostart.py`).

- [x] Better hearing: Whisper small.en offline on the GPU (19/20 vs Google 9/20 in testing),
      Silero speech detector instead of a loudness check (didn't cope with music), other apps
      turned down to 20% while JARVIS listens, wake-word "second chance" (near misses
      double-checked by Whisper), any Start-menu app opens by name ("open Claude").

## Ideas for later
- Delete / move / rename files with a yes/no check (deletes to Recycle Bin)
- Claude brain for better answers (needs an API key)

## Known issues
- JARVIS's greeting used to say "Hey Jarvis" and woke itself up. Fixed: new greeting, and the
  wake word ignores the first 0.6 s after JARVIS speaks.
- Spotify: relies on button names in Spotify's app ("Play <name>"). A big Spotify redesign could
  break it; JARVIS then leaves the search open and says it couldn't press play.
  Free accounts may play an ad first. Takes ~3.5 s.
- "play <song>" without saying where uses DEFAULT_MUSIC_APP in config.py.
- Google's free speech recognizer returns nothing for a single word like "yes" or "no".
  JARVIS asks for "yes please" / "no thank you" instead (tested: recognized every time),
  and re-asks once if it hears nothing.
  (Fixed alongside: the listener no longer re-measures noise each time, which ate quick answers.)
- The mic heard the end of JARVIS's own voice and counted it as "no answer". Fixed: 0.4 s pause
  after speaking, and sounds with no words are skipped instead of ending the listen.
- Wake word: "Hey Travis" can sometimes wake it too.
- Neural voice sends what JARVIS says (not what you say) to Microsoft's Edge voice service and
  needs internet; ~1 s download per new sentence. Short phrases are cached and play instantly.
- qwen3 models were too slow for voice (they write long reasoning first); qwen2.5:3b answers directly.
- Ollama must be running (it starts with Windows by default). If not, JARVIS uses the keyword brain.
- A 3B model is small: it can misjudge tricky requests. Bigger models need more than 4 GB of GPU memory.
  In testing it sometimes claimed actions it didn't do, and gave a wrong quiz answer
  (2011 World Cup: "England"). Keyword fast path covers common commands; Claude brain is the upgrade.
- WhatsApp sending presses Enter after 5 s. If WhatsApp Desktop isn't in front by then, the
  Enter lands in another window. Raise WHATSAPP_WAIT_SECONDS in config.py if your PC is slow.
- PyAudio won't install on Python 3.14 (no prebuilt wheel), so the mic uses `sounddevice` instead.
- Speech recognition uses Google's free service, which needs internet. Offline option later: faster-whisper.
