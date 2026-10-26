#!/usr/bin/env python
"""74 — bodyId coverage and bodyId-pair strength behind the intra-clock edges.

Question
    The clock-network figures stop at the 21x21 type matrix. Two things sit
    under those type-edges and are not yet published:

      (a) COVERAGE — of each clock type's neurons in a volume, how many
          actually carry an intra-clock connection, BEFORE the article's
          >=3-synapse floor (every direct edge) and AFTER it?
      (b) PAIR STRENGTH — for the bodyId pairs that do connect at the floor,
          how many synapses is a pair, and what share of the posts' own
          incoming input does it carry?

How
    The same Connection > Network query as 63/65/69 —
    `coana.FindNeuronConnection(sourceNeurons = targetNeurons = the 21 settled
    labels, custom_mapping_file = 53's LabelMapper, skip_bodyId=False)`, direct
    edges only (the tab forces max_interlayer=0) — run TWICE per volume:
    `min_synapse_num=1` (pre-floor) and `min_synapse_num=3` (the article
    floor). The threshold applies to the BODY ID PAIR, not to the type-edge:
    measured, every row of a >=3 run's `connection_info_bodyId.csv` weighs >=3,
    so the pre-floor pair set is a strict superset of the floor set and the two
    coverages are one count read at two floors.

    `connection_ratio` is DROCAT's threshold-free F9 share (the post's total
    incoming mass, every input counted); `connection_ratio_adj` is that share
    over only the inputs at or above the run threshold, which is the comparable
    ratio at >=3. The Network backend attached the conditioned column to the
    TYPE table only — the bodyId export gained it in DROCAT `c868dd3`, and this
    script gates on its presence, so a backend regression that drops it fails
    here instead of quietly reporting the plain share as the >=3 share.

    DROCAT excludes bodyId autapses from the network query by default since
    `537bfc65`, so these tables carry none: FAFB and male-CNS never had a clock
    autapse, and BANC's 174 (2,360 synapses) are dropped by the backend and
    counted in the run's `autapses_excluded` census. The `is_autapse` column
    and the paired with/without coverage columns stay in the schema for older
    generations and for `exclude_autapses=False` runs; here they are all zero.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` and
    its three source tables (re-pivoted and gated by `_clock_network_support`);
    DROCAT per-dataset connection caches.

Outputs
    `data/clock-network/tables/14_bodyid_coverage_per_type.csv` — 21 types x 3
        volumes x 2 floors: neurons, distinct bodyIds acting as source / target
        / either, the same either-count with autapses excluded, the coverage
        fractions, pairs and synapses.
    `data/clock-network/tables/14_bodyid_coverage_summary.csv` — one row per
        volume x floor, with the pool's pair strength (mean / median / max,
        both ratios) and the uncovered-neuron counts.
    `data/clock-network/tables/15_bodyid_pair_edges_<ds>.csv` — the floor pair
        table: both endpoints, their settled type and instance, weight,
        connection_ratio, connection_ratio_adj, autapse flag.
    `data/clock-network/figures/clock_bodyid_coverage_by_type.{png,svg}` and
    `clock_bodyid_pair_strength.{png,svg}` — PPT-safe, per the lab spec.
    Bulk (ignored, regenerable):
    `data/processed/clock_network/coverage_<ds>_<stamp>_f<floor>/`.
    Record: `records/<date>_type_mapper-clock-bodyid-coverage-<stamp>/`.

Backend / versions
    `coana.FindNeuronConnection` (Connection > Network tab), datasets pinned in
    `ABBREV`; both floors asked of every volume. Figure style: the lab's
    SWARM_BAR_PLOT_SPEC via `analysis/_symmetry_swarm.py` (Arial, editable SVG
    text, axes-area sizing, no grid, top/right spines hidden); the series are
    the three volumes in their brain-mesh hues, imported from `04`.

Gates
    map re-pivots (242/245/198, 685 unique); resolved source == the volume's
    population; the bodyId export carries all three metric columns; every row
    of a run weighs >= its floor; endpoints inside the roster and labels inside
    the 21; conditioned >= plain row-wise and a post's conditioned shares sum
    to <= 1; coverage <= roster and floor coverage <= pre-floor coverage per
    type; both figures written as PNG and SVG.
"""
import argparse
import importlib.util
import math
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import _symmetry_swarm as sw  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

