"""Deterministic test suite for demo-app canonicalization."""
from __future__ import annotations

import copy
import json

from config import load_config
from service import canonicalize_event


def test_key_order_independent() -> None:
    p1 = {"event": "invoice.paid", "meta": {"b": 2, "a": 1}}
    p2 = {"meta": {"a": 1, "b": 2}, "event": "invoice.paid"}
    assert canonicalize_event(p1) == canonicalize_event(p2)


def test_preserves_tag_order_and_does_not_mutate_input() -> None:
    payload = {
        "event": "deploy.started",
        "meta": {"tags": ["canary", "alpha"], "region": "ap-south-1"},
    }
    snapshot = copy.deepcopy(payload)
    out = canonicalize_event(payload)

    assert payload == snapshot
    parsed = json.loads(out)
    assert parsed["meta"]["tags"] == ["canary", "alpha"]


def test_null_handling_matches_configured_canonical_mode() -> None:
    cfg = load_config()
    payload = {
        "event": "user.updated",
        "meta": {"plan": "pro", "cancelled_at": None},
    }
    parsed = json.loads(canonicalize_event(payload, cfg))
    if cfg.canonical_mode == "v2":
        assert "cancelled_at" in parsed["meta"]
        assert parsed["meta"]["cancelled_at"] is None
    else:
        assert "cancelled_at" not in parsed["meta"]
