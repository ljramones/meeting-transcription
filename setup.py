#!/usr/bin/env python3
"""
Setup script for meeting-transcriber package

This file provides backwards compatibility for older pip versions
and build systems that don't support pyproject.toml yet.
The actual configuration is in pyproject.toml.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

# Read requirements from requirements.txt
requirements_path = this_directory / "requirements.txt"
if requirements_path.exists():
    with open(requirements_path, 'r', encoding='utf-8') as f:
        requirements = [
            line.strip() for line in f
            if line.strip() and not line.startswith('#')
        ]
else:
    # Fallback requirements if file doesn't exist
    requirements = [
        "openai-whisper>=20231117",
        "sounddevice>=0.4.6",
        "numpy>=1.21.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "pydantic>=2.0.0",
        "python-dateutil>=2.8.0",
    ]

# Development dependencies
dev_requirements = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "black>=23.0.0",
    "flake8>=6.0.0",
    "mypy>=1.0.0",
]

setup(
    name="meeting-transcriber",
    version="1.0.0",
    description="Real-time meeting transcription service optimized for M4 Max MacBook",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/meeting-transcriber",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/meeting-transcriber/issues",
        "Source": "https://github.com/yourusername/meeting-transcriber",
        "Documentation": "https://github.com/yourusername/meeting-transcriber/blob/main/docs/usage.md",
    },
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": dev_requirements,
    },
    entry_points={
        "console_scripts": [
            "meeting-transcriber=meeting_transcriber.main:cli",
            "transcribe=meeting_transcriber.main:cli",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: MacOS",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
        "Topic :: Office/Business",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Utilities",
    ],
    keywords=[
        "transcription", "whisper", "meeting", "speech-to-text",
        "real-time", "audio", "macos", "m4-max", "ai"
    ],
    include_package_data=True,
    zip_safe=False,
    platforms=["macOS"],
)