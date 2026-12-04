#!/usr/bin/env python3
"""Safely pull core updates (scripts, tests, core skills, examples) from upstream CogniDevs/locus without overwriting user data."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_UPSTREAM = "https://github.com/CogniDevs/locus.git"

# Only core engine & built-in template assets are eligible for sync.
# User zones (memory/, journal/, hubs/*, knowledge/*, inbox/, archive/, AGENTS.md) are NEVER overwritten.
CORE_PATTERNS = (
    "scripts/*.py",
    "tests/test_scripts.py",
    "examples/*.md",
    "hubs/_template.md",
    "docs/auto-save-hooks.md",
    "skills/**/*.md",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _collect_core_files(root: Path, only: str = "all") -> dict[str, Path]:
    patterns = CORE_PATTERNS
    if only == "scripts":
        patterns = ("scripts/*.py", "tests/test_scripts.py")
    elif only == "skills":
        patterns = ("skills/**/*.md",)

    found: dict[str, Path] = {}
    for pattern in patterns:
        for p in sorted(root.glob(pattern)):
            if p.is_file():
                found[p.relative_to(root).as_posix()] = p
    return found


def sync_from_source(
    local_root: Path,
    upstream_root: Path,
    apply: bool = False,
    backup: bool = True,
    show_diff: bool = False,
    only: str = "all",
) -> dict[str, object]:
    """Compare and optionally sync core files from upstream_root into local_root without touching user data."""
    upstream_files = _collect_core_files(upstream_root, only=only)
    report: dict[str, object] = {"added": [], "updated": [], "unchanged": [], "diffs": {}}

    for rel, up_path in upstream_files.items():
        loc_path = local_root / rel
        if not loc_path.exists():
            report["added"].append(rel)
            if apply:
                loc_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(up_path, loc_path)
        elif _sha256(up_path) != _sha256(loc_path):
            report["updated"].append(rel)
            if show_diff:
                loc_lines = loc_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
                up_lines = up_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
                diff_txt = "".join(
                    difflib.unified_diff(loc_lines, up_lines, fromfile=f"local/{rel}", tofile=f"upstream/{rel}", n=2)
                )
                report["diffs"][rel] = diff_txt
            if apply:
                if backup:
                    bak_path = loc_path.with_suffix(loc_path.suffix + ".pre-upgrade.bak")
                    shutil.copy2(loc_path, bak_path)
                shutil.copy2(up_path, loc_path)
        else:
            report["unchanged"].append(rel)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync core Locus scripts/skills from upstream without touching memory/, journal/, hubs/, or knowledge/."
    )
    parser.add_argument("--upstream", default=DEFAULT_UPSTREAM, help=f"Upstream git URL or local path (default: {DEFAULT_UPSTREAM})")
    parser.add_argument("--branch", default="main", help="Upstream branch (default: main)")
    parser.add_argument("--apply", action="store_true", help="Apply core updates (default: dry-run)")
    parser.add_argument("--diff", action="store_true", help="Print unified diffs for modified core files so an agent can merge safely")
    parser.add_argument("--only", choices=("all", "scripts", "skills"), default="all", help="Restrict sync scope (default: all)")
    parser.add_argument("--no-backup", action="store_true", help="Skip creating .pre-upgrade.bak files for modified core files")
    args = parser.parse_args()

    local_source = Path(args.upstream)
    if local_source.is_dir() and not (local_source / ".git").exists():
        report = sync_from_source(
            REPO_ROOT, local_source.resolve(), apply=args.apply, backup=not args.no_backup, show_diff=args.diff, only=args.only
        )
    else:
        with tempfile.TemporaryDirectory() as tmp:
            clone_dir = Path(tmp) / "upstream"
            res = subprocess.run(
                ["git", "clone", "--depth", "1", "--branch", args.branch, args.upstream, str(clone_dir)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            )
            if res.returncode != 0:
                print(f"Failed to fetch upstream '{args.upstream}': {res.stderr.strip()}", file=sys.stderr)
                return 1
            report = sync_from_source(
                REPO_ROOT, clone_dir, apply=args.apply, backup=not args.no_backup, show_diff=args.diff, only=args.only
            )

    mode = "APPLIED" if args.apply else "DRY-RUN"
    print(f"[{mode}] Core sync against {args.upstream} (user data in memory/, journal/, hubs/, knowledge/, AGENTS.md untouched):")
    print(f"  Added ({len(report['added'])}): {', '.join(report['added']) or 'none'}")
    print(f"  Updated ({len(report['updated'])}): {', '.join(report['updated']) or 'none'}")
    print(f"  Unchanged: {len(report['unchanged'])} file(s)")
    if args.diff and report["diffs"]:
        for rel, diff_txt in report["diffs"].items():
            print(f"\n--- DIFF {rel} ---\n{diff_txt.rstrip()}")
    if not args.apply and (report["added"] or report["updated"]):
        print("\nAgent guidance: inspect --diff before --apply if core skills/scripts were customized locally.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
