"""The invoice itself: line items, totals, and validation.

All money is Decimal, never float, so 0.1 + 0.2 is 0.30 and totals match what
an accountant would get.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

CENT = Decimal("0.01")


class InvoiceError(ValueError):
    """Something in the input file is missing or wrong."""


def money(value: Any, field_name: str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        raise InvoiceError(f"{field_name} must be a number, got {value!r}") from None


def rounded(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Party:
    name: str
    address: str = ""
    email: str = ""
    phone: str = ""
    tax_id: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any], label: str) -> "Party":
        if not isinstance(data, dict):
            raise InvoiceError(f"{label} must be an object with at least a name")
        name = str(data.get("name", "")).strip()
        if not name:
            raise InvoiceError(f"{label}.name is required")
        return cls(
            name=name,
            address=str(data.get("address", "")).strip(),
            email=str(data.get("email", "")).strip(),
            phone=str(data.get("phone", "")).strip(),
            tax_id=str(data.get("tax_id", "")).strip(),
        )


@dataclass(frozen=True)
class Item:
    description: str
    quantity: Decimal
    unit_price: Decimal
    unit: str = ""

    @property
    def amount(self) -> Decimal:
        return rounded(self.quantity * self.unit_price)

    @classmethod
    def from_dict(cls, data: dict[str, Any], position: int) -> "Item":
        if not isinstance(data, dict):
            raise InvoiceError(f"items[{position}] must be an object")
        description = str(data.get("description", "")).strip()
        if not description:
            raise InvoiceError(f"items[{position}].description is required")
        quantity = money(data.get("quantity", 1), f"items[{position}].quantity")
        if quantity <= 0:
            raise InvoiceError(f"items[{position}].quantity must be more than zero")
        unit_price = money(data.get("unit_price", 0), f"items[{position}].unit_price")
        if unit_price < 0:
            raise InvoiceError(f"items[{position}].unit_price cannot be negative")
        return cls(
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            unit=str(data.get("unit", "")).strip(),
        )


@dataclass
class Invoice:
    number: str
    issue_date: date
    seller: Party
    client: Party
    items: list[Item]
    currency: str = "EGP"
    tax_rate: Decimal = Decimal("0")
    discount: Decimal = Decimal("0")
    due_date: date | None = None
    notes: str = ""
    payment_details: str = ""

    # ---- totals -------------------------------------------------------
    @property
    def subtotal(self) -> Decimal:
        return rounded(sum((item.amount for item in self.items), Decimal("0")))

    @property
    def discount_amount(self) -> Decimal:
        return rounded(self.discount)

    @property
    def taxable(self) -> Decimal:
        return rounded(max(self.subtotal - self.discount_amount, Decimal("0")))

    @property
    def tax_amount(self) -> Decimal:
        return rounded(self.taxable * self.tax_rate / Decimal("100"))

    @property
    def total(self) -> Decimal:
        return rounded(self.taxable + self.tax_amount)

    def format_money(self, value: Decimal) -> str:
        return f"{value:,.2f} {self.currency}"

    # ---- loading ------------------------------------------------------
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Invoice":
        if not isinstance(data, dict):
            raise InvoiceError("the invoice file must contain a JSON object")

        number = str(data.get("number", "")).strip()
        seller = Party.from_dict(data.get("seller"), "seller")
        client = Party.from_dict(data.get("client"), "client")

        raw_items = data.get("items")
        if not isinstance(raw_items, list) or not raw_items:
            raise InvoiceError("items must be a list with at least one item")
        items = [Item.from_dict(item, index) for index, item in enumerate(raw_items)]

        issue_date = parse_date(data.get("issue_date"), "issue_date")
        due_date = parse_date(data.get("due_date"), "due_date") if data.get("due_date") else None

        tax_rate = money(data.get("tax_rate", 0), "tax_rate")
        if not 0 <= tax_rate <= 100:
            raise InvoiceError("tax_rate must be between 0 and 100")

        discount = money(data.get("discount", 0), "discount")
        if discount < 0:
            raise InvoiceError("discount cannot be negative")

        currency = str(data.get("currency", "EGP")).strip() or "EGP"

        return cls(
            number=number,
            issue_date=issue_date,
            due_date=due_date,
            seller=seller,
            client=client,
            items=items,
            currency=currency,
            tax_rate=tax_rate,
            discount=discount,
            notes=str(data.get("notes", "")).strip(),
            payment_details=str(data.get("payment_details", "")).strip(),
        )


def parse_date(value: Any, field_name: str) -> date:
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    if not text:
        raise InvoiceError(f"{field_name} is required, as YYYY-MM-DD")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise InvoiceError(f"{field_name} must look like 2026-12-05, got {text!r}") from None
