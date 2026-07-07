/*
===========================================================
VOICE ASSISTANT - VANILLA JAVASCRIPT
Connects Web Speech API and manual text chat to Flask API
===========================================================
*/

const BACKEND_URL = 'http://127.0.0.1:5000/api/chat';

// DOM Elements
const chatMessages = document.getElementById('chat-messages');
const statusText = document.getElementById('status-text');
const micButton = document.getElementById('mic-button');
const textForm = document.getElementById('text-input-form');
const chatInput = document.getElementById('chat-input');
const voiceToggle = document.getElementById('voice-feedback-toggle');
const backendStatus = document.getElementById('backend-status');
const statusDot = document.querySelector('.indicator-dot');
const audioWaves = document.getElementById('audio-waves');
const uploadButton = document.getElementById('upload-button');
const audioFileInput = document.getElementById('audio-file-input');

// Voice Cloning DOM Elements
const cloneButton = document.getElementById('clone-button');
const voiceCloneInput = document.getElementById('voice-clone-input');
const clearVoiceBtn = document.getElementById('clear-voice-btn');
const voiceStatusDot = document.getElementById('voice-status-dot');
const voiceStatusText = document.getElementById('voice-status-text');

let recognition;
let isRecording = false;
let currentUtterance = null;
let currentAudioElement = null;

// UI Helper to update Voice model status
function updateVoiceClonedUI(isCloned) {
    if (isCloned) {
        voiceStatusDot.className = 'status-dot-mini green';
        voiceStatusText.textContent = 'Voice Model: Cloned Voice';
        clearVoiceBtn.style.display = 'inline-block';
        cloneButton.classList.add('cloned');
    } else {
        voiceStatusDot.className = 'status-dot-mini gray';
        voiceStatusText.textContent = 'Voice Model: Default (Rachel)';
        clearVoiceBtn.style.display = 'none';
        cloneButton.classList.remove('cloned');
    }
}

// 1. Check Flask Backend Connection
async function checkBackendConnection() {
    try {
        const response = await fetch(BACKEND_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: '' })
        });
        if (response.ok) {
            const data = await response.json();
            backendStatus.textContent = 'Server Connected';
            statusDot.classList.add('online');
            statusDot.classList.add('pulse');
            if (data && typeof data.voice_cloned !== 'undefined') {
                updateVoiceClonedUI(data.voice_cloned);
            }
        } else {
            throw new Error('Server returned error status');
        }
    } catch (err) {
        backendStatus.textContent = 'Server Offline (Start server.py)';
        statusDot.classList.remove('online');
        console.warn('Backend server is not running on port 5000. Start server.py in backend directory.');
    }
}

// 2. Setup Web Audio Recording
let audioContext = null;
let mediaStream = null;
let scriptProcessor = null;
let rawInputData = [];
let recordingTimeout = null;

// Starts recording raw PCM from microphone
async function startAudioRecording() {
    isRecording = true;
    micButton.classList.add('recording');
    audioWaves.classList.add('active');
    statusText.textContent = 'Recording (5s)... Speak now.';
    
    rawInputData = [];
    
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaStream = stream;
        
        audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
        const source = audioContext.createMediaStreamSource(stream);
        
        // Create script processor node (buffer size 4096, 1 input channel, 1 output channel)
        scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1);
        
        scriptProcessor.onaudioprocess = (event) => {
            if (!isRecording) return;
            const inputBuffer = event.inputBuffer.getChannelData(0);
            rawInputData.push(new Float32Array(inputBuffer));
        };
        
        source.connect(scriptProcessor);
        scriptProcessor.connect(audioContext.destination);
        
        // Stop automatically after 5 seconds
        recordingTimeout = setTimeout(() => {
            stopAudioRecordingAndProcess();
        }, 5000);
        
    } catch (err) {
        console.error('Microphone access or Web Audio error:', err);
        statusText.textContent = 'Microphone access denied or audio error.';
        stopRecordingState();
    }
}

