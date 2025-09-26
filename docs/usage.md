# Meeting Transcriber Usage Guide

This guide provides detailed instructions on how to use the Meeting Transcriber for real-time speech-to-text transcription.

## Quick Start

### 1. Installation Verification

First, verify your installation is working:

```bash
# Using CLI directly
meeting-transcriber test

# Using gmake
gmake test-setup
```

This will check:
- Whisper model loading
- Audio device availability  
- Output directory permissions
- All dependencies

### 2. List Audio Devices

See available microphones:

```bash
# Using CLI directly
meeting-transcriber devices

# Using gmake
gmake devices
# Or the alias
gmake d
```

Example output:
```
🎧 Available audio input devices:
  0: Built-in Microphone (1 ch, 44100 Hz)
  1: External USB Mic (2 ch, 48000 Hz)
  2: Audio Interface Input (2 ch, 96000 Hz)
```

### 3. Start Transcribing

Basic transcription with default settings:

```bash
# Using CLI directly
meeting-transcriber transcribe

# Using gmake
gmake run
# Or the alias
gmake r
```

## Command Line Options

### Global Options

- `--debug`: Enable debug mode for troubleshooting
- `--config-file PATH`: Use custom configuration file

### Transcribe Command Options

```bash
meeting-transcriber transcribe [OPTIONS]
```

**Options:**
- `--model {tiny,base,small,medium,large}`: Choose Whisper model size
- `--device INDEX`: Specify audio device by index number
- `--output-dir PATH`: Set custom output directory

**Examples:**

```bash
# Using CLI directly
meeting-transcriber transcribe --model large
meeting-transcriber transcribe --device 1
meeting-transcriber transcribe --output-dir ~/MyMeetings
meeting-transcriber transcribe --model medium --device 1 --output-dir ~/Transcripts

# Using gmake with configuration
gmake run MODEL=large
gmake run MODEL=medium DEVICE=1
gmake run MODEL=large DEVICE=1 OUTPUT_DIR=~/MyMeetings
```

## Makefile Integration

The project includes a comprehensive Makefile for streamlined development and usage:

### Configuration Variables

Override these variables to customize behavior:

```bash
# Model and device settings
gmake run MODEL=large DEVICE=1 WHISPER_DEVICE=mps

# Output configuration  
gmake run OUTPUT_DIR=~/MyTranscripts

# Audio settings
gmake run CHUNK_DURATION=3.0 NOISE_THRESHOLD=0.005

# Debug mode
gmake run DEBUG=1
```

### Main Targets

**Basic Usage:**
```bash
gmake run            # Start real-time transcription
gmake test-setup     # Test setup and configuration
gmake devices        # List available audio devices  
gmake config-info    # Show current configuration
```

**File Transcription:**
```bash
gmake transcribe AUDIO_FILE=meeting.wav
gmake transcribe AUDIO_FILE=interview.mp3 FILENAME=my_interview
```

**Development:**
```bash
gmake install        # Install package
gmake install-dev    # Install with dev dependencies
gmake test           # Run tests
gmake test-cov       # Run tests with coverage
gmake lint           # Check code quality
gmake fmt            # Format code
gmake build          # Build package
```

**Utilities:**
```bash
gmake open           # Open transcripts folder
gmake last           # Show last transcript file
gmake stats          # Project statistics
gmake debug-deps     # Check dependencies
gmake debug-audio    # Debug audio setup
gmake perf-test      # Performance test
gmake download-models # Download Whisper models
```

**Aliases:**
```bash
gmake r              # Same as run
gmake t              # Same as transcribe
gmake d              # Same as devices
gmake c              # Same as config-info
gmake o              # Same as open
gmake l              # Same as last
gmake s              # Same as stats
gmake b              # Same as build
gmake u              # Same as upload
```

### View All Available Targets

```bash
gmake help
gmake whereis        # Show current configuration
```

## Web Interface

The Meeting Transcriber includes a modern web interface for browser-based transcription with real-time streaming.

### Setup Web Interface

```bash
# Install web dependencies
gmake web-install

# Start web server
gmake web-dev
```

### Access Web Interface

Open your browser to: http://localhost:8000

### Web Interface Features

