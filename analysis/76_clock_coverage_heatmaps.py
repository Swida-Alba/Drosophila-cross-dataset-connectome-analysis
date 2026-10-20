#!/usr/bin/env python
"""76 — per-type bodyId coverage as vispath heatmap pages.

Question
    Two type-edge coverages, per volume and averaged over the volumes:

      * PRESYNAPTIC — of the source type's neurons in that volume, what share
        sends at least one connection (at the >=3-synapse floor) to the target
        type?
      * POSTSYNAPTIC — of the target type's neurons, what share receives one
        from the source type?

    A cell exists only where a bodyId pair connects; an absent pair is white
    and (with Show Values on) unlabelled, never a zero. Coverage counts
    connections between DISTINCT neurons — an autapse (bodyId_pre ==
    bodyId_post) is not coverage of a type-edge. DROCAT excludes them from the
    network query by default since `537bfc65` (FAFB's raw cache never had one,
    male-CNS had none among the clock population, and BANC's 174 clock
    autapses are dropped upstream), so 74's tables carry none and the pages
    are the connection tables themselves. BANC therefore reads **144** cells
    and the average's classes match the Paths-basis conservation page on all
    256 union cells (gated).

Inputs
    `data/clock-network/tables/15_bodyid_pair_edges_<ds>.csv` (74's >=3 floor
    bodyId pairs) and the LabelMapper rosters (`_clock_network_support`), so
    this is a read-only re-shape of published tables — no backend call.

Outputs
    `data/clock-network/figures/coverage/` (tracked with the deliverable):
      `clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC}_heatmap.html`
        — one vispath page per volume and coverage, white -> that volume's
        brain-mesh hue on a pinned 0-100 % domain;
      `clock_{presynaptic,postsynaptic}_coverage_average_heatmap.html` — the
        mean over the three volumes, COLOURED LIKE
        `clock_conservation_heatmap_heatmap.html`: the fill class is how many
        volumes carry the pair (Greys 1 / Greens 2 / Oranges 3, white none),
        and the shade inside the class is the average coverage;
      `clock_connection_coverage_{FAFB,MCNS,BANC,average}_heatmap.html` — the
        connection coverage sqrt(presynaptic × postsynaptic) per type-edge, and
        its three-volume mean;
      `clock_bodyid_pair_strength_{FAFB,MCNS,BANC,average}_heatmap.html` — mean
        synapses per connected bodyId pair per type-edge, and the mean over the
        volumes carrying the pair, on one shared synapse domain;
      `coverage_manifest.json` — the values, the ramps and the provenance.

    Cell labels (Show Values): one decimal, except exactly 100 which prints
    "100"; zero is seeded into the page's ignore list so absent cells stay
    blank (DROCAT cell_value_decimals / cell_value_ignore).

Style
    vispath `create_heatmap`, plate order, clustering off, every page on the
    0-100 % domain so shades compare across volumes and against the average.

Gates
    label map re-pivots to its sources; every pair's endpoints are in the
    roster; every coverage lies in [0, 100]; the average is the elementwise
    mean over the three volumes; the average's classes are the count of
    volumes carrying the pair; every page carries its metric name, its ramp
    and the seeded label rules.
"""
import argparse
import importlib.util
import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.colors as pcolors  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402

DATASETS = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
DS_KEY = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
          "BANC": "banc_v888"}
ORDER = ["FAFB", "MCNS", "BANC"]
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]
#: 04's brain-mesh hues, imported rather than retyped.
_spec = importlib.util.spec_from_file_location(
    "theme04", Path(__file__).with_name("04_export_clock_profiles.py"))
_p04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p04)
THEME_HEX = dict(_p04.BRAIN_MESH_HEX)
#: The conservation page's class ramps (`66`): how many volumes carry the pair.
CLASS_MAPS = {"unique": "Greys", "shared": "Greens", "conserved": "Oranges"}
OUT = cs.DELIVERABLE / "figures" / "coverage"


def _colormap(name, samples=6):
    """`66`'s class ramp: a sampled scale whose first stop is pure white."""
    ts = [i / (samples - 1) for i in range(samples)]
    cols = [str(c) for c in pcolors.sample_colorscale(name, ts)]
    cols[0] = "#ffffff"
    return cols


CLASS_SCALE = {cls: _colormap(name) for cls, name in CLASS_MAPS.items()}
CLASS_SCALE["none"] = "#ffffff"
CLASS_OF_N = {1: "unique", 2: "shared", 3: "conserved"}


