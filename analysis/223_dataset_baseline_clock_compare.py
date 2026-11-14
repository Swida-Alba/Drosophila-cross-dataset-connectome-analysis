#!/usr/bin/env python
"""223 — clock-style per-row view and clock-vs-baseline comparison.

Question
    If the non-clock types of `222` are put into the clock plates'
    per-row composition grammar, what does the baseline look like, and
    where do the 32 clock types actually sit in it?

Inputs
    data/clock-upstream-2hop/dataset_baseline/tables/
        02_per_type_composition_<safe>.csv   (per non-clock type)
        07_clock_overlay.csv                 (32 clock types, two sources)

Outputs
    data/clock-upstream-2hop/dataset_baseline/CLOCK_COMPARISON.md
    data/clock-upstream-2hop/dataset_baseline/tables/11_clock_percentiles.csv
    data/clock-upstream-2hop/dataset_baseline/tables/12_clock_comparison_summary.csv
    data/clock-upstream-2hop/dataset_baseline/tables/13_type_bins_<safe>.csv
    data/clock-upstream-2hop/dataset_baseline/figures/
        type_composition_ranked_<safe>.{png,svg}
        clock_vs_baseline_composition.{png,svg}
        clock_percentile_rank.{png,svg}
    records/<date>_type_mapper-dataset-2hop-clock-compare/
        record.md, run_manifest.json, provenance.json

Method
    * The non-clock baseline is the `222` >=5-neuron set. It is sorted by
      all3+mod (1 - E->E) and split into **32 equal-count bins**, matching
      the 32 clock rows. A bin's composition is the equal-type mean of
      its members' five E/I/O shares.
    * The clock rows are the realised `183` construction at His=I (the
      published clock types). The same-graph type-level values are in
      `07` and are carried in the percentile table as a sensitivity.
    * A clock type's percentile is its mean rank in the non-clock
      >=5-neuron distribution of the same metric, computed separately for
      all non-clock types and the central-only subset.
    * This is a display/comparison pass over the `222` tables; it does not
      rebuild the graph and it does not change the `222` analysis.

Rule
    Bins are a display device, not a biological grouping; the individual
    type values remain in `02_per_type_composition_<ds>.csv`. The clock
    panel is the realised `183` construction, not the same-graph type-level
    one; the difference is reported in `11`/`12`. BANC predicted NT stays
    caveated and is not part of a FAFB+MCNS headline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import drocat_backend as be  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

OUT = ROOT / "data" / "clock-upstream-2hop" / "dataset_baseline"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
ORDER = ["FAFB", "MCNS", "BANC"]
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
N_BINS = 32
MIN_NEURONS = 5
SEGMENTS = [
    ("IE", "#1F4E79", "I→E"),
    ("II", "#6BAED6", "I→I"),
    ("EI", "#2CA02C", "E→I"),
    ("O", "#7B3294", "O (modulatory)"),
    ("EE", "#D95F02", "E→E"),
]
SEG_KEYS = [s[0] for s in SEGMENTS]
SEGMENTS6 = [
    ("IE", "#1F4E79", "I→E"),
    ("II", "#6BAED6", "I→I"),
    ("EI", "#2CA02C", "E→I"),
    ("O", "#7B3294", "O (modulatory)"),
    ("EEVIS", "#FDB863", "E→E visual"),
    ("EEOTH", "#D95F02", "E→E other"),
]
SEG_LABEL = {k: l for k, _, l in SEGMENTS}
SEG_COLOR = {k: c for k, c, _ in SEGMENTS}
DATASET_COLOR = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4",
                 "BANC": "#2CA02C"}
METRICS = [f"{k}_eio" for k in SEG_KEYS] + [
    "direct_eio", "all3_eio", "all3mod_eio"]
METRIC_LABEL = {
    **{f"{k}_eio": SEG_LABEL[k] for k in SEG_KEYS},
    "direct_eio": "direct (I→E+I→I)",
    "all3_eio": "all-three",
    "all3mod_eio": "all3+mod",
}
BEGIN = "<!-- clock-compare:begin -->"
END = "<!-- clock-compare:end -->"


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[223] FAIL: {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pct(v, digits=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    return f"{100 * float(v):.{digits}f}%"


def _mpl():
    plt.rcParams.update({
        "font.family": "Arial",
        "font.size": 8.5,
        "axes.titlesize": 10,
        "axes.labelsize": 8.2,
        "xtick.labelsize": 7.2,
        "ytick.labelsize": 7.2,
        "legend.fontsize": 7.4,
        "axes.linewidth": 0.7,
        "axes.edgecolor": "#333333",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def _despine(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _row_edges(ax, n=None, height=1.0, color="#4D4D4D", lw=0.35,
               positions=None):
    ys = np.arange(n) if positions is None else np.asarray(positions)
    for y in ys:
        ax.add_patch(Rectangle((0, y - height / 2), 1, height, fill=False,
                               edgecolor=color, linewidth=lw, zorder=6))


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=300, bbox_inches="tight",
                transparent=False)
    fig.savefig(FIGURES / f"{name}.svg", bbox_inches="tight",
                transparent=False)
    plt.close(fig)


def _group_svg(path: Path):
    """Wrap the SVG's objects into PPT-selectable groups.

    The bars are merged in place into one `bars` group so the z-order against
    the row edges and the axes background is unchanged; the labels and the
    on-bar values move to figure-level groups.
    """
    from lxml import etree
    svg = "http://www.w3.org/2000/svg"
    tree = etree.parse(str(path), etree.XMLParser(remove_blank_text=False))
    figure = next((g for g in tree.getroot().iter(f"{{{svg}}}g")
                   if g.get("id") == "figure_1"), None)
    if figure is None:
        fail("SVG has no figure_1 group")
    bars = [g for g in figure.iter(f"{{{svg}}}g") if g.get("id") == "bar"]
    if bars:
        parent = bars[0].getparent()
        merged = etree.Element(f"{{{svg}}}g")
        merged.set("id", "bars")
        parent.insert(list(parent).index(bars[0]), merged)
        for i, g in enumerate(bars, 1):
            parent.remove(g)
            g.set("id", f"bar-{i}")
            merged.append(g)
    category = {
        "y-tick-label": "y-labels",
        "y-axis-label": "y-labels",
        "x-tick-label": "x-labels",
        "x-axis-label": "x-labels",
        "on-bar-value": "on-bar-values",
    }
    buckets = {name: [] for name in ("y-labels", "x-labels",
                                     "on-bar-values")}
    for g in list(figure.iter(f"{{{svg}}}g")):
        gid = g.get("id")
        if gid not in category:
            continue
        g.getparent().remove(g)
        name = category[gid]
        buckets[name].append(g)
        g.set("id", f"{name[:-1]}-{len(buckets[name])}")
    other = etree.SubElement(figure, f"{{{svg}}}g")
    other.set("id", "other-objects")
    for child in list(figure):
        if child is other:
            continue
        figure.remove(child)
        other.append(child)
    for name, items in buckets.items():
        grp = etree.SubElement(figure, f"{{{svg}}}g")
        grp.set("id", name)
        for g in items:
            grp.append(g)
    tree.write(str(path), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)


def _stacked(ax, vals, height=1.0, positions=None, segments=SEGMENTS,
             gid=None):
    y = np.arange(len(vals)) if positions is None else np.asarray(positions)
    lefts = np.zeros_like(vals)
    lefts[:, 1:] = np.cumsum(vals, axis=1)[:, :-1]
    for k, (_key, color, label) in enumerate(segments):
        bars = ax.barh(y, vals[:, k], left=lefts[:, k],
                       color=color, height=height, label=label, zorder=2)
        if gid:
            for p in bars:
                p.set_gid(gid)
    return lefts


def load_tables():
    per = {}
    for lab in ORDER:
        path = TABLES / f"02_per_type_composition_{SAFE[lab]}.csv"
        if not path.is_file():
            fail(f"missing {path}")
        per[lab] = pd.read_csv(path, dtype={"target": str})
    clock_path = TABLES / "07_clock_overlay.csv"
    if not clock_path.is_file():
        fail(f"missing {clock_path}")
    clock = pd.read_csv(clock_path, dtype={"clock_type": str})
    return per, clock


def build_bins(per: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = per[(per.n_neurons >= MIN_NEURONS) & (per.L2_weight > 0)].copy()
    d = d.sort_values("all3mod_eio", ascending=False).reset_index(drop=True)
    d["bin"] = np.minimum(np.arange(len(d)) * N_BINS // len(d),
                          N_BINS - 1)
    rows = []
    for b, g in d.groupby("bin"):
        row = {"bin": int(b) + 1, "n_types": int(len(g)),
               "n_neurons_mean": float(g.n_neurons.mean()),
               "all3mod_min": float(g.all3mod_eio.min()),
               "all3mod_mean": float(g.all3mod_eio.mean()),
               "all3mod_max": float(g.all3mod_eio.max()),
               "l1_weight_sum": float(g.l1_weight.sum())}
        for k in SEG_KEYS:
            row[f"{k}_eio"] = float(g[f"{k}_eio"].mean())
        row["U_all"] = float(g.U_all.mean())
        rows.append(row)
    bins = pd.DataFrame(rows).sort_values("bin").reset_index(drop=True)
    return d, bins


def clock_rows(clock: pd.DataFrame, lab: str, source: str,
               scheme: str = "his_i") -> pd.DataFrame:
    c = clock[(clock.dataset == lab) & (clock.source == source)
              & (clock.scheme == scheme)
              & (clock.clock_type != "MEAN")].copy()
    if len(c) != 32:
        fail(f"{lab}/{source}/{scheme}: {len(c)} clock rows, expected 32")
    return c.sort_values("all3mod_eio", ascending=False).reset_index(drop=True)


def pct_rank(values, v):
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    if not len(a) or not np.isfinite(v):
        return np.nan
    return 100.0 * (float((a < v).sum()) + 0.5 * float((a == v).sum())) / len(a)


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def fig_ranked(lab: str, bins: pd.DataFrame):
    _mpl()
    d = bins.sort_values("bin").reset_index(drop=True)
    vals = d[[f"{k}_eio" for k in SEG_KEYS]].to_numpy(float)
    fig, ax = plt.subplots(figsize=(7.4, 7.8))
    lefts = _stacked(ax, vals, 1.0)
    for i in range(len(d)):
        narrowest = int(np.argmin(vals[i]))
        for k, (key, color, _label) in enumerate(SEGMENTS):
            v = vals[i, k]
            if k == narrowest or v <= 0.015:
                continue
            ax.text(lefts[i, k] + v / 2, i, f"{100*v:.0f}",
                    ha="center", va="center",
                    fontsize=6.2 if v >= 0.04 else 5.0,
                    color=("white" if color in ("#1F4E79", "#7B3294",
                                                "#2CA02C") else "#222222"))
    labels = [f"{int(r.bin):02d}/32  n={int(r.n_types)}  "
              f"{r.all3mod_mean:.2f}"
              for r in d.itertuples()]
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels(labels, fontsize=5.8)
    ax.set_ylim(len(d) - 0.5, -0.5)
    ax.set_xlim(0, 1)
    ax.set_xlabel("five-segment E/I/O share", fontsize=8.2)
    ax.set_ylabel("non-clock type bins (1 = highest all3+mod)", fontsize=7.6)
    ax.set_title(
        f"{lab} non-clock types at 1% — {N_BINS} equal-count bins "
        f"(≥{MIN_NEURONS} neurons)\n"
        "bins sorted by all3+mod; each row labels its four widest blocks",
        fontsize=10.0)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    ax.legend(handles=handles, loc="upper center", ncol=5, frameon=False,
              fontsize=7.2, bbox_to_anchor=(0.5, -0.09))
    ax.grid(False)
    _row_edges(ax, len(d), 1.0)
    _despine(ax)
    fig.tight_layout()
    _save(fig, f"type_composition_ranked_{SAFE[lab]}")


def fig_comparison(bins_by: dict, clock_by: dict):
    _mpl()
    fig, axes = plt.subplots(
        2, 3, figsize=(11.8, 11.6), sharex="col",
        gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12,
                     "wspace": 0.42})
    for j, lab in enumerate(ORDER):
        bins = bins_by[lab].sort_values("bin").reset_index(drop=True)
        vals = bins[[f"{k}_eio" for k in SEG_KEYS]].to_numpy(float)
        ax = axes[0, j]
        _stacked(ax, vals, 1.0)
        ax.set_yticks(range(len(bins)))
        ax.set_yticklabels(
            [f"{int(r.bin):02d}/32 n={int(r.n_types)}"
             for r in bins.itertuples()], fontsize=5.0)
        ax.set_ylim(len(bins) - 0.5, -0.5)
        ax.set_xlim(0, 1)
        ax.set_title(lab, fontsize=9.6)
        ax.tick_params(axis="x", labelbottom=False)
        ax.grid(False)
        _row_edges(ax, len(bins), 1.0)
        _despine(ax)

        c = clock_by[lab].sort_values("all3mod_eio",
                                      ascending=False).reset_index(drop=True)
        vals_c = c[[f"{k}_eio" for k in SEG_KEYS]].to_numpy(float)
        ax = axes[1, j]
        _stacked(ax, vals_c, 1.0)
        ax.set_yticks(range(len(c)))
        ax.set_yticklabels(c.clock_type.tolist(), fontsize=4.9)
        ax.set_ylim(len(c) - 0.5, -0.5)
        ax.set_xlim(0, 1)
        ax.set_xlabel("five-segment E/I/O share", fontsize=7.6)
        ax.grid(False)
        _row_edges(ax, len(c), 1.0)
        _despine(ax)
    fig.text(0.012, 0.735, "non-clock\nbins", rotation=90,
             ha="center", va="center", fontsize=8.2)
    fig.text(0.012, 0.270, "clock\ntypes", rotation=90,
             ha="center", va="center", fontsize=8.2)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False,
               fontsize=8.0, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle(
        "Non-clock types in 32 equal-count bins vs the 32 clock types "
        "(realized 183, His=I)\n"
        "bins and clock rows each sorted by all3+mod; the baseline bins "
        "are the type-level non-clock graph",
        fontsize=10.2, y=0.985)
    fig.subplots_adjust(left=0.13, right=0.995, top=0.93, bottom=0.07)
    _save(fig, "clock_vs_baseline_composition")


def fig_clock_bars_with_dataset_rows(bars: pd.DataFrame):
    _mpl()
    d = bars.reset_index(drop=True)
    n_ind = int((d.row_type == "clock_type").sum())
    n_avg = int((d.row_type == "clock_average").sum())
    n_base = int((d.row_type == "dataset_baseline").sum())
    gap = 0.5
    y_ind = np.arange(n_ind, dtype=float)
    y_avg = (n_ind - 1) + (1.0 + gap) + np.arange(n_avg, dtype=float)
    y_base = y_avg[-1] + (1.0 + gap) + np.arange(n_base, dtype=float)
    y = np.concatenate([y_ind, y_avg, y_base])
    cols = ["IE_eio", "II_eio", "EI_eio", "O_eio",
            "EE_visual_eio", "EE_other_eio"]
    vals = d[cols].to_numpy(float)
    fig, ax = plt.subplots(figsize=(9.6, 9.4))
    lefts = _stacked(ax, vals, 1.0, positions=y, segments=SEGMENTS6,
                     gid="bar")
    for i in range(len(d)):
        narrowest = int(np.argmin(vals[i]))
        for k, (key, color, _label) in enumerate(SEGMENTS6):
            v = vals[i, k]
            if k == narrowest or v <= 0.015:
                continue
            t = ax.text(lefts[i, k] + v / 2, y[i], f"{100*v:.0f}",
                        ha="center", va="center",
                        fontsize=5.8 if v >= 0.04 else 4.8,
                        color=("white" if color in ("#1F4E79", "#7B3294",
                                                    "#2CA02C")
                               else "#222222"))
            t.set_gid("on-bar-value")
    ax.set_yticks(y)
    ax.set_yticklabels(d.label.tolist(), fontsize=6.0)
    labels = ax.get_yticklabels()
    for t in labels:
        t.set_gid("y-tick-label")
    for t in labels[-(n_avg + n_base):]:
        t.set_fontweight("bold")
        t.set_fontsize(6.4)
    ax.set_ylim(y[-1] + 0.5, -0.5)
    ax.set_xlim(0, 1)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels([f"{v:.0%}" for v in
                        (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)])
    ax.set_xlabel("six-segment E/I/O share", fontsize=8.2)
    ax.set_ylabel("clock type (F/M mean) / per-volume mean / dataset",
                  fontsize=7.4)
    ax.xaxis.label.set_gid("x-axis-label")
    ax.yaxis.label.set_gid("y-axis-label")
    ax.set_title(
        "FAFB+MCNS mean of the 32 clock types (realized 183, His=I)\n"
        "with the FAFB/MCNS clock-type means and all-type dataset rows",
        fontsize=10.2)
    ax.title.set_gid("title")
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS6]
    ax.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
              fontsize=7.0, bbox_to_anchor=(0.5, -0.065)).set_gid("legend")
    for t in ax.get_xticklabels():
        t.set_gid("x-tick-label")
    ax.grid(False)
    _row_edges(ax, height=1.0, positions=y)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "clock_bars_fm_with_dataset_baseline")
    _group_svg(FIGURES / "clock_bars_fm_with_dataset_baseline.svg")


def fig_percentile(pct: pd.DataFrame, order: list[str]):
    _mpl()
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 7.6), sharey=True)
    markers = {"FAFB": "o", "MCNS": "s", "BANC": "^"}
    for ax, metric in zip(axes, ["direct_eio", "all3mod_eio"]):
        sub = pct[(pct.source == "realized_183")
                  & (pct.metric == metric)]
        for i, ct in enumerate(order):
            for lab in ORDER:
                row = sub[(sub.clock_type == ct) & (sub.dataset == lab)]
                if not len(row):
                    continue
                ax.scatter(float(row.percentile_all.iloc[0]), i,
                           s=18, marker=markers[lab],
                           color=DATASET_COLOR[lab], alpha=0.85,
                           linewidths=0)
        for x in (50, 90, 95):
            ax.axvline(x, color="#999999", lw=0.7, ls="--", zorder=1)
        ax.set_xlim(0, 100)
        ax.set_ylim(len(order) - 0.5, -0.5)
        ax.set_xlabel("percentile among non-clock ≥5 types", fontsize=7.8)
        ax.set_title(METRIC_LABEL[metric], fontsize=9.4)
        ax.grid(False)
        _despine(ax)
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels(order, fontsize=5.3)
    axes[0].set_ylabel("clock type", fontsize=7.8)
    handles = [plt.Line2D([], [], marker=markers[lab], color=DATASET_COLOR[lab],
                          ls="", ms=5, label=lab) for lab in ORDER]
    axes[-1].legend(handles=handles, frameon=False, loc="lower right",
                    fontsize=7.0)
    fig.suptitle(
        "Where each clock type sits in the non-clock ≥5 distribution "
        "(realized 183, His=I)\n"
        "mean rank; dashed lines 50 / 90 / 95",
        fontsize=10.0, y=1.01)
    fig.tight_layout()
    _save(fig, "clock_percentile_rank")


# --------------------------------------------------------------------------- #
# Tables
# --------------------------------------------------------------------------- #
def build_tables(per, clock):
    bins_by, per_ge5 = {}, {}
    for lab in ORDER:
        d, bins = build_bins(per[lab])
        per_ge5[lab] = d
        bins_by[lab] = bins
        bins.to_csv(TABLES / f"13_type_bins_{SAFE[lab]}.csv", index=False)

    pct_rows, sum_rows = [], []
    for lab in ORDER:
        d = per_ge5[lab]
        all_arr = {m: d[m].to_numpy(float) for m in METRICS}
        cent = d[d.category == "central"]
        cent_arr = {m: cent[m].to_numpy(float) for m in METRICS}
        all_n = {m: int(np.isfinite(all_arr[m]).sum()) for m in METRICS}
        cent_n = {m: int(np.isfinite(cent_arr[m]).sum()) for m in METRICS}
        all_mean = {m: (float(np.nanmean(all_arr[m])) if all_n[m]
                        else np.nan) for m in METRICS}
        cent_mean = {m: (float(np.nanmean(cent_arr[m])) if cent_n[m]
                         else np.nan) for m in METRICS}
        for source in ("realized_183", "typelevel_nonclockgraph"):
            c = clock_rows(clock, lab, source, "his_i")
            for metric in METRICS:
                values = c[metric].to_numpy(float)
                p_all = [pct_rank(all_arr[metric], v) for v in values]
                p_cent = ([pct_rank(cent_arr[metric], v) for v in values]
                          if cent_n[metric] else [np.nan] * len(c))
                for i, r in enumerate(c.itertuples()):
                    pct_rows.append({
                        "dataset": lab, "source": source,
                        "scheme": "his_i", "clock_type": r.clock_type,
                        "metric": metric,
                        "clock_value": float(values[i]),
                        "percentile_all": float(p_all[i]),
                        "percentile_central": (float(p_cent[i])
                                               if pd.notna(p_cent[i])
                                               else np.nan),
                        "n_nonclock_all": all_n[metric],
                        "n_nonclock_central": cent_n[metric],
                        "nonclock_all_mean": all_mean[metric],
                        "nonclock_central_mean": cent_mean[metric],
                    })
                clock_mean = float(values.mean())
                sum_rows.append({
                    "dataset": lab, "source": source, "metric": metric,
                    "clock_mean": clock_mean,
                    "nonclock_all_mean": all_mean[metric],
                    "nonclock_central_mean": cent_mean[metric],
                    "pct_of_mean_all": pct_rank(all_arr[metric], clock_mean),
                    "pct_of_mean_central": (
                        pct_rank(cent_arr[metric], clock_mean)
                        if cent_n[metric] else np.nan),
                    "mean_pct_all": float(np.nanmean(p_all)),
                    "mean_pct_central": (float(np.nanmean(p_cent))
                                         if cent_n[metric] else np.nan),
                    "delta_all": clock_mean - all_mean[metric],
                    "delta_central": (clock_mean - cent_mean[metric]
                                      if cent_n[metric] else np.nan),
                    "n_clock_types": int(len(c)),
                    "n_nonclock_all": all_n[metric],
                    "n_nonclock_central": cent_n[metric],
                })
    pct = pd.DataFrame(pct_rows)
    summary = pd.DataFrame(sum_rows)
    pct.to_csv(TABLES / "11_clock_percentiles.csv", index=False)
    summary.to_csv(TABLES / "12_clock_comparison_summary.csv", index=False)
    return bins_by, per_ge5, pct, summary


def build_clock_bars_table(clock: pd.DataFrame) -> pd.DataFrame:
    ref_path = (ROOT / "data" / "clock-upstream-2hop"
                / "hypothesis_inhibition_wrap" / "thresholds" / "tables"
                / "07_per_clock_fafb_mcns_mean.csv")
    if not ref_path.is_file():
        fail(f"missing {ref_path}")
    ref = pd.read_csv(ref_path)
    ref = ref[ref.threshold == "adj1"].set_index("clock_type")
    vis_path = TABLES / "15_ee_visual_dataset_rows.csv"
    if not vis_path.is_file():
        fail("run analysis/224_dataset_ee_visual.py first (missing 15)")
    vis = pd.read_csv(vis_path).set_index("dataset")

    f = clock_rows(clock, "FAFB", "realized_183", "his_i").set_index(
        "clock_type")
    m = clock_rows(clock, "MCNS", "realized_183", "his_i").set_index(
        "clock_type")
    j = f.join(m, how="inner", lsuffix="_F", rsuffix="_M")
    if len(j) != 32:
        fail(f"F/M clock join has {len(j)} rows, expected 32")
    rows = []
    for ct, r in j.iterrows():
        row = {"dataset": "FAFB+MCNS", "row_type": "clock_type",
               "label": ct, "clock_type": ct, "n_types": np.nan,
               "source": "realized_183", "scheme": "his_i"}
        for k in SEG_KEYS:
            row[f"{k}_eio"] = float(
                (r[f"{k}_eio_F"] + r[f"{k}_eio_M"]) / 2)
        row["U_all"] = float((r.U_all_F + r.U_all_M) / 2)
        row["direct_eio"] = row["IE_eio"] + row["II_eio"]
        row["all3_eio"] = row["IE_eio"] + row["II_eio"] + row["EI_eio"]
        row["all3mod_eio"] = row["all3_eio"] + row["O_eio"]
        if ct in ref.index:
            va = float(ref.loc[ct, "L2_EtoE_visual_all_mean"])
            oa = float(ref.loc[ct, "L2_EtoE_other_all_mean"])
        else:
            va = oa = np.nan
        frac = (va / (va + oa)) if (va + oa) > 0 else 0.0
        row["EE_visual_eio"] = row["EE_eio"] * frac
        row["EE_other_eio"] = row["EE_eio"] - row["EE_visual_eio"]
        rows.append(row)
    for lab in ("FAFB", "MCNS"):
        p04 = (ROOT / "data" / "clock-upstream-2hop"
               / "hypothesis_inhibition_wrap" / "tables"
               / f"04_by_clock_type_{SAFE[lab]}.csv")
        if not p04.is_file():
            fail(f"missing {p04}")
        r04 = pd.read_csv(p04).set_index("clock_type")
        c = (clock_rows(clock, lab, "realized_183", "his_i")
             .set_index("clock_type"))
        frac = (r04["EtoE_visual_fraction"].reindex(c.index)
                .fillna(0.0).astype(float))
        ee = c["EE_eio"].astype(float)
        row = {"dataset": lab, "row_type": "clock_average",
               "label": f"{lab} clock-type mean (32)",
               "clock_type": "", "n_types": 32,
               "source": "realized_183, per-volume clock mean",
               "scheme": "his_i"}
        for k in SEG_KEYS:
            row[f"{k}_eio"] = float(c[f"{k}_eio"].mean())
        row["EE_visual_eio"] = float((ee * frac).mean())
        row["EE_other_eio"] = float((ee * (1.0 - frac)).mean())
        row["U_all"] = float(c.U_all.mean())
        row["direct_eio"] = row["IE_eio"] + row["II_eio"]
        row["all3_eio"] = row["IE_eio"] + row["II_eio"] + row["EI_eio"]
        row["all3mod_eio"] = row["all3_eio"] + row["O_eio"]
        rows.append(row)
    for lab in ("FAFB", "MCNS"):
        r = vis.loc[lab]
        row = {"dataset": lab, "row_type": "dataset_baseline",
               "label": (f"{lab} dataset "
                         f"(all non-clock types, n={int(r.n_types):,})"),
               "clock_type": "", "n_types": int(r.n_types),
               "source": ("non-clock all-type baseline + 224 E→E split"),
               "scheme": "his_i"}
        for k in SEG_KEYS:
            row[f"{k}_eio"] = float(r[f"{k}_eio"])
        row["EE_visual_eio"] = float(r.EE_visual_eio)
        row["EE_other_eio"] = float(r.EE_other_eio)
        row["U_all"] = float(r.U_all)
        row["direct_eio"] = float(r.direct_eio)
        row["all3_eio"] = float(r.all3_eio)
        row["all3mod_eio"] = float(r.all3mod_eio)
        rows.append(row)
    out = pd.DataFrame(rows)
    clock_part = (out[out.row_type == "clock_type"]
                  .sort_values("all3mod_eio", ascending=False))
    avg_part = out[out.row_type == "clock_average"]
    base_part = out[out.row_type == "dataset_baseline"]
    return pd.concat([clock_part, avg_part, base_part],
                     ignore_index=True)


def _top_bottom(pct: pd.DataFrame, lab: str, metric: str,
                n: int = 3):
    s = pct[(pct.dataset == lab) & (pct.source == "realized_183")
            & (pct.metric == metric)].copy()
    s = s.sort_values("percentile_all", ascending=False)
    top = [(r.clock_type, r.percentile_all) for r in s.head(n).itertuples()]
    bot = [(r.clock_type, r.percentile_all) for r in s.tail(n).itertuples()]
    return top, bot


def _fmt_pairs(pairs):
    return ", ".join(f"**{ct}** {p:.0f}" for ct, p in pairs)


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #
def _clock_section(summary: pd.DataFrame, pct_df: pd.DataFrame) -> str:
    def get(lab, metric, col):
        r = summary[(summary.dataset == lab)
                    & (summary.source == "realized_183")
                    & (summary.metric == metric)]
        return float(r.iloc[0][col]) if len(r) else np.nan

    def fp(v):
        return "—" if pd.isna(v) else f"{float(v):.1f}"

    def line(lab):
        top, bot = _top_bottom(pct_df, lab, "all3mod_eio", 3)
        c_all = get(lab, "all3mod_eio", "pct_of_mean_all")
        c_cent = get(lab, "all3mod_eio", "pct_of_mean_central")
        d_all = get(lab, "direct_eio", "pct_of_mean_all")
        d_cent = get(lab, "direct_eio", "pct_of_mean_central")
        cent_c = f"{c_cent:.1f}th" if pd.notna(c_cent) else "—"
        cent_d = f"{d_cent:.1f}th" if pd.notna(d_cent) else "—"
        return (f"- **{lab}:** clock mean all3+mod **{pct(get(lab, 'all3mod_eio', 'clock_mean'))}** "
                f"at the **{fp(c_all)}th** all-type percentile "
                f"(central {cent_c}); direct "
                f"**{pct(get(lab, 'direct_eio', 'clock_mean'))}** at "
                f"**{fp(d_all)}th** (central {cent_d}). "
                f"Top all3+mod percentiles: {_fmt_pairs(top)}; "
                f"bottom: {_fmt_pairs(bot)}.")
    return "\n".join(line(lab) for lab in ORDER)


def _comparison_md(summary: pd.DataFrame, pct_df: pd.DataFrame,
                   bars: pd.DataFrame) -> str:
    section = _clock_section(summary, pct_df)
    clock_part = bars[bars.row_type == "clock_type"]
    base = bars[bars.row_type == "dataset_baseline"]
    top = clock_part.iloc[0]
    bot = clock_part.iloc[-1]
    fa = base[base.dataset == "FAFB"].iloc[0]
    mc = base[base.dataset == "MCNS"].iloc[0]
    cv = float(clock_part.EE_visual_eio.mean())
    co = float(clock_part.EE_other_eio.mean())
    ca_f = bars[(bars.row_type == "clock_average")
                & (bars.dataset == "FAFB")].iloc[0]
    ca_m = bars[(bars.row_type == "clock_average")
                & (bars.dataset == "MCNS")].iloc[0]
    return f"""# Clock-style view and clock-vs-baseline comparison

