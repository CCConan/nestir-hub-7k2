// 熔岩花瓶 360° 循環動畫 — 透明背景
// WebM（VP9 + alpha）為主；唔支援 VP9 時退回靜態封面圖。
// 12 張卡並排：逐張排隊載入、同一絕對時鐘同步、卡死自動降級（sm → mini → 封面）。
(() => {
  const cards = [...document.querySelectorAll('[data-vase-spin]')];
  if (!cards.length) return;
  const LOOP = 7.5;
  const now = () => (Date.now() / 1000) % LOOP;

  // ── 0. 唔支援 VP9 → 靜態封面 ────────────────────────────────────────
  cards.forEach(root => {
    const video = root.querySelector('video');
    const ok = video && video.canPlayType('video/webm; codecs="vp9"') !== '';
    if (!ok && video) {
      const img = root.querySelector('img[data-vase-fallback]');
      if (img) {
        img.src = video.getAttribute('poster') || '';
        img.hidden = false;
      }
      video.remove();
    }
  });

  const videos = cards.map(c => c.querySelector('video')).filter(Boolean);
  if (!videos.length) return;

  // ── 1. 排隊載入：最多 3 條同時開 stream（慢網都唔會排到尾） ──────────
  let active = 0;
  const MAX_PARALLEL = 3;
  const queue = [...videos];
  const pump = () => {
    while (active < MAX_PARALLEL && queue.length) {
      const v = queue.shift();
      if (!v.dataset.src || v.src) continue;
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
      const p = v.play();
      if (p && p.catch) p.catch(() => {});
    }
  };

  if ('IntersectionObserver' in window) {
    let armed = false;
    const io = new IntersectionObserver(entries => {
      if (armed) return;
      if (entries.some(e => e.isIntersecting)) {
        armed = true;
        io.disconnect();
        pump();
      }
    }, { rootMargin: '600px' });
    cards.forEach(c => io.observe(c));
  } else {
    pump();
  }

  // ── 2. 降級階梯：主檔 → 320 闊 → 240 闊 → 靜態封面 ──────────────────
  const VARIANT = ['', '-sm', '-mini'];
  const applyStage = (v, stage) => {
    if (stage >= VARIANT.length) {
      const img = v.parentElement.querySelector('img[data-vase-fallback]');
      if (img) {
        img.src = v.getAttribute('poster') || '';
        img.hidden = false;
      }
      v.hidden = true;
      try { v.pause(); } catch (e) {}
      return;
    }
    const base = v.dataset.src;
    if (!base) return;
    v.src = base.replace(/\.webm$/, `${VARIANT[stage]}.webm`);
    v.load();
    const p = v.play();
    if (p && p.catch) p.catch(() => {});
    v.addEventListener('loadeddata', () => {
      try { v.currentTime = now(); } catch (e) {}
      const q = v.play();
      if (q && q.catch) q.catch(() => {});
    }, { once: true });
  };

  // ── 3. 看門狗：唔行就降級 ───────────────────────────────────────────
  const watch = new WeakMap();
  window.setInterval(() => {
    videos.forEach(v => {
      if (v.hidden) return;
      const w = watch.get(v) || { t: -1, stuck: 0, idle: 0, stage: 0 };
      const rs = v.readyState;

      // 仲排緊隊、未開始載入 → 唔算卡死
      if (!v.currentSrc) {
        w.idle = 0;
        watch.set(v, w);
        return;
      }

      if (rs < 2) {
        w.idle += 1;
        if (w.idle >= 5) {           // 5 秒都未播得 → 降一級
          w.idle = 0;
          w.stage += 1;
          applyStage(v, Math.min(w.stage, VARIANT.length));
        }
        watch.set(v, w);
        return;
      }
      w.idle = 0;

      if (v.paused) {
        const p = v.play();
        if (p && p.catch) p.catch(() => {});
      }

      if (Math.abs(v.currentTime - w.t) > 0.02) {
        w.t = v.currentTime;
        w.stuck = 0;
      } else if (!v.paused) {
        w.stuck += 1;
        if (w.stuck >= 3) {          // 3 秒冇進展 → 降一級
          w.stuck = 0;
          w.stage += 1;
          applyStage(v, Math.min(w.stage, VARIANT.length));
        }
      }
      watch.set(v, w);
    });
  }, 1000);

  // ── 4. 同步：同一絕對時鐘，偏離用播放速度微調 ────────────────────────
  const wrap = (a, b, d) => {
    let x = a - b;
    if (x > d / 2) x -= d;
    if (x < -d / 2) x += d;
    return x;
  };
  const canSeek = v => {
    try {
      if (!v.buffered.length) return false;
      return v.buffered.end(v.buffered.length - 1) >= (v.duration || LOOP) - 0.3;
    } catch (e) { return false; }
  };
  window.setInterval(() => {
    const target = now();
    videos.forEach(v => {
      if (v.hidden || v.paused || v.readyState < 3) return;
      const diff = wrap(v.currentTime, target, LOOP);
      if (Math.abs(diff) > 0.5 && canSeek(v)) {
        try { v.currentTime = target; } catch (e) {}
        v.playbackRate = 1;
      } else if (Math.abs(diff) > 0.06) {
        v.playbackRate = diff > 0 ? 0.94 : 1.06;
      } else {
        v.playbackRate = 1;
      }
    });
  }, 600);
})();
