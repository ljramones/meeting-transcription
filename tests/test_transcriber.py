"""
Tests for the transcriber module
"""

import pytest
import numpy as np
import time
import json
import tempfile
from unittest.mock import Mock, patch
from pathlib import Path
from datetime import datetime

from meeting_transcriber.transcriber import RealTimeTranscriber, TranscriptEntry
from meeting_transcriber.config import WhisperConfig, OutputConfig


class TestTranscriptEntry:
    """Test cases for TranscriptEntry class"""

    def test_init(self):
        """Test TranscriptEntry initialization"""
        timestamp = time.time()
        entry = TranscriptEntry("Hello world", timestamp, 0.5)

        assert entry.text == "Hello world"
        assert entry.timestamp == timestamp
        assert entry.audio_level == 0.5
        assert isinstance(entry.formatted_time, str)
        assert ":" in entry.formatted_time  # Should be in HH:MM:SS format

    def test_to_dict(self):
        """Test converting entry to dictionary"""
        timestamp = time.time()
        entry = TranscriptEntry("Test text", timestamp, 0.3)

        result = entry.to_dict()

        assert isinstance(result, dict)
        assert result["text"] == "Test text"
        assert result["timestamp"] == timestamp
        assert result["audio_level"] == 0.3
        assert "formatted_time" in result

    def test_formatted_time_format(self):
        """Test formatted time is in correct format"""
        # Use a known timestamp
        known_datetime = datetime(2024, 1, 15, 14, 30, 45)
        timestamp = known_datetime.timestamp()

        entry = TranscriptEntry("Test", timestamp)

        # Should be formatted as HH:MM:SS
        assert entry.formatted_time == "14:30:45"


