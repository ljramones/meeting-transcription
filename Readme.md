# Meeting Transcriber

Real-time meeting transcription service optimized for M4 Max MacBook with local processing only.

## Features

- 🎤 **Real-time transcription** using OpenAI Whisper
- 🌐 **Web interface** with live streaming and browser-based controls
- 💻 **Local processing only** - no internet required after setup
- 🚀 **Optimized for M4 Max** MacBook performance
- 📱 **Rich CLI interface** with live feedback
- 💾 **Multiple export formats** (TXT, JSON, SRT, VTT, CSV)
- 🔧 **YAML configuration** with environment variable overrides
- 📊 **Session statistics** and performance metrics
- 🎯 **Smart noise detection** to filter meaningful audio
- ⚡ **Makefile automation** for all development tasks
- 🧪 **Comprehensive test suite** (35 tests)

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

### CLI Interface

1. **Test your setup:**
   ```bash
   meeting-transcriber test
   # Or using make
   gmake test-setup
   ```

2. **List available audio devices:**
   ```bash
   meeting-transcriber devices
   # Or using make
   gmake devices
   ```

3. **Start transcribing:**
   ```bash
   meeting-transcriber transcribe
   # Or using make
   gmake run
   ```

### Web Interface

1. **Install web dependencies:**
   ```bash
   gmake web-install
   ```

2. **Start web server:**
   ```bash
   gmake web-dev
   ```

3. **Open browser:** http://localhost:8000

4. **Use the interface:**
   - Click "Connect" to establish connection
   - Select model and audio device
   - Click "Start Recording" for real-time transcription
   - Click "Save Transcript" when finished

## Usage

### CLI Commands

```bash
# Basic transcription
meeting-transcriber transcribe

# With specific model and device
meeting-transcriber transcribe --model large --device 1

# Custom output directory
meeting-transcriber transcribe --output-dir ~/MyTranscripts

# Using Makefile (recommended)
gmake run MODEL=medium DEVICE=1 OUTPUT_DIR=~/MyTranscripts
```

### Makefile Targets

```bash
gmake help           # Show all available targets
gmake run            # Start transcription
gmake web-dev        # Start web interface
gmake test           # Run test suite
gmake lint           # Check code quality
gmake build          # Build package
```

### Available Whisper Models

| Model  | Size | Memory | Speed | Accuracy | Best For |
|--------|------|---------|-------|----------|----------|
| tiny   | 39MB | 500MB  | ⚡⚡⚡⚡⚡ | ⭐ | Quick testing |
| base   | 74MB | 700MB  | ⚡⚡⚡⚡ | ⭐⭐ | Resource-constrained |
| small  | 244MB | 1GB   | ⚡⚡⚡ | ⭐⭐⭐ | Balanced usage |
| medium | 769MB | 2GB   | ⚡⚡ | ⭐⭐⭐⭐ | **Recommended for M4 Max** |
| large  | 1.5GB | 4GB   | ⚡ | ⭐⭐⭐⭐⭐ | Maximum accuracy |

## Configuration

### YAML Configuration

Create `configs/default.yaml`:

```yaml
whisper:
  model_size: medium
  language: en
  device: cpu

audio:
  sample_rate: 16000
  chunk_duration: 5.0
  noise_threshold: 0.01

output:
  output_dir: ./transcripts
  save_json: true
  save_txt: true
```

### Environment Variables

```bash
export WHISPER_MODEL=medium
export AUDIO_SAMPLE_RATE=16000
export OUTPUT_DIR=~/Documents/Transcripts
export DEBUG=true
```

### Command Line Options

```bash
# View current configuration
meeting-transcriber config-info
gmake config-info

# Use custom config file
meeting-transcriber --config-file configs/custom.yaml transcribe
```

## Output Formats

The transcriber saves transcripts in multiple formats:

- **TXT**: Plain text with timestamps
- **JSON**: Structured data with metadata
- **SRT**: Subtitle format for video
- **VTT**: WebVTT subtitle format  
- **CSV**: Spreadsheet-compatible format

Export additional formats:
```python
from meeting_transcriber.utils import export_transcript, load_transcript_file

# Load and export to SRT
data = load_transcript_file("transcript.json")
export_transcript(data, "transcript.srt", "srt")
```

## Performance

### For M4 Max MacBook

1. **Use medium or large models** - your hardware can handle them
2. **Close unnecessary applications** during long sessions
3. **Use external microphone** for better audio quality
4. **Monitor performance** with `gmake perf-test`

### Memory Usage

| Model | Typical RAM Usage |
|-------|-------------------|
| tiny  | ~500MB |
| base  | ~700MB |
| small | ~1GB |
| medium | ~2GB |
| large | ~4GB |

## Development

### Project Structure

```
meeting-transcriber/
├── src/meeting_transcriber/
│   ├── main.py          # CLI interface
│   ├── web_interface.py # Web interface with FastAPI
│   ├── transcriber.py   # Core transcription logic
│   ├── audio_handler.py # Audio capture and processing
│   ├── config.py        # Configuration with YAML support
│   └── utils.py         # Utility functions
├── tests/               # Comprehensive test suite (35 tests)
├── docs/               # Documentation
├── examples/           # Usage examples
├── configs/            # YAML configuration files
└── Makefile           # Development automation
```

### Development Workflow

```bash
# Setup development environment
gmake install-dev

# Run tests
gmake test

# Check code quality
gmake lint

# Format code
gmake fmt

# Build package
gmake build
```

### Running Tests

```bash
# Run all tests
gmake test

# Run with coverage
gmake test-cov

# Run specific test
gmake test-one TEST_FILE=tests/test_audio_handler.py::test_init
```

## Troubleshooting

### Quick Diagnostics

```bash
# Test complete setup
gmake test-setup

# Check dependencies
gmake debug-deps

# Check audio configuration
gmake debug-audio

# Run with debug output
gmake run DEBUG=1
```

### Common Issues

**"No audio input devices found"**
- Check microphone permissions in System Preferences > Security & Privacy > Microphone
- Run `gmake debug-audio` to diagnose

**"Model loading failed"**
- Ensure sufficient memory for chosen model
- Try smaller model: `gmake run MODEL=small`

**Web interface connection issues**
- Ensure port 8000 is available
- Check firewall settings
- Try `gmake web-dev` instead of `gmake web`

## Integration Examples

### Zoom/Teams Integration
```bash
# Use with virtual audio routing
gmake run DEVICE=2  # BlackHole or similar virtual device
```

### Batch Processing
```bash
# Process multiple files
for file in *.wav; do
    filename=$(basename "$file" .wav)
    gmake transcribe AUDIO_FILE="$file" FILENAME="$filename"
done
```

### API Usage
```python
from meeting_transcriber import RealTimeTranscriber, AudioHandler
from meeting_transcriber.config import AppConfig

# See examples/basic_usage.py for complete examples
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests: `gmake test`
5. Check code quality: `gmake lint`
6. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- OpenAI Whisper for the excellent speech recognition model
- SoundDevice library for reliable audio handling
- Rich library for beautiful terminal output
- FastAPI for the web interface framework

## Changelog

### v1.0.0
- Initial release with CLI and web interfaces
- Real-time transcription with OpenAI Whisper
- Multiple export formats (TXT, JSON, SRT, VTT, CSV)
- YAML configuration system
- Comprehensive test suite (35 tests)
- Makefile automation
- M4 Max optimization
- Professional project structure