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
const DUST = [];
// a camera move may never show the edge of the picture: scale up as much as the shift needs
const cover = ([s0, x0, y0, s1, x1, y1]) => { const need = (x, y) => 1.004 + Math.max(Math.abs(x) / 540, y < 0 ? -y / 1190 : y / 729);
  return [Math.max(s0, need(x0, y0)), x0, y0, Math.max(s1, need(x1, y1)), x1, y1]; };
function init() {
  const root = $('scenes');
  SCENES.forEach((s, i) => {
    s.end = i + 1 < SCENES.length ? SCENES[i + 1].start : T.duration;
    const d = document.createElement('section'); d.className = 'scene'; d.id = 's' + (i + 1);
    d.innerHTML = s.image ? `<img class="photo" src="assets/images/${s.image}"><div class="veil"></div>${s.html ? `<div class="art">${s.html}</div>` : ''}`
      : `${FLOOR}<div class="art">${s.html || ''}</div>`;
    root.appendChild(d); s.el = d; s.photo = d.querySelector('img.photo'); s.art = d.querySelector('.art');
    s.q = sel => d.querySelector(sel); s.qa = sel => [...d.querySelectorAll(sel)];
  });
  planCaptions();
  for (let i = 0; i < 34; i++) { const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    c.setAttribute('r', 2 + i % 5); c.setAttribute('fill', `rgb(var(--accent${i % 3 ? '' : '2'}))`); c.setAttribute('opacity', .18 + (i % 4) * .13);
    $('dust').appendChild(c); DUST.push([c, (i * 397) % 1080, (i * 811) % 1920, 18 + (i % 7) * 9, i]); }
}
// Captions. CAP comes from video.json "captions"; a scene may override the style with cap: 'word' | 'build' | 'phrase' | 'karaoke' | 'none'.
const CAPS = [], CAP_SIZE = { word: 160, build: 98, phrase: 74 };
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
    c.words.forEach(w => { const e = document.createElement('span'); e.textContent = c.style === 'karaoke' ? w.word : w.word.replace(/[،.؛,;:«»"]/g, ''); box.appendChild(e); });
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
  if (c.style === 'phrase') box.style.opacity = E.clamp((c.to - t) / .12);
}
window.renderAt = t => {
  t = E.clamp(t, 0, T.duration);
  $('bar').firstElementChild.style.width = 100 * t / T.duration + '%';
  for (const [c, x, y, v, i] of DUST) { c.setAttribute('cx', x + 18 * Math.sin(t * .8 + i)); c.setAttribute('cy', ((y - t * v) % 1920 + 1920) % 1920); }
  let now = SCENES[0], sweep = 0;
  SCENES.forEach((s, i) => {
    const F = .34, k = i && s.start !== DROP ? E.at(t, s.start - .1, F) : 1, out = i + 1 < SCENES.length && s.end !== DROP ? E.at(t, s.end - .1, F) : 0;
    const cut = DROP !== null && (s.start === DROP || (i + 1 < SCENES.length && s.end === DROP && t >= DROP - .1)); // no cross-fade at the drop
    if (cut && (s.start === DROP ? t < DROP : t >= DROP)) { s.el.style.visibility = 'hidden'; return; }
    const vis = k > 0 && out < 1; s.el.style.visibility = vis ? 'visible' : 'hidden';
    if (t >= s.start) { now = s; if (i && s.start !== DROP) sweep = Math.sin(E.at(t, s.start, .36) * Math.PI) * .7; }
    if (!vis) return;
    s.el.style.opacity = E.out(k); const m = i % 3, e = 1 - E.out(k);
    s.el.style.transform = m === 0 ? `scale(${1 + .06 * e})` : m === 1 ? `translateY(${90 * e}px)` : `translateX(${-90 * e}px)`;
    const lt = t - s.start, dur = s.end - s.start, p = E.clamp(lt / dur);
    if (s.photo) { const c = cover(s.cam || [1.0, 0, 0, 1.08, 0, -14]), h = i ? 0 : .05 * (1 - E.out(t / .7));
      s.photo.style.transform = `translate(${E.mix(c[1], c[4], p)}px, ${E.mix(c[2], c[5], p)}px) scale(${E.mix(c[0], c[3], p) + h})`; }
    s.qa('[data-h]').forEach(l => { const q = ((+l.dataset.h + t * .55) % 9) / 9, y = 1180 + 740 * q * q; l.setAttribute('y1', y); l.setAttribute('y2', y); l.setAttribute('stroke-opacity', .06 + .26 * q); });
    if (s.draw) s.draw(lt, s, t);
  });
  // hook -> video: the picture is pulled in while the riser climbs, then the drop hits
  let zoom = 1, shake = 0, flash = 0;
  if (DROP !== null) { const u = t - DROP, up = Math.pow(E.at(t, DROP - 1.5, 1.5), 3);
    if (u < 0) { zoom = 1 + .13 * up; shake = 7 * up; } else { zoom = 1 + .2 * Math.exp(-u * 6.5); shake = 16 * Math.exp(-u * 8); flash = u < .6 ? .92 * Math.exp(-u * 8.5) : 0; } }
  $('scenes').style.transform = `translate(${shake * Math.sin(t * 83)}px, ${shake * Math.cos(t * 97)}px) scale(${zoom})`; $('flash').style.opacity = flash;
  $('sweep').style.opacity = sweep; $('sweep').style.transform = `translateX(${E.mix(900, -900, E.at(t, now.start, .36))}px)`;
  const b = $('title').children, st = E.out(E.at(t, now.start, .36)); b[0].textContent = now.title; b[0].style.opacity = now === SCENES[0] ? 1 : st;
  b[0].style.transform = `translateY(${now === SCENES[0] ? 0 : -20 * (1 - st)}px)`; b[1].style.width = 340 * st + 'px';
  drawCaption(t);
};
