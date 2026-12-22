"""Builds JARVIS_Blueprint.pdf: the full technical blueprint of this JARVIS.
Run:  .\\.venv\\Scripts\\python.exe make_blueprint.py
"""

import datetime
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

PROJECT = Path(__file__).resolve().parent
OUT = PROJECT / "JARVIS_Blueprint.pdf"

# ---------- look ----------
FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("UI", str(FONTS / "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("UI-Bold", str(FONTS / "segoeuib.ttf")))
pdfmetrics.registerFont(TTFont("UI-Light", str(FONTS / "segoeuil.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(FONTS / "consola.ttf")))
pdfmetrics.registerFontFamily("UI", normal="UI", bold="UI-Bold", italic="UI", boldItalic="UI-Bold")

NAVY = colors.HexColor("#0E1626")
NAVY_2 = colors.HexColor("#18233A")
CYAN = colors.HexColor("#2FB8F0")
CYAN_SOFT = colors.HexColor("#E6F6FD")
INK = colors.HexColor("#1D2433")
MUTED = colors.HexColor("#5B6577")
RULE = colors.HexColor("#D5DCE6")
GOLD = colors.HexColor("#E0A526")

W, H = A4
MARGIN = 18 * mm

s_body = ParagraphStyle("body", fontName="UI", fontSize=9.6, leading=14, textColor=INK, spaceAfter=5)
s_small = ParagraphStyle("small", parent=s_body, fontSize=8.4, leading=11.5, spaceAfter=0)
s_cell = ParagraphStyle("cell", parent=s_body, fontSize=8.6, leading=11.6, spaceAfter=0)
s_cell_b = ParagraphStyle("cellb", parent=s_cell, fontName="UI-Bold")
s_head = ParagraphStyle("head", parent=s_cell, fontName="UI-Bold", textColor=colors.white)
s_h1 = ParagraphStyle("h1", fontName="UI-Bold", fontSize=19, leading=23, textColor=NAVY, spaceBefore=2, spaceAfter=3)
s_kicker = ParagraphStyle("kick", fontName="UI-Bold", fontSize=8, leading=10, textColor=CYAN, spaceAfter=1,
                          spaceBefore=18)  # dropped automatically at the top of a page
s_h2 = ParagraphStyle("h2", fontName="UI-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=9, spaceAfter=4)
s_lead = ParagraphStyle("lead", parent=s_body, fontName="UI-Light", fontSize=11, leading=16, textColor=MUTED, spaceAfter=8)
s_code = ParagraphStyle("code", fontName="Mono", fontSize=8.2, leading=11.2, textColor=colors.HexColor("#DDE7F5"))


def P(text, style=s_body):
    return Paragraph(text, style)


def section(number, title, lead=None):
    parts = [P(f"SECTION {number:02d}", s_kicker), P(title, s_h1)]
    if lead:
        parts.append(P(lead, s_lead))
    return parts


def table(rows, widths, header=True, zebra=True, first_bold=True):
    data = []
    for r, row in enumerate(rows):
        cells = []
        for c, cell in enumerate(row):
            if isinstance(cell, str):
                style = s_head if header and r == 0 else (s_cell_b if first_bold and c == 0 else s_cell)
                cell = P(cell, style)
            cells.append(cell)
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), NAVY_2), ("LINEBELOW", (0, 0), (-1, 0), 1.2, CYAN)]
    if zebra:
        for r in range(1 if header else 0, len(rows)):
            if r % 2 == 0:
                style.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F5F8FB")))
    t.setStyle(TableStyle(style))
    return t


def code(lines):
    t = Table([[P(lines.replace(" ", "&nbsp;").replace("\n", "<br/>"), s_code)]], colWidths=[W - 2 * MARGIN])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, CYAN)]))
    return t


def callout(text, color=CYAN, bg=CYAN_SOFT):
    t = Table([[P(text, s_body)]], colWidths=[W - 2 * MARGIN])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


# ---------- architecture diagram ----------
def arrow(d, x1, y1, x2, y2, color=MUTED):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.3))
    if x2 != x1:
        s = 1 if x2 > x1 else -1
        d.add(Polygon([x2, y2, x2 - 5 * s, y2 + 3, x2 - 5 * s, y2 - 3], fillColor=color, strokeColor=color))
    else:
        s = 1 if y2 > y1 else -1
        d.add(Polygon([x2, y2, x2 - 3, y2 - 5 * s, x2 + 3, y2 - 5 * s], fillColor=color, strokeColor=color))


def box(d, x, y, w, h, title, sub, fill=NAVY_2, accent=CYAN):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fill, strokeColor=accent, strokeWidth=1))
    d.add(String(x + w / 2, y + h - 15, title, fontName="UI-Bold", fontSize=9, fillColor=colors.white,
                 textAnchor="middle"))
    for i, line in enumerate(sub.split("\n")):
        d.add(String(x + w / 2, y + h - 28 - i * 10, line, fontName="UI", fontSize=7.2,
                     fillColor=colors.HexColor("#A9C7E0"), textAnchor="middle"))


