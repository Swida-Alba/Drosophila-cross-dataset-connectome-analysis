#!/usr/bin/env python
"""218 — one summary table for the top-10 + hub bilateral upstream types.

Question
    For each of the 14 upstream types drawn in `top10_hub`: how many clock
    synapses land ipsilaterally vs contralaterally and what is their
    symmetry factor; how many clock types and how many clock neurons does
    the type cover; how much does it add to the coverage already reached by
    the preceding types; and what share of its outgoing synapses goes to
    clock neurons?

Inputs
    data/clock-upstream-2hop/bilateral/top10_hub/tables/14_top10_hub_edges.csv
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/top10_hub/symmetry/tables/20_symmetry_by_type_merged.csv
    data/clock-upstream-2hop/bilateral/top10/tables/13_top10_type_coverage.csv
    data/clock_validated_32types/combined_32types_per-dataset.csv
    DROCAT connection caches + neuron indexes for FAFB / male-CNS.

Outputs
    data/clock-upstream-2hop/bilateral/top10_hub/summary/
      README.md, manifest.json
      tables/21_top10_hub_upstream_summary.csv
      tables/22_top10_hub_summary_totals.csv
    records/<date>_type_mapper-clock-upstream-summary/

Rule
    Scope is the 14 upstream nodes of `15` — the 10 global top-10 types
    (`13`) plus the 4 hub-only additions. Rows rank by clock-neuron
    coverage (FAFB+MCNS mean), then clock types, then synapses, the same
    key `13` uses.
    Coverage basis is the FM-shared edge set of `14`: a strict bilateral
    type edge above `connection_ratio_adj > 1 %` in both FAFB and MCNS.
    `clock_neurons_*` counts DISTINCT clock bodyIds on those shared clock
    types (>= 3 synapses, autapses removed, clock neurons with a known side,
    every cell of the type counted — the same population `14` reports per
    edge), deduplicated across cells and clock types, so the cumulative
    column is a true union and not a sum of rows.
    ONE SCOPE. `14` is the whole-type edge table: since 2026-11-04 `205`
    draws every FM-shared edge of the selected types, hub-only included, and
    the earlier hub-clipped generation is archived. `gate_against_10` keeps
    that honest — these 14 types' edges in `14` must equal their edges in
    `10_fmshared_edges.csv`, so a restriction cannot come back unnoticed.
    `ipsi/contra/symmetry` come from `20` — raw synapse weights of the
    strict bilateral cells, ipsi = clock synapses on the cell's own soma
    side, factor = contra / ipsi.
    `outgoing_*` counts EVERY synapse of EVERY cell of the type (all
    partners, `18`'s method), so `outgoing_to_clock` is larger than
    `ipsi + contra`, which only sees the strict bilateral cells.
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

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "top10_hub" / "summary"
TABLES = OUT / "tables"
EDGES = ROOT / "top10_hub" / "tables" / "14_top10_hub_edges.csv"
EDGES_ALL = ROOT / "network" / "tables" / "10_fmshared_edges.csv"
NODES = ROOT / "top10_hub" / "tables" / "15_top10_hub_nodes.csv"
SYMM = ROOT / "top10_hub" / "symmetry" / "tables" / \
    "20_symmetry_by_type_merged.csv"
TOP10 = ROOT / "top10" / "tables" / "13_top10_type_coverage.csv"
TYPE32 = m193.TYPE32
FLOOR = m193.FLOOR
LABS = ("FAFB", "MCNS")
#: the four edges `205`'s hub clip left out before 2026-11-04 — history, kept
#: so the README can name what the widened scope added back
OLD_CLIP_DROPS = (("MeVPLo2", "s-CPDN3a1"), ("MeVPLo2", "APDN3c"),
                  ("aMe12", "APDN3c"), ("DNpe035", "s-CPDN3d2"))


def type_order(t):
    """Plate order where known, otherwise last — `10` can hold a label
    outside `TYPE32` without the all-scope read failing."""
    return TYPE32.index(t) if t in TYPE32 else len(TYPE32)


def log(*a):
    print(*a, flush=True)


def scope_of():
    nodes = pd.read_csv(NODES)
    keys = list(nodes.loc[nodes.role == "upstream", "node"])
    top = set(pd.read_csv(TOP10).pre_key)
    missing = [k for k in keys if k not in set(pd.read_csv(EDGES).pre_key)]
    if missing:
        raise SystemExit(f"[218] hub types without a shared edge: {missing}")
    return keys, top


def edge_summary(keys, path=EDGES):
    e = pd.read_csv(path)
    e["targets_FAFB"] = e.n_targets_L_FAFB + e.n_targets_R_FAFB
    e["targets_MCNS"] = e.n_targets_L_MCNS + e.n_targets_R_MCNS
    rows = []
    for k, g in e.groupby("pre_key"):
        if k not in keys:
            continue
        ct = sorted(g.clock_type.unique(), key=type_order)
        rows.append({
            "pre_key": k,
            "pre_display": g.pre_display.iloc[0],
            "pre_class": g.pre_class.iloc[0],
            "fm_edges": int(len(g)),
            "banc_direct_edges": int(g.banc_direct.sum()),
            "clock_types": int(len(ct)),
            "clock_types_list": ";".join(ct),
            "clock_synapses_fm_mean": float(g.weight.sum()),
            "edge_targets_FAFB": int(g.targets_FAFB.sum()),
            "edge_targets_MCNS": int(g.targets_MCNS.sum()),
        })
    return pd.DataFrame(rows)


def volume(lab):
    """One read per volume: type keys, clock sides and the pair frame."""
    safe = m193.META[lab]["safe"]
    roster = m193._roster()
    clock_of, _ = roster[lab]
    snap = m193.get_mapper_snapshot()
    canon = m193._canon_maker(lab, m193.META[lab]["dsid"], snap)
    m = m193.META[lab]
    idx = pd.read_parquet(
        be.NEURON_INDEXES / safe / "neuron_index.parquet",
        columns=["bodyId", "type", m["side_col"]]
        + (["rootSide"] if lab == "MCNS" else []))
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    side = [m193._side(v, lab) for v in idx[m["side_col"]]]
    if lab == "MCNS":
        side = [s if s != "U" else m193._side(r, lab)
                for s, r in zip(side, idx.rootSide)]
    key = {b: clock_of.get(b) or canon(t) or f"{lab}:unlabelled"
           for b, t in zip(idx.bodyId, idx.type)}
    clock_side = dict(zip(idx.bodyId, side))
    cache = pd.read_parquet(
        be.CACHE / safe / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"])
    cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    c = cache.groupby(["bodyId_pre", "bodyId_post"], as_index=False) \
        .weight.sum()
    c = c[c.bodyId_pre != c.bodyId_post].copy()
    c["pre_key"] = c.bodyId_pre.map(key)
    c["post_clock"] = c.bodyId_post.isin(clock_of)
    return dict(lab=lab, clock_of=clock_of, clock_side=clock_side, pairs=c)


def coverage_sets(vols, keys):
    """Distinct clock bodyIds on each type's FM-shared clock types.

    Same population as the per-edge `n_targets_L + n_targets_R`:
    every cell of the upstream type counts, at >= 3 synapses, autapses
    removed, clock neurons with a known side, deduplicated across cells and
    across clock types. Also returns the clock types the scope actually saw,
    which is what lets `gate_against_10` check that the coverage and the edge
    table agree.
    """
    e = pd.read_csv(EDGES)[["clock_type", "pre_key"]]
    shared = set(zip(e.clock_type, e.pre_key))
    sets, seen = {}, {}
    for lab in LABS:
        v = vols[lab]
        p = v["pairs"]
        p = p[(p.weight >= FLOOR) & p.post_clock
              & p.pre_key.isin(keys)].copy()
        p["clock_type"] = p.bodyId_post.map(v["clock_of"])
        p["post_side"] = p.bodyId_post.map(v["clock_side"]).fillna("U")
        p = p[p.post_side.isin(["L", "R"])]
        p = p[[(t, k) in shared for t, k in zip(p.clock_type, p.pre_key)]]
        s = {k: set(g.bodyId_post) for k, g in p.groupby("pre_key")}
        t = {k: set(g.clock_type) for k, g in p.groupby("pre_key")}
        for k in keys:
            s.setdefault(k, set())
            t.setdefault(k, set())
        sets[lab], seen[lab] = s, t
    return sets, seen


def outgoing(vols, keys):
    """Every synapse of every cell of the type; clock share of that mass."""
    rows = []
    for lab in LABS:
        c = vols[lab]["pairs"]
        for k, x in c[c.pre_key.isin(keys)].groupby("pre_key"):
            total = float(x.weight.sum())
            to_clock = float(x.loc[x.post_clock, "weight"].sum())
            x3 = x[x.weight >= FLOOR]
            total3 = float(x3.weight.sum())
            clock3 = float(x3.loc[x3.post_clock, "weight"].sum())
            rows.append({"pre_key": k, "dataset": lab,
                         "out_bodies": int(x.bodyId_pre.nunique()),
                         "out_total": total, "out_to_clock": to_clock,
                         "out_share": to_clock / total if total else np.nan,
                         "out_total_ge3": total3,
                         "out_to_clock_ge3": clock3,
                         "out_share_ge3": (clock3 / total3
                                           if total3 else np.nan)})
    return pd.DataFrame(rows)


def gate_against_10(df, sets, seen):
    """`14` must be the whole-type edge table, not a hub-clipped one.

    `205` drew hub-only types at the hub clocks only until 2026-11-04; the
    scope was widened and that generation archived. This gate is what keeps
    the widening from silently reverting: every FM-shared edge of these 14
    types in `10` must be in `14`, and the coverage must land on exactly the
    clock types the table lists.
    """
    a = pd.read_csv(EDGES_ALL)
    n = pd.read_csv(EDGES)
    a = a[a.pre_key.isin(df.pre_key)]
    net = set(zip(n.pre_key, n.clock_type))
    whole = set(zip(a.pre_key, a.clock_type))
    bad = []
    if net != whole:
        miss = sorted(whole - net)
        extra = sorted(net - whole)
        bad.append(f"`14` is not the whole-type scope: missing "
                   f"{[f'{k}->{t}' for k, t in miss[:4]]}"
                   + (f", extra {extra[:4]}" if extra else ""))
    for r in df.itertuples():
        want = set(r.clock_types_list.split(";"))
        got = set().union(*[seen[lab][r.pre_key] for lab in LABS])
        if got != want:
            bad.append(f"{r.pre_key}: coverage lands on {sorted(got)}, not "
                       f"the listed {sorted(want)}")
        if len(sets["FAFB"][r.pre_key]) + len(sets["MCNS"][r.pre_key]) == 0:
            bad.append(f"{r.pre_key}: no clock neurons covered at all")
    if bad:
        raise SystemExit("[218] scope gate: " + "; ".join(bad[:6]))
    return int(len(whole)), int(len(net))


def assemble(edges, symm, sets, outg, top10):
    df = edges.merge(symm[["pre_key", "neurons", "n_FAFB", "n_MCNS",
                           "ipsi_synapses", "contra_synapses",
                           "aggregate_factor", "FAFB_factor", "MCNS_factor"]],
                     on="pre_key")
    df = df.merge(outg[outg.dataset == "FAFB"][
        ["pre_key", "out_total", "out_to_clock", "out_share"]].rename(
        columns={"out_total": "out_total_FAFB",
                 "out_to_clock": "out_to_clock_FAFB",
                 "out_share": "out_share_FAFB"}), on="pre_key")
    df = df.merge(outg[outg.dataset == "MCNS"][
        ["pre_key", "out_total", "out_to_clock", "out_share"]].rename(
        columns={"out_total": "out_total_MCNS",
                 "out_to_clock": "out_to_clock_MCNS",
                 "out_share": "out_share_MCNS"}), on="pre_key")
    for lab in LABS:
        df[f"clock_neurons_{lab}"] = [len(sets[lab][k]) for k in df.pre_key]
    df["clock_neurons_mean"] = (df.clock_neurons_FAFB
                                + df.clock_neurons_MCNS) / 2.0
    ge3 = (outg.groupby("pre_key")
           .agg(out_total_ge3=("out_total_ge3", "sum"),
                out_to_clock_ge3=("out_to_clock_ge3", "sum")))
    df = df.join(ge3, on="pre_key")
    df["out_total"] = df.out_total_FAFB + df.out_total_MCNS
    df["out_to_clock"] = df.out_to_clock_FAFB + df.out_to_clock_MCNS
    df["to_clock_share"] = df.out_to_clock / df.out_total
    df["to_clock_share_ge3"] = df.out_to_clock_ge3 / df.out_total_ge3
    df["scope"] = np.where(df.pre_key.isin(top10), "top10", "hub_addition")
    df = df.sort_values(["clock_neurons_mean", "clock_types",
                         "clock_synapses_fm_mean"],
                        ascending=False).reset_index(drop=True)
    df.insert(0, "rank", np.arange(1, len(df) + 1))

    seen = {lab: set() for lab in LABS}
    new, cum = {lab: [] for lab in LABS}, {lab: [] for lab in LABS}
    for k in df.pre_key:
        for lab in LABS:
            new[lab].append(len(sets[lab][k] - seen[lab]))
            seen[lab] |= sets[lab][k]
            cum[lab].append(len(seen[lab]))
    for lab in LABS:
        df[f"new_clock_neurons_{lab}"] = new[lab]
        df[f"cum_clock_neurons_{lab}"] = cum[lab]
    df["cum_clock_neurons_all"] = (df.cum_clock_neurons_FAFB
                                   + df.cum_clock_neurons_MCNS)
    df["clock_population_pct"] = [
        100.0 * (len(sets["FAFB"][k]) / 242.0
                 + len(sets["MCNS"][k]) / 245.0) / 2.0 for k in df.pre_key]
    cols = ["rank", "scope", "pre_key", "pre_display", "pre_class",
            "fm_edges", "banc_direct_edges",
            "neurons", "n_FAFB", "n_MCNS",
            "ipsi_synapses", "contra_synapses",
            "symmetry_factor", "symmetry_FAFB", "symmetry_MCNS",
            "clock_types", "clock_neurons_FAFB", "clock_neurons_MCNS",
            "clock_neurons_mean", "clock_population_pct",
            "new_clock_neurons_FAFB", "cum_clock_neurons_FAFB",
            "new_clock_neurons_MCNS", "cum_clock_neurons_MCNS",
            "cum_clock_neurons_all",
            "clock_synapses_fm_mean",
            "out_total", "out_to_clock", "to_clock_share",
            "out_share_FAFB", "out_share_MCNS", "to_clock_share_ge3",
            "clock_types_list"]
    # cross-check: the deduplicated sets must match `14`'s per-edge counts
    bad = df[(df.clock_neurons_FAFB != df.edge_targets_FAFB)
             | (df.clock_neurons_MCNS != df.edge_targets_MCNS)]
    if len(bad):
        log(f"[218] NOTE set counts differ from `14` per-edge sums for "
            f"{list(bad.pre_key)} — a clock neuron is reached through two "
            f"clock types by the same type")
    df = df.rename(columns={"aggregate_factor": "symmetry_factor",
                            "FAFB_factor": "symmetry_FAFB",
                            "MCNS_factor": "symmetry_MCNS"})[cols]
    return df


def totals(df, sets, top10):
    rows = []
    for name, sub in (("top10", df[df.scope == "top10"]),
                      ("hub_addition", df[df.scope == "hub_addition"]),
                      ("all_14", df)):
        u = {lab: set().union(*[sets[lab][k] for k in sub.pre_key])
             for lab in LABS}
        types = set(";".join(sub.clock_types_list).split(";"))
        rows.append({
            "scope": name, "types": int(len(sub)),
            "neurons": int(sub.neurons.sum()),
            "ipsi_synapses": float(sub.ipsi_synapses.sum()),
            "contra_synapses": float(sub.contra_synapses.sum()),
            "symmetry_factor": (float(sub.contra_synapses.sum()
                                      / sub.ipsi_synapses.sum())
                                if sub.ipsi_synapses.sum() else np.nan),
            "clock_types": int(len(types)),
            "clock_neurons_FAFB": int(len(u["FAFB"])),
            "clock_neurons_MCNS": int(len(u["MCNS"])),
            "clock_neurons_mean": float((len(u["FAFB"])
                                         + len(u["MCNS"])) / 2.0),
            "clock_population_pct": 100.0 * (len(u["FAFB"]) / 242.0
                                             + len(u["MCNS"]) / 245.0) / 2.0,
            "fm_edges": int(sub.fm_edges.sum()),
            "banc_direct_edges": int(sub.banc_direct_edges.sum()),
            "clock_synapses_fm_mean": float(sub.clock_synapses_fm_mean.sum()),
            "out_total": float(sub.out_total.sum()),
            "out_to_clock": float(sub.out_to_clock.sum()),
            "to_clock_share": (float(sub.out_to_clock.sum()
                                     / sub.out_total.sum())
                               if sub.out_total.sum() else np.nan),
        })
    return pd.DataFrame(rows)


def readme(df, tt, n_edges_10):
    a = tt[tt.scope == "all_14"].iloc[0]
    t10 = tt[tt.scope == "top10"].iloc[0]
    hub = tt[tt.scope == "hub_addition"].iloc[0]
    lines = [
        "# `summary/` — the top-10 + hub upstream types on one table",
        "",
        "One row per upstream type of the `top10_hub` network: the",
        "ipsilateral / contralateral clock synapse counts and their",
        "symmetry factor (`20`), the clock types and clock neurons the type",
        "covers through its FM-shared edges (`14`), the coverage it adds to",
        "the types ranked above it, and the share of its outgoing synapses",
        "that lands on clock neurons (`18`'s method, extended to all 14).",
        "The fan-in is the whole-type scope: every FM-shared edge the type",
        "has, hub-only types included.",
        "",
        "## Definitions",
        "",
        "- **Rows** rank by clock-neuron coverage (FAFB+MCNS mean), then",
        f"  clock types, then synapses — `{TOP10.name}`'s key.",
        "- **scope** names how a type entered the set — `top10` by coverage,",
        "  `hub_addition` because it feeds one of the three hub clocks. It is",
        "  not an edge filter: every FM-shared edge of either kind is counted.",
        "- **ipsi / contra** — raw clock synapses of the *strict bilateral*",
        "  cells only; ipsi is on the cell's own soma side. Symmetry factor",
        "  = contra / ipsi, pooled over both volumes.",
        "- **clock neurons** — distinct clock bodyIds on the type's FM-shared",
        "  clock types (>= 3 synapses, autapses removed, every cell of the",
        "  type counted — the same population `14` reports per edge), so the",
        "  cumulative columns union those sets in rank order; `cum_..._all`",
        "  is the sum of the two namespaces, as in `07`.",
        "- **outgoing** — every synapse of every cell of the type, all",
        "  partners included, so `out_to_clock` exceeds `ipsi + contra`",
        "  (which sees only the strict bilateral cells).",
        "",
        "## Scope",
        "",
        f"`14` now holds **all {n_edges_10} FM-shared edges** of these 14",
        "types. `205` used to clip a hub-only type to its edges into",
        "5th-LNv, LNd_CRY+_ITP+ and DN1pA, which made MeVPLo2 read as a",
        "one-clock-type input here while `228`'s table `34` counted three;",
        "the clip was dropped on 2026-11-04 as the weaker reading of a",
        "bilateral upstream, and that generation is archived at",
        "`archive/2026-11-04_superseded-top10hub-hubscope/`. `gate_against_10`",
        "fails if `14` and `10` ever disagree for these types again.",
        "",
        "The four edges the old clip had left out — all now in the table and",
        "the network:",
        "",
        "| upstream type | clock type | FM-mean syn |",
        "| --- | --- | ---: |",
    ]
    a10 = pd.read_csv(EDGES_ALL)
    for k, ct in OLD_CLIP_DROPS:
        w = float(a10.query(
            "pre_key == @k and clock_type == @ct").weight.iloc[0])
        lines.append(f"| {k} | {ct} | {w:,.1f} |")
    lines += [
        "",
        "## Totals",
        "",
        f"- All 14 types: **{int(a.clock_neurons_FAFB)}/242 FAFB** and",
        f"  **{int(a.clock_neurons_MCNS)}/245 MCNS** clock neurons covered",
        f"  ({a.clock_population_pct:.1f} % mean), {int(a.clock_types)}/32",
        f"  clock types, {int(a.fm_edges)} FM-shared edges with",
        f"  {int(a.banc_direct_edges)} BANC-supported,",
        f"  symmetry {a.symmetry_factor:.3f}, to-clock share",
        f"  {100 * a.to_clock_share:.2f} %.",
        f"- Top-10 alone: {int(t10.clock_neurons_FAFB)} /",
        f" {int(t10.clock_neurons_MCNS)} clock neurons,",
        f"  {int(t10.clock_types)} clock types, share",
        f"  {100 * t10.to_clock_share:.2f} %, symmetry {t10.symmetry_factor:.3f}.",
        f"- The 4 hub-only additions: {int(hub.clock_neurons_FAFB)} /",
        f"  {int(hub.clock_neurons_MCNS)} clock neurons, share",
        f"  {100 * hub.to_clock_share:.2f} %, symmetry {hub.symmetry_factor:.3f}.",
        "",
        "## Table",
        "",
        "| # | scope | upstream type | cells | ipsi | contra | factor | "
        "clock types | clock neurons F/M | cum F/M | FM-mean syn | "
        "to-clock share |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | "
        "---: | ---: |",
    ]
    for r in df.itertuples():
        lines.append(
            f"| {int(r.rank)} | {r.scope} | {r.pre_display} | "
            f"{int(r.neurons)} | {r.ipsi_synapses:,.0f} | "
            f"{r.contra_synapses:,.0f} | {r.symmetry_factor:.2f} | "
            f"{int(r.clock_types)} | {int(r.clock_neurons_FAFB)} / "
            f"{int(r.clock_neurons_MCNS)} | {int(r.cum_clock_neurons_FAFB)} / "
            f"{int(r.cum_clock_neurons_MCNS)} | "
            f"{r.clock_synapses_fm_mean:,.1f} | "
            f"{100 * r.to_clock_share:.1f} % |")
    lines += [
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/21_top10_hub_upstream_summary.csv` | one row per upstream "
        "type, whole-type fan-in |",
        "| `tables/22_top10_hub_summary_totals.csv` | top-10 / hub-only / "
        "all-14 totals |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/218_top10_hub_upstream_summary.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[218] top-10 + hub summary — {datetime.now():%Y-%m-%d %H:%M:%S}")
    keys, top10 = scope_of()
    log(f"[218] {len(keys)} upstream types "
        f"({len(top10 & set(keys))} from the global top-10)")
    edges = edge_summary(keys)
    symm = pd.read_csv(SYMM)
    vols = {lab: volume(lab) for lab in LABS}
    sets, seen = coverage_sets(vols, keys)
    outg = outgoing(vols, keys)
    df = assemble(edges, symm, sets, outg, top10)
    n_whole, n_net = gate_against_10(df, sets, seen)
    tt = totals(df, sets, top10)
    df.to_csv(TABLES / "21_top10_hub_upstream_summary.csv", index=False)
    tt.to_csv(TABLES / "22_top10_hub_summary_totals.csv", index=False)
    (OUT / "README.md").write_text(
        readme(df, tt, n_whole), encoding="utf-8")
    a = tt[tt.scope == "all_14"].iloc[0]
    log(f"[218] all-14 coverage {int(a.clock_neurons_FAFB)}/242 FAFB, "
        f"{int(a.clock_neurons_MCNS)}/245 MCNS; symmetry "
        f"{a.symmetry_factor:.3f}; to-clock share "
        f"{100 * a.to_clock_share:.2f} %")
    log(f"[218] scope: `14` = `10` for these types ({n_net} = {n_whole} "
        f"edges), whole-type fan-in on every row")
    for r in df.itertuples():
        log(f"[218] {int(r.rank):2d} {r.pre_key:10s} "
            f"cells={int(r.neurons):2d} ipsi={r.ipsi_synapses:7.0f} "
            f"contra={r.contra_synapses:7.0f} f={r.symmetry_factor:.2f} "
            f"types={int(r.clock_types):2d} "
            f"neurons={int(r.clock_neurons_FAFB):3d}/"
            f"{int(r.clock_neurons_MCNS):3d} "
            f"syn={r.clock_synapses_fm_mean:7.1f} "
            f"cum={int(r.cum_clock_neurons_FAFB):3d}/"
            f"{int(r.cum_clock_neurons_MCNS):3d} "
            f"share={100 * r.to_clock_share:5.2f}%")
    manifest = {
        "script": "analysis/218_top10_hub_upstream_summary.py",
        "operation": "218 — top-10 + hub bilateral upstream summary table",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "14 upstream nodes of `15`; fan-in is the whole-type FM-shared "
                "edge set — since 2026-11-04 `14` equals `10` for these "
                "types (gated); distinct clock bodyIds at >=3 synapses, "
                "autapses removed; symmetry from `20`; outgoing share over "
                "every synapse of every cell of the type",
        "counts": {"types": int(len(df)),
                   "clock_neurons_FAFB": int(a.clock_neurons_FAFB),
                   "clock_neurons_MCNS": int(a.clock_neurons_MCNS),
                   "clock_types": int(a.clock_types),
                   "fm_edges": int(n_net),
                   "fm_edges_in_10": int(n_whole)},
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  (TABLES / "21_top10_hub_upstream_summary.csv",
                   TABLES / "22_top10_hub_summary_totals.csv",
                   OUT / "README.md")],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-summary")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    t10 = tt[tt.scope == "top10"].iloc[0]
    hub = tt[tt.scope == "hub_addition"].iloc[0]
    (record / "record.md").write_text("\n".join([
        f"# 218 — top-10 + hub bilateral upstream summary "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** One table per upstream type of the `top10_hub`",
        "network: ipsi/contra clock synapses and symmetry factor, clock",
        "coverage by type and by neuron, cumulative coverage, and the",
        "outgoing share that reaches clock neurons — at the whole-type",
        "FM-shared scope, which is now also the network's scope.",
        "",
        f"**Result.** The 14 types cover **{int(a.clock_types)}/32 clock",
        f"types** and **{int(a.clock_neurons_FAFB)}/242 FAFB + "
        f"{int(a.clock_neurons_MCNS)}/245 MCNS clock neurons**",
        f"({a.clock_population_pct:.1f} % mean). Pooled symmetry",
        f"{a.symmetry_factor:.3f} ({a.contra_synapses:,.0f} contra /",
        f"{a.ipsi_synapses:,.0f} ipsi). To-clock share of all outgoing",
        f"synapses {100 * a.to_clock_share:.2f} % "
        f"({100 * t10.to_clock_share:.2f} % for the top-10,",
        f"{100 * hub.to_clock_share:.2f} % for the 4 hub-only additions); "
        f"{int(a.banc_direct_edges)}/{int(a.fm_edges)} FM-shared edges",
        f"BANC-supported.",
        "",
        "**Method.** Rows ranked by clock-neuron coverage; coverage counted",
        "as distinct clock bodyIds on the type's FM-shared edges (>=3",
        "synapses, autapses removed); symmetry from `20`; outgoing share",
        "over every synapse of every cell of the type.",
        "",
        f"**Scope.** The fan-in columns are the whole-type FM-shared set: ",
        f"`14` holds {n_net} edges for these 14 types, equal to the same",
        f"types' {n_whole} edges in `10` (gated equal). `205` formerly clipped",
        "a hub-only type to its edges into the three hub clocks, which made",
        "`21`'s MeVPLo2 row read as a one-clock-type input while `228`'s",
        "table `34` counted three; the user took the whole-type reading as",
        "the real one on 2026-11-04, the clip was dropped, and the clipped",
        "generation moved to `archive/2026-11-04_superseded-top10hub-",
        "hubscope/`. The four edges that added back:",
        "(" + ", ".join(f"{k}->{ct}" for k, ct in OLD_CLIP_DROPS) + ").",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/218_top10_hub_upstream_summary.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[218] record: {record}")
    log("[218] DONE")


if __name__ == "__main__":
    main()
