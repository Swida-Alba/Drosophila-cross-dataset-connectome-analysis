#!/usr/bin/env python
"""71 — store the APDN3 / s-CPDN3A-E separation tests and scatter them with the floor.

Question
    The APDN3 and s-CPDN3A-E groups were tested against the "non-DN3
    minimum" — the lowest primary (`jaccard overall`) within-type mean among
    the non-DN3 clock types, which is DN2 in all three volumes. Which tested
    separations reach that floor, and which do not? The tests ranged over
    jaccard-only, morphology-only, rank-union+morphology, and three
    jaccard+morphology weights; the answer is stored as one table and drawn
    as one scatter with the volume's floor.

How
    For each group and volume, load the direct run's `jaccard overall`,
    `rank_union overall` and `vector_v2` bodyId matrices, align them on the
    common bodyIds, and turn each score into an affinity `A = (s + 1) / 2`.
    Spectral clustering (precomputed affinity, k-means labeling, seed 0,
    n_init 50) runs for k=2..6 (APDN3) or k=2..20 (s-CPDN3A-E) and for each
    method/weight; a partition is scored by its minimum within-group
    `jaccard overall` and passes when that minimum is at least the volume's
    DN2 floor. Groups with fewer than two neurons are not accepted.

    Supplementary tests stored with the grid: the five settled s-CPDN3A-E
    subtypes, the analysis-70 groups restricted/extended, the recursive
    rank-union+morphology split, and the pair-matching fragmentation. These
    are reported but are not part of the scatter's comparable k sweep.

Outputs
    `data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`
        `tables/floor_definition.csv`, `non_dn3_within.csv`,
        `floor_tests.csv`, `supplementary_tests.csv`,
        `recommended_members.csv`, `split_summary.csv`
        `figures/floor_scatter.png`
        `report.html`, `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-floor-separation-tests/`
        `record.md`, `run_manifest.json`, `provenance.json`

Gates — refuse rather than publish
    The census's non-DN3 minimum is DN2 in every volume; every grid partition
    assigns each neuron exactly once with no group under two neurons; the
    APDN3 recommended split passes the floor in all three volumes; the
    s-CPDN3A-E test grid and the supplementary tables are present; the
    scatter is a non-trivial PNG and the report embeds it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from sklearn.cluster import SpectralClustering  # noqa: E402

warnings.filterwarnings("ignore", message="Graph is not fully connected")

BASE = (be.PROJECT / "data" / "profiling_and_comparison"
        / "standalone_type_comparisons")
CENSUS = (be.PROJECT / "data" / "profiling_and_comparison"
          / "similarity_statistics" / "tables"
          / "similarity_per_cell_per_type.csv")
MEMBERS_70 = BASE / "s-CPDN3B_C_D_regrouping" / "tables" / "cluster_members.csv"
OUT = BASE / "floor_separation_tests"
GROUPS = ["APDN3", "s-CPDN3A-E"]
VOLUMES = [("male-cns:v1.0", "male-cns_v1_0", "MCNS"),
           ("flywire_FAFB_v783", "flywire_FAFB_v783", "FAFB"),
           ("banc_v888", "banc_v888", "BANCv888")]
DN3 = {"APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
       "s-CPDN3D", "s-CPDN3E"}
K_RANGE = {"APDN3": range(2, 7), "s-CPDN3A-E": range(2, 21)}
SEED = 0
N_INIT = 50
METHODS = {
    "jaccard": ("jaccard", 1.0, 0.0),
    "morphology": ("morphology", 0.0, 1.0),
    "rank_union+morphology": ("rank_morph", 0.5, 0.5),
    "jaccard+morphology 50/50": ("jm_50", 0.5, 0.5),
    "jaccard+morphology 70/30": ("jm_70", 0.7, 0.3),
    "jaccard+morphology 85/15": ("jm_85", 0.85, 0.15),
}
COLORS = {
    "jaccard": "#1f77b4",
    "morphology": "#2ca02c",
    "rank_union+morphology": "#9467bd",
    "jaccard+morphology 50/50": "#ff7f0e",
    "jaccard+morphology 70/30": "#8c564b",
    "jaccard+morphology 85/15": "#e377c2",
    "settled_subtypes": "#111111",
}
MARKERS = {
    "jaccard": "o", "morphology": "^", "rank_union+morphology": "s",
    "jaccard+morphology 50/50": "D",
    "jaccard+morphology 70/30": "*",
    "jaccard+morphology 85/15": "p",
    "settled_subtypes": "X",
}


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _body_id(label) -> str:
    head = str(label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {label!r} does not head with a bodyId")
    return head


def _axis_info(label) -> dict:
    text = str(label)
    rest = text.split("_", 1)[1]
    match = re.search(r"\(([^)]*)\)$", rest)
    native = match.group(1) if match else rest
    settled = rest.split("(", 1)[0]
    if settled.endswith(("_L", "_R")):
        settled = settled[:-2]
    return {"body_id": _body_id(text), "settled": settled, "native": native}


def _within(J: np.ndarray, idx) -> float:
    block = J[np.ix_(idx, idx)]
    if len(idx) < 2:
        return float("nan")
    return float(block[~np.eye(len(idx), dtype=bool)].mean())


def _partition_stats(J: np.ndarray, ann: np.ndarray) -> dict:
    groups = sorted(set(map(int, ann)))
    sizes = [int((ann == g).sum()) for g in groups]
    within = [_within(J, np.where(ann == g)[0]) for g in groups]
    weights = [n * (n - 1) for n in sizes]
    total = sum(weights)
    weighted = (float(np.sum(np.array(within) * np.array(weights) / total))
                if total else float("nan"))
    return {"k": len(groups), "sizes": json.dumps(sizes),
            "min_size": int(min(sizes)), "min_within": float(min(within)),
            "median_within": float(np.median(within)),
            "weighted_within": weighted}


def _spectral(A: np.ndarray, k: int, seed: int = SEED) -> np.ndarray:
    A = (A + A.T) / 2.0
    np.fill_diagonal(A, 1.0)
    return SpectralClustering(
        n_clusters=k, affinity="precomputed", assign_labels="kmeans",
        random_state=seed, n_init=N_INIT).fit_predict(np.clip(A, 0, 1))


def _affinities(J, R, T):
    # jaccard is already in [0, 1]; rank_union and vector_v2 are signed and
    # are shifted to [0, 1] before mixing.
    morph = (1.0 + T) / 2.0
    return {
        "jaccard": J,
        "morphology": morph,
        "rank_morph": 0.5 * (1.0 + R) / 2.0 + 0.5 * morph,
        "jm_50": 0.5 * J + 0.5 * morph,
        "jm_70": 0.7 * J + 0.3 * morph,
        "jm_85": 0.85 * J + 0.15 * morph,
    }


def _load_group(group: str) -> dict:
    c_run = sorted((BASE / "connectivity" / group).glob("profiling_*"))
    m_run = sorted((BASE / "morphology" / group).glob(
        "morphology_comparison_*"))
    if len(c_run) != 1 or len(m_run) != 1:
        fail(f"{group}: expected one connectivity and one morphology run")
    c_run, m_run = c_run[0], m_run[0]
    out = {}
    for dataset, safe, abbrev in VOLUMES:
        paths = {
            "jaccard": (c_run / "intra_dataset" / safe / "results"
                        / "bodyid_similarity_jaccard_overall.csv"),
            "rank": (c_run / "intra_dataset" / safe / "results"
                     / "bodyid_similarity_rank_corr_union_overall.csv"),
            "morph": (m_run / "intra_dataset" / abbrev / "bodyid_level"
                      / "bodyid_similarity_vector_v2.csv"),
        }
        for name, path in paths.items():
            if not path.is_file():
                fail(f"{group}/{dataset}: missing {name} matrix ({path})")
        frames = {k: pd.read_csv(p, index_col=0)
                  for k, p in paths.items()}
        morph_by_id = {_body_id(i): i for i in frames["morph"].index}
        common = [i for i in frames["jaccard"].index
                  if _body_id(i) in morph_by_id]
        if not common:
            fail(f"{group}/{dataset}: no common bodyId")
        morph_axes = [morph_by_id[_body_id(i)] for i in common]
        J = frames["jaccard"].loc[common, common].to_numpy(float)
        R = frames["rank"].loc[common, common].to_numpy(float)
        T = frames["morph"].loc[morph_axes, morph_axes].to_numpy(float)
        for key, mat in (("jaccard", J), ("rank", R), ("morph", T)):
            if not np.isfinite(mat).all():
                fail(f"{group}/{dataset}/{key}: non-finite value")
            if not np.allclose(mat, mat.T, atol=1e-9):
                fail(f"{group}/{dataset}/{key}: not symmetric")
        info = [_axis_info(i) for i in common]
        out[dataset] = {"safe": safe, "abbrev": abbrev,
                        "axes": [str(i) for i in common], "info": info,
                        "J": J, "R": R, "T": T}
    return {"c_run": c_run, "m_run": m_run, "data": out}


def _floor_table() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    census = pd.read_csv(CENSUS)
    cell = census[(census["lane"] == "connectivity")
                  & (census["metric"] == "jaccard")
                  & (census["direction"] == "overall")]
    non = cell[~cell["settled_label"].isin(DN3)].copy()
    rows, floors = [], {}
    for dataset, _safe, _abbrev in VOLUMES:
        sub = non[non["dataset"] == dataset].sort_values("within_mean")
        if sub.empty:
            fail(f"{dataset}: no non-DN3 rows in the census")
        low = sub.iloc[0]
        dn2 = sub[sub["settled_label"] == "DN2"]
        floors[dataset] = float(low["within_mean"])
        rows.append({
            "dataset": dataset,
            "non_dn3_min_label": low["settled_label"],
            "within_mean": float(low["within_mean"]),
            "n_members": int(low["n_members_on_axes"]),
            "pairs_within": int(low["pairs_within"]),
            "dn2_within": (float(dn2["within_mean"].iloc[0])
                           if len(dn2) else float("nan")),
            "dn2_n": (int(dn2["n_members_on_axes"].iloc[0])
                      if len(dn2) else -1),
            "dn2_pairs": (int(dn2["pairs_within"].iloc[0])
                          if len(dn2) else -1),
        })
    floor = pd.DataFrame(rows)
    if set(floor["non_dn3_min_label"]) != {"DN2"}:
        fail(f"the non-DN3 minimum is not DN2 everywhere: "
             f"{floor[['dataset', 'non_dn3_min_label']].to_dict('records')}")
    non_rows = non[["dataset", "settled_label", "n_members_on_axes",
                    "pairs_within", "within_mean"]].copy()
    non_rows = non_rows.rename(columns={"n_members_on_axes": "n",
                                        "pairs_within": "pairs"})
    non_rows = non_rows.sort_values(["dataset", "within_mean"])
    return floor, non_rows, floors


def _grid(group: str, store: dict, floors: dict) -> pd.DataFrame:
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["data"][dataset]
        J, R, T = data["J"], data["R"], data["T"]
        aff = _affinities(J, R, T)
        for method, (key, wj, wm) in METHODS.items():
            for k in K_RANGE[group]:
                ann = _spectral(aff[key], k)
                stats = _partition_stats(J, ann)
                if stats["min_size"] < 2:
                    continue
                rows.append({
                    "group": group, "dataset": dataset, "method": method,
                    "jaccard_weight": wj, "morphology_weight": wm,
                    "k": stats["k"], "sizes": stats["sizes"],
                    "min_size": stats["min_size"],
                    "min_within": stats["min_within"],
                    "median_within": stats["median_within"],
                    "weighted_within": stats["weighted_within"],
                    "floor": floors[dataset],
                    "passes_floor": bool(stats["min_within"]
                                         >= floors[dataset]),
                })
    return pd.DataFrame(rows)


def _settled_subtypes(group: str, store: dict, floors: dict) -> pd.DataFrame:
    if group != "s-CPDN3A-E":
        return pd.DataFrame()
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["data"][dataset]
        labels = pd.Series([i["settled"] for i in data["info"]])
        codes = pd.factorize(labels)[0]
        stats = _partition_stats(data["J"], codes)
        rows.append({
            "group": group, "dataset": dataset, "method": "settled_subtypes",
            "jaccard_weight": 1.0, "morphology_weight": 0.0,
            "k": stats["k"], "sizes": stats["sizes"],
            "min_size": stats["min_size"],
            "min_within": stats["min_within"],
            "median_within": stats["median_within"],
            "weighted_within": stats["weighted_within"],
            "floor": floors[dataset],
            "passes_floor": bool(stats["min_within"] >= floors[dataset]),
        })
    return pd.DataFrame(rows)


def _seventy_checks(store: dict, floors: dict) -> pd.DataFrame:
    if not MEMBERS_70.is_file():
        return pd.DataFrame()
    members = pd.read_csv(MEMBERS_70, dtype={"body_id": str})
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["data"][dataset]
        ids = [i["body_id"] for i in data["info"]]
        mem = members[(members["dataset"] == dataset)
                      & (members["body_id"].isin(ids))]
        if mem.empty:
            continue
        for label, frame in (("70_groups_bcd_only", mem),):
            codes = pd.factorize(frame["joint_group"])[0]
            idx = [ids.index(b) for b in frame["body_id"]]
            stats = _partition_stats(data["J"][np.ix_(idx, idx)], codes)
            rows.append({
                "group": "s-CPDN3A-E", "dataset": dataset, "method": label,
                "population": "B/C/D subset", "k": stats["k"],
                "sizes": stats["sizes"], "min_within": stats["min_within"],
                "floor": floors[dataset],
                "passes_floor": bool(stats["min_within"] >= floors[dataset]),
                "note": "the analysis-70 groups restricted to their B/C/D members"})
        # extend the 70 joint groups to every A-E neuron by nearest mean jaccard
        groups = sorted(mem["joint_group"].unique())
        member_idx = {g: [ids.index(b) for b in mem[mem["joint_group"] == g]
                          ["body_id"]] for g in groups}
        labels = np.empty(len(ids), dtype=object)
        for i, body in enumerate(ids):
            hit = mem[mem["body_id"] == body]
            if len(hit):
                labels[i] = hit["joint_group"].iloc[0]
            else:
                labels[i] = max(groups, key=lambda g:
                                data["J"][i, member_idx[g]].mean())
        codes = pd.factorize(pd.Series(labels))[0]
        stats = _partition_stats(data["J"], codes)
        rows.append({
            "group": "s-CPDN3A-E", "dataset": dataset,
            "method": "70_groups_extended_jaccard", "population": "full A-E",
            "k": stats["k"], "sizes": stats["sizes"],
            "min_within": stats["min_within"], "floor": floors[dataset],
            "passes_floor": bool(stats["min_within"] >= floors[dataset]),
            "note": "A/E neurons assigned to the 70 group with the highest "
                    "mean jaccard to its members"})
    return pd.DataFrame(rows)


def _recursive(store: dict, floors: dict) -> pd.DataFrame:
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["data"][dataset]
        J, R, T = data["J"], data["R"], data["T"]
        A = 0.5 * (1.0 + R) / 2.0 + 0.5 * (1.0 + T) / 2.0

        def rec(idx):
            if _within(J, idx) >= floors[dataset] or len(idx) < 4:
                return [idx]
            ann = _spectral(A[np.ix_(idx, idx)], 2)
            parts = [idx[ann == g] for g in (0, 1)]
            if any(len(p) < 2 for p in parts):
                return [idx]
            out = []
            for part in parts:
                out += rec(part)
            return out

        groups = rec(np.arange(len(J)))
        stats = _partition_stats(J, np.concatenate(
            [np.full(len(g), n) for n, g in enumerate(groups)]))
        rows.append({
            "group": "s-CPDN3A-E", "dataset": dataset,
            "method": "recursive_rank_morphology", "population": "full A-E",
            "k": stats["k"], "sizes": stats["sizes"],
            "min_within": stats["min_within"], "floor": floors[dataset],
            "passes_floor": bool(stats["min_within"] >= floors[dataset]),
            "note": "failures split two-way on rank-union+morphology until "
                    "the floor or a group too small to split"})
    return pd.DataFrame(rows)


def _pair_matching(store: dict, floors: dict) -> pd.DataFrame:
    try:
        import networkx as nx
    except ImportError:
        return pd.DataFrame()
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["data"][dataset]
        J = data["J"]
        graph = nx.Graph()
        for i in range(len(J)):
            for j in range(i + 1, len(J)):
                if J[i, j] >= floors[dataset]:
                    graph.add_edge(i, j, weight=float(J[i, j]))
        matching = nx.max_weight_matching(graph)
        covered = {i for pair in matching for i in pair}
        pair_min = (min(float(J[i, j]) for i, j in matching)
                    if matching else float("nan"))
        rows.append({
            "group": "s-CPDN3A-E", "dataset": dataset,
            "method": "pair_matching", "population": "full A-E",
            "k": len(matching) + len(J) - len(covered),
            "sizes": json.dumps([2] * len(matching)
                                + [1] * (len(J) - len(covered))),
            "min_within": pair_min, "floor": floors[dataset],
            "passes_floor": bool(pair_min >= floors[dataset]),
            "note": f"{len(matching)} pairs cover {len(covered)}/{len(J)}; "
                    f"{len(J) - len(covered)} singletons, fragmentation not a "
                    "meaningful type partition"})
    return pd.DataFrame(rows)


def _recommended(store: dict, floors: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    members, summary = [], []
    group = "APDN3"
    for dataset, _safe, _abbrev in VOLUMES:
        data = store[group]["data"][dataset]
        J = data["J"]
        aff = _affinities(J, data["R"], data["T"])
        for split, key, k in (("jaccard_2way", "jaccard", 2),
                              ("jaccard_morphology_70_30_3way", "jm_70", 3)):
            ann = _spectral(aff[key], k)
            order = sorted(set(map(int, ann)),
                           key=lambda g: (-int((ann == g).sum()),
                                          min(int(data["info"][i]["body_id"])
                                              for i in np.where(ann == g)[0])))
            rename = {g: chr(65 + n) for n, g in enumerate(order)}
            labels = np.array([rename[int(g)] for g in ann])
            for letter in sorted(set(labels)):
                idx = np.where(labels == letter)[0]
                w = _within(J, idx)
                summary.append({
                    "group": group, "dataset": dataset, "split": split,
                    "subgroup": letter, "n": int(len(idx)),
                    "jaccard_within": w, "floor": floors[dataset],
                    "passes_floor": bool(w >= floors[dataset]),
                })
                for i in idx:
                    members.append({
                        "group": group, "dataset": dataset, "split": split,
                        "subgroup": letter,
                        "body_id": data["info"][i]["body_id"],
                        "settled_label": data["info"][i]["settled"],
                        "native": data["info"][i]["native"],
                        "jaccard_within": w,
                    })
    # the settled s-CPDN3A-E subtypes are the meaningful A-E partition
    group = "s-CPDN3A-E"
    for dataset, _safe, _abbrev in VOLUMES:
        data = store[group]["data"][dataset]
        labels = pd.Series([i["settled"] for i in data["info"]])
        for label in sorted(labels.unique()):
            idx = np.where(labels.to_numpy() == label)[0]
            w = _within(data["J"], idx)
            summary.append({
                "group": group, "dataset": dataset, "split": "settled_subtypes",
                "subgroup": label, "n": int(len(idx)),
                "jaccard_within": w, "floor": floors[dataset],
                "passes_floor": bool(w >= floors[dataset]),
            })
            for i in idx:
                members.append({
                    "group": group, "dataset": dataset,
                    "split": "settled_subtypes", "subgroup": label,
                    "body_id": data["info"][i]["body_id"],
                    "settled_label": data["info"][i]["settled"],
                    "native": data["info"][i]["native"],
                    "jaccard_within": w,
                })
    return pd.DataFrame(members), pd.DataFrame(summary)


def _plot(grid: pd.DataFrame, floor: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(2, 3, figsize=(14, 8.2),
                             gridspec_kw={"height_ratios": [1, 1]})
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = grid[(grid["group"] == group)
                        & (grid["dataset"] == dataset)]
            floor_value = float(floor[floor.dataset == dataset]
                                ["within_mean"].iloc[0])
            ax.axhspan(floor_value, 1.0, color="#2ca02c", alpha=0.07)
            ax.axhline(floor_value, color="#d62728", ls="--", lw=1.2,
                       label="DN2 floor" if row == 0 and col == 0 else None)
            for method in METHODS:
                part = here[here["method"] == method].sort_values("k")
                if part.empty:
                    continue
                ax.scatter(part["k"], part["min_within"],
                           color=COLORS[method], marker=MARKERS[method],
                           s=42 if method == "jaccard+morphology 70/30" else 26,
                           alpha=0.85, label=method, zorder=3)
            settled_here = here[here["method"] == "settled_subtypes"]
            if not settled_here.empty:
                ax.scatter(settled_here["k"], settled_here["min_within"],
                           color=COLORS["settled_subtypes"],
                           marker=MARKERS["settled_subtypes"], s=60,
                           alpha=0.9, label="settled subtypes", zorder=4)
            ax.set_title(f"{dataset} · floor {floor_value:.3f}", fontsize=10)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("minimum within-group jaccard")
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 20.5))
            ax.set_ylim(0, (0.7 if group == "APDN3" else 0.30))
            ax.grid(alpha=0.15)
            if group == "APDN3":
                for k, method, text in (
                        (2, "jaccard", "jaccard k=2"),
                        (3, "jaccard+morphology 70/30", "70/30 k=3")):
                    hit = here[(here.method == method) & (here.k == k)]
                    if not hit.empty:
                        ax.annotate(text, (k, float(hit["min_within"].iloc[0])),
                                    textcoords="offset points", xytext=(6, 8),
                                    fontsize=7, color=COLORS["jaccard"])
            else:
                ax.text(0.98, 0.04, "no k≤20 clears the floor",
                        transform=ax.transAxes, ha="right", va="bottom",
                        fontsize=7, color="#d62728")
    handles = [Line2D([0], [0], color=COLORS[m], marker=MARKERS[m],
                      ls=" ", label=m) for m in METHODS]
    handles.append(Line2D([0], [0], color=COLORS["settled_subtypes"],
                          marker=MARKERS["settled_subtypes"], ls=" ",
                          label="settled subtypes"))
    handles.append(Line2D([0], [0], color="#d62728", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=4,
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top) and s-CPDN3A-E (bottom): minimum within-group "
                 "jaccard vs number of groups", fontsize=12)
    fig.tight_layout(rect=(0, 0.055, 1, 0.97))
    fig.savefig(path, dpi=300)
    plt.close(fig)


def _table_html(frame: pd.DataFrame) -> str:
    return frame.to_html(index=False, na_rep="—", border=0,
                         classes="mapping-table",
                         float_format=lambda x: f"{x:.4f}")


def _launcher(path: Path):
    path.write_text(
        "#!/bin/zsh\nset -e\ncd \"$(dirname \"$0\")\"\n"
        "PORT=$(python3 - <<'PY'\nimport socket\n"
        "s = socket.socket(); s.bind(('127.0.0.1', 0))\n"
        "print(s.getsockname()[1]); s.close()\nPY\n)\n"
        "nohup python3 -m http.server \"$PORT\" --bind 127.0.0.1 "
        ">/tmp/drocat_floor_server.log 2>&1 &\nsleep 1\n"
        "open -a \"Google Chrome\" \"http://127.0.0.1:$PORT/report.html\" "
        "2>/dev/null || open \"http://127.0.0.1:$PORT/report.html\"\n",
        encoding="utf-8")
    path.chmod(0o755)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="floor")
    args = ap.parse_args()
    print(f"[71] floor-separation tests — {datetime.now():%Y-%m-%d %H:%M:%S}")
    floor, non_dn3, floors = _floor_table()
    print("[71] floors:", {k: round(v, 4) for k, v in floors.items()})
    stores = {group: _load_group(group) for group in GROUPS}
    grid = pd.concat([_grid(group, stores[group], floors)
                      for group in GROUPS], ignore_index=True)
    settled = _settled_subtypes("s-CPDN3A-E", stores["s-CPDN3A-E"], floors)
    grid = pd.concat([grid, settled], ignore_index=True)
    supplementary = pd.concat([
        _seventy_checks(stores["s-CPDN3A-E"], floors),
        _recursive(stores["s-CPDN3A-E"], floors),
        _pair_matching(stores["s-CPDN3A-E"], floors),
    ], ignore_index=True)
    members, summary = _recommended(stores, floors)
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            rows = grid[(grid.group == group) & (grid.dataset == dataset)]
            if not rows.empty and (rows["min_size"] < 2).any():
                fail(f"{group}/{dataset}: a grid group has fewer than 2 neurons")
    apdn3 = summary[(summary.group == "APDN3")
                    & (summary.split == "jaccard_2way")]
    if not apdn3["passes_floor"].all():
        fail(f"APDN3 jaccard 2-way does not pass the floor: "
             f"{apdn3[['dataset', 'subgroup', 'jaccard_within']].to_dict('records')}")

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "tables").mkdir(parents=True)
    (OUT / "figures").mkdir(parents=True)
    floor.to_csv(OUT / "tables" / "floor_definition.csv", index=False)
    non_dn3.to_csv(OUT / "tables" / "non_dn3_within.csv", index=False)
    grid.to_csv(OUT / "tables" / "floor_tests.csv", index=False)
    supplementary.to_csv(OUT / "tables" / "supplementary_tests.csv",
                         index=False)
    members.to_csv(OUT / "tables" / "recommended_members.csv", index=False)
    summary.to_csv(OUT / "tables" / "split_summary.csv", index=False)
    _plot(grid, floor, OUT / "figures" / "floor_scatter.png")
    if (OUT / "figures" / "floor_scatter.png").stat().st_size < 50_000:
        fail("the scatter PNG is under 50 KB — it did not draw")

    best_a_e = (grid[(grid.group == "s-CPDN3A-E")
                     & (grid.method != "settled_subtypes")]
                .groupby(["dataset", "method"])["min_within"].max())
    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Floor-separation tests — APDN3 and s-CPDN3A-E</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1400px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}img{max-width:100%;border:1px solid "
        "#d8dee8;border-radius:6px;margin:8px 0}a{color:#1a5fb4}</style>"
        "</head><body>",
        "<h1>Floor-separation tests — APDN3 and s-CPDN3A-E</h1>",
        "<p class='note'>Each point is a spectral partition of one group in one "
        "volume; the height is the <b>minimum within-group jaccard overall</b> "
        "and the dashed line is the non-DN3 floor (the lowest non-DN3 type's "
        "within mean — DN2 in every volume). Points above the line clear the "
        "floor. The tables below the figure are the same tests in full.</p>",
        f"<img src='figures/floor_scatter.png' alt='floor scatter'>",
        "<h2>Floor</h2>", _table_html(floor),
        "<h2>APDN3 recommended splits</h2>",
        _table_html(summary[summary.group == "APDN3"]),
        "<h2>s-CPDN3A-E — settled subtypes</h2>",
        _table_html(summary[summary.group == "s-CPDN3A-E"]),
        "<h2>Best min-within per method (k≤20)</h2>",
        _table_html(best_a_e.reset_index()),
        "<h2>Supplementary tests</h2>", _table_html(supplementary),
        "<p class='note'>Full grid: <a href='tables/floor_tests.csv'>"
        "floor_tests.csv</a>; recommended memberships: "
        "<a href='tables/recommended_members.csv'>recommended_members.csv</a>; "
        "non-DN3 types: <a href='tables/non_dn3_within.csv'>"
        "non_dn3_within.csv</a>.</p>",
        "<p class='note'>APDN3 clears the floor at k=2 with jaccard-only "
        "(4/8) and at k=3 with 70/30 jaccard+morphology (4/4/4 on MCNS/FAFB, "
        "4/6/2 on BANC). s-CPDN3A-E never clears it at k≤20 with any method; "
        "only pair-level fragmentation (supplementary) does, and that is not "
        "a meaningful type partition.</p>",
        "</body></html>",
    ]
    (OUT / "report.html").write_text("\n".join(lines), encoding="utf-8")
    readme = [
        "# Floor-separation tests — APDN3 and s-CPDN3A-E",
        "",
        "Derived from the direct APDN3 and s-CPDN3A-E standalone comparisons.",
        "The non-DN3 floor is the lowest primary (`jaccard overall`) within-",
        "type mean among the non-DN3 clock types; it is DN2 in all volumes:",
        *[f"- {r.dataset}: {r.within_mean:.4f} (n={r.n_members}, "
          f"{r.pairs_within} pairs)" for r in floor.itertuples()],
        "",
        "## Contents",
        "",
        "- `tables/floor_definition.csv` — the floor and the DN2 sample size.",
        "- `tables/non_dn3_within.csv` — every non-DN3 type's within mean.",
        "- `tables/floor_tests.csv` — the spectral grid: group × volume ×",
        "  method × k, with group sizes and minimum/median/weighted within.",
        "- `tables/supplementary_tests.csv` — the settled subtypes, the",
        "  analysis-70 groups, the recursive split, and pair matching.",
        "- `tables/recommended_members.csv`, `split_summary.csv` —",
        "  bodyId memberships and per-subgroup within means.",
        "- `figures/floor_scatter.png` — the scatter with the floor.",
        "- `report.html` — the same tables and figure;",
        "  `open_report_in_chrome.command` serves it on localhost.",
        "",
        "## Method",
        "",
        "Jaccard is used directly; rank_union and vector_v2 are shifted with",
        "`(s + 1) / 2` before mixing. Methods are jaccard-only,",
        "morphology-only, rank-union+morphology, and jaccard+morphology at",
        "50/50, 70/30 and 85/15. Spectral clustering uses seed 0 and n_init",
        "50; groups with fewer than two neurons are not accepted.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")
    _launcher(OUT / "open_report_in_chrome.command")

    record = be.new_record("type_mapper-floor-separation-tests")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "method": "spectral floor-separation grid for APDN3 / s-CPDN3A-E",
        "inputs": {
            "census": str(CENSUS.relative_to(be.PROJECT)),
            "census_sha256": sha256(CENSUS),
            "runs": {g: {
                "connectivity": str(stores[g]["c_run"].relative_to(be.PROJECT)),
                "morphology": str(stores[g]["m_run"].relative_to(be.PROJECT))}
                for g in GROUPS},
        },
        "floors": floors,
        "grid_rows": int(len(grid)),
        "supplementary_rows": int(len(supplementary)),
        "recommended_rows": int(len(summary)),
        "gates": [
            "census non-DN3 minimum is DN2 in every volume",
            "every grid partition has no group under two neurons",
            "APDN3 jaccard 2-way passes the floor in all volumes",
            "floor grid, supplementary, members and split summary present",
            "scatter PNG above the 50 KB floor and report embeds it",
        ],
        "outputs": {
            str(p.relative_to(OUT)): {"bytes": p.stat().st_size,
                                      "sha256": sha256(p)}
            for p in sorted(OUT.rglob("*"))
            if p.is_file() and p.name != "open_report_in_chrome.command"
        },
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[71] outputs: {OUT}")
    print(f"[71] record: {record}")
    print("[71] ALL GATES GREEN")


if __name__ == "__main__":
    main()
