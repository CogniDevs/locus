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
        ["git", "-C", str(repo_path), "log", f"--since={day} 00:00:00", f"--until={day} 23:59:59", "--oneline", "-n", "10"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _format_structured_lines(
    bullets: list[str],
    decisions: list[str] | None = None,
    gotchas: list[str] | None = None,
    verified: list[str] | None = None,
) -> list[str]:
    lines: list[str] = []
    clean_bullets = [b.strip() for b in bullets if b.strip()]
    clean_decisions = [d.strip() for d in (decisions or []) if d.strip()]
    clean_gotchas = [g.strip() for g in (gotchas or []) if g.strip()]
    clean_verified = [v.strip() for v in (verified or []) if v.strip()]

    if clean_decisions or clean_gotchas or clean_verified:
        if clean_decisions:
            lines.append("- **Decisions & Rationale**:")
            lines.extend(f"  - {d}" for d in clean_decisions)
        if clean_bullets:
            lines.append("- **Changes**:")
            lines.extend(f"  - {b}" for b in clean_bullets)
        if clean_gotchas:
            lines.append("- **Gotchas / Corrections**:")
            lines.extend(f"  - {g}" for g in clean_gotchas)
        if clean_verified:
            lines.append("- **Verified**:")
            lines.extend(f"  - {v}" for v in clean_verified)
    else:
        lines.extend(f"- {b}" for b in clean_bullets)
    return lines


def _insert_into_section(
    sec_text: str,
    bullets: list[str],
    decisions: list[str] | None = None,
    gotchas: list[str] | None = None,
    verified: list[str] | None = None,
) -> str:
    """Insert new bullets under matching structured block headers inside an existing section."""
    structured_headers = ("- **Decisions & Rationale**:", "- **Changes**:", "- **Gotchas / Corrections**:", "- **Verified**:")
    is_structured = bool(decisions or gotchas or verified) or any(h in sec_text for h in structured_headers)
    block_specs = [
        ("- **Decisions & Rationale**:", decisions or []),
        ("- **Changes**:", bullets if is_structured else []),
        ("- **Gotchas / Corrections**:", gotchas or []),
        ("- **Verified**:", verified or []),
    ]
    lines = sec_text.splitlines()
    if not is_structured:
        existing_lines = {l.strip() for l in lines}
        for b in bullets:
            item = f"- {b.strip()}"
            if b.strip() and item not in existing_lines:
                lines.append(item)
                existing_lines.add(item)
        return "\n".join(lines)

    for header, items in block_specs:
        raw_items = [x.strip() for x in items if x.strip()]
        if not raw_items:
            continue
        if header in lines:
            h_idx = lines.index(header)
            block_end = h_idx + 1
            while block_end < len(lines) and (lines[block_end].startswith("  ") or not lines[block_end].strip()):
                if lines[block_end].startswith("- **"):
                    break
                block_end += 1
            block_existing = {l.strip() for l in lines[h_idx + 1 : block_end] if l.strip()}
            clean_items: list[str] = []
            for x in raw_items:
                item = f"  - {x}"
                if item.strip() not in block_existing:
                    clean_items.append(item)
                    block_existing.add(item.strip())
            if not clean_items:
                continue
            # Insert right after the last indented bullet of this block (before any trailing blank lines).
            insert_at = block_end
            while insert_at > h_idx + 1 and not lines[insert_at - 1].strip():
                insert_at -= 1
            lines[insert_at:insert_at] = clean_items
        else:
            seen_new: set[str] = set()
            clean_items = []
            for x in raw_items:
                item = f"  - {x}"
                if item.strip() not in seen_new:
                    clean_items.append(item)
                    seen_new.add(item.strip())
            lines.append(header)
            lines.extend(clean_items)
    return "\n".join(lines)


def _find_h2_section_lines(lines: list[str], heading_line: str) -> tuple[int, int | None] | None:
    """Find (start_line_idx, next_h2_line_idx) for heading_line, ignoring headings inside ``` fences."""
    in_fence = False
    target_idx: int | None = None
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if target_idx is None:
            if line.rstrip("\r\n").rstrip() == heading_line:
                target_idx = i
        elif line.startswith("## "):
            return target_idx, i
    return (target_idx, None) if target_idx is not None else None


def append_journal_entry(
    repo_root: Path,
    topic: str,
    bullets: list[str],
    keywords: str = "",
    date_str: str = "",
    decisions: list[str] | None = None,
    gotchas: list[str] | None = None,
    verified: list[str] | None = None,
) -> Path:
    day = date_str or datetime.date.today().isoformat()
    month = day[:7]
    journal_file = repo_root / "journal" / month / f"{day}.md"
    journal_file.parent.mkdir(parents=True, exist_ok=True)

    existing = journal_file.read_text(encoding="utf-8", errors="replace") if journal_file.is_file() else f"# {day}\n"
    heading_line = f"## {topic.strip()}"

    raw_lines = existing.splitlines(keepends=True)
    span = _find_h2_section_lines(raw_lines, heading_line)
    if span is not None:
        start_idx, next_idx = span
        prefix = "".join(raw_lines[:start_idx])
        sec_text = "".join(raw_lines[start_idx:next_idx]) if next_idx is not None else "".join(raw_lines[start_idx:])
        suffix = "".join(raw_lines[next_idx:]) if next_idx is not None else ""
        updated_sec = _insert_into_section(
            sec_text.rstrip(), bullets, decisions=decisions, gotchas=gotchas, verified=verified
        )
        if updated_sec == sec_text.rstrip():
            return journal_file
        if suffix:
            updated = prefix + updated_sec + "\n\n" + suffix.lstrip("\n")
        else:
            updated = prefix + updated_sec + "\n"
        journal_file.write_text(updated, encoding="utf-8")
        return journal_file

    body_lines = _format_structured_lines(bullets, decisions=decisions, gotchas=gotchas, verified=verified)

    sec_lines = ["", heading_line]
    if keywords.strip():
        sec_lines.append(f"Keywords: {keywords.strip()}")
    sec_lines.extend(body_lines)
    updated = existing.rstrip() + "\n" + "\n".join(sec_lines) + "\n"
    journal_file.write_text(updated, encoding="utf-8")
    return journal_file


def update_active_focus(repo_root: Path, focus: str, day: str) -> Path:
    """Update Updated and Current Milestone in memory/active-focus.md without overwriting other sections."""
    focus_path = repo_root / "memory" / "active-focus.md"
    focus_path.parent.mkdir(parents=True, exist_ok=True)
    clean_focus = focus.strip()
    updated_line = f"- **Updated**: {day}"
    milestone_line = f"- **Current Milestone**: {clean_focus}"

    if not focus_path.is_file():
        focus_path.write_text(f"# Active Focus\n\n{updated_line}\n{milestone_line}\n", encoding="utf-8")
        return focus_path

    lines = focus_path.read_text(encoding="utf-8", errors="replace").splitlines()
    found_updated = False
    found_milestone = False
    for i, line in enumerate(lines):
        if re.match(r"^\s*-\s+\*\*Updated\*\*:", line):
            lines[i] = updated_line
            found_updated = True
        elif re.match(r"^\s*-\s+\*\*Current Milestone\*\*:", line):
            lines[i] = milestone_line
            found_milestone = True

    missing: list[str] = []
    if not found_updated:
        missing.append(updated_line)
    if not found_milestone:
        missing.append(milestone_line)

    if missing:
        h_idx = next((i for i, l in enumerate(lines) if re.match(r"^#\s+Active Focus\s*$", l)), None)
        if h_idx is not None:
            insert_at = h_idx + 1
            if insert_at < len(lines) and not lines[insert_at].strip():
                insert_at += 1
        else:
            insert_at = 0
        lines[insert_at:insert_at] = missing

    focus_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return focus_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-log milestones or git commits into journal/YYYY-MM/YYYY-MM-DD.md.")
    parser.add_argument("--topic", required=True, help="Section heading for this milestone")
    parser.add_argument("--summary", action="append", default=[], help="Change / outcome bullet (repeatable)")
    parser.add_argument("--decision", action="append", default=[], help="Why this approach was chosen / rejected alternatives (repeatable)")
    parser.add_argument("--gotcha", action="append", default=[], help="Pitfalls or user corrections encountered (repeatable)")
    parser.add_argument("--verified", action="append", default=[], help="Commands/tests run and exact results (repeatable)")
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

    if not any(x.strip() for x in (bullets + args.decision + args.gotcha + args.verified)):
        print("Provide at least one --summary, --decision, --gotcha, --verified, or --from-git.", file=sys.stderr)
        return 1

    target = append_journal_entry(
        REPO_ROOT,
        args.topic,
        bullets,
        keywords=args.keywords,
        date_str=day,
        decisions=args.decision,
        gotchas=args.gotcha,
        verified=args.verified,
    )
    print(f"Logged to {target.relative_to(REPO_ROOT).as_posix()}")

    if args.focus.strip():
        update_active_focus(REPO_ROOT, args.focus, day)
        print("Updated memory/active-focus.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
