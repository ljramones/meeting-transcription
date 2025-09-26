"""
Tests for the audio handler module
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch
from meeting_transcriber.audio_handler import AudioHandler
from meeting_transcriber.config import AudioConfig


class TestAudioHandler:
    """Test cases for AudioHandler class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.config = AudioConfig(
            sample_rate=16000,
            channels=1,
            chunk_duration=2.0,
            noise_threshold=0.01,
            overlap_ratio=0.25,
            block_size=1024,
        )
        self.audio_handler = AudioHandler(self.config)

    def test_init(self):
        """Test AudioHandler initialization"""
        assert self.audio_handler.config == self.config
        assert self.audio_handler.is_recording is False
        assert len(self.audio_handler.audio_buffer) == 0
        assert self.audio_handler.total_samples == 0
        assert self.audio_handler.dropped_frames == 0

    def test_get_audio_level(self):
        """Test audio level calculation"""
        # Test with silence
        silence = np.zeros(1000)
        level = self.audio_handler.get_audio_level(silence)
        assert level == 0.0

        # Test with known signal
        signal = np.ones(1000) * 0.5
        level = self.audio_handler.get_audio_level(signal)
        assert abs(level - 0.5) < 0.001

        # Test with sine wave
        t = np.linspace(0, 1, 1000)
        sine_wave = 0.3 * np.sin(2 * np.pi * 440 * t)
        level = self.audio_handler.get_audio_level(sine_wave)
        expected_rms = 0.3 / np.sqrt(2)  # RMS of sine wave
        assert abs(level - expected_rms) < 0.01

    def test_has_meaningful_audio(self):
        """Test meaningful audio detection"""
        # Test with silence (below threshold)
        silence = np.zeros(1000)
        assert not self.audio_handler.has_meaningful_audio(silence)

        # Test with noise (above threshold)
        noise = np.random.normal(0, 0.1, 1000)
        assert self.audio_handler.has_meaningful_audio(noise)

        # Test with signal right at threshold
        threshold_signal = np.ones(1000) * self.config.noise_threshold
        # Should be right at the boundary
        level = self.audio_handler.get_audio_level(threshold_signal)
        assert abs(level - self.config.noise_threshold) < 0.001

    def test_buffer_operations(self):
        """Test audio buffer operations"""
        # Test clear buffer
        self.audio_handler.audio_buffer = [1, 2, 3, 4, 5]
        self.audio_handler.clear_buffer()
        assert len(self.audio_handler.audio_buffer) == 0

        # Test buffer duration calculation
        sample_rate = self.config.sample_rate
        buffer_size = sample_rate * 2  # 2 seconds of audio
        self.audio_handler.audio_buffer = [0.0] * buffer_size

        duration = self.audio_handler.get_buffer_duration()
        assert abs(duration - 2.0) < 0.001

    def test_get_audio_chunk_insufficient_data(self):
        """Test getting audio chunk when insufficient data"""
        # Empty buffer
        chunk = self.audio_handler.get_audio_chunk()
        assert chunk is None

        # Insufficient data
        needed_samples = int(self.config.sample_rate * self.config.chunk_duration)
        self.audio_handler.audio_buffer = [0.0] * (needed_samples - 100)

        chunk = self.audio_handler.get_audio_chunk()
        assert chunk is None

    def test_get_audio_chunk_sufficient_data(self):
        """Test getting audio chunk when sufficient data available"""
        # Fill buffer with enough data
        chunk_duration = 1.0  # 1 second
        needed_samples = int(self.config.sample_rate * chunk_duration)
        test_data = list(range(needed_samples * 2))  # Twice as much as needed

        self.audio_handler.audio_buffer = test_data.copy()

        chunk = self.audio_handler.get_audio_chunk(chunk_duration)

        # Check chunk properties
        assert chunk is not None
        assert isinstance(chunk, np.ndarray)
        assert len(chunk) == needed_samples

        # Check that buffer still has overlap data
        overlap_samples = int(needed_samples * self.config.overlap_ratio)
        expected_remaining = len(test_data) - needed_samples + overlap_samples
        assert len(self.audio_handler.audio_buffer) == expected_remaining

    @patch("sounddevice.query_devices")
    def test_get_available_devices(self, mock_query_devices):
        """Test getting available audio devices"""
        # Mock device data
        mock_devices = [
            {
                "name": "Built-in Microphone",
                "max_input_channels": 1,
                "default_samplerate": 44100,
            },
            {
                "name": "External Mic",
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Output Only",
                "max_input_channels": 0,
                "default_samplerate": 44100,
            },  # Should be filtered out
        ]
        mock_query_devices.return_value = mock_devices

        devices = self.audio_handler.get_available_devices()

        # Should only return input devices (first two)
        assert len(devices) == 2
        assert devices[0]["name"] == "Built-in Microphone"
        assert devices[1]["name"] == "External Mic"

        # Check device info structure
        for device in devices:
            assert "index" in device
            assert "name" in device
            assert "channels" in device
            assert "sample_rate" in device

    @patch("sounddevice.InputStream")
    def test_start_recording_success(self, mock_input_stream):
        """Test successful recording start"""
        mock_stream = Mock()
        mock_input_stream.return_value = mock_stream

        result = self.audio_handler.start_recording()

        assert result is True
        assert self.audio_handler.is_recording is True
        assert self.audio_handler.stream == mock_stream

        # Verify stream was configured correctly
        mock_input_stream.assert_called_once()
        call_kwargs = mock_input_stream.call_args[1]
        assert call_kwargs["samplerate"] == self.config.sample_rate
        assert call_kwargs["channels"] == self.config.channels
        assert call_kwargs["blocksize"] == self.config.block_size

        # Verify stream was started
        mock_stream.start.assert_called_once()

    @patch("sounddevice.InputStream")
    def test_start_recording_failure(self, mock_input_stream):
        """Test recording start failure"""
        mock_input_stream.side_effect = Exception("Audio device not available")

        result = self.audio_handler.start_recording()

        assert result is False
        assert self.audio_handler.is_recording is False

    def test_start_recording_already_recording(self):
        """Test starting recording when already recording"""
        self.audio_handler.is_recording = True

        result = self.audio_handler.start_recording()

        assert result is False  # Should return False, not start again

    def test_stop_recording_not_recording(self):
        """Test stopping recording when not recording"""
        # Should not raise an exception
        self.audio_handler.stop_recording()
        assert self.audio_handler.is_recording is False

    def test_stop_recording_success(self):
        """Test successful recording stop"""
        # Setup mock stream
        mock_stream = Mock()
        self.audio_handler.stream = mock_stream
        self.audio_handler.is_recording = True
        self.audio_handler.total_samples = 16000  # 1 second of audio

        self.audio_handler.stop_recording()

        assert self.audio_handler.is_recording is False
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()

    def test_audio_callback(self):
        """Test audio callback function"""
        # Mock audio data
        frames = 1024
        mock_indata = np.random.random((frames, 1)).astype(np.float32)

        initial_buffer_size = len(self.audio_handler.audio_buffer)
        initial_total_samples = self.audio_handler.total_samples

        # Call the callback
        self.audio_handler._audio_callback(mock_indata, frames, None, None)

        # Check that data was added to buffer
        assert len(self.audio_handler.audio_buffer) == initial_buffer_size + frames
        assert self.audio_handler.total_samples == initial_total_samples + frames

    def test_audio_callback_with_status(self):
        """Test audio callback with status flags"""
        import sounddevice as sd

        frames = 1024
        mock_indata = np.random.random((frames, 1)).astype(np.float32)
        mock_status = sd.CallbackFlags()

        # Call with status
        self.audio_handler._audio_callback(mock_indata, frames, None, mock_status)

        # Should still process the audio even with status
        assert len(self.audio_handler.audio_buffer) == frames

    def test_audio_callback_with_external_callback(self):
        """Test audio callback with external callback function"""
        external_callback = Mock()
        self.audio_handler.callback = external_callback

        frames = 1024
        mock_indata = np.random.random((frames, 1)).astype(np.float32)

        self.audio_handler._audio_callback(mock_indata, frames, None, None)

        # External callback should be called
        external_callback.assert_called_once()

        # Check the argument passed to external callback
        call_args = external_callback.call_args[0]
        assert isinstance(call_args[0], np.ndarray)
        assert len(call_args[0]) == frames

    def test_audio_callback_external_callback_exception(self):
        """Test audio callback when external callback raises exception"""
        external_callback = Mock(side_effect=Exception("Callback error"))
        self.audio_handler.callback = external_callback

        frames = 1024
        mock_indata = np.random.random((frames, 1)).astype(np.float32)

        # Should not raise exception, should handle gracefully
        self.audio_handler._audio_callback(mock_indata, frames, None, None)

        # Audio should still be processed despite callback error
        assert len(self.audio_handler.audio_buffer) == frames


class TestAudioConfig:
    """Test cases for AudioConfig"""

    def test_default_values(self):
        """Test default configuration values"""
        config = AudioConfig()

        assert config.sample_rate == 16000
        assert config.channels == 1
        assert config.chunk_duration == 5.0
        assert config.noise_threshold == 0.01
        assert config.overlap_ratio == 0.25
        assert config.block_size == 1024

    def test_custom_values(self):
        """Test custom configuration values"""
        config = AudioConfig(
            sample_rate=48000,
            channels=2,
            chunk_duration=3.0,
            noise_threshold=0.05,
            overlap_ratio=0.5,
            block_size=512,
        )

        assert config.sample_rate == 48000
        assert config.channels == 2
        assert config.chunk_duration == 3.0
        assert config.noise_threshold == 0.05
        assert config.overlap_ratio == 0.5
        assert config.block_size == 512


if __name__ == "__main__":
    pytest.main([__file__])
