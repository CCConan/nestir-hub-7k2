#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
錄音筆整理（公開版 / Public Edition）
====================================

流程：偵測錄音筆 → 複製錄音到電腦（核對大小）→ 轉文字稿 → 語音通知。

⚠️ 公開版同內部版最大分別：
   **唔會刪除錄音筆入面任何檔案。** 複製完會提你「可以拔筆」，
   但刪唔刪、幾時刪，由你自己決定。

用法：
  python3 transcribe.py                          # 自動偵測 /Volumes/*/RECORD
  python3 transcribe.py --source /Volumes/Recorder/RECORD --out ~/Recordings
  python3 transcribe.py --dry-run                # 只列出會複製邊啲檔案
  python3 transcribe.py --skip-asr               # 只複製，唔轉錄

需求：
  macOS（語音通知用 `say`；其他系統會自動跳過）
  Python 3.9+
  ffmpeg（轉 16k mono wav）
  一個 OpenAI 相容的 ASR 服務（預設 http://127.0.0.1:8081/v1/audio/transcriptions）
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

DEFAULT_ASR_URL = "http://127.0.0.1:8081/v1/audio/transcriptions"
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus", ".aac"}


# ---------------------------------------------------------------- utilities
def log(msg: str) -> None:
    print(msg, flush=True)


def human_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"


def find_pen(explicit: str | None) -> Path | None:
    """搵出錄音筆嘅 RECORD 資料夾（唔硬編碼 volume 名）。"""
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_dir() else None
    for vol in Path("/Volumes").glob("*"):
        rec = vol / "RECORD"
        if rec.is_dir() and any(rec.glob("V*.*")):
            return rec
    return None


def list_recordings(folder: Path) -> list[Path]:
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    return sorted(files, key=lambda p: p.name)


