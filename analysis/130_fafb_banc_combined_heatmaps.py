#!/usr/bin/env python
"""130 — FAFB and BANC combined bodyId similarity heatmaps.

Question
    Render the combined bodyId-level similarity for the FAFB and BANC clock
    populations, matching the existing MCNS combined page. The combined score
    puts Jaccard, rank-union and cosine on one scale, 1/3 each:

        S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

Method
    Read the original profiling matrices for FAFB (169 neurons) and BANC
    (126 neurons) — the APDN3 + s-CPDN3A-E populations used by the reference
    bodyId pages. Map their axes by bodyId to the reference order, form the
    combined score, and reorder each of the six reference blocks
    (APDN3, s-CPDN3A-E) by average-linkage clustering on 1 - S. Render with
    the reference vispath backend and each dataset's theme colour.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_combined_FAFB_heatmap.html
        bodyid_combined_BANCv888_heatmap.html
        FAFB_bodyid_combined_ordered.csv
        BANCv888_bodyid_combined_ordered.csv
        FAFB_bodyid_combined_order.csv
        BANCv888_bodyid_combined_order.csv
        combined_FAFB_BANC_README.md
    records/<date>_type_mapper-fafb-banc-combined-heatmaps/

Gates
    FAFB 169 axes with APDN3 12 / A 38 / B 25 / C 32 / D 37 / E 25; BANC
    126 with 12 / 31 / 16 / 18 / 35 / 14; each raw Jaccard reproduces the
    reference ordered matrix; each combined matrix is symmetric,
    unit-diagonal and in [0,1]; each HTML is above the reference minimum and
    carries all six block labels.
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
    "m73_fafb_banc", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_fafb_banc"] = M73
SPEC.loader.exec_module(M73)

OUT = (be.PROJECT / "data/profiling_and_comparison/figures"
       / "bodyid_jaccard_apdn3_cpdn3ae")
BLOCKS = ("APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
          "s-CPDN3E")
DATASETS = (
    ("FAFB", "flywire_FAFB_v783", "FAFB",
     {"APDN3": 12, "s-CPDN3A": 38, "s-CPDN3B": 25, "s-CPDN3C": 32,
      "s-CPDN3D": 37, "s-CPDN3E": 25}),
    ("BANCv888", "banc_v888", "BANC",
     {"APDN3": 12, "s-CPDN3A": 31, "s-CPDN3B": 16, "s-CPDN3C": 18,
      "s-CPDN3D": 35, "s-CPDN3E": 14}),
)
COMPONENTS = (
    ("jaccard", "bodyid_similarity_jaccard_overall.csv", 0.0, 1.0),
    ("rank_union", "bodyid_similarity_rank_corr_union_overall.csv",
     -1.0, 1.0),
    ("cosine", "bodyid_similarity_cosine_overall.csv", 0.0, 1.0),
)


def fail(msg: str):
    raise SystemExit(f"[130 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def load_component(dataset: str, filename: str, labels: list[str],
                   short: str) -> np.ndarray:
    raw_path = (M73.TYPE_RUN / "intra_dataset" / dataset / "results"
                / filename)
    raw = pd.read_csv(raw_path, index_col=0)
    raw.index = raw.index.map(str)
    raw.columns = raw.columns.map(str)
    by_body = {}
    for axis in raw.index:
        body = str(axis).split("_")[0]
        if body in by_body:
            fail(f"{short}: duplicate bodyId {body}")
        by_body[body] = axis
    mapped = [by_body.get(str(axis).split("_")[0]) for axis in labels]
    missing = [axis for axis, hit in zip(labels, mapped) if hit is None]
    if missing:
        fail(f"{short}: {len(missing)} reference bodyIds missing")
    matrix = raw.loc[mapped, mapped].to_numpy(float)
    if not np.allclose(matrix, matrix.T, atol=1e-9):
        fail(f"{short}: matrix is not symmetric")
    if not np.allclose(np.diag(matrix), 1.0, atol=1e-12):
        fail(f"{short}: diagonal is not 1")
    return matrix


def main() -> int:
    results = {}
    for abbrev, dataset, theme_key, expected in DATASETS:
        order_path = OUT / f"{abbrev}_bodyid_order.csv"
        ref_matrix_path = OUT / f"{abbrev}_bodyid_jaccard_ordered.csv"
        order = pd.read_csv(order_path)
        order["axis_label"] = order["axis_label"].map(str)
        labels = order["axis_label"].tolist()
        by_axis = order.set_index("axis_label")
        if len(labels) != sum(expected.values()):
            fail(f"{abbrev}: reference order has {len(labels)} axes")
        if (by_axis["settled_label"].value_counts().to_dict()
                != expected):
            fail(f"{abbrev}: reference block counts differ")

        components = {
            short: load_component(dataset, filename, labels, short)
            for short, filename, _zmin, _zmax in COMPONENTS}
        for short, _filename, zmin, zmax in COMPONENTS:
            values = components[short]
            if values.min() < zmin - 1e-9 or values.max() > zmax + 1e-9:
                fail(f"{abbrev}/{short}: values outside [{zmin}, {zmax}]")
        jaccard = components["jaccard"]
        rank = components["rank_union"]
        cosine = components["cosine"]
        combined = (jaccard + (rank + 1.0) / 2.0 + cosine) / 3.0
        if not np.allclose(combined, combined.T, atol=1e-12):
            fail(f"{abbrev}: combined matrix is not symmetric")
        if not np.allclose(np.diag(combined), 1.0, atol=1e-12):
            fail(f"{abbrev}: combined diagonal is not 1")
        if combined.min() < 0.0 or combined.max() > 1.0:
            fail(f"{abbrev}: combined values outside [0,1]")

        reference = pd.read_csv(ref_matrix_path, index_col=0)
        reference.index = reference.index.map(str)
        reference.columns = reference.columns.map(str)
        reference = reference.reindex(index=labels, columns=labels)
        if reference.isna().any().any():
            fail(f"{abbrev}: reference Jaccard lacks a reference axis")
        if not np.allclose(jaccard, reference.to_numpy(float),
                           atol=1e-12):
            fail(f"{abbrev}: raw Jaccard does not reproduce the reference")

        ordered_labels = []
        block_info = []
        for block in BLOCKS:
            group_labels = [axis for axis in labels
                            if str(by_axis.at[axis, "settled_label"])
                            == block]
            if len(group_labels) != expected[block]:
                fail(f"{abbrev}/{block}: {len(group_labels)} neurons")
            group_index = [labels.index(axis) for axis in group_labels]
            sub = combined[np.ix_(group_index, group_index)]
            block_order = [group_labels[i]
                           for i in cluster_block(sub)]
            ordered_labels.extend(block_order)
            block_info.append((block,
                               len(ordered_labels) - len(block_order),
                               len(block_order)))
        if {t: c for t, _s, c in block_info} != expected:
            fail(f"{abbrev}: ordered block counts {block_info}")
        index = [labels.index(axis) for axis in ordered_labels]
        ordered = combined[np.ix_(index, index)]

        csv = OUT / f"{abbrev}_bodyid_combined_ordered.csv"
        order_csv = OUT / f"{abbrev}_bodyid_combined_order.csv"
        pd.DataFrame(ordered, index=ordered_labels,
                     columns=ordered_labels).to_csv(csv)
        pd.DataFrame([
            {"order": i + 1, "axis_label": axis,
             "settled_label": by_axis.at[axis, "settled_label"],
             "native": by_axis.at[axis, "native"]}
            for i, axis in enumerate(ordered_labels)
        ]).to_csv(order_csv, index=False)

        left, bottom = M73.heatmap_margins(
            [str(x) for x in ordered_labels],
            [str(x) for x in ordered_labels])
        theme = M73.p04.BRAIN_MESH_HEX[theme_key]
        top = M73._blend_linear(theme, M73.JACCARD_RED, 0.2)
        html = M73._heatmap(
            pd.DataFrame(ordered, index=ordered_labels,
                         columns=ordered_labels),
            OUT, f"bodyid_combined_{abbrev}",
            "Combined similarity (1/3 each)",
            color_scale=((0.0, "#FFFFFF"), (1.0, top)),
            blocks=(block_info, block_info), margin_left=left,
            margin_bottom=bottom, zmin=0.0, zmax=1.0,
            title=f"{theme_key} bodyId combined (Jaccard + rank-union + "
                  "cosine, 1/3 each) — APDN3 + s-CPDN3A–E")
        if html.stat().st_size < M73.MIN_HTML_BYTES:
            fail(f"{abbrev}: HTML is under the reference minimum")
        text = html.read_text(encoding="utf-8", errors="ignore")
        for block in BLOCKS:
            if block not in text:
                fail(f"{abbrev}: HTML missing block label {block}")
        values = ordered
        results[abbrev] = {
            "dataset": dataset, "theme": theme_key,
            "html": html, "csv": csv, "order_csv": order_csv,
            "shape": list(ordered.shape),
            "range": [float(values.min()), float(values.max())],
            "blocks": block_info,
        }
        print(f"[130] {abbrev}: {ordered.shape}, range "
              f"{values.min():.3f}..{values.max():.3f}, "
              f"{html.stat().st_size:,} bytes")

    (OUT / "combined_FAFB_BANC_README.md").write_text(
        "# FAFB and BANC bodyId combined-similarity heatmaps\n\n"
        "Two pages mirror the MCNS combined page: the APDN3 + s-CPDN3A–E "
        "bodyId populations, combined at equal weight from Jaccard, "
        "rank-union and cosine:\n\n"
        "`S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3`\n\n"
        "Rank-union is mapped from [-1,1] to [0,1] before averaging, as on "
        "the MCNS combined page. Each of the six blocks (APDN3, s-CPDN3A, "
        "s-CPDN3B, s-CPDN3C, s-CPDN3D, s-CPDN3E) is ordered by "
        "average-linkage clustering on 1 − S; the block frames and labels "
        "follow the reference bodyId pages. Colours are the dataset theme "
        "blended 20% toward the Jaccard endpoint, 0..1.\n\n"
        "| page | neurons | blocks (APDN3 / A / B / C / D / E) |\n"
        "|---|---:|---|\n"
        "| FAFB | 169 | 12 / 38 / 25 / 32 / 37 / 25 |\n"
        "| BANCv888 | 126 | 12 / 31 / 16 / 18 / 35 / 14 |\n\n"
        "Files:\n\n"
        "- `bodyid_combined_FAFB_heatmap.html` + "
        "`FAFB_bodyid_combined_ordered.csv` + "
        "`FAFB_bodyid_combined_order.csv`.\n"
        "- `bodyid_combined_BANCv888_heatmap.html` + "
        "`BANCv888_bodyid_combined_ordered.csv` + "
        "`BANCv888_bodyid_combined_order.csv`.\n\n"
        "The single-metric reference pages and the MCNS pages are unchanged. "
        "Values are read from the original profiling run; this is not a "
        "cross-dataset matrix.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-fafb-banc-combined-heatmaps")
    manifest = {
        "script": "analysis/130_fafb_banc_combined_heatmaps.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "raw_run": str(M73.TYPE_RUN.relative_to(be.PROJECT)),
        "datasets": {
            abbrev: {
                "raw_dataset": results[abbrev]["dataset"],
                "shape": results[abbrev]["shape"],
                "range": results[abbrev]["range"],
                "blocks": [{"group": t, "start": s, "count": c}
                           for t, s, c in results[abbrev]["blocks"]],
                "outputs": {
                    "html": str((OUT / results[abbrev]["html"].name)
                                .relative_to(be.PROJECT)),
                    "matrix": str(results[abbrev]["csv"]
                                  .relative_to(be.PROJECT)),
                    "order": str(results[abbrev]["order_csv"]
                                 .relative_to(be.PROJECT)),
                },
            }
            for abbrev in results},
        "clustering": "average linkage on 1 - S within each reference block",
        "gates": [
            "FAFB 169 and BANC 126 axes with the reference block counts",
            "raw Jaccard reproduces the reference ordered matrix",
            "combined matrix symmetric, unit diagonal, inside [0,1]",
            "HTML above reference minimum and all six block labels present",
        ],
        "caveats": [
            "Rank-union is mapped to [0,1] before averaging, as on the "
            "MCNS combined page.",
            "This is an intra-dataset matrix, not a cross-dataset FAFB-BANC "
            "comparison.",
            "The reference block membership is unchanged; only the "
            "within-block order uses the combined metric.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[130] record: {record}")
    print("[130] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