**Real-time Transcription:**
- WebSocket connection for live streaming
- Real-time transcript display with timestamps
- Audio level indicators (🔊/🔉)
- Auto-scrolling transcript view

**Interactive Controls:**
- Connect/disconnect to transcription service
- Start/stop recording with visual feedback
- Save transcripts to files
- Model selection (tiny to large)
- Audio device selection

**Professional UI:**
- Clean, responsive design
- Status indicators with color coding
- Configuration panel
- Session management

### Web Interface Usage

1. **Start the web server:** `gmake web-dev`
2. **Open browser:** http://localhost:8000
3. **Click "Connect"** to establish WebSocket connection
4. **Select model and audio device** from dropdown menus
5. **Click "Start Recording"** to begin transcription
6. **Watch real-time transcripts** appear with timestamps
7. **Click "Stop Recording"** when finished
8. **Click "Save Transcript"** to save files to disk

### Web vs CLI Comparison

| Feature | CLI | Web Interface |
|---------|-----|---------------|
| Real-time transcription | ✅ | ✅ |
| Device selection | Interactive prompt | Dropdown menu |
| Model selection | Command line option | Dropdown menu |
| Live transcript display | Terminal output | Browser interface |
| Save functionality | Automatic prompt | Click button |
| Multiple sessions | New process | Refresh page |
| Remote access | SSH/terminal | Any browser |

### Web Interface Targets

```bash
gmake web-install    # Install FastAPI and uvicorn
gmake web-dev        # Start development server with reload
gmake web            # Start production server
```

### Device Selection

When multiple audio devices are available, you'll be prompted:

```
Select audio device (or press Enter for default): 1
```

### Graceful Shutdown

Press `Ctrl+C` to stop recording. You'll be prompted to save:

```
Save transcript? (y/n): y
Enter filename (or press Enter for default): my-meeting
```

## Model Selection Guide

Choose the right Whisper model for your needs:

| Model  | Size  | Memory | Speed | Accuracy | Best For |
|--------|-------|---------|-------|----------|----------|
| tiny   | 39MB  | 500MB  | ⚡⚡⚡⚡⚡ | ⭐ | Quick tests, very limited resources |
| base   | 74MB  | 700MB  | ⚡⚡⚡⚡ | ⭐⭐ | Basic transcription, older hardware |
| small  | 244MB | 1GB    | ⚡⚡⚡ | ⭐⭐⭐ | Good balance for most users |
| medium | 769MB | 2GB    | ⚡⚡ | ⭐⭐⭐⭐ | **Recommended for M4 Max** |
| large  | 1.5GB | 4GB    | ⚡ | ⭐⭐⭐⭐⭐ | Maximum accuracy, powerful hardware |

### Model Recommendations

- **M4 Max MacBook**: Use `medium` or `large`
- **M1/M2 MacBook**: Use `small` or `medium`  
- **Older Intel Mac**: Use `base` or `small`
- **Quick testing**: Use `tiny`

### Download Models in Advance

```bash
# Download core models (tiny, base, small, medium)
gmake download-models

# Large model downloads automatically when first used
gmake run MODEL=large
```

## Configuration

### Environment Variables

Set these to customize default behavior:

```bash
export WHISPER_MODEL=medium
export AUDIO_SAMPLE_RATE=16000
export OUTPUT_DIR=~/Documents/Transcripts
export DEBUG=true
```

### View Current Configuration

```bash
# Using CLI
meeting-transcriber config-info

# Using gmake
gmake config-info
# Or alias
gmake c

# Show detailed configuration
gmake whereis
```

Example output:
```
Current Configuration:

Audio Settings:
  Sample Rate: 16000 Hz
  Channels: 1
  Chunk Duration: 5.0s
  Noise Threshold: 0.01

Whisper Settings:
  Model Size: medium
  Language: en
  Device: cpu
  Min Text Length: 3

Output Settings:
  Output Directory: /Users/username/Documents/Transcripts
  Save JSON: True
  Save TXT: True
  Auto Save: False
```

## Output Formats

The transcriber saves files in multiple formats:

