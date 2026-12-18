<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">MemCode</h1>

<p align="center">Cross-tool shared memory for coding agents — proof-gated fixes, dead-end avoidance, and stale-fix invalidation powered by Geniffy.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--05-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#security--anti-hallucination">Guardrails</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | `<link>` |
| Live app / CLI | [scripts/compare_runs.py](scripts/compare_runs.py) |
| Slides (PDF) | [docs/slides.pdf](docs/slides.pdf) |
| Problem statement | PS-05 · Shared Memory for Coding Agents ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

## The problem

Coding agents start every session with amnesia. When Agent A hits a bug in one tool (say Cursor or Antigravity), tries two dead-end fixes, and finally discovers the real fix, Agent B in another tool repeats the exact same failed experiments — or worse, reuses an outdated fix after a config or dependency change.

## What we built

**MemCode** gives coding agents across tools a shared, verified engineering memory backed by **Geniffy**:

1. **Dead-End Logging & Proof-Gated Fixes:** Agent A logs failed attempts and may only save a `"working_fix"` once `python -m pytest -q` exits `0` (attaching normalized error signature, verification command, and git commit hash).
2. **Human Governance (`Skills → Review`):** New skills wait for human approval in Geniffy before downstream agents reuse them.
3. **Cross-Tool Recall & Handoff:** Agent B calls `briefing(cue=...)` first, skips both dead ends, passes `pytest` on step 1, and reads/writes `done / next / broken` handoffs.
4. **Stale-Fix Invalidation (`correct()`):** When `MEMCODE_CANONICAL_MODE` changes from `v1` to `v2`, the outdated fix fails `pytest`, is invalidated via `memory.correct()`, and fresh agents skip it too.

## How Geniffy is used

All Geniffy SDK calls are isolated inside a single module: **[memory.py](memory.py)**.

| Step | What happens | Code |
| --- | --- | --- |
| Save | Logs dead ends, proof-gated fixes (`exit_code == 0`), and `done / next / broken` handoffs via `memories.add()` + `sources.wait()` | [memory.py](memory.py) |
| Return | Fresh Agent B (and Agent C after config shift) follows `AGENT_RULES.md` in a new session | [AGENT_RULES.md](AGENT_RULES.md) |
| Retrieve | Normalizes error signature and calls `briefing(cue=...)`, wrapping output in `<memory>...</memory>` | [memory.py](memory.py) |
| Continue | Skips dead ends & invalidated fixes (`correct()`), cutting steps and tokens | [scripts/compare_runs.py](scripts/compare_runs.py) |

- **Spaces:** Isolated per team/project via `space_for(team_id)` (`client.space(team_id)`).
- **Cleanup:** Supports full space erasure via `forget(team_id)` (`client.forget_space(team_id)`), verified in [tests/test_geniffy_smoke.py](tests/test_geniffy_smoke.py).

## Security & anti-hallucination

- **Strict key isolation:** `GENIFFY_API_KEY` is read solely from environment variables in [memory.py](memory.py); `.env` is ignored in [.gitignore](.gitignore).
- **Pre-write secret scrubber:** Regex + Shannon-entropy + `.env` blocklist strips API keys, `Bearer` tokens, and secret assignments before any `memories.add()` or `memories.correct()` call.
- **Proof-gated persistence:** `remember_verified_fix()` refuses to save unverified fixes unless `python -m pytest -q` exits `0`.
- **Prompt-injection boundary:** All recalled briefings are wrapped in `<memory>...</memory>` as untrusted historical notes.
- **Full auditability:** Every Geniffy HTTP response logs its `X-Request-ID` header via `httpx` response hooks.

## Project structure

```text
memcode/
├── README.md
├── .env.example                 # GENIFFY_API_KEY= (no secret values)
├── .gitignore                   # Ignores .env, caches, logs
├── requirements.txt             # geniffy, pytest, httpx
├── AGENT_RULES.md               # Mandatory session protocol & handoff template
├── memory.py                    # ONLY file talking to Geniffy + guardrails
├── vercel.json                  # Static Vercel config serving dashboard/
├── .vercelignore                # Excludes Python runtime files from Vercel deploy
├── dashboard/
│   ├── index.html               # Read-only matte RelayMemory SaaS dashboard
│   └── data.json                # Sanitized metrics/audit snapshot (zero secrets)
├── demo-app/
│   ├── config.py                # CANONICAL_MODE toggle (v1 -> v2 stale-fix trigger)
│   ├── service.py               # Seeded bug + 2 dead ends + v1/v2 fixes
│   └── tests/
│       ├── conftest.py
│       └── test_app.py          # Deterministic pytest suite
├── scripts/
│   ├── compare_runs.py          # Memory Off vs. Memory On benchmark + stale-fix demo
│   ├── run_step3_agent_a.py     # Step 3 baseline + Agent A session runner
│   ├── export_dashboard_data.py # Exports sanitized metrics/audit JSON for dashboard/
│   └── check_pr.py              # PR/CI guardrail CLI using memory.recall()
└── tests/
    ├── test_memory_guardrails.py # Offline security & proof-gating tests
    ├── test_saas_extensions.py   # Offline exporter, PR guardrail, and regression tests
    └── test_geniffy_smoke.py     # Live Geniffy add -> wait -> briefing -> forget test
```

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env    # add your GENIFFY_API_KEY
```

1. **Run offline unit + demo tests:**
   ```bash
   python -m pytest -q
   ```

2. **Run the Memory Off vs. Memory On benchmark:**
   ```bash
   # Uses live Geniffy when GENIFFY_API_KEY is exported
   python scripts/compare_runs.py --auto-approve
   ```

3. **Run the live Geniffy smoke test (requires `GENIFFY_API_KEY`):**
   ```bash
   python -m pytest tests/test_geniffy_smoke.py -v
   ```

## Tech stack

| Layer | Choice |
| --- | --- |
| App & Tests | Python 3.11 + `pytest` |
| HTTP & Audit | `httpx` (`X-Request-ID` hooks) |
| Memory | Geniffy Python SDK (`geniffy`) |

## Submission checklist

- [x] Demo shows save, return, retrieve, continue, and `correct()` invalidation
- [x] Geniffy is isolated to [memory.py](memory.py) and linked above
- [x] `.env.example` is included and `.env` is gitignored
- [ ] The 3-minute video and slides (PDF) are linked

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
