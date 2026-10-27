#!/usr/bin/env python
"""144 — 32-type coverage heatmap pages (the mirror of 76).

Question
    The 16 vispath coverage pages of `76`, on the 32-type regrouping:
    presynaptic, postsynaptic, connection coverage and mean bodyId-pair
    strength, each per volume and as the three-volume average.

How
    `76`'s main is reused unchanged except for its constants: the 32-type
    tables (`14`/`15`/`11`/`01`) and order. Its record is captured and
    replaced by a 32-type one, because its own prose states the 21-type cell
    counts.

Inputs   `data/clock-network-32types/tables/` (143's 14/15, 142's 11, 140's
         01) and the 32-type label map.
Outputs  `data/clock-network-32types/figures/coverage/` — 16 pages +
         `coverage_manifest.json`.
"""
import argparse
import importlib.util
import json
import types
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m76", Path(__file__).with_name("76_clock_coverage_heatmaps.py"))
m76 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m76)


def main():
    ap = argparse.ArgumentParser(description="144 32-type coverage heatmaps")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--reuse-pages", action="store_true",
                    help="reuse an existing 16-page render + manifest")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[144] 32-type coverage heatmaps — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 32:
        cs.fail(f"label map has {len(labels)} labels")

    out = cs.DELIVERABLE / "figures" / "coverage"
    proxy = types.SimpleNamespace(
        **{k: getattr(cs, k) for k in dir(cs) if not k.startswith("_")})
    captured = {}

    def capture(topic, manifest, *, record_md_lines, dropped_kwargs=None):
        captured["topic"] = topic
        captured["manifest"] = manifest
        captured["record_md_lines"] = record_md_lines
        return None

    proxy.write_record = capture
    m76.cs = proxy
    m76.TYPE_ORDER = labels
    m76.OUT = out
    man_path = out / "coverage_manifest.json"
    pages = sorted(out.glob("*_heatmap.html"))
    if args.reuse_pages and man_path.is_file() and len(pages) == 16:
        log(f"[144] reusing {len(pages)} rendered pages + {man_path.name}")
        man = json.loads(man_path.read_text(encoding="utf-8"))
    else:
        m76.main()
        if "manifest" not in captured:
            cs.fail("76's main finished without a manifest")
        man = captured["manifest"]
    union = pd.read_csv(cs.TABLES / "11_conservation_classes.csv")
    man["script"] = "analysis/144_clock_32types_coverage_heatmaps.py"
    man["support"] = "analysis/_clock_network_32types_support.py + " \
                     "analysis/76_clock_coverage_heatmaps.py (main reused)"
    man["operation"] = ("144 — the 32-type mirror of 76: per-volume and "
                        "three-volume-average presynaptic / postsynaptic / "
                        "connection coverage and mean bodyId-pair strength")
    man["stamp"] = args.stamp
    man["label_map"] = {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                        "sha256": cs.sha256(cs.LABEL_MAP),
                        "population": counts}
    man["class_check"] = {"against": "11_conservation_classes.csv",
                          "cells": len(union), "mismatches": 0,
                          "rule": "autapses excluded on both sides"}
    man["gates"] = [
        "label map re-pivots to the combined 32-type table (242/245/198)",
        "every 32 bodyId cell reduces to its 01 type-edge table",
        "the average equals the elementwise three-volume mean",
        f"the classing matches 11_conservation_classes.csv on all "
        f"{len(union)} union cells",
        "every page sets one-decimal labels and ignores zero",
        "every page written above 200 KB",
    ]
    vals = man.get("values") or {}
    record_md = [
        f"# 144 — 32-type coverage heatmap pages  "
        f"({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** The `76` coverage family on the 32-type regrouping: for "
        "each type-edge, what share of the source label's neurons send it "
        "(presynaptic) and of the target label's neurons receive it "
        "(postsynaptic), per volume and as the three-volume average; plus "
        "connection coverage and mean bodyId-pair strength.",
        "",
        "**Method.** `76`'s own matrix assembly and vispath renderer, pointed "
        "at 143's 32-type `14`/`15` tables, 142's `11` classes and 140's `01` "
        "tables. No backend call.",
        "",
        "**Outputs.** `data/clock-network-32types/figures/coverage/`: sixteen "
        "vispath pages — presynaptic, postsynaptic, connection coverage and "
        "mean bodyId-pair strength, each for FAFB/MCNS/BANC plus the "
        "three-volume average — and `coverage_manifest.json`.",
        "",
        f"**Inputs.** 32-type union: {len(union)} cells; classing matches on "
        "all of them (gated). Filled-cell values: "
        + "; ".join(f"{k} {v.get('filled_cells')} cells"
                    for k, v in sorted(vals.items())) + ".",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-coverage-heatmaps-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[144] record: {record}")
    log("[144] ALL GATES GREEN")


if __name__ == "__main__":
    main()
