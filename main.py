import pyttsx3
import speech_recognition as sr
import re
import threading
import time
import webbrowser
from flask import Flask, render_template
from flask_socketio import SocketIO, emit

# ----------------- Flask + SocketIO setup -----------------
app = Flask(__name__, template_folder="templates")
socketio = SocketIO(app, cors_allowed_origins="*")

# ----------------- Global variables -----------------
listening = False
speaking = False
running = True
engine = pyttsx3.init()

# ----------------- Text-to-Speech -----------------
def speak(text):
    """Convert text to speech safely."""
    global speaking
    if not text:
        return
    try:
        speaking = True
        socketio.emit("state", {"status": f"Charlie: {text}"})
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"Speech Error: {e}")
    finally:
        speaking = False

# ----------------- Voice Recognition Loop -----------------
def listen_command():
    """Continuously listen for commands."""
    global listening, running
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    with mic as source:
        recognizer.adjust_for_ambient_noise(source)

    while running:
        if not listening:
            time.sleep(0.2)
            continue
        try:
            with mic as source:
                print("🎧 Listening...")
                socketio.emit("state", {"status": "🎧 Listening..."})
                audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)

            command = recognizer.recognize_google(audio).lower()
            print(f"You said: {command}")
            handle_command(command)

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            print(f"Listening error: {e}")

# ----------------- Command Handling -----------------
def handle_command(command):
    """Main command processor."""
    global listening, running, speaking

    # Stop Charlie mid-speech
    if "stop stop charlie" in command:
        if speaking:
            engine.stop()
        speak("Ok, I am listening.")
        listening = True
        return

    # Exit / shutdown
    if "exit" in command or "quit" in command:
        speak("Ok boss, have a good day.")
        socketio.emit("shutdown", {"message": "Charlie stopped. Goodbye!"})
        running = False
        listening = False
        engine.stop()
        socketio.stop()
        return

    # Activation command
    if "hello charlie" in command:
        speak("I am listening. How can I assist you?")
        listening = True
        return

    # Example commands
    elif "play" in command:
        song = re.sub(r'\bplay\b', '', command).strip()
        if song:
            speak(f"Playing {song} on YouTube.")
        else:
            speak("Please tell me the song name.")
    elif "open" in command:
        app_name = re.sub(r'\bopen\b', '', command).strip()
        speak(f"Opening {app_name}.")
    else:
        speak("I'm not sure about that, boss.")

# ----------------- Flask Routes -----------------
@app.route("/")
def home():
    return render_template("ani.html")

# ----------------- SocketIO Events -----------------
@socketio.on("start_assistant")
def start_assistant():
    global listening
    listening = True
    speak("Hi boss, I am Charlie.")  # Intro line
    speak("Say 'hello Charlie' to begin.")
    emit("state", {"status": "Charlie is ready!"})

@socketio.on("stop_assistant")
def stop_assistant():
    global listening
    listening = False
    engine.stop()
    emit("state", {"status": "Charlie stopped listening."})

# ----------------- Main Entry Point -----------------
if __name__ == "__main__":
    listener_thread = threading.Thread(target=listen_command)
    listener_thread.daemon = True
    listener_thread.start()

    # Auto-open browser
    port = 5000
    url = f"http://127.0.0.1:{port}"
    webbrowser.open(url)

    socketio.run(app, host="127.0.0.1", port=port, debug=False)
