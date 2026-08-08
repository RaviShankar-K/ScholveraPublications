/* ══════════════════════════════════════════════════════════
   ATELIER — rendering, views, proof dialog.
   ══════════════════════════════════════════════════════════ */
(function () {
  const S = window.SCHOLVERA;
  const $  = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const cover = (b) => `assets/covers/${b.sku}.jpg`;
  const examOf = (id) => S.exams.find(e => e.id === id);
  const ROMAN = { pyq: 'I', error: 'II', sprint: 'III' };
  const pad = (n) => String(n).padStart(2, '0');

  /* ── reveal ─────────────────────────────────────────── */
  const io = new IntersectionObserver((es) => {
    es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: .12, rootMargin: '0px 0px -6% 0px' });
  const observe = (el) => io.observe(el);
  $$('.reveal').forEach(observe);

  /* ── halftone plates ────────────────────────────────── */
  const plates = [];
  function makePlate(id, sku, opts) {
    const c = $(id);
    if (!c || !window.HalftoneScreen) return;
    const h = new window.HalftoneScreen(c, Object.assign({
      src: `assets/covers/${sku}.jpg`, pitch: 6.5
    }, opts || {}));
    plates.push({ el: c, h });
    new IntersectionObserver((es, ob) => {
      es.forEach(e => { if (e.isIntersecting) { h.start(); ob.unobserve(e.target); } });
    }, { threshold: .18 }).observe(c);
  }
  makePlate('#heroPlate', 'SKU43054', { pitch: 5.2 });
  makePlate('#coloPlate', 'SKU41423', { pitch: 4.8 });

  /* ── editions ───────────────────────────────────────── */
  const edList = $('#editionList');
  if (edList) {
    edList.innerHTML = ['pyq', 'error', 'sprint'].map((k) => {
      const s = S.series[k];
      const n = S.books.filter(b => b.series === k).length;
      return `
        <article class="edition reveal">
          <div class="ed-num">${ROMAN[k]}</div>
          <div>
            <div class="ed-phase">${s.phase}</div>
            <h3 class="ed-name">${s.name}</h3>
            <div class="ed-count">${pad(n)} volumes in print</div>
          </div>
          <div>
            <p class="ed-blurb">${s.blurb}</p>
            <ul class="ed-pillars">${s.pillars.map(p => `<li>${p}</li>`).join('')}</ul>
          </div>
        </article>`;
    }).join('');
    $$('.edition', edList).forEach(observe);
  }

  /* ── filters ────────────────────────────────────────── */
  const filters = $('#filters');
  if (filters) {
    const opts = [{ id: 'all', name: 'All' }].concat(S.exams.map(e => ({ id: e.id, name: e.name })));
    filters.innerHTML = opts.map((o, i) => {
      const n = o.id === 'all' ? S.books.length : S.books.filter(b => b.exam === o.id).length;
      return `<button class="filter" data-filter="${o.id}" aria-pressed="${i === 0}">${o.name} <span style="opacity:.55">${n}</span></button>`;
    }).join('');
  }

  /* ── plates grid ────────────────────────────────────── */
  const grid = $('#plateGrid');
  if (grid) {
    grid.innerHTML = S.books.map((b, i) => {
      const ex = examOf(b.exam);
      return `
        <button class="plate" data-exam="${b.exam}" data-idx="${i}">
          <div class="plate-img">
            <span class="plate-no">${pad(i + 1)}</span>
            <img src="${cover(b)}" alt="Cover of ${b.title}" loading="lazy" width="654" height="900">
          </div>
          <div class="plate-meta">
            <div class="plate-exam">${ex.name} · Ed. ${ROMAN[b.series]}</div>
            <h3 class="plate-title">${b.title.replace(/^(GATE [A-Z]{2}|IIT JEE)\s/, '')}</h3>
            <div class="plate-line"><b>₹${b.price}</b> · ${b.pages}pp</div>
          </div>
        </button>`;
    }).join('');
    $$('.plate', grid).forEach(observe);
  }

  /* ── ledger (list view) ─────────────────────────────── */
  const ledgerBody = $('#ledgerBody');
  if (ledgerBody) {
    ledgerBody.innerHTML = S.books.map((b, i) => {
      const ex = examOf(b.exam);
      return `
        <tr data-exam="${b.exam}">
          <td class="lg-n">${pad(i + 1)}</td>
          <td class="lg-title">${b.title}</td>
          <td class="lg-mono">${ex.name}</td>
          <td class="lg-mono">${ROMAN[b.series]}</td>
          <td class="lg-mono">${b.pages}pp</td>
          <td class="lg-mono">${b.isbn || '—'}</td>
          <td class="lg-mono">₹${b.price}</td>
          <td><a class="lg-buy" href="${b.url}" target="_blank" rel="noopener">Order ↗</a></td>
        </tr>`;
    }).join('');
  }

  /* ── filtering across both views ────────────────────── */
  let currentFilter = 'all';
  function applyFilter() {
    $$('.plate', grid).forEach((c) => {
      const show = currentFilter === 'all' || c.dataset.exam === currentFilter;
      c.classList.toggle('hide', !show);
      if (show) { c.classList.remove('in'); requestAnimationFrame(() => c.classList.add('in')); }
    });
    $$('#ledgerBody tr').forEach((r) => {
      r.hidden = !(currentFilter === 'all' || r.dataset.exam === currentFilter);
    });
  }
  if (filters) {
    filters.addEventListener('click', (e) => {
      const b = e.target.closest('.filter');
      if (!b) return;
      currentFilter = b.dataset.filter;
      $$('.filter', filters).forEach(x => x.setAttribute('aria-pressed', x === b));
      applyFilter();
    });
  }

  /* ── view toggle ────────────────────────────────────── */
  const ledgerWrap = $('#ledgerWrap');
  $$('.view-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const v = btn.dataset.view;
      $$('.view-btn').forEach(b => b.setAttribute('aria-pressed', b === btn));
      if (grid) grid.hidden = v !== 'plates';
      if (ledgerWrap) ledgerWrap.hidden = v !== 'list';
    });
  });

  /* ── printer's loupe ────────────────────────────────────
     Drag the glass across a plate to inspect the original in
     full colour, the way a printer checks a proof.          */
  function addLoupe(figSel, sku) {
    const fig = $(figSel);
    if (!fig || !window.matchMedia('(hover:hover)').matches) return;
    const canvas = fig.querySelector('canvas');
    if (!canvas) return;

    const glass = document.createElement('div');
    glass.className = 'loupe';
    glass.setAttribute('aria-hidden', 'true');
    glass.style.backgroundImage = `url(assets/covers/${sku}.jpg)`;
    fig.appendChild(glass);

    const hint = document.createElement('span');
    hint.className = 'loupe-hint';
    hint.textContent = 'Loupe';
    fig.appendChild(hint);

    let raf = 0, tx = 0, ty = 0;
    fig.addEventListener('mouseenter', () => fig.classList.add('loupe-on'));
    fig.addEventListener('mouseleave', () => fig.classList.remove('loupe-on'));
    fig.addEventListener('mousemove', (e) => {
      const r = canvas.getBoundingClientRect();
      tx = e.clientX - r.left; ty = e.clientY - r.top;
      if (tx < 0 || ty < 0 || tx > r.width || ty > r.height) {
        fig.classList.remove('loupe-on'); return;
      }
      fig.classList.add('loupe-on');
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        // Cover-fit the source the same way the halftone does, then scale up.
        const ZOOM = 1.9;
        const bw = r.width * ZOOM, bh = r.height * ZOOM;
        glass.style.transform = `translate(${tx - 70}px, ${ty - 70}px)`;
        glass.style.backgroundSize = `${bw}px ${bh}px`;
        glass.style.backgroundPosition = `${-(tx * ZOOM - 70)}px ${-(ty * ZOOM - 70)}px`;
      });
    });
  }
  addLoupe('.spec-plate', 'SKU43054');
  addLoupe('.colo-plate', 'SKU41423');

  /* ── colophon + forthcoming ─────────────────────────── */
  const bio = $('#colophonBio');
  if (bio) bio.textContent = S.brand.authorBio;

  const fl = $('#forthList');
  if (fl) {
    fl.innerHTML = S.roadmap.map((r, i) => `
      <li class="forth-item reveal">
        <span class="f-idx">${pad(i + 1)}</span>
        <div><div class="f-name">${r.name}</div><div class="f-note">${r.note}</div></div>
        <span class="f-status" data-s="${r.status}">${r.status}</span>
      </li>`).join('');
    $$('.forth-item', fl).forEach(observe);
  }

  /* ── proof dialog ───────────────────────────────────── */
  const proof = $('#proof'), proofBody = $('#proofBody');
  let lastFocus = null;

  function openProof(b) {
    const ex = examOf(b.exam), sr = S.series[b.series];
    proofBody.innerHTML = `
      <div class="pf-plate">
        <img src="${cover(b)}" alt="Cover of ${b.title}" width="654" height="900">
      </div>
      <div class="pf-info">
        <div class="pf-exam">${ex.name} — ${ex.full}</div>
        <h2 class="pf-title" id="proofTitle">${b.title}</h2>
        <p class="pf-sub">${b.subtitle}</p>
        <div class="pf-ed">
          <h4>Edition ${ROMAN[b.series]} — ${sr.name}</h4>
          <p>${sr.blurb}</p>
        </div>
        <dl class="pf-specs">
          <div><dt>Price</dt><dd>₹${b.price}</dd></div>
          <div><dt>Extent</dt><dd>${b.pages}pp</dd></div>
          <div><dt>Trim</dt><dd>8×11″</dd></div>
          <div><dt>Binding</dt><dd>Paperback</dd></div>
          <div><dt>Interior</dt><dd>B&amp;W</dd></div>
          <div><dt>ISBN</dt><dd>${b.isbn || '—'}</dd></div>
        </dl>
        <a class="pf-buy" href="${b.url}" target="_blank" rel="noopener">Order on Pothi — ₹${b.price} ↗</a>
        <div class="pf-soon"><span>Flipkart · soon</span><span>Amazon.in · soon</span></div>
        <p class="pf-note">Printed on demand. Dispatched in 5–7 business days. Ships within India.</p>
      </div>`;
    lastFocus = document.activeElement;
    proof.classList.add('open');
    proof.setAttribute('aria-hidden', 'false');
    document.body.classList.add('locked');
    $('.proof-close', proof).focus();
  }
  function closeProof() {
    proof.classList.remove('open');
    proof.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('locked');
    lastFocus && lastFocus.focus();
  }
  if (grid && proof) {
    grid.addEventListener('click', (e) => {
      const c = e.target.closest('.plate');
      if (c) openProof(S.books[+c.dataset.idx]);
    });
    proof.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) closeProof(); });
    document.addEventListener('keydown', (e) => {
      if (!proof.classList.contains('open')) return;
      if (e.key === 'Escape') closeProof();
      if (e.key === 'Tab') {
        const f = $$('a,button', proof).filter(el => el.offsetParent !== null);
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