#: dataset -> run abbrev. The floor is a parameter, not a per-volume constant:
#: both volumes and the pre-floor are asked of every dataset.
ABBREV = {"flywire_FAFB_v783": "fafb_v783", "male-cns:v1.0": "mcns_v1_0",
          "banc_v888": "banc_v888"}
DS_LABEL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
            "banc_v888": "BANC"}
ORDER = ["flywire_FAFB_v783", "male-cns:v1.0", "banc_v888"]
FLOORS = {"pre": 1, "post": 3}
#: The article's plate order (the same list `66`/`69` hardcode for their pages).
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]
#: The volumes' theme hues = 04's brain-mesh colours, imported not retyped, so
#: a volume is the same colour here as in every skeleton figure and heatmap.
_spec = importlib.util.spec_from_file_location(
    "theme04", Path(__file__).with_name("04_export_clock_profiles.py"))
_p04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p04)
THEME_HEX = dict(_p04.BRAIN_MESH_HEX)
FIGURES = cs.DELIVERABLE / "figures"
#: The lab's plotting spec, recorded as the style source of both figures.
SPEC_PATH = ("/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/"
             "SWARM_BAR_PLOT_SPEC.md")


# --------------------------------------------------------------------------- #
# Runs + tables
# --------------------------------------------------------------------------- #
def run_bodyid(dataset_key, expected, stamp, floor, log):
    """One volume's bodyId-level direct clock>clock table at one floor."""
    saveas = (cs.PROCESSED_RUNS / f"coverage_{ABBREV[dataset_key]}_{stamp}"
              f"_f{floor}")
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(cs.CLOCK_TYPES),
        "targetNeurons": list(cs.CLOCK_TYPES),
        "custom_mapping_file": str(cs.LABEL_MAP),
        "output_dir": str(cs.PROCESSED_RUNS),
        "saveas": str(saveas),
        "min_synapse_num": floor,
        "min_ratio": 0.0, "min_traversal_probability": 0.0,
        "search_columns": "auto", "network_layout": "distributed",
        "use_cache": True, "cache_only": False, "force_API_fetching": False,
        "edgeN_limit": 500, "output_format": "csv",
        "skip_bodyId": False,              # <-- the bodyId pass
        "drop_untyped": True, "custom_source_name": "clock_21types_cov",
        "separate_hemispheres": False, "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[74] {dataset_key} floor {floor} -> {saveas.name}")
    fc = coana.FindNeuronConnection(**kept)
    fc.InitializeNeuronInfo()
    src = getattr(fc, "source_df", None)
    if src is None or len(src) != expected:
        cs.fail(f"{dataset_key} floor {floor}: resolved source="
                f"{0 if src is None else len(src)}, expected {expected}")
    fc.FindNetwork()
    cands = sorted(saveas.rglob("connection_info_bodyId.csv"),
                   key=lambda p: (0 if "data_details" in p.parts else 1, str(p)))
    if not cands:
        cs.fail(f"{dataset_key} floor {floor}: no connection_info_bodyId.csv "
                f"under {saveas}")
    attrs = saveas / "all_attributes.json"
    census = {}
    if attrs.is_file():
        import json as _json
        doc = _json.loads(attrs.read_text(encoding="utf-8"))
        census = {"found": doc.get("autapses_found"),
                  "excluded": doc.get("autapses_excluded"),
                  "exclude_autapses": doc.get("exclude_autapses", True)}
    t = pd.read_csv(cands[0], dtype={"bodyId_pre": str, "bodyId_post": str})
    for col in ("weight", "connection_ratio", "connection_ratio_adj"):
        if col not in t.columns:
            cs.fail(f"{dataset_key} floor {floor}: {cands[0].name} lacks "
                    f"{col!r} (the bodyId export needs DROCAT c868dd3)")
    t["weight"] = pd.to_numeric(t["weight"], errors="raise")
    for col in ("connection_ratio", "connection_ratio_adj"):
        t[col] = pd.to_numeric(t[col], errors="raise")
    if int(t["weight"].min()) < floor:
        cs.fail(f"{dataset_key} floor {floor}: a bodyId pair weighs "
                f"{int(t['weight'].min())} — the floor is not pair-level")
    return t, cands[0], dropped, census


