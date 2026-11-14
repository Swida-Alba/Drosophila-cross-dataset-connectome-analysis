#!/usr/bin/env python
"""204 — top-10 bilateral non-clock upstream neurons, global and hub groups.

Question
    Across all clock types, which individual non-clock upstream neurons
    carry the most bilateral clock targets? And, separately, what are the
    top inputs to DN1pA and to 5th-LNv + LNd_CRY+_ITP+?

Inputs
    data/clock-upstream-2hop/bilateral/tables/05_top_upstream_neurons_<ds>.csv
        per-cell bilateral targets over all clock types.
    data/clock-upstream-2hop/bilateral/tables/08_hub_clock_upstream.csv
        per-cell targets for 5th-LNv, LNd_CRY+_ITP+ and DN1pA.
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
        FM-shared edge support, used only as table annotation.

Outputs
    data/clock-upstream-2hop/bilateral/top10/
      README.md, manifest.json
      tables/12_top10_bilateral_upstream.csv
      tables/13_top10_type_coverage.csv
      tables/17_top10_output_proportion.csv
      tables/18_top10_clock_output_fraction.csv
      tables/19_top10_clock_output_summary.csv
      tables/29_top10_rank_comparison.csv
      tables/41_fmshared_edge_cell_scopes.csv
      tables/42_selection_restricted_scope.csv
      tables/43_top14_coverage_bilateral_cells.csv
      tables/44_pool_share_bilateral_cells.csv
      tables/45_upstream_types_by_hub_bilateral_cells.csv
      tables/46_cumulative_coverage_top14.csv
      tables/47_cumulative_coverage_all_gated.csv
      tables/48_output_share_by_cell_bilateral.csv
      tables/49_cumulative_coverage_top14_types.csv
      tables/50_cumulative_coverage_all_gated_types.csv
      figures/top10_bilateral_upstream_FAFB.{png,svg}
      figures/top10_bilateral_upstream_MCNS.{png,svg}
      figures/top10_type_coverage_FMshared.{png,svg}
      figures/top10_type_coverage_scope_whole_type.{png,svg}
      figures/top10_type_coverage_scope_bilateral_cells.{png,svg}
      figures/top14_type_coverage_bilateral_cells.{png,svg}
      figures/top14_upstream_types_by_hub_bilateral_cells.{png,svg}
      figures/cumulative_coverage_top14_bilateral_cells.{png,svg}
      figures/cumulative_coverage_top14_types.{png,svg}
      figures/cumulative_coverage_all_gated_bilateral_cells.{png,svg}
      figures/cumulative_coverage_all_gated_types.{png,svg}
      figures/top10_clock_output_share_whole_type.{png,svg}
      figures/top10_clock_output_share_bilateral_cells.{png,svg}
    records/<date>_type_mapper-clock-upstream-top10/

Rule
    A neuron is included only as a strict bilateral non-clock upstream
    neuron. Ranking is by bilateral clock targets (sum across the clock
    types in the scope), ties by synapses. "Global" uses all clock types;
    "DN1pA" and "5th-LNv+LNd_CRY+_ITP+" are standalone scopes. FAFB and
    MCNS are separate because bodyIds are dataset-specific. BANC support
    columns count FM-shared edges of the row's upstream type, not targets.
    Table `29` answers the other ranking question over the same FM-shared
    edge set: rank the 65 upstream types by FM-mean clock synapses instead
    of by clock neurons reached. Ranks are ordinal (ties broken by the
    second key, then `pre_key`), the coverage ranking reproduces `13`
    exactly and is gated against it, and each volume's own synapse ranking
    is carried beside it as the stability check.
    **Two cell scopes, side by side and never merged.** The FM-shared edge a
    type carries is a whole-type number: `193` sums every gated cell of the
    type, including the cells that reach a clock type on one side only
    (`230`'s audit names them). `13` therefore keeps `targets`/`synapses`
    as published and adds `targets_bilateral_cells`,
    `synapses_bilateral_cells`, `neurons_all`, `neurons_bilateral`,
    `neurons_unilateral`, `natives_all`, `natives_bilateral`,
    `pre_display_bilateral_cells` and the two drop percentages, and `29` adds
    `rank_coverage_bilateral_cells` + `rank_synapses_bilateral_cells`;
    `figures/top10_type_coverage_scope_whole_type` and
    `figures/top10_type_coverage_scope_bilateral_cells` draw the pair as two
    standalone pages on a shared axis and a shared row order. The gate
    re-derives the whole-type numbers from the same cache and refuses any
    drift beyond 0.01, so the two scopes are one population measured twice,
    and the published ranking is untouched by construction.

    **One-scope view of the shipped selection.** `13`/`29` are top-10 and
    65-type tables that carry both scopes side by side, which is the wrong
    shape for `231`'s summary folder: it reports the **14** selected types
    (top-10 + `205`'s hub additions) counted only over the cells that reach a
    clock type on both sides. `43` is that population on that one scope, built
    by summing `41`'s per-edge bilateral columns — gated to reproduce `13`'s
    bilateral columns for the ten types they share — and `44` is `17`'s pool
    share at the same scope. `figures/top14_type_coverage_bilateral_cells`
    draws `43`. `45_upstream_types_by_hub_bilateral_cells.csv` separates the
    same population by hub group — for each group the selected types that
    reach its clock type(s) bilaterally, ranked on the bilateral synapses they
    spend there, labelled `in_top10` / `in_hub_top3_shipped` / `in_both` — and
    `figures/top14_upstream_types_by_hub_bilateral_cells` draws its four
    panels. No published table changes scope; these are additive.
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
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)
#: the SVG tick-grouping pass (axis spine + tick marks in one group)
m73 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m73_share", Path(__file__).with_name("73_custom_figures.py")))
m73.__spec__.loader.exec_module(m73)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "top10"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
HUB = ["5th-LNv", "LNd_CRY+_ITP+"]
CLASS_COLOR = {"central": "#1F4E79", "visual": "#D95F02",
               "sensory_other": "#1B9E77", "other": "#8C8C8C"}


DN1PA = "DN1pA"
HUB_CLOCKS = {"5th-LNv", "LNd_CRY+_ITP+"}


def log(*a):
    print(*a, flush=True)


def load(dataset):
    safe = SAFES[dataset]
    d05 = pd.read_csv(ROOT / "tables" /
                      f"05_top_upstream_neurons_{safe}.csv",
                      dtype={"bodyId_pre": str})
    d08 = pd.read_csv(ROOT / "tables" / "08_hub_clock_upstream.csv",
                      dtype={"bodyId_pre": str})
    d08 = d08[d08.dataset == dataset].copy()
    #: `05`/`08` carry the type-level display only; the native group of the
    #: individual cell comes from `01`, so a cell of AN_multi_92 is not
    #: labelled with the whole mapped type's two-native name
    d01 = pd.read_csv(ROOT / "tables" / f"01_bilateral_neurons_{safe}.csv",
                      dtype={"bodyId_pre": str})
    native = dict(zip(d01.bodyId_pre, d01.pre_native.astype(str)))
    return d05, d08, native


def frames(d05, d08, dataset, native):
    def cell_name(display, body):
        return restrict_display(display, {native.get(body, '')})
    out = []
    g = d05.sort_values(
        ["n_bilateral_clock_neurons", "syn_bilateral"],
        ascending=False).head(10)
    for rank, r in enumerate(g.itertuples(), 1):
        out.append({
            "dataset": dataset, "scope": "global", "rank": rank,
            "bodyId_pre": r.bodyId_pre, "pre_key": r.pre_key,
            "pre_display": r.pre_display,
            "pre_native": native.get(r.bodyId_pre, ""),
            "cell_display": cell_name(r.pre_display, r.bodyId_pre),
            "pre_soma_side": r.pre_soma_side,
            "pre_class": r.pre_class,
            "n_clock_types": int(r.n_bilateral_clock_types),
            "targets": int(r.n_bilateral_clock_neurons),
            "synapses": float(r.syn_bilateral),
        })
    dn = d08[d08.clock_type == "DN1pA"].sort_values(
        ["n_targets", "syn_total"], ascending=False).head(10)
    for rank, r in enumerate(dn.itertuples(), 1):
        out.append({
            "dataset": dataset, "scope": "DN1pA", "rank": rank,
            "bodyId_pre": r.bodyId_pre, "pre_key": r.pre_key,
            "pre_display": r.pre_display,
            "pre_native": native.get(r.bodyId_pre, ""),
            "cell_display": cell_name(r.pre_display, r.bodyId_pre),
            "pre_soma_side": r.pre_soma_side,
            "pre_class": r.pre_class, "n_clock_types": 1,
            "targets": int(r.n_targets), "synapses": float(r.syn_total),
        })
    grp = (d08[d08.clock_type.isin(HUB)]
           .groupby(["bodyId_pre", "pre_key", "pre_display",
                     "pre_soma_side", "pre_class"], as_index=False)
           .agg(n_clock_types=("clock_type", "nunique"),
                targets=("n_targets", "sum"),
                synapses=("syn_total", "sum"))
           .sort_values(["targets", "synapses"], ascending=False).head(10))
    for rank, r in enumerate(grp.itertuples(), 1):
        out.append({
            "dataset": dataset, "scope": "5th-LNv+LNd_CRY+_ITP+",
            "rank": rank, "bodyId_pre": r.bodyId_pre,
            "pre_key": r.pre_key, "pre_display": r.pre_display,
            "pre_native": native.get(r.bodyId_pre, ""),
            "cell_display": cell_name(r.pre_display, r.bodyId_pre),
            "pre_soma_side": r.pre_soma_side, "pre_class": r.pre_class,
            "n_clock_types": int(r.n_clock_types),
            "targets": int(r.targets), "synapses": float(r.synapses),
        })
    return pd.DataFrame(out)


def annotate_banc(table):
    e = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv")
    meta = (e.groupby("pre_key", as_index=False)
            .agg(fmshared_edges=("clock_type", "nunique"),
                 banc_direct_edges=("banc_direct", "sum")))
    table = table.merge(meta, on="pre_key", how="left")
    for c in ("fmshared_edges", "banc_direct_edges"):
        table[c] = table[c].fillna(0).astype(int)
    return table


def _prepare_volume(lab, keys, roster, snap):
    """One volume's gated cache pairs and strict-bilateral cell flags.

    Shared by `edge_scope` (the FM-shared edges) and
    `cumulative_coverage` (every gated bilateral pair), so the two
    readings walk the cache the same way: >=3 synapses, autapses out,
    clock targets on a known side, presynaptic cell not a clock neuron,
    and a cell counts for a clock type only when it reaches that type
    on both sides.
    """
    clock_of, _ = roster[lab]
    clock_ids = set(clock_of)
    m = m193.META[lab]
    cols = ["bodyId", "type", m["side_col"]]
    if lab == "MCNS":
        cols.append("rootSide")
    idx = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=cols)
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    side = [m193._side(v, lab) for v in idx[m["side_col"]]]
    if lab == "MCNS":
        side = [s if s != "U" else m193._side(r, lab)
                for s, r in zip(side, idx["rootSide"])]
    side_of = dict(zip(idx.bodyId, side))
    native_of = dict(zip(idx.bodyId, idx.type))
    canon = m193._canon_maker(lab, m["dsid"], snap)
    key = {b: (clock_of.get(b) or (canon(t) if t else ""))
           for b, t in zip(idx.bodyId, idx.type)}
    clock_side = {b: side_of.get(b, "U") for b in clock_ids}
    cache = pd.read_parquet(
        be.CACHE / m["safe"] / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"])
    cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    c = cache.groupby(["bodyId_pre", "bodyId_post"],
                      as_index=False).weight.sum()
    c = c[(c.weight >= 3) & (c.bodyId_pre != c.bodyId_post)]
    p = c[c.bodyId_post.isin(clock_ids)].copy()
    p["clock_type"] = p.bodyId_post.map(clock_of)
    p["post_side"] = p.bodyId_post.map(clock_side)
    p = p[p.post_side.isin(["L", "R"])]
    p = p[~p.bodyId_pre.isin(clock_ids)]
    p["pre_key"] = p.bodyId_pre.map(key)
    p = p[p.pre_key.isin(keys)]
    both = (p.groupby(["clock_type", "pre_key", "bodyId_pre"]).post_side
            .agg(lambda s: {"L", "R"} <= set(s)))
    strict = {(ct, k, b) for (ct, k, b), ok in both.items() if ok}
    return p, strict, clock_ids, native_of


def edge_scope():
    """Per FM-shared edge, and per type, whole-type vs strict-bilateral-cell reach.

    `10_fmshared_edges.csv` carries `193`'s **whole-type** numbers — its
    `pairs` frame covers every gated cell of the upstream type, so a type's
    coverage includes the clock contacts of cells that are themselves
    unilateral. This walks the same cache twice per edge: once over all cells
    of the type, once over only the cells that reach THAT clock type on both
    sides. The whole-type recomputation is gated to reproduce the published
    edge columns exactly, which is what makes the two scopes the same
    population measured twice rather than two different populations.

    The second frame counts **distinct neurons** per type (an edge-level cell
    count summed over clock types would count one cell once per clock type,
    which is what `cells_*` in the edge frame is), and names the native types
    behind each scope, because a mapped type can lose a whole native group
    when the unilateral cells drop out — FAFB's AN05B101 is
    `AN_multi_92` + `AN_multi_97`, and only `AN_multi_92` survives the
    bilateral-cells scope.
    """
    e = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv")
    edge_keys = set(zip(e.clock_type, e.pre_key))
    keys = set(e.pre_key)
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        m193.cs.fail(f"type mapper unavailable: {snap.metadata()}")
    rows, neuro = [], []
    for lab in ("FAFB", "MCNS"):
        p, strict, clock_ids, native_of = _prepare_volume(
            lab, keys, roster, snap)
        seen = set()
        for (ct, k), g in p.groupby(["clock_type", "pre_key"]):
            if (ct, k) not in edge_keys:
                continue
            seen.add((ct, k))
            cells = set(g.bodyId_pre)
            bil = {b for b in cells if (ct, k, b) in strict}
            gb = g[g.bodyId_pre.isin(bil)]
            rows.append({
                "dataset": lab, "clock_type": ct, "pre_key": k,
                "targets_all": int(g.bodyId_post.nunique()),
                "targets_bilateral_cells": int(gb.bodyId_post.nunique()),
                "syn_all": float(g.weight.sum()),
                "syn_bilateral_cells": float(gb.weight.sum()),
                "cells_all": len(cells), "cells_bilateral": len(bil),
            })
        # an FM-shared edge missing from a volume here would mean the cache
        # no longer carries its >=3 pairs at all — name it, never pad it
        lost = sorted(edge_keys - seen)
        if lost:
            m193.cs.fail(f"{lab}: {len(lost)} FM-shared edges have no >=3 "
                         f"pairs in the cache, e.g. {lost[:5]}")
        for k in sorted(keys):
            cts = {ct for ct, k2 in edge_keys if k2 == k}
            g = p[(p.pre_key == k) & (p.clock_type.isin(cts))]
            if not len(g):
                continue
            cells = set(g.bodyId_pre)
            bil = {b for b in cells if any((ct, k, b) in strict for ct in cts)}
            neuro.append({
                "dataset": lab, "pre_key": k,
                "neurons_all": len(cells), "neurons_bilateral": len(bil),
                "natives_all": ";".join(sorted({native_of.get(b, "")
                                                for b in cells})),
                "natives_bilateral": ";".join(sorted({native_of.get(b, "")
                                                      for b in bil})),
            })
    return pd.DataFrame(rows), pd.DataFrame(neuro)


def selected_keys():
    """The shipped selection: the published top-10 plus `205`'s hub additions.

    The additions are read from `205`'s node table (`15`'s `hub_group`), never
    hardcoded — the rule was *every* type feeding two hubs until 2026-11-05,
    when it became each hub's top-3 by synapses and the set grew to four.
    """
    top = pd.read_csv(ROOT / "top10" / "tables"
                      / "13_top10_type_coverage.csv", dtype={"pre_key": str})
    topkeys = set(top.pre_key)
    nodes = pd.read_csv(ROOT / "top10_hub" / "tables"
                        / "15_top10_hub_nodes.csv", dtype={"node": str})
    up = nodes[nodes.role == "upstream"]
    extras = set(up.loc[up.hub_group.astype(str).ne(""), "node"]) - topkeys
    allkeys = topkeys | extras
    if allkeys != set(up.node):
        m193.cs.fail(f"the selected set {sorted(allkeys)} is not `15`'s "
                     f"upstream node set {sorted(set(up.node))}")
    return topkeys, extras, allkeys, f"all_{len(allkeys)}"


def scope_by_type(sc):
    """FM-mean (FAFB+MCNS) reach per upstream type, both cell scopes."""
    g = (sc.groupby(["pre_key", "dataset"], as_index=False)
         .sum(numeric_only=True))
    w = (g.pivot(index="pre_key", columns="dataset",
                 values=[c for c in g.columns if c not in ("pre_key", "dataset")])
         .fillna(0))
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w.reset_index()
    out = {"pre_key": w.pre_key}
    for a in ("targets_all", "targets_bilateral_cells", "syn_all",
              "syn_bilateral_cells"):
        out[a] = (w.get(f"{a}_FAFB", 0) + w.get(f"{a}_MCNS", 0)) / 2.0
    for a in ("cells_all", "cells_bilateral"):
        out[a] = w.get(f"{a}_FAFB", 0) + w.get(f"{a}_MCNS", 0)
    return pd.DataFrame(out)


def neuron_by_type(nf):
    """Distinct neurons per type (FAFB+MCNS summed), both scopes, and the
    native names each scope involves."""
    out = []
    for k, g in nf.groupby("pre_key", sort=False):
        nat_all = {x for s in g.natives_all for x in str(s).split(";") if x}
        nat_bil = {x for s in g.natives_bilateral
                   for x in str(s).split(";") if x}
        if not nat_bil <= nat_all:
            m193.cs.fail(f"{k}: bilateral natives {sorted(nat_bil - nat_all)} "
                         "are not among the whole-type natives")
        out.append({
            "pre_key": k,
            "neurons_all": int(g.neurons_all.sum()),
            "neurons_bilateral": int(g.neurons_bilateral.sum()),
            "neurons_unilateral": int(g.neurons_all.sum()
                                       - g.neurons_bilateral.sum()),
            "natives_all": ";".join(sorted(nat_all)),
            "natives_bilateral": ";".join(sorted(nat_bil)),
        })
    return pd.DataFrame(out)


def restrict_display(display, natives):
    """`13`'s display name, trimmed to the natives still in play.

    The parenthetical in `13` is `202`'s naming, not `193._display`'s (that
    helper returns the bare core whenever one native equals the canonical
    name, which is the common male-CNS case), so the narrower scope is built
    by *removing* named natives that no longer contribute rather than by
    rebuilding the string. A name can only shrink, never grow.
    """
    core = str(display).split("(", 1)[0]
    if "(" not in str(display):
        return str(display)
    text = str(display)
    named = [x for x in text[text.index("(") + 1:text.rindex(")")].split("/")
             if x]
    keep = [n for n in named if n in natives]
    if len(keep) == len(named):
        return str(display)
    return core if not keep else f"{core}({'/'.join(keep)})"


def edge_scope_table(sc, e):
    """One row per FM-shared edge: its reach under both cell scopes."""
    w = (sc.pivot_table(index=["clock_type", "pre_key"], columns="dataset",
                        values=["targets_all", "targets_bilateral_cells",
                                "syn_all", "syn_bilateral_cells",
                                "cells_all", "cells_bilateral"],
                        aggfunc="sum").fillna(0))
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w.reset_index()
    for a in ("targets_all", "targets_bilateral_cells", "syn_all",
              "syn_bilateral_cells"):
        w[f"{a}_fm_mean"] = ((w.get(f"{a}_FAFB", 0.0)
                              + w.get(f"{a}_MCNS", 0.0)) / 2.0)
    w["cells_all"] = w.get("cells_all_FAFB", 0) + w.get("cells_all_MCNS", 0)
    w["cells_bilateral"] = (w.get("cells_bilateral_FAFB", 0)
                            + w.get("cells_bilateral_MCNS", 0))
    w["cells_unilateral"] = w.cells_all - w.cells_bilateral
    out = e[["clock_type", "pre_key", "pre_display", "pre_class", "weight",
             "ratio_adj", "banc_direct"]].merge(
        w, on=["clock_type", "pre_key"], how="left", validate="one_to_one")
    if out.syn_all_fm_mean.isna().any():
        m193.cs.fail(f"{int(out.syn_all_fm_mean.isna().sum())} FM-shared edges "
                     "have no scope rows")
    drift = (out.weight - out.syn_all_fm_mean).abs()
    if (drift > 1e-6).any():
        m193.cs.fail("the scope walk does not reproduce the published edge "
                     f"weight on {int((drift > 1e-6).sum())} edges")
    out["syn_share_bilateral"] = (out.syn_bilateral_cells_fm_mean
                                  / out.weight.replace(0, np.nan))
    return out


#: `205`'s hub rule, restated here only to REPLAY it under the second cell
#: scope — the shipped selection stays 205's, and the gate below proves the
#: replay reproduces it exactly before any comparison is drawn
HUB_GROUPS = {"DN1pA": ("DN1pA",),
              "5th-LNv+LNd_CRY+_ITP+": ("5th-LNv", "LNd_CRY+_ITP+"),
              "s-CPDN3d1": ("s-CPDN3d1",)}
HUB_TOP = 3


def _hub_pick(frame, syn_col, cts):
    return (frame[frame.clock_type.isin(cts)]
            .groupby("pre_key", as_index=False)
            .agg(syn=(syn_col, "sum"), hub_clocks=("clock_type", "nunique"))
            .sort_values(["syn", "hub_clocks", "pre_key"],
                         ascending=[False, False, True]))


#: `219`'s residual group: selected types that reach none of the three hubs
HUB_OTHER = "others"


def hub_split(sc_edge, g, rank):
    """Each hub group's own upstream types, separated, with the top-10 overlap.

    `43` ranks the 14 selected types as one list; this asks the hub's question
    instead — *which of the selected types feed this hub, and how strongly* —
    over the same strict bilateral cells. `205` selects on the whole-type edge,
    so every row carries both orders: `in_hub_top3_shipped` / `rank_shipped`
    (the membership and rank that put the type in the network) and
    `rank_in_hub` (what the hub actually receives from the type's bilateral
    cells). A type feeding two hubs appears once per hub, which is how SMP523's
    double credit stays visible, and `deck_group` is `219`'s priority
    assignment — DN1pA first, so SMP523 sits with DN1pA there. The fourth
    group, `others`, is the selected types that reach none of the three hubs;
    their rows are their whole bilateral clock output, since they have no hub
    to direct to.
    """
    topkeys, _extras, allkeys, _scope = selected_keys()
    e = sc_edge[sc_edge.pre_key.isin(allkeys)].copy()
    meta = g.set_index("pre_key")
    shipped, hub_clocks = {}, set()
    for name, cts in HUB_GROUPS.items():
        shipped[name] = list(_hub_pick(sc_edge, "syn_all_fm_mean",
                                       cts).head(HUB_TOP).pre_key)
        hub_clocks |= set(cts)
    nodes = pd.read_csv(ROOT / "top10_hub" / "tables" / "15_top10_hub_nodes.csv",
                        dtype={"node": str, "hub_group": str})
    up = nodes[nodes.role == "upstream"]
    with_hub = up[up.hub_group.notna()]
    added = set(with_hub.node) - set(meta.index[meta.selection == "top10"])
    through = {n: set(v) for n, v in
               with_hub.groupby("hub_group")["node"].apply(set).items()}
    for name, lst in shipped.items():
        if not set(lst) >= through.get(name, set()):
            m193.cs.fail(f"{name}: the re-derived top-3 {lst} does not cover "
                         f"`15`'s additions {sorted(through.get(name, set()))}")
    if added != {k for v in shipped.values() for k in v} - topkeys:
        m193.cs.fail(f"the shipped hub additions {sorted(added)} are not the "
                     "re-derived top-3 outside the top-10")
    rows = []
    reaches = {}
    for name, cts in HUB_GROUPS.items():
        sub = e[e.clock_type.isin(cts) & (e.cells_bilateral > 0)]
        reaches[name] = set(sub.pre_key)
        if not len(sub):
            m193.cs.fail(f"{name}: no selected type reaches it bilaterally")
        agg = (sub.groupby(["pre_key", "pre_display", "pre_class"],
                           as_index=False)
               .agg(n_clock_types=("clock_type", "nunique"),
                    targets=("targets_bilateral_cells_fm_mean", "sum"),
                    synapses=("syn_bilateral_cells_fm_mean", "sum"),
                    clocks=("clock_type", lambda s: ";".join(sorted(s)))))
        ship = (sub.groupby("pre_key", as_index=False)
                .agg(ship_syn=("syn_all_fm_mean", "sum"),
                     ship_cts=("clock_type", "nunique")))
        ship["rank_shipped"] = _ordinal(ship, ["ship_syn", "ship_cts"])
        agg = agg.merge(ship[["pre_key", "rank_shipped"]], on="pre_key")
        agg["hub_group"] = name
        agg["in_hub_top3_shipped"] = [k in shipped[name] for k in agg.pre_key]
        rows.append(agg)
    # the fourth group is `219`'s residual: selected types that reach none of
    # the three hubs, valued on their whole bilateral clock output
    rest = sorted(set(g.pre_key) - set().union(*reaches.values()))
    other = g[g.pre_key.isin(rest)].copy()
    other["hub_group"] = HUB_OTHER
    ship_all = rank.set_index("pre_key").synapses_fm_mean
    other["rank_shipped"] = _ordinal(
        other.assign(ship_syn=other.pre_key.map(ship_all)), ["ship_syn"])
    other["in_hub_top3_shipped"] = False
    other["clocks"] = other["clock_types"]
    rows.append(other)
    out = pd.concat(rows, ignore_index=True)
    out["in_top10"] = out.pre_key.isin(topkeys)
    out["in_both"] = out.in_hub_top3_shipped & out.in_top10
    for c in ("selection", "published_coverage_rank",
              "pre_display_bilateral_cells", "neurons_bilateral",
              "pre_class"):
        out[c] = meta[c].reindex(out.pre_key).values
    tot = meta.synapses.reindex(out.pre_key).values
    out["hub_share"] = [(s / t if h != HUB_OTHER else float("nan"))
                        for s, t, h in zip(out.synapses, tot, out.hub_group)]
    out = out.sort_values(["hub_group", "synapses", "n_clock_types",
                           "pre_key"],
                           ascending=[True, False, False, True])
    out["rank_in_hub"] = out.groupby("hub_group").cumcount() + 1
    def _deck_group(k):
        for n in HUB_GROUPS:
            if k in reaches[n]:
                return n
        return HUB_OTHER

    out["deck_group"] = [_deck_group(k) for k in out.pre_key]
    out = out[[
        "hub_group", "rank_in_hub", "rank_shipped", "pre_key",
        "pre_display_bilateral_cells", "pre_display", "pre_class", "selection",
        "published_coverage_rank", "in_top10", "in_hub_top3_shipped",
        "in_both", "deck_group", "n_clock_types", "clocks", "targets",
        "synapses", "hub_share", "neurons_bilateral"]]
    if out.groupby(["hub_group", "pre_key"]).size().max() > 1:
        m193.cs.fail("a type appears twice within one hub group")
    #: `219`'s priority grouping is the published partition of these 14 types
    grp = pd.read_csv(ROOT / "groups" / "tables"
                      / "24_upstream_type_groups.csv", dtype={"pre_key": str})
    mine = out.drop_duplicates("pre_key").set_index("pre_key").deck_group
    if mine.to_dict() != grp.set_index("pre_key").group.to_dict():
        m193.cs.fail(f"the deck grouping implied by the bilateral hub reach "
                     f"({mine.to_dict()}) is not `219`'s published one "
                     f"({grp.set_index('pre_key').group.to_dict()})")
    for lab in ("DN1pA", "s-CPDN3d1", "5th-LNv+LNd_CRY+_ITP+"):
        sub = out[(out.hub_group == lab) & out.in_hub_top3_shipped]
        log(f"[204] hub split {lab}: "
            f"{int((out.hub_group == lab).sum())} selected types, shipped "
            f"top-3 {list(sub.sort_values('rank_in_hub').pre_key)}")
    both = out[out.in_both]
    where = ", ".join(f"{r.hub_group}:{r.pre_key}" for r in both.itertuples())
    log(f"[204] hub split: {len(both)} rows are types in both a hub's "
        f"shipped top-3 and the published top-10 ({where})")
    return out


def hub_split_plot(h):
    """Four panels, one per hub group, each hub's upstream types separated."""
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    order = ["DN1pA", "5th-LNv+LNd_CRY+_ITP+", "s-CPDN3d1", HUB_OTHER]
    panel_title = {HUB_OTHER: "others — no hub clock",
                   "5th-LNv+LNd_CRY+_ITP+": "5th-LNv + LNd_CRY+_ITP+"}
    fig, axes = plt.subplots(1, 4, figsize=(15.5, 5.4),
                             gridspec_kw={"width_ratios": [1, 0.62, 1, 0.72]})
    shared_max = float(h.synapses.max()) * 1.42
    for ax, lab in zip(axes, order):
        d = h[h.hub_group == lab].sort_values("rank_in_hub")
        y = np.arange(len(d))
        ax.barh(y, d.synapses,
                color=[CLASS_COLOR.get(c, CLASS_COLOR["other"])
                       for c in d.pre_class],
                height=0.7, edgecolor="black", linewidth=0.9,
                hatch=np.where(d.in_hub_top3_shipped, "", "//"))
        ax.invert_yaxis()
        ax.set_yticks(y)
        ax.set_yticklabels(
            [f"{r.pre_display_bilateral_cells} ({r.targets:.1f} tgt · "
             f"{int(r.n_clock_types)} clk)" for r in d.itertuples()],
            fontsize=7.5)
        for i, r in enumerate(d.itertuples()):
            tag = ("[top-3 ∩ top-10]" if r.in_both else
                   f"[top-10 #{int(r.published_coverage_rank)}]"
                   if r.in_top10 else "[hub top-3]")
            ax.text(r.synapses + shared_max * 0.015, i,
                    f"{r.synapses:,.1f}  {tag}", va="center", fontsize=6.5,
                    color="#333333" if r.in_both else "#000000")
        ax.set_xlim(0, shared_max)
        ax.set_title(f"{panel_title.get(lab, lab)}  "
                     f"({len(d)} types)", fontsize=9.5)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", labelsize=7)
        if lab == order[0]:
            ax.set_ylabel("bilateral synapses into the hub "
                          "(FAFB+MCNS mean)", fontsize=8)
    handles = [Patch(facecolor="#bbbbbb", edgecolor="black",
                     label="in the hub's shipped top-3 (solid)"),
               Patch(facecolor="#bbbbbb", edgecolor="black", hatch="//",
                     label="selected by coverage only (hatched)")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.012))
    fig.text(0.005, 0.004,
             "Population: the 14 selected upstream types, counted over their "
             "strict bilateral cells only; each panel lists the selected "
             "types that reach that hub's clock type(s) bilaterally, ranked by "
             "the synapses they spend there. `5th-LNv + LNd_CRY+_ITP+` is one "
             "hub group (they share aMe12 and are ranked together). SMP523 "
             "feeds DN1pA and s-CPDN3d1 and so appears in both panels; the "
             "deck's grouping keeps it with DN1pA (`219`). Solid bars are the "
             "types `205` shipped in that hub's top-3 (ranked on the "
             "whole-type edge); hatched bars were selected by coverage "
             "instead. The fourth panel is `219`'s residual group, valued on "
             "each type's whole bilateral clock output.",
             fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    FIGURES.mkdir(parents=True, exist_ok=True)
    p = FIGURES / "top14_upstream_types_by_hub_bilateral_cells"
    fig.savefig(p.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(p.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[204]   {p.name}.png / .svg")
    return [p.with_suffix(".png"), p.with_suffix(".svg")]



def selection_replay(sc_edge, rank, tc):
    """What the top-10 and each hub's top-3 would be on bilateral cells only.

    Nothing here is shipped: `205` still selects on the whole-type edge. The
    replay runs `205`'s two rules twice over the same inputs — once on the
    published column, once on the strict-bilateral-cell column — and the
    first of the two is gated against `13` and against `15`'s shipped node
    set, so a difference in the second is the scope, not a different rule.
    """
    def _replay(cov_col, syn_col):
        top10 = list(rank.sort_values(cov_col).head(10).pre_key)
        hubs = {n: list(_hub_pick(sc_edge, syn_col, cts).head(HUB_TOP).pre_key)
                for n, cts in HUB_GROUPS.items()}
        return top10, hubs, set(top10) | {k for v in hubs.values() for k in v}

    base = _replay("rank_coverage", "syn_all_fm_mean")
    if set(base[0]) != set(tc.pre_key):
        m193.cs.fail(f"the replay's top-10 is not `13`'s: {base[0]}")
    shipped = set(pd.read_csv(ROOT / "top10_hub" / "tables"
                              / "15_top10_hub_nodes.csv")
                  .query("role == 'upstream'").node)
    if base[2] != shipped:
        m193.cs.fail("the replay's node set is not `205`'s shipped one — "
                     f"extra {sorted(base[2] - shipped)}, "
                     f"missing {sorted(shipped - base[2])}")
    new = _replay("rank_coverage_bilateral_cells",
                  "syn_bilateral_cells_fm_mean")
    rows = []

    def _add(name, a, b):
        rows.append({"list": name, "published": ";".join(a),
                     "bilateral_cells_only": ";".join(b),
                     "same_order": bool(a == b),
                     "same_membership": bool(set(a) == set(b)),
                     "added": ";".join(sorted(set(b) - set(a))),
                     "dropped": ";".join(sorted(set(a) - set(b)))})

    _add("global top-10 by coverage", base[0], new[0])
    for name in HUB_GROUPS:
        _add(f"{name} top-{HUB_TOP} by synapses", base[1][name], new[1][name])
    _add("selected upstream node set", sorted(base[2]), sorted(new[2]))
    return pd.DataFrame(rows), (base, new)


def type_coverage(sc, ne):
    """Top-10 FM-shared upstream types by clock-target coverage, both scopes.

    `targets`/`synapses` stay the published **whole-type** numbers (every
    gated cell of the type, which is what the network and the deck use);
    `*_bilateral_cells` columns carry the same sums over only the cells that
    reach that clock type on both sides, with `neurons_all` /
    `neurons_bilateral` / `neurons_unilateral` counting distinct neurons and
    `natives_*` + `pre_display_bilateral_cells` naming the native groups each
    scope involves. The ranking does not move.
    """
    e = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv")
    e["targets"] = (e.n_targets_L_FAFB + e.n_targets_R_FAFB
                    + e.n_targets_L_MCNS + e.n_targets_R_MCNS) / 2.0
    e["synapses"] = (e.syn_FAFB + e.syn_MCNS) / 2.0
    g = (e.groupby(["pre_key", "pre_display", "pre_class"], as_index=False)
         .agg(n_clock_types=("clock_type", "nunique"),
              n_edges=("clock_type", "size"),
              targets=("targets", "sum"),
              synapses=("synapses", "sum"),
              banc_direct_edges=("banc_direct", "sum"),
              clock_types=("clock_type", lambda s: ";".join(sorted(s))))
         .sort_values(["targets", "n_clock_types", "synapses"],
                      ascending=False).head(10).reset_index(drop=True))
    g.insert(0, "rank", range(1, len(g) + 1))
    chk = g.merge(sc, on="pre_key", how="left")
    if chk.targets_all.isna().any():
        m193.cs.fail(f"no scope rows for {chk[chk.targets_all.isna()].pre_key}")
    d_t = (chk.targets - chk.targets_all).abs()
    bad = chk[d_t > 0.01]
    if len(bad):
        m193.cs.fail("the scope walk does not reproduce the published "
                     f"coverage: {bad[['pre_key', 'targets', 'targets_all']]}")
    d_syn = (chk.synapses - chk.syn_all).abs()
    bad = chk[(d_syn > 0.01) | d_syn.isna()]
    if len(bad):
        m193.cs.fail("the scope walk does not reproduce the published "
                     f"synapses: {bad[['pre_key', 'synapses', 'syn_all']]}")
    over = chk[chk.targets_bilateral_cells > chk.targets_all + 1e-9]
    if len(over):
        m193.cs.fail(f"bilateral-cell scope exceeds whole-type: {over.pre_key}")
    g = g.merge(sc[["pre_key", "targets_bilateral_cells",
                    "syn_bilateral_cells"]], on="pre_key", how="left")
    g = g.merge(ne, on="pre_key", how="left", validate="one_to_one")
    g = g.rename(columns={"syn_bilateral_cells": "synapses_bilateral_cells"})
    g["targets_drop_pct"] = (1 - g.targets_bilateral_cells / g.targets) * 100
    g["synapses_drop_pct"] = (1 - g.synapses_bilateral_cells / g.synapses) * 100
    #: `13`'s parenthetical names the native groups behind the type; every
    #: one of them must be present in the whole-type walk, and the restricted
    #: name is that list minus the groups whose cells are all unilateral
    def _named(r):
        text = str(r.pre_display)
        return ([] if "(" not in text else
                [x for x in text[text.index("(") + 1:text.rindex(")")]
                 .split("/") if x])

    for r in g.itertuples():
        named, nat = _named(r), set(str(r.natives_all).split(";"))
        if not set(named) <= nat:
            m193.cs.fail(f"{r.pre_key}: `13` names {sorted(set(named) - nat)} "
                         f"but the whole-type walk found {sorted(nat)}")
    g["pre_display_bilateral_cells"] = [
        restrict_display(r.pre_display, set(str(r.natives_bilateral).split(";")))
        for r in g.itertuples()]
    if (g.pre_display_bilateral_cells == g.pre_display).all():
        log("[204] no type name changes under the bilateral-cells scope")
    if (g.neurons_bilateral > g.neurons_all).any() or \
            (g.neurons_bilateral < 1).any():
        m193.cs.fail("nonsensical neuron counts: "
                     f"{g[g.neurons_bilateral > g.neurons_all].pre_key.tolist()}")
    renamed = g[g.pre_display_bilateral_cells != g.pre_display]
    moved = (g.sort_values(["targets_bilateral_cells", "n_clock_types",
                            "synapses_bilateral_cells"], ascending=False)
             .pre_key.tolist())
    log("[204] coverage scope: whole-type order "
        f"{g.sort_values('rank').pre_key.tolist()[:4]}…, "
        f"bilateral-cells-only order {moved[:4]}…; "
        f"{int(g.neurons_unilateral.sum())} of {int(g.neurons_all.sum())} "
        "distinct contributing neurons are unilateral")
    if len(renamed):
        log("[204] names that change under the bilateral-cells scope: "
            + "; ".join(f"{r.pre_key}: {r.pre_display} -> "
                        f"{r.pre_display_bilateral_cells}"
                        for r in renamed.itertuples()))
    return g


def _ordinal(frame, keys):
    """A 1..n position from a descending sort, so ties never share a rank.

    `rank()`'s default average method made three types with the same target
    count all rank 6, which left the top-10 boundary undefined; an ordinal
    position with the tie-breakers spelled out is what `13` publishes.
    """
    order = frame.sort_values(list(keys) + ["pre_key"],
                              ascending=[False] * len(keys) + [True])
    pos = {k: i + 1 for i, k in enumerate(order.pre_key)}
    return frame.pre_key.map(pos)


def rank_comparison(sc):
    """Every FM-shared upstream type ranked by synapses vs by coverage.

    `13` ranks the upstream types by how many clock neurons they reach. This
    asks the other question — who spends the most on the clock — over the same
    FM-shared edge set, so the two rankings are directly comparable, and adds
    each volume's own ranking as the stability check.
    """
    e = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv")
    e["targets_FAFB"] = e.n_targets_L_FAFB + e.n_targets_R_FAFB
    e["targets_MCNS"] = e.n_targets_L_MCNS + e.n_targets_R_MCNS
    g = (e.groupby(["pre_key", "pre_display", "pre_class"])
         .agg(synapses_fm_mean=("weight", "sum"), synapses_FAFB=("syn_FAFB", "sum"),
              synapses_MCNS=("syn_MCNS", "sum"),
              synapses_BANC_supported=("banc_direct_syn", "sum"),
              clock_types=("clock_type", "nunique"),
              fm_edges=("clock_type", "size"),
              banc_direct_edges=("banc_direct", "sum"),
              targets_FAFB=("targets_FAFB", "sum"),
              targets_MCNS=("targets_MCNS", "sum"))
         .reset_index())
    g["targets_mean"] = (g.targets_FAFB + g.targets_MCNS) / 2.0
    g["into_DN1pA"] = [int(DN1PA in set(e.loc[e.pre_key == k, "clock_type"]))
                       for k in g.pre_key]
    g["into_5th_LNd"] = [int(len({*e.loc[e.pre_key == k, "clock_type"]}
                                 & HUB_CLOCKS))
                         for k in g.pre_key]
    g["rank_synapses"] = _ordinal(g, ["synapses_fm_mean", "targets_mean"])
    g["rank_coverage"] = _ordinal(g, ["targets_mean", "clock_types",
                                      "synapses_fm_mean"])
    g["rank_synapses_FAFB"] = _ordinal(g, ["synapses_FAFB", "targets_FAFB"])
    g["rank_synapses_MCNS"] = _ordinal(g, ["synapses_MCNS", "targets_MCNS"])
    g["rank_synapses_BANC"] = _ordinal(g, ["synapses_BANC_supported",
                                           "synapses_fm_mean"])
    #: the same coverage ranking over only the strict bilateral cells
    g = g.merge(sc[["pre_key", "targets_bilateral_cells",
                    "syn_bilateral_cells"]], on="pre_key", how="left")
    g["rank_coverage_bilateral_cells"] = _ordinal(
        g, ["targets_bilateral_cells", "clock_types", "syn_bilateral_cells"])
    #: and the synapse ranking over the same strict bilateral cells, so the
    #: two orders compared in `43` are both read on the cells that count
    g["rank_synapses_bilateral_cells"] = _ordinal(
        g, ["syn_bilateral_cells", "targets_bilateral_cells"])
    g["in_top10_synapses_bilateral_cells"] = (
        g.rank_synapses_bilateral_cells <= 10)
    g["coverage_rank_shift_bilateral_cells"] = (
        g.rank_coverage_bilateral_cells - g.rank_coverage)
    g["rank_shift_cov_minus_syn"] = g.rank_coverage - g.rank_synapses
    g["in_top10_synapses"] = g.rank_synapses <= 10
    g["in_top10_coverage"] = g.rank_coverage <= 10
    published = list(pd.read_csv(ROOT / "top10" / "tables"
                                 / "13_top10_type_coverage.csv").pre_key)
    mine = list(g.sort_values("rank_coverage").head(10).pre_key)
    if mine != published:
        m193.cs.fail(f"coverage top-10 differs from `13`: {mine} vs "
                     f"{published}")
    return (g.sort_values("rank_synapses").reset_index(drop=True))


def output_proportion():
    """Top-10 share of the FM-shared edges, clock coverage and output mass."""
    e = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv")
    top = set(pd.read_csv(ROOT / "top10" / "tables" /
                          "13_top10_type_coverage.csv").pre_key)
    e["targets_FAFB"] = e.n_targets_L_FAFB + e.n_targets_R_FAFB
    e["targets_MCNS"] = e.n_targets_L_MCNS + e.n_targets_R_MCNS
    e["targets_mean"] = (e.targets_FAFB + e.targets_MCNS) / 2.0
    e["syn_FAFB"] = e.syn_FAFB.astype(float)
    e["syn_MCNS"] = e.syn_MCNS.astype(float)
    e["syn_mean"] = (e.syn_FAFB + e.syn_MCNS) / 2.0
    s = e[e.pre_key.isin(top)]
    rows = [
        ("FM-shared edges", len(s), len(e)),
        ("clock types reached", s.clock_type.nunique(), e.clock_type.nunique()),
        ("targets (FAFB+MCNS mean)", s.targets_mean.sum(), e.targets_mean.sum()),
        ("targets FAFB", s.targets_FAFB.sum(), e.targets_FAFB.sum()),
        ("targets MCNS", s.targets_MCNS.sum(), e.targets_MCNS.sum()),
        ("synapses (FAFB+MCNS mean)", s.syn_mean.sum(), e.syn_mean.sum()),
        ("synapses FAFB", s.syn_FAFB.sum(), e.syn_FAFB.sum()),
        ("synapses MCNS", s.syn_MCNS.sum(), e.syn_MCNS.sum()),
        ("BANC-supported edges", int(s.banc_direct.sum()),
         int(e.banc_direct.sum())),
    ]
    return pd.DataFrame([
        {"metric": m, "top10": float(a), "all": float(b),
         "share": (a / b) if b else float("nan")}
        for m, a, b in rows])


def selected_coverage(ne, rank, sc_edge):
    """The whole shipped selection — top-10 + hub additions — on one cell scope.

    `13` and `29` publish the whole-type/bilateral comparison; this table is
    the single-scope reading `231`'s summary folder is built on: the **14**
    selected upstream types, counted over only the cells that reach a clock
    type on both sides. Every value is a sum over `41`'s per-edge bilateral
    columns, and the gate below proves the ten types that `13` also lists come
    out byte-equal, so this is a re-grouping of published numbers rather than
    a new measurement.
    """
    topkeys, extras, allkeys, _scope = selected_keys()
    top = pd.read_csv(TABLES / "13_top10_type_coverage.csv",
                      dtype={"pre_key": str}).set_index("pre_key")
    e = sc_edge[sc_edge.pre_key.isin(allkeys)].copy()
    if set(e.pre_key) != allkeys:
        m193.cs.fail(f"`41` has no FM-shared edges for "
                     f"{sorted(allkeys - set(e.pre_key))}")
    e["bil_edge"] = e.cells_bilateral > 0
    agg = (e.groupby(["pre_key", "pre_display", "pre_class"], as_index=False)
           .agg(fm_edges=("clock_type", "size"),
                banc_direct_edges=("banc_direct", "sum")))
    bil = (e[e.bil_edge].groupby("pre_key", as_index=False)
           .agg(n_clock_types=("clock_type", "nunique"),
                clock_types=("clock_type", lambda s: ";".join(sorted(s))),
                targets=("targets_bilateral_cells_fm_mean", "sum"),
                synapses=("syn_bilateral_cells_fm_mean", "sum"),
                banc_direct_bilateral_edges=("banc_direct", "sum")))
    g = agg.merge(bil, on="pre_key", how="left").fillna(
        {"n_clock_types": 0, "clock_types": "", "targets": 0.0,
         "synapses": 0.0, "banc_direct_bilateral_edges": 0})
    g = g.merge(ne[["pre_key", "neurons_bilateral", "natives_bilateral"]],
                on="pre_key", how="left", validate="one_to_one")
    if (g.neurons_bilateral.isna().any()) or (g.neurons_bilateral < 1).any():
        m193.cs.fail("a selected type has no strict bilateral neuron: "
                     f"{g[g.neurons_bilateral.fillna(0) < 1].pre_key.tolist()}")
    g["selection"] = ["top10" if k in topkeys else "hub_addition"
                      for k in g.pre_key]
    g["published_coverage_rank"] = [int(top["rank"].get(k, 0))
                                    for k in g.pre_key]
    g["pre_display_bilateral_cells"] = [
        restrict_display(r.pre_display, set(str(r.natives_bilateral).split(";")))
        for r in g.itertuples()]
    g["rank"] = _ordinal(g, ["targets", "n_clock_types", "synapses"])
    for a, b in (("fm_edges", "int"), ("targets", "float")):
        g[a] = g[a].astype(b)
    g = g.merge(rank[["pre_key", "rank_coverage_bilateral_cells",
                      "rank_synapses_bilateral_cells",
                      "in_top10_synapses_bilateral_cells"]],
                on="pre_key", how="left", validate="one_to_one")
    #: the ten types `13` also publishes must carry exactly `13`'s numbers
    chk = g[g.selection == "top10"].set_index("pre_key")
    for col, pub_col in (("targets", "targets_bilateral_cells"),
                         ("synapses", "synapses_bilateral_cells"),
                         ("neurons_bilateral", "neurons_bilateral"),
                         ("pre_display_bilateral_cells",
                          "pre_display_bilateral_cells")):
        mine, theirs = chk[col], top.loc[chk.index, pub_col]
        if col in ("targets", "synapses", "neurons_bilateral"):
            drift = (mine.astype(float) - theirs.astype(float)).abs()
            bad = chk[drift > 1e-6]
        else:
            bad = chk[mine != theirs]
        if len(bad):
            m193.cs.fail(f"`43` does not reproduce `13`'s {col}: "
                         f"{bad[['pre_key']].pre_key.tolist()}")
    pool = rank[rank.pre_key.isin(allkeys)]
    for a, b in ((g.targets.sum(), pool.targets_bilateral_cells.sum()),
                 (g.synapses.sum(), pool.syn_bilateral_cells.sum())):
        if abs(a - b) > 1e-6:
            m193.cs.fail(f"the 14-type sums ({a}) disagree with the 65-type "
                         f"table's rows for the same types ({b})")
    if sorted(g["rank"]) != list(range(1, len(g) + 1)):
        m193.cs.fail("the 14-type coverage rank is not a 1..14 permutation")
    g = g.sort_values("rank").reset_index(drop=True)
    moved = int((g[g.selection == "top10"].published_coverage_rank
                 != g[g.selection == "top10"]["rank"]).sum())
    log(f"[204] selected coverage: {len(g)} types "
        f"({int((g.selection == 'hub_addition').sum())} hub additions), "
        f"{int(g.neurons_bilateral.sum())} bilateral neurons, "
        f"targets {g.targets.min():.1f}-{g.targets.max():.1f}; "
        f"{moved} of the published ten change rank inside the 14")
    return g


def pool_share_bilateral(g, ne, sc_edge):
    """What the 14 selected types carry of the FM-shared pool, bilateral cells only.

    `17` is the same question at the whole-type scope for the ten types only;
    both numerator and denominator here are restricted to the strict bilateral
    cells, so the shares belong to the population the summary folder reports.
    """
    e = sc_edge.copy()
    e["bil_edge"] = e.cells_bilateral > 0
    p = e[e.bil_edge]
    s = e[e.pre_key.isin(set(g.pre_key)) & e.bil_edge]
    rows = [
        ("FM-shared edges with a bilateral cell", len(s), len(p)),
        ("clock types reached", s.clock_type.nunique(), p.clock_type.nunique()),
        ("targets (FAFB+MCNS mean)", s.targets_bilateral_cells_fm_mean.sum(),
         p.targets_bilateral_cells_fm_mean.sum()),
        ("targets FAFB", s.targets_bilateral_cells_FAFB.sum(),
         p.targets_bilateral_cells_FAFB.sum()),
        ("targets MCNS", s.targets_bilateral_cells_MCNS.sum(),
         p.targets_bilateral_cells_MCNS.sum()),
        ("synapses (FAFB+MCNS mean)", s.syn_bilateral_cells_fm_mean.sum(),
         p.syn_bilateral_cells_fm_mean.sum()),
        ("synapses FAFB", s.syn_bilateral_cells_FAFB.sum(),
         p.syn_bilateral_cells_FAFB.sum()),
        ("synapses MCNS", s.syn_bilateral_cells_MCNS.sum(),
         p.syn_bilateral_cells_MCNS.sum()),
        ("BANC-supported bilateral edges", int(s.banc_direct.sum()),
         int(p.banc_direct.sum())),
        ("strict bilateral neurons", int(g.neurons_bilateral.sum()),
         int(ne.neurons_bilateral.sum())),
    ]
    if abs(float(g.targets.sum())
           - float(s.targets_bilateral_cells_fm_mean.sum())) > 1e-6:
        m193.cs.fail("the pool-share numerator disagrees with `43`")
    return pd.DataFrame([{"metric": m, "selected_14": float(a),
                          "fmshared_pool": float(b),
                          "share": (a / b) if b else float("nan")}
                         for m, a, b in rows])


VOL_COLOR = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4"}


def cumulative_coverage(sel, sc_edge):
    """Cumulative distinct clock-neuron coverage, two populations, two volumes.

    Coverage is a **union**, not a sum: two upstream types can contact the same
    clock neuron, so adding types in rank order has to merge target sets. This
    walks the same cache as `edge_scope` (through `_prepare_volume`) over every
    (clock type, upstream type) pair whose type edge passes the 1 % adjusted
    ratio in that volume — `193`'s `01` rows with `pass_1pct` — keeps only the
    cells that reach that clock type on both sides, and records each type's
    target bodyIds. Clock types partition the clock roster, so a type's union
    size equals the sum of its per-edge target counts, which is what gates the
    walk against `41`.

    Population A is the shipped 14 selected types in `43`'s rank order;
    population B is **every** gated bilateral type of each volume, ranked by
    that volume's own coverage. Each population gets one curve per volume.
    """
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        m193.cs.fail(f"type mapper unavailable: {snap.metadata()}")
    e_fm = pd.read_csv(ROOT / "network" / "tables"
                       / "10_fmshared_edges.csv",
                       dtype={"pre_key": str, "clock_type": str})
    fm_keys = set(zip(e_fm.clock_type, e_fm.pre_key))
    sets, per_type = {}, {}          # every gated pair: population B
    sets_fm, per_type_fm = {}, {}    # FM-shared pairs only: population A
    types_fm = {}                    # FM-shared pairs: clock TYPES reached
    types_all = {}                   # every gated pair: clock TYPES reached
    roster_n, n_types = {}, {}
    #: the same exclusion the 14-type curve applies: a cell counts for a clock
    #: type only when it reaches that type on both sides. Track what the
    #: exclusion removes so the guarantee is measured, not assumed.
    excl = {}
    for lab in ("FAFB", "MCNS"):
        d01 = pd.read_csv(
            ROOT / "tables"
            / f"01_bilateral_neurons_{m193.META[lab]['safe']}.csv",
            dtype={"pre_key": str, "clock_type": str})
        g01 = d01[d01.pass_1pct == True]                      # noqa: E712
        gated = set(zip(g01.clock_type, g01.pre_key))
        p, strict, clock_ids, _native = _prepare_volume(
            lab, {k for _ct, k in gated}, roster, snap)
        roster_n[lab] = len(clock_ids)
        u_all, n_all, n_strict = set(), 0, 0
        for (ct, k), g in p.groupby(["clock_type", "pre_key"]):
            if (ct, k) not in gated:
                continue
            bil = {b for b in set(g.bodyId_pre) if (ct, k, b) in strict}
            ids = set(g.loc[g.bodyId_pre.isin(bil), "bodyId_post"])
            u_all |= set(g.bodyId_post)
            n_all += g.bodyId_pre.nunique()
            n_strict += len(bil)
            per_type[(lab, k)] = per_type.get((lab, k), 0) + len(ids)
            sets.setdefault((lab, k), set()).update(ids)
            if bil:
                types_all.setdefault((lab, k), set()).add(ct)
            if (ct, k) in fm_keys:
                per_type_fm[(lab, k)] = per_type_fm.get((lab, k), 0) + len(ids)
                sets_fm.setdefault((lab, k), set()).update(ids)
                if bil:
                    types_fm.setdefault((lab, k), set()).add(ct)
        n_types[lab] = len({k for _ct, k in gated})
        u_strict = set().union(*[s for (l, _k), s in sets.items() if l == lab])
        if len(u_strict) > len(u_all):
            m193.cs.fail(f"{lab}: the bilateral-cell union exceeds the "
                         "all-cell union, so the exclusion is not applied")
        excl[lab] = {"cells_dropped": n_all - n_strict,
                     "union_all_cells": len(u_all),
                     "union_bilateral_cells": len(u_strict)}
        for k in {k for _ct, k in gated}:
            if per_type.get((lab, k), 0) != len(sets.get((lab, k), ())):
                m193.cs.fail(f"{lab}/{k}: per-edge target sum != union size")
    #: population A's per-type reach must equal the published edge table
    for lab in ("FAFB", "MCNS"):
        col = f"targets_bilateral_cells_{lab}"
        ref = sc_edge.groupby("pre_key")[col].sum()
        for k in sel.pre_key:
            if per_type_fm.get((lab, k), 0) != int(ref.get(k, 0)):
                m193.cs.fail(f"{lab}/{k}: cumulative walk says "
                             f"{per_type_fm.get((lab, k), 0)} targets, `41` "
                             f"says {int(ref.get(k, 0))}")
    #: the 14 types are added in `43`'s coverage-rank order
    rows_a, rows_b = [], []
    union = {lab: set() for lab in ("FAFB", "MCNS")}
    for r in sel.sort_values("rank").itertuples():
        row = {"rank": int(r.rank), "pre_key": r.pre_key,
               "pre_display_bilateral_cells": r.pre_display_bilateral_cells}
        for lab in ("FAFB", "MCNS"):
            union[lab] |= sets_fm.get((lab, r.pre_key), set())
            row[f"targets_{lab}"] = per_type_fm.get((lab, r.pre_key), 0)
            row[f"cum_{lab}"] = len(union[lab])
            row[f"frac_{lab}"] = len(union[lab]) / roster_n[lab]
        rows_a.append(row)
    #: type rosters: A uses the FM-shared clock types; B (all gated) can reach
    #: any of the 32 clock types, so its dotted line is the full type roster
    types_roster = len(set(e_fm.clock_type))
    types_roster_all = len(m193.cs.CLOCK_TYPES)
    rows_bt = []
    for lab in ("FAFB", "MCNS"):
        keys = sorted({k for k2, k in per_type if k2 == lab},
                      key=lambda k: (-per_type[(lab, k)], k))
        u, ut = set(), set()
        for i, k in enumerate(keys, 1):
            u |= sets[(lab, k)]
            ut |= types_all.get((lab, k), set())
            rows_b.append({"dataset": lab, "rank": i, "pre_key": k,
                           "targets": per_type[(lab, k)],
                           "cum_targets": len(u),
                           "cum_frac": len(u) / roster_n[lab],
                           "n_types": n_types[lab]})
            rows_bt.append({"dataset": lab, "rank": i, "pre_key": k,
                            "types": len(types_all.get((lab, k), set())),
                            "cum_types": len(ut),
                            "cum_types_frac": len(ut) / types_roster_all})
    a, b = pd.DataFrame(rows_a), pd.DataFrame(rows_b)
    b_types = pd.DataFrame(rows_bt)
    #: the types-count version of population A: union the clock TYPES (not
    #: bodyIds) reached by each added type's bilateral cells, in rank order
    rows_at, union_t = [], {lab: set() for lab in ("FAFB", "MCNS")}
    for r in sel.sort_values("rank").itertuples():
        row = {"rank": int(r.rank), "pre_key": r.pre_key,
               "pre_display_bilateral_cells": r.pre_display_bilateral_cells}
        for lab in ("FAFB", "MCNS"):
            union_t[lab] |= types_fm.get((lab, r.pre_key), set())
            row[f"types_{lab}"] = len(types_fm.get((lab, r.pre_key), set()))
            row[f"cum_types_{lab}"] = len(union_t[lab])
            row[f"frac_types_{lab}"] = len(union_t[lab]) / types_roster
        rows_at.append(row)
    a_types = pd.DataFrame(rows_at)
    for lab in ("FAFB", "MCNS"):
        if not a[f"cum_{lab}"].is_monotonic_increasing:
            m193.cs.fail(f"population A cumulative coverage not monotone ({lab})")
        if (a[f"cum_{lab}"] > roster_n[lab]).any():
            m193.cs.fail(f"population A exceeds the {lab} clock roster")
        if not a_types[f"cum_types_{lab}"].is_monotonic_increasing:
            m193.cs.fail(f"types cumulative not monotone ({lab})")
        if (a_types[f"cum_types_{lab}"] > types_roster).any():
            m193.cs.fail(f"types cumulative exceeds the {types_roster}-type "
                         f"FM-shared clock roster ({lab})")
        bb = b[b.dataset == lab]
        if not bb.cum_targets.is_monotonic_increasing:
            m193.cs.fail(f"population B cumulative coverage not monotone ({lab})")
        if len(bb) != n_types[lab]:
            m193.cs.fail(f"population B has {len(bb)} rows, expected "
                         f"{n_types[lab]} gated types ({lab})")
        bbt = b_types[b_types.dataset == lab]
        if not bbt.cum_types.is_monotonic_increasing:
            m193.cs.fail(f"population B types cumulative not monotone ({lab})")
        if (bbt.cum_types > types_roster_all).any():
            m193.cs.fail(f"population B types cumulative exceeds the "
                         f"{types_roster_all}-type clock roster ({lab})")
        if len(bbt) != n_types[lab]:
            m193.cs.fail(f"population B types has {len(bbt)} rows, expected "
                         f"{n_types[lab]} ({lab})")
    log(f"[204] cumulative coverage: 14 types reach "
        f"{int(a.cum_FAFB.iloc[-1])}/{roster_n['FAFB']} FAFB and "
        f"{int(a.cum_MCNS.iloc[-1])}/{roster_n['MCNS']} male-CNS clock neurons; "
        f"all gated types ({n_types['FAFB']} F / {n_types['MCNS']} M) reach "
        f"{int(b[b.dataset == 'FAFB'].cum_targets.iloc[-1])} / "
        f"{int(b[b.dataset == 'MCNS'].cum_targets.iloc[-1])}; "
        f"14 types reach {int(a_types.cum_types_FAFB.iloc[-1])}/"
        f"{types_roster} FAFB and {int(a_types.cum_types_MCNS.iloc[-1])}/"
        f"{types_roster} male-CNS clock types; all gated types reach "
        f"{int(b_types[b_types.dataset == 'FAFB'].cum_types.iloc[-1])} / "
        f"{int(b_types[b_types.dataset == 'MCNS'].cum_types.iloc[-1])}")
    for lab in ("FAFB", "MCNS"):
        if excl[lab]["union_bilateral_cells"] != int(
                b[b.dataset == lab].cum_targets.iloc[-1]):
            m193.cs.fail(f"{lab}: the published full curve is not the "
                         "bilateral-cell union")
    log("[204] cumulative exclusion: " + "; ".join(
        f"{lab} drops {excl[lab]['cells_dropped']} unilateral cell-clock "
        f"contacts, union {excl[lab]['union_all_cells']} -> "
        f"{excl[lab]['union_bilateral_cells']}" for lab in ("FAFB", "MCNS")))
    return (a, b, roster_n, n_types, excl, a_types, b_types,
            types_roster, types_roster_all)


def cumulative_plot(frame, roster_n, base, title, unit="neurons", height=4.4,
                    xlabel="upstream types added, strongest coverage first"):
    """One cumulative-coverage page: a line per volume over the same steps.

    `unit` selects what is counted (clock neurons vs clock types); `height`
    scales the canvas, and with the fixed axes fractions the axes box height
    scales with it (the user asked for half the axes height on the 14-type
    page, so it passes height=2.2).
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    fig, ax = plt.subplots(figsize=(4.8, height))
    ycol = "cum_types" if unit == "types" else "cum"
    for lab in ("FAFB", "MCNS"):
        if "dataset" in frame.columns:
            d = frame[frame.dataset == lab]
            x = d["rank"]
            y = d["cum_types" if unit == "types" else "cum_targets"]
        else:
            x, y = frame["rank"], frame[f"{ycol}_{lab}"]
        #: steps only (no per-step markers), at the symmetry page's swarm alpha
        ax.plot(x, y, color=VOL_COLOR[lab], lw=1.6, alpha=0.68,
                drawstyle="steps-post",
                label=f"{lab} ({roster_n[lab]} clock {unit})")
        ax.axhline(roster_n[lab], color=VOL_COLOR[lab], lw=0.7, ls=":",
                   alpha=0.6)
    ax.set_title(title, fontsize=9.5)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(f"cumulative distinct clock {unit} reached")
    ax.set_xlim(0.5, None)
    ax.set_ylim(0, max(roster_n.values()) * 1.06)
    #: the shared style hides y tick marks (width 0); this page wants them
    ax.tick_params(axis="y", which="major", width=0.8, length=3.5)
    step = 5 if unit == "types" else 50
    top = int(np.ceil(max(roster_n.values()) / step) * step)
    ax.set_yticks(np.arange(0, top + 1, step))
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    #: no footnote here; the same axes box as the other two pages
    fig.subplots_adjust(left=0.33, right=0.98, bottom=0.10, top=0.86)
    FIGURES.mkdir(parents=True, exist_ok=True)
    p = FIGURES / base
    fig.savefig(p.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(p.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[204]   {p.name}.png / .svg")
    return [p.with_suffix(".png"), p.with_suffix(".svg")]


def cumulative_plots(a, b, roster_n, n_types, excl, a_types, b_types,
                    types_roster, types_roster_all):
    """The cumulative-coverage versions as standalone pages.

    No footnote on any page (the user's ask); the notes are still built for
    the README and the record, where the scope belongs. The 14-type pages
    (neurons and types) use half the axes height; the all-gated page keeps
    the full height.
    """
    pages = list(cumulative_plot(
        a, roster_n, "cumulative_coverage_top14_bilateral_cells",
        "Cumulative coverage — 14 selected types", height=2.2))
    pages += list(cumulative_plot(
        b, roster_n, "cumulative_coverage_all_gated_bilateral_cells",
        "Cumulative coverage — all gated types"))
    pages += list(cumulative_plot(
        a_types, {lab: types_roster for lab in ("FAFB", "MCNS")},
        "cumulative_coverage_top14_types",
        "Cumulative coverage — 14 types, clock types reached",
        unit="types", height=2.2))
    pages += list(cumulative_plot(
        b_types, {lab: types_roster_all for lab in ("FAFB", "MCNS")},
        "cumulative_coverage_all_gated_types",
        "Cumulative coverage — all gated types, clock types reached",
        unit="types"))
    return pages


def cumulative_notes(excl, a, b, roster_n, n_types):
    """The two cumulative-page footnotes, for the README and the record."""
    common = ("Each step adds one upstream type and unions its clock targets "
              "with those already covered, so a clock neuron contacted by "
              "two types counts once. Only cells that reach that clock type "
              "on both sides count — unilateral cells of the same type are "
              f"excluded here exactly as in the 14-type curve (FAFB drops "
              f"{excl['FAFB']['cells_dropped']} such cell-clock contacts, "
              f"male-CNS {excl['MCNS']['cells_dropped']}). Dotted lines are "
              "the clock rosters (242 FAFB / 245 male-CNS). ")
    return (
        common + "Types are added in `43`'s rank order (FAFB+MCNS mean "
        "bilateral targets), over the FM-shared edges only; the curve ends "
        f"at {int(a.cum_FAFB.iloc[-1])}/{roster_n['FAFB']} FAFB and "
        f"{int(a.cum_MCNS.iloc[-1])}/{roster_n['MCNS']} male-CNS clock "
        "neurons. Every step is in `46`.",
        common + "Population: every type whose bilateral edge passes the "
        "1 % adjusted-ratio gate in that volume (`193`'s `01`, "
        f"`pass_1pct`) — {n_types['FAFB']} FAFB and {n_types['MCNS']} "
        "male-CNS types — ranked by that volume's own coverage, so the two "
        "lines add types in different orders. The curve ends at "
        f"{int(b[b.dataset == 'FAFB'].cum_targets.iloc[-1])}/"
        f"{roster_n['FAFB']} FAFB and "
        f"{int(b[b.dataset == 'MCNS'].cum_targets.iloc[-1])}/"
        f"{roster_n['MCNS']} male-CNS. Every step is in `47`.")


def clock_output_fraction():
    """Top-10 + hub types: to-clock share of their outgoing synaptic mass.

    The hub additions are read from `205`'s node table (`15`'s `hub_group`),
    not hardcoded here — they were `aMe12` + `MeVPLo2` until 2026-11-05, when
    the rule became each hub's top-3 by synapses and the set grew to four
    (`SMP285` and `SMP538` joined), which left this table describing an
    "all_12" scope that the shipped network no longer has.

    Two scopes again, like the coverage pages: **whole-type** (every gated
    cell of the type, which is what the published share is) and **strict
    bilateral cells only** (the same cells `208`'s symmetry pages plot), so
    the share can be read against the population the deck actually draws.
    """
    topkeys, extras, allkeys, comboscope = selected_keys()
    e10 = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str})
    meta = (e10[e10.pre_key.isin(allkeys)].drop_duplicates("pre_key")
            .set_index("pre_key")[["pre_display", "pre_class"]])
    log(f"[204] output share scopes: {len(topkeys)} top-10 + "
        f"{len(extras)} hub additions ({', '.join(sorted(extras))}) = "
        f"{len(allkeys)} types")
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    rows, summary, cell_rows = [], [], []

    def _summarize(sub, dataset, scope):
        total = float(sub.weight.sum())
        clock = float(sub.loc[sub.post_clock, "weight"].sum())
        s3 = sub[sub.weight >= 3]
        total3 = float(s3.weight.sum())
        clock3 = float(s3.loc[s3.post_clock, "weight"].sum())
        return {
            "dataset": dataset, "scope": scope,
            "pre_key": "ALL", "bodies": int(sub.bodyId_pre.nunique()),
            "total_synapses": total, "to_clock_synapses": clock,
            "share": clock / total if total else float("nan"),
            "total_ge3": total3, "to_clock_ge3": clock3,
            "share_ge3": clock3 / total3 if total3 else float("nan"),
        }

    for lab in ("FAFB", "MCNS"):
        safe = m193.META[lab]["safe"]
        clock_of, _ = roster[lab]
        canon = m193._canon_maker(lab, m193.META[lab]["dsid"], snap)
        side_cols = [m193.META[lab]["side_col"]]
        if lab == "MCNS":
            side_cols.append("rootSide")
        idx = pd.read_parquet(
            m193.be.NEURON_INDEXES / safe / "neuron_index.parquet",
            columns=["bodyId", "type"] + side_cols)
        idx["bodyId"] = idx.bodyId.astype(str)
        idx["type"] = idx.type.fillna("").astype(str)
        side = [m193._side(v, lab)
                for v in idx[m193.META[lab]["side_col"]]]
        if lab == "MCNS":
            side = [s if s != "U" else m193._side(r, lab)
                    for s, r in zip(side, idx["rootSide"])]
        side_of = dict(zip(idx.bodyId, side))
        key = {}
        for b, t in zip(idx.bodyId, idx.type):
            key[b] = clock_of.get(b) or canon(t) or f"{lab}:unlabelled"
        #: the strict bilateral cells of this lane, per type — the population
        #: the symmetry pages and the deck draw
        d01 = pd.read_csv(ROOT / "tables" / f"01_bilateral_neurons_{safe}.csv",
                          dtype={"bodyId_pre": str, "pre_key": str})
        bil = {k: set(g.bodyId_pre) for k, g in d01.groupby("pre_key")}
        cache = pd.read_parquet(
            m193.be.CACHE / safe / "connections.parquet",
            columns=["bodyId_pre", "bodyId_post", "weight"])
        cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
        cache["bodyId_post"] = cache.bodyId_post.astype(str)
        c = cache.groupby(["bodyId_pre", "bodyId_post"], as_index=False) \
            .weight.sum()
        c = c[c.bodyId_pre != c.bodyId_post].copy()
        c["pre_key"] = c.bodyId_pre.map(key)
        c["post_clock"] = c.bodyId_post.isin(clock_of)
        s = c[c.pre_key.isin(allkeys)].copy()
        s["cell_bilateral"] = [(key.get(b) in bil and b in bil[key.get(b)])
                               for b in s.bodyId_pre]
        for k, x in s.groupby("pre_key"):
            x3 = x[x.weight >= 3]
            xb = x[x.cell_bilateral]
            xb3 = xb[xb.weight >= 3]
            total, clock = float(x.weight.sum()), float(
                x.loc[x.post_clock, "weight"].sum())
            total3, clock3 = float(x3.weight.sum()), float(
                x3.loc[x3.post_clock, "weight"].sum())
            btotal, bclock = float(xb.weight.sum()), float(
                xb.loc[xb.post_clock, "weight"].sum())
            btotal3, bclock3 = float(xb3.weight.sum()), float(
                xb3.loc[xb3.post_clock, "weight"].sum())
            #: one row per bilateral cell: its own outgoing mass and the
            #: clock-directed part of it, so the share page can plot cells
            for b, xb1 in xb.groupby("bodyId_pre"):
                tot = float(xb1.weight.sum())
                clk = float(xb1.loc[xb1.post_clock, "weight"].sum())
                cell_rows.append({
                    "dataset": lab, "bodyId_pre": b, "pre_key": k,
                    "pre_soma_side": side_of.get(b, "U"),
                    "total_synapses": tot, "to_clock_synapses": clk,
                    "share": clk / tot if tot else float("nan"),
                })
            rows.append({
                "dataset": lab,
                "scope": "top10" if k in topkeys else "hub_additions",
                "pre_key": k,
                "pre_display": meta.loc[k, "pre_display"],
                "pre_class": meta.loc[k, "pre_class"],
                "bodies": int(x.bodyId_pre.nunique()),
                "total_synapses": total, "to_clock_synapses": clock,
                "share": clock / total if total else float("nan"),
                "total_ge3": total3, "to_clock_ge3": clock3,
                "share_ge3": clock3 / total3 if total3 else float("nan"),
                "bodies_bilateral": int(xb.bodyId_pre.nunique()),
                "total_bilateral": btotal, "to_clock_bilateral": bclock,
                "share_bilateral_cells": (bclock / btotal
                                          if btotal else float("nan")),
                "total_bilateral_ge3": btotal3,
                "to_clock_bilateral_ge3": bclock3,
                "share_ge3_bilateral_cells": (bclock3 / btotal3
                                              if btotal3 else float("nan")),
            })
        for scope, sub in (
                ("top10", s[s.pre_key.isin(topkeys)]),
                ("hub_additions", s[s.pre_key.isin(extras)]),
                (comboscope, s)):
            if not len(sub):
                continue
            row = _summarize(sub, lab, scope)
            b = _summarize(sub[sub.cell_bilateral], lab, scope)
            row["bodies_bilateral_cells"] = b["bodies"]
            row["total_synapses_bilateral_cells"] = b["total_synapses"]
            row["to_clock_synapses_bilateral_cells"] = b["to_clock_synapses"]
            row["share_bilateral_cells"] = b["share"]
            row["total_ge3_bilateral_cells"] = b["total_ge3"]
            row["to_clock_ge3_bilateral_cells"] = b["to_clock_ge3"]
            row["share_ge3_bilateral_cells"] = b["share_ge3"]
            summary.append(row)
    per_type = pd.DataFrame(rows)
    sm = pd.DataFrame(summary)
    for scope in ("top10", "hub_additions", comboscope):
        sub = sm[sm.scope == scope]
        if not len(sub):
            continue
        pooled = {
            "dataset": "pooled", "scope": scope, "pre_key": "ALL",
            "bodies": int(sub.bodies.sum()),
            "total_synapses": float(sub.total_synapses.sum()),
            "to_clock_synapses": float(sub.to_clock_synapses.sum()),
            "total_ge3": float(sub.total_ge3.sum()),
            "to_clock_ge3": float(sub.to_clock_ge3.sum()),
            "bodies_bilateral_cells": float(sub.bodies_bilateral_cells.sum()),
            "total_synapses_bilateral_cells": float(
                sub.total_synapses_bilateral_cells.sum()),
            "to_clock_synapses_bilateral_cells": float(
                sub.to_clock_synapses_bilateral_cells.sum()),
            "total_ge3_bilateral_cells": float(
                sub.total_ge3_bilateral_cells.sum()),
            "to_clock_ge3_bilateral_cells": float(
                sub.to_clock_ge3_bilateral_cells.sum()),
        }
        pooled["share"] = (pooled["to_clock_synapses"]
                           / pooled["total_synapses"])
        pooled["share_ge3"] = (pooled["to_clock_ge3"]
                               / pooled["total_ge3"])
        pooled["share_bilateral_cells"] = (
            pooled["to_clock_synapses_bilateral_cells"]
            / pooled["total_synapses_bilateral_cells"])
        pooled["share_ge3_bilateral_cells"] = (
            pooled["to_clock_ge3_bilateral_cells"]
            / pooled["total_ge3_bilateral_cells"])
        sm = pd.concat([sm, pd.DataFrame([pooled])], ignore_index=True)
    cells = pd.DataFrame(cell_rows)
    ref = per_type.set_index(["dataset", "pre_key"])
    got = cells.groupby(["dataset", "pre_key"]).agg(
        total=("total_synapses", "sum"), clock=("to_clock_synapses", "sum"),
        n=("bodyId_pre", "nunique"))
    for (lab, k), r in got.iterrows():
        want = ref.loc[(lab, k)]
        if (abs(r.total - want.total_bilateral) > 1e-6
                or abs(r.clock - want.to_clock_bilateral) > 1e-6
                or r.n != want.bodies_bilateral):
            m193.cs.fail(f"{lab}/{k}: the per-cell rows do not add up to the "
                         "published per-type bilateral totals")
    return per_type, sm, comboscope, cells


def output_share_plots(per_type, sm, comboscope, ne, tc):
    """To-clock share of the 14 selected types' outgoing synaptic mass.

    One page per cell scope, same house style as the symmetry pages: the bar
    is the FAFB+MCNS pooled share of that type, the markers are each
    volume's own share, rows run strongest first. The denominator is every
    outgoing synapse of the cells in scope (autapses removed), the numerator
    the ones landing on a clock neuron — so this is the opposite denominator
    to table `17`'s share of clock input.

    Names come from `ne` (the native groups behind every FM-shared type, so
    the four hub additions are covered too, not just `13`'s ten), and each
    page quotes its own pooled share.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    hub = set(per_type.loc[per_type.scope == "hub_additions", "pre_key"])
    e10 = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str})
    base_disp = e10.drop_duplicates("pre_key").set_index("pre_key").pre_display
    nat_bil = ne.set_index("pre_key").natives_bilateral
    # every name the pages use must exist; a missing one means the type is
    # not in the FM-shared edge set, which the selection cannot produce
    missing = sorted(set(per_type.pre_key) - set(base_disp.index))
    if missing:
        m193.cs.fail(f"output-share pages have types outside `10`: {missing}")

    def name_for(key, bilateral):
        if not bilateral:
            return str(base_disp[key])
        return restrict_display(base_disp[key],
                                set(str(nat_bil.get(key, "")).split(";")))

    pages = []
    for base, cols, title, scope_word, pooled_cols, bilateral_page in (
            ("top10_clock_output_share_whole_type",
             dict(total="total_synapses", clock="to_clock_synapses",
                  bodies="bodies"),
             "To-clock share of outgoing synapses — all cells of the type "
             "(published, whole-type edge)",
             "every gated cell of the type",
             ("share", "share_ge3"), False),):
        g = (per_type.groupby("pre_key")
             .agg(total=(cols["total"], "sum"),
                  clock=(cols["clock"], "sum"),
                  bodies=(cols["bodies"], "sum"),
                  pre_class=("pre_class", "first"))
             .reset_index())
        g["pre_display"] = [name_for(k, bilateral_page) for k in g.pre_key]
        if bilateral_page:
            both = g[g.pre_key.isin(tc.pre_key)].merge(
                tc[["pre_key", "pre_display_bilateral_cells"]], on="pre_key")
            drift = both[both.pre_display.astype(str)
                         != both.pre_display_bilateral_cells.astype(str)]
            if len(drift):
                m193.cs.fail("the output-share page names types differently "
                             "from `13`: "
                             + "; ".join(f"{r.pre_key}: {r.pre_display} != "
                                         f"{r.pre_display_bilateral_cells}"
                                         for r in drift.itertuples()))
        g["share_pooled"] = g.clock / g.total
        vol = {}
        for lab in ("FAFB", "MCNS"):
            d = per_type[per_type.dataset == lab].set_index("pre_key")
            vol[lab] = (d[cols["clock"]] / d[cols["total"]]).rename(
                f"share_{lab}")
        g = g.merge(vol["FAFB"], on="pre_key").merge(vol["MCNS"], on="pre_key")
        g = g.sort_values("share_pooled", ascending=False)
        fig, ax = plt.subplots(figsize=(9.2, 5.8))
        y = np.arange(len(g))
        ax.barh(y, g.share_pooled * 100, height=0.62, color="#6B7280",
                alpha=0.7, label="pooled FAFB+MCNS")
        ax.scatter(g.share_FAFB * 100, y, s=28, marker="o",
                   color=CLASS_COLOR.get("central", "#1F77B4"),
                   zorder=4, label="FAFB")
        ax.scatter(g.share_MCNS * 100, y, s=30, marker="^",
                   color="#FF7F0E", zorder=4, label="male-CNS")
        ax.invert_yaxis()
        ax.set_yticks(y)
        ax.set_yticklabels(
            [f"{r.pre_display}{'  +hub' if r.pre_key in hub else ''} "
             f"({int(r.bodies)} neurons)" for r in g.itertuples()], fontsize=8)
        for i, r in enumerate(g.itertuples()):
            end = max(r.share_pooled, r.share_FAFB, r.share_MCNS) * 100
            ax.text(end + 0.8, i, f"{r.share_pooled:.1%}",
                    va="center", fontsize=7, color="#333333")
        ax.set_xlim(0, max(g.share_pooled.max(), g.share_FAFB.max(),
                           g.share_MCNS.max()) * 100 * 1.18)
        ax.set_xlabel("clock-directed synapses / all outgoing synapses (%)")
        ax.set_title(title, fontsize=10)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="lower right")
        pooled = sm[(sm.dataset == "pooled") & (sm.scope == comboscope)]
        share = float(pooled[pooled_cols[0]].iloc[0])
        share3 = float(pooled[pooled_cols[1]].iloc[0])
        fig.text(0.01, 0.005,
                 f"Scope: {scope_word}; denominator is all outgoing synapses "
                 f"of those cells (autapses removed), numerator those onto a "
                 f"clock neuron — the {comboscope.replace('_', ' ')} set "
                 f"(10 coverage top-10 + 4 hub additions from `15`). Pooled "
                 f"over both volumes: {share:.2%} raw, {share3:.2%} at >=3 "
                 "synapses per pair. This is not table `17`'s share of clock "
                 "input.",
                 fontsize=6.5, alpha=0.75)
        fig.tight_layout(rect=(0, 0.055, 1, 1))
        FIGURES.mkdir(parents=True, exist_ok=True)
        p = FIGURES / base
        fig.savefig(p.with_suffix(".png"), dpi=300, transparent=True,
                    bbox_inches="tight", pad_inches=0.1)
        fig.savefig(p.with_suffix(".svg"), transparent=True,
                    bbox_inches="tight", pad_inches=0.1)
        plt.close(fig)
        log(f"[204]   {p.name}.png / .svg")
        pages += [p.with_suffix(".png"), p.with_suffix(".svg")]
    return pages


def output_share_plot_bilateral(per_type, sm, comboscope, nf, tc,
                                cells):
    """The bilateral-cell outgoing share in the symmetry page's grammar.

    Types run down the y axis by the **MCNS name alone** (`*` for a hub
    addition; the FAFB parenthetical was dropped on 2026-11-08), the share runs across x on
    0-1, each volume is a point (colour = volume), and each type's summary is
    a capped horizontal line spanning its two volume shares with the pooled
    share as a short vertical line on it — one line weight throughout, the
    same marks the symmetry page uses. The dashed vertical line is the pooled
    share of the whole 14-type set.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    hub = set(per_type.loc[per_type.scope == "hub_additions", "pre_key"])
    nat = (nf.groupby(["pre_key", "dataset"]).natives_bilateral
           .apply(lambda s: "/".join(sorted({x for v in s
                                             for x in str(v).split(";")
                                             if x}))))
    g = (per_type.groupby("pre_key")
         .agg(total=("total_bilateral", "sum"),
              clock=("to_clock_bilateral", "sum"))
         .reset_index())
    g["share_pooled"] = g.clock / g.total
    for lab in ("FAFB", "MCNS"):
        d = per_type[per_type.dataset == lab].set_index("pre_key")
        g = g.merge((d.to_clock_bilateral / d.total_bilateral)
                    .rename(f"share_{lab}"), on="pre_key")
    g = g.sort_values("share_pooled", ascending=False).reset_index(drop=True)
    label_of = {}
    for k in g.pre_key:
        #: MCNS type name alone (the user's ask: no FAFB name in the parentheses)
        mcns = str(nat.get((k, "MCNS"), k))
        label_of[k] = mcns + ("*" if k in hub else "")
    both = g[g.pre_key.isin(tc.pre_key)]
    bad = [k for k in both.pre_key
           if label_of[k].rstrip("*") != str(nat.get((k, "MCNS"), k))]
    if bad:
        m193.cs.fail(f"the share page names types differently from their "
                     f"MCNS natives: {bad}")
    if set(cells.pre_key) != set(g.pre_key):
        m193.cs.fail("the per-cell share rows are not the page's 14 types")
    pos = {k: i for i, k in enumerate(g.pre_key)}
    fig, ax = plt.subplots(figsize=(3.6, 4.4))
    y = np.arange(len(g))
    lw = 1.2
    rng = np.random.default_rng(7)
    cd = cells.sort_values(["pre_key", "dataset", "bodyId_pre"])
    #: soma side is merged: the marker says the volume, nothing else
    for lab, marker in (("FAFB", "^"), ("MCNS", "o")):
        sub = cd[cd.dataset == lab]
        ax.scatter(sub.share,
                   [pos[k] + rng.uniform(-0.18, 0.18) for k in sub.pre_key],
                   s=14, marker=marker, color=VOL_COLOR[lab], alpha=0.6,
                   linewidths=0, zorder=4, label=lab)
    q = cd.groupby("pre_key").share.quantile([0.25, 0.75]).unstack()
    lo = q.loc[g.pre_key, 0.25].to_numpy()
    hi = q.loc[g.pre_key, 0.75].to_numpy()
    pv = g.share_pooled.to_numpy()
    ax.errorbar(pv, y, xerr=[pv - lo, hi - pv],
                fmt="none", ecolor="#222222", elinewidth=lw, capsize=2.6,
                capthick=lw, zorder=6)
    for v, yy in zip(pv, y):
        ax.plot([v, v], [yy - 0.2, yy + 0.2], color="#222222", lw=lw,
                zorder=7, solid_capstyle="butt")
    pooled = sm[(sm.dataset == "pooled") & (sm.scope == comboscope)]
    share = float(pooled.share_bilateral_cells.iloc[0])
    share3 = float(pooled.share_ge3_bilateral_cells.iloc[0])
    ax.set_yticks(y)
    ax.set_yticklabels([label_of[k] for k in g.pre_key], fontsize=6.5)
    ax.invert_yaxis()
    #: the cells' shares live well below 1; 0-0.6 gives them room to read
    x_max = 0.6
    if max(float(cells.share.max()), float(g.share_pooled.max())) > x_max:
        m193.cs.fail("a share exceeds the page's 0-0.6 x range")
    ax.set_xlim(0, x_max)
    ax.set_xticks(np.arange(0.0, x_max + 0.01, 0.1))
    ax.set_xticklabels([f"{v * 100:.0f}" for v in
                       np.arange(0.0, x_max + 0.01, 0.1)], fontsize=6)
    ax.tick_params(axis="y", which="major", width=0.8, length=3.5)
    ax.set_xlabel("clock-targeted share (%)")
    ax.set_ylabel("upstream type (bilateral cells)", labelpad=2, fontsize=7)
    ax.set_title(f"To-clock share of outgoing synapses\n"
                 f"pooled {share:.2%} raw, {share3:.2%} at >=3; "
                 f"{len(g)} types", fontsize=9)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    from matplotlib.lines import Line2D
    handles, labels = ax.get_legend_handles_labels()
    handles.append(Line2D([0], [0], color="#222222", lw=lw,
                          label="pooled (vertical), cell IQR capped"))
    ax.legend(handles, labels + [h.get_label() for h in handles[-1:]],
              frameon=False, fontsize=5.5, loc="lower right")
    #: no footnote here; the same axes box as the symmetry page
    fig.subplots_adjust(left=0.33, right=0.98, bottom=0.10, top=0.86)
    FIGURES.mkdir(parents=True, exist_ok=True)
    p = FIGURES / "top10_clock_output_share_bilateral_cells"
    fig.savefig(p.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(p.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    #: group the axis spine with its tick MARKS (labels stay their own groups)
    m73._regroup_svg_ticks_with_axis(p.with_suffix(".svg"))
    plt.close(fig)
    log(f"[204]   {p.name}.png / .svg")
    return [p.with_suffix(".png"), p.with_suffix(".svg")]


def type_plot(t):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    fig, ax = plt.subplots(figsize=(9.2, 5.6))
    d = t.sort_values("rank", ascending=False)
    colors = [CLASS_COLOR.get(c, CLASS_COLOR["other"]) for c in d.pre_class]
    ax.barh(range(len(d)), d.targets, color=colors, height=0.7)
    labels = [f"{r.pre_display} ({int(r.n_clock_types)} types)"
              for r in d.itertuples()]
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels(labels, fontsize=8)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.targets + 0.5, i,
                f"{r.targets:.1f} · BANC {int(r.banc_direct_edges)}/"
                f"{int(r.n_edges)}", va="center", fontsize=7)
    ax.set_xlim(0, d.targets.max() * 1.32)
    ax.set_xlabel("bilateral clock targets (FAFB+MCNS mean)")
    ax.set_title("Top-10 FM-shared upstream types by clock-target coverage",
                 fontsize=10)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles = [Patch(facecolor=CLASS_COLOR[c], label=c)
               for c in ("central", "visual", "sensory_other")
               if c in set(t.pre_class)]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.01))
    fig.text(0.01, 0.01, "FM-shared strict bilateral edges only; targets "
             "summed over covered clock types; BANC k/n = supported edges.",
             fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    FIGURES.mkdir(parents=True, exist_ok=True)
    base = FIGURES / "top10_type_coverage_FMshared"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[204]   {base.name}.png / .svg")
    return base.with_suffix(".png"), base.with_suffix(".svg")


def _scope_page(d, base, key, dkey, nkey, sort_keys, title, footnote,
                shared_max, tags):
    """One standalone coverage page: own-scope values, descending, rank 1 top.

    Drawn apart rather than as paired bars so each can go on a slide alone.
    Each page ranks on its own scope's values and names the type as that scope
    involves it — FAFB's AN05B101 is `AN_multi_92/AN_multi_97` whole-type but
    only `AN_multi_92` once the unilateral cells drop out — with the number of
    distinct neurons behind the bar and a short per-row tag.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    d = d.sort_values(sort_keys, ascending=False)
    fig, ax = plt.subplots(figsize=(9.2, 5.6))
    y = np.arange(len(d))
    colors = [CLASS_COLOR.get(c, CLASS_COLOR["other"]) for c in d.pre_class]
    ax.barh(y, d[key], color=colors, height=0.7)
    ax.invert_yaxis()          # rank 1 at the top, descending downward
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{getattr(r, dkey)} ({int(r.n_clock_types)} "
         f"{'type' if int(r.n_clock_types) == 1 else 'types'} · "
         f"{int(getattr(r, nkey))} cells)" for r in d.itertuples()],
        fontsize=8)
    for i, (r, tag) in enumerate(zip(d.itertuples(), tags)):
        v = getattr(r, key)
        ax.text(v + 0.6, i, f"{v:.1f}{('  ' + tag) if tag else ''}",
                va="center", fontsize=7,
                color="#333333" if tag else "#000000")
    ax.set_xlim(0, shared_max)
    ax.set_xlabel("bilateral clock targets (FAFB+MCNS mean)")
    ax.set_title(title, fontsize=10)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles = [Patch(facecolor=CLASS_COLOR[c], label=c)
               for c in ("central", "visual", "sensory_other")
               if c in set(d.pre_class)]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.01))
    fig.text(0.01, 0.006, footnote, fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    FIGURES.mkdir(parents=True, exist_ok=True)
    p = FIGURES / base
    fig.savefig(p.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(p.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[204]   {p.name}.png / .svg")
    return [p.with_suffix(".png"), p.with_suffix(".svg")]


def type_scope_plots(t):
    """The two cell scopes of the published top-10 as two standalone pages.

    Both pages share one x-axis so the two scopes are directly comparable;
    the whole-type page's order is the published one, so the bilateral-cells
    page tags only the rows where that order moved.
    """
    shared_max = max(t.targets.max(), t.targets_bilateral_cells.max()) * 1.34
    ordered = t.sort_values(["targets_bilateral_cells", "n_clock_types",
                             "synapses"], ascending=False)
    pages = [
        _scope_page(t, "top10_type_coverage_scope_whole_type", "targets",
                    "pre_display", "neurons_all",
                    ["targets", "n_clock_types", "synapses"],
                    "Clock-target coverage — all cells of the type "
                    "(published, whole-type edge)",
                    f"Scope: every gated cell of the upstream type — "
                    f"{int(t.neurons_all.sum())} distinct neurons across FAFB "
                    f"and male-CNS, of which {int(t.neurons_unilateral.sum())} "
                    "reach a clock type on one side only (`230`'s audit). "
                    "Axis shared with the bilateral-cells page.",
                    shared_max, [""] * len(t)),
        _scope_page(t, "top10_type_coverage_scope_bilateral_cells",
                    "targets_bilateral_cells", "pre_display_bilateral_cells",
                    "neurons_bilateral",
                    ["targets_bilateral_cells", "n_clock_types", "synapses"],
                    "Clock-target coverage — strict bilateral cells only",
                    f"Scope: only the {int(t.neurons_bilateral.sum())} of "
                    f"{int(t.neurons_all.sum())} distinct neurons that reach "
                    "that clock type on both sides; a type's name lists the "
                    "native groups still involved, so FAFB's AN05B101 keeps "
                    "only AN_multi_92. Axis shared with the whole-type page, "
                    "whose order is the published one.",
                    shared_max,
                    [f"[published #{int(r.rank)}]"
                     if int(r.rank) != i + 1 else ""
                     for i, r in enumerate(ordered.itertuples())]),
    ]
    return [p for pair in pages for p in pair]


def selected_coverage_plot(g):
    """The same page for all 14 selected types, bilateral cells only.

    `231`'s summary folder reports one population — the top-10 plus the hub
    additions — and one cell scope, so it needs a coverage page that already
    contains the four hub types. They enter ranked with the rest on their own
    bilateral values; the `[published #k]` tag says where a type of the
    published ten moved once the other ten are counted at this scope.
    """
    ordered = g.sort_values(["targets", "n_clock_types", "synapses"],
                            ascending=False)
    tags = [("[+hub]" if r.selection == "hub_addition" else
             (f"[published #{int(r.published_coverage_rank)}]"
              if int(r.published_coverage_rank) != i + 1 else ""))
            for i, r in enumerate(ordered.itertuples())]
    return _scope_page(
        g, "top14_type_coverage_bilateral_cells", "targets",
        "pre_display_bilateral_cells", "neurons_bilateral",
        ["targets", "n_clock_types", "synapses"],
        "Clock-target coverage — the 14 selected upstream types, "
        "strict bilateral cells only",
        f"Population: the published top-10 plus `205`'s "
        f"{int((g.selection == 'hub_addition').sum())} hub additions "
        f"(tagged `[+hub]`), counted only over the "
        f"{int(g.neurons_bilateral.sum())} cells that reach a clock type on "
        "both sides; a type's name lists the native groups still involved. "
        "Values are `43`, the same sums `13`/`29` publish for the ten.",
        float(g.targets.max()) * 1.34, tags)



def plot(table, dataset):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
    })
    scopes = ["global", "DN1pA", "5th-LNv+LNd_CRY+_ITP+"]
    titles = ["Global (all clock types)", "DN1pA",
              "5th-LNv + LNd_CRY+_ITP+"]
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 6.0))
    for ax, scope, title in zip(axes, scopes, titles):
        d = table[table.scope == scope].sort_values("rank")
        labels = []
        for r in d.itertuples():
            suffix = f" ({r.n_clock_types} types)" if (
                scope != "global" and r.n_clock_types > 1) else ""
            labels.append(f"{r.cell_display} {r.pre_soma_side}{suffix}")
        colors = [CLASS_COLOR.get(c, CLASS_COLOR["other"])
                  for c in d.pre_class]
        ax.barh(range(len(d)), d.targets, color=colors, height=0.7)
        ax.invert_yaxis()          # rank 1 at the top, descending downward
        ax.set_yticks(range(len(d)))
        ax.set_yticklabels(labels, fontsize=7)
        for i, r in enumerate(d.itertuples()):
            ax.text(r.targets + 0.5, i, f"{int(r.targets)}",
                    va="center", fontsize=7)
        ax.set_xlim(0, max(d.targets.max() * 1.18, 1))
        ax.set_xlabel("bilateral clock targets")
        ax.set_title(title, fontsize=10)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    handles = [Patch(facecolor=CLASS_COLOR[c], label=c)
               for c in ("central", "visual", "sensory_other")
               if c in set(table.pre_class)]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle(
        f"Top-10 bilateral non-clock upstream neurons — {dataset}",
        fontsize=12)
    fig.text(0.01, 0.01,
             "Strict bilateral targets, non-clock only; global sums across "
             "clock types. Ranking: targets, then synapses.",
             fontsize=6.5, alpha=0.75)
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    FIGURES.mkdir(parents=True, exist_ok=True)
    base = FIGURES / f"top10_bilateral_upstream_{dataset}"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[204]   {base.name}.png / .svg")
    return base.with_suffix(".png"), base.with_suffix(".svg")