**Question.** If the non-clock types of `222` are put into the clock
plates' per-row composition grammar, what does the baseline look like,
and where do the 32 clock types actually sit in it?

## Method

- **Baseline rows.** The `222` non-clock types with ≥{MIN_NEURONS}
  neurons are sorted by **all3+mod** (1 − E→E) and split into **{N_BINS}
  equal-count bins**, matching the 32 clock rows. A bin's composition is
  the equal-type mean of its members' five E/I/O shares. Bins are a
  display device, not a biological grouping; individual values are in
  `02_per_type_composition_<ds>.csv`.
- **Clock rows.** The realised `183` construction at His=I (the
  published clock types). The same-graph type-level clock values are in
  `07` and are carried in `11`/`12` as a sensitivity.
- **E→E visual/other.** The clock-bar figure splits E→E into visual and
  other. The 32 F/M clock rows use the existing `196` per-clock E→E
  visual fraction; the per-volume clock means use the `187` per-clock
  fraction; the dataset rows use the `224` source-category split
  (`15`). The 32-bin pages keep the five-segment E→E.
- **Percentile.** A clock type's percentile is its **mean rank** in the
  non-clock ≥{MIN_NEURONS} distribution of the same metric, computed
  separately for all non-clock types and the central-only subset.

## Key numbers

