#!/usr/bin/env python3
"""Connect this Locus repository passively to global agent configs (Gemini/Antigravity, Claude, Codex, OpenCode)."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
START_MARKER = "<!-- locus:start -->"
END_MARKER = "<!-- locus:end -->"


def _build_block(locus_root: Path) -> str:
    root_str = str(locus_root)
    search_py = str(locus_root / "scripts" / "search-kb.py")
    auto_log_py = str(locus_root / "scripts" / "auto-log.py")
    distill_md = str(locus_root / "skills" / "meta" / "distill-session" / "SKILL.md")
    return "\n".join(
        [
            START_MARKER,
            "## Locus (External Memory Palace)",
            f"- Knowledge base path: `{root_str}` (never reference this path inside external project repos).",
            f'- Before non-trivial tasks or on errors, run: `python "{search_py}" "<keywords>" --compact`',
            f'- To log milestones automatically into git-tracked Markdown: `python "{auto_log_py}" --topic "<topic>" --summary "<summary>"` or follow `{distill_md}`.',
            END_MARKER,
        ]
    )


def _upsert_block(existing: str, block: str) -> str:
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(block, existing).rstrip() + "\n"
    sep = "\n\n" if existing.strip() else ""
    return (existing.rstrip() + sep + block).lstrip("\n") + "\n"


def get_target_paths(home: Path, target: str) -> list[tuple[str, Path]]:
    mapping = {
        "gemini": ("Antigravity / Gemini", home / ".gemini" / "GEMINI.md"),
        "claude": ("Claude Code", home / ".claude" / "CLAUDE.md"),
        "codex": ("OpenAI Codex", home / ".codex" / "AGENTS.md"),
        "opencode": ("OpenCode", home / ".config" / "opencode" / "AGENTS.md"),
    }
    if target == "all":
        return list(mapping.values())
    return [mapping[target]]


def main() -> int:
    parser = argparse.ArgumentParser(description="Connect Locus passively to global AI agent configs.")
    parser.add_argument(
        "--target",
        choices=("gemini", "claude", "codex", "opencode", "all"),
        default="all",
        help="Which global config(s) to update",
    )
    parser.add_argument("--apply", action="store_true", help="Write changes to disk (default is dry-run preview)")
    parser.add_argument(
        "--git-hook",
        action="store_true",
        help="Also install a local .git/hooks/pre-commit running audit-kb.py --strict (never overwrites existing hooks)",
    )
    args = parser.parse_args()

    targets = get_target_paths(Path.home(), args.target)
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

    if args.git_hook:
        hook_path = REPO_ROOT / ".git" / "hooks" / "pre-commit"
        hook_body = "#!/bin/sh\npython scripts/audit-kb.py --strict\n"
        if hook_path.exists():
            print(f"[SKIPPED] Existing pre-commit hook preserved: {hook_path}")
        elif not args.apply:
            print(f"[DRY-RUN] Would install pre-commit hook: {hook_path}")
        else:
            hook_path.parent.mkdir(parents=True, exist_ok=True)
            hook_path.write_text(hook_body, encoding="utf-8")
            print(f"[APPLIED] Installed pre-commit hook: {hook_path}")

    if not args.apply:
        print("\nPreview block:\n" + block)
        print("\nRe-run with --apply to write changes.")
        print("For Cursor / Windsurf, paste the preview block into User Rules in IDE Settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
