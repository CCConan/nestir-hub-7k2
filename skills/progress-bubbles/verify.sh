#!/usr/bin/env bash
# Progress Bubbles verifier — read-only checks, safe to run any time.
set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
AGENT="${AGENT_DIR:-$HERMES_HOME/hermes-agent}"
# Hermes keeps its deps (ruamel.yaml etc.) in hermes-agent/venv; prefer it over system python3.
PY=""
for _c in "$AGENT/venv/bin/python3" "$HERMES_HOME"/tools/python-*/bin/python3; do
  [ -x "$_c" ] && PY="$_c" && break
done
[ -n "${PY:-}" ] || PY=python3
rc=0

say() { printf '%s\n' "$*"; }
chk() { if [ "$1" = "0" ]; then say "✓ $2"; else say "✗ $2"; rc=1; fi; }

[ -f "$AGENT/gateway/run_turn.py" ] && chk 0 "找到 Hermes Agent 目錄：$AGENT" || chk 1 "找不到 $AGENT"

"$PY" -m py_compile "$AGENT/agent/display.py" "$AGENT/gateway/display_config.py" \
  "$AGENT/gateway/run_turn.py" "$AGENT/gateway/run_turn_runner.py" "$AGENT/gateway/turn_context.py" 2>/dev/null
chk $? "5 個檔案 py_compile"

grep -q "build_progress_summary" "$AGENT/agent/display.py" 2>/dev/null
chk $? "display.py 有 build_progress_summary（patch 已套用）"

grep -q "Late bubble delete failed" "$AGENT/gateway/run_turn.py" 2>/dev/null
chk $? "run_turn.py 有第二輪掃描（late-bubble sweep）"

(cd "$AGENT" && "$PY" - <<'PYEOF'
import sys
sys.path.insert(0, ".")
from agent.display import build_progress_summary
sample = build_progress_summary({"read_file": 5, "terminal": 3, "web_search": 2, "patch": 1})
assert sample and sample.startswith("✅完成 "), sample
assert " 📖讀取×5" in sample and " ⚙️執行×3" in sample, sample
assert " " not in sample.split(" ")[0], sample
assert build_progress_summary({}) is None
print(f"　撮要輸出示例：{sample}")
PYEOF
)
chk $? "撮要函數輸出格式"

(cd "$AGENT" && CONFIG="$HERMES_HOME/config.yaml" "$PY" - <<'PYEOF'
import os, sys
sys.path.insert(0, ".")
from ruamel.yaml import YAML
cfg = YAML(typ="safe").load(open(os.environ["CONFIG"], encoding="utf-8")) or {}
from gateway.display_config import resolve_display_setting
val = resolve_display_setting(cfg, "discord", "progress_summary", False)
assert val is True, f"discord progress_summary = {val!r}（config 未開？）"
print("　Discord progress_summary = True")
PYEOF
)
chk $? "config：Discord 已開 progress_summary"

say ""
if [ "$rc" = "0" ]; then say "✅ 全部檢查通過"; else say "❌ 有檢查失敗（見上）"; fi
exit $rc
