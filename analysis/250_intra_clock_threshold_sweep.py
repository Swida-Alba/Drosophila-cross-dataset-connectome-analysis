#!/usr/bin/env python
"""250 — intra-clock threshold sweep: conservation + similarity curves.

Question
    How do the three volumes' intra-clock (clock→clock) networks align as the
    edge threshold rises — on TWO bases: (a) synapse count t = 1…50, and
    (b) the floor-conditioned connection ratio ("adj ratio") r = 0…10 % in
    0.1 % steps? At each threshold, how many directed 32-type edges survive
    in FAFB / male-CNS / BANC, how does the union partition into unique /
    shared-by-two / conserved-in-three, and how similar are each pair of
    volumes (Jaccard overlap, Spearman rank similarity of the shared-edge
    weights, edge-count distance)?

How
    Reuses the Cross-dataset > Paths threshold-alignment backend
    (`comparison.threshold_alignment`: `EdgeDensityProber` + `jaccard` /
    `rank_similarity` / `edge_count_distance`) on each volume's LOWEST-floor
    type-edge extract. This is the backend's **frozen-cone** convention
    (`threshold_density.py`: "t > applied is a filter over the searched graph,
    NOT a re-pruned cone"): one floor-1 extract per volume, then `weight >= t`
    over the persisted per-type-pair weights for every t in 1..50. No backend
    re-run per threshold. The second group applies the same frozen-cone
    filter to the extracts' `connection_ratio_adj` column (the pair's summed
    synapses / the post type's incoming mass counted only at or above the
    volume's floor; at floor 1 it equals the raw connection ratio) for
    r = 0..0.10 in 0.001 steps.
      * FAFB / male-CNS: the `161` staged floor-1 type-edge tables
        (`FMshared_noBANC_min1/backend_tables/01_baseline_network_*`, 729 / 679
        pairs, min weight 1).
      * BANC: its native >=3 extract (225 pairs, min weight 3). On the synapse
        axis BANC is drawn FROM t = 3 (its release floor); t = 1-2 BANC cells
        are blank. On the adj-ratio axis BANC starts at 0 like the others.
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
         BANC table; the `15_bodyid_pair_edges_*` bodyId tables (fig5 survival);
         the 32-type LabelMapper; `04.BRAIN_MESH_HEX` themes and
         `66.MIXER_SCALE` pair hues (imported, never retyped).
Outputs  `data/clock-network-32types/threshold_sweep_1_50/`:
         tables/01-03 (synapse t) + 04-06 (adj ratio r) + 07-09 (adj-ratio
         alignment: best matches, aligned combinations, pairwise metrics);
         figures/fig{1..4} (synapse) + fig{5..8} (adj ratio) + fig9
         (alignment), PNG+SVG;
         threshold_sweep_dashboard.html (20 gridless panels); README.md;
         manifest.json.
         + records/<date>_intra-clock-threshold-sweep-<stamp>/.
Gates    label universe == TYPE32 on all three extracts; pair counts
         729/679/225; BANC min weight 3; the three conservation classes
         partition the union at every t and every r; the r=0 edge sets equal
         the t=1 sets; both sweeps monotone non-increasing.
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
    suggest_combination_rows, ALIGNMENT_TOLERANCE)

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
BODYID = {
    "FAFB": STAGE / "15_bodyid_pair_edges_fafb_v783.csv",
    "MCNS": STAGE / "15_bodyid_pair_edges_mcns_v1_0.csv",
    "BANC": cs.DELIVERABLE / "tables" / "15_bodyid_pair_edges_banc_v888.csv",
}
GRID = list(range(1, 51))
TICKS = [1] + list(range(5, GRID[-1] + 1, 5))
BANC_START = 3                      # BANC's native release floor (synapse axis)
ADJ_PCT = list(range(0, 101))       # 0..10 % in 0.1 % steps
ADJ_TICKS = list(range(0, 11))
PAIRS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_KEY = {("FAFB", "MCNS"): "2 F+M", ("FAFB", "BANC"): "2 F+B",
            ("MCNS", "BANC"): "2 M+B"}
PAIR_LABEL = {("FAFB", "MCNS"): "FAFB–MCNS", ("FAFB", "BANC"): "FAFB–BANC",
              ("MCNS", "BANC"): "MCNS–BANC"}
SWARM_SPEC = ("/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/"
              "SWARM_BAR_PLOT_SPEC.md")

THEME = dict(m66.THEME_HEX)                      # dataset theme hues (imported)
DS_ALPHA = 0.4      # dataset-coloured lines (pair lines stay at 0.6)
DS_MARKER = {"FAFB": "o", "MCNS": "s", "BANC": "^"}
DS_SYMBOL = {"FAFB": "circle", "MCNS": "square", "BANC": "triangle-up"}
PAIR_MARKER = {("FAFB", "MCNS"): "o", ("FAFB", "BANC"): "s",
               ("MCNS", "BANC"): "^"}
PAIR_SYMBOL = {("FAFB", "MCNS"): "circle", ("FAFB", "BANC"): "square",
               ("MCNS", "BANC"): "triangle-up"}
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


def load_bodyid_counts():
    """Per-type-pair bodyId edge counts (the same cone as the type extracts).

    fig5's survival / density curves count individual clock->clock bodyId
    connections, gated by the TYPE-level connection_ratio_adj of their pair.
    """
    bc = {}
    for ds in DS:
        df = pd.read_csv(BODYID[ds], dtype={"bodyId_pre": str,
                                            "bodyId_post": str})
        bc[ds] = df.groupby(["type_pre", "type_post"]).size()
    return bc


def _rows(key, label, sets, weights, n, N):
    F, M, B = sets["FAFB"], sets["MCNS"], sets["BANC"]
    union = F | M | B
    c3 = F & M & B
    fm, fb, mb = F & M, F & B, M & B
    shared2 = (fm | fb | mb) - c3
    uniq1 = union - (fm | fb | mb)
    if len(uniq1) + len(shared2) + len(c3) != len(union):
        cs.fail(f"{key}={label}: conservation classes do not partition the union")
    srow = {key: label,
            **{f"n_{ds}": n[ds] for ds in DS},
            **{f"density_{ds}": n[ds] / N[ds] for ds in DS},
            "union": len(union)}
    crow = {key: label, "union": len(union),
            "unique_1": len(uniq1), "shared_2": len(shared2),
            "conserved_3": len(c3),
            "shared_FM": len(fm), "shared_FB": len(fb), "shared_MB": len(mb),
            "frac_unique_1": len(uniq1) / len(union),
            "frac_shared_2": len(shared2) / len(union),
            "frac_conserved_3": len(c3) / len(union)}
    simrows = []
    for a, b in PAIRS:
        simrows.append({
            key: label, "pair": PAIR_LABEL[(a, b)],
            "dataset_a": a, "dataset_b": b,
            "n_a": n[a], "n_b": n[b],
            "shared_edges": len(sets[a] & sets[b]),
            "jaccard": jaccard(sets[a], sets[b]),
            "rank_similarity": rank_similarity(weights[a], weights[b]),
            "edge_count_distance": edge_count_distance(n[a], n[b]),
        })
    return srow, crow, simrows


def sweep(probers):
    N = {ds: cs.EXPECTED_NEURONS[DS_FULL[ds]] for ds in DS}
    survival, census, similarity = [], [], []
    for t in GRID:
        sets = {ds: probers[ds].edge_set(t) for ds in DS}
        weights = {ds: probers[ds].edge_weights(t) for ds in DS}
        n = {ds: len(sets[ds]) for ds in DS}
        srow, crow, simrows = _rows("threshold", t, sets, weights, n, N)
        if t < BANC_START:
            # below BANC's native release floor every BANC-involving quantity
            # is undefined; only the FAFB-MCNS shared set survives there
            srow["n_BANC"] = None
            srow["density_BANC"] = None
            srow["union"] = None
            for k in ("union", "unique_1", "shared_2", "conserved_3",
                      "shared_FB", "shared_MB", "frac_unique_1",
                      "frac_shared_2", "frac_conserved_3"):
                crow[k] = None
            for row in simrows:
                if "BANC" in (row["dataset_a"], row["dataset_b"]):
                    for k in ("n_b", "shared_edges", "jaccard",
                              "rank_similarity", "edge_count_distance"):
                        row[k] = None
        survival.append(srow)
        census.append(crow)
        similarity += simrows
    return (pd.DataFrame(survival), pd.DataFrame(census),
            pd.DataFrame(similarity), N)


def sweep_adj(frames, bc):
    """Same frozen-cone filter on connection_ratio_adj, r = 0..10 % (0.1 % steps).

    Survival / density are reported at TWO granularities: type-aggregated
    edges (n_*) and individual bodyId connections (n_bodyId_*), both gated by
    the TYPE-level adj ratio of the pair.
    """
    N = {ds: cs.EXPECTED_NEURONS[DS_FULL[ds]] for ds in DS}
    pairs = {ds: list(zip(df["type_pre"], df["type_post"]))
             for ds, df in frames.items()}
    adj = {ds: df["connection_ratio_adj"].to_numpy()
           for ds, df in frames.items()}
    syn = {ds: df["weight"].to_numpy() for ds, df in frames.items()}
    survival, census, similarity = [], [], []
    prev = None
    prev_body = None
    for pct in ADJ_PCT:
        r = pct / 1000.0
        sets, weights = {}, {}
        for ds in DS:
            keep = adj[ds] >= r
            sets[ds] = {p for p, k in zip(pairs[ds], keep) if k}
            weights[ds] = {p: float(v) for p, v, k in
                           zip(pairs[ds], syn[ds], keep) if k}
        n = {ds: len(sets[ds]) for ds in DS}
        nbody = {ds: int(sum(bc[ds].get(p, 0) for p in sets[ds])) for ds in DS}
        if pct == 0 and n != {"FAFB": 729, "MCNS": 679, "BANC": 225}:
            cs.fail(f"r=0: adj edge sets != the full extracts ({n})")
        if pct == 0 and nbody != {"FAFB": 6823, "MCNS": 6359, "BANC": 664}:
            cs.fail(f"r=0: bodyId edge counts != the full extracts ({nbody})")
        if prev is not None and any(n[ds] > prev[ds] for ds in DS):
            cs.fail(f"r={pct / 10:.1f}%: adj sweep is not monotone")
        if prev_body is not None and any(nbody[ds] > prev_body[ds]
                                         for ds in DS):
            cs.fail(f"r={pct / 10:.1f}%: bodyId sweep is not monotone")
        prev = n
        prev_body = nbody
        srow, crow, simrows = _rows("threshold_pct", pct / 10.0,
                                    sets, weights, n, N)
        for ds in DS:
            srow[f"n_bodyId_{ds}"] = nbody[ds]
            srow[f"density_bodyId_{ds}"] = nbody[ds] / N[ds]
        survival.append(srow)
        census.append(crow)
        similarity += simrows
    return (pd.DataFrame(survival), pd.DataFrame(census),
            pd.DataFrame(similarity), N)


def align_adj(frames):
    """Type-level adj-ratio alignment via the backend's best-match prober.

    One adj-ratio prober per volume (``weight_col='connection_ratio_adj'``).
    For every reference anchor r on the sweep grid, ``best_match`` finds the
    target threshold whose surviving distinct type-pair count is closest
    (primary edge-count distance, tolerance ``ALIGNMENT_TOLERANCE``); an
    anchor denser than a target's whole extract returns ``best_t=None``
    (``target_density_below_range``). ``suggest_combination_rows`` collapses
    the per-anchor matches into executable aligned threshold combinations,
    scored with the backend's pairwise metrics at the combined thresholds.
    """
    probers = {ds: EdgeDensityProber(frames[ds],
                                     weight_col="connection_ratio_adj")
               for ds in DS}
    rows = []
    for ref in DS:
        for pct in ADJ_PCT:
            r = pct / 1000.0
            a = probers[ref].count(r)
            for tgt in DS:
                if tgt == ref:
                    continue
                m = probers[tgt].best_match(a)
                bt = m["best_t"]
                lo, hi = m["best_t_range"] or (None, None)
                rows.append({
                    "reference_dataset": ref,
                    "anchor_pct": pct / 10.0,
                    "anchor_threshold": r,
                    "anchor_count": a,
                    "target_dataset": tgt,
                    "best_t": bt,
                    "best_t_pct": None if bt is None else bt * 100.0,
                    "best_t_lo": lo, "best_t_hi": hi,
                    "count_at_best_t": m["count_at_best_t"],
                    "count_distance": m["count_distance"],
                    "match_status": m["match_status"],
                    "match_kind": "anchor",
                })
    best = pd.DataFrame(rows)
    f0 = best[(best.reference_dataset == "FAFB") & (best.anchor_pct == 0)]
    if not (f0.match_status == "target_density_below_range").all():
        cs.fail("FAFB r=0 anchor should exceed both targets' density range")
    lookup = {(r.reference_dataset, round(r.anchor_pct, 6), r.target_dataset):
              int(r.count_at_best_t) for r in best.itertuples()}
    combo_rows, sim_rows, stats = [], [], {}
    for ref in DS:
        sub = best[best.reference_dataset == ref]
        matched = sub.groupby("anchor_pct")["best_t"].apply(
            lambda s: s.notna().all())
        combos = suggest_combination_rows(sub, ref, DS)
        n_within = 0
        for c in combos:
            cell = {ds: float(v) for ds, v in c["thresholds"].items()}
            sets = {ds: probers[ds].edge_set(cell[ds]) for ds in DS}
            weights = {ds: probers[ds].edge_weights(cell[ds]) for ds in DS}
            n = {ds: len(sets[ds]) for ds in DS}
            for tgt in DS:
                if tgt != ref and n[tgt] != lookup[(ref, round(
                        cell[ref] * 100.0, 6), tgt)]:
                    cs.fail(f"{ref} {c['id']}: combination count != best match")
            dists, jacs, ranks = [], [], []
            for a, b in PAIRS:
                d = edge_count_distance(n[a], n[b])
                j = jaccard(sets[a], sets[b])
                rk = rank_similarity(weights[a], weights[b])
                dists.append(d)
                if j is not None:
                    jacs.append(j)
                if rk is not None:
                    ranks.append(rk)
                sim_rows.append({
                    "reference_dataset": ref, "combo_id": c["id"],
                    "pair": PAIR_LABEL[(a, b)],
                    "dataset_a": a, "threshold_a_pct": round(cell[a] * 100.0, 6),
                    "dataset_b": b, "threshold_b_pct": round(cell[b] * 100.0, 6),
                    "n_a": n[a], "n_b": n[b],
                    "shared_edges": len(sets[a] & sets[b]),
                    "jaccard": j, "rank_similarity": rk,
                    "edge_count_distance": d,
                })
            n_within += int(c["aligned_within_tolerance"])
            combo_rows.append({
                "reference_dataset": ref, "id": c["id"], "label": c["label"],
                **{ds: round(cell[ds] * 100.0, 6) for ds in DS},
                "aligned_within_tolerance": c["aligned_within_tolerance"],
                "max_count_distance": max(dists),
                "min_jaccard": min(jacs) if jacs else None,
                "mean_rank_similarity": (sum(ranks) / len(ranks))
                if ranks else None,
            })
        stats[ref] = {"anchors": len(ADJ_PCT),
                      "matched_anchors": int(matched.sum()),
                      "combinations": len(combos),
                      "within_tolerance": n_within}
    log("[250] adj alignment: " + "; ".join(
        f"{ref} {stats[ref]['combinations']} combos "
        f"({stats[ref]['within_tolerance']} within tol, "
        f"{stats[ref]['matched_anchors']}/{stats[ref]['anchors']} anchors)"
        for ref in DS))
    return best, pd.DataFrame(combo_rows), pd.DataFrame(sim_rows), probers, stats


def _clean(row):
    """NaN -> None so the manifest stays strict JSON."""
    return {k: (None if isinstance(v, float) and pd.isna(v) else v)
            for k, v in row.items()}


def headline_stats(surv, cen, sim, hi_above=10):
    tcol = "threshold_pct" if "threshold_pct" in sim.columns else "threshold"
    fm = sim[sim.pair == "FAFB–MCNS"]
    bp = sim[sim.pair != "FAFB–MCNS"]
    out_hi = fm.loc[(fm.edge_count_distance > ALIGNMENT_TOLERANCE)
                    & (fm[tcol] > hi_above), tcol]
    mg = surv.merge(cen, on=tcol)
    full = mg[mg.conserved_3 == mg.n_BANC]
    return {
        "fm": fm,
        "within": int((fm.edge_count_distance <= ALIGNMENT_TOLERANCE).sum()),
        "hi_out": float(out_hi.min()) if len(out_hi) else None,
        "banc_j": (bp.jaccard.min(), bp.jaccard.max()),
        "banc_d": (bp.edge_count_distance.min(),
                   bp.edge_count_distance.max()),
        "banc_full_t": float(full[tcol].min()) if len(full) else None,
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


def _log_minor_ticks(ax):
    from matplotlib.ticker import LogLocator, NullFormatter
    ax.yaxis.set_minor_locator(LogLocator(base=10, subs=np.arange(2, 10) * 0.1))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(axis="y", which="minor", width=0.5, length=1.7)


PANEL_W_IN = 1.8        # every panel's axes box is PANEL_W_IN x PANEL_H_IN
PANEL_H_IN = 1.2
GAP_X_IN = 0.95
GAP_Y_IN = 0.55
M_L_IN, M_R_IN, M_B_IN, M_T_IN = 0.9, 0.3, 0.75, 0.15


def _panel_fig(ncols, nrows=1):
    """Figure with a row-major grid of identical PANEL_W_IN x PANEL_H_IN boxes.

    `axes` are returned top row first, left to right. Explicit axes rectangles
    (not tight_layout) so every panel in every figure has the same physical
    axis size.
    """
    fig_w = M_L_IN + ncols * PANEL_W_IN + (ncols - 1) * GAP_X_IN + M_R_IN
    fig_h = (M_B_IN + nrows * PANEL_H_IN + (nrows - 1) * GAP_Y_IN + M_T_IN)
    fig = plt.figure(figsize=(fig_w, fig_h))
    axes = []
    for r in range(nrows):
        y = (M_B_IN + (nrows - 1 - r) * (PANEL_H_IN + GAP_Y_IN)) / fig_h
        for c in range(ncols):
            x = (M_L_IN + c * (PANEL_W_IN + GAP_X_IN)) / fig_w
            axes.append(fig.add_axes([x, y, PANEL_W_IN / fig_w,
                                      PANEL_H_IN / fig_h]))
    return fig, axes


def _gid_labels(ax, title=None):
    for t in ax.get_xticklabels():
        t.set_gid("x-tick-label")
    for t in ax.get_yticklabels():
        t.set_gid("y-tick-label")
    ax.xaxis.label.set_gid("x-axis-label")
    ax.yaxis.label.set_gid("y-axis-label")
    if title is not None:
        ax.title.set_gid("title")


def _line(ax, x, y, color, label, gid, marker="o", ls="-", lw=1.6, ms=2.5,
          alpha=0.6):
    ln, = ax.plot(x, y, color=color, label=label, ls=ls, lw=lw,
                  marker=marker, ms=ms, mew=0.4, mec=color, mfc=color,
                  alpha=alpha)
    ln.set_gid(gid)
    return ln


def _save(fig, name):
    # Final tick objects are created by set_xticks/set_yticks, which can run
    # after a panel's own gid pass — re-apply gids to the final artists.
    for ax in fig.axes:
        _gid_labels(ax, "title")
    FIGURES.mkdir(parents=True, exist_ok=True)
    png, svg = FIGURES / f"{name}.png", FIGURES / f"{name}.svg"
    fig.savefig(png, dpi=300, bbox_inches="tight", transparent=False)
    fig.savefig(svg, bbox_inches="tight", transparent=False)
    plt.close(fig)
    _group_svg(svg)
    return png, svg


def _group_svg(path):
    """Per-panel SVG groups for PowerPoint.

    Each `panel_N` keeps its data lines, legend and axis labels. Inside it a
    `frame` group collects the axes background, the x/y tick MARK groups and
    the spine lines, and a separate `tick-labels` group collects the tick
    label texts — so the frame + tick marks scale together without dragging
    the labels along.
    """
    from lxml import etree
    svg = "http://www.w3.org/2000/svg"
    tree = etree.parse(str(path), etree.XMLParser(remove_blank_text=False))
    figure = next((g for g in tree.getroot().iter(f"{{{svg}}}g")
                   if g.get("id") == "figure_1"), None)
    if figure is None:
        cs.fail(f"{path.name}: SVG has no figure_1 group")
    def _pstyle(g):
        p = g.find(f"{{{svg}}}path")
        return "" if p is None else (p.get("style") or "")

    axes_groups = [g for g in figure
                   if g.get("id", "").startswith("axes_")]
    if not axes_groups:
        cs.fail(f"{path.name}: SVG has no axes groups")

    # A twin axis (the fifth symmetry panel) is a second axes group with no
    # white background patch. Merge its children into the preceding panel so
    # the SVG still exposes exactly one panel_N group per visible panel.
    panels = []
    for g in axes_groups:
        bg = [ch for ch in g
              if ch.get("id", "").startswith("patch_")
              and "fill: #ffffff" in _pstyle(ch)
              and "stroke" not in _pstyle(ch)]
        if not bg and panels:
            target = panels[-1]
            for child in list(g):
                if child.get("id") == "frame":
                    continue
                g.remove(child)
                target.append(child)
            figure.remove(g)
            continue
        panels.append(g)

    for i, panel in enumerate(panels, start=1):
        panel.set("id", f"panel_{i}")
        bg = [ch for ch in panel
              if ch.get("id", "").startswith("patch_")
              and "fill: #ffffff" in _pstyle(ch)
              and "stroke" not in _pstyle(ch)]
        spines = [ch for ch in panel
                  if ch.get("id", "").startswith("patch_")
                  and "stroke: #333333" in _pstyle(ch)]
        ticks = [el for el in panel.iter()
                 if str(el.get("id") or "").startswith(("xtick_", "ytick_"))]
        labels = [el for el in panel.iter()
                  if (el.get("id") or "") in ("x-tick-label", "y-tick-label")]
        frame = etree.Element(f"{{{svg}}}g")
        frame.set("id", "frame")
        for el in bg + ticks + spines:
            el.getparent().remove(el)
            frame.append(el)
        panel.insert(0, frame)
        if labels:
            grp = etree.SubElement(panel, f"{{{svg}}}g")
            grp.set("id", "tick-labels")
            for el in labels:
                el.getparent().remove(el)
                grp.append(el)
    tree.write(str(path), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)


def _floor_mark(ax, ymax=None):
    ax.axvline(3, color="#999999", ls=":", lw=0.9, zorder=0)


# --- reusable panels (composed by fig1/3/7/9 and the user-selection figure) ---
def _density_panel(ax, surv, N, adj):
    x = surv["threshold_pct" if adj else "threshold"].to_numpy()
    dcol = "density_bodyId_" if adj else "density_"
    for ds in DS:
        _line(ax, x, surv[f"{dcol}{ds}"], THEME[ds],
              f"{ds} (N={N[ds]})", f"series-{ds}", marker=DS_MARKER[ds], alpha=DS_ALPHA)
    if not adj:
        _floor_mark(ax)
    ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                  "synapse-count threshold t")
    ax.set_ylabel("edges per annotated neuron")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax)
    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(ADJ_TICKS if adj else TICKS)


def _pertype_panel(ax, surv, adj=False):
    x = surv["threshold_pct" if adj else "threshold"].to_numpy()
    ntypes = len(cs.TYPE32)
    for ds in DS:
        _line(ax, x, surv[f"n_{ds}"] / ntypes, THEME[ds], ds,
              f"series-{ds}", marker=DS_MARKER[ds], alpha=DS_ALPHA)
    if not adj:
        _floor_mark(ax)
    ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                  "synapse-count threshold t")
    ax.set_ylabel("edges per type")
    ax.set_ylim(0, 25)
    ax.set_yticks(range(0, 26, 5))
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax)
    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(ADJ_TICKS if adj else TICKS)


def _similarity_panel(ax, sim, col, adj, ylim):
    xcol = "threshold_pct" if adj else "threshold"
    for p in PAIRS:
        part = sim[sim["pair"] == PAIR_LABEL[p]].sort_values(xcol)
        _line(ax, part[xcol], part[col], PAIR_HUE[p], PAIR_LABEL[p],
              f"series-{col}-{PAIR_KEY[p]}", marker=PAIR_MARKER[p])
    if col == "edge_count_distance":
        ax.axhline(ALIGNMENT_TOLERANCE, color="#999999", ls="--",
                   lw=0.9, zorder=0)
        ax.text(10.1 if adj else 50.3, ALIGNMENT_TOLERANCE + 0.02,
                f"alignment tolerance {ALIGNMENT_TOLERANCE:.2f}",
                ha="right", va="bottom", fontsize=6.4, color="#555555")
    if not adj:
        _floor_mark(ax)
    ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                  "synapse-count threshold t")
    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(ADJ_TICKS if adj else TICKS)
    ax.set_ylim(*ylim)
    if col == "jaccard":
        ax.set_ylabel("similarity")
        ax.set_yticks(np.arange(0.0, 1.01, 0.2))
        ax.legend(frameon=False, loc="lower left",
                  fontsize=6.8).set_gid("legend")
    _despine(ax)


def _aligned_counts(best, probers):
    """x = FAFB anchor percents; n[ds] = type-edge count at each volume's
    aligned (best-match) threshold (NaN where the anchor is below range)."""
    sub = best[best.reference_dataset == "FAFB"]
    piv = sub.pivot(index="anchor_pct", columns="target_dataset",
                    values="best_t")
    x = np.array([p / 10.0 for p in ADJ_PCT])
    n = {}
    for ds in DS:
        vals = []
        for pct in ADJ_PCT:
            if ds == "FAFB":
                t = pct / 1000.0
            else:
                t = piv.loc[pct / 10.0, ds]
                t = None if pd.isna(t) else float(t)
            vals.append(np.nan if t is None else probers[ds].count(t))
        n[ds] = np.array(vals, dtype=float)
    return x, n


def _aligned_density_panel(ax, x, n, N):
    for ds in DS:
        _line(ax, x, n[ds] / N[ds], THEME[ds], f"{ds} (N={N[ds]})",
              f"series-{ds}", marker=DS_MARKER[ds], alpha=DS_ALPHA)
    ax.set_xlabel("FAFB anchor adj. ratio r (%)")
    ax.set_ylabel("edges per annotated neuron")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax)
    ax.set_xlim(-0.2, 10.2)
    ax.set_xticks(ADJ_TICKS)


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def fig1_density(surv, N, adj=False):
    _mpl()
    fig, axes = _panel_fig(2 if adj else 3)
    x = surv["threshold_pct" if adj else "threshold"].to_numpy()
    ncol = "n_bodyId_" if adj else "n_"
    ax = axes[0]
    for ds in DS:
        _line(ax, x, surv[f"{ncol}{ds}"], THEME[ds], ds, f"series-{ds}",
              marker=DS_MARKER[ds], alpha=DS_ALPHA)
    if not adj:
        _floor_mark(ax)
        ax.text(3.4, ax.get_ylim()[1] * 0.97, "BANC native ≥3 floor",
                ha="left", va="top", fontsize=6.6, color="#555555")
    ax.set_xlabel("adj. ratio threshold r (%)  (type-level value)" if adj else
                  "synapse-count threshold t  (type-edge weight ≥ t)")
    ax.set_ylabel("directed clock→clock bodyId edges  E(r)" if adj
                  else "directed 32-type edges  E(t)")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax)

    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(ADJ_TICKS if adj else TICKS)
    _density_panel(axes[1], surv, N, adj)
    if not adj:
        _pertype_panel(axes[2], surv, adj=False)
    return _save(fig, "fig5_adjratio_density_alignment" if adj
                 else "fig1_density_alignment")


def fig2_conservation(cen, adj=False):
    _mpl()
    fig, axes = _panel_fig(2)
    cen = cen[cen["unique_1"].notna()]
    x = cen["threshold_pct" if adj else "threshold"].to_numpy()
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
        if not adj:
            _floor_mark(ax)
        ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
        ax.set_xticks(ADJ_TICKS if adj else TICKS)
        ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                      "synapse-count threshold t")
        _despine(ax)
    axes[0].set_ylabel("directed 32-type edges in the union")
    axes[0].legend(frameon=False, loc="upper right",
                   fontsize=6.8).set_gid("legend")
    axes[1].set_ylabel("share of union (%)")
    axes[1].set_ylim(0, 100)
    return _save(fig, "fig6_adjratio_conservation_census" if adj
                 else "fig2_conservation_census")


def fig3_similarity(sim, adj=False):
    _mpl()
    fig, axes = _panel_fig(3)
    metrics = [("jaccard", (0, 1)), ("rank_similarity", (0, 1)),
               ("edge_count_distance", (0, 1))]
    for ax, (col, ylim) in zip(axes, metrics):
        _similarity_panel(ax, sim, col, adj, ylim)
    return _save(fig, "fig7_adjratio_pairwise_similarity" if adj
                 else "fig3_pairwise_similarity")


def fig4_shared(cen, adj=False):
    _mpl()
    fig, axes = _panel_fig(1)
    ax = axes[0]
    xcol = "threshold_pct" if adj else "threshold"
    series = [("shared_FM", ("FAFB", "MCNS"), "FAFB+MCNS"),
              ("shared_FB", ("FAFB", "BANC"), "FAFB+BANC"),
              ("shared_MB", ("MCNS", "BANC"), "MCNS+BANC")]
    for col, p, label in series:
        part = cen if adj or col == "shared_FM" else cen[cen[col].notna()]
        _line(ax, part[xcol], part[col], PAIR_HUE[p], label, f"series-{col}",
              marker=PAIR_MARKER[p])
    if not adj:
        _floor_mark(ax)
    ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                  "synapse-count threshold t  (type-edge weight ≥ t)")
    ax.set_ylabel("directed 32-type edges shared")
    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(ADJ_TICKS if adj else TICKS)
    ax.legend(frameon=False, loc="upper right", fontsize=7.0).set_gid("legend")
    _despine(ax)
    return _save(fig, "fig8_adjratio_shared_edge_census" if adj
                 else "fig4_shared_edge_census")


def fig9_alignment(best, probers, N, surv_a):
    """fig5's idiom for panels 1-2 (each volume at its OWN best-match
    threshold, anchor = FAFB's adj ratio r); panel 3 shows the type-level
    per-type count at each volume's own r (no anchor).
    """
    _mpl()
    fig, axes = _panel_fig(3)
    x, n = _aligned_counts(best, probers)
    ax = axes[0]
    for ds in DS:
        _line(ax, x, n[ds], THEME[ds], ds, f"series-{ds}",
              marker=DS_MARKER[ds], alpha=DS_ALPHA)
    ax.set_xlabel("FAFB anchor adj. ratio r (%)")
    ax.set_ylabel("directed 32-type edges  E(r)")
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    _despine(ax)
    ax.set_xlim(-0.2, 10.2)
    ax.set_xticks(ADJ_TICKS)
    _aligned_density_panel(axes[1], x, n, N)
    _pertype_panel(axes[2], surv_a, adj=True)
    return _save(fig, "fig9_adjratio_alignment")


def fig10_user_selection(surv, surv_a, sim, sim_a):
    """One row: per-type E(t)/32, fig3 Jaccard, per-type E(r)/32 at each
    volume's own adj ratio (no anchor), fig7 Jaccard."""
    _mpl()
    fig, axes = _panel_fig(4)
    _pertype_panel(axes[0], surv, adj=False)
    _similarity_panel(axes[1], sim, "jaccard", False, (0, 1))
    _pertype_panel(axes[2], surv_a, adj=True)
    _similarity_panel(axes[3], sim_a, "jaccard", True, (0, 1))
    return _save(fig, "fig10_user_selection")


