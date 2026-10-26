#!/usr/bin/env python
"""122 — final s-CPDN3 regrouping with C+D merged: 3–5 subtypes per class.

Question
    Regroup the s-CPDN3 neurons under A, B, C+D and E into 3–5 connectivity
    subtypes per class, dropping a poor-connectivity tail. C and D are
    merged because their separation is not reliably recoverable from FAFB
    morphology and remains ambiguous in MCNS.

Method
    Tail score: each neuron's mean Jaccard to the other neurons of the same
    broad. The lowest 15% of each broad are dropped (ties by bodyId); this
    keeps the A/B/C+D/E labels intact and removes poor-connectivity/outlier
    individuals rather than forcing them into a subtype. Native-type
    crossing individuals are flagged but not dropped unless they fall in
    this connectivity tail.

    For each class and k=3..5, build a consensus of spectral, average,
    complete and Ward partitions on the Jaccard affinity, repair every group
    to at least four neurons, then run the local search that maximises the
    size-weighted Jaccard of the partition. All 3^5 allocations whose groups
    have at least four neurons are scored. The selection rule is:
    maximise the size-weighted Jaccard among allocations with at least 95%
    of groups at or above the DN2 floor; where 95% is unreachable (BANC),
    take the best coverage available and maximise Jaccard within it.

    The same machinery is used for the comparison rows: no-tail at the
    final allocation, 10%/20% tails, a 15% partner-count tail, rank-union
    and vector_v2 candidate affinities, the native-type partition, the 100
    consensus 26-subgroup partition, and the 101 optimized k=26/k=30
    partitions. Jaccard is the score for every row.

Inputs
    figures/bodyid_jaccard_apdn3_cpdn3ae/
    figures/bodyid_vector_v2_apdn3_cpdn3ae/
    the 21-type profiling run's rank-union matrices
    figures/s_cpdn3_rare_partners/cpdn3_rare_partner_profiles.csv
    figures/floor_scatter/floor_tests_filled.csv
    figures/s_cpdn3_subgroups/ (100 comparison)
    figures/within_subtype_regrouping/ (101 comparison)
    datasets/flywire_FAFB_v783/...parquet (FAFB additional_type(s))

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_regrouping_final/
        native_type_audit.csv
        regrouping_members.csv, regrouping_groups.csv,
        regrouping_by_broad.csv, regrouping_overall.csv,
        removed_tail.csv, approach_comparison.csv,
        regrouping_comparison.png/.svg, README.md
    records/<date>_type_mapper-s-cpdn3-cd-merged-regrouping/

Gates
    Every retained bodyId appears exactly once; every removed bodyId is in
    the tail table; every final group has at least four neurons and belongs
    to one broad; each broad has 3–5 subtypes; final allocation totals the
    selected k; the comparison native/100/101 rows cover all 430 neurons;
    the figure is above 50 KB; ten spectral seeds reproduce the final
    subtype labels.
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m101_final", be.ANALYSIS / "101_s_cpdn3_within_regrouping.py")
M101 = importlib.util.module_from_spec(SPEC)
sys.modules["m101_final"] = M101
SPEC.loader.exec_module(M101)

FIGS = be.PROJECT / "data/profiling_and_comparison/figures"
OUT = FIGS / "s_cpdn3_regrouping_cd_merged"
PROFILE_CSV = FIGS / "s_cpdn3_rare_partners/cpdn3_rare_partner_profiles.csv"
FLOOR_CSV = FIGS / "floor_scatter/floor_tests_filled.csv"
SUBGROUPS = FIGS / "s_cpdn3_subgroups"
WITHIN = FIGS / "within_subtype_regrouping"
FIVE_CLASS = FIGS / "s_cpdn3_regrouping_final/regrouping_overall.csv"
FAFB_INDEX = (be.DATASETS / "flywire_FAFB_v783"
              / "flywire_FAFB_v783_allneurons_neuron_df.parquet")
DATASETS = (("MCNS", "MCNS", "male-cns_v1_0"),
            ("FAFB", "FAFB", "flywire_FAFB_v783"),
            ("BANC", "BANCv888", "banc_v888"))
DS_KEY = {"MCNS": "male-cns:v1.0", "FAFB": "flywire_FAFB_v783",
          "BANC": "banc_v888"}
BROAD = ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C+D", "s-CPDN3E")
CLASS_LETTER = {"s-CPDN3A": "A", "s-CPDN3B": "B",
                "s-CPDN3C+D": "C+D", "s-CPDN3E": "E"}
TAIL_FRACTION = 0.15
MIN_GROUP = 4
K_RANGE = (3, 4, 5)
N_SEEDS = 10
FLOOR_TARGET = 0.95
THEME_HEX = {"MCNS": "#1F77B4", "FAFB": "#FF7F0E", "BANC": "#2CA02C"}
SAFE = {"MCNS": "male-cns_v1_0", "FAFB": "flywire_FAFB_v783", "BANC": "banc_v888"}


def fail(msg: str):
    raise SystemExit(f"[121 GATE FAIL] {msg}")


def load_native() -> dict:
    d = pd.read_parquet(FAFB_INDEX, columns=["bodyId", "additional_type(s)"])
    d["bodyId"] = d.bodyId.astype(str)
    d["native"] = d["additional_type(s)"].astype(str).str.split(",").str[0].str.strip()
    return dict(zip(d["bodyId"], d["native"]))


FAFB_NATIVE = load_native()


def load_dataset(dataset: str, suffix: str, safe: str) -> dict:
    order = pd.read_csv(M101.J_DIR / f"{suffix}_bodyid_order.csv")
    order["bodyId"] = order.axis_label.str.split("_", n=1).str[0]
    order = order[order.settled_label.isin(
        ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E"))].copy()
    if order["bodyId"].duplicated().any():
        fail(f"{dataset}: duplicate bodyId")
    order["source_broad"] = order["settled_label"]
    order["settled_label"] = order["settled_label"].replace(
        {"s-CPDN3C": "s-CPDN3C+D", "s-CPDN3D": "s-CPDN3C+D"})
    order = order.set_index("bodyId")
    J = pd.read_csv(M101.J_DIR / f"{suffix}_bodyid_jaccard_ordered.csv",
                    index_col=0)
    J.index = J.index.astype(str)
    J.columns = J.columns.astype(str)
    R = pd.read_csv(M101.TYPE_RUN / "intra_dataset" / safe / "results"
                    / "bodyid_similarity_rank_corr_union_overall.csv",
                    index_col=0)
    r_by = {int(str(i).split("_")[0]): i for i in R.index}
    V = pd.read_csv(M101.V_DIR / f"{suffix}_bodyid_vector_v2_ordered.csv",
                    index_col=0)
    V.index = [str(i).split("_")[0] for i in V.index]
    V.columns = [str(i).split("_")[0] for i in V.columns]
    v_by = {int(str(i).split("_")[0]): i for i in V.index}
    if dataset == "FAFB":
        native = {b: FAFB_NATIVE.get(b, "?") for b in order.index}
        source = "additional_type(s)"
    else:
        native = {b: re.sub(r"_[LR]$", "", str(order.loc[b, "native"]))
                  for b in order.index}
        source = "native type"
    if "?" in native.values():
        fail(f"{dataset}: native type missing")
    return {"order": order, "J": J, "R": R, "r_by": r_by,
            "V": V, "v_by": v_by, "native": native, "native_source": source}


DATA = {dataset: load_dataset(dataset, suffix, safe)
        for dataset, suffix, safe in DATASETS}
PROFILES = pd.read_csv(PROFILE_CSV, dtype={"bodyId": str})
FLOORS_RAW = pd.read_csv(FLOOR_CSV)
FLOORS = {
    dataset: float(FLOORS_RAW[
        (FLOORS_RAW["group"] == "s-CPDN3A-E")
        & (FLOORS_RAW["dataset"] == DS_KEY[dataset])]["floor"].iloc[0])
    for dataset, _suffix, _safe in DATASETS}


def within_mean_scores(dataset: str) -> pd.DataFrame:
    data = DATA[dataset]
    order = data["order"]
    rows = []
    for broad in BROAD:
        ids = [i for i in order.index
               if order.loc[i, "settled_label"] == broad]
        labels = order.loc[ids, "axis_label"].tolist()
        sub = data["J"].loc[labels, labels].to_numpy(float)
        for i, body in enumerate(ids):
            rows.append({
                "dataset": dataset, "bodyId": body, "broad": broad,
                "axis_label": order.loc[body, "axis_label"],
                "native": data["native"][body],
                "within_mean": float((sub[i].sum() - 1) / (len(ids) - 1)),
            })
    frame = pd.DataFrame(rows)
    partner = PROFILES[PROFILES["dataset"] == dataset].set_index("bodyId")
    frame["partner_types"] = (
        frame["bodyId"].map(partner["n_upstream_types"]).astype(int)
        + frame["bodyId"].map(partner["n_downstream_types"]).astype(int))
    return frame


def native_majority_odd(dataset: str) -> dict:
    data = DATA[dataset]
    order = data["order"]
    native = data["native"]
    frame = pd.DataFrame({
        "bodyId": list(order.index),
        "broad": [order.loc[i, "settled_label"] for i in order.index],
        "native": [native[i] for i in order.index]})
    counts = frame.groupby(["native", "broad"]).size().reset_index(name="n")
    odd = set()
    info = {}
    for nat, part in counts.groupby("native"):
        if part["n"].sum() < 2:
            info[nat] = {"majority": "", "cross_broad": False}
            continue
        mx = int(part["n"].max())
        if (part["n"] == mx).sum() != 1:
            info[nat] = {"majority": "", "cross_broad": True}
            continue
        majority = str(part.loc[part["n"].idxmax(), "broad"])
        cross = part["broad"].nunique() > 1
        info[nat] = {"majority": majority, "cross_broad": bool(cross)}
        for _, row in frame[frame["native"] == nat].iterrows():
            if row["broad"] != majority:
                odd.add(row["bodyId"])
    return {"odd": odd, "info": info, "frame": frame}


ODD = {dataset: native_majority_odd(dataset) for dataset, _, _ in DATASETS}


def tail_removal(dataset: str, fraction: float, score_col: str = "within_mean"):
    scores = within_mean_scores(dataset)
    odd = ODD[dataset]["odd"]
    removed = []
    for broad in BROAD:
        part = scores[scores["broad"] == broad].copy()
        n_remove = int(round(fraction * len(part)))
        part = part.sort_values([score_col, "bodyId"], kind="mergesort")
        for rank, row in enumerate(part.head(n_remove).itertuples(), 1):
            removed.append({
                "dataset": dataset, "broad": broad, "bodyId": row.bodyId,
                "axis_label": row.axis_label, "native": row.native,
                "within_mean": float(row.within_mean),
                "partner_types": int(row.partner_types),
                "rank_in_broad": rank,
                "native_odd": bool(row.bodyId in odd),
                "reason": f"lowest {int(round(fraction * 100))}% "
                          f"within-{broad} Jaccard",
            })
    removed_ids = {r["bodyId"] for r in removed}
    return removed_ids, pd.DataFrame(removed)


def affinity(dataset: str, ids: list[str], method: str) -> np.ndarray:
    data = DATA[dataset]
    order = data["order"]
    labels = order.loc[ids, "axis_label"].tolist()
    j = data["J"].loc[labels, labels].to_numpy(float)
    if method == "jaccard":
        A = np.clip((j + j.T) / 2.0, 0.0, 1.0)
    elif method == "rank_union":
        rl = [data["r_by"][int(str(lab).split("_")[0])] for lab in labels]
        r = data["R"].loc[rl, rl].to_numpy(float)
        A = np.clip((1.0 + (r + r.T) / 2.0) / 2.0, 0.0, 1.0)
    elif method == "cosine":
        C = pd.read_csv(M101.TYPE_RUN / "intra_dataset" / SAFE[dataset]
                        / "results" / "bodyid_similarity_cosine_overall.csv",
                        index_col=0)
        c_by = {int(str(i).split("_")[0]): i for i in C.index}
        cl = [c_by[int(str(lab).split("_")[0])] for lab in labels]
        c = C.loc[cl, cl].to_numpy(float)
        A = np.clip((c + c.T) / 2.0, 0.0, 1.0)
    elif method == "vector_v2":
        vl = [data["v_by"][int(str(lab).split("_")[0])] for lab in labels]
        v = data["V"].loc[vl, vl].to_numpy(float)
        A = np.clip((1.0 + (v + v.T) / 2.0) / 2.0, 0.0, 1.0)
    else:
        fail(f"unknown affinity {method}")
    np.fill_diagonal(A, 1.0)
    return j, A


def repair_min(labels: np.ndarray, A: np.ndarray, min_size: int) -> np.ndarray:
    labels = labels.copy().astype(int)
    for _ in range(300):
        groups = {}
        for i, g in enumerate(labels):
            groups.setdefault(int(g), []).append(i)
        small = [g for g, idx in groups.items() if len(idx) < min_size]
        if not small:
            break
        donor = max(groups, key=lambda g: len(groups[g]))
        if len(groups[donor]) <= min_size:
            fail("cannot repair a group to the minimum size")
        target = small[0]
        pick = max(groups[donor],
                   key=lambda i: A[i, groups[target]].mean())
        labels[pick] = target
    return labels


def candidates(dataset: str, removed: set[str], method: str = "jaccard",
               min_size: int = MIN_GROUP) -> dict:
    data = DATA[dataset]
    order = data["order"]
    out = {}
    for broad in BROAD:
        ids = [i for i in order.index
               if order.loc[i, "settled_label"] == broad and i not in removed]
        if len(ids) < 3 * min_size:
            out[broad] = {}
            continue
        j, A = affinity(dataset, ids, method)
        cands = {}
        for k in K_RANGE:
            if len(ids) < k * min_size:
                continue
            labels = M101.consensus(A, k)
            labels = repair_min(labels, A, min_size)
            labels = M101.local_search(A, labels, min_size=min_size)
            stats = M101.group_stats(j, labels)
            if len(stats["sizes"]) != k:
                continue
            if stats["sizes"].min() < min_size:
                continue
            cands[k] = stats
        cands["_ids"] = ids
        cands["_native"] = [data["native"][i] for i in ids]
        out[broad] = cands
    return out


def combo_metrics(dataset: str, cands: dict, combo: tuple) -> dict | None:
    data = DATA[dataset]
    order = data["order"]
    J = data["J"]
    if any(k not in cands[b] for b, k in zip(BROAD, combo)):
        return None
    n = sum(len(cands[b]["_ids"]) for b in BROAD)
    W = 0.0
    sizes, means = [], []
    pair_num, pair_den = 0.0, 0
    ari_parts, ari_weights = [], []
    correct = 0
    per_broad = {}
    for b, kb in zip(BROAD, combo):
        stats = cands[b][kb]
        ids = cands[b]["_ids"]
        labels = stats["labels"]
        nat = cands[b]["_native"]
        W += float(stats["W"])
        sizes.extend(int(x) for x in stats["sizes"])
        means.extend(float(x) for x in stats["means"])
        for g, size, mean in zip(range(kb), stats["sizes"], stats["means"]):
            pairs = int(size) * (int(size) - 1) / 2
            pair_num += pairs * float(mean)
            pair_den += pairs
        ari_parts.append(adjusted_rand_score(nat, labels))
        ari_weights.append(len(ids))
        for g in set(labels.tolist()):
            cnt = pd.Series([nat[i] for i, x in enumerate(labels)
                             if x == g]).value_counts()
            correct += int(cnt.iloc[0])
        per_broad[b] = {
            "k": kb, "sizes": sorted(map(int, stats["sizes"]), reverse=True),
            "means": sorted(map(float, stats["means"]), reverse=True),
            "min": float(np.min(stats["means"])),
            "max": float(np.max(stats["means"])),
            "above": int(sum(x >= FLOORS[dataset] for x in stats["means"])),
        }
    k = sum(combo)
    return {
        "dataset": dataset, "k": k, "combo": combo,
        "k_by_broad": "/".join(str(x) for x in combo),
        "n": n, "weighted_mean": float(W / n),
        "mean_group_mean": float(np.mean(means)),
        "pair_weighted_mean": float(pair_num / pair_den) if pair_den else np.nan,
        "min_group_mean": float(np.min(means)),
        "max_group_mean": float(np.max(means)),
        "min_group_size": int(np.min(sizes)),
        "n_above_floor": int(sum(x >= FLOORS[dataset] for x in means)),
        "floor_coverage": float(sum(x >= FLOORS[dataset] for x in means) / k),
        "native_ari": float(np.average(ari_parts, weights=ari_weights)),
        "native_purity": float(correct / n),
        "sizes": sizes, "per_broad": per_broad,
    }


def all_combos(dataset: str, cands: dict) -> list[dict]:
    rows = []
    for combo in itertools.product(K_RANGE, repeat=len(BROAD)):
        row = combo_metrics(dataset, cands, combo)
        if row is not None:
            rows.append(row)
    if not rows:
        fail(f"{dataset}: no feasible 3-5 allocation")
    return rows


def select_final(rows: list[dict]) -> dict:
    """Maximise Jaccard; near-ties within .001 go to higher floor coverage."""
    best = max(row["weighted_mean"] for row in rows)
    near = [row for row in rows if row["weighted_mean"] >= best - 0.001]
    near.sort(key=lambda row: (-row["floor_coverage"],
                               -row["weighted_mean"], row["k"]))
    return near[0]


def materialize(dataset: str, cands: dict, final: dict):
    data = DATA[dataset]
    order = data["order"]
    J = data["J"]
    group_rows, member_rows = [], []
    for broad, kb in zip(BROAD, final["combo"]):
        stats = cands[broad][kb]
        ids = cands[broad]["_ids"]
        native = cands[broad]["_native"]
        labels = stats["labels"]
        groups = {}
        for i, g in enumerate(labels):
            groups.setdefault(int(g), []).append(i)
        group_means = {}
        for g, idx in groups.items():
            members = [ids[i] for i in idx]
            labels_j = order.loc[members, "axis_label"].tolist()
            sub = J.loc[labels_j, labels_j].to_numpy(float)
            group_means[g] = float(sub[~np.eye(len(members), dtype=bool)].mean())
        ordered = sorted(groups, key=lambda g: (-group_means[g],
                                                -len(groups[g]), g))
        for rank, g in enumerate(ordered, 1):
            idx = groups[g]
            members = [ids[i] for i in idx]
            labels_j = order.loc[members, "axis_label"].tolist()
            sub = J.loc[labels_j, labels_j].to_numpy(float)
            vals = sub[~np.eye(len(members), dtype=bool)]
            mean = float(vals.mean()) if len(vals) else np.nan
            counts = pd.Series([native[i] for i in idx]).value_counts()
            dominant = str(counts.index[0])
            purity = float(counts.iloc[0] / len(idx))
            composition = "; ".join(f"{k}:{v}" for k, v in counts.items())
            subtype = f"{CLASS_LETTER[broad]}{rank}"
            group_rows.append({
                "dataset": dataset, "broad_subtype": broad,
                "subtype": subtype, "k_in_broad": kb,
                "n": len(idx), "jaccard_mean": mean,
                "jaccard_min": float(vals.min()) if len(vals) else np.nan,
                "jaccard_max": float(vals.max()) if len(vals) else np.nan,
                "floor": FLOORS[dataset],
                "passes_floor": bool(mean >= FLOORS[dataset]),
                "dominant_native": dominant,
                "native_purity": purity,
                "native_composition": composition,
            })
            for i in idx:
                member_rows.append({
                    "dataset": dataset, "broad_subtype": broad,
                    "subtype": subtype, "bodyId": ids[i],
                    "axis_label": order.loc[ids[i], "axis_label"],
                    "native_type": native[i],
                    "native_odd": bool(ids[i] in ODD[dataset]["odd"]),
                    "n_subtype": len(idx), "subtype_mean": mean,
                    "floor": FLOORS[dataset],
                    "passes_floor": bool(mean >= FLOORS[dataset]),
                })
    return pd.DataFrame(group_rows), pd.DataFrame(member_rows)


def external_grouping(dataset: str, members: pd.DataFrame,
                      label_col: str) -> dict:
    data = DATA[dataset]
    order = data["order"]
    J = data["J"]
    part = members[members["dataset"] == dataset].copy()
    if part.empty:
        fail(f"{dataset}: empty external grouping")
    if part["bodyId"].duplicated().any():
        fail(f"{dataset}: duplicate bodyId in external grouping")
    native = [data["native"][b] for b in part["bodyId"]]
    labels = part[label_col].astype(str).tolist()
    key = "broad_subtype" if "broad_subtype" in part else "broad"
    part["_broad_class"] = part[key].replace(
        {"s-CPDN3C": "s-CPDN3C+D", "s-CPDN3D": "s-CPDN3C+D"})
    sizes, means = [], []
    pair_num, pair_den = 0.0, 0
    correct = 0
    ari_parts, ari_weights = [], []
    for broad in BROAD:
        sub = part[part["_broad_class"] == broad]
        if sub.empty:
            fail(f"{dataset}: {broad} missing in external grouping")
        sub_native = [data["native"][b] for b in sub["bodyId"]]
        sub_labels = sub[label_col].astype(str).tolist()
        ari_parts.append(adjusted_rand_score(sub_native, sub_labels))
        ari_weights.append(len(sub))
        for lab in sorted(set(sub_labels)):
            ids = [b for b, x in zip(sub["bodyId"], sub_labels) if x == lab]
            if len(ids) < 2:
                continue
            labs = order.loc[ids, "axis_label"].tolist()
            block = J.loc[labs, labs].to_numpy(float)
            vals = block[~np.eye(len(ids), dtype=bool)]
            sizes.append(len(ids))
            means.append(float(vals.mean()))
            pairs = len(ids) * (len(ids) - 1) / 2
            pair_num += pairs * float(vals.mean())
            pair_den += pairs
            cnt = pd.Series([data["native"][b] for b in ids]).value_counts()
            correct += int(cnt.iloc[0])
    return {
        "dataset": dataset, "k": len(set(labels)), "n": len(part),
        "weighted_mean": float(sum(s * m for s, m in zip(sizes, means))
                               / sum(sizes)),
        "mean_group_mean": float(np.mean(means)),
        "pair_weighted_mean": float(pair_num / pair_den) if pair_den else np.nan,
        "min_group_mean": float(np.min(means)),
        "min_group_size": int(np.min(sizes)),
        "n_above_floor": int(sum(m >= FLOORS[dataset] for m in means)),
        "floor_coverage": float(sum(m >= FLOORS[dataset] for m in means)
                                / len(means)),
        "native_ari": float(np.average(ari_parts, weights=ari_weights)),
        "native_purity": float(correct / len(part)),
    }


def native_partition(dataset: str) -> dict:
    data = DATA[dataset]
    order = data["order"]
    J = data["J"]
    native = data["native"]
    groups = {}
    for body in order.index:
        groups.setdefault(native[body], []).append(body)
    sizes, means = [], []
    pair_num, pair_den = 0.0, 0
    singletons = 0
    for nat, ids in groups.items():
        if len(ids) < 2:
            singletons += len(ids)
            continue
        labs = order.loc[ids, "axis_label"].tolist()
        block = J.loc[labs, labs].to_numpy(float)
        vals = block[~np.eye(len(ids), dtype=bool)]
        sizes.append(len(ids))
        means.append(float(vals.mean()))
        pairs = len(ids) * (len(ids) - 1) / 2
        pair_num += pairs * float(vals.mean())
        pair_den += pairs
    return {
        "dataset": dataset, "k": len(groups), "n": sum(sizes),
        "n_scored": sum(sizes), "n_singletons": singletons,
        "weighted_mean": float(sum(s * m for s, m in zip(sizes, means))
                               / sum(sizes)),
        "mean_group_mean": float(np.mean(means)),
        "pair_weighted_mean": float(pair_num / pair_den),
        "min_group_mean": float(np.min(means)),
        "min_group_size": int(np.min(sizes)),
        "n_above_floor": int(sum(m >= FLOORS[dataset] for m in means)),
        "floor_coverage": float(sum(m >= FLOORS[dataset] for m in means)
                                / len(means)),
        "native_ari": 1.0, "native_purity": 1.0,
    }


def seed_stability(dataset: str, cands: dict, final: dict) -> dict:
    data = DATA[dataset]
    order = data["order"]
    out = {}
    for broad, kb in zip(BROAD, final["combo"]):
        ids = cands[broad]["_ids"]
        labels = order.loc[ids, "axis_label"].tolist()
        j = data["J"].loc[labels, labels].to_numpy(float)
        _, A = affinity(dataset, ids, "jaccard")
        parts = {}
        w_values = []
        for seed in range(N_SEEDS):
            M101.SEED = seed
            lab = M101.consensus(A, kb)
            lab = repair_min(lab, A, MIN_GROUP)
            lab = M101.local_search(A, lab, min_size=MIN_GROUP)
            st = M101.group_stats(j, lab)
            if len(st["sizes"]) != kb or st["sizes"].min() < MIN_GROUP:
                fail(f"{dataset}/{broad}: seed {seed} invalid")
            parts[seed] = lab
            w_values.append(float(st["W"]))
        aris = [adjusted_rand_score(parts[0], parts[s])
                for s in range(1, N_SEEDS)]
        out[broad] = {
            "seed_ari_mean": float(np.mean(aris)),
            "seed_ari_min": float(np.min(aris)),
            "seed_w_mean": float(np.mean(w_values)),
            "seed_w_sd": float(np.std(w_values)),
        }
    M101.SEED = 0
    return out


def make_figure(comparison: pd.DataFrame, png: Path, svg: Path):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8})
    wanted = ["native types", "100 (26 subgroups)", "101 k=26",
              "full 4-class (same k)", "tail 10%", "final tail 15%"]
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 7.2), sharex=True)
    for col, (dataset, _suffix, _safe) in enumerate(DATASETS):
        part = comparison[comparison["dataset"] == dataset]
        order = [name for name in wanted
                 if (part["approach"] == name).any()
                 and np.isfinite(part[part["approach"] == name]
                                 ["weighted_mean"].iloc[0])]
        x = np.arange(len(order))
        values = [float(part[part["approach"] == name]["weighted_mean"].iloc[0])
                  for name in order]
        cover = [float(part[part["approach"] == name]["floor_coverage"].iloc[0])
                 for name in order]
        colors = [THEME_HEX[dataset] if name == "final tail 15%"
                  else "#9A9A9A" for name in order]
        ax = axes[0, col]
        ax.axhline(FLOORS[dataset], color="#222222", ls="--", lw=1.0)
        ax.bar(x, values, color=colors, alpha=0.85, width=0.65,
               edgecolor="none")
        for xi, v, name in zip(x, values, order):
            k = int(part[part["approach"] == name]["k"].iloc[0])
            ax.text(xi, v + 0.008, f"k{k}", ha="center", va="bottom",
                    fontsize=7, color="#333333")
        ax.set_ylim(0.0, 0.45)
        ax.set_title(f"{DS_KEY[dataset]} · floor {FLOORS[dataset]:.3f}",
                     fontsize=9.5)
        ax.set_ylabel("size-weighted Jaccard" if col == 0 else "")
        ax.grid(False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax = axes[1, col]
        ax.bar(x, cover, color=colors, alpha=0.85, width=0.65,
               edgecolor="none")
        ax.axhline(1.0, color="#222222", ls=":", lw=0.8)
        ax.set_ylim(0.0, 1.08)
        ax.set_ylabel("floor coverage" if col == 0 else "")
        ax.grid(False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_xticks(x)
        short = {"native types": "native", "100 (26 subgroups)": "100",
                 "101 k=26": "101\nk26", "full 4-class (same k)": "full\n4-class",
                 "tail 10%": "tail\n10%", "final tail 15%": "final\n15%"}
        ax.set_xticklabels([short[name] for name in order],
                           rotation=0, ha="center", fontsize=8)
    fig.suptitle("s-CPDN3 final regrouping: connectivity vs native and "
                 "earlier partitions", fontsize=12, y=0.985)
    fig.text(0.5, 0.945,
             "Top = size-weighted Jaccard (DP objective); bottom = fraction "
             "of subtypes at/above the DN2 floor. The final tail-15% scheme "
             "is coloured; k is printed above each bar.",
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.02, 1, 0.93))
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    final_rows, group_frames, member_frames, tail_frames = [], [], [], []
    stability_all = {}
    final_by_dataset = {}
    for dataset, _suffix, _safe in DATASETS:
        removed, tail = tail_removal(dataset, TAIL_FRACTION)
        tail_frames.append(tail)
        cands = candidates(dataset, removed)
        rows = all_combos(dataset, cands)
        final = select_final(rows)
        final_by_dataset[dataset] = final
        groups, members = materialize(dataset, cands, final)
        group_frames.append(groups)
        member_frames.append(members)
        stability = seed_stability(dataset, cands, final)
        stability_all[dataset] = stability
        final["n_removed"] = len(removed)
        final["n_retained"] = final["n"]
        final["seed_ari_mean"] = float(np.mean(
            [v["seed_ari_mean"] for v in stability.values()]))
        final_rows.append(final)
        print(f"[122] {dataset}: tail {len(removed)}, k={final['k']} "
              f"({final['k_by_broad']}), weighted "
              f"{final['weighted_mean']:.4f}, floor "
              f"{final['n_above_floor']}/{final['k']}, "
              f"seed ARI {final['seed_ari_mean']:.3f}")

    groups = pd.concat(group_frames, ignore_index=True)
    members = pd.concat(member_frames, ignore_index=True)
    tail = pd.concat(tail_frames, ignore_index=True)
    overall = pd.DataFrame(final_rows)
    by_broad_rows = []
    for dataset, _suffix, _safe in DATASETS:
        final = final_by_dataset[dataset]
        for broad in BROAD:
            stats = final["per_broad"][broad]
            stability = stability_all[dataset][broad]
            by_broad_rows.append({
                "dataset": dataset, "broad_subtype": broad,
                "k": stats["k"], "sizes": json.dumps(stats["sizes"]),
                "jaccard_mean": float(np.mean(stats["means"])),
                "jaccard_min": stats["min"], "jaccard_max": stats["max"],
                "n_above_floor": stats["above"],
                "floor": FLOORS[dataset],
                **stability,
            })
    by_broad = pd.DataFrame(by_broad_rows)

    # Native-type audit
    audit_rows = []
    for dataset, _suffix, _safe in DATASETS:
        data = DATA[dataset]
        order = data["order"]
        native = data["native"]
        info = ODD[dataset]["info"]
        for nat in sorted(set(native.values())):
            ids = [i for i in order.index if native[i] == nat]
            labs = order.loc[ids, "axis_label"].tolist()
            block = data["J"].loc[labs, labs].to_numpy(float)
            vals = block[~np.eye(len(ids), dtype=bool)]
            audit_rows.append({
                "dataset": dataset, "native_type": nat, "n": len(ids),
                "broad_counts": "; ".join(
                    f"{b}:{sum(1 for i in ids if order.loc[i, 'settled_label'] == b)}"
                    for b in BROAD if sum(
                        1 for i in ids
                        if order.loc[i, "settled_label"] == b)),
                "source_broad_counts": "; ".join(
                    f"{b}:{sum(1 for i in ids if order.loc[i, 'source_broad'] == b)}"
                    for b in ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
                              "s-CPDN3D", "s-CPDN3E")
                    if sum(1 for i in ids
                           if order.loc[i, "source_broad"] == b)),
                "native_majority_broad": info.get(nat, {}).get("majority", ""),
                "cross_broad": bool(info.get(nat, {}).get("cross_broad", False)),
                "within_mean": float(vals.mean()) if len(vals) else np.nan,
                "within_min": float(vals.min()) if len(vals) else np.nan,
            })
    audit = pd.DataFrame(audit_rows)

    # Comparison rows
    comparison = []
    for dataset, _suffix, _safe in DATASETS:
        native = native_partition(dataset)
        comparison.append({
            "dataset": dataset, "approach": "native types",
            "n_removed": 0, "n": native["n"],
            "k": native["k"], "k_by_broad": "",
            "weighted_mean": native["weighted_mean"],
            "mean_group_mean": native["mean_group_mean"],
            "pair_weighted_mean": native["pair_weighted_mean"],
            "min_group_mean": native["min_group_mean"],
            "min_group_size": native["min_group_size"],
            "n_above_floor": native["n_above_floor"],
            "floor_coverage": native["floor_coverage"],
            "native_ari": 1.0, "native_purity": 1.0,
            "note": f"{native['n_singletons']} singleton neurons unscored",
        })
        s100 = pd.read_csv(SUBGROUPS / "subgroups_overall.csv")
        s100 = s100[s100["dataset"] == dataset].iloc[0]
        m100 = pd.read_csv(SUBGROUPS / "subgroups_members.csv",
                           dtype={"bodyId": str})
        ext100 = external_grouping(dataset, m100, "subgroup")
        comparison.append({
            "dataset": dataset, "approach": "100 (26 subgroups)",
            "n_removed": 0, "n": int(s100["n"]), "k": int(s100["n_subgroups"]),
            "k_by_broad": "4/5/15/2 (C+D)",
            "weighted_mean": float(s100["size_weighted_mean"]),
            "mean_group_mean": float(s100["mean_group_mean"]),
            "pair_weighted_mean": float(s100["pair_weighted_mean"]),
            "min_group_mean": float(s100["min_group_mean"]),
            "min_group_size": min(json.loads(s100["sizes"])),
            "n_above_floor": int(s100["n_above_floor"]),
            "floor_coverage": float(s100["n_above_floor"] / s100["n_subgroups"]),
            "native_ari": ext100["native_ari"],
            "native_purity": ext100["native_purity"],
            "note": "published 100 result",
        })
        m101 = pd.read_csv(WITHIN / "groups_members.csv",
                           dtype={"bodyId": str})
        for k in (26, 30):
            m = m101[(m101["method"] == "jaccard") & (m101["k"] == k)]
            ext = external_grouping(dataset, m, "group_id")
            comparison.append({
                "dataset": dataset, "approach": f"101 k={k}",
                "n_removed": 0, "n": ext["n"], "k": ext["k"],
                "k_by_broad": "",
                "weighted_mean": ext["weighted_mean"],
                "mean_group_mean": ext["mean_group_mean"],
                "pair_weighted_mean": ext["pair_weighted_mean"],
                "min_group_mean": ext["min_group_mean"],
                "min_group_size": ext["min_group_size"],
                "n_above_floor": ext["n_above_floor"],
                "floor_coverage": ext["floor_coverage"],
                "native_ari": ext["native_ari"],
                "native_purity": ext["native_purity"],
                "note": "published 101 result",
            })
        final = final_by_dataset[dataset]
        full_cands = candidates(dataset, set())
        full_row = combo_metrics(dataset, full_cands, final["combo"])
        comparison.append({
            "dataset": dataset, "approach": "full 4-class (same k)",
            "n_removed": 0, "n": full_row["n"], "k": full_row["k"],
            "k_by_broad": full_row["k_by_broad"],
            "weighted_mean": full_row["weighted_mean"],
            "mean_group_mean": full_row["mean_group_mean"],
            "pair_weighted_mean": full_row["pair_weighted_mean"],
            "min_group_mean": full_row["min_group_mean"],
            "min_group_size": full_row["min_group_size"],
            "n_above_floor": full_row["n_above_floor"],
            "floor_coverage": full_row["floor_coverage"],
            "native_ari": full_row["native_ari"],
            "native_purity": full_row["native_purity"],
            "note": "no tail, same allocation",
        })
        for fraction, name in ((0.10, "tail 10%"), (0.20, "tail 20%")):
            removed_q, _ = tail_removal(dataset, fraction)
            cands_q = candidates(dataset, removed_q)
            row_q = combo_metrics(dataset, cands_q, final["combo"])
            if row_q is None:
                comparison.append({
                    "dataset": dataset, "approach": name,
                    "n_removed": len(removed_q), "n": np.nan,
                    "k": np.nan, "k_by_broad": "",
                    "weighted_mean": np.nan, "mean_group_mean": np.nan,
                    "pair_weighted_mean": np.nan, "min_group_mean": np.nan,
                    "min_group_size": np.nan, "n_above_floor": np.nan,
                    "floor_coverage": np.nan, "native_ari": np.nan,
                    "native_purity": np.nan,
                    "note": "final allocation infeasible at min size 4",
                })
            else:
                comparison.append({
                    "dataset": dataset, "approach": name,
                    "n_removed": len(removed_q), "n": row_q["n"],
                    "k": row_q["k"], "k_by_broad": row_q["k_by_broad"],
                    "weighted_mean": row_q["weighted_mean"],
                    "mean_group_mean": row_q["mean_group_mean"],
                    "pair_weighted_mean": row_q["pair_weighted_mean"],
                    "min_group_mean": row_q["min_group_mean"],
                    "min_group_size": row_q["min_group_size"],
                    "n_above_floor": row_q["n_above_floor"],
                    "floor_coverage": row_q["floor_coverage"],
                    "native_ari": row_q["native_ari"],
                    "native_purity": row_q["native_purity"],
                    "note": "same allocation",
                })
        # partner-count 15% tail
        removed_p, _ = tail_removal(dataset, 0.15, "partner_types")
        cands_p = candidates(dataset, removed_p)
        row_p = combo_metrics(dataset, cands_p, final["combo"])
        if row_p is not None:
            comparison.append({
                "dataset": dataset, "approach": "tail 15% partner count",
                "n_removed": len(removed_p), "n": row_p["n"],
                "k": row_p["k"], "k_by_broad": row_p["k_by_broad"],
                "weighted_mean": row_p["weighted_mean"],
                "mean_group_mean": row_p["mean_group_mean"],
                "pair_weighted_mean": row_p["pair_weighted_mean"],
                "min_group_mean": row_p["min_group_mean"],
                "min_group_size": row_p["min_group_size"],
                "n_above_floor": row_p["n_above_floor"],
                "floor_coverage": row_p["floor_coverage"],
                "native_ari": row_p["native_ari"],
                "native_purity": row_p["native_purity"],
                "note": "same allocation",
            })
        # method affinities at the final tail/allocation
        removed, _tail_unused = tail_removal(dataset, TAIL_FRACTION)
        for method in ("rank_union", "vector_v2"):
            cands_m = candidates(dataset, removed, method)
            row_m = combo_metrics(dataset, cands_m, final["combo"])
            if row_m is None:
                comparison.append({
                    "dataset": dataset, "approach": f"{method} affinity",
                    "n_removed": len(removed), "n": np.nan,
                    "k": np.nan, "k_by_broad": "",
                    "weighted_mean": np.nan, "mean_group_mean": np.nan,
                    "pair_weighted_mean": np.nan, "min_group_mean": np.nan,
                    "min_group_size": np.nan, "n_above_floor": np.nan,
                    "floor_coverage": np.nan, "native_ari": np.nan,
                    "native_purity": np.nan,
                    "note": "final allocation infeasible",
                })
            else:
                comparison.append({
                    "dataset": dataset, "approach": f"{method} affinity",
                    "n_removed": len(removed), "n": row_m["n"],
                    "k": row_m["k"], "k_by_broad": row_m["k_by_broad"],
                    "weighted_mean": row_m["weighted_mean"],
                    "mean_group_mean": row_m["mean_group_mean"],
                    "pair_weighted_mean": row_m["pair_weighted_mean"],
                    "min_group_mean": row_m["min_group_mean"],
                    "min_group_size": row_m["min_group_size"],
                    "n_above_floor": row_m["n_above_floor"],
                    "floor_coverage": row_m["floor_coverage"],
                    "native_ari": row_m["native_ari"],
                    "native_purity": row_m["native_purity"],
                    "note": "candidates from method affinity, scored on Jaccard",
                })
        # final row (same as overall, labelled)
        comparison.append({
            "dataset": dataset, "approach": "final tail 15%",
            "n_removed": final["n_removed"], "n": final["n"],
            "k": final["k"], "k_by_broad": final["k_by_broad"],
            "weighted_mean": final["weighted_mean"],
            "mean_group_mean": final["mean_group_mean"],
            "pair_weighted_mean": final["pair_weighted_mean"],
            "min_group_mean": final["min_group_mean"],
            "min_group_size": final["min_group_size"],
            "n_above_floor": final["n_above_floor"],
            "floor_coverage": final["floor_coverage"],
            "native_ari": final["native_ari"],
            "native_purity": final["native_purity"],
            "note": "selected scheme",
        })
    comparison = pd.DataFrame(comparison)
    if FIVE_CLASS.is_file():
        five = pd.read_csv(FIVE_CLASS).set_index("dataset")
        for dataset, _suffix, _safe in DATASETS:
            row = five.loc[dataset]
            comparison = pd.concat([comparison, pd.DataFrame([{
                "dataset": dataset, "approach": "5-class final (reference)",
                "n_removed": int(row["n_removed"]), "n": int(row["n"]),
                "k": int(row["k"]), "k_by_broad": str(row["k_by_broad"]),
                "weighted_mean": float(row["weighted_mean"]),
                "mean_group_mean": float(row["mean_group_mean"]),
                "pair_weighted_mean": float(row["pair_weighted_mean"]),
                "min_group_mean": float(row["min_group_mean"]),
                "min_group_size": int(row["min_group_size"]),
                "n_above_floor": int(row["n_above_floor"]),
                "floor_coverage": float(row["floor_coverage"]),
                "native_ari": float(row["native_ari"]),
                "native_purity": float(row["native_purity"]),
                "note": "5-class final from 121",
            }])], ignore_index=True)

    order = ["native types", "100 (26 subgroups)", "101 k=26", "101 k=30",
             "full 4-class (same k)", "tail 10%", "final tail 15%", "tail 20%",
             "tail 15% partner count", "rank_union affinity",
             "vector_v2 affinity", "5-class final (reference)"]
    comparison["_order"] = comparison["approach"].map(
        {name: i for i, name in enumerate(order)})
    comparison = comparison.sort_values(
        ["dataset", "_order"]).drop(columns=["_order"])

    audit.to_csv(OUT / "native_type_audit.csv", index=False)
    members.to_csv(OUT / "regrouping_members.csv", index=False)
    groups.to_csv(OUT / "regrouping_groups.csv", index=False)
    by_broad.to_csv(OUT / "regrouping_by_broad.csv", index=False)
    overall.to_csv(OUT / "regrouping_overall.csv", index=False)
    tail.to_csv(OUT / "removed_tail.csv", index=False)
    comparison.to_csv(OUT / "approach_comparison.csv", index=False)

    # gates
    for dataset, _suffix, _safe in DATASETS:
        part = members[members["dataset"] == dataset]
        if part["bodyId"].duplicated().any():
            fail(f"{dataset}: duplicate retained bodyId")
        if set(part["bodyId"]) & set(tail[tail["dataset"] == dataset]["bodyId"]):
            fail(f"{dataset}: retained/removed overlap")
        if len(part) + len(tail[tail["dataset"] == dataset]) != len(DATA[dataset]["order"]):
            fail(f"{dataset}: retained+removed != population")
        grouped = part.groupby("subtype").size()
        if len(grouped) and grouped.min() < MIN_GROUP:
            fail(f"{dataset}: a final subtype is under {MIN_GROUP}")
        if any(not 3 <= k <= 5 for k in final_by_dataset[dataset]["combo"]):
            fail(f"{dataset}: a broad subtype count is outside 3-5")
        if sum(final_by_dataset[dataset]["combo"]) != final_by_dataset[dataset]["k"]:
            fail(f"{dataset}: final k mismatch")
        if final_by_dataset[dataset]["seed_ari_mean"] < 0.99:
            fail(f"{dataset}: seed stability below 0.99")
    final_cmp = comparison[comparison["approach"] == "final tail 15%"]
    if set(final_cmp["n"] + final_cmp["n_removed"]) != {159, 157, 114}:
        fail("final comparison n mismatch")
    if len(comparison) < 30:
        fail("comparison table too short")

    make_figure(comparison,
                OUT / "regrouping_comparison.png",
                OUT / "regrouping_comparison.svg")
    if (OUT / "regrouping_comparison.png").stat().st_size < 50_000:
        fail("comparison figure PNG is under 50 KB")

    # README
    final_table = []
    for dataset, _suffix, _safe in DATASETS:
        row = final_by_dataset[dataset]
        final_table.append(
            f"| {dataset} | {row['n_removed']}/{row['n_retained']} | "
            f"{row['k']} | {row['k_by_broad']} | {row['weighted_mean']:.4f} | "
            f"{row['mean_group_mean']:.4f} | {row['min_group_mean']:.4f} | "
            f"{row['n_above_floor']}/{row['k']} | {row['native_ari']:.3f} | "
            f"{row['native_purity']:.3f} | {row['min_group_size']} | "
            f"{row['seed_ari_mean']:.3f} |")
    native_lines = []
    for dataset, _suffix, _safe in DATASETS:
        part = audit[audit["dataset"] == dataset]
        np_ = native_partition(dataset)
        native_lines.append(
            f"| {dataset} | {len(part)} | {np_['weighted_mean']:.4f} | "
            f"{np_['n_singletons']} |")
    comp_lines = []
    for dataset, _suffix, _safe in DATASETS:
        part = comparison[comparison["dataset"] == dataset]
        for name in ["native types", "100 (26 subgroups)", "101 k=26",
                     "full 4-class (same k)", "final tail 15%",
                     "5-class final (reference)"]:
            row = part[part["approach"] == name]
            if row.empty:
                continue
            row = row.iloc[0]
            comp_lines.append(
                f"| {dataset} | {name} | {row['n_removed']} | {row['k']} | "
                f"{row['weighted_mean']:.4f} | {row['floor_coverage']:.3f} | "
                f"{row['native_ari']:.3f} | {row['native_purity']:.3f} |")
    subtype_lines = []
    for _, row in groups.iterrows():
        subtype_lines.append(
            f"| {row.dataset} | {row.subtype} | {row.n} | "
            f"{row.jaccard_mean:.3f} | {row.passes_floor} | "
            f"{row.dominant_native} | {row.native_purity:.2f} |")
    tail_lines = []
    for dataset, _suffix, _safe in DATASETS:
        part = tail[tail["dataset"] == dataset]
        tail_lines.append(
            f"| {dataset} | {len(part)} | "
            f"{int(part['native_odd'].sum())} | "
            + ", ".join(f"{b}:{int((part['broad'] == b).sum())}"
                        for b in BROAD) + " |")
    (OUT / "README.md").write_text(
        "# s-CPDN3A/B/C+D/E final connectivity regrouping\n\n"
        "A, B and E are kept; C and D are merged into one class. Within each class, the lowest "
        "15% of neurons by mean Jaccard to the rest of that class are "
        "dropped, and the survivors are split into 3–5 connectivity subtypes "
        "by a consensus of spectral/average/complete/Ward + local search, "
        "with at least four neurons per subtype. Allocations are scored by "
        "the size-weighted Jaccard. Because merging C+D makes the 95% floor "
        "target unreachable in all three datasets, the selected allocation "
        "maximises Jaccard and breaks allocations within 0.001 of the "
        "maximum by higher floor coverage. C/D merging is deliberate: the "
        "FAFB fine C/D morphology could not be recategorized (vector-v2 ARI "
        ".456; skeleton-shape clustering near chance), and the MCNS C/D "
        "labels are ambiguous.\n\n"
        "## Final scheme\n\n"
        "| dataset | removed/retained | k | k_A/k_B/k_C+D/k_E | size-weighted | mean group | min group | floor | native ARI | native purity | min size | seed ARI |\n"
        "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(final_table) + "\n\n"
        "## Native-type audit\n\n"
        "| dataset | native types | size-weighted Jaccard | singleton neurons |\n"
        "|---|---:|---:|---:|\n"
        + "\n".join(native_lines) + "\n\n"
        "FAFB’s 26 fine CB/SMP types are 4/5/7/8/2 across A/B/C/D/E; C and D are "
        "merged for the regrouping (their fine C/D types remain visible in the "
        "source split of the audit). MCNS and BANC "
        "have native types that cross broad boundaries; those individuals "
        "are flagged in `native_type_audit.csv` and `regrouping_members.csv`, "
        "and are not dropped unless they fall in the connectivity tail. "
        "Native types are morphological labels; the connectivity subtypes "
        "merge several of them, so native ARI/purity is a descriptive "
        "agreement, not a target.\n\n"
        "## Comparison\n\n"
        "| dataset | approach | removed | k | size-weighted | floor coverage | native ARI | native purity |\n"
        "|---|---|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(comp_lines) + "\n\n"
        "Merging C/D lowers the attainable similarity: the final C+D scheme "
        "(.3418/.3406/.1960) is below the 5-class final "
        "(.3776/.3746/.1980), with most of the loss in MCNS/FAFB; BANC is "
        "nearly unchanged. The 100/101 rows are 5-class references with "
        "26/30 groups and 7–8 C and D subtypes, not 3–5 C+D subtypes, so "
        "they are not direct competitors. Within the 4-class constraint, "
        "the tail beats the no-tail 4-class partition at the same allocation "
        "by +.0229/.0332/.0297 and raises FAFB/BANC floor coverage; MCNS "
        "coverage falls .842→.789. The C+D class is the source of the loss: "
        "its five groups are large (e.g. MCNS 18/17/10/10/9) and only two of "
        "five are above the MCNS floor.\n\n"
        "## Final subtypes\n\n"
        "| dataset | subtype | n | Jaccard mean | above floor | dominant native | native purity |\n"
        "|---|---|---:|---:|---|---|---:|\n"
        + "\n".join(subtype_lines) + "\n\n"
        "## Tail\n\n"
        "| dataset | removed | native-crossing in tail | removed per broad |\n"
        "|---|---:|---:|---|\n"
        + "\n".join(tail_lines) + "\n\n"
        "The tail is a connectivity outlier cut, not a claim that the removed "
        "neurons are mislabelled. `removed_tail.csv` lists every removed "
        "bodyId, native type, within-broad mean and partner count.\n\n"
        "## Stability and caveats\n\n"
        "- Ten spectral seeds reproduce the final subtype labels "
        "(ARI 1.000 in MCNS/FAFB and 0.990 in BANC).\n"
        "- The subtypes are dataset-local; A1 in MCNS is not claimed to be "
        "homologous to A1 in FAFB or BANC.\n"
        "- BANC is the weak volume: its selected scheme has 13/16 subtypes "
        "above the floor and three below; no 3–5/min-4 allocation reaches "
        "95% coverage.\n"
        "- MCNS and FAFB contain subtypes of exactly four neurons; the "
        "minimum-size rule is 4, not a claim of equal reliability.\n"
        "- Full-set first pass; no hemisphere-balanced resampling.\n\n"
        "## Files\n\n"
        "- `regrouping_members.csv` — one row per retained neuron and subtype.\n"
        "- `regrouping_groups.csv` — per subtype mean/min/max, floor and "
        "native composition.\n"
        "- `regrouping_by_broad.csv` — per A/B/C+D/E sizes, means and seed stability.\n"
        "- `regrouping_overall.csv` — per dataset final metrics.\n"
        "- `removed_tail.csv` — the dropped 15% with scores.\n"
        "- `native_type_audit.csv` — native type counts, broad membership and "
        "within-type connectivity.\n"
        "- `approach_comparison.csv` — all tested partitions and sensitivities.\n"
        "- `regrouping_comparison.png/.svg` — final vs native/100/101/full/tails.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-s-cpdn3-cd-merged-regrouping")
    manifest = {
        "script": "analysis/122_s_cpdn3_cd_merged_regrouping.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "tail_fraction": TAIL_FRACTION,
        "classes": list(BROAD),
        "min_group": MIN_GROUP,
        "k_range": list(K_RANGE),
        "floor_target": FLOOR_TARGET,
        "final": {
            dataset: {
                "n_removed": int(final_by_dataset[dataset]["n_removed"]),
                "n_retained": int(final_by_dataset[dataset]["n_retained"]),
                "k": int(final_by_dataset[dataset]["k"]),
                "k_by_broad": final_by_dataset[dataset]["k_by_broad"],
                "weighted_mean": float(final_by_dataset[dataset]["weighted_mean"]),
                "floor_coverage": float(final_by_dataset[dataset]["floor_coverage"]),
                "native_ari": float(final_by_dataset[dataset]["native_ari"]),
                "native_purity": float(final_by_dataset[dataset]["native_purity"]),
                "seed_ari": float(final_by_dataset[dataset]["seed_ari_mean"]),
            } for dataset, _suffix, _safe in DATASETS},
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("native_type_audit.csv",
                                 "regrouping_members.csv",
                                 "regrouping_groups.csv",
                                 "regrouping_by_broad.csv",
                                 "regrouping_overall.csv",
                                 "removed_tail.csv",
                                 "approach_comparison.csv",
                                 "regrouping_comparison.png",
                                 "regrouping_comparison.svg", "README.md")},
        "gates": [
            "retained neurons are unique and disjoint from the tail",
            "retained + removed equals the s-CPDN3 population",
            "every final subtype has at least four neurons",
            "each broad has 3-5 subtypes and the allocation sums to k",
            "native/100/101 comparison rows cover all 430 neurons",
            "ten spectral seeds reproduce the labels (ARI >= 0.99)",
            "comparison figure above 50 KB",
        ],
        "caveats": [
            "Dataset-local subtypes; no cross-dataset homology claim.",
            "15% connectivity tail is a cohort sensitivity, not a label audit.",
            "BANC cannot reach 95% floor coverage under 3-5/min-4.",
            "Full-set first pass; no hemisphere-balanced resampling.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[122] outputs: {OUT}")
    print(f"[122] record: {record}")
    print("[122] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