def architecture():
    dw, dh = W - 2 * MARGIN, 300
    d = Drawing(dw, dh)
    d.add(Rect(0, 0, dw, dh, rx=8, ry=8, fillColor=NAVY, strokeColor=NAVY))
    bw, bh, gap = 112, 58, 14
    x0 = (dw - 4 * bw - 3 * gap) / 2
    top, mid, bot = dh - 22 - bh, dh - 22 - bh * 2 - 34, 22
    # Row 1: hearing
    row1 = [("1  Microphone", "sounddevice\n16 kHz mono"), ("2  Wake word", "openWakeWord\n'hey_jarvis' + 2nd chance"),
            ("3  Speech detector", "Silero VAD\nvoice vs music/noise"), ("4  Speech to text", "Whisper small.en\non GPU (offline)")]
    for i, (t, s) in enumerate(row1):
        box(d, x0 + i * (bw + gap), top, bw, bh, t, s)
        if i:
            arrow(d, x0 + i * (bw + gap) - gap, top + bh / 2, x0 + i * (bw + gap) - 1, top + bh / 2, CYAN)
    # Row 2: thinking (right to left)
    row2 = [("8  Speakers", "your sound output"), ("7  Voice", "edge-tts Sonia (en-GB)\nZira offline backup"),
            ("6  Skills", "apps, Spotify, files,\nWhatsApp, windows..."), ("5  Brain", "keywords fast path\n\u2192 local AI (Ollama)")]
    for i, (t, s) in enumerate(row2):
        fill = colors.HexColor("#1F2C47") if i == 3 else NAVY_2
        box(d, x0 + i * (bw + gap), mid, bw, bh, t, s, fill=fill, accent=GOLD if i == 3 else CYAN)
        if i:
            arrow(d, x0 + i * (bw + gap) - 1, mid + bh / 2, x0 + i * (bw + gap) - gap, mid + bh / 2, CYAN)
    # down from speech-to-text to brain
    xr = x0 + 3 * (bw + gap) + bw / 2
    arrow(d, xr, top - 1, xr, mid + bh + 1, CYAN)
    # Row 3: background services
    services = [("Tray app", "pystray · log file · one copy only"), ("Memory", "memory.json · contacts.json"),
                ("Music ducking", "pycaw: other apps to 20%"), ("Safety guards", "yes/no checks · honesty")]
    sw = (dw - 30 - 3 * 10) / 4
    for i, (t, s) in enumerate(services):
        x = 15 + i * (sw + 10)
        d.add(Rect(x, bot, sw, 40, rx=4, ry=4, fillColor=colors.HexColor("#122038"), strokeColor=colors.HexColor("#2C3F60")))
        d.add(String(x + sw / 2, bot + 25, t, fontName="UI-Bold", fontSize=8, fillColor=GOLD, textAnchor="middle"))
        d.add(String(x + sw / 2, bot + 12, s, fontName="UI", fontSize=7, fillColor=colors.HexColor("#A9C7E0"),
                     textAnchor="middle"))
    d.add(String(15, bot + 50, "ALWAYS RUNNING IN THE BACKGROUND", fontName="UI-Bold", fontSize=7,
                 fillColor=colors.HexColor("#6F86A8")))
    return d


# ---------- page decoration ----------
def cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)
    # faint grid
    canvas.setStrokeColor(colors.HexColor("#16223A"))
    canvas.setLineWidth(0.5)
    for x in range(0, int(W), 24):
        canvas.line(x, 0, x, H)
    for y in range(0, int(H), 24):
        canvas.line(0, y, W, y)
    canvas.drawImage(str(PROJECT / "assets" / "jarvis.png"), W / 2 - 70, H - 330, 140, 140, mask="auto")
    canvas.setFillColor(CYAN)
    canvas.setFont("UI-Bold", 10)
    canvas.drawCentredString(W / 2, H - 370, "TECHNICAL BLUEPRINT")
    canvas.setFillColor(colors.white)
    canvas.setFont("UI-Bold", 46)
    canvas.drawCentredString(W / 2, H - 420, "J.A.R.V.I.S.")
    canvas.setFont("UI-Light", 13)
    canvas.setFillColor(colors.HexColor("#A9C7E0"))
    canvas.drawCentredString(W / 2, H - 446, "Just A Rather Very Intelligent System")
    canvas.drawCentredString(W / 2, H - 464, "A personal voice assistant for Windows, built in Python")
    # stats strip
    stats = [("10", "build phases"), ("~2,100", "lines of Python"), ("100%", "local brain + ears"), ("19 / 20", "words heard right")]
    sw = (W - 2 * MARGIN) / 4
    for i, (n, label) in enumerate(stats):
        x = MARGIN + i * sw + sw / 2
        canvas.setFillColor(colors.white)
        canvas.setFont("UI-Bold", 20)
        canvas.drawCentredString(x, 170, n)
        canvas.setFillColor(colors.HexColor("#7F93B3"))
        canvas.setFont("UI", 8.5)
        canvas.drawCentredString(x, 154, label)
    canvas.setStrokeColor(CYAN)
    canvas.setLineWidth(1)
    canvas.line(MARGIN, 200, W - MARGIN, 200)
    canvas.setFillColor(colors.HexColor("#6F86A8"))
    canvas.setFont("UI", 8.5)
    canvas.drawCentredString(W / 2, 60, f"Version 1.0  ·  {datetime.date.today():%d %B %Y}  ·  Built with Claude Code")
    canvas.restoreState()


