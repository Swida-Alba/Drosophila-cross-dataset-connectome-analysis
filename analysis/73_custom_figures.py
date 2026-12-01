#!/usr/bin/env python
"""73 — custom figures under data/profiling_and_comparison/figures.

Question
    Three custom versions of existing results:
      1. the floor scatter, with every method present at every k, plus an
         additive raw-draw swarm copy (s=2 points, mean markers kept);
      2. per-dataset Jaccard of the 21 clock types (type average of bodyIds),
         in docs/type_order.md order with APDN3/l-CPDN3 swapped, no clustering,
         a solid frame around APDN3 + s-CPDN3A-E and an embedded bodyId-level
         expansion;
      3. bodyId Jaccard of APDN3 + s-CPDN3A-E, globally ordered by type name
         with within-type clustering, per type.

Why the original floor scatter had gaps
    The original grid skipped a (method, k, draw) whenever spectral clustering
    produced a group with fewer than two neurons. A singleton has no within
    pair, so the minimum within-group Jaccard is undefined. For this custom
    version every failing partition is repaired: the most similar donor
    neuron (or the donor outlier for an empty group) is moved into the small
    group until every group has at least two neurons. n is always at least 2k
    here, so the repair is feasible. Filled draws are flagged in the raw table;
    the original floor-test data is untouched.

Inputs
    `…/standalone_type_comparisons/floor_separation_tests/tables/` (the
    original test grid, used only for the filled/missing-draw flags)
    `…/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/` — the live
    21-type connectivity profiling results
    `…/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…/` — the live
    21-type morphology suite (vector_v2, NBLAST). The vector_v2 source is the
    corrected 2026-10-20 suite: the 2026-10-21 clock-midline override
    generation predates DROCAT 466f3388 and inflated FAFB (overall mean 0.412
    vs 0.170; same-side 0.754 vs 0.573), measured in
    `records/2026-10-29_scpdn3-group-schemes-intertype/`. It stays on disk as
    history but is excluded from the vector_v2 source selection;
    `--morph-run` points at another suite explicitly.
    The six-label bodyId matrix is a subset of the 21-type profiling matrix;
    no standalone group run and no new connectivity run is used.

Outputs
    `data/profiling_and_comparison/figures/`
        `floor_scatter/{floor_scatter.png,floor_scatter.svg,
          floor_scatter_swarm.png,floor_scatter_swarm.svg,
          floor_scatter_group_swarm.png,floor_scatter_group_swarm.svg,
          floor_scatter_group_mean.png,floor_scatter_group_mean.svg,
          floor_scatter_group_violin.png,floor_scatter_group_violin.svg,
          floor_scatter_group_violin_hierarchical.png,
          floor_scatter_group_violin_hierarchical.svg,
          floor_scatter_group_violin_nosample.png,
          floor_scatter_group_violin_nosample.svg,
          floor_tests_filled.csv,draw_tests_filled.csv,
          group_tests_filled.csv,group_mean_tests_filled.csv,
          group_mean_draws_filled.csv,group_tests_hierarchical.csv,
          group_tests_nosample.csv}`
        `jaccard_21types/{jaccard_21types_<VOL>_heatmap.html,
          <VOL>_type_avg_jaccard.csv}`
        `bodyid_jaccard_apdn3_cpdn3ae/{bodyid_jaccard_<VOL>_heatmap.html,
          <VOL>_bodyid_jaccard_ordered.csv,<VOL>_bodyid_order.csv,
          zero_fractions.csv,profiling_parameters.json}`
        `bodyid_vector_v2_apdn3_cpdn3ae/{
          bodyid_vector_v2_<VOL>_heatmap.html,
          <VOL>_bodyid_vector_v2_ordered.csv,<VOL>_bodyid_order.csv,
          morphology_parameters.json}`
        `report.html`, `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-custom-figures/record.md`, manifest, provenance.

Run modes
    The default runs all four stages (`floor`, `types`, `bodyid`, `vector`)
    and then rebuilds the report/manifest. `--stages types` (or
    `bodyid`/`floor`/`vector`)
    regenerates only that stage; the report always rebuilds. `--reuse-floor`
    reads the stored filled floor tables and redraws the floor views without
    the fill or a table rewrite. Outputs are written in place — the folder is
    never wiped, so untouched files keep their bytes.

Gates — refuse rather than publish
    The filled floor table has ten draws and every method for every k; every
    group has at least two neurons; the filled group table covers every group
    of every draw; the group, group-mean, spectral, hierarchical and
    no-sampling violin PNGs are above 50 KB; the hierarchical and no-sampling
    tables have one row per group; the
    21-type matrices are 21x21 with APDN3/l-CPDN3 swapped
    from the documented order and a frame spanning the six
    APDN3 + s-CPDN3A-E types, with the bodyId expansion embedded; the bodyId
    matrices are the profiling subset and contain all six labels; every
    heatmap HTML is above the hollow-page floor and carries the requested
    order; the report and README exist.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import itertools
import json
import re
import shutil
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg.vispath import (VisConnMatInteractive,  # noqa: E402
                                 heatmap_margins)
from comparison.report_kit import REPORT_POSITIVE_COLORSCALE  # noqa: E402
from scipy.stats import t as t_dist  # noqa: E402
from scipy.cluster.hierarchy import cut_tree, leaves_list, linkage  # noqa: E402
from scipy.spatial.distance import squareform  # noqa: E402

BASE = be.PROJECT / "data" / "profiling_and_comparison"
FIGS = BASE / "figures"
FLOOR = BASE / "standalone_type_comparisons" / "floor_separation_tests"
TYPE_RUN = next(BASE.glob("profiling_MCNS_FAFB_BANC_5th-LNv_etc_*"))
def _run_stamp(path: Path) -> str:
    """The trailing ``YYYYMMDD_HHMMSS`` stamp of a morphology run folder."""
    return "_".join(path.name.split("_")[-2:])


def _complete_morph_run(filename: str, exclude: tuple[str, ...] = ()):
    """Newest morphology run carrying the file for all three volumes."""
    runs = []
    for p in BASE.glob("morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_*"):
        if _run_stamp(p) in exclude:
            continue
        if all((p / "intra_dataset" / v / "bodyid_level" / filename).is_file()
               for v in ("MCNS", "FAFB", "BANCv888")):
            runs.append(p)
    if not runs:
        raise SystemExit(f"[73] no morphology run carries {filename} for all "
                         "three volumes")
    return max(runs, key=lambda p: p.stat().st_mtime)


# The 2026-10-21 clock-midline override suite (531,828 nm) predates DROCAT
# 466f3388: rows vectorized on the previous plane were reused and on-demand
# rows skipped the explicit reflect side, so its FAFB values are inflated
# (records/2026-10-29_scpdn3-group-schemes-intertype/record.md: overall mean
# 0.412 vs 0.170 on the corrected suite, same-side 0.754 vs 0.573). Never
# select it for the vector_v2 source; it remains on disk as history.
SUPERSEDED_VECTOR_SUITES = ("20261021_161936",)
MORPH_RUN = _complete_morph_run("bodyid_similarity_vector_v2.csv",
                                exclude=SUPERSEDED_VECTOR_SUITES)


def _resolve_morph_run(value: str) -> Path:
    """A morphology run by path or trailing stamp, gated for all volumes."""
    cand = Path(value).expanduser()
    if cand.is_dir():
        run = cand.resolve()
    else:
        hits = sorted(BASE.glob(f"morphology_comparison_*_{value}"))
        if len(hits) != 1:
            fail(f"--morph-run {value!r} matched {len(hits)} runs")
        run = hits[0]
    missing = [v for v in ("MCNS", "FAFB", "BANCv888")
               if not (run / "intra_dataset" / v / "bodyid_level"
                       / "bodyid_similarity_vector_v2.csv").is_file()]
    if missing:
        fail(f"--morph-run {run.name} lacks vector_v2 for {missing}")
    return run
# The corrected suite does not re-emit NBLAST; the last run that does keeps
# the table-only series while vector_v2 comes from the refined matrix.
MORPH_NBLAST_RUN = _complete_morph_run("bodyid_similarity_nblast.csv")
LABEL_MAP = (be.PROJECT / "data" / "clock_validated_expanded"
             / "LabelMapper_clock_FAFB-MCNS-BANC.json")
GROUPS = ["APDN3", "s-CPDN3A-E"]
COMBINED_LABELS = ["APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
                   "s-CPDN3D", "s-CPDN3E"]
# The floor hierarchical sensitivity uses a metric-specific linkage: complete
# linkage for the non-Euclidean Jaccard and rank-union distances, Ward for
# vector_v2's whitened cosine (1 − cosine is proportional to squared Euclidean).
# The within-type heatmap row order is a display rule and stays average; it is
# not the floor sensitivity clustering.
LINKAGE_BY_METHOD = {"jaccard": "complete", "rank_union": "complete",
                     "vector_v2": "ward"}
HEATMAP_ORDER_LINKAGE = "average"
VOLUMES = [("male-cns:v1.0", "male-cns_v1_0", "MCNS"),
           ("flywire_FAFB_v783", "flywire_FAFB_v783", "FAFB"),
           ("banc_v888", "banc_v888", "BANCv888")]
MIN_HTML_BYTES = 200_000


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


p71 = _load("p71_for73", "71_floor_separation_tests.py")
p04 = _load("p04_for73", "04_export_clock_profiles.py")
JACCARD_RED = REPORT_POSITIVE_COLORSCALE[-1][1]
# Two-point white -> Jaccard red; the inter-dataset page keeps the metric's
# red endpoint but drops the source page's intermediate stops.
INTER_DATASET_SCALE = ((0.0, "#FFFFFF"), (1.0, JACCARD_RED))
INTER_DATASET_PAIRS = (
    ("MCNS vs FAFB", "male-cns:v1.0 vs flywire_FAFB_v783"),
    ("MCNS vs BANC", "male-cns:v1.0 vs banc_v888"),
    ("FAFB vs BANC", "flywire_FAFB_v783 vs banc_v888"),
)


def _blend_linear(hex_a: str, hex_b: str, w: float) -> str:
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    def srgb(v):
        return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055

    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [srgb((1 - w) * lin(x) + w * lin(y)) for x, y in zip(a, b)]
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in mixed)


def _type_order() -> list[str]:
    text = (be.PROJECT / "docs" / "type_order.md").read_text(encoding="utf-8")
    order = re.findall(r"^\|\s*\d+\s*\|\s*`([^`]+)`", text, re.M)
    if len(order) != 21:
        fail(f"type_order.md yielded {len(order)} types, expected 21")
    return order


def _repair(ann: np.ndarray, J: np.ndarray, k: int) -> np.ndarray:
    ann = np.asarray(ann).copy()
    while True:
        sizes = np.array([int((ann == g).sum()) for g in range(k)])
        if sizes.min() >= 2:
            return ann
        g = int(np.argmin(sizes))
        donors = [h for h in range(k) if sizes[h] > 2]
        if not donors:
            fail(f"cannot repair k={k}: no group has more than two donors")
        h = max(donors, key=lambda x: sizes[x])
        donor = np.where(ann == h)[0]
        if sizes[g] == 1:
            target = int(np.where(ann == g)[0][0])
            pick = int(donor[np.argmax(J[target, donor])])
        else:
            means = np.array([J[i, donor].mean() for i in donor])
            pick = int(donor[np.argmin(means)])
        ann[pick] = g


def _profiling_store(group: str, maps: dict) -> dict:
    """BodyId matrices subset from the live 21-type profiling results.

    Connectivity comes from the 21-type profiling run; vector_v2 from the
    corrected 2026-10-20 morphology suite and NBLAST from the last run that
    emits it (table-only). No standalone group run is read for vector_v2.
    """
    out = {}
    for dataset, safe, abbrev in VOLUMES:
        j = pd.read_csv(TYPE_RUN / "intra_dataset" / safe / "results"
                        / "bodyid_similarity_jaccard_overall.csv", index_col=0)
        r = pd.read_csv(TYPE_RUN / "intra_dataset" / safe / "results"
                        / "bodyid_similarity_rank_corr_union_overall.csv",
                        index_col=0)
        m = pd.read_csv(MORPH_RUN / "intra_dataset" / abbrev / "bodyid_level"
                        / "bodyid_similarity_vector_v2.csv", index_col=0)
        n = pd.read_csv(MORPH_NBLAST_RUN / "intra_dataset" / abbrev
                        / "bodyid_level" / "bodyid_similarity_nblast.csv",
                        index_col=0)
        info_all = {str(i): p71._axis_info(i) for i in j.index}
        if group == "APDN3":
            want = [i for i in j.index if info_all[str(i)]["settled"] == "APDN3"]
        else:
            want = [i for i in j.index if info_all[str(i)]["settled"]
                    in {"s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
                        "s-CPDN3E"}]
        v2_by_id = {p71._body_id(i): i for i in m.index}
        nb_by_id = {p71._body_id(i): i for i in n.index}
        common = [i for i in want if p71._body_id(i) in v2_by_id]
        v2_axes = [v2_by_id[p71._body_id(i)] for i in common]
        nb_axes = [nb_by_id.get(p71._body_id(i)) for i in common]
        if any(a is None for a in nb_axes):
            fail(f"{group}/{dataset}: bodyIds absent from the NBLAST matrix")
        mats = {
            "jaccard": j.loc[common, common].to_numpy(float),
            "rank_union": r.loc[common, common].to_numpy(float),
            "vector_v2": m.loc[v2_axes, v2_axes].to_numpy(float),
            "nblast": n.loc[nb_axes, nb_axes].to_numpy(float),
        }
        for key, mat in mats.items():
            if not np.isfinite(mat).all():
                fail(f"{group}/{dataset}/{key}: non-finite value")
            if not np.allclose(mat, mat.T, atol=1e-9):
                fail(f"{group}/{dataset}/{key}: not symmetric")
        info = [p71._axis_info(i) for i in common]
        for item in info:
            item["side"] = p71._side_of(dataset, item, maps)
        out[dataset] = {"info": info, "mats": mats}
    return {"data": out}


def _nosample_groups() -> pd.DataFrame:
    """One spectral clustering per method/k on the full group (no draws).

    For NBLAST, affinities between known opposite sides are zeroed before
    clustering: NBLAST matches raw skeletons without mirroring, so mirrored
    arbors score at chance and the backend excludes contralateral pairs from
    its type means. The reported group value remains Jaccard.
    """
    maps = p71._side_maps()
    stores = {g: _profiling_store(g, maps) for g in GROUPS}
    rows = []
    for group in GROUPS:
        ks = range(2, 7) if group == "APDN3" else range(2, 31)
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group]["data"][dataset]
            info, mats = data["info"], data["mats"]
            sides = [item["side"] for item in info]
            J = mats["jaccard"]
            affinities = p71._affinities(mats)
            for method, (key, _color, _marker) in p71.METHODS.items():
                aff = affinities[key].copy()
                if method == "NBLAST":
                    n = len(sides)
                    for i in range(n):
                        if sides[i] not in ("L", "R"):
                            continue
                        for j in range(i + 1, n):
                            if (sides[j] in ("L", "R")
                                    and sides[i] != sides[j]):
                                aff[i, j] = aff[j, i] = 0.0
                for k in ks:
                    ann = p71._spectral(aff, k)
                    ann = _repair(ann, J, k)
                    stats = p71._partition_stats(J, ann)
                    if stats["min_size"] < 2:
                        fail(f"nosample {group}/{dataset}/{method}/k={k}: "
                             "repair left a group under two neurons")
                    sizes = json.loads(stats["sizes"])
                    for group_index, (size, value) in enumerate(
                            zip(sizes, stats["within"])):
                        rows.append({
                            "group": group, "dataset": dataset,
                            "method": method, "k": k,
                            "group_index": group_index, "n": int(size),
                            "within_jaccard": float(value),
                            "is_min": bool(abs(float(value)
                                               - stats["min_within"]) < 1e-12),
                            "nb_contra_excluded": method == "NBLAST"})
    return pd.DataFrame(rows)


def _hierarchical_groups() -> pd.DataFrame:
    """Average-linkage cuts on 1 - affinity, one per draw and k.

    Sensitivity view for the classification-side reading of the groups.
    Repair follows the spectral draws so the violins are comparable.
    """
    maps = p71._side_maps()
    stores = {g: _profiling_store(g, maps) for g in GROUPS}
    rows = []
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group]["data"][dataset]
            info, mats = data["info"], data["mats"]
            affinities = p71._affinities(mats)
            for d in range(p71.N_DRAWS):
                rng = np.random.default_rng(np.random.SeedSequence(
                    [p71.SEED_BASE, d, p71.GROUPS.index(group),
                     [v[0] for v in p71.VOLUMES].index(dataset)]))
                idx, _l, _r, _u = p71._balanced_indices(info, rng)
                J = mats["jaccard"][np.ix_(idx, idx)]
                for method in p71.PLOT_METHODS:
                    key = p71.METHODS[method][0]
                    A = affinities[key][np.ix_(idx, idx)]
                    A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
                    np.fill_diagonal(A, 1.0)
                    D = 1.0 - A
                    np.fill_diagonal(D, 0.0)
                    Z = linkage(squareform(D, checks=False),
                                method=LINKAGE_BY_METHOD[method])
                    for k in p71.K_RANGE[group]:
                        ann = cut_tree(Z, n_clusters=k).ravel().astype(int)
                        if len(np.unique(ann)) != k:
                            fail(f"hierarchical {group}/{dataset}/{method}/"
                                 f"k={k}/d={d}: cut returned "
                                 f"{len(np.unique(ann))} groups")
                        raw_min = int(np.bincount(ann).min())
                        ann = _repair(ann, J, k)
                        stats = p71._partition_stats(J, ann)
                        if stats["min_size"] < 2:
                            fail(f"hierarchical {group}/{dataset}/{method}/"
                                 f"k={k}/d={d}: repair left a group under "
                                 "two neurons")
                        sizes = json.loads(stats["sizes"])
                        for group_index, (size, value) in enumerate(
                                zip(sizes, stats["within"])):
                            rows.append({
                                "group": group, "dataset": dataset,
                                "method": method, "k": k, "draw": d,
                                "group_index": group_index, "n": int(size),
                                "within_jaccard": float(value),
                                "is_min": bool(abs(float(value)
                                                   - stats["min_within"])
                                               < 1e-12),
                                "repaired": raw_min < 2})
    return pd.DataFrame(rows)


def _hierarchical_nosample_groups() -> pd.DataFrame:
    """One hierarchical cut per method/k on the full group (no draws).

    Complete linkage for jaccard/rank_union, Ward for vector_v2. The
    reported value is the group's within-group Jaccard, so the direct
    per-group values need no resampling or draw averaging.
    """
    maps = p71._side_maps()
    stores = {g: _profiling_store(g, maps) for g in GROUPS}
    rows = []
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group]["data"][dataset]
            info, mats = data["info"], data["mats"]
            J = mats["jaccard"]
            affinities = p71._affinities(mats)
            for method in p71.PLOT_METHODS:
                key = p71.METHODS[method][0]
                A = affinities[key]
                A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
                np.fill_diagonal(A, 1.0)
                D = 1.0 - A
                np.fill_diagonal(D, 0.0)
                Z = linkage(squareform(D, checks=False),
                            method=LINKAGE_BY_METHOD[method])
                for k in p71.K_RANGE[group]:
                    ann = cut_tree(Z, n_clusters=k).ravel().astype(int)
                    if len(np.unique(ann)) != k:
                        fail(f"hierarchical-nosample {group}/{dataset}/"
                             f"{method}/k={k}: cut returned "
                             f"{len(np.unique(ann))} groups")
                    raw_min = int(np.bincount(ann).min())
                    ann = _repair(ann, J, k)
                    stats = p71._partition_stats(J, ann)
                    if stats["min_size"] < 2:
                        fail(f"hierarchical-nosample {group}/{dataset}/"
                             f"{method}/k={k}: repair left a group under two")
                    sizes = json.loads(stats["sizes"])
                    for group_index, (size, value) in enumerate(
                            zip(sizes, stats["within"])):
                        rows.append({
                            "group": group, "dataset": dataset,
                            "method": method, "k": k,
                            "group_index": group_index, "n": int(size),
                            "within_jaccard": float(value),
                            "is_min": bool(abs(float(value)
                                               - stats["min_within"]) < 1e-12),
                            "repaired": raw_min < 2})
    return pd.DataFrame(rows)


def _hier_nosample_table(floor_dir: Path, reuse: bool) -> pd.DataFrame:
    path = floor_dir / "group_tests_hierarchical_nosample.csv"
    if reuse and path.is_file():
        return pd.read_csv(path)
    frame = _hierarchical_nosample_groups()
    frame.to_csv(path, index=False)
    return frame


def _fill_floor() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    floor = pd.read_csv(FLOOR / "tables" / "floor_definition.csv")
    draws = pd.read_csv(FLOOR / "tables" / "draw_tests.csv")
    maps = p71._side_maps()
    stores = {g: _profiling_store(g, maps) for g in GROUPS}
    have = {(r.group, r.dataset, r.method, int(r.k), int(r.draw))
            for r in draws.itertuples()}
    added, repaired = [], 0
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group]["data"][dataset]
            info, mats = data["info"], data["mats"]
            aff = p71._affinities(mats)
            for d in range(p71.N_DRAWS):
                rng = np.random.default_rng(
                    np.random.SeedSequence(
                        [p71.SEED_BASE, d, p71.GROUPS.index(group),
                         [v[0] for v in p71.VOLUMES].index(dataset)]))
                idx, _l, _r, _u = p71._balanced_indices(info, rng)
                J = mats["jaccard"][np.ix_(idx, idx)]
                sub = {key: value[np.ix_(idx, idx)]
                       for key, value in aff.items()}
                for method, (key, _color, _marker) in p71.METHODS.items():
                    for k in p71.K_RANGE[group]:
                        if (group, dataset, method, k, d) in have:
                            continue
                        ann = p71._spectral(sub[key], k)
                        ann = _repair(ann, J, k)
                        stats = p71._partition_stats(J, ann)
                        if stats["min_size"] < 2:
                            fail(f"{group}/{dataset}/{method}/k={k}/d={d}: "
                                 "repair left a group under two neurons")
                        added.append({
                            "group": group, "dataset": dataset,
                            "method": method, "k": k, "draw": d, "n": len(idx),
                            "sizes": stats["sizes"],
                            "group_within": json.dumps(stats["within"]),
                            "min_size": stats["min_size"],
                            "min_within": stats["min_within"],
                            "floor": float(floor[floor.dataset == dataset]
                                           ["within_mean"].iloc[0]),
                            "passes_floor": bool(stats["min_within"] >=
                                                 float(floor[floor.dataset == dataset]
                                                       ["within_mean"].iloc[0])),
                            "filled": True,
                        })
                        repaired += 1
    all_draws = pd.concat([draws.assign(filled=False),
                           pd.DataFrame(added)], ignore_index=True)
    if "group_within" not in all_draws.columns:
        fail("draw_tests.csv has no group_within column; rerun 71 first")
    group_rows = []
    for row in all_draws.itertuples():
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
                "is_min": bool(abs(float(value) - row.min_within) < 1e-12),
                "filled": bool(row.filled)})
    group_draws = pd.DataFrame(group_rows)
    # aggregate: every group/dataset/method/k now has all draws
    agg = all_draws.groupby(["group", "dataset", "method", "k"],
                            as_index=False).agg(
        draws=("draw", "nunique"),
        mean_min_within=("min_within", "mean"),
        sd_min_within=("min_within", lambda x: float(np.std(x, ddof=1))),
        median_min_within=("min_within", "median"),
        p05_min_within=("min_within", lambda x: float(np.percentile(x, 5))),
        p95_min_within=("min_within", lambda x: float(np.percentile(x, 95))),
        median_min_size=("min_size", "median"),
        filled_draws=("filled", "sum"))
    crit = t_dist.ppf(0.975, agg["draws"] - 1)
    agg["ci95_low"] = (agg["mean_min_within"]
                       - crit * agg["sd_min_within"] / np.sqrt(agg["draws"]))
    agg["ci95_high"] = (agg["mean_min_within"]
                        + crit * agg["sd_min_within"] / np.sqrt(agg["draws"]))
    reps = []
    for keys, grp in all_draws.groupby(["group", "dataset", "method", "k"]):
        mean = grp["min_within"].mean()
        row = grp.iloc[(grp["min_within"] - mean).abs().argmin()]
        reps.append({"group": keys[0], "dataset": keys[1],
                     "method": keys[2], "k": keys[3],
                     "sizes": row["sizes"],
                     "floor": float(row["floor"])})
    agg = agg.merge(pd.DataFrame(reps),
                    on=["group", "dataset", "method", "k"])
    agg["passes_floor"] = agg["mean_min_within"] >= agg["floor"]
    agg["passes_floor_ci_low"] = agg["ci95_low"] >= agg["floor"]
    agg["passes_floor_p05"] = agg["p05_min_within"] >= agg["floor"]
    expected = sum(len(p71.K_RANGE[g]) * len(VOLUMES) * len(p71.METHODS)
                   * p71.N_DRAWS for g in GROUPS)
    if len(all_draws) != expected:
        fail(f"filled draw table has {len(all_draws)} rows, expected {expected}")
    expected_groups = sum(int(k) for k in all_draws["k"])
    if len(group_draws) != expected_groups:
        fail(f"group table has {len(group_draws)} rows, expected "
             f"{expected_groups}")
    return agg, all_draws, group_draws, {"added_draws": repaired,
                                         "original_draws": len(draws),
                                         "filled_draws": len(all_draws),
                                         "group_rows": len(group_draws)}


def _type_axis_script(row_blocks: list[tuple[str, int, int]],
                      col_blocks: list[tuple[str, int, int]], n: int) -> str:
    def centers_bounds(blocks):
        centers = [start + (count - 1) / 2 for _t, start, count in blocks]
        bounds, at = [], 0
        for _t, _s, count in blocks[:-1]:
            at += count
            bounds.append(at - 0.5)
        return centers, bounds
    xc, xb = centers_bounds(col_blocks)
    yc, yb = centers_bounds(row_blocks)
    import json as _json
    return f"""
