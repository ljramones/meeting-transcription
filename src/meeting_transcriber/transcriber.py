"""
Core transcription functionality using OpenAI Whisper
"""

import whisper
import threading
import queue
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .config import WhisperConfig, OutputConfig
from .audio_handler import AudioHandler

console = Console()


class TranscriptEntry:
    """Single transcript entry"""

    def __init__(self, text: str, timestamp: float, audio_level: float = 0.0):
        self.text = text
        self.timestamp = timestamp
        self.audio_level = audio_level
        self.formatted_time = datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "timestamp": self.timestamp,
            "formatted_time": self.formatted_time,
            "audio_level": self.audio_level,
        }


class RealTimeTranscriber:
    """Real-time transcription engine"""

    def __init__(self, whisper_config: WhisperConfig, output_config: OutputConfig):
        self.whisper_config = whisper_config
        self.output_config = output_config

        # Load Whisper model
        console.print(
            f"[yellow]Loading Whisper {whisper_config.model_size} model...[/yellow]"
        )
        self.model = whisper.load_model(
            whisper_config.model_size, device=whisper_config.device
        )
        console.print("[green]✅ Model loaded successfully![/green]")

        # Transcription state
        self.transcript_queue = queue.Queue()
        self.session_transcript: List[TranscriptEntry] = []
        self.is_processing = False
        self.session_start_time: Optional[datetime] = None

        # Threading
        self.process_thread: Optional[threading.Thread] = None
        self.display_thread: Optional[threading.Thread] = None

        # Statistics
        self.total_chunks_processed = 0
        self.total_processing_time = 0.0

    def start_processing(self, audio_handler: AudioHandler) -> None:
        """Start the transcription processing"""
        self.is_processing = True
        self.session_start_time = datetime.now()

        # Start processing threads
        self.process_thread = threading.Thread(
            target=self._process_audio_loop, args=(audio_handler,)
        )
        self.display_thread = threading.Thread(target=self._display_transcripts)

        self.process_thread.start()
        self.display_thread.start()

        console.print("[green]🔄 Transcription processing started![/green]")

    def stop_processing(self) -> None:
        """Stop transcription processing"""
        console.print("[yellow]🛑 Stopping transcription processing...[/yellow]")

        self.is_processing = False

        # Wait for threads to finish
        if self.process_thread:
            self.process_thread.join(timeout=5)
        if self.display_thread:
            self.display_thread.join(timeout=5)

        # Print statistics
        self._print_session_stats()

    def _process_audio_loop(self, audio_handler: AudioHandler) -> None:
        """Main audio processing loop"""
        while self.is_processing:
            try:
                # Get audio chunk
                audio_chunk = audio_handler.get_audio_chunk()

                if audio_chunk is not None and audio_handler.has_meaningful_audio(
                    audio_chunk
                ):
                    start_time = time.time()
                    audio_level = audio_handler.get_audio_level(audio_chunk)

                    console.print(
                        f"[dim]🔄 Processing audio chunk (level: {audio_level:.3f})...[/dim]"
                    )

                    # Transcribe with Whisper
                    result = self.model.transcribe(
                        audio_chunk,
                        language=self.whisper_config.language,
                        task="transcribe",
                        fp16=self.whisper_config.fp16,
                        verbose=False,
                        condition_on_previous_text=self.whisper_config.condition_on_previous_text,
                    )

                    processing_time = time.time() - start_time
                    self.total_processing_time += processing_time
                    self.total_chunks_processed += 1

                    text = result["text"].strip()
                    if text and len(text) > self.whisper_config.min_text_length:
                        entry = TranscriptEntry(
                            text=text, timestamp=time.time(), audio_level=audio_level
                        )

                        self.transcript_queue.put(entry)
                        self.session_transcript.append(entry)

                        console.print(
                            f"[dim]⚡ Processed in {processing_time:.2f}s[/dim]"
                        )

                time.sleep(0.1)  # Small delay to prevent busy waiting

            except Exception as e:
                console.print(f"[red]❌ Error processing audio: {e}[/red]")
                time.sleep(1)  # Wait before retrying

    def _display_transcripts(self) -> None:
        """Display transcripts as they come in"""
        while self.is_processing:
            try:
                if not self.transcript_queue.empty():
                    entry = self.transcript_queue.get()

                    # Format display based on audio level
                    level_indicator = "🔊" if entry.audio_level > 0.05 else "🔉"

                    console.print(
                        Panel(
                            f"[bold]{entry.text}[/bold]",
                            title=f"{level_indicator} {entry.formatted_time}",
                            title_align="left",
                            border_style="blue",
                        )
                    )

                    # Auto-save if enabled
                    if (
                        self.output_config.auto_save
                        and len(self.session_transcript) % 10 == 0
                    ):
                        self._auto_save()

                time.sleep(0.1)

            except Exception as e:
                console.print(f"[red]❌ Error displaying transcript: {e}[/red]")

    def save_transcript(self, filename: Optional[str] = None) -> Dict[str, str]:
        """Save the session transcript to files"""
        if not self.session_transcript:
            console.print("[yellow]No transcript to save.[/yellow]")
            return {}

        if not filename:
            timestamp = self.session_start_time.strftime("%Y%m%d_%H%M%S")
            filename = self.output_config.filename_format.format(timestamp=timestamp)

        saved_files = {}

        # Save as text file
        if self.output_config.save_txt:
            txt_path = self.output_config.output_dir / f"{filename}.txt"
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(
                    f"Meeting Transcript - {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                )
                f.write("=" * 60 + "\n\n")

                for entry in self.session_transcript:
                    f.write(f"[{entry.formatted_time}] {entry.text}\n")

            saved_files["txt"] = str(txt_path)

        # Save as JSON file
        if self.output_config.save_json:
            json_path = self.output_config.output_dir / f"{filename}.json"
            transcript_data = {
                "session_start": self.session_start_time.isoformat(),
                "session_end": datetime.now().isoformat(),
                "total_entries": len(self.session_transcript),
                "total_processing_time": self.total_processing_time,
                "avg_processing_time": (
                    self.total_processing_time / self.total_chunks_processed
                    if self.total_chunks_processed > 0
                    else 0
                ),
                "whisper_config": self.whisper_config.model_dump(),
                "transcript": [entry.to_dict() for entry in self.session_transcript],
            }

            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(transcript_data, f, indent=2, ensure_ascii=False)

            saved_files["json"] = str(json_path)

        # Display save confirmation
        console.print("\n[green]💾 Transcript saved:[/green]")
        for file_type, path in saved_files.items():
            console.print(f"  [cyan]{file_type.upper()}[/cyan]: {path}")
        console.print(f"  [blue]Total entries[/blue]: {len(self.session_transcript)}")

        return saved_files

    def _auto_save(self) -> None:
        """Auto-save transcript periodically"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"autosave_{timestamp}"
            self.save_transcript(filename)
        except Exception as e:
            console.print(f"[red]❌ Auto-save failed: {e}[/red]")

    def _print_session_stats(self) -> None:
        """Print session statistics"""
        if not self.session_transcript:
            return

        duration = (datetime.now() - self.session_start_time).total_seconds()
        avg_processing_time = (
            self.total_processing_time / self.total_chunks_processed
            if self.total_chunks_processed > 0
            else 0
        )

        table = Table(title="📊 Session Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Session Duration", f"{duration:.1f} seconds")
        table.add_row("Total Entries", str(len(self.session_transcript)))
        table.add_row("Chunks Processed", str(self.total_chunks_processed))
        table.add_row("Total Processing Time", f"{self.total_processing_time:.1f}s")
        table.add_row("Avg Processing Time", f"{avg_processing_time:.2f}s/chunk")
        table.add_row("Model Used", self.whisper_config.model_size)

        console.print(table)

    def get_transcript_text(self) -> str:
        """Get the full transcript as plain text"""
        return "\n".join(entry.text for entry in self.session_transcript)

    def search_transcript(self, query: str) -> List[TranscriptEntry]:
        """Search for text in the transcript"""
        query_lower = query.lower()
        return [
            entry
            for entry in self.session_transcript
            if query_lower in entry.text.lower()
        ]
