"""Tests for free-tier observability, rate limiting, and backup/retention ops layer."""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
for path in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

import memory  # noqa: E402
import ops_maintenance as ops  # noqa: E402


def test_rate_limiter_enforces_per_space_quota(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELAYMEMORY_RATE_LIMIT_PER_MIN", "2")
    memory.reset_observability_state()
    try:
        memory._enforce_rate_limit("space_a")  # noqa: SLF001
        memory._enforce_rate_limit(" space_a ")  # noqa: SLF001
        with pytest.raises(memory.RateLimitExceededError) as exc_info:
            memory._enforce_rate_limit("space_a")  # noqa: SLF001
        assert exc_info.value.retry_after_seconds > 0

        # Separate space maintains an independent bucket
        memory._enforce_rate_limit("space_b")  # noqa: SLF001

        health = memory.get_health_summary()
        assert health["rate_limited_calls"] == 1
        assert health["rate_limit_per_min"] == 2
    finally:
        memory.reset_observability_state()


def test_rotating_jsonl_audit_latency_and_no_double_error_count(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    audit_file = tmp_path / "logs" / "relaymemory_audit.jsonl"
    monkeypatch.setenv("RELAYMEMORY_AUDIT_LOG_PATH", str(audit_file))
    memory.clear_audit_log()
    memory.reset_observability_state()

    def handler(request: httpx.Request) -> httpx.Response:
        status = 500 if request.url.path == "/v1/briefing" else 200
        return httpx.Response(
            status,
            headers={"X-Request-ID": f"req_{status}"},
            json={"briefing": "ok", "source": {"id": "s1", "kind": "note", "title": "t", "status": "learned"}},
        )

    mock_http = httpx.Client(
        transport=httpx.MockTransport(handler),
        event_hooks={"request": [memory._record_request_start], "response": [memory._record_response_audit]},  # noqa: SLF001
    )
    memory.set_test_http_client(mock_http)
    try:
        memory.remember("space_obs", "safe note", meta={"kind": "note", "task": "obs"})
        with pytest.raises(Exception):
            memory.recall("space_obs", "trigger 500")

        health = memory.get_health_summary()
        assert health["total_calls"] == 2
        assert health["error_calls"] == 1
        assert health["error_rate_pct"] == 50.0
        assert health["latency_samples"] > 0

        assert audit_file.is_file()
        lines = [json.loads(line) for line in audit_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(lines) == 2
        assert all("x_request_id" in rec and "status_code" in rec for rec in lines)
        assert "gnf_test_local_000000" not in audit_file.read_text(encoding="utf-8")
    finally:
        memory.set_test_http_client(None)
        memory.clear_audit_log()
        memory.reset_observability_state()
        memory._close_shared_http_client()  # noqa: SLF001


def test_remember_verified_fix_stores_portable_command_string() -> None:
    cmd_str = memory._format_portable_command((sys.executable, "-m", "pytest", "-q"))  # noqa: SLF001
    assert cmd_str == "python -m pytest -q"


def test_ops_snapshot_unique_prune_persisted_health_and_json_secret_block(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    metrics_dir = tmp_path / "metrics"
    logs_dir = tmp_path / "logs"
    backup_dir = tmp_path / "backups"
    metrics_dir.mkdir()
    logs_dir.mkdir()

    now_iso = datetime.now(timezone.utc).isoformat()
    (metrics_dir / "baseline.json").write_text(json.dumps({"steps_taken": 4}), encoding="utf-8")
    (logs_dir / "relaymemory_audit.jsonl").write_text(
        json.dumps({"timestamp": now_iso, "status_code": 200, "x_request_id": "req_1", "latency_ms": 12.5}) + "\n",
        encoding="utf-8",
    )

    snap1 = ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
    snap2 = ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
    assert snap1 != snap2
    assert (snap1 / "manifest.json").is_file()
    assert (snap2 / "manifest.json").is_file()

    # Expired snapshot & rotated log older than 30 days
    old_snap = backup_dir / "20200101T000000Z"
    old_snap.mkdir()
    old_log = logs_dir / "relaymemory_audit.jsonl.1"
    old_log.write_text("{}\n", encoding="utf-8")
    old_ts = time.time() - (45 * 86400)
    os.utime(old_snap, (old_ts, old_ts))
    os.utime(old_log, (old_ts, old_ts))

    pruned = ops.prune_expired(backup_dir=backup_dir, logs_dir=logs_dir, retain_days=30)
    assert pruned == {"removed_snapshots": 1, "removed_logs": 1}

    # Persisted health reports healthy for 200 OK
    health_ok = ops.collect_health_report(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
    assert health_ok["status"] == "healthy"
    assert health_ok["sla"]["total_calls"] == 1
    assert health_ok["sla"]["avg_latency_ms"] == 12.5

    # Persisted health reports degraded when error rate exceeds threshold
    (logs_dir / "relaymemory_audit.jsonl").write_text(
        json.dumps({"timestamp": now_iso, "status_code": 500, "x_request_id": "req_err", "latency_ms": 40.0}) + "\n",
        encoding="utf-8",
    )
    health_bad = ops.collect_health_report(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
    assert health_bad["status"] == "degraded"
    assert health_bad["sla"]["error_rate_pct"] == 100.0

    # No observations reports honestly rather than healthy
    empty_logs = tmp_path / "empty_logs"
    empty_logs.mkdir()
    health_none = ops.collect_health_report(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=empty_logs)
    assert health_none["status"] == "no_observations"

    # JSON-escaped .env secret (with backslash) MUST be blocked (CWE-200)
    dotenv = tmp_path / ".env.local"
    secret_val = r"abc\def12345"
    dotenv.write_text(f"DB_PASSWORD={secret_val}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    (metrics_dir / "escaped_leak.json").write_text(json.dumps({"note": secret_val}), encoding="utf-8")
    with pytest.raises(memory.SecretDetectedError):
        ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)

    # Corrupt/unparseable JSON fails closed
    (metrics_dir / "escaped_leak.json").write_text("{not valid json", encoding="utf-8")
    with pytest.raises(memory.SecretDetectedError):
        ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
