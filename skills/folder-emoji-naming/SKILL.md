---
name: folder-emoji-naming
description: Decide whether a folder may take an emoji prefix, and rename it without breaking links or automation.
license: MIT
version: 1.2.0
---

# Folder Emoji Naming

A folder name may start with **one emoji and a space** — `📊 Reports`, `🎨 Brand Assets`, `🧾 Invoices`. It makes a directory tree readable at a glance in Finder, Explorer or `ls`.

The prefix is **opt-in**. Never sweep a whole tree and rename everything.

---

## 0. What this does **not** cover

Naming *formats* are a different convention — `中文_English.md`, `snake_case`,
`2026-12-08` suffixes, ticket prefixes. Those answer *"what is this file?"*;
this skill answers *"can I spot this folder at a glance?"*.

Keep the two separate:

- This skill never renames files or changes their format.
- A naming-format convention never adds emoji.
- If your own naming convention is personal (your language, your habits), don't
  water it down to ship it — publish the folder rule, keep the file rule private.

---

## 1. The rule: default is NO

Add a prefix only when **all four** conditions are true.

| # | Condition | How to check |
|---|---|---|
| 1 | A human opens this folder to browse it | Is it a place you click into, not a place code reads? |
| 2 | No automation references the current name | `grep -rIl 'Old Name' scripts .github *.py *.js *.sh 2>/dev/null` returns **nothing** |
| 3 | It will never be archived and opened on Windows | `zip` / `ditto` on macOS do not set the UTF-8 flag — emoji names extract as `≡ƒæ╢` |
| 4 | It is not matched by an exact `.gitignore` rule | `git check-ignore -v "<path>"` — renaming can flip it from ignored to tracked |

If any one fails, keep the plain name. Do not ask, do not explain — just keep it.

> Condition 2 is the one people skip. A single hard-coded path in a small script is enough to break a weekly report silently.

---

## 2. Rename procedure

1. **Move with git so history survives**
   `git mv "old" "📊 old"` — untracked folders: `mv`, then `git add`.
2. **Grep three classes of reference**, not one:
   - relative: `../old`, `old/x.md`
   - absolute: `parent/old`
   - home paths: `~/project/old`
3. **Depth rule:** every level you move a folder deeper removes one `../`. Edit by hand; a global regex will get the depth wrong.
4. **Verify by target existence, not by reading the diff**
   `[ -f "new/path/file.md" ] && echo OK || echo BROKEN`
5. **Stage explicit paths only.** `git add -A` can sweep unrelated work.

---

## 3. Verified behaviour

Tested on macOS 26.3 / APFS, Info-ZIP 3.0, git 2.x.

| Operation | Result |
|---|---|
| `ls` · `cd` · `find` · `grep -r` · `du` · `tar` | works |
| Python `os.listdir` / `pathlib` | works |
| `git add` · `git mv` · `git status` | works; renames detected |
| Unicode NFC/NFD normalisation | emoji unaffected (plain 4-byte UTF-8) |
| Prefix matching — `ls -d Reports*` | **fails** on `📊 Reports` → use a glob: `ls -d *Reports*` |
| `zip` / Finder "Compress" → Python `zipfile` | **mangles** to `≡ƒæ╢` (no UTF-8 flag) |
| `bsdtar -tzf` reading the same archive | correct |
| Markdown links | work; URL-encode, roughly 3× longer |

**Practical consequences**

- Agents and scripts must match with `*keyword*`, never a prefix.
- Never hard-code a full path containing an emoji. Resolve it: scan the parent with `os.listdir()` and match.
- For archives use `tar.gz` or `bsdtar -a -cf`. Avoid `zip` and `ditto`.
- Set `git config --global core.quotepath false`, otherwise non-ASCII paths print as `"\360\237..."` in `git status`.

---

## 4. Emoji vocabulary

Pick from this list so a tree stays consistent; fall back to `📁` when nothing fits.

```
👤 people        🏫 school / childcare   🍼 feeding      📊 stats / reports
📜 archive       🤖 AI / tech            🩺 health       📄 documents
💰 finance       🏠 home                 🚗 vehicle      ✈️ travel
🎨 design        📦 assets               🧪 experiments  🗂️ reference
```

---

## 5. Agent behaviour

- **Creating** a folder that passes all four checks → add the prefix.
- **Existing** folders → leave them alone. Rename only when the owner asks.
- **Reporting** a rename → give the old name, the new path, the reason, and the size.
- **Never** apply the convention to: code repositories, build directories, CI paths, anything inside an archive pipeline.

---

## 6. Quick audit

```bash
python3 emoji_audit.py ~/Documents            # report only
python3 emoji_audit.py ~/Documents --apply    # rename the ones that pass
```

See `README.md` for install instructions on Hermes, Claude Code, Codex and plain chat models.
