"""The review engine (D-022): invoices in, questions out, Excel files once every question is answered.

Each scanned page sits in a queue (data/state/queue.json) with the answers given so far. To decide
what to ask next, a page is *evaluated*: read (cached DI result) -> parse with the supplier profile,
applying staff corrections -> match every line, applying staff answers -> check the total. Every
open flag becomes a question. When none is left, the invoice is *finalized*: new items get codes,
the Excel goes to output/Ready to upload/, and what was learned is saved (D-018).

Evaluation is repeated after every answer. That is cheap (nothing is sent to Azure again) and it
means one answer can settle other questions: e.g. confirming a barcode on one invoice stops the
same question on the next.
"""

import csv
import hashlib
import json
import os
import re
import shutil
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

import pymupdf

from . import supplier_changes, suppliers
from .catalogue import Catalogue, Item, name_key
from .extract import analyze_page
from .matching import COST_CHECK_RATIO, Match, far_from, known_costs, match_line, similar_names, suggest_pack, usable_barcode
from .model import MATCH, ORANGE, PACK, RED, UNREADABLE, ZEIN, Flag, Invoice, InvoiceLine
from .files import save_atomic
from .output import OutputRow, write_invoice_excel, write_supplier_changes
from .supplier_items import PROVISIONAL, TABLE_PATH, TRUSTED, SupplierItem, SupplierItems, add_legacy_barcodes

STATE_DIR = Path("data/state")
QUEUE = STATE_DIR / "queue.json"
NEW_ITEMS = STATE_DIR / "new_items.csv"  # codes issued by the tool = local additions (D-012, D-018)
PROCESSED = STATE_DIR / "processed_invoices.csv"  # duplicate-scan guard (D-018)
PRICE_CHANGES = STATE_DIR / "price_changes.csv"  # D-009
LEGACY_BARCODES_DONE = STATE_DIR / "legacy_barcodes.txt"  # the date the old lists' barcodes were taken in (D-028)
FLAG_ITEMS = Path("data/flag_items.csv")  # items that always need a look, e.g. single/pack pairs (D-005)
# Only files not yet uploaded to PowerSoft. On the shop PC, env.bat points this at "2. Excel files ready
# to upload", the folder staff see; everything else stays in 'Admin only' (D-024).
READY_DIR = Path(os.environ.get("INVOICE_READY", "output/Ready to upload"))
UPLOADED_DIR = Path("output/Uploaded")  # files staff marked as uploaded, by date
TO_UPLOAD = STATE_DIR / "to_upload.json"  # file -> its upload steps, until it is marked as uploaded
SWITCHED_ON = STATE_DIR / "switched_on.txt"  # inactive items staff said a line is: active again (D-031 amendment)
SWITCHED_OFF = ("This item is switched off in PowerSoft. If it is this item, press YES: it will be switched back "
                "on, so no new item is made.")
SCANS_DIR = Path("processed")  # scans are moved here from input/ (D-002)

TOTAL_TOLERANCE = 0.05  # euros
PRICE_CHANGE_MIN = 0.01  # euros per piece; smaller differences are rounding (PowerSoft keeps 2 decimals)
PROMOTE_WITHIN = 0.15  # a provisional match becomes trusted if its cost is within 15% of the known cost (D-018)

# Queue statuses. NEW = a whole PDF not yet split into invoices.
NEW, PENDING, ZEIN_LIST, DONE, SKIPPED, MANUAL, RESCAN = ("new", "pending", "needs_zein", "done", "skipped",
                                                          "manual", "rescan")


# --- Queue ------------------------------------------------------------------------------------

@dataclass
class Entry:
    """One invoice (one or more pages of a scan) waiting for review, with the answers given so far."""
    file: str
    pages: list[int]
    added: str
    status: str = PENDING
    answers: dict = field(default_factory=dict)
    note: str = ""  # why it is on Zein's list / to enter by hand / to rescan
    output: str = ""  # the Excel written for it
    label: str = ""  # "Athienitis 1000748334", once known
    seen: dict = field(default_factory=dict)  # line key -> fingerprint of the line it was answered about

    @property
    def key(self) -> str:
        return f"{self.file}#{self.pages[0]}"


def load_queue() -> list[Entry]:
    if not QUEUE.exists():
        return []
    return [Entry(**e) for e in json.loads(QUEUE.read_text(encoding="utf-8"))]


def save_queue(entries: list[Entry]) -> None:
    text = json.dumps([asdict(e) for e in entries], ensure_ascii=False, indent=1)
    save_atomic(QUEUE, lambda tmp: tmp.write_text(text, encoding="utf-8"))  # never a half-written queue


def enqueue(pdfs: list[Path], move: bool) -> list[Entry]:
    """Add these PDFs to the queue (split into invoices later, once read). With `move`, scans leave
    input/ first (D-002)."""
    entries = load_queue()
    known = {e.key for e in entries}
    now = datetime.now().isoformat(timespec="seconds")
    for pdf in pdfs:
        if move:
            target = SCANS_DIR / str(date.today()) / pdf.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():  # same file name scanned again today
                target = target.with_name(f"{target.stem} {datetime.now():%H%M%S}{target.suffix}")
            shutil.move(pdf, target)
            pdf = target
        with pymupdf.open(pdf) as doc:
            pages = doc.page_count
        entry = Entry(str(pdf).replace("\\", "/"), list(range(pages)), now, status=NEW)
        if entry.key not in known:
            entries.append(entry)
            known.add(entry.key)
    save_queue(entries)
    return entries


