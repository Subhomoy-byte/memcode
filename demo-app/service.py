"""Minimal event-canonicalization service with a realistic seeded bug.

This module illustrates why coding agents hit dead ends without shared memory:
  1. `seeded_bug`: naive json.dumps fails key ordering and null normalization.
  2. `dead_end_1`: adds sort_keys=True, but fails nested None stripping in v1.
  3. `dead_end_2`: strips None recursively AND sorts lists, breaking tag priority order.
  4. `working_v1`: recursively strips None (v1), preserves list order, never mutates input.
  5. `working_v2`: adapts to CANONICAL_MODE="v2" where explicit None fields must stay intact.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from config import RuntimeConfig, load_config


def _canonicalize_buggy(payload: Dict[str, Any]) -> str:
    return json.dumps(payload)


def _canonicalize_dead_end_1(payload: Dict[str, Any]) -> str:
    # Dead end 1: sorts top-level/nested keys, but leaves None values behind.
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _clean_dead_end_2(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _clean_dead_end_2(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        # Dead end 2 bug: sorting lists corrupts ordered tag/priority arrays.
        cleaned = [_clean_dead_end_2(item) for item in obj if item is not None]
        return sorted(cleaned, key=str)
    return obj


def _canonicalize_dead_end_2(payload: Dict[str, Any]) -> str:
    return json.dumps(_clean_dead_end_2(payload), sort_keys=True, separators=(",", ":"))


def _clean_v1(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _clean_v1(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        # Preserve exact list ordering without mutating caller data.
        return [_clean_v1(item) for item in obj]
    return obj


def _canonicalize_working_v1(payload: Dict[str, Any]) -> str:
    return json.dumps(_clean_v1(payload), sort_keys=True, separators=(",", ":"))


def _clean_v2(obj: Any) -> Any:
    if isinstance(obj, dict):
        # v2 preserves explicit None -> null so patch semantics stay lossless.
        return {k: _clean_v2(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_v2(item) for item in obj]
    return obj


def _canonicalize_working_v2(payload: Dict[str, Any], canonical_mode: str) -> str:
    cleaner = _clean_v2 if canonical_mode == "v2" else _clean_v1
    return json.dumps(cleaner(payload), sort_keys=True, separators=(",", ":"))


def canonicalize_event(payload: Dict[str, Any], config: Optional[RuntimeConfig] = None) -> str:
    """Return a deterministic canonical JSON string for a webhook/event payload."""
    cfg = config or load_config()
    strategy = cfg.strategy

    if strategy == "seeded_bug":
        return _canonicalize_buggy(payload)
    if strategy == "dead_end_1":
        return _canonicalize_dead_end_1(payload)
    if strategy == "dead_end_2":
        return _canonicalize_dead_end_2(payload)
    if strategy == "working_v1":
        return _canonicalize_working_v1(payload)
    if strategy == "working_v2":
        return _canonicalize_working_v2(payload, cfg.canonical_mode)

    raise ValueError(f"Unknown strategy: {strategy}")
