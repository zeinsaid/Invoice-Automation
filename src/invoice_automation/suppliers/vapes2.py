"""D.A. Ewsale Trading profile, 'Vapes2' (Crystal, Geekbar, Spark, SKE). New supplier, December 2026 (D-038);
first itemized invoice #0000092.

Columns: Product or Service | Price | Quantity | Line Total
- A product is printed on two lines: the model ('Geekbar'), then its option and barcode ('Flavour: 24
  Strawberry Ice - 6979193576637', 'Colour: Lunar Silver - ...'). The scanner makes one table row of them, or
  two, with the numbers on either one; join_rows puts each product back together.
- A page break can fall between the two lines: the model and the numbers end page 1, the option and the barcode
  start page 2. That half line is marked `continues`, and base.combine adds it to the line before.
- Page 2 doesn't name the supplier, so it only counts as theirs right after one of their pages (continues_invoice).
- Quantity is in single pieces, the price is per piece before VAT, and the barcode is the piece's own.
- VAT is printed once, on the last page ('Vat (19%)'). Everything they sell is 19%; another rate would fail the
  total check.
"""

import re
import sys
from dataclasses import replace

from ..layout import Cell, normalise_barcode, parse_number
from ..model import InvoiceLine
from . import base

SUPPLIER = "D.A. Ewsale Trading"  # as spelled in PowerSoft (supplier 10000028)
SHORT_NAME = "VAPES2"
MARKERS = ("EWSALE",)
VAT_RATE = 19

COLUMNS = {
    "product": r"^PRODUCT",
    "price": r"^PRICE",
    "qty": r"QUANTITY",
    "total": r"TOTAL",
}
REQUIRED = "qty"
EDITABLE = {"price": "Price", "qty": "Quantity", "total": "Line Total"}
NUMBER = [r"INVOICE\s*#\s*(\d+)"]
DATE = [r"ISSUE DATE\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})"]
TOTAL = [r"INVOICE TOTAL\s*€?\s*(\d[\d,]*\.\d{2})"]

OPTION = re.compile(r"^[A-Z]+\s*[:;]", flags=re.IGNORECASE)  # 'Flavour: ...', 'Colour: ...'
SUMMARY = re.compile(r"^(SUBTOTAL|TAX BREAKDOWN|TAX TOTAL|VAT\b|INVOICE TOTAL|AMOUNT PAID|BALANCE DUE)", flags=re.IGNORECASE)
NUMBERS = ("price", "qty", "total")


def matches(page_text: str) -> bool:
    text = page_text.upper()
    return any(m in text for m in MARKERS)


def continues_invoice(page_text: str) -> bool:
    """A later page of their invoice: the same column names, or only the totals, and no invoice header."""
    text = page_text.upper()
    if "INVOICE #" in text or "ISSUE DATE" in text:
        return False  # the first page of another invoice
    return ("PRODUCT OR SERVICE" in text and "LINE TOTAL" in text) or ("INVOICE TOTAL" in text and "BALANCE DUE" in text)


def parse(result, source, page_index, corrections=None):
    return base.parse(sys.modules[__name__], result, source, page_index, corrections)


def join_rows(rows: list[dict]) -> list[dict]:
    """One row per product: a row that starts with an option ('Flavour:') belongs to the model above it. Two
    rows that both have numbers, or a product that already has its barcode, are never joined."""
    products: list[dict] = []
    for row in rows:
        text = row["product"].text
        last = products[-1] if products else None
        if (last and (not text or OPTION.match(text)) and not _split_product(last["product"].text)[1]
                and not (_has_numbers(last) and _has_numbers(row))):
            products[-1] = {name: _joined(last[name], row[name]) if name != "_header" else last[name] for name in last}
        else:
            products.append(row)
    return products


def row_to_line(row) -> InvoiceLine | None:
    text = row["product"].text
    if SUMMARY.match(text) or not (text or _has_numbers(row)):
        return None
    name, barcode = _split_product(text)
    flags = [f for f in [base.barcode_flag(barcode)] if f]
    price, qty, total = (parse_number(row[k].text) for k in NUMBERS)
    if None in (price, qty, total) or not qty:
        flags.append(base.unreadable_flag("Quantity, price or total"))
        price, qty, total = price or 0, qty or 0, total or 0
    else:
        check = base.arithmetic_flag(f"{qty:g} x {price:.2f}", qty * price, total)
        flags += [check] if check else []
    return InvoiceLine(
        line_no="", description=name, barcode=barcode, quantity=qty, amount_excl_vat=total, vat_rate=VAT_RATE,
        list_price_excl_vat=price, flags=flags, continues=bool(OPTION.match(text)) and not _has_numbers(row),
    )


def _split_product(text: str) -> tuple[str, str]:
    """'Geekbar Flavour: 35 Joker 777 - 6979193577375' -> ('Geekbar 35 Joker 777', '6979193577375')."""
    m = re.search(r"\s*[-–—]\s*(\d[\d ]{7,})$", text) or re.search(r"\s(\d{8,14})$", text)
    barcode = normalise_barcode(m.group(1)) if m else ""
    name = text[:m.start()] if m else text
    return " ".join(re.sub(r"\b[A-Za-z]+\s*[:;]\s*", "", name).split()), barcode


def _has_numbers(row) -> bool:
    return any(row[k].text for k in NUMBERS)


def _joined(a: Cell, b: Cell) -> Cell:
    """Two cells as one: both texts, the weaker confidence, a box around both (for the line's picture)."""
    confs = [c.confidence for c in (a, b) if c.confidence is not None]
    boxes = [c.box for c in (a, b) if c.box]
    box = (min(x[0] for x in boxes), min(x[1] for x in boxes),
           max(x[2] for x in boxes), max(x[3] for x in boxes)) if boxes else None
    return replace(a, text=f"{a.text} {b.text}".strip(), confidence=min(confs) if confs else None, box=box)