def split(entries: list[Entry]) -> list[Entry]:
    """Turn each NEW PDF into one entry per invoice (D-004).

    A page joins the invoice before it if the same supplier profile recognises it and the invoice
    numbers don't differ (a continuation page may not print the number). A page no profile
    recognises stands alone (it becomes "enter by hand"), unless the profile of the page before knows it
    as a later page of its own invoice (Vapes2's page 2 doesn't name the supplier, D-038).
    """
    out = []
    for entry in entries:
        if entry.status != NEW:
            out.append(entry)
            continue
        groups: list[tuple[object, str | None, list[int]]] = []
        for page in entry.pages:
            layout = analyze_page(Path(entry.file), page, "prebuilt-layout")
            text = layout.get("content", "")
            profile = suppliers.identify(text)
            last = groups[-1] if groups else None
            if profile is None and last and hasattr(last[0], "continues_invoice") and last[0].continues_invoice(text):
                profile = last[0]
            number = profile.parse(layout, Path(entry.file), page).number if profile else None
            if (profile and last and last[0] is profile
                    and (number is None or last[1] is None or number == last[1])):
                last[2].append(page)
                groups[-1] = (profile, last[1] or number, last[2])
            else:
                groups.append((profile, number, [page]))
        for _, _, pages in groups:
            out.append(Entry(entry.file, pages, entry.added))
    return out


# --- Questions --------------------------------------------------------------------------------

@dataclass
class Question:
    id: str  # where the answer is stored in Entry.answers
    kind: str  # pack, item, identify, not_storable, new_item, fix_line, cost, number, total, duplicate, zein
    title: str  # the big line on screen
    detail: str = ""  # a smaller line of explanation
    line: InvoiceLine | None = None
    data: dict = field(default_factory=dict)


@dataclass
class Evaluation:
    entry: Entry
    invoice: Invoice | None = None
    outcome: str = "questions"  # questions, ready, skip, manual, zein, rescan
    questions: list[Question] = field(default_factory=list)
    lines: list[tuple[InvoiceLine, Match]] = field(default_factory=list)
    note: str = ""
    labels: dict[str, str] = field(default_factory=dict)  # the supplier's printed column names (fix_line)
    answer_keys: dict[str, str] = field(default_factory=dict)  # line key -> key its item/pack answers live under
    skipped: list[InvoiceLine] = field(default_factory=list)  # not for the shop (D-025)
    cost_confirmed: list[str] = field(default_factory=list)  # far-off costs staff said are right (D-033)


@dataclass
class Context:
    catalogue: Catalogue
    table: SupplierItems
    flag_items: dict[str, str]

    @classmethod
    def load(cls) -> "Context":
        # Without the learned table the tool would quietly start again from the old supplier lists.
        # Once invoices have been processed, a missing table is an accident: stop, and restore it (D-023).
        if not TABLE_PATH.exists() and PROCESSED.exists():
            raise FileNotFoundError(f"{TABLE_PATH} is missing, but invoices were processed before. Restore it "
                                    "from the newest zip in data/backups. It is never re-created on its own.")
        catalogue = Catalogue.load()
        for item in _load_new_items():
            catalogue.add_local(item)
        for code in _load_switched_on():  # until an export shows them active (D-031 amendment)
            catalogue.switch_on(code)
        # Supplier moves sent but not yet in an export count as done (D-036).
        supplier_changes.apply(catalogue, supplier_changes.load(), set(_load_to_upload()))
        table = SupplierItems.load()
        if not LEGACY_BARCODES_DONE.exists():  # once per install (D-028)
            names = {code: item.description for code, item in catalogue.items.items()}
            if add_legacy_barcodes(table, names, set(catalogue.by_barcode)):
                table.save()
            save_atomic(LEGACY_BARCODES_DONE, lambda tmp: tmp.write_text(str(date.today()), encoding="utf-8"))
        if move_off_inactive(table, catalogue):
            table.save()
        return cls(catalogue, table, _load_flag_items())


def move_off_inactive(table: SupplierItems, catalogue: Catalogue) -> int:
    """Learned answers on an item made inactive move to the active item with its name (D-031: Coca-Cola
    17 was swapped for 5449000000439). Without one they stay, and matching skips them. Zein's report lists
    each move. Returns how many moved."""
    moved = 0
    for r in table.rows:
        twin = catalogue.active_twin(r.item_code)
        if twin:
            catalogue.warnings.append(f"Learned answer {r.supplier} | {r.key_type} {r.key} moved from inactive "
                                      f"item {r.item_code} to {twin} (same name).")
            r.item_code, moved = twin, moved + 1
    return moved


def evaluate(entry: Entry, ctx: Context) -> Evaluation:
    ev = Evaluation(entry)
    layouts = [analyze_page(Path(entry.file), page, "prebuilt-layout") for page in entry.pages]
    text = layouts[0].get("content", "")
    profile = suppliers.identify(text)
    if profile is None:
        ev.outcome = MANUAL
        ev.note = suppliers.skipped_reason(text) or "Supplier not supported yet: please enter this one by hand."
        return ev

    a = entry.answers
    pages = []
    for page, layout in zip(entry.pages, layouts):
        corrections = {k.split(":")[2]: v for k, v in a.items() if k.startswith(f"fix:{page}:")}
        pages.append(profile.parse(layout, Path(entry.file), page, corrections))
    inv = suppliers.base.combine(pages)
    if drop_moved_answers(entry, inv):
        return evaluate(entry, ctx)  # a typed-in correction belonged to another line: read the pages again
    for line in inv.lines:
        if line.amount_incl_vat is not None:  # the paper prints no VAT (D-030)
            _set_vat(line, _likely_vat(line, inv.supplier, ctx))
    inv.computed_total = suppliers.base.computed_total(inv.lines, inv.vat_per_line)
    ev.invoice = inv
    ev.labels = profile.EDITABLE
    if a.get("number"):
        inv.number = a["number"]
    entry.label = f"{inv.short_name} {inv.number or ''}".strip()

    for flag in inv.flags:
        if flag.kind == ZEIN:
            return _zein(ev, flag.message)

    # Invoice number first: the duplicate check needs it.
    if not inv.number:
        ev.questions.append(Question("number", "number", "Type the invoice number",
                                     "It is printed at the top of the invoice."))
        return ev
    previous = _previous_processing(inv)
    if previous and a.get("duplicate") != "again":
        if a.get("duplicate") == "skip":
            ev.outcome = SKIPPED
            ev.note = f"Already done on {previous['processed'][:10]}; skipped."
            return ev
        ev.questions.append(Question(
            "duplicate", "duplicate", "This invoice was already done",
            f"Done on {previous['processed'][:10]} ({previous['file']}). Do NOT upload it twice. "
            "Only make the Excel again if it was lost and never uploaded."))
        return ev

    ev.answer_keys = _answer_keys(inv.lines)
    for line in inv.lines:
        q = _line(line, inv, ev, ctx)
        if ev.outcome == "zein":
            return ev  # one line staff can't answer: the whole invoice goes to Zein
        if q and q.id not in {x.id for x in ev.questions}:
            ev.questions.append(q)

    if not ev.questions:
        _check_total(ev)
    if ev.outcome == "questions" and not ev.questions:
        ev.outcome = "ready"
    return ev


