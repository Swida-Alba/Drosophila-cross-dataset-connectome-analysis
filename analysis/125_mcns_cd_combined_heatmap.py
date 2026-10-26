#!/usr/bin/env python
"""125 — MCNS bodyId Jaccard heatmap with s-CPDN3C+D combined.

Question
    Re-render the MCNS bodyId Jaccard heatmap with four s-CPDN3 blocks instead
    of five: A, B, C+D (one combined block), E. Keep APDN3 as the separate
    leading reference block. Cluster the neurons inside each block and draw
    block frames/labels.

Method
    Read the reference MCNS ordered bodyId Jaccard matrix and order. Relabel
    C and D axes as one group, reorder each block (APDN3, A, B, C+D, E) by
    average-linkage hierarchical clustering on 1 - Jaccard, concatenate in
    that block order, and render through the same vispath heatmap backend as
    the reference page (white -> dataset-theme/Jaccard-red ramp, block dot
    frames, label toggle, square cells, pinned margins).

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_jaccard_MCNS_CD_combined_heatmap.html
        MCNS_bodyid_jaccard_ordered_CD_combined.csv
        MCNS_bodyid_order_CD_combined.csv
        CD_combined_README.md
    records/<date>_type_mapper-mcns-cd-combined-heatmap/

Gates
    The four s-CPDN3 blocks are A 37, B 23, C+D 75, E 24; APDN3 is 12;
    the ordered matrix is 171x171; each block is clustered internally; the
    HTML is above the reference's minimum size and contains all block labels.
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_cd_combined", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_cd_combined"] = M73
SPEC.loader.exec_module(M73)

OUT = (be.PROJECT / "data/profiling_and_comparison/figures"
       / "bodyid_jaccard_apdn3_cpdn3ae")
REF_MATRIX = OUT / "MCNS_bodyid_jaccard_ordered.csv"
REF_ORDER = OUT / "MCNS_bodyid_order.csv"
HTML_NAME = "bodyid_jaccard_MCNS_CD_combined"
BLOCKS = ("APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C+D", "s-CPDN3E")


def fail(msg: str):
    raise SystemExit(f"[125 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    Z = linkage(squareform(D, checks=False), method="average")
    return leaves_list(Z).tolist()


def main() -> int:
    matrix = pd.read_csv(REF_MATRIX, index_col=0)
    matrix.index = matrix.index.map(str)
    matrix.columns = matrix.columns.map(str)
    order = pd.read_csv(REF_ORDER)
    order["axis_label"] = order["axis_label"].map(str)
    if set(order["axis_label"]) != set(matrix.index):
        fail("reference order and matrix axes differ")
    by_axis = order.set_index("axis_label")
    group_of = {}
    for axis, row in by_axis.iterrows():
        settled = str(row["settled_label"])
        group_of[axis] = ("s-CPDN3C+D" if settled in
                          ("s-CPDN3C", "s-CPDN3D") else settled)
    ordered = []
    block_info = []
    for group in BLOCKS:
        labels = [axis for axis in order["axis_label"]
                  if group_of[axis] == group]
        if not labels:
            fail(f"block {group} is empty")
        sub = matrix.loc[labels, labels].to_numpy(float)
        leaves = cluster_block(sub)
        block_order = [labels[i] for i in leaves]
        ordered.extend(block_order)
        block_info.append((group, len(ordered) - len(block_order),
                           len(block_order)))
    matrix = matrix.reindex(index=ordered, columns=ordered)
    if matrix.shape != (171, 171):
        fail(f"ordered matrix is {matrix.shape}, expected 171x171")
    expected = {"APDN3": 12, "s-CPDN3A": 37, "s-CPDN3B": 23,
                "s-CPDN3C+D": 75, "s-CPDN3E": 24}
    if {t: c for t, _s, c in block_info} != expected:
        fail(f"block counts {block_info}")
    if sum(c for _t, _s, c in block_info) != 171:
        fail("block counts do not sum to 171")

    csv = OUT / "MCNS_bodyid_jaccard_ordered_CD_combined.csv"
    order_csv = OUT / "MCNS_bodyid_order_CD_combined.csv"
    matrix.to_csv(csv)
    pd.DataFrame([
        {"order": i + 1, "axis_label": axis,
         "group": group_of[axis],
         "settled_label": by_axis.at[axis, "settled_label"],
         "native": by_axis.at[axis, "native"]}
        for i, axis in enumerate(ordered)
    ]).to_csv(order_csv, index=False)

    left, bottom = M73.heatmap_margins(
        [str(x) for x in matrix.columns], [str(x) for x in matrix.index])
    top = M73._blend_linear(M73.p04.BRAIN_MESH_HEX["MCNS"],
                            M73.JACCARD_RED, 0.2)
    html = M73._heatmap(
        matrix, OUT, HTML_NAME, "Jaccard (bodyId)",
        color_scale=((0.0, "#FFFFFF"), (1.0, top)),
        blocks=(block_info, block_info), margin_left=left,
        margin_bottom=bottom,
        title="MCNS bodyId Jaccard — s-CPDN3C+D combined")
    if html.stat().st_size < M73.MIN_HTML_BYTES:
        fail(f"HTML is under {M73.MIN_HTML_BYTES:,} bytes")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for label in BLOCKS:
        if label not in text:
            fail(f"HTML is missing block label {label}")
    if "s-CPDN3C" not in text or "s-CPDN3D" not in text:
        fail("C/D membership labels are missing from the HTML")
    if len(str(html)) == 0:
        fail("empty HTML path")

    (OUT / "CD_combined_README.md").write_text(
        "# MCNS bodyId Jaccard heatmap — s-CPDN3C+D combined\n\n"
        "This is a variant of `bodyid_jaccard_MCNS_heatmap.html`. APDN3 is "
        "kept as the leading reference block; the s-CPDN3 axes are grouped "
        "as **A, B, C+D, E**. The C and D members form one block, and every "
        "block is independently ordered by average-linkage hierarchical "
        "clustering on 1 − Jaccard. The matrix and style are otherwise the "
        "reference page (white → dataset-theme/Jaccard-red ramp, block dot "
        "frames, label toggle, square cells).\n\n"
        "Block sizes: APDN3 12, A 37, B 23, C+D 75, E 24; total 171 × 171.\n\n"
        "Files:\n\n"
        "- `bodyid_jaccard_MCNS_CD_combined_heatmap.html` — new heatmap.\n"
        "- `MCNS_bodyid_jaccard_ordered_CD_combined.csv` — reordered matrix.\n"
        "- `MCNS_bodyid_order_CD_combined.csv` — axis order and group labels.\n\n"
        "The original reference page and its five s-CPDN3 blocks are "
        "unchanged.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-mcns-cd-combined-heatmap")
    manifest = {
        "script": "analysis/125_mcns_cd_combined_heatmap.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "reference": str(REF_MATRIX.relative_to(be.PROJECT)),
        "blocks": [{"group": t, "start": s, "count": c}
                   for t, s, c in block_info],
        "clustering": "average linkage on 1 - Jaccard within each block",
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in (html.name,
                                 "MCNS_bodyid_jaccard_ordered_CD_combined.csv",
                                 "MCNS_bodyid_order_CD_combined.csv",
                                 "CD_combined_README.md")},
        "gates": [
            "four s-CPDN3 blocks A37/B23/C+D75/E24 plus APDN3 12",
            "ordered matrix 171x171",
            "every block internally clustered",
            "HTML above reference minimum size; all block labels present",
        ],
        "caveats": [
            "Display-order clustering is average linkage on 1 - Jaccard.",
            "APDN3 is retained as a separate leading block, not merged.",
            "The C+D block merges the two broad labels for display only.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[125] blocks {block_info}")
    print(f"[125] HTML {html} ({html.stat().st_size:,} bytes)")
    print(f"[125] record: {record}")
    print("[125] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
