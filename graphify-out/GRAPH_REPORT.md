# Graph Report - memcode  (2026-12-26)

## Corpus Check
- 34 files · ~85,091 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 4, .example 1, .ini 1)

## Summary
- 640 nodes · 1751 edges · 30 communities (24 shown, 6 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 92 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `78fb6484`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _enforce_rate_limit
- Agent Rules & Dashboard Sections
- ops_maintenance.py
- Dashboard Data Exporter
- scrub_secrets
- check_pr.py
- index.py
- graphify-update.yml
- test_live_api.py
- with
- vercel.json
- json
- memory.py
- remember
- _serve_dashboard_file
- smoothstep
- app.js
- _report_error
- clear_audit_log
- _record_response_audit
- normalize_error_signature
- _record_request_start
- _filter_briefing_by_overlap
- space_for
- test_production_remote_mcp_tokens_and_jsonrpc_workflow
- _looks_like_high_entropy_secret
- test_connect_repo_lists_repos_and_memories_without_leaking_secrets
- test_skill_review_endpoints_auth_scrub_and_actions
- test_repo_insights_requires_auth_and_tracks_real_per_repo_data

## God Nodes (most connected - your core abstractions)
1. `scrub_secrets()` - 32 edges
2. `_validate_repo()` - 24 edges
3. `check_repo_diff()` - 23 edges
4. `_record_response_audit()` - 23 edges
5. `remember()` - 22 edges
6. `clear_audit_log()` - 22 edges
7. `mcp_endpoint()` - 21 edges
8. `_sb_log_audit()` - 20 edges
9. `run_benchmark()` - 20 edges
10. `recall()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `test_validate_repo_prevents_space_collisions()` --calls--> `_validate_repo()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py
- `fake_lookup()` --calls--> `_hash_agent_token()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py
- `test_connect_repo_lists_repos_and_memories_without_leaking_secrets()` --indirect_call--> `_record_request_start()`  [INFERRED]
  tests/test_live_api.py → memory.py
- `test_connect_repo_lists_repos_and_memories_without_leaking_secrets()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_live_api.py → memory.py
- `test_check_endpoint_calls_real_memory_recall_and_flags_dead_end()` --indirect_call--> `_record_request_start()`  [INFERRED]
  tests/test_live_api.py → memory.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mandatory Agent Session Protocol (PS-05)** — agent_rules_briefing_first, agent_rules_memory_boundary_rule, agent_rules_secret_scrubbing_rule, agent_rules_proof_gated_fixes, agent_rules_human_review_gate, agent_rules_stale_fix_invalidation, agent_rules_session_handoff [EXTRACTED 1.00]
- **MemCode Core Memory Lifecycle** — readme_dead_end_logging, readme_human_governance, readme_cross_tool_recall, readme_stale_fix_invalidation, readme_memory_py [EXTRACTED 1.00]
- **Dashboard Sanitized Data Pipeline** — dashboard_index_metrics_baseline, dashboard_index_metrics_agent_a, dashboard_index_metrics_memory_on, scripts_export_dashboard_data, dashboard_index_data_json, dashboard_index_relaymemory_ui [INFERRED 0.85]

## Communities (30 total, 6 thin omitted)

### Community 0 - "_enforce_rate_limit"
Cohesion: 0.22
Nodes (5): _configured_rate_limit(), _enforce_rate_limit(), MemoryGuardrailError, RateLimitExceededError, record_skill_session()

### Community 1 - "Agent Rules & Dashboard Sections"
Cohesion: 0.06
Nodes (44): Briefing First Rule, dead_end Memory Kind, Human Review Gate, Respect <memory> Boundaries Rule, Single Memory Module Boundary, Proof-Gated Fixes Rule, Never Leak Secrets Rule, Session Handoff Protocol (done / next / broken) (+36 more)

### Community 2 - "ops_maintenance.py"
Cohesion: 0.13
Nodes (12): find_export_secret_pattern(), SecretDetectedError, _allocate_snapshot_dir(), _assert_clean_json(), _assert_clean_jsonl(), _assert_clean_text(), collect_health_report(), create_snapshot() (+4 more)

### Community 3 - "Dashboard Data Exporter"
Cohesion: 0.14
Nodes (15): _build_audit_summary(), _build_break_even(), build_dashboard_payload(), _build_dead_end_graveyard(), _build_rbac_preview(), _build_roi_summary(), _build_skill_lifecycle(), _coerce_float() (+7 more)

### Community 4 - "scrub_secrets"
Cohesion: 0.19
Nodes (5): contains_dotenv_secret(), _load_dotenv_secret_values(), _normalize_labels(), scrub_secrets(), fake_buf_insert()

### Community 5 - "check_pr.py"
Cohesion: 0.06
Nodes (25): build_recall_cue(), evaluate_incident_gate(), _extract_incident_ancestry(), _extract_memory_body(), _finding_matches_ack(), _load_diff_from_file(), _load_diff_from_git(), main() (+17 more)

### Community 6 - "index.py"
Cohesion: 0.06
Nodes (93): add_security_headers(), api_status(), auth_callback(), _auth_configured(), auth_login(), auth_logout(), auth_password_login(), auth_signup() (+85 more)

### Community 7 - "graphify-update.yml"
Cohesion: 0.09
Nodes (21): concurrency, cancel-in-progress, group, jobs, update-graph, name, on, push (+13 more)

### Community 8 - "test_live_api.py"
Cohesion: 0.12
Nodes (14): _seal_session(), _set_server_env(), test_auth_login_and_callback_redirects(), test_check_endpoint_calls_real_memory_recall_and_flags_dead_end(), test_check_endpoint_flags_plain_pasted_code_and_stale_memories(), test_notes_endpoint_blocks_unverified_working_fix(), test_password_signup_login_lockout_and_github_guard(), test_password_signup_rolls_back_user_on_credential_failure() (+6 more)

### Community 9 - "with"
Cohesion: 0.10
Nodes (20): jobs, ops-maintenance, name, on, schedule, workflow_dispatch, runs-on, steps (+12 more)

### Community 11 - "json"
Cohesion: 0.09
Nodes (23): _parse_github_repo_ref(), load_config(), RuntimeConfig, _canonicalize_buggy(), _canonicalize_dead_end_1(), _canonicalize_dead_end_2(), canonicalize_event(), _canonicalize_working_v1() (+15 more)

### Community 12 - "memory.py"
Cohesion: 0.15
Nodes (4): _audit_log_path(), AuditRecord, _close_shared_http_client(), _write_audit_jsonl()

### Community 13 - "remember"
Cohesion: 0.15
Nodes (9): _current_git_commit(), _format_portable_command(), ProofGateError, remember(), remember_verified_fix(), _runtime_fingerprint(), test_remember_verified_fix_stores_portable_command_string(), test_proof_gate_rejects_boolean_false_exit_code() (+1 more)

### Community 14 - "_serve_dashboard_file"
Cohesion: 0.33
Nodes (14): serve_app_js(), serve_dashboard_app(), serve_dashboard_data(), serve_dashboard_docs(), _serve_dashboard_file(), serve_dashboard_index(), serve_dashboard_preview(), serve_docs_css() (+6 more)

### Community 15 - "smoothstep"
Cohesion: 0.41
Nodes (14): bell(), clamp(), createRainbowGradient(), createScene(), drawHeroPlume(), drawHyperboloid(), drawIrisBurst(), drawLaserBeam() (+6 more)

### Community 16 - "app.js"
Cohesion: 0.27
Nodes (10): bell(), clamp(), lerp(), runScramble(), tick(), setScene(), smoothstep(), tick() (+2 more)

### Community 17 - "_report_error"
Cohesion: 0.20
Nodes (5): correct(), list_skills(), _maybe_init_sentry(), _report_error(), review_skill()

### Community 18 - "clear_audit_log"
Cohesion: 0.15
Nodes (10): clear_audit_log(), test_api_check_endpoint_supports_ack_incident(), test_check_pr_exits_0_when_ack_incident_matches_signature_or_commit(), test_check_pr_exits_1_on_matching_dead_end_or_stale_without_ack(), make_client(), test_contains_dotenv_secret_detects_env_value(), test_exporter_computes_roi_and_updates_badge_on_scrub(), handler() (+2 more)

### Community 20 - "_record_response_audit"
Cohesion: 0.17
Nodes (8): _get_shared_http_client(), recall(), _record_response_audit(), set_test_http_client(), test_recall_wraps_memory_and_logs_request_id(), test_rotating_jsonl_audit_latency_and_no_double_error_count(), test_recall_abstains_on_unrelated_cue_and_logs_metadata(), test_recall_respects_max_chars_and_preserves_memory_boundary()

### Community 21 - "normalize_error_signature"
Cohesion: 0.25
Nodes (4): _annotate_briefing_audit(), normalize_error_signature(), recall_full(), test_error_signature_normalization_strips_paths_lines_and_timestamps()

### Community 22 - "_record_request_start"
Cohesion: 0.20
Nodes (3): _record_request_start(), test_import_repo_and_export_memory_formats(), test_memory_buffer_eliminates_indexing_and_invalidation_lag()

### Community 23 - "_filter_briefing_by_overlap"
Cohesion: 0.25
Nodes (4): _extract_overlap_tokens(), _filter_briefing_by_overlap(), _overlap_score(), _split_briefing_items()

### Community 24 - "space_for"
Cohesion: 0.22
Nodes (5): _build_client(), forget(), _require_api_key(), space_for(), test_geniffy_smoke_write_wait_briefing_and_forget()

### Community 26 - "_looks_like_high_entropy_secret"
Cohesion: 0.40
Nodes (3): _looks_like_high_entropy_secret(), _repl_entropy(), shannon_entropy()

## Knowledge Gaps
- **9 isolated node(s):** `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)`, `Multi-Repo RBAC & Team Tiers Section (#rbac)`, `PS-05 Shared Memory Problem Statement` (+4 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 228 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MemCode` connect `Agent Rules & Dashboard Sections` to `check_pr.py`, `json`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `scrub_secrets()` (e.g. with `_repl_entropy()` and `_repl_env()`) actually correct?**
  _`scrub_secrets()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Agent Rules & Dashboard Sections` be split into smaller, more focused modules?**
  _Cohesion score 0.0647342995169082 - nodes in this community are weakly interconnected._
- **Why does `scrub_secrets()` connect `scrub_secrets` to `_enforce_rate_limit`, `ops_maintenance.py`, `Dashboard Data Exporter`, `index.py`, `json`, `memory.py`, `remember`, `_report_error`, `clear_audit_log`, `_record_response_audit`, `normalize_error_signature`, `_looks_like_high_entropy_secret`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Should `ops_maintenance.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12561576354679804 - nodes in this community are weakly interconnected._
- **Should `Dashboard Data Exporter` be split into smaller, more focused modules?**
  _Cohesion score 0.14482758620689656 - nodes in this community are weakly interconnected._