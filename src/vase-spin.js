// 熔岩花瓶 360° 循環動畫 — 透明背景，首頁專用
// WebM（VP9 + alpha）為主；唔支援 VP9 時退回動態 WebP。
const root = document.querySelector('[data-vase-spin]');
if (root) {
  const video = root.querySelector('video');
  const fallback = root.querySelector('img[data-vase-fallback]');
  const canVp9Alpha = video && video.canPlayType('video/webm; codecs="vp9"') !== '';

  if (!canVp9Alpha) {
    if (video) video.remove();
    if (fallback) { fallback.src = fallback.dataset.src; fallback.hidden = false; }
  } else {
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
  }
}
