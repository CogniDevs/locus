import csv
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import evals
finally:
    sys.path.pop(0)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.suite, self.cases = evals.casebook((evals.ROOT / "cases.md").read_text(encoding="utf-8"))
        stream = io.StringIO()
        evals.generate(csv.writer(stream), self.suite, self.cases, ["lookup"], 1)
        self.rows = list(csv.DictReader(io.StringIO(stream.getvalue())))
        for row in self.rows:
            row.update(client="chat", model="demo", effort="default", environment="test",
                       revision=row["variant"], change="one rule", status="PASS", evidence="checked")

    def compare(self, rows):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, evals.FIELDS)
        writer.writeheader()
        writer.writerows(rows)
        stream.seek(0)
        return evals.compare(stream, self.suite, self.cases)

    def test_book(self):
        self.assertTrue({"lookup", "repair", "correction", "visibility", "routing"} <= self.cases.keys())
        self.assertIn("holdout", self.cases["repair"])
        self.assertEqual(self.compare(self.rows)[1], 0)
        with self.assertRaises(ValueError):
            evals.casebook("\n## bad\n> test\n- one: a\n- one: b")

    def test_hidden_trace_and_failure_precedence(self):
        self.rows[-1]["status"] = "UNKNOWN"
        self.assertEqual(self.compare(self.rows)[1], 3)
        self.rows[-2]["status"] = "BLOCKED"
        self.assertIn("B FAIL=0 BLOCKED=1", "\n".join(self.compare(self.rows)[0]))
        self.rows[-3]["status"] = "FAIL"
        lines, code = self.compare(self.rows)
        self.assertEqual(code, 1)
        self.assertIn("B FAIL=1", "\n".join(lines))

    def test_regression_even_if_both_variants_fail(self):
        self.rows[0]["status"] = self.rows[-1]["status"] = "FAIL"
        self.assertEqual(self.compare(self.rows)[1], 1)

    def test_invalid_report(self):
        for rows in ([], self.rows[:-1], self.rows * 2):
            with self.assertRaises(ValueError):
                self.compare(rows)
        for field in ("suite", "client", "model", "environment", "status", "revision", "evidence"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.compare(self.rows[:-1] + [dict(self.rows[-1], **{field: "" if field == "evidence" else "other"})])

    def test_missing_pair(self):
        with self.assertRaises(ValueError):
            self.compare([dict(row, plan="2xlookup") for row in self.rows])

    def test_existing_and_unproven_failure(self):
        self.rows[-1]["status"] = "FAIL"
        self.rows[2]["status"] = "UNKNOWN"
        self.assertEqual(self.compare(self.rows)[1], 3)
        self.rows[2]["status"] = "FAIL"
        self.assertEqual(self.compare(self.rows)[1], 4)
