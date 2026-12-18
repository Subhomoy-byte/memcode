"""Tests for free-tier observability, rate limiting, and backup/retention ops layer."""
from __future__ import annotations

import json
import os
import sys
import time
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
        memory._enforce_rate_limit("space_a")  # noqa: SLF001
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


def test_rotating_jsonl_audit_and_sla_metrics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
        event_hooks={"response": [memory._record_response_audit]},  # noqa: SLF001
    )
    memory.set_test_http_client(mock_http)
    try:
        memory.remember("space_obs", "safe note", meta={"kind": "note", "task": "obs"})
        with pytest.raises(Exception):
            memory.recall("space_obs", "trigger 500")

        health = memory.get_health_summary()
        assert health["total_calls"] >= 2
        assert health["error_calls"] >= 1
        assert health["error_rate_pct"] > 0

        assert audit_file.is_file()
        lines = [json.loads(line) for line in audit_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(lines) >= 2
        assert all("x_request_id" in rec and "status_code" in rec for rec in lines)
        assert "gnf_test_local_000000" not in audit_file.read_text(encoding="utf-8")
    finally:
        memory.set_test_http_client(None)
        memory.clear_audit_log()
        memory.reset_observability_state()
        memory._close_shared_http_client()  # noqa: SLF001


def test_ops_snapshot_prune_and_secret_block(tmp_path: Path) -> None:
    metrics_dir = tmp_path / "metrics"
    logs_dir = tmp_path / "logs"
    backup_dir = tmp_path / "backups"
    metrics_dir.mkdir()
    logs_dir.mkdir()

    (metrics_dir / "baseline.json").write_text(json.dumps({"steps_taken": 4}), encoding="utf-8")
    (logs_dir / "relaymemory_audit.jsonl").write_text(
        json.dumps({"status_code": 200, "x_request_id": "req_1"}) + "\n",
        encoding="utf-8",
    )

    snap = ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
    assert (snap / "manifest.json").is_file()
    assert (snap / "metrics" / "baseline.json").is_file()
    assert (snap / "logs" / "relaymemory_audit.jsonl").is_file()

    # Create an expired snapshot & rotated log older than 30 days
    old_snap = backup_dir / "20200101T000000Z"
    old_snap.mkdir()
    old_log = logs_dir / "relaymemory_audit.jsonl.1"
    old_log.write_text("{}\n", encoding="utf-8")
    old_ts = time.time() - (45 * 86400)
    os.utime(old_snap, (old_ts, old_ts))
    os.utime(old_log, (old_ts, old_ts))

    pruned = ops.prune_expired(backup_dir=backup_dir, logs_dir=logs_dir, retain_days=30)
    assert pruned == {"removed_snapshots": 1, "removed_logs": 1}
    assert not old_snap.exists()
    assert not old_log.exists()
    assert snap.exists()

    # Health check reports healthy
    health = ops.collect_health_report(backup_dir=backup_dir, metrics_dir=metrics_dir)
    assert health["status"] == "healthy"
    assert health["backup_count"] == 1

    # Secret inside metrics blocks snapshot creation
    (metrics_dir / "bad.json").write_text(
        json.dumps({"leak": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc123"}),
        encoding="utf-8",
    )
    with pytest.raises(memory.SecretDetectedError):
        ops.create_snapshot(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir)
