"""Offline routing estimate. Costs are conservative workload units, not billing."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID


def sample():
    thread = str(UUID(os.environ["CODEX_THREAD_ID"]))
    root = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    file = next((root / "sessions").glob("*/*/*/*" + thread + ".jsonl"))
    with file.open("rb") as stream:
        stream.seek(max(0, file.stat().st_size - 524288))
        lines = stream.read().splitlines()
    for line in reversed(lines):
        if b"token_count" not in line or not line.startswith(b"{"):
            continue
        event = json.loads(line)
        p = event.get("payload", {})
        if event.get("type") != "event_msg" or p.get("type") != "token_count":
            continue
        info = p["info"]
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(
            event["timestamp"].replace("Z", "+00:00"))).total_seconds()
        if not 0 <= age <= 300:
            raise ValueError
        return info["last_token_usage"]["total_tokens"], info["model_context_window"]
    raise ValueError


def pressure(context, window, growth=0, major=False):
    if context < 0 or window <= 0:
        raise ValueError
    # A forecast can trigger a preflight warning, never a premature pause.
    used = 100 * context
    if used >= 85 * window:
        return "pause"
    if used >= 75 * window:
        return "strong"
    if used >= 60 * window or (major and 100 * (context + growth) >= 60 * window):
        return "before-large"
    return "watch" if used >= 40 * window else "normal"


def estimate(context, window, calls, growth, local, verify):
    if not (0 < context <= window and
            calls > 0 and growth > 0 and local >= 0 and verify >= 0):
        raise ValueError
    # Total new tokens (tools + output), spread across calls. No cache discount.
    direct = calls * context + growth * (calls + 1) // 2
    # Isolated worker, 16k startup allowance, two parent calls, 4k handoff.
    worker = calls * 16000 + growth * (calls + 1) // 2 + 2 * context + 4000
    route = "solo"
    level = pressure(context, window, growth, calls >= 5 or growth >= 10000)
    major = calls >= 5 or growth >= 10000
    if level == "pause":
        route = "pause-heavy"
    elif level == "strong" or (level == "before-large" and major):
        route = "recommend-compact"
    elif local and verify and 2 * (local + verify) <= direct:
        route = "local-candidate"
    elif (calls <= 6 and growth <= 12000 and worker <= 260000
          and worker <= .75 * direct):
        route = "isolated-candidate"
    return dict(context=context, window=window, projected=context+growth, pressure=level, solo=direct, isolated=worker,
                local_with_check=local + verify if local and verify else None, route=route)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calls", type=int, help="expected model calls for subtask")
    parser.add_argument("growth", type=int, help="total new tokens including tools")
    parser.add_argument("--local", type=int, default=0, help="setup + inference in equivalent units")
    parser.add_argument("--verify", type=int, default=0, help="verification + likely rework units")
    args = parser.parse_args()
    try:
        print(json.dumps(estimate(*sample(), args.calls, args.growth, args.local, args.verify)))
    except (OSError, KeyError, TypeError, ValueError, StopIteration, AttributeError):
        print("solo: missing, stale or invalid telemetry/estimate")
