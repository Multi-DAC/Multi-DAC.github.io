/* multidac.org — the Atlas field.
 *
 * A chart of the Mandelbrot set drawn live in one WebGL fragment shader, as an atlas would draw a coast:
 *   - the sea is the set's exterior, ruled by its own conformal graticule: equipotential lines (latitude) and
 *     external rays (meridians, which fork in two every time they cross a band toward the coast);
 *   - the coast is the boundary itself, found by the distance estimate;
 *   - the land is the interior, left dark: the stillness.
 * The works are places on it: <li class="place" data-re data-im> elements, positioned here from the same camera
 * the shader uses, so a label always sits on its coordinate.
 *
 * Rules this file keeps (DESIGN.md, "Motion"):
 *   - Nothing waits for it. The page is complete HTML before this runs; without WebGL the still image stays.
 *   - prefers-reduced-motion, the page's own "Hold still" switch, a hidden tab, or the chart scrolled out of view:
 *     no animation loop runs. Reduced motion and "hold still" get one rendered frame: a still image of the field.
 *   - The frame budget is measured, not assumed: resolution steps down until frames land, then the frame rate halves.
 *   - A hovered or focused place zooms the chart about its own marker, so the thing under the pointer never moves.
 */
(function () {
  'use strict';

  var hero = document.querySelector('[data-atlas]');
  if (!hero) return;
  var frame = hero.querySelector('.atlas-frame');
  var places = Array.prototype.slice.call(hero.querySelectorAll('.place'));
  var toggle = hero.querySelector('.atlas-hold');
  var scaleBar = hero.querySelector('.atlas-scale');

  var canvas = document.createElement('canvas');
  canvas.className = 'atlas-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  var gl = null;
  try {
    var opts = { antialias: false, alpha: false, depth: false, stencil: false, preserveDrawingBuffer: false, powerPreference: 'low-power' };
    gl = canvas.getContext('webgl', opts) || canvas.getContext('experimental-webgl', opts);
  } catch (e) { gl = null; }
  if (!gl) { hero.classList.add('atlas-nogl'); return; }

  // ------------------------------------------------------------------------------------------------ the shader
  var VERT = 'attribute vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }';
  var FRAG = [
    'precision highp float;',
    'uniform vec2 uO; uniform vec2 uDx; uniform vec2 uDy;',
    'uniform float uPx;    // complex units per device pixel',
    'uniform float uK;     // device pixels per CSS pixel (line widths are set in CSS pixels)',
    'uniform float uT;     // the equipotentials flow outward by this phase',
    'uniform float uGlow;  // the coast breathes',
    'uniform float uIter;',
    'uniform float uH;     // canvas height in device px (the vignette)',
    'const float TAU = 6.28318530718;',
    '',
    'float lineAA(float d, float w) { return 1.0 - smoothstep(w, w + 1.0, d); }',
    '',
    'void main() {',
    '  vec2 c = uO + gl_FragCoord.x * uDx + gl_FragCoord.y * uDy;',
    '  vec3 deep = vec3(0.027, 0.031, 0.047);',
    '  float xq = c.x - 0.25;',
    '  float q = xq * xq + c.y * c.y;',
    '  bool inner = q * (q + xq) <= 0.25 * c.y * c.y || (c.x + 1.0) * (c.x + 1.0) + c.y * c.y <= 0.0625;',
    '  vec2 z = vec2(0.0); vec2 dz = vec2(0.0);',
    '  float n = 0.0; float r2 = 0.0; bool esc = false;',
    '  if (!inner) {',
    '    for (int i = 0; i < 600; i++) {',
    '      if (float(i) >= uIter) break;',
    '      dz = 2.0 * vec2(z.x * dz.x - z.y * dz.y, z.x * dz.y + z.y * dz.x) + vec2(1.0, 0.0);',
    '      z = vec2(z.x * z.x - z.y * z.y, 2.0 * z.x * z.y) + c;',
    '      r2 = dot(z, z);',
    '      if (r2 > 1.0e8) { esc = true; break; }',
    '      n += 1.0;',
    '    }',
    '  }',
    '  vec3 col;',
    '  if (!esc) {',
    '    col = vec3(0.016, 0.015, 0.019);              // the land: the stillness',
    '  } else {',
    '    float r = sqrt(r2);',
    '    float lz = log(r);                            // log|z|',
    '    float nu = n + 1.0 - log2(lz);                // smooth escape count',
    '    float dzl = length(dz);',
    '    float dpx = 0.5 * r * lz / dzl / uPx / uK;    // distance to the coast, CSS px',
    '    float gnu = dzl / (r * lz * 0.693147) * uPx * uK;   // nu per CSS px',
    '    float garg = dzl / r / TAU * uPx * uK;              // turns of arg(z) per CSS px',
    '',
    '    // the shallows: a soft tint that deepens away from the coast',
    '    float shallow = exp(-dpx / 70.0);',
    '    col = mix(deep, vec3(0.055, 0.082, 0.118), 0.85 * shallow);',
    '',
    '    // latitude: equipotentials, two to a band, every fourth an index line (as a survey map draws them)',
    '    float e = nu * 2.0 - uT;',
    '    float fe = fract(e);',
    '    float de = min(fe, 1.0 - fe) / max(gnu * 2.0, 1e-6);',
    '    float idx = step(mod(floor(e + 0.5), 4.0), 0.5);',
    '    float fadeE = 1.0 - smoothstep(0.10, 0.30, gnu * 2.0);',
    '    float le = lineAA(de, mix(0.35, 0.6, idx)) * fadeE;',
    '    col += le * mix(vec3(0.16, 0.21, 0.27), vec3(0.30, 0.36, 0.42), idx);',
    '',
    '    // meridians: external rays, 24 to a turn of arg(z_n); the odd ones are new in this band and fade in',
    '    float a = atan(z.y, z.x) / TAU * 24.0;',
    '    float fa = fract(a);',
    '    float da = min(fa, 1.0 - fa) / max(garg * 24.0, 1e-6);',
    '    float odd = mod(floor(a + 0.5), 2.0);',
    '    float band = fract(nu + log2(log(1.0e4)));',
    '    float born = mix(1.0, smoothstep(0.0, 0.55, band), odd);',
    '    float fadeA = 1.0 - smoothstep(0.08, 0.26, garg * 24.0);',
    '    float la = lineAA(da, 0.3) * fadeA * born;',
    '    col += la * vec3(0.13, 0.17, 0.22);',
    '',
    '    // the coast: the boundary line, and an ember glow that breathes',
    '    float coast = 1.0 - smoothstep(0.0, 0.9, dpx);',
    '    float glow = exp(-dpx / 6.0) * uGlow;',
    '    col += glow * vec3(0.22, 0.12, 0.05);',
    '    col = mix(col, vec3(0.86, 0.82, 0.74), coast * 0.62);',
    '  }',
    '  gl_FragColor = vec4(col, 1.0);',
    '}'
  ].join('\n');

  function shader(type, src) {
    var s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { throw new Error(gl.getShaderInfoLog(s)); }
    return s;
  }
  var prog;
  try {
    prog = gl.createProgram();
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, VERT));
    gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  } catch (e) {
    if (window.console) console.warn('atlas: shader failed, keeping the still', e);
    hero.classList.add('atlas-nogl');
    return;
  }
  gl.useProgram(prog);
  var buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {};
  ['uO', 'uDx', 'uDy', 'uPx', 'uK', 'uT', 'uGlow', 'uIter', 'uH'].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

  hero.insertBefore(canvas, hero.firstChild);

  // ------------------------------------------------------------------------------------------------ the camera
  // c = center + s * R(theta) * (x - cx, cy - y), with (x, y) in CSS px of the hero box (y down).
  // Landscape: theta = 0, the antenna points left. Portrait: theta = 90 degrees, the antenna points up.
  var M_RE = [-2.02, 0.49], M_IM = [-1.17, 1.17];
  var view = hero.getAttribute('data-view');
  view = view ? view.split(',').map(parseFloat) : null;
  var W = 0, H = 0, k = 1, quality = 1;
  var base = { re: -0.75, im: 0, s: 0.004, th: 0, cx: 0, cy: 0 };
  var cam = { re: 0, im: 0, s: 0, th: 0 };

  function layout() {
    var r = hero.getBoundingClientRect();
    W = Math.max(1, Math.round(r.width));
    H = Math.max(1, Math.round(r.height));
    var f = frame ? frame.getBoundingClientRect() : r;
    var fx = f.left - r.left, fy = f.top - r.top, fw = Math.max(40, f.width), fh = Math.max(40, f.height);
    var portrait = fh > fw * 1.12;
    // compact: seven full labels do not fit round a small plate, so the plate carries numbered markers and the
    // numbered legend below it carries the words (the way a printed atlas keys a crowded plate)
    hero.classList.toggle('atlas-compact', portrait || fw < 600);
    var spanRe = M_RE[1] - M_RE[0], spanIm = M_IM[1] - M_IM[0];
    var s, th;
    if (portrait) { th = Math.PI / 2; s = Math.max(spanIm / fw, spanRe / fh); }
    else { th = 0; s = Math.max(spanRe / fw, spanIm / fh); }
    base.th = th;
    base.s = s;
    base.re = (M_RE[0] + M_RE[1]) / 2;
    base.im = 0;
    base.cx = fx + fw / 2;
    base.cy = fy + fh / 2;
    if (view) {
      // a fixed view (the insets, tools/insets.py): "re,im,width[,degrees]", centred in the box
      base.re = view[0]; base.im = view[1]; base.s = view[2] / W; base.th = (view[3] || 0) * Math.PI / 180;
      base.cx = W / 2; base.cy = H / 2;
    }
    hero.classList.toggle('atlas-portrait', portrait);
    places.forEach(function (p) { p.setAttribute('data-at', p.getAttribute('data-side') || 'n'); });
    resize();
  }

  function resize() {
    var dpr = window.devicePixelRatio || 1;
    // a pixel budget, then the measured quality factor on top of it
    var want = Math.min(dpr, 2) * quality;
    var budget = 2.2e6;
    if (W * H * want * want > budget) want = Math.sqrt(budget / (W * H));
    k = Math.max(0.35, want);
    var cw = Math.round(W * k), ch = Math.round(H * k);
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    k = cw / W;
    gl.viewport(0, 0, cw, ch);
  }

  function toScreen(re, im) {
    var dr = (re - cam.re) / cam.s, di = (im - cam.im) / cam.s;
    var c = Math.cos(-cam.th), s = Math.sin(-cam.th);
    var vx = dr * c - di * s, vy = dr * s + di * c;
    return { x: base.cx + vx, y: base.cy - vy };
  }

  // ------------------------------------------------------------------------------------------------ motion state
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var held = false;
  try { held = localStorage.getItem('atlas.hold') === '1'; } catch (e) { /* private mode */ }
  var fixedStill = hero.hasAttribute('data-still');
  function still() { return fixedStill || held || (mq && mq.matches); }

  var t0 = performance.now(), last = t0, phase = 0, drift = 0;
  var zoom = { place: null, f: 1, target: 1, anchor: null };
  var running = false, visible = true, onscreen = true, raf = 0;
  var frameEMA = 16.7, slowFrames = 0, fastFrames = 0, skip = false, tick = 0;

  function draw() {
    // the camera: the base fit, a slow drift (stopped while a place is held), and the zoom about a place
    var dx = 0, dy = 0, ds = 1;
    if (!still()) {
      dx = Math.sin(drift * 0.011) * 0.018 + Math.sin(drift * 0.0047) * 0.012;
      dy = Math.cos(drift * 0.0083) * 0.014;
      ds = 1 + Math.sin(drift * 0.006) * 0.025;
    }
    cam.th = base.th;
    cam.s = base.s * ds;
    cam.re = base.re + dx * (M_RE[1] - M_RE[0]) * 0.3;
    cam.im = base.im + dy * (M_IM[1] - M_IM[0]) * 0.3;
    if (zoom.f > 1.0001 && zoom.anchor) {
      // keep the place's own point fixed on screen while the scale shrinks around it
      var a = zoom.anchor, pre = toScreen(a.re, a.im);
      cam.s = cam.s / zoom.f;
      var px = pre.x - base.cx, py = base.cy - pre.y;
      var c = Math.cos(cam.th), s = Math.sin(cam.th);
      cam.re = a.re - cam.s * (px * c - py * s);
      cam.im = a.im - cam.s * (px * s + py * c);
    }
    // uniforms: c = O + fx * Dx + fy * Dy over device pixels, origin bottom left
    var sp = cam.s / k, ct = Math.cos(cam.th), st = Math.sin(cam.th);
    var ox = -base.cx, oy = -(H - base.cy);
    gl.uniform2f(U.uDx, sp * ct, sp * st);
    gl.uniform2f(U.uDy, -sp * st, sp * ct);
    gl.uniform2f(U.uO, cam.re + cam.s * (ox * ct - oy * st), cam.im + cam.s * (ox * st + oy * ct));
    gl.uniform1f(U.uPx, sp);
    gl.uniform1f(U.uK, k);
    gl.uniform1f(U.uT, phase);
    gl.uniform1f(U.uGlow, still() ? 0.9 : 0.82 + 0.18 * Math.sin(drift * 0.05));
    // iterations follow the absolute scale: deep views need far more before the near-coast sea escapes
    var zl = Math.log(0.0035 / cam.s) / Math.LN2;
    gl.uniform1f(U.uIter, Math.min(600, 170 + 62 * Math.max(0, zl)));
    gl.uniform1f(U.uH, canvas.height);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    placeLabels();
  }

  function placeLabels() {
    for (var i = 0; i < places.length; i++) {
      var p = places[i];
      var pt = toScreen(p._re, p._im);
      var out = pt.x < -40 || pt.y < -40 || pt.x > W + 40 || pt.y > H + 40;
      p.style.transform = 'translate3d(' + pt.x.toFixed(1) + 'px,' + pt.y.toFixed(1) + 'px,0)';
      p.classList.toggle('off', out);
    }
    if (scaleBar) {
      // the scale bar: 0.5 in the complex plane, in CSS px at the current scale
      var len = 0.5 / cam.s, label = '0.5';
      if (len > 220) { len = 0.1 / cam.s; label = '0.1'; }
      if (len > 220) { len = 0.01 / cam.s; label = '0.01'; }
      scaleBar.style.setProperty('--len', len.toFixed(1) + 'px');
      scaleBar.setAttribute('data-label', label);
    }
  }

  function loop(now) {
    raf = 0;
    if (!running) return;
    var dt = Math.min(100, now - last);
    last = now;
    // measure: an EMA of the frame interval; step the resolution down when frames are late, up when there is room
    frameEMA += (dt - frameEMA) * 0.08;
    tick++;
    if (tick > 20) {
      if (frameEMA > 20.5) { slowFrames++; fastFrames = 0; } else if (frameEMA < 17.6) { fastFrames++; slowFrames = 0; }
      if (slowFrames > 24) {
        slowFrames = 0; tick = 0;
        if (quality > 0.5) { quality = Math.max(0.5, quality * 0.8); resize(); }
        else skip = true;                                  // last step: every other frame (30 fps)
      } else if (fastFrames > 240 && (quality < 1 || skip)) {
        fastFrames = 0; tick = 0;
        if (skip) skip = false; else { quality = Math.min(1, quality * 1.12); resize(); }
      }
    }
    var dts = dt / 1000;
    phase += dts * 0.09;
    if (!zoom.place) drift += dts * 10;
    // ease the zoom toward its target
    var zt = zoom.target, zf = zoom.f;
    zoom.f = zf + (zt - zf) * (1 - Math.exp(-dts * 2.6));
    if (Math.abs(zoom.f - zt) < 0.001) zoom.f = zt;
    if (zoom.f === 1 && !zoom.place) zoom.anchor = null;
    window.__atlas.frames++;
    window.__atlas.ema = frameEMA;
    if (!(skip && (tick & 1))) draw();
    raf = requestAnimationFrame(loop);
  }

  function setRunning() {
    var go = !still() && visible && onscreen;
    if (go && !running) {
      running = true;
      last = performance.now();
      if (!raf) raf = requestAnimationFrame(loop);
    } else if (!go && running) {
      running = false;
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
    }
    if (!go) {
      if (still()) { zoom.f = 1; zoom.target = 1; zoom.place = null; zoom.anchor = null; }
      draw();                                              // the still image of the field
    }
    hero.classList.toggle('atlas-still', still());
    if (toggle) {
      toggle.setAttribute('aria-pressed', held ? 'true' : 'false');
      toggle.textContent = held ? 'Let it move' : 'Hold still';
      toggle.hidden = !!(mq && mq.matches);                // the system setting already holds it
    }
    window.__atlas.running = running;
  }

  // ------------------------------------------------------------------------------------------------ places
  places.forEach(function (p) {
    p._re = parseFloat(p.getAttribute('data-re'));
    p._im = parseFloat(p.getAttribute('data-im'));
    var a = p.querySelector('a');
    function enter() {
      if (still()) return;
      zoom.place = p;
      zoom.anchor = { re: p._re, im: p._im };
      zoom.target = parseFloat(p.getAttribute('data-zoom') || '3');
      hero.classList.add('atlas-zooming');
      places.forEach(function (o) { o.classList.toggle('dim', o !== p); });
      setRunning();
    }
    function leave() {
      if (zoom.place !== p) return;
      zoom.place = null;
      zoom.target = 1;
      hero.classList.remove('atlas-zooming');
      places.forEach(function (o) { o.classList.remove('dim'); });
    }
    if (a) {
      a.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') enter(); });
      a.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') leave(); });
      a.addEventListener('focus', enter);
      a.addEventListener('blur', leave);
    }
  });

  if (toggle) {
    toggle.addEventListener('click', function () {
      held = !held;
      try { localStorage.setItem('atlas.hold', held ? '1' : '0'); } catch (e) { /* private mode */ }
      setRunning();
    });
  }
  if (mq) {
    var onMq = function () { setRunning(); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }
  document.addEventListener('visibilitychange', function () { visible = !document.hidden; setRunning(); });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (es) { onscreen = es[0].isIntersecting; setRunning(); }, { threshold: 0 }).observe(hero);
  }
  var rt = 0;
  window.addEventListener('resize', function () {
    clearTimeout(rt);
    rt = setTimeout(function () { layout(); if (!running) draw(); }, 60);
  });
  canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); running = false; hero.classList.add('atlas-nogl'); });

  window.__atlas = { frames: 0, ema: 0, running: false, quality: function () { return { quality: quality, k: k, skip: skip, w: canvas.width, h: canvas.height }; } };
  layout();
  hero.classList.add('atlas-live');
  setRunning();
  if (!running) draw();
})();
