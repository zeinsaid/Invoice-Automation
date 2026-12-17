"""Shared parsing for suppliers whose invoices are one printed table of lines (D-005, D-021).

A supplier module describes its invoice and turns one table row into an InvoiceLine:

    SUPPLIER, SHORT_NAME   PowerSoft supplier name, short name for file names
    MARKERS                text that identifies the supplier's pages (upper case)
    COLUMNS, REQUIRED      header patterns for the line table (see layout.find_table)
    EDITABLE               {field: label} for the printed numbers staff may correct (D-022)
    NUMBER, DATE, TOTAL    regex patterns (first group) for invoice number, date, printed total
    row_to_line(row)       one table row -> InvoiceLine, or None if it isn't an item row
    adjust(invoice, text)  optional: invoice-wide changes, e.g. a discount on the whole invoice
    VAT_PER_LINE           optional: True if the supplier rounds the VAT of each line (Hell), not of each rate
    continuation_rows(result)  optional: rows of a later page whose table has no header row
    join_rows(rows)        optional: table rows -> one row per product, if the scanner splits them (Vapes2)
    continues_invoice(text)  optional: is this unnamed page a later page of their invoice? Asked only right
                           after one of their pages (Vapes2)
    OVERLAPPING_PAGES      optional: True if a long till roll is scanned in pieces that may overlap (Cassandra)

This module does the rest the same way for everyone: find the table, apply staff corrections,
number the lines, find the header fields and the total.
"""

import re
from dataclasses import replace
from datetime import date

from ..layout import Cell, ean_is_valid, find_table, parse_number, without_handwriting
from ..model import RED, UNREADABLE, YELLOW, ZEIN, Flag, Invoice, InvoiceLine

MIN_CONFIDENCE = 0.9  # below this, a number no check covers is flagged yellow (D-021)


def parse(profile, result: dict, source, page_index: int, corrections: dict | None = None) -> Invoice:
    """`corrections` maps a table row index to {field: text} typed by staff from the paper (D-022)."""
    corrections = corrections or {}
    result = without_handwriting(result)  # notes written on the paper are never part of a line (D-027)
    text = result.get("content", "")
    lines = []
    rows = find_table(result, profile.COLUMNS, profile.REQUIRED)
    if not rows and hasattr(profile, "continuation_rows"):
        rows = profile.continuation_rows(result)  # a later page whose table has no header (D-004)
    if hasattr(profile, "join_rows"):
        rows = profile.join_rows(rows)
    for row_index, row in enumerate(rows):
        fixed = corrections.get(str(row_index))
        if fixed:
            row = dict(row)
            for name, value in fixed.items():
                row[name] = replace(row[name], text=value, confidence=1.0)
        line = profile.row_to_line(row)
        if line is None:
            continue  # not an item row (e.g. handwriting caught in the table)
        if fixed:
            # Staff typed these numbers from the paper. If they still don't add up, the supplier
            # printed it that way; don't ask again.
            line.flags = [f for f in line.flags if f.kind != UNREADABLE]
        if line.quantity < 0:
            # Invoices never print a negative quantity (returns come on their own slip, with positive
            # numbers, and are not uploaded), so it is a misread. If staff confirm it, Zein looks.
            line.flags.append(Flag(RED, "quantity", "The quantity on the paper is negative. Zein needs to look at it.",
                                   ZEIN) if fixed else negative_flag())
        line.line_no = str(len(lines) + 1)  # by position: printed line numbers get pen-damaged
        line.page = page_index
        line.row_index = row_index
        line.box = row["_row"].box
        line.header_box = row["_header"].box
        line.angle = result["pages"][0].get("angle", 0.0) or 0.0
        line.fields = {name: row[name].text for name in profile.EDITABLE}
        lines.append(line)

    page = result["pages"][0]
    invoice = Invoice(
        supplier=profile.SUPPLIER,
        short_name=profile.SHORT_NAME,
        number=_first(profile.NUMBER, text),
        date=_date(_first(profile.DATE, text)),
        lines=lines,
        printed_total=parse_number(_first(profile.TOTAL, text) or ""),
        computed_total=0.0,
        source=source,
        pages=[page_index],
        page_angle=page.get("angle", 0.0) or 0.0,
        vat_per_line=getattr(profile, "VAT_PER_LINE", False),
        overlapping_pages=getattr(profile, "OVERLAPPING_PAGES", False),
    )
    adjust = getattr(profile, "adjust", None)
    if adjust:
        adjust(invoice, text)
    invoice.computed_total = computed_total(invoice.lines, invoice.vat_per_line)
    return invoice


