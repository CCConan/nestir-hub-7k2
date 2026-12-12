# DEV SSOT — NESTIR 網頁入口（world.studionestir.com）

> **這是什麼**：呢個 project 嘅「唯一開發真相檔」（Single Source of Truth）。
> **能力**：任何人（或 AI）隔幾個月返嚟，只讀呢一份就可以接手；重要決定、現狀、靈感都寫喺度。
> **為何喺度**：Conan 要求每個項目都必須有開發 SSOT，防止進度斷層、防止重複摸索。

| 項目 | 值 |
|---|---|
| 最後更新 | 2026-12-09 |
| 維護 | Conan ＋ Nana（Hermes） |
| Repo／部署根 | `~/Developer/Software/NESTIR 網頁入口/web`（獨立 git repo；`web/` 被父層 repo ignore） |
| 本檔位置 | `web/DEV-SSOT.md`（已列入 `.assetsignore` → 唔對外 serve） |
| 模板 | `web/DEV-SSOT-TEMPLATE.md`（新項目複製改名即用） |
| Live | `https://world.studionestir.com/` |
| 部署 | Cloudflare Worker `gateway`（`workers/gateway`，`npx wrangler@4 deploy`） |

---

## 0. 復工 5 步（隔幾耐都照做）

1. `cd "~/Developer/Software/NESTIR 網頁入口/web" && git status && git log --oneline -10`
2. 讀本檔 §2 現狀 ＋ §6 未完成 → 對照 `git status`，分清邊啲係自己、邊啲係其他 AI 未 commit 嘅工作（**唔好覆蓋**）
3. 本地起 server：`npm run dev`（`python3 -m http.server 4173`）
4. 改完必跑：Playwright 截圖 ＋ 檢查 `pageerror`（見 §5）
5. 部署前確認 gate 狀態（§3）→ `cd workers/gateway && npx --yes wrangler@4 deploy`

---

## 1. 一句話定位

NESTIR 嘅**世界入口網站**：靜態 HTML＋少量 JS（無 build step）、3D／像素實驗場、產品目錄、故事頁。
目標：把 3D 打印產品（Studio Nestir）同世界觀包裝成一個可探索嘅網頁空間。

---

## 2. 現狀快照（2026-12-09）

### 頁面地圖

| 類型 | 檔案 |
|---|---|
| 入口 | `index.html`、`lobby.html`（`lobby.bundle.js` 由 esbuild 出）、`myroom.html` |
| 場景系列 | `scenes.html`（總覽）＋ `scene-town.html`、`scene-cafe.html`、`scene-garden.html`、`scene-hut.html`、`scene-street.html` |
| 小鎮 3D | `town/index.html`（three.js 等角小鎮，8 攤位：4 真 GLB＋4 實物相看板） |
| 產品／商店 | `printshop.html`、`shop/`、`receipt.html` |
| 其他 | `missionrelay.html`、`wealth.html`、`words.html`、`story.html`、`pixel-lab.html`、`first-light.html`、`account.html`、`skills.html`、`source.html`、`mobile-homes.html` |
| 資源 | `assets/`（含 `assets/products/<slug>/01.webp`、`assets/scenes/product-town.jpg`、`assets/models-glb/`、`assets/vase/`）、`src/`、`scripts/` |

### 技術事實

- **零 build step**：全部 HTML 直接 served；只有 `lobby.bundle.js` 用 esbuild（`npm run build:lobby`）。
- **零 CDN**：three.js 等全部放本地 `town/vendor/`（`three.module.js` r169、`OrbitControls`、`GLTFLoader`、`BufferGeometryUtils`）。
- `package.json` 只有 `vgpu` 一個 dep ＋ esbuild（dev）。
- `.assetsignore`：`node_modules`、`.git`、`package.json`、`.gitignore`、`.DS_Store`（部署時剔走）。
- `.gitignore`：`node_modules/`、`cafe-chico-source`、`*.log`、**`README.md`** ← 注意 README 係故意唔入 git。

### 最近完成（2026-12）

