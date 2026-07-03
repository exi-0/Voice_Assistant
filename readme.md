# 🎙️ Voice Assistant (Microphone → Speech-to-Text → Text-to-Speech)

A Python-based Voice Assistant that records audio from the microphone, converts speech into text using AI Speech-to-Text (OpenAI Whisper or Google Gemini), generates an intelligent response, converts the response into speech using ElevenLabs Text-to-Speech, and plays the audio response through a modern web interface.

The application includes a **Flask backend API** and a **responsive frontend** with microphone and text input support.

---

## 🚀 Features

- 🎤 Record voice from microphone
- 📝 Speech-to-Text (STT)
  - OpenAI Whisper API
  - Google Gemini API (Fallback)
- 🤖 Simple AI Bot Logic
- 🔊 Text-to-Speech (TTS)
  - ElevenLabs API
- 💬 Text Chat Support
- 🌐 Flask REST API
- 🎨 Modern Responsive Frontend
- 🔄 Continuous conversation until user exits
- 🛡️ Exception Handling
- 📂 Temporary audio upload management
- ⚡ Fast API responses

---

# Project Structure

```
Voice-Assistant/
│
├── Backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env
│   └── temp_uploads/
│
├── Frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── README.md
└── .gitignore
```

---

# Workflow

```
Microphone
      │
      ▼
Record Audio
      │
      ▼
Speech-to-Text
(OpenAI Whisper /
Google Gemini)
      │
      ▼
Recognized Text
      │
      ▼
Bot Logic
      │
      ▼
Generate Response
      │
      ▼
ElevenLabs TTS
      │
      ▼
Play Audio Response
      │
      ▼
Repeat until "exit"
```

---

# Functional Requirements

## Task 1 – Record Audio

- Record audio from microphone
- Recording duration: **5 seconds**
- Save recording as:

```
input.wav
```

Libraries used

- sounddevice
- scipy

---

## Task 2 – Speech-to-Text

Converts recorded speech into text using

- OpenAI Whisper API
- Google Gemini API (Fallback)

The recognized text is displayed in the interface and console.

Example

```
User:
Hello
```

---

## Task 3 – Bot Logic

The assistant supports simple case-insensitive responses.

| User Input | Bot Response |
|------------|-------------|
| hello | Hello! How can I help you? |
| how are you | I'm doing well. Thanks for asking! |
| what is your name | I'm your voice assistant. |
| exit | Goodbye! |
| anything else | Sorry, I don't understand. |

---

## Task 4 – Text-to-Speech

Bot responses are converted into speech using

- ElevenLabs API

The generated MP3 audio is returned to the frontend and played automatically.

---

## Task 5 – Code Quality

The project follows

- Modular functions
- Clean folder structure
- Proper exception handling
- Meaningful variable names
- REST API architecture

---

# Technologies Used

## Backend

- Python
- Flask
- Flask-CORS
- OpenAI Whisper API
- Google Gemini API
- ElevenLabs API
- python-dotenv

## Frontend

- HTML5
- CSS3
- JavaScript

---

# Installation

## 1. Clone Repository

```bash
git clone https://github.com/your-username/Voice-Assistant.git

cd Voice-Assistant
```

---

## 2. Create Virtual Environment

Windows

```bash
python -m venv venv

venv\Scripts\activate
```

Linux / macOS

```bash
python3 -m venv venv

source venv/bin/activate
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

# Environment Variables

Create a file named

```
Backend/.env
```

Example

```env
OPENAI_API_KEY=YOUR_OPENAI_KEY

GOOGLE_API_KEY=YOUR_GEMINI_KEY

ELEVENLABS_API_KEY=YOUR_ELEVENLABS_KEY

VOICE_ID=21m00Tcm4TlvDq8ikWAM
```

Only **one Speech-to-Text API** is required.

Priority

```
OpenAI Whisper

↓

Google Gemini
```

---

# Running the Application

Move to Backend

```bash
cd Backend
```

Start Flask server

```bash
python app.py
```

Server

```
http://127.0.0.1:5000
```

Open the browser

```
http://127.0.0.1:5000
```

---

# API Endpoints

## Chat API

```
POST /api/chat
```

Request

```json
{
    "message":"hello"
}
```

Response

```json
{
    "status":"success",
    "message":"hello",
    "response":"Hello! How can I help you?",
    "audio":"Base64EncodedMP3"
}
```

---

## Upload Audio API

```
POST /api/upload-audio
```

Form Data

```
file = audio.wav
```

Returns

```json
{
    "status":"success",
    "message":"Recognized Speech",
    "response":"Bot Response",
    "audio":"Base64EncodedMP3"
}
```

---

# Expected Flow

```
Start Application

        │

        ▼

Record Audio

        │

        ▼

Speech-to-Text

        │

        ▼

Display Recognized Text

        │

        ▼

Generate Bot Response

        │

        ▼

Text-to-Speech

        │

        ▼

Play Audio

        │

        ▼

User says Exit?

       │
   Yes │ No
       │
       ▼

Terminate
```

---

# Sample Conversation

```
You:
Hello

Assistant:
Hello! How can I help you?
```

```
You:
How are you?

Assistant:
I'm doing well. Thanks for asking!
```

```
You:
What is your name?

Assistant:
I'm your voice assistant.
```

```
You:
Exit

Assistant:
Goodbye!
```

---

# Deliverables

- Python Source Code
- Flask Backend
- Frontend UI
- requirements.txt
- README.md
- .gitignore

---

# Future Improvements

- Continuous real-time listening
- Wake word detection
- ChatGPT integration
- Multi-language support
- Conversation history
- Voice selection
- Offline Speech Recognition
- User authentication
- Streaming responses
- Docker deployment

---

# Author

**Mukesh Kumar**

B.Tech (Electronics & Communication Engineering)

Python • Flask • AI • Speech Recognition • Generative AI