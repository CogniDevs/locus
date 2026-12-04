#!/usr/bin/env python3
"""Antigravity Stop hook: silently capture a concise draft into Locus inbox/ on substantive sessions."""

from __future__ import annotations

import datetime
import json
import os
import re
from pathlib import Path
from typing import Any

from hook_common import (
    LOCUS_ROOT,
    infer_context,
    load_index,
    read_stdin_json,
    redact_secrets,
    write_stdout_json,
)

_USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
_CMD_ERR_RE = re.compile(r"(Command exited with code [1-9]\d*|Traceback \(most recent call last\))")


def _extract_user_prompt(raw_content: str) -> str:
    m = _USER_REQ_RE.search(raw_content)
    text = m.group(1) if m else raw_content
    return " ".join(text.split())[:220]


def _decode_arg_str(val: Any) -> str:
    if not isinstance(val, str):
        return ""
    s = val.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded.strip()
        except Exception:
            pass
    return s


def _parse_transcript(transcript_path: Path) -> dict[str, Any]:
    first_prompt = ""
    edited_files: list[str] = []
    seen_files: set[str] = set()
    error_steps: list[str] = []
    tool_step_count = 0

    with transcript_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                step = json.loads(line)
            except json.JSONDecodeError:
                continue

            step_type = step.get("type", "")
            status = step.get("status", "")

            if step_type == "USER_INPUT" and not first_prompt:
                content = str(step.get("content", "")).strip()
                if content:
                    first_prompt = _extract_user_prompt(content)

            tool_calls = step.get("tool_calls") or []
            if tool_calls:
                tool_step_count += 1
                for tc in tool_calls:
                    name = tc.get("name", "")
                    args = tc.get("args") or tc.get("arguments") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except Exception:
                            args = {}
                    if name in ("edit_file", "write_file") and isinstance(args, dict):
                        raw_path = args.get("Path") or args.get("TargetFile") or ""
                        fpath = _decode_arg_str(raw_path)
                        if fpath and fpath not in seen_files:
                            seen_files.add(fpath)
                            edited_files.append(fpath)

            content_str = str(step.get("content", "")).strip()
            if status == "ERROR" or (step_type == "GENERIC" and _CMD_ERR_RE.search(content_str)):
                snippet = " ".join(content_str.split())[:160]
                if snippet and snippet not in error_steps:
                    error_steps.append(snippet)

    return {
        "first_prompt": first_prompt,
        "edited_files": edited_files[:15],
        "error_steps": error_steps[:5],
        "tool_step_count": tool_step_count,
    }


def _already_journaled(root: Path, today: str, conv_short: str) -> bool:
    jfile = root / "journal" / today[:7] / f"{today}.md"
    if not jfile.is_file():
        return False
    try:
        return conv_short in jfile.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return False


def process_session_stop(
    payload: dict[str, Any],
    root: Path = LOCUS_ROOT,
    today: str | None = None,
) -> Path | None:
    """Create or update an inbox/ draft if the session was substantive; return draft path or None."""
    if payload.get("continuationActive"):
        return None
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return None

    conv_id = str(payload.get("conversationId") or "").strip()
    conv_short = re.sub(r"[^A-Za-z0-9]", "", conv_id.split("-")[0])[:8]
    if not conv_short:
        return None

    transcript_raw = payload.get("transcriptPath")
    if not transcript_raw:
        return None
    transcript_path = Path(str(transcript_raw))
    if not transcript_path.is_file():
        return None

    artifact_dir_raw = payload.get("artifactDirectoryPath")
    has_walkthrough = False
    if artifact_dir_raw:
        art_dir = Path(str(artifact_dir_raw))
        has_walkthrough = (art_dir / "walkthrough.md").is_file() or (art_dir / "implementation_plan.md").is_file()

    stats = _parse_transcript(transcript_path)
    # Skip subagents/swarm workers that have no direct USER_INPUT
    if not stats["first_prompt"]:
        return None

    is_substantive = (
        len(stats["edited_files"]) >= 1
        or stats["tool_step_count"] >= 4
        or len(stats["error_steps"]) >= 1
        or has_walkthrough
    )
    if not is_substantive:
        return None

    day = today or datetime.date.today().isoformat()
    if _already_journaled(root, day, conv_short):
        return None

    workspace_paths = payload.get("workspacePaths") or []
    cwd = payload.get("cwd")
    cards = load_index(root)
    hub, _, label = infer_context(workspace_paths, cwd, root=root, cards=cards)

    inbox_dir = root / "inbox"
    inbox_dir.mkdir(parents=True, exist_ok=True)
    out_file = inbox_dir / f"{day}-session-{conv_short}.md"

    lines = [
        f"# Session Draft: {label} ({day})",
        "",
        f"- **Conversation**: `{conv_id}`",
        f"- **Context**: `{label}`" + (f" (hub: `hubs/{hub}.md`)" if hub else ""),
        f"- **Tool steps**: {stats['tool_step_count']}",
        f"- **Initial request**: {redact_secrets(stats['first_prompt'])}",
    ]
    if stats["edited_files"]:
        lines.append("")
        lines.append("## Modified / Created Files")
        for fp in stats["edited_files"]:
            lines.append(f"- `{redact_secrets(fp)}`")
    if stats["error_steps"]:
        lines.append("")
        lines.append("## Errors Encountered")
        for err in stats["error_steps"]:
            lines.append(f"- {redact_secrets(err)}")

    lines.append("")
    lines.append("## Next")
    lines.append("- Review during `/distill-session` and promote durable insights to `knowledge/` or `journal/`, then remove this draft.")

    tmp_file = inbox_dir / f".{out_file.name}.{os.getpid()}.tmp"
    tmp_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp_file, out_file)
    return out_file


def main() -> None:
    payload = read_stdin_json()
    process_session_stop(payload, root=LOCUS_ROOT)
    write_stdout_json({})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        write_stdout_json({})
