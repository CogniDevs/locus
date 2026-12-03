#!/usr/bin/env python3
"""Connect this Locus repository passively to global agent configs (~/.gemini/GEMINI.md, ~/.claude/CLAUDE.md)."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
START_MARKER = "<!-- locus:start -->"
END_MARKER = "<!-- locus:end -->"


def _build_block(locus_root: Path) -> str:
    root_str = str(locus_root)
    search_py = str(locus_root / "scripts" / "search-kb.py")
    distill_md = str(locus_root / "skills" / "meta" / "distill-session" / "SKILL.md")
    return "\n".join(
        [
            START_MARKER,
            "## Locus (External Memory Palace)",
            f"- Knowledge base path: `{root_str}` (never reference this path inside external project repos).",
            f'- Before non-trivial tasks or on errors, run: `python "{search_py}" "<keywords>" --compact`',
            f"- To save milestones, lessons, or gotchas, follow `{distill_md}`.",
            END_MARKER,
        ]
    )


def _upsert_block(existing: str, block: str) -> str:
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(block, existing).rstrip() + "\n"
    sep = "\n\n" if existing.strip() else ""
    return (existing.rstrip() + sep + block).lstrip("\n") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Connect Locus passively to global Claude/Gemini agent configs.")
    parser.add_argument("--target", choices=("gemini", "claude", "all"), default="all", help="Which global config(s) to update")
    parser.add_argument("--apply", action="store_true", help="Write changes to disk (default is dry-run preview)")
    args = parser.parse_args()

    home = Path.home()
    targets: list[tuple[str, Path]] = []
    if args.target in ("gemini", "all"):
        targets.append(("Antigravity / Gemini", home / ".gemini" / "GEMINI.md"))
    if args.target in ("claude", "all"):
        targets.append(("Claude Code", home / ".claude" / "CLAUDE.md"))

    block = _build_block(REPO_ROOT)
    for label, path in targets:
        existing = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        updated = _upsert_block(existing, block)
        if not args.apply:
            print(f"[DRY-RUN] Would update {label}: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(updated, encoding="utf-8")
            print(f"[APPLIED] Updated {label}: {path}")

    if not args.apply:
        print("\nPreview block:\n" + block)
        print("\nRe-run with --apply to write changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
