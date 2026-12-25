"""Unit tests for memory.py security and anti-hallucination guardrails."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402


def test_secret_scrubber_strips_keys_bearer_and_dotenv_values(tmp_path: Path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("GENIFFY_API_KEY=gnf_live_secret_value_998877\nCUSTOM_PASS=mySuperSecretVal123\n", encoding="utf-8")

    raw = (
        "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc123\n"
        "GENIFFY_API_KEY=gnf_live_secret_value_998877\n"
        "Leaked value: mySuperSecretVal123\n"
        "OpenAI: sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz123456\n"
        "Random token: X9kL2mP8qR4vW7zN3bC6yT5hJ1dF0gHs\n"
    )
    cleaned, findings = memory.scrub_secrets(raw, dotenv_path=dotenv)

    assert "gnf_live_secret_value_998877" not in cleaned
    assert "mySuperSecretVal123" not in cleaned
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in cleaned
    assert "sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz123456" not in cleaned
    assert "X9kL2mP8qR4vW7zN3bC6yT5hJ1dF0gHs" not in cleaned
    assert findings


def test_secret_scrubber_strict_raises(tmp_path: Path) -> None:
    with pytest.raises(memory.SecretDetectedError):
        memory.scrub_secrets("Bearer supersecret_bearer_token_12345", strict=True)


def test_secret_scrubber_blocks_env_local_and_active_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.local").write_text(
        "GENIFFY_API_KEY=custom_local_secret_xyz789\nGENIFFY_TEAM_SPACE=team_relaymemory\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GENIFFY_API_KEY", "active_shell_secret_abc123")

    cleaned, findings = memory.scrub_secrets(
        "Space team_relaymemory leaked custom_local_secret_xyz789 and active_shell_secret_abc123"
    )
    assert "team_relaymemory" in cleaned
    assert "custom_local_secret_xyz789" not in cleaned
    assert "active_shell_secret_abc123" not in cleaned
    assert "dotenv_value" in findings


def test_error_signature_normalization_strips_paths_lines_and_timestamps() -> None:
    raw = (
        "2026-12-18T15:30:01Z File C:\\Users\\SUBHOMOY\\memcode\\demo-app\\service.py:42 "
        "line 42 at 0x7ff8a1b2c3d0 AssertionError: expected v1"
    )
    norm = memory.normalize_error_signature(raw)
    assert "2026-12-18T15:30:01Z" not in norm
    assert "SUBHOMOY" not in norm
    assert ":42" not in norm
    assert "0x7ff8a1b2c3d0" not in norm
    assert "<TIMESTAMP>" in norm
    assert "<PATH>/" in norm
    assert "<LINE>" in norm
    assert "<ADDR>" in norm
    assert "AssertionError: expected v1" in norm


def test_proof_gating_rejects_unverified_working_fix() -> None:
    with pytest.raises(memory.ProofGateError):
        memory.remember(
            "team_unit_test",
            "Speculative fix without test run",
            meta={"kind": "working_fix"},
        )


def test_recall_wraps_memory_and_logs_request_id() -> None:
    captured_payloads = []

    def handler(request: httpx.Request) -> httpx.Response:
        headers = {"X-Request-ID": "req_unit_12345"}
        if request.method == "POST" and request.url.path == "/v1/memories":
            captured_payloads.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                headers=headers,
                json={"source": {"id": "src_1", "kind": "note", "title": "t", "status": "learned"}},
            )
        if request.method == "POST" and request.url.path == "/v1/briefing":
            return httpx.Response(
                200,
                headers=headers,
                json={"briefing": "AssertionError in app.py: Avoid dead_end_1; use _clean_v1."},
            )
        return httpx.Response(404, headers=headers, json={"error": {"message": "not found"}})

    mock_http = httpx.Client(
        transport=httpx.MockTransport(handler),
        event_hooks={"response": [memory._record_response_audit]},
    )
    memory.clear_audit_log()
    memory.set_test_http_client(mock_http)
    try:
        res = memory.remember(
            "team_unit",
            "Fix note with Bearer supersecret_token_abcdef123456",
            meta={"kind": "note", "task": "test"},
        )
        assert res["source_id"] == "src_1"
        assert "supersecret_token_abcdef123456" not in captured_payloads[0]["text"]

        wrapped = memory.recall("team_unit", "C:\\Users\\alice\\app.py:12 AssertionError")
        assert wrapped.startswith("<memory>\n")
        assert wrapped.endswith("\n</memory>")
        assert "Avoid dead_end_1; use _clean_v1." in wrapped

        audit = memory.get_audit_log()
        assert len(audit) == 2
        assert all(entry.x_request_id == "req_unit_12345" for entry in audit)
    finally:
        memory.set_test_http_client(None)
        memory.clear_audit_log()
