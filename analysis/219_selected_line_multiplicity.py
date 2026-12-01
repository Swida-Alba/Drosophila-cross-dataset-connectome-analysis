#!/usr/bin/env python
"""219 — how many clock types each selected line actually labels.

Question
    The selection assigns one line to one clock type (or to the combined
    `5th-LNv and LNd_CRY+_ITP+` cell). Which of those lines are type-specific,
    and which does the full split-GAL4 search return for many other types too?

Method
    Join `selected_lines.csv` against `clock_type_split_lines_all.csv` — every
    (type, line) pair the NeuronBridge search matched, with its rank inside that
    type. For each selected line: the types it was selected for, the number of
    types that matched it at all, its rank in its own type versus the best rank
    it earns elsewhere, and its five strongest types. A line is `exclusive` when
    exactly one clock type matched it, and `clean` when the types that matched it
    are precisely the types it was selected for.

Inputs
    data/NB_clock-lines/selected/selected_lines.csv
    data/NB_clock-lines/clock_type_split_lines_all.csv

Outputs
    data/NB_clock-lines/selected/line_type_multiplicity.csv
    data/NB_clock-lines/selected/multiplicity_summary.md

Run
    python analysis/219_selected_line_multiplicity.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SEL = be.PROJECT / "data" / "NB_clock-lines" / "selected" / "selected_lines.csv"
ALL = be.PROJECT / "data" / "NB_clock-lines" / "clock_type_split_lines_all.csv"
OUT_CSV = SEL.parent / "line_type_multiplicity.csv"
OUT_MD = SEL.parent / "multiplicity_summary.md"
TOP_K = 5


def main() -> None:
    sel = pd.read_csv(SEL)
    a = pd.read_csv(ALL)[["clock_type", "line", "rank_split", "weighted_score",
                          "coverage_ratio", "matched_cells"]]
    selected_for = sel.groupby("line").clock_type.agg(
        lambda x: sorted(set(x))).rename("selected_for").reset_index()
    lines = selected_for.line.tolist()
    sub = a[a.line.isin(lines)].copy()

    rows = []
    for line in lines:
        per = sub[sub.line == line].sort_values("rank_split")
        mine = selected_for.loc[selected_for.line == line, "selected_for"].iloc[0]
        other = per[~per.clock_type.isin(mine)]
        top = "; ".join(f"{t}(#{int(r)})" for t, r in
                        zip(per.clock_type.head(TOP_K), per.rank_split.head(TOP_K)))
        rows.append({
            "line": line,
            "selected_for": ",".join(mine),
            "n_selected": len(mine),
            "n_types_matched": int(per.clock_type.nunique()),
            "exclusive": int(per.clock_type.nunique()) == 1,
            "clean": set(per.clock_type) == set(mine),
            "rank_in_selected": "; ".join(
                f"{t}(#{int(r)})" for t, r in
                zip(per.loc[per.clock_type.isin(mine)].clock_type,
                    per.loc[per.clock_type.isin(mine)].rank_split)),
            "best_rank_other": int(other.rank_split.min()) if len(other) else None,
            "other_type": other.clock_type.iloc[0] if len(other) else "",
            "top5_types": top,
            "matched_cells_max": int(per.matched_cells.max()),
        })
    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)

    in_sel_dup = (sel.groupby("line").clock_type.agg(list).reset_index())
    in_sel_dup = in_sel_dup[in_sel_dup.clock_type.map(len) > 1]

    lines_md = [
        "# Which selected lines label more than one clock type",
        "",
        f"Selection: **{len(sel)} (type, line) pairs over "
        f"{sel.clock_type.nunique()} types**, **{sel.line.nunique()} unique "
        f"lines**. Ranks are `rank_split` within each type in "
        "`clock_type_split_lines_all.csv`.",
        "",
        "## 1. Duplicated inside the workbook",
        "",
        f"**{len(in_sel_dup)} lines** are listed under more than one type in the "
        "sheet itself — all of them come from the single "
        "`5th-LNv and LNd_CRY+_ITP+` cell, which applies its five lines to both "
        "types:",
        "",
        "| line | types in the workbook |",
        "| ---- | ---- |",
    ] + [
        f"| `{r.line}` | {', '.join(r.clock_type)} |"
        for r in in_sel_dup.sort_values("line").itertuples()
    ] + [
        "",
        "## 2. Multi-type in the full search",
        "",
        f"Of the {out.line.nunique()} unique selected lines, "
        f"**{int((~out.exclusive).sum())} matched more than one clock type** in "
        "the split-GAL4 search and "
        f"**{int(out.exclusive.sum())} are exclusive** to the type they were "
        f"selected for. **{int(out.clean.sum())}** are `clean`: the types that "
        "matched them are exactly the types they were selected for.",
        "",
        f"Types matched per selected line: "
        f"{out.n_types_matched.value_counts().sort_index().to_dict()}",
        "",
        "### Exclusive lines (one type only)",
        "",
        "| line | selected for | rank | matched cells |",
        "| ---- | ---- | ---- | ---- |",
    ] + [
        f"| `{r.line}` | {r.selected_for} | {r.rank_in_selected} | "
        f"{r.matched_cells_max} |"
        for r in out[out.exclusive].sort_values("line").itertuples()
    ] + [
        "",
        "### Broadest lines (most types matched)",
        "",
        "| line | selected for | types matched | rank in its type | best rank elsewhere | top 5 types |",
        "| ---- | ---- | ---- | ---- | ---- | ---- |",
    ] + [
        f"| `{r.line}` | {r.selected_for} | {r.n_types_matched} | "
        f"{r.rank_in_selected} | {r.best_rank_other} ({r.other_type}) | "
        f"{r.top5_types} |"
        for r in out[~out.exclusive].sort_values(
            ["n_types_matched", "line"], ascending=[False, True]
        ).head(20).itertuples()
    ] + [
        "",
        "## 3. Lines whose second-best type is itself strong",
        "",
        "A line is only weakly type-specific when another type ranks it almost "
        "as high. `best rank elsewhere` <= 10 while selected for one type:",
        "",
        "| line | selected for | rank in its type | best rank elsewhere | that type |",
        "| ---- | ---- | ---- | ---- | ---- |",
    ] + [
        f"| `{r.line}` | {r.selected_for} | {r.rank_in_selected} | "
        f"{r.best_rank_other} | {r.other_type} |"
        for r in out[(~out.exclusive) & (out.n_selected == 1)
                     & (out.best_rank_other <= 10)].sort_values(
                         "best_rank_other").itertuples()
    ] + [
        "",
        f"Full table: `line_type_multiplicity.csv` "
        f"({len(out)} rows, one per unique selected line).",
        "",
    ]
    OUT_MD.write_text("\n".join(lines_md))
    print(f"[219] {len(out)} lines -> {OUT_CSV.name}, {OUT_MD.name}")
    print(f"[219] in-workbook duplicates {len(in_sel_dup)}; "
          f"exclusive {int(out.exclusive.sum())}; "
          f"multi-type {int((~out.exclusive).sum())}; "
          f"clean {int(out.clean.sum())}")


if __name__ == "__main__":
    main()
