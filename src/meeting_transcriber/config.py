"""
Configuration settings for the meeting transcriber
"""

from typing import Literal
from pydantic import BaseModel
from pathlib import Path
import os


class AudioConfig(BaseModel):
    """Audio recording configuration"""
    sample_rate: int = 16000
    channels: int = 1
    chunk_duration: float = 5.0  # seconds
    noise_threshold: float = 0.01
    overlap_ratio: float = 0.25  # 25% overlap between chunks
    block_size: int = 1024


class WhisperConfig(BaseModel):
    """Whisper model configuration"""
    model_size: Literal["tiny", "base", "small", "medium", "large"] = "medium"
    language: str = "en"
    device: str = "cpu"
    fp16: bool = False
    condition_on_previous_text: bool = False
    min_text_length: int = 3


class OutputConfig(BaseModel):
    """Output configuration"""
    output_dir: Path = Path("./transcripts")  # Changed from Path.home() / "Documents" / "Transcripts"
    save_json: bool = True
    save_txt: bool = True
    auto_save: bool = False
    timestamp_format: str = "%H:%M:%S"
    filename_format: str = "meeting_{timestamp}"


class AppConfig(BaseModel):
    """Main application configuration"""
    audio: AudioConfig = AudioConfig()
    whisper: WhisperConfig = WhisperConfig()
    output: OutputConfig = OutputConfig()
    debug: bool = False

    def __init__(self, **data):
        super().__init__(**data)
        # Ensure output directory exists
        self.output.output_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Create configuration from environment variables"""
        config = cls()

        # Override with environment variables if present
        if os.getenv("WHISPER_MODEL"):
            config.whisper.model_size = os.getenv("WHISPER_MODEL")

        if os.getenv("AUDIO_SAMPLE_RATE"):
            config.audio.sample_rate = int(os.getenv("AUDIO_SAMPLE_RATE"))

        if os.getenv("OUTPUT_DIR"):
            config.output.output_dir = Path(os.getenv("OUTPUT_DIR"))

        if os.getenv("DEBUG"):
            config.debug = os.getenv("DEBUG").lower() == "true"

        return config


# Default configuration instance
default_config = AppConfig.from_env()