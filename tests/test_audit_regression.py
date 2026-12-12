"""Regression checks for portable Locus entry points and knowledge paths."""

import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
audit = importlib.import_module("audit-kb")


class AuditRegressionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")

    def test_shims_need_a_real_source(self):
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write("GEMINI.md", "@AGENTS.md\n")
        self.write(".cursorrules", "Read AGENTS.md.\n")
        for contents in (None, "  \n", "# Instructions\n"):
            with self.subTest(contents=contents):
                if contents is not None:
                    self.write("AGENTS.md", contents)
                _, errors = audit.audit_instruction_shims(self.root)
                self.assertEqual(bool(errors), contents != "# Instructions\n", errors)

    def test_imports_in_examples_or_backup_names_do_not_count(self):
        self.write("AGENTS.md", "# Instructions\n")
        self.write(".cursorrules", "Read AGENTS.md.\n")
        self.write("CLAUDE.md", "@AGENTS.md.bak\n<!-- @AGENTS.md -->\n```\n@AGENTS.md\n```\n")
        self.write("GEMINI.md", "~~~\n@AGENTS.md\n~~~\n")
        _, errors = audit.audit_instruction_shims(self.root)
        for name in ("CLAUDE.md", "GEMINI.md"):
            self.assertTrue(any(name in error for error in errors), errors)

    def test_evaluation_docs_links_exclude_local_reports(self):
        self.write("evals/cases/test.md", "[case](../README.md#case)\n[missing](missing.md)")
        self.write("evals/README.md", "# Case\n")
        self.write("evals/reports/local.md", "[local](local.md)")
        _, checked, errors = audit.audit_markdown_links(self.root)
        self.assertEqual(checked, 2)
        self.assertEqual(errors, ["evals/cases/test.md: broken link 'missing.md'"])

    def test_index_must_target_markdown_cards(self):
        self.write("knowledge/cards/nested/valid.md", "# Example\n")
        self.write("knowledge/cards/data.txt", "data")
        self.write("knowledge/unlisted.md", "unlisted")
        valid = {"id": "valid", "file": "knowledge/cards/nested/valid.md"}
        self.write("knowledge/index.json", json.dumps([valid]))
        self.assertEqual(audit.audit_index(self.root)[1], [])
        for path in ("knowledge/cards/../unlisted.md", "knowledge/cards/data.txt",
                     "knowledge/cards/./nested/valid.md"):
            with self.subTest(path=path):
                self.write("knowledge/index.json", json.dumps([valid, {"id": "invalid", "file": path}]))
                _, errors, _ = audit.audit_index(self.root)
                self.assertTrue(any("invalid" in error for error in errors), errors)
