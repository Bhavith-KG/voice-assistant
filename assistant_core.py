
import speech_recognition as sr
from datetime import datetime
import requests
import wikipedia
import re
import time
import os
import threading
import asyncio
import edge_tts

import pygame

from dotenv import load_dotenv
import subprocess
import platform
import webbrowser
import urllib.parse
import sys

# Load environment variables
load_dotenv()
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

# --- Globals for control ---
stop_speaking_flag = False
shutdown_flag = False

# --- Initialize pygame safely ---
os.environ["SDL_AUDIODRIVER"] = "directsound"

# ---------------- SPEECH HELPERS ----------------
def clean_text_for_speech(text):
    cleaned = re.sub(r'[^\w\s]', '', text)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def stop_current_speech():
    """Stop ongoing speech immediately."""
    global stop_speaking_flag
    stop_speaking_flag = True
    try:
        pygame.mixer.stop()
        pygame.mixer.quit()
    except Exception:
        pass

import pygame
pygame.mixer.init()

import asyncio
import edge_tts
import threading
import tempfile
import pygame
import os
import re

# =======================
# VOICE & CONTROL SETTINGS
# =======================
VOICE = "en-IN-NeerjaNeural"  # Indian English female voice
stop_speaking_flag = False     # Global flag to stop playback


# -----------------------
# TEXT CLEANUP
# -----------------------
def clean_text_for_speech(text):
    """
    Cleans text so TTS sounds natural.
    Removes punctuation, emojis, URLs, symbols, and formats numbers.
    """
    if not text:
        return ""

    # Remove URLs
    text = re.sub(r'http\S+|www\.\S+', '', text)

    # Remove emojis and non-ASCII characters
    text = text.encode('ascii', 'ignore').decode()

    # Replace common abbreviations
    text = text.replace("&", " and ")
    text = text.replace("%", " percent ")
    text = text.replace("+", " plus ")

    # Remove punctuation
    text = re.sub(r'[^\w\s]', ' ', text)

    # Add space between numbers and letters (e.g., "10AM" -> "10 AM")
    text = re.sub(r'(?<=\d)(?=[A-Za-z])', ' ', text)

    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()

    return text

# -----------------------
# ASYNC SPEECH FUNCTION
# -----------------------
async def _speak_async(text):
    """Fast TTS using edge-tts and pygame playback (tempfile method)."""
    global stop_speaking_flag
    stop_speaking_flag = False

    if not text:
        return

    try:
        # Create temporary MP3 file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            path = tmp_file.name

        communicate = edge_tts.Communicate(text, voice=VOICE)
        await communicate.save(path)

        # Initialize mixer safely
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(path)
        pygame.mixer.music.play()

        # Wait until playback finishes or stop flag is triggered
        while pygame.mixer.music.get_busy():
            if stop_speaking_flag:
                pygame.mixer.music.stop()
                break
            await asyncio.sleep(0.1)

        pygame.mixer.music.unload()
        pygame.mixer.quit()
        os.remove(path)

    except Exception as e:
        print(f"TTS Error: {e}")



def speak_and_wait(text):
    if not text:
        return
    try:
        cleaned = clean_text_for_speech(text)
        asyncio.run(_speak_async(cleaned))
    except Exception as e:
        print(f"TTS Shutdown Error: {e}")





# -----------------------
# STOP SPEECH IMMEDIATELY
# -----------------------
def stop_current_speech():
    """Stop current playback instantly."""
    global stop_speaking_flag
    stop_speaking_flag = True
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        pygame.mixer.quit()
    except Exception as e:
        print(f"Stop speech error: {e}")


# -----------------------
# RESPOND FUNCTION
# -----------------------
def respond(text):
    """Speak text asynchronously (non-blocking)"""
    if text:
        cleaned = clean_text_for_speech(text)
        print(f"\nCharlie: {cleaned}\n")
        threading.Thread(
            target=lambda: asyncio.run(_speak_async(cleaned)),
            daemon=True
        ).start()






# ---------------- INTRO ----------------
def introduce_assistant():
    text = "Hi boss, it's me Charlie. Need any help?"
    respond(text)
    return text