{section}

The clock is **upper-middle, not the top of the non-clock
distribution**: its all3+mod mean is at the ~58th–74th percentile of the
all-type/central baseline, and its direct shell is at the ~31st–68th
percentile, depending on volume. BANC's direct percentile is low because
its predicted-NT O share is high; BANC stays outside a FAFB+MCNS
verdict. The clock types are therefore not an extreme outlier on this
baseline — the shell is a widespread property of non-clock types too.

## Clock bars + dataset rows

`figures/clock_bars_fm_with_dataset_baseline.{{png,svg}}` uses the **32
clock types averaged over FAFB+MCNS** (realized `183`, His=I; the
original clock bars), then the **two per-volume clock-type means**
(FAFB, MCNS; 32 types each), then the two **all-type** dataset rows
(FAFB, MCNS; every non-clock canonical type, including <5-body types —
the 32-bin baseline above is the ≥{MIN_NEURONS} stability set). The
clock rows span all3+mod **{pct(top.all3mod_eio)}–{pct(bot.all3mod_eio)}**;
the FAFB/MCNS clock-type means are
**{pct(ca_f.all3mod_eio)}** / **{pct(ca_m.all3mod_eio)}** and the
all-type dataset rows **{pct(fa.all3mod_eio)}** /
**{pct(mc.all3mod_eio)}**. The E→E wedge is split into visual and
other: F/M clock mean **{pct(cv)} / {pct(co)}**, FAFB clock mean
**{pct(ca_f.EE_visual_eio)} / {pct(ca_f.EE_other_eio)}**, MCNS clock
mean **{pct(ca_m.EE_visual_eio)} / {pct(ca_m.EE_other_eio)}**, FAFB
dataset **{pct(fa.EE_visual_eio)} / {pct(fa.EE_other_eio)}**, MCNS
dataset **{pct(mc.EE_visual_eio)} / {pct(mc.EE_other_eio)}**. The clock
means and the dataset rows are separated by **half-row intervals**,
with no separator line; table
`tables/14_clock_bars_fm_dataset_rows.csv`.

