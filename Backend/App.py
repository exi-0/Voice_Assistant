"""
===========================================================
VOICE ASSISTANT
Microphone -> Speech-to-Text -> Bot Logic -> Offline TTS
===========================================================

Requirements:
pip install sounddevice scipy SpeechRecognition python-dotenv pyttsx3

"""

import os
import sounddevice as sd
from scipy.io.wavfile import write
import speech_recognition as sr
from dotenv import load_dotenv
import pyttsx3
import re
import google.generativeai as genai

# Load environment variables if needed
load_dotenv()

# ==========================================================
# Configuration
# ==========================================================
SAMPLE_RATE = 44100
DURATION = 5
INPUT_FILE = "input.wav" 

# ==========================================================
# Task 1: Record Audio
# ==========================================================
def record_audio(filename=INPUT_FILE, duration=DURATION, sample_rate=SAMPLE_RATE):
    """Records audio from the microphone for a set duration and saves it as a WAV file."""
    print("\n================================")
    print("Speak now...")
    print(f"Recording for {duration} seconds...")
    print("================================")
    
    try:
        # Record mono audio as int16
        audio = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16"
        )
        sd.wait()  # Wait until the recording is finished
        
        # Save the audio file
        write(filename, sample_rate, audio)
        return True
    except Exception as e:
        print(f"Error during audio recording: {e}")
        return False

# ==========================================================
# Task 2: Speech-to-Text
# ==========================================================
def speech_to_text(filename=INPUT_FILE):
    """Converts the recorded WAV audio file into text using Google Speech Recognition."""
    recognizer = sr.Recognizer()
    
    if not os.path.exists(filename):
        print(f"Audio file {filename} not found.")
        return ""
        
    try:
        with sr.AudioFile(filename) as source:
            audio_data = recognizer.record(source)
            
        text = recognizer.recognize_google(audio_data)
        print(f"\nYou: {text}")
        return text
    except sr.UnknownValueError:
        print("\nSpeech could not be understood.")
        return ""
    except sr.RequestError as e:
        print(f"\nGoogle Speech Recognition service unavailable: {e}")
        return ""
    except Exception as e:
        print(f"\nSpeech Recognition Error: {e}")
        return ""

# ==========================================================
# Task 3: Bot Logic
# ==========================================================
def generate_gemini_fallback(prompt):
    """
    Generates a response using Google Gemini API as a fallback when rules don't match.
    """
    google_key = os.getenv("GOOGLE_API_KEY")
    if not google_key:
        print("Google API Key not found in environment. Skipping Gemini fallback.")
        return None
    try:
        genai.configure(api_key=google_key)
        system_instruction = (
            "You are a helpful voice assistant. Provide a brief, conversational, and direct response. "
            "Avoid markdown formatting, headers, or bullet points since this text will be read aloud. "
            "Keep it short (1-3 sentences) unless the user explicitly asks for a long form response like a poem, story, or detailed list."
        )
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=system_instruction
        )
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Gemini API fallback error: {e}")
        return None

def generate_response(text):
    """Generates a response based on the recognized text (case-insensitive)."""
    cleaned = text.lower().strip()
    cleaned_nopunc = re.sub(r'[^\w\s]', '', cleaned)
    words = cleaned_nopunc.split()
    
    if not cleaned:
        return "I couldn't hear anything. Please speak or type again!"
    elif 'exit' in words or cleaned == 'exit' or 'goodbye' in words:
        return "Goodbye!"
    elif 'hello' in words or 'hi' in words:
        return "Hello! How can I help you?"
    elif 'how are you' in cleaned_nopunc:
        return "I'm doing well. Thanks for asking!"
    elif 'what is your name' in cleaned_nopunc or 'whats your name' in cleaned_nopunc:
        return "I'm your voice assistant."
    else:
        gemini_response = generate_gemini_fallback(text)
        if gemini_response:
            return gemini_response
        return "Sorry, I don't understand."

# ==========================================================
# Task 4: Text-to-Speech
# ==========================================================
def text_to_speech(message):
    """Converts response text to speech and plays it using pyttsx3."""
    print(f"Bot: {message}")
    try:
        engine = pyttsx3.init()
        engine.say(message)
        engine.runAndWait()
    except Exception as e:
        print(f"TTS Error: {e}")

# ==========================================================
# Main Program Loop
# ==========================================================
def main():
    print("=" * 60)
    print("          PYTHON VOICE ASSISTANT (Microphone -> STT -> TTS)")
    print("=" * 60)
    print("Instructions: Speak clearly after 'Speak now...' prompt.")
    print("Available Commands: hello | how are you | what is your name | exit")
    print("=" * 60)
    
    while True:
        try:
            # Step 1: Record audio
            success = record_audio()
            if not success:
                print("Failed to record audio. Please try again.")
                continue
                
            # Step 2: Speech-to-Text
            user_text = speech_to_text()
            
            if not user_text:
                continue
                
            # Step 3: Bot Logic
            response = generate_response(user_text)
            
            # Step 4 & 5: Text-to-Speech & Play Audio
            text_to_speech(response)
            
            # If user said exit, stop program
            if user_text.lower().strip() == "exit":
                print("\nProgram terminated.")
                break
                
        except KeyboardInterrupt:
            print("\nProgram stopped by user.")
            break
        except Exception as e:
            print(f"Unexpected error in main loop: {e}")

if __name__ == "__main__":
    main()