# --------------------------------------------------------------------------- #
# Interactive dashboard
# --------------------------------------------------------------------------- #
def _dash_group(fig, row0, surv, cen, sim, adj, show):
    xcol = "threshold_pct" if adj else "threshold"
    ncol = "n_bodyId_" if adj else "n_"
    dcol = "density_bodyId_" if adj else "density_"

    def add(row, col, trace):
        fig.add_trace(trace, row=row0 + row, col=col)

    for ds in DS:
        part = surv
        if not adj and ds == "BANC":
            part = surv[surv["n_BANC"].notna()]
        add(1, 1, go.Scatter(x=part[xcol], y=part[f"{ncol}{ds}"], name=ds,
                             legendgroup=ds, showlegend=show,
                             mode="lines+markers", opacity=0.4,
                             line=dict(color=THEME[ds], width=2),
                             marker=dict(size=2.5, symbol=DS_SYMBOL[ds])))
        add(1, 2, go.Scatter(x=part[xcol], y=part[f"{dcol}{ds}"], name=ds,
                             legendgroup=ds, showlegend=False,
                             mode="lines+markers", opacity=0.4,
                             line=dict(color=THEME[ds], width=2),
                             marker=dict(size=2.5, symbol=DS_SYMBOL[ds])))
    stack = ["unique_1", "shared_2", "conserved_3"]
    cpart = cen if adj else cen[cen["unique_1"].notna()]
    for k in stack:
        add(2, 1, go.Scatter(x=cpart[xcol], y=cpart[k], name=CLASS_LABEL[k],
                             legendgroup=k, showlegend=show,
                             stackgroup=f"one{row0}",
                             mode="lines", line=dict(width=0.5,
                                                     color=CLASS_FILL[k]),
                             fillcolor=CLASS_FILL[k]))
    tot = cpart[stack].sum(axis=1)
    for k in stack:
        add(2, 2, go.Scatter(x=cpart[xcol], y=(cpart[k] / tot * 100),
                             name=CLASS_LABEL[k],
                             legendgroup=k, showlegend=False,
                             stackgroup=f"pct{row0}", mode="lines",
                             line=dict(width=0.5, color=CLASS_FILL[k]),
                             fillcolor=CLASS_FILL[k]))
    for p in PAIRS:
        part = sim[sim["pair"] == PAIR_LABEL[p]].sort_values(xcol)
        if not adj and "BANC" in p:
            part = part[part["jaccard"].notna()]
        hue = PAIR_HUE[p]
        for col, key in ((1, "jaccard"), (2, "rank_similarity")):
            add(3, col, go.Scatter(x=part[xcol], y=part[key],
                                   name=PAIR_LABEL[p], legendgroup=PAIR_LABEL[p],
                                   showlegend=(col == 1 and show),
                                   mode="lines+markers", opacity=0.6,
                                   line=dict(color=hue, width=2),
                                   marker=dict(size=2.5,
                                               symbol=PAIR_SYMBOL[p])))
        add(4, 1, go.Scatter(x=part[xcol],
                             y=part["edge_count_distance"],
                             name=PAIR_LABEL[p], legendgroup=PAIR_LABEL[p],
                             showlegend=False, mode="lines+markers",
                             opacity=0.6,
                             line=dict(color=hue, width=2),
                             marker=dict(size=2.5, symbol=PAIR_SYMBOL[p])))
    fig.add_hline(y=ALIGNMENT_TOLERANCE, line=dict(color="#999999",
                  dash="dash", width=1), row=row0 + 4, col=1)
    shared_series = [("shared_FM", ("FAFB", "MCNS"), "FAFB+MCNS"),
                     ("shared_FB", ("FAFB", "BANC"), "FAFB+BANC"),
                     ("shared_MB", ("MCNS", "BANC"), "MCNS+BANC")]
    for col, p, label in shared_series:
        part = cen if adj or col == "shared_FM" else cen[cen[col].notna()]
        add(4, 2, go.Scatter(x=part[xcol], y=part[col], name=label,
                             legendgroup=label, showlegend=show,
                             mode="lines+markers", opacity=0.6,
                             line=dict(color=PAIR_HUE[p], width=2),
                             marker=dict(size=2.5, symbol=PAIR_SYMBOL[p])))


