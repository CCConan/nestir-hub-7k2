#!/usr/bin/env python3
"""重建效果展示：
① 總覽頁 image-lab.html 只放海報（零 video，唔卡）；
② 每張效果各自一頁 lab/<相>-<效果>.html，一次只播一條片。
用法：python3 dev/gen_image_lab.py
"""
import re
import pathlib

WEB = pathlib.Path(__file__).resolve().parent.parent
HUB = WEB / "image-lab.html"
LAB = WEB / "lab"

NAV = """    <nav class="site-nav">
      <a class="site-nav__brand" href="{p}index.html"><img class="site-nav__logo" src="{p}assets/brand/nestir-wordmark.svg" alt="NESTIR" width="100" height="25" /></a>
      <div class="site-nav__links" id="siteNavLinks">
      <a class="site-nav__link" href="{p}index.html">Home</a>
      <a class="site-nav__link" href="{p}scenes.html">世界場景</a>
      <a class="site-nav__link" href="{p}story.html">Story</a>
      <a class="site-nav__link" href="{p}source.html">Source Share</a>
      <a class="site-nav__link" href="{p}skills.html">AI 技能</a>
      <a class="site-nav__link is-active" href="{p}image-lab.html">效果展示</a>
      <a class="site-nav__link" href="{p}myroom.html">My Room</a>
      <a class="site-nav__link" href="{p}printshop.html">3D Print Shop</a>
      <a class="site-nav__link" href="{p}mobile-homes.html">流動住所</a>
      <a class="site-nav__link" href="{p}wealth.html">全智言</a>
      <a class="site-nav__link" href="{p}words.html">Words</a>
      <a class="site-nav__link" href="{p}first-light.html">早期影片</a>
      <a class="site-nav__link site-nav__link--acct" href="{p}account.html">帳戶</a>
      </div>
      <button class="site-nav__toggle" type="button" aria-label="開啟選單" aria-expanded="false" aria-controls="siteNavLinks">☰</button>
    </nav>"""

IMG_META = {
    "abbey": ("廢墟教堂", "Romantic ruin", "浪漫主義油畫 · 4096×2938 · 橫向"),
    "crt": ("CRT 房間", "CRT room", "相片 · 896×1344 · 直向"),
}


def parse_hub():
    html = HUB.read_text()
    sections = []
    for sec in re.finditer(
        r'<h2>(?P<title>[^<]+)</h2>\s*<p>(?P<sub>[^<]+)</p>\s*</div>\s*<div class="lab-grid(?P<gcls>[^"]*)">(?P<body>.*?)\n      </div>',
        html, re.S):
        cards = []
        body_all = sec.group("body")
        # 兩種卡：<figure class="lab-card…">（有 video）同 <a class="lab-card">（海報 tile）
        for m in re.finditer(
                r'<figure class="lab-card[^"]*">(?P<fig>.*?)</figure>'
                r'|<a class="lab-card" href="lab/(?P<aslug>[^"]+)\.html">(?P<anchor>.*?)</a>',
                body_all, re.S):
            body = m.group("fig") or m.group("anchor")
            aspect = re.search(r'aspect-ratio:\s*([\d/]+)', body).group(1)
            name = re.search(r'<b>([^<]+)</b>', body).group(1)
            desc = re.search(r'<b>[^<]+</b><span>([^<]+)</span>', body).group(1)
            poster = re.search(r'(?:poster="|src=")(assets/lab/[^"]+?\.(?:jpg|jpeg|png))', body)
            video = re.search(r'data-src="(assets/lab/[^"]+?\.webm)"', body)
            slug = m.group("aslug") or (video or poster).group(1).split("/")[-1].rsplit(".", 1)[0]
            if m.group("aslug") and not video:
                cand = f"assets/lab/{slug}.webm"
                if (WEB / cand).exists():
                    video = type("_M", (), {"group": staticmethod(lambda i: cand)})()
            cards.append({"name": name, "desc": desc, "aspect": aspect,
                          "poster": poster.group(1) if poster else None,
                          "video": video.group(1) if video else None,
                          "key": (poster.group(1) if poster else "").split("/")[-1].split("-")[0],
                          "slug": slug})
        sections.append({"title": sec.group("title"), "sub": sec.group("sub"),
                         "gcls": sec.group("gcls"), "cards": cards})
    return sections


