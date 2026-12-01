"""Items follow the supplier we last bought them from (D-036). Made-up data only."""

import csv
from datetime import date

import openpyxl
import pytest

from invoice_automation import pipeline, supplier_changes
from invoice_automation.catalogue import Catalogue, Item
from invoice_automation.matching import Match
from invoice_automation.model import Invoice, InvoiceLine
from invoice_automation.pipeline import Entry, Evaluation
from invoice_automation.supplier_items import SupplierItem, SupplierItems

NEW, OLD = "New Supplier LTD", "Old Supplier LTD"
CODES = {NEW: "10000099", OLD: "10000098"}


@pytest.fixture
def shop(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name, value in (("READY_DIR", tmp_path / "ready"), ("TO_UPLOAD", tmp_path / "to_upload.json"),
                        ("PROCESSED", tmp_path / "processed.csv"), ("PRICE_CHANGES", tmp_path / "prices.csv"),
                        ("NEW_ITEMS", tmp_path / "new_items.csv")):
        monkeypatch.setattr(pipeline, name, value)
    monkeypatch.setattr(supplier_changes, "CHANGES", tmp_path / "supplier_changes.csv")
    return tmp_path


def _chips():
    return Item("233", "CHIPS SALTED 90G", "5200000000011", 5, 1.05, 2.00, OLD, "CRISPCO", "Chips", True)


def _invoice(shop, catalogue, table=None, day=date(2026, 12, 1), supplier=NEW):
    line = InvoiceLine("1", "CHIPS SALTED 90G", "5200000000011", 10, 10.0, 5)  # 1.00 a bag
    inv = Invoice(supplier, "New", "INV9", day, [line], 10.5, 10.5, shop / "x.pdf", [0])
    (shop / "x.pdf").write_bytes(b"scan")
    ev = Evaluation(Entry("x.pdf", [0], ""), invoice=inv, outcome="ready", lines=[(line, Match("233", 1, "barcode"))])
    ctx = pipeline.Context(catalogue, table or SupplierItems([], shop / "t.xlsx"), {})
    return ev, ctx


def _bought(supplier, invoice, code="233"):
    return SupplierItem(supplier, "barcode", "5200000000011", "CHIPS", code, 1, "trusted", "barcode", 1.0, invoice,
                        None, "2026-12-01")


def _processed(shop, rows):
    with (shop / "processed.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["supplier", "invoice", "scan", "file", "processed"])
        w.writeheader()
        w.writerows({"supplier": s, "invoice": i, "scan": "", "file": f"X {i} {d}.xlsx", "processed": "2026-12-01T10:00:00"}
                    for s, i, d in rows)


def test_an_item_we_now_buy_from_another_supplier_moves_in_its_own_modify_file(shop):
    catalogue = Catalogue({"233": _chips()}, {"Chips": "7"}, CODES)
    ev, ctx = _invoice(shop, catalogue)
    result = pipeline.finalize(ev, ctx)

    assert result.supplier_moves == [f"233 CHIPS SALTED 90G: {OLD} -> {NEW}"]
    # Only the numbers Modify would zero, and the supplier: name, barcode, category, brand stay empty (kept).
    row = [c.value for c in openpyxl.load_workbook(result.modify_file).active[2]]
    assert row == ["Item", 233, 233, None, None, 0, "PCS", 1.0, None, 0, None, 2.0, None, None, None, None,
                   CODES[NEW], NEW, None, None]
    # The invoice Excel itself is as before: PowerSoft's details for an existing item.
    ws = openpyxl.load_workbook(result.output_file).active
    assert (ws["Q2"].value, ws["R2"].value) == (CODES[OLD], OLD)
    waiting = {w["file"]: w for w in pipeline.waiting_uploads()}
    assert waiting[result.modify_file.name]["modify"] == result.supplier_moves
    assert waiting[result.output_file.name]["modify"] == []
    assert [r["code"] for r in supplier_changes.load()] == ["233"]
    assert catalogue.items["233"].supplier == NEW  # the next invoice in this run sees it


def test_an_older_invoice_does_not_move_an_item_back(shop):
    _processed(shop, [(OLD, "OLD7", "2026-11-25")])
    table = SupplierItems([_bought(OLD, "OLD7")], shop / "t.xlsx")
    ev, ctx = _invoice(shop, Catalogue({"233": _chips()}, {}, CODES), table, day=date(2026, 11, 20))
    result = pipeline.finalize(ev, ctx)
    assert result.supplier_moves == [] and result.modify_file is None
    assert not list((shop / "ready").glob("*MODIFY*"))


def test_a_newer_invoice_wins(shop):
    _processed(shop, [(OLD, "OLD7", "2026-11-25")])
    table = SupplierItems([_bought(OLD, "OLD7")], shop / "t.xlsx")
    ev, ctx = _invoice(shop, Catalogue({"233": _chips()}, {}, CODES), table, day=date(2026, 11, 26))
    assert len(pipeline.finalize(ev, ctx).supplier_moves) == 1


def test_no_move_without_a_supplier_code(shop):
    ev, ctx = _invoice(shop, Catalogue({"233": _chips()}, {}, {OLD: "10000098"}))
    assert pipeline.finalize(ev, ctx).supplier_moves == []


def test_a_move_sent_is_not_sent_again_until_an_export_says_otherwise():
    chips = _chips()
    catalogue = Catalogue({"233": chips}, {}, CODES)
    catalogue.export_name = "items_export_2026-12-01.csv"
    sent = {"code": "233", "supplier": NEW, "invoice_date": "2026-12-01", "file": "f.xlsx", "made": "2026-12-01"}

    # Waiting to be uploaded, or the export is from the same day: counts as done.
    assert supplier_changes.apply(catalogue, [sent], {"f.xlsx"}) == [sent] and chips.supplier == NEW
    chips.supplier = OLD
    assert supplier_changes.apply(catalogue, [sent], set()) == [sent] and chips.supplier == NEW

    # Uploaded, and a later export still shows the old supplier (Modify not ticked): sent again.
    chips.supplier = OLD
    catalogue.export_name = "items_export_2026-12-05.csv"
    assert supplier_changes.apply(catalogue, [sent], set()) == [] and chips.supplier == OLD

    # The export shows the move: nothing left to remember.
    chips.supplier = NEW
    assert supplier_changes.apply(catalogue, [sent], set()) == []


def test_a_finalize_that_fails_takes_the_modify_file_back(shop, monkeypatch):
    ev, ctx = _invoice(shop, Catalogue({"233": _chips()}, {}, CODES))

    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr(pipeline, "_record_processed", fail)
    with pytest.raises(OSError):
        pipeline.finalize(ev, ctx)
    assert list((shop / "ready").glob("*.xlsx")) == [] and pipeline.waiting_uploads() == []
    assert supplier_changes.load() == []  # never sent, so the next try sends it
