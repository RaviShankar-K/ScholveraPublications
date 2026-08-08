/* ══════════════════════════════════════════════════════════
   CHROMA — rendering, scroll-driven shelf, 3D interactions.
   ══════════════════════════════════════════════════════════ */
(function () {
  const S = window.SCHOLVERA;
  const $  = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
  const fine = window.matchMedia('(hover:hover) and (pointer:fine)').matches;
  const cover = (b) => `assets/covers/${b.sku}.jpg`;
  const examOf = (id) => S.exams.find(e => e.id === id);
  const ROMAN = { pyq: 'I', error: 'II', sprint: 'III' };
  const INK = window.Book3D ? window.Book3D.SERIES_INK : {};

  /* ── reveal ─────────────────────────────────────────── */
  const io = new IntersectionObserver((es) => {
    es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: .12, rootMargin: '0px 0px -6% 0px' });
  $$('.reveal').forEach(el => io.observe(el));

  /* ── nav ────────────────────────────────────────────── */
  const nav = $('#nav');
  let tick = false;
  window.addEventListener('scroll', () => {
    if (tick) return; tick = true;
    requestAnimationFrame(() => { nav.classList.toggle('stuck', scrollY > 30); tick = false; });
  }, { passive: true });

  /* ── counters ───────────────────────────────────────── */
  const cio = new IntersectionObserver((es) => {
    es.forEach(e => {
      if (!e.isIntersecting) return;
      const el = e.target, target = +el.dataset.count;
      cio.unobserve(el);
      if (reduced) { el.textContent = target; return; }
      const t0 = performance.now(), dur = 1400;
      (function s(now) {
        const p = Math.min((now - t0) / dur, 1);
        el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(s);
      })(t0);
    });
  }, { threshold: .5 });
  $$('.hero-metrics b').forEach(b => cio.observe(b));

  /* ── hero 3D book, steered by the pointer ───────────── */
  const heroBook = $('#heroBook'), stage = $('#heroStage');
  if (heroBook && window.Book3D) {
    const flagship = S.books.find(b => b.exam === 'iit-jee') || S.books[0];
    const h = Math.min(400, Math.max(250, window.innerHeight * 0.42));
    const api = window.Book3D.build(heroBook, flagship, {
      height: h, cover: cover(flagship), title: flagship.title, series: flagship.series,
      exam: (examOf(flagship.exam) || {}).name
    });

    if (!reduced && fine) {
      let ty = 28, tx = 6, cy = 28, cx = 6, raf = 0;
      stage.addEventListener('mousemove', (e) => {
        const r = stage.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width - .5;
        const ny = (e.clientY - r.top) / r.height - .5;
        ty = 28 + nx * 40;
        tx = 6 - ny * 22;
        if (!raf) raf = requestAnimationFrame(loop);
      });
      stage.addEventListener('mouseleave', () => { ty = 28; tx = 6; if (!raf) raf = requestAnimationFrame(loop); });
      function loop() {
        raf = 0;
        cy += (ty - cy) * .09; cx += (tx - cx) * .09;
        api.setAngle(cy, cx);
        if (Math.abs(ty - cy) > .05 || Math.abs(tx - cx) > .05) raf = requestAnimationFrame(loop);
      }
      // idle drift so the object reads as dimensional before any interaction
      let idle = 0;
      (function drift(now) {
        if (raf === 0 && !stage.matches(':hover')) {
          idle = now * 0.00028;
          api.setAngle(28 + Math.sin(idle) * 6, 6 + Math.cos(idle * .8) * 3);
        }
        requestAnimationFrame(drift);
      })(0);
    }
  }

  /* ── method steps ───────────────────────────────────── */
  const steps = $('#steps');
  if (steps) {
    const data = [
      { n: '01', h: 'Track the syllabus', p: 'Every subject and topic on one dashboard, so coverage is a fact rather than a feeling.' },
      { n: '02', h: 'Analyse the PYQs', p: 'Work past papers topic by topic and record what each attempt actually revealed.' },
      { n: '03', h: 'Log every error', p: 'Sign slips, formula gaps, misreads — written down once, so they stop recurring.' },
      { n: '04', h: 'Read the mocks', p: 'Turn scores into diagnosis: which traps repeat, where the marks leak, what to fix next.' }
    ];
    steps.innerHTML = data.map(d => `
      <article class="step reveal">
        <span class="step-n">${d.n}</span>
        <h3>${d.h}</h3>
        <p>${d.p}</p>
      </article>`).join('');
    $$('.step', steps).forEach(el => io.observe(el));
  }

  /* ── system cards with foil + tilt ──────────────────── */
  const cards = $('#cards');
  if (cards) {
    cards.innerHTML = ['pyq', 'error', 'sprint'].map((k) => {
      const s = S.series[k], n = S.books.filter(b => b.series === k).length;
      const ink = INK[k] || { a: '#7c5cff', b: '#35e1ff' };
      return `
        <article class="card reveal" style="--c1:${ink.a};--c2:${ink.b}">
          <span class="card-foil"></span>
          <span class="card-count">${String(n).padStart(2, '0')} vols</span>
          <div class="card-rom">${ROMAN[k]}</div>
          <div class="card-phase">${s.phase}</div>
          <h3 class="card-name">${s.name}</h3>
          <p class="card-blurb">${s.blurb}</p>
          <ul class="card-pills">${s.pillars.map(p => `<li>${p}</li>`).join('')}</ul>
        </article>`;
    }).join('');
    $$('.card', cards).forEach((c) => {
      io.observe(c);
      if (!fine || reduced) return;
      c.addEventListener('mousemove', (e) => {
        const r = c.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        c.style.setProperty('--mx', px * 100 + '%');
        c.style.setProperty('--my', py * 100 + '%');
        c.style.transform = `rotateY(${(px - .5) * 9}deg) rotateX(${(.5 - py) * 9}deg) translateZ(0)`;
      });
      c.addEventListener('mouseleave', () => { c.style.transform = ''; });
    });
  }

  /* ── the shelf ──────────────────────────────────────── */
  const track = $('#shelfTrack'), shelf = $('#shelf'), shelfBar = $('#shelfBar');
  if (track && window.Book3D) {
    const bh = 250;
    // the floor line reads this to sit exactly at the volumes' bases
    track.parentElement.style.setProperty('--shelf-bh', bh + 'px');
    track.innerHTML = S.books.map((b, i) => {
      const ex = examOf(b.exam);
      return `
        <button class="vol" data-idx="${i}">
          <div class="book3d" data-book="${i}"></div>
          <div class="vol-meta">
            <div class="vol-exam">${ex.name} · Ed. ${ROMAN[b.series]}</div>
            <div class="vol-title">${b.title.replace(/^(GATE [A-Z]{2}|IIT JEE)\s/, '')}</div>
            <div class="vol-line"><b>₹${b.price}</b> · ${b.pages} pages</div>
          </div>
        </button>`;
    }).join('') + `
      <div class="shelf-end">
        <h3>The full storefront</h3>
        <p>Every volume, with print previews and shipping across India.</p>
        <a class="btn btn-line" href="${S.brand.storefront}" target="_blank" rel="noopener"><span>Open Pothi ↗</span></a>
      </div>`;

    $$('.book3d[data-book]', track).forEach((host) => {
      const b = S.books[+host.dataset.book];
      window.Book3D.build(host, b, {
        height: bh, cover: cover(b), title: b.title, series: b.series,
        exam: (examOf(b.exam) || {}).name
      });
    });

    /* Drive horizontal travel from vertical scroll while the section is pinned.
       The section's own height is set from the track's overflow, so the mapping
       is always 1:1 with however many volumes exist. */
    // Below this width (or with reduced motion) the shelf is a plain swipeable
    // rail instead — taking over the scroll on a phone is hostile.
    const pinned = () => window.innerWidth >= 900 && !reduced;

    function sizeShelf() {
      if (!pinned()) {
        shelf.style.height = '';
        shelf.dataset.overflow = 0;
        track.style.transform = '';
        shelf.classList.add('is-rail');
        return;
      }
      shelf.classList.remove('is-rail');
      const overflow = Math.max(0, track.scrollWidth - window.innerWidth);
      shelf.style.height = (window.innerHeight + overflow) + 'px';
      shelf.dataset.overflow = overflow;
    }
    let sraf = false;
    function moveShelf() {
      if (!pinned() || sraf) return;
      sraf = true;
      requestAnimationFrame(() => {
        sraf = false;
        const overflow = +shelf.dataset.overflow || 0;
        const r = shelf.getBoundingClientRect();
        const p = Math.min(1, Math.max(0, -r.top / (shelf.offsetHeight - window.innerHeight || 1)));
        track.style.transform = `translate3d(${-p * overflow}px,0,0)`;
        if (shelfBar) shelfBar.style.width = (p * 100) + '%';
      });
    }
    // On the rail, reflect native scroll position in the same progress bar.
    track.addEventListener('scroll', () => {
      if (pinned() || !shelfBar) return;
      const max = track.scrollWidth - track.clientWidth;
      shelfBar.style.width = (max > 0 ? (track.scrollLeft / max) * 100 : 0) + '%';
    }, { passive: true });
    // Wait for layout (fonts/images affect widths) before measuring.
    window.addEventListener('load', sizeShelf);
    window.addEventListener('resize', () => { sizeShelf(); moveShelf(); }, { passive: true });
    window.addEventListener('scroll', moveShelf, { passive: true });
    sizeShelf(); moveShelf();
    setTimeout(() => { sizeShelf(); moveShelf(); }, 600);
  }

  /* ── maker + next ───────────────────────────────────── */
  const bio = $('#makerBio');
  if (bio) bio.textContent = S.brand.authorBio;

  const ng = $('#nextGrid');
  if (ng) {
    ng.innerHTML = S.roadmap.map((r, i) => `
      <article class="nx reveal">
        <div class="nx-top">
          <span class="nx-i">${String(i + 1).padStart(2, '0')}</span>
          <span class="nx-s" data-s="${r.status}">${r.status}</span>
        </div>
        <h3>${r.name}</h3>
        <p>${r.note}</p>
      </article>`).join('');
    $$('.nx', ng).forEach(el => io.observe(el));
  }

  /* ── magnetic buttons ───────────────────────────────── */
  if (fine && !reduced) {
    $$('.magnet').forEach((el) => {
      el.addEventListener('mousemove', (e) => {
        const r = el.getBoundingClientRect();
        const x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2;
        el.style.transform = `translate(${x * .18}px, ${y * .3}px)`;
      });
      el.addEventListener('mouseleave', () => { el.style.transform = ''; });
    });
  }

  /* ── modal ──────────────────────────────────────────── */
  const modal = $('#modal'), modalBody = $('#modalBody');
  let lastFocus = null;

  function openModal(b) {
    const ex = examOf(b.exam), sr = S.series[b.series];
    modalBody.innerHTML = `
      <div class="md-stage"><div class="book3d" id="mdBook"></div></div>
      <div class="md-info">
        <div class="md-exam">${ex.name} — ${ex.full}</div>
        <h2 class="md-title" id="modalTitle">${b.title}</h2>
        <div class="md-price"><b>₹${b.price}</b><span>${b.pages} pages · System ${ROMAN[b.series]}</span></div>
        <p class="md-sub">${b.subtitle}</p>
        <div class="md-sys"><h4>System ${ROMAN[b.series]} — ${sr.name}</h4><p>${sr.blurb}</p></div>
        <dl class="md-specs">
          <div><dt>Trim</dt><dd>8×11″</dd></div>
          <div><dt>Binding</dt><dd>Paperback</dd></div>
          <div><dt>Interior</dt><dd>B&amp;W</dd></div>
          <div><dt>Extent</dt><dd>${b.pages}pp</dd></div>
          <div><dt>ISBN</dt><dd style="font-size:.72rem">${b.isbn || '—'}</dd></div>
          <div><dt>Stock</dt><dd>In stock</dd></div>
        </dl>
        <a class="md-buy" href="${b.url}" target="_blank" rel="noopener">Buy on Pothi — ₹${b.price} ↗</a>
        <div class="md-soon"><span>Flipkart · soon</span><span>Amazon.in · soon</span></div>
        <p class="md-note">Printed on demand, dispatched in 5–7 business days. Free shipping within India.</p>
      </div>`;
    if (window.Book3D) {
      window.Book3D.build($('#mdBook'), b, {
        height: 260, cover: cover(b), title: b.title, series: b.series,
        exam: (examOf(b.exam) || {}).name
      });
    }
    lastFocus = document.activeElement;
    modal.classList.add('open');
    modal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('locked');
    $('.modal-close', modal).focus();
  }
  function closeModal() {
    modal.classList.remove('open');
    modal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('locked');
    lastFocus && lastFocus.focus();
  }
  if (track && modal) {
    track.addEventListener('click', (e) => {
      const v = e.target.closest('.vol');
      if (v) openModal(S.books[+v.dataset.idx]);
    });
    modal.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) closeModal(); });
    document.addEventListener('keydown', (e) => {
      if (!modal.classList.contains('open')) return;
      if (e.key === 'Escape') closeModal();
      if (e.key === 'Tab') {
        const f = $$('a,button', modal).filter(el => el.offsetParent !== null);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
  }

  /* ── structured data ────────────────────────────────── */
  try {
    const ld = {
      '@context': 'https://schema.org', '@type': 'ItemList',
      name: 'Scholvera catalogue', numberOfItems: S.books.length,
      itemListElement: S.books.map((b, i) => ({
        '@type': 'ListItem', position: i + 1,
        item: {
          '@type': 'Book', name: b.title, bookFormat: 'https://schema.org/Paperback',
          numberOfPages: b.pages, inLanguage: 'en',
          author: { '@type': 'Person', name: S.brand.author },
          publisher: { '@type': 'Organization', name: S.brand.publisher },
          ...(b.isbn ? { isbn: b.isbn } : {}), url: b.url,
          offers: { '@type': 'Offer', price: b.price, priceCurrency: 'INR', url: b.url,
                    availability: 'https://schema.org/InStock' }
        }
      }))
    };
    const t = document.createElement('script');
    t.type = 'application/ld+json'; t.textContent = JSON.stringify(ld);
    document.head.appendChild(t);
  } catch (e) { /* decorative */ }
})();