// Stops raw PCM recording and uploads WAV to backend
async function stopAudioRecordingAndProcess() {
    if (!isRecording) return;
    
    // Clear timeout if triggered early
    if (recordingTimeout) {
        clearTimeout(recordingTimeout);
        recordingTimeout = null;
    }
    
    statusText.textContent = 'Processing recording...';
    
    // Stop Web Audio nodes and tracks
    if (scriptProcessor) {
        scriptProcessor.disconnect();
        scriptProcessor = null;
    }
    if (mediaStream) {
        mediaStream.getTracks().forEach(track => track.stop());
        mediaStream = null;
    }
    if (audioContext && audioContext.state !== 'closed') {
        audioContext.close();
        audioContext = null;
    }
    
    isRecording = false;
    micButton.classList.remove('recording');
    audioWaves.classList.remove('active');
    statusText.textContent = '';
    
    if (rawInputData.length === 0) {
        statusText.textContent = 'No audio captured.';
        return;
    }
    
    // Flatten the recorded Float32Array chunks into a single Float32Array
    let totalSamples = 0;
    for (let chunk of rawInputData) {
        totalSamples += chunk.length;
    }
    
    const flattenedBuffer = new Float32Array(totalSamples);
    let offset = 0;
    for (let chunk of rawInputData) {
        flattenedBuffer.set(chunk, offset);
        offset += chunk.length;
    }
    
    // Create a temporary offline context to hold and compile audio buffer
    const tempCtx = new (window.AudioContext || window.webkitAudioContext)();
    const audioBuffer = tempCtx.createBuffer(1, flattenedBuffer.length, 16000);
    audioBuffer.copyToChannel(flattenedBuffer, 0);
    tempCtx.close();
    
    // Encode to WAV Blob using existing helper
    try {
        const wavBlob = audioBufferToWav(audioBuffer);
        const wavFile = new File([wavBlob], 'recorded_voice.wav', { type: 'audio/wav' });
        
        // Create temporary message bubble
        const tempUserMsgId = 'temp-msg-' + Date.now();
        addMessage('🎙️ Sending voice recording...', 'user', tempUserMsgId);
        
        // Upload the WAV file to backend
        await uploadAudioFile(wavFile, 'Live Mic Recording', tempUserMsgId);
    } catch (err) {
        console.error('Failed to encode/upload live recording:', err);
        statusText.textContent = 'Error processing recorded audio.';
    }
}

function stopRecordingState() {
    isRecording = false;
    micButton.classList.remove('recording');
    audioWaves.classList.remove('active');
    statusText.textContent = '';
}

// 3. Send Message to Flask Backend
async function processMessage(message) {
    statusText.textContent = 'Processing request...';
    
    try {
        const response = await fetch(BACKEND_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        });
        
        const data = await response.json();
        
        if (data && data.response) {
            addMessage(data.response, 'bot');
            if (data.audio) {
                playBase64Audio(data.audio);
            } else {
                statusText.textContent = 'Speaking response...';
                speakResponse(data.response);
            }
            if (data && typeof data.voice_cloned !== 'undefined') {
                updateVoiceClonedUI(data.voice_cloned);
            }
        } else {
            addMessage('Error processing request.', 'bot');
            statusText.textContent = '';
        }
    } catch (err) {
        console.error('Connection Error:', err);
        addMessage('Could not reach backend. Is server.py running?', 'bot');
        statusText.textContent = 'Connection failed';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    }
}

// 4. Speech Synthesis (TTS)
function speakResponse(text) {
    if (!voiceToggle.checked) {
        statusText.textContent = 'Voice feedback disabled.';
        setTimeout(() => { statusText.textContent = ''; }, 2000);
        return;
    }

    // Stop any speech playing currently
    window.speechSynthesis.cancel();

    currentUtterance = new SpeechSynthesisUtterance(text);
    
    // Attempt to set a high-quality English voice
    const voices = window.speechSynthesis.getVoices();
    const englishVoice = voices.find(voice => voice.lang.startsWith('en') && voice.name.includes('Google')) ||
                          voices.find(voice => voice.lang.startsWith('en'));
    if (englishVoice) {
        currentUtterance.voice = englishVoice;
    }

    currentUtterance.onend = () => {
        statusText.textContent = '';
    };

    currentUtterance.onerror = () => {
        statusText.textContent = 'Speech output error';
    };

    window.speechSynthesis.speak(currentUtterance);
}

