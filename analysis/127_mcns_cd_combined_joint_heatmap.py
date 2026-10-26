#!/usr/bin/env python
"""127 — MCNS bodyId combined Jaccard + rank-union + cosine heatmap.

Question
    Add a combined MCNS bodyId heatmap that averages Jaccard, rank-union and
    cosine with equal 1/3 weights, using the same s-CPDN3C+D-combined blocks
    as the three single-metric pages.

Method
    Read the original 21-type MCNS profiling matrices for Jaccard, rank-union
    and cosine; map their axes to the reference order by bodyId. Put each
    metric on a common [0,1] similarity scale before averaging: Jaccard and
    cosine already are [0,1], while rank-union is a signed correlation in
    [-1,1] whose off-diagonal values sit far below zero. Rank-union is
    therefore affine-mapped with (R + 1) / 2, and the combined score is
    (J + (R + 1) / 2 + C) / 3, i.e. one third per metric. The raw untransformed
    mean is reported as a sensitivity statistic, not used for the page.

    Keep APDN3 as the leading block and group s-CPDN3 as A, B, C+D, E. Order
    each block by average-linkage clustering on 1 - combined similarity and
    render with the reference vispath backend.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_combined_MCNS_CD_combined_heatmap.html
        MCNS_bodyid_combined_ordered_CD_combined.csv
        MCNS_bodyid_order_combined_CD_combined.csv
        combined_metric_summary.csv
        CD_combined_README.md (updated to list all four pages)
    records/<date>_type_mapper-mcns-cd-combined-jaccard-rank-cosine/

Gates
    Each component covers 171 axes and is symmetric with unit diagonal; the
    raw Jaccard values reproduce the 125 combined page exactly; the combined
    matrix is symmetric, unit-diagonal and inside [0,1]; blocks are APDN3 12 /
    A 37 / B 23 / C+D 75 / E 24; the HTML is above the reference minimum and
    contains all block labels.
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
from scipy.stats import pearsonr, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_cd_joint", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_cd_joint"] = M73
SPEC.loader.exec_module(M73)

OUT = (be.PROJECT / "data/profiling_and_comparison/figures"
       / "bodyid_jaccard_apdn3_cpdn3ae")
TYPE_RUN = M73.TYPE_RUN
REF_ORDER = OUT / "MCNS_bodyid_order.csv"
REF_JACCARD = OUT / "MCNS_bodyid_jaccard_ordered_CD_combined.csv"
BLOCKS = ("APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C+D", "s-CPDN3E")
EXPECTED = {"APDN3": 12, "s-CPDN3A": 37, "s-CPDN3B": 23,
            "s-CPDN3C+D": 75, "s-CPDN3E": 24}
COMPONENTS = (
    ("jaccard", "bodyid_similarity_jaccard_overall.csv", 0.0, 1.0),
    ("rank_union", "bodyid_similarity_rank_corr_union_overall.csv",
     -1.0, 1.0),
    ("cosine", "bodyid_similarity_cosine_overall.csv", 0.0, 1.0),
)


def fail(msg: str):
    raise SystemExit(f"[127 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def load_component(filename: str, labels: list[str], short: str) -> np.ndarray:
    path = (TYPE_RUN / "intra_dataset" / "male-cns_v1_0" / "results"
            / filename)
    raw = pd.read_csv(path, index_col=0)
    raw.index = raw.index.map(str)
    raw.columns = raw.columns.map(str)
    by_body = {}
    for axis in raw.index:
        body = str(axis).split("_")[0]
        if body in by_body:
            fail(f"{short}: duplicate bodyId {body} in raw matrix")
        by_body[body] = axis
    mapped = [by_body.get(str(axis).split("_")[0]) for axis in labels]
    missing = [axis for axis, hit in zip(labels, mapped) if hit is None]
    if missing:
        fail(f"{short}: {len(missing)} reference bodyIds missing, "
             f"e.g. {missing[:2]}")
    matrix = raw.loc[mapped, mapped].to_numpy(float)
    if not np.allclose(matrix, matrix.T, atol=1e-9):
        fail(f"{short}: matrix is not symmetric")
    if not np.allclose(np.diag(matrix), 1.0, atol=1e-12):
        fail(f"{short}: diagonal is not 1")
    return matrix


def offdiag(matrix: np.ndarray) -> np.ndarray:
    return matrix[~np.eye(len(matrix), dtype=bool)]


def summary_row(name: str, matrix: np.ndarray) -> dict:
    values = offdiag(matrix)
    return {
        "metric": name,
        "min": float(values.min()),
        "p25": float(np.percentile(values, 25)),
        "median": float(np.median(values)),
        "mean": float(values.mean()),
        "p75": float(np.percentile(values, 75)),
        "max": float(values.max()),
        "negative_offdiag": int((values < 0).sum()),
        "diagonal": float(np.diag(matrix).mean()),
    }


def main() -> int:
    order = pd.read_csv(REF_ORDER)
    order["axis_label"] = order["axis_label"].map(str)
    labels = order["axis_label"].tolist()
    by_axis = order.set_index("axis_label")
    group_of = {}
    for axis in labels:
        settled = str(by_axis.at[axis, "settled_label"])
        group_of[axis] = ("s-CPDN3C+D" if settled in
                          ("s-CPDN3C", "s-CPDN3D") else settled)
    components = {
        short: load_component(filename, labels, short)
        for short, filename, _zmin, _zmax in COMPONENTS}
    for short, _filename, zmin, zmax in COMPONENTS:
        values = components[short]
        if values.min() < zmin - 1e-9 or values.max() > zmax + 1e-9:
            fail(f"{short}: values outside [{zmin}, {zmax}]")
        if short == "jaccard":
            reference = pd.read_csv(REF_JACCARD, index_col=0)
            reference.index = reference.index.map(str)
            reference.columns = reference.columns.map(str)
            reference = reference.reindex(index=labels, columns=labels)
            if not np.allclose(values, reference.to_numpy(float),
                               atol=1e-12):
                fail("raw Jaccard does not reproduce the 125 combined page")

    jaccard = components["jaccard"]
    rank = components["rank_union"]
    cosine = components["cosine"]
    rank01 = (rank + 1.0) / 2.0
    combined = (jaccard + rank01 + cosine) / 3.0
    raw_mean = (jaccard + rank + cosine) / 3.0
    if not np.allclose(combined, combined.T, atol=1e-12):
        fail("combined matrix is not symmetric")
    if not np.allclose(np.diag(combined), 1.0, atol=1e-12):
        fail("combined diagonal is not 1")
    if combined.min() < 0.0 or combined.max() > 1.0:
        fail("combined values outside [0, 1]")

    ordered_labels = []
    block_info = []
    for group in BLOCKS:
        group_labels = [axis for axis in labels
                        if group_of[axis] == group]
        sub = combined[[labels.index(x) for x in group_labels]][
            :, [labels.index(x) for x in group_labels]]
        block_order = [group_labels[i] for i in cluster_block(sub)]
        ordered_labels.extend(block_order)
        block_info.append((group, len(ordered_labels) - len(block_order),
                           len(block_order)))
    if {t: c for t, _s, c in block_info} != EXPECTED:
        fail(f"block counts {block_info}")
    index = [labels.index(x) for x in ordered_labels]
    ordered = combined[np.ix_(index, index)]

    summary = pd.DataFrame([
        summary_row("jaccard", jaccard),
        summary_row("rank_union", rank),
        summary_row("rank_union_0_1", rank01),
        summary_row("cosine", cosine),
        summary_row("combined", combined),
        summary_row("raw_untransformed_mean", raw_mean),
    ])
    summary.to_csv(OUT / "combined_metric_summary.csv", index=False)

    csv = OUT / "MCNS_bodyid_combined_ordered_CD_combined.csv"
    order_csv = OUT / "MCNS_bodyid_order_combined_CD_combined.csv"
    pd.DataFrame(ordered,
                 index=ordered_labels, columns=ordered_labels).to_csv(csv)
    pd.DataFrame([
        {"order": i + 1, "axis_label": axis,
         "group": group_of[axis],
         "settled_label": by_axis.at[axis, "settled_label"],
         "native": by_axis.at[axis, "native"]}
        for i, axis in enumerate(ordered_labels)
    ]).to_csv(order_csv, index=False)

    left, bottom = M73.heatmap_margins(
        [str(x) for x in ordered_labels], [str(x) for x in ordered_labels])
    top = M73._blend_linear(M73.p04.BRAIN_MESH_HEX["MCNS"],
                            M73.JACCARD_RED, 0.2)
    html = M73._heatmap(
        pd.DataFrame(ordered, index=ordered_labels, columns=ordered_labels),
        OUT, "bodyid_combined_MCNS_CD_combined",
        "Combined similarity (1/3 each)",
        color_scale=((0.0, "#FFFFFF"), (1.0, top)),
        blocks=(block_info, block_info), margin_left=left,
        margin_bottom=bottom, zmin=0.0, zmax=1.0,
        title="MCNS bodyId combined (Jaccard + rank-union + cosine, "
              "1/3 each) — s-CPDN3C+D combined")
    if html.stat().st_size < M73.MIN_HTML_BYTES:
        fail(f"HTML is under {M73.MIN_HTML_BYTES:,} bytes")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for block in BLOCKS:
        if block not in text:
            fail(f"HTML is missing block label {block}")

    idx = np.triu_indices(len(labels), 1)
    component_stats = {
        name: {
            "combined_pearson": float(pearsonr(combined[idx], values[idx])[0]),
            "combined_spearman": float(
                spearmanr(combined[idx], values[idx])[0]),
        }
        for name, values in (
            ("jaccard", jaccard), ("rank_union_0_1", rank01),
            ("cosine", cosine))
    }
    (OUT / "CD_combined_README.md").write_text(
        "# MCNS bodyId heatmaps — s-CPDN3C+D combined\n\n"
        "Four metric pages share this grouping: APDN3 stays as the leading "
        "reference block; s-CPDN3 is grouped as **A, B, C+D, E**. C and D are "
        "merged before clustering, so the C+D block is one 75-neuron block; "
        "each block is ordered by average-linkage clustering on 1 − that "
        "page's metric. Block sizes: APDN3 12, A 37, B 23, C+D 75, E 24 "
        "(171 × 171). The reference five-block Jaccard page is unchanged.\n\n"
        "| page | value range | color ramp |\n"
        "|---|---|---|\n"
        "| Jaccard | 0..1 | white → MCNS-theme/Jaccard endpoint |\n"
        "| Rank-union | −0.87..1.00 | slate → white → theme/Jaccard "
        "endpoint, zmin −1 / zmax 1 |\n"
        "| Cosine | 0.00..1.00 | white → theme/Jaccard endpoint |\n"
        f"| Combined (1/3 each) | {combined.min():.2f}.."
        f"{combined.max():.2f} | white → theme/Jaccard endpoint |\n\n"
        "**Combined rule.** Jaccard and cosine are already similarities in "
        "[0,1]. Rank-union is signed in [−1,1] with a negative off-diagonal "
        "baseline, so it is affine-mapped to [0,1] as (R + 1) / 2 before the "
        "equal-weight mean: **S = (J + (R + 1) / 2 + C) / 3**. Each metric "
        "contributes one third; without the mapping the raw mean is dominated "
        "by rank-union's negative scale. The raw mean is included only in "
        "`combined_metric_summary.csv` as a sensitivity row.\n\n"
        "Files:\n\n"
        "- `bodyid_jaccard_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_jaccard_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_CD_combined.csv`.\n"
        "- `bodyid_rank_union_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_rank_union_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_rank_union_CD_combined.csv`.\n"
        "- `bodyid_cosine_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_cosine_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_cosine_CD_combined.csv`.\n"
        "- `bodyid_combined_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_combined_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_combined_CD_combined.csv` + "
        "`combined_metric_summary.csv`.\n\n"
        "All values are read from the original 21-type profiling run, not "
        "derived from the Jaccard page.\n",
        encoding="utf-8")

    record = be.new_record(
        "type_mapper-mcns-cd-combined-jaccard-rank-cosine")
    manifest = {
        "script": "analysis/127_mcns_cd_combined_joint_heatmap.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "reference_order": str(REF_ORDER.relative_to(be.PROJECT)),
        "raw_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "components": {
            short: {
                "raw": filename,
                "range": [float(components[short].min()),
                          float(components[short].max())],
            }
            for short, filename, _zmin, _zmax in COMPONENTS},
        "combined_range": [float(combined.min()), float(combined.max())],
        "raw_untransformed_mean": {
            "range": [float(raw_mean.min()), float(raw_mean.max())],
            "negative_offdiag": int((offdiag(raw_mean) < 0).sum()),
            "offdiag_median": float(np.median(offdiag(raw_mean))),
        },
        "component_correlation": component_stats,
        "blocks": [{"group": t, "start": s, "count": c}
                   for t, s, c in block_info],
        "clustering": "average linkage on 1 - combined within each block",
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in (
                        "bodyid_combined_MCNS_CD_combined_heatmap.html",
                        "MCNS_bodyid_combined_ordered_CD_combined.csv",
                        "MCNS_bodyid_order_combined_CD_combined.csv",
                        "combined_metric_summary.csv",
                        "CD_combined_README.md")},
        "gates": [
            "three components each cover 171 axes, symmetric, unit diagonal",
            "raw Jaccard reproduces the 125 combined page exactly",
            "combined matrix symmetric, unit diagonal, inside [0,1]",
            "blocks APDN3 12 / A 37 / B 23 / C+D 75 / E 24",
            "HTML above reference minimum and all block labels present",
        ],
        "caveats": [
            "Equal metric weights after rank-union is mapped from [-1,1] "
            "to [0,1]; the raw untransformed mean is only a sensitivity row.",
            "C+D is a display grouping; source C/D labels remain separate.",
            "Display order is average linkage on 1 - combined similarity.",
            "APDN3 is retained as a separate leading block.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[127] combined {combined.shape}, range "
          f"{combined.min():.3f}..{combined.max():.3f}")
    print(f"[127] raw mean range {raw_mean.min():.3f}..{raw_mean.max():.3f}, "
          f"negative offdiag {(offdiag(raw_mean) < 0).sum()}")
    print(f"[127] HTML {html} ({html.stat().st_size:,} bytes)")
    print(f"[127] record: {record}")
    print("[127] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
