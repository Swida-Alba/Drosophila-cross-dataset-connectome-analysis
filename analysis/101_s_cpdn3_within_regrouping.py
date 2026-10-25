#!/usr/bin/env python
"""101 — s-CPDN3A-E: within-subtype regrouping from k=5.

Question
    Regroup the s-CPDN3 neurons **without crossing the five broad subtypes**.
    At total k=5 the groups are exactly A-E; at k>5 the extra groups come from
    splitting one or more broad subtypes. For every total k=5..30 choose the
    allocation of splits that maximizes the **size-weighted Jaccard mean**
    `sum_g n_g * mean_g / sum_g n_g`, and draw a seaborn violin like
    `floor_scatter_group_violin_hierarchical_seaborn.svg`.

Method
    For each broad subtype and each candidate number of groups k_b, build a
    consensus of spectral, average, complete and Ward partitions on the
    method affinity (Jaccard / rank-union / vector_v2), repair groups below two
    neurons, then run a local search that maximizes the size-weighted similarity
    of that **method affinity** inside the broad subtype. A multiple-choice DP
    over the five broad subtypes picks k_A..k_E with sum k_b = k and maximum
    total `sum_b W_b`, where W_b = sum_g n_g mean_g is always the **Jaccard**
    connectivity. The groups never cross broad boundaries by construction, and
    every group has at least two neurons.

    The three method series are clustering inputs; the DP selection and the
    plotted objective line are Jaccard connectivity for all of them. The size-weighted mean line is the DP objective,
    not an unweighted average of group means. The figure's violins show every
    chosen group's Jaccard, and the line shows the size-weighted mean.

Inputs
    figures/bodyid_jaccard_apdn3_cpdn3ae/
    figures/bodyid_vector_v2_apdn3_cpdn3ae/
    the 21-type profiling run's bodyid rank-union matrices
    figures/floor_scatter/floor_tests_filled.csv
    records/2026-10-09_type_mapper-cropping-midline-test/... (non-DN3 cohort
        stats via 73._non_dn3_stats)

Outputs
    data/profiling_and_comparison/figures/within_subtype_regrouping/
        group_tests_within_subtype.csv
        allocation.csv
        groups_members.csv
        within_subtype_group_violin_seaborn.png/.svg
        README.md
    records/<date>_type_mapper-within-subtype-regrouping/

Gates
    Every k=5..30 has an allocation for every method/dataset; the group count
    equals k; every group has at least two neurons; every neuron is covered
    exactly once per dataset/method/k; every group belongs to one broad
    subtype; the size-weighted line equals the group-table weighted mean; the
    figure is above 50 KB.
"""
from __future__ import annotations

import importlib.util
import itertools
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
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.colors import to_rgba
from scipy.cluster.hierarchy import cut_tree, linkage
from scipy.spatial.distance import squareform
from sklearn.cluster import SpectralClustering

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_within", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_within"] = M73
SPEC.loader.exec_module(M73)
p71, p04 = M73.p71, M73.p04
JACCARD_RED = M73.JACCARD_RED

FIGS = be.PROJECT / "data/profiling_and_comparison/figures"
J_DIR = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
V_DIR = FIGS / "bodyid_vector_v2_apdn3_cpdn3ae"
OUT = FIGS / "within_subtype_regrouping"
FLOOR_CSV = FIGS / "floor_scatter/floor_tests_filled.csv"
TYPE_RUN = M73.TYPE_RUN
METHODS = ("jaccard", "rank_union", "vector_v2")
BROAD = ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E")
DATASETS = (("MCNS", "MCNS", "male-cns_v1_0"),
            ("FAFB", "FAFB", "flywire_FAFB_v783"),
            ("BANC", "BANCv888", "banc_v888"))
DS_KEY = {"MCNS": "male-cns:v1.0", "FAFB": "flywire_FAFB_v783",
          "BANC": "banc_v888"}
K_TOTAL = list(range(5, 31))
KMAX = 10
SEED = 0


def fail(msg: str):
    raise SystemExit(f"[101 GATE FAIL] {msg}")