### Text File (.txt)
```
Meeting Transcript - 2024-01-15 14:30:15
============================================================

[14:30:20] Welcome everyone to today's meeting.
[14:30:25] Let's start with the quarterly review.
[14:30:30] The numbers look quite promising this quarter.
```

### JSON File (.json)
```json
{
  "session_start": "2024-01-15T14:30:15.123456",
  "session_end": "2024-01-15T15:30:20.654321",
  "total_entries": 45,
  "total_processing_time": 123.45,
  "avg_processing_time": 2.74,
  "whisper_config": {
    "model_size": "medium",
    "language": "en"
  },
  "transcript": [
    {
      "text": "Welcome everyone to today's meeting.",
      "timestamp": 1705327820.123,
      "formatted_time": "14:30:20",
      "audio_level": 0.087
    }
  ]
}
```

### Access Last Transcript

```bash
# Show path to last transcript
gmake last
# Or alias
gmake l

# Open transcripts folder
gmake open
# Or alias  
gmake o
```

## Real-Time Features

### Live Display

Transcripts appear in real-time with:
- **Timestamps**: When each phrase was spoken
- **Audio levels**: Visual indicator of speech volume
- **Processing time**: How long each chunk took to process

Example live output:
```
🔊 [14:30:20] Welcome everyone to today's meeting.
🔉 [14:30:25] Let's start with the quarterly review.
🔊 [14:30:30] The numbers look quite promising this quarter.
```

### Audio Level Indicators

- 🔊 **Loud/Clear**: Strong audio signal (>0.05 RMS)
- 🔉 **Normal**: Standard audio signal (≤0.05 RMS)

### Processing Feedback

```
🔄 Processing audio chunk (level: 0.087)...
⚡ Processed in 1.23s
```

## Performance Optimization

### For M4 Max MacBook

1. **Use medium or large models** - your hardware can handle them
2. **Close unnecessary apps** during long sessions
3. **Use external microphone** for better audio quality
4. **Ensure good lighting** if using built-in mic (reduces fan noise)

### Performance Testing

```bash
# Test performance with current model
gmake perf-test

# Test with specific model
gmake perf-test MODEL=large WHISPER_DEVICE=mps
```

### Memory Usage Guidelines

Monitor memory usage for long sessions:

| Model  | Typical RAM Usage |
|--------|-------------------|
| tiny   | ~500MB |
| base   | ~700MB |
| small  | ~1GB |
| medium | ~2GB |
| large  | ~4GB |

### Audio Quality Tips

1. **Use external microphone** when possible
2. **Minimize background noise**
3. **Speak clearly** and at consistent volume
4. **Position microphone** 6-12 inches from mouth
5. **Avoid echo-prone environments**

## Troubleshooting

### Debugging Tools

```bash
# Check dependencies
gmake debug-deps

# Check audio configuration
gmake debug-audio

# Run with debug mode
gmake run DEBUG=1

# Test setup
gmake test-setup
```

### Common Issues

**"No audio input devices found"**
```bash
# Check system permissions
# macOS: System Preferences > Security & Privacy > Microphone

# Debug audio setup
gmake debug-audio
```

**"Model loading failed"**
```bash
# Try smaller model
gmake run MODEL=small

# Check setup
gmake test-setup

# Check dependencies
gmake debug-deps
```

**"Audio callback errors"**
```bash
# List devices and try different one
gmake devices
gmake run DEVICE=1

# Debug audio configuration
gmake debug-audio
```

**Poor transcription quality**
1. Try larger model: `gmake run MODEL=large`
2. Check microphone positioning
3. Reduce background noise
4. Ensure stable internet (for initial model download)

### Debug Mode

Enable debug mode for detailed logging:

```bash
# Using CLI
meeting-transcriber --debug transcribe

# Using gmake
gmake run DEBUG=1
```

### Performance Issues

If transcription is slow:

1. **Use smaller model**: `gmake run MODEL=small`
2. **Close other applications**
3. **Check CPU usage**: Activity Monitor
4. **Ensure adequate RAM**: 8GB+ recommended

## Development Workflow

### Setup Development Environment

```bash
# Create virtual environment
gmake venv
source venv/bin/activate

# Install development dependencies
gmake install-dev

# Initialize git repository
gmake git-setup
```

