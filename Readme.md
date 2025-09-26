# Meeting Transcriber

Real-time meeting transcription service optimized for M4 Max MacBook with local processing only.

## Features

- 🎤 **Real-time transcription** using OpenAI Whisper
- 💻 **Local processing only** - no internet required
- 🚀 **Optimized for M4 Max** MacBook performance
- 📱 **Rich CLI interface** with live feedback
- 💾 **Multiple export formats** (TXT, JSON, SRT, VTT, CSV)
- 🔧 **Configurable settings** for audio and processing
- 📊 **Session statistics** and performance metrics
- 🎯 **Smart noise detection** to filter meaningful audio

## Installation

### Prerequisites

- Python 3.8+
- macOS (optimized for M4 Max)
- Microphone access permissions

### Install from source

```bash
# Clone the repository
git clone https://github.com/yourusername/meeting-transcriber.git
cd meeting-transcriber

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Install the package in development mode
pip install -e .
```

### Install as package

```bash
pip install meeting-transcriber
```

## Quick Start

1. **Test your setup:**
   ```bash
   meeting-transcriber test
   ```

2. **List available audio devices:**
   ```bash
   meeting-transcriber devices
   ```

3. **Start transcribing:**
   ```bash
   meeting-transcriber transcribe
   ```

4. **Start with specific model:**
   ```bash
   meeting-transcriber transcribe --model medium
   ```

## Usage

### Basic Transcription

```bash
# Start with default settings (medium model)
meeting-transcriber transcribe

# Use a specific Whisper model
meeting-transcriber transcribe --model large

# Specify audio device
meeting-transcriber transcribe --device 1

# Custom output directory
meeting-transcriber transcribe --output-dir ~/Documents/MyTranscripts
```

### Configuration

View current configuration:
```bash
meeting-transcriber config-info
```

### Available Whisper Models

| Model  | Size | Memory | Speed | Accuracy | Best For |
|--------|------|---------|-------|----------|----------|
| tiny   | 39MB | 500MB  | Fastest | Lowest | Quick testing |
| base   | 74MB | 700MB  | Fast | Low | Resource-constrained |
| small  | 244MB | 1GB   | Medium | Medium | Balanced usage |
| medium | 769MB | 2GB   | Medium-slow | Good | **Recommended for M4 Max** |
| large  | 1.5GB | 4GB   | Slow | Best | Maximum accuracy |

## Configuration

The application uses a configuration system that can be customized via:

1. **Environment variables**
2. **Configuration files** (coming soon)
3. **Command line options**

### Environment Variables

```bash
export WHISPER_MODEL=medium
export AUDIO_SAMPLE_RATE=16000
export OUTPUT_DIR=~/Documents/Transcripts
export DEBUG=true
```

### Audio Settings

- **Sample Rate**: 16kHz (optimal for Whisper)
- **Channels**: Mono (1 channel)
- **Chunk Duration**: 5 seconds (configurable)
- **Noise Threshold**: Automatic filtering of silence

## Output Formats

The transcriber can save transcripts in multiple formats:

- **TXT**: Plain text with timestamps
- **JSON**: Structured data with metadata
- **SRT**: Subtitle format
- **VTT**: WebVTT subtitle format  
- **CSV**: Spreadsheet-compatible format

## Performance Tips

### For M4 Max MacBook

1. **Use medium or large models** - your M4 Max can handle them
2. **Keep chunk duration at 5 seconds** for responsive real-time feel
3. **Use external microphone** for better audio quality
4. **Close unnecessary applications** during long sessions

### Memory Usage

| Model | Typical Memory Usage |
|-------|---------------------|
| tiny  | ~500MB |
| base  | ~700MB |
| small | ~1GB |
| medium | ~2GB |
| large | ~4GB |

## Troubleshooting

### Audio Issues

```bash
# Check available devices
meeting-transcriber devices

# Test your setup
meeting-transcriber test

# Grant microphone permissions in System Preferences
```

### Performance Issues

1. Try a smaller model: `--model small`
2. Check memory usage
3. Restart the application
4. Close other applications

### Common Errors

**"No audio input devices found"**
- Check microphone permissions in System Preferences > Security & Privacy > Microphone

**"Model loading failed"**
- Ensure you have sufficient memory
- Try a smaller model size

**"Audio callback errors"**
- Try a different audio device
- Check audio device isn't being used by another application

## Development

### Project Structure

```
meeting-transcriber/
├── src/meeting_transcriber/
│   ├── main.py          # CLI interface
│   ├── transcriber.py   # Core transcription logic
│   ├── audio_handler.py # Audio capture and processing
│   ├── config.py        # Configuration management
│   └── utils.py         # Utility functions
├── tests/               # Unit tests
├── docs/               # Documentation
└── examples/           # Usage examples
```

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
flake8 src/
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- OpenAI Whisper for the excellent speech recognition model
- SoundDevice library for reliable audio handling
- Rich library for beautiful terminal output

## Changelog

### v1.0.0
- Initial release
- Real-time transcription with Whisper
- Multiple export formats
- Rich CLI interface
- M4 Max optimization