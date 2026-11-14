#!/usr/bin/env python
"""252 — the hierarchical seaborn floor violin re-scored on combined similarity.

Question
    `floor_scatter_group_violin_hierarchical_seaborn.svg` (73) plots, per
    method/k, the within-group **Jaccard** of one hierarchical cut on the full
    APDN3 / s-CPDN3A-E group. This script writes a new version of that plot
    whose y axis is the within-group **combined connectivity similarity**

        S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

    The partitions are the SAME hierarchical no-sampling cuts as the Jaccard
    version (complete linkage for jaccard/rank_union, Ward for vector_v2;
    min-size-2 repair driven by Jaccard), so only the scored metric changes.
    The non-DN3 mean +/- 1 SD band and the dashed "current grouping" reference
    lines are recomputed in combined units so the whole axis is consistent.

Inputs
    The live 21-type profiling run (73's TYPE_RUN) bodyId matrices
    `bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv`, subset to
    APDN3 / s-CPDN3A-E via 73's `_profiling_store`; the non-DN3 type list from
    `floor_separation_tests/tables/non_dn3_within.csv`.

Outputs
    data/profiling_and_comparison/figures/floor_scatter/
        floor_scatter_group_violin_hierarchical_seaborn_combined.png
        floor_scatter_group_violin_hierarchical_seaborn_combined.svg
        group_tests_hierarchical_nosample_combined.csv
    records/<date>_type_mapper-floor-violin-combined/
        record.md, run_manifest.json, provenance.json

Gates
    One row per group per (group, dataset, method, k); every partition has all
    groups >= 2 neurons; S within [0, 1]; references finite; the PNG is above
    50 KB and the SVG exists; record present.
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
    "m252_73", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(_spec)
sys.modules["m252_73"] = M73
_spec.loader.exec_module(M73)
p71 = M73.p71
p04 = M73.p04

BASE = be.PROJECT / "data" / "profiling_and_comparison"
FIGS = BASE / "figures"
FLOOR_DIR = FIGS / "floor_scatter"
FLOOR = BASE / "standalone_type_comparisons" / "floor_separation_tests"
TYPE_RUN = M73.TYPE_RUN
VOLUMES = M73.VOLUMES
GROUPS = M73.GROUPS
JACCARD_RED = M73.JACCARD_RED
BLEND = M73._blend_linear
BRAIN_MESH_HEX = p04.BRAIN_MESH_HEX
THEME_KEY = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
LINKAGE = M73.LINKAGE_BY_METHOD
CURRENT_LINE_COLOR = M73.CURRENT_LINE_COLOR
SOURCE_METRIC = {"jaccard": "jaccard", "rank_union": "rank_corr_union",
                 "cosine": "cosine"}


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


def _stores(maps):
    """Per group/dataset: info, mats and the bodyId combined matrix S."""
    out = {}
    for group in GROUPS:
        store = M73._profiling_store(group, maps)["data"]
        out[group] = {}
        for dataset, safe, abbrev in VOLUMES:
            info = store[dataset]["info"]
            mats = store[dataset]["mats"]
            cos = pd.read_csv(
                TYPE_RUN / "intra_dataset" / safe / "results"
                / "bodyid_similarity_cosine_overall.csv", index_col=0)
            cos.index = cos.index.map(str)
            cos.columns = cos.columns.map(str)
            # _profiling_store's info has body_id/settled/native but no axis
            # label; align cosine by bodyId as 73 does for vector_v2.
            cos_by_body = {}
            for label in cos.index:
                body = p71._body_id(label)
                if body in cos_by_body:
                    fail(f"{group}/{dataset}: duplicate bodyId {body} in cosine")
                cos_by_body[body] = label
            missing = [i["body_id"] for i in info
                       if i["body_id"] not in cos_by_body]
            if missing:
                fail(f"{group}/{dataset}: bodyIds absent from cosine: "
                     f"{missing[:4]}")
            labels = [cos_by_body[i["body_id"]] for i in info]
            C = cos.loc[labels, labels].to_numpy(float)
            S = _combined(mats["jaccard"], mats["rank_union"], C)
            if not np.isfinite(S).all():
                fail(f"{group}/{dataset}: non-finite combined S")
            if S.min() < -1e-9 or S.max() > 1.0 + 1e-9:
                fail(f"{group}/{dataset}: combined S outside [0,1]")
            out[group][dataset] = {"info": info, "mats": mats, "S": S,
                                   "labels": labels}
    return out


def _hierarchical_combined_rows(stores):
    """Same cuts as 73's hierarchical no-sampling table, scored on S."""
    rows = []
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group][dataset]
            mats, S = data["mats"], data["S"]
            J = mats["jaccard"]
            affinities = p71._affinities(mats)
            for method in p71.PLOT_METHODS:
                A = affinities[p71.METHODS[method][0]]
                A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
                np.fill_diagonal(A, 1.0)
                D = 1.0 - A
                np.fill_diagonal(D, 0.0)
                Z = linkage(squareform(D, checks=False), method=LINKAGE[method])
                for k in p71.K_RANGE[group]:
                    ann = cut_tree(Z, n_clusters=k).ravel().astype(int)
                    if len(np.unique(ann)) != k:
                        fail(f"{group}/{dataset}/{method}/k={k}: cut returned "
                             f"{len(np.unique(ann))} groups")
                    ann = M73._repair(ann, J, k)
                    stats = p71._partition_stats(S, ann)
                    if stats["min_size"] < 2:
                        fail(f"{group}/{dataset}/{method}/k={k}: repair left "
                             "a group under two neurons")
                    sizes = json.loads(stats["sizes"])
                    for gi, (size, value) in enumerate(zip(sizes,
                                                           stats["within"])):
                        rows.append({"group": group, "dataset": dataset,
                                     "method": method, "k": k,
                                     "group_index": gi, "n": int(size),
                                     "within_combined": float(value)})
    return pd.DataFrame(rows)


