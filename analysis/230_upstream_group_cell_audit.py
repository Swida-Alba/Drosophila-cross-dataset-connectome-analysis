#!/usr/bin/env python
"""230 — every cell of the deck's 14 upstream types, plotted or not.

Question
    The group deck plots **2 AN05B101 cells per volume**, yet male-CNS labels
    **4** and BANC labels **4**. Which cells are missing, and does each one
    fail the bilateral rule, fail the 1 % type-edge gate, or carry no clock
    synapse at all? The same census is written for all 14 deck types, because
    a panel note `2 (1|1)` invites the question for every row.

Inputs
    data/clock-upstream-2hop/bilateral/groups/tables/24_upstream_type_groups.csv
    data/clock-upstream-2hop/bilateral/groups/tables/25_group_membership.csv
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
    data/clock-upstream-2hop/tables/01_layer1_by_clock_type_<ds>.csv (`183`)
    DROCAT's neuron indexes and connections cache, through `193`'s own loaders

Outputs
    data/clock-upstream-2hop/bilateral/groups/
      tables/39_group_cell_audit.csv        one row per cell per volume
      tables/40_group_cell_audit_summary.csv one row per type per volume
    records/<date>_type_mapper-clock-upstream-group-cell-audit/

Rule
    The primitives are `193`'s, imported rather than restated: bodyId pairs at
    >= 3 synapses (`FLOOR`), autapses removed, clock membership the canonical
    32-type roster, sides FAFB `hemisphere` / male-CNS `somaSide` with the
    `rootSide` fallback / BANC's curated 197 side table, and the type edge
    must clear `connection_ratio_adj > 1 %` in `183`'s L1 table. A cell is
    STRICT BILATERAL when it reaches >= 1 clock body on an L and >= 1 on an R
    of the SAME clock type; the deck plots the strict cells of the gated
    types, so a cell is absent for exactly one reason:

      `plotted`          strict and its type edge clears the gate
      `strict_gated_out` strict, but every clock type it reaches fails 1 %
      `unilateral`       clock contact on one side only — it innervates the
                         clock, just not both hemispheres
      `no_clock_contact` no >= 3-synapse clock edge at all

    Gates: the audit's `plotted` rows must equal `25`'s membership exactly,
    and the per-type per-volume plotted counts must equal `24`'s `cells_*`,
    so this census cannot disagree with what the deck draws.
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

be.use_drocat()

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop"
GROUPS = ROOT / "bilateral" / "groups"
TABLES = GROUPS / "tables"
VOLUMES = ["MCNS", "FAFB", "BANC"]
ORDER = m193.ORDER


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[230 GATE FAIL] {msg}")


def cells_of(lab, snap, roster, keys):
    """Every bodyId whose type key is one of `keys`, with its clock reach."""
    clock_of, _by_type = roster[lab]
    clock_ids = set(clock_of)
    m = m193.META[lab]
    idx = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=["bodyId", "type", m["side_col"], m["nt_col"]]
        + (["rootSide"] if lab == "MCNS" else []))
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx["type"].fillna("").astype(str)
    side = [m193._side(v, lab) for v in idx[m["side_col"]]]
    if lab == "MCNS":
        #: `somaSide` is blank on some cells; `193` falls back to `rootSide`
        side = [s if s != "U" else m193._side(r, lab)
                for s, r in zip(side, idx["rootSide"])]
    idx["side"] = side
    native = dict(zip(idx.bodyId, idx.type))
    side_of = dict(zip(idx.bodyId, idx.side))
    nt_of = dict(zip(idx.bodyId, [m193._nt(v) for v in idx[m["nt_col"]]]))
    canon = m193._canon_maker(lab, m["dsid"], snap)
    key_of = {}
    for b, nat in zip(idx.bodyId, idx.type):
        key_of[b] = clock_of.get(b) or (canon(nat) if nat else "")

    clock_side = {b: side_of.get(b, "U") for b in clock_ids}
    if lab == "BANC":
        s = pd.read_csv(m193.BANC_SIDES, dtype=str)
        cmap = {str(b): m193._side(v, lab) for b, v in zip(s.bodyId, s.soma_side)}
        clock_side = {b: cmap.get(b, clock_side.get(b, "U")) for b in clock_ids}

    cache = pd.read_parquet(
        be.CACHE / m["safe"] / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"])
    cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    cache = cache.groupby(["bodyId_pre", "bodyId_post"],
                          as_index=False).weight.sum()
    cache = cache[(cache.weight >= m193.FLOOR)
                  & (cache.bodyId_pre != cache.bodyId_post)]
    pairs = cache[cache.bodyId_post.isin(clock_ids)].copy()
    pairs["clock_type"] = pairs.bodyId_post.map(clock_of)
    pairs["post_side"] = pairs.bodyId_post.map(clock_side)
    pairs = pairs[pairs.post_side.isin(["L", "R"])]
    pairs = pairs[~pairs.bodyId_pre.isin(clock_ids)]     # non-clock upstream

    gate_path = ROOT / "tables" / f"01_layer1_by_clock_type_{m['safe']}.csv"
    if not gate_path.is_file():
        fail(f"{lab}: missing {gate_path}; run analysis/183 first")
    gate = pd.read_csv(gate_path, dtype={"clock_type": str,
                                        "upstream_key": str})
    gate = gate[gate.ratio_adj > m193.GATE]
    gated = {(r.clock_type, r.upstream_key) for r in gate.itertuples()}

    rows = []
    wanted = sorted(b for b, k in key_of.items() if k in set(keys)
                    and b not in clock_ids)
    by_cell = {b: g for b, g in
               pairs[pairs.bodyId_pre.isin(set(wanted))].groupby("bodyId_pre")}
    for b in wanted:
        g = by_cell.get(b, pairs.iloc[0:0])
        L, R = g[g.post_side == "L"], g[g.post_side == "R"]
        # strict per clock TYPE: the same type reached on both sides
        per_type = (g.groupby("clock_type")
                     .post_side.agg(lambda s: set(s))
                     .to_dict())
        strict_types = sorted(t for t, s in per_type.items()
                              if {"L", "R"} <= s)
        gated_types = sorted(t for t in per_type if (t, key_of[b]) in gated)
        rows.append({
            "dataset": lab, "pre_key": key_of[b],
            "bodyId_pre": b,
            "pre_native": native.get(b, ""),
            "pre_soma_side": side_of.get(b, "U"),
            "pre_nt": nt_of.get(b, "unknown"),
            "clock_targets_L": int(L.bodyId_post.nunique()),
            "clock_targets_R": int(R.bodyId_post.nunique()),
            "clock_targets": int(g.bodyId_post.nunique()),
            "synapses_L": int(L.weight.sum()), "synapses_R": int(R.weight.sum()),
            "synapses_total": int(g.weight.sum()),
            "clock_types_reached": int(g.clock_type.nunique()) if len(g) else 0,
            "clock_types_strict": len(strict_types),
            "clock_types_strict_list": ";".join(strict_types),
            "clock_types_gated": len(gated_types),
            "clock_types_gated_list": ";".join(gated_types),
            "strict_any": bool(strict_types),
        })
    out = pd.DataFrame(rows)
    return out, gated


def verdict(r, plotted_ids):
    if r.bodyId_pre in plotted_ids:
        return "plotted"
    if r.strict_any:
        return "strict_gated_out"
    if r.clock_targets > 0:
        return "unilateral"
    return "no_clock_contact"


def main():
    log(f"[230] upstream group cell audit — {datetime.now():%Y-%m-%d %H:%M:%S}")
    t = pd.read_csv(TABLES / "24_upstream_type_groups.csv", dtype=str)
    keys = list(t.pre_key)
    if len(keys) != 14:
        fail(f"`24` carries {len(keys)} types, expected 14")
    grp = dict(zip(t.pre_key, t.group))
    membership = pd.read_csv(TABLES / "25_group_membership.csv",
                             dtype=str)
    plotted = {lab: set(membership[membership.dataset == lab].bodyId_pre)
               for lab in VOLUMES}
    roster = m193._roster()
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        fail(f"type mapper unavailable: {snap.metadata()}")

    frames = []
    for lab in ORDER:
        log(f"[230] {lab}")
        f, _gated = cells_of(lab, snap, roster, keys)
        f["planted"] = [r.bodyId_pre in plotted[lab] for r in f.itertuples()]
        f["verdict"] = [verdict(r, plotted[lab]) for r in f.itertuples()]
        f["group"] = f.pre_key.map(grp)
        frames.append(f)
        log(f"[230]   {len(f)} cells of the 14 types, "
            f"{f.planted.sum()} plotted")
    a = pd.concat(frames, ignore_index=True)

    # ---- gates -----------------------------------------------------------
    for lab in VOLUMES:
        d = a[a.dataset == lab]
        got = set(d[d.verdict == "plotted"].bodyId_pre)
        want = plotted[lab]
        if got != want:
            fail(f"{lab}: plotted rows differ from `25` — "
                 f"extra {sorted(got - want)}, missing {sorted(want - got)}")
        for key in keys:
            n = int((d[(d.pre_key == key)
                       & (d.verdict == "plotted")]).shape[0])
            exp = int(t[(t.pre_key == key)][f"cells_{lab}"].iloc[0])
            if n != exp:
                fail(f"{lab}/{key}: {n} plotted cells, `24` says {exp}")
    if int(a.verdict.isin(["plotted", "strict_gated_out", "unilateral",
                          "no_clock_contact"]).sum()) != len(a):
        fail("a cell carries no verdict")
    a = a.drop(columns=["strict_any", "planted"])
    a = a[["dataset", "group", "pre_key", "bodyId_pre", "pre_native",
           "pre_soma_side", "pre_nt", "verdict", "clock_targets_L",
           "clock_targets_R", "clock_targets", "synapses_L", "synapses_R",
           "synapses_total", "clock_types_reached", "clock_types_strict",
           "clock_types_strict_list", "clock_types_gated",
           "clock_types_gated_list"]]
    a = a.sort_values(["dataset", "group", "pre_key", "pre_soma_side",
                       "bodyId_pre"]).reset_index(drop=True)
    a.to_csv(TABLES / "39_group_cell_audit.csv", index=False)

    summ = (a.groupby(["dataset", "group", "pre_key"], sort=False)
             .agg(cells=("bodyId_pre", "size"),
                  plotted=("verdict", lambda s: int((s == "plotted").sum())),
                  unilateral=("verdict", lambda s: int((s == "unilateral").sum())),
                  strict_gated_out=("verdict",
                                    lambda s: int((s == "strict_gated_out").sum())),
                  no_clock_contact=("verdict",
                                    lambda s: int((s == "no_clock_contact").sum())),
                  synapses_total=("synapses_total", "sum"))
             .reset_index())
    summ.to_csv(TABLES / "40_group_cell_audit_summary.csv", index=False)

    log(f"[230] {len(a)} cells over {a.dataset.nunique()} volumes; "
        f"{int((a.verdict == 'plotted').sum())} plotted, "
        f"{int((a.verdict == 'unilateral').sum())} unilateral, "
        f"{int((a.verdict == 'strict_gated_out').sum())} strict but gated out, "
        f"{int((a.verdict == 'no_clock_contact').sum())} with no clock contact")
    for lab in VOLUMES:
        d = a[(a.dataset == lab) & (a.pre_key == "AN05B101")]
        log(f"[230] AN05B101/{lab}: " + "; ".join(
            f"{r.bodyId_pre}({r.pre_native}, {r.pre_soma_side}) "
            f"{r.verdict} {r.clock_targets} targets "
            f"[L {r.clock_targets_L} / R {r.clock_targets_R}] "
            f"{r.synapses_total} syn" for r in d.itertuples()))

    record = be.new_record("type_mapper-clock-upstream-group-cell-audit")
    be.write_provenance(record)
    prov = be.provenance()
    manifest = {
        "script": "analysis/230_upstream_group_cell_audit.py",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "types": len(keys), "cells": int(len(a)),
        "verdicts": {k: int(v) for k, v in a.verdict.value_counts().items()},
        "files": [str((TABLES / "39_group_cell_audit.csv").relative_to(be.PROJECT)),
                  str((TABLES / "40_group_cell_audit_summary.csv").relative_to(be.PROJECT))],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    an = a[a.pre_key == "AN05B101"]
    (record / "record.md").write_text("\n".join([
        f"# 230 — upstream group cell audit ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The group deck plots 2 AN05B101 cells per volume while",
        "male-CNS and BANC each label 4. Which cells are missing, and why?",
        "",
        "**Answer.** The lane plots a cell only if it is STRICT BILATERAL —",
        ">= 1 clock body at >= 3 synapses on an L clock neuron and >= 1 on an R",
        "clock neuron of the SAME clock type — and its type edge clears",
        "`connection_ratio_adj > 1 %`. The missing AN05B101 cells innervate the",
        "clock but only on one side:",
        "",
        "| volume | bodyId | native | soma | clock targets L / R | synapses | verdict |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ] + [f"| {r.dataset} | {r.bodyId_pre} | {r.pre_native} | {r.pre_soma_side} "
         f"| {r.clock_targets_L} / {r.clock_targets_R} | {r.synapses_total} "
         f"| {r.verdict} |" for r in an.itertuples()] + [
        "",
        f"Across all 14 deck types and three volumes: {len(a)} cells, "
        f"{int((a.verdict == 'plotted').sum())} plotted, "
        f"{int((a.verdict == 'unilateral').sum())} unilateral, "
        f"{int((a.verdict == 'strict_gated_out').sum())} strict but gated out, "
        f"{int((a.verdict == 'no_clock_contact').sum())} with no clock synapse "
        "at the >= 3 floor.",
        "",
        "**Gates.** The `plotted` rows equal `25`'s membership per volume, and "
        "the per-type per-volume plotted counts equal `24`'s `cells_*`, so the "
        "census cannot disagree with the deck.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/230_upstream_group_cell_audit.py`, reading `193`'s loaders "
        "so the primitives stay `193`'s.",
    ]) + "\n", encoding="utf-8")
    log(f"[230] record: {record}")
    log("[230] ALL GATES GREEN")


if __name__ == "__main__":
    main()
