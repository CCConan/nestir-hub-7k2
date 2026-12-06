# Codex 額度選單 · Codex Usage Menu

一個原生 macOS menu bar 小工具：一眼睇到 Codex 嘅 5 小時同每週額度、重設時間；低過 20% 同 10% 會出聲音＋彈窗提醒。

只讀用量，不做推理，不消耗對話 tokens。

## 一分鐘安裝

需要：

- macOS 13 或以上
- 已安裝 Codex app 或 Codex CLI，並且已經登入
- Xcode Command Line Tools：`xcode-select --install`
- Python 3（macOS 內置的 `python3` 可以）

解壓後，在 Terminal 執行：

```bash
cd codex-usage-menu
chmod +x install.sh
./install.sh
```

安裝器會：

1. 用 `swiftc` 編譯一個小 app；
2. 放到 `~/Applications/Codex Usage.app`；
3. 建立 `~/Library/LaunchAgents/com.studionestir.codex-usage.plist`；
4. 載入 LaunchAgent，menu bar 出現「Codex …」。

第一次讀取可能需要幾秒。如果顯示 `Codex --`，先確認 Codex 本身開得正常、已經登入。

## 它會做什麼

- 每 60 秒經 Codex 官方 app-server 讀一次 `account/rateLimits/read`
- 顯示 5 小時同每週兩個額度窗口
- 顯示每個窗口的重設日期同時間
- 剩餘 ≤20%：橙色邊、系統聲音、anchored popover
- 剩餘 ≤10%：紅色邊、較急的聲音、anchored popover
- 每個門檻只提醒一次；額度回升超過門檻後才重新武裝
- 額度到 0% 時，menu bar 顯示重設時間；重設後再提示一次

## 它不會做什麼

- 不直接讀取、不儲存你的 Codex 密碼、token 或 `auth.json`；只交由 Codex 官方 app-server 使用你原本的登入
- 不做推理、不發送 prompt、不消耗對話額度
- 不連接第三方伺服器
- 不改動 Codex 本身的設定或服務
- 不自動清除任何檔案

## 私隱

`usage.py` 只透過 Codex 的本地 app-server 查詢用量。App 會在：

```text
~/Library/Application Support/CodexUsage/status.json
```

寫入一個本地健康紀錄，內容只有額度百分比、更新時間、錯誤訊息同顯示狀態；**沒有帳號、token、對話內容或個人資料**。

公開 zip 只包含程式碼、安裝器同說明，不包含：

- 任何帳號、token、API key 或密碼
- 任何個人電郵、電話、地址
- 任何本機路徑、LaunchAgent 或日誌
- 任何 Git 歷史

## 移除

先卸載 LaunchAgent，再刪 app：

```bash
launchctl bootout "gui/$(id -u)" "$HOME/Library/LaunchAgents/com.studionestir.codex-usage.plist" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/com.studionestir.codex-usage.plist"
rm -r "$HOME/Applications/Codex Usage.app"
rm -f "$HOME/Library/Application Support/CodexUsage/status.json"
```

`rm -r` 只會刪除上面明確列出的 app 同狀態檔，不會碰 Codex 或其他資料。

## 開發

```bash
# Python 單元測試
python3 -m unittest -v test_usage.py

# 警報政策測試
swiftc AlertPolicy.swift test_alerts.swift -o /tmp/CodexAlertTests
/tmp/CodexAlertTests

# 只編譯，不安裝
swiftc -O main.swift AlertPolicy.swift -framework AppKit -o /tmp/CodexUsage
```

`main.swift` 係 AppKit UI；`AlertPolicy.swift` 係警報狀態機；`usage.py` 係 Codex app-server 的 JSON-RPC 客戶端。

## 疑難排解

**找不到 Codex**

`usage.py` 會找這幾個位置：

- `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex`
- `/Applications/Codex.app/Contents/Resources/codex`
- `~/.local/bin/codex`

如果放在其他地方，可以修改 `usage.py` 裡的 `candidates` 清單，加入你的 `codex` 路徑。

**menu bar 沒有出現**

```bash
launchctl print "gui/$(id -u)/com.studionestir.codex-usage"
```

看 `state` 同 `last exit code`；也可以先手動開 `~/Applications/Codex Usage.app` 看有沒有錯誤。

**顯示舊數據**

App 讀取失敗時會保留上一次成功的數字，並在標題加上 `!`。等 60 秒會自動重試；也可以按 menu 裡的「立即更新」。

## 授權

MIT。見 [LICENSE](LICENSE)。

---

參考：Codex app-server 文件 <https://learn.chatgpt.com/docs/app-server>
