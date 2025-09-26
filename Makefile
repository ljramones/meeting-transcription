# =========================================
# Meeting Transcriber — Orchestrator (gmake)
# =========================================
.RECIPEPREFIX := >

# ---- Config (override on the command line) -------------------------------
MODEL            ?= medium          # tiny|base|small|medium|large
DEVICE           ?= 0               # audio device index
OUTPUT_DIR       ?= ./transcripts
WHISPER_DEVICE   ?= cpu             # cpu|cuda|mps
LANGUAGE         ?= en              # language code
CHUNK_DURATION   ?= 5.0             # seconds
NOISE_THRESHOLD  ?= 0.01            # audio level threshold

# Output roots
OUT_ROOT         ?= ./output
TRANSCRIPTS_DIR  ?= $(OUT_ROOT)/transcripts
LOGS_DIR         ?= $(OUT_ROOT)/logs
TESTS_DIR        ?= tests

# Python environment
PY               ?= python3
PYTEST           ?= pytest
PYTEST_OPTS      ?=
RUFF             ?= ruff
BLACK            ?= black
MYPY             ?= mypy

# Lint paths
LINT_PATHS       ?= src/meeting_transcriber tests/ examples/

# Per-command inputs (override on the command line)
AUDIO_FILE       ?=
TRANSCRIPT       ?=
FILENAME         ?=
TEST_FILE        ?=

# UX toggles
DEBUG            ?= 0
QUIET            ?= 0
SAVE_JSON        ?= 1
SAVE_TXT         ?= 1
AUTO_SAVE        ?= 0

# ---- Sanitize config (strip stray whitespace) ----------------------------
MODEL            := $(strip $(MODEL))
DEVICE           := $(strip $(DEVICE))
OUTPUT_DIR       := $(strip $(OUTPUT_DIR))
WHISPER_DEVICE   := $(strip $(WHISPER_DEVICE))
LANGUAGE         := $(strip $(LANGUAGE))
CHUNK_DURATION   := $(strip $(CHUNK_DURATION))
NOISE_THRESHOLD  := $(strip $(NOISE_THRESHOLD))
OUT_ROOT         := $(strip $(OUT_ROOT))
TRANSCRIPTS_DIR  := $(strip $(TRANSCRIPTS_DIR))
LOGS_DIR         := $(strip $(LOGS_DIR))
TESTS_DIR        := $(strip $(TESTS_DIR))
PY               := $(strip $(PY))
PYTEST           := $(strip $(PYTEST))
PYTEST_OPTS      := $(strip $(PYTEST_OPTS))
RUFF             := $(strip $(RUFF))
BLACK            := $(strip $(BLACK))
MYPY             := $(strip $(MYPY))
LINT_PATHS       := $(strip $(LINT_PATHS))
AUDIO_FILE       := $(strip $(AUDIO_FILE))
TRANSCRIPT       := $(strip $(TRANSCRIPT))
FILENAME         := $(strip $(FILENAME))
TEST_FILE        := $(strip $(TEST_FILE))
DEBUG            := $(strip $(DEBUG))
QUIET            := $(strip $(QUIET))
SAVE_JSON        := $(strip $(SAVE_JSON))
SAVE_TXT         := $(strip $(SAVE_TXT))
AUTO_SAVE        := $(strip $(AUTO_SAVE))

# ---- Helpers --------------------------------------------------------------
NOW              := $(shell date +%Y%m%d-%H%M%S)

