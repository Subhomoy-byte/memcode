# Graph Report - memcode  (2026-12-19)

## Corpus Check
- 21 files · ~19,970 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .example 1)

## Summary
- 326 nodes · 690 edges · 12 communities
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 25 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `405598a8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- scrub_secrets
- Agent Rules & Dashboard Sections
- check_pr.py
- Dashboard Data Exporter
- test_memory_guardrails.py
- Demo App Canonicalization
- Benchmark & Step 3 Runners
- memory.py
- test_rotating_jsonl_audit_and_sla_metrics
- with
- vercel.json
- _looks_like_high_entropy_secret

## God Nodes (most connected - your core abstractions)
1. `scrub_secrets()` - 20 edges
2. `MemCode` - 20 edges
3. `remember()` - 19 edges
4. `run_benchmark()` - 17 edges
5. `build_dashboard_payload()` - 16 edges
6. `test_rotating_jsonl_audit_and_sla_metrics()` - 15 edges
7. `canonicalize_event()` - 14 edges
8. `recall()` - 14 edges
9. `_enforce_rate_limit()` - 12 edges
10. `space_for()` - 12 edges

## Surprising Connections (you probably didn't know these)
- `test_scrub_secrets_preserves_uuids_and_still_blocks_secret_uuid_keys()` --calls--> `scrub_secrets()`  [EXTRACTED]
  tests/test_saas_extensions.py → memory.py
- `test_rate_limiter_enforces_per_space_quota()` --calls--> `_enforce_rate_limit()`  [EXTRACTED]
  tests/test_ops_layer.py → memory.py
- `test_rate_limiter_enforces_per_space_quota()` --calls--> `get_health_summary()`  [EXTRACTED]
  tests/test_ops_layer.py → memory.py
- `test_rotating_jsonl_audit_and_sla_metrics()` --calls--> `get_health_summary()`  [EXTRACTED]
  tests/test_ops_layer.py → memory.py
- `run_benchmark()` --calls--> `get_audit_log()`  [EXTRACTED]
  scripts/compare_runs.py → memory.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mandatory Agent Session Protocol (PS-05)** — agent_rules_briefing_first, agent_rules_memory_boundary_rule, agent_rules_secret_scrubbing_rule, agent_rules_proof_gated_fixes, agent_rules_human_review_gate, agent_rules_stale_fix_invalidation, agent_rules_session_handoff [EXTRACTED 1.00]
- **MemCode Core Memory Lifecycle** — readme_dead_end_logging, readme_human_governance, readme_cross_tool_recall, readme_stale_fix_invalidation, readme_memory_py [EXTRACTED 1.00]
- **Dashboard Sanitized Data Pipeline** — dashboard_index_metrics_baseline, dashboard_index_metrics_agent_a, dashboard_index_metrics_memory_on, scripts_export_dashboard_data, dashboard_index_data_json, dashboard_index_relaymemory_ui [INFERRED 0.85]

## Communities (12 total, 0 thin omitted)

### Community 0 - "scrub_secrets"
Cohesion: 0.06
Nodes (27): _build_client(), correct(), _current_git_commit(), _enforce_rate_limit(), forget(), list_memories(), _load_dotenv_secret_values(), _maybe_init_sentry() (+19 more)

### Community 1 - "Agent Rules & Dashboard Sections"
Cohesion: 0.06
Nodes (44): Briefing First Rule, dead_end Memory Kind, Human Review Gate, Respect <memory> Boundaries Rule, Single Memory Module Boundary, Proof-Gated Fixes Rule, Never Leak Secrets Rule, Session Handoff Protocol (done / next / broken) (+36 more)

### Community 2 - "check_pr.py"
Cohesion: 0.15
Nodes (9): build_recall_cue(), _extract_memory_body(), _load_diff_from_file(), _load_diff_from_git(), main(), parse_diff(), render_markdown_report(), scan_recalled_memory() (+1 more)

### Community 3 - "Dashboard Data Exporter"
Cohesion: 0.10
Nodes (19): contains_dotenv_secret(), find_export_secret_pattern(), SecretDetectedError, _build_audit_summary(), _build_break_even(), build_dashboard_payload(), _build_dead_end_graveyard(), _build_rbac_preview() (+11 more)

### Community 4 - "test_memory_guardrails.py"
Cohesion: 0.16
Nodes (9): test_proof_gating_rejects_unverified_working_fix(), test_secret_scrubber_blocks_env_local_and_active_env(), test_secret_scrubber_strict_raises(), test_secret_scrubber_strips_keys_bearer_and_dotenv_values(), test_contains_dotenv_secret_detects_env_value(), test_exporter_blocks_leaked_key_pattern(), test_exporter_computes_roi_and_updates_badge_on_scrub(), test_proof_gate_rejects_boolean_false_exit_code() (+1 more)

### Community 5 - "Demo App Canonicalization"
Cohesion: 0.20
Nodes (14): load_config(), RuntimeConfig, _canonicalize_buggy(), _canonicalize_dead_end_1(), _canonicalize_dead_end_2(), canonicalize_event(), _canonicalize_working_v1(), _canonicalize_working_v2() (+6 more)

### Community 6 - "Benchmark & Step 3 Runners"
Cohesion: 0.26
Nodes (7): _run_demo_pytest(), _estimate_tokens(), _git_short_head(), main(), record_baseline(), run_agent_a(), _run_demo_pytest()

### Community 7 - "memory.py"
Cohesion: 0.08
Nodes (10): _audit_log_path(), _configured_rate_limit(), get_health_summary(), _write_audit_jsonl(), main(), collect_health_report(), create_snapshot(), main() (+2 more)

### Community 8 - "test_rotating_jsonl_audit_and_sla_metrics"
Cohesion: 0.10
Nodes (11): AuditRecord, clear_audit_log(), _close_shared_http_client(), get_audit_log(), _get_shared_http_client(), _record_response_audit(), reset_observability_state(), set_test_http_client() (+3 more)

### Community 9 - "with"
Cohesion: 0.10
Nodes (20): jobs, ops-maintenance, name, on, schedule, workflow_dispatch, runs-on, steps (+12 more)

### Community 10 - "vercel.json"
Cohesion: 0.33
Nodes (5): buildCommand, framework, installCommand, outputDirectory, $schema

### Community 11 - "_looks_like_high_entropy_secret"
Cohesion: 0.40
Nodes (3): _looks_like_high_entropy_secret(), _repl_entropy(), shannon_entropy()

## Knowledge Gaps
- **9 isolated node(s):** `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)`, `Multi-Repo RBAC & Team Tiers Section (#rbac)`, `PS-05 Shared Memory Problem Statement` (+4 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 129 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MemCode` connect `Agent Rules & Dashboard Sections` to `test_memory_guardrails.py`, `Demo App Canonicalization`, `memory.py`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `scrub_secrets()` (e.g. with `_repl_entropy()` and `_repl_env()`) actually correct?**
  _`scrub_secrets()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `scrub_secrets` be split into smaller, more focused modules?**
  _Cohesion score 0.05605499735589635 - nodes in this community are weakly interconnected._
- **Why does `scrub_secrets()` connect `scrub_secrets` to `Dashboard Data Exporter`, `_looks_like_high_entropy_secret`, `test_memory_guardrails.py`, `memory.py`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Should `Agent Rules & Dashboard Sections` be split into smaller, more focused modules?**
  _Cohesion score 0.0647342995169082 - nodes in this community are weakly interconnected._
- **Should `check_pr.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14736842105263157 - nodes in this community are weakly interconnected._