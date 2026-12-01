#!/usr/bin/env python
"""305 — the selected driver lines as a PowerPoint table (A4 portrait, 8 pt).

Question
    The vertical A4 table exists as PNG/SVG (`253`). The user wants an editable
    PowerPoint version of that same table with 8 pt type, for dropping into a
    deck.

Method
    Read `user_selection_table.csv` — `253`'s output, already in canonical
    32-type order with `lines` (display order, bolded first) and `specific`
    (the user's bold-marked, type-specific lines). Draw a booktabs table on an
    A4 portrait slide with python-pptx: no fills, no vertical rules, heavy top
    and bottom rules and a light rule under the header, Arial 8 pt, each
    type-specific line as its own **bold** run inside the cell.

Inputs
    data/NB_clock-lines/user_selection_table/user_selection_table.csv

Outputs
    data/NB_clock-lines/user_selection_table/user_selection_table_vertical.pptx

Run
    python analysis/305_selected_lines_pptx.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

OUT = be.PROJECT / "data" / "NB_clock-lines" / "user_selection_table"
CSV = OUT / "user_selection_table.csv"
PPTX = OUT / "user_selection_table_vertical.pptx"

A4_W, A4_H = 8.268, 11.693          # inches, portrait — same page as `253`
BODY_PT = 8.0
TITLE_PT = 12.0
FOOT_PT = 7.5
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x44, 0x44, 0x44)


def _rule(cell, *, top=None, bottom=None) -> None:
    """Set a cell's top/bottom border width in points (None = no line)."""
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


def _plain_table_style(table) -> None:
    """Strip banding and the theme table style (booktabs needs neither)."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    style = tblPr.makeelement(qn("a:tableStyleId"), {})
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # No Style, No Grid
    tblPr.append(style)


def _fill_cell(cell, text_runs, *, bold_all=False, color=BLACK) -> None:
    cell.margin_left = Inches(0.04)
    cell.margin_right = Inches(0.04)
    cell.margin_top = Inches(0.004)
    cell.margin_bottom = Inches(0.004)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    for text, is_bold in text_runs:
        run = p.add_run()
        run.text = text
        run.font.size = Pt(BODY_PT)
        run.font.name = "Arial"
        run.font.bold = bool(is_bold or bold_all)
        run.font.color.rgb = color


def _line_runs(lines: str, specific: str) -> list[tuple[str, bool]]:
    """Split a cell into (text, bold) runs, comma included in the core run."""
    names = [x.strip() for x in str(lines).split(",") if x.strip()]
    marks = {x.strip() for x in str(specific).split(",") if x.strip()}
    runs: list[tuple[str, bool]] = []
    for i, name in enumerate(names):
        tail = ", " if i < len(names) - 1 else ""
        runs.append((f"{name}{tail}", name in marks))
    return runs or [("—", False)]


def main() -> None:
    df = pd.read_csv(CSV, keep_default_na=False)
    if len(df) != 32:
        raise SystemExit(f"[305] expected 32 rows, got {len(df)}")

    prs = Presentation()
    prs.slide_width = Inches(A4_W)
    prs.slide_height = Inches(A4_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])       # blank

    margin = Inches(0.5)
    top = Inches(0.45)

    def textbox(y, text, size, bold=False, color=BLACK, height=0.28):
        box = slide.shapes.add_textbox(margin, y, Inches(A4_W - 1.0),
                                       Inches(height))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size)
        r.font.name = "Arial"
        r.font.bold = bold
        r.font.color.rgb = color
        return box

    textbox(top, "Selected split-GAL4 driver lines for the 32 clock neuron "
                 "types", TITLE_PT, bold=True)
    textbox(Inches(0.78), "Clock population: FAFB circadian_clock (242 neurons) "
                          "regrouped into 32 types; canonical order.",
            BODY_PT, color=GREY)

    n = len(df) + 1
    y0 = Inches(1.12)
    row_h = Emu(int(Inches(0.27)))
    width = Inches(A4_W - 1.0)
    shape = slide.shapes.add_table(n, 2, margin, y0, width,
                                   row_h * n)
    table = shape.table
    _plain_table_style(table)
    table.columns[0].width = Inches(1.55)
    table.columns[1].width = Emu(int(width) - int(Inches(1.55)))
    for r in range(n):
        table.rows[r].height = row_h

    _fill_cell(table.cell(0, 0), [("Neuron type", True)], bold_all=True)
    _fill_cell(table.cell(0, 1), [("Split-GAL4 line", True)], bold_all=True)
    _rule(table.cell(0, 0), top=1.1, bottom=0.55)
    _rule(table.cell(0, 1), top=1.1, bottom=0.55)

    for i, row in df.iterrows():
        r = i + 1
        cell_type = table.cell(r, 0)
        cell_lines = table.cell(r, 1)
        _fill_cell(cell_type, [(str(row["type"]), False)])
        _fill_cell(cell_lines, _line_runs(row["lines"], row["specific"]))
        if r == n - 1:
            _rule(cell_type, bottom=1.1)
            _rule(cell_lines, bottom=1.1)

    foot_y = y0 + row_h * n + Inches(0.16)
    textbox(foot_y,
            "Lines are FlyLight split-GAL4 drivers hand-selected from the "
            "per-type top-30 screen (data/NB_clock-lines). — = no line "
            "selected. Bold = the type-specific lines the user marked in the "
            "workbook; they are listed first in each cell. 5th-LNv and "
            "LNd_CRY+_ITP+ share one workbook selection; line order follows "
            "the workbook.", FOOT_PT, color=GREY, height=0.5)

    prs.save(PPTX)
    print(f"[305] wrote {PPTX} — {n} rows x 2 cols, {BODY_PT:g} pt Arial, "
          f"A4 portrait ({A4_W} x {A4_H} in)")
    print(f"[305] bolded runs: {int(df.n_bold.sum())} across "
          f"{int((df.n_bold > 0).sum())} types")


if __name__ == "__main__":
    main()
