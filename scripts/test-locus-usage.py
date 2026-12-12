"""Offline rolling-window and guard regressions."""
import json
import runpy
import tempfile
import time
from pathlib import Path

base = Path(__file__).parent
usage = runpy.run_path(str(base / "locus-usage.py"))
collect = usage["collect"]
handle = runpy.run_path(str(base / "context-hook.py"))["handle"]
now = int(time.time())
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    log = root/"log.jsonl"
    data = dict(session_id="x", transcript_path=str(log))
    def event(i, age=0):
        return dict(type="event_msg", timestamp=now-age, payload=dict(type="token_count",
            info=dict(last_token_usage=dict(total_tokens=50000,input_tokens=49000,
                cached_input_tokens=20000,output_tokens=1000),
                total_token_usage=dict(total_tokens=i*50000),model_context_window=258400)))
    def write(rows):
        log.write_text("".join(json.dumps(r)+"\n" for r in rows))
    rows = [event(i,i*10) for i in range(1,14)]
    write(rows+rows+[event(20,500),event(30,1000)])
    a = collect("codex",data,root,now)
    assert a == collect("codex",data,root,now)
    assert a["windows"]["5"]["events"] == 13 and a["windows"]["15"]["events"] == 14
    assert a["windows"]["5"]["fresh"] == 13*29000 and a["level"] == "brake"
    assert "brake" in str(handle("codex","observe",data,root))
    assert not handle("codex","observe",data,root)
    assert "deny" in str(handle("codex","gate",dict(data,tool_name="spawn_agent"),root))
    assert collect("codex",{},root,now+901)["level"] == "normal"
    write([event(1,400),event(2,15),event(3,30),event(4,45)])
    assert collect("codex",data,root,now)["level"] == "normal"
    write([event(5,500)])
    assert collect("codex",data,root,now)["level"] == "watch"
    for client, row in [
        ("antigravity",dict(created_at=now,step_index=3,input_tokens=8,cache_read_tokens=4,output_tokens=1)),
        ("claude",dict(timestamp=now,message=dict(id="a",usage=dict(input_tokens=8,cache_read_input_tokens=4,output_tokens=1)))),
        ("gemini",dict(timestamp=now,id="b",tokens=dict(input=12,cached=4,output=1))),
        ("cursor",dict(timestamp=now,id="c",usage=dict(input_tokens=8,cache_read_input_tokens=4,output_tokens=1))),
        ("opencode",dict(timestamp=now,id="d",session_id="x",tokens=dict(input=8,cache=dict(read=4),output=1)))]:
        write([row,row])
        for _ in range(2):
            stats = collect(client,row if client=="opencode" else data,root,now)["windows"]["5"]
            assert [stats[k] for k in ("events","fresh","cached","output")] == [1,8,4,1],client
    day = time.strftime("%Y/%m/%d", time.localtime(now))
    sdir = root/"sessions"/day
    sdir.mkdir(parents=True)
    pid = "11111111-1111-1111-1111-111111111111"
    parent_log = sdir/f"rollout-2026-12-13T00-00-00-{pid}.jsonl"
    guard_same = sdir/"rollout-2026-12-13T00-01-00-22222222-2222-2222-2222-222222222222.jsonl"
    guard_other = sdir/"rollout-2026-12-13T00-01-00-33333333-3333-3333-3333-333333333333.jsonl"
    def meta_row(sid, src, cwd):
        return dict(type="session_meta", timestamp=now-120, payload=dict(id=sid, timestamp=now-120, cwd=cwd, source=src))
    parent_log.write_text(json.dumps(meta_row(pid, "vscode", "/proj/a"))+"\n"+json.dumps(event(1,10))+"\n")
    guard_same.write_text(json.dumps(meta_row("g1", dict(subagent=dict(other="guardian")), "/proj/a"))+"\n"+json.dumps(event(2,5))+"\n")
    guard_other.write_text(json.dumps(meta_row("g2", dict(subagent=dict(other="guardian")), "/proj/b"))+"\n"+json.dumps(event(3,5))+"\n")
    g_stats = collect("codex", dict(session_id=pid, transcript_path=str(parent_log)), root/"gstate", now)["windows"]["5"]
    assert g_stats["events"] == 2 and g_stats["worker_events"] == 1 and g_stats["worker_tokens"] == 50000
print("Usage fixtures passed")
