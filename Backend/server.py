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

# Load environmental variables
load_dotenv()

# Define folder for temp audio uploads
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'temp_uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Configure Flask to serve the Frontend folder as static files
app = Flask(__name__, static_folder='../Frontend', static_url_path='')
# Enable CORS for all routes to let frontend access backend
CORS(app)
# Helper to generate ElevenLabs TTS audio
def generate_elevenlabs_audio(text):
    """
    Calls ElevenLabs TTS API to synthesize text response into MP3 audio bytes.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("ElevenLabs API Key not found in environment.")
        return None
        
    voice_id = os.getenv("VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Default to Rachel voice
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    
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
        response = requests.post(url, json=data, headers=headers, timeout=12)
        if response.status_code == 200:
            return response.content
        else:
            print(f"ElevenLabs TTS Error ({response.status_code}): {response.text}")
            return None
    except Exception as e:
        print(f"ElevenLabs connection error: {e}")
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
            bot_response = "Sorry, I don't understand."
            
        # Generate ElevenLabs audio response
        audio_base64 = ""
        audio_bytes = generate_elevenlabs_audio(bot_response)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
        return jsonify({
            "status": "success",
            "message": user_message,
            "response": bot_response,
            "audio": audio_base64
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
        
        # Verify API Keys
        openai_key = os.getenv("OPENAI_API_KEY")
        google_key = os.getenv("GOOGLE_API_KEY")
        
        text = ""
        if openai_key and openai_key.strip():
            # Transcribe using OpenAI Whisper API
            client = OpenAI(api_key=openai_key)
            with open(filepath, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            text = transcript.text
            print(f"Whisper transcribed: '{text}'")
        elif google_key and google_key.strip():
            # Transcribe using Google Gemini API fallback
            genai.configure(api_key=google_key)
            audio_file = genai.upload_file(path=filepath)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content([
                audio_file,
                "Transcribe the spoken audio in this file. Provide only the plain text transcription. Do not add any introduction, explanations, or formatting. If there is no speech, return an empty string."
            ])
            text = response.text.strip()
            print(f"Gemini transcribed: '{text}'")
            # Cleanup Gemini file storage
            try:
                genai.delete_file(audio_file.name)
            except Exception as ex:
                print(f"Error deleting Gemini temp file: {ex}")
        else:
            return jsonify({
                "status": "error",
                "message": "Both OPENAI_API_KEY and GOOGLE_API_KEY are missing in your Backend/.env file. Please add an API key to enable speech-to-text!"
            }), 400
        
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
            bot_response = "Sorry, I don't understand."
            
        # Delete temp file
        try:
            os.remove(filepath)
        except Exception as e:
            print(f"Error removing temp file: {e}")
            
        # Generate ElevenLabs audio response
        audio_base64 = ""
        audio_bytes = generate_elevenlabs_audio(bot_response)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
        return jsonify({
            "status": "success",
            "message": text,
            "response": bot_response,
            "audio": audio_base64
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

if __name__ == '__main__':
    # Run the web server locally on port 5000
    print("=" * 60)
    print("          VOICE ASSISTANT BACKEND RUNNING")
    print("          API Endpoint: http://127.0.0.1:5000/api/chat")
    print("=" * 60)
    app.run(host='127.0.0.1', port=5000, debug=True)