PAGE = """<!doctype html>
<html lang="zh-Hant">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
    <meta name="theme-color" content="#F5F2EC" />
    <title>{name} · {sec_title} — NESTIR 效果展示</title>
    <meta name="description" content="{sec_title} 套用「{name}」效果：{desc}。單獨一頁播放，唔會拖慢總覽。" />
    <link rel="canonical" href="https://world.studionestir.com/lab/{slug}.html" />
    <link rel="icon" href="../assets/icons/favicon.ico" sizes="any" />
    <link rel="stylesheet" href="../src/site.css?v=20261210-3" />
    <style>
      body {{ background: #F5F2EC; }}
      .fx-wrap {{ max-width: 960px; margin: 0 auto; padding: clamp(18px, 4vw, 40px) clamp(14px, 4vw, 28px) 40px; }}
      .fx-crumb {{ font-size: 12.5px; color: rgba(28,32,38,.5); margin: 0 0 14px; }}
      .fx-crumb a {{ color: inherit; text-decoration: none; border-bottom: 1px solid rgba(28,32,38,.2); }}
      .fx-title {{ font-family: "Cormorant Garamond", Georgia, serif; font-size: clamp(26px, 4.4vw, 44px); margin: 0 0 6px; color: #14181D; }}
      .fx-sub {{ margin: 0 0 20px; color: rgba(28,32,38,.62); font-size: 14px; }}
      .fx-stage {{ background: #fff; border-radius: 16px; padding: clamp(8px, 1.4vw, 14px); box-shadow: 0 1px 2px rgba(16,20,26,.06), 0 18px 40px -26px rgba(16,20,26,.4); }}
      .fx-stage video, .fx-stage img {{ display: block; width: 100%; height: auto; border-radius: 10px; background: #F1EEE7; }}
      .fx-desc {{ max-width: 60ch; margin: 18px 0 0; color: rgba(28,32,38,.72); line-height: 1.75; }}
      .fx-nav {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-top: 26px; }}
      .fx-nav a {{ font-size: 14px; color: #14181D; text-decoration: none; border: 1px solid rgba(28,32,38,.16); border-radius: 999px; padding: 9px 16px; }}
      .fx-nav a:hover {{ background: rgba(28,32,38,.05); }}
      .fx-note {{ font-size: 12.5px; color: rgba(28,32,38,.5); margin: 22px 0 0; line-height: 1.8; }}
    </style>
  </head>
  <body>
{nav}

    <main class="fx-wrap">
      <p class="fx-crumb"><a href="../image-lab.html">效果展示</a> / {sec_title} / {name}</p>
      <h1 class="fx-title">{name}</h1>
      <p class="fx-sub">{sec_title} · {desc}</p>
      <div class="fx-stage">
{stage}
      </div>
      <p class="fx-desc">{long_desc}</p>
      <div class="fx-nav">
        <a href="{prev}">← {prev_name}</a>
        <a href="../image-lab.html">返回實驗室</a>
        <a href="{next}">{next_name} →</a>
      </div>
      <p class="fx-note">單獨一頁只播一條片（520 闊 · 72 幀 · 24fps · 3 秒循環），總覽頁只放海報，所以唔會卡。</p>
    </main>

    <footer class="site-footer">
      <div class="site-footer__inner">
        <p>© <span id="year">2026</span> NESTIR · Studio Nestir</p>
        <p><a href="../index.html">返回首頁</a></p>
      </div>
    </footer>
    <script src="../src/nav.js?v=20261204-1" defer></script>
  </body>
</html>
"""

