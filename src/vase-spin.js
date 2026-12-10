// 熔岩花瓶 360° 循環動畫 — 透明背景
// WebM（VP9 + alpha）為主；唔支援 VP9 時退回動態 WebP。
// 支援多個 [data-vase-spin] 區塊（平滑版＋像素化版比較）。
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
    }, { rootMargin: '200px' }).observe(video);
  } else {
    load();
  }
});

// 比較區兩條片同步：同時歸零再播，逐格對得住
(() => {
  const compare = [...document.querySelectorAll('.vase-spot__compare video')];
  if (compare.length < 2) return;
  Promise.all(compare.map(v => v.readyState >= 2
    ? Promise.resolve()
    : new Promise(res => { v.addEventListener('loadeddata', res, { once: true }); })
  )).then(() => {
    compare.forEach(v => { try { v.currentTime = 0; } catch (e) {} });
    const plays = compare.map(v => v.play());
    plays.forEach(p => p && p.catch && p.catch(() => {}));
    // 播放中持續校正，避免網絡緩衝造成兩條片走位
    const leader = compare[0];
    setInterval(() => {
      if (compare.some(v => v.paused || v.seeking)) return;
      const dur = leader.duration || 7.5;
      compare.forEach(v => {
        if (v === leader) return;
        let diff = Math.abs(v.currentTime - leader.currentTime);
        diff = Math.min(diff, Math.abs(dur - diff));
        if (diff > 0.12) { try { v.currentTime = leader.currentTime; } catch (e) {} }
      });
    }, 1500);
  });
})();
