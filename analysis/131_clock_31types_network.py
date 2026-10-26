#!/usr/bin/env python
"""131 — the intra-clock direct network on the 31-type grouping.

Question
    Within each volume's own clock population, which of the **31 clock types**
    (the 21-type set with APDN3 split into a–d and s-CPDN3 into a1/ab1/b1/
    bd1/c1/cd1/cd2/d1/d2/e1/e2) connect directly to which, and how strongly?
    This is the intra-clock induced sub-network (source = target = the clock
    set) at the same synapse ≥ 3 floor as `63`.

How
    File-for-file the same analysis as `63`, with the ONLY change being the
    label map: the three Connection > Network runs
    (`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`)
    use a 31-label LabelMapper derived from the regrouping result
    `data/clock_validated_31types/combined_31types_per-dataset.csv`
    (`custom_mapping_file`), and the query is the 31 label chips. The backend
    forces max_interlayer=0; `skip_bodyId=True` keeps the output type-level.

Inputs
    `data/clock_validated_31types/combined_31types_per-dataset.csv` — the
        regrouping's bodyIds per type per volume (31 rows; 245/242/198).
    `data/clock_validated_31types/*_31types.csv` — the per-neuron tables the
        combined file was built from (cited, not re-read here).
    DROCAT per-dataset connection caches (`cache/<ds>/connections.parquet`).

Outputs
    `data/clock_validated_31types/LabelMapper_clock_31types_FAFB-MCNS-BANC.json`
        — `drocat_custom_groups/v1`, the 31 labels and their per-dataset
        members (the map this run uses).
    `.../LabelMapper_clock_31types_FAFB-MCNS-BANC.csv` — the legacy
        `std_label` grammar for the same map.
    `data/clock-network-31types/tables/01_baseline_network_<ds>_type_edges.csv`
        — `dataset, type_pre, type_post, weight, connection_ratio, nt_type,
        connection_ratio_adj` (the exact 21-type schema).
    `data/clock-network-31types/tables/01_baseline_network_summary.csv` — the
        same summary columns as the 21-type folder.
    `data/clock-network-31types/README.md` — scope, method, files, measured
        results and the per-type counts.
    `records/<date>_type_mapper-intra-clock-baseline-network-31types-<stamp>/`.

Gates — refuse
    the 31-label map re-pivots to the combined table (31 labels; per-dataset
    members and counts identical; 242/245/198; every bodyId unique across the
    whole map); per run the resolved neuron count equals its dataset's total;
    every `connection_type.csv` endpoint is one of the 31 labels; every weight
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

VALIDATED31 = be.PROJECT / "data" / "clock_validated_31types"
COMBINED = VALIDATED31 / "combined_31types_per-dataset.csv"
LABEL_MAP = VALIDATED31 / "LabelMapper_clock_31types_FAFB-MCNS-BANC.json"
LABEL_CSV = VALIDATED31 / "LabelMapper_clock_31types_FAFB-MCNS-BANC.csv"
DELIVERABLE = be.PROJECT / "data" / "clock-network-31types"
TABLES = DELIVERABLE / "tables"
RUNS_DIR = be.PROCESSED / "clock_network_31types"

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
    """Derive the 31-label LabelMapper from the regrouping's combined table."""
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order").reset_index(drop=True)
    labels = d["type31"].tolist()
    if len(labels) != 31 or len(set(labels)) != 31:
        cs.fail(f"{COMBINED.name}: {len(labels)} labels, expected 31 unique")
    members, counts = {}, {}
    for ds, (_abbrev, _floor, expected, col) in RUNS.items():
        ids, ns = [], []
        for r in d.itertuples():
            raw = getattr(r, f"{col}_bodyIds")
            want = int(getattr(r, f"{col}_n"))
            got = [x.strip() for x in str(raw).split(";") if x.strip()]
            if len(got) != want:
                cs.fail(f"{r.type31}/{ds}: {len(got)} bodyIds, column says {want}")
            if len(set(got)) != len(got):
                cs.fail(f"{r.type31}/{ds}: duplicated bodyId inside the type")
            ids.append(got)
            ns.append(len(got))
        if sum(ns) != expected:
            cs.fail(f"{ds}: {sum(ns)} neurons, expected {expected}")
        members[ds] = ids
        counts[ds] = {t: n for t, n in zip(labels, ns)}
    everything = [b for ds in members for lst in members[ds] for b in lst]
    if len(everything) != len(set(everything)):
        cs.fail("a bodyId appears in more than one 31-type label")
    meta = {
        "updated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "origin": "clock-production/analysis/131_clock_31types_network.py",
        "basis": "31-type regrouping: 14 non-DN3 + 4 APDN3 + 12 s-CPDN3 + "
                 "l-CPDN3 (data/clock_validated_31types/README.md)",
        "sources": [str(COMBINED.relative_to(be.PROJECT)),
                    "data/clock_validated_31types/MCNS_validated_245_31types.csv",
                    "data/clock_validated_31types/BANC_validated_198_31types.csv",
                    "data/clock_validated_31types/clock_31types_dictionary.csv"],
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
    log(f"[131] label map: {len(labels)} labels / "
        + ", ".join(f"{ds} {meta['population'][ds]}" for ds in RUNS))
    return labels, counts


def gate_label_map(labels, counts):
    """Load the written map and re-pivot it against the combined table."""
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
    if list(d.sort_values("_order")["type31"]) != labels:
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
        "custom_source_name": "clock_31types",
        "separate_hemispheres": False,
        "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False,
        "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[131] {dataset_key} -> {saveas.name} (min_synapse={min_syn}, "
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
        cs.fail(f"{dataset_key}: edges outside the 31 labels: "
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
    log(f"[131]   OK neurons={metrics['neurons']} type_edges={metrics['type_edges']} "
        f"labels={metrics['labels_seen']}/31 min_weight={metrics['min_weight']}")
    return metrics, dropped


def write_readme(labels, counts, summary):
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order")
    rows = "\n".join(
        f"| {r.type31} | {r.category} | {r.broad_type21} | {r.MCNS_n} | "
        f"{r.FAFB_n} | {r.BANC_n} |" for r in d.itertuples())
    res = "\n".join(
        f"| {r.dataset} | {r.min_synapse} | {r.neurons} | {r.type_edges} | "
        f"{r.labels_seen} | {r.min_weight} |" for r in summary.itertuples())
    text = f"""# `data/clock-network-31types` — the intra-clock direct network on the 31-type grouping

The 21-type analysis in [`../clock-network/`](../clock-network/) re-run on the
**31-type regrouping** of the clock population: the 14 non-DN3 types, **APDN3
split into APDN3a–d**, the **12 manual s-CPDN3 subtypes**
(a1/a2/ab1/b1/bd1/c1/cd1/cd2/d1/d2/e1/e2) and **l-CPDN3**. The regrouping
itself is documented in
[`../clock_validated_31types/README.md`](../clock_validated_31types/README.md).

This folder is the 31-type mirror of the 21-type
[`../clock-network/`](../clock-network/) **figure set**: every network and
heatmap there has a counterpart here with the same filename, plus the
per-dataset tables behind it. `131`–`132` cover the intra-clock direct network;
`133`–`139` re-run or re-derive the conservation, bodyId-coverage, hemisphere,
one-interlayer relay and direct-I/O lanes at 31 labels. The similarity lane
(`54`–`62`) remains 21-type.

## Method (identical to `63` apart from the labels)

Connection > **Network** backend
(`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`),
source = target = the 31 label chips, `custom_mapping_file` =
`../clock_validated_31types/LabelMapper_clock_31types_FAFB-MCNS-BANC.json`,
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
| `tables/11_conservation_classes.csv` | the 444-edge union with its unique/shared/conserved class (`133`) |
| `tables/12_hemisphere_*.csv`, `13_hemisphere_conserved_all_datasets.csv` | ipsi/contra mirror tables, per-volume summary and the all-three conserved set (`136`) |
| `tables/14_bodyid_coverage_*.csv`, `15_bodyid_pair_edges_<ds>.csv` | bodyId coverage at both floors and the floor pair tables (`134`) |
| `tables/16_one_interlayer_*.csv` | one-interlayer relay paths, pairs, summary and shared set (`137`) |
| `tables/20_direct_io_*.csv` | direct external I/O edges, conserved/shared sets and summary (`138`) |
| `figures/` | every 21-type network and heatmap, same filenames — see [`figures/README.md`](figures/README.md) |

Edge columns: `dataset, type_pre, type_post, weight, connection_ratio, nt_type,
connection_ratio_adj` — the exact 21-type schema. The threshold-free F9 share
is `connection_ratio`; `connection_ratio_adj` is the ≥3-conditioned share.
The transmitter in these tables is the backend's type-level `nt_type`; the
bodyId-grounded `65` rule is re-run by `132` into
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
| per-dataset (`132`) | 6 | 31 × 31, white → theme, 0–800; 319/339/205 cells |
| conserved matrices (`139`) | 3 | 444 union (162 unique / 145 shared / 137 conserved); transmitter ACh 50 / Glut 86 / no agreement 1, 56 outlined |
| bodyId coverage (`134`/`135`) | 4 + 16 | 31 labels × 3 volumes × 2 floors; 16 coverage pages |
| hemisphere (`136`) | 12 | 47 ipsi / 22 contra conserved in 3; the combined page embeds 62 nodes |
| one-interlayer relay (`137`) | 6 | 38 pairs conserved in 3; 31-node pair page |
| direct I/O (`138`) | 6 | 285 >1 % edges (137 in / 148 out); 79×31 and 99×31 heatmaps |

The per-volume transmitter pages use the `65` bodyId pass re-labelled to the
31 types (the derived per-edge tables are
`tables/07_nt_per_type_edge_<ds>.csv`), the majority known presynaptic NT
(unknown/unclear dropped; known-tie = `mixed`, no known call = `unknown`), and
the 100% rule: a dotted outline marks a pair whose bodyIds disagree even when
a majority names a transmitter.

**Caveats carried by the mirror.** The 0–800 synapse domain is kept from the
21-type pages, so weights above 800 saturate (the 31-type MCNS table reaches
1,136). Relay hop shares into a non-clock relay have no clock-denominator
ratio in the backend table; those routes count in the synapse sum and fall
back to the target-hop share (disclosed in the pair hover). BANC's 31-type
population has three labels on one soma side only (`s-CPDN3a2`,
`s-CPDN3bd1`, `s-CPDN3d2`), so the hemisphere pages declare their nodes but
no edge can touch the missing side. The 62- and 31-node hemisphere layouts are
generated deterministically (the 21-type saved arrangements are 42/21 nodes),
and the 31-type network palette is used as-is (forcing one S/L would collapse
six hues).

## Per-type counts

| type31 | category | broad 21-type | MCNS | FAFB | BANC |
|---|---|---|---:|---:|---:|
{rows}

## Re-run

```bash
DROOT=/Users/apple/Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit
PYTHONNOUSERSITE=1 PYTHONPATH="$DROOT/src:$DROOT" \\
  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python analysis/131_clock_31types_network.py --stamp v1
```

The run regenerates the 31-type LabelMapper from
`../clock_validated_31types/combined_31types_per-dataset.csv`, gates the
re-pivot, and writes the three tables plus this README. Bulk run folders land
under the ignored `data/processed/clock_network_31types/`.

Then the rest of the mirror, in order (the same env prefix):

| op | command | product |
|---|---|---|
| `132` | `python analysis/132_clock_31types_figures.py --stamp v1` | the six per-dataset pages + `07` NT tables |
| `133` | `python analysis/133_clock_31types_conservation.py --stamp v1` | `11_conservation_classes.csv` (gated against the 21-type table) |
| `134` | `python analysis/134_clock_31types_bodyid_coverage.py --stamp v1` | `14`/`15` + the two bodyId figures |
| `135` | `python analysis/135_clock_31types_coverage_heatmaps.py --stamp v1` | the 16 coverage pages |
| `136` | `python analysis/136_clock_31types_hemisphere.py --stamp v1` | `12`/`13` + 12 hemisphere pages |
| `137` | `python analysis/137_clock_31types_relay.py --stamp v1` | `16` + 6 relay pages (one backend Paths run) |
| `138` | `python analysis/138_clock_31types_direct_io.py --stamp v1` | `20` + 6 I/O pages |
| `139` | `python analysis/139_clock_31types_conserved_matrices.py --stamp v1` | the three conserved matrices |

The lane wrappers import the 21-type modules and re-point their constants, so
a fix to a 21-type renderer carries over; `136 --reuse-runs` re-renders from
the existing hemisphere run folders and `137 --skip-77` from the existing
relay run, while `135 --reuse-pages` reuses a finished coverage render.
"""
    (DELIVERABLE / "README.md").write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="131 31-type intra-clock network")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[131] 31-type intra-clock baseline network — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, counts = build_label_map(log)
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
    log("[131] summary:\n" + summary.to_string(index=False))
    write_readme(labels, counts, summary)

    topic = f"{be.PRODUCER}-intra-clock-baseline-network-31types-{args.stamp}"
    manifest = {
        "script": "analysis/131_clock_31types_network.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork (Connection > Network, custom grouping)",
        "operation": "131 — per-dataset intra-clock direct network on the "
                     "31-type regrouping, at the unified synapse>=3 baseline",
        "stamp": args.stamp,
        "label_map": {"path": str(LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(LABEL_MAP),
                      "csv": str(LABEL_CSV.relative_to(be.PROJECT)),
                      "population": {ds: sum(counts[ds].values())
                                     for ds in RUNS}},
        "regrouping": {"path": str(COMBINED.relative_to(be.PROJECT)),
                       "sha256": cs.sha256(COMBINED),
                       "readme": "data/clock_validated_31types/README.md"},
        "runs": results,
        "columns": EDGE_SCHEMA,
        "gates": [
            "the 31-label map re-pivots to the combined table "
            "(31 labels, 242/245/198, all bodyIds unique)",
            "per run: resolved neurons == 242/245/198",
            "every connection_type.csv endpoint in the 31 labels",
            "every weight >= 3",
            "the delivered edge tables carry exactly the 21-type columns",
        ],
    }
    summary_txt = "; ".join(
        f"{r.dataset} {r.type_edges} edges / {r.labels_seen} labels / "
        f"min {r.min_weight}" for r in summary.itertuples())
    record_md = [
        f"# 131 — 31-type intra-clock baseline network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Within each volume's own clock population, which of the "
        "31 clock types connect directly, and how strongly, at the same "
        "synapse>=3 floor as the 21-type network.",
        "",
        "**Grouping.** 31 = 14 non-DN3 + 4 APDN3 subtypes + 12 manual s-CPDN3 "
        "subtypes + l-CPDN3, from "
        "`data/clock_validated_31types/combined_31types_per-dataset.csv` "
        f"(sha `{cs.sha256(COMBINED)[:12]}…`); the grouping's own README is "
        "`data/clock_validated_31types/README.md`.",
        "",
        "**Method.** `analysis/131_clock_31types_network.py` re-runs exactly "
        "`63`'s Connection > Network query with the 31-label LabelMapper "
        f"`{LABEL_MAP.name}` (built and gated in the run) and the 31 label "
        "chips as source and target; `skip_bodyId=True`, all volumes at "
        "synapse>=3. The outputs use the 21-type file names and columns.",
        "",
        f"**Result.** {summary_txt}.",
        "",
        "**Scope.** This folder is the intra-clock direct network only. The "
        "cross-dataset conservation/transmitter, hemisphere, coverage, relay "
        "and similarity analyses have not been re-run on the 31-type split; "
        "they remain 21-type in `data/clock-network/`.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=all_dropped or None)
    log(f"[131] record: {record}")
    log("[131] ALL GATES GREEN")


if __name__ == "__main__":
    main()
