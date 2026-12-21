#!/usr/bin/env python3
"""Cross-agent SessionStart hook (Antigravity, Claude Code, OpenAI Codex): inject a compact Locus TOC."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from hook_common import (
    LEVEL_RANK,
    LOCUS_ROOT,
    detect_hook_client,
    infer_context,
    load_index,
    read_stdin_json,
    write_stdout_json,
)

INACTIVE_STATUSES = frozenset({"superseded", "stale", "archived", "deprecated"})


def _is_active_card(card: dict[str, Any]) -> bool:
    status = str(card.get("status") or "active").strip().lower()
    return status not in INACTIVE_STATUSES


def _select_cards(cards: list[dict[str, Any]], domains: list[str], limit: int = 6) -> list[dict[str, Any]]:
    active_cards = [c for c in cards if _is_active_card(c)]
    if domains:
        domain_set = set(domains)
        matched = [c for c in active_cards if domain_set.intersection([c.get("domain"), *c.get("contexts", [])])]
    else:
        matched = [c for c in active_cards if c.get("level") == "MUST"]

    domain_order = {d: i for i, d in enumerate(domains)}
    matched.sort(
        key=lambda c: (
            min(domain_order.get(v, 99) for v in [c.get("domain"), *c.get("contexts", [])]),
            LEVEL_RANK.get(c.get("level", "MAY"), 9),
            c.get("id", ""),
        )
    )
    return matched[:limit]


def build_session_start_payload(
    payload: dict[str, Any],
    root: Path = LOCUS_ROOT,
    client: str = "auto",
) -> dict[str, Any]:
    """Build SessionStart hook response for Antigravity, Claude Code, or OpenAI Codex."""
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

    lines.append(f'- Search more: python "{root.as_posix()}/scripts/search-kb.py" "<project and keywords>" --compact. Mention relevant [Plan] hints once. Use --plans for a goals overview.')
    toc_text = "\n".join(lines)

    target_client = detect_hook_client(payload, client)
    if target_client in ("claude", "codex"):
        return {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": toc_text,
            }
        }
    return {"injectSteps": [{"systemMessage": {"systemMessage": toc_text}}]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Locus SessionStart hook for Antigravity, Claude Code, and OpenAI Codex.")
    parser.add_argument(
        "--client",
        choices=("auto", "antigravity", "claude", "codex"),
        default="auto",
        help="Target hook output format (default: auto-detect from stdin payload)",
    )
    args = parser.parse_args()
    payload = read_stdin_json()
    write_stdout_json(build_session_start_payload(payload, root=LOCUS_ROOT, client=args.client))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        write_stdout_json({})
