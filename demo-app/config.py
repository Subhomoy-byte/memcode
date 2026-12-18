"""Runtime configuration for demo-app.

MEMCODE_CANONICAL_MODE controls the schema contract:
  - "v1" (default): strip nested None values from canonicalized payloads.
  - "v2": preserve explicit None (null) fields for downstream patch semantics.

MEMCODE_STRATEGY selects the active implementation in service.py so automated
agent/benchmark runs can test the seeded bug, dead ends, and verified fixes.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeConfig:
    canonical_mode: str = "v1"
    strategy: str = "working_v1"


def load_config() -> RuntimeConfig:
    """Load runtime config from environment variables with safe defaults."""
    mode = os.environ.get("MEMCODE_CANONICAL_MODE", "v1").strip().lower() or "v1"
    strategy = os.environ.get("MEMCODE_STRATEGY", "working_v1").strip().lower() or "working_v1"
    return RuntimeConfig(canonical_mode=mode, strategy=strategy)
