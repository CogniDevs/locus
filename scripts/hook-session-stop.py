#!/usr/bin/env python3
"""Cross-agent Stop hook (Antigravity, Claude Code, OpenAI Codex): capture substantive session drafts into inbox/."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from hook_common import (
    LOCUS_ROOT,
    detect_hook_client,
    infer_context,
    load_index,
    read_stdin_json,
    redact_secrets,
    write_stdout_json,
)

_USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
_CMD_ERR_RE = re.compile(r"(Command exited with code [1-9]\d*|Traceback \(most recent call last\))")
_EDIT_TOOL_NAMES = frozenset({
    "edit_file",
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
    "Edit",
    "Write",
})
_PATH_ARG_KEYS = ("Path", "TargetFile", "file_path", "path")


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


def _extract_message_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") in ("text", "input_text"):
                txt = str(item.get("text") or "").strip()
                if txt:
                    parts.append(txt)
            elif isinstance(item, str) and item.strip():
                parts.append(item.strip())
        return " ".join(parts).strip()
    return ""


def _record_tool_use(
    name: str,
    args: Any,
    edited_files: list[str],
    seen_files: set[str],
) -> None:
    if name == "apply_patch":
        patch = args.get("patch", args.get("input", "")) if isinstance(args, dict) else args
        if isinstance(patch, str) and patch.lstrip().startswith("{"):
            try:
                patch = json.loads(patch)
            except json.JSONDecodeError:
                return
            if isinstance(patch, dict):
                patch = patch.get("patch", patch.get("input", ""))
        if isinstance(patch, str) and patch.startswith("*** Begin Patch"):
            for path in re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", patch, re.M):
                path = path.strip()
                if path and path not in seen_files:
                    seen_files.add(path)
                    edited_files.append(path)
        return
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    if name in _EDIT_TOOL_NAMES and isinstance(args, dict):
        raw_path = next((args.get(k) for k in _PATH_ARG_KEYS if args.get(k)), "")
        fpath = _decode_arg_str(raw_path)
        if fpath and fpath not in seen_files:
            seen_files.add(fpath)
            edited_files.append(fpath)


def _parse_transcript(transcript_path: Path) -> dict[str, Any]:
    first_prompt = ""
    edited_files: list[str] = []
    seen_files: set[str] = set()
    error_steps: list[str] = []
    tool_step_count = 0

    raw_text = transcript_path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw_text:
        return {
            "first_prompt": "",
            "edited_files": [],
            "error_steps": [],
            "tool_step_count": 0,
        }

    records: list[dict[str, Any]] = []
    if raw_text.startswith("{") or raw_text.startswith("["):
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, list):
                records = [r for r in parsed if isinstance(r, dict)]
            elif isinstance(parsed, dict):
                if isinstance(parsed.get("messages"), list):
                    records = [r for r in parsed["messages"] if isinstance(r, dict)]
                elif isinstance(parsed.get("items"), list):
                    records = [r for r in parsed["items"] if isinstance(r, dict)]
                else:
                    records = [parsed]
        except json.JSONDecodeError:
            records = []

    if not records:
        for line in raw_text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                step = json.loads(line)
                if isinstance(step, dict):
                    records.append(step)
            except json.JSONDecodeError:
                continue

    for step in records:
        step_type = step.get("type", "")
        status = step.get("status", "")

        # 1. Antigravity USER_INPUT / Claude Code user / Codex user_message
        if not first_prompt:
            if step_type == "USER_INPUT":
                content = str(step.get("content", "")).strip()
                if content:
                    first_prompt = _extract_user_prompt(content)
            elif step_type == "user" or step.get("role") == "user":
                msg = step.get("message")
                raw_content = msg.get("content") if isinstance(msg, dict) else step.get("content")
                txt = _extract_message_text(raw_content)
                if txt:
                    first_prompt = _extract_user_prompt(txt)
            elif step_type in ("event_msg", "response_item"):
                pld = step.get("payload") or {}
                if isinstance(pld, dict) and pld.get("type") == "user_message":
                    txt = _extract_message_text(pld.get("message") or pld.get("content"))
                    if txt:
                        first_prompt = _extract_user_prompt(txt)

        # 2. Antigravity tool_calls
        tool_calls = step.get("tool_calls") or []
        if tool_calls:
            tool_step_count += 1
            for tc in tool_calls:
                if isinstance(tc, dict):
                    _record_tool_use(
                        str(tc.get("name", "")),
                        tc.get("args") or tc.get("arguments") or {},
                        edited_files,
                        seen_files,
                    )

        # 3. Claude Code assistant tool_use blocks & tool_result errors
        if step_type in ("assistant", "user") and isinstance(step.get("message"), dict):
            msg_content = step["message"].get("content")
            if isinstance(msg_content, list):
                step_had_tool = False
                for blk in msg_content:
                    if not isinstance(blk, dict):
                        continue
                    btype = blk.get("type")
                    if btype == "tool_use":
                        step_had_tool = True
                        _record_tool_use(
                            str(blk.get("name", "")),
                            blk.get("input") or {},
                            edited_files,
                            seen_files,
                        )
                    elif btype == "tool_result" and blk.get("is_error"):
                        err_txt = _extract_message_text(blk.get("content"))[:160]
                        if err_txt and err_txt not in error_steps:
                            error_steps.append(err_txt)
                if step_had_tool:
                    tool_step_count += 1

        # 4. Codex response_item / function_call
        if step_type == "response_item" and isinstance(step.get("payload"), dict):
            pld = step["payload"]
            if pld.get("type") in {"function_call", "custom_tool_call"}:
                tool_step_count += 1
                _record_tool_use(
                    str(pld.get("name", "")),
                    pld.get("arguments") or pld.get("input") or {},
                    edited_files,
                    seen_files,
                )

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
    client: str = "auto",
) -> Path | None:
    """Create or update an inbox/ draft if the session was substantive; return draft path or None."""
    target_client = detect_hook_client(payload, client)
    if target_client == "antigravity":
        if payload.get("continuationActive"):
            return None
        if payload.get("terminationReason") != "NO_TOOL_CALL":
            return None
    else:
        if payload.get("stop_hook_active"):
            return None

    conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()
    conv_short = re.sub(r"[^A-Za-z0-9]", "", conv_id.split("-")[0])[:8]
    if not conv_short:
        return None

    transcript_raw = payload.get("transcriptPath") or payload.get("transcript_path")
    stats: dict[str, Any] = {
        "first_prompt": "",
        "edited_files": [],
        "error_steps": [],
        "tool_step_count": 0,
    }
    if transcript_raw:
        transcript_path = Path(str(transcript_raw))
        if transcript_path.is_file():
            stats = _parse_transcript(transcript_path)
    elif target_client == "antigravity":
        return None

    artifact_dir_raw = payload.get("artifactDirectoryPath")
    has_walkthrough = False
    if artifact_dir_raw:
        art_dir = Path(str(artifact_dir_raw))
        has_walkthrough = (art_dir / "walkthrough.md").is_file() or (art_dir / "implementation_plan.md").is_file()

    # Skip Antigravity subagents/swarm workers that have no direct USER_INPUT.
    if target_client == "antigravity" and not stats["first_prompt"]:
        return None

    last_msg = str(payload.get("last_assistant_message") or "").strip()
    if not stats["first_prompt"] and last_msg:
        stats["first_prompt"] = f"(Assistant summary) {' '.join(last_msg.split())[:200]}"

    is_substantive = (
        len(stats["edited_files"]) >= 1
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
    parser = argparse.ArgumentParser(description="Locus Stop hook for Antigravity, Claude Code, and OpenAI Codex.")
    parser.add_argument(
        "--client",
        choices=("auto", "antigravity", "claude", "codex"),
        default="auto",
        help="Target hook input format (default: auto-detect from stdin payload)",
    )
    args = parser.parse_args()
    payload = read_stdin_json()
    process_session_stop(payload, root=LOCUS_ROOT, client=args.client)
    write_stdout_json({})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        write_stdout_json({})
