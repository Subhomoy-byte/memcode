(function () {
  "use strict";

  function clamp(v, min, max) { return v < min ? min : v > max ? max : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoothstep(e0, e1, x) {
    const t = clamp((x - e0) / (e1 - e0), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function bell(x, a, b, c, d) {
    return smoothstep(a, b, x) * (1 - smoothstep(c, d, x));
  }

  // Cipher scramble + blur reveal matching landing choreography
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
      "Run MEMcode Locally",
      `<p>Clone the repo, add <code>GENIFFY_API_KEY</code> to <code>.env</code>, and run the benchmark or PR guardrail CLI:</p>
       <pre>git clone https://github.com/Subhomoy-byte/memcode.git
cd memcode
pip install -r requirements.txt
python -m pytest -v
python scripts/compare_runs.py --auto-approve
python scripts/check_pr.py --diff HEAD~1..HEAD</pre>`
    );
  });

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

  // Pricing Monthly / Annual Toggle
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

    // Scene 6: Rising 3D Dashboard Screenshot
    const dProgress = smoothstep(0.78, 0.96, smoothP);
    const oDash = smoothstep(0.77, 0.85, smoothP);
    setScene(sDash, oDash, 0);
    const rotX = lerp(20, 0, dProgress);
    const sc = lerp(0.88, 1.0, dProgress);
    const ty = lerp(145, 0, dProgress);
    dashWindow.style.transform = `translate3d(0, ${ty.toFixed(1)}px, 0) rotateX(${rotX.toFixed(2)}deg) scale(${sc.toFixed(3)})`;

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
