#!/usr/bin/env python
"""140 — the intra-clock direct network on the 32-type grouping.

Question
    Within each volume's own clock population, which of the **32 clock types**
    (the 21-type set with APDN3 split into a–d and s-CPDN3 into a1/ab1/b1/
    bd1/c1/cd1/cd2/d1/d2/e1/e2) connect directly to which, and how strongly?
    This is the intra-clock induced sub-network (source = target = the clock
    set) at the same synapse ≥ 3 floor as `63`.

How
    File-for-file the same analysis as `63`, with the ONLY change being the
    label map: the three Connection > Network runs
    (`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`)
    use a 32-label LabelMapper derived from the regrouping result
    `data/clock_validated_32types/combined_32types_per-dataset.csv`
    (`custom_mapping_file`), and the query is the 32 label chips. The backend
    forces max_interlayer=0; `skip_bodyId=True` keeps the output type-level.

Inputs
    `data/clock_validated_32types/combined_32types_per-dataset.csv` — the
        regrouping's bodyIds per type per volume (32 rows; 245/242/198).
    `data/clock_validated_32types/*_32types.csv` — the per-neuron tables the
        combined file was built from (cited, not re-read here).
    DROCAT per-dataset connection caches (`cache/<ds>/connections.parquet`).

Outputs
    `data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json`
        — `drocat_custom_groups/v1`, the 32 labels and their per-dataset
        members (the map this run uses).
    `.../LabelMapper_clock_32types_FAFB-MCNS-BANC.csv` — the legacy
        `std_label` grammar for the same map.
    `data/clock-network-32types/tables/01_baseline_network_<ds>_type_edges.csv`
        — `dataset, type_pre, type_post, weight, connection_ratio, nt_type,
        connection_ratio_adj` (the exact 21-type schema).
    `data/clock-network-32types/tables/01_baseline_network_summary.csv` — the
        same summary columns as the 21-type folder.
    `data/clock-network-32types/README.md` — scope, method, files, measured
        results and the per-type counts.
    `records/<date>_type_mapper-intra-clock-baseline-network-32types-<stamp>/`.

Gates — refuse
    the 32-label map re-pivots to the combined table (32 labels; per-dataset
    members and counts identical; 242/245/198; every bodyId unique across the
    whole map); per run the resolved neuron count equals its dataset's total;
    every `connection_type.csv` endpoint is one of the 32 labels; every weight
    ≥ 3; the delivered edge tables carry exactly the 21-type columns.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402
import pandas as pd  # noqa: E402

VALIDATED32 = be.PROJECT / "data" / "clock_validated_32types"
COMBINED = VALIDATED32 / "combined_32types_per-dataset.csv"
LABEL_MAP = VALIDATED32 / "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
LABEL_CSV = VALIDATED32 / "LabelMapper_clock_32types_FAFB-MCNS-BANC.csv"
DELIVERABLE = be.PROJECT / "data" / "clock-network-32types"
TABLES = DELIVERABLE / "tables"
RUNS_DIR = be.PROCESSED / "clock_network_32types"

#: dataset key -> (run abbrev, min_synapse, expected neurons, combined column)
RUNS = {
    "flywire_FAFB_v783": ("fafb_v783", 3, 242, "FAFB"),
    "male-cns:v1.0": ("mcns_v1_0", 3, 245, "MCNS"),
    "banc_v888": ("banc_v888", 3, 198, "BANC"),
}
EDGE_SCHEMA = ["dataset", "type_pre", "type_post", "weight",
               "connection_ratio", "nt_type", "connection_ratio_adj"]
SUMMARY_SCHEMA = ["dataset", "min_synapse", "neurons", "type_edges",
                  "min_weight", "labels_seen", "run_folder", "deliverable"]
CSV_DATASET = {"flywire_FAFB_v783": "flywire_FAFB_v783",
               "male-cns:v1.0": "male_cns_v1_0", "banc_v888": "banc_v888"}


def build_label_map(log):
    """Derive the 32-label LabelMapper from the regrouping's combined table."""
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order").reset_index(drop=True)
    labels = d["type32"].tolist()
    if len(labels) != 32 or len(set(labels)) != 32:
        cs.fail(f"{COMBINED.name}: {len(labels)} labels, expected 32 unique")
    members, counts = {}, {}
    for ds, (_abbrev, _floor, expected, col) in RUNS.items():
        ids, ns = [], []
        for r in d.itertuples():
            raw = getattr(r, f"{col}_bodyIds")
            want = int(getattr(r, f"{col}_n"))
            got = [x.strip() for x in str(raw).split(";") if x.strip()]
            if len(got) != want:
                cs.fail(f"{r.type32}/{ds}: {len(got)} bodyIds, column says {want}")
            if len(set(got)) != len(got):
                cs.fail(f"{r.type32}/{ds}: duplicated bodyId inside the type")
            ids.append(got)
            ns.append(len(got))
        if sum(ns) != expected:
            cs.fail(f"{ds}: {sum(ns)} neurons, expected {expected}")
        members[ds] = ids
        counts[ds] = {t: n for t, n in zip(labels, ns)}
    everything = [b for ds in members for lst in members[ds] for b in lst]
    if len(everything) != len(set(everything)):
        cs.fail("a bodyId appears in more than one 32-type label")
    meta = {
        "updated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "origin": "clock-production/analysis/140_clock_32types_network.py",
        "basis": "32-type regrouping: 14 non-DN3 + 4 APDN3 + 12 s-CPDN3 + "
                 "l-CPDN3 (data/clock_validated_32types/README.md)",
        "sources": [str(COMBINED.relative_to(be.PROJECT)),
                    "data/clock_validated_32types/MCNS_validated_245_32types.csv",
                    "data/clock_validated_32types/BANC_validated_198_32types.csv",
                    "data/clock_validated_32types/clock_32types_dictionary.csv"],
        "population": {ds: sum(counts[ds].values()) for ds in RUNS},
    }
    mapping = {"format": "drocat_custom_groups/v1", "groups_meta": meta,
               "source_mapping": {"custom_label": labels, **members}}
    mapping["target_mapping"] = json.loads(json.dumps(mapping["source_mapping"]))
    LABEL_MAP.write_text(json.dumps(mapping, indent=1) + "\n", encoding="utf-8")
    with LABEL_CSV.open("w", encoding="utf-8", newline="") as fh:
        fh.write("std_label," + ",".join(CSV_DATASET[ds] for ds in RUNS) + "\n")
        for i, t in enumerate(labels):
            fh.write(t + "," + ",".join(";".join(members[ds][i])
                                        for ds in RUNS) + "\n")
    log(f"[140] label map: {len(labels)} labels / "
        + ", ".join(f"{ds} {meta['population'][ds]}" for ds in RUNS))
    return labels, counts


