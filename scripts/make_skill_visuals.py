#!/usr/bin/env python3
"""Render the skill gallery + OG images for skills.html.

Everything is drawn as HTML and captured with headless Chrome, so the images are
reproducible from this file alone — no image model, no design app.

    python3 scripts/make_skill_visuals.py

Outputs
  assets/skills/folder-emoji-naming/hero.png     1200x630  section banner
  assets/skills/folder-emoji-naming/01..05.png   1200x750  thumbnail set
  assets/og/og-skills-story.jpg                  1200x630  share image
"""
from __future__ import annotations

import html
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "skills" / "folder-emoji-naming"

BG, SURFACE, BRAND, INK = "#E9EAE7", "#F4F7F7", "#496576", "#142E47"
ORANGE, GREEN, RED, MUTED = "#CC7A00", "#347A5B", "#A23C3C", "#6E7A82"
SANS = '"PingFang TC", "Helvetica Neue", "Helvetica", sans-serif'
SERIF = '"Palatino", "Palatino Linotype", Georgia, serif'
MONO = '"SF Mono", "Menlo", "Courier New", monospace'

BASE_CSS = f"""
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; background: {BG}; }}
  body {{
    font-family: {SANS}; color: {INK};
    -webkit-font-smoothing: antialiased;
  }}
  .slide {{
    width: 1200px; height: 750px; padding: 64px 72px 56px;
    display: flex; flex-direction: column;
    background:
      radial-gradient(circle at 12% 0%, rgba(73,101,118,.10), transparent 46%),
      linear-gradient(180deg, #F1F3F1 0%, {BG} 100%);
  }}
  .eyebrow {{
    font-size: 15px; letter-spacing: .22em; text-transform: uppercase;
    color: {BRAND}; font-weight: 600; margin: 0 0 14px;
  }}
  h1 {{ font-family: {SERIF}; font-weight: 500; font-size: 46px; line-height: 1.18; margin: 0 0 12px; letter-spacing: .01em; }}
  .lede {{ font-size: 21px; line-height: 1.6; color: #3B4650; margin: 0 0 30px; max-width: 900px; }}
  .foot {{ margin-top: auto; display: flex; justify-content: space-between; align-items: baseline;
           font-size: 14px; color: {MUTED}; letter-spacing: .06em; }}
  .card {{ background: {SURFACE}; border: 1px solid rgba(20,46,71,.10); border-radius: 18px;
           box-shadow: 0 2px 10px rgba(20,46,71,.05); }}
"""


def page(body: str, css: str = "") -> str:
    return f"<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'>" \
           f"<style>{BASE_CSS}{css}</style></head><body>{body}</body></html>"


# ---------------------------------------------------------------- 01 four gates
def slide_gates() -> str:
    gates = [
        ("👀", "人會開嚟睇", "你自己 click 入去搵嘢嘅資料夾。<br>由程式讀寫嘅唔算。"),
        ("🔍", "零程式引用", "有任何 script 寫死呢個名，改名就會靜靜爆。<br>grep 一次，0 命中先好動。"),
        ("📦", "唔會被壓縮去 Windows", "macOS 嘅 zip 同 Finder 壓縮唔存 UTF-8 標記，<br>emoji 名解壓會變 ≡ƒæ╢。"),
        ("🚫", "唔係 .gitignore 精確配對", "改名會令佢由「唔追蹤」變「會 commit」。<br>git check-ignore 一次就知。"),
    ]
    cells = "".join(
        f"""<div class="gate card">
              <div class="gate__n">{i}</div>
              <div class="gate__icon">{icon}</div>
              <div class="gate__title">{title}</div>
              <div class="gate__body">{body}</div>
            </div>"""
        for i, (icon, title, body) in enumerate(gates, 1)
    )
    css = """
      .gates { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
      .gate { padding: 26px 28px 24px; position: relative; display: flex; flex-direction: column; gap: 8px; }
      .gate__n { position: absolute; top: 18px; right: 22px; font-family: """ + MONO + """;
                 font-size: 13px; color: """ + MUTED + """; letter-spacing: .1em; }
      .gate__icon { font-size: 34px; line-height: 1; }
      .gate__title { font-size: 24px; font-weight: 600; letter-spacing: .01em; }
      .gate__body { font-size: 17px; line-height: 1.62; color: #46525B; }
      .note { margin-top: 22px; font-size: 17px; color: """ + BRAND + """; display: flex; gap: 10px; align-items: center; }
      .note b { font-weight: 600; }
    """
    body = f"""
    <div class="slide">
      <p class="eyebrow">Folder Emoji Naming · 四條閘</p>
      <h1>全部過，才可以加。</h1>
      <p class="lede">任何一條唔過，就保持原本個名 —— 唔問、唔解釋，直接跳過。</p>
      <div class="gates">{cells}</div>
      <div class="note">✅ 過齊四條 → 前面加一個 emoji 同一個空格，原名稱一個字都唔改。</div>
      <div class="foot"><span>NESTIR · world.studionestir.com</span><span>01 / 05</span></div>
    </div>"""
    return page(body, css)


