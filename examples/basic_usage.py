#!/usr/bin/env python3
"""
Basic usage examples for the Meeting Transcriber

This file demonstrates how to use the meeting transcriber programmatically
rather than through the CLI interface.
"""

import time
import signal
from pathlib import Path
from rich.console import Console

# Import the meeting transcriber components
from meeting_transcriber import RealTimeTranscriber, AudioHandler
from meeting_transcriber.config import (
    AppConfig,
    AudioConfig,
    WhisperConfig,
    OutputConfig,
)

console = Console()


def example_1_basic_transcription():
    """
    Example 1: Basic real-time transcription with default settings
    """
    console.print("[bold blue]Example 1: Basic Transcription[/bold blue]")

    # Use default configuration
    config = AppConfig()

    # Initialize components
    audio_handler = AudioHandler(config.audio)
    transcriber = RealTimeTranscriber(config.whisper, config.output)

    # Show available devices
    console.print("\nAvailable audio devices:")
    audio_handler.display_available_devices()

    # Start recording and transcription
    console.print("\n[green]Starting basic transcription...[/green]")
    console.print("[dim]Speak into your microphone. Press Ctrl+C to stop.[/dim]")

    try:
        if audio_handler.start_recording():
            transcriber.start_processing(audio_handler)

            # Keep running until interrupted
            while True:
                time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping transcription...[/yellow]")

    finally:
        # Clean up
        audio_handler.stop_recording()
        transcriber.stop_processing()

        # Save transcript
        if transcriber.session_transcript:
            saved_files = transcriber.save_transcript("example_1_basic")
            console.print(f"[green]Saved transcript: {saved_files}[/green]")


def example_2_custom_configuration():
    """
    Example 2: Transcription with custom configuration
    """
    console.print("[bold blue]Example 2: Custom Configuration[/bold blue]")

    # Create custom configurations
    audio_config = AudioConfig(
        sample_rate=16000,
        channels=1,
        chunk_duration=3.0,  # Process every 3 seconds
        noise_threshold=0.02,  # Less sensitive to background noise
        block_size=512,
    )

    whisper_config = WhisperConfig(
        model_size="small",  # Faster processing
        language="en",
        min_text_length=5,  # Ignore very short phrases
    )

    output_config = OutputConfig(
        output_dir=Path.home() / "Documents" / "CustomTranscripts",
        save_json=True,
        save_txt=True,
        auto_save=False,
        filename_format="custom_{timestamp}",
    )

    # Initialize with custom config
    audio_handler = AudioHandler(audio_config)
    transcriber = RealTimeTranscriber(whisper_config, output_config)

    console.print("\n[cyan]Using custom configuration:[/cyan]")
    console.print(f"  Model: {whisper_config.model_size}")
    console.print(f"  Chunk duration: {audio_config.chunk_duration}s")
    console.print(f"  Output directory: {output_config.output_dir}")

    try:
        if audio_handler.start_recording():
            transcriber.start_processing(audio_handler)

            console.print("\n[green]Custom transcription started![/green]")
            console.print("[dim]Press Ctrl+C to stop...[/dim]")

            while True:
                time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping custom transcription...[/yellow]")

    finally:
        audio_handler.stop_recording()
        transcriber.stop_processing()

        if transcriber.session_transcript:
            saved_files = transcriber.save_transcript("example_2_custom")
            console.print(f"[green]Saved custom transcript: {saved_files}[/green]")


def example_3_programmatic_control():
    """
    Example 3: Programmatic control with callbacks and monitoring
    """
    console.print("[bold blue]Example 3: Programmatic Control[/bold blue]")

    # Statistics tracking
    stats = {"chunks_processed": 0, "total_text_length": 0, "start_time": time.time()}

    def audio_callback(audio_data):
        """Custom callback for audio processing"""
        audio_level = float(np.sqrt(np.mean(audio_data**2)))
        if audio_level > 0.01:
            console.print(f"[dim]Audio detected: level {audio_level:.3f}[/dim]")

    # Configuration for this example
    config = AppConfig()
    config.whisper.model_size = "tiny"  # Fast processing for demo

    # Initialize with callback
    audio_handler = AudioHandler(config.audio, callback=audio_callback)
    transcriber = RealTimeTranscriber(config.whisper, config.output)

    # Set up signal handler for graceful shutdown
    shutdown_requested = False

    def signal_handler(signum, frame):
        nonlocal shutdown_requested
        shutdown_requested = True
        console.print("\n[yellow]Shutdown requested...[/yellow]")

    signal.signal(signal.SIGINT, signal_handler)

    try:
        if audio_handler.start_recording():
            transcriber.start_processing(audio_handler)

            console.print("\n[green]Programmatic transcription started![/green]")
            console.print("[dim]Will run for 30 seconds or until Ctrl+C...[/dim]")

            start_time = time.time()
            while not shutdown_requested and (time.time() - start_time) < 30:
                time.sleep(1)

                # Monitor progress
                if transcriber.session_transcript:
                    stats["chunks_processed"] = len(transcriber.session_transcript)
                    stats["total_text_length"] = sum(
                        len(entry.text) for entry in transcriber.session_transcript
                    )

                    # Print stats every 10 seconds
                    if int(time.time() - start_time) % 10 == 0:
                        elapsed = time.time() - stats["start_time"]
                        console.print(
                            f"[blue]Stats: {stats['chunks_processed']} chunks, "
                            f"{stats['total_text_length']} chars, "
                            f"{elapsed:.1f}s elapsed[/blue]"
                        )

            if not shutdown_requested:
                console.print("\n[yellow]30 seconds completed, stopping...[/yellow]")

    finally:
        audio_handler.stop_recording()
        transcriber.stop_processing()

        # Final statistics
        console.print("\n[cyan]Final Statistics:[/cyan]")
        console.print(f"  Chunks processed: {stats['chunks_processed']}")
        console.print(f"  Total text length: {stats['total_text_length']} characters")
        console.print(f"  Total time: {time.time() - stats['start_time']:.1f} seconds")

        if transcriber.session_transcript:
            saved_files = transcriber.save_transcript("example_3_programmatic")
            console.print(
                f"[green]Saved programmatic transcript: {saved_files}[/green]"
            )


