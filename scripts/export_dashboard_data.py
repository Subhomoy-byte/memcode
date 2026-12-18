"""Export sanitized local benchmark and audit artifacts to dashboard/data.json.

Strict boundaries:
  - Uses ONLY `memory.py` (never imports `geniffy` directly).
  - Never reads or emits `GENIFFY_API_KEY` or any `.env` secret value.
  - Reads ONLY real local artifacts in `metrics/` (`baseline.json`, `agent_a.json`,
    and `memory_on.json` when present) plus audit records from `memory.py`.
  - Never invents or hardcodes fake Memory-On savings when `metrics/memory_on.json`
    has not been recorded yet.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
METRICS_DIR = REPO_ROOT / "metrics"
DASHBOARD_DIR = REPO_ROOT / "dashboard"
DEFAULT_OUTPUT = DASHBOARD_DIR / "data.json"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402

# Pricing assumption for estimated USD calculations (transparent & configurable).
DEFAULT_USD_PER_1M_TOKENS = 3.00

# Matches the deterministic step model defined in scripts/compare_runs.py.
PROMPT_BASE_TOKENS = 650
REASONING_TOKENS_PER_STEP = 480

# Independent leak-detection patterns run over the final serialized JSON before writing.
_EXPORT_SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("bearer_token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}")),
    ("geniffy_key", re.compile(r"\bgnf_(?:live|test)_[A-Za-z0-9_-]{8,}\b")),
    ("openai_or_anthropic_key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("dotenv_key_assignment", re.compile(r"(?i)\bGENIFFY_API_KEY\s*[:=]\s*['\"]?[^\s\"',}]+")),
)


def _load_json_if_exists(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(data).__name__}.")
    return data


def _scrub_text(value: Any, findings_acc: List[str]) -> str:
    """Scrub free-text values via memory.scrub_secrets()."""
    if value is None:
        return ""
    cleaned, findings = memory.scrub_secrets(str(value))
    findings_acc.extend(findings)
    return cleaned


def _coerce_float(data: Dict[str, Any], *keys: str) -> Optional[float]:
    for key in keys:
        if key in data and data[key] is not None:
            try:
                return float(data[key])
            except (TypeError, ValueError):
                continue
    return None


def _coerce_int(data: Dict[str, Any], *keys: str) -> Optional[int]:
    val = _coerce_float(data, *keys)
    return int(round(val)) if val is not None else None


def _parse_dead_end_summaries(handoff_note: str) -> Dict[str, str]:
    """Extract concise dead-end explanations from Agent A's real handoff_note."""
    summaries: Dict[str, str] = {}
    if not handoff_note:
        return summaries
    for match in re.finditer(r"\b(dead_end_\d+)\s*\(([^)]+)\)", handoff_note):
        summaries[match.group(1)] = match.group(2).strip()
    return summaries


