#!/usr/bin/env python
"""228 — per-clock-type top-5 bilateral upstream enrichment.

Question
    For each clock type, which bilateral upstream types carry its input,
    and which of them are over-represented on that clock type relative to
    their overall clock-directed mass? And which individual neurons — the
    bodies with >=1 synapse on both sides of the same clock type — sit at
    the top of each clock type's list?

Inputs
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
        FM-shared strict bilateral type edges (132 edges / 31 clock types).
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
        per (clock type, upstream body): strict bilateral reach and weight.

Outputs
    data/clock-upstream-2hop/bilateral/enrichment/
      README.md, manifest.json
      tables/30_top5_upstream_types_by_clock_type.csv
      tables/31_upstream_type_enrichment_all_edges.csv
      tables/32_top5_upstream_cells_by_clock_type.csv
      tables/33_clock_type_enrichment_summary.csv
      tables/34_top5_upstream_types_deduplicated.csv
      tables/35_symmetry_by_cell_deduplicated.csv
      tables/36_edge_symmetry_summary.csv
      tables/37_edge_symmetry_detail.csv
      tables/38_clock_type_synapse_vs_coverage_rank.csv
    records/<date>_type_mapper-clock-upstream-enrichment/

Rule
    Scope is the FM-shared edge set of `10`: a strict bilateral type edge
    above `connection_ratio_adj > 1 %` in BOTH FAFB and male-CNS, non-clock
    presynaptic only. Edge mass is `weight`, the FAFB+male-CNS mean synapse
    count, never a sum of the two volumes.
    Three shares per edge (T, C):
      share_of_clock_input = weight(T,C) / sum_T' weight(T',C)
      p_T(C)               = weight(T,C) / sum_C' weight(T,C')
      b(C)                 = sum_T weight(T,C) / sum_T,C weight
    enrichment = p_T(C) / b(C): 1 means this upstream type spends on C
    exactly the share of the whole bilateral input pool that C receives;
    > 1 means C is a preferred target of it. Both distributions sum to 1
    and that is gated.
    Top-5 is ranked by mass (FM-mean synapses, then clock types, then
    enrichment); the enrichment rank within the clock type is carried
    beside it, because the two leaders differ. Cell ranking uses the same
    FM-shared edges and `01`'s gated strict bodies, ranked by bilateral
    synapses, ties by targets.
    Symmetry (`208`'s rule) is reported two ways, deliberately: `34` gives
    the ratio of the FAFB+male-CNS sums (contra/ipsi pooled), `36` gives the
    AVERAGE OF THE TWO PER-VOLUME RATIOS, which is what `20` calls
    `mean_dataset_factor`. Counts in `36` are the mean of the two volumes'
    raw counts, so `ipsi_fm_mean + contra_fm_mean` is the FM-mean clock mass
    of that edge's bilateral cells.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)

m202 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m202", Path(__file__).with_name("202_clock_upstream_hub_network.py")))
m202.__spec__.loader.exec_module(m202)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
SYM20 = (ROOT / "top10_hub" / "symmetry" / "tables"
         / "20_symmetry_by_type_merged.csv")
OUT = ROOT / "enrichment"
TABLES = OUT / "tables"
EDGES = ROOT / "network" / "tables" / "10_fmshared_edges.csv"
VOL_LABEL = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
             "BANC": "banc_v888"}
TOP_N = 5
#: a preferred target, not merely a type with few targets: at least half of
#: the upstream type's clock-directed mass lands on this one clock type, it
#: is at least 3x over the pool share, and it carries real weight
#: (>= 100 FM-mean synapses).
CONC_ENRICH, CONC_P, CONC_SYN = 3.0, 0.5, 100.0
TYPE32 = m193.TYPE32


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[228 GATE FAIL] {msg}")


def base_edges():
    e = pd.read_csv(EDGES)
    if len(e) != 132 or e.clock_type.nunique() != 31:
        fail(f"{len(e)} edges / {e.clock_type.nunique()} clock types, "
             f"expected 132 / 31")
    e["targets_FAFB"] = e.n_targets_L_FAFB + e.n_targets_R_FAFB
    e["targets_MCNS"] = e.n_targets_L_MCNS + e.n_targets_R_MCNS
    e["targets_mean"] = (e.targets_FAFB + e.targets_MCNS) / 2.0
    # per-clock share, per-type distribution and the clock-type background
    clock_total = e.groupby("clock_type").weight.transform("sum")
    type_total = e.groupby("pre_key").weight.transform("sum")
    e["share_of_clock_input"] = e.weight / clock_total
    e["p_T_of_clock"] = e.weight / type_total
    pool = float(e.weight.sum())
    e["b_C_background"] = clock_total / pool
    e["enrichment"] = e.p_T_of_clock / e.b_C_background
    if (e.groupby("pre_key").p_T_of_clock.sum() - 1.0).abs().max() > 1e-9:
        fail("p_T(C) does not sum to 1 within every upstream type")
    if (e.groupby("clock_type").share_of_clock_input.sum() - 1.0).abs().max() > 1e-9:
        fail("share_of_clock_input does not sum to 1 within every clock type")
    if abs(e.groupby("clock_type").b_C_background.first().sum() - 1.0) > 1e-9:
        fail("b(C) does not sum to 1 over clock types")
    e["_clock_order"] = e.clock_type.map({t: i for i, t in enumerate(TYPE32)})
    e["rank_in_clock_by_synapses"] = _clock_rank(
        e, ["weight", "enrichment", "pre_key"])
    e["rank_in_clock_by_enrichment"] = _clock_rank(
        e, ["enrichment", "weight", "pre_key"])
    #: coverage = the distinct clock target neurons of THIS clock type the
    #: upstream type's bilateral cells reach (FM mean), the same quantity
    #: `13`/`29` rank the pan-clock list by
    e["rank_in_clock_by_coverage"] = _clock_rank(
        e, ["targets_mean", "weight", "pre_key"])
    return (e.sort_values(["_clock_order", "rank_in_clock_by_synapses"])
            .drop(columns="_clock_order").reset_index(drop=True))


def _clock_rank(e, keys):
    """A unique 1..n position within each clock type, ties spelled out."""
    order = e.sort_values(["clock_type"] + keys,
                          ascending=[True] + [False] * (len(keys) - 1)
                          + [keys[-1] == "pre_key"])
    return order.groupby("clock_type").cumcount().add(1).reindex(e.index)


def symmetry_for(keys):
    """Per-type, per-cell and per-edge ipsi/contra clock synapses.

    `208`'s rule, widened from the 14 top-10 + hub types to any set: for each
    strict bilateral cell of the type, ipsi is its clock synapses on the
    cell's own soma side and contra those on the other side, raw weights with
    autapses removed; the type's factor is contra / ipsi pooled over FAFB and
    male-CNS. BANC is excluded, as in `208`: its upstream side annotation is
    not part of the published symmetry population.

    Returns three frames over the same raw read: the per-type table `34`
    uses, the per-cell table `35`, and the per-(type, clock type) table that
    `36`/`37` are built from — the same mass, cut by which clock type it
    lands on, so the edge rows add back up to the type rows exactly.
    """
    roster = m193._roster()
    rows = []
    for lab in ("FAFB", "MCNS"):
        safe = m193.META[lab]["safe"]
        clock_of, _ = roster[lab]
        m = m193.META[lab]
        idx = pd.read_parquet(
            be.NEURON_INDEXES / safe / "neuron_index.parquet",
            columns=["bodyId", m["side_col"]] + (["rootSide"]
                                                 if lab == "MCNS" else []))
        idx["bodyId"] = idx.bodyId.astype(str)
        side = [m193._side(v, lab) for v in idx[m["side_col"]]]
        if lab == "MCNS":
            side = [x if x != "U" else m193._side(r, lab)
                    for x, r in zip(side, idx.rootSide)]
        side_of = dict(zip(idx.bodyId, side))
        clock_side = {b: side_of.get(b, "U") for b in clock_of}
        d01 = pd.read_csv(ROOT / "tables" / f"01_bilateral_neurons_{safe}.csv",
                          dtype={"bodyId_pre": str})
        cells = d01[d01.pre_key.isin(keys)].drop_duplicates("bodyId_pre")
        cache = pd.read_parquet(
            be.CACHE / safe / "connections.parquet",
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
        c["clock_type"] = c.bodyId_post.map(clock_of)
        by_cell = {b: g for b, g in c.groupby("bodyId_pre")}
        for r in cells.itertuples():
            x = by_cell.get(r.bodyId_pre)
            ps = side_of.get(r.bodyId_pre, "U")
            # a cell with no clock contact still counts as a cell
            for ct, y in ((x.groupby("clock_type") if x is not None
                           else [(None, None)])):
                ipsi = (0.0 if y is None else
                        float(y.loc[y.post_side == ps, "weight"].sum()))
                contra = (0.0 if y is None else
                          float(y.loc[y.post_side.isin(["L", "R"])
                                      & (y.post_side != ps), "weight"].sum()))
                rows.append({"dataset": lab, "pre_key": r.pre_key,
                             "bodyId_pre": r.bodyId_pre, "pre_soma_side": ps,
                             "clock_type": ct, "ipsi_synapses": ipsi,
                             "contra_synapses": contra})
    raw = pd.DataFrame(rows)
    per_cell = (raw.groupby(["dataset", "pre_key", "bodyId_pre",
                            "pre_soma_side"], as_index=False)
                .agg(ipsi_synapses=("ipsi_synapses", "sum"),
                     contra_synapses=("contra_synapses", "sum")))
    return type_symmetry(per_cell), per_cell, per_edge_symmetry(raw)


def type_symmetry(per):
    """Collapse the per-cell frame to one row per upstream type."""
    out = []
    for k, pooled in per.groupby("pre_key"):
        i = float(pooled.ipsi_synapses.sum())
        cn = float(pooled.contra_synapses.sum())
        row = {"pre_key": k, "neurons": int(len(pooled)),
               "neurons_FAFB": int((pooled.dataset == "FAFB").sum()),
               "neurons_MCNS": int((pooled.dataset == "MCNS").sum()),
               "ipsi_synapses": i, "contra_synapses": cn,
               "clock_synapses": i + cn,
               "symmetry_factor": cn / i if i else np.nan}
        for lab in ("FAFB", "MCNS"):
            x = pooled[pooled.dataset == lab]
            xi, xc = (float(x.ipsi_synapses.sum()),
                      float(x.contra_synapses.sum()))
            row[f"symmetry_{lab}"] = xc / xi if xi else np.nan
        row["cells_contra_heavier"] = int((pooled.contra_synapses
                                           > pooled.ipsi_synapses).sum())
        row["cells_ipsi_heavier"] = int((pooled.contra_synapses
                                         < pooled.ipsi_synapses).sum())
        out.append(row)
    return pd.DataFrame(out)


def fm_mean_factor(ipsi, contra):
    """`208`'s factor per volume, then the FAFB/male-CNS average of them.

    A volume whose ipsi count is zero has no factor to average, so the mean
    is taken over the volume(s) that have one; `pooled_factor` beside it is
    the ratio of the two-volume sums, which `20`/`34` report as
    `symmetry_factor`.
    """
    f = [cn / i for i, cn in zip(ipsi, contra) if i]
    return float(np.mean(f)) if f else np.nan


def per_edge_symmetry(raw):
    """One row per (upstream type, clock type) the bilateral cells reach."""
    rows = []
    touched = raw[raw.clock_type.notna()]
    for (k, ct), g in touched.groupby(["pre_key", "clock_type"]):
        r = {"pre_key": k, "clock_type": ct,
             "cells": int(g[["dataset", "bodyId_pre"]].drop_duplicates().shape[0])}
        tot_i = tot_c = 0.0
        for lab in ("FAFB", "MCNS"):
            x = g[g.dataset == lab]
            i = float(x.ipsi_synapses.sum())
            cn = float(x.contra_synapses.sum())
            r[f"ipsi_synapses_{lab}"] = i
            r[f"contra_synapses_{lab}"] = cn
            r[f"cells_{lab}"] = int(len(x))
            r[f"symmetry_{lab}"] = cn / i if i else np.nan
            tot_i += i
            tot_c += cn
        r["ipsi_fm_mean"] = tot_i / 2.0
        r["contra_fm_mean"] = tot_c / 2.0
        r["clock_synapses_fm_mean"] = r["ipsi_fm_mean"] + r["contra_fm_mean"]
        r["symmetry_fm_mean"] = fm_mean_factor(
            [r["ipsi_synapses_FAFB"], r["ipsi_synapses_MCNS"]],
            [r["contra_synapses_FAFB"], r["contra_synapses_MCNS"]])
        r["symmetry_pooled"] = tot_c / tot_i if tot_i else np.nan
        r["cells_contra_heavier"] = int((g.contra_synapses
                                         > g.ipsi_synapses).sum())
        r["cells_ipsi_heavier"] = int((g.contra_synapses
                                       < g.ipsi_synapses).sum())
        rows.append(r)
    return pd.DataFrame(rows)


def gate_symmetry_against_20(sym):
    """The 14 hub types must reproduce the published symmetry table."""
    s20 = pd.read_csv(SYM20).set_index("pre_key")
    bad, matched = [], 0
    for r in sym.itertuples():
        if r.pre_key not in s20.index:
            continue
        matched += 1
        x = s20.loc[r.pre_key]
        for col, mine in (("ipsi_synapses", r.ipsi_synapses),
                          ("contra_synapses", r.contra_synapses),
                          ("neurons", r.neurons)):
            if abs(float(getattr(x, col)) - float(mine)) > 0.5:
                bad.append(f"{r.pre_key}/{col} {mine} != {getattr(x, col)}")
    if bad:
        fail("symmetry differs from `20`: " + "; ".join(bad[:6]))
    if matched != len(s20):
        fail(f"only {matched} of {len(s20)} `20` types head a top-5 list")
    return int(len(s20)), float(s20.contra_synapses.sum() / s20.ipsi_synapses.sum())


def dedup_table(e, sym):
    """One row per upstream type that heads any clock type's top-5 list."""
    top5 = e[e.rank_in_clock_by_synapses <= TOP_N]
    rows = []
    for k, g in top5.groupby("pre_key"):
        all_edges = e[e.pre_key == k]
        x = sym[sym.pre_key == k]
        x = x.iloc[0] if len(x) else None
        rows.append({
            "pre_key": k,
            "pre_display": all_edges.pre_display.iloc[0],
            "pre_class": all_edges.pre_class.iloc[0],
            "clock_types_in_top5": int(len(g)),
            "clock_types_in_top5_list": ";".join(
                sorted(g.clock_type, key=TYPE32.index)),
            "best_rank_in_any_top5": int(g.rank_in_clock_by_synapses.min()),
            "synapses_in_top5_rows": float(g.weight.sum()),
            "mean_share_of_clock_input_in_top5":
                float(g.share_of_clock_input.mean()),
            "max_enrichment": float(g.enrichment.max()),
            "banc_supported_top5_rows": int(g.banc_direct.sum()),
            "clock_types_shared_total": int(all_edges.clock_type.nunique()),
            "clock_types_shared_list": ";".join(
                sorted(all_edges.clock_type.unique(), key=TYPE32.index)),
            "synapses_fm_mean_all": float(all_edges.weight.sum()),
            "targets_FAFB": int(all_edges.targets_FAFB.sum()),
            "targets_MCNS": int(all_edges.targets_MCNS.sum()),
            "targets_mean": float(all_edges.targets_mean.sum()),
            "banc_supported_edges_all": int(all_edges.banc_direct.sum()),
            "neurons": 0 if x is None else int(x.neurons),
            "neurons_FAFB": 0 if x is None else int(x.neurons_FAFB),
            "neurons_MCNS": 0 if x is None else int(x.neurons_MCNS),
            "ipsi_synapses": None if x is None else float(x.ipsi_synapses),
            "contra_synapses": None if x is None else float(x.contra_synapses),
            "symmetry_factor": None if x is None else float(x.symmetry_factor),
            "symmetry_FAFB": None if x is None else float(x.symmetry_FAFB),
            "symmetry_MCNS": None if x is None else float(x.symmetry_MCNS),
            "cells_contra_heavier": 0 if x is None
            else int(x.cells_contra_heavier),
            "cells_ipsi_heavier": 0 if x is None else int(x.cells_ipsi_heavier),
        })
    d = pd.DataFrame(rows)
    d["share_of_pool"] = d.synapses_fm_mean_all / float(e.weight.sum())
    d["rank_by_synapses_all"] = d.synapses_fm_mean_all.rank(
        ascending=False).astype(int)
    return d.sort_values(["synapses_fm_mean_all", "clock_types_in_top5"],
                         ascending=False).reset_index(drop=True)