def example_4_batch_processing():
    """
    Example 4: Simulate batch processing of multiple short sessions
    """
    console.print("[bold blue]Example 4: Batch Processing Simulation[/bold blue]")

    # Configuration for batch processing
    config = AppConfig()
    config.whisper.model_size = "tiny"  # Fast for demo
    config.audio.chunk_duration = 2.0  # Shorter chunks

    sessions = ["meeting_intro", "project_discussion", "action_items"]

    for i, session_name in enumerate(sessions, 1):
        console.print(f"\n[cyan]Processing session {i}/3: {session_name}[/cyan]")

        # Fresh instances for each session
        audio_handler = AudioHandler(config.audio)
        transcriber = RealTimeTranscriber(config.whisper, config.output)

        try:
            if audio_handler.start_recording():
                transcriber.start_processing(audio_handler)

                console.print(f"[green]Recording {session_name}...[/green]")
                console.print(
                    "[dim]Speak for a few seconds, then wait for next session...[/dim]"
                )

                # Record for 10 seconds per session
                time.sleep(10)

        except KeyboardInterrupt:
            console.print("\n[yellow]Batch processing interrupted...[/yellow]")
            break

        finally:
            audio_handler.stop_recording()
            transcriber.stop_processing()

            if transcriber.session_transcript:
                saved_files = transcriber.save_transcript(f"batch_{session_name}")
                console.print(f"[green]Saved {session_name}: {saved_files}[/green]")

            # Small break between sessions
            if i < len(sessions):
                console.print("[dim]Moving to next session in 2 seconds...[/dim]")
                time.sleep(2)

    console.print("\n[blue]Batch processing completed![/blue]")


def example_5_transcript_analysis():
    """
    Example 5: Transcript analysis and search functionality
    """
    console.print("[bold blue]Example 5: Transcript Analysis[/bold blue]")

    # Load existing transcript for analysis (if available)
    config = AppConfig()
    transcriber = RealTimeTranscriber(config.whisper, config.output)

    # For demo, create some sample transcript entries
    from meeting_transcriber.transcriber import TranscriptEntry

    sample_entries = [
        TranscriptEntry("Welcome to today's project meeting", time.time(), 0.1),
        TranscriptEntry(
            "Let's discuss the quarterly budget and expenses", time.time() + 5, 0.2
        ),
        TranscriptEntry(
            "The budget looks good for this quarter", time.time() + 10, 0.15
        ),
        TranscriptEntry(
            "We need to plan the next project phase", time.time() + 15, 0.18
        ),
        TranscriptEntry(
            "Action items include budget review and planning", time.time() + 20, 0.12
        ),
    ]

    transcriber.session_transcript = sample_entries

    console.print("\n[cyan]Sample transcript loaded with 5 entries[/cyan]")

    # Demonstrate search functionality
    search_terms = ["budget", "project", "planning", "nonexistent"]

    for term in search_terms:
        results = transcriber.search_transcript(term)
        console.print(f"\nSearch for '{term}': {len(results)} results")

        for result in results:
            console.print(f"  [{result.formatted_time}] {result.text}")

    # Get full transcript text
    full_text = transcriber.get_transcript_text()
    console.print(f"\n[blue]Full transcript ({len(full_text)} characters):[/blue]")
    console.print(f"[dim]{full_text}[/dim]")

    # Save analysis results
    saved_files = transcriber.save_transcript("example_5_analysis")
    console.print(f"\n[green]Analysis saved: {saved_files}[/green]")


def main():
    """
    Main function to run examples
    """
    console.print("[bold green]Meeting Transcriber Examples[/bold green]")
    console.print("Choose an example to run:")
    console.print("1. Basic transcription")
    console.print("2. Custom configuration")
    console.print("3. Programmatic control")
    console.print("4. Batch processing simulation")
    console.print("5. Transcript analysis")
    console.print("0. Exit")

    while True:
        try:
            choice = input("\nEnter your choice (0-5): ").strip()

            if choice == "0":
                console.print("[blue]Goodbye![/blue]")
                break
            elif choice == "1":
                example_1_basic_transcription()
            elif choice == "2":
                example_2_custom_configuration()
            elif choice == "3":
                example_3_programmatic_control()
            elif choice == "4":
                example_4_batch_processing()
            elif choice == "5":
                example_5_transcript_analysis()
            else:
                console.print("[red]Invalid choice. Please enter 0-5.[/red]")

        except KeyboardInterrupt:
            console.print("\n[blue]Goodbye![/blue]")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")


if __name__ == "__main__":
    # Add numpy import for audio callback example
    try:
        import numpy as np
    except ImportError:
        print("NumPy is required for the examples. Install with: pip install numpy")
        exit(1)

    main()
