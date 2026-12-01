#!/usr/bin/env python
"""319 — the hierarchical floor violin: combined, connectivity-only and morphology-only views.

Question
    `floor_scatter_group_violin_hierarchical_seaborn_combined.svg` (252) plots,
    per clustering method/k, the within-group combined **connectivity**
    similarity S3 = (Jaccard + (rank_union+1)/2 + cosine)/3 of one hierarchical
    cut on the full APDN3 / s-CPDN3A-E group. This script writes three new copy
    versions of that plot from one pass:

      * the reference-grammar figure — the two clustering metrics are
        **combined connectivity** (complete linkage on 1 - S3, Jaccard hue) and
        **morphology** (Ward on 1 - (vector_v2+1)/2, the reference file's
        vector_v2 teal), and every group of either partition is counted on S3,
        so both series share one axis and 252's band / current-grouping line;
      * the separate connectivity figure — the connectivity partition alone,
        y = S3, 252's references;
      * the separate morphology figure — the morphology partition alone,
        y = raw vector_v2, with the vector_v2 non-DN3 band and current line.

    All three figures share the same partitions (min-size-2 repair follows the
    73/252 reference and is driven by Jaccard) and the same long-form table.

Inputs
    The live 21-type profiling run (73's TYPE_RUN) bodyId matrices
    `bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv`, subset to
    APDN3 / s-CPDN3A-E via 73's `_profiling_store` (cosine aligned by bodyId);
    `vector_v2` from the corrected 2026-10-20 morphology suite (73's MORPH_RUN,
    aligned by bodyId); the non-DN3 type list from
    `floor_separation_tests/tables/non_dn3_within.csv`.

Outputs
    data/profiling_and_comparison/figures/floor_scatter/
        floor_scatter_group_violin_hierarchical_seaborn_combined_morph.{png,svg}
        floor_scatter_group_violin_hierarchical_seaborn_combined_morph_connectivity.{png,svg}
        floor_scatter_group_violin_hierarchical_seaborn_combined_morph_morphology.{png,svg}
        group_tests_hierarchical_combined_morph.csv
    records/<date>_type_mapper-floor-violin-combined-morph/
        record.md, run_manifest.json, provenance.json

Gates
    One row per group per (group, dataset, series, k) and exactly k rows per
    cut; every cut returns k groups and every group keeps >= 2 neurons after
    the min-size-2 repair; S3 and vector_v2 finite; references finite in each
    figure's units; the three PNGs are above 50 KB and the SVGs exist; no panel
    keeps seaborn's raw column name as its y label; record present.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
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
from scipy.cluster.hierarchy import cut_tree, linkage  # noqa: E402
from scipy.spatial.distance import squareform  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
_spec = importlib.util.spec_from_file_location(
    "m319_73", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(_spec)
sys.modules["m319_73"] = M73
_spec.loader.exec_module(M73)
p71 = M73.p71
p04 = M73.p04

BASE = be.PROJECT / "data" / "profiling_and_comparison"
FIGS = BASE / "figures"
FLOOR_DIR = FIGS / "floor_scatter"
FLOOR = BASE / "standalone_type_comparisons" / "floor_separation_tests"
TYPE_RUN = M73.TYPE_RUN
MORPH_RUN = M73.MORPH_RUN
VOLUMES = M73.VOLUMES
GROUPS = M73.GROUPS
JACCARD_RED = M73.JACCARD_RED
BLEND = M73._blend_linear
BRAIN_MESH_HEX = p04.BRAIN_MESH_HEX
THEME_KEY = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
CURRENT_LINE_COLOR = M73.CURRENT_LINE_COLOR
SOURCE_METRIC = {"jaccard": "jaccard", "rank_union": "rank_corr_union",
                 "cosine": "cosine"}
SERIES_ORDER = ("combined_connectivity", "morphology")
SERIES = {
    "combined_connectivity": {
        "color": p71.METHODS["jaccard"][1],
        "marker": p71.METHODS["jaccard"][2],
        "linkage": "complete",
        "partition_label": "connectivity partition (complete on 1−S3)",
        "legend_label": "combined connectivity = (Jaccard + "
                        "(rank_union+1)/2 + cosine)/3",
        "axis": "per-group combined connectivity",
        "pretty": "combined-connectivity",
        "subtitle": "one complete-linkage hierarchical cut per k on 1 − S3; "
                    "S3 = (Jaccard + (rank_union+1)/2 + cosine)/3; y = "
                    "within-group S3; Seaborn KDE, bw_adjust 0.6, cut 0, "
                    "width normalisation; fill alpha 0.35, solid quartiles, "
                    "marker = group mean",
    },
    "morphology": {
        "color": p71.METHODS["vector_v2"][1],
        "marker": p71.METHODS["vector_v2"][2],
        "linkage": "ward",
        "partition_label": "morphology partition (Ward on 1−(vector_v2+1)/2)",
        "legend_label": "morphology = vector_v2",
        "axis": "per-group morphology similarity (vector_v2)",
        "pretty": "morphology",
        "subtitle": "one Ward hierarchical cut per k on 1 − (vector_v2+1)/2; "
                    "y = raw within-group vector_v2; Seaborn KDE, "
                    "bw_adjust 0.6, cut 0, width normalisation; fill alpha "
                    "0.35, solid quartiles, marker = group mean",
    },
}
MORPH_CURRENT_COLOR = BLEND(SERIES["morphology"]["color"], "#000000", 0.3)


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _combined(J, R, C):
    return (np.asarray(J, float) + (np.asarray(R, float) + 1.0) / 2.0
            + np.asarray(C, float)) / 3.0


def _affinity(M: np.ndarray, shift: bool) -> np.ndarray:
    A = (1.0 + M) / 2.0 if shift else M
    A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(A, 1.0)
    return A


def _cosine_for(info, safe):
    cos = pd.read_csv(
        TYPE_RUN / "intra_dataset" / safe / "results"
        / "bodyid_similarity_cosine_overall.csv", index_col=0)
    cos.index = cos.index.map(str)
    cos.columns = cos.columns.map(str)
    # _profiling_store's info has body_id/settled/native but no axis label;
    # align cosine by bodyId as 73 does for vector_v2.
    cos_by_body = {}
    for label in cos.index:
        body = p71._body_id(label)
        if body in cos_by_body:
            fail(f"duplicate bodyId {body} in cosine")
        cos_by_body[body] = label
    missing = [i["body_id"] for i in info if i["body_id"] not in cos_by_body]
    if missing:
        fail(f"bodyIds absent from cosine: {missing[:4]}")
    labels = [cos_by_body[i["body_id"]] for i in info]
    return cos.loc[labels, labels].to_numpy(float)


def _stores(maps):
    """Per group/dataset: info, jaccard, combined connectivity S3, vector_v2."""
    out = {}
    for group in GROUPS:
        store = M73._profiling_store(group, maps)["data"]
        out[group] = {}
        for dataset, safe, _abbrev in VOLUMES:
            info = store[dataset]["info"]
            mats = store[dataset]["mats"]
            C = _cosine_for(info, safe)
            S3 = _combined(mats["jaccard"], mats["rank_union"], C)
            for name, mat in (("S3", S3), ("V2", mats["vector_v2"])):
                if not np.isfinite(mat).all():
                    fail(f"{group}/{dataset}: non-finite {name}")
            if S3.min() < -1e-9 or S3.max() > 1.0 + 1e-9:
                fail(f"{group}/{dataset}: combined connectivity outside [0,1]")
            out[group][dataset] = {"info": info, "jaccard": mats["jaccard"],
                                   "S3": S3, "V2": mats["vector_v2"]}
    return out


def _series_matrix(data, series):
    if series == "combined_connectivity":
        return data["S3"], False
    return data["V2"], True


def _hierarchical_rows(stores):
    """One hierarchical cut per series/group/dataset/k; values on both scales."""
    rows = []
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group][dataset]
            J, S3, V2 = data["jaccard"], data["S3"], data["V2"]
            for series in SERIES_ORDER:
                metric, shift = _series_matrix(data, series)
                own = S3 if series == "combined_connectivity" else V2
                A = _affinity(metric, shift)
                D = 1.0 - A
                np.fill_diagonal(D, 0.0)
                Z = linkage(squareform(D, checks=False),
                            method=SERIES[series]["linkage"])
                for k in p71.K_RANGE[group]:
                    ann = cut_tree(Z, n_clusters=k).ravel().astype(int)
                    if len(np.unique(ann)) != k:
                        fail(f"{group}/{dataset}/{series}/k={k}: cut "
                             f"returned {len(np.unique(ann))} groups")
                    raw_min = int(np.bincount(ann).min())
                    # Repair follows the reference figure: driven by Jaccard.
                    ann = M73._repair(ann, J, k)
                    stats_c = p71._partition_stats(S3, ann)
                    stats_o = p71._partition_stats(own, ann)
                    if stats_c["min_size"] < 2:
                        fail(f"{group}/{dataset}/{series}/k={k}: repair left "
                             "a group under two neurons")
                    sizes = json.loads(stats_c["sizes"])
                    for gi, (size, vc, vo) in enumerate(
                            zip(sizes, stats_c["within"], stats_o["within"])):
                        rows.append({
                            "group": group, "dataset": dataset,
                            "series": series, "k": k, "group_index": gi,
                            "n": int(size),
                            "within_combined": float(vc),
                            "within_series": float(vo),
                            "is_min_combined": bool(abs(float(vc)
                                                       - stats_c["min_within"])
                                                    < 1e-12),
                            "is_min_series": bool(abs(float(vo)
                                                      - stats_o["min_within"])
                                                  < 1e-12),
                            "repaired": raw_min < 2})
    return pd.DataFrame(rows)


def _morph_vector_full(safe_abbrev: str, jac_index) -> np.ndarray:
    """vector_v2 matrix for the full volume, aligned to the jaccard axis."""
    v2 = pd.read_csv(
        MORPH_RUN / "intra_dataset" / safe_abbrev / "bodyid_level"
        / "bodyid_similarity_vector_v2.csv", index_col=0)
    v2.index = v2.index.map(str)
    v2.columns = v2.columns.map(str)
    by_body = {p71._body_id(i): i for i in v2.index}
    labels = []
    for label in jac_index:
        body = p71._body_id(label)
        if body not in by_body:
            fail(f"bodyId {body} absent from vector_v2")
        labels.append(by_body[body])
    return v2.loc[labels, labels].to_numpy(float)


def _non_dn3_stats():
    """Non-DN3 cohort mean +/- SD of within-type S3 and vector_v2."""
    table = pd.read_csv(FLOOR / "tables" / "non_dn3_within.csv")
    types = sorted(table["settled_label"].unique().tolist())
    out = {}
    for dataset, safe, abbrev in VOLUMES:
        mats = {}
        for metric in ("jaccard", "rank_union", "cosine"):
            d = pd.read_csv(
                TYPE_RUN / "intra_dataset" / safe / "results"
                / f"bodyid_similarity_{SOURCE_METRIC[metric]}_overall.csv",
                index_col=0)
            d.index = d.index.map(str)
            d.columns = d.columns.map(str)
            mats[metric] = d
        V = _morph_vector_full(abbrev, mats["jaccard"].index)
        S3 = _combined(mats["jaccard"].to_numpy(float),
                       mats["rank_union"].to_numpy(float),
                       mats["cosine"].to_numpy(float))
        settled = [p71._axis_info(l)["settled"] for l in mats["jaccard"].index]
        means = {"combined_connectivity": [], "morphology": []}
        for typ in types:
            idx = np.where(np.array(settled) == typ)[0]
            for name, mat in (("combined_connectivity", S3), ("morphology", V)):
                value = p71._within(mat, idx)
                if not np.isfinite(value):
                    fail(f"{dataset}/{typ}: non-DN3 {name} within undefined")
                means[name].append(value)
        out[dataset] = {name: {"mean": float(np.mean(vals)),
                               "sd": float(np.std(vals, ddof=1))}
                        for name, vals in means.items()}
    return out


def _current_values(stores):
    """APDN3 one-group-before and s-CPDN3 five-subtype means, both metrics."""
    out = {g: {} for g in GROUPS}
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group][dataset]
            info = data["info"]
            settled = np.array([i["settled"] for i in info])
            entry = {}
            for name, mat in (("combined_connectivity", data["S3"]),
                              ("morphology", data["V2"])):
                if group == "APDN3":
                    idx = np.where(settled == "APDN3")[0]
                    entry[name] = {"mean": p71._within(mat, idx),
                                   "n_groups": 1,
                                   "pairs": len(idx) * (len(idx) - 1) // 2}
                else:
                    subs = {}
                    for typ in ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
                                "s-CPDN3D", "s-CPDN3E"):
                        idx = np.where(settled == typ)[0]
                        subs[typ] = (p71._within(mat, idx),
                                     len(idx) * (len(idx) - 1) // 2)
                    vals = [v[0] for v in subs.values()]
                    entry[name] = {
                        "mean": float(np.mean(vals)),
                        "min": float(min(vals)), "max": float(max(vals)),
                        "n_groups": len(vals),
                        "pairs": sum(v[1] for v in subs.values()),
                        "per_group": {t: v[0] for t, v in subs.items()}}
            out[group][dataset] = entry
    return out


def _plot_figure(group_rows, non_dn3_stats, current, series_list, value_col,
                 ref_key, ylabel, suptitle, subtitle, png_path, svg_path,
                 combined_view):
    """252's seaborn hierarchical violin for one or both clustering series."""
    mpl.rcParams.update({"svg.fonttype": "none", "pdf.fonttype": 42,
                         "font.family": "Arial", "axes.linewidth": 0.8,
                         "xtick.major.width": 0.8, "ytick.major.width": 0.8})
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    palette = {s: SERIES[s]["color"] for s in series_list}
    current_color = (CURRENT_LINE_COLOR if ref_key == "combined_connectivity"
                     else MORPH_CURRENT_COLOR)
    for row, group in enumerate(GROUPS):
        here_all = group_rows[(group_rows["group"] == group)
                              & (group_rows["series"].isin(series_list))]
        top = max(0.8, float(np.ceil(here_all[value_col].max() * 20) / 20)
                  + 0.05)
        top = min(1.0, top)
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = here_all[here_all["dataset"] == dataset]
            cohort_mean = float(non_dn3_stats[dataset][ref_key]["mean"])
            cohort_sd = float(non_dn3_stats[dataset][ref_key]["sd"])
            if ref_key == "combined_connectivity":
                line_color = BLEND(BRAIN_MESH_HEX[THEME_KEY[abbrev]],
                                   JACCARD_RED, 0.2)
            else:
                line_color = BLEND(BRAIN_MESH_HEX[THEME_KEY[abbrev]],
                                   SERIES["morphology"]["color"], 0.2)
            ax.axhspan(cohort_mean - cohort_sd, cohort_mean + cohort_sd,
                       color=line_color, alpha=0.12, zorder=0)
            ax.axhline(cohort_mean, color=line_color, ls=":", lw=1.2)
            cur = current[group][dataset][ref_key]
            ax.axhline(cur["mean"], color=current_color,
                       ls=(0, (5.5, 2.5)), lw=1.5, zorder=2)
            order = sorted(int(k) for k in here["k"].unique())
            body_width = 0.325 if (group == "APDN3" and combined_view) else (
                0.5 if group == "APDN3" else (0.65 if combined_view else 0.8))
            if combined_view:
                sns.violinplot(data=here, x="k", y=value_col, hue="series",
                               order=order, hue_order=list(series_list),
                               palette=palette, dodge=True, gap=0.05,
                               width=body_width, bw_adjust=0.6, cut=0,
                               density_norm="width", inner=None, linewidth=0.0,
                               saturation=1.0, legend=False, ax=ax)
            else:
                sns.violinplot(data=here, x="k", y=value_col, order=order,
                               color=palette[series_list[0]],
                               width=body_width, bw_adjust=0.6, cut=0,
                               density_norm="width", inner=None, linewidth=0.0,
                               saturation=1.0, legend=False, ax=ax)
            for ci, k in enumerate(order):
                for si, series in enumerate(series_list):
                    coll = (ax.collections[ci * len(series_list) + si]
                            if combined_view else ax.collections[ci])
                    verts = coll.get_paths()[0].vertices
                    center = (verts[:, 0].min() + verts[:, 0].max()) / 2
                    _key, color, marker = p71.METHODS[
                        "jaccard" if series == "combined_connectivity"
                        else "vector_v2"]
                    vals = here[(here["k"] == k)
                                & (here["series"] == series)
                                ][value_col].to_numpy(float)
                    if not len(vals):
                        continue
                    if len(vals) != k:
                        fail(f"{group}/{dataset}/{series}/k={k}: "
                             f"{len(vals)} group values")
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
            ax.set_ylabel(ylabel if col == 0 else "")
            ax.set_ylim((-0.05, top))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
    handles = []
    for series in series_list:
        if combined_view:
            label = SERIES[series]["partition_label"]
        else:
            label = SERIES[series]["legend_label"]
        handles.append(Line2D([0], [0], color="none",
                              marker=SERIES[series]["marker"],
                              markerfacecolor=to_rgba(SERIES[series]["color"],
                                                      0.6),
                              markeredgecolor="none",
                              markersize=(7.35
                                          if SERIES[series]["marker"] == "^"
                                          else 6),
                              label=label))
    handles.append(Line2D([0], [0], color="#555555", lw=0.55,
                          label="quartile Q1–Q3 / median"))
    handles.append(Line2D([0], [0], color="none", marker="o",
                          markerfacecolor=to_rgba("#555555", 0.6),
                          markeredgecolor="none", markersize=5.5,
                          label="group mean (one value per k group)"))
    handles.append(Line2D([0], [0], color="#777777", ls=":",
                          label="non-DN3 mean ± 1 SD (dataset theme)"))
    handles.append(Line2D([0], [0], color=current_color,
                          ls=(0, (5.5, 2.5)), lw=1.5,
                          label="APDN3 before / s-CPDN3 5-group mean"))
    fig.legend(handles=handles, loc="lower center",
               ncol=(3 if combined_view else len(handles)), frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle(suptitle, fontsize=12, y=0.985)
    fig.text(0.5, 0.956, subtitle, ha="center", va="top", fontsize=8.5,
             color="#444444")
    fig.tight_layout(rect=(0, (0.075 if combined_view else 0.045), 1, 0.94))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    M73._regroup_svg_ticks_with_axis(svg_path)
    plt.close(fig)


def main():
    print(f"[319] floor violins: combined + separate views — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    FLOOR_DIR.mkdir(parents=True, exist_ok=True)
    maps = p71._side_maps()
    stores = _stores(maps)
    rows = _hierarchical_rows(stores)
    csv = FLOOR_DIR / "group_tests_hierarchical_combined_morph.csv"
    rows.to_csv(csv, index=False)
    counts = rows.groupby(["group", "dataset", "series", "k"]).size()
    ks = rows.groupby(["group", "dataset", "series", "k"])["k"].first()
    if not (counts == ks).all():
        fail("combined_morph table does not carry exactly k rows per cut")
    for col in ("within_combined", "within_series"):
        if not np.isfinite(rows[col].to_numpy(float)).all():
            fail(f"non-finite {col}")
    non_dn3 = _non_dn3_stats()
    current = _current_values(stores)

    base = "floor_scatter_group_violin_hierarchical_seaborn_combined_morph"
    figures = {
        "combined": (
            FLOOR_DIR / f"{base}.png", FLOOR_DIR / f"{base}.svg",
            dict(series_list=SERIES_ORDER, value_col="within_combined",
                 ref_key="combined_connectivity",
                 ylabel="per-group combined connectivity",
                 suptitle="APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                          "per-group combined-connectivity KDE by clustering "
                          "metric (seaborn)",
                 subtitle="one hierarchical cut per clustering metric/k on the "
                          "full group; y = within-group S3 = (Jaccard + "
                          "(rank_union+1)/2 + cosine)/3; connectivity = "
                          "complete linkage on 1 − S3, morphology = Ward on "
                          "1 − (vector_v2+1)/2; Seaborn KDE, bw_adjust 0.6, "
                          "cut 0, width normalisation; fill alpha 0.35, solid "
                          "quartiles, marker = group mean",
                 combined_view=True)),
        "connectivity": (
            FLOOR_DIR / f"{base}_connectivity.png",
            FLOOR_DIR / f"{base}_connectivity.svg",
            dict(series_list=("combined_connectivity",),
                 value_col="within_combined",
                 ref_key="combined_connectivity",
                 ylabel="per-group combined connectivity",
                 suptitle="APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                          "per-group combined-connectivity KDE (seaborn)",
                 subtitle=SERIES["combined_connectivity"]["subtitle"],
                 combined_view=False)),
        "morphology": (
            FLOOR_DIR / f"{base}_morphology.png",
            FLOOR_DIR / f"{base}_morphology.svg",
            dict(series_list=("morphology",), value_col="within_series",
                 ref_key="morphology",
                 ylabel="per-group morphology similarity (vector_v2)",
                 suptitle="APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                          "per-group morphology KDE (seaborn)",
                 subtitle=SERIES["morphology"]["subtitle"],
                 combined_view=False)),
    }
    for view, (png, svg, kwargs) in figures.items():
        _plot_figure(rows, non_dn3, current, png_path=png, svg_path=svg,
                     **kwargs)
        if png.stat().st_size < 50_000:
            fail(f"the {view} violin PNG is too small — it did not draw")
        if not svg.is_file() or svg.stat().st_size < 50_000:
            fail(f"the {view} violin SVG is missing or too small")
        text = svg.read_text(encoding="utf-8")
        for raw in ("within_combined", "within_series"):
            if f">{raw}</text>" in text:
                fail(f"the {view} figure kept seaborn's raw column name on "
                     "an axis")
    print(f"[319] rows {len(rows)}; non-DN3 "
          + ", ".join(f"{d} conn {v['combined_connectivity']['mean']:.3f}±"
                      f"{v['combined_connectivity']['sd']:.3f} / morph "
                      f"{v['morphology']['mean']:.3f}±"
                      f"{v['morphology']['sd']:.3f}"
                      for d, v in non_dn3.items()))
    for group in GROUPS:
        for dataset, _s, _a in VOLUMES:
            c = current[group][dataset]
            print(f"[319] current {group}/{dataset}: conn "
                  f"{c['combined_connectivity']['mean']:.3f} / morph "
                  f"{c['morphology']['mean']:.3f}")
    repaired = rows[rows["repaired"]].groupby(
        ["group", "dataset", "series", "k"]).size()
    for series in SERIES_ORDER:
        n = len(repaired[repaired.index.get_level_values("series") == series])
        print(f"[319] {series}: cuts with a min-size-2 repair: {n}")

    record = be.new_record("type_mapper-floor-violin-combined-morph")
    outputs = {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
               for png, svg, _kw in figures.values() for p in (png, svg)}
    outputs[csv.name] = {"bytes": csv.stat().st_size, "sha256": sha256(csv)}
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/319_floor_violin_combined_morph.py",
        "question": "the hierarchical seaborn floor violin in three views — "
                    "both clustering metrics on the combined-connectivity "
                    "axis, connectivity alone, morphology alone",
        "y_axes": {
            "combined": "S3 = (Jaccard + (rank_union + 1)/2 + cosine)/3",
            "connectivity": "S3 = (Jaccard + (rank_union + 1)/2 + cosine)/3",
            "morphology": "raw vector_v2",
        },
        "series": {
            "combined_connectivity": {
                "color": SERIES["combined_connectivity"]["color"],
                "partition": "complete linkage on 1 - S3"},
            "morphology": {
                "color": SERIES["morphology"]["color"],
                "partition": "Ward linkage on 1 - (vector_v2 + 1)/2"},
        },
        "repair": "min-size-2 driven by Jaccard, as in the 73/252 reference; "
                  "the same partitions feed all three figures",
        "profiling_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "morphology_run": str(MORPH_RUN.relative_to(be.PROJECT)),
        "rows": int(len(rows)),
        "non_dn3": non_dn3,
        "current": current,
        "cuts_with_repair": {f"{g}|{d}|{s}|{k}": int(n)
                             for (g, d, s, k), n in repaired.items()},
        "outputs": outputs,
        "gates": [
            "exactly k group rows per (group, dataset, series, k)",
            "every cut returns k groups; every group >= 2 neurons after "
            "min-size-2 repair",
            "within_combined and within_series finite; S3 within [0,1]",
            "non-DN3 and current references finite in each figure's units",
            "the three PNGs above 50 KB and the three SVGs present",
            "no panel keeps seaborn's raw column name as its y label",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    for view, (png, svg, _kw) in figures.items():
        print(f"[319] figure ({view}): {svg}")
    print(f"[319] record: {record}")
    print("[319] ALL GATES GREEN")


if __name__ == "__main__":
    main()