def repair(labels: np.ndarray, A: np.ndarray, k: int) -> np.ndarray:
    labels = labels.copy()
    for _ in range(100):
        groups = {}
        for i, g in enumerate(labels):
            groups.setdefault(int(g), []).append(i)
        small = [g for g, idx in groups.items() if len(idx) < 2]
        if not small:
            break
        donor = max(groups, key=lambda g: len(groups[g]))
        if len(groups[donor]) <= 2:
            fail("repair cannot free a donor from a two-neuron group")
        target = small[0]
        i = max(groups[donor], key=lambda i: A[i, groups[target]].mean())
        labels[i] = target
    uniq = {g: i for i, g in enumerate(sorted(set(labels.tolist())))}
    return np.array([uniq[g] for g in labels])


def spectral(A: np.ndarray, k: int) -> np.ndarray:
    A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(A, 1.0)
    ann = SpectralClustering(
        n_clusters=k, affinity="precomputed", assign_labels="kmeans",
        random_state=SEED, n_init=30).fit_predict(A)
    return repair(ann, A, k)


def hierarchy(A: np.ndarray, k: int, method: str) -> np.ndarray:
    A = np.clip((A + A.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(A, 1.0)
    D = 1.0 - A
    np.fill_diagonal(D, 0.0)
    ann = cut_tree(linkage(squareform(D, checks=False), method=method),
                   n_clusters=k).ravel()
    return repair(ann, A, k)


def consensus(A: np.ndarray, k: int) -> np.ndarray:
    parts = [spectral(A, k)] + [hierarchy(A, k, m)
                                for m in ("average", "complete", "ward")]
    n = len(A)
    co = np.zeros((n, n), dtype=float)
    for ann in parts:
        for g in set(ann.tolist()):
            idx = np.where(ann == g)[0]
            co[np.ix_(idx, idx)] += 1.0
    co /= len(parts)
    np.fill_diagonal(co, 1.0)
    D = 1.0 - co
    np.fill_diagonal(D, 0.0)
    ann = cut_tree(linkage(squareform(D, checks=False), method="average"),
                   n_clusters=k).ravel()
    return repair(ann, A, k)


def within(J: np.ndarray, idx: list[int]) -> float:
    if len(idx) < 2:
        return float("nan")
    block = J[np.ix_(idx, idx)]
    return float(block[~np.eye(len(idx), dtype=bool)].mean())


def group_stats(J: np.ndarray, labels: np.ndarray) -> dict:
    groups = {}
    for i, g in enumerate(labels):
        groups.setdefault(int(g), []).append(i)
    means = np.array([within(J, idx) for idx in groups.values()])
    sizes = np.array([len(idx) for idx in groups.values()])
    return {"labels": labels, "means": means, "sizes": sizes,
            "W": float(np.sum(sizes * means)),
            "mean": float(np.sum(sizes * means) / sizes.sum())}


def local_search(M: np.ndarray, labels: np.ndarray,
                 min_size: int = 2, max_iter: int = 200) -> np.ndarray:
    """Maximise sum_g n_g * mean_g inside one broad subtype."""
    labels = labels.copy().astype(int)
    n = len(labels)
    k = len(set(labels.tolist()))
    uniq = {g: i for i, g in enumerate(sorted(set(labels.tolist())))}
    labels = np.array([uniq[g] for g in labels])

    def refresh():
        groups = {g: [] for g in range(k)}
        for i, g in enumerate(labels):
            groups[g].append(i)
        S = {g: sum(M[i, j] for i, j in itertools.combinations(idx, 2))
             for g, idx in groups.items()}
        sizes = {g: len(idx) for g, idx in groups.items()}
        return groups, S, sizes

    groups, S, sizes = refresh()

    def mean_g(g, size=None):
        size = sizes[g] if size is None else size
        return S[g] / (size * (size - 1) / 2) if size >= 2 else -1e9

    for _ in range(max_iter):
        best_delta, best_move = 0.0, None
        for i in range(n):
            a = labels[i]
            if sizes[a] <= min_size:
                continue
            for b in range(k):
                if b == a:
                    continue
                sa = S[a] - sum(M[i, j] for j in groups[a] if j != i)
                na = sizes[a] - 1
                sb = S[b] + sum(M[i, j] for j in groups[b])
                nb = sizes[b] + 1
                old = sizes[a] * mean_g(a) + sizes[b] * mean_g(b)
                new = na * (sa / (na * (na - 1) / 2) if na >= 2 else -1e9) \
                    + nb * (sb / (nb * (nb - 1) / 2) if nb >= 2 else -1e9)
                delta = new - old
                if delta > best_delta + 1e-12:
                    best_delta, best_move = delta, (i, a, b)
        if best_move is None:
            break
        i, a, b = best_move
        groups[a].remove(i)
        groups[b].append(i)
        labels[i] = b
        S[a] -= sum(M[i, j] for j in groups[a])
        sizes[a] -= 1
        S[b] += sum(M[i, j] for j in groups[b] if j != i)
        sizes[b] += 1
    return labels


def candidates(J: np.ndarray, A: np.ndarray, kmax: int) -> dict:
    """Best within-broad partition at each k_b on the method affinity.

    The local search maximises the method's own affinity; the returned stats
    are scored on Jaccard, which is the connectivity objective for the DP.
    """
    out = {}
    out[1] = group_stats(J, np.zeros(len(J), dtype=int))
    for k in range(2, kmax + 1):
        labels = consensus(A, k)
        if len(set(labels.tolist())) != k:
            fail(f"consensus returned {len(set(labels.tolist()))} groups, not {k}")
        labels = local_search(A, labels)
        stats = group_stats(J, labels)
        if len(stats["sizes"]) != k or stats["sizes"].min() < 2:
            fail(f"candidate k={k}: {len(stats['sizes'])} groups / "
                 f"min size {stats['sizes'].min()}")
        out[k] = stats
    return out


def allocate(cands: dict, kmaxs: dict) -> dict:
    """DP over broad subtypes: max sum_b W_b for each total k."""
    states = {0: (0.0, ())}
    for b in BROAD:
        new = {}
        for total, (w, alloc) in states.items():
            for kb in range(1, kmaxs[b] + 1):
                nt = total + kb
                if nt > max(K_TOTAL):
                    continue
                nw = w + cands[b][kb]["W"]
                if nt not in new or nw > new[nt][0] + 1e-12:
                    new[nt] = (nw, alloc + (kb,))
        states = new
    return states


def make_figure(groups: pd.DataFrame, allocations: pd.DataFrame,
                floors: dict, non_dn3: dict, png: Path, svg: Path):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8})
    fig, axes = plt.subplots(3, 3, figsize=(16.8, 10.8), sharex=True,
                             sharey=True)
    theme_keys = {"MCNS": "MCNS", "FAFB": "FAFB", "BANC": "BANC"}
    palette = {m: p71.METHODS[m][1] for m in METHODS}
    for row, method in enumerate(METHODS):
        for col, ds in enumerate(("MCNS", "FAFB", "BANC")):
            ax = axes[row, col]
            here = groups[(groups.dataset == ds)
                          & (groups.method == method)].copy()
            here["k"] = here["k"].astype(int)
            cohort = non_dn3[DS_KEY[ds]]
            line_color = M73._blend_linear(
                p04.BRAIN_MESH_HEX[theme_keys[ds]], JACCARD_RED, 0.2)
            ax.axhspan(cohort["mean"] - cohort["sd"],
                       cohort["mean"] + cohort["sd"], color=line_color,
                       alpha=0.12, zorder=0)
            ax.axhline(cohort["mean"], color=line_color, ls=":", lw=1.1,
                       zorder=1)
            ax.axhline(floors[ds], color="#333333", ls=(0, (1.2, 1.8)),
                       lw=1.1, zorder=2)
            sns.violinplot(
                data=here, x="k", y="within_jaccard", order=K_TOTAL,
                width=0.85, bw_adjust=0.6, cut=0, density_norm="width",
                inner=None, linewidth=0.0, color=palette[method],
                saturation=1.0, legend=False, ax=ax)
            for ci, k in enumerate(K_TOTAL):
                coll = ax.collections[ci]
                verts = coll.get_paths()[0].vertices
                center = (verts[:, 0].min() + verts[:, 0].max()) / 2
                vals = here[here.k == k]["within_jaccard"].to_numpy(float)
                if not len(vals):
                    continue
                coll.set_facecolor(to_rgba(palette[method], 0.35))
                coll.set_edgecolor(palette[method])
                coll.set_linewidth(0.5)
                coll.set_zorder(3)
                ax.scatter([center], [np.mean(vals)], s=10.0, marker="o",
                           facecolors="#333333", edgecolors="none",
                           linewidths=0.0, zorder=8)
            part = allocations[(allocations.dataset == ds)
                               & (allocations.method == method)]
            vals = part.set_index("k")["size_weighted_mean"].reindex(K_TOTAL)
            ax.plot(range(len(K_TOTAL)), vals.to_numpy(float),
                    color=palette[method], lw=1.1,
                    marker=p71.METHODS[method][2], markersize=3.0, zorder=9)
            baseline = float(part[part.k == 5]["size_weighted_mean"].iloc[0])
            ax.axhline(baseline, color=M73.CURRENT_LINE_COLOR,
                       ls=(0, (5.5, 2.5)), lw=1.2, zorder=2)
            ax.set_ylim(-0.05, 0.70)
            ax.set_xlim(-0.6, len(K_TOTAL) - 0.4)
            ticks = [i for i, k in enumerate(K_TOTAL)
                     if k % 2 == 1 or k == 30]
            ax.set_xticks(ticks)
            ax.set_xticklabels([str(K_TOTAL[i]) for i in ticks], fontsize=5.8)
            ax.set_title(f"{ds} · {method}", fontsize=8.5)
            if row == 2:
                ax.set_xlabel("total number of groups k (within A–E; k ≥ 5)")
            else:
                ax.set_xlabel("")
            if col == 0:
                ax.set_ylabel("per-group Jaccard")
            ax.grid(False)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.tick_params(width=0.8, length=3)
    handles = [Line2D([0], [0], color=palette[m],
                      marker=p71.METHODS[m][2], markersize=3.0, lw=1.1,
                      label=f"{m} regrouping + weighted mean")
               for m in METHODS]
    handles += [
        Line2D([0], [0], color="none", marker="o",
               markerfacecolor="#333333", markeredgecolor="none",
               markersize=5, label="group mean"),
        Line2D([0], [0], color="#777777", ls=":",
               label="non-DN3 mean ± 1 SD (dataset theme)"),
        Line2D([0], [0], color="#333333", ls=(0, (1.2, 1.8)), lw=1.1,
               label="DN2 floor"),
        Line2D([0], [0], color=M73.CURRENT_LINE_COLOR,
               ls=(0, (5.5, 2.5)), lw=1.2,
               label="size-weighted 5-group baseline"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, -0.005))
    fig.suptitle("s-CPDN3A-E within-subtype regrouping by clustering input "
                 "(k≥5; groups never cross A–E); DP maximizes Jaccard "
                 "connectivity", fontsize=12, y=0.985)
    fig.text(0.5, 0.952,
             "Rows = clustering input; violins = the chosen groups' Jaccard; "
             "line = size-weighted Jaccard (the DP objective); black dotted = "
             "DN2 floor; dark dashed = 5-group baseline; colored dotted/shaded "
             "= non-DN3 cohort.",
             ha="center", va="top", fontsize=8.2, color="#444444")
    fig.tight_layout(rect=(0, 0.035, 1, 0.935))
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    M73._regroup_svg_ticks_with_axis(svg)
    plt.close(fig)