def combine(pages: list[Invoice]) -> Invoice:
    """Several pages of one invoice (D-004): lines in order, header from the first page that has
    it, the total from the last page that prints one."""
    first = pages[0]
    if first.overlapping_pages:
        _drop_overlap(pages)
    _join_page_breaks(pages)
    lines = [line for p in pages for line in p.lines]
    header = None
    for i, line in enumerate(lines, 1):
        line.line_no = str(i)
        if line.header_box:
            header = (line.header_box, line.page)
        elif header:  # a page without a header row shows the last one seen, so staff see column names
            line.header_box, line.header_page = header
    invoice = Invoice(
        supplier=first.supplier, short_name=first.short_name,
        number=next((p.number for p in pages if p.number), None),
        date=next((p.date for p in pages if p.date), None),
        lines=lines,
        printed_total=next((p.printed_total for p in reversed(pages) if p.printed_total is not None), None),
        computed_total=computed_total(lines, first.vat_per_line),
        source=first.source, pages=[i for p in pages for i in p.pages],
        flags=[f for p in pages for f in p.flags], page_angle=first.page_angle, discount=first.discount,
        vat_per_line=first.vat_per_line, overlapping_pages=first.overlapping_pages,
    )
    if not lines:
        invoice.flags.append(Flag(RED, "row", "No item lines could be read.", ZEIN))
    return invoice


def _join_page_breaks(pages: list[Invoice]) -> None:
    """A line cut by a page break (D-038): the model and the numbers end one page, the rest of the name and the
    barcode start the next. The second half is added to the first. If the line before already has a barcode,
    the halves don't belong together: the second one stays, and staff are asked about it."""
    for before, page in zip(pages, pages[1:]):
        if not (before.lines and page.lines and page.lines[0].continues) or before.lines[-1].barcode:
            continue
        first, rest = before.lines[-1], page.lines.pop(0)
        first.description = f"{first.description} {rest.description}".strip()
        first.barcode = rest.barcode
        first.flags += [f for f in rest.flags if f.kind != UNREADABLE]  # its numbers are on the first half


def _drop_overlap(pages: list[Invoice]) -> None:
    """A long till roll scanned in pieces (D-004 amendment 2026-11-09): the top of a page may repeat the last
    lines of the page before. Those repeats are dropped. A line only counts as a repeat if its product
    and all its numbers are the same; the total check is still the safety net."""
    def same(a: InvoiceLine, b: InvoiceLine) -> bool:
        return (a.fingerprint, a.quantity, a.amount_excl_vat) == (b.fingerprint, b.quantity, b.amount_excl_vat)

    before: list[InvoiceLine] = []
    for page in pages:
        overlap = next((n for n in range(min(len(before), len(page.lines)), 0, -1)
                        if all(same(a, b) for a, b in zip(before[-n:], page.lines[:n]))), 0)
        page.lines = page.lines[overlap:]
        before = page.lines or before


def computed_total(lines: list[InvoiceLine], vat_per_line: bool = False) -> float:
    """Total incl. VAT the way invoices compute it: VAT on the sum per rate, rounded once; or, for a
    supplier that rounds each line's VAT (Hell), every line's VAT rounded on its own."""
    if vat_per_line:
        return round(sum(line.amount_excl_vat + round(line.amount_excl_vat * line.vat_rate / 100 + 1e-9, 2)
                         for line in lines), 2)
    by_rate: dict[int, float] = {}
    for line in lines:
        by_rate[line.vat_rate] = by_rate.get(line.vat_rate, 0.0) + line.amount_excl_vat
    return round(sum(round(net * (1 + rate / 100), 2) for rate, net in by_rate.items()), 2)


# --- Helpers for row_to_line ---------------------------------------------------------------------

def confidence_flags(cells: dict[str, Cell]) -> list[Flag]:
    """Yellow for every hard-to-read cell. `cells` maps output column ('quantity', 'cost', 'item') to a cell.

    Only used for numbers the arithmetic check can't vouch for: if quantity x price = line amount,
    those three were read correctly whatever their confidence (D-021 amendment). Barcodes are
    vouched for by their check digit, and names go through matching.
    """
    flags = []
    for column, cell in cells.items():
        if cell.text and cell.confidence is not None and cell.confidence < MIN_CONFIDENCE:
            flags.append(Flag(YELLOW, column, f"'{cell.text}' was hard to read.", UNREADABLE))
    return flags