def pair_frame(t, roster, dataset_key, floor, log):
    """Gate the run's bodyId table and reduce it to the published columns."""
    known = set().union(*roster.values())
    seen = set(t["bodyId_pre"]) | set(t["bodyId_post"])
    if seen - known:
        cs.fail(f"{dataset_key} floor {floor}: {len(seen - known)} endpoint "
                f"bodyIds outside the mapper roster, e.g. "
                f"{sorted(seen - known)[:3]}")
    labels = set(t["type_pre"]) | set(t["type_post"])
    if labels - set(TYPE_ORDER):
        cs.fail(f"{dataset_key} floor {floor}: labels outside the 21: "
                f"{sorted(labels - set(TYPE_ORDER))[:5]}")
    bad = t[t["connection_ratio_adj"] < t["connection_ratio"] - 1e-9]
    if len(bad):
        cs.fail(f"{dataset_key} floor {floor}: {len(bad)} rows where the "
                f"conditioned share is below the threshold-free one")
    per_post = t.groupby("bodyId_post")["connection_ratio_adj"].sum()
    if float(per_post.max()) > 1.0 + 1e-6:
        cs.fail(f"{dataset_key} floor {floor}: a post's adjusted shares sum to "
                f"{float(per_post.max()):.4f} > 1")
    out = pd.DataFrame({
        "bodyId_pre": t["bodyId_pre"], "instance_pre": t["instance_pre"],
        "type_pre": t["type_pre"],
        "bodyId_post": t["bodyId_post"], "instance_post": t["instance_post"],
        "type_post": t["type_post"],
        "weight": t["weight"].astype(int),
        "connection_ratio": t["connection_ratio"],
        "connection_ratio_adj": t["connection_ratio_adj"],
        "is_autapse": (t["bodyId_pre"] == t["bodyId_post"]).astype(int),
    })
    out = out.sort_values(["weight", "bodyId_pre", "bodyId_post"],
                          ascending=[False, True, True]).reset_index(drop=True)
    log(f"[74]   {DS_LABEL[dataset_key]} f{floor}: {len(out)} pairs, "
        f"{len(seen)} neurons involved, {int(out['is_autapse'].sum())} "
        f"autapses, weight {int(out['weight'].min())}.."
        f"{int(out['weight'].max())}")
    return out


def coverage_rows(pairs, roster, dataset_key, floor):
    """Per type: how many of its own neurons act as source / target / either."""
    rows = []
    cross = pairs[pairs["bodyId_pre"] != pairs["bodyId_post"]]
    for typ in TYPE_ORDER:
        members = set(roster[typ])
        src = set(pairs.loc[pairs["type_pre"] == typ, "bodyId_pre"])
        tgt = set(pairs.loc[pairs["type_post"] == typ, "bodyId_post"])
        src_x = set(cross.loc[cross["type_pre"] == typ, "bodyId_pre"])
        tgt_x = set(cross.loc[cross["type_post"] == typ, "bodyId_post"])
        if not (src | tgt) <= members:
            cs.fail(f"{dataset_key} floor {floor} {typ}: neurons labelled to "
                    f"it that are not its roster members")
        touching = pairs[(pairs["type_pre"] == typ) | (pairs["type_post"] == typ)]
        rows.append({
            "dataset": dataset_key, "floor": floor, "type": typ,
            "neurons": len(members),
            "bodyids_as_source": len(src), "bodyids_as_target": len(tgt),
            "bodyids_either": len(src | tgt),
            "bodyids_either_excl_autapse": len(src_x | tgt_x),
            "coverage_either": len(src | tgt) / len(members),
            "coverage_either_excl_autapse": len(src_x | tgt_x) / len(members),
            "pairs": len(touching),
            "pair_synapses": int(touching["weight"].sum()),
        })
    return rows


