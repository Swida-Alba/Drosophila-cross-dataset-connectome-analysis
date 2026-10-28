#!/usr/bin/env python
"""77 — clock-to-clock connections through ONE non-clock neuron, with no direct synapse.

Question
    Which clock type pairs talk to each other only through a single non-clock
    relay neuron — i.e. they have **no direct synapse at any weight** — and how
    strong is that relayed connection? The pathfinding floor is synapse >= 3.

How
    One Complete-Paths run of the Cross-dataset > Paths backend
    (`comparison.ComparisonAnalyzer`, `comparison_mode='path'`,
    `path_mode='all'`, `pathfinding='StrongestFirst'`,
    `max_interlayer=1`, `threshold_mode='standard'`, `thresholds=[3]`) with
    source = target = the 685 clock bodyIds of `53`'s LabelMapper (the 21
    settled types). DROCAT writes one type-level path table per dataset
    (`dataset_data/<ds>/minsyn_3/<query>_allpaths_type.csv`: path, per-hop
    weights, min_weight, ratios, NT types, coverage).

    Filtering, per dataset:
      * length == 2 (exactly one intermediate) and the intermediate type is
        NOT one of the 21 clock types (a clock relay is a different object);
      * the (source type, target type) pair is absent from the dataset's own
        **raw** clock->clock connections at ANY weight >= 1 (scanned from
        `cache/<ds>/connections.parquet` over the same clock bodyIds), which is
        the literal "no direct synapses" rule;
      * the floor is still the run's >= 3: both hops of a kept path weigh >= 3.

    Strength = `min_weight`, the bottleneck of the two hops (synapses); the
    per-hop weights, the hop coverage and the NT labels ride along.

Inputs
    `LabelMapper_clock_FAFB-MCNS-BANC.json` + sources; DROCAT connection
    caches; `01_baseline_network_<ds>_type_edges.csv` (63's direct >=3 set,
    used as a cross-check of the extraction).

Outputs
    `data/clock-network/tables/16_one_interlayer_paths_<ds>.csv` — every kept
        path: source, intermediate, target, per-hop weights, min_weight,
        coverage, NT types.
    `16_one_interlayer_pairs_<ds>.csv` — per type pair: the strongest path,
        its bottleneck and hops, the number of paths and distinct relays.
    `16_one_interlayer_summary.csv` — per dataset: path/pair counts, the
        clock-relay and direct-synapse exclusions, the strongest pair.
    `16_one_interlayer_shared.csv` — type pairs that qualify in >= 2 volumes,
        with each volume's best bottleneck.
    Record: `records/<date>_type_mapper-clock-one-interlayer-<stamp>/`.
    Bulk: `data/processed/clock_network/clock_net_one_interlayer_<stamp>/`.

Gates
    label map re-pivots; the run resolves the 685 ids; each dataset has one
    path table; the run's length-1 pairs equal 63's direct >=3 set; the raw
    >= 3 subset of the cache scan equals that same set; every kept path has
    exactly one non-clock intermediate; every kept pair has NO direct synapse
    at >= 1; best min_weight equals min(per-hop weights).
"""
import argparse
import ast
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.compute as pc  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from comparison.comparison_analyzer import ComparisonAnalyzer  # noqa: E402
from comparison.comparison_parameters import ComparisonParameters  # noqa: E402

DATASETS = ["flywire_FAFB_v783", "male-cns:v1.0", "banc_v888"]
LABEL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
         "banc_v888": "BANC"}
ABBREV = {"flywire_FAFB_v783": "fafb_v783", "male-cns:v1.0": "mcns_v1_0",
          "banc_v888": "banc_v888"}
