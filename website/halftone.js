/* ══════════════════════════════════════════════════════════
   HALFTONE — a real duotone screen.
   Samples a cover image and re-draws it as two rotated dot
   grids, the way a two-colour riso or offset job would be
   separated. Blue screen at 15°, orange at 75°, so the dots
   form a rosette instead of moiré.
   ══════════════════════════════════════════════════════════ */
(function () {
  const HalftoneScreen = function (canvas, opts) {
    const o = Object.assign({
      src: '',
      pitch: 7,                       // dot grid spacing, px
      // Blue carries the whole tonal range; orange punches only the highlights,
      // so the cover's amber lettering reads as a second pass on press.
      inks: [
        { color: '#1B3FA0', angle: 15, gamma: 1.20, scale: 0.72 },
        { color: '#FF5A32', angle: 75, gamma: 1.75, scale: 0.70 }
      ],
      paper: '#F2EEE4'
    }, opts || {});

    const ctx = canvas.getContext('2d');
    const src = document.createElement('canvas');
    const sctx = src.getContext('2d', { willReadFrequently: true });
    let img = null, ready = false, raf = 0;
    let reveal = 0;                   // 0 → 1, drives dots growing in

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function load() {
      img = new Image();
      img.decoding = 'async';
      img.onload = () => { ready = true; layout(); };
      img.onerror = () => { canvas.style.display = 'none'; };
      img.src = o.src;
    }

    let W = 0, H = 0, DPR = 1;
    function layout() {
      if (!ready) return;
      DPR = Math.min(window.devicePixelRatio || 1, 2);
      W = canvas.clientWidth; H = canvas.clientHeight;
      if (!W || !H) return;
      canvas.width = Math.floor(W * DPR);
      canvas.height = Math.floor(H * DPR);

      // Render the source at the display box, cover-fit, into a scratch canvas
      // we can sample luminance from.
      src.width = Math.max(1, Math.floor(W));
      src.height = Math.max(1, Math.floor(H));
      const ar = img.width / img.height, box = W / H;
      let dw, dh, dx, dy;
      if (ar > box) { dh = H; dw = H * ar; dx = (W - dw) / 2; dy = 0; }
      else          { dw = W; dh = W / ar; dx = 0; dy = (H - dh) / 2; }
      sctx.clearRect(0, 0, W, H);
      sctx.drawImage(img, dx, dy, dw, dh);
      data = null;                    // source changed — resample and re-level
      draw();
    }

    let data = null, lo = 0, hi = 1;
    function sampleLuma(x, y) {
      if (!data) return 0;
      const px = Math.min(src.width - 1, Math.max(0, Math.round(x)));
      const py = Math.min(src.height - 1, Math.max(0, Math.round(y)));
      const i = (py * src.width + px) * 4;
      if (data[i + 3] < 10) return 0;                          // transparent → no ink
      // Rec. 709 luma, then auto-levelled into the printable range
      const l = (0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]) / 255;
      return Math.min(1, Math.max(0, (l - lo) / (hi - lo || 1)));
    }

    // These covers are near-black with bright type, so ink follows LUMINANCE:
    // the lettering and artwork print, the dark ground stays paper. Auto-levels
    // first, or a dark original would ink up solid.
    function computeLevels() {
      if (!data) { lo = 0; hi = 1; return; }
      const hist = new Uint32Array(64);
      let n = 0;
      for (let i = 0; i < data.length; i += 4 * 7) {           // sparse sample
        if (data[i + 3] < 10) continue;
        const l = (0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]) / 255;
        hist[Math.min(63, Math.floor(l * 64))]++; n++;
      }
      if (!n) { lo = 0; hi = 1; return; }
      let acc = 0, p2 = 0, p98 = 63;
      for (let b = 0; b < 64; b++) { acc += hist[b]; if (acc >= n * 0.02) { p2 = b; break; } }
      acc = 0;
      for (let b = 63; b >= 0; b--) { acc += hist[b]; if (acc >= n * 0.03) { p98 = b; break; } }
      lo = p2 / 64; hi = Math.max(lo + 0.08, p98 / 64);
    }

    function draw() {
      if (!ready || !W || !H) return;
      if (!data) {
        try { data = sctx.getImageData(0, 0, src.width, src.height).data; }
        catch (e) { data = null; }
        computeLevels();
      }

      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      ctx.clearRect(0, 0, W, H);

      // paper
      ctx.fillStyle = o.paper;
      ctx.fillRect(0, 0, W, H);

      const diag = Math.sqrt(W * W + H * H);
      ctx.globalCompositeOperation = 'multiply';

      for (const ink of o.inks) {
        const rad = (ink.angle * Math.PI) / 180;
        const cos = Math.cos(rad), sin = Math.sin(rad);
        ctx.fillStyle = ink.color;
        ctx.beginPath();

        // Walk a grid in the rotated frame, then map back into screen space.
        for (let v = -diag; v < diag; v += o.pitch) {
          for (let u = -diag; u < diag; u += o.pitch) {
            const x = u * cos - v * sin + W / 2;
            const y = u * sin + v * cos + H / 2;
            if (x < -o.pitch || x > W + o.pitch || y < -o.pitch || y > H + o.pitch) continue;

            // ink coverage rises with brightness — the type prints, ground stays paper
            let cov = Math.pow(sampleLuma(x, y), ink.gamma);
            cov *= reveal;
            if (cov <= 0.02) continue;
            const r = Math.min(o.pitch * 0.72, o.pitch * ink.scale * Math.sqrt(cov) * 1.35);
            if (r < 0.18) continue;
            ctx.moveTo(x + r, y);
            ctx.arc(x, y, r, 0, Math.PI * 2);
          }
        }
        ctx.fill();
      }
      ctx.globalCompositeOperation = 'source-over';
    }

    function animateIn() {
      if (reduced) { reveal = 1; draw(); return; }
      const t0 = performance.now(), dur = 1400;
      (function step(now) {
        const p = Math.min((now - t0) / dur, 1);
        reveal = 1 - Math.pow(1 - p, 3);
        draw();
        if (p < 1) raf = requestAnimationFrame(step);
      })(t0);
    }

    let started = false;
    this.start = () => { if (!started) { started = true; animateIn(); } };
    this.relayout = () => { layout(); if (started) draw(); };
    this.setPitch = (p) => { o.pitch = p; draw(); };

    load();
    window.addEventListener('resize', () => {
      clearTimeout(this._t);
      this._t = setTimeout(() => { layout(); }, 160);
    }, { passive: true });
  };

  window.HalftoneScreen = HalftoneScreen;
})();
