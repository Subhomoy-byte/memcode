<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">MEMcode</h1>

<p align="center">Cross-tool shared memory for coding agents — proof-gated fixes, dead-end avoidance, stale-fix invalidation, PR guardrails, and a live read-only observability dashboard powered by Geniffy.</p>

<p align="center">
  <a href="https://memcode-omega.vercel.app/"><img src="https://img.shields.io/badge/Live%20Dashboard-memcode--omega.vercel.app-1d3550?style=flat-square" alt="Live Dashboard" /></a>
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--05-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
  <img src="https://img.shields.io/badge/Tests-42%20passed%20%7C%201%20skipped-14533c?style=flat-square" alt="Tests" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#architecture--visual-workflow">Workflow</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#recorded-baseline-snapshot">Metrics</a> ·
  <a href="#security--anti-hallucination">Guardrails</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#free-tier-ops--observability">Ops</a>
</p>

---

## Demo

| | |
| --- | --- |
| Live Dashboard (Vercel) | **<https://memcode-omega.vercel.app/>** *(static read-only UI, zero browser API keys)* |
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

1. **Dead-End Logging & Proof-Gated Fixes:** Agent A logs failed attempts and may only save a `"working_fix"` once verification (`python -m pytest -q`) exits integer `0` (attaching normalized error signature, portable command string, and git commit hash).
2. **Human Governance (`Skills → Review`):** Newly learned skills pause for human approval in Geniffy before downstream agents reuse them.
3. **Cross-Tool Recall & Handoff:** Agent B calls `memory.recall()` first, receives `<memory>`-bounded historical notes, skips known dead ends, and reads/writes structured `done / next / broken` handoffs.
4. **Stale-Fix Invalidation (`correct()`):** When `MEMCODE_CANONICAL_MODE` shifts from `v1` to `v2`, the outdated fix fails `pytest`, is invalidated via `memory.correct()`, and fresh agents skip it too.
5. **Read-Only SaaS Dashboard ([memcode-omega.vercel.app](https://memcode-omega.vercel.app/)):** Matte, zero-lag static UI (`~15.9 KB` gzipped) displaying Token/Context-Tax ROI, Honest Break-Even, Dead-End Graveyard, Skill Lifecycle Timeline, Audit & Provenance (`X-Request-ID`), Multi-Repo RBAC & Team Tiers preview, and a grounded anti-hallucination **Warning Pop-Up Tab**.
6. **PR & CI Guardrail CLI ([scripts/check_pr.py](scripts/check_pr.py)):** Checks a git diff or patch file via `memory.recall()` only and outputs PR-comment-ready Markdown flagging matching `[DEAD END]` or `[INVALIDATED]` memories (`exit 0` clean / `exit 1` warning / `exit 2` error).
7. **Free-Tier Ops, Rate Limiting & Backups:** Per-space sliding-window rate limiter, request-hook latency + bounded SLA counters, rotating metadata-only JSONL audit log (`1 MB × 3`), opt-in free Sentry DSN support, secret-scanned backup snapshots with 30-day retention, and a scheduled GitHub Actions workflow.

---

## Architecture & visual workflow

### System architecture

```mermaid
flowchart LR
  A["Coding Agents (Agent A / B / C)"] --> M["memory.py (Single Geniffy Boundary)"]
  CI["PR Guardrail CLI (scripts/check_pr.py)"] --> M
  APP["demo-app/ (pytest proof runner)"] --> M

  subgraph G["Guardrails Inside memory.py"]
    direction TB
    G1["Env-only GENIFFY_API_KEY"]
    G2["Regex + Shannon Entropy + .env Scrubber"]
    G3["Strict int exit_code == 0 Proof-Gate"]
    G4["Rate Limiter + Request/Response Latency Hooks"]
    G1 --> G2 --> G3 --> G4
  end

  M --> G1
  G4 --> S["Geniffy Space (team_relaymemory)"]
  M --> LOG["logs/relaymemory_audit.jsonl (rotating, metadata-only)"]
  M --> MET["metrics/ (baseline.json, agent_a.json)"]

  MET --> EXP["scripts/export_dashboard_data.py"]
  LOG --> OPS["scripts/ops_maintenance.py (Daily GitHub Action)"]
  MET --> OPS
  EXP --> DATA["dashboard/data.json (secret-scanned)"]
  DATA --> UI["dashboard/app.html (memcode-omega.vercel.app)"]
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
| Save | Logs dead ends, proof-gated fixes (`exit_code == 0`, portable `python -m pytest -q` command), and `done / next / broken` handoffs via `memories.add()` + `sources.wait()` | [memory.py](memory.py) |
| Return | Fresh Agent B (and Agent C after config shift) follows [AGENT_RULES.md](AGENT_RULES.md) in a new session | [AGENT_RULES.md](AGENT_RULES.md) |
| Retrieve | Normalizes error signature, scrubs secrets, calls `briefing(cue=...)`, wraps output in `<memory>...</memory>` | [memory.py](memory.py) |
| Continue | Skips dead ends & invalidated fixes (`correct()`), cutting repeated test-fail loops | [scripts/compare_runs.py](scripts/compare_runs.py) |
| Guard CI | Scans PR git diffs/patches against live `memory.recall()` for `[DEAD END]` / `[INVALIDATED]` overlaps | [scripts/check_pr.py](scripts/check_pr.py) |

- **Spaces:** Isolated per team/repo via `space_for(team_id)` (`client.space(team_id)`).
- **Cleanup:** Supports full space erasure via `forget(team_id)` (`client.forget_space(team_id)`), verified in [tests/test_geniffy_smoke.py](tests/test_geniffy_smoke.py).

---

## Recorded baseline snapshot

All figures below come **directly** from [metrics/baseline.json](metrics/baseline.json) and [metrics/agent_a.json](metrics/agent_a.json) (team space `team_relaymemory`, commit `4d1ce1b`). No synthetic Memory-On numbers are fabricated: `metrics/memory_on.json` is awaiting Agent B's recorded run, so the dashboard honestly displays **"Awaiting run"** for ROI deltas until it exists.

| Step | Strategy | Exit Code | Estimated Tokens | Visual Weight |
| --- | --- | :---: | ---: | --- |
| 1 | `seeded_bug` | `1` | `1,562` | `████████████████` |
| 2 | `dead_end_1` *(sort_keys only)* | `1` | `1,397` | `██████████████░░` |
| 3 | `dead_end_2` *(sorted lists)* | `1` | `1,396` | `██████████████░░` |
| 4 | `working_v1` *(verified fix)* | `0` | `1,155` | `████████████░░░░` |
| **Total** | **Memory Off baseline (`9.674s`)** | — | **`5,510`** | **`4` steps · `2` dead ends** |

- **Captured provenance:** `10` live Geniffy HTTP responses with `X-Request-ID` logged in [metrics/agent_a.json](metrics/agent_a.json).
- **Honest Break-Even:** Memory lookup adds ~`1–2s` and ~`600–1,000` context tokens. Trivial 1-line typo fixes are a **net loss**; multi-step debugging with ≥1 dead end or schema gotcha is a **net win**.

---

## Security & anti-hallucination

- **Strict key isolation:** `GENIFFY_API_KEY` is read solely from process environment variables in [memory.py](memory.py); `.env` / `.env.*` are gitignored and never uploaded to Vercel (see [.vercelignore](.vercelignore)).
- **Pre-write secret scrubber:** Regex + Shannon-entropy + mtime-cached `.env` blocklist strips API keys, `Bearer` tokens, and secret assignments before any `memories.add()` or `memories.correct()` call, while preserving safe standalone UUIDs and `X-Request-ID=<uuid>`.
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
# Offline unit, demo-app, SaaS extension, and ops tests (42 passed, 1 skipped without GENIFFY_API_KEY)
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

- **Scheduled workflow:** [.github/workflows/ops-backup.yml](.github/workflows/ops-backup.yml) runs daily (`02:00 UTC`) and uploads sanitized backups as 30-day GitHub Artifacts.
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
│   └── ops-backup.yml                # Daily free-tier test, backup, prune & health workflow
├── api/
│   └── index.py                      # FastAPI backend (OAuth, password auth, live API & static serving)
├── supabase/migrations/              # RLS-locked Postgres schema (users, repos, sessions, audit)
├── dashboard/
│   ├── index.html                    # Scroll-choreographed landing page & pricing
│   ├── app.html                      # Authenticated dashboard, workspace, sign-in & privacy UI
│   ├── docs.html                     # Documentation site
│   ├── styles.css / app.js / scene.js / docs.css / docs.js
│   └── data.json                     # Secret-scanned read-only snapshot
├── demo-app/
│   ├── config.py                     # CANONICAL_MODE (v1 -> v2) & MEMCODE_STRATEGY config
│   ├── service.py                    # Seeded bug + 2 dead ends + working_v1 / working_v2 fixes
│   └── tests/
│       ├── conftest.py
│       └── test_app.py               # Deterministic pytest suite
├── graphify-out/                     # Knowledge graph (326 nodes · 690 edges · 12 communities)
│   ├── graph.html                    # Interactive visualization
│   ├── graph.json                    # GraphRAG-ready graph data
│   └── GRAPH_REPORT.md               # Audit report, god nodes & communities
├── metrics/
│   ├── baseline.json                 # Real Memory-Off baseline (4 steps, 5,510 est. tokens)
│   └── agent_a.json                  # Real Agent A sources & 10 X-Request-ID audit entries
├── scripts/
│   ├── compare_runs.py               # Memory Off vs. Memory On benchmark + stale-fix demo
│   ├── run_step3_agent_a.py          # Records baseline.json & executes Agent A session
│   ├── export_dashboard_data.py      # Builds sanitized dashboard/data.json
│   ├── check_pr.py                   # PR/CI guardrail CLI (calls memory.recall() only)
│   └── ops_maintenance.py            # Sanitized snapshots, retention pruning & persisted health CLI
└── tests/
    ├── test_memory_guardrails.py     # Secret scrubbing, normalization, proof-gate & audit tests
    ├── test_saas_extensions.py       # Exporter, PR guardrail, UUID & bool proof-gate tests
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
| Dashboard | Zero-dependency static HTML/CSS/JS deployed on [Vercel](https://memcode-omega.vercel.app/) |
| Ops & Backups | Python stdlib + GitHub Actions free tier (optional `sentry-sdk`) |
| Code Review & Graph | CodeRabbit CLI + Graphify |

---

## Submission checklist

- [x] Demo shows save, return, retrieve, continue, and `correct()` invalidation
- [x] Geniffy is isolated to [memory.py](memory.py) and linked above
- [x] Live read-only dashboard deployed at <https://memcode-omega.vercel.app/>
- [x] `.env.example` is included and `.env` is gitignored
- [x] Automated tests (`42 passed, 1 skipped`), CodeRabbit review fixes, and Graphify knowledge graph included
- [ ] The 3-minute video and slides (PDF) are linked

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
