#!/usr/bin/env python
"""208 — ipsi/contra symmetry of the top-10 + hub upstream neurons.

Question
    For each individual strict bilateral upstream neuron of the 14
    top-10 + hub types, what is the symmetry factor
    `contralateral clock synapses / ipsilateral clock synapses`?

Inputs
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
    DROCAT neuron indexes and connection caches for FAFB / MCNS.

Outputs
    data/clock-upstream-2hop/bilateral/top10_hub/symmetry/
      README.md, manifest.json
      tables/17_symmetry_by_neuron.csv
      tables/18_symmetry_summary.csv
      tables/19_symmetry_by_type.csv
      figures/symmetry_factor_by_type.{png,svg}
      figures/symmetry_factor_by_neuron_pooled.{png,svg}
    records/<date>_type_mapper-clock-upstream-symmetry/

Rule
    Scope is the strict bilateral cells of the 14 upstream types in the
    top-10 + hub network (`15`). For each cell, ipsi = sum of its raw
    synapses onto clock neurons on the cell's own soma side; contra = sum
    onto the opposite side. Autapses removed; both clock sides are L/R.
    Symmetry factor = contra / ipsi. Raw weights are used (no >=3 floor);
    all cells in this strict set have both sides represented.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import textwrap
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)
#: the naming rule lives in `204`, where the two cell scopes were introduced,
#: so the symmetry pages and the coverage pages cannot drift apart
m204 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m204", Path(__file__).with_name("204_top10_bilateral_upstream.py")))
m204.__spec__.loader.exec_module(m204)
#: the SVG tick-grouping pass (axis spine + tick marks in one group), already
#: loaded by `204` so both pages share one instance
m73 = m204.m73

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "top10_hub" / "symmetry"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
NODES = ROOT / "top10_hub" / "tables" / "15_top10_hub_nodes.csv"
COLORS = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4"}


def log(*a):
    print(*a, flush=True)


def load_upstream_types():
    nodes = pd.read_csv(NODES, dtype={"node": str})
    up = nodes.loc[nodes.role == "upstream"]
    #: `205` records which hub pulled each addition in ("" = global top-10)
    extra = sorted(up.loc[up.hub_group.astype(str).ne(""), "node"]) \
        if "hub_group" in up.columns else []
    return set(up.node), extra


def build():
    types, _ = load_upstream_types()
    roster = m193._roster()
    rows = []
    for lab in ("FAFB", "MCNS"):
        safe = m193.META[lab]["safe"]
        clock_of, _ = roster[lab]
        idx = pd.read_parquet(
            m193.be.NEURON_INDEXES / safe / "neuron_index.parquet",
            columns=["bodyId", m193.META[lab]["side_col"]]
            + (["rootSide"] if lab == "MCNS" else []))
        idx["bodyId"] = idx.bodyId.astype(str)
        side = [m193._side(v, lab) for v in idx[m193.META[lab]["side_col"]]]
        if lab == "MCNS":
            side = [s if s != "U" else m193._side(r, lab)
                    for s, r in zip(side, idx.rootSide)]
        side_of = dict(zip(idx.bodyId, side))
        clock_side = {b: side_of.get(b, "U") for b in clock_of}
        d01 = pd.read_csv(ROOT / "tables" /
                          f"01_bilateral_neurons_{safe}.csv",
                          dtype={"bodyId_pre": str})
        cells = (d01[d01.pre_key.isin(types)]
                 .drop_duplicates("bodyId_pre"))
        cache = pd.read_parquet(
            m193.be.CACHE / safe / "connections.parquet",
            columns=["bodyId_pre", "bodyId_post", "weight"])
        cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
        cache["bodyId_post"] = cache.bodyId_post.astype(str)
        c = cache.groupby(["bodyId_pre", "bodyId_post"], as_index=False) \
            .weight.sum()
        c = c[c.bodyId_pre != c.bodyId_post]
        c = c[c.bodyId_pre.isin(set(cells.bodyId_pre))
              & c.bodyId_post.isin(clock_of)].copy()
        c["pre_side"] = c.bodyId_pre.map(side_of)
        c["post_side"] = c.bodyId_post.map(clock_side)
        for r in cells.itertuples():
            x = c[c.bodyId_pre == r.bodyId_pre]
            ps = side_of.get(r.bodyId_pre, "U")
            ipsi = float(x.loc[x.post_side == ps, "weight"].sum())
            contra = float(
                x.loc[x.post_side.isin(["L", "R"])
                      & (x.post_side != ps), "weight"].sum())
            rows.append({
                "dataset": lab, "bodyId_pre": r.bodyId_pre,
                "pre_key": r.pre_key, "pre_display": r.pre_display,
                "pre_native": r.pre_native,
                "pre_soma_side": ps,
                "ipsi_synapses": ipsi, "contra_synapses": contra,
                "total_clock_synapses": ipsi + contra,
                "symmetry_factor": contra / ipsi if ipsi else np.nan,
                #: the same balance as a share, so it is bounded and finite
                #: even for a cell with no ipsilateral clock synapse at all
                "contra_share": (contra / (ipsi + contra)
                                 if ipsi + contra else np.nan),
            })
    per = pd.DataFrame(rows)
    share_of_factor = per.contra_share.where(
        per.symmetry_factor.notna())
    expect = per.symmetry_factor / (1.0 + per.symmetry_factor)
    drift = (share_of_factor.fillna(0) - expect.fillna(0)).abs().max()
    if drift > 1e-12:
        m193.cs.fail(f"contra_share and symmetry_factor disagree "
                     f"(max drift {drift})")
    if (per.contra_share < 0).any() or (per.contra_share > 1).any():
        m193.cs.fail("contra_share outside 0-1")
    if per.contra_share.isna().any():
        m193.cs.fail(f"{int(per.contra_share.isna().sum())} cells have no "
                     "clock synapse at all")
    return per


def scope_names(per):
    """The native groups each type's strict cells actually involve, and the
    display name trimmed to them.

    Every cell plotted here is bilateral, so this is the lane's
    bilateral-cells scope: FAFB's AN05B101 is contributed by `AN_multi_92`
    alone, because the `AN_multi_97` pair is unilateral and never enters.
    """
    out = {}
    for key, d in per.groupby("pre_key"):
        nat = {x for x in d.pre_native if str(x)}
        out[key] = (sorted(nat),
                    m204.restrict_display(d.pre_display.iloc[0], nat))
    return out


def summarize(per):
    rows = []
    for lab, d in list(per.groupby("dataset")) + [("pooled", per)]:
        f = d.symmetry_factor.dropna()
        rows.append({
            "dataset": lab, "neurons": len(d),
            "ipsi_only": int((d.contra_synapses == 0).sum()),
            "contra_only": int((d.ipsi_synapses == 0).sum()),
            "factor_lt_half": int((f < 0.5).sum()),
            "factor_half_one": int(((f >= 0.5) & (f < 1)).sum()),
            "factor_eq_1": int((f == 1).sum()),
            "factor_one_two": int(((f > 1) & (f <= 2)).sum()),
            "factor_gt_2": int((f > 2).sum()),
            "median": float(f.median()), "mean": float(f.mean()),
            "median_share": float(d.contra_share.median()),
            "mean_share": float(d.contra_share.mean()),
            "q1": float(f.quantile(0.25)), "q3": float(f.quantile(0.75)),
            "ipsi_total": float(d.ipsi_synapses.sum()),
            "contra_total": float(d.contra_synapses.sum()),
            "aggregate_factor": (float(d.contra_synapses.sum()
                                      / d.ipsi_synapses.sum())
                                 if d.ipsi_synapses.sum() else np.nan),
        })
    return pd.DataFrame(rows)


def by_type(per, names):
    rows = []
    for (lab, key), d in per.groupby(["dataset", "pre_key"]):
        f = d.symmetry_factor
        rows.append({
            "dataset": lab, "pre_key": key,
            "pre_display": d.pre_display.iloc[0],
            "natives_strict": ";".join(names[key][0]),
            "pre_display_strict": names[key][1],
            "neurons": len(d),
            "ipsi_synapses": float(d.ipsi_synapses.sum()),
            "contra_synapses": float(d.contra_synapses.sum()),
            "aggregate_factor": (float(d.contra_synapses.sum()
                                      / d.ipsi_synapses.sum())
                                 if d.ipsi_synapses.sum() else np.nan),
            "median_factor": float(f.median()), "mean_factor": float(f.mean()),
            "n_lt_1": int((f < 1).sum()), "n_eq_1": int((f == 1).sum()),
            "n_gt_1": int((f > 1).sum()),
        })
    return pd.DataFrame(rows)


def merged_by_type(per, by, names):
    rows = []
    for key, d in per.groupby("pre_key"):
        f = d.symmetry_factor
        ipsi = float(d.ipsi_synapses.sum())
        contra = float(d.contra_synapses.sum())
        sub = by[by.pre_key == key].set_index("dataset")
        vals = {
            lab: float(sub.loc[lab, "aggregate_factor"])
            if lab in sub.index else np.nan
            for lab in ("FAFB", "MCNS")
        }
        rows.append({
            "pre_key": key, "pre_display": d.pre_display.iloc[0],
            "natives_strict": ";".join(names[key][0]),
            "pre_display_strict": names[key][1],
            "neurons": len(d),
            "n_FAFB": int((d.dataset == "FAFB").sum()),
            "n_MCNS": int((d.dataset == "MCNS").sum()),
            "ipsi_synapses": ipsi, "contra_synapses": contra,
            "aggregate_factor": contra / ipsi if ipsi else np.nan,
            "mean_dataset_factor": float(np.nanmean(list(vals.values()))),
            "FAFB_factor": vals["FAFB"], "MCNS_factor": vals["MCNS"],
            "median_factor": float(f.median()), "mean_factor": float(f.mean()),
            "n_lt_1": int((f < 1).sum()), "n_eq_1": int((f == 1).sum()),
            "n_gt_1": int((f > 1).sum()),
        })
    return (pd.DataFrame(rows)
            .sort_values("aggregate_factor", ascending=False)
            .reset_index(drop=True))


def plot_merged(merged):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    d = merged.sort_values("aggregate_factor", ascending=False)
    fig, ax = plt.subplots(figsize=(9.0, 5.8))
    y = np.arange(len(d))
    ax.barh(y, d.aggregate_factor, height=0.62, color="#6B7280",
            alpha=0.7, label="pooled (contra/ipsi)")
    ax.scatter(d.FAFB_factor, y, s=28, marker="o", color=COLORS["FAFB"],
               zorder=4, label="FAFB aggregate")
    ax.scatter(d.MCNS_factor, y, s=30, marker="^", color=COLORS["MCNS"],
               zorder=4, label="MCNS aggregate")
    ax.axvline(1, color="#333333", lw=0.9, ls="--")
    ax.invert_yaxis()          # strongest contra/ipsi at the top
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.pre_display_strict} ({int(r.neurons)} neurons · "
                        f"{int(r.n_FAFB)} F / {int(r.n_MCNS)} M)"
                        for r in d.itertuples()], fontsize=8)
    ax.set_xlabel("contralateral / ipsilateral clock synapses")
    ax.set_title("Merged FAFB+MCNS symmetry factor by upstream type",
                 fontsize=10)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    fig.text(0.01, 0.005,
             "Scope: strict bilateral cells only — the same population as the "
             "bilateral-cells coverage page, so a mapped type is named by the "
             "native groups its bilateral cells actually involve "
             "(FAFB's AN05B101 is AN_multi_92; the unilateral AN_multi_97 pair "
             "is not here). Rows run strongest-contra first.",
             fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    FIGURES.mkdir(parents=True, exist_ok=True)
    base = FIGURES / "symmetry_factor_merged_by_type"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[208]   {base.name}.png / .svg")


def plot_pooled(per, summ):
    """One panel for both volumes, on a bounded contra share.

    `plot()` splits the same cells by volume, which answers *does each volume
    agree* — but the question the summary folder asks is *where the population
    sits*, and 55 FAFB cells plus 54 male-CNS cells are one set of neurons. So
    here they share one axis: colour is the volume, marker is the soma side
    (the page's two distinctions stay, the split does not).

    The axis is `contra / (contra + ipsi)` from `17`, not the ratio: it is
    bounded at 0 and 1 with 0.5 as the balanced line, and a cell with no
    ipsilateral clock synapse reads 1.0 instead of infinity. The ratio stays
    published in `17.symmetry_factor` and on the per-volume page.

    Types run down the y axis and the share across x, which is the orientation
    the merged-by-type page uses, and each type's summary is an **error bar**
    (median with the interquartile range as the whiskers) rather than a single
    median mark, so the spread inside a type reads off the page.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    d = per.sort_values(["pre_key", "dataset", "bodyId_pre"]).copy()
    stat = d.groupby("pre_key").contra_share.agg(
        median="median", q1=lambda s: s.quantile(0.25),
        q3=lambda s: s.quantile(0.75))
    order = stat["median"].sort_values(ascending=False).index.tolist()
    pos = {k: i for i, k in enumerate(order)}
    n_all = d.groupby("pre_key").size()
    n_by = d.groupby(["pre_key", "dataset"]).size().unstack(fill_value=0)
    #: y labels are the MCNS type name alone (the user's ask: no FAFB name in
    #: parentheses); a type without an MCNS native falls back to its key
    nat = (d.groupby(["pre_key", "dataset"]).pre_native
           .apply(lambda s: "/".join(sorted({x for x in s if str(x)}))))
    label_of = {k: nat.get((k, "MCNS"), k) for k in n_all.index}
    fig, ax = plt.subplots(figsize=(3.6, 4.4))
    rng = np.random.default_rng(7)
    #: soma side is merged: the marker says the volume, nothing else
    for lab, marker in (("FAFB", "^"), ("MCNS", "o")):
        sub = d[d.dataset == lab]
        ax.scatter(sub.contra_share,
                   [pos[k] + rng.uniform(-0.18, 0.18) for k in sub.pre_key],
                   s=20, marker=marker, color=COLORS[lab], alpha=0.68,
                   linewidths=0, label=lab)
    st = stat.loc[order]
    lo, hi = st["median"] - st["q1"], st["q3"] - st["median"]
    ys = [pos[k] for k in order]
    #: one line weight for the whisker, its caps and the median tick
    lw = 1.2
    ax.errorbar(st["median"], ys, xerr=[lo, hi], fmt="none",
                ecolor="#222222", elinewidth=lw, capsize=2.6, capthick=lw,
                zorder=6)
    #: the median is a short vertical line on the whisker — no diamond
    for m, y in zip(st["median"], ys):
        ax.plot([m, m], [y - 0.2, y + 0.2], color="#222222", lw=lw,
                zorder=7, solid_capstyle="butt")
    from matplotlib.lines import Line2D
    med_handle = Line2D([0], [0], color="#222222", lw=lw,
                        label="median (vertical), IQR capped")
    ax.axvline(0.5, color="#555555", lw=0.9, ls="--")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([label_of[k] for k in order], fontsize=6.5)
    #: the share page draws visible y tick marks; this page matches it
    ax.tick_params(axis="y", which="major", width=0.8, length=3.5)
    ax.invert_yaxis()          # strongest contra at the top, as the pages do
    ax.set_xlim(-0.02, 1.02)
    #: x ticks at 0 : 0.25 : 1 (the user's ask)
    x_ticks = np.arange(0.0, 1.01, 0.25)
    ax.set_xticks(x_ticks)
    ax.set_xticklabels([f"{v:g}" for v in x_ticks], fontsize=6)
    ax.set_xlabel("contra / (contra + ipsi)")
    ax.set_ylabel("upstream type (bilateral cells)", labelpad=2, fontsize=7)
    pooled = summ[summ.dataset == "pooled"].iloc[0]
    ax.set_title(
        f"Both volumes pooled  n={int(pooled.neurons)}  "
        f"median={pooled.median_share:.3f}  "
        f"<0.5: {int(pooled.factor_lt_half + pooled.factor_half_one)}  "
        f"=0.5: {int(pooled.factor_eq_1)}  "
        f">0.5: {int(pooled.factor_one_two + pooled.factor_gt_2)}",
        fontsize=9.5)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles + [med_handle], labels + [med_handle.get_label()],
              frameon=False, fontsize=5.5, loc="lower right")
    fig.suptitle("Symmetry of top-10 + hub upstream neurons\n"
                 "contralateral share of the clock synapses", fontsize=9.5)
    #: no footnote here; the same axes box as the share page
    fig.subplots_adjust(left=0.33, right=0.98, bottom=0.10,
                        top=0.86)
    FIGURES.mkdir(parents=True, exist_ok=True)
    base = FIGURES / "symmetry_factor_by_neuron_pooled"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    #: group the axis spine with its tick MARKS (labels stay their own groups)
    m73._regroup_svg_ticks_with_axis(base.with_suffix(".svg"))
    plt.close(fig)
    log(f"[208]   {base.name}.png / .svg  "
        f"(median share {pooled.median_share:.3f}, "
        f"{int((d.contra_share == 1).sum())} cells fully contralateral)")
    return [base.with_suffix(".png"), base.with_suffix(".svg")]


