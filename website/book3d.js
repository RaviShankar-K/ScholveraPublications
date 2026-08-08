/* ══════════════════════════════════════════════════════════
   BOOK3D — real CSS 3D objects, not mockup images.
   Each volume is built from five faces in a preserve-3d
   space. Spine depth is derived from the actual page count,
   so a 205pp workbook is visibly thicker than a 62pp one.
   ══════════════════════════════════════════════════════════ */
(function () {
  const SERIES_INK = {
    pyq:    { a: '#7C5CFF', b: '#35E1FF' },
    error:  { a: '#FF4D8D', b: '#7C5CFF' },
    sprint: { a: '#C8FF3D', b: '#35E1FF' }
  };

  // 8"x11" trim → the face is 0.727 as wide as it is tall.
  const RATIO = 654 / 900;

  /** Physical depth in px for a given extent, at a given face height. */
  function depthFor(pages, h) {
    // ~0.09mm per leaf; mapped into a readable range for the render
    const mm = Math.max(4, (pages / 2) * 0.11 + 2.2);
    // 2.8× exaggeration: true scale is too subtle to read at these sizes, but
    // the ordering and relative gaps stay faithful to the real extents.
    return Math.max(11, Math.min(46, (mm / 279) * h * 2.8));
  }

  /**
   * Build a 3D book into `host`.
   * @returns {{setAngle:(y:number,x:number)=>void, el:HTMLElement}}
   */
  function build(host, book, opts) {
    const o = Object.assign({ height: 320, cover: '', title: '', series: 'error', exam: '' }, opts || {});
    const h = o.height;
    const w = Math.round(h * RATIO);
    const d = Math.round(depthFor(book ? book.pages : 120, h));
    const ink = SERIES_INK[o.series] || SERIES_INK.error;

    host.style.setProperty('--bw', w + 'px');
    host.style.setProperty('--bh', h + 'px');
    host.style.setProperty('--bd', d + 'px');
    host.style.setProperty('--ink-a', ink.a);
    host.style.setProperty('--ink-b', ink.b);
    host.classList.add('is-built');

    // A thin volume's spine cannot carry type at a legible size — below this
    // depth it keeps the exam tab and accent bands but drops the title.
    const SPINE_TEXT_MIN_DEPTH = 16;
    const spineText = d >= SPINE_TEXT_MIN_DEPTH
      ? (o.title || '').replace(/\s*(System|The Complete Workbook.*)$/i, '').trim()
      : '';
    const examTab = d >= 13 ? (o.exam || '') : '';

    host.innerHTML = `
      <div class="b3">
        <div class="b3f b3-front">
          <img src="${o.cover}" alt="" loading="lazy" width="654" height="900">
          <span class="b3-gloss"></span>
        </div>
        <div class="b3f b3-back"></div>
        <div class="b3f b3-spine">
          ${examTab ? `<span class="b3-tab">${examTab}</span>` : ''}
          ${spineText ? `<span class="b3-spine-t">${spineText}</span>` : ''}
          <span class="b3-accent"></span>
        </div>
        <div class="b3f b3-edge"></div>
        <div class="b3f b3-top"></div>
        <div class="b3f b3-bottom"></div>
        <div class="b3f b3-reflect"><img src="${o.cover}" alt="" loading="lazy" width="654" height="900"></div>
      </div>
      <div class="b3-shadow"></div>
    `;

    const inner = host.querySelector('.b3');
    // Positive Y brings the left wall — the printed spine — toward the viewer.
    let ry = 28, rx = 6;
    function apply() { inner.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`; }
    apply();

    return {
      el: host,
      setAngle(y, x) { ry = y; rx = x; apply(); },
      get angles() { return { ry, rx }; }
    };
  }

  window.Book3D = { build, depthFor, SERIES_INK, RATIO };
})();
