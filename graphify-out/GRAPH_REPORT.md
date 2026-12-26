# Graph Report - memcode  (2026-12-26)

## Corpus Check
- 29 files · ~70,998 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 3, .css 2, .example 1)

## Summary
- 570 nodes · 1515 edges · 21 communities (18 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 76 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d74e1b59`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- space_for
- Agent Rules & Dashboard Sections
- check_pr.py
- Dashboard Data Exporter
- scrub_secrets
- json
- index.py
- ops_maintenance.py
- httpx
- with
- vercel.json
- _looks_like_high_entropy_secret
- memory.py
- remember
- recall
- smoothstep
- app.js
- _report_error
- _enforce_rate_limit

## God Nodes (most connected - your core abstractions)
1. `scrub_secrets()` - 25 edges
2. `remember()` - 21 edges
3. `_record_response_audit()` - 20 edges
4. `run_benchmark()` - 20 edges
5. `MemCode` - 20 edges
6. `clear_audit_log()` - 19 edges
7. `recall()` - 19 edges
8. `_validate_repo()` - 18 edges
9. `check_repo_diff()` - 18 edges
10. `get_audit_log()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `test_validate_repo_prevents_space_collisions()` --calls--> `_validate_repo()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py
- `test_scrub_secrets_preserves_uuids_and_still_blocks_secret_uuid_keys()` --calls--> `scrub_secrets()`  [EXTRACTED]
  tests/test_saas_extensions.py → memory.py
- `test_error_signature_normalization_strips_paths_lines_and_timestamps()` --calls--> `normalize_error_signature()`  [EXTRACTED]
  tests/test_memory_guardrails.py → memory.py
- `test_check_endpoint_calls_real_memory_recall_and_flags_dead_end()` --calls--> `_validate_repo()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py
- `test_connect_repo_lists_repos_and_memories_without_leaking_secrets()` --calls--> `_validate_repo()`  [EXTRACTED]
  tests/test_live_api.py → api/index.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mandatory Agent Session Protocol (PS-05)** — agent_rules_briefing_first, agent_rules_memory_boundary_rule, agent_rules_secret_scrubbing_rule, agent_rules_proof_gated_fixes, agent_rules_human_review_gate, agent_rules_stale_fix_invalidation, agent_rules_session_handoff [EXTRACTED 1.00]
- **MemCode Core Memory Lifecycle** — readme_dead_end_logging, readme_human_governance, readme_cross_tool_recall, readme_stale_fix_invalidation, readme_memory_py [EXTRACTED 1.00]
- **Dashboard Sanitized Data Pipeline** — dashboard_index_metrics_baseline, dashboard_index_metrics_agent_a, dashboard_index_metrics_memory_on, scripts_export_dashboard_data, dashboard_index_data_json, dashboard_index_relaymemory_ui [INFERRED 0.85]

## Communities (21 total, 3 thin omitted)

### Community 0 - "space_for"
Cohesion: 0.22
Nodes (5): _build_client(), forget(), _require_api_key(), space_for(), test_geniffy_smoke_write_wait_briefing_and_forget()

### Community 1 - "Agent Rules & Dashboard Sections"
Cohesion: 0.06
Nodes (44): Briefing First Rule, dead_end Memory Kind, Human Review Gate, Respect <memory> Boundaries Rule, Single Memory Module Boundary, Proof-Gated Fixes Rule, Never Leak Secrets Rule, Session Handoff Protocol (done / next / broken) (+36 more)

### Community 2 - "check_pr.py"
Cohesion: 0.12
Nodes (12): build_recall_cue(), evaluate_incident_gate(), _extract_incident_ancestry(), _extract_memory_body(), _finding_matches_ack(), _load_diff_from_file(), _load_diff_from_git(), main() (+4 more)

### Community 3 - "Dashboard Data Exporter"
Cohesion: 0.11
Nodes (15): _build_audit_summary(), _build_break_even(), build_dashboard_payload(), _build_dead_end_graveyard(), _build_rbac_preview(), _build_roi_summary(), _build_skill_lifecycle(), _coerce_float() (+7 more)

### Community 4 - "scrub_secrets"
Cohesion: 0.19
Nodes (6): scrub_secrets(), test_error_signature_normalization_strips_paths_lines_and_timestamps(), test_proof_gating_rejects_unverified_working_fix(), test_secret_scrubber_blocks_env_local_and_active_env(), test_secret_scrubber_strict_raises(), test_secret_scrubber_strips_keys_bearer_and_dotenv_values()

### Community 5 - "json"
Cohesion: 0.07
Nodes (30): load_config(), RuntimeConfig, _canonicalize_buggy(), _canonicalize_dead_end_1(), _canonicalize_dead_end_2(), canonicalize_event(), _canonicalize_working_v1(), _canonicalize_working_v2() (+22 more)

### Community 6 - "index.py"
Cohesion: 0.06
Nodes (80): add_security_headers(), api_status(), auth_callback(), _auth_configured(), auth_login(), auth_logout(), auth_password_login(), auth_signup() (+72 more)

### Community 7 - "ops_maintenance.py"
Cohesion: 0.13
Nodes (12): find_export_secret_pattern(), SecretDetectedError, _allocate_snapshot_dir(), _assert_clean_json(), _assert_clean_jsonl(), _assert_clean_text(), collect_health_report(), create_snapshot() (+4 more)

### Community 8 - "httpx"
Cohesion: 0.05
Nodes (41): _seal_session(), clear_audit_log(), _close_shared_http_client(), _get_shared_http_client(), _record_request_start(), _record_response_audit(), set_test_http_client(), _set_server_env() (+33 more)

### Community 9 - "with"
Cohesion: 0.10
Nodes (20): jobs, ops-maintenance, name, on, schedule, workflow_dispatch, runs-on, steps (+12 more)

### Community 11 - "_looks_like_high_entropy_secret"
Cohesion: 0.40
Nodes (3): _looks_like_high_entropy_secret(), _repl_entropy(), shannon_entropy()

### Community 12 - "memory.py"
Cohesion: 0.14
Nodes (5): _audit_log_path(), AuditRecord, contains_dotenv_secret(), _load_dotenv_secret_values(), _write_audit_jsonl()

### Community 13 - "remember"
Cohesion: 0.13
Nodes (10): _current_git_commit(), _format_portable_command(), normalize_error_signature(), ProofGateError, remember(), remember_verified_fix(), _runtime_fingerprint(), test_remember_verified_fix_stores_portable_command_string() (+2 more)

### Community 14 - "recall"
Cohesion: 0.14
Nodes (8): _annotate_briefing_audit(), _extract_overlap_tokens(), _filter_briefing_by_overlap(), _overlap_score(), recall(), recall_full(), _split_briefing_items(), wrap_memory_context()

### Community 15 - "smoothstep"
Cohesion: 0.41
Nodes (14): bell(), clamp(), createRainbowGradient(), createScene(), drawHeroPlume(), drawHyperboloid(), drawIrisBurst(), drawLaserBeam() (+6 more)

### Community 16 - "app.js"
Cohesion: 0.27
Nodes (10): bell(), clamp(), lerp(), runScramble(), tick(), setScene(), smoothstep(), tick() (+2 more)

### Community 17 - "_report_error"
Cohesion: 0.18
Nodes (6): correct(), list_skills(), _maybe_init_sentry(), _normalize_labels(), record_skill_session(), _report_error()

### Community 18 - "_enforce_rate_limit"
Cohesion: 0.22
Nodes (5): _configured_rate_limit(), _enforce_rate_limit(), MemoryGuardrailError, RateLimitExceededError, review_skill()

## Knowledge Gaps
- **9 isolated node(s):** `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)`, `Multi-Repo RBAC & Team Tiers Section (#rbac)`, `PS-05 Shared Memory Problem Statement` (+4 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 195 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MemCode` connect `Agent Rules & Dashboard Sections` to `Dashboard Data Exporter`, `scrub_secrets`, `json`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `scrub_secrets()` (e.g. with `_repl_entropy()` and `_repl_env()`) actually correct?**
  _`scrub_secrets()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `demo-app/tests/test_service.py`, `.env.example`, `Honest Break-Even Section (#break-even)` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Agent Rules & Dashboard Sections` be split into smaller, more focused modules?**
  _Cohesion score 0.0647342995169082 - nodes in this community are weakly interconnected._
- **Why does `scrub_secrets()` connect `scrub_secrets` to `Dashboard Data Exporter`, `index.py`, `ops_maintenance.py`, `httpx`, `_looks_like_high_entropy_secret`, `memory.py`, `remember`, `recall`, `_report_error`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `check_pr.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12 - nodes in this community are weakly interconnected._
- **Should `Dashboard Data Exporter` be split into smaller, more focused modules?**
  _Cohesion score 0.1126984126984127 - nodes in this community are weakly interconnected._