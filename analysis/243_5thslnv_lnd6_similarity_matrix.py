#!/usr/bin/env python
"""243 — the 4x4 connectivity similarity matrix of MCNS `5thsLNv_LNd6`, and a
shared-partners-stripped version, within male-CNS.

Question
    The male-CNS native type `5thsLNv_LNd6` carries four neurons the mapper
    double-claims for `5th-LNv` and `LNd_CRY+_ITP+`.  The curation settled
    12254 + 13531 -> `5th-LNv` and 11901 + 14633 -> `LNd_CRY+_ITP+`: the two L
    neurons (13531, 14633) are separated by morphology (visual review), the two
    R neurons (12254, 11901) by cross-hemisphere connectivity.  The user asks
    for (1) the 4x4 connectivity similarity matrix of the four neurons exactly
    as the UI's Similarity > Connectivity > Comparison lane produces it, and
    (2) a version of that matrix with all shared partners stripped, within the
    MCNS — to see whether removing the common partner core sharpens the R-side
    type separation.

Method
    Part 1 is a direct run of DROCAT's `ConnectivityProfileComparer.run()`
    (the `connectivity_profiling` tool key) at the UI defaults: query
    `5thsLNv_LNd6`, dataset `male-cns:v1.0`, aggregation_level='bodyid' (the
    four individual neurons are the rows), top_k=25, top_m=5,
    min_synapse_threshold=3, direction='both'.  It writes the five metrics
    (jaccard, weighted_jaccard, cosine, rank_corr, rank_corr_union) x three
    directions (overall, upstream, downstream) as 4x4 matrices, the individual
    profiles, interactive heatmaps and a report.  The run folder lands under
    `data/raw/profiling/` (append-only, §3).

    The lane's feature unit is the partner TYPE: each profile maps an MCNS
    native partner type to its summed synapse weight (top_k=25 partner bodyIds
    per direction, dynamically expanded to >=top_m=5 types, then aggregated by
    type).  "Within the MCNS" = the intra-dataset comparison whose partner
    space is male-CNS's own type table (auto type mapping has no effect intra
    dataset).

    Part 2 strips, per direction, the union of the two within-side shared
    cores: the partner types shared by the two L neurons (13531 ∩ 14633) plus
    those shared by the two R neurons (12254 ∩ 11901).  Upstream shared uses the
    upstream key sets, downstream the downstream key sets, overall the
    up-and-down unions.  That union is removed from every profile, leaving only
    partners that differentiate the two types on each side; ranks are rebuilt
    with DROCAT's `compute_ranks`, and the matrices are re-scored by the SAME
    `ConnectivityProfileComparer._compute_similarity_matrices` the UI uses —
    no metric is reimplemented here.  A reconstruction gate first proves that
    profiles rebuilt from the run's JSONs via `ConnectivityProfile.from_dict`
    reproduce the UI's 15 matrices cell-for-cell.

Inputs
    user_data/mcns_double_claimed_assignments.csv  (the four pairing rows)
    DROCAT cache/male-cns_v1_0 (read by the profiler)
    the run's own profiles/individual/*_profile.json (for the stripped pass)

Outputs
    data/raw/profiling/profiling_5thsLNv_LNd6_<stamp>/   (the UI run, append-only)
    data/profiling_and_comparison/figures/5thslnv_lnd6_similarity_matrix/
      stripped_similarity_<metric>_<direction>.csv  (15)
      shared_partner_types.csv, strip_counts.csv, separation_summary.csv
      similarity_matrix_unstripped.{png,svg}
      similarity_matrix_stripped.{png,svg}
      README.md
    records/<date>_type_mapper-5thslnv-lnd6-similarity-matrix/
      record.md, provenance.json, run_manifest.json

Gates
    curation ids/letters equal the settlement; run parameters equal the UI
    defaults; 15 bodyId matrices and 4 individual profiles exist with the four
    expected bodyIds and native type; the from_dict reconstruction equals the
    UI matrices (atol 1e-9); stripped matrices have unit diagonal and are
    symmetric; figure PNG/SVG size floors; output digests.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.profile_comparator import ConnectivityProfileComparer  # noqa: E402
from comparison.connectivity_profiler import (  # noqa: E402
    ConnectivityProfile, compute_ranks)

DATASET = "male-cns:v1.0"
SAFE = "male-cns_v1_0"
QUERY = "5thsLNv_LNd6"
TOP_K, TOP_M, MIN_SYN, DIRECTION = 25, 5, 3, "both"
METRICS = ("jaccard", "weighted_jaccard", "cosine", "rank_corr", "rank_corr_union")
DIRECTIONS = ("overall", "upstream", "downstream")
SCOPE_DIR = {"overall": "both", "upstream": "upstream", "downstream": "downstream"}

CURATION = be.USER_DATA / "mcns_double_claimed_assignments.csv"
RAW_PARENT = be.RAW / "profiling"
OUT = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "5thslnv_lnd6_similarity_matrix")

IDS = ("12254", "13531", "11901", "14633")
ASSIGNED = {"12254": "5th-LNv", "13531": "5th-LNv",
            "11901": "LNd_CRY+_ITP+", "14633": "LNd_CRY+_ITP+"}
SIDE = {"12254": "R", "13531": "L", "11901": "R", "14633": "L"}
L_IDS = ("13531", "14633")
R_IDS = ("12254", "11901")
# figure axis order: group by assigned type, L anchor first within each type
COLUMN_IDS = ("13531", "12254", "11901", "14633")
CURATED_PAIRS = (("13531", "12254"), ("11901", "14633"))
TYPE_COLOR = {"5th-LNv": "#ff7f0e", "LNd_CRY+_ITP+": "#ffb266"}
HEAT = "#1f77b4"
RANK_CMAP = "RdBu_r"


def fail(msg: str) -> None:
    raise SystemExit(f"[243] {msg}")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_curation() -> pd.DataFrame:
    d = pd.read_csv(CURATION, dtype=str)
    d = d[d.bodyId.isin(IDS)].copy()
    if set(d.bodyId) != set(IDS) or d.bodyId.duplicated().any():
        fail(f"curation rows {sorted(d.bodyId)} != {sorted(IDS)}")
    if dict(zip(d.bodyId, d.assigned_fafb_type)) != ASSIGNED:
        fail("curation assignment != the settlement")
    if set(d.evidence_kind) != {"pairing"}:
        fail("the four rows are not all pairing rows")
    return d


def run_ui() -> Path:
    RAW_PARENT.mkdir(parents=True, exist_ok=True)
    if "--reuse-run" in sys.argv:
        cands = [p for p in RAW_PARENT.glob(f"profiling_*{QUERY}_*") if p.is_dir()]
        if not cands:
            fail("--reuse-run: no existing profiling run folder")
        run = max(cands, key=lambda p: p.stat().st_mtime)
        comparer = ConnectivityProfileComparer(
            query=[QUERY], dataset=DATASET, aggregation_level="bodyid",
            top_k=TOP_K, top_m=TOP_M, min_synapse_threshold=MIN_SYN,
            direction=DIRECTION, output_dir=str(RAW_PARENT),
            generate_heatmaps=False, show_figures=False, verbose=False)
        print(f"[243] reuse-run: {run.name}")
        return run, comparer
    t0 = time.time()
    comparer = ConnectivityProfileComparer(
        query=[QUERY], dataset=DATASET, aggregation_level="bodyid",
        top_k=TOP_K, top_m=TOP_M, min_synapse_threshold=MIN_SYN,
        direction=DIRECTION, output_dir=str(RAW_PARENT),
        generate_heatmaps=True, show_figures=False, verbose=True,
        use_cache=True, ensure_cache_complete=False)
    result = comparer.run()
    run = None
    for key in ("output_path", "output_folder"):
        if isinstance(result, dict) and result.get(key):
            run = Path(result[key])
            break
    if run is None or not run.is_dir():
        cands = [p for p in RAW_PARENT.glob(f"profiling_*{QUERY}_*")
                 if p.is_dir() and p.stat().st_mtime >= t0 - 5]
        if not cands:
            fail("could not locate the UI run folder")
        run = max(cands, key=lambda p: p.stat().st_mtime)
    return run, comparer


def load_run(run: Path):
    params = json.loads((run / "parameters.json").read_text(encoding="utf-8"))
    for key, want in (("aggregation_level", "bodyid"), ("top_k", TOP_K),
                      ("top_m", TOP_M), ("min_synapse_threshold", MIN_SYN),
                      ("direction", DIRECTION)):
        if params.get(key) != want:
            fail(f"parameters.json[{key}]={params.get(key)!r} != {want!r}")
    if params.get("dataset") != DATASET:
        fail(f"parameters dataset {params.get('dataset')!r} != {DATASET}")

    res = run / "bodyid_level" / "results"
    ui = {}
    for metric in METRICS:
        for direction in DIRECTIONS:
            f = res / f"bodyid_similarity_{metric}_{direction}.csv"
            if not f.is_file():
                fail(f"missing UI matrix {f}")
            ui[(metric, direction)] = pd.read_csv(f, index_col=0)
    labels = list(ui[("jaccard", "overall")].index)
    if len(labels) != 4:
        fail(f"UI matrix has {len(labels)} rows, expected 4")
    bid_of = {lab: lab.split("_")[0] for lab in labels}
    if set(bid_of.values()) != set(IDS):
        fail(f"UI axes bodyIds {sorted(bid_of.values())} != {sorted(IDS)}")
    label_of = {v: k for k, v in bid_of.items()}

    prof_dir = run / "profiles" / "individual"
    profs = {}
    for f in sorted(prof_dir.glob("*_profile.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        bid = str(data["bodyId"])
        if bid in IDS:
            if data.get("neuron_type") != QUERY:
                fail(f"{bid}: profile neuron_type {data.get('neuron_type')!r}")
            clean = {k: v for k, v in data.items()
                     if k not in ("bodyId", "type", "instance")}
            clean.setdefault("neuron_id", data.get("type") or bid)
            profs[bid] = ConnectivityProfile.from_dict(clean)
    if set(profs) != set(IDS):
        fail(f"individual profiles {sorted(profs)} != {sorted(IDS)}")
    return params, ui, labels, bid_of, label_of, profs


def reconstruction_gate(comparer, ui, label_of, profs) -> None:
    by_label = {label_of[b]: profs[b] for b in IDS}
    saved_dir = comparer.direction
    comparer.direction = "both"
    recon = comparer._compute_similarity_matrices(by_label)
    comparer.direction = saved_dir
    for metric in METRICS:
        for direction in DIRECTIONS:
            a = recon[direction][metric]
            b = ui[(metric, direction)]
            a = a.loc[b.index, b.columns]
            if not np.allclose(a.to_numpy(float), b.to_numpy(float),
                               atol=1e-9, equal_nan=True):
                fail(f"reconstruction != UI matrix for {metric}/{direction}")


def strip_profiles(profs, drop_up, drop_down):
    out = {}
    for bid, p in profs.items():
        q = copy.copy(p)
        q.upstream_partners = {k: v for k, v in p.upstream_partners.items()
                               if k not in drop_up}
        q.downstream_partners = {k: v for k, v in p.downstream_partners.items()
                                 if k not in drop_down}
        q.upstream_ranks = compute_ranks(q.upstream_partners)
        q.downstream_ranks = compute_ranks(q.downstream_partners)
        q.total_upstream_weight = float(sum(q.upstream_partners.values()))
        q.total_downstream_weight = float(sum(q.downstream_partners.values()))
        q.actual_upstream_count = len(q.upstream_partners)
        q.actual_downstream_count = len(q.downstream_partners)
        q.unique_types_upstream = len(q.upstream_partners)
        q.unique_types_downstream = len(q.downstream_partners)
        out[bid] = q
    return out


def _keys(p, direction):
    if direction == "upstream":
        return set(p.upstream_partners)
    if direction == "downstream":
        return set(p.downstream_partners)
    return set(p.upstream_partners) | set(p.downstream_partners)


def shared_sets(profs):
    """Per direction: the L-pair shared core, the R-pair shared core, and their
    union (the set stripped from every profile before comparing)."""
    out = {}
    for direction in DIRECTIONS:
        ks = {b: _keys(p, direction) for b, p in profs.items()}
        l = ks[L_IDS[0]] & ks[L_IDS[1]]
        r = ks[R_IDS[0]] & ks[R_IDS[1]]
        out[direction] = {"L": l, "R": r, "strip": l | r}
    return out


def stripped_matrices(comparer, profs, label_of, shared):
    by_label = {label_of[b]: profs[b] for b in IDS}
    saved_dir = comparer.direction
    mats = {}
    for direction in DIRECTIONS:
        drop = shared[direction]["strip"]
        if direction == "upstream":
            stripped = strip_profiles(profs, drop, set())
        elif direction == "downstream":
            stripped = strip_profiles(profs, set(), drop)
        else:
            stripped = strip_profiles(profs, drop, drop)
        s_by_label = {label_of[b]: stripped[b] for b in IDS}
        comparer.direction = SCOPE_DIR[direction]
        m = comparer._compute_similarity_matrices(s_by_label)
        mats[direction] = m[direction]
        for metric in METRICS:
            mat = mats[direction][metric].to_numpy(float)
            if not np.allclose(np.diag(mat), 1.0, atol=1e-9):
                fail(f"stripped {metric}/{direction} diagonal != 1")
            if not np.allclose(mat, mat.T, atol=1e-9, equal_nan=True):
                fail(f"stripped {metric}/{direction} not symmetric")
    comparer.direction = saved_dir
    return mats


def write_tables(ui, mats, labels, bid_of, label_of, profs, shared):
    for metric in METRICS:
        for direction in DIRECTIONS:
            mats[direction][metric].to_csv(
                OUT / f"stripped_similarity_{metric}_{direction}.csv")

    rows = []
    for direction in DIRECTIONS:
        ss = shared[direction]
        for t in sorted(ss["strip"]):
            row = {"direction": direction, "partner_type": t,
                   "in_L_shared": t in ss["L"], "in_R_shared": t in ss["R"]}
            for bid in IDS:
                p = profs[bid]
                if direction == "upstream":
                    w = p.upstream_partners.get(t, 0.0)
                elif direction == "downstream":
                    w = p.downstream_partners.get(t, 0.0)
                else:
                    w = (p.upstream_partners.get(t, 0.0)
                         + p.downstream_partners.get(t, 0.0))
                row[f"w_{bid}"] = float(w)
            rows.append(row)
    pd.DataFrame(rows).to_csv(OUT / "shared_partner_types.csv", index=False)

    crows = []
    for direction in DIRECTIONS:
        for bid in IDS:
            p = profs[bid]
            if direction == "upstream":
                before, kept = set(p.upstream_partners), shared["upstream"]["strip"]
                wb = sum(p.upstream_partners.values())
                wk = sum(v for k, v in p.upstream_partners.items() if k in kept)
            elif direction == "downstream":
                before, kept = set(p.downstream_partners), shared["downstream"]["strip"]
                wb = sum(p.downstream_partners.values())
                wk = sum(v for k, v in p.downstream_partners.items() if k in kept)
            else:
                before = set(p.upstream_partners) | set(p.downstream_partners)
                kept = shared["overall"]["strip"]
                wb = sum(p.upstream_partners.values()) + sum(p.downstream_partners.values())
                wk = sum(v for k, v in p.upstream_partners.items() if k in kept) \
                    + sum(v for k, v in p.downstream_partners.items() if k in kept)
            crows.append({
                "direction": direction, "bodyId": bid,
                "n_types_before": len(before),
                "n_shared_stripped": len(before & kept),
                "n_types_after": len(before - kept),
                "weight_before": float(wb),
                "weight_stripped": float(wk),
                "weight_after": float(wb - wk),
            })
    counts = pd.DataFrame(crows)
    counts.to_csv(OUT / "strip_counts.csv", index=False)

    # separation: curated within-type pairs vs the four cross-type pairs
    cross = [("13531", "11901"), ("13531", "14633"),
             ("12254", "11901"), ("12254", "14633")]
    srows = []
    for metric in METRICS:
        for direction in DIRECTIONS:
            for tag, mat in (("unstripped", ui[(metric, direction)]),
                             ("stripped", mats[direction][metric])):
                def val(a, b):
                    return float(mat.loc[label_of[a], label_of[b]])
                within = float(np.mean([val(a, b) for a, b in CURATED_PAIRS]))
                crossm = float(np.mean([val(a, b) for a, b in cross]))
                srows.append({
                    "metric": metric, "direction": direction, "version": tag,
                    "within_type_mean": within, "cross_type_mean": crossm,
                    "separation": within - crossm,
                    "pair_13531_12254": val("13531", "12254"),
                    "pair_11901_14633": val("11901", "14633"),
                })
    sep = pd.DataFrame(srows)
    sep.to_csv(OUT / "separation_summary.csv", index=False)
    return counts, sep


def setup_mpl() -> None:
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7,
    })


def _cmap(metric):
    if metric in ("rank_corr", "rank_corr_union"):
        return plt.get_cmap(RANK_CMAP), -1.0, 1.0
    return mpl.colors.LinearSegmentedColormap.from_list("w_mcns", ["#ffffff", HEAT]), 0.0, 1.0


def draw_grid(get_mat, title, subtitle, png, svg, shared=None):
    """get_mat(metric, direction) -> 4x4 DataFrame in `labels` axis order."""
    setup_mpl()
    labels = get_mat.labels
    label_of = get_mat.label_of
    col_labels = [label_of[b] for b in COLUMN_IDS]
    short = [f"{b}" for b in COLUMN_IDS]
    pos = {lab: i for i, lab in enumerate(col_labels)}

    fig = plt.figure(figsize=(16.5, 10.6))
    gs = fig.add_gridspec(3, 5, left=0.065, right=0.985, top=0.845, bottom=0.115,
                          wspace=0.22, hspace=0.30)
    caxes = {}
    for ci, metric in enumerate(METRICS):
        cmap, vmin, vmax = _cmap(metric)
        for ri, direction in enumerate(DIRECTIONS):
            ax = fig.add_subplot(gs[ri, ci])
            mat = get_mat(metric, direction).loc[col_labels, col_labels]
            arr = mat.to_numpy(float)
            ax.pcolormesh(np.arange(5) - 0.5, np.arange(5) - 0.5, arr,
                          cmap=cmap, vmin=vmin, vmax=vmax, shading="flat",
                          edgecolors="none")
            ax.set_xlim(-0.5, 3.5)
            ax.set_ylim(3.5, -0.5)
            ax.set_aspect("equal")
            ax.set_xticks(range(4))
            ax.set_yticks(range(4))
            ax.set_xticklabels(short if ri == 2 else [""] * 4, fontsize=7.6)
            ax.set_yticklabels(short if ci == 0 else [""] * 4, fontsize=7.6)
            ax.tick_params(length=2)
            for s in ax.spines.values():
                s.set_visible(False)
            if ri == 0:
                ax.set_title(metric, fontsize=9.2, pad=6)
            if ci == 0:
                ax.set_ylabel(direction, fontsize=9.0, labelpad=8)
            for yi in range(4):
                for xi in range(4):
                    v = arr[yi, xi]
                    frac = (v - vmin) / (vmax - vmin)
                    txt = "1.00" if yi == xi else f"{v:.2f}"
                    ax.text(xi, yi, txt, ha="center", va="center", fontsize=6.8,
                            color="white" if frac > 0.6 else "#222222")
            # outline the curated same-type pairs (both symmetric cells)
            for a, b in CURATED_PAIRS:
                ia, ib = pos[label_of[a]], pos[label_of[b]]
                for (x, y) in ((ia, ib), (ib, ia)):
                    ax.add_patch(Rectangle((x - 0.5, y - 0.5), 1, 1, fill=False,
                                           edgecolor="#2ca02c", lw=1.3))
        # one stepped vector colourbar per metric column
        cax = fig.add_axes([0.065 + ci * 0.1855, 0.045, 0.155, 0.022])
        cax.set_xlim(0, 1)
        cax.set_ylim(0, 1)
        for i in range(20):
            cax.add_patch(Rectangle((i / 20, 0), 1 / 20, 1,
                                    facecolor=cmap((i + 0.5) / 20), edgecolor="none"))
        cax.add_patch(Rectangle((0, 0), 1, 1, fill=False, edgecolor="#333333", lw=0.5))
        cax.set_xticks([0, 0.5, 1.0])
        cax.set_xticklabels([f"{vmin:.0f}", f"{(vmin+vmax)/2:.1f}", f"{vmax:.0f}"],
                            fontsize=6.8)
        cax.set_yticks([])
        cax.tick_params(length=2)
        caxes[metric] = cax

    fig.suptitle(title, fontsize=13.5, y=0.965)
    fig.text(0.5, 0.905, subtitle, ha="center", va="top", fontsize=8.6, color="#333333")
    key = "   ".join(f"{b} · {SIDE[b]} · {ASSIGNED[b]}" for b in COLUMN_IDS)
    fig.text(0.5, 0.874, key, ha="center", va="top", fontsize=8.0, color="#444444")
    handles = [Patch(facecolor="none", edgecolor="#2ca02c", lw=1.3,
                     label="curated same-type pair (13531–12254, 11901–14633)")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.005),
               frameon=False, fontsize=7.8)
    fig.savefig(png, format="png", dpi=300, facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(svg, format="svg", facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return {"png_bytes": png.stat().st_size, "svg_bytes": svg.stat().st_size}


class MatGetter:
    def __init__(self, store, labels, label_of):
        self.store = store
        self.labels = labels
        self.label_of = label_of

    def __call__(self, metric, direction):
        return self.store[direction][metric]


def _per_pair_note(sep) -> str:
    s = sep[(sep.direction == "overall") & (sep.metric == "cosine")]
    u = s[s.version == "unstripped"].iloc[0]
    t = s[s.version == "stripped"].iloc[0]
    return (
        f"Per pair (overall cosine): the LNd cross-side pair 11901-14633 is "
        f"{u.pair_11901_14633:.2f} unstripped -> {t.pair_11901_14633:.2f} stripped, "
        f"while the 5th cross-side pair 13531-12254 is {u.pair_13531_12254:.2f} -> "
        f"{t.pair_13531_12254:.2f}. The stripped LNd match carries the separation; "
        "the 5th pair's residual is only a few partner types (strip_counts.csv), so "
        "its residual match is unstable and several cross-type cells are exactly 0. "
        "Read the aggregate separation with that per-pair asymmetry in mind.")


def write_readme(run, params, ui, mats, labels, label_of, profs, shared,
                 counts, sep, gate) -> None:
    s = sep[(sep.direction == "overall")]
    head = []
    for metric in ("jaccard", "weighted_jaccard", "cosine"):
        u = s[(s.metric == metric) & (s.version == "unstripped")].iloc[0]
        t = s[(s.metric == metric) & (s.version == "stripped")].iloc[0]
        head.append(f"| {metric} | {u.within_type_mean:.3f} / {u.cross_type_mean:.3f} "
                    f"| {u.separation:+.3f} | {t.within_type_mean:.3f} / "
                    f"{t.cross_type_mean:.3f} | {t.separation:+.3f} |")
    crows = []
    for direction in DIRECTIONS:
        c = counts[counts.direction == direction]
        ss = shared[direction]
        crows.append(f"| {direction} | {len(ss['L'])} | {len(ss['R'])} | "
                     f"{len(ss['strip'])} | "
                     + " | ".join(str(int(c[c.bodyId == b].n_types_after.iloc[0]))
                                  for b in COLUMN_IDS) + " |")
    up = counts[counts.direction == "upstream"]
    up_min, up_max = int(up.n_types_after.min()), int(up.n_types_after.max())
    up_14633 = int(up[up.bodyId == "14633"].n_types_after.iloc[0])
    lines = [
        "# The `5thsLNv_LNd6` 4x4 connectivity similarity matrix (MCNS)",
        "",
        "**Question.** The four male-CNS `5thsLNv_LNd6` neurons were settled "
        "12254+13531 -> `5th-LNv`, 11901+14633 -> `LNd_CRY+_ITP+`; the L pair by "
        "morphology, the R pair by connectivity. This page plots the 4x4 "
        "connectivity similarity matrix exactly as the UI's Similarity > "
        "Connectivity > Comparison lane produces it, and a version with all "
        "shared partners stripped, within the MCNS.",
        "",
        "**Lane.** `ConnectivityProfileComparer.run()`, query `5thsLNv_LNd6`, "
        f"dataset `{DATASET}`, aggregation_level='bodyid' (the four neurons are "
        f"the rows), top_k={TOP_K}, top_m={TOP_M}, min_synapse_threshold={MIN_SYN}, "
        "direction='both'. Five metrics (jaccard, weighted_jaccard, cosine, "
        "rank_corr, rank_corr_union) x three directions (overall, upstream, "
        "downstream). The UI run is "
        f"`{run.relative_to(be.PROJECT)}`.",
        "",
        "**Shared partners stripped.** The lane's feature unit is the partner "
        "**type** (MCNS native types; auto type mapping has no effect intra "
        "dataset, so the partner space is male-CNS's own = 'within the MCNS'). "
        "Per direction the strip set is the **union of the two within-side "
        "shared cores**: the partner types shared by the two L neurons "
        "(13531 ∩ 14633) plus those shared by the two R neurons (12254 ∩ 11901). "
        "That union is removed from every profile, leaving only partners that "
        "differentiate the two types on each side; ranks are rebuilt with "
        "DROCAT's `compute_ranks` and the matrices are re-scored by the same "
        "`ConnectivityProfileComparer._compute_similarity_matrices` the UI uses. "
        "No metric is reimplemented. A gate first proves the `from_dict` "
        "reconstruction reproduces the UI's 15 matrices cell-for-cell (atol 1e-9).",
        "",
        "## Shared partner types removed (L-pair shared ∪ R-pair shared)",
        "",
        "| direction | L-pair shared | R-pair shared | union stripped | "
        "residual types per neuron (13531 / 12254 / 11901 / 14633) |",
        "|---|---:|---:|---:|---|",
        *crows,
        "",
        "## Does stripping sharpen the type separation? (overall)",
        "",
        "`within` = mean of the two curated same-type pairs (13531-12254, "
        "11901-14633); `cross` = mean of the four cross-type pairs; "
        "`separation` = within - cross.",
        "",
        "| metric | unstripped within / cross | sep | stripped within / cross | sep |",
        "|---|---|---:|---|---:|",
        *head,
        "",
        _per_pair_note(sep),
        "",
        "## Figures",
        "",
        "![unstripped](similarity_matrix_unstripped.png)",
        "",
        "![stripped](similarity_matrix_stripped.png)",
        "",
        "Green boxes mark the curated same-type pairs. rank_corr / rank_corr_union "
        "use a diverging -1..1 scale (NaN rendered as 0 by the lane's convention); "
        "the other three metrics use white->blue 0..1.",
        "",
        "## Files",
        "",
        "- `stripped_similarity_<metric>_<direction>.csv` — the 15 stripped 4x4 "
        "matrices (same axes as the UI run).",
        "- `shared_partner_types.csv` — every stripped partner type per direction "
        "with the four neurons' weights and in_L_shared / in_R_shared flags.",
        "- `strip_counts.csv` — per neuron/direction: types and weight before, "
        "stripped, after.",
        "- `separation_summary.csv` — within/cross means and separation, every "
        "metric x direction, unstripped vs stripped.",
        "- `similarity_matrix_unstripped.{png,svg}`, "
        "`similarity_matrix_stripped.{png,svg}` — the two 3x5 grids (PPT-safe SVG).",
        "",
        "## Caveats",
        "",
        f"- Profiles are the UI's top_k={TOP_K} partner-bodyId construction "
        f"(expanded to >={TOP_M} types, aggregated by type); the strip operates "
        "on that same partner-type space, not on the full untruncated cache.",
        "- The unit is the partner TYPE, which is side-agnostic; this avoids the "
        "hemisphere confound that a bodyId-level shared-partner filter carries "
        "(see records/2026-10-27_type_mapper-5thslnv-lnd6-shared-partner-validation).",
        f"- Residual sets after stripping are small (strip_counts.csv): upstream "
        f"keeps only {up_min}-{up_max} types per neuron (14633 keeps {up_14633}), so "
        "upstream stripped metrics — especially the rank correlations — are "
        "degenerate/unstable (0.00 / 1.00 / 0.50 cells). Read the stripped signal "
        "mainly from overall and downstream.",
        "- rank_corr/rank_corr_union are NaN when a pair shares <3 types or a "
        "vector is constant; the lane writes NaN as 0 in the matrix, reproduced "
        "here. Read those cells with the shared-type count in mind.",
        "- This grades connectivity only; the L-side morphology premise is the "
        "visual review, not a similarity score.",
        "",
        f"Reproduce: `python analysis/243_5thslnv_lnd6_similarity_matrix.py` "
        f"(DROCAT `{be.provenance()['drocat_sha'][:8]}`, "
        f"dirty={be.provenance()['drocat_dirty']}).",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"[243] {DATASET}; query {QUERY}; ids {IDS}; "
          f"top_k={TOP_K} top_m={TOP_M} >={MIN_SYN} direction={DIRECTION}")
    load_curation()
    run, comparer = run_ui()
    print(f"[243] UI run: {run.name}")
    params, ui, labels, bid_of, label_of, profs = load_run(run)
    reconstruction_gate(comparer, ui, label_of, profs)
    print("[243] reconstruction gate passed (15 matrices == UI, atol 1e-9)")

    shared = shared_sets(profs)
    print("[243] strip = L-pair shared ∪ R-pair shared: "
          + ", ".join(f"{d}: L={len(shared[d]['L'])} R={len(shared[d]['R'])} "
                      f"union={len(shared[d]['strip'])}" for d in DIRECTIONS))
    mats = stripped_matrices(comparer, profs, label_of, shared)
    counts, sep = write_tables(ui, mats, labels, bid_of, label_of, profs, shared)

    gate = {}
    for tag, store, title, sub in (
        ("unstripped", {d: {m: ui[(m, d)] for m in METRICS} for d in DIRECTIONS},
         "5thsLNv_LNd6 — 4x4 connectivity similarity (UI lane, male-cns:v1.0)",
         f"Similarity > Connectivity > Comparison · top_k={TOP_K}, top_m={TOP_M}, "
         f">={MIN_SYN} synapses · partner types within MCNS"),
        ("stripped", mats,
         "5thsLNv_LNd6 - 4x4 similarity, L-pair + R-pair shared partners stripped",
         "strip = shared(13531,14633) + shared(12254,11901) partner types, "
         "removed per direction · "
         + ", ".join(f"{d}: -{len(shared[d]['strip'])}" for d in DIRECTIONS)
         + " · re-scored by the UI's own matrix code"),
    ):
        png = OUT / f"similarity_matrix_{tag}.png"
        svg = OUT / f"similarity_matrix_{tag}.svg"
        g = draw_grid(MatGetter(store, labels, label_of), title, sub, png, svg, shared)
        if png.stat().st_size < 60_000 or svg.stat().st_size < 15_000:
            fail(f"{tag} figure under the size floor")
        gate[tag] = g

    write_readme(run, params, ui, mats, labels, label_of, profs, shared,
                 counts, sep, gate)

    record = be.new_record("type_mapper-5thslnv-lnd6-similarity-matrix")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    outputs = [p.name for p in sorted(OUT.iterdir()) if p.is_file()]
    prov = be.provenance()
    manifest = {
        "script": "analysis/243_5thslnv_lnd6_similarity_matrix.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "dataset": DATASET, "safe_name": SAFE,
        "ui_run": str(run.relative_to(be.PROJECT)),
        "query": QUERY, "ids": list(IDS), "assignment": ASSIGNED, "side": SIDE,
        "ui_parameters": {k: params.get(k) for k in
                          ("aggregation_level", "top_k", "top_m",
                           "min_synapse_threshold", "direction", "dataset")},
        "metrics": list(METRICS), "directions": list(DIRECTIONS),
        "axis_labels": labels,
        "shared_partner_types": {
            d: {"L_pair_shared": sorted(shared[d]["L"]),
                "R_pair_shared": sorted(shared[d]["R"]),
                "strip_union": sorted(shared[d]["strip"])}
            for d in DIRECTIONS},
        "strip_counts": counts.to_dict(orient="records"),
        "separation_overall": sep[sep.direction == "overall"].to_dict(orient="records"),
        "figures": gate,
        "outputs": {n: str((OUT / n).relative_to(be.PROJECT)) for n in outputs},
        "digests": {n: sha256(OUT / n) for n in outputs},
        "gates": [
            "curation ids/letters equal the settlement; all four pairing rows",
            "run parameters equal the UI defaults (bodyid, 25/5/3/both, male-cns:v1.0)",
            "15 bodyId matrices + 4 individual profiles with the four expected ids/type",
            "from_dict reconstruction == the UI's 15 matrices (atol 1e-9)",
            "stripped matrices: unit diagonal, symmetric",
            "figure PNG/SVG size floors",
        ],
        "same_folder_previous_run": prior,
        "provenance_note": (
            "Matrix numbers come from the connection cache plus "
            "comparison/profile_comparator.py and connectivity_profiler.py; "
            "the interactive HTML heatmaps additionally use vispath. "
            f"drocat_dirty={prov['drocat_dirty']} at run time."),
        "caveats": [
            "Profiles are the UI top_k=25/top_m=5 partner-type construction; the "
            "strip acts on that space, not the full untruncated cache.",
            "Partner type is the side-agnostic unit (avoids the bodyId hemisphere confound).",
            "rank metrics render NaN as 0 by the lane's convention.",
            "Connectivity only; the L-side morphology premise is the visual review.",
        ],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    write_record_md(record, run, shared, sep, prov, counts)
    print(f"[243] wrote {OUT.relative_to(be.PROJECT)} and {record.name}")
    print(sep[sep.direction == "overall"][
        ["metric", "version", "within_type_mean", "cross_type_mean", "separation"]
    ].to_string(index=False))
    return 0


def write_record_md(record, run, shared, sep, prov, counts) -> None:
    s = sep[sep.direction == "overall"]
    up = counts[counts.direction == "upstream"]
    up_min, up_max = int(up.n_types_after.min()), int(up.n_types_after.max())
    up_14633 = int(up[up.bodyId == "14633"].n_types_after.iloc[0])
    rows = []
    for metric in METRICS:
        u = s[(s.metric == metric) & (s.version == "unstripped")].iloc[0]
        t = s[(s.metric == metric) & (s.version == "stripped")].iloc[0]
        rows.append(f"| {metric} | {u.separation:+.3f} | {t.separation:+.3f} "
                    f"| {t.separation - u.separation:+.3f} |")
    text = f"""# 2026-11-10 — `243`: the `5thsLNv_LNd6` 4x4 similarity matrix, and shared partners stripped