<style>
#btn-clustered, #transposeBtn, #clusteringMethodSelect {{
  display: none !important;
}}
</style>
<script>
(function() {{
  const xc = {_json.dumps(xc)}, xb = {_json.dumps(xb)};
  const yc = {_json.dumps(yc)}, yb = {_json.dumps(yb)};
  const xt = {_json.dumps([t for t, _s, _c in col_blocks])};
  const yt = {_json.dumps([t for t, _s, _c in row_blocks])};
  const rb = {_json.dumps([[s, c] for _t, s, c in row_blocks])};
  const cb = {_json.dumps([[s, c] for _t, s, c in col_blocks])};
  const shapes = [];
  for (let i = 0; i < cb.length; i++) {{
    const x0 = cb[i][0] - 0.5, x1 = cb[i][0] + cb[i][1] - 0.5;
    const y0 = rb[i][0] - 0.5, y1 = rb[i][0] + rb[i][1] - 0.5;
    shapes.push({{type:'rect', xref:'x', yref:'y', x0:x0, x1:x1,
                  y0:y0, y1:y1,
                  line:{{color:'rgba(40,40,40,0.45)', width:1, dash:'dot'}},
                  layer:'above'}});
  }}
  const xaxis = {{tickmode:'array', tickvals:xc, ticktext:xt, showticklabels:true,
                  autorange:true,
                  tickangle:-90, ticks:'', ticklen:0, tickcolor:'#333',
                  tickfont:{{size:11}},
                  minor:{{tickvals:xb, ticks:'outside', ticklen:8,
                          tickcolor:'#333', showgrid:false}}}};
  const yaxis = {{tickmode:'array', tickvals:yc, ticktext:yt, showticklabels:true,
                  autorange:'reversed',
                  ticks:'', ticklen:0, tickcolor:'#333',
                  tickfont:{{size:11}},
                  minor:{{tickvals:yb, ticks:'outside', ticklen:8,
                          tickcolor:'#333', showgrid:false}}}};
  let labelsVisible = true;
  function applyTypeAxis() {{
    const gd = document.querySelector('.js-plotly-plot');
    if (!gd || !gd._fullLayout) return false;
    const locked = (typeof squareCellsLocked === 'undefined')
      ? true : squareCellsLocked;
    const xax = Object.assign({{}}, xaxis, {{showticklabels:labelsVisible}});
    const yax = Object.assign({{}}, yaxis, {{showticklabels:labelsVisible}});
    if (locked) {{
      xax.scaleanchor = 'y';
      xax.scaleratio = 1;
      yax.constrain = 'domain';
    }}
    Plotly.relayout(gd, {{xaxis:xax, yaxis:yax, shapes:shapes}});
    window.__typeAxisApplied = true;
    return true;
  }}
  window.__applyTypeAxis = applyTypeAxis;
  function wireLabelToggle() {{
    const btn = document.getElementById('toggleLabelsBtn');
    if (!btn || btn.dataset.typeAxisWired) return;
    const clone = btn.cloneNode(true);
    clone.removeAttribute('onclick');
    clone.dataset.typeAxisWired = '1';
    btn.parentNode.replaceChild(clone, btn);
    clone.textContent = '🏷️ Hide Labels';
    clone.addEventListener('click', function(e) {{
      e.preventDefault();
      e.stopImmediatePropagation();
      labelsVisible = !labelsVisible;
      applyTypeAxis();
      clone.textContent = labelsVisible ? '🏷️ Hide Labels' : '🏷️ Show Labels';
    }});
  }}
  function wireSquareCells() {{
    const btn = document.getElementById('squareCellsBtn');
    if (!btn || btn.dataset.typeAxisWired) return;
    btn.dataset.typeAxisWired = '1';
    btn.addEventListener('click', function() {{
      [0, 50, 200, 600].forEach(function(t) {{
        setTimeout(applyTypeAxis, t);
      }});
    }});
  }}
  window.addEventListener('load', function() {{
    [200, 500, 1000, 2000, 4000, 7000].forEach(function(t) {{
      setTimeout(function() {{
        applyTypeAxis();
        wireLabelToggle();
        wireSquareCells();
      }}, t);
    }});
  }});
}})();
</script>
"""


def _plot_swarm(draws: pd.DataFrame, grid: pd.DataFrame, floor: pd.DataFrame,
                png_path: Path, svg_path: Path):
    """Raw ten-draw points (s=2) with the current mean markers overlaid."""
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    group_idx = {g: i for i, g in enumerate(GROUPS)}
    dataset_idx = {v[0]: i for i, v in enumerate(VOLUMES)}
    method_idx = {m: i for i, m in enumerate(p71.PLOT_METHODS)}
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, _abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here_draws = draws[(draws["group"] == group)
                               & (draws["dataset"] == dataset)]
            here_grid = grid[(grid["group"] == group)
                             & (grid["dataset"] == dataset)]
            floor_value = float(floor[floor.dataset == dataset]
                                ["within_mean"].iloc[0])
            ax.axhspan(floor_value, 1.0, color="#2ca02c", alpha=0.05)
            ax.axhline(floor_value, color="#222222", ls="--", lw=1.0)
            for method in p71.PLOT_METHODS:
                _key, color, marker = p71.METHODS[method]
                part = here_draws[here_draws["method"] == method]
                face = to_rgba(color, 0.6)
                for k, cell in part.groupby("k"):
                    vals = np.sort(cell["min_within"].to_numpy(float))
                    n = len(vals)
                    offsets = (np.linspace(-0.18, 0.18, n)
                               if n > 1 else np.zeros(1))
                    seed = (p71.SEED_BASE + group_idx[group] * 100003
                            + dataset_idx[dataset] * 1009
                            + method_idx[method] * 101 + int(k) * 7) % (2 ** 32)
                    offsets = np.random.default_rng(seed).permutation(offsets)
                    ax.scatter(np.full(n, k) + offsets, vals, s=2.0,
                               marker=marker, facecolors=face,
                               edgecolors=color, linewidths=0.3, zorder=3)
                means = here_grid[here_grid["method"] == method].sort_values("k")
                marker_size = 10.0 if group == "s-CPDN3A-E" else 22.0
                ax.scatter(means["k"], means["mean_min_within"],
                           s=marker_size, marker=marker, facecolors=face,
                           edgecolors=color, linewidths=0.7, zorder=5,
                           label=method)
            ax.set_title(f"{dataset} · floor {floor_value:.3f}", fontsize=10)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("minimum within-group jaccard "
                              "(draws s=2; mean marker)")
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
                    hit = here_grid[(here_grid.method == method)
                                    & (here_grid.k == k)]
                    if not hit.empty:
                        ax.annotate(
                            text,
                            (k, float(hit["mean_min_within"].iloc[0])),
                            textcoords="offset points", xytext=offset,
                            fontsize=7, color=p71.METHODS[method][1])
            else:
                ax.text(0.02, 0.96,
                        "no method's mean clears the floor at k≤30",
                        transform=ax.transAxes, ha="left", va="top",
                        fontsize=7, color="#444444")
    handles = [Line2D([0], [0], color=p71.METHODS[name][1],
                      marker=p71.METHODS[name][2], ls=" ",
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor=p71.METHODS[name][1], label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], marker="o", color="none",
                          markerfacecolor="#555555",
                          markeredgecolor="#555555", markersize=3,
                          label="10 draws (s=2)"))
    handles.append(Line2D([0], [0], color="#222222", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=5,
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top) and s-CPDN3A-E (bottom): raw draws (s=2) and "
                 "mean minimum within-group jaccard", fontsize=12)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def _frame_script(start: int, count: int) -> str:
    """Solid frame around one contiguous diagonal type block."""
    import json as _json
    frame = {
        "type": "rect", "xref": "x", "yref": "y",
        "x0": start - 0.5, "x1": start + count - 0.5,
        "y0": start - 0.5, "y1": start + count - 0.5,
        "line": {"color": "rgba(40,40,40,0.45)", "width": 1, "dash": "solid"},
        "layer": "above",
    }
    return f"""
