"""Read account quota through Codex's documented app-server RPC, without inference."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import time


def normalize(result):
    buckets = result.get("rateLimitsByLimitId") or {}
    bucket = buckets.get("codex") or result.get("rateLimits")
    if not bucket:
        raise ValueError("Codex 未有提供用量資料")
    windows = []
    for name in ("primary", "secondary"):
        w = bucket.get(name)
        if not w or w.get("usedPercent") is None:
            continue
        windows.append({"remaining": max(0, min(100, 100 - float(w["usedPercent"]))),
                        "minutes": w.get("windowDurationMins"), "reset": w.get("resetsAt")})
    if not windows:
        raise ValueError("用量視窗暫時無法取得")
    return {"windows": windows, "updated": time.time()}


def read_usage():
    candidates = [
        Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"),
        Path("/Applications/Codex.app/Contents/Resources/codex"),
        Path.home() / ".local/bin/codex",
    ]
    binary = next((p for p in candidates if p.is_file()), None)
    if binary is None:
        raise RuntimeError("找不到 Codex，請先安裝或開啟 Codex")
    proc = subprocess.Popen([str(binary), "app-server", "--listen", "stdio://",
                             "-c", 'model_provider="openai"',
                             "-c", "analytics.enabled=false"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    pending = b""
    deadline = time.monotonic() + 35

    def send(message):
        proc.stdin.write((json.dumps(message) + "\n").encode())
        proc.stdin.flush()

    def receive(identifier):
        nonlocal pending
        while time.monotonic() < deadline:
            while b"\n" in pending:
                line, pending = pending.split(b"\n", 1)
                try:
                    message = json.loads(line)
                except ValueError:
                    continue
                if message.get("id") == identifier:
                    if "error" in message:
                        raise RuntimeError("Codex 用量讀取失敗，請檢查登入狀態")
                    return message.get("result", {})
            ready, _, _ = select.select([proc.stdout], [], [], max(0, deadline - time.monotonic()))
            if not ready:
                break
            chunk = os.read(proc.stdout.fileno(), 65536)
            if not chunk:
                break
            pending += chunk
        raise TimeoutError("讀取逾時，稍後會自動重試")

    try:
        send({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "codex_usage_menu", "title": "Codex Usage", "version": "1.0"}}})
        receive(1)
        send({"method": "initialized"})
        send({"id": 2, "method": "account/rateLimits/read"})
        return normalize(receive(2))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    try:
        print(json.dumps(read_usage(), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        sys.exit(1)
