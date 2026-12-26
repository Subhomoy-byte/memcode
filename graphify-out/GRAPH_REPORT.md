# Graph Report - memcode  (2026-12-26)

## Corpus Check
- 32 files · ~79,501 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .example 1)

## Summary
- 600 nodes · 1564 edges · 21 communities (19 shown, 2 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 79 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0cd3a666`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- space_for
- Agent Rules & Dashboard Sections
- ops_maintenance.py
- Dashboard Data Exporter
- scrub_secrets
- check_pr.py
- index.py
- graphify-update.yml
- httpx
- with
- vercel.json
- json
- memory.py
- remember
- smoothstep
- app.js
- _enforce_rate_limit
- test_saas_extensions.py
- contains_dotenv_secret
- recall

## God Nodes (most connected - your core abstractions)
1. `scrub_secrets()` - 27 edges
2. `remember()` - 21 edges
3. `_record_response_audit()` - 21 edges
4. `check_repo_diff()` - 20 edges
5. `clear_audit_log()` - 20 edges
6. `run_benchmark()` - 20 edges
7. `_validate_repo()` - 19 edges
8. `recall()` - 19 edges
9. `set_test_http_client()` - 18 edges
10. `get_audit_log()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `test_validate_repo_prevents_space_collisions()` --calls--> `_validate_repo()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py
- `test_connect_repo_lists_repos_and_memories_without_leaking_secrets()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_live_api.py → memory.py
- `test_check_endpoint_calls_real_memory_recall_and_flags_dead_end()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_live_api.py → memory.py
- `test_import_repo_and_export_memory_formats()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_live_api.py → memory.py
- `test_skill_review_endpoints_auth_scrub_and_actions()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_live_api.py → memory.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mandatory Agent Session Protocol (PS-05)** — agent_rules_briefing_first, agent_rules_memory_boundary_rule, agent_rules_secret_scrubbing_rule, agent_rules_proof_gated_fixes, agent_rules_human_review_gate, agent_rules_stale_fix_invalidation, agent_rules_session_handoff [EXTRACTED 1.00]
- **MemCode Core Memory Lifecycle** — readme_dead_end_logging, readme_human_governance, readme_cross_tool_recall, readme_stale_fix_invalidation, readme_memory_py [EXTRACTED 1.00]
- **Dashboard Sanitized Data Pipeline** — dashboard_index_metrics_baseline, dashboard_index_metrics_agent_a, dashboard_index_metrics_memory_on, scripts_export_dashboard_data, dashboard_index_data_json, dashboard_index_relaymemory_ui [INFERRED 0.85]

## Communities (21 total, 2 thin omitted)

### Community 0 - "space_for"
Cohesion: 0.12
Nodes (8): _build_client(), forget(), _get_shared_http_client(), MemoryGuardrailError, RateLimitExceededError, _require_api_key(), space_for(), test_geniffy_smoke_write_wait_briefing_and_forget()

### Community 1 - "Agent Rules & Dashboard Sections"
Cohesion: 0.07
Nodes (43): Briefing First Rule, dead_end Memory Kind, Human Review Gate, Respect <memory> Boundaries Rule, Single Memory Module Boundary, Proof-Gated Fixes Rule, Never Leak Secrets Rule, Session Handoff Protocol (done / next / broken) (+35 more)

### Community 2 - "ops_maintenance.py"
Cohesion: 0.13
Nodes (12): find_export_secret_pattern(), SecretDetectedError, _allocate_snapshot_dir(), _assert_clean_json(), _assert_clean_jsonl(), _assert_clean_text(), collect_health_report(), create_snapshot() (+4 more)

### Community 3 - "Dashboard Data Exporter"
Cohesion: 0.14
Nodes (15): _build_audit_summary(), _build_break_even(), build_dashboard_payload(), _build_dead_end_graveyard(), _build_rbac_preview(), _build_roi_summary(), _build_skill_lifecycle(), _coerce_float() (+7 more)

### Community 4 - "scrub_secrets"
Cohesion: 0.21
Nodes (5): scrub_secrets(), test_proof_gating_rejects_unverified_working_fix(), test_secret_scrubber_blocks_env_local_and_active_env(), test_secret_scrubber_strict_raises(), test_secret_scrubber_strips_keys_bearer_and_dotenv_values()

### Community 5 - "check_pr.py"
Cohesion: 0.05
Nodes (27): Space Isolation & Erasure (space_for / forget), build_recall_cue(), evaluate_incident_gate(), _extract_incident_ancestry(), _extract_memory_body(), _finding_matches_ack(), _load_diff_from_file(), _load_diff_from_git() (+19 more)

### Community 6 - "index.py"
Cohesion: 0.06
Nodes (83): add_security_headers(), api_status(), auth_callback(), _auth_configured(), auth_login(), auth_logout(), auth_password_login(), auth_signup() (+75 more)

### Community 7 - "graphify-update.yml"
Cohesion: 0.09
Nodes (21): concurrency, cancel-in-progress, group, jobs, update-graph, name, on, push (+13 more)

### Community 8 - "httpx"
Cohesion: 0.07
Nodes (24): _seal_session(), clear_audit_log(), _close_shared_http_client(), _record_request_start(), set_test_http_client(), _set_server_env(), test_auth_login_and_callback_redirects(), test_check_endpoint_calls_real_memory_recall_and_flags_dead_end() (+16 more)

### Community 9 - "with"
Cohesion: 0.10
Nodes (20): jobs, ops-maintenance, name, on, schedule, workflow_dispatch, runs-on, steps (+12 more)

### Community 11 - "json"
Cohesion: 0.20
Nodes (14): load_config(), RuntimeConfig, _canonicalize_buggy(), _canonicalize_dead_end_1(), _canonicalize_dead_end_2(), canonicalize_event(), _canonicalize_working_v1(), _canonicalize_working_v2() (+6 more)

### Community 12 - "memory.py"
Cohesion: 0.11
Nodes (8): _extract_overlap_tokens(), _filter_briefing_by_overlap(), _looks_like_high_entropy_secret(), _maybe_init_sentry(), _overlap_score(), _repl_entropy(), shannon_entropy(), _split_briefing_items()

### Community 13 - "remember"
Cohesion: 0.15
Nodes (9): _current_git_commit(), _format_portable_command(), ProofGateError, remember(), remember_verified_fix(), _runtime_fingerprint(), test_remember_verified_fix_stores_portable_command_string(), test_proof_gate_rejects_boolean_false_exit_code() (+1 more)

### Community 15 - "smoothstep"
Cohesion: 0.41
Nodes (14): bell(), clamp(), createRainbowGradient(), createScene(), drawHeroPlume(), drawHyperboloid(), drawIrisBurst(), drawLaserBeam() (+6 more)

### Community 16 - "app.js"
Cohesion: 0.27
Nodes (10): bell(), clamp(), lerp(), runScramble(), tick(), setScene(), smoothstep(), tick() (+2 more)

### Community 17 - "_enforce_rate_limit"
Cohesion: 0.13
Nodes (11): _configured_rate_limit(), correct(), _enforce_rate_limit(), get_health_summary(), list_skills(), _normalize_labels(), record_skill_session(), _report_error() (+3 more)

### Community 18 - "test_saas_extensions.py"
Cohesion: 0.13
Nodes (11): _record_response_audit(), test_api_check_endpoint_supports_ack_incident(), test_check_pr_exits_0_when_ack_incident_matches_signature_or_commit(), make_client(), test_contains_dotenv_secret_detects_env_value(), test_exporter_computes_roi_and_updates_badge_on_scrub(), test_recall_abstains_on_unrelated_cue_and_logs_metadata(), handler() (+3 more)

### Community 20 - "contains_dotenv_secret"
Cohesion: 0.22
Nodes (5): _audit_log_path(), AuditRecord, contains_dotenv_secret(), _load_dotenv_secret_values(), _write_audit_jsonl()

### Community 21 - "recall"
Cohesion: 0.16
Nodes (7): _annotate_briefing_audit(), normalize_error_signature(), recall(), recall_full(), wrap_memory_context(), test_error_signature_normalization_strips_paths_lines_and_timestamps(), test_recall_wraps_memory_and_logs_request_id()

## Knowledge Gaps
- **9 isolated node(s):** `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)`, `Multi-Repo RBAC & Team Tiers Section (#rbac)`, `PS-05 Shared Memory Problem Statement` (+4 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 216 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MemCode` connect `Agent Rules & Dashboard Sections` to `scrub_secrets`, `check_pr.py`, `json`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `scrub_secrets()` (e.g. with `_repl_entropy()` and `_repl_env()`) actually correct?**
  _`scrub_secrets()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `space_for` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Why does `scrub_secrets()` connect `scrub_secrets` to `ops_maintenance.py`, `Dashboard Data Exporter`, `index.py`, `memory.py`, `remember`, `_enforce_rate_limit`, `test_saas_extensions.py`, `contains_dotenv_secret`, `recall`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `Agent Rules & Dashboard Sections` be split into smaller, more focused modules?**
  _Cohesion score 0.06666666666666667 - nodes in this community are weakly interconnected._
- **Should `ops_maintenance.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12561576354679804 - nodes in this community are weakly interconnected._