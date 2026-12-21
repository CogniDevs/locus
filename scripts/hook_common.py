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

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OpenAI/Anthropic key", re.compile(r"\bsk-(?:(?:ant|proj|live|svcacct)-)?(?=[A-Za-z0-9_-]*[A-Z0-9])[A-Za-z0-9_-]{20,}\b")),
    ("Google/Gemini API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Inline access token", re.compile(r"x-access-token:[A-Za-z0-9_-]{12,}")),
    ("Private key block", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----(?:[\s\S]*?-----END (?:[A-Z0-9]+ )?PRIVATE KEY-----)?")),
)
_REDACT_EXTRA_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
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
            aliases: set[str] = {stem_low, stem_norm}
            try:
                head = "\n".join(hub_file.read_text(encoding="utf-8", errors="ignore").splitlines()[:10])
                m_alias = re.search(r"(?im)^aliases\s*:\s*(.+)$", head)
                if m_alias:
                    for raw_alias in m_alias.group(1).split(","):
                        al = raw_alias.strip().lower()
                        if al:
                            aliases.add(al)
                            aliases.add(al.replace("-", "").replace("_", ""))
            except OSError:
                pass
            if any(a in tokens for a in aliases if len(a) >= 2):
                matched_hub = stem
                break

    matched_domains: list[str] = []
    if cards:
        seen: set[str] = set()
        for name in (v for c in cards for v in [c.get("domain", ""), *c.get("contexts", [])]):
            dom = str(name).strip()
            if not dom or dom in seen:
                continue
            dom_low = dom.lower()
            if dom_low in tokens or (matched_hub and dom_low == matched_hub.lower()):
                seen.add(dom)
                matched_domains.append(dom)

    return matched_hub, matched_domains, label


def detect_hook_client(payload: dict[str, Any], explicit: str = "auto") -> str:
    """Detect which AI agent harness invoked the hook ('antigravity', 'claude', or 'codex')."""
    if explicit in ("antigravity", "claude", "codex"):
        return explicit
    if any(
        k in payload
        for k in ("workspacePaths", "conversationId", "transcriptPath", "terminationReason", "artifactDirectoryPath")
    ):
        return "antigravity"
    if "model" in payload and ("session_id" in payload or "hook_event_name" in payload):
        return "codex"
    if any(k in payload for k in ("hook_event_name", "session_id", "transcript_path", "stop_hook_active")):
        return "claude"
    return "antigravity"


def redact_secrets(text: str) -> str:
    """Redact common token/secret patterns before writing to inbox."""
    result = text
    for _, pat in SECRET_PATTERNS:
        result = pat.sub("[REDACTED]", result)
    for pat in _REDACT_EXTRA_PATTERNS:
        result = pat.sub("[REDACTED]", result)
    return result