| 日期 | 事項 | 證據 |
|---|---|---|
| 12-09 | 產品小鎮上線：`scene-town.html` ＋ `town/`（4 GLB 由 3MF／STL 轉、減面至 ≤15k）＋ `scenes.html` teaser | commit `436ff61`、worker Version `47d9cfbc` |
| 12-09 | `town/index.html` 加 `renderViews()`（正交四視圖匯出）＋ `_stack-subject.html`（單件四視圖 renderer）→ sprite-stacking A/B 工具 | commit `acfdaec` |
| 12-09 | 開發 SSOT 建立（10 節）＋移到 repo 根＋模板 `DEV-SSOT-TEMPLATE.md` | commit `8788bc3`、`4597470`、本檔 |
| 12-10 | 首頁比較區改成 **6 張卡並列**（平滑 3D／像素化／線稿／層紋／雙色／熔岩發光），逐張排隊載入、同一時間只開一條 stream，全部對齊同一時間軸（基準片 + playbackRate 微調，完整下載才 seek）；每條 480 闊 crf34（268–538KB）減低 decode 同頻寬壓力 | `assets/vase/magma-vase-spin-{wire,layer,duo,glow}.webm`、`src/vase-spin.js` |
| 12-10 | 首頁加「平滑 3D vs 像素化」比較卡（同角度同時播放、自動同步）：像素版 = 180×180 低解像 render → 4× 最近鄰 → 48 色調色板 → 二值 alpha；WebM 268KB | `assets/vase/magma-vase-spin-pixel.webm` |
| 12-09 | 首頁加「熔岩花瓶 360°」展示區（`vase-spot`）：透明背景 VP9 WebM（180 幀、7.5s 無縫循環、953KB）＋動態 WebP 後備，WebM 唔支援時自動切換；IntersectionObserver 延遲載入 | `src/vase-spin.js`、`assets/vase/magma-vase-spin.webm` |
| 12-09 | GLB 集中：4 件小鎮模型＋熔岩花瓶上色版移入 `assets/models-glb/`，`town/index.html` 同 `_stack-subject.html` 路徑已改，本地 4/4 載入 200、`pageerror 0` | `assets/models-glb/README.md` |
| 12-09 | 熔岩花瓶三路線實測：灰 GLB → 頂點色上色 → 靜態／12 角度轉盤／可互動真 3D 全部成功 | pack `3D資產藝術像素化相機自由_…/06-magma-vase-3-routes.md`、`demo/asset-magma-*` |
| 12-09 | 瀏覽器實測：拖拽 azimuth `109.3°`、`pageerror 0`、pin 點擊開產品卡成功 | `~/.hermes/cache/scratch/town-click.py` |

---

## 3. 部署與 Gate（最重要嘅營運知識）

- 服務係 **Cloudflare Worker** `gateway`（`workers/gateway/src/index.js`），不是 Pages 直傳。
- 部署指令：`cd workers/gateway && npx --yes wrangler@4 deploy`（版本號會印出，例：`47d9cfbc`）。
- **Gate**：`workers/gateway/wrangler.toml` 有 `GATE_ENABLED`／`GATE_KEY`。
  - 現時 `GATE_ENABLED=1` → 全站 403「整理中」，要 `?gate=<key>` 入 cookie 才可瀏覽。
  - ⚠️ **`GATE_KEY` 嘅值唔准寫入任何文件、截圖、commit**（只可喺 wrangler.toml 本身）。
  - 決定未拍板：**保持現狀**（整理中）定 **關閘**（`GATE_ENABLED=0` 再 deploy）→ 見 §7 待決。
- 部署後驗收：`curl -I https://world.studionestir.com/scene-town.html` 應該 200（或 403 代表 gate 生效）。

---

## 4. 關鍵決策記錄（ADR 式）

