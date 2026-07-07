"""
Simple Voice Assistant in Python
--------------------------------
This script implements a basic command-line Voice Assistant that:
1. Records audio from the microphone for 5 seconds and saves it as 'input.wav'.
2. Transcribes the audio into text using Google Speech Recognition (STT).
3. Matches the transcribed text against a set of predefined commands (case-insensitive).
4. Converts the response back to speech using pyttsx3 (TTS) and plays it.
5. Continues executing in a loop until the user says "exit".
"""

import os
import re
import sys
import sounddevice as sd
from scipy.io.wavfile import write
import speech_recognition as sr
import pyttsx3

# Configuration
SAMPLE_RATE = 44100
DURATION = 5
INPUT_FILE = "input.wav"

def record_audio(filename=INPUT_FILE, duration=DURATION, sample_rate=SAMPLE_RATE):
    """Records audio from the microphone and saves it as a WAV file."""
    print("\n[Record] Speak now...")
    print(f"[Record] Recording for {duration} seconds...")
    try:
        # Record mono audio as 16-bit PCM
        audio = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16"
        )
        sd.wait()  # Wait until the recording finishes
        
        # Save recording as a WAV file
        write(filename, sample_rate, audio)
        print(f"[Record] Saved recording to '{filename}'")
        return True
    except Exception as e:
        print(f"[Record] Error recording audio: {e}")
        return False

def speech_to_text(filename=INPUT_FILE):
    """Converts a WAV audio file into text using Google Speech Recognition."""
    recognizer = sr.Recognizer()
    
    if not os.path.exists(filename):
        print(f"[STT] Audio file '{filename}' not found.")
        return ""
        
    try:
        with sr.AudioFile(filename) as source:
            audio_data = recognizer.record(source)
            
        print("[STT] Transcribing audio...")
        text = recognizer.recognize_google(audio_data)
        return text
    except sr.UnknownValueError:
        print("[STT] Google Speech Recognition could not understand the audio.")
        return ""
    except sr.RequestError as e:
        print(f"[STT] Google Speech Recognition service request error: {e}")
        return ""
    except Exception as e:
        print(f"[STT] Error during speech recognition: {e}")
        return ""

def generate_response(text):
    """Generates a response based on predefined rules (case-insensitive)."""
    # Convert to lowercase and strip leading/trailing whitespace
    cleaned = text.lower().strip()
    # Remove common punctuation marks
    cleaned_no_punc = re.sub(r"[^\w\s]", "", cleaned).strip()
    
    if cleaned_no_punc == "hello":
        return "Hello! How can I help you?"
    elif cleaned_no_punc == "how are you":
        return "I'm doing well. Thanks for asking!"
    elif cleaned_no_punc == "what is your name":
        return "I'm your voice assistant."
    elif cleaned_no_punc == "exit":
        return "Goodbye!"
    else:
        return "Sorry, I don't understand."

def text_to_speech(text):
    """Converts the response text to speech and plays it using pyttsx3."""
    print(f"Bot: {text}")
    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
        return True
    except Exception as e:
        print(f"[TTS] Error playing speech response: {e}")
        return False

def main():
    print("=" * 60)
    print("                 SIMPLE PYTHON VOICE ASSISTANT")
    print("=" * 60)
    print("Predefined Commands:")
    print(" - 'hello'")
    print(" - 'how are you'")
    print(" - 'what is your name'")
    print(" - 'exit' (to stop the assistant)")
    print("=" * 60)
    
    while True:
        try:
            # 1. Record 5 seconds of audio
            success = record_audio()
            if not success:
                print("[Error] Audio recording failed. Retrying...")
                continue
                
            # 2. Convert speech to text
            recognized_text = speech_to_text()
            
            # Print recognized text
            print(f"User: {recognized_text if recognized_text else '[No speech detected]'}")
            
            # 3. Generate response
            response = generate_response(recognized_text)
            
            # 4 & 5. Convert response to speech and play it
            text_to_speech(response)
            
            # If user said "exit", terminate loop
            normalized_input = re.sub(r"[^\w\s]", "", recognized_text.lower().strip()).strip()
            if normalized_input == "exit":
                print("\n[System] Exiting. Thank you for using the Voice Assistant!")
                break
                
        except KeyboardInterrupt:
            print("\n[System] Program interrupted by user.")
            break
        except Exception as e:
            print(f"[Error] Unexpected error in main loop: {e}")

if __name__ == "__main__":
    main()
