"""Step 3 runner: record Memory Off baseline and execute Agent A (proof-gated save + handoff)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_APP_DIR = REPO_ROOT / "demo-app"
METRICS_DIR = REPO_ROOT / "metrics"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402

PROMPT_BASE_TOKENS = 650
REASONING_TOKENS_PER_STEP = 480


def _estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


def _run_demo_pytest(strategy: str, canonical_mode: str = "v1") -> Tuple[int, str]:
    env = {
        **os.environ,
        "MEMCODE_STRATEGY": strategy,
        "MEMCODE_CANONICAL_MODE": canonical_mode,
    }
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=str(DEMO_APP_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode, (proc.stdout + "\n" + proc.stderr).strip()


def _git_short_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=str(REPO_ROOT),
        text=True,
        timeout=5,
    ).strip()


def record_baseline() -> Dict[str, object]:
    """Run Memory Off baseline against demo-app/ without reading Geniffy."""
    t0 = time.perf_counter()
    steps = 0
    tokens = 0
    step_logs = []

    for strategy, expected_ok in (
        ("seeded_bug", False),
        ("dead_end_1", False),
        ("dead_end_2", False),
        ("working_v1", True),
    ):
        code, out = _run_demo_pytest(strategy, "v1")
        if (code == 0) != expected_ok:
            raise RuntimeError(f"Unexpected exit code {code} for {strategy}")
        steps += 1
        step_tokens = PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(out)
        tokens += step_tokens
        step_logs.append({"strategy": strategy, "exit_code": code, "estimated_tokens": step_tokens})

    elapsed = round(time.perf_counter() - t0, 3)
    payload: Dict[str, object] = {
        "mode": "memory_off_baseline",
        "steps_taken": steps,
        "dead_ends_hit": 2,
        "elapsed_seconds": elapsed,
        "estimated_tokens": tokens,
        "steps": step_logs,
    }
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    (METRICS_DIR / "baseline.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def run_agent_a(team_id: str) -> Dict[str, object]:
    """Run Session 1 (Agent A): recall empty -> 2 dead ends -> verified fix -> handoff."""
    memory.clear_audit_log()
    commit_hash = _git_short_head()

    # Confirm demo-app fails out of the box
    code_seed, err_seed = _run_demo_pytest("seeded_bug", "v1")
    if code_seed == 0:
        raise RuntimeError("Expected demo-app seeded_bug to fail out of the box.")
    norm_err_seed = memory.normalize_error_signature(err_seed)

    # 1. recall() first to confirm memory starts empty
    initial_briefing = memory.recall(team_id, cue=norm_err_seed, project="memcode")
    print("=== Initial recall() ===")
    print(initial_briefing)

    # 2. Attempt Dead End #1 -> confirm non-zero -> save [DEAD END]
    code1, err1 = _run_demo_pytest("dead_end_1", "v1")
    if code1 == 0:
        raise RuntimeError("Expected dead_end_1 to fail pytest, but it exited 0.")
    norm_err1 = memory.normalize_error_signature(err1)
    de1 = memory.remember(
        team_id,
        f"[DEAD END] canonicalize_event dead_end_1 (`python -m pytest -q` exited {code1}): "
        f"Adding only sort_keys=True leaves nested None values intact and fails "
        f"test_null_handling_matches_configured_canonical_mode. Error signature: {norm_err1}",
        meta={
            "kind": "dead_end",
            "project": "memcode",
            "task": "canonicalize_event",
            "command": "python -m pytest -q",
            "error_signature": norm_err1[:110],
        },
        wait=True,
    )
    print(f"[Agent A] Saved Dead End #1 (source_id={de1['source_id']}, status={de1['status']})")

    # 3. Attempt Dead End #2 -> confirm non-zero -> save [DEAD END]
    code2, err2 = _run_demo_pytest("dead_end_2", "v1")
    if code2 == 0:
        raise RuntimeError("Expected dead_end_2 to fail pytest, but it exited 0.")
    norm_err2 = memory.normalize_error_signature(err2)
    de2 = memory.remember(
        team_id,
        f"[DEAD END] canonicalize_event dead_end_2 (`python -m pytest -q` exited {code2}): "
        f"Recursively stripping None AND sorting lists breaks test_preserves_tag_order_and_does_not_mutate_input "
        f"because tag priority order matters. Error signature: {norm_err2}",
        meta={
            "kind": "dead_end",
            "project": "memcode",
            "task": "canonicalize_event",
            "command": "python -m pytest -q",
            "error_signature": norm_err2[:110],
        },
        wait=True,
    )
    print(f"[Agent A] Saved Dead End #2 (source_id={de2['source_id']}, status={de2['status']})")

    # 4. Apply Fix #3 -> verify exit_code == 0 and persist via remember_verified_fix()
    prev_strategy = os.environ.get("MEMCODE_STRATEGY")
    prev_mode = os.environ.get("MEMCODE_CANONICAL_MODE")
    os.environ["MEMCODE_STRATEGY"] = "working_v1"
    os.environ["MEMCODE_CANONICAL_MODE"] = "v1"
    try:
        fix_res = memory.remember_verified_fix(
            team_id,
            error_output=err_seed,
            fix_summary=(
                "Use _clean_v1 to recursively clone dicts omitting None values while preserving list order "
                "without mutating input, then serialize with json.dumps(..., sort_keys=True, separators=(',', ':'))."
            ),
            command=(sys.executable, "-m", "pytest", "-q"),
            cwd=DEMO_APP_DIR,
            meta={"project": "memcode", "task": "canonicalize_event", "strategy": "working_v1"},
            wait=True,
        )
    finally:
        if prev_strategy is None:
            os.environ.pop("MEMCODE_STRATEGY", None)
        else:
            os.environ["MEMCODE_STRATEGY"] = prev_strategy
        if prev_mode is None:
            os.environ.pop("MEMCODE_CANONICAL_MODE", None)
        else:
            os.environ["MEMCODE_CANONICAL_MODE"] = prev_mode
    print(f"[Agent A] Saved [VERIFIED FIX] (source_id={fix_res['source_id']}, status={fix_res['status']}, commit={commit_hash})")

    # 5. Structured handoff: DONE / NEXT / BROKEN
    handoff_note = (
        f"DONE: Verified canonicalize_event fix _clean_v1 via `python -m pytest -q` (exit_code=0, commit={commit_hash}).\n"
        f"NEXT: Approve learned skill in Geniffy Skills -> Review, run Agent B in a fresh session, then test stale-fix invalidation by toggling MEMCODE_CANONICAL_MODE=v2 in demo-app/config.py.\n"
        f"BROKEN: dead_end_1 (sort_keys=True only fails null stripping) and dead_end_2 (sorting lists breaks tag order)."
    )
    handoff_res = memory.remember(
        team_id,
        handoff_note,
        meta={"kind": "handoff", "project": "memcode", "task": "canonicalize_event"},
        wait=True,
    )
    print(f"[Agent A] Saved handoff (source_id={handoff_res['source_id']}, status={handoff_res['status']})")

    audit = [
        {
            "timestamp": a.timestamp,
            "method": a.method,
            "path": a.path,
            "status_code": a.status_code,
            "x_request_id": a.x_request_id,
            "space": a.space,
        }
        for a in memory.get_audit_log()
    ]
    result: Dict[str, object] = {
        "team_id": team_id,
        "commit_hash": commit_hash,
        "initial_briefing": initial_briefing,
        "normalized_error_signature": norm_err_seed,
        "sources": {
            "dead_end_1": de1,
            "dead_end_2": de2,
            "verified_fix": fix_res,
            "handoff": handoff_res,
        },
        "handoff_note": handoff_note,
        "audit_log": audit,
    }
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    (METRICS_DIR / "agent_a.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    team_id = os.environ.get("GENIFFY_TEAM_SPACE", "repo_subhomoy-byte_memcode_4f4f41ff").strip() or "repo_subhomoy-byte_memcode_4f4f41ff"
    baseline = record_baseline()
    print("=== Baseline (Memory Off) ===")
    print(json.dumps(baseline, indent=2))
    agent_a = run_agent_a(team_id)
    print("\n=== X-Request-IDs Logged ===")
    for entry in agent_a["audit_log"]:
        print(f"{entry['method']} {entry['path']} -> {entry['status_code']} [X-Request-ID={entry['x_request_id']}]")
    print("\n=== Handoff Note Saved ===")
    print(agent_a["handoff_note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
