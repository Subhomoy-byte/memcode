"""Live Geniffy smoke test for MemCode (PS-05).

Writes a synthetic note (with a fake secret to verify scrubbing), waits with
sources.wait(source.id), asserts recall() finds it inside <memory>...</memory>
tags without the secret, then erases the disposable test space via forget().
"""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402


@pytest.mark.skipif(
    not os.environ.get("GENIFFY_API_KEY", "").strip(),
    reason="GENIFFY_API_KEY not set; skipping live Geniffy smoke test.",
)
def test_geniffy_smoke_write_wait_briefing_and_forget() -> None:
    space_id = f"memcode_smoke_{uuid.uuid4().hex[:10]}"
    fake_secret = "sk-test-1234567890abcdef"
    memory.clear_audit_log()

    try:
        mem = memory.space_for(space_id)

        # Verify strict secret blocking rejects fake secrets before hitting Geniffy
        with pytest.raises(memory.SecretDetectedError):
            memory.remember(space_id, f"Leaked token {fake_secret}", strict_secrets=True)

        added = memory.remember(
            space_id,
            f"In canonicalize_event, always preserve tag priority order and use _clean_v1. Ref: {fake_secret}",
            meta={"kind": "note", "task": "smoke_check", "project": "memcode"},
            wait=False,
        )
        assert "openai_or_anthropic_key" in added["redacted_secrets"]

        # Explicitly verify sources.wait(source.id) completes before recall
        source = mem.sources.wait(added["source_id"])
        assert source.done
        assert source.status == "learned"

        briefing = memory.recall(space_id, cue="canonicalize_event tag priority order")
        assert briefing.startswith("<memory>")
        assert briefing.endswith("</memory>")
        assert "canonicalize_event" in briefing
        assert fake_secret not in briefing

        audit = memory.get_audit_log()
        assert audit
        assert any(entry.x_request_id for entry in audit)
    finally:
        memory.forget(space_id)
