import sys
import os
import datetime
import struct
import threading
import queue
import webbrowser
import math

import pyttsx3
import speech_recognition as sr
import wikipedia
import pvporcupine
import pyaudio

import tkinter as tk
import customtkinter as ctk


# -----------------------------
# Speech + TTS utilities
# -----------------------------
engine = pyttsx3.init('sapi5')
voices = engine.getProperty('voices')


def speak(text):
    engine.setProperty('voice', voices[0].id)
    engine.say(text)
    engine.runAndWait()


def wish_me():
    hour = int(datetime.datetime.now().hour)
    if 0 <= hour < 12:
        speak("Good Morning!")
    elif 12 <= hour < 18:
        speak("Good Afternoon!")
    else:
        speak("Good Evening!")
    speak("I am Jarvis")


def recognize_once() -> str:
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.pause_threshold = 1
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)
    try:
        return recognizer.recognize_google(audio, language='en-in')
    except Exception:
        return "None"


# -----------------------------
# Command handling
# -----------------------------
def handle_command(query: str) -> str:
    q = query.lower().strip()
    if q == "none" or q == "":
        speak("Sorry, I did not understand that.")
        return "Unrecognized"

    if 'wikipedia' in q:
        speak("Searching Wikipedia...")
        topic = q.replace("wikipedia", "").strip()
        try:
            results = wikipedia.summary(topic, sentences=1)
            speak("According to Wikipedia")
            return results
        except Exception:
            return "No Wikipedia result found."

    if 'open youtube' in q:
        speak("Opening YouTube...")
        webbrowser.open("https://www.youtube.com")
        return "Opened YouTube"

    if 'play' in q and 'on youtube' in q:
        video = q.replace("play", "").replace("on youtube", "").strip()
        if video:
            try:
                import pywhatkit
                speak(f"Searching YouTube for {video}")
                pywhatkit.playonyt(video)
                return f"Playing {video} on YouTube"
            except Exception:
                return "Could not play on YouTube."
        return "Please specify a video to play."

    if 'open google' in q:
        speak("Opening Google...")
        webbrowser.open("https://www.google.com")
        return "Opened Google"

    if 'netflix' in q:
        speak("Opening Netflix...")
        webbrowser.open("https://www.netflix.com")
        return "Opened Netflix"

    if 'spotify' in q:
        os.system("start spotify")
        speak("Playing music on Spotify...")
        return "Opened Spotify"

    if 'open linkedin' in q:
        speak("Opening LinkedIn...")
        webbrowser.open("https://www.linkedin.com")
        return "Opened LinkedIn"

    if 'time' in q:
        str_time = datetime.datetime.now().strftime("%H:%M:%S")
        speak(f"The time is {str_time}")
        return f"The time is {str_time}"

    if 'open whatsapp' in q or 'on whatsapp' in q:
        speak("Opening WhatsApp...")
        os.system("start whatsapp:")
        return "Opened WhatsApp"

    if 'exit' in q or 'quit' in q:
        speak("Goodbye! Have a great day!")
        return "__EXIT__"

    return "I'm sorry, I didn't understand that command."


# -----------------------------
# Wake word listener thread
# -----------------------------
class WakeWordListener(threading.Thread):
    def __init__(self, on_detect, log, stop_event: threading.Event):
        super().__init__(daemon=True)
        self.on_detect = on_detect
        self.log = log
        self.stop_event = stop_event
        self.pa = None
        self.stream = None
        self.porcupine = None

    def run(self):
        try:
            self.porcupine = pvporcupine.create(
                access_key="U69Pz0mmNOl9rgeKCHi5znHgTLJvK8PX16dgh+fVSEF0YZNhlgNSaw==",
                keywords=["jarvis"]
            )
            self.pa = pyaudio.PyAudio()
            self.stream = self.pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length
            )

            self.log("Listening for 'Jarvis'...")
            while not self.stop_event.is_set():
                pcm = self.stream.read(self.porcupine.frame_length, exception_on_overflow=False)
                pcm_unpacked = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                keyword_index = self.porcupine.process(pcm_unpacked)
                if keyword_index >= 0:
                    self.on_detect()
        except Exception as e:
            self.log(f"Wake listener error: {e}")
        finally:
            try:
                if self.stream is not None:
                    self.stream.stop_stream()
                    self.stream.close()
                if self.pa is not None:
                    self.pa.terminate()
                if self.porcupine is not None:
                    self.porcupine.delete()
            except Exception:
                pass


