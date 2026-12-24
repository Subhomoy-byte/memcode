/**
 * MEMcode — Ultra-clean scroll-scrubbed optical line choreography
 * Pure #000000 black canvas. Crisp, razor-sharp hairlines where rainbow color
 * belongs strictly to the lines themselves — zero glow halos, zero haze, zero blobs.
 */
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

  // Clean, balanced rainbow spectrum stops designed for razor-sharp strokes on #000000
  const PRISM_STOPS = [
    [255, 74, 118],   // rose
    [255, 134, 48],   // orange
    [250, 208, 44],   // gold
    [45, 226, 152],   // emerald
    [40, 200, 255],   // cyan
    [88, 128, 255],   // blue
    [168, 92, 255],   // violet
    [244, 114, 232],  // magenta
  ];

  function prismRGB(u) {
    const x = ((u % 1) + 1) % 1;
    const scaled = x * (PRISM_STOPS.length - 1);
    const i = Math.min(PRISM_STOPS.length - 2, Math.floor(scaled));
    const f = scaled - i;
    const a = PRISM_STOPS[i];
    const b = PRISM_STOPS[i + 1];
    return [
      Math.round(lerp(a[0], b[0], f)),
      Math.round(lerp(a[1], b[1], f)),
      Math.round(lerp(a[2], b[2], f)),
    ];
  }

  function createRainbowGradient(ctx, x0, y0, x1, y1) {
    const g = ctx.createLinearGradient(x0, y0, x1, y1);
    for (let i = 0; i < PRISM_STOPS.length; i++) {
      const [r, gr, b] = PRISM_STOPS[i];
      g.addColorStop(i / (PRISM_STOPS.length - 1), `rgb(${r},${gr},${b})`);
    }
    return g;
  }

  function createScene(canvas) {
    const ctx = canvas.getContext("2d", { alpha: false });
    let w = window.innerWidth;
    let h = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    function resize() {
      w = window.innerWidth;
      h = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    // Ordered mathematical rainbow strand indices (zero random clumping or noise)
    const HERO_COUNT = 88;
    const SPLIT_COUNT = 64;
    const VORTEX_COUNT = 68;
    const LASER_COUNT = 19;
    const HYPER_COUNT = 54;
    const RIBBON_COUNT = 9;
    const IRIS_COUNT = 160;

    // ------------------------------------------------------------------
    // Scene 1: Clean Ordered Rainbow Line Fan on Pure #000000
    // ------------------------------------------------------------------
    function drawHeroPlume(alpha, progress, intro, t, mx, my) {
      if (alpha <= 0.005) return;
      ctx.save();
      ctx.globalCompositeOperation = "source-over";
      ctx.lineCap = "round";

      const grow = smoothstep(0.0, 1.0, intro);
      const dive = smoothstep(0.08, 0.21, progress);
      const originX = lerp(0, -w * 0.08, dive);
      const originY = h * 0.5 + my * 6;
      const pinchX = lerp(w * 0.14, w * 0.22, dive);
      const pinchY = originY + my * 2;
      const zoom = 1 + dive * 0.72;

      for (let i = 0; i < HERO_COUNT; i++) {
        const f = i / (HERO_COUNT - 1);
        const s = (f - 0.5) * 2;
        const absS = Math.abs(s);
        const wave = Math.sin(t * 0.28 + f * 5.2) * 0.004;
        const sf = s + wave;

        // Clean symmetric reach tapering smoothly at outer edges
        const reach = lerp(0.58, 0.36, absS * absS * 0.45) * (0.38 + 0.62 * grow) * zoom;
        const endX = pinchX + w * reach;
        const endY = pinchY + Math.sign(sf) * Math.pow(Math.abs(sf), 0.96) * h * 0.78 * zoom;
        const cp1x = pinchX + w * reach * 0.34;
        const cp1y = pinchY + sf * h * 0.032;
        const cp2x = pinchX + w * reach * 0.64;
        const cp2y = pinchY + sf * h * 0.36 * zoom;

        const [r, g, b] = prismRGB(f);
        const baseA = (0.36 + (1 - absS) * 0.42) * alpha;
        const grad = ctx.createLinearGradient(originX, originY, endX, endY);
        grad.addColorStop(0.0, `rgba(${r},${g},${b},${Math.min(0.95, baseA * 1.1)})`);
        grad.addColorStop(0.55, `rgba(${r},${g},${b},${baseA})`);
        grad.addColorStop(1.0, `rgba(${r},${g},${b},0)`);

        ctx.strokeStyle = grad;
        ctx.lineWidth = absS < 0.12 ? 1.2 : 0.95;
        ctx.beginPath();
        ctx.moveTo(originX, originY + s * 1.4);
        ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, endX, endY);
        ctx.stroke();
      }

      ctx.restore();
    }

    // ------------------------------------------------------------------
    // Scene 2: Clean Left Rainbow Curtain + Ordered Downward Curve Fan
    // ------------------------------------------------------------------
    function drawSplitVortex(alpha, p, t, mx, my) {
      if (alpha <= 0.005) return;
      const localP = clamp((p - 0.16) / 0.24, 0, 1);
      const slideOut = smoothstep(0.72, 1.0, localP);
      const splitX = lerp(w * 0.41, w * 0.14, slideOut) + mx * 5;

      // Clipped crisp left curtain lines (zero bokeh circles, zero haze)
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, splitX, h);
      ctx.clip();
      ctx.globalCompositeOperation = "source-over";

      for (let i = 0; i < SPLIT_COUNT; i++) {
        const f = i / (SPLIT_COUNT - 1);
        const [r, g, b] = prismRGB(f);
        const s = (f - 0.5) * 2;
        const wave = Math.sin(t * 0.3 + f * 4.5) * 3;
        const sy = h * 0.5 + s * h * 0.16;
        const ey = h * 0.5 + s * h * 0.62 + wave;
        const cpx = splitX * 0.54;
        const cpy = h * 0.5 + s * h * 0.22 + my * 8;

        const lg = ctx.createLinearGradient(0, sy, splitX, ey);
        lg.addColorStop(0.0, `rgba(${r},${g},${b},${0.62 * alpha})`);
        lg.addColorStop(0.75, `rgba(${r},${g},${b},${0.36 * alpha})`);
        lg.addColorStop(1.0, `rgba(${r},${g},${b},${0.08 * alpha})`);
        ctx.strokeStyle = lg;
        ctx.lineWidth = 0.95;
        ctx.beginPath();
        ctx.moveTo(0, sy);
        ctx.quadraticCurveTo(cpx, cpy, splitX, ey);
        ctx.stroke();
      }
      ctx.restore();

      // Razor-thin vertical divider hairline
      ctx.save();
      ctx.strokeStyle = `rgba(255,255,255,${0.14 * alpha})`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(splitX, 0);
      ctx.lineTo(splitX, h);
      ctx.stroke();
      ctx.restore();

      // Clean downward rainbow line fan below Scene 2 copy (zero orb)
      const fanIn = smoothstep(0.14, 0.48, localP) * (1 - smoothstep(0.84, 1.0, localP));
      if (fanIn > 0.01) {
        ctx.save();
        ctx.globalCompositeOperation = "source-over";
        const sweep = smoothstep(0.55, 1.0, localP);
        const px0 = lerp(w * 0.52, w * 0.34, sweep);
        const py0 = lerp(h * 0.62, h * 0.46, sweep) + my * 5;

        for (let i = 0; i < VORTEX_COUNT; i++) {
          const f = i / (VORTEX_COUNT - 1);
          const s = (f - 0.5) * 2;
          const [r, g, b] = prismRGB(f);
          const wave = Math.sin(t * 0.36 + f * 4.8) * 2.5;
          const ex = px0 + w * (0.28 + (f * 0.28));
          const ey = h * 1.02;
          const c1x = px0 + w * (0.14 + f * 0.05);
          const c1y = py0 + h * 0.05 + wave;
          const c2x = px0 + w * (0.22 + f * 0.14);
          const c2y = py0 + h * (0.28 + Math.abs(s) * 0.18);

          const vg = ctx.createLinearGradient(px0, py0, ex, ey);
          vg.addColorStop(0.0, `rgba(${r},${g},${b},${0.78 * fanIn * alpha})`);
          vg.addColorStop(0.55, `rgba(${r},${g},${b},${0.48 * fanIn * alpha})`);
          vg.addColorStop(1.0, `rgba(${r},${g},${b},0)`);
          ctx.strokeStyle = vg;
          ctx.lineWidth = 0.95;
          ctx.beginPath();
          ctx.moveTo(px0, py0);
          ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey);
          ctx.stroke();
        }
        ctx.restore();
      }
    }

    // ------------------------------------------------------------------
    // Scene 3: Clean Parallel Bundle of Razor-Sharp Rainbow Lines
    // ------------------------------------------------------------------
    function drawLaserBeam(alpha, p, t, mx, my) {
      if (alpha <= 0.005) return;
      const localP = clamp((p - 0.38) / 0.19, 0, 1);
      const pivot = smoothstep(0.18, 0.88, localP);

      const x1 = -w * 0.05;
      const y1 = lerp(h * 0.5, h * 0.86, pivot) + my * 7;
      const x2 = w * 1.05;
      const y2 = lerp(h * 0.5, h * 0.12, pivot) - my * 7;
      const angle = Math.atan2(y2 - y1, x2 - x1);
      const nx = -Math.sin(angle);
      const ny = Math.cos(angle);

      ctx.save();
      ctx.globalCompositeOperation = "source-over";
      ctx.lineCap = "round";

      for (let i = 0; i < LASER_COUNT; i++) {
        const f = i / (LASER_COUNT - 1);
        const offset = (f - 0.5) * 34;
        const [r, g, b] = prismRGB(f);
        const distFade = 1 - Math.abs(f - 0.5) * 0.72;
        const sway = Math.sin(t * 0.45 + f * 6.0) * 1.0;

        ctx.strokeStyle = `rgba(${r},${g},${b},${(0.32 + distFade * 0.62) * alpha})`;
        ctx.lineWidth = Math.abs(f - 0.5) < 0.06 ? 1.5 : 1.0;
        ctx.beginPath();
        ctx.moveTo(x1 + nx * (offset + sway), y1 + ny * (offset + sway));
        ctx.lineTo(x2 + nx * (offset - sway), y2 + ny * (offset - sway));
        ctx.stroke();
      }

      ctx.restore();
    }

    // ------------------------------------------------------------------
    // Scene 4: Clean 54-Strand Rainbow Hyperboloid Lattice (Zero Washout)
    // ------------------------------------------------------------------
    function drawHyperboloid(alpha, p, t, mx, my) {
      if (alpha <= 0.005) return;
      const localP = clamp((p - 0.54) / 0.17, 0, 1);
      const expand = smoothstep(0.0, 0.36, localP);
      const collapse = smoothstep(0.76, 1.0, localP);
      const spreadX = lerp(0.14, 1.0, expand) * (1 - collapse * 0.78);
      const twist = lerp(0.36, 1.0, expand) + Math.sin(t * 0.5) * 0.03;
      const cx = w * 0.5 + mx * 10;
      const cy = h * 0.44 + my * 6;

      ctx.save();
      ctx.globalCompositeOperation = "source-over";

      for (let i = 0; i < HYPER_COUNT; i++) {
        const u = i / (HYPER_COUNT - 1);
        const s = (u - 0.5) * 2;
        const leftX = -w * 0.04 * spreadX;
        const rightX = w + w * 0.04 * spreadX;
        const leftY = cy + s * h * 0.46;
        const rightY = cy - s * h * 0.46 * twist + Math.abs(s) * h * 0.025;
        const ctrlY = cy + s * 0.16 * h - (1 - Math.abs(s)) * h * 0.025;
        const cpx = lerp(w * 0.5, cx + s * w * 0.09, spreadX);

        const [r, g, b] = prismRGB(u);
        ctx.strokeStyle = `rgba(${r},${g},${b},${(0.46 + (1 - Math.abs(s)) * 0.38) * alpha})`;
        ctx.lineWidth = Math.abs(s) < 0.15 ? 1.25 : 0.95;
        ctx.beginPath();
        ctx.moveTo(leftX, leftY);
        ctx.quadraticCurveTo(cpx, ctrlY, rightX, rightY);
        ctx.stroke();
      }
      ctx.restore();
    }

    // ------------------------------------------------------------------
    // Scene 5A: Crisp Parallel Rainbow Hairline Ribbon (Zero Blur Glow)
    // ------------------------------------------------------------------
    function drawRibbon(alpha, p, t, mx, my) {
      if (alpha <= 0.005) return;
      const localP = clamp((p - 0.70) / 0.10, 0, 1);
      const zoom = lerp(0.92, 2.05, smoothstep(0.24, 1.0, localP));
      const drift = Math.sin(t * 0.7) * 5;

      ctx.save();
      ctx.globalCompositeOperation = "source-over";
      ctx.lineCap = "round";
      ctx.translate(w * 0.5 + mx * 6, h * 0.5 + my * 6);
      ctx.scale(zoom, zoom);
      ctx.translate(-w * 0.5, -h * 0.5);

      for (let i = 0; i < RIBBON_COUNT; i++) {
        const f = i / (RIBBON_COUNT - 1);
        const dy = (f - 0.5) * 20;
        const [r, g, b] = prismRGB(f);
        ctx.strokeStyle = `rgba(${r},${g},${b},${(0.55 + (1 - Math.abs(f - 0.5)) * 0.38) * alpha})`;
        ctx.lineWidth = 1.25;
        ctx.beginPath();
        ctx.moveTo(-w * 0.06, h * 0.64 + dy);
        ctx.bezierCurveTo(w * 0.19, h * 0.76 + dy, w * 0.25, h * 0.28 + dy * 0.85, w * 0.44, h * 0.39 + dy * 0.9);
        ctx.bezierCurveTo(w * 0.59, h * 0.48 + dy, w * 0.56, h * 0.68 + dy * 0.85, w * 0.71, h * 0.55 + dy * 0.9);
        ctx.bezierCurveTo(w * 0.84, h * 0.44 + dy, w * 0.9, h * 0.34 + dy, w * 1.06, h * 0.3 + drift + dy);
        ctx.stroke();
      }
      ctx.restore();
    }

    // ------------------------------------------------------------------
    // Scene 5B & 6: Clean Evenly-Spaced Radial Rainbow Hairline Iris
    // ------------------------------------------------------------------
    function drawIrisBurst(alpha, p, t, mx, my) {
      if (alpha <= 0.005) return;
      const expand = smoothstep(0.78, 0.88, p);
      const settle = smoothstep(0.85, 0.95, p);
      const cx = w * 0.5 + mx * 5;
      const cy = lerp(h * 0.48, h * 0.26, settle) + my * 4;
      const innerR = lerp(8, Math.min(w, h) * 0.088, expand);
      const outerR = lerp(22, Math.min(w, h) * 0.43, expand);

      ctx.save();
      ctx.globalCompositeOperation = "source-over";

      for (let i = 0; i < IRIS_COUNT; i++) {
        const f = i / IRIS_COUNT;
        const ang = f * Math.PI * 2 + Math.sin(t * 0.18) * 0.012;
        const alt = i % 2 === 0 ? 1.0 : 0.76;
        const x0 = cx + Math.cos(ang) * innerR;
        const y0 = cy + Math.sin(ang) * innerR * 0.92;
        const reach = innerR + (outerR - innerR) * alt * (0.28 + 0.72 * expand);
        const x1 = cx + Math.cos(ang) * reach;
        const y1 = cy + Math.sin(ang) * reach * 0.92;

        const [r, g, b] = prismRGB(f);
        const fg = ctx.createLinearGradient(x0, y0, x1, y1);
        fg.addColorStop(0.0, `rgba(${r},${g},${b},${0.88 * alpha})`);
        fg.addColorStop(0.65, `rgba(${r},${g},${b},${0.45 * alpha})`);
        fg.addColorStop(1.0, `rgba(${r},${g},${b},0)`);
        ctx.strokeStyle = fg;
        ctx.lineWidth = i % 2 === 0 ? 1.15 : 0.8;
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.stroke();
      }

      // Crisp rainbow inner ring
      const rim = createRainbowGradient(ctx, cx - innerR, cy, cx + innerR, cy);
      ctx.strokeStyle = rim;
      ctx.globalAlpha = 0.95 * alpha;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.ellipse(cx, cy, innerR, innerR * 0.92, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.globalAlpha = 1;

      // Pure #000000 center pupil
      ctx.fillStyle = "#000000";
      ctx.beginPath();
      ctx.ellipse(cx, cy, innerR * 0.93, innerR * 0.86, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    function render(p, t, mx, my, intro) {
      ctx.globalCompositeOperation = "source-over";
      ctx.fillStyle = "#000000";
      ctx.fillRect(0, 0, w, h);

      const aHero = 1 - smoothstep(0.14, 0.21, p);
      const aSplit = bell(p, 0.18, 0.24, 0.35, 0.41);
      const aLaser = bell(p, 0.39, 0.44, 0.51, 0.56);
      const aHyper = bell(p, 0.54, 0.59, 0.66, 0.71);
      const aRibbon = bell(p, 0.69, 0.73, 0.78, 0.81);
      const aIris = smoothstep(0.77, 0.84, p);

      drawHeroPlume(aHero, p, intro == null ? 1 : intro, t, mx, my);
      drawSplitVortex(aSplit, p, t, mx, my);
      drawLaserBeam(aLaser, p, t, mx, my);
      drawHyperboloid(aHyper, p, t, mx, my);
      drawRibbon(aRibbon, p, t, mx, my);
      drawIrisBurst(aIris, p, t, mx, my);
    }

    return { render, resize };
  }

  window.MemcodeScene = { createScene };
})();