## Figures

- `figures/type_composition_ranked_<ds>.{{png,svg}}` — 32-bin baseline in
  the clock per-row grammar, one figure per volume.
- `figures/clock_vs_baseline_composition.{{png,svg}}` — 2×3 grid: baseline
  bins (top) vs the 32 clock types (bottom), per volume.
- `figures/clock_percentile_rank.{{png,svg}}` — each clock type's
  percentile in the non-clock ≥{MIN_NEURONS} distribution, direct and
  all3+mod, coloured by volume.
- `figures/clock_bars_fm_with_dataset_baseline.{{png,svg}}` — the 32
  F/M-averaged clock bars, the FAFB/MCNS clock-type means and the
  FAFB/MCNS dataset-level rows, with E→E split into visual/other.

## Tables

- `tables/11_clock_percentiles.csv` — per clock type × volume × source ×
  metric: value, all-type and central percentiles, baseline means.
- `tables/12_clock_comparison_summary.csv` — per volume × source ×
  metric: clock mean, baseline means, percentile of the mean, mean
  per-type percentile, delta.
- `tables/13_type_bins_<ds>.csv` — the 32-bin definitions and mean
  compositions.
- `tables/14_clock_bars_fm_dataset_rows.csv` — 32 F/M-averaged clock
  rows, the FAFB/MCNS clock-type means and the FAFB/MCNS dataset-level
  rows, with the E→E visual/other split.
