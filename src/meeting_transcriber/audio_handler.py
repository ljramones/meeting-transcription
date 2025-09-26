"""
Audio handling module for real-time audio capture and processing
"""

import sounddevice as sd
import numpy as np
import threading
from typing import Callable, Optional, List, Dict, Any
from rich.console import Console
from .config import AudioConfig

console = Console()


class AudioHandler:
    """Handles real-time audio capture and buffering"""

    def __init__(self, config: AudioConfig, callback: Optional[Callable] = None):
        self.config = config
        self.callback = callback

        # Audio buffer and synchronization
        self.audio_buffer: List[float] = []
        self.buffer_lock = threading.Lock()

        # State management
        self.is_recording = False
        self.stream: Optional[sd.InputStream] = None

        # Statistics
        self.total_samples = 0
        self.dropped_frames = 0

    def get_available_devices(self) -> List[Dict[str, Any]]:
        """Get list of available audio input devices"""
        devices = sd.query_devices()
        input_devices = []

        for i, device in enumerate(devices):
            if device["max_input_channels"] > 0:
                input_devices.append(
                    {
                        "index": i,
                        "name": device["name"],
                        "channels": device["max_input_channels"],
                        "sample_rate": device["default_samplerate"],
                    }
                )

        return input_devices

    def display_available_devices(self) -> None:
        """Display available audio devices in a nice format"""
        devices = self.get_available_devices()

        if not devices:
            console.print("[red]No audio input devices found![/red]")
            return

        console.print("\n[bold blue]🎧 Available audio input devices:[/bold blue]")
        for device in devices:
            console.print(
                f"  [cyan]{device['index']}[/cyan]: {device['name']} "
                f"({device['channels']} ch, {device['sample_rate']:.0f} Hz)"
            )

    def _audio_callback(
        self, indata: np.ndarray, frames: int, time_info: Any, status: sd.CallbackFlags
    ) -> None:
        """Callback function for audio stream"""
        if status:
            console.print(f"[yellow]Audio status: {status}[/yellow]")
            self.dropped_frames += frames

        # Add audio data to buffer
        with self.buffer_lock:
            # Convert to mono if necessary and add to buffer
            audio_data = indata[:, 0] if indata.ndim > 1 else indata
            self.audio_buffer.extend(audio_data.tolist())
            self.total_samples += len(audio_data)

        # Call external callback if provided
        if self.callback:
            try:
                self.callback(audio_data)
            except Exception as e:
                console.print(f"[red]Error in audio callback: {e}[/red]")

    def start_recording(self, device_index: Optional[int] = None) -> bool:
        """Start audio recording"""
        if self.is_recording:
            console.print("[yellow]Already recording![/yellow]")
            return False

        try:
            # Create and start audio stream
            self.stream = sd.InputStream(
                callback=self._audio_callback,
                samplerate=self.config.sample_rate,
                channels=self.config.channels,
                dtype=np.float32,
                blocksize=self.config.block_size,
                device=device_index,
            )

            self.stream.start()
            self.is_recording = True

            console.print("[green]✅ Audio recording started successfully![/green]")
            console.print(f"Sample rate: {self.config.sample_rate} Hz")
            console.print(f"Channels: {self.config.channels}")
            console.print(f"Block size: {self.config.block_size}")

            return True

        except Exception as e:
            console.print(f"[red]❌ Error starting audio recording: {e}[/red]")
            console.print("\n[yellow]Troubleshooting:[/yellow]")
            console.print("1. Check microphone permissions in System Preferences")
            console.print("2. Try a different audio device")
            console.print("3. Restart the application")
            return False

    def stop_recording(self) -> None:
        """Stop audio recording"""
        if not self.is_recording:
            return

        console.print("[yellow]🛑 Stopping audio recording...[/yellow]")

        self.is_recording = False

        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception as e:
                console.print(f"[red]Error stopping audio stream: {e}[/red]")

        # Print statistics
        if self.total_samples > 0:
            duration = self.total_samples / self.config.sample_rate
            console.print("[blue]📊 Recording statistics:[/blue]")
            console.print(f"  Duration: {duration:.1f} seconds")
            console.print(f"  Total samples: {self.total_samples:,}")
            if self.dropped_frames > 0:
                console.print(
                    f"  [yellow]Dropped frames: {self.dropped_frames}[/yellow]"
                )

    # In src/meeting_transcriber/audio_handler.py, update the get_audio_chunk method:
    def get_audio_chunk(self, duration: Optional[float] = None) -> Optional[np.ndarray]:
        """Get audio chunk from buffer"""
        if duration is None:
            duration = self.config.chunk_duration

        samples_needed = int(self.config.sample_rate * duration)

        with self.buffer_lock:
            if len(self.audio_buffer) < samples_needed:
                return None

            # Extract chunk with overlap
            overlap_samples = int(samples_needed * self.config.overlap_ratio)
            chunk = np.array(
                self.audio_buffer[:samples_needed], dtype=np.float32
            )  # Ensure float32

            # Remove processed samples but keep overlap
            self.audio_buffer = self.audio_buffer[samples_needed - overlap_samples :]

            return chunk

    def get_audio_level(self, chunk: np.ndarray) -> float:
        """Calculate RMS audio level"""
        return float(np.sqrt(np.mean(chunk**2)))

    def has_meaningful_audio(self, chunk: np.ndarray) -> bool:
        """Check if audio chunk contains meaningful content"""
        level = self.get_audio_level(chunk)
        return level > self.config.noise_threshold

    def clear_buffer(self) -> None:
        """Clear the audio buffer"""
        with self.buffer_lock:
            self.audio_buffer.clear()

    def get_buffer_duration(self) -> float:
        """Get current buffer duration in seconds"""
        with self.buffer_lock:
            return len(self.audio_buffer) / self.config.sample_rate
