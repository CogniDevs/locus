#!/usr/bin/env python3
"""Shared helpers for Locus lifecycle hooks (SessionStart and Stop)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

LOCUS_ROOT = Path(__file__).resolve().parent.parent
LEVEL_RANK = {"MUST": 0, "SHOULD": 1, "MAY": 2}

SECRET_PATTERN = re.compile(
    r"(AIza[0-9A-Za-z\-_]{35}|"
    r"AKIA[0-9A-Z]{16}|"
    r"gh[pousr]_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|"
    r"sk-[A-Za-z0-9]{20,}|"
    r"xox[baprs]-[A-Za-z0-9\-]{10,}|"
    r"x-access-token:[^\s@]+|"
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*|"
    r"-----BEGIN\s+[A-Z ]*PRIVATE KEY-----[\s\S]*?-----END\s+[A-Z ]*PRIVATE KEY-----)",
    re.IGNORECASE,
)


def read_stdin_json() -> dict[str, Any]:
    """Read UTF-8 JSON payload from stdin, returning empty dict on failure."""
    try:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read().strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_stdout_json(payload: dict[str, Any]) -> None:
    """Write UTF-8 JSON payload to stdout."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    sys.stdout.flush()


def load_index(root: Path = LOCUS_ROOT) -> list[dict[str, Any]]:
    """Load knowledge/index.json safely."""
    index_path = root / "knowledge" / "index.json"
    try:
        with index_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _tokenize_paths(paths: list[str]) -> set[str]:
    tokens: set[str] = set()
    for p in paths:
        low = p.lower()
        for segment in re.split(r"[/\\:\s]+", low):
            if len(segment) >= 2:
                tokens.add(segment)
            for part in re.split(r"[._\-]+", segment):
                if len(part) >= 2:
                    tokens.add(part)
    return tokens


def infer_context(
    workspace_paths: Any,
    cwd: Any,
    root: Path = LOCUS_ROOT,
    cards: list[dict[str, Any]] | None = None,
) -> tuple[str | None, list[str], str]:
    """Dynamically infer (hub_stem, matched_domains, label) from workspacePaths/cwd."""
    candidates: list[str] = []
    if isinstance(workspace_paths, list):
        candidates.extend(str(p) for p in workspace_paths if p)
    elif isinstance(workspace_paths, str) and workspace_paths.strip():
        candidates.append(workspace_paths.strip())
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(cwd.strip())

    if not candidates:
        return None, [], "global"

    first_path = candidates[0].rstrip("\\/")
    label = Path(first_path).name or first_path or "global"
    tokens = _tokenize_paths(candidates)

    matched_hub: str | None = None
    hubs_dir = root / "hubs"
    if hubs_dir.is_dir():
        for hub_file in sorted(hubs_dir.glob("*.md")):
            stem = hub_file.stem
            if stem.startswith("_"):
                continue
            stem_low = stem.lower()
            stem_norm = stem_low.replace("-", "").replace("_", "")
            if stem_low in tokens or (len(stem_norm) >= 3 and stem_norm in tokens):
                matched_hub = stem
                break

    matched_domains: list[str] = []
    if cards:
        seen: set[str] = set()
        for c in cards:
            dom = str(c.get("domain", "")).strip()
            if not dom or dom in seen:
                continue
            dom_low = dom.lower()
            if dom_low in tokens or (matched_hub and dom_low == matched_hub.lower()):
                seen.add(dom)
                matched_domains.append(dom)

    return matched_hub, matched_domains, label


def redact_secrets(text: str) -> str:
    """Redact common token/secret patterns before writing to inbox."""
    return SECRET_PATTERN.sub("[REDACTED]", text)