def _dash_alignment(fig, best, row0):
    slots = {"FAFB": (row0, 1), "MCNS": (row0, 2), "BANC": (row0 + 1, 1)}
    for ref, (r, c) in slots.items():
        sub = best[best.reference_dataset == ref]
        for tgt in DS:
            if tgt == ref:
                continue
            part = sub[sub.target_dataset == tgt].sort_values("anchor_pct")
            fig.add_trace(go.Scatter(
                x=part["anchor_pct"], y=part["best_t_pct"], name=tgt,
                legendgroup=tgt, showlegend=False, mode="lines+markers",
                opacity=0.4, line=dict(color=THEME[tgt], width=2),
                marker=dict(size=2.5, symbol=DS_SYMBOL[tgt])), row=r, col=c)
    for ref in DS:
        sub = best[best.reference_dataset == ref]
        d = sub.groupby("anchor_pct")["count_distance"].max().reset_index()
        fig.add_trace(go.Scatter(
            x=d["anchor_pct"], y=d["count_distance"], name=ref,
            legendgroup=ref, showlegend=False, mode="lines+markers",
            opacity=0.4, line=dict(color=THEME[ref], width=2),
            marker=dict(size=2.5, symbol=DS_SYMBOL[ref])), row=row0 + 1, col=2)
    fig.add_hline(y=ALIGNMENT_TOLERANCE, line=dict(color="#999999",
                  dash="dash", width=1), row=row0 + 1, col=2)