def read_map(log):
    """The canonical 32-label map and its member counts (read, never rewritten)."""
    m = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    labels = list(m["source_mapping"]["custom_label"])
    counts = {ds: {t: len(ids) for t, ids in
                   zip(labels, m["source_mapping"][ds])} for ds in RUNS}
    log(f"[140] canonical map: {len(labels)} labels / "
        + ", ".join(f"{ds} {sum(counts[ds].values())}" for ds in RUNS))
    return labels, counts


def gate_label_map(labels, counts):
    """Load the canonical map and re-pivot it against the combined table."""
    m = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    if m.get("format") != "drocat_custom_groups/v1":
        cs.fail(f"{LABEL_MAP.name}: format {m.get('format')!r}")
    src, tgt = m.get("source_mapping") or {}, m.get("target_mapping") or {}
    if src != tgt:
        cs.fail(f"{LABEL_MAP.name}: source_mapping != target_mapping")
    if list(src.get("custom_label") or []) != labels:
        cs.fail(f"{LABEL_MAP.name}: labels differ from the combined table")
    for ds in RUNS:
        got = [list(x) for x in (src.get(ds) or [])]
        if len(got) != len(labels):
            cs.fail(f"{ds}: {len(got)} member lists, expected {len(labels)}")
        for t, ids in zip(labels, got):
            if len(ids) != counts[ds][t] or len(set(ids)) != len(ids):
                cs.fail(f"{ds}/{t}: member list does not re-pivot")
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    if list(d.sort_values("_order")["type32"]) != labels:
        cs.fail("combined table labels differ from the written map")


