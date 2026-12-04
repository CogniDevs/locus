#!/usr/bin/env python3
"""Antigravity SessionStart hook: inject a compact Locus table of contents once per session."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from hook_common import (
    LEVEL_RANK,
    LOCUS_ROOT,
    infer_context,
    load_index,
    read_stdin_json,
    write_stdout_json,
)


def _select_cards(cards: list[dict[str, Any]], domains: list[str], limit: int = 6) -> list[dict[str, Any]]:
    if domains:
        domain_set = set(domains)
        matched = [c for c in cards if c.get("domain") in domain_set]
    else:
        matched = [c for c in cards if c.get("level") == "MUST"]

    domain_order = {d: i for i, d in enumerate(domains)}
    matched.sort(
        key=lambda c: (
            domain_order.get(c.get("domain", ""), 99),
            LEVEL_RANK.get(c.get("level", "MAY"), 9),
            c.get("id", ""),
        )
    )
    return matched[:limit]


def build_session_start_payload(payload: dict[str, Any], root: Path = LOCUS_ROOT) -> dict[str, Any]:
    """Build SessionStart hook response with a ~60-100 token table of contents."""
    cards = load_index(root)
    hubs_dir = root / "hubs"
    if not cards and not hubs_dir.is_dir():
        return {}

    workspace_paths = payload.get("workspacePaths") or []
    cwd = payload.get("cwd")
    hub, domains, label = infer_context(workspace_paths, cwd, root=root, cards=cards)
    selected = _select_cards(cards, domains, limit=6 if (hub or domains) else 4)

    lines: list[str] = [f"[Locus TOC | context={label}] Relevant memory entries (read on demand, do not preload all):"]
    if hub and (hubs_dir / f"{hub}.md").is_file():
        lines.append(f"- Hub: {root.as_posix()}/hubs/{hub}.md")
    elif hubs_dir.is_dir():
        hub_names = ", ".join(sorted(p.stem for p in hubs_dir.glob("*.md") if not p.stem.startswith("_")))
        if hub_names:
            lines.append(f"- Hubs ({root.as_posix()}/hubs/): {hub_names}")

    for c in selected:
        lvl = c.get("level", "SHOULD")
        title = c.get("title", c.get("id", ""))
        rel_file = c.get("file", "")
        lines.append(f"- [{lvl}] {title} -> {rel_file}")

    lines.append(f'- Search more: python "{root.as_posix()}/scripts/search-kb.py" "<keywords>" --compact')
    return {"injectSteps": [{"systemMessage": {"systemMessage": "\n".join(lines)}}]}


def main() -> None:
    payload = read_stdin_json()
    write_stdout_json(build_session_start_payload(payload, root=LOCUS_ROOT))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        write_stdout_json({})
