"""Two ways to print an invoice: a PDF, and an HTML file you can print or email.

The PDF uses the fonts built into ReportLab, which cover Latin text only. For
Arabic names use --html: the browser shapes Arabic correctly, the PDF cannot.
"""

from __future__ import annotations

import html
from pathlib import Path

from .model import Invoice

INK = "#111827"
MUTED = "#6b7280"
LINE = "#e5e7eb"
ACCENT = "#1f2937"


def _money(invoice: Invoice, value) -> str:
    return invoice.format_money(value)


def _party_lines(party) -> list[str]:
    lines = [party.name]
    if party.address:
        lines.extend(party.address.splitlines())
    if party.tax_id:
        lines.append(f"Tax ID: {party.tax_id}")
    if party.email:
        lines.append(party.email)
    if party.phone:
        lines.append(party.phone)
    return lines


def write_pdf(invoice: Invoice, path: str | Path) -> Path:
    """Draw the invoice as a single-page A4 PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9, leading=13, textColor=colors.HexColor(INK))
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.HexColor(MUTED))
    title = ParagraphStyle("title", parent=styles["Title"], fontSize=22, alignment=0, textColor=colors.HexColor(ACCENT))

    def para(text: str, style=body) -> Paragraph:
        return Paragraph(html.escape(str(text)).replace("\n", "<br/>"), style)

    document = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Invoice {invoice.number}",
        author=invoice.seller.name,
    )

    story = [Paragraph("INVOICE", title), Spacer(1, 4 * mm)]

    header = Table(
        [[
            [para(f"Invoice {invoice.number}"), para(f"Issued {invoice.issue_date.isoformat()}", small)]
            + ([para(f"Due {invoice.due_date.isoformat()}", small)] if invoice.due_date else []),
            [para("From", small)] + [para(line) for line in _party_lines(invoice.seller)],
            [para("Bill to", small)] + [para(line) for line in _party_lines(invoice.client)],
        ]],
        colWidths=[58 * mm, 58 * mm, 58 * mm],
    )
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story += [header, Spacer(1, 8 * mm)]

    rows = [["Description", "Qty", "Unit price", "Amount"]]
    for item in invoice.items:
        quantity = f"{item.quantity.normalize():f}"
        if item.unit:
            quantity = f"{quantity} {item.unit}"
        rows.append([item.description, quantity, _money(invoice, item.unit_price), _money(invoice, item.amount)])

    table = Table(rows, colWidths=[88 * mm, 22 * mm, 30 * mm, 34 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(INK)),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor(LINE)),
                ("LINEBELOW", (0, 1), (-1, -2), 0.25, colors.HexColor(LINE)),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story += [table, Spacer(1, 6 * mm)]

    totals_rows = [["Subtotal", _money(invoice, invoice.subtotal)]]
    if invoice.discount_amount:
        totals_rows.append(["Discount", f"-{_money(invoice, invoice.discount_amount)}"])
    if invoice.tax_rate:
        totals_rows.append([f"Tax ({invoice.tax_rate.normalize():f}%)", _money(invoice, invoice.tax_amount)])
    totals_rows.append(["Total", _money(invoice, invoice.total)])

    totals = Table(totals_rows, colWidths=[40 * mm, 40 * mm], hAlign="RIGHT")
    totals.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("LINEABOVE", (0, -1), (-1, -1), 0.75, colors.HexColor(INK)),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story += [totals]

    if invoice.notes or invoice.payment_details:
        story += [Spacer(1, 8 * mm)]
        if invoice.notes:
            story += [para("Notes", small), para(invoice.notes)]
        if invoice.payment_details:
            story += [Spacer(1, 3 * mm), para("Payment details", small), para(invoice.payment_details)]

    document.build(story)
    return path


def write_html(invoice: Invoice, path: str | Path) -> Path:
    """A printable HTML invoice. Use this one for Arabic text."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def esc(text: str) -> str:
        return html.escape(str(text)).replace("\n", "<br>")

    def party_block(title: str, party) -> str:
        lines = "".join(f"<div>{esc(line)}</div>" for line in _party_lines(party))
        return f'<div class="party"><div class="label">{esc(title)}</div>{lines}</div>'

    item_rows = "".join(
        "<tr>"
        f"<td>{esc(item.description)}</td>"
        f"<td class='num'>{item.quantity.normalize():f}{(' ' + esc(item.unit)) if item.unit else ''}</td>"
        f"<td class='num'>{esc(_money(invoice, item.unit_price))}</td>"
        f"<td class='num'>{esc(_money(invoice, item.amount))}</td>"
        "</tr>"
        for item in invoice.items
    )

    totals = [("Subtotal", invoice.subtotal)]
    if invoice.discount_amount:
        totals.append(("Discount", -invoice.discount_amount))
    if invoice.tax_rate:
        totals.append((f"Tax ({invoice.tax_rate.normalize():f}%)", invoice.tax_amount))
    totals.append(("Total", invoice.total))
    totals_rows = "".join(
        f"<tr class='{'total' if name == 'Total' else ''}'><th>{esc(name)}</th>"
        f"<td class='num'>{esc(_money(invoice, value))}</td></tr>"
        for name, value in totals
    )

    extras = ""
    if invoice.notes:
        extras += f'<h2>Notes</h2><p>{esc(invoice.notes)}</p>'
    if invoice.payment_details:
        extras += f'<h2>Payment details</h2><p>{esc(invoice.payment_details)}</p>'

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Invoice {esc(invoice.number)}</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ font-family: "Segoe UI", Arial, "Noto Sans Arabic", sans-serif; color: {INK}; margin: 0; padding: 24px; }}
  .sheet {{ max-width: 800px; margin: 0 auto; }}
  h1 {{ font-size: 28px; letter-spacing: 2px; margin: 0 0 4px; }}
  h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 1px; color: {MUTED}; margin: 24px 0 6px; }}
  .meta {{ color: {MUTED}; font-size: 13px; }}
  .parties {{ display: flex; gap: 32px; margin: 24px 0 8px; }}
  .party {{ flex: 1; font-size: 13px; line-height: 1.5; }}
  .party .label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: {MUTED}; margin-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 13px; }}
  th, td {{ text-align: left; padding: 8px 6px; border-bottom: 1px solid {LINE}; vertical-align: top; }}
  thead th {{ background: #f3f4f6; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: {MUTED}; }}
  .num {{ text-align: right; white-space: nowrap; }}
  table.totals {{ width: 300px; margin-left: auto; margin-top: 12px; }}
  table.totals th {{ text-align: left; font-weight: normal; color: {MUTED}; }}
  table.totals tr.total th, table.totals tr.total td {{ color: {INK}; font-weight: bold; border-top: 1px solid {INK}; }}
  p {{ font-size: 13px; line-height: 1.6; margin: 4px 0; }}
  @media print {{ body {{ padding: 0; }} }}
</style>
</head>
<body>
<div class="sheet">
  <h1>INVOICE</h1>
  <div class="meta">Invoice {esc(invoice.number)} &middot; Issued {invoice.issue_date.isoformat()}{f' &middot; Due {invoice.due_date.isoformat()}' if invoice.due_date else ''}</div>
  <div class="parties">
    {party_block("From", invoice.seller)}
    {party_block("Bill to", invoice.client)}
  </div>
  <table>
    <thead><tr><th>Description</th><th class="num">Qty</th><th class="num">Unit price</th><th class="num">Amount</th></tr></thead>
    <tbody>{item_rows}</tbody>
  </table>
  <table class="totals"><tbody>{totals_rows}</tbody></table>
  {extras}
</div>
</body>
</html>
"""
    path.write_text(document, encoding="utf-8")
    return path