def rank_section(rank):
    """The README block comparing the synapse ranking with `13`'s."""
    syn10 = rank[rank.in_top10_synapses]
    cov10 = rank[rank.in_top10_coverage]
    both = sorted(set(syn10.pre_key) & set(cov10.pre_key))
    out = sorted(set(cov10.pre_key) - set(syn10.pre_key))
    new = sorted(set(syn10.pre_key) - set(cov10.pre_key))
    per_vol = {}
    for lab, col in (("FAFB", "rank_synapses_FAFB"),
                     ("MCNS", "rank_synapses_MCNS"),
                     ("BANC", "rank_synapses_BANC")):
        per_vol[lab] = len(set(syn10.pre_key)
                           & set(rank.sort_values(col).head(10).pre_key))
    lines = [
        "",
        "## Ranking by synapses vs by coverage (FM-shared)",
        "",
        "`13` ranks the 65 FM-shared upstream types by how many clock",
        "neurons they reach. Ranking the same set by FM-mean clock",
        "synapses instead keeps only " + str(len(both)) + " of the",
        "coverage top-10:",
        "",
        "| # | upstream type | class | FM-mean syn | FAFB / MCNS |"
        " clock types | targets (mean) | rank by coverage |",
        "| ---: | --- | --- | ---: | --- | ---: | ---: | ---: |",
    ]
    for r in syn10.itertuples():
        lines.append(
            f"| {int(r.rank_synapses)} | {r.pre_display} | {r.pre_class} | "
            f"{r.synapses_fm_mean:,.1f} | {r.synapses_FAFB:,.0f} / "
            f"{r.synapses_MCNS:,.0f} | {int(r.clock_types)} | "
            f"{r.targets_mean:.1f} | {int(r.rank_coverage)} |")
    total_syn = float(rank.synapses_fm_mean.sum())
    lines += [
        "",
        "- Out of the top-10: " + ", ".join(out) + ".",
        "- In: " + ", ".join(new) + " — visual-system types that put most",
        "  of their mass on one or three clock types, so coverage ranking",
        "  never saw them.",
        f"- Mass vs breadth: the synapse top-10 holds "
        f"{syn10.synapses_fm_mean.sum():,.1f} of {total_syn:,.1f} FM-mean",
        f"  synapses "
        f"({100 * syn10.synapses_fm_mean.sum() / total_syn:.1f} %) on "
        f"{int(syn10.fm_edges.sum())}/{int(rank.fm_edges.sum())} edges "
        f"({100 * syn10.fm_edges.sum() / rank.fm_edges.sum():.1f} %), while",
        f"  the coverage top-10 holds {cov10.synapses_fm_mean.sum():,.1f} "
        f"({100 * cov10.synapses_fm_mean.sum() / total_syn:.1f} %) on "
        f"{int(cov10.fm_edges.sum())} edges "
        f"({100 * cov10.fm_edges.sum() / rank.fm_edges.sum():.1f} %).",
        f"- Hub reach: aMe12 enters on synapses and brings both 5th-LNv and",
        f"  LNd_CRY+_ITP+, but only {int(syn10.into_DN1pA.sum())} of DN1pA's",
        f"  {int(rank.into_DN1pA.sum())} FM-shared feeders are in the synapse",
        f"  top-10 against {int(cov10.into_DN1pA.sum())} under coverage. Neither",
        "  ranking is a complete hub picture, which is why `205` adds the hub",
        "  upstream explicitly.",
        f"- Stability: the synapse top-10 overlaps {per_vol['FAFB']}/10 with",
        f"  FAFB-only synapses, {per_vol['MCNS']}/10 with male-CNS-only and",
        f"  {per_vol['BANC']}/10 with BANC-supported synapses. Per-type",
        "  comparison: `tables/29_top10_rank_comparison.csv`.",
    ]
    return lines