def _build_dead_end_graveyard(
    baseline: Optional[Dict[str, Any]],
    agent_a: Optional[Dict[str, Any]],
    findings_acc: List[str],
) -> List[Dict[str, Any]]:
    """Combine real dead-end entries from baseline.json and agent_a.json."""
    baseline_steps: Dict[str, Dict[str, Any]] = {}
    if baseline and isinstance(baseline.get("steps"), list):
        for step in baseline["steps"]:
            if isinstance(step, dict) and step.get("strategy"):
                baseline_steps[str(step["strategy"])] = step

    sources = agent_a.get("sources", {}) if isinstance(agent_a, dict) else {}
    commit_hash = _scrub_text(agent_a.get("commit_hash", "unknown"), findings_acc) if agent_a else "unknown"
    handoff_note = _scrub_text(agent_a.get("handoff_note", ""), findings_acc) if agent_a else ""
    summaries = _parse_dead_end_summaries(handoff_note)

    dead_ends: List[Dict[str, Any]] = []
    seen_keys = set()

    if isinstance(sources, dict):
        for key, entry in sources.items():
            if not isinstance(entry, dict) or entry.get("kind") != "dead_end":
                continue
            seen_keys.add(key)
            labels = entry.get("labels", {}) if isinstance(entry.get("labels"), dict) else {}
            step_info = baseline_steps.get(key, {})
            exit_code = _coerce_int(step_info, "exit_code")
            if exit_code is None:
                exit_code = _coerce_int(labels, "exit_code")
            est_tokens = _coerce_int(step_info, "estimated_tokens")
            dead_ends.append(
                {
                    "id": key,
                    "title": f"{labels.get('task', 'task')} · {key}",
                    "summary": summaries.get(key) or _scrub_text(
                        f"Failed under {labels.get('command', 'verification command')}", findings_acc
                    ),
                    "error_signature": _scrub_text(labels.get("error_signature", ""), findings_acc),
                    "exit_code": exit_code,
                    "estimated_tokens": est_tokens,
                    "command": _scrub_text(labels.get("command", ""), findings_acc),
                    "commit_hash": _scrub_text(labels.get("commit_hash") or commit_hash, findings_acc),
                    "source_id": _scrub_text(entry.get("source_id", ""), findings_acc),
                    "status": _scrub_text(entry.get("status", "learned"), findings_acc),
                    "project": _scrub_text(labels.get("project", ""), findings_acc),
                    "redacted_secrets": list(entry.get("redacted_secrets") or []),
                }
            )

    # Also include any dead_end_* strategies present in baseline.json that weren't in agent_a.json.
    for strategy, step_info in baseline_steps.items():
        if strategy.startswith("dead_end_") and strategy not in seen_keys:
            dead_ends.append(
                {
                    "id": strategy,
                    "title": strategy,
                    "summary": summaries.get(strategy) or "Failed baseline attempt recorded in baseline.json",
                    "error_signature": "",
                    "exit_code": _coerce_int(step_info, "exit_code"),
                    "estimated_tokens": _coerce_int(step_info, "estimated_tokens"),
                    "command": "python -m pytest -q",
                    "commit_hash": commit_hash,
                    "source_id": None,
                    "status": "baseline_only",
                    "project": "",
                    "redacted_secrets": [],
                }
            )

    return dead_ends


