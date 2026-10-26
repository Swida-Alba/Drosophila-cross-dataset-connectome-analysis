#!/usr/bin/env python
"""139 — the three 31-type conserved matrices (mirror of 66's conserved set).

Question
    The 31-type counterparts of `66`'s conservation-class page, dataset-mixer
    page and conserved-in-3 transmitter page.

How
    `66`'s page functions are imported and driven with the 31-type tables and
    order. Its `_classes_table` is replaced by a reader of 133's 31-type
    `11_conservation_classes.csv` that validates the presence columns against
    the three 31-type `01` edge tables before use.

Inputs   `data/clock-network-31types/tables/01_*`, `11_*`, `07_nt_*`.
Outputs  `data/clock-network-31types/figures/clock_conservation_heatmap_heatmap.html`,
         `clock_conservation_colormixer_heatmap.html`,
         `clock_transmitter_heatmap.html`.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_31types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m66", Path(__file__).with_name("66_clock_conservation_heatmap.py"))
m66 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m66)

STEMS = [("flywire_FAFB_v783", "fafb"), ("male-cns_v1_0", "mcns"),
         ("banc_v888", "banc")]


def classes_table(log):
    """133's 31-type class table, validated against the three 01 tables."""
    d = pd.read_csv(m66.TABLES / "11_conservation_classes.csv")
    pres = {}
    for stem, key in STEMS:
        t = pd.read_csv(m66.TABLES / f"01_baseline_network_{stem}_type_edges.csv",
                        dtype={"type_pre": str, "type_post": str})
        pres[key] = set(zip(t["type_pre"], t["type_post"]))
    for key in ("fafb", "mcns", "banc"):
        got = set(zip(d.loc[d[f"{key}_present"] == 1, "source"],
                      d.loc[d[f"{key}_present"] == 1, "target"]))
        if got != pres[key]:
            cs.fail(f"11_conservation_classes: {key} presence != its 01 table")
        missing = set(zip(d["source"], d["target"])) - set().union(*pres.values())
        if missing:
            cs.fail(f"11_conservation_classes: {len(missing)} edges carried by "
                    f"no volume, e.g. {sorted(missing)[:3]}")
    expect = pd.Series([sum(p in pres[k] for k in pres)
                        for p in zip(d["source"], d["target"])])
    if not (expect == d["n_datasets"]).all():
        cs.fail("11_conservation_classes: n_datasets disagrees with 01 presence")
    log(f"[139] class table: {len(d)} union edges, presence matches 01")
    return d, "data/clock-network-31types/tables/11_conservation_classes.csv"


def main():
    ap = argparse.ArgumentParser(description="139 31-type conserved matrices")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[139] 31-type conserved matrices — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 31:
        cs.fail(f"label map has {len(labels)} labels")

    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = cs.DELIVERABLE / "figures"
    m66.TYPE_ORDER = labels
    m66._classes_table = classes_table
    m66.FIGURES.mkdir(parents=True, exist_ok=True)

    edges_c, fill_c, val_c, classes_src, dcls = m66._conservation_page(log)
    if len(fill_c) != 31 * 31:
        cs.fail(f"{len(fill_c)} cells classed, expected 961")
    figures = {}
    figures["conservation"] = m66.render(
        edges_c, fill_c, {}, m66.CLASS_SCALE, "clock_conservation_heatmap", log,
        fill_label=m66.CLASS_LABEL, fill_value=val_c,
        fill_range=m66.CLASS_RANGE)
    figures["colormixer"] = m66._colormixer_page(log)
    figures["transmitter"], nt_tally, nt_outlined = m66._transmitter_page(log)

    tally = dcls["class"].value_counts().to_dict()
    man = {
        "script": "analysis/139_clock_31types_conserved_matrices.py",
        "support": "analysis/_clock_network_31types_support.py + "
                   "analysis/66_clock_conservation_heatmap.py (page "
                   "functions imported)",
        "operation": "139 — the 31-type conservation-class, dataset-mixer and "
                     "conserved-in-3 transmitter matrices",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "inputs": {"classes": classes_src,
                   "nt": [str((cs.TABLES / f"07_nt_per_type_edge_{s}.csv")
                              .relative_to(be.PROJECT)) for s, _ in STEMS]},
        "figures": figures,
        "counts": {"union_edges": len(edges_c),
                   "unique": int(tally.get("unique", 0)),
                   "shared": int(tally.get("shared", 0)),
                   "conserved": int(tally.get("conserved", 0)),
                   "empty_cells": len(fill_c) - len(edges_c),
                   "transmitter_classes": nt_tally,
                   "transmitter_outlined": nt_outlined,
                   "domain": list(m66.CLASS_RANGE),
                   "saturated_cells": "weights above 800 saturate at the "
                                      "ramp's dark end (the same 0-800 "
                                      "domain as the 21-type pages)"},
        "gates": [
            "label map re-pivots to the combined 31-type table (242/245/198)",
            "11's presence columns equal the three 01 edge sets",
            "all 961 ordered pairs classed",
            "every conserved edge resolves in all three 07 tables",
            "each emitted HTML carries cellStyleFields, its classes and "
            "fill label",
        ],
    }
    record_md = [
        f"# 139 — 31-type conserved matrices  ({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** The `66` conservation family on the 31-type regrouping: "
        "which pairs one / two / three volumes carry, how the three dataset "
        "hues mix on that membership, and which transmitter at least two "
        "datasets agree on for the conserved-in-3 edges.",
        "",
        "**Method.** `66`'s own page functions, driven with 133's `11`, 131's "
        "`01` and 132's `07` tables and the 31-type plate order. The class "
        "table is validated against the three `01` edge sets before rendering.",
        "",
        f"**Conservation page.** Union **{len(edges_c)}** edges: unique "
        f"**{tally.get('unique', 0)}**, shared **{tally.get('shared', 0)}**, "
        f"conserved in 3 **{tally.get('conserved', 0)}**; "
        f"**{len(fill_c) - len(edges_c)}** of the 961 pairs carried by nobody.",
        "",
        "**Transmitter page.** "
        + ", ".join(f"{k} {v}" for k, v in sorted(nt_tally.items()))
        + f"; **{nt_outlined}** cells outlined because exactly two datasets "
          "agree.",
        "",
        "**Outputs.** `clock_conservation_heatmap_heatmap.html`, "
        "`clock_conservation_colormixer_heatmap.html`, "
        "`clock_transmitter_heatmap.html` in "
        "`data/clock-network-31types/figures/`; the shared 0–800 synapse "
        "domain is kept, so weights above 800 saturate as on the 21-type "
        "pages.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-31types-conserved-matrices-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[139] record: {record}")
    log("[139] ALL GATES GREEN")


if __name__ == "__main__":
    main()
