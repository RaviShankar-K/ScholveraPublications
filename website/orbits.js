/* ══════════════════════════════════════════════════════════
   ORBITS — canvas overlay for the hero.
   One ellipse per examination; one travelling body per volume
   in that examination's catalogue. Inclined, parallaxed, and
   drawn with a faint trailing arc so motion reads at a glance.
   ══════════════════════════════════════════════════════════ */
(function () {
  const canvas = document.getElementById('orbits');
  if (!canvas || !window.SCHOLVERA) return;
  const ctx = canvas.getContext('2d');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const AMBER = [245, 166, 35];
  const CYAN  = [95, 220, 216];

  // Build one system per exam, sized by how many volumes it holds.
  const systems = window.SCHOLVERA.exams.map((exam, i) => {
    const books = window.SCHOLVERA.books.filter(b => b.exam === exam.id);
    return {
      exam,
      radius: 0.26 + i * 0.108,           // relative to layout scale
      tilt: -0.36 + i * 0.045,            // radians
      squash: 0.30 + (i % 2) * 0.06,      // ellipse minor/major
      speed: (0.055 - i * 0.0065) * (i % 2 ? 1 : -1),
      phase: i * 1.27,
      bodies: books.map((b, j) => ({
        book: b,
        offset: (j / Math.max(books.length, 1)) * Math.PI * 2,
        size: b.pages > 150 ? 3.6 : b.pages > 80 ? 2.7 : 2.2,
        tint: j % 2 ? CYAN : AMBER
      }))
    };
  });

  let W = 0, H = 0, cx = 0, cy = 0, scale = 1, DPR = 1;
  let mx = 0, my = 0, tx = 0, ty = 0;
  let fade = 0;                            // eases in after boot

  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = canvas.clientWidth; H = canvas.clientHeight;
    canvas.width = Math.floor(W * DPR);
    canvas.height = Math.floor(H * DPR);
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const wide = W >= 1000;
    cx = wide ? W * 0.735 : W * 0.5;
    cy = wide ? H * 0.5  : H * 0.34;
    scale = Math.min(W, H) * (wide ? 0.78 : 0.9);
  }
  window.addEventListener('resize', resize, { passive: true });
  resize();

  window.addEventListener('mousemove', (e) => {
    tx = (e.clientX / window.innerWidth - 0.5) * 2;
    ty = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });

  function ellipsePoint(s, angle) {
    const a = s.radius * scale;
    const b = a * s.squash;
    const x = Math.cos(angle) * a;
    const y = Math.sin(angle) * b;
    const c = Math.cos(s.tilt), sn = Math.sin(s.tilt);
    return { x: x * c - y * sn, y: x * sn + y * c };
  }

  function rgba(c, a) { return `rgba(${c[0]},${c[1]},${c[2]},${a})`; }

  // Canvas can only use the webfont once it has actually loaded.
  let labelsReady = false;
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => { labelsReady = true; });
  } else { labelsReady = true; }

  let visible = true, raf = 0;
  const hero = document.querySelector('.hero');
  if ('IntersectionObserver' in window && hero) {
    new IntersectionObserver(
      ([e]) => { visible = e.isIntersecting; if (visible && !raf) raf = requestAnimationFrame(draw); },
      { threshold: 0 }
    ).observe(hero);
  }

  const t0 = performance.now();
  function draw(now) {
    raf = 0;
    if (!visible) return;
    const t = reduced ? 8 : (now - t0) * 0.001;

    fade += (1 - fade) * 0.02;
    mx += (tx - mx) * 0.035;
    my += (ty - my) * 0.035;

    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.translate(cx + mx * 26, cy + my * 18);

    for (let i = 0; i < systems.length; i++) {
      const s = systems[i];
      const depth = 0.55 + i * 0.09;              // outer orbits parallax more
      ctx.save();
      ctx.translate(mx * 12 * depth, my * 9 * depth);

      // ── orbit path ──
      ctx.beginPath();
      const STEPS = 128;
      for (let k = 0; k <= STEPS; k++) {
        const p = ellipsePoint(s, (k / STEPS) * Math.PI * 2);
        k ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y);
      }
      ctx.closePath();
      ctx.strokeStyle = rgba([236, 232, 222], 0.055 * fade);
      ctx.lineWidth = 1;
      ctx.stroke();

      // ── orbit label: names the examination this ring carries ──
      // Outer rings bleed past the viewport, so walk candidate angles and
      // take the first that lands the label fully on-screen.
      if (labelsReady && W >= 1000) {
        ctx.save();
        ctx.font = '500 9px "JetBrains Mono", ui-monospace, monospace';
        ctx.textBaseline = 'middle';
        const label = s.exam.name.toUpperCase();
        const tw = ctx.measureText(label).width;
        const need = 34 + tw + 34;                    // tick + text + count + margin
        const ox = cx + mx * 26 + mx * 12 * depth;    // this ring's origin, absolute
        const oy = cy + my * 18 + my * 9 * depth;

        let lp = null;
        for (const a of [-0.16, -0.55, -0.95, -1.35, 0.3, 0.7, -1.9, 1.1]) {
          const p = ellipsePoint(s, a);
          const ax = ox + p.x, ay = oy + p.y;
          if (ax > 40 && ax + need < W - 24 && ay > 96 && ay < H - 70) { lp = p; break; }
        }

        if (lp) {
          ctx.strokeStyle = rgba([236, 232, 222], 0.14 * fade);
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(lp.x + 6, lp.y);
          ctx.lineTo(lp.x + 20, lp.y);
          ctx.stroke();
          ctx.fillStyle = rgba([236, 232, 222], 0.32 * fade);
          ctx.fillText(label, lp.x + 26, lp.y);
          ctx.fillStyle = rgba(AMBER, 0.38 * fade);
          ctx.fillText('· ' + s.bodies.length, lp.x + 30 + tw, lp.y);
        }
        ctx.restore();
      }

      // ── bodies ──
      for (const body of s.bodies) {
        const ang = t * s.speed * Math.PI * 2 + s.phase + body.offset;
        const p = ellipsePoint(s, ang);

        // depth cue: bodies on the far half of the ellipse dim
        const far = (Math.sin(ang + s.tilt) + 1) * 0.5;
        const alpha = (0.30 + far * 0.70) * fade;
        const r = body.size * (0.72 + far * 0.5);

        // trailing arc
        ctx.beginPath();
        for (let k = 0; k <= 16; k++) {
          const q = ellipsePoint(s, ang - (k / 16) * 0.42);
          k ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
        }
        const grd = ctx.createLinearGradient(p.x, p.y, p.x - 40, p.y - 20);
        grd.addColorStop(0, rgba(body.tint, 0.30 * alpha));
        grd.addColorStop(1, rgba(body.tint, 0));
        ctx.strokeStyle = grd;
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // glow
        const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 7);
        g.addColorStop(0, rgba(body.tint, 0.42 * alpha));
        g.addColorStop(1, rgba(body.tint, 0));
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(p.x, p.y, r * 7, 0, Math.PI * 2); ctx.fill();

        // core
        ctx.fillStyle = rgba(body.tint, Math.min(1, 0.9 * alpha + 0.1));
        ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
    }

    // ── central primary ──
    const pulse = 1 + Math.sin(t * 0.9) * 0.05;
    const core = ctx.createRadialGradient(0, 0, 0, 0, 0, 132 * pulse);
    core.addColorStop(0,    rgba(AMBER, 0.30 * fade));
    core.addColorStop(0.28, rgba(AMBER, 0.09 * fade));
    core.addColorStop(1,    rgba(AMBER, 0));
    ctx.fillStyle = core;
    ctx.beginPath(); ctx.arc(0, 0, 132 * pulse, 0, Math.PI * 2); ctx.fill();

    ctx.fillStyle = rgba([255, 216, 150], 0.92 * fade);
    ctx.beginPath(); ctx.arc(0, 0, 3.4, 0, Math.PI * 2); ctx.fill();

    ctx.restore();
    if (!reduced) raf = requestAnimationFrame(draw);
  }
  raf = requestAnimationFrame(draw);
})();
