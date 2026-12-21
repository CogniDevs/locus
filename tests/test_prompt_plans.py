"""Check the first-prompt path using a disposable installed hook."""
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class PromptPlans(unittest.TestCase):
    def test_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            with patch.dict("os.environ", {"CODEX_HOME": str(home / ".codex")}):
                runpy.run_path(str(SCRIPTS / "install-context-hooks.py"))["install"](home, True, ["codex"])
            runtime = home / ".locus/context-hooks"
            inbox = home / "inbox"
            inbox.mkdir()
            (runtime / "inbox-root.txt").write_text(str(inbox), encoding="utf-8")
            for number in range(3):
                (inbox / f"{number}.md").write_text(
                    f"Plan: Idea {number}\nTopics: demo-project\n", encoding="utf-8")
            (inbox / "4.md").write_text("Plan: Old\nTopics: demo-project\nStatus: done")
            handle = runpy.run_path(str(runtime / "context-hook.py"))["handle"]
            handle.__globals__["collect"] = lambda *a: {"level": "normal"}
            handle.__globals__["measure"] = lambda *a: (1, 100000, True)
            state = home / "state"

            def send(sid, text="demo-project", **extra):
                return handle("codex", "prompt", dict(session_id=sid, prompt=text, **extra), state)

            self.assertFalse(send("a", agent_id="child"))
            first = send("a")["hookSpecificOutput"]
            self.assertEqual(first["hookEventName"], "UserPromptSubmit")
            self.assertEqual(first["additionalContext"].count("Idea "), 2)
            self.assertNotIn("Old", first["additionalContext"])
            self.assertFalse(send("a"))
            self.assertFalse(send("b", "unrelated"))
            self.assertFalse(send("b"))
            self.assertTrue(send("c", "start", cwd=str(home / "demo-project")))
            self.assertFalse(send(""))
            for client in ("claude", "gemini", "antigravity", "cursor"):
                data = dict(session_id="shared", prompt="demo-project")
                if client == "antigravity":
                    data = dict(conversationId="shared", lastUserInput="demo-project")
                if client == "cursor":
                    data = dict(conversation_id="shared", generation_id="turn", prompt="demo-project")
                    handle(client, "request", data, state)
                    data.pop("prompt")
                self.assertIn("Idea", str(handle(client, "prompt", data, state)), client)
                self.assertNotIn("Idea", str(handle(client, "prompt", data, state)), client)
            handle.__globals__["measure"] = lambda *a: (80000, 100000, True)
            warning = send("d")
            self.assertIn("Idea", warning["hookSpecificOutput"]["additionalContext"])
            self.assertNotIn("Idea", warning["systemMessage"])
            self.assertIn("80%", warning["systemMessage"])
            for speed, usage in (("watch", 45000), ("brake", 45000), ("normal", 76000),
                                 ("watch", 76000), ("brake", 86000)):
                handle.__globals__["collect"] = lambda *a: {
                    "level": speed, "windows": {"5": {"tokens_per_min": 123456}}}
                handle.__globals__["measure"] = lambda *a: (usage, 100000, True)
                response = send("rates", "unrelated")
                if speed != "normal":
                    self.assertIn("123456", response["hookSpecificOutput"]["additionalContext"])
                if usage == 86000 or speed == "normal":
                    self.assertIn(f"{usage // 1000}%", response["systemMessage"])
                    self.assertNotIn("123456", response["systemMessage"])
                else:
                    self.assertNotIn("systemMessage", response)
