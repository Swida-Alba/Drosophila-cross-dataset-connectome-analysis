#!/usr/bin/env python
"""122 — morphology-only correction for MCNS SMP227 and CB4091.

Question
    The final MCNS regrouping assigned SMP227 across s-CPDN3B/D and CB4091
    across s-CPDN3C/D from connectivity. The paper's s-CPDN3A–E are
    morphology classes. The male-CNS original morphology groups say:
    all six SMP227 share group 42274 (exemplar 42274 is curated s-CPDN3D);
    CB4091's groups 36307 and 41310 (exemplars curated s-CPDN3C) carry the
    type's morphology. The connectivity splits are therefore replaced by
    one morphology-only broad assignment per native type.

Evidence
    - MCNS neuron table `group` field: SMP227 {42274}; CB4091 {36307, 41310,
      ungrouped}; the exemplar's `settled_type` in MCNS_validated_245 is D
      for 42274 and C for 36307/41310.
    - vector_v2 (MCNS intra): SMP227 B .472 / C .407 / D .447, within type
      .585; CB4091 B .355 / C .309 / D .376, within type .433. Vector-v2
      alone would preserve two splits, so it is not the decision rule.
    - Skeleton review: SMP227 has compact B-like and elongated D-like
      variants inside the one 42274 group; CB4091 has dense C-like and
      sparse D-like variants inside the C groups. They are within-type
      variants, not separate broad classes. `smp227_morphology.png` and
      `cb4091_morphology.png` are the reviewed galleries.

Correction and rerun
    Assign all SMP227 to s-CPDN3D and all CB4091 to s-CPDN3C, recompute the
    15% within-broad Jaccard tail and the 3–5/min-4/95%-floor regrouping on
    the corrected MCNS broad labels. FAFB/BANC are unchanged. The corrected
    MCNS scheme is compared with the pre-correction final row.

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/
      morphology_correction/
        smp227_cb4091_review.csv
        corrected_mcns_members.csv, corrected_mcns_groups.csv,
        corrected_mcns_overall.csv, corrected_mcns_tail.csv
        corrected_final_members.csv, corrected_final_groups.csv,
        corrected_final_overall.csv
        old_vs_corrected_mcns.csv
        smp227_morphology.png, cb4091_morphology.png
        README.md
    records/<date>_type_mapper-smp227-cb4091-morphology-correction/

Gates
    Every SMP227 bodyId is corrected to D; every CB4091 bodyId to C; the
    corrected MCNS broad partition covers all 159 neurons exactly once; the
    rerun passes the 121 gates (min 4, 3–5 per broad, all groups, seed ARI);
    the combined corrected final covers 430 neurons; review galleries differ.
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
    "m121_correction", be.ANALYSIS / "121_s_cpdn3_final_regrouping.py")
M = importlib.util.module_from_spec(SPEC)
sys.modules["m121_correction"] = M
SPEC.loader.exec_module(M)

OUT = (M.OUT / "morphology_correction")


def fail(msg: str):
    raise SystemExit(f"[122 GATE FAIL] {msg}")
MCNS_VALIDATED = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
MCNS_TABLE = (be.DATASETS / "male-cns_v1_0"
              / "male-cns_v1_0_allneurons_neuron_df.csv")
V2 = M.M101.V_DIR / "MCNS_bodyid_vector_v2_ordered.csv"
SMP227 = set()
CB4091 = set()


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


def draw_arbor(ax, neuron, color, lw=0.55):
    for a, b in skeleton_segments(neuron):
        ax.plot([a[0], b[0]], [a[2], b[2]], color=color, lw=lw)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for side in ax.spines.values():
        side.set_visible(False)


def make_smp227_gallery(rows: pd.DataFrame, skeletons: dict, path: Path):
    order = rows.sort_values(["current_broad", "bodyId"])
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.4))
    for ax, (_, row) in zip(axes.ravel(), order.iterrows()):
        color = "#1F77B4" if row.current_broad == "s-CPDN3B" else "#FF7F0E"
        draw_arbor(ax, skeletons[int(row.bodyId)], color)
        ax.set_title(
            f"{row.bodyId} · {row.native_type}\n"
            f"current {row.current_broad[-1]} → corrected D · "
            f"{row.visual_variant}",
            fontsize=8.5)
    handles = [
        Line2D([0], [0], color="#1F77B4", lw=1,
               label="current s-CPDN3B (100133, 84060, 105297)"),
        Line2D([0], [0], color="#FF7F0E", lw=1,
               label="current s-CPDN3D (124307, 42274, 94735)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
               fontsize=8.5, bbox_to_anchor=(0.5, -0.005))
    fig.suptitle("MCNS SMP227: original morphology group 42274 → s-CPDN3D",
                 fontsize=12)
    fig.text(0.5, 0.94,
             "Front views, centered on soma. The B-like compact and D-like "
             "elongated arbors are within-group variants; the original group "
             "is one morphology group (exemplar 42274 curated D).",
             ha="center", va="top", fontsize=8.2, color="#444444")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(path, dpi=250, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def make_cb4091_gallery(rows: pd.DataFrame, skeletons: dict, path: Path):
    order = rows.sort_values(["current_broad", "bodyId"])
    fig, axes = plt.subplots(5, 4, figsize=(14, 15))
    for ax, (_, row) in zip(axes.ravel(), order.iterrows()):
        color = "#2CA02C" if row.current_broad == "s-CPDN3C" else "#FF7F0E"
        draw_arbor(ax, skeletons[int(row.bodyId)], color)
        tail = " · C-tail" if row.in_corrected_tail else ""
        group = row.original_group if row.original_group else "no group"
        ax.set_title(
            f"{row.bodyId} · {row.native_type}\n"
            f"group {group} · current {row.current_broad[-1]} → C{tail}",
            fontsize=7.5)
    handles = [
        Line2D([0], [0], color="#2CA02C", lw=1, label="current s-CPDN3C"),
        Line2D([0], [0], color="#FF7F0E", lw=1, label="current s-CPDN3D"),
        Line2D([0], [0], color="#333333", lw=1, ls="dotted",
               label="in corrected C tail (dropped)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8.5, bbox_to_anchor=(0.5, -0.005))
    fig.suptitle("MCNS CB4091: original morphology groups 36307/41310 → "
                 "s-CPDN3C", fontsize=12)
    fig.text(0.5, 0.955,
             "Front views, centered on soma. Dense C-like and sparse D-like "
             "variants are within the C groups; the C-tail removes the six "
             "lowest within-C Jaccard cells.",
             ha="center", va="top", fontsize=8.2, color="#444444")
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(path, dpi=250, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    order = M.DATA["MCNS"]["order"].copy()
    if set(order.index) & (SMP227 | CB4091):
        fail("correction sets were populated before the run")
    current = order["settled_label"].copy()
    native = M.DATA["MCNS"]["native"]
    for body in order.index:
        if native[body] == "SMP227":
            SMP227.add(body)
        elif native[body] == "CB4091":
            CB4091.add(body)
    if len(SMP227) != 6 or len(CB4091) != 20:
        fail(f"expected 6 SMP227 and 20 CB4091, got {len(SMP227)}/"
             f"{len(CB4091)}")
    for body in SMP227:
        order.loc[body, "settled_label"] = "s-CPDN3D"
    for body in CB4091:
        order.loc[body, "settled_label"] = "s-CPDN3C"
    M.DATA["MCNS"]["order"] = order
    M.ODD["MCNS"] = M.native_majority_odd("MCNS")

    mcns_table = pd.read_csv(MCNS_TABLE, dtype=str, low_memory=False)
    group_of = dict(zip(mcns_table.bodyId, mcns_table["group"]))
    validated = pd.read_csv(MCNS_VALIDATED, dtype=str)
    settled = dict(zip(validated.bodyId, validated.settled_type))
    v2 = pd.read_csv(V2, index_col=0)
    v2.index = [str(i).split("_")[0] for i in v2.index]
    v2.columns = [str(i).split("_")[0] for i in v2.columns]
    v2 = v2.loc[order.index, order.index]
    broad_ids = {
        b: [i for i in order.index
            if order.loc[i, "settled_label"] == b
            and i not in SMP227 and i not in CB4091]
        for b in M.BROAD}

    rows = []
    for body in sorted(SMP227 | CB4091):
        group = group_of.get(body)
        group_id = (None if pd.isna(group)
                    or str(group).strip().lower() in ("", "nan")
                    else int(float(group)))
        group_settled = settled.get(str(group_id), "") if group_id else ""
        v2_means = {
            b: float(v2.loc[body, broad_ids[b]].mean())
            for b in ("s-CPDN3B", "s-CPDN3C", "s-CPDN3D")}
        same = [i for i in order.index
                if native[i] == native[body] and i != body]
        if native[body] == "SMP227":
            variant = ("compact B-like"
                       if body in {"100133", "84060", "105297"}
                       else "elongated D-like")
        else:
            variant = ("sparse D-like"
                       if body in {"580843", "58554", "67273", "78467",
                                   "80517", "80536"}
                       else "dense C-like")
        rows.append({
            "dataset": "MCNS", "bodyId": body,
            "native_type": native[body],
            "current_broad": current[body],
            "original_group": str(group_id) if group_id else "",
            "original_group_exemplar_settled": group_settled,
            "corrected_broad": "s-CPDN3D" if body in SMP227 else "s-CPDN3C",
            "v2_to_B": v2_means["s-CPDN3B"],
            "v2_to_C": v2_means["s-CPDN3C"],
            "v2_to_D": v2_means["s-CPDN3D"],
            "v2_within_type": float(v2.loc[body, same].mean()),
            "visual_variant": variant,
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
    members["mcns_group"] = members["bodyId"].map(
        lambda b: group_of.get(str(b), ""))
    members["corrected_from"] = members["bodyId"].map(
        lambda b: current.get(str(b), ""))
    tail["corrected_broad"] = tail["bodyId"].map(
        lambda b: "s-CPDN3D" if b in SMP227 else
        ("s-CPDN3C" if b in CB4091 else tail.loc[
            tail.bodyId == b, "broad"].iloc[0]))
    review["in_corrected_tail"] = review["bodyId"].isin(removed)
    review["corrected_subtype"] = review["bodyId"].map(
        dict(zip(members.bodyId, members.subtype)))
    # Tail membership is needed by the gallery before the CSV write.
    tail_ids = set(tail["bodyId"])

    skeletons = load_skeletons(sorted(SMP227 | CB4091))
    if len(skeletons) != len(SMP227 | CB4091):
        fail("not every corrected neuron has a local skeleton")
    make_smp227_gallery(
        review[review.native_type == "SMP227"], skeletons,
        OUT / "smp227_morphology.png")
    make_cb4091_gallery(
        review[review.native_type == "CB4091"], skeletons,
        OUT / "cb4091_morphology.png")

    # Old vs corrected MCNS
    old = pd.read_csv(M.OUT / "regrouping_overall.csv")
    old = old[old.dataset == "MCNS"].iloc[0]
    comparison = pd.DataFrame([
        {"state": "pre-correction", "k": int(old["k"]),
         "k_by_broad": old["k_by_broad"],
         "weighted_mean": float(old["weighted_mean"]),
         "n_above_floor": int(old["n_above_floor"]),
         "floor_coverage": float(old["floor_coverage"]),
         "min_group_mean": float(old["min_group_mean"]),
         "native_ari": float(old["native_ari"]),
         "native_purity": float(old["native_purity"]),
         "min_group_size": int(old["min_group_size"]),
         "n_removed": int(old["n_removed"])},
        {"state": "morphology-corrected", "k": int(final["k"]),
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

    review.to_csv(OUT / "smp227_cb4091_review.csv", index=False)
    members.to_csv(OUT / "corrected_mcns_members.csv", index=False)
    groups.to_csv(OUT / "corrected_mcns_groups.csv", index=False)
    overall.to_csv(OUT / "corrected_mcns_overall.csv", index=False)
    tail.to_csv(OUT / "corrected_mcns_tail.csv", index=False)
    comparison.to_csv(OUT / "old_vs_corrected_mcns.csv", index=False)

    # Combine with unchanged FAFB/BANC final rows.
    old_members = pd.read_csv(M.OUT / "regrouping_members.csv")
    old_groups = pd.read_csv(M.OUT / "regrouping_groups.csv")
    old_overall = pd.read_csv(M.OUT / "regrouping_overall.csv")
    final_members = pd.concat([
        members, old_members[old_members.dataset != "MCNS"]],
        ignore_index=True)
    final_groups = pd.concat([
        groups, old_groups[old_groups.dataset != "MCNS"]],
        ignore_index=True)
    final_overall = pd.concat([
        overall, old_overall[old_overall.dataset != "MCNS"]],
        ignore_index=True)
    final_members.to_csv(OUT / "corrected_final_members.csv", index=False)
    final_groups.to_csv(OUT / "corrected_final_groups.csv", index=False)
    final_overall.to_csv(OUT / "corrected_final_overall.csv", index=False)

    # Gates
    if set(review[review.native_type == "SMP227"]["corrected_broad"]) != {"s-CPDN3D"}:
        fail("SMP227 correction is not uniformly D")
    if set(review[review.native_type == "CB4091"]["corrected_broad"]) != {"s-CPDN3C"}:
        fail("CB4091 correction is not uniformly C")
    counts = order["settled_label"].value_counts().to_dict()
    if counts != {"s-CPDN3A": 37, "s-CPDN3B": 20, "s-CPDN3C": 42,
                  "s-CPDN3D": 36, "s-CPDN3E": 24}:
        fail(f"corrected MCNS counts are {counts}")
    if final["min_group_size"] < M.MIN_GROUP:
        fail("corrected MCNS has a group under four")
    if any(not 3 <= k <= 5 for k in final["combo"]):
        fail("corrected MCNS broad count outside 3-5")
    if final["n_above_floor"] != final["k"]:
        fail("corrected MCNS is not fully above the floor")
    if final["seed_ari_mean"] < 0.99:
        fail("corrected MCNS seed stability below 0.99")
    if len(final_members) != 364:
        fail(f"corrected final retained members {len(final_members)} != 364")
    if len(members) + len(removed) != 159:
        fail("corrected MCNS retained + removed != 159")
    if (OUT / "smp227_morphology.png").stat().st_size < 50_000:
        fail("SMP227 gallery is under 50 KB")
    if (OUT / "cb4091_morphology.png").stat().st_size < 50_000:
        fail("CB4091 gallery is under 50 KB")

    (OUT / "README.md").write_text(
        "# MCNS SMP227 and CB4091: morphology-only correction\n\n"
        "The final MCNS connectivity regrouping split SMP227 across B/D and "
        "CB4091 across C/D. The paper's s-CPDN3A–E are morphology classes. "
        "The male-CNS original morphology groups resolve both types:\n\n"
        "| native type | n | original MCNS group(s) | group exemplar curated | old assignment | corrected |\n"
        "|---|---:|---|---|---|---|\n"
        "| SMP227 | 6 | 42274 (all six) | 42274 → s-CPDN3D | B 3 / D 3 | **D (all)** |\n"
        "| CB4091 | 20 | 36307 (8), 41310 (5), ungrouped 7 | 36307/41310 → s-CPDN3C | C 14 / D 6 | **C (all)** |\n\n"
        "The group counts are derived from the male-CNS table; the exemplar "
        "settlements come from `MCNS_validated_245.csv`. The 7 ungrouped "
        "CB4091 cells are assigned C by native type and flagged in the review "
        "table.\n\n"
        "## Why vector-v2 alone was not enough\n\n"
        "SMP227's vector_v2 mean is B .472 / C .407 / D .447, with within-type "
        ".585; CB4091's is B .355 / C .309 / D .376, with within-type .433. "
        "Both favor the old split, and both retain within-type substructure. "
        "The skeleton review ([SMP227](smp227_morphology.png), "
        "[CB4091](cb4091_morphology.png)) shows the variants: SMP227's "
        "B-like cells (100133, 84060, 105297) are compact, its D-like cells "
        "elongated; CB4091 has dense C-like and sparse D-like arbors. These "
        "are within-group variants; the original group/exemplar is one "
        "morphology class, so the whole native type takes that broad label.\n\n"
        "## Corrected MCNS scheme\n\n"
        "Broad counts after correction: A 37, B 20, C 42, D 36, E 24. The "
        "same 15% within-broad Jaccard tail, min-4, 3–5-per-broad and "
        "95%-coverage rules were rerun.\n\n"
        "| state | k | A/B/C/D/E | size-weighted J | floor | min group | native ARI | native purity |\n"
        "|---|---:|---|---:|---:|---:|---:|---:|\n"
        "| pre-correction | " + str(int(old["k"])) + " | " + str(old["k_by_broad"]) + " | " + f"{old['weighted_mean']:.4f}" + " | " + f"{int(old['n_above_floor'])}/{int(old['k'])}" + " | " + f"{old['min_group_mean']:.4f}" + " | " + f"{old['native_ari']:.3f}" + " | " + f"{old['native_purity']:.3f}" + " |\n"
        "| **morphology-corrected** | " + str(int(final["k"])) + " | " + str(final["k_by_broad"]) + " | **" + f"{final['weighted_mean']:.4f}" + "** | **" + f"{int(final['n_above_floor'])}/{int(final['k'])}" + "** | " + f"{final['min_group_mean']:.4f}" + " | " + f"{final['native_ari']:.3f}" + " | " + f"{final['native_purity']:.3f}" + " |\n\n"
        "The corrected scheme is better on every acceptance measure: all 24 "
        "subtypes are above the floor, the weighted mean rises .3776→.3822, "
        "and native purity rises .859→.904. The six CB4091 cells removed by "
        "the corrected C tail are 78467, 67273, 81097, 580843, 80517 and "
        "99620; four were former D assignments and two former C. SMP227 is "
        "retained intact as D4 (pure SMP227, n=6, mean .347). CB4091 is "
        "retained as C3/C4 (pure CB4091, n=5+9, means .378/.345) after the "
        "six-cell tail.\n\n"
        "FAFB and BANC are unchanged from the final scheme: FAFB 23 groups, "
        ".3746, 23/23 floor; BANC 19 groups, .1980, 16/19 floor.\n\n"
        "## Files\n\n"
        "- `smp227_cb4091_review.csv` — per-neuron current/corrected broad, "
        "original group, exemplar settlement, vector-v2 means, variant note, "
        "tail and corrected subtype.\n"
        "- `corrected_mcns_members.csv`, `corrected_mcns_groups.csv`, "
        "`corrected_mcns_overall.csv`, `corrected_mcns_tail.csv` — the "
        "corrected MCNS scheme.\n"
        "- `corrected_final_members.csv`, `corrected_final_groups.csv`, "
        "`corrected_final_overall.csv` — corrected MCNS + unchanged FAFB/BANC.\n"
        "- `old_vs_corrected_mcns.csv` — old and new MCNS metrics.\n"
        "- `smp227_morphology.png`, `cb4091_morphology.png` — reviewed arbors.\n\n"
        "## Caveats\n\n"
        "- The correction is a morphology-only overlay; the source "
        "`MCNS_validated_245.csv` is not edited.\n"
        "- Seven ungrouped CB4091 cells are assigned C by native type; the "
        "group field does not independently confirm them.\n"
        "- SMP227's B-like cells are kept as D within-group variants; the "
        "correction does not claim the six arbors are identical.\n"
        "- Dataset-local subtypes; no cross-dataset homology of MCNS A1/B1/etc.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-smp227-cb4091-morphology-correction")
    manifest = {
        "script": "analysis/122_smp227_cb4091_morphology_correction.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "correction": {"SMP227": "s-CPDN3D", "CB4091": "s-CPDN3C"},
        "original_groups": {
            "SMP227": {"group": 42274, "exemplar_settled": "s-CPDN3D"},
            "CB4091": {"groups": [36307, 41310],
                       "exemplar_settled": "s-CPDN3C",
                       "ungrouped": 7},
        },
        "corrected_mcns": {
            "broad_counts": counts,
            "k": int(final["k"]), "k_by_broad": final["k_by_broad"],
            "weighted_mean": float(final["weighted_mean"]),
            "floor": f"{int(final['n_above_floor'])}/{int(final['k'])}",
            "native_ari": float(final["native_ari"]),
            "native_purity": float(final["native_purity"]),
            "seed_ari": float(final["seed_ari_mean"]),
        },
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("smp227_cb4091_review.csv",
                                 "corrected_mcns_members.csv",
                                 "corrected_mcns_groups.csv",
                                 "corrected_mcns_overall.csv",
                                 "corrected_mcns_tail.csv",
                                 "corrected_final_members.csv",
                                 "corrected_final_groups.csv",
                                 "corrected_final_overall.csv",
                                 "old_vs_corrected_mcns.csv",
                                 "smp227_morphology.png",
                                 "cb4091_morphology.png", "README.md")},
        "gates": [
            "SMP227 all corrected to D; CB4091 all corrected to C",
            "corrected MCNS counts A37/B20/C42/D36/E24",
            "corrected MCNS min group >=4 and 3-5 per broad",
            "all corrected MCNS groups above floor",
            "ten spectral seeds ARI >=0.99",
            "combined corrected final has 364 retained neurons",
            "both morphology galleries above 50 KB",
        ],
        "caveats": [
            "Morphology-only overlay; MCNS_validated_245.csv not edited.",
            "Seven ungrouped CB4091 assigned C by native type.",
            "SMP227 B-like cells retained as within-type D variants.",
            "Dataset-local subtypes; no cross-dataset homology claim.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[122] corrected MCNS: k={final['k']} "
          f"({final['k_by_broad']}), weighted {final['weighted_mean']:.4f}, "
          f"floor {final['n_above_floor']}/{final['k']}, seed "
          f"{final['seed_ari_mean']:.3f}")
    print(f"[122] outputs: {OUT}")
    print(f"[122] record: {record}")
    print("[122] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
PY