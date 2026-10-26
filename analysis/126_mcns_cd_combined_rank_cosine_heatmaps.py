#!/usr/bin/env python
"""126 — MCNS bodyId rank-union and cosine heatmaps, s-CPDN3C+D combined.

Question
    Add rank-union and cosine versions of the new MCNS bodyId heatmap with
    s-CPDN3 grouped as A, B, C+D, E, using the original 21-type profiling
    matrices rather than the Jaccard page's values.

Method
    Read the raw MCNS bodyId matrices
    `bodyid_similarity_rank_corr_union_overall.csv` and
    `bodyid_similarity_cosine_overall.csv`; map their axes to the reference
    order by bodyId. Keep APDN3 as the leading block and group s-CPDN3 as
    A, B, C+D, E. For each block, order neurons by average-linkage
    hierarchical clustering on 1 - the metric; concatenate in block order.
    Render with the reference heatmap backend.

    Rank-union is shown on its -1..1 diverging ramp (slate -> white ->
    theme/Jaccard endpoint); cosine is non-negative 0..1 on white -> theme
    ramp. The block frames, label toggle, square cells and pinned margins are
    the same as the Jaccard page.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_rank_union_MCNS_CD_combined_heatmap.html
        bodyid_cosine_MCNS_CD_combined_heatmap.html
        MCNS_bodyid_rank_union_ordered_CD_combined.csv
        MCNS_bodyid_cosine_ordered_CD_combined.csv
        MCNS_bodyid_order_rank_union_CD_combined.csv
        MCNS_bodyid_order_cosine_CD_combined.csv
        CD_combined_README.md (updated to list all three pages)
    records/<date>_type_mapper-mcns-cd-combined-rank-cosine/

Gates
    Each metric covers 171 axes with blocks APDN3 12 / A 37 / B 23 / C+D 75
    / E 24; each ordered matrix is symmetric with unit diagonal; each HTML is
    above the reference minimum size and contains all block labels.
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
    "m73_cd_metrics", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_cd_metrics"] = M73
SPEC.loader.exec_module(M73)

OUT = (be.PROJECT / "data/profiling_and_comparison/figures"
       / "bodyid_jaccard_apdn3_cpdn3ae")
TYPE_RUN = M73.TYPE_RUN
REF_ORDER = OUT / "MCNS_bodyid_order.csv"
BLOCKS = ("APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C+D", "s-CPDN3E")
EXPECTED = {"APDN3": 12, "s-CPDN3A": 37, "s-CPDN3B": 23,
            "s-CPDN3C+D": 75, "s-CPDN3E": 24}
METRICS = (
    ("rank_union", "bodyid_similarity_rank_corr_union_overall.csv",
     "Rank-union (bodyId)", "rank_union", -1.0, 1.0),
    ("cosine", "bodyid_similarity_cosine_overall.csv",
     "Cosine (bodyId)", "cosine", 0.0, 1.0),
)


def fail(msg: str):
    raise SystemExit(f"[126 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, -1.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def metric_scale(name: str):
    top = M73._blend_linear(M73.p04.BRAIN_MESH_HEX["MCNS"],
                            M73.JACCARD_RED, 0.2)
    if name == "rank_union":
        return ((0.0, "#5B6B7F"), (0.5, "#FFFFFF"), (1.0, top))
    return ((0.0, "#FFFFFF"), (1.0, top))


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
    results = {}
    for short, filename, label, metric_name, zmin, zmax in METRICS:
        path = (TYPE_RUN / "intra_dataset" / "male-cns_v1_0" / "results"
                / filename)
        raw = pd.read_csv(path, index_col=0)
        raw.index = raw.index.map(str)
        raw.columns = raw.columns.map(str)
        raw_by_body = {}
        for axis in raw.index:
            body = str(axis).split("_")[0]
            if body in raw_by_body:
                fail(f"{short}: duplicate bodyId {body} in raw matrix")
            raw_by_body[body] = axis
        mapped = [raw_by_body.get(str(axis).split("_")[0])
                  for axis in labels]
        missing = [axis for axis, hit in zip(labels, mapped) if hit is None]
        if missing:
            fail(f"{short}: {len(missing)} reference bodyIds missing, "
                 f"e.g. {missing[:2]}")
        matrix = raw.loc[mapped, mapped].copy()
        matrix.index = labels
        matrix.columns = labels
        if not np.allclose(matrix, matrix.T, atol=1e-9):
            fail(f"{short}: matrix is not symmetric")
        if not np.allclose(np.diag(matrix), 1.0):
            fail(f"{short}: diagonal is not 1")
        ordered_labels = []
        block_info = []
        for group in BLOCKS:
            group_labels = [axis for axis in labels
                            if group_of[axis] == group]
            sub = matrix.loc[group_labels, group_labels].to_numpy(float)
            leaves = cluster_block(sub)
            block_order = [group_labels[i] for i in leaves]
            ordered_labels.extend(block_order)
            block_info.append((group, len(ordered_labels) - len(block_order),
                               len(block_order)))
        ordered = matrix.reindex(index=ordered_labels, columns=ordered_labels)
        if ordered.shape != (171, 171):
            fail(f"{short}: ordered matrix {ordered.shape}")
        if {t: c for t, _s, c in block_info} != EXPECTED:
            fail(f"{short}: block counts {block_info}")

        csv = OUT / f"MCNS_bodyid_{short}_ordered_CD_combined.csv"
        order_csv = OUT / f"MCNS_bodyid_order_{short}_CD_combined.csv"
        ordered.to_csv(csv)
        pd.DataFrame([
            {"order": i + 1, "axis_label": axis,
             "group": group_of[axis],
             "settled_label": by_axis.at[axis, "settled_label"],
             "native": by_axis.at[axis, "native"]}
            for i, axis in enumerate(ordered_labels)
        ]).to_csv(order_csv, index=False)
        left, bottom = M73.heatmap_margins(
            [str(x) for x in ordered.columns],
            [str(x) for x in ordered.index])
        name = f"bodyid_{short}_MCNS_CD_combined"
        html = M73._heatmap(
            ordered, OUT, name, label,
            color_scale=metric_scale(short),
            blocks=(block_info, block_info), margin_left=left,
            margin_bottom=bottom, zmin=zmin, zmax=zmax,
            title=f"MCNS bodyId {short.replace('_', '-')} — "
                  "s-CPDN3C+D combined")
        if html.stat().st_size < M73.MIN_HTML_BYTES:
            fail(f"{short}: HTML below minimum size")
        text = html.read_text(encoding="utf-8", errors="ignore")
        for block in BLOCKS:
            if block not in text:
                fail(f"{short}: HTML missing block label {block}")
        values = ordered.to_numpy(float)
        results[short] = {
            "html": html, "csv": csv, "order_csv": order_csv,
            "range": [float(values.min()), float(values.max())],
            "blocks": block_info,
        }
        print(f"[126] {short}: {ordered.shape}, range "
              f"{values.min():.3f}..{values.max():.3f}, "
              f"{html.stat().st_size:,} bytes")

    (OUT / "CD_combined_README.md").write_text(
        "# MCNS bodyId heatmaps — s-CPDN3C+D combined\n\n"
        "Three metric pages share this grouping: APDN3 stays as the leading "
        "reference block; s-CPDN3 is grouped as **A, B, C+D, E**. C and D are "
        "merged before clustering, so the C+D block is one 75-neuron block; "
        "each block is ordered by average-linkage clustering on 1 − that "
        "page's metric. Block sizes: APDN3 12, A 37, B 23, C+D 75, E 24 "
        "(171 × 171). The reference five-block Jaccard page is unchanged.\n\n"
        "| page | value range | color ramp |\n"
        "|---|---|---|\n"
        f"| Jaccard | 0..1 | white → MCNS-theme/Jaccard endpoint |\n"
        f"| Rank-union | {results['rank_union']['range'][0]:.2f}.."
        f"{results['rank_union']['range'][1]:.2f} | slate → white → "
        "theme/Jaccard endpoint, zmin −1 / zmax 1 |\n"
        f"| Cosine | {results['cosine']['range'][0]:.2f}.."
        f"{results['cosine']['range'][1]:.2f} | white → theme/Jaccard "
        "endpoint |\n\n"
        "Files:\n\n"
        "- `bodyid_jaccard_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_jaccard_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_CD_combined.csv`.\n"
        "- `bodyid_rank_union_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_rank_union_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_rank_union_CD_combined.csv`.\n"
        "- `bodyid_cosine_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_cosine_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_cosine_CD_combined.csv`.\n\n"
        "Rank-union and cosine values are read from the original 21-type "
        "profiling run, not from the Jaccard matrix.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-mcns-cd-combined-rank-cosine")
    manifest = {
        "script": "analysis/126_mcns_cd_combined_rank_cosine_heatmaps.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "reference_order": str(REF_ORDER.relative_to(be.PROJECT)),
        "raw_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "metrics": {
            short: {
                "raw": filename, "range": results[short]["range"],
                "blocks": [{"group": t, "start": s, "count": c}
                           for t, s, c in results[short]["blocks"]]}
            for short, filename, _l, _m, _a, _b in METRICS},
        "clustering": "average linkage on 1 - metric within each block",
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in (
                        "bodyid_rank_union_MCNS_CD_combined_heatmap.html",
                        "bodyid_cosine_MCNS_CD_combined_heatmap.html",
                        "MCNS_bodyid_rank_union_ordered_CD_combined.csv",
                        "MCNS_bodyid_cosine_ordered_CD_combined.csv",
                        "MCNS_bodyid_order_rank_union_CD_combined.csv",
                        "MCNS_bodyid_order_cosine_CD_combined.csv",
                        "CD_combined_README.md")},
        "gates": [
            "each metric covers 171 axes with A37/B23/C+D75/E24 + APDN3 12",
            "each matrix symmetric with unit diagonal",
            "each block internally clustered",
            "HTML above reference minimum and all block labels present",
        ],
        "caveats": [
            "C+D is a display grouping; source C/D labels remain separate.",
            "Display order is average linkage on 1 - metric.",
            "APDN3 is retained as a separate leading block.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[126] record: {record}")
    print("[126] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
