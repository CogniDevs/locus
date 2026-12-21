"""Install user-level Locus context hooks. Dry-run unless --apply."""
import argparse
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
TOOLS = runpy.run_path(str(HERE / "context-hook.py"))["TOOLS"]
MATCH = "^(" + "|".join(TOOLS) + ")$"
PLUGIN = """// locus-context-v1
import { execFile } from "node:child_process"
const speed = new Map(), seen = new Map()
function observe(info) {
  if (!info.id || !info.time?.completed || seen.has(info.id)) return
  if (seen.size >= 512) seen.delete(seen.keys().next().value)
  seen.set(info.id, true)
  const child = execFile(__PYTHON__, ["-I", __HOOK__, "opencode", "observe"],
    {timeout: 2000, windowsHide: true}, (err, stdout) => {
      if (!err) try { speed.set(info.sessionID, [JSON.parse(stdout).level, Date.now()]) } catch {}
    })
  child.stdin.on("error", () => {})
  child.stdin.end(JSON.stringify({id:info.id, session_id:info.sessionID,
    timestamp:info.time.completed, tokens:info.tokens}))
}
function intent(prompt, session_id, cwd) {
  return new Promise(resolve => {
    const child = execFile(__PYTHON__, ["-I", __HOOK__, "opencode", "intent"],
      {timeout: 2000, windowsHide: true}, (err, stdout) => {
        if (!err) try { return resolve(JSON.parse(stdout)) } catch {}
        resolve("")
      })
    child.stdin.on("error", () => {})
    child.stdin.end(JSON.stringify({prompt, session_id, cwd}))
  })
}
export const LocusContext = async ({client, directory} = {}) => {
  const requests = new Map()
  const usage = new Map(), warned = new Map()
  return {
    event: async ({ event }) => {
      const info = event.properties?.info
      if (event.type === "session.deleted" || event.type === "session.compacted") {
        const id = event.properties?.sessionID ?? info?.id
        usage.delete(id)
        requests.delete(id)
        warned.delete(id)
      }
      if (event.type !== "message.updated" || info?.role !== "assistant") return
      observe(info)
      const t = info.tokens
      if (t?.input || t?.cache?.read)
        usage.set(info.sessionID, t.input + (t.cache?.read || 0) + (t.cache?.write || 0) + (t.output || 0))
    },
    "experimental.chat.system.transform": async ({ sessionID, model }, output) => {
      const req = requests.get(sessionID)
      if (req?.hint && Date.now() < req.expires) {
        output.system.push(req.hint)
        delete req.hint
      }
      const rate = speed.get(sessionID)
      if (rate && rate[0] !== "normal" && Date.now()-rate[1] < 300000 && warned.get("rate:"+sessionID) !== rate[0]) {
        output.system.push("Locus "+rate[0]+": reduce output, avoid delegation. On brake pause heavy loops and notify user.")
        warned.set("rate:"+sessionID, rate[0])
      } else if (!rate || rate[0] === "normal") warned.delete("rate:"+sessionID)
      const count = usage.get(sessionID), window = model?.limit?.context
      if (!count || !window) return
      const pct = 100 * count / window
      const level = pct >= 85 ? 4 : pct >= 75 ? 3 : pct >= 60 ? 2 : pct >= 40 ? 1 : 0
      if (!level) { warned.delete(sessionID); return }
      if (warned.get(sessionID) === level) return
      warned.set(sessionID, level)
      const advice = ["", "Reduce tool output.", "Suggest compaction before large tasks only.",
        "Strongly recommend compaction.", "Save a handoff and pause heavy work until compaction."]
      output.system.push("Locus estimate " + pct.toFixed(1) + "%: " + advice[level])
    },
    "chat.message": async ({sessionID}, {message, parts}) => {
      requests.delete(sessionID)
      if (!sessionID || message?.role !== "user") return
      const request = {expires: Date.now()+3600000}
      requests.set(sessionID, request)
      const text = parts.filter(p => p.type === "text" && !p.synthetic && !p.ignored)
        .map(p => p.text).join(String.fromCharCode(10))
      const {mode, hint} = await intent(text, sessionID, directory)
      if (!hint && mode !== "one" && mode !== "swarm") return
      try {
        const {data} = await client.session.get({path:{id:sessionID}})
        if (data?.id === sessionID && !data.parentID) {
          request.mode = mode
          request.hint = hint
        }
      } catch {}
    },
    "tool.execute.before": async ({tool, sessionID}) => {
      if (tool !== "task") return
      const request = requests.get(sessionID)
      if (!request?.mode || Date.now() >= request.expires)
        throw new Error("Locus: isolated budget unavailable. Work solo.")
      if (request.mode === "one") requests.delete(sessionID)
    }
  }
}
"""


