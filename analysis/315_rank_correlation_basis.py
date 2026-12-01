#!/usr/bin/env python
"""315 — a rank-correlation thresholding basis for the global-module comparators.

Question
    The six sweep comparators of the global-module lane (optic, central_brain,
    VNC, GNG/SEZ, the brain-only pan-dataset view and the enriched intra-clock
    view) threshold inter-type edges on two bases: t (synapse count) and r
    (the edge's share of the target type's total input). Add (1) a THIRD
    thresholding basis — a top-proportion incoming rank cut — and (2) a Spearman
    rank-correlation view of cross-volume agreement on the existing t/r sweeps.

How
    Two figure families per comparator, written to figures/rank_correlation/:
      A. fig1_topprop_*  — keep the top p% of ALL the comparator's inter-type
         connections (GLOBAL within the module / brain / clock edge set, ranked
         by summed weight desc, ties by source then target key asc; keep
         ceil(p% * n_total), at least 1). Sweep p geometrically 100% x 0.95^n
         down to 0.1% on a LOG, REVERSED axis (100% keep-all left -> 0.1%
         whole-dataset head right, so tightening reads left-to-right like t/r).
         Three panels: edges per type E(p)/n, Jaccard of edges(p), symmetry
         score(p). Global proportion (not per-target) so the sweep can reach a
         meaningful 0.1% head; a per-target proportion would saturate at ~1
         input/target below ~1%. Supersedes the per-target 1%-step and the
         absolute top-k versions.
      B. fig1_rankcorr_* — the existing t/r sweeps with cross-volume agreement
         shown by Spearman rank correlation of the shared inter-type edge
         weights (comparison.threshold_alignment.rank_similarity, undefined
         below MIN_SHARED_EDGES_FOR_RANK=3 shared edges) BESIDE Jaccard.
         Six panels: [edges per type, Jaccard of edges, Spearman rank
         correlation] x [synapse t, adj. ratio r]. Same grammar as the
         published comparators, third column swapped symmetry -> rho.
    Modules + brain-only recompute the sweeps from the 286/278/292 loaders
    (frozen >=3 base for r and k; bodyId re-prune for t, exactly as 289/292).
    Intra-clock Family B reads 250's published tables (03/06 already carry
    rank_similarity); Family A ranks the 250 extracts (FAFB/MCNS floor-1,
    BANC native >=3) with presynaptic side presence from the
    15_bodyid_pair_edges tables, as 296. VNC has no FAFB series.

Outputs
    data/global_module_compartments/figures/rank_correlation/
        fig1_topprop_{optic,central_brain,VNC,GNG-SEZ,brain_only,intra_clock}.{png,svg}
        fig1_rankcorr_{...}.{png,svg}
        README.md
    data/global_module_compartments/tables/rank_correlation/
        01_topprop_sweep.csv  02_topprop_pair_similarity.csv
        03_rankcorr_sweep.csv  04_rankcorr_pair_similarity.csv
    records/2026-11-20_global-module-rank-correlation/
        run_manifest_315.json  provenance.json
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
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.threshold_alignment import jaccard, rank_similarity  # noqa: E402

OUT = be.PROJECT / "data" / "global_module_compartments"
FIGURES = OUT / "figures" / "rank_correlation"
TABLES = OUT / "tables" / "rank_correlation"
RECORD = be.PROJECT / "records" / "2026-11-20_global-module-rank-correlation"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {k: f"{k[0]}–{k[1]}" for k in PAIR_KEYS}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
SYN_FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
# Geometric proportion grid: 100% x 0.95^n down to 0.1% (log x axis).
PROP = []
_p = 100.0
while _p > 0.1:
    PROP.append(round(_p, 6))
    _p *= 0.95
PROP.append(0.1)
CLOCK_SYN = list(range(1, 51))
SENT = {"", "Unknown", "None", "nan", "untyped"}

# Per-comparator axis geometry (mirrors 289/292 for modules/brain, 296 for clock).
# The proportion axis is LOG and REVERSED: 100% (keep all) left -> 0.1% (keep the
# whole-dataset head) right, so tightening reads left-to-right like t and r.
CFG_MOD = dict(syn_x=(2, 101), syn_ticks=[3, 25, 50, 75, 100],
               rat_x=(-0.2, 20.2), rat_ticks=[0.1, 5, 10, 15, 20],
               prop_x=(110, 0.09), prop_ticks=[100, 10, 1, 0.1])
CFG_CLK = dict(syn_x=(0.5, 50.5), syn_ticks=[1, 10, 20, 30, 40, 50],
               rat_x=(-0.2, 10.2), rat_ticks=[0, 2, 4, 6, 8, 10],
               prop_x=(110, 0.09), prop_ticks=[100, 10, 1, 0.1])


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol):
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]])
    return (d.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("_s"))
        .with_columns(
            pl.when(pl.col("_s").is_in(["left", "L"])).then(pl.lit("L"))
            .when(pl.col("_s").is_in(["right", "R"])).then(pl.lit("R"))
            .otherwise(pl.lit("U")).alias("pre_side"))
        .select("bodyId", "pre_side"))


def key_map(vol, clock_types):
    m = pd.read_csv(be.PROJECT / "data" / "global_dataset_comparison" /
                    "tables" / "mapping_native_types.csv")
    m = m[m.volume == vol]
    key = {str(r.native_type): str(r.canonical_key)
           for r in m.itertuples(index=False)}
    for t in clock_types:
        key[t] = t
    return key


def _global_rank(base: pd.DataFrame, pre_col: str, post_col: str) -> pd.DataFrame:
    """Deterministic GLOBAL rank of the comparator's inter-type edges:
    weight desc, then source key asc, then target key asc."""
    return base.sort_values(["weight", pre_col, post_col],
                            ascending=[False, True, True]).reset_index(drop=True)


def _prop_slice(gb: pd.DataFrame, pct: float) -> pd.DataFrame:
    """Top-pct% of ALL the comparator's connections (ceil, at least 1)."""
    return gb.iloc[:max(1, int(np.ceil(pct / 100.0 * len(gb))))]