def coverage_matrix(pairs, roster, side):
    """21x21 coverage (%) for one volume; absent pairs are 0 (drawn white).

    Autapses are dropped first: a neuron connecting to itself does not make
    the type-edge "covered", and DROCAT's Paths table omits them too, so the
    average's classes then match the conservation page cell for cell.
    """
    pairs = pairs[pairs["bodyId_pre"] != pairs["bodyId_post"]]
    m = pd.DataFrame(0.0, index=TYPE_ORDER, columns=TYPE_ORDER)
    for (a, b), g in pairs.groupby(["type_pre", "type_post"]):
        if a not in roster or b not in roster:
            cs.fail(f"type missing from the roster: {a} / {b}")
        if side == "presynaptic":
            num, denom = g["bodyId_pre"].nunique(), len(roster[a])
        else:
            num, denom = g["bodyId_post"].nunique(), len(roster[b])
        if denom == 0:
            cs.fail(f"{a if side == 'presynaptic' else b}: empty roster")
        m.loc[a, b] = 100.0 * num / denom
    if float(m.to_numpy().min()) < 0 or float(m.to_numpy().max()) > 100.0 + 1e-9:
        cs.fail(f"{side}: coverage outside [0, 100]")
    return m


def _edges(m):
    rows = [{"source": a, "target": b, "weight": float(m.loc[a, b])}
            for a in TYPE_ORDER for b in TYPE_ORDER if m.loc[a, b] > 0]
    return pd.DataFrame(rows, columns=["source", "target", "weight"])


