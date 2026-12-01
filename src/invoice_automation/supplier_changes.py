"""Each item's supplier in PowerSoft follows who we last bought it from (D-036).

The manager orders from a supplier with PowerSoft's sales report filtered on the item's supplier, so an
item bought from Athenites must say Athenites. When an invoice is finished, every existing item on it
whose PowerSoft supplier is another one moves to the invoice's supplier, unless a newer invoice from
that other supplier already has it ("latest wins", by the invoice's own date, so an old invoice scanned
late can't move an item back).

The moves go in a small file of their own, '<invoice> - supplier changes - MODIFY.xlsx', for the
Items import with Modify ticked. Tested in PowerSoft on 2026-12-01: an empty text cell (name, barcode,
category, brand) is kept, an empty number (cost, retail price) becomes 0 and an empty unit goes blank.
So a row carries the code, PCS, this invoice's cost (what Generate invoice sets anyway), the export's
retail price and the new supplier, and nothing else: only the retail price can be out of date, and only
if it was changed by hand since the last export.

What was sent is remembered (data/state/supplier_changes.csv), so the next invoice doesn't send it
again while the export still shows the old supplier. Once an export shows the move, the line is
dropped. If an export made after the file was marked as uploaded still doesn't show it (Modify not
ticked), it is dropped too, and the next invoice sends the move again.
"""

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .catalogue import Catalogue
from .files import save_atomic
from .supplier_items import SupplierItems

CHANGES = Path("data/state/supplier_changes.csv")
FIELDS = ["code", "supplier", "invoice_date", "file", "made"]


@dataclass
class Move:
    code: str
    description: str
    old: str  # the supplier PowerSoft has
    new: str  # the invoice's supplier

    def __str__(self) -> str:
        return f"{self.code} {self.description}: {self.old} -> {self.new}"


def load() -> list[dict]:
    if not CHANGES.exists():
        return []
    with CHANGES.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(rows: list[dict]) -> None:
    def write(tmp: Path) -> None:
        with tmp.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)

    if rows or CHANGES.exists():
        save_atomic(CHANGES, write)


def apply(catalogue: Catalogue, rows: list[dict], waiting: set[str]) -> list[dict]:
    """Treat moves sent but not yet in an export as done: the item takes its new supplier. Returns the
    rows still needed (the ones the export doesn't show yet)."""
    export_day = _export_day(catalogue.export_name)
    kept = []
    for r in rows:
        item = catalogue.items.get(r["code"])
        if item is None or item.supplier == r["supplier"]:
            continue  # gone, or the export shows it: done
        if r["file"] not in waiting and export_day > r["made"]:
            continue  # uploaded, yet a later export doesn't show it: send it again
        item.supplier = r["supplier"]
        kept.append(r)
    return kept


def find_moves(items, supplier: str, invoice_day: str, catalogue: Catalogue, table: SupplierItems,
               dates: dict[tuple[str, str], str], memory: list[dict]) -> list[Move]:
    """The existing items on this invoice that move to its supplier (latest wins)."""
    if supplier not in catalogue.supplier_codes:
        return []  # no code to write; a new item from it is already flagged red
    moves = []
    for item in items:
        if item.local or item.supplier == supplier:
            continue
        if invoice_day <= last_bought(item.code, item.supplier, table, dates, memory):
            continue  # the other supplier's invoice is as new or newer
        moves.append(Move(item.code, item.description, item.supplier, supplier))
    return moves


def last_bought(code: str, supplier: str, table: SupplierItems, dates: dict[tuple[str, str], str],
                memory: list[dict]) -> str:
    """The date of the newest invoice from `supplier` with this item on it, or ""."""
    days = [dates.get((r.supplier, r.last_invoice), str(r.last_seen)[:10]) for r in table.rows
            if r.item_code == code and r.supplier == supplier and r.last_invoice]
    days += [r["invoice_date"] for r in memory if r["code"] == code and r["supplier"] == supplier]
    return max(days, default="")


def remember(memory: list[dict], moves: list[Move], invoice_day: str, file: str) -> list[dict]:
    """One line per item: a newer move replaces the one before."""
    codes = {m.code for m in moves}
    today = str(date.today())
    return [r for r in memory if r["code"] not in codes] + [
        {"code": m.code, "supplier": m.new, "invoice_date": invoice_day, "file": file, "made": today}
        for m in moves]


def _export_day(export_name: str) -> str:
    m = re.search(r"(\d{4}-\d{2}-\d{2})", export_name)
    return m.group(1) if m else ""
