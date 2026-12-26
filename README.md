<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">MEMcode</h1>

<p align="center">Cross-tool shared memory for coding agents — zero-key Remote MCP, zero-lag write-through buffer, proof-gated fixes, abstention gate, live Skill Review, auto-detected notes, stale-fix invalidation, incident-ancestry PR guardrails, and a live per-repo observability dashboard powered by Geniffy.</p>

<p align="center">
  <a href="https://memcode-omega.vercel.app/"><img src="https://img.shields.io/badge/Live%20Dashboard-memcode--omega.vercel.app-1d3550?style=flat-square" alt="Live Dashboard" /></a>
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--05-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
  <img src="https://img.shields.io/badge/Tests-49%20passed%20%7C%201%20skipped-14533c?style=flat-square" alt="Tests" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#architecture--visual-workflow">Workflow</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#recorded-benchmark-results">Metrics</a> ·
  <a href="#security--anti-hallucination">Guardrails</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#free-tier-ops--observability">Ops</a>
</p>

---

## Demo

| | |
| --- | --- |
| Live Dashboard (Vercel) | **<https://memcode-omega.vercel.app/>** *(landing + authenticated FastAPI/Supabase workspace, zero browser API keys)* |
| Remote MCP Endpoint | **`POST https://memcode-omega.vercel.app/api/mcp`** *(zero client API keys · revocable per-repo Bearer tokens)* |
| Video (3 minutes) | Pending upload |
| Live app / CLI | [scripts/compare_runs.py](scripts/compare_runs.py) · [scripts/check_pr.py](scripts/check_pr.py) |
| Slides (PDF) | Pending upload |
| Knowledge Graph | [graphify-out/graph.html](graphify-out/graph.html) · [GRAPH_REPORT.md](graphify-out/GRAPH_REPORT.md) |
| Problem statement | PS-05 · Shared Memory for Coding Agents ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

---

## The problem

Coding agents start every session with amnesia. When Agent A hits a bug in one tool (Cursor, Claude Code, Antigravity, Copilot, or a CLI script), tries two dead-end fixes, and finally discovers the real fix, Agent B in another tool repeats the exact same failed experiments — or worse, reuses an outdated fix after a config or dependency change.

## What we built

**MEMcode** gives coding agents across tools a shared, verified engineering memory backed by **Geniffy**, plus B2B SaaS prototype extensions running on a **free-tier stack**:

