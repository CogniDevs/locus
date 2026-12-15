"""Offline regression checks for index traversal and opt-in scoped retrieval."""
import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
audit = importlib.import_module("audit-kb")
import palaces


class PalaceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.put("docs/INDEX.md", "[child](sub/INDEX.md)")
        self.put("docs/sub/INDEX.md", "[back](../INDEX.md) [file](a.md#part)")
        self.put("docs/sub/a.md", "ok")
        self.put("skills/meta/check/SKILL.md", self.skill("check"))
        for key in ("lab", "other"):
            self.put(f"palaces/{key}/INDEX.md", "probehidden")
            self.put(f"palaces/{key}/palace.json", json.dumps({
                "version": 1, "id": key, "summary": "test",
                "uses": {key + "-check": ["core/check"]}}))
            self.put(f"palaces/{key}/skills/{key}-check/SKILL.md", self.skill(key + "-check"))

    def skill(self, name):
        return f"---\nname: {name}\ndescription: probealpha {name}\n---\n"

    def put(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf8")
        return file

    def search(self, *args, query="probealpha", ok=True):
        result = subprocess.run([sys.executable, SCRIPTS / "search-kb.py", query,
                                 "--root", self.root, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        return result.stdout

    def test_index_cycle_and_orphan(self):
        self.put("docs/unlinked/INDEX.md", "lost")
        self.put("docs/INDEX.md", "[child](sub/INDEX.md) [external](../INDEX.md)")
        self.put("INDEX.md", "[lost](docs/unlinked/INDEX.md)")
        warnings = "\n".join(audit.lint_wiki_health(self.root))
        self.assertIn("unlinked/INDEX.md", warnings)
        self.assertNotIn("sub/a.md", warnings)

    def test_global_unchanged(self):
        self.assertNotIn("palaces/", self.search("--scope", "skills"))

    def test_local_and_core(self):
        out = self.search("--palace", "lab", "--explain", "--json")
        self.assertEqual({row["name"] for row in json.loads(out)["results"]["skills"]},
                         {"check", "lab-check"})
        self.assertNotIn("other", out)
        empty = self.search("--palace", "lab", "--json", query="probehidden")
        self.assertEqual(json.loads(empty)["results"], {})

    def test_exact_ids(self):
        for name in ("core/check", "lab/lab-check"):
            rows = json.loads(self.search("--palace", "lab", "--json", query=name))
            self.assertEqual([r["name"] for r in rows["results"]["skills"]], [name.split("/")[1]])
        self.assertNotIn("SKILL.md", self.search("--palace", "lab", query="core/lab-check"))

    def test_fail_closed(self):
        for query in ("other/other-check", "unknown/check"):
            self.search("--palace", "lab", query=query, ok=False)
        self.search("--palace", "lab", query="probealpha and/or check")
        for key in ("missing", "..", "../lab", "", "core"):
            self.search("--palace", key, ok=False)
        for flags in (("--all-journal",), ("--timeline", "2026-01-01"),
                      ("--scope", "docs"), ("--scope", "skills,inbox")):
            self.search("--palace", "lab", *flags, ok=False)

    def test_invalid_contract(self):
        self.assertEqual(palaces.audit_tree(self.root), [])
        for change in ({"version": 2}, {"id": "wrong"}, {"uses": {"lab-check": ["other/other-check"]}},
                       {"uses": {"lab-check": ["core/missing"]}}, {"parent": "other"}):
            self.put("palaces/lab/palace.json", json.dumps(
                {"id": "lab", "version": 1, "summary": "test", **change}))
            self.assertTrue(palaces.audit_tree(self.root))
            self.search("--palace", "lab", ok=False)

    def test_collision(self):
        self.put("skills/meta/lab-check/SKILL.md", self.skill("lab-check"))
        self.assertTrue(palaces.audit_tree(self.root))

    def test_boundaries(self):
        self.put("palaces/lab/INDEX.md", "[x](../other/INDEX.md) [y](missing.md)")
        self.put("palaces/lab/work/a.jsonl", "ghp_" + "a" * 36)
        errors = audit.audit_markdown_links(self.root)[2]
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(audit.audit_secrets(self.root))

    def test_core_link_to_palace(self):
        self.put("knowledge/cards/note.md", "[local](../../palaces/lab/INDEX.md)")
        self.assertTrue(audit.audit_markdown_links(self.root)[2])

    def test_symlink(self):
        try:
            (self.root / "palaces" / "escape").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(ValueError):
            palaces.audit_tree(self.root)
        self.search("--palace", "escape", ok=False)

    def test_unrelated_changes_do_not_affect_scores(self):
        before = self.search("--palace", "lab", "--json")
        self.put("palaces/other/skills/other-check/SKILL.md", "probealpha " * 50)
        self.assertEqual(before, self.search("--palace", "lab", "--json"))
