#!/usr/bin/env python
"""135 — populate FAFB cd1 from the CB4091 homolog finding.

Question
    The type mapper cannot resolve MCNS CB4091 in FAFB, so cd1 is empty
    there. Use the DROCAT Find Homologs run (MCNS CB4091 -> FAFB) to identify
    FAFB CD candidates currently sitting in c1/cd2 and assign them to cd1.

Method
    Aggregate the homolog run's bodyId_results by target FAFB bodyId: number
    of CB4091 sources, best/mean jaccard, best rank-union, adjacency and the
    target type. Restrict to FAFB reference neurons currently assigned to
    c1/cd2 whose target type is s-CPDN3C or s-CPDN3D. Rank by best jaccard,
    then source count, then adjacency, and take the top 20 unique targets
    (the MCNS CB4091 group size). Move them from c1/cd2 to cd1, redraw the
    FAFB filled heatmap, and leave the BANC assignment untouched.

Inputs
    data/type_mapping/FAFB-to-MCNS/TM VEV/MCNS_to_FAFB_CB4091_<stamp>/
    manual_group_assignment_filled.csv (current 132+134 state)
    FAFB bodyId combined matrix/order (130)

Outputs (figures/bodyid_jaccard_apdn3_cpdn3ae/)
    cb4091_fafb_homologs.csv              selected 20 + score evidence
    cb4091_fafb_type_summary.csv          copy of the run's type summary
    cb4091_fafb_bodyid_results.csv        copy of the run's bodyId results
    bodyid_combined_manual_assigned_FAFB_heatmap.html (redrawn)
    FAFB_bodyid_combined_manual_assigned_{ordered,order}.csv (redrawn)
    manual_group_assignment_filled.csv    FAFB rows updated; BANC unchanged
    cb4091_fafb_homologs_README.md

Dependency
    Run 132, then 135, then 133 to regenerate the FAFB skeleton scene.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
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
RUN_ROOT = PROJECT / "data/type_mapping/FAFB-to-MCNS/TM VEV"
FILLED = OUT_FIG / "manual_group_assignment_filled.csv"
sys.path.insert(0, str(PROJECT))

import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_cb4091", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_cb4091"] = M73
SPEC.loader.exec_module(M73)

TARGET_TYPES = {"s-CPDN3C", "s-CPDN3D"}
CURRENT_GROUPS = {"c1", "cd2"}
TOP_N = 20


def fail(msg: str):
    raise SystemExit(f"[135 GATE FAIL] {msg}")


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def main() -> int:
    runs = sorted(RUN_ROOT.glob("MCNS_to_FAFB_CB4091_*"))
    if not runs:
        fail("no MCNS_to_FAFB_CB4091 homolog run found")
    run = runs[-1]
    body_path = run / "results/bodyid_results.csv"
    type_path = run / "results/type_summary.csv"
    for path in (body_path, type_path, FILLED):
        if not path.is_file():
            fail(f"missing {path}")

    body = pd.read_csv(body_path, dtype=str)
    for column in ("jaccard", "rank_union", "cosine", "adjacency_score"):
        body[column] = pd.to_numeric(body[column], errors="coerce")
    agg = body.groupby("target_bodyId").agg(
        sources=("source_bodyId", "nunique"),
        best_jaccard=("jaccard", "max"),
        mean_jaccard=("jaccard", "mean"),
        best_rank_union=("rank_union", "max"),
        best_cosine=("cosine", "max"),
        best_adjacency=("adjacency_score", "max"),
        target_type=("target_type", "first"),
        target_instance=("target_instance", "first"),
    ).reset_index()

    filled = pd.read_csv(FILLED, dtype=str, keep_default_na=False)
    fafb = filled[filled["dataset"] == "FAFB"].copy()
    current_group = dict(zip(fafb["bodyId"], fafb["manual_group"]))
    agg["current_group"] = agg["target_bodyId"].map(current_group)
    selected = agg[
        agg["current_group"].isin(CURRENT_GROUPS)
        & agg["target_type"].isin(TARGET_TYPES)
    ].sort_values(
        ["best_jaccard", "sources", "best_adjacency"],
        ascending=False).head(TOP_N).reset_index(drop=True)
    if len(selected) != TOP_N:
        fail(f"selected {len(selected)} candidates, expected {TOP_N}")
    selected["selection_rank"] = range(1, len(selected) + 1)
    selected.to_csv(OUT_FIG / "cb4091_fafb_homologs.csv", index=False)
    shutil.copy2(type_path, OUT_FIG / "cb4091_fafb_type_summary.csv")
    shutil.copy2(body_path, OUT_FIG / "cb4091_fafb_bodyid_results.csv")

    # Update the filled table: FAFB selected cells to cd1; BANC untouched.
    pre_banc = filled[filled["dataset"] == "BANCv888"].copy()
    axis_by_body = {
        row["bodyId"]: row["axis_label"]
        for _, row in fafb.iterrows()}
    missing = [b for b in selected["target_bodyId"]
               if b not in axis_by_body]
    if missing:
        fail(f"selected bodyIds absent from FAFB reference: {missing}")
    for column in ("homolog_rank", "homolog_best_jaccard",
                   "homolog_sources", "previous_group"):
        if column not in filled.columns:
            filled[column] = ""
    for row in selected.itertuples():
        axis = axis_by_body[row.target_bodyId]
        mask = ((filled["dataset"] == "FAFB")
                & (filled["axis_label"] == axis))
        filled.loc[mask, "manual_group"] = "cd1"
        filled.loc[mask, "assignment_status"] = "CB4091 FAFB homolog"
        filled.loc[mask, "previous_group"] = row.current_group
        filled.loc[mask, "homolog_rank"] = row.selection_rank
        filled.loc[mask, "homolog_best_jaccard"] = row.best_jaccard
        filled.loc[mask, "homolog_sources"] = row.sources
        filled.loc[mask, "evidence"] = (
            "Find Homologs MCNS CB4091->FAFB; "
            f"rank {row.selection_rank}/{TOP_N}; best jaccard "
            f"{row.best_jaccard:.4f}; {row.sources} sources; "
            f"previous {row.current_group}")
    post_banc = filled[filled["dataset"] == "BANCv888"].copy()
    if not pre_banc.equals(post_banc.reindex(columns=pre_banc.columns)):
        fail("BANC rows changed; this pass only updates FAFB")
    filled.to_csv(FILLED, index=False)

    fafb_groups = filled[filled["dataset"] == "FAFB"]["manual_group"]
    if len(fafb_groups) != 169:
        fail(f"FAFB rows {len(fafb_groups)}")
    counts = fafb_groups.value_counts().to_dict()
    if counts.get("cd1") != TOP_N:
        fail(f"cd1 has {counts.get('cd1')} cells")
    if sum(counts.values()) != 169:
        fail("FAFB groups do not sum to 169")

    # Redraw the FAFB filled bodyId heatmap with the new cd1 block.
    matrix = pd.read_csv(
        OUT_FIG / "FAFB_bodyid_combined_ordered.csv", index_col=0)
    matrix.index = matrix.index.map(str)
    matrix.columns = matrix.columns.map(str)
    order = pd.read_csv(
        OUT_FIG / "FAFB_bodyid_combined_order.csv", dtype=str)
    order["axis_label"] = order["axis_label"].map(str)
    labels = order["axis_label"].tolist()
    matrix = matrix.reindex(index=labels, columns=labels)
    group_of = dict(zip(
        filled.loc[filled["dataset"] == "FAFB", "axis_label"],
        filled.loc[filled["dataset"] == "FAFB", "manual_group"]))
    annotations = pd.read_csv(DATA / "annotations.csv", dtype=str,
                              keep_default_na=False)
    group_order = list(dict.fromkeys(annotations["user_group"]))
    groups = [g for g in group_order
              if any(v == g for v in group_of.values())]
    ordered_labels = []
    block_info = []
    for group in groups:
        block_labels = [a for a in labels if group_of.get(a) == group]
        idx = [labels.index(a) for a in block_labels]
        sub = matrix.to_numpy(float)[np.ix_(idx, idx)]
        block_order = [block_labels[i] for i in cluster_block(sub)]
        ordered_labels.extend(block_order)
        block_info.append((group, len(ordered_labels) - len(block_order),
                           len(block_order)))
    if len(ordered_labels) != len(labels):
        fail("ordered FAFB axes do not cover all cells")
    idx = [labels.index(a) for a in ordered_labels]
    ordered = matrix.to_numpy(float)[np.ix_(idx, idx)]
    pd.DataFrame(ordered, index=ordered_labels,
                 columns=ordered_labels).to_csv(
        OUT_FIG / "FAFB_bodyid_combined_manual_assigned_ordered.csv")
    meta = order.set_index("axis_label")
    pd.DataFrame([
        {"order": i + 1, "axis_label": axis,
         "manual_group": group_of[axis],
         "settled_label": meta.at[axis, "settled_label"],
         "native": meta.at[axis, "native"]}
        for i, axis in enumerate(ordered_labels)
    ]).to_csv(OUT_FIG / "FAFB_bodyid_combined_manual_assigned_order.csv",
              index=False)

    left, bottom = M73.heatmap_margins(ordered_labels, ordered_labels)
    top = M73._blend_linear(M73.p04.BRAIN_MESH_HEX["FAFB"],
                            M73.JACCARD_RED, 0.2)
    row_display = [(label if count >= 4 else "", start, count)
                   for label, start, count in block_info]
    col_display = [("", start, count)
                   for _label, start, count in block_info]
    html = M73._heatmap(
        pd.DataFrame(ordered, index=ordered_labels,
                     columns=ordered_labels),
        OUT_FIG, "bodyid_combined_manual_assigned_FAFB",
        "Combined similarity (1/3 each)",
        color_scale=((0.0, "#FFFFFF"), (1.0, top)),
        blocks=(row_display, col_display), margin_left=left,
        margin_bottom=bottom, zmin=0.0, zmax=1.0,
        title="FAFB bodyId combined — filled manual groups (CB4091 cd1)")
    if html.stat().st_size < M73.MIN_HTML_BYTES:
        fail("FAFB HTML below minimum")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for label, _start, count in block_info:
        if count >= 4 and label not in text:
            fail(f"FAFB HTML missing label {label}")

    (OUT_FIG / "cb4091_fafb_homologs_README.md").write_text(
        "# FAFB cd1 from the CB4091 homolog finding\n\n"
        "The type mapper has no FAFB CB4091 type. A DROCAT Find Homologs run "
        "(`MCNS_to_FAFB_CB4091`; male-cns:v1.0 -> flywire_FAFB_v783, "
        "fast adjacency, top_n=100, min_shared_partners=2, min_weight=3) was "
        "used to identify FAFB homolog candidates. Targets were restricted to "
        "the current FAFB reference cells in **c1/cd2** with target type "
        "s-CPDN3C/s-CPDN3D; the top 20 unique targets by best Jaccard (then "
        "source count, then adjacency) were moved to **cd1**. "
        "`cb4091_fafb_homologs.csv` lists the 20 and every score used.\n\n"
        f"New FAFB counts: " + ", ".join(
            f"{g} {counts[g]}" for g in group_order if g in counts)
        + ".\n\n"
        "The BANC assignment was not changed. The selected FAFB cells were "
        "previously c1 (7) or cd2 (13); one stronger candidate currently in "
        "d2 was excluded by the c1/cd2 restriction. The FAFB heatmap was "
        "redrawn; rerun 133 for the FAFB skeleton scene. Evidence copies: "
        "`cb4091_fafb_type_summary.csv`, `cb4091_fafb_bodyid_results.csv`.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-cb4091-fafb-cd1-homologs")
    manifest = {
        "script": "analysis/135_cb4091_fafb_cd1_homologs.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "homolog_run": str(run.relative_to(be.PROJECT)),
        "query": "CB4091", "source_dataset": "male-cns:v1.0",
        "target_dataset": "flywire_FAFB_v783",
        "selection": {
            "current_groups": sorted(CURRENT_GROUPS),
            "target_types": sorted(TARGET_TYPES),
            "top_n": TOP_N,
            "order": "best_jaccard, sources, best_adjacency",
        },
        "selected": selected[["selection_rank", "target_bodyId",
                              "target_type", "current_group",
                              "sources", "best_jaccard"]].to_dict(
                                  orient="records"),
        "fafb_counts": counts,
        "outputs": {
            "html": str(html.relative_to(be.PROJECT)),
            "homologs": str((OUT_FIG / "cb4091_fafb_homologs.csv")
                            .relative_to(be.PROJECT)),
            "assignment": str(FILLED.relative_to(be.PROJECT)),
        },
        "gates": [
            "20 unique selected targets, all in FAFB reference c1/cd2",
            "target types s-CPDN3C/D only",
            "BANC rows unchanged",
            "FAFB counts sum to 169 and cd1 is 20",
            "FAFB HTML above minimum and displayed labels present",
        ],
        "caveats": [
            "Selection is a top-20 homolog ranking, not a one-to-one bodyId "
            "pairing; scores are weak-moderate (best jaccard 0.18-0.33).",
            "BANC cd1 remains empty; this pass updates FAFB only.",
            "One d2 candidate with best jaccard 0.214 was excluded by the "
            "c1/cd2 restriction.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    print(f"[135] selected {len(selected)} targets; FAFB counts {counts}")
    print(f"[135] HTML {html}")
    print(f"[135] record: {record}")
    print("[135] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