def _answer_keys(lines: list[InvoiceLine]) -> dict[str, str]:
    """Lines with the same barcode (or, without one, the same supplier code) are the same product in
    the same unit: Athenites prints a second line when an item is scanned again. They share one answer,
    so staff are asked once and a new product gets one code, not two."""
    first: dict[str, str] = {}
    keys = {}
    for line in lines:
        product = usable_barcode(line) or (f"code:{line.supplier_code}" if line.supplier_code else "")
        keys[line.key] = first.setdefault(product, line.key) if product else line.key
    return keys


def skip_id(ev: Evaluation, line: InvoiceLine) -> str:
    """Where "Not for the shop" is stored (D-025). By product, like item answers: a second line of the
    same product is left out with it."""
    return f"skip:{ev.answer_keys.get(line.key, line.key)}"


def drop_moved_answers(entry: Entry, inv: Invoice) -> bool:
    """D-032 amendment: answers are stored by a line's place on the page. If an update reads the page's
    rows differently, the line at that place may be another product: its answers are dropped, and staff
    are asked again rather than an answer landing on the wrong line. Answers given before fingerprints
    were kept (November 2026) can't be checked and stay. Returns True if a typed-in correction was dropped."""
    lines = {line.key: line for line in inv.lines}
    moved = {key for key, fingerprint in entry.seen.items()
             if key not in lines or lines[key].fingerprint != fingerprint}
    fix = False
    for answer in [a for a in entry.answers if a.partition(":")[2] in moved]:
        fix |= answer.startswith("fix:")
        del entry.answers[answer]
    for key in moved:
        del entry.seen[key]
    return fix


def _zein(ev: Evaluation, note: str) -> Evaluation:
    ev.outcome = "zein"
    ev.note = note
    ev.questions = [Question("zein", "zein", "This invoice needs Zein", note)]
    return ev


def _line(line: InvoiceLine, inv: Invoice, ev: Evaluation, ctx: Context) -> Question | None:
    """Work out one line, applying answers. Returns the next question about it, if any."""
    a = ev.entry.answers
    row = ev.answer_keys.get(line.key, line.key)  # item and pack answers; fix answers stay per line
    if a.get(skip_id(ev, line)):
        ev.skipped.append(line)  # D-025: not in the Excel and not learned, but still in the total
        return None
    for flag in line.flags:
        if flag.kind == ZEIN:
            _zein(ev, f"Line {line.line_no}: {flag.message}")
            return None
    if any(f.kind == UNREADABLE for f in line.flags):
        return Question(f"fix:{line.key}", "fix_line", "Type the numbers as printed on the paper",
                        next(f.message for f in line.flags if f.kind == UNREADABLE), line, {"labels": ev.labels})

    item_answer = a.get(f"item:{row}")
    if isinstance(item_answer, dict) and item_answer.get("switch_on"):
        ctx.catalogue.switch_on(item_answer["code"])  # staff said it is this inactive item (D-031 amendment)
    if isinstance(item_answer, dict) and item_answer.get("code") not in (None, *ctx.catalogue.items):
        item_answer = None  # the item was made inactive since (a new export): asked again
    if isinstance(item_answer, dict) and "code" in item_answer:
        m = Match(item_answer["code"], None, "staff")
        _item_vat(line, m.item_code, ctx)
        suggest_pack(m, line, inv.supplier, inv.number, ctx.catalogue, ctx.table)
    elif isinstance(item_answer, dict) and "new" in item_answer:
        # A line that already counts single pieces is never multiplied again, whatever the form said.
        m = Match(None, 1.0 if line.pieces_known else float(item_answer["new"].get("pieces") or 1), "new_item")
    else:
        m = match_line(line, inv.supplier, inv.number, ctx.catalogue, ctx.table)
        if item_answer == "yes":
            m.flags = [f for f in m.flags if f.kind != MATCH]
            m.method += "+staff"
        _item_vat(line, m.item_code, ctx)
    ev.lines.append((line, m))

    if m.method == "new_item":
        return None
    if m.item_code is None:
        old = ctx.catalogue.switched_off_match(usable_barcode(line))
        if old:  # D-031 amendment: an item we stopped selling, back again
            return Question(f"item:{row}", "item", "Is it this item?", SWITCHED_OFF, line,
                            {"code": old, "description": ctx.catalogue.inactive[old], "candidates": m.candidates,
                             "switched_off": True})
        return Question(f"item:{row}", "identify", "This item was not found",
                        "Scan or type the barcode of ONE piece, or search for it by name.", line,
                        {"candidates": m.candidates})
    item = ctx.catalogue.items[m.item_code]
    if not item.storable:  # never output: PowerSoft keeps no stock for it (D-005)
        return Question(f"item:{row}", "not_storable", "Which single item is this?",
                        f"'{item.description}' is a pack that holds no stock. Scan or type the barcode of "
                        "ONE piece, or search for it.", line, {"candidates": m.candidates})
    if any(f.kind == MATCH for f in m.flags) or (item.code in ctx.flag_items and item_answer is None):
        reason = ctx.flag_items.get(item.code) or next((f.message for f in m.flags if f.kind == MATCH), "")
        return Question(f"item:{row}", "item", "Is it this item?", reason, line,
                        {"code": item.code, "description": item.description, "candidates": m.candidates})

    pack_answer = a.get(f"pack:{row}")
    if pack_answer is not None:
        m.pack_factor = float(pack_answer)
        m.flags = [f for f in m.flags if f.kind != PACK]
        m.method += "+pack"
    else:
        pack = next((f for f in m.flags if f.kind == PACK), None)
        if pack:
            unit_price, costs = known_costs(item.code, line, inv.supplier, inv.number, ctx.catalogue, ctx.table)
            return Question(f"pack:{row}", "pack", "How many pieces in 1 unit?", pack.message, line,
                            {"suggested": pack.data.get("suggested"), "description": item.description,
                             "unit_price": unit_price, "costs": costs})
    return _cost_check(line, m, row, inv, ev, ctx)


