// Reference video: 14 drawings, no photos. Times follow the words through E.word().
const W = (w, from) => E.word(w, from) - .12;
const person = (x, y, s, id) => `<g data-p="${id}"><circle cx="${x}" cy="${y - s * .75}" r="${s * .42}" fill="${B}"/><path d="M${x - s * .8} ${y + s * .75}q0-${s} ${s * .8}-${s}t${s * .8} ${s}z" fill="${A}"/></g>`;
window.SCENES = [
  { start: 0, title: 'أصعب لحظة',
    html: svg(`<g id="cam">${box(170, 260, 660, 480, 60)}<path d="M360 260l50-90h180l50 90z" fill="${PANEL}" stroke="${B}" stroke-width="4"/>
      <circle cx="500" cy="500" r="190" fill="none" stroke="${A}" stroke-width="26"/><circle id="lens" cx="500" cy="500" r="120" fill="${A}" opacity=".55"/><circle cx="455" cy="455" r="32" fill="${X}" opacity=".8"/>
      <circle id="rec" cx="745" cy="335" r="24" fill="${B}"/></g><path id="fr" d="M60 200V70h130M810 70h130v130M940 780v130H810M190 910H60V780" fill="none" stroke="${X}" stroke-width="12" stroke-linecap="round"/>`),
    draw(t, s) { E.put(s.q('#cam'), 0, 10 * E.wave(t, .5), E.mix(1.12, 1, E.out(t / .8))); E.put(s.q('#lens'), 0, 0, 1 + .16 * E.wave(t, .9));
      s.q('#rec').style.opacity = E.wave(t, 1.2) > 0 ? 1 : .15; E.put(s.q('#fr'), 0, 0, 1 + .035 * E.wave(t, .6)); } },
  { start: W('هي'), title: 'صفحة فاضية',
    html: svg(`<g id="pg">${box(150, 40, 700, 900, 50)}<rect x="230" y="140" width="540" height="26" rx="13" fill="${A}" opacity=".5"/>
      ${[0, 1, 2, 3, 4].map(i => `<rect class="ln" x="230" y="${270 + i * 110}" width="540" height="22" rx="11" fill="${B}" opacity=".25"/>`).join('')}<rect id="cur" x="744" y="235" width="14" height="92" rx="7" fill="${X}"/></g>
      <g id="qm">${txt(500, 740, 420, '؟', B)}</g>`),
    draw(t, s) { E.show(s.q('#pg'), E.at(t, 0, .6), { y: 160 }); s.q('#cur').style.opacity = E.wave(t, 1.6) > 0 ? 1 : .1;
      const q = E.at(t, 1.2, .6); s.qa('.ln').forEach((l, i) => l.style.opacity = .5 * (1 - E.at(t, .8 + i * .12, .3)));
      E.show(s.q('#qm'), q, { y: 200, s: .3 }); if (q >= 1) E.put(s.q('#qm'), 0, 14 * E.wave(t, .7), 1, 6 * E.wave(t, .45)); } },
  { start: DROP, title: 'مستنيين الإلهام',
    html: svg(`<circle cx="500" cy="485" r="430" fill="${PANEL}" stroke="${B}" stroke-width="10"/><circle id="arc" cx="500" cy="485" r="380" pathLength="1" fill="none" stroke="${A}" stroke-width="34" stroke-linecap="round"/>
      ${[...Array(12)].map((_, i) => `<rect x="490" y="150" width="20" height="${i % 3 ? 34 : 64}" rx="10" fill="${X}" style="transform-box:view-box;transform-origin:500px 485px;transform:rotate(${i * 30}deg)"/>`).join('')}
      <rect id="h" x="484" y="290" width="32" height="215" rx="16" fill="${X}"/><rect id="m" x="489" y="190" width="22" height="315" rx="11" fill="${B}"/><circle cx="500" cy="485" r="34" fill="${A}"/>`),
    draw(t, s) { E.draw(s.q('#arc'), t / (s.end - s.start)); E.spin(s.q('#arc'), -90, 500, 485); E.spin(s.q('#m'), t * 210, 500, 485); E.spin(s.q('#h'), 40 + t * 30, 500, 485); } },
  { start: W('أو'), title: 'تقليد من غير خطة',
    html: svg([2, 1, 0].map(i => `<g class="ph">${box(300, 60, 400, 800, 56, i ? 'opacity=".75"' : '')}${play(500, 400, 150, i ? A : B)}<rect x="370" y="620" width="260" height="26" rx="13" fill="${B}" opacity=".6"/><rect x="420" y="690" width="160" height="26" rx="13" fill="${B}" opacity=".35"/></g>`).join('')),
    draw(t, s) { const k = E.out(E.at(t, .25, .7)); s.qa('.ph').forEach((g, i) => { const d = [1, -1, 0][i]; E.put(g, d * (270 * k + 10 * E.wave(t, .5, i)), Math.abs(d) * 50 * k + 12 * E.wave(t, .6, i * 2), 1 - .14 * Math.abs(d) * k, d * 9 * k); }); } },
  { start: W('تقدر'), title: 'تلات خطوات سهلة',
    html: svg([1, 2, 3].map(i => `<g class="st"><rect x="${1000 - i * 320}" y="${920 - i * 230}" width="300" height="${i * 230}" rx="26" fill="${PANEL}" stroke="${B}" stroke-width="5"/>${txt(1000 - i * 320 + 150, 920 - i * 230 + 160, 150, i, i === 3 ? B : X, 'style="font-family:TitleFont"')}</g>`).join('') + `<circle id="ball" cx="0" cy="0" r="46" fill="${B}"/><path id="flag" d="M130 210V40l130 45-130 45" fill="${A}" stroke="${X}" stroke-width="10" stroke-linejoin="round"/>`),
    draw(t, s) { s.qa('.st').forEach((g, i) => E.show(g, E.at(t, .15 + i * .45, .5), { y: 300, s: 1 }));
      const go = E.clamp((t - 1.6) / 2.6) * 3, i = Math.min(2, Math.floor(go)), k = go >= 3 ? 1 : go - i; const px = q => 1150 - q * 320, py = q => 874 - q * 230;
      const b = s.q('#ball'); b.style.opacity = t > 1.6 ? 1 : 0; b.setAttribute('cx', E.mix(px(i), px(i + 1), E.io(k))); b.setAttribute('cy', E.mix(i ? py(i) : 874, py(i + 1), E.io(k)) - 210 * Math.sin(k * Math.PI) * (go < 3 ? 1 : 0) - (go >= 3 ? 40 * Math.abs(E.wave(t, .9)) : 0));
      E.show(s.q('#flag'), E.at(t, 1.5, .5), { y: -120 }); } },
  { start: W('أول'), title: '1. قناتك وجمهورك',
    html: svg(`${[0, 1, 2, 3, 4, 5].map(i => { const a = (i * 60 - 90) * Math.PI / 180; return `<path class="ln" pathLength="1" d="M500 485L${500 + 350 * Math.cos(a)} ${485 + 350 * Math.sin(a)}" stroke="${A}" stroke-width="10" fill="none"/>`; }).join('')}
      <g id="ch"><circle cx="500" cy="485" r="165" fill="${PANEL}" stroke="${B}" stroke-width="12"/>${play(500, 485, 130)}</g>${[0, 1, 2, 3, 4, 5].map(i => { const a = (i * 60 - 90) * Math.PI / 180; return person(500 + 390 * Math.cos(a), 485 + 385 * Math.sin(a), 88, i); }).join('')}`),
    draw(t, s) { E.show(s.q('#ch'), E.at(t, 0, .5), { s: .3 }); if (t > .5) E.put(s.q('#ch'), 0, 0, 1 + .06 * E.wave(t, .8)); const w = E.word('ومين') - s.start;
      s.qa('.ln').forEach((l, i) => E.draw(l, E.out(E.at(t, w - .4 + i * .13, .4)))); s.qa('[data-p]').forEach((g, i) => { const k = E.at(t, .2 + i * .08, .4); E.show(g, k, { s: .2 }); g.style.opacity = k * E.mix(.3, 1, E.at(t, w + i * .13, .3)); if (k >= 1) E.put(g, 0, 0, t > w ? (E.focus(t - w, 6, .35) === i ? 1.2 : 1) : 1 + .05 * E.wave(t, .9, i)); }); } },
  { start: W('تاني'), title: '2. خمس مشاكل',
    html: svg([1, 2, 3, 4, 5].map(i => `<g class="b">${box(20, 10 + (i - 1) * 194, 960, 170, 40)}<circle cx="880" cy="${95 + (i - 1) * 194}" r="58" fill="${A}"/>${txt(880, 95 + (i - 1) * 194 + 26, 76, i)}
      <rect class="f" x="80" y="${70 + (i - 1) * 194}" width="690" height="50" rx="25" fill="${B}" opacity=".85" style="transform-origin:100% 50%"/></g>`).join('')),
    draw(t, s) { const w = E.word('خمس') - s.start - .8; s.qa('.b').forEach((g, i) => { const k = E.at(t, .1 + i * .13, .45); E.show(g, k, { x: 240, y: 0 }); if (k >= 1 && t < w) E.put(g, 10 * E.wave(t, .7, i * .9));
        const on = t > w + 1.7 && E.focus(t - w - 1.7, 5, .5) === i; if (t >= w) E.put(g, on ? -22 : 0, 0, on ? 1.03 : 1);
        s.qa('.f')[i].style.transform = `scaleX(${E.out(E.at(t, w + .2 + i * .28, .7)) * [.95, .8, .65, .85, .55][i] * (1 + .05 * E.wave(t, .7, i))})`; }); } },
  { start: W('تالت'), title: '3. تلات أسئلة',
    html: svg(`<g id="p">${box(300, 20, 400, 250, 44)}<path d="M500 65l80 150H420z" fill="none" stroke="${B}" stroke-width="16" stroke-linejoin="round"/><path d="M500 115v45M500 185v4" stroke="${B}" stroke-width="16" stroke-linecap="round"/></g>
      ${[170, 500, 830].map(x => `<path class="ln" pathLength="1" d="M500 280C500 420 ${x} 380 ${x} 510" stroke="${A}" stroke-width="12" fill="none"/>`).join('')}${[830, 500, 170].map(x => `<g class="q">${box(x - 150, 520, 300, 420, 44)}${txt(x, 830, 300, '؟', B)}</g>`).join('')}`),
    draw(t, s) { const w = E.word('يقسم') - s.start, up = E.io(E.at(t, w - .55, .6)), k0 = E.back(E.at(t, .05, .45)); s.q('#p').style.opacity = k0; // big in the middle, then moves up and splits
      E.put(s.q('#p'), 0, 330 * (1 - up), E.mix(2.2 * k0, 1, up) + .04 * E.wave(t, 1));
      s.qa('.ln').forEach((l, i) => E.draw(l, E.io(E.at(t, w + i * .12, .6)))); s.qa('.q').forEach((g, i) => { const k = E.at(t, w + .55 + i * .3, .5); E.show(g, k, { y: 180 }); if (k >= 1) E.put(g, 0, 16 * E.wave(t, .7, i * 1.6)); }); } },
  { start: W('وكل'), title: 'كل سؤال فيديو',
    html: svg([830, 500, 170].map(x => `<g class="c">${box(x - 152, 130, 304, 640, 46)}<g class="a">${txt(x, 560, 300, '؟', X)}</g><g class="v">${play(x, 430, 130)}<rect x="${x - 100}" y="620" width="200" height="22" rx="11" fill="${A}"/></g></g>`).join('') + `<rect id="u" x="20" y="850" width="960" height="60" rx="30" fill="${A}" style="transform-origin:100% 50%"/>`),
    draw(t, s) { s.qa('.c').forEach((g, i) => { const k = E.at(t, .45 + i * .4, .5), c = Math.cos(k * Math.PI); g.style.transform = `translateY(${14 * E.wave(t, .6, i)}px) scaleX(${Math.max(.03, Math.abs(c))})`;
        s.qa('.a')[i].style.opacity = k < .5 ? 1 : 0; s.qa('.v')[i].style.opacity = k < .5 ? 0 : 1; }); s.q('#u').style.transform = `scaleX(${E.out(t / 2.2)})`; } },
  { start: W('يعني'), title: 'مثال: تعلم الإنجليزي',
    html: svg(['C', 'B', 'A'].map((l, i) => `<g class="k">${box(270, 110, 460, 640, 50)}<text x="500" y="560" font-size="380" text-anchor="middle" style="font-family:TitleFont;fill:${i === 2 ? B : A}">${l}</text></g>`).join('') + `<path id="w" pathLength="1" d="M60 890q110-90 220 0t220 0 220 0 220 0" fill="none" stroke="${B}" stroke-width="14" stroke-linecap="round"/>`),
    draw(t, s) { const k = E.out(E.at(t, .2, .7)); s.qa('.k').forEach((g, i) => E.put(g, [270, -270, 0][i] * k, (i < 2 ? 40 * k : 0) + 14 * E.wave(t, .6, i * 2), i < 2 ? 1 - .1 * k : 1, [10, -10, 0][i] * k + 2 * E.wave(t, .4, i))); E.draw(s.q('#w'), E.io(E.at(t, .5, 1.8))); } },
  { start: W('مشكلة', 37), title: 'مثال: نسيان الكلمات',
    html: svg(`<path d="M500 60c-240 0-400 150-400 370 0 150 70 230 130 300 40 50 40 110 40 170h360v-110h110c70 0 90-40 90-100v-90l80-30c30-10 30-40 10-70l-70-120C840 190 720 60 500 60z" fill="${PANEL}" stroke="${B}" stroke-width="10" stroke-linejoin="round"/>
      ${[[330, 300], [560, 240], [450, 420], [640, 420], [300, 520], [520, 580]].map(([x, y], i) => `<g class="w"><rect x="${x - 95}" y="${y - 44}" width="190" height="88" rx="30" fill="${i % 2 ? A : B}"/><rect x="${x - 55}" y="${y - 10}" width="110" height="20" rx="10" fill="rgb(var(--bg))"/></g>`).join('')}`),
    draw(t, s) { const w = E.word('نسيان') - s.start; s.qa('.w').forEach((g, i) => { const k = E.at(t, .1 + i * .08, .35), o = E.io(E.at(t, w + .35 + i * .32, 1.1)); g.style.opacity = k * (1 - o); E.put(g, 40 * o + 8 * E.wave(t, .8, i), -330 * o + 8 * E.wave(t, .7, i * 2), E.back(k) * (1 - .4 * o), 26 * o * (i % 2 ? 1 : -1)); }); } },
  { start: W('ليه'), title: 'تلات فيديوهات',
    html: svg(['ليه بننسى؟', 'الكلمة بصورة', 'قبل النوم'].map((l, i) => `<g class="r">${box(10, 10 + i * 325, 980, 295, 46)}<rect x="690" y="${50 + i * 325}" width="260" height="215" rx="30" fill="${A}"/>${play(820, 157 + i * 325, 80, 'rgb(var(--text))')}${txt(355, 185 + i * 325, 84, l)}<rect class="g" x="60" y="${240 + i * 325}" width="580" height="16" rx="8" fill="${B}" style="transform-origin:100% 50%"/></g>`).join('')),
    draw(t, s) { ['ليه', 'طريقة', 'وأحسن'].map(q => E.word(q, 41) - s.start).forEach((w, i, all) => { const g = s.qa('.r')[i], k = E.at(t, w - .08, .5); E.show(g, k, { x: -260, y: 0 }); const on = t > w + .4 && t < (all[i + 1] ?? 99); if (k >= 1) E.put(g, 0, 0, on ? 1.025 + .015 * E.wave(t, .9) : .97);
        s.qa('.g')[i].style.transform = `scaleX(${E.clamp((t - w) / ((all[i + 1] ?? s.end - s.start) - w))})`; }); } },
  { start: W('كده'), title: 'خمستاشر فكرة',
    html: svg([...Array(15)].map((_, i) => { const x = 1000 - 190 - (i % 5) * 202, y = 330 + Math.floor(i / 5) * 215; return `<g class="c">${box(x, y, 182, 195, 32)}<path class="k" pathLength="1" d="M${x + 45} ${y + 100}l35 38 60-75" fill="none" stroke="${B}" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/></g>`; }).join('') + `<text id="n" x="500" y="262" font-size="240" text-anchor="middle" style="font-family:TitleFont;fill:${B}">0</text>`),
    draw(t, s) { const w = E.word('خمستاشر') - s.start, n = Math.round(15 * E.clamp((t - .5) / (w + .5))); s.q('#n').textContent = n; E.put(s.q('#n'), 0, 0, 1 + .05 * E.wave(t, 1.1));
      s.qa('.c').forEach((g, i) => { E.show(g, E.at(t, i * .025, .3), { s: .6 }); E.draw(s.qa('.k')[i], i < n ? 1 : 0); if (t > w + 1) E.put(g, 0, 12 * E.wave(t, .8, i * .4)); }); } },
  { start: W('قبل', 51), title: 'قبل ما تصور',
    html: svg(`${box(90, 340, 820, 560, 44)}<g id="top"><rect x="90" y="190" width="820" height="130" rx="26" fill="${B}"/>${[0, 1, 2, 3].map(i => `<path d="M${150 + i * 200} 320l80-130h90l-80 130z" fill="rgb(var(--bg))"/>`).join('')}</g><path id="ok" pathLength="1" d="M330 630l120 130 230-270" fill="none" stroke="${B}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>`),
    draw(t, s) { E.spin(s.q('#top'), 16 * (1 - E.back(E.at(t, .1, .4))) + 1.5 * E.wave(t, .8), 110, 320); E.draw(s.q('#ok'), E.io(E.at(t, .35, .6))); } },
  // the last scene: one request, said and written, on screen for 3 to 5 seconds
  { start: W('إنت'), title: 'دورك', cap: 'none',
    html: svg(`${box(20, 60, 960, 760, 60)}<g id="q">${txt(500, 330, 110, 'بتقف عند')}${txt(500, 480, 110, 'أنهي خطوة؟')}</g><g id="c"><rect x="110" y="590" width="780" height="150" rx="75" fill="${A}"/>${txt(500, 688, 62, 'اكتب لي في الكومنتات')}</g>`),
    draw(t, s) { E.show(s.q('#q'), E.at(t, .05, .4), { s: .8 }); E.show(s.q('#c'), E.at(t, .5, .4), { y: 60 }); if (t > 1) E.put(s.q('#c'), 0, 8 * E.wave(t, 1), 1 + .03 * E.wave(t, 1)); } },
];