LONG = {
    "立體擺動": "把相片當成一張實體照片輕輕左右傾側：整幅做 3.5% 水平縮放加 1.2% 剪切，再按深度把前、中、後三層分別橫移最多 16px，做出前後景視差。",
    "2.5D 推進": "用深度圖做輕微 dolly：鏡頭向前推再拉回，前景放大、背景壓縮，似鏡頭呼吸，冇 3D 幾何、純 2.5D 重投影。",
    "像素化": "先縮到 6px 方塊、限制 48 色，再放大回原尺寸；每格微微跳動，保留油畫調子的復古像素感。",
    "線稿": "Sobel 邊緣經百分位門檻抽線，逐幀相位偏移做出「沸騰線」抖動，白底深線。",
    "層紋": "每 4 行加 0.18 暗帶再疊正弦波，模擬 FDM 打印層紋，逐幀 1px 上下浮動。",
    "雙色": "亮度做 gamma 壓縮後映射成兩隻墨色，兩隻墨隨時間緩慢交替，似雙色印刷。",
    "熔岩發光": "抽亮部做 bloom，用 screen blend 疊暖橙光，亮部慢慢呼吸。",
    "像素 splat": "Ink Studio CLI 的像素 splat 路線：9,000 點、半徑 2–3px、輕 blur，逐幀抖動成點描動畫。",
    "漫畫網點": "MangaScreen（純 OpenCV）出 140 線網點；輸入先做 2–98% 自動色階，所以暗相、亮相都用同一組參數。",
    "法線重打光": "由亮度估法線，再用一盞繞行的光源重打光，保留原本顏色，只換光影方向。",
    "體素方塊": "深度切 12px 方塊砌成立體，逐幀輕微視差移動，似 Goxel 的等格方塊世界。",
    "熱成像": "亮度映射鐵虹 11 段色階，冷位藍、熱位白黃，逐幀輕微飄移。",
    "剪紙分層": "用深度分位數切 4 層，每層加投影與位移，疊成疊紙浮雕，逐幀輕微錯位。",
}

STAGE_VIDEO = """        <video poster="../{poster}" autoplay loop muted playsinline preload="auto"
               aria-label="{name}，循環動畫">
          <source src="../{video}" type="video/webm" />
        </video>"""

STAGE_IMG = """        <img src="../{poster}" alt="{name}" />"""


def main():
    sections = parse_hub()
    LAB.mkdir(exist_ok=True)
    total = 0
    for sec in sections:
        cards = sec["cards"]
        key = cards[0]["key"]
        for i, c in enumerate(cards):
            prev_c = cards[i - 1] if i > 0 else cards[-1]
            next_c = cards[i + 1] if i + 1 < len(cards) else cards[0]
            stage = (STAGE_VIDEO if c["video"] else STAGE_IMG).format(**c)
            out = PAGE.format(
                name=c["name"], desc=c["desc"], sec_title=sec["title"], slug=c["slug"],
                nav=NAV.format(p="../"), stage=stage,
                long_desc=LONG.get(c["name"], c["desc"]),
                prev=f"{prev_c['slug']}.html", prev_name=prev_c["name"],
                next=f"{next_c['slug']}.html", next_name=next_c["name"],
            )
            (LAB / f"{c['slug']}.html").write_text(out)
            total += 1
    print("detail pages:", total)

    # ── 總覽：只放海報，唔放 video ────────────────────────────────
    hub = HUB.read_text()
    body_new = []
    for sec in sections:
        tiles = []
        for c in sec["cards"]:
            href = f"lab/{c['slug']}.html"
            aspect = "4/3" if "trio" in sec["gcls"] else c["aspect"]
            dattr = ' data-video="%s"' % c["video"] if c["video"] else ""
            tiles.append(f"""        <a class="lab-card" href="{href}"{dattr}>
          <span class="lab-card__art" style="aspect-ratio:{aspect}">
            <img src="{c['poster']}" alt="{c['name']}" loading="lazy" decoding="async" />
          </span>
          <span class="lab-card__cap"><b>{c['name']}</b><span>{c['desc']}</span></span>
        </a>""")
        body_new.append((sec["title"], sec["sub"], sec["gcls"], "\n".join(tiles)))

    html = hub
    for title, sub, gcls, tiles in body_new:
        pat = re.compile(
            r'(<h2>' + re.escape(title) + r'</h2>\s*<p>[^<]+</p>\s*</div>\s*<div class="lab-grid' + re.escape(gcls) + r'">)(.*?)(\n      </div>)', re.S)
        html = pat.sub(lambda m: m.group(1) + "\n" + tiles + m.group(3), html, count=1)

    html = html.replace('<script src="src/image-lab.js?v=20261211-1" defer></script>\n', "")
    html = html.replace(
        "全部 520 闊 · 72 幀 · 24fps · 3 秒循環；入到畫面才載入，離開即暫停。",
        "總覽只放海報，唔會播放；想睇動畫就撳入去，每款各自一頁、一次只播一條片。")
    html = html.replace(
        "每款都做成無縫循環動畫。",
        "每款都做成無縫循環動畫；為了唔卡，總覽只列海報，逐款撳入去先播。")
    HUB.write_text(html)
    print("hub tiles:", html.count('class="lab-card"'), "videos left:", html.count("<video"))


if __name__ == "__main__":
    main()
