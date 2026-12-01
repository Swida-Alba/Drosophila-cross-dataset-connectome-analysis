#!/usr/bin/env python
"""220 — labeling matrix of the user's manual selection.

Question
    Which clock type does each manually selected line label, according to the
    user's own workbook? The matrix is the assignment itself — no NeuronBridge
    rank, coverage or matched-cell data enters it.

Method
    Read `selected_lines.csv`, which `217` normalizes from
    `data/NB_clock-lines/user_selection.xlsx` (s-CPDN3 shorthand expanded, the
    combined `5th-LNv and LNd_CRY+_ITP+` cell applied to both types, `/` = no
    selection, query-marked tokens cleaned and reported). The workbook lists
    lines without ranking them, so the matrix is pure appearance: a cell is
    filled exactly where the user wrote that line under that type, and nothing
    in this script reads a score, rank or coverage. Rows follow the order the
    lines appear in the workbook (row by row, left to right within each cell);
    columns follow the canonical 32-type order.

Inputs
    data/NB_clock-lines/selected/selected_lines.csv
    data/clock_validated_32types/clock_32types_dictionary.csv

Outputs
    data/NB_clock-lines/selected/matrix/line_type_matrix.csv
    data/NB_clock-lines/selected/matrix/line_type_matrix_long.csv
    data/NB_clock-lines/selected/matrix/line_type_matrix.{png,svg,html}
    data/NB_clock-lines/selected/matrix/matrix_summary.md

Run
    python analysis/220_selected_line_type_matrix.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SEL = be.PROJECT / "data" / "NB_clock-lines" / "selected" / "selected_lines.csv"
DICT = be.PROJECT / "data" / "clock_validated_32types" / "clock_32types_dictionary.csv"
OUT = be.PROJECT / "data" / "NB_clock-lines" / "selected" / "matrix"
FILL = "#b2182b"
EMPTY = "#f4f4f4"

plt.rcParams.update({
    "svg.fonttype": "none",          # editable text in PowerPoint
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
})


def build() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    sel = pd.read_csv(SEL)
    types = pd.read_csv(DICT).type32.tolist()
    assigned = sel.pivot_table(index="line", columns="clock_type",
                               values="appearance_in_cell", aggfunc="min")
    first_seen = sel.groupby("line").agg(source_row=("source_row", "min"),
                                        appearance_in_cell=("appearance_in_cell", "min"))
    first_seen["key"] = first_seen.source_row * 1000 + first_seen.appearance_in_cell
    lines = first_seen.sort_values("key", kind="stable").index.tolist()
    mat = assigned.reindex(index=lines, columns=types)
    long = sel[["clock_type", "line", "appearance_in_cell", "source_label",
                "source_row"]].copy()
    long["n_assigned"] = long.line.map(mat.notna().sum(axis=1))
    return mat, long, types


def figure(mat: pd.DataFrame, types: list[str], path_png: Path,
           path_svg: Path) -> None:
    rows, cols = mat.index.tolist(), mat.columns.tolist()
    data = (mat.notna().to_numpy(dtype=float))
    gutter = 7.0
    fig, ax = plt.subplots(figsize=(0.30 * len(cols) + 3.0,
                                    0.155 * len(rows) + 1.9))
    ax.imshow(np.ma.masked_where(data == 0, data), cmap=matplotlib.colors.
              LinearSegmentedColormap.from_list("assigned", [FILL, FILL]),
              vmin=0, vmax=1, aspect="equal")
    ax.set_facecolor(EMPTY)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=90, fontsize=7.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows, fontsize=6.8)
    ax.set_xlim(-gutter - 0.5, len(cols) - 0.5)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    for r in range(len(rows)):
        for c in range(len(cols)):
            if data[r, c]:
                ax.add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1,
                                           facecolor=FILL, edgecolor="#7a0f1f",
                                           lw=0.4))
    first = [mat.iloc[r].first_valid_index() or "" for r in range(len(rows))]
    start = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or first[i] != first[start]:
            ax.axhline(i - 0.5, color="#444444", lw=1.0)
            mid = (start + i - 1) / 2
            ax.text(-gutter + 0.3, mid, first[start], fontsize=7.2,
                    style="italic", color="#111111", ha="left", va="center")
            ax.plot([-gutter + 0.1, -gutter + 0.1], [start - 0.4, i - 0.6],
                    color="#666666", lw=0.8)
            if i < len(rows):
                start = i
    for r, row in enumerate(rows):
        n = int(mat.iloc[r].notna().sum())
        ax.annotate(str(n), (len(cols) - 0.42, r), fontsize=6.2, va="center",
                    ha="left", color="#333333", annotation_clip=False)
    ax.set_title("Manual selection — lines × clock types\n"
                 "filled cell = the user assigned that line to that type · "
                 "italic gutter = the type the line was first selected for · "
                 "right number = types this line is assigned to",
                 fontsize=8.4, pad=10)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    fig.savefig(path_png, dpi=300, bbox_inches="tight")
    fig.savefig(path_svg, bbox_inches="tight")
    plt.close(fig)


def html_view(mat: pd.DataFrame, long: pd.DataFrame, path: Path) -> None:
    cols = mat.columns.tolist()
    by_line = long.groupby("line")
    head = "".join(f"<th class=t title='{c}'>{c}</th>" for c in cols)
    body, prev = [], None
    for line in mat.index:
        grp = mat.loc[line].first_valid_index()
        if grp != prev:
            body.append(f"<tr><td colspan='{len(cols) + 3}' class=grp>"
                        f"{grp}</td></tr>")
            prev = grp
        tds = []
        for c in cols:
            v = mat.at[line, c]
            if pd.isna(v):
                tds.append("<td class=none></td>")
                continue
            rec = by_line.get_group(line)
            where = rec[rec.clock_type == c]
            n = int(where.iloc[0].source_row)
            tds.append(f"<td class=hit title='{line} appears under {c} — "
                       f"workbook row {n}'>&#10003;</td>")
        names = ", ".join(mat.loc[line].dropna().index.tolist())
        n_assigned = int(mat.loc[line].notna().sum())
        body.append(f"<tr><th class=ln>{line}</th>"
                    f"<td class=meta>{names}</td>"
                    f"<td class=meta>{n_assigned}</td>"
                    f"{''.join(tds)}</tr>")
    path.write_text(f"""<style>