1. **Dead-End Logging & Proof-Gated Fixes:** Agent A logs failed attempts and may only save a `"working_fix"` once verification (`python -m pytest -q`) exits integer `0` (attaching normalized error signature, portable command string, `runtime_fingerprint`, `trust_level`, and git commit hash).
2. **Recall Abstention Gate & Prompt-Injection Boundary:** `memory.recall()` drops low-relevance items below `min_overlap` (returning `""` and logging `abstained=True` when nothing matches), and wraps recalled notes in `<memory>...</memory>` as untrusted historical data.
3. **Human Governance & Live Skill Review Queue:** Learned skills and synced repo memories appear in the live **Skill Review Queue** with Approve/Reject/Mark Stale actions backed by Geniffy `skills.restore()` / `skills.retire()` and `session().save()`.
4. **Cross-Tool Recall, Handoff & Zero-Key Remote MCP (`POST /api/mcp`):** Fresh agents connect in one click via **Connect Coding Agents** (Cursor, Claude Code CLI, Antigravity, VS Code) using revocable per-repo Bearer tokens (`mc_tok_...`, SHA-256 hashed in Supabase `agent_tokens`) — **zero `GENIFFY_API_KEY`, zero LLM keys, and zero Python install on client machines**. Exposes 4 aligned JSON-RPC 2.0 tools: `memcode_recall`, `memcode_log_dead_end`, `memcode_save_verified_fix`, and `memcode_handoff`.
5. **Zero-Lag Write-Through Buffer (`public.memory_buffer`) & Stale-Fix Invalidation:** Every write and `memory.correct()` invalidation writes through a secret-scrubbed, RLS-locked Supabase buffer (`15m` TTL for fresh writes, `7d` TTL for `STALE:` pins) while Geniffy runs long-term semantic distillation asynchronously (`wait=False`). Immediately verified **`1.02s`** write→recall on live production (no `15–45s` indexing wait), preserves literal `STALE:` markers across Geniffy paraphrasing, and hides freshly invalidated memory IDs instantly.
6. **Live SaaS Dashboard ([memcode-omega.vercel.app](https://memcode-omega.vercel.app/)):** FastAPI + Supabase RLS backend with GitHub OAuth & password auth (zero browser API keys). Features a **Live Workspace** (check plain code or unified diffs, auto-detected note suggestions via `POST /suggest-note` in a side pop-up with Accept/Edit/Decline + manual Save a Note, revocable Remote MCP tokens in Connect Coding Agents), live per-repo **Agent Insights**, live per-repo **Time & Cost Saved** ROI, **Skill Review Queue**, and a grounded **Warning Pop-Up Tab**.
7. **Incident-Ancestry PR & CI Guardrail ([scripts/check_pr.py](scripts/check_pr.py)):** Checks a git diff, patch file, or plain code snippet against live `memory.recall()` (and direct saved memories in the API), flags matching `[DEAD END]`, `STALE:`, or `[VERIFIED FIX]` entries with originating commit/signature ancestry, and supports `--ack-incident <id>` (`exit 0` clean/acknowledged / `exit 1` warning / `exit 2` error).
8. **Free-Tier Ops, Rate Limiting, Backups & Auto-Updated Graph:** Per-space sliding-window rate limiter, request-hook latency + bounded SLA counters, rotating metadata-only JSONL audit log (`1 MB × 3`), opt-in free Sentry DSN support, secret-scanned backup snapshots with 30-day retention, daily ops workflow, and automatic Graphify updates via local git hooks + GitHub Actions.

---

## Architecture & visual workflow

### System architecture

```mermaid
flowchart LR
  A["Coding Agents (Cursor / Claude / Antigravity / VS Code)"] --> MCP["POST /api/mcp (Remote MCP · Bearer mc_tok_...)"]
  MCP --> API["api/index.py (FastAPI + OAuth + Supabase RLS)"]
  CI["PR Guardrail CLI (scripts/check_pr.py)"] --> M["memory.py (Single Geniffy Boundary)"]
  APP["demo-app/ (pytest proof runner)"] --> M
  API --> M
  API --> CI

  subgraph G["Guardrails Inside memory.py"]
    direction TB
    G1["Env-only GENIFFY_API_KEY"]
    G2["Regex + Shannon Entropy + .env + mc_tok_ Scrubber"]
    G3["Strict int exit_code == 0 Proof-Gate + trust_level"]
    G4["Abstention Gate + Rate Limiter + Latency Hooks"]
    G1 --> G2 --> G3 --> G4
  end

  M --> G1
  G4 --> S["Geniffy Space (per-repo / team)"]
  M --> LOG["logs/relaymemory_audit.jsonl (rotating, metadata-only)"]
  M --> MET["metrics/ (baseline.json, agent_a.json, memory_on.json)"]
  API --> SB["Supabase (users, repos, sessions, audit, agent_tokens, memory_buffer)"]

  MET --> EXP["scripts/export_dashboard_data.py"]
  LOG --> OPS["scripts/ops_maintenance.py (Daily GitHub Action)"]
  MET --> OPS
  EXP --> DATA["dashboard/data.json (secret-scanned)"]
  DATA --> UI["dashboard/app.html (memcode-omega.vercel.app)"]
  API --> UI
  OPS --> BKP["Sanitized Backups (30-day artifact)"]
```

### Multi-session & stale-fix invalidation workflow

```mermaid
sequenceDiagram
  autonumber
  participant A as Agent A (Cold Start)
  participant M as memory.py
  participant G as Geniffy Space
  participant H as Human Reviewer
  participant B as Agent B (Memory On)
  participant C as Agent C (Config Shift v2)

  A->>M: recall(cue)
  M->>G: POST /v1/briefing (normalized, scrubbed)
  G-->>A: Empty memory notes
  A->>A: dead_end_1 and dead_end_2 fail (pytest exit 1)
  A->>M: remember(dead_end_1, dead_end_2)
  A->>M: remember_verified_fix(working_v1, pytest exit 0)
  M->>G: POST /v1/memories and sources.wait()
  A->>M: remember(handoff: done / next / broken)

  H->>G: Approve skill (Skills / Review)

  B->>M: recall(cue)
  M-->>B: Wrapped memory notes (dead ends + working_v1)
  B->>B: Skips dead ends, pytest passes on step 1

  Note over C,G: MEMCODE_CANONICAL_MODE=v2 breaks working_v1
  C->>M: correct(memory_id, STALE working_v1 invalid on v2)
  M->>G: Mark working_v1 invalidated
  C->>M: remember_verified_fix(working_v2, pytest exit 0)
```

### Skill lifecycle & governance

```mermaid
stateDiagram-v2
  [*] --> Proposed: Agent A logs attempt
  Proposed --> PendingReview: Human approval gate
  PendingReview --> Verified: pytest exits int 0 with commit hash
  Verified --> Active: Served inside memory tags
  Active --> Invalidated: Config drift triggers correct call
  Invalidated --> Proposed: Replacement fix verified
```

---

## How Geniffy is used

All Geniffy SDK imports and calls are isolated inside a single module: **[memory.py](memory.py)** (verified `0` direct `geniffy` imports outside `memory.py`).

| Step | What happens | Code |
| --- | --- | --- |
| Save | Logs dead ends, proof-gated fixes (`exit_code == 0`, portable `python -m pytest -q` command, `trust_level="verified_ci"`, `runtime_fingerprint`), and `done / next / broken` handoffs via `memories.add()` + `sources.wait()`, and syncs verified transcripts via `session().save()` | [memory.py](memory.py) |
| Return | Fresh Agent B (and Agent C after config shift) follows [AGENT_RULES.md](AGENT_RULES.md) in a new session | [AGENT_RULES.md](AGENT_RULES.md) |
| Retrieve | Normalizes error signature, scrubs secrets, calls `briefing(cue=...)` / `briefing_full()`, filters low-overlap noise (`min_overlap`), and wraps output in `<memory>...</memory>` | [memory.py](memory.py) |
| Review | Lists active/retired skills and synced memories via `skills.list()` / `skills.retired()` and approves/rejects via `skills.restore()` / `skills.retire()` | [api/index.py](api/index.py) |
| Continue | Skips dead ends & invalidated fixes (`correct()`), cutting repeated test-fail loops | [scripts/compare_runs.py](scripts/compare_runs.py) |
| Guard CI | Scans PR git diffs, patches, or plain code snippets against live `memory.recall()` for `[DEAD END]`, `STALE:`, or `[VERIFIED FIX]` overlaps with `--ack-incident` support | [scripts/check_pr.py](scripts/check_pr.py) |

- **Spaces:** Isolated per team/repo via `space_for(team_id)` (`client.space(team_id)`).
- **Cleanup:** Supports full space erasure via `forget(team_id)` (`client.forget_space(team_id)`), verified in [tests/test_geniffy_smoke.py](tests/test_geniffy_smoke.py).

---

## Recorded benchmark results

All figures below come **directly** from [metrics/baseline.json](metrics/baseline.json), [metrics/agent_a.json](metrics/agent_a.json) (space `team_relaymemory`, commit `4d1ce1b`), and [metrics/memory_on.json](metrics/memory_on.json) (space `memcode_bench_f5d144f1`, commit `abdc0ec`), aggregated in [dashboard/data.json](dashboard/data.json).

### Memory Off baseline (`metrics/baseline.json`)

| Step | Strategy | Exit Code | Estimated Tokens | Visual Weight |
| --- | --- | :---: | ---: | --- |
| 1 | `seeded_bug` | `1` | `1,562` | `████████████████` |
| 2 | `dead_end_1` *(sort_keys only)* | `1` | `1,397` | `██████████████░░` |
| 3 | `dead_end_2` *(sorted lists)* | `1` | `1,396` | `██████████████░░` |
| 4 | `working_v1` *(verified fix)* | `0` | `1,155` | `████████████░░░░` |
| **Total** | **Memory Off baseline (`9.674s`)** | — | **`5,510`** | **`4` steps · `2` dead ends** |

### Memory Off vs. Memory On (`metrics/memory_on.json` & `dashboard/data.json`)

| Metric | Memory Off | Memory On | Saved |
| --- | ---: | ---: | ---: |
| Steps taken | `4` | `1` | **`-3` (`75.0%`)** |
| Dead ends hit | `2` | `0` | **`2` skipped** |
| Elapsed time | `9.674s` | `2.667s` | **`7.007s`** |
| Estimated tokens | `5,510` | `1,830` | **`-3,680` (`66.8%`)** |
| Estimated cost *(`$3.00 / 1M`)* | `$0.01653` | `$0.00549` | **`$0.01104`** |

- **Timing transparency:** The `2.667s` Memory-On figure is Agent B's recall + test execution. Inside `metrics/memory_on.json`, `baseline_in_run.elapsed_seconds` is `105.09s` because it includes live Geniffy `sources.wait()` write-indexing polls (`~17–30s` each) alongside the test steps; the `7.007s` delta compares Agent B against the standalone `9.674s` baseline in `metrics/baseline.json`.
- **Approval mode:** The recorded benchmark ran with `--auto-approve` and verified stale-fix invalidation on `memory_id=54054` after toggling `MEMCODE_CANONICAL_MODE=v2` (Agent C skipped stale `working_v1` and passed `working_v2` with exit `0`).
- **Captured provenance:** `10` live Geniffy `X-Request-ID` audit entries in [metrics/agent_a.json](metrics/agent_a.json) and `16` in [metrics/memory_on.json](metrics/memory_on.json).
- **Honest Break-Even:** Memory lookup adds ~`1–2s` and ~`600–1,000` context tokens. Trivial 1-line typo fixes are a **net loss**; multi-step debugging with ≥1 dead end or schema gotcha is a **net win**.
- **Live Remote MCP verification (`https://memcode-omega.vercel.app/api/mcp`):** Verified end-to-end across cold-start abstention, secret-scrubbed dead ends (`openai_or_anthropic_key` redacted both in recall and at rest in Postgres), strict proof-gate rejection (`exit_code=1` & `exit_code=False`), verified fix (`exit_code=0`), handoff, **`1.02s` zero-wait immediate `memcode_recall`** (returning `<memory>` with `[DEAD END]`, `VERIFIED WORKING FIX`, and handoff before Geniffy finished indexing), async `memory.correct()` invalidation, Supabase `audit_events` logging with Geniffy `X-Request-ID`s, and instant `401` token revocation. *(Note: Geniffy's internal skill extraction from `session().save()` runs asynchronously on Geniffy's backend and is not forced synchronously by MEMcode.)*
- **Live per-repo telemetry:** When signed in, **Agent Insights** and **Time & Cost Saved** switch automatically to real-time data from `GET /api/repos/{owner}/{repo}/insights` (honestly showing `AWAITING` for unmeasured savings on brand-new repos).

---

## Security & anti-hallucination

- **Strict key isolation:** `GENIFFY_API_KEY` is read solely from process environment variables in [memory.py](memory.py); `.env` / `.env.*` are gitignored and never uploaded to Vercel (see [.vercelignore](.vercelignore)).
- **Pre-write secret scrubber:** Regex + Shannon-entropy + mtime-cached `.env` blocklist strips API keys, `Bearer` tokens, `mc_tok_...` Remote MCP tokens, and secret assignments before any `memories.add()`, `memories.correct()`, or `memory_buffer` write, while preserving safe standalone UUIDs and `X-Request-ID=<uuid>`.
- **Strict proof-gating:** `remember()` enforces `type(exit_code) is int and exit_code == 0` (rejecting `False`), non-empty portable `command`, and `error_signature` before saving any `working_fix`.
- **Prompt-injection boundary:** All recalled briefings are wrapped in `<memory>...</memory>` as untrusted historical notes, never executable instructions.
- **Grounded dashboard warnings:** The live dashboard ([memcode-omega.vercel.app](https://memcode-omega.vercel.app/)) includes a bottom-right **Warning Pop-Up Tab** that triggers only on real runtime signals (fetch/schema errors, missing artifacts, HTTP `>= 400`, inactive scrubber, redacted export findings, JS runtime errors, clipboard denial) and never writes unverified entries back to Geniffy.
- **Secret-scanned exports & backups:** Both [scripts/export_dashboard_data.py](scripts/export_dashboard_data.py) and [scripts/ops_maintenance.py](scripts/ops_maintenance.py) run `memory.find_export_secret_pattern()` and `memory.contains_dotenv_secret()` — and `ops_maintenance.py` also parses and scans every decoded JSON/JSONL key and string value (CWE-200), failing closed on parse errors.
- **Full auditability:** Every Geniffy HTTP response records `X-Request-ID`, status code, space, and monotonic `latency_ms` via `httpx` request/response hooks.

---

## Run it locally

### 1. Setup

```bash
pip install -r requirements.txt
cp .env.example .env    # add GENIFFY_API_KEY (keep .env local)
```

### 2. Run the test suite

```bash
# Offline unit, demo-app, SaaS extension, live API, Remote MCP, buffer & ops tests (49 passed, 1 skipped without GENIFFY_API_KEY)
python -m pytest -v

# Live Geniffy smoke test: write -> sources.wait() -> recall() -> forget()
python -m pytest tests/test_geniffy_smoke.py -v
```

### 3. Run the Memory Off vs. Memory On benchmark

```bash
# Live Geniffy benchmark (Agent A -> Human Review -> Agent B -> v2 correct() invalidation)
python scripts/compare_runs.py --auto-approve

# Step 3 runner (records metrics/baseline.json and metrics/agent_a.json)
python scripts/run_step3_agent_a.py
```

### 4. Export & open the read-only dashboard

```bash
# Generate sanitized dashboard/data.json (add --live to check Geniffy STALE: markers)
python scripts/export_dashboard_data.py

# Serve locally on http://localhost:8000 (or open https://memcode-omega.vercel.app/)
python -m http.server 8000 -d dashboard
```

### 5. Run the PR & CI guardrail CLI

```bash
# Requires GENIFFY_API_KEY in environment (no mock fallback)
python scripts/check_pr.py --diff HEAD~1..HEAD
python scripts/check_pr.py --file sample_diff.patch
python scripts/check_pr.py --diff HEAD~1..HEAD --ack-incident <commit_or_sig>
```

| Exit Code | Meaning |
| :---: | --- |
| `0` | Clean — no matching `[DEAD END]` or `[INVALIDATED]` pattern |
| `1` | Warning — diff overlaps a known `[DEAD END]` or `[INVALIDATED]` memory |
| `2` | Error — missing diff, missing `GENIFFY_API_KEY`, or API failure |

---

## Free-tier ops & observability

All operational guardrails run on Python stdlib + GitHub Actions free tier with **zero mandatory extra dependencies**:

```bash
# Create an exclusive, secret-scanned backup snapshot, prune >30d files, and check persisted SLA health
python scripts/ops_maintenance.py --snapshot --prune --retain-days 30 --health
```

- **Scheduled ops workflow:** [.github/workflows/ops-backup.yml](.github/workflows/ops-backup.yml) runs daily (`02:00 UTC`) and uploads sanitized backups as 30-day GitHub Artifacts.
- **Auto-updated knowledge graph:** [.github/workflows/graphify-update.yml](.github/workflows/graphify-update.yml) runs `graphify update .` (AST only, no LLM key needed) on pushes to `main` and commits updated `graphify-out/` artifacts with `[skip ci]`. Local `graphify hook install` hooks (`post-commit`, `post-checkout`, `post-merge`, `post-rewrite`) and the `graph.json` merge driver ([.gitattributes](.gitattributes)) keep the graph fresh locally too.
- **Optional env vars:**
  - `RELAYMEMORY_RATE_LIMIT_PER_MIN` — per-space sliding-window cap (default `60`, `0` disables).
  - `RELAYMEMORY_AUDIT_LOG_PATH` — rotating JSONL path (default `logs/relaymemory_audit.jsonl`, `1 MB × 3` backups).
  - `SENTRY_DSN` — optional free Sentry Developer DSN (requires `pip install sentry-sdk`; `send_default_pii=False`, scrubbed messages only).

---

## Project structure

```text
memcode/
├── README.md
├── .env.example                      # Env variable template (no secrets)
├── .gitignore                        # Ignores .env*, caches, logs/, backups/, local graph state
├── .vercelignore                     # Keeps Python runtime files off Vercel static deploy
├── vercel.json                       # Serves dashboard/ as a static site (framework: null)
├── requirements.txt                  # geniffy, pytest, httpx
├── AGENT_RULES.md                    # Mandatory session protocol & handoff template
├── memory.py                         # ONLY file importing Geniffy + all guardrails & observability
├── .github/workflows/
│   ├── ops-backup.yml                # Daily free-tier test, backup, prune & health workflow
│   └── graphify-update.yml           # Auto-updates Graphify knowledge graph on push to main
├── .gitattributes                    # Registers Graphify merge driver for graph.json
├── api/
│   └── index.py                      # FastAPI backend (auth, /api/mcp, /tokens, /insights, /skills, /check, /suggest-note, /notes, /export)
├── supabase/migrations/              # RLS-locked Postgres schema (001 init, 002 password auth, 003 agent_tokens, 004 memory_buffer)
├── pytest.ini                        # Filters upstream Starlette BlockingPortal deprecation noise
├── dashboard/
│   ├── index.html                    # Scroll-choreographed landing page & pricing
│   ├── app.html                      # Authenticated dashboard, live insights, ROI, skill review & workspace
│   ├── docs.html                     # Documentation site
│   ├── styles.css / app.js / scene.js / docs.css / docs.js
│   └── data.json                     # Secret-scanned benchmark snapshot
├── demo-app/
│   ├── config.py                     # CANONICAL_MODE (v1 -> v2) & MEMCODE_STRATEGY config
│   ├── service.py                    # Seeded bug + 2 dead ends + working_v1 / working_v2 fixes
│   └── tests/
│       ├── conftest.py
│       └── test_app.py               # Deterministic pytest suite
├── graphify-out/                     # Auto-updated knowledge graph (642 nodes · 1,767 edges · 29 communities)
│   ├── graph.html                    # Interactive visualization
│   ├── graph.json                    # GraphRAG-ready graph data
│   └── GRAPH_REPORT.md               # Audit report, god nodes & communities
├── metrics/
│   ├── baseline.json                 # Real Memory-Off baseline (4 steps, 5,510 est. tokens)
│   ├── agent_a.json                  # Real Agent A sources & 10 X-Request-ID audit entries
│   └── memory_on.json                # Real Agent B/C Memory-On run & v2 invalidation (16 X-Request-IDs)
├── scripts/
│   ├── compare_runs.py               # Memory Off vs. Memory On benchmark + stale-fix demo
│   ├── run_step3_agent_a.py          # Records baseline.json & executes Agent A session
│   ├── export_dashboard_data.py      # Builds sanitized dashboard/data.json
│   ├── check_pr.py                   # Incident-ancestry PR/CI guardrail CLI (memory.recall() only)
│   └── ops_maintenance.py            # Sanitized snapshots, retention pruning & persisted health CLI
└── tests/
    ├── test_memory_guardrails.py     # Secret scrubbing, normalization, proof-gate & abstention tests
    ├── test_saas_extensions.py       # Exporter, PR guardrail, incident-gate, UUID & bool proof tests
    ├── test_live_api.py              # FastAPI auth, RLS, /insights, /skills, /check & UI schema tests
    ├── test_ops_layer.py             # Rate limiter, latency, JSON-escaped leak & health tests
    └── test_geniffy_smoke.py         # Live Geniffy add -> wait -> briefing -> forget test
```

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Core & Tests | Python 3.11 + `pytest` |
| HTTP, Latency & Audit | `httpx` (`request`/`response` hooks + rotating JSONL) |
| Memory | Geniffy Python SDK (`geniffy`) |
| Backend & Auth | FastAPI ([api/index.py](api/index.py)), Fernet encrypted cookies, GitHub OAuth + scrypt password auth |
| Remote MCP | Stateless Streamable HTTP JSON-RPC 2.0 (`POST /api/mcp`), SHA-256 revocable Bearer tokens (`mc_tok_...`) |
| Database | Supabase Postgres with RLS-locked tables (`users`, `connected_repos`, `api_sessions`, `audit_events`, `agent_tokens`, `memory_buffer`) |
| Dashboard | Zero-dependency HTML/CSS/JS deployed on [Vercel](https://memcode-omega.vercel.app/) |
| Ops & Backups | Python stdlib + GitHub Actions free tier (optional `sentry-sdk`) |
| Code Review & Graph | CodeRabbit CLI + auto-updated Graphify knowledge graph |

---

## Submission checklist

- [x] Demo shows save, return, retrieve, continue, and `correct()` invalidation
- [x] Geniffy is isolated to [memory.py](memory.py) and linked above
- [x] Live read-only dashboard deployed at <https://memcode-omega.vercel.app/>
- [x] `.env.example` is included and `.env` is gitignored
- [x] Zero-key Remote MCP (`POST /api/mcp`) + zero-lag write-through buffer (`public.memory_buffer`) verified live on production (`1.02s` immediate recall, instant `401` revocation)
- [x] Automated tests (`49 passed, 1 skipped`, `0 warnings` — `50/50` with `GENIFFY_API_KEY`), live Playwright Chrome verification, CodeRabbit review fixes, and auto-updated Graphify knowledge graph included
- [ ] The 3-minute video and slides (PDF) are linked

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