# ------------------------------------------------------------------- 02 terminal
def slide_terminal(output: str) -> str:
    rows = []
    for line in output.splitlines():
        esc = html.escape(line)
        if " pass " in line:
            esc = esc.replace("pass", f'<span style="color:{GREEN};font-weight:600">pass</span>', 1)
        elif " fail " in line:
            esc = esc.replace("fail", f'<span style="color:{RED};font-weight:600">fail</span>', 1)
        elif " skip " in line:
            esc = esc.replace("skip", f'<span style="color:{MUTED}">skip</span>', 1)
        rows.append(esc)
    css = """
      .term { background: #10161C; border-radius: 16px; padding: 0; overflow: hidden;
              box-shadow: 0 18px 40px rgba(16,22,28,.28); border: 1px solid rgba(255,255,255,.08); }
      .term__bar { display: flex; align-items: center; gap: 9px; padding: 14px 18px;
                   background: #1A222B; border-bottom: 1px solid rgba(255,255,255,.07); }
      .dot { width: 11px; height: 11px; border-radius: 50%; }
      .term__title { margin-left: 10px; font-family: """ + MONO + """; font-size: 13px; color: #8C9AA6; }
      pre { margin: 0; padding: 26px 30px 30px; font-family: """ + MONO + """;
            font-size: 17.5px; line-height: 1.62; color: #D7E1E8; white-space: pre; }
      .prompt { color: #6FBF8F; }
    """
    body = f"""
    <div class="slide">
      <p class="eyebrow">真實輸出 · 唔使估</p>
      <h1>跑一次，逐個資料夾話你知。</h1>
      <p class="lede">預設係 dry run —— 只報告，唔會改你任何一個檔名。</p>
      <div class="term">
        <div class="term__bar">
          <span class="dot" style="background:#E0655E"></span>
          <span class="dot" style="background:#E5B15C"></span>
          <span class="dot" style="background:#6FBF8F"></span>
          <span class="term__title">python3 emoji_audit.py ~/Documents</span>
        </div>
        <pre><span class="prompt">$</span> python3 emoji_audit.py ~/Documents
{chr(10).join(rows)}</pre>
      </div>
      <div class="foot"><span>NESTIR · world.studionestir.com</span><span>02 / 05</span></div>
    </div>"""
    return page(body, css)


# ------------------------------------------------------------- 03 before/after
def slide_before_after() -> str:
    rows = [
        ("Reports 2026", "📊 Reports 2026", True, ""),
        ("Brand Assets", "🎨 Brand Assets", True, ""),
        ("Invoice Archive", "💰 Invoice Archive", True, ""),
        ("Website Build", "Website Build", False, "程式資料夾"),
        ("Old Drafts", "Old Drafts", False, "有 script 引用"),
    ]
    left = "".join(
        f'<div class="row"><span class="name">{a}</span><span class="tag {"tag--no" if not ok else ""}">{note or "可以加"}</span></div>'
        for a, _, ok, note in rows
    )
    right = "".join(
        f'<div class="row"><span class="name {"dim" if not ok else ""}">{b}</span>'
        f'<span class="tag {"tag--no" if not ok else "tag--yes"}">{"加咗" if ok else "保持原狀"}</span></div>'
        for _, b, ok, _ in rows
    )
    css = """
      .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; }
      .col { padding: 24px 26px 26px; }
      .col h2 { margin: 0 0 4px; font-size: 15px; letter-spacing: .18em; text-transform: uppercase;
                color: """ + BRAND + """; font-weight: 600; }
      .col p.sub { margin: 0 0 18px; font-size: 15px; color: """ + MUTED + """; }
      .row { display: flex; justify-content: space-between; align-items: center; gap: 14px;
             padding: 13px 14px; border-radius: 10px; }
      .row:nth-child(odd) { background: rgba(73,101,118,.05); }
      .name { font-size: 21px; }
      .name.dim { color: #77838B; }
      .tag { font-size: 12.5px; padding: 3px 9px; border-radius: 999px;
             background: rgba(73,101,118,.10); color: """ + BRAND + """; white-space: nowrap; }
      .tag--yes { background: rgba(52,122,91,.12); color: """ + GREEN + """; }
      .tag--no { background: rgba(110,122,130,.12); color: """ + MUTED + """; }
      .arrow { text-align: center; font-size: 15px; color: """ + MUTED + """; margin-top: 22px; }
    """
    body = f"""
    <div class="slide">
      <p class="eyebrow">同一個資料夾 · 前與後</p>
      <h1>只改過齊四條閘嘅，其餘一個都唔動。</h1>
      <p class="lede">目標唔係「全部加」，而係開 Finder 時一眼認得出你日日開嘅嗰幾個。</p>
      <div class="cols">
        <div class="col card"><h2>Before</h2><p class="sub">一堆同名唔同類嘅資料夾</p>{left}</div>
        <div class="col card"><h2>After</h2><p class="sub">過閘嘅加咗，其餘原封不動</p>{right}</div>
      </div>
      <p class="arrow">emoji 只係前綴 —— 名稱、排序以外嘅一切都不變</p>
      <div class="foot"><span>NESTIR · world.studionestir.com</span><span>03 / 05</span></div>
    </div>"""
    return page(body, css)