body{{font-family:Arial,Helvetica,sans-serif;margin:8px}}
table{{border-collapse:collapse;font-size:9px}}
th,td{{border:1px solid #e6e6e6;padding:1px 2px;text-align:center;height:13px}}
th.ln{{text-align:right;font-weight:normal;white-space:nowrap}}
th.t{{writing-mode:vertical-rl;height:96px;font-weight:normal;white-space:nowrap}}
td.hit{{background:{FILL};color:#fff;font-weight:bold}}
td.none{{background:{EMPTY}}}
td.meta{{color:#444;font-size:8px;white-space:nowrap}}
tr.grp td{{background:#fff;text-align:left;font-style:italic;color:#222;padding-top:5px}}
caption{{caption-side:top;text-align:left;font-size:11px;padding:4px 0}}
</style>
<table><caption>Manual labeling matrix: the {len(mat)} lines of
`clock_lines_selected.xlsx` against the 32 clock types. A tick is an assignment
the user made; hover for its workbook row and position within that cell.</caption>
<tr><th></th><th>assigned&nbsp;to</th><th>#types</th>{head}</tr>
{''.join(body)}</table>""")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mat, long, types = build()
    mat.notna().astype(int).to_csv(OUT / "line_type_matrix.csv")
    long.to_csv(OUT / "line_type_matrix_long.csv", index=False)
    figure(mat, types, OUT / "line_type_matrix.png",
           OUT / "line_type_matrix.svg")
    html_view(mat, long, OUT / "line_type_matrix.html")

    counts = mat.notna().sum(axis=1)
    per_type = mat.notna().sum()
    multi = int((counts > 1).sum())
    empty_cols = [t for t in types if per_type[t] == 0]
    summary = [
        "# Labeling matrix of the manual selection",
        "",
        "Built from `data/NB_clock-lines/user_selection.xlsx` only — no "
        "NeuronBridge rank, coverage or matched-cell data.",
        "",
        f"- **{len(mat)} lines × {len(types)} types = {len(mat) * len(types)} "
        f"cells**, **{int(mat.notna().sum().sum())} filled** "
        f"({mat.notna().sum().sum() / (len(mat) * len(types)):.1%}).",
        f"- lines assigned to one type: **{int((counts == 1).sum())}**; to two "
        f"types: **{multi}** (all from the combined "
        f"`5th-LNv and LNd_CRY+_ITP+` cell).",
        f"- types with at least one assigned line: **{len(types) - len(empty_cols)}**; "
        f"types with none: **{', '.join(empty_cols) or 'none'}**.",
        f"- lines per type: "
        f"{', '.join(f'{t} {int(v)}' for t, v in per_type[per_type > 0].items())}.",
        "",
        "Files: `line_type_matrix.csv` (1 = assigned), "
        "`line_type_matrix_long.csv` (clock_type, line, appearance_in_cell, "
        "source_label, source_row), `line_type_matrix.png` / `.svg` (figure), "
        "`line_type_matrix.html` (hoverable table with workbook cell provenance).",
        "",
    ]
    (OUT / "matrix_summary.md").write_text("\n".join(summary))
    print(f"[220] {len(mat)} lines x {len(types)} types, "
          f"{int(mat.notna().sum().sum())} assignments; multi-type lines "
          f"{multi}; types with none: {empty_cols}")
    print(f"[220] wrote {OUT}")


if __name__ == "__main__":
    main()
