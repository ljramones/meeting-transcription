"""
Main CLI interface for the meeting transcriber
"""

from pathlib import Path

import click
import time
from typing import Optional
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text

from .config import AppConfig
from .audio_handler import AudioHandler
from .transcriber import RealTimeTranscriber

console = Console()


@click.group()
@click.option("--debug", is_flag=True, help="Enable debug mode")
@click.option("--config-file", type=click.Path(exists=True), help="Path to config file")
@click.pass_context
def cli(ctx, debug: bool, config_file: Optional[str]):
    """Real-time meeting transcription service optimized for M4 Max MacBook"""
    ctx.ensure_object(dict)

    # Load configuration with proper precedence
    config_path = Path(config_file) if config_file else None
    config = AppConfig.load_config(config_path)

    if debug:
        config.debug = True

    ctx.obj["config"] = config

    if debug:
        console.print("[yellow]Debug mode enabled[/yellow]")


@cli.command()
@click.option(
    "--model",
    type=click.Choice(["tiny", "base", "small", "medium", "large"]),
    help="Whisper model size",
)
@click.option("--device", type=str, help="Audio device index")
@click.option(
    "--output-dir", type=click.Path(), help="Output directory for transcripts"
)
@click.pass_context
def transcribe(
    ctx, model: Optional[str], device: Optional[str], output_dir: Optional[str]
):
    """Start real-time transcription"""
    config: AppConfig = ctx.obj["config"]

    # Override config with command line options
    if model:
        config.whisper.model_size = model
    if output_dir:
        config.output.output_dir = output_dir

    # Display welcome message
    welcome_text = Text()
    welcome_text.append(
        "🎙️  Real-Time Meeting Transcription Service\n", style="bold blue"
    )
    welcome_text.append("Optimized for M4 Max - Local Processing Only\n", style="blue")
    welcome_text.append(f"Using Whisper {config.whisper.model_size} model", style="dim")

    console.print(Panel(welcome_text, title="Meeting Transcriber", border_style="blue"))

    # Initialize components
    audio_handler = AudioHandler(config.audio)
    transcriber = RealTimeTranscriber(config.whisper, config.output)

    # Show available devices
    audio_handler.display_available_devices()

    # Device selection
    device_index = None
    if device:
        try:
            device_index = int(device)
        except ValueError:
            console.print(f"[red]Invalid device index: {device}[/red]")
            return
    else:
        devices = audio_handler.get_available_devices()
        if len(devices) > 1:
            device_choice = Prompt.ask(
                "\nSelect audio device (or press Enter for default)", default="0"
            )
            try:
                device_index = int(device_choice)
            except ValueError:
                console.print("[yellow]Using default device[/yellow]")

    # Start recording and transcription
    try:
        if not audio_handler.start_recording(device_index):
            return

        transcriber.start_processing(audio_handler)

        console.print("\n[green]🎤 Recording started! Press Ctrl+C to stop...[/green]")
        console.print(
            "[dim]Speak clearly into your microphone. Transcripts will appear below.[/dim]"
        )
        console.print("=" * 60)

        # Keep running until interrupted
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n\n[yellow]Received interrupt signal...[/yellow]")

        # Stop recording and transcription
        audio_handler.stop_recording()
        transcriber.stop_processing()

        # Ask if user wants to save transcript
        if transcriber.session_transcript:
            if Confirm.ask("\nSave transcript?"):
                filename = Prompt.ask(
                    "Enter filename (or press Enter for default)", default=""
                )
                transcriber.save_transcript(filename if filename else None)
        else:
            console.print("[yellow]No transcript data to save.[/yellow]")

        console.print("\n[blue]Goodbye! 👋[/blue]")

    except Exception as e:
        console.print(f"[red]❌ Error: {e}[/red]")
        if "audio_handler" in locals():
            audio_handler.stop_recording()
        if "transcriber" in locals():
            transcriber.stop_processing()


@cli.command()
@click.pass_context
def devices(ctx):
    """List available audio input devices"""
    config: AppConfig = ctx.obj["config"]
    audio_handler = AudioHandler(config.audio)
    audio_handler.display_available_devices()


@cli.command()
@click.option(
    "--model",
    type=click.Choice(["tiny", "base", "small", "medium", "large"]),
    help="Test specific model",
)
@click.pass_context
def test(ctx, model: Optional[str]):
    """Test the transcription setup"""
    config: AppConfig = ctx.obj["config"]

    if model:
        config.whisper.model_size = model

    console.print("[yellow]Testing transcription setup...[/yellow]")

    try:
        # Test Whisper model loading
        console.print(f"Loading Whisper {config.whisper.model_size} model...")
        RealTimeTranscriber(config.whisper, config.output)
        console.print("[green]✅ Whisper model loaded successfully![/green]")

        # Test audio devices
        audio_handler = AudioHandler(config.audio)
        devices = audio_handler.get_available_devices()

        if devices:
            console.print(
                f"[green]✅ Found {len(devices)} audio input device(s)[/green]"
            )
            audio_handler.display_available_devices()
        else:
            console.print("[red]❌ No audio input devices found![/red]")
            return

        # Test output directory
        config.output.output_dir.mkdir(parents=True, exist_ok=True)
        console.print(
            f"[green]✅ Output directory ready: {config.output.output_dir}[/green]"
        )

        console.print("\n[green]🎉 All tests passed! Ready to transcribe.[/green]")
        console.print("[dim]Run 'meeting-transcriber transcribe' to start[/dim]")

    except Exception as e:
        console.print(f"[red]❌ Test failed: {e}[/red]")


@cli.command()
@click.pass_context
def config_info(ctx):
    """Show current configuration"""
    config: AppConfig = ctx.obj["config"]

    console.print("[bold blue]Current Configuration:[/bold blue]")

    # Audio settings
    console.print("\n[cyan]Audio Settings:[/cyan]")
    console.print(f"  Sample Rate: {config.audio.sample_rate} Hz")
    console.print(f"  Channels: {config.audio.channels}")
    console.print(f"  Chunk Duration: {config.audio.chunk_duration}s")
    console.print(f"  Noise Threshold: {config.audio.noise_threshold}")

    # Whisper settings
    console.print("\n[cyan]Whisper Settings:[/cyan]")
    console.print(f"  Model Size: {config.whisper.model_size}")
    console.print(f"  Language: {config.whisper.language}")
    console.print(f"  Device: {config.whisper.device}")
    console.print(f"  Min Text Length: {config.whisper.min_text_length}")

    # Output settings
    console.print("\n[cyan]Output Settings:[/cyan]")
    console.print(f"  Output Directory: {config.output.output_dir}")
    console.print(f"  Save JSON: {config.output.save_json}")
    console.print(f"  Save TXT: {config.output.save_txt}")
    console.print(f"  Auto Save: {config.output.auto_save}")


if __name__ == "__main__":
    cli()
