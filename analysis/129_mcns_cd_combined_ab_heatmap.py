#!/usr/bin/env python
"""129 — MCNS combined heatmap with s-CPDN3A+B, C+D and E blocks.

Question
    Remove the block boundary between s-CPDN3A and s-CPDN3B as well as the
    existing C+D boundary, and group the combined heatmap as APDN3,
    s-CPDN3A+B, s-CPDN3C+D, s-CPDN3E.

Method
    Reuse the mapped combined score from 127,
    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3, and the original
    profiling matrices. Map A and B to one 60-neuron group (A 37 + B 23) and
    C and D to one 75-neuron group. Cluster every block independently with
    average linkage on 1 - S, so the A+B neurons are ordered together and
    can interleave across the former A/B boundary. APDN3 and C+D/E retain
    the 127 ordering; only the A+B block changes.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_combined_MCNS_AB_CD_E_heatmap.html
        MCNS_bodyid_combined_AB_CD_E_ordered.csv
        MCNS_bodyid_order_combined_AB_CD_E.csv
        CD_combined_README.md (updated)
    records/<date>_type_mapper-mcns-cd-combined-ab/

Gates
    Blocks APDN3 12 / A+B 60 / C+D 75 / E 24; values equal the 127 combined
    matrix after reindexing; APDN3, C+D and E orders match 127; the A+B block
    contains both A and B neurons and at least one A/B adjacency; the HTML is
    above the reference minimum and contains all block labels.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m129_base", be.ANALYSIS / "127_mcns_cd_combined_joint_heatmap.py")
M127 = importlib.util.module_from_spec(SPEC)
sys.modules["m129_base"] = M127
SPEC.loader.exec_module(M127)
M73 = M127.M73

OUT = M127.OUT
REF_ORDER = M127.REF_ORDER
PREV_ORDER = OUT / "MCNS_bodyid_order_combined_CD_combined.csv"
PREV_MATRIX = OUT / "MCNS_bodyid_combined_ordered_CD_combined.csv"
BLOCKS = ("APDN3", "s-CPDN3A+B", "s-CPDN3C+D", "s-CPDN3E")
EXPECTED = {"APDN3": 12, "s-CPDN3A+B": 60,
            "s-CPDN3C+D": 75, "s-CPDN3E": 24}


def fail(msg: str):
    raise SystemExit(f"[129 GATE FAIL] {msg}")


def main() -> int:
    order = pd.read_csv(REF_ORDER)
    order["axis_label"] = order["axis_label"].map(str)
    labels = order["axis_label"].tolist()
    by_axis = order.set_index("axis_label")
    group_of = {}
    for axis in labels:
        settled = str(by_axis.at[axis, "settled_label"])
        if settled in ("s-CPDN3A", "s-CPDN3B"):
            group_of[axis] = "s-CPDN3A+B"
        elif settled in ("s-CPDN3C", "s-CPDN3D"):
            group_of[axis] = "s-CPDN3C+D"
        else:
            group_of[axis] = settled

    components = {
        short: M127.load_component(filename, labels, short)
        for short, filename, _zmin, _zmax in M127.COMPONENTS}
    combined = (components["jaccard"]
                + (components["rank_union"] + 1.0) / 2.0
                + components["cosine"]) / 3.0
    if not np.allclose(combined, combined.T, atol=1e-12):
        fail("combined matrix is not symmetric")
    if not np.allclose(np.diag(combined), 1.0, atol=1e-12):
        fail("combined diagonal is not 1")

    ordered_labels = []
    block_info = []
    for group in BLOCKS:
        group_labels = [axis for axis in labels
                        if group_of[axis] == group]
        group_index = [labels.index(x) for x in group_labels]
        sub = combined[np.ix_(group_index, group_index)]
        block_order = [group_labels[i] for i in M127.cluster_block(sub)]
        ordered_labels.extend(block_order)
        block_info.append((group, len(ordered_labels) - len(block_order),
                           len(block_order)))
    if {t: c for t, _s, c in block_info} != EXPECTED:
        fail(f"block counts {block_info}")
    index = [labels.index(x) for x in ordered_labels]
    ordered = combined[np.ix_(index, index)]

    previous = pd.read_csv(PREV_MATRIX, index_col=0)
    previous.index = previous.index.map(str)
    previous.columns = previous.columns.map(str)
    aligned = previous.reindex(index=ordered_labels,
                               columns=ordered_labels).to_numpy(float)
    if not np.allclose(ordered, aligned, atol=1e-12):
        fail("ordered values differ from the 127 combined matrix")

    previous_order = pd.read_csv(PREV_ORDER)
    previous_order["axis_label"] = previous_order["axis_label"].map(str)
    previous_labels = previous_order["axis_label"].tolist()
    previous_groups = previous_order["group"].astype(str).tolist()
    for group in ("APDN3", "s-CPDN3C+D", "s-CPDN3E"):
        new_seq = [axis for axis in ordered_labels
                   if group_of[axis] == group]
        old_seq = [axis for axis, old_group
                   in zip(previous_labels, previous_groups)
                   if old_group == group]
        if new_seq != old_seq:
            fail(f"{group} order changed relative to 127")

    ab_labels = [axis for axis in ordered_labels
                 if group_of[axis] == "s-CPDN3A+B"]
    ab_kind = ["A" if str(by_axis.at[axis, "settled_label"]) == "s-CPDN3A"
               else "B" for axis in ab_labels]
    transitions = sum(1 for i in range(1, len(ab_kind))
                      if ab_kind[i] != ab_kind[i - 1])
    if set(ab_kind) != {"A", "B"}:
        fail("A+B block lost one of the broad labels")
    if transitions == 0:
        fail("A+B block has no A/B adjacency; boundary was not removed")

    csv = OUT / "MCNS_bodyid_combined_AB_CD_E_ordered.csv"
    order_csv = OUT / "MCNS_bodyid_order_combined_AB_CD_E.csv"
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
        OUT, "bodyid_combined_MCNS_AB_CD_E",
        "Combined similarity (1/3 each)",
        color_scale=((0.0, "#FFFFFF"), (1.0, top)),
        blocks=(block_info, block_info), margin_left=left,
        margin_bottom=bottom, zmin=0.0, zmax=1.0,
        title="MCNS bodyId combined (Jaccard + rank-union + cosine, "
              "1/3 each) — s-CPDN3A+B / C+D / E")
    if html.stat().st_size < M73.MIN_HTML_BYTES:
        fail(f"HTML is under {M73.MIN_HTML_BYTES:,} bytes")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for block in BLOCKS:
        if block not in text:
            fail(f"HTML is missing block label {block}")

    (OUT / "CD_combined_README.md").write_text(
        "# MCNS bodyId heatmaps — s-CPDN3C+D combined\n\n"
        "Four metric pages share this grouping: APDN3 stays as the leading "
        "reference block; s-CPDN3 is grouped as **A, B, C+D, E**. C and D are "
        "merged before clustering, so the C+D block is one 75-neuron block; "
        "each block is ordered by average-linkage clustering on 1 − that "
        "page's metric. Block sizes: APDN3 12, A 37, B 23, C+D 75, E 24 "
        "(171 × 171). The reference five-block Jaccard page is unchanged.\n\n"
        "One additional combined page removes the A/B boundary as well: "
        "**APDN3, s-CPDN3A+B, s-CPDN3C+D, s-CPDN3E** (12 / 60 / 75 / 24). "
        "It uses the same mapped combined score S = (J + (R + 1)/2 + C)/3; "
        "the 60 A+B neurons are clustered together, so A and B interleave "
        "instead of meeting at a block frame. APDN3, C+D and E keep the "
        "four-block page's order.\n\n"
        "| page | value range | color ramp |\n"
        "|---|---|---|\n"
        "| Jaccard | 0..1 | white → MCNS-theme/Jaccard endpoint |\n"
        "| Rank-union | −0.87..1.00 | slate → white → theme/Jaccard "
        "endpoint, zmin −1 / zmax 1 |\n"
        "| Cosine | 0.00..1.00 | white → theme/Jaccard endpoint |\n"
        "| Combined (1/3 each) | 0.02..1.00 | white → theme/Jaccard "
        "endpoint |\n"
        "| Combined, A+B / C+D / E | 0.02..1.00 | white → theme/Jaccard "
        "endpoint |\n\n"
        "**Combined rule.** Jaccard and cosine are already similarities in "
        "[0,1]. Rank-union is signed in [−1,1] with a negative off-diagonal "
        "baseline, so it is affine-mapped to [0,1] as (R + 1) / 2 before the "
        "equal-weight mean: **S = (J + (R + 1) / 2 + C) / 3**. Each metric "
        "contributes one third. The raw mean is included only in "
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
        "`MCNS_bodyid_order_combined_CD_combined.csv`.\n"
        "- `bodyid_combined_MCNS_AB_CD_E_heatmap.html` + "
        "`MCNS_bodyid_combined_AB_CD_E_ordered.csv` + "
        "`MCNS_bodyid_order_combined_AB_CD_E.csv`.\n"
        "- `combined_metric_summary.csv` — component and combined "
        "distributions.\n\n"
        "All values are read from the original 21-type profiling run, not "
        "derived from the Jaccard page.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-mcns-cd-combined-ab")
    manifest = {
        "script": "analysis/129_mcns_cd_combined_ab_heatmap.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "reference_order": str(REF_ORDER.relative_to(be.PROJECT)),
        "raw_run": str(M127.TYPE_RUN.relative_to(be.PROJECT)),
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "blocks": [{"group": t, "start": s, "count": c}
                   for t, s, c in block_info],
        "ab_block": {
            "size": len(ab_labels),
            "A": ab_kind.count("A"),
            "B": ab_kind.count("B"),
            "runs": transitions + 1,
            "ab_adjacent_transitions": transitions,
        },
        "clustering": "average linkage on 1 - S within each block",
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in (
                        "bodyid_combined_MCNS_AB_CD_E_heatmap.html",
                        "MCNS_bodyid_combined_AB_CD_E_ordered.csv",
                        "MCNS_bodyid_order_combined_AB_CD_E.csv",
                        "CD_combined_README.md")},
        "gates": [
            "blocks APDN3 12 / A+B 60 / C+D 75 / E 24",
            "ordered values equal the 127 combined matrix after reindexing",
            "APDN3, C+D and E orders match 127",
            "A+B block contains both labels and at least one A/B adjacency",
            "HTML above reference minimum and all block labels present",
        ],
        "caveats": [
            "A/B is a display grouping; source A and B labels remain separate.",
            "C+D is a display grouping; source C and D labels remain separate.",
            "APDN3 is retained as a separate leading block.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[129] blocks {block_info}")
    print(f"[129] A+B {len(ab_labels)} (A {ab_kind.count('A')}, "
          f"B {ab_kind.count('B')}), runs {transitions + 1}, "
          f"transitions {transitions}")
    print(f"[129] HTML {html} ({html.stat().st_size:,} bytes)")
    print(f"[129] record: {record}")
    print("[129] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