<style>
#btn-clustered, #transposeBtn, #clusteringMethodSelect, #orderPanel {{
  display: none !important;
}}
</style>
<script>
(function() {{
  const frame = {_json.dumps(frame)};
  function applyFrame() {{
    const gd = document.querySelector('.js-plotly-plot');
    if (!gd || !gd._fullLayout) return false;
    Plotly.relayout(gd, {{shapes:[frame]}});
    window.__typeFrameApplied = true;
    return true;
  }}
  window.__applyTypeFrame = applyFrame;
  function wire() {{
    ['squareCellsBtn', 'toggleCellValuesBtn'].forEach(function(id) {{
      const btn = document.getElementById(id);
      if (!btn || btn.dataset.typeFrameWired) return;
      btn.dataset.typeFrameWired = '1';
      btn.addEventListener('click', function() {{
        [0, 50, 200, 600].forEach(function(t) {{
          setTimeout(applyFrame, t);
        }});
      }});
    }});
  }}
  window.addEventListener('load', function() {{
    [200, 500, 1000, 2000, 4000, 7000].forEach(function(t) {{
      setTimeout(function() {{ applyFrame(); wire(); }}, t);
    }});
  }});
}})();
</script>
"""


def _expansion_html(abbrev: str) -> str:
    href = ("../bodyid_jaccard_apdn3_cpdn3ae/"
            f"bodyid_jaccard_{abbrev}_heatmap.html")
    return f"""
<section style="max-width:1280px;margin:30px auto 60px;padding:0 22px;
font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
color:#1d2733">
  <h2 style="font-size:22px;border-bottom:1px solid #d8dee8;
padding-bottom:6px">APDN3 + s-CPDN3A-E — bodyId-level expansion</h2>
  <p style="color:#5b6b7f;font-size:13px">The solid frame on the 21-type
matrix marks this block. The panel below is the bodyId-level Jaccard
sub-matrix (APDN3 + s-CPDN3A-E) with within-type clustering;
<a href="{href}">open the full bodyId page</a>.</p>
  <iframe src="{href}" title="APDN3 + s-CPDN3A-E bodyId-level expansion"
