// 熔岩花瓶 360° 循環動畫 — 透明背景
// WebM（VP9 + alpha）為主；唔支援 VP9 時退回動態 WebP。
// 每個 [data-vase-spin] 一張卡；比較區左邊固定平滑版，右邊由按鈕切換效果。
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
    return;
  }

  const src = video.dataset.src;
  const load = () => {
    if (!src || video.src) return;
    video.src = src;
    video.load();
    const play = video.play();
    if (play && play.catch) play.catch(() => {});
  };

  if ('IntersectionObserver' in window) {
    new IntersectionObserver((entries, obs) => {
      entries.forEach(e => { if (e.isIntersecting) { load(); obs.disconnect(); } });
    }, { rootMargin: '400px' }).observe(video);
  } else {
    load();
  }
});

// 效果切換 + 兩條片同步（左邊做基準，右邊用播放速度微調，唔頻繁 seek）
(() => {
  const refCard = document.querySelector('#vaseRef');
  const altCard = document.querySelector('#vaseAlt');
  const btns = [...document.querySelectorAll('.vase-switch__btn')];
  if (!refCard || !altCard || !btns.length) return;

  const ref = refCard.querySelector('video');
  const alt = altCard.querySelector('video');
  const altImg = altCard.querySelector('img[data-vase-fallback]');
  const title = document.querySelector('#vaseAltTitle');
  const sub = document.querySelector('#vaseAltSub');
  const selected = btns.find(b => b.getAttribute('aria-selected') === 'true') || btns[0];
  let key = selected.dataset.key;

  const url = (k, ext) => `assets/vase/magma-vase-spin${k === 'smooth' ? '' : '-' + k}.${ext}`;

  const pick = btn => {
    key = btn.dataset.key;
    btns.forEach(x => x.setAttribute('aria-selected', String(x === btn)));
    if (title) title.textContent = btn.textContent.trim();
    if (sub) sub.textContent = btn.dataset.sub || '';

    if (altImg) altImg.dataset.src = url(key, 'webp');
    if (!alt) {
      if (altImg) { altImg.src = altImg.dataset.src; }
      return;
    }
    alt.pause();
    alt.playbackRate = 1;
    alt.src = url(key, 'webm');
    alt.load();
    alt.addEventListener('canplay', () => {
      // 由頭同步起播（唔依賴 byte-range seek，兩個都歸零）
      try { alt.currentTime = 0; } catch (e) {}
      try { if (ref) ref.currentTime = 0; } catch (e) {}
      const pa = alt.play();
      if (pa && pa.catch) pa.catch(() => {});
      if (ref) { const pr = ref.play(); if (pr && pr.catch) pr.catch(() => {}); }
    }, { once: true });
  };

  btns.forEach(b => b.addEventListener('click', () => { if (b.dataset.key !== key) pick(b); }));

  const wrap = (a, b, d) => {
    let x = a - b;
    if (x > d / 2) x -= d;
    if (x < -d / 2) x += d;
    return x;
  };
  const dur = () => (ref && ref.duration) || 7.5;

  setInterval(() => {
    if (!ref || !alt || !alt.src) return;
    if (ref.paused || alt.paused || ref.readyState < 2 || alt.readyState < 2) {
      if (alt) alt.playbackRate = 1;
      return;
    }
    const diff = wrap(alt.currentTime, ref.currentTime, dur());
    if (Math.abs(diff) > 0.5) {
      try { alt.currentTime = ref.currentTime; } catch (e) {}
      alt.playbackRate = 1;
    } else if (Math.abs(diff) > 0.05) {
      alt.playbackRate = diff > 0 ? 0.94 : 1.06;
    } else {
      alt.playbackRate = 1;
    }
  }, 600);
})();
