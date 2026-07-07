# 🎙️ Simple Voice Assistant in Python

A modular command-line Voice Assistant in Python that records audio from the microphone, converts speech into text, generates response messages based on matching patterns, and plays the responses back as spoken audio.

This project was built to satisfy all requirements of the Voice Assistant coding assessment.

---

## 🚀 Features

1. **Task 1: Record Audio**
   - Records audio from the microphone for exactly **5 seconds** using `sounddevice`.
   - Saves the recording as a raw WAV file named `input.wav`.
2. **Task 2: Speech-to-Text**
   - Transcribes the audio file `input.wav` using Google Speech Recognition (free, no API key required).
   - Displays the recognized text on the console.
3. **Task 3: Bot Logic**
   - Matches user inputs case-insensitively and returns the following responses:
     - `"hello"` ➔ `"Hello! How can I help you?"`
     - `"how are you"` ➔ `"I'm doing well. Thanks for asking!"`
     - `"what is your name"` ➔ `"I'm your voice assistant."`
     - `"exit"` ➔ `"Goodbye!"`
     - *Anything else* ➔ `"Sorry, I don't understand."`
4. **Task 4: Text-to-Speech**
   - Synthesizes the generated bot response to speech using `pyttsx3`.
   - Plays the audio output immediately.
5. **Task 5: Loop & Code Quality**
   - Runs in a continuous loop until the user says "exit".
   - Structured into clean, modular functions with robust exception handling and clean code practices.

---

## 🛠️ Installation & Setup

### 1. Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### 2. Create and Activate Virtual Environment
Navigate to the project root directory:

**Windows (Command Prompt / PowerShell):**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
Run the following command to install the required libraries:
```bash
pip install -r requirements.txt
```

> [!NOTE]
> On Linux systems, `sounddevice` and `pyttsx3` may require system-level dependencies.
> - For sounddevice/PortAudio: `sudo apt-get install libportaudio2`
> - For pyttsx3/espeak: `sudo apt-get install espeak`

---

## play_or_run How to Run the Application

Start the CLI Voice Assistant:
```bash
python app.py
```

### Expected Execution Flow
1. The terminal displays standard options and prompts: `[Record] Speak now...`
2. Speak one of the commands (e.g. "Hello" or "How are you").
3. After 5 seconds, the application stops recording and saves `input.wav`.
4. The application prints your recognized input to the console.
5. The assistant prints the bot's response and speaks it aloud.
6. If you said "exit", the assistant speaks "Goodbye!" and terminates. Otherwise, it prompts you again.

---

## 📁 Repository Structure
- [app.py](file:///c:/Users/Mukesh/Desktop/WorkSpace/Experiment/Voice_Assestant_AI/app.py): The primary Voice Assistant CLI script.
- [requirements.txt](file:///c:/Users/Mukesh/Desktop/WorkSpace/Experiment/Voice_Assestant_AI/requirements.txt): List of Python library dependencies.
- [readme.md](file:///c:/Users/Mukesh/Desktop/WorkSpace/Experiment/Voice_Assestant_AI/readme.md): Project installation and usage instructions.
- `Backend/`: Contains the Flask API backend (an advanced version of the assistant).
- `Frontend/`: Contains the browser-based chat interface (an advanced version of the assistant).