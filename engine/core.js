// Shared player. scenes.js defines window.SCENES; this file draws any moment t with window.renderAt(t).
// Everything on screen must depend on t only: no timers, no CSS animation, no Math.random.
const E = {
  clamp: (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)),
  mix: (a, b, k) => a + (b - a) * k,
  out: k => 1 - Math.pow(1 - E.clamp(k), 3),
  io: k => { k = E.clamp(k); return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; },
  back: k => { k = E.clamp(k) - 1; return 1 + 2.70158 * k * k * k + 1.70158 * k * k; },
  // progress of a move that starts at second a and lasts d
  at: (t, a, d = .5) => E.clamp((t - a) / d),
  // a soft beat that keeps an element alive after it has appeared: returns -1..1
  wave: (t, speed = 1, phase = 0) => Math.sin(t * speed * 2 * Math.PI + phase),
  // which of n items is in focus now; use it to keep moving through cards after they appear
  focus: (t, n, each = .9) => Math.floor(Math.max(0, t) / each) % n,
  // start time of a spoken word (first match at or after second `from`), so drawings land on the word
  word: (w, from = 0) => { const c = s => s.replace(/[،.؟!:؛,?;]/g, ''); const x = T.words.find(q => q.start >= from - .01 && c(q.word) === c(w));
    if (!x) throw new Error('word not in script: ' + w); return x.start; },
  // show an element: opacity, move from (x, y), scale
  show: (el, k, { x = 0, y = 40, s = .92 } = {}) => { el.style.opacity = E.clamp(k * 1.6); const b = E.back(k);
    el.style.transform = `translate(${x * (1 - b)}px, ${y * (1 - b)}px) scale(${E.mix(s, 1, b)})`; },
  // turn an SVG element around the point (x, y) of the drawing
  spin: (el, deg, x, y) => { el.style.transformBox = 'view-box'; el.style.transformOrigin = `${x}px ${y}px`; el.style.transform = `rotate(${deg}deg)`; },
  // move and scale an SVG element around its own centre
  put: (el, x = 0, y = 0, s = 1, r = 0) => { el.style.transform = `translate(${x}px, ${y}px) rotate(${r}deg) scale(${s})`; },
  // 1 on every beat of the music, falling to 0 before the next; for pulses that follow the track
  beat: t => { if (!BEAT) return 0; const u = ((t - BEAT.first) / BEAT.beat) % 1; return t < BEAT.first ? 0 : Math.exp(-u * 5); },
  // draw an SVG line, path or circle progressively; needs pathLength="1"
  draw: (el, k) => { el.style.strokeDasharray = 1; el.style.strokeDashoffset = 1 - E.clamp(k); el.style.opacity = k > 0 ? 1 : 0; },
};
// Drawing helpers. The drawing area is 1000 x 970.
const A = 'rgb(var(--accent))', B = 'rgb(var(--accent2))', X = 'rgb(var(--text))', PANEL = 'rgba(var(--panel), .92)';
const svg = inner => `<svg viewBox="0 0 1000 970" width="1000" height="970">${inner}</svg>`;
const txt = (x, y, size, t, fill = X, extra = '') => `<text x="${x}" y="${y}" font-size="${size}" text-anchor="middle" style="fill:${fill}" ${extra}>${t}</text>`;
// extra may override fill, stroke or stroke-width: box(0, 0, 400, 120, 60, `fill="${B}"`)
const box = (x, y, w, h, r = 28, extra = '') => { const d = (k, v) => new RegExp(`(^|\\s)${k}=`).test(extra) ? '' : ` ${k}="${v}"`;
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}"${d('fill', PANEL)}${d('stroke', B)}${d('stroke-width', 4)} ${extra}/>`; };
const play = (x, y, s, fill = B) => `<path d="M${x - s * .4} ${y - s * .55}L${x + s * .6} ${y}L${x - s * .4} ${y + s * .55}Z" fill="${fill}" stroke="${fill}" stroke-width="${s * .16}" stroke-linejoin="round"/>`;
const $ = id => document.getElementById(id);
const FLOOR = (() => { let s = ''; for (let i = -9; i <= 9; i++)
  s += `<line x1="${540 + i * 26}" y1="1180" x2="${540 + i * 190}" y2="1920" stroke="rgb(var(--accent))" stroke-opacity=".26" stroke-width="2"/>`;
  for (let j = 0; j < 9; j++) s += `<line data-h="${j}" x1="0" x2="1080" stroke="rgb(var(--accent2))" stroke-width="2"/>`;
  return `<svg class="floor" viewBox="0 0 1080 1920"><defs><radialGradient id="hz"><stop offset="0" stop-color="rgb(var(--accent))" stop-opacity=".4"/>
  <stop offset="1" stop-color="rgb(var(--accent))" stop-opacity="0"/></radialGradient></defs><ellipse cx="540" cy="1200" rx="900" ry="300" fill="url(#hz)"/>${s}</svg>`; })();
