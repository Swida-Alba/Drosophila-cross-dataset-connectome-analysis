#!/usr/bin/env python
"""143 — 32-type bodyId coverage and pair strength.

Question
    Of each 32-type clock label's neurons, how many carry an intra-clock
    connection before and after the ≥3 floor, and how strong is a connected
    bodyId pair? Same two figures as `74`, on the finer grouping.

How
    `74`'s Network runs are bodyId-level, so their `connection_info_bodyId.csv`
    rows do not depend on how the bodyIds are grouped into labels. This script
    reads those existing `coverage_*_v3_f{1,3}` runs, re-labels every endpoint
    through the 32-type map, and runs `74`'s own `pair_frame`, `coverage_rows`
    and `summarize` (imported, not copied) with the 32 roster/order.

    First it rebuilds the tracked 21-type `14`/`15` tables from the same run
    files and compares them cell for cell — the re-label basis is gated before
    the 32 output is allowed to be written.

Inputs   `data/processed/clock_network/coverage_<ds>_v3_f{1,3}/` (the 21-type
         bodyId runs, read-only); the 32-type label map.
Outputs  `data/clock-network-32types/tables/14_bodyid_coverage_per_type.csv`,
         `14_bodyid_coverage_summary.csv`, `15_bodyid_pair_edges_<ds>.csv`;
         `data/clock-network-32types/figures/clock_bodyid_coverage_by_type.{png,svg}`
         and `clock_bodyid_pair_strength.{png,svg}`.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import _clock_network_support as base  # noqa: E402
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m74", Path(__file__).with_name("74_clock_bodyid_coverage.py"))
m74 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m74)

ORDER21 = list(m74.TYPE_ORDER)
RUN_STAMP = "v3"
STEM = {"flywire_FAFB_v783": "flywire_FAFB_v783",
        "male-cns:v1.0": "male-cns_v1_0", "banc_v888": "banc_v888"}
COLS15 = ["bodyId_pre", "instance_pre", "type_pre", "bodyId_post",
          "instance_post", "type_post", "weight", "connection_ratio",
          "connection_ratio_adj", "is_autapse"]


def read_run(ds, floor, log):
    folder = base.PROCESSED_RUNS / f"coverage_{m74.ABBREV[ds]}_{RUN_STAMP}_f{floor}"
    cands = sorted(folder.rglob("connection_info_bodyId.csv"))
    if len(cands) != 1:
        cs.fail(f"{folder.name}: {len(cands)} bodyId exports, expected 1")
    t = pd.read_csv(cands[0], dtype={"bodyId_pre": str, "bodyId_post": str})
    for col in ("weight", "connection_ratio", "connection_ratio_adj"):
        if col not in t.columns:
            cs.fail(f"{cands[0].name}: missing {col}")
        t[col] = pd.to_numeric(t[col], errors="raise")
    log(f"[143] {folder.name}: {len(t)} bodyId pairs")
    return t


def build(pairs_mod, order, per_ds, log):
    per_type, summary, floor_tables = [], [], {}
    for ds in m74.ORDER:
        roster = per_ds[ds]
        for name, floor in m74.FLOORS.items():
            t = read_run(ds, floor, log)
            pairs = pairs_mod.pair_frame(t, roster, ds, floor, log)
            cov = pairs_mod.coverage_rows(pairs, roster, ds, floor)
            per_type += cov
            summary.append(pairs_mod.summarize(pairs, roster, ds, floor, cov))
            if floor == m74.FLOORS["post"]:
                floor_tables[ds] = pairs
    return pd.DataFrame(per_type), pd.DataFrame(summary), floor_tables


def compare_21(per_type, summary, floor_tables, log):
    t21 = be.PROJECT / "data" / "clock-network" / "tables"
    ref14 = pd.read_csv(t21 / "14_bodyid_coverage_per_type.csv")
    a = per_type.sort_values(["dataset", "floor", "type"]).reset_index(drop=True)
    b = ref14.sort_values(["dataset", "floor", "type"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_dtype=False, atol=1e-12)
    refs = pd.read_csv(t21 / "14_bodyid_coverage_summary.csv")
    a = summary.sort_values(["dataset", "floor"]).reset_index(drop=True)
    b = refs.sort_values(["dataset", "floor"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_dtype=False, atol=1e-12)
    for ds, pairs in floor_tables.items():
        ref = pd.read_csv(
            t21 / f"15_bodyid_pair_edges_{m74.ABBREV[ds]}.csv",
            dtype={"bodyId_pre": str, "bodyId_post": str})
        a = pairs[COLS15].sort_values(
            ["bodyId_pre", "bodyId_post"]).reset_index(drop=True)
        b = ref[COLS15].sort_values(
            ["bodyId_pre", "bodyId_post"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b, check_dtype=False, atol=1e-12)
    log("[143] gate OK: the 21-type rebuild reproduces the tracked 14/15 "
        "tables exactly")


def relabel(t, label_of, ds, log):
    out = t.copy()
    known = set(label_of)
    n0 = len(out)
    out = out[out["bodyId_pre"].isin(known)
              & out["bodyId_post"].isin(known)].copy()
    if len(out) != n0:
        log(f"[143] {ds}: dropped {n0-len(out)} bodyId rows outside the 32 roster")
    out["type_pre"] = out["bodyId_pre"].map(label_of)
    out["type_post"] = out["bodyId_post"].map(label_of)
    if out["type_pre"].isna().any() or out["type_post"].isna().any():
        cs.fail(f"{ds}: bodyIds outside the 32 roster after re-labelling")
    return out


def main():
    ap = argparse.ArgumentParser(description="143 32-type bodyId coverage")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[143] 32-type bodyId coverage — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, per_ds32, counts32 = cs.gate_label_map(log=log)
    # The 21 source CSV has drifted with the new canonical production; rebuild
    # the 21 basis from the 21 MAP's own members (the basis the tracked 14/15
    # tables were built on), not from the changed source table.
    per_ds21 = {ds: base._pivot_one(path, col, expected, ds)
                for ds, (path, col, expected) in base.SOURCES.items()}
    log("[143] 21-type rebuild basis: the 21 source tables "
        "(the 21 map is stale on one s-CPDN3C member; not used here)")

    # 1) gate the re-label basis: the 21-type rebuild from these run files.
    m74.cs = base
    m74.TYPE_ORDER = ORDER21
    per_type, summary, floor_tables = build(m74, ORDER21, per_ds21, log)
    compare_21(per_type, summary, floor_tables, log)

    # 2) rebuild at 32 labels from the same bodyId rows.
    m74.cs = cs
    m74.TYPE_ORDER = labels
    per_type32, summary32, floor_tables32 = [], [], {}
    label_of = {ds: {b: t for t, ids in per_ds32[ds].items() for b in ids}
                for ds in m74.ORDER}
    for ds in m74.ORDER:
        roster = per_ds32[ds]
        for name, floor in m74.FLOORS.items():
            t = relabel(read_run(ds, floor, log), label_of[ds], ds, log)
            pairs = m74.pair_frame(t, roster, ds, floor, log)
            cov = m74.coverage_rows(pairs, roster, ds, floor)
            per_type32 += cov
            summary32.append(m74.summarize(pairs, roster, ds, floor, cov))
            if floor == m74.FLOORS["post"]:
                floor_tables32[ds] = pairs
    per_type32 = pd.DataFrame(per_type32)
    summary32 = pd.DataFrame(summary32)

    # 3) the 32 bodyId pairs must reduce to the 32 type-edge tables.
    for ds, pairs in floor_tables32.items():
        te = pd.read_csv(cs.TABLES / "01_baseline_network_"
                         f"{STEM[ds]}_type_edges.csv",
                         dtype={"type_pre": str, "type_post": str})
        want = set(zip(te["type_pre"], te["type_post"]))
        got = set(zip(pairs["type_pre"], pairs["type_post"]))
        if got != want:
            cs.fail(f"{ds}: bodyId cells != 01's 32-type edges "
                    f"(missing {sorted(want - got)[:3]}, "
                    f"extra {sorted(got - want)[:3]})")
        pre = per_type32[(per_type32["dataset"] == ds)
                         & (per_type32["floor"] == m74.FLOORS["pre"])]
        post = per_type32[(per_type32["dataset"] == ds)
                          & (per_type32["floor"] == m74.FLOORS["post"])]
        over = post.set_index("type")["bodyids_either"] > \
            pre.set_index("type")["bodyids_either"]
        if over.any():
            cs.fail(f"{ds}: floor coverage exceeds pre-floor for "
                    f"{list(over[over].index)[:3]}")
        log(f"[143] {m74.DS_LABEL[ds]}: {len(got)} cells = 01's 32-type edges")

    cs.ensure_dirs()
    cs.write_deliverable("14_bodyid_coverage_per_type.csv", per_type32)
    cs.write_deliverable("14_bodyid_coverage_summary.csv", summary32)
    for ds, pairs in floor_tables32.items():
        cs.write_deliverable(
            f"15_bodyid_pair_edges_{m74.ABBREV[ds]}.csv", pairs[COLS15])
    fig_dir = cs.DELIVERABLE / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    m74.FIGURES = fig_dir
    figs = m74.draw(floor_tables32, per_type32, log)

    post = summary32[summary32["floor"] == m74.FLOORS["post"]]
    manifest = {
        "script": "analysis/143_clock_32types_bodyid_coverage.py",
        "support": "analysis/_clock_network_32types_support.py + "
                   "analysis/74_clock_bodyid_coverage.py (functions imported)",
        "operation": "143 — 32-type bodyId coverage at both floors and the "
                     "bodyId-pair strength figures, re-labelled from the "
                     "existing 21-type coverage runs",
        "stamp": args.stamp,
        "run_stamp": RUN_STAMP,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts32},
        "rebuild_gate": "21-type 14/15 reproduced exactly from the same run "
                        "files before the 32 output was written",
        "counts": {
            "per_type_rows": len(per_type32),
            "by_dataset_floor": {
                f"{m74.DS_LABEL[r.dataset]} f{r.floor}": {
                    "neurons": int(r.neurons),
                    "neurons_involved": int(r.neurons_involved),
                    "coverage": round(float(r.coverage), 4),
                    "pairs": int(r.pairs),
                    "mean_pair_weight": round(float(r.mean_pair_weight), 3),
                    "mean_connection_ratio_adj":
                        round(float(r.mean_connection_ratio_adj), 6)}
                for r in summary32.itertuples()},
            "floor_cells_equal_01": {
                m74.DS_LABEL[ds]: len(p) for ds, p in floor_tables32.items()},
        },
        "figures": figs,
        "gates": [
            "label map re-pivots to the combined 32-type table (242/245/198)",
            "the 21-type rebuild from the same runs reproduces tracked 14/15",
            "every 32 bodyId cell reduces to 01's 32-type edge set",
            "floor coverage never exceeds pre-floor coverage per type",
            "both figures written as PNG and SVG above 20 KB",
        ],
    }
    record_md = [
        f"# 143 — 32-type bodyId coverage and pair strength  "
        f"({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** Same as `74`, on the 32-type regrouping: how much of "
        "each label's roster carries an intra-clock connection before and "
        "after the ≥3 floor, and how strong is a connected bodyId pair?",
        "",
        "**Method.** `74`'s Network runs are bodyId-level, so their "
        "`connection_info_bodyId.csv` rows are label-agnostic. The existing "
        "`coverage_*_v3_f{1,3}` runs were re-labelled through the 32-type map "
        "and passed through `74`'s own functions. The rebuild at 21 labels "
        "reproduces the tracked `14`/`15` tables exactly (gated) before the 32 "
        "tables are written.",
        "",
        "**Coverage at the floor.** " + "; ".join(
            f"{r.dataset} f{r.floor}: {r.neurons_involved}/{r.neurons} "
            f"({r.coverage * 100:.1f}%) over {r.pairs} pairs, mean "
            f"{r.mean_pair_weight:.1f} synapses"
            for r in post.itertuples()) + ".",
        "",
        "**Outputs.** `14_bodyid_coverage_per_type.csv` "
        f"({len(per_type32)} rows = 32 labels × 3 volumes × 2 floors), "
        "`14_bodyid_coverage_summary.csv`, `15_bodyid_pair_edges_<ds>.csv`, "
        "and the four figure files in `data/clock-network-32types/figures/`.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-bodyid-coverage-{args.stamp}",
        manifest, record_md_lines=record_md)
    log(f"[143] record: {record}")
    log("[143] ALL GATES GREEN")


if __name__ == "__main__":
    main()