def dashboard(surv, cen, sim, N, surv_a, cen_a, sim_a, best):
    panels_syn = ("type edges E(t)", "density E(t)/N",
                  "conservation (counts)", "conservation (% of union)",
                  "Jaccard", "Spearman rank", "count distance", "shared sets")
    panels_adj = ("bodyId edges E(r)", "density E(r)/N",
                  "conservation (counts)", "conservation (% of union)",
                  "Jaccard", "Spearman rank", "count distance", "shared sets")
    titles = ([f"synapse t — {p}" for p in panels_syn]
              + [f"adj r % — {p}" for p in panels_adj])
    titles += ["adj alignment — FAFB anchor", "adj alignment — MCNS anchor",
               "adj alignment — BANC anchor", "adj alignment — max count distance"]
    fig = make_subplots(rows=10, cols=2, subplot_titles=titles,
                        vertical_spacing=0.038, horizontal_spacing=0.08)
    _dash_group(fig, 0, surv, cen, sim, adj=False, show=True)
    _dash_group(fig, 4, surv_a, cen_a, sim_a, adj=True, show=False)
    _dash_alignment(fig, best, row0=9)
    for r in range(1, 11):
        for c in range(1, 3):
            if r <= 4:
                fig.update_xaxes(title_text="threshold t", dtick=5,
                                 range=[0.5, 50.5], row=r, col=c)
            elif r <= 8:
                fig.update_xaxes(title_text="adj. ratio r (%)", dtick=1,
                                 range=[-0.2, 10.2], row=r, col=c)
            else:
                fig.update_xaxes(title_text="anchor adj. ratio r (%)", dtick=1,
                                 range=[-0.2, 10.2], row=r, col=c)
            fig.update_xaxes(showgrid=False, zeroline=False, row=r, col=c)
            fig.update_yaxes(showgrid=False, zeroline=False, row=r, col=c)
    for r0 in (0, 4):
        fig.update_yaxes(title_text="edges", row=r0 + 1, col=1)
        fig.update_yaxes(title_text="edges / neuron", row=r0 + 1, col=2)
        fig.update_yaxes(title_text="edges", row=r0 + 2, col=1)
        fig.update_yaxes(title_text="% of union", range=[0, 100],
                         row=r0 + 2, col=2)
        fig.update_yaxes(title_text="Jaccard", range=[0, 1], row=r0 + 3, col=1)
        fig.update_yaxes(title_text="Spearman rank", range=[0, 1],
                         row=r0 + 3, col=2)
        fig.update_yaxes(title_text="count distance", range=[0, 1],
                         row=r0 + 4, col=1)
        fig.update_yaxes(title_text="shared edges", row=r0 + 4, col=2)
    for r in (9, 10):
        fig.update_yaxes(title_text="best-match target r (%)", row=r, col=1)
    fig.update_yaxes(title_text="best-match target r (%)", row=9, col=2)
    fig.update_yaxes(title_text="max count distance", range=[0, 1],
                     row=10, col=2)
    fig.update_layout(
        height=3200, width=1280,
        title_text=("Intra-clock threshold sweeps — synapse t 1–50 and "
                    "adj. ratio r 0–10 % (frozen floor-1 cone; BANC native "
                    "≥3, BANC-involving synapse curves from t=3) + type-level "
                    "adj-ratio alignment"),
        font=dict(family="Arial", size=11),
        plot_bgcolor="white", paper_bgcolor="white",
        legend=dict(tracegroupgap=4),
        hovermode="x unified")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "threshold_sweep_dashboard.html"
    fig.write_html(str(path), include_plotlyjs=True, full_html=True)
    return path


