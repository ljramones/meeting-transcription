"""
Utility functions for the meeting transcriber
"""

# noqa: F401

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import json
from rich.console import Console

console = Console()


def check_dependencies() -> Dict[str, bool]:
    """Check if all required dependencies are available"""
    dependencies = {}

    try:
        import whisper  # noqa: F401

        dependencies["whisper"] = True
    except ImportError:
        dependencies["whisper"] = False

    try:
        import sounddevice  # noqa: F401

        dependencies["sounddevice"] = True
    except ImportError:
        dependencies["sounddevice"] = False

    try:
        import numpy  # noqa: F401

        dependencies["numpy"] = True
    except ImportError:
        dependencies["numpy"] = False

    try:
        import rich  # noqa: F401

        dependencies["rich"] = True
    except ImportError:
        dependencies["rich"] = False

    return dependencies


def check_system_requirements() -> Dict[str, Any]:
    """Check system requirements and capabilities"""
    requirements = {}

    # Check Python version
    requirements["python_version"] = {
        "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "compatible": sys.version_info >= (3, 8),
    }

    # Check platform
    requirements["platform"] = {
        "system": os.name,
        "machine": os.uname().machine if hasattr(os, "uname") else "unknown",
    }

    # Check available memory
    try:
        import psutil

        memory = psutil.virtual_memory()
        requirements["memory"] = {
            "total_gb": round(memory.total / (1024**3), 1),
            "available_gb": round(memory.available / (1024**3), 1),
            "sufficient": memory.total >= 8 * (1024**3),  # 8GB minimum
        }
    except ImportError:
        requirements["memory"] = {"status": "unable_to_check"}

    return requirements


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours}h {minutes}m {secs}s"


def estimate_model_size(model_name: str) -> Dict[str, Any]:
    """Estimate Whisper model size and requirements"""
    model_info = {
        "tiny": {
            "size_mb": 39,
            "memory_mb": 500,
            "speed": "fastest",
            "accuracy": "lowest",
        },
        "base": {"size_mb": 74, "memory_mb": 700, "speed": "fast", "accuracy": "low"},
        "small": {
            "size_mb": 244,
            "memory_mb": 1000,
            "speed": "medium",
            "accuracy": "medium",
        },
        "medium": {
            "size_mb": 769,
            "memory_mb": 2000,
            "speed": "medium-slow",
            "accuracy": "good",
        },
        "large": {
            "size_mb": 1550,
            "memory_mb": 4000,
            "speed": "slow",
            "accuracy": "best",
        },
    }

    return model_info.get(model_name, model_info["medium"])


def load_transcript_file(file_path: Path) -> Optional[Dict[str, Any]]:
    """Load transcript from JSON file"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        console.print(f"[red]Error loading transcript file {file_path}: {e}[/red]")
        return None


def export_transcript(
    transcript_data: Dict[str, Any], output_path: Path, format_type: str = "srt"
) -> bool:
    """Export transcript to different formats"""
    try:
        if format_type.lower() == "srt":
            return _export_to_srt(transcript_data, output_path)
        elif format_type.lower() == "vtt":
            return _export_to_vtt(transcript_data, output_path)
        elif format_type.lower() == "csv":
            return _export_to_csv(transcript_data, output_path)
        else:
            console.print(f"[red]Unsupported export format: {format_type}[/red]")
            return False
    except Exception as e:
        console.print(f"[red]Error exporting transcript: {e}[/red]")
        return False


def _export_to_srt(transcript_data: Dict[str, Any], output_path: Path) -> bool:
    """Export transcript to SRT subtitle format"""
    with open(output_path, "w", encoding="utf-8") as f:
        for i, entry in enumerate(transcript_data["transcript"], 1):
            start_time = datetime.fromtimestamp(entry["timestamp"])
            # Estimate end time (assume 3 seconds per entry)
            end_time = start_time + timedelta(seconds=3)

            start_str = start_time.strftime("%H:%M:%S,000")
            end_str = end_time.strftime("%H:%M:%S,000")

            f.write(f"{i}\n")
            f.write(f"{start_str} --> {end_str}\n")
            f.write(f"{entry['text']}\n\n")

    return True


def _export_to_vtt(transcript_data: Dict[str, Any], output_path: Path) -> bool:
    """Export transcript to WebVTT format"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")

        for entry in transcript_data["transcript"]:
            start_time = datetime.fromtimestamp(entry["timestamp"])
            end_time = start_time + timedelta(seconds=3)

            start_str = start_time.strftime("%H:%M:%S.000")
            end_str = end_time.strftime("%H:%M:%S.000")

            f.write(f"{start_str} --> {end_str}\n")
            f.write(f"{entry['text']}\n\n")

    return True


def _export_to_csv(transcript_data: Dict[str, Any], output_path: Path) -> bool:
    """Export transcript to CSV format"""
    import csv

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "formatted_time", "text", "audio_level"])

        for entry in transcript_data["transcript"]:
            writer.writerow(
                [
                    entry["timestamp"],
                    entry["formatted_time"],
                    entry["text"],
                    entry.get("audio_level", 0.0),
                ]
            )

    return True


def create_project_structure(base_dir: Path) -> None:
    """Create the basic project directory structure"""
    directories = [
        base_dir / "transcripts",
        base_dir / "exports",
        base_dir / "logs",
        base_dir / "configs",
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    console.print(f"[green]✅ Project structure created in {base_dir}[/green]")


def get_whisper_models_info() -> Dict[str, Dict[str, Any]]:
    """Get information about all available Whisper models"""
    return {
        "tiny": {
            "parameters": "37M",
            "size_mb": 39,
            "memory_mb": 500,
            "relative_speed": 32,
            "accuracy": "Lowest",
            "use_case": "Quick testing, very limited resources",
        },
        "base": {
            "parameters": "74M",
            "size_mb": 74,
            "memory_mb": 700,
            "relative_speed": 16,
            "accuracy": "Low",
            "use_case": "Basic transcription, resource-constrained",
        },
        "small": {
            "parameters": "244M",
            "size_mb": 244,
            "memory_mb": 1000,
            "relative_speed": 6,
            "accuracy": "Medium",
            "use_case": "Good balance for most use cases",
        },
        "medium": {
            "parameters": "769M",
            "size_mb": 769,
            "memory_mb": 2000,
            "relative_speed": 2,
            "accuracy": "Good",
            "use_case": "Recommended for M4 Max, great accuracy",
        },
        "large": {
            "parameters": "1550M",
            "size_mb": 1550,
            "memory_mb": 4000,
            "relative_speed": 1,
            "accuracy": "Best",
            "use_case": "Maximum accuracy, slower processing",
        },
    }
