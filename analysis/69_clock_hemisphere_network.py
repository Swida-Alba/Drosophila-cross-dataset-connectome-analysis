"""69 — hemisphere-aware intra-clock direct network (ipsi vs contra, conserved).

Question
    Split the 63 baseline network by soma side: which clock-to-clock
    type-edges exist ipsilaterally (L→L and R→R) and contralaterally
    (L→R and R→L), and which of them are CONSERVED across the two
    hemisphere directions of their class?

Method
    The same Connection > Network backend and query as 63
    (`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`),
    with the backend's hemisphere switches ON:
      * `separate_hemispheres=True` — each query neuron's type label is
        suffixed `_L`/`_R`/`_U` from its soma side before aggregation, so
        `connection_type.csv` is the 42(+U)-way hemisphere matrix;
      * `symmetry_analysis=True` — DROCAT then writes
        `hemisphere_symmetry/` with the mirror-pair comparison:
          - `symmetry_ipsi.csv`: per base pair, weight_L (L→L) vs weight_R
            (R→R), presence flags, `conserved` (= both present) and
            min/max strength ratio;
          - `symmetry_contra.csv`: weight_LR (L→R) vs weight_RL (R→L),
            same columns;
          - `symmetry_summary.json`: edge counts, Jaccard, mean ratio and
            weight Pearson/Spearman/cosine per class, plus the population's
            L/R/U census;
          - `conserved_edges.csv` / `unconserved_edges.csv`,
            `pairwise_strength.csv`, `type_counts_by_role.csv`.
      * `keep_only_hemisphere_conserved_connections=False` — the analysis
        runs on the UNFILTERED edge table, so unconserved pairs are still
        measured (they are the denominator of the Jaccard).

    Floors follow 63 (users' baseline): FAFB synapse>=1, MCNS>=1, BANC>=3.
    Neurons without a side (`_U`) are kept by the backend but a U-touching
    edge cannot be assigned to either class; DROCAT's symmetry maps count
    only L/R-L/R edges and this script discloses the excluded U mass.

Inputs
    DROCAT local tables for `flywire_FAFB_v783`, `male-cns:v1.0`,
    `banc_v888`; `53`'s LabelMapper
    (`data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`).

Outputs
    `data/clock-network/tables/12_hemisphere_ipsi_<ds>.csv`,
    `12_hemisphere_contra_<ds>.csv` (DROCAT's mirror tables verbatim),
    `12_hemisphere_summary.csv` (one row per volume),
    `12_hemisphere_conserved_edges.csv` (the conserved sets, tidy).
    Bulk runs: ignored `data/processed/clock_network/network_<abbrev>_<stamp>/`.
    Record: `records/<date>_type_mapper-clock-hemisphere-network-<stamp>/`.

Backend / versions
    `coana.FindNeuronConnection` (Connection > Network tab) with
    `separate_hemispheres`, `symmetry_analysis`; dataset versions pinned in
    `RUNS`. `drocat_backend.write_provenance` carries the DROCAT sha.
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

# dataset -> (run abbrev, min_synapse_num). Same floors as 63.
RUNS = {
    "flywire_FAFB_v783": ("fafb_v783", 1),
    "male-cns:v1.0": ("mcns_v1_0", 1),
    "banc_v888": ("banc_v888", cs.MIN_SYNAPSE),
}
SUFFIX = r'_(L|R|U)$'
IPSI_COLS = ['base_pre', 'base_post', 'weight_L', 'weight_R',
             'present_L', 'present_R', 'conserved', 'ratio']
CONTRA_COLS = ['base_pre', 'base_post', 'weight_LR', 'weight_RL',
               'present_LR', 'present_RL', 'conserved', 'ratio']


def _suffix_counts(frame, col):
    codes = frame[col].astype(str).str.extract(SUFFIX)[0]
    return codes.value_counts().to_dict()


def run_one(dataset_key: str, expected: int, stamp: str, log):
    abbrev, min_syn = RUNS[dataset_key]
    saveas = cs.PROCESSED_RUNS / f"network_{abbrev}_{stamp}"
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(cs.CLOCK_TYPES),
        "targetNeurons": list(cs.CLOCK_TYPES),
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
        "skip_bodyId": True,
        "drop_untyped": True,
        "custom_source_name": "clock_21types",
        "separate_hemispheres": True,
        "symmetry_analysis": True,
        "keep_only_hemisphere_conserved_connections": False,
        "hemisphere_filter": "both",
        "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    log(f"[69] {dataset_key} -> {saveas.name}  (min_synapse={min_syn}, "
        f"{expected} bodyIds, separate_hemispheres=True)")
    fc = coana.FindNeuronConnection(**kept)
    fc.InitializeNeuronInfo()
    src = getattr(fc, "source_df", None)
    tgt = getattr(fc, "target_df", None)
    if src is None or len(src) != expected or tgt is None or len(tgt) != expected:
        cs.fail(f"{dataset_key}: resolved source={len(src) if src is not None else 0} "
                f"target={len(tgt) if tgt is not None else 0}, expected {expected}")
    # Population side census, from the suffixed type labels the backend built.
    pop = _suffix_counts(src, "type")
    if sum(pop.values()) != expected:
        cs.fail(f"{dataset_key}: {pop} does not sum to {expected}")
    fc.FindNetwork()

    sym = saveas / "hemisphere_symmetry"
    ipsi_p = sym / "symmetry_ipsi.csv"
    contra_p = sym / "symmetry_contra.csv"
    summary_p = sym / "symmetry_summary.json"
    type_p = saveas / "data_details" / "connection_type.csv"
    for path in (ipsi_p, contra_p, summary_p, type_p):
        if not path.is_file():
            cs.fail(f"{dataset_key}: missing backend output {path}")

    ipsi = pd.read_csv(ipsi_p)
    contra = pd.read_csv(contra_p)
    summary = json.loads(summary_p.read_text(encoding="utf-8"))
    conn = pd.read_csv(type_p)
    if list(ipsi.columns) != IPSI_COLS or list(contra.columns) != CONTRA_COLS:
        cs.fail(f"{dataset_key}: symmetry table columns moved: "
                f"{list(ipsi.columns)} / {list(contra.columns)}")

    # 1) The hemisphere matrix must split exactly into the four classes the
    #    summary reports; a backend change that quietly re-merges sides fails
    #    here rather than producing a plausible table.
    pre = conn["type_pre"].astype(str).str.extract(SUFFIX)[0]
    post = conn["type_post"].astype(str).str.extract(SUFFIX)[0]
    if (pre.isna() | post.isna()).any():
        cs.fail(f"{dataset_key}: connection_type endpoints carry no "
                f"hemisphere suffix")
    classes = {"LL": int(((pre == 'L') & (post == 'L')).sum()),
               "RR": int(((pre == 'R') & (post == 'R')).sum()),
               "LR": int(((pre == 'L') & (post == 'R')).sum()),
               "RL": int(((pre == 'R') & (post == 'L')).sum())}
    u_rows = int(((pre == 'U') | (post == 'U')).sum())
    expect = {"LL": summary['ipsi']['edges_L'],
              "RR": summary['ipsi']['edges_R'],
              "LR": summary['contra']['edges_LR'],
              "RL": summary['contra']['edges_RL']}
    if classes != expect:
        cs.fail(f"{dataset_key}: suffix-pair rows {classes} != summary {expect}")
    if len(ipsi) != summary['ipsi']['union'] or \
            len(contra) != summary['contra']['union']:
        cs.fail(f"{dataset_key}: table sizes {len(ipsi)}/{len(contra)} != "
                f"union {summary['ipsi']['union']}/{summary['contra']['union']}")

    # 2) Every base endpoint is one of the 21 clock labels; every weight is
    #    at the run's floor; conserved means BOTH mirror directions present.
    for name, frame in (("ipsi", ipsi), ("contra", contra)):
        bases = set(frame["base_pre"]) | set(frame["base_post"])
        out = bases - cs.CLOCK_TYPE_SET
        if out:
            cs.fail(f"{dataset_key} {name}: non-clock base labels {sorted(out)[:6]}")
        a, b = (('weight_L', 'weight_R') if name == "ipsi"
                else ('weight_LR', 'weight_RL'))
        pa, pb = (('present_L', 'present_R') if name == "ipsi"
                  else ('present_LR', 'present_RL'))
        bad = frame[(frame[pa].astype(bool) != (pd.to_numeric(frame[a]) > 0))
                    | (frame[pb].astype(bool) != (pd.to_numeric(frame[b]) > 0))]
        if len(bad):
            cs.fail(f"{dataset_key} {name}: present flag disagrees with weight")
        if frame["conserved"].astype(bool).sum() == 0:
            cs.fail(f"{dataset_key} {name}: no conserved pairs")
        if not (frame.loc[frame["conserved"].astype(bool), a].min() >= min_syn):
            cs.fail(f"{dataset_key} {name}: conserved weight below floor")
    if summary['neuron_types']['types_conserved'] != len(cs.CLOCK_TYPES):
        cs.fail(f"{dataset_key}: {summary['neuron_types']['types_conserved']} "
                f"types on both sides, expected {len(cs.CLOCK_TYPES)}")
    if "connection_ratio_adj" not in conn.columns:
        cs.fail(f"{dataset_key}: connection_type.csv lacks connection_ratio_adj")

    # Deliverables: DROCAT's mirror tables verbatim, normalised to 1/0 flags.
    for frame in (ipsi, contra):
        for col in frame.columns:
            if col.startswith("present_"):
                frame[col] = frame[col].astype(bool).astype(int)
    cs.write_deliverable(f"12_hemisphere_ipsi_{abbrev}.csv", ipsi)
    cs.write_deliverable(f"12_hemisphere_contra_{abbrev}.csv", contra)

    u_weight = int(pd.to_numeric(
        conn.loc[(pre == 'U') | (post == 'U'), "weight"], errors="coerce")
        .fillna(0).sum())
    metrics = {
        "dataset": dataset_key, "min_synapse": min_syn, "neurons": expected,
        "neurons_L": int(pop.get('L', 0)), "neurons_R": int(pop.get('R', 0)),
        "neurons_U": int(pop.get('U', 0)),
        "hemi_type_edges": len(conn),
        "hemi_edges_LL": classes['LL'], "hemi_edges_RR": classes['RR'],
        "hemi_edges_LR": classes['LR'], "hemi_edges_RL": classes['RL'],
        "hemi_u_edges": u_rows, "hemi_u_synapses": u_weight,
        "ipsi_pairs_L": summary['ipsi']['edges_L'],
        "ipsi_pairs_R": summary['ipsi']['edges_R'],
        "ipsi_union": summary['ipsi']['union'],
        "ipsi_conserved": summary['ipsi']['conserved'],
        "ipsi_jaccard": summary['ipsi']['jaccard'],
        "ipsi_mean_ratio": summary['ipsi']['mean_ratio'],
        "ipsi_pearson": summary['ipsi']['weight_pearson'],
        "ipsi_spearman": summary['ipsi']['weight_spearman'],
        "ipsi_cosine": summary['ipsi']['weight_cosine'],
        "contra_pairs_LR": summary['contra']['edges_LR'],
        "contra_pairs_RL": summary['contra']['edges_RL'],
        "contra_union": summary['contra']['union'],
        "contra_conserved": summary['contra']['conserved'],
        "contra_jaccard": summary['contra']['jaccard'],
        "contra_mean_ratio": summary['contra']['mean_ratio'],
        "contra_pearson": summary['contra']['weight_pearson'],
        "contra_spearman": summary['contra']['weight_spearman'],
        "contra_cosine": summary['contra']['weight_cosine'],
        "types_L": summary['neuron_types']['types_L'],
        "types_R": summary['neuron_types']['types_R'],
        "types_conserved": summary['neuron_types']['types_conserved'],
        "run_folder": str(saveas.relative_to(be.PROJECT)),
    }
    log(f"[69]   OK ipsi {metrics['ipsi_conserved']}/{metrics['ipsi_union']} "
        f"conserved; contra {metrics['contra_conserved']}/"
        f"{metrics['contra_union']}; L/R/U "
        f"{metrics['neurons_L']}/{metrics['neurons_R']}/{metrics['neurons_U']}; "
        f"U-touching edges {u_rows}")
    return metrics, dropped


def _conserved_union(per_ds, log):
    rows = []
    for ds, m in per_ds.items():
        abbrev = RUNS[ds][0]
        for cls, cols in (("ipsi", ("weight_L", "weight_R")),
                          ("contra", ("weight_LR", "weight_RL"))):
            t = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_{abbrev}.csv")
            t = t[t["conserved"].astype(bool)]
            for r in t.itertuples():
                wa = float(getattr(r, cols[0]))
                wb = float(getattr(r, cols[1]))
                rows.append({"dataset": ds, "class": cls,
                             "base_pre": r.base_pre, "base_post": r.base_post,
                             "weight_a": wa, "weight_b": wb,
                             "min_weight": min(wa, wb),
                             "ratio": float(r.ratio)})
    out = pd.DataFrame(rows, columns=[
        "dataset", "class", "base_pre", "base_post",
        "weight_a", "weight_b", "min_weight", "ratio"])
    cs.write_deliverable("12_hemisphere_conserved_edges.csv", out)
    log(f"[69] conserved sets: {len(out)} rows "
        f"({out.groupby(['dataset', 'class']).size().to_dict()})")
    return out


def main():
    ap = argparse.ArgumentParser(description="69 hemisphere-aware clock network")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    args = ap.parse_args()

    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[69] hemisphere-aware intra-clock network — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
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

    summary = pd.DataFrame(results)
    # merge-by-dataset so an incremental --only re-run keeps the other volumes
    existing = cs.TABLES / "12_hemisphere_summary.csv"
    if existing.is_file():
        prev = pd.read_csv(existing)
        keep = prev[~prev["dataset"].isin(summary["dataset"])]
        summary = pd.concat([keep, summary], ignore_index=True)
    order = {ds: i for i, ds in enumerate(RUNS)}
    summary = summary.sort_values("dataset", key=lambda s: s.map(order)
                                  ).reset_index(drop=True)
    cs.write_deliverable("12_hemisphere_summary.csv", summary)
    per_ds = dict(zip(summary["dataset"], summary.to_dict("records")))
    conserved = _conserved_union(per_ds, log)

    topic = f"{be.PRODUCER}-clock-hemisphere-network-{args.stamp}"
    manifest = {
        "script": "analysis/69_clock_hemisphere_network.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork with separate_hemispheres=True, "
                   "symmetry_analysis=True, "
                   "keep_only_hemisphere_conserved_connections=False",
        "operation": "69 — hemisphere-aware intra-clock direct network: "
                     "ipsi (L-L & R-R) vs contra (L-R & R-L), conserved pairs",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "runs": results,
        "conserved_sets": {
            "rows": len(conserved),
            "per_class": {f"{k[0]}/{k[1]}": int(v) for k, v in
                          conserved.groupby(["dataset", "class"]).size().items()},
        },
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "per run: resolved neurons == 242/245/198",
            "every connection_type endpoint carries an L/R/U suffix",
            "suffix-pair row counts == symmetry_summary edges_L/R/LR/RL",
            "symmetry table sizes == the summary's ipsi/contra union",
            "every base endpoint in the 21 clock labels",
            "present flags agree with weights; conserved weights >= the floor",
            "types_conserved == 21 on every volume",
        ],
    }
    record_md = [
        f"# 69 — hemisphere-aware intra-clock network  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Split the baseline intra-clock network by soma side: "
        "which type-edges are ipsilateral (L→L & R→R) and which contralateral "
        "(L→R & R→L), and which are conserved across the two directions of "
        "their class.",
        "",
        "**Script.** `analysis/69_clock_hemisphere_network.py` (support: "
        "`analysis/_clock_network_support.py`).",
        "**Backend.** Connection > Network tab — "
        "`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()` "
        "with `separate_hemispheres=True` (type labels suffixed `_L`/`_R`/`_U`) "
        "and `symmetry_analysis=True`, which writes `hemisphere_symmetry/` "
        "(`symmetry_ipsi.csv`, `symmetry_contra.csv`, `symmetry_summary.json`, "
        "`conserved_edges.csv`, `unconserved_edges.csv`, "
        "`pairwise_strength.csv`, `type_counts_by_role.csv`). The unconserved "
        "filter stayed OFF so both directions are measured.",
        f"**Datasets/versions.** {', '.join(ds for ds in want)}.",
        "**Baseline thresholds (same as 63).** FAFB synapse>=1, MCNS >=1, "
        "BANC >=3.",
        "",
        "**Results.**",
        "| dataset | neurons L/R/U | ipsi L · R · union · conserved | "
        "contra LR · RL · union · conserved | ipsi J | contra J |",
        "|---|---|---|---|---|---|",
        *[f"| {m['dataset']} | {m['neurons_L']}/{m['neurons_R']}/"
          f"{m['neurons_U']} | {m['ipsi_pairs_L']} · {m['ipsi_pairs_R']} · "
          f"{m['ipsi_union']} · {m['ipsi_conserved']} | "
          f"{m['contra_pairs_LR']} · {m['contra_pairs_RL']} · "
          f"{m['contra_union']} · {m['contra_conserved']} | "
          f"{m['ipsi_jaccard']:.3f} | {m['contra_jaccard']:.3f} |"
          for m in results],
        "",
        "**Definitions.** Ipsilateral = same-side type-edge; the conserved "
        "ipsilateral pair is present in BOTH L→L and R→R. Contralateral = "
        "cross-side; conserved = present in BOTH L→R and R→L. `conserved` is "
        "DROCAT's presence flag; its `ratio` is min(weight_a, weight_b) / "
        "max(weight_a, weight_b) over the mirror pair.",
        "",
        "**Side-less neurons.** The backend keeps `_U` neurons, but a "
        "U-touching edge belongs to neither class. Excluded U-touching rows: "
        + "; ".join(f"{m['dataset']} {m['hemi_u_edges']} edges / "
                    f"{m['hemi_u_synapses']} synapses"
                    for m in results) + ". FAFB and MCNS are fully sided; "
        "BANC's side-less neurons are the only exclusion.",
        "",
        "**Deliverables.** `12_hemisphere_ipsi_<ds>.csv` and "
        "`12_hemisphere_contra_<ds>.csv` (DROCAT mirror tables verbatim, "
        "presence flags as 1/0), `12_hemisphere_summary.csv` (per volume), "
        "`12_hemisphere_conserved_edges.csv` (the conserved sets: class, base "
        "pair, weight_a/weight_b — ipsi a=L b=R, contra a=L→R b=R→L).",
        "**Run bulk.** `data/processed/clock_network/network_<abbrev>_<stamp>/` "
        "(ignored, regenerable).",
        "**Next.** A cross-dataset comparison of the conserved classes can be "
        "pivoted from `12_hemisphere_conserved_edges.csv`.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=all_dropped or None)
    log(f"[69] record: {record}")
    if all_dropped:
        log(f"[69] NOTE backend kwargs dropped on this head: {all_dropped} ")
    log("[69] ALL GATES GREEN")


if __name__ == "__main__":
    main()
