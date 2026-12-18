"""Free-tier observability, sanitized backup, retention, and health CLI for RelayMemory.

Usage:
  python scripts/ops_maintenance.py --snapshot
  python scripts/ops_maintenance.py --prune --retain-days 30
  python scripts/ops_maintenance.py --health
  python scripts/ops_maintenance.py --snapshot --prune --retain-days 30 --health

Strict rules:
  - Uses ONLY `memory.py` (never imports `geniffy` directly).
  - Never copies `.env*`, API keys, Bearer tokens, or raw secrets into backups.
  - Scans both raw text and decoded JSON keys/string values (blocks JSON-escaped secrets).
  - Refuses to write a backup snapshot if secret scanning or JSON parsing fails.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METRICS_DIR = REPO_ROOT / "metrics"
DEFAULT_BACKUP_DIR = REPO_ROOT / "backups"
DEFAULT_LOGS_DIR = REPO_ROOT / "logs"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402


def _assert_clean_text(text: str, *, origin: str) -> None:
    """Abort snapshot creation if any secret pattern or local .env value is present."""
    hit = memory.find_export_secret_pattern(text)
    if hit:
        raise memory.SecretDetectedError(f"Backup aborted: '{hit}' detected in {origin}.")
    if memory.contains_dotenv_secret(text):
        raise memory.SecretDetectedError(f"Backup aborted: local .env secret detected in {origin}.")


def _scan_decoded_json(value: Any, *, origin: str) -> None:
    """Recursively scan every decoded JSON key and string value for unescaped secrets."""
    if isinstance(value, str):
        _assert_clean_text(value, origin=origin)
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str):
                _assert_clean_text(key, origin=f"{origin} (key)")
            _scan_decoded_json(item, origin=origin)
    elif isinstance(value, list):
        for item in value:
            _scan_decoded_json(item, origin=origin)


def _assert_clean_json(raw: str, *, origin: str) -> None:
    """Validate raw text AND decoded JSON keys/values; fail closed on parse errors."""
    _assert_clean_text(raw, origin=origin)
    try:
        decoded = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise memory.SecretDetectedError(f"Backup aborted: unparseable JSON in {origin}: {exc}") from exc
    _scan_decoded_json(decoded, origin=origin)


def _assert_clean_jsonl(raw: str, *, origin: str) -> None:
    """Validate raw text AND every decoded JSONL line; fail closed on parse errors."""
    _assert_clean_text(raw, origin=origin)
    for line_no, line in enumerate(raw.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            decoded = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise memory.SecretDetectedError(
                f"Backup aborted: unparseable JSONL line {line_no} in {origin}: {exc}"
            ) from exc
        _scan_decoded_json(decoded, origin=f"{origin}:{line_no}")


def _allocate_snapshot_dir(backup_dir: Path) -> Path:
    """Reserve an exclusive, unique directory for each snapshot invocation."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    for attempt in range(100):
        name = stamp if attempt == 0 else f"{stamp}_{attempt}"
        candidate = backup_dir / name
        try:
            candidate.mkdir(exist_ok=False)
            return candidate
        except FileExistsError:
            continue
    raise RuntimeError(f"Could not allocate unique snapshot directory under {backup_dir}.")


def create_snapshot(
    *,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    metrics_dir: Path = DEFAULT_METRICS_DIR,
    logs_dir: Path = DEFAULT_LOGS_DIR,
) -> Path:
    """Write an exclusive timestamped, secret-verified snapshot of metrics and audit logs."""
    copied_files: List[str] = []
    staged: List[Tuple[str, str]] = []

    if metrics_dir.is_dir():
        for src in sorted(metrics_dir.glob("*.json")):
            raw = src.read_text(encoding="utf-8")
            _assert_clean_json(raw, origin=src.name)
            staged.append((f"metrics/{src.name}", raw))

    audit_log = logs_dir / "relaymemory_audit.jsonl"
    if audit_log.is_file():
        raw_log = audit_log.read_text(encoding="utf-8", errors="replace")
        _assert_clean_jsonl(raw_log, origin=audit_log.name)
        staged.append((f"logs/{audit_log.name}", raw_log))

    target = _allocate_snapshot_dir(backup_dir)
    for rel_path, content in staged:
        dest = target / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        copied_files.append(rel_path)

    manifest: Dict[str, Any] = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": copied_files,
        "file_count": len(copied_files),
        "secret_scan": "passed",
        "health": collect_health_report(backup_dir=backup_dir, metrics_dir=metrics_dir, logs_dir=logs_dir),
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target


def prune_expired(
    *,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    logs_dir: Path = DEFAULT_LOGS_DIR,
    retain_days: int = 30,
) -> Dict[str, int]:
    """Delete backup snapshot directories and rotated logs older than retain_days."""
    if retain_days < 0:
        raise ValueError("retain_days must be >= 0.")
    cutoff = time.time() - (retain_days * 86400.0)
    removed_snapshots = 0
    removed_logs = 0

    if backup_dir.is_dir():
        for child in backup_dir.iterdir():
            if child.is_dir() and child.stat().st_mtime < cutoff:
                shutil.rmtree(child)
                removed_snapshots += 1

    if logs_dir.is_dir():
        for log_file in logs_dir.glob("*.jsonl.*"):
            if log_file.is_file() and log_file.stat().st_mtime < cutoff:
                log_file.unlink()
                removed_logs += 1

    return {"removed_snapshots": removed_snapshots, "removed_logs": removed_logs}


