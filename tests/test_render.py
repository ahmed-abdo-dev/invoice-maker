"""Tests for the PDF and HTML output."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from invoicemaker.model import Invoice
from invoicemaker.render import write_html, write_pdf

DATA = {
    "number": "INV-0007",
    "issue_date": "2026-12-05",
    "due_date": "2026-12-19",
    "tax_rate": 14,
    "discount": 100,
    "seller": {"name": "Ahmed Abdo", "address": "Minya, Egypt", "email": "ahmedabdo.dev@proton.me"},
    "client": {"name": "Cairo Coffee <Roasters>", "address": "12 Talaat Harb St, Cairo"},
    "items": [
        {"description": "Clean 4 monthly exports", "quantity": 4, "unit_price": 350},
        {"description": "Merging script & report", "quantity": 1, "unit_price": 1800},
    ],
    "notes": "Payment within 14 days.",
    "payment_details": "Bank transfer.",
}


class PdfTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.invoice = Invoice.from_dict(DATA)

    def test_writes_a_pdf_with_the_numbers_in_it(self):
        from pypdf import PdfReader

        path = write_pdf(self.invoice, self.dir / "invoice.pdf")
        self.assertTrue(path.exists())
        self.assertTrue(path.read_bytes().startswith(b"%PDF"))
        text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
        self.assertIn("INV-0007", text)
        self.assertIn("Ahmed Abdo", text)
        self.assertIn("3,534.00", text)  # 3200 - 100 discount = 3100, + 14% tax = 3534
        self.assertIn("Total", text)

    def test_creates_missing_folders(self):
        path = write_pdf(self.invoice, self.dir / "nested" / "deeper" / "invoice.pdf")
        self.assertTrue(path.exists())


class HtmlTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.invoice = Invoice.from_dict(DATA)

    def test_html_has_the_content(self):
        path = write_html(self.invoice, self.dir / "invoice.html")
        text = path.read_text(encoding="utf-8")
        self.assertIn("INV-0007", text)
        self.assertIn("Cairo Coffee", text)
        self.assertIn("3,534.00 EGP", text)  # 3100 taxable + 14% tax
        self.assertIn("<!doctype html>", text)

    def test_html_escapes_markup_in_names(self):
        path = write_html(self.invoice, self.dir / "invoice.html")
        text = path.read_text(encoding="utf-8")
        self.assertIn("&lt;Roasters&gt;", text)
        self.assertNotIn("<Roasters>", text)

    def test_arabic_text_survives(self):
        data = dict(DATA)
        data["client"] = {"name": "مقهى القاهرة", "address": "شارع طلعت حرب، القاهرة"}
        invoice = Invoice.from_dict(data)
        path = write_html(invoice, self.dir / "ar.html")
        self.assertIn("مقهى القاهرة", path.read_text(encoding="utf-8"))