- `tables/15_ee_visual_dataset_rows.csv` — the `224` dataset E→E
  visual/other split used by `14`.
- `tables/16_ee_visual_by_type_<ds>.csv` — per-target E→E visual/other
  evidence (`224`).

## Caveats

- **Bins are a display device.** The equal-count bins are not cell
  classes; they are rank slices of the ≥{MIN_NEURONS} type set.
- **Construction difference.** The clock rows are the realised `183`
  construction (clock vias allowed); the non-clock bins are the
  type-level non-clock graph in `222`. The same-graph type-level clock
  rows are in `11`/`12`; the difference is small at the mean but should
  be read from the table, not assumed.
- **BANC predicted NT.** BANC's O share and its low direct percentile
  are predicted-NT-driven; its verified subset contradicts the DA call.
  BANC is not part of a FAFB+MCNS headline.
- **Anatomy, not physiology.** Synapse weight and transmitter identity
  are structural; a percentile is not a functional score.

**Provenance.** Script `analysis/223_dataset_baseline_clock_compare.py`;
inputs `02_per_type_composition_<ds>.csv` and `07_clock_overlay.csv`;
DROCAT `{be.provenance()['drocat_sha']}`, dirty={be.provenance()['drocat_dirty']}.
"""


def _update_main_readme(section_md: str):
    path = OUT / "README.md"
    if not path.is_file():
        fail(f"missing {path}")
    text = path.read_text(encoding="utf-8")
    block = f"{BEGIN}\n{section_md}\n{END}"
    if BEGIN in text and END in text:
        text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), block,
                      text, flags=re.S)
    else:
        text = text.replace("## Files", block + "\n\n## Files")
    path.write_text(text, encoding="utf-8")


def _main_section(summary: pd.DataFrame, pct: pd.DataFrame,
                  bars: pd.DataFrame) -> str:
    def get(lab, metric, col):
        r = summary[(summary.dataset == lab)
                    & (summary.source == "realized_183")
                    & (summary.metric == metric)]
        return float(r.iloc[0][col]) if len(r) else np.nan

    return f"""## Clock-style comparison

