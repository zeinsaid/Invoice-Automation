# Decision Log

Numbered record of design decisions: what was decided, why, and what else was considered.

**Status values:** **Accepted** (agreed and in force) · **Proposed** (recommended, awaiting confirmation) · **Superseded by D-xxx**

| # | Decision | Status |
|---|---|---|
| D-001 | Local Excel generator; no PowerSoft API; staff review and upload manually | Accepted |
| D-002 | Double-click launcher with `input/` and `output/` folders; staff see only "Done" or "Contact Zein" | Accepted |
| D-003 | Azure Document Intelligence for extraction, not a vision LLM | Accepted |
| D-004 | Split every PDF into single pages before processing | Accepted |
| D-005 | Everything is stored per selling piece; invoice units are converted using supplier rules and known pack sizes | Accepted |
| D-006 | Matching order: learned mapping → barcode → fuzzy name; leftovers are asked; confirmed matches feed the mapping (LLM step dropped 2026-10-16) | Accepted, amended |
| D-007 | The per-supplier master Excels are the catalogue, and the tool keeps them up to date | Superseded by D-018 |
| D-008 | One output Excel per invoice, in the exact PowerSoft import format, with zero-quantity rows removed | Accepted, amended |
| D-009 | Cost rules: per piece, before VAT, after discounts; free goods averaged in; price changes flagged and logged | Accepted |
| D-010 | Check that each invoice's lines add up to its printed total | Accepted |
| D-011 | Flag, don't guess: colour-coded cells plus a run report; new items are always red | Accepted |
| D-012 | Unknown products become new item rows with the next item code; retail price left for a human | Accepted |
| D-013 | Out of scope: handwritten invoices (ED Sport, Aristidou), automatic upload; every input PDF is treated as an invoice | Accepted (amended 2026-10-15) |
| D-014 | Real shop data stays local and git-ignored; anything public is synthetic | Accepted |
| D-015 | Supplier rollout order: Athenites first, then cigarette suppliers, then the rest | Accepted |
| D-016 | Python 3.12 + uv, src layout; runs from the Deep Freeze ThawSpace drive | Accepted |
| D-017 | Two-stage output: `To Check` → `Uploaded`; masters and mappings only change once a file is marked uploaded | Rejected |
| D-018 | The PowerSoft item export is the catalogue; one supplier-items table replaces the 23 masters; no approval step | Accepted |
| D-019 | One-off PowerSoft cleanup via a reviewed "modify items" upload, before building the tool | Accepted |
| D-020 | Athenites profile: barcode = purchase unit, VAT-inclusive amounts, pack factor learned per barcode | Accepted |
| D-021 | Use `prebuilt-layout` only; the supplier profile interprets the table | Accepted (amended 2026-10-15, 2026-11-12, 2026-11-25, 2026-12-08, 2026-12-16) |
| D-022 | Review window: staff answer questions from the paper and the shelf; the Excel is only written once an invoice is cleared | Accepted |
| D-023 | Deployment: uv + launchers on the ThawSpace drive; code and data in separate folders; one-click update with automatic rollback; data safety and automatic checks | Accepted (amended by D-024) |
| D-024 | Staff see one folder with four things in it; everything else is in "Admin only" | Accepted |
| D-025 | "Not for the shop": staff can leave a line out of the Excel; nothing is learned from it | Accepted |
| D-026 | Wrong answers: Zein deletes them in the learned table; a monthly check script lists suspects | Accepted |
| D-027 | Handwriting on the paper is ignored when reading lines | Accepted |
| D-028 | The old supplier lists' own barcodes become unconfirmed answers, once | Accepted |
| D-029 | Two new layouts: Coca-Cola, and Agrotis' shop-counter invoice | Accepted |
| D-030 | Asian Food Market's order invoice: VAT taken from each item, 15% discount the paper doesn't show | Accepted |
| D-031 | Inactive items: one export with an Active column; never matched, codes stay taken | Accepted |
| D-032 | An invoice the tool fails on waits for Zein; the others carry on | Accepted |
| D-033 | Every line's cost is checked against what we pay; far off means a question | Accepted |
| D-034 | Hell Beverages: a new supplier, read like Coca-Cola; VAT rounded per line | Accepted |
| D-035 | Jawda LTD (Zeina tissues): a new supplier, read by name; the total is the final total | Accepted |
| D-036 | An item's supplier follows the latest invoice: a small Modify file per invoice, plus a one-time catch-up | Accepted |

---

## D-001: Local Excel generator; no PowerSoft API; staff review and upload manually

**Status:** Accepted · 2026-10-14

**Context.** Stock arrives with paper invoices. Today a staff member types each quantity into that supplier's Excel (the 20-column import format PowerSoft provides). They copy the file, delete the zero-quantity rows, and upload it to PowerSoft with the Excel import module. PowerSoft has an API that can read and edit items, but access goes through their sales team and they are slow to respond.

**Decision.** The tool reads scanned invoices and produces upload-ready Excel files. A person still reviews each file and uploads it to PowerSoft by hand. The tool never talks to PowerSoft.

**Alternatives considered.**
- *PowerSoft API (read the item list live, push stock in directly).* Cleaner long-term: no stale Excels, no manual upload. Rejected for now because it depends on a slow external vendor, may cost extra, and would block the whole project on their support. It stays the natural "phase 2".
- *Fully automatic upload (e.g. browser automation).* Rejected: it removes the human check, and a wrong quantity going straight into stock is the worst failure.

**Reasoning.** The Excel import already exists, works, and is what staff know. Producing that file removes about 95% of the manual work (reading and typing) with zero dependency on PowerSoft. The manual review is a cheap safety net, and the monthly stock count catches anything that slips through.

**Amendment (2026-10-19): the PowerSoft API is dropped for good, not deferred.** PowerSoft quoted about €2,000 up front plus about €40 a month, roughly €10,000 over the life of the system, to save staff one manual upload per invoice. That is not worth it. The "phase 2" above is withdrawn. Consequences: the item list stays a periodic export (D-018), and the rule from D-012 stays permanent: once the tool is live, staff never create items by hand in PowerSoft, so the tool's next item code can't clash with a hand-made one.

---

## D-002: Double-click launcher with `input/` and `output/` folders; staff see only "Done" or "Contact Zein"

**Status:** Accepted · 2026-10-14

**Context.** Staff are not technical and should not make decisions or fix problems. The shop PC runs Windows, has reliable internet, is restarted regularly, and may run Deep Freeze (which restores the disk to a snapshot on every restart).

**Decision.** A shop folder contains `input/`, `output/` and a double-click launcher (e.g. `Process Invoices`). Staff drop scans into `input/` and double-click. The tool processes everything and shows one pop-up:
- **"Done. Check the output folder."**, or
- **"Something went wrong. Please contact Zein."**

There are no options, menus or prompts. Technical detail (errors, what was flagged, timings) goes to a log file for Zein, never on screen. Processed scans are moved out of `input/` so nothing is processed twice.

**Alternatives considered.**
- *Background folder watcher / Windows service.* Rejected: it has to survive restarts and Deep Freeze, it fails silently when it isn't running, and staff can't tell whether it ran.
- *Small GUI with options.* Rejected: every option is a decision staff could get wrong.
- *Email/Telegram alerts to Zein on failure.* Deferred: staff already message Zein directly. It may be added later for log keeping.

**Reasoning.** A double-click is the most reliable trigger a non-technical user can perform, and it is obvious whether it ran. Keeping all decisions inside the tool or with Zein matches how the shop actually works.

**Update (2026-10-15):** the single "Done / Contact Zein" pop-up became the review window of D-022, which asks staff questions they can answer from the paper. Staff now resolve most issues themselves; only "I'm not sure" and tool failures reach Zein. Processed scans move to `processed/<date>/`.

---

## D-003: Azure Document Intelligence for extraction, not a vision LLM

**Status:** Accepted · 2026-10-14 (the model question below was resolved by D-021: `prebuilt-layout` only)

**Context.** The invoices are image-only scans (no text layer), skewed and slightly noisy, in Greek, English or both, with very different layouts per supplier. A wrong quantity is the worst possible error.

**Decision.** Use Azure AI Document Intelligence (DI) to read invoices: text, tables and fields, each with a confidence score. Language models are only allowed downstream to *suggest* product matches (D-006). They never read numbers off the page.

**Which DI model (open, to be decided by testing on the samples):**
- `prebuilt-invoice` returns structured fields (vendor, invoice ID, totals, line items) out of the box. It is weak on supplier-specific columns such as Cassandra's `FACT` or Vassos's case/fraction split.
- `prebuilt-layout` returns every table cell exactly as printed. Supplier rules (D-005) then interpret the columns.
- *Custom extraction model* is trained on our own labelled invoices. Likely the most accurate per supplier, but needs ~5+ labelled samples per layout.

My current expectation: start with `prebuilt-invoice` for supplier and totals, use `prebuilt-layout` tables for line items, and move to a custom model only for suppliers where that isn't good enough.

**Pricing tier facts (verified 2026-10-14, Microsoft Learn service limits + pricing page).** Free tier **F0**: 500 pages/month free; **only the first 2 pages of each request are analysed**; 4 MB max file; 1 request/second. At 10–50 invoices/week (roughly 50–250 pages/month) F0 should be enough. D-004 removes the 2-page problem.

**Alternatives considered.**
- *Vision LLM (GPT-4o / Claude) reads the whole invoice.* Very flexible with messy layouts, but it can misread or invent digits with no confidence score. Rejected for the numbers.
- *Local OCR (Tesseract).* Free and offline, but much worse on skewed Greek/English scans and has no table understanding.

**Reasoning.** DI gives per-value confidence, which makes "flag, don't guess" possible. It also handles tables well, and it is directly on the AI-103 exam syllabus.

---

## D-004: Split every PDF into single pages before processing

**Status:** Accepted · 2026-10-14

**Context.** Staff sometimes scan several invoices from different suppliers into one PDF (one of the samples contains Fereos, Andrikian and ED Sport). Some single invoices may run over two pages. The F0 tier only analyses the first 2 pages of a request.

**Decision.** Every PDF is split into single pages locally first. Each page is analysed separately and assigned a supplier. Consecutive pages are then merged back into one invoice when they belong together (same supplier and same invoice number, or a page with no header that follows a page with no totals).

**Alternatives considered.**
- *Require one invoice per PDF.* Staff will be asked to do this, but the tool shouldn't rely on it.
- *Send whole PDFs to DI.* Breaks on mixed PDFs and on the F0 2-page cap.
- *Keep PDFs whole and only split when longer than 2 pages* (Zein was fine with either). Rejected: a 2-page PDF can still hold two suppliers, so per-page supplier detection is needed regardless. Splitting costs nothing extra, because DI bills per page either way.

**Reasoning.** The page is the only unit that is reliably "one supplier". Splitting costs nothing (it happens locally) and handles mixed scans and the free-tier limit in one go. Invoices longer than 2 pages are rare (big Athenites bulk orders), but they are handled by the same path.

**Amendment (2026-10-15): how pages are grouped.** A PDF is read first, then split into invoices:
- A page joins the invoice before it if the same supplier is recognised and the invoice numbers don't differ (a continuation page may not print the number).
- **A page no supplier recognises also joins the invoice before it** (Zein: page 2 almost always follows page 1). Two exceptions:
  - a page from a known enter-by-hand supplier (ED Sport, Aristidou, Asian Food Market) always stands alone, so it is still listed as "enter by hand";
  - if the joined page gives the invoice nothing (no lines, no total), staff get one yes/no question: "Is page N part of this invoice?". No = it stands alone and is entered by hand.

  The first rule is built. The join-and-confirm part is deferred (amendment below).
- Staff will normally scan one invoice per PDF, so this mostly matters when several invoices are scanned together.

**Amendment (2026-10-16): the unrecognised-page rule is deferred.** The full Athenites scan showed that page 2 repeats the supplier name and invoice number, so it joins page 1 under the first rule. Page 2's table has no header row and merged cells, so it is read by position: the number columns on the right keep their place, and the cells to their left are split into description and barcode. The rule for a page no supplier recognises (join the previous invoice, ask "Is page N part of this invoice?") is not built. *Why:* no sample needs it, and suppliers generally repeat their name or the invoice number on later pages. Agrotis (stationery, less than once a month) is the only candidate, and there staff typing the total from the paper is enough. Until then, an unrecognised page stands alone and is listed as "enter by hand". *Revisit* if the report shows real continuation pages listed that way.

**Amendment (2026-10-20, first run at the shop): page 2 comes in more than one shape.** On Athenites invoice 1000752311, none of page 2's 16 lines were read, so the lines added up to 671.79 against a printed 1,241.45. The scanner had read that page's table as 7 columns (line number and description in one cell) instead of the 8 the profile expected, and put the invoice header and the totals in the same table. *Fix:* a continuation table may have 7 or 8 columns. The number columns on the right are read by position, as before, and everything to their left is taken apart by the profile. A row only counts as an item if it starts with a line number or has a barcode, so the header and totals rows are left out. The invoice now adds up to the cent, and the earlier Athenites invoices read the same as before. *What went right:* the total check (D-010) stopped the wrong Excel from being made. *What went wrong:* it told staff "a page may be missing, scan again", when the page had been scanned but not read. A test now covers this page shape.