def _cost_check(line: InvoiceLine, m: Match, row: str, inv: Invoice, ev: Evaluation, ctx: Context) -> Question | None:
    """D-033: the last check on a line, whatever way its item and pieces were found. A cost per piece far
    from every known cost (the Monster can at 0.03 instead of 0.99) is a wrong item or a wrong number of
    pieces, so staff are asked. "It is right" is remembered on this invoice, and the cost is learned."""
    pieces = line.quantity * (m.pack_factor or 1)
    if pieces <= 0 or line.amount_excl_vat <= 0:  # free goods: nothing to compare
        return None
    cost = line.amount_excl_vat / pieces
    _, costs = known_costs(m.item_code, line, inv.supplier, inv.number, ctx.catalogue, ctx.table)
    if not far_from(cost, costs, COST_CHECK_RATIO):
        return None
    usual = costs[-1]  # PowerSoft's when there is one
    if ev.entry.answers.get(f"cost:{row}") == "ok":
        ev.cost_confirmed.append(f"Line {line.line_no} '{line.description}': cost {cost:.3f} per piece confirmed "
                                 f"(usually {usual:.2f})")
        return None
    item = ctx.catalogue.items[m.item_code]
    return Question(f"cost:{row}", "cost", "Is this cost right?",
                    f"One piece would cost {cost:.2f}, but we usually pay about {usual:.2f}.", line,
                    {"row": row, "code": item.code, "description": item.description, "pieces": pieces, "cost": cost,
                     "usual": usual, "pieces_known": line.pieces_known, "candidates": m.candidates})


def _check_total(ev: Evaluation) -> None:
    """D-010 and its amendments: the lines must add up to the total on the paper. A discount the paper
    doesn't print (D-030) is on the lines, not on the paper's total, so the lines are compared before it."""
    inv = ev.invoice
    typed = ev.entry.answers.get("total")
    total = typed if typed is not None else inv.printed_total
    lines_total = round(inv.computed_total / (1 - inv.discount), 2)
    # Staff who know about the discount may type what was paid instead: that is right too.
    if total is not None and min(abs(total - lines_total), abs(total - inv.computed_total)) <= TOTAL_TOLERANCE:
        return
    if typed is None:
        ev.questions.append(Question(
            "total", "total", "Type the total to pay, from the paper",
            "The total with VAT, at the bottom of the LAST page." if inv.printed_total is None else
            f"The tool read {inv.printed_total:.2f}, but the lines add up to {lines_total:.2f}.",
            data={"computed": lines_total}))
        return
    ev.outcome = RESCAN
    ev.note = (f"The lines add up to {lines_total:.2f} but the paper says {typed:.2f}. A page may be "
               "missing: scan ALL pages of this invoice into one PDF and run again.")


# --- An invoice that prints no VAT (D-030) -------------------------------------------------------------

def _set_vat(line: InvoiceLine, rate: int) -> None:
    line.vat_rate = rate
    line.amount_excl_vat = line.amount_incl_vat / (1 + rate / 100)
    line.list_price_excl_vat = line.amount_excl_vat / line.quantity if line.quantity else None


def _item_vat(line: InvoiceLine, code: str | None, ctx: Context) -> None:
    """Once the item is known, the line takes its VAT rate from PowerSoft."""
    if line.amount_incl_vat is not None and code in ctx.catalogue.items:
        _set_vat(line, ctx.catalogue.items[code].vat)


def _likely_vat(line: InvoiceLine, supplier: str, ctx: Context) -> int:
    """The rate before matching, so the pack-size check compares costs before VAT: the item with this
    barcode, or learned for it, or the most similar name. A new item keeps it; its row is red anyway."""
    barcode = usable_barcode(line)
    learned = ctx.table.get(supplier, "barcode", barcode) if barcode else None
    codes = [learned.item_code] if learned else list(ctx.catalogue.by_barcode.get(barcode, []) if barcode else [])
    codes += [c for c, _, _ in similar_names(line.description, supplier, ctx.catalogue, ctx.table, limit=1)]
    return next((ctx.catalogue.items[c].vat for c in codes if c in ctx.catalogue.items), 19)


# --- Finalize ---------------------------------------------------------------------------------

