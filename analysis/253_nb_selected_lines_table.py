#!/usr/bin/env python
"""253 — publication table of the user's selected split-GAL4 driver lines.

Question
    The user hand-picked split-GAL4 driver lines for the 32 clock neuron types
    in a workbook (stored here as `data/NB_clock-lines/user_selection.xlsx`,
    copied from the Desktop on 2026-11-13). Render that selection as a
    research-article-quality table: one row per clock type in the canonical
    32-type order, its selected lines, and the line count, grouped non-DN3 / DN3.

How
    Read the workbook and normalize it exactly as `217` does (shorthand
    `a1` -> `s-CPDN3a1`, the shared `5th-LNv and LNd_CRY+_ITP+` row expanded to
    both types, `/` = no selection, a trailing `?` stripped, duplicate lines
    deduped). The workbook is authoritative and user-editable, so the normalized
    pairs are cross-checked against the already-delivered
    `selected/selected_lines.csv` and any drift is REPORTED (the `selected/`
    PDFs lag the workbook), not gated; pairs absent from the split-GAL4 screen
    are likewise reported. Lay the rows out in `docs/type_order.md`'s canonical
    32 order and draw a booktabs table (5 pt Arial, A4 portrait, real-text
    PPT-safe SVG + 300 dpi PNG) through `_publication_table.render_table`.

Inputs
    data/NB_clock-lines/user_selection.xlsx        (Sheet1: clock type, lines)
    data/NB_clock-lines/selected/selected_lines.csv (normalization gate)
    docs/type_order.md                              (canonical 32 order)

Outputs
    data/NB_clock-lines/user_selection_table/user_selection_table.png / .svg
    data/NB_clock-lines/user_selection_table/user_selection_table.csv
    data/NB_clock-lines/user_selection_table/README.md
    records/<date>_nb-selected-driver-lines-table/ (record.md, manifest, provenance)

Run
    python analysis/253_nb_selected_lines_table.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import drocat_backend as be  # noqa: E402
from _publication_table import (A4_PORTRAIT, Column, a4_style,  # noqa: E402
                                balanced_two_way, render_column_groups,
                                render_table)

be.use_drocat()

NB = be.PROJECT / "data" / "NB_clock-lines"
XLSX = NB / "user_selection.xlsx"
SEL_CSV = NB / "selected" / "selected_lines.csv"
SPLIT_ALL = NB / "clock_type_split_lines_all.csv"
ORDER_DOC = be.PROJECT / "docs" / "type_order.md"
OUT = NB / "user_selection_table"

ABBREV = {k: f"s-CPDN3{k}" for k in
          ["a1", "a2", "ab1", "b1", "bd1", "c1", "c2", "cd1", "d1", "d2",
           "d3", "e1", "e2"]}
SKIP_TOKENS = {"", "/", "\\", "-", "--", "–", "—", ".", "none", "n/a", "na"}


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canonical_order() -> list[tuple[str, str]]:
    """docs/type_order.md -> [(type32, category)] in the canonical 32 order."""
    rows = []
    for line in ORDER_DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|\s*([A-Za-z0-9_+\-]+)\s*\|\s*"
                     r"(non-DN3|DN3)\s*\|", line.strip())
        if m:
            rows.append((m.group(2), m.group(3)))
    if len(rows) != 32 or len({t for t, _ in rows}) != 32:
        fail(f"{ORDER_DOC.name}: parsed {len(rows)} canonical types, expected 32")
    return rows


def read_selection() -> tuple[dict, list]:
    """Workbook -> {type32: [lines in workbook order]}, plus interpretation log."""
    import openpyxl
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Sheet1"]
    sel: dict[str, list[str]] = {}
    log = []
    for i, (cell_type, cell_lines) in enumerate(
            ws.iter_rows(min_row=2, values_only=True), start=2):
        if not cell_type or not cell_lines:
            continue
        tokens = []
        for raw in (x.strip() for x in re.split(r"[;,\n]", str(cell_lines))
                    if x.strip()):
            if raw.lower() in SKIP_TOKENS:
                log.append(f"row {i} {str(cell_type).strip()!r}: {raw!r} = no selection")
                continue
            token = raw.rstrip(" ?")
            if token != raw:
                log.append(f"row {i} {str(cell_type).strip()!r}: {raw!r} -> {token!r}")
            tokens.append(token)
        types = []
        for part in re.split(r"\s+and\s+", str(cell_type).strip()):
            part = part.strip()
            types.append(ABBREV.get(part, part))
        if len(types) > 1:
            log.append(f"row {i}: {str(cell_type).strip()!r} shared by {types}")
        for t in types:
            bucket = sel.setdefault(t, [])
            for tok in tokens:
                if tok not in bucket:
                    bucket.append(tok)
                else:
                    log.append(f"row {i} {t}: duplicate {tok!r} dropped")
    return sel, log


def main():
    print(f"[253] selected driver-line table — {datetime.now():%Y-%m-%d %H:%M:%S}")
    order = canonical_order()
    sel, log = read_selection()
    for entry in log:
        print(f"[253] workbook: {entry}")

    # The workbook is authoritative and user-editable; `selected/selected_lines.csv`
    # is the older normalization behind the delivered PDFs, so a difference is
    # reported as drift (the PDFs lag), not treated as a failure.
    ref = pd.read_csv(SEL_CSV, dtype=str, keep_default_na=False)
    ref_pairs = set(zip(ref["clock_type"], ref["line"]))
    got_pairs = {(t, l) for t, ls in sel.items() for l in ls}
    added, removed = sorted(got_pairs - ref_pairs), sorted(ref_pairs - got_pairs)
    drift = {"added_vs_selected_lines_csv": [list(p) for p in added],
             "removed_vs_selected_lines_csv": [list(p) for p in removed]}
    if added or removed:
        print(f"[253] drift vs {SEL_CSV.name}: +{len(added)} {added}, "
              f"-{len(removed)} {removed} (selected/ PDFs lag the workbook)")
    else:
        print(f"[253] selection matches {SEL_CSV.name}")
    print(f"[253] workbook: {len(got_pairs)} (type, line) pairs over "
          f"{sum(1 for v in sel.values() if v)} types")

    split = pd.read_csv(SPLIT_ALL, dtype=str, keep_default_na=False)
    known_pairs = set(zip(split["clock_type"], split["line"]))
    unknown = sorted(got_pairs - known_pairs)
    if unknown:
        print(f"[253] NOTE {len(unknown)} pairs absent from the split-GAL4 "
              f"screen: {unknown[:6]}")
    drift["pairs_absent_from_split_screen"] = [list(p) for p in unknown]

    known = {t for t, _ in order}
    if set(sel) - known:
        fail(f"selected types outside the canonical 32: {sorted(set(sel) - known)}")

    # build table rows in canonical order
    rows = []
    for t, cat in order:
        lines = sel.get(t, [])
        rows.append({"class": cat, "type": t,
                     "lines": ", ".join(lines) if lines else "—",
                     "n": len(lines)})
    n_sel = sum(r["n"] for r in rows)
    n_types = sum(1 for r in rows if r["n"] > 0)
    print(f"[253] table: 32 types, {n_types} with a selection, {n_sel} lines total")

    OUT.mkdir(parents=True, exist_ok=True)
    tab_csv = OUT / "user_selection_table.csv"
    pd.DataFrame(rows).to_csv(tab_csv, index=False, lineterminator="\n")

    # One continuous table printed as left/right parts so the body occupies
    # only the taller part's height instead of all 32 rows stacked.
    panel_cols = [
        Column("type", "Neuron type", width=60, align="left",
               fontsize=5, wrap=False),
        Column("lines", "Split-GAL4 line", width=188, align="left", fontsize=5),
    ]
    style = a4_style(5.0)
    # One continuous canonical-order table, split into left/right parts at the
    # point that minimizes the taller part's height (lands after l-CPDN3); the
    # shorter (left) part is stretched so both bottom rules align.
    gutter = 12.0
    panel_w = (A4_PORTRAIT[0] - 2 * style.margin - gutter) / 2
    left, right, split_k = balanced_two_way(panel_cols, rows, style, panel_w)
    print(f"[253] balanced split after row {split_k} "
          f"({rows[split_k - 1]['type']}): left {len(left)} / right {len(right)}")
    groups = [
        {"heading": None, "columns": panel_cols, "rows": left},
        {"heading": None, "columns": panel_cols, "rows": right},
    ]
    title = "Selected split-GAL4 driver lines for the 32 clock neuron types"
    subtitle = ("Clock population: FAFB circadian_clock (242 neurons) regrouped "
                "into 32 types; canonical order, read down the left part then "
                "the right.")
    footnote = ("Lines are FlyLight split-GAL4 drivers hand-selected from the "
                "per-type top-30 screen (data/NB_clock-lines). — = no line "
                "selected. 5th-LNv and LNd_CRY+_ITP+ share one workbook "
                "selection; line order follows the workbook.")
    info = render_column_groups(groups, out_base=OUT / "user_selection_table",
                                page_size=A4_PORTRAIT, style=style, title=title,
                                subtitle=subtitle, footnote=footnote,
                                stretch=True)
    # Additive single-column variant: all 32 rows stacked, one A4 portrait page.
    vert_cols = [
        Column("type", "Neuron type", width=80, align="left",
               fontsize=5, wrap=False),
        Column("lines", "Split-GAL4 line", width=430, align="left", fontsize=5),
    ]
    vert = render_table(vert_cols, rows,
                        out_base=OUT / "user_selection_table_vertical",
                        title=title,
                        subtitle=("Clock population: FAFB circadian_clock (242 "
                                  "neurons) regrouped into 32 types; canonical "
                                  "type order, single column."),
                        footnote=footnote, style=style, page_size=A4_PORTRAIT)
    infos = [info] + vert
    for info in infos:
        extra = (f", {info['panels']} parts, body {info['body_height_pt']:.0f} pt"
                 if "panels" in info else ", single column")
        print(f"[253] wrote {Path(info['png']).name} + .svg "
              f"({info['width_pt']:.0f}x{info['height_pt']:.0f} pt{extra}, "
              f"{info['svg_text_objects']} text objects)")
        if info["svg_text_objects"] < 32:
            fail("SVG carries too few real text objects — fonttype not 'none'?")

    # README + manifest + record
    (OUT / "README.md").write_text(
        "# user_selection_table — the selected driver lines as an article table\n\n"
        "A publication-quality rendering of the user's hand-picked split-GAL4\n"
        "driver lines as ONE continuous canonical-order table\n"
        "(`docs/type_order.md`), columns `Neuron type` / `Split-GAL4 line` (no\n"
        "count column). Two layouts, both 5 pt Arial on one A4 portrait page:\n"
        "left/right parts (split after l-CPDN3, left stretched to the right's\n"
        "height) and a single-column vertically merged variant.\n\n"
        "## Source\n\n"
        "- Selection: `../user_selection.xlsx` (Sheet1, `clock type` +\n"
        "  `;`-separated `lines`), the user's Desktop file copied 2026-11-13.\n"
        "- Normalized exactly as `analysis/217_nb_splitgal4_selected_pdfs.py`;\n"
        "  cross-checked against `../selected/selected_lines.csv` (drift is\n"
        "  reported, not gated: the workbook is authoritative and the\n"
        "  `selected/` PDFs lag it) and against the split-GAL4 screen.\n"
        "- Script: `analysis/253_nb_selected_lines_table.py`.\n\n"
        "## Files\n\n"
        "- `user_selection_table.png` / `.svg` — left/right parts, left\n"
        "  stretched to the right's height (real-text PPT-safe SVG, 300 dpi PNG).\n"
        "- `user_selection_table_vertical.png` / `.svg` — the same table as one\n"
        "  vertically merged column on one A4 portrait page.\n"
        "- `user_selection_table.csv` — `class, type, lines, n` per type (the\n"
        "  count is kept in the data even though the figure omits it).\n\n"
        f"## Counts\n\n32 types, {n_types} with a selection, {n_sel} (type, line) "
        "pairs.\nTypes with no selection: "
        + ", ".join(r["type"] for r in rows if r["n"] == 0) + ".\n",
        encoding="utf-8")

    record = be.new_record("nb-selected-driver-lines-table")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "inputs": {str(p.relative_to(be.PROJECT)): {"bytes": p.stat().st_size,
                                                    "sha256": sha256(p)}
                   for p in (XLSX, SEL_CSV, SPLIT_ALL, ORDER_DOC)},
        "outputs": {str(Path(i["png"]).relative_to(be.PROJECT)):
                    {"bytes": Path(i["png"]).stat().st_size,
                     "sha256": sha256(Path(i["png"]))} for i in infos},
        "svg": {str(Path(i["svg"]).relative_to(be.PROJECT)):
                {"text_objects": i["svg_text_objects"]} for i in infos},
        "table_csv": str(tab_csv.relative_to(be.PROJECT)),
        "shape": {"types": 32, "types_with_selection": n_types,
                  "selected_pairs": n_sel,
                  "types_without_selection": [r["type"] for r in rows if r["n"] == 0]},
        "workbook_interpretation": log,
        "selection_drift": drift,
        "gates": ["every selected type is in the canonical 32",
                  "drift vs selected/selected_lines.csv reported (workbook "
                  "authoritative; selected/ PDFs lag)",
                  "pairs absent from the split-GAL4 screen reported",
                  "SVG real-text object count >= 32"],
    }
    be.preserve_prior_manifest(record, "table_manifest.json")
    (record / "table_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(
        f"# 253 — selected split-GAL4 driver-line table\n\n"
        f"Run: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n"
        f"Question: render the user's hand-picked driver lines "
        f"(`data/NB_clock-lines/user_selection.xlsx`, copied from the Desktop "
        f"2026-11-13) as a research-article-quality table.\n\n"
        f"Script: `analysis/253_nb_selected_lines_table.py`\n\n"
        f"Inputs: the stored workbook + `selected/selected_lines.csv` "
        f"(drift cross-check) + the split-GAL4 screen + `docs/type_order.md` "
        f"(canonical order).\n\n"
        f"Result: `data/NB_clock-lines/user_selection_table/"
        f"user_selection_table.png/.svg` — a booktabs table as one continuous "
        f"canonical-order sequence printed in balanced left/right parts "
        f"(split after l-CPDN3), 32 types, "
        f"{n_types} types with a selection and "
        f"{n_sel} (type, line) pairs. Normalization is identical to `217`. The "
        f"workbook is authoritative: drift vs the delivered "
        f"`selected_lines.csv` is +{len(added)}/-{len(removed)} pairs (the "
        f"`selected/` PDFs lag the workbook). The SVG carries "
        f"real Arial text at 5 pt on an A4 portrait page (PPT-safe).\n\n"
        f"Next: none pending.\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[253] record: {record}")
    print("[253] ALL GATES GREEN")


if __name__ == "__main__":
    main()