**Question.** The user: find the MCNS `5thsLNv_LNd6` separation records/data (the
four neurons settled 12254+13531 -> `5th-LNv`, 11901+14633 -> `LNd_CRY+_ITP+`; L
by morphology, R by connectivity), plot the 4x4 connectivity similarity matrix
as the UI's Similarity > Connectivity > Comparison produces it, and write a
version with the shared partners of the L pair and of the R pair stripped,
within the MCNS.

**What was run.**
- `ConnectivityProfileComparer.run()` — query `5thsLNv_LNd6`, `{DATASET}`,
  aggregation_level='bodyid', top_k={TOP_K}, top_m={TOP_M},
  min_synapse_threshold={MIN_SYN}, direction='both'. UI run:
  `{run.relative_to(be.PROJECT)}` (append-only under data/raw/profiling).
- Stripped pass (user's definition): strip set per direction = (partner types
  shared by the two L neurons, 13531∩14633) ∪ (those shared by the two R
  neurons, 12254∩11901), removed from every profile. Counts: upstream L={len(shared['upstream']['L'])}/R={len(shared['upstream']['R'])}/union={len(shared['upstream']['strip'])},
  downstream L={len(shared['downstream']['L'])}/R={len(shared['downstream']['R'])}/union={len(shared['downstream']['strip'])},
  overall L={len(shared['overall']['L'])}/R={len(shared['overall']['R'])}/union={len(shared['overall']['strip'])}.
  Ranks rebuilt with `compute_ranks`, re-scored by the UI's own
  `_compute_similarity_matrices`. A gate proves the
  `ConnectivityProfile.from_dict` reconstruction equals the UI's 15 matrices
  cell-for-cell (atol 1e-9). An earlier same-day pass used 'common to all four'
  as the strip set; the user corrected it to the L∪R definition above, and the
  prior manifests are preserved as sidecars in this folder.

