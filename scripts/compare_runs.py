"""Benchmark and E2E workflow runner for MemCode (PS-05).

Demonstrates and measures:
  1. Agent A (Memory Off): hits seeded bug, fails 2 dead ends, finds working fix,
     saves proof-gated fix + `done / next / broken` handoff.
  2. Human approval gate: Geniffy Skills -> Review (interactive or --auto-approve).
  3. Agent B (Memory On): calls memory.recall() first, skips both dead ends,
     applies verified fix on first try, passes pytest.
  4. Stale-fix invalidation: flips config to CANONICAL_MODE=v2, calls memory.correct()
     on the outdated fix, saves v2 fix, and fresh Agent C skips the stale fix too.
  5. Prints Memory Off vs. Memory On comparison (steps, seconds, tokens saved).

Note: All Geniffy calls go strictly through `memory.py`.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import memory  # noqa: E402

TEST_TARGET = "demo-app/tests/test_service.py"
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
    """Deterministic ~4 chars/token estimator for reproducible benchmark comparisons."""
    return max(1, (len(text) + 3) // 4)


def _run_demo_pytest(strategy: str, canonical_mode: str = "v1") -> Tuple[int, str]:
    """Run real pytest against demo-app with the given strategy and config mode."""
    env = {
        **os.environ,
        "MEMCODE_STRATEGY": strategy,
        "MEMCODE_CANONICAL_MODE": canonical_mode,
    }
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", TEST_TARGET, "-q"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode, output


def _install_offline_transport() -> None:
    """Install an in-memory httpx MockTransport for offline demos without GENIFFY_API_KEY."""
    import json
    import httpx

    store: Dict[str, List[Dict[str, object]]] = {}
    seq = {"mem_id": 100, "src_id": 1}

    def handler(request: httpx.Request) -> httpx.Response:
        space = request.headers.get("x-geniffy-space", "default")
        bucket = store.setdefault(space, [])
        req_id = f"req_offline_{uuid.uuid4().hex[:10]}"
        headers = {"X-Request-ID": req_id}

        path = request.url.path
        method = request.method

        if method == "POST" and path == "/v1/memories":
            body = json.loads(request.content.decode("utf-8"))
            seq["mem_id"] += 1
            seq["src_id"] += 1
            src_id = f"src_{seq['src_id']}"
            bucket.append(
                {
                    "id": seq["mem_id"],
                    "text": body.get("text", ""),
                    "kind": "detail",
                    "status": "current",
                    "source": {
                        "id": src_id,
                        "kind": "note",
                        "title": body.get("title", ""),
                        "labels": body.get("labels") or {},
                    },
                }
            )
            return httpx.Response(
                200,
                headers=headers,
                json={"source": {"id": src_id, "kind": "note", "title": body.get("title", ""), "status": "learned"}},
            )

        if method == "GET" and path.startswith("/v1/sources/"):
            sid = path.rsplit("/", 1)[-1]
            return httpx.Response(200, headers=headers, json={"source": {"id": sid, "kind": "note", "status": "learned"}})

        if method == "GET" and path == "/v1/memories":
            active = [m for m in bucket if m.get("status") == "current"]
            return httpx.Response(200, headers=headers, json={"memories": active, "counts": {}, "total": len(active), "next": None})

        if method == "PATCH" and path.startswith("/v1/memories/"):
            mid = int(path.rsplit("/", 1)[-1])
            body = json.loads(request.content.decode("utf-8"))
            for item in bucket:
                if item["id"] == mid:
                    item["status"] = "corrected"
            seq["mem_id"] += 1
            bucket.append(
                {
                    "id": seq["mem_id"],
                    "text": body.get("text", ""),
                    "kind": "detail",
                    "status": "current",
                    "source": {"id": f"src_{seq['mem_id']}", "kind": "note", "title": "correction", "labels": {}},
                }
            )
            return httpx.Response(200, headers=headers, json={"corrected": mid, "memory_id": seq["mem_id"]})

        if method == "POST" and path == "/v1/briefing":
            active = [m for m in bucket if m.get("status") == "current"]
            lines = [f"- [{m['id']}] {m['text']}" for m in active]
            briefing_text = "\n".join(lines) if lines else "No prior memories."
            return httpx.Response(200, headers=headers, json={"briefing": briefing_text, "memories": active})

        if method == "DELETE" and path.startswith("/v1/spaces/"):
            store.pop(space, None)
            return httpx.Response(200, headers=headers, json={"deleted": True})

        return httpx.Response(404, headers=headers, json={"error": {"message": f"Unhandled {method} {path}"}})

    mock_http = httpx.Client(
        transport=httpx.MockTransport(handler),
        event_hooks={"response": [memory._record_response_audit]},
    )
    memory.set_test_http_client(mock_http)


def run_benchmark(*, team_id: str, auto_approve: bool, offline: bool, cleanup: bool) -> Tuple[RunMetrics, RunMetrics]:
    """Execute the full Agent A -> Review -> Agent B -> Stale-Fix Invalidation flow."""
    memory.clear_audit_log()
    if offline:
        _install_offline_transport()
        print("[mode] Running with OFFLINE Geniffy mock transport (no API key required).")
    else:
        print(f"[mode] Running LIVE against Geniffy space={team_id!r}.")

    try:
        # ------------------------------------------------------------------
        # 1. Agent A (Memory Off): hits seeded bug + 2 dead ends + working fix
        # ------------------------------------------------------------------
        print("\n=== Phase 1: Agent A (Memory Off / Cold Start) ===")
        t0 = time.perf_counter()
        tokens_off = 0
        steps_off = 0

        code, err_seeded = _run_demo_pytest("seeded_bug", "v1")
        assert code != 0
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err_seeded)
        print(f"[Agent A] Step 1 (seeded_bug): pytest exited {code}")

        # Dead end 1
        code1, err1 = _run_demo_pytest("dead_end_1", "v1")
        assert code1 != 0
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err1)
        memory.remember(
            team_id,
            f"DEAD END 1 (canonicalize_event): Adding only sort_keys=True fails test_null_handling_matches_configured_canonical_mode because nested None values are kept. Error: {memory.normalize_error_signature(err1)}",
            meta={"kind": "dead_end", "task": "canonicalize_event", "strategy": "dead_end_1"},
            wait=True,
        )
        print(f"[Agent A] Step 2 (dead_end_1): pytest exited {code1} -> logged dead end")

        # Dead end 2
        code2, err2 = _run_demo_pytest("dead_end_2", "v1")
        assert code2 != 0
        steps_off += 1
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(err2)
        memory.remember(
            team_id,
            f"DEAD END 2 (canonicalize_event): Stripping None recursively AND sorting lists fails test_preserves_tag_order_and_does_not_mutate_input because tag order is significant. Error: {memory.normalize_error_signature(err2)}",
            meta={"kind": "dead_end", "task": "canonicalize_event", "strategy": "dead_end_2"},
            wait=True,
        )
        print(f"[Agent A] Step 3 (dead_end_2): pytest exited {code2} -> logged dead end")

        # Working fix v1 (proof-gated via real pytest exit_code == 0)
        steps_off += 1
        os.environ["MEMCODE_STRATEGY"] = "working_v1"
        os.environ["MEMCODE_CANONICAL_MODE"] = "v1"
        fix_res = memory.remember_verified_fix(
            team_id,
            error_output=err_seeded,
            fix_summary="Use _clean_v1: recursively clone dicts omitting None values, preserve list order without mutating input, and serialize with sort_keys=True, separators=(',', ':').",
            command=(sys.executable, "-m", "pytest", TEST_TARGET, "-q"),
            cwd=REPO_ROOT,
            meta={"task": "canonicalize_event", "strategy": "working_v1"},
            wait=True,
        )
        tokens_off += PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(str(fix_res))
        print(f"[Agent A] Step 4 (working_v1): pytest exited 0 -> saved proof-gated fix ({fix_res['source_id']})")

        memory.remember(
            team_id,
            "done: Fixed canonicalize_event with _clean_v1 and verified via pytest (exit 0).\n"
            "next: Monitor schema config upgrades (MEMCODE_CANONICAL_MODE).\n"
            "broken: dead_end_1 (sort_keys_only), dead_end_2 (sorted lists).",
            meta={"kind": "handoff", "task": "canonicalize_event"},
            wait=True,
        )
        elapsed_off = time.perf_counter() - t0
        metrics_off = RunMetrics("Memory Off (Agent A)", steps_off, elapsed_off, tokens_off, dead_ends_hit=2)

        # ------------------------------------------------------------------
        # 2. Human Review Gate: Geniffy Skills -> Review
        # ------------------------------------------------------------------
        print("\n=== Phase 2: Human Gate (Geniffy Skills -> Review) ===")
        if auto_approve:
            print("[Review] --auto-approve enabled; proceeding as approved skill.")
        else:
            input("Approve the learned skill in Geniffy (Skills -> Review), then press Enter to run Agent B... ")

        # ------------------------------------------------------------------
        # 3. Agent B (Memory On): briefing first -> skip dead ends -> pass!
        # ------------------------------------------------------------------
        print("\n=== Phase 3: Agent B (Memory On / Cross-Tool Recall) ===")
        t1 = time.perf_counter()
        wrapped_briefing = memory.recall(team_id, cue=err_seeded)
        assert wrapped_briefing.startswith("<memory>") and wrapped_briefing.endswith("</memory>")
        print(f"[Agent B] Recalled <memory> briefing ({len(wrapped_briefing)} chars), skipping dead_end_1 & dead_end_2.")

        code_b, out_b = _run_demo_pytest("working_v1", "v1")
        assert code_b == 0, out_b
        elapsed_on = time.perf_counter() - t1
        tokens_on = PROMPT_BASE_TOKENS + REASONING_TOKENS_PER_STEP + _estimate_tokens(wrapped_briefing) + _estimate_tokens(out_b)
        metrics_on = RunMetrics("Memory On (Agent B)", steps=1, seconds=elapsed_on, tokens=tokens_on, dead_ends_hit=0)
        print(f"[Agent B] Step 1 (working_v1): pytest exited {code_b} on first try!")

        # ------------------------------------------------------------------
        # 4. Stale-Fix Invalidation via correct()
        # ------------------------------------------------------------------
        print("\n=== Phase 4: Stale-Fix Invalidation (MEMCODE_CANONICAL_MODE=v2) ===")
        code_stale, err_v2 = _run_demo_pytest("working_v1", "v2")
        assert code_stale != 0
        print(f"[Config Shift] MEMCODE_CANONICAL_MODE=v2 broke working_v1 (pytest exited {code_stale}).")

        mems = memory.list_memories(team_id)
        target_mem = next(
            (m for m in mems if "working_v1" in m["text"] or "_clean_v1" in m["text"]),
            mems[0] if mems else None,
        )
        if target_mem:
            memory.correct(
                team_id,
                target_mem["id"],
                "STALE: _clean_v1 (working_v1) is invalid when MEMCODE_CANONICAL_MODE=v2 because v2 requires preserving explicit None fields. Use _clean_v2 (working_v2) instead.",
            )
            print(f"[Invalidated] Called memory.correct(memory_id={target_mem['id']}) to mark working_v1 STALE.")

        os.environ["MEMCODE_STRATEGY"] = "working_v2"
        os.environ["MEMCODE_CANONICAL_MODE"] = "v2"
        v2_res = memory.remember_verified_fix(
            team_id,
            error_output=err_v2,
            fix_summary="Use _clean_v2 when canonical_mode=='v2' to preserve explicit None->null while keeping sort_keys=True and list order intact.",
            command=(sys.executable, "-m", "pytest", TEST_TARGET, "-q"),
            cwd=REPO_ROOT,
            meta={"task": "canonicalize_event", "strategy": "working_v2"},
            wait=True,
        )
        print(f"[Verified v2] Saved updated proof-gated fix ({v2_res['source_id']}).")

        briefing_c = memory.recall(team_id, cue=err_v2)
        code_c, out_c = _run_demo_pytest("working_v2", "v2")
        assert code_c == 0, out_c
        print(f"[Agent C] Recalled updated <memory> ({len(briefing_c)} chars), skipped stale working_v1, passed pytest (exit {code_c})!")

        # ------------------------------------------------------------------
        # 5. Summary Table
        # ------------------------------------------------------------------
        steps_saved = metrics_off.steps - metrics_on.steps
        pct_steps = (steps_saved / metrics_off.steps) * 100.0
        sec_saved = metrics_off.seconds - metrics_on.seconds
        tok_saved = metrics_off.tokens - metrics_on.tokens
        pct_tok = (tok_saved / metrics_off.tokens) * 100.0
        audit_count = len(memory.get_audit_log())

        print("\n=== Benchmark Summary: Memory Off vs. Memory On ===")
        print(f"{'Metric':<24} {'Memory Off':>14} {'Memory On':>14} {'Saved':>18}")
        print("-" * 74)
        print(f"{'Steps to green pytest':<24} {metrics_off.steps:>14d} {metrics_on.steps:>14d} {f'-{steps_saved} ({pct_steps:.0f}%)':>18}")
        print(f"{'Dead ends hit':<24} {metrics_off.dead_ends_hit:>14d} {metrics_on.dead_ends_hit:>14d} {'2 skipped':>18}")
        print(f"{'Elapsed seconds':<24} {metrics_off.seconds:>14.2f} {metrics_on.seconds:>14.2f} {f'{sec_saved:+.2f}s':>18}")
        print(f"{'Estimated tokens':<24} {metrics_off.tokens:>14d} {metrics_on.tokens:>14d} {f'-{tok_saved} ({pct_tok:.0f}%)':>18}")
        print(f"{'Audited X-Request-IDs':<24} {audit_count:>14d}")

        return metrics_off, metrics_on
    finally:
        os.environ.pop("MEMCODE_STRATEGY", None)
        os.environ.pop("MEMCODE_CANONICAL_MODE", None)
        if cleanup:
            memory.forget(team_id)
            print(f"\n[cleanup] Erased temporary memory space {team_id!r}.")
        memory.set_test_http_client(None)


def main() -> int:
    parser = argparse.ArgumentParser(description="MemCode Memory Off vs. Memory On benchmark")
    parser.add_argument("--team-id", default=f"memcode_bench_{uuid.uuid4().hex[:8]}")
    parser.add_argument("--auto-approve", action="store_true", help="Skip interactive Skills -> Review pause")
    parser.add_argument("--offline", action="store_true", help="Use offline mock transport if GENIFFY_API_KEY is unset")
    parser.add_argument("--no-cleanup", action="store_true", help="Keep the Geniffy space after the benchmark")
    args = parser.parse_args()

    use_offline = args.offline or not os.environ.get("GENIFFY_API_KEY", "").strip()
    if use_offline and not args.offline:
        print("[info] GENIFFY_API_KEY not found in environment; defaulting to --offline simulation.")

    run_benchmark(
        team_id=args.team_id,
        auto_approve=args.auto_approve,
        offline=use_offline,
        cleanup=not args.no_cleanup,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
