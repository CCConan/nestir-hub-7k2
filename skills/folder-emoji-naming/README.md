# 資料夾 Emoji 命名 · Folder Emoji Naming

一個很小的規則包，交給你自己嘅 AI 用。

資料夾名前面加一個 emoji —— `📊 Reports`、`🎨 Brand Assets` —— 開 Finder 一眼就知入面係咩。
但「全部加」係錯嘅：只要有一個 script 寫死咗舊名，改完就會靜靜爆。

所以呢個包唔係叫你全部加，而係教你**幾時可以加、幾時一定唔可以**，同埋一個唔會改錯嘅做法。

## 入面有咩

| 檔案 | 用途 |
|---|---|
| `SKILL.md` | 規則本體 —— 直接放入你嘅 AI 就得 |
| `emoji_audit.py` | 掃一個資料夾樹，逐個資料夾判斷可唔可以加；預設只報告，唔會改嘢 |
| `README.md` | 你現在睇緊嘅說明 |

## 四條閘（全部過才可以加）

1. **人會開嚟睇** —— 唔係由程式讀寫嘅資料夾
2. **零程式引用** —— 冇任何 script 寫死呢個名
3. **唔會被壓縮去 Windows** —— macOS 嘅 `zip` 同 Finder 壓縮唔存 UTF-8 標記，emoji 名解壓會變 `≡ƒæ╢`
4. **唔係 `.gitignore` 精確配對** —— 改名會令佢由「唔追蹤」變「會 commit」

任何一條唔過 → 保持原名。

## 點裝

**Hermes Agent**
```bash
cp -r folder-emoji-naming ~/.hermes/skills/
```

**Claude Code**
```bash
cp -r folder-emoji-naming .claude/skills/
```

**Codex CLI**
```bash
cp -r folder-emoji-naming ~/.codex/skills/
```

**其他（ChatGPT、Gemini、任何自家 agent）**
把 `SKILL.md` 全文貼入 system prompt 或 project instructions。冇工具呼叫都可以用 —— 佢主要係判斷規則。

## 點用

```bash
python3 emoji_audit.py ~/Documents             # 只看報告
python3 emoji_audit.py ~/Documents --apply     # 真正改名（只改過閘嘅）
python3 emoji_audit.py ~/Documents --depth 2   # 連子資料夾一齊掃
```

輸出會逐個資料夾講 `pass` / `fail` / `skip` 同原因，例如：

```
folder           verdict  note
Reports 2026     pass
Invoice Archive  pass
CodeProject      skip     code or empty folder
Old Drafts       fail     referenced by build.py
```

## 幾個實測到嘅陷阱

- **前綴匹配會失效**：`ls -d Reports*` 對 `📊 Reports` 冇結果 → 用 `ls -d *Reports*`
- **壓縮會亂碼**：用 `tar.gz` 或 `bsdtar -a -cf`，唔好用 `zip`／Finder 壓縮
- **Git 顯示**：`git config --global core.quotepath false`，否則非 ASCII 路徑會變 `"\360\237..."`
- **寫 script 唔好寫死路徑**：由 parent 掃 `os.listdir()` 再 match

## 唔關呢個包事

檔案**命名格式**（例如 `中文_English.md`、`snake_case`、日期後綴）係另一條規矩，答「呢個檔係咩」。
本包只答「開 Finder 時認唔認得出呢個資料夾」。兩者獨立：本包唔會改你任何檔名格式，命名格式規矩亦唔會加 emoji。

## 界線

呢個包唔會幫你改任何檔名，除非你明確加 `--apply`。`--apply` 亦只會處理過齊四條閘嘅資料夾，其餘一律跳過。
建議先跑一次純報告，睇清楚邊個會被改，再決定。

授權：MIT —— 可以自由用、改、再分發。
