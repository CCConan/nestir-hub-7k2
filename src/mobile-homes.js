/* 流動住所頁 — 互動：型號切換、滾動揭示、視差、時間軸、FAQ
   無依賴；全部尊重 prefers-reduced-motion。 */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- 1. 滾動進度條 ---------- */
  var bar = document.querySelector(".mh-progress");
  function onScrollBar() {
    if (!bar) return;
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    bar.style.transform = "scaleX(" + (max > 0 ? h.scrollTop / max : 0) + ")";
  }

  /* ---------- 2. 進場揭示 ---------- */
  var revealEls = [].slice.call(document.querySelectorAll(".reveal"));
  if ("IntersectionObserver" in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add("is-in");
          io.unobserve(e.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });
    revealEls.forEach(function (el, i) {
      el.style.transitionDelay = ((i % 4) * 70) + "ms";
      io.observe(el);
    });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---------- 3. Hero 視差 ---------- */
  var hero = document.querySelector(".mh-hero");
  var layers = [].slice.call(document.querySelectorAll("[data-depth]"));
  if (hero && layers.length && !reduce) {
    var tx = 0, ty = 0, cx = 0, cy = 0, raf = null;
    hero.addEventListener("pointermove", function (ev) {
      var r = hero.getBoundingClientRect();
      tx = (ev.clientX - r.left) / r.width - 0.5;
      ty = (ev.clientY - r.top) / r.height - 0.5;
      if (!raf) raf = requestAnimationFrame(tick);
    });
    hero.addEventListener("pointerleave", function () { tx = 0; ty = 0; if (!raf) raf = requestAnimationFrame(tick); });
    function tick() {
      cx += (tx - cx) * 0.08;
      cy += (ty - cy) * 0.08;
      layers.forEach(function (l) {
        var d = parseFloat(l.getAttribute("data-depth")) || 6;
        l.style.transform = "translate3d(" + (-cx * d) + "px," + (-cy * d * 0.6) + "px,0)";
      });
      raf = Math.abs(tx - cx) > 0.001 || Math.abs(ty - cy) > 0.001 ? requestAnimationFrame(tick) : null;
    }
  }

  /* ---------- 4. 數字 count-up ---------- */
  var nums = [].slice.call(document.querySelectorAll("[data-count]"));
  function runCount(el) {
    var target = parseFloat(el.getAttribute("data-count"));
    var dec = (el.getAttribute("data-dec") || "0") | 0;
    if (reduce) { el.textContent = target.toFixed(dec); return; }
    var t0 = performance.now(), dur = 1100;
    function step(t) {
      var p = Math.min(1, (t - t0) / dur);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = (target * eased).toFixed(dec);
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if ("IntersectionObserver" in window) {
    var io2 = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { runCount(e.target); io2.unobserve(e.target); } });
    }, { threshold: 0.6 });
    nums.forEach(function (n) { io2.observe(n); });
  } else { nums.forEach(runCount); }

  /* ---------- 5. 型號切換 ---------- */
  var stage = document.querySelector("[data-model-stage]");
  var tabs = [].slice.call(document.querySelectorAll("[data-model]"));
  var MODELS = {
    mini: { name: "I-Shape Mini", area: 18, L: 6.5, W: 3.5, bed: "1 房", kg: "2,800", per: "5", deck: false, note: "最細可以獨立放嘅單位；單人、工作室、後園 annexe。" },
    i25:  { name: "I-Shape", area: 25, L: 8.9, W: 4.1, bed: "1 房", kg: "3,800", per: "3.6", deck: false, note: "標準單房；香港／英國細單位嘅替代尺寸。" },
    plus: { name: "I-Shape Plus", area: 36, L: 11.5, W: 3.9, bed: "1 房＋露台", kg: "5,500", per: "2.8", deck: true, note: "加 9㎡ 露台；度假出租最常用嘅配置。" },
    ext2: { name: "I-Shape Extension 2", area: 60, L: 12.5, W: 6.1, bed: "1 房＋露台", kg: "9,100", per: "1.5", deck: true, note: "雙艙合併；家庭或 staff accommodation。" }
  };

  function render(m) {
    if (!stage) return;
    var PX = 40, BASE = 300, ground = 292;
    var w = m.L * PX, h = 3.3 * PX, x = 60, y = ground - h;
    var deckW = m.deck ? 34 : 0;
    var glass = [];
    var bays = Math.max(3, Math.round(m.L / 2.2));
    for (var i = 1; i < bays; i++) {
      var gx = x + (w / bays) * i;
      glass.push('<line x1="' + gx + '" y1="' + (y + 16) + '" x2="' + gx + '" y2="' + (ground - 14) + '" />');
    }
    var humanX = Math.min(600, x + w + deckW + 24);
    var human = '<g class="mh-human">' +
      '<circle cx="' + humanX + '" cy="' + (ground - 66) + '" r="6" />' +
      '<path d="M' + humanX + ' ' + (ground - 60) + ' v24 M' + humanX + ' ' + (ground - 50) + ' l-9 10 M' + humanX + ' ' + (ground - 50) + ' l9 10 M' + humanX + ' ' + (ground - 36) + ' l-8 36 M' + humanX + ' ' + (ground - 36) + ' l8 36" />' +
      '</g>' +
      '<g class="mh-dim"><text x="' + humanX + '" y="' + (ground - 78) + '" text-anchor="middle">1.8 m</text></g>';
    var svg = '' +
      '<svg viewBox="0 0 640 360" role="img" aria-label="' + m.name + ' 立面示意圖">' +
      '<text class="mh-stage__tag" x="32" y="30">側立面 · LONG SIDE</text>' +
      '<line class="mh-ground" x1="30" y1="' + ground + '" x2="610" y2="' + ground + '" />' +
      '<g class="mh-house">' +
        '<rect class="mh-body" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="3" />' +
        '<rect class="mh-glass" x="' + (x + 10) + '" y="' + (y + 16) + '" width="' + (w - 20) + '" height="' + (h - 30) + '" rx="2" />' +
        '<g class="mh-mullions">' + glass.join("") + '</g>' +
        '<rect class="mh-roof" x="' + (x - 8) + '" y="' + (y - 7) + '" width="' + (w + 16) + '" height="7" rx="2" />' +
        '<line class="mh-stilt" x1="' + (x + 14) + '" y1="' + ground + '" x2="' + (x + 14) + '" y2="' + (ground - 12) + '" />' +
        '<line class="mh-stilt" x1="' + (x + w - 14) + '" y1="' + ground + '" x2="' + (x + w - 14) + '" y2="' + (ground - 12) + '" />' +
      '</g>' +
      (m.deck ? '<rect class="mh-deck" x="' + (x + w) + '" y="' + (ground - 18) + '" width="' + deckW + '" height="18" />' : '') +
      human +
      '<g class="mh-dim">' +
        '<line x1="' + x + '" y1="' + (ground + 26) + '" x2="' + (x + w) + '" y2="' + (ground + 26) + '" />' +
        '<line x1="' + x + '" y1="' + (ground + 20) + '" x2="' + x + '" y2="' + (ground + 32) + '" />' +
        '<line x1="' + (x + w) + '" y1="' + (ground + 20) + '" x2="' + (x + w) + '" y2="' + (ground + 32) + '" />' +
        '<text x="' + (x + w / 2) + '" y="' + (ground + 46) + '" text-anchor="middle">' + m.L.toFixed(1) + ' m</text>' +
      '</g>' +
      '<g class="mh-dim">' +
        '<line x1="' + (x - 26) + '" y1="' + y + '" x2="' + (x - 26) + '" y2="' + ground + '" />' +
        '<line x1="' + (x - 32) + '" y1="' + y + '" x2="' + (x - 20) + '" y2="' + y + '" />' +
        '<line x1="' + (x - 32) + '" y1="' + ground + '" x2="' + (x - 20) + '" y2="' + ground + '" />' +
        '<text x="' + (x - 36) + '" y="' + (y + h / 2) + '" text-anchor="middle" transform="rotate(-90 ' + (x - 36) + ' ' + (y + h / 2) + ')">3.3 m</text>' +
      '</g>' +
      '</svg>';
    stage.innerHTML = svg;

    var set = function (sel, val) { var el = document.querySelector(sel); if (el) el.textContent = val; };
    set("[data-m-name]", m.name);
    set("[data-m-area]", m.area + "㎡");
    set("[data-m-size]", m.L.toFixed(1) + " × " + m.W.toFixed(1) + " × 3.3 m");
    set("[data-m-bed]", m.bed);
    set("[data-m-kg]", m.kg + " kg");
    set("[data-m-per]", m.per + " 套 / 40HQ");
    set("[data-m-note]", m.note);
  }

  tabs.forEach(function (t) {
    t.addEventListener("click", function () {
      tabs.forEach(function (o) { o.classList.remove("is-active"); o.setAttribute("aria-selected", "false"); });
      t.classList.add("is-active");
      t.setAttribute("aria-selected", "true");
      render(MODELS[t.getAttribute("data-model")] || MODELS.i25);
    });
  });
  if (stage) render(MODELS[document.querySelector("[data-model].is-active").getAttribute("data-model")] || MODELS.i25);

  /* ---------- 5b. 構造分解圖 ---------- */
  var axo = document.querySelector("[data-axo-stage]");
  if (axo) {
    var AX = [150, 75], AY = [42, -21], CX = 96;
    function pt(dx, dy) { return (CX + dx) + "," + (dy); }
    function slab(y, th, cls, inner) {
      var top = pt(0, y) + " " + pt(AX[0], y + AX[1]) + " " + pt(AX[0] + AY[0], y + AX[1] + AY[1]) + " " + pt(AY[0], y + AY[1]);
      var left = pt(0, y) + " " + pt(AX[0], y + AX[1]) + " " + pt(AX[0], y + AX[1] + th) + " " + pt(0, y + th);
      var right = pt(AX[0], y + AX[1]) + " " + pt(AX[0] + AY[0], y + AX[1] + AY[1]) + " " + pt(AX[0] + AY[0], y + AX[1] + AY[1] + th) + " " + pt(AX[0], y + AX[1] + th);
      return '<g class="axo-l axo-' + cls + '" data-axo="' + cls + '">' +
        '<polygon class="axo-left" points="' + left + '" />' +
        '<polygon class="axo-right" points="' + right + '" />' +
        '<polygon class="axo-top" points="' + top + '" />' +
        (inner || '') + '</g>';
    }
    var wallY = 128, wallH = 42, wall = '';
    var glass = pt(8, wallY + 21) + " " + pt(142, wallY + 88) + " " + pt(142, wallY + 88 + 30) + " " + pt(8, wallY + 21 + 30);
    wall += '<polygon class="axo-glass" points="' + glass + '" />';
    for (var gi = 1; gi < 4; gi++) {
      var gx = (AX[0] / 4) * gi, gy = wallY + (AX[1] / 4) * gi;
      wall += '<line class="axo-mull" x1="' + (CX + gx) + '" y1="' + gy + '" x2="' + (CX + gx) + '" y2="' + (gy + wallH) + '" />';
    }
    var svg = '<svg viewBox="0 0 330 300" role="img" aria-label="模組屋構造分解：屋頂、牆體與玻璃、地板">' +
      '<line class="axo-spine" x1="' + (CX + 92) + '" y1="34" x2="' + (CX + 92) + '" y2="272" />' +
      slab(56, 8, "roof") +
      slab(wallY, wallH, "wall", wall) +
      slab(232, 9, "floor") +
      '</svg>';
    axo.innerHTML = svg;
    var groups = { roof: axo.querySelector('[data-axo="roof"]'), floor: axo.querySelector('[data-axo="floor"]') };
    var axoTick = function () {
      var r = axo.getBoundingClientRect();
      var vh = window.innerHeight;
      var p = (vh * 0.9 - r.top) / (vh * 0.7);
      p = Math.max(0, Math.min(1, p));
      var e = 14 * p;
      if (groups.roof) groups.roof.setAttribute("transform", "translate(0," + (-e) + ")");
      if (groups.floor) groups.floor.setAttribute("transform", "translate(0," + e + ")");
    };
    window.addEventListener("scroll", axoTick, { passive: true });
    axoTick();
  }

  /* ---------- 6. 時間軸進度 ---------- */
  var tl = document.querySelector(".mh-timeline");
  if (tl) {
    var fill = tl.querySelector(".mh-timeline__fill");
    var steps = tl.querySelectorAll(".mh-step");
    var lastStep = steps[steps.length - 1];
    function tlSize() {
      if (lastStep) tl.style.setProperty("--tl-h", Math.max(0, lastStep.offsetTop - 1.5) + "px");
    }
    function tlTick() {
      var r = tl.getBoundingClientRect();
      var vh = window.innerHeight;
      var p = (vh * 0.75 - r.top) / r.height;
      p = Math.max(0, Math.min(1, p));
      if (fill) fill.style.transform = "scaleY(" + p + ")";
    }
    window.addEventListener("scroll", tlTick, { passive: true });
    window.addEventListener("resize", tlSize);
    tlSize();
    setTimeout(tlSize, 300);
    tlTick();
  }

  /* ---------- 7. FAQ ---------- */
  [].slice.call(document.querySelectorAll(".mh-faq__q")).forEach(function (q) {
    q.addEventListener("click", function () {
      var item = q.parentElement;
      var open = item.classList.toggle("is-open");
      q.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });

  /* ---------- 8. 滾動 ---------- */
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(function () { onScrollBar(); ticking = false; });
    }
  }, { passive: true });
  onScrollBar();
})();
