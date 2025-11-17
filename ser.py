import asyncio
asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from flask import Flask, send_file
from flask_socketio import SocketIO
import threading
import webbrowser
import os
import time
from assistant_core import listen, process_command, stop_current_speech, respond ,speak_and_wait ,_speak_async

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

is_listening = False
startup_done = False

@app.route("/")
def home():
    return send_file("ani.html")


def run_assistant():
    global is_listening, startup_done

    # Wait until startup + intro are done
    while not startup_done:
        time.sleep(0.3)

    respond("Boss, I am listening.")
    socketio.emit("state", {"status": "Boss, I am listening."})
    is_listening = True

    while True:
        if not is_listening:
            time.sleep(0.3)
            continue

        command = listen()
        if not command:
            continue

        command = command.lower().strip()
        print(f"Command received: {command}")

        # STOP SPEECH
        if command in ["stop", "stop charlie"]:
            stop_current_speech()
            respond("Okay boss, I am listening.")
            socketio.emit("state", {"status": "Speech interrupted. Back to listening."})
            continue

        # EXIT / QUIT
        if command in ["exit", "quit"]:
            stop_current_speech()
            farewell = "Okay boss, have a great day."
            socketio.emit("shutdown", {"message": "Charlie is shutting down."})
            speak_and_wait(farewell)

            try:
                import pygame
                shutdown_path = os.path.join("sounds", "shutdown.mp3")
                if os.path.exists(shutdown_path):
                    pygame.mixer.init()
                    pygame.mixer.music.load(shutdown_path)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                    pygame.mixer.quit()
            except Exception as e:
                print(f"Shutdown sound error: {e}")
            os._exit(0)

        # NORMAL COMMAND PROCESS
        try:
            reply = process_command(command)
            if reply:
                print(f"Reply: {reply}")
                socketio.emit("state", {"status": f"Reply: {reply}"})
            else:
                socketio.emit("state", {"status": "No reply generated."})
        except Exception as e:
            print(f"Error in processing command: {e}")
            socketio.emit("state", {"status": f"Error: {e}"})



@socketio.on("startup_complete")
def handle_startup_complete(data=None):
    global startup_done
    startup_done = True
    socketio.emit("state", {"status": "Startup sequence completed."})


@socketio.on("stop_assistant")
def handle_stop_assistant():
    global is_listening
    stop_current_speech()
    is_listening = False
    socketio.emit("state", {"status": "Listening stopped."})


if __name__ == "__main__":
    threading.Thread(target=run_assistant, daemon=True).start()
    port = 5000
    webbrowser.open(f"http://127.0.0.1:{port}")
    socketio.run(app, host="127.0.0.1", port=port)