loading="lazy" style="width:100%;height:1300px;border:1px solid #d8dee8;
border-radius:6px;background:#fff"></iframe>
</section>
"""


def _plot_group_swarm(group_draws: pd.DataFrame, grid: pd.DataFrame,
                      floor: pd.DataFrame, png_path: Path, svg_path: Path):
    """All k group means as small points, with the per-draw minima ringed."""
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    group_idx = {g: i for i, g in enumerate(GROUPS)}
    dataset_idx = {v[0]: i for i, v in enumerate(VOLUMES)}
    method_idx = {m: i for i, m in enumerate(p71.PLOT_METHODS)}
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, _abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here_groups = group_draws[(group_draws["group"] == group)
                                      & (group_draws["dataset"] == dataset)]
            here_grid = grid[(grid["group"] == group)
                             & (grid["dataset"] == dataset)]
            floor_value = float(floor[floor.dataset == dataset]
                                ["within_mean"].iloc[0])
            ax.axhspan(floor_value, 1.0, color="#2ca02c", alpha=0.05)
            ax.axhline(floor_value, color="#222222", ls="--", lw=1.0)
            for method in p71.PLOT_METHODS:
                _key, color, marker = p71.METHODS[method]
                part = here_groups[here_groups["method"] == method]
                face = to_rgba(color, 0.6)
                base = (method_idx[method]
                        - (len(p71.PLOT_METHODS) - 1) / 2) * 0.08
                for k, cell in part.groupby("k"):
                    values = cell["within_jaccard"].to_numpy(float)
                    n = len(values)
                    seed = (p71.SEED_BASE + group_idx[group] * 100003
                            + dataset_idx[dataset] * 1009
                            + method_idx[method] * 101 + int(k) * 7) % (2 ** 32)
                    jitter = np.random.default_rng(seed).uniform(-0.06, 0.06, n)
                    ax.scatter(np.full(n, float(k)) + base + jitter, values,
                               s=2.0, marker=marker, facecolors=face,
                               edgecolors=color, linewidths=0.2, zorder=3)
                    mask = cell["is_min"].to_numpy(bool)
                    if mask.any():
                        ax.scatter(
                            np.full(int(mask.sum()), float(k)) + base
                            + jitter[mask],
                            values[mask],
                            s=8.0, marker="o", facecolors="none",
                            edgecolors="#222222", linewidths=0.4, zorder=4)
                means = here_grid[here_grid["method"] == method].sort_values("k")
                marker_size = 10.0 if group == "s-CPDN3A-E" else 22.0
                ax.scatter(means["k"], means["mean_min_within"],
                           s=marker_size, marker=marker, facecolors=face,
                           edgecolors=color, linewidths=0.7, zorder=5,
                           label=method)
            ax.set_title(f"{dataset} · floor {floor_value:.3f}", fontsize=10)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("within-group jaccard "
                              "(group means s=2; large = min mean)")
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 30.5))
            ax.set_ylim((0.0, 0.70) if group == "s-CPDN3A-E" else (0.0, 0.80))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
            if group == "s-CPDN3A-E":
                ax.text(0.02, 0.96,
                        "small = all group means; rings = per-draw minima; "
                        "large = their mean",
                        transform=ax.transAxes, ha="left", va="top",
                        fontsize=6.5, color="#444444")
    handles = [Line2D([0], [0], color=p71.METHODS[name][1],
                      marker=p71.METHODS[name][2], ls=" ",
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor=p71.METHODS[name][1], label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], marker="o", color="none",
                          markerfacecolor="none", markeredgecolor="#222222",
                          markersize=5, label="per-draw minimum"))
    handles.append(Line2D([0], [0], marker="o", color="none",
                          markerfacecolor="#888888", markeredgecolor="#222222",
                          markersize=6, label="mean of minima"))
    handles.append(Line2D([0], [0], color="#222222", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=6,
               frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top) and s-CPDN3A-E (bottom): all group means "
                 "(s=2) and the per-draw minimum mean", fontsize=12)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def _group_mean_draws(group_draws: pd.DataFrame) -> pd.DataFrame:
    """Per-draw average of the k group means, with group count and fill flag."""
    return group_draws.groupby(
        ["group", "dataset", "method", "k", "draw"], as_index=False
    ).agg(n_groups=("within_jaccard", "size"),
          mean_group_mean=("within_jaccard", "mean"),
          filled=("filled", "any"))


def _group_mean_table(group_draws: pd.DataFrame,
                      floor: pd.DataFrame) -> pd.DataFrame:
    """Per-draw average of the k group means, then mean and 95% CI."""
    per_draw = _group_mean_draws(group_draws)
    agg = per_draw.groupby(["group", "dataset", "method", "k"],
                           as_index=False).agg(
        draws=("draw", "nunique"),
        mean_group_mean=("mean_group_mean", "mean"),
        sd_group_mean=("mean_group_mean",
                       lambda x: float(np.std(x, ddof=1))))
    crit = t_dist.ppf(0.975, agg["draws"] - 1)
    agg["ci95_low"] = (agg["mean_group_mean"]
                       - crit * agg["sd_group_mean"] / np.sqrt(agg["draws"]))
    agg["ci95_high"] = (agg["mean_group_mean"]
                        + crit * agg["sd_group_mean"] / np.sqrt(agg["draws"]))
    agg = agg.merge(floor[["dataset", "within_mean"]], on="dataset")
    agg = agg.rename(columns={"within_mean": "floor"})
    agg["passes_floor"] = agg["mean_group_mean"] >= agg["floor"]
    agg["passes_floor_ci_low"] = agg["ci95_low"] >= agg["floor"]
    return agg


def _plot_group_mean(agg: pd.DataFrame, floor: pd.DataFrame,
                     png_path: Path, svg_path: Path):
    """Mean of the k group means per draw, with a 95% CI across draws."""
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
        for col, (dataset, _safe, _abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = agg[(agg["group"] == group)
                       & (agg["dataset"] == dataset)]
            floor_value = float(floor[floor.dataset == dataset]
                                ["within_mean"].iloc[0])
            ax.axhspan(floor_value, 1.0, color="#2ca02c", alpha=0.05)
            ax.axhline(floor_value, color="#222222", ls="--", lw=1.0)
            for method in p71.PLOT_METHODS:
                _key, color, marker = p71.METHODS[method]
                part = here[here["method"] == method].sort_values("k")
                if part.empty:
                    continue
                face = to_rgba(color, 0.6)
                ax.errorbar(
                    part["k"], part["mean_group_mean"],
                    yerr=[part["mean_group_mean"] - part["ci95_low"],
                          part["ci95_high"] - part["mean_group_mean"]],
                    fmt="none", ecolor=face, elinewidth=0.8, capsize=2.0,
                    capthick=0.8, zorder=1)
                marker_size = 10.0 if group == "s-CPDN3A-E" else 22.0
                ax.scatter(part["k"], part["mean_group_mean"],
                           s=marker_size, marker=marker, facecolors=face,
                           edgecolors=color, linewidths=0.7, zorder=3,
                           label=method)
            ax.set_title(f"{dataset} · floor {floor_value:.3f}", fontsize=10)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("mean group jaccard "
                              "(average of k group means; 95% CI)")
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 30.5))
            ax.set_ylim((0.0, 0.60) if group == "s-CPDN3A-E" else (0.0, 0.80))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
            if group == "s-CPDN3A-E":
                ax.text(0.02, 0.96,
                        "average of the k group means per draw; "
                        "whiskers = 95% CI across draws",
                        transform=ax.transAxes, ha="left", va="top",
                        fontsize=7, color="#444444")
    handles = [Line2D([0], [0], color=p71.METHODS[name][1],
                      marker=p71.METHODS[name][2], ls=" ",
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor=p71.METHODS[name][1], label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#222222", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=4,
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top) and s-CPDN3A-E (bottom): mean of group means "
                 "(95% CI across draws)", fontsize=12)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def _non_dn3_stats() -> dict:
    table = pd.read_csv(FLOOR / "tables" / "non_dn3_within.csv")
    expected = {v[0] for v in VOLUMES}
    if set(table["dataset"]) != expected:
        fail(f"non-DN3 table datasets {set(table['dataset'])} != {expected}")
    stats = table.groupby("dataset")["within_mean"].agg(["mean", "std"])
    return {ds: {"mean": float(row["mean"]), "sd": float(row["std"])}
            for ds, row in stats.iterrows()}


def _reference_line_values() -> dict:
    """The two reference lines, each matching the grouping it describes.

    APDN3 is the one-group similarity **before** its new split (all 12
    neurons pooled), so the gap to the k-group violins and to the four
    subtypes is the regrouping gain. s-CPDN3A-E is the mean of its five
    established subtype means — the current grouping, not a pooled family —
    so that row's line is comparable with the five group means the paper
    already uses.
    """
    base = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    out = {g: {} for g in GROUPS}
    for dataset, _safe, abbrev in VOLUMES:
        order = pd.read_csv(base / f"{abbrev}_bodyid_order.csv")
        matrix = pd.read_csv(base / f"{abbrev}_bodyid_jaccard_ordered.csv",
                             index_col=0)
        groups = {}
        for r in order.itertuples():
            groups.setdefault(r.settled_label, []).append(r.axis_label)
        def within(ids):
            vals = [float(matrix.loc[a, b])
                    for a, b in itertools.combinations(ids, 2)]
            if not vals:
                fail(f"{dataset}: group {ids} has no within pair")
            return float(np.mean(vals)), len(vals)
        ap_mean, ap_pairs = within(groups["APDN3"])
        subs = {name: within(ids) for name, ids in groups.items()
                if name.startswith("s-CPDN3")}
        if sorted(subs) != COMBINED_LABELS[1:]:
            fail(f"{dataset}: current s-CPDN3 subtypes {sorted(subs)} != "
                 f"{COMBINED_LABELS[1:]}")
        vals = [v[0] for v in subs.values()]
        out["APDN3"][dataset] = {
            "mean": ap_mean, "pairs": ap_pairs, "n_neurons": len(groups["APDN3"]),
            "n_groups": 1}
        out["s-CPDN3A-E"][dataset] = {
            "mean": float(np.mean(vals)), "min": float(min(vals)),
            "max": float(max(vals)), "n_groups": len(vals),
            "pairs": sum(v[1] for v in subs.values()),
            "per_group": {name: v[0] for name, v in subs.items()}}
        if not 0.0 <= ap_mean <= 1.0:
            fail(f"{dataset}: the APDN3 one-group mean is outside [0,1]")
        if not all(0.0 <= v <= 1.0 for v in vals):
            fail(f"{dataset}: a current s-CPDN3 subtype mean is outside [0,1]")
    return out


CURRENT_LINE_COLOR = "#2b2b2b"


def _plot_group_violin(group_draws: pd.DataFrame, non_dn3_stats: dict,
                       png_path: Path, svg_path: Path,
                       subtitle: str | None = None,
                       ylabel: str = "group Jaccard\n(groups from each method)",
                       current: dict | None = None,
                       narrow_apdn3: bool = False):
    """Violin of all group means (k per draw) per method and k.

    ``current`` adds the two reference lines: APDN3's one-group similarity
    before its split, and the mean of the five current s-CPDN3 subtype
    means. Their text sits where the k=2 violins leave room, so it does not
    mask a distribution.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    method_idx = {m: i for i, m in enumerate(p71.PLOT_METHODS)}
    theme_keys = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = group_draws[(group_draws["group"] == group)
                               & (group_draws["dataset"] == dataset)]
            # One value per group: its mean across the ten draws.
            here = here.groupby(
                ["method", "k", "group_index"], as_index=False
            ).agg(group_mean=("within_jaccard", "mean"))
            cohort_mean = float(non_dn3_stats[dataset]["mean"])
            cohort_sd = float(non_dn3_stats[dataset]["sd"])
            line_color = _blend_linear(
                p04.BRAIN_MESH_HEX[theme_keys[abbrev]], JACCARD_RED, 0.2)
            ax.axhspan(cohort_mean - cohort_sd, cohort_mean + cohort_sd,
                       color=line_color, alpha=0.12, zorder=0)
            ax.axhline(cohort_mean, color=line_color, ls=":", lw=1.2)
            if current is not None:
                cur = current[group][dataset]
                ax.axhline(cur["mean"], color=CURRENT_LINE_COLOR,
                           ls=(0, (5.5, 2.5)), lw=1.5, zorder=6)
                if group == "APDN3":
                    label = (f"before regrouping: one APDN3 group\n"
                             f"mean {cur['mean']:.3f} "
                             f"({cur['pairs']} pairs)")
                    ax.text(0.02, 0.97, label, transform=ax.transAxes,
                            ha="left", va="top", fontsize=7,
                            color=CURRENT_LINE_COLOR, linespacing=1.05,
                            bbox=dict(boxstyle="round,pad=0.22",
                                      facecolor="white", edgecolor="none",
                                      alpha=0.86), zorder=7)
                else:
                    label = (f"current 5 s-CPDN3 groups\n"
                             f"mean {cur['mean']:.3f} "
                             f"({cur['min']:.3f}–{cur['max']:.3f})")
                    ax.text(0.02, 0.025, label, transform=ax.transAxes,
                            ha="left", va="bottom", fontsize=7,
                            color=CURRENT_LINE_COLOR, linespacing=1.05,
                            bbox=dict(boxstyle="round,pad=0.22",
                                      facecolor="white", edgecolor="none",
                                      alpha=0.86), zorder=7)
            gap = 0.17
            width = 0.17
            if narrow_apdn3 and group == "APDN3":
                gap = 0.085
                width = 0.085
            for method in p71.PLOT_METHODS:
                _key, color, marker = p71.METHODS[method]
                part = here[here["method"] == method]
                offset = (method_idx[method]
                          - (len(p71.PLOT_METHODS) - 1) / 2) * gap
                for k, cell in part.groupby("k"):
                    values = cell["group_mean"].to_numpy(float)
                    pos = float(k) + offset
                    if np.ptp(values) < 1e-9:
                        ax.plot([pos - width * 0.3, pos + width * 0.3],
                                [values[0], values[0]],
                                color=color, lw=1.2, zorder=3)
                    else:
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            parts = ax.violinplot(
                                [values], positions=[pos], widths=width,
                                showmeans=False, showextrema=False,
                                showmedians=False, bw_method="scott")
                        for body in parts["bodies"]:
                            body.set_facecolor(to_rgba(color, 0.35))
                            body.set_edgecolor(color)
                            body.set_linewidth(0.5)
                    marker_size = 18.0 if marker == "^" else 12.0
                    ax.scatter([pos], [float(np.mean(values))],
                               s=marker_size, marker=marker,
                               facecolors=color, edgecolors="none",
                               linewidths=0.0, alpha=0.6, zorder=5)
            raw = group_draws[(group_draws["group"] == group)
                              & (group_draws["dataset"] == dataset)]
            n2 = raw.loc[raw["n"] == 2, "within_jaccard"]
            if len(n2):
                ax.text(0.5, 0.025,
                        f"2-neuron groups {len(n2) / len(raw):.0%} "
                        f"(means {n2.min():.2f}–{n2.max():.2f})",
                        transform=ax.transAxes, ha="center", va="bottom",
                        fontsize=6.5, color="#555555",
                        bbox=dict(boxstyle="round,pad=0.18",
                                  facecolor="white", edgecolor="none",
                                  alpha=0.86), zorder=7)
            ax.set_title(f"{dataset} · non-DN3 "
                         f"{cohort_mean:.3f} ± {cohort_sd:.3f}", fontsize=9)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel(ylabel)
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 30.5))
            ax.set_xticks(range(2, 7) if group == "APDN3"
                          else range(2, 31, 2))
            ax.set_ylim((-0.05, 0.70) if group == "s-CPDN3A-E"
                        else (-0.05, 0.80))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
    handles = [Line2D([0], [0], color="none",
                      marker=p71.METHODS[name][2],
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor="none",
                      markersize=7.35 if p71.METHODS[name][2] == "^" else 6,
                      label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#777777", ls=":",
                          label="non-DN3 mean ± 1 SD (dataset theme)"))
    if current is not None:
        handles.append(Line2D([0], [0], color=CURRENT_LINE_COLOR,
                              ls=(0, (5.5, 2.5)), lw=1.5,
                              label="APDN3 before / s-CPDN3 5-group mean"))
    fig.legend(handles=handles, loc="lower center",
               ncol=len(handles),
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                 "group-mean distributions (per-group mean, violin)",
                 fontsize=12, y=0.985)
    fig.text(0.5, 0.956,
             subtitle or ("k = number of spectral-cluster groups (not draws); "
                          "each violin = KDE of the k group means at that k; "
                          "each group's value is its mean over 10 "
                          "hemisphere-balanced draws"),
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.045, 1, 0.94))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def _plot_group_values(group_rows: pd.DataFrame, non_dn3_stats: dict,
                       png_path: Path, svg_path: Path,
                       subtitle: str | None = None,
                       current: dict | None = None):
    """Direct per-group Jaccard values at each method/k, plus the mean.

    Unlike ``_plot_group_violin``, this makes no KDE and averages no draws:
    every point is one group's within-group Jaccard from the one clustering
    (or one hierarchical cut) at that k. A short bar marks the mean and a
    thin vertical line marks ±1 SD.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    method_idx = {m: i for i, m in enumerate(p71.PLOT_METHODS)}
    theme_keys = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = group_rows[(group_rows["group"] == group)
                              & (group_rows["dataset"] == dataset)]
            cohort_mean = float(non_dn3_stats[dataset]["mean"])
            cohort_sd = float(non_dn3_stats[dataset]["sd"])
            line_color = _blend_linear(
                p04.BRAIN_MESH_HEX[theme_keys[abbrev]], JACCARD_RED, 0.2)
            ax.axhspan(cohort_mean - cohort_sd, cohort_mean + cohort_sd,
                       color=line_color, alpha=0.12, zorder=0)
            ax.axhline(cohort_mean, color=line_color, ls=":", lw=1.2)
            if current is not None:
                cur = current[group][dataset]
                ax.axhline(cur["mean"], color=CURRENT_LINE_COLOR,
                           ls=(0, (5.5, 2.5)), lw=1.5, zorder=2)
                if group == "APDN3":
                    label = (f"before regrouping: one APDN3 group\n"
                             f"mean {cur['mean']:.3f} "
                             f"({cur['pairs']} pairs)")
                    ax.text(0.02, 0.97, label, transform=ax.transAxes,
                            ha="left", va="top", fontsize=7,
                            color=CURRENT_LINE_COLOR, linespacing=1.05,
                            bbox=dict(boxstyle="round,pad=0.22",
                                      facecolor="white", edgecolor="none",
                                      alpha=0.86), zorder=7)
                else:
                    label = (f"current 5 s-CPDN3 groups\n"
                             f"mean {cur['mean']:.3f} "
                             f"({cur['min']:.3f}–{cur['max']:.3f})")
                    ax.text(0.02, 0.025, label, transform=ax.transAxes,
                            ha="left", va="bottom", fontsize=7,
                            color=CURRENT_LINE_COLOR, linespacing=1.05,
                            bbox=dict(boxstyle="round,pad=0.22",
                                      facecolor="white", edgecolor="none",
                                      alpha=0.86), zorder=7)
            for method in p71.PLOT_METHODS:
                _key, color, marker = p71.METHODS[method]
                part = here[here["method"] == method]
                offset = (method_idx[method]
                          - (len(p71.PLOT_METHODS) - 1) / 2) * 0.17
                for k, cell in part.groupby("k"):
                    values = cell["within_jaccard"].to_numpy(float)
                    pos = float(k) + offset
                    jitter = (np.linspace(-0.04, 0.04, len(values))
                              if len(values) > 1 else np.array([0.0]))
                    ax.scatter(pos + jitter, values, s=7.0, marker=marker,
                               facecolors=to_rgba(color, 0.55),
                               edgecolors="none", linewidths=0.0, zorder=4)
                    mean = float(np.mean(values))
                    ax.plot([pos - 0.06, pos + 0.06], [mean, mean],
                            color=color, lw=1.7, solid_capstyle="round",
                            zorder=6)
                    ax.scatter([pos], [mean], s=16.0, marker=marker,
                               facecolors=color, edgecolors="none",
                               linewidths=0.0, zorder=7)
                    if len(values) > 1:
                        sd = float(np.std(values, ddof=1))
                        ax.plot([pos, pos], [mean - sd, mean + sd],
                                color=color, lw=0.8, alpha=0.65, zorder=3)
            raw = here
            n2 = raw.loc[raw["n"] == 2, "within_jaccard"]
            if len(n2):
                ax.text(0.5, 0.025,
                        f"2-neuron groups {len(n2) / len(raw):.0%} "
                        f"(values {n2.min():.2f}–{n2.max():.2f})",
                        transform=ax.transAxes, ha="center", va="bottom",
                        fontsize=6.5, color="#555555",
                        bbox=dict(boxstyle="round,pad=0.18",
                                  facecolor="white", edgecolor="none",
                                  alpha=0.86), zorder=8)
            ax.set_title(f"{dataset} · non-DN3 "
                         f"{cohort_mean:.3f} ± {cohort_sd:.3f}", fontsize=9)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("per-group Jaccard")
            ax.set_xlim(1.5, (6.5 if group == "APDN3" else 30.5))
            ax.set_xticks(range(2, 7) if group == "APDN3"
                          else range(2, 31, 2))
            ax.set_ylim((-0.05, 0.70) if group == "s-CPDN3A-E"
                        else (-0.05, 0.80))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
    handles = [Line2D([0], [0], color="none",
                      marker=p71.METHODS[name][2],
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor="none",
                      markersize=7.35 if p71.METHODS[name][2] == "^" else 6,
                      label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#555555", lw=1.7,
                          label="mean"))
    handles.append(Line2D([0], [0], color="#777777", ls=":",
                          label="non-DN3 mean ± 1 SD (dataset theme)"))
    if current is not None:
        handles.append(Line2D([0], [0], color=CURRENT_LINE_COLOR,
                              ls=(0, (5.5, 2.5)), lw=1.5,
                              label="APDN3 before / s-CPDN3 5-group mean"))
    fig.legend(handles=handles, loc="lower center",
               ncol=len(handles), frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                 "per-group Jaccard values (no resampling)",
                 fontsize=12, y=0.985)
    fig.text(0.5, 0.956,
             subtitle or ("points = one group's Jaccard at that k; "
                          "bar = mean; thin line = ±1 SD"),
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.045, 1, 0.94))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def _regroup_svg_ticks_with_axis(svg_path: Path):
    """Move each tick mark into a group that holds its axis line.

    Matplotlib puts every tick mark inside the same group as its tick label,
    so an editor selects the labels when picking the axis. This rewrites
    each axes so ``x_axis_N``/``y_axis_N`` hold the spine plus its tick
    marks, leaving ``xtick_*``/``ytick_*`` with text only. All coordinates
    are absolute, so the drawing is unchanged.
    """
    lines = svg_path.read_text(encoding="utf-8").splitlines(keepends=True)

    def group_children(start, end, indent):
        pattern = re.compile(
            r"^" + " " * indent + r'<g id="([^"]+)"[^>]*>\s*$')
        found = []
        i = start
        while i < end:
            match = pattern.match(lines[i])
            if not match:
                i += 1
                continue
            depth = 0
            for j in range(i, end):
                depth += lines[j].count("<g") - lines[j].count("</g>")
                if depth == 0:
                    found.append((match.group(1), i, j + 1))
                    i = j + 1
                    break
            else:
                raise RuntimeError(f"unclosed group in {svg_path.name}")
        return found

    def path_extent(block):
        match = re.search(r'<path d="(.*?)"', block, re.S)
        if not match:
            return None
        numbers = [float(v) for v in re.findall(
            r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", match.group(1))]
        points = list(zip(numbers[0::2], numbers[1::2]))
        if len(points) != 2:
            return None
        return abs(points[1][0] - points[0][0]), abs(
            points[1][1] - points[0][1])

    replacements = {}
    for ax_id, a0, a1 in group_children(0, len(lines), 2):
        if not ax_id.startswith("axes_"):
            continue
        ax_num = ax_id.split("_", 1)[1]
        x_ticks, y_ticks = [], []
        spine_h = spine_v = None
        for kid, k0, k1 in group_children(a0, a1, 3):
            if kid.startswith("matplotlib.axis_"):
                for tid, t0, t1 in group_children(k0, k1, 4):
                    if not tid.startswith(("xtick_", "ytick_")):
                        continue
                    for iid, i0, i1 in group_children(t0, t1, 5):
                        if not iid.startswith("line2d_"):
                            continue
                        block = lines[i0:i1]
                        (x_ticks if tid.startswith("xtick_")
                         else y_ticks).append(block)
                        replacements[i0] = (i1, [])
                        break
            elif kid.startswith("patch_"):
                block = "".join(lines[k0:k1])
                if "stroke: #000000" not in block:
                    continue
                extent = path_extent(block)
                if extent is None:
                    continue
                dx, dy = extent
                if dx > dy and (spine_h is None or dx > spine_h[0]):
                    spine_h = (dx, k0, k1)
                elif dy > dx and (spine_v is None or dy > spine_v[0]):
                    spine_v = (dy, k0, k1)
        if spine_h is None or spine_v is None:
            continue

        def axis_group(gid, spine, ticks):
            body = [f'   <g id="{gid}">\n']
            body.extend(" " + line for line in lines[spine[1]:spine[2]])
            body.extend(line[1:] if line.startswith(" ") else line
                        for block in ticks for line in block)
            body.append("   </g>\n")
            return body

        replacements[spine_v[1]] = (
            spine_v[2],
            axis_group(f"y_axis_{ax_num}", spine_v, y_ticks))
        replacements[spine_h[1]] = (
            spine_h[2],
            axis_group(f"x_axis_{ax_num}", spine_h, x_ticks))

    out, i = [], 0
    while i < len(lines):
        if i in replacements:
            end, inserted = replacements[i]
            out.extend(inserted)
            i = end
        else:
            out.append(lines[i])
            i += 1
    svg_path.write_text("".join(out), encoding="utf-8")


def _plot_group_violin_seaborn(group_rows: pd.DataFrame, non_dn3_stats: dict,
                                png_path: Path, svg_path: Path,
                                subtitle: str | None = None,
                                current: dict | None = None):
    """Seaborn KDE of the per-group Jaccard values, one violin per method/k.

    The rows are the no-resampling per-group table (one value per group).
    ``cut=0`` keeps the KDE inside the observed range, ``bw_adjust=0.6`` is
    less smooth than Scott, and ``density_norm='width'`` keeps every body
    legible. The fill carries a real alpha of 0.35, quartiles are solid
    method-coloured Q1–Q3/median marks, and the method marker shows the
    group mean. APDN3 uses half the per-metric spacing and body width of
    s-CPDN3A-E, matching the manual hierarchical violin.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    theme_keys = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
    palette = {m: p71.METHODS[m][1] for m in p71.PLOT_METHODS}
    for row, group in enumerate(GROUPS):
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = group_rows[(group_rows["group"] == group)
                              & (group_rows["dataset"] == dataset)]
            cohort_mean = float(non_dn3_stats[dataset]["mean"])
            cohort_sd = float(non_dn3_stats[dataset]["sd"])
            line_color = _blend_linear(
                p04.BRAIN_MESH_HEX[theme_keys[abbrev]], JACCARD_RED, 0.2)
            ax.axhspan(cohort_mean - cohort_sd, cohort_mean + cohort_sd,
                       color=line_color, alpha=0.12, zorder=0)
            ax.axhline(cohort_mean, color=line_color, ls=":", lw=1.2)
            if current is not None:
                cur = current[group][dataset]
                ax.axhline(cur["mean"], color=CURRENT_LINE_COLOR,
                           ls=(0, (5.5, 2.5)), lw=1.5, zorder=2)
            order = sorted(int(k) for k in here["k"].unique())
            body_width = 0.325 if group == "APDN3" else 0.65
            sns.violinplot(
                data=here, x="k", y="within_jaccard", hue="method",
                order=order, hue_order=list(p71.PLOT_METHODS),
                palette=palette, dodge=True, gap=0.05, width=body_width,
                bw_adjust=0.6, cut=0, density_norm="width",
                inner=None, linewidth=0.0, saturation=1.0,
                legend=False, ax=ax)
            for ci, k in enumerate(order):
                for mi, method in enumerate(p71.PLOT_METHODS):
                    coll = ax.collections[
                        ci * len(p71.PLOT_METHODS) + mi]
                    verts = coll.get_paths()[0].vertices
                    center = (verts[:, 0].min() + verts[:, 0].max()) / 2
                    _key, color, marker = p71.METHODS[method]
                    vals = here[(here["k"] == k)
                                & (here["method"] == method)
                                ]["within_jaccard"].to_numpy(float)
                    if not len(vals):
                        continue
                    q1, med, q3 = np.percentile(vals, [25, 50, 75])
                    coll.set_facecolor(to_rgba(color, 0.35))
                    coll.set_edgecolor(color)
                    coll.set_linewidth(0.5)
                    coll.set_zorder(3)
                    ax.plot([center, center], [q1, q3], color=color, lw=0.55,
                            solid_capstyle="round", zorder=6)
                    ax.plot([center - 0.025, center + 0.025], [med, med],
                            color=color, lw=0.55, zorder=7)
                    ax.scatter([center], [np.mean(vals)], s=20.0,
                               marker=marker,
                               facecolors=to_rgba(color, 0.6),
                               edgecolors="none", linewidths=0.0, zorder=8)
            ax.set_xlim(-0.6, len(order) - 0.4)
            ax.set_xticks([i for i, k in enumerate(order) if k % 2 == 0])
            ax.set_xticklabels([str(k) for k in order if k % 2 == 0])
            ax.set_title(f"{dataset} · non-DN3 "
                         f"{cohort_mean:.3f} ± {cohort_sd:.3f}", fontsize=9)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("per-group Jaccard")
            ax.set_ylim((-0.05, 0.70) if group == "s-CPDN3A-E"
                        else (-0.05, 0.80))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
    handles = [Line2D([0], [0], color="none",
                      marker=p71.METHODS[name][2],
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor="none",
                      markersize=7.35 if p71.METHODS[name][2] == "^" else 6,
                      label=name)
               for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#555555", lw=0.55,
                          label="quartile Q1–Q3 / median"))
    handles.append(Line2D([0], [0], color="none", marker="o",
                          markerfacecolor=to_rgba("#555555", 0.6),
                          markeredgecolor="none",
                          markersize=5.5,
                          label="group mean (marker shape = method)"))
    handles.append(Line2D([0], [0], color="#777777", ls=":",
                          label="non-DN3 mean ± 1 SD (dataset theme)"))
    if current is not None:
        handles.append(Line2D([0], [0], color=CURRENT_LINE_COLOR,
                              ls=(0, (5.5, 2.5)), lw=1.5,
                              label="APDN3 before / s-CPDN3 5-group mean"))
    fig.legend(handles=handles, loc="lower center",
               ncol=len(handles), frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                 "per-group Jaccard KDE (seaborn)", fontsize=12, y=0.985)
    fig.text(0.5, 0.956,
             subtitle or ("Seaborn KDE, bw_adjust 0.6, cut 0, width "
                          "normalisation; fill alpha 0.35; solid quartiles; "
                          "marker = group mean"),
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.045, 1, 0.94))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    _regroup_svg_ticks_with_axis(svg_path)
    plt.close(fig)