`CLOCK_COMPARISON.md` and the `type_composition_ranked_*` /
`clock_vs_baseline_composition` figures put the non-clock types into the
clock plates' per-row grammar: **{N_BINS} equal-count bins** of the
≥{MIN_NEURONS}-neuron types, sorted by all3+mod, next to the 32 clock
types (realised `183`, His=I). `clock_percentile_rank` and
`tables/11_clock_percentiles.csv` give each clock type's percentile in
the non-clock distribution.

The clock is **upper-middle, not the top of the non-clock
distribution**: its all3+mod mean is at the **{get('FAFB','all3mod_eio','pct_of_mean_all'):.1f} /
{get('MCNS','all3mod_eio','pct_of_mean_all'):.1f} /
{get('BANC','all3mod_eio','pct_of_mean_all'):.1f}th** all-type
percentile (FAFB / MCNS / BANC; central
{get('FAFB','all3mod_eio','pct_of_mean_central'):.1f} /
{get('MCNS','all3mod_eio','pct_of_mean_central'):.1f}th where a
category exists), and its direct shell is at
**{get('FAFB','direct_eio','pct_of_mean_all'):.1f} /
{get('MCNS','direct_eio','pct_of_mean_all'):.1f} /
{get('BANC','direct_eio','pct_of_mean_all'):.1f}th**. BANC's low direct
percentile is predicted-NT-driven and stays outside a FAFB+MCNS verdict.
The clock is not an extreme outlier on this baseline; the shell is a
widespread property of non-clock types too. The clock-bar form — 32
clock types averaged FAFB+MCNS, the FAFB/MCNS clock-type means and the
FAFB and MCNS all-type dataset rows, with E→E split into visual/other —
is `figures/clock_bars_fm_with_dataset_baseline.{{png,svg}}`; the
underlying rows are `tables/14_clock_bars_fm_dataset_rows.csv`.