def page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, H - 12 * mm, W, 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(CYAN)
    canvas.rect(0, H - 12 * mm, 4 * mm, 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("UI-Bold", 8.5)
    canvas.drawString(MARGIN, H - 7.6 * mm, "J.A.R.V.I.S.  BLUEPRINT")
    canvas.setFillColor(colors.HexColor("#A9C7E0"))
    canvas.setFont("UI", 8)
    canvas.drawRightString(W - MARGIN, H - 7.6 * mm, "Personal voice assistant for Windows")
    canvas.setStrokeColor(RULE)
    canvas.line(MARGIN, 12 * mm, W - MARGIN, 12 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("UI", 8)
    canvas.drawString(MARGIN, 7.5 * mm, "JARVIS v1.0")
    canvas.drawRightString(W - MARGIN, 7.5 * mm, f"{doc.page}")
    canvas.restoreState()


# ---------- content ----------
CW = W - 2 * MARGIN
story = [PageBreak()]

# Contents
story += section(0, "Contents")
toc = [["01", "What JARVIS is", "Goals and what it can do"],
       ["02", "Architecture", "How the eight stages fit together"],
       ["03", "Technology stack", "Every part, the library behind it, and why"],
       ["04", "Hearing: wake word & speech", "Wake word, speech detection, Whisper"],
       ["05", "Thinking: the brain", "Keyword fast path, local AI, Claude option"],
       ["06", "Speaking: the voice", "Neural voice, playback, offline backup"],
       ["07", "Skills", "Everything JARVIS can do on the PC"],
       ["08", "The app", "Tray icon, Jarvis.exe, autostart, logging"],
       ["09", "Safety & privacy", "What stays on the PC, what doesn't, safeguards"],
       ["10", "Project structure", "Every file and its job"],
       ["11", "Voice command reference", "What to say"],
       ["12", "Performance", "Measured numbers"],
       ["13", "Problems solved", "Bugs found during the build and their fixes"],
       ["14", "Setup, configuration & rebuild", "Install from scratch, settings"],
       ["15", "Limits & roadmap", "Known issues and ideas"]]
story.append(table([["#", "Section", "Covers"]] + toc, [14 * mm, 70 * mm, CW - 84 * mm]))
story.append(PageBreak())

# 01
story += section(1, "What JARVIS is",
                 "A voice assistant inspired by Tony Stark's AI, running as a background program on a "
                 "Windows laptop. You say \u201cHey Jarvis\u201d, give a command in plain English, and it acts on the PC "
                 "and answers in a British voice.")
story.append(P("Design goals", s_h2))
story.append(table([["Goal", "How it's met"],
                    ["Free to run", "Local AI model (Ollama) and local speech recognition (Whisper). No subscriptions or API keys needed."],
                    ["Private", "Your voice never leaves the PC: wake word, speech detection and speech-to-text all run locally."],
                    ["Fast", "Common commands skip the AI entirely (keyword fast path); GPU acceleration for AI and speech."],
                    ["Reliable", "Every part has a fallback: offline voice, Google speech backup, keyword brain if the AI is down."],
                    ["Safe", "WhatsApp messages need a spoken \u201cyes please\u201d; files are read-only; the AI can't fake actions."],
                    ["Easy to extend", "Each ability is a small Python function in skills/, exposed to the AI in brain/tools.py."]],
                   [34 * mm, CW - 34 * mm]))
story.append(P("At a glance", s_h2))
story.append(table([["Area", "What JARVIS can do"],
                    ["Apps & windows", "Open any installed app by name; minimise, maximise, close, bring back windows; show the desktop."],
                    ["Music & video", "Play songs on Spotify (default) or YouTube's app; pause, resume, next, previous."],
                    ["Web", "Open websites, Google searches."],
                    ["Files", "Find files and folders, show them selected in File Explorer, open them, open Downloads etc."],
                    ["Messages", "Send WhatsApp messages to saved contacts, after a yes/no check."],
                    ["System", "Volume, mute, battery, screenshot, lock the PC, time and date, weather."],
                    ["Memory", "Remembers facts you tell it (\u201cmy exam is on Friday\u201d) across restarts."],
                    ["Conversation", "Answers general questions and follow-ups with the local AI."]],
                   [34 * mm, CW - 34 * mm]))
story.append(PageBreak())

# 02
story += section(2, "Architecture",
                 "JARVIS is a pipeline of eight stages. Sound flows in through the mic, becomes text, is "
                 "understood by the brain, turned into actions by skills, and answered through the speakers.")
story.append(architecture())
story.append(Spacer(1, 8))
story.append(P("One command, step by step", s_h2))
story.append(table([["Stage", "What happens", "Typical time"],
                    ["Wake", "openWakeWord scores every 80 ms of audio. Score \u2265 0.5 wakes JARVIS; a near miss (0.1\u20130.5) is double-checked by Whisper.", "instant"],
                    ["Duck", "Other apps (Spotify, YouTube\u2026) are turned down to 20% so the mic can hear you.", "instant"],
                    ["Listen", "Silero VAD watches 30 ms slices; recording starts on voice and stops after 1 s of silence. 0.4 s of pre-roll keeps the first word.", "as long as you talk"],
                    ["Transcribe", "Whisper small.en on the GPU, with a hint list of app and contact names.", "~0.15 s"],
                    ["Think", "Keyword brain matches clear commands instantly; anything else goes to the local AI with tools.", "0\u20131.5 s"],
                    ["Act", "The chosen skill runs (opens an app, plays a song, finds a file\u2026) and returns a short result sentence.", "0\u20133.5 s"],
                    ["Speak", "edge-tts makes Sonia's voice; short phrases come from a cache. Then a 0.4 s pause so JARVIS doesn't hear itself.", "~1.5 s"],
                    ["Follow-up", "JARVIS listens 5 more seconds for a follow-up, then restores the music and goes back to sleep.", "5 s"]],
                   [22 * mm, CW - 50 * mm, 28 * mm]))
story.append(PageBreak())

# 03
story += section(3, "Technology stack", "Every part of JARVIS, the library behind it, and why it was chosen.")
story.append(table([["Part", "Technology / library", "Why this choice"],
                    ["Language", "Python 3.14 in a virtual environment (.venv)", "Best ecosystem for speech, AI and Windows automation."],
                    ["Microphone", "sounddevice (PortAudio)", "PyAudio has no ready-made build for Python 3.14."],
                    ["Wake word", "openWakeWord, pre-trained \u201chey_jarvis\u201d ONNX model", "Free, offline, ships with a JARVIS model."],
                    ["Wake second chance", "Whisper (no hint list) checks near misses for \u201cJarvis\u201d", "Catches accents and music without waking on \u201chey Travis\u201d."],
                    ["Speech detection", "Silero VAD (bundled with openWakeWord)", "Tells voice from music and fans; a loudness check drifted with music."],
                    ["Speech to text", "faster-whisper, model small.en, CUDA int8_float16", "19/20 correct vs Google's 9/20 in testing; offline; 0.14 s."],
                    ["GPU runtime", "NVIDIA cuBLAS + cuDNN 9 (pip wheels)", "Lets Whisper run on the RTX 3050 laptop GPU."],
                    ["Speech backup", "SpeechRecognition + Google Web Speech", "Used only if Whisper fails to load."],
                    ["Brain: fast path", "brain/keywords.py (regular expressions)", "Instant and exact for clear commands; messages sent word-for-word."],
                    ["Brain: local AI", "Ollama + Qwen 2.5 3B, tool calling", "Free, private, fits fully on a 4 GB GPU, replies in ~1 s."],
                    ["Brain: cloud option", "Anthropic SDK, Claude Opus 5.5, tool runner", "Smarter answers if an API key is added (BRAIN = \"claude\")."],
                    ["Voice", "edge-tts, en-GB-SoniaNeural", "Free, realistic British female neural voice."],
                    ["Playback", "soundfile (decode) + scipy (resample) + sounddevice", "Trims silence; one stream kept open for speed."],
                    ["Offline voice", "pyttsx3 + Windows Zira", "Speaks even without internet."],
                    ["Windows control", "ctypes (user32), pywin32, uiautomation", "Window control, Start-menu apps, Spotify's buttons."],
                    ["Audio control", "pycaw", "Volume, mute and music ducking per app."],
                    ["Input & screen", "pyautogui + Pillow", "Media keys, Enter for WhatsApp, screenshots."],
                    ["System info", "psutil", "Battery status, finding app windows by process."],
                    ["File search", "Windows Search index via ADODB (pywin32)", "Same index as the Start menu: ~0.1 s searches."],
                    ["Weather", "Open-Meteo API (urllib)", "Free, no API key."],
                    ["Tray app", "pystray + Pillow", "Icon by the clock with a menu."],
                    ["Launcher", "PyInstaller (Jarvis.exe)", "Double-click start; config stays editable."]],
                   [30 * mm, 60 * mm, CW - 90 * mm]))
story.append(PageBreak())

# 04
story += section(4, "Hearing: wake word & speech",
                 "Hearing was the hardest part to get right. It went through four versions, each fixing "
                 "problems found in real use.")
story.append(P("Wake word: two stages", s_h2))
story.append(table([["Stage", "How it works", "Tested result"],
                    ["1. openWakeWord", "\u201chey_jarvis\u201d model scores every 80 ms frame (1280 samples at 16 kHz). Score \u2265 0.5 wakes.", "Synthetic voices: 0.74\u20131.00 even quiet, noisy or fast. Room noise peak: 0.004."],
                    ["2. Second chance", "A score between 0.1 and 0.5 is a near miss. 0.4 s later, the last 2 s of audio go to Whisper without hints. \u201cJarvis\u201d in the text = wake.", "Weak \u201cHey Jarvis\u201d woke it; \u201chey Travis\u201d and \u201copen YouTube\u201d did not."],
                    ["Echo guard", "First 0.6 s after JARVIS speaks is ignored; the greeting never says \u201cHey Jarvis\u201d.", "Stopped JARVIS waking itself up."]],
                   [28 * mm, CW - 88 * mm, 60 * mm]))
story.append(P("Listening for the command", s_h2))
story.append(P("<b>Silero VAD</b> labels each 30 ms slice as voice or not. Three voiced slices in a row (90 ms) start "
               "a recording, which keeps the 0.4 s before it so the first word isn't clipped, and ends after 1 s of "
               "silence (or 12 s maximum). Sounds with no words are skipped and JARVIS keeps listening. Right after "
               "\u201cHey Jarvis\u201d, JARVIS waits 0.8 s: if you're still talking (\u201cHey Jarvis, open YouTube\u201d), that's "
               "the command; otherwise it asks \u201cYes, sir?\u201d."))
story.append(P("Speech to text: Whisper vs Google", s_h2))
story.append(table([["Phrase (with background noise)", "Whisper small.en", "Google (old)"],
                    ["minimise File Explorer", "<font color='#1E9E5A'><b>Correct</b></font>", "<font color='#C8412F'><b>Missed:</b></font> nothing"],
                    ["open Claude", "<font color='#1E9E5A'><b>Correct</b></font>", "<font color='#C8412F'><b>Wrong:</b></font> \u201copen clock\u201d"],
                    ["send a message to &lt;contact&gt; saying hello", "<font color='#1E9E5A'><b>Correct</b></font>", "<font color='#C8412F'><b>Wrong:</b></font> misheard the name"],
                    ["yes / no (single words)", "<font color='#1E9E5A'><b>Correct</b></font>", "<font color='#C8412F'><b>Missed:</b></font> nothing"],
                    ["Total, 20 clips in two voices", "19 / 20  (0.14 s each)", "9 / 20"]],
                   [CW - 80 * mm, 40 * mm, 40 * mm]))
story.append(Spacer(1, 6))
story.append(callout("<b>Hint list.</b> Whisper is given the words JARVIS expects (Spotify, WhatsApp, VS Code, Claude, "
                     "minimise, contact names\u2026) as an initial prompt, so it picks those spellings. Known Whisper "
                     "\u201challucinations\u201d on silence (\u201cThank you.\u201d) are filtered out."))
story.append(PageBreak())

# 05
story += section(5, "Thinking: the brain",
                 "brain/router.py sends every command through a keyword fast path first, then to the AI brain "
                 "chosen in config.py. Every brain falls back to keywords if it can't run.")
story.append(table([["Brain", "Used for", "Details"],
                    ["Keyword fast path", "Clear commands: open, play, volume, find, minimise, message\u2026", "Regular expressions; instant and exact. Messages are taken word-for-word from what you said."],
                    ["Local AI (default)", "Casual phrasing, several tasks at once, questions, memory", "Ollama running qwen2.5:3b on the GPU. Gets every skill as a tool and decides which to call. Remembers the last 10 exchanges."],
                    ["Claude (optional)", "Better reasoning and facts", "Anthropic SDK tool runner with claude-opus-5-5, low effort for speed, server-side refusal fallback. Needs ANTHROPIC_API_KEY."]],
                   [32 * mm, 50 * mm, CW - 82 * mm]))
story.append(P("Tools the AI can call (brain/tools.py)", s_h2))
story.append(P("open_website · google_search · play_youtube · play_spotify · media_control · open_app · control_window · "
               "show_desktop · find_file · open_file · open_folder · tell_time · tell_date · send_whatsapp · set_volume · "
               "adjust_volume · battery_status · get_weather · take_screenshot · lock_pc · remember_fact", s_body))
story.append(P("Honesty guards for the small model", s_h2))
story.append(P("A 3-billion-parameter model sometimes claims to do things it didn't. brain/local_ai.py checks every reply:"))
story.append(table([["Problem seen in testing", "Guard"],
                    ["\u201cChrome has been maximized\u201d with no tool called", "Action claim without a tool \u2192 \u201cSorry sir, I can't do that yet.\u201d"],
                    ["A skill said \u201cI can't\u201d, the AI said \u201cdone\u201d", "Failed tool results are spoken exactly as the skill wrote them."],
                    ["\u201cShut down\u201d \u2192 it locked the PC instead", "Prompt forbids stand-in tools; lock tool says \u201conly when the user says lock\u201d."],
                    ["Tool call typed out as text", "Parsed and run as a real tool call."],
                    ["Garbled reply (Chinese characters, tool fragments)", "Replaced with \u201cCould you say it another way?\u201d"]],
                   [CW / 2, CW / 2]))
story.append(PageBreak())

# 06
story += section(6, "Speaking: the voice")
story.append(table([["Part", "Choice", "Notes"],
                    ["Main voice", "edge-tts \u00b7 en-GB-SoniaNeural \u00b7 +5% speed", "Microsoft's free neural voice. Alternative: en-GB-LibbyNeural."],
                    ["Cache", "%TEMP%\\jarvis_voice_cache", "Phrases up to 60 characters are saved as mp3 and replayed instantly."],
                    ["Playback", "soundfile \u2192 trim silence \u2192 resample \u2192 sounddevice", "Microsoft adds ~0.9 s of silence; it's cut off. One output stream stays open."],
                    ["Echo pause", "0.4 s after speaking", "So the mic doesn't take JARVIS's own voice as your reply."],
                    ["Offline backup", "pyttsx3 + Windows Zira", "Used automatically if there's no internet."]],
                   [26 * mm, 62 * mm, CW - 88 * mm]))
story.append(Spacer(1, 6))
story.append(callout("<b>Lesson learned:</b> DirectSound measured ~1 s faster than the default Windows audio path, but on "
                     "this laptop it played <b>complete silence</b>. Recording the speakers through Stereo Mix proved it "
                     "(0.0001 vs 0.65 loudness). Playback now uses the default path with a stream kept open.",
                     GOLD, colors.HexColor("#FDF6E7")))
story.append(Spacer(1, 4))

# 07
story += section(7, "Skills", "Each skill is a plain Python function that does one thing and returns a sentence to speak.")
story.append(table([["File", "Abilities", "How it works"],
                    ["skills/apps.py", "Open apps", "18 built-in names + every Start-menu app (shell:AppsFolder), matched by name."],
                    ["skills/windows.py", "Minimise, maximise, close, restore, show desktop", "Win32 ShowWindow / WM_CLOSE via ctypes; matches windows by program or title."],
                    ["skills/spotify.py", "Play on Spotify, resume, media keys", "Opens spotify:search:..., waits for the search box to match, presses the top result's Play button via UI Automation."],
                    ["skills/web.py", "Websites, Google, YouTube", "YouTube links open in the installed YouTube app (Chrome web app via chrome_proxy.exe)."],
                    ["skills/files.py", "Find, open, open folder, Explorer search", "Windows Search index (ADODB) with a disk-scan backup; ranks exact names, your folders, shallow paths, recent first."],
                    ["skills/whatsapp.py", "Send a message", "whatsapp://send link + Enter, only after \u201cyes please\u201d. Fuzzy contact names."],
                    ["skills/system.py", "Time, date, volume, battery, screenshot, lock", "pycaw, psutil, Pillow, LockWorkStation."],
                    ["skills/weather.py", "Weather", "Open-Meteo geocoding + forecast."],
                    ["skills/memory.py", "Remember, recall, forget", "memory/memory.json, added to the AI's instructions."]],
                   [30 * mm, 46 * mm, CW - 76 * mm]))
story.append(PageBreak())

# 08
story += section(8, "The app", "How JARVIS runs as a real Windows program.")
story.append(table([["Piece", "File", "What it does"],
                    ["Jarvis.exe", "launcher.py \u2192 build_exe.ps1", "8.9 MB launcher built with PyInstaller. Starts app.py with the project's own Python, so config, contacts and memory stay editable. Must stay in the project folder."],
                    ["Tray icon", "app.py + make_icon.py", "Arc-reactor icon (grey when paused). Menu: status, Pause listening, Start with Windows, Open log, Open JARVIS folder, Quit JARVIS."],
                    ["Log", "logs/jarvis.log", "Everything JARVIS hears and does; rotates at 2 MB."],
                    ["One copy only", "single_instance.py", "A Windows mutex stops a second JARVIS (tray or terminal) from starting."],
                    ["Start with Windows", "autostart.py", "Optional shortcut in your personal Startup folder. Off by default; toggle in the tray menu."],
                    ["Pause / stop", "main.py run(stop, paused)", "Threading events from the tray: paused ignores the mic, stop ends the loop."]],
                   [28 * mm, 40 * mm, CW - 68 * mm]))

# 09
story += section(9, "Safety & privacy")
story.append(table([["Data", "Where it goes"],
                    ["Your voice", "Stays on the PC (wake word, speech detector, Whisper are local). Google only if Whisper can't load."],
                    ["Commands & AI", "Local Ollama model. Claude is used only if you switch BRAIN to \"claude\"."],
                    ["JARVIS's replies (text)", "Sent to Microsoft's Edge voice service to make Sonia's voice. Turn off with USE_NEURAL_VOICE = False."],
                    ["Searches", "YouTube, Google, Spotify and Open-Meteo receive what you ask them for."],
                    ["Contacts & memory", "Local JSON files in memory/, excluded from Git."]],
                   [38 * mm, CW - 38 * mm]))
story.append(Spacer(1, 6))
story.append(table([["Safeguard", "Why"],
                    ["WhatsApp asks \u201cyes please / no thank you\u201d", "Speech can be misheard; never send without a clear yes. Any \u201cno\u201d cancels; silence twice cancels."],
                    ["Files are read-only", "A misheard command must never delete or move work."],
                    ["Close = clicking X", "Apps with unsaved work still ask you to save."],
                    ["Only a lone \u201cgoodbye\u201d/\u201cexit\u201d quits", "\u201cExit Chrome\u201d closes Chrome, not JARVIS."],
                    ["Music always restored", "Ducked volumes are put back on sleep, on error and on Quit."]],
                   [60 * mm, CW - 60 * mm]))
story.append(PageBreak())

# 10
story += section(10, "Project structure", "About 2,100 lines of Python in 30 files, organised by job.")
story.append(code(
    "New folder/\n"
    "|-- Jarvis.exe            double-click to start (launcher)\n"
    "|-- app.py                tray app, log file, background thread\n"
    "|-- main.py               the loop: wake -> listen -> think -> speak\n"
    "|-- config.py             every setting in one place\n"
    "|-- single_instance.py    only one JARVIS at a time\n"
    "|-- autostart.py          Start with Windows on/off\n"
    "|-- launcher.py           source of Jarvis.exe   (build_exe.ps1 builds it)\n"
    "|-- make_icon.py          draws the arc-reactor icon\n"
    "|-- make_blueprint.py     builds this PDF\n"
    "|-- voice/\n"
    "|   |-- wakeword.py       Hey Jarvis + second chance\n"
    "|   |-- listener.py       speech detector + recording\n"
    "|   |-- whisper_stt.py    offline speech-to-text (GPU)\n"
    "|   |-- speaker.py        Sonia's voice, cache, offline backup\n"
    "|   `-- ducking.py        turns other apps down while listening\n"
    "|-- brain/\n"
    "|   |-- router.py         fast path first, then the chosen AI\n"
    "|   |-- keywords.py       exact, instant command patterns\n"
    "|   |-- local_ai.py       Ollama brain + honesty guards\n"
    "|   |-- ai.py             Claude brain (optional)\n"
    "|   `-- tools.py          the skills, described for the AI\n"
    "|-- skills/               apps, windows, spotify, web, files, whatsapp,\n"
    "|                         system, weather, memory\n"
    "|-- memory/               contacts.json, memory.json (private)\n"
    "|-- assets/               jarvis.ico, jarvis.png\n"
    "|-- models/               Whisper model (downloaded once)\n"
    "|-- logs/                 jarvis.log\n"
    "|-- PLAN.md               build history and known issues\n"
    "`-- requirements.txt      Python libraries"))
story.append(PageBreak())

# 11
story += section(11, "Voice command reference",
                 "Say \u201cHey Jarvis\u201d first (or in the same breath). Casual phrasing also works through the AI brain.")
story.append(table([["Category", "Say", "Result"],
                    ["Apps", "\u201copen Claude\u201d \u00b7 \u201claunch VS Code\u201d", "Opens any installed app"],
                    ["Windows", "\u201cminimise Spotify\u201d \u00b7 \u201cmaximise Chrome\u201d \u00b7 \u201cclose Notepad\u201d", "Controls that window"],
                    ["", "\u201cminimise this\u201d \u00b7 \u201cswitch to WhatsApp\u201d \u00b7 \u201cshow desktop\u201d", "Current window, restore, all"],
                    ["Music", "\u201cplay Kesariya\u201d \u00b7 \u201cplay music\u201d", "Spotify (default)"],
                    ["", "\u201cplay lofi on YouTube\u201d", "YouTube app"],
                    ["", "\u201cpause\u201d \u00b7 \u201cresume\u201d \u00b7 \u201cnext song\u201d \u00b7 \u201cprevious song\u201d", "Media keys"],
                    ["Web", "\u201copen github.com\u201d \u00b7 \u201csearch for best laptops\u201d", "Browser / Google"],
                    ["Files", "\u201cfind my resume\u201d \u00b7 \u201cwhere is the projects folder\u201d", "Shown selected in File Explorer"],
                    ["", "\u201csearch my PC for invoices\u201d \u00b7 \u201copen my downloads folder\u201d \u00b7 \u201copen notes.pdf\u201d", "Explorer search / open"],
                    ["WhatsApp", "\u201cmessage Mum saying I'll be late\u201d \u2192 \u201cyes please\u201d", "Sends after confirmation"],
                    ["System", "\u201cvolume up\u201d \u00b7 \u201cset volume to 40\u201d \u00b7 \u201cmute\u201d \u00b7 \u201cit's too loud\u201d", "Volume"],
                    ["", "\u201cbattery\u201d \u00b7 \u201ctake a screenshot\u201d \u00b7 \u201clock my computer\u201d", "Battery / Pictures\\JARVIS / lock"],
                    ["Info", "\u201cwhat time is it\u201d \u00b7 \u201cweather in Delhi\u201d \u00b7 any question", "Spoken answer"],
                    ["Memory", "\u201cremember my exam is on Friday\u201d \u00b7 \u201cwhat do you remember\u201d \u00b7 \u201cforget my exam\u201d", "Saved across restarts"],
                    ["JARVIS", "\u201cgoodbye\u201d \u00b7 \u201cexit\u201d", "Quits JARVIS"]],
                   [22 * mm, CW - 70 * mm, 48 * mm]))
story.append(PageBreak())

# 12
story += section(12, "Performance", "Measured on this laptop: AMD Ryzen 7 7445HS, 15 GB RAM, NVIDIA RTX 3050 Laptop (4 GB).")
story.append(table([["Measurement", "Result"],
                    ["Speech-to-text accuracy (20 noisy clips)", "Whisper 19/20 vs Google 9/20"],
                    ["Whisper time per command", "0.14 s on GPU"],
                    ["Local AI reply (model loaded)", "0.3\u20131.5 s; first load hidden behind the greeting"],
                    ["Keyword fast-path command", "under 0.01 s of thinking"],
                    ["\u201cYes, sir?\u201d (cached voice)", "~1.5 s including the echo pause (was 3.2 s)"],
                    ["Spotify search-and-play", "~3.5 s"],
                    ["File search (Windows index)", "0.0\u20130.4 s"],
                    ["GPU memory in use (AI + Whisper)", "~2.5 of 4 GB"],
                    ["Wake word, room noise only", "peak score 0.004 (wakes at 0.5)"],
                    ["Jarvis.exe size", "8.9 MB"]],
                   [CW * 0.55, CW * 0.45]))

# 13
story += section(13, "Problems solved", "Real issues found while building and testing, and how each was fixed.")
story.append(table([["Problem", "Cause", "Fix"],
                    ["PyAudio wouldn't install", "No Python 3.14 build", "sounddevice instead"],
                    ["qwen3 took 10+ s per reply", "Writes long reasoning first", "qwen2.5:3b, 100% on GPU"],
                    ["\u201cyes\u201d to WhatsApp ignored", "Google drops single words; JARVIS heard its own echo", "\u201cyes please\u201d, echo pause, keep listening; later Whisper"],
                    ["Wrong Spotify song played", "Pressed the previous search's result", "Wait until the search box shows the new search"],
                    ["Voice silent after speed-up", "DirectSound plays nothing on this PC", "Default audio path, verified via Stereo Mix"],
                    ["\u201cChrome maximized\u201d but nothing", "Old JARVIS copy; AI faked it", "Window skill + honesty guards + one-copy lock"],
                    ["JARVIS woke itself up", "Greeting said \u201cHey Jarvis\u201d", "New greeting + 0.6 s echo skip"],
                    ["Missed commands with music on", "Loudness threshold drifted up", "Silero VAD + music ducking"],
                    ["\u201copen plan.md\u201d opened a website", ".md is a web domain", "A file with that exact name wins"],
                    ["\u201cexit chrome\u201d quit JARVIS", "Any sentence with \u201cexit\u201d quit", "Only a lone goodbye/exit quits"],
                    ["Screenshots failed", "Pillow missing (test had faked it)", "Installed Pillow + pyscreeze"]],
                   [44 * mm, 52 * mm, CW - 96 * mm]))
story.append(PageBreak())

# 14
story += section(14, "Setup, configuration & rebuild")
story.append(P("Install from scratch", s_h2))
story.append(code(
    "# 1. Python 3.14 (python.org) and Ollama (ollama.com)\n"
    "python -m venv .venv\n"
    ".\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt\n"
    "ollama pull qwen2.5:3b\n"
    "\n"
    "# 2. Contacts: copy memory\\contacts.example.json to memory\\contacts.json\n"
    "# 3. Build the launcher and start\n"
    ".\\build_exe.ps1\n"
    ".\\Jarvis.exe            # or: .\\.venv\\Scripts\\python.exe main.py (with a terminal)"))
story.append(P("The Whisper model (~480 MB) downloads into models/ on first start.", s_small))
story.append(P("Key settings in config.py", s_h2))
story.append(table([["Setting", "Default", "What it changes"],
                    ["BRAIN", "\"local\"", "\"local\" (Ollama), \"claude\" (API key), \"keywords\" (patterns only)"],
                    ["LOCAL_MODEL", "\"qwen2.5:3b\"", "Ollama model used by the local brain"],
                    ["SPEECH_ENGINE / WHISPER_MODEL", "\"whisper\" / \"small.en\"", "Offline Whisper or online Google; Whisper size"],
                    ["NEURAL_VOICE", "\"en-GB-SoniaNeural\"", "JARVIS's voice (USE_NEURAL_VOICE=False for offline Zira)"],
                    ["WAKE_WORD_THRESHOLD / WAKE_NEAR_MISS", "0.5 / 0.1", "Wake sensitivity; near misses double-checked by Whisper"],
                    ["SILENCE_TO_STOP", "1.0 s", "Pause length that ends your sentence"],
                    ["FOLLOW_UP_SECONDS", "5", "How long JARVIS waits for a follow-up"],
                    ["DUCK_MUSIC / DUCK_LEVEL", "True / 0.2", "Turn other apps down while listening"],
                    ["DEFAULT_MUSIC_APP", "\"spotify\"", "Where \u201cplay &lt;song&gt;\u201d goes"],
                    ["YOUTUBE_IN_APP", "True", "YouTube in its app instead of the browser"],
                    ["WHATSAPP_WAIT_SECONDS", "5", "Wait before pressing Enter in WhatsApp"],
                    ["USER_TITLE", "\"sir\"", "How JARVIS addresses you"]],
                   [52 * mm, 36 * mm, CW - 88 * mm]))
story.append(P("Adding a new skill", s_h2))
story.append(P("1. Write a function in <b>skills/</b> that does the job and returns a short sentence.  "
               "2. Add a wrapper with a clear docstring in <b>brain/tools.py</b> and list it in TOOLS (the AI can now use it).  "
               "3. Optionally add a pattern in <b>brain/keywords.py</b> for instant, exact matching.  4. Restart JARVIS."))

# 15
story.append(PageBreak())
story += section(15, "Limits & roadmap")
story.append(table([["Known limit", "Notes"],
                    ["Small local AI", "Qwen 2.5 3B can get facts wrong (\u201cAustralia won the 2011 World Cup\u201d). The Claude brain fixes this."],
                    ["Spotify depends on its button names", "A big Spotify redesign could break auto-play; JARVIS then leaves the search open."],
                    ["WhatsApp presses Enter after 5 s", "If WhatsApp isn't in front by then, Enter lands elsewhere."],
                    ["Neural voice needs internet", "Falls back to the offline Zira voice."],
                    ["Free Spotify accounts", "Ads may play before the song."]],
                   [58 * mm, CW - 58 * mm]))
story.append(Spacer(1, 6))
story.append(table([["Idea", "What it would add"],
                    ["File actions with a yes/no check", "Delete (to Recycle Bin), move, rename by voice"],
                    ["Reminders and timers", "\u201cRemind me to call Mum at 7\u201d"],
                    ["Claude brain", "Better answers and reasoning with an API key"],
                    ["Custom wake word", "Train openWakeWord on your own voice for even better wake-ups"]],
                   [58 * mm, CW - 58 * mm]))

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                        topMargin=20 * mm, bottomMargin=18 * mm, title="JARVIS Blueprint",
                        author="JARVIS project", subject="Technical blueprint of the JARVIS voice assistant")
doc.build(story, onFirstPage=cover, onLaterPages=page)
print("saved", OUT)
