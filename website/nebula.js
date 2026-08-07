/* ══════════════════════════════════════════════════════════
   NEBULA — WebGL deep-field background.
   Domain-warped fBm cloud + procedural starfield, drifting
   slowly beneath the hero. Degrades to a CSS gradient if the
   context is unavailable.
   ══════════════════════════════════════════════════════════ */
(function () {
  const canvas = document.getElementById('nebula');
  if (!canvas) return;

  const gl = canvas.getContext('webgl', {
    alpha: true, antialias: false, powerPreference: 'high-performance'
  }) || canvas.getContext('experimental-webgl');

  if (!gl) {
    canvas.style.background =
      'radial-gradient(80% 60% at 50% 40%, #14203a 0%, #080d18 55%, #04060c 100%)';
    return;
  }

  const VERT = `
    attribute vec2 p;
    void main(){ gl_Position = vec4(p, 0.0, 1.0); }
  `;

  const FRAG = `
    precision highp float;
    uniform vec2  u_res;
    uniform float u_time;
    uniform vec2  u_mouse;

    // ── hash / value noise ────────────────────────────────
    float hash(vec2 p){
      p = fract(p * vec2(233.34, 851.73));
      p += dot(p, p + 23.45);
      return fract(p.x * p.y);
    }
    float noise(vec2 p){
      vec2 i = floor(p), f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0,0.0)), u.x),
                 mix(hash(i + vec2(0.0,1.0)), hash(i + vec2(1.0,1.0)), u.x), u.y);
    }
    float fbm(vec2 p){
      float v = 0.0, a = 0.5;
      mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
      for(int i = 0; i < 6; i++){
        v += a * noise(p);
        p = rot * p * 2.02;
        a *= 0.5;
      }
      return v;
    }

    // ── procedural stars ──────────────────────────────────
    float stars(vec2 uv, float density, float sharp){
      vec2 g = floor(uv * density);
      vec2 f = fract(uv * density) - 0.5;
      float h = hash(g);
      if (h < 0.955) return 0.0;              // sparse
      vec2 off = (vec2(hash(g + 1.3), hash(g + 7.7)) - 0.5) * 0.7;
      float d = length(f - off);
      float tw = 0.65 + 0.35 * sin(u_time * 1.4 + h * 100.0);   // twinkle
      return pow(max(0.0, 1.0 - d * sharp), 9.0) * tw;
    }

    void main(){
      vec2 uv = gl_FragCoord.xy / u_res.xy;
      vec2 st = (gl_FragCoord.xy - 0.5 * u_res.xy) / min(u_res.x, u_res.y);

      float t = u_time * 0.021;
      vec2 par = u_mouse * 0.05;

      // domain-warped nebula
      vec2 q = vec2(fbm(st * 1.6 + par + vec2(0.0, t)),
                    fbm(st * 1.6 + par + vec2(4.3, 1.7 - t)));
      vec2 r = vec2(fbm(st * 1.9 + 3.0 * q + vec2(1.7, 9.2) + t * 0.6),
                    fbm(st * 1.9 + 3.0 * q + vec2(8.3, 2.8) - t * 0.4));
      float f = fbm(st * 1.7 + 3.4 * r);

      float cloud = smoothstep(0.30, 1.05, f);
      float wisps = smoothstep(0.55, 0.95, f) * 0.8;

      // palette — deep navy → amber core → cyan rim
      vec3 deep  = vec3(0.016, 0.031, 0.062);
      vec3 navy  = vec3(0.055, 0.094, 0.180);
      vec3 amber = vec3(0.961, 0.651, 0.137);
      vec3 cyan  = vec3(0.373, 0.863, 0.847);

      vec3 col = mix(deep, navy, cloud);
      col = mix(col, cyan  * 0.55, wisps * 0.30 * smoothstep(0.2, 0.9, q.x));
      col = mix(col, amber * 0.60, pow(cloud, 2.6) * 0.42 * smoothstep(0.1, 0.8, r.y));

      // central glow behind the headline
      float glow = 1.0 - smoothstep(0.0, 0.85, length(st * vec2(1.0, 1.5)));
      col += amber * glow * glow * 0.075;
      col += cyan  * glow * 0.018;

      // starfield, three depths
      float s = stars(uv + par * 0.30, 190.0, 30.0) * 0.85
              + stars(uv + par * 0.55,  95.0, 22.0) * 0.55
              + stars(uv + par * 0.85,  46.0, 16.0) * 0.32;
      col += vec3(0.90, 0.93, 1.0) * s;

      // vertical falloff so the section edges settle into the void
      col *= smoothstep(-0.15, 0.55, uv.y) * 0.55 + 0.45;

      // subtle dithering kills banding in the dark gradients
      float d = (hash(gl_FragCoord.xy * 0.5) - 0.5) * 0.008;
      gl_FragColor = vec4(col + d, 1.0);
    }
  `;

  function compile(type, src) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      console.error('[nebula] shader:', gl.getShaderInfoLog(s));
      return null;
    }
    return s;
  }

  const vs = compile(gl.VERTEX_SHADER, VERT);
  const fs = compile(gl.FRAGMENT_SHADER, FRAG);
  if (!vs || !fs) return;

  const prog = gl.createProgram();
  gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    console.error('[nebula] link:', gl.getProgramInfoLog(prog));
    return;
  }
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  const uRes   = gl.getUniformLocation(prog, 'u_res');
  const uTime  = gl.getUniformLocation(prog, 'u_time');
  const uMouse = gl.getUniformLocation(prog, 'u_mouse');

  // Cap DPR — the shader is fill-rate bound, not detail bound.
  const DPR = Math.min(window.devicePixelRatio || 1, 1.6);
  function resize() {
    const w = Math.floor(canvas.clientWidth * DPR);
    const h = Math.floor(canvas.clientHeight * DPR);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w; canvas.height = h;
      gl.viewport(0, 0, w, h);
    }
    gl.uniform2f(uRes, canvas.width, canvas.height);
  }
  window.addEventListener('resize', resize, { passive: true });
  resize();

  let mx = 0, my = 0, tx = 0, ty = 0;
  window.addEventListener('mousemove', (e) => {
    tx = (e.clientX / window.innerWidth - 0.5) * 2;
    ty = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let visible = true, raf = 0;
  const hero = document.querySelector('.hero');
  if ('IntersectionObserver' in window && hero) {
    new IntersectionObserver(
      ([e]) => { visible = e.isIntersecting; if (visible && !raf) loop(performance.now()); },
      { threshold: 0 }
    ).observe(hero);
  }

  const start = performance.now();
  function loop(now) {
    raf = 0;
    if (!visible) return;                       // stop drawing once scrolled past
    mx += (tx - mx) * 0.045;
    my += (ty - my) * 0.045;
    gl.uniform1f(uTime, reduced ? 12.0 : (now - start) * 0.001);
    gl.uniform2f(uMouse, mx, my);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!reduced) raf = requestAnimationFrame(loop);
  }
  loop(performance.now());
})();
