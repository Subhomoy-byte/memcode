# Graph Report - memcode  (2026-12-18)

## Corpus Check
- Corpus is ~15,902 words - fits in a single context window. You may not need a graph.

## Summary
- 236 nodes · 503 edges · 8 communities
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 23 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Memory Core & Geniffy Boundary
- Agent Rules & Dashboard Sections
- PR Guardrail CLI
- Dashboard Data Exporter
- Secret Scrubbing & Test Doubles
- Demo App Canonicalization
- Benchmark & Step 3 Runners
- Dashboard Runtime & Metrics

## God Nodes (most connected - your core abstractions)
1. `MemCode` - 20 edges
2. `scrub_secrets()` - 18 edges
3. `run_benchmark()` - 17 edges
4. `build_dashboard_payload()` - 16 edges
5. `remember()` - 15 edges
6. `canonicalize_event()` - 14 edges
7. `space_for()` - 12 edges
8. `recall()` - 11 edges
9. `run_agent_a()` - 11 edges
10. `normalize_error_signature()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `test_recall_wraps_memory_and_logs_request_id()` --indirect_call--> `_record_response_audit()`  [INFERRED]
  tests/test_memory_guardrails.py → memory.py
- `_verify_no_leaks()` --calls--> `SecretDetectedError`  [EXTRACTED]
  scripts/export_dashboard_data.py → memory.py
- `_build_audit_summary()` --calls--> `get_audit_log()`  [EXTRACTED]
  scripts/export_dashboard_data.py → memory.py
- `run_agent_a()` --calls--> `get_audit_log()`  [EXTRACTED]
  scripts/run_step3_agent_a.py → memory.py
- `test_recall_wraps_memory_and_logs_request_id()` --calls--> `get_audit_log()`  [EXTRACTED]
  tests/test_memory_guardrails.py → memory.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Mandatory Agent Session Protocol (PS-05)** — agent_rules_briefing_first, agent_rules_memory_boundary_rule, agent_rules_secret_scrubbing_rule, agent_rules_proof_gated_fixes, agent_rules_human_review_gate, agent_rules_stale_fix_invalidation, agent_rules_session_handoff [EXTRACTED 1.00]
- **MemCode Core Memory Lifecycle** — readme_dead_end_logging, readme_human_governance, readme_cross_tool_recall, readme_stale_fix_invalidation, readme_memory_py [EXTRACTED 1.00]
- **Dashboard Sanitized Data Pipeline** — dashboard_index_metrics_baseline, dashboard_index_metrics_agent_a, dashboard_index_metrics_memory_on, scripts_export_dashboard_data, dashboard_index_data_json, dashboard_index_relaymemory_ui [INFERRED 0.85]

## Communities (8 total, 0 thin omitted)

### Community 0 - "Memory Core & Geniffy Boundary"
Cohesion: 0.06
Nodes (24): AuditRecord, _build_client(), clear_audit_log(), correct(), _current_git_commit(), forget(), get_audit_log(), list_memories() (+16 more)

### Community 1 - "Agent Rules & Dashboard Sections"
Cohesion: 0.08
Nodes (35): Briefing First Rule, dead_end Memory Kind, Human Review Gate, Respect <memory> Boundaries Rule, Single Memory Module Boundary, Proof-Gated Fixes Rule, Never Leak Secrets Rule, Session Handoff Protocol (done / next / broken) (+27 more)

### Community 2 - "PR Guardrail CLI"
Cohesion: 0.10
Nodes (10): build_recall_cue(), _extract_memory_body(), _load_diff_from_file(), _load_diff_from_git(), main(), parse_diff(), render_markdown_report(), scan_recalled_memory() (+2 more)

### Community 3 - "Dashboard Data Exporter"
Cohesion: 0.14
Nodes (15): _build_audit_summary(), _build_break_even(), build_dashboard_payload(), _build_dead_end_graveyard(), _build_rbac_preview(), _build_roi_summary(), _build_skill_lifecycle(), _coerce_float() (+7 more)

### Community 4 - "Secret Scrubbing & Test Doubles"
Cohesion: 0.09
Nodes (12): _load_dotenv_secret_values(), _looks_like_high_entropy_secret(), scrub_secrets(), _repl_entropy(), SecretDetectedError, set_test_http_client(), shannon_entropy(), test_proof_gating_rejects_unverified_working_fix() (+4 more)

### Community 5 - "Demo App Canonicalization"
Cohesion: 0.20
Nodes (14): load_config(), RuntimeConfig, _canonicalize_buggy(), _canonicalize_dead_end_1(), _canonicalize_dead_end_2(), canonicalize_event(), _canonicalize_working_v1(), _canonicalize_working_v2() (+6 more)

### Community 6 - "Benchmark & Step 3 Runners"
Cohesion: 0.24
Nodes (7): _run_demo_pytest(), _estimate_tokens(), _git_short_head(), main(), record_baseline(), run_agent_a(), _run_demo_pytest()

### Community 7 - "Dashboard Runtime & Metrics"
Cohesion: 0.25
Nodes (9): auditRowsMarkup(), boot(), dashboard/data.json, Delegated UI Event Handlers, metrics/agent_a.json, metrics/baseline.json, metrics/memory_on.json, renderInitial(data) (+1 more)

## Knowledge Gaps
- **9 isolated node(s):** `PS-05 Shared Memory Problem Statement`, `demo-app/tests/test_service.py`, `.env.example`, `docs/slides.pdf`, `Honest Break-Even Section (#break-even)` (+4 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 84 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MemCode` connect `Agent Rules & Dashboard Sections` to `PR Guardrail CLI`, `Secret Scrubbing & Test Doubles`, `Demo App Canonicalization`?**
  _High betweenness centrality (0.241) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `scrub_secrets()` (e.g. with `_repl_entropy()` and `_repl_env()`) actually correct?**
  _`scrub_secrets()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PS-05 Shared Memory Problem Statement`, `demo-app/tests/test_service.py`, `.env.example` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Memory Core & Geniffy Boundary` be split into smaller, more focused modules?**
  _Cohesion score 0.06253652834599649 - nodes in this community are weakly interconnected._
- **Why does `RelayMemory Operational Dashboard (dashboard/index.html)` connect `Agent Rules & Dashboard Sections` to `Dashboard Runtime & Metrics`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Should `Agent Rules & Dashboard Sections` be split into smaller, more focused modules?**
  _Cohesion score 0.08408408408408409 - nodes in this community are weakly interconnected._
- **Why does `scrub_secrets()` connect `Secret Scrubbing & Test Doubles` to `Memory Core & Geniffy Boundary`, `Dashboard Data Exporter`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._