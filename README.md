# invoice-maker

Turns a small JSON file into a clean invoice PDF, with correct totals, tax and
discount, and invoice numbers that go up by one. It can also write a printable
HTML copy, which is the one to use when the client's name is in Arabic.

Needs `reportlab` for the PDF. The totals use Python's `Decimal`, so the numbers
are exact, not floating point guesses.

## Run it

```bash
pip install reportlab
python3 -m invoicemaker samples/invoice_sample.json \
    --counter samples/out/.counter.json \
    -o samples/out/invoice-INV-0001.pdf \
    --html samples/out/invoice-INV-0001.html
```

Output:

```
Invoice INV-0001 for Cairo Coffee Roasters
  items: 3   subtotal: 3,800.00 EGP
  tax 14%: 532.00 EGP
  total: 4,332.00 EGP
  wrote samples/out/invoice-INV-0001.pdf
  wrote samples/out/invoice-INV-0001.html
```

The invoice itself: your name and address, the client, a table of items, then
subtotal, discount, tax and total, with notes and payment details underneath.
`samples/out/invoice-INV-0001.pdf` is a real generated example you can open.

## The input file

```json
{
  "number": "",
  "issue_date": "2026-12-05",
  "due_date": "2026-12-19",
  "currency": "EGP",
  "tax_rate": 14,
  "discount": 0,
  "seller": {"name": "Ahmed Abdo", "address": "Minya, Egypt", "email": "ahmedabdo.dev@proton.me"},
  "client": {"name": "Cairo Coffee Roasters", "address": "12 Talaat Harb St, Cairo"},
  "items": [
    {"description": "Clean and standardise 4 monthly sales exports (Excel)", "quantity": 4, "unit_price": 350},
    {"description": "One training session", "quantity": 1.5, "unit_price": 400, "unit": "hours"}
  ],
  "notes": "Payment within 14 days of the invoice date.",
  "payment_details": "Bank transfer."
}
```

Leave `number` empty and pass `--counter` to get `INV-0001`, `INV-0002`, and so
on. Put a number in the file and that number is used, while the counter moves
past it so the next one is still higher.

Every mistake in the file is reported in plain words, for example
`items[0].quantity must be more than zero` or `issue_date must look like
2026-12-05`, and nothing is written.

## Arabic invoices

The PDF uses the fonts built into ReportLab, which only cover Latin text, so an
Arabic client name would come out with the letters unjoined. Use `--html` for
those: the HTML file prints correctly from any browser and keeps Arabic intact.
Both files carry the same numbers.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

32 tests: the totals (discount before tax, half-up rounding to two decimals,
fractional quantities, a discount that would make the total negative), the
validation messages, the number sequence, the PDF (read back with `pypdf` to
check the number, the client and the total are really in it), the HTML
(including escaping and Arabic text), and the command line end to end.

## How it is built

| File | What is in it |
| --- | --- |
| `invoicemaker/model.py` | the invoice, the items, the totals, and the validation |
| `invoicemaker/render.py` | the PDF and the HTML |
| `invoicemaker/numbering.py` | the invoice number sequence |
| `invoicemaker/cli.py` | the command line |

## Ideas for next steps

- a monthly summary: all invoices in a folder, one page of totals
- your logo at the top of the PDF
- writing the invoice into a small SQLite file so you can search past invoices

---

## بالعربي

بتاخد ملف JSON صغير فيه بياناتك وبيانات العميل والبنود، وتطلع فاتورة PDF نضيفة
بالمجموع والضريبة والخصم، وترقيم تلقائي للفواتير. الحساب بالـ Decimal فالأرقام
مظبوطة مش تقريبية.

لو اسم العميل بالعربي، استخدم `--html` عشان الحروف تطلع متصلة صح في المتصفح.

```bash
python3 -m invoicemaker samples/invoice_sample.json -o out.pdf --counter out/.counter.json
python3 -m unittest discover -s tests -v
```