Files: `CLOCK_COMPARISON.md`, `tables/11_clock_percentiles.csv`,
`tables/12_clock_comparison_summary.csv`,
`tables/13_type_bins_<ds>.csv`,
`tables/14_clock_bars_fm_dataset_rows.csv`,
`tables/15_ee_visual_dataset_rows.csv`,
`tables/16_ee_visual_by_type_<ds>.csv`,
`figures/type_composition_ranked_<ds>.{{png,svg}}`,
`figures/clock_vs_baseline_composition.{{png,svg}}`,
`figures/clock_percentile_rank.{{png,svg}}`,
`figures/clock_bars_fm_with_dataset_baseline.{{png,svg}}`."""


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    FIGURES.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log("[223] load 222 tables")
    per, clock = load_tables()
    bins_by, per_ge5, pct, summary = build_tables(per, clock)
    bars = build_clock_bars_table(clock)
    bars.to_csv(TABLES / "14_clock_bars_fm_dataset_rows.csv", index=False)
    log(f"[223] percentiles {len(pct):,} rows; summary {len(summary)} rows; "
        f"clock bars {len(bars)} rows")

    if not args.skip_figures:
        for lab in ORDER:
            fig_ranked(lab, bins_by[lab])
        clock_by = {lab: clock_rows(clock, lab, "realized_183", "his_i")
                    for lab in ORDER}
        fig_comparison(bins_by, clock_by)
        order = (pct[(pct.dataset == "FAFB")
                     & (pct.source == "realized_183")
                     & (pct.metric == "all3mod_eio")]
                 .sort_values("percentile_all", ascending=False)
                 .clock_type.tolist())
        fig_percentile(pct, order)
        fig_clock_bars_with_dataset_rows(bars)

    comparison = _comparison_md(summary, pct, bars)
    (OUT / "CLOCK_COMPARISON.md").write_text(comparison, encoding="utf-8")
    _update_main_readme(_main_section(summary, pct, bars))
    log(f"[223] CLOCK_COMPARISON.md ({len(comparison):,} bytes)")

    # Deliverable manifest: current folder index
    man_path = OUT / "manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    man["clock_comparison"] = {
        "script": "analysis/223_dataset_baseline_clock_compare.py",
        "bins": N_BINS,
        "clock_source": "realized_183, His=I",
        "percentile": "mean rank in the non-clock >=5 distribution",
        "clock_bars": "14_clock_bars_fm_dataset_rows.csv; 32 F/M clock "
                       "rows + FAFB/MCNS dataset rows",
        "ee_visual": "clock split from 196/07 per-clock means; dataset "
                     "split from 224/15 (source category visual vs other)",
    }
    files = [OUT / "README.md", OUT / "CLOCK_COMPARISON.md"]
    files += sorted(TABLES.glob("*.csv"))
    files += sorted(FIGURES.glob("*"))
    man["files"] = [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in files]
    man_path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")

    # Run record
    record = be.new_record("type_mapper-dataset-2hop-clock-compare")
    be.preserve_prior_manifest(record)
    be.write_provenance(record)
    prov = be.provenance()
    ref196 = (ROOT / "data" / "clock-upstream-2hop"
              / "hypothesis_inhibition_wrap" / "thresholds" / "tables"
              / "07_per_clock_fafb_mcns_mean.csv")
    ref04_f = (ROOT / "data" / "clock-upstream-2hop"
               / "hypothesis_inhibition_wrap" / "tables"
               / "04_by_clock_type_flywire_FAFB_v783.csv")
    ref04_m = (ROOT / "data" / "clock-upstream-2hop"
               / "hypothesis_inhibition_wrap" / "tables"
               / "04_by_clock_type_male-cns_v1_0.csv")
    inputs = [TABLES / "02_per_type_composition_flywire_FAFB_v783.csv",
              TABLES / "02_per_type_composition_male-cns_v1_0.csv",
              TABLES / "02_per_type_composition_banc_v888.csv",
              TABLES / "07_clock_overlay.csv",
              TABLES / "01_dataset_distribution.csv",
              TABLES / "15_ee_visual_dataset_rows.csv", ref196,
              ref04_f, ref04_m]
    outputs = [OUT / "CLOCK_COMPARISON.md", TABLES / "11_clock_percentiles.csv",
               TABLES / "12_clock_comparison_summary.csv",
               TABLES / "14_clock_bars_fm_dataset_rows.csv"]
    outputs += sorted(TABLES.glob("13_type_bins_*.csv"))
    outputs += sorted(FIGURES.glob("clock_vs_baseline_composition.*"))
    outputs += sorted(FIGURES.glob("clock_percentile_rank.*"))
    outputs += sorted(FIGURES.glob("clock_bars_fm_with_dataset_baseline.*"))
    outputs += sorted(FIGURES.glob("type_composition_ranked_*"))
    run_manifest = {
        "stamp": args.stamp,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "clock-style per-row view and clock-vs-baseline comparison",
        "parameters": {"bins": N_BINS, "min_neurons": MIN_NEURONS,
                       "clock_source": "realized_183, His=I",
                       "percentile": "mean rank"},
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size} for p in inputs],
        "outputs": [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in outputs],
        "provenance": prov,
        "summary_rows": len(summary),
        "percentile_rows": len(pct),
    }
    (record / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    rec = [
        f"# 223 — clock-style view and clock-vs-baseline comparison  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** If the non-clock types of `222` are put into the clock "
        "plates' per-row composition grammar, what does the baseline look "
        "like, and where do the 32 clock types actually sit in it?",
        "",
        "**Method.** The `222` >=5-neuron non-clock types are sorted by "
        "all3+mod and split into 32 equal-count bins; each bin's composition "
        "is the equal-type mean of its members. The clock rows are the "
        "realised `183` construction at His=I; each clock type's percentile "
        "is its mean rank in the all-type and central-only non-clock "
        "distributions. The 36-row clock bars (32 F/M clock rows, the "
        "FAFB/MCNS clock-type means and the FAFB/MCNS dataset rows) split "
        "E→E into visual/other: "
        "the clock split is the existing `196` per-clock mean; the dataset "
        "split is `224`/`15`. Outputs: `CLOCK_COMPARISON.md`, tables `11`-`14`, "
        "figures `type_composition_ranked_<ds>`, "
        "`clock_vs_baseline_composition`, `clock_percentile_rank`, "
        "`clock_bars_fm_with_dataset_baseline`.",
        "",
        "**Result.** The clock is upper-middle, not the top of the non-clock "
        "distribution: all3+mod mean at the FAFB/MCNS/BANC all-type "
        f"percentiles {summary[(summary.dataset=='FAFB') & (summary.source=='realized_183') & (summary.metric=='all3mod_eio')].pct_of_mean_all.iloc[0]:.1f} / "
        f"{summary[(summary.dataset=='MCNS') & (summary.source=='realized_183') & (summary.metric=='all3mod_eio')].pct_of_mean_all.iloc[0]:.1f} / "
        f"{summary[(summary.dataset=='BANC') & (summary.source=='realized_183') & (summary.metric=='all3mod_eio')].pct_of_mean_all.iloc[0]:.1f}; "
        "the central-only percentiles are in `12`. BANC's low direct "
        "percentile is predicted-NT-driven and stays outside a FAFB+MCNS "
        "verdict.",
        "",
        "**Caveats.** Bins are a display device, not cell classes; the clock "
        "panel is the realised `183` construction while the bins are the "
        "type-level non-clock graph (same-graph type-level values are in "
        "`11`/`12`); BANC predicted NT; anatomy, not physiology.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/223_dataset_baseline_clock_compare.py`; inputs "
        "`data/clock-upstream-2hop/dataset_baseline/tables/02_*`, `07`, "
        "`15`, and the `196` per-clock mean `07`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[223] record: {record}")
    log("[223] DONE")


if __name__ == "__main__":
    main()