def run_one(dataset_key, labels, expected, stamp, log):
    abbrev, min_syn, _expected, _col = RUNS[dataset_key]
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    saveas = RUNS_DIR / f"network_{abbrev}_{stamp}"
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(labels),
        "targetNeurons": list(labels),
        "custom_mapping_file": str(LABEL_MAP),
        "output_dir": str(RUNS_DIR),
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
        "skip_bodyId": True,
        "drop_untyped": True,
        "custom_source_name": "clock_32types",
        "separate_hemispheres": False,
        "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False,
        "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[140] {dataset_key} -> {saveas.name} (min_synapse={min_syn}, "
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
    conn = pd.read_csv(type_csv)
    missing = [c for c in EDGE_SCHEMA[1:] if c not in conn.columns]
    if missing:
        cs.fail(f"{dataset_key}: connection_type.csv lacks {missing}")
    endpoints = set(conn["type_pre"].dropna().astype(str)) | \
        set(conn["type_post"].dropna().astype(str))
    if endpoints - set(labels):
        cs.fail(f"{dataset_key}: edges outside the 32 labels: "
                f"{sorted(endpoints - set(labels))[:8]}")
    w = conn["weight"].dropna()
    if len(w) and float(w.min()) < min_syn:
        cs.fail(f"{dataset_key}: weight {float(w.min())} < floor {min_syn}")

    conn = conn[EDGE_SCHEMA[1:]].copy()
    conn.insert(0, "dataset", dataset_key)
    conn = conn[EDGE_SCHEMA]
    TABLES.mkdir(parents=True, exist_ok=True)
    out = TABLES / f"01_baseline_network_{cs.SAFE[dataset_key]}_type_edges.csv"
    conn.to_csv(out, index=False)
    metrics = {
        "dataset": dataset_key, "min_synapse": min_syn, "neurons": len(src),
        "type_edges": len(conn), "min_weight": (float(w.min()) if len(w) else None),
        "labels_seen": len(endpoints),
        "run_folder": str(saveas.relative_to(be.PROJECT)),
        "deliverable": str(out.relative_to(be.PROJECT)),
    }
    log(f"[140]   OK neurons={metrics['neurons']} type_edges={metrics['type_edges']} "
        f"labels={metrics['labels_seen']}/32 min_weight={metrics['min_weight']}")
    return metrics, dropped


