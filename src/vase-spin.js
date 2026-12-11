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
    }, { rootMargin: '400px' }).observe(video);
  } else {
    load();
  }
});

// 比較區多條片同步：以「正在播」嘅一條做基準，其餘對齊
(() => {
  const vids = [...document.querySelectorAll('.vase-spot__compare video')];
  if (vids.length < 2) return;
  const duration = () => (vids.find(v => v.duration) || {}).duration || 7.5;
  const leader = () => vids.find(v => !v.paused && v.readyState >= 2 && v.currentTime > 0.05);
  const align = v => {
    const lead = leader();
    if (!lead || lead === v) return;
    const d = duration();
    let diff = Math.abs(v.currentTime - lead.currentTime);
    diff = Math.min(diff, Math.abs(d - diff));
    if (diff > 0.12) { try { v.currentTime = lead.currentTime; } catch (e) {} }
  };
  vids.forEach(v => v.addEventListener('playing', () => align(v)));
  setInterval(() => {
    if (vids.some(v => v.paused || v.seeking)) return;
    vids.forEach(align);
  }, 1500);
})();
