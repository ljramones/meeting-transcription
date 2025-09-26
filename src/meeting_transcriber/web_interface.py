"""
Web interface for the Meeting Transcriber
Real-time transcription with WebSocket streaming
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse
import asyncio
import json
from datetime import datetime
import uvicorn

from .config import AppConfig
from .audio_handler import AudioHandler
from .transcriber import RealTimeTranscriber

app = FastAPI(title="Meeting Transcriber Web Interface")


# Global state management
class TranscriptionSession:
    def __init__(self):
        self.is_active = False
        self.audio_handler = None
        self.transcriber = None
        self.websockets = []
        self.config = AppConfig.load_config()

    def add_websocket(self, websocket):
        self.websockets.append(websocket)

    def remove_websocket(self, websocket):
        if websocket in self.websockets:
            self.websockets.remove(websocket)

    async def broadcast(self, message):
        """Send message to all connected clients"""
        dead_sockets = []
        for websocket in self.websockets:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception:
                dead_sockets.append(websocket)

        # Clean up dead connections
        for socket in dead_sockets:
            self.remove_websocket(socket)


# Global session instance
session = TranscriptionSession()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main web interface"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Meeting Transcriber</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background: #f5f5f5;
            }
            .container {
                background: white;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            h1 {
                color: #2c3e50;
                text-align: center;
                margin-bottom: 30px;
            }
            .controls {
                text-align: center;
                margin-bottom: 30px;
            }
            .btn {
                background: #3498db;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 6px;
                cursor: pointer;
                font-size: 16px;
                margin: 0 10px;
                transition: background 0.3s;
            }
            .btn:hover { background: #2980b9; }
            .btn:disabled { background: #bdc3c7; cursor: not-allowed; }
            .btn.stop { background: #e74c3c; }
            .btn.stop:hover { background: #c0392b; }
            .status {
                text-align: center;
                padding: 10px;
                margin: 20px 0;
                border-radius: 6px;
                font-weight: bold;
            }
            .status.connected { background: #d5f4e6; color: #27ae60; }
            .status.recording { background: #ffeaa7; color: #e17055; }
            .status.stopped { background: #fab1a0; color: #e17055; }
            .transcript-container {
                border: 2px solid #ecf0f1;
                border-radius: 8px;
                min-height: 400px;
                max-height: 600px;
                overflow-y: auto;
                padding: 20px;
                background: #fdfdfd;
            }
            .transcript-entry {
                margin-bottom: 15px;
                padding: 10px;
                border-left: 4px solid #3498db;
                background: #ecf0f1;
                border-radius: 4px;
            }
            .timestamp {
                font-size: 12px;
                color: #7f8c8d;
                font-weight: bold;
            }
            .text {
                margin-top: 5px;
                line-height: 1.4;
            }
            .audio-level {
                float: right;
                font-size: 20px;
            }
            .config-panel {
                margin-top: 20px;
                padding: 15px;
                background: #f8f9fa;
                border-radius: 6px;
            }
            .config-row {
                margin-bottom: 10px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .config-row label {
                min-width: 120px;
                font-weight: bold;
            }
            select, input {
                padding: 5px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            .device-list {
                margin: 15px 0;
                padding: 10px;
                background: #e8f4f8;
                border-radius: 6px;
                font-size: 14px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎙️ Meeting Transcriber</h1>

            <div class="status" id="status">Ready to connect</div>

            <div class="controls">
                <button class="btn" id="connectBtn" onclick="connect()">Connect</button>
                <button class="btn" id="startBtn" onclick="startRecording()" disabled>Start Recording</button>
                <button class="btn stop" id="stopBtn" onclick="stopRecording()" disabled>Stop Recording</button>
                <button class="btn" id="saveBtn" onclick="saveTranscript()" disabled>Save Transcript</button>
            </div>

            <div class="config-panel">
                <h3>Configuration</h3>
                <div class="config-row">
                    <label>Model:</label>
                    <select id="modelSelect">
                        <option value="tiny">Tiny (fastest)</option>
                        <option value="base">Base</option>
                        <option value="small">Small</option>
                        <option value="medium" selected>Medium (recommended)</option>
                        <option value="large">Large (best quality)</option>
                    </select>
                </div>
                <div class="config-row">
                    <label>Audio Device:</label>
                    <select id="deviceSelect">
                        <option value="0">Default</option>
                    </select>
                </div>
                <div class="device-list" id="deviceList">Loading audio devices...</div>
            </div>

            <div class="transcript-container" id="transcript">
                <p style="text-align: center; color: #7f8c8d;">Transcript will appear here...</p>
            </div>
        </div>

        <script>
            let ws = null;
            let isRecording = false;
            let transcript = [];

            function updateStatus(message, className) {
                const status = document.getElementById('status');
                status.textContent = message;
                status.className = 'status ' + className;
            }

            function updateButtons() {
                const connectBtn = document.getElementById('connectBtn');
                const startBtn = document.getElementById('startBtn');
                const stopBtn = document.getElementById('stopBtn');
                const saveBtn = document.getElementById('saveBtn');

                if (!ws || ws.readyState !== WebSocket.OPEN) {
                    connectBtn.disabled = false;
                    startBtn.disabled = true;
                    stopBtn.disabled = true;
                    saveBtn.disabled = true;
                } else if (isRecording) {
                    connectBtn.disabled = true;
                    startBtn.disabled = true;
                    stopBtn.disabled = false;
                    saveBtn.disabled = true;
                } else {
                    connectBtn.disabled = true;
                    startBtn.disabled = false;
                    stopBtn.disabled = true;
                    saveBtn.disabled = transcript.length === 0;
                }
            }

            async function connect() {
                try {
                    ws = new WebSocket('ws://localhost:8000/ws');

                    ws.onopen = function() {
                        updateStatus('Connected to transcription service', 'connected');
                        updateButtons();
                        requestDeviceList();
                    };

                    ws.onmessage = function(event) {
                        const data = JSON.parse(event.data);
                        handleMessage(data);
                    };

                    ws.onclose = function() {
                        updateStatus('Disconnected from transcription service', 'stopped');
                        updateButtons();
                    };

                    ws.onerror = function(error) {
                        updateStatus('Connection error', 'stopped');
                        updateButtons();
                    };

                } catch (error) {
                    updateStatus('Failed to connect', 'stopped');
                    updateButtons();
                }
            }

            function handleMessage(data) {
                switch(data.type) {
                    case 'transcript':
                        addTranscriptEntry(data);
                        break;
                    case 'status':
                        updateStatus(data.message, data.status);
                        if (data.status === 'recording') {
                            isRecording = true;
                        } else if (data.status === 'stopped') {
                            isRecording = false;
                        }
                        updateButtons();
                        break;
                    case 'devices':
                        updateDeviceList(data.devices);
                        break;
                    case 'error':
                        updateStatus('Error: ' + data.message, 'stopped');
                        break;
                }
            }

            function addTranscriptEntry(data) {
                transcript.push(data);
                const transcriptDiv = document.getElementById('transcript');

                const entry = document.createElement('div');
                entry.className = 'transcript-entry';

                const audioIcon = data.audio_level > 0.05 ? '🔊' : '🔉';

                entry.innerHTML = `
                    <div class="timestamp">
                        <span class="audio-level">${audioIcon}</span>
                        ${data.formatted_time}
                    </div>
                    <div class="text">${data.text}</div>
                `;

                transcriptDiv.appendChild(entry);
                transcriptDiv.scrollTop = transcriptDiv.scrollHeight;

                updateButtons();
            }

            function updateDeviceList(devices) {
                const deviceSelect = document.getElementById('deviceSelect');
                const deviceList = document.getElementById('deviceList');

                deviceSelect.innerHTML = '';
                let deviceInfo = 'Available devices:\\n';

                devices.forEach(device => {
                    const option = document.createElement('option');
                    option.value = device.index;
                    option.textContent = `${device.index}: ${device.name}`;
                    deviceSelect.appendChild(option);

                    deviceInfo += `${device.index}: ${device.name} (${device.channels} ch)\\n`;
                });

                deviceList.textContent = deviceInfo;
            }

            function requestDeviceList() {
                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({type: 'get_devices'}));
                }
            }

            async function startRecording() {
                const model = document.getElementById('modelSelect').value;
                const device = document.getElementById('deviceSelect').value;

                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({
                        type: 'start',
                        model: model,
                        device: parseInt(device)
                    }));
                }
            }

            async function stopRecording() {
                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({type: 'stop'}));
                }
            }

            async function saveTranscript() {
                if (transcript.length === 0) {
                    alert('No transcript to save');
                    return;
                }

                try {
                    const response = await fetch('/save', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({transcript: transcript})
                    });

                    const result = await response.json();
                    if (result.success) {
                        alert('Transcript saved to: ' + result.files.join(', '));
                    } else {
                        alert('Failed to save transcript');
                    }
                } catch (error) {
                    alert('Error saving transcript');
                }
            }

            // Initialize
            updateButtons();
        </script>
    </body>
    </html>
    """


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Handle WebSocket connections for real-time transcription"""
    await websocket.accept()
    session.add_websocket(websocket)

    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            message = json.loads(data)

            if message["type"] == "start":
                await handle_start_recording(message)
            elif message["type"] == "stop":
                await handle_stop_recording()
            elif message["type"] == "get_devices":
                await handle_get_devices()

    except WebSocketDisconnect:
        session.remove_websocket(websocket)
        if session.is_active:
            await handle_stop_recording()


async def handle_start_recording(message):
    """Start the transcription session"""
    if session.is_active:
        await session.broadcast({"type": "error", "message": "Already recording"})
        return

    try:
        # Update configuration
        session.config.whisper.model_size = message.get("model", "medium")
        device_index = message.get("device", 0)

        # Initialize transcription components
        session.audio_handler = AudioHandler(session.config.audio)
        session.transcriber = RealTimeTranscriber(
            session.config.whisper, session.config.output
        )

        # Start recording
        if not session.audio_handler.start_recording(device_index):
            await session.broadcast(
                {"type": "error", "message": "Failed to start audio recording"}
            )
            return

        # Start transcription processing
        session.transcriber.start_processing(session.audio_handler)
        session.is_active = True

        # Start background task to stream transcripts
        asyncio.create_task(stream_transcripts())

        await session.broadcast(
            {"type": "status", "message": "Recording started", "status": "recording"}
        )

    except Exception as e:
        await session.broadcast({"type": "error", "message": str(e)})


async def handle_stop_recording():
    """Stop the transcription session"""
    if not session.is_active:
        return

    try:
        session.is_active = False

        if session.audio_handler:
            session.audio_handler.stop_recording()

        if session.transcriber:
            session.transcriber.stop_processing()

        await session.broadcast(
            {"type": "status", "message": "Recording stopped", "status": "stopped"}
        )

    except Exception as e:
        await session.broadcast({"type": "error", "message": str(e)})


async def handle_get_devices():
    """Get available audio devices"""
    try:
        if not session.audio_handler:
            temp_handler = AudioHandler(session.config.audio)
        else:
            temp_handler = session.audio_handler

        devices = temp_handler.get_available_devices()
        await session.broadcast({"type": "devices", "devices": devices})

    except Exception as e:
        await session.broadcast({"type": "error", "message": str(e)})


async def stream_transcripts():
    """Background task to stream transcripts to clients"""
    last_count = 0

    while session.is_active:
        try:
            if (
                session.transcriber
                and len(session.transcriber.session_transcript) > last_count
            ):
                # Send new transcript entries
                new_entries = session.transcriber.session_transcript[last_count:]
                for entry in new_entries:
                    await session.broadcast(
                        {
                            "type": "transcript",
                            "text": entry.text,
                            "timestamp": entry.timestamp,
                            "formatted_time": entry.formatted_time,
                            "audio_level": entry.audio_level,
                        }
                    )

                last_count = len(session.transcriber.session_transcript)

            await asyncio.sleep(0.5)  # Check for new transcripts every 500ms

        except Exception as e:
            await session.broadcast({"type": "error", "message": str(e)})
            break


@app.post("/save")
async def save_transcript(request: dict):
    """Save transcript to files"""
    try:
        # Use the frontend transcript data if transcriber doesn't have data
        if session.transcriber and session.transcriber.session_transcript:
            # Use the transcriber's data
            saved_files = session.transcriber.save_transcript()
        elif "transcript" in request:
            # Create a temporary transcriber with the frontend data
            from .transcriber import TranscriptEntry

            temp_transcriber = RealTimeTranscriber(
                session.config.whisper, session.config.output
            )
            temp_transcriber.session_start_time = datetime.now()

            # Convert frontend transcript to TranscriptEntry objects
            for entry in request["transcript"]:
                transcript_entry = TranscriptEntry(
                    text=entry["text"],
                    timestamp=entry["timestamp"],
                    audio_level=entry.get("audio_level", 0.0),
                )
                temp_transcriber.session_transcript.append(transcript_entry)

            saved_files = temp_transcriber.save_transcript()
        else:
            raise HTTPException(status_code=400, detail="No transcript available")

        return {"success": True, "files": list(saved_files.values())}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "active": session.is_active}


def run_web_server(host="0.0.0.0", port=8000):
    """Run the web server"""
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_web_server()