@dataclass
class Result:
    invoice: Invoice
    rows: list[OutputRow]
    output_file: Path
    price_changes: list[tuple[str, str, float, float]] = field(default_factory=list)
    confirmed: list[str] = field(default_factory=list)  # what staff answered, for Zein's report
    skipped: list[str] = field(default_factory=list)  # lines left out as not for the shop (D-025)
    switch_on: list[str] = field(default_factory=list)  # "205 REESES ...": switch back on in PowerSoft first
    supplier_moves: list[str] = field(default_factory=list)  # "233 LAYS ...: Corina -> Athenites" (D-036)
    modify_file: Path | None = None  # the Modify file for those moves

    @property
    def new_items(self) -> int:
        return sum(1 for row in self.rows if any(f.column == "new" for f in row.flags))

    @property
    def items_import(self) -> str:
        """Why this file must also go through PowerSoft's Items import (before the Purchase order), or "".
        Only new items: the Purchase order upload itself updates an item's cost (D-008 amendment)."""
        return f"{self.new_items} new item{'s' if self.new_items > 1 else ''}" if self.new_items else ""


def finalize(ev: Evaluation, ctx: Context) -> Result:
    """Write the Excel and save what was learned. If it stops half-way (an error, D-032), the Excel is
    taken back out of 'Ready to upload', so staff can't upload an invoice that is on Zein's list. What
    was already saved is safe to save again: the learned rows and price changes are replaced, a new
    item keeps the code it was given, and the invoice only counts as done once everything is saved."""
    inv = ev.invoice
    name = f"{inv.short_name} {inv.number}" + (f" {inv.date:%Y-%m-%d}" if inv.date else "")
    output_file = READY_DIR / f"{name}.xlsx"
    modify_file = READY_DIR / f"{name} - supplier changes - MODIFY.xlsx"
    # All or nothing: if a file is open in Excel, stop before any code is issued or anything is written.
    _check_writable([output_file, modify_file, ctx.table.path, NEW_ITEMS, PROCESSED, PRICE_CHANGES,
                     supplier_changes.CHANGES])
    try:
        return _finalize(ev, ctx, output_file, modify_file)
    except Exception:
        _take_back(output_file, modify_file)
        raise


def _take_back(output_file: Path, modify_file: Path) -> None:
    try:
        waiting = _load_to_upload()
        for f in (output_file, modify_file):
            f.unlink(missing_ok=True)
            waiting.pop(f.name, None)
        _save_to_upload(waiting)
        memory = supplier_changes.load()  # a move whose file was taken back was never sent
        if any(r["file"] == modify_file.name for r in memory):
            supplier_changes.save([r for r in memory if r["file"] != modify_file.name])
    except Exception:  # noqa: BLE001 - the error that got us here is the one worth reporting
        pass


def _finalize(ev: Evaluation, ctx: Context, output_file: Path, modify_file: Path) -> Result:
    inv = ev.invoice
    a = ev.entry.answers
    result_rows: dict[str, OutputRow] = {}
    amounts: dict[str, float] = {}
    confirmed = []
    issued: dict[str, str] = {}  # answer key -> code, so lines sharing a new-item answer share the code
    new_lines: dict[str, list[InvoiceLine]] = {}
    for line, m in ev.lines:
        if m.method == "new_item":
            new_lines.setdefault(ev.answer_keys.get(line.key, line.key), []).append(line)
    for line, m in ev.lines:
        row_key = ev.answer_keys.get(line.key, line.key)
        if m.method == "new_item":
            if row_key not in issued:
                form = a[f"item:{row_key}"]["new"]
                issued[row_key] = _issue_new_item(new_lines[row_key], inv, form, m.pack_factor, ctx.catalogue).code
                confirmed.append(f"New item {issued[row_key]} '{form['description']}' (from '{line.description}'), "
                                 f"retail {float(form['price']):.2f}, barcode {form['barcode']}")
            m.item_code = issued[row_key]
        elif "staff" in m.method or "+pack" in m.method:
            # A linked pack (D-005 amendment) went in without a question, unless staff answered its size.
            asked = "staff" in m.method or "+pack" in m.method.replace("+pack_link", "")
            confirmed.append(("" if asked else "pack: ") + f"Line {line.line_no} '{line.description}' -> {m.item_code} "
                             f"'{ctx.catalogue.items[m.item_code].description}', {m.pack_factor:g} per unit"
                             + ("" if asked else " (linked pack in PowerSoft, not asked)"))
        item = ctx.catalogue.items[m.item_code]
        pieces = line.quantity * (m.pack_factor or 1)
        row = result_rows.setdefault(item.code, OutputRow(item, 0.0, 0.0))
        row.quantity += pieces
        row.invoice_lines.append(line.line_no)
        amounts[item.code] = amounts.get(item.code, 0.0) + line.amount_excl_vat

    confirmed += ev.cost_confirmed
    rows = list(result_rows.values())
    changes = []
    for row in rows:
        row.cost = amounts[row.item.code] / row.quantity if row.quantity else 0.0
        _check_cost(row, inv, ctx.table, changes)
        if row.item.code in ctx.catalogue.switched_on:
            row.flags.append(Flag(RED, "item", "Switched OFF in PowerSoft: switch it back on before uploading."))
        if row.item.code in issued.values():  # D-011: a new item is always red, so it gets a look before upload
            row.flags.append(Flag(RED, "new", "NEW item: check the name, barcode, price, category and brand "
                                              "before uploading."))
            if not ctx.catalogue.supplier_codes.get(inv.supplier):
                row.flags.append(Flag(RED, "supplier", f"'{inv.supplier}' has no supplier code in "
                                                       "data/powersoft/suppliers.xlsx. Add it, then fix this cell."))

    # D-036: items we used to get elsewhere move to this supplier (latest invoice wins). Decided before
    # _learn, which only touches this supplier's rows anyway.
    invoice_day = str(inv.date or date.today())
    memory = supplier_changes.load()
    moves = supplier_changes.find_moves([row.item for row in rows], inv.supplier, invoice_day, ctx.catalogue,
                                        ctx.table, _invoice_dates(), memory)

    _learn(ev, ctx)
    write_invoice_excel(output_file, rows, ctx.catalogue, inv.supplier)
    moved = {m.code for m in moves}
    if moves:
        write_supplier_changes(modify_file, [row for row in rows if row.item.code in moved], ctx.catalogue,
                               inv.supplier)
    ctx.table.save()
    _record_price_changes(inv, changes)
    skipped = [f"Line {line.line_no} '{line.description}', {line.amount_excl_vat * (1 + line.vat_rate / 100):.2f} "
               "incl. VAT" for line in ev.skipped]
    switch_on = [f"{row.item.code} {row.item.description}" for row in rows if row.item.code in ctx.catalogue.switched_on]
    result = Result(inv, rows, output_file, changes, confirmed, skipped, switch_on, [str(m) for m in moves],
                    modify_file if moves else None)
    _save_switched_on(ctx.catalogue.switched_on)
    waiting = _load_to_upload()
    waiting[output_file.name] = {"items_import": result.items_import, "made": str(date.today()), "switch_on": switch_on}
    if moves:
        waiting[modify_file.name] = {"items_import": "", "made": str(date.today()), "switch_on": [],
                                     "modify": result.supplier_moves}
        supplier_changes.save(supplier_changes.remember(memory, moves, invoice_day, modify_file.name))
        for m in moves:  # the next invoice in this run sees the new supplier
            ctx.catalogue.items[m.code].supplier = m.new
    _save_to_upload(waiting)
    # Last: once it is recorded, running the invoice again asks "already done" (D-018).
    _record_processed(inv, output_file)
    ev.entry.status = DONE
    ev.entry.output = output_file.name
    return result