# Guess last transcript (most recent *.json)
LAST_TRANSCRIPT  := $(shell ls -t $(TRANSCRIPTS_DIR)/*.json 2>/dev/null | head -n1)

# ---- Phony ----------------------------------------------------------------
.PHONY: help whereis run test-setup devices config-info \
        install install-dev test test-one test-cov \
        lint fmt lint-fix format-check clean build upload \
        transcribe open last stats debug-deps debug-audio \
        perf-test download-models venv git-setup \
        r t d c o l s b u \
        clean veryclean

help:
> echo "Meeting Transcriber Targets:"
> echo "  run            Start real-time transcription with current config"
> echo "  test-setup     Test transcription setup (model loading, audio devices)"
> echo "  devices        List available audio input devices"
> echo "  config-info    Show current configuration"
> echo "  transcribe     Transcribe specific audio file (set AUDIO_FILE=/path/to/audio)"
> echo "  install        Install package and dependencies"
> echo "  install-dev    Install package with development dependencies"
> echo "  test           Run pytest on $(TESTS_DIR) (PYTHONPATH=./src)"
> echo "  test-one       Run a single test (set TEST_FILE=tests/file.py::test_name)"
> echo "  test-cov       Run pytest with coverage and term-missing report"
> echo "  lint           Run ruff check on $(LINT_PATHS)"
> echo "  fmt            Run code formatting (black + ruff format)"
> echo "  lint-fix       Run ruff check --fix, then format (safe auto-fix)"
> echo "  format-check   Check code formatting without changes"
> echo "  perf-test      Run performance test with current model"
> echo "  download-models Download Whisper models (tiny, base, small, medium)"
> echo "  build          Build package for distribution"
> echo "  upload         Upload package to PyPI (requires credentials)"
> echo "  open           Open transcripts output folder"
> echo "  last           Show last transcript file path"
> echo "  stats          Show project statistics"
> echo "  debug-deps     Check dependency status"
> echo "  debug-audio    Debug audio device configuration"
> echo "  venv           Create virtual environment"
> echo "  git-setup      Initialize git repository"
> echo "  clean          Remove __pycache__ and tmp artifacts"
> echo "  veryclean      Also remove output/ folders"
> echo ""
> echo "Aliases: r=run  t=transcribe  d=devices  c=config-info  o=open  l=last  s=stats  b=build  u=upload"

whereis:
> echo "MODEL=$(MODEL)"
> echo "DEVICE=$(DEVICE) WHISPER_DEVICE=$(WHISPER_DEVICE)"
> echo "OUTPUT_DIR=$(OUTPUT_DIR)"
> echo "LANGUAGE=$(LANGUAGE) CHUNK_DURATION=$(CHUNK_DURATION)"
> echo "NOISE_THRESHOLD=$(NOISE_THRESHOLD)"
> echo "DEBUG=$(DEBUG) QUIET=$(QUIET)"
> echo "SAVE_JSON=$(SAVE_JSON) SAVE_TXT=$(SAVE_TXT) AUTO_SAVE=$(AUTO_SAVE)"
> echo "OUT_ROOT=$(OUT_ROOT)"
> echo "TRANSCRIPTS_DIR=$(TRANSCRIPTS_DIR)"
> echo "LOGS_DIR=$(LOGS_DIR)"
> echo -n "meeting-transcriber: " ; which meeting-transcriber || echo "<not installed>"
> echo -n "whisper: " ; $(PY) -c "import whisper; print('OK')" 2>/dev/null || echo "MISSING"
> echo -n "sounddevice: " ; $(PY) -c "import sounddevice; print('OK')" 2>/dev/null || echo "MISSING"

# ---- Main commands --------------------------------------------------------
run:
> echo "==> Starting real-time transcription"
> @if ! command -v meeting-transcriber >/dev/null 2>&1; then \
>   echo "❌ meeting-transcriber not found. Run 'gmake install' first."; \
>   exit 1; \
> fi
> $(if $(filter 1,$(DEBUG)),meeting-transcriber --debug,meeting-transcriber) transcribe \
>   --model "$(MODEL)" \
>   $(if $(filter-out 0,$(DEVICE)),--device "$(DEVICE)",) \
>   --output-dir "$(OUTPUT_DIR)"

test-setup:
> echo "==> Testing transcription setup"
> @if ! command -v meeting-transcriber >/dev/null 2>&1; then \
>   echo "❌ meeting-transcriber not found. Run 'gmake install' first."; \
>   exit 1; \
> fi
> $(if $(filter 1,$(DEBUG)),meeting-transcriber --debug,meeting-transcriber) test \
>   $(if $(filter-out medium,$(MODEL)),--model "$(MODEL)",)

devices:
> echo "==> Listing available audio devices"
> @if ! command -v meeting-transcriber >/dev/null 2>&1; then \
>   echo "❌ meeting-transcriber not found. Run 'gmake install' first."; \
>   exit 1; \
> fi
> meeting-transcriber devices

config-info:
> echo "==> Current configuration"
> @if ! command -v meeting-transcriber >/dev/null 2>&1; then \
>   echo "❌ meeting-transcriber not found. Run 'gmake install' first."; \
>   exit 1; \
> fi
> meeting-transcriber config-info

transcribe:
> : $${AUDIO_FILE:?Usage: gmake transcribe AUDIO_FILE='/path/to/audio.wav' [FILENAME=output_name]}; \
> echo "==> Transcribing audio file: $$AUDIO_FILE"; \
> $(PY) -c " \
> from meeting_transcriber import RealTimeTranscriber, AudioHandler; \
> from meeting_transcriber.config import AppConfig, WhisperConfig, OutputConfig; \
> from pathlib import Path; \
> import numpy as np; \
> import soundfile as sf; \
> import time; \
> print('Loading audio file...'); \
> audio_data, sample_rate = sf.read('$$AUDIO_FILE'); \
> if audio_data.ndim > 1: audio_data = audio_data.mean(axis=1); \
> if sample_rate != 16000: \
>     from scipy import signal; \
>     num_samples = int(len(audio_data) * 16000 / sample_rate); \
>     audio_data = signal.resample(audio_data, num_samples); \
> whisper_config = WhisperConfig(model_size='$(MODEL)', device='$(WHISPER_DEVICE)', language='$(LANGUAGE)'); \
> output_config = OutputConfig(output_dir=Path('$(OUTPUT_DIR)'), save_json=$(SAVE_JSON), save_txt=$(SAVE_TXT)); \
> transcriber = RealTimeTranscriber(whisper_config, output_config); \
> transcriber.session_start_time = __import__('datetime').datetime.now(); \
> print('Transcribing...'); \
> result = transcriber.model.transcribe(audio_data, language='$(LANGUAGE)'); \
> from meeting_transcriber.transcriber import TranscriptEntry; \
> entry = TranscriptEntry(result['text'], time.time(), 0.1); \
> transcriber.session_transcript = [entry]; \
> saved = transcriber.save_transcript('$(or $(FILENAME),file_transcription)'); \
> print(f'Saved: {saved}'); \
> "

# ---- Installation and setup ----------------------------------------------
install:
> pip install -e .

install-dev:
> pip install -e .[dev]
> pip install build twine

venv:
> $(PY) -m venv venv
> @echo "Virtual environment created. Activate with:"
> @echo "source venv/bin/activate"

git-setup:
> git init
> git add .
> git commit -m "Initial commit: Meeting Transcriber v1.0.0"
> @echo "Git repository initialized. Add remote with:"
> @echo "git remote add origin <your-repo-url>"

# ---- Testing --------------------------------------------------------------
test:
> PYTHONPATH=./src:$PYTHONPATH $(PYTEST) -v $(TESTS_DIR) $(PYTEST_OPTS)

test-one:
> : ${TEST_FILE:?Usage: gmake test-one TEST_FILE=tests/file.py::test_name}; \
> PYTHONPATH=./src:$PYTHONPATH $(PYTEST) -v "$TEST_FILE" $(PYTEST_OPTS)

test-cov:
> @if ! command -v pytest-cov >/dev/null 2>&1; then \
>   echo "❌ pytest-cov not found. Install with: pip install pytest-cov"; \
>   exit 1; \
> fi
> PYTHONPATH=./src:$PYTHONPATH $(PYTEST) --cov=src/meeting_transcriber --cov-report=term-missing --cov-report=html $(TESTS_DIR) $(PYTEST_OPTS)

# ---- Code quality --------------------------------------------------------
lint:
> $(RUFF) check $(LINT_PATHS)

fmt:
> $(BLACK) $(LINT_PATHS)
> $(RUFF) format $(LINT_PATHS)

lint-fix:
> $(RUFF) check --fix $(LINT_PATHS)
> $(RUFF) format $(LINT_PATHS)

format-check:
> $(BLACK) --check $(LINT_PATHS)

# ---- Build and distribution ----------------------------------------------
build:
> $(PY) -m build

upload: build
> $(PY) -m twine upload dist/*

# ---- Web interface -------------------------------------------------------
web-install:
> pip install fastapi uvicorn

web:
> @if ! python -c "import fastapi, uvicorn" 2>/dev/null; then \
>   echo "❌ FastAPI not installed. Run 'gmake web-install' first."; \
>   exit 1; \
> fi
> @echo "🌐 Starting web interface at http://localhost:8000"
> uvicorn meeting_transcriber.web_interface:app --reload --host 0.0.0.0 --port 8000

web-dev:
> @if ! python -c "import fastapi, uvicorn" 2>/dev/null; then \
>   echo "❌ FastAPI not installed. Run 'gmake web-install' first."; \
>   exit 1; \
> fi
> @echo "🌐 Starting web interface in development mode at http://localhost:8000"
> PYTHONPATH=./src uvicorn meeting_transcriber.web_interface:app --reload --host 0.0.0.0 --port 8000
open:
> $(PY) -c "import webbrowser, pathlib; webbrowser.open(pathlib.Path('$(OUTPUT_DIR)').expanduser().resolve().as_uri())"

last:
> @if [ -n "$(LAST_TRANSCRIPT)" ]; then echo "$(LAST_TRANSCRIPT)"; else echo "No transcripts found in $(TRANSCRIPTS_DIR)"; fi

stats:
> @echo "Project Statistics:"
> @echo "==================="
> @find src/ -name "*.py" | xargs wc -l | tail -1 | awk '{print "Python lines: " $$1}'
> @find tests/ -name "*.py" | xargs wc -l | tail -1 | awk '{print "Test lines: " $$1}'
> @echo "Test files: $$(find tests/ -name 'test_*.py' | wc -l)"
> @echo "Source files: $$(find src/ -name '*.py' | wc -l)"

debug-deps:
> @echo "==> Dependency status:"
> @echo -n "whisper: " ; $(PY) -c "import whisper; print(f'OK (version: {whisper.__version__})')" 2>/dev/null || echo "MISSING"
> @echo -n "sounddevice: " ; $(PY) -c "import sounddevice; print(f'OK (version: {sounddevice.__version__})')" 2>/dev/null || echo "MISSING"
> @echo -n "numpy: " ; $(PY) -c "import numpy; print(f'OK (version: {numpy.__version__})')" 2>/dev/null || echo "MISSING"
> @echo -n "rich: " ; $(PY) -c "import rich; print(f'OK (version: {rich.__version__})')" 2>/dev/null || echo "MISSING"
> @echo -n "click: " ; $(PY) -c "import click; print(f'OK (version: {click.__version__})')" 2>/dev/null || echo "MISSING"
> @echo -n "pydantic: " ; $(PY) -c "import pydantic; print(f'OK (version: {pydantic.VERSION})')" 2>/dev/null || echo "MISSING"

debug-audio:
> @echo "==> Audio device information:"
> $(PY) -c "
> import sounddevice as sd
> print('Available audio devices:')
> devices = sd.query_devices()
> for i, device in enumerate(devices):
>     if device['max_input_channels'] > 0:
>         print(f'  {i}: {device[\"name\"]} ({device[\"max_input_channels\"]} ch, {device[\"default_samplerate\"]:.0f} Hz)')
> print()
> print('Default input device:', sd.default.device[0] if sd.default.device[0] is not None else 'None')
> "

perf-test:
> @echo "==> Running performance test with $(MODEL) model"
> $(PY) -c "
> import time
> from meeting_transcriber.config import WhisperConfig, OutputConfig
> from meeting_transcriber.transcriber import RealTimeTranscriber
> import tempfile
> from pathlib import Path
>
> config = WhisperConfig(model_size='$(MODEL)', device='$(WHISPER_DEVICE)')
> output_config = OutputConfig()
> output_config.output_dir = Path(tempfile.mkdtemp())
>
> print('Loading $(MODEL) model...')
> start = time.time()
> transcriber = RealTimeTranscriber(config, output_config)
> load_time = time.time() - start
> print(f'Model load time: {load_time:.2f}s')
> print('Performance test completed!')
> "

download-models:
> @echo "==> Downloading Whisper models (this may take a while)..."
> $(PY) -c "import whisper; print('Downloading tiny...'); whisper.load_model('tiny')"
> $(PY) -c "import whisper; print('Downloading base...'); whisper.load_model('base')"
> $(PY) -c "import whisper; print('Downloading small...'); whisper.load_model('small')"
> $(PY) -c "import whisper; print('Downloading medium...'); whisper.load_model('medium')"
> @echo "Core models downloaded. Use --model large to download large model on demand."

# ---- Aliases --------------------------------------------------------------
r: run
t: transcribe
d: devices
c: config-info
o: open
l: last
s: stats
b: build
u: upload

# ---- Cleanup --------------------------------------------------------------
clean:
> find . -name "__pycache__" -type d -prune -exec rm -rf {} +
> find . -name "*.pyc" -delete
> find . -name "*.pyo" -delete
> rm -rf .pytest_cache/
> rm -rf htmlcov/
> echo "==> Cleaned __pycache__, *.pyc, and test artifacts"

veryclean: clean
> rm -rf build/
> rm -rf dist/
> rm -rf *.egg-info/
> rm -rf "$(OUT_ROOT)"
> echo "==> Removed build artifacts and $(OUT_ROOT)/"