const LOOKS = { title: ['top', 'tag', 'none'], bar: ['top', 'bottom', 'none'], drop: ['flash', 'black', 'iris', 'shock'], space: ['aurora', 'grid', 'plain'] };
const ENTERS = ['fade', 'slide', 'rise', 'zoom', 'whip', 'iris', 'wipe', 'blur', 'light', 'cut'];
// steady pseudo-random numbers: the same n always gives the same value, so every frame can be drawn on its own
const rnd = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ---------- pictures with depth ----------
const GL = (() => {
  const cv = document.createElement('canvas'), g = cv.getContext('webgl', { preserveDrawingBuffer: true, antialias: false }); if (!g) return null;
  const sh = (t, src) => { const x = g.createShader(t); g.shaderSource(x, src); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(x)); return x; };
  const pr = g.createProgram();
  g.attachShader(pr, sh(g.VERTEX_SHADER, 'attribute vec2 p; varying vec2 v; void main(){ v = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }'));
  g.attachShader(pr, sh(g.FRAGMENT_SHADER, `precision highp float; varying vec2 v; uniform sampler2D img, dep; uniform vec4 cam; uniform vec3 par; uniform float dark, hasDepth;
    uniform vec4 lp[4]; uniform vec4 lc[4];
    void main(){ vec2 c = vec2(.5, .42), u = c + (v - c) / cam.x - cam.yz, q = u; float d = .5;
      if (hasDepth > .5) for (int i = 0; i < 2; i++) { d = texture2D(dep, q).r; q = u - par.xy * (d - .45) - (u - c) * par.z * (d - .45); }
      vec3 k = texture2D(img, clamp(q, .001, .999)).rgb;
      for (int i = 0; i < 4; i++) { if (lp[i].w <= 0.) break; vec2 w = (q - lp[i].xy) * vec2(1., 1.7778); float f = exp(-dot(w, w) / max(1e-5, lp[i].z * lp[i].z)); k += lc[i].rgb * f * lp[i].w * (.18 + k * 1.5); }
      gl_FragColor = vec4(k * dark, 1.); }`));
  g.linkProgram(pr); g.useProgram(pr);
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW);
  const at = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(at); g.vertexAttribPointer(at, 2, g.FLOAT, false, 0, 0);
  const un = {}; for (const n of ['img', 'dep', 'cam', 'par', 'dark', 'hasDepth', 'lp', 'lc']) un[n] = g.getUniformLocation(pr, n);
  g.uniform1i(un.img, 0); g.uniform1i(un.dep, 1);
  const tex = new Map(), load = (im, unit) => { g.activeTexture(g.TEXTURE0 + unit); if (tex.has(im)) { g.bindTexture(g.TEXTURE_2D, tex.get(im)); return; }
    const t = g.createTexture(); tex.set(im, t); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGB, g.RGB, g.UNSIGNED_BYTE, im);
    for (const [k, v] of [[g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE], [g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR]]) g.texParameteri(g.TEXTURE_2D, k, v); };
  return (to, im, dep, c, par, lights, dark) => { if (cv.width !== to.width) { cv.width = to.width; cv.height = to.height; } g.viewport(0, 0, cv.width, cv.height);
    load(im, 0); if (dep) load(dep, 1); g.uniform1f(un.hasDepth, dep ? 1 : 0); g.uniform4f(un.cam, c[0], c[1], c[2], 0); g.uniform3f(un.par, ...par); g.uniform1f(un.dark, dark);
    const lp = new Float32Array(16), lc = new Float32Array(16); lights.slice(0, 4).forEach((l, i) => { lp.set([l.x, l.y, l.r, l.k], i * 4); lc.set([...l.rgb, 1], i * 4); });
    g.uniform4fv(un.lp, lp); g.uniform4fv(un.lc, lc); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); const o = to.getContext('2d'); if (to.width < 400) o.filter = 'blur(2.7px)'; o.drawImage(cv, 0, 0); };
})();
// camera moves: [zoom from, x, y, zoom to, x, y, parallax x, parallax y, parallax depth-zoom]; the last three make near things travel further than far ones
const MOVES = { push: [1.03, 0, 0, 1.12, 0, -12, .004, .006, .075], pull: [1.14, 0, -10, 1.04, 0, 0, -.004, -.004, -.07], left: [1.09, 34, 0, 1.09, -34, 0, .036, 0, .012], right: [1.09, -34, 0, 1.09, 34, 0, -.036, 0, .012],
  up: [1.09, 0, 40, 1.09, 0, -40, 0, .03, .012], down: [1.09, 0, -40, 1.09, 0, 40, 0, -.03, .012], orbit: [1.07, 14, 6, 1.11, -14, -6, .03, .012, .04], still: [1.04, 0, 0, 1.05, 0, 0, .008, .004, .012] };
const cover = ([s0, x0, y0, s1, x1, y1]) => { const need = (x, y) => 1.004 + Math.max(Math.abs(x) / 540, y < 0 ? -y / 1190 : y / 729); // never show the edge of the picture
  return [Math.max(s0, need(x0, y0)), x0, y0, Math.max(s1, need(x1, y1)), x1, y1]; };