def plot(per, summ):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.6), sharey=True)
    rng = np.random.default_rng(7)
    for ax, lab in zip(axes, ("FAFB", "MCNS")):
        d = per[per.dataset == lab].copy()
        # strongest-contra type first, so both panels read left to right the
        # same way the merged page reads top to bottom
        order = (d.groupby("pre_key").symmetry_factor.median()
                 .sort_values(ascending=False).index.tolist())
        n_by = d.groupby("pre_key").size()
        pos = {k: i for i, k in enumerate(order)}
        for side, marker in (("L", "o"), ("R", "^")):
            sub = d[d.pre_soma_side == side]
            ax.scatter(
                [pos[k] + rng.uniform(-0.15, 0.15) for k in sub.pre_key],
                np.log2(sub.symmetry_factor), s=18, marker=marker,
                color=COLORS[lab], alpha=0.72, linewidths=0,
                label=f"{side} soma")
        med = d.groupby("pre_key").symmetry_factor.median()
        ax.scatter([pos[k] for k in order], np.log2(med.loc[order]),
                   marker="D", s=30, color="#222222", zorder=5,
                   label="type median")
        ax.axhline(0, color="#555555", lw=0.9, ls="--")
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels([f"{k} ({int(n_by[k])})" for k in order],
                           rotation=55, ha="right", fontsize=7)
        ax.set_yticks(np.log2([0.125, 0.25, 0.5, 1, 2, 4, 8]))
        ax.set_yticklabels(["0.125", "0.25", "0.5", "1", "2", "4", "8"])
        ax.set_ylabel("contra / ipsi (log2)" if lab == "FAFB" else "")
        s = summ[summ.dataset == lab].iloc[0]
        ax.set_title(
            f"{lab}  n={int(s.neurons)}  median={s['median']:.2f}  "
            f"<1: {int(s.factor_lt_half + s.factor_half_one)}  "
            f">1: {int(s.factor_one_two + s.factor_gt_2)}", fontsize=9)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Symmetry of top-10 + hub upstream neurons — "
                 "contralateral / ipsilateral clock synapses", fontsize=11)
    fig.text(0.01, 0.005,
             "Scope: the strict bilateral cells of the 14 top-10 + hub types — "
             "unilateral cells of the same type are not plotted here (see "
             "`230`/`41` for the full roster). Tick labels give the number of "
             "neurons of that type in that volume; types run strongest type "
             "median first.",
             fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.085, 1, 0.95))
    FIGURES.mkdir(parents=True, exist_ok=True)
    base = FIGURES / "symmetry_factor_by_type"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[208]   {base.name}.png / .svg")