#: the five columns the user asked for, in that order
SUM_COLS = ["pre_key", "clock_type", "symmetry_fm_mean", "ipsi_fm_mean",
            "contra_fm_mean"]


def edge_tables(e, edge_sym):
    """`36`: the five requested columns over the FM-shared edges.

    One row per (upstream type, target clock type) of `10`, so a type's
    symmetry is read where it actually lands rather than pooled over every
    clock type it touches. `symmetry_fm_mean` is the AVERAGE OF THE TWO
    VOLUME FACTORS (contra/ipsi in FAFB, contra/ipsi in male-CNS), which is
    what `20` calls `mean_dataset_factor`; `symmetry_pooled` in `37` is the
    ratio of the two-volume sums, which is what `34` reports. Counts are the
    FAFB+male-CNS mean of that volume's raw ipsi/contra synapses.
    """
    shared = e[["pre_key", "clock_type", "weight", "banc_direct", "nt_label",
                "targets_mean", "enrichment", "rank_in_clock_by_synapses"]]
    d = shared.merge(edge_sym, on=["pre_key", "clock_type"], how="left")
    n_empty = int(d.ipsi_fm_mean.isna().sum())
    for c in ("ipsi_fm_mean", "contra_fm_mean", "clock_synapses_fm_mean",
              "ipsi_synapses_FAFB", "contra_synapses_FAFB",
              "ipsi_synapses_MCNS", "contra_synapses_MCNS", "cells",
              "cells_FAFB", "cells_MCNS", "cells_contra_heavier",
              "cells_ipsi_heavier"):
        if c in d:
            d[c] = d[c].fillna(0.0)
    d["no_bilateral_mass"] = d.clock_synapses_fm_mean == 0
    #: each type's rows stay together, ordered by the type's whole clock mass
    mass = (edge_sym.groupby("pre_key").clock_synapses_fm_mean.sum()
            .rename("type_clock_mass"))
    d = d.join(mass, on="pre_key").sort_values(
        ["type_clock_mass", "pre_key", "contra_fm_mean"],
        ascending=[False, True, False]).reset_index(drop=True)
    detail = edge_sym.copy()
    sh = set(zip(e.pre_key, e.clock_type))
    detail["fm_shared_edge"] = [(k, c) in sh for k, c
                                in zip(detail.pre_key, detail.clock_type)]
    top5 = set(e[e.rank_in_clock_by_synapses <= TOP_N].pre_key)
    detail["in_top5_list"] = detail.pre_key.isin(top5)
    return d, detail, n_empty


