#!/usr/bin/env python
"""138 — 31-type direct external I/O (the mirror of 108).

Question
    Which non-clock types send a direct connection to, or receive one from,
    each of the 31 clock labels in all three volumes?

How
    `108`'s cache scan and renderer, pointed at the 31-type label map, order
    and deliverable folder. Its record is captured and replaced by a 31-type
    one because its own prose states the 21-type counts.

Inputs   DROCAT connection caches; the 31-type label map.
Outputs  `data/clock-network-31types/tables/20_direct_io_*`;
         `data/clock-network-31types/figures/clock_io_{input,output}_heatmap.html`
         and the four I/O networks.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_31types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m108", Path(__file__).with_name("108_clock_direct_io.py"))
m108 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m108)


def main():
    ap = argparse.ArgumentParser(description="138 31-type direct I/O")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[138] 31-type direct I/O — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 31:
        cs.fail(f"label map has {len(labels)} labels")

    m108.cs = cs
    m108.TABLES = cs.TABLES
    m108.FIGURES = cs.DELIVERABLE / "figures"
    m108.CLOCK = set(labels)
    m108.TYPE_ORDER = labels
    pal = pd.read_csv(cs.VALIDATED / "type31_palette.csv", dtype=str)
    colour = dict(zip(pal["type31"], pal["hex"]))
    if set(colour) != set(labels):
        cs.fail("type31_palette.csv does not cover the 31 labels")
    m108.m86.clock_color_map = lambda: {t: colour[t] for t in labels}

    topic = f"{be.PRODUCER}-clock-network-31types-direct-io-{args.stamp}"
    orig_new_record = be.new_record
    record_dir = orig_new_record(topic)
    be.new_record = lambda _topic: record_dir
    try:
        m108.main()
    finally:
        be.new_record = orig_new_record

    man_path = record_dir / "run_manifest.json"
    if not man_path.is_file():
        cs.fail(f"108 did not write {man_path}")
    man = json.loads(man_path.read_text(encoding="utf-8"))
    man["script"] = "analysis/138_clock_31types_direct_io.py"
    man["support"] = "analysis/_clock_network_31types_support.py + " \
                     "analysis/108_clock_direct_io.py (main reused)"
    man["operation"] = ("138 — the 31-type mirror of 108: conserved direct "
                        "non-clock inputs to / outputs from the 31 clock "
                        "labels at >1 % adjusted ratio")
    man["stamp"] = args.stamp
    man["label_map"] = {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                        "sha256": cs.sha256(cs.LABEL_MAP),
                        "population": counts}
    man_path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    cons = pd.read_csv(cs.TABLES / "20_direct_io_conserved.csv")
    shared = pd.read_csv(cs.TABLES / "20_direct_io_shared_fafb_mcns.csv")
    c = man["counts"]
    figs = sorted(p.name for p in
                  (cs.DELIVERABLE / "figures").glob("clock_io_*"))
    record_md = [
        f"# 138 — 31-type direct I/O  ({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** Which non-clock types connect directly to or from each "
        "of the 31 clock labels in all three volumes, and which of those "
        "partners are shared by FAFB and male-CNS?",
        "",
        "**Method.** `108`'s cache scan (≥3 synapses per bodyId pair, type "
        "level, >1 % adjusted-ratio gate) and its renderer, pointed at the "
        "31-type label map, order and palette. The clock-clock conservation "
        "check against `11_conservation_classes.csv` runs inside `108` and "
        f"passes at **{c['clock_clock_validation']}** conserved edges.",
        "",
        f"**Counts.** >1 % conserved I/O edges **{c['conserved_edges']}** "
        f"({c['input_edges']} inputs / {c['output_edges']} outputs) over "
        f"**{c['partners']}** partners ({c['input_partners']} in / "
        f"{c['output_partners']} out); no-ratio-gate "
        f"**{c['conserved_edges_no_ratio_gate']}**; FAFB∧MCNS shared "
        f"**{len(shared)}**. Labels with no >1 % output: "
        + ", ".join(c["missing_output_types"]) + ".",
        "",
        "**Figures.** " + ", ".join(f"`{f}`" for f in figs) + ".",
        "",
        "**Outputs.** `data/clock-network-31types/tables/20_direct_io_*` "
        "(edges, conserved, shared, summary) and the six I/O pages in "
        "`data/clock-network-31types/figures/`.",
    ]
    (record_dir / "record.md").write_text("\n".join(record_md) + "\n",
                                          encoding="utf-8")
    log(f"[138] record: {record_dir}")
    log("[138] ALL GATES GREEN")


if __name__ == "__main__":
    main()