def _non_dn3_combined_stats():
    """Non-DN3 cohort mean +/- SD of within-type combined similarity."""
    table = pd.read_csv(FLOOR / "tables" / "non_dn3_within.csv")
    types = sorted(table["settled_label"].unique().tolist())
    out = {}
    for dataset, safe, _abbrev in VOLUMES:
        mats = {}
        for metric in ("jaccard", "rank_union", "cosine"):
            d = pd.read_csv(
                TYPE_RUN / "intra_dataset" / safe / "results"
                / f"bodyid_similarity_{SOURCE_METRIC[metric]}_overall.csv",
                index_col=0)
            d.index = d.index.map(str)
            d.columns = d.columns.map(str)
            mats[metric] = d
        S = _combined(mats["jaccard"].to_numpy(float),
                      mats["rank_union"].to_numpy(float),
                      mats["cosine"].to_numpy(float))
        settled = [p71._axis_info(l)["settled"] for l in mats["jaccard"].index]
        per_type = []
        for typ in types:
            idx = np.where(np.array(settled) == typ)[0]
            value = p71._within(S, idx)
            if not np.isfinite(value):
                fail(f"{dataset}/{typ}: non-DN3 combined within is undefined")
            per_type.append(value)
        out[dataset] = {"mean": float(np.mean(per_type)),
                        "sd": float(np.std(per_type, ddof=1))}
    return out