**Amendment (2026-11-09): a long till roll scanned in pieces (Cassandra).** Cassandra invoice 2220210014739 was too long for one scan, so staff scanned the till roll in two pieces into one PDF. The second piece has no header row, and it starts with the last two lines of the first piece again (the pieces overlapped). None of its lines were read: the lines added up to 6,303.13 against a printed 6,697.40, and staff were told "scan again" twice, with the same result both times. Fixes:
- **A piece without a header row is read by position** (`cassandra.continuation_rows`), like Athenites page 2: the eight number columns on the right (FACT, QTY, SUB, PRC, GROSS, DISC, VAT, TOTAL), and everything to their left is the product. On the first scan, the scanner also added an empty column among the numbers, in a different place on each row, so for Cassandra the last eight *filled* cells are named, and empty ones are passed over (`headless_rows(..., skip_empty=True)`; Athenites reads as before).
- **Overlap is dropped, for till rolls only.** A profile with `OVERLAPPING_PAGES = True` (Cassandra) has the lines at the top of a page that repeat the last lines of the page before (same product, quantity and amount) left out. *Not for every supplier:* only a till roll is scanned in overlapping pieces. On an A4 invoice (Athenites, Coca-Cola) the same line on two pages is two real lines, and dropping one would lose stock without anyone noticing. The total check (D-010) still runs afterwards, so a real line dropped by mistake would still be caught.
- Both scans now read all 40 lines and add up to 6,697.40, to the cent. Staff guide: a long till receipt is scanned in pieces, top first, into one PDF; a little overlap is fine (Zein: staff shouldn't have to scan it exactly).
*Second time:* the 2026-10-20 amendment was the same failure (a page scanned but not read, staff told to scan again). The D-032 amendment makes sure the next one fixes itself after an update.

---

## D-005: Everything is stored per selling piece; invoice units are converted using supplier rules and known pack sizes

**Status:** Accepted · 2026-10-14 (Zein supplies the rules per supplier as samples come in)

**Context.** PowerSoft quantity and cost are always per *selling piece*: whatever is scanned at the till (one cigarette pack, one Kinder Happy Hippo 10-pack, one 500 ml water). Invoices use different units:
- Cassandra: `FACT 10 × QTY 6` = 60 packs; price is per carton (e.g. 40.00 → 4.000/pack).
- Vassos: cases plus a loose "fraction"; the NET PRICE column is already per piece.
- Andrikian: `QTY × U.O.M.` (1 × 6 = 6); price is per pack, after a 10% discount, ÷ U.O.M.
- Fereos, Pambos: already per piece.
- Some suppliers print nothing at all (e.g. "Hell energy 24-pack, qty 1").

**Decision.** Use two layers of knowledge:
1. **Supplier profile** (one small config per supplier): which column holds quantity, pack factor, price, whether the price is per pack or per piece, and any invoice-wide discount.
2. **Pack-size table** (per item, learned): "this invoice line = N selling pieces". Filled from the invoice when it prints the factor, otherwise confirmed once by Zein and remembered.

If a factor can't be determined, the line is **flagged, never guessed**.

**Alternatives considered.**
- *Infer pack sizes from the product name ("24X41.5G", "×25").* Useful as a *hint* for a suggestion, but names are inconsistent ("12X3c" means 12 boxes of 3). Never trusted on its own.
- *One generic rule for all suppliers.* The samples already show four incompatible conventions.

**Reasoning.** Unit conversion is the main source of silent quantity errors (1 instead of 24). Making it explicit per supplier and per item turns it into data that can be checked and grows over time, instead of logic hidden in code.

**Known risk (deferred).** Supplier conventions can drift. For example, the same Hell energy drink might be billed as one 24-pack on one invoice and as 24 cans on another. Mitigations to design later: compare the converted line against the printed line total (D-010), and flag a line when its implied per-piece cost is far from the master cost.

**Amendment (2026-10-15): printed pack sizes are checked by price.** When an invoice prints a pack size (Andrikian U.O.M., Agrotis UOM), it is used only if the price confirms it:
- If the price matches a single piece, our item *is* the pack, so the size is 1.
- If the price disagrees with the printed size, staff are asked, with the printed size suggested.

Cassandra's FACT is trusted outright, because cigarettes are always sold per pack. *Why:* Andrikian prints the single item's barcode but sells boxes, so without this check a matched barcode meant "1 box = 1 lighter". The same price check absorbs suppliers that print a piece unit on some lines and a pack unit on others.

**Amendment (2026-10-15): quantities always go to the storable item.** Some products exist in PowerSoft both as a single piece and as a pack (water 6-packs, beer 8-packs). The pack is set up as a **non-storable sub-item** that deducts from the single piece's stock when sold. The tool therefore always outputs the **storable** item, and never a non-storable one. A product bought as a pack is converted to pieces of the storable item. Items that exist as both single and pack but are *both* storable (e.g. Kinder Delice 177 bar / 1399 box) are a set-up problem. Zein is resolving them with staff (disable one, or make the pack a sub-item). Until then, the tool flags any line that matches either one of such a pair.

**Amendment (2026-10-19): packs are linked to their single piece by name, so staff aren't asked.**
*Context.* Until now, a line that matched a non-storable pack (by its barcode or its name) asked staff once: "Which single item is this?" Zein will add more packs (Kinder, 7-Up, Hell). PowerSoft has no export of sub-item links, only one item at a time. But every pack is already named like its single piece plus " xN" (KYKKOS WATER 500ML X12 → KYKKOS WATER 500ML).

*Decision.* When the export loads, each non-storable item named "<name> xN" (N ≥ 2) is linked to a storable single item:
1. **Same name** (after the usual name clean-up): linked.
2. Otherwise the **most similar name**, if it scores at least 85/100, beats the next item by at least 5 points, and contains every number in the pack's name. This covers a missing word (AQUA 500ML x12 → AQUA WATER 500ML) and a typo (Kidder → Kinder). The number rule stops 1.5 L from linking to 500 ML.
3. **Anything unclear is not linked.** For example, "7UP CAN x6" fits 7UP CAN and 7UP ZERO CAN equally well. Staff are then asked once, as before.

A line that matches a linked pack goes in as the single item, N pieces per invoice unit. N is checked by price like every pack size (D-020). If the price disagrees, staff are asked with N suggested. If there is no known cost to compare with, N is used. The result is learned like any confirmed answer and listed in Zein's report.

`uv run invoice-automation --packs` lists every link, marks near-name links "check it", and lists the packs it couldn't link. Zein runs it after loading a new export. Naming rule for new packs: **the single item's exact name + " xN"**.

*Alternatives considered.*
- A hand-kept list of pack links: rejected, because it is one more thing to keep in step with PowerSoft. The names already carry the link.
- Keep asking staff once per pack: works, but each new pack costs a question and relies on staff choosing the right single.
- A loose fuzzy match without the margin and number rules: rejected. A wrong link silently books the wrong item, which is worse than a question.

*Why.* PowerSoft already holds the link in the name, so reading it there means nothing to maintain. Strict rules plus the price check mean a wrong link is very unlikely to go unnoticed, and the `--packs` list lets Zein see every link at a glance.

**Amendment (2026-10-25): an invoice that counts pieces is never multiplied again.** Cassandra, Cosmos, Fereos and Vassos print quantities that already count single packs (Cassandra: cartons × FACT). For a new item, the form still asked "How many do you sell from 1 unit?", and on 23 October staff answered 10 for four Blends cigarettes (a carton holds 10). The tool multiplied again: PowerSoft received 100 packs of each, at a tenth of the real cost, instead of 10. The money total was right, which is why the total check couldn't catch it. That 10 was also learned, so the next Blends invoice would have repeated it. *Fix, in three places:* the form shows 1, greyed out, with "The invoice already counts single pieces"; the pipeline ignores the form's number for such a line; and matching never applies a learned pack size to it (the next invoice also corrects the stored 10). Zein corrects the four items' stock and cost in PowerSoft by hand. *Why three places:* the form alone would leave the learned 10 in force, and matching alone would leave the form asking a question with no right answer.

---

**Amendment (2026-11-12): Fereos' unit B is a case.** The Fereos invoice has two units per line: unit A, the selling piece ("Packet 20", "Box 120"), and unit B. Unit B had been empty on every sample, so the profile sent any line that used it to Zein. On S15310019903 (30 October) Rizla Single Silver 50s came as 1 "Outer 5000" at 24.00 in the unit B columns. The invoice waited for Zein, and Zein couldn't clear it from the window either: correcting the numbers didn't take the unit-B note away. *Decision:* a line with only unit B filled is read like a case from any supplier that sells in cases: quantity and price from the B columns, and staff are asked "How many pieces in 1 unit?", checked by price against what we pay (0.46 a booklet, so a box of about 50) and learned (D-020). The pieces aren't taken from "5000": that counts papers, not booklets. A line with both units filled has still never happened and still goes to Zein. *Why not ask Zein every time:* the question is about what's in the box on the shelf, which staff can see and Zein can't.

## D-006: Matching order: learned mapping → barcode → fuzzy name → ask staff (LLM step dropped)

**Status:** Accepted · 2026-10-14

**Context.** Invoice names never exactly match our item names. A check of the samples found barcodes on 5 of 6 suppliers. 32 of 34 non-Cassandra invoice barcodes match our Excel exactly. Cassandra prints **carton** barcodes (0 of 25 match), because our system stores the barcode of the individual piece.

**Decision.** For each invoice line, in order:
1. **Learned mapping**: (supplier, supplier's code or barcode) → our Item Code, built from previously confirmed matches. This also fixes carton barcodes after the first confirmation.
2. **Barcode**: exact match against column D across all masters.
3. **Fuzzy name match** (e.g. RapidFuzz), first within that supplier's file, then the whole catalogue, with a strict score threshold.
4. **LLM suggestion** for leftovers.

Only steps 1–2 are trusted automatically. Results from steps 3–4 are written to the output but **flagged** for review until they are confirmed into the mapping. Athenites uses stricter thresholds (D-015).

**The mapping learns from every confirmed match.** A barcode match is written into the mapping straight away. A fuzzy or LLM match is stored as *provisional* and promoted to trusted under the rules in D-018. Over time, almost every line should resolve at step 1.

**Alternatives considered.**
- *Name matching only.* Misses the free, near-perfect barcode signal.
- *LLM first.* Slower, costs money, and can't explain its choices. Better kept as the last resort.

**Reasoning.** The cheapest, most certain signal goes first. The mapping file means each supplier/product pair only needs a human once.

**Barcode normalisation (2026-10-15).** Before comparing, barcodes are stripped of spaces and line breaks (Cosmos wraps 13-digit barcodes across two lines inside a cell) and of a trailing `-n`. Cosmos prints 8-digit barcodes as e.g. `40331423-n`; with the suffix removed, all 11 lines on the sample match PowerSoft exactly.

**Supplier wording vs PowerSoft wording.** When a barcode matches but the supplier's name differs (Athenites "DORITOS THAI SRIRACHA 90GR" = PowerSoft "DORITOS F1 Drive Mode 90G"; the pack says F1 Drive Mode), the supplier's wording is stored in the supplier-items table. No catalogue change is needed.

**Amendment (2026-10-15): supplier item codes are learning keys.** Besides barcodes, the tool learns each supplier's own item code (Pambos `CRYSTALVAPE14`, Jumbo `1171628`, Vassos new code), stored in the supplier-items table next to our Item Code. *Why:* codes stay on their row even when long descriptions spill into the next one (Pambos), and they work where names are Greek abbreviations that won't match ours (Jumbo). Not every supplier prints codes, which is why our own Item Codes can't simply be the suppliers' codes. The PowerSoft export is not edited (D-018): the link between supplier codes and our codes lives only in the supplier-items table.

**Amendment (2026-10-16): the LLM step is dropped.** Matching is learned mapping → barcode/supplier code → fuzzy name; anything left is asked of staff, and the answer is learned (D-018). *Why:* (1) an LLM match would always be flagged, so it can't save a question, only improve the suggestion; (2) on the full Athenites sample, every unmatched line (5 of 76) was a product we don't stock, which no matcher can find; (3) misses are one-off, because the confirmed answer becomes a learned mapping; (4) it would add an Azure OpenAI resource, a per-call cost, non-deterministic results and another failure point to a tool that has to run unattended. The same goes for the suggested category of a new item (D-012): it is taken from the most similar existing item. *Alternative considered:* keep it as a suggestion source for Greek or abbreviated names; supplier codes as learning keys already cover those. *Revisit* if the reports show many "not found" questions for items that do exist under very different wording.

---

## D-007: The per-supplier master Excels are the catalogue, and the tool keeps them up to date

**Status:** Superseded by D-018 · 2026-10-14

**Context.** There is one master Excel per supplier (zero quantities) with ~1,400 items in total. The Item Code is PowerSoft's permanent unique ID: never reused, never changed. Barcode, name, cost, supplier and price can change. The same Item Code may appear in several supplier files (e.g. Orbit in Athenites and Andrikian) and that is fine: a quantity upload only uses Item Code, cost and quantity. Each item has one "home" supplier in PowerSoft, which doesn't matter for stock.

**Decision.**
- `data/masters/<Supplier>.xlsx` is the source of truth. The tool loads all of them into one in-memory catalogue keyed by Item Code.
- The tool **writes back** to the masters:
  - cost changes (D-009)
  - new items (D-012)
  - an item bought from a supplier whose file doesn't list it: the row is copied into that supplier's master with the same Item Code
- Masters always keep quantity 0. Masters are backed up before every write.

**Storage.** The masters live on the shop PC's Deep Freeze ThawSpace drive, which keeps changes across restarts (D-016). (D-017's approval-gated write-back was rejected; see D-018.)

**Reasoning.** It matches the current manual process and keeps the files Zein already knows as the single truth. Write-back is what stops a new item or price change from being "new" again next week.

---

## D-008: One output Excel per invoice, in the exact PowerSoft import format, with zero-quantity rows removed

**Status:** Accepted · 2026-10-14

**Context.** PowerSoft rejects rows with quantity 0. It doesn't care about row order, formulas or file names. When uploading, it asks which supplier and which invoice number the upload belongs to.

**Decision.** Each invoice produces one file, `output/<Supplier> <InvoiceNo> <Date>.xlsx`. It is a copy of that supplier's master, with quantities and costs filled in, zero-quantity rows deleted, and the original 20 columns and order unchanged.

**Alternatives considered.**
- *One file per supplier per run (merge same-day invoices).* PowerSoft allows it, but it breaks the one-to-one link between paper and file that staff use to check their work and that the invoice-total check (D-010) relies on.
- *One combined Excel for all invoices.* Desirable later (one upload per run), but needs per-row supplier and invoice number support in PowerSoft. Zein is checking. Revisit before the end of the project.

**Reasoning.** One paper invoice → one file → one upload is the easiest flow for staff to check, and it keeps supplier spend attributable in PowerSoft. Multiple invoices from one supplier on the same day are rare; mostly it is Athenites, when there are morning and afternoon runs. Zein used to merge those only to save time, and the tool removes that need.

**Totals live in the report, not the upload file.** A "total" row in the Excel would look like an item row with no Item Code, and that could break the import. The run report shows each file's computed total next to the invoice's printed total instead.

**Update (2026-10-15):** files are written to `output/Ready to upload/`, and only once every review question on the invoice is answered (D-022). File name: `<Supplier> <InvoiceNo> <Date>.xlsx`.

**Amendment (2026-10-21): a Purchase order upload updates the cost.** Zein checked at the shop: uploading a file as a Purchase order changes each item's stored cost in PowerSoft. Until then, the tool sent any file with a cost change through Items import (with Modify ticked) as well, just in case (D-023 amendment). Now **Items import is only for files with new items**. Every file still goes in as a Purchase order, which brings in the stock and the new costs. Items import stays the way to change anything else about an item (name, brand, supplier, retail price), and the tool never changes those. *Why it matters:* one upload step fewer on most invoices, since cost changes are common and new items get rarer as the tool learns.

**Amendment (2026-10-27): Items import without Modify.** Zein: with Modify ticked, PowerSoft refuses an item it doesn't have yet, so a file of new items has to go in without it (and a file mixing new items with changes to existing ones needs two uploads, first without Modify, then with it). The tool never changes existing items, so its files only ever need the first: without Modify, PowerSoft adds the new rows and skips the rest. The Done screen and the Staff guide now say "Modify NOT ticked". PowerSoft says straight away when an upload fails, so a wrong tick can't go unnoticed.

**Amendment (2026-11-09): a Purchase order needs its invoice generated.** Uploading a file as a Purchase order only creates a *supplier order*. Stock and costs change once someone opens Orders > Supplier orders, selects it and presses **Generate invoice**. On Athenites 1000756371 (6 Nov) that step was missed: the file had been uploaded (PowerSoft refused a second upload with the same number) but nothing had changed, which the monthly check found (D-026 amendment) and Zein traced. Every other invoice had it done, so the manager knew the step, but nothing in the tool said it. The Done screen now lists it as its own step after the Purchase order ("Orders > Supplier orders: select each one and press Generate invoice. Until then nothing changes in PowerSoft"), the "Mark as uploaded" check asks "with the invoice generated?", and the Staff guide has it. The tool can't see whether it was done; the monthly check is the safety net.

**Amendment (2026-11-25): a barcode-long item code goes in as text.** Item codes went into the Excel as numbers, like in PowerSoft's own MASTER_ITEM_LIST (barcodes were always text, so PowerSoft can't turn them into scientific notation). One item has a barcode as its code: Coca-Cola 1.5L, `5449000000439` (PowerSoft can't delete it or change its code, D-031). The Purchase order for Coca-Cola 4003966640 (12 November) carried that code as a number; PowerSoft read it as `5.4490000004E012`, found no such item, and created one, with the 24 bottles of that delivery and their cost (1.80). The monthly check found it as a third "COCA COLA 1.5 LTR" in the export; Zein switched it off. *Fix:* a code of 7 digits or more (the same limit at which D-031 already treats a numeric code as a barcode, so new codes never count up from it) is written as text; every normal code stays a number, as before. *Untested at the shop:* the first Coca-Cola Purchase order with 1.5L after the update must land on `5449000000439` without a new item appearing. If PowerSoft ever refuses the text code, it says so at upload, which is better than quietly making an item. *Not a source of long codes:* the tool issues the highest normal code + 1 (1881 next), never a long one. *Alternatives considered:* write every code as text (rejected: numbers are the format proven at the shop, and PowerSoft's own files use them); a lower limit of 5 or 6 digits (no difference today, and two limits for the same idea could drift apart).

---

## D-009: Cost rules: per piece, before VAT, after discounts; free goods averaged in; price changes flagged and logged

**Status:** Accepted · 2026-10-14

**Context.** Column H (Unit Price excl. VAT) has not been kept up to date because checking every price by hand is slow, and some suppliers have quietly raised prices.

**Decision.**
- **Cost = per selling piece, excluding VAT, after all discounts.** That includes line discounts and supplier-wide discounts (e.g. ED Sport 10%, Andrikian 10%), which are stored in the supplier profile (D-005).
- **Free goods** (e.g. Andrikian "buy 2 get 1" lines with no price): add the free quantity to the item's total. Cost = total paid ÷ total pieces received, so the discount is spread over every piece.
- **Price change** (new cost ≠ master cost beyond rounding):
  - the output gets the new cost and the cell is highlighted
  - the change is written to a price-change report (item, old → new, % change, invoice)
  - the master is updated
- **Which column PowerSoft reads (confirmed).** The quantity upload reads only field 1 (B, Item Code), field 5 (F, Quantity), field 7 (**H, Unit Price excl. VAT**) and field 9 (J, Line Discount %, always 0). K ("Last Unit Price") is not read, so the tool writes the cost to H only. It is not yet known whether this upload also updates the item's stored cost in PowerSoft. A one-item test is needed; if it doesn't, cost updates need an "Upload Items" pass with "modify" ticked.
- **Costs are per supplier.** The same item can cost different amounts from different suppliers (e.g. the same chewing gum at 2.50 from one supplier and 3.10 from another). So a "price change" means a change versus *that supplier's* last price, not versus PowerSoft's single cost (see D-018).

**Reasoning.** Up-to-date costs are a free by-product once the invoice is read anyway. The report turns silent supplier price rises into something visible.

---

## D-010: Check that each invoice's lines add up to its printed total

**Status:** Accepted · 2026-10-14

**Decision.** For each invoice, recompute Σ(quantity × price − discounts) and compare it with the printed net or total (allowing for VAT and rounding). If they differ beyond a small tolerance, the whole invoice is flagged. A mismatch usually means a misread digit, a missed line, a wrong pack factor, or a discount the supplier forgot to apply (as on the latest ED Sport invoice).

**Reasoning.** It is an independent check that is almost free and catches exactly the errors that are otherwise silent: a missed row or a misread quantity.

**Amendment (2026-10-15): missing total = possibly missing page.** The tool always computes the total itself from the lines. If no printed total is found (e.g. page 2 of a long Athenites invoice was not scanned, as on the first sample), the invoice is flagged **red**: "Total not found. Were all pages scanned?". Page 2 may hold more lines, so the file may be incomplete.

