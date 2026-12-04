"""End-to-end tests for the command line."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from invoicemaker.cli import main

DATA = {
    "issue_date": "2026-12-05",
    "tax_rate": 14,
    "seller": {"name": "Ahmed Abdo"},
    "client": {"name": "Cairo Coffee Roasters"},
    "items": [{"description": "Clean 4 exports", "quantity": 4, "unit_price": 350}],
}


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.source = self.dir / "invoice.json"
        self.counter = self.dir / "counter.json"

    def write(self, data):
        self.source.write_text(json.dumps(data), encoding="utf-8")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def test_writes_a_pdf_and_prints_a_summary(self):
        self.write(dict(DATA, number="INV-0001"))
        target = self.dir / "out.pdf"
        code, out, _ = self.run_cli(self.source, "-o", target)
        self.assertEqual(code, 0)
        self.assertIn("Invoice INV-0001 for Cairo Coffee Roasters", out)
        self.assertIn("total: 1,596.00 EGP", out)
        self.assertTrue(target.exists())

    def test_counter_numbers_two_invoices(self):
        self.write(DATA)
        self.run_cli(self.source, "-o", self.dir / "a.pdf", "--counter", self.counter)
        code, out, _ = self.run_cli(self.source, "-o", self.dir / "b.pdf", "--counter", self.counter)
        self.assertEqual(code, 0)
        self.assertIn("Invoice INV-0002", out)
        self.assertEqual(json.loads(self.counter.read_text())["next"], 3)

    def test_html_copy(self):
        self.write(dict(DATA, number="INV-0005"))
        html_path = self.dir / "invoice.html"
        code, _, _ = self.run_cli(self.source, "-o", self.dir / "x.pdf", "--html", html_path)
        self.assertEqual(code, 0)
        self.assertIn("INV-0005", html_path.read_text(encoding="utf-8"))

    def test_missing_number_is_an_error(self):
        self.write(DATA)
        code, _, err = self.run_cli(self.source, "-o", self.dir / "x.pdf")
        self.assertEqual(code, 1)
        self.assertIn("needs a number", err)

    def test_invalid_json(self):
        self.source.write_text("{oops", encoding="utf-8")
        code, _, err = self.run_cli(self.source)
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)

    def test_validation_error_is_reported(self):
        self.write({"issue_date": "2026-12-05", "seller": {"name": "A"}, "client": {"name": "B"}, "items": []})
        code, _, err = self.run_cli(self.source, "-o", self.dir / "x.pdf")
        self.assertEqual(code, 1)
        self.assertIn("at least one item", err)
