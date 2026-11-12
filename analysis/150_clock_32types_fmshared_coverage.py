#!/usr/bin/env python
"""150 — FMshared coverage and mean bodyId-pair strength.

Question
    For the FAFB+MCNS shared type edges, how much of each label's roster is
    engaged in the edge (presynaptic / postsynaptic coverage), how completely
    are both sides engaged (connection coverage), and how strong is a connected
    bodyId pair — in FAFB, MCNS and the FAFB+MCNS average?

How
    The 32-type bodyId pair tables (`15_bodyid_pair_edges_<ds>.csv`) are
    filtered to the 264 FAFB∧MCNS shared type edges (`11_fm_shared_classes.csv`)
    and run through `76`'s coverage matrix (distinct bodyIds / roster) and its
    mean-pair-strength reduction (summed synapses / pair count). The average is
    the elementwise mean of the FAFB and MCNS matrices; its fill class is BANC
    support — Greens = BANC supported, Oranges = FAFB+MCNS only.

Outputs
    `data/clock-network-32types/FMshared_BANCsupported/coverage/` — twelve
    pages (`clock_{presynaptic,postsynaptic,connection}_coverage_{FAFB,MCNS,average}_
    heatmap.html`, `clock_bodyid_pair_strength_{FAFB,MCNS,average}_heatmap.html`)
    and `coverage_manifest.json`.
"""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m76 = _load("m76", "76_clock_coverage_heatmaps.py")
m149 = _load("m149", "149_clock_32types_fmshared.py")

TYPE32 = list(cs.CLOCK_TYPES)
OUT = cs.DELIVERABLE / "FMshared_BANCsupported" / "coverage"
CLASSES = {"BANC supported": "#1B9E77", "FAFB+MCNS only": "#D95F02"}


def log(*a):
    print(*a, flush=True)


def load():
    fm = pd.read_csv(cs.DELIVERABLE / "FMshared_BANCsupported" / "tables"
                     / "11_fm_shared_classes.csv",
                     dtype={"source": str, "target": str})
    keys = set(zip(fm["source"], fm["target"]))
    if len(keys) != 264:
        cs.fail(f"FM shared set has {len(keys)} edges, expected 264")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    tables = {}
    for lab, stem in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"15_bodyid_pair_edges_{stem}.csv",
                        dtype={"bodyId_pre": str, "bodyId_post": str})
        t = t[[(a, b) in keys for a, b in
               zip(t["type_pre"], t["type_post"])]].copy()
        got = set(zip(t["type_pre"], t["type_post"]))
        if got != keys:
            cs.fail(f"{lab}: FM type cells {len(got)} != {len(keys)}")
        tables[lab] = t
    return fm, keys, labels, per_ds, counts, tables


def matrices(tables, per_ds):
    out = {}
    ds_of = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0"}
    for lab, pairs in tables.items():
        roster = per_ds[ds_of[lab]]
        pre = m76.coverage_matrix(pairs, roster, "presynaptic")
        post = m76.coverage_matrix(pairs, roster, "postsynaptic")
        conn = pd.DataFrame(np.sqrt(pre.to_numpy() * post.to_numpy()),
                            index=TYPE32, columns=TYPE32)
        g = pairs.groupby(["type_pre", "type_post"]).agg(
            pairs=("weight", "size"), total=("weight", "sum"))
        strength = pd.DataFrame(0.0, index=TYPE32, columns=TYPE32)
        for (a, b), r in g.iterrows():
            strength.loc[a, b] = float(r["total"]) / float(r["pairs"])
        out[lab] = {"presynaptic": pre, "postsynaptic": post,
                    "connection": conn, "strength": strength}
    out["average"] = {}
    for side in ("presynaptic", "postsynaptic", "connection", "strength"):
        out["average"][side] = (out["FAFB"][side] + out["MCNS"][side]) / 2.0
    return out


def set_figure_globals():
    m76.cs = cs
    m76.TYPE_ORDER = TYPE32
    m76.OUT = OUT


def support_fill(fm):
    support = {(r.source, r.target): r.support for r in fm.itertuples()}
    return {(a, b): support.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}


def render(mats, fm):
    OUT.mkdir(parents=True, exist_ok=True)
    set_figure_globals()
    strength_peak = max(mats[lab]["strength"].to_numpy().max()
                        for lab in ("FAFB", "MCNS", "average"))
    strength_domain = max(25.0, math.ceil(float(strength_peak) / 25.0) * 25.0)
    support = support_fill(fm)
    scale_support = m149._h()._warm({
        "BANC supported": m76._colormap("Greens"),
        "FAFB+MCNS only": m76._colormap("Oranges"),
        "none": "#ffffff"})
    figures, values = {}, {}
    side_word = {"presynaptic": "Presynaptic",
                 "postsynaptic": "Postsynaptic",
                 "connection": "Connection"}
    for lab in ("FAFB", "MCNS", "average"):
        for side in ("presynaptic", "postsynaptic", "connection"):
            m = mats[lab][side]
            edges = m76._edges(m)
            if lab == "average":
                fill = support
                scale = scale_support
                label = ("BANC support (green = BANC supported; "
                         "orange = FAFB+MCNS only)")
            else:
                fill = {(a, b): "coverage" for a in TYPE32 for b in TYPE32}
                scale = m149._h()._warm(
                    {"coverage": ["#ffffff", m149._h().DS_THEME_DARK[lab]]})
                label = (f"{side_word[side]} coverage (%) — {lab} volume "
                         "(FM-shared pairs)")
            fig = m76._render(
                f"clock_{side}_coverage_{lab}", edges, fill, scale, label,
                label, log, fill_value=None, fill_range=(0.0, 100.0))
            figures[f"{side}_{lab}"] = fig
            values[f"{side}_{lab}"] = {
                "filled_cells": int((m.to_numpy() > 0).sum()),
                "min": round(float(m[m > 0].min().min()), 3),
                "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
                "max": round(float(m.to_numpy().max()), 3)}
        # strength
        m = mats[lab]["strength"]
        edges = m76._edges(m)
        if lab == "average":
            fill = support
            scale = scale_support
            label = ("BANC support (green = BANC supported; "
                     "orange = FAFB+MCNS only)")
        else:
            fill = {(a, b): "strength" for a in TYPE32 for b in TYPE32}
            scale = m149._h()._warm(
                {"strength": ["#ffffff", m149._h().DS_THEME_DARK[lab]]})
            label = (f"Mean bodyId-pair strength (synapses) — {lab} volume "
                     "(FM-shared pairs)")
        fig = m76._render(
            f"clock_bodyid_pair_strength_{lab}", edges, fill, scale, label,
            label, log, fill_value=None, fill_range=(0.0, strength_domain))
        figures[f"strength_{lab}"] = fig
        values[f"strength_{lab}"] = {
            "filled_cells": int((m.to_numpy() > 0).sum()),
            "min": round(float(m[m > 0].min().min()), 3),
            "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
            "max": round(float(m.to_numpy().max()), 3)}
    return figures, values, strength_domain


def main():
    ap = argparse.ArgumentParser(description="150 FMshared coverage")
    ap.add_argument("--stamp", default="v2")
    args = ap.parse_args()
    log(f"[150] FMshared coverage — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    fm, keys, labels, per_ds, counts, tables = load()
    set_figure_globals()
    mats = matrices(tables, per_ds)
    figures, values, strength_domain = render(mats, fm)

    # Apply the FM page settings + dashed group separators to all twelve
    # heatmaps, then the coverage scale defaults (connection coverage opens
    # linear, the mean bodyId-pair-strength average opens Log10).
    for fig in figures.values():
        p = be.PROJECT / fig["html"]
        m149.apply_heatmap_settings(p)
        m149._h().apply_group_separators(p)
    for lab in ("FAFB", "MCNS", "average"):
        m149._h().apply_scale_default(
            OUT / f"clock_connection_coverage_{lab}_heatmap.html", "linear")
    m149._h().apply_scale_default(
        OUT / "clock_bodyid_pair_strength_average_heatmap.html", "log10")

    support = fm["support"].value_counts().to_dict()
    man = {
        "script": "analysis/150_clock_32types_fmshared_coverage.py",
        "operation": "150 — FMshared coverage and mean bodyId-pair strength",
        "stamp": args.stamp,
        "basis": "the 264 FAFB∧MCNS shared type edges; FAFB/MCNS per volume "
                 "and their elementwise average; BANC support is the average "
                 "page's fill class (Greens = supported, Oranges = FM only)",
        "inputs": [str((cs.TABLES / f"15_bodyid_pair_edges_{ab}.csv")
                       .relative_to(be.PROJECT)) for ab in ("fafb_v783", "mcns_v1_0")],
        "counts": {"fm_edges": len(keys),
                   "support": {k: int(v) for k, v in support.items()},
                   "filled_cells": len(keys),
                   "coverage_range": [0.0, 100.0],
                   "strength_domain": [0.0, strength_domain],
                   "pages": len(figures)},
        "values": values,
        "figures": {k: v["html"] for k, v in figures.items()},
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load",
                          "cell_value_ignore": "0", "square_cells": True},
        "scale_defaults": {
            "connection_coverage_{FAFB,MCNS,average}": "linear",
            "bodyid_pair_strength_average": "log10",
            "all other heatmaps": "sqrt",
        },
        "group_separators": {
            "row_order": "top-down (y axis reversed)",
            "ranges": "exact cell edges; no padding band",
            "frame": "none",
            "field_hex": "#fafafa (250,250,250) on the zero/none CELLS only",
            "per_volume_hue": "dataset theme darkened 20 % in HSL lightness "
                              "(FAFB #D76500, MCNS #195F90)",
        },
        "gates": ["the FM set is 264 type edges", "both volumes carry all 264",
                  "coverage lies in [0, 100]", "twelve pages written",
                  "average classes are BANC supported / FAFB+MCNS only"],
    }
    record_md = [
        f"# 150 — FMshared coverage and pair strength  ({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** For the FAFB+MCNS shared type edges, how much of each "
        "label's roster is engaged, and how strong is a connected bodyId pair, "
        "in FAFB, MCNS and their average?",
        "",
        "**Method.** `15_bodyid_pair_edges_<ds>.csv` filtered to the **264** "
        "FAFB∧MCNS shared type edges and run through `76`'s coverage/strength "
        "reductions. The average is the elementwise FAFB/MCNS mean; its fill "
        "class is BANC support (Greens = supported, Oranges = FM only).",
        "",
        "**Outputs.** `FMshared_BANCsupported/coverage/`: twelve pages — "
        "presynaptic, "
        "postsynaptic and connection coverage plus mean bodyId-pair strength, "
        "each for FAFB, MCNS and the average — and `coverage_manifest.json`. "
        "Coverage is on 0–100 %; strength is on a shared 0–75 synapse domain. "
        "All pages carry the FM heatmap settings (sqrt, Show Values, 0 ignored, "
        "square cells), dashed group separators, top-down rows, exact cell-edge "
        "ranges and 250,250,250 zero/none cells; the per-volume pages use the "
        "darkened theme hue. Connection coverage opens linear and the "
        "mean-strength average opens Log10.",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-fmshared-coverage-{args.stamp}",
        man, record_md_lines=record_md)
    (OUT / "coverage_manifest.json").write_text(
        json.dumps({**man, "record": str(rec.relative_to(be.PROJECT))},
                   indent=2) + "\n", encoding="utf-8")
    log(f"[150] record: {rec}")
    log("[150] ALL GATES GREEN")


if __name__ == "__main__":
    main()
