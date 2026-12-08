#!/usr/bin/env python3
"""Audit folders for emoji-prefix eligibility, then optionally rename them.

Default is a dry run: it prints a table and changes nothing.

    python3 emoji_audit.py ~/Documents
    python3 emoji_audit.py ~/Documents --apply

Four checks per folder (all must pass):
  1. human-facing      - holds documents/media, not code
  2. no code refs      - no script in the tree mentions the folder name
  3. not gitignored    - an exact .gitignore rule would flip on rename
  4. not already done  - name does not already start with an emoji
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

PREFIX = re.compile(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]\s")
CODE_EXT = {".py", ".js", ".mjs", ".ts", ".sh", ".rb", ".go", ".rs", ".swift",
            ".java", ".php", ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".plist"}
DOC_EXT = {".md", ".txt", ".pdf", ".docx", ".xlsx", ".csv", ".eml", ".rtf", ".pages", ".numbers",
           ".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".mp4", ".mov", ".mp3", ".wav", ".m4a",
           ".svg", ".ai", ".psd", ".indd", ".eps", ".tiff", ".sketch", ".fig"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             "target", "vendor", ".cache", ".next", ".idea", ".DS_Store"}

VOCAB = [
    (("report", "summary", "stats", "analytic", "metric"), "📊"),
    (("invoice", "receipt", "tax", "payroll", "finance", "bank"), "💰"),
    (("photo", "image", "picture", "screenshot"), "🖼️"),
    (("video", "film", "clip", "movie"), "🎬"),
    (("design", "brand", "logo", "mockup", "art"), "🎨"),
    (("school", "nursery", "childcare", "class", "course"), "🏫"),
    (("health", "medical", "clinic", "prescription"), "🩺"),
    (("archive", "old", "history", "backup"), "📜"),
    (("ai", "model", "agent", "prompt", "llm"), "🤖"),
    (("doc", "contract", "letter", "form", "policy"), "📄"),
    (("asset", "material", "resource", "pack"), "📦"),
    (("test", "experiment", "probe", "prototype"), "🧪"),
    (("car", "vehicle", "drive", "parking"), "🚗"),
    (("travel", "trip", "flight", "holiday"), "✈️"),
    (("home", "house", "garden", "kitchen"), "🏠"),
]


def has_prefix(name: str) -> bool:
    return bool(PREFIX.match(name))


def suggest(name: str) -> str:
    low = name.lower()
    for keys, emoji in VOCAB:
        if any(k in low for k in keys):
            return emoji
    return "📁"


def folder_kind(path: str) -> tuple[bool, bool]:
    """Return (has_documents, has_code) for the direct children of a folder."""
    doc = code = False
    try:
        entries = os.scandir(path)
    except OSError:
        return False, False
    with entries:
        for e in entries:
            if not e.is_file():
                continue
            ext = os.path.splitext(e.name)[1].lower()
            if ext in DOC_EXT:
                doc = True
            elif ext in CODE_EXT:
                code = True
    return doc, code


def collect_code_files(root: str, limit: int = 4000) -> list[str]:
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            if os.path.splitext(f)[1].lower() in CODE_EXT:
                found.append(os.path.join(dirpath, f))
                if len(found) >= limit:
                    return found
    return found


def referenced(name: str, code_files: list[str]) -> list[str]:
    hits = []
    needle = name.encode()
    for path in code_files:
        try:
            if needle in open(path, "rb").read():
                hits.append(path)
        except OSError:
            continue
    return hits


def git_ignored(path: str) -> bool:
    try:
        r = subprocess.run(["git", "check-ignore", "-q", path],
                           capture_output=True, cwd=os.path.dirname(path) or ".")
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def in_git_repo(path: str) -> bool:
    try:
        r = subprocess.run(["git", "-C", path, "rev-parse", "--is-inside-work-tree"],
                           capture_output=True)
        return r.returncode == 0 and b"true" in r.stdout
    except (OSError, subprocess.SubprocessError):
        return False


def tracked(path: str) -> bool:
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(path), "ls-files", "--error-unmatch", path],
                           capture_output=True)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit folders for emoji-prefix eligibility.")
    ap.add_argument("root", help="folder whose direct children are audited")
    ap.add_argument("--depth", type=int, default=1, help="how many levels to walk (default 1)")
    ap.add_argument("--apply", action="store_true", help="actually rename the folders that pass")
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.root))
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2

    code_files = collect_code_files(root)
    rows, passing = [], []

    for dirpath, dirnames, _ in os.walk(root):
        depth = dirpath[len(root):].count(os.sep)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        if depth >= args.depth:
            dirnames[:] = []
        for d in dirnames:
            path = os.path.join(dirpath, d)
            if has_prefix(d):
                rows.append((path, "skip", "already prefixed"))
                continue
            doc, code = folder_kind(path)
            if not doc or code:
                rows.append((path, "skip", "code or empty folder"))
                continue
            hits = referenced(d, code_files)
            if hits:
                rows.append((path, "fail", f"referenced by {os.path.relpath(hits[0], root)}"))
                continue
            if git_ignored(path):
                rows.append((path, "fail", "matched by .gitignore"))
                continue
            rows.append((path, "pass", ""))
            passing.append(path)

    width = max([len(os.path.relpath(p, root)) for p, _, _ in rows] + [8])
    print(f"{'folder':<{width}}  verdict  note")
    print("-" * (width + 30))
    for p, verdict, note in rows:
        print(f"{os.path.relpath(p, root):<{width}}  {verdict:<7}  {note}")

    print(f"\n{len(passing)} folder(s) eligible, {len(rows)} checked.")

    if not args.apply:
        if passing:
            print("Dry run. Re-run with --apply to rename.")
        return 0

    for path in passing:
        name = os.path.basename(path)
        target = os.path.join(os.path.dirname(path), f"{suggest(name)} {name}")
        if os.path.exists(target):
            print(f"skip (target exists): {target}")
            continue
        try:
            if in_git_repo(path) and tracked(path):
                subprocess.run(["git", "mv", name, os.path.basename(target)],
                               cwd=os.path.dirname(path), check=True)
            else:
                os.rename(path, target)
            print(f"renamed: {os.path.relpath(path, root)} -> {os.path.relpath(target, root)}")
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"failed: {path} ({exc})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
