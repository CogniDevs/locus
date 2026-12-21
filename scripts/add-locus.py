#!/usr/bin/env python3
"""Create a new atomic knowledge card and register it cleanly in knowledge/index.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ALLOWED_KINDS = ("cards", "gotchas", "patterns")
ALLOWED_LEVELS = ("MUST", "SHOULD", "MAY")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64].strip("-")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a knowledge card and register it in knowledge/index.json.")
    parser.add_argument("--kind", required=True, choices=ALLOWED_KINDS, help="Card category: cards, gotchas, or patterns")
    parser.add_argument("--slug", required=True, help="Short kebab-case filename slug (without .md)")
    parser.add_argument("--title", required=True, help="Human-readable card title")
    parser.add_argument("--domain", default="core", help="Subject slug (default: core)")
    parser.add_argument("--level", default="SHOULD", choices=ALLOWED_LEVELS, help="Rigidity level (default: SHOULD)")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    parser.add_argument("--stack", default="", help="Comma-separated stack technologies")
    parser.add_argument("--recall-when", default="", help="Comma-separated trigger situations for recall_when")
    parser.add_argument("--related", default="", help="Comma-separated related card IDs")
    parser.add_argument("--pinned", action="store_true", help="Pin card so it is protected from stale/archive transitions")
    parser.add_argument("--body", default="", help="Optional markdown body (uses a clean template if omitted)")
    parser.add_argument("--root", default="", help="Optional repository root override (default: script parent)")
    parser.add_argument("--contexts", default="", help="Comma-separated project or activity slugs")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else REPO_ROOT
    slug = _slugify(args.slug)
    if not slug:
        print("Invalid --slug: must contain ASCII letters or digits.", file=sys.stderr)
        return 1

    prefix = {"cards": "card", "gotchas": "gotcha", "patterns": "pattern"}[args.kind]
    entry_id = f"{prefix}-{slug}"
    rel_file = f"knowledge/{args.kind}/{slug}.md"
    target_path = repo_root / rel_file
    index_path = repo_root / "knowledge" / "index.json"

    if target_path.exists():
        print(f"Card already exists: {rel_file}", file=sys.stderr)
        return 1

    entries = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else []
    if any(e.get("id") == entry_id or e.get("file") == rel_file for e in entries):
        print(f"Entry '{entry_id}' or '{rel_file}' already registered in knowledge/index.json.", file=sys.stderr)
        return 1

    split_csv = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    tags = split_csv(args.tags)
    contexts = list(dict.fromkeys(split_csv(args.contexts)))
    if not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", v) for v in [args.domain, *contexts]):
        parser.error("Use lowercase subject and context slugs")
    if args.domain == "agentic-ai":
        args.domain = "agents"
    if args.domain in {"personal", "academic", *contexts}:
        parser.error("Use --domain for the subject and --contexts for activities or projects")
    if "concept" in tags and args.kind != "cards":
        parser.error("Concepts belong in --kind cards")
    card_type = {"patterns": "pattern", "gotchas": "gotcha",
                 "cards": "concept" if "concept" in tags else "reference"}[args.kind]
    stack = split_csv(args.stack)
    recall_when = split_csv(args.recall_when)
    related = split_csv(args.related)

    known_ids = {str(e.get("id", "")) for e in entries if e.get("id")}
    unknown_related = [rid for rid in related if rid not in known_ids]
    if unknown_related:
        print(
            f"Unknown --related card ID(s): {', '.join(unknown_related)}. Create or verify them in knowledge/index.json first.",
            file=sys.stderr,
        )
        return 1

    target_path.parent.mkdir(parents=True, exist_ok=True)
    if args.body.strip():
        content = f"# {args.title}\n\n{args.body.strip()}\n"
    else:
        content = (
            f"# {args.title}\n\n"
            f"- **Context**: <When and where this applies>\n"
            f"- **Rule / Fix**: <Concrete solution or invariant>\n"
        )
    target_path.write_text(content, encoding="utf-8")

    record: dict = {
        "id": entry_id,
        "title": args.title,
        "domain": args.domain,
        "type": card_type,
        "contexts": contexts,
        "stack": stack,
        "tags": tags,
        "level": args.level,
        "status": "active",
        "file": rel_file,
    }
    if recall_when:
        record["recall_when"] = recall_when
    if related:
        record["related"] = related
    if args.pinned:
        record["pinned"] = True

    entries.append(record)
    index_path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Created {rel_file} and registered '{entry_id}' in knowledge/index.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
