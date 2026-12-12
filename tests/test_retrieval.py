"""End-to-end search regressions using only synthetic content."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "search-kb.py"


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name, body in [
            ("humanizer", "unrelated " * 600),
            ("academic-humanizer", "humanizer academic " * 6),
        ]:
            path = self.root / "skills" / name / "SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(f"---\nname: {name}\n---\n{body}", encoding="utf-8")

    def search(self, query, *args):
        return subprocess.check_output(
            [sys.executable, str(SCRIPT), "--root", str(self.root),
             "--scope", "skills", query, *args],
            text=True, encoding="utf-8",
        )

    def test_exact_skill_before_limit(self):
        data = json.loads(self.search(" HUMANIZER ", "--limit", "1", "--json"))
        self.assertEqual(data["results"]["skills"][0]["name"], "humanizer")

    def test_phrase_still_uses_relevance(self):
        data = json.loads(self.search("humanizer academic", "--json"))
        self.assertEqual(data["results"]["skills"][0]["name"], "academic-humanizer")

    def test_text_budget_includes_marker_and_newlines(self):
        for query in ("humanizer", "unmatchedword"):
            for cap in (1, 24, 45, 100):
                with self.subTest(query=query, cap=cap):
                    out = self.search(query, "--compact", "--budget", str(cap))
                    self.assertLessEqual(len(out), cap)

    def test_exact_fit_preserves_all_results(self):
        output = self.search("humanizer", "--compact")
        self.assertEqual(self.search("humanizer", "--compact", "--budget", str(len(output))), output)



class InboxRetrievalTest(unittest.TestCase):
    def test_generated_metadata_does_not_match(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inbox = root / "inbox"
            inbox.mkdir()
            (inbox / "2026-12-12-session-demo.md").write_text(
                "# Session Draft: global (2026-12-12)\n\n"
                "- **Conversation**: metadataonly\n"
                "- **Context**: global\n"
                "- **Tool steps**: 4\n"
                "- **Initial request**: orchid\n", encoding="utf-8",
            )
            for query, expected in (("metadataonly", 0), ("context", 0), ("orchid", 1)):
                with self.subTest(query=query):
                    output = subprocess.check_output(
                        [sys.executable, str(SCRIPT), "--root", str(root), "--scope",
                         "inbox", query, "--json"], encoding="utf-8",
                    )
                    self.assertEqual(len(json.loads(output)["results"].get("inbox", [])), expected)
