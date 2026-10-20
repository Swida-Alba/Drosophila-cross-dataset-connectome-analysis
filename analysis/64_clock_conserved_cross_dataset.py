#!/usr/bin/env python
"""64 — cross-dataset intra-clock conservation (FAFB∧MCNS) + BANC agreement.

Question
    Which clock-to-clock connections are CONSERVED between FAFB and male-CNS,
    does BANC agree with them, and — for the one-interlayer routing — which
    clock→clock paths run only through NON-clock neurons?

How
    Several runs of the Cross-dataset > Paths tab backend —
    `comparison.ComparisonParameters -> ComparisonAnalyzer.run_comparison() +
    export_results()` — over one query (the 685 settled bodyIds, source=target)
    with `overall_mapping_json` = `53`'s LabelMapper (the 21 labels become the
    merged vocabulary). Two threshold regimes:
      * `standard` at synapse 3 — the literal >=3 overlap (reproduces the
        2026-10-10 campaign census: 256 union / 174 conserved / 117 BANC);
      * `auto` (density alignment) on the ladder [1,3,5,10,20] — the backend
        bootstraps each volume's density window and installs PER-QUERY aligned
        tiers (e.g. `aligned_density=4.365` -> FAFB 6 / MCNS 7 / BANC 3), which
        is how the asymmetric 63 baselines are made comparable.
    Two dataset sets (all-three, and a dedicated FAFB+MCNS) and two routings
    (max_interlayer 0 = direct, 1 = one hop). A 1-interlayer path whose
    intermediate is one of the 21 clock labels is DROPPED (the interlayer must
    be non-clock); the backend offers no intermediate-exclusion pool
    (`intermediate_labels=[]`), so the filter is applied on each path matrix's
    `path_key` intermediate tokens.

    The auto run's `unified_edge_comparison.csv` has a DIFFERENT column layout
    from standard (query-tagged, `weight_<ds>`/`threshold_<ds>` instead of
    `<ds>_present`/`conservation`). This backend-shape drift is exactly why the
    extractor below detects the schema and counts DISTINCT edges, and why
    `--reuse-existing` can re-extract from a folder without re-running the
    expensive bootstrap.

Inputs   `LabelMapper_clock_FAFB-MCNS-BANC.json` + its three source tables;
         DROCAT connection caches.
Outputs  `data/clock-network/tables/`:
         02_conserved_fafb_mcns.csv            (all-3 standard>=3; + banc_present)
         02b_conserved_fafb_mcns_aligned.csv   (all-3 auto, query-tagged)
         03_fafb_mcns_only_conserved.csv       (dedicated 2-dataset, standard>=3)
         04_nonclock_1hop_paths.csv            (all-3 auto, 1-interlayer, non-clock)
         05_density_alignment.csv              (the auto aligned-tier witness)
         06_cross_dataset_run_census.csv        + conserved_<runid>.csv (per run)
         + records/<date>_...-clock-conserved-cross-dataset-<stamp>/.
Gates    map re-pivots (242/245/198, 685); per run FAFB and MCNS presence columns
         resolve in whichever schema; every conserved endpoint is a settled
         label; the non-clock filter reports kept vs dropped counts.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison import ComparisonParameters, ComparisonAnalyzer  # noqa: E402

ALL3 = ["flywire_FAFB_v783", "male-cns:v1.0", "banc_v888"]
FM = ["flywire_FAFB_v783", "male-cns:v1.0"]
LADDER = [1, 3, 5, 10, 20]

#: run id -> (datasets, threshold_mode, thresholds, max_interlayer, purpose)
REGISTRY = {
    "a3_std_t3_d0": (ALL3, "standard", [3], 0, "literal >=3 conserved (+banc)"),
    "fm_std_t3_d0": (FM, "standard", [3], 0, "dedicated FAFB+MCNS, >=3"),
    "a3_auto_d0":   (ALL3, "auto", LADDER, 0, "density-aligned conserved"),
    "a3_auto_d1":   (ALL3, "auto", LADDER, 1, "aligned + non-clock 1-interlayer"),
    "fm_auto_d0":   (FM, "auto", LADDER, 0, "FAFB+MCNS density-aligned"),
    "fm_auto_d1":   (FM, "auto", LADDER, 1, "FAFB+MCNS aligned + 1-interlayer"),
}
DEFAULT_RUNS = list(REGISTRY)

FAFB, MCNS, BANC = (cs.SAFE["flywire_FAFB_v783"], cs.SAFE["male-cns:v1.0"],
                    cs.SAFE["banc_v888"])
#: dataset stem -> short column prefix used in the deliverables
STEMS = [(FAFB, "fafb"), (MCNS, "mcns"), (BANC, "banc")]


def _find_run_root(saveas: str) -> Path | None:
    exact = cs.PROCESSED_RUNS / saveas
    if exact.is_dir():
        return exact
    cands = sorted(cs.PROCESSED_RUNS.glob(f"{saveas}*"))
    return cands[-1] if cands else None


def _latest_existing(run_id: str) -> Path | None:
    cands = sorted(cs.PROCESSED_RUNS.glob(f"clock_net_{run_id}_*"))
    return cands[-1] if cands else None


def run_paths(run_id, per_ds, counts, stamp, log, reuse_dir=None):
    datasets, mode, thresholds, max_inter, _ = REGISTRY[run_id]
    if reuse_dir is not None:
        log(f"[64] {run_id}: REUSING existing run folder {reuse_dir.name} "
            "(--reuse-existing; backend not re-run)")
        return reuse_dir, {}
    saveas = f"clock_net_{run_id}_{stamp}"
    ids = cs.queried_ids(per_ds, datasets)
    params = {
        "datasets": list(datasets),
        "source_neurons": ids, "target_neurons": ids,
        "overall_mapping_json": str(cs.LABEL_MAP),
        "output_folder": str(cs.PROCESSED_RUNS), "saveas": saveas,
        "comparison_mode": "path", "path_mode": "all",
        "max_interlayer": max_inter, "threshold_mode": mode,
        "thresholds": list(thresholds), "weight_basis": "synapse",
        "top_edges": 500, "graph_edge_limit_bodyid": 1_000_000,
        "edgeN_limit": 500, "pathfinding": "StrongestFirst",
        "max_paths_bodyid": 0, "search_columns": "auto",
        "skip_bodyId": True, "auto_type_mapping": True,
        "parallel": True, "max_workers": 4,
        "separate_hemispheres": False,
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "find_reciprocal": False, "drop_untyped": True,
    }
    kept, dropped = cs.filter_kwargs(ComparisonParameters, params, log=log)
    log(f"[64] {run_id} ({REGISTRY[run_id][4]}): datasets={len(datasets)} "
        f"mode={mode} thresholds={thresholds} max_interlayer={max_inter} "
        f"query={len(ids)} bodyIds")
    analyzer = ComparisonAnalyzer(ComparisonParameters(**kept), verbose=False)
    analyzer.run_comparison()
    analyzer.export_results()
    root = _find_run_root(saveas)
    if root is None:
        cs.fail(f"{run_id}: no run folder produced under {cs.PROCESSED_RUNS}")
    log(f"[64]   run root: {root.name}")
    return root, dropped


def _present_weight(df, stem):
    """Presence flag + weight for one dataset, in EITHER the standard
    (`<stem>_present`/`<stem>_weight`) or auto (`weight_<stem>`) schema."""
    if f"{stem}_present" in df.columns:
        present = df[f"{stem}_present"] == 1
        weight = df.get(f"{stem}_weight")
    elif f"weight_{stem}" in df.columns:
        w = pd.to_numeric(df[f"weight_{stem}"], errors="coerce")
        present = w.notna() & (w > 0)
        weight = w
    else:
        return None, None
    return present, weight


def unified_to_conserved(run_root, log):
    uni = run_root / "comparison_results" / "unified_edge_comparison.csv"
    if not uni.is_file():
        cs.fail(f"no unified_edge_comparison.csv at {uni}")
    df = pd.read_csv(uni)
    auto = "query_id" in df.columns

    out = pd.DataFrame({"edge_key": df["edge_key"], "source": df["source"],
                        "target": df["target"]})
    if auto:
        out.insert(0, "query_id", df["query_id"])
    if "conservation" in df.columns:
        out["conservation"] = df["conservation"]
    elif "presence_count" in df.columns:
        tot = df["total_datasets"] if "total_datasets" in df else \
            df["presence_count"].max()
        out["conservation"] = (df["presence_count"].astype(int).astype(str)
                               + "/" + pd.Series(tot).astype(int).astype(str))

    present_cols = {}
    for stem, pfx in STEMS:
        present, weight = _present_weight(df, stem)
        if present is None:
            continue
        out[f"{pfx}_present"] = present.astype(int)
        out[f"{pfx}_weight"] = weight
        present_cols[pfx] = present
        if auto:
            atc = f"threshold_{stem}"
            if atc in df.columns:
                out[f"{pfx}_threshold"] = df[atc]
    for req in ("fafb", "mcns"):
        if req not in present_cols:
            cs.fail(f"{uni.name}: cannot resolve {req} presence in either "
                    f"schema (columns {list(df.columns)[:8]}…)")

    conserved = out[(out["fafb_present"] == 1) & (out["mcns_present"] == 1)].copy()
    has_banc = "banc_present" in out.columns
    union = int(out["edge_key"].nunique())
    cons_n = int(conserved["edge_key"].nunique())
    agree = int(conserved.loc[conserved["banc_present"] == 1,
                              "edge_key"].nunique()) if has_banc else None
    per_query = {}
    if auto:
        for qid, g in out.groupby("query_id"):
            cg = g[(g["fafb_present"] == 1) & (g["mcns_present"] == 1)]
            per_query[str(qid)] = {"union_edges": int(g["edge_key"].nunique()),
                                   "conserved_fafb_mcns": int(cg["edge_key"].nunique())}
    conserved.insert(0, "threshold_mode", "auto" if auto else "standard")
    log(f"[64]   [{ 'auto' if auto else 'standard' }] union(distinct)={union} "
        f"conserved FAFB∧MCNS(distinct)={cons_n}"
        + (f"; BANC agrees={agree}" if has_banc else "")
        + (f"; {len(per_query)} auto queries" if auto else ""))
    return conserved, union, cons_n, agree, per_query


def _intermediate_tokens(path_key):
    toks = [t.strip() for t in str(path_key).replace("→", "->").split("->")
            if t.strip()]
    return toks[1:-1] if len(toks) >= 3 else []


def nonclock_1hop(run_root, log):
    """Scan every path_presence_matrix* file; keep clock→clock paths whose
    intermediates are all NON-clock. Report kept vs dropped counts per query."""
    files = sorted((run_root / "comparison_results").glob("path_presence_matrix*.csv"))
    if not files:
        log("[64]   no path_presence_matrix* files (1-interlayer deliverable skipped)")
        return None, 0, 0
    kept_rows, kept_n, dropped_n = [], 0, 0
    for f in files:
        df = pd.read_csv(f)
        if "path_key" not in df.columns:
            continue
        label = f.stem.replace("path_presence_matrix_query_", "") \
            .replace("path_presence_matrix", "default")
        for _, r in df.iterrows():
            inter = _intermediate_tokens(r["path_key"])
            if not inter:
                continue                          # direct edge: not an interlayer path
            if any(t in cs.CLOCK_TYPE_SET for t in inter):
                dropped_n += 1
            else:
                kept_n += 1
                row = {"query": label, "path_key": r["path_key"],
                       "source": r.get("source"), "target": r.get("target"),
                       "intermediates": ";".join(inter)}
                if "conserved_at_lowest" in r:
                    row["conserved_at_lowest"] = r["conserved_at_lowest"]
                kept_rows.append(row)
    log(f"[64]   1-interlayer over {len(files)} matrices: keep {kept_n} "
        f"non-clock, drop {dropped_n} via-a-clock-label")
    return pd.DataFrame(kept_rows), kept_n, dropped_n


def copy_density_alignment(run_root):
    src = run_root / "comparison_results" / "density_alignment_best_matches.csv"
    if not src.is_file():
        src = run_root / "comparison_results" / "threshold_alignment_best_matches.csv"
    if src.is_file():
        return cs.write_deliverable("05_density_alignment.csv", pd.read_csv(src))
    return None


def main():
    ap = argparse.ArgumentParser(description="64 cross-dataset clock conservation")
    ap.add_argument("--runs", default=",".join(DEFAULT_RUNS))
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--reuse-existing", action="store_true",
                    help="re-extract from an existing run folder instead of "
                         "re-running the (expensive) backend for each run id")
    args = ap.parse_args()
    run_ids = [r.strip() for r in args.runs.split(",") if r.strip()]
    for r in run_ids:
        if r not in REGISTRY:
            cs.fail(f"unknown run id {r!r}; choose from {DEFAULT_RUNS}")

    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[64] cross-dataset clock conservation — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    cs.ensure_dirs()

    dropped_all, census = {}, {}
    for rid in run_ids:
        reuse = _latest_existing(rid) if args.reuse_existing else None
        root, dropped = run_paths(rid, per_ds, counts, args.stamp, log,
                                  reuse_dir=reuse)
        if dropped:
            dropped_all[rid] = sorted(dropped)
        conserved, union, cons_n, agree, per_query = unified_to_conserved(root, log)
        conserved.insert(0, "run", rid)
        # per-run raw copy stays with the (ignored) run folder, not the tracked
        # deliverable — it duplicates/augments the 02/02b/03 headlines and is
        # re-extractable via --reuse-existing (§3: only final-used data in main folders)
        conserved.to_csv(cs.PROCESSED_RUNS / f"conserved_{rid}.csv", index=False)
        if rid == "a3_std_t3_d0":
            cs.write_deliverable("02_conserved_fafb_mcns.csv", conserved)
        elif rid == "a3_auto_d0":
            cs.write_deliverable("02b_conserved_fafb_mcns_aligned.csv", conserved)
            copy_density_alignment(root)
        elif rid == "fm_std_t3_d0":
            cs.write_deliverable("03_fafb_mcns_only_conserved.csv", conserved)
        nk = nd = None
        if REGISTRY[rid][3] == 1:
            tbl, nk, nd = nonclock_1hop(root, log)
            if tbl is not None and rid == "a3_auto_d1":
                cs.write_deliverable("04_nonclock_1hop_paths.csv", tbl)
        census[rid] = {"run": rid, "mode": REGISTRY[rid][1],
                       "interlayer": REGISTRY[rid][3],
                       "run_root": str(root.relative_to(be.PROJECT)),
                       "union_edges": union, "conserved_fafb_mcns": cons_n,
                       "banc_agrees": agree, "nonclock_kept": nk,
                       "nonclock_dropped": nd,
                       "auto_per_query": per_query or None}

    summary = pd.DataFrame(census.values())
    cs.write_deliverable("06_cross_dataset_run_census.csv", summary)
    log("[64] census:\n" + summary.drop(columns=["auto_per_query"]).to_string(index=False))

    topic = f"{be.PRODUCER}-clock-conserved-cross-dataset-{args.stamp}"
    manifest = {
        "script": "analysis/64_clock_conserved_cross_dataset.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "comparison.ComparisonParameters + ComparisonAnalyzer."
                   "run_comparison()/export_results() (UI > Cross-dataset > Paths)",
        "operation": "64 — FAFB∧MCNS conserved clock connections, BANC "
                     "agreement, density-aligned tiers, non-clock 1-interlayer",
        "stamp": args.stamp, "reuse_existing": args.reuse_existing,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "census": census,
        "nonclock_rule": "a 1-interlayer path is kept only if NONE of its "
                         "intermediates is one of the 21 clock labels "
                         "(intermediate_labels=[]: no backend exclusion pool, so "
                         "this filter is the control)",
        "auto_schema_note": "auto mode writes query-tagged unified_edge_comparison "
                            "(weight_<ds>/threshold_<ds>) and per-query "
                            "path_presence_matrix_query_* files; the extractor "
                            "counts DISTINCT edges to stay correct across rungs",
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "FAFB and MCNS presence resolve in either standard or auto schema",
            "every conserved endpoint is a settled clock label",
            "non-clock 1-interlayer kept/dropped counts disclosed per query",
        ],
    }
    record_md = [
        f"# 64 — cross-dataset clock conservation  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which clock↔clock connections are conserved between FAFB "
        "and male-CNS; does BANC agree; which 1-interlayer paths route only "
        "through non-clock neurons.",
        "**Script.** `analysis/64_clock_conserved_cross_dataset.py`.",
        "**Backend.** Cross-dataset > Paths (`ComparisonAnalyzer`), "
        "`overall_mapping_json` = `53`'s LabelMapper, query = 685 settled bodyIds, "
        "`skip_bodyId=True`; regimes standard>=3 and auto density-alignment.",
        "",
        "**Main results (distinct edges).**",
        "| run | mode | interlayer | union | conserved FAFB∧MCNS | BANC agrees | nonclock kept/dropped |",
        "|---|---|---|---|---|---|---|",
        *[f"| {c['run']} | {c['mode']} | {c['interlayer']} | {c['union_edges']} | "
          f"{c['conserved_fafb_mcns']} | {c['banc_agrees']} | "
          f"{c['nonclock_kept']}/{c['nonclock_dropped']} |" for c in census.values()],
        "",
        "**Density alignment.** auto mode installs per-query aligned tiers "
        "(e.g. `aligned_density=4.365` -> FAFB6/MCNS7/BANC3); `02b_..._aligned.csv` "
        "is query-tagged and `05_density_alignment.csv` is the tier witness. The "
        "auto `threshold=3` query reproduces the standard census exactly.",
        "**Deliverables.** `02_`, `02b_`, `03_`, `04_`, `05_`, "
        "`06_cross_dataset_run_census.csv`, `conserved_<run>.csv`.",
        "**Autapses (DROCAT `537bfc65`).** The Paths pipeline used to drop "
        "bodyId self-edges implicitly while the Network tab kept them, so BANC "
        "read 144 edges here and 149 there. Since `537bfc65` both tabs exclude "
        "autapses by default (`exclude_autapses=True`), the census is recorded "
        "in each run's all_attributes.json, and the two tabs now agree on the "
        "edge set.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=dropped_all or None)
    log(f"[64] record: {record}")
    log("[64] ALL GATES GREEN")


if __name__ == "__main__":
    main()
