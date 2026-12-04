"""Tests for the invoice maths and validation."""

import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from invoicemaker.model import Invoice, InvoiceError


def sample(**overrides):
    data = {
        "number": "INV-0001",
        "issue_date": "2026-12-05",
        "seller": {"name": "Ahmed Abdo", "address": "Minya, Egypt"},
        "client": {"name": "Cairo Coffee Roasters"},
        "items": [
            {"description": "Clean 4 exports", "quantity": 4, "unit_price": 350},
            {"description": "Merging script", "quantity": 1, "unit_price": 1800},
        ],
    }
    data.update(overrides)
    return data


class TotalTests(unittest.TestCase):
    def test_subtotal_and_total_without_tax(self):
        invoice = Invoice.from_dict(sample())
        self.assertEqual(invoice.subtotal, Decimal("3200.00"))
        self.assertEqual(invoice.tax_amount, Decimal("0.00"))
        self.assertEqual(invoice.total, Decimal("3200.00"))

    def test_tax_is_added_after_the_discount(self):
        invoice = Invoice.from_dict(sample(tax_rate=14, discount=200))
        self.assertEqual(invoice.subtotal, Decimal("3200.00"))
        self.assertEqual(invoice.taxable, Decimal("3000.00"))
        self.assertEqual(invoice.tax_amount, Decimal("420.00"))
        self.assertEqual(invoice.total, Decimal("3420.00"))

    def test_fractional_quantity(self):
        invoice = Invoice.from_dict(
            sample(items=[{"description": "Training", "quantity": 1.5, "unit_price": 400, "unit": "hours"}])
        )
        self.assertEqual(invoice.subtotal, Decimal("600.00"))

    def test_rounding_is_half_up_to_two_decimals(self):
        invoice = Invoice.from_dict(
            sample(items=[{"description": "Hourly", "quantity": 3, "unit_price": "333.333"}])
        )
        self.assertEqual(invoice.subtotal, Decimal("1000.00"))

    def test_discount_cannot_make_the_total_negative(self):
        invoice = Invoice.from_dict(sample(discount=9999))
        self.assertEqual(invoice.taxable, Decimal("0.00"))
        self.assertEqual(invoice.total, Decimal("0.00"))

    def test_money_formatting(self):
        invoice = Invoice.from_dict(sample(currency="EGP"))
        self.assertEqual(invoice.format_money(Decimal("1234.5")), "1,234.50 EGP")


class ValidationTests(unittest.TestCase):
    def test_missing_client_name(self):
        with self.assertRaises(InvoiceError) as caught:
            Invoice.from_dict(sample(client={"email": "x@y.com"}))
        self.assertIn("client.name", str(caught.exception))

    def test_no_items(self):
        with self.assertRaises(InvoiceError) as caught:
            Invoice.from_dict(sample(items=[]))
        self.assertIn("at least one item", str(caught.exception))

    def test_item_needs_a_description(self):
        with self.assertRaises(InvoiceError) as caught:
            Invoice.from_dict(sample(items=[{"quantity": 1, "unit_price": 10}]))
        self.assertIn("items[0].description", str(caught.exception))

    def test_quantity_must_be_positive(self):
        with self.assertRaises(InvoiceError):
            Invoice.from_dict(sample(items=[{"description": "x", "quantity": 0, "unit_price": 10}]))

    def test_price_cannot_be_negative(self):
        with self.assertRaises(InvoiceError):
            Invoice.from_dict(sample(items=[{"description": "x", "quantity": 1, "unit_price": -5}]))

    def test_tax_rate_range(self):
        with self.assertRaises(InvoiceError):
            Invoice.from_dict(sample(tax_rate=140))

    def test_bad_date(self):
        with self.assertRaises(InvoiceError) as caught:
            Invoice.from_dict(sample(issue_date="05/12/2026"))
        self.assertIn("2026-12-05", str(caught.exception))

    def test_optional_due_date(self):
        invoice = Invoice.from_dict(sample(due_date="2026-12-19"))
        self.assertEqual(invoice.due_date, date(2026, 12, 19))
        self.assertIsNone(Invoice.from_dict(sample()).due_date)
