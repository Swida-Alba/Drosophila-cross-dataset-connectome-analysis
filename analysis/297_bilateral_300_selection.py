#!/usr/bin/env python
"""297 — the FM-shared upstream types above 300 mean clock synapses.

Question
    Which FM-shared upstream types have an aggregated to-clock synapse count
    above 300, what are their coverage ranks, which clock types do they feed,
    and which strict bilateral cells make up each type?

Inputs
    data/clock-upstream-2hop/bilateral/top10/tables/29_top10_rank_comparison.csv
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/top10/tables/41_fmshared_edge_cell_scopes.csv
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv

Outputs
    data/clock-upstream-2hop/bilateral/selection_300/
      README.md, manifest.json
      tables/01_selection.csv
      tables/02_membership.csv
      tables/03_edge_scopes.csv
      tables/04_type_volume.csv
      tables/05_clock_types.csv
    records/<date>_type_mapper-clock-upstream-300-selection/

Rule
    Selection is `29`'s `synapses_fm_mean  > 300` — the FAFB+MCNS mean of the
    type's summed clock synapses over its FM-shared edges. This is a
    **whole-type** selection, not the strict-bilateral-cell scope. The
    membership and every downstream summary count strict bilateral cells
    only, the same scope as `bilateral-upstream-summary/`. The 20 types are
    75 FM-shared edges / 29 clock types; 92 FAFB + 96 MCNS strict cells and
    41 BANC support cells.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

BIL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = BIL / "selection_300"
TABLES = OUT / "tables"
THRESHOLD = 300.0
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[297 GATE FAIL] {msg}")


def main():
    log(f"[297] bilateral 300-synapse selection — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)

    rank = pd.read_csv(BIL / "top10" / "tables"
                       / "29_top10_rank_comparison.csv",
                       dtype={"pre_key": str})
    edges = pd.read_csv(BIL / "network" / "tables"
                        / "10_fmshared_edges.csv",
                        dtype={"pre_key": str, "clock_type": str})
    scopes = pd.read_csv(BIL / "top10" / "tables"
                         / "41_fmshared_edge_cell_scopes.csv",
                         dtype={"pre_key": str, "clock_type": str})
    nodes = pd.read_csv(BIL / "top10_hub" / "tables"
                        / "15_top10_hub_nodes.csv", dtype={"node": str})
    shipped = set(nodes.loc[nodes.role == "upstream", "node"])

    sel = (rank[rank.synapses_fm_mean > THRESHOLD]
           .sort_values("synapses_fm_mean", ascending=False)
           .reset_index(drop=True))
    keys = list(sel.pre_key)
    if len(sel) != 20:
        fail(f"expected 20 types above {THRESHOLD}, got {len(sel)}: {keys}")
    if set(keys) != set(rank[rank.synapses_fm_mean > THRESHOLD].pre_key):
        fail("selection set changed while sorting")
    log(f"[297] {len(keys)} types: " + ", ".join(keys))

    e = edges[edges.pre_key.isin(keys)].copy()
    if len(e) != 75 or e.clock_type.nunique() != 29:
        fail(f"expected 75 edges / 29 clock types, got "
             f"{len(e)} / {e.clock_type.nunique()}")
    sc = scopes[scopes.pre_key.isin(keys)].copy()
    if len(sc) != len(e) or set(zip(sc.pre_key, sc.clock_type)) != \
            set(zip(e.pre_key, e.clock_type)):
        fail("41 and 10 disagree on the 20-type edge set")
    if set(keys) - set(rank.pre_key):
        fail("a selected type is outside `29`")

    #: strict bilateral membership, one row per (volume, type, bodyId)
    mem_rows = []
    for lab, safe in DATASETS.items():
        d = pd.read_csv(BIL / "tables" / f"01_bilateral_neurons_{safe}.csv",
                        dtype={"bodyId_pre": str, "pre_key": str})
        d = d[d.pre_key.isin(keys)]
        #: every membership row must be strict-bilateral for its clock type:
        #: at least one left and one right >=3-synapse target. A type member
        #: with only unilateral projection is not a membership cell.
        if ((d.n_targets_L < 1) | (d.n_targets_R < 1)).any():
            fail(f"{lab}: a selected-type row is not strict bilateral")
        g = (d.sort_values(["pre_key", "clock_type", "bodyId_pre"])
             .groupby(["pre_key", "bodyId_pre"], as_index=False)
             .agg(pre_display=("pre_display", "first"),
                  pre_native=("pre_native", "first"),
                  pre_soma_side=("pre_soma_side", "first"),
                  pre_nt=("pre_nt", "first"),
                  pre_class=("pre_class", "first"),
                  clock_types_strict=("clock_type",
                                      lambda s: ";".join(sorted(set(s)))),
                  n_clock_types_strict=("clock_type", "nunique"),
                  syn_total=("syn_total", "sum"),
                  targets_L=("n_targets_L", "sum"),
                  targets_R=("n_targets_R", "sum")))
        g.insert(0, "dataset", lab)
        mem_rows.append(g)
    mem = pd.concat(mem_rows, ignore_index=True)
    cell_counts = mem.groupby(["dataset", "pre_key"]).size().unstack(0)
    for lab in DATASETS:
        if lab not in cell_counts:
            cell_counts[lab] = 0
    cell_counts = cell_counts.fillna(0).astype(int)
    want = {"FAFB": 92, "MCNS": 96, "BANC": 41}
    got = {lab: int(cell_counts[lab].sum()) for lab in DATASETS}
    if got != want:
        fail(f"strict cell counts {got}, expected {want}")
    side_counts = {}
    for lab in DATASETS:
        m = mem[mem.dataset == lab]
        for k, g in m.groupby("pre_key"):
            sides = g.pre_soma_side.fillna("U").replace("", "U")
            side_counts[(lab, k)] = {
                "cells": int(len(g)),
                "L": int((sides == "L").sum()),
                "R": int((sides == "R").sum()),
                "U": int((~sides.isin(["L", "R"])).sum()),
            }

    #: per-type selection table
    meta = (e.drop_duplicates("pre_key")
            .set_index("pre_key")[["pre_display", "pre_class"]])
    out = sel.copy()
    out.insert(0, "rank_syn", range(1, len(out) + 1))
    out["in_shipped_14"] = out.pre_key.isin(shipped)
    hub = nodes[nodes.role == "upstream"].set_index("node").hub_group
    out["hub_group"] = [hub.get(k, "") for k in out.pre_key]
    out["fm_edges"] = [int((e.pre_key == k).sum()) for k in out.pre_key]
    out["clock_types_n"] = [int(e.loc[e.pre_key == k, "clock_type"].nunique())
                            for k in out.pre_key]
    out["clock_types"] = [
        ";".join(sorted(e.loc[e.pre_key == k, "clock_type"]))
        for k in out.pre_key]
    out["banc_direct_edges"] = [
        int(e.loc[e.pre_key == k, "banc_direct"].sum()) for k in out.pre_key]
    for lab in DATASETS:
        for field in ("cells", "L", "R", "U"):
            out[f"{field}_{lab}"] = [
                side_counts.get((lab, k), {}).get(field, 0)
                for k in out.pre_key]
    out["targets_bilateral_cells"] = [
        float(sc.loc[sc.pre_key == k,
                     "targets_bilateral_cells_fm_mean"].sum())
        for k in out.pre_key]
    out["synapses_bilateral_cells"] = [
        float(sc.loc[sc.pre_key == k,
                     "syn_bilateral_cells_fm_mean"].sum())
        for k in out.pre_key]
    out["pre_display"] = [meta.loc[k, "pre_display"] for k in out.pre_key]
    out["pre_class"] = [meta.loc[k, "pre_class"] for k in out.pre_key]
    out = out[["rank_syn", "pre_key", "pre_display", "pre_class",
               "synapses_fm_mean", "synapses_FAFB", "synapses_MCNS",
               "rank_coverage", "targets_mean", "targets_FAFB",
               "targets_MCNS", "clock_types_n", "clock_types", "fm_edges",
               "banc_direct_edges", "targets_bilateral_cells",
               "synapses_bilateral_cells", "cells_FAFB", "cells_MCNS",
               "cells_BANC", "L_FAFB", "R_FAFB", "U_FAFB", "L_MCNS",
               "R_MCNS", "U_MCNS", "L_BANC", "R_BANC", "U_BANC",
               "in_shipped_14", "hub_group"]]
    out.to_csv(TABLES / "01_selection.csv", index=False)

    #: Bokeh Category20 dark half, repeated once per round: the 10 "Other
    #: clock" types take the full dark round, and the other 10 types take a
    #: second round with aMe4 orange, MeVPMe12 purple and aMe12 green kept.
    #: Hues repeat only across the two rounds, never inside a group.
    colors = {
        # left 10: DN1pA (4) + s-CPDN3d1 (3) + LNv/LNd trio (3)
        "SLP270": "#e377c2", "SMP523": "#bcbd22",
        "SMP582": "#1f77b4", "PRW041": "#d62728",
        "SMP082": "#7f7f7f", "SMP517": "#17becf",
        "DNpe053": "#8c564b",
        "aMe4": "#ff7f0e", "MeVPMe12": "#9467bd", "aMe12": "#2ca02c",
        # Other clock round (the same 10 dark Category20 hues)
        "SMP509": "#1f77b4", "AVLP594": "#ff7f0e",
        "AN05B101": "#2ca02c", "SMP338": "#d62728",
        "MeVPaMe1": "#9467bd", "aMe9": "#8c564b",
        "SMP373": "#e377c2", "SMP161": "#7f7f7f",
        "aMe8": "#bcbd22", "MeVP15": "#17becf"}
    if set(colors) != set(keys):
        fail("Category20 assignment does not cover the 20 types")
    cols = pd.DataFrame([{"pre_key": k, "type_color": colors[k],
                          "pre_class": meta.loc[k, "pre_class"],
                          "new_vs_14": k not in shipped,
                          "hue_source": "bokeh Category20 dark round"}
                         for k in keys])

    def lab76(hexv):
        r, g, b = [int(hexv[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
        lin = lambda c: c / 12.92 if c <= 0.04045 else \
            ((c + 0.055) / 1.055) ** 2.4
        r, g, b = lin(r), lin(g), lin(b)
        x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
        y = 0.2126 * r + 0.7152 * g + 0.0722 * b
        z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
        f = lambda v: v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116
        return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))

    def de76(a, b):
        return sum((p - q) ** 2 for p, q in zip(lab76(a), lab76(b))) ** 0.5

    import itertools
    hub_rules = [("DN1pA", {"DN1pA"}),
                 ("s-CPDN3d1", {"s-CPDN3d1"}),
                 ("5th-LNv+LNd_CRY+_ITP++l-LNv",
                  {"5th-LNv", "LNd_CRY+_ITP+", "l-LNv"}),
                 ("other", set())]
    group_of = {}
    for k in keys:
        for gid, hubs in hub_rules:
            if hubs and k in set(e[e.clock_type.isin(hubs)].pre_key):
                group_of[k] = gid
                break
        else:
            group_of[k] = "other"
    group_floor = {}
    for gid, _hubs in hub_rules:
        members = [k for k in keys if group_of[k] == gid]
        group_floor[gid] = min(
            de76(colors[a], colors[b])
            for a, b in itertools.combinations(members, 2))
    floor = min(group_floor.values())
    global_floor = min(de76(a, b) for a, b in itertools.combinations(
        cols.type_color, 2))
    if floor < 25:
        fail(f"within-group palette floor {floor:.1f} < 25 CIE76: "
             f"{group_floor}")
    cols.to_csv(TABLES / "06_type_colors.csv", index=False)
    log("[297] Category20 within-group floors: "
        + ", ".join(f"{g}={v:.1f}" for g, v in group_floor.items())
        + f"; global {global_floor:.1f}")
    mem.to_csv(TABLES / "02_membership.csv", index=False)
    sc.to_csv(TABLES / "03_edge_scopes.csv", index=False)

    per_vol = (mem.groupby(["pre_key", "dataset"], as_index=False)
               .agg(cells=("bodyId_pre", "nunique"),
                    syn_total=("syn_total", "sum"),
                    targets_L=("targets_L", "sum"),
                    targets_R=("targets_R", "sum")))
    per_vol.to_csv(TABLES / "04_type_volume.csv", index=False)
    ct_rows = []
    for k in keys:
        for ct in sorted(e.loc[e.pre_key == k, "clock_type"]):
            ct_rows.append({"pre_key": k, "clock_type": ct})
    pd.DataFrame(ct_rows).to_csv(TABLES / "05_clock_types.csv", index=False)

    #: gates on the population and the per-type sums
    if len(mem) != len(mem.drop_duplicates(["dataset", "pre_key",
                                            "bodyId_pre"])):
        fail("membership is not unique per volume/type/bodyId")
    if set(mem.pre_key) != set(keys):
        fail("membership is missing a selected type")
    if out.cells_FAFB.sum() != 92 or out.cells_MCNS.sum() != 96 or \
            out.cells_BANC.sum() != 41:
        fail("per-type cell sums do not match the membership totals")
    if abs(out.synapses_bilateral_cells.sum()
           - sc.syn_bilateral_cells_fm_mean.sum()) > 1e-6:
        fail("bilateral synapse sum does not match 41")
    if abs(out.targets_bilateral_cells.sum()
           - sc.targets_bilateral_cells_fm_mean.sum()) > 1e-6:
        fail("bilateral target sum does not match 41")

    entered = sorted(set(keys) - shipped)
    dropped = sorted(rank[(rank.synapses_fm_mean <= THRESHOLD)
                          & (rank.pre_key.isin(shipped))].pre_key)
    log(f"[297] cells: F {got['FAFB']}, M {got['MCNS']}, B {got['BANC']}; "
        f"entered {entered}; dropped {dropped}")

    manifest = {
        "script": "analysis/297_bilateral_300_selection.py",
        "threshold": THRESHOLD,
        "metric": "synapses_fm_mean (FAFB+MCNS mean of summed FM-shared "
                  "clock synapses, whole-type scope)",
        "types": keys,
        "counts": {"types": len(keys), "edges": int(len(e)),
                   "clock_types": int(e.clock_type.nunique()),
                   "cells": got, "entered_vs_14": entered,
                   "dropped_vs_14": dropped},
        "files": [str((TABLES / n).relative_to(be.PROJECT)) for n in
                  ("01_selection.csv", "02_membership.csv",
                   "03_edge_scopes.csv", "04_type_volume.csv",
                   "05_clock_types.csv", "06_type_colors.csv")],
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    readme = [
        "# `selection_300/` — FM-shared upstream types above 300 synapses",
        "",
        "Selected from `29_top10_rank_comparison.csv` by",
        "**`synapses_fm_mean  > 300`** (whole-type scope: the FAFB+MCNS mean of",
        "the type's summed clock synapses over its FM-shared edges).",
        "",
        f"**{len(keys)} types** — " + ", ".join(keys) + ".",
        "",
        f"FM-shared edges: **{len(e)}** over **{e.clock_type.nunique()} clock "
        f"types**; strict bilateral cells: **{got['FAFB']} FAFB + "
        f"{got['MCNS']} MCNS** plus **{got['BANC']} BANC** support cells.",
        "",
        f"{len(entered)} types are outside the shipped 14 (`" + ", ".join(entered)
        + f"`); {len(dropped)} shipped types are below 300 and therefore absent (`"
        + ", ".join(dropped) + "`).",
        "",
        "The membership and every downstream summary count strict bilateral",
        "cells only; the selection metric is whole-type. The 20-type",
        "summary folder is `../bilateral-upstream-300synpases/`.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/01_selection.csv` | one row per type: rank by synapses, "
        "F/M/mean synapses, coverage rank, targets, clock types, cells and "
        "sides, shipped-14 flag |",
        "| `tables/02_membership.csv` | one row per strict bilateral cell per "
        "volume, with native type, side, NT, strict clock types and targets |",
        f"| `tables/03_edge_scopes.csv` | the {len(e)} FM-shared edges with whole-type "
        "and strict-bilateral-cell targets/synapses/cells |",
        "| `tables/04_type_volume.csv` | cells, synapses and L/R targets per "
        "type and volume |",
        "| `tables/05_clock_types.csv` | the clock types reached by each of "
        "the 20 |",
        "| `tables/06_type_colors.csv` | Bokeh Category20 dark half in two "
        "rounds: the 10 Other-clock types use one full round, the other 10 a "
        "second round with aMe4 orange, MeVPMe12 purple and aMe12 green; "
        "hues repeat only across rounds, never inside a group |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:"
        "/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/297_bilateral_300_selection.py",
        "```",
    ]
    (OUT / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    record = be.new_record("type_mapper-clock-upstream-300-selection")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 297 — bilateral upstream types above 300 synapses "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which FM-shared upstream types have an aggregated",
        "to-clock synapse count above 300, and what is their strict bilateral",
        "cell membership?",
        "",
        f"**Result.** {len(keys)} types: " + ", ".join(keys) + ".",
        f"{len(e)} FM-shared edges over {e.clock_type.nunique()} clock types;",
        f"{got['FAFB']} FAFB + {got['MCNS']} MCNS strict bilateral cells and",
        f"{got['BANC']} BANC support cells. Entered vs the shipped 14: "
        + ", ".join(entered) + "; dropped: " + ", ".join(dropped) + ".",
        "",
        "**Rule.** `synapses_fm_mean  > 300` from `29`, whole-type scope.",
        "Membership and downstream summaries use strict bilateral cells only,",
        "matching `bilateral-upstream-summary/`.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/297_bilateral_300_selection.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[297] record: {record}")
    log("[297] ALL GATES GREEN")


if __name__ == "__main__":
    main()
