"""Free-tier observability, sanitized backup, retention, and health CLI for RelayMemory.

Usage:
  python scripts/ops_maintenance.py --snapshot
  python scripts/ops_maintenance.py --prune --retain-days 30
  python scripts/ops_maintenance.py --health
  python scripts/ops_maintenance.py --snapshot --prune --retain-days 30 --health

Strict rules:
  - Uses ONLY `memory.py` (never imports `geniffy` directly).
  - Never copies `.env*`, API keys, Bearer tokens, or raw secrets into backups.
  - Refuses to write a backup snapshot if secret scanning flags any value.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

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


def create_snapshot(
    *,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    metrics_dir: Path = DEFAULT_METRICS_DIR,
    logs_dir: Path = DEFAULT_LOGS_DIR,
) -> Path:
    """Write a timestamped, secret-verified snapshot of metrics and audit logs."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / stamp
    copied_files: List[str] = []
    staged: List[Tuple[str, str]] = []

    if metrics_dir.is_dir():
        for src in sorted(metrics_dir.glob("*.json")):
            raw = src.read_text(encoding="utf-8")
            _assert_clean_text(raw, origin=src.name)
            staged.append((f"metrics/{src.name}", raw))

    audit_log = logs_dir / "relaymemory_audit.jsonl"
    if audit_log.is_file():
        raw_log = audit_log.read_text(encoding="utf-8", errors="replace")
        _assert_clean_text(raw_log, origin=audit_log.name)
        staged.append((f"logs/{audit_log.name}", raw_log))

    target.mkdir(parents=True, exist_ok=True)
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
        "health": memory.get_health_summary(),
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


def collect_health_report(
    *,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    metrics_dir: Path = DEFAULT_METRICS_DIR,
    max_error_rate_pct: float = 25.0,
) -> Dict[str, Any]:
    """Build a concise free-tier SLA & operational health summary."""
    sla = memory.get_health_summary()
    snapshots = sorted(
        [p.name for p in backup_dir.iterdir() if p.is_dir()]
    ) if backup_dir.is_dir() else []
    metric_files = sorted(
        [p.name for p in metrics_dir.glob("*.json")]
    ) if metrics_dir.is_dir() else []

    warnings: List[str] = []
    if sla["error_rate_pct"] > max_error_rate_pct and sla["total_calls"] > 0:
        warnings.append(f"Error rate {sla['error_rate_pct']}% exceeds threshold {max_error_rate_pct}%.")
    if not metric_files:
        warnings.append("No metrics/*.json artifacts found.")

    return {
        "status": "degraded" if warnings else "healthy",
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
            )
            result["health"] = health
            if health["status"] != "healthy":
                exit_code = 1
    except memory.SecretDetectedError as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}), file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
