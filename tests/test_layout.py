import math

from invoice_automation.layout import (clean_text, ean_is_valid, find_table, latinise, normalise_barcode,
                                       parse_number)


def test_parse_number_formats():
    assert parse_number("23.60") == 23.60
    assert parse_number("-11.80") == -11.80
    assert parse_number("2,51249") == 2.51249  # comma decimal (Jumbo)
    assert parse_number("1,234.50") == 1234.50  # thousands separator
    assert parse_number("1.234,50") == 1234.50  # the same, with a decimal comma (Jumbo, Vassos)
    assert parse_number("5 774") == 5.774  # dot read as a space (Cosmos)
    assert parse_number("19 %") == 19
    assert parse_number("") is None
    assert parse_number("abc") is None


def test_clean_text_removes_checkbox_marks():
    assert clean_text("KINDER CRISPY 170GR\n:selected:") == "KINDER CRISPY 170GR"


def test_ean_check_digit():
    assert ean_is_valid("5449000000439")  # EAN-13
    assert ean_is_valid("80052357")  # EAN-8
    assert not ean_is_valid("5449000000438")  # one digit off
    assert not ean_is_valid("12345")


def test_normalise_barcode():
    assert normalise_barcode("40331423-n") == "40331423"  # Cosmos suffix
    assert normalise_barcode("52130036125 44") == "5213003612544"  # wrapped onto two lines
    assert normalise_barcode("52018251n 1623") == "52018251"  # handwritten item code next to it
    assert normalise_barcode("") == ""


def _table(rows):
    cells = [{"rowIndex": r, "columnIndex": c, "content": t, "spans": []}
             for r, row in enumerate(rows) for c, t in enumerate(row)]
    return {"rowCount": len(rows), "columnCount": len(rows[0]), "cells": cells}


def test_continuation_table_starts_with_a_line_and_summary_box_with_a_title():
    # Cosmos prints two pages on one sheet: the second half has no header and continues the lines. A summary
    # box with as many columns starts with a title row instead (Rainbow IN10012045, Nov 2026) and is not read.
    columns = {"code": r"CODE", "qty": r"QTY", "net": r"NET"}
    result = {"content": "", "pages": [{"words": []}], "tables": [
        _table([["CODE", "QTY", "NET"], ["A1", "10", "41.53"]]),
        _table([["B2", "5", "20.77"]]),
        _table([["TOTAL ITEMS: 3", "", ""], ["0 - 30", "62.18", "11.82"]]),
    ]}
    assert [row["code"].text for row in find_table(result, columns, "net")] == ["A1", "B2"]


def test_headers_are_compared_without_accents():
    # Cosmos 72100058914 (Dec 2026): 'ΠΡΟΙΟΝ' read with dots on the iota left every line without a name.
    assert latinise("ΠΡΟΪΟΝ") == latinise("ΠΡΟΙΟΝ")
    assert latinise("Τιμή") == "TIMH"


LOOSE_COLUMNS = {"barcode": r"BARCODE", "product": r"POION", "qty": r"^ΠOΣ", "price": r"TIMH", "total": r"ΣYNOΛO"}


def _cut_off_page(loose, tilt=1.4):
    """A page tilted by `tilt` degrees whose table holds only the barcode and the product; `loose` words
    (text, x, y on the straight page, paragraph) stand outside it, as on Cosmos 72100058915 (Dec 2026)."""
    slope = math.tan(math.radians(tilt))

    def box(x0, y0, x1, y1):
        return [v for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)) for v in (x, y + slope * x)]

    words, paragraphs, offset = [], {}, 0

    def word(text, x, y):
        nonlocal offset
        words.append({"content": text, "confidence": 0.99, "polygon": box(x, y - 0.05, x + 0.2, y + 0.05),
                      "span": {"offset": offset, "length": len(text)}})
        offset += len(text) + 1
        return words[-1]["span"]

    cells = []
    for r, row in enumerate([["BARCODE", "ΠΡΟΙΟΝ"], ["80052357", "TEST ITEM"], ["96385074", "OTHER ITEM"]]):
        for c, text in enumerate(row):
            x, y = 1.0 + c, 2.0 + 0.3 * r
            cells.append({"rowIndex": r, "columnIndex": c, "content": text, "spans": [word(text, x + 0.1, y + 0.15)],
                          "boundingRegions": [{"pageNumber": 1, "polygon": box(x, y, x + 1, y + 0.3)}]})
    for text, x, y, paragraph in loose:
        paragraphs.setdefault(paragraph, []).append(word(text, x, y))
    return {"content": "", "pages": [{"words": words, "angle": tilt}],
            "tables": [{"rowCount": 3, "columnCount": 2, "cells": cells}],
            "paragraphs": [{"spans": spans} for spans in paragraphs.values()]}


HEADERS = [("ΠΟΣ.", 5.0, 2.15, "h1"), ("ΤΙΜΗ", 6.0, 2.08, "h2"), ("MON", 6.0, 2.32, "h2"), ("ΣΥΝΟΛΟ", 7.0, 2.15, "h3")]
LINES = [("10", 5.05, 2.45, "a"), ("0.500", 5.95, 2.45, "b"), ("5.95", 7.05, 2.45, "c"),
         ("20", 5.05, 2.75, "d"), ("1.500", 5.95, 2.75, "e"), ("35.70", 7.05, 2.75, "f")]


def test_columns_left_outside_a_tilted_table_are_read():
    below = [("ΣΥΝΟΛΟ", 6.5, 3.3, "g"), ("99.99", 7.05, 3.3, "i")]  # the totals under the lines are not a line
    rows = find_table(_cut_off_page(HEADERS + LINES + below), LOOSE_COLUMNS, "barcode")
    # 'MON' is the second line of the price header and reaches into the first item's row: not part of the price.
    assert [[row[k].text for k in ("barcode", "qty", "price", "total")] for row in rows] == [
        ["80052357", "10", "0.500", "5.95"], ["96385074", "20", "1.500", "35.70"]]
    assert rows[0]["_row"].box[2] > 7.0  # the line's picture shows the numbers too


def test_loose_words_without_their_header_are_not_read():
    rows = find_table(_cut_off_page(LINES), LOOSE_COLUMNS, "barcode")
    assert all(row[k].text == "" for row in rows for k in ("qty", "price", "total"))
