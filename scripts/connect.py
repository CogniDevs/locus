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
    root_str = locus_root.as_posix()
    search_py = (locus_root / "scripts" / "search-kb.py").as_posix()
    auto_log_py = (locus_root / "scripts" / "auto-log.py").as_posix()
    distill_md = (locus_root / "skills" / "meta" / "distill-session" / "SKILL.md").as_posix()
    return "\n".join(
        [
            START_MARKER,
            "## Locus (External Memory Palace)",
            f"- Knowledge base path: `{root_str}` (never reference this path inside external project repos).",
            f'- Before non-trivial tasks or on errors, run: `python "{search_py}" "<keywords>" --compact`',
            f'- To log milestones explicitly into git-tracked Markdown: `python "{auto_log_py}" --topic "<topic>" --summary "<summary>"` or follow `{distill_md}`.',
            END_MARKER,
        ]
    )


def _upsert_block(existing: str, block: str) -> str:
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(lambda _: block, existing).rstrip() + "\n"
    sep = "\n\n" if existing.strip() else ""
    return (existing.rstrip() + sep + block).lstrip("\n") + "\n"


def _remove_block(existing: str) -> tuple[str, bool]:
    pattern = re.compile(rf"\n*{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}\n*", re.DOTALL)
    if not pattern.search(existing):
        return existing, False
    cleaned = pattern.sub("\n\n", existing).strip()
    return (cleaned + "\n") if cleaned else "", True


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
        "--disconnect",
        action="store_true",
        help="Remove the Locus pointer block from global AI agent configs",
    )
    parser.add_argument(
        "--git-hook",
        action="store_true",
        help="Also install a local .git/hooks/pre-commit running audit-kb.py (never overwrites existing hooks)",
    )
    args = parser.parse_args()

    targets = get_target_paths(Path.home(), args.target)
    block = _build_block(REPO_ROOT)
    for label, path in targets:
        existing = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        if args.disconnect:
            updated, changed = _remove_block(existing)
            if not changed:
                print(f"[UNCHANGED] No Locus block in {label}: {path}")
            elif not args.apply:
                print(f"[DRY-RUN] Would disconnect {label}: {path}")
            else:
                path.write_text(updated, encoding="utf-8")
                print(f"[APPLIED] Disconnected {label}: {path}")
            continue

        updated = _upsert_block(existing, block)
        if args.target == "all" and not path.parent.is_dir():
            print(f"[SKIPPED] Client directory not present for {label}: {path.parent}")
            continue
        if not args.apply:
            print(f"[DRY-RUN] Would update {label}: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(updated, encoding="utf-8")
            print(f"[APPLIED] Updated {label}: {path}")

    if args.git_hook and not args.disconnect:
        hook_path = REPO_ROOT / ".git" / "hooks" / "pre-commit"
        hook_body = (
            "#!/bin/sh\n"
            "if command -v python3 >/dev/null 2>&1; then\n"
            "  python3 scripts/audit-kb.py\n"
            "else\n"
            "  python scripts/audit-kb.py\n"
            "fi\n"
        )
        if hook_path.exists():
            print(f"[SKIPPED] Existing pre-commit hook preserved: {hook_path}")
        elif not args.apply:
            print(f"[DRY-RUN] Would install pre-commit hook: {hook_path}")
        else:
            hook_path.parent.mkdir(parents=True, exist_ok=True)
            hook_path.write_text(hook_body, encoding="utf-8", newline="\n")
            hook_path.chmod(0o755)
            print(f"[APPLIED] Installed pre-commit hook: {hook_path}")

    if not args.apply:
        if not args.disconnect:
            print("\nPreview block:\n" + block)
            print("For Cursor / Windsurf, paste the preview block into User Rules in IDE Settings.")
        print("\nRe-run with --apply to write changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
