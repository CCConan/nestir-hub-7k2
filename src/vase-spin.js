// 熔岩花瓶 360° 循環動畫 — 透明背景
// WebM（VP9 + alpha）為主；唔支援 VP9 時退回動態 WebP。
// 6 張卡並排：逐張排隊載入（避免一次過六條片搶頻寬），全部對齊同一時間軸。
document.querySelectorAll('[data-vase-spin]').forEach(root => {
  const video = root.querySelector('video');
  const fallback = root.querySelector('img[data-vase-fallback]');
  const canVp9Alpha = video && video.canPlayType('video/webm; codecs="vp9"') !== '';

  if (!canVp9Alpha) {
    if (video) video.remove();
    if (fallback) {
      fallback.src = fallback.dataset.src;
      fallback.hidden = false;
    }
  }
});

// ── 排隊載入：同一時間只開一條 stream，逐條上 ─────────────────────────────
(() => {
  const cards = [...document.querySelectorAll('[data-vase-spin]')];
  const videos = cards.map(c => c.querySelector('video')).filter(Boolean);
  if (!videos.length) return;

  const queue = [...videos];
  let busy = false;

  const pump = () => {
    if (busy) return;
    const v = queue.shift();
    if (!v) return;
    const src = v.dataset.src;
    if (!src || v.src) { pump(); return; }
    busy = true;
    const done = () => {
      busy = false;
      window.setTimeout(pump, 120);
    };
    v.addEventListener('loadeddata', done, { once: true });
    window.setTimeout(done, 6000);   // 保險：唔好卡死條隊
    v.src = src;
    v.load();
    const p = v.play();
    if (p && p.catch) p.catch(() => {});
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
})();

// ── 同步：第一條正在播嘅做基準，其餘用播放速度微調 ──────────────────────
(() => {
  const vids = [...document.querySelectorAll('.vase-spot__compare video')];
  if (vids.length < 2) return;
  const ready = v => v.readyState >= 2;
  const dur = v => (v && v.duration) || 7.5;
  // 已經完整下載 → 可以直接 seek；否則只靠播放速度追
  const canSeek = v => {
    try {
      if (!v.buffered.length) return false;
      return v.buffered.end(v.buffered.length - 1) >= dur(v) - 0.3;
    } catch (e) { return false; }
  };
  const wrap = (a, b, d) => {
    let x = a - b;
    if (x > d / 2) x -= d;
    if (x < -d / 2) x += d;
    return x;
  };

  // 用同一個絕對時鐘做目標（全部片長 7.5s），避免互相追導致來回跳
  const LOOP = 7.5;
  setInterval(() => {
    const target = (Date.now() / 1000) % LOOP;
    vids.forEach(v => {
      if (v.paused || !ready(v)) { v.playbackRate = 1; return; }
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

// ── 防卡死：某條片唔行就自動轉細版（320 闊），再唔行就停播顯示封面 ──────
(() => {
  const vids = [...document.querySelectorAll('.vase-spot__compare video')];
  if (!vids.length) return;
  const state = new WeakMap();   // v -> {t, since, level}
  const LOOP = 7.5;

  const downgrade = (v, level) => {
    const base = v.dataset.src || '';
    if (!base) return false;
    if (level === 1) {
      const sm = base.replace(/\.webm$/, '-sm.webm');
      if (v.dataset.smTried) return false;
      v.dataset.smTried = '1';
      const target = (Date.now() / 1000) % LOOP;
      v.src = sm;
      v.load();
      const p = v.play();
      if (p && p.catch) p.catch(() => {});
      v.addEventListener('loadeddata', () => {
        try { v.currentTime = target; } catch (e) {}
        const q = v.play();
        if (q && q.catch) q.catch(() => {});
      }, { once: true });
      return true;
    }
    return false;
  };

  window.setInterval(() => {
    const target = (Date.now() / 1000) % LOOP;
    vids.forEach(v => {
      if (v.hidden) return;
      const st = state.get(v) || { t: -1, since: 0, level: 0 };
      const t = v.currentTime;
      const moving = Math.abs(t - st.t) > 0.01;
      if (!moving && !v.paused && v.readyState >= 2) {
        if (!st.since) st.since = Date.now();
        const stuckFor = Date.now() - st.since;
        if (stuckFor > 2200 && st.level === 0) {
          st.level = 1;
          st.since = 0;
          downgrade(v, 1);
        }
      } else {
        st.since = 0;
        st.t = t;
      }
      // 自動播放被擋 → 交回播放，並對齊時鐘
      if (v.paused && v.readyState >= 2) {
        const p = v.play();
        if (p && p.catch) p.catch(() => {});
        try { v.currentTime = target; } catch (e) {}
      }
      state.set(v, st);
    });
  }, 1000);
})();
