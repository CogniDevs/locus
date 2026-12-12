"""Locus context hook. No network, no prompt logging, bounded transcript reads."""
import hashlib
import json
import re
import runpy
import sys
from pathlib import Path

policy = runpy.run_path(str(Path(__file__).with_name("route-cost.py")))
estimate, pressure = policy["estimate"], policy["pressure"]
TOOLS = ("Agent", "Task", "spawn_agent", "invoke_subagent", "followup_task",
         "delegate_to_agent", "codebase_investigator", "generalist", "cli_help",
         "browser_subagent", "task", "agent", "Subagent")
LIMIT = 524288


collect = runpy.run_path(str(Path(__file__).with_name("locus-usage.py")))["collect"]


def measure(data, client):
    meta = data.get("context_window") or {}
    window = (data.get("context_window_size") or data.get("contextWindowSize")
              or meta.get("context_window_size"))
    tokens = data.get("context_tokens") or data.get("contextTokens")
    model = data.get("modelName") or data.get("model") or ""
    if not window:
        profile = Path.home() / ".locus/context-windows.json"
        if profile.is_file():
            sizes = json.loads(profile.read_text(encoding="utf8")).get(client, {})
            window = sizes.get(model) or sizes.get("*")
    # Legacy fallback is for advice only, never for authorizing delegation.
    window = int(window or 200000)
    if tokens:
        return int(tokens), window, False
    if meta.get("used_percentage") and meta.get("context_window_size"):
        return int(window * meta["used_percentage"] / 100), window, False
    name = data.get("transcript_path") or data.get("transcriptPath")
    if not name:
        return None
    path = Path(name)
    if not path.is_absolute() or not path.is_file():
        return None
    if client == "antigravity":
        full = path.with_name("transcript_full.jsonl")
        if full.is_file():
            path = full
    size = path.stat().st_size
    with path.open("rb") as stream:
        stream.seek(max(0, size - LIMIT))
        raw = stream.read(LIMIT)
    lines = raw.splitlines()
    if size > LIMIT:
        lines = lines[1:]
    if client == "gemini" and size <= LIMIT:
        try:
            lines = json.loads(raw)["messages"]
        except (ValueError, KeyError, TypeError):
            pass
    for line in reversed(lines):
        try:
            item = line if isinstance(line, dict) else json.loads(line)
            if client == "codex" and item["type"] == "event_msg":
                p = item["payload"]
                if p["type"] == "token_count":
                    info = p["info"]
                    return info["last_token_usage"]["total_tokens"], info["model_context_window"], True
            if client == "antigravity" and item.get("input_tokens"):
                return sum(item.get(k,0) for k in ("input_tokens","cache_read_tokens",
                           "cache_creation_tokens","output_tokens")), window, False
            if client == "claude":
                if item["type"] == "system" and item.get("subtype") == "compact_boundary":
                    return None
                if item["type"] == "assistant":
                    u = item["message"]["usage"]
                    return sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                               "cache_read_input_tokens", "output_tokens")), window, False
            if client == "gemini" and item.get("tokens"):
                return item["tokens"]["input"], window, False
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    if client in ("antigravity", "cursor"):
        # Sample recent content, not serialized metadata. Never grant on this proxy.
        chars = 0
        for line in lines:
            try:
                obj = json.loads(line)
                content = obj.get("content") or obj.get("message", {}).get("content", "")
                chars += len(str(content))
            except (ValueError, AttributeError):
                continue
        return int(chars * size / max(1, len(raw)) / 3), window, False


def deny(client, reason):
    if client == "cursor":
        return {"decision": "deny", "reason": reason}
    if client in ("gemini", "antigravity"):
        return {"decision": "deny", "reason": reason}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
            "permissionDecision": "deny", "permissionDecisionReason": reason}}


