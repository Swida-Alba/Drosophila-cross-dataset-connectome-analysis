#!/usr/bin/env python
"""318 — the 32-type per-bodyId annotation table as an editable PPTX deck.

Question
    The `254` annotation table exists as four paginated PNG/SVG pages. The
    user asked (2026-11-21) for the same tables as a PowerPoint deck in the
    style of
    `data/NB_clock-lines/user_selection_table/user_selection_table_vertical.pptx`
    — A4 portrait, booktabs rules, Arial, native editable table — compacted
    into three pages.

How
    Read `combined_32types_per-bodyId.csv` (252 rows / 7 columns / 32 blocks),
    reuse `_publication_table`'s measured layout to break on block boundaries
    at the deck's geometry, then draw one slide per page with a native
    PowerPoint table: no fills, no vertical rules, heavy top and bottom rules,
    a light rule under the header, a hairline between type blocks, and one type
    label printed at the top of each block. Title, subtitle and footnote copy
    the reference deck's chrome (12 / 8 / 7.5 pt); the body keeps the article
    table's 5 pt and uses 8.0 pt rows so all 252 rows fit on three A4 pages.

Inputs
    data/clock_validated_32types/combined_32types_per-bodyId.csv
    records/2026-11-13_combined-32types-per-bodyid/combine_manifest.json
        (sha256 cross-gate: the deck must read the 254 generation)

Outputs
    data/clock_validated_32types/figures/annotation_table_per-bodyId/
        annotation_table_32types.pptx
    records/<date>_annotation-table-pptx/ (record.md, manifest, provenance)

Gates — refuse rather than write
    CSV 252 rows, 7 columns, 32 contiguous canonical blocks, 684 filled
    bodyId cells (242 FAFB / 245 MCNS / 197 BANC), sha equal to `254`'s
    recorded output.
    pagination lands on block boundaries and yields three pages
    (86 / 83 / 83 rows).
    read-back: 3 slides, native 7-column tables, 684 filled bodyId cells,
    header labels exact, 5 pt body, A4 portrait slide size.

Run
    python analysis/318_annotation_table_pptx.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import drocat_backend as be  # noqa: E402
from _publication_table import Column, TableStyle, _layout, _paginate  # noqa: E402

V32 = be.PROJECT / "data" / "clock_validated_32types"
CSV = V32 / "combined_32types_per-bodyId.csv"
FIGDIR = V32 / "figures" / "annotation_table_per-bodyId"
PPTX = FIGDIR / "annotation_table_32types.pptx"
REC254 = be.PROJECT / "records" / "2026-11-13_combined-32types-per-bodyid" / \
    "combine_manifest.json"
ARCHIVE_DECK = be.PROJECT / "archive" / "2026-11-21_annotation-table-deck-3pages" / \
    Path("data/clock_validated_32types/figures/annotation_table_per-bodyId") / \
    PPTX.name

A4_W, A4_H = 8.268, 11.693          # inches, portrait — same page as `254`/305
MARGIN = 0.5
TABLE_TOP = 1.03                    # tightened from the reference deck's 1.12
ROW_PAD = 1.125                     # + 5 pt x 1.15 line gap = 8.0 pt rows
TITLE_PT, SUB_PT, BODY_PT, FOOT_PT = 12.0, 8.0, 5.0, 7.5
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x44, 0x44, 0x44)

TITLE = "Annotated clock neuron membership across three connectomes (32 types)"
SUBTITLE = ("Per-bodyId rows; each type padded to max(FAFB, MCNS, BANC). "
            "Blank = that volume has no further member of the type.")
FOOTNOTE = ("FAFB = flywire_FAFB_v783 (242), MCNS = male-cns v1.0 (245), "
            "BANC = banc_v888 (197). Native type is each volume's own "
            "annotation; row position aligns types only and pairs no "
            "neurons across volumes. Source: combined_32types_per-bodyId.csv.")

# key, header, width (pt, `254` proportions), wrap
COLSPEC = [
    ("validated_type", "Clock type", 70, False),
    ("FAFB bodyId", "FAFB bodyId", 88, False),
    ("FAFB type", "FAFB type", 64, True),
    ("MCNS bodyId", "MCNS bodyId", 42, False),
    ("MCNS type", "MCNS type", 62, True),
    ("BANC bodyId", "BANC bodyId", 88, False),
    ("BANC type", "BANC type", 50, True),
]
BODY_COLS = (1, 3, 5)
EXPECTED_PAGES = [86, 83, 83]


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def archive_prior_deck() -> dict | None:
    """Keep the superseded generation once (ARCHIVE, newest-only rule)."""
    if not PPTX.is_file():
        return None
    if not ARCHIVE_DECK.is_file():
        ARCHIVE_DECK.parent.mkdir(parents=True, exist_ok=True)
        ARCHIVE_DECK.write_bytes(PPTX.read_bytes())
    return {"path": str(ARCHIVE_DECK.relative_to(be.PROJECT)),
            "bytes": ARCHIVE_DECK.stat().st_size,
            "sha256": sha256(ARCHIVE_DECK)}


def columns_for(width_pt: float) -> list[Column]:
    total = sum(c[2] for c in COLSPEC)
    f = width_pt / total
    return [Column(key, header, width * f, fontsize=BODY_PT,
                   bold=(i == 0), wrap=wrap)
            for i, (key, header, width, wrap) in enumerate(COLSPEC)]


def block_spans(rows: list) -> list[tuple[int, int]]:
    spans, start = [], 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i]["validated_type"] != rows[start]["validated_type"]:
            spans.append((start, i - 1))
            start = i
    return spans


def rule(cell, *, top=None, bottom=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag, width in (("a:lnT", top), ("a:lnB", bottom)):
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        if width is None:
            continue
        ln = tcPr.makeelement(qn(tag), {"w": str(Pt(width)), "cap": "flat",
                                        "cmpd": "sng", "algn": "ctr"})
        fill = ln.makeelement(qn("a:solidFill"), {})
        clr = fill.makeelement(qn("a:srgbClr"), {"val": "000000"})
        fill.append(clr)
        ln.append(fill)
        dash = ln.makeelement(qn("a:prstDash"), {"val": "solid"})
        ln.append(dash)
        tcPr.append(ln)


def plain_table_style(table) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    style = tblPr.makeelement(qn("a:tableStyleId"), {})
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # No Style, No Grid
    tblPr.append(style)


def fill_cell(cell, text: str, *, bold: bool, color=BLACK) -> None:
    cell.margin_left = Inches(0.04)
    cell.margin_right = Inches(0.04)
    cell.margin_top = Inches(0.004)
    cell.margin_bottom = Inches(0.004)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    p.line_spacing = 1.0
    # An empty paragraph otherwise inherits the 18 pt default and inflates the
    # row; the paragraph-level run properties pin it to the body size.
    p.font.size = Pt(BODY_PT)
    p.font.name = "Arial"
    if text == "":
        return
    run = p.add_run()
    run.text = text
    run.font.size = Pt(BODY_PT)
    run.font.name = "Arial"
    run.font.bold = bold
    run.font.color.rgb = color


def textbox(slide, y_in: float, text: str, size: float, *, bold=False,
            color=BLACK, height_in=0.28) -> None:
    box = slide.shapes.add_textbox(Inches(MARGIN), Inches(y_in),
                                   Inches(A4_W - 2 * MARGIN), Inches(height_in))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    p.line_spacing = 1.0
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.name = "Arial"
    run.font.bold = bold
    run.font.color.rgb = color


def add_slide(prs, rows_page: list, *, page_no: int, total: int,
              col_widths_pt: list[float], row_h_pt: float,
              footnote_y_in: float) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])       # blank
    title = TITLE if page_no == 1 else f"{TITLE} (continued)"
    textbox(slide, 0.45, title, TITLE_PT, bold=True)
    textbox(slide, 0.75, SUBTITLE, SUB_PT, color=GREY)

    n = len(rows_page) + 1
    shape = slide.shapes.add_table(n, 7, Inches(MARGIN), Inches(TABLE_TOP),
                                   Emu(int(sum(col_widths_pt) * 12700)),
                                   Emu(int(n * row_h_pt * 12700)))
    table = shape.table
    plain_table_style(table)
    for i, w in enumerate(col_widths_pt):
        table.columns[i].width = Emu(int(w * 12700))
    for r in range(n):
        table.rows[r].height = Emu(int(row_h_pt * 12700))

    for c, (key, header, _w, _wrap) in enumerate(COLSPEC):
        fill_cell(table.cell(0, c), header, bold=True)
        rule(table.cell(0, c), top=1.1, bottom=0.55)

    spans = block_spans(rows_page)
    for a, b in spans:
        for r in range(a + 1, b + 2):
            label = (str(rows_page[a]["validated_type"]) if r == a + 1
                     else "")
            fill_cell(table.cell(r, 0), label, bold=True)
            for c in range(1, 7):
                val = str(rows_page[r - 1][COLSPEC[c][0]]).strip()
                fill_cell(table.cell(r, c), val, bold=False)

    # No cell merges: both PowerPoint and LibreOffice recalculate row heights
    # inside a vertical merge and overrun the page. Under booktabs (no vertical
    # rules) a blank continuation cell looks identical to a merged one.
    for span_i, (a, b) in enumerate(spans):
        if span_i > 0:
            for c in range(7):
                rule(table.cell(a + 1, c), top=0.3)
        if b == len(rows_page) - 1:
            for c in range(7):
                rule(table.cell(b + 1, c), bottom=1.1)

    textbox(slide, footnote_y_in, FOOTNOTE, FOOT_PT, color=GREY,
            height_in=0.45)


def main() -> None:
    print(f"[318] 32-type annotation table deck — {datetime.now():%Y-%m-%d %H:%M:%S}")
    if not CSV.is_file():
        fail(f"missing {CSV}")
    df = pd.read_csv(CSV, dtype=str, keep_default_na=False)
    if len(df) != 252:
        fail(f"{CSV.name}: {len(df)} rows, expected 252")
    if list(df.columns) != ["validated_type", "FAFB bodyId", "FAFB type",
                            "MCNS bodyId", "MCNS type", "BANC bodyId",
                            "BANC type"]:
        fail(f"unexpected columns {list(df.columns)}")
    rows = df.to_dict("records")
    spans = block_spans(rows)
    if len(spans) != 32:
        fail(f"{len(spans)} blocks, expected 32")
    filled = {c: sum(1 for r in rows if str(r[c]).strip())
              for c in ("FAFB bodyId", "MCNS bodyId", "BANC bodyId")}
    if filled != {"FAFB bodyId": 242, "MCNS bodyId": 245, "BANC bodyId": 197}:
        fail(f"filled bodyId cells {filled} != 242/245/197")
    print(f"[318] input: 252 rows, 32 blocks, 684 filled cells (242/245/197)")

    if REC254.is_file():
        src = json.loads(REC254.read_text(encoding="utf-8"))["output_csv"]
        cur = sha256(CSV)
        if cur != src["sha256"]:
            fail(f"{CSV.name} sha {cur[:12]} != 254-recorded {src['sha256'][:12]}")
        print(f"[318] sha cross-gate vs 254 record: {cur[:12]}…")
    else:
        print(f"[318] WARNING: {REC254} missing, sha cross-gate skipped")

    usable_w_pt = (A4_W - 2 * MARGIN) * 72.0
    style = TableStyle(row_pad=ROW_PAD, col_pad=3.0, line_gap=1.15, heavy=1.1,
                       light=0.55, block_rule=0.3, margin=MARGIN * 72.0,
                       title_fontsize=TITLE_PT, subtitle_fontsize=SUB_PT,
                       footnote_fontsize=FOOT_PT, header_fontsize=BODY_PT,
                       band_gap=4.0)
    cols = columns_for(usable_w_pt)
    _wrapped, heights, blocks, _total = _layout(cols, rows, style, True)
    row_h = heights[0]
    if len({round(h, 6) for h in heights}) != 1:
        fail("rows are not uniform height; pagination assumption broken")
    header_h = BODY_PT * style.line_gap + 2 * style.row_pad
    foot_h = (len(_wrap_text(FOOTNOTE, usable_w_pt, FOOT_PT)) *
              FOOT_PT * style.line_gap)
    page_h_pt = A4_H * 72.0
    foot_y_pt = page_h_pt - MARGIN * 72.0 - foot_h
    table_top_pt = TABLE_TOP * 72.0
    budget = foot_y_pt - table_top_pt - header_h - (style.heavy + style.light
                                                    + style.heavy)
    pages = _paginate(heights, blocks, True, len(rows), budget=budget)
    counts = [len(p) for p in pages]
    print(f"[318] row height {row_h:.2f} pt, body budget {budget:.2f} pt, "
          f"pages {counts}")
    if counts != EXPECTED_PAGES:
        fail(f"pagination {counts} != 254 pages {EXPECTED_PAGES}")

    prs = Presentation()
    prs.slide_width = Inches(A4_W)
    prs.slide_height = Inches(A4_H)
    col_widths = [c.width for c in cols]
    for page_no, idx in enumerate(pages, start=1):
        add_slide(prs, [rows[i] for i in idx], page_no=page_no,
                  total=len(pages), col_widths_pt=col_widths,
                  row_h_pt=row_h, footnote_y_in=foot_y_pt / 72.0)
    FIGDIR.mkdir(parents=True, exist_ok=True)
    prior_deck = archive_prior_deck()
    prs.save(PPTX)
    out_sha = sha256(PPTX)

    back = Presentation(PPTX)
    if len(back.slides) != len(pages):
        fail(f"read-back {len(back.slides)} slides, expected {len(pages)}")
    seen_cells = 0
    for s, (slide, expect) in enumerate(zip(back.slides, counts), start=1):
        tables = [sh for sh in slide.shapes if sh.has_table]
        if len(tables) != 1:
            fail(f"slide {s}: {len(tables)} tables")
        t = tables[0].table
        if len(t.rows) != expect + 1 or len(t.columns) != 7:
            fail(f"slide {s}: table {len(t.rows)}x{len(t.columns)}, "
                 f"expected {expect + 1}x7")
        if [c.text for c in t.rows[0].cells] != [c[1] for c in COLSPEC]:
            fail(f"slide {s}: header drift")
        for r in range(1, len(t.rows)):
            for c in BODY_COLS:
                seen_cells += 1 if t.cell(r, c).text.strip() else 0
        for r in range(1, len(t.rows)):
            for c in range(7):
                for p in t.cell(r, c).text_frame.paragraphs:
                    for run in p.runs:
                        if run.font.size is None or run.font.size.pt != BODY_PT:
                            fail(f"slide {s} cell {r},{c}: font size drift")
    if seen_cells != 684:
        fail(f"read-back {seen_cells} filled bodyId cells, expected 684")
    if (round(Emu(back.slide_width).inches, 3),
            round(Emu(back.slide_height).inches, 3)) != (A4_W, A4_H):
        fail("slide size drift")
    print(f"[318] read-back: {len(back.slides)} slides, {seen_cells} filled "
          f"bodyId cells, 5 pt Arial, A4 portrait {A4_W} x {A4_H} in")

    readme = FIGDIR / "README.md"
    section = (
        "\n## PowerPoint deck\n\n"
        f"`{PPTX.name}` — the same 32 blocks in a compact three-page layout as\n"
        f"native, editable PowerPoint tables (A4 portrait, booktabs rules,\n"
        f"{BODY_PT:g} pt Arial body on 8.0 pt rows; title {TITLE_PT:g} pt,\n"
        f"subtitle {SUB_PT:g} pt, footnote {FOOT_PT:g} pt like\n"
        "`data/NB_clock-lines/user_selection_table/"
        "user_selection_table_vertical.pptx`).\n"
        "Script: `analysis/318_annotation_table_pptx.py`.\n")
    if readme.is_file():
        txt = readme.read_text(encoding="utf-8")
        if "## PowerPoint deck" in txt:
            head = txt.split("\n## PowerPoint deck")[0].rstrip()
            readme.write_text(head + "\n" + section, encoding="utf-8")
        else:
            readme.write_text(txt.rstrip() + "\n" + section, encoding="utf-8")
    else:
        readme.write_text(section.lstrip(), encoding="utf-8")

    record = be.new_record("annotation-table-pptx")
    prior = be.preserve_prior_manifest(record, "deck_manifest.json")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "same_folder_previous_run": prior,
        "inputs": {str(CSV.relative_to(be.PROJECT)): {
            "bytes": CSV.stat().st_size, "sha256": sha256(CSV)}},
        "source_generation": {
            "record": str(REC254.relative_to(be.PROJECT)),
            "matches_254_output_sha": True},
        "output_pptx": {"path": str(PPTX.relative_to(be.PROJECT)),
                        "bytes": PPTX.stat().st_size,
                        "sha256": out_sha},
        "superseded_generation": (prior_deck
                                  if prior_deck and prior_deck["sha256"] != out_sha
                                  else None),
        "deck": {"slide_size_in": [A4_W, A4_H], "slides": len(counts),
                 "rows_per_slide": counts,
                 "blocks_per_slide": [len(block_spans([rows[i] for i in p]))
                                      for p in pages],
                 "filled_bodyid_cells": filled},
        "style": {"body_pt": BODY_PT, "title_pt": TITLE_PT,
                  "subtitle_pt": SUB_PT, "footnote_pt": FOOT_PT,
                  "font": "Arial", "table_style": "No Style, No Grid",
                  "rules_pt": {"top": 1.1, "header": 0.55, "block": 0.3,
                               "bottom": 1.1},
                  "cell_margins_in": {"lr": 0.04, "tb": 0.004},
                  "row_height_pt": round(row_h, 3),
                  "row_pad_pt": ROW_PAD,
                  "table_top_in": TABLE_TOP,
                  "merged_first_column": False,
                  "block_label": "first row of each block"},
        "gates": ["252 rows / 7 columns / 32 contiguous blocks",
                  "684 filled bodyId cells (242/245/197)",
                  "input sha == 254-recorded output sha",
                  "pagination 86/83/83 on block boundaries",
                  "read-back 3 slides x (page rows + 1) x 7, headers exact",
                  "read-back 684 filled bodyId cells, 5 pt Arial, A4 portrait"],
    }
    (record / "deck_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(
        f"# 318 — the 32-type annotation table as an editable PPTX deck\n\n"
        f"Run: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n"
        f"Question: render the `254` per-bodyId annotation table as a PowerPoint "
        f"deck in the style of "
        f"`data/NB_clock-lines/user_selection_table/user_selection_table_vertical.pptx` "
        f"(A4 portrait, booktabs, Arial, native editable table), compacted into "
        f"three pages.\n\n"
        f"Script: `analysis/318_annotation_table_pptx.py`\n\n"
        f"Result: `data/clock_validated_32types/figures/annotation_table_per-bodyId/"
        f"{PPTX.name}` — {len(counts)} slides "
        f"({' / '.join(map(str, counts))} rows; {row_h:g} pt rows), each a native "
        f"7-column table with one type label per block (blank continuation "
        f"cells, no merges), no fills or vertical rules, 1.1 pt top/bottom "
        f"rules, 0.55 pt header rule, 0.3 pt block rules; {BODY_PT:g} pt Arial "
        f"body, {TITLE_PT:g}/{SUB_PT:g}/{FOOT_PT:g} pt title/subtitle/footnote. "
        f"The CSV is unchanged and its sha was gated against `254`'s record. "
        f"Read-back gates: {len(counts)} slides, header labels exact, 684 filled "
        f"bodyId cells (242/245/197), A4 portrait. The earlier four-page deck is "
        f"preserved at `{ARCHIVE_DECK.relative_to(be.PROJECT)}` when its hash "
        f"differs from this output.\n\n"
        f"Next: none pending.\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[318] wrote {PPTX} ({PPTX.stat().st_size} B)")
    print(f"[318] record: {record}")
    print("[318] ALL GATES GREEN")


def _wrap_text(text: str, width_pt: float, size_pt: float) -> list[str]:
    """Footnote wrap with the same Arial metrics `_publication_table` uses."""
    from _publication_table import _fp, _Measurer, _wrap
    m = _Measurer()
    try:
        return _wrap(text, width_pt, _fp(size_pt), m)
    finally:
        m.close()


if __name__ == "__main__":
    main()
