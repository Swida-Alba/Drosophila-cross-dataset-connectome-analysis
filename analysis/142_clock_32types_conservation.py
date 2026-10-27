#!/usr/bin/env python
"""142 — 32-type conservation classes from the three per-volume edge tables.

Question
    Which 32-type directed clock pairs does each volume carry at the >=3
    floor, and how many of the three volumes carry each pair?

How
    The 21-type class table (`11_conservation_classes.csv`) is the union of
    64's all-three standard run with one class per edge. Its presence columns
    are exactly the per-volume type-edge sets, so the same table can be built
    from 63's three `01_baseline_network_*` tables without another backend
    run. That identity is GATED here: the builder reproduces the tracked
    21-type `11` from the tracked 21-type `01` tables, cell for cell, before
    it is allowed to write the 32-type counterpart.

Inputs   `data/clock-network/tables/01_baseline_network_*` (21, the gate)
         and `data/clock-network-32types/tables/01_baseline_network_*` (32).
Outputs  `data/clock-network-32types/tables/11_conservation_classes.csv`.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

STEMS = [("flywire_FAFB_v783", "fafb"), ("male-cns_v1_0", "mcns"),
         ("banc_v888", "banc")]
COLS = ["edge_key", "source", "target", "class", "n_datasets",
        "fafb_present", "mcns_present", "banc_present",
        "fafb_weight", "mcns_weight", "banc_weight", "weight"]


def build(tables: Path, log) -> pd.DataFrame:
    edges = {}
    for stem, key in STEMS:
        d = pd.read_csv(tables / f"01_baseline_network_{stem}_type_edges.csv",
                        dtype={"type_pre": str, "type_post": str})
        edges[key] = {(r.type_pre, r.type_post): float(r.weight)
                      for r in d.itertuples()}
    keys = sorted(set().union(*[set(v) for v in edges.values()]))
    rows = []
    for a, b in keys:
        present = {k: int((a, b) in edges[k]) for k in edges}
        n = sum(present.values())
        ws = {k: edges[k].get((a, b), 0.0) for k in edges}
        rows.append({
            "edge_key": f"{a} -> {b}", "source": a, "target": b,
            "class": {1: "unique", 2: "shared", 3: "conserved"}[n],
            "n_datasets": n,
            "fafb_present": present["fafb"],
            "mcns_present": present["mcns"],
            "banc_present": present["banc"],
            "fafb_weight": ws["fafb"], "mcns_weight": ws["mcns"],
            "banc_weight": ws["banc"],
            "weight": sum(ws[k] * present[k] for k in edges) / n})
    out = pd.DataFrame(rows, columns=COLS)
    tally = out["class"].value_counts()
    log(f"[142] {tables}: {len(out)} union edges ("
        + ", ".join(f"{k} {tally.get(k, 0)}"
                    for k in ("unique", "shared", "conserved")) + ")")
    return out


def gate_21(log) -> None:
    """The derivation must reproduce the tracked 21-type class table."""
    built = build(be.PROJECT / "data" / "clock-network" / "tables", log)
    ref = pd.read_csv(be.PROJECT / "data" / "clock-network" / "tables"
                      / "11_conservation_classes.csv")
    a = built.set_index("edge_key").sort_index()
    b = ref.set_index("edge_key").sort_index()
    if list(a.index) != list(b.index):
        cs.fail(f"21-type gate: edge sets differ "
                f"(built {len(a)} vs tracked {len(b)})")
    for col in ("source", "target", "class", "n_datasets", "fafb_present",
                "mcns_present", "banc_present"):
        if not a[col].astype(str).equals(b[col].astype(str)):
            cs.fail(f"21-type gate: column {col!r} differs from the tracked 11")
    for col in ("fafb_weight", "mcns_weight", "banc_weight", "weight"):
        if (a[col].astype(float) - b[col].astype(float)).abs().max() > 1e-9:
            cs.fail(f"21-type gate: column {col!r} differs from the tracked 11")
    log(f"[142] gate OK: the 21-type derivation reproduces tracked 11 "
        f"({len(ref)} edges) exactly")


def main():
    ap = argparse.ArgumentParser(description="142 32-type conservation classes")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[142] 32-type conservation classes — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 32:
        cs.fail(f"label map has {len(labels)} labels, expected 32")
    gate_21(log)
    cs.ensure_dirs()
    out = build(cs.TABLES, log)
    if out.empty or len(out) > 32 * 32:
        cs.fail(f"32-type union has {len(out)} edges")
    bad = (set(out["source"]) | set(out["target"])) - set(labels)
    if bad:
        cs.fail(f"endpoints outside the 32 labels: {sorted(bad)[:5]}")
    path = cs.write_deliverable("11_conservation_classes.csv", out)
    log(f"[142] wrote {path.relative_to(be.PROJECT)}")

    tally = out["class"].value_counts()
    manifest = {
        "script": "analysis/142_clock_32types_conservation.py",
        "support": "analysis/_clock_network_32types_support.py",
        "operation": "142 — 32-type conservation classes derived from the "
                     "three 01 baseline tables; the 21-type derivation is "
                     "gated against the tracked 11_conservation_classes.csv",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "inputs": [str((cs.TABLES / f"01_baseline_network_{s}_type_edges.csv")
                       .relative_to(be.PROJECT)) for s, _ in STEMS],
        "counts": {"union_edges": len(out),
                   "unique": int(tally.get("unique", 0)),
                   "shared": int(tally.get("shared", 0)),
                   "conserved": int(tally.get("conserved", 0)),
                   "empty_cells": 32 * 32 - len(out)},
        "gates": [
            "label map re-pivots to the combined 32-type table (242/245/198)",
            "the same builder reproduces the tracked 21-type 11 exactly",
            "every endpoint is one of the 32 labels",
        ],
    }
    record_md = [
        f"# 142 — 32-type conservation classes  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which of the 32 × 32 directed type pairs does each volume "
        "carry at the ≥3 floor, and how many volumes carry each pair?",
        "",
        "**Method.** The 21-type `11_conservation_classes.csv` is the union of "
        "`64`'s all-three standard run, one class per edge. Its presence "
        "columns are exactly `63`'s per-volume edge sets, so the same table is "
        "built here from the three `01_baseline_network_*` tables — gated by "
        "rebuilding the tracked 21-type table from the tracked 21-type `01` "
        "tables first, cell for cell (edge set, class, presence, every weight).",
        "",
        f"**Counts.** Union **{len(out)}** edges: unique **{tally.get('unique', 0)}**, "
        f"shared **{tally.get('shared', 0)}**, conserved in 3 "
        f"**{tally.get('conserved', 0)}**; "
        f"**{32 * 32 - len(out)}** of the 961 pairs carried by nobody.",
        "",
        "**Output.** `data/clock-network-32types/tables/"
        "11_conservation_classes.csv` — the same twelve columns as the 21-type "
        "table.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-conservation-{args.stamp}",
        manifest, record_md_lines=record_md)
    log(f"[142] record: {record}")
    log("[142] ALL GATES GREEN")


if __name__ == "__main__":
    main()
