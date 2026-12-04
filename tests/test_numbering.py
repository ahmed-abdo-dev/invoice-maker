"""Tests for the invoice number sequence."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from invoicemaker.numbering import load_state, reserve, save_state


class NumberingTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "counter.json"

    def test_first_number(self):
        self.assertEqual(reserve(self.path), "INV-0001")

    def test_numbers_go_up(self):
        self.assertEqual(reserve(self.path), "INV-0001")
        self.assertEqual(reserve(self.path), "INV-0002")
        self.assertEqual(json.loads(self.path.read_text())["next"], 3)

    def test_requested_number_is_kept_and_counter_moves_ahead(self):
        self.assertEqual(reserve(self.path, "INV-0042"), "INV-0042")
        self.assertEqual(reserve(self.path), "INV-0043")

    def test_a_lower_requested_number_does_not_rewind_the_counter(self):
        reserve(self.path)
        reserve(self.path)
        reserve(self.path, "INV-0001")
        self.assertEqual(reserve(self.path), "INV-0003")

    def test_custom_prefix_and_padding(self):
        save_state(self.path, {"prefix": "2026-", "next": 7, "padding": 3})
        self.assertEqual(reserve(self.path), "2026-007")

    def test_missing_file_starts_at_one(self):
        self.assertEqual(load_state(self.path)["next"], 1)

    def test_broken_file_is_an_error(self):
        self.path.write_text("{not json")
        with self.assertRaises(ValueError):
            load_state(self.path)