def _heatmap(matrix: pd.DataFrame, out_dir: Path, name: str,
             label: str, color_scale=None, blocks=None,
             extra_html: str = "", margin_left=None,
             margin_bottom=None, zmin=0.0, zmax=1.0,
             title: str | None = None, init_width=None,
             init_height=None, colorbar_ticks=None) -> Path:
    """Render with the report's Jaccard style; optional type-range axis."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}_heatmap.html"
    VisConnMatInteractive(
        cmat=matrix, filename=str(path),
        title=title or f"Jaccard Matrix - {name}",
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=color_scale or REPORT_POSITIVE_COLORSCALE,
        zmin=zmin, zmax=zmax, metric_name=label, square_cells=True,
        inline_plotly=True, margin_left=margin_left,
        margin_bottom=margin_bottom, init_width=init_width,
        init_height=init_height)
    if not path.is_file() or path.stat().st_size < MIN_HTML_BYTES:
        fail(f"{name}: heatmap missing or under {MIN_HTML_BYTES:,} bytes")
    text = path.read_text(encoding="utf-8", errors="ignore")
    # Similarity values are 0-1; the weight channel's integer tick format
    # would print only 0 and 1 on the colorbar.
    text = text.replace("tickformat: ratioMetric ? '.1%' : '.0f'",
                        "tickformat: ratioMetric ? '.1%' : '.1f'")
    if colorbar_ticks:
        # niceTicks(0, 1, 6) is exactly 0, 0.2, ..., 1.
        old = "const colorTicks = niceTicks(colorMin, colorMax, 5);"
        if old not in text:
            fail(f"{name}: colorbar tick source absent from the page")
        text = text.replace(
            old, f"const colorTicks = niceTicks(colorMin, colorMax, "
                 f"{int(colorbar_ticks)});")
    text = text.replace('<option value="weight">Synapse Count</option>',
                        f'<option value="weight">{label}</option>')
    text = text.replace(
        '<option value="ratio">Connection Ratio</option>', "")
    text = text.replace("Synapse Count", label)
    if blocks:
        row_blocks, col_blocks = blocks
        extra_html = _type_axis_script(row_blocks, col_blocks,
                                       len(matrix)) + extra_html
    if extra_html:
        text = text.replace("</body>", extra_html + "\n</body>")
    path.write_text(text, encoding="utf-8")
    for node in matrix.index:
        if str(node) not in text:
            fail(f"{name}: ordered node {node!r} absent from the page")
    return path


def _edge_frame(matrix: pd.DataFrame, order: list[str]) -> pd.DataFrame:
    mat = matrix.reindex(index=order, columns=order)
    return pd.DataFrame([
        {"source": i, "target": j, "weight": float(mat.loc[i, j])}
        for i in order for j in order])


def _type_display(order: list[str]) -> tuple[list[str], int]:
    display = list(order)
    a, b = display.index("APDN3"), display.index("l-CPDN3")
    display[a], display[b] = display[b], display[a]
    positions = [display.index(t) for t in COMBINED_LABELS]
    start = min(positions)
    if sorted(positions) != list(range(start, start + len(COMBINED_LABELS))):
        fail("APDN3 + s-CPDN3A-E are not contiguous after the swap")
    return display, start


def _type_heatmaps(order: list[str]) -> dict:
    out = FIGS / "jaccard_21types"
    out.mkdir(parents=True, exist_ok=True)
    display, start = _type_display(order)
    results = {}
    for dataset, safe, abbrev in VOLUMES:
        path = (TYPE_RUN / "intra_dataset" / safe / "results"
                / "type_avg_bodyid_similarity_jaccard_overall.csv")
        matrix = pd.read_csv(path, index_col=0)
        if set(matrix.index) != set(order) or len(matrix) != 21:
            fail(f"{dataset}: type-average matrix labels differ from the "
                 "documented 21")
        matrix = matrix.reindex(index=display, columns=display)
        csv = out / f"{abbrev}_type_avg_jaccard.csv"
        matrix.to_csv(csv)
        theme = p04.BRAIN_MESH_HEX[{"MCNS": "MCNS", "FAFB": "FAFB",
                                     "BANCv888": "BANC"}[abbrev]]
        scale = ((0.0, "#FFFFFF"),
                 (1.0, _blend_linear(theme, JACCARD_RED, 0.2)))
        html = _heatmap(
            matrix, out, f"jaccard_21types_{abbrev}",
            "Jaccard (type-average bodyIds)", color_scale=scale,
            extra_html=_frame_script(start, len(COMBINED_LABELS))
            + _expansion_html(abbrev))
        results[dataset] = {"csv": csv, "html": html, "shape": matrix.shape,
                            "display_order": display,
                            "frame": (start, len(COMBINED_LABELS))}
    results["inter_dataset"] = _inter_type_heatmap(order)
    return results


def _within_type_order(matrix: pd.DataFrame, info: list[dict],
                       type_order: list[str]) -> list[str]:
    labels = [i["axis"] for i in info]
    grouped = pd.DataFrame(info).groupby("settled", sort=False)
    present = [t for t in type_order if t in set(grouped.groups)]
    if set(present) != set(grouped.groups):
        fail(f"bodyId types {sorted(grouped.groups)} not covered by the "
             f"documented order {present}")
    ordered = []
    for typ in present:
        idx = list(grouped.groups[typ])
        if len(idx) <= 2:
            ordered += idx
            continue
        sub = matrix.iloc[idx, idx].to_numpy(float)
        D = 1.0 - sub
        np.fill_diagonal(D, 0.0)
        Z = linkage(squareform(D, checks=False),
                    method=HEATMAP_ORDER_LINKAGE)
        leaves = leaves_list(Z)
        ordered += [idx[i] for i in leaves]
    return [labels[i] for i in ordered]


def _bodyid_heatmaps(order: list[str]) -> dict:
    """Subset the live 21-type profiling bodyId matrix to the six labels."""
    out = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    zero_rows = []
    prepared = []
    for dataset, safe, abbrev in VOLUMES:
        path = (TYPE_RUN / "intra_dataset" / safe / "results"
                / "bodyid_similarity_jaccard_overall.csv")
        matrix = pd.read_csv(path, index_col=0)
        keep = []
        for label in matrix.index:
            item = p71._axis_info(label)
            if item["settled"] in COMBINED_LABELS:
                keep.append(label)
        matrix = matrix.loc[keep, keep]
        info = []
        for label in matrix.index:
            item = p71._axis_info(label)
            item["axis"] = str(label)
            info.append(item)
        labels = [i["settled"] for i in info]
        if set(labels) != set(COMBINED_LABELS):
            fail(f"{dataset}: profiling bodyId subset labels {set(labels)}")
        order_labels = _within_type_order(matrix, info, order)
        ordered = matrix.reindex(index=order_labels, columns=order_labels)
        csv = out / f"{abbrev}_bodyid_jaccard_ordered.csv"
        ordered.to_csv(csv)
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        by_axis = {item["axis"]: item for item in info}
        pd.DataFrame([
            {"order": n, "axis_label": label,
             "settled_label": by_axis[label]["settled"],
             "native": by_axis[label]["native"]}
            for n, label in enumerate(order_labels, 1)
        ]).to_csv(order_csv, index=False)
        axis_a = [l for l in ordered.index
                  if by_axis[l]["settled"] == "APDN3"]
        axis_e = [l for l in ordered.index
                  if by_axis[l]["settled"] != "APDN3"]

        def zstats(block: pd.DataFrame, n_neurons: int,
                   off_diagonal: bool) -> dict:
            vals = block.to_numpy(float)
            if off_diagonal:
                vals = vals[~np.eye(len(vals), dtype=bool)]
            return {"n_neurons": n_neurons, "n_pairs": int(vals.size),
                    "zeros": int((vals == 0).sum()),
                    "zero_fraction": float((vals == 0).mean()),
                    "mean_jaccard": float(vals.mean())}

        for block, frame, n_neurons, off_diagonal in (
                ("APDN3_within", ordered.loc[axis_a, axis_a],
                 len(axis_a), True),
                ("A-E_within", ordered.loc[axis_e, axis_e],
                 len(axis_e), True),
                ("APDN3_x_A-E", ordered.loc[axis_a, axis_e],
                 len(axis_a), False),
                ("all", ordered, len(ordered), True)):
            zero_rows.append({"dataset": abbrev, "block": block,
                              **zstats(frame, n_neurons, off_diagonal)})
        def blocks_for(labels):
            axis_type = {i["axis"]: i["settled"] for i in info}
            out_blocks = []
            for pos, label in enumerate(labels):
                typ = axis_type[label]
                if out_blocks and out_blocks[-1][0] == typ:
                    out_blocks[-1] = (typ, out_blocks[-1][1],
                                      out_blocks[-1][2] + 1)
                else:
                    out_blocks.append((typ, pos, 1))
            return out_blocks
        blocks = blocks_for(order_labels)
        theme = p04.BRAIN_MESH_HEX[{"MCNS": "MCNS", "FAFB": "FAFB",
                                     "BANCv888": "BANC"}[abbrev]]
        top = _blend_linear(theme, JACCARD_RED, 0.2)
        prepared.append({
            "dataset": dataset, "abbrev": abbrev, "ordered": ordered,
            "blocks": blocks, "scale": ((0.0, "#FFFFFF"), (1.0, top)),
            "csv": csv, "order_csv": order_csv})
    # One margin pair for the family: the default rule depends on each
    # volume's longest labels, so equal-size canvases would otherwise get
    # different matrix boxes.
    left, bottom = heatmap_margins(
        [str(label) for item in prepared
         for label in item["ordered"].columns],
        [str(label) for item in prepared
         for label in item["ordered"].index])
    for item in prepared:
        html = _heatmap(item["ordered"], out,
                        f"bodyid_jaccard_{item['abbrev']}",
                        "Jaccard (bodyId)", color_scale=item["scale"],
                        blocks=(item["blocks"], item["blocks"]),
                        margin_left=left, margin_bottom=bottom)
        results[item["dataset"]] = {
            "csv": item["csv"], "order_csv": item["order_csv"],
            "html": html, "shape": item["ordered"].shape,
            "canvas_margins": {"left": left, "bottom": bottom}}
    zero_csv = out / "zero_fractions.csv"
    pd.DataFrame(zero_rows).to_csv(zero_csv, index=False)
    return results


def _bodyid_vector_heatmaps(order: list[str]) -> dict:
    """vector_v2 bodyId pages, clustered within each type on vector_v2."""
    out = FIGS / "bodyid_vector_v2_apdn3_cpdn3ae"
    out.mkdir(parents=True, exist_ok=True)
    jac = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    prepared = []
    for dataset, _safe, abbrev in VOLUMES:
        path = (MORPH_RUN / "intra_dataset" / abbrev / "bodyid_level"
                / "bodyid_similarity_vector_v2.csv")
        order_src = jac / f"{abbrev}_bodyid_order.csv"
        if not path.is_file():
            fail(f"{dataset}: vector_v2 bodyId matrix is missing")
        if not order_src.is_file():
            fail(f"{dataset}: run the bodyid stage first (axis order missing)")
        matrix = pd.read_csv(path, index_col=0)
        matrix.index = matrix.index.map(str)
        matrix.columns = matrix.columns.map(str)
        membership = pd.read_csv(order_src)
        labels = [str(x) for x in membership["axis_label"]]
        # The BANC run now stamps the curated soma side into axis labels;
        # map by bodyId and keep the Jaccard page's canonical labels.
        by_body = {}
        for label in matrix.index:
            body = str(label).split("_")[0]
            if body in by_body:
                fail(f"{dataset}: duplicate bodyId {body} in vector matrix")
            by_body[body] = str(label)
        mapped = [by_body.get(str(label).split("_")[0]) for label in labels]
        missing = [label for label, hit in zip(labels, mapped) if hit is None]
        if missing:
            fail(f"{dataset}: {len(missing)} six-label bodyIds absent from the "
                 f"vector_v2 matrix, e.g. {missing[:2]}")
        subset = matrix.loc[mapped, mapped].copy()
        subset.index = labels
        subset.columns = labels
        info = []
        for label in labels:
            item = p71._axis_info(label)
            item["axis"] = label
            info.append(item)
        if {item["settled"] for item in info} != set(COMBINED_LABELS):
            fail(f"{dataset}: vector_v2 subset misses a combined label")
        order_labels = _within_type_order(subset, info, order)
        ordered = subset.reindex(index=order_labels, columns=order_labels)
        if ordered.isna().any().any():
            fail(f"{dataset}: vector_v2 subset contains missing pairs")
        if not np.allclose(ordered, ordered.T, atol=1e-9):
            fail(f"{dataset}: vector_v2 subset is not symmetric")
        if not np.allclose(np.diag(ordered), 1.0):
            fail(f"{dataset}: vector_v2 diagonal is not 1")
        by_axis = {item["axis"]: item for item in info}
        order_out = pd.DataFrame([
            {"order": n, "axis_label": label,
             "settled_label": by_axis[label]["settled"],
             "native": by_axis[label]["native"]}
            for n, label in enumerate(order_labels, 1)])
        types = list(order_out["settled_label"])
        blocks = []
        for pos, typ in enumerate(types):
            if blocks and blocks[-1][0] == typ:
                blocks[-1] = (typ, blocks[-1][1], blocks[-1][2] + 1)
            else:
                blocks.append((typ, pos, 1))
        csv = out / f"{abbrev}_bodyid_vector_v2_ordered.csv"
        ordered.to_csv(csv)
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        order_out.to_csv(order_csv, index=False)
        theme = p04.BRAIN_MESH_HEX[{"MCNS": "MCNS", "FAFB": "FAFB",
                                     "BANCv888": "BANC"}[abbrev]]
        top = _blend_linear(theme, JACCARD_RED, 0.2)
        prepared.append({
            "dataset": dataset, "abbrev": abbrev, "ordered": ordered,
            "blocks": blocks, "csv": csv, "order_csv": order_csv,
            # The colorbar is truncated to 0...1 in 0.2 steps; values below
            # 0 are clamped to the #FAFAFA zero colour by the 0 domain start.
            "scale": ((0.0, "#FAFAFA"), (1.0, top))})
    left, bottom = heatmap_margins(
        [str(label) for item in prepared
         for label in item["ordered"].columns],
        [str(label) for item in prepared
         for label in item["ordered"].index])
    results = {}
    for item in prepared:
        html = _heatmap(
            item["ordered"], out, f"bodyid_vector_v2_{item['abbrev']}",
            "vector_v2 (bodyId)", color_scale=item["scale"],
            blocks=(item["blocks"], item["blocks"]),
            margin_left=left, margin_bottom=bottom, zmin=0.0, zmax=1.0,
            colorbar_ticks=6,
            title=f"vector_v2 Matrix - bodyid_vector_v2_{item['abbrev']}")
        values = item["ordered"].to_numpy(float)
        results[item["dataset"]] = {
            "csv": item["csv"], "order_csv": item["order_csv"],
            "html": html, "shape": item["ordered"].shape,
            "value_range": [float(values.min()), float(values.max())],
            "canvas_margins": {"left": left, "bottom": bottom}}
    return results


def _existing_vector_maps() -> dict:
    out = FIGS / "bodyid_vector_v2_apdn3_cpdn3ae"
    results = {}
    for dataset, _safe, abbrev in VOLUMES:
        html = out / f"bodyid_vector_v2_{abbrev}_heatmap.html"
        csv = out / f"{abbrev}_bodyid_vector_v2_ordered.csv"
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        if not (html.is_file() and csv.is_file() and order_csv.is_file()):
            fail(f"vector stage skipped but {abbrev} outputs are missing")
        matrix = pd.read_csv(csv, index_col=0)
        values = matrix.to_numpy(float)
        results[dataset] = {
            "html": html, "csv": csv, "order_csv": order_csv,
            "shape": matrix.shape,
            "value_range": [float(values.min()), float(values.max())]}
    return results


def _inter_dataset_label_script() -> str:
    """Colour the dataset tokens in the three row labels.

    The 4-character names take the colour guide's 73 blended tops (80% of the
    dataset theme + 20% Jaccard red, linear RGB): MCNS #536CA3, FAFB #F07310,
    BANC #579128. "vs" stays neutral. The page is a Plotly SVG, so the tick
    text is rewritten into one <tspan> per token after every redraw.
    """
    colors = {name: _blend_linear(p04.BRAIN_MESH_HEX[name], JACCARD_RED, 0.2)
              for name in ("MCNS", "FAFB", "BANC")}
    script = """<script>