// 4.5 ElevenLabs Audio Playback
function playBase64Audio(base64Data) {
    if (!voiceToggle.checked) {
        statusText.textContent = 'Voice feedback disabled.';
        setTimeout(() => { statusText.textContent = ''; }, 2000);
        return;
    }

    // Cancel browser native synthesis if speaking
    window.speechSynthesis.cancel();
    
    // Stop any currently playing ElevenLabs audio
    if (currentAudioElement) {
        currentAudioElement.pause();
    }

    const audioUrl = `data:audio/mp3;base64,${base64Data}`;
    currentAudioElement = new Audio(audioUrl);
    
    currentAudioElement.onplay = () => {
        statusText.textContent = 'Speaking response (ElevenLabs)...';
    };
    
    currentAudioElement.onended = () => {
        statusText.textContent = '';
    };
    
    currentAudioElement.onerror = (e) => {
        console.error('Audio playback error:', e);
        statusText.textContent = 'Playback error';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    };
    
    currentAudioElement.play().catch(err => {
        console.error('Audio play block error:', err);
        statusText.textContent = 'Playback blocked. Click screen to enable.';
        setTimeout(() => { statusText.textContent = ''; }, 4000);
    });
}

// 5. Append message bubble to UI
function addMessage(text, sender, id = null) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', `${sender}-message`);
    if (id) {
        messageDiv.id = id;
    }
    
    const avatar = sender === 'bot' ? '🤖' : '👤';
    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-bubble">
            <div class="message-text">${escapeHTML(text)}</div>
            <div class="message-time">${time}</div>
        </div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Helper to escape HTML characters
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

// 6. Event Listeners
micButton.addEventListener('click', () => {
    if (isRecording) {
        stopAudioRecordingAndProcess();
    } else {
        window.speechSynthesis.cancel(); // Stop talking if mic clicked
        if (currentAudioElement) {
            currentAudioElement.pause(); // Stop ElevenLabs/gTTS audio
        }
        startAudioRecording();
    }
});

textForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const val = chatInput.value.trim();
    if (!val) return;

    chatInput.value = '';
    addMessage(val, 'user');
    window.speechSynthesis.cancel(); // Stop speaking
    await processMessage(val);
});

// 7. Audio Upload Listeners, Conversion, & Processing
uploadButton.addEventListener('click', () => {
    window.speechSynthesis.cancel(); // Stop speaking
    audioFileInput.value = ''; // Reset file input
    audioFileInput.click();
});

audioFileInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Create a temporary message element to update after transcription
    const tempUserMsgId = 'temp-msg-' + Date.now();
    addMessage(`📁 Processing audio file: ${file.name}...`, 'user', tempUserMsgId);
    
    try {
        // Decode and convert any file type to mono 16kHz WAV
        const wavBlob = await convertAudioFileToWav(file);
        const wavFile = new File([wavBlob], 'converted_voice.wav', { type: 'audio/wav' });
        
        await uploadAudioFile(wavFile, file.name, tempUserMsgId);
    } catch (err) {
        console.error('Audio conversion failed:', err);
        const msgBubble = document.getElementById(tempUserMsgId);
        if (msgBubble) {
            const textContainer = msgBubble.querySelector('.message-text');
            if (textContainer) {
                textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Audio Decode Failed: Unable to parse this file. Try another audio file.</span>`;
            }
        }
        statusText.textContent = 'Conversion failed';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    }
});

// Converts any browser-supported audio file (mp3, wav, m4a, webm, etc.) to 16kHz mono WAV Blob
async function convertAudioFileToWav(file) {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    
    // Read file as ArrayBuffer
    const arrayBuffer = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsArrayBuffer(file);
    });
    
    // Decode audio file using the browser's built-in decoder
    const audioBuffer = await audioCtx.decodeAudioData(arrayBuffer);
    
    // Encode raw audioBuffer to mono 16kHz WAV
    const wavBlob = audioBufferToWav(audioBuffer);
    
    // Close context
    await audioCtx.close();
    
    return wavBlob;
}

// Custom 16-bit PCM mono 16kHz WAV encoder
function audioBufferToWav(buffer) {
    const numOfChan = buffer.numberOfChannels;
    const length = buffer.length * 2 + 44;
    const bufferArr = new ArrayBuffer(length);
    const view = new DataView(bufferArr);
    const channels = [];
    let i;
    let sample;
    let pos = 0;

    // RIFF identifier
    setUint32(0x46464952); // "RIFF"
    setUint32(length - 8); // file length - 8
    setUint32(0x45564157); // "WAVE"

    // Format chunk
    setUint32(0x20746d66); // "fmt "
    setUint32(16);         // chunk size
    setUint16(1);          // sample format (PCM)
    setUint16(1);          // channels (mono)
    setUint32(16000);      // sample rate (16kHz)
    setUint32(16000 * 2);  // byte rate
    setUint16(2);          // block align
    setUint16(16);         // bits per sample (16-bit)

    // Data chunk header
    setUint32(0x61746164); // "data"
    setUint32(0);          // data chunk length placeholder (set below)

    // Average all channels to mix down to mono
    for (i = 0; i < buffer.numberOfChannels; i++) {
        channels.push(buffer.getChannelData(i));
    }

    // Downsample / resample using linear interpolation to 16000Hz
    const ratio = buffer.sampleRate / 16000;
    const resultLength = Math.round(buffer.length / ratio);
    
    // Write actual data chunk and file length headers
    const adjustedLength = resultLength * 2 + 44;
    view.setUint32(4, adjustedLength - 8, true);
    view.setUint32(40, resultLength * 2, true);

    for (i = 0; i < resultLength; i++) {
        const index = Math.round(i * ratio);
        let val = 0;
        for (let c = 0; c < numOfChan; c++) {
            val += channels[c][index];
        }
        val = val / numOfChan;
        sample = Math.max(-1, Math.min(1, val));
        sample = sample < 0 ? sample * 0x8000 : sample * 0x7FFF;
        view.setInt16(44 + i * 2, sample, true);
    }

    return new Blob([view], { type: 'audio/wav' });

    function setUint16(data) {
        view.setUint16(pos, data, true);
        pos += 2;
    }

    function setUint32(data) {
        view.setUint32(pos, data, true);
        pos += 4;
    }
}

async function uploadAudioFile(file, originalName, msgElementId) {
    statusText.textContent = 'Uploading and transcribing voice...';
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('http://127.0.0.1:5000/api/upload-audio', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        const msgBubble = document.getElementById(msgElementId);
        
        if (response.ok && data.status === 'success') {
            // Update user message to display transcription
            if (msgBubble) {
                const textContainer = msgBubble.querySelector('.message-text');
                if (textContainer) {
                    textContainer.textContent = `📁 Voice Upload (${originalName}): "${data.message}"`;
                }
            }
            
            // Add bot response
            addMessage(data.response, 'bot');
            if (data.audio) {
                playBase64Audio(data.audio);
            } else {
                statusText.textContent = 'Speaking response...';
                speakResponse(data.response);
            }
            if (data && typeof data.voice_cloned !== 'undefined') {
                updateVoiceClonedUI(data.voice_cloned);
            }
        } else {
            const errorMsg = data.message || 'Error processing uploaded audio.';
            if (msgBubble) {
                const textContainer = msgBubble.querySelector('.message-text');
                if (textContainer) {
                    textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Upload Failed: ${escapeHTML(errorMsg)}</span>`;
                }
            }
            statusText.textContent = 'Upload failed';
            setTimeout(() => { statusText.textContent = ''; }, 3000);
        }
    } catch (err) {
        console.error('Upload Error:', err);
        const msgBubble = document.getElementById(msgElementId);
        if (msgBubble) {
            const textContainer = msgBubble.querySelector('.message-text');
            if (textContainer) {
                textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Network Error: Is server.py running?</span>`;
            }
        }
        statusText.textContent = 'Connection failed';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    }
}

// 7.5 Voice Cloning functions & handlers
async function cloneVoiceSample(file, originalName, msgElementId) {
    statusText.textContent = 'Uploading voice sample and cloning...';
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('http://127.0.0.1:5000/api/clone-voice', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        const msgBubble = document.getElementById(msgElementId);
        
        if (response.ok && data.status === 'success') {
            // Update user message to display transcription
            if (msgBubble) {
                const textContainer = msgBubble.querySelector('.message-text');
                if (textContainer) {
                    textContainer.textContent = `🎙️ Voice Cloned (${originalName}): "${data.message}"`;
                }
            }
            
            // Add bot response
            addMessage(`Voice Cloned successfully! ElevenLabs Voice ID: ${data.voice_id}`, 'bot');
            
            if (data && typeof data.voice_cloned !== 'undefined') {
                updateVoiceClonedUI(data.voice_cloned);
            }
            
            if (data.audio) {
                playBase64Audio(data.audio);
            }
        } else {
            const errorMsg = data.message || 'Error cloning voice.';
            if (msgBubble) {
                const textContainer = msgBubble.querySelector('.message-text');
                if (textContainer) {
                    textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Cloning Failed: ${escapeHTML(errorMsg)}</span>`;
                }
            }
            statusText.textContent = 'Cloning failed';
            setTimeout(() => { statusText.textContent = ''; }, 3000);
        }
    } catch (err) {
        console.error('Cloning Error:', err);
        const msgBubble = document.getElementById(msgElementId);
        if (msgBubble) {
            const textContainer = msgBubble.querySelector('.message-text');
            if (textContainer) {
                textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Network Error: Is server.py running?</span>`;
            }
        }
        statusText.textContent = 'Connection failed';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    }
}

async function clearClonedVoice() {
    statusText.textContent = 'Clearing cloned voice...';
    try {
        const response = await fetch('http://127.0.0.1:5000/api/clear-voice', {
            method: 'POST'
        });
        const data = await response.json();
        if (response.ok && data.status === 'success') {
            addMessage('Cloned voice cleared. Reverted to default voice.', 'bot');
            updateVoiceClonedUI(false);
            statusText.textContent = 'Voice cleared';
            setTimeout(() => { statusText.textContent = ''; }, 2000);
        } else {
            addMessage('Warning: Reverted locally, but failed to delete from ElevenLabs: ' + (data.message || 'Unknown error'), 'bot');
            updateVoiceClonedUI(false);
        }
    } catch (err) {
        console.error('Clear Voice Error:', err);
        addMessage('Error connecting to backend to clear voice.', 'bot');
    }
}

// Clone button triggers voice file input
cloneButton.addEventListener('click', () => {
    window.speechSynthesis.cancel();
    voiceCloneInput.value = '';
    voiceCloneInput.click();
});

// Clear cloned voice button triggers API clear
clearVoiceBtn.addEventListener('click', () => {
    window.speechSynthesis.cancel();
    clearClonedVoice();
});

// Handle voice clone input change
voiceCloneInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const tempUserMsgId = 'temp-msg-' + Date.now();
    addMessage(`🎙️ Cloning voice sample: ${file.name}...`, 'user', tempUserMsgId);
    
    try {
        const wavBlob = await convertAudioFileToWav(file);
        const wavFile = new File([wavBlob], 'voice_sample.wav', { type: 'audio/wav' });
        
        await cloneVoiceSample(wavFile, file.name, tempUserMsgId);
    } catch (err) {
        console.error('Voice sample conversion failed:', err);
        const msgBubble = document.getElementById(tempUserMsgId);
        if (msgBubble) {
            const textContainer = msgBubble.querySelector('.message-text');
            if (textContainer) {
                textContainer.innerHTML = `<span style="color: var(--danger-color)">❌ Audio Decode Failed: Unable to parse this file. Try another audio file.</span>`;
            }
        }
        statusText.textContent = 'Conversion failed';
        setTimeout(() => { statusText.textContent = ''; }, 3000);
    }
});

// Load voices once they are fetched (important for Chrome/Safari)
window.speechSynthesis.onvoiceschanged = () => {};

// Initial Start
checkBackendConnection();