def _page_label(name: str) -> str:
    """The `files` table's description of one coverage page."""
    if name.startswith("top14_upstream_types_by_hub"):
        return "the 14 selected types separated by hub group"
    if name.startswith("cumulative_coverage_top14_types"):
        return "cumulative clock TYPES reached by the 14 types, half-height axes"
    if name.startswith("cumulative_coverage_top14"):
        return "cumulative clock neurons reached by the 14 types, half-height axes"
    if name.startswith("cumulative_coverage_all_gated_types"):
        return "cumulative clock TYPES over every gated bilateral type"
    if name.startswith("cumulative_coverage_all_gated"):
        return "cumulative clock neurons over every gated bilateral type"
    if name.startswith("top14_"):
        return "coverage of the 14 selected types, bilateral-cells scope"
    if "bilateral_cells" in name:
        return "type-level coverage, bilateral-cells scope"
    return "type-level coverage, whole-type scope"


def readme(table, tc, prop, per_type, frac, pages, type_pages, rank,
           sc_edge, replay, comboscope, sel, pool, hub, cum_a, cum_b):
    lines = [
        "# `top10/` — top-10 bilateral non-clock upstream neurons",
        "",
        "Per dataset, strict bilateral non-clock upstream neurons ranked by",
        "bilateral clock targets (ties by synapses). **Global** sums targets",
        "across all clock types; **DN1pA** and **5th-LNv + LNd_CRY+_ITP+**",
        "are standalone scopes. FAFB and MCNS stay separate because bodyIds",
        "are dataset-specific.",
        "",
        "The table also carries `fmshared_edges` and `banc_direct_edges` for",
        "the row's upstream type from the FM-shared network (`10`); these",
        "annotate type-level support and are not part of the target count.",
        "",
        "## Top-3 per scope",
        "",
    ]
    for dataset in ("FAFB", "MCNS"):
        for scope in ("global", "DN1pA", "5th-LNv+LNd_CRY+_ITP+"):
            d = table[(table.dataset == dataset)
                      & (table.scope == scope)].sort_values("rank").head(3)
            lines.append(
                f"- **{dataset} / {scope}:** " + "; ".join(
                    f"{r.pre_display} {r.pre_soma_side} "
                    f"({int(r.targets)} targets)"
                    for r in d.itertuples()))
    lines += [
        "",
        "## Type-level coverage (FM-shared)",
        "",
        "FM-shared strict bilateral edges only; targets are summed over the",
        "clock types each upstream type covers (FAFB+MCNS mean).",
        "",
        "| # | upstream type | class | clock types | targets | BANC edges |",
        "| ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for r in tc.itertuples():
        lines.append(
            f"| {r.rank} | {r.pre_display} | {r.pre_class} | "
            f"{int(r.n_clock_types)} | {r.targets:.1f} | "
            f"{int(r.banc_direct_edges)}/{int(r.n_edges)} |")
    lines += [
        "",
        "## Two cell scopes",
        "",
        "The edge a type carries is a **whole-type** number: `193` sums every",
        "gated cell of the type, including cells that reach a clock type on",
        "one side only. `230`'s audit names those cells (AN05B101 is 4 cells",
        "per volume, 2 of them unilateral). The columns below keep both",
        "readings of the same FM-shared edge set; the published ranking is",
        "the whole-type one and does not move.",
        "",
        "| # | upstream type | targets all cells | targets bilateral cells | Δ | synapses all | synapses bilateral | Δ | neurons all | neurons bilateral | unilateral |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in tc.itertuples():
        lines.append(
            f"| {r.rank} | {r.pre_display} | {r.targets:.1f} | "
            f"{r.targets_bilateral_cells:.1f} | {r.targets_drop_pct:.1f} % | "
            f"{r.synapses:,.1f} | {r.synapses_bilateral_cells:,.1f} | "
            f"{r.synapses_drop_pct:.1f} % | {int(r.neurons_all)} | "
            f"{int(r.neurons_bilateral)} | {int(r.neurons_unilateral)} |")
    lines.append(
        f"\nTotals over the ten: {tc.targets.sum():.1f} → "
        f"{tc.targets_bilateral_cells.sum():.1f} targets and "
        f"{tc.synapses.sum():,.1f} → {tc.synapses_bilateral_cells.sum():,.1f} "
        f"synapses; {int(tc.neurons_unilateral.sum())} of "
        f"{int(tc.neurons_all.sum())} distinct contributing neurons are "
        "unilateral. "
        "Two standalone pages on a shared axis, descending from rank 1, "
        "name each type as its own scope involves it and give the distinct "
        "neuron count: `top10_type_coverage_scope_whole_type` and "
        "`top10_type_coverage_scope_bilateral_cells`. `29` "
        "carries `rank_coverage_bilateral_cells` for all 65 FM-shared types.")
    mv = rank[rank.coverage_rank_shift_bilateral_cells != 0]
    in10 = mv[mv.rank_coverage <= 10].sort_values("rank_coverage")
    worst = (mv.reindex(mv.coverage_rank_shift_bilateral_cells.abs()
                        .sort_values(ascending=False).index).head(1))
    lines += [
        "",
        f"Rank moves under the bilateral-cells scope: "
        f"{len(mv)} of {len(rank)} types change position. Inside the top-10: "
        + "; ".join(f"{r.pre_key} {int(r.rank_coverage)}→"
                    f"{int(r.rank_coverage_bilateral_cells)}"
                    for r in in10.itertuples())
        + (f". The largest move over all 65 is "
           + ", ".join(f"{r.pre_key} {int(r.rank_coverage)}→"
                       f"{int(r.rank_coverage_bilateral_cells)}"
                       for r in worst.itertuples())
           + ", i.e. a type whose coverage leans on cells that reach one "
             "hemisphere only."),
        "",
    ]
    renamed = tc[tc.pre_display_bilateral_cells != tc.pre_display]
    lines += [
        "",
        "Names are rebuilt from the native groups each scope involves, so a",
        "name shrinks when a whole native group is unilateral: "
        + ("; ".join(f"**{r.pre_display} → {r.pre_display_bilateral_cells}**"
                     for r in renamed.itertuples())
           if len(renamed) else "no name changes in this scope")
        + ". The gate proves every native `13` names is present in the "
        "whole-type walk, so a restricted name can only ever drop a native "
        "group the audit shows is unilateral.",
    ]
    lines += [
        "## Would the selection change?",
        "",
        "`205` builds its node set from the global top-10 by coverage plus",
        "each hub's top-3 by FM-mean synapses, both on the whole-type edge.",
        "`42_selection_restricted_scope.csv` replays those two rules on the",
        "bilateral-cells-only sums; the replay's published column is gated to",
        "reproduce `13` and `15`'s shipped node set exactly, so a difference",
        "below is the scope, not a different rule.",
        "",
        "| list | published | bilateral cells only | same order | added | dropped |",
        "| --- | --- | --- | :---: | --- | --- |",
    ]
    for r in replay.itertuples():
        lines.append(
            f"| {r.list} | {r.published} | {r.bilateral_cells_only} | "
            f"{'yes' if r.same_order else 'no'} | {r.added or '—'} | "
            f"{r.dropped or '—'} |")
    lines += ["", ""]
    lines += rank_section(rank)
    lines += [
        "",
        "## Top-10 output share (FM-shared)",
        "",
        "All 132 FM-shared edges are the denominator; clock-type reach uses",
        "the 31 shared clock types.",
        "",
        "| metric | top-10 | all | share |",
        "| --- | ---: | ---: | ---: |",
    ]
    for r in prop.itertuples():
        lines.append(
            f"| {r.metric} | {r.top10:,.1f} | {r.all:,.1f} | "
            f"{r.share:.1%} |")
    lines += [
        "",
        "## To-clock output fraction",
        "",
        "Denominator: **all outgoing synapses** of the types in each scope",
        "to every target; numerator: their outgoing synapses to clock neurons",
        "(all clock targets, not only FM-shared edges). Autapses removed.",
        f"Scopes: top-10, hub additions, and all {comboscope.split('_')[1]} —",
        "the additions are read from `205`'s node table (`15`'s `hub_group`)",
        "so this set is the shipped selection, not a hardcoded pair: it is",
        "**aMe12, MeVPLo2, SMP285, SMP538**, where the table previously said",
        "\"hub additions (aMe12 + MeVPLo2)\" and \"all 12\" from before the",
        "top-3-by-synapses rule. `>=3` columns repeat both sides after",
        "collapsing bodyId pairs at the >=3-synapse floor, and the",
        "`*_bilateral_cells` columns give the same fraction over only the",
        "strict bilateral cells of each type — the population the deck and",
        "the symmetry pages draw. Per-type rows: `tables/18`.",
        "",
        "| dataset | scope | total output | to clock | share | >=3 share | bilateral-cells share |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in frac.itertuples():
        lines.append(
            f"| {r.dataset} | {r.scope} | {r.total_synapses:,.0f} | "
            f"{r.to_clock_synapses:,.0f} | {r.share:.2%} | "
            f"{r.share_ge3:.2%} | {r.share_bilateral_cells:.2%} |")
    lines += [
        "",
        "`figures/top10_clock_output_share_whole_type.{png,svg}` keeps the",
        "bar form (bar = pooled share, markers = each volume, `+hub` tags).",
        "`figures/top10_clock_output_share_bilateral_cells.{png,svg}` uses",
        "**the symmetry page's grammar** (the user's ask): types down the y",
        "axis by the **MCNS name only** (`*` for a hub addition; the FAFB",
        "parenthetical was dropped on 2026-11-08, canvas width 3.6 in), share",
        "across x on 0-1, one point per volume",
        "(colour = volume), a capped horizontal line spanning the two volume",
        "shares with the pooled share as a short vertical line on it, one",
        "line weight throughout, and a dashed vertical line at the pooled",
        "share of the whole 14-type set. Since the user asked for each",
        "bodyId's share, the points are now the **individual bilateral",
        "cells** (one row each in `48_output_share_by_cell_bilateral.csv`,",
        "orange triangle = FAFB and blue circle = MCNS with soma sides",
        "merged, legend inside the axes), the capped line is their",
        "interquartile range and the vertical tick stays the type's pooled",
        "share; a gate requires the per-cell rows to add up to `18`'s",
        "per-type bilateral totals and cell counts. Both pages are the",
        "opposite denominator to the share of clock input in table `17`.",
        "",
        "## The shipped selection on one scope",
        "",
        f"`tables/43_top14_coverage_bilateral_cells.csv` is the {len(sel)} "
        "selected upstream types — the top-10 plus the hub additions — counted "
        "**only** over the cells that reach a clock type on both sides, ranked "
        "within those 14. It sums `41`'s per-edge bilateral columns, and the "
        "run refuses unless the ten rows `13` also publishes come out equal, "
        "so it is a re-grouping of published numbers rather than a new "
        "measurement. `tables/44_pool_share_bilateral_cells.csv` is table "
        "`17`'s question at that same scope and population, and "
        "`figures/top14_type_coverage_bilateral_cells.{png,svg}` draws `43` "
        "with `[+hub]` on the additions. `tables/45_upstream_types_by_hub_"
        "bilateral_cells.csv` separates the same population **by hub**: for "
        "each hub group it lists the selected types that reach that hub's "
        "clock type(s) bilaterally, ranked by the bilateral synapses they "
        "spend there, and labels each row `in_top10`, "
        "`in_hub_top3_shipped` (the membership `205`'s whole-type rule "
        "shipped) and `in_both` — the types a coverage rank and a hub rank "
        "agree on. `figures/top14_upstream_types_by_hub_bilateral_cells` draws "
        "the four panels. `231`'s summary folder is built on these tables "
        "because it reports one population at one scope; the two-scope "
        "comparison above stays the published form.",
        "",
        "## Cumulative coverage",
        "",
        "`tables/46` and `tables/47` answer *how much of the clock roster the "
        "bilateral upstream covers as types are added*, counting each clock "
        "neuron once even when several types contact it: every step unions "
        "the new type's target bodyIds with the running set. `46` walks the "
        "14 selected types in `43`'s rank order over the FM-shared edges; "
        "`47` walks **every** type whose bilateral edge passes the 1 % "
        "adjusted-ratio gate in that volume (`193`'s `01`, `pass_1pct`), "
        "ranked by that volume's own coverage. Both carry one row per step "
        "per volume with the running count and its fraction of the roster "
        "(242 FAFB / 245 male-CNS). "
        "`figures/cumulative_coverage_top14_bilateral_cells` and "
        "`figures/cumulative_coverage_all_gated_bilateral_cells` draw the two "
        "versions as two pages, one line per volume, each drawn as steps "
        "(`steps-post`, one step per type). **Neither page carries a "
        "footnote** (the user's ask, 2026-11-07): the scope statement, the "
        "unilateral-cell exclusion counts (FAFB 208, male-CNS 280) and the "
        "endpoints (196/242 + 208/245 for the 14; 223/242 + 239/245 for all "
        "gated types) live here and in the run record, not on the figure. "
        "The walk is gated: each "
        "selected type's union size equals the sum of its `41` per-volume "
        "target columns, and both curves are monotone and bounded by the "
        "roster. **Both curves apply the same cell exclusion**: a cell counts "
        "for a clock type only when it reaches that type on both sides, so "
        "unilateral-projecting bodyIds of a bilateral type are dropped from "
        "the full curve exactly as from the 14-type one. The run measures "
        "what that removes (FAFB 208 unilateral cell-clock contacts, union "
        "225 -> 223; male-CNS 280, union 243 -> 239) and gates the published "
        "full curve to equal the bilateral-cell union.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/12_top10_bilateral_upstream.csv` | cell-level scopes, both datasets |",
        "| `tables/13_top10_type_coverage.csv` | type-level FM-shared coverage top-10, whole-type and bilateral-cells-only scopes |",
        "| `tables/29_top10_rank_comparison.csv` | all 65 FM-shared types ranked by synapses vs by coverage (both cell scopes), with the per-volume ranks |",
        "| `tables/17_top10_output_proportion.csv` | top-10 share of edges, clock types, targets and synapses |",
        "| `tables/18_top10_clock_output_fraction.csv` | per-type to-clock fraction, top-10 + hub additions, raw and >=3, both cell scopes |",
        f"| `tables/19_top10_clock_output_summary.csv` | top-10 / hub-additions / {comboscope}, per dataset and pooled, both cell scopes |",
        "| `tables/41_fmshared_edge_cell_scopes.csv` | every FM-shared edge, reach under both cell scopes |",
        "| `tables/42_selection_restricted_scope.csv` | `205`'s top-10 and hub top-3 replayed on each scope |",
        "| `tables/43_top14_coverage_bilateral_cells.csv` | the shipped selection — top-10 + hub additions — on the strict bilateral cells only, ranked within the 14 |",
        f"| `tables/44_pool_share_bilateral_cells.csv` | what those {len(sel)} types carry of the FM-shared pool at the same scope |",
        "| `tables/45_upstream_types_by_hub_bilateral_cells.csv` | each hub group's own upstream types among the selection, ranked on it bilaterally, with the top-10 / shipped-top-3 overlap labels |",
        "| `tables/46_cumulative_coverage_top14.csv` | cumulative distinct clock neurons reached as the 14 selected types are added in rank order, per volume |",
        "| `tables/47_cumulative_coverage_all_gated.csv` | the same curve over every bilateral type passing the 1 % gate, per volume |",
        "| `tables/48_output_share_by_cell_bilateral.csv` | one row per bilateral cell: its outgoing synapses, clock-directed part and share |",
        "| `tables/49_cumulative_coverage_top14_types.csv` | the 14-type cumulative curve counting distinct clock TYPES reached (not neurons), in the same rank order, per volume |",
        "| `tables/50_cumulative_coverage_all_gated_types.csv` | the all-gated cumulative curve counting distinct clock TYPES reached, per volume and per gated type |",
    ]
    for p in pages:
        lines.append(f"| `{p.name}` | cell-level top-10 panels |")
    for p in type_pages:
        lines.append(f"| `{p.name}` | " + _page_label(p.name) + " |")
    lines += [
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/204_top10_bilateral_upstream.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png")) \
        + sorted(FIGURES.glob("*.svg")) \
        + [p for p in (OUT / "README.md", OUT / "manifest.json")
           if p.is_file()]
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[204] archived {len(moved)} prior deliverables")
    log(f"[204] top-10 bilateral upstream — {datetime.now():%Y-%m-%d %H:%M:%S}")
    frames_all = []
    pages = []
    for dataset in SAFES:
        d05, d08, native = load(dataset)
        t = frames(d05, d08, dataset, native)
        frames_all.append(t)
        pages += list(plot(t, dataset))
    table = annotate_banc(pd.concat(frames_all, ignore_index=True))
    table = table[["dataset", "scope", "rank", "bodyId_pre", "pre_key",
                   "pre_display", "pre_native", "cell_display",
                   "pre_soma_side", "pre_class",
                   "n_clock_types", "targets", "synapses",
                   "fmshared_edges", "banc_direct_edges"]]
    table.to_csv(TABLES / "12_top10_bilateral_upstream.csv", index=False)
    sc_raw, nf_raw = edge_scope()
    scope = scope_by_type(sc_raw)
    ne = neuron_by_type(nf_raw)
    sc_edge = edge_scope_table(
        sc_raw, pd.read_csv(ROOT / "network" / "tables"
                            / "10_fmshared_edges.csv"))
    sc_edge.to_csv(TABLES / "41_fmshared_edge_cell_scopes.csv", index=False)
    tc = type_coverage(scope, ne)
    tc.to_csv(TABLES / "13_top10_type_coverage.csv", index=False)
    rank = rank_comparison(scope)
    rank.to_csv(TABLES / "29_top10_rank_comparison.csv", index=False)
    replay, (_base, _new) = selection_replay(sc_edge, rank, tc)
    replay.to_csv(TABLES / "42_selection_restricted_scope.csv", index=False)
    for r in replay.itertuples():
        log(f"[204] replay {r.list}: "
            + ("unchanged" if r.same_order else
               f"changes (adds {r.added or '-'}, drops {r.dropped or '-'})"))
    both = int((rank.in_top10_synapses & rank.in_top10_coverage).sum())
    log(f"[204] rank comparison: {len(rank)} FM-shared upstream types, "
        f"{both} of 10 in both top-10s")
    type_pages = list(type_plot(tc)) + list(type_scope_plots(tc))
    #: the single-scope view `231`'s summary folder is built on
    sel = selected_coverage(ne, rank, sc_edge)
    sel.to_csv(TABLES / "43_top14_coverage_bilateral_cells.csv", index=False)
    sel_pages = list(selected_coverage_plot(sel))
    (cum_a, cum_b, roster_n, n_types, excl, cum_a_types, cum_b_types,
     types_roster, types_roster_all) = cumulative_coverage(sel, sc_edge)
    cum_a.to_csv(TABLES / "46_cumulative_coverage_top14.csv", index=False)
    cum_b.to_csv(TABLES / "47_cumulative_coverage_all_gated.csv", index=False)
    cum_a_types.to_csv(TABLES / "49_cumulative_coverage_top14_types.csv",
                       index=False)
    cum_b_types.to_csv(TABLES / "50_cumulative_coverage_all_gated_types.csv",
                       index=False)
    cum_pages = list(cumulative_plots(cum_a, cum_b, roster_n, n_types, excl,
                                      cum_a_types, cum_b_types, types_roster,
                                      types_roster_all))
    hub = hub_split(sc_edge, sel, rank)
    hub.to_csv(TABLES / "45_upstream_types_by_hub_bilateral_cells.csv",
               index=False)
    hub_pages = list(hub_split_plot(hub))
    prop = output_proportion()
    prop.to_csv(TABLES / "17_top10_output_proportion.csv", index=False)
    pool = pool_share_bilateral(sel, ne, sc_edge)
    pool.to_csv(TABLES / "44_pool_share_bilateral_cells.csv", index=False)
    per_type, frac, comboscope, share_cells = clock_output_fraction()
    share_cells.to_csv(TABLES / "48_output_share_by_cell_bilateral.csv",
                       index=False)
    out_pages = list(output_share_plots(per_type, frac, comboscope,
                                      ne, tc))
    out_pages += list(output_share_plot_bilateral(per_type, frac, comboscope,
                                                  nf_raw, tc, share_cells))
    per_type.to_csv(TABLES / "18_top10_clock_output_fraction.csv",
                    index=False)
    frac.to_csv(TABLES / "19_top10_clock_output_summary.csv", index=False)
    (OUT / "README.md").write_text(
        readme(table, tc, prop, per_type, frac, pages,
               type_pages + sel_pages + hub_pages + cum_pages + out_pages,
               rank, sc_edge, replay, comboscope, sel, pool, hub,
               cum_a, cum_b),
        encoding="utf-8")
    manifest = {
        "script": "analysis/204_top10_bilateral_upstream.py",
        "operation": "204 — top-10 bilateral non-clock upstream neurons",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "strict bilateral non-clock cells; rank by bilateral clock "
                "targets then synapses; FAFB/MCNS separate; BANC columns "
                "are FM-shared type-edge annotations; table 29 re-ranks the "
                "65 FM-shared types by FM-mean clock synapses; tables 43/44/45 "
                "give the shipped 14-type selection at the strict "
                "bilateral-cell scope alone, 45 split by hub group",
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  (TABLES / "12_top10_bilateral_upstream.csv",
                   TABLES / "13_top10_type_coverage.csv",
                   TABLES / "29_top10_rank_comparison.csv",
                   TABLES / "17_top10_output_proportion.csv",
                   TABLES / "18_top10_clock_output_fraction.csv",
                   TABLES / "19_top10_clock_output_summary.csv",
                   TABLES / "41_fmshared_edge_cell_scopes.csv",
                   TABLES / "42_selection_restricted_scope.csv",
                   TABLES / "43_top14_coverage_bilateral_cells.csv",
                   TABLES / "44_pool_share_bilateral_cells.csv",
                   TABLES / "45_upstream_types_by_hub_bilateral_cells.csv",
                   TABLES / "46_cumulative_coverage_top14.csv",
                   TABLES / "47_cumulative_coverage_all_gated.csv",
                   TABLES / "48_output_share_by_cell_bilateral.csv",
                   TABLES / "49_cumulative_coverage_top14_types.csv",
                   TABLES / "50_cumulative_coverage_all_gated_types.csv",
                   *out_pages, *pages, *sel_pages, *hub_pages, *cum_pages,
                   *type_pages, OUT / "README.md")],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-top10")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    renamed = tc[tc.pre_display_bilateral_cells != tc.pre_display]
    head3 = ", ".join(f"{r.pre_display_bilateral_cells} {r.targets:.1f}"
                      for r in sel.head(3).itertuples())
    pool_txt = "; ".join(f"{r.metric} {r.selected_14:,.1f}/"
                         f"{r.fmshared_pool:,.1f} ({r.share:.1%})"
                         for r in pool.itertuples())
    hub_txt = "; ".join(
        f"{lab} {int((hub.hub_group == lab).sum())} types (shipped top-3 "
        + ", ".join(hub[(hub.hub_group == lab) & hub.in_hub_top3_shipped]
                    .sort_values("rank_in_hub").pre_key) + ")"
        for lab in ("DN1pA", "5th-LNv+LNd_CRY+_ITP+", "s-CPDN3d1",
                    "other clock"))
    both_txt = ", ".join(f"{r.hub_group}←{r.pre_key}"
                         for r in hub[hub.in_both].itertuples())
    lines = [
        f"# 204 — top-10 bilateral upstream neurons "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Top-10 strict bilateral non-clock upstream neurons",
        "globally across all clock types, and standalone for DN1pA and",
        "5th-LNv + LNd_CRY+_ITP+.",
        "",
        "**Method.** Per dataset; rank by bilateral clock targets (sum",
        "across the scope's clock types), ties by synapses. BANC columns",
        "count FM-shared type edges of the row's upstream type.",
        "",
        "**Top global.** " + "; ".join(
            f"{ds} " + ", ".join(
                f"{r.pre_display} {r.pre_soma_side} {int(r.targets)}"
                for r in table[(table.dataset == ds)
                               & (table.scope == "global")]
                .sort_values("rank").head(3).itertuples())
            for ds in ("FAFB", "MCNS")) + ".",
        "",
        "**Ranking by synapses vs coverage.** " + (\
            f"{both} of 10 types are in both top-10s; the synapse top-10 "
            "adds " + ", ".join(sorted(\
                set(rank[rank.in_top10_synapses].pre_key)
                - set(rank[rank.in_top10_coverage].pre_key)))
            + " and drops " + ", ".join(sorted(\
                set(rank[rank.in_top10_coverage].pre_key)
                - set(rank[rank.in_top10_synapses].pre_key)))
            + ". Table `29`."),
        "",
        "**FM-shared type coverage.** " + "; ".join(
            f"{r.pre_display} {r.targets:.1f} targets / "
            f"{int(r.n_clock_types)} clock types"
            for r in tc.head(5).itertuples()) + ".",
        "",
        "**Two cell scopes.** The FM-shared edge a type carries counts every",
        "gated cell of that type, including cells that reach a clock type on",
        "one side only. `13` now carries both readings side by side and",
        "`figures/top10_type_coverage_scope_whole_type` and",
        "`..._scope_bilateral_cells` draw them on shared axes, each page",
        "descending from its own rank 1 and naming the type as that scope",
        "involves it: over the",
        f"top-10, {tc.targets.sum():.1f} → {tc.targets_bilateral_cells.sum():.1f}",
        f"targets and {tc.synapses.sum():,.1f} → "
        f"{tc.synapses_bilateral_cells.sum():,.1f} synapses, with "
        f"{int(tc.neurons_unilateral.sum())} of "
        f"{int(tc.neurons_all.sum())} distinct contributing neurons",
        "unilateral (`230` names them per cell). Where a native group is "
        "unilateral everywhere it touches, the restricted page drops it "
        "from the name: "
        + ("none in this scope" if not len(renamed) else "; ".join(
            f"{r.pre_display} -> {r.pre_display_bilateral_cells}"
            for r in renamed.itertuples()))
        + ". The gate proves every native `13` names is present in the "
        "whole-type walk, so a restricted name can only shrink. The "
        "published ranking and every published column are unchanged — the "
        "gate re-derives the whole-type numbers from the same cache and "
        "refuses drift beyond 0.01, so the two scopes are one population "
        "measured twice.",
        "",
        "**Would the selection change?** "
        + " ".join(
            f"{r.list}: {'unchanged' if r.same_order else 'changes'}"
            + (f" (+{r.added}, -{r.dropped})"
               if (r.added or r.dropped) else "") + "."
            for r in replay.itertuples()),
        "",
        "**Single-scope view of the shipped selection.** `43` is the "
        f"{len(sel)} selected types (10 top-10 + "
        f"{int((sel.selection == 'hub_addition').sum())} hub additions) "
        "counted over only the strict bilateral cells, ranked within the 14: "
        f"{head3} … down to {sel.targets.min():.1f}; "
        f"{int(sel.neurons_bilateral.sum())} "
        "bilateral neurons in total. The gate sums `41`'s per-edge bilateral "
        "columns and requires the ten shared rows to equal `13`'s "
        "`*_bilateral_cells` values, so the 14-type table is a re-grouping of "
        "published numbers. `44` gives the pool share at the same scope: "
        + pool_txt
        + ". Page `top14_type_coverage_bilateral_cells` draws `43`, tagging "
        "the additions `[+hub]` and any published type whose rank moved inside "
        "the 14.",
        "",
        "**Hub split.** `45` separates the same population by hub group: "
        + hub_txt + f". {int(hub.in_both.sum())} rows are types in both a "
        "hub's shipped top-3 and the published top-10: "
        + both_txt + ". Page `top14_upstream_types_by_hub_bilateral_cells` "
        "draws the four panels; the gates require each re-derived top-3 to "
        "cover `15`'s additions for that hub and the additions overall to "
        "equal the shipped set.", 
        "",
        "**Top-10 output share.** " + "; ".join(
            f"{r.metric} {r.top10:,.1f}/{r.all:,.1f} ({r.share:.1%})"
            for r in prop.itertuples()) + ".",
        "",
        "**To-clock output fraction, corrected scope.** The hub additions "
        "are now read from `15`'s `hub_group`, so the combined scope is the "
        f"shipped 14-type selection ({comboscope}), not the hardcoded "
        "`aMe12 + MeVPLo2` / `all_12` the table carried since before the "
        "top-3-by-synapses rule; `18`/`19` also gained the "
        "`*_bilateral_cells` columns, and two standalone pages "
        "(`top10_clock_output_share_whole_type`, `..._bilateral_cells`) "
        "draw the share per type.",
        "**To-clock output fraction.** " + "; ".join(
            f"{r.dataset}/{r.scope} {r.to_clock_synapses:,.0f}/"
            f"{r.total_synapses:,.0f} ({r.share:.2%}; >=3 "
            f"{r.share_ge3:.2%})"
            for r in frac.itertuples()) + ".",
        "",
        "**Pages.** " + "; ".join(
            f"`{p.relative_to(be.PROJECT)}`" for p in (*pages, *type_pages))
        + ".",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/204_top10_bilateral_upstream.py`.",
    ]
    (record / "record.md").write_text("\n".join(lines) + "\n",
                                      encoding="utf-8")
    log(f"[204] table: {TABLES / '12_top10_bilateral_upstream.csv'}")
    log(f"[204] record: {record}")
    log("[204] DONE")


if __name__ == "__main__":
    main()
