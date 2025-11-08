import pyttsx3
import datetime
import speech_recognition as sr
import wikipedia
import webbrowser
import os
import pvporcupine
import pyaudio
import pywhatkit
import struct
import sys

engine = pyttsx3.init('sapi5')
voices = engine.getProperty('voices')

def speak(audio):
    engine.say(audio)
    engine.runAndWait()
    engine.setProperty('voice', voices[0].id)

def wishMe():
    hour = int(datetime.datetime.now().hour)
    if hour >= 0 and hour < 12:
        speak("Good Morning!")
    elif hour >= 12 and hour < 18:
        speak("Good Afternoon!")
    else:
        speak("Good Evening!")
    speak("I am Jarvis")

def takeCommand():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source)
        try:
            audio = r.listen(source, timeout=5, phrase_time_limit=10)
        except sr.WaitTimeoutError:
            speak("No speech detected. Please try again.")
            return "None"

    try:
        print("Recognizing...")
        query = r.recognize_google(audio, language='en-in')
        print(f"User said: {query}\n")
        return query
    except sr.UnknownValueError:
        speak("Sorry, I did not understand that.")
        print("Sorry, I did not understand that.")
        return "None"
    except sr.RequestError:
        speak("Could not request results from Google Speech Recognition service.")
        print("Service error.")
        return "None"

def handle_jarvis_command():
    query = takeCommand().lower()
    if query == "none":
        return

    if 'wikipedia' in query:
        speak("Searching Wikipedia...")
        query = query.replace("wikipedia", "")
        results = wikipedia.summary(query, sentences=1)
        speak("According to Wikipedia")
        print(results)
        speak(results)

    elif 'open youtube' in query:
        speak("Opening YouTube...")
        webbrowser.open("https://www.youtube.com")

    elif 'play' in query and 'on youtube' in query:
        video = query.replace("play", "").replace("on youtube", "").strip()
        if video:
            speak(f"Searching YouTube for {video}")
            try:
                pywhatkit.playonyt(video)
            except Exception as e:
                speak("Something went wrong while connecting to YouTube.")
        else:
            speak("Please tell me which video to play.")

    elif 'open google' in query:
        speak("Opening Google...")
        webbrowser.open("https://www.google.com")

    elif 'netflix' in query:
        speak("Opening Netflix...")
        webbrowser.open("https://www.netflix.com")

    elif 'spotify' in query:
        os.system("start spotify")
        speak("Playing music on Spotify...")

    elif 'open linkedin' in query:
        speak("Opening LinkedIn...")
        webbrowser.open("https://www.linkedin.com")

    elif 'time' in query:
        strTime = datetime.datetime.now().strftime("%H:%M:%S")
        speak(f"The time is {strTime}")
        print(f"The time is {strTime}")

    elif 'open whatsapp' in query or 'on whatsapp' in query:
        speak("Opening WhatsApp...")
        os.system("start whatsapp:")

    elif 'pause listening' in query or 'stop listening' in query:
        speak("Listening paused. Say 'start listening' to resume.")
        print("Listening paused. Waiting for 'start listening'...")

    elif 'exit' in query or 'quit' in query:
        speak("Goodbye! Have a great day!")
        print("Goodbye! Have a great day!...")
        sys.exit()

    else:
        speak("I'm sorry, I didn't understand that command.")
        print("Unknown command.")

def listen_for_wake_word():
    porcupine = pvporcupine.create(
        access_key="U69Pz0mmNOl9rgeKCHi5znHgTLJvK8PX16dgh+fVSEF0YZNhlgNSaw==",
        keywords=["jarvis"]
    )
    pa = pyaudio.PyAudio()

    audio_stream = pa.open(
        rate=porcupine.sample_rate,
        channels=1,
        format=pyaudio.paInt16,
        input=True,
        frames_per_buffer=porcupine.frame_length
    )

    wishMe()
    print("Listening for wake word 'Jarvis'...")

    try:
        while True:
            pcm = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
            pcm_unpacked = struct.unpack_from("h" * porcupine.frame_length, pcm)

            keyword_index = porcupine.process(pcm_unpacked)
            if keyword_index >= 0:
                speak("Yes?")
                print("Yes? How can I help you?")
                handle_jarvis_command()

    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        audio_stream.stop_stream()
        audio_stream.close()
        pa.terminate()
        porcupine.delete()

if __name__ == "__main__":
    listen_for_wake_word()