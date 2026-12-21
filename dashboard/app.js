(function () {
  "use strict";

  // Embedded fallback matching real dashboard/data.json (used only if opened via file://)
  const FALLBACK_DATA = {
    project: "memcode",
    product: "mory",
    team_id: "team_relaymemory",
    commit_hash: "4d1ce1b",
    sources_status: {
      baseline_present: true,
      agent_a_present: true,
      memory_on_present: false,
      missing_artifacts: ["metrics/memory_on.json"],
    },
    baseline: {
      steps_taken: 4,
      dead_ends_hit: 2,
      elapsed_seconds: 9.674,
      estimated_tokens: 5510,
      steps: [
        { strategy: "seeded_bug", exit_code: 1, estimated_tokens: 1562 },
        { strategy: "dead_end_1", exit_code: 1, estimated_tokens: 1397 },
        { strategy: "dead_end_2", exit_code: 1, estimated_tokens: 1396 },
        { strategy: "working_v1", exit_code: 0, estimated_tokens: 1155 },
      ],
    },
    roi: { baseline_estimated_usd: 0.01653 },
    break_even: {
      scenarios: [
        { label: "Trivial 1-line typo / missing import", complexity: "1 step · 0 dead ends", memory_off_tokens: 1130, memory_on_tokens: 1930, verdict: "loss", summary: "Briefing round-trip adds ~1–2s and ~600–1,000 tokens with nothing to skip." },
        { label: "Targeted bug with 1 prior dead end", complexity: "2 steps · 1 dead end", memory_off_tokens: 2510, memory_on_tokens: 2050, verdict: "breakeven_win", summary: "Skipping one failed loop roughly pays for lookup overhead and saves elapsed time." },
        { label: "Multi-step debugging (repo baseline)", complexity: "4 steps · 2 dead ends", memory_off_tokens: 5510, memory_on_tokens: 2080, verdict: "win", summary: "Recalling dead ends and schema gotchas avoids repeated test-fail cycles." },
      ],
    },
    dead_end_graveyard: [
      { id: "dead_end_1", title: "canonicalize_event · dead_end_1", summary: "sort_keys=True only fails null stripping", error_signature: "test_null_handling_matches_configured_canonical_mode FAILED", exit_code: 1, estimated_tokens: 1397, command: "python -m pytest -q", commit_hash: "4d1ce1b", source_id: "330073a5df274d2b8a0cab340660dd1a" },
      { id: "dead_end_2", title: "canonicalize_event · dead_end_2", summary: "sorting lists breaks tag order", error_signature: "test_preserves_tag_priority_order FAILED", exit_code: 1, estimated_tokens: 1396, command: "python -m pytest -q", commit_hash: "4d1ce1b", source_id: "e5d19fa4971249ab89962d60001a7a74" },
    ],
    skill_lifecycle: {
      stages: [
        { id: "proposed", label: "Proposed", state: "completed", detail: "Learned from Agent A session.", meta: "canonicalize_event" },
        { id: "pending_review", label: "Pending Review", state: "current", detail: "Awaiting human reviewer approval in Geniffy Skills -> Review.", meta: "Human governance gate" },
        { id: "verified", label: "Verified (exit code 0)", state: "completed", detail: "Command `python -m pytest -q` exited 0 at commit 4d1ce1b.", meta: "commit 4d1ce1b" },
        { id: "active", label: "Active", state: "pending", detail: "Will transition to Active once Agent B verifies recall.", meta: "Cross-tool recall" },
        { id: "invalidated", label: "Invalidated via correct()", state: "ready", detail: "Armed for config drift (MEMCODE_CANONICAL_MODE=v2).", meta: "memory.correct()" },
      ],
      verified_fix: { command: "python -m pytest -q", commit_hash: "4d1ce1b", task: "canonicalize_event" },
      handoff: { note: "DONE: Verified canonicalize_event fix _clean_v1 via `python -m pytest -q` (exit_code=0, commit=4d1ce1b).\nNEXT: Approve learned skill in Geniffy Skills -> Review, run Agent B in a fresh session.\nBROKEN: dead_end_1 and dead_end_2." },
    },
    audit: {
      total_requests: 10,
      recent_requests: [],
      secret_scrubber: {
        active: true,
        badge: "Active — 0 leaks",
        controls: [
          "GENIFFY_API_KEY server/terminal-side only",
          "Regex + Shannon entropy + .env value blocklist",
          "exit_code == 0 proof-gate on working_fix writes",
          "X-Request-ID audit hook on every HTTP response",
        ],
      },
    },
    rbac_preview: {
      tiers: [
        { name: "Free Solo", audience: "Individual developers", spaces: "1 isolated repo space", governance: "Self-review + proof-gate", retention: "30-day audit trail" },
        { name: "Pro Team", audience: "Shipping engineering teams", spaces: "Multi-repo spaces (per team/repo)", governance: "Skills -> Review gate + PR Guardrail CI", retention: "1-year X-Request-ID provenance", featured: true },
        { name: "Enterprise", audience: "Regulated orgs & platform teams", spaces: "Org-isolated namespaces + SSO/SCIM", governance: "Custom policy gates + strict secret blocking", retention: "Configurable retention & export" },
      ],
    },
  };

  function clamp(v, min, max) { return v < min ? min : v > max ? max : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoothstep(e0, e1, x) {
    const t = clamp((x - e0) / (e1 - e0), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function bell(x, a, b, c, d) {
    return smoothstep(a, b, x) * (1 - smoothstep(c, d, x));
  }
  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Cipher scramble + blur reveal matching the reference video typography motion
  const GLYPHS = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz0123456789/+-";
  function runScramble(el, durationMs) {
    const target = el.dataset.text || el.textContent || "";
    if (!target) return;
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      el.textContent = target;
      el.classList.remove("scrambling");
      return;
    }
    const start = performance.now();
    el.classList.add("scrambling");
    const len = target.length;
    function tick(now) {
      const progress = clamp((now - start) / durationMs, 0, 1);
      const locked = Math.floor(progress * len);
      let out = "";
      for (let i = 0; i < len; i++) {
        const ch = target[i];
        if (ch === " " || i < locked) {
          out += ch;
        } else if (i < locked + 7) {
          out += GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
        } else {
          out += ch === "." ? "." : GLYPHS[(i * 7 + Math.floor(now / 45)) % GLYPHS.length];
        }
      }
      el.textContent = out;
      if (progress < 0.72) {
        const b = lerp(3.4, 0.4, progress / 0.72);
        el.style.filter = `blur(${b.toFixed(2)}px)`;
      } else {
        el.style.filter = "";
      }
      if (progress < 1) {
        el._scrambleRaf = requestAnimationFrame(tick);
      } else {
        el.textContent = target;
        el.style.filter = "";
        el.classList.remove("scrambling");
      }
    }
    if (el._scrambleRaf) cancelAnimationFrame(el._scrambleRaf);
    el._scrambleRaf = requestAnimationFrame(tick);
  }

  function triggerSceneScramble(sceneEl) {
    if (!sceneEl) return;
    sceneEl.querySelectorAll(".scramble-text").forEach((node, idx) => {
      setTimeout(() => runScramble(node, 1040 + idx * 190), idx * 110);
    });
  }

  // Animated KPI counter
  let kpisAnimated = false;
  function animateKpis() {
    if (kpisAnimated) return;
    kpisAnimated = true;
    document.querySelectorAll(".kpi-val[data-target]").forEach((el) => {
      const target = Number(el.dataset.target || 0);
      const start = performance.now();
      const dur = 1100;
      function frame(now) {
        const t = clamp((now - start) / dur, 0, 1);
        const eased = 1 - Math.pow(1 - t, 3);
        el.textContent = Math.round(target * eased).toLocaleString("en-US");
        if (t < 1) requestAnimationFrame(frame);
        else el.textContent = target.toLocaleString("en-US");
      }
      requestAnimationFrame(frame);
    });
  }

  let appData = FALLBACK_DATA;
  let activeModuleFilter = "all";
  let activeModuleQuery = "";
  let moduleCatalog = [];
  let runtimeSignals = [];

  function buildModuleCatalog(d) {
    const items = [];
    (d.dead_end_graveyard || []).forEach((de) => {
      items.push({
        type: "dead_end",
        badge: "DEAD END",
        title: de.id,
        desc: de.summary,
        actionLabel: "Details →",
        detail: `Exit code: ${de.exit_code}\nCommand: ${de.command}\nTokens burned: ${de.estimated_tokens.toLocaleString()}\nCommit: ${de.commit_hash}\nSource ID: ${de.source_id}`,
      });
    });
    items.push({
      type: "guardrail",
      badge: "GUARDRAIL",
      title: "Secret Scrubber",
      desc: "Regex + Shannon entropy + .env blocklist before writes.",
      actionLabel: "Inspect →",
      detail: "Strips API keys, Bearer tokens, and local .env values before memories.add() or memories.correct(). Preserves safe standalone UUIDs and X-Request-ID.",
    });
    items.push({
      type: "guardrail",
      badge: "CI CLI",
      title: "PR Guardrail",
      desc: "Scans diffs against live [DEAD END] and STALE memories.",
      actionLabel: "CLI →",
      detail: "python scripts/check_pr.py --diff HEAD~1..HEAD\nExit 0: clean · Exit 1: warning · Exit 2: error",
    });
    (d.rbac_preview?.tiers || []).forEach((t) => {
      items.push({
        type: "plan",
        badge: t.name.toUpperCase(),
        title: t.audience,
        desc: `${t.spaces} · ${t.governance}`,
        actionLabel: "Tier →",
        detail: `Tier: ${t.name}\nSpaces: ${t.spaces}\nGovernance: ${t.governance}\nRetention: ${t.retention}`,
      });
    });
    return items;
  }

  // Luminous violet 3D beveled step-down polygon chart (mirrors video frame 00:22-00:24)
  function renderStepChart(steps) {
    const wrap = document.getElementById("step-chart-wrap");
    if (!wrap || !steps || !steps.length) return;
    const W = 600;
    const H = 120;
    const maxVal = Math.max(...steps.map((s) => s.estimated_tokens), 1600) * 1.15;
    const slotW = W / steps.length;
    const slopeW = Math.min(28, slotW * 0.22);

    const pts = steps.map((step, i) => ({
      xStart: i * slotW + (i === 0 ? 0 : slopeW * 0.5),
      xEnd: (i + 1) * slotW - (i === steps.length - 1 ? 0 : slopeW * 0.5),
      y: H * (1 - step.estimated_tokens / maxVal),
      step,
    }));

    let poly = `M 0 ${H} `;
    let ridge = "";
    pts.forEach((pt, idx) => {
      poly += `L ${pt.xStart.toFixed(1)} ${pt.y.toFixed(1)} L ${pt.xEnd.toFixed(1)} ${pt.y.toFixed(1)} `;
      ridge += `${idx === 0 ? "M" : "L"} ${pt.xStart.toFixed(1)} ${pt.y.toFixed(1)} L ${pt.xEnd.toFixed(1)} ${pt.y.toFixed(1)} `;
    });
    poly += `L ${W} ${H} Z`;

    const gridLines = [0.25, 0.5, 0.75, 1.0].map((r) =>
      `<line x1="0" y1="${(H * (1 - r)).toFixed(1)}" x2="${W}" y2="${(H * (1 - r)).toFixed(1)}" stroke="rgba(255,255,255,0.06)" stroke-width="1" />`
    ).join("");

    let bevels = "";
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      bevels += `<polygon points="${a.xEnd},${a.y} ${b.xStart},${b.y} ${b.xStart},${H} ${a.xEnd},${H}" fill="url(#darkBevel)" />`;
    }

    const labelsHtml = steps.map((s) => `
      <div class="step-label-col">
        <span class="step-strat">${esc(s.strategy)} (exit ${esc(s.exit_code)})</span>
        <span class="step-tok ${s.exit_code === 0 ? "pass" : ""}">${s.estimated_tokens.toLocaleString()} tok</span>
      </div>`).join("");

    wrap.innerHTML = `
      <div class="step-labels-row">${labelsHtml}</div>
      <div class="step-chart-plot">
        <div class="step-y-axis">
          <span>1.8k</span>
          <span>1.2k</span>
          <span>0.6k</span>
          <span>0</span>
        </div>
        <svg class="step-chart-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Baseline token spend per step">
          <defs>
            <linearGradient id="rainbowRidge" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stop-color="#ff4a76"/>
              <stop offset="18%" stop-color="#ff8430"/>
              <stop offset="35%" stop-color="#fad02c"/>
              <stop offset="52%" stop-color="#2de298"/>
              <stop offset="70%" stop-color="#28c8ff"/>
              <stop offset="86%" stop-color="#a85cff"/>
              <stop offset="100%" stop-color="#f472e8"/>
            </linearGradient>
            <linearGradient id="violetAreaDark" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#ffffff" stop-opacity="0.06"/>
              <stop offset="100%" stop-color="#000000" stop-opacity="0.0"/>
            </linearGradient>
            <linearGradient id="darkBevel" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stop-color="rgba(255, 255, 255, 0.04)"/>
              <stop offset="100%" stop-color="rgba(0, 0, 0, 0.45)"/>
            </linearGradient>
          </defs>
          ${gridLines}
          <path d="${poly}" fill="url(#violetAreaDark)" />
          ${bevels}
          <path d="${ridge}" fill="none" stroke="url(#rainbowRidge)" stroke-width="2" vector-effect="non-scaling-stroke" />
        </svg>
      </div>`;
  }

  function renderActivity(d) {
    const list = document.getElementById("activity-list");
    if (!list) return;
    const entries = [
      { tag: "Verified", tc: "green", time: `commit ${d.commit_hash}`, title: "working_v1 passed python -m pytest -q" },
      { tag: "Dead End", tc: "rose", time: "1,397 tok", title: "dead_end_1 — sort_keys=True leaves nested None" },
      { tag: "Dead End", tc: "rose", time: "1,396 tok", title: "dead_end_2 — sorting lists breaks tag order" },
      { tag: "Handoff", tc: "violet", time: "done / next", title: "Agent A saved structured session handoff" },
    ];
    list.innerHTML = entries.map((e) => `
      <div class="ev-row">
        <div class="ev-top">
          <span class="ev-tag ${e.tc}">${esc(e.tag)}</span>
          <span class="ev-time">${esc(e.time)}</span>
        </div>
        <div class="ev-title">${esc(e.title)}</div>
      </div>`).join("");
  }

  function renderModules() {
    const grid = document.getElementById("insights-modules-grid");
    if (!grid) return;
    const q = activeModuleQuery.trim().toLowerCase();
    const filtered = moduleCatalog.filter((item) => {
      if (activeModuleFilter !== "all" && item.type !== activeModuleFilter) return false;
      if (q && !(`${item.title} ${item.desc} ${item.badge}`.toLowerCase().includes(q))) return false;
      return true;
    }).slice(0, 4);

    if (!filtered.length) {
      grid.innerHTML = `<div class="mod-card" style="grid-column: 1 / -1;"><p>No modules matched "${esc(activeModuleQuery)}".</p></div>`;
      return;
    }

    grid.innerHTML = filtered.map((m, idx) => `
      <div class="mod-card">
        <div class="mod-top">
          <span class="mod-badge">${esc(m.badge)}</span>
          <button type="button" class="mod-link" data-mod-idx="${idx}">${esc(m.actionLabel)}</button>
        </div>
        <h4>${esc(m.title)}</h4>
        <p>${esc(m.desc)}</p>
      </div>`).join("");

    grid.querySelectorAll("[data-mod-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const item = filtered[Number(btn.dataset.modIdx)];
        if (item) {
          openModal(item.title, `<p>${esc(item.desc)}</p><pre>${esc(item.detail)}</pre>`);
        }
      });
    });
  }

  function renderDashboardData(d) {
    const setText = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    const tokens = d.baseline?.estimated_tokens ?? 5510;
    const deadEnds = d.baseline?.dead_ends_hit ?? 2;
    const steps = d.baseline?.steps_taken ?? 4;
    const reqs = d.audit?.total_requests ?? 10;

    setText("sidebar-space-name", d.team_id || "team_relaymemory");
    setText("sidebar-commit", `commit ${d.commit_hash || "4d1ce1b"}`);
    setText("nav-cnt-de", String(deadEnds));
    setText("nav-cnt-steps", String(steps));
    setText("nav-cnt-audit", String(reqs));
    setText("lkpi-note-tokens", `${steps} steps · Memory Off`);

    const kt = document.getElementById("kpi-tokens"); if (kt) kt.dataset.target = tokens;
    const kd = document.getElementById("kpi-deadends"); if (kd) kd.dataset.target = deadEnds;
    const kr = document.getElementById("kpi-requests"); if (kr) kr.dataset.target = reqs;
    setText("kpi-elapsed", `${Number(d.baseline?.elapsed_seconds ?? 9.674).toFixed(2)}s`);
    setText("kpi-cost", `$${Number(d.roi?.baseline_estimated_usd ?? 0.017).toFixed(3)} est.`);

    const scrubber = d.audit?.secret_scrubber || {};
    setText("scrubber-pill-text", `${scrubber.export_scrub_findings ?? 0} secret leaks`);
    setText("audit-scrubber-badge", scrubber.badge || "Active — 0 leaks");

    renderStepChart(d.baseline?.steps || []);
    renderActivity(d);
    moduleCatalog = buildModuleCatalog(d);
    renderModules();

    // Dead Ends Tab
    const deList = document.getElementById("graveyard-list");
    const grave = d.dead_end_graveyard || [];
    setText("dead-end-count", `${grave.length} logged`);
    if (deList) {
      deList.innerHTML = grave.map((g) => `
        <div class="grave-card">
          <div class="mod-top">
            <span class="pill-tag violet">exit ${esc(g.exit_code)}</span>
            <span class="ev-time">${(g.estimated_tokens || 0).toLocaleString()} est. tokens</span>
          </div>
          <h4>${esc(g.summary)}</h4>
          <pre>${esc(g.error_signature)}</pre>
          <div class="grave-meta">
            <span>cmd: ${esc(g.command)}</span>
            <span>commit: ${esc(g.commit_hash)}</span>
          </div>
        </div>`).join("");
    }

    // Break-even Grid
    const beGrid = document.getElementById("breakeven-grid");
    if (beGrid) {
      beGrid.innerHTML = (d.break_even?.scenarios || []).map((s) => `
        <div class="be-card">
          <span class="be-verdict ${esc(s.verdict)}">${esc(s.verdict.replace("_", " "))}</span>
          <h4>${esc(s.label)}</h4>
          <p>${esc(s.complexity)} · Off: ${s.memory_off_tokens.toLocaleString()} vs On: ${s.memory_on_tokens.toLocaleString()} tok</p>
          <p>${esc(s.summary)}</p>
        </div>`).join("");
    }

    // Lifecycle Tab
    const lcTrack = document.getElementById("lifecycle-track");
    if (lcTrack) {
      lcTrack.innerHTML = (d.skill_lifecycle?.stages || []).map((st) => `
        <div class="lc-step">
          <span class="lc-dot ${esc(st.state)}">${st.state === "completed" ? "✓" : st.state === "current" ? "•" : "○"}</span>
          <div>
            <h4>${esc(st.label)}</h4>
            <p>${esc(st.detail)}</p>
          </div>
          <span class="lc-meta">${esc(st.meta)}</span>
        </div>`).join("");
    }
    const handoffCard = document.getElementById("handoff-card");
    if (handoffCard) {
      handoffCard.innerHTML = `<span class="card-eyebrow">Latest Session Handoff (done / next / broken)</span><pre>${esc(d.skill_lifecycle?.handoff?.note || "No handoff recorded.")}</pre>`;
    }

    // Audit Tab
    const controlsStrip = document.getElementById("controls-strip");
    if (controlsStrip) {
      controlsStrip.innerHTML = (scrubber.controls || []).map((c) => `<span class="control-chip">✓ ${esc(c)}</span>`).join("");
    }
    const tbody = document.getElementById("audit-tbody");
    const reqRows = d.audit?.recent_requests || [];
    if (tbody) {
      tbody.innerHTML = reqRows.length
        ? reqRows.map((r) => `
          <tr>
            <td><span class="pill-tag ${r.method === "POST" ? "violet" : "cyan"}">${esc(r.method)}</span></td>
            <td><code>${esc(r.path)}</code></td>
            <td>${esc(r.status_code)}</td>
            <td>${esc(r.space)}</td>
            <td><code>${esc(r.x_request_id)}</code></td>
          </tr>`).join("")
        : `<tr><td colspan="5" style="color:rgba(196,192,222,0.55);">Serve via HTTP to load live rows from data.json.</td></tr>`;
    }

    // Tiers Grid
    const tiersGrid = document.getElementById("tiers-grid");
    if (tiersGrid) {
      tiersGrid.innerHTML = (d.rbac_preview?.tiers || []).map((t) => `
        <div class="tier-card ${t.featured ? "featured" : ""}">
          <h4>${esc(t.name)}</h4>
          <p>${esc(t.audience)}</p>
          <p><strong>Spaces:</strong> ${esc(t.spaces)}</p>
          <p><strong>Gate:</strong> ${esc(t.governance)}</p>
          <p><strong>Audit:</strong> ${esc(t.retention)}</p>
        </div>`).join("");
    }

    // Grounded Signals
    runtimeSignals = [];
    if (!d.sources_status?.memory_on_present) {
      runtimeSignals.push({
        level: "warn",
        text: "metrics/memory_on.json is not recorded yet — ROI savings deltas remain honestly uncomputed until Agent B runs.",
      });
    }
    runtimeSignals.push({
      level: "ok",
      text: `Secret scrubber active (${scrubber.export_scrub_findings ?? 0} leaks found in export snapshot).`,
    });
    const sigBody = document.getElementById("signal-pop-body");
    if (sigBody) {
      sigBody.innerHTML = runtimeSignals.map((s) => `<div class="signal-entry ${s.level === "ok" ? "ok" : ""}">${esc(s.text)}</div>`).join("");
    }
  }

  // Tabs
  function switchTab(tabId) {
    document.querySelectorAll(".dash-nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tabId);
    });
    document.querySelectorAll(".dash-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `panel-${tabId}`);
    });
    const labels = {
      dashboard: "Dashboard",
      "dead-ends": "Dead Ends",
      lifecycle: "Lifecycle",
      audit: "Audit Log",
      "pr-guard": "PR Guard",
    };
    const cEl = document.getElementById("dash-crumb");
    if (cEl) cEl.textContent = labels[tabId] || "Dashboard";
  }

  document.querySelectorAll(".dash-nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
  document.querySelectorAll("[data-open-tab]").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.openTab));
  });

  // Filters & Search
  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      activeModuleFilter = chip.dataset.filter || "all";
      renderModules();
    });
  });
  document.getElementById("opp-search-input")?.addEventListener("input", (e) => {
    activeModuleQuery = e.target.value || "";
    renderModules();
  });

  // PR Guardrail local scanner
  document.getElementById("run-pr-sim")?.addEventListener("click", () => {
    const diff = (document.getElementById("pr-diff-input").value || "").toLowerCase();
    const res = document.getElementById("pr-sim-result");
    const hits = [];
    if (diff.includes("sort_keys")) hits.push("dead_end_1 (`sort_keys=True` only fails nested `None` stripping in v1)");
    if (diff.includes("sorted(")) hits.push("dead_end_2 (sorting lists corrupts tag priority order)");
    if (diff.includes("clean_v1") && diff.includes("v2")) hits.push("STALE working_v1 (invalidated when `MEMCODE_CANONICAL_MODE=v2`)");

    res.className = "pr-result show " + (hits.length ? "warn" : "clean");
    res.innerHTML = hits.length
      ? `<strong>⚠ Warning (exit 1)</strong> — Diff overlaps recorded negative memory:<br/>• ${hits.map(esc).join("<br/>• ")}`
      : "<strong>✓ Clean (exit 0)</strong> — No overlap detected with recorded dead ends or invalidated fixes.";
  });

  document.getElementById("copy-cli-cmd")?.addEventListener("click", async (e) => {
    const cmd = "python scripts/check_pr.py --diff HEAD~1..HEAD";
    try {
      await navigator.clipboard.writeText(cmd);
      e.target.textContent = "Copied!";
      setTimeout(() => (e.target.textContent = "Copy CLI Command"), 1400);
    } catch {
      openModal("PR Guardrail CLI Command", `<pre>${esc(cmd)}</pre>`);
    }
  });

  // Modal helpers
  const modal = document.getElementById("detail-modal");
  function openModal(title, html) {
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-body").innerHTML = html;
    modal.hidden = false;
  }
  function closeModal() { modal.hidden = true; }
  document.getElementById("close-detail-modal")?.addEventListener("click", closeModal);
  modal?.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });

  document.getElementById("open-demo-modal")?.addEventListener("click", () => {
    openModal(
      "Run mory Locally",
      `<p>Clone the repo, add <code>GENIFFY_API_KEY</code> to <code>.env</code>, and run the benchmark or PR guardrail CLI:</p>
       <pre>git clone https://github.com/Subhomoy-byte/memcode.git
cd memcode
pip install -r requirements.txt
python -m pytest -v
python scripts/compare_runs.py --auto-approve
python scripts/check_pr.py --diff HEAD~1..HEAD</pre>`
    );
  });

  // Signal popover
  const sigPop = document.getElementById("signal-popover");
  function toggleSignals(force) {
    if (!sigPop) return;
    const open = typeof force === "boolean" ? force : sigPop.hidden;
    sigPop.hidden = !open;
  }
  document.getElementById("open-signals-btn")?.addEventListener("click", () => toggleSignals());
  document.getElementById("scrubber-pill")?.addEventListener("click", () => toggleSignals(true));
  document.getElementById("close-signal-popover")?.addEventListener("click", () => toggleSignals(false));

  // Smooth scroll navigation
  function scrollToProgress(targetP) {
    const track = document.getElementById("scroll-track");
    const maxScroll = Math.max(0, track.offsetHeight - window.innerHeight);
    window.scrollTo({ top: targetP * maxScroll, behavior: "smooth" });
  }
  document.querySelectorAll("[data-scroll-target]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      if (btn.tagName === "A") e.preventDefault();
      scrollToProgress(parseFloat(btn.dataset.scrollTarget || "0"));
    });
  });

  document.querySelectorAll("[data-scroll-anchor]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      const target = document.getElementById(btn.dataset.scrollAnchor);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  // Startup Pricing Monthly / Annual Toggle
  document.querySelectorAll("[data-billing]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-billing]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const annual = btn.dataset.billing === "annual";
      const numEl = document.getElementById("pro-price-num");
      const unitEl = document.getElementById("pro-price-unit");
      if (numEl) numEl.textContent = annual ? "$23" : "$29";
      if (unitEl) unitEl.textContent = annual ? "/ seat / mo · billed yearly" : "/ seat / month";
    });
  });

  document.getElementById("pricing-contact-btn")?.addEventListener("click", () => {
    openModal(
      "Enterprise Onboarding",
      `<p>Need org-isolated Geniffy namespaces, SSO/SCIM, custom retention, or strict policy gates?</p>
       <p>Open the GitHub repository to reach the maintainers or self-host directly on your own Vercel + Supabase stack:</p>
       <pre>https://github.com/Subhomoy-byte/memcode</pre>`
    );
  });

  // Populate immediately, then refresh from live data.json
  renderDashboardData(appData);
  fetch("./data.json", { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then((json) => {
      appData = json;
      renderDashboardData(appData);
    })
    .catch(() => {});

  // -------------------------------------------------------------------------
  // Main 60fps Scroll-Scrubbed Animation Loop
  // -------------------------------------------------------------------------
  const canvas = document.getElementById("fx-canvas");
  const sceneEngine = window.MemcodeScene.createScene(canvas);
  const navbar = document.getElementById("navbar");
  const scrollHint = document.getElementById("scroll-hint");
  const progressBar = document.getElementById("scroll-progress-bar");
  const scrollTrackEl = document.getElementById("scroll-track");
  const dashWindow = document.getElementById("dash-window");
  const problemCopy = document.getElementById("problem-copy");

  const s1 = document.getElementById("scene-1");
  const s2 = document.getElementById("scene-2");
  const s3 = document.getElementById("scene-3");
  const s4 = document.getElementById("scene-4");
  const sDash = document.getElementById("scene-dashboard");

  const scrambledFlags = { s1: false, s2: false, s3: false, s4: false };
  let targetP = 0;
  let smoothP = 0;
  let mouseX = 0;
  let mouseY = 0;
  let sMouseX = 0;
  let sMouseY = 0;

  window.addEventListener("mousemove", (e) => {
    mouseX = (e.clientX / window.innerWidth - 0.5) * 2;
    mouseY = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });

  function updateTargetScroll() {
    const trackSpan = Math.max(1, (scrollTrackEl ? scrollTrackEl.offsetHeight : document.documentElement.scrollHeight) - window.innerHeight);
    targetP = clamp(window.scrollY / trackSpan, 0, 1);
  }
  window.addEventListener("scroll", updateTargetScroll, { passive: true });
  updateTargetScroll();

  const params = new URLSearchParams(window.location.search);
  const forcedPRaw = params.get("p");
  const forcedP = forcedPRaw !== null && !Number.isNaN(parseFloat(forcedPRaw)) ? clamp(parseFloat(forcedPRaw), 0, 1) : null;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const introStart = performance.now();

  if (forcedP !== null) {
    targetP = forcedP;
    smoothP = forcedP;
    scrambledFlags.s1 = true;
    scrambledFlags.s2 = true;
    scrambledFlags.s3 = true;
    scrambledFlags.s4 = true;
  } else {
    const startHeroScramble = () => {
      if (!scrambledFlags.s1) {
        scrambledFlags.s1 = true;
        triggerSceneScramble(s1);
      }
    };
    const loaderEl = document.getElementById("mory-loader");
    if (loaderEl && !loaderEl.classList.contains("is-done") && !reducedMotion) {
      window.addEventListener("mory:loaded", () => setTimeout(startHeroScramble, 120), { once: true });
      setTimeout(startHeroScramble, 2700);
    } else {
      setTimeout(startHeroScramble, 160);
    }
  }

  function setScene(el, opacity, yPx) {
    el.style.opacity = opacity.toFixed(3);
    el.style.transform = `translate3d(0, ${yPx.toFixed(1)}px, 0)`;
    el.classList.toggle("interactive", opacity > 0.35);
  }

  let lastTickNow = performance.now();
  function tick(now) {
    const dt = clamp((now - lastTickNow) * 0.001, 0, 0.05);
    lastTickNow = now;
    const t = reducedMotion ? 0 : now * 0.001;
    const introRaw = (reducedMotion || forcedP !== null) ? 1 : clamp((now - introStart) / 2150, 0, 1);
    const intro = 1 - Math.pow(1 - introRaw, 3);

    if (forcedP !== null || reducedMotion) {
      smoothP = forcedP !== null ? forcedP : targetP;
      sMouseX = mouseX;
      sMouseY = mouseY;
    } else {
      // Frame-rate-independent exponential damping for silky, calm scroll motion
      const scrollBlend = 1 - Math.exp(-2.8 * dt);
      const mouseBlend = 1 - Math.exp(-2.6 * dt);
      smoothP = lerp(smoothP, targetP, scrollBlend);
      if (Math.abs(targetP - smoothP) < 0.00004) smoothP = targetP;
      sMouseX = lerp(sMouseX, mouseX, mouseBlend);
      sMouseY = lerp(sMouseY, mouseY, mouseBlend);
    }

    sceneEngine.render(smoothP, t, sMouseX, sMouseY, intro);

    navbar.classList.toggle("scrolled", smoothP > 0.04);
    scrollHint.style.opacity = smoothP < 0.045 ? "1" : "0";
    progressBar.style.height = (smoothP * 100).toFixed(2) + "%";

    // Scene 1: Hero
    const o1 = 1 - smoothstep(0.11, 0.18, smoothP);
    setScene(s1, o1, -smoothP * 110);

    // Scene 2: About the Platform
    const o2 = bell(smoothP, 0.20, 0.26, 0.34, 0.40);
    setScene(s2, o2, lerp(22, -18, clamp((smoothP - 0.20) / 0.20, 0, 1)));
    if (o2 > 0.24 && !scrambledFlags.s2) {
      scrambledFlags.s2 = true;
      triggerSceneScramble(s2);
    } else if (o2 < 0.03) {
      scrambledFlags.s2 = false;
    }

    // Scene 3: The Problem
    const o3 = bell(smoothP, 0.41, 0.45, 0.51, 0.56);
    const local3 = clamp((smoothP - 0.41) / 0.15, 0, 1);
    setScene(s3, o3, 0);
    if (problemCopy) {
      problemCopy.style.transform = `translate3d(0, ${lerp(18, -185, smoothstep(0.30, 0.96, local3)).toFixed(1)}px, 0)`;
    }
    if (o3 > 0.24 && !scrambledFlags.s3) {
      scrambledFlags.s3 = true;
      triggerSceneScramble(s3);
    } else if (o3 < 0.03) {
      scrambledFlags.s3 = false;
    }

    // Scene 4: The Solution
    const o4 = bell(smoothP, 0.57, 0.62, 0.66, 0.72);
    setScene(s4, o4, lerp(20, -12, clamp((smoothP - 0.57) / 0.15, 0, 1)));
    if (o4 > 0.24 && !scrambledFlags.s4) {
      scrambledFlags.s4 = true;
      triggerSceneScramble(s4);
    } else if (o4 < 0.03) {
      scrambledFlags.s4 = false;
    }

    // Scene 6: Rising 3D Dark-Glass Dashboard
    const dProgress = smoothstep(0.78, 0.96, smoothP);
    const oDash = smoothstep(0.77, 0.85, smoothP);
    setScene(sDash, oDash, 0);
    const rotX = lerp(20, 0, dProgress);
    const sc = lerp(0.88, 1.0, dProgress);
    const ty = lerp(145, 0, dProgress);
    dashWindow.style.transform = `translate3d(0, ${ty.toFixed(1)}px, 0) rotateX(${rotX.toFixed(2)}deg) scale(${sc.toFixed(3)})`;

    if (oDash > 0.4) {
      if (forcedP !== null) {
        document.querySelectorAll(".kpi-val[data-target]").forEach((el) => {
          el.textContent = Number(el.dataset.target || 0).toLocaleString("en-US");
        });
      } else {
        animateKpis();
      }
    }

    if (forcedP !== null) return;
    requestAnimationFrame(tick);
  }

  if (params.get("footer") === "1") {
    const fb = document.getElementById("site-footer-band");
    if (fb) {
      const top = fb.offsetTop;
      window.scrollTo(0, top);
      setTimeout(() => window.scrollTo(0, top), 50);
    }
  }

  tick(performance.now());
  if (forcedP === null) requestAnimationFrame(tick);
})();
