"""
===========================================================
VOICE ASSISTANT - FLASK API BACKEND
Handles bot logic endpoint for the Frontend interface
===========================================================
"""

import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

import re
import speech_recognition as sr
from werkzeug.utils import secure_filename
import base64
import requests
from openai import OpenAI
import google.generativeai as genai
from gtts import gTTS
import io

# Load environmental variables
load_dotenv()

# Define folder for temp audio uploads
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'temp_uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Configure Flask to serve the Frontend folder as static files
app = Flask(__name__, static_folder='../Frontend', static_url_path='')
# Enable CORS for all routes to let frontend access backend
CORS(app)
# Global variable to hold active cloned voice ID
cloned_voice_id = None

def delete_elevenlabs_voice(voice_id):
    """
    Deletes a cloned voice from ElevenLabs.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key or not voice_id:
        return False
        
    url = f"https://api.elevenlabs.io/v1/voices/{voice_id}"
    headers = {
        "xi-api-key": api_key
    }
    try:
        response = requests.delete(url, headers=headers, timeout=12)
        if response.status_code == 200:
            print(f"ElevenLabs voice {voice_id} deleted successfully.")
            return True
        else:
            print(f"ElevenLabs voice delete error ({response.status_code}): {response.text}")
            return False
    except Exception as e:
        print(f"ElevenLabs voice delete connection error: {e}")
        return False

def clone_elevenlabs_voice(filepath, voice_name="User Voice Sample"):
    """
    Clones a voice from an audio sample file using ElevenLabs Voice Cloning API.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("ElevenLabs API Key not found in environment.")
        return None
        
    url = "https://api.elevenlabs.io/v1/voices/add"
    headers = {
        "xi-api-key": api_key
    }
    data = {
        "name": voice_name,
        "description": "Cloned voice from user uploaded audio"
    }
    try:
        with open(filepath, "rb") as audio_file:
            files = {
                "files": (os.path.basename(filepath), audio_file, "audio/wav")
            }
            response = requests.post(url, headers=headers, data=data, files=files, timeout=30)
            if response.status_code == 200:
                res_data = response.json()
                v_id = res_data.get("voice_id")
                print(f"ElevenLabs Voice Cloned successfully. voice_id: {v_id}")
                return v_id
            else:
                print(f"ElevenLabs Voice Cloning Error ({response.status_code}): {response.text}")
                return None
    except Exception as e:
        print(f"ElevenLabs Voice Cloning connection error: {e}")
        return None