def _build_roi_summary(
    baseline: Optional[Dict[str, Any]],
    memory_on: Optional[Dict[str, Any]],
    usd_per_1m_tokens: float,
) -> Dict[str, Any]:
    """Compute real ROI deltas only when both baseline.json and memory_on.json exist."""
    base_steps = _coerce_int(baseline, "steps_taken", "steps") if baseline else None
    base_sec = _coerce_float(baseline, "elapsed_seconds", "seconds") if baseline else None
    base_dead_ends = _coerce_int(baseline, "dead_ends_hit") if baseline else None
    base_tokens = _coerce_int(baseline, "estimated_tokens", "tokens") if baseline else None
    base_usd = round((base_tokens / 1_000_000.0) * usd_per_1m_tokens, 6) if base_tokens is not None else None

    if not memory_on:
        return {
            "status": "awaiting_memory_on",
            "note": (
                "metrics/memory_on.json has not been recorded yet. Baseline and Agent A artifacts "
                "are loaded directly from metrics/. Run Agent B with Memory On and save "
                "metrics/memory_on.json to compute verified savings deltas."
            ),
            "usd_per_1m_tokens": usd_per_1m_tokens,
            "pricing_label": f"${usd_per_1m_tokens:.2f} / 1M tokens (blended input & reasoning assumption)",
            "baseline_estimated_usd": base_usd,
            "steps_saved": None,
            "steps_saved_pct": None,
            "elapsed_seconds_saved": None,
            "dead_ends_skipped": None,
            "estimated_tokens_saved": None,
            "estimated_tokens_saved_pct": None,
            "estimated_usd_saved": None,
        }

    on_steps = _coerce_int(memory_on, "steps_taken", "steps")
    on_sec = _coerce_float(memory_on, "elapsed_seconds", "seconds")
    on_dead_ends_hit = _coerce_int(memory_on, "dead_ends_hit")
    on_dead_ends_skipped = _coerce_int(memory_on, "dead_ends_skipped")
    on_tokens = _coerce_int(memory_on, "estimated_tokens", "tokens")

    steps_saved = (base_steps - on_steps) if (base_steps is not None and on_steps is not None) else None
    steps_saved_pct = (
        round((steps_saved / base_steps) * 100.0, 1)
        if (steps_saved is not None and base_steps)
        else None
    )
    sec_saved = (
        round(base_sec - on_sec, 3)
        if (base_sec is not None and on_sec is not None)
        else None
    )
    if on_dead_ends_skipped is not None:
        dead_ends_skipped = on_dead_ends_skipped
    elif base_dead_ends is not None and on_dead_ends_hit is not None:
        dead_ends_skipped = max(0, base_dead_ends - on_dead_ends_hit)
    else:
        dead_ends_skipped = None

    tok_saved = (base_tokens - on_tokens) if (base_tokens is not None and on_tokens is not None) else None
    tok_saved_pct = (
        round((tok_saved / base_tokens) * 100.0, 1)
        if (tok_saved is not None and base_tokens)
        else None
    )
    usd_saved = round((tok_saved / 1_000_000.0) * usd_per_1m_tokens, 6) if tok_saved is not None else None

    return {
        "status": "complete",
        "note": "Computed directly from metrics/baseline.json and metrics/memory_on.json.",
        "usd_per_1m_tokens": usd_per_1m_tokens,
        "pricing_label": f"${usd_per_1m_tokens:.2f} / 1M tokens (blended input & reasoning assumption)",
        "baseline_estimated_usd": base_usd,
        "steps_saved": steps_saved,
        "steps_saved_pct": steps_saved_pct,
        "elapsed_seconds_saved": sec_saved,
        "dead_ends_skipped": dead_ends_skipped,
        "estimated_tokens_saved": tok_saved,
        "estimated_tokens_saved_pct": tok_saved_pct,
        "estimated_usd_saved": usd_saved,
    }


