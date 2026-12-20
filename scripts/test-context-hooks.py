"""Offline fixtures, no client or model invocation."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
import runpy
import tempfile

here = Path(__file__).resolve().parent
handle = runpy.run_path(str(here / "context-hook.py"))["handle"]
build = runpy.run_path(str(here / "install-context-hooks.py"))["build"]
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    log = root / "sample.jsonl"
    def sample(n):
        log.write_text(json.dumps(dict(timestamp=__import__("time").time(),type="event_msg", payload=dict(type="token_count",
            info=dict(total_token_usage=dict(total_tokens=n),last_token_usage=dict(input_tokens=n,output_tokens=0,total_tokens=n), model_context_window=258400)))))
    args = dict(fork_turns="none", message="[locus calls=6 growth=5000] Check test coverage")
    p = dict(transcript_path=str(log), session_id="test", tool_name="spawn_agent", tool_input=args)
    def call(phase):
        return handle("codex", phase, p, root)
    sample(58000)
    assert not call("prompt")
    assert not call("gate")
    assert call("gate")
    call("prompt")
    args["fork_turns"] = "all"
    assert call("gate")
    args["fork_turns"] = "none"
    sample(194000)
    assert "systemMessage" in call("prompt")
    assert not call("prompt")
    assert call("gate")
    sample(12000)
    assert call("gate")
    for client, tool in [("claude", "Agent"), ("gemini", "generalist"),
                         ("cursor", "Task"), ("codex", "spawn_agent"),
                         ("antigravity", "invoke_subagent")]:
        config = {"existing": True}
        build(client, config, root)
        before = json.dumps(config)
        build(client, config, root)
        assert before == json.dumps(config) and config["existing"]
        assert "deny" in json.dumps(handle(client, "gate", dict(tool_name=tool), root))
        assert not handle(client, "gate", dict(tool_name="read_file"), root)
    log.write_text(json.dumps(dict(content="x"*460000)))
    assert "injectSteps" in handle("antigravity", "prompt", dict(transcriptPath=str(log)), root)
    log.write_text(json.dumps(dict(type="assistant", message=dict(usage=dict(input_tokens=155000)))))
    assert "systemMessage" in handle("claude", "prompt", p, root)
    log.write_text(json.dumps(dict(messages=[dict(tokens=dict(input=155000))])))
    assert handle("gemini", "prompt", p, root)["hookSpecificOutput"]["hookEventName"] == "BeforeAgent"
    policy = runpy.run_path(str(here / "route-cost.py"))
    for window in (100000, 200000, 258400, 1000000):
        for pct, expected in [(25,"normal"), (39,"normal"), (40,"watch"), (59,"watch"),
                              (60,"before-large"), (74,"before-large"), (75,"strong"),
                              (84,"strong"), (85,"pause"), (99,"pause")]:
            assert policy["pressure"](window*pct//100,window) == expected
    assert policy["estimate"](62487,258400,1,5000,0,0)["pressure"] == "normal"
    assert policy["estimate"](59000,100000,1,2000,0,0)["route"] == "solo"
    assert policy["estimate"](59000,100000,5,2000,0,0)["route"] == "recommend-compact"
    for client in ("cursor","gemini","antigravity","claude"):
        for pct in (25,40,60,75,85,85,25):
            data = dict(session_id="new",context_tokens=pct*1000,context_window_size=100000)
            response = handle(client,"prompt",data,root)
            if pct == 25:
                assert not response
            elif pct != 85 or last != 85:
                assert response
            else:
                assert not response
            last = pct
    mode = handle.__globals__["requested_mode"]
    for text in ("не запускай рой агентов", "use a swarm?", "напиши инструкцию. Запусти рой агентов",
                 "> spawn a subagent", "проверь агента", "Используй агента без субагентов", "обсудим рой агентов"):
        assert not mode(text), text
    swarm = "Используй доступные возможности параллельной работы и роя агентов. Если недоступны, работай сам."
    assert mode(swarm) == "swarm"
    for client, tool in (("codex","spawn_agent"), ("claude","Agent"), ("cursor","Task"),
                         ("gemini","generalist"), ("antigravity","invoke_subagent")):
        data = dict(session_id="test2", tool_name=tool, tool_input={"prompt":swarm})
        phase = "request" if client == "cursor" else "prompt"
        field = "prompt"
        if client == "antigravity":
            data = dict(conversationId="test2", rootConversationId="test2", toolCall={"name":tool})
            field = "lastUserInput"
        def gate(**extra):
            return handle(client,"gate",{**data,**extra},root)
        assert gate()
        for text, expected in (("подключи субагента",[True,False]), (swarm,[True,True]), ("стоп",[False])):
            data[field] = text
            handle(client,phase,data,root)
            assert gate(agent_id="child")
            if client == "antigravity":
                assert gate(rootConversationId="different")
            else:
                assert gate(session_id="other")
            for allowed in expected:
                if client == "antigravity":
                    handle(client,phase,data,root)
                assert (gate() == {}) == allowed, (client,text)
    import os
    handle("claude","prompt",dict(session_id="timeout",prompt=swarm),root)
    for marker in root.glob("*.request"):
        os.utime(marker, (1, 1))
    assert handle("claude","gate",dict(session_id="timeout", tool_name="Agent"),root)
    if shutil.which("node"):
        plugin = runpy.run_path(str(here / "install-context-hooks.py"))["PLUGIN"]
        plugin = plugin.replace("__PYTHON__", json.dumps(sys.executable)).replace(
            "__HOOK__", json.dumps(str(here / "context-hook.py")))
        js = root / "plugin.mjs"
        js.write_text(plugin + """
import assert from "node:assert/strict"
const hooks = await LocusContext({client:{session:{get:async ({path:{id}}) =>
  ({data:{id,parentID:id==="child"?"root":null}})}}})
const ask = (text,sessionID="root") => hooks["chat.message"]({sessionID},
  {message:{role:"user"},parts:[{type:"text",text}]})
const task = (sessionID="root") => hooks["tool.execute.before"]({tool:"task",sessionID})
await assert.rejects(task())
await ask("spawn a subagent")
await task()
await assert.rejects(task())
await ask("use multiple agents")
await task()
await task()
await ask("use multiple agents","child")
await assert.rejects(task("child"))
await ask("stop")
await assert.rejects(task())
""", encoding="utf-8")
        subprocess.run(["node", str(js)], check=True)
        print("OpenCode plugin fixtures passed")
print("Context hook fixtures passed")