def readme(per, summ, by, merged, extra, names, pooled_pages):
    published = per.drop_duplicates("pre_key").set_index("pre_key").pre_display
    renamed = {k: v[1] for k, v in names.items() if v[1] != str(published[k])}
    lines = [
        "# `top10_hub/symmetry/` — ipsi/contra symmetry",
        "",
        "Scope: the **strict bilateral cells** of the 14 upstream types in",
        "the top-10 + hub network (the 10 coverage top-10 types plus each",
        "hub's top-3 by synapses: " + ", ".join(extra) + "). For each",
        "neuron, ipsi = raw synapses onto clock",
        "neurons on its own soma side; contra = raw synapses onto the",
        "opposite side; factor = contra / ipsi. Autapses removed; FAFB and",
        "MCNS are separate.",
        "",
        "**Naming follows the scope.** A mapped type is named by the native",
        "groups its plotted cells belong to, so these pages — bilateral cells",
        "only — can carry a shorter name than the whole-type figures: "
        + ("; ".join(f"**{published[k]}** → **{v}** (natives "
                     f"{'; '.join(names[k][0])})"
                     for k, v in sorted(renamed.items()))
           if renamed else "no name changes in this scope")
        + ". `204`'s table `13` publishes the same trimmed name for the "
        "types the two share, and a gate refuses any drift between them.",
        "",
        "## Summary",
        "",
        "| dataset | neurons | <1 | =1 | >1 | median | mean | ipsi total | contra total |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in summ.itertuples():
        lt = int(r.factor_lt_half + r.factor_half_one)
        gt = int(r.factor_one_two + r.factor_gt_2)
        lines.append(
            f"| {r.dataset} | {int(r.neurons)} | {lt} | "
            f"{int(r.factor_eq_1)} | {gt} | {r.median:.3f} | {r.mean:.3f} | "
            f"{r.ipsi_total:,.0f} | {r.contra_total:,.0f} |")
    p = summ[summ.dataset == "pooled"].iloc[0]
    lines += [
        "",
        "## Merged datasets",
        "",
        f"Pooled across FAFB+MCNS: **{int(p.neurons)} neurons**, aggregate",
        f"factor **{p.aggregate_factor:.3f}** ({p.contra_total:,.0f}/"
        f"{p.ipsi_total:,.0f}); median {p['median']:.3f}.",
        "",
        "| upstream type | cells (F/M) | pooled aggregate | mean of F/M factors | median | <1 / =1 / >1 |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for r in merged.itertuples():
        lines.append(
            f"| {r.pre_display} | {int(r.n_FAFB)}/{int(r.n_MCNS)} | "
            f"{r.aggregate_factor:.2f} | {r.mean_dataset_factor:.2f} | "
            f"{r.median_factor:.2f} | "
            f"{int(r.n_lt_1)} / {int(r.n_eq_1)} / {int(r.n_gt_1)} |")
    lines += [
        "",
        "## Type medians",
        "",
        "| dataset | type | neurons | median | aggregate factor | <1 / =1 / >1 |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for r in by.sort_values(["dataset", "median_factor"]).itertuples():
        lines.append(
            f"| {r.dataset} | {r.pre_display} | {int(r.neurons)} | "
            f"{r.median_factor:.2f} | {r.aggregate_factor:.2f} | "
            f"{int(r.n_lt_1)} / {int(r.n_eq_1)} / {int(r.n_gt_1)} |")
    lines += [
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/17_symmetry_by_neuron.csv` | per-neuron ipsi/contra counts, the ratio `symmetry_factor` and the bounded `contra_share = contra/(contra+ipsi)` |",
        "| `tables/18_symmetry_summary.csv` | dataset and pooled counts, ratio and share medians |",
        "| `tables/19_symmetry_by_type.csv` | per-type medians and counts |",
        "| `tables/20_symmetry_by_type_merged.csv` | merged FAFB+MCNS factors by type |",
        "| `figures/symmetry_factor_by_type.{png,svg}` | distribution by type |",
        "| `figures/symmetry_factor_by_neuron_pooled.{png,svg}` | the same cells of both volumes on one axis: contra share across, type down (MCNS name only), orange triangle = FAFB and blue circle = MCNS with soma sides merged, capped IQR with a vertical median line, legend inside the axes |",
        "| `figures/symmetry_factor_merged_by_type.{png,svg}` | merged factors |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/208_top10_hub_symmetry.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    log(f"[208] symmetry — {datetime.now():%Y-%m-%d %H:%M:%S}")
    per = build()
    summ = summarize(per)
    names = scope_names(per)
    #: the trimmed names must agree with what `204` publishes for the same
    #: scope, or the two figure families would be naming types differently
    cov = pd.read_csv(ROOT / "top10" / "tables" / "13_top10_type_coverage.csv",
                      dtype={"pre_key": str})
    shared = set(cov.pre_key) & set(names)
    wrong = [(k, cov.loc[cov.pre_key == k, "pre_display_bilateral_cells"].iloc[0],
              names[k][1]) for k in sorted(shared)
             if str(cov.loc[cov.pre_key == k,
                            "pre_display_bilateral_cells"].iloc[0])
             != names[k][1]]
    if wrong:
        m193.cs.fail("the symmetry pages name types differently from the "
                     "bilateral-cells coverage page: "
                     + "; ".join(f"{k}: {a} != {b}" for k, a, b in wrong))
    published = per.drop_duplicates("pre_key").set_index("pre_key").pre_display
    renamed = {k: v[1] for k, v in names.items() if v[1] != str(published[k])}
    log(f"[208] scope names: {len(renamed)} type(s) renamed for the "
        "bilateral-cells scope: "
        + ("; ".join(f"{k} -> {v}" for k, v in sorted(renamed.items()))
           if renamed else "none"))
    by = by_type(per, names)
    per.to_csv(TABLES / "17_symmetry_by_neuron.csv", index=False)
    summ.to_csv(TABLES / "18_symmetry_summary.csv", index=False)
    by.to_csv(TABLES / "19_symmetry_by_type.csv", index=False)
    merged = merged_by_type(per, by, names)
    merged.to_csv(TABLES / "20_symmetry_by_type_merged.csv", index=False)
    plot(per, summ)
    pooled_pages = plot_pooled(per, summ)
    _pl = summ[summ.dataset == "pooled"].iloc[0]
    pmed, pat = _pl.median_share, int(_pl.factor_eq_1)
    pbelow = int(_pl.factor_lt_half + _pl.factor_half_one)
    pabove = int(_pl.factor_one_two + _pl.factor_gt_2)
    plot_merged(merged)
    (OUT / "README.md").write_text(
        readme(per, summ, by, merged, load_upstream_types()[1], names,
               pooled_pages),
        encoding="utf-8")
    manifest = {
        "script": "analysis/208_top10_hub_symmetry.py",
        "operation": "208 — top-10 + hub upstream symmetry",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "strict bilateral cells of the 14 top-10_hub types; "
                "ipsi = same-side clock synapses, contra = opposite-side; "
                "factor = contra / ipsi; raw weights; autapses removed; "
                "type names trimmed to the native groups the bilateral "
                "cells involve, gated against 204's table 13",
        "scope_names_renamed": {k: v for k, v in sorted(renamed.items())},
        "counts": {"neurons": len(per),
                   "FAFB": int((per.dataset == "FAFB").sum()),
                   "MCNS": int((per.dataset == "MCNS").sum())},
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  (TABLES / "17_symmetry_by_neuron.csv",
                   TABLES / "18_symmetry_summary.csv",
                   TABLES / "19_symmetry_by_type.csv",
                   TABLES / "20_symmetry_by_type_merged.csv",
                   FIGURES / "symmetry_factor_by_type.png",
                   FIGURES / "symmetry_factor_by_type.svg",
                   FIGURES / "symmetry_factor_merged_by_type.png",
                   FIGURES / "symmetry_factor_merged_by_type.svg",
                   *pooled_pages,
                   OUT / "README.md")],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-symmetry")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 208 — top-10 + hub upstream symmetry "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** For each individual strict bilateral upstream neuron",
        "of the top-10 + hub types, what is contralateral/ipsilateral clock",
        "synapse ratio?",
        "",
        "**Result.** " + "; ".join(
            f"{r.dataset}: n={int(r.neurons)}, median={r.median:.2f}, "
            f"{int(r.factor_lt_half + r.factor_half_one)} <1, "
            f"{int(r.factor_eq_1)} =1, "
            f"{int(r.factor_one_two + r.factor_gt_2)} >1"
            for r in summ.itertuples()) + ".",
        "",
        "**Merged datasets.** Pooled aggregate factor "
        f"{summ[summ.dataset == 'pooled'].iloc[0].aggregate_factor:.3f} "
        f"({summ[summ.dataset == 'pooled'].iloc[0].contra_total:,.0f}/"
        f"{summ[summ.dataset == 'pooled'].iloc[0].ipsi_total:,.0f}); "
        "contra-biased: " + ", ".join(
            f"{r.pre_key} {r.aggregate_factor:.2f}"
            for r in merged.head(3).itertuples()) + "; ipsi-biased: "
        + ", ".join(f"{r.pre_key} {r.aggregate_factor:.2f}"
                    for r in merged.tail(3).itertuples()) + ".",
        "",
        "**Method.** Strict bilateral cells of the 14 top-10_hub types;",
        "ipsi = same-soma-side clock synapses; contra = opposite-side;",
        "factor = contra / ipsi; raw synapse weights, autapses removed.",
        "",
        "**Scope naming, counts and order.** The population here is already",
        "the bilateral-cells scope, so `17`/`19`/`20` now carry",
        "`natives_strict` and `pre_display_strict`, and the pages label each",
        "type with its distinct neuron count and its FAFB/MCNS split: "
        + ("; ".join(f"**{published[k]}** → **{v}**"
                     for k, v in sorted(renamed.items()))
           if renamed else "no name changes")
        + ". A gate refuses any difference between these trimmed names and",
        "`204`'s `13.pre_display_bilateral_cells` for the shared types. Both",
        "pages now run strongest-first (merged top-down, per-neuron panels",
        "left-to-right), matching the coverage pages.",
        "",
        "**Pooled per-neuron page (added 2026-11-06 for `231`).**",
        "`symmetry_factor_by_neuron_pooled.{png,svg}` draws all",
        f"{len(per)} bilateral cells of **both** volumes on one axis —",
        "colour = volume, marker = soma side — because the summary folder",
        "reports one population, and the two-panel `symmetry_factor_by_type`",
        "answers the other question (does each volume agree). Same rows of",
        "`17`, nothing recomputed.",
        "",
        "**Orientation and summary mark (the user's next ask).** The page was",
        "rotated — types run down the y axis and the contra share across x,",
        "the way the merged-by-type page reads — and the median diamond",
        "became an **error bar**: median with the interquartile range as the",
        "whiskers (q1 to q3, capped), so each type's spread reads off the",
        "page and the footnote says explicitly that it is an IQR, not a",
        "confidence interval.",
        "",
        "**Half again, and the mark clarified (the user's next asks).**",
        "The canvas is halved once more (3.7 × 6.6 in). The diamond is gone",
        "for good: each type's summary is a **capped horizontal IQR line**",
        "(q1 to q3) with the median drawn as a **short vertical line** on it",
        "— 'no marker' meant no diamond, not no median. The y ticks are the",
        "**type name alone**; since 2026-11-08 the **MCNS name only** (the user",
        "asked to drop the FAFB name in parentheses), so AN05B101, MeVPLo2,",
        "SMP082, PRW041 and SMP509 read without their FAFB alternatives; the",
        "cell counts stay in `19`/`20`, not on the axis. The canvas width is",
        "3/4 of the earlier 4.8 in (3.6 in).",
        "",
        "**The axis is the bounded share, not the ratio (the user's next "
        "ask).**",
        "The pooled page plots `contra / (contra + ipsi)` on 0-1 with the",
        "balanced line at 0.5: 0 is all-ipsilateral, 1 all-contralateral, and",
        "a cell with no ipsilateral clock synapse reads 1.0 instead of the",
        "ratio's infinity. `17` gained `contra_share`, `18` gained",
        f"`median_share` / `mean_share` \u2014 pooled median share "
        f"{pmed:.3f}, with {pbelow} cells below 0.5, {pat} at 0.5 and "
        f"{pabove} above — the same partition the ratio",
        "buckets give (`factor < 1` is exactly `share < 0.5`). The ratio stays",
        "published in `17.symmetry_factor`, on the per-volume page and on the",
        "merged-by-type factor page; a gate refuses any drift between the two",
        "forms of the same number (`share = factor/(1+factor)`) and any share",
        "outside 0-1.",
        "",
        "**Ticks and page size (the user's next ask).** The axis now runs 0.0",
        "to 1.0 in equal 0.1 steps (the first pass had 0.1/0.25/0.5/0.75/0.9",
        "marks, which are not equal intervals), and the page is half as wide",
        "as before — 5.8 in instead of 11.6 — with the type labels rotated 90",
        "at 6 pt, the title, legend and footnote wrapped to that width so",
        "they no longer stretch the canvas.",
        "",
        "**Soma sides merged, marker = volume, legend inside (the user's",
        "next ask).** L and R are no longer drawn apart: FAFB is an orange",
        "triangle and male-CNS a blue circle, one point per cell, and the",
        "legend now sits inside the axes (lower right) instead of under",
        "them. Same values, same rows.",
        "",
        "**Footnote dropped, canvas widened (the user's next ask).** The",
        "annotation block under the page is gone and the figure is",
        "4.8 × 6.6 in (+30 % width). The axes box is now fixed with",
        "`subplots_adjust(left=0.33, right=0.98, bottom=0.135, top=0.86)`,",
        "the same box the to-clock share page uses, so the two pages line up",
        "when placed side by side; the legend sits under the axis and carries",
        "what the footnote used to.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/208_top10_hub_symmetry.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[208] record: {record}")
    log("[208] DONE")


if __name__ == "__main__":
    main()
