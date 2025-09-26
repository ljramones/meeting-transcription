"""
Test package for meeting transcriber
"""

# This file makes the tests directory a Python package
# and allows for shared test utilities and fixtures

import sys
from pathlib import Path

# Add the src directory to the path for testing
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

__version__ = "1.0.0"
