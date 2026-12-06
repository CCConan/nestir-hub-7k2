#!/bin/bash
# Codex 額度選單 — 安裝器
# 只會建立 ~/Applications/Codex Usage.app 和一個 LaunchAgent，不會改動 Codex 本身。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/Applications/Codex Usage.app"
PLIST="$HOME/Library/LaunchAgents/com.studionestir.codex-usage.plist"
LABEL="com.studionestir.codex-usage"

say() { printf '%s\n' "$*"; }
fail() { printf '錯誤：%s\n' "$*" >&2; exit 1; }

command -v swiftc >/dev/null 2>&1 || fail "找不到 swiftc。請先安裝 Xcode Command Line Tools：xcode-select --install"
command -v python3 >/dev/null 2>&1 || fail "找不到 python3。請先安裝 Python 3。"

say "→ 建立 app bundle..."
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
swiftc -O "$ROOT/main.swift" "$ROOT/AlertPolicy.swift" \
  -framework AppKit -o "$APP/Contents/MacOS/CodexUsage"
cp "$ROOT/usage.py" "$APP/Contents/Resources/usage.py"
cp "$ROOT/Info.plist" "$APP/Contents/Info.plist"
chmod +x "$APP/Contents/MacOS/CodexUsage"

if command -v codesign >/dev/null 2>&1; then
  codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true
fi

say "→ 建立 LaunchAgent..."
mkdir -p "$(dirname "$PLIST")"
python3 - "$PLIST" "$LABEL" "$APP/Contents/MacOS/CodexUsage" <<'PY'
import plistlib
import sys

path, label, executable = sys.argv[1:4]
data = {
    "Label": label,
    "ProgramArguments": [executable],
    "RunAtLoad": True,
    "LimitLoadToSessionType": "Aqua",
    "KeepAlive": {"SuccessfulExit": False},
    "ThrottleInterval": 30,
}
with open(path, "wb") as handle:
    plistlib.dump(data, handle)
PY

say "→ 載入 LaunchAgent..."
launchctl bootout "gui/$(id -u)" "$PLIST" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
launchctl enable "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true

open "$APP" >/dev/null 2>&1 || true

say ""
say "✅ 安裝完成。"
say "   選單欄應該出現「Codex …」；第一次讀取可能需要幾秒。"
say "   移除：見 README.md 的「移除」一節。"