def summarize(pairs, roster, dataset_key, floor, cov):
    """One volume x floor: pool coverage and the pair-strength census."""
    seen = set(pairs["bodyId_pre"]) | set(pairs["bodyId_post"])
    cross = pairs[pairs["bodyId_pre"] != pairs["bodyId_post"]]
    pool = len(set().union(*roster.values()))
    w = pairs["weight"]
    mean, ci = _ci95(w)
    adj_mean, adj_ci = _ci95(pairs["connection_ratio_adj"])
    return {
        "dataset": dataset_key, "floor": floor, "neurons": pool,
        "neurons_involved": len(seen),
        "coverage": len(seen) / pool,
        "neurons_involved_excl_autapse": len(set(cross["bodyId_pre"])
                                             | set(cross["bodyId_post"])),
        "types_without_any_involved_neuron": sum(
            1 for r in cov if r["bodyids_either"] == 0),
        "types_not_fully_covered": sum(
            1 for r in cov if r["bodyids_either"] < r["neurons"]),
        "pairs": len(pairs), "autapses": int(pairs["is_autapse"].sum()),
        "pair_synapses": int(w.sum()),
        "mean_pair_weight": mean, "mean_pair_weight_ci95": ci,
        "median_pair_weight": float(w.median()), "max_pair_weight": int(w.max()),
        "mean_connection_ratio": float(pairs["connection_ratio"].mean()),
        "mean_connection_ratio_adj": adj_mean,
        "mean_connection_ratio_adj_ci95": adj_ci,
        "median_connection_ratio_adj": float(
            pairs["connection_ratio_adj"].median()),
    }


def _ci95(values):
    """Mean and its 95% t interval over the pool of pairs."""
    v = np.asarray(values, dtype=float)
    n = len(v)
    if n < 2:
        return float(v.mean()), 0.0
    try:
        from scipy import stats
        crit = float(stats.t.ppf(0.975, n - 1))
    except Exception:
        crit = 1.96
    return float(v.mean()), crit * float(np.std(v, ddof=1) / math.sqrt(n))


# --------------------------------------------------------------------------- #
# Figures (lab SWARM_BAR_PLOT_SPEC: axes-area sizing, editable SVG text)
# --------------------------------------------------------------------------- #
def _pair_of_axes(axes_w, axes_h, gap=0.8, left=0.62, bottom=0.62, top=0.42,
                  right=0.62):
    """Two side-by-side axes whose DATA regions are exactly axes_w x axes_h."""
    fig_w = left + 2 * axes_w + gap + right
    fig_h = bottom + axes_h + top
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(fig_w, fig_h))
    fig.subplots_adjust(left=left / fig_w, right=1 - right / fig_w,
                        bottom=bottom / fig_h, top=1 - top / fig_h,
                        wspace=gap / axes_w)
    return fig, (ax_a, ax_b)