def transcribe_audio(filepath):
    """
    Transcribes an audio file. If OPENAI_API_KEY is available, it uses OpenAI's Whisper API.
    Otherwise, it falls back to free Google Speech Recognition (fast, no key required), 
    and finally to local open-source Whisper (faster-whisper) with a tiny model if offline.
    """
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key and openai_key.strip():
        try:
            print("Transcribing using OpenAI Whisper API...")
            client = OpenAI(api_key=openai_key)
            with open(filepath, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            text = transcript.text
            print(f"OpenAI Whisper API transcribed: '{text}'")
            return text
        except Exception as e:
            print(f"OpenAI Whisper API failed: {e}. Trying free Google Speech Recognition...")
            
    # Try fast, free Google Speech Recognition API first as fallback (nearly instant, no key required)
    try:
        print("Transcribing using free Google Speech Recognition API (fast)...")
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.AudioFile(filepath) as source:
            audio_data = recognizer.record(source)
        text = recognizer.recognize_google(audio_data)
        print(f"Google Speech Recognition transcribed: '{text}'")
        return text
    except Exception as e_google:
        print(f"Google Speech Recognition failed: {e_google}. Trying local open-source Whisper...")

    # Local Whisper fallback (using tiny.en for maximum speed and lower CPU usage)
    try:
        from faster_whisper import WhisperModel
        print("Loading local Whisper model (tiny.en)...")
        # Run on CPU with int8 quantization to save memory
        model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
        print("Transcribing with local open-source Whisper model...")
        segments, info = model.transcribe(filepath, beam_size=5)
        text = " ".join([segment.text for segment in segments]).strip()
        print(f"Local open-source Whisper transcribed: '{text}'")
        return text
    except Exception as e_local:
        print(f"Local open-source Whisper failed: {e_local}")
        raise Exception("All Speech-to-Text engines failed. Please check your audio file or network connection.")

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

# Helper to generate ElevenLabs TTS audio
def generate_tts_audio(text, voice_id=None):
    """
    Synthesizes the text response into audio bytes. Tries ElevenLabs TTS first
    (if ELEVENLABS_API_KEY is available), and falls back to free gTTS.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if api_key and api_key.strip() and api_key != "YOUR_ELEVENLABS_KEY":
        global cloned_voice_id
        active_voice = voice_id or cloned_voice_id or os.getenv("VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{active_voice}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        try:
            print(f"Generating audio via ElevenLabs for voice {active_voice}...")
            response = requests.post(url, json=data, headers=headers, timeout=12)
            if response.status_code == 200:
                return response.content
            else:
                print(f"ElevenLabs TTS error ({response.status_code}): {response.text}")
        except Exception as e:
            print(f"ElevenLabs connection error: {e}. Falling back to gTTS...")

    # Fallback to gTTS
    try:
        print("Generating audio via free gTTS backend...")
        tts = gTTS(text=text, lang="en")
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception as e:
        print(f"gTTS backend failed: {e}")
        return None

@app.route('/')
def serve_frontend():
    """Serves the main index.html file from the Frontend directory."""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Receives user message from Frontend and returns case-insensitive bot responses.
    """
    try:
        data = request.get_json() or {}
        user_message = data.get('message', '').strip()
        
        # Log incoming query
        print(f"Received message: '{user_message}'")
        
        # Smart, case-insensitive, punctuation-free mapping
        cleaned = user_message.lower().strip()
        cleaned_nopunc = re.sub(r'[^\w\s]', '', cleaned)
        words = cleaned_nopunc.split()
        
        if not cleaned:
            bot_response = "I couldn't hear anything. Please speak or type again!"
        elif 'exit' in words or cleaned == 'exit' or 'goodbye' in words:
            bot_response = "Goodbye!"
        elif 'hello' in words or 'hi' in words:
            bot_response = "Hello! How can I help you?"
        elif 'how are you' in cleaned_nopunc:
            bot_response = "I'm doing well. Thanks for asking!"
        elif 'what is your name' in cleaned_nopunc or 'whats your name' in cleaned_nopunc:
            bot_response = "I'm your voice assistant."
        else:
            gemini_response = generate_gemini_fallback(user_message)
            if gemini_response:
                bot_response = gemini_response
            else:
                bot_response = "Sorry, I don't understand."
            
        # Generate response audio (ElevenLabs with gTTS fallback)
        audio_base64 = ""
        audio_bytes = generate_tts_audio(bot_response)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
        return jsonify({
            "status": "success",
            "message": user_message,
            "response": bot_response,
            "audio": audio_base64,
            "voice_cloned": cloned_voice_id is not None
        }), 200

    except Exception as e:
        print(f"Server Error: {e}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/api/upload-audio', methods=['POST'])
def upload_audio():
    """
    Receives an audio file upload, performs STT using OpenAI Whisper API,
    runs the case-insensitive bot logic, and returns the transcription + bot response + ElevenLabs audio.
    """
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "No file uploaded"}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "Empty filename"}), 400
        
    # Save the file to the temp upload folder
    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    try:
        file.save(filepath)
        
        # Transcribe audio using the unified transcription helper (Local/Cloud Whisper / Fallback)
        text = transcribe_audio(filepath)
        
        # Match bot response using same case-insensitive logic
        cleaned = text.lower().strip()
        cleaned_nopunc = re.sub(r'[^\w\s]', '', cleaned)
        words = cleaned_nopunc.split()
        
        if not cleaned:
            bot_response = "I couldn't hear anything in the audio. Please try again!"
        elif 'exit' in words or cleaned == 'exit' or 'goodbye' in words:
            bot_response = "Goodbye!"
        elif 'hello' in words or 'hi' in words:
            bot_response = "Hello! How can I help you?"
        elif 'how are you' in cleaned_nopunc:
            bot_response = "I'm doing well. Thanks for asking!"
        elif 'what is your name' in cleaned_nopunc or 'whats your name' in cleaned_nopunc:
            bot_response = "I'm your voice assistant."
        else:
            gemini_response = generate_gemini_fallback(text)
            if gemini_response:
                bot_response = gemini_response
            else:
                bot_response = "Sorry, I don't understand."
            
        # Delete temp file
        try:
            os.remove(filepath)
        except Exception as e:
            print(f"Error removing temp file: {e}")
            
        # Generate response audio (ElevenLabs with gTTS fallback)
        audio_base64 = ""
        audio_bytes = generate_tts_audio(bot_response)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
        return jsonify({
            "status": "success",
            "message": text,
            "response": bot_response,
            "audio": audio_base64,
            "voice_cloned": cloned_voice_id is not None
        }), 200
        
    except Exception as e:
        print(f"Error processing uploaded audio: {e}")
        # Clean up in case of failure
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        return jsonify({
            "status": "error",
            "message": f"Whisper STT / ElevenLabs TTS failed: {str(e)}."
        }), 500

