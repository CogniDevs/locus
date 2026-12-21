"""On-demand Inbox review. No network, model or writes by default."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'\]\((?:<([^>]+)>|([^\s()]+))(?:\s+"[^"]*")?\)')


def missing_links(root: Path, note: Path, text: str) -> list[str]:
    prose = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1\s*$", "", text)
    missing = set()
    for bracket, plain in LINK.findall(re.sub(r"`[^`\n]*`", "", prose)):
        ref = bracket or plain
        try:
            url = urlsplit(ref)
            path = Path(unquote(url.path))
            if url.scheme or url.netloc or not url.path or path.anchor:
                continue
            target = (note.parent / path).resolve()
            if target.is_relative_to(root) and not target.exists():
                missing.add(ref)
        except (OSError, ValueError, RuntimeError):
            missing.add(ref)
    return sorted(missing)


def review(root: Path) -> list[dict]:
    root = root.resolve()
    folder = root / "inbox"
    if not folder.is_dir() or folder.resolve() != folder:
        raise ValueError("Expected a local inbox directory")
    rows = []
    first = {}
    for note in sorted(folder.glob("*.md")):
        if note.name.lower() == "readme.md" or note.is_symlink() or not note.is_file():
            continue
        text = note.read_text(encoding="utf-8-sig")
        digest = hashlib.sha256(text.strip().encode()).hexdigest()
        original = first.setdefault(digest, note.name)
        rows.append(dict(file=note.name, digest=digest,
                         duplicate=original if original != note.name and text.strip() else None,
                         missing=missing_links(root, note, text)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = review(ROOT)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    print(f"Inbox: {len(rows)} | duplicates: {sum(bool(r['duplicate']) for r in rows)}"
          f" | missing links: {sum(len(r['missing']) for r in rows)}")
    for row in rows:
        hints = []
        if row["duplicate"]:
            hints.append("compare with " + row["duplicate"])
        if row["missing"]:
            hints.append("check links " + ", ".join(row["missing"]))
        print("- " + row["file"] + (" | " + " | ".join(hints) if hints else ""))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
