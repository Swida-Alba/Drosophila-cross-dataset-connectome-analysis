#!/usr/bin/env python
"""205 — top-10 FM-shared upstream plus the hub-clock upstream network.

Question
    What does a focused network look like when it keeps the top-10
    FM-shared upstream types by clock-target coverage together with the
    strongest bilateral upstream of each hub — the top-3 by synapses of
    DN1pA, of 5th-LNv + LNd_CRY+_ITP+, and of s-CPDN3d1?

Inputs
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/top10/tables/13_top10_type_coverage.csv

Outputs
    data/clock-upstream-2hop/bilateral/top10_hub/
      README.md, manifest.json
      tables/14_top10_hub_edges.csv
      tables/15_top10_hub_nodes.csv
      figures/clock_top10_hub_FMshared_network.html
      figures/clock_top10_hub_FMshared_heatmap.html
      figures/clock_top10_hub_bilateral_cells_heatmap.html
      figures/clock_top10_hub_bilateral_sides_network.html
      tables/16_top10_hub_matrix.csv
      tables/17_top10_hub_matrix_bilateral_cells.csv
      tables/18_top10_hub_lr_sides.csv
    records/<date>_type_mapper-clock-top10-hub-network/

Rule
    Start from the top-10 FM-shared upstream types (from `13`, ranked by
    clock-target coverage) and add the **top-3 by synapse count** of each
    hub: DN1pA, 5th-LNv + LNd_CRY+_ITP+ (ranked as one group, since they
    share aMe12; the pair has only two FM-shared upstream types, so its
    top-3 is its whole list), and s-CPDN3d1. Every FM-shared edge of the
    selected types is drawn: an addition is not clipped to its hub clock,
    since its other clock targets are just as real a bilateral upstream of
    clock neurons. History: the hub rule began as *every* type with an edge
    into the then-two hubs (2026-11-03), was clipped to hub-clock edges the
    same day, widened back to every FM-shared edge on 2026-11-04, and became
    this top-3-by-synapses rule with s-CPDN3d1 added as a third hub on
    2026-11-05 — which took DNpe035 out and brought SMP538 in while keeping
    the same 14 upstream / 27 clock / 41-node set, so the saved arrangement
    still fits. The additions are marked `*` so the reason they joined stays
    legible. Edge hover inherits the per-volume targets, synapse count, plain
    connection ratio and adjusted ratio from `10`; edge hue is the presynaptic
    NT consensus, all edges are solid (FM-shared only, no BANC), and the
    default metric is the adjusted ratio (width/filter/opacity bins 1-5 % /
    5-10 % / >10 %), following `docs/color_guide.md`.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

m202 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m202", Path(__file__).with_name("202_clock_upstream_hub_network.py")))
m202.__spec__.loader.exec_module(m202)
m66 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m66", Path(__file__).with_name("66_clock_conservation_heatmap.py")))
m66.__spec__.loader.exec_module(m66)
from vispath_pkg.vispath import (  # noqa: E402
    VisConnMatInteractive, VisualizePath)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "top10_hub"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
#: the hubs the focused set is built around, each contributing its own
#: top-`HUB_TOP` upstream types by FM-mean synapses. 5th-LNv and
#: LNd_CRY+_ITP+ are one group: they share aMe12 and rank together.
HUB_GROUPS = {
    "DN1pA": ("DN1pA",),
    "5th-LNv+LNd_CRY+_ITP+": ("5th-LNv", "LNd_CRY+_ITP+"),
    "s-CPDN3d1": ("s-CPDN3d1",),
}
HUB_TOP = 3
HUBS = {c for cts in HUB_GROUPS.values() for c in cts}


def log(*a):
    print(*a, flush=True)


def hub_selection(edges):
    """Top-`HUB_TOP` upstream types of each hub group, by FM-mean synapses."""
    chosen, detail = {}, {}
    for name, cts in HUB_GROUPS.items():
        g = (edges[edges.clock_type.isin(cts)]
             .groupby("pre_key").agg(syn=("weight", "sum"),
                                     hub_clocks=("clock_type", "nunique"))
             .reset_index()
             .sort_values(["syn", "hub_clocks", "pre_key"],
                          ascending=[False, False, True]))
        take = list(g.head(HUB_TOP).pre_key)
        chosen[name] = take
        detail[name] = [(r.pre_key, float(r.syn), int(r.hub_clocks))
                        for r in g.head(HUB_TOP).itertuples()]
    return (set().union(*[set(v) for v in chosen.values()]), chosen, detail)


def build():
    edges = pd.read_csv(ROOT / "network" / "tables" /
                        "10_fmshared_edges.csv", dtype={"pre_key": str,
                                                        "clock_type": str})
    top = pd.read_csv(ROOT / "top10" / "tables" /
                      "13_top10_type_coverage.csv", dtype={"pre_key": str})
    top_keys = set(top.pre_key)
    hub_keys, hub_chosen, hub_detail = hub_selection(edges)
    #: the node SET is hub-driven, the edge set is not: every FM-shared edge
    #: of a selected type is drawn, hub additions included
    edges = edges[edges.pre_key.isin(top_keys | hub_keys)].copy()
    edges = edges.reset_index(drop=True)
    cs = m202.m193.cs
    if not top_keys <= set(edges.pre_key):
        cs.fail("a top-10 type has no FM-shared edge in the selection")
    missing_hub = sorted(hub_keys - set(edges.pre_key))
    if missing_hub:
        cs.fail(f"hub additions dropped from the selection: {missing_hub}")
    for name, take in hub_chosen.items():
        if not take:
            cs.fail(f"hub group {name} selected no upstream type")
        g = edges[edges.pre_key.isin(take) & edges.clock_type.isin(
            HUB_GROUPS[name])]
        if g.empty:
            cs.fail(f"hub group {name}: its top-{HUB_TOP} types have no "
                    "FM-shared edge into it")
    #: the whole-type scope was adopted on 2026-11-04; the hub rule became
    #: top-3-by-synapses on 2026-11-05 — 14 upstream types over 27 clock
    #: types both times. The edge set stays 14/27; the node set adds the 5
    #: clock types with no bilateral upstream as orphans (46 nodes).
    if (edges.pre_key.nunique(), edges.clock_type.nunique()) != (14, 27):
        cs.fail(f"edge set drifted to {edges.pre_key.nunique()} upstream / "
                f"{edges.clock_type.nunique()} clock, expected 14 / 27")
    hub_of = {k: name for name, ks in hub_chosen.items() for k in ks}
    upstream = edges.drop_duplicates("pre_key")
    rows = []
    for r in upstream.itertuples():
        rows.append({
            "node": r.pre_key, "label": r.pre_display,
            "role": "upstream", "class": r.pre_class,
            #: which hub group pulled this type in ("" for the global top-10)
            "hub_group": "" if r.pre_key in top_keys else hub_of.get(
                r.pre_key, ""),
            "color": m202.PARTNER_GREY,
        })
    clock_colors = m202.m193.cs.normalized_clock_colors()
    for ct in sorted(edges.clock_type.unique()):
        rows.append({
            "node": ct, "label": ct, "role": "clock", "class": "clock",
            "hub_group": ct if ct in HUBS else "",
            "color": clock_colors.get(ct, m202.CLOCK),
        })
    #: clock types that receive no bilateral upstream from the 14 selected
    #: types are drawn as orphan (edge-less) nodes so the reader sees what the
    #: selection does NOT reach, not only what it does
    reached = set(edges.pre_key) | set(edges.clock_type)
    for ct in sorted(set(cs.CLOCK_TYPES) - set(edges.clock_type)):
        rows.append({
            "node": ct, "label": ct, "role": "clock", "class": "clock",
            "hub_group": ct if ct in HUBS else "",
            "color": clock_colors.get(ct, m202.CLOCK),
        })
    nodes = pd.DataFrame(rows)
    nodes["orphan"] = ~nodes.node.isin(reached)
    return edges, nodes, top_keys, hub_keys, hub_detail


def heatmap(edges, top, hub_only):
    """14 x 27 NT-coloured FM-shared matrix; dark outline = BANC direct."""
    hub_set = set(hub_only)
    row_keys = list(top.sort_values("rank").pre_key) + list(hub_only)
    labels = [f"{k}*" if k in hub_set else k for k in row_keys]
    label_of = dict(zip(row_keys, labels))
    cols = [c for c in m202.m193.cs.CLOCK_TYPES
            if c in set(edges.clock_type)]
    mat = pd.DataFrame(0.0, index=labels, columns=cols)
    fill, fill_value, outline = {}, {}, {}
    for r in edges.itertuples():
        row = label_of[r.pre_key]
        mat.loc[row, r.clock_type] = float(r.weight)
        fill[(row, r.clock_type)] = r.nt_label
        fill_value[(row, r.clock_type)] = float(r.weight)
        if r.banc_direct:
            outline[(row, r.clock_type)] = {
                "width": 1.6, "color": "#333333"}
    # White means no FM-shared edge; every matrix cell is styled so the
    # caller's NT fill is the page default.
    for row in labels:
        for col in cols:
            fill.setdefault((row, col), "None")
            fill_value.setdefault((row, col), 0.0)
    fill_scale = {"None": "#FFFFFF"}
    for nt in sorted(set(edges.nt)):
        label = m202.NT_LABELS[nt]
        if nt == "unknown":
            fill_scale[label] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        elif nt in m66.TX_RAMPS:
            fill_scale[label] = m66.TX_RAMPS[nt]
        else:
            fill_scale[label] = ["#FFFFFF", m202.NT_COLORS[nt]]
    matrix_csv = TABLES / "16_top10_hub_matrix.csv"
    mat.to_csv(matrix_csv)
    page = FIGURES / "clock_top10_hub_FMshared_heatmap.html"
    VisConnMatInteractive(
        cmat=mat, filename=str(page),
        title="Top-10 + hub upstream — FM-shared synapses (NT hue, "
              "shade = synapses; dark outline = BANC direct)",
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=[[0, "#ffffff"], [1, "#1F4E79"]],
        zmin=0.0, zmax=float(mat.values.max()),
        metric_name="synapses (FAFB+MCNS mean)",
        square_cells=False, inline_plotly=True,
        margin_left=140, margin_bottom=190,
        init_width=1500, init_height=780,
        cell_fill=fill, fill_scale=fill_scale,
        fill_label="Transmitter (shade = synapses)",
        fill_value=fill_value, fill_range=(0.0, 800.0),
        cell_outline=outline, cell_value_decimals=0,
        cell_value_ignore="0", cell_value_integers_bare=True)
    if not page.is_file() or page.stat().st_size < 100_000:
        raise RuntimeError("heatmap page missing or too small")
    text = page.read_text(encoding="utf-8", errors="ignore")
    for needle in ("BANC direct", "FM-shared synapses",
                   "synapses (FAFB+MCNS mean)", "Transmitter"):
        if needle not in text:
            raise RuntimeError(f"heatmap page lacks {needle!r}")
    log(f"[205]   {page.name}")
    return page, matrix_csv


def heatmap_bilateral(edges, top, hub_only):
    """The same 14 × 27 matrix, counted over the strict bilateral cells only.

    `heatmap()` shades the published FM-shared edge: every gated cell of the
    upstream type, including cells that reach that clock type on one side only.
    `231`'s summary folder reports one cell scope, so this page keeps the same
    rows, columns, transmitter hue and BANC outline but takes each cell's
    synapses from `204`'s `41` bilateral columns — the same numbers the
    coverage, output and symmetry pages are built on. Rows are named by the
    native groups their bilateral cells actually involve (`43`'s scope names),
    so FAFB's AN05B101 reads `AN05B101(AN_multi_92)` here.
    """
    cs = m202.m193.cs
    sc = pd.read_csv(ROOT / "top10" / "tables"
                     / "41_fmshared_edge_cell_scopes.csv",
                     dtype={"pre_key": str, "clock_type": str})
    cov = pd.read_csv(ROOT / "top10" / "tables"
                      / "43_top14_coverage_bilateral_cells.csv",
                      dtype={"pre_key": str})
    m = edges.merge(
        sc[["clock_type", "pre_key", "syn_bilateral_cells_fm_mean",
            "targets_bilateral_cells_fm_mean", "cells_bilateral"]],
        on=["clock_type", "pre_key"], how="left", validate="one_to_one")
    if m.syn_bilateral_cells_fm_mean.isna().any():
        cs.fail(f"{int(m.syn_bilateral_cells_fm_mean.isna().sum())} selected "
                "edges have no scope row in `41`")
    over = m[m.syn_bilateral_cells_fm_mean > m.weight + 1e-9]
    if len(over):
        cs.fail(f"bilateral-cell mass exceeds the whole-type edge on "
                f"{len(over)} edges")
    if (m.cells_bilateral < 1).any():
        cs.fail("a selected edge has no bilateral cell, so the matrix would "
                "hide an edge the network draws")
    zero = m[m.syn_bilateral_cells_fm_mean <= 0]
    if len(zero):
        cs.fail(f"{len(zero)} edges have bilateral cells but no bilateral "
                "mass, so the two matrices would not fill alike: "
                f"{zero[['pre_key', 'clock_type']].to_dict('records')}")
    names = dict(zip(cov.pre_key, cov.pre_display_bilateral_cells))
    hub_set = set(hub_only)
    row_keys = list(top.sort_values("rank").pre_key) + list(hub_only)
    if set(row_keys) != set(edges.pre_key):
        cs.fail("the bilateral matrix rows are not the shipped 14 types")
    labels = [f"{names[k]}*" if k in hub_set else names[k] for k in row_keys]
    if len(set(labels)) != len(labels):
        cs.fail("two scope names collide in the bilateral matrix")
    label_of = dict(zip(row_keys, labels))
    cols = [c for c in m202.m193.cs.CLOCK_TYPES if c in set(edges.clock_type)]
    mat = pd.DataFrame(0.0, index=labels, columns=cols)
    fill, fill_value, outline = {}, {}, {}
    for r in m.itertuples():
        row = label_of[r.pre_key]
        mat.loc[row, r.clock_type] = float(r.syn_bilateral_cells_fm_mean)
        fill[(row, r.clock_type)] = r.nt_label
        fill_value[(row, r.clock_type)] = float(r.syn_bilateral_cells_fm_mean)
        if r.banc_direct:
            outline[(row, r.clock_type)] = {"width": 1.6, "color": "#333333"}
    for row in labels:
        for col in cols:
            fill.setdefault((row, col), "None")
            fill_value.setdefault((row, col), 0.0)
    fill_scale = {"None": "#FFFFFF"}
    for nt in sorted(set(edges.nt)):
        label = m202.NT_LABELS[nt]
        if nt == "unknown":
            fill_scale[label] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        elif nt in m66.TX_RAMPS:
            fill_scale[label] = m66.TX_RAMPS[nt]
        else:
            fill_scale[label] = ["#FFFFFF", m202.NT_COLORS[nt]]
    matrix_csv = TABLES / "17_top10_hub_matrix_bilateral_cells.csv"
    mat.to_csv(matrix_csv)
    page = FIGURES / "clock_top10_hub_bilateral_cells_heatmap.html"
    VisConnMatInteractive(
        cmat=mat, filename=str(page),
        title="Top-10 + hub upstream — synapses on the strict bilateral "
              "cells only (NT hue, shade = synapses; dark outline = BANC "
              "direct)",
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=[[0, "#ffffff"], [1, "#1F4E79"]],
        zmin=0.0, zmax=float(mat.values.max()),
        metric_name="bilateral-cell synapses (FAFB+MCNS mean)",
        square_cells=False, inline_plotly=True,
        margin_left=170, margin_bottom=190,
        init_width=1500, init_height=780,
        cell_fill=fill, fill_scale=fill_scale,
        fill_label="Transmitter (shade = synapses)",
        fill_value=fill_value, fill_range=(0.0, 800.0),
        cell_outline=outline, cell_value_decimals=0,
        cell_value_ignore="0", cell_value_integers_bare=True)
    if not page.is_file() or page.stat().st_size < 100_000:
        raise RuntimeError("bilateral heatmap page missing or too small")
    text = page.read_text(encoding="utf-8", errors="ignore")
    for needle in ("BANC direct", "strict bilateral",
                   "bilateral-cell synapses (FAFB+MCNS mean)",
                   "Transmitter"):
        if needle not in text:
            raise RuntimeError(f"bilateral heatmap page lacks {needle!r}")
    log(f"[205]   {page.name}  "
        f"(total {float(mat.values.sum()):,.1f} bilateral-cell synapses over "
        f"{int((mat.values > 0).sum())} filled cells; whole-type page total "
        f"{float(edges.weight.sum()):,.1f})")
    return page, matrix_csv


#: the two clock sides the concept page draws
SIDE_COLOR = {"L": "#1F4E79", "R": "#C0392B"}


def lr_sides(top, hub_keys):
    """Per upstream type and clock side: the bilateral cells' mass there.

    `01_bilateral_neurons_<ds>` carries one row per strict bilateral cell per
    clock type with that cell's left and right target counts and synapses, so
    a type's side totals are exact sums — synapses are additive, one target
    is never counted twice. Every selected type must reach both sides; that
    is what the concept page asserts.
    """
    keys = set(top.pre_key) | set(hub_keys)
    #: the folder's edge set is the 68 FM-shared edges, so a gated pair that
    #: only one volume has must not enter the side totals
    fm = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                     dtype={"pre_key": str, "clock_type": str})
    fm_keys = set(zip(fm.clock_type, fm.pre_key))
    rows = []
    for lab in ("FAFB", "MCNS"):
        d = pd.read_csv(ROOT / "tables"
                        / f"01_bilateral_neurons_"
                          f"{m202.m193.META[lab]['safe']}.csv",
                        dtype={"pre_key": str, "bodyId_pre": str})
        g = d[d.pre_key.isin(keys) & d.pass_1pct.eq(True)
              & [ (ct, k) in fm_keys for ct, k in
                  zip(d.clock_type, d.pre_key)]].copy()
        for k, x in g.groupby("pre_key"):
            rows.append({
                "dataset": lab, "pre_key": k,
                "cells": int(x.bodyId_pre.nunique()),
                "syn_L": float(x.syn_L.sum()), "syn_R": float(x.syn_R.sum()),
                "clocks_L": int(x.loc[x.syn_L > 0, "clock_type"].nunique()),
                "clocks_R": int(x.loc[x.syn_R > 0, "clock_type"].nunique()),
            })
    d = pd.DataFrame(rows)
    wide = d.set_index(["pre_key", "dataset"])
    out = []
    for k in sorted(set(d.pre_key)):
        for side in ("L", "R"):
            f = float(wide.loc[(k, "FAFB"), f"syn_{side}"])
            m = float(wide.loc[(k, "MCNS"), f"syn_{side}"])
            out.append({
                "pre_key": k, "side": side,
                "synapses_FAFB": f, "synapses_MCNS": m,
                "synapses_fm_mean": (f + m) / 2.0,
                "cells_FAFB": int(wide.loc[(k, "FAFB"), "cells"]),
                "cells_MCNS": int(wide.loc[(k, "MCNS"), "cells"]),
                "clock_types_L": int(wide.loc[(k, "FAFB"), "clocks_L"])
                + int(wide.loc[(k, "MCNS"), "clocks_L"]),
                "clock_types_R": int(wide.loc[(k, "FAFB"), "clocks_R"])
                + int(wide.loc[(k, "MCNS"), "clocks_R"]),
            })
    out = pd.DataFrame(out)
    out["clock_types"] = [max(a, b) for a, b in
                          zip(out.clock_types_L, out.clock_types_R)]
    if set(out.pre_key) != keys:
        m202.m193.cs.fail("the side table is not the 14 selected types")
    if (out.synapses_fm_mean <= 0).any():
        m202.m193.cs.fail("a selected type has no bilateral mass on a side")
    #: each type's two sides must add up to `41`'s bilateral edge sum
    sc = pd.read_csv(ROOT / "top10" / "tables"
                     / "41_fmshared_edge_cell_scopes.csv",
                     dtype={"pre_key": str})
    ref = sc.groupby("pre_key").syn_bilateral_cells_fm_mean.sum()
    tot = out.groupby("pre_key").synapses_fm_mean.sum()
    drift = (tot - ref).abs()
    if (drift > 1e-6).any():
        m202.m193.cs.fail("the L/R split does not add up to `41`: "
                          + str(drift[drift > 1e-6].to_dict()))
    names = pd.read_csv(ROOT / "top10" / "tables"
                        / "43_top14_coverage_bilateral_cells.csv",
                        dtype={"pre_key": str})
    out = out.merge(names[["pre_key", "pre_display_bilateral_cells"]],
                    on="pre_key", how="left")
    out = out.drop(columns=["clock_types_L", "clock_types_R"])
    return out.sort_values(["pre_key", "side"]).reset_index(drop=True)


def render_sides(sides):
    """The concept page, one node per side of the clock.

    One upstream node on the left stands for the 14 selected types — the
    per-type detail is `18` and the paired network page — and the two clock
    sides sit on the right. Edge width = the summed bilateral mass onto that
    side, so the page says one thing: the bilateral upstream feeds the left
    clock and the right clock, and by how much.
    """
    agg = (sides.groupby("side")
           .agg(syn=("synapses_fm_mean", "sum"),
                clocks=("clock_types", "max"))
           .reset_index())
    total = float(agg.syn.sum())
    edges = pd.DataFrame([{
        "source": "upstream", "target": f"{r.side} clock",
        "weight": float(r.syn),
        "edge_group": f"{r.side} side", "color": SIDE_COLOR[r.side],
        "arrow_color": SIDE_COLOR[r.side],
        "line_style": "solid", "direction": "upstream-to-side",
        "edge_label": f"{r.syn:,.1f} ({r.syn / total:.1%})",
        "clock_types": int(r.clocks),
    } for r in agg.itertuples()])
    nodes = pd.DataFrame([
        {"node": "upstream", "label": "upstream (14 types)",
         "role": "source", "color": m202.PARTNER_GREY},
        {"node": "L clock", "label": "L clock", "role": "target",
         "color": SIDE_COLOR["L"]},
        {"node": "R clock", "label": "R clock", "role": "target",
         "color": SIDE_COLOR["R"]},
    ])
    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(
        path_file=edges, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout="dagre",
        edgeN_limit=500, separate_hemispheres=False,
        hemisphere_desaturate_factor=0.0,
        network_node_universe=nodes.node.tolist(),
        network_node_colors=dict(zip(nodes.node, nodes.color)),
        network_node_labels=dict(zip(nodes.node, nodes.label)),
        edge_weight_label="synapses onto that side (FAFB+MCNS mean)",
        edge_labels={(r.source, r.target): r.edge_label
                     for r in edges.itertuples()},
        edge_group_legend=[{"label": "L side", "color": SIDE_COLOR["L"]},
                           {"label": "R side", "color": SIDE_COLOR["R"]}],
        network_role_legend=False,
        network_edge_legend=["blue = onto left clock neurons",
                             "red = onto right clock neurons"],
        metric_option_label="Synapse strength onto that side "
                            "(FAFB+MCNS mean)",
        metric_note=(
            "Concept: the bilateral upstream feeds the left clock and the "
            "right clock. Edge width = the summed mass of the 14 selected "
            "types' strict bilateral cells onto that side (FAFB+MCNS mean); "
            f"L {float(agg.syn[agg.side == 'L'].iloc[0]):,.1f} vs R "
            f"{float(agg.syn[agg.side == 'R'].iloc[0]):,.1f}. The per-type "
            "split is `18_top10_hub_lr_sides.csv` and the per-clock-type "
            "network is the page beside this one."),
        min_node_size=55, max_node_size=105,
        min_font_size=10, max_font_size=14,
        edge_label_font_size=10, min_edge_width=2.0, max_edge_width=16)
    vp.base_filename = "clock_top10_hub_bilateral_sides"
    vp.dagre_rank_dir = "LR"
    vp.build_network()
    page = Path(vp.create_network())
    if not page.is_file() or page.stat().st_size < 100_000:
        raise RuntimeError("side concept page missing or too small")
    #: vispath hardcodes dagre's nodeSep/rankSep (50/100); three nodes need
    #: room for the long labels, so this one page is re-spaced and gated.
    text = page.read_text(encoding="utf-8", errors="ignore")
    if "nodeSep: 60" not in text:
        text = text.replace("nodeSep: 50,", "nodeSep: 60,")
        text = text.replace("rankSep: 100,", "rankSep: 170,")
        page.write_text(text, encoding="utf-8")
    text = page.read_text(encoding="utf-8", errors="ignore")
    for needle in ("nodeSep: 60", "rankSep: 170"):
        if needle not in text:
            raise RuntimeError(f"side concept page lacks {needle!r}")
    log(f"[205]   {page.name}  (3 nodes, dagre LR, nodeSep 60 / rankSep 170)")
    return page

def readme(edges, nodes, top, top_keys, hub_keys, page, heat, matrix_csv,
           hub_detail, heat_b, matrix_b, side_page):
    hub_only = sorted(hub_keys - top_keys)
    sup = int(edges.banc_direct.sum())
    lines = [
        "# `top10_hub/` — top-10 upstream plus hub upstream network",
        "",
        "Focused FM-shared network: the **top-10 upstream types by",
        "clock-target coverage** (`13`) plus the **top-3 by synapse count** of",
        "each hub — DN1pA, 5th-LNv + LNd_CRY+_ITP+ (ranked together, they",
        "share aMe12) and s-CPDN3d1. Every FM-shared edge of the selected",
        "types is drawn, so a hub addition shows its whole bilateral fan-in,",
        "not only its hub clock; the `*` mark names why it joined. Everything",
        "is a strict bilateral type edge present in both FAFB and MCNS; edge",
        "hue = presynaptic NT consensus, all edges solid (FM-shared only, no",
        "BANC); hover carries per-volume targets, synapses, plain connection",
        "ratio and adjusted ratio. **Default metric = adjusted ratio** (edge",
        "width, filter and opacity; bins 1-5 % / 5-10 % / >10 %); synapse",
        "strength stays in the selector.",
        "",
        "## Scope",
        "",
        f"- **{edges.pre_key.nunique()} upstream types → "
        f"{edges.clock_type.nunique()} clock types; {len(edges)} edges / "
        f"{len(nodes)} nodes** (the {int(nodes.orphan.sum())} clock types with "
        "no bilateral upstream are drawn as orphan nodes).",
        f"- **BANC direct support {sup}/{len(edges)}.** Edge hue =",
        "  presynaptic NT consensus; solid = BANC direct, dashed = FAFB+MCNS",
        "  only; width/alpha = F/M mean synapse strength.",
        f"- Top-10 set: {', '.join(sorted(top_keys))}.",
        f"- Hub additions (top-{HUB_TOP} by synapses, outside the top-10): "
        f"{', '.join(hub_only)}.",
        f"- Clock types receiving no bilateral upstream from this subset, "
        f"drawn as orphan (edge-less) nodes: "
        f"{', '.join(sorted(set(m202.m193.cs.CLOCK_TYPES) - set(edges.clock_type)))}.",
        "",
        f"## Each hub's top-{HUB_TOP} by synapses",
        "",
        "Ranked on the FM-shared edges into that hub (a type's edges within",
        "the group summed), synapses then clock types then the type key. The",
        "hub rule replaced `205`'s earlier one on 2026-11-05, which had added",
        "**every** type with an edge into the then-two hubs — that version put",
        "DNpe035 in and left s-CPDN3d1 out entirely.",
        "",
        "| hub | FM-shared upstream types | # | type | syn into the hub | hub clocks hit |",
        "| --- | ---: | ---: | --- | ---: | ---: |",
    ]
    n_in_hub = {name: int(edges[edges.clock_type.isin(cts)].pre_key.nunique())
                for name, cts in HUB_GROUPS.items()}
    for name, rows in hub_detail.items():
        for i, (k, syn, nct) in enumerate(rows, start=1):
            lines.append(f"| {name} | {n_in_hub[name]} | {i} | {k} | "
                         f"{syn:,.1f} | {nct} |")
    lines += [
        "",
        "5th-LNv + LNd_CRY+_ITP+ has only two FM-shared upstream types, so",
        "its top-3 is the whole list.",
        "",
        "## Top-10 type coverage",
        "",
        "| # | upstream type | clock types | targets | BANC edges |",
        "| ---: | --- | ---: | ---: | ---: |",
    ]
    for r in top.itertuples():
        lines.append(
            f"| {r.rank} | {r.pre_display} | {int(r.n_clock_types)} | "
            f"{r.targets:.1f} | {int(r.banc_direct_edges)}/{int(r.n_edges)} |")
    lines += [
        "",
        "## Heatmap",
        "",
        "The same scope as a **14 × 27** matrix: rows are the top-10 plus the",
        "hub additions, columns follow the canonical clock order. Each",
        "transmitter gets its own **multi-colormap** (the",
        "`data/clock-network-32types` heatmap pattern: the saved ACh and",
        "Glut ramps, otherwise white → `docs/color_guide.md` NT hue); shade",
        "= FAFB+MCNS mean synapse count on a shared 0–800 domain. White =",
        "no FM-shared edge; a **dark outline** marks BANC direct support.",
        "Rows marked `*` are the hub additions (top-3 by synapses, outside",
        "the global top-10). Zero cells are omitted",
        "from Show Values.",
        "",
        "### The same matrix on one cell scope",
        "",
        f"`figures/{heat_b.name}` is the heatmap",
        "`231`'s summary folder carries: identical 14 × 27 layout,",
        "transmitter hue and BANC",
        "outline, but each cell's synapses come from `204`'s `41`",
        "**bilateral-cell** columns, so only the cells that reach that clock",
        "type on both sides count. Rows carry the scope names from `43`",
        "(`AN05B101(AN_multi_92)`, not the two-native whole-type name). The",
        "metric name reads `bilateral-cell synapses (FAFB+MCNS mean)`; the",
        "page above stays the whole-type published form. Gates: the two",
        "matrices have the same filled cells, no bilateral cell exceeds its",
        "whole-type edge, and the row set is the shipped 14 types.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        f"| `figures/{page.name}` | vispath network page, node labels = ids so an exported position file re-applies |",
        f"| `figures/{heat.name}` | vispath heatmap page |",
        f"| `figures/{heat_b.name}` | vispath heatmap page, strict bilateral cells only |",
        "| `tables/14_top10_hub_edges.csv` | selected edges with hover fields and BANC support |",
        f"| `tables/{matrix_csv.name}` | matrix values (rows × clock columns) |",
        f"| `tables/{matrix_b.name}` | the same matrix over the bilateral cells only |",
        "| `tables/18_top10_hub_lr_sides.csv` | per upstream type and clock side: bilateral synapses, cells and clock types reached |",
        f"| `figures/{side_page.name}` | the concept page: one upstream node -> left clock side and right clock side |",
        "| `tables/15_top10_hub_nodes.csv` | selected upstream and clock nodes |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/205_clock_top10_hub_network.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.html")) \
        + [p for p in (OUT / "README.md", OUT / "manifest.json")
           if p.is_file()]
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[205] archived {len(moved)} prior deliverables")
    log(f"[205] top-10 + hub network — {datetime.now():%Y-%m-%d %H:%M:%S}")
    edges, nodes, top_keys, hub_keys, hub_detail = build()
    edges = m202.attach_connection_ratios(edges)
    log("[205] hub top-3: " + "; ".join(
        f"{name} = " + ", ".join(f"{k} ({syn:,.1f})" for k, syn, _ in rows)
        for name, rows in hub_detail.items()))
    top = pd.read_csv(ROOT / "top10" / "tables" /
                      "13_top10_type_coverage.csv", dtype={"pre_key": str})
    edges.to_csv(TABLES / "14_top10_hub_edges.csv", index=False)
    nodes.to_csv(TABLES / "15_top10_hub_nodes.csv", index=False)
    m202.FIGURES = FIGURES
    #: default vispath labels — the node ids — so the page's saved/loaded
    #: positions key on the same names it draws (custom display labels break
    #: the position toggle). The display names stay in `14`/`15`.
    page = m202.render(
        edges, nodes.assign(label=nodes.node), "clock_top10_hub_FMshared",
        note_extra=" Top-10 global types plus each hub's top-3 upstream "
                   "by synapses. Labels are the node ids, so an exported "
                   "position file applies on re-import. Isolated clock nodes "
                   "receive no bilateral upstream from the 14 types: "
                   + ", ".join(sorted(nodes.loc[nodes.orphan, "node"])) + ".",
        layout="fcose", fm_only=True)
    #: labels centred on the node with no white halo box / outline (the user's
    #: ask); the template leaves text-outline and text-background at their
    #: defaults, so the three zeroes are injected once and gated
    text = Path(page).read_text(encoding="utf-8", errors="ignore")
    needle = "'text-halign': 'center',"
    if "'text-outline-width': '0px'" not in text:
        text = text.replace(
            needle,
            needle + "\n                        'text-outline-width': '0px',"
                     "\n                        'text-background-opacity': 0,"
                     "\n                        'text-margin-y': '0px',", 1)
        Path(page).write_text(text, encoding="utf-8")
    text = Path(page).read_text(encoding="utf-8", errors="ignore")
    for probe in ("'text-outline-width': '0px'",
                  "'text-background-opacity': 0",
                  "'text-margin-y': '0px'"):
        if probe not in text:
            raise RuntimeError(f"network page lacks {probe!r}")
    heat, matrix_csv = heatmap(edges, top, sorted(hub_keys - top_keys))
    heat_b, matrix_b = heatmap_bilateral(edges, top,
                                         sorted(hub_keys - top_keys))
    sides = lr_sides(top, hub_keys)
    sides.to_csv(TABLES / "18_top10_hub_lr_sides.csv", index=False)
    side_page = render_sides(sides)
    mat_b = pd.read_csv(matrix_b, index_col=0)
    (OUT / "README.md").write_text(
        readme(edges, nodes, top, top_keys, hub_keys, page, heat, matrix_csv,
               hub_detail, heat_b, matrix_b, side_page), encoding="utf-8")
    manifest = {
        "script": "analysis/205_clock_top10_hub_network.py",
        "operation": "205 — top-10 FM-shared upstream plus hub upstream "
                     "network",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "top-10 FM-shared types by clock coverage, plus each hub's "
                "top-3 upstream types by FM-mean synapses (DN1pA; 5th-LNv + "
                "LNd_CRY+_ITP+ ranked together; s-CPDN3d1); every FM-shared "
                "edge of the selected types is drawn; BANC direct support "
                "annotation",
        "counts": {"edges": len(edges), "nodes": len(nodes),
                   "upstream_types": int(edges.pre_key.nunique()),
                   "clock_types": int(edges.clock_type.nunique()),
                   "orphan_clock_types": int(nodes.orphan.sum()),
                   "banc_direct": int(edges.banc_direct.sum())},
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  (TABLES / "14_top10_hub_edges.csv",
                   TABLES / "15_top10_hub_nodes.csv", page, heat,
                   matrix_csv, heat_b, matrix_b, side_page,
                   TABLES / "18_top10_hub_lr_sides.csv", OUT / "README.md")],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-top10-hub-network")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 205 — top-10 + hub upstream network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** A focused FM-shared network: what do the top-10",
        "upstream types by clock-target coverage plus the upstream sets of",
        "5th-LNv+LNd_CRY+_ITP+ and DN1pA look like together?",
        "",
        f"**Result.** {edges.pre_key.nunique()} upstream types → "
        f"{edges.clock_type.nunique()} clock types; {len(edges)} edges / "
        f"{len(nodes)} nodes; BANC direct {int(edges.banc_direct.sum())}/"
        f"{len(edges)}. Hub additions outside the top-10: "
        f"{', '.join(sorted(hub_keys - top_keys))}.",
        "",
        "**Left/right concept page.** `18_top10_hub_lr_sides.csv` +",
        "`clock_top10_hub_bilateral_sides_network.html` state the concept in",
        "its simplest form — **one upstream node** (the 14 selected types)",
        "feeding the **left clock** and the **right clock** — over their",
        "strict bilateral cells and the 68 FM-shared edges only, so the two",
        "edges add up to `41`'s bilateral mass. L total",
        f"{float(sides[sides.side == 'L'].synapses_fm_mean.sum()):,.1f} vs R "
        f"{float(sides[sides.side == 'R'].synapses_fm_mean.sum()):,.1f} "
        "FM-mean synapses; the per-type L/R totals correlate at",
        f"{float(sides.pivot(index='pre_key', columns='side', values='synapses_fm_mean').corr().iloc[0, 1]):.2f} ",
        "— bilateral input is close to balanced type by type, and the",
        "per-type split stays in `18`. Blue edge = left, red = right; the",
        "first draft drew the 14 types individually, which does not fit one",
        "page, so the page was collapsed to the single upstream node. dagre",
        "spacing is re-set after render (nodeSep 60 / rankSep 170) because",
        "vispath hardcodes 50/100, and gated.",
        "",
        "**Node labels are ids (the user's ask).** The network page draws",
        "`pre_key` / clock-type ids instead of the display names, because the",
        "page's saved/loaded positions key on what it draws — with custom",
        "labels a position file does not re-apply. The display names stay in",
        "`14`/`15` and the heatmap row labels.",
        "",
        "**Heatmaps.** `16_top10_hub_matrix.csv` +",
        "`clock_top10_hub_FMshared_heatmap.html` stay the published",
        "whole-type edge; `17_top10_hub_matrix_bilateral_cells.csv` +",
        "`clock_top10_hub_bilateral_cells_heatmap.html` are the same "
        f"{mat_b.shape[0]} × {mat_b.shape[1]}",
        "matrix over the strict bilateral cells only — "
        f"{int((mat_b.values > 0).sum())} filled cells, "
        f"{mat_b.values.sum():,.1f} FM-mean synapses against the whole-type "
        f"page's {edges.weight.sum():,.1f} —",
        "which is the scope `231`'s summary folder reports.",
        "",
        "**Method.** The node SET is the top-10 types of `13` plus each hub's",
        f"top-{HUB_TOP} upstream types by FM-mean synapses into it — DN1pA,",
        "5th-LNv + LNd_CRY+_ITP+ (ranked together) and s-CPDN3d1; the edge",
        "set is every FM-shared edge of those types, no hub clipping. This",
        "replaced the earlier every-type-with-a-hub-edge rule on 2026-11-05,",
        "which swapped DNpe035 out for SMP538 on the same 41-node set, so the",
        "saved arrangement still fits. Edges are strict bilateral edges",
        "present in both FAFB and MCNS.",
        "Edge hue = presynaptic NT consensus from `docs/color_guide.md`; all",
        "edges solid (FM-shared only, no BANC); hover carries per-volume",
        "targets, synapses, plain connection ratio and adjusted ratio. The",
        "default metric is the adjusted ratio (width, filter and opacity;",
        "bins 1-5 % / 5-10 % / >10 %); synapse strength stays in the selector.",
        "Heatmap uses the",
        "clock-network-32types multi-colormap pattern: one NT ramp per",
        "transmitter (saved ACh/Glut ramps, otherwise white→NT hue), shade =",
        "synapses on a shared 0–800 domain; dark outline = BANC direct.",
        "",
        f"**Pages.** `{page.relative_to(be.PROJECT)}`; heatmap",
        f"`{heat.relative_to(be.PROJECT)}`.",
        "",
        "**Toolkit fix (DROCAT `b1174c7c`, 2026-11-08).** The embedded",
        "Cytoscape projected an anchored edge's arrow from the node centers",
        "while the line ran between manual rim endpoints, rotating the",
        "arrowhead against its own line (up to 9.9°); the vendored bundle is",
        "now patched at export to project from the manual endpoint (0° over",
        "all 68 edges). The geometry panel's X/Y fields are display seeds,",
        "not live move commands, so a size edit no longer snaps a node back",
        "after a drag/nudge/align. A later layout restore also keeps the",
        "current **adj-ratio alpha**: the saved layout's synapse-count",
        "`baseOpacity` is overridden by the page's `edge_alpha` after the",
        "saved edge styles are applied (DROCAT `f5afdd4e`), so opacity and",
        "the strength legend cannot disagree.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/205_clock_top10_hub_network.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[205] page: {page}")
    log(f"[205] record: {record}")
    log("[205] DONE")


if __name__ == "__main__":
    main()
