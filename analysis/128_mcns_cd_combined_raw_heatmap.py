#!/usr/bin/env python
"""128 — MCNS bodyId combined heatmap using raw rank-union (-1..1).

Question
    Use rank-union in its native signed range instead of mapping it to [0,1]
    before the equal-weight combination, and render the resulting combined
    matrix as a new heatmap.

Method
    Read the original Jaccard, rank-union and cosine bodyId matrices, map the
    axes to the reference order, and form

        S_raw = (Jaccard + rank_union + cosine) / 3

    with rank-union left in [-1,1]. The combined range is therefore
    [-1/3, 1]; negative values mean the rank-union anti-correlation outweighs
    the Jaccard and cosine overlap. Order each block (APDN3, A, B, C+D, E) by
    average-linkage clustering on 1 - S_raw and render on a diverging scale:
    slate at -1/3, white at 0, theme/Jaccard endpoint at 1.

Outputs
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        bodyid_combined_raw_MCNS_CD_combined_heatmap.html
        MCNS_bodyid_combined_raw_ordered_CD_combined.csv
        MCNS_bodyid_order_combined_raw_CD_combined.csv
        CD_combined_README.md (updated to list all five pages)
    records/<date>_type_mapper-mcns-cd-combined-raw-rank-union/

Gates
    Components cover 171 axes and are symmetric with unit diagonal; S_raw is
    symmetric, unit-diagonal and inside [-1/3, 1]; the S_raw distribution
    matches the raw_untransformed_mean row of combined_metric_summary.csv;
    blocks are APDN3 12 / A 37 / B 23 / C+D 75 / E 24; the HTML is above the
    reference minimum and contains all block labels.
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
    "m127_raw_base", be.ANALYSIS / "127_mcns_cd_combined_joint_heatmap.py")
M127 = importlib.util.module_from_spec(SPEC)
sys.modules["m127_raw_base"] = M127
SPEC.loader.exec_module(M127)
M73 = M127.M73

OUT = M127.OUT
REF_ORDER = M127.REF_ORDER
BLOCKS = M127.BLOCKS
EXPECTED = M127.EXPECTED
COMPONENTS = M127.COMPONENTS
SUMMARY_CSV = OUT / "combined_metric_summary.csv"
HTML_NAME = "bodyid_combined_raw_MCNS_CD_combined"
ZMIN = -1.0 / 3.0
ZMAX = 1.0


def fail(msg: str):
    raise SystemExit(f"[128 GATE FAIL] {msg}")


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
        short: M127.load_component(filename, labels, short)
        for short, filename, _zmin, _zmax in COMPONENTS}
    for short, _filename, zmin, zmax in COMPONENTS:
        values = components[short]
        if values.min() < zmin - 1e-9 or values.max() > zmax + 1e-9:
            fail(f"{short}: values outside [{zmin}, {zmax}]")

    jaccard = components["jaccard"]
    rank = components["rank_union"]
    cosine = components["cosine"]
    raw = (jaccard + rank + cosine) / 3.0
    if not np.allclose(raw, raw.T, atol=1e-12):
        fail("S_raw is not symmetric")
    if not np.allclose(np.diag(raw), 1.0, atol=1e-12):
        fail("S_raw diagonal is not 1")
    if raw.min() < ZMIN - 1e-12 or raw.max() > ZMAX + 1e-12:
        fail(f"S_raw outside [{ZMIN:.4f}, {ZMAX}]")
    off = M127.offdiag(raw)

    summary = pd.read_csv(SUMMARY_CSV)
    reference = summary[summary["metric"] == "raw_untransformed_mean"]
    if len(reference) != 1:
        fail("combined_metric_summary.csv lacks one raw mean row")
    reference = reference.iloc[0]
    for field, value in (
            ("min", float(off.min())), ("median", float(np.median(off))),
            ("mean", float(off.mean())), ("max", float(off.max()))):
        if not np.isclose(float(reference[field]), value, atol=1e-12):
            fail(f"S_raw {field} does not match the 127 sensitivity row")

    ordered_labels = []
    block_info = []
    for group in BLOCKS:
        group_labels = [axis for axis in labels
                        if group_of[axis] == group]
        group_index = [labels.index(x) for x in group_labels]
        sub = raw[np.ix_(group_index, group_index)]
        block_order = [group_labels[i] for i in M127.cluster_block(sub)]
        ordered_labels.extend(block_order)
        block_info.append((group, len(ordered_labels) - len(block_order),
                           len(block_order)))
    if {t: c for t, _s, c in block_info} != EXPECTED:
        fail(f"block counts {block_info}")
    index = [labels.index(x) for x in ordered_labels]
    ordered = raw[np.ix_(index, index)]

    csv = OUT / "MCNS_bodyid_combined_raw_ordered_CD_combined.csv"
    order_csv = OUT / "MCNS_bodyid_order_combined_raw_CD_combined.csv"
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
    white_at = (0.0 - ZMIN) / (ZMAX - ZMIN)
    html = M73._heatmap(
        pd.DataFrame(ordered, index=ordered_labels, columns=ordered_labels),
        OUT, HTML_NAME, "Combined raw (1/3 each)",
        color_scale=((0.0, "#5B6B7F"), (white_at, "#FFFFFF"),
                     (1.0, top)),
        blocks=(block_info, block_info), margin_left=left,
        margin_bottom=bottom, zmin=ZMIN, zmax=ZMAX,
        title="MCNS bodyId combined raw (Jaccard + rank-union + cosine, "
              "1/3 each) — s-CPDN3C+D combined")
    if html.stat().st_size < M73.MIN_HTML_BYTES:
        fail(f"HTML is under {M73.MIN_HTML_BYTES:,} bytes")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for block in BLOCKS:
        if block not in text:
            fail(f"HTML is missing block label {block}")

    (OUT / "CD_combined_README.md").write_text(
        "# MCNS bodyId heatmaps — s-CPDN3C+D combined\n\n"
        "Five metric pages share this grouping: APDN3 stays as the leading "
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
        f"| Combined, mapped | {summary[summary['metric'] == 'combined']['min'].iloc[0]:.2f}.."
        "1.00 | white → theme/Jaccard endpoint |\n"
        f"| Combined, raw rank-union | −{abs(off.min()):.2f}.."
        f"{raw.max():.2f} | slate → white → theme/Jaccard endpoint, "
        "zmin −1/3 / zmax 1 |\n\n"
        "**Mapped combined rule.** Jaccard and cosine are already "
        "similarities in [0,1]. Rank-union is signed in [−1,1] with a "
        "negative off-diagonal baseline, so the mapped page uses "
        "**S = (J + (R + 1) / 2 + C) / 3**; each metric contributes one "
        "third on a common [0,1] scale. The raw mean is a sensitivity row in "
        "`combined_metric_summary.csv`.\n\n"
        "**Raw combined rule.** The raw page uses rank-union natively: "
        "**S_raw = (J + R + C) / 3**. Its theoretical range is [−1/3, 1]; "
        f"{int((off < 0).sum()):,} of {off.size:,} off-diagonal pairs are "
        "negative, meaning rank-union anti-correlation outweighs the "
        "Jaccard/cosine overlap. It is drawn diverging with white at 0 "
        "(zmin −1/3, zmax 1) and clustered independently on 1 − S_raw, so "
        "its axis order can differ from the mapped combined page.\n\n"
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
        "- `bodyid_combined_raw_MCNS_CD_combined_heatmap.html` + "
        "`MCNS_bodyid_combined_raw_ordered_CD_combined.csv` + "
        "`MCNS_bodyid_order_combined_raw_CD_combined.csv`.\n"
        "- `combined_metric_summary.csv` — component and combined "
        "distributions, including both combined means.\n\n"
        "All values are read from the original 21-type profiling run, not "
        "derived from the Jaccard page.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-mcns-cd-combined-raw-rank-union")
    manifest = {
        "script": "analysis/128_mcns_cd_combined_raw_heatmap.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "reference_order": str(REF_ORDER.relative_to(be.PROJECT)),
        "raw_run": str(M127.TYPE_RUN.relative_to(be.PROJECT)),
        "formula": "S_raw = (Jaccard + rank_union + cosine) / 3",
        "components": {
            short: {
                "raw": filename,
                "range": [float(components[short].min()),
                          float(components[short].max())],
            }
            for short, filename, _zmin, _zmax in COMPONENTS},
        "raw_combined_range": [float(raw.min()), float(raw.max())],
        "raw_combined_offdiag": {
            "min": float(off.min()), "median": float(np.median(off)),
            "mean": float(off.mean()), "max": float(off.max()),
            "negative_pairs": int((off < 0).sum()),
            "pairs": int(off.size),
        },
        "colour_scale": {"zmin": ZMIN, "white_value": 0.0,
                         "white_stop": white_at, "zmax": ZMAX},
        "blocks": [{"group": t, "start": s, "count": c}
                   for t, s, c in block_info],
        "clustering": "average linkage on 1 - S_raw within each block",
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in (
                        "bodyid_combined_raw_MCNS_CD_combined_heatmap.html",
                        "MCNS_bodyid_combined_raw_ordered_CD_combined.csv",
                        "MCNS_bodyid_order_combined_raw_CD_combined.csv",
                        "CD_combined_README.md")},
        "gates": [
            "three components each cover 171 axes, symmetric, unit diagonal",
            "S_raw symmetric, unit diagonal, inside [-1/3, 1]",
            "S_raw distribution matches the 127 raw-mean sensitivity row",
            "blocks APDN3 12 / A 37 / B 23 / C+D 75 / E 24",
            "HTML above reference minimum and all block labels present",
        ],
        "caveats": [
            "Rank-union is used natively in [-1,1]; negative combined values "
            "mean anti-correlation outweighs Jaccard/cosine overlap.",
            "S_raw is clustered independently, so its order can differ from "
            "the mapped combined page.",
            "C+D is a display grouping; source C/D labels remain separate.",
            "APDN3 is retained as a separate leading block.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[128] S_raw {raw.shape}, range {raw.min():.3f}..{raw.max():.3f}, "
          f"negative offdiag {(off < 0).sum():,}/{off.size:,}")
    print(f"[128] HTML {html} ({html.stat().st_size:,} bytes)")
    print(f"[128] record: {record}")
    print("[128] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
