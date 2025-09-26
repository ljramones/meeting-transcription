"""
Meeting Transcriber - Real-time transcription service for M4 Max MacBook
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from .transcriber import RealTimeTranscriber, TranscriptEntry
from .audio_handler import AudioHandler
from .config import AppConfig, AudioConfig, WhisperConfig, OutputConfig

__all__ = [
    "RealTimeTranscriber",
    "TranscriptEntry",
    "AudioHandler",
    "AppConfig",
    "AudioConfig",
    "WhisperConfig",
    "OutputConfig",
]
