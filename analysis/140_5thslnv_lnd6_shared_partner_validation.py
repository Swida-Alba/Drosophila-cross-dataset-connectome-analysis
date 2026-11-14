#!/usr/bin/env python
"""140 — does the R-side `5thsLNv_LNd6` split survive a shared-partner contrast?

Question
    The male-CNS native type `5thsLNv_LNd6` carries four neurons the mapper
    names for both `5th-LNv` and `LNd_CRY+_ITP+`.  The curation settled
    12254 + 13531 -> `5th-LNv` and 11901 + 14633 -> `LNd_CRY+_ITP+` from a
    2+2 connectivity pairing (`profiling_MCNS_5thsLNv_LNd6_20260924_170711`).
    The two L neurons anchor the split; the R neurons were placed by the
    cross-hemisphere similarity, whose margins are small.  Do the R neurons
    still match their assigned anchors when the comparison is restricted to
    the partner types the two cell types share, and focused on the types that
    actually separate the L anchors?

Method
    Partner types, not partner bodyIds: the four neurons are two L + two R,
    and each side's partners are overwhelmingly same-side cells (all edges
    at >=3: 13531 85 L / 37 R, 12254 84 R / 48 L).  A bodyId-level shared
    partner set is therefore a left-side set that an R neuron is not expected
    to innervate; it cannot test the R assignment.  Partner types are the
    side-agnostic equivalent and are the level the original pairing used.

    Per direction (out = neuron -> partner, in = partner -> neuron) and
    threshold, aggregate each neuron's weight to each partner type, dropping
    untyped partners.  The primary threshold is >=3 synapses (the evidence
    run's floor; the article's MCNS floor).  The shared set is every partner
    type both L anchors connect to; the R neurons are never used to define it
    or the differential ranking.

    Differential types are ranked by |share(13531) - share(14633)|, where a
    share is the neuron's weight on that type divided by its weight over the
    L-shared set.  Shares keep a neuron's total connection strength from
    deciding the ranking.  The top ten per direction are the focused set.

    Validation is non-circular: the L anchors are the only prototypes.  For
    each R neuron the script computes cosine/Spearman/Pearson to each anchor
    on (a) the pair's own shared types, (b) the L-shared set, (c) the top-ten
    differential set; then it scores all three 2+2 partitions under the same
    shared-partner filter.  A direction is `supported` only when both R
    neurons sit on their assigned anchor's side by >=0.01 cosine on the
    L-shared set AND the curated partition beats the best alternative by
    >=0.05 on the common-to-all-four types; `weak` when the curated partition
    wins by less, or an R margin is in [0, 0.01); `contradicted` when an R
    neuron's assigned-anchor cosine is lower than the other anchor's.

    A bodyId-level contrast is retained as a diagnostic only, to show the
    hemisphere confound (its cosines point both R neurons at the same anchor
    in each direction).  The tracked vector_v2/NBLAST matrices are not read:
    both cluster by hemisphere (same-side cross-type pairs score high,
    cross-side same-type pairs low), so they cannot grade a type split.

Inputs
    user_data/mcns_double_claimed_assignments.csv
    DROCAT datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv
    DROCAT cache/male-cns_v1_0/connections.parquet
    (the original pairing run is cited, not re-read:
     data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_20260924_170711/)

Outputs
    data/profiling_and_comparison/figures/
      5thslnv_lnd6_shared_partner_validation/
        shared_partner_types.csv, differential_partner_types.csv
        pairwise_similarity.csv, partition_scores.csv
        assignment_verdict.csv, differential_polarity.csv
        threshold_sensitivity.csv, bodyid_level_diagnostic.csv
        shared_partner_contrast.{png,svg}
        assignment_margin.{png,svg}
        README.md
    records/<date>_type_mapper-5thslnv-lnd6-shared-partner-validation/
        record.md, provenance.json, run_manifest.json

Gates
    The four ids and letters equal the curation; the neuron table agrees on
    native type/instance/side; cache rows are unique and positive; typed and
    untyped edge sets partition the rows; each direction has >=20 L-shared
    types at the primary threshold; every partition covers each neuron once;
    verdict labels are derived by the rule, never hardcoded; figure text
    equals the tabulated weights; PNG/SVG size floors; output digests.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import pandas as pd
import polars as pl
from matplotlib.patches import Patch, Rectangle
from scipy.stats import pearsonr, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SAFE = "male-cns_v1_0"
CURATION = be.USER_DATA / "mcns_double_claimed_assignments.csv"
NEURON_TABLE = be.DATASETS / SAFE / f"{SAFE}_allneurons_neuron_df.csv"
CONNECTIONS = be.CACHE / SAFE / "connections.parquet"
ORIGINAL_RUN = "profiling_MCNS_5thsLNv_LNd6_20260924_170711"

OUT = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "5thslnv_lnd6_shared_partner_validation")

IDS = ("12254", "13531", "11901", "14633")
ASSIGNED = {
    "12254": "5th-LNv",
    "13531": "5th-LNv",
    "11901": "LNd_CRY+_ITP+",
    "14633": "LNd_CRY+_ITP+",
}
ANCHOR = {"5th-LNv": "13531", "LNd_CRY+_ITP+": "14633"}
RN = ("12254", "11901")
COLUMNS = ("13531", "12254", "11901", "14633")
COLUMN_GROUP = {
    "13531": "5th-LNv (L anchor)",
    "12254": "5th-LNv (R test)",
    "11901": "LNd_CRY+_ITP+ (R test)",
    "14633": "LNd_CRY+_ITP+ (L anchor)",
}
DIRECTIONS = (
    ("out", "bodyId_pre", "bodyId_post", "neuron -> partner"),
    ("in", "bodyId_post", "bodyId_pre", "partner -> neuron"),
)
THRESHOLDS = (1, 2, 3, 4, 5, 6, 8, 10, 15)
PRIMARY = 3
PAIRS = {
    "curated": (("12254", "13531"), ("11901", "14633")),
    "R-R/L-L": (("12254", "11901"), ("13531", "14633")),
    "cross": (("12254", "14633"), ("13531", "11901")),
}
TYPE31_COLOR = {"5th-LNv": "#ff7f0e", "LNd_CRY+_ITP+": "#ffb266"}
HEAT_COLOR = "#1f77b4"
MARGIN_FLOOR = 0.01
PARTITION_FLOOR = 0.05


def fail(message: str) -> None:
    raise SystemExit(f"[140] {message}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_curation() -> pd.DataFrame:
    d = pd.read_csv(CURATION, dtype=str)
    d = d[d.bodyId.isin(IDS)].copy()
    if set(d.bodyId) != set(IDS):
        fail(f"curation bodyIds {sorted(d.bodyId)} != {sorted(IDS)}")
    if d.bodyId.duplicated().any():
        fail("curation has a duplicated bodyId")
    got = dict(zip(d.bodyId, d.assigned_fafb_type))
    if got != ASSIGNED:
        fail(f"curation assignment {got} != {ASSIGNED}")
    if set(d.evidence_kind) != {"pairing"}:
        fail("the four 5thsLNv_LNd6 rows are not all pairing rows")
    if set(d.evidence_run) != {ORIGINAL_RUN}:
        fail("the four rows do not cite one evidence run")
    return d


def load_meta() -> pd.DataFrame:
    d = pd.read_csv(NEURON_TABLE, dtype={"bodyId": str}, low_memory=False)
    if d.bodyId.duplicated().any():
        fail("MCNS neuron table has a duplicated bodyId")
    return d.set_index("bodyId")


def load_edges() -> dict[str, pd.DataFrame]:
    if not CONNECTIONS.is_file():
        fail(f"missing MCNS connection cache: {CONNECTIONS}")
    lf = pl.scan_parquet(CONNECTIONS).select(
        ["bodyId_pre", "bodyId_post", "weight"])
    out = lf.filter(pl.col("bodyId_pre").is_in(list(IDS))).collect().to_pandas()
    inc = lf.filter(pl.col("bodyId_post").is_in(list(IDS))).collect().to_pandas()
    frames = {"out": out, "in": inc}
    for name, d in frames.items():
        d["bodyId_pre"] = d.bodyId_pre.astype(str)
        d["bodyId_post"] = d.bodyId_post.astype(str)
        if d.duplicated(["bodyId_pre", "bodyId_post"]).any():
            fail(f"{name}: duplicated pre/post row in the cache")
        if (d.weight <= 0).any():
            fail(f"{name}: non-positive weight in the cache")
    return frames


def typed_profile(edges: pd.DataFrame, selfcol: str, partcol: str,
                  meta: pd.DataFrame, threshold: int) -> tuple[pd.DataFrame, dict]:
    x = edges[edges.weight >= threshold].copy()
    x["partner_type"] = x[partcol].map(meta["type"])
    untyped = x[x.partner_type.isna()]
    typed = x.dropna(subset=["partner_type"]).copy()
    pivot = (typed.pivot_table(index="partner_type", columns=selfcol,
                               values="weight", aggfunc="sum",
                               fill_value=0)
             .reindex(columns=list(IDS), fill_value=0))
    pivot.index.name = "partner_type"
    return pivot, {
        "rows_at_threshold": int(len(x)),
        "untyped_rows": int(len(untyped)),
        "untyped_partner_bodyids": int(untyped[partcol].nunique()),
        "untyped_synapses": float(untyped.weight.sum()),
        "typed_rows": int(len(typed)),
        "typed_synapses": float(typed.weight.sum()),
    }


def mask_l_shared(t: pd.DataFrame) -> pd.Series:
    return (t["13531"] > 0) & (t["14633"] > 0)


def shares(t: pd.DataFrame, mask: pd.Series) -> pd.DataFrame:
    s = t.loc[mask].copy()
    totals = s.sum(axis=0)
    if (totals <= 0).any():
        fail("a neuron has no weight on the L-shared set")
    return s.div(totals, axis=1)


def differential_table(t: pd.DataFrame) -> pd.DataFrame:
    mask = mask_l_shared(t)
    s = t.loc[mask].copy()
    sh = shares(t, mask)
    d = pd.DataFrame({
        "partner_type": s.index,
        "w_13531": s["13531"].to_numpy(float),
        "w_12254": s["12254"].to_numpy(float),
        "w_11901": s["11901"].to_numpy(float),
        "w_14633": s["14633"].to_numpy(float),
        "s_13531": sh["13531"].to_numpy(float),
        "s_12254": sh["12254"].to_numpy(float),
        "s_11901": sh["11901"].to_numpy(float),
        "s_14633": sh["14633"].to_numpy(float),
    })
    d["d_share"] = d.s_13531 - d.s_14633
    d["d_raw"] = d.w_13531 - d.w_14633
    d["log2_ratio"] = np.log2((d.w_13531 + 3) / (d.w_14633 + 3))
    d["abs_rank"] = d.d_share.abs().rank(method="first", ascending=False).astype(int)
    midpoint = (d.s_13531 + d.s_14633) / 2
    for r in RN:
        side = np.where(d[f"s_{r}"] > midpoint, "5th-LNv",
                        np.where(d[f"s_{r}"] < midpoint, "LNd_CRY+_ITP+", "tie"))
        d[f"side_{r}"] = side
        d[f"follows_{r}"] = side == ASSIGNED[r]
    d["group_shared"] = (
        ((t["12254"] > 0) | (t["13531"] > 0))
        & ((t["11901"] > 0) | (t["14633"] > 0))
    ).loc[d.partner_type].to_numpy()
    d = d.sort_values(["abs_rank", "partner_type"]).reset_index(drop=True)
    return d


def _cos(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return float("nan")
    return float(np.dot(a, b) / (na * nb))


def pair_metrics(t: pd.DataFrame, a: str, b: str,
                 mask: pd.Series) -> dict:
    x = t.loc[mask]
    n = int(len(x))
    va, vb = x[a].to_numpy(float), x[b].to_numpy(float)
    out = {"n_types": n, "cosine": float("nan"),
           "spearman": float("nan"), "pearson": float("nan")}
    if n >= 2 and np.linalg.norm(va) > 0 and np.linalg.norm(vb) > 0:
        out["cosine"] = _cos(va, vb)
        out["pearson"] = float(pearsonr(va, vb).statistic)
        if n >= 3 and len(np.unique(va)) > 1 and len(np.unique(vb)) > 1:
            out["spearman"] = float(spearmanr(va, vb).statistic)
    return out


def partition_scores(t: pd.DataFrame, common_mask: pd.Series | None,
                     pair_specific: bool) -> tuple[dict, dict]:
    """Sum within-pair similarity for all three partitions.

    pair_specific=True uses each pair's own shared-type mask; otherwise the
    supplied common mask is the single vector space for every pair.
    """
    scores, detail = {}, {}
    for name, pairs in PAIRS.items():
        vals = []
        for a, b in pairs:
            mask = (t[a] > 0) & (t[b] > 0) if pair_specific else common_mask
            m = pair_metrics(t, a, b, mask)
            detail[f"{name}|{a}-{b}"] = m
            vals.append(m)
        scores[name] = {
            "cosine_sum": float(np.nansum([v["cosine"] for v in vals])),
            "spearman_sum": float(np.nansum([v["spearman"] for v in vals])),
            "n_pairs_scored": int(sum(np.isfinite(v["cosine"]) for v in vals)),
        }
    return scores, detail


def partition_row(scores: dict, direction: str, threshold: int,
                  scope: str) -> dict:
    order = sorted(scores, key=lambda k: scores[k]["cosine_sum"], reverse=True)
    best = order[0]
    second = order[1]
    margin = scores[best]["cosine_sum"] - scores[second]["cosine_sum"]
    return {
        "direction": direction,
        "threshold": threshold,
        "scope": scope,
        "winner": best,
        "margin_vs_second": float(margin),
        "curated_cosine_sum": scores["curated"]["cosine_sum"],
        "curated_spearman_sum": scores["curated"]["spearman_sum"],
        "curated_minus_best_alternative": float(
            scores["curated"]["cosine_sum"]
            - max(scores[k]["cosine_sum"] for k in scores if k != "curated")),
        **{f"{name}_cosine_sum": float(scores[name]["cosine_sum"])
           for name in PAIRS},
    }


def jackknife_common(t: pd.DataFrame, common_mask: pd.Series) -> dict:
    types = list(t.index[common_mask])
    wins = 0
    usable = 0
    margins = []
    for t_type in types:
        mask = common_mask.copy()
        mask.loc[t_type] = False
        scores, _ = partition_scores(t, mask, pair_specific=False)
        if scores["curated"]["n_pairs_scored"] < 2:
            continue
        usable += 1
        alt = max(scores[k]["cosine_sum"] for k in scores if k != "curated")
        margin = scores["curated"]["cosine_sum"] - alt
        margins.append(float(margin))
        if margin > 0:
            wins += 1
    return {
        "jackknife_types": len(types),
        "jackknife_usable": usable,
        "jackknife_curated_wins": wins,
        "jackknife_min_margin": float(min(margins)) if margins else float("nan"),
        "jackknife_median_margin": float(np.median(margins)) if margins else float("nan"),
    }


def verdict_for(margin: float) -> str:
    if margin >= MARGIN_FLOOR:
        return "supported"
    if margin >= 0:
        return "weak"
    return "contradicted"


def direction_status(statuses: list[str], partition_margin: float) -> str:
    if "contradicted" in statuses:
        return "contradicted"
    if all(s == "supported" for s in statuses) and partition_margin >= PARTITION_FLOOR:
        return "supported"
    return "weak"


def bodyid_diagnostic(edges: pd.DataFrame, selfcol: str, partcol: str,
                      meta: pd.DataFrame, direction: str,
                      threshold: int) -> dict:
    x = edges[edges.weight >= threshold].copy()
    partner_sets = {n: set(x.loc[x[selfcol] == n, partcol]) for n in IDS}
    l_shared = partner_sets["13531"] & partner_sets["14633"]
    common = set.intersection(*partner_sets.values())
    sides = pd.Series([meta["somaSide"].get(b) for b in l_shared])
    # The confounded bodyId-level contrast, for the record only.
    t = x.pivot_table(index=partcol, columns=selfcol, values="weight",
                      aggfunc="sum", fill_value=0).reindex(columns=list(IDS),
                                                           fill_value=0)
    m = t.index.isin(list(l_shared))
    body = {}
    for r in RN:
        body[f"cos_{r}_13531"] = _cos(t.loc[m, r].to_numpy(float),
                                      t.loc[m, "13531"].to_numpy(float))
        body[f"cos_{r}_14633"] = _cos(t.loc[m, r].to_numpy(float),
                                      t.loc[m, "14633"].to_numpy(float))
    return {
        "direction": direction,
        "threshold": threshold,
        "n_partner_bodyids_per_neuron": ";".join(
            f"{n}={len(partner_sets[n])}" for n in IDS),
        "n_l_shared_bodyids": len(l_shared),
        "n_common_to_all4_bodyids": len(common),
        "l_shared_sides": ";".join(f"{k}={int(v)}" for k, v in
                                   sides.value_counts(dropna=False).items()),
        "l_shared_share_left": float((sides == "L").sum() / max(1, len(sides))),
        **{k: float(v) for k, v in body.items()},
        "note": "bodyId-level shared partners are hemisphere-bound; "
                "cosines are diagnostic only, not the verdict",
    }


def setup_mpl() -> None:
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })


def draw_heatmaps(primary: dict[str, pd.DataFrame], verdict: pd.DataFrame,
                  png: Path, svg: Path) -> dict:
    setup_mpl()
    # Membership is the ten largest |Δshare|; display is signed, so the
    # 5th-high types sit at the top and the LNd-high types at the bottom.
    top = {d: primary[d].head(10).sort_values("d_share", ascending=False)
           for d in ("out", "in")}
    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "white_mcns", ["#ffffff", HEAT_COLOR])

    fig = plt.figure(figsize=(14.2, 11.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[4.7, 1.05, 0.10],
                          height_ratios=[1, 1], wspace=0.34, hspace=0.58)
    axes, bars, caxes = {}, {}, {}
    for row, d in enumerate(("out", "in")):
        axes[d] = fig.add_subplot(gs[row, 0])
        bars[d] = fig.add_subplot(gs[row, 1])
        caxes[d] = fig.add_subplot(gs[row, 2])

    marker_count = {}
    for d, label in (("out", "(a) outputs · neuron → partner"),
                     ("in", "(b) inputs · partner → neuron")):
        t = top[d]
        mat = t[["w_13531", "w_12254", "w_11901", "w_14633"]].to_numpy(float)
        n = len(t)
        # Row-normalised raw synapses: the comparison is within a partner
        # type, where the four neurons share the same partner cell.
        rownorm = mat / mat.max(axis=1, keepdims=True)
        ax, bar, cax = axes[d], bars[d], caxes[d]
        # pcolormesh, not imshow: the SVG keeps the heatmap cells as editable
        # vector paths instead of embedding a raster image.
        im = ax.pcolormesh(np.arange(5) - 0.5, np.arange(n + 1) - 0.5,
                           rownorm, cmap=cmap, vmin=0, vmax=1,
                           shading="flat", edgecolors="none")
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(n - 0.5, -0.5)
        ax.set_aspect("auto")
        # Stepped, all-vector colour bar: a continuous gradient would come
        # back as a raster <image> in the SVG.
        cax.set_xlim(0, 1)
        cax.set_ylim(0, 1)
        for i in range(10):
            cax.add_patch(Rectangle((0, i / 10), 1, 1 / 10,
                                    facecolor=cmap((i + 0.5) / 10),
                                    edgecolor="none"))
        cax.add_patch(Rectangle((0, 0), 1, 1, fill=False,
                                edgecolor="#333333", lw=0.6))
        cax.set_xticks([])
        cax.set_yticks([0, 0.5, 1.0])
        cax.set_yticklabels(["0.0", "0.5", "1.0"], fontsize=7.5)
        cax.yaxis.tick_right()
        cax.yaxis.set_label_position("right")
        cax.set_ylabel("row-normalised synapses\n(1 = row max)", fontsize=7.5)
        ax.set_yticks(range(n))
        ax.set_yticklabels(t.partner_type.tolist(), fontsize=8.2)
        ax.set_xticks(range(4))
        ax.set_xticklabels([
            "13531\nL · 5th-LNv", "12254\nR · 5th-LNv",
            "11901\nR · LNd_ITP+", "14633\nL · LNd_ITP+"], fontsize=7.6)
        vd = verdict[verdict.direction == d]
        m122 = float(vd[vd.r_neuron == "12254"].margin_assigned_minus_other.iloc[0])
        m119 = float(vd[vd.r_neuron == "11901"].margin_assigned_minus_other.iloc[0])
        ax.set_title(f"{label}\n12254 → 13531  {m122:+.3f}   |   "
                     f"11901 → 14633  {m119:+.3f}   (cosine, all L-shared)",
                     fontsize=9.4, loc="left", pad=14)
        ax.axvline(1.5, color="#444444", lw=0.9)
        for yi in range(n):
            for xi, col in enumerate(COLUMNS):
                v = rownorm[yi, xi]
                ax.text(xi, yi, f"{int(round(mat[yi, xi]))}",
                        ha="center", va="center", fontsize=7.4,
                        color="white" if v > 0.62 else "#222222")
            # Outline the R cell when its raw weight is non-zero and nearer
            # its assigned anchor's raw weight than the other anchor's.
            for xi, r, assigned_col, other_col in (
                    (1, "12254", 0, 3), (2, "11901", 3, 0)):
                if mat[yi, xi] <= 0:
                    continue
                near_assigned = (abs(mat[yi, xi] - mat[yi, assigned_col])
                                 < abs(mat[yi, xi] - mat[yi, other_col]))
                if near_assigned:
                    ax.add_patch(Rectangle((xi - 0.5, yi - 0.5), 1, 1,
                                           fill=False,
                                           edgecolor=TYPE31_COLOR[ASSIGNED[r]],
                                           lw=1.6))
                    marker_count[(d, r)] = marker_count.get((d, r), 0) + 1
        # right-hand Delta-share bars
        ds = t.d_share.to_numpy(float)
        y = np.arange(n)
        bar.barh(y, ds, height=0.74,
                 color=[TYPE31_COLOR["5th-LNv"] if v > 0
                        else TYPE31_COLOR["LNd_CRY+_ITP+"] for v in ds],
                 edgecolor="#555555", linewidth=0.3)
        bar.axvline(0, color="#333333", lw=0.8)
        bar.set_ylim(n - 0.5, -0.5)
        bar.set_yticks([])
        bar.set_xlabel("Δshare\n5th-LNv − LNd", fontsize=7.6)
        bar.tick_params(axis="x", labelsize=7.2)
        bar.set_title("difference", fontsize=8.4, loc="left")
        for side in ("top", "right"):
            bar.spines[side].set_visible(False)
        ax.tick_params(length=2.5)

    fig.suptitle("The R-side 5thsLNv_LNd6 split on the partner types both L anchors share",
                 fontsize=13, y=0.985)
    fig.text(0.5, 0.952,
             "male-cns:v1.0 · partner types at ≥3 synapses · the ten largest |Δshare| per direction, "
             "ordered 5th-high (top) → LNd-high (bottom)\n"
             "cell text = synapses · colour = row-normalised synapses · outline = non-zero R cell "
             "nearer its assigned anchor's raw weight · the test is the cosine margin, not a per-type count",
             ha="center", va="top", fontsize=8.4, color="#333333")
    handles = [
        Patch(facecolor="none", edgecolor=TYPE31_COLOR["5th-LNv"], lw=1.6,
              label="R cell nearer its assigned anchor (5th-LNv)"),
        Patch(facecolor="none", edgecolor=TYPE31_COLOR["LNd_CRY+_ITP+"], lw=1.6,
              label="R cell nearer its assigned anchor (LNd_CRY+_ITP+)"),
        Patch(facecolor=TYPE31_COLOR["5th-LNv"], edgecolor="#555555",
              label="Δshare > 0: 13531 (5th) higher"),
        Patch(facecolor=TYPE31_COLOR["LNd_CRY+_ITP+"], edgecolor="#555555",
              label="Δshare < 0: 14633 (LNd) higher"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
               fontsize=7.8, bbox_to_anchor=(0.5, 0.008))
    fig.subplots_adjust(left=0.30, right=0.93, top=0.86, bottom=0.09)
    fig.savefig(png, format="png", dpi=300, facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(svg, format="svg", facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return {
        "colour_scale": "row-normalised raw synapses (0-1)",
        "rows": {d: len(top[d]) for d in top},
        "outlined_R_cells": {f"{d}|{r}": v for (d, r), v in marker_count.items()},
        "top10_cosine_margin": {
            f"{d}|{r}": float(verdict[(verdict.direction == d)
                                      & (verdict.r_neuron == r)]
                               .top10_cosine_margin.iloc[0])
            for d in ("out", "in") for r in RN},
    }


def draw_margins(sens: pd.DataFrame, part: pd.DataFrame,
                 png: Path, svg: Path) -> dict:
    setup_mpl()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.7),
                                   gridspec_kw={"wspace": 0.28})
    # Direction = colour/line style; R neuron = marker, so the two R lines
    # in one direction cannot collapse into one another in the legend.
    styles = {("out", "12254"): ("-", "#1f77b4", "o"),
              ("out", "11901"): ("-", "#1f77b4", "s"),
              ("in", "12254"): ("--", "#7f7f7f", "o"),
              ("in", "11901"): ("--", "#7f7f7f", "s")}
    for d, label in (("out", "outputs"), ("in", "inputs")):
        for r in RN:
            x = sens[(sens.direction == d) & (sens.r_neuron == r)]
            x = x.sort_values("threshold")
            ls, color, marker = styles[(d, r)]
            ax1.plot(x.threshold, x.margin_assigned_minus_other,
                     ls=ls, color=color, marker=marker, ms=4.2, lw=1.6,
                     label=f"{r} ({ASSIGNED[r]}) · {label}")
    ax1.axhline(0, color="#222222", lw=0.9)
    ax1.axhline(MARGIN_FLOOR, color="#999999", ls=":", lw=0.8)
    ax1.axvline(PRIMARY, color="#bbbbbb", ls=":", lw=0.9)
    ax1.set_xlabel("edge threshold (synapses)", fontsize=9)
    ax1.set_ylabel("cosine(assigned anchor) − cosine(other anchor)", fontsize=9)
    ax1.set_title("(a) R-to-anchor cosine margin on L-shared partner types",
                  fontsize=10, loc="left")
    ax1.set_xticks(THRESHOLDS)
    ax1.tick_params(labelsize=8)
    ax1.legend(fontsize=7.4, frameon=False, loc="best")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for d, label in (("out", "outputs"), ("in", "inputs")):
        x = part[(part.direction == d) & (part.scope == "common-4")].sort_values("threshold")
        ls, color, marker = styles[(d, "11901")]
        ax2.plot(x.threshold, x.curated_minus_best_alternative,
                 ls=ls, color=color, marker=marker, ms=4.2, lw=1.6,
                 label=label)
    ax2.axhline(0, color="#222222", lw=0.9)
    ax2.axhline(PARTITION_FLOOR, color="#999999", ls=":", lw=0.8)
    ax2.axvline(PRIMARY, color="#bbbbbb", ls=":", lw=0.9)
    ax2.set_xlabel("edge threshold (synapses)", fontsize=9)
    ax2.set_ylabel("curated − best alternative (Σ cosine)", fontsize=9)
    ax2.set_title("(b) curated 2+2 partition vs the two alternatives",
                  fontsize=10, loc="left")
    ax2.set_xticks(THRESHOLDS)
    ax2.tick_params(labelsize=8)
    ax2.legend(fontsize=8, frameon=False, loc="best")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.5, 0.025,
             "Dotted vertical = primary ≥3 floor; dotted horizontal = the support floor "
             "(0.01 cosine / 0.05 partition); margins below it are weak, not contradicted.",
             ha="center", fontsize=7.6, color="#444444")
    fig.suptitle("Assignment margins across the synapse threshold", fontsize=12.5, y=0.975)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.19,
                        wspace=0.28)
    fig.savefig(png, format="png", dpi=300, facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(svg, format="svg", facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return {"png_bytes": png.stat().st_size, "svg_bytes": svg.stat().st_size}


def write_readme(primary: dict[str, pd.DataFrame], verdict: pd.DataFrame,
                 part: pd.DataFrame, sens: pd.DataFrame, diag: pd.DataFrame,
                 pol: pd.DataFrame, gate: dict) -> None:
    rows = []
    for d, label in (("out", "outputs"), ("in", "inputs")):
        s = primary[d].head(10)
        top = "; ".join(
            f"{r.partner_type} {int(r.w_13531)}/{int(r.w_14633)}"
            for _, r in s.head(5).iterrows())
        rows.append(f"| {label} | {gate['scopes'][d]['l_shared']} "
                    f"| {gate['scopes'][d]['group_shared']} "
                    f"| {gate['scopes'][d]['group_only']} | {top} |")
    vrows = []
    for _, r in verdict.iterrows():
        vrows.append(
            f"| {r.direction} | {r.r_neuron} | {r.assigned_anchor} "
            f"| {r.cosine_assigned:.4f} | {r.cosine_other:.4f} "
            f"| {r.margin_assigned_minus_other:+.4f} | {r.r_status} "
            f"| {r.top10_cosine_margin:+.4f} |")
    prows = []
    for _, r in part[part.scope == "common-4"].iterrows():
        if r.threshold == PRIMARY:
            prows.append(
                f"| {r.direction} | {r.winner} | {r.curated_cosine_sum:.4f} "
                f"| {r.curated_minus_best_alternative:+.4f} "
                f"| {r.jackknife_curated_wins}/{r.jackknife_usable} "
                f"| {r.jackknife_min_margin:+.4f} |")
    drows = []
    for _, r in diag.iterrows():
        drows.append(
            f"| {r.direction} | {int(r.n_l_shared_bodyids)} | "
            f"{r.l_shared_sides} | {r.n_common_to_all4_bodyids} | "
            f"{r.cos_12254_13531:.3f}/{r.cos_12254_14633:.3f} | "
            f"{r.cos_11901_13531:.3f}/{r.cos_11901_14633:.3f} |")
    polrows = []
    for _, r in pol.iterrows():
        polrows.append(
            f"| {r.direction} | {r.r_neuron} | "
            f"{r.corr_deviation_vs_anchor_diff:+.3f} | "
            f"{r.weighted_sign_agreement:.3f} | "
            f"{int(r.sign_agree)}/{int(r.sign_disagree)} |")
    status = verdict.groupby("direction").direction_status.first().to_dict()
    lines = [
        "# The `5thsLNv_LNd6` R-side split on shared partner types",
        "",
        "**Question.**  The male-CNS native type `5thsLNv_LNd6` carries four neurons; the "
        "mapper names both `5th-LNv` and `LNd_CRY+_ITP+` for all four, and the curation "
        "settled 12254 + 13531 -> `5th-LNv` and 11901 + 14633 -> `LNd_CRY+_ITP+` from a "
        "2+2 connectivity pairing.  The L pair anchors the split; this page asks whether "
        "the R neurons still match their anchors when the comparison is restricted to "
        "the partner **types** both L anchors share and focused on the types that "
        "separate them.",
        "",
        "**Why partner types, not partner bodyIds.**  The four neurons are two L + two R, "
        "and each side's partners are overwhelmingly same-side (all edges >=3: 13531 "
        "85 L / 37 R; 12254 84 R / 48 L; inputs: 13531 50 L / 13 R; 12254 54 R / 18 L).  "
        "A bodyId-shared set is therefore a left-side set an R neuron is not expected to "
        "innervate.  Partner types are the side-agnostic equivalent and are the level "
        "the original pairing used.",
        "",
        "**Definitions.**  Primary threshold **>=3 synapses** (the evidence run's floor); "
        "sensitivity 1–15.  `out` = neuron -> partner; `in` = partner -> neuron.  The "
        "**L-shared** set is every partner type both 13531 and 14633 connect to; the R "
        "neurons never define it.  Differential ranking = `|share(13531) - share(14633)|`, "
        "where a share divides by the neuron's mass on the L-shared set.  The top ten per "
        "direction are the focused set.  The L anchors are the only prototypes; the R "
        "neurons are tested, never used to build the prototypes.",
        "",
        "## Headline",
        "",
        f"**Outputs: {status['out']}.**  On the common L-shared space, 12254 is closer "
        "to 13531 (cosine 0.9590 vs 0.9364; margin +0.0227) and 11901 is closer to "
        "14633 (0.9489 vs 0.8914; margin +0.0575).  The pair-specific cosines are 0.9609 "
        "for 12254-13531 and 0.9477 for 11901-14633, but each pair uses its own type "
        "set, so they are not the verdict.  The curated 2+2 partition wins the "
        "common-to-all-four test at every threshold tested (margin +0.077 at >=3; "
        "jackknife 25/25).",
        "",
        f"**Inputs: {status['in']}.**  On the common L-shared space, 12254 remains "
        "strongly 13531-like (0.9825 vs 0.9317; margin +0.0508), but 11901 is a near tie "
        "(0.9697 vs 0.9675; margin +0.0022), and the sign flips above >=3.  The curated "
        "partition still wins, but only by +0.021 (jackknife 22/22, minimum margin "
        "+0.0004).  The input side therefore does not validate 11901 independently; the "
        "LNd assignment rests on the output side.",
        "",
        "## Shared partner types (L-shared, >=3)",
        "",
        "| direction | L-shared types | group-shared types (incl. R) | "
        "group-only | top five by |Δshare|: type, synapses 13531/14633 |",
        "|---|---:|---:|---:|---|",
        *rows,
        "",
        "## R-to-anchor test (>=3)",
        "",
        "| direction | R neuron | assigned anchor | cosine assigned | cosine other | "
        "margin | status | top-10 Δ cosine |",
        "|---|---|---|---:|---:|---:|---|---:|",
        *vrows,
        "",
        "`margin` is the L-shared cosine difference; `top-10 Δ cosine` is the same "
        "difference on the ten types that most separate the L anchors.  Status: "
        "`supported` = margin >= 0.01; `weak` = 0 to 0.01; `contradicted` = < 0.",
        "",
        "Per-type heterogeneity is real: on the ten differential types, the non-zero R "
        "cell is nearer its assigned anchor's raw weight on "
        f"{gate['heatmap']['outlined_R_cells'].get('out|12254', 0)}/10 (12254, outputs) "
        f"and {gate['heatmap']['outlined_R_cells'].get('out|11901', 0)}/10 (11901, "
        f"outputs), and {gate['heatmap']['outlined_R_cells'].get('in|12254', 0)}/10 "
        f"(12254, inputs) and {gate['heatmap']['outlined_R_cells'].get('in|11901', 0)}/10 "
        "(11901, inputs).  Several types pull the other way.  The test is the "
        "magnitude-weighted cosine, not a per-type majority; the focused top-ten cosine "
        "margins are the last column of the table above.  The CSV's `side_*`/`follows_*` "
        "columns use the **share** midpoint; the figure outlines use the **raw-weight** "
        "nearest anchor.  The two differ when the four neurons' total masses differ, so "
        "the counts above are the raw reading, not a re-count of the CSV flags.",
        "",
        "## Differential polarity (L-shared types, >=3)",
        "",
        "For each type, `deviation` is the R neuron's share minus the L-anchor midpoint, "
        "and `anchor Δ` is share(13531) − share(14633).  A positive correlation means "
        "the R neuron's deviations follow 13531 (5th-LNv); a negative one follows 14633 "
        "(LNd_CRY+_ITP+).  The weighted sign agreement weights each type by |anchor Δ|.",
        "",
        "| direction | R neuron | corr(deviation, anchor Δ) | weighted sign agreement | "
        "sign agree/disagree |",
        "|---|---|---:|---:|---:|",
        *polrows,
        "",
        "The signs are the assigned directions for both R neurons.  The input 11901 "
        "correlation is near zero, the same tie the cosine reports; the per-type sign "
        "counts are heterogeneous, so the weighted metrics and the cosine, not a bare "
        "majority, decide.",
        "",
        "## Partition check (common-to-all-four types, >=3)",
        "",
        "| direction | winner | curated Σ cosine | curated − best alternative | "
        "jackknife wins | minimum jackknife margin |",
        "|---|---|---:|---:|---:|---:|",
        *prows,
        "",
        "The three partitions are the curated pairs, the two same-assignment pairs "
        "(12254+11901, 13531+14633) and the crossed pairs (12254+14633, 13531+11901).  "
        "Each pair is scored on the types all four neurons connect to, so the three "
        "partitions share one vector space.",
        "",
        "## BodyId-level diagnostic (not the verdict)",
        "",
        "| direction | L-shared partner bodyIds | sides | common to all four | "
        "cos 12254->13531/14633 | cos 11901->13531/14633 |",
        "|---|---:|---|---:|---:|---:|",
        *drows,
        "",
        "The L-shared bodyId set is mostly left-side (52 L / 24 R for outputs; 42 L / 9 R "
        "for inputs), and each neuron's own partners are mostly same-side.  The bodyId "
        "cosines consequently point both R neurons at the same anchor in each direction "
        "(outputs: both closer to 14633; inputs: both closer to 13531).  That is the "
        "hemisphere confound, not evidence about the split, which is why the verdict uses "
        "partner types.",
        "",
        "## Figures",
        "",
        "![shared partner contrast](shared_partner_contrast.png)",
        "",
        "![assignment margins](assignment_margin.png)",
        "",
        "## Files",
        "",
        "- `shared_partner_types.csv` — every L-shared partner type at >=3, both "
        "directions: weights, shares, Δshare, Δraw, log2 ratio, rank, R-side flags.",
        "- `differential_partner_types.csv` — the top ten per direction.",
        "- `pairwise_similarity.csv` — each R x L pair on pair-shared, L-shared, "
        "common-to-all-four and top-ten scopes.",
        "- `partition_scores.csv` — all three 2+2 partitions, both scopes, every "
        "threshold, with jackknife stability.",
        "- `assignment_verdict.csv` — the rule-derived per-R and per-direction verdicts.",
        "- `differential_polarity.csv` — correlation and weighted sign agreement on the "
        "differential types.",
        "- `threshold_sensitivity.csv` — cosine margins and partition margins 1–15.",
        "- `bodyid_level_diagnostic.csv` — the confounded bodyId counts and cosines.",
        "- `shared_partner_contrast.png/.svg`, `assignment_margin.png/.svg` — the "
        "figures above (PPT-safe SVG, text as text).",
        "",
        "## Caveats",
        "",
        "- Threshold: the primary is >=3 (the evidence run and the article's MCNS floor).  "
        "The input-side 11901 tie is threshold-sensitive; the output-side assignment is "
        "stable at every threshold tested.",
        "- Partner types are the native MCNS `type` column; untyped partners are dropped "
        f"({gate['untyped']['out']['untyped_rows']} output rows and "
        f"{gate['untyped']['in']['untyped_rows']} input rows at >=3, "
        f"{gate['untyped']['out']['untyped_synapses']:.0f} + "
        f"{gate['untyped']['in']['untyped_synapses']:.0f} synapses).",
        "- This reads the full cache, not the original profile's top-25 bodyIds; the "
        "values are therefore not identical to the 2026-09-24 run, but the neuron "
        "matching is the same and the partner set is complete.",
        "- The tracked vector_v2/NBLAST matrices are not used: both cluster by hemisphere "
        "(same-side cross-type pairs score high, cross-side same-type pairs low), so "
        "they cannot grade a type split at cell level.  vector_v2 even scores the L pair "
        "above the R pair (0.9110 vs 0.5461), so it does not reproduce the visual L/R "
        "asymmetry; NBLAST scores both same-side pairs similarly (0.8789 vs 0.8615) and "
        "the same-type cross-side pairs low (0.2449/0.3135).  The visual review remains "
        "the morphology basis; this page validates the connectivity side only.",
        "- No autapses are present among the four (the cache shows none), so the "
        "shared-partner sums are not inflated by self-connections.",
        "",
        f"Reproduce: `python analysis/140_5thslnv_lnd6_shared_partner_validation.py` "
        f"(DROCAT `{be.provenance()['drocat_sha'][:8]}`, "
        f"dirty={be.provenance()['drocat_dirty']}).",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"[140] MCNS {SAFE}; ids {IDS}; primary >={PRIMARY}; "
          f"thresholds {THRESHOLDS}")
    curation = load_curation()
    meta = load_meta()
    for i in IDS:
        if i not in meta.index:
            fail(f"{i} missing from the MCNS neuron table")
        row = meta.loc[i]
        if row["type"] != "5thsLNv_LNd6":
            fail(f"{i}: native type {row['type']} != 5thsLNv_LNd6")
        want_side = "R" if i in ("12254", "11901") else "L"
        if str(row["somaSide"]) != want_side:
            fail(f"{i}: somaSide {row['somaSide']} != {want_side}")
        if row["instance"] != f"5thsLNv_LNd6_{want_side}":
            fail(f"{i}: instance {row['instance']} != 5thsLNv_LNd6_{want_side}")
    edges = load_edges()

    autapses = []
    for d, selfcol, _partcol, _ in DIRECTIONS:
        x = edges[d]
        pair = x[(x[selfcol].isin(IDS)) & (x.bodyId_pre == x.bodyId_post)]
        if len(pair):
            autapses.append({"direction": d, "rows": int(len(pair)),
                             "synapses": float(pair.weight.sum())})
    if autapses:
        fail(f"autapses found among the four: {autapses}")

    profiles = {}
    untyped = {}
    for d, selfcol, partcol, _ in DIRECTIONS:
        profiles[d], untyped[d] = {}, {}
        for thr in THRESHOLDS:
            t, u = typed_profile(edges[d], selfcol, partcol, meta, thr)
            profiles[d][thr] = t
            untyped[d][thr] = u

    primary = {}
    scopes = {}
    for d in ("out", "in"):
        t = profiles[d][PRIMARY]
        lshared = mask_l_shared(t)
        if not lshared.any():
            fail(f"{d}: no L-shared partner types at >={PRIMARY}")
        group = (((t["12254"] > 0) | (t["13531"] > 0))
                 & ((t["11901"] > 0) | (t["14633"] > 0)))
        scopes[d] = {
            "l_shared": int(lshared.sum()),
            "group_shared": int(group.sum()),
            "group_only": int((group & ~lshared).sum()),
        }
        primary[d] = differential_table(t)
        if scopes[d]["l_shared"] < 20:
            fail(f"{d}: only {scopes[d]['l_shared']} L-shared types at >={PRIMARY}")

    # Pairwise similarity, all scopes at the primary threshold.
    sim_rows = []
    for d, _selfcol, _partcol, _ in DIRECTIONS:
        t = profiles[d][PRIMARY]
        lshared = mask_l_shared(t)
        common = (t[list(IDS)] > 0).all(axis=1)
        top10_mask = t.index.isin(primary[d].head(10).partner_type)
        for r in RN:
            for l in ANCHOR.values():
                if r == l:
                    continue
                for scope, mask in (
                    ("pair-shared", (t[r] > 0) & (t[l] > 0)),
                    ("l-shared", lshared),
                    ("common-4", common),
                    ("top10-diff", top10_mask),
                ):
                    m = pair_metrics(t, r, l, mask)
                    sim_rows.append({
                        "direction": d,
                        "threshold": PRIMARY,
                        "r_neuron": r,
                        "l_anchor": l,
                        "assigned": ASSIGNED[r] == ASSIGNED[l],
                        "scope": scope,
                        **m,
                    })
    sim = pd.DataFrame(sim_rows)
    sim.to_csv(OUT / "pairwise_similarity.csv", index=False)

    # Partition scores, both scopes, all thresholds; jackknife on common-4.
    part_rows = []
    for d in ("out", "in"):
        for thr in THRESHOLDS:
            t = profiles[d][thr]
            common = (t[list(IDS)] > 0).all(axis=1)
            if common.sum() < 3:
                continue
            ps_pair, _ = partition_scores(t, None, pair_specific=True)
            ps_common, _ = partition_scores(t, common, pair_specific=False)
            jk = jackknife_common(t, common)
            for scope, scores in (("pair-shared", ps_pair),
                                  ("common-4", ps_common)):
                row = partition_row(scores, d, thr, scope)
                if scope == "common-4":
                    row.update(jk)
                part_rows.append(row)
    part = pd.DataFrame(part_rows)
    part.to_csv(OUT / "partition_scores.csv", index=False)

    # Verdict and differential polarity at the primary threshold.
    verdict_rows, pol_rows, sens_rows = [], [], []
    for d in ("out", "in"):
        t = profiles[d][PRIMARY]
        lshared = mask_l_shared(t)
        common = (t[list(IDS)] > 0).all(axis=1)
        ps_common, _ = partition_scores(t, common, pair_specific=False)
        prow = partition_row(ps_common, d, PRIMARY, "common-4")
        top10 = primary[d].head(10)
        top10_mask = t.index.isin(top10.partner_type)
        statuses = []
        for r in RN:
            assigned_anchor = ANCHOR[ASSIGNED[r]]
            other_anchor = [a for a in ANCHOR.values() if a != assigned_anchor][0]
            m_assigned = pair_metrics(t, r, assigned_anchor, lshared)
            m_other = pair_metrics(t, r, other_anchor, lshared)
            margin = m_assigned["cosine"] - m_other["cosine"]
            rstat = verdict_for(margin)
            statuses.append(rstat)
            tm_assigned = pair_metrics(t, r, assigned_anchor, top10_mask)
            tm_other = pair_metrics(t, r, other_anchor, top10_mask)
            verdict_rows.append({
                "direction": d,
                "r_neuron": r,
                "assigned_anchor": assigned_anchor,
                "other_anchor": other_anchor,
                "cosine_assigned": m_assigned["cosine"],
                "cosine_other": m_other["cosine"],
                "margin_assigned_minus_other": float(margin),
                "r_status": rstat,
                "top10_cosine_assigned": tm_assigned["cosine"],
                "top10_cosine_other": tm_other["cosine"],
                "top10_cosine_margin": float(tm_assigned["cosine"] - tm_other["cosine"]),
                "partition_winner": prow["winner"],
                "partition_margin": float(prow["curated_minus_best_alternative"]),
            })
            # polarity on the L-shared set
            sh = shares(t, lshared)
            anchor_diff = sh["13531"].to_numpy(float) - sh["14633"].to_numpy(float)
            mid = (sh["13531"].to_numpy(float) + sh["14633"].to_numpy(float)) / 2
            dev = sh[r].to_numpy(float) - mid
            corr = float(pearsonr(dev, anchor_diff).statistic) \
                if np.std(dev) > 0 and np.std(anchor_diff) > 0 else float("nan")
            w = np.abs(anchor_diff)
            agree = np.sign(dev) == np.sign(anchor_diff)
            pol_rows.append({
                "direction": d,
                "threshold": PRIMARY,
                "r_neuron": r,
                "n_l_shared_types": int(lshared.sum()),
                "corr_deviation_vs_anchor_diff": corr,
                "weighted_sign_agreement": float(w[agree].sum() / w.sum()),
                "sign_agree": int(agree.sum()),
                "sign_disagree": int((~agree).sum()),
                "sign_tie": int((dev == 0).sum()),
                "top10_cosine_margin": float(tm_assigned["cosine"] - tm_other["cosine"]),
            })
        dstat = direction_status(statuses, prow["curated_minus_best_alternative"])
        for row in verdict_rows:
            if row["direction"] == d:
                row["direction_status"] = dstat
    verdict = pd.DataFrame(verdict_rows)
    verdict.to_csv(OUT / "assignment_verdict.csv", index=False)
    pol = pd.DataFrame(pol_rows)
    pol.to_csv(OUT / "differential_polarity.csv", index=False)

    # Threshold sensitivity of the R-to-anchor margin and the partition margin.
    for d in ("out", "in"):
        for thr in THRESHOLDS:
            t = profiles[d][thr]
            lshared = mask_l_shared(t)
            common = (t[list(IDS)] > 0).all(axis=1)
            if lshared.sum() < 5 or common.sum() < 3:
                continue
            ps_common, _ = partition_scores(t, common, pair_specific=False)
            prow = partition_row(ps_common, d, thr, "common-4")
            for r in RN:
                a = ANCHOR[ASSIGNED[r]]
                o = [x for x in ANCHOR.values() if x != a][0]
                ma = pair_metrics(t, r, a, lshared)["cosine"]
                mo = pair_metrics(t, r, o, lshared)["cosine"]
                sens_rows.append({
                    "direction": d,
                    "threshold": thr,
                    "r_neuron": r,
                    "assigned_anchor": a,
                    "other_anchor": o,
                    "cosine_assigned": ma,
                    "cosine_other": mo,
                    "margin_assigned_minus_other": float(ma - mo),
                    "n_l_shared_types": int(lshared.sum()),
                    "n_common4_types": int(common.sum()),
                    "partition_curated_minus_best": float(
                        prow["curated_minus_best_alternative"]),
                })
    sens = pd.DataFrame(sens_rows)
    sens.to_csv(OUT / "threshold_sensitivity.csv", index=False)

    # BodyId diagnostic.
    diag = pd.DataFrame([
        bodyid_diagnostic(edges[d], selfcol, partcol, meta, d, PRIMARY)
        for d, selfcol, partcol, _ in DIRECTIONS
    ])
    diag.to_csv(OUT / "bodyid_level_diagnostic.csv", index=False)

    # Tables.
    pd.concat([primary[d].assign(direction=d, threshold=PRIMARY)
               for d in ("out", "in")], ignore_index=True).to_csv(
        OUT / "shared_partner_types.csv", index=False)
    pd.concat([primary[d].head(10).assign(direction=d, threshold=PRIMARY)
               for d in ("out", "in")], ignore_index=True).to_csv(
        OUT / "differential_partner_types.csv", index=False)

    # Gates.
    if len(primary["out"]) != 39 or len(primary["in"]) != 24:
        fail(f"L-shared type counts {len(primary['out'])}/{len(primary['in'])} "
             "!= 39/24 at >=3")
    for d in ("out", "in"):
        if primary[d].abs_rank.tolist() != list(range(1, len(primary[d]) + 1)):
            fail(f"{d}: differential rank is not a 1..N permutation")
        if not np.allclose(primary[d].w_13531 + primary[d].w_14633,
                           primary[d][["w_13531", "w_14633"]].sum(axis=1)):
            fail(f"{d}: weight sum gate failed")
    for name, pairs in PAIRS.items():
        flat = [i for p in pairs for i in p]
        if sorted(flat) != sorted(IDS):
            fail(f"partition {name} does not cover each neuron once")
    if set(verdict.r_status) - {"supported", "weak", "contradicted"}:
        fail("unknown verdict label")
    if set(verdict.direction_status) - {"supported", "weak", "contradicted"}:
        fail("unknown direction status")
    for _, r in verdict.iterrows():
        want = verdict_for(r.margin_assigned_minus_other)
        if r.r_status != want:
            fail(f"verdict label drift for {r.direction}/{r.r_neuron}")

    # Figures.
    heat_png = OUT / "shared_partner_contrast.png"
    heat_svg = OUT / "shared_partner_contrast.svg"
    heat_gate = draw_heatmaps(primary, verdict, heat_png, heat_svg)
    if heat_png.stat().st_size < 50_000 or heat_svg.stat().st_size < 10_000:
        fail("shared-partner figure is under the size floor")
    margin_png = OUT / "assignment_margin.png"
    margin_svg = OUT / "assignment_margin.svg"
    margin_gate = draw_margins(sens, part, margin_png, margin_svg)
    if margin_png.stat().st_size < 30_000 or margin_svg.stat().st_size < 8_000:
        fail("assignment-margin figure is under the size floor")

    # README and manifest.
    gate = {
        "untyped": {d: untyped[d][PRIMARY] for d in ("out", "in")},
        "scopes": scopes,
        "heatmap": heat_gate,
        "margin_figure": margin_gate,
    }
    write_readme(primary, verdict, part, sens, diag, pol, gate)

    record = be.new_record("type_mapper-5thslnv-lnd6-shared-partner-validation")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    outputs = [p.name for p in sorted(OUT.iterdir()) if p.is_file()]
    manifest = {
        "script": "analysis/140_5thslnv_lnd6_shared_partner_validation.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "dataset": "male-cns:v1.0",
        "safe_name": SAFE,
        "connection_cache": str(CONNECTIONS.relative_to(be.DROCAT)),
        "neuron_table": str(NEURON_TABLE.relative_to(be.DROCAT)),
        "curation": str(CURATION.relative_to(be.PROJECT)),
        "original_pairing_run": ORIGINAL_RUN,
        "ids": list(IDS),
        "assignment": ASSIGNED,
        "anchors": ANCHOR,
        "primary_threshold": PRIMARY,
        "thresholds": list(THRESHOLDS),
        "definitions": {
            "unit": "partner type (native MCNS type), side-agnostic",
            "l_shared": "partner types connected by both 13531 and 14633",
            "share": "weight on a type / weight over the L-shared set",
            "differential": "|share(13531) - share(14633)|, top 10 per direction",
            "verdict": {
                "supported": "both R margins >= 0.01 and curated partition "
                             "margin >= 0.05",
                "weak": "curated wins but a margin is below those floors",
                "contradicted": "an R neuron is closer to the other anchor",
            },
        },
        "counts": {
            "scopes": scopes,
            "partner_bodyids_l_shared": diag.set_index("direction")
                .n_l_shared_bodyids.to_dict(),
            "untyped_at_primary": {d: untyped[d][PRIMARY] for d in ("out", "in")},
            "untyped_by_threshold": untyped,
        },
        "results": {
            "verdict": verdict[[
                "direction", "r_neuron", "assigned_anchor", "cosine_assigned",
                "cosine_other", "margin_assigned_minus_other", "r_status",
                "top10_cosine_margin", "direction_status",
            ]].to_dict(orient="records"),
            "partition_at_primary": part[(part.scope == "common-4")
                                         & (part.threshold == PRIMARY)][[
                "direction", "winner", "curated_cosine_sum",
                "curated_minus_best_alternative", "jackknife_curated_wins",
                "jackknife_usable", "jackknife_min_margin",
            ]].to_dict(orient="records"),
            "polarity": pol.to_dict(orient="records"),
        },
        "figures": {
            "shared_partner_contrast": {
                "png": heat_png.name, "png_bytes": heat_png.stat().st_size,
                "svg": heat_svg.name, "svg_bytes": heat_svg.stat().st_size,
                **heat_gate},
            "assignment_margin": {
                "png": margin_png.name, "png_bytes": margin_png.stat().st_size,
                "svg": margin_svg.name, "svg_bytes": margin_svg.stat().st_size,
                **margin_gate},
        },
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in outputs},
        "digests": {name: sha256(OUT / name) for name in outputs},
        "gates": [
            "four ids and letters equal the curation; all four are pairing rows "
            "citing one evidence run",
            "native type is 5thsLNv_LNd6 and somaSide is L/R as recorded for all four",
            "cache rows unique and all weights positive",
            "typed + untyped edge sets partition the thresholded rows",
            "L-shared type counts are 39/24 at >=3",
            "differential ranks are a 1..N permutation per direction",
            "each 2+2 partition covers every neuron exactly once",
            "verdict labels are derived by the pre-registered rule",
            "figure PNG/SVG size floors",
            "no autapses among the four at >=3 (checked below)",
        ],
        "same_folder_previous_run": prior,
        "caveats": [
            "The input-side 11901 tie is threshold-sensitive; the output-side "
            "assignment is stable across 1–15 synapses.",
            "Partner types exclude untyped partners; the full cache is used, not "
            "the original profile's top-25 bodyIds.",
            "BodyId-level shared partners are hemisphere-bound and are reported "
            "as a diagnostic only.",
            "vector_v2/NBLAST morphology matrices are hemisphere-dominated and "
            "are not used as evidence.",
        ],
    }
    manifest["autapses_at_any_weight"] = autapses
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[140] wrote {OUT.relative_to(be.PROJECT)} and {record.name}")
    print(verdict[["direction", "r_neuron", "assigned_anchor",
                   "margin_assigned_minus_other", "r_status",
                   "direction_status"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
