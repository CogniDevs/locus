"""Local rolling usage. No network, transcripts, model answers or credentials stored."""
import hashlib
import json
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

TAIL = 1024 * 1024


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()[:32]


def tail(path):
    with path.open("rb") as stream:
        offset = max(0, path.stat().st_size - TAIL)
        stream.seek(offset)
        if offset:
            stream.readline(TAIL)
        return stream.read(TAIL)


def stamp(value):
    if isinstance(value, (int, float)):
        return int(value / 1000 if value > 1e11 else value)
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def unpack(client, row):
    """Event id, time, uncached input, cache read, output. Native data only."""
    date = row.get("timestamp") or row.get("created_at") or row.get("createdAt")
    if client == "codex":
        if row.get("type") != "event_msg" or row["payload"].get("type") != "token_count":
            return
        info = row["payload"]["info"]
        u = info["last_token_usage"]
        cache = u.get("cached_input_tokens", 0)
        # Repeated limit refreshes have the same cumulative total.
        return info["total_token_usage"]["total_tokens"], date, u["input_tokens"]-cache, cache, u["output_tokens"]
    if client == "gemini":
        u = row["tokens"]
        cache = u.get("cached", 0)
        return row["id"], date, u["input"]-cache, cache, u["output"]+u.get("thoughts", 0)
    if client == "antigravity":
        return row["step_index"], date, row["input_tokens"]+row.get("cache_creation_tokens", 0), row.get("cache_read_tokens", 0), row["output_tokens"]
    if client == "opencode":
        u = row["tokens"]
        cache = u.get("cache", {})
        return row["id"], date, u["input"]+cache.get("write", 0), cache.get("read", 0), u["output"]+u.get("reasoning", 0)
    message = row.get("message") or row
    u = message["usage"]
    return message.get("id") or row["id"], date, u["input_tokens"]+u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0), u["output_tokens"]


def records(path, client):
    raw = tail(path)
    if client == "gemini":
        try:
            yield from json.loads(raw)["messages"]
            return
        except (ValueError, KeyError, TypeError):
            pass
    for line in raw.splitlines():
        if not any(k in line for k in (b'token_count', b'input_tokens', b'"tokens"')):
            continue
        try:
            yield json.loads(line)
        except ValueError:
            continue


def session_meta(path):
    try:
        with path.open("rb") as stream:
            row = json.loads(stream.readline(65536))
            return row.get("payload", {}) if isinstance(row, dict) else {}
    except (ValueError, TypeError, OSError):
        return {}


def sources(client, data, now):
    if client == "opencode" and data.get("id"):
        yield data["session_id"], bool(data.get("worker")), [data]
        return
    name = data.get("transcript_path") or data.get("transcriptPath")
    if not name:
        return
    path = Path(name)
    if not path.is_absolute() or not path.is_file():
        return
    if client == "antigravity" and path.with_name("transcript_full.jsonl").is_file():
        path = path.with_name("transcript_full.jsonl")
    yield str(path), bool(data.get("agent_id")), records(path, client)
    if client == "claude":
        for child in list((path.parent/path.stem/"subagents").glob("agent-*.jsonl"))[:16]:
            if child.stat().st_mtime >= now-900:
                yield str(child), True, records(child, client)
    if client == "codex" and path.name.startswith("rollout-"):
        parent = path.stem[-36:]
        home = path.parents[3]
        if home.name != "sessions":
            return
        parent_cwd = data.get("cwd") or session_meta(path).get("cwd")
        dates = {datetime.fromtimestamp(now-d).strftime("%Y/%m/%d") for d in (0, 900)}
        for day in dates:
            for child in sorted((home/day).glob("rollout-*.jsonl"), reverse=True)[:24]:
                if child == path or child.stat().st_mtime < now-900:
                    continue
                meta = session_meta(child)
                src = meta.get("source")
                sub = src.get("subagent") if isinstance(src, dict) else None
                if not isinstance(sub, dict):
                    continue
                spawn = sub.get("thread_spawn")
                is_spawn = isinstance(spawn, dict) and spawn.get("parent_thread_id") == parent
                is_guardian = sub.get("other") == "guardian" and parent_cwd and meta.get("cwd") == parent_cwd
                if not (is_spawn or is_guardian):
                    continue
                try:
                    start = stamp(meta["timestamp"])
                    yield str(child), True, (r for r in records(child, client)
                                             if r.get("timestamp") and stamp(r["timestamp"]) >= start)
                except (ValueError, KeyError, TypeError):
                    continue


def report(db, client, now):
    windows = {}
    for minutes in (5, 15):
        counts = db.execute("""SELECT count(*),sum(fresh),sum(cached),sum(outtok),
                      sum(worker*(fresh+cached+outtok)),sum(worker)
                      FROM usage WHERE client=? AND ts>? AND ts<=?""",
                            (client, now-minutes*60, now)).fetchone()
        n, fresh, cache, out, worker, jobs = (v or 0 for v in counts)
        windows[str(minutes)] = dict(events=n, fresh=fresh, cached=cache, output=out,
            worker_tokens=worker, worker_events=jobs, tokens_per_min=(fresh+cache+out)//minutes,
            score=round(fresh + cache/10 + 4*out))
    recent, total = windows["5"], windows["15"]
    # Two earlier five-minute intervals form the baseline. Never divide by idle time.
    baseline = (total["score"]-recent["score"])/2
    score = recent["score"]
    level = "normal"
    if recent["events"] >= 3 and score >= 80000 and (
            score >= 200000 or (baseline >= 20000 and score >= 2.5*baseline)):
        level = "brake" if score >= 400000 or recent["worker_events"] >= 3 else "watch"
    return dict(client=client, windows=windows, baseline=round(baseline), level=level)


def collect(client, data, state, now=None):
    now = int(time.time() if now is None else now)
    state.mkdir(parents=True, exist_ok=True)
    batch = {}
    for session, worker, rows in sources(client, data, now):
        for row in rows:
            try:
                event, date, fresh, cache, out = unpack(client, row)
                ts = stamp(date)
                if event is None or not now-900 < ts <= now or not all(
                        isinstance(v, int) and 0 <= v <= 100000000 for v in (fresh, cache, out)):
                    continue
                key = digest((client, session, event))
                batch[key] = (key, client, min(ts,batch.get(key,(None,None,ts))[2]), fresh, cache, out, int(worker))
            except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
                continue
    db = sqlite3.connect(state/"usage.sqlite", timeout=.35)
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS usage
                        (id TEXT PRIMARY KEY, client TEXT, ts INTEGER, fresh INTEGER,
                         cached INTEGER, outtok INTEGER, worker INTEGER)""")
            db.execute("DELETE FROM usage WHERE ts<=?", (now-900,))
            db.executemany("""INSERT INTO usage VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET worker=max(worker,excluded.worker),
                fresh=max(fresh,excluded.fresh),cached=max(cached,excluded.cached),
                outtok=max(outtok,excluded.outtok),ts=min(ts,excluded.ts)""",batch.values())
            return report(db, client, now)
    finally:
        db.close()


if __name__ == "__main__":
    state = Path.home()/".cache/locus-context"
    for client in sys.argv[1:] or ["codex","claude","gemini","antigravity","cursor","opencode"]:
        print(json.dumps(collect(client, {}, state)))