def build(client, config, runtime):
    def cmd(phase):
        argv = [sys.executable, "-I", str(runtime / "context-hook.py"), client, phase]
        if os.name == "nt":
            return subprocess.list2cmdline(argv).replace("\\", "/")
        return shlex.join(argv)

    def command(phase):
        return {"type": "command", "command": cmd(phase), "timeout": 3}

    gate = {"matcher": MATCH, "hooks": [command("gate")]}
    if client == "antigravity":
        config["locus-context"] = {"enabled": True, "PreToolUse": [gate],
                                   "PreInvocation": [command("prompt")]}
        return
    hooks = config.setdefault("hooks", {})
    entries = {"PreToolUse": gate, "UserPromptSubmit": {"hooks": [command("prompt")]}}
    entries["PostToolUse"] = {"hooks": [command("observe")]}
    if client == "gemini":
        entries = {"BeforeTool": gate, "BeforeAgent": entries["UserPromptSubmit"],
                   "AfterTool": entries["PostToolUse"]}
        for entry in entries.values():
            entry["hooks"][0]["timeout"] = 3000
    if client == "cursor":
        config.setdefault("version", 1)
        entries = {"beforeSubmitPrompt": {"command": cmd("request")},
                   "preToolUse": {"matcher": MATCH, "command": cmd("gate")},
                   "postToolUse": {"command": cmd("prompt")}}
    for event, entry in entries.items():
        items = hooks.setdefault(event, [])
        if not isinstance(items, list):
            raise ValueError("Unexpected hooks format")
        if entry not in items:
            items.append(entry)


def install(home, apply, clients):
    paths = dict(codex=Path(os.getenv("CODEX_HOME") or home / ".codex") / "hooks.json",
                 claude=Path(os.getenv("CLAUDE_CONFIG_DIR") or home / ".claude") / "settings.json",
                 gemini=home / ".gemini/settings.json",
                 antigravity=home / ".gemini/config/hooks.json",
                 cursor=home / ".cursor/hooks.json",
                 opencode=home / ".config/opencode/plugins/locus-context.js")
    runtime = home / ".locus/context-hooks"
    changes = {runtime / name: (HERE / name).read_bytes()
               for name in ("context-hook.py", "route-cost.py", "locus-usage.py")}
    changes[runtime / "search-kb.py"] = (HERE / "search-kb.py").read_bytes()
    changes[runtime / "inbox-root.txt"] = str(HERE.parent / "inbox").encode("utf-8")
    for client in clients or paths:
        path = paths[client]
        if client == "opencode":
            if path.exists() and not path.read_text(encoding="utf8").startswith("// locus-context-v1"):
                raise ValueError("Existing unrelated plugin")
            changes[path] = PLUGIN.replace("__PYTHON__",json.dumps(sys.executable)).replace(
                "__HOOK__",json.dumps(str(runtime / "context-hook.py"))).encode()
            continue
        obj = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
        build(client, obj, runtime)
        changes[path] = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()
    for path, content in changes.items():
        if path.is_symlink():
            raise ValueError("Refusing symlink")
        if path.exists() and path.read_bytes() == content:
            continue
        print("update" if apply else "preview", path)
        if apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                backup = path.with_name(path.name + ".locus-" + str(time.time_ns()) + ".bak")
                with backup.open("xb") as out:
                    backup.chmod(0o600)
                    out.write(path.read_bytes())
            tmp = path.with_name(path.name + ".tmp-" + str(time.time_ns()))
            with tmp.open("xb") as out:
                tmp.chmod(0o600)
                out.write(content)
            tmp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--client", action="append", choices=[
        "codex", "claude", "gemini", "antigravity", "cursor", "opencode"])
    args = parser.parse_args()
    install(Path.home(), args.apply, args.client)
