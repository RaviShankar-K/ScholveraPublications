/* ══════════════════════════════════════════════════════════
   APP — rendering, reveals, filtering, detail sheet.
   ══════════════════════════════════════════════════════════ */
(function () {
  const S = window.SCHOLVERA;
  const $  = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cover = (b) => `assets/covers/${b.sku}.jpg`;
  const examOf = (id) => S.exams.find(e => e.id === id);

  /* ── boot ───────────────────────────────────────────── */
  const boot = $('#boot'), bootStatus = $('#bootStatus');
  const phases = ['calibrating instruments', 'plotting orbits', 'resolving catalogue'];
  let ph = 0;
  const phaseTimer = setInterval(() => {
    ph = (ph + 1) % phases.length;
    if (bootStatus) bootStatus.textContent = phases[ph];
  }, 460);
  window.addEventListener('load', () => {
    setTimeout(() => {
      clearInterval(phaseTimer);
      boot && boot.classList.add('done');
      document.body.classList.remove('locked');
    }, reduced ? 0 : 900);
  });
  setTimeout(() => { clearInterval(phaseTimer); boot && boot.classList.add('done'); }, 4200);

  /* ── nav + scroll progress ──────────────────────────── */
  const nav = $('#nav'), bar = $('#progressBar');
  let ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      nav && nav.classList.toggle('stuck', y > 40);
      if (bar) {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        bar.style.width = (max > 0 ? (y / max) * 100 : 0) + '%';
      }
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  onScroll();

  /* ── cursor reticle ─────────────────────────────────── */
  const ret = $('#reticle');
  if (ret && window.matchMedia('(hover:hover)').matches) {
    let rx = 0, ry = 0, dx = 0, dy = 0, running = false;
    window.addEventListener('mousemove', (e) => {
      dx = e.clientX; dy = e.clientY;
      ret.classList.add('on');
      if (!running) { running = true; requestAnimationFrame(tick); }
    }, { passive: true });
    function tick() {
      rx += (dx - rx) * 0.22; ry += (dy - ry) * 0.22;
      ret.style.transform = `translate3d(${rx}px,${ry}px,0)`;
      if (Math.abs(dx - rx) > 0.1 || Math.abs(dy - ry) > 0.1) requestAnimationFrame(tick);
      else running = false;
    }
    document.addEventListener('mouseover', (e) => {
      ret.classList.toggle('hot', !!e.target.closest('a,button,.book,.filter'));
    });
    document.addEventListener('mouseleave', () => ret.classList.remove('on'));
  }

  /* ── reveal on scroll ───────────────────────────────── */
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });
  const observe = (el) => io.observe(el);
  $$('.reveal, .reveal-lines').forEach(observe);

  /* ── hero stat counters ─────────────────────────────── */
  const counters = $$('.hero-stats dd');
  const cio = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      const el = e.target, target = +el.dataset.count;
      cio.unobserve(el);
      if (reduced) { el.textContent = target; return; }
      const dur = 1500, t0 = performance.now();
      (function step(now) {
        const p = Math.min((now - t0) / dur, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased);
        if (p < 1) requestAnimationFrame(step);
      })(t0);
    });
  }, { threshold: 0.5 });
  counters.forEach(c => cio.observe(c));

  /* ── systems ────────────────────────────────────────── */
  const sysGrid = $('#systemGrid');
  if (sysGrid) {
    const order = ['pyq', 'error', 'sprint'];
    sysGrid.innerHTML = order.map((key) => {
      const s = S.series[key];
      const n = S.books.filter(b => b.series === key).length;
      return `
        <article class="system reveal">
          <span class="sys-count">${String(n).padStart(2, '0')} vols</span>
          <div class="sys-code">${s.code}</div>
          <div class="sys-phase">${s.phase}</div>
          <h3 class="sys-name">${s.name}</h3>
          <p class="sys-blurb">${s.blurb}</p>
          <ul class="sys-pillars">${s.pillars.map(p => `<li>${p}</li>`).join('')}</ul>
        </article>`;
    }).join('');
    $$('.system', sysGrid).forEach(observe);
  }

  /* ── filters + catalogue ────────────────────────────── */
  const filters = $('#filters');
  const grid = $('#bookGrid');

  if (filters) {
    const opts = [{ id: 'all', name: 'All volumes' }].concat(
      S.exams.map(e => ({ id: e.id, name: e.name }))
    );
    filters.innerHTML = opts.map((o, i) => `
      <button class="filter" role="tab" data-filter="${o.id}"
              aria-selected="${i === 0}">${o.name}
        <span style="opacity:.5;margin-left:.4rem">${
          o.id === 'all' ? S.books.length : S.books.filter(b => b.exam === o.id).length
        }</span>
      </button>`).join('');
  }

  if (grid) {
    grid.innerHTML = S.books.map((b, i) => {
      const ex = examOf(b.exam);
      const sr = S.series[b.series];
      return `
        <button class="book" data-exam="${b.exam}" data-idx="${i}" style="transition-delay:${(i % 4) * 70}ms">
          <div class="book-frame">
            <span class="book-badge">${sr.code} · ${b.pages}pp</span>
            <img src="${cover(b)}" alt="Cover of ${b.title}" loading="lazy" width="654" height="900">
            <span class="book-sheen"></span>
          </div>
          <div class="book-meta">
            <div class="book-exam">${ex.name}</div>
            <h3 class="book-title">${b.title.replace(/^(GATE [A-Z]{2}|IIT JEE)\s/, '')}</h3>
            <div class="book-line">
              <span class="book-price">₹${b.price}</span>
              <span class="book-dot"></span>
              <span>${sr.name.split(' & ')[1] || sr.name}</span>
            </div>
          </div>
        </button>`;
    }).join('') + `
      <a class="book book-more" href="${S.brand.storefront}" target="_blank" rel="noopener">
        <div class="book-frame more-frame">
          <div class="more-inner">
            <svg viewBox="0 0 40 40" aria-hidden="true">
              <circle cx="20" cy="20" r="18" fill="none" stroke="currentColor" stroke-width="1" opacity=".35"/>
              <path d="M13 20h14M21 14l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.4"/>
            </svg>
            <span class="more-title">The full storefront</span>
            <span class="more-note">Every volume, on Pothi</span>
          </div>
        </div>
      </a>`;
    $$('.book', grid).forEach(observe);
  }

  if (filters && grid) {
    filters.addEventListener('click', (e) => {
      const btn = e.target.closest('.filter');
      if (!btn) return;
      const f = btn.dataset.filter;
      $$('.filter', filters).forEach(b => b.setAttribute('aria-selected', b === btn));
      $$('.book[data-idx]', grid).forEach((card) => {
        const show = f === 'all' || card.dataset.exam === f;
        card.classList.toggle('hide', !show);
        if (show) { card.classList.remove('in'); requestAnimationFrame(() => card.classList.add('in')); }
      });
    });
  }

  /* ── author + horizon ───────────────────────────────── */
  const bio = $('#authorBio');
  if (bio) bio.textContent = S.brand.authorBio;

  const hz = $('#horizonList');
  if (hz) {
    hz.innerHTML = S.roadmap.map((r, i) => `
      <li class="horizon-item reveal">
        <span class="hz-idx">${String(i + 1).padStart(2, '0')}</span>
        <div>
          <div class="hz-name">${r.name}</div>
          <div class="hz-note">${r.note}</div>
        </div>
        <span class="hz-status" data-s="${r.status}">${r.status}</span>
      </li>`).join('');
    $$('.horizon-item', hz).forEach(observe);
  }

  /* ── detail sheet ───────────────────────────────────── */
  const sheet = $('#sheet'), sheetBody = $('#sheetBody');
  let lastFocus = null;

  function openSheet(book) {
    const ex = examOf(book.exam);
    const sr = S.series[book.series];
    sheetBody.innerHTML = `
      <div class="sheet-head">
        <img class="sheet-cover" src="${cover(book)}" alt="Cover of ${book.title}" width="654" height="900">
        <div>
          <div class="sheet-exam">${ex.name}<br>${ex.full}</div>
          <h2 class="sheet-title" id="sheetTitle">${book.title}</h2>
          <span class="sheet-tag"><b>₹${book.price}</b> · ${book.pages}pp · System ${sr.code}</span>
        </div>
      </div>
      <p class="sheet-sub">${book.subtitle}</p>

      <div class="sheet-sys">
        <h4>System ${sr.code} — ${sr.name}</h4>
        <p>${sr.blurb}</p>
      </div>

      <dl class="sheet-spec">
        <div><dt>Price</dt><dd>₹${book.price}</dd></div>
        <div><dt>Extent</dt><dd>${book.pages} pages</dd></div>
        <div><dt>Format</dt><dd>8″ × 11″</dd></div>
        <div><dt>Binding</dt><dd>Paperback</dd></div>
        <div><dt>Interior</dt><dd>B&amp;W</dd></div>
        <div><dt>ISBN</dt><dd>${book.isbn || '—'}</dd></div>
      </dl>

      <div class="sheet-buy">
        <a class="buy-primary" href="${book.url}" target="_blank" rel="noopener">
          <span>Buy on Pothi</span><span>₹${book.price} ↗</span>
        </a>
        <div class="buy-row">
          <span class="buy-soon">Flipkart · soon</span>
          <span class="buy-soon">Amazon.in · soon</span>
        </div>
      </div>
      <p class="sheet-note">Printed on demand and dispatched in 5–7 business days. Ships within India. Free shipping on Pothi.</p>
    `;
    lastFocus = document.activeElement;
    sheet.classList.add('open');
    sheet.setAttribute('aria-hidden', 'false');
    document.body.classList.add('locked');
    const close = $('.sheet-close', sheet);
    close && close.focus();
  }

  function closeSheet() {
    sheet.classList.remove('open');
    sheet.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('locked');
    lastFocus && lastFocus.focus();
  }

  if (grid && sheet) {
    grid.addEventListener('click', (e) => {
      const card = e.target.closest('.book[data-idx]');   // the storefront tile is a real link
      if (card) openSheet(S.books[+card.dataset.idx]);
    });
    sheet.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) closeSheet(); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && sheet.classList.contains('open')) closeSheet();
      if (e.key === 'Tab' && sheet.classList.contains('open')) {
        const f = $$('a,button', sheet).filter(el => el.offsetParent !== null);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
  }

  /* ── structured data: one Book node per volume ──────── */
  try {
    const ld = {
      '@context': 'https://schema.org',
      '@type': 'ItemList',
      name: 'Scholvera catalogue',
      numberOfItems: S.books.length,
      itemListElement: S.books.map((b, i) => ({
        '@type': 'ListItem',
        position: i + 1,
        item: {
          '@type': 'Book',
          name: b.title,
          bookFormat: 'https://schema.org/Paperback',
          numberOfPages: b.pages,
          inLanguage: 'en',
          author: { '@type': 'Person', name: S.brand.author },
          publisher: { '@type': 'Organization', name: S.brand.publisher },
          ...(b.isbn ? { isbn: b.isbn } : {}),
          url: b.url,
          offers: { '@type': 'Offer', price: b.price, priceCurrency: 'INR', url: b.url,
                    availability: 'https://schema.org/InStock' }
        }
      }))
    };
    const tag = document.createElement('script');
    tag.type = 'application/ld+json';
    tag.textContent = JSON.stringify(ld);
    document.head.appendChild(tag);
  } catch (e) { /* structured data is decorative — never block render */ }

  /* ── footer readout ─────────────────────────────────── */
  const coord = $('#footCoord');
  if (coord) {
    const tick = () => {
      const d = new Date();
      coord.textContent =
        `${String(d.getUTCHours()).padStart(2,'0')}:${String(d.getUTCMinutes()).padStart(2,'0')}:${String(d.getUTCSeconds()).padStart(2,'0')} UTC · 10 VOLUMES · 5 EXAMINATIONS`;
    };
    tick(); setInterval(tick, 1000);
  }
})();
