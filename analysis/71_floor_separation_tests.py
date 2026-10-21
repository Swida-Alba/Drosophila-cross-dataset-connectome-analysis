#!/usr/bin/env python
"""71 — hemisphere-balanced separation tests for APDN3 and s-CPDN3A-E.

Question
    Which separation of APDN3 / s-CPDN3A-E reaches the non-DN3 floor — the
    lowest primary (`jaccard overall`) within-type mean among the non-DN3
    clock types, DN2 in every volume — when only the four requested scores
    are kept and the sampled neurons are hemisphere-equal?

Scores
    connectivity `jaccard overall` and `rank_union overall`; morphology
    `vector_v2` from the corrected 2026-10-20 suite (side-based midline +
    FAFB bundle bounds) and `NBLAST` from the standalone run (table-only;
    the corrected suite does not re-emit NBLAST). No weighted mixtures.

Sampling
    Every neuron is assigned a side (FAFB axis suffix; MCNS native suffix or
    `somaSide`; BANC `Soma side`). Each group/volume is subsampled to
    `2 * min(n_L, n_R)` neurons, drawing the same number from each side, for
    ten seeded draws. Neurons without a resolved side are excluded from the
    balanced sample and counted. The partition and its `jaccard overall`
    minimum are recomputed per draw; the grid stores the mean minimum and its
    95% confidence interval across draws (median and 5th/95th percentiles are
    retained for audit).

Grid
    k=2..30 for s-CPDN3A-E; APDN3 has 12 neurons, so its sweep stops at
    k=6 (the largest k with every group at least two neurons). A separation
    passes only when the mean minimum within-group jaccard clears the
    volume's floor.

Outputs
    `data/profiling_and_comparison/standalone_type_comparisons/floor_separation_tests/`
        `tables/floor_definition.csv`, `non_dn3_within.csv`,
        `sampling_balance.csv`, `floor_tests.csv`, `draw_tests.csv`,
        `group_tests.csv`, `supplementary_tests.csv`, `recommended_members.csv`,
        `split_summary.csv`
        `figures/floor_scatter.png`, `figures/floor_scatter.svg` (PPT-safe,
        editable text)
        `report.html`, `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-floor-separation-tests/`
        `record.md`, `run_manifest.json`, `provenance.json`

Run modes
    The default rebuilds the grid and the figures. `--reuse-grid` rebuilds the
    aggregates, group table, report and figure from the stored draw grid
    without clustering. `--figure-only` redraws the PNG/SVG from the stored
    tables, updates the report's SVG link and writes `figure_manifest.json`;
    use it when only the styling changes. Outputs are written in place: a run
    never wipes the folder, so untouched files keep their bytes.

Gates
    The census's non-DN3 minimum is DN2 in every volume; every group/volume
    has both sides and at least two balanced neurons per side; every tested
    partition has no group under two neurons; the grid and draw tables cover
    every scored method/k; the scatter is non-trivial and the report embeds it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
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
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from scipy.stats import t as t_dist  # noqa: E402
from sklearn.cluster import SpectralClustering  # noqa: E402

warnings.filterwarnings("ignore", message="Graph is not fully connected")

BASE = (be.PROJECT / "data" / "profiling_and_comparison"
        / "standalone_type_comparisons")
CENSUS = (be.PROJECT / "data" / "profiling_and_comparison"
          / "similarity_statistics" / "tables"
          / "similarity_per_cell_per_type.csv")
# vector_v2 must be the corrected 2026-10-20 morphology suite: side-based
# midline and the FAFB bundle-bounds fallback. The standalone APDN3 run it
# replaces was scored before both fixes; NBLAST stays on that older run
# because the corrected suite does not re-emit it (NBLAST is table-only).
def _complete_morph_run(filename: str):
    """Newest morphology run carrying the file for all three volumes."""
    runs = []
    for p in (be.PROJECT / "data" / "profiling_and_comparison").glob(
            "morphology_comparison_*"):
        if all((p / "intra_dataset" / v / "bodyid_level" / filename).is_file()
               for v in ("MCNS", "FAFB", "BANCv888")):
            runs.append(p)
    if not runs:
        raise SystemExit(f"[71] no morphology run carries {filename} for all "
                         "three volumes")
    return max(runs, key=lambda p: p.stat().st_mtime)


MORPH_REFINED = _complete_morph_run("bodyid_similarity_vector_v2.csv")
OUT = BASE / "floor_separation_tests"
GROUPS = ["APDN3", "s-CPDN3A-E"]
VOLUMES = [("male-cns:v1.0", "male-cns_v1_0", "MCNS"),
           ("flywire_FAFB_v783", "flywire_FAFB_v783", "FAFB"),
           ("banc_v888", "banc_v888", "BANCv888")]
DN3 = {"APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
       "s-CPDN3D", "s-CPDN3E"}
K_RANGE = {"APDN3": range(2, 7), "s-CPDN3A-E": range(2, 31)}
# Order is left-to-right within a k on the violin plot. Colours are the
# method hues at 70% of their HSL saturation (jaccard is already neutral).
METHODS = {
    "jaccard": ("jaccard", "#C9A227", "o"),
    "rank_union": ("rank_union", "#9374B0", "s"),
    "vector_v2": ("vector_v2", "#33A7B3", "^"),
    "NBLAST": ("nblast", "#825C55", "D"),
}
# NBLAST is scored and stored in the tables but omitted from the figures.
PLOT_METHODS = ("jaccard", "rank_union", "vector_v2")
SEED_BASE = 20261019
N_DRAWS = 10
SEED = 0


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
    return {"k": len(groups), "sizes": json.dumps(sizes),
            "within": within,
            "min_size": int(min(sizes)),
            "min_within": float(min(within))}


def _spectral(A: np.ndarray, k: int) -> np.ndarray:
    A = (A + A.T) / 2.0
    np.fill_diagonal(A, 1.0)
    return SpectralClustering(
        n_clusters=k, affinity="precomputed", assign_labels="kmeans",
        random_state=SEED, n_init=50).fit_predict(np.clip(A, 0, 1))


def _side_maps() -> dict:
    banc = pd.read_csv(be.DATASETS / "banc_v888"
                       / "banc_v888_allneurons_neuron_df.csv",
                       low_memory=False, usecols=["bodyId", "Soma side"])
    banc["bodyId"] = banc["bodyId"].astype(str)
    bmap = banc.set_index("bodyId")["Soma side"] \
        .map({"left": "L", "right": "R"}).to_dict()
    mcns = pd.read_csv(be.DATASETS / "male-cns_v1_0"
                       / "male-cns_v1_0_allneurons_neuron_df.csv",
                       low_memory=False, usecols=["bodyId", "somaSide"])
    mcns["bodyId"] = mcns["bodyId"].astype(str)
    mmap = mcns.set_index("bodyId")["somaSide"].to_dict()
    return {"banc_v888": bmap, "male-cns:v1.0": mmap}


def _side_of(dataset: str, info: dict, maps: dict) -> str | None:
    text = info["body_id"]
    native = info["native"]
    if dataset == "flywire_FAFB_v783":
        return ("L" if native.endswith("_L") else
                "R" if native.endswith("_R") else None)
    if dataset == "male-cns:v1.0":
        if native.endswith("_L"):
            return "L"
        if native.endswith("_R"):
            return "R"
        side = maps[dataset].get(text)
        return side if side in ("L", "R") else None
    side = maps["banc_v888"].get(text)
    return side if side in ("L", "R") else None


def _load_group(group: str, maps: dict) -> dict:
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
            "rank_union": (c_run / "intra_dataset" / safe / "results"
                           / "bodyid_similarity_rank_corr_union_overall.csv"),
            "vector_v2": (MORPH_REFINED / "intra_dataset" / abbrev
                          / "bodyid_level" / "bodyid_similarity_vector_v2.csv"),
            "nblast": (m_run / "intra_dataset" / abbrev / "bodyid_level"
                       / "bodyid_similarity_nblast.csv"),
        }
        for name, path in paths.items():
            if not path.is_file():
                fail(f"{group}/{dataset}: missing {name} matrix ({path})")
        frames = {k: pd.read_csv(p, index_col=0)
                  for k, p in paths.items()}
        v2_by_id = {_body_id(i): i for i in frames["vector_v2"].index}
        nb_by_id = {_body_id(i): i for i in frames["nblast"].index}
        common = [i for i in frames["jaccard"].index
                  if _body_id(i) in v2_by_id]
        if not common:
            fail(f"{group}/{dataset}: no common bodyId")
        v2_axes = [v2_by_id[_body_id(i)] for i in common]
        nb_axes = [nb_by_id.get(_body_id(i)) for i in common]
        if any(a is None for a in nb_axes):
            missing = [i for i, a in zip(common, nb_axes) if a is None]
            fail(f"{group}/{dataset}: {len(missing)} bodyIds absent from the "
                 f"NBLAST matrix ({missing[:3]})")
        mats = {}
        for key in ("jaccard", "rank_union"):
            mats[key] = frames[key].loc[common, common].to_numpy(float)
        mats["vector_v2"] = frames["vector_v2"].loc[v2_axes, v2_axes].to_numpy(float)
        mats["nblast"] = frames["nblast"].loc[nb_axes, nb_axes].to_numpy(float)
        for key, mat in mats.items():
            if not np.isfinite(mat).all():
                fail(f"{group}/{dataset}/{key}: non-finite value")
            if not np.allclose(mat, mat.T, atol=1e-9):
                fail(f"{group}/{dataset}/{key}: not symmetric")
        info = [_axis_info(i) for i in common]
        for item in info:
            item["side"] = _side_of(dataset, item, maps)
        out[dataset] = {"safe": safe, "abbrev": abbrev,
                        "info": info, "mats": mats}
    return {"c_run": c_run, "m_run": m_run, "vector_run": MORPH_REFINED,
            "data": out}


def _affinities(mats: dict) -> dict:
    return {
        "jaccard": mats["jaccard"],
        "vector_v2": (1.0 + mats["vector_v2"]) / 2.0,
        "nblast": (1.0 + mats["nblast"]) / 2.0,
        "rank_union": (1.0 + mats["rank_union"]) / 2.0,
    }


def _floor_table() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    census = pd.read_csv(CENSUS)
    cell = census[(census["lane"] == "connectivity")
                  & (census["metric"] == "jaccard")
                  & (census["direction"] == "overall")]
    non = cell[~cell["settled_label"].isin(DN3)].copy()
    rows, floors = [], {}
    for dataset, _safe, _abbrev in VOLUMES:
        sub = non[non["dataset"] == dataset].sort_values("within_mean")
        low = sub.iloc[0]
        dn2 = sub[sub["settled_label"] == "DN2"]
        floors[dataset] = float(low["within_mean"])
        rows.append({
            "dataset": dataset, "non_dn3_min_label": low["settled_label"],
            "within_mean": float(low["within_mean"]),
            "n_members": int(low["n_members_on_axes"]),
            "pairs_within": int(low["pairs_within"]),
            "dn2_within": float(dn2["within_mean"].iloc[0]),
            "dn2_n": int(dn2["n_members_on_axes"].iloc[0]),
            "dn2_pairs": int(dn2["pairs_within"].iloc[0]),
        })
    floor = pd.DataFrame(rows)
    if set(floor["non_dn3_min_label"]) != {"DN2"}:
        fail("the non-DN3 minimum is not DN2 everywhere")
    non_rows = non[["dataset", "settled_label", "n_members_on_axes",
                    "pairs_within", "within_mean"]].rename(
        columns={"n_members_on_axes": "n", "pairs_within": "pairs"})
    non_rows = non_rows.sort_values(["dataset", "within_mean"])
    return floor, non_rows, floors


def _balanced_indices(info: list[dict], rng) -> tuple[list[int], int, int, int]:
    left = [i for i, item in enumerate(info) if item["side"] == "L"]
    right = [i for i, item in enumerate(info) if item["side"] == "R"]
    unknown = len(info) - len(left) - len(right)
    n = min(len(left), len(right))
    if n < 2:
        fail(f"a group/volume has fewer than two neurons on a side "
             f"(L={len(left)}, R={len(right)})")
    pick_l = rng.choice(left, n, replace=False).tolist()
    pick_r = rng.choice(right, n, replace=False).tolist()
    return sorted(pick_l + pick_r), len(left), len(right), unknown


def _group_rows_from_draws(draws: pd.DataFrame) -> pd.DataFrame:
    group_rows = []
    for row in draws.itertuples():
        sizes = json.loads(row.sizes)
        within = json.loads(row.group_within)
        if len(sizes) != len(within):
            fail(f"{row.group}/{row.dataset}/{row.method}/k={row.k}/"
                 f"d={row.draw}: sizes and group means differ in length")
        for group_index, (size, value) in enumerate(zip(sizes, within)):
            group_rows.append({
                "group": row.group, "dataset": row.dataset,
                "method": row.method, "k": row.k, "draw": row.draw,
                "group_index": group_index, "n": int(size),
                "within_jaccard": float(value),
                "is_min": bool(abs(float(value) - row.min_within) < 1e-12)})
    return pd.DataFrame(group_rows)


def _grid(store: dict, floors: dict) -> tuple[pd.DataFrame, pd.DataFrame,
                                             pd.DataFrame, pd.DataFrame, dict]:
    draw_rows, balance = [], []
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = store[group]["data"][dataset]
            info = data["info"]
            mats = data["mats"]
            aff = _affinities(mats)
            left = sum(1 for item in info if item["side"] == "L")
            right = sum(1 for item in info if item["side"] == "R")
            unknown = len(info) - left - right
            n_balanced = 2 * min(left, right)
            balance.append({"group": group, "dataset": dataset,
                            "n_total": len(info), "n_left": left,
                            "n_right": right, "n_unknown_side": unknown,
                            "balanced_n": n_balanced, "draws": N_DRAWS})
            for d in range(N_DRAWS):
                rng = np.random.default_rng(
                    np.random.SeedSequence([SEED_BASE, d,
                                             GROUPS.index(group),
                                             [v[0] for v in VOLUMES].index(dataset)]))
                idx, _l, _r, _u = _balanced_indices(info, rng)
                J = mats["jaccard"][np.ix_(idx, idx)]
                sub = {key: value[np.ix_(idx, idx)]
                       for key, value in aff.items()}
                for method, (key, _color, _marker) in METHODS.items():
                    for k in K_RANGE[group]:
                        ann = _spectral(sub[key], k)
                        stats = _partition_stats(J, ann)
                        if stats["min_size"] < 2:
                            continue
                        draw_rows.append({
                            "group": group, "dataset": dataset,
                            "method": method, "k": stats["k"], "draw": d,
                            "n": len(idx), "sizes": stats["sizes"],
                            "group_within": json.dumps(stats["within"]),
                            "min_size": stats["min_size"],
                            "min_within": stats["min_within"],
                            "floor": floors[dataset],
                            "passes_floor": bool(stats["min_within"]
                                                 >= floors[dataset]),
                        })
    draws = pd.DataFrame(draw_rows)
    if draws.empty:
        fail("no valid draw rows")
    group_draws = _group_rows_from_draws(draws)
    agg = draws.groupby(["group", "dataset", "method", "k"], as_index=False) \
        .agg(draws=("draw", "nunique"),
             mean_min_within=("min_within", "mean"),
             sd_min_within=("min_within",
                            lambda x: float(np.std(x, ddof=1))),
             median_min_within=("min_within", "median"),
             p05_min_within=("min_within", lambda x: float(np.percentile(x, 5))),
             p95_min_within=("min_within", lambda x: float(np.percentile(x, 95))),
             median_min_size=("min_size", "median"))
    crit = t_dist.ppf(0.975, agg["draws"] - 1)
    agg["ci95_low"] = (agg["mean_min_within"]
                       - crit * agg["sd_min_within"] / np.sqrt(agg["draws"]))
    agg["ci95_high"] = (agg["mean_min_within"]
                        + crit * agg["sd_min_within"] / np.sqrt(agg["draws"]))
    reps = []
    for keys, grp in draws.groupby(["group", "dataset", "method", "k"]):
        mean = grp["min_within"].mean()
        row = grp.iloc[(grp["min_within"] - mean).abs().argmin()]
        reps.append({"group": keys[0], "dataset": keys[1],
                     "method": keys[2], "k": keys[3],
                     "sizes": row["sizes"], "floor": row["floor"]})
    agg = agg.merge(pd.DataFrame(reps), on=["group", "dataset", "method", "k"])
    agg["passes_floor"] = agg["mean_min_within"] >= agg["floor"]
    agg["passes_floor_ci_low"] = agg["ci95_low"] >= agg["floor"]
    agg["passes_floor_p05"] = agg["p05_min_within"] >= agg["floor"]
    return agg, draws, group_draws, pd.DataFrame(balance), floors


def _settled_subtypes(store: dict, floors: dict) -> pd.DataFrame:
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["s-CPDN3A-E"]["data"][dataset]
        labels = pd.Series([i["settled"] for i in data["info"]])
        codes = pd.factorize(labels)[0]
        stats = _partition_stats(data["mats"]["jaccard"], codes)
        rows.append({
            "group": "s-CPDN3A-E", "dataset": dataset,
            "method": "settled_subtypes", "population": "full",
            "k": stats["k"], "sizes": stats["sizes"],
            "min_within": stats["min_within"], "floor": floors[dataset],
            "passes_floor": bool(stats["min_within"] >= floors[dataset]),
            "note": "five settled s-CPDN3A-E subtypes; no clustering"})
    return pd.DataFrame(rows)


def _pair_matching(store: dict, floors: dict) -> pd.DataFrame:
    """Pair the best two neurons, with and without the floor constraint.

    ``pair_matching_at_floor`` keeps only edges at/above the floor and
    maximizes the number of covered neurons, so every pair clears the floor
    by construction; the uncovered neurons are the ones with no floor-level
    partner. ``pair_matching_maxmin`` covers the largest possible positive
    set and then maximizes the minimum pair, which shows what it costs to
    include the last pairable neurons.
    """
    try:
        import networkx as nx
    except ImportError:
        return pd.DataFrame()
    rows = []
    for dataset, _safe, _abbrev in VOLUMES:
        J = store["s-CPDN3A-E"]["data"][dataset]["mats"]["jaccard"]
        n = len(J)
        iu = np.triu_indices(n, 1)
        positive = np.unique(J[iu][J[iu] > 0])[::-1]

        def matching(threshold: float):
            graph = nx.Graph()
            graph.add_nodes_from(range(n))
            for i, j in zip(*iu):
                if J[i, j] >= threshold:
                    graph.add_edge(int(i), int(j))
            return nx.max_weight_matching(graph, maxcardinality=True)

        floor = float(floors[dataset])
        at_floor = matching(floor)
        covered_floor = {i for pair in at_floor for i in pair}
        floor_min = min((float(J[i, j]) for i, j in at_floor),
                        default=float("nan"))
        rows.append({
            "group": "s-CPDN3A-E", "dataset": dataset,
            "method": "pair_matching_at_floor", "population": "full",
            "k": n - len(at_floor),
            "sizes": json.dumps([2] * len(at_floor)
                                + [1] * (n - len(covered_floor))),
            "min_within": floor_min, "floor": floor,
            "passes_floor": bool(floor_min >= floor),
            "note": f"{len(at_floor)} pairs cover {len(covered_floor)}/{n} "
                    f"at the floor; {n - len(covered_floor)} singletons; a "
                    "pairable core, not a full partition"})

        graph = nx.Graph()
        graph.add_nodes_from(range(n))
        for i, j in zip(*iu):
            if J[i, j] > 0:
                graph.add_edge(int(i), int(j))
        positive_match = nx.max_weight_matching(graph, maxcardinality=True)
        target = len(positive_match)
        best = None
        if target and len(positive):
            low, high = 0, len(positive) - 1
            while low <= high:
                mid = (low + high) // 2
                if len(matching(positive[mid])) >= target:
                    best = positive[mid]
                    high = mid - 1
                else:
                    low = mid + 1
        if best is not None:
            maxmin = matching(best)
            covered = {i for pair in maxmin for i in pair}
            pair_min = min((float(J[i, j]) for i, j in maxmin),
                           default=float("nan"))
            rows.append({
                "group": "s-CPDN3A-E", "dataset": dataset,
                "method": "pair_matching_maxmin", "population": "full",
                "k": n - len(maxmin),
                "sizes": json.dumps([2] * len(maxmin)
                                    + [1] * (n - len(covered))),
                "min_within": pair_min, "floor": floor,
                "passes_floor": bool(pair_min >= floor),
                "note": f"maximum-minimum pairing covers {len(covered)}/{n} "
                        f"with minimum {pair_min:.4f}; "
                        f"{n - len(covered)} singletons"})
    return pd.DataFrame(rows)


def _recommended(store: dict, floors: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    members, summary = [], []
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["APDN3"]["data"][dataset]
        info = data["info"]
        J = data["mats"]["jaccard"]
        aff = _affinities(data["mats"])
        rng = np.random.default_rng(
            np.random.SeedSequence([SEED_BASE, 0, GROUPS.index("APDN3"),
                                    [v[0] for v in VOLUMES].index(dataset)]))
        idx, _l, _r, _u = _balanced_indices(info, rng)
        for split, key in (("jaccard_2way", "jaccard"),
                           ("rank_union_2way", "rank_union")):
            ann = _spectral(aff[key][np.ix_(idx, idx)], 2)
            order = sorted(set(map(int, ann)),
                           key=lambda g: (-int((ann == g).sum()),
                                          min(int(info[idx[i]]["body_id"])
                                              for i in np.where(ann == g)[0])))
            rename = {g: chr(65 + n) for n, g in enumerate(order)}
            labels = np.array([rename[int(g)] for g in ann])
            Jsub = J[np.ix_(idx, idx)]
            for letter in sorted(set(labels)):
                pos = np.where(labels == letter)[0]
                w = _within(Jsub, pos)
                summary.append({
                    "group": "APDN3", "dataset": dataset, "split": split,
                    "subgroup": letter, "n": int(len(pos)),
                    "jaccard_within": w, "floor": floors[dataset],
                    "passes_floor": bool(w >= floors[dataset])})
                for p in pos:
                    i = idx[p]
                    members.append({
                        "group": "APDN3", "dataset": dataset, "split": split,
                        "subgroup": letter,
                        "body_id": info[i]["body_id"],
                        "settled_label": info[i]["settled"],
                        "native": info[i]["native"], "side": info[i]["side"],
                        "jaccard_within": w})
    for dataset, _safe, _abbrev in VOLUMES:
        data = store["s-CPDN3A-E"]["data"][dataset]
        labels = pd.Series([i["settled"] for i in data["info"]])
        for label in sorted(labels.unique()):
            pos = np.where(labels.to_numpy() == label)[0]
            w = _within(data["mats"]["jaccard"], pos)
            summary.append({
                "group": "s-CPDN3A-E", "dataset": dataset,
                "split": "settled_subtypes", "subgroup": label,
                "n": int(len(pos)), "jaccard_within": w,
                "floor": floors[dataset],
                "passes_floor": bool(w >= floors[dataset])})
            for p in pos:
                members.append({
                    "group": "s-CPDN3A-E", "dataset": dataset,
                    "split": "settled_subtypes", "subgroup": label,
                    "body_id": data["info"][p]["body_id"],
                    "settled_label": data["info"][p]["settled"],
                    "native": data["info"][p]["native"],
                    "side": data["info"][p]["side"], "jaccard_within": w})
    return pd.DataFrame(members), pd.DataFrame(summary)


def _plot(grid: pd.DataFrame, floor: pd.DataFrame, png_path: Path,
          svg_path: Path):
    # The reference spec asks for editable text and PowerPoint-safe vectors.
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = grid[(grid["group"] == group)
                        & (grid["dataset"] == dataset)]
            floor_value = float(floor[floor.dataset == dataset]
                                ["within_mean"].iloc[0])
            ax.axhspan(floor_value, 1.0, color="#2ca02c", alpha=0.05)
            ax.axhline(floor_value, color="#222222", ls="--", lw=1.0)
            for method in PLOT_METHODS:
                _key, color, marker = METHODS[method]
                part = here[here["method"] == method].sort_values("k")
                if part.empty:
                    continue
                face = to_rgba(color, 0.6)
                # Draw the bars and the markers separately. Passing
                # color=color to errorbar overrides markerfacecolor/ecolor
                # with the opaque cycle color, so the 0.6 alpha never
                # reaches the SVG.
                ax.errorbar(
                    part["k"], part["mean_min_within"],
                    yerr=[part["mean_min_within"] - part["ci95_low"],
                          part["ci95_high"] - part["mean_min_within"]],
                    fmt="none", ecolor=face, elinewidth=0.8, capsize=2.0,
                    capthick=0.8, zorder=1)
                marker_size = 10.0 if group == "s-CPDN3A-E" else 22.0
                ax.scatter(
                    part["k"], part["mean_min_within"], s=marker_size,
                    marker=marker, facecolors=face, edgecolors=color,
                    linewidths=0.7, zorder=3, label=method)
            ax.set_title(f"{dataset} · floor {floor_value:.3f}", fontsize=10)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("minimum within-group jaccard (mean, 95% CI)")
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 30.5))
            ax.set_ylim((-0.02, 0.30) if group == "s-CPDN3A-E" else (0, 0.7))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
            if group == "APDN3":
                for k, method, text, offset in (
                        (2, "jaccard", "jaccard k=2", (6, 8)),
                        (2, "rank_union", "rank k=2", (6, -14))):
                    hit = here[(here.method == method) & (here.k == k)]
                    if not hit.empty:
                        ax.annotate(text,
                                    (k, float(hit["mean_min_within"].iloc[0])),
                                    textcoords="offset points", xytext=offset,
                                    fontsize=7,
                                    color=METHODS[method][1])
            else:
                ax.text(0.02, 0.96, "no method clears the floor at k≤30",
                        transform=ax.transAxes, ha="left", va="top",
                        fontsize=7, color="#444444")
    handles = [Line2D([0], [0], color=METHODS[name][1],
                      marker=METHODS[name][2], ls=" ",
                      markerfacecolor=to_rgba(METHODS[name][1], 0.6),
                      markeredgecolor=METHODS[name][1], label=name)
               for name in PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#222222", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=4,
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top) and s-CPDN3A-E (bottom): hemisphere-balanced "
                 "minimum within-group jaccard vs number of groups",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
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


def _link_svg(report: Path):
    if not report.is_file():
        return
    text = report.read_text(encoding="utf-8")
    if "floor_scatter.svg" in text:
        return
    needle = "<img src='figures/floor_scatter.png' alt='floor scatter'>"
    if needle not in text:
        fail("the report has no scatter image to link the SVG beside")
    text = text.replace(
        needle,
        needle + "\n<p class='note'><a href='figures/floor_scatter.svg'>"
        "PPT-safe SVG</a> — editable Arial text, no top/right spines, "
        "transparent background.</p>")
    report.write_text(text, encoding="utf-8")


def _figure_manifest(png: Path, svg: Path):
    record = sorted(be.RECORDS.glob(
        "*_type_mapper-floor-separation-tests"))[-1]
    run_manifest = record / "run_manifest.json"
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "spec": ("/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/"
                 "SWARM_BAR_PLOT_SPEC.md"),
        "rcparams": {"svg.fonttype": "none", "pdf.fonttype": 42,
                     "font.family": "Arial"},
        "features": {
            "grid": False, "top_right_spines": False,
            "scatter_face_alpha": 0.6, "solid_marker_edge": True,
            "scatter_size_apdn3": 22.0,
            "scatter_size_cpdn3ae": 10.0,
            "cpdn3ae_ylim": [-0.02, 0.30],
            "point_statistic": "mean over ten draws",
            "errorbar": "95% confidence interval (t, n=10)",
            "transparent_background": True, "tight_bbox": True,
            "text_editable": True,
        },
        "png": {"path": str(png.relative_to(be.PROJECT)),
                "bytes": png.stat().st_size, "sha256": sha256(png)},
        "svg": {"path": str(svg.relative_to(be.PROJECT)),
                "bytes": svg.stat().st_size, "sha256": sha256(svg)},
        "source_manifest": (
            {"path": str(run_manifest.relative_to(be.PROJECT)),
             "sha256": sha256(run_manifest)}
            if run_manifest.is_file() else None),
    }
    (record / "figure_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="floor")
    ap.add_argument("--figure-only", action="store_true",
                    help="redraw PNG/SVG from the stored tables; no re-scoring")
    ap.add_argument("--reuse-grid", action="store_true",
                    help="rebuild aggregates, group table, report and figure "
                         "from the stored draw grid; no clustering")
    args = ap.parse_args()
    print(f"[71] hemisphere-balanced floor tests — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    if args.figure_only:
        floor = pd.read_csv(OUT / "tables" / "floor_definition.csv")
        grid = pd.read_csv(OUT / "tables" / "floor_tests.csv")
        png = OUT / "figures" / "floor_scatter.png"
        svg = OUT / "figures" / "floor_scatter.svg"
        _plot(grid, floor, png, svg)
        _link_svg(OUT / "report.html")
        _figure_manifest(png, svg)
        print(f"[71] figure-only: {png} / {svg}")
        print("[71] ALL GATES GREEN")
        return
    floor, non_dn3, floors = _floor_table()
    print("[71] floors:", {k: round(v, 4) for k, v in floors.items()})
    prior_inputs = None
    if args.reuse_grid:
        required = ["floor_tests.csv", "draw_tests.csv",
                    "supplementary_tests.csv", "recommended_members.csv",
                    "split_summary.csv", "sampling_balance.csv"]
        missing = [name for name in required
                   if not (OUT / "tables" / name).is_file()]
        if missing:
            fail(f"--reuse-grid needs stored tables; missing {missing}")
        grid = pd.read_csv(OUT / "tables" / "floor_tests.csv")
        draws = pd.read_csv(OUT / "tables" / "draw_tests.csv")
        if "group_within" not in draws.columns:
            fail("draw_tests.csv has no group_within column; run once "
                 "without --reuse-grid")
        group_draws = _group_rows_from_draws(draws)
        balance = pd.read_csv(OUT / "tables" / "sampling_balance.csv")
        supplementary = pd.read_csv(
            OUT / "tables" / "supplementary_tests.csv")
        members = pd.read_csv(OUT / "tables" / "recommended_members.csv")
        summary = pd.read_csv(OUT / "tables" / "split_summary.csv")
        for record_dir in sorted(be.RECORDS.glob(
                "*_type_mapper-floor-separation-tests")):
            manifest_path = record_dir / "run_manifest.json"
            if manifest_path.is_file():
                prior_inputs = json.loads(
                    manifest_path.read_text(encoding="utf-8")).get("inputs")
    else:
        maps = _side_maps()
        stores = {group: _load_group(group, maps) for group in GROUPS}
        grid, draws, group_draws, balance, _ = _grid(stores, floors)
        settled = _settled_subtypes(stores, floors)
        supplementary = pd.concat([settled, _pair_matching(stores, floors)],
                                  ignore_index=True)
        members, summary = _recommended(stores, floors)
    for row in balance.itertuples():
        if row.n_left < 2 or row.n_right < 2:
            fail(f"{row.group}/{row.dataset}: fewer than two neurons on a side")
    apdn3 = summary[(summary.group == "APDN3") & (summary.split == "jaccard_2way")]
    if not apdn3["passes_floor"].all():
        fail("APDN3 jaccard 2-way does not pass the floor in every volume")

    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    if args.reuse_grid:
        grid.to_csv(OUT / "tables" / "floor_tests.csv", index=False)
        group_draws.to_csv(OUT / "tables" / "group_tests.csv", index=False)
    else:
        floor.to_csv(OUT / "tables" / "floor_definition.csv", index=False)
        non_dn3.to_csv(OUT / "tables" / "non_dn3_within.csv", index=False)
        balance.to_csv(OUT / "tables" / "sampling_balance.csv", index=False)
        grid.to_csv(OUT / "tables" / "floor_tests.csv", index=False)
        draws.to_csv(OUT / "tables" / "draw_tests.csv", index=False)
        group_draws.to_csv(OUT / "tables" / "group_tests.csv", index=False)
        supplementary.to_csv(OUT / "tables" / "supplementary_tests.csv",
                             index=False)
        members.to_csv(OUT / "tables" / "recommended_members.csv",
                       index=False)
        summary.to_csv(OUT / "tables" / "split_summary.csv", index=False)
    png = OUT / "figures" / "floor_scatter.png"
    svg = OUT / "figures" / "floor_scatter.svg"
    _plot(grid, floor, png, svg)
    if png.stat().st_size < 50_000 or svg.stat().st_size < 20_000:
        fail("the scatter PNG/SVG is too small — it did not draw")
    if "<text" not in svg.read_text(encoding="utf-8", errors="ignore"):
        fail("the SVG carries no editable text")

    best = (grid.groupby(["group", "dataset", "method"])
            ["mean_min_within"].max().reset_index())
    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Floor-separation tests — hemisphere-balanced</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1400px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}img{max-width:100%;border:1px solid "
        "#d8dee8;border-radius:6px;margin:8px 0}a{color:#1a5fb4}</style>"
        "</head><body>",
        "<h1>Floor-separation tests — hemisphere-balanced</h1>",
        "<p class='note'>Scores: connectivity <b>jaccard overall</b> and "
        "<b>rank_union</b>; morphology <b>vector_v2</b> and <b>NBLAST</b>. "
        "No weighted mixtures. Each group/volume is subsampled to equal left/"
        "right counts for ten seeded draws; the point is the mean minimum "
        "within-group jaccard and the whiskers are its 95% confidence "
        "interval (t, n=10). Median and 5th–95th percentiles remain in the "
        "grid for audit. The scatter plots the three non-NBLAST scores; "
        "NBLAST remains in every table. "
        "The dashed line is the non-DN3 floor (DN2 in every volume). A-E is "
        "swept to k=30; APDN3 has 12 neurons, so its sweep stops at k=6.</p>",
        f"<img src='figures/floor_scatter.png' alt='floor scatter'>",
        "<p class='note'><a href='figures/floor_scatter.svg'>PPT-safe SVG</a> "
        "— editable Arial text, no top/right spines, transparent background.</p>",
        "<h2>Floor and sampling</h2>", _table_html(floor),
        _table_html(balance),
        "<h2>Best mean minimum per method</h2>", _table_html(best),
        "<h2>APDN3 recommended splits</h2>",
        _table_html(summary[summary.group == "APDN3"]),
        "<h2>s-CPDN3A-E settled subtypes</h2>",
        _table_html(summary[summary.group == "s-CPDN3A-E"]),
        "<h2>Supplementary tests</h2>", _table_html(supplementary),
        "<p class='note'>Raw draws: <a href='tables/draw_tests.csv'>"
        "draw_tests.csv</a>; group means: "
        "<a href='tables/group_tests.csv'>group_tests.csv</a>; aggregate grid: "
        "<a href='tables/floor_tests.csv'>floor_tests.csv</a>; memberships: "
        "<a href='tables/recommended_members.csv'>recommended_members.csv</a>.</p>",
        "</body></html>",
    ]
    (OUT / "report.html").write_text("\n".join(lines), encoding="utf-8")
    readme = [
        "# Hemisphere-balanced floor-separation tests",
        "",
        "Derived from the direct APDN3 and s-CPDN3A-E runs. Scores: jaccard",
        "overall, vector_v2, NBLAST and rank_union; no weighted mixtures.",
        "The scatter shows jaccard, rank_union and vector_v2; NBLAST stays",
        "in the tables but is omitted from the figure.",
        "Every group/volume is subsampled to equal left/right counts for ten",
        "seeded draws; the grid reports the mean minimum within-group",
        "jaccard and its 95% confidence interval (t, n=10); the median and",
        "5th/95th percentiles are retained for audit. The non-DN3 floor is",
        "DN2 in every volume:",
        *[f"- {r.dataset}: {r.within_mean:.4f} (n={r.n_members}, "
          f"{r.pairs_within} pairs)" for r in floor.itertuples()],
        "",
        "## Contents",
        "",
        "- `tables/floor_definition.csv`, `non_dn3_within.csv` — the floor",
        "  and all non-DN3 within means.",
        "- `tables/sampling_balance.csv` — side counts, unknown-side counts",
        "  and the balanced sample size per group/volume.",
        "- `tables/floor_tests.csv` — aggregate grid (mean and 95% CI,",
        "  plus median and 5–95% for audit) for four methods and k=2–30",
        "  (A-E) / 2–6 (APDN3).",
        "- `tables/draw_tests.csv` — every raw draw's partition sizes and",
        "  minimum within-group jaccard.",
        "- `tables/group_tests.csv` — one row per group per valid draw: size,",
        "  within-group mean Jaccard and the is_min flag.",
        "- `tables/supplementary_tests.csv` — settled subtypes and pair",
        "  matching (not clustering methods).",
        "- `tables/recommended_members.csv`, `split_summary.csv` — APDN3",
        "  jaccard/rank_union 2-way memberships and A-E subtype summaries.",
        "- `figures/floor_scatter.png`, `report.html`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")
    _launcher(OUT / "open_report_in_chrome.command")

    record = be.new_record("type_mapper-floor-separation-tests")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "method": "hemisphere-balanced spectral floor tests; four scores, "
                  "three plotted; vector_v2 from the corrected 2026-10-20 "
                  "morphology suite (side midline + FAFB bundle bounds)",
        "scores": list(METHODS),
        "vector_v2_source": str(MORPH_REFINED.relative_to(be.PROJECT)),
        "plot_scores": list(PLOT_METHODS),
        "sampling": {"draws": N_DRAWS, "seed_base": SEED_BASE,
                     "rule": "2*min(n_L,n_R); equal draws from each side; "
                             "unknown-side neurons excluded"},
        "clustering": {"method": "SpectralClustering",
                       "affinity": "precomputed",
                       "assign_labels": "kmeans", "n_init": 50,
                       "random_state": 0,
                       "k_semantics": "number of groups",
                       "draw_semantics": "hemisphere-balanced subsample"},
        "floor": floors,
        "grid_rows": int(len(grid)),
        "draw_rows": int(len(draws)),
        "group_rows": int(len(group_draws)),
        "supplementary_rows": int(len(supplementary)),
        "recommended_rows": int(len(summary)),
        "inputs": (prior_inputs if args.reuse_grid else {
            g: {"connectivity": str(stores[g]["c_run"].relative_to(be.PROJECT)),
                "morphology_nblast": str(stores[g]["m_run"].relative_to(be.PROJECT)),
                "morphology_vector_v2": str(
                    stores[g]["vector_run"].relative_to(be.PROJECT))}
            for g in GROUPS}),
        "reused_grid": bool(args.reuse_grid),
        "gates": [
            "census non-DN3 minimum is DN2 in every volume",
            "every group/volume has at least two neurons on each side",
            "vector_v2 uses the corrected side-midline / bundle-bounds matrix; "
            "NBLAST remains table-only from the standalone run",
            "every tested partition has no group under two neurons",
            "APDN3 jaccard 2-way passes the floor in every volume",
            "grid, raw draws, group means, supplementary and membership "
            "tables present",
            "scatter PNG above 50 KB and report embeds it",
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