### Code Quality

```bash
# Check code quality
gmake lint

# Auto-fix and format code
gmake lint-fix

# Just format code
gmake fmt

# Check formatting without changes
gmake format-check
```

### Testing

```bash
# Run all tests
gmake test

# Run with coverage
gmake test-cov

# Run specific test
gmake test-one TEST_FILE=tests/test_audio_handler.py::test_init
```

### Build and Distribution

```bash
# Build package
gmake build
# Or alias
gmake b

# Upload to PyPI (requires credentials)
gmake upload
# Or alias
gmake u
```

### Project Statistics

```bash
# Show project stats
gmake stats
# Or alias
gmake s
```

## Integration Examples

### Zoom/Teams Integration

While running a video call:

1. Start transcriber in separate terminal
2. Use "BlackHole" or similar for audio routing
3. Set transcriber to use virtual audio device

```bash
# Use specific audio device for virtual routing
gmake run DEVICE=2  # BlackHole device index
```

### Batch Processing

For multiple audio files:

```bash
# Process single file
gmake transcribe AUDIO_FILE=meeting1.wav FILENAME=meeting_notes

# Process multiple files with script
for file in *.wav; do
    filename=$(basename "$file" .wav)
    gmake transcribe AUDIO_FILE="$file" FILENAME="$filename"
done
```

### Scripted Usage

```bash
#!/bin/bash
# Auto-transcribe daily standup with gmake
DATE=$(date +%Y%m%d)
gmake run MODEL=medium OUTPUT_DIR=~/StandupNotes/ > standup_$DATE.log 2>&1
```

## Advanced Configuration

### Custom Chunk Duration

```bash
# Faster response (more CPU intensive)
gmake run CHUNK_DURATION=3.0

# Slower response (less CPU intensive)  
gmake run CHUNK_DURATION=10.0
```

### Noise Threshold Tuning

```bash
# More sensitive (picks up quieter speech)
gmake run NOISE_THRESHOLD=0.005

# Less sensitive (ignores more background noise)
gmake run NOISE_THRESHOLD=0.02
```

### Multiple Device Testing

```bash
# Test all available devices
gmake devices
for device in 0 1 2; do
    echo "Testing device $device"
    gmake run DEVICE=$device MODEL=tiny CHUNK_DURATION=2.0
done
```

## Best Practices

### For Meetings

1. **Test setup beforehand**: `gmake test-setup`
2. **Start early**: Begin recording before meeting starts
3. **Use consistent naming**: Include date and meeting type
4. **Save immediately**: Don't risk losing transcripts
5. **Review and edit**: Transcripts may need manual cleanup

### For Interviews

1. **Use large model**: `gmake run MODEL=large`
2. **External microphone** is essential
3. **Quiet environment** reduces errors
4. **Backup recording** recommended
5. **Speaker identification** may need manual addition

### For Lectures/Presentations

1. **Position near speaker** if possible
2. **Medium/large model** for technical terms: `gmake run MODEL=medium`
3. **Auto-save enabled** for long sessions: `gmake run AUTO_SAVE=1`
4. **Monitor performance** during session

## API Usage

For programmatic access, import the modules directly:

```python
from meeting_transcriber import RealTimeTranscriber, AudioHandler
from meeting_transcriber.config import AppConfig

# See examples/basic_usage.py for complete example
```

Run examples:
```bash
# Interactive examples
cd examples/
python basic_usage.py

# Or run all examples through make target (if implemented)
# gmake run-examples
```

## Maintenance and Cleanup

### Clean Up Build Artifacts

```bash
# Clean Python cache and temporary files
gmake clean

# Full cleanup including output directories
gmake veryclean
```

### Update Dependencies

```bash
# Reinstall with latest versions
gmake clean
gmake install-dev
gmake test
```

## Support

For issues and questions:

1. **Check this documentation** first
2. **Run diagnostic**: `gmake test-setup`
3. **Check dependencies**: `gmake debug-deps`
4. **Debug audio**: `gmake debug-audio`
5. **Enable debug mode**: `gmake run DEBUG=1`
6. **Check system requirements**: macOS with Python 3.8+
7. **View configuration**: `gmake whereis`