| 日期 | 決策 | 理由 |
|---|---|---|
| 2026-12 | 產品小鎮放 `web/town/` ＋ `scene-town.html`，不另開 repo | 同站同 gate、同 deploy 流程；避免多一套基建 |
| 2026-12 | 8 攤位＝4 真 GLB（碟架／時鐘架／熔岩花瓶／AMS 標籤）＋4 實物相看板（手機座／Mighty+ 底座／Lego 耳機架／Switch 2 外殼） | 部分產品無合適 3D 檔或轉檔成本高；相看板保住產品真實感 |
| 2026-12 | three.js 全本地 vendored、零 CDN | 離線可跑、唔受 CDN 中斷影響、gate 內都可載入 |
| 2026-12 | iframe 移除 `sandbox`，只留 `allow="fullscreen"` | sandbox 令 Three canvas 唔穩定 |
| 2026-12 | 產品相看板 640×470、`NEED_W/H` 16.6/12.3、地面 29 | 經 vision 覆核調到字清、模型夠大、唔切邊 |
| 2026-12-09 | SSOT 由 `web/src/` 移到 repo 根 `web/DEV-SSOT.md` | 「一開 repo 就見到」；`src/` 只放程式碼；兩種位置都已在 `.assetsignore`，一樣唔對外 |
| 2026-12-09 | SSOT 模板通用化（10 節）＋另存 `DEV-SSOT-TEMPLATE.md` | Conan 要管理大量項目；一次定模板，之後每個新項目複製即用，格式統一 |
| 2026-12-09 | 3D 檔本身無色 → 用 `trimesh` 寫頂點色／PBR baseColor 後製，唔改 renderer | 一次上色，所有 renderer（Ink Studio／three.js／Blender）通用；毋須 UV |
| 2026-12-09 | 「新項目」定義：有新 repo 或新生產目標才算；同一網站加頁面唔算 | 太寬會濫開檔、太窄會斷記錄；界線＝可否獨立交付 |
| 2026-12-09 | 所有 3D 資產一律先轉 **GLB**（置中／最長邊 1.35／≤15k 面／Z-up→Y-up） | 單一檔最穩、三家 renderer 直讀；避免 OBJ＋MTL、glTF＋BIN 漏檔 |

---

## 5. 驗證方法（唔可以靠肉眼自述）

- 本地：`python3 -m http.server 4173`（或 `npm run dev`）
- Playwright（Chrome channel）截圖 → `vision_analyze` 覆核版面
- 互動測試：拖拽前後讀 `camera.azimuth`／`panelOpen`（`town/index.html` 有 `window.__scene` 測試鉤子）
- 必看：`pageerror` 要係 `0`；console warning 只接受 deprecation 類
- 部署後：`curl -I` ＋ 真頁面截圖（gate 內要帶 cookie）

---

## 6. 未完成／進行中（2026-12-09 狀態）

| 項目 | 狀態 | 下一步 |
|---|---|---|
| `town/index.html` `renderViews()` patch | ✅ 已 commit `acfdaec` | — |
| `town/_stack-subject.html` | ✅ 已 commit `acfdaec` | — |
| Sprite-stacking A/B 對比 | 只做到像素 sheet（`sheet_town_x3.png`、`sheet_dish_x3.png`） | 未跑 `views_to_slices.py`＋`render_strip.py`，未拼三路對比圖 |
| Gate 決定 | 全站 403 中 | 等 Conan：保持 or 關閘（§7） |
| 像素風網頁插圖 | ✅ 三路線已實測（靜態／轉盤／真 3D） | 揀一兩件產品正式入頁；見 pack `06-magma-vase-3-routes.md` |
| SSOT 模板試行 | ✅ 模板已建 | 下一個新項目開工時複製，驗證夠唔夠用 |

---

## 7. 待決問題（Open Questions）

1. **Gate**：正式對外之前，要唔要開閘？開之前要唔要先補 404／robots／sitemap？
2. 產品小鎮要唔要加更多產品（現時 8 件；`printshop.html` 有完整清單）？
3. 手機版小鎮 pin 仍然偏密（已 clamp，但 8 件都出現）；要唔要分組？

---

## 8. 💡 靈感／筆記（Ideas Parking Lot）

> 規則：任何「唔想即刻做但唔想唔記得」嘅念頭寫喺呢度，帶日期。做完就搬去 §4 或刪。

### 2026-12-09 · 像素風產品插圖（來自 Ink Studio 研究）

