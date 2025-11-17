import tkinter as tk
from tkinter import scrolledtext
import threading
from assistant_core import process_command, listen, speak, close_speech_engine,ma_b

# ---------------- GUI SETUP ----------------
root = tk.Tk()
root.title("🎙️ Charlie Voice Assistant")
root.geometry("600x400")
root.config(bg="#202020")

log_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=70, height=15,
                                     bg="#111", fg="white", font=("Consolas", 10))
log_area.pack(padx=10, pady=10)
log_area.config(state=tk.DISABLED)

def log_message(text):
    log_area.config(state=tk.NORMAL)
    log_area.insert(tk.END, text + "\n")
    log_area.yview(tk.END)
    log_area.config(state=tk.DISABLED)

def send_command():
    """Handle manual command input from user."""
    command = command_entry.get().strip()
    if command:
        log_message(f"🧠 You: {command}")
        command_entry.delete(0, tk.END)
        response = process_command(command)
        if response:
            log_message(f"🤖 Assistant: {response}")
            # ❌ Removed speak(response) — respond() inside process_command already speaks


def voice_loop():
    """Continuously listen for voice commands."""
    global listening
    while listening:
        command = listen()
        if command:
            log_message(f"🧠 You said: {command}")
            response = process_command(command)
            if response:
                log_message(f"🤖 Assistant: {response}")
                # ❌ Removed speak(response) — avoid double audio


def start_assistant():
    """Start listening in a separate thread."""
    global listening
    if not listening:
        listening = True
        threading.Thread(target=voice_loop, daemon=True).start()
        intro = introduce_assistant()
        log_message(f"Assistant: {intro}")
        # ❌ Removed speak(intro) — introduce_assistant() already speaks
    else:
        log_message("⚙️ Already running.")


def stop_assistant():
    """Stop listening."""
    global listening
    listening = False
    bye = ma_b()
    log_message(f"🛑 {bye}")
    # ❌ Removed speak(bye) — ma_b() already speaks


# ---------------- GUI COMPONENTS ----------------
command_frame = tk.Frame(root, bg="#202020")
command_frame.pack(pady=5)

command_entry = tk.Entry(command_frame, width=50, font=("Consolas", 11))
command_entry.pack(side=tk.LEFT, padx=5)

send_button = tk.Button(command_frame, text="Send", command=send_command,
                        bg="#007ACC", fg="white")
send_button.pack(side=tk.LEFT, padx=5)

control_frame = tk.Frame(root, bg="#202020")
control_frame.pack(pady=10)

listening = False

start_button = tk.Button(control_frame, text="▶ Start Assistant",
                         command=start_assistant, bg="#28A745", fg="white")
start_button.pack(side=tk.LEFT, padx=10)

stop_button = tk.Button(control_frame, text="⏹ Stop Assistant",
                        command=stop_assistant, bg="#DC3545", fg="white")
stop_button.pack(side=tk.LEFT, padx=10)

def on_close():
    stop_assistant()
    close_speech_engine()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()