def _load_switched_on() -> list[str]:
    return SWITCHED_ON.read_text(encoding="utf-8").split() if SWITCHED_ON.exists() else []


def _save_switched_on(codes: set[str]) -> None:
    """Remembered, so the next invoice doesn't ask again before a new export shows the item active. Once it
    does, the code isn't inactive any more, switch_on does nothing, and it drops out of the file."""
    if codes or SWITCHED_ON.exists():
        text = "\n".join(sorted(codes))
        save_atomic(SWITCHED_ON, lambda tmp: tmp.write_text(text, encoding="utf-8"))


# --- Uploads: what is waiting in 'Ready to upload', and marking it as uploaded -------------------------

def _load_to_upload() -> dict[str, dict]:
    return json.loads(TO_UPLOAD.read_text(encoding="utf-8")) if TO_UPLOAD.exists() else {}


def _save_to_upload(waiting: dict[str, dict]) -> None:
    text = json.dumps(waiting, ensure_ascii=False, indent=1)
    save_atomic(TO_UPLOAD, lambda tmp: tmp.write_text(text, encoding="utf-8"))


def waiting_uploads() -> list[dict]:
    """Every file in 'Ready to upload', oldest first, with its upload steps: {file, items_import, made}.
    A file the tool has no record of (put there by hand) gets made = "" and no Items import step."""
    waiting = _load_to_upload()
    files = sorted((f for f in READY_DIR.glob("*.xlsx") if not f.name.startswith("~$")),
                   key=lambda f: (waiting.get(f.name, {}).get("made", ""), f.name)) if READY_DIR.exists() else []
    return [{"file": f.name, "items_import": waiting.get(f.name, {}).get("items_import", ""),
             "made": waiting.get(f.name, {}).get("made", ""), "switch_on": waiting.get(f.name, {}).get("switch_on", []),
             "modify": waiting.get(f.name, {}).get("modify", [])}
            for f in files]


def mark_uploaded(names: list[str]) -> None:
    """Staff uploaded these to PowerSoft: move them out of 'Ready to upload', so they can't go in twice."""
    target = UPLOADED_DIR / str(date.today())
    target.mkdir(parents=True, exist_ok=True)
    waiting = _load_to_upload()
    for name in names:
        source = READY_DIR / name
        if source.exists():
            dest = target / name
            if dest.exists():
                dest = target / f"{source.stem} {datetime.now():%H%M%S}{source.suffix}"
            try:
                # A rename, not shutil.move: with the file open in Excel, move copies it and then fails to
                # delete it, leaving a second copy in Uploaded. A rename either happens or doesn't (both
                # folders are on the same drive, D-024).
                source.rename(dest)
            except PermissionError:
                raise PermissionError(f"{name} is open in Excel. Close it and press the button again.") from None
        waiting.pop(name, None)
    _save_to_upload(waiting)


def _check_cost(row: OutputRow, inv: Invoice, table: SupplierItems, changes: list) -> None:
    """D-009: flag a cost change against this supplier's last cost (or PowerSoft's, if none yet)."""
    if row.item.local:
        return
    reference = table.last_cost(inv.supplier, row.item.code, inv.number or "") or row.item.cost
    if not reference or abs(row.cost - reference) <= PRICE_CHANGE_MIN:
        return
    change = (row.cost - reference) / reference * 100
    row.flags.append(Flag(ORANGE, "cost", f"Cost changed: was {reference:.2f}, now {row.cost:.3f} ({change:+.0f}%)."))
    changes.append((row.item.code, row.item.description, reference, row.cost))


