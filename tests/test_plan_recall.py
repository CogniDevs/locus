"""Regression checks for subject filters and task-time reminders."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class RecallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for directory in ("inbox", "memory", "knowledge"):
            (self.root / directory).mkdir()

    def cli(self, *args, script="search-kb.py"):
        result = subprocess.run([sys.executable, str(SCRIPTS / script), "--root",
                                 str(self.root), *args], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_scoped_reminders(self):
        for i, status in enumerate(("open", "pending", "done", "cancelled", "open")):
            (self.root / "inbox" / f"{i}.md").write_text(
                f"# Example\nPlan: Action {i}\nTopics: demo-project\nStatus: {status}", encoding="utf-8")
        (self.root / "memory/user-profile.md").write_text(
            "# Bio\nPrivate\n## Current Goals\n- Read more\n## Other\n- Ignore", encoding="utf-8")
        (self.root / "memory/active-focus.md").write_text("# Active Focus\n- Current task", encoding="utf-8")
        result = self.cli("demo-project", "--compact")
        self.assertEqual(result.count("[Plan]"), 2)
        self.assertNotIn("Read more", result)
        self.assertNotIn("[Plan]", self.cli("demo-project", "--scope", "knowledge"))
        self.assertNotIn("[Plan]", self.cli("unrelated"))
        self.assertLessEqual(len(self.cli("demo-project", "--budget", "45")), 45)
        summary = self.cli("какие там были планы?")
        for text in ("Read more", "Current task", "Action 4"):
            self.assertIn(text, summary)
        for text in ("Action 2", "Action 3", "Private", "Ignore"):
            self.assertNotIn(text, summary)
        self.assertEqual(len(json.loads(self.cli("--plans", "demo-project", "--json"))["plans"]), 3)

    def test_classification(self):
        self.cli("--kind", "cards", "--slug", "ranking", "--title", "Test ranking",
                 "--domain", "retrieval", "--tags", "concept", "--contexts", "demo",
                 script="add-locus.py")
        args = ("ranking", "--scope", "knowledge", "--json", "--context", "demo")
        hit = json.loads(self.cli(*args, "--type", "concept"))["results"]["knowledge"][0]
        self.assertEqual(hit["contexts"], ["demo"])
        self.assertEqual(hit["domain"], "retrieval")
        self.assertFalse(json.loads(self.cli(*args, "--type", "pattern"))["results"])