# --------------------------------------------------------------- 04 vocabulary
def slide_vocabulary() -> str:
    vocab = [
        ("👤", "人物／客戶"), ("🏫", "學校／託兒"), ("🍼", "餵食記錄"), ("📊", "數據／報告"),
        ("📜", "封存／舊版"), ("🤖", "AI／技術"), ("🩺", "醫療／健康"), ("📄", "文件／合約"),
        ("💰", "財務／發票"), ("🏠", "家居"), ("🚗", "車"), ("✈️", "旅行"),
        ("🎨", "設計／品牌"), ("📦", "素材"), ("🧪", "實驗／測試"), ("🗂️", "參考資料"),
    ]
    cells = "".join(
        f'<div class="v"><span class="v__e">{e}</span><span class="v__t">{t}</span></div>'
        for e, t in vocab
    )
    css = """
      .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
      .v { background: """ + SURFACE + """; border: 1px solid rgba(20,46,71,.09); border-radius: 14px;
           padding: 20px 18px 18px; display: flex; flex-direction: column; gap: 10px; }
      .v__e { font-size: 30px; line-height: 1; }
      .v__t { font-size: 16px; color: #46525B; }
      .fallback { margin-top: 24px; font-size: 17px; color: """ + BRAND + """; }
    """
    body = f"""
    <div class="slide">
      <p class="eyebrow">詞彙表 · 揀同一個就唔會亂</p>
      <h1>一個資料夾，一個 emoji。</h1>
      <p class="lede">同類用同一個符號，成棵樹就讀得通。真係揀唔到，先用 📁。</p>
      <div class="grid">{cells}</div>
      <p class="fallback">📁 兜底 —— 冇合適嘅就用佢，唔好自創一個新符號。</p>
      <div class="foot"><span>NESTIR · world.studionestir.com</span><span>04 / 05</span></div>
    </div>"""
    return page(body, css)


# --------------------------------------------------------------------- 05 traps
def slide_traps() -> str:
    traps = [
        ("前綴匹配會失效",
         "ls -d Reports*", "對 📊 Reports 冇結果",
         "ls -d *Reports*", "用 glob，唔好用前綴"),
        ("壓縮去 Windows 會亂碼",
         "zip -r backup.zip Reports/", "解壓變 ≡ƒæ╢",
         "tar czf backup.tar.gz Reports/", "用 tar.gz 或 bsdtar -a -cf"),
        ("改名會令 ignore 失效",
         "mv Drafts \"📁 Drafts\"", "突然變成會被 commit",
         "git check-ignore -v Drafts", "改之前先驗一次"),
    ]
    rows = "".join(
        f"""<div class="trap card">
              <div class="trap__title">{title}</div>
              <div class="trap__pair">
                <span class="bad">✕ <code>{bad}</code> <em>{badnote}</em></span>
                <span class="good">✓ <code>{good}</code> <em>{goodnote}</em></span>
              </div>
            </div>"""
        for title, bad, badnote, good, goodnote in traps
    )
    css = """
      .trap { padding: 22px 26px 20px; display: flex; flex-direction: column; gap: 12px; }
      .trap__title { font-size: 22px; font-weight: 600; }
      .trap__pair { display: flex; flex-direction: column; gap: 8px; }
      .bad, .good { display: flex; align-items: baseline; gap: 10px; font-size: 16px; flex-wrap: wrap; }
      .bad { color: """ + RED + """; }
      .good { color: """ + GREEN + """; }
      code { font-family: """ + MONO + """; font-size: 15.5px; background: rgba(20,46,71,.06);
             padding: 3px 8px; border-radius: 6px; color: """ + INK + """; }
      em { font-style: normal; color: """ + MUTED + """; font-size: 15px; }
      .traps { display: flex; flex-direction: column; gap: 16px; }
    """
    body = f"""
    <div class="slide">
      <p class="eyebrow">做之前已知嘅三個坑</p>
      <h1>唔係理論，係實測撞過。</h1>
      <p class="lede">macOS 26.3 / APFS、git 2.x、Info-ZIP 3.0 上逐個試過。</p>
      <div class="traps">{rows}</div>
      <div class="foot"><span>NESTIR · world.studionestir.com</span><span>05 / 05</span></div>
    </div>"""
    return page(body, css)