def _learn(ev: Evaluation, ctx: Context) -> None:
    """D-018: remember barcode -> item and pack size, and this supplier's latest cost.

    Staff answers count as confirmations (D-022). Other guesses are promoted to trusted only if the
    invoice total checks out and the cost per piece is within 15% of the known cost.
    """
    inv = ev.invoice
    total_ok = True  # finalize is only reached once the total has been checked
    today = str(date.today())
    for line, m in ev.lines:
        barcode = usable_barcode(line)
        keys = [("barcode", barcode)] if barcode else []
        keys += [("code", line.supplier_code)] if line.supplier_code else []
        if not keys or m.item_code is None:
            continue
        pieces = line.quantity * (m.pack_factor or 1)
        cost = line.amount_excl_vat / pieces if pieces else None
        trusted = m.method in ("barcode", "name", "learned", "staff", "new_item") or "staff" in m.method \
            or "+pack" in m.method
        if not trusted and total_ok and cost:
            reference = ctx.table.last_cost(inv.supplier, m.item_code, inv.number) or ctx.catalogue.items[m.item_code].cost
            trusted = bool(reference) and abs(cost - reference) / reference <= PROMOTE_WITHIN
        for key_type, key in keys:
            row = ctx.table.upsert(SupplierItem(
                supplier=inv.supplier, key_type=key_type, key=key,
                supplier_description=line.description, item_code=m.item_code, pack_factor=m.pack_factor,
                status=TRUSTED if trusted else PROVISIONAL, source=m.method, last_cost=cost,
                last_invoice=inv.number, previous_cost=None, last_seen=today,
            ))
            if "staff" in m.method or "+pack" in m.method or m.method == "new_item":
                # An explicit answer overrides whatever was stored before.
                row.item_code, row.pack_factor, row.status, row.source = m.item_code, m.pack_factor, TRUSTED, m.method
            if line.pieces_known:
                row.pack_factor = 1.0  # these invoices count single pieces (corrects the Blends learned as 10)


# --- New item codes (D-012) ---------------------------------------------------------------------

NEW_ITEM_FIELDS = ["code", "supplier", "invoice", "barcode", "description", "vat", "cost", "price", "category", "brand",
                   "issued"]


def _load_new_items() -> list[Item]:
    if not NEW_ITEMS.exists():
        return []
    with NEW_ITEMS.open(encoding="utf-8", newline="") as f:
        return [Item(code=r["code"], description=r["description"], barcode=r["barcode"], vat=int(r["vat"]),
                     cost=float(r["cost"]), price=float(r["price"]) if r.get("price") else None,
                     supplier=r["supplier"], brand=r.get("brand", ""), category=r.get("category", ""), storable=True,
                     local=True)
                for r in csv.DictReader(f)]


def _issue_new_item(lines: list[InvoiceLine], inv: Invoice, form: dict, pieces_per_unit: float,
                    catalogue: Catalogue) -> Item:
    """Give a staff-approved new item the next code (D-012) and add it to the local additions (D-018).
    `lines` are all the invoice lines of this product; the cost is averaged over them."""
    existing = []
    if NEW_ITEMS.exists():
        with NEW_ITEMS.open(encoding="utf-8", newline="") as f:
            existing = list(csv.DictReader(f))
    for r in existing:
        # Given a code by this invoice before (a finalize that stopped half-way, or an Excel made again):
        # the same code, never a second item for one product.
        if (r["supplier"], r["invoice"], r["barcode"], r["description"]) == (
                inv.supplier, inv.number, form["barcode"], form["description"]) and r["code"] in catalogue.items:
            return catalogue.items[r["code"]]
    code = str(max([catalogue.highest_numeric_code()] + [int(r["code"]) for r in existing]) + 1)
    pieces = sum(line.quantity for line in lines) * pieces_per_unit
    amount = sum(line.amount_excl_vat for line in lines)
    item = Item(code=code, description=form["description"], barcode=form["barcode"], vat=lines[0].vat_rate,
                cost=amount / pieces if pieces else 0.0, price=float(form["price"]),
                supplier=inv.supplier, brand=form.get("brand") or suggested_brand(form["description"], catalogue),
                category=form.get("category", ""), storable=True)
    catalogue.add_local(item)
    # The whole file is rewritten (crash-safe), so a file from before a column was added stays readable.
    _write_csv(NEW_ITEMS, NEW_ITEM_FIELDS, existing + [{
        "code": code, "supplier": inv.supplier, "invoice": inv.number, "barcode": item.barcode,
        "description": item.description, "vat": item.vat, "cost": round(item.cost, 4), "price": item.price,
        "category": item.category, "brand": item.brand, "issued": str(date.today())}])
    return item


def new_item_defaults(line: InvoiceLine) -> tuple[str, int]:
    """What the new-item form starts with: (name of one piece, pieces in 1 invoice unit).

    If the invoice prints a case size ('HELL CLASSIC 250ML X 24', Andrikian's U.O.M.), the form starts at it,
    and the size is taken out of the name. Starting at 1 let a case of 24 go in as one can at the case price,
    which no check can catch on a new item: there is no cost to compare with (D-034 amendment)."""
    size = line.printed_factor
    if line.pieces_known or not size or not float(size).is_integer():
        return line.description, 1
    name = line.description
    if suppliers.base.case_size(name) == size:
        name = suppliers.base.without_case_size(name)
    return name, int(size)


def suggested_category(candidates, catalogue: Catalogue) -> str:
    """The category of the most similar existing item (D-012; no LLM, D-006 amendment)."""
    for code, _, _ in candidates or []:
        if catalogue.items[code].category:
            return catalogue.items[code].category
    return ""


def suggested_brand(name: str, catalogue: Catalogue) -> str:
    """A new item's brand, filled in by the tool (staff aren't asked: nothing in the shop uses it).
    A brand we already use that the name starts with ('KINDER BUENO WHITE T3' -> KINDER; the longest
    wins, so 7UP ZERO before 7UP), otherwise the name's first word ('TOBLERONE MILK 100G' -> TOBLERONE)."""
    key = name_key(name)
    hits = [b for b in catalogue.brands if key == name_key(b) or key.startswith(name_key(b) + " ")]
    return max(hits, key=len, default="") or (name.split() or [""])[0].upper()