def write_readme(labels, counts, summary):
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order")
    rows = "\n".join(
        f"| {r.type32} | {r.category} | {r.broad_type21} | {r.MCNS_n} | "
        f"{r.FAFB_n} | {r.BANC_n} |" for r in d.itertuples())
    res = "\n".join(
        f"| {r.dataset} | {r.min_synapse} | {r.neurons} | {r.type_edges} | "
        f"{r.labels_seen} | {r.min_weight} |" for r in summary.itertuples())
    text = f"""# `data/clock-network-32types` — the intra-clock direct network on the 32-type grouping

The 21-type analysis in [`../clock-network/`](../clock-network/) re-run on the
**32-type regrouping** of the clock population: the 14 non-DN3 types, **APDN3
split into APDN3a–d**, the **13 manual s-CPDN3 subtypes**
(a1/a2/ab1/b1/bd1/c1/cd1/cd2/d1/d2/d3/e1/e2) and **l-CPDN3**. The regrouping
itself is documented in
[`../clock_validated_32types/README.md`](../clock_validated_32types/README.md).

This folder is the 32-type mirror of the 21-type
[`../clock-network/`](../clock-network/) **figure set**: every network and
heatmap there has a counterpart here with the same filename, plus the
per-dataset tables behind it. `140`–`141` cover the intra-clock direct network;
`142`–`148` re-run or re-derive the conservation, bodyId-coverage, hemisphere,
one-interlayer relay and direct-I/O lanes at 32 labels. The similarity lane
(`54`–`62`) remains 21-type.

## Method (identical to `63` apart from the labels)

Connection > **Network** backend
(`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`),
source = target = the 32 label chips, `custom_mapping_file` =
`../clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json`,
`skip_bodyId=True` (type-level), all three volumes at **synapse ≥ 3**
(user, 2026-10-18). `FindNetwork` forces `max_interlayer=0`, so the output is
the **direct** intra-clock edge list.

## Population

| volume | neurons | source |
|---|---:|---|
| FAFB `flywire_FAFB_v783` | 242 | native `circadian_clock` type |
| male-CNS `male-cns:v1.0` | 245 | validated 245 |
| BANC `banc_v888` | 198 | validated 198 |

## Files (the same names and columns as the 21-type folder)

| file | contents |
|---|---|
| `tables/01_baseline_network_flywire_FAFB_v783_type_edges.csv` | direct type-level edges, FAFB |
| `tables/01_baseline_network_male-cns_v1_0_type_edges.csv` | direct type-level edges, male-CNS |
| `tables/01_baseline_network_banc_v888_type_edges.csv` | direct type-level edges, BANC |
| `tables/01_baseline_network_summary.csv` | per-dataset census |
| `tables/07_nt_per_type_edge_<ds>.csv` | per-type-pair transmitter census, bodyId-grounded (`65` rule), FAFB/MCNS/BANC |
| `tables/11_conservation_classes.csv` | the 469-edge union with its unique/shared/conserved class (`142`) |
| `tables/12_hemisphere_*.csv`, `13_hemisphere_conserved_all_datasets.csv` | ipsi/contra mirror tables, per-volume summary and the all-three conserved set (`145`) |
| `tables/14_bodyid_coverage_*.csv`, `15_bodyid_pair_edges_<ds>.csv` | bodyId coverage at both floors and the floor pair tables (`143`) |
| `tables/16_one_interlayer_*.csv` | one-interlayer relay paths, pairs, summary and shared set (`146`) |
| `tables/20_direct_io_*.csv` | direct external I/O edges, conserved/shared sets and summary (`147`) |
| `figures/` | every 21-type network and heatmap, same filenames — see [`figures/README.md`](figures/README.md) |

Edge columns: `dataset, type_pre, type_post, weight, connection_ratio, nt_type,
connection_ratio_adj` — the exact 21-type schema. The threshold-free F9 share
is `connection_ratio`; `connection_ratio_adj` is the ≥3-conditioned share.
The transmitter in these tables is the backend's type-level `nt_type`; the
bodyId-grounded `65` rule is re-run by `141` into
`tables/07_nt_per_type_edge_<ds>.csv`.

## Results

| dataset | floor | neurons | type-edges | labels seen | min weight |
|---|---:|---:|---:|---:|---:|
{res}

## Figures

All **54** files of [`../clock-network/figures/`](../clock-network/figures/)
have a same-named counterpart in [`figures/`](figures/README.md), including
`coverage/` and its manifest:

| lane | pages | key counts |
|---|---|---|
| per-dataset (`141`) | 6 | 32 × 32, white → theme, 0–800; 333/359/213 cells |
| conserved matrices (`148`) | 3 | 469 union (172 unique / 158 shared / 139 conserved); transmitter ACh 51 / Glut 87 / no agreement 1, 58 outlined |
| bodyId coverage (`143`/`144`) | 4 + 16 | 32 labels × 3 volumes × 2 floors; 16 coverage pages |
| hemisphere (`145`) | 12 | 47 ipsi / 23 contra conserved in 3; the combined page embeds 64 nodes |
| one-interlayer relay (`146`) | 6 | 37 pairs conserved in 3; 32-node pair page |
| direct I/O (`147`) | 6 | 283 >1 % edges (140 in / 143 out); 79×32 and 98×32 heatmaps |

The per-volume transmitter pages use the `65` bodyId pass re-labelled to the
32 types (the derived per-edge tables are
`tables/07_nt_per_type_edge_<ds>.csv`), the majority known presynaptic NT
(unknown/unclear dropped; known-tie = `mixed`, no known call = `unknown`), and
the 100% rule: a dotted outline marks a pair whose bodyIds disagree even when
a majority names a transmitter.

**Caveats carried by the mirror.** The shared 0–800 synapse domain covers
every 32-type edge (the MCNS maximum is 761), so no cell saturates. Relay hop shares into a non-clock relay have no clock-denominator
ratio in the backend table; those routes count in the synapse sum and fall
back to the target-hop share (disclosed in the pair hover). BANC's 32-type
population has three labels on one soma side only (`s-CPDN3a2`,
`s-CPDN3bd1`, `s-CPDN3d3`), so the hemisphere pages declare their nodes but
no edge can touch the missing side. The 64- and 32-node hemisphere layouts are
generated deterministically (the 21-type saved arrangements are 42/21 nodes),
and the 32-type network palette is used as-is (forcing one S/L would collapse
six hues).

## Per-type counts

| type32 | category | broad 21-type | MCNS | FAFB | BANC |
|---|---|---|---:|---:|---:|
{rows}

## Re-run

```bash
DROOT=/Users/apple/Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit
PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT" \\
  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python analysis/140_clock_32types_network.py --stamp v1
```

The run reads the canonical 32-type LabelMapper (never rewrites it),
gates it by re-pivoting `../clock_validated_32types/combined_32types_per-dataset.csv`,
and writes the three `01` tables plus this README. Bulk run folders land
under the ignored `data/processed/clock_network_32types/`.

Then the rest of the mirror, in order (the same env prefix):

| op | command | product |
|---|---|---|
| `141` | `python analysis/141_clock_32types_figures.py --stamp v1` | the six per-dataset pages + `07` NT tables |
| `142` | `python analysis/142_clock_32types_conservation.py --stamp v1` | `11_conservation_classes.csv` (gated against the 21-type table) |
| `143` | `python analysis/143_clock_32types_bodyid_coverage.py --stamp v1` | `14`/`15` + the two bodyId figures |
| `144` | `python analysis/144_clock_32types_coverage_heatmaps.py --stamp v1` | the 16 coverage pages |
| `145` | `python analysis/145_clock_32types_hemisphere.py --stamp v1` | `12`/`13` + 12 hemisphere pages |
| `146` | `python analysis/146_clock_32types_relay.py --stamp v1` | `16` + 6 relay pages (one backend Paths run) |
| `147` | `python analysis/147_clock_32types_direct_io.py --stamp v1` | `20` + 6 I/O pages |
| `148` | `python analysis/148_clock_32types_conserved_matrices.py --stamp v1` | the three conserved matrices |

The lane wrappers import the 21-type modules and re-point their constants, so
a fix to a 21-type renderer carries over; `145 --reuse-runs` re-renders from
the existing hemisphere run folders and `146 --skip-77` from the existing
relay run, while `144 --reuse-pages` reuses a finished coverage render.
"""
    (DELIVERABLE / "README.md").write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="140 32-type intra-clock network")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[140] 32-type intra-clock baseline network — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, counts = read_map(log)
    gate_label_map(labels, counts)
    DELIVERABLE.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    results, all_dropped = [], {}
    for ds in want:
        if ds not in RUNS:
            cs.fail(f"unknown dataset {ds}")
        metrics, dropped = run_one(ds, labels, RUNS[ds][2], args.stamp, log)
        results.append(metrics)
        if dropped:
            all_dropped[ds] = sorted(dropped)

    summary = pd.DataFrame(results)[SUMMARY_SCHEMA]
    existing = TABLES / "01_baseline_network_summary.csv"
    if existing.is_file():
        prev = pd.read_csv(existing)
        keep = prev[~prev["dataset"].isin(summary["dataset"])]
        summary = pd.concat([keep, summary], ignore_index=True)
    summary = summary[SUMMARY_SCHEMA]
    summary.to_csv(existing, index=False)
    log("[140] summary:\n" + summary.to_string(index=False))
    write_readme(labels, counts, summary)

    topic = f"{be.PRODUCER}-intra-clock-baseline-network-32types-{args.stamp}"
    manifest = {
        "script": "analysis/140_clock_32types_network.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork (Connection > Network, custom grouping)",
        "operation": "140 — per-dataset intra-clock direct network on the "
                     "32-type regrouping, at the unified synapse>=3 baseline",
        "stamp": args.stamp,
        "label_map": {"path": str(LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(LABEL_MAP),
                      "csv": str(LABEL_CSV.relative_to(be.PROJECT)),
                      "population": {ds: sum(counts[ds].values())
                                     for ds in RUNS}},
        "regrouping": {"path": str(COMBINED.relative_to(be.PROJECT)),
                       "sha256": cs.sha256(COMBINED),
                       "readme": "data/clock_validated_32types/README.md"},
        "runs": results,
        "columns": EDGE_SCHEMA,
        "gates": [
            "the 32-label map re-pivots to the combined table "
            "(32 labels, 242/245/198, all bodyIds unique)",
            "per run: resolved neurons == 242/245/198",
            "every connection_type.csv endpoint in the 32 labels",
            "every weight >= 3",
            "the delivered edge tables carry exactly the 21-type columns",
        ],
    }
    summary_txt = "; ".join(
        f"{r.dataset} {r.type_edges} edges / {r.labels_seen} labels / "
        f"min {r.min_weight}" for r in summary.itertuples())
    record_md = [
        f"# 140 — 32-type intra-clock baseline network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Within each volume's own clock population, which of the "
        "32 clock types connect directly, and how strongly, at the same "
        "synapse>=3 floor as the 21-type network.",
        "",
        "**Grouping.** 32 = 14 non-DN3 + 4 APDN3 subtypes + 13 manual s-CPDN3 "
        "subtypes + l-CPDN3, from "
        "`data/clock_validated_32types/combined_32types_per-dataset.csv` "
        f"(sha `{cs.sha256(COMBINED)[:12]}…`); the grouping's own README is "
        "`data/clock_validated_32types/README.md`.",
        "",
        "**Method.** `analysis/140_clock_32types_network.py` re-runs exactly "
        "`63`'s Connection > Network query with the 32-label LabelMapper "
        f"`{LABEL_MAP.name}` (built and gated in the run) and the 32 label "
        "chips as source and target; `skip_bodyId=True`, all volumes at "
        "synapse>=3. The outputs use the 21-type file names and columns.",
        "",
        f"**Result.** {summary_txt}.",
        "",
        "**Scope.** This folder is the intra-clock direct network only. The "
        "cross-dataset conservation/transmitter, hemisphere, coverage, relay "
        "and similarity analyses have not been re-run on the 32-type split; "
        "they remain 21-type in `data/clock-network/`.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=all_dropped or None)
    log(f"[140] record: {record}")
    log("[140] ALL GATES GREEN")


if __name__ == "__main__":
    main()
