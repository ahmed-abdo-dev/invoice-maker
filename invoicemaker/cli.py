"""Command line: python3 -m invoicemaker invoice.json -o invoice.pdf"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .model import Invoice, InvoiceError
from .numbering import reserve
from .render import write_html, write_pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="invoicemaker",
        description="Turn a small JSON file into an invoice PDF, and optionally an HTML copy.",
    )
    parser.add_argument("input", help="the invoice JSON file")
    parser.add_argument("-o", "--out", help="PDF to write (default: <number>.pdf next to the JSON)")
    parser.add_argument("--html", help="also write a printable HTML copy (use this for Arabic text)")
    parser.add_argument(
        "--counter",
        help="JSON file that keeps the invoice number sequence, for example invoices/.counter.json",
    )
    args = parser.parse_args(argv)

    source = Path(args.input)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"error: cannot read {source}: {exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"error: {source} is not valid JSON ({exc.msg} at line {exc.lineno})", file=sys.stderr)
        return 1

    if args.counter:
        try:
            data["number"] = reserve(args.counter, str(data.get("number", "")).strip())
        except (OSError, ValueError) as exc:
            print(f"error: counter file: {exc}", file=sys.stderr)
            return 1

    try:
        invoice = Invoice.from_dict(data)
    except InvoiceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not invoice.number:
        print("error: the invoice needs a number, either in the JSON or through --counter", file=sys.stderr)
        return 1

    destination = Path(args.out) if args.out else source.with_name(f"{invoice.number}.pdf")

    try:
        write_pdf(invoice, destination)
    except OSError as exc:
        print(f"error: cannot write {destination}: {exc}", file=sys.stderr)
        return 1

    written = [str(destination)]
    if args.html:
        written.append(str(write_html(invoice, args.html)))

    print(f"Invoice {invoice.number} for {invoice.client.name}")
    print(f"  items: {len(invoice.items)}   subtotal: {invoice.format_money(invoice.subtotal)}")
    if invoice.discount_amount:
        print(f"  discount: {invoice.format_money(invoice.discount_amount)}")
    if invoice.tax_rate:
        print(f"  tax {invoice.tax_rate.normalize():f}%: {invoice.format_money(invoice.tax_amount)}")
    print(f"  total: {invoice.format_money(invoice.total)}")
    for path in written:
        print(f"  wrote {path}")
    return 0