# --------------------------------------------------------------------------- #
# Docs
# --------------------------------------------------------------------------- #
def write_readme(surv, cen, sim, N, figs, dash, manifest, stats,
                 surv_a, cen_a, sim_a, stats_a,
                 best, combo, combo_sim, align_stats):
    c1 = cen[cen.unique_1.notna()].iloc[0]
    c3 = cen[cen.threshold == 3].iloc[0]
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
        "BANC's release is itself 3-floored, so on the synapse axis **every "
        "BANC-involving quantity is blank at t = 1–2**: the BANC curve, the "
        "union, the census classes, the FAFB+BANC / MCNS+BANC shared sets and "
        "the BANC pair similarities — only the FAFB–MCNS shared set is "
        "defined there, and the census / shared-set curves start at t = 3. "
        "On the adj-ratio axis BANC starts at 0 like the other volumes. The "
        "weight is the lane's type-edge "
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
        nb = "—" if pd.isna(s.n_BANC) else str(int(s.n_BANC))
        cc = " | ".join("—" if pd.isna(v) else str(int(v))
                        for v in (c.union, c.unique_1, c.shared_2,
                                  c.conserved_3))
        lines.append(
            f"| {t} | {int(s.n_FAFB)} | {int(s.n_MCNS)} | {nb} | {cc} |")
    hi = (f", leaving tolerance again from t={stats['hi_out']:g} as MCNS "
          "retains more edges than FAFB") if stats["hi_out"] else ""
    banc_full = (f" From t={stats['banc_full_t']:g} every surviving BANC edge "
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
        f"{int(c1.conserved_3)} (t=3) to {int(cmax.conserved_3)} (t=50); the "
        f"unique share rises from {c1.frac_unique_1:.0%} to "
        f"{cmax.frac_unique_1:.0%} — high-threshold survivors are increasingly "
        f"volume-specific.{banc_full}",
        "",
        "## Adj-ratio sweep (0–10 %, 0.1 % steps)",
        "",
        "The second group filters the same frozen extracts on "
        "`connection_ratio_adj` — the type pair's summed synapses divided by "
        "the post type's incoming synapse mass counted only on bodyId edges "
        "at or above the volume's floor (the backend's threshold-conditioned "
        "denominator; at floor 1 it equals the raw connection ratio). "
        "`r` runs 0…10 % in 0.1 % steps (101 thresholds); the same census and "
        "pairwise metrics apply, the shared-edge Spearman still ranked on "
        "synapse weights. BANC starts at r = 0 on this axis. **Granularity:** "
        "survival and per-node density on this axis (fig5, table 04's "
        "`n_bodyId_*` / `density_bodyId_*` columns) count individual "
        "clock→clock **bodyId** connections (6823 FAFB / 6359 MCNS / 664 BANC "
        "at r=0), each gated by the **type-level** `connection_ratio_adj` of "
        "its pair; the conservation census, pairwise similarity and shared "
        "sets (fig6–8) and the fig9 alignment stay type-aggregated (the table "
        "below is type-aggregated).",
        "",
        "| r (%) | FAFB | MCNS | BANC | union | unique | shared-2 | "
        "conserved-3 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for pct in (0, 1, 2, 5, 10):
        s = surv_a[surv_a.threshold_pct == pct].iloc[0]
        c = cen_a[cen_a.threshold_pct == pct].iloc[0]
        lines.append(
            f"| {pct} | {int(s.n_FAFB)} | {int(s.n_MCNS)} | {int(s.n_BANC)} | "
            f"{int(c.union)} | {int(c.unique_1)} | {int(c.shared_2)} | "
            f"{int(c.conserved_3)} |")
    fma = stats_a["fm"]
    hi_a = (f", leaving tolerance again from r={stats_a['hi_out']:g} %"
            if stats_a["hi_out"] else "")
    banc_full_a = (f" From r={stats_a['banc_full_t']:g} % every surviving "
                   "BANC edge is conserved in all three volumes."
                   if stats_a["banc_full_t"] else "")
    align_table = "\n".join(
        f"| {ref} | {align_stats[ref]['matched_anchors']}/"
        f"{align_stats[ref]['anchors']} | {align_stats[ref]['combinations']} | "
        f"{align_stats[ref]['within_tolerance']} |" for ref in DS)
    b0, b1 = surv_a.iloc[0], surv_a[surv_a.threshold_pct == 1].iloc[0]
    b10 = surv_a.iloc[-1]
    body_txt = (
        f"BodyId edges surviving (fig5): r=0 → {int(b0.n_bodyId_FAFB)}/"
        f"{int(b0.n_bodyId_MCNS)}/{int(b0.n_bodyId_BANC)}; r=1 % → "
        f"{int(b1.n_bodyId_FAFB)}/{int(b1.n_bodyId_MCNS)}/"
        f"{int(b1.n_bodyId_BANC)}; r=10 % → {int(b10.n_bodyId_FAFB)}/"
        f"{int(b10.n_bodyId_MCNS)}/{int(b10.n_bodyId_BANC)} "
        "(FAFB/MCNS/BANC), vs the type-aggregated counts in the table above.")
    bcombo = combo[combo.reference_dataset == "BANC"]
    ex = bcombo.iloc[0] if len(bcombo) else None
    ex_txt = (f"BANC anchor r=0 (225 pairs) aligns to FAFB ≈ {ex.FAFB:g} %, "
              f"MCNS ≈ {ex.MCNS:g} % (BANC {ex.BANC:g} %), max count distance "
              f"{ex.max_count_distance:.3f}." if ex is not None else "")
    lines += [
        "",
        f"On this axis FAFB–MCNS stays concordant (Jaccard "
        f"{fma.jaccard.min():.2f}–{fma.jaccard.max():.2f}, Spearman "
        f"{fma.rank_similarity.min():.2f}–{fma.rank_similarity.max():.2f}, "
        f"count distance ≤ {fma.edge_count_distance.max():.2f}, within "
        f"tolerance at {stats_a['within']}/{len(fma)} thresholds{hi_a}); the "
        f"BANC pairs diverge (Jaccard ≈ {stats_a['banc_j'][0]:.2f}–"
        f"{stats_a['banc_j'][1]:.2f}, count distance ≈ "
        f"{stats_a['banc_d'][0]:.2f}–{stats_a['banc_d'][1]:.2f}). The "
        f"conserved-in-3 core shrinks {int(cen_a.iloc[0].conserved_3)} → "
        f"{int(cen_a.iloc[-1].conserved_3)} and the unique share rises "
        f"{cen_a.iloc[0].frac_unique_1:.0%} → "
        f"{cen_a.iloc[-1].frac_unique_1:.0%}.{banc_full_a}",
        "",
        body_txt,
        "",
        "## Type-level adj-ratio alignment (best-match thresholds)",
        "",
        "Beyond the fixed-grid curves, the backend's alignment prober answers "
        "the inverse question on the adj axis: **given a reference volume's "
        "threshold r, what threshold in each other volume matches its "
        "type-pair density?** One adj-ratio prober per volume "
        "(`EdgeDensityProber(..., weight_col='connection_ratio_adj')`); for "
        "every reference anchor on the 0–10 % grid the backend `best_match` "
        "bisects the target's distinct-tier ladder (thinned to ≤30 points, "
        "the backend default) for the closest surviving distinct type-pair "
        "count. The criterion is the backend's primary **edge-count distance** "
        "|nA−nB|/max (tolerance "
        f"{ALIGNMENT_TOLERANCE:.2f}); Jaccard and Spearman are reported at the "
        "aligned combinations as secondary checks. An anchor denser than a "
        "target's whole extract has no matching threshold (`best_t` blank, "
        "`target_density_below_range`) — e.g. FAFB at r=0 (729 pairs) exceeds "
        "both MCNS (679) and BANC (225).",
        "",
        "`tables/07` is the full per-anchor best-match frame; `tables/08` "
        "collapses it into executable **aligned threshold combinations** (the "
        "backend's `suggest_combination_rows`: one row per reference anchor "
        "whose targets all match, deduplicated) with each combination's max "
        "count distance, min Jaccard and mean Spearman; `tables/09` gives the "
        "three pairwise metrics at every combination. Thresholds in 08/09 are "
        "in % (r×100).",
        "",
        "| reference | anchors matched | combinations | within tolerance |",
        "|---|---:|---:|---:|",
        align_table,
        "",
        f"Example: {ex_txt} `fig9` restates this in fig5's two-panel idiom: "
        "surviving type-edge counts and per-node density with each volume "
        "drawn at its own best-match threshold (FAFB anchor), so the three "
        "curves coincide where defined; gaps mark below-range anchors.",
        "",
        "## Figures (PPT-safe PNG + editable Arial SVG)",
        "",
        "| file | panels |",
        "|---|---|",
        "| `figures/fig1_density_alignment` | E(t) counts; per-node density "
        "E(t)/N; per-type edge count E(t)/32 (BANC native ≥3 floor mark at "
        "t=3) |",
        "| `figures/fig2_conservation_census` | stacked composition (counts); "
        "stacked share of union (%) — Greys/Greens/Oranges class fills "
        "(synapse axis from t=3) |",
        "| `figures/fig3_pairwise_similarity` | Jaccard; Spearman rank; "
        "edge-count distance (tolerance line) — colour-mixer pair hues |",
        "| `figures/fig4_shared_edge_census` | FAFB∧MCNS / FAFB∧BANC / "
        "MCNS∧BANC shared-set sizes — pairwise only, no conserved series "
        "(BANC pairs from t=3 on the synapse axis) |",
        "| `figures/fig5_adjratio_density_alignment` | bodyId-edge survival + "
        "per-node density on the adj-ratio axis, gated by the type-level adj "
        "ratio (BANC from r = 0); fig1 stays type-aggregated on synapses |",
        "| `figures/fig6_adjratio_conservation_census` | as fig2, adj-ratio "
        "axis |",
        "| `figures/fig7_adjratio_pairwise_similarity` | as fig3, adj-ratio "
        "axis |",
        "| `figures/fig8_adjratio_shared_edge_census` | as fig4, adj-ratio "
        "axis |",
        "| `figures/fig9_adjratio_alignment` | aligned counts and per-node "
        "density E/N (each volume at its best-match threshold, FAFB anchor; "
        "gaps = below-range), plus the type-level per-type edge count "
        "E(r)/32 at each volume's own adj ratio |",
        "| `figures/fig10_user_selection` | named user selection, one row of "
        "four panels: fig1 per-type E(t)/32, fig3 Jaccard (synapse t), fig9 "
        "per-type E(r)/32 at each volume's own adj ratio (no anchor), fig7 "
        "Jaccard (adj r) — same panel helpers |",
        "",
        "SVG structure: each panel is one standalone group (`panel_1`, …); "
        "inside it a `frame` group holds the axes background, the x/y tick "
        "marks and the spine lines, a separate `tick-labels` group holds the "
        "tick labels, and the axis labels, legend and data lines stay at "
        "panel level. Titles are removed from every figure (no panel titles, "
        "no suptitle). Text stays editable (`svg.fonttype='none'`, "
        "Arial), no top/right spines, no grid; dataset-coloured lines at 0.4 "
        "alpha (pair-hue lines 0.6) so overlapping curves blend darker; "
        "half-size markers distinguish "
        "series — datasets: FAFB circle, MCNS square, BANC triangle; versus "
        "pairs: FAFB–MCNS circle, FAFB–BANC square, MCNS–BANC triangle (mpl "
        "2.5 pt, Plotly 2.5). Every panel in every figure uses the same "
        "1.8 × 1.2 in axes box (50 % smaller width, 1.2 in height; text, "
        "markers and line widths stay at full size so they read larger "
        "relative to the panel; explicit axes rectangles, no tight_layout; "
        "Jaccard panels use y ticks 0–1 in 0.2 steps). Style "
        f"follows `{SWARM_SPEC}`.",
        "",
        "## Interactive dashboard",
        "",
        "`threshold_sweep_dashboard.html` — self-contained Plotly page (inline "
        "plotly.js), twenty hoverable panels: eight per threshold basis "
        "(synapse t on top, adj ratio r in the middle) plus a four-panel "
        "type-level adj-ratio alignment group (best-match curves per reference "
        "+ max count distance), gridless white like the SVG figures. Open "
        "directly in a browser.",
        "",
        "## Tables",
        "",
        "- `tables/01_edge_survival.csv` — per-t counts, per-node densities, "
        "union (BANC cells and union blank at t=1–2).",
        "- `tables/02_conservation_census.csv` — per-t unique/shared-2/"
        "conserved-3, pairwise shared sets, union fractions (BANC-involving "
        "cells blank at t=1–2; FAFB∧MCNS kept).",
        "- `tables/03_pairwise_similarity.csv` — per-t per-pair shared count, "
        f"Jaccard, Spearman, edge-count distance (long format, {len(sim)} "
        "rows).",
        "- `tables/04_adjratio_edge_survival.csv`, "
        "`05_adjratio_conservation_census.csv`, "
        "`06_adjratio_pairwise_similarity.csv` — the same three tables on the "
        f"adj-ratio axis (`threshold_pct`, {len(sim_a)} similarity rows); 04 "
        "also carries `n_bodyId_*` / `density_bodyId_*` (bodyId connections "
        "gated by the type-level adj ratio, the fig5 curves).",
        f"- `tables/07_adjratio_alignment_best_matches.csv` — per-reference "
        f"per-anchor best-match target threshold, plateau range, count "
        f"distance and match status (long format, {len(best)} rows).",
        f"- `tables/08_adjratio_aligned_combinations.csv` — executable aligned "
        f"threshold combinations per reference (thresholds in %), with max "
        f"count distance / min Jaccard / mean Spearman ({len(combo)} rows).",
        f"- `tables/09_adjratio_alignment_pairwise.csv` — the three pairwise "
        f"metrics at each aligned combination ({len(combo_sim)} rows).",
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
    bc = load_bodyid_counts()
    surv, cen, sim, N = sweep(probers)
    stats = headline_stats(surv, cen, sim)
    surv_a, cen_a, sim_a, _ = sweep_adj(frames, bc)
    stats_a = headline_stats(surv_a, cen_a, sim_a, hi_above=5)
    best, combo, combo_sim, adj_probers, align_stats = align_adj(frames)
    TABLES.mkdir(parents=True, exist_ok=True)
    surv.to_csv(TABLES / "01_edge_survival.csv", index=False)
    cen.to_csv(TABLES / "02_conservation_census.csv", index=False)
    sim.to_csv(TABLES / "03_pairwise_similarity.csv", index=False)
    surv_a.to_csv(TABLES / "04_adjratio_edge_survival.csv", index=False)
    cen_a.to_csv(TABLES / "05_adjratio_conservation_census.csv", index=False)
    sim_a.to_csv(TABLES / "06_adjratio_pairwise_similarity.csv", index=False)
    best.to_csv(TABLES / "07_adjratio_alignment_best_matches.csv", index=False)
    combo.to_csv(TABLES / "08_adjratio_aligned_combinations.csv", index=False)
    combo_sim.to_csv(TABLES / "09_adjratio_alignment_pairwise.csv", index=False)
    log(f"[250] tables written: synapse {len(surv)}/{len(cen)}/{len(sim)}; "
        f"adj {len(surv_a)}/{len(cen_a)}/{len(sim_a)}; "
        f"alignment {len(best)}/{len(combo)}/{len(combo_sim)} rows")

    figs = [fig1_density(surv, N), fig2_conservation(cen),
            fig3_similarity(sim), fig4_shared(cen),
            fig1_density(surv_a, N, adj=True),
            fig2_conservation(cen_a, adj=True),
            fig3_similarity(sim_a, adj=True), fig4_shared(cen_a, adj=True),
            fig9_alignment(best, adj_probers, N, surv_a),
            fig10_user_selection(surv, surv_a, sim, sim_a)]
    for png, svg in figs:
        log(f"[250] figure {png.name} + {svg.name}")
    dash = dashboard(surv, cen, sim, N, surv_a, cen_a, sim_a, best)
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
        "banc_floor_note": "BANC release is 3-floored; on the synapse axis "
                           "every BANC-involving quantity (BANC curve, union, "
                           "census classes, FAFB+BANC/MCNS+BANC shared sets, "
                           "BANC pair similarities) is blank at t=1-2 — only "
                           "FAFB-MCNS shared defined there; adj-ratio curves "
                           "from r=0; shared-edge census figures carry the "
                           "three pairwise sets only (no conserved series)",
        "caveat": "t=3 here (FM-shared %d / conserved %d) != published >=3 "
                  "lane (264 / 155), which re-prunes bodyId edges"
                  % (int(cen[cen.threshold == 3].shared_FM.iloc[0]),
                     int(cen[cen.threshold == 3].conserved_3.iloc[0])),
        "backend": "comparison.threshold_alignment (EdgeDensityProber, "
                   "jaccard, rank_similarity, edge_count_distance, "
                   "best_match, suggest_combination_rows); "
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
        "bodyid_inputs": {ds: {"path": str(BODYID[ds]),
                               "sha256": cs.sha256(BODYID[ds]),
                               "bodyid_edges": int(bc[ds].sum())}
                          for ds in DS},
        "neuron_denominators": N,
        "colors": {"themes": THEME, "pair_hues": {PAIR_LABEL[p]: PAIR_HUE[p]
                                                  for p in PAIRS},
                   "trio": TRIO_HUE, "class_fills": CLASS_FILL,
                   "source": "66.THEME_HEX / 66.MIXER_SCALE / Plotly "
                             "Greys-Greens-Oranges (imported)"},
        "figure_spec": SWARM_SPEC,
        "counts": {
            "t1": {"survival": _clean(surv.iloc[0].to_dict()),
                   "census": _clean(cen.iloc[0].to_dict())},
            "t3": {"survival": _clean(surv[surv.threshold == 3]
                                      .iloc[0].to_dict()),
                   "census": _clean(cen[cen.threshold == 3].iloc[0].to_dict())},
            "t50": {"survival": _clean(surv.iloc[-1].to_dict()),
                    "census": _clean(cen.iloc[-1].to_dict())},
        },
        "adj_ratio_sweep": {
            "definition": "connection_ratio_adj = type-pair summed synapses / "
                          "post type incoming synapse mass counted only on "
                          "bodyId edges >= the volume floor (the backend's "
                          "threshold-conditioned denominator; equals the raw "
                          "connection ratio at floor 1)",
            "grid_pct": ADJ_PCT,
            "step_pct": 0.1,
            "survival_basis": "fig5 / table 04 survival + density count "
                              "individual clock->clock bodyId connections "
                              "(n_bodyId_*), gated by the TYPE-level "
                              "connection_ratio_adj of their pair; the "
                              "conservation / similarity / shared sets and "
                              "the fig9 alignment stay type-aggregated",
            "counts": {
                "pct0": {"survival": _clean(surv_a.iloc[0].to_dict()),
                         "census": _clean(cen_a.iloc[0].to_dict())},
                "pct5": {"survival": _clean(surv_a[surv_a.threshold_pct == 5]
                                            .iloc[0].to_dict()),
                         "census": _clean(cen_a[cen_a.threshold_pct == 5]
                                          .iloc[0].to_dict())},
                "pct10": {"survival": _clean(surv_a.iloc[-1].to_dict()),
                          "census": _clean(cen_a.iloc[-1].to_dict())},
            },
        },
        "adj_ratio_alignment": {
            "criterion": "distinct mapped type pairs with connection_ratio_adj "
                         ">= r; primary edge-count distance |nA-nB|/max "
                         "(tolerance %s); Jaccard + Spearman secondary at the "
                         "aligned combinations" % ALIGNMENT_TOLERANCE,
            "search_grid": "each target's distinct positive adj tiers thinned "
                           "to <=30 (backend _grid default); anchors on the "
                           "0-10% sweep grid",
            "below_range": "anchor denser than the target's full extract -> "
                           "best_t null (target_density_below_range)",
            "per_reference": align_stats,
            "example_banc_r0": (
                _clean(combo[combo.reference_dataset == "BANC"].iloc[0].to_dict())
                if len(combo[combo.reference_dataset == "BANC"]) else None),
        },
        "figures": [str(p.relative_to(OUT)) for png, svg in figs
                    for p in (png, svg)],
        "dashboard": str(dash.relative_to(OUT)),
        "tables": ["tables/01_edge_survival.csv",
                   "tables/02_conservation_census.csv",
                   "tables/03_pairwise_similarity.csv",
                   "tables/04_adjratio_edge_survival.csv",
                   "tables/05_adjratio_conservation_census.csv",
                   "tables/06_adjratio_pairwise_similarity.csv",
                   "tables/07_adjratio_alignment_best_matches.csv",
                   "tables/08_adjratio_aligned_combinations.csv",
                   "tables/09_adjratio_alignment_pairwise.csv"],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                       encoding="utf-8")
    write_readme(surv, cen, sim, N, figs, dash, manifest, stats,
                 surv_a, cen_a, sim_a, stats_a,
                 best, combo, combo_sim, align_stats)

    fm = stats["fm"]
    hi = (f", leaving tolerance again from t={stats['hi_out']:g}"
          if stats["hi_out"] else "")
    banc_full = (f" From t={stats['banc_full_t']:g} every surviving BANC edge "
                 "is conserved in all three volumes."
                 if stats["banc_full_t"] else "")
    fma = stats_a["fm"]
    hi_a = (f", leaving tolerance again from r={stats_a['hi_out']:g} %"
            if stats_a["hi_out"] else "")
    banc_full_a = (f" From r={stats_a['banc_full_t']:g} % every surviving "
                   "BANC edge is conserved in all three volumes."
                   if stats_a["banc_full_t"] else "")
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
        "for t=1..50; no per-threshold backend re-run. A second group applies "
        "the same filter to `connection_ratio_adj` (pair synapses / post-type "
        "incoming mass at ≥ the volume floor) for r=0..10 % in 0.1 % steps. "
        "BANC's synapse curve is drawn from t=3; on the synapse axis every "
        "BANC-involving quantity (union, census classes, BANC shared sets and "
        "pair similarities) is blank at t=1–2 — only FAFB–MCNS shared is "
        "defined there. On the adj axis BANC starts at 0. The shared-edge "
        "census figures carry the three pairwise sets only (no conserved "
        "series). Metrics: E(t), "
        "E(t)/N, unique/shared-2/conserved-3 census, Jaccard, Spearman rank, "
        "edge-count distance (tolerance 0.10). A type-level adj-ratio "
        "alignment adds the backend's inverse best-match: for each reference "
        "anchor r, the target threshold matching its type-pair density "
        "(best_match over the target's distinct-tier ladder), collapsed into "
        "executable aligned combinations (suggest_combination_rows) scored "
        "with Jaccard/Spearman/count distance; below-range anchors blank. On "
        "the adj axis, survival / density (fig5, table 04 `n_bodyId_*`) count "
        "individual bodyId connections gated by the TYPE-level adj ratio; "
        "conservation / similarity / shared and the fig9 alignment stay "
        "type-aggregated.",
        "",
        "**Key results.** FAFB/MCNS concordant (Jaccard "
        f"{fm.jaccard.min():.2f}–{fm.jaccard.max():.2f}, Spearman "
        f"{fm.rank_similarity.min():.2f}–{fm.rank_similarity.max():.2f}, "
        f"count distance ≤{fm.edge_count_distance.max():.2f}, within "
        f"tolerance at {stats['within']}/{len(fm)} thresholds{hi}); BANC "
        f"divergent (Jaccard {stats['banc_j'][0]:.2f}–"
        f"{stats['banc_j'][1]:.2f}, count distance "
        f"{stats['banc_d'][0]:.2f}–{stats['banc_d'][1]:.2f}), cliff at t=4. "
        "Conserved-3 core "
        f"{int(cen[cen.threshold == 3].iloc[0].conserved_3)} (t=3) → "
        f"{int(cen.iloc[-1].conserved_3)} (t=50); unique share "
        f"{cen[cen.threshold == 3].iloc[0].frac_unique_1:.0%} → "
        f"{cen.iloc[-1].frac_unique_1:.0%}.{banc_full} "
        "Adj-ratio axis: FAFB/MCNS Jaccard "
        f"{fma.jaccard.min():.2f}–{fma.jaccard.max():.2f}, Spearman "
        f"{fma.rank_similarity.min():.2f}–{fma.rank_similarity.max():.2f}, "
        f"within tolerance at {stats_a['within']}/{len(fma)} thresholds"
        f"{hi_a}; conserved-3 core {int(cen_a.iloc[0].conserved_3)} (r=0) → "
        f"{int(cen_a.iloc[-1].conserved_3)} (r=10 %); unique share "
        f"{cen_a.iloc[0].frac_unique_1:.0%} → "
        f"{cen_a.iloc[-1].frac_unique_1:.0%}.{banc_full_a} "
        "Adj-ratio alignment (best-match): "
        + "; ".join(f"{ref} {align_stats[ref]['combinations']} combos "
                    f"({align_stats[ref]['within_tolerance']} within tol, "
                    f"{align_stats[ref]['matched_anchors']}/101 anchors)"
                    for ref in DS) + ".",
        "",
        "**Caveat.** Frozen-cone t=3 (FM-shared 460 / conserved 191) is NOT "
        "the published ≥3 lane (264 / 155), which re-prunes bodyId edges. "
        "This is the alignment backend's threshold semantics.",
        "",
        "**Outputs.** `data/clock-network-32types/threshold_sweep_1_50/` "
        "(9 tables, 9 PPT-safe figures PNG+SVG, 20-panel gridless Plotly "
        "dashboard, README, manifest).",
        "",
        "**History.** First generation swept t=1–20 (commit `18fbd20`); "
        "extended to 1–50 the same day on the user's request — the folder "
        "was renamed `threshold_sweep_1_20` → `threshold_sweep_1_50` and the "
        "prior run manifest preserved as a sidecar. The t≤20 rows are "
        "unchanged (same frozen extracts, deterministic filter). Third pass "
        "(same day, user request): BANC's synapse curve starts at t=3; added "
        "the adj-ratio sweep group (0–10 %, 0.1 % steps); dashboard grids "
        "removed so the interactive line plots match the gridless SVG style. "
        "Fourth pass (same day, user request): data lines drawn at 0.6 alpha "
        "in the figures and the dashboard so overlapping curves blend darker. "
        "Fifth pass (same day, user request): the shared-edge census drops "
        "the conserved-3 series (pairwise sets only), and every BANC-involving "
        "synapse-axis quantity is blank at t=1–2. Sixth pass (same day, user "
        "request): per-dataset marker shapes (FAFB circle, MCNS square, BANC "
        "triangle) in the figures and the dashboard. Seventh pass (same day, "
        "user request): the versus-pair lines carry the same shape scheme "
        "(FAFB–MCNS circle, FAFB–BANC square, MCNS–BANC triangle). Eighth pass "
        "(same day, user request): added the type-level adj-ratio alignment "
        "result — backend best-match per reference anchor, aligned threshold "
        "combinations with pairwise metrics (tables 07–09), fig9 (the aligned "
        "survival / density curves in fig5's two-panel idiom, each volume at "
        "its best-match threshold) and a four-panel dashboard alignment group. "
        "Ninth pass (same day, user request): fig5's survival / density switch "
        "to bodyId-level edges (6823/6359/664 at r=0) gated by the type-level "
        "adj ratio, while fig9's alignment counts type-aggregated edges; "
        "table 04 gains n_bodyId_*/density_bodyId_* and the dashboard adj "
        "survival panels follow fig5. Tenth pass (same day, user request): "
        "removed all point markers — figures and dashboard draw plain "
        "0.6-alpha lines; fig9's density panel stays per annotated neuron. "
        "Eleventh pass (same day, user request): markers restored at half the "
        "previous size (mpl ms 3.5→1.75, Plotly size 5→2.5). Twelfth pass "
        "(same day, user request): mpl marker size set to 2.5 pt. Thirteenth "
        "pass (same day, user request): every panel in every figure is the "
        "same physical axis size — 3.6 × 3.6 in explicit axes rectangles "
        "replacing tight_layout. Fourteenth pass (same day, user request): "
        "panel height halved to 1.8 in (axes box 3.6 × 1.8). Fifteenth pass "
        "(same day, user request): added the named user-selection figure "
        "fig10 — one row of four panels (fig1 right density, fig3 left "
        "Jaccard, fig9 right aligned density, fig7 left Jaccard) drawn from "
        "shared panel helpers. Sixteenth pass (same day, user request): axes "
        "scaled 50 % smaller (1.8 × 0.9 in, panel text and line weights "
        "scaled with it); SVG exports grouped per panel — `panel_N` holds the "
        "axes with x/y ticks and labels inside, `suptitle` separate — instead "
        "of the global data-series/frame/label buckets. Seventeenth pass "
        "(same day, user request): text, markers and line widths restored to "
        "full size while the panels stay 1.8 × 0.9 in — they read larger "
        "relative to the axes; margins restored to fit the labels. "
        "Eighteenth pass (same day, user request): Jaccard panels' y ticks "
        "stepped 0–1 by 0.2. Nineteenth pass (same day, user request): panel "
        "height raised to 1.2 in (axes box 1.8 × 1.2). Twentieth pass (same "
        "day, user request): the three dataset theme hues darkened by −20 % "
        "HSL lightness (L × 0.8): FAFB #d76500, MCNS #195f90, BANC #238023. "
        "Twenty-first pass (same day, user request): fig9 gains a third "
        "panel — per-type edge count E/32 (edges per type) beside the counts "
        "and the per-node density; fig1 gains the same per-type panel "
        "(E(t)/32); fig10 keeps the per-node-density panel. Twenty-second "
        "pass (same day, user request): dataset-coloured lines drawn at 0.4 "
        "alpha (0.6 − 0.2; pair-hue lines stay 0.6); fig10 replaced by the "
        "two new per-type edge-count panels (E(t)/32 and aligned E/32). "
        "Twenty-third pass (same day, user request): theme lightness reverted "
        "— dataset lines use the original `66.THEME_HEX` hues again; the 0.4 "
        "alpha is kept. Twenty-fourth pass (same day, user request): fig10 "
        "keeps the two previous Jaccard panels alongside the two new "
        "per-type panels (four-panel row: per-type, Jaccard, per-type, "
        "Jaccard). Twenty-fifth pass (same day, user request): the per-type "
        "edge-count panels use y ticks 0–25 in 5 steps. Twenty-sixth pass "
        "(same day, user request): fig10 gains a fifth panel — type-level "
        "per-type E(r)/32 against each volume's OWN adj ratio (no anchor, "
        "three independent curves). Twenty-seventh pass (same day, user "
        "request): that unanchored per-type panel replaces panel 3 in fig10 "
        "and in its source fig9; the aligned per-type panel/helper is "
        "dropped. Twenty-eighth pass (same day, user request): per-panel SVG "
        "groups put the axes background, x/y tick marks and spines in a "
        "`frame` subgroup with the tick labels in a separate `tick-labels` "
        "group; all panel titles and suptitles are removed. Twenty-ninth pass "
        "(same day, user request): fix — gids were applied before set_xticks, "
        "so the re-created tail x tick labels stayed inside the frame; `_save` "
        "now re-applies gids to the final artists, so every tick label lands "
        "in `tick-labels`.",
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