**Separation (overall; within-type mean minus cross-type mean).**

| metric | unstripped | stripped | change |
|---|---:|---:|---:|
{chr(10).join(rows)}

{_per_pair_note(sep)}

**Decisions.** No curation, deck or table is edited; this is a read-only
similarity view. The unit is the partner type (side-agnostic, within MCNS),
which avoids the bodyId-level hemisphere confound documented in the 2026-10-27
shared-partner-validation record. After stripping, upstream residual sets are
tiny ({up_min}-{up_max} types per neuron; 14633 keeps {up_14633}), so upstream
stripped metrics — especially rank correlations — are degenerate; the stripped
signal is read mainly from overall and downstream (strip_counts.csv).

**Grade.** DROCAT `{prov['drocat_sha'][:8]}`, dirty={prov['drocat_dirty']}. The
matrix numbers tie to the connection cache and the (clean) scoring modules
`profile_comparator.py` / `connectivity_profiler.py`; the interactive HTML
heatmaps additionally depend on vispath (the dirty path at run time). The
derived figure/table folder is under the git-ignored
`data/profiling_and_comparison/*` prefix and must be force-added whole when
committing.

**Files.**
- `analysis/243_5thslnv_lnd6_similarity_matrix.py`
- `data/profiling_and_comparison/figures/5thslnv_lnd6_similarity_matrix/` —
  README, 15 stripped matrices, shared_partner_types.csv, strip_counts.csv,
  separation_summary.csv, similarity_matrix_{{unstripped,stripped}}.{{png,svg}}.
- `{run.relative_to(be.PROJECT)}` — the UI run (15 matrices, profiles, heatmaps, report).
- this record, `provenance.json`, `run_manifest.json`.

**Next steps.** If the R-side separation needs a stronger test, the
homolog-paired bodyId contrast or a soma-anchored skeleton review of 11901 vs
14633 is the route (per the 2026-10-27 record); this matrix is the UI-lane view
the user asked for, not a new settlement.
"""
    (record / "record.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())