def copy_verified(src: Path, dst: Path) -> int:
    """複製到 .part，核對大小一致才改名；唔一致就報錯，唔會當成功。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    shutil.copy2(src, tmp)
    src_size, tmp_size = src.stat().st_size, tmp.stat().st_size
    if src_size != tmp_size:
        tmp.unlink(missing_ok=True)
        raise IOError(f"大小唔一致：來源 {src_size} / 副本 {tmp_size}")
    tmp.replace(dst)
    return dst.stat().st_size


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def duration_seconds(path: Path) -> float | None:
    if not shutil.which("ffprobe"):
        return None
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    try:
        return float(r.stdout.strip())
    except (TypeError, ValueError):
        return None


def to_wav16k(src: Path, out: Path) -> bool:
    if not shutil.which("ffmpeg"):
        return False
    r = run(["ffmpeg", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", str(out)])
    return r.returncode == 0 and out.exists()


def announce(text: str, voice: str | None) -> None:
    """macOS 用 say 讀出提示；其他系統靜靜跳過。"""
    if not shutil.which("say"):
        log(f"[提示] {text}")
        return
    cmd = ["say"]
    if voice:
        cmd += ["-v", voice]
    cmd.append(text)
    try:
        subprocess.run(cmd, check=False)
    except OSError:
        log(f"[提示] {text}")


# ---------------------------------------------------------------------- ASR
def transcribe(wav: Path, asr_url: str, language: str, hotwords: str | None,
               timeout: int = 900) -> str | None:
    """呼叫 OpenAI 相容 /v1/audio/transcriptions；失敗回 None。"""
    boundary = uuid.uuid4().hex
    parts: list[bytes] = []

    def field(name: str, value: str) -> None:
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
        )

    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{wav.name}\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
    )
    parts.append(wav.read_bytes())
    parts.append(b"\r\n")
    field("language", language)
    field("response_format", "text")
    if hotwords:
        field("hotwords", hotwords)
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)

    req = urllib.request.Request(
        asr_url, data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace").strip()
        return text or None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log(f"  ⚠️ ASR 失敗：{exc}")
        return None


# --------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="錄音筆整理（公開版）：複製 → 文字稿 → 語音通知（永不刪筆內檔案）")
    ap.add_argument("--source", help="錄音筆 RECORD 資料夾（預設自動偵測 /Volumes/*/RECORD）")
    ap.add_argument("--out", default=str(Path.home() / "Recordings" / "pen-transcripts"),
                    help="文字稿輸出位置（預設 ~/Recordings/pen-transcripts）")
    ap.add_argument("--asr-url", default=os.environ.get("ASR_URL", DEFAULT_ASR_URL),
                    help=f"OpenAI 相容 ASR 端點（預設 {DEFAULT_ASR_URL}）")
    ap.add_argument("--language", default="auto", help="語言 ISO 碼：yue / en / auto（預設 auto）")
    ap.add_argument("--hotwords", default=os.environ.get("ASR_HOTWORDS"),
                    help="專有名詞，逗號分隔（人名、品牌、產品名）")
    ap.add_argument("--voice", default=os.environ.get("SAY_VOICE"),
                    help="macOS say 聲音（例如 Sinji）；留空用系統預設")
    ap.add_argument("--skip-asr", action="store_true", help="只複製，唔轉錄")
    ap.add_argument("--dry-run", action="store_true", help="只列出會處理嘅檔案")
    ap.add_argument("--force", action="store_true", help="即使已有文字稿都重新處理")
    args = ap.parse_args()

    pen = find_pen(args.source)
    if not pen:
        log("❌ 搵唔到錄音筆（/Volumes/*/RECORD）。請確認已插好，或用 --source 指定資料夾。")
        return 2

    files = list_recordings(pen)
    if not files:
        log(f"ℹ️ {pen} 入面冇錄音檔。")
        return 0

    out_root = Path(args.out).expanduser()
    out_root.mkdir(parents=True, exist_ok=True)

    todo: list[Path] = []
    for f in files:
        folder = out_root / f.stem
        audio = folder / f"完整錄音_{f.stem}{f.suffix.lower()}"
        md = folder / f"文字稿_{f.stem}.md"
        if not args.force and audio.exists() and md.exists():
            log(f"↷ 跳過（已處理）：{f.name}")
            continue
        todo.append(f)

    if not todo:
        log("✅ 冇新錄音需要處理。")
        return 0

    log(f"📥 找到 {len(todo)} 條待處理錄音（來源：{pen}）")
    if args.dry_run:
        for f in todo:
            log(f"   • {f.name}  {human_size(f.stat().st_size)}")
        log("（--dry-run：冇實際複製）")
        return 0

    # ---- 1) 先全部複製（核對大小），然後提示可以拔筆
    copied: list[tuple[Path, Path]] = []
    failures = 0
    new_copies = 0
    for f in todo:
        target = out_root / f.stem / f"完整錄音_{f.stem}{f.suffix.lower()}"
        try:
            if target.exists() and not args.force and target.stat().st_size == f.stat().st_size:
                log(f"↷ 已複製過（略過複製）：{target.name}")
                copied.append((f, target))
                continue
            size = copy_verified(f, target)
            copied.append((f, target))
            new_copies += 1
            log(f"✅ 複製 {f.name} → {target}  ({human_size(size)})")
        except Exception as exc:  # noqa: BLE001 - 逐個檔案報錯，唔中斷其他
            failures += 1
            log(f"❌ 複製失敗 {f.name}：{exc}")

    if new_copies:
        announce(f"錄音資料 {new_copies} 個已經複製到電腦，可以拔掉錄音筆", args.voice)
        log("🔔 已發出提示：可以拔掉錄音筆")
        log("⚠️ 公開版唔會刪除錄音筆內任何檔案 —— 要清空請自己喺 Finder 刪。")

    # ---- 2) 逐條轉錄
    if args.skip_asr:
        log("（--skip-asr：唔轉錄）")
        return 0 if failures == 0 else 1

    ok = 0
    with tempfile.TemporaryDirectory(prefix="pen-asr-") as tmpdir:
        for src, audio in copied:
            rid = src.stem
            folder = audio.parent
            md = folder / f"文字稿_{rid}.md"
            if md.exists() and not args.force:
                ok += 1
                continue
            wav = Path(tmpdir) / f"{rid}.wav"
            log(f"🎧 轉錄 {rid} …")
            if not to_wav16k(audio, wav):
                log("  ⚠️ 冇 ffmpeg 或轉檔失敗，跳過轉錄（錄音已安全複製）")
                continue
            text = transcribe(wav, args.asr_url, args.language, args.hotwords)
            dur = duration_seconds(audio)
            header = [
                f"# 文字稿 {rid}",
                "",
                f"- 來源：`{src}`",
                f"- 複製時間：{datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}",
                f"- 大小：{human_size(audio.stat().st_size)}",
            ]
            if dur:
                header.append(f"- 時長：{dur/60:.1f} 分鐘")
            header += ["", "---", ""]
            body = text if text else "（ASR 未能產生文字。錄音檔已保留，可稍後重跑。）"
            md.write_text("\n".join(header) + body + "\n", encoding="utf-8")
            (folder / f"文字稿_{rid}.json").write_text(
                json.dumps({"id": rid, "asr_url": args.asr_url, "language": args.language,
                            "chars": len(text or ""), "ok": bool(text)},
                           ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            if text:
                ok += 1
                log(f"  ✅ 文字稿：{md}")
            else:
                log(f"  ⚠️ 冇文字，已寫入提示：{md}")

    if ok:
        announce(f"錄音整理完成，{ok} 份文字稿已經儲存", args.voice)
        log(f"🔔 已發出提示：錄音整理完成（{ok} 份）")

    log("")
    log(f"📁 輸出位置：{out_root}")
    log("🔒 錄音筆內檔案：全部保留（公開版設計如此）。")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
