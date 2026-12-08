#!/usr/bin/env bash
# Progress Bubbles installer — Hermes Agent progress-summary component.
# Idempotent: re-running after `hermes update` re-applies the patch safely.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
AGENT="${AGENT_DIR:-$HERMES_HOME/hermes-agent}"
PATCH="$HERE/patch/progress-bubbles.patch"
CONFIG="$HERMES_HOME/config.yaml"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$HERMES_HOME/backups/progress-bubbles-install-$STAMP"

say()  { printf '%s\n' "$*"; }
fail() { printf '✗ %s\n' "$*" >&2; exit 1; }

[ -f "$PATCH" ] || fail "找不到 patch：$PATCH"
[ -d "$AGENT" ] || fail "找不到 Hermes Agent 目錄：$AGENT（設定 AGENT_DIR 或 HERMES_HOME）"
[ -f "$AGENT/gateway/run_turn.py" ] || fail "$AGENT 唔似 Hermes Agent 安裝（缺 gateway/run_turn.py）"

FILES=(agent/display.py gateway/display_config.py gateway/run_turn.py gateway/run_turn_runner.py gateway/turn_context.py)

# 1) 備份原檔
mkdir -p "$BACKUP"
for f in "${FILES[@]}"; do
  mkdir -p "$BACKUP/$(dirname "$f")"
  cp "$AGENT/$f" "$BACKUP/$f"
done
say "✓ 已備份 5 個原檔 → $BACKUP"

# 2) 已套用就跳過
if git -C "$AGENT" apply --reverse --check "$PATCH" 2>/dev/null; then
  say "• Patch 似乎已經套用（reverse-check 成功），跳過。"
elif git -C "$AGENT" apply --check "$PATCH" 2>/dev/null; then
  git -C "$AGENT" apply "$PATCH"
  say "✓ git apply 成功"
elif (cd "$AGENT" && patch -p1 --dry-run -s < "$PATCH" >/dev/null 2>&1); then
  (cd "$AGENT" && patch -p1 -s < "$PATCH")
  say "✓ patch -p1 成功（git apply 唔適用，已用 patch 指令）"
else
  fail "Patch 唔適用於呢個版本嘅 Hermes（多半係版本唔同咗）。建議：先睇 README『適用版本』，或者等組件更新。原檔已備份喺 $BACKUP。"
fi

# 3) config：喺 cleanup_progress: true 後面補 progress_summary: true
if [ -f "$CONFIG" ]; then
  python3 - "$CONFIG" <<'PYEOF'
import re, sys, pathlib
import os
p = pathlib.Path(sys.argv[1])
s = p.read_text()
targets = {x.strip() for x in os.environ.get("PROGRESS_BUBBLES_PLATFORMS", "discord").split(",") if x.strip()}
out, n, skipped, seen = [], 0, 0, []
lines = s.splitlines(keepends=True)
cur = None
for i, line in enumerate(lines):
    out.append(line)
    pm = re.match(r"^    ([A-Za-z0-9_]+):\s*$", line)   # platform block under display.platforms
    if pm:
        cur = pm.group(1)
        continue
    m = re.match(r"^(\s*)cleanup_progress:\s*true\s*$", line)
    if not m or cur not in targets:
        continue
    nxt = lines[i + 1] if i + 1 < len(lines) else ""
    if re.match(r"^\s*progress_summary:", nxt):
        skipped += 1
        seen.append(cur)
        continue
    out.append(f"{m.group(1)}progress_summary: true  # 完成撮要行（progress-bubbles component）\n")
    n += 1
    seen.append(cur)
if n:
    p.write_text("".join(out))
    print(f"✓ config 已喺 {sorted(set(seen))} 插入 progress_summary: true（{n} 處；{skipped} 處已存在）")
elif skipped:
    print(f"• {sorted(set(seen))} 已有 progress_summary，跳過")
else:
    print(f"• 找唔到目標平台（{sorted(targets)}）嘅 `cleanup_progress: true` 錨點 —— 請自行喺該 block 加 `progress_summary: true`")
PYEOF
  python3 -c "import yaml,sys; yaml.safe_load(open('$CONFIG')); print('✓ config.yaml YAML 驗證通過')" \
    || fail "config.yaml 驗證失敗！請用備份還原：$BACKUP（config 未有自動備份，小心）"
else
  say "• 找不到 $CONFIG，跳過 config 步驟（可手動加 progress_summary: true）"
fi

# 4) 編譯驗證
python3 -m py_compile "$AGENT/agent/display.py" "$AGENT/gateway/display_config.py" \
  "$AGENT/gateway/run_turn.py" "$AGENT/gateway/run_turn_runner.py" "$AGENT/gateway/turn_context.py" \
  || fail "py_compile 失敗！請用備份還原：$BACKUP"
say "✓ py_compile 通過"

say ""
say "✅ 安裝完成。重啟 gateway 先生效："
say "   hermes gateway restart"
say "   卸載：$HERE/uninstall.sh"
