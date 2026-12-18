"""Ensure demo-app modules are importable despite hyphenated directory name."""
from __future__ import annotations

import sys
from pathlib import Path

DEMO_APP_DIR = str(Path(__file__).resolve().parents[1])
if DEMO_APP_DIR not in sys.path:
    sys.path.insert(0, DEMO_APP_DIR)
