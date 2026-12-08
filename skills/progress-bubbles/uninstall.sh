#!/usr/bin/env bash
# Progress Bubbles uninstaller — reverses the patch; optionally purges config keys.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
AGENT="${AGENT_DIR:-$HERMES_HOME/hermes-agent}"
PATCH="$HERE/patch/progress-bubbles.patch"
CONFIG="$HERMES_HOME/config.yaml"
PURGE_CONFIG=0
[ "${1:-}" = "--purge-config" ] && PURGE_CONFIG=1

say()  { printf '%s\n' "$*"; }
fail() { printf '✗ %s\n' "$*" >&2; exit 1; }

[ -d "$AGENT" ] || fail "找不到 Hermes Agent 目錄：$AGENT"

if git -C "$AGENT" apply --reverse --check "$PATCH" 2>/dev/null; then
  git -C "$AGENT" apply --reverse "$PATCH"
  say "✓ 已還原 5 個檔案（git apply -R）"
elif (cd "$AGENT" && patch -p1 -R --dry-run -s < "$PATCH" >/dev/null 2>&1); then
  (cd "$AGENT" && patch -p1 -R -s < "$PATCH")
  say "✓ 已還原 5 個檔案（patch -R）"
else
  say "• Patch reverse-check 失敗 —— 可能已經卸載過，或者檔案喺安裝後被改過。"
  say "  如有安裝備份，可手動還原：$HERMES_HOME/backups/progress-bubbles-install-*/"
fi

if [ "$PURGE_CONFIG" = "1" ] && [ -f "$CONFIG" ]; then
  python3 - "$CONFIG" <<'PYEOF'
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
lines = p.read_text().splitlines(keepends=True)
out = [l for l in lines if not re.match(r"^\s*progress_summary:\s", l)]
removed = len(lines) - len(out)
p.write_text("".join(out))
print(f"✓ config 移除 progress_summary（{removed} 行）")
PYEOF
  python3 -c "import yaml; yaml.safe_load(open('$CONFIG')); print('✓ config.yaml YAML 驗證通過')" || fail "config.yaml 驗證失敗！"
fi

python3 -m py_compile "$AGENT/agent/display.py" "$AGENT/gateway/run_turn.py" >/dev/null 2>&1 \
  && say "✓ py_compile 通過"

say ""
say "✅ 卸載完成。重啟生效：hermes gateway restart"