# ------------------------------------------------------------------- hero / OG
def banner(title: str, lede: str, kicker: str, tall: bool, bg_image: Path | None = None) -> str:
    h = 630
    overlay = ""
    if bg_image:
        overlay = f"""
        body {{ background-image: linear-gradient(90deg, rgba(10,16,22,.86) 0%, rgba(10,16,22,.62) 52%, rgba(10,16,22,.30) 100%),
                               url('file://{bg_image}');
                background-size: cover; background-position: center; }}
        .wrap {{ color: #F7F3EC; }}
        .kicker {{ color: #E9C9A0; }}
        .lede {{ color: rgba(247,243,236,.86); }}
        .url {{ color: rgba(247,243,236,.72); }}
        """
        bg = ""
    else:
        bg = f"background: linear-gradient(160deg, #F4F6F4 0%, {BG} 60%, #E2E5E2 100%);"
        overlay = ""
    css = f"""
      body {{ {bg}; }}
      .wrap {{ width: 1200px; height: {h}px; padding: 74px 78px; display: flex; flex-direction: column; justify-content: center; }}
      .kicker {{ font-size: 15px; letter-spacing: .3em; text-transform: uppercase; color: {BRAND}; margin: 0 0 20px; font-weight: 600; }}
      h1 {{ font-family: {SERIF}; font-weight: 500; font-size: 62px; line-height: 1.14; margin: 0 0 20px; letter-spacing: .01em; max-width: 900px; }}
      .rule {{ width: 72px; height: 2px; background: {ORANGE}; margin: 0 0 22px; }}
      .lede {{ font-size: 23px; line-height: 1.55; margin: 0 0 34px; max-width: 780px; }}
      .url {{ position: absolute; left: 78px; bottom: 56px; font-size: 16px; letter-spacing: .16em;
              color: {MUTED}; text-transform: uppercase; }}
      {overlay}
    """
    body = f"""
    <div class="wrap">
      <p class="kicker">{kicker}</p>
      <h1>{title}</h1>
      <div class="rule"></div>
      <p class="lede">{lede}</p>
      <p class="url">world.studionestir.com</p>
    </div>"""
    return page(body, css)


def shoot(html_text: str, out: Path, width: int, height: int, jpeg: bool = False) -> None:
    """Render one HTML block to an image with headless Chrome via Playwright."""
    from playwright.sync_api import sync_playwright

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path("/tmp/_visual_render.html")
    tmp.write_text(html_text, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(out), type="jpeg" if jpeg else "png",
                      **({"quality": 92} if jpeg else {}))
        browser.close()



def to_webp(png_path: Path, target_width: int, quality: int = 92) -> Path:
    """Downscale a 2x render and store it as WebP; the PNG is removed."""
    from PIL import Image

    im = Image.open(png_path).convert("RGB")
    if im.width > target_width:
        im = im.resize((target_width, round(im.height * target_width / im.width)), Image.LANCZOS)
    out = png_path.with_suffix(".webp")
    im.save(out, quality=quality, method=6)
    png_path.unlink()
    return out


def main() -> None:
    audit_output = Path("/tmp/audit-output.txt")
    if not audit_output.exists():
        sys.exit("run emoji_audit.py first and save to /tmp/audit-output.txt")

    slides = [
        ("01-four-gates.png", slide_gates()),
        ("02-audit-run.png", slide_terminal(audit_output.read_text())),
        ("03-before-after.png", slide_before_after()),
        ("04-vocabulary.png", slide_vocabulary()),
        ("05-pitfalls.png", slide_traps()),
    ]
    for name, markup in slides:
        target = OUT / name
        shoot(markup, target, 1200, 750)
        to_webp(target, 1500)

    shoot(
        banner("資料夾 Emoji 命名",
               "一個 emoji，一眼認出一個資料夾。<br>只在不會弄斷任何自動化嘅時候。",
               "Folder Emoji Naming · Free · MIT", True),
        OUT / "hero.png", 1200, 630,
    )
    to_webp(OUT / "hero.png", 2000)
    shoot(
        banner("有些工具，<br>應該安靜地留在手邊。",
               "幾個我們每日真係用嘅工具，安靜地留在手邊。",
               "NESTIR · QUIET TOOLS", True, ROOT / "assets" / "scenes" / "hut.jpg"),
        ROOT / "assets" / "og" / "og-skills-story.jpg", 1200, 630, jpeg=True,
    )
    print("done:", *sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
