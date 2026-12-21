import runpy
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inbox-review.py"
review = runpy.run_path(str(SCRIPT))["review"]


class InboxReviewTest(unittest.TestCase):
    def test_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "inbox"
            folder.mkdir()
            (root / "a b.md").touch()
            (folder / "README.md").touch()
            self.assertEqual(review(root), [])
            body = ("[ok](../a%20b.md#test) [remote](https://example.org) [x](#x) "
                    "[bad](нет.md) `[code](skip.md)`\n```md\n[x](code.md)\n```")
            for name in ("a.md", "b.md"):
                (folder / name).write_text(body, encoding="utf-8")
            rows = review(root)
            self.assertEqual(rows[0]["missing"], ["нет.md"])
            self.assertEqual(rows[1]["duplicate"], "a.md")
            self.assertEqual((folder / "a.md").read_text(encoding="utf-8"), body)