@app.route('/api/clone-voice', methods=['POST'])
def clone_voice():
    """
    Receives an audio file upload (voice sample), performs STT using OpenAI Whisper API,
    clones the voice using ElevenLabs, and returns the transcription + confirmation audio in the cloned voice.
    """
    import time
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "No file uploaded"}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "Empty filename"}), 400
        
    # Save the file to the temp upload folder
    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    global cloned_voice_id
    
    try:
        file.save(filepath)
        
        # 1. Transcribe the voice sample using the unified transcription helper
        transcribed_text = transcribe_audio(filepath)
        
        # 2. Clone the voice using ElevenLabs
        # Clean up any existing cloned voice first
        if cloned_voice_id:
            delete_elevenlabs_voice(cloned_voice_id)
            cloned_voice_id = None
            
        new_voice_id = clone_elevenlabs_voice(filepath, voice_name=f"Voice_Clone_{int(time.time())}")
        if not new_voice_id:
            return jsonify({
                "status": "error",
                "message": "Failed to clone voice using ElevenLabs API. Make sure ELEVENLABS_API_KEY is valid and you have cloning slots available."
            }), 500
            
        cloned_voice_id = new_voice_id
        
        # 3. Generate confirmation text and TTS of the transcribed text using the new voice clone
        confirm_text = transcribed_text if transcribed_text.strip() else "Hello! This is a test of your cloned voice."
        
        audio_base64 = ""
        audio_bytes = generate_tts_audio(confirm_text, voice_id=cloned_voice_id)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
        # Clean up local file
        try:
            os.remove(filepath)
        except Exception as e:
            print(f"Error removing temp file: {e}")
            
        return jsonify({
            "status": "success",
            "message": transcribed_text,
            "response": f"Voice cloned successfully! Voice ID: {cloned_voice_id}",
            "audio": audio_base64,
            "voice_cloned": True,
            "voice_id": cloned_voice_id
        }), 200
        
    except Exception as e:
        print(f"Error cloning voice: {e}")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        return jsonify({
            "status": "error",
            "message": f"Voice cloning failed: {str(e)}"
        }), 500

@app.route('/api/clear-voice', methods=['POST'])
def clear_voice():
    """
    Deletes the active cloned voice from ElevenLabs and resets state.
    """
    global cloned_voice_id
    if not cloned_voice_id:
        return jsonify({
            "status": "success",
            "message": "No active cloned voice to clear."
        }), 200
        
    deleted = delete_elevenlabs_voice(cloned_voice_id)
    old_id = cloned_voice_id
    cloned_voice_id = None
    
    if deleted:
        return jsonify({
            "status": "success",
            "message": f"Successfully deleted voice model {old_id}."
        }), 200
    else:
        return jsonify({
            "status": "warning",
            "message": f"Cleared locally, but failed to delete voice model {old_id} from ElevenLabs dashboard."
        }), 200

if __name__ == '__main__':
    # Run the web server locally on port 5000
    print("=" * 60)
    print("          VOICE ASSISTANT BACKEND RUNNING")
    print("          API Endpoint: http://127.0.0.1:5000/api/chat")
    print("=" * 60)
    app.run(host='127.0.0.1', port=5000, debug=True)