const RGB = { warm: [1, .62, .25], cold: [.45, .75, 1], white: [1, 1, 1] };
function paintPicture(to, s, lt, p, back) {
  const im = PICS[back ? s.backdrop : s.image]; if (!im) return; const dep = DEPTHS[back ? s.backdrop : s.image];
  const m = MOVES[s.move] || MOVES.push, c = cover(s.cam || m), q = back ? .5 + .5 * p : p, k = E.mix(q, E.io(q), .35), deep = s.deep === undefined ? 1 : s.deep;
  const z = E.mix(c[0], c[3], k) + (s.first && !back ? .06 * (1 - E.out(lt / .7)) : 0) + (back ? .1 : 0), sway = .0035 * Math.sin(lt * 1.1 + s.i), par = [m[6] * (k - .5) * 1.6 + sway, m[7] * (k - .5) * 1.6 + .0025 * Math.sin(lt * .8 + 2), m[8] * (k - .3)].map(v => v * deep);
  const lights = (back ? [] : s.light || []).map((l, i) => { const f = l.flicker === false ? 1 : .8 + .13 * Math.sin(lt * 9.1 + i) + .09 * Math.sin(lt * 17.3 + 2 * i) + .06 * Math.sin(lt * 5.2);
    const on = l.from ? E.at(lt + s.start, E.word(l.from, s.start) - .05, .35) : 1; return { x: l.x, y: l.y, r: l.r || .3, k: (l.power || 1) * f * on * (1 + .5 * E.beat(lt + s.start)), rgb: RGB[l.color] || RGB.warm }; });
  if (GL) GL(to, im, dep, [z, E.mix(c[1], c[4], k) / 1080, E.mix(c[2], c[5], k) / 1920], par, lights, 1);
  else { const g = to.getContext('2d'), W = to.width, H = to.height; g.setTransform(z, 0, 0, z, W * .5 * (1 - z) + E.mix(c[1], c[4], k) * W / 1080, H * .42 * (1 - z) + E.mix(c[2], c[5], k) * H / 1920); g.drawImage(im, 0, 0, W, H); g.setTransform(1, 0, 0, 1, 0, 0); }
}
// ---------- things in the air. fx: ['embers', 'dust', 'rays', 'fog', 'rain', 'snow', 'sparks', 'bokeh', 'petals'] ----------
const rgba = (name, a) => `rgba(${getComputedStyle(document.documentElement).getPropertyValue('--' + name)}, ${a})`;
const GLOW = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), q = g.createRadialGradient(32, 32, 0, 32, 32, 32); q.addColorStop(0, 'rgba(255,240,205,1)'); q.addColorStop(.16, 'rgba(255,196,110,.95)'); q.addColorStop(.45, 'rgba(255,140,50,.28)'); q.addColorStop(1, 'rgba(255,120,30,0)'); g.fillStyle = q; g.fillRect(0, 0, 64, 64); return c; })();
const AIR = {
  embers: (g, t) => { for (let i = 0; i < 46; i++) { const v = 90 + 150 * rnd(i), y = 1960 - ((t * v + rnd(i + 50) * 2000) % 2000), x = rnd(i + 90) * 1080 + 46 * Math.sin(t * (.6 + rnd(i)) + i), r = 2 + 5 * rnd(i + 7), a = (.35 + .65 * rnd(i + 3)) * (.6 + .4 * Math.sin(t * 7 + i * 3)) * E.clamp(y / 700);
    const o = g.globalAlpha; g.globalAlpha = o * a; g.drawImage(GLOW, x - r * 5, y - r * 5, r * 10, r * 10); g.globalAlpha = o; } },
  dust: (g, t) => { for (let i = 0; i < 60; i++) { const z = .3 + rnd(i), x = (rnd(i + 11) * 1200 + t * 16 * z + 40 * Math.sin(t * .4 + i)) % 1160 - 40, y = (rnd(i + 31) * 1960 - t * 12 * z + 4000) % 1960; g.fillStyle = `rgba(255, 244, 220, ${.10 + .28 * rnd(i + 5) * (.6 + .4 * Math.sin(t * 1.3 + i))})`; g.beginPath(); g.arc(x, y, 1.5 + 3.4 * z * rnd(i + 9), 0, 7); g.fill(); } },
  bokeh: (g, t) => { for (let i = 0; i < 15; i++) { const r = 40 + 90 * rnd(i), x = rnd(i + 4) * 1200 - 60 + 50 * Math.sin(t * .3 + i), y = rnd(i + 8) * 1900 - t * 14 * rnd(i + 2); g.fillStyle = rgba(i % 2 ? 'accent' : 'accent2', .05 + .07 * rnd(i + 6)); g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } },
  rays: (g, t) => { g.save(); g.filter = 'blur(16px)'; for (let i = 0; i < 5; i++) { const x = 1180 - i * 170 + 40 * Math.sin(t * .35 + i * 1.7), a = .05 + .045 * Math.sin(t * .7 + i * 2.1), q = g.createLinearGradient(x, 0, x - 700, 1500); q.addColorStop(0, `rgba(255, 236, 200, ${Math.max(0, a) * 2})`); q.addColorStop(1, 'rgba(255, 236, 200, 0)');
    g.fillStyle = q; g.beginPath(); g.moveTo(x, -40); g.lineTo(x + 90 + 30 * i, -40); g.lineTo(x - 520, 1700); g.lineTo(x - 840, 1700); g.fill(); } g.restore(); },
  fog: (g, t) => { for (let i = 0; i < 9; i++) { const x = (rnd(i) * 1700 + t * (18 + 26 * rnd(i + 3))) % 1900 - 400, y = 1150 + 620 * rnd(i + 5), r = 300 + 260 * rnd(i + 2), q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, 'rgba(210, 222, 235, .13)'); q.addColorStop(1, 'rgba(210, 222, 235, 0)'); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); } },
  rain: (g, t) => { g.lineCap = 'round'; for (let i = 0; i < 130; i++) { const z = .5 + rnd(i), y = (rnd(i + 20) * 2100 + t * 2300 * z) % 2100 - 100, x = rnd(i + 60) * 1200 - y * .08; g.strokeStyle = `rgba(200, 220, 245, ${.12 + .2 * z * rnd(i + 1)})`; g.lineWidth = 1 + 2 * z; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5 * z, y + 60 * z); g.stroke(); } },
  snow: (g, t) => { for (let i = 0; i < 90; i++) { const z = .3 + rnd(i), y = (rnd(i + 20) * 2000 + t * 130 * z) % 2000 - 40, x = rnd(i + 60) * 1080 + 50 * Math.sin(t * .9 + i); g.fillStyle = `rgba(255, 255, 255, ${.3 + .5 * rnd(i + 4)})`; g.beginPath(); g.arc(x, y, 2 + 5 * z, 0, 7); g.fill(); } },
  petals: (g, t) => { for (let i = 0; i < 26; i++) { const y = (rnd(i + 20) * 2000 + t * (90 + 80 * rnd(i))) % 2000 - 40, x = rnd(i + 60) * 1080 + 110 * Math.sin(t * .8 + i); g.save(); g.translate(x, y); g.rotate(t * (1 + rnd(i)) + i); g.scale(1, .35 + .6 * Math.abs(Math.sin(t * 1.6 + i))); g.fillStyle = rgba(i % 3 ? 'accent' : 'accent2', .75); g.beginPath(); g.ellipse(0, 0, 13, 7, 0, 0, 7); g.fill(); g.restore(); } },
  sparks: (g, t, s) => { const at = (s.sparks || { x: .5, y: .55 }); for (let i = 0; i < 40; i++) { const life = .55 + .5 * rnd(i), u = ((t + rnd(i + 8) * life) % life) / life, n = Math.floor((t + rnd(i + 8) * life) / life), a = -Math.PI * (.1 + .8 * rnd(i + n * 13)), v = 200 + 420 * rnd(i + n * 7), x = at.x * 1080 + Math.cos(a) * v * u, y = at.y * 1920 + Math.sin(a) * v * u + 520 * u * u;
    g.strokeStyle = `rgba(255, ${200 - 90 * u | 0}, ${120 - 90 * u | 0}, ${1 - u})`; g.lineWidth = 4 * (1 - u) + 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x - Math.cos(a) * 26 * (1 - u), y - (Math.sin(a) * v + 1040 * u) * .045); g.stroke(); } },
};
// ---------- a scene made of the spoken words themselves, filling the frame ----------
function bigWords(s) {
  const ws = T.words.filter(w => w.start >= s.start - .12 && w.start < s.end - .12), pages = [[]]; let rows = [];
  ws.forEach((w, i) => { const pg = pages[pages.length - 1]; if (pg.length >= 7 || (pg.length >= 3 && /[،.؟!]$/.test(pg[pg.length - 1].word))) pages.push([w]); else pg.push(w); });
  if (pages.length > 1 && pages[pages.length - 1].length < 2) { const l = pages.pop(); pages[pages.length - 1].push(...l); }
  const box = document.createElement('div'); box.className = 'words'; s.el.appendChild(box);
  s.pages = pages.map((pg, n) => { const d = document.createElement('div'); d.className = 'page'; box.appendChild(d); rows = [];
    for (const w of pg) { const l = rows[rows.length - 1], solo = keyed(w.word); if (l && !l.solo && !solo && l.w.map(x => bare(x.word)).join(' ').length + bare(w.word).length < (bare(w.word).length < 5 ? 19 : 10)) l.w.push(w); else rows.push({ solo, w: [w] }); }
    const cells = []; rows.forEach(r => { const e = document.createElement('div'); e.className = 'row' + (r.solo ? ' key' : ''); d.appendChild(e); r.w.forEach(w => { const b = document.createElement('b'); b.textContent = shown(w.word); e.appendChild(b); cells.push([b, w.start]); }); r.e = e; });
    return { d, rows, cells, from: pg[0].start - .08, to: pages[n + 1] ? pages[n + 1][0].start - .08 : 1e9 }; });
  s.fit = () => { for (const p of s.pages) { for (const r of p.rows) { let z = r.solo ? 330 : 250; r.e.style.fontSize = z + 'px'; const w = [...r.e.children].reduce((a, b) => a + b.offsetWidth, 0), room = 900 - 40 * (r.e.children.length - 1); r.e.style.fontSize = Math.min(z, z * room / w) + 'px'; } // 900: the page still grows by 5%
    const h = p.d.scrollHeight; if (h > 1260) for (const r of p.rows) r.e.style.fontSize = parseFloat(r.e.style.fontSize) * 1260 / h + 'px'; } s.fit = null; };
}
// ---------- setting up ----------
const DUST = [], PICS = {}, DEPTHS = {}, CLIPS = {};
function init() {
  const root = $('scenes'); let lastPic = null, n = 0;
  for (const [k, id] of Object.entries(IMAGES)) { PICS[k] = $(id); DEPTHS[k] = $(id + 'd'); }
  $('stage').className = `title-${LOOK.title} bar-${LOOK.bar}`;
  SCENES.forEach((s, i) => {
    s.end = i + 1 < SCENES.length ? SCENES[i + 1].start : T.duration; s.i = i; s.first = !i;
    if (s.image && !PICS[s.image]) throw new Error('picture not found: ' + s.image);
    if (s.video && !CLIPSET[s.video]) throw new Error('clip not found: ' + s.video);
    if (s.move && !MOVES[s.move]) throw new Error('unknown move ' + s.move + ': ' + Object.keys(MOVES)); if (s.enter && !ENTERS.includes(s.enter)) throw new Error('unknown enter ' + s.enter + ': ' + ENTERS);
    for (const f of s.fx || []) if (!AIR[f]) throw new Error('unknown fx ' + f + ': ' + Object.keys(AIR));
    if (s.image) lastPic = s.image; else if (s.backdrop === undefined) s.backdrop = lastPic || SCENES.map(q => q.image).find(Boolean) || null;
    if (s.image || s.backdrop) s.move = s.move || Object.keys(MOVES)[(SEED + n++ * 3) % 7];
    s.enter = s.enter || (i ? ENTERS[(SEED + i * 5) % 8] : 'cut');
    const d = document.createElement('section'); d.className = 'scene' + (s.words ? ' big-words' : ''); d.id = 's' + (i + 1); const art = s.html ? `<div class="art">${s.html}</div>` : '';
    d.innerHTML = s.image || s.video ? `<canvas class="photo" width="1080" height="1920"></canvas><div class="veil"></div>${art}`
      : (s.backdrop ? '<canvas class="back" width="180" height="320"></canvas><div class="tint"></div>' : LOOK.space === 'grid' ? FLOOR : LOOK.space === 'aurora' ? '<div class="aurora"><i></i><i></i><i></i></div>' : '') + (art || '<div class="art"></div>');
    root.appendChild(d); s.el = d; s.photo = d.querySelector('canvas.photo'); s.back = d.querySelector('canvas.back'); s.art = d.querySelector('.art');
    s.q = sel => d.querySelector(sel); s.qa = sel => [...d.querySelectorAll(sel)]; if (s.words) { s.cap = 'none'; bigWords(s); }
    s.hits = (s.punch || []).map(w => E.word(w, s.start));
  });
  planCaptions();
  for (let i = 0; i < 26; i++) { const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    c.setAttribute('r', 2 + i % 4); c.setAttribute('fill', `rgb(var(--accent${i % 3 ? '' : '2'}))`); c.setAttribute('opacity', .14 + (i % 4) * .1);
    $('dust').appendChild(c); DUST.push([c, (i * 397) % 1080, (i * 811) % 1920, 18 + (i % 7) * 9, i]); }
  const g = $('grain').getContext('2d'), im = g.createImageData(270, 480); for (let i = 0; i < im.data.length; i += 4) { const v = 255 * rnd(i * .37); im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } g.putImageData(im, 0, 0);
}
const ready = src => { const im = CLIPS[src] || (CLIPS[src] = new Image()); if (!im.src) { im.src = src; im.ok = im.decode(); } return im; };
// Captions. CAP comes from video.json "captions"; a scene may override the style with cap: 'word' | 'build' | 'phrase' | 'karaoke' | 'none'.
const CAPS = [], CAP_SIZE = { word: 160, build: 98, phrase: 74 };
const shown = w => w.replace(/(?<![\d٠-٩])[،.,:]|[،.,:](?![\d٠-٩])|[؛;«»"]/g, ''); // the point in 20.5 stays
const bare = w => w.replace(/[،.؟!:؛,?;«»"]/g, ''), keyed = w => (CAP.keys || []).some(k => bare(k) === bare(w));
function planCaptions() {
  const styleAt = t => { let s = SCENES[0]; for (const q of SCENES) if (t >= q.start - .12) s = q;
    return s.cap || (CAP.hook && DROP !== null && t < DROP - .05 ? CAP.hook : CAP.style); };
  for (const c of T.captions) {
    let words = [], style = null;
    const flush = () => { if (words.length) CAPS.push({ style, words, start: words[0].start, end: words[words.length - 1].end }); words = []; };
    c.words.forEach((w, i) => {
      const st = styleAt(w.start); if (st !== style) { flush(); style = st; }
      words.push(w); if (st !== 'word') return;
      // one word at a time; a tiny or very quick word rides with its neighbour so it can be read
      const nx = c.words[i + 1], tiny = bare(w.word).length <= 3 || w.end - w.start < .22;
      if (!(nx && tiny && words.length < 2 && !keyed(w.word) && !/[،.؟!:؛,?;]$/.test(w.word) && (bare(w.word) + bare(nx.word)).length <= 11)) flush();
    });
    flush();
  }
  CAPS.forEach((c, i) => { c.from = c.start - .06; c.to = Math.min(c.end + .35, i + 1 < CAPS.length ? CAPS[i + 1].start - .06 : 1e9); });
}
let capNow = -1;
function drawCaption(t) {
  const wrap = $('cap'), box = wrap.firstElementChild, ci = CAPS.findIndex(c => t >= c.from && t < c.to);
  const c = CAPS[ci]; box.style.opacity = !c || c.style === 'none' ? 0 : 1; if (!c || c.style === 'none') return;
  if (ci !== capNow) {
    capNow = ci; wrap.className = c.style + (CAP.font === 'title' && c.style !== 'karaoke' ? ' titlefont' : ''); box.innerHTML = '';
    c.words.forEach(w => { const e = document.createElement('span'); e.textContent = c.style === 'karaoke' ? w.word : shown(w.word); box.appendChild(e); });
    if (c.style !== 'karaoke') { // as big as it can be: one line for word, two for the others
      let size = (CAP_SIZE[c.style]) * E.clamp(CAP.scale || 1, .7, 1) * (CAP.font === 'title' ? .82 : 1); const spans = [...box.children], lines = c.style === 'word' ? 1 : 2;
      for (; size > 60; size -= 4) { spans.forEach(e => e.style.fontSize = size + 'px');
        if (Math.max(...spans.map(e => e.offsetWidth)) <= 1000 && new Set(spans.map(e => e.offsetTop)).size <= lines) break; } }
  }
  if (c.style === 'karaoke') {
    c.words.forEach((w, i) => { const next = c.words[i + 1]; box.children[i].className = t >= w.start - .03 ? (next && t >= next.start - .03 ? 'done' : 'on') : ''; });
    box.style.transform = `translateY(${14 * (1 - E.out(E.at(t, c.from, .16)))}px)`; return;
  }
  box.style.transform = 'none';
  const move = CAP.move || (c.style === 'phrase' ? 'soft' : 'pop');
  c.words.forEach((w, i) => { const e = box.children[i], from = c.style === 'build' ? w.start - .05 : c.from, u = t - from;
    e.className = keyed(w.word) ? 'key' : ''; const live = 1 + .035 * E.clamp(u / 1.2); // never frozen while it stays
    const [o, y, z] = move === 'rise' ? [u / .14, 46 * (1 - E.out(u / .24)), 1] : move === 'slam' ? [u / .06, 0, 1 + .55 * (1 - E.out(u / .15))]
      : move === 'soft' ? [u / .3, 10 * (1 - E.out(u / .4)), 1] : [u / .07, 0, E.mix(.72, 1, E.back(u / .2))];
    const el = c.style === 'word' ? box : e; // two words that share a moment move as one
    e.style.opacity = E.clamp(o); el.style.transform = `translateY(${y}px) scale(${z * (c.style === 'word' ? live : 1)})`; });
  if (c.style === 'build') { // the words already said stay in the middle: each line slides over as it grows
    const E0 = [...box.children], lines = {}; E0.forEach((e, i) => (lines[e.offsetTop] = lines[e.offsetTop] || []).push([e.offsetLeft, e.offsetLeft + e.offsetWidth, c.words[i].start, e]));
    for (const l of Object.values(lines)) { let L = 1e9, R = -1e9, x = null; const mid = 504;
      for (const [a, b, at] of l) { L = Math.min(L, a); R = Math.max(R, b); const to = mid - (L + R) / 2; x = x === null ? to : E.mix(x, to, E.out((t - at + .1) / .26)); }
      for (const [, , , e] of l) e.style.transform = `translateX(${x}px) ` + e.style.transform; } }
  if (c.style === 'phrase') box.style.opacity = E.clamp((c.to - t) / .12);
}
// how a scene comes in (e: 0 -> 1) and what it does to the one that leaves
const GO = {
  cut: (a, b, k) => { a.opacity = k >= .3 ? 1 : 0; if (b) b.opacity = k >= .3 ? 0 : 1; },
  fade: (a, b, k) => { a.opacity = E.out(k); a.transform = `scale(${1 + .05 * (1 - E.out(k))})`; },
  slide: (a, b, k, w) => { const e = E.io(k); a.transform = `translateX(${w * 1080 * (1 - e)}px)`; if (b) b.transform = `translateX(${-w * 420 * e}px)`; },
  rise: (a, b, k) => { const e = E.io(k); a.transform = `translateY(${1920 * (1 - e)}px)`; if (b) b.transform = `translateY(${-700 * e}px) scale(${1 - .08 * e})`; },
  zoom: (a, b, k) => { const e = E.io(k); a.opacity = E.clamp(k * 2.2 - .7); a.transform = `scale(${.72 + .28 * e})`; if (b) { b.transform = `scale(${1 + 1.5 * e * e})`; b.opacity = 1 - E.clamp(k * 2 - .6); } },
  whip: (a, b, k, w) => { const e = E.io(k), m = Math.sin(k * Math.PI); a.transform = `translateX(${w * 1080 * (1 - e)}px) skewX(${-w * 9 * m}deg)`; a.filter = `blur(${22 * m}px)`; if (b) { b.transform = `translateX(${-w * 1080 * e}px) skewX(${-w * 9 * m}deg)`; b.filter = a.filter; } },
  iris: (a, b, k) => { a.clipPath = `circle(${1150 * E.io(k)}px at 540px 720px)`; if (b) b.transform = `scale(${1 + .08 * k})`; },
  wipe: (a, b, k, w) => { const x = 1500 * E.io(k); a.clipPath = w > 0 ? `polygon(${1080 - x + 420}px 0, 1080px 0, 1080px 1920px, ${1080 - x}px 1920px)` : `polygon(0 0, ${x - 420}px 0, ${x}px 1920px, 0 1920px)`; },
  blur: (a, b, k) => { a.opacity = E.clamp(k * 1.8 - .5); a.filter = `blur(${26 * (1 - E.out(k))}px)`; if (b) b.filter = `blur(${26 * k}px)`; },
  light: (a, b, k) => { a.opacity = E.clamp(k * 4 - 1.5); },
};
window.renderAt = t => {
  t = E.clamp(t, 0, T.duration); const wait = [];
  $('bar').firstElementChild.style.width = 100 * t / T.duration + '%';
  let now = SCENES[0], leak = 0, next = null; const D = DROP === null ? 1e9 : DROP;
  for (const s of SCENES) if (t >= s.start) now = s;
  for (const s of SCENES) { const st = s.el.style; st.visibility = 'hidden'; st.opacity = 1; st.transform = st.filter = st.clipPath = ''; st.zIndex = s.i; }
  const F = .42, draw = s => { const lt = t - s.start, dur = s.end - s.start, p = E.clamp(lt / dur); s.el.style.visibility = 'visible';
    if (s.image) paintPicture(s.photo, s, lt, p, false);
    if (s.back) { paintPicture(s.back, s, lt, p, true); }
    if (s.video) { const c = CLIPSET[s.video], speed = Math.min(1.25, Math.max(.5, c.n / 30 / (dur + .3))), f = Math.min(c.n, 1 + Math.floor(Math.max(0, lt + .15) * 30 * speed)), im = ready(`${c.dir}/${String(f).padStart(5, '0')}.jpg`);
      const z = 1.01 + .03 * p, paint = () => { const g = s.photo.getContext('2d'); g.setTransform(z, 0, 0, z, 540 * (1 - z), 806 * (1 - z)); g.drawImage(im, 0, 0, 1080, 1920); g.setTransform(1, 0, 0, 1, 0, 0); }; if (im.done) paint(); else wait.push(im.ok.then(() => { im.done = true; paint(); })); }
    s.qa('[data-h]').forEach(l => { const q = ((+l.dataset.h + t * .55) % 9) / 9, y = 1180 + 740 * q * q; l.setAttribute('y1', y); l.setAttribute('y2', y); l.setAttribute('stroke-opacity', .06 + .26 * q); });
    s.qa('.aurora i').forEach((b, i) => { b.style.transform = `translate(${220 * Math.sin(t * .32 + i * 2.1 + SEED)}px, ${190 * Math.cos(t * .27 + i * 1.6)}px) scale(${1 + .16 * Math.sin(t * .5 + i)})`; });
    if (s.pages) { if (s.fit) s.fit(); for (const g of s.pages) { const on = t >= g.from && t < g.to; g.d.style.visibility = on ? '' : 'hidden'; if (!on) continue; g.d.style.transform = `scale(${1 + .05 * E.clamp((t - g.from) / 2.4)}) rotate(${-1.6 + .5 * E.clamp((t - g.from) / 3)}deg)`;
      for (const [b, at] of g.cells) { const u = t - at + .05; b.style.opacity = E.clamp(u / .06); b.style.transform = `scale(${1 + .8 * (1 - E.out(u / .16))})`; } } }
    else if (s.art && !s.photo) { const a = E.at(lt, 0, dur); s.art.style.transform = `translate(${6 * Math.sin(lt * .9 + s.i)}px, ${7 * Math.sin(lt * .7)}px) scale(${.985 + .03 * a})`; }
    if (s.draw) s.draw(lt, s, t); };
  draw(now); next = SCENES[now.i + 1];
  const cut = s => Math.abs(s.start - D) < .02, inn = now.i && !cut(now) ? (t - now.start + .16) / F : 1;
  if (next && !cut(next) && t >= next.start - .16) { const k = E.clamp((t - next.start + .16) / F); draw(next); GO[next.enter](next.el.style, now.el.style, k, next.i % 2 ? 1 : -1); if (next.enter === 'light') leak = Math.sin(k * Math.PI); }
  else if (inn < 1) { const prev = SCENES[now.i - 1]; draw(prev); GO[now.enter](now.el.style, prev.el.style, inn, now.i % 2 ? 1 : -1); if (now.enter === 'light') leak = Math.sin(inn * Math.PI); }
  // hook -> video: the picture is pulled in while the riser climbs, then the drop hits
  let zoom = 1, shake = 0, flash = 0, black = 0, ring = -1, hole = 1;
  if (DROP !== null) { const u = t - DROP, up = Math.pow(E.at(t, DROP - 1.5, 1.5), 3);
    if (u < 0) { zoom = 1 + .13 * up; shake = 7 * up; } else { zoom = 1 + .2 * Math.exp(-u * 6.5); shake = 16 * Math.exp(-u * 8); }
    if (LOOK.drop === 'flash' && u >= 0 && u < .6) flash = .92 * Math.exp(-u * 8.5);
    if (LOOK.drop === 'black') { if (u < 0) black = E.clamp((u + .34) / .22); else flash = u < .4 ? .3 * Math.exp(-u * 12) : 0; }
    if (LOOK.drop === 'iris') { if (u < 0 && u > -.45) hole = 1 - E.io((u + .45) / .4); else if (u >= 0 && u < .35) hole = E.out(u / .35); }
    if (LOOK.drop === 'shock') { if (u >= 0 && u < .7) { ring = u / .7; flash = .45 * Math.exp(-u * 14); } } }
  for (const h of now.hits) { const u = t - h; if (u >= 0) zoom += .07 * Math.exp(-u * 4.5) * E.clamp(u / .05); }
  $('scenes').style.transform = `translate(${shake * Math.sin(t * 83)}px, ${shake * Math.cos(t * 97)}px) scale(${zoom})`; $('scenes').style.clipPath = hole < 1 ? `circle(${1200 * hole}px at 540px 720px)` : '';
  $('flash').style.opacity = flash; $('black').style.opacity = black; $('leak').style.opacity = leak; $('leak').style.transform = `translateX(${500 * Math.sin(t * 3)}px)`;
  $('ring').style.opacity = ring < 0 ? 0 : .9 * (1 - ring); $('ring').style.transform = `scale(${.1 + 2.6 * E.out(Math.max(0, ring))})`;
  // the air
  const fx = now.fx || LOOK.fx || [], air = $('air').getContext('2d'), lt = t - now.start; air.clearRect(0, 0, 540, 960);
  if (fx.length) { air.save(); air.scale(.5, .5); air.globalAlpha = E.at(t, now.start - .1, .4); fx.forEach(f => AIR[f](air, t, now, lt)); air.restore(); }
  $('dust').style.opacity = fx.length || now.photo || LOOK.dust === false ? 0 : 1;
  for (const [c, x, y, v, i] of DUST) { c.setAttribute('cx', x + 18 * Math.sin(t * .8 + i)); c.setAttribute('cy', ((y - t * v) % 1920 + 1920) % 1920); }
  $('grain').style.transform = `translate(${-60 * rnd(Math.floor(t * 15))}px, ${-60 * rnd(Math.floor(t * 15) + 9)}px) scale(4.5)`;
  // title
  const b = $('title').children, st = E.out(E.at(t, now.start, .4)), hide = LOOK.title === 'none' || now.words || now.title === undefined || now.title === ''; b[0].textContent = now.title || ''; $('title').style.opacity = hide ? 0 : 1; b[0].style.opacity = now.first ? 1 : st;
  b[0].style.transform = LOOK.title === 'tag' ? `translateX(${now.first ? 0 : 60 * (1 - st)}px)` : `translateY(${now.first ? 0 : -20 * (1 - st)}px)`; b[1].style.width = LOOK.title === 'tag' ? '' : 340 * st + 'px'; b[1].style.height = LOOK.title === 'tag' ? 100 * st + '%' : '';
  drawCaption(t);
  if (wait.length) return Promise.all(wait).then(() => { for (const [k, im] of Object.entries(CLIPS)) if (im.done && Object.keys(CLIPS).length > 12) { delete CLIPS[k]; break; } return 0; });
};
// a thumbnail: a picture of its own or one moment of the video, with a short line across it
window.renderCover = async o => { await window.renderAt(o.t || 0); for (const id of ['cap', 'title', 'bar', 'dust', 'grain']) $(id).style.visibility = 'hidden';
  const c = $('cover'), e = c.lastElementChild, im = c.firstElementChild; c.style.display = 'block'; e.innerHTML = ''; e.style.width = o.wide + 'px'; e.style.bottom = 1920 - o.bottom + 'px';
  if (o.image) { im.src = 'assets/images/' + o.image; await im.decode(); im.style.display = 'block'; } else $('scenes').style.filter = 'contrast(1.08) saturate(1.18) brightness(1.08)';
  let size = 1e9; o.text.split('|').map(l => l.trim()).filter(Boolean).forEach((l, i) => { const d = document.createElement('div'); d.textContent = l; if (i % 2) d.className = 'key'; e.appendChild(d); let z = o.big; for (; z > 60; z -= 4) { d.style.fontSize = z + 'px'; if (d.scrollWidth <= o.wide) break; } size = Math.min(size, z); });
  return { top: e.getBoundingClientRect().top, size }; };
