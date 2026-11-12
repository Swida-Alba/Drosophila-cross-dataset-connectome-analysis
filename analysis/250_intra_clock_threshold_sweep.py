#!/usr/bin/env python
"""250 — intra-clock threshold sweep (synapse 1–50): conservation + similarity curves.

Question
    How do the three volumes' intra-clock (clock→clock) networks align as the
    synapse-count threshold rises from 1 to 50? At each threshold, how many
    directed 32-type edges survive in FAFB / male-CNS / BANC, how does the union
    partition into unique / shared-by-two / conserved-in-three, and how similar
    are each pair of volumes (Jaccard overlap, Spearman rank similarity of the
    shared-edge weights, edge-count distance)?

How
    Reuses the Cross-dataset > Paths threshold-alignment backend
    (`comparison.threshold_alignment`: `EdgeDensityProber` + `jaccard` /
    `rank_similarity` / `edge_count_distance`) on each volume's LOWEST-floor
    type-edge extract. This is the backend's **frozen-cone** convention
    (`threshold_density.py`: "t > applied is a filter over the searched graph,
    NOT a re-pruned cone"): one floor-1 extract per volume, then `weight >= t`
    over the persisted per-type-pair weights for every t in 1..50. No backend
    re-run per threshold.
      * FAFB / male-CNS: the `161` staged floor-1 type-edge tables
        (`FMshared_noBANC_min1/backend_tables/01_baseline_network_*`, 729 / 679
        pairs, min weight 1).
      * BANC: its native >=3 extract (225 pairs, min weight 3) — the release is
        3-floored, so its curve is flat on t in [1, 3] and drops at t = 4.
    The three extracts share the canonical 32-label vocabulary (the `140`
    LabelMapper), so the edge sets are directly comparable (mapped Jaccard).
    Curves are drawn with the lab PPT-safe spec (editable Arial SVG, no
    top/right spines) and an interactive Plotly dashboard is emitted for
    exploration.

    CAVEAT (frozen cone vs the published >=3 lane): filtering the floor-1
    type-weight at t=3 is NOT the same as re-running the Network backend at a
    bodyId floor of 3. The published `FMshared_BANCsupported` >=3 set (264
    FAFB∧MCNS / 155 BANC-supported) re-prunes bodyId edges before aggregating;
    this sweep's t=3 column keeps any type pair whose floor-1 SUM clears 3
    (460 FAFB∧MCNS / 191 conserved). The sweep is the alignment backend's own
    threshold semantics, not a reproduction of the >=3 lane.

Inputs   `161` staged floor-1 type-edge tables (FAFB/MCNS) + the tracked >=3
         BANC table; the 32-type LabelMapper; `04.BRAIN_MESH_HEX` themes and
         `66.MIXER_SCALE` pair hues (imported, never retyped).
Outputs  `data/clock-network-32types/threshold_sweep_1_50/`:
         tables/01_edge_survival.csv, 02_conservation_census.csv,
         03_pairwise_similarity.csv; figures/fig{1..4}_*.{png,svg};
         threshold_sweep_dashboard.html; README.md; manifest.json.
         + records/<date>_intra-clock-threshold-sweep-<stamp>/.
Gates    label universe == TYPE32 on all three extracts; pair counts
         729/679/225; BANC min weight 3; the three conservation classes
         partition the union at every t.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402
from comparison.threshold_alignment import (  # noqa: E402
    EdgeDensityProber, jaccard, rank_similarity, edge_count_distance,
    ALIGNMENT_TOLERANCE)

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import plotly.colors as pcolors  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m66 = _load("m66", "66_clock_conservation_heatmap.py")

OUT = cs.DELIVERABLE / "threshold_sweep_1_50"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
STAGE = cs.DELIVERABLE / "FMshared_noBANC_min1" / "backend_tables"

DS = ["FAFB", "MCNS", "BANC"]
DS_FULL = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
           "BANC": "banc_v888"}
EXTRACT = {
    "FAFB": STAGE / "01_baseline_network_flywire_FAFB_v783_type_edges.csv",
    "MCNS": STAGE / "01_baseline_network_male-cns_v1_0_type_edges.csv",
    "BANC": STAGE / "01_baseline_network_banc_v888_type_edges.csv",
}
GRID = list(range(1, 51))
TICKS = [1] + list(range(5, GRID[-1] + 1, 5))
PAIRS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_KEY = {("FAFB", "MCNS"): "2 F+M", ("FAFB", "BANC"): "2 F+B",
            ("MCNS", "BANC"): "2 M+B"}
PAIR_LABEL = {("FAFB", "MCNS"): "FAFB–MCNS", ("FAFB", "BANC"): "FAFB–BANC",
              ("MCNS", "BANC"): "MCNS–BANC"}
SWARM_SPEC = ("/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/"
              "SWARM_BAR_PLOT_SPEC.md")

THEME = dict(m66.THEME_HEX)                      # dataset theme hues (imported)
PAIR_HUE = {p: m66.MIXER_SCALE[PAIR_KEY[p]] for p in PAIRS}  # colour-mixer hues
TRIO_HUE = m66.MIXER_SCALE["3 F+M+B"]


def log(*a):
    print(*a, flush=True)


def _ramp_hex(name, idx):
    """A stop of a named Plotly sequential ramp, as hex (imported, not retyped)."""
    stop = getattr(pcolors.sequential, name)[idx]
    if stop.startswith("#"):
        return stop
    nums = [int(x) for x in stop[4:-1].split(",")]
    return "#%02x%02x%02x" % tuple(nums)


# Conservation-class fills sampled from the guide's Greys / Greens / Oranges.
CLASS_FILL = {"unique_1": _ramp_hex("Greys", 4),
              "shared_2": _ramp_hex("Greens", 5),
              "conserved_3": _ramp_hex("Oranges", 4)}
CLASS_LABEL = {"unique_1": "unique (1 volume)",
               "shared_2": "shared (2 volumes)",
               "conserved_3": "conserved (3 volumes)"}


# --------------------------------------------------------------------------- #
# Compute
# --------------------------------------------------------------------------- #
def load_probers():
    probers, frames = {}, {}
    for ds in DS:
        df = pd.read_csv(EXTRACT[ds])
        labels = set(df["type_pre"]) | set(df["type_post"])
        if labels != set(cs.TYPE32):
            cs.fail(f"{ds}: label universe != TYPE32 ({len(labels)} labels)")
        frames[ds] = df
        probers[ds] = EdgeDensityProber(df)
    counts = {ds: probers[ds].total_pairs for ds in DS}
    if counts != {"FAFB": 729, "MCNS": 679, "BANC": 225}:
        cs.fail(f"unexpected extract pair counts {counts}")
    if float(frames["BANC"]["weight"].min()) != 3.0:
        cs.fail("BANC extract is not the native >=3 floor")
    log(f"[250] extracts OK: {counts} pairs; BANC min weight 3 (native floor)")
    return probers, frames


def sweep(probers):
    N = {ds: cs.EXPECTED_NEURONS[DS_FULL[ds]] for ds in DS}
    survival, census, similarity = [], [], []
    for t in GRID:
        sets = {ds: probers[ds].edge_set(t) for ds in DS}
        weights = {ds: probers[ds].edge_weights(t) for ds in DS}
        n = {ds: len(sets[ds]) for ds in DS}
        F, M, B = sets["FAFB"], sets["MCNS"], sets["BANC"]
        union = F | M | B
        c3 = F & M & B
        fm, fb, mb = F & M, F & B, M & B
        shared2 = (fm | fb | mb) - c3
        uniq1 = union - (fm | fb | mb)
        if len(uniq1) + len(shared2) + len(c3) != len(union):
            cs.fail(f"t={t}: conservation classes do not partition the union")
        survival.append({
            "threshold": t,
            **{f"n_{ds}": n[ds] for ds in DS},
            **{f"density_{ds}": n[ds] / N[ds] for ds in DS},
            "union": len(union),
        })
        census.append({
            "threshold": t, "union": len(union),
            "unique_1": len(uniq1), "shared_2": len(shared2),
            "conserved_3": len(c3),
            "shared_FM": len(fm), "shared_FB": len(fb), "shared_MB": len(mb),
            "frac_unique_1": len(uniq1) / len(union),
            "frac_shared_2": len(shared2) / len(union),
            "frac_conserved_3": len(c3) / len(union),
        })
        for a, b in PAIRS:
            j = jaccard(sets[a], sets[b])
            r = rank_similarity(weights[a], weights[b])
            similarity.append({
                "threshold": t, "pair": PAIR_LABEL[(a, b)],
                "dataset_a": a, "dataset_b": b,
                "n_a": n[a], "n_b": n[b],
                "shared_edges": len(sets[a] & sets[b]),
                "jaccard": j, "rank_similarity": r,
                "edge_count_distance": edge_count_distance(n[a], n[b]),
            })
    return (pd.DataFrame(survival), pd.DataFrame(census),
            pd.DataFrame(similarity), N)


def headline_stats(surv, cen, sim):
    fm = sim[sim.pair == "FAFB–MCNS"]
    bp = sim[sim.pair != "FAFB–MCNS"]
    out_hi = fm.loc[(fm.edge_count_distance > ALIGNMENT_TOLERANCE)
                    & (fm.threshold > 10), "threshold"]
    mg = surv.merge(cen, on="threshold")
    full = mg[mg.conserved_3 == mg.n_BANC]
    return {
        "fm": fm,
        "within": int((fm.edge_count_distance <= ALIGNMENT_TOLERANCE).sum()),
        "hi_out": int(out_hi.min()) if len(out_hi) else None,
        "banc_j": (bp.jaccard.min(), bp.jaccard.max()),
        "banc_d": (bp.edge_count_distance.min(),
                   bp.edge_count_distance.max()),
        "banc_full_t": int(full.threshold.min()) if len(full) else None,
    }


# --------------------------------------------------------------------------- #
# Plot style (lab PPT-safe spec; mirrors 223's rcParams / despine / save)
# --------------------------------------------------------------------------- #
def _mpl():
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": 8.5,
        "axes.titlesize": 10, "axes.labelsize": 8.2,
        "xtick.labelsize": 7.2, "ytick.labelsize": 7.2,
        "legend.fontsize": 7.4, "axes.linewidth": 0.7,
        "axes.edgecolor": "#333333",
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def _despine(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(False)
    ax.tick_params(width=0.7, length=3)


def _gid_labels(ax, title=None):
    for t in ax.get_xticklabels():
        t.set_gid("x-tick-label")
    for t in ax.get_yticklabels():
        t.set_gid("y-tick-label")
    ax.xaxis.label.set_gid("x-axis-label")
    ax.yaxis.label.set_gid("y-axis-label")
    if title is not None:
        ax.title.set_gid("title")


def _line(ax, x, y, color, label, gid, marker="o", ls="-", lw=1.6, ms=3.5):
    ln, = ax.plot(x, y, color=color, label=label, ls=ls, lw=lw,
                  marker=marker, ms=ms, mew=0.6, mec=color, mfc=color)
    ln.set_gid(gid)
    return ln


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    png, svg = FIGURES / f"{name}.png", FIGURES / f"{name}.svg"
    fig.savefig(png, dpi=300, bbox_inches="tight", transparent=False)
    fig.savefig(svg, bbox_inches="tight", transparent=False)
    plt.close(fig)
    _group_svg(svg)
    return png, svg


def _group_svg(path):
    """Bucket the SVG into PPT-selectable groups: data series, frame, labels.

    Mirrors `223._group_svg` for curves: tick/axis labels and titles move to
    figure-level groups, the per-series lines collect under `data-series`, and
    the remaining axes furniture (spines, ticks, backgrounds) wraps in `frame`.
    """
    from lxml import etree
    svg = "http://www.w3.org/2000/svg"
    tree = etree.parse(str(path), etree.XMLParser(remove_blank_text=False))
    figure = next((g for g in tree.getroot().iter(f"{{{svg}}}g")
                   if g.get("id") == "figure_1"), None)
    if figure is None:
        cs.fail(f"{path.name}: SVG has no figure_1 group")
    label_cat = {"x-tick-label": "x-labels", "y-tick-label": "y-labels",
                 "x-axis-label": "x-labels", "y-axis-label": "y-labels",
                 "title": "titles"}
    buckets = {n: [] for n in ("x-labels", "y-labels", "titles",
                               "legend", "data-series")}
    for el in list(figure.iter()):
        gid = el.get("id") if hasattr(el, "get") else None
        if not gid:
            continue
        if gid in label_cat:
            name = label_cat[gid]
        elif gid == "legend":
            name = "legend"
        elif gid.startswith("series-"):
            name = "data-series"
        else:
            continue
        parent = el.getparent()
        if parent is None:
            continue
        parent.remove(el)
        buckets[name].append(el)
    frame = etree.SubElement(figure, f"{{{svg}}}g")
    frame.set("id", "frame")
    for child in list(figure):
        if child is frame:
            continue
        figure.remove(child)
        frame.append(child)
    for name, items in buckets.items():
        if not items:
            continue
        grp = etree.SubElement(figure, f"{{{svg}}}g")
        grp.set("id", name)
        for el in items:
            grp.append(el)
    tree.write(str(path), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)


def _floor_mark(ax, ymax=None):
    ax.axvline(3, color="#999999", ls=":", lw=0.9, zorder=0)


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def fig1_density(surv, N):
    _mpl()
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.3))
    x = surv["threshold"].to_numpy()
    ax = axes[0]
    ax.axvspan(0.5, 3.5, color=THEME["BANC"], alpha=0.06, zorder=0)
    for ds in DS:
        _line(ax, x, surv[f"n_{ds}"], THEME[ds], ds, f"series-{ds}")
    _floor_mark(ax)
    ax.set_title("Intra-clock type edges surviving")
    ax.set_xlabel("synapse-count threshold t  (type-edge weight ≥ t)")
    ax.set_ylabel("directed 32-type edges  E(t)")
    ax.text(2.0, ax.get_ylim()[1] * 0.97, "BANC native ≥3 floor",
            ha="center", va="top", fontsize=6.6, color="#555555")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax); _gid_labels(ax, "title")

    ax = axes[1]
    for ds in DS:
        _line(ax, x, surv[f"density_{ds}"], THEME[ds],
              f"{ds} (N={N[ds]})", f"series-{ds}")
    _floor_mark(ax)
    ax.set_title("Per-node density  E(t) / N")
    ax.set_xlabel("synapse-count threshold t")
    ax.set_ylabel("edges per annotated neuron")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax); _gid_labels(ax, "title")

    for ax in axes:
        ax.set_xlim(0.5, 50.5)
        ax.set_xticks(TICKS)
    fig.suptitle("Aligning the three volumes' intra-clock networks across "
                 "synapse thresholds 1–50", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return _save(fig, "fig1_density_alignment")


def fig2_conservation(cen):
    _mpl()
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.3))
    x = cen["threshold"].to_numpy()
    keys = ["unique_1", "shared_2", "conserved_3"]
    for ax, frac in ((axes[0], False), (axes[1], True)):
        vals = np.stack([cen[k].to_numpy() for k in keys], axis=1)
        if frac:
            vals = vals / vals.sum(axis=1, keepdims=True) * 100.0
        cum = np.zeros(len(x))
        for k in keys:
            v = vals[:, keys.index(k)]
            top = cum + v
            fc = ax.fill_between(x, cum, top, color=CLASS_FILL[k],
                                 label=CLASS_LABEL[k], alpha=0.9, lw=0)
            fc.set_gid(f"series-{k}")
            cum = top
        _floor_mark(ax)
        ax.set_xlim(0.5, 50.5); ax.set_xticks(TICKS)
        ax.set_xlabel("synapse-count threshold t")
        _despine(ax)
    axes[0].set_title("Conservation composition (counts)")
    axes[0].set_ylabel("directed 32-type edges in the union")
    axes[0].legend(frameon=False, loc="upper right",
                   fontsize=6.8).set_gid("legend")
    _gid_labels(axes[0], "title")
    axes[1].set_title("Conservation composition (share of union)")
    axes[1].set_ylabel("share of union (%)")
    axes[1].set_ylim(0, 100)
    _gid_labels(axes[1], "title")
    fig.suptitle("The union partitions into unique / shared-by-2 / "
                 "conserved-in-3 as the threshold rises", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return _save(fig, "fig2_conservation_census")


def fig3_similarity(sim):
    _mpl()
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.2))
    metrics = [("jaccard", "Jaccard overlap  (shared / union)", (0, 1)),
               ("rank_similarity", "Spearman rank similarity (shared edges)",
                (0, 1)),
               ("edge_count_distance", "Edge-count distance  |nA-nB| / max",
                (0, 1))]
    for ax, (col, title, ylim) in zip(axes, metrics):
        for p in PAIRS:
            part = sim[sim["pair"] == PAIR_LABEL[p]].sort_values("threshold")
            _line(ax, part["threshold"], part[col], PAIR_HUE[p],
                  PAIR_LABEL[p], f"series-{col}-{PAIR_KEY[p]}")
        if col == "edge_count_distance":
            ax.axhline(ALIGNMENT_TOLERANCE, color="#999999", ls="--",
                       lw=0.9, zorder=0)
            ax.text(50.3, ALIGNMENT_TOLERANCE + 0.02,
                    f"alignment tolerance {ALIGNMENT_TOLERANCE:.2f}",
                    ha="right", va="bottom", fontsize=6.4, color="#555555")
        _floor_mark(ax)
        ax.set_title(title)
        ax.set_xlabel("synapse-count threshold t")
        ax.set_xlim(0.5, 50.5); ax.set_xticks(TICKS)
        ax.set_ylim(*ylim)
        _despine(ax); _gid_labels(ax, "title")
    axes[0].set_ylabel("similarity")
    axes[0].legend(frameon=False, loc="lower left",
                   fontsize=6.8).set_gid("legend")
    fig.suptitle("Two-dataset shared similarity across thresholds "
                 "(pair hues = the colour mixer)", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return _save(fig, "fig3_pairwise_similarity")


def fig4_shared(cen):
    _mpl()
    fig, ax = plt.subplots(figsize=(6.8, 4.5))
    x = cen["threshold"].to_numpy()
    series = [("shared_FM", PAIR_HUE[("FAFB", "MCNS")], "FAFB+MCNS"),
              ("shared_FB", PAIR_HUE[("FAFB", "BANC")], "FAFB+BANC"),
              ("shared_MB", PAIR_HUE[("MCNS", "BANC")], "MCNS+BANC"),
              ("conserved_3", TRIO_HUE, "FAFB+MCNS+BANC (conserved)")]
    for col, hue, label in series:
        _line(ax, x, cen[col], hue, label, f"series-{col}")
    _floor_mark(ax)
    ax.set_title("Shared-edge set sizes and the three-way conserved core")
    ax.set_xlabel("synapse-count threshold t  (type-edge weight ≥ t)")
    ax.set_ylabel("directed 32-type edges shared")
    ax.set_xlim(0.5, 50.5); ax.set_xticks(TICKS)
    ax.legend(frameon=False, loc="upper right", fontsize=7.0).set_gid("legend")
    _despine(ax); _gid_labels(ax, "title")
    fig.tight_layout()
    return _save(fig, "fig4_shared_edge_census")


# --------------------------------------------------------------------------- #
# Interactive dashboard
# --------------------------------------------------------------------------- #
def dashboard(surv, cen, sim, N):
    fig = make_subplots(
        rows=4, cols=2,
        subplot_titles=(
            "Intra-clock type edges E(t)", "Per-node density E(t)/N",
            "Conservation composition (counts)",
            "Conservation composition (share of union, %)",
            "Jaccard overlap", "Spearman rank similarity",
            "Edge-count distance", "Shared-edge set sizes"),
        vertical_spacing=0.07, horizontal_spacing=0.08)
    x = surv["threshold"].tolist()

    def add(row, col, trace):
        fig.add_trace(trace, row=row, col=col)

    for ds in DS:
        add(1, 1, go.Scatter(x=x, y=surv[f"n_{ds}"], name=ds,
                             legendgroup=ds, mode="lines+markers",
                             line=dict(color=THEME[ds], width=2),
                             marker=dict(size=5)))
        add(1, 2, go.Scatter(x=x, y=surv[f"density_{ds}"], name=ds,
                             legendgroup=ds, showlegend=False,
                             mode="lines+markers",
                             line=dict(color=THEME[ds], width=2),
                             marker=dict(size=5)))
    stack = ["unique_1", "shared_2", "conserved_3"]
    for k in stack:
        add(2, 1, go.Scatter(x=x, y=cen[k], name=CLASS_LABEL[k],
                             legendgroup=k, stackgroup="one",
                             mode="lines", line=dict(width=0.5,
                                                     color=CLASS_FILL[k]),
                             fillcolor=CLASS_FILL[k]))
    tot = cen[stack].sum(axis=1)
    for k in stack:
        add(2, 2, go.Scatter(x=x, y=(cen[k] / tot * 100), name=CLASS_LABEL[k],
                             legendgroup=k, showlegend=False,
                             stackgroup="pct", mode="lines",
                             line=dict(width=0.5, color=CLASS_FILL[k]),
                             fillcolor=CLASS_FILL[k]))
    for p in PAIRS:
        part = sim[sim["pair"] == PAIR_LABEL[p]].sort_values("threshold")
        hue = PAIR_HUE[p]
        for col, key in ((1, "jaccard"), (2, "rank_similarity")):
            add(3, col, go.Scatter(x=part["threshold"], y=part[key],
                                   name=PAIR_LABEL[p], legendgroup=PAIR_LABEL[p],
                                   showlegend=(col == 1),
                                   mode="lines+markers",
                                   line=dict(color=hue, width=2),
                                   marker=dict(size=5)))
        add(4, 1, go.Scatter(x=part["threshold"],
                             y=part["edge_count_distance"],
                             name=PAIR_LABEL[p], legendgroup=PAIR_LABEL[p],
                             showlegend=False, mode="lines+markers",
                             line=dict(color=hue, width=2),
                             marker=dict(size=5)))
    fig.add_hline(y=ALIGNMENT_TOLERANCE, line=dict(color="#999999",
                  dash="dash", width=1), row=4, col=1)
    shared_series = [("shared_FM", PAIR_HUE[("FAFB", "MCNS")], "FAFB+MCNS"),
                     ("shared_FB", PAIR_HUE[("FAFB", "BANC")], "FAFB+BANC"),
                     ("shared_MB", PAIR_HUE[("MCNS", "BANC")], "MCNS+BANC"),
                     ("conserved_3", TRIO_HUE, "conserved (3)")]
    for col, hue, label in shared_series:
        add(4, 2, go.Scatter(x=x, y=cen[col], name=label, legendgroup=label,
                             mode="lines+markers",
                             line=dict(color=hue, width=2),
                             marker=dict(size=5)))
    for r in range(1, 5):
        for c in range(1, 3):
            fig.update_xaxes(title_text="threshold t", dtick=5,
                             range=[0.5, 50.5], row=r, col=c)
    fig.update_yaxes(title_text="edges", row=1, col=1)
    fig.update_yaxes(title_text="edges / neuron", row=1, col=2)
    fig.update_yaxes(title_text="edges", row=2, col=1)
    fig.update_yaxes(title_text="% of union", range=[0, 100], row=2, col=2)
    fig.update_yaxes(title_text="Jaccard", range=[0, 1], row=3, col=1)
    fig.update_yaxes(title_text="Spearman rank", range=[0, 1], row=3, col=2)
    fig.update_yaxes(title_text="count distance", range=[0, 1], row=4, col=1)
    fig.update_yaxes(title_text="shared edges", row=4, col=2)
    fig.update_layout(
        height=1280, width=1280,
        title_text=("Intra-clock threshold sweep 1–50 — FAFB / male-CNS / BANC "
                    "(frozen floor-1 cone; type-edge weight ≥ t; BANC native ≥3)"),
        font=dict(family="Arial", size=11),
        legend=dict(tracegroupgap=4),
        hovermode="x unified")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "threshold_sweep_dashboard.html"
    fig.write_html(str(path), include_plotlyjs=True, full_html=True)
    return path


# --------------------------------------------------------------------------- #
# Docs
# --------------------------------------------------------------------------- #
def write_readme(surv, cen, sim, N, figs, dash, manifest, stats):
    c1 = cen.iloc[0]; c3 = cen[cen.threshold == 3].iloc[0]
    cmax = cen.iloc[-1]
    fm = stats["fm"]
    lines = [
        "# `data/clock-network-32types/threshold_sweep_1_50` — intra-clock "
        "conservation & similarity vs synapse threshold (1–50)",
        "",
        "A threshold sweep of the three volumes' **intra-clock** (clock→clock) "
        "directed 32-type networks. For every synapse-count threshold "
        "`t = 1…50` it aligns the three edge sets on the canonical 32-label "
        "vocabulary and measures (1) how many edges survive, (2) how the union "
        "partitions into unique / shared-by-two / conserved-in-three, and "
        "(3) each pair's similarity. Built for the Cross-dataset > Paths "
        "threshold-alignment backend (`comparison.threshold_alignment`).",
        "",
        "## Method — the frozen-cone threshold filter",
        "",
        "One **lowest-floor** type-edge extract per volume, then `weight >= t` "
        "over the persisted per-type-pair weights for every t (the backend's "
        "`EdgeDensityProber`; `threshold_density.py`'s \"a filter over the "
        "searched graph, NOT a re-pruned cone\"). No backend re-run per "
        "threshold.",
        "",
        "| volume | extract | pairs | floor | N (neurons) |",
        "|---|---|---:|---:|---:|",
        f"| FAFB | `161` staged floor-1 | 729 | 1 | {N['FAFB']} |",
        f"| male-CNS | `161` staged floor-1 | 679 | 1 | {N['MCNS']} |",
        f"| BANC | tracked native ≥3 | 225 | 3 | {N['BANC']} |",
        "",
        "BANC's release is itself 3-floored, so its curve is **flat on t ∈ "
        "[1, 3]** and drops at t = 4. The weight is the lane's type-edge "
        "**summed synapse count** (autapses included, as in the baseline "
        "tables: 30 FAFB / 30 MCNS / 17 BANC).",
        "",
        "> **Caveat — not the published ≥3 lane.** Filtering the floor-1 "
        "type-weight at t=3 keeps any pair whose floor-1 *sum* clears 3 "
        f"(FAFB∧MCNS {int(c3.shared_FM)}, conserved {int(c3.conserved_3)}). "
        "The published `FMshared_BANCsupported` ≥3 set (264 / 155) re-prunes "
        "bodyId edges at ≥3 *before* aggregating, so it is smaller. This sweep "
        "is the alignment backend's threshold semantics, not a reproduction "
        "of the ≥3 lane.",
        "",
        "## Metrics (all imported from the backend)",
        "",
        "- **E(t)** surviving directed type edges; **density** E(t)/N with the "
        "t-independent annotated-neuron denominator (the backend's primary "
        "alignment axis).",
        "- **Conservation census** — unique (1 volume) / shared (exactly 2) / "
        "conserved (all 3); the three partition the union. Pairwise shared "
        "sets FAFB∧MCNS, FAFB∧BANC, MCNS∧BANC.",
        "- **Jaccard** |A∩B|/|A∪B|; **Spearman rank similarity** of the "
        "shared-edge weights (blank below 3 shared edges); **edge-count "
        "distance** |nA−nB|/max (the backend's primary metric, tolerance "
        f"{ALIGNMENT_TOLERANCE:.2f}).",
        "",
        "## Headline numbers",
        "",
        "| t | FAFB | MCNS | BANC | union | unique | shared-2 | conserved-3 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t in (1, 3, 10, 20, 50):
        s = surv[surv.threshold == t].iloc[0]
        c = cen[cen.threshold == t].iloc[0]
        lines.append(
            f"| {t} | {int(s.n_FAFB)} | {int(s.n_MCNS)} | {int(s.n_BANC)} | "
            f"{int(c.union)} | {int(c.unique_1)} | {int(c.shared_2)} | "
            f"{int(c.conserved_3)} |")
    hi = (f", leaving tolerance again from t={stats['hi_out']} as MCNS "
          "retains more edges than FAFB") if stats["hi_out"] else ""
    banc_full = (f" From t={stats['banc_full_t']} every surviving BANC edge "
                 "is conserved in all three volumes — BANC's high-threshold "
                 "survivors are a subset of the FAFB+MCNS core."
                 if stats["banc_full_t"] else "")
    lines += [
        "",
        f"FAFB–MCNS is the concordant pair: Jaccard "
        f"{fm.jaccard.min():.2f}–{fm.jaccard.max():.2f}, Spearman "
        f"{fm.rank_similarity.min():.2f}–{fm.rank_similarity.max():.2f}, "
        f"edge-count distance ≤ {fm.edge_count_distance.max():.2f} (within "
        f"the {ALIGNMENT_TOLERANCE:.2f} tolerance at {stats['within']}/"
        f"{len(fm)} thresholds{hi}). The BANC pairs "
        f"are divergent: Jaccard ≈ {stats['banc_j'][0]:.2f}–"
        f"{stats['banc_j'][1]:.2f} and count distance ≈ "
        f"{stats['banc_d'][0]:.2f}–{stats['banc_d'][1]:.2f}. "
        "The conserved-in-3 core shrinks from "
        f"{int(c1.conserved_3)} (t=1) to {int(cmax.conserved_3)} (t=50); the "
        f"unique share rises from {c1.frac_unique_1:.0%} to "
        f"{cmax.frac_unique_1:.0%} — high-threshold survivors are increasingly "
        f"volume-specific.{banc_full}",
        "",
        "## Figures (PPT-safe PNG + editable Arial SVG)",
        "",
        "| file | panels |",
        "|---|---|",
        "| `figures/fig1_density_alignment` | E(t) counts; per-node density "
        "E(t)/N (BANC native-floor band, t=3 article-floor mark) |",
        "| `figures/fig2_conservation_census` | stacked composition (counts); "
        "stacked share of union (%) — Greys/Greens/Oranges class fills |",
        "| `figures/fig3_pairwise_similarity` | Jaccard; Spearman rank; "
        "edge-count distance (tolerance line) — colour-mixer pair hues |",
        "| `figures/fig4_shared_edge_census` | FAFB∧MCNS / FAFB∧BANC / "
        "MCNS∧BANC / conserved-3 shared-set sizes |",
        "",
        "SVG objects are grouped for PowerPoint (`data-series`, `frame`, "
        "`x-labels`, `y-labels`, `titles`, `legend`); text stays editable "
        "(`svg.fonttype='none'`, Arial), no top/right spines, no grid. Style "
        f"follows `{SWARM_SPEC}`.",
        "",
        "## Interactive dashboard",
        "",
        "`threshold_sweep_dashboard.html` — self-contained Plotly page (inline "
        "plotly.js), eight hoverable panels covering every metric. Open "
        "directly in a browser.",
        "",
        "## Tables",
        "",
        "- `tables/01_edge_survival.csv` — per-t counts, per-node densities, "
        "union.",
        "- `tables/02_conservation_census.csv` — per-t unique/shared-2/"
        "conserved-3, pairwise shared sets, union fractions.",
        "- `tables/03_pairwise_similarity.csv` — per-t per-pair shared count, "
        f"Jaccard, Spearman, edge-count distance (long format, {len(sim)} "
        "rows).",
        "",
        "## Colour sources (imported, never retyped)",
        "",
        f"- Dataset themes `66.THEME_HEX` (= `04.BRAIN_MESH_HEX`): FAFB "
        f"`{THEME['FAFB']}`, MCNS `{THEME['MCNS']}`, BANC `{THEME['BANC']}`.",
        f"- Pair hues `66.MIXER_SCALE` (linear-RGB light mix): FAFB–MCNS "
        f"`{PAIR_HUE[('FAFB','MCNS')]}`, FAFB–BANC "
        f"`{PAIR_HUE[('FAFB','BANC')]}`, MCNS–BANC "
        f"`{PAIR_HUE[('MCNS','BANC')]}`; trio `{TRIO_HUE}`.",
        "- Conservation fills sampled from Plotly Greys/Greens/Oranges "
        f"(unique `{CLASS_FILL['unique_1']}`, shared `{CLASS_FILL['shared_2']}`, "
        f"conserved `{CLASS_FILL['conserved_3']}`).",
        "",
        "## Reproduce",
        "",
        "```bash",
        "/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python "
        "analysis/250_intra_clock_threshold_sweep.py --stamp v1",
        "```",
        "",
        "Deterministic; no backend re-run (probes the staged extracts). "
        "`manifest.json` carries the inputs, gates, denominators and counts.",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log(f"[250] intra-clock threshold sweep; grid={GRID[0]}..{GRID[-1]}; "
        f"stamp={args.stamp}; frozen floor-1 cone (BANC native >=3)")
    probers, frames = load_probers()
    surv, cen, sim, N = sweep(probers)
    stats = headline_stats(surv, cen, sim)
    TABLES.mkdir(parents=True, exist_ok=True)
    surv.to_csv(TABLES / "01_edge_survival.csv", index=False)
    cen.to_csv(TABLES / "02_conservation_census.csv", index=False)
    sim.to_csv(TABLES / "03_pairwise_similarity.csv", index=False)
    log(f"[250] tables written: {len(surv)} survival, {len(cen)} census, "
        f"{len(sim)} similarity rows")

    figs = [fig1_density(surv, N), fig2_conservation(cen),
            fig3_similarity(sim), fig4_shared(cen)]
    for png, svg in figs:
        log(f"[250] figure {png.name} + {svg.name}")
    dash = dashboard(surv, cen, sim, N)
    log(f"[250] dashboard {dash.name}")

    manifest = {
        "script": "analysis/250_intra_clock_threshold_sweep.py",
        "operation": "250 — intra-clock threshold sweep 1-50: conservation "
                     "census + pairwise similarity curves (frozen-cone "
                     "threshold-alignment backend)",
        "stamp": args.stamp,
        "threshold_grid": GRID,
        "weight_basis": "synapse (type-edge summed weight; weight >= t)",
        "cone": "frozen lowest-floor extract per volume; t filters the "
                "persisted type-pair weights (threshold_density.py), NOT a "
                "re-pruned bodyId floor",
        "banc_floor_note": "BANC release is 3-floored; flat on t in [1,3], "
                           "drops at t=4",
        "caveat": "t=3 here (FM-shared %d / conserved %d) != published >=3 "
                  "lane (264 / 155), which re-prunes bodyId edges"
                  % (int(cen[cen.threshold == 3].shared_FM.iloc[0]),
                     int(cen[cen.threshold == 3].conserved_3.iloc[0])),
        "backend": "comparison.threshold_alignment (EdgeDensityProber, "
                   "jaccard, rank_similarity, edge_count_distance); "
                   "ALIGNMENT_TOLERANCE=%s" % ALIGNMENT_TOLERANCE,
        "label_map": {"path": str(cs.LABEL_MAP),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "labels": len(cs.TYPE32)},
        "inputs": {ds: {"path": str(EXTRACT[ds]),
                        "sha256": cs.sha256(EXTRACT[ds]),
                        "pairs": int(probers[ds].total_pairs),
                        "min_weight": float(frames[ds]["weight"].min()),
                        "autapses": int((frames[ds]["type_pre"]
                                         == frames[ds]["type_post"]).sum())}
                   for ds in DS},
        "neuron_denominators": N,
        "colors": {"themes": THEME, "pair_hues": {PAIR_LABEL[p]: PAIR_HUE[p]
                                                  for p in PAIRS},
                   "trio": TRIO_HUE, "class_fills": CLASS_FILL,
                   "source": "66.THEME_HEX / 66.MIXER_SCALE / Plotly "
                             "Greys-Greens-Oranges (imported)"},
        "figure_spec": SWARM_SPEC,
        "counts": {
            "t1": {"survival": surv.iloc[0].to_dict(),
                   "census": cen.iloc[0].to_dict()},
            "t3": {"survival": surv[surv.threshold == 3].iloc[0].to_dict(),
                   "census": cen[cen.threshold == 3].iloc[0].to_dict()},
            "t50": {"survival": surv.iloc[-1].to_dict(),
                    "census": cen.iloc[-1].to_dict()},
        },
        "figures": [str(p.relative_to(OUT)) for png, svg in figs
                    for p in (png, svg)],
        "dashboard": str(dash.relative_to(OUT)),
        "tables": ["tables/01_edge_survival.csv",
                   "tables/02_conservation_census.csv",
                   "tables/03_pairwise_similarity.csv"],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                       encoding="utf-8")
    write_readme(surv, cen, sim, N, figs, dash, manifest, stats)

    fm = stats["fm"]
    hi = (f", leaving tolerance again from t={stats['hi_out']}"
          if stats["hi_out"] else "")
    banc_full = (f" From t={stats['banc_full_t']} every surviving BANC edge "
                 "is conserved in all three volumes."
                 if stats["banc_full_t"] else "")
    record_md = [
        "# 250 — intra-clock threshold sweep (synapse 1–50)",
        "",
        f"**Date.** {datetime.now():%Y-%m-%d}  **Stamp.** {args.stamp}",
        "",
        "**Question.** How do FAFB / male-CNS / BANC intra-clock networks "
        "align as the synapse-count threshold rises 1→50 — edge survival, "
        "conservation census, pairwise similarity?",
        "",
        "**Script.** `analysis/250_intra_clock_threshold_sweep.py`.",
        "",
        "**Datasets.** flywire_FAFB_v783 (242), male-cns:v1.0 (245), "
        "banc_v888 (197); canonical 32-type LabelMapper.",
        "",
        "**Method.** The Cross-dataset > Paths threshold-alignment backend "
        "(`comparison.threshold_alignment`) on each volume's lowest-floor "
        "type-edge extract — FAFB/MCNS the `161` floor-1 tables (729/679 "
        "pairs), BANC its native ≥3 (225). Frozen-cone `weight >= t` filter "
        "for t=1..50; no per-threshold backend re-run. Metrics: E(t), "
        "E(t)/N, unique/shared-2/conserved-3 census, Jaccard, Spearman rank, "
        "edge-count distance (tolerance 0.10).",
        "",
        "**Key results.** FAFB/MCNS concordant (Jaccard "
        f"{fm.jaccard.min():.2f}–{fm.jaccard.max():.2f}, Spearman "
        f"{fm.rank_similarity.min():.2f}–{fm.rank_similarity.max():.2f}, "
        f"count distance ≤{fm.edge_count_distance.max():.2f}, within "
        f"tolerance at {stats['within']}/{len(fm)} thresholds{hi}); BANC "
        f"divergent (Jaccard {stats['banc_j'][0]:.2f}–"
        f"{stats['banc_j'][1]:.2f}, count distance "
        f"{stats['banc_d'][0]:.2f}–{stats['banc_d'][1]:.2f}), flat on "
        "t∈[1,3] then a cliff at t=4. Conserved-3 core "
        f"{int(cen.iloc[0].conserved_3)} (t=1) → "
        f"{int(cen.iloc[-1].conserved_3)} (t=50); unique share "
        f"{cen.iloc[0].frac_unique_1:.0%} → "
        f"{cen.iloc[-1].frac_unique_1:.0%}.{banc_full}",
        "",
        "**Caveat.** Frozen-cone t=3 (FM-shared 460 / conserved 191) is NOT "
        "the published ≥3 lane (264 / 155), which re-prunes bodyId edges. "
        "This is the alignment backend's threshold semantics.",
        "",
        "**Outputs.** `data/clock-network-32types/threshold_sweep_1_50/` "
        "(3 tables, 4 PPT-safe figures PNG+SVG, interactive Plotly dashboard, "
        "README, manifest).",
        "",
        "**History.** First generation swept t=1–20 (commit `18fbd20`); "
        "extended to 1–50 the same day on the user's request — the folder "
        "was renamed `threshold_sweep_1_20` → `threshold_sweep_1_50` and the "
        "prior run manifest preserved as a sidecar. The t≤20 rows are "
        "unchanged (same frozen extracts, deterministic filter).",
        "",
        "**Decisions.** Reuse the backend prober/metrics (no reimplementation); "
        "import all colours (66 themes/mixer, Plotly class ramps); keep "
        "autapses as in the baseline extracts; white-background PPT-safe SVG "
        "with grouped objects per the lab spec.",
        "",
        "**Next.** Optional: a bodyId-floor re-run sweep to contrast the "
        "frozen-cone curves with the re-pruned lane; per-type conservation "
        "heatmaps at selected thresholds.",
    ]
    record = cs.write_record(f"intra-clock-threshold-sweep-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[250] record {record}")
    log(f"[250] done → {OUT}")


if __name__ == "__main__":
    main()