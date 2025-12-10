#!/usr/bin/env python3
"""
app.py — Combined Jarvis Voice Assistant + Flask Web UI (ONE FILE ONLY)
- Voice assistant runs in a background thread
- Flask web UI runs on main thread
- home.html is served from /templates/home.html
"""

import os
os.environ["PYWHATKIT_NO_CONNECTION_CHECK"] = "1"

import re
import time
import threading
import datetime
import traceback
import webbrowser
import random

# ----- Optional libraries -----
try: import pyttsx3
except: pyttsx3 = None

try: import speech_recognition as sr
except: sr = None

try: import wikipedia
except: wikipedia = None

try: import pywhatkit
except: pywhatkit = None

try: import pyautogui
except: pyautogui = None

try: import pyperclip
except: pyperclip = None

# ----- Flask -----
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS  # Add this import

# ----- Gemini -----
try:
    from google import genai
except:
    genai = None


# =====================
# CONFIG
# =====================

GEMINI_API_KEY = "AIzaSyB_LWONp8TwchlnceHPaCDvW6vdIhXmgEk"   # <-- REPLACE WITH YOUR KEY

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
]

EDGE_PATHS = [
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
]

# Local Music Folder (change the path)
MUSIC_DIR = r"C:\Users\Public\Music"

# Installed Apps
APPS = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "calculator": "calc.exe",
    "notepad": "notepad.exe",
    "vs code": r"C:\Users\YourName\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "cmd": "cmd.exe",
    "explorer": "explorer.exe"
}


# =====================
# UTILITIES
# =====================

def open_url(url):
    import webbrowser
    for p in CHROME_PATHS:
        if os.path.exists(p):
            webbrowser.register('chrome_custom', None, webbrowser.BackgroundBrowser(p))
            webbrowser.get('chrome_custom').open(url)
            return
    for p in EDGE_PATHS:
        if os.path.exists(p):
            webbrowser.register('edge_custom', None, webbrowser.BackgroundBrowser(p))
            webbrowser.get('edge_custom').open(url)
            return
    webbrowser.open(url)


def clean_text(txt, max_len=350):
    if not txt:
        return ""
    txt = txt.strip()
    for bad in ["**", "*", "#", "sir", "Sir"]:
        txt = txt.replace(bad, "")
    return txt[:max_len]


# =====================
# NEW HELPER FUNCTIONS
# =====================

# --- Write Email ---
def write_email(prompt):
    base = (
        "Write a professional email in simple English. "
        "No emojis, no markdown. Only plain text.\n"
        f"Email request: {prompt}"
    )
    return ask_gemini(base)

# --- Volume ---
def increase_volume():
    if pyautogui:
        for _ in range(5):
            pyautogui.press("volumeup")

def decrease_volume():
    if pyautogui:
        for _ in range(5):
            pyautogui.press("volumedown")

# --- Screenshot ---
def take_screenshot():
    if pyautogui:
        f = f"screenshot_{int(time.time())}.png"
        pyautogui.screenshot(f)
        return f
    return None

# --- Local Music ---
def play_local_music():
    try:
        if not os.path.exists(MUSIC_DIR):
            return None
        songs = [s for s in os.listdir(MUSIC_DIR) if s.endswith(".mp3")]
        if not songs:
            return None
        song = random.choice(songs)
        os.startfile(os.path.join(MUSIC_DIR, song))
        return song
    except:
        return None


# =====================
# AI — GEMINI + WIKIPEDIA
# =====================

def ask_gemini(question):
    if genai is None:
        return None
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            "Answer naturally in one or two short sentences. "
            "No emojis or markdown.\nQ: " + question
        )
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        if hasattr(res, "text") and res.text:
            return clean_text(res.text)

        # Alternate response formats
        try:
            return clean_text(res.candidates[0].content.parts[0].text)
        except:
            try:
                return clean_text(res.output[0].content[0].text)
            except:
                return None

    except Exception as e:
        print("Gemini error:", e)
        return None


def ask_wikipedia(question):
    if wikipedia is None:
        return None
    try:
        q = re.sub(
            r"^(who is|what is|define|tell me about|explain)\s+",
            "",
            question,
            flags=re.I
        ).strip()
        return wikipedia.summary(q, sentences=2)
    except:
        return None


def ask_any_ai(text):
    g = ask_gemini(text)
    if g:
        return g
    w = ask_wikipedia(text)
    if w:
        return w
    return "I cannot reach any AI service right now."


# =====================
# VOICE ENGINE
# =====================

_voice_engine = None

def speak(msg):
    global _voice_engine
    msg = str(msg).strip()
    print("Jarvis:", msg)

    if pyttsx3 is None:
        return

    if _voice_engine is None:
        try:
            _voice_engine = pyttsx3.init("sapi5")
            _voice_engine.setProperty("rate", 150)
        except:
            return

    try:
        _voice_engine.say(msg)
        _voice_engine.runAndWait()
    except:
        pass