def cells_table(e):
    """The individual bilateral neurons at the top of each clock type."""
    shared = set(zip(e.clock_type, e.pre_key))
    rows = []
    for lab, safe in VOL_LABEL.items():
        d = pd.read_csv(ROOT / "tables" / f"01_bilateral_neurons_{safe}.csv",
                        dtype={"bodyId_pre": str})
        d = d[d.pass_1pct].copy()
        d = d[[(t, k) in shared for t, k in zip(d.clock_type, d.pre_key)]]
        for ct, g in d.groupby("clock_type"):
            g = g.sort_values(["syn_total", "n_targets"], ascending=False)
            # the clock's top-5 types, so a cell row says which of them it
            # belongs to and whether it is that type's leading body here
            lead = (g.sort_values("syn_total", ascending=False)
                    .groupby("pre_key").head(1).pre_key.tolist()[:TOP_N])
            type_rank = {k: i + 1 for i, k in enumerate(lead)}
            within = (g.groupby("pre_key").cumcount() + 1)
            for rank, r in enumerate(g.head(TOP_N).itertuples(), start=1):
                pos = int(type_rank.get(r.pre_key, 0))
                rows.append({
                    "dataset": lab, "clock_type": ct, "rank": rank,
                    "bodyId_pre": r.bodyId_pre, "pre_key": r.pre_key,
                    "pre_display": r.pre_display, "pre_class": r.pre_class,
                    "pre_soma_side": r.pre_soma_side, "pre_nt": r.pre_nt,
                    "bilateral_synapses": float(r.syn_total),
                    "ipsi_syn": float(r.ipsi_syn),
                    "contra_syn": float(r.contra_syn),
                    "n_targets": int(r.n_targets),
                    "n_targets_L": int(r.n_targets_L),
                    "n_targets_R": int(r.n_targets_R),
                    "clock_type_rank_of_its_type": pos,
                    "rank_within_pre_key": int(within.loc[r.Index]),
                    "is_leading_cell_of_its_type": bool(
                        within.loc[r.Index] == 1),
                    "share_of_clock_synapses": (
                        float(r.syn_total)
                        / float(g.syn_total.sum()) if g.syn_total.sum()
                        else np.nan),
                })
    return pd.DataFrame(rows)