# ---------------- LISTENING ----------------
def listen():
    """Listen for a voice command."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        audio = recognizer.listen(source)

    try:
        command = recognizer.recognize_google(audio)
        command = command.lower()
        print(f"You said: {command}")

        # 🔹 Handle interrupt commands immediately
        if any(word in command for word in ["stop", "stop charlie", "ok stop"]):
            stop_current_speech()
            respond("Okay, I am listening.")
            return None

        if any(word in command for word in ["exit", "quit", "stop listening"]):
            stop_current_speech()
            respond("Okay boss, have a good day.")
            time.sleep(2)
            os._exit(0)  # 🔥 Full program shutdown
            return None

        return command

    except Exception:
        return None


# ---------------- FEATURES ----------------
def get_weather(city):
    API_KEY = "d0b96cb29976f9c8f469d6d33ae8bcfa"
    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
    url = f"{BASE_URL}?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(url).json()
    if response.get("cod") == 200:
        temp = response["main"]["temp"]
        desc = response["weather"][0]["description"]
        report = f"The temperature in {city} is {temp} degrees Celsius with {desc}."
        respond(report)
        return report
    else:
        respond("City not found.")
        return "City not found."


def get_wikipedia_summary(subject):
    try:
        summary = wikipedia.summary(subject, sentences=2)
        respond(summary)
        return summary
    except:
        respond("I couldn't find information on that topic.")
        return "I couldn't find information on that topic."


def ask_deepseek(prompt):
    try:
        key = DEEPSEEK_API_KEY
        if not key:
            respond("DeepSeek API key missing.")
            return "Missing key."

        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        data = {
            "model": "deepseek/deepseek-chat",
            "messages": [
                {"role": "system", "content": "You are a helpful voice assistant."},
                {"role": "user", "content": prompt},
            ],
        }
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        reply = result["choices"][0]["message"]["content"].strip()
        respond(reply)
        return reply
    except Exception as e:
        msg = f"Error: {e}"
        respond(msg)
        return msg


def open_application(app_name):
    app_name = app_name.lower()
    if platform.system() == "Windows":
        if "chrome" in app_name:
            respond("Opening Chrome.")
            webbrowser.open(r"C:\\Users\\K G Bhavith\\Desktop\\Bhavith - Chrome.lnk")
            return "Opening Chrome"
        elif "notepad" in app_name:
            subprocess.Popen("notepad.exe")
            respond("Opening Notepad.")
            return "Opening Notepad"
        elif "spotify" in app_name:
            webbrowser.open(r"C:\\Users\\K G Bhavith\\Desktop\\Spotify.lnk")
            respond("Opening Spotify.")
            return "Opening Spotify"
        else:
            msg = f"I don’t know how to open {app_name} yet."
            respond(msg)
            return msg


def play_song(command):
    try:
        song_name = command.lower().replace("play", "").strip()
        if not song_name:
            return "Please specify a song."
        song_name = re.sub(r'\bsong\b', '', song_name).strip()
        query = urllib.parse.quote(song_name)
        search_url = f"https://www.youtube.com/results?search_query={query}"
        response = requests.get(search_url).text
        video_ids = re.findall(r"watch\?v=(\S{11})", response)
        if video_ids:
            first_video_url = f"https://www.youtube.com/watch?v={video_ids[0]}"
            webbrowser.open(first_video_url)
            return f"Playing {song_name} on YouTube."
        else:
            return f"Couldn't find {song_name}."
    except Exception as e:
        return f"Error: {e}"


# ---------------- COMMAND PROCESSING ----------------
def process_command(command):
    if not command:
        return None

    command = command.lower()

    if 'time' in command:
        current_time = datetime.now().strftime('%H:%M')
        respond(f"The time is {current_time}.")
        return f"Time: {current_time}"

    elif 'date' in command:
        current_date = datetime.now().strftime('%Y-%m-%d')
        respond(f"Today's date is {current_date}.")
        return f"Date: {current_date}"

    elif 'weather' in command:
        match = re.search(r'weather in ([a-zA-Z\s]+)', command)
        if match:
            return get_weather(match.group(1).strip())
        respond("Please specify a city.")
        return "City not specified."

    elif any(word in command for word in ['wikipedia', 'tell me about', 'what is']):
        subject = re.search(r'(wikipedia|tell me about|what is)\s+(.+)', command)
        if subject:
            return get_wikipedia_summary(subject.group(2).strip())
        respond("Please specify a topic.")
        return "Topic not specified."

    elif 'play' in command:
        result = play_song(command)
        respond(result)
        return result

    

    elif 'open' in command:
        match = re.search(r'open (.+)', command)
        if match:
            app_name = match.group(1).strip()
            result = open_application(app_name)
            respond(result)
            return result
        respond("Please tell me which app to open.")
        return "App not specified."

    elif any(word in command for word in ['exit', 'quit', 'stop listening']):
        stop_current_speech()
        respond("Okay boss, have a good day.")
        time.sleep(2)
        os._exit(0)

    else:
        return ask_deepseek(command)
