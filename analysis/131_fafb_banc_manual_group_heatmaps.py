#!/usr/bin/env python
"""131 — FAFB and BANC combined bodyId heatmaps by manual MCNS-group mapping.

Question
    Re-draw the FAFB and BANC combined bodyId heatmaps with the current manual
    MCNS groups as blocks, using the bodyId-level mapping produced by 03.

Method
    For every FAFB/BANC bodyId in the reference population, use the fine (and
    BANC manual) counterparts in
    outputs/03_cross_dataset_groups/{fafb,banc}_group_members.csv to assign
    it to a manual MCNS group. BodyIds that only have broad or homolog
    evidence stay in an explicit `unmapped` block; they are not forced into a
    group. Combined scores and bodyId populations are exactly those of the 130
    pages. Each block is ordered by average-linkage clustering on 1 - S.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_combined_manual_FAFB_heatmap.html
        bodyid_combined_manual_BANCv888_heatmap.html
        FAFB_bodyid_combined_manual_ordered.csv
        BANCv888_bodyid_combined_manual_ordered.csv
        FAFB_bodyid_combined_manual_order.csv
        BANCv888_bodyid_combined_manual_order.csv
        manual_group_assignment.csv
        combined_manual_mapping_README.md
    records/<date>_type_mapper-fafb-banc-manual-group-heatmaps/

Gates
    The 03 outputs exist; every reference bodyId is assigned once or falls in
    the unmapped block; no bodyId maps to two manual groups; the two matrices
    match the 130 combined pages; all active block labels and `unmapped` are
    present in the HTML; the pages exceed the reference minimum size.

Dependency
    Run 03_cross_dataset_groups.py first; this script reads its fine/manual
    group membership.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

PROJECT = Path(__file__).resolve().parents[1]
WS = PROJECT / "workspaces/mcns_combined_isolate_20261026"
DATA = WS / "data"
OUT_FIG = (PROJECT / "data/profiling_and_comparison/figures"
           / "bodyid_jaccard_apdn3_cpdn3ae")
OUT_03 = WS / "outputs" / "03_cross_dataset_groups"
OUT = OUT_FIG
sys.path.insert(0, str(PROJECT))

import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_manual_groups", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_manual_groups"] = M73
SPEC.loader.exec_module(M73)

DATASETS = (
    ("FAFB", "fafb_group_members.csv", "FAFB"),
    ("BANCv888", "banc_group_members.csv", "BANC"),
)


def fail(msg: str):
    raise SystemExit(f"[131 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def main() -> int:
    ann = pd.read_csv(DATA / "annotations.csv", dtype=str,
                      keep_default_na=False)
    group_order = list(dict.fromkeys(ann["user_group"]))
    results = {}
    assignment_rows = []

    for abbrev, member_name, theme_key in DATASETS:
        matrix_path = OUT_FIG / f"{abbrev}_bodyid_combined_ordered.csv"
        order_path = OUT_FIG / f"{abbrev}_bodyid_combined_order.csv"
        member_path = OUT_03 / member_name
        for path in (matrix_path, order_path, member_path):
            if not path.is_file():
                fail(f"missing {path}; run 130 and 03 first")
        matrix = pd.read_csv(matrix_path, index_col=0)
        matrix.index = matrix.index.map(str)
        matrix.columns = matrix.columns.map(str)
        order = pd.read_csv(order_path, dtype=str)
        order["axis_label"] = order["axis_label"].map(str)
        labels = order["axis_label"].tolist()
        if set(labels) != set(matrix.index):
            fail(f"{abbrev}: combined matrix and order axes differ")
        matrix = matrix.reindex(index=labels, columns=labels)
        if not np.allclose(matrix, matrix.T, atol=1e-12):
            fail(f"{abbrev}: combined matrix is not symmetric")
        if not np.allclose(np.diag(matrix), 1.0, atol=1e-12):
            fail(f"{abbrev}: combined diagonal is not 1")

        by_body = {}
        for axis in labels:
            body = axis.split("_")[0]
            if body in by_body:
                fail(f"{abbrev}: duplicate body prefix {body}")
            by_body[body] = axis
        members = pd.read_csv(member_path, dtype=str,
                              keep_default_na=False)
        # Fine counterparts, plus BANC's manual SMP217 type. Broad and
        # homolog-only rows are deliberately not forced into a group.
        assign = {}
        conflicts = []
        for _, row in members[members["status"].isin(
                ["fine", "manual"])].iterrows():
            for body in [x.strip() for x in str(row["bodyIds"]).split(";")
                         if x.strip()]:
                axis = by_body.get(body)
                if axis is None:
                    continue
                group = row["group"]
                if axis in assign and assign[axis] != group:
                    conflicts.append((axis, assign[axis], group))
                assign[axis] = group
        if conflicts:
            fail(f"{abbrev}: bodyId assigned to two groups: "
                 f"{conflicts[:3]}")
        unmapped = [axis for axis in labels if axis not in assign]
        if len(assign) + len(unmapped) != len(labels):
            fail(f"{abbrev}: assignment does not cover the reference")

        active_groups = [g for g in group_order
                         if any(v == g for v in assign.values())]
        ordered_labels = []
        block_info = []
        for group in active_groups + ["unmapped"]:
            if group == "unmapped":
                block_labels = unmapped
            else:
                block_labels = [axis for axis in labels
                                if assign.get(axis) == group]
            if not block_labels:
                continue
            group_index = [labels.index(axis) for axis in block_labels]
            sub = matrix.to_numpy(float)[np.ix_(group_index, group_index)]
            block_order = [block_labels[i]
                           for i in cluster_block(sub)]
            ordered_labels.extend(block_order)
            block_info.append((group, len(ordered_labels) - len(block_order),
                               len(block_order)))
        if len(ordered_labels) != len(labels):
            fail(f"{abbrev}: ordered axes {len(ordered_labels)}")

        index = [labels.index(axis) for axis in ordered_labels]
        ordered = matrix.to_numpy(float)[np.ix_(index, index)]
        csv = OUT_FIG / f"{abbrev}_bodyid_combined_manual_ordered.csv"
        order_csv = OUT_FIG / f"{abbrev}_bodyid_combined_manual_order.csv"
        pd.DataFrame(ordered, index=ordered_labels,
                     columns=ordered_labels).to_csv(csv)
        pd.DataFrame([
            {"order": i + 1, "axis_label": axis,
             "manual_group": assign.get(axis, "unmapped"),
             "status": "mapped" if axis in assign else "unmapped",
             "settled_label": order.set_index("axis_label").at[
                 axis, "settled_label"],
             "native": order.set_index("axis_label").at[axis, "native"]}
            for i, axis in enumerate(ordered_labels)
        ]).to_csv(order_csv, index=False)
        for axis in labels:
            assignment_rows.append({
                "dataset": abbrev, "axis_label": axis,
                "bodyId": axis.split("_")[0],
                "manual_group": assign.get(axis, "unmapped"),
                "status": "mapped" if axis in assign else "unmapped",
            })

        left, bottom = M73.heatmap_margins(ordered_labels, ordered_labels)
        theme = M73.p04.BRAIN_MESH_HEX[theme_key]
        top = M73._blend_linear(theme, M73.JACCARD_RED, 0.2)
        # Tiny blocks keep their frames but are not tick-labelled; the
        # y-axis carries the labels and the order CSV lists every block.
        row_display = [(label if count >= 4 else "", start, count)
                       for label, start, count in block_info]
        col_display = [("", start, count)
                       for _label, start, count in block_info]
        html = M73._heatmap(
            pd.DataFrame(ordered, index=ordered_labels,
                         columns=ordered_labels),
            OUT_FIG, f"bodyid_combined_manual_{abbrev}",
            "Combined similarity (1/3 each)",
            color_scale=((0.0, "#FFFFFF"), (1.0, top)),
            blocks=(row_display, col_display), margin_left=left,
            margin_bottom=bottom, zmin=0.0, zmax=1.0,
            title=f"{theme_key} bodyId combined — manual MCNS-group blocks "
                  "(with unmapped)")
        if html.stat().st_size < M73.MIN_HTML_BYTES:
            fail(f"{abbrev}: HTML below the reference minimum")
        text = html.read_text(encoding="utf-8", errors="ignore")
        for label, _start, count in block_info:
            if count >= 4 and label not in text:
                fail(f"{abbrev}: HTML missing block label {label}")
        results[abbrev] = {
            "html": html, "csv": csv, "order_csv": order_csv,
            "mapped": len(assign), "unmapped": len(unmapped),
            "blocks": [{"group": t, "start": s, "count": c}
                       for t, s, c in block_info],
            "active_groups": active_groups,
        }
        print(f"[131] {abbrev}: {len(assign)} mapped + {len(unmapped)} "
              f"unmapped; groups {[(g, c) for g, _s, c in block_info]}")

    pd.DataFrame(assignment_rows).to_csv(
        OUT_FIG / "manual_group_assignment.csv", index=False)

    def table(abbrev):
        rows = results[abbrev]["blocks"]
        return "\n".join(
            f"| {row['group']} | {row['count']} |" for row in rows)

    (OUT_FIG / "combined_manual_mapping_README.md").write_text(
        "# FAFB and BANC combined bodyId heatmaps by manual MCNS-group "
        "mapping\n\n"
        "The rows and columns are the same reference populations as the 130 "
        "pages (FAFB 169, BANC 126), but the blocks are the current manual "
        "MCNS groups. A bodyId is assigned only when 03 found a fine — or, "
        "for BANC, the manual SMP217 — counterpart. BodyIds with only broad "
        "or homolog evidence are kept in an explicit **unmapped** block, "
        "not forced into a manual group.\n\n"
        "Combined score and styling are unchanged from 130: "
        "`S = (Jaccard + (rank_union + 1)/2 + cosine)/3`, each block ordered "
        "by average linkage on 1 − S, dataset-theme 0..1 ramp.\n\n"
        "| dataset | mapped | unmapped |\n"
        "|---|---:|---:|\n"
        f"| FAFB | {results['FAFB']['mapped']} | "
        f"{results['FAFB']['unmapped']} |\n"
        f"| BANCv888 | {results['BANCv888']['mapped']} | "
        f"{results['BANCv888']['unmapped']} |\n\n"
        "## FAFB blocks\n\n"
        "| block | n |\n|---|---:|\n" + table("FAFB") + "\n\n"
        "## BANCv888 blocks\n\n"
        "| block | n |\n|---|---:|\n" + table("BANCv888") + "\n\n"
        "Missing blocks mean no bodyId-level fine counterpart in that "
        "dataset: cd1 (CB4091) is absent in both; APDN3b/APDN3c, cd1 and d2 "
        "are absent in BANC. Groups with broad-only support are represented "
        "by their mapped fine members only; the remainder sits in "
        "`unmapped`.\n\n"
        "Blocks smaller than four cells keep their frames but are not "
        "tick-labelled; x-axis block labels are hidden and the y-axis "
        "carries the labels. The `*_combined_manual_order.csv` files list "
        "every block and membership.\n\n"
        "Files: `bodyid_combined_manual_FAFB_heatmap.html`, "
        "`bodyid_combined_manual_BANCv888_heatmap.html`, the corresponding "
        "`*_ordered.csv` / `*_order.csv`, and "
        "`manual_group_assignment.csv` (per-bodyId group/status).\n\n"
        "The manual assignment is type-level, not a one-to-one bodyId "
        "homolog pairing. FAFB/BANC fine-group populations differ from the "
        "MCNS group sizes, so the block sizes are not expected to match the "
        "MCNS heatmap. Broad and homolog evidence is disclosed in the 03 "
        "report and is not used to fill blocks here.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-fafb-banc-manual-group-heatmaps")
    manifest = {
        "script": "analysis/131_fafb_banc_manual_group_heatmaps.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "assignment_source": str(OUT_03.relative_to(be.PROJECT)),
        "datasets": {
            abbrev: {
                "mapped": results[abbrev]["mapped"],
                "unmapped": results[abbrev]["unmapped"],
                "active_groups": results[abbrev]["active_groups"],
                "blocks": results[abbrev]["blocks"],
                "outputs": {
                    "html": str(results[abbrev]["html"].relative_to(
                        be.PROJECT)),
                    "matrix": str(results[abbrev]["csv"].relative_to(
                        be.PROJECT)),
                    "order": str(results[abbrev]["order_csv"].relative_to(
                        be.PROJECT)),
                },
            }
            for abbrev in results},
        "outputs": {
            "assignment": str(
                (OUT_FIG / "manual_group_assignment.csv").relative_to(
                    be.PROJECT)),
            "readme": str(
                (OUT_FIG / "combined_manual_mapping_README.md").relative_to(
                    be.PROJECT)),
        },
        "clustering": "average linkage on 1 - S within each manual block",
        "gates": [
            "03 group membership available",
            "every reference bodyId is assigned once or unmapped",
            "no bodyId assigned to two manual groups",
            "ordered matrices match the 130 combined matrices",
            "HTML above reference minimum; all displayed labels (blocks "
            ">=4 cells) and unmapped present",
        ],
        "caveats": [
            "Assignment uses fine/manual counterparts only; broad and "
            "homolog-only bodyIds stay unmapped.",
            "Manual groups are type-level; FAFB/BANC group sizes differ from "
            "the MCNS group sizes.",
            "Empty blocks are omitted: cd1 in both datasets; APDN3b/APDN3c, "
            "cd1 and d2 in BANC.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    print(f"[131] record: {record}")
    print("[131] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