def summary(e, cells):
    rows = []
    for ct, g in e.groupby("clock_type"):
        top = g.nsmallest(TOP_N, "rank_in_clock_by_synapses")
        enr = g.loc[g.enrichment.idxmax()]
        rows.append({
            "clock_type": ct,
            "family": m202.family_of(ct),
            "upstream_types_fmshared": int(len(g)),
            "top5_or_fewer": int(len(top)),
            "fm_mean_synapses_total": float(g.weight.sum()),
            "top5_share_of_input": float(top.weight.sum() / g.weight.sum()),
            "top5_types": ";".join(top.pre_key),
            "top5_synapses": ";".join(f"{x:,.1f}" for x in top.weight),
            "top5_enrichment": ";".join(f"{x:.2f}" for x in top.enrichment),
            "most_enriched_type": enr.pre_key,
            "most_enriched_value": float(enr.enrichment),
            "most_enriched_synapses": float(enr.weight),
            "banc_supported_edges": int(g.banc_direct.sum()),
            "cells_FAFB": int(cells[(cells.dataset == "FAFB")
                                    & (cells.clock_type == ct)].bodyId_pre
                              .nunique()),
            "cells_MCNS": int(cells[(cells.dataset == "MCNS")
                                    & (cells.clock_type == ct)].bodyId_pre
                              .nunique()),
            "cells_BANC": int(cells[(cells.dataset == "BANC")
                                    & (cells.clock_type == ct)].bodyId_pre
                              .nunique()),
        })
    out = pd.DataFrame(rows)
    out["_o"] = out.clock_type.map({t: i for i, t in enumerate(TYPE32)})
    return out.sort_values("_o").drop(columns="_o").reset_index(drop=True)


def concentrated(e):
    return e[(e.enrichment >= CONC_ENRICH) & (e.p_T_of_clock >= CONC_P)
             & (e.weight >= CONC_SYN)].sort_values("enrichment",
                                                   ascending=False)


#: the clocks the user asks about by name, in reporting order
FOCUS_CLOCKS = ("5th-LNv", "LNd_CRY+_ITP+", "DN1pA")
FOCUS_TOP = 3


def rank_pair_table(e):
    """Every FM-shared edge with its within-clock synapse and coverage rank.

    The two rankings answer different questions: synapses weight the cells
    that are strongest, coverage weights those that touch the most clock
    neurons of that type. `13`/`29` rank the pan-clock list by coverage;
    within a clock type the same quantity is `n_targets_L + n_targets_R`
    averaged over the two volumes.
    """
    rows = []
    for ct, g in e.groupby("clock_type"):
        for r in g.sort_values("rank_in_clock_by_synapses").itertuples():
            rows.append({
                "clock_type": ct,
                "rank_by_synapses": int(r.rank_in_clock_by_synapses),
                "rank_by_coverage": int(r.rank_in_clock_by_coverage),
                "rank_shift_cov_minus_syn": int(r.rank_in_clock_by_synapses
                                                - r.rank_in_clock_by_coverage),
                "top3_by_synapses": bool(r.rank_in_clock_by_synapses
                                         <= FOCUS_TOP),
                "top3_by_coverage": bool(r.rank_in_clock_by_coverage
                                         <= FOCUS_TOP),
                "in_focus_clock": bool(ct in FOCUS_CLOCKS),
                "pre_key": r.pre_key, "pre_display": r.pre_display,
                "pre_class": r.pre_class,
                "synapses_fm_mean": float(r.weight),
                "targets_FAFB": int(r.targets_FAFB),
                "targets_MCNS": int(r.targets_MCNS),
                "coverage_targets_mean": float(r.targets_mean),
                "share_of_clock_input": float(r.share_of_clock_input),
                "enrichment": float(r.enrichment),
                "banc_direct": bool(r.banc_direct),
                "nt_label": r.nt_label,
                "upstream_types_in_clock": int(len(g)),
            })
    return pd.DataFrame(rows)


def gate_rank_pairs(pairs, e):
    """Both rank columns must be a unique 1..n permutation per clock type,
    and the synapse order must be exactly `30`'s."""
    bad = []
    for ct, g in pairs.groupby("clock_type"):
        for col in ("rank_by_synapses", "rank_by_coverage"):
            got = sorted(int(x) for x in g[col])
            if got != list(range(1, len(g) + 1)):
                bad.append(f"{ct}/{col} = {got}, expected 1..{len(g)}")
        want = (e[e.clock_type == ct].sort_values("rank_in_clock_by_synapses")
                .pre_key.tolist())
        if g.sort_values("rank_by_synapses").pre_key.tolist() != want:
            bad.append(f"{ct}: synapse order differs from `30`/`31`")
    if len(pairs) != len(e):
        bad.append(f"{len(pairs)} rows for {len(e)} edges")
    missing = [c for c in FOCUS_CLOCKS if c not in set(pairs.clock_type)]
    if missing:
        bad.append(f"focus clocks absent: {missing}")
    if bad:
        fail("rank pair table: " + "; ".join(bad[:6]))
    return pairs.groupby("clock_type").size().to_dict()


