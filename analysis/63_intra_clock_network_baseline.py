#!/usr/bin/env python
"""63 — per-dataset intra-clock network at the unified 3-synapse baseline.

Question
    Within each volume's OWN clock population, which of the 21 settled clock
    types connect directly to which, and how strongly? This is the
    intra-clock induced sub-network (source = target = the clock set), read at
    a COMMON floor of 3 synapses.

How
    Three runs of the Connection > Network tab backend —
    `coana.FindNeuronConnection(...) + InitializeNeuronInfo() + FindNetwork()`
    — one per dataset, with the Custom Grouping board replaced by `53`'s
    LabelMapper (`custom_mapping_file`) and the query the 21 label chips.
    FindNetwork aggregates by label, so `data_details/connection_type.csv` IS
    the 21-type intra-clock edge list (directed, 1-hop; the backend forces
    max_interlayer=0).

    All three volumes run at **synapse >= 3** (user, 2026-10-18). The
    whole-brain inspection behind it: only BANC's released connectome is
    itself 3-floored (8,691,309 rows, min 3, 0% below); FAFB (19,773,733
    rows, min 1, 66.7% below 3) and MCNS (25,862,574 rows, min 1, 58.9%
    below 3) reach the same floor only through the run threshold. This
    supersedes the 2026-10-17 asymmetric baseline (FAFB/MCNS >=1).
    `connection_ratio` stays the threshold-free F9 share (all incoming mass
    at min_weight=1); at >=3 the exported `connection_ratio_adj` is the
    threshold-conditioned share and is the comparable ratio for these runs.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` + its
        three source tables (re-pivoted and gated in `_clock_network_support`).
    DROCAT per-dataset connection caches (`cache/<ds>/connections.parquet`).

Outputs
    `data/clock-network/tables/01_baseline_network_<ds>_type_edges.csv` —
        `dataset, type_pre, type_post, weight, connection_ratio, nt_type,
        connection_ratio_adj` (type-level; the bodyId-grounded transmitter
        is `65`).
    `data/clock-network/tables/01_baseline_network_summary.csv` — per-dataset
        neuron / type-edge / min-weight / labels-seen census.
    `records/<date>_type_mapper-intra-clock-baseline-network-<stamp>/` —
        record.md + run_manifest.json + provenance.json.
    The backends' bulk run folders (delegates, html) land under the IGNORED
    `data/processed/clock_network/` and are regenerable — never committed (§3).

Gates — refuse
    label map re-pivots to its 3 sources (242/245/198, 685 unique); per run the
    resolved neuron count == that dataset's expectation; every
    `connection_type.csv` endpoint is one of the 21; every weight >= 3;
    a `connection_type.csv` exists for every requested dataset.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402

# dataset -> (run abbrev, min_synapse_num). UNIFIED at >=3 (user, 2026-10-18);
# only BANC's release is itself 3-floored, so FAFB/MCNS need the run threshold.
RUNS = {
    "flywire_FAFB_v783": ("fafb_v783", 3),
    "male-cns:v1.0": ("mcns_v1_0", 3),
    "banc_v888": ("banc_v888", 3),
}


def run_one(dataset_key: str, expected: int, stamp: str, log):
    abbrev, min_syn = RUNS[dataset_key]
    saveas = cs.PROCESSED_RUNS / f"network_{abbrev}_{stamp}"
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(cs.CLOCK_TYPES),   # the query = the 21 label chips
        "targetNeurons": list(cs.CLOCK_TYPES),   # same set -> induced sub-network
        "custom_mapping_file": str(cs.LABEL_MAP),
        "output_dir": str(cs.PROCESSED_RUNS),
        "saveas": str(saveas),
        "min_synapse_num": min_syn,
        "min_ratio": 0.0,
        "min_traversal_probability": 0.0,
        "search_columns": "auto",
        "network_layout": "distributed",
        "use_cache": True,
        "cache_only": False,
        "force_API_fetching": False,
        "edgeN_limit": 500,
        "output_format": "csv",
        "skip_bodyId": True,            # type-level here; bodyId is 65's pass
        "drop_untyped": True,
        "custom_source_name": "clock_21types",
        "separate_hemispheres": False,
        "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False,
        "showfig": False,               # never pop a window (drocat-backend contract)
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[63] {dataset_key} -> {saveas.name}  (min_synapse={min_syn}, "
        f"{expected} bodyIds)")
    fc = coana.FindNeuronConnection(**kept)
    fc.InitializeNeuronInfo()
    src, tgt = getattr(fc, "source_df", None), getattr(fc, "target_df", None)
    if src is None or len(src) != expected or tgt is None or len(tgt) != expected:
        cs.fail(f"{dataset_key}: resolved source={len(src) if src is not None else 0} "
                f"target={len(tgt) if tgt is not None else 0}, expected {expected}")
    fc.FindNetwork()

    type_csv = saveas / "data_details" / "connection_type.csv"
    if not type_csv.is_file():
        cs.fail(f"{dataset_key}: no connection_type.csv at {type_csv}")
    import pandas as pd
    conn = pd.read_csv(type_csv)
    if "weight" not in conn.columns:
        cs.fail(f"{dataset_key}: connection_type.csv lacks a weight column "
                f"{list(conn.columns)}")
    endpoints = set(conn["type_pre"].dropna().astype(str)) | \
        set(conn["type_post"].dropna().astype(str))
    outside = endpoints - cs.CLOCK_TYPE_SET
    if outside:
        cs.fail(f"{dataset_key}: edges outside the 21 clock types: {sorted(outside)[:8]}")
    w = conn["weight"].dropna()
    if len(w) and float(w.min()) < min_syn:
        cs.fail(f"{dataset_key}: weight {float(w.min())} < floor {min_syn}")

    conn.insert(0, "dataset", dataset_key)
    out = cs.write_deliverable(
        f"01_baseline_network_{cs.SAFE[dataset_key]}_type_edges.csv", conn)
    metrics = {
        "dataset": dataset_key, "min_synapse": min_syn, "neurons": len(src),
        "type_edges": len(conn), "min_weight": (float(w.min()) if len(w) else None),
        "labels_seen": len(endpoints), "run_folder": str(saveas.relative_to(be.PROJECT)),
        "deliverable": str(out.relative_to(be.PROJECT)),
    }
    log(f"[63]   OK neurons={metrics['neurons']} type_edges={metrics['type_edges']} "
        f"labels={metrics['labels_seen']}/21 min_weight={metrics['min_weight']}")
    return metrics, dropped


def main():
    ap = argparse.ArgumentParser(description="63 baseline intra-clock network")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc (incremental re-runs)")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--skip-run", action="store_true",
                    help="gate/report the newest existing runs only")
    args = ap.parse_args()

    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[63] intra-clock baseline network — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    cs.ensure_dirs()

    results, all_dropped = [], {}
    for ds in want:
        if ds not in RUNS:
            cs.fail(f"unknown dataset {ds}")
        metrics, dropped = run_one(ds, counts[ds], args.stamp, log)
        results.append(metrics)
        if dropped:
            all_dropped[ds] = sorted(dropped)

    import pandas as pd
    summary = pd.DataFrame(results)
    # merge-by-dataset so an incremental `--only` re-run keeps the other volumes
    cs.ensure_dirs()
    existing = cs.TABLES / "01_baseline_network_summary.csv"
    if existing.is_file():
        prev = pd.read_csv(existing)
        keep = prev[~prev["dataset"].isin(summary["dataset"])]
        summary = pd.concat([keep, summary], ignore_index=True)
    cs.write_deliverable("01_baseline_network_summary.csv", summary)
    log("[63] summary:\n" + summary.to_string(index=False))

    topic = f"{be.PRODUCER}-intra-clock-baseline-network-{args.stamp}"
    manifest = {
        "script": "analysis/63_intra_clock_network_baseline.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork (UI > Connection > Network, custom grouping)",
        "operation": "63 — per-dataset intra-clock direct network at the "
                     "unified 3-synapse baseline (all volumes synapse>=3)",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "runs": results,
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "per run: resolved neurons == 242/245/198",
            "every connection_type.csv endpoint in the 21 clock labels",
            "every weight >= 3",
        ],
    }
    record_md = [
        f"# 63 — intra-clock baseline network  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Within each volume's own clock population, which of the "
        "21 settled clock types connect directly and how strongly.",
        "",
        "**Script.** `analysis/63_intra_clock_network_baseline.py` (support: "
        "`analysis/_clock_network_support.py`).",
        "**Backend.** Connection > Network tab — "
        "`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`, "
        "one run per dataset, `custom_mapping_file` = `53`'s LabelMapper, "
        "query = the 21 label chips, `skip_bodyId=True` (direct, type-level).",
        f"**Datasets/versions.** {', '.join(ds for ds in want)} (FAFB "
        "`flywire_FAFB_v783`, MCNS `male-cns:v1.0`, BANC `banc_v888`).",
        "**Threshold (user, 2026-10-18).** ALL THREE at synapse>=3. The "
        "whole-brain inspection: BANC's released table is itself 3-floored "
        "(8,691,309 rows, min 3, 0% below); FAFB (19,773,733 rows, min 1, "
        "**66.7% below 3**) and MCNS (25,862,574 rows, min 1, **58.9% below "
        "3**) reach the floor only through the run threshold. This supersedes "
        "the 2026-10-17 asymmetric baseline (FAFB/MCNS >=1). "
        "`connection_ratio` remains the threshold-free F9 share; "
        "`connection_ratio_adj` is the >=3-conditioned share and is the "
        "comparable ratio across volumes (equal for BANC, which is itself "
        "3-floored).",
        "",
        "**Main results.**",
        "| dataset | neurons | type-edges | min_weight | labels/21 |",
        "|---|---|---|---|---|",
        *[f"| {m['dataset']} | {m['neurons']} | {m['type_edges']} | "
          f"{m['min_weight']} | {m['labels_seen']} |" for m in results],
        "",
        "**Deliverables.** `data/clock-network/tables/01_baseline_network_<ds>"
        "_type_edges.csv` (`...connection_ratio,nt_type,connection_ratio_adj`) "
        "+ `01_baseline_network_summary.csv`.",
        "**Run bulk.** backends' folders under ignored `data/processed/"
        "clock_network/` (regenerable).",
        "**Next.** `64` cross-dataset conservation; `65` bodyId-level "
        "transmitter; `66` re-renders the per-volume pages from these tables.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=all_dropped or None)
    log(f"[63] record: {record}")
    if all_dropped:
        log(f"[63] NOTE backend kwargs dropped on this head: {all_dropped} "
            "(re-check the composition).")
    log("[63] ALL GATES GREEN")


if __name__ == "__main__":
    main()