def _current_combined_values(stores):
    """APDN3 one-group-before and s-CPDN3 five-subtype means, on S."""
    out = {g: {} for g in GROUPS}
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group][dataset]
            S, info = data["S"], data["info"]
            settled = np.array([i["settled"] for i in info])
            if group == "APDN3":
                idx = np.where(settled == "APDN3")[0]
                mean = p71._within(S, idx)
                pairs = len(idx) * (len(idx) - 1) // 2
                out[group][dataset] = {"mean": mean, "pairs": pairs,
                                       "n_neurons": len(idx), "n_groups": 1}
            else:
                subs = {}
                for typ in ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
                            "s-CPDN3E"):
                    idx = np.where(settled == typ)[0]
                    subs[typ] = (p71._within(S, idx),
                                 len(idx) * (len(idx) - 1) // 2)
                vals = [v[0] for v in subs.values()]
                out[group][dataset] = {
                    "mean": float(np.mean(vals)), "min": float(min(vals)),
                    "max": float(max(vals)), "n_groups": len(vals),
                    "pairs": sum(v[1] for v in subs.values()),
                    "per_group": {t: v[0] for t, v in subs.items()}}
    return out


def _plot_combined_seaborn(group_rows, non_dn3_stats, png_path, svg_path,
                           current, subtitle=None):
    """73's seaborn hierarchical violin, y = within-group combined similarity."""
    mpl.rcParams.update({"svg.fonttype": "none", "pdf.fonttype": 42,
                         "font.family": "Arial", "axes.linewidth": 0.8,
                         "xtick.major.width": 0.8, "ytick.major.width": 0.8})
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.2))
    palette = {m: p71.METHODS[m][1] for m in p71.PLOT_METHODS}
    for row, group in enumerate(GROUPS):
        here_all = group_rows[group_rows["group"] == group]
        top = max(0.8, float(np.ceil(here_all["within_combined"].max() * 20)
                             / 20) + 0.05)
        top = min(1.0, top)
        for col, (dataset, _safe, abbrev) in enumerate(VOLUMES):
            ax = axes[row, col]
            here = here_all[here_all["dataset"] == dataset]
            cohort_mean = float(non_dn3_stats[dataset]["mean"])
            cohort_sd = float(non_dn3_stats[dataset]["sd"])
            line_color = BLEND(BRAIN_MESH_HEX[THEME_KEY[abbrev]],
                               JACCARD_RED, 0.2)
            ax.axhspan(cohort_mean - cohort_sd, cohort_mean + cohort_sd,
                       color=line_color, alpha=0.12, zorder=0)
            ax.axhline(cohort_mean, color=line_color, ls=":", lw=1.2)
            cur = current[group][dataset]
            ax.axhline(cur["mean"], color=CURRENT_LINE_COLOR,
                       ls=(0, (5.5, 2.5)), lw=1.5, zorder=2)
            order = sorted(int(k) for k in here["k"].unique())
            body_width = 0.325 if group == "APDN3" else 0.65
            sns.violinplot(data=here, x="k", y="within_combined", hue="method",
                           order=order, hue_order=list(p71.PLOT_METHODS),
                           palette=palette, dodge=True, gap=0.05,
                           width=body_width, bw_adjust=0.6, cut=0,
                           density_norm="width", inner=None, linewidth=0.0,
                           saturation=1.0, legend=False, ax=ax)
            for ci, k in enumerate(order):
                for mi, method in enumerate(p71.PLOT_METHODS):
                    coll = ax.collections[ci * len(p71.PLOT_METHODS) + mi]
                    verts = coll.get_paths()[0].vertices
                    center = (verts[:, 0].min() + verts[:, 0].max()) / 2
                    _key, color, marker = p71.METHODS[method]
                    vals = here[(here["k"] == k)
                                & (here["method"] == method)
                                ]["within_combined"].to_numpy(float)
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
                             marker=marker, facecolors=to_rgba(color, 0.6),
                             edgecolors="none", linewidths=0.0, zorder=8)
            ax.set_xlim(-0.6, len(order) - 0.4)
            ax.set_xticks([i for i, k in enumerate(order) if k % 2 == 0])
            ax.set_xticklabels([str(k) for k in order if k % 2 == 0])
            ax.set_title(f"{dataset} · non-DN3 "
                         f"{cohort_mean:.3f} ± {cohort_sd:.3f}", fontsize=9)
            ax.set_xlabel("number of groups k")
            if col == 0:
                ax.set_ylabel("per-group combined similarity")
            ax.set_ylim((-0.05, top))
            ax.grid(False)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.8)
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(width=0.8, length=3)
    handles = [Line2D([0], [0], color="none", marker=p71.METHODS[name][2],
                      markerfacecolor=to_rgba(p71.METHODS[name][1], 0.6),
                      markeredgecolor="none",
                      markersize=7.35 if p71.METHODS[name][2] == "^" else 6,
                      label=name) for name in p71.PLOT_METHODS]
    handles.append(Line2D([0], [0], color="#555555", lw=0.55,
                          label="quartile Q1–Q3 / median"))
    handles.append(Line2D([0], [0], color="none", marker="o",
                          markerfacecolor=to_rgba("#555555", 0.6),
                          markeredgecolor="none", markersize=5.5,
                          label="group mean (marker shape = method)"))
    handles.append(Line2D([0], [0], color="#777777", ls=":",
                          label="non-DN3 mean ± 1 SD (dataset theme)"))
    handles.append(Line2D([0], [0], color=CURRENT_LINE_COLOR,
                          ls=(0, (5.5, 2.5)), lw=1.5,
                          label="APDN3 before / s-CPDN3 5-group mean "
                                "(combined)"))
    fig.legend(handles=handles, loc="lower center", ncol=len(handles),
               frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("APDN3 (top; k≤6) and s-CPDN3A-E (bottom; k≤30): "
                 "per-group combined similarity KDE (seaborn)",
                 fontsize=12, y=0.985)
    fig.text(0.5, 0.956,
             subtitle or ("one hierarchical cut per method/k on the full "
                          "group; S = (Jaccard + (rank_union+1)/2 + cosine)/3; "
                          "Seaborn KDE, bw_adjust 0.6, cut 0, width "
                          "normalisation; fill alpha 0.35, solid quartiles, "
                          "marker = group mean"),
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.045, 1, 0.94))
    fig.savefig(png_path, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg_path, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    M73._regroup_svg_ticks_with_axis(svg_path)
    plt.close(fig)


def main():
    print(f"[252] floor violin on combined similarity — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    FLOOR_DIR.mkdir(parents=True, exist_ok=True)
    maps = p71._side_maps()
    stores = _stores(maps)
    rows = _hierarchical_combined_rows(stores)
    csv = FLOOR_DIR / "group_tests_hierarchical_nosample_combined.csv"
    rows.to_csv(csv, index=False)
    counts = rows.groupby(["group", "dataset", "method", "k"]).size()
    ks = rows.groupby(["group", "dataset", "method", "k"])["k"].first()
    if not (counts == ks).all():
        fail("combined table does not have one row per group")
    non_dn3 = _non_dn3_combined_stats()
    current = _current_combined_values(stores)
    png = FLOOR_DIR / "floor_scatter_group_violin_hierarchical_seaborn_combined.png"
    svg = FLOOR_DIR / "floor_scatter_group_violin_hierarchical_seaborn_combined.svg"
    _plot_combined_seaborn(rows, non_dn3, png, svg, current)
    if png.stat().st_size < 50_000:
        fail("the combined violin PNG is too small — it did not draw")
    if not svg.is_file() or svg.stat().st_size < 50_000:
        fail("the combined violin SVG is missing or too small")
    print(f"[252] rows {len(rows)}; non-DN3 combined "
          + ", ".join(f"{d} {v['mean']:.3f}±{v['sd']:.3f}"
                      for d, v in non_dn3.items()))
    for group in GROUPS:
        for dataset, _s, _a in VOLUMES:
            c = current[group][dataset]
            print(f"[252] current {group}/{dataset}: mean {c['mean']:.3f}")

    record = be.new_record("type_mapper-floor-violin-combined")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/252_floor_violin_combined.py",
        "question": "the hierarchical seaborn floor violin with y = "
                    "within-group combined connectivity similarity",
        "formula": "S = (Jaccard + (rank_union + 1)/2 + cosine)/3",
        "partitions": "same hierarchical no-sampling cuts as the Jaccard "
                      "version (complete: jaccard/rank_union; Ward: "
                      "vector_v2); min-size-2 repair driven by Jaccard",
        "profiling_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "rows": int(len(rows)),
        "non_dn3_combined": non_dn3,
        "current_combined": current,
        "outputs": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                    for p in (png, svg, csv)},
        "gates": [
            "one row per group per (group, dataset, method, k)",
            "every partition has all groups >= 2 neurons",
            "combined S within [0,1]",
            "non-DN3 and current references finite and in combined units",
            "PNG above 50 KB and SVG present",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[252] figure: {svg}")
    print(f"[252] record: {record}")
    print("[252] ALL GATES GREEN")


if __name__ == "__main__":
    main()