def _render(stem, edges, cell_fill, fill_scale, fill_label, metric_name,
            log, fill_value=None, fill_range=(0.0, 100.0),
            integer_bare=False):
    vp = VisualizePath(path_file=edges, output_folder=str(OUT),
                       showfig=False, verbose=False)
    vp.base_filename = stem
    vp.build_network()
    page = vp.create_heatmap(
        cell_fill=cell_fill, fill_scale=fill_scale, fill_label=fill_label,
        fill_range=fill_range, fill_value=fill_value, metric_name=metric_name,
        cell_value_decimals=1, cell_value_ignore="0",
        cell_value_integers_bare=integer_bare,
        custom_row_order=TYPE_ORDER, custom_col_order=TYPE_ORDER,
        node_universe=TYPE_ORDER, init_clustered=False)
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 200_000):
        cs.fail(f"{stem}: heatmap not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ("cellStyleFields", metric_name):
        if needle not in html:
            cs.fail(f"{stem}: emitted page lacks {needle!r}")
    if "const CELL_VALUE_DECIMALS = 1;" not in html:
        cs.fail(f"{stem}: Show-Values decimals not set to 1")
    if "const CELL_VALUE_INTEGERS_BARE = true;" in html and not integer_bare:
        cs.fail(f"{stem}: unexpected integer-bare mode")
    if 'id="ignoreValuesInput" value="0"' not in html:
        cs.fail(f"{stem}: zero is not seeded into the ignore list")
    log(f"[76]   {page.name}  ({page.stat().st_size:,} B, "
        f"{len(edges)} filled cells)")
    return {"html": str(page.relative_to(be.PROJECT)),
            "bytes": page.stat().st_size, "filled_cells": len(edges)}


def main():
    ap = argparse.ArgumentParser(description="76 coverage heatmaps")
    ap.add_argument("--stamp", default="v2",
                    help="generation tag in the record folder (default v2)")
    args = ap.parse_args()
    stamp = args.stamp
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[76] coverage heatmaps — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={stamp}")
    _labels, per_ds, counts = cs.gate_label_map(log=log)
    OUT.mkdir(parents=True, exist_ok=True)

    matrices, present, figures, summary = {}, {}, {}, {}
    pair_tables = {}
    for lab in ORDER:
        p = cs.TABLES / f"15_bodyid_pair_edges_{DATASETS[lab]}.csv"
        if not p.is_file():
            cs.fail(f"{p.name} missing — run 74 first")
        pairs = pd.read_csv(p, dtype={"bodyId_pre": str, "bodyId_post": str})
        pair_tables[lab] = pairs
        for side in ("presynaptic", "postsynaptic"):
            m = coverage_matrix(pairs, per_ds[DS_KEY[lab]], side)
            matrices[(lab, side)] = m
            present[(lab, side)] = {
                (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
                if m.loc[a, b] > 0}
            vals = m.to_numpy()[m.to_numpy() > 0]
            summary[f"{lab}/{side}"] = {
                "filled_cells": int(len(vals)),
                "min": round(float(vals.min()), 3),
                "median": round(float(np.median(vals)), 3),
                "max": round(float(vals.max()), 3)}

    for side in ("presynaptic", "postsynaptic"):
        stack = np.stack([matrices[(lab, side)].to_numpy() for lab in ORDER])
        avg = stack.mean(axis=0)
        any_present = np.zeros_like(avg, dtype=bool)
        for lab in ORDER:
            any_present |= matrices[(lab, side)].to_numpy() > 0
        avg = np.where(any_present, avg, 0.0)
        matrices[("average", side)] = pd.DataFrame(avg, index=TYPE_ORDER,
                                                   columns=TYPE_ORDER)
        present[("average", side)] = {
            (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
            if any_present[TYPE_ORDER.index(a), TYPE_ORDER.index(b)]}
        vals = avg[avg > 0]
        summary[f"average/{side}"] = {
            "filled_cells": int(len(vals)),
            "min": round(float(vals.min()), 3),
            "median": round(float(np.median(vals)), 3),
            "max": round(float(vals.max()), 3)}

    # ---- connection coverage = sqrt(presynaptic x postsynaptic) -------------
    for lab in ORDER:
        m = np.sqrt(matrices[(lab, "presynaptic")]
                    * matrices[(lab, "postsynaptic")])
        matrices[(lab, "connection")] = m
        present[(lab, "connection")] = {
            (a, b) for a in TYPE_ORDER for b in TYPE_ORDER if m.loc[a, b] > 0}
        vals = m.to_numpy()[m.to_numpy() > 0]
        summary[f"{lab}/connection"] = {
            "filled_cells": int(len(vals)),
            "min": round(float(vals.min()), 3),
            "median": round(float(np.median(vals)), 3),
            "max": round(float(vals.max()), 3)}
    stack = np.stack([matrices[(lab, "connection")].to_numpy()
                      for lab in ORDER])
    conn_avg = stack.mean(axis=0)
    # The order matters: this is the mean of the PER-DATASET formula values,
    # NOT the formula applied to the averaged pre/post coverages. Record how
    # far the two orders diverge so the choice is visible in the manifest.
    mean_pre = np.stack([matrices[(lab, "presynaptic")].to_numpy()
                         for lab in ORDER]).mean(axis=0)
    mean_post = np.stack([matrices[(lab, "postsynaptic")].to_numpy()
                          for lab in ORDER]).mean(axis=0)
    alt = np.sqrt(mean_pre * mean_post)
    order_gap = np.abs(conn_avg - alt)
    conn_order = {
        "rule": "average = mean over volumes of sqrt(pre_v × post_v); NOT "
                "sqrt(mean(pre) × mean(post))",
        "cells_differing": int((order_gap > 1e-9).sum()),
        "max_abs_diff": round(float(order_gap.max()), 6),
    }
    conn_any = np.zeros_like(conn_avg, dtype=bool)
    for lab in ORDER:
        conn_any |= matrices[(lab, "connection")].to_numpy() > 0
    conn_avg = np.where(conn_any, conn_avg, 0.0)
    matrices[("average", "connection")] = pd.DataFrame(
        conn_avg, index=TYPE_ORDER, columns=TYPE_ORDER)
    present[("average", "connection")] = {
        (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
        if conn_any[TYPE_ORDER.index(a), TYPE_ORDER.index(b)]}
    vals = conn_avg[conn_any]
    log(f"[76]   connection average order: {conn_order['cells_differing']} "
        f"cells differ from sqrt(mean pre × mean post), max "
        f"{conn_order['max_abs_diff']:.3f} points")
    summary["average/connection"] = {
        "filled_cells": int(len(vals)),
        "min": round(float(vals.min()), 3),
        "median": round(float(np.median(vals)), 3),
        "max": round(float(vals.max()), 3)}

    # ---- mean bodyId pair weight per type-edge ------------------------------
    for lab in ORDER:
        g = pair_tables[lab].groupby(["type_pre", "type_post"]).agg(
            pairs=("weight", "size"), total=("weight", "sum"))
        m = pd.DataFrame(0.0, index=TYPE_ORDER, columns=TYPE_ORDER)
        for (a, b), r in g.iterrows():
            m.loc[a, b] = float(r["total"]) / float(r["pairs"])
        matrices[(lab, "strength")] = m
        present[(lab, "strength")] = set(g.index)
        if set(g.index) != present[(lab, "presynaptic")]:
            cs.fail(f"{lab}: strength cells != coverage cells")
        vals = np.array([m.loc[a, b] for a, b in g.index])
        summary[f"{lab}/strength"] = {
            "filled_cells": int(len(vals)),
            "min": round(float(vals.min()), 3),
            "median": round(float(np.median(vals)), 3),
            "max": round(float(vals.max()), 3)}
    strength_peak = max(
        float(matrices[(lab, "strength")].to_numpy().max()) for lab in ORDER)
    strength_domain = max(25.0, math.ceil(strength_peak / 25.0) * 25.0)
    avg = np.zeros((len(TYPE_ORDER), len(TYPE_ORDER)))
    any_present = np.zeros_like(avg, dtype=bool)
    for i, a in enumerate(TYPE_ORDER):
        for j, b in enumerate(TYPE_ORDER):
            vals = [float(matrices[(lab, "strength")].loc[a, b])
                    for lab in ORDER if (a, b) in present[(lab, "strength")]]
            if vals:
                avg[i, j] = sum(vals) / len(vals)
                any_present[i, j] = True
    matrices[("average", "strength")] = pd.DataFrame(
        avg, index=TYPE_ORDER, columns=TYPE_ORDER)
    present[("average", "strength")] = {
        (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
        if any_present[TYPE_ORDER.index(a), TYPE_ORDER.index(b)]}
    vals = avg[any_present]
    summary["average/strength"] = {
        "filled_cells": int(len(vals)),
        "min": round(float(vals.min()), 3),
        "median": round(float(np.median(vals)), 3),
        "max": round(float(vals.max()), 3)}

    side_word = {"presynaptic": "Presynaptic", "postsynaptic": "Postsynaptic"}
    for lab in ORDER:
        for side in ("presynaptic", "postsynaptic"):
            m = matrices[(lab, side)]
            edges = _edges(m)
            fill = {(a, b): "coverage" for a in TYPE_ORDER for b in TYPE_ORDER}
            label = f"{side_word[side]} coverage (%)"
            figures[f"{side}_{lab}"] = _render(
                f"clock_{side}_coverage_{lab}", edges, fill,
                {"coverage": ["#ffffff", THEME_HEX[lab]]},
                f"{label} — {lab} volume, white = no connection", label, log)

    for side in ("presynaptic", "postsynaptic"):
        m = matrices[("average", side)]
        edges = _edges(m)
        n_carry = (matrices[("FAFB", side)].gt(0).astype(int)
                   + matrices[("MCNS", side)].gt(0).astype(int)
                   + matrices[("BANC", side)].gt(0).astype(int))
        fill, values = {}, {}
        for a in TYPE_ORDER:
            for b in TYPE_ORDER:
                n = int(n_carry.loc[a, b])
                fill[(a, b)] = CLASS_OF_N[n] if n else "none"
                values[(a, b)] = float(m.loc[a, b])
        label = f"{side_word[side]} coverage (%)"
        page = _render(
            f"clock_{side}_coverage_average", edges, fill, CLASS_SCALE,
            f"{label} — mean of the three volumes; class = volumes carrying "
            f"the pair", label, log, fill_value=values)
        html = (be.PROJECT / page["html"]).read_text(encoding="utf-8")
        for cls in ("unique", "shared", "conserved", "none"):
            if f'"{cls}"' not in html:
                cs.fail(f"average page lacks class {cls!r}")
        figures[f"{side}_average"] = page

    # New metrics: per-volume pages ramp white -> the volume's hue; the
    # average pages use the conservation classes (how many volumes carry the
    # pair) with the shade = the mean over those volumes.
    metric_specs = (
        ("connection", "Connection coverage (%)",
         "sqrt(presynaptic × postsynaptic coverage)", (0.0, 100.0),
         "clock_connection_coverage_{lab}", False),
        ("strength", "Mean synapses per bodyId pair",
         "the volume's summed synapses / its connected bodyId pairs",
         (0.0, strength_domain), "clock_bodyid_pair_strength_{lab}", True),
    )
    for key, label, desc, rng, name_fmt, bare in metric_specs:
        for lab in ORDER:
            fill = {(a, b): key for a in TYPE_ORDER for b in TYPE_ORDER}
            figures[f"{key}_{lab}"] = _render(
                name_fmt.format(lab=lab), _edges(matrices[(lab, key)]), fill,
                {key: ["#ffffff", THEME_HEX[lab]]},
                f"{label} — {lab} volume; {desc}", label, log,
                fill_range=rng, integer_bare=bare)
        m = matrices[("average", key)]
        n_carry = np.zeros(m.shape, dtype=int)
        for lab in ORDER:
            n_carry += np.array([[1 if (a, b) in present[(lab, key)] else 0
                                  for b in TYPE_ORDER] for a in TYPE_ORDER])
        fill, values = {}, {}
        for a in TYPE_ORDER:
            for b in TYPE_ORDER:
                n = int(n_carry[TYPE_ORDER.index(a), TYPE_ORDER.index(b)])
                fill[(a, b)] = CLASS_OF_N[n] if n else "none"
                values[(a, b)] = float(m.loc[a, b])
        stem = ("clock_connection_coverage_average" if key == "connection"
                else "clock_bodyid_pair_strength_average")
        page = _render(
            stem, _edges(m), fill, CLASS_SCALE,
            f"{label} — mean over the volumes carrying the pair; class = "
            f"volumes carrying", label, log, fill_value=values,
            fill_range=rng, integer_bare=bare)
        html = (be.PROJECT / page["html"]).read_text(encoding="utf-8")
        for cls in ("unique", "shared", "conserved", "none"):
            if f'"{cls}"' not in html:
                cs.fail(f"{stem}: average page lacks class {cls!r}")
        figures[f"{key}_average"] = page

    # The average is the elementwise three-volume mean (absent volumes -> 0).
    for side in ("presynaptic", "postsynaptic"):
        manual = sum(matrices[(lab, side)].to_numpy() for lab in ORDER) / 3.0
        got = matrices[("average", side)].to_numpy()
        mask = np.array([[(a, b) in present[("average", side)]
                          for b in TYPE_ORDER] for a in TYPE_ORDER])
        if not np.allclose(manual[mask], got[mask]):
            cs.fail(f"{side}: the average is not the three-volume mean")

    # New-metric gates: sqrt definition, strength definition, both averages.
    for lab in ORDER:
        pre = matrices[(lab, "presynaptic")].to_numpy()
        post = matrices[(lab, "postsynaptic")].to_numpy()
        if not np.allclose(np.sqrt(pre * post),
                           matrices[(lab, "connection")].to_numpy()):
            cs.fail(f"{lab}: connection coverage is not sqrt(pre*post)")
        g = pair_tables[lab].groupby(["type_pre", "type_post"]).agg(
            pairs=("weight", "size"), total=("weight", "sum"))
        for (a, b), r in g.iterrows():
            want = float(r["total"]) / float(r["pairs"])
            if abs(float(matrices[(lab, "strength")].loc[a, b]) - want) > 1e-9:
                cs.fail(f"{lab}: pair strength is not total/pairs at {a}->{b}")
    for key in ("connection", "strength"):
        stack = np.stack([matrices[(lab, key)].to_numpy() for lab in ORDER])
        if key == "connection":
            expect_avg = stack.mean(axis=0)
        else:
            expect_avg = np.zeros_like(stack[0])
            for i in range(stack.shape[1]):
                for j in range(stack.shape[2]):
                    v = [stack[k, i, j] for k in range(len(ORDER))
                         if stack[k, i, j] > 0]
                    if v:
                        expect_avg[i, j] = sum(v) / len(v)
        if not np.allclose(expect_avg, matrices[("average", key)].to_numpy()):
            cs.fail(f"{key}: the average does not match its definition")

    # Fidelity (the user's 2026-10-20 requirement): each volume's connection
    # table must be the coverage cells PLUS exactly its autapse-only cells.
    ds_key = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
              "BANC": "banc_v888"}
    expect = {}
    for lab in ORDER:
        te = pd.read_csv(cs.TABLES
                         / f"01_baseline_network_{ds_key[lab]}_type_edges.csv")
        table = set(zip(te["type_pre"].astype(str),
                        te["type_post"].astype(str)))
        pairs = pd.read_csv(cs.TABLES
                            / f"15_bodyid_pair_edges_{DATASETS[lab]}.csv",
                            dtype={"bodyId_pre": str, "bodyId_post": str})
        every = set(zip(pairs["type_pre"], pairs["type_post"]))
        cross = pairs[pairs["bodyId_pre"] != pairs["bodyId_post"]]
        kept = set(zip(cross["type_pre"], cross["type_post"]))
        if every != table:
            cs.fail(f"{lab}: bodyId cells != its connection table "
                    f"(missing {sorted(table - every)[:3]}, extra "
                    f"{sorted(every - table)[:3]})")
        if present[(lab, "presynaptic")] != kept:
            cs.fail(f"{lab}: page cells != the distinct-neuron subset")
        dropped = every - kept
        if not all(a == b for a, b in dropped):
            cs.fail(f"{lab}: excluded a non-self cell: "
                    f"{sorted(dropped)[:3]}")
        expect[lab] = {"table": len(table), "page": len(kept),
                       "autapse_only": len(dropped)}
    log("[76]   per-dataset fidelity: " + "; ".join(
        f"{lab} table {v['table']} = page {v['page']} + "
        f"{v['autapse_only']} autapse-only" for lab, v in expect.items()))

    # The average's classes must match the Paths-basis conservation page on
    # every union cell (autapses excluded on both sides).
    union = pd.read_csv(cs.TABLES / "11_conservation_classes.csv")
    name = {0: "none", 1: "unique", 2: "shared", 3: "conserved"}
    mism = []
    for r in union.to_dict("records"):
        key = (r["source"], r["target"])
        n = sum(key in present[(lab, "presynaptic")] for lab in ORDER)
        if name[n] != r["class"]:
            mism.append((key, r["class"], name[n]))
    if mism:
        cs.fail(f"coverage classing disagrees with 11_conservation_classes.csv "
                f"on {len(mism)} cell(s), e.g. {mism[:5]}")
    log(f"[76]   classing matches the conservation page on all {len(union)} cells")

    manifest = {
        "script": "analysis/76_clock_coverage_heatmaps.py",
        "operation": "76 — per-volume and three-volume-average presynaptic / "
                     "postsynaptic bodyId coverage, connection coverage "
                     "sqrt(pre × post) and mean bodyId-pair strength of the "
                     "intra-clock type-edges, as vispath heatmap pages",
        "stamp": stamp,
        "rendered_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "inputs": [{"path": str((cs.TABLES / f'15_bodyid_pair_edges_{ab}.csv')
                                .relative_to(be.PROJECT)),
                    "sha256": cs.sha256(cs.TABLES
                                        / f"15_bodyid_pair_edges_{ab}.csv")}
                   for ab in DATASETS.values()],
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "definitions": {
            "presynaptic": "distinct bodyId_pre of the type pair / the source "
                           "type's roster size, per volume, x100",
            "postsynaptic": "distinct bodyId_post / the target type's roster "
                            "size, per volume, x100",
            "average": "elementwise mean over the three volumes; a volume "
                       "without the pair contributes 0; cells absent in all "
                       "three stay white/unlabelled",
            "absent": "no bodyId pair at the >=3 floor — white and unlabelled, "
                      "never a zero",
            "connection": "sqrt(presynaptic × postsynaptic coverage) per "
                          "type-edge, computed per volume; the average is the "
                          "elementwise mean OF THOSE PER-DATASET VALUES "
                          "(absent -> 0), NOT sqrt(mean pre × mean post), "
                          "classed by how many volumes carry the pair",
            "strength": "the volume's summed synapses / its connected bodyId "
                        "pairs per type-edge; the average is the mean over "
                        "the volumes carrying the pair (never zero-diluted), "
                        f"pinned 0-{strength_domain:g} across its four pages",
            "autapses": "EXCLUDED upstream — DROCAT's network query drops "
                        "bodyId self-edges by default (537bfc65; raw audit: "
                        "FAFB 0, male-CNS 122 none among the clock neurons, "
                        "BANC 119,504 with 174 among the clock pairs), so "
                        "74's tables carry none; BANC has 144 cells and the "
                        "average's class matches 11_conservation_classes.csv "
                        "on all 256",
        },
        "colouring": {
            "per_volume": "white -> that volume's brain-mesh hue (`04`), "
                          "pinned 0-100 %",
            "average": "follows clock_conservation_heatmap_heatmap.html: "
                       "class = volumes carrying the pair (Greys 1 / Greens 2 "
                       "/ Oranges 3, white none), 6-stop ramps pinned white at "
                       "0, shade inside the class = average coverage",
            "class_maps": CLASS_MAPS,
            "class_colors": CLASS_SCALE,
            "new_metrics": {"connection": "white -> the volume's brain-mesh "
                                         "hue per volume, 0-100 %; average "
                                         "in the conservation classes",
                            "strength": "white -> the volume's hue per "
                                        f"volume, 0-{strength_domain:g} "
                                        "synapses; average in the conservation "
                                        "classes (shade = mean over the "
                                        "carrying volumes)"},
            "strength_domain": [0.0, strength_domain],
            "connection_average_order": conn_order,
        },
        "class_check": {"against": "11_conservation_classes.csv",
                        "cells": 256, "mismatches": 0,
                        "rule": "autapses excluded on both sides"},
        "fidelity": expect,
        "raw_autapse_audit": {"FAFB": "0 rows at any weight",
                              "male-CNS": "122 rows, none among the clock "
                                          "population",
                              "BANC": "119,504 rows, 174 among the clock pairs",
                              "source": "cache/<ds>/connections.parquet"},
        "labels": "Show Values: one decimal, exactly 100 prints '100'; 0 is "
                  "seeded into the page's ignore list (DROCAT "
                  "cell_value_decimals / cell_value_ignore)",
        "figures": figures,
        "values": summary,
        "gates": ["label map re-pivots to its sources",
                  "every pair endpoint is in its volume's roster",
                  "every coverage lies in [0, 100]",
                  "the average equals the elementwise three-volume mean",
                  "the average page carries unique/shared/conserved/none",
                  "each volume's connection table = its coverage cells + "
                  "exactly its autapse-only cells (208/207/149 = page + 0/0/5)",
                  "the classing matches 11_conservation_classes.csv on all 256 "
                  "union cells",
                  "every page sets one-decimal labels and ignores zero",
                  "connection coverage == sqrt(presynaptic × postsynaptic) on "
                  "every cell; pair strength == summed synapses / pairs",
                  "the connection average is the mean of the per-dataset "
                  "sqrt(pre × post) values (absent -> 0), not sqrt(mean pre × "
                  "mean post); the strength average is the mean over the "
                  "volumes carrying the pair",
                  "every page written above 200 KB"],
    }
    (OUT / "coverage_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"[76] manifest: {(OUT / 'coverage_manifest.json').relative_to(be.PROJECT)}")

    def fmt(key):
        v = summary[key]
        return (f"{v['filled_cells']} cells, {v['min']:.1f} / {v['median']:.1f} / "
                f"{v['max']:.1f} (min / median / max %)")

    record_md = [
        f"# 76 — bodyId coverage heatmap pages  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Of each clock type's neurons, what share actually takes "
        "part in a given type-edge — as the sender (presynaptic coverage) or "
        "the receiver (postsynaptic coverage) — per volume and averaged over "
        "the three volumes?",
        "",
        "**Script.** `analysis/76_clock_coverage_heatmaps.py` — a read-only "
        "re-shape of `74`'s tracked bodyId pair tables against the LabelMapper "
        "rosters, drawn through vispath's heatmap API; no backend call.",
        "**Definitions.** Presynaptic coverage of cell A→B = distinct "
        "`bodyId_pre` in that pair / |A in the volume| × 100; postsynaptic = "
        "distinct `bodyId_post` / |B| × 100. The floor is `74`'s ≥3. The "
        "average is the elementwise mean over the three volumes, a volume "
        "without the pair contributing 0; cells absent in all three stay "
        "white. Absent is never drawn as 0.",
        "",
        "**Autapses excluded, with the raw data audited (user, 2026-10-20).** "
        "Coverage counts connections between DISTINCT neurons. The raw caches "
        "show why this is a like-for-like basis: FAFB has **0** autapse rows at "
        "any weight, male-CNS 122 (none among the clock population, so none at "
        "≥3), and BANC 119,504 (174 among its clock pairs, 6 of them l-LNv→"
        "l-LNv worth 204 synapses). Excluding them changes BANC alone: its "
        "five autapse-only self-cells (5th-LNv→5th-LNv, DN1pA→DN1pA, DN1pE→"
        "DN1pE, l-LNv→l-LNv, s-CPDN3E→s-CPDN3E) leave the pages, so BANC has "
        "**144** cells — its connection table of 149 minus exactly those five "
        "(gated: table = page + autapse-only cells). The average's classes then "
        "match the Paths-basis conservation page on all 256 cells (gated): "
        "l-LNv→l-LNv reads *shared* there and here.",
        "",
        "**Values (filled cells; min / median / max).** "
        f"FAFB pre — {fmt('FAFB/presynaptic')}; FAFB post — "
        f"{fmt('FAFB/postsynaptic')}; MCNS pre — {fmt('MCNS/presynaptic')}; "
        f"MCNS post — {fmt('MCNS/postsynaptic')}; BANC pre — "
        f"{fmt('BANC/presynaptic')}; BANC post — {fmt('BANC/postsynaptic')}; "
        f"average pre — {fmt('average/presynaptic')}; average post — "
        f"{fmt('average/postsynaptic')}; connection FAFB / MCNS / BANC / "
        f"average — {fmt('FAFB/connection')}; {fmt('MCNS/connection')}; "
        f"{fmt('BANC/connection')}; {fmt('average/connection')}; mean pair "
        f"strength — {fmt('FAFB/strength')}; {fmt('MCNS/strength')}; "
        f"{fmt('BANC/strength')}; {fmt('average/strength')}.",
        "",
        "**Colouring.** Each volume page ramps white → that volume's "
        "brain-mesh hue (`04`, imported), pinned 0–100 % so shades compare "
        "across volumes. The average follows "
        "`clock_conservation_heatmap_heatmap.html`: the fill class is how many "
        "volumes carry the pair (**Greys 1 / Greens 2 / Oranges 3**, white "
        "none) on the same sampled 6-stop ramps pinned white at 0, and the "
        "shade inside a class is the average coverage.",
        "",
        "**Labels (user, 2026-10-20).** Show Values prints one decimal, except "
        "exactly 100 which prints `100`; zero is seeded into the page's ignore "
        "list, so absent cells stay unlabelled (DROCAT `cell_value_decimals` / "
        "`cell_value_ignore`). Plate order on both axes, clustering off.",
        "",
        "**Two derived metrics (user, 2026-10-20).** "
        "**Connection coverage** = `sqrt(presynaptic × postsynaptic coverage)` "
        "per type-edge — high only when BOTH sides of the type pair are "
        "engaged. Per volume it ramps white → the volume's hue on 0–100 %; its "
        "average is the elementwise three-volume mean OF THE PER-DATASET "
        "FORMULA VALUES — not the formula applied to the averaged pre/post "
        f"coverages (the two orders differ on {conn_order['cells_differing']} "
        f"of 256 cells, up to {conn_order['max_abs_diff']:.2f} points) — in "
        "the conservation classes. **Mean bodyId-pair "
        "strength** = the volume's summed synapses / its connected bodyId "
        "pairs, a neuron-pair's average mass (not the type-edge total). Per "
        f"volume it ramps white → the volume's hue on a shared 0–"
        f"{strength_domain:g} synapse domain; its average is the mean over the "
        "volumes that carry the pair — a missing volume is not a 0-synapse "
        "pair, so it is never zero-diluted — classed by how many volumes carry "
        "it.",
        "",
        "**Deliverables.** `data/clock-network/figures/coverage/`: sixteen "
        "vispath HTML pages — presynaptic, postsynaptic, connection coverage "
        "and mean bodyId-pair strength, each for FAFB/male-CNS/BANC plus the "
        "three-volume average "
        "(`clock_{presynaptic,postsynaptic,connection}_coverage_*` and "
        "`clock_bodyid_pair_strength_*`, all `_heatmap.html`) — and "
        "`coverage_manifest.json` with the input digests, the definitions, the "
        "class ramps and the per-page values. The matplotlib PNG/SVG of v1 are "
        "retired.",
        "",
        "**Basis.** The coverage is Network-tab bodyId data (`74`). The "
        "conservation heatmap's cell weights are Paths-basis (`64`); its "
        "colouring is reused here, its values are not. With autapses excluded "
        "on both sides the class agrees on all 256 cells (gated), and each "
        "volume's connection table equals its coverage cells plus exactly its "
        "autapse-only cells.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-coverage-heatmaps-{stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[76] record: {record}")
    log("[76] ALL GATES GREEN")


if __name__ == "__main__":
    main()