(function(){
  const COLORS = __COLORS__;
  const NS = 'http://www.w3.org/2000/svg';
  function colorTicks(){
    const gd = document.getElementById('heatmap');
    if (!gd) return;
    gd.querySelectorAll('.ytick text').forEach(function(el){
      const raw = (el.textContent || '').trim();
      const parts = raw.split(/\s+vs\s+/);
      if (parts.length !== 2) return;
      while (el.firstChild) el.removeChild(el.firstChild);
      function add(txt, fill){
        const t = document.createElementNS(NS, 'tspan');
        t.textContent = txt;
        t.setAttribute('fill', fill);
        el.appendChild(t);
      }
      add(parts[0], COLORS[parts[0]] || '#333333');
      add(' vs ', '#444444');
      add(parts[1], COLORS[parts[1]] || '#333333');
    });
  }
  function hook(){
    const gd = document.getElementById('heatmap');
    if (!gd || !gd.on) { setTimeout(hook, 200); return; }
    gd.on('plotly_afterplot', colorTicks);
    colorTicks();
    setTimeout(colorTicks, 300);
    setTimeout(colorTicks, 1200);
  }
  if (document.readyState === 'complete') hook();
  else window.addEventListener('load', hook);
})();
</script>"""
    return script.replace("__COLORS__", json.dumps(colors))


def _inter_type_heatmap(order: list[str]) -> dict:
    """The inter-dataset 21-type Jaccard page, transposed to 3 rows x 21 cols.

    The source run stores types as rows and the three cross-dataset pairs as
    columns. This version puts the pairs on rows (MCNS vs FAFB, MCNS vs BANC,
    FAFB vs BANC), the types on columns in the destination pages' order
    (docs/type_order.md with APDN3/l-CPDN3 swapped), and fixes the colorbar
    to 0-0.6. Values are the run's `similarity_overall_jaccard.csv`.
    """
    out = FIGS / "jaccard_21types"
    out.mkdir(parents=True, exist_ok=True)
    src = (TYPE_RUN / "cross_dataset" / "all_types" / "results"
           / "similarity_overall_jaccard.csv")
    if not src.is_file():
        fail(f"inter-dataset Jaccard source missing: {src}")
    raw = pd.read_csv(src)
    if set(raw["neuron_type"]) != set(order) or len(raw) != 21:
        fail("inter-dataset source does not carry the documented 21 types")
    display, _start = _type_display(order)
    data = {}
    for label, column in INTER_DATASET_PAIRS:
        if column not in raw.columns:
            fail(f"inter-dataset source has no column {column!r}")
        values = raw.set_index("neuron_type")[column].reindex(display)
        if values.isna().any():
            fail(f"inter-dataset source misses types under {column!r}")
        data[label] = values.astype(float)
    matrix = pd.DataFrame(data).T
    matrix.index.name = "dataset_pair"
    csv = out / "inter_dataset_21types_jaccard.csv"
    matrix.to_csv(csv)
    html = _heatmap(
        matrix, out, "inter_dataset_21types",
        "Jaccard (inter-dataset type average)",
        color_scale=INTER_DATASET_SCALE, zmin=0.0, zmax=0.6,
        title="Inter-dataset Jaccard - 21 clock types",
        init_width=1600, init_height=400,
        extra_html=_inter_dataset_label_script())
    text = html.read_text(encoding="utf-8", errors="ignore")
    missing = [t for t in display if t not in text]
    if missing:
        fail(f"inter-dataset page misses type columns {missing}")
    return {"csv": csv, "html": html, "shape": matrix.shape,
            "display_order": display, "frame": []}


def _existing_type_maps(order: list[str]) -> dict:
    display, start = _type_display(order)
    out = FIGS / "jaccard_21types"
    results = {}
    for dataset, _safe, abbrev in VOLUMES:
        html = out / f"jaccard_21types_{abbrev}_heatmap.html"
        csv = out / f"{abbrev}_type_avg_jaccard.csv"
        if not html.is_file() or not csv.is_file():
            fail(f"types stage skipped but {html.name} / {csv.name} missing")
        matrix = pd.read_csv(csv, index_col=0)
        results[dataset] = {
            "html": html, "csv": csv, "shape": matrix.shape,
            "display_order": display,
            "frame": (start, len(COMBINED_LABELS))}
    inter_csv = out / "inter_dataset_21types_jaccard.csv"
    inter_html = out / "inter_dataset_21types_heatmap.html"
    if inter_csv.is_file() and inter_html.is_file():
        results["inter_dataset"] = {
            "csv": inter_csv, "html": inter_html,
            "shape": pd.read_csv(inter_csv, index_col=0).shape,
            "display_order": display, "frame": []}
    return results


def _existing_body_maps() -> dict:
    out = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    results = {}
    for dataset, _safe, abbrev in VOLUMES:
        html = out / f"bodyid_jaccard_{abbrev}_heatmap.html"
        csv = out / f"{abbrev}_bodyid_jaccard_ordered.csv"
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        if not (html.is_file() and csv.is_file() and order_csv.is_file()):
            fail(f"bodyid stage skipped but {abbrev} outputs are missing")
        matrix = pd.read_csv(csv, index_col=0)
        results[dataset] = {
            "html": html, "csv": csv, "order_csv": order_csv,
            "shape": matrix.shape}
    return results


def _load_floor_tables():
    floor_dir = FIGS / "floor_scatter"
    names = ["floor_tests_filled.csv", "draw_tests_filled.csv",
             "group_tests_filled.csv", "group_mean_tests_filled.csv"]
    missing = [name for name in names
               if not (floor_dir / name).is_file()]
    if missing:
        fail(f"floor stage skipped but stored tables are missing: {missing}")
    floor = pd.read_csv(floor_dir / "floor_tests_filled.csv")
    filled = pd.read_csv(floor_dir / "draw_tests_filled.csv")
    groups = pd.read_csv(floor_dir / "group_tests_filled.csv")
    group_mean = pd.read_csv(floor_dir / "group_mean_tests_filled.csv")
    floor_def = pd.read_csv(FLOOR / "tables" / "floor_definition.csv")
    added = int(filled["filled"].sum())
    fill_stats = {"added_draws": added,
                  "original_draws": len(filled) - added,
                  "filled_draws": len(filled),
                  "group_rows": len(groups)}
    return floor, filled, groups, group_mean, floor_def, fill_stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stages", default="floor,types,bodyid,vector",
                    help="comma list of floor,types,bodyid,vector,hier "
                         "(default all); hier recomputes the hierarchical "
                         "sensitivity table with the per-metric linkage and "
                         "redraws it; --reuse-hier redraws the stored table; "
                         "the report/manifest always rebuild; use '' for a "
                         "report-only pass")
    ap.add_argument("--reuse-floor", action="store_true",
                    help="read the stored filled floor tables and redraw the "
                         "floor views; no fill and no table rewrite")
    ap.add_argument("--reuse-hier", action="store_true",
                    help="with --stages hier, redraw the stored hierarchical "
                         "table instead of recomputing it")
    ap.add_argument("--morph-run", default=None,
                    help="morphology suite for the vector stage, as a path or "
                         "a trailing stamp; default: the newest suite carrying "
                         "vector_v2 for all three volumes, excluding the "
                         "superseded clock-midline override generation "
                         f"{'/'.join(SUPERSEDED_VECTOR_SUITES)}")
    args = ap.parse_args()
    global MORPH_RUN
    if args.morph_run:
        MORPH_RUN = _resolve_morph_run(args.morph_run)
    print(f"[73] vector_v2 source suite: {MORPH_RUN.name}")
    stages = {s.strip() for s in args.stages.split(",") if s.strip()}
    unknown = stages - {"floor", "types", "bodyid", "vector", "hier"}
    if unknown:
        fail(f"unknown stages {sorted(unknown)}")
    print(f"[73] custom figures — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[73] stages: {sorted(stages) or ['report']}"
          f"{' (reuse floor)' if args.reuse_floor else ''}")
    FIGS.mkdir(parents=True, exist_ok=True)
    order = _type_order()
    floor_dir = FIGS / "floor_scatter"
    floor_dir.mkdir(parents=True, exist_ok=True)
    floor_def = pd.read_csv(FLOOR / "tables" / "floor_definition.csv")
    if "floor" in stages:
        if args.reuse_floor:
            (floor, filled_draws, group_draws, group_mean,
             floor_def, fill_stats) = _load_floor_tables()
        else:
            floor, filled_draws, group_draws, fill_stats = _fill_floor()
            floor.to_csv(floor_dir / "floor_tests_filled.csv", index=False)
            filled_draws.to_csv(floor_dir / "draw_tests_filled.csv",
                                index=False)
            group_draws.to_csv(floor_dir / "group_tests_filled.csv",
                               index=False)
            group_mean = _group_mean_table(group_draws, floor_def)
            group_mean.to_csv(floor_dir / "group_mean_tests_filled.csv",
                              index=False)
        group_mean_draws = _group_mean_draws(group_draws)
        group_mean_draws.to_csv(floor_dir / "group_mean_draws_filled.csv",
                                index=False)
        non_dn3_stats = _non_dn3_stats()
        p71._plot(floor, floor_def,
                  floor_dir / "floor_scatter.png",
                  floor_dir / "floor_scatter.svg")
        _plot_swarm(filled_draws, floor, floor_def,
                    floor_dir / "floor_scatter_swarm.png",
                    floor_dir / "floor_scatter_swarm.svg")
        _plot_group_swarm(group_draws, floor, floor_def,
                          floor_dir / "floor_scatter_group_swarm.png",
                          floor_dir / "floor_scatter_group_swarm.svg")
        _plot_group_mean(group_mean, floor_def,
                         floor_dir / "floor_scatter_group_mean.png",
                         floor_dir / "floor_scatter_group_mean.svg")
        _plot_group_violin(group_draws, non_dn3_stats,
                           floor_dir / "floor_scatter_group_violin.png",
                           floor_dir / "floor_scatter_group_violin.svg")
        hier_csv = floor_dir / "group_tests_hierarchical.csv"
        if args.reuse_floor and hier_csv.is_file():
            hier = pd.read_csv(hier_csv)
        else:
            hier = _hierarchical_groups()
            hier.to_csv(hier_csv, index=False)
        hier_rows = hier.groupby(
            ["group", "dataset", "method", "draw", "k"]).size()
        hier_k = hier.groupby(
            ["group", "dataset", "method", "draw", "k"])["k"].first()
        if not (hier_rows == hier_k).all():
            fail("hierarchical table does not have one row per group")
        _plot_group_violin(
            hier, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_hierarchical.png",
            floor_dir / "floor_scatter_group_violin_hierarchical.svg",
            subtitle="hierarchical cuts on 1 − affinity (complete: jaccard/rank_union; Ward: vector_v2) "
                     "(sensitivity view); each violin = KDE of the k group "
                     "means at that k; each group's value is its mean over 10 "
                     "draws; dashed line = the APDN3 one-group before its split "
                     "/ s-CPDN3 five-group mean",
            ylabel="group Jaccard\n(groups from each method)",
            current=_reference_line_values(), narrow_apdn3=True)
        hier_ns = _hier_nosample_table(floor_dir, args.reuse_floor)
        _plot_group_values(
            hier_ns, non_dn3_stats,
            floor_dir / "floor_scatter_group_values_hierarchical.png",
            floor_dir / "floor_scatter_group_values_hierarchical.svg",
            subtitle="one hierarchical cut per method/k on the full group "
                     "(complete: jaccard/rank_union; Ward: vector_v2); "
                     "points = per-group Jaccard; bar = mean; thin line = ±1 SD",
            current=_reference_line_values())
        _plot_group_violin_seaborn(
            hier_ns, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.png",
            floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.svg",
            subtitle="one hierarchical cut per method/k on the full group; "
                     "Seaborn KDE, bw_adjust 0.6, cut 0, width normalisation; "
                     "fill alpha 0.35, solid quartiles, marker = group mean",
            current=_reference_line_values())
        nosample_csv = floor_dir / "group_tests_nosample.csv"
        if args.reuse_floor and nosample_csv.is_file():
            nosample = pd.read_csv(nosample_csv)
        else:
            nosample = _nosample_groups()
            nosample.to_csv(nosample_csv, index=False)
        cell_rows = nosample.groupby(
            ["group", "dataset", "method", "k"]).size()
        cell_k = nosample.groupby(
            ["group", "dataset", "method", "k"])["k"].first()
        if not (cell_rows == cell_k).all():
            fail("no-sampling table does not have one row per group")
        _plot_group_violin(
            nosample, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_nosample.png",
            floor_dir / "floor_scatter_group_violin_nosample.svg",
            subtitle="single spectral clustering on all neurons (no sampling); "
                     "k = number of groups; each violin = k group means",
            ylabel="group Jaccard\n(groups from each method)")
        _plot_group_values(
            nosample, non_dn3_stats,
            floor_dir / "floor_scatter_group_values_nosample.png",
            floor_dir / "floor_scatter_group_values_nosample.svg",
            subtitle="single spectral clustering per method/k on the full "
                     "group (no sampling); points = per-group Jaccard; "
                     "bar = mean; thin line = ±1 SD",
            current=_reference_line_values())
        _plot_group_violin_seaborn(
            nosample, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_seaborn.png",
            floor_dir / "floor_scatter_group_violin_seaborn.svg",
            subtitle="single spectral clustering per method/k on the full "
                     "group; Seaborn KDE, bw_adjust 0.6, cut 0, width "
                     "normalisation; fill alpha 0.35, solid quartiles, "
                     "marker = group mean",
            current=_reference_line_values())
        if (floor_dir / "floor_scatter_swarm.png").stat().st_size < 50_000:
            fail("the swarm scatter PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_swarm.png").stat().st_size \
                < 50_000:
            fail("the group swarm PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_mean.png").stat().st_size \
                < 50_000:
            fail("the group mean PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_violin.png").stat().st_size \
                < 50_000:
            fail("the group violin PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_violin_hierarchical.png") \
                .stat().st_size < 50_000:
            fail("the hierarchical violin PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_values_hierarchical.png") \
                .stat().st_size < 50_000:
            fail("the hierarchical direct-values PNG is too small")
        if (floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.png") \
                .stat().st_size < 50_000:
            fail("the seaborn hierarchical violin PNG is too small")
        if (floor_dir / "floor_scatter_group_violin_nosample.png").stat() \
                .st_size < 50_000:
            fail("the no-sampling violin PNG is too small — it did not draw")
        for name in ("floor_scatter_group_values_nosample.png",
                     "floor_scatter_group_values_hierarchical.png",
                     "floor_scatter_group_violin_seaborn.png",
                     "floor_scatter_group_violin_hierarchical_seaborn.png"):
            if (floor_dir / name).stat().st_size < 50_000:
                fail(f"{name} is too small — it did not draw")
        for group in GROUPS:
            for dataset, _safe, _abbrev in VOLUMES:
                rows = floor[(floor.group == group)
                             & (floor.dataset == dataset)]
                if rows.empty:
                    fail(f"{group}/{dataset}: no filled floor rows")
                for (method, k), grp in rows.groupby(["method", "k"]):
                    if int(grp["draws"].iloc[0]) != p71.N_DRAWS:
                        fail(f"{group}/{dataset}/{method}/k={k}: "
                             f"{int(grp['draws'].iloc[0])} draws, expected "
                             f"{p71.N_DRAWS}")
    else:
        (floor, filled_draws, group_draws, group_mean,
         floor_def, fill_stats) = _load_floor_tables()
        group_mean_draws = _group_mean_draws(group_draws)
        non_dn3_stats = _non_dn3_stats()
        for name in ("group_mean_draws_filled.csv",
                     "floor_scatter_group_violin.png",
                     "group_tests_hierarchical.csv",
                     "floor_scatter_group_violin_hierarchical.png",
                     "group_tests_nosample.csv",
                     "floor_scatter_group_violin_nosample.png"):
            if not (floor_dir / name).is_file():
                fail(f"floor stage skipped but {name} is missing; run "
                     "--stages floor first")
        hier = pd.read_csv(floor_dir / "group_tests_hierarchical.csv")
        nosample = pd.read_csv(floor_dir / "group_tests_nosample.csv")
    if "hier" in stages and "floor" not in stages:
        if not args.reuse_hier:
            hier = _hierarchical_groups()
            hier.to_csv(floor_dir / "group_tests_hierarchical.csv",
                        index=False)
            rows = hier.groupby(
                ["group", "dataset", "method", "draw", "k"]).size()
            ks = hier.groupby(
                ["group", "dataset", "method", "draw", "k"])["k"].first()
            if not (rows == ks).all():
                fail("hierarchical table does not have one row per group")
            print("[73] recomputed group_tests_hierarchical.csv with "
                  f"{LINKAGE_BY_METHOD}")
        _plot_group_violin(
            hier, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_hierarchical.png",
            floor_dir / "floor_scatter_group_violin_hierarchical.svg",
            subtitle="hierarchical cuts on 1 − affinity (complete: jaccard/rank_union; Ward: vector_v2) "
                     "(sensitivity view); each violin = KDE of the k group "
                     "means at that k; each group's value is its mean over 10 "
                     "draws; dashed line = the APDN3 one-group before its split "
                     "/ s-CPDN3 five-group mean",
            ylabel="group Jaccard\n(groups from each method)",
            current=_reference_line_values(), narrow_apdn3=True)
        hier_ns = _hier_nosample_table(floor_dir, args.reuse_hier)
        _plot_group_values(
            hier_ns, non_dn3_stats,
            floor_dir / "floor_scatter_group_values_hierarchical.png",
            floor_dir / "floor_scatter_group_values_hierarchical.svg",
            subtitle="one hierarchical cut per method/k on the full group "
                     "(complete: jaccard/rank_union; Ward: vector_v2); "
                     "points = per-group Jaccard; bar = mean; thin line = ±1 SD",
            current=_reference_line_values())
        _plot_group_violin_seaborn(
            hier_ns, non_dn3_stats,
            floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.png",
            floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.svg",
            subtitle="one hierarchical cut per method/k on the full group; "
                     "Seaborn KDE, bw_adjust 0.6, cut 0, width normalisation; "
                     "fill alpha 0.35, solid quartiles, marker = group mean",
            current=_reference_line_values())
        if (floor_dir / "floor_scatter_group_violin_hierarchical.png") \
                .stat().st_size < 50_000:
            fail("the hierarchical violin PNG is too small — it did not draw")
        if (floor_dir / "floor_scatter_group_values_hierarchical.png") \
                .stat().st_size < 50_000:
            fail("the hierarchical direct-values PNG is too small")
        if (floor_dir / "floor_scatter_group_violin_hierarchical_seaborn.png") \
                .stat().st_size < 50_000:
            fail("the seaborn hierarchical violin PNG is too small")
        print("[73] redrew the hierarchical violin with the reference "
              "lines")
    type_maps = (_type_heatmaps(order) if "types" in stages
                 else _existing_type_maps(order))
    if "bodyid" in stages:
        body_maps = _bodyid_heatmaps(order)
        params_src = TYPE_RUN / "parameters.json"
        if params_src.is_file():
            shutil.copy2(params_src, FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
                         / "profiling_parameters.json")
    else:
        body_maps = _existing_body_maps()
    if "vector" in stages:
        vector_maps = _bodyid_vector_heatmaps(order)
        params_src = MORPH_RUN / "parameters.json"
        if params_src.is_file():
            shutil.copy2(params_src, FIGS / "bodyid_vector_v2_apdn3_cpdn3ae"
                         / "morphology_parameters.json")
    else:
        vector_maps = _existing_vector_maps()
    zero_csv = FIGS / "bodyid_jaccard_apdn3_cpdn3ae" / "zero_fractions.csv"
    if not zero_csv.is_file() or len(pd.read_csv(zero_csv)) != len(VOLUMES) * 4:
        fail("bodyId zero audit is missing or incomplete")

    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Custom figures — floor, 21 types, APDN3 + s-CPDN3A-E</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1400px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}img{max-width:100%;border:1px solid "
        "#d8dee8;border-radius:6px;margin:8px 0}a{color:#1a5fb4}</style>"
        "</head><body>",
        "<h1>Custom figures</h1>",
        "<h2>1. Floor scatter — three plotted methods at every k</h2>",
        "<p class='note'>The figures plot jaccard, rank_union and vector_v2; "
        "NBLAST is still scored in every stored table but is omitted from "
        "the plots. The gaps in the earlier scatter were high-k draws "
        "where spectral clustering produced a group with fewer than two "
        "neurons; a singleton has no within-group pair, so the minimum was "
        "undefined. In this custom version every failing partition is repaired "
        "by moving the most similar donor neuron (or the donor outlier for an "
        "empty group) until all groups have at least two neurons. "
        f"{fill_stats['added_draws']} draws were filled; the filled flags are "
        "in <code>draw_tests_filled.csv</code>. The plotted point is the "
        "<b>mean</b> of the ten draws and the whiskers are its 95% confidence "
        "interval (t, n=10); the median and 5–95 percentiles remain in the "
        "filled grid for audit.</p>",
        f"<p><a href='floor_scatter/floor_scatter.svg'>SVG</a> · "
        f"<a href='floor_scatter/floor_scatter.png'>PNG</a> · "
        f"<a href='floor_scatter/floor_tests_filled.csv'>filled grid</a></p>",
        "<img src='floor_scatter/floor_scatter.png' alt='floor scatter'>",
        "<p class='note'>The swarm copy keeps the mean markers (s=22 APDN3 / "
        "s=10 s-CPDN3A-E) and adds every raw draw as an s=2 point.</p>",
        f"<p><a href='floor_scatter/floor_scatter_swarm.svg'>swarm SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_swarm.png'>swarm PNG</a></p>",
        "<img src='floor_scatter/floor_scatter_swarm.png' "
        "alt='floor scatter swarm'>",
        "<p class='note'>Group-level view: every group mean is an s=2 point; "
        "rings mark each draw's weakest group and the large markers are the "
        "mean of those per-draw minima. This shows groups above the floor "
        "that the minimum statistic does not plot.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_swarm.svg'>group "
        f"SVG</a> · <a href='floor_scatter/floor_scatter_group_swarm.png'>"
        f"group PNG</a> · "
        f"<a href='floor_scatter/group_tests_filled.csv'>group table</a></p>",
        "<img src='floor_scatter/floor_scatter_group_swarm.png' "
        "alt='group mean swarm'>",
        "<p class='note'>Group mean + errorbar: for each draw average the k "
        "group means, then plot the mean of those per-draw averages and its "
        "95% CI across draws.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_mean.svg'>group-mean "
        f"SVG</a> · <a href='floor_scatter/floor_scatter_group_mean.png'>"
        f"group-mean PNG</a> · "
        f"<a href='floor_scatter/group_mean_tests_filled.csv'>group-mean "
        f"table</a></p>",
        "<img src='floor_scatter/floor_scatter_group_mean.png' "
        "alt='group mean with 95% CI'>",
        "<p class='note'>Violin copy (KDE sensitivity only; the direct per-group values are the primary view below): one KDE per method/k over the k group "
        "means at that k, up to k=30 for s-CPDN3A-E (APDN3 stops at k=6); k "
        "is the number of spectral-cluster groups, not draws, and each "
        "group's value is its mean over the ten hemisphere-balanced draws. "
        "The center is the mean of those group means, drawn with that "
        "method's marker shape. The dotted line and "
        "shaded ±1 SD band are the 14-type non-DN3 cohort, in the volume's "
        "blended theme colour; the DN2 floor is not drawn. The y-axis lower "
        "bound is −0.05.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_violin.svg'>violin "
        f"SVG</a> · <a href='floor_scatter/floor_scatter_group_violin.png'>"
        f"violin PNG</a> · "
        f"<a href='floor_scatter/group_mean_draws_filled.csv'>per-draw group "
        f"means</a></p>",
        "<img src='floor_scatter/floor_scatter_group_violin.png' "
        "alt='group mean violins'>",
        "<p class='note'>Hierarchical KDE sensitivity copy (the direct per-group hierarchical values are below): per-metric linkage on "
        "1 − affinity (complete for jaccard/rank_union; Ward for vector_v2), "
        "cut to k groups on each of the same ten draws. It is "
        "the nested, classification-side reading; the floor scatter and the "
        "violin above remain spectral. On the stored draws it preserves the "
        "APDN3 k=2 pass and still leaves s-CPDN3A-E below the floor, but its "
        "minimum is generally lower at high k (singleton cuts are repaired). "
        "The dashed line has one reference per row: APDN3's one-group "
        "similarity before its split (all 12 neurons pooled) and the mean of "
        "the five current s-CPDN3 subtype means. For APDN3 the gap to the "
        "k-group violins is the regrouping gain; for s-CPDN3 the line is the "
        "current five-group state. Each panel also prints the share of "
        "2-neuron groups and their mean range: those small hierarchical "
        "cuts are the long tails."
        "</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_violin_hierarchical"
        f".svg'>hierarchical violin SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_violin_hierarchical.png'>"
        f"hierarchical PNG</a> · "
        f"<a href='floor_scatter/group_tests_hierarchical.csv'>hierarchical "
        f"group table</a></p>",
        "<img src='floor_scatter/floor_scatter_group_violin_hierarchical"
        ".png' alt='hierarchical group mean violins'>",
        "<p class='note'>No-sampling KDE sensitivity copy (the direct per-group values are below): one spectral clustering on all "
        "neurons per method/k (no hemisphere-balanced draws). Each violin "
        "is the k group Jaccard means; the center is their mean. NBLAST "
        "rows stay in the table (its contralateral affinities are zeroed "
        "before clustering) but are not plotted; vector_v2 keeps them.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_violin_nosample.svg'>"
        f"no-sampling violin SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_violin_nosample.png'>"
        f"no-sampling PNG</a> · "
        f"<a href='floor_scatter/group_tests_nosample.csv'>no-sampling group "
        f"table</a></p>",
        "<img src='floor_scatter/floor_scatter_group_violin_nosample.png' "
        "alt='no-sampling group mean violins'>",
        "<p class='note'>Direct per-group values (no resampling): one "
        "clustering or one hierarchical cut per method/k on the full group; "
        "every group is one point at its within-group Jaccard, the short bar "
        "is the mean, and the thin vertical line is ±1 SD. The spectral copy "
        "uses the same full-group clustering as the no-sampling table; the "
        "hierarchical copy uses complete linkage for jaccard/rank_union and "
        "Ward for vector_v2. No draws, no KDE.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_values_nosample.svg'>"
        f"direct values (spectral) SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_values_nosample.png'>"
        f"direct values (spectral) PNG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_values_hierarchical.svg'>"
        f"direct values (hierarchical) SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_values_hierarchical.png'>"
        f"direct values (hierarchical) PNG</a> · "
        f"<a href='floor_scatter/group_tests_hierarchical_nosample.csv'>"
        f"hierarchical no-sampling table</a></p>",
        "<img src='floor_scatter/floor_scatter_group_values_nosample.png' "
        "alt='direct per-group Jaccard values'>",
        "<p class='note'>Seaborn KDE trial on the same direct per-group values: "
        "<code>bw_adjust=0.6</code>, <code>cut=0</code>, "
        "<code>density_norm='width'</code>, fill at alpha 0.35, solid "
        "Q1–Q3 and median marks, and the method marker at the group mean. "
        "The direct-value figures above remain the primary view.</p>",
        f"<p><a href='floor_scatter/floor_scatter_group_violin_seaborn.svg'>"
        f"seaborn spectral SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_violin_seaborn.png'>"
        f"seaborn spectral PNG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_violin_hierarchical_seaborn.svg'>"
        f"seaborn hierarchical SVG</a> · "
        f"<a href='floor_scatter/floor_scatter_group_violin_hierarchical_seaborn.png'>"
        f"seaborn hierarchical PNG</a></p>",
        "<img src='floor_scatter/floor_scatter_group_violin_seaborn.png' "
        "alt='seaborn per-group Jaccard violins'>",
        "<h2>2. 21-type Jaccard (type average of bodyIds)</h2>",
        "<p class='note'>Rows and columns follow <code>docs/type_order.md</code> "
        "with <b>APDN3 and l-CPDN3 swapped</b>, so the APDN3 + s-CPDN3A-E "
        "block is contiguous. A solid frame marks that block, and each page "
        "embeds the bodyId-level expansion below the type-average heatmap. "
        "No clustering; three per-dataset vispath heatmaps, each on a white → "
        "dataset-theme ramp (80% theme + 20% Jaccard red).</p>",
    ]
    for ds, _safe, abbrev in VOLUMES:
        info = type_maps[ds]
        lines.append(f"<p><b>{ds}</b> — <a href='{info['html'].relative_to(FIGS)}'>"
                     f"heatmap</a> · <a href='{info['csv'].relative_to(FIGS)}'>"
                     f"CSV</a></p>")
    inter = type_maps.get("inter_dataset")
    if inter:
        lines.append(
            "<p><b>Inter-dataset (3 dataset pairs × 21 types)</b> — "
            f"<a href='{inter['html'].relative_to(FIGS)}'>heatmap</a> · "
            f"<a href='{inter['csv'].relative_to(FIGS)}'>CSV</a> "
            "(types as columns, colorbar 0–0.6)</p>")
    lines += [
        "<h2>3. APDN3 + s-CPDN3A-E bodyId Jaccard</h2>",
        "<p class='note'>The 21-type profiling run's bodyId Jaccard matrix, "
        "subset to APDN3 + s-CPDN3A-E; the axes are grouped by the six type "
        "names in the documented type order, and the bodyIds are clustered "
        "within each type (average linkage on 1 − Jaccard). No global "
        "clustering. Columns run APDN3 → E left to right; the y-axis is "
        "reversed so APDN3 is at the top, with the matrix and CSV both in "
        "canonical APDN3 → E order. The visible label button collapses the six "
        "type labels, and a dashed frame encloses each type's diagonal "
        "sub-matrix.</p>",
    ]
    for ds, _safe, abbrev in VOLUMES:
        info = body_maps[ds]
        lines.append(f"<p><b>{ds}</b> — <a href='{info['html'].relative_to(FIGS)}'>"
                     f"heatmap</a> · <a href='{info['csv'].relative_to(FIGS)}'>"
                     f"CSV</a> · <a href='{info['order_csv'].relative_to(FIGS)}'>"
                     f"axis order</a></p>")
    lines.append("<p><a href='bodyid_jaccard_apdn3_cpdn3ae/"
                 "zero_fractions.csv'>zero audit</a></p>")
    lines += [
        "<h2>4. APDN3 + s-CPDN3A-E bodyId vector_v2</h2>",
        "<p class='note'>The 21-type morphology suite's bodyId vector_v2 "
        "cosine, subset to the same six labels; the bodyIds are clustered "
        "<b>within each type on vector_v2</b> (average linkage on 1 − "
        "vector_v2), so this axis order is metric-specific and is not "
        "cell-aligned with section 3. The colorbar is truncated to 0 … 1 "
        "with 0.2 steps; values below 0 are outside its domain and render "
        "in the #FAFAFA (RGB 250,250,250) zero colour, while 0 → 1 runs to "
        "the dataset theme. The data and hover keep the true negative "
        "(anti-similar) values. The six type blocks, dotted frames, reversed y-axis and "
        "label button match the Jaccard pages. Source suite: the corrected 2026-10-20 morphology "
        "generation; the 2026-10-21 clock-midline override generation is "
        "excluded because its FAFB values are inflated (its cache predates "
        "DROCAT 466f3388).</p>",
    ]
    for ds, _safe, abbrev in VOLUMES:
        info = vector_maps[ds]
        lines.append(f"<p><b>{ds}</b> — <a href='{info['html'].relative_to(FIGS)}'>"
                     f"heatmap</a> · <a href='{info['csv'].relative_to(FIGS)}'>"
                     f"CSV</a> · <a href='{info['order_csv'].relative_to(FIGS)}'>"
                     f"axis order</a></p>")
    lines.append("</body></html>")
    (FIGS / "report.html").write_text("\n".join(lines), encoding="utf-8")
    readme = [
        "# Custom figures",
        "",
        "1. `floor_scatter/` — the hemisphere-balanced floor scatter with the "
        "three plotted methods at every k (jaccard, rank_union, vector_v2); "
        "NBLAST stays in the tables but is omitted from the figures. Points "
        "are draw **means** and whiskers are "
        "their 95% confidence intervals (t, n=10); the median and 5–95 "
        "percentiles are retained in the grid. Missing high-k draws were "
        "repaired to a minimum group size of 2; filled rows are flagged. "
        "`floor_scatter_swarm.png/svg` is a second copy that keeps the mean "
        "markers and adds every raw draw as an s=2 point. "
        "`floor_scatter_group_swarm.png/svg` shows every group mean as an s=2 "
        "point, rings each draw's weakest group and overlays the mean of those "
        "minima; `group_tests_filled.csv` stores one row per group per draw. "
        "`floor_scatter_group_mean.png/svg` takes the average of the k group "
        "means per draw and plots its mean with a 95% CI across draws; "
        "`group_mean_tests_filled.csv` stores that aggregate. "
        "`floor_scatter_group_violin.png/svg` replaces the errorbar with a "
        "violin of each group's mean across the ten draws (k values; up to "
        "k=30 for s-CPDN3A-E; k is the group count and the ten draws are "
        "hemisphere-balanced subsamples); the center is "
        "the mean in each method's marker shape. The dotted line and ±1 SD "
        "band are the 14 non-DN3 types in the volume's blended theme colour; "
        "no DN2 floor. The y lower bound is −0.05. "
        "`group_mean_draws_filled.csv` stores the per-draw averages used by "
        "the CI copy. `floor_scatter_group_violin_hierarchical.png/svg` "
        "repeats the violin for per-metric hierarchical cuts (complete: "
        "nested sensitivity view, same ten draws and k≤30); "
        "`group_tests_hierarchical.csv` stores its per-draw group means. "
        "`floor_scatter_group_violin_nosample.png/svg` repeats "
        "the violin with one clustering on the full group per k (no "
        "sampling); `group_tests_nosample.csv` stores the k group means "
        "for every method, including NBLAST (contralateral affinities "
        "zeroed) though only the three plotted methods are drawn. ",
        "2. `jaccard_21types/` — per-dataset type-average bodyId Jaccard "
        "plus the inter-dataset 3 dataset-pair × 21 type page, "
        "rows/columns in `docs/type_order.md` order with **APDN3 and "
        "l-CPDN3 swapped** so the APDN3 + s-CPDN3A-E block is contiguous; a "
        "solid frame marks that block and each page embeds the bodyId-level "
        "expansion. No clustering; vispath heatmaps on a white → dataset-theme "
        "ramp (80% theme + 20% Jaccard red).",
        "3. `bodyid_jaccard_apdn3_cpdn3ae/` — the 21-type profiling run's "
        "bodyId Jaccard subset to APDN3 + s-CPDN3A-E, grouped by type name and "
        "clustered within each type. Columns run APDN3 → E; the reversed "
        "y-axis puts APDN3 at the top while the matrix stays in canonical "
        "order. The visible label button toggles the six "
        "type labels, and a dashed frame encloses each type's diagonal "
        "sub-matrix. `zero_fractions.csv` audits the zero pattern per block.",
        "4. `bodyid_vector_v2_apdn3_cpdn3ae/` — the 21-type morphology "
        "suite's bodyId vector_v2 cosine subset to APDN3 + s-CPDN3A-E, with "
        "bodyIds clustered **within each type on vector_v2** (average linkage "
        "on 1 − vector_v2); the axis order is therefore metric-specific, not "
        "the Jaccard order. The colorbar is truncated to 0…1 with 0.2 steps; "
        "values below 0 are outside its domain and take the #FAFAFA "
        "(RGB 250,250,250) zero colour, while the data and hover keep the "
        "true negative values; the type frames and label toggle match the "
        "Jaccard pages. The source is the corrected 2026-10-20 suite; "
        "the 2026-10-21 clock-midline override generation is excluded as "
        "inflated (its cache predates DROCAT 466f3388).",
        "",
        "Open `report.html` (or run `open_report_in_chrome.command`) for links "
        "to every heatmap and the floor figure.",
        "",
    ]
    (FIGS / "README.md").write_text("\n".join(readme), encoding="utf-8")
    launcher = FIGS / "open_report_in_chrome.command"
    launcher.write_text(
        "#!/bin/zsh\nset -e\ncd \"$(dirname \"$0\")\"\n"
        "PORT=$(python3 - <<'PY'\nimport socket\n"
        "s = socket.socket(); s.bind(('127.0.0.1', 0))\n"
        "print(s.getsockname()[1]); s.close()\nPY\n)\n"
        "nohup python3 -m http.server \"$PORT\" --bind 127.0.0.1 "
        ">/tmp/drocat_custom_figures.log 2>&1 &\nsleep 1\n"
        "open -a \"Google Chrome\" \"http://127.0.0.1:$PORT/report.html\" "
        "2>/dev/null || open \"http://127.0.0.1:$PORT/report.html\"\n",
        encoding="utf-8")
    launcher.chmod(0o755)

    record = be.new_record("type_mapper-custom-figures")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stages": sorted(stages) or ["report"],
        "run_kind": (
            "hierarchical table recomputed with the per-metric linkage; "
            "floor grid reused" if stages == {"hier"} and not args.reuse_hier
            else "hierarchical violin redraw from the stored table"
            if stages == {"hier"} else "custom figures generation"),
        "reused_floor": bool(args.reuse_floor or "floor" not in stages),
        "method": "custom floor scatter (min-size-2 repair) from the 21-type "
                  "profiling matrices plus raw-draw and group-mean swarm "
                  "copies and a per-metric hierarchical sensitivity "
                  "violin (jaccard, rank_union and vector_v2 plotted; NBLAST "
                  "scored in the tables but not drawn), 21-type "
                  "vispath heatmaps on dataset-theme ramps with APDN3 and "
                  "l-CPDN3 swapped and a framed APDN3+s-CPDN3A-E block that "
                  "embeds the bodyId expansion, bodyId heatmaps subset from "
                  "the 21-type profiling matrix with within-type clustering, "
                  "the reversed y-axis putting APDN3 at the top and a "
                  "type-label toggle, plus bodyId vector_v2 pages clustered "
                  "within type on vector_v2 with a diverging -1..1 scale; the "
                  "hierarchical violin carries the APDN3 one-group-before "
                  "and s-CPDN3 five-group mean as dashed references",
        "type_order": order,
        "display_order": type_maps[VOLUMES[0][0]]["display_order"],
        "display_order_note": "docs/type_order.md with APDN3 and l-CPDN3 "
                              "swapped so APDN3 + s-CPDN3A-E is contiguous",
        "floor_fill": fill_stats,
        "floor_rows": int(len(floor)),
        "floor_draws": int(len(filled_draws)),
        "group_rows": int(fill_stats["group_rows"]),
        "non_dn3_mean": {k: round(float(v["mean"]), 6)
                        for k, v in non_dn3_stats.items()},
        "non_dn3_sd": {k: round(float(v["sd"]), 6)
                      for k, v in non_dn3_stats.items()},
        "non_dn3_labels": sorted(pd.read_csv(
            FLOOR / "tables" / "non_dn3_within.csv")["settled_label"]
            .unique().tolist()),
        "hierarchical_rows": int(len(hier)),
        "hierarchical": {
            "linkage_by_method": LINKAGE_BY_METHOD,
            "linkage": "per-metric: complete for jaccard/rank_union; ward for vector_v2", "metric": "1 - affinity",
            "linkage_rationale": "metric-specific: complete for the "
                                 "non-Euclidean Jaccard and rank-union "
                                 "distances; Ward for vector_v2 because its "
                                 "whitened cosine is proportional to squared "
                                 "Euclidean distance",
            "sampling": "same 10 hemisphere-balanced draws",
            "methods": list(p71.PLOT_METHODS),
            "repaired_partitions": int(hier.groupby(
                ["group", "dataset", "method", "draw", "k"])["repaired"]
                .first().sum()),
            "k_max_cpdn3ae": 30,
            "role": "sensitivity view; the floor test remains spectral"},
        "nosample_rows": int(len(nosample)),
        "nosample": {"sampling": False,
                     "clustering": "SpectralClustering(precomputed, kmeans, n_init=50, random_state=0)",
                     "nb_contra_excluded": True,
                     "k_max_cpdn3ae": 30},
        "violin": {"k_max_cpdn3ae": 30, "dn2_floor": False,
                   "center": "mean", "center_markers": "per method",
                   "cohort_color": "dataset theme blend",
                   "method_order": list(p71.PLOT_METHODS),
                   "scores_all": list(p71.METHODS),
                   "method_colors": {m: p71.METHODS[m][1]
                                     for m in p71.METHODS},
                   "figure_width_in": 16.8,
                   "axis_width_increase": 1.2,
                   "distribution": "per-group mean across draws (k values)",
                   "clustering": "SpectralClustering(precomputed, kmeans, n_init=50, random_state=0)",
                   "k_semantics": "number of groups",
                   "draw_semantics": "hemisphere-balanced subsample",
                   "within_k_spacing": 0.17,
                   "method_saturation": 0.7,
                   "edges": {"violin": True, "center": False},
                   "alpha": {"violin": 0.35, "center": 0.6},
                   "marker_sizes": {"default": 12, "vector_v2": 18},
                   "reference_line": {
                       "style": "dashed #2b2b2b",
                       "groups": "APDN3 = all 12 neurons as one group before its split; "
                                 "s-CPDN3A-E = mean of the five current subtype means",
                       "values": _reference_line_values()}},
        "type_heatmaps": {ds: {
            "html": str(v["html"].relative_to(FIGS)),
            "csv": str(v["csv"].relative_to(FIGS)),
            "shape": list(v["shape"]),
            "display_order": v["display_order"],
            "frame": list(v["frame"])} for ds, v in type_maps.items()},
        "bodyid_heatmaps": {ds: {
            "html": str(v["html"].relative_to(FIGS)),
            "csv": str(v["csv"].relative_to(FIGS)),
            "order_csv": str(v["order_csv"].relative_to(FIGS)),
            "shape": list(v["shape"]),
            "canvas_margins": v.get("canvas_margins", {})}
            for ds, v in body_maps.items()},
        "vector_heatmaps": {ds: {
            "html": str(v["html"].relative_to(FIGS)),
            "csv": str(v["csv"].relative_to(FIGS)),
            "order_csv": str(v["order_csv"].relative_to(FIGS)),
            "shape": list(v["shape"]),
            "value_range": v.get("value_range", []),
            "canvas_margins": v.get("canvas_margins", {})}
            for ds, v in vector_maps.items()},
        "vector_colorbar": {
            "zmin": 0.0, "zmax": 1.0, "tick_step": 0.2,
            "ticks": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            "below_zero": "outside the bar; clamped to the #FAFAFA zero "
                          "colour (data and hover keep the true values)",
            "zero_colour": "#FAFAFA"},
        "profiling_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "morphology_run": str(MORPH_RUN.relative_to(be.PROJECT)),
        "superseded_vector_suites": list(SUPERSEDED_VECTOR_SUITES),
        "vector_source_rule": "newest morphology suite carrying vector_v2 for "
                              "all three volumes, excluding the 2026-10-21 "
                              "clock-midline override generation (inflated "
                              "FAFB; predates DROCAT 466f3388); --morph-run "
                              "overrides",
        "bodyid_matrices": {ds: {
            "path": str(v["csv"].relative_to(be.PROJECT)),
            "sha256": sha256(v["csv"])} for ds, v in body_maps.items()},
        "vector_matrices": {ds: {
            "path": str(v["csv"].relative_to(be.PROJECT)),
            "sha256": sha256(v["csv"])} for ds, v in vector_maps.items()},
        "gates": [
            "ten draws for every group/volume/method/k in the filled floor grid",
            "every filled partition has all groups at least two neurons",
            "the filled group table covers every group of every draw",
            "the group swarm PNG is above 50 KB",
            "the group mean-with-CI PNG is above 50 KB",
            "the group violin PNG is above 50 KB",
            "the hierarchical table has one row per group per draw",
            "the hierarchical violin PNG is above 50 KB",
            "the no-sampling table has one row per group",
            "the no-sampling violin PNG is above 50 KB",
            "21-type matrices are 21x21 with APDN3 and l-CPDN3 swapped from "
            "the documented order; the frame spans the six "
            "APDN3+s-CPDN3A-E types",
            "the 21-type pages embed the bodyId-level expansion",
            "the bodyId matrices are the 21-type profiling matrix subset to all six labels",
            "the bodyId zero audit covers the four blocks on all three volumes",
            "the vector_v2 bodyId pages cluster within type on "
            "1 − vector_v2 and share one margin pair",
            "every heatmap HTML is above 200 KB and names every ordered node",
            "report and README present",
        ],
        "outputs": {
            str(p.relative_to(FIGS)): {"bytes": p.stat().st_size,
                                       "sha256": sha256(p)}
            for p in sorted(FIGS.rglob("*"))
            if p.is_file() and p.name != "open_report_in_chrome.command"
            and "bodyid_jaccard_apdn3_cpdn3ae/run/" not in str(p)
        },
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[73] figures: {FIGS}")
    print(f"[73] record: {record}")
    print("[73] ALL GATES GREEN")


if __name__ == "__main__":
    main()
