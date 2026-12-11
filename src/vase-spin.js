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

// 比較區多條片同步：一條做基準，其餘用播放速度微調（唔頻繁 seek，避免卡格）
(() => {
  const vids = [...document.querySelectorAll('.vase-spot__compare video')];
  if (vids.length < 2) return;
  const duration = () => (vids.find(v => v.duration) || {}).duration || 7.5;
  const leader = () => vids.find(v => !v.paused && v.readyState >= 2);
  const sync = () => {
    const lead = leader();
    vids.forEach(v => {
      if (!lead || v === lead || v.paused || v.readyState < 2) { v.playbackRate = 1; return; }
      const d = duration();
      let diff = v.currentTime - lead.currentTime;
      if (diff > d / 2) diff -= d;
      if (diff < -d / 2) diff += d;
      if (Math.abs(diff) > 0.5) {
        try { v.currentTime = lead.currentTime; } catch (e) {}
        v.playbackRate = 1;
      } else if (Math.abs(diff) > 0.05) {
        v.playbackRate = diff > 0 ? 0.94 : 1.06;   // 追前／等後，唔跳格
      } else {
        v.playbackRate = 1;
      }
    });
  };
  setInterval(sync, 700);
})();
