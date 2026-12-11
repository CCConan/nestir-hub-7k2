// 影像實驗室 — 逐張載入（最多 3 條），入到畫面才播，離開就暫停
(() => {
  const vids = [...document.querySelectorAll('.lab-card video[data-src]')];
  if (!vids.length) return;

  // ── 排隊載入 ────────────────────────────────────────────────────────
  let active = 0;
  const queue = [...vids];
  const pump = () => {
    while (active < 3 && queue.length) {
      const v = queue.shift();
      if (v.src) continue;
      active += 1;
      let settled = false;
      const next = () => {
        if (settled) return;
        settled = true;
        active -= 1;
        window.setTimeout(pump, 120);
      };
      v.addEventListener('loadeddata', next, { once: true });
      v.addEventListener('error', next, { once: true });
      window.setTimeout(next, 8000);
      v.src = v.dataset.src;
      v.load();
    }
  };

  // ── 入畫面才播 ──────────────────────────────────────────────────────
  const play = v => {
    const p = v.play();
    if (p && p.catch) p.catch(() => {});
  };

  if ('IntersectionObserver' in window) {
    const armed = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) {
          pump();
          if (e.target.readyState >= 2) play(e.target);
          else e.target.addEventListener('loadeddata', () => play(e.target), { once: true });
        } else if (!e.target.paused) {
          e.target.pause();
        }
      });
    }, { rootMargin: '300px' });
    vids.forEach(v => armed.observe(v));
  } else {
    pump();
  }
})();