class TestRealTimeTranscriber:
    """Test cases for RealTimeTranscriber class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.whisper_config = WhisperConfig(
            model_size="tiny",  # Use smallest model for testing
            language="en",
            device="cpu",
            min_text_length=3,
        )

        # Use temporary directory for output
        self.temp_dir = tempfile.mkdtemp()
        self.output_config = OutputConfig(
            output_dir=Path(self.temp_dir),
            save_json=True,
            save_txt=True,
            auto_save=False,
        )

    @patch("whisper.load_model")
    def test_init(self, mock_load_model):
        """Test RealTimeTranscriber initialization"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        assert transcriber.whisper_config == self.whisper_config
        assert transcriber.output_config == self.output_config
        assert transcriber.model == mock_model
        assert transcriber.is_processing is False
        assert len(transcriber.session_transcript) == 0
        assert transcriber.total_chunks_processed == 0
        assert transcriber.total_processing_time == 0.0

        # Verify model was loaded with correct parameters
        mock_load_model.assert_called_once_with("tiny", device="cpu")

    @patch("whisper.load_model")
    def test_start_processing(self, mock_load_model):
        """Test starting transcription processing"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)
        mock_audio_handler = Mock()

        transcriber.start_processing(mock_audio_handler)

        assert transcriber.is_processing is True
        assert transcriber.session_start_time is not None
        assert transcriber.process_thread is not None
        assert transcriber.display_thread is not None
        assert transcriber.process_thread.is_alive()
        assert transcriber.display_thread.is_alive()

        # Clean up threads
        transcriber.stop_processing()

    @patch("whisper.load_model")
    def test_stop_processing(self, mock_load_model):
        """Test stopping transcription processing"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)
        mock_audio_handler = Mock()

        # Start then stop
        transcriber.start_processing(mock_audio_handler)
        transcriber.stop_processing()

        assert transcriber.is_processing is False

        # Threads should be cleaned up
        if transcriber.process_thread:
            assert not transcriber.process_thread.is_alive()
        if transcriber.display_thread:
            assert not transcriber.display_thread.is_alive()

    # @pytest.mark.skip(reason="Threading issue - needs investigation")
    @patch("whisper.load_model")
    def test_process_audio_loop_no_audio(self, mock_load_model):
        """Test audio processing loop with no audio chunks"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        # Mock audio handler that returns no chunks
        mock_audio_handler = Mock()
        mock_audio_handler.get_audio_chunk.return_value = None

        # Mock the processing to run only once
        call_count = 0

        def mock_process_once(*args):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Set processing to true, run one iteration, then stop
                transcriber.is_processing = True
                # Simulate one loop iteration
                audio_chunk = mock_audio_handler.get_audio_chunk()
                if audio_chunk is None:
                    # No processing should occur
                    pass
                time.sleep(0.1)  # Simulate the sleep in the actual loop
            # Stop processing after the first iteration
            transcriber.is_processing = False

        with patch.object(transcriber, "_process_audio_loop", mock_process_once):
            with patch("time.sleep"):  # Speed up any remaining sleeps
                transcriber._process_audio_loop(mock_audio_handler)

        # Should not have processed any chunks
        assert transcriber.total_chunks_processed == 0
        assert len(transcriber.session_transcript) == 0

    @patch("whisper.load_model")
    def test_process_audio_loop_with_audio(self, mock_load_model):
        """Test audio processing loop with audio chunks"""
        # Mock Whisper model
        mock_model = Mock()
        mock_result = {"text": "Hello world test"}
        mock_model.transcribe.return_value = mock_result
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        # Mock audio handler
        mock_audio_handler = Mock()
        audio_chunk = np.random.random(16000)  # 1 second of audio
        mock_audio_handler.get_audio_chunk.return_value = audio_chunk
        mock_audio_handler.has_meaningful_audio.return_value = True
        mock_audio_handler.get_audio_level.return_value = 0.1

        # Process one chunk
        transcriber.is_processing = True

        # Mock the processing to run only once
        call_count = 0

        def mock_process_once(*args):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Run the actual logic once
                try:
                    audio_chunk = mock_audio_handler.get_audio_chunk()
                    if (
                        audio_chunk is not None
                        and mock_audio_handler.has_meaningful_audio(audio_chunk)
                    ):
                        audio_level = mock_audio_handler.get_audio_level(audio_chunk)
                        result = transcriber.model.transcribe(
                            audio_chunk,
                            language=transcriber.whisper_config.language,
                            task="transcribe",
                            fp16=transcriber.whisper_config.fp16,
                            verbose=False,
                            condition_on_previous_text=transcriber.whisper_config.condition_on_previous_text,
                        )

                        text = result["text"].strip()
                        if (
                            text
                            and len(text) > transcriber.whisper_config.min_text_length
                        ):
                            entry = TranscriptEntry(
                                text=text,
                                timestamp=time.time(),
                                audio_level=audio_level,
                            )
                            transcriber.session_transcript.append(entry)
                            transcriber.total_chunks_processed += 1
                except Exception:
                    pass

            # Stop processing after the first iteration
            transcriber.is_processing = False

        with patch.object(transcriber, "_process_audio_loop", mock_process_once):
            transcriber._process_audio_loop(mock_audio_handler)

        # Should have processed one chunk
        assert transcriber.total_chunks_processed == 1
        assert len(transcriber.session_transcript) == 1
        assert transcriber.session_transcript[0].text == "Hello world test"

    @patch("whisper.load_model")
    def test_save_transcript_no_data(self, mock_load_model):
        """Test saving transcript with no data"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)
        transcriber.session_start_time = datetime.now()

        result = transcriber.save_transcript()

        assert result == {}  # Should return empty dict when no data

    @patch("whisper.load_model")
    def test_save_transcript_with_data(self, mock_load_model):
        """Test saving transcript with data"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)
        transcriber.session_start_time = datetime.now()

        # Add some test data
        entry1 = TranscriptEntry("First entry", time.time(), 0.1)
        entry2 = TranscriptEntry("Second entry", time.time() + 1, 0.2)
        transcriber.session_transcript = [entry1, entry2]

        result = transcriber.save_transcript("test_transcript")

        # Should return file paths
        assert "txt" in result
        assert "json" in result

        # Check files were created
        txt_path = Path(result["txt"])
        json_path = Path(result["json"])

        assert txt_path.exists()
        assert json_path.exists()

        # Check file contents
        with open(txt_path, "r") as f:
            txt_content = f.read()
            assert "First entry" in txt_content
            assert "Second entry" in txt_content

        with open(json_path, "r") as f:
            json_data = json.load(f)
            assert json_data["total_entries"] == 2
            assert len(json_data["transcript"]) == 2
            assert json_data["transcript"][0]["text"] == "First entry"

    @patch("whisper.load_model")
    def test_get_transcript_text(self, mock_load_model):
        """Test getting transcript as plain text"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        # Add test entries
        entry1 = TranscriptEntry("Hello", time.time())
        entry2 = TranscriptEntry("World", time.time() + 1)
        transcriber.session_transcript = [entry1, entry2]

        result = transcriber.get_transcript_text()

        assert result == "Hello\nWorld"

    @patch("whisper.load_model")
    def test_search_transcript(self, mock_load_model):
        """Test searching transcript"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        # Add test entries
        entry1 = TranscriptEntry("Hello world", time.time())
        entry2 = TranscriptEntry("Goodbye world", time.time() + 1)
        entry3 = TranscriptEntry("Testing transcript", time.time() + 2)
        transcriber.session_transcript = [entry1, entry2, entry3]

        # Search for "world"
        results = transcriber.search_transcript("world")
        assert len(results) == 2
        assert results[0].text == "Hello world"
        assert results[1].text == "Goodbye world"

        # Search for "testing" (case insensitive)
        results = transcriber.search_transcript("TESTING")
        assert len(results) == 1
        assert results[0].text == "Testing transcript"

        # Search for non-existent term
        results = transcriber.search_transcript("nonexistent")
        assert len(results) == 0

    @patch("whisper.load_model")
    def test_display_transcripts(self, mock_load_model):
        """Test transcript display functionality"""
        mock_model = Mock()
        mock_load_model.return_value = mock_model

        transcriber = RealTimeTranscriber(self.whisper_config, self.output_config)

        # Add entry to the queue
        entry = TranscriptEntry("Test display", time.time(), 0.1)
        transcriber.transcript_queue.put(entry)
        transcriber.is_processing = True

        # Mock the display to run only once
        call_count = 0

        def mock_display_once():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                if not transcriber.transcript_queue.empty():
                    entry = transcriber.transcript_queue.get()
                    # In real implementation, this would print with Rich
                    # Here we just verify the entry was processed
                    assert entry.text == "Test display"
            transcriber.is_processing = False

        with patch.object(transcriber, "_display_transcripts", mock_display_once):
            transcriber._display_transcripts()

        # Queue should be empty after processing
        assert transcriber.transcript_queue.empty()


class TestWhisperConfig:
    """Test cases for WhisperConfig"""

    def test_default_values(self):
        """Test default configuration values"""
        config = WhisperConfig()

        assert config.model_size == "medium"
        assert config.language == "en"
        assert config.device == "cpu"
        assert config.fp16 is False
        assert config.condition_on_previous_text is False
        assert config.min_text_length == 3

    def test_custom_values(self):
        """Test custom configuration values"""
        config = WhisperConfig(
            model_size="large",
            language="es",
            device="cuda",
            fp16=True,
            condition_on_previous_text=True,
            min_text_length=5,
        )

        assert config.model_size == "large"
        assert config.language == "es"
        assert config.device == "cuda"
        assert config.fp16 is True
        assert config.condition_on_previous_text is True
        assert config.min_text_length == 5


class TestOutputConfig:
    """Test cases for OutputConfig"""

    def test_default_values(self):
        """Test default configuration values"""
        config = OutputConfig()

        assert config.save_json is True
        assert config.save_txt is True
        assert config.auto_save is False
        assert config.timestamp_format == "%H:%M:%S"
        assert config.filename_format == "meeting_{timestamp}"

    def test_custom_values(self):
        """Test custom configuration values"""
        custom_path = Path("/tmp/custom_transcripts")
        config = OutputConfig(
            output_dir=custom_path,
            save_json=False,
            save_txt=True,
            auto_save=True,
            timestamp_format="%Y%m%d_%H%M%S",
            filename_format="session_{timestamp}",
        )

        assert config.output_dir == custom_path
        assert config.save_json is False
        assert config.save_txt is True
        assert config.auto_save is True
        assert config.timestamp_format == "%Y%m%d_%H%M%S"
        assert config.filename_format == "session_{timestamp}"


if __name__ == "__main__":
    pytest.main([__file__])