def _read_persisted_sla(logs_dir: Path, *, window_hours: int) -> Dict[str, Any]:
    """Compute SLA metrics from persisted relaymemory_audit.jsonl within window_hours."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=window_hours)
    audit_path = logs_dir / "relaymemory_audit.jsonl"
    total_calls = 0
    error_calls = 0
    latencies: List[float] = []
    parse_errors = 0

    if audit_path.is_file():
        for line in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            try:
                rec = json.loads(stripped)
            except json.JSONDecodeError:
                parse_errors += 1
                continue
            ts_raw = rec.get("timestamp")
            if isinstance(ts_raw, str):
                try:
                    ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=timezone.utc)
                    if ts < cutoff:
                        continue
                except ValueError:
                    pass
            total_calls += 1
            if int(rec.get("status_code") or 0) >= 400:
                error_calls += 1
            lat = rec.get("latency_ms")
            if isinstance(lat, (int, float)):
                latencies.append(float(lat))

    latencies.sort()
    avg_ms = round(sum(latencies) / len(latencies), 2) if latencies else None
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1) if latencies else 0
    p95_ms = round(latencies[p95_idx], 2) if latencies else None
    in_proc = memory.get_health_summary()
    return {
        "source": "persisted_audit_log" if total_calls > 0 else "none",
        "window_hours": window_hours,
        "total_calls": total_calls,
        "error_calls": error_calls,
        "error_rate_pct": round((error_calls / total_calls) * 100.0, 2) if total_calls else None,
        "avg_latency_ms": avg_ms,
        "p95_latency_ms": p95_ms,
        "latency_samples": len(latencies),
        "parse_errors": parse_errors,
        "rate_limit_per_min": in_proc["rate_limit_per_min"],
        "sentry_enabled": in_proc["sentry_enabled"],
        "audit_log_path": str(audit_path),
    }


def collect_health_report(
    *,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    metrics_dir: Path = DEFAULT_METRICS_DIR,
    logs_dir: Path = DEFAULT_LOGS_DIR,
    window_hours: int = 24,
    max_error_rate_pct: float = 25.0,
) -> Dict[str, Any]:
    """Build a free-tier SLA & operational health summary from persisted observations."""
    sla = _read_persisted_sla(logs_dir, window_hours=window_hours)
    snapshots = sorted(
        [p.name for p in backup_dir.iterdir() if p.is_dir()]
    ) if backup_dir.is_dir() else []
    metric_files = sorted(
        [p.name for p in metrics_dir.glob("*.json")]
    ) if metrics_dir.is_dir() else []

    warnings: List[str] = []
    status = "healthy"
    if not metric_files:
        warnings.append("No metrics/*.json artifacts found.")
        status = "degraded"
    if sla["parse_errors"] > 0:
        warnings.append(f"Skipped {sla['parse_errors']} unparseable line(s) in relaymemory_audit.jsonl.")
        status = "degraded"
    if sla["total_calls"] == 0:
        warnings.append(f"No persisted audit observations in the last {window_hours}h.")
        if status == "healthy":
            status = "no_observations"
    elif sla["error_rate_pct"] is not None and sla["error_rate_pct"] > max_error_rate_pct:
        warnings.append(f"Error rate {sla['error_rate_pct']}% exceeds threshold {max_error_rate_pct}%.")
        status = "degraded"

    return {
        "status": status,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "sla": sla,
        "metrics_files": metric_files,
        "backup_count": len(snapshots),
        "latest_backup": snapshots[-1] if snapshots else None,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="RelayMemory free-tier ops: backups, retention, and health checks.")
    parser.add_argument("--snapshot", action="store_true", help="Create a sanitized backup snapshot in backups/")
    parser.add_argument("--prune", action="store_true", help="Delete snapshots and rotated logs older than --retain-days")
    parser.add_argument("--retain-days", type=int, default=30, help="Retention window in days (default: 30)")
    parser.add_argument("--window-hours", type=int, default=24, help="Lookback window for persisted SLA health (default: 24)")
    parser.add_argument("--health", action="store_true", help="Print SLA/health JSON report")
    parser.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    parser.add_argument("--metrics-dir", type=Path, default=DEFAULT_METRICS_DIR)
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    args = parser.parse_args()

    if not (args.snapshot or args.prune or args.health):
        parser.error("Specify at least one of --snapshot, --prune, or --health.")

    result: Dict[str, Any] = {}
    exit_code = 0

    try:
        if args.snapshot:
            path = create_snapshot(
                backup_dir=args.backup_dir,
                metrics_dir=args.metrics_dir,
                logs_dir=args.logs_dir,
            )
            result["snapshot"] = str(path)
        if args.prune:
            result["prune"] = prune_expired(
                backup_dir=args.backup_dir,
                logs_dir=args.logs_dir,
                retain_days=args.retain_days,
            )
        if args.health:
            health = collect_health_report(
                backup_dir=args.backup_dir,
                metrics_dir=args.metrics_dir,
                logs_dir=args.logs_dir,
                window_hours=args.window_hours,
            )
            result["health"] = health
            if health["status"] == "degraded":
                exit_code = 1
    except memory.SecretDetectedError as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}), file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