**Amendment (2026-10-15): every line is checked too.** Where the invoice prints quantity, unit price and line amount, the tool checks quantity × price (+ discount) = line amount, allowing 2 cents for printed rounding. A mismatch flags that line **yellow** ("check against the paper"). This catches a misread quantity on the exact line, even when the invoice total is missing (a page wasn't scanned) or two errors cancel out in the total. Every sample supplier prints all three numbers.

---

## D-011: Flag, don't guess: colour-coded cells plus a run report; new items are always red

**Status:** Accepted · 2026-10-14

**Decision.**
- **Yellow:** check against the paper. Low DI confidence, or a fuzzy match.
- **Orange:** cost changed (D-009).
- **Red:** do not upload; contact Zein. Unmatched product, **any new item** (even with a retail price filled in), unknown pack factor, or invoice total mismatch.

**Why new items are always red.** Item Codes are permanent (D-007). If the tool wrongly decides an existing product is "new", uploading it creates a duplicate item that can never be deleted, only repurposed. A human must confirm every new item before it reaches PowerSoft.

Each run also writes a short report (Excel or text) listing every flag in plain language. A clean file has no colours.

**Alternatives considered.**
- *Separate "review" sheet only.* Rejected: staff look at the main sheet, so the flag must be on the cell itself.

**Reasoning.** Staff aren't expected to fix anything, only to recognise "red = call Zein", "yellow/orange = compare with the paper". PowerSoft accepts files with coloured cells (confirmed by Zein 2026-10-15: highlighted files have been uploaded before). Cell comments (hover notes) are still to be checked on the first test upload.

**Update (2026-10-15):** D-022 turned flags into questions. Yellow and red issues are now asked in the review window before any Excel exists, so an uploadable file normally has no yellow or red. Orange (cost changed) stays as a cell colour with a comment, and every flag still appears in Zein's run report (`data/reports/`).

**Amendment (2026-10-19): new items are red again.** The D-022 rework (flags become questions) dropped this by accident: an uploadable file had no red at all. Zein noticed it in the final test. A new item issued on this invoice now has its whole row red, with the comment "NEW item: check the name, barcode, price, category and brand before uploading". *Why:* a new item is the one row that creates something in PowerSoft rather than adding stock, so whoever uploads should look at it. Items issued on an earlier invoice are not red again.

---

## D-012: Unknown products become new item rows with the next item code; retail price left for a human

**Status:** Accepted · 2026-10-14

**Context.** New products are created in PowerSoft by uploading an Excel row with a new Item Code. Codes are arbitrary unique strings (letters are allowed; gaps don't matter). By convention they are numeric and sequential. The highest in PowerSoft is **1633** per the 2026-10-14 export (staff jumped from 1452 to 1553 at some point). On upload, PowerSoft only reads new codes, unless "modify items" is ticked, which overwrites existing items. The tool must therefore never require that tick.

**Decision.** When an invoice line matches nothing (after D-006):
- create a full row with Item Code = highest known + 1, filled from the invoice (description, barcode, supplier code/name, cost, VAT %)
- fill in a **suggested category** (from the most similar existing item; see the D-006 amendment), flagged for checking
- leave **Retail price empty** (PowerSoft accepts a blank, but then asks the cashier for a price at every sale, which is only meant for things like printing)
- the whole row is **red** (D-011)

**Fields PowerSoft's "Upload Items" reads** (field numbers start at 0 = column A):
| Field | Column | Meaning |
|---|---|---|
| 1 | B | Item Code |
| 3 | D | Barcode |
| 4 | E | Description |
| 6 | G | Unit of Measure (always PCS) |
| 7 | H | Unit Price excl. VAT (cost) |
| 11 | L | Retail price incl. VAT |
| 12, 13 | M, N | Category code, name |
| 14, 15 | O, P | Department code, name (unused) |
| 16, 17 | Q, R | Supplier code, name |
| 18 | S | Brand (optional) |
| 19 | T | VAT as a plain number: 0, 5 or 19 |

The import mapping was set up by PowerSoft and can be changed if a better template is ever needed.

**How it is uploaded (confirmed by Zein).** The same output file serves both of PowerSoft's import destinations, in this order:
1. **Upload Items:** reads item details and skips every Item Code that already exists, so only the new rows are added. It ignores quantity.
2. **Upload invoice (quantities):** run only after step 1. It fails for the *whole* file if any Item Code is unknown.

No separate new-items file is needed.

**Avoiding double-issued codes.** The tool keeps a small ledger of codes it has handed out. The next code is max(highest code in the PowerSoft export, highest code in the ledger) + 1, so a code that was issued but never uploaded is simply skipped. Gaps are harmless.

**Reasoning.** It mirrors exactly what Zein does by hand. Leaving the retail price to a human keeps pricing decisions out of the tool.


**Amendment (2026-10-16): codes stay sequential; the new-item form never asks for a cost.**
- *Codes.* The full review found a risk: if staff create an item by hand in PowerSoft between exports, the tool can issue the same code for a different product. "Upload Items" then skips the tool's row, and the quantity upload adds the stock to the hand-made item. A separate range for the tool (5000+, or a letter prefix) was considered and **rejected by Zein**: it would let the same product be created twice under two codes, and PowerSoft drops the barcode of the second one, which is worse than a visible clash. Instead, once the tool is live, **staff never create items by hand**; new items only come through the tool, and anything odd goes to Zein. The PowerSoft API, if it is affordable, would remove the risk entirely (the tool could read live codes and create items itself). Zein is asking PowerSoft about it.
- *Cost.* Staff never type a cost. It is the invoice amount per piece (line amount / quantity / "how many do you sell from 1 unit"), averaged over every line of that product. *Why:* hand-typed costs are how VAT-inclusive costs got into PowerSoft (1634-1637). The form shows the cost per piece as staff type, and refuses a selling price at or below it, which also catches a wrong "how many" answer (a 3-pack priced as one bar).
- *Barcode.* Pre-filled from the invoice line and editable. Every item must have a barcode: if a single piece has none, the pack's barcode is used and Zein can remove it in PowerSoft later.

**Amendment (2026-10-19): the form steers staff away from duplicate packs.** *Context:* a staff member created "Kinder Bueno White T3" as a new item although 1372 (one Kinder Bueno White bar) already existed. The invoice's barcode was pre-filled, and it was the 3-pack's.
- *Already stocked.* When "how many do you sell from 1 unit" is more than 1, the form lists up to 3 items we already sell with a similar name (only those within 8 points of the best match), each with a "Use this one" button. That answers the question exactly like picking the item from the search list, so the normal pack-size check follows.
- *Barcode no longer pre-filled* (replaces the 2026-10-16 barcode point). The box starts empty with the hint "Scan it from the item itself, not from the invoice". The invoice barcode is shown beside it with a "Use invoice barcode" button, which first asks "Look at ONE piece in your hand. Is this number printed on it?" A barcode staff scanned on the previous screen is still filled in, because that one came from the item.
- *Name hint.* The name box is labelled "Name of ONE piece (not the pack)". Zein tells staff this means the unit we sell in.
- *Alternatives.* Keep pre-filling and only add a hint: rejected, because a filled-in box looks already checked and gets accepted. No invoice barcode at all: rejected, because items with no barcode of their own still need one (see above).
- *Why:* a duplicate item splits stock across two codes, and PowerSoft drops the barcode of the second one. One extra click for a real new item is cheaper than cleaning up a duplicate.

**Amendment (2026-10-19): new items get a brand, and a supplier code is checked.**
- *Brand, filled in by the tool.* Every stocked item in PowerSoft has a brand (357 in use), and new items had none. Nothing in the shop uses the brand, so Zein doesn't want staff asked: the tool fills it in. If the name starts with a brand we already use, that brand (KINDER BUENO… → KINDER; the longest wins, so 7UP ZERO before 7UP); otherwise the name's first word (TOBLERONE MILK 100G → TOBLERONE). *Alternatives:* a required brand box for staff (tried the same day, dropped as padding for a field nobody uses); a similar item's brand (rejected: for Toblerone the most similar item is an ION bar).
- *Supplier code.* A new item takes the invoice's supplier, with its code from `suppliers.xlsx`. Every real supplier profile has one (checked 2026-10-19). If a profile's supplier ever has no code, Zein's report says so at once, and a new item from it gets its supplier cells marked red with the reason. The made-up demo supplier is the only one without a code, on purpose.
- Existing items keep PowerSoft's supplier and brand: the tool never edits item data (D-018).

---

## D-013: Out of scope: handwritten invoices (ED Sport, Aristidou), automatic upload; every input PDF is treated as an invoice

**Status:** Accepted · 2026-10-14 · amended 2026-10-15

**Decision.** The tool does not handle:
- **credit notes/returns.** Staff never put them in `input/`; returns are edited by hand in PowerSoft, which has no Excel upload for them. The tool therefore **assumes every page is an invoice** and does no credit-note detection. (Pambos and Rainbow print "Credit Invoice", meaning *sold on credit*, so detecting the word "credit" would have been wrong anyway.)
- **handwritten invoices:**
  - **ED Sport:** rare, and the names can't be matched without seeing the stock.
  - **Aristidou (Aqua water):** set aside for now. It is a pre-printed form with handwritten quantities, almost always the same two items, so it is faster for staff to do by hand than for the tool to read it.
- **PowerSoft upload or API** (D-001).

**On probation: Asian Food Market.** A thermal till receipt with shortened names and no barcodes, which can group flavours into one line (e.g. "Bulldog"). It stays in scope until Zein checks with staff whether lines are reliable enough. If not, it joins the list above.

**Amendment (2026-10-15):** Asian Food Market is entered by hand for now; it is listed as "enter by hand" in the run. To be revisited and tested once everything else is done.

When the tool recognises an out-of-scope supplier, it skips the page and says so in the report ("Aristidou: please enter by hand") instead of failing.

**Amendment (2026-10-27):** Asian Food Market now sends a printed A4 order invoice with barcodes, which the tool reads (D-030). Their till receipt, if one still comes, stays "enter by hand".

**Reasoning.** Each one adds a lot of complexity for very little volume. Excluding them keeps the core reliable.

---

## D-014: Real shop data stays local and git-ignored; anything public is synthetic

**Status:** Accepted · 2026-10-14

**Decision.**
- All real data lives under `data/`, which is git-ignored:
  - `powersoft/`: item export, code tables, master item list
  - `reference/`: legacy supplier lists (from the deleted per-supplier Excels)
  - `samples/`: real invoices
  - later: mappings and logs

  The old UPSTAIRS sheet (previous owner's stock, never re-ordered) was deleted. Its codes (1123–1178) are all below the current maximum, so removing it can't cause a code collision.
- `input/` and `output/` contents are git-ignored too.
- Azure keys live in `.env` (git-ignored); `.env.example` is the committed template.
- Anything shown publicly (README, tests, demo) uses anonymised or synthetic invoices and Excels.
- The GitHub repo starts private.

**Reasoning.** The repo is meant to become a public portfolio piece. Supplier prices and invoices are commercially sensitive.

---

## D-015: Supplier rollout order: Athenites first, then cigarette suppliers, then the rest

**Status:** Accepted · 2026-10-14

**Context.** Athenites is the biggest and most frequent supplier (cheaper than buying direct). The cigarette suppliers (Cassandra, Cosmos, Fereos) are next by volume. 99% accuracy elsewhere is acceptable if Athenites is 100%.

**Decision.** Supplier profiles, tests and accuracy work are prioritised in that order. Athenites gets the strictest settings: higher match thresholds, and anything below "certain" is flagged.

**Note (updated 2026-10-15).** One Athenites sample is in `data/samples/` (49 lines). Its second page, which holds the totals, is being re-scanned. Zein says Athenites invoices don't vary in layout, so one sample is enough to start, and more will be collected for evaluation.

---

## D-016: Python 3.12 + uv, src layout; runs from the Deep Freeze ThawSpace drive

**Status:** Accepted · 2026-10-14

**Shop PC storage.** C: may be frozen by Deep Freeze, which undoes every change on restart. The tool, its data (masters, mappings, logs) and the `input/`/`output/` folders live on the ThawSpace drive, where the master Excels already sit. Nothing the tool needs to keep may be written to C:.

**Decision.** Python 3.12, with dependencies managed by `uv` (as in Shop Assistant) and code in `src/invoice_automation/`. Expected libraries:
- `openpyxl`: read and write Excel while keeping formatting
- `pymupdf`: split PDFs and render pages
- `azure-ai-documentintelligence`: the official DI SDK
- `rapidfuzz`: fuzzy matching

How it gets onto the shop PC (bundled `.exe` vs. uv + launcher script) is decided when we reach deployment. Either way it lives on the ThawSpace drive. *Decided in D-023: uv + launchers.*

**Libraries actually used (2026-10-15):** the four above plus `python-dotenv` (reads `.env`), `pillow` (line pictures in the window), `tkinter` (the window; comes with Python) and `pytest` (tests).

---

## D-017: Two-stage output: `To Check` → `Uploaded`; masters and mappings only change once a file is marked uploaded

**Status:** Rejected · 2026-10-14. Zein: staff will forget to move files, and a forgotten move must never break the system. The problem it solved is handled by D-018 instead.

**Context.** The tool learns from each run: new items, price changes, and confirmed product matches. If it writes those to the masters as soon as it produces an output, an output that is never uploaded (forgotten, or rejected because of a red flag) leaves the masters out of sync with PowerSoft. For example, an item would exist in the Excel but not in the system.

**Decision.**
```
output/
  1 - To Check/   ← the tool writes new files here
  2 - Uploaded/   ← staff move a file here after uploading it to PowerSoft
```
- The tool **stages** every change (new items, cost changes, new mappings) alongside each output file. Nothing touches the masters yet.
- At the start of every run, the tool first processes `2 - Uploaded/`. It commits each file's staged changes to the masters and the mapping, then archives the file and its matching scan.
- The commit reads the file **as it is in `Uploaded/`**. If Zein corrected a wrong match or quantity before uploading, the correction is what gets learned.
- A new item that is still waiting in `To Check/` reserves its Item Code. Later runs match against it and don't hand out the same code twice.

**Alternatives considered.**
- *Write to the masters immediately.* Simplest, but creates the out-of-sync problem above.
- *An "Approve" button or second launcher.* Moving a file between two folders is already the approval, with nothing new to learn.
- *Never write back automatically (Zein updates the masters).* Safest, but the tool would never learn, so the same items and prices would be flagged every week.

**Reasoning.** "I've uploaded this" is the one moment the masters and PowerSoft are known to agree, so it is the right moment to commit. It costs staff one drag-and-drop per file. They already open the folder to check the file, so it fits how they work.

---

## D-018: The PowerSoft item export is the catalogue; one supplier-items table replaces the 23 masters; no approval step

**Status:** Accepted · 2026-10-14 (supersedes D-007; amended on point 4, new items, see below)

**Context.** Zein exported PowerSoft's full item list (1,525 items) on 2026-10-14. Compared with the 23 master Excels:
- **194 PowerSoft items are in no master.** That includes ~190 added since the masters were last copied (codes up to **1633**, not 1421).
- **14 master codes don't exist in PowerSoft at all.**
- **6 master codes point to a different product in PowerSoft.** For example, Agrotis master 1024 is "SELECT SQUARED EXERCISE BOOK A4", but PowerSoft 1024 is "SMOKING BROWN REGULAR PAPER X 50". Uploading the Agrotis Excel would have added stock to the wrong item.
- **190 barcodes and 167 descriptions differ.** PowerSoft is right for barcodes (edited there when packaging changes). Most description differences are the master using the **supplier's own invoice wording** (e.g. Athenites `7DAYS SGL CROIS/COCOA VAN/70GR`), which is valuable matching data.
- **Costs differ per supplier for the same item** (e.g. 2.50 from one supplier, 3.10 from another). PowerSoft stores only one cost.

Zein's rule: **PowerSoft is the truth** (except perhaps cost). Staff, not Zein, now maintain the Excels, so the copies will keep drifting.

Zein also rejected D-017: staff must not have any step they can forget.

**Decision.**
1. **Catalogue = the latest PowerSoft export**, dropped into `data/powersoft/`. The tool reads item identity from it: code, description, barcode, VAT, category, home supplier. The tool **never edits item data itself**. To refresh, drop in a new export. Zein can do this remotely, as he did today. The run report warns if the export is more than N days old.
2. **One supplier-items table** (`data/supplier_items.xlsx`) replaces the 23 masters. One row per (supplier, item) holds:
   - the supplier's own description and code/barcode for it (the learned mapping, D-006)
   - pack factor (D-005)
   - that supplier's last cost and date (D-009)
   - match status (trusted / provisional)

   It is seeded once from `data/reference/legacy_supplier_lists.xlsx`, which was extracted from the old masters before they were deleted.
3. **Output files are generated from the catalogue** using the 20-column template, with only the invoiced rows. There is no "copy the master and delete zero rows" step.
4. **No approval step; staff only use `input/` and `output/`.** Each kind of learning has its own safe rule:
   - **Costs:** the invoice is the truth whether or not it gets uploaded, so the supplier's last cost updates immediately.
   - **Barcode matches:** certain, so they are learned immediately.
   - **Fuzzy matches:** stored as *provisional* (still yellow on later invoices). They are promoted to *trusted* when the invoice they came from passes the total check (D-010) **and** the implied per-piece cost is within ±15% of the item's known cost, or when Zein confirms them.
   - **New items:** red the **first** time (D-011). The tool then adds the item to its own *local additions* list, which is merged on top of the export, so later invoices match it without Zein having to re-export. When a fresh export contains the code, the local entry is dropped. (Amended: Zein doesn't want to re-export for every new item.) The code ledger (D-012) means a never-uploaded item can't cause a clash.
   - **Duplicate scans:** the tool keeps a log of processed invoices (supplier + invoice number). If the same invoice is dropped in twice, it is flagged red instead of producing a second file that would double the stock.
5. **Invoices also correct item details.** When an invoice disagrees with the catalogue on more than cost, the run report lists it as a suggested PowerSoft fix (e.g. a different supplier, VAT rate or barcode). The tool doesn't edit item data itself (point 1). Many details in PowerSoft were entered by hand and may be wrong; the invoice is the truth.
6. **Manual fallback.** For invoices the tool skips (handwritten, credit notes), it can regenerate a classic per-supplier blank Excel from the catalogue on request, so staff never work from a stale copy.

**Alternatives considered.**
- *Fix the 23 masters and keep them as the catalogue (D-007).* Rejected: they are copies of PowerSoft maintained by hand in 23 places, and they have already drifted badly. They would drift again.
- *Two-stage approval folders (D-017).* Rejected by Zein: it relies on staff remembering a step.
- *SQLite database instead of an Excel table.* Sturdier, but Zein couldn't open and read it as easily. Excel keeps everything inspectable. (Columns are stored as text, so barcodes with leading zeros survive; the tool shows a readable error if the file is open in Excel while it runs.)

**Reasoning.** It removes the drift problem rather than cleaning it up once. Every piece of state has exactly one owner:
- PowerSoft owns what an item *is*.
- The supplier-items table owns what the tool has *learned* about suppliers.
- Invoices own *costs*.

That is what lets the human approval step go away without risk.

---

## D-019: One-off PowerSoft cleanup via a reviewed "modify items" upload, before building the tool

**Status:** Accepted · 2026-10-14

**Context.** D-018 makes PowerSoft the catalogue, so PowerSoft's own data quality now matters. Every item in the 2026-10-14 export was reviewed (1,525). Problems found:
- truncated brands (`G.`, `OLD`, `PALL`)
- wrong brands (Korean noodles under HEINEKEN, Doritos under LAYS)
- wrong categories (tortillas, oil and cereal under "Ice Cream"; USB cables under "Cleaning")
- 5% VAT on some beers and wines
- suppliers assigned at random to recent items
- typos

The export also **drops `& ' % ( )` from names and rounds costs**, so re-uploading it unchanged would damage good data.

**Decision.** Build a fix file in the 20-column template, for Zein to upload once with "modify items" ticked:
- Names: punctuation restored from the old Excels, whitespace normalised, Greek look-alike letters replaced, typos fixed.
- Brands: rebuilt from the item name.
- Categories, VAT and suppliers: corrected only where the item is inconsistent with every similar item. VAT and supplier changes are marked "PLEASE CONFIRM".
- Costs: the more precise value from the old Excels is kept where it rounds to the export's value.
- Excluded: service items (Smoov, printing, cafeteria, plastic bag), non-storable pack items, and junk/test items. Excluded items are not in the file, so "modify" leaves them untouched.
- Prices: retail prices and costs are never changed. Anomalies (price below cost, duplicates) are listed for Zein instead.

Outputs (git-ignored, `data/powersoft_fix/`, deleted after the upload on 2026-10-14):
- `CHANGED_ITEMS_ONLY.xlsx`: recommended for upload
- `ALL_ITEMS_FIXED.xlsx`
- `REVIEW_CHANGES.xlsx`: every change with its reason, plus flags and exclusions

**Alternatives considered.**
- *Fix by hand in PowerSoft.* Hundreds of edits. Slow and error-prone.
- *Upload the full file.* It would rewrite 1,000+ unchanged items with export-rounded values, for no benefit. The changed-only file limits the blast radius.

**Zein's answers (2026-10-14).**
- `&` and `'` are stored in PowerSoft: every item was created by Excel upload, so the export is what strips them.
- Service items (Smoov, printing, cafeteria, plastic bag) and multipacks stay excluded.
- Items added after the masters (codes 1422+) were entered by a new staff member and are the most error-prone. They may be corrected at discretion, with **Athenites as the default supplier** when the real one is unclear (it may later turn out to be, e.g., Andrikian; invoices will settle it, see D-018 point 5).
- Palestina drinks go under the same supplier as Almarai (FINERICO).
- Brand is low priority; categories are internal to the shop.

**Safety.** Test-upload 2–3 rows first and check them in PowerSoft:
- Did `&` and `'` survive?
- Are any extra barcodes on the item kept? (The template has only one barcode column.)
- Are cost and retail price unchanged?

**Result (verified against the 2026-10-14 CSV export).**
- Applied: names, brands, categories, suppliers and the retail price fix.
- Not applied: **VAT**. "Upload Items" with modify does not change the VAT of existing items. The 11 VAT corrections are being made by hand, so VAT fixes always need a manual step in PowerSoft.
- Removed: the old per-supplier masters, replaced by `data/powersoft/MASTER_ITEM_LIST.xlsx` and `data/reference/legacy_supplier_lists.xlsx`.

**Correction (2026-10-14).** It is PowerSoft itself, not the export, that strips `& ' % ( )` from item names on save (the uploaded names with `&`/`'` came back without them). Costs are stored to 2 decimals. So the export is an exact copy of what PowerSoft holds. Two consequences for the tool:
- When matching names, the tool must ignore those characters on both sides.
- Rows it writes don't need them.

The 11 VAT corrections were made by hand and verified in the second 2026-10-14 export. `MASTER_ITEM_LIST.xlsx` is rebuilt from that export exactly as exported.

---

## D-020: Athenites profile: barcode = purchase unit, VAT-inclusive amounts, pack factor learned per barcode

**Status:** Accepted · 2026-10-15

**Context.** Shop staff collect Athenites orders in person. Athenites prepares the order, but it goes through their normal checkout till, so the invoice is the same till printout any customer gets. A check of the first sample (49 lines) against the PowerSoft catalogue found:
- **38 of 49 barcodes match a PowerSoft item exactly.** All 11 that don't are multipacks: Monster and Hell cases, Schweppes 6-packs, Perrier 4-packs, Kinder 3-packs.
- **The printed barcode is whatever the Athenites cashier scanned.** If their system has the pack barcode, they scan the pack. If not, they scan one piece and multiply. So the same product can arrive either way: Monster Zero came as 24 single cans, while two other Monster products came as cases on the same invoice.
- **Prices and line amounts include VAT.** VAT is a letter code: B = 5%, D = 19% (checked against the catalogue on every matched line).
- **There is a discount column per line.**
- **The printed unit price is rounded.** For one line, 8 × 4.85 = 38.80, but the line says 38.79.
- **The till doesn't merge repeat scans.** If a cashier scans an item, then something else, then the first item again, it prints two lines.
- Most item names in PowerSoft were originally copied from Athenites invoices, so names usually match word for word.
- Several newer items have Athenites' VAT-inclusive price stored as their cost, because staff didn't realise the invoice includes VAT.

**Decision.**
- **Unit:** the printed barcode identifies the purchase unit. The supplier-items table (D-018) stores (Athenites, barcode) → (Item Code, pack factor). The same barcode always means the same pack, so each barcode is learned once.
- **Cost per piece** = line amount ÷ quantity ÷ pack factor ÷ (1 + VAT rate). This uses the line amount, which is already net of the line discount, and never the printed unit price.
- **VAT letters** map to rates in the supplier profile (B = 5%, D = 19%). An unknown letter is flagged red.
- **Lines with the same barcode are summed** before output.
- **Pack-factor suggestion** for a barcode not yet learned: divide the cost per invoice unit (before VAT) by the item's known cost per piece.
  - Within ±10% of a common pack size (3, 4, 6, 9, 12, 24) → that size is suggested, **yellow**. (3 added 2026-10-15: Kinder Bueno comes in 3-packs and is sold as single bars.)
  - Any other whole number (e.g. 13) → suggested, **red**.
  - Not near a whole number → **red**, with no suggestion.

  Zein confirms each one once, and it is then remembered. The list of common sizes grows with confirmed factors.
- **Matching** for a barcode not yet learned:
  - an exact barcode match against PowerSoft first
  - otherwise a fuzzy name match against Athenites' own past wording (legacy lists, then learned descriptions), then against the whole catalogue
  - always with the strict Athenites thresholds of D-015
  - always resolving to the storable item (D-005 amendment)
- **Existing VAT-inclusive costs** are corrected by normal D-009 price-change handling: they show orange on the first run and appear in the price-change report.

**Alternatives considered.**
- *Read the pack size from the name ("T48", "X3", "19X165GR").* Unreliable: Duplo "T48" and Pringles "19X165GR" are billed per piece, while Kinder Delice "T10" is billed per box.
- *Add the case barcodes to PowerSoft as extra barcodes on the single item.* Rejected by Zein: a cashier scanning a case would sell it for the price of one piece.
- *Rely on Zein's memory of pack sizes.* That's how it's done today. The price-ratio check is the same method Zein uses to double-check without going to the storeroom, now done automatically.

**Amendment (2026-10-16): exact barcode matches are price-checked too.** The first rehearsal turned up PowerSoft item 310 (Chupa Chups, sold and costed as one lollipop at 0.20) holding the barcode of the bag of 10. An exact barcode match was taken as 1 piece without a check, so 6 bags became 6 lollipops at 2.00 each. Now, if a barcode-matched line costs **1.5× or more** the item's known cost, the pack-size question is asked as for any other line. Below 1.5× it stays 1 piece and the difference goes to the price-change report (D-009), so out-of-date or VAT-inclusive costs don't add questions. *Why 1.5×:* the smallest real pack is 2, and a genuine price change is very unlikely to be +50%.

**Reasoning.** It turns the riskiest error (one case entered as one can) into a fact learned once per barcode, with an independent check from price. Using the line amount handles discounts and rounding in one go.


**Amendment (2026-10-16): pack suggestions check both known costs, and learned sizes are re-checked.** From the rehearsal and the full review:
- *Two references.* The price is compared with this supplier's last cost **and** PowerSoft's cost. A promotion on the last invoice (a can on offer at 0.70 instead of 0.85 made a case of 24 look like 29) or an out-of-date PowerSoft cost only spoils one of them.
- *Which size is suggested.* Within 10% of 1 piece: 1, no question. Within **1%** of a whole number: that number (13.0x is 13). Otherwise a normal size (3, 4, 6, 9, 12, 24) within 10% (25.5x suggests 24, not 26). Otherwise the nearest whole number in red, or no suggestion. The 1% band allows for PowerSoft keeping costs to 2 decimals (about 0.6% rounding). Every suggestion is still a question: staff count the box.
- *Learned sizes are checked by price too* (Zein: "anything that can be checked should be checked"). If the price no longer fits the learned size against either known cost (outside 1.5x either way: the supplier changed the box from 24 to 12, or the first answer was wrong), the question comes back with "Last time 1 unit was 24 pieces, but the price has changed a lot", and the new answer replaces the old one.

**Amendment (2026-11-02): a line priced like one piece suggests 1, and a typed size is checked against the price.** On invoice 1000754300, Athenites sold 24 single cans of Monster Lando Norris at 0.99 each (0.83 before VAT). Staff matched it to MONSTER ZERO CAN 500ML, whose PowerSoft cost is 0.99. The price was 0.84x one can: not within 10% of 1, and nowhere near a pack size, so the question came with no suggestion, only an empty "How many pieces in 1 unit?" box. Staff thought of the box of 24 on the shelf and typed 24, so 24 cans went in as 576 at 0.026 each. Staff caught it and fixed the Excel by hand, but the wrong answer was learned with a "last cost" of 0.026. Against that cost, 24 per unit looks right, so the re-check would have let it through again.
- *A price of up to 1.5x one piece suggests 1* ("1 unit = 1 piece? (24 units = 24 pieces)", YES/NO), yellow. Below 0.9x it is an old or VAT-inclusive cost, not a fraction of a piece. Between 1.1x and 1.5x it is still more likely a price change than a pack of 2. It is still a question: staff can press NO.
- *A typed size is checked against the price.* If it makes one piece cost more than 1.5x away from both known costs (the same band as the re-check of learned sizes), staff see "With 24 pieces in 1 unit, one piece would cost 0.03, but we usually pay about 0.99. Count again. If 24 is right, press OK again." Pressing OK again with the same number keeps it, because PowerSoft's cost is sometimes wrong (the Heineken can, D-020 rehearsal).
- *Alternatives considered.* Refuse a size the price doesn't support: rejected, because then a wrong PowerSoft cost would block staff with no way forward. Show the unit price on every pack question: it adds a number staff would have to compare in their heads; the check does the sum for them, and only speaks up when the answer looks wrong.
- *Reasoning.* The mistake was reasonable: the question asked about a "unit" while the shelf shows a box. A suggestion of 1 turns the question into a yes/no on the right answer, and the price check catches the slip when staff type anyway. Both use numbers the tool already has.

---

## D-021: Use `prebuilt-layout` only; the supplier profile interprets the table

**Status:** Accepted · 2026-10-15 (resolves the open model question in D-003)

**Context.** D-003 left open which Document Intelligence (DI) model to use. A test (`scripts/di_spike.py`) ran both candidates on the Athenites sample and compared them with a hand transcription of all 49 lines:
- **`prebuilt-layout`:** 49/49 rows, and all 147 quantities, amounts and barcodes correct.
  - Cell confidence (the weakest word in the cell) was 0.98 or higher on every number.
  - The only low scores were the two cells crossed by a pen stroke (0.149 and 0.767).
  - Pen ticks were read as checkboxes (`:selected:`) and added to descriptions.
- **`prebuilt-invoice`:**
  - missed 3 barcodes and added an empty row
  - scored correct values at about 0.3, so its confidence can't separate right from wrong
  - read the supplier name from the Greek logo
  - did get the invoice number and date right

**Decision.**
- Each page is analysed **once, with `prebuilt-layout`**.
- The supplier profile (D-005) says which printed column means what (by header text) and where the invoice number, date and total are.
- Cell confidence = the lowest confidence of the words in the cell. Below a threshold (to be set from more samples; around 0.9 for Athenites) → yellow (D-011).
- Checkbox text (`:selected:`, `:unselected:`) is removed from every cell.
- The supplier is identified from the page text (name, VAT number), not from a model field.
- `prebuilt-invoice` isn't used. A custom model stays an option for a supplier where layout plus a profile turns out to be insufficient.
- Every DI response is cached on disk by file content, page and model, so re-processing or re-testing a scan costs no pages.

**Alternatives considered.**
- *`prebuilt-invoice` for the header plus `prebuilt-layout` for the lines (the earlier expectation in D-003).* It doubles page usage for two header fields that layout's text already contains, and its supplier detection was worse.
- *`prebuilt-invoice` alone.* Lost data, and its confidence scores are unusable for flagging.
- *Custom extraction model.* Needs about 5 labelled samples per layout and adds training and upkeep. It isn't needed while layout reads everything correctly.

**Reasoning.** Layout reads what's printed and makes no guesses, and its confidence actually goes down on damaged cells. Interpreting columns in our own code keeps every supplier's rules visible and testable. One request per page also halves free-tier usage.

**Amendment (2026-10-15): arithmetic beats confidence.** When a line's own arithmetic checks out (quantity × price = line amount, D-010 amendment), those numbers are treated as correctly read whatever their confidence score, and get no "hard to read" flag. Confidence is only used for numbers no check covers (e.g. Cassandra's FACT column). Barcodes are vouched for by their check digit and names go through matching, so neither gets a confidence flag.

*Why:* on Cassandra, confidence put about 40 yellow flags on cells that were all correct (product names, `0`s in the SUB column). A passing check means all three numbers were read correctly: for it to pass with wrong numbers, the misreads would have to cancel out exactly, which is practically impossible. So the check is a far stronger signal than any single cell's score.

**Amendment (2026-10-25): what the first week at the shop showed.** Staff ran about a dozen real invoices (21–24 October). Fixes to how pages are read:
- *Pambos: a VAT rate read one column to the left.* On some rows the scanner put the "19" into the Discount column, leaving VAT empty. An unreadable VAT rate goes to Zein, so the invoice sat in "Waiting for Zein". When VAT is empty and the line adds up with no discount, the number in Discount is taken as the VAT. The arithmetic proves it, so a real discount is never mistaken for VAT.
- *Athenites: a total of 0.00.* With no discounts, the discount line is printed as "0.00", where the pattern expected a minus sign, so 0.00 was read as the total and staff had to type it. The pattern now takes an optional sign.
- *Agrotis: its total is now read* ("Σύνολο / Total : EUR" and the amount); until now staff typed it every time.
- *Cassandra: a scan that cuts off the logo.* Such a page wasn't recognised and was listed as "enter by hand". Cassandra's VAT number, printed under the logo, now identifies it too.
- *Each was checked on all 30 sample scans:* only these invoices changed, and each now adds up to its printed total.

**Amendment (2026-10-27): Pambos, a description read into the row above.** On invoice IN2600006599 the scanner put GKSPOD11's barcode and name into GKSPOD9's description cell ("GB POD BANANA ICE 9 *10pcs 6979193577153 GB POD STRAWBERRY WATERMELON 11"), leaving GKSPOD11's row with only "*10pcs". With no barcode and no real name, staff picked the nearest pod, 1569 Strawberry Ice 24: 30 Watermelon 11 pods went into PowerSoft as Strawberry Ice, and that answer was learned under Pambos' code GKSPOD11. Quantities and costs were right (every pod line was 1 per unit). *Fix:* when a Pambos description holds a second barcode and the next line has none, that barcode and the words after it go back to the next line. Pambos lines are now also marked as counting single pieces, so a name saying "*10pcs" can never be multiplied (D-005 amendment). Zein deletes the learned GKSPOD11 -> 1569 row (D-026). The other Pambos samples read as before.

---

**Amendment (2026-11-12): a header the scanner merged or missed no longer crashes a profile.** On Pambos IN2600007050 (11 November) both discount columns were empty, and the scanner read their headers as one column, "Disc % Discount". The Pambos profile asked for the "Discount" column, which wasn't there, and the tool crashed on that scan in every run (D-032 kept it on Zein's list and let the other invoices through). *Fix, for every supplier:* the table reader now gives every row every column the profile names; a column whose header wasn't found is empty. An empty cell is something every profile already handles, because cells are blank on the paper all the time, and the line and total checks still apply, so the worst case is a "type the numbers" question, never a crash. *A second effect, Pambos only:* with the two columns merged, the line table had 7 columns, the same as the summary box under it (Subtotal, VAT, Total), which was then read as more lines (a table with the same number of columns and no header continues the line table, for Cosmos). Every Pambos item row has Pambos' one-word code (GKSPOD9, CRYSTALVAPE14); a row without one is not an item row. Before, the line table had 8 columns and the box 7, so the two were never confused: that was luck, not a rule. *Checked:* all 38 scans from the shop replayed on its own data before and after; only this invoice and the Fereos one (D-005 amendment) changed. *Alternatives considered:* fix only Pambos' discount column (rejected: any supplier's empty columns can be merged the same way); stop reading a continuation table on the same page (rejected: Cosmos prints two pages on one sheet, which is why continuation tables exist).

**Amendment (2026-11-25): a continuation table must start with an item line.** The luck above ran out for Rainbow: on IN10012045 (12 November, scanned on 16 and again on 22 November) a ticked box and a balance in the ageing analysis gave the summary box 8 columns, the same as the line table, so it was read as a third line, with the net goods value (62.18) as its VAT rate. Both scans waited for Zein ("VAT rate '62.18' could not be read"); the two real lines were read right and add up to the printed total. Every other Rainbow scan has a 7-column box. *Fix, for every supplier:* a later table with no header continues the line table only if its first row prints at least two numbers, as every item line does (a quantity and an amount). A summary box starts with a title row ('Customer Balances | VAT Analysis | Invoice Summary' on Pambos, 'TOTAL ITEMS: 2' on Rainbow), which has none. Cosmos' real continuations start with an item line (5 or more numbers). *Checked:* the 55 shop scans replayed on the shop's own data before and after: only the two Rainbow IN10012045 scans changed (now 2 lines, no questions); a survey of every cached page showed the only tables glued on before were Cosmos' continuations and these summary boxes. Both scans go back to staff by themselves after the update (D-032); the second then gets "This invoice was already done". *Alternatives considered:* a Rainbow rule like Pambos' item code (rejected: a second supplier with the same problem means the rule, not the profile, is wrong; Rainbow's code column even read '234.00' here); anchor on the profile's `REQUIRED` column holding a number (rejected: for Pambos it's the item code, for Cosmos the barcode, for Agrotis the unit, all text); stop at a row starting with 'TOTAL' (rejected: Pambos' box starts with 'Customer Balances', and other suppliers word it differently).

**Amendment (2026-12-08): a misread VAT header on Cosmos.** On Cosmos 72100058756 (2 December) the scanner read the 'Φ.Π.Α' header as 'c.n.A'. The profile looked for 'Φ.Π.Α' or 'VAT', found no VAT column, read every line's VAT as empty, and the invoice went to Zein ("VAT rate '' could not be read"); every number on the lines was read right. Φ and Π have no Latin look-alike, so they are the letters the scanner swaps (Fereos' profile already accepted 'D.N.A' for the same reason). *Fix:* Cosmos' VAT header also matches any letter, dot, N or Π, dot, A. No other Cosmos header has that shape ('M.M' is the only other dotted one). *Checked:* the 6 Cosmos pages in the shop's queue replayed with the old and new pattern: only this invoice changed, now 9 lines at 19% adding up to the printed 805.29, no questions. It goes back to staff by itself after the update (D-032). *Alternative considered:* find the VAT column by position (rejected: positions shift when the scanner merges columns, the D-021 amendment above; headers stay the anchor, matched loosely enough to survive a misread letter).

**Amendment (2026-12-16): accents in headers, and columns left outside the table.** Two Cosmos invoices of 16 December waited for Zein, for two different reasons.
- *72100058914: every product name was lost.* The scanner read the 'ΠΡΟΙΟΝ' header as 'ΠΡΟΪΟΝ', with dots on the iota, so the product column wasn't recognised. Eight of the 9 lines were still found by barcode. On the ninth (Old Holborn filter tips 54s, item 695) the barcode was misread too (a 7 as '/'), and with no name to fall back on the manager was asked about a nameless line and pressed "I'm not sure". *Fix, for every supplier:* headers are compared without accents (`layout.latinise`), like they already were without the difference between Greek and Latin look-alikes.
- *72100058915: no line was read.* On a scan tilted by about 1.4 degrees, the scanner read every number right but ended the table after the product column: quantity, price, VAT and total were loose words beside it. *Fix, for every supplier:* when a column is missing, its header is looked for outside the tables, level with the table's header row; if it is there, the loose words beside each line go to the header nearest above them. Heights are compared after taking out the page's tilt. A header on two lines ('ΤΙΜΗ / ΜΟΝ') counts as one, so its second line never ends up in a price. The line's picture in the window is widened to show these numbers.

*Why it is safe:* nothing changes for a page whose columns are all found, loose words are never used without their own header, and the line arithmetic and the invoice total (D-010) still have to agree, so a number under the wrong header becomes a question, not a wrong quantity. *Checked:* the shop's 82 queued invoices replayed on the shop's own data before and after, and all 171 saved page readings: only these two changed; both now have no questions and add up to the printed totals (1505.85 and 34.06). 72100058915 goes back to staff by itself after the update (D-032); 72100058914 was sent with "I'm not sure", so it stays with Zein until Admin.bat option 1 is run. *Alternatives considered:* accept the one spelling 'ΠΡΟΪΟΝ' in Cosmos' profile (rejected: any Greek header of any supplier can be misread the same way); read '/' as 7 in barcodes (rejected: a guess, and the name already finds the item); ask staff to scan it again straighter (rejected: costs their time on every tilted scan, with no guarantee); let staff type the numbers (rejected: the numbers were read correctly).

## D-022: Review window: staff answer questions from the paper and the shelf; the Excel is only written once an invoice is cleared

**Status:** Accepted · 2026-10-15 (refines D-002 and D-011: flags become questions)

**Context.** Flags (D-011) only help if someone acts on them, and nothing stops staff uploading a file they didn't check. The tool's memory file (`supplier_items.xlsx`) is not for humans to edit. Zein runs the shop remotely from Dubai with a co-owner on site and wants to stay out of the daily flow: staff already add new items and set retail prices today. Staff read English fine for short, simple screens. About 10 minutes of training is acceptable. A USB barcode scanner is available; it types the barcode and presses Enter, just like typing by hand.

**Decision.**
- After processing, a **review window** asks staff one question at a time. Each question shows the invoice line cropped from the scan (DI gives each cell's position) next to what the tool understood. English only, short words, big buttons.
- **Staff resolve everything the paper or the product can answer:**

  | Situation | Question |
  |---|---|
  | Pack size suggested | "1 unit = 24 pieces?" Yes / No → type the number |
  | Pack size unknown or unusual | "How many pieces in 1 unit?" |
  | Close (not exact) match, provisional match, single/pack pair | "Is it this item?" Yes / No → identify it |
  | Identify an item | Scan or type its barcode, or search by name, or "It's a new item" |
  | New item | Name (pre-filled), barcode of **one piece** (scan or type; the invoice may show a pack barcode), pieces per invoice unit, **retail price (required)**, category (suggested) |
  | Non-storable pack item matched | Identify the single item instead |
  | Line doesn't add up, or a number is unreadable | Type the numbers as printed on the paper |
  | Invoice number not found | Type it |
  | Printed total missing or not matching | Type the total from the paper. If it still doesn't match the lines: "a page may be missing, scan all pages and run again" |
  | Same invoice already processed | "Already done on <date>. Only make it again if the Excel was lost and never uploaded." Skip / Make it again |
- **No staff question for:**
  - price changes (report only)
  - unsupported or handwritten suppliers ("enter this one by hand")
- An invoice's **Excel is written only when every question is answered**, to `output/Ready to upload/`, the only folder staff upload from. Unanswered questions persist and come back on the next run, so nothing depends on staff remembering a step.
- Every screen has **"I'm not sure"**. That, and problems staff can't answer from the paper (unknown VAT code, an unexpected column filled in), put the invoice on **Zein's list**. He resolves it over AnyDesk in the same window, which has extra options for him. *Confirmed after the first rehearsal (2026-10-16):* the rest of that invoice's questions are not asked. Zein's fix usually changes the inputs (a fresh PowerSoft export, a corrected item), so redoing the invoice from the start is safer than continuing with answers given before the fix.
- Every answer is learned like a confirmation (D-018). The report lists what staff confirmed, and learned answers stay subject to the arithmetic and cost checks.
- Built as a desktop window (tkinter + Pillow); no browser or server.

**Alternatives considered.**
- *Zein edits `supplier_items.xlsx`.* The file is large and awkward to edit, it keeps Zein in the daily loop, and staff must not have access.
- *Staff correct the output Excel and the tool learns from it.* The tool can't tell a corrected file from an unchecked one.
- *A tick column in the Excel, or "was it opened?" detection.* It shows a box was ticked, not that the paper was checked, and it's fragile.
- *Route "No" answers and new items to Zein.* It keeps the owner in the daily loop for things staff already handle today.
- *Skip duplicates silently.* It leaves no way to regenerate an Excel that was deleted before upload.

**Reasoning.** Making the safe path the only path is stronger than detecting mistakes afterwards. Each question is something a person holding the invoice (and the product) can answer for certain. Every answer is learned, so questions get fewer each week, and Zein only hears about genuine tool failures.

**Amendment (2026-10-16): changes after the full review.**
- *One answer per product per invoice.* Lines with the same barcode (or, without one, the same supplier code) share their item and pack answers. Before, a product scanned twice at the Athenites till was asked twice, and a new product on two lines got two item codes.
- *"< Previous question"* takes back the last answer on the current invoice (a mis-click would otherwise be learned). The new-item form's own button is "Cancel".
- *"Is it this item?"* shows the words that differ in red ("A2" / "A3", "Black" / "Blue", "120GR" / "130GR"). Near-misses are still asked, not rejected, because a product can change size and stay the same item.
- *Items that hold no stock* (Storable = No in PowerSoft) can never be chosen or written to an Excel: the search hides them, a scanned barcode of one is refused, and a match to one always asks for the single item (D-005).
- *Negative quantities* are a misread: invoices never print one, and returns come on their own slip with positive numbers and are entered by hand, not through the tool. Staff are asked to type the numbers from the paper; if they confirm a negative, the invoice goes to Zein.
- *A file open in Excel* (the output, or `supplier_items.xlsx`) stops the invoice before anything is written, with "Close it and run again" instead of "contact Zein". Before, new codes could be issued and the Excel written with the learned table left unsaved.

**Amendment (2026-10-19): every screen scrolls.** In the final test, on a smaller monitor, the new-item form ran under the fixed bottom buttons and "Save new item" could not be reached. The question area (and the Done list) now scrolls, with the mouse wheel and a scroll bar that appears only when needed, while the bottom buttons stay in place. Checked at 1000×620. The "Do we already sell ONE piece of it?" list stays beside the form: it was briefly moved under it for narrow windows, but Zein preferred it on the right, where it catches the eye, and the tool only runs on PC screens wide enough for it. *Why:* the shop monitor is large, but a window can be resized or moved to another screen, and a button out of reach is a dead end for staff.

---

## D-023: Deployment: uv + launchers on the ThawSpace drive; code and data in separate folders; one-click update with automatic rollback; data safety and automatic checks

**Status:** Accepted · 2026-10-19

**Context.** The tool goes onto the shop PC. Deep Freeze resets C: at every restart; every other drive is ThawSpace and keeps its changes. Zein maintains it from Dubai over AnyDesk. Over months, the tool builds up what staff have taught it (the supplier-items table, issued item codes, pack sizes). Zein's requirements: losing that must be close to impossible, fixes must be easy to ship, and anything that can be automatic should be, so there is less room for human error.

**Decision.**

1. **Folder layout on the ThawSpace drive.** `app\` holds only the code. Everything the tool keeps sits beside it: `data\`, `input\`, `output\`, `processed\`, `logs\` and `.env` (the Azure key). `tools\` holds uv, Python and the libraries. The launchers run the tool from the tool folder, and every path in the code is relative to it, so the code never writes inside `app\`.
2. **uv + launchers, not a bundled .exe.** `Process Invoices.bat` (staff; a desktop shortcut) and `Admin.bat` (Zein's menu: admin mode, update, undo, pack check). Through environment variables, uv puts Python, the libraries and its cache in `tools\`; by default it would use the user profile on C:, which Deep Freeze wipes. `uvw` (uv without a console window) runs the tool, so staff see only its window.
3. **Updates: one click, nothing in data touched, automatic rollback.** `update.ps1` downloads the newest commit of the public GitHub repo as a zip (no git or login needed on the shop PC) and keeps the previous code as `app.old`. It then installs the libraries and starts the tool far enough to read the real export. If that fails, the old code is put back by itself. "Undo" puts the previous version back by hand. The running version (commit) is written to `tools\version.txt`.
4. **First install:** `setup.ps1` refuses to run on C:, installs a pinned uv into `tools\`, runs the update, copies the launchers and makes the desktop shortcut. It then lists the data files still to copy in from Zein's PC.
5. **Data safety:**
   - *Crash-safe saves.* Every file the tool keeps (learned table, queue, state CSVs, DI cache, output Excel) is written to a temporary copy and swapped in with one rename, so a power cut mid-save leaves the old file, never half a file.
   - *Daily backup.* The first run each day zips the learned table, `flag_items.csv` and `data\state\` into `data\backups\` and keeps 30 days.
   - *A missing learned table stops the tool.* If invoices were processed before but `supplier_items.xlsx` is gone, the tool stops with "contact Zein" (details in the log) instead of quietly starting again from the old supplier lists.
   - *A bad export can't be used.* If the newest PowerSoft export is missing a needed column, or has under 90% of the previous export's items (cut off), the previous export is used and Zein's report says why. A bad export can never delete learned data anyway: rows for items an export lacks are skipped, not removed.
   - *Start-up errors* go to `logs\error.log`, and staff see "The invoice tool could not start. Please contact Zein."
6. **Automatic checks in Zein's report:** when a new export comes into use, the report lists every pack link and flags near-name and unlinked packs (D-005 amendment), so `--packs` is optional. It also reminds Zein when the export is more than 45 days old.
7. **Measured time per invoice.** The tool logs, per invoice, the lines, the questions and the time from the first question to done (`data\state\timings.csv`, also in the report). The time saved can then be measured instead of estimated.
8. **The PowerSoft export stays Zein's job,** about once a month: the export needs a custom column choice that staff shouldn't have to remember. He drops it into `data\powersoft\`; the tool takes the newest usable one.

**Alternatives considered.**
- *A bundled .exe (PyInstaller).* One file to copy, no Python on the PC. Rejected: every fix means a rebuild and a copy over AnyDesk, home-made .exe files are often flagged by antivirus, and the data would still need its own folder.
- *Updating with git on the shop PC.* Git for Windows installs to C: (wiped) unless a portable copy is kept, and a pull can leave a half-updated folder. A zip download into a new folder, then a swap, is all-or-nothing and needs nothing installed.
- *Updating automatically at every start.* No clicks, but a bad push would reach staff mid-shift with nobody watching. Updates stay a deliberate click by Zein, with the check and rollback.
- *Backups off the PC (cloud).* Safer against a dead disk, but needs an account and credentials on the shop PC. Deferred: the daily zip covers mistakes and corruption, and Zein can copy `data\` off over AnyDesk now and then.

**Reasoning.** The design splits what changes often (code) from what must never be lost (data), so the risky operation, an update, can only ever touch the replaceable half. Every remaining failure is either prevented (crash-safe saves, refusing a bad export, refusing to start without the learned table) or recoverable in a minute (daily backup, undo). Automatic report notes replace things Zein would otherwise have to remember.

**Amendment (2026-10-19, after the final test): what to upload, and the export's fixed name.**
- *The Done screen says what to do next in PowerSoft,* so staff don't open each Excel to decide. Step 1, **Items import with Modify ticked**, lists only the files that need it and why ("1 new item, 10 cost changes"). Step 2, **Purchase order**, is every file. Step 1 comes first because the purchase order needs the new items to exist. Zein's report repeats it per invoice. Cost changes counted for step 1 only until Zein checked whether a purchase order updates an item's stored cost. It does, so since 2026-10-21 only new items need Items import (D-008 amendment).
- *The export keeps PowerSoft's own name.* Zein saves `itemsList.csv` into `data\powersoft\`, over the last one. The tool keeps a dated copy of each new version (`items_export_<date>.csv`, the last 6) and works from those, so falling back to the previous export (point 5) still works.
- *Nothing is uploaded twice.* Until now, finished files stayed in `Ready to upload` until someone deleted them, so yesterday's purchase order could be uploaded again (double stock). The shop had no system for this either: it relied on memory, and on checking PowerSoft's invoice list. Now the Done screen lists every file waiting in `Ready to upload` (this run's and any left from before, marked "from <date>") with a tick box. "Mark as uploaded" moves the ticked files to `output\Uploaded\<date>\`, so `Ready to upload` only ever holds what hasn't gone in yet. Staff are told to upload straight away; if they close first, the files are shown again on the next Done screen, and closing with files waiting asks to confirm. Each file's upload steps are kept in `data\state\to_upload.json`. *Alternatives:* moving files automatically when the window closes (rejected: closing doesn't mean uploaded), or staff moving files by hand (rejected: it's the step that gets forgotten).
- *Guides.* `Staff guide.html` sits beside the launcher; `Admin guide.html` (updates, undo, logs, reports, backups, the export's columns) sits in `data\`, out of the way but not locked. Both live in `deploy\guides\` and every update refreshes them.
- *Everything from PowerSoft can be refreshed:* the item export as above, and `suppliers.xlsx` and `categories.xlsx` by replacing them, with the same names. They are read fresh at every start.

**Amendment (2026-10-25): two small fixes after the first week.**
- *"Mark as uploaded" with the file open in Excel left a copy behind.* Python's move copied the file to `Uploaded`, then failed to delete the original (Excel locks it), and staff were told to close Excel and press again. Twice on 21 October that left two identical copies in `Uploaded` (nothing was uploaded twice). A plain rename is used instead: it either happens or fails cleanly. Both folders are on the same drive (D-024), so a rename is always possible.
- *An invoice an automatic check sent to Zein goes back to staff by itself once an update fixes the cause.* At every start, each invoice on Zein's list that a check put there (not "I'm not sure") is read again; if it no longer needs Zein, it returns to staff. Admin mode also shows Zein's list first. *Why:* Pambos' unreadable VAT was fixed in code, but the invoice would have stayed on Zein's list, and pressing "Start this invoice again" made it a normal invoice that stood in front of everything else in admin mode, with 12 questions only the shelf can answer.
- *The update downloaded the demo video.* GitHub's zip of the repository included `docs\` (the demo video and GIF), `tests\` and `scripts\`. `.gitattributes` now marks them `export-ignore`, so they stay on GitHub for visitors but are left out of the zip the shop PC downloads.

**Amendment (2026-10-27): the learned table could be "open in Excel" with Excel closed.** The tool reads Excel files (the learned table, the code tables, the old supplier lists) in openpyxl's read-only mode, which keeps the file open until Python happens to clean up. On an invoice with no questions, the tool loads the learned table and saves it again within a second, and the save then failed with "supplier_items.xlsx is open in Excel". Found while testing D-030 on Zein's PC; at the shop the window's questions usually gave Python time to clean up first, which is why it hadn't shown. Every such file is now closed as soon as it is read (`files.read_rows`), and a test saves a table straight after reading it.

---

## D-024: Staff see one folder with four things in it; everything else is in "Admin only"

**Status:** Accepted · 2026-10-20

**Context.** At the first install (D-023), the tool folder showed staff everything: `app`, `tools`, `data`, `logs`, `processed`, `.env`, `Admin.bat`, `output\Uploaded`... Zein: "I do not want my staff to have to look at that clutter." One member of staff isn't strong in English, so folder names should say what to do. The setup also made a desktop shortcut to Process Invoices, which is little use on its own: staff also need the scan and upload folders. The shop already keeps permanent folders on the ThawSpace drive (D:) with a desktop shortcut to them, made in thawed mode.

**Decision.**
```
D:\Invoices\                          (Zein makes a desktop shortcut to this folder)
   1. Put invoice scans here\
   2. Excel files ready to upload\
   Process Invoices.bat
   Staff guide.html
   Admin only\                        app, tools, data, logs, processed, output\Uploaded, .env, Admin.bat
```
- `Admin only` is the D-023 tool folder unchanged: the code runs from it and every path inside the code is still relative to it. Only the two staff folders live outside. `env.bat` points the tool at them through two environment variables (`INVOICE_INPUT`, `INVOICE_READY`); without them (on Zein's PC, in the tests) the old `input\` and `output\Ready to upload\` are used.
- `output\Uploaded\` stays in `Admin only`: staff never need to see files they must not upload.
- Numbered names sort the two folders first and in the order they are used. They are set in `env.bat` and `setup.ps1` (both say so), so they must not be renamed by hand.
- `setup.ps1` sits in `Admin only` and builds the staff folder around it. It refuses to run unless its folder is called `Admin only` and sits inside a folder of its own, because Process Invoices finds the tool by that name. It no longer makes a desktop shortcut. Every update refreshes Process Invoices and the Staff guide in the staff folder.
- The shop PC got a fresh install rather than a migration. Nothing had been learned yet (learning happens only when an invoice finishes), and the half-done first invoice held made-up answers. Moving `tools\` would also have broken the Python environment, which stores absolute paths.

**Alternatives considered.**
- *Hide the clutter with Windows' hidden attribute.* Rejected: staff with "show hidden files" switched on still see it, and Zein would have to unhide it to reach `Admin.bat`.
- *Move every path in the code into `Admin only\...`.* Rejected: two folders change place, so moving only those two (by setting) changes the least code and keeps Zein's PC and the tests as they are.
- *A desktop shortcut per folder.* Rejected: three shortcuts to make again after every frozen restart. One folder shortcut is how the shop already works.

**Reasoning.** Staff see only what they use: where scans go, what to upload, the button and the guide. The tool's own layout and update logic (D-023) didn't need to change, only where two folders sit.

---

## D-025: "Not for the shop": staff can leave a line out of the Excel; nothing is learned from it

**Status:** Accepted · 2026-10-20

**Context.** At a hypermarket supplier (Athenites, mostly), the other owner sometimes puts a few things for home or for his restaurant on the shop's invoice. At the first run with staff, two restaurant cleaning items had no way out: the tool insisted on an item for every line, so staff had to pick a random one to get through. That would have put wrong stock and costs into PowerSoft, and taught the tool a wrong answer for good. "I'm not sure" (send to Zein) is meant for real doubt, not for this.

**Decision.**
- A **Not for the shop** button sits beside "I'm not sure" on every question about one line, except typing the line's numbers from the paper (those have to be right for the total check). It asks once to confirm, then that line is left out of the Excel.
- Stored like an item answer, by product: a second line of the same product (Athenites prints one when an item is scanned twice) is left out with it. "< Previous question" undoes it.
- A skipped line is **not learned** (no barcode, pack size or cost is remembered) but **still counts in the total check**, because the paper total includes it.
- Zein's report lists every skipped line with its amount, under its invoice. The Purchase order total is then lower than the paper by exactly that.
- **Items we also sell** (washing-up liquid, Coca-Cola) match without a question, so there is no button to press. For those, the other owner tells staff and staff lower the quantity in the Excel (or delete the row) before uploading. The mistake possible there is a small one in a quantity, not a made-up item.

**Alternatives considered.**
- *A last screen on Athenites invoices, "Is everything on this invoice for the shop?", with a tick list of every line* (proposed by Claude, to catch items we also sell). Rejected by Zein: an extra step on every invoice works against the goal of scan, press, upload, done, and the case is rare and small.
- *Use "I'm not sure" for these.* Rejected: it sends the whole invoice to Zein for something staff can settle themselves.
- *Remember skipped products, so they are skipped automatically next time.* Rejected: the same product can be for home one week and for the shop the next.

**Reasoning.** It gives staff an honest answer for a real situation, so they never invent one. Not learning from it keeps a one-off from turning into a rule, and keeping it in the total check means a skipped line can't hide a misread.

---

## D-026: Wrong answers: Zein deletes them in the learned table; a monthly check script lists suspects

**Status:** Accepted · 2026-10-20

**Context.** Staff answers are remembered for good (D-018). At the first run, the invoice had Nature Valley Chocolate and Honey 5-packs (each confirmed as our single bars) and a Berry 5-pack, which we don't stock. The window suggested Honey and Chocolate for the Berry, the nearest names. Staff rightly didn't pick them, but if they had, every later Berry line would have gone in as Honey, with no question. The cost check (D-009) wouldn't catch it either, because the bars cost the same. Zein's question: how is a wrong answer removed?

**Decision.**
1. **Removing an answer.** `Admin.bat` option 5 opens the learned table (`data\supplier_items.xlsx`) in Excel. Zein finds the row (filter on the supplier's wording, or on the barcode), deletes it and saves. That line is matched from scratch and asked again next time. The file was built for this (text columns keep barcodes intact, filters and a frozen header), and the daily backup (D-023) covers a mistake.
2. **The monthly check.** With the monthly export, Zein copies `Admin only\data\` to his PC, and `scripts/check_learned.py` lists answers worth a second look:
   - the item is no longer in the export;
   - another item's name fits the supplier's wording clearly better;
   - the names barely match;
   - **a word on each side that the other lacks** ("BER" vs "HON"), the same idea as the red words in the window;
   - a cost per piece far from PowerSoft's (wrong item, or wrong pieces per unit).

   Rows seeded from the old supplier lists are left out by default (they predate the tool and are mostly abbreviations). On a planted Berry → Honey answer, it lists exactly that row and not the two right ones.

**Alternatives considered.**
- *A "forget an answer" screen in the tool.* More code, and a screen that could let staff undo good answers. Rejected for now: Excel already does this, and it is Zein's job.
- *Asking again whenever a learned answer is old.* Rejected: it brings back the questions learning is meant to remove.
- *Only the monthly check, no Admin option.* Rejected: a wrong answer Zein hears about from staff should be fixable the same day.

**Amendment (2026-11-09, first monthly check): sizes, and less noise.** The first run listed 125 rows, and the two real mistakes weren't among them: Red Bull 4×250ML learned as the 355ML can, and a 70CL Malibu as the 100CL item. Both were found by reading the reports. The word comparison leaves numbers out on purpose ('5X42G' pack details would flood it), so a different *size* of the same product never showed. Changes to `check_learned.py`:
- **Size:** if the supplier's wording and the item's name both print a size (ML, CL, L, G, KG) and they differ, the row is listed ("size differs: 250 vs 355"). A pack learned with its pieces per unit is allowed for: 'KINDER TRONKY T5 90GR' at 5 per unit is the 18gr single.
- **Less noise:** a row matched on PowerSoft's own barcode no longer lists spelling differences ('PAPRICA' vs 'PAPRIKA'): the barcode settles which item it is. A clearly better-fitting name, a far-off cost or a different size is still listed.
- Result: 77 rows instead of 125, with all four size mismatches at the top of the list (Red Bull and Malibu, plus Nutella 750 vs 700 and Sour Patch 120 vs 130 for a shelf check).
*Why not a stricter cost check instead (D-033 asks at 2×):* both mistakes were about 1.3× off, the same as a normal price rise. Asking at 1.3× would question every price change; a monthly size check costs staff nothing.
- **Purchase orders that weren't uploaded.** Athenites 1000756371 (6 Nov, 63 new items) was marked as uploaded after only its Items import: none of its 6 cost changes reached PowerSoft, while every other invoice's did, and none of its stock went in. Found only because the Malibu cost hadn't changed. The check now lists every invoice marked as uploaded, finished before the export was made, for which *none* of the costs it set (and no later invoice changed again) are in the export: "Purchase order not uploaded?". On this month's data it lists exactly that invoice. *Why "none" and not "some":* Zein or the manager may correct one cost by hand afterwards; all of them missing only happens when the upload didn't. *Why not in the tool itself:* the tool can't see PowerSoft, only the export, which Zein brings monthly.

**Reasoning.** Learning is what makes the tool quicker every week, so a wrong answer has to be cheap to find and remove, not prevented by asking more. Most invoices will now be done by one experienced member of staff, which already lowers the risk. The check script finds the mistakes no automatic check sees (same price, similar name), and deleting the row returns the product to "ask".

---

## D-027: Handwriting on the paper is ignored when reading lines

**Status:** Accepted · 2026-10-25

**Context.** Staff and the other owner write on invoices: "new" next to a new product, the name of another supplier, a signature. Document Intelligence reads handwriting too, and puts it in whichever table cell it falls into. On Agrotis 238742 the lines became "KINGSTON DTXM 64GB 3.0 offiserv" and "Cutting Mat A2 new", which spoils name matching and ends up in new items' names. Zein: ignore handwritten text completely.

**Decision.**
- Document Intelligence marks handwritten text (the `styles` part of its answer, with `isHandwritten` and a confidence). Before any supplier profile reads a page, that text is taken out of every table cell, the page text and the word list (`layout.without_handwriting`, called once in `base.parse`, so every supplier gets it).
- **Only marks it is at least 90% sure of count.** On the real scans, true handwriting scored 0.95–1.0, while the low scores were printed text it was unsure of: a "%" in a column header, a "V", and the "2" in a Coca-Cola quantity cell (0.5). Removing that "2" would have lost a real quantity.
- The page text keeps its length (handwriting becomes spaces), so every position the rest of the code uses still points at the right place.
- If a cell held only handwriting, it becomes empty. A number that is then missing is asked for ("Type the numbers as printed on the paper"), so nothing is guessed.
- The picture of the line in the review window still shows the paper as it is, notes included.

**Alternatives considered.**
- *Ignore all handwriting, whatever the confidence.* Rejected: it would delete printed digits Document Intelligence wasn't sure about, and a lost quantity is worse than an extra word.
- *Strip known words ("new") from names.* Rejected: notes can say anything.
- *Ask staff not to write on invoices.* Not realistic, and it was the other owner's note.

**Reasoning.** Notes are for people, not for the stock system. Document Intelligence already says which text is handwritten, and the 0.9 cut-off comes from the scans themselves: it removes every real note in the samples and keeps every printed digit.

---

## D-028: The old supplier lists' own barcodes become unconfirmed answers, once

**Status:** Accepted · 2026-10-25

**Context.** Coca-Cola invoices print each can's or bottle's barcode, and for many products it isn't the barcode PowerSoft has (PowerSoft holds the one on the shelf pack). On a first Coca-Cola invoice only 2 of 25 lines matched; the rest were "This item was not found", and staff would have to search for each. But Zein's old per-supplier Excels (`legacy_supplier_lists.xlsx`, D-018) hold exactly those supplier barcodes: Fanta Lemon is 5449000317667 there, as on the invoice. The tool only ever took the *names* from those lists.

**Decision.**
- Once per install, on start-up, each old list's barcode becomes a learned row for that supplier: **unconfirmed** (provisional), source "legacy barcode". The line then asks "Is it this item?" ("Found by its barcode in the old supplier list, not yet confirmed"), one tap instead of a search, and the YES is learned like any other answer.
- **Skipped:** barcodes PowerSoft already has (those match today with no question, and must keep doing so), a barcode on two items, items no longer in PowerSoft, barcodes with a wrong check digit, and rows whose name shares no word with the item's. That last check exists because the old lists have a few shifted rows ("NUTELLA JAR 750GR" -> "GEEKBAR KIT OFFER").
- On the shop's data: 119 barcodes (76 Athenites, 14 Coca-Cola, a few for 9 other suppliers). On the first Coca-Cola invoice, 11 of 25 lines now match.
- The monthly check (D-026) skips these rows until staff have confirmed them.

**Alternatives considered.**
- *Trust them (no question).* Rejected: the old lists contain mistakes (see above), and a wrong trusted row books the wrong item silently. One tap per product is a small price.
- *Take every old barcode, including the ones PowerSoft has.* Rejected: it would add a question to lines that today match by PowerSoft's barcode with none.
- *Leave it: staff search once per product.* Works, but every search is slower and easier to get wrong than a YES.

**Reasoning.** It uses work the shop already did (years of supplier lists) to turn the slowest kind of question into the quickest, without trusting data known to have errors.

**Found on the way: six shifted rows in the old lists.** Their *names* were taken in as trusted in October, so these lines would be booked to the wrong item without a question: Athenites "HERSHEYS SALTED CARAMEL 90GR" -> 1262 (a 7Days croissant), "KEAN MANGO/RODI 1LTR" -> 1260 (Hersheys), "NUTELLA JAR 750GR" -> 1355 (Geekbar kit), "HARIBO WEINLAND 100GR" -> 263 (Skittles); Agrotis "MILLIMETRE PAD A4" -> 1025 and "SELECT SQUARED EXERCISE BOOK A4" -> 1024 (smoking papers). Zein deletes them in the learned table (D-026); the next such line is then asked.

---

## D-029: Two new layouts: Coca-Cola, and Agrotis' shop-counter invoice

**Status:** Accepted · 2026-10-25

**Context.** Two invoice layouts reached the shop in the first week that the tool didn't know. Coca-Cola HBC delivers weekly; its invoices (one to three pages, scanned sideways, sometimes two invoices in one scan) were listed as "enter by hand". Agrotis has a second printout, from their shop counter, in Greek, which read no lines at all.

**Decision.**
- **Coca-Cola** (`suppliers/cocacola.py`): one table per page: barcode of one bottle or can, Coca-Cola's code, a description that holds the case size ("1.5 PET X6" = 6, "330 CAN 4X6" = 24), cases, price per case, regular and promo discount, net amount, VAT.
  - The case size is read from the description and **confirmed by the price**, so a case whose price fits our cost goes in with no question (D-005).
  - The price compared is what we actually pay (after both discounts): our PowerSoft costs are net. For Monster, the net price of a case divided by 24 is exactly our cost per can; compared before the promo, it looked like 32 cans.
  - A free case (promo, net 0.00) is checked against its price before the promo, and its cost is averaged with the paid cases (D-009).
  - Every page repeats the document number, so pages and invoices are told apart by it (D-004). The "Totals" row is not an item.
  - A deposit on returnables is taken off the printed total (it isn't stock). No invoice with one has been seen yet; if this is wrong, the total check will say so.
- **Agrotis shop counter** (`suppliers/agrotis_pos.py`): Greek columns, no barcode, decimal commas, invoice number "S02 - " and seven digits, total "ΟΛΙΚΟ ΤΙΜΟΛΟΓΙΟΥ".
  - It is told from the warehouse invoice by that number format. It is tried first, and the warehouse profile takes every other Agrotis page.
  - Agrotis' item code is the learning key (no barcode). The scanner reads it in Greek or Latin letters ("ΤΤΡΑ4100" / "TTPA4100"), so it is turned into Latin letters first, keeping one key per product.
  - Column names are matched after Greek look-alikes become Latin (`layout.latinise`, D-021). The two "Σύνολο" columns are told apart by order: the first is before VAT, the second with VAT.
- Both are checked on every sample: each invoice adds up to its printed total, and the two Coca-Cola invoices scanned together split correctly.

**Alternatives considered.**
- *One Agrotis profile handling both printouts.* Rejected: the shared code reads one table layout per profile. Two small profiles are clearer than one with branches.
- *Strip Coca-Cola's codes ("SLK KC CYGR") from the descriptions to match names better.* Not done: barcodes (D-028) and Coca-Cola's own code do the matching after the first invoice, and staff see the description as printed.

**Reasoning.** Same pattern as every other supplier (D-021): Document Intelligence reads the table, and a short profile says what each column means. Each new layout is about 80 lines of code plus a test, and the checks (line arithmetic, the invoice total) catch what a profile gets wrong.

---

## D-030: Asian Food Market's order invoice: VAT taken from each item, 15% discount the paper doesn't show

**Status:** Accepted · 2026-10-27

**Context.** Asian Food Market (Zheng Donischal Ltd) used to give a thermal till receipt with shortened names and no barcodes, so it was entered by hand (D-013). They now send a printed A4 order invoice: line number, barcode, name in English and Chinese, unit (bottle, bag), quantity, price, amount, and "TOTAL AMOUNT". Two things are not on the paper:
- **VAT.** No rate per line and no VAT total. The prices include VAT (Zein: the 498.10 paid is with VAT). Soju is 19%, noodles 5%.
- **A standing 15% discount** on every order, because we buy in bulk. The first invoice says 586; we paid 586 x 0.85 = 498.10.

**Decision.**
- New profile `suppliers/asian.py`, told from the till receipt by "ORDER NO" (the receipt doesn't print it). The receipt keeps its "enter by hand" message.
- **VAT comes from the item.** A line from this profile carries its amount with VAT (`amount_incl_vat`). Before matching, the pipeline gives it the VAT rate of the item with that barcode in PowerSoft (or the learned item, or the most similar name), so the pack-size price check compares costs before VAT. Once the line's item is known (matched, or picked by staff), that item's rate is applied. Cost per piece = amount x 0.85 / (1 + VAT) / pieces.
- **The discount is on the lines, not on the paper's total.** Each line's amount is reduced by 15%, so every cost includes it. The total check compares the lines *before* the discount with the printed total (586 against 586). If staff are asked to type the total, the paper's figure or the amount paid are both accepted.
- The Chinese part of each name is dropped: it never matches our names, and it would end up in new items' names.
- Numbers use a dot decimal, so a comma is read as a thousands separator ("1,586" = 1586). Dates are printed year first (2026-10-26); the shared date reader now accepts that.

**Result on the first invoice.** All 8 barcodes are in PowerSoft; the invoice adds up and goes through with no questions. The soju cost comes out about 12% lower than PowerSoft's, which turned out to be the paper price less 15% but divided by 5% VAT instead of 19%: whoever entered it by hand used the food rate. PowerSoft has 19% on these items, which is right for alcohol, so the tool's cost is the right one.

**Alternatives considered.**
- *Put the 15% on the printed total too, and compare the lines with 498.10.* Rejected: staff asked to type the total would type what the paper says (586), and the check would fail.
- *A fixed VAT rate for the whole supplier.* Rejected: they sell both food (5%) and alcohol (19%) on one invoice.
- *Guess VAT from the name (soju, wine, beer = 19%).* Rejected: PowerSoft already holds each item's VAT, checked by hand in October (D-019).
- *Ask staff for the VAT rate of each new item.* Not done for now. A new item takes the rate of the most similar item, and its row is red with a "check before uploading" comment (D-011). *Revisit* if a new Asian Food Market item gets the wrong VAT.

**Reasoning.** The two things the paper leaves out are both known for certain elsewhere: the VAT in PowerSoft, the discount from Zein. Taking them from there, rather than asking staff, keeps the invoice at no questions, and the total check still proves every line was read.

## D-031: Inactive items: one export with an Active column; never matched, codes stay taken

**Status:** Accepted · 2026-10-27

**Context.** PowerSoft's item export has a filter that defaults to active items only, so the tool never saw inactive items. Three problems showed up in one week:
- **A code given out twice.** The manager made item 1691 by hand (a duplicate of 1629, GB POD STRAWBERRY WATERMELON 11, same barcode) and made it inactive. The tool's next new code was 1691, because it counts up from the highest code it can see (D-012). Items import without Modify would have skipped the new item, and the Purchase order would have put its stock on the inactive pod.
- **Two items for one product.** Coca-Cola 1.5 L had an old inactive item whose code *is* the bottle's barcode (5449000000439). PowerSoft always keeps an item's code as one of its barcodes, so that barcode could never be moved to the item in use (17). Stock went in on 17, but every scan at the till sold the inactive item: sales reports showed it selling, and stock reports showed it negative, with no visible reason. Zein swapped them: 5449000000439 is now the active item, and 17 is inactive. Every learned Coca-Cola answer still pointed at 17.
- **A barcode as a code.** The highest code in the export became 5449000000439, so the next new item would have been 5449000000440. The code can't be changed: PowerSoft would keep it as a barcode.

**Decision.**
- Zein exports active *and* inactive items in one file, with PowerSoft's **Active** column ticked. The column is optional: an export without it is read as before (all active).
- Inactive items are **never matched** (not by barcode, name, or learned answer) and are left out of the pack check, but their codes **count for the next new code**.
- **Codes of 7 digits or more are barcodes typed in as codes** and don't count for the next new code. Ours are 4 digits; the shortest barcode (EAN-8) is 8.
- When the tool starts, a **learned answer on an inactive item moves to the one active item with exactly the same name** (17 -> 5449000000439: both "COCA COLA 1.5 LTR"), and Zein's report lists each move. If no item, or more than one, has that name, the answer stays and matching skips it: the line is asked again, once.

**Result on the export of 2026-10-27.** 1,587 active and 23 inactive items. The next new code is 1692. Six Coca-Cola answers (Coca-Cola HBC and Athenites, including the Athenites 2 x 1.5 L pack) move to 5449000000439, so those lines still need no question. The other answers on inactive items are old-list names for products we no longer stock, which matching skips. Item 1961 (made by mistake) isn't in this export at all; it only matters once the codes reach it.

**Alternatives considered.**
- *A hand-kept list of codes in use (a text file).* Rejected once Zein found the Active column: the export already knows, and nothing has to be remembered.
- *Two exports, active and inactive.* Rejected: one file, one step, and the cut-off check (D-023) still compares like with like.
- *Move answers to the item with the same barcode.* Not possible here: 17's only barcode was its own code. The same name is what the two items share.
- *Leave answers on inactive items and ask again.* Rejected for Coca-Cola: staff would be asked about Coca-Cola on every supplier, and might make a new item.

**Reasoning.** PowerSoft is the source of truth for items (D-018), and an inactive item is still a PowerSoft item: its code is taken even if nobody sells it. Reading it, but never matching to it, gives both. The 23 extra rows cost nothing in speed.

**Amendment (2026-11-09): an item we stopped selling, back again, is switched back on, not made again.**

*Context.* On 6 Nov an Athenites line 'REESES PB MILK BAR BLOCK 90GR', barcode 034000446612, was "not found", and staff made new item 1745. Item 205, the same chocolate, was inactive (we had stopped selling it, and it was filed under Rainbow by mistake) and still had that barcode in PowerSoft. The tool rightly didn't match 205 (D-031), and the new-item form only refused barcodes of active items. PowerSoft then made 1745 without the barcode, because 205 had it, so the till couldn't find the new item. Nobody noticed: the names were identical. PowerSoft can't delete items, so the duplicate stays (Zein moved the barcode to 1745 by hand). 23 inactive items in the export still hold a barcode.

*Decision.* When a barcode belongs to an inactive item, **that item is offered, to be switched back on**:
- **Only on a barcode** (the one printed on the invoice line, one scanned into "This item was not found", or one typed into the new-item form), never on a name, and not when an active item has the same name: then the inactive one is a duplicate retired on purpose (Coca-Cola 17, D-031).
- Staff see "Is it this item?" with "Switched OFF in PowerSoft"; YES uses the old item. In "not found" a scanned barcode shows the old item with "Yes, this one"; in the new-item form, a green "Use <item> (code 205)" button instead of saving a duplicate.
- From that YES the tool treats the item as active (`data/state/switched_on.txt`), so the next invoice doesn't ask again before a new export; once an export shows it active, it drops out.
- **Whoever uploads switches it back on in PowerSoft first** (Zein or the manager: a tick box). The Done screen lists it as step 1, "Switch these items back ON (make them active)", before the Items import and the Purchase order; its Excel row is red ("Switched OFF in PowerSoft: switch it back on before uploading"); Zein's report says "SWITCH ON in PowerSoft before uploading".

*Alternatives considered.*
- *Make a new item and tell Zein to move the barcode* (built first, the same day, then replaced: Zein's call). It leaves a duplicate in PowerSoft for good, and Zein has to act each time.
- *Send the invoice to Zein until he switches the item on.* Rejected: the manager uploads and can tick the box himself; the whole invoice would wait for one line.
- *Offer inactive items on a name match too.* Rejected: inactive items are often duplicates retired on purpose; a barcode is on the product itself.
- *The tool switches the item on.* Not possible and not wanted: the tool never changes PowerSoft (D-001). Whether PowerSoft takes a Purchase order line for an inactive item isn't known, so switching on comes first.

*Reasoning.* An inactive item that comes back is still the right item, with its history; a second item for the same product splits its sales and stock. On the morning of 6 Nov, this would have offered 205 for that line and nothing else among the invoice's 82 lines.

## D-032: An invoice the tool fails on waits for Zein; the others carry on

**Status:** Accepted · 2026-11-02

**Context.** Until now, an unexpected error while working out an invoice (a bug, or a layout the code didn't expect) reached the window's last-resort handler: staff saw "Something went wrong. Please contact Zein." and the window closed. The invoice was still waiting in the queue, first in line, so the next run hit the same error at once. Every invoice behind it was stuck until Zein fixed the code from Dubai. Reading the scans had the same problem: one page Azure couldn't read stopped the whole run.

**Decision.**
- **One invoice at a time.** An error while evaluating or finishing an invoice is caught for that invoice only. The details (full traceback, time, which invoice) go to `logs\error.log`. The invoice goes on Zein's list with the note "The tool hit an error on this invoice (details in logs\error.log)." The run carries on with the next invoice. Staff see the invoice under "Waiting for Zein (do not upload)", as for any other reason.
- **It comes back by itself.** The note counts as an automatic check, like an unreadable VAT code. When the tool starts after an update, it tries the invoice again. If it now works, the invoice goes back to staff (cfca3ca). In one run an invoice is tried once, so the log gets one entry per run, not one per question.
- **Nothing half-done reaches the next invoice.** After an error, the learned table and the catalogue are read again from disk.
- **A half-finished Excel is taken back.** Finishing an invoice writes several files. If it stops half-way, the Excel is deleted from "Ready to upload" and taken off the upload list, so staff can't upload an invoice that is on Zein's list. Everything else is safe to write twice: learned rows and price changes are replaced, and a new item keeps the code it was given the first time (matched by supplier, invoice, barcode and name). This also stops an Excel made again for a lost file from making a second item. The "already done" record is written last, so the second try isn't taken for a duplicate.
- **The window too.** If showing an invoice's question fails, that invoice is parked the same way and the next question is shown.
- **Scans that can't be read.** A page Azure can't read is skipped; the other scans go ahead. A new scan that can't be read stays as it is, is listed under "Waiting for Zein" for this run, and is tried again next run. If *no* page can be read, it is almost certainly the internet or Azure (or the trial running out), so staff see "The invoices could not be read. Check that the internet works, then press Process Invoices again", rather than every invoice being sent to Zein.
- **Unchanged:** a file open in Excel still stops with the "Close Excel" message (staff can fix that themselves, and nothing was saved). "Something went wrong. Please contact Zein." now only appears when the tool can't start, or when even parking the invoice fails.

**Alternatives considered.**
- *Skip the broken invoice silently and retry next time.* Rejected: nobody would know it was stuck, and it could sit there for weeks.
- *Mark it "enter by hand".* Rejected: most errors are bugs Claude can fix in one update, after which the invoice goes through on its own. Entering it by hand throws that away and costs staff time.
- *Retry the invoice on every question in the same run.* Rejected: the same error each time, and a log full of copies.

**Reasoning.** One bad invoice should cost one invoice, not the whole batch. Zein is in Dubai and staff work in batches about an hour a week, so a stuck queue could mean a week of invoices waiting. The pieces were already there: Zein's list for "needs Zein", the log for details, the automatic return once fixed. This puts errors on the same path.

**Amendment (2026-11-09): "scan again" comes back too; the same result twice goes to Zein; answers keep which product they were about.**

*Context.* Cassandra 2220210014739 (D-004 amendment 2026-11-09): the tool missed page 2's lines, so the lines didn't add up and staff were told "scan again", which assumes a page is missing from the scan. They scanned it again and got the same result. A "scan again" invoice was never looked at again, even after an update fixed the cause: staff would have had to scan it a third time and answer its 10 new-item questions again. The total check can't tell "a page is missing" from "a page is there but wasn't read".

*Decision.*
- **A "scan again" invoice comes back by itself**, like one on Zein's list: at start, the tool tries it again, and if the lines now add up it goes back to staff with their answers. Only the newest scan of an invoice comes back; older scans stay as they are (and the duplicate check stops one being done twice). The report lists each as `BACK`. No time limit (Zein: staff don't enter invoices by hand, so an old one coming back can't double the stock).
- **The same result twice goes to Zein, not to a third scan.** If an invoice is scanned again and the lines still don't add up with exactly the same totals, the tool is misreading it: it goes on Zein's list ("Scanned twice with the same result..."), and from there back to staff after the fix.
- **Each answer keeps which product it was about.** Answers are stored by a line's place on the page ("page 0, row 3"). An update that reads a page's rows differently could put an old answer on another line. Now each answer also keeps the line's fingerprint (its barcode, or its printed name). When an invoice is worked out again, an answer whose line is now a different product is dropped, and staff are asked again. Answers from before this change have no fingerprint and are kept (the Cassandra invoice's 10 answers were checked by hand: all land on the same products).

*Alternatives considered.*
- *Staff scan it a third time (no code).* Rejected: they answer every question again (another chance to mistype a barcode, as happened on the first scan), it uses Azure pages, and it repeats every time a reading bug sends an invoice to "scan again".
- *Bring back "scan again" invoices only for 14 days* (against an invoice entered by hand coming back and being uploaded twice). Rejected by Zein: staff don't enter invoices by hand, the same risk applies to every invoice, and a genuinely missing page never adds up, so it can't come back by mistake.
- *Key answers by barcode instead of by place.* Rejected: staff answer about lines before the product is known (a new item, a misread barcode), and the same product can be on two lines. The fingerprint check keeps keys by place but catches the case where the place now holds another product.

*Reasoning.* When the tool is wrong, staff shouldn't pay for it. The same path already worked for Zein's list (D-032), and re-checking costs nothing: the scans are read from the cache. Turning "an answer silently on the wrong line" into "one more question" is the safe direction.

## D-033: Every line's cost is checked against what we pay; far off means a question

**Status:** Accepted · 2026-11-02

**Context.** The Monster mistake (D-020 amendment of 2026-11-02) showed a gap. The price checks only ran while the tool was working out a pack size. Lines that reached a cost another way were never checked:
- staff picked the item themselves (a wrong pick is compared with nothing)
- the pack size was typed by staff (before the amendment)
- the invoice already counts single pieces (Cassandra, Pambos, Cosmos, …), so no pack check runs. That is how the Blends went in at 0.25 instead of 2.48.

Zein: "No matter how wrong our prices are in the system, they're not going to be wrong by a couple orders of magnitude. If something jumps from 90 cents to 3 cents, there's clearly something wrong."

**Decision.**
- **The last check on every line**, once its item and pieces are settled: cost per piece = line amount before VAT ÷ pieces. It is compared with the two known costs, this supplier's last cost and PowerSoft's (D-020). If it is **more than 2x away from both, either way**, staff get "Is this cost right?" with the invoice line, our item, the pieces and both costs ("= 576 pieces, at 0.03 each. We usually pay 0.99."), and three buttons:
  - **YES, it is right**: the cost is used and learned, so the same supplier's next invoice isn't asked again. Zein's report lists it under the invoice.
  - **Wrong number of pieces**: staff type it, and it replaces the pack answer. Not offered on invoices that already count single pieces.
  - **Wrong item**: the usual barcode or name search, or a new item; it replaces the item answer.

  After a correction the line is checked again, so a second wrong answer is caught too.
- **Free lines** (no amount) and new items made on this invoice aren't checked: there is nothing to compare with.
- **Why 2x, not the 1.5x of the pack checks.** The first replay showed a real false alarm: Athenites' Monster with a one-third promotion (0.62 a can), against a PowerSoft cost that was entered with VAT (0.99). That is 0.63x, a genuine price. Real mistakes come in multiples: 24 cans read as cases is 24x, the Blends were 10x, a 3-pack read as one is 3x. 2x keeps those and lets ordinary price noise (promotions, VAT-inclusive costs) through. The pack checks keep 1.5x, because there the price itself is what decides the size.
- **Also fixed:** a staff answer pointing at an item that has since been made inactive (a new export) is asked again instead of failing (found while replaying invoice 1000752311, where staff had picked Coca-Cola 17).

**Result on the shop's invoices so far** (replayed with staff's answers and today's costs): one question in 16 invoices, and it is the Monster line. At the time, a few others would also have been asked once: the croissant (2.48 → 0.75, PowerSoft held the wrong cost) and the Faber-Castell leads (1.05 → 0.48).

**Alternatives considered.**
- *Only check against PowerSoft's cost.* Rejected: the export is monthly, so a genuine price change staff confirmed would be asked on every invoice until the next export. With two references, one confirmation is enough.
- *Block the Excel until Zein looks.* Rejected: it is usually a staff slip that staff can fix at once from the paper and the shelf, and Zein is in Dubai.
- *A tighter band (1.5x).* Rejected after the replay: it asks about promotions, and a question that is usually "yes" teaches staff to press yes without looking.

**Reasoning.** The pack-size checks guard one way into a wrong cost; this guards the result, whatever the way in. It uses numbers the tool already has, and it costs nothing on a normal invoice: only one line in the shop's first 16 invoices would have been asked. A known limit: a wrong learned cost (like the 0.026 left by the Monster answer) counts as a reference, so such a row must still be deleted (Admin.bat 5). The monthly check (D-026) lists costs that are far from PowerSoft's.

## D-034: Hell Beverages: a new supplier, read like Coca-Cola; VAT rounded per line

**Status:** Accepted · 2026-11-05

**Context.** Hell cans used to come through Athienitis. The shop now also buys from Hell Beverages Ltd directly (first invoice INIC2105219, 2 November 2026, 27 lines). Hell Beverages isn't a supplier in PowerSoft yet. The invoice is a clean printed table: Item Code (the barcode), Description, Qty, Price, Disc %, Vat %, Amount. Page 2 has only the totals. Staff said the 250 ml cans come 24 to a case and the 500 ml 12, and the paper prints it in every description ("HELL CLASSIC 250ML X 24"). "CREDIT INVOICE" means paid on credit terms, not a credit note.

**Decision.**
- New profile `suppliers/hell.py`, recognised by "HELL BEVERAGES" (not "HELL": Athienitis invoices list Hell cans too).
- **Quantities are cases.** The case size is read from the description and confirmed by the price, as for Coca-Cola (D-029). The description reader moves to `base.case_size`, shared by both. It now also reads "×": the scanner read two lines' X as the multiplication sign.
- **The barcode is one can's.** All 8 lines for items we already stock matched by barcode, every one the can's own barcode in PowerSoft.
- **VAT is rounded line by line.** Hell works out each line's VAT and rounds it (10.60 at 19% = 2.014, printed as 2.01). The tool added VAT once per rate, which came to 3 cents more on this invoice (346.56 against 346.53). That is inside the 5-cent tolerance, but Hell rounds the same way on every line, so a bigger order would fail the total check and ask staff to type a total that is already right. A profile can now say `VAT_PER_LINE = True`, and the lines are then added up the supplier's way. On this invoice that gives exactly 346.53.

**Result on the first invoice.** All 27 lines are read with no misreads, and the total matches to the cent. 8 lines are items we stock. 6 of those ask once to confirm 24 per case, because Hell's price (0.44 a can) is more than 10% from the cost PowerSoft has from Athienitis (0.38). Their answers are learned with Hell's own cost, so the next invoice doesn't ask. 19 lines are new items.

**Alternatives considered.**
- *Read the case size from the Qty column or ask once per item.* Not needed: the paper prints it on every line, and the price check guards against a wrong one.
- *Compare the lines with the Net Value (before VAT) instead of the total.* Rejected: every other profile compares the total with VAT, the one staff are asked to type. One rule for the total check is easier to explain to staff.
- *Widen the total tolerance.* Rejected: it would weaken the check for every supplier to fix one supplier's rounding.

**Reasoning.** Same pattern as every new layout (D-021, D-029): a short profile says what each column means, and the shared checks do the rest. The rounding rule belongs to the supplier, so it goes in the supplier's profile, not in a looser check for everyone.

**Amendment (2026-11-05): the new-item form starts at the printed case size.** The form's "How many do you sell from 1 unit on the invoice?" always started at 1, and its name box at the invoice's wording ("HELL ZERO 250ML X 24"). Hell's first invoice has 19 new items. Pressing on with the 1 would have booked a case of 24 as one can at 10.60, and no check can catch it: a new item has no cost to compare with (D-033 skips new items). *Decision:* when the invoice prints a case size (in the description for Hell and Coca-Cola, in a pack-size column for Andrikian and Agrotis), the form starts at it. If the size is written in the description, it is also taken out of the suggested name ("HELL ZERO 250ML X 24" -> "HELL ZERO 250ML"; a name ending in "xN" means a pack in PowerSoft, D-005). An invoice that already counts single pieces still shows 1, greyed out (D-005 amendment). Staff can change both boxes, and the cost per piece below the form shows at once whether the number is right (€0.44 a can, not €10.60). *Alternative considered:* keep 1 and rely on the cost line. Rejected: the cost line only helps someone who reads it, and the paper already says the number.

*The "Do we already sell ONE piece of it?" list.* Because the form can now start above 1, this list shows as soon as the form opens. It shows the closest names, and names alone can't tell one flavour from another: for HELL ZERO 250ML it offered SHARK ZERO 250ML (79/100) and HELL ENERGY S/FOCUS 250ML. One wrong click books the stock to another product. The list now leaves out what can't be the same product: **another size** (a 500 ml can for a 250 ml line), **another brand we stock** (Shark for a Hell line), and **weak matches below 75** (other flavours of the same can scored 74 or less on the shop's names; the same product sold as a pack scored 79 or more: Kinder Bueno T3 -> the single bar 88, AQUA 500ML -> AQUA WATER 500ML 79). On the Hell invoice, the list now appears once, on HELL APPLE 500ML, offering HELL GREEN APPLE 500ML (85). That is exactly the question to ask, because its barcode differs. *Alternatives considered:* hide the list when the form starts above 1 (rejected: it is there for exactly these lines, a case or pack of something we may sell as one piece); only the score limit (rejected: Xixo Peach 500 against the 250 ml scored 87).


## D-035: Jawda LTD (Zeina tissues): a new supplier, read by name; the total is the final total

**Status:** Accepted · 2026-11-12

**Context.** Jawda LTD is a new supplier (first invoice # 105, 7 November 2026, five Zeina lines); PowerSoft supplier 10000027. The invoice is a short typed table: Περιγραφή (description), Ποσότητα (quantity), Τιμή (price). It has no barcodes, no item codes and no line totals. The pieces per unit are in the description ("Zeina Peach 500ply 18packs/bag", "Zeina pocket 10packs/multipack 12mltp/box"). VAT is printed once for the invoice ("ΦΠΑ (19%)"). Under the lines, the supplier's own subtotal is wrong: "Σύνολο 67.60" for lines adding up to 67.20; the VAT (12.77) and the final total ("Τελική τιμή 79.97") are worked out from 67.20.

**Decision.**
- New profile `suppliers/jawda.py`, recognised by "JAWDA".
- **Matched by name.** With nothing else on the paper, the first invoice makes every line a new item: staff scan the barcode on one piece, as for any product not found. After that the supplier's wording is learned (D-018).
- **Pieces come from the description** ("18packs/bag" is 18, "12mltp/box" is 12: the last "N.../bag|box" is per unit; "10packs/multipack" is inside each multipack), so the new-item form starts at that number (D-034 amendment). Staff change it if the shop sells something else (single pocket packs: 120). From then on the price checks the learned size.
- **The price is per unit before VAT**, so a line is quantity x price. Every line so far is quantity 1, so the column could also be the line total; the total check catches that on the first line with more.
- **Every line gets the printed VAT rate** (19 if none is printed).
- **The total checked is "Τελική τιμή"**, not "Σύνολο".

**Result on the first invoice.** All 5 lines read, number 105, date 7 November, total 79.97 to the cent; five "not found" questions, one per product.

**Alternatives considered.**
- *Check the lines against "Σύνολο".* Rejected: it is the one number on the paper that is wrong, and every other profile checks the total with VAT, the one staff are asked to type.
- *Ask Zein how the shop sells Zeina before writing the profile.* Not needed: the new-item form asks exactly that, starts at the paper's number, and shows the cost per piece underneath; staff have the product in hand.

**Reasoning.** Same pattern as every new layout (D-021, D-029, D-034): a short profile says what each column means, and the shared matching, questions and checks do the rest. What the paper doesn't say (barcodes, what the shop sells as one piece) is asked once of the person holding the product, then learned.


## D-036: An item's supplier follows the latest invoice: a small Modify file per invoice, plus a one-time catch-up

**Status:** Accepted · 2026-12-01

**Context.** The manager orders from Athenites with PowerSoft's sales report, filtered on the item's supplier field (not on purchases). Many items we used to buy elsewhere now come from Athenites (Lay's from Corina, 7Days and Pringles from Argosy, Kinder and Nutella from Kypropharm), and Hell drinks now come from Hell directly, so the report missed items and showed others under the wrong supplier. He asked for the tool to keep suppliers up to date.

The tool never used PowerSoft's supplier field for matching: the learned table is keyed by the supplier on the paper (D-006, D-018). So moving an item to another supplier needs no new export, no change to the learned table and no change to the invoice Excel. The only way to change an existing item from Excel is Items import with **Modify ticked**, which overwrites the item with what is in the row.

**Test in PowerSoft (2026-12-01, inactive item `ITEMCODE`).** File 1 set every field (Modify works on an inactive item). File 2 had only the code and a new supplier:
- the supplier changed;
- name, barcode, category and brand were **kept**;
- cost and retail prices became **0**, the unit of measure went **blank**;
- VAT unchanged (Modify never changes it, D-019);
- the main barcode never changed, not even in file 1: Modify can't fix a barcode.

**Decision.**
- **Latest wins, by invoice date.** When an invoice is finished, each existing item on it whose PowerSoft supplier is another one moves to the invoice's supplier, unless the newest invoice from that other supplier with this item is as new or newer. Dates come from the invoice file names in `processed_invoices.csv`, so an old invoice scanned late can't move an item back. Ties keep the current supplier.
- **A small file of its own**, `<invoice> - supplier changes - MODIFY.xlsx`, with only the items that move. A row has the code, PCS, **this invoice's cost** (what Generate invoice sets anyway), the **export's retail price** and the new supplier; name, barcode, category, brand and VAT are left empty (kept). The invoice Excel is unchanged and is still uploaded without Modify.
- **Done screen:** the MODIFY file is the last PowerSoft step, "Items import, Modify TICKED", with each move in words. The Purchase order step says "except the MODIFY ones". Zein's report lists the moves ("supplier: ...").
- **Memory:** `data/state/supplier_changes.csv` keeps what was sent, so the next invoice doesn't send it again while the export still shows the old supplier. A line is dropped once an export shows the move, or once an export made after the file was marked as uploaded still doesn't (Modify not ticked), so the move is sent again. A finish that fails takes the file and its memory line back (D-032).
- **No move** for a new item (it already gets the invoice's supplier) or for a supplier without a code in `suppliers.xlsx`.
- **One-time catch-up (2026-12-01):** from the shop's learned table, every item seen on an invoice was moved to its latest supplier: **77 items**, uploaded as full rows from that day's export (the test had just shown that empty numbers become 0). Checked against the next export: 77/77 moved, nothing else changed. Only 9 of 758 items seen on invoices were bought from two suppliers.

**Alternatives considered.**
- *Upload the invoice Excel a third time, with Modify.* Rejected: it rewrites every item on the invoice from the export (100 lines on an Athenites invoice), so any price changed by hand since the last export comes back on all of them; and a code clash with an item the manager made by hand would overwrite his item instead of being skipped (D-031).
- *Fill name, barcode, category and brand from the export too.* Rejected: an empty cell keeps them, so filling them can only undo a hand edit. The barcode can't be changed this way anyway.
- *Only the code and the supplier.* Rejected after the test: cost and retail price would become 0.
- *A monthly list, uploaded right after a fresh export.* Safer, but a switched item would be missing from the manager's report for weeks.
- *Pin an item to one supplier (e.g. Orbit stays Andrikian).* Not done: the manager knows an item bought from two suppliers can flip, and he orders mainly from Athenites.
- *Change the supplier in the export file itself.* Rejected: the export stays an exact copy of PowerSoft; the memory file does the same job.

**Accepted risk.** The retail price comes from the export. If the manager changes a price by hand and there is no new export on the shop PC, the next move of that item puts the old price back. He knows (2026-12-01): hand edits are rare, and he tells Zein so the export is refreshed (the same rule as items made by hand).

**Reasoning.** Only the items actually moving are touched, and only the fields Modify would otherwise zero are filled: the cost is the invoice's own (never stale), so the one field that can be out of date is the retail price, for an item that is also changing supplier. It needs no attention from Zein after an update.

## D-037: The smoothie bar's items are left out of the tool

**Context.** Smoov, a smoothie bar, is a separate business renting a corner of the shop. It sells on its own till (POS3), but its items live in our PowerSoft, so the item export has them: 32 items in categories starting "Smoov" (Smoothies, Products, Freezos, Event), with codes like S8, SP, SBOWL. They are never on our supplier invoices. Generic names ("PROTEIN", "BOWL", "CUSTOM", "TOPPINGS", "CHOCOLATE", "COFFEE") could still come up as match candidates for a real invoice line, the category suggested for a new item could be a Smoov one, and `categories.xlsx` offers five Smoov categories in the new-item form.

**Decision.** An export row whose category starts with "Smoov" (any case) is not read at all, and categories starting with "Smoov" are left out of the new-item form's list. The check is one function, `catalogue.not_ours()`, used at the two places PowerSoft data comes in.

**Alternatives considered.**
- *Treat them like inactive items (codes kept as taken).* Not needed: their codes are letters, so they can never clash with the tool's numeric new-item codes. Inactive items are also offered to be switched back on, which is wrong here.
- *Filter in matching and in the category suggestion only.* Rejected: Smoov would still be in the item search, the pack check, the brand list and the category list, so each new feature would need to remember the filter. Filtering where the data is read covers everything.
- *Ask for an export without Smoov's categories.* Rejected: it depends on getting the export filter right every month; the code does it every time.

**Accepted risk.** Two Smoov items have real barcodes (Pragers sodas). Only if the shop itself bought Pragers from a supplier would a shop invoice have that barcode; the tool would then offer it as a new item, and PowerSoft would refuse the duplicate barcode at import. Harmless, and the manager would see it.

**Reasoning.** The rule matches the real line between the two businesses (Smoov's own categories), it's one line where the data is read, and the counts stay comparable: both the new export and the one before it are filtered the same way, so the cut-off check (D-023) still works.

## D-038: D.A. Ewsale Trading ("Vapes2"): products split over rows and pages are put back together

**Status:** Accepted · 2026-12-17

**Context.** Vapes2 (PowerSoft supplier 10000028) sells vapes: Crystal, Geekbar, Spark, SKE. Its first itemized invoice is #0000092 (16 December 2026, two pages, 19 lines, 759.22). Columns: Product or Service, Price, Quantity, Line Total. Every line has the barcode of one piece and a price per piece before VAT, so matching and pieces are easy. The layout isn't:
- A product is printed on two lines: the model ("Geekbar"), then its option and barcode ("Flavour: 24 Strawberry Ice - 6979193576637"). The scanner returns that as one table row, or as two with the numbers on the first, or as two with the numbers on the second, all in the same scan.
- The page break fell inside a product: "Geekbar 2.00 20 40.00" ends page 1, "Flavour: 15 Kiwi Passion Fruit Guava - ..." starts page 2.
- Page 2 doesn't name the supplier, so the tool would have made it a second invoice, "enter by hand".

**Decision.**
- New profile `suppliers/vapes2.py`, recognised by "EWSALE".
- **One rule joins the rows:** a row that starts with an option ("Flavour:", "Colour:", any "Word:") belongs to the model above it, wherever the numbers are. Never if both rows have numbers, or the product above already has its barcode (`join_rows`, an optional step in `base.parse`).
- **A half line at the top of a page is added to the last line of the page before**, if that line has no barcode yet (`base.combine`). If it doesn't fit, it stays a line of its own and staff are asked.
- **A page with no supplier name joins only the invoice right before it in the scan**, and only if that invoice's profile knows it as a later page (`continues_invoice`: the same column names or the totals, and no invoice header). On its own it is still "enter by hand".
- **VAT is 19% on every line.** The rate is printed once, on the last page, and everything they sell is 19%. Another rate would fail the total check.
- The total checked is "Invoice Total". The name of a new item is the model plus the option ("SKE 20k Pods 6 Cherry Ice"); staff can change it in the form.

**Result on the first invoice.** One invoice, 19 lines, 759.22 to the cent. 15 products were already in PowerSoft (bought from Pambos until now) and matched by barcode with no question; they move to Vapes2 (D-036). Four are new. The other sample invoices read exactly as before.

**Alternatives considered.**
- *Recognise page 2 by its column names ("Product or Service").* Rejected: it looks like a generic invoice template, so another supplier's page could be read as Vapes2.
- *Handle the three row shapes seen, one by one.* Rejected: the scanner chose differently within one page, so the next scan can bring a fourth. The rule uses what the paper means, not how the scanner cut it.
- *Join any unrecognised page to the invoice before it.* Rejected: two suppliers scanned into one PDF is normal (D-004).

**Reasoning.** The joining is generous but checked: quantity x price must give each line total, the barcode has a check digit, and the lines must add up to the total on the paper. A wrong join becomes a question, not a wrong quantity.