def search_items(text: str, ctx: Context, supplier: str | None) -> list[tuple[str, str, float]]:
    """The search box in the review window. Items that hold no stock can't be chosen (D-005)."""
    hits = similar_names(text, supplier, ctx.catalogue, ctx.table, limit=16)
    return [h for h in hits if ctx.catalogue.items[h[0]].storable][:8]


def single_piece_candidates(name: str, ctx: Context, supplier: str | None) -> list[tuple[str, str, float]]:
    """The new-item form's "Do we already sell ONE piece of it?" list: up to 3 items near the best name match.

    Names alone can't tell one flavour from another ('HELL ZERO 250ML' is 79 against 'SHARK ZERO 250ML'),
    so items that can't be the same product are left out: another size ('XIXO PEACH 500ML' is not
    the 250 ml one) or another brand we stock. A weak name match (another flavour of the same can) is
    left out too: the box is for the same product sold as a pack (D-034 amendment)."""
    sizes = _sizes(name)
    brand = _known_brand(name, ctx.catalogue)
    hits = []
    for code, description, score in search_items(name, ctx, supplier):
        item = ctx.catalogue.items[code]
        if score < SINGLE_PIECE_MIN_SCORE or not sizes <= _sizes(description):
            continue
        if brand and item.brand and name_key(item.brand) != brand:
            continue
        hits.append((code, description, score))
    return [h for h in hits if h[2] >= hits[0][2] - 8][:3] if hits else []


# On the shop's names: other flavours of the same can score 74 or less, the same product 79 or more
# (Kinder Bueno T3 -> the single bar 88, Hell Apple 500 -> Hell Green Apple 500 85).
SINGLE_PIECE_MIN_SCORE = 75
_UNITS = {"ML": "ML", "CL": "CL", "L": "L", "LT": "L", "LTR": "L", "G": "G", "GR": "G", "GRS": "G", "KG": "KG"}


def _sizes(name: str) -> set[tuple[float, str]]:
    """'HELL CLASSIC 250ML' -> {(250, 'ML')}; 'COCA COLA 1.5 LTR' -> {(1.5, 'L')}. Pack counts (T3, X12) aren't sizes."""
    return {(float(n), _UNITS[u]) for n, u in re.findall(r"(\d+(?:\.\d+)?) (ML|CL|LTR|LT|L|GRS|GR|G|KG)\b",
                                                           name_key(name))}


def _known_brand(name: str, catalogue: Catalogue) -> str:
    """The longest brand we stock that the name starts with ('HELL ZERO 250ML' -> 'HELL'), or ''."""
    key = name_key(name)
    hits = [name_key(b) for b in catalogue.brands if key == name_key(b) or key.startswith(name_key(b) + " ")]
    return max(hits, key=len, default="")


# --- Small state files -------------------------------------------------------------------------

def _previous_processing(inv: Invoice) -> dict | None:
    if not PROCESSED.exists():
        return None
    with PROCESSED.open(encoding="utf-8", newline="") as f:
        return next((r for r in csv.DictReader(f) if r["supplier"] == inv.supplier and r["invoice"] == inv.number), None)


def _invoice_dates() -> dict[tuple[str, str], str]:
    """(supplier, invoice number) -> the invoice's own date, from the file name it was given ('... 2026-11-25.xlsx');
    the day it was processed if the paper had no date. For "latest wins" (D-036)."""
    if not PROCESSED.exists():
        return {}
    dates = {}
    with PROCESSED.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            m = re.search(r"(\d{4}-\d{2}-\d{2})\.xlsx$", r["file"])
            dates[(r["supplier"], r["invoice"])] = m.group(1) if m else r["processed"][:10]
    return dates


def _record_processed(inv: Invoice, output_file: Path) -> None:
    rows = []
    if PROCESSED.exists():
        with PROCESSED.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    rows.append({"supplier": inv.supplier, "invoice": inv.number, "scan": _file_hash(inv.source),
                 "file": output_file.name, "processed": datetime.now().isoformat(timespec="seconds")})
    _write_csv(PROCESSED, ["supplier", "invoice", "scan", "file", "processed"], rows)


def _record_price_changes(inv: Invoice, changes) -> None:
    fields = ["date", "supplier", "invoice", "item_code", "description", "old_cost", "new_cost", "change_pct"]
    rows = []
    if PRICE_CHANGES.exists():
        with PRICE_CHANGES.open(encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if not (r["supplier"] == inv.supplier and r["invoice"] == inv.number)]
    for code, description, old, new in changes:
        rows.append({"date": str(inv.date or date.today()), "supplier": inv.supplier, "invoice": inv.number,
                     "item_code": code, "description": description, "old_cost": f"{old:.3f}",
                     "new_cost": f"{new:.3f}", "change_pct": f"{(new - old) / old * 100:+.1f}"})
    _write_csv(PRICE_CHANGES, fields, rows)


def _check_writable(paths: list[Path]) -> None:
    """Excel locks the files it has open. Opening each one for appending finds that out without
    changing anything."""
    for path in paths:
        if path.exists():
            try:
                with path.open("a"):
                    pass
            except PermissionError:
                raise PermissionError(f"{path.name} is open in Excel. Close it and run again.") from None


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    def write(tmp: Path) -> None:
        with tmp.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fields, restval="")
            w.writeheader()
            w.writerows(rows)
    save_atomic(path, write)


def _load_flag_items() -> dict[str, str]:
    if not FLAG_ITEMS.exists():
        return {}
    with FLAG_ITEMS.open(encoding="utf-8", newline="") as f:
        return {r["item_code"]: r["reason"] for r in csv.DictReader(f)}
