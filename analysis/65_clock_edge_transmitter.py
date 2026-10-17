#!/usr/bin/env python
"""65 — bodyId-level transmitter conservation across the clock network.

Question
    The type-level `nt_type` on an edge is a single value, but DROCAT builds it
    by `aggregate_function="first"` over the member bodyId pairs
    (coana.py:3173) — so a type-edge can report one transmitter while the
    neurons behind it disagree. For the FAFB∧MCNS conserved clock connections,
    is the presynaptic transmitter CONSISTENT at bodyId level in each dataset,
    and do the two volumes AGREE?

Rule (user, 2026-10-17)
    A type-edge is transmitter-consistent only if **100%** of its bodyId edges
    share one canonical transmitter. Anything less is reported as a within-type
    inconsistency — never averaged away. Conservation is asserted only where
    both volumes are internally consistent AND carry the same canonical NT; the
    rest are split into `disagreeing` and `heterogeneous`.

How
    For each dataset, re-run the Connection > Network backend at
    `skip_bodyId=False` (synapse floor 3, matching `64`'s >=3 conserved set), so
    `connection_info_bodyId.csv` carries a per-edge presynaptic transmitter
    (`nt_type_pre`, else `nt_type`). Endpoints are mapped to their settled
    label from `53`'s LabelMapper directly (authoritative, not trusted from a
    backend column). Canonicalisation uses the LIVE
    `ComparisonAnalyzer._NT_NORMALIZATION_MAP`. The conserved edge set is read
    from `64`'s `02_conserved_fafb_mcns.csv`.

Inputs   `LabelMapper_clock_FAFB-MCNS-BANC.json` + sources; `64`'s conserved table.
Outputs  `data/clock-network/tables/`:
         07_nt_per_type_edge_<ds>.csv          per dataset: distinct NTs, consistency
         08_nt_within_type_inconsistencies.csv every type-edge whose members disagree
         09_nt_conservation_fafb_mcns.csv       per conserved edge: status
         10_nt_conservation_summary.csv         counts by status
         + records/<date>_...-clock-edge-transmitter-<stamp>/.
Gates    map re-pivots; per dataset a bodyId connection file is found with a
         transmitter column; every conserved edge looked up (none silently
         dropped); the transmitter map is the live one.
"""
import argparse
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402

DATASET_FLOOR = {  # transmitter is read at >=3 to match 64's >=3 conserved set
    "flywire_FAFB_v783": ("fafb_v783", 3),
    "male-cns:v1.0": ("mcns_v1_0", 3),
    "banc_v888": ("banc_v888", 3),
}


def run_bodyid(dataset_key, expected, stamp, min_syn, log):
    abbrev, _ = DATASET_FLOOR[dataset_key]
    saveas = cs.PROCESSED_RUNS / f"nt_net_{abbrev}_{stamp}"
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(cs.CLOCK_TYPES),
        "targetNeurons": list(cs.CLOCK_TYPES),
        "custom_mapping_file": str(cs.LABEL_MAP),
        "output_dir": str(cs.PROCESSED_RUNS),
        "saveas": str(saveas),
        "min_synapse_num": min_syn,
        "min_ratio": 0.0, "min_traversal_probability": 0.0,
        "search_columns": "auto", "network_layout": "distributed",
        "use_cache": True, "cache_only": False, "force_API_fetching": False,
        "edgeN_limit": 500, "output_format": "csv",
        "skip_bodyId": False,            # <-- the bodyId pass
        "drop_untyped": True, "custom_source_name": "clock_21types_nt",
        "separate_hemispheres": False, "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[65] {dataset_key} -> {saveas.name} (bodyId, min_synapse={min_syn})")
    fc = coana.FindNeuronConnection(**kept)
    fc.InitializeNeuronInfo()
    src = getattr(fc, "source_df", None)
    if src is None or len(src) != expected:
        cs.fail(f"{dataset_key}: resolved source={len(src) if src is not None else 0} "
                f"!= {expected}")
    fc.FindNetwork()
    cands = list(saveas.rglob("connection_info_bodyId.csv"))
    if not cands:
        cs.fail(f"{dataset_key}: no connection_info_bodyId.csv under {saveas}")
    # prefer the authoritative data_details copy over any per-threshold side file
    cands.sort(key=lambda p: (0 if "data_details" in p.parts else 1, str(p)))
    return cands[0], dropped


def edge_transmitters(body_csv, label_of, nt_map, log):
    """-> {(pre_label -> post_label): {distinct_nts, n_edges, counts, majority,
    consistent}}, plus per-neuron bodyId->canon_nt."""
    df = pd.read_csv(body_csv, dtype=str, keep_default_na=False)
    if "bodyId_pre" not in df.columns or "bodyId_post" not in df.columns:
        cs.fail(f"{body_csv.name}: lacks bodyId_pre/post ({list(df.columns)})")
    nt_col = "nt_type_pre" if "nt_type_pre" in df.columns else \
        ("nt_type" if "nt_type" in df.columns else None)
    if nt_col is None:
        cs.fail(f"{body_csv.name}: no transmitter column "
                f"({list(df.columns)})")
    per_edge = defaultdict(Counter)
    for bid_pre, bid_post, raw_nt in zip(df["bodyId_pre"], df["bodyId_post"],
                                         df[nt_col]):
        bp, bq = str(bid_pre).strip(), str(bid_post).strip()
        nt = cs.canon_nt(raw_nt, nt_map)
        lab_a, lab_b = label_of.get(bp), label_of.get(bq)
        if lab_a is None or lab_b is None:   # endpoint outside the clock pool
            continue
        per_edge[f"{lab_a} -> {lab_b}"][nt] += 1
    out = {}
    for edge, counter in per_edge.items():
        distinct = sorted(counter)
        out[edge] = {
            "distinct_nts": ";".join(distinct),
            "n_distinct": len(distinct),
            "nt_counts": ";".join(f"{k}:{v}" for k, v in counter.most_common()),
            "n_edges": int(sum(counter.values())),
            "majority_nt": counter.most_common(1)[0][0],
            "consistent": len(distinct) == 1,        # the 100% rule
        }
    log(f"[65]   {len(out)} type-edges over {len(df)} bodyId edges, "
        f"{sum(1 for v in out.values() if not v['consistent'])} "
        f"inconsistent (nt column '{nt_col}')")
    return out


def label_of_map(per_ds, ds):
    inv = {}
    for lab, ids in per_ds[ds].items():
        for b in ids:
            inv[str(b)] = lab
    return inv


def main():
    ap = argparse.ArgumentParser(description="65 bodyId-level transmitter conservation")
    ap.add_argument("--only", default="fafb,mcns,banc")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--conserved", default="02_conserved_fafb_mcns.csv",
                    help="64 deliverable to score transmitter against")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731

    log(f"[65] clock-edge transmitter — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    nt_map = cs.live_nt_map()
    cs.ensure_dirs()

    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    dropped_all, by_ds = {}, {}
    for ds in want:
        abbrev, floor = DATASET_FLOOR[ds]
        body_csv, dropped = run_bodyid(ds, counts[ds], args.stamp, floor, log)
        if dropped:
            dropped_all[ds] = sorted(dropped)
        edges = edge_transmitters(body_csv, label_of_map(per_ds, ds), nt_map, log)
        by_ds[ds] = edges
        frame = pd.DataFrame(
            [{"edge": e, **v} for e, v in sorted(edges.items())])
        cs.write_deliverable(f"07_nt_per_type_edge_{cs.SAFE[ds]}.csv", frame)

    # 08 — within-type inconsistencies across every dataset measured
    rows = []
    for ds, edges in by_ds.items():
        for e, v in edges.items():
            if not v["consistent"]:
                rows.append({"dataset": ds, "edge": e, **v})
    inc = pd.DataFrame(rows, columns=["dataset", "edge", "distinct_nts",
                                      "n_distinct", "nt_counts", "n_edges",
                                      "majority_nt", "consistent"])
    cs.write_deliverable("08_nt_within_type_inconsistencies.csv", inc)
    log(f"[65] within-type transmitter inconsistencies: {len(inc)}")

    # 09 — transmitter conservation over 64's >=3 conserved FAFB-AND-MCNS set
    conserved_path = cs.TABLES / args.conserved
    if not conserved_path.is_file():
        cs.fail(f"conserved set not found: {conserved_path} — run 64 first")
    conserved = pd.read_csv(conserved_path)
    fafb = by_ds.get("flywire_FAFB_v783", {})
    mcns = by_ds.get("male-cns:v1.0", {})
    banc = by_ds.get("banc_v888", {})

    def side(edges, edge_key):
        v = edges.get(edge_key)
        return (v["majority_nt"] if v and v["consistent"] else None,
                (v["consistent"] if v else False), v)

    scored, lookups_missing = [], 0
    for _, r in conserved.iterrows():
        ek = f"{r['source']} -> {r['target']}"
        fnt, fc_, fv = side(fafb, ek)
        mnt, mc_, mv = side(mcns, ek)
        if fv is None or mv is None:
            lookups_missing += 1
        if not (fc_ and mc_):
            status = "heterogeneous"          # a side is not 100% consistent
        elif fnt == mnt:
            status = "agreeing"
        else:
            status = "disagreeing"
        bnt, bc_, bv = side(banc, ek)
        banc_agrees = bool(r.get("banc_present", 0) == 1)
        row = {"edge_key": ek, "source": r["source"], "target": r["target"],
               "fafb_nt": fnt, "fafb_consistent": fc_,
               "mcns_nt": mnt, "mcns_consistent": mc_, "status": status,
               "banc_present": int(banc_agrees), "banc_nt": bnt,
               "banc_consistent": bc_}
        if banc_agrees:
            if not bc_:
                row["banc_status"] = "heterogeneous"
            else:
                row["banc_status"] = "agreeing" if bnt == fnt == mnt else "disagreeing"
        else:
            row["banc_status"] = "absent"
        scored.append(row)
    nine = pd.DataFrame(scored)
    cs.write_deliverable("09_nt_conservation_fafb_mcns.csv", nine)

    summ = (nine.groupby(["status", "banc_status"]).size()
            .reset_index(name="n").sort_values(["status", "banc_status"]))
    cs.write_deliverable("10_nt_conservation_summary.csv", summ)
    log("[65] transmitter conservation summary:\n" + summ.to_string(index=False))
    if lookups_missing:
        log(f"[65] NOTE {lookups_missing} conserved edges had no bodyId row in a "
            "side's type-edge table (checked, not silently dropped).")

    topic = f"{be.PRODUCER}-clock-edge-transmitter-{args.stamp}"
    status_counts = nine["status"].value_counts().to_dict()
    banc_counts = nine["banc_status"].value_counts().to_dict()
    manifest = {
        "script": "analysis/65_clock_edge_transmitter.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + FindNetwork at skip_bodyId=False "
                   "(UI > Connection > Network, bodyId pass)",
        "operation": "65 — bodyId-level transmitter consistency + FAFB∧MCNS "
                     "conservation (100% rule)",
        "stamp": args.stamp,
        "min_synapse_for_nt": 3,
        "conserved_set": args.conserved,
        "nt_normalization": "live ComparisonAnalyzer._NT_NORMALIZATION_MAP",
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "counts": {"intra_type_inconsistencies": len(inc),
                   "conserved_edges_scored": int(len(nine)),
                   "status": status_counts, "banc_status": banc_counts},
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "per dataset a connection_info_bodyId.csv with a transmitter column",
            "consistency uses the live canonicaliser; 100% rule (any disagreement -> inconsistent)",
            "every conserved edge looked up (missing count reported, not dropped)",
        ],
    }
    record_md = [
        f"# 65 — bodyId-level transmitter conservation  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** For the FAFB∧MCNS conserved clock connections, is the "
        "presynaptic transmitter consistent at bodyId level (100% rule) in each "
        "volume, and do the volumes agree? Does BANC agree too?",
        "**Script.** `analysis/65_clock_edge_transmitter.py`.",
        "**Backend.** Connection > Network at `skip_bodyId=False`, "
        "`nt_type_pre` per bodyId edge, canonicalised by the LIVE "
        "`_NT_NORMALIZATION_MAP`; labels keyed from `53`'s mapper.",
        f"**Conserved set.** `64`'s `{args.conserved}` (synapse>=3).",
        "",
        "**Main results.**",
        f"- within-type transmitter inconsistencies (any dataset): **{len(inc)}**",
        f"- conserved FAFB∧MCNS edges scored: **{len(nine)}** — "
        + ", ".join(f"{k} {v}" for k, v in status_counts.items()),
        f"- BANC status on those: " + ", ".join(f"{k} {v}" for k, v in banc_counts.items()),
        "",
        "**Deliverables.** `07_nt_per_type_edge_<ds>.csv`, "
        "`08_nt_within_type_inconsistencies.csv`, "
        "`09_nt_conservation_fafb_mcns.csv`, `10_nt_conservation_summary.csv`.",
        "**Why not the type-level value.** the type-edge `nt_type` is DROCAT's "
        "`aggregate_function='first'` over members; the 100% bodyId rule reports "
        "the disagreement it hides.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=dropped_all or None)
    log(f"[65] record: {record}")
    log("[65] ALL GATES GREEN")


if __name__ == "__main__":
    main()