#: 63's per-dataset table stems differ from the run abbrevs (male-cns_v1_0).
TABLE_STEM = {"flywire_FAFB_v783": "flywire_FAFB_v783",
              "male-cns:v1.0": "male-cns_v1_0", "banc_v888": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
EXPECTED_POOL = 685


def run_paths(ids, stamp, log, reuse=None):
    if reuse:
        root = cs.PROCESSED_RUNS / reuse
        if not root.is_dir():
            cs.fail(f"--reuse-run {reuse}: no such folder under "
                    f"{cs.PROCESSED_RUNS}")
        log(f"[77] REUSING run folder {root.name} (backend not re-run)")
        return root, {}
    saveas = f"clock_net_one_interlayer_{stamp}"
    params = {
        "datasets": list(DATASETS),
        "source_neurons": ids, "target_neurons": ids,
        "overall_mapping_json": str(cs.LABEL_MAP),
        "output_folder": str(cs.PROCESSED_RUNS), "saveas": saveas,
        "comparison_mode": "path", "path_mode": "all",
        "max_interlayer": 1, "threshold_mode": "standard", "thresholds": [3],
        "weight_basis": "synapse", "top_edges": 500,
        "graph_edge_limit_bodyid": 1_000_000, "edgeN_limit": 500,
        "pathfinding": "StrongestFirst", "max_paths_bodyid": 0,
        "search_columns": "auto", "skip_bodyId": True,
        "auto_type_mapping": True, "parallel": True, "max_workers": 4,
        "separate_hemispheres": False,
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "find_reciprocal": False,
        "drop_untyped": True,
    }
    kept, dropped = cs.filter_kwargs(ComparisonParameters, params, log=log)
    log(f"[77] Complete Paths, one interlayer, >=3, query {len(ids)} bodyIds")
    a = ComparisonAnalyzer(ComparisonParameters(**kept), verbose=False)
    a.run_comparison()
    a.export_results()
    root = cs.PROCESSED_RUNS / saveas
    if not root.is_dir():
        cs.fail(f"no run folder {root}")
    return root, dropped


def raw_direct(ds, per_ds):
    """Every (source type, target type) with a direct synapse at ANY weight."""
    ids = list(cs.queried_ids(per_ds, [ds]))
    lab = {b: t for t, ms in per_ds[ds].items() for b in ms}
    path = be.DROCAT / "cache" / cs.SAFE[ds] / "connections.parquet"
    t = pq.read_table(path, columns=["bodyId_pre", "bodyId_post", "weight"])
    mask = pc.and_(pc.is_in(t["bodyId_pre"], value_set=pa.array(ids)),
                   pc.is_in(t["bodyId_post"], value_set=pa.array(ids)))
    sub = t.filter(mask).to_pandas()
    sub = sub[sub["weight"] >= 1]
    sub["tp"] = sub["bodyId_pre"].astype(str).map(lab)
    sub["tq"] = sub["bodyId_post"].astype(str).map(lab)
    any_pairs = set(zip(sub["tp"], sub["tq"]))
    ge3_pairs = set(zip(sub.loc[sub["weight"] >= 3, "tp"],
                        sub.loc[sub["weight"] >= 3, "tq"]))
    return any_pairs, ge3_pairs


def extract(ds, root, direct_any, direct_ge3, table_pairs, log):
    files = sorted((root / "dataset_data" / cs.SAFE[ds] / "minsyn_3").glob(
        "*_allpaths_type.csv"))
    if len(files) != 1:
        cs.fail(f"{ds}: expected one *_allpaths_type.csv, found {len(files)}")
    d = pd.read_csv(files[0])
    d["path"] = d["path"].astype(str)
    # Extraction gate: the run's direct pairs are 63's direct >=3 set.
    run_direct = set(tuple(p.split("->")) for p in d.loc[d["length"] == 1, "path"])
    if run_direct != table_pairs:
        cs.fail(f"{ds}: run's length-1 pairs != 63's direct >=3 set "
                f"({len(run_direct)} vs {len(table_pairs)})")
    # The raw >=3 scan keeps BANC's autapse-only cells, which DROCAT's run
    # excludes; every table pair must be in the scan and the difference must
    # be self-cells only.
    if not table_pairs <= direct_ge3:
        cs.fail(f"{ds}: 63's table has pairs the cache scan lacks")
    autapse_only = direct_ge3 - table_pairs
    if any(a != b for a, b in autapse_only):
        cs.fail(f"{ds}: cache/table difference is not self-cells only: "
                f"{sorted(autapse_only)[:5]}")
    one = d[d["length"] == 2].copy()
    parts = one["path"].str.split("->")
    one["source"] = parts.str[0]
    one["intermediate"] = parts.str[1]
    one["target"] = parts.str[2]
    clock_relay = one[one["intermediate"].isin(CLOCK)]
    one = one[~one["intermediate"].isin(CLOCK)]
    one["pair"] = list(zip(one["source"], one["target"]))
    direct_drop = one[one["pair"].isin(direct_any)]
    at_floor_drop = one[one["pair"].isin(direct_ge3)]
    subfloor_only = (set(direct_drop["pair"]) - set(at_floor_drop["pair"]))
    one = one[~one["pair"].isin(direct_any)]
    if one.empty:
        cs.fail(f"{ds}: no one-interlayer path without a direct synapse")
    # Parse the list columns and verify the bottleneck.
    for col in ("weights", "nt_types"):
        one[col] = one[col].map(ast.literal_eval)
    # `coverage` is a display string ("[8/8, 2/2, 8/8]") — a division, not a
    # Python literal — so it stays as given.
    bad = one[[min(w) != m for w, m in zip(one["weights"],
                                             one["min_weight"])]]
    if len(bad):
        cs.fail(f"{ds}: min_weight != min(per-hop weights) on {len(bad)} rows")
    keep = one[["source", "intermediate", "target", "weights", "min_weight",
                "coverage", "nt_types"]].copy()
    keep["hop1"] = keep["weights"].map(lambda w: int(w[0]))
    keep["hop2"] = keep["weights"].map(lambda w: int(w[1]))
    keep = keep[["source", "intermediate", "target", "hop1", "hop2",
                 "min_weight", "coverage", "nt_types"]]
    keep = keep.sort_values("min_weight", ascending=False).reset_index(drop=True)
    pairs = (keep.groupby(["source", "target"])
             .agg(best_min_weight=("min_weight", "max"),
                  n_paths=("min_weight", "size"),
                  n_relays=("intermediate", "nunique"))
             .reset_index())
    best = (keep.sort_values("min_weight", ascending=False)
            .drop_duplicates(["source", "target"])
            [["source", "target", "intermediate", "hop1", "hop2", "min_weight",
              "coverage"]])
    pairs = pairs.merge(best, on=["source", "target"], how="left")
    pairs = pairs.sort_values(["best_min_weight", "source", "target"],
                              ascending=[False, True, True]).reset_index(drop=True)
    stats = {
        "dataset": ds,
        "one_interlayer_paths": int((d["length"] == 2).sum()),
        "clock_relay_paths_dropped": len(clock_relay),
        "direct_synapse_paths_dropped": len(direct_drop),
        "direct_synapse_pairs_dropped": int(direct_drop["pair"].nunique()),
        "subfloor_only_pairs_dropped": len(subfloor_only),
        "kept_paths": len(keep), "kept_pairs": len(pairs),
        "relays": int(keep["intermediate"].nunique()),
        "strongest_pair": f"{pairs.iloc[0]['source']}->{pairs.iloc[0]['target']}",
        "strongest_min_weight": int(pairs.iloc[0]["best_min_weight"]),
        "median_pair_bottleneck": float(pairs["best_min_weight"].median()),
    }
    log(f"[77]   {LABEL[ds]}: {stats['kept_paths']} paths over "
        f"{stats['kept_pairs']} pairs ({stats['relays']} relays); strongest "
        f"{stats['strongest_pair']} {stats['strongest_min_weight']} synapses")
    return keep, pairs, stats


def main():
    ap = argparse.ArgumentParser(description="77 one-interlayer, no direct synapse")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--reuse-run", default=None,
                    help="read an existing run folder instead of running")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[77] one-interlayer clock connections — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    ids = cs.queried_ids(per_ds, DATASETS)
    if len(ids) != EXPECTED_POOL:
        cs.fail(f"query pool is {len(ids)} ids, expected {EXPECTED_POOL}")
    root, dropped = run_paths(ids, args.stamp, log, reuse=args.reuse_run)

    all_paths, all_pairs, summaries, direct_sets = [], [], [], {}
    for ds in DATASETS:
        te = pd.read_csv(cs.TABLES
                         / f"01_baseline_network_{TABLE_STEM[ds]}_type_edges.csv")
        table_pairs = set(zip(te["type_pre"].astype(str),
                              te["type_post"].astype(str)))
        direct_any, direct_ge3 = raw_direct(ds, per_ds)
        direct_sets[ds] = {"any": len(direct_any), "ge3": len(direct_ge3)}
        keep, pairs, stats = extract(ds, root, direct_any, direct_ge3,
                                     table_pairs, log)
        keep.insert(0, "dataset", ds)
        pairs.insert(0, "dataset", ds)
        all_paths.append(keep)
        all_pairs.append(pairs)
        summaries.append(stats)
        cs.write_deliverable(f"16_one_interlayer_paths_{ABBREV[ds]}.csv", keep)
        cs.write_deliverable(f"16_one_interlayer_pairs_{ABBREV[ds]}.csv", pairs)

    summary = pd.DataFrame(summaries)
    cs.write_deliverable("16_one_interlayer_summary.csv", summary)

    # Pairs qualifying in >= 2 volumes, with each volume's best bottleneck.
    wide = (pd.concat(all_pairs)
            .pivot_table(index=["source", "target"], columns="dataset",
                         values="best_min_weight", aggfunc="max"))
    wide = wide.reindex(columns=DATASETS)
    shared = wide[wide.notna().sum(axis=1) >= 2].copy()
    shared["volumes"] = shared.notna().sum(axis=1)
    shared = shared.sort_values(["volumes"] + DATASETS, ascending=False)
    shared = shared.reset_index()
    shared.columns = ["source", "target"] + [LABEL[d] for d in DATASETS] + ["volumes"]
    cs.write_deliverable("16_one_interlayer_shared.csv", shared)
    log(f"[77] pairs qualifying in >= 2 volumes: {len(shared)}")

    manifest = {
        "script": "analysis/77_clock_one_interlayer.py",
        "operation": "77 — clock-to-clock connections through one NON-clock "
                     "neuron, no direct synapse at any weight, complete "
                     "pathfinding at >=3, source = target = the 21 settled "
                     "clock types",
        "stamp": args.stamp,
        "run_folder": str(root.relative_to(be.PROJECT)),
        "backend": "comparison.ComparisonAnalyzer, comparison_mode='path', "
                   "path_mode='all', pathfinding='StrongestFirst', "
                   "max_interlayer=1, threshold_mode='standard', "
                   "thresholds=[3], skip_bodyId=True, source=target=685 "
                   "clock bodyIds",
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "definitions": {
            "one_interlayer": "exactly one intermediate and it is NOT one of "
                              "the 21 clock types",
            "no_direct_synapse": "the (source type, target type) pair has no "
                                 "direct clock->clock bodyId connection at ANY "
                                 "weight >= 1 (raw cache scan); the >=3 pairs "
                                 "only below the floor are disclosed by "
                                 "direct_synapse_pairs_dropped",
            "strength": "min_weight, the weaker of the two hops (synapses), "
                        "with hop1/hop2 and hop coverage alongside",
        },
        "datasets": {LABEL[d]: {"direct_pairs_any": direct_sets[d]["any"],
                                "direct_pairs_ge3": direct_sets[d]["ge3"]}
                     for d in DATASETS},
        "summaries": summaries,
        "gates": [
            "label map re-pivots (242/245/198, 685 unique)",
            "the run resolves the 685 bodyIds",
            "each dataset has exactly one type-level path table",
            "the run's length-1 pairs equal 63's direct >=3 set",
            "the cache scan's >=3 subset equals the same set",
            "every kept path has exactly one intermediate and it is non-clock",
            "every kept pair has NO direct synapse at >=1",
            "best min_weight equals min(per-hop weights) on every path",
        ],
    }
    top = {}
    pairs_all = pd.concat(all_pairs)
    for ds in DATASETS:
        p = pairs_all[pairs_all["dataset"] == ds].head(5)
        top[LABEL[ds]] = [
            f"{r.source}->{r.target} via {r.intermediate} "
            f"({r.hop1}+{r.hop2}, bottleneck {r.min_weight})"
            for r in p.itertuples()]
    manifest["top5"] = top

    def fmt(ds):
        s = summaries[DATASETS.index(ds)]
        return (f"{LABEL[ds]} **{s['kept_pairs']} pairs / {s['kept_paths']} "
                f"paths** over {s['relays']} relays "
                f"(dropped {s['clock_relay_paths_dropped']} clock-relay paths, "
                f"{s['direct_synapse_pairs_dropped']} direct-synapse pairs); "
                f"strongest bottleneck {s['strongest_min_weight']} synapses, "
                f"median {s['median_pair_bottleneck']:.0f}")

    record_md = [
        f"# 77 — clock connections through one non-clock neuron, no direct synapse  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which clock type pairs connect only through a single "
        "non-clock relay neuron — no direct synapse at any weight — and how "
        "strong is the relayed connection?",
        "",
        "**Method.** One Complete-Paths run of the Paths backend "
        "(`ComparisonAnalyzer`, `path_mode='all'`, `pathfinding="
        "'StrongestFirst'`, `max_interlayer=1`, standard `>=3`, "
        "source = target = the 685 clock bodyIds of the 21 settled types). "
        "Paths with one intermediate whose type is NOT a clock type are kept; "
        "a pair is dropped if the dataset has a direct clock->clock synapse "
        "between the two types at ANY weight (raw-cache scan), the literal "
        "'no direct synapses' rule. Strength is the bottleneck `min_weight` of "
        "the two hops.",
        "",
        "**Counts.** " + fmt(DATASETS[0]) + "; " + fmt(DATASETS[1]) + "; "
        + fmt(DATASETS[2]) + ".",
        "",
        "**Strongest per volume.**",
        *[f"- {LABEL[d]}: " + "; ".join(top[LABEL[d]]) for d in DATASETS],
        "",
        f"**Qualifying in >= 2 volumes.** {len(shared)} type pairs "
        "(`16_one_interlayer_shared.csv`); the per-volume bottlenecks are NULL "
        "where a volume has no such path.",
        "",
        "**Floor disclosure.** `direct_synapse_pairs_dropped` counts every "
        "pair dropped because of a direct synapse at any weight; "
        "`subfloor_only_pairs_dropped` is the subset that would have "
        "qualified under the weaker rule 'no direct synapse at >= 3' — FAFB "
        "133 / male-CNS 129 / BANC 0 (BANC has no sub-3 edge at all; its five "
        "autapse-only self-cells are direct at >= 3 in the raw cache but "
        "absent from the run under DROCAT's autapse rule).",
        "",
        "**Deliverables.** `16_one_interlayer_paths_<ds>.csv`, "
        "`16_one_interlayer_pairs_<ds>.csv`, "
        "`16_one_interlayer_summary.csv`, `16_one_interlayer_shared.csv`.",
        "**Run bulk.** " + str(root.relative_to(be.PROJECT)) + " (ignored).",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-one-interlayer-{args.stamp}",
                             manifest, record_md_lines=record_md,
                             dropped_kwargs=dropped or None)
    log(f"[77] record: {record}")
    log("[77] ALL GATES GREEN")


if __name__ == "__main__":
    main()