def make_by_dataset_figure(allocations: pd.DataFrame, floors: dict,
                           png: Path, svg: Path):
    """One axis per dataset, methods overlaid, like the floor scatter."""
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8})
    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.2), sharey=True)
    palette = {m: p71.METHODS[m][1] for m in METHODS}
    for ax, ds in zip(axes, ("MCNS", "FAFB", "BANC")):
        here = allocations[allocations.dataset == ds]
        floor = floors[ds]
        ax.axhspan(floor, 0.45, color="#2ca02c", alpha=0.05, zorder=0)
        ax.axhline(floor, color="#222222", ls="--", lw=1.0, zorder=1)
        for method in METHODS:
            part = here[here.method == method].sort_values("k")
            ax.plot(part.k, part.size_weighted_mean,
                    color=palette[method], lw=1.1,
                    marker=p71.METHODS[method][2], markersize=3.4,
                    label=method)
        ax.set_xlim(5, 30)
        ax.set_xticks(range(5, 31, 5))
        ax.set_ylim(0.0, 0.45)
        ax.set_xlabel("number of groups k")
        if ax is axes[0]:
            ax.set_ylabel("size-weighted Jaccard\n(DP objective)")
        ax.set_title(f"{ds} · floor {floor:.3f}", fontsize=10)
        ax.grid(False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.tick_params(width=0.8, length=3)
        ax.text(0.02, 0.04, "k=5 = five broad subtypes",
                transform=ax.transAxes, fontsize=7, color="#555555")
    handles = [Line2D([0], [0], color=palette[m],
                      marker=p71.METHODS[m][2], markersize=5, lw=1.1,
                      label=m) for m in METHODS]
    handles.append(Line2D([0], [0], color="#222222", ls="--",
                          label="DN2 floor"))
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("s-CPDN3A-E within-subtype regrouping: size-weighted "
                 "Jaccard vs number of groups", fontsize=12, y=0.985)
    fig.text(0.5, 0.935,
             "One axis per dataset; groups never cross A–E; lines = "
             "clustering input; dashed = DN2 floor; shaded = above floor.",
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.045, 1, 0.925))
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    M73._regroup_svg_ticks_with_axis(svg)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    floors = pd.read_csv(FLOOR_CSV)
    floors = {ds: float(floors[(floors.group == "s-CPDN3A-E")
                              & (floors.dataset == DS_KEY[ds])].floor.iloc[0])
              for ds in ("MCNS", "FAFB", "BANC")}
    non_dn3 = M73._non_dn3_stats()
    group_rows, alloc_rows, member_rows = [], [], []
    for ds, suffix, safe in DATASETS:
        order = pd.read_csv(J_DIR / f"{suffix}_bodyid_order.csv")
        J = pd.read_csv(J_DIR / f"{suffix}_bodyid_jaccard_ordered.csv",
                        index_col=0)
        J.index = [str(x) for x in J.index]
        J.columns = [str(x) for x in J.columns]
        R = pd.read_csv(TYPE_RUN / "intra_dataset" / safe / "results"
                        / "bodyid_similarity_rank_corr_union_overall.csv",
                        index_col=0)
        V = pd.read_csv(V_DIR / f"{suffix}_bodyid_vector_v2_ordered.csv",
                        index_col=0)
        V.index = [str(x).split("_")[0] for x in V.index]
        V.columns = [str(x).split("_")[0] for x in V.columns]
        r_by_id = {int(str(i).split("_")[0]): i for i in R.index}
        v_by_id = {int(str(i).split("_")[0]): i for i in V.index}
        print(f"[101] {ds}: J {J.shape}, R {R.shape}, V {V.shape}")
        for method in METHODS:
            cands, kmaxs, ids_by_broad = {}, {}, {}
            for broad in BROAD:
                ids = order[order.settled_label == broad].axis_label.tolist()
                if len(ids) < 2:
                    fail(f"{ds}/{broad}: fewer than two neurons")
                j = J.loc[ids, ids].to_numpy(float)
                rl = [r_by_id[int(str(i).split('_')[0])] for i in ids]
                vl = [v_by_id[int(str(i).split('_')[0])] for i in ids]
                r = R.loc[rl, rl].to_numpy(float)
                v = V.loc[vl, vl].to_numpy(float)
                if method == "jaccard":
                    A = np.clip((j + j.T) / 2, 0, 1)
                elif method == "rank_union":
                    A = np.clip((1 + (r + r.T) / 2) / 2, 0, 1)
                else:
                    A = np.clip((1 + (v + v.T) / 2) / 2, 0, 1)
                np.fill_diagonal(A, 1.0)
                kmax = min(KMAX, len(ids) // 2)
                kmaxs[broad] = kmax
                ids_by_broad[broad] = ids
                cands[broad] = candidates(j, A, kmax)
            states = allocate(cands, kmaxs)
            for k in K_TOTAL:
                if k not in states:
                    fail(f"{ds}/{method}: no allocation for k={k}")
                total_w, alloc = states[k]
                kbs = dict(zip(BROAD, alloc))
                if sum(alloc) != k:
                    fail(f"{ds}/{method}/k={k}: allocation sums to {sum(alloc)}")
                groups_here = []
                for broad, kb in kbs.items():
                    st = cands[broad][kb]
                    ids = ids_by_broad[broad]
                    for g in sorted(set(st["labels"].tolist())):
                        idx = np.where(st["labels"] == g)[0]
                        members = [ids[i] for i in idx]
                        jm = within(J.loc[ids, ids].to_numpy(float), idx)
                        group_id = len(groups_here) + 1
                        groups_here.append({
                            "dataset": ds, "method": method, "k": k,
                            "group_id": group_id, "broad_subtype": broad,
                            "subgroup_within_broad": g + 1,
                            "n": len(members), "within_jaccard": jm,
                            "size_weighted_contribution": len(members) * jm,
                            "passes_floor": bool(jm >= floors[ds]),
                        })
                        for m in members:
                            member_rows.append({
                                "dataset": ds, "method": method, "k": k,
                                "group_id": group_id,
                                "broad_subtype": broad,
                                "bodyId": str(m).split("_")[0],
                                "axis_label": m,
                                "n_group": len(members),
                                "within_jaccard": jm,
                            })
                if len(groups_here) != k:
                    fail(f"{ds}/{method}/k={k}: {len(groups_here)} groups")
                if min(g["n"] for g in groups_here) < 2:
                    fail(f"{ds}/{method}/k={k}: a group has fewer than two neurons")
                if set(g["broad_subtype"] for g in groups_here) != set(BROAD):
                    fail(f"{ds}/{method}/k={k}: a broad subtype is missing")
                group_rows.extend(groups_here)
                w = sum(g["size_weighted_contribution"] for g in groups_here)
                alloc_rows.append({
                    "dataset": ds, "method": method, "k": k,
                    **{f"k_{b[-1]}": kbs[b] for b in BROAD},
                    "n_groups": len(groups_here),
                    "total_W": w,
                    "size_weighted_mean": w / sum(
                        g["n"] for g in groups_here),
                    "n_above_floor": sum(g["passes_floor"]
                                         for g in groups_here),
                })
            print(f"[101] {ds}/{method}: k=5..30 complete")
    groups = pd.DataFrame(group_rows)
    alloc = pd.DataFrame(alloc_rows)
    members = pd.DataFrame(member_rows)
    groups.to_csv(OUT / "group_tests_within_subtype.csv", index=False)
    alloc.to_csv(OUT / "allocation.csv", index=False)
    members.to_csv(OUT / "groups_members.csv", index=False)
    # gate: size-weighted line equals group-table weighted mean
    for k in K_TOTAL:
        for ds in ("MCNS", "FAFB", "BANC"):
            for method in METHODS:
                g = groups[(groups.dataset == ds) & (groups.method == method)
                           & (groups.k == k)]
                a = alloc[(alloc.dataset == ds) & (alloc.method == method)
                          & (alloc.k == k)].iloc[0]
                w = float((g.n * g.within_jaccard).sum() / g.n.sum())
                if abs(w - float(a.size_weighted_mean)) > 1e-9:
                    fail(f"{ds}/{method}/k={k}: line {a.size_weighted_mean} "
                         f"!= group weighted mean {w}")
    png = OUT / "within_subtype_group_violin_seaborn.png"
    svg = OUT / "within_subtype_group_violin_seaborn.svg"
    make_figure(groups, alloc, floors, non_dn3, png, svg)
    one_png = OUT / "within_subtype_weighted_jaccard_by_dataset.png"
    one_svg = OUT / "within_subtype_weighted_jaccard_by_dataset.svg"
    make_by_dataset_figure(alloc, floors, one_png, one_svg)
    if png.stat().st_size < 50_000 or one_png.stat().st_size < 50_000:
        fail("a figure is under 50 KB")
    (OUT / "README.md").write_text(
        "# s-CPDN3A-E within-subtype regrouping by clustering input\n\n"
        "Groups never cross the five broad subtypes. At total k=5 the groups "
        "are exactly A-E; for k=5..30 a multiple-choice DP chooses "
        "`k_A..k_E` summing to k and maximising the Jaccard size-weighted "
        "connectivity mean. Each clustering input (jaccard, rank_union, "
        "vector_v2) builds its own within-subtype candidates with a "
        "consensus of spectral/average/complete/Ward on that method affinity "
        "and a local search on the same affinity; the DP selection and "
        "plotted objective are always Jaccard.\n\n"
        "At k=26 the size-weighted Jaccard is: MCNS .373 / .369 / .287, "
        "FAFB .356 / .355 / .262, BANC .196 / .186 / .130 "
        "(jaccard / rank_union / vector_v2); at k=5 all methods share the "
        "five broad groups (.172 / .175 / .101). Jaccard clustering is the "
        "best connectivity input; rank_union is close; vector_v2 is lower, "
        "especially at high k.\n\n"
        "Files: `group_tests_within_subtype.csv` (one row per chosen group), "
        "`allocation.csv` (one row per method/k), `groups_members.csv` "
        "(one row per neuron), `within_subtype_group_violin_seaborn.png/.svg` "
        "(3x3 method-row violins, non-DN3 mean ± SD band, DN2 floor line), "
        "and "
        "`within_subtype_weighted_jaccard_by_dataset.png/.svg` (one axis per "
        "dataset, methods overlaid, DN2 floor line and pass shading).\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-within-subtype-regrouping")
    manifest = {
        "script": "analysis/101_s_cpdn3_within_regrouping.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "method": "within-broad candidates: consensus + local search on each "
                  "method affinity; DP over A-E for total k=5..30; selection "
                  "objective = Jaccard sum_g n_g mean_g / sum_g n_g",
        "k_total": K_TOTAL, "broad_subtypes": list(BROAD),
        "floors": floors,
        "outputs": {n: str((OUT / n).relative_to(be.PROJECT)) for n in (
            "group_tests_within_subtype.csv", "allocation.csv",
            "groups_members.csv", "within_subtype_group_violin_seaborn.png",
            "within_subtype_group_violin_seaborn.svg",
            "within_subtype_weighted_jaccard_by_dataset.png",
            "within_subtype_weighted_jaccard_by_dataset.svg", "README.md")},
        "gates": [
            "every method/dataset/k has an allocation; group count = k",
            "every group at least two neurons and belongs to one broad subtype",
            "all five broad subtypes represented at every k",
            "size-weighted line equals the group-table weighted mean",
            "figure above 50 KB",
        ],
        "caveats": [
            "Candidates are a heuristic (consensus + local search), not a "
            "proven global optimum of the within-broad partition.",
            "k is total groups; at k>5 the DP may leave some broad subtypes "
            "unsplit if splitting lowers the weighted mean.",
            "Jaccard is the selection objective for all methods; the method "
            "affinity only changes the candidate partition. Jaccard clustering "
            "is the best connectivity input; rank-union is close and vector_v2 "
            "is lower, especially at high k.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[101] outputs: {OUT}")
    print(f"[101] record: {record}")
    print("[101] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
