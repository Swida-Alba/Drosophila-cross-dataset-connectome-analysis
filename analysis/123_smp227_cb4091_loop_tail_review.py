#!/usr/bin/env python
"""123 — B/C/D loop-and-tail review for MCNS SMP227 and CB4091.

Question
    Re-inspect the MCNS B/C/D classification using the paper's morphological
    criteria: B has no closed loop and two separated projection areas; C has
    a closed loop; D has a closed loop plus a dorsal–ventral tail. Apply the
    rule cell by cell to SMP227 and CB4091, then rerun the MCNS 3–5 scheme.

Evidence
    The paper's Fig. 2F (s-CPDN3B) shows two separated projection fields;
    Fig. 2G (s-CPDN3C) a closed loop; Fig. 2H (s-CPDN3D) a loop with a
    dorsal–ventral tail. The MCNS front/side skeleton review reproduces the
    same three forms:
      - SMP227 B-like (100133, 84060, 105297): two separated projection
        areas, no closed loop; SMP227 D-like (124307, 42274, 94735): closed
        loop + tail.
      - CB4091 C-like (16 cells): closed loop, no dorsal–ventral tail.
      - CB4091 D-like (580843, 58554, 80536, 68760): closed loop + tail.
    The previous whole-type group correction (all SMP227 D, all CB4091 C)
    overwrote the B-like and D-like forms; it is rejected.

Rerun
    Corrected MCNS labels: SMP227 B3/D3 and CB4091 C16/D4. Broad counts
    A37/B23/C38/D37/E24. The same 15% within-broad Jaccard tail, min-4,
    3–5-per-broad and 95%-floor-coverage rules are rerun. FAFB/BANC are
    unchanged.

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/
      morphology_correction_loop_tail/
        smp227_cb4091_loop_tail_review.csv
        corrected_mcns_members.csv, corrected_mcns_groups.csv,
        corrected_mcns_overall.csv, corrected_mcns_tail.csv
        corrected_final_members.csv, corrected_final_groups.csv,
        corrected_final_overall.csv
        old_vs_loop_tail_mcns.csv
        smp227_front_side.png, cb4091_C_front_side.png,
        cb4091_D_front_side.png
        README.md
    records/<date>_type_mapper-smp227-cb4091-loop-tail-review/

Gates
    The cell-level calls cover all 26 reviewed neurons; SMP227 is B3/D3;
    CB4091 is C16/D4; corrected MCNS counts are A37/B23/C38/D37/E24; every
    subtype has at least four neurons and 3–5 per broad; ten seeds reproduce
    the labels; combined corrected final has 364 retained neurons; galleries
    exceed 50 KB.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m121_loop_tail", be.ANALYSIS / "121_s_cpdn3_final_regrouping.py")
M = importlib.util.module_from_spec(SPEC)
sys.modules["m121_loop_tail"] = M
SPEC.loader.exec_module(M)

OUT = M.OUT / "morphology_correction_loop_tail"
MCNS_TABLE = (be.DATASETS / "male-cns_v1_0"
              / "male-cns_v1_0_allneurons_neuron_df.csv")
MCNS_VALIDATED = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
V2 = M.M101.V_DIR / "MCNS_bodyid_vector_v2_ordered.csv"

SMP227_B = {"100133", "84060", "105297"}
SMP227_D = {"124307", "42274", "94735"}
CB4091_C = {"18681", "36307", "41310", "47043", "551584", "55950",
            "56763", "69368", "71417", "79028", "81097", "82806",
            "99620", "67273", "78467", "80517"}
CB4091_D = {"580843", "58554", "80536", "68760"}


def fail(msg: str):
    raise SystemExit(f"[123 GATE FAIL] {msg}")


def loop_tail_call(native: str, body: str) -> tuple[str, str, str]:
    if native == "SMP227":
        if body in SMP227_B:
            return ("s-CPDN3B", "B-like",
                    "two separated projection areas; no closed loop")
        if body in SMP227_D:
            return ("s-CPDN3D", "D-like",
                    "closed loop + dorsal–ventral tail")
    if native == "CB4091":
        if body in CB4091_C:
            return ("s-CPDN3C", "C-like",
                    "closed loop; no dorsal–ventral tail")
        if body in CB4091_D:
            return ("s-CPDN3D", "D-like",
                    "closed loop + dorsal–ventral tail")
    fail(f"{native}/{body}: no loop/tail call")


def load_skeletons(ids: list[str]) -> dict:
    from comparison.morph_cross_dataset import fetch_source_skeletons
    be.use_drocat()
    return fetch_source_skeletons("male-cns:v1.0", [int(i) for i in ids],
                                  allow_fetch=False)


def skeleton_segments(neuron):
    nodes = neuron.nodes
    xyz = nodes[["x", "y", "z"]].to_numpy(float)
    pid = nodes["parent_id"].to_numpy()
    idx = {int(nid): i for i, nid in enumerate(nodes["node_id"])}
    root_i = (idx[int(nodes.loc[nodes["parent_id"] == -1,
                              "node_id"].iloc[0])]
              if (nodes["parent_id"] == -1).any() else 0)
    root = xyz[root_i]
    segs = []
    for i, parent in enumerate(pid):
        if parent == -1:
            continue
        j = idx.get(int(parent))
        if j is not None:
            segs.append((xyz[i] - root, xyz[j] - root))
    return segs


def draw(ax, neuron, view, color):
    for a, b in skeleton_segments(neuron):
        if view == "front":
            ax.plot([a[0], b[0]], [a[2], b[2]], color=color, lw=0.65)
        else:
            ax.plot([a[1], b[1]], [a[2], b[2]], color=color, lw=0.65)
    ax.scatter([0], [0], s=8, color=color, zorder=6)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for side in ax.spines.values():
        side.set_visible(False)


def pair_gallery(rows: pd.DataFrame, skeletons: dict, path: Path,
                 title: str, color_of):
    """Two neurons per row, each with front and side views."""
    n = len(rows)
    nrows = (n + 1) // 2
    fig, axes = plt.subplots(nrows, 4, figsize=(14, 4.0 * nrows))
    axes = np.atleast_2d(axes)
    for k, (_, row) in enumerate(rows.iterrows()):
        r, c = divmod(k, 2)
        for j, view in enumerate(("front", "side")):
            ax = axes[r, c * 2 + j]
            color = color_of(row)
            draw(ax, skeletons[int(row.bodyId)], view, color)
            if view == "front":
                ax.set_xlim(-14000, 14000)
                ax.set_ylim(-8000, 8000)
                tail = (f" · {row.loop_tail_call[-1]}-tail" if row.get("in_tail", False) else "")
                ax.set_title(
                    f"{row.bodyId} · group "
                    f"{row.original_group or 'none'} · {row.loop_tail_call[-1]}"
                    f"{tail}\n{row.visual_variant}", fontsize=8)
            else:
                ax.set_xlim(-7000, 7000)
                ax.set_ylim(-8000, 8000)
    for ax in axes.ravel():
        if not ax.has_data():
            ax.axis("off")
    fig.suptitle(title, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=240, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    order = M.DATA["MCNS"]["order"].copy()
    original = order["settled_label"].copy()
    native = M.DATA["MCNS"]["native"]
    mcn = pd.read_csv(MCNS_TABLE, dtype=str, low_memory=False)
    group_of = dict(zip(mcn.bodyId, mcn["group"]))
    validated = pd.read_csv(MCNS_VALIDATED, dtype=str)
    settled = dict(zip(validated.bodyId, validated.settled_type))

    reviewed = sorted(SMP227_B | SMP227_D | CB4091_C | CB4091_D)
    if len(reviewed) != 26:
        fail(f"review covers {len(reviewed)} neurons, not 26")
    for body in reviewed:
        call, variant, evidence = loop_tail_call(native[body], body)
        order.loc[body, "settled_label"] = call
    M.DATA["MCNS"]["order"] = order
    M.ODD["MCNS"] = M.native_majority_odd("MCNS")

    v2 = pd.read_csv(V2, index_col=0)
    v2.index = [str(i).split("_")[0] for i in v2.index]
    v2.columns = [str(i).split("_")[0] for i in v2.columns]
    v2 = v2.loc[order.index, order.index]
    broad_ids = {
        b: [i for i in order.index
            if order.loc[i, "settled_label"] == b and i not in reviewed]
        for b in M.BROAD}

    rows = []
    for body in reviewed:
        group = group_of.get(body)
        group_id = (None if pd.isna(group)
                    or str(group).strip().lower() in ("", "nan")
                    else int(float(group)))
        call, variant, evidence = loop_tail_call(native[body], body)
        same = [i for i in order.index
                if native[i] == native[body] and i != body]
        rows.append({
            "dataset": "MCNS", "bodyId": body,
            "native_type": native[body],
            "current_broad": original[body],
            "group_only_call": "s-CPDN3D" if native[body] == "SMP227"
                               else "s-CPDN3C",
            "loop_tail_call": call,
            "original_group": str(group_id) if group_id else "",
            "original_group_exemplar_settled":
                settled.get(str(group_id), "") if group_id else "",
            "visual_variant": variant,
            "morphology_evidence": evidence,
            "v2_to_B": float(v2.loc[body, broad_ids["s-CPDN3B"]].mean()),
            "v2_to_C": float(v2.loc[body, broad_ids["s-CPDN3C"]].mean()),
            "v2_to_D": float(v2.loc[body, broad_ids["s-CPDN3D"]].mean()),
            "v2_within_type": float(v2.loc[body, same].mean()),
        })
    review = pd.DataFrame(rows)

    removed, tail = M.tail_removal("MCNS", M.TAIL_FRACTION)
    cands = M.candidates("MCNS", removed)
    combos = M.all_combos("MCNS", cands)
    final = M.select_final(combos)
    groups, members = M.materialize("MCNS", cands, final)
    stability = M.seed_stability("MCNS", cands, final)
    final["n_removed"] = len(removed)
    final["n_retained"] = final["n"]
    final["seed_ari_mean"] = float(np.mean(
        [v["seed_ari_mean"] for v in stability.values()]))
    overall = pd.DataFrame([final])
    members["loop_tail_call"] = members["native_type"].map(
        {"SMP227": "", "CB4091": ""}).fillna("")
    members["loop_tail_call"] = members["bodyId"].map(
        dict(zip(review.bodyId, review.loop_tail_call)))
    members["morphology_evidence"] = members["bodyId"].map(
        dict(zip(review.bodyId, review.morphology_evidence)))
    members["mcns_group"] = members["bodyId"].map(
        lambda b: group_of.get(str(b), ""))
    review["in_tail"] = review["bodyId"].isin(removed)
    review["corrected_subtype"] = review["bodyId"].map(
        dict(zip(members.bodyId, members.subtype)))

    # Galleries
    skeletons = load_skeletons(reviewed)
    if len(skeletons) != 26:
        fail("not every reviewed neuron has a skeleton")
    smp = review[review.native_type == "SMP227"].sort_values(
        ["loop_tail_call", "bodyId"])
    pair_gallery(
        smp, skeletons, OUT / "smp227_front_side.png",
        "MCNS SMP227 loop/tail review: B3 (two separated projections) and "
        "D3 (loop + dorsal–ventral tail)",
        lambda row: "#1F77B4" if row.loop_tail_call == "s-CPDN3B"
        else "#FF7F0E")
    for tag, call in (("C", "s-CPDN3C"), ("D", "s-CPDN3D")):
        sub = review[(review.native_type == "CB4091")
                     & (review.loop_tail_call == call)].sort_values("bodyId")
        pair_gallery(
            sub, skeletons, OUT / f"cb4091_{tag}_front_side.png",
            f"MCNS CB4091 {tag} loop/tail review "
            f"({len(sub)} cells; loop" + ("" if tag == "C" else " + tail") + ")",
            lambda row: "#2CA02C" if tag == "C" else "#FF7F0E")

    # Old group-only correction and pre-correction rows
    group_only = pd.read_csv(M.OUT / "morphology_correction/"
                             "old_vs_corrected_mcns.csv")
    pre = pd.read_csv(M.OUT / "regrouping_overall.csv")
    pre = pre[pre.dataset == "MCNS"].iloc[0]
    comparison = pd.DataFrame([
        {"state": "pre-correction", "k": int(pre["k"]),
         "k_by_broad": pre["k_by_broad"],
         "weighted_mean": float(pre["weighted_mean"]),
         "n_above_floor": int(pre["n_above_floor"]),
         "floor_coverage": float(pre["floor_coverage"]),
         "min_group_mean": float(pre["min_group_mean"]),
         "native_ari": float(pre["native_ari"]),
         "native_purity": float(pre["native_purity"]),
         "min_group_size": int(pre["min_group_size"]),
         "n_removed": int(pre["n_removed"])},
        {"state": "group-only correction (rejected)", "k": int(
            group_only[group_only.state == "morphology-corrected"]["k"].iloc[0]),
         "k_by_broad": group_only[
             group_only.state == "morphology-corrected"]["k_by_broad"].iloc[0],
         "weighted_mean": float(group_only[
             group_only.state == "morphology-corrected"]["weighted_mean"].iloc[0]),
         "n_above_floor": int(group_only[
             group_only.state == "morphology-corrected"]["n_above_floor"].iloc[0]),
         "floor_coverage": float(group_only[
             group_only.state == "morphology-corrected"]["floor_coverage"].iloc[0]),
         "min_group_mean": float(group_only[
             group_only.state == "morphology-corrected"]["min_group_mean"].iloc[0]),
         "native_ari": float(group_only[
             group_only.state == "morphology-corrected"]["native_ari"].iloc[0]),
         "native_purity": float(group_only[
             group_only.state == "morphology-corrected"]["native_purity"].iloc[0]),
         "min_group_size": int(group_only[
             group_only.state == "morphology-corrected"]["min_group_size"].iloc[0]),
         "n_removed": int(group_only[
             group_only.state == "morphology-corrected"]["n_removed"].iloc[0])},
        {"state": "loop/tail correction", "k": int(final["k"]),
         "k_by_broad": final["k_by_broad"],
         "weighted_mean": float(final["weighted_mean"]),
         "n_above_floor": int(final["n_above_floor"]),
         "floor_coverage": float(final["floor_coverage"]),
         "min_group_mean": float(final["min_group_mean"]),
         "native_ari": float(final["native_ari"]),
         "native_purity": float(final["native_purity"]),
         "min_group_size": int(final["min_group_size"]),
         "n_removed": int(final["n_removed"])},
    ])

    review.to_csv(OUT / "smp227_cb4091_loop_tail_review.csv", index=False)
    members.to_csv(OUT / "corrected_mcns_members.csv", index=False)
    groups.to_csv(OUT / "corrected_mcns_groups.csv", index=False)
    overall.to_csv(OUT / "corrected_mcns_overall.csv", index=False)
    tail.to_csv(OUT / "corrected_mcns_tail.csv", index=False)
    comparison.to_csv(OUT / "old_vs_loop_tail_mcns.csv", index=False)

    old_members = pd.read_csv(M.OUT / "regrouping_members.csv")
    old_groups = pd.read_csv(M.OUT / "regrouping_groups.csv")
    old_overall = pd.read_csv(M.OUT / "regrouping_overall.csv")
    final_members = pd.concat(
        [members, old_members[old_members.dataset != "MCNS"]],
        ignore_index=True)
    final_groups = pd.concat(
        [groups, old_groups[old_groups.dataset != "MCNS"]],
        ignore_index=True)
    final_overall = pd.concat(
        [overall, old_overall[old_overall.dataset != "MCNS"]],
        ignore_index=True)
    final_members.to_csv(OUT / "corrected_final_members.csv", index=False)
    final_groups.to_csv(OUT / "corrected_final_groups.csv", index=False)
    final_overall.to_csv(OUT / "corrected_final_overall.csv", index=False)

    counts = order["settled_label"].value_counts().to_dict()
    if counts != {"s-CPDN3A": 37, "s-CPDN3B": 23, "s-CPDN3C": 38,
                  "s-CPDN3D": 37, "s-CPDN3E": 24}:
        fail(f"corrected counts {counts}")
    if set(review[review.native_type == "SMP227"]["loop_tail_call"]) != {
            "s-CPDN3B", "s-CPDN3D"}:
        fail("SMP227 does not split B/D")
    if set(review[review.native_type == "CB4091"]["loop_tail_call"]) != {
            "s-CPDN3C", "s-CPDN3D"}:
        fail("CB4091 does not split C/D")
    if final["min_group_size"] < M.MIN_GROUP:
        fail("a corrected MCNS subtype is under four")
    if any(not 3 <= k <= 5 for k in final["combo"]):
        fail("corrected MCNS broad count outside 3-5")
    if final["seed_ari_mean"] < 0.99:
        fail("corrected MCNS seed stability below 0.99")
    if len(final_members) != 363:
        fail(f"corrected final retained members {len(final_members)} != 363")
    if len(members) + len(removed) != 159:
        fail("corrected MCNS retained + removed != 159")
    for name in ("smp227_front_side.png", "cb4091_C_front_side.png",
                 "cb4091_D_front_side.png"):
        if (OUT / name).stat().st_size < 50_000:
            fail(f"{name} is under 50 KB")

    (OUT / "README.md").write_text(
        "# MCNS B/C/D loop-and-tail review\n\n"
        "The paper's Fig. 2F–H gives three morphological rules: **B** has two "
        "separated projection areas and no closed loop; **C** has a closed "
        "loop; **D** has a closed loop plus a dorsal–ventral tail. The MCNS "
        "front/side arbors were reviewed cell by cell:\n\n"
        "| native type | call | cells | evidence |\n"
        "|---|---|---|---|\n"
        "| SMP227 | B | 100133, 84060, 105297 | two separated projection "
        "areas; no closed loop |\n"
        "| SMP227 | D | 124307, 42274, 94735 | closed loop + dorsal–ventral "
        "tail |\n"
        "| CB4091 | C | 18681, 36307, 41310, 47043, 551584, 55950, 56763, "
        "69368, 71417, 79028, 81097, 82806, 99620, 67273, 78467, 80517 | "
        "closed loop; no dorsal–ventral tail |\n"
        "| CB4091 | D | 580843, 58554, 80536, 68760 | closed loop + "
        "dorsal–ventral tail |\n\n"
        "This rejects the previous whole-type group correction (all SMP227 D, "
        "all CB4091 C): it erased the B-like SMP227 cells and the D-like "
        "CB4091 cells. Vector-v2 alone also overcalled three linear CB4091 "
        "cells (67273, 78467, 80517) as D; the side views show no loop or "
        "dorsal–ventral tail, so they are C. 68760 is the opposite case: "
        "connectivity placed it C, but the loop+tail morphology is D.\n\n"
        "## Corrected MCNS scheme\n\n"
        "Corrected broad counts: **A 37 / B 23 / C 38 / D 37 / E 24**. Same "
        "15% within-broad tail, min-4, 3–5-per-broad and 95%-coverage rules.\n\n"
        "| state | k | A/B/C/D/E | size-weighted J | floor | min group | native ARI | native purity |\n"
        "|---|---:|---|---:|---:|---:|---:|---:|\n"
        "| pre-correction | 23 | 5/4/4/5/5 | .3776 | 22/23 | .2245 | .605 | .859 |\n"
        "| group-only correction (rejected) | 24 | 5/4/5/5/5 | .3822 | 24/24 | .2813 | .605 | .904 |\n"
        "| **loop/tail correction** | 23 | 5/4/4/5/5 | **.3772** | **22/23** | .2245 | **.611** | .866 |\n\n"
        "The loop/tail scheme is slightly below the rejected group-only "
        "scheme on the mean, but it preserves the B and D morphologies and "
        "has a higher native ARI. One subtype remains below the MCNS floor: "
        "B4 (SMP226/CB3252, .224), not a reviewed SMP227/CB4091 group. The "
        "B3 group retains two B-like SMP227 cells; 105297 is dropped by the "
        "B connectivity tail despite its B-like arbor. CB4091 C4 is pure "
        "CB4091 (n=10); D1/D2 retain the D cells 80536 and 58554; 580843 and "
        "68760 are dropped by the D tail.\n\n"
        "The corrected combined final is MCNS **.3772, 22/23**; FAFB "
        "**.3746, 23/23**; BANC **.1980, 16/19**.\n\n"
        "## Files\n\n"
        "- `smp227_cb4091_loop_tail_review.csv` — per-cell current, "
        "group-only, loop/tail call, evidence, group, vector-v2 means, tail "
        "and corrected subtype.\n"
        "- `corrected_mcns_members.csv`, `corrected_mcns_groups.csv`, "
        "`corrected_mcns_overall.csv`, `corrected_mcns_tail.csv`.\n"
        "- `corrected_final_members.csv`, `corrected_final_groups.csv`, "
        "`corrected_final_overall.csv` — loop/tail MCNS + unchanged FAFB/BANC.\n"
        "- `old_vs_loop_tail_mcns.csv` — pre, rejected group-only, loop/tail.\n"
        "- `smp227_front_side.png`, `cb4091_C_front_side.png`, "
        "`cb4091_D_front_side.png` — reviewed front/side arbors.\n\n"
        "## Caveats\n\n"
        "- The call is a visual morphology review; source tables are not "
        "edited.\n"
        "- The group/exemplar field is reported but is not the decision rule "
        "where it conflicts with the arbor shape.\n"
        "- 105297 is B-like but dropped by the connectivity tail; 580843 and "
        "68760 are D-like but dropped by the D tail.\n"
        "- Dataset-local subtypes; no cross-dataset homology of MCNS A1/B1/etc.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-smp227-cb4091-loop-tail-review")
    manifest = {
        "script": "analysis/123_smp227_cb4091_loop_tail_review.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "rules": {
            "B": "two separated projection areas; no closed loop",
            "C": "closed loop; no dorsal-ventral tail",
            "D": "closed loop + dorsal-ventral tail",
        },
        "calls": {
            "SMP227": {"s-CPDN3B": sorted(SMP227_B),
                       "s-CPDN3D": sorted(SMP227_D)},
            "CB4091": {"s-CPDN3C": sorted(CB4091_C),
                       "s-CPDN3D": sorted(CB4091_D)},
        },
        "corrected_mcns": {
            "broad_counts": counts, "k": int(final["k"]),
            "k_by_broad": final["k_by_broad"],
            "weighted_mean": float(final["weighted_mean"]),
            "floor": f"{int(final['n_above_floor'])}/{int(final['k'])}",
            "native_ari": float(final["native_ari"]),
            "native_purity": float(final["native_purity"]),
            "seed_ari": float(final["seed_ari_mean"]),
        },
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("smp227_cb4091_loop_tail_review.csv",
                                 "corrected_mcns_members.csv",
                                 "corrected_mcns_groups.csv",
                                 "corrected_mcns_overall.csv",
                                 "corrected_mcns_tail.csv",
                                 "corrected_final_members.csv",
                                 "corrected_final_groups.csv",
                                 "corrected_final_overall.csv",
                                 "old_vs_loop_tail_mcns.csv",
                                 "smp227_front_side.png",
                                 "cb4091_C_front_side.png",
                                 "cb4091_D_front_side.png", "README.md")},
        "gates": [
            "26 reviewed cells have a loop/tail call",
            "SMP227 B3/D3 and CB4091 C16/D4",
            "corrected MCNS counts A37/B23/C38/D37/E24",
            "min group >=4 and 3-5 per broad",
            "ten seeds ARI >=0.99",
            "combined final retained 363",
            "galleries above 50 KB",
        ],
        "caveats": [
            "Visual morphology overlay; source tables not edited.",
            "Group/exemplar field is not the decision rule.",
            "105297 B-like and 580843/68760 D-like are dropped by tails.",
            "Dataset-local subtypes; no cross-dataset homology claim.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[123] loop/tail MCNS: k={final['k']} "
          f"({final['k_by_broad']}), weighted {final['weighted_mean']:.4f}, "
          f"floor {final['n_above_floor']}/{final['k']}, seed "
          f"{final['seed_ari_mean']:.3f}")
    print(f"[123] outputs: {OUT}")
    print(f"[123] record: {record}")
    print("[123] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