def _rgba(hex_str, alpha):
    v = str(hex_str).lstrip("#")
    rgb = (int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(rgb) + (alpha,)


def _bare(ax):
    """The spec's frame: top/right spines gone, no grid anywhere."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(0.8)
    ax.xaxis.grid(False)
    ax.yaxis.grid(False)
    ax.tick_params(length=3, labelsize=8)


def figure_coverage(cov, out_dir, log):
    """One row per type x 3 volumes: pre-floor and floor coverage, one panel each."""
    by = {}
    for r in cov:
        by.setdefault((r["dataset"], r["floor"]), {})[r["type"]] = r
    groups = [ds for ds in ORDER if (ds, FLOORS["pre"]) in by]
    axes_h = 3.05 * len(TYPE_ORDER) / 21.0
    # keep the axes top at the 21-type fraction so the fixed figure-title
    # band never collides with the panel titles on a taller list
    top = 0.103 * (0.62 + axes_h) / 0.897
    fig, (ax_pre, ax_post) = _pair_of_axes(3.35, axes_h, left=0.55,
                                          right=1.85, top=top)
    y = np.arange(len(TYPE_ORDER), dtype=float)
    height = 0.26
    for ax, floor in ((ax_pre, FLOORS["pre"]), (ax_post, FLOORS["post"])):
        for k, ds in enumerate(groups):
            frac = [by[(ds, floor)][t]["coverage_either"] * 100.0
                    for t in TYPE_ORDER]
            ax.barh(y - (k - 1) * height, frac, height=height,
                    color=_rgba(THEME_HEX[DS_LABEL[ds]], 0.6),
                    edgecolor=THEME_HEX[DS_LABEL[ds]], linewidth=0.8,
                    label=DS_LABEL[ds], zorder=3)
        ax.set_xlim(0, 103)
        ax.set_ylim(len(TYPE_ORDER) - 0.5, -0.6)
        ax.set_yticks([])
        ax.set_xlabel("bodyIds with >=1 intra-clock connection (%)", fontsize=8)
        ax.set_title("pre-floor (every direct edge)"
                     if floor == FLOORS["pre"]
                     else "article floor (synapses >= 3)", fontsize=9)
        _bare(ax)
    ax_post.yaxis.tick_right()
    ax_post.yaxis.set_ticks_position("right")
    ax_post.set_yticks(y)
    ax_post.set_yticklabels(TYPE_ORDER, fontsize=8)
    ax_post.tick_params(axis="y", length=0)
    fig.legend(*ax_pre.get_legend_handles_labels(), loc="lower right",
               fontsize=8, frameon=False, ncols=3, title="volume",
               title_fontsize=8)
    fig.text(0.012, 0.985, "BodyId coverage per clock type, before and after "
             "the synapse floor", fontsize=10, va="top")
    fig.text(0.012, 0.952, "bar = share of the type's own neurons in that "
             "volume that send or receive >=1 clock connection (autapses "
             f"included; {len(TYPE_ORDER)} types in plate order)",
             fontsize=7.5, va="top", color="#444444")
    return _export(fig, out_dir / "clock_bodyid_coverage_by_type", log)


def figure_strength(pairs, out_dir, log):
    """Mean pair strength per volume, with every type-pair mean swarmed."""
    from matplotlib.ticker import FixedFormatter, FixedLocator
    ds_list = [d for d in ORDER if d in pairs]
    fig, (ax_w, ax_r) = _pair_of_axes(2.9, 2.6, left=0.72, right=0.34)
    # Log axes with named ticks: a decade-only tick set leaves the reader
    # guessing where 3 synapses or 1% sits.
    panels = ((ax_w, "weight", "synapses per bodyId pair",
               [3, 10, 30, 100], ["3", "10", "30", "100"]),
              (ax_r, "connection_ratio_adj",
               "adjusted connection ratio (% of the post's input at >=3)",
               [0.003, 0.01, 0.03, 0.1], ["0.3%", "1%", "3%", "10%"]))
    census = {}
    for ax, col, ylab, ticks, tick_labels in panels:
        pos, means, cis, lo, hi = [], [], [], [], []
        for k, ds in enumerate(ds_list):
            p = pairs[ds]
            mean, ci = _ci95(p[col])
            gv = p.groupby(["type_pre", "type_post"])[col].mean().to_numpy(
                dtype=float)
            yy = np.log10(np.clip(gv, 1e-6, None))
            off = sw.beeswarm_offsets(gv, yy, 0.06)
            span = float(np.max(np.abs(off))) or 1.0
            xs = k + off / span * 0.30
            ax.scatter(xs, gv, s=10,
                       facecolor=_rgba(THEME_HEX[DS_LABEL[ds]], 0.6),
                       edgecolor=THEME_HEX[DS_LABEL[ds]], linewidth=0.5,
                       zorder=3)
            pos.append(k)
            means.append(mean)
            cis.append(ci)
            lo.append(float(gv.min()))
            hi.append(float(gv.max()))
            census[f"{DS_LABEL[ds]} {col}"] = {"mean": round(mean, 6),
                                               "ci95": round(ci, 6),
                                               "type_pairs": int(len(gv))}
        ax.hlines(means, np.array(pos) - 0.14, np.array(pos) + 0.14,
                  color="#222222", linewidth=1.8, zorder=5)
        ax.errorbar(pos, means, yerr=cis, fmt="none", ecolor="#222222",
                    elinewidth=1.1, capsize=4, zorder=4)
        ax.set_xticks(pos)
        ax.set_xticklabels([DS_LABEL[ds] for ds in ds_list], fontsize=9)
        ax.set_xlim(-0.55, len(ds_list) - 0.45)
        ax.set_yscale("log")
        ax.set_ylim(min(lo) * 0.72, max(hi) * 1.4)
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FixedFormatter(tick_labels))
        ax.yaxis.set_minor_locator(FixedLocator([]))
        ax.set_ylabel(ylab, fontsize=8)
        _bare(ax)
    fig.text(0.012, 0.985, "Average bodyId-pair strength at the >=3 floor",
             fontsize=10, va="top")
    fig.text(0.012, 0.952, "swarm = one mean per type-pair inside the volume; "
             "bar and whiskers = the arithmetic mean over all its bodyId pairs "
             "with a 95% t interval (both y axes log)", fontsize=7.5,
             va="top", color="#444444")
    paths = _export(fig, out_dir / "clock_bodyid_pair_strength", log)
    paths["census"] = census
    return paths


def _export(fig, stem, log):
    """PNG at 300 dpi + editable SVG, transparent, cropped to the content."""
    png, svg = stem.with_suffix(".png"), stem.with_suffix(".svg")
    for p, kwargs in ((png, {"dpi": 300}), (svg, {})):
        fig.savefig(p, transparent=True, bbox_inches="tight", pad_inches=0.1,
                    **kwargs)
        if not (p.is_file() and p.stat().st_size > 20_000):
            cs.fail(f"{p.name}: export missing or too small "
                    f"({p.stat().st_size if p.is_file() else 0} B)")
    log(f"[74]   figure: {png.name} + {svg.name}")
    plt.close(fig)
    return {"png": str(png.relative_to(be.PROJECT)),
            "svg": str(svg.relative_to(be.PROJECT)),
            "png_bytes": png.stat().st_size, "svg_bytes": svg.stat().st_size}


def draw(pairs, cov, log):
    """Both figures from the pair tables and the coverage rows."""
    rows = cov.to_dict("records") if isinstance(cov, pd.DataFrame) else cov
    return {"coverage": figure_coverage(rows, FIGURES, log),
            "strength": figure_strength(pairs, FIGURES, log)}


def read_back(want):
    """Rebuild the figure inputs from the tracked tables (no re-scoring)."""
    pairs = {}
    for ds in want:
        p = cs.TABLES / f"15_bodyid_pair_edges_{ABBREV[ds]}.csv"
        if not p.is_file():
            cs.fail(f"--figure-only needs {p.name}; run 74 without the flag "
                    f"first")
        pairs[ds] = pd.read_csv(p, dtype={"bodyId_pre": str,
                                          "bodyId_post": str})
    f = cs.TABLES / "14_bodyid_coverage_per_type.csv"
    if not f.is_file():
        cs.fail(f"--figure-only needs {f.name}")
    return pairs, pd.read_csv(f)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="74 bodyId coverage + strength")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--figure-only", action="store_true",
                    help="redraw both figures from the tracked tables, no runs")
    args = ap.parse_args()

    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[74] bodyId coverage and pair strength — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp} floors={FLOORS}")
    cs.ensure_dirs()
    FIGURES.mkdir(parents=True, exist_ok=True)
    _labels, per_ds, counts = cs.gate_label_map(log=log)
    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]

    if args.figure_only:
        pairs, cov = read_back(want)
        draw(pairs, cov, log)
        log("[74] figure-only: both pages redrawn from the tracked tables")
        return

    cov_rows, summaries, pair_tables, runs, dropped_all = [], [], {}, [], {}
    for ds in want:
        roster = per_ds[ds]
        for _name, floor in FLOORS.items():
            t, path, dropped, census = run_bodyid(ds, counts[ds], args.stamp,
                                                  floor, log)
            if dropped:
                dropped_all[f"{DS_LABEL[ds]}_f{floor}"] = sorted(dropped)
            pairs = pair_frame(t, roster, ds, floor, log)
            cov = coverage_rows(pairs, roster, ds, floor)
            cov_rows += cov
            summaries.append(summarize(pairs, roster, ds, floor, cov))
            if "excluded" not in census:
                cs.fail(f"{ds} floor {floor}: the run has no autapse census "
                        f"(DROCAT 537bfc65)")
            runs.append({"dataset": ds, "floor": floor, "pairs": len(pairs),
                         "autapses_excluded": census.get("excluded"),
                         "run_folder": str(path.parent.parent
                                           .relative_to(be.PROJECT))})
            if floor == FLOORS["post"]:
                pair_tables[ds] = pairs
                cs.write_deliverable(f"15_bodyid_pair_edges_{ABBREV[ds]}.csv",
                                     pairs)

    cov_frame = pd.DataFrame(cov_rows)
    #: A stricter floor can retire a neuron but never recruit one.
    either = {(r["dataset"], r["type"], r["floor"]): r["bodyids_either"]
              for r in cov_rows}
    for ds in want:
        for typ in TYPE_ORDER:
            if (ds, typ, FLOORS["post"]) in either and (
                    either[(ds, typ, FLOORS["post"])]
                    > either[(ds, typ, FLOORS["pre"])]):
                cs.fail(f"{ds} {typ}: covered at the floor "
                        f"({either[(ds, typ, FLOORS['post'])]}) exceeds "
                        f"pre-floor ({either[(ds, typ, FLOORS['pre'])]})")
    if (cov_frame["bodyids_either"] > cov_frame["neurons"]).any():
        cs.fail("a type's coverage exceeds its own roster")
    cs.write_deliverable("14_bodyid_coverage_per_type.csv", cov_frame)
    cs.write_deliverable("14_bodyid_coverage_summary.csv",
                         pd.DataFrame(summaries))
    fig_paths = draw(pair_tables, cov_frame, log)

    post = [r for r in summaries if r["floor"] == FLOORS["post"]]
    pre = [r for r in summaries if r["floor"] == FLOORS["pre"]]

    def fmt(r):
        return (f"{DS_LABEL[r['dataset']]} {r['neurons_involved']}/"
                f"{r['neurons']} ({r['coverage'] * 100:.1f}%) over "
                f"{r['pairs']} pairs, mean {r['mean_pair_weight']:.1f} +/- "
                f"{r['mean_pair_weight_ci95']:.1f} synapses, mean adj share "
                f"{r['mean_connection_ratio_adj'] * 100:.2f}%")

    manifest = {
        "script": "analysis/74_clock_bodyid_coverage.py",
        "support": "analysis/_clock_network_support.py + "
                   "analysis/_symmetry_swarm.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork at skip_bodyId=False, source=target=the 21 "
                   "settled clock labels via 53's LabelMapper, run per volume "
                   "at min_synapse_num 1 (pre) and 3 (floor)",
        "operation": "74 — per-type bodyId coverage at both floors, and the "
                     "bodyId-pair synapse count with the plain and "
                     "floor-conditioned connection ratio",
        "stamp": args.stamp,
        "floors": FLOORS,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "backend_requirement": "connection_ratio_adj on "
                               "data_details/connection_info_bodyId.csv — "
                               "DROCAT c868dd3 (FindNetwork attached it only "
                               "to the type table before)",
        "runs": runs,
        "coverage": {"per_type_rows": len(cov_frame),
                     "by_dataset_floor": {
                         f"{DS_LABEL[r['dataset']]} f{r['floor']}": {
                             "neurons": r["neurons"],
                             "neurons_involved": r["neurons_involved"],
                             "coverage": round(r["coverage"], 4),
                             "neurons_involved_excl_autapse":
                                 r["neurons_involved_excl_autapse"],
                             "pairs": r["pairs"],
                             "autapses": r["autapses"],
                             "mean_pair_weight": round(r["mean_pair_weight"], 3),
                             "mean_pair_weight_ci95":
                                 round(r["mean_pair_weight_ci95"], 3),
                             "mean_connection_ratio_adj":
                                 round(r["mean_connection_ratio_adj"], 6),
                             "types_not_fully_covered":
                                 r["types_not_fully_covered"],
                             "types_without_any_involved_neuron":
                                 r["types_without_any_involved_neuron"]}
                         for r in summaries}},
        "figures": fig_paths,
        "figure_style": {"spec": SPEC_PATH, "font": "Arial",
                         "svg_text": "editable (svg.fonttype='none')",
                         "spines": "top/right hidden, no grid",
                         "sizing": "axes-area, per the spec",
                         "series_colours": THEME_HEX,
                         "centre_statistic": "arithmetic mean over pairs, "
                                             "95% t interval",
                         "swarm_unit": "mean per type-pair inside the volume"},
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "per run: resolved source == the volume's population",
            "the bodyId export carries weight + connection_ratio + "
            "connection_ratio_adj (needs DROCAT c868dd3)",
            "every row of a run weighs >= its floor, so the floor threshold is "
            "pair-level and the pre-floor pair set is a superset",
            "every endpoint bodyId is in the roster; every label is one of 21",
            "conditioned >= plain row-wise, and a post's conditioned shares "
            "sum to <= 1",
            "coverage <= roster per type, and floor coverage <= pre-floor "
            "coverage per type",
            "both figures written as PNG and SVG above 20 KB",
        ],
    }
    record_md = [
        f"# 74 — bodyId coverage and bodyId-pair strength  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which of each clock type's neurons actually carry an "
        "intra-clock connection before and after the >=3-synapse floor, and "
        "how strong is a connected bodyId pair — in synapses, and as a share "
        "of the posts' own incoming input?",
        "",
        "**Script.** `analysis/74_clock_bodyid_coverage.py` (support: "
        "`_clock_network_support.py` + `_symmetry_swarm.py`).",
        "**Backend.** Connection > Network at `skip_bodyId=False`, source = "
        "target = the 21 settled clock labels through `53`'s LabelMapper, "
        "direct edges only; every volume run twice, `min_synapse_num` 1 "
        "(pre-floor) and 3 (the article floor).",
        "**Datasets/versions.** " + ", ".join(want) + ".",
        "",
        "**Backend gap closed first.** `FindNetwork` attached "
        "`connection_ratio_adj` to the type table only, so "
        "`connection_info_bodyId.csv` carried just the threshold-free F9 share "
        "while `FindAllPaths` already published the conditioned one at bodyId "
        "level. DROCAT `c868dd3` mirrors that call for the network export. "
        "The gate on the column's presence means a backend regression fails "
        "here rather than silently publishing the plain share as the >=3 one.",
        "",
        "**Coverage at the floor.** " + "; ".join(fmt(r) for r in post) + ".",
        "**Coverage before the floor.** " + "; ".join(fmt(r) for r in pre) + ".",
        "",
        "**Reading the pair.** The floor applies to the BODY ID PAIR, not the "
        "type-edge (measured: no run has a pair below its own threshold), so "
        "the pre-floor pair set is a strict superset and the two coverages are "
        "one count at two floors. `connection_ratio` divides by the post's "
        "whole incoming mass; `connection_ratio_adj` divides by the mass it "
        "receives at or above the floor — which is why BANC's two columns "
        "agree (its release is itself 3-floored) while FAFB and male-CNS "
        "differ. DROCAT excludes bodyId autapses by default (`537bfc65`) and "
        "records the census; this run's tables carry none (BANC's 174 rows / "
        "2,360 synapses are dropped upstream), so the with/without columns "
        "coincide.",
        "",
        "**Figures.** "
        "`clock_bodyid_coverage_by_type.{png,svg}` — 21 types x the 3 volumes "
        "in their brain-mesh hues, pre-floor and floor panels side by side, "
        "plate order top to bottom. "
        "`clock_bodyid_pair_strength.{png,svg}` — mean pair synapses and mean "
        "adjusted share per volume, every type-pair mean swarmed behind the "
        "centre bar, whiskers = 95% t interval over the volume's pairs. Both "
        f"follow the lab's SWARM_BAR_PLOT_SPEC (`{SPEC_PATH}`): Arial, "
        "editable SVG text, axes-area sizing, no grid, top/right spines "
        "hidden, transparent 300 dpi PNG.",
        "",
        "**Deliverables.** `14_bodyid_coverage_per_type.csv` "
        f"({len(cov_frame)} rows = {len(TYPE_ORDER)} types x {len(want)} "
        "volumes x 2 floors), `14_bodyid_coverage_summary.csv` "
        f"({len(summaries)} rows), `15_bodyid_pair_edges_<ds>.csv` ("
        + ", ".join(f"{DS_LABEL[ds]} {len(p)} pairs"
                    for ds, p in pair_tables.items())
        + "), and the four figure files.",
        "**Run bulk.** "
        "`data/processed/clock_network/coverage_<ds>_<stamp>_f<floor>/` "
        "(ignored, regenerable). The pre-floor pair tables stay in the bulk — "
        "only their coverage counts are published.",
        "**Next.** `--figure-only` redraws both pages from the tracked tables "
        "without re-scoring. The per-pair mass the floor retires is in the "
        "bulk pre-floor tables; `65`'s transmitter consistency and `69`'s "
        "hemisphere split are the other two readings of the same edges.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-bodyid-coverage-{args.stamp}",
                             manifest, record_md_lines=record_md,
                             dropped_kwargs=dropped_all or None)
    log(f"[74] record: {record}")
    if dropped_all:
        log(f"[74] NOTE backend kwargs dropped on this head: {dropped_all}")
    log("[74] ALL GATES GREEN")


if __name__ == "__main__":
    main()
