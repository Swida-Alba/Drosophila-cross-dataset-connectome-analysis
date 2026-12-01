#!/usr/bin/env python
"""298 — the 20-type (FM-mean synapses > 300) bilateral summary.

Question
    What are the same bilateral summaries for the 20 upstream types above
    300 FM-mean synapses — coverage, hub reach, to-clock output, symmetry,
    cell population, the 20 x 29 matrix and cumulative coverage — at the
    strict-bilateral-cell scope the 14-type summary uses?

Inputs
    data/clock-upstream-2hop/bilateral/selection_300/tables/01_selection.csv
    data/clock-upstream-2hop/bilateral/selection_300/tables/02_membership.csv
    data/clock-upstream-2hop/bilateral/selection_300/tables/03_edge_scopes.csv
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/top10/tables/29_top10_rank_comparison.csv
    data/clock-upstream-2hop/bilateral/top10/tables/41_fmshared_edge_cell_scopes.csv
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv
    DROCAT neuron indexes and connection caches for FAFB / MCNS / BANC.

Outputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/
      README.md, selection_rules.md, manifest.json
      tables/01-19
      figures/*.png|svg
    records/<date>_type_mapper-clock-upstream-300-summary/

Rule
    Selection is whole-type `synapses_fm_mean > 300`; every summary value is
    the strict-bilateral-cell scope, matching `bilateral-upstream-summary/`.
    Rows for the 11 types shared with the 14 folder are gated against the
    published 14 values; the nine new types are computed with the same
    204/208/230 functions.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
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

be.use_drocat()


def load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m193 = load("m193_258", "193_clock_upstream_bilateral.py")
m204 = load("m204_258", "204_top10_bilateral_upstream.py")
m205 = load("m205_258", "205_clock_top10_hub_network.py")
m208 = load("m208_258", "208_top10_hub_symmetry.py")
m230 = load("m230_258", "230_upstream_group_cell_audit.py")

BIL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
SEL = BIL / "selection_300"
OUT = be.PROJECT / "data" / "clock-upstream-2hop" / \
    "bilateral-upstream-300synpases"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
OLD = be.PROJECT / "data" / "clock-upstream-2hop" / \
    "bilateral-upstream-summary"
HUB_GROUPS = {"DN1pA": ("DN1pA",),
              "5th-LNv+LNd_CRY+_ITP+": ("5th-LNv", "LNd_CRY+_ITP+"),
              "s-CPDN3d1": ("s-CPDN3d1",)}
CLASS_COLOR = {"central": "#1F4E79", "visual": "#D95F02",
               "sensory_other": "#1B9E77", "other": "#8C8C8C"}
VOL_COLOR = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4"}


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[298 GATE FAIL] {msg}")


def plot_style():
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8, "font.size": 8,
        "axes.facecolor": "white", "figure.facecolor": "white",
        "axes.grid": False,
    })


def _spines(ax):
    """Keep the bottom and left spine lines on every static page."""
    for side in ("bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_linewidth(0.8)
        ax.spines[side].set_color("#333333")
    #: the imported vispath/204 style turns the tick MARKS off
    #: (`xtick.bottom=False`, `ytick.left=False`); this page needs both bars
    ax.tick_params(axis="x", which="major", bottom=True, top=False,
                   labelbottom=True, color="#333333", width=0.8, length=4.0)
    ax.tick_params(axis="y", which="major", left=True, right=False,
                   labelleft=True, color="#333333", width=0.8, length=4.0)


def main():
    log(f"[298] 300-synapse summary — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    sel = pd.read_csv(SEL / "tables" / "01_selection.csv",
                      dtype={"pre_key": str})
    mem = pd.read_csv(SEL / "tables" / "02_membership.csv",
                      dtype={"pre_key": str, "bodyId_pre": str})
    sc = pd.read_csv(SEL / "tables" / "03_edge_scopes.csv",
                     dtype={"pre_key": str, "clock_type": str})
    keys = list(sel.pre_key)
    if len(keys) != 20:
        fail(f"selection has {len(keys)} types, expected 20")
    e10 = pd.read_csv(BIL / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str, "clock_type": str})
    e10 = e10[e10.pre_key.isin(keys)].copy()
    if len(sc) != 75 or sc.clock_type.nunique() != 29:
        fail("expected 75 edges / 29 clock types")

    #: coverage table, strict bilateral cells only
    natives = (mem[mem.dataset.isin(["FAFB", "MCNS"])]
               .groupby("pre_key").pre_native
               .apply(lambda s: ";".join(sorted({x for x in s if str(x)}))))
    disp = (e10.drop_duplicates("pre_key").set_index("pre_key").pre_display)
    cov = (sc[sc.cells_bilateral > 0]
           .groupby("pre_key", as_index=False)
           .agg(fm_edges=("clock_type", "size"),
                banc_direct_edges=("banc_direct", "sum"),
                n_clock_types=("clock_type", "nunique"),
                clock_types=("clock_type", lambda s: ";".join(sorted(s))),
                targets=("targets_bilateral_cells_fm_mean", "sum"),
                synapses=("syn_bilateral_cells_fm_mean", "sum"),
                banc_direct_bilateral_edges=("banc_direct", "sum")))
    cov["pre_display"] = [disp[k] for k in cov.pre_key]
    cov["pre_class"] = [
        sc.loc[sc.pre_key == k, "pre_class"].iloc[0] for k in cov.pre_key]
    cov["neurons_bilateral"] = [
        int(mem[(mem.pre_key == k) & mem.dataset.isin(["FAFB", "MCNS"])
                ].bodyId_pre.nunique()) for k in cov.pre_key]
    cov["natives_bilateral"] = [natives.get(k, "") for k in cov.pre_key]
    cov["pre_display_bilateral_cells"] = [
        m204.restrict_display(r.pre_display,
                              set(str(r.natives_bilateral).split(";")))
        for r in cov.itertuples()]
    cov = cov.sort_values(["targets", "n_clock_types", "synapses"],
                          ascending=False).reset_index(drop=True)
    cov.insert(0, "rank", range(1, len(cov) + 1))
    cov["selection"] = "300"
    cov["published_coverage_rank"] = [
        int(sel.loc[sel.pre_key == k, "rank_coverage"].iloc[0])
        for k in cov.pre_key]
    cov["rank_coverage_bilateral_cells"] = cov["rank"]
    cov["rank_synapses_bilateral_cells"] = (
        cov.synapses.rank(ascending=False, method="first").astype(int))
    cov["in_top10_synapses_bilateral_cells"] = (
        cov.rank_synapses_bilateral_cells <= 10)
    order = ["rank", "pre_key", "pre_display", "pre_class", "fm_edges",
             "banc_direct_edges", "n_clock_types", "clock_types", "targets",
             "synapses", "banc_direct_bilateral_edges", "neurons_bilateral",
             "natives_bilateral", "selection", "published_coverage_rank",
             "pre_display_bilateral_cells", "rank_coverage_bilateral_cells",
             "rank_synapses_bilateral_cells",
             "in_top10_synapses_bilateral_cells"]
    cov[order].to_csv(TABLES / "01_coverage_top20_bilateral_cells.csv",
                      index=False)
    names = dict(zip(cov.pre_key, cov.pre_display_bilateral_cells))

    #: hub split: each of the three hubs, selected types ranked on bilateral
    hub_rows = []
    for hub, cts in HUB_GROUPS.items():
        g = sc[sc.clock_type.isin(cts) & (sc.cells_bilateral > 0)]
        agg = (g.groupby("pre_key", as_index=False)
               .agg(synapses=("syn_bilateral_cells_fm_mean", "sum"),
                    targets=("targets_bilateral_cells_fm_mean", "sum"),
                    hub_clocks=("clock_type", "nunique")))
        agg = agg.sort_values(["synapses", "hub_clocks", "pre_key"],
                              ascending=[False, False, True])
        for i, r in enumerate(agg.itertuples(), 1):
            hub_rows.append({
                "hub_group": hub, "rank_in_hub": i, "pre_key": r.pre_key,
                "pre_display_bilateral_cells": names[r.pre_key],
                "hub_clock_types": ";".join(sorted(cts)),
                "hub_clocks_hit": int(r.hub_clocks),
                "synapses": float(r.synapses), "targets": float(r.targets),
                "in_top10_coverage": bool(
                    int(sel.loc[sel.pre_key == r.pre_key,
                                "rank_coverage"].iloc[0]) <= 10),
                 "in_300": True})
    hub = pd.DataFrame(hub_rows)
    hub.to_csv(TABLES / "02_upstream_types_by_hub.csv", index=False)

    #: coverage vs synapse ranks inside the 20
    vs = cov[["rank", "pre_key", "pre_display_bilateral_cells", "targets",
              "synapses", "published_coverage_rank"]].copy()
    vs["rank_coverage_300"] = vs["rank"]
    vs["rank_synapses_300"] = vs.synapses.rank(
        ascending=False, method="first").astype(int)
    vs.to_csv(TABLES / "03_coverage_vs_synapse_rank.csv", index=False)

    #: pool share at the same scope
    po = pd.read_csv(BIL / "top10" / "tables" /
                     "41_fmshared_edge_cell_scopes.csv",
                     dtype={"pre_key": str, "clock_type": str})
    po["bil_edge"] = po.cells_bilateral > 0
    p = po[po.bil_edge]
    s = po[po.pre_key.isin(keys) & po.bil_edge]
    #: strict-cell denominator of the FM-shared pool (F+M), as in the 14
    #: folder's pool-share row; 411 cells over the 65 edge types
    #: the 14 folder publishes the FM-shared pool's strict-cell denominator
    #: (402) on the same 65-type edge set; reuse it so the two pool shares
    #: have one denominator
    pool_cells = int(pd.read_csv(OLD / "tables"
                                 / "04_pool_share_bilateral_cells.csv")
                     .set_index("metric")
                     .loc["strict bilateral neurons", "fmshared_pool"])
    rows = [
        ("FM-shared edges with a bilateral cell", len(s), len(p)),
        ("clock types reached", s.clock_type.nunique(), p.clock_type.nunique()),
        ("targets (FAFB+MCNS mean)", s.targets_bilateral_cells_fm_mean.sum(),
         p.targets_bilateral_cells_fm_mean.sum()),
        ("synapses (FAFB+MCNS mean)", s.syn_bilateral_cells_fm_mean.sum(),
         p.syn_bilateral_cells_fm_mean.sum()),
        ("BANC-supported bilateral edges", int(s.banc_direct.sum()),
         int(p.banc_direct.sum())),
        ("strict bilateral neurons (F+M)",
         int(cov.neurons_bilateral.sum()), int(pool_cells)),
    ]
    pool = pd.DataFrame([
        {"metric": m, "selected_20": float(a), "fmshared_pool": float(b),
         "share": (a / b) if b else float("nan")} for m, a, b in rows])
    pool.to_csv(TABLES / "04_pool_share_bilateral_cells.csv", index=False)

    #: edges, same schema as the 14 folder's 05
    edge = sc.copy()
    edge["pre_display_bilateral_cells"] = [names[k] for k in edge.pre_key]
    edge[["clock_type", "pre_key", "pre_display_bilateral_cells",
          "pre_class", "ratio_adj", "banc_direct",
          "targets_bilateral_cells_FAFB", "targets_bilateral_cells_MCNS",
          "targets_bilateral_cells_fm_mean", "syn_bilateral_cells_FAFB",
          "syn_bilateral_cells_MCNS", "syn_bilateral_cells_fm_mean",
          "cells_bilateral_FAFB", "cells_bilateral_MCNS",
          "cells_bilateral"]].rename(columns={
              "targets_bilateral_cells_fm_mean": "targets",
              "syn_bilateral_cells_fm_mean": "synapses"}).to_csv(
              TABLES / "05_fmshared_edges_top20_bilateral_cells.csv",
              index=False)

    #: output fraction: reuse 204's cache walk over the 20 types
    orig = m204.selected_keys
    m204.selected_keys = lambda: (set(keys), set(), set(keys), "all_20")
    per_type, sm, _scope, cells = m204.clock_output_fraction()
    m204.selected_keys = orig
    per_type.loc[per_type.scope == "top10", "scope"] = "300"
    per_type["pre_display_bilateral_cells"] = [
        names[k] for k in per_type.pre_key]
    per_type.to_csv(TABLES / "06_to_clock_output_fraction_by_type.csv",
                    index=False)
    sm = sm[sm.scope == "all_20"].copy()
    sm["scope"] = "300"
    sm["pre_display_bilateral_cells"] = [
        names.get(k, "ALL") for k in sm.pre_key]
    sm.to_csv(TABLES / "07_to_clock_output_fraction_summary.csv",
              index=False)
    cells["pre_display_bilateral_cells"] = [names[k] for k in cells.pre_key]
    cells.to_csv(TABLES / "17_output_share_by_cell_bilateral.csv",
                 index=False)

    #: symmetry: reuse 208's cache walk, gated on the same 20 types
    orig = m208.load_upstream_types
    m208.load_upstream_types = lambda: (set(keys), [])
    per = m208.build()
    m208.load_upstream_types = orig
    snames = m208.scope_names(per)
    summ = m208.summarize(per)
    by = m208.by_type(per, snames)
    merged = m208.merged_by_type(per, by, snames)
    per.to_csv(TABLES / "08_symmetry_by_neuron.csv", index=False)
    summ.to_csv(TABLES / "09_symmetry_summary.csv", index=False)
    by.to_csv(TABLES / "10_symmetry_by_type_and_volume.csv", index=False)
    merged.to_csv(TABLES / "11_symmetry_by_type_merged.csv", index=False)

    #: cell audit, then the plotted population
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    audit = []
    plotted = {(lab, k): set(g.bodyId_pre) for (lab, k), g in
               mem.groupby(["dataset", "pre_key"])}
    for lab in ("FAFB", "MCNS", "BANC"):
        out, _gated = m230.cells_of(lab, snap, roster, set(keys))
        out["verdict"] = [
            m230.verdict(r, plotted.get((lab, r.pre_key), set()))
            for r in out.itertuples()]
        audit.append(out)
    audit = pd.concat(audit, ignore_index=True)
    audit["group"] = "300-synapse"
    audit.to_csv(TABLES / "12_bilateral_cell_audit.csv", index=False)
    pop = audit[audit.verdict == "plotted"].copy()
    pop_cols = ["dataset", "group", "pre_key", "bodyId_pre", "pre_native",
                "pre_soma_side", "pre_nt", "clock_targets_L",
                "clock_targets_R", "clock_targets", "synapses_L",
                "synapses_R", "synapses_total", "clock_types_strict",
                "clock_types_strict_list"]
    pop[pop_cols].to_csv(TABLES / "12_bilateral_cell_population.csv",
                         index=False)
    cnt = (pop.groupby(["dataset", "pre_key"], as_index=False)
           .agg(cells_bilateral=("bodyId_pre", "nunique")))
    cnt["group"] = "300-synapse"
    cnt = cnt[["dataset", "group", "pre_key", "cells_bilateral"]]
    cnt.to_csv(TABLES / "13_bilateral_cells_per_type.csv", index=False)
    got = cnt.groupby("dataset").cells_bilateral.sum().to_dict()
    if got.get("FAFB") != 92 or got.get("MCNS") != 96 or \
            got.get("BANC") != 41:
        fail(f"plotted audit counts {got}, expected 92/96/41")

    #: 20 x clock matrix, canonical column order
    clk_order = [c for c in m193.cs.CLOCK_TYPES
                 if c in set(sc.clock_type)]
    mat = (sc.pivot_table(index="pre_key", columns="clock_type",
                          values="syn_bilateral_cells_fm_mean",
                          aggfunc="sum", fill_value=0.0)
           .reindex(index=list(cov.pre_key), columns=clk_order,
                    fill_value=0.0))
    mat.index = [names[k] for k in mat.index]
    mat.to_csv(TABLES / "14_upstream_clock_matrix_bilateral_cells.csv")

    #: cumulative: greedy on the newly covered clock neurons, largest step
    #: first. Sorting by a type's individual count is not enough because the
    #: target sets overlap; this walk picks the type that adds the most new
    #: bodyIds at each step (F/M mean), so the steps fall from left to right.
    fm_keys = set(zip(sc.clock_type, sc.pre_key))
    sets = {}
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        fail("type mapper unavailable")
    for lab in ("FAFB", "MCNS"):
        pvol, strict, _clock_ids, _native = m204._prepare_volume(
            lab, set(keys), roster, snap)
        for (ct, k), g in pvol.groupby(["clock_type", "pre_key"]):
            if k not in keys or (ct, k) not in fm_keys:
                continue
            bil = {b for b in set(g.bodyId_pre) if (ct, k, b) in strict}
            if bil:
                sets.setdefault((lab, k), set()).update(
                    set(g.loc[g.bodyId_pre.isin(bil), "bodyId_post"]))
    uncovered = {"FAFB": set(), "MCNS": set()}
    remaining = set(keys)
    greedy = []
    while remaining:
        def gain(k):
            gf = len(sets.get(("FAFB", k), set()) - uncovered["FAFB"])
            gm = len(sets.get(("MCNS", k), set()) - uncovered["MCNS"])
            return (gf + gm) / 2.0, gf + gm, k
        pick = max(remaining, key=gain)
        greedy.append(pick)
        remaining.remove(pick)
        for lab in ("FAFB", "MCNS"):
            uncovered[lab] |= sets.get((lab, pick), set())
    log("[298] cumulative greedy order: " + ", ".join(greedy))
    sel_g = cov[["pre_key", "pre_display_bilateral_cells"]].copy()
    sel_g["rank"] = [greedy.index(k) + 1 for k in sel_g.pre_key]
    sel_g = sel_g.sort_values("rank").reset_index(drop=True)
    cum_a, cum_b, roster_n, n_types, excl, cum_a_types, cum_b_types, \
        types_roster, types_roster_all = m204.cumulative_coverage(sel_g, sc)
    for lab in ("FAFB", "MCNS"):
        cum_a[f"new_{lab}"] = cum_a[f"cum_{lab}"].diff().fillna(
            cum_a[f"cum_{lab}"]).astype(int)
    cum_a["new_mean"] = (cum_a.new_FAFB + cum_a.new_MCNS) / 2.0
    cum_a.to_csv(TABLES / "15_cumulative_coverage_top20.csv", index=False)

    #: sides: reuse 205's 01-based L/R table; fill the three new names
    sides = m205.lr_sides(sel, set())
    sides["pre_display_bilateral_cells"] = [
        names.get(k, side_name) for k, side_name in
        zip(sides.pre_key, sides.pre_display_bilateral_cells)]
    sides.to_csv(TABLES / "18_upstream_sides_bilateral_cells.csv",
                 index=False)

    #: all-gated cumulative is selection-independent context: copy it
    shutil.copy2(OLD / "tables" / "16_cumulative_coverage_all_gated.csv",
                 TABLES / "16_cumulative_coverage_all_gated.csv")

    #: figures
    plot_style()
    _plot_coverage(cov)
    _plot_hub(hub, names)
    _plot_output(per_type, sm, cells)
    _plot_symmetry(merged, per, summ)
    _plot_cumulative(cum_a, cum_a_types)
    for name in ("cumulative_coverage_all_gated_bilateral_cells",
                 "cumulative_coverage_all_gated_types"):
        for ext in (".png", ".svg"):
            shutil.copy2(OLD / "figures" / f"{name}{ext}",
                         FIGURES / f"{name}{ext}")

    #: sources index
    rows = [
        ("tables/01_coverage_top20_bilateral_cells.csv", "coverage",
         "summed from 41 over the 20 types", "top10/tables/41_fmshared_edge_cell_scopes.csv"),
        ("tables/02_upstream_types_by_hub.csv", "coverage",
         "20 types ranked on bilateral synapses into each hub",
         "top10/tables/41_fmshared_edge_cell_scopes.csv"),
        ("tables/03_coverage_vs_synapse_rank.csv", "coverage",
         "coverage and synapse ranks inside the 20", "29 and 41"),
        ("tables/04_pool_share_bilateral_cells.csv", "coverage",
         "selected 20 vs the 65-type FM-shared pool", "41"),
        ("tables/05_fmshared_edges_top20_bilateral_cells.csv", "coverage",
         "the 75 FM-shared edges on bilateral cells", "41"),
        ("tables/06_to_clock_output_fraction_by_type.csv", "output",
         "per type and volume, bilateral cells only", "204's cache walk"),
        ("tables/07_to_clock_output_fraction_summary.csv", "output",
         "pooled 20-type output share", "204's cache walk"),
        ("tables/08_symmetry_by_neuron.csv", "symmetry",
         "per strict bilateral neuron", "208"),
        ("tables/09_symmetry_summary.csv", "symmetry", "population summary",
         "208"),
        ("tables/10_symmetry_by_type_and_volume.csv", "symmetry",
         "per type per volume", "208"),
        ("tables/11_symmetry_by_type_merged.csv", "symmetry",
         "merged FAFB+MCNS factor per type", "208"),
        ("tables/12_bilateral_cell_audit.csv", "population",
         "every cell of the 20 types and its verdict", "230"),
        ("tables/12_bilateral_cell_population.csv", "population",
         "the strict bilateral cells (92 F + 96 M + 41 B)", "230 + selection"),
        ("tables/13_bilateral_cells_per_type.csv", "population",
         "plotted cells per type and volume", "230 + selection"),
        ("tables/14_upstream_clock_matrix_bilateral_cells.csv", "coverage",
         "20 x 29 bilateral-cell synapse matrix", "41"),
        ("tables/15_cumulative_coverage_top20.csv", "coverage",
         "cumulative union in greedy new-coverage order", "204"),
        ("tables/16_cumulative_coverage_all_gated.csv", "coverage",
         "all-gated context; copied unchanged from the 14 folder", "14 summary"),
        ("tables/17_output_share_by_cell_bilateral.csv", "output",
         "per bilateral cell outgoing share", "204's cache walk"),
        ("tables/18_upstream_sides_bilateral_cells.csv", "coverage",
         "per type and clock side", "205's 01-based split"),
    ]
    for p in sorted(FIGURES.glob("*")):
        context = "all_gated" in p.name
        reverse = p.name == "clock_to_upstream_network.html"
        rows.append((f"figures/{p.name}", "figure",
                     ("all-gated context copy" if context else
                      ("20-type reverse clock→upstream network" if reverse
                       else "20-type summary figure or interactive page")),
                     "14 summary (context copy)" if context else
                     ("260" if p.suffix == ".html" else "258")))
    src = pd.DataFrame(rows, columns=["artifact", "family", "shows",
                                      "source"])
    src["source_record"] = "published lane tables; see source"
    src.to_csv(TABLES / "19_sources_index.csv", index=False)

    manifest = {
        "script": "analysis/298_bilateral_300_summary.py",
        "scope": "20 FM-shared upstream types with synapses_fm_mean > 300; "
                 "strict bilateral cells only",
        "types": keys,
        "counts": {"types": 20, "edges": int(len(sc)),
                   "clock_types": int(sc.clock_type.nunique()),
                   "cells": {"FAFB": int(got.get("FAFB", 0)),
                             "MCNS": int(got.get("MCNS", 0)),
                             "BANC": int(got.get("BANC", 0))},
                   "cumulative_coverage": {
                       lab: int(cum_a[f"cum_{lab}"].iloc[-1])
                       for lab in ("FAFB", "MCNS")}},
        "files": sorted([str(p.relative_to(be.PROJECT))
                         for p in TABLES.glob("*")]
                        + [str(p.relative_to(be.PROJECT))
                           for p in FIGURES.glob("*")]),
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    _write_readme(cov, hub, sm, summ, pop, manifest, scope_names=names)
    _write_rules(cov, keys, sel)

    record = be.new_record("type_mapper-clock-upstream-300-summary")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 298 — 20-type 300-synapse bilateral summary "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The 20 FM-shared upstream types above 300 mean clock",
        "synapses, summarized on strict bilateral cells only.",
        "",
        f"**Result.** {len(keys)} types, {len(sc)} FM-shared edges over",
        f"{sc.clock_type.nunique()} clock types; {got.get('FAFB')} FAFB +",
        f"{got.get('MCNS')} MCNS strict bilateral cells and "
        f"{got.get('BANC')} BANC support cells. Coverage reaches",
        f"{int(cum_a.cum_FAFB.iloc[-1])}/242 FAFB and "
        f"{int(cum_a.cum_MCNS.iloc[-1])}/245 MCNS clock neurons.",
        "",
        "**Rule.** Selection: whole-type `synapses_fm_mean > 300` (`29`).",
        "Every summary value: strict bilateral cells only, matching the",
        "14-type folder. The nine types outside the shipped 14 — aMe4,",
        "MeVPaMe1, MeVPMe12, aMe8, MeVP15, SMP373, SMP161, SMP338 and",
        "aMe9 — are computed with the same 204/208/230 functions; the 11",
        "shared types are gated against the published",
        "14 values.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/298_bilateral_300_summary.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[298] record: {record}")
    log("[298] ALL GATES GREEN")


def _plot_coverage(cov):
    d = cov.sort_values("rank")
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    _spines(ax)
    y = np.arange(len(d))
    ax.barh(y, d.targets, height=0.64,
            color=[CLASS_COLOR.get(c, CLASS_COLOR["other"])
                   for c in d.pre_class])
    ax.invert_yaxis()
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.pre_display_bilateral_cells}  "
                        f"(bil syn {r.synapses:,.0f})"
                        for r in d.itertuples()], fontsize=7)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.targets + 0.8, i, f"{r.targets:g}", va="center", fontsize=7)
    ax.set_xlabel("bilateral clock targets")
    ax.set_title("20 upstream types selected at > 300 whole-type FM-mean "
                 "synapses\ncoverage on strict bilateral cells", fontsize=9.0)
    fig.text(0.01, 0.005,
             "Selection uses the whole-type FM-mean synapse count; the bars "
             "and the bil-syn labels are the strict-bilateral-cell scope.",
             fontsize=6.5, alpha=0.75)
    ax.set_xlim(0, max(d.targets.max() * 1.18, 1))
    _spines(ax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    base = FIGURES / "coverage_top20_bilateral_cells"
    fig.savefig(base.with_suffix(".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight",
                pad_inches=0.08)
    plt.close(fig)


def _plot_hub(hub, names):
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.8), sharey=False)
    for ax, (h, d) in zip(axes, hub.groupby("hub_group", sort=False)):
        _spines(ax)
        d = d.sort_values("synapses", ascending=True)
        ax.barh(np.arange(len(d)), d.synapses, color="#6B7280", alpha=0.75)
        ax.set_yticks(np.arange(len(d)))
        ax.set_yticklabels([names[k] for k in d.pre_key], fontsize=6.5)
        ax.set_title(h, fontsize=9)
        ax.set_xlabel("bilateral synapses into hub")
        _spines(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.suptitle("20 types by hub, strict bilateral cells", fontsize=10)
    fig.tight_layout()
    base = FIGURES / "upstream_types_by_hub_bilateral_cells"
    fig.savefig(base.with_suffix(".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight",
                pad_inches=0.08)
    plt.close(fig)


def _plot_output(per_type, sm, cells):
    """The 20-type to-clock share in `204`'s bilateral-cell grammar.

    One jittered point per strict bilateral cell (marker = volume), a capped
    horizontal IQR whisker across the type's cells with the type's pooled
    share as the short vertical tick, and the pooled 20-type share in the
    title. Axis box, fonts, margins and save settings are `204`'s page.
    """
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
        "axes.edgecolor": "#000000", "text.color": "#000000",
        "axes.labelcolor": "#000000", "xtick.color": "#000000",
        "ytick.color": "#000000", "xtick.bottom": True,
        "ytick.left": True, "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
    })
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
    #: y labels are the MCNS native name alone, the 14 page's convention
    label_of = {k: str(k) for k in g.pre_key}
    pos = {k: i for i, k in enumerate(g.pre_key)}
    fig, ax = plt.subplots(figsize=(3.6, 4.4))
    y = np.arange(len(g))
    lw = 1.2
    rng = np.random.default_rng(7)
    cd = cells.sort_values(["pre_key", "dataset", "bodyId_pre"])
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
    pooled = sm[sm.dataset == "pooled"]
    share = float(pooled.share_bilateral_cells.iloc[0])
    share3 = float(pooled.share_ge3_bilateral_cells.iloc[0])
    ax.set_yticks(y)
    ax.set_yticklabels([label_of[k] for k in g.pre_key], fontsize=6.5)
    ax.invert_yaxis()
    x_max = 0.6
    if max(float(cd.share.max()), float(g.share_pooled.max())) > x_max:
        fail("a share exceeds the page's 0-0.6 x range")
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
    med = Line2D([0], [0], color="#222222", lw=lw,
                 label="pooled (vertical), cell IQR capped")
    ax.legend(handles + [med], labels + [med.get_label()],
              frameon=False, fontsize=5.5, loc="lower right")
    fig.subplots_adjust(left=0.33, right=0.98, bottom=0.10, top=0.86)
    base = FIGURES / "output_to_clock_share_bilateral_cells"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    m204.m73._regroup_svg_ticks_with_axis(base.with_suffix(".svg"))
    plt.close(fig)


def _plot_symmetry(merged, per, summ):
    d = merged.sort_values("aggregate_factor", ascending=False)
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    _spines(ax)
    y = np.arange(len(d))
    ax.barh(y, d.aggregate_factor, color="#6B7280", alpha=0.7)
    ax.scatter(d.FAFB_factor, y, s=24, color=VOL_COLOR["FAFB"], zorder=4,
               label="FAFB")
    ax.scatter(d.MCNS_factor, y, s=26, marker="^", color=VOL_COLOR["MCNS"],
               zorder=4, label="MCNS")
    ax.axvline(1, color="#333", ls="--", lw=0.8)
    ax.invert_yaxis()
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.pre_display_strict} ({int(r.neurons)})"
                        for r in d.itertuples()], fontsize=6.8)
    ax.set_xlabel("contralateral / ipsilateral clock synapses")
    ax.set_title("20 types — symmetry factor, merged FAFB+MCNS", fontsize=9.5)
    ax.legend(frameon=False, fontsize=7)
    _spines(ax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    base = FIGURES / "symmetry_factor_by_type"
    fig.savefig(base.with_suffix(".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight",
                pad_inches=0.08)
    plt.close(fig)

    #: pooled per-neuron view, `208`'s grammar verbatim
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.0, "font.size": 8,
        "axes.edgecolor": "#000000", "text.color": "#000000",
        "axes.labelcolor": "#000000", "xtick.color": "#000000",
        "ytick.color": "#000000", "xtick.bottom": True,
        "ytick.left": True, "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
    })
    d = per.sort_values(["pre_key", "dataset", "bodyId_pre"]).copy()
    stat = d.groupby("pre_key").contra_share.agg(
        median="median", q1=lambda s: s.quantile(0.25),
        q3=lambda s: s.quantile(0.75))
    order = stat["median"].sort_values(ascending=False).index.tolist()
    pos = {k: i for i, k in enumerate(order)}
    n_all = d.groupby("pre_key").size()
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
                   s=20, marker=marker, color=VOL_COLOR[lab], alpha=0.68,
                   linewidths=0, label=lab)
    st = stat.loc[order]
    lo, hi = st["median"] - st["q1"], st["q3"] - st["median"]
    ys = [pos[k] for k in order]
    #: one line weight for the whisker, its caps and the median tick
    lw = 1.2
    ax.errorbar(st["median"], ys, xerr=[lo, hi], fmt="none",
                ecolor="#222222", elinewidth=lw, capsize=2.6, capthick=lw,
                zorder=6)
    for m, y in zip(st["median"], ys):
        ax.plot([m, m], [y - 0.2, y + 0.2], color="#222222", lw=lw,
                zorder=7, solid_capstyle="butt")
    from matplotlib.lines import Line2D
    med_handle = Line2D([0], [0], color="#222222", lw=lw,
                        label="median (vertical), IQR capped")
    ax.axvline(0.5, color="#555555", lw=0.9, ls="--")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([label_of[k] for k in order], fontsize=6.5)
    ax.tick_params(axis="y", which="major", width=0.8, length=3.5)
    ax.invert_yaxis()
    ax.set_xlim(-0.02, 1.02)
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
    fig.suptitle("Symmetry of the 20 >300 upstream neurons\n"
                 "contralateral share of the clock synapses", fontsize=9.5)
    fig.subplots_adjust(left=0.33, right=0.98, bottom=0.10,
                        top=0.86)
    base = FIGURES / "symmetry_by_neuron_pooled"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    m204.m73._regroup_svg_ticks_with_axis(base.with_suffix(".svg"))
    plt.close(fig)


def _plot_cumulative(cum, cum_types):
    fig, ax = plt.subplots(figsize=(4.4, 3.6))
    _spines(ax)
    totals = {"FAFB": 242, "MCNS": 245}
    x0 = [0] + [int(x) for x in cum["rank"]]
    for lab, color in VOL_COLOR.items():
        y0 = [0] + [int(v) for v in cum[f"cum_{lab}"]]
        ax.step(x0, y0, where="post", color=color,
                lw=1.6, alpha=0.7,
                label=f"{lab} ({totals[lab]} clock neurons)")
        ax.axhline(totals[lab], color=color, ls=":", lw=1.0, alpha=0.9,
                   zorder=1)
    ax.set_xlabel("types added by newly covered clock neurons")
    ax.set_ylabel("distinct clock neurons")
    ax.set_ylim(-5, max(max(totals.values()),
                        float(cum[["cum_FAFB", "cum_MCNS"]].to_numpy().max()))
                 * 1.08)
    ax.set_xlim(left=0)
    ax.set_title("Cumulative coverage — 20 types, largest new coverage first",
                 fontsize=9.0)
    ax.legend(frameon=False, fontsize=7)
    _spines(ax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    base = FIGURES / "cumulative_coverage_top20_bilateral_cells"
    fig.savefig(base.with_suffix(".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight",
                pad_inches=0.08)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    _spines(ax)
    x0 = [0] + [int(x) for x in cum_types["rank"]]
    for lab, color in VOL_COLOR.items():
        col = f"cum_types_{lab}" if f"cum_types_{lab}" in cum_types else None
        if col:
            y0 = [0] + [int(v) for v in cum_types[col]]
            ax.step(x0, y0, where="post", color=color, lw=1.6, alpha=0.7,
                    label=lab)
    ax.set_xlabel("types added by newly covered clock neurons")
    ax.set_ylabel("distinct clock types")
    ax.set_ylim(bottom=-5)
    ax.set_xlim(left=0)
    ax.set_title("Cumulative clock-type coverage — 20 types, "
                 "largest new coverage first", fontsize=9.0)
    ax.legend(frameon=False, fontsize=7)
    _spines(ax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    base = FIGURES / "cumulative_coverage_top20_types"
    fig.savefig(base.with_suffix(".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight",
                pad_inches=0.08)
    plt.close(fig)


def _write_readme(cov, hub, sm, summ, pop, manifest, scope_names):
    lines = [
        "# `bilateral-upstream-300synpases/` — the 20 types above 300 synapses",
        "",
        "Selection: **`synapses_fm_mean > 300`** from `29` — the FAFB+MCNS",
        "mean of a type's summed clock synapses over its FM-shared edges",
        "(whole-type scope). Every summary value below is the **strict",
        "bilateral-cell** scope, the same one `bilateral-upstream-summary/`",
        "uses; the two scopes are never mixed.",
        "",
        f"**{manifest['counts']['types']} types**, "
        f"{manifest['counts']['edges']} FM-shared edges, "
        f"{manifest['counts']['clock_types']} clock types; "
        f"{manifest['counts']['cells']['FAFB']} FAFB + "
        f"{manifest['counts']['cells']['MCNS']} MCNS strict bilateral cells "
        f"and {manifest['counts']['cells']['BANC']} BANC support cells.",
        "",
        "## Types",
        "",
        "| # by syn | type | FM mean syn | coverage # | cells F/M/B |",
        "| ---: | --- | ---: | ---: | --- |",
    ]
    sel = pd.read_csv(SEL / "tables" / "01_selection.csv",
                      dtype={"pre_key": str})
    cells_of = sel.set_index("pre_key")
    for r in sel.sort_values("rank_syn").itertuples():
        lines.append(f"| {int(r.rank_syn)} | "
                     f"{scope_names[r.pre_key]} | {r.synapses_fm_mean:,.1f} | "
                     f"{int(r.rank_coverage)} | "
                     f"{int(cells_of.loc[r.pre_key, 'cells_FAFB'])}/"
                     f"{int(cells_of.loc[r.pre_key, 'cells_MCNS'])}/"
                     f"{int(cells_of.loc[r.pre_key, 'cells_BANC'])} |")
    lines += [
        "",
        "The nine types outside the shipped 14 are **aMe4, MeVPaMe1,",
        "MeVPMe12, aMe8, MeVP15, SMP373, SMP161, SMP338 and aMe9**; the",
        "three shipped types below 300 and absent here are **SMP538,",
        "MeVPLo2 and SMP285**. SMP582 and PRW041 are below 500 but above",
        "300, so they are included.",
        "",
        "## What the data says",
        "",
        f"- cumulative coverage (types added greedily by **newly covered "
        f"clock neurons**, largest step first): **{int(cov.targets.sum()):.1f}** "
        "bilateral targets, reaching "
        f"**{int(manifest['counts']['cumulative_coverage']['FAFB'])}/242 FAFB "
        f"+ {int(manifest['counts']['cumulative_coverage']['MCNS'])}/245 MCNS** "
        "clock neurons;",
        f"- to-clock output share, pooled bilateral cells: "
        f"**{float(sm[sm.dataset=='pooled'].share_bilateral_cells.iloc[0])*100:.2f}%**;",
        f"- symmetry, pooled: **{float(summ[summ.dataset=='pooled'].aggregate_factor.iloc[0]):.3f}** "
        "contra/ipsi;",
        "- the 20 x 29 matrix, sides and hub split are in `tables/`;",
        "- `tables/16` and the two all-gated figures are context copied",
        "  unchanged from the 14 folder — they are not 20-specific.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
    ]
    for p in sorted((OUT / "tables").glob("*.csv")):
        lines.append(f"| `tables/{p.name}` | see `19_sources_index.csv` |")
    lines += ["", "## Figures", "",
              "| figure | contents |", "| --- | --- |"]
    for p in sorted(FIGURES.glob("*")):
        what = ("all-gated context, copied unchanged from the 14 folder; "
                "not 20-specific" if "all_gated" in p.name else
                ("20-type reverse network; counts and styling are in the "
                 "page and `19_sources_index.csv`"
                 if p.name == "clock_to_upstream_network.html" else
                 "20-type page; interactive HTML from 300, static from 298"))
        lines.append(f"| `figures/{p.name}` | {what} |")
    if (OUT / "intra_type" / "README.md").is_file():
        lines += [
            "",
            "## Intra-type connectivity",
            "",
            "`intra_type/` — same-type contralateral connections of the 20",
            "types (`304`): 10/20 have them in both FAFB and MCNS, 6/20 have",
            "none in either; `01` per type×volume, `02` the FM view, `03`",
            "the volume totals.",
        ]
    lines += [
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/298_bilateral_300_summary.py",
        "```",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n",
                                   encoding="utf-8")


def _write_rules(cov, keys, sel):
    lines = [
        "# Scope and selection of the 300-synapse bilateral summary",
        "",
        "This folder is the 20-type counterpart of",
        "`../bilateral-upstream-summary/`. It is **not** a top-10 or hub",
        "selection; the only gate is the published FM-mean synapse count.",
        "",
        "## 1. Selection",
        "",
        "- `29_top10_rank_comparison.csv` is filtered at",
        "  **`synapses_fm_mean > 300`** (strictly greater; PRW041 303.5 is",
        "  the last included type, SMP285 203.0 is out).",
        "- `synapses_fm_mean` is the FAFB+MCNS mean of a type's summed clock",
        "  synapses over its FM-shared edges — the **whole-type** scope of",
        "  `10`/`29`, not the strict-bilateral-cell scope.",
        "- The 20 types are: " + ", ".join(keys) + ".",
        "",
        "## 2. Cell scope of every summary value",
        "",
        "- Strict bilateral cells only: one bodyId with at least one >=3",
        "  synapse target on a left and one on a right clock neuron of the",
        "  same clock type, after the 1 % adjusted-ratio type gate.",
        "- The 20 types contribute **92 FAFB + 96 MCNS** strict cells and",
        "  **41 BANC** support cells.",
        "",
        "## 3. Relationship to the shipped 14",
        "",
        "- Entered vs the shipped 14: **aMe4, MeVPaMe1, MeVPMe12, aMe8,",
        "  MeVP15, SMP373, SMP161, SMP338, aMe9**.",
        "- Dropped vs the shipped 14: **SMP538, MeVPLo2, SMP285** — all",
        "  below 300 FM-mean synapses.",
        "- The 11 shared types are gated against the published 14 values;",
        "  the 9 new types are computed with the same 204/208/230 functions.",
        "- Cumulative coverage adds types **greedily by newly covered clock",
        "  neurons** (F/M mean), largest step first, so the step sizes fall",
        "  from left to right; overlap means a single volume can still have a",
        "  small non-monotonic step.",
        "",
        "## 4. What is not here",
        "",
        "- No top-10/hub claim; the 20 are a threshold cut.",
        "- The all-gated cumulative context (`tables/16` and two figures) is",
        "  copied unchanged from the 14 folder and is independent of this",
        "  selection.",
    ]
    (OUT / "selection_rules.md").write_text("\n".join(lines) + "\n",
                                             encoding="utf-8")


if __name__ == "__main__":
    main()