def arithmetic_flag(description: str, computed: float, printed: float) -> Flag | None:
    """D-010 amendment: quantity x price (+ discounts, VAT) should give the printed line amount.
    Allows 2 cents plus 0.1% for printed rounding."""
    if abs(computed - printed) <= 0.02 + 0.001 * abs(printed):
        return None
    return Flag(YELLOW, "quantity", f"{description} gives {computed:.2f}, but the line says {printed:.2f}. "
                                    "Something was misread.", UNREADABLE)


def negative_flag() -> Flag:
    return Flag(RED, "quantity", "The quantity was read as negative, which can't be right.", UNREADABLE)


def unreadable_flag(what: str) -> Flag:
    return Flag(RED, "quantity", f"{what} could not be read.", UNREADABLE)


def barcode_flag(barcode: str) -> Flag | None:
    """A barcode with a wrong check digit is just not used for matching (matching falls back to the name)."""
    if barcode and not ean_is_valid(barcode):
        return Flag(YELLOW, "item", f"Barcode {barcode} looks misread (check digit wrong).")
    return None


def spread_discount(invoice: Invoice, discount_excl_vat: float) -> None:
    """An invoice-wide discount (D-009) is shared over every line in proportion to its value,
    so each item's cost per piece includes its share."""
    net = sum(line.amount_excl_vat for line in invoice.lines)
    if discount_excl_vat and net:
        factor = 1 - discount_excl_vat / net
        for line in invoice.lines:
            line.amount_excl_vat *= factor
            if line.list_price_excl_vat is not None:
                line.list_price_excl_vat *= factor


def case_size(description: str) -> int | None:
    """Pieces in one case, from the description: '330 CAN 4X6 COCA COLA' -> 24, '500 CAN X24 MONSTER' -> 24,
    '1.5 PET X6 SPRITE' -> 6, 'HELL CLASSIC 250ML X 24' -> 24 (a '×' sign counts as X)."""
    found = _case_size_match(description)
    return found[0] if found else None


def without_case_size(description: str) -> str:
    """The name of ONE piece, for the new-item form: the case size taken out of the invoice's wording
    ('HELL CLASSIC 250ML X 24' -> 'HELL CLASSIC 250ML'). A name ending in ' xN' is a pack in PowerSoft (D-005)."""
    found = _case_size_match(description)
    if not found:
        return description.strip()
    start, end = found[1]
    return " ".join((description[:start] + " " + description[end:]).split()).strip(" -/,")


def _case_size_match(description: str) -> tuple[int, tuple[int, int]] | None:
    """(pieces, where the wording is) for '4X6' (= 24) or 'X 24' / 'X24' / '\u00d7 24' (= 24)."""
    m = re.search(r"\b(\d+)[X\u00d7](\d+)\b", description, flags=re.IGNORECASE)  # no space: '500 X24' is not 500 x 24
    if m:
        return int(m.group(1)) * int(m.group(2)), m.span()
    m = re.search(r"(?<![\w.])[X\u00d7]\s*(\d+)\b", description, flags=re.IGNORECASE)
    return (int(m.group(1)), m.span()) if m else None


def split_code_and_barcode(text: str) -> tuple[str, str, str]:
    """'1003/ 5290750000152' or '6970925916646 LEMON & LIME 1' -> (code, barcode, rest of the text).

    The barcode is the first group of 8, 12 or 13 digits with a valid check digit."""
    for m in re.finditer(r"\d{8,14}", text):
        if ean_is_valid(m.group()):
            before, after = text[:m.start()].strip(" /-"), text[m.end():].strip(" /-")
            return before, m.group(), after
    return "", "", text.strip()


def vat_from_percent(cell: Cell) -> tuple[int, Flag | None]:
    rate = parse_number(cell.text)
    if rate is None or round(rate) not in (0, 3, 5, 9, 19):
        return 0, Flag(RED, "row", f"VAT rate '{cell.text}' could not be read.", ZEIN)
    return int(round(rate)), None


def _first(patterns, text: str) -> str | None:
    for pattern in patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def _date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        day, month, year = (int(x) for x in re.split(r"[/.\-]", s))
        if day > 31:  # '2026-10-26': year first
            day, year = year, day
        return date(year + 2000 if year < 100 else year, month, day)
    except ValueError:
        return None