def _dict(g, pre_col, post_col):
    return {f"{a}\x1f{b}": float(w) for a, b, w in
            zip(g[pre_col], g[post_col], g["weight"])}


# --------------------------------------------------------------------------- #
# Modules (289's pipeline) — recompute t / r / k sweeps per volume per module.
# --------------------------------------------------------------------------- #
def module_rows(m286, m278, scope, rows):
    syn = {v: {mod: {} for mod in MODULES} for v in VOLS}
    rat = {v: {mod: {} for mod in MODULES} for v in VOLS}
    topk = {v: {mod: {} for mod in MODULES} for v in VOLS}
    for vol in VOLS:
        print(f"[315] modules {vol}", flush=True)
        a = m286.load_all(vol)
        x_all = m278.attach(m278.load_edges(vol, a), a, vol)
        x_all = x_all.filter(pl.col("pre_typed") & pl.col("post_typed"))
        old = pl.read_parquet(
            EXP_PROC / f"module_assignments_expanded_{vol}.parquet").select(
                pl.col("bodyId").cast(pl.Utf8), "module", "module_type")
        clock_types = set(old.filter(pl.col("module") == "clock")["module_type"].to_list())
        key = key_map(vol, clock_types)
        km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
        x_all = (x_all.join(km.rename({"type": "type_pre", "ckey": "key_pre"}),
                            on="type_pre", how="left")
                 .join(km.rename({"type": "type_post", "ckey": "key_post"}),
                       on="type_post", how="left")
                 .with_columns(
                     pl.coalesce("key_pre", pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_pre")])).alias("key_pre"),
                     pl.coalesce("key_post", pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_post")])).alias("key_post")))
        x_all = x_all.join(side_frame(vol).rename({"bodyId": "bodyId_pre"}),
                           on="bodyId_pre", how="left").with_columns(
                                   pl.col("pre_side").fill_null("U"))
        x = x_all.filter((pl.col("module_pre") == pl.col("module_post"))
                         & pl.col("module_pre").is_in(MODULES))
        den = (x_all.filter(pl.col("weight") >= 3).group_by("key_post")
               .agg(pl.col("weight").sum().alias("den")))
        for mod in MODULES:
            sub = x.filter(pl.col("module_pre") == mod)
            q = scope.query("volume == @vol and module == @mod")
            ntypes = int(q["n_types"].iloc[0]) if len(q) else 0
            if ntypes == 0:
                continue
            for t in SYN_FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg(pl.col("weight").sum().alias("weight")))
                d = _dict(g, "key_pre", "key_post")
                syn[vol][mod][t] = d
                rows["rank_sweep"].append(dict(
                    comparator=mod, volume=vol, axis="synapse", threshold=t,
                    n_types=ntypes, n_type_edges=len(d),
                    edges_per_type=len(d) / ntypes))
            base = (sub.filter(pl.col("weight") >= 3)
                    .group_by(["key_pre", "key_post"])
                    .agg(pl.col("weight").sum().alias("weight"),
                         (pl.col("pre_side") == "L").any().alias("has_L"),
                         (pl.col("pre_side") == "R").any().alias("has_R")))
            base = base.join(den, on="key_post", how="left").with_columns(
                (pl.col("weight") / pl.col("den")).alias("ratio"))
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                d = _dict(g, "key_pre", "key_post")
                rat[vol][mod][bp] = d
                rows["rank_sweep"].append(dict(
                    comparator=mod, volume=vol, axis="ratio", threshold=bp / 10.0,
                    n_types=ntypes, n_type_edges=len(d),
                    edges_per_type=len(d) / ntypes))
            b = _global_rank(base.to_pandas(), "key_pre", "key_post")
            for p in PROP:
                g = _prop_slice(b, p)
                d = _dict(g, "key_pre", "key_post")
                topk[vol][mod][p] = d
                n = len(g)
                nsh = int((g["has_L"] & g["has_R"]).sum()) if n else 0
                rows["topprop_sweep"].append(dict(
                    comparator=mod, volume=vol, prop_pct=p, n_types=ntypes,
                    n_type_edges=n, edges_per_type=n / ntypes,
                    n_shared=nsh, symmetry_score=nsh / n if n else None))
    _pair_rows(rows, syn, rat, topk, MODULES, SYN_FLOORS, RATIOS_BP, PROP,
               ratio_display=lambda bp: bp / 10.0)


# --------------------------------------------------------------------------- #
# Brain-only pan (292's pipeline).
# --------------------------------------------------------------------------- #
def brain_rows(m292, rows):
    syn = {v: {} for v in VOLS}
    rat = {v: {} for v in VOLS}
    topk = {v: {} for v in VOLS}
    ntypes_by = {}
    for vol in VOLS:
        print(f"[315] brain-only {vol}", flush=True)
        body = m292.load_body(vol)
        types = set(body["type_pre"].to_list()) | set(body["type_post"].to_list())
        types.discard(None)
        ntypes = len(types)
        ntypes_by[vol] = ntypes
        hist = (body.group_by(["key_pre", "key_post", "weight"])
                .agg(pl.len().alias("n_bodyId_edges"),
                     pl.col("weight").sum().alias("body_weight")))
        base = (hist.filter(pl.col("weight") >= 3)
                .group_by(["key_pre", "key_post"])
                .agg(pl.col("body_weight").sum().alias("weight")))
        den = (hist.filter(pl.col("weight") >= 3)
               .group_by("key_post")
               .agg(pl.col("body_weight").sum().alias("den")))
        base = base.join(den, on="key_post", how="left").with_columns(
            (pl.col("weight") / pl.col("den")).alias("ratio"))
        left = (body.filter(pl.col("pre_side") == "L")
                .group_by(["key_pre", "key_post"])
                .agg(pl.col("weight").max().alias("max_L")))
        right = (body.filter(pl.col("pre_side") == "R")
                 .group_by(["key_pre", "key_post"])
                 .agg(pl.col("weight").max().alias("max_R")))
        base = base.join(left, on=["key_pre", "key_post"], how="left").join(
            right, on=["key_pre", "key_post"], how="left")
        for t in SYN_FLOORS:
            g = (hist.filter(pl.col("weight") >= t)
                 .group_by(["key_pre", "key_post"])
                 .agg(pl.col("body_weight").sum().alias("weight")))
            d = _dict(g, "key_pre", "key_post")
            syn[vol][t] = d
            rows["rank_sweep"].append(dict(
                comparator="brain_only", volume=vol, axis="synapse", threshold=t,
                n_types=ntypes, n_type_edges=len(d), edges_per_type=len(d) / ntypes))
        for bp in RATIOS_BP:
            g = base.filter(pl.col("ratio") >= bp / 1000)
            d = _dict(g, "key_pre", "key_post")
            rat[vol][bp] = d
            rows["rank_sweep"].append(dict(
                comparator="brain_only", volume=vol, axis="ratio", threshold=bp / 10.0,
                n_types=ntypes, n_type_edges=len(d), edges_per_type=len(d) / ntypes))
        b = _global_rank(base.to_pandas(), "key_pre", "key_post")
        for p in PROP:
            g = _prop_slice(b, p)
            d = _dict(g, "key_pre", "key_post")
            topk[vol][p] = d
            n = len(g)
            nsh = int(((g["max_L"].fillna(0) >= 3)
                       & (g["max_R"].fillna(0) >= 3)).sum()) if n else 0
            rows["topprop_sweep"].append(dict(
                comparator="brain_only", volume=vol, prop_pct=p, n_types=ntypes,
                n_type_edges=n, edges_per_type=n / ntypes,
                n_shared=nsh, symmetry_score=nsh / n if n else None))
    _pair_rows(rows, {"brain_only": syn}, {"brain_only": rat},
               {"brain_only": topk}, ["brain_only"], SYN_FLOORS, RATIOS_BP,
               PROP, ratio_display=lambda bp: bp / 10.0, flat=True)


# --------------------------------------------------------------------------- #
# Intra-clock: Family B from 250 tables; Family A from the 250 extracts.
# --------------------------------------------------------------------------- #
def clock_rows(m250, rows):
    st = m250.TABLES
    surv = pd.read_csv(st / "01_edge_survival.csv")
    sim = pd.read_csv(st / "03_pairwise_similarity.csv")
    surv_r = pd.read_csv(st / "04_adjratio_edge_survival.csv")
    sim_r = pd.read_csv(st / "06_adjratio_pairwise_similarity.csv")
    # Family B — E/n and pairwise metrics straight from the published sweep.
    for vol in VOLS:
        for t in CLOCK_SYN:
            n = surv.loc[surv.threshold == t, f"n_{vol}"].iloc[0]
            if pd.notna(n):
                rows["rank_sweep"].append(dict(
                    comparator="intra_clock", volume=vol, axis="synapse",
                    threshold=t, n_types=32, n_type_edges=int(n),
                    edges_per_type=float(n) / 32.0))
        for pct in surv_r["threshold_pct"].unique():
            n = surv_r.loc[surv_r.threshold_pct == pct, f"n_{vol}"].iloc[0]
            if pd.notna(n):
                rows["rank_sweep"].append(dict(
                    comparator="intra_clock", volume=vol, axis="ratio",
                    threshold=float(pct), n_types=32, n_type_edges=int(n),
                    edges_per_type=float(n) / 32.0))
    for a, b in PAIR_KEYS:
        lab = PAIR_LABEL[(a, b)]
        part = sim[sim.pair == lab]
        for r in part.itertuples(index=False):
            rows["rank_pair"].append(dict(
                comparator="intra_clock", axis="synapse", threshold=int(r.threshold),
                pair=lab, dataset_a=a, dataset_b=b,
                n_a=_opt_int(r.n_a), n_b=_opt_int(r.n_b),
                shared_edges=_opt_int(r.shared_edges),
                jaccard=_opt_float(r.jaccard),
                rank_similarity=_opt_float(r.rank_similarity)))
        part = sim_r[sim_r.pair == lab]
        for r in part.itertuples(index=False):
            rows["rank_pair"].append(dict(
                comparator="intra_clock", axis="ratio", threshold=float(r.threshold_pct),
                pair=lab, dataset_a=a, dataset_b=b,
                n_a=_opt_int(r.n_a), n_b=_opt_int(r.n_b),
                shared_edges=_opt_int(r.shared_edges),
                jaccard=_opt_float(r.jaccard),
                rank_similarity=_opt_float(r.rank_similarity)))
    # Family A — top-k incoming rank cut on the extracts, side presence as 296.
    topk = {v: {} for v in VOLS}
    for vol in VOLS:
        print(f"[315] intra-clock top-proportion {vol}", flush=True)
        body = pl.read_csv(m250.BODYID[vol]).with_columns(
            pl.col("bodyId_pre").cast(pl.Utf8), pl.col("weight").cast(pl.Int64))
        body = body.join(side_frame(vol).rename({"bodyId": "bodyId_pre"}),
                         on="bodyId_pre", how="left").with_columns(
                             pl.col("pre_side").fill_null("U"))
        side = (body.group_by(["type_pre", "type_post"])
                .agg((pl.col("pre_side") == "L").any().alias("has_L"),
                     (pl.col("pre_side") == "R").any().alias("has_R"))).to_pandas()
        te = pd.read_csv(m250.EXTRACT[vol], dtype={"type_pre": str, "type_post": str})
        te = te.merge(side, on=["type_pre", "type_post"], how="left")
        te["has_L"] = te["has_L"].fillna(False)
        te["has_R"] = te["has_R"].fillna(False)
        b = _global_rank(te, "type_pre", "type_post")
        for p in PROP:
            g = _prop_slice(b, p)
            d = _dict(g, "type_pre", "type_post")
            topk[vol][p] = d
            n = len(g)
            nsh = int((g["has_L"] & g["has_R"]).sum()) if n else 0
            rows["topprop_sweep"].append(dict(
                comparator="intra_clock", volume=vol, prop_pct=p, n_types=32,
                n_type_edges=n, edges_per_type=n / 32.0,
                n_shared=nsh, symmetry_score=nsh / n if n else None))
    for a, b in PAIR_KEYS:
        lab = PAIR_LABEL[(a, b)]
        for p in PROP:
            da, db = topk[a][p], topk[b][p]
            rows["topprop_pair"].append(dict(
                comparator="intra_clock", prop_pct=p, pair=lab, dataset_a=a, dataset_b=b,
                n_a=len(da), n_b=len(db), shared_edges=len(da.keys() & db.keys()),
                jaccard=jaccard(set(da), set(db)),
                rank_similarity=rank_similarity(da, db)))


def _opt_int(x):
    return int(x) if pd.notna(x) else None


def _opt_float(x):
    return float(x) if pd.notna(x) else None


def _pair_rows(rows, syn, rat, topk, comparators, syn_grid, rat_grid, prop_grid,
               ratio_display, flat=False):
    """Cross-volume Jaccard + Spearman on the t / r / top-proportion weight dicts."""
    for cmp in comparators:
        s = syn[cmp] if flat else None
        for a, b in PAIR_KEYS:
            if flat:
                present = [v for v in VOLS if syn[cmp][v].get(syn_grid[0])]
            else:
                present = [v for v in VOLS if syn[v][cmp].get(syn_grid[0])]
            if a not in present or b not in present:
                continue
            lab = PAIR_LABEL[(a, b)]
            for t in syn_grid:
                da = syn[cmp][a][t] if flat else syn[a][cmp][t]
                db = syn[cmp][b][t] if flat else syn[b][cmp][t]
                rows["rank_pair"].append(dict(
                    comparator=cmp, axis="synapse", threshold=t, pair=lab,
                    dataset_a=a, dataset_b=b, n_a=len(da), n_b=len(db),
                    shared_edges=len(da.keys() & db.keys()),
                    jaccard=jaccard(set(da), set(db)),
                    rank_similarity=rank_similarity(da, db)))
            for bp in rat_grid:
                da = rat[cmp][a][bp] if flat else rat[a][cmp][bp]
                db = rat[cmp][b][bp] if flat else rat[b][cmp][bp]
                rows["rank_pair"].append(dict(
                    comparator=cmp, axis="ratio", threshold=ratio_display(bp),
                    pair=lab, dataset_a=a, dataset_b=b, n_a=len(da), n_b=len(db),
                    shared_edges=len(da.keys() & db.keys()),
                    jaccard=jaccard(set(da), set(db)),
                    rank_similarity=rank_similarity(da, db)))
            for p in prop_grid:
                da = topk[cmp][a][p] if flat else topk[a][cmp][p]
                db = topk[cmp][b][p] if flat else topk[b][cmp][p]
                rows["topprop_pair"].append(dict(
                    comparator=cmp, prop_pct=p, pair=lab, dataset_a=a, dataset_b=b,
                    n_a=len(da), n_b=len(db), shared_edges=len(da.keys() & db.keys()),
                    jaccard=jaccard(set(da), set(db)),
                    rank_similarity=rank_similarity(da, db)))


# --------------------------------------------------------------------------- #
# Figures (250's PPT-safe helpers; grammar of 289/292/296).
# --------------------------------------------------------------------------- #
def _jmax(vals):
    vals = [v for v in vals if v is not None and pd.notna(v)]
    return (1.0 if any(v > 0.5 for v in vals) else 0.5)


def _jticks(jmax):
    return [0, 0.2, 0.4, 0.6, 0.8, 1.0] if jmax == 1.0 else \
        [0, 0.1, 0.2, 0.3, 0.4, 0.5]


def _rho_ylim(vals):
    vals = [v for v in vals if v is not None and pd.notna(v)]
    lo = -0.2 if (vals and min(vals) < -0.05) else 0.0
    ticks = [t for t in [-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0] if t >= lo]
    return lo, 1.05, ticks


def _prop_xlabel():
    return "top proportion of connections kept (%)"


def draw_topprop(m, name, sweep, pair, cfg):
    present = [v for v in VOLS if not sweep[sweep.volume == v].empty]
    fig, axes = m._panel_fig(3, nrows=1)
    # E(p)/n
    ax = axes[0]
    for ds in present:
        part = sweep[sweep.volume == ds].sort_values("prop_pct")
        m._line(ax, part.prop_pct, part.edges_per_type, m.THEME[ds], ds,
                f"series-{ds}", marker=m.DS_MARKER[ds], alpha=0.4)
    ax.set_yscale("log"); ax.set_ylim(0.01, 200)
    ax.set_yticks([0.01, 0.1, 1, 10, 100])
    ax.set_yticklabels(["0.01", "0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xscale("log"); ax.set_xlim(*cfg["prop_x"]); ax.set_xticks(cfg["prop_ticks"])
    ax.set_xticklabels([str(t) for t in cfg["prop_ticks"]])
    ax.set_xlabel(_prop_xlabel()); ax.set_ylabel("edges per type")
    ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
    # Jaccard(p)
    ax = axes[1]
    jm = _jmax(pair.jaccard.tolist())
    for a, b in PAIR_KEYS:
        part = pair[pair.pair == PAIR_LABEL[(a, b)]].sort_values("prop_pct")
        if part.empty:
            continue
        m._line(ax, part.prop_pct, part.jaccard, m.PAIR_HUE[(a, b)],
                PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
    ax.set_ylim(0, jm); ax.set_yticks(_jticks(jm))
    ax.set_xscale("log"); ax.set_xlim(*cfg["prop_x"]); ax.set_xticks(cfg["prop_ticks"])
    ax.set_xticklabels([str(t) for t in cfg["prop_ticks"]])
    ax.set_xlabel(_prop_xlabel()); ax.set_ylabel("Jaccard of edges")
    ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
    m._despine(ax)
    # symmetry score(p)
    ax = axes[2]
    handles = []
    for ds in present:
        part = sweep[sweep.volume == ds].sort_values("prop_pct")
        handles.append(m._line(ax, part.prop_pct, part.symmetry_score, m.THEME[ds],
                               ds, f"series-share-prop-{ds}",
                               marker=m.DS_MARKER[ds], alpha=0.4))
    ax.set_ylim(0, 1.05); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    ax.set_xscale("log"); ax.set_xlim(*cfg["prop_x"]); ax.set_xticks(cfg["prop_ticks"])
    ax.set_xticklabels([str(t) for t in cfg["prop_ticks"]])
    ax.set_xlabel(_prop_xlabel()); ax.set_ylabel("symmetry score")
    ax.legend(handles=handles, labels=present, frameon=False,
              loc="lower right", fontsize=6.0).set_gid("legend")
    ax.text(0.02, 0.98, name, transform=ax.transAxes, ha="left", va="top",
            fontsize=6.0, color="#333333",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.4))
    m._despine(ax)
    _, svg = m._save(fig, f"fig1_topprop_{name}")
    _gate(svg, 3)


def draw_rankcorr(m, name, sweep, pair, cfg):
    present = [v for v in VOLS
               if not sweep[(sweep.volume == v) & (sweep.axis == "synapse")].empty]
    fig, axes = m._panel_fig(3, nrows=2)
    jm = _jmax(pair.jaccard.tolist())
    rlo, rhi, rticks = _rho_ylim(pair.rank_similarity.tolist())
    axes_cfg = [("synapse", cfg["syn_x"], cfg["syn_ticks"],
                 "synapse-count threshold t"),
                ("ratio", cfg["rat_x"], cfg["rat_ticks"],
                 "adj. ratio threshold r (%)")]
    for row, (axis, xlim, xticks, xlabel) in enumerate(axes_cfg):
        # E/n
        ax = axes[row * 3]
        for ds in present:
            part = sweep[(sweep.volume == ds) & (sweep.axis == axis)].sort_values("threshold")
            m._line(ax, part.threshold, part.edges_per_type, m.THEME[ds], ds,
                    f"series-{ds}", marker=m.DS_MARKER[ds], alpha=0.4)
        ax.set_yscale("log"); ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
        m._log_minor_ticks(ax)
        ax.set_xlim(*xlim); ax.set_xticks(xticks)
        ax.set_xlabel(xlabel); ax.set_ylabel("edges per type")
        ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
        # Jaccard
        ax = axes[row * 3 + 1]
        for a, b in PAIR_KEYS:
            part = pair[(pair.pair == PAIR_LABEL[(a, b)])
                        & (pair.axis == axis)].sort_values("threshold")
            if part.empty:
                continue
            m._line(ax, part.threshold, part.jaccard, m.PAIR_HUE[(a, b)],
                    PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                    marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
        ax.set_ylim(0, jm); ax.set_yticks(_jticks(jm))
        ax.set_xlim(*xlim); ax.set_xticks(xticks)
        ax.set_xlabel(xlabel); ax.set_ylabel("Jaccard of edges")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)
        # Spearman rank correlation
        ax = axes[row * 3 + 2]
        for a, b in PAIR_KEYS:
            part = pair[(pair.pair == PAIR_LABEL[(a, b)])
                        & (pair.axis == axis)].sort_values("threshold")
            if part.empty:
                continue
            m._line(ax, part.threshold, part.rank_similarity, m.PAIR_HUE[(a, b)],
                    PAIR_LABEL[(a, b)], f"series-rho-{a}-{b}",
                    marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
        ax.set_ylim(rlo, rhi); ax.set_yticks(rticks)
        ax.set_xlim(*xlim); ax.set_xticks(xticks)
        ax.set_xlabel(xlabel); ax.set_ylabel("Spearman rank correlation")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)
    _, svg = m._save(fig, f"fig1_rankcorr_{name}")
    _gate(svg, 6)


def _gate(svg: Path, npanels: int):
    txt = svg.read_text()
    if txt.count('id="panel_') != npanels:
        raise SystemExit(f"[315] {svg.name}: expected {npanels} panel groups")
    low = txt.lower()
    # clip-path url(#…) is normal matplotlib SVG; only paint-server fills/strokes
    # and raster/pattern/mask/filter elements break PowerPoint editability.
    for bad in ("<image", "<pattern", "<mask", "<filter",
                'fill="url(#', "fill:url(#", 'stroke="url(#', "stroke:url(#"):
        if bad in low:
            raise SystemExit(f"[315] {svg.name}: non-PPT-safe SVG ({bad})")
    if "<text" not in low:
        raise SystemExit(f"[315] {svg.name}: no real text objects")


# --------------------------------------------------------------------------- #
def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load("m250", "250_intra_clock_threshold_sweep.py")
    m._mpl(); m.FIGURES = FIGURES
    m286 = load("m286", "286_global_module_connectivity.py")
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m292 = load("m292", "292_brain_only_pan_dataset.py")
    scope = pd.read_csv(OUT / "tables" / "03_global_module_scope.csv")
    rows = {"topprop_sweep": [], "topprop_pair": [], "rank_sweep": [], "rank_pair": []}
    module_rows(m286, m278, scope, rows)
    brain_rows(m292, rows)
    clock_rows(m, rows)
    topprop_sweep = pd.DataFrame(rows["topprop_sweep"])
    topprop_pair = pd.DataFrame(rows["topprop_pair"])
    rank_sweep = pd.DataFrame(rows["rank_sweep"])
    rank_pair = pd.DataFrame(rows["rank_pair"])
    topprop_sweep.to_csv(TABLES / "01_topprop_sweep.csv", index=False)
    topprop_pair.to_csv(TABLES / "02_topprop_pair_similarity.csv", index=False)
    rank_sweep.to_csv(TABLES / "03_rankcorr_sweep.csv", index=False)
    rank_pair.to_csv(TABLES / "04_rankcorr_pair_similarity.csv", index=False)

    # Gates: top-proportion edge counts monotone non-decreasing in p, and p=100
    # keeps the whole base (>=3 intra-module type edges for modules/brain; the
    # full extract for intra-clock). p=1 is NOT one-per-target (ceil(p%*n_in)).
    clock_base = {"FAFB": 729, "MCNS": 679, "BANC": 225}
    for (cmp, vol), g in topprop_sweep.groupby(["comparator", "volume"]):
        g = g.sort_values("prop_pct")
        if not (g.n_type_edges.diff().dropna() >= 0).all():
            raise SystemExit(f"[315] {cmp}/{vol}: top-proportion edge count not monotone")
        top = int(g[g.prop_pct == 100].n_type_edges.iloc[0])
        if cmp == "intra_clock":
            expect = clock_base[vol]
        else:
            expect = int(rank_sweep[(rank_sweep.comparator == cmp)
                                    & (rank_sweep.volume == vol)
                                    & (rank_sweep.axis == "synapse")
                                    & (rank_sweep.threshold == 3)].n_type_edges.iloc[0])
        if top != expect:
            raise SystemExit(f"[315] {cmp}/{vol}: p=100 keeps {top} != base {expect}")
    # Intra-clock Family B E(t) must match the published 250 survival table.
    surv = pd.read_csv(m.TABLES / "01_edge_survival.csv")
    for vol in VOLS:
        for t in (1, 3, 10, 50):
            pub = surv.loc[surv.threshold == t, f"n_{vol}"].iloc[0]
            got = rank_sweep[(rank_sweep.comparator == "intra_clock")
                             & (rank_sweep.volume == vol)
                             & (rank_sweep.axis == "synapse")
                             & (rank_sweep.threshold == t)]["n_type_edges"]
            if pd.notna(pub) and len(got) and int(pub) != int(got.iloc[0]):
                raise SystemExit(f"[315] intra-clock {vol} t={t}: E != 250")

    comparators = [("optic", CFG_MOD), ("central_brain", CFG_MOD),
                   ("VNC", CFG_MOD), ("GNG-SEZ", CFG_MOD),
                   ("brain_only", CFG_MOD), ("intra_clock", CFG_CLK)]
    outputs = []
    for name, cfg in comparators:
        cmp_key = "GNG/SEZ" if name == "GNG-SEZ" else name
        ts = topprop_sweep[topprop_sweep.comparator == cmp_key]
        tp = topprop_pair[topprop_pair.comparator == cmp_key]
        rs = rank_sweep[rank_sweep.comparator == cmp_key]
        rp = rank_pair[rank_pair.comparator == cmp_key]
        draw_topprop(m, name, ts, tp, cfg)
        draw_rankcorr(m, name, rs, rp, cfg)
        outputs += [str(FIGURES / f"fig1_topprop_{name}.{e}") for e in ("png", "svg")]
        outputs += [str(FIGURES / f"fig1_rankcorr_{name}.{e}") for e in ("png", "svg")]
        print(f"[315] {name}: top-proportion + rank-correlation figures", flush=True)

    hashes = {str(p.relative_to(be.PROJECT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(TABLES.glob("*.csv"))}
    hashes.update({str(p.relative_to(be.PROJECT)): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(FIGURES.glob("fig1_*"))})
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/315_rank_correlation_basis.py",
        "families": {
            "topprop": "third thresholding basis: GLOBAL top-p% of the comparator's "
                       "inter-type connections (weight desc, source/target key asc "
                       "tie-break; keep ceil(p%*n_total)); geometric 100%*0.95^n to "
                       "0.1% on a log reversed axis",
            "rankcorr": "Spearman rank_similarity of shared inter-type edge weights "
                        "beside Jaccard on the existing t/r sweeps",
        },
        "grids": {"modules_brain": {"t": [3, 100], "r_pct": [0.1, 20.0],
                                    "prop_pct": "100*0.95^n -> 0.1 (log)"},
                  "intra_clock": {"t": [1, 50], "r_pct": [0.0, 10.0],
                                  "prop_pct": "100*0.95^n -> 0.1 (log)"}},
        "comparators": [c for c, _ in comparators],
        "vnc_note": "VNC has no FAFB series",
        "rank_support": "rank_similarity undefined below 3 shared edges (backend)",
        "outputs": outputs,
        "table_sha256": hashes,
        "gates": {"topprop_monotone": True, "topprop_p100_eq_base": True,
                  "intra_clock_E_matches_250": True, "svg_panel_groups": True,
                  "svg_ppt_safe": True},
    }
    (RECORD / "run_manifest_315.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[315] done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())