#!/usr/bin/env python3
"""Append structured, deduplicated session notes into git-tracked journal/YYYY-MM/YYYY-MM-DD.md."""

from __future__ import annotations

import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _git_today_commits(repo_path: Path, day: str) -> list[str]:
    if not (repo_path / ".git").exists():
        return []
    res = subprocess.run(
        ["git", "-C", str(repo_path), "log", f"--since={day} 00:00:00", "--oneline", "-n", "10"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def append_journal_entry(
    repo_root: Path,
    topic: str,
    bullets: list[str],
    keywords: str = "",
    date_str: str = "",
) -> Path:
    day = date_str or datetime.date.today().isoformat()
    month = day[:7]
    journal_file = repo_root / "journal" / month / f"{day}.md"
    journal_file.parent.mkdir(parents=True, exist_ok=True)

    existing = journal_file.read_text(encoding="utf-8", errors="replace") if journal_file.is_file() else f"# {day}\n"
    heading_line = f"## {topic.strip()}"

    if re.search(rf"(?m)^{re.escape(heading_line)}\s*$", existing):
        # Append only new bullets under the existing section to avoid duplicates.
        new_lines = [f"- {b.strip()}" for b in bullets if b.strip() and b.strip() not in existing]
        if not new_lines:
            return journal_file
        pattern = re.compile(rf"(?m)(^{re.escape(heading_line)}\s*$)")
        addition = "\n".join(new_lines)
        updated = existing.rstrip() + "\n" + addition + "\n"
        if pattern.search(existing):
            idx = existing.find(heading_line)
            next_h = existing.find("\n## ", idx + len(heading_line))
            if next_h != -1:
                updated = existing[:next_h].rstrip() + "\n" + addition + "\n\n" + existing[next_h:].lstrip("\n")
        journal_file.write_text(updated, encoding="utf-8")
        return journal_file

    sec_lines = ["", heading_line]
    if keywords.strip():
        sec_lines.append(f"Keywords: {keywords.strip()}")
    for b in bullets:
        if b.strip():
            sec_lines.append(f"- {b.strip()}")
    updated = existing.rstrip() + "\n" + "\n".join(sec_lines) + "\n"
    journal_file.write_text(updated, encoding="utf-8")
    return journal_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-log milestones or git commits into journal/YYYY-MM/YYYY-MM-DD.md.")
    parser.add_argument("--topic", required=True, help="Section heading for this milestone")
    parser.add_argument("--summary", action="append", default=[], help="Bullet point summary (repeatable)")
    parser.add_argument("--keywords", default="", help="Comma-separated keywords for BM25 search")
    parser.add_argument("--from-git", default="", help="Optional git repo path to include today's commits automatically")
    parser.add_argument("--date", default="", help="Override date YYYY-MM-DD (default: today)")
    parser.add_argument("--focus", default="", help="Optional 1-line update for memory/active-focus.md")
    args = parser.parse_args()

    day = args.date or datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
        print(f"Invalid --date '{day}'. Expected YYYY-MM-DD.", file=sys.stderr)
        return 1

    bullets = list(args.summary)
    if args.from_git:
        commits = _git_today_commits(Path(args.from_git).resolve(), day)
        for c in commits:
            bullets.append(f"Commit: `{c}`")

    if not any(b.strip() for b in bullets):
        print("Provide at least one --summary or --from-git with today's commits.", file=sys.stderr)
        return 1

    target = append_journal_entry(REPO_ROOT, args.topic, bullets, keywords=args.keywords, date_str=day)
    print(f"Logged to {target.relative_to(REPO_ROOT).as_posix()}")

    if args.focus.strip():
        focus_path = REPO_ROOT / "memory" / "active-focus.md"
        focus_path.parent.mkdir(parents=True, exist_ok=True)
        focus_path.write_text(
            f"# Active Focus\n\n- **Updated**: {day}\n- **Focus**: {args.focus.strip()}\n",
            encoding="utf-8",
        )
        print("Updated memory/active-focus.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