# -----------------------------
# GUI Application
# -----------------------------
class JarvisApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Jarvis - Voice Assistant")
        self.geometry("920x600")
        self.minsize(820, 520)

        self.listener_thread = None
        self.listener_stop = threading.Event()
        self.is_listening = False
        self.ui_queue = queue.Queue()

        self._build_ui()
        self._animate_mic()
        self._poll_ui_queue()
        wish_me()

    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_rowconfigure(6, weight=1)

        self.title_label = ctk.CTkLabel(self.sidebar, text="JARVIS", font=("Segoe UI Semibold", 28))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        self.status_label = ctk.CTkLabel(self.sidebar, text="Status: Idle", font=("Segoe UI", 14))
        self.status_label.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="w")

        self.start_btn = ctk.CTkButton(self.sidebar, text="Start Listening", command=self.start_listening)
        self.start_btn.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.stop_btn = ctk.CTkButton(self.sidebar, text="Stop Listening", command=self.stop_listening, fg_color="#444444", hover_color="#333333")
        self.stop_btn.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        self.theme_switch = ctk.CTkSwitch(self.sidebar, text="Light Mode", command=self.toggle_theme)
        self.theme_switch.deselect()
        self.theme_switch.grid(row=4, column=0, padx=20, pady=10, sticky="w")

        self.time_label = ctk.CTkLabel(self.sidebar, text="", font=("Segoe UI", 12))
        self.time_label.grid(row=5, column=0, padx=20, pady=10, sticky="w")
        self._tick_time()

        self.main = ctk.CTkFrame(self)
        self.main.grid(row=0, column=1, sticky="nsew", padx=12, pady=12)
        self.main.grid_rowconfigure(1, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        self.header = ctk.CTkLabel(self.main, text="Enhanced Voice Assistant", font=("Segoe UI", 20))
        self.header.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="w")

        self.tabs = ctk.CTkTabview(self.main)
        self.tabs.grid(row=1, column=0, padx=16, pady=8, sticky="nsew")
        self.tabs.add("Assistant")
        self.tabs.add("Shortcuts")
        self.tabs.add("Settings")
        self.tabs.add("History")
        self.tabs._segmented_button.configure(font=("Segoe UI", 12))

        # Assistant tab
        tab_assistant = self.tabs.tab("Assistant")
        tab_assistant.grid_rowconfigure(1, weight=1)
        tab_assistant.grid_columnconfigure(0, weight=1)

        self.log_box = ctk.CTkTextbox(tab_assistant, wrap="word")
        self.log_box.grid(row=1, column=0, padx=4, pady=4, sticky="nsew")
        self.log_box.insert("end", "Jarvis ready. Click Start or say the wake word when enabled.\n")
        self.log_box.configure(state="disabled")

        bottom = ctk.CTkFrame(tab_assistant)
        bottom.grid(row=2, column=0, sticky="ew", padx=4, pady=(4, 4))
        bottom.grid_columnconfigure(1, weight=1)

        self.mic_canvas = tk.Canvas(bottom, width=56, height=56, bg=self._resolve_canvas_bg(), highlightthickness=0)
        self.mic_canvas.grid(row=0, column=0, padx=(0, 10))
        self._mic_phase = 0.0

        self.manual_entry = ctk.CTkEntry(bottom, placeholder_text="Type a command (e.g., time, open youtube)...")
        self.manual_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10))

        self.send_btn = ctk.CTkButton(bottom, text="Run", command=self.run_manual_command)
        self.send_btn.grid(row=0, column=2)

        # Shortcuts tab
        tab_short = self.tabs.tab("Shortcuts")
        tab_short.grid_columnconfigure((0, 1, 2), weight=1)

        quicks = [
            ("YouTube", lambda: self._quick("open youtube")),
            ("Google", lambda: self._quick("open google")),
            ("Time", lambda: self._quick("time")),
            ("Netflix", lambda: self._quick("netflix")),
            ("LinkedIn", lambda: self._quick("open linkedin")),
            ("Spotify", lambda: self._quick("spotify")),
        ]
        r = c = 0
        for text, cmd in quicks:
            btn = ctk.CTkButton(tab_short, text=text, command=cmd, height=44)
            btn.grid(row=r, column=c, padx=8, pady=8, sticky="ew")
            c += 1
            if c > 2:
                c = 0
                r += 1

        # Settings tab
        tab_settings = self.tabs.tab("Settings")
        tab_settings.grid_columnconfigure(1, weight=1)

        # Appearance
        ctk.CTkLabel(tab_settings, text="Appearance", font=("Segoe UI Semibold", 14)).grid(row=0, column=0, padx=8, pady=(8, 0), sticky="w")
        self.appearance_option = ctk.CTkOptionMenu(tab_settings, values=["Dark", "Light"], command=self._on_appearance_change)
        self.appearance_option.set("Dark")
        self.appearance_option.grid(row=0, column=1, padx=8, pady=(8, 0), sticky="ew")

        # TTS controls
        ctk.CTkLabel(tab_settings, text="Voice", font=("Segoe UI", 12)).grid(row=1, column=0, padx=8, pady=(12, 0), sticky="w")
        self.voice_names = [v.name if hasattr(v, 'name') else f"Voice {i}" for i, v in enumerate(voices)]
        self.voice_menu = ctk.CTkOptionMenu(tab_settings, values=self.voice_names, command=self._on_voice_change)
        self.voice_menu.set(self.voice_names[0] if self.voice_names else "Default")
        self.voice_menu.grid(row=1, column=1, padx=8, pady=(12, 0), sticky="ew")

        ctk.CTkLabel(tab_settings, text="Rate", font=("Segoe UI", 12)).grid(row=2, column=0, padx=8, pady=(12, 0), sticky="w")
        self.rate_slider = ctk.CTkSlider(tab_settings, from_=100, to=250, number_of_steps=150, command=self._on_rate_change)
        self.rate_slider.set(engine.getProperty('rate'))
        self.rate_slider.grid(row=2, column=1, padx=8, pady=(12, 0), sticky="ew")

        ctk.CTkLabel(tab_settings, text="Volume", font=("Segoe UI", 12)).grid(row=3, column=0, padx=8, pady=(12, 0), sticky="w")
        self.volume_slider = ctk.CTkSlider(tab_settings, from_=0.0, to=1.0, number_of_steps=100, command=self._on_volume_change)
        self.volume_slider.set(engine.getProperty('volume'))
        self.volume_slider.grid(row=3, column=1, padx=8, pady=(12, 0), sticky="ew")

        # Wake-word controls
        ctk.CTkLabel(tab_settings, text="Wake Word", font=("Segoe UI Semibold", 14)).grid(row=4, column=0, padx=8, pady=(16, 0), sticky="w")
        self.wake_enable = ctk.CTkSwitch(tab_settings, text="Enable wake word", command=self._on_wake_toggle)
        self.wake_enable.deselect()
        self.wake_enable.grid(row=4, column=1, padx=8, pady=(16, 0), sticky="w")

        ctk.CTkLabel(tab_settings, text="Sensitivity (lower is more sensitive)", font=("Segoe UI", 12)).grid(row=5, column=0, padx=8, pady=(12, 8), sticky="w")
        self.sensitivity_slider = ctk.CTkSlider(tab_settings, from_=0.2, to=0.9, number_of_steps=70)
        self.sensitivity_slider.set(0.5)
        self.sensitivity_slider.grid(row=5, column=1, padx=8, pady=(12, 8), sticky="ew")

        # History tab
        tab_history = self.tabs.tab("History")
        tab_history.grid_rowconfigure(0, weight=1)
        tab_history.grid_columnconfigure(0, weight=1)
        self.history_box = ctk.CTkTextbox(tab_history, wrap="word")
        self.history_box.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self.export_btn = ctk.CTkButton(tab_history, text="Export History", command=self._export_history)
        self.export_btn.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="e")

        # Hotkey
        self.bind_all('<Control-r>', lambda e: self._hotkey_capture())

    def toggle_theme(self):
        if ctk.get_appearance_mode().lower() == "dark":
            ctk.set_appearance_mode("light")
            self.theme_switch.configure(text="Dark Mode")
        else:
            ctk.set_appearance_mode("dark")
            self.theme_switch.configure(text="Light Mode")

    def _on_appearance_change(self, value):
        ctk.set_appearance_mode(value.lower())
        self.mic_canvas.configure(bg=self._resolve_canvas_bg())

    def _on_voice_change(self, value):
        try:
            idx = self.voice_names.index(value)
            engine.setProperty('voice', voices[idx].id)
        except Exception:
            pass

    def _on_rate_change(self, value):
        try:
            engine.setProperty('rate', int(value))
        except Exception:
            pass

    def _on_volume_change(self, value):
        try:
            engine.setProperty('volume', float(value))
        except Exception:
            pass

    def _tick_time(self):
        self.time_label.configure(text=datetime.datetime.now().strftime("%a %d %b • %H:%M"))
        self.after(1000, self._tick_time)

    def log(self, text: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        # Append to history
        self.history_box.insert("end", text + "\n")

    def _poll_ui_queue(self):
        try:
            while True:
                msg = self.ui_queue.get_nowait()
                self.log(msg)
        except queue.Empty:
            pass
        self.after(100, self._poll_ui_queue)

    def _resolve_canvas_bg(self) -> str:
        mode = ctk.get_appearance_mode().lower()
        return "#1e1e1e" if mode == "dark" else "#f5f5f5"

    def _animate_mic(self):
        self.mic_canvas.delete("all")
        w = 56
        h = 56
        cx, cy = w // 2, h // 2
        base_radius = 16
        pulse = 6 if self.is_listening else 2
        self._mic_phase = (self._mic_phase + 0.08) % (2 * 3.1415)
        dynamic = int((1 + (0.6 if self.is_listening else 0.2) * (1 + math.sin(self._mic_phase))) * pulse)
        r = base_radius + dynamic

        self.mic_canvas.configure(bg=self._resolve_canvas_bg())

        self.mic_canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#1f6aa5", width=0)
        self.mic_canvas.create_oval(cx - base_radius, cy - base_radius, cx + base_radius, cy + base_radius, fill="#2fa572", width=0)
        self.after(30, self._animate_mic)

    def start_listening(self):
        if self.is_listening:
            return
        self.is_listening = True
        self.status_label.configure(text="Status: Listening for 'Jarvis'...")
        self.listener_stop.clear()

        def on_detect():
            speak("Yes?")
            self.ui_queue.put("Wake word detected. Listening for command...")
            threading.Thread(target=self._capture_and_execute, daemon=True).start()

        self.listener_thread = WakeWordListener(on_detect=on_detect, log=self.ui_queue.put, stop_event=self.listener_stop)
        self.listener_thread.start()

    def stop_listening(self):
        if not self.is_listening:
            return
        self.is_listening = False
        self.status_label.configure(text="Status: Idle")
        self.listener_stop.set()

    def _on_wake_toggle(self):
        if self.wake_enable.get():
            self.start_listening()
        else:
            self.stop_listening()

    def _capture_and_execute(self):
        query = recognize_once()
        if query and query != "None":
            self.ui_queue.put(f"You: {query}")
        else:
            self.ui_queue.put("Unrecognized speech.")
        result = handle_command(query)
        if result == "__EXIT__":
            self.after(300, self.quit)
            return
        if result:
            self.ui_queue.put(f"Jarvis: {result}")

    def run_manual_command(self):
        query = self.manual_entry.get().strip()
        if not query:
            return
        self.manual_entry.delete(0, "end")
        self.log(f"You: {query}")
        result = handle_command(query)
        if result == "__EXIT__":
            self.after(200, self.quit)
            return
        if result:
            self.log(f"Jarvis: {result}")

    def _quick(self, text_cmd: str):
        self.log(f"You: {text_cmd}")
        result = handle_command(text_cmd)
        if result == "__EXIT__":
            self.after(200, self.quit)
            return
        if result:
            self.log(f"Jarvis: {result}")

    def _export_history(self):
        try:
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"jarvis_history_{ts}.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(self.history_box.get("1.0", "end").strip())
            self.log(f"History exported to {filename}")
        except Exception as e:
            self.log(f"Failed to export history: {e}")

    def _hotkey_capture(self):
        threading.Thread(target=self._capture_and_execute, daemon=True).start()


if __name__ == "__main__":
    app = JarvisApp()
    app.mainloop()