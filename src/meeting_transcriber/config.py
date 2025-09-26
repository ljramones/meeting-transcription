"""
Configuration settings for the meeting transcriber
"""

from typing import Literal, Optional
from pydantic import BaseModel
from pathlib import Path
import os
import yaml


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

    output_dir: Path = Path("./transcripts")
    save_json: bool = True
    save_txt: bool = True
    auto_save: bool = False
    timestamp_format: str = "%H:%M:%S"
    filename_format: str = "meeting_{timestamp}"

    def __init__(self, **data):
        super().__init__(**data)
        # Ensure output_dir is a Path object
        if isinstance(self.output_dir, str):
            self.output_dir = Path(self.output_dir).expanduser()
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)


class AppConfig(BaseModel):
    """Main application configuration"""

    audio: AudioConfig = AudioConfig()
    whisper: WhisperConfig = WhisperConfig()
    output: OutputConfig = OutputConfig()
    debug: bool = False

    def __init__(self, **data):
        super().__init__(**data)
        # Ensure output directory exists after initialization
        self.output.output_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_yaml(cls, config_path: Path) -> "AppConfig":
        """Create configuration from YAML file"""
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                yaml_data = yaml.safe_load(f)

            if not yaml_data:
                return cls()

            # Create nested configuration objects
            config_dict = {}

            if "audio" in yaml_data:
                config_dict["audio"] = AudioConfig(**yaml_data["audio"])

            if "whisper" in yaml_data:
                config_dict["whisper"] = WhisperConfig(**yaml_data["whisper"])

            if "output" in yaml_data:
                config_dict["output"] = OutputConfig(**yaml_data["output"])

            # Handle top-level debug setting
            if "debug" in yaml_data:
                config_dict["debug"] = yaml_data["debug"]

            return cls(**config_dict)

        except FileNotFoundError:
            print(f"Config file {config_path} not found, using defaults")
            return cls()
        except yaml.YAMLError as e:
            print(f"Error parsing YAML config: {e}, using defaults")
            return cls()
        except Exception as e:
            print(f"Error loading config: {e}, using defaults")
            return cls()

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
            config.output.output_dir = Path(os.getenv("OUTPUT_DIR")).expanduser()

        if os.getenv("DEBUG"):
            config.debug = os.getenv("DEBUG").lower() == "true"

        return config

    @classmethod
    def load_config(cls, config_file: Optional[Path] = None) -> "AppConfig":
        """
        Load configuration with priority:
        1. YAML config file (if provided)
        2. Default config file (configs/default.yaml)
        3. Environment variables
        4. Defaults
        """
        # Start with defaults
        config = cls()

        # Try to load from YAML file
        yaml_config = None

        if config_file and config_file.exists():
            yaml_config = cls.from_yaml(config_file)
        else:
            # Try default config file
            default_config_path = Path("configs/default.yaml")
            if default_config_path.exists():
                yaml_config = cls.from_yaml(default_config_path)

        # If we loaded YAML config, use it as base
        if yaml_config:
            config = yaml_config

        # Override with environment variables
        env_overrides = {}

        if os.getenv("WHISPER_MODEL"):
            env_overrides["whisper"] = WhisperConfig(**(config.whisper.dict()))
            env_overrides["whisper"].model_size = os.getenv("WHISPER_MODEL")

        if os.getenv("AUDIO_SAMPLE_RATE"):
            if "audio" not in env_overrides:
                env_overrides["audio"] = AudioConfig(**(config.audio.dict()))
            env_overrides["audio"].sample_rate = int(os.getenv("AUDIO_SAMPLE_RATE"))

        if os.getenv("OUTPUT_DIR"):
            if "output" not in env_overrides:
                env_overrides["output"] = OutputConfig(**(config.output.dict()))
            env_overrides["output"].output_dir = Path(
                os.getenv("OUTPUT_DIR")
            ).expanduser()

        if os.getenv("DEBUG"):
            env_overrides["debug"] = os.getenv("DEBUG").lower() == "true"

        # Apply environment overrides
        if env_overrides:
            config_dict = config.dict()
            config_dict.update(env_overrides)
            config = cls(**config_dict)

        return config

    def save_to_yaml(self, config_path: Path) -> None:
        """Save current configuration to YAML file"""
        config_dict = {
            "audio": self.audio.dict(),
            "whisper": self.whisper.dict(),
            "output": {
                **self.output.dict(),
                "output_dir": str(
                    self.output.output_dir
                ),  # Convert Path to string for YAML
            },
            "debug": self.debug,
        }

        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)


# Default configuration instance
default_config = AppConfig.load_config()