- **問題**：Ink Studio 出嘅係「有像素效果嘅 3D 檔」定「一堆平面圖」？
- **答案（已核實）**：**平面圖（PNG raster）**。
  - `render` → 1 張 PNG（900×620，約 60–650 ms／張）
  - `turn --n 8` → 一張 2400×840 嘅 PNG，內含 8 個角度
  - 輸入才係 3D：**直接支援 `.obj`／`.gltf`／`.glb`**；`.3mf`／`.stl` 唔支援，要先轉（pack 內附 `scripts/to-glb.py`，實測 3MF→GLB 167 ms 成功）。
- **對網頁插圖嘅三條路線**：
  1. **靜態插圖**：直接用 PNG／WebP → 最便宜，適合 banner、產品卡、故事頁插圖。
  2. **轉盤插圖**：8–36 角度 sprite sheet ＋ JS 按滑鼠／捲動換 frame → 睇落似 3D，實際只係圖（舊 sprite-stacking 路線）。
  3. **真 3D**：保留 GLB ＋ three.js 像素化 shader → 可自由轉、可實時改光；成本最高（即係 `town/` 已經做緊嘅事）。
- **素材位置**：`~/.hermes/workspace/materials/素材包合集_Assets-Collection/3D資產藝術像素化相機自由_Ink-Studio-Pixel-Splat-2026-12/`
  （`demo/asset-nestir-*` 有 4 件產品嘅單張＋8 角度轉盤，可直接試排版）
- **建議**：先用路線 1 出 2–3 張測試 banner（零風險），睇世界觀啱唔啱，再決定要唔要做轉盤互動。

### 2026-12-09 · 三路線已用熔岩花瓶驗證（唔再係概念）

- 原始 GLB 無色 → `trimesh` 寫 4 段熔岩漸變頂點色 → 三條路線全部出到成品。
- 靜態 296 ms／900×620；轉盤 12 角度 2400×1260；真 3D 網頁 `pageerror 0`、拖曳真轉到（azimuth 0.670 → −2.176）。
- 成品同可跑 demo：pack `demo/asset-magma-*`、`demo/interactive-magma-vase/`；一頁說明 `06-magma-vase-3-routes.md`。
- 結論：**「灰模 → 上色 → 三種成品」已打通**，日後任何產品換 GLB 即可重用。

### 2026-12-09 · 其他

- 遊戲資產生產線研究（`GameFactory-3A`）有個「三層合約 UI→Mechanic→runtime」概念，同網頁嘅「頁面→資料→渲染」可以類比；將來如果網頁有多個互動場景，可以參考佢嘅 `mechanic_contract.json` 做法。

---

## 9. 重要檔案索引

| 作用 | 路徑 |
|---|---|
| 小鎮 3D 主體 | `town/index.html`（496 行＋`renderViews()`） |
| 小鎮模型 | `assets/models-glb/{dish-rack,clock-stand,magma-vase,ams-number-tag}.glb`（集中資料夾，含 README） |
| 首頁花瓶動畫 | `assets/vase/{magma-vase-spin.webm,magma-vase-spin.webp,poster.png}`＋`src/vase-spin.js`（WebM VP9 alpha 主、動態 WebP 後備） |
| 像素化版 | `assets/vase/{magma-vase-spin-pixel.webm,magma-vase-spin-pixel.webp,poster-pixel.png}`（48 色、4× 像素格、同一鏡頭） |
| 效果畫廊其餘 4 款 | `assets/vase/magma-vase-spin-{wire,layer,duo,glow}.{webm,webp}`＋`*-poster.png`（線稿＝EdgesGeometry 34°；層紋＝每 4px 暗線；雙色＝亮度映射兩隻墨；發光＝暖色 screen blend） |
| 小鎮產品相 | `town/products/*.webp`（8 張，由 `assets/products/<slug>/01.webp` 複製） |
| three.js vendor | `town/vendor/{three.module.js,controls/,loaders/,utils/}` |
| 正式頁 | `scene-town.html`（三個 tab：3D／產品／玩法） |
| 入口 teaser | `scenes.html`（產品小鎮卡＋進度表第 ⑧ 列） |
| 部署 | `../workers/gateway/`（`src/index.js`、`wrangler.toml`） |
| 開發 SSOT | `DEV-SSOT.md`（本檔）｜模板 `DEV-SSOT-TEMPLATE.md` |
| 截圖證據 | `~/.hermes/cache/scratch/shots-final/`（暫存，會過期） |