def handle(client, phase, data, state):
    tool = data.get("tool_name") or data.get("toolCall", {}).get("name")
    if phase == "gate" and tool not in TOOLS:
        return {}
    sid = data.get("conversation_id") or data.get("session_id") or data.get("conversationId") or data.get("transcript_path")
    key = hashlib.sha256((client + str(sid)).encode()).hexdigest()
    warning = state / (key + ".warn")
    ticket = state / (key + ".used")
    if phase == "prompt" and sid and not data.get("agent_id") and client != "antigravity":
        ticket.unlink(missing_ok=True)
    try:
        usage = collect(client, data, state)
    except Exception:
        if phase == "gate":
            return deny(client, "Locus: missing usage check. Work solo.")
        usage = {"level": "normal"}
    speed = usage["level"]
    if client == "opencode":
        return {"level": speed}
    if phase == "gate" and speed != "normal":
        return deny(client, "Locus: rapid token use. No delegation.")
    if phase == "gate" and client == "codex" and not usage["windows"]["5"]["events"]:
        return deny(client, "Locus: no recent usage. Work solo.")
    alert = state / (key + ".speed")
    note = ""
    if speed == "normal":
        alert.unlink(missing_ok=True)
    elif not alert.exists() or alert.read_text() != speed:
        alert.write_text(speed)
        rate = usage["windows"]["5"]["tokens_per_min"]
        note = f"Locus {speed}: observed {rate} tokens/min over 5 min including cache. Work solo, batch calls and limit output."
        if speed == "brake":
            note += " Notify user and pause expensive loops at a safe checkpoint."
    stats = measure(data, client)
    if not stats or not stats[0]:
        if phase == "gate":
            return deny(client, "Locus: context unknown. Work solo.")
        stats = (0, 1, False)
    context, window, precise = stats
    args = data.get("tool_input") or {}
    brief = args.get("message") or args.get("prompt") or ""
    budget = re.match(r"^\[locus calls=([1-6]) growth=([1-9]\d{0,4})\]\s", brief)
    calls, growth = map(int, budget.groups()) if budget else (1, 5000)
    growth = max(growth, len(str(data.get("prompt", ""))) // 2)
    level = pressure(context, window, growth, calls >= 5 or growth >= 10000)
    if phase != "gate" and level == "normal":
        warning.unlink(missing_ok=True)
    if level != "normal" or note:
        advice = {
            "normal": "",
            "watch": "Reduce tool output and check costs. No compaction needed.",
            "before-large": "Suggest compaction before a large task only. Continue small tasks.",
            "strong": "Strongly recommend compaction with a short handoff.",
            "pause": "Save a handoff and pause heavy work until compaction."
        }
        msg = f"Locus {'measured' if precise else 'estimate'} {context}/{window} ({100*context/window:.1f}%). {advice[level]}"
        if phase == "gate":
            if level != "watch":
                return deny(client, msg)
        else:
            state.mkdir(parents=True, exist_ok=True)
            if level == "normal" or (warning.exists() and warning.read_text() == level):
                msg = ""
            elif level != "normal":
                warning.write_text(level)
            msg = (msg + " " + note).strip()
            if not msg:
                return {}
            if client == "antigravity":
                return {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}
            if client == "cursor":
                return {"additional_context": msg}
            event = "BeforeAgent" if client == "gemini" else "UserPromptSubmit"
            if phase == "observe":
                event = "AfterTool" if client == "gemini" else "PostToolUse"
            result = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": msg}}
            if client != "gemini" and (level in ("strong", "pause") or note):
                result["systemMessage"] = msg
            return result
    if phase != "gate":
        return {}
    if (not precise or not budget or not sid or data.get("agent_id") or
            tool not in ("spawn_agent", "Agent") or args.get("fork_turns") != "none"
            or len(brief) > 2000 or len(brief) > growth or args.get("items")):
        return deny(client, "Locus: isolated scope and reliable budget required. Work solo.")
    if estimate(context, window, calls, growth, 0, 0)["route"] != "isolated-candidate":
        return deny(client, "Locus: estimated savings insufficient. Work solo.")
    state.mkdir(parents=True, exist_ok=True)
    try:
        ticket.touch(exist_ok=False)
    except FileExistsError:
        return deny(client, "Locus: one worker per request. Work solo.")
    return {}  # preserve native approval


if __name__ == "__main__":
    client, phase = sys.argv[1:3]
    try:
        result = handle(client, phase, json.loads(sys.stdin.buffer.read(2097152)),
                        Path.home() / ".cache/locus-context")
    except Exception:
        result = deny(client, "Locus: estimate unavailable. Work solo.") if phase == "gate" else {}
    print(json.dumps(result))
