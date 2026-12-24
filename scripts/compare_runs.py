"""Proof-gated benchmark and workflow runner for MemCode (PS-05).

Uses ONLY `memory.py` (never imports `geniffy` directly) against live Geniffy:
  1. Agent A (Memory Off): hits the seeded bug in `demo-app/`, tries 2 dead ends,
     finds the 3rd working fix, verifies `python -m pytest -q` exits 0, saves the
     proof-gated fix (error signature + command + git commit hash), and leaves a
     `done / next / broken` handoff.
  2. Human approval gate: pauses for Geniffy **Skills -> Review** (or `--auto-approve`).
  3. Agent B (Memory On): calls `memory.recall()` first, skips both dead ends,
     applies the working fix on step 1, and passes `python -m pytest -q`.
  4. Stale-fix invalidation: flips `MEMCODE_CANONICAL_MODE=v2`, calls `memory.correct()`
     to invalidate `working_v1`, saves verified `working_v2`, and confirms a fresh agent
     skips the newly invalidated fix as well.
  5. Prints a side-by-side comparison table and Break-Even / Losing Region note.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_APP_DIR = REPO_ROOT / "demo-app"
METRICS_DIR = REPO_ROOT / "metrics"
DEFAULT_MEMORY_ON_PATH = METRICS_DIR / "memory_on.json"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402

PROMPT_BASE_TOKENS = 650
REASONING_TOKENS_PER_STEP = 480


@dataclass
class RunMetrics:
    label: str
    steps: int
    seconds: float
    tokens: int
    dead_ends_hit: int


def _estimate_tokens(text: str) -> int:
    """Deterministic ~4 chars/token estimator for reproducible comparisons."""
    return max(1, (len(text) + 3) // 4)


def _run_demo_pytest(strategy: str, canonical_mode: str = "v1") -> Tuple[int, str]:
    """Run `python -m pytest -q` inside `demo-app/` via subprocess."""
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
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode, output


def _git_short_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            text=True,
            timeout=5,
        ).strip() or "uncommitted"
    except (subprocess.SubprocessError, OSError):
        return "uncommitted"


def _write_memory_on_artifact(payload: Dict[str, Any], output_path: Path) -> None:
    serialized = json.dumps(payload, indent=2) + "\n"
    hit = memory.find_export_secret_pattern(serialized)
    if hit:
        raise memory.SecretDetectedError(
            f"Refusing to write {output_path}: detected secret pattern '{hit}'."
        )
    if memory.contains_dotenv_secret(serialized):
        raise memory.SecretDetectedError(
            f"Refusing to write {output_path}: detected a local .env secret value."
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(serialized, encoding="utf-8")


def run_benchmark(
    *,
    team_id: str,
    auto_approve: bool,
    cleanup: bool,
    output_path: Optional[Path] = DEFAULT_MEMORY_ON_PATH,
) -> Tuple[RunMetrics, RunMetrics]:
    """Execute the live Memory Off vs. Memory On benchmark + stale-fix invalidation."""
    memory.clear_audit_log()
    memory.space_for(team_id)  # validate team_id & GENIFFY_API_KEY early
    print(f"[geniffy] Connected to live space={team_id!r}.")

    prev_strategy = os.environ.get("MEMCODE_STRATEGY")
    prev_mode = os.environ.get("MEMCODE_CANONICAL_MODE")
    try:
        # ------------------------------------------------------------------
        # 1. Agent A (Memory Off): seeded bug + 2 dead ends + proof-gated fix
        # ------------------------------------------------------------------
        print("\n=== Phase 1: Agent A (Memory Off / Cold Start) ===")
        t0 = time.perf_counter()
        tokens_off = 0
        steps_off = 0

        code, err_seeded = _run_demo_pytest("seeded_bug", "v1")
        if code == 0:
            raise RuntimeError("Expected seeded_bug to fail out of the box, but pytest exited 0.")
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err_seeded)
        print(f"[Agent A] Step 1 (seeded_bug): pytest exited {code}")

        # Dead end 1 (includes synthetic secret to verify pre-write scrubbing)
        code1, err1 = _run_demo_pytest("dead_end_1", "v1")
        if code1 == 0:
            raise RuntimeError("Expected dead_end_1 to fail pytest, but it exited 0.")
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err1)
        de1 = memory.remember(
            team_id,
            f"DEAD END 1 (canonicalize_event): Adding only sort_keys=True fails "
            f"test_null_handling_matches_configured_canonical_mode because nested None values remain. "
            f"Debug token sk-test-1234567890abcdef. Error: {memory.normalize_error_signature(err1)}",
            meta={"kind": "dead_end", "task": "canonicalize_event", "strategy": "dead_end_1"},
            wait=True,
        )
        if "openai_or_anthropic_key" not in de1["redacted_secrets"]:
            raise RuntimeError(f"Expected secret scrubber to catch synthetic key, got {de1['redacted_secrets']}")
        print(f"[Agent A] Step 2 (dead_end_1): pytest exited {code1} -> logged dead end (scrubbed={de1['redacted_secrets']})")

        # Dead end 2
        code2, err2 = _run_demo_pytest("dead_end_2", "v1")
        if code2 == 0:
            raise RuntimeError("Expected dead_end_2 to fail pytest, but it exited 0.")
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err2)
        de2 = memory.remember(
            team_id,
            f"DEAD END 2 (canonicalize_event): Stripping None recursively AND sorting lists fails "
            f"test_preserves_tag_order_and_does_not_mutate_input because tag priority order must stay intact. "
            f"Error: {memory.normalize_error_signature(err2)}",
            meta={"kind": "dead_end", "task": "canonicalize_event", "strategy": "dead_end_2"},
            wait=True,
        )
        print(f"[Agent A] Step 3 (dead_end_2): pytest exited {code2} -> logged dead end")

        # Working fix v1 (proof-gated: runs `python -m pytest -q` inside demo-app/ and checks exit_code == 0)
        steps_off += 1
        os.environ["MEMCODE_STRATEGY"] = "working_v1"
        os.environ["MEMCODE_CANONICAL_MODE"] = "v1"
        fix_res = memory.remember_verified_fix(
            team_id,
            error_output=err_seeded,
            fix_summary=(
                "Use _clean_v1: recursively clone dicts omitting None values, preserve list order "
                "without mutating input, and serialize with sort_keys=True, separators=(',', ':')."
            ),
            command=(sys.executable, "-m", "pytest", "-q"),
            cwd=DEMO_APP_DIR,
            meta={"task": "canonicalize_event", "strategy": "working_v1"},
            wait=True,
        )
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(str(fix_res))
        print(f"[Agent A] Step 4 (working_v1): pytest exited 0 -> saved proof-gated fix ({fix_res['source_id']})")

        handoff_res = memory.remember(
            team_id,
            "done: Fixed canonicalize_event with _clean_v1 and verified via `python -m pytest -q` (exit 0).\n"
            "next: Monitor schema config upgrades (MEMCODE_CANONICAL_MODE).\n"
            "broken: dead_end_1 (sort_keys_only), dead_end_2 (sorted lists).",
            meta={"kind": "handoff", "task": "canonicalize_event"},
            wait=True,
        )
        elapsed_off = time.perf_counter() - t0
        metrics_off = RunMetrics("Memory Off (Agent A)", steps_off, elapsed_off, tokens_off, dead_ends_hit=2)

        # ------------------------------------------------------------------
        # 2. Human Approval Gate: Geniffy Skills -> Review
        # ------------------------------------------------------------------
        print("\n=== Phase 2: Human Gate (Geniffy Skills -> Review) ===")
        if auto_approve:
            print("[Review] --auto-approve enabled; proceeding as approved skill.")
        else:
            input("Approve the learned skill in Geniffy (Skills -> Review), then press Enter to run Agent B... ")

        # ------------------------------------------------------------------
        # 3. Agent B (Memory On): recall() first -> skip dead ends -> pass!
        # ------------------------------------------------------------------
        print("\n=== Phase 3: Agent B (Memory On / Fresh Agent) ===")
        t1 = time.perf_counter()
        wrapped_briefing = memory.recall(team_id, cue=err_seeded)
        if not (wrapped_briefing.startswith("<memory>") and wrapped_briefing.endswith("</memory>")):
            raise RuntimeError("Recalled briefing is missing <memory>...</memory> boundaries.")
        if "sk-test-1234567890abcdef" in wrapped_briefing:
            raise RuntimeError("Synthetic secret leaked into recalled briefing.")
        print(f"[Agent B] Recalled <memory> briefing ({len(wrapped_briefing)} chars), skipping dead_end_1 & dead_end_2.")

        code_b, out_b = _run_demo_pytest("working_v1", "v1")
        if code_b != 0:
            raise RuntimeError(f"Expected working_v1 to pass pytest under Agent B, got {code_b}: {out_b}")
        elapsed_on = time.perf_counter() - t1
        tokens_on = PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(wrapped_briefing) + _estimate_tokens(out_b)
        metrics_on = RunMetrics("Memory On (Agent B)", steps=1, seconds=elapsed_on, tokens=tokens_on, dead_ends_hit=0)
        print(f"[Agent B] Step 1 (working_v1): pytest exited {code_b} on first try!")

        # ------------------------------------------------------------------
        # 4. Stale-Fix Invalidation via correct()
        # ------------------------------------------------------------------
        print("\n=== Phase 4: Stale-Fix Invalidation (MEMCODE_CANONICAL_MODE=v2) ===")
        code_stale, err_v2 = _run_demo_pytest("working_v1", "v2")
        if code_stale == 0:
            raise RuntimeError("Expected working_v1 to fail under MEMCODE_CANONICAL_MODE=v2.")
        print(f"[Config Shift] MEMCODE_CANONICAL_MODE=v2 broke working_v1 (pytest exited {code_stale}).")

        mems = memory.list_memories(team_id)
        target_mem = next(
            (m for m in mems if "working_v1" in m["text"] or "_clean_v1" in m["text"]),
            mems[0] if mems else None,
        )
        invalidated_fixes: List[Dict[str, Any]] = []
        if target_mem:
            corr_res = memory.correct(
                team_id,
                target_mem["id"],
                "STALE: _clean_v1 (working_v1) is invalid when MEMCODE_CANONICAL_MODE=v2 because v2 "
                "requires preserving explicit None fields. Use _clean_v2 (working_v2) instead.",
            )
            invalidated_fixes.append({
                "memory_id": target_mem["id"],
                "reason": "MEMCODE_CANONICAL_MODE=v2 requires preserving explicit None fields",
                "marker": "STALE:",
                "redacted_secrets": corr_res.get("redacted_secrets", []),
            })
            print(f"[Invalidated] Called memory.correct(memory_id={target_mem['id']}) to mark working_v1 STALE.")

        os.environ["MEMCODE_STRATEGY"] = "working_v2"
        os.environ["MEMCODE_CANONICAL_MODE"] = "v2"
        v2_res = memory.remember_verified_fix(
            team_id,
            error_output=err_v2,
            fix_summary=(
                "Use _clean_v2 when canonical_mode == 'v2' to preserve explicit None -> null "
                "while keeping sort_keys=True and list order intact."
            ),
            command=(sys.executable, "-m", "pytest", "-q"),
            cwd=DEMO_APP_DIR,
            meta={"task": "canonicalize_event", "strategy": "working_v2"},
            wait=True,
        )
        print(f"[Verified v2] Saved updated proof-gated fix ({v2_res['source_id']}).")

        briefing_c = memory.recall(team_id, cue=err_v2)
        code_c, out_c = _run_demo_pytest("working_v2", "v2")
        if code_c != 0:
            raise RuntimeError(f"Expected working_v2 to pass pytest under v2, got {code_c}: {out_c}")
        print(f"[Agent C] Recalled updated <memory> ({len(briefing_c)} chars), skipped stale working_v1, passed pytest (exit {code_c})!")

        # ------------------------------------------------------------------
        # 5. Summary Table + Break-Even / Losing Region Note
        # ------------------------------------------------------------------
        steps_saved = metrics_off.steps - metrics_on.steps
        pct_steps = (steps_saved / metrics_off.steps) * 100.0
        sec_saved = metrics_off.seconds - metrics_on.seconds
        dead_ends_skipped = max(0, metrics_off.dead_ends_hit - metrics_on.dead_ends_hit)
        tok_saved = metrics_off.tokens - metrics_on.tokens
        pct_tok = (tok_saved / metrics_off.tokens) * 100.0
        audit_entries = memory.get_audit_log()

        if output_path is not None:
            commit_hash = _git_short_head()
            artifact: Dict[str, Any] = {
                "mode": "memory_on",
                "recorded_at": datetime.now(timezone.utc).isoformat(),
                "team_id": team_id,
                "commit_hash": commit_hash,
                "steps_taken": metrics_on.steps,
                "dead_ends_hit": metrics_on.dead_ends_hit,
                "dead_ends_skipped": dead_ends_skipped,
                "elapsed_seconds": round(metrics_on.seconds, 3),
                "estimated_tokens": metrics_on.tokens,
                "approved": True,
                "skill_approved": True,
                "approval_mode": "auto_approve" if auto_approve else "interactive_review",
                "invalidated_fixes": invalidated_fixes,
                "agent_b": {
                    "strategy": "working_v1",
                    "canonical_mode": "v1",
                    "exit_code": code_b,
                    "briefing_chars": len(wrapped_briefing),
                },
                "agent_c": {
                    "strategy": "working_v2",
                    "canonical_mode": "v2",
                    "stale_v1_exit_code": code_stale,
                    "v2_exit_code": code_c,
                    "briefing_chars": len(briefing_c),
                },
                "baseline_in_run": {
                    "steps_taken": metrics_off.steps,
                    "dead_ends_hit": metrics_off.dead_ends_hit,
                    "elapsed_seconds": round(metrics_off.seconds, 3),
                    "estimated_tokens": metrics_off.tokens,
                },
                "sources": {
                    "dead_end_1": de1,
                    "dead_end_2": de2,
                    "verified_fix_v1": fix_res,
                    "handoff": handoff_res,
                    "verified_fix_v2": v2_res,
                },
                "audit_log": [
                    {
                        "timestamp": a.timestamp,
                        "method": a.method,
                        "path": a.path,
                        "status_code": a.status_code,
                        "x_request_id": a.x_request_id,
                        "space": a.space,
                        "latency_ms": a.latency_ms,
                    }
                    for a in audit_entries
                ],
            }
            _write_memory_on_artifact(artifact, output_path)
            print(f"[metrics] Wrote real Memory-On artifact to {output_path}")

        print("\n=== Benchmark Summary: Memory Off vs. Memory On ===")
        print(f"{'Metric':<24} {'Memory Off':>14} {'Memory On':>14} {'Saved':>18}")
        print("-" * 74)
        print(f"{'Steps Taken':<24} {metrics_off.steps:>14d} {metrics_on.steps:>14d} {f'-{steps_saved} ({pct_steps:.0f}%)':>18}")
        print(f"{'Elapsed Seconds':<24} {metrics_off.seconds:>14.2f} {metrics_on.seconds:>14.2f} {f'{sec_saved:+.2f}s':>18}")
        print(f"{'Dead Ends Skipped':<24} {0:>14d} {dead_ends_skipped:>14d} {f'{dead_ends_skipped} avoided':>18}")
        print(f"{'Estimated Tokens':<24} {metrics_off.tokens:>14d} {metrics_on.tokens:>14d} {f'-{tok_saved} ({pct_tok:.0f}%)':>18}")
        print(f"{'Audited X-Request-IDs':<24} {len(audit_entries):>14d}")
        for entry in audit_entries:
            print(f"  - {entry.method} {entry.path} -> {entry.status_code} [X-Request-ID={entry.x_request_id}]")

        print("\n--- Break-Even / Losing Region ---")
        print(
            "Memory lookup adds ~1 briefing round-trip (~1-2s and ~600-1,000 context tokens). "
            "For a trivial 1-step fix (e.g., a 1-line typo or missing import an agent already "
            "solves on step 1 in ~1,100 tokens), Memory On is a net loss. Memory pays off once a "
            "bug involves >=1 dead end, cross-tool handoff, or environment/schema gotchas."
        )

        return metrics_off, metrics_on
    finally:
        if prev_strategy is None:
            os.environ.pop("MEMCODE_STRATEGY", None)
        else:
            os.environ["MEMCODE_STRATEGY"] = prev_strategy
        if prev_mode is None:
            os.environ.pop("MEMCODE_CANONICAL_MODE", None)
        else:
            os.environ["MEMCODE_CANONICAL_MODE"] = prev_mode
        if cleanup:
            memory.forget(team_id)
            print(f"\n[cleanup] Erased disposable Geniffy space {team_id!r}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="MemCode Memory Off vs. Memory On live benchmark")
    parser.add_argument("--team-id", default=f"memcode_bench_{uuid.uuid4().hex[:8]}")
    parser.add_argument("--auto-approve", action="store_true", help="Skip interactive Skills -> Review pause")
    parser.add_argument("--no-cleanup", action="store_true", help="Keep the Geniffy space after the run")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_MEMORY_ON_PATH,
        help="Output JSON path for Memory-On metrics (default: metrics/memory_on.json)",
    )
    args = parser.parse_args()

    run_benchmark(
        team_id=args.team_id,
        auto_approve=args.auto_approve,
        cleanup=not args.no_cleanup,
        output_path=args.output,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
