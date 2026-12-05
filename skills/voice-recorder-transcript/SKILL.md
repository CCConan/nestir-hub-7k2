---
name: voice-recorder-transcript
description: 錄音筆自動整理（公開版）—— 插上錄音筆，複製錄音到電腦、轉成文字稿，並用語音提示「可以拔筆」「整理完成」。公開版永不刪除錄音筆內檔案。
---

# 錄音筆整理 · Voice Recorder → Transcript

> 公開版設計原則：**只複製，不刪除。** 你的錄音筆由你自己掌管。

## 什麼時候用

- 用錄音筆（DISTANCEE、白牌筆、任何 USB 顯示為磁碟的機型）錄完一段會議／想法
- 想盡快拿到文字稿，又不想逐條拖拉、開 app、等上載
- 想在拔筆前得到一句清楚提示：「可以拔了」

## 前置需求

| 項目 | 要求 | 檢查 |
|---|---|---|
| 系統 | macOS（語音提示用 `say`；Linux 仍可複製＋轉錄，只會印出提示） | `sw_vers` |
| Python | 3.9+ | `python3 -V` |
| ffmpeg | 轉 16 kHz 單聲道 | `ffmpeg -version` |
| ASR | 任何 OpenAI 相容 `/v1/audio/transcriptions` | 見下 |

ASR 可以是：

- 本機 llama.cpp / Whisper server（例如 `http://127.0.0.1:8081/v1/audio/transcriptions`）
- LM Studio、Ollama（有 OpenAI 相容層）、faster-whisper server
- 任何雲端 OpenAI 相容服務（自行加 key 到你的客戶端／代理）

> 沒有 ASR 也可以先用 `--skip-asr`：複製功能照用，之後再補轉錄。

## 快速開始

```bash
# 1) 插上錄音筆，等它出現在 /Volumes
# 2) 先看會處理什麼（不會寫入任何東西）
python3 transcribe.py --dry-run

# 3) 正式跑：自動偵測 /Volumes/*/RECORD
python3 transcribe.py --language auto

# 廣東話＋英文混雜，建議明確指定：
python3 transcribe.py --language yue --hotwords "NESTIR,Studio Nestir,FANKO"
```

輸出：

```
~/Recordings/pen-transcripts/
└── V20261026_143012/
    ├── 完整錄音_V20261026_143012.WAV
    ├── 文字稿_V20261026_143012.md
    └── 文字稿_V20261026_143012.json
```

## 流程（腳本實際做什麼）

1. **偵測**：掃 `/Volumes/*/RECORD`，找 `V*.*` 錄音檔；也可 `--source` 指定。
2. **跳過已處理**：同一個錄音 ID 已有文字稿就不再重做（`--force` 可強制）。
3. **複製＋核對**：先寫 `.part`，比對大小一致才改名；不一致即報錯，不當成功。
4. **語音提示（第一句）**：`錄音資料 N 個已經複製到電腦，可以拔掉錄音筆`
5. **轉錄**：ffmpeg → 16 kHz mono → POST 到 ASR → 寫 Markdown（含來源、時間、大小、時長）。
6. **語音提示（第二句）**：`錄音整理完成，N 份文字稿已經儲存`

## 安全規則（請保留）

- **永不刪除**錄音筆內任何檔案；腳本沒有 `unlink`／`rm` 錄音筆路徑的程式碼。
- 不覆寫已有文字稿，除非 `--force`。
- 複製失敗會逐條報錯，不會靜靜當成功。
- 語音提示只用於本地 `say`，不上傳任何文字到第三方。

## 參數

| 參數 | 預設 | 說明 |
|---|---|---|
| `--source` | 自動偵測 | 錄音筆 `RECORD` 資料夾 |
| `--out` | `~/Recordings/pen-transcripts` | 輸出位置 |
| `--asr-url` | `http://127.0.0.1:8081/v1/audio/transcriptions` | OpenAI 相容端點（也可用 `ASR_URL` 環境變數） |
| `--language` | `auto` | `yue`／`en`／`auto`；粵英混雜建議 `yue` |
| `--hotwords` | 無 | 專有名詞，逗號分隔（也可用 `ASR_HOTWORDS`） |
| `--voice` | 系統預設 | macOS `say` 聲音，例如 `Sinji`（也可用 `SAY_VOICE`） |
| `--skip-asr` | 否 | 只複製 |
| `--dry-run` | 否 | 只列出 |
| `--force` | 否 | 重做已有文字稿 |

## 疑難排解

- **找唔到錄音筆**：確認 Finder 見到磁碟；用 `--source` 指向含錄音的資料夾。
- **ASR 失敗**：先 `curl http://127.0.0.1:8081/v1/models` 確認服務在跑；或加 `--skip-asr` 先複製。
- **冇聲音提示**：非 macOS 會自動改為文字提示；macOS 可在「系統設定 → 輔助使用 → 語音內容」確認聲音已下載。
- **檔案好大**：腳本已在 ASR 前轉 16 kHz mono，原始檔仍保留以便重跑。

## 想改成「複製後自動刪除」？

那是進階選項，預設**不提供**。若你清楚風險，可自行在流程最後加一步，先確認：

1. 文字稿已成功寫入（`ok=True`）
2. 備份已完成（Time Machine 或外接碟）
3. 才刪除錄音筆內對應檔案

公開版刻意不做這件事：一次錯誤的刪除，救不回來。