def readme(e, top5, cells, summ, dedup, hub_pool, n20, esum, n_diff, n_empty,
           edetail, mass_all, mass_shared, pairs):
    lines = [
        "# `enrichment/` — per-clock-type top-5 bilateral upstream",
        "",
        "Each clock type's FM-shared strict bilateral upstream types,"
        " ranked by synapse mass, with the enrichment ratio",
        "`p_T(C) / b(C)` — how much of this upstream type's clock-directed",
        "mass goes to C, against how much of the whole bilateral input pool",
        "C receives. 1.0 is proportionate; > 1 means C is a preferred target.",
        "",
        f"**{len(e)} FM-shared edges over {e.clock_type.nunique()} clock",
        f"types.** {int((e.groupby('clock_type').size() >= TOP_N).sum())} of",
        "the 31 clock types have at least 5 FM-shared upstream types, so for",
        "most of them the top-5 list is the complete list.",
        "",
        "## Top-5 per clock type",
        "",
        "| clock type | # | upstream type | FM-mean syn | share of clock |"
        " enrichment | enr. rank | targets F/M | BANC |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for r in top5.itertuples():
        lines.append(
            f"| {r.clock_type} | {int(r.rank_in_clock_by_synapses)} | "
            f"{r.pre_display} | {r.weight:,.1f} | "
            f"{100 * r.share_of_clock_input:.1f} % | {r.enrichment:.2f} | "
            f"{int(r.rank_in_clock_by_enrichment)} | {int(r.targets_FAFB)} / "
            f"{int(r.targets_MCNS)} | {'yes' if r.banc_direct else 'no'} |")
    lines += [
        "",
        "## Synapse rank vs coverage rank, inside each clock type",
        "",
        "`tables/38` gives every FM-shared edge its within-clock position in",
        "both orders: **synapses** (FM-mean mass) and **coverage** (distinct",
        "clock target neurons of that type, `n_targets_L + n_targets_R`",
        "averaged over FAFB and male-CNS — the same quantity `13`/`29` rank",
        "the pan-clock list by). For the three clocks the article names:",
        "",
        "| clock type | upstream type | by synapses | FM-mean syn | by coverage | coverage F/M |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for ct in FOCUS_CLOCKS:
        g = pairs[pairs.clock_type == ct]
        for r in g.sort_values("rank_by_synapses").itertuples():
            lines.append(
                f"| {ct} | {r.pre_display} | "
                f"{int(r.rank_by_synapses)} | {r.synapses_fm_mean:,.1f} | "
                f"{int(r.rank_by_coverage)} | {int(r.targets_FAFB)} / "
                f"{int(r.targets_MCNS)} |")
    counts = {c: int((pairs.clock_type == c).sum()) for c in FOCUS_CLOCKS}
    lines += [
        "",
        f"List lengths matter here: **5th-LNv has {counts['5th-LNv']}**",
        f"FM-shared upstream type, **LNd_CRY+_ITP+ {counts['LNd_CRY+_ITP+']}**",
        f"and **DN1pA {counts['DN1pA']}**, so the first two top-3s are the",
        "whole list rather than a cut — 5th-LNv's only bilateral upstream in",
        "this basis is aMe12, which is exactly why the hub types were added",
        "to the top-10 network (`205`). DN1pA is the only one of the three",
        "where the two orders actually re-rank the top-3.",
        "The pan-clock pair of top-10s is `204`'s",
        "`tables/29_top10_rank_comparison.csv` (65 types, both ranks plus",
        "per-volume and BANC-supported rank variants).",
        "",
        "## Preferred targets",
        "",
        f"Edges where **at least {100 * CONC_P:.0f} % of the upstream type's",
        f"clock-directed mass lands on this one clock type**, the enrichment",
        f"is >= {CONC_ENRICH:g} and the weight is >= {CONC_SYN:.0f} FM-mean",
        "synapses. The mass condition matters: most upstream types touch only",
        "one to three clock types, so `p_T(C)` is 1 for a single-target type",
        "and enrichment alone would call every one of them preferred. `share",
        "of clock` is the other side — what fraction of that clock type's",
        "bilateral input the type carries.",
        "",
        "| clock type | upstream type | FM-mean syn | enrichment | share of"
        " the type's clock mass |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    hit = concentrated(e)
    for r in hit.itertuples():
        lines.append(
            f"| {r.clock_type} | {r.pre_display} | {r.weight:,.1f} | "
            f"{r.enrichment:.2f} | {100 * r.p_T_of_clock:.1f} % |")
    lines += [
        "",
        "## Leading bilateral cells per clock type",
        "",
        "`32` lists the top-5 individual bodies per clock type per dataset —",
        "the neurons with synapses on both sides of that clock type. Their",
        "ipsi/contra split is carried so the side question is visible in the",
        "same row (`ipsi_syn` is on the cell's own soma side). A clock type's",
        "top-5 cells are often five bodies of one or two upstream types —",
        "`clock_type_rank_of_its_type` says which top-5 type each belongs to,",
        "`rank_within_pre_key` its order inside that type, and filtering to",
        "`is_leading_cell_of_its_type` gives the one-cell-per-type view.",
        "",
        "| clock type | FAFB cells | MCNS cells | BANC cells | top-5 share of"
        " input | types in the top-5 |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in summ.itertuples():
        lines.append(
            f"| {r.clock_type} | {int(r.cells_FAFB)} | {int(r.cells_MCNS)} | "
            f"{int(r.cells_BANC)} | {100 * r.top5_share_of_input:.1f} % | "
            f"{r.top5_types} |")
    lines += [
        "",
        "## Deduplicated: one row per upstream type, with symmetry",
        "",
        "The list above repeats a type under every clock type that ranks it.",
        "This is the same set collapsed to one row per type — " + str(len(dedup))
        + " types — with its clock reach (types and target neurons), its",
        "FM-mean synapse mass over ALL its FM-shared clock edges, and the",
        "symmetry of its strict bilateral cells (`208`'s rule: ipsi = clock",
        "synapses on the cell's own soma side, contra = the other side,",
        "factor = contra / ipsi, raw weights, autapses removed, FAFB +",
        "male-CNS pooled; the " + str(n20) + " hub types are gated to "
        "reproduce `20`).",
        "",
        "| upstream type | class | in top-5 of | all shared clock types | targets F/M | FM-mean syn | cells F/M | ipsi | contra | sym | sym F / M |",
        "| --- | --- | ---: | ---: | --- | ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for r in dedup.itertuples():
        lines.append(
            f"| {r.pre_key} | {r.pre_class} | {int(r.clock_types_in_top5)} | "
            f"{int(r.clock_types_shared_total)} | {int(r.targets_FAFB)} / "
            f"{int(r.targets_MCNS)} | {r.synapses_fm_mean_all:,.1f} | "
            f"{int(r.neurons_FAFB)} / {int(r.neurons_MCNS)} | "
            f"{r.ipsi_synapses:,.0f} | {r.contra_synapses:,.0f} | "
            f"{r.symmetry_factor:.2f} | {r.symmetry_FAFB:.2f} / "
            f"{r.symmetry_MCNS:.2f} |")
    lines += [
        "",
        f"- Pooled over the {len(dedup)} types: "
        f"{dedup.ipsi_synapses.sum():,.0f} ipsi / "
        f"{dedup.contra_synapses.sum():,.0f} contra = "
        f"{dedup.contra_synapses.sum() / dedup.ipsi_synapses.sum():.3f}; "
        f"{int((dedup.symmetry_factor < 1).sum())} types are ipsi-heavier, "
        f"{int((dedup.symmetry_factor > 1).sum())} contra-heavier. The "
        f"{n20} top-10+hub types (`20`) pool to {hub_pool:.3f}, so this "
        "wider list is the more ipsilateral of the two.",
        f"- Most ipsilateral: " + ", ".join(
            f"{r.pre_key} {r.symmetry_factor:.2f}"
            for r in dedup.nsmallest(3, "symmetry_factor").itertuples())
        + "; most contralateral: " + ", ".join(
            f"{r.pre_key} {r.symmetry_factor:.2f}"
            for r in dedup.nlargest(3, "symmetry_factor").itertuples()) + ".",
        "- `tables/35` keeps the per-cell symmetry behind these rows, so a",
        "  type-level factor can always be read back to the bodies that made",
        "  it.",
        "",
        "## Per-edge symmetry — the same mass by target clock type",
        "",
        "`tables/36` is the five-column view: upstream type, the clock type",
        "the mass lands on, the symmetry factor as the **average of the FAFB",
        "and male-CNS factors**, and the ipsi / contra synapse counts as the",
        "**FAFB+male-CNS mean of the two volumes' raw counts**. Counts are",
        "the strict bilateral cells of the type, restricted to that clock",
        "type.",
        "",
        "Read `36` as a subset, not a partition: the 132 FM-shared edges",
        f"carry **{100 * mass_shared / mass_all:.1f} %** of those cells'",
        f"clock mass ({mass_shared:,.0f} of {mass_all:,.0f} FM-mean",
        "synapses), because the rest lands on clock types below the 1 %",
        "gate. So a type's `36` rows do NOT add up to its `34` row — `34`",
        "sees every clock type its cells contact, and `37` lists all of",
        f"those {len(edetail)} rows. The two frames are gated to reconcile",
        "over the full set, per volume.",
        "",
        f"- {len(esum)} rows, one per FM-shared edge; the averaged factor",
        f"  and the pooled factor differ by more than 10 % on {n_diff} of",
        "  them, because averaging two per-volume ratios lets a volume with",
        "  a small ipsi count weigh as much as a large one.",
        f"- Median factor {esum.symmetry_fm_mean.median():.2f}, range "
        f"{esum.symmetry_fm_mean.min():.2f} "
        f"({esum.loc[esum.symmetry_fm_mean.idxmin(), 'pre_key']} → "
        f"{esum.loc[esum.symmetry_fm_mean.idxmin(), 'clock_type']}) to "
        f"{esum.symmetry_fm_mean.max():.2f} "
        f"({esum.loc[esum.symmetry_fm_mean.idxmax(), 'pre_key']} → "
        f"{esum.loc[esum.symmetry_fm_mean.idxmax(), 'clock_type']}); "
        f"{int((esum.symmetry_fm_mean < 1).sum())} edges ipsi-heavier, "
        f"{int((esum.symmetry_fm_mean > 1).sum())} contra-heavier.",
        ("- " + f"{n_empty} edges carry no bilateral-cell mass at all "
         "(their type edge comes from the gated non-bilateral cells), so "
         "their ipsi/contra row is 0 / 0 and the factor is empty.")
        if n_empty else
        "- Every edge carries bilateral-cell mass, so no factor is empty.",
        "",
        "| upstream type | clock type | sym (avg) | ipsi (FM mean) | contra (FM mean) |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for r in esum.head(24).itertuples():
        f = "—" if pd.isna(r.symmetry_fm_mean) else f"{r.symmetry_fm_mean:.2f}"
        lines.append(f"| {r.pre_key} | {r.clock_type} | {f} | "
                     f"{r.ipsi_fm_mean:,.1f} | {r.contra_fm_mean:,.1f} |")
    lines += [
        "",
        f"(first 24 of {len(esum)} rows; `tables/36` holds them all, each",
        "type's rows kept together and ordered by the type's whole clock",
        "mass. `tables/37` adds the per-volume counts, both factor",
        "definitions, the cell counts and the clock types the FM-shared set",
        "does not list but the same cells still contact.)",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/30_top5_upstream_types_by_clock_type.csv` | the top-5 per clock type by mass |",
        "| `tables/31_upstream_type_enrichment_all_edges.csv` | all 132 FM-shared edges with the three shares and both ranks |",
        "| `tables/32_top5_upstream_cells_by_clock_type.csv` | top-5 bilateral bodies per clock type per dataset |",
        "| `tables/33_clock_type_enrichment_summary.csv` | per clock type: totals, top-5 list, most enriched type |",
        "| `tables/34_top5_upstream_types_deduplicated.csv` | one row per upstream type: clock reach, mass, symmetry |",
        "| `tables/35_symmetry_by_cell_deduplicated.csv` | the per-cell ipsi/contra behind table 34 |",
        "| `tables/36_edge_symmetry_summary.csv` | type, clock type, avg-factor symmetry, FM-mean ipsi/contra |",
        "| `tables/37_edge_symmetry_detail.csv` | the same edges with per-volume counts, both factors, cell counts |",
        "| `tables/38_clock_type_synapse_vs_coverage_rank.csv` | every edge with its within-clock rank by synapses and by coverage |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "DROCAT_ROOT=<DROCAT> PYTHONNOUSERSITE=1 PYTHONPATH=<DROCAT>/src:<DROCAT> \\",
        "  <drocat python> analysis/228_clock_upstream_enrichment.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def gate_edge_symmetry(esum, edetail, per_cell, sym_all, e):
    """The edge cut must add back up to the type cut, row for row."""
    if len(esum) != len(e):
        fail(f"`36` has {len(esum)} rows for {len(e)} FM-shared edges")
    if esum.duplicated(["pre_key", "clock_type"]).any():
        fail("`36` repeats a (type, clock type) pair")
    vol = {lab: (per_cell[per_cell.dataset == lab]
                 .groupby("pre_key")[["ipsi_synapses", "contra_synapses"]]
                 .sum()) for lab in ("FAFB", "MCNS")}
    bad = []
    for k, x in edetail.groupby("pre_key"):
        for lab in ("FAFB", "MCNS"):
            for col in ("ipsi", "contra"):
                mine = float(x[f"{col}_synapses_{lab}"].sum())
                want = float(vol[lab].loc[k, f"{col}_synapses"]) \
                    if k in vol[lab].index else 0.0
                if abs(mine - want) > 0.5:
                    bad.append(f"{k}/{lab}/{col} {mine} != {want}")
    if bad:
        fail("per-edge symmetry does not add up to the type rows: "
             + "; ".join(bad[:6]))
    for r in sym_all.itertuples():
        edge_sum = float(edetail[edetail.pre_key == r.pre_key]
                         .clock_synapses_fm_mean.sum()) * 2.0
        if abs(edge_sum - r.clock_synapses) > 1.0:
            fail(f"{r.pre_key}: edge mass {edge_sum} != type mass "
                 f"{r.clock_synapses}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[228] upstream enrichment — {datetime.now():%Y-%m-%d %H:%M:%S}")
    e = base_edges()
    top5 = e[e.rank_in_clock_by_synapses <= TOP_N]
    cells = cells_table(e)
    summ = summary(e, cells)
    keys = sorted(e[e.rank_in_clock_by_synapses <= TOP_N].pre_key.unique())
    all_keys = sorted(e.pre_key.unique())
    sym_all, per_cell, edge_sym = symmetry_for(all_keys)
    sym = sym_all[sym_all.pre_key.isin(keys)].reset_index(drop=True)
    sym_cells = per_cell[per_cell.pre_key.isin(keys)].reset_index(drop=True)
    esum_full, edetail, n_empty = edge_tables(e, edge_sym)
    esum = esum_full[SUM_COLS]
    lr = np.log(esum_full.symmetry_fm_mean / esum_full.symmetry_pooled)
    n_diff = int(lr.abs().gt(0.1).sum())
    gate_edge_symmetry(esum_full, edetail, per_cell, sym_all, e)
    n20, hub_pool = gate_symmetry_against_20(sym)
    dedup = dedup_table(e, sym)
    if len(dedup) != len(keys):
        fail(f"dedup table has {len(dedup)} rows for {len(keys)} listed types")
    log(f"[228] dedup: {len(dedup)} unique upstream types across the top-5 "
        f"lists; symmetry computed for all ({n20} gated against `20`)")
    e.to_csv(TABLES / "31_upstream_type_enrichment_all_edges.csv", index=False)
    top5.to_csv(TABLES / "30_top5_upstream_types_by_clock_type.csv",
               index=False)
    cells.to_csv(TABLES / "32_top5_upstream_cells_by_clock_type.csv",
                 index=False)
    summ.to_csv(TABLES / "33_clock_type_enrichment_summary.csv", index=False)
    dedup.to_csv(TABLES / "34_top5_upstream_types_deduplicated.csv",
                 index=False)
    sym_cells.to_csv(TABLES / "35_symmetry_by_cell_deduplicated.csv",
                     index=False)
    esum.to_csv(TABLES / "36_edge_symmetry_summary.csv", index=False)
    edetail.to_csv(TABLES / "37_edge_symmetry_detail.csv", index=False)
    pairs = rank_pair_table(e)
    gate_rank_pairs(pairs, e)
    pairs.to_csv(TABLES / "38_clock_type_synapse_vs_coverage_rank.csv",
                 index=False)
    for c in FOCUS_CLOCKS:
        g = pairs[pairs.clock_type == c]
        log(f"[228] {c} ({len(g)} upstream types): by synapses "
            + ", ".join(f"{int(r.rank_by_synapses)}.{r.pre_key}"
                        for r in g.sort_values("rank_by_synapses").itertuples())
            + " | by coverage "
            + ", ".join(f"{int(r.rank_by_coverage)}.{r.pre_key}"
                        for r in g.sort_values("rank_by_coverage").itertuples()))
    log(f"[228] rank pairs: {len(pairs)} rows over "
        f"{pairs.clock_type.nunique()} clock types; the two orders differ on "
        f"{int((pairs.rank_by_synapses != pairs.rank_by_coverage).sum())} edges")
    mass_all = float(edetail.clock_synapses_fm_mean.sum())
    mass_shared = float(edetail[edetail.fm_shared_edge]
                        .clock_synapses_fm_mean.sum())
    log(f"[228] edge symmetry: {len(esum)} rows (one per FM-shared edge, "
        f"{n_empty} with no bilateral-cell mass), {len(edetail)} clock-type "
        f"rows in detail; avg-vs-pooled factor differs >10 % on {n_diff}")
    log(f"[228] the FM-shared edges hold {mass_shared:,.0f} of "
        f"{mass_all:,.0f} FM-mean clock synapses of the bilateral cells "
        f"({100 * mass_shared / mass_all:.1f} %) — `36` is a subset, not a "
        f"partition of `34`")
    log(f"[228] edges {len(e)}; top-5 rows {len(top5)} over "
        f"{top5.clock_type.nunique()} clock types; cells {len(cells)}")
    conc = concentrated(e)
    log(f"[228] preferred targets (enrichment >= {CONC_ENRICH:g}, "
        f"p_T >= {CONC_P}, >= {CONC_SYN:.0f} syn): {len(conc)} — "
        + "; ".join(
            f"{r.clock_type}<-{r.pre_key} {r.enrichment:.1f}x"
            for r in conc.sort_values('enrichment', ascending=False)
            .head(8).itertuples()))
    if summ.top5_share_of_input.isna().any():
        fail("a clock type has no FM-shared input mass")
    if cells.clock_type.nunique() != e.clock_type.nunique():
        fail(f"cells cover {cells.clock_type.nunique()} clock types, the "
             f"edges cover {e.clock_type.nunique()}")
    if not set(cells.clock_type) <= set(e.clock_type):
        fail("a cell row sits on a clock type with no FM-shared edge")
    for lab in VOL_LABEL:
        sub = cells[cells.dataset == lab]
        if sub.empty and lab != "BANC":
            fail(f"{lab}: no bilateral cells at all")
    (OUT / "README.md").write_text(
        readme(e, top5, cells, summ, dedup, hub_pool, n20, esum, n_diff,
               n_empty, edetail, mass_all, mass_shared, pairs),
        encoding="utf-8")
    manifest = {
        "script": "analysis/228_clock_upstream_enrichment.py",
        "operation": "228 — per-clock-type top-5 bilateral upstream "
                     "enrichment",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "FM-shared strict bilateral edges of `10`; mass = FAFB+MCNS "
                "mean synapses; enrichment = p_T(C)/b(C) with p_T the share "
                "of the upstream type's clock-directed mass and b the clock "
                "type's share of the whole bilateral input pool; top-5 by "
                "mass, enrichment rank beside it",
        "counts": {"edges": int(len(e)), "clock_types": int(e.clock_type.nunique()),
                   "top5_rows": int(len(top5)),
                   "cells_rows": int(len(cells)),
                   "concentrated_edges": int(len(conc)),
                   "deduplicated_types": int(len(dedup)),
                   "symmetry_cells": int(len(sym_cells)),
                   "edge_symmetry_rows": int(len(esum)),
                   "edge_symmetry_detail_rows": int(len(edetail)),
                   "edge_symmetry_no_mass": int(n_empty),
                   "bilateral_clock_mass_fm_mean": mass_all,
                   "bilateral_clock_mass_on_shared_edges": mass_shared,
                   "shared_mass_share": round(mass_shared / mass_all, 4),
                   "rank_pair_rows": int(len(pairs)),
                   "rank_pair_orders_differ": int(
                       (pairs.rank_by_synapses != pairs.rank_by_coverage).sum()),
                   "symmetry_gated_types": n20},
        "files": [str((TABLES / n).relative_to(be.PROJECT)) for n in (
            "30_top5_upstream_types_by_clock_type.csv",
            "31_upstream_type_enrichment_all_edges.csv",
            "32_top5_upstream_cells_by_clock_type.csv",
            "33_clock_type_enrichment_summary.csv",
            "34_top5_upstream_types_deduplicated.csv",
            "35_symmetry_by_cell_deduplicated.csv",
            "36_edge_symmetry_summary.csv",
            "37_edge_symmetry_detail.csv",
            "38_clock_type_synapse_vs_coverage_rank.csv")]
        + [str((OUT / "README.md").relative_to(be.PROJECT))],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-enrichment")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 228 — per-clock-type top-5 bilateral upstream enrichment "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which bilateral upstream types carry each clock",
        "type's input, which are over-represented on it, and which",
        "individual bilateral bodies sit at the top of each list?",
        "",
        f"**Result.** {len(e)} FM-shared edges over "
        f"{e.clock_type.nunique()} clock types; the top-5 table is "
        f"{len(top5)} rows, and {int((e.groupby('clock_type').size() >= TOP_N).sum())}"
        "/31 clock types have 5 or more FM-shared upstream types, so the "
        "list is usually complete rather than a cut.",
        "",
        f"**Preferred targets (enrichment >= {CONC_ENRICH:g}, p_T >= "
        f"{CONC_P}, >= {CONC_SYN:.0f} FM-mean synapses).** "
        + "; ".join(f"{r.clock_type} <- {r.pre_key} {r.enrichment:.1f}x "
                    f"({r.weight:,.0f} syn, {100 * r.p_T_of_clock:.0f} % of "
                    "its clock mass)"
                    for r in conc.sort_values("enrichment",
                                              ascending=False).itertuples())
        + ".",
        "",
        f"**Deduplicated list.** {len(dedup)} unique upstream types head at "
        f"least one clock type's top-5; together they carry "
        f"{dedup.synapses_fm_mean_all.sum():,.0f} of "
        f"{e.weight.sum():,.0f} FM-mean synapses "
        f"({100 * dedup.synapses_fm_mean_all.sum() / e.weight.sum():.1f} %) "
        f"and their symmetry factors run "
        f"{dedup.symmetry_factor.min():.2f} to {dedup.symmetry_factor.max():.2f}"
        f" (pooled {dedup.contra_synapses.sum() / dedup.ipsi_synapses.sum():.3f}"
        f" = {dedup.contra_synapses.sum():,.0f} contra / "
        f"{dedup.ipsi_synapses.sum():,.0f} ipsi).",
        "",
        f"**Symmetry of that list.** "
        f"{int((dedup.symmetry_factor < 1).sum())} types are ipsi-heavier, "
        f"{int((dedup.symmetry_factor > 1).sum())} contra-heavier. Most "
        "ipsilateral: "
        + ", ".join(f"{r.pre_key} {r.symmetry_factor:.2f}" for r in dedup.nsmallest(
            3, "symmetry_factor").itertuples())
        + "; most contralateral: "
        + ", ".join(f"{r.pre_key} {r.symmetry_factor:.2f}" for r in dedup.nlargest(
            3, "symmetry_factor").itertuples())
        + f". Table `20`'s {n20} top-10+hub types pool to "
        f"{hub_pool:.3f}, so the per-clock-type list is the more "
        "ipsilateral of the two populations; those hub rows are gated to "
        "reproduce `20` cell for cell.",
        "",
        "**Method.** Mass is the FAFB+male-CNS mean synapse count of the",
        "FM-shared edge; enrichment is p_T(C)/b(C), both distributions",
        "summing to 1 (gated). Cells are `01`'s gated strict bilateral",
        "bodies on the FM-shared clock types, ranked by bilateral synapses,",
        "with the ipsi/contra split on the same row. Symmetry is `208`'s",
        "rule (ipsi = the cell's own soma side, contra = the other, raw",
        "weights, autapses removed, FAFB + male-CNS pooled) applied to",
        "every type in the deduplicated list.",
        "",
        "**Per-edge symmetry (`36`).** The same mass split by the clock type",
        f"it lands on: {len(esum)} rows, one per FM-shared edge, with the",
        "symmetry factor as the **average of the FAFB and male-CNS factors",
        "(`20`'s `mean_dataset_factor`)** and ipsi/contra as the FAFB+MCNS",
        f"**mean of the two volumes' raw counts**. `37` adds the per-volume",
        f"counts, both factor definitions and {len(edetail)} clock-type rows",
        "including targets outside the FM-shared set. "
        + (f"{n_empty} edges carry no bilateral-cell mass at all (their "
           "type edge comes from the gated non-bilateral cells)."
           if n_empty else
           "Every edge carries bilateral-cell mass, so no factor is empty. ")
        + "The averaged factor differs from the pooled one by more than "
        f"10 % on {n_diff} edges — averaging two",
        "ratios lets a small-ipsi volume count as much as a large one.",
        f"`36` is a subset, not a partition: the shared edges hold "
        f"{mass_shared:,.0f} of the {mass_all:,.0f} FM-mean clock synapses "
        f"of the bilateral cells ({100 * mass_shared / mass_all:.1f} %), so "
        "a type's `36` rows sum below its `34` row — `34` counts every clock "
        "type its cells contact. Gated to reconcile over the full edge set "
        "of `37`, per volume.",
        "",
        "**Tables.** `30` top-5 per clock type, `31` the 132-edge basis,",
        "`32` top-5 bilateral cells per clock type per dataset, `33` per",
        "clock type summary, `34` the deduplicated types with symmetry,",
        "`35` the per-cell symmetry behind `34`, `36` the requested",
        "type-by-clock-type symmetry summary, `37` its per-volume detail,",
        "`38` every edge with its within-clock rank by synapses and by",
        "coverage — all in",
        "`data/clock-upstream-2hop/bilateral/enrichment/tables/`.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']};",
        "script `analysis/228_clock_upstream_enrichment.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[228] record: {record}")
    log("[228] ALL GATES GREEN")


if __name__ == "__main__":
    main()