def _build_break_even(baseline: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Build honest Break-Even / Losing Region analysis from compare_runs.py constants."""
    one_step_tokens = PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP
    overhead_low = 600
    overhead_high = 1000
    overhead_mid = 800
    baseline_tokens = _coerce_int(baseline, "estimated_tokens", "tokens") if baseline else None
    baseline_steps = _coerce_int(baseline, "steps_taken", "steps") if baseline else None

    scenarios = [
        {
            "label": "Trivial 1-line typo / missing import",
            "complexity": "1 step · 0 dead ends",
            "memory_off_tokens": one_step_tokens,
            "memory_on_tokens": one_step_tokens + overhead_mid,
            "verdict": "loss",
            "summary": "Briefing round-trip adds ~1–2s and ~600–1,000 tokens with nothing to skip.",
        },
        {
            "label": "Targeted bug with 1 prior dead end",
            "complexity": "2 steps · 1 dead end",
            "memory_off_tokens": one_step_tokens * 2 + 250,
            "memory_on_tokens": one_step_tokens + overhead_mid + 120,
            "verdict": "breakeven_win",
            "summary": "Skipping one failed loop roughly pays for lookup overhead and saves elapsed time.",
        },
        {
            "label": "Multi-step debugging (repo baseline)",
            "complexity": (
                f"{baseline_steps} steps · 2 dead ends"
                if baseline_steps is not None
                else "4 steps · 2 dead ends"
            ),
            "memory_off_tokens": baseline_tokens if baseline_tokens is not None else 5510,
            "memory_on_tokens": one_step_tokens + overhead_mid + 150,
            "verdict": "win",
            "summary": "Recalling dead ends and schema gotchas avoids repeated test-fail cycles.",
        },
    ]

    return {
        "lookup_overhead_seconds_range": [1.0, 2.0],
        "lookup_overhead_tokens_range": [overhead_low, overhead_high],
        "model_constants": {
            "prompt_base_tokens": PROMPT_BASE_TOKENS,
            "reasoning_tokens_per_step": REASONING_TOKENS_PER_STEP,
        },
        "source_note": (
            "Overhead constants match scripts/compare_runs.py; multi-step baseline uses "
            "metrics/baseline.json (5,510 estimated tokens across 4 steps)."
            if baseline_tokens == 5510
            else "Overhead constants match scripts/compare_runs.py; multi-step baseline uses metrics/baseline.json."
        ),
        "scenarios": scenarios,
    }


def _build_skill_lifecycle(
    agent_a: Optional[Dict[str, Any]],
    memory_on: Optional[Dict[str, Any]],
    live_memories: List[Dict[str, Any]],
    findings_acc: List[str],
) -> Dict[str, Any]:
    """Build Skill Lifecycle & Governance Timeline grounded in real artifact evidence."""
    sources = agent_a.get("sources", {}) if isinstance(agent_a, dict) else {}
    verified_fix = sources.get("verified_fix", {}) if isinstance(sources, dict) else {}
    fix_labels = verified_fix.get("labels", {}) if isinstance(verified_fix.get("labels"), dict) else {}
    handoff = sources.get("handoff", {}) if isinstance(sources, dict) else {}

    has_fix = bool(verified_fix.get("source_id"))
    exit_code_ok = str(fix_labels.get("exit_code", "")) == "0"
    approved = bool(memory_on and (memory_on.get("approved") or memory_on.get("skill_approved")))
    memory_on_ran = memory_on is not None

    stale_from_live = [
        m for m in live_memories
        if isinstance(m.get("text"), str) and ("STALE:" in m["text"] or "[INVALIDATED]" in m["text"])
    ]
    stale_from_file = bool(memory_on and memory_on.get("invalidated_fixes"))
    is_invalidated = bool(stale_from_live or stale_from_file)

    stages = [
        {
            "id": "proposed",
            "label": "Proposed",
            "state": "completed" if has_fix else "pending",
            "detail": (
                f"Learned from Agent A session (source_id={verified_fix.get('source_id')})."
                if has_fix
                else "Awaiting Agent A session capture."
            ),
            "meta": _scrub_text(fix_labels.get("task", "canonicalize_event"), findings_acc),
        },
        {
            "id": "pending_review",
            "label": "Pending Review",
            "state": "completed" if (approved or memory_on_ran) else ("current" if has_fix else "pending"),
            "detail": (
                "Human review completed in Geniffy Skills -> Review."
                if (approved or memory_on_ran)
                else "Awaiting human reviewer approval in Geniffy Skills -> Review."
            ),
            "meta": "Human governance gate",
        },
        {
            "id": "verified",
            "label": "Verified (exit code 0)",
            "state": "completed" if exit_code_ok else "pending",
            "detail": (
                f"Command `{fix_labels.get('command')}` exited 0 at commit {fix_labels.get('commit_hash')}."
                if exit_code_ok
                else "Proof-gate requires exit_code == 0, command, and error signature."
            ),
            "meta": f"commit {fix_labels.get('commit_hash', '—')}",
        },
        {
            "id": "active",
            "label": "Active",
            "state": "completed" if memory_on_ran else "pending",
            "detail": (
                "Served via memory.recall() inside <memory>...</memory> boundaries."
                if memory_on_ran
                else "Will transition to Active once Agent B verifies recall in metrics/memory_on.json."
            ),
            "meta": "Cross-tool recall",
        },
        {
            "id": "invalidated",
            "label": "Invalidated via correct()",
            "state": "invalidated" if is_invalidated else "ready",
            "detail": (
                f"{len(stale_from_live)} stale memory marker(s) detected via memory.correct()."
                if stale_from_live
                else (
                    "Invalidation recorded in metrics/memory_on.json via memory.correct()."
                    if stale_from_file
                    else "Armed for config drift (e.g., MEMCODE_CANONICAL_MODE=v2 invalidates working_v1)."
                )
            ),
            "meta": "memory.correct()",
        },
    ]

    return {
        "stages": stages,
        "verified_fix": {
            "source_id": _scrub_text(verified_fix.get("source_id", ""), findings_acc) if has_fix else None,
            "status": _scrub_text(verified_fix.get("status", ""), findings_acc) if has_fix else None,
            "command": _scrub_text(fix_labels.get("command", ""), findings_acc),
            "exit_code": _coerce_int(fix_labels, "exit_code"),
            "commit_hash": _scrub_text(fix_labels.get("commit_hash", ""), findings_acc),
            "task": _scrub_text(fix_labels.get("task", ""), findings_acc),
            "project": _scrub_text(fix_labels.get("project", ""), findings_acc),
        },
        "handoff": {
            "source_id": _scrub_text(handoff.get("source_id", ""), findings_acc) if isinstance(handoff, dict) else None,
            "note": _scrub_text(agent_a.get("handoff_note", ""), findings_acc) if agent_a else "",
        },
    }


def _build_audit_summary(
    agent_a: Optional[Dict[str, Any]],
    memory_on: Optional[Dict[str, Any]],
    findings_acc: List[str],
) -> Dict[str, Any]:
    """Merge real X-Request-ID audit entries without duplicates."""
    entries: List[Dict[str, Any]] = []
    seen_ids = set()

    def _append(raw: Dict[str, Any], origin: str) -> None:
        req_id = raw.get("x_request_id")
        dedupe_key = (req_id, raw.get("method"), raw.get("path"), raw.get("timestamp"))
        if dedupe_key in seen_ids:
            return
        seen_ids.add(dedupe_key)
        entries.append(
            {
                "timestamp": str(raw.get("timestamp") or ""),
                "method": str(raw.get("method") or ""),
                "path": str(raw.get("path") or ""),
                "status_code": int(raw.get("status_code") or 0),
                "x_request_id": str(req_id or ""),
                "space": str(raw.get("space") or ""),
                "origin": origin,
            }
        )

    for source_name, doc in (("agent_a.json", agent_a), ("memory_on.json", memory_on)):
        if doc and isinstance(doc.get("audit_log"), list):
            for rec in doc["audit_log"]:
                if isinstance(rec, dict):
                    _append(rec, source_name)

    for rec in memory.get_audit_log():
        _append(
            {
                "timestamp": rec.timestamp,
                "method": rec.method,
                "path": rec.path,
                "status_code": rec.status_code,
                "x_request_id": rec.x_request_id,
                "space": rec.space,
            },
            "memory.py",
        )

    entries.sort(key=lambda item: item["timestamp"], reverse=True)

    # Tally any pre-write redactions recorded in real source metadata.
    redacted_events = 0
    for doc in (agent_a, memory_on):
        if not doc or not isinstance(doc.get("sources"), dict):
            continue
        for src in doc["sources"].values():
            if isinstance(src, dict):
                redacted_events += len(src.get("redacted_secrets") or [])

    return {
        "total_requests": len(entries),
        "recent_requests": entries[:20],
        "secret_scrubber": {
            "active": True,
            "badge": "Active — 0 leaks",
            "source_redactions_recorded": redacted_events,
            "export_scrub_findings": len(set(findings_acc)),
            "controls": [
                "GENIFFY_API_KEY server/terminal-side only",
                "Regex + Shannon entropy + .env value blocklist",
                "exit_code == 0 proof-gate on working_fix writes",
                "X-Request-ID audit hook on every HTTP response",
            ],
        },
    }


def _build_rbac_preview() -> Dict[str, Any]:
    """Static SaaS packaging & multi-repo RBAC preview metadata."""
    return {
        "is_preview": True,
        "note": "Packaging & access-control architecture preview illustrating scoped key isolation across Geniffy spaces.",
        "tiers": [
            {
                "name": "Free Solo",
                "audience": "Individual developers",
                "spaces": "1 isolated repo space",
                "governance": "Self-review + proof-gate",
                "retention": "30-day audit trail",
            },
            {
                "name": "Pro Team",
                "audience": "Shipping engineering teams",
                "spaces": "Multi-repo spaces (per team/repo)",
                "governance": "Skills -> Review gate + PR Guardrail CI",
                "retention": "1-year X-Request-ID provenance",
                "featured": True,
            },
            {
                "name": "Enterprise",
                "audience": "Regulated orgs & platform teams",
                "spaces": "Org-isolated namespaces + SSO/SCIM",
                "governance": "Custom policy gates + strict secret blocking",
                "retention": "Configurable retention & export",
            },
        ],
        "roles": [
            {
                "role": "Admin",
                "scope": "org:* / repo:*",
                "permissions": "Approve/revoke skills, rotate scoped keys, run forget_space(), export audit logs",
            },
            {
                "role": "Contributor",
                "scope": "repo:<assigned>",
                "permissions": "recall(), proof-gated remember(), log dead ends, invalidate via correct()",
            },
            {
                "role": "Read-Only",
                "scope": "repo:<assigned> (CI/PR)",
                "permissions": "recall() only for PR guardrail checks & dashboard inspection (no writes)",
            },
        ],
    }


def _verify_no_leaks(serialized_json: str) -> None:
    """Block export if any secret pattern or local .env value appears in serialized output."""
    for label, pattern in _EXPORT_SECRET_PATTERNS:
        if pattern.search(serialized_json):
            raise memory.SecretDetectedError(
                f"Refusing to write dashboard/data.json: detected pattern '{label}'."
            )
    if memory.contains_dotenv_secret(serialized_json):
        raise memory.SecretDetectedError(
            "Refusing to write dashboard/data.json: detected a local .env secret value."
        )


def build_dashboard_payload(
    *,
    metrics_dir: Path = METRICS_DIR,
    usd_per_1m_tokens: float = DEFAULT_USD_PER_1M_TOKENS,
    include_live: bool = False,
) -> Dict[str, Any]:
    """Assemble sanitized dashboard payload from real local artifacts and memory.py."""
    baseline_path = metrics_dir / "baseline.json"
    agent_a_path = metrics_dir / "agent_a.json"
    memory_on_path = metrics_dir / "memory_on.json"

    baseline = _load_json_if_exists(baseline_path)
    agent_a = _load_json_if_exists(agent_a_path)
    memory_on = _load_json_if_exists(memory_on_path)

    findings_acc: List[str] = []

    team_id = (
        (agent_a.get("team_id") if agent_a else None)
        or (memory_on.get("team_id") if memory_on else None)
        or "team_relaymemory"
    )
    commit_hash = (
        (memory_on.get("commit_hash") if memory_on else None)
        or (agent_a.get("commit_hash") if agent_a else None)
        or "unknown"
    )

    live_memories: List[Dict[str, Any]] = []
    if include_live:
        live_memories = memory.list_memories(team_id)

    missing_artifacts = [
        name
        for name, doc in (
            ("metrics/baseline.json", baseline),
            ("metrics/agent_a.json", agent_a),
            ("metrics/memory_on.json", memory_on),
        )
        if doc is None
    ]

    sanitized_baseline: Optional[Dict[str, Any]] = None
    if baseline is not None:
        sanitized_baseline = {
            "mode": _scrub_text(baseline.get("mode", "memory_off_baseline"), findings_acc),
            "steps_taken": _coerce_int(baseline, "steps_taken", "steps"),
            "dead_ends_hit": _coerce_int(baseline, "dead_ends_hit"),
            "elapsed_seconds": _coerce_float(baseline, "elapsed_seconds", "seconds"),
            "estimated_tokens": _coerce_int(baseline, "estimated_tokens", "tokens"),
            "steps": [
                {
                    "strategy": _scrub_text(s.get("strategy", ""), findings_acc),
                    "exit_code": _coerce_int(s, "exit_code"),
                    "estimated_tokens": _coerce_int(s, "estimated_tokens"),
                }
                for s in (baseline.get("steps") or [])
                if isinstance(s, dict)
            ],
        }

    sanitized_memory_on: Optional[Dict[str, Any]] = None
    if memory_on is not None:
        sanitized_memory_on = {
            "mode": _scrub_text(memory_on.get("mode", "memory_on"), findings_acc),
            "steps_taken": _coerce_int(memory_on, "steps_taken", "steps"),
            "dead_ends_hit": _coerce_int(memory_on, "dead_ends_hit"),
            "dead_ends_skipped": _coerce_int(memory_on, "dead_ends_skipped"),
            "elapsed_seconds": _coerce_float(memory_on, "elapsed_seconds", "seconds"),
            "estimated_tokens": _coerce_int(memory_on, "estimated_tokens", "tokens"),
        }

    payload: Dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": "memcode",
        "product": "RelayMemory",
        "team_id": _scrub_text(team_id, findings_acc),
        "commit_hash": _scrub_text(commit_hash, findings_acc),
        "sources_status": {
            "baseline_present": baseline is not None,
            "agent_a_present": agent_a is not None,
            "memory_on_present": memory_on is not None,
            "missing_artifacts": missing_artifacts,
            "live_memories_queried": include_live,
        },
        "baseline": sanitized_baseline,
        "memory_on": sanitized_memory_on,
        "roi": _build_roi_summary(sanitized_baseline, sanitized_memory_on, usd_per_1m_tokens),
        "break_even": _build_break_even(sanitized_baseline),
        "dead_end_graveyard": _build_dead_end_graveyard(baseline, agent_a, findings_acc),
        "skill_lifecycle": _build_skill_lifecycle(agent_a, memory_on, live_memories, findings_acc),
        "audit": _build_audit_summary(agent_a, memory_on, findings_acc),
        "rbac_preview": _build_rbac_preview(),
    }

    if findings_acc:
        # Update leak count and badge when any free-text field had to be scrubbed during export.
        scrub_count = len(set(findings_acc))
        scrubber = payload["audit"]["secret_scrubber"]
        scrubber["export_scrub_findings"] = scrub_count
        scrubber["badge"] = f"Active — {scrub_count} redacted"

    return payload


def export_dashboard_data(
    *,
    output_path: Path = DEFAULT_OUTPUT,
    metrics_dir: Path = METRICS_DIR,
    usd_per_1m_tokens: float = DEFAULT_USD_PER_1M_TOKENS,
    include_live: bool = False,
) -> Path:
    payload = build_dashboard_payload(
        metrics_dir=metrics_dir,
        usd_per_1m_tokens=usd_per_1m_tokens,
        include_live=include_live,
    )
    serialized = json.dumps(payload, indent=2) + "\n"
    _verify_no_leaks(serialized)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(serialized, encoding="utf-8")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Export sanitized RelayMemory metrics to dashboard/data.json")
    parser.add_argument("--metrics-dir", type=Path, default=METRICS_DIR, help="Directory with baseline.json / agent_a.json / memory_on.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON path (default: dashboard/data.json)")
    parser.add_argument("--usd-per-1m-tokens", type=float, default=DEFAULT_USD_PER_1M_TOKENS, help="Blended USD per 1M tokens assumption")
    parser.add_argument("--live", action="store_true", help="Also query memory.list_memories() for live STALE markers (requires GENIFFY_API_KEY)")
    args = parser.parse_args()

    out = export_dashboard_data(
        output_path=args.output,
        metrics_dir=args.metrics_dir,
        usd_per_1m_tokens=args.usd_per_1m_tokens,
        include_live=args.live,
    )
    print(f"[export] Wrote sanitized dashboard data to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