---

## 10. 文件紀律

- 呢份 SSOT 係**唯一**進度真相；其他散落筆記唔算數。
- 每次完成一件事 → 更新 §2；每個決定 → 加 §4 一行；每個未做念頭 → §8。
- 唔放 credential、唔放 gate key、唔放客戶私隱。
- 大型改動前先 `git commit` checkpoint；改完即刻 commit（唔好留未提交工作過夜）。
- 新項目開工：複製 `DEV-SSOT-TEMPLATE.md` 改名 `DEV-SSOT.md`（跨項目母本：`~/.hermes/workspace/templates/開發進度唯一真相檔模板_DEV-SSOT-Template.md`）。
- 十節係固定骨架；項目真係需要額外章節（例如 glossary）加在 §10 之後，唔好插入中間、唔好重新編號。

### 首頁花瓶：12 款「不同技術」（2026-12-11）

在原本同一管線的 6 款效果之上，追加 6 款由素材包記錄的不同工具／資料表示：

| 卡 | 技術 | 來源／工具 |
|---|---|---|
| 像素 splat | CLI 逐角度 render（180 次 `--camera-orbit`） | `3D資產藝術像素化相機自由_Ink-Studio-Pixel-Splat-2026-12` |
| 漫畫網點 | MangaScreen `finish()`（OpenCV，45° 網點） | `漫畫網點轉換_MangaScreen-ComfyUI-2026-12`（本機節點直接 import） |
| 法線重打光 | 法線 pass + 旋轉光源 Lambert（albedo 保留） | `像素藝術動態立體光影_SpriteFusion-Normal-Map-2026-10-21` |
| 體素方塊 | trimesh voxelized → InstancedMesh | `體素建模_Goxel-Voxel-Editor-2026-12`（同資料表示） |
| 熱成像 | 亮度→鐵虹色階 | 後製（無包，參考熱像儀色階） |
| 剪紙分層 | 分位數切層＋投影＋描邊 | 後製 |

全部 12 張卡並列、逐張排隊載入、同一絕對時鐘同步（實測 12 條誤差 < 0.1 秒）。

## 影像實驗室（image-lab.html）

- 用途：把首頁花瓶畫廊的 12 款技術，再加「立體擺動」，套用在兩張相片上，全部做成循環動畫。
- 兩張來源相：廢墟修道院油畫（abbey，4096×2938）、CRT 房間（crt，896×1344）。
- 每張相 13 個效果卡：立體擺動、2.5D 推進、像素化、線稿、層紋、雙色、熔岩發光、像素 splat、漫畫網點、法線重打光、體素方塊、熱成像、剪紙分層。
- 生成腳本：`~/.hermes/cache/scratch/scenelab/gen_scene_effects.py`（每效果 72 幀 = 3 秒 @24fps，W=520）。
- 輸出：`assets/lab/<相>-<效果>.webm`（520 闊、VP9、crf36、yuv420p、無 alpha）＋ `-poster.jpg`；原圖 `-original.jpg` 720 闊。
- **結構（2026-12-11 改）**：總覽 `image-lab.html` **只放海報 `<img>`，零 video**；每款效果各自一頁 `lab/<相>-<效果>.html`（共 28 頁，含 2 張原圖），一頁只播一條片。原因：26 條片同頁太卡。
- 生成器：`dev/gen_image_lab.py` — 由總覽頁解析每張卡（名／說明／aspect／poster／video），出 28 個詳情頁並重寫總覽卡做 `<a>` + 海報；改內容後重跑即可。
- 詳情頁：大影片（autoplay loop muted playsinline preload=auto）＋效果說明＋上／下一款＋返回實驗室；相對路徑 `../`。
- 舊 `src/image-lab.js`（3 條並行＋IntersectionObserver）已不再被引用，保留作備份。
- 手機：390px 單欄，caption 15px／13px。
- 漫畫網點：輸入先做 2–98% 自動色階，再 `MS.finish(rgb, 140, 0.80, 0.50, ...)`，暗相／亮相共用同一組參數。
- 首頁入口：`index.html` nav「影像實驗室」＋畫廊下方按鈕。