# =====================
# MICROPHONE
# =====================

def listen():
    if sr is None:
        return "none"

    r = sr.Recognizer()
    with sr.Microphone() as source:
        try:
            r.adjust_for_ambient_noise(source, duration=0.4)
            audio = r.listen(source, phrase_time_limit=8)
            text = r.recognize_google(audio, language="en-in")
            print("You said:", text)
            return text.lower()
        except:
            return "none"


# =====================
# YOUTUBE Helper
# =====================

def force_youtube_play():
    if pyautogui is None:
        return
    try:
        time.sleep(2)
        w, h = pyautogui.size()
        pyautogui.click(w//2, h//2)
    except:
        pass


# =====================
# VOICE ASSISTANT LOOP (runs in background)
# =====================

def jarvis_voice_loop():
    speak("Jarvis voice assistant activated.")

    while True:
        query = listen()
        if query == "none":
            continue

        q = query.strip().lower()

        if q in ["exit", "stop jarvis", "bye"]:
            speak("Shutting down voice assistant.")
            break

        # --------------------
        # NEW FEATURES ADDED
        # --------------------

        # GOOGLE SEARCH
        if "search" in q:
            term = q.replace("search", "").strip()
            speak("Searching " + term)
            open_url(f"https://www.google.com/search?q={term}")
            continue

        # OPEN WEBSITES
        sites = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "github": "https://github.com",
            "gmail": "https://mail.google.com",
            "stackoverflow": "https://stackoverflow.com"
        }
        for name, link in sites.items():
            if f"open {name}" in q:
                speak(f"Opening {name}")
                open_url(link)
                continue

        # OPEN APPS
        for app, path in APPS.items():
            if f"open {app}" in q:
                speak(f"Opening {app}")
                try:
                    os.startfile(path)
                except:
                    os.system(path)
                continue

        # MAIL WRITING
        if "write an email" in q or "write a mail" in q:
            speak("Tell me the mail details.")
            details = listen()
            mail_text = write_email(details)
            speak("Here is the email.")
            print("\n------ EMAIL DRAFT ------\n", mail_text, "\n-------------------------\n")
            continue

        # TIME & DATE
        if "time" in q:
            speak(datetime.datetime.now().strftime("The time is %I:%M %p"))
            continue

        if "date" in q:
            speak(datetime.datetime.now().strftime("Today is %d %B %Y"))
            continue

        # PLAY LOCAL MUSIC
        if "play music" in q:
            song = play_local_music()
            if song:
                speak("Playing music from local folder.")
            else:
                speak("No music found.")
            continue

        # VOLUME
        if "increase volume" in q:
            increase_volume()
            speak("Volume increased.")
            continue

        if "decrease volume" in q:
            decrease_volume()
            speak("Volume decreased.")
            continue

        # SCREENSHOT
        if "screenshot" in q or "take screenshot" in q:
            f = take_screenshot()
            speak("Screenshot saved on your system.")
            continue

        # --------------------
        # EXISTING FEATURES
        # --------------------

        # AI Q&A
        if ("what is" in q and len(q.split()) > 2) or ("who is" in q and len(q.split()) > 2):
            speak(ask_any_ai(q))
            continue

        # music
        if "play" in q:
            song = q.replace("play", "").strip()
            speak("Playing " + song)
            if pywhatkit:
                pywhatkit.playonyt(song)
            else:
                open_url("https://www.youtube.com/results?search_query=" + song)
            force_youtube_play()
            continue

        # default AI
        speak(ask_any_ai(q))


# =====================
# FLASK SERVER
# =====================

app = Flask(__name__)
CORS(app)  # Add this to handle CORS issues

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/process", methods=["POST"])
def process_route():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"reply": "No data received"}), 400
            
        text = data.get("command", "")
        if not text:
            return jsonify({"reply": "No command received"}), 400
            
        print(f"Received command: {text}")
        reply = ask_any_ai(text)
        return jsonify({"reply": reply})
    except Exception as e:
        print(f"Error in process_route: {e}")
        return jsonify({"reply": "Error processing your request"}), 500


# =====================
# MAIN ENTRY
# =====================

if __name__ == "__main__":
    print("Starting Jarvis voice thread...")
    # Start voice thread only if speech recognition is available
    if sr is not None:
        threading.Thread(target=jarvis_voice_loop, daemon=True).start()
    else:
        print("Speech recognition not available - voice assistant disabled")

    print("Flask running at http://127.0.0.1:5000")
    print("Open your browser and go to: http://127.0.0.1:5000")
    app.run(port=5000, debug=True, use_reloader=False)
