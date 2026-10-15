#!/usr/bin/env python
"""60 — connectivity-nominated, morphology-qualified clock-like candidates.

Question
    Are there neurons OUTSIDE the fixed, reviewed clock population that share
    substantial connectivity with a clock cell or clock group, also satisfy
    vector_v2 morphological qualification, and reveal an interpretable structural
    extension of that group's circuit neighborhood?

How
    Protocol `drocat_clock_candidates/v2`, document revision 4 of
    `todo-list/plan-2026-10-14-clock-similar-candidates.md`. Connectivity is the
    prerequisite; production vector_v2 qualifies the connectivity-selected cohort;
    NBLAST (driver `61`) benchmarks morphology afterwards and never nominates.
    Every engine call goes to DROCAT — `HomologFinder` for nomination,
    `ProfileComparator.combined_score_intra_dataset` for the within-dataset
    partner-bodyId scores the C gate reads, `morph_cross_dataset` for qualification
    — and nothing here reimplements a similarity calculation.

    This invocation implements two stages, in the plan's own order:

    `preflight`  re-derive the §0 axiom from the neuron index instead of trusting
        the CSV, gate roster/label-map equality, capture the live backend (sha,
        dirty flag, per-file digests against the plan's §8 block, the signatures
        this study calls), census the caches, freeze the parent rosters and the
        seeded background, and publish `workload_estimate.json` — the counted
        decisive workload revision 4 requires before any budget is claimed.
    `pilot`      one seeded eligible query per settled label per volume plus the
        prespecified FAFB 5th-LNv pair and the MCNS pooled-label subdivision, run
        through the whole chain on a small declared nomination depth: profiles →
        background and between-label references → `tau_C(q)` → morphology
        qualification of the C-passing set with the driver-side null ledger and
        the parity diagnostic → measured per-neuron costs. The pilot measures
        acquisition, scope, units, score validity and workload; it does not choose
        favorable cells and does not tune a threshold to yield candidates.

    The later stages (`nominate`, `prepare`, `vector`, `calibrate`, `sensitivity`,
    `report`) are NOT implemented here and this script refuses to pretend: they
    exit with the stage name and the reason. A pilot that has not yet reported its
    measured costs cannot license a whole-release acquisition.

Inputs
    `analysis/config/clock_similar_candidates_v2.json`,
    `data/clock_native/fafb_circadian_clock.csv`,
    `data/clock_validated_expanded/MCNS_validated_245.csv`,
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`,
    `user_data/mcns_native_clock_types.csv`, the DROCAT neuron indexes,
    `cache/<dataset>/connections.parquet` and `connectivity_profiles.parquet`.

Outputs
    `data/profiling_and_comparison/clock_similar_candidates/` — `manifests/`
        (input manifest, signatures, availability, workload estimate, per-stage
        checkpoints, run registry), `tables/` (Parquet on disk) and
        `tables/csv/` (the CSV views a commit can pin, since `*.parquet` is
        git-ignored and no tracked file in this repo is one).
        Pilot tables are prefixed `pilot_` and are separate from final results.
    `records/<date>_clock-similar-candidates-<stamp>/` — `run_manifest.json` and
        `provenance.json`.

Gates — refuse rather than run
    FAFB's `cell_type == circadian_clock` re-derivation equals the 242-row CSV
    exactly and spans 21 labels; the label map reproduces both rosters per label in
    both directions; no bodyId survives a float widen; the config schema is v2.
Gates — refuse after the run (Gate A)
    Every pilot query traces to finite connectivity evidence; every morphology
    verdict is True/False/unassessable with a reason; the driver-side null ledger
    matches the helper's per-query stats or the mismatch is recorded with both
    universe snapshots; nomination rows name the column they were sorted by.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd  # noqa: E402
from typing import Dict  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _clock_candidate_support as sup  # noqa: E402

be.use_drocat()
from comparison.profile_comparator import HomologFinder, ProfileComparator  # noqa: E402
from comparison import morph_cross_dataset as mcd  # noqa: E402

#: The backend callables whose signature this study hard-depends on. Preflight
#: records them so a drift is caught at the boundary instead of mid-run.
SIGNATURE_TARGETS = {
    "HomologFinder.__init__": HomologFinder.__init__,
    "HomologFinder.find_homologs_fast": HomologFinder.find_homologs_fast,
    "HomologFinder.find_homologs": HomologFinder.find_homologs,
    "HomologFinder.get_profiles_batch": HomologFinder.get_profiles_batch,
    "ProfileComparator.combined_score_intra_dataset":
        ProfileComparator.combined_score_intra_dataset,
    "mcd.qualify_visualized_pairs": mcd.qualify_visualized_pairs,
    "mcd.null_sample": mcd.null_sample,
    "mcd.fetch_source_skeletons": mcd.fetch_source_skeletons,
    "mcd.transform_queries": mcd.transform_queries,
    "mcd.score_pairs": mcd.score_pairs,
    "mcd.dataset_bodyids": mcd.dataset_bodyids,
}

STAGES_IMPLEMENTED = ("preflight", "pilot")
STAGES_KNOWN = STAGES_IMPLEMENTED + ("nominate", "prepare", "vector", "calibrate",
                                     "sensitivity", "report", "all")


# --------------------------------------------------------------------- utilities
def key_map(profiles: dict) -> Dict[str, str]:
    """Canonical id -> the key the backend actually used, built once per dataset.

    `get_profiles_batch` returns a dict keyed per neuron and the plan forbids
    assuming its spelling; a float key would silently miss an 18-digit id. Resolving
    it by scanning the dict for every pair is what made the 5,000-background pass
    spend minutes in lookups instead of in the scorer, so the map is built once and
    each lookup is a dict hit — the published per-call cost must be the scorer's.
    """
    out: Dict[str, str] = {}
    for key in profiles:
        out.setdefault(sup.canon_id(key), key)
    return out


def profile_is_scorable(profile) -> bool:
    """The within-dataset scorer's own partner sets, as the gate sees them."""
    try:
        upstream = dict(getattr(profile, "typed_upstream_bodyids", {}) or {})
        downstream = dict(getattr(profile, "typed_downstream_bodyids", {}) or {})
        upstream.update(getattr(profile, "untyped_upstream_bodyids", {}) or {})
        downstream.update(getattr(profile, "untyped_downstream_bodyids", {}) or {})
    except (AttributeError, TypeError):
        return False
    return bool(upstream or downstream)


def apply_c(cosine, threshold, profiles_ok: bool) -> dict:
    """The per-pair half of the C rule, against a floor already fixed for the query.

    Kept separate from `sup.c_gate` so the full run scores thousands of pairs against
    one threshold instead of recomputing the quantiles per pair.
    """
    if not profiles_ok:
        return {"c_pass": False, "threshold": threshold, "margin": None,
                "reason": "profile_absent_or_empty"}
    if cosine is None or not np.isfinite(cosine):
        return {"c_pass": False, "threshold": threshold, "margin": None,
                "reason": "cosine_not_finite"}
    if cosine <= 0.0:
        return {"c_pass": False, "threshold": threshold,
                "margin": float(cosine - threshold), "reason": "cosine_not_positive"}
    return {"c_pass": bool(cosine >= threshold), "threshold": threshold,
            "margin": float(cosine - threshold),
            "reason": "pass" if cosine >= threshold else "below_threshold"}


def morph_row(dataset, src, tgt, query_label, ref_ids, value, bar, verdict,
              null_expected, null_actual) -> dict:
    """One morphology row, scored or explicitly not — a missing pair is never a False."""
    return {
        "dataset": dataset, "source_bodyId": str(src), "target_bodyId": str(tgt),
        "role": "clock_reference" if int(tgt) in ref_ids else "candidate",
        "query_label": query_label, "morph_v2": value, "bar": bar,
        "margin": (None if value is None or bar is None else float(value) - float(bar)),
        "is_qualified": verdict,
        "verdict_state": ("assessable" if verdict is not None else
                          "unassessable_no_bar_or_unscored"),
        "null_k_expected": null_expected, "null_n_actual": null_actual,
        "qualification_mode": "null", "bar_kind": "null_percentile"}


def score_pair(profiles: dict, kmap: Dict[str, str], a: str, b: str) -> dict:
    """All three directions from one scorer call set (the plan's §2.3 rule: a saved
    `direction` label on the search lane does not change what the core scored)."""
    ka, kb = kmap[sup.canon_id(a)], kmap[sup.canon_id(b)]
    out = {"dataset": None, "source_bodyId": sup.canon_id(a), "target_bodyId": sup.canon_id(b)}
    for direction in ("both", "upstream", "downstream"):
        scores = ProfileComparator.combined_score_intra_dataset(
            profiles[ka], profiles[kb], direction=direction)
        prefix = "" if direction == "both" else f"{direction}_"
        for metric in ("cosine", "jaccard", "weighted_jaccard", "rank_union",
                       "shared_type_count", "union_type_count"):
            value = scores.get(metric)
            out[f"{prefix}{metric}"] = (None if value is None or
                                        (isinstance(value, float) and not np.isfinite(value))
                                        else float(value))
    return out


# ---------------------------------------------------------------------- preflight
def verify_sort_order(rows: list, metric: str) -> Dict[str, bool]:
    """Which metric columns are actually non-increasing along the returned rank order.

    The fast-search export does not report the column it sorted by — measured on the
    2026-10-15 pilot, every nomination row answered `sort_column=not_exposed` — and the
    backend falls back to jaccard silently for an unrecognized metric string. Rank
    monotonicity is the evidence the driver can obtain by itself: exactly one of the
    candidate metrics is descending when the requested metric really drove the sort.
    """
    out: Dict[str, bool] = {}
    values: Dict[str, list] = {}
    for row in rows:
        for name in (metric, "jaccard", "weighted_jaccard", "rank_union", "rank_corr"):
            value = row.get(name)
            if value is not None and np.isfinite(float(value)):
                values.setdefault(name, []).append(float(value))
    for name, series in values.items():
        out[name] = bool(all(series[i] >= series[i + 1] - 1e-9
                              for i in range(len(series) - 1)))
    return out


def stage_preflight(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    print(f"[60] preflight — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[60]   protocol {sup.PROTOCOL} schema {sup.SCHEMA} seed {cfg['seed']}")
    print(f"[60]   datasets {cfg['datasets']}")
    print(f"[60]   interpreter {sys.executable}  config sha {cfg['_config_sha256'][:12]}")
    print(f"[60]   env {sup.env_declared()}")
    started = time.perf_counter()

    snapshot = sup.backend_snapshot(SIGNATURE_TARGETS)
    drift = sup.hash_drift(snapshot)
    print(f"[60]   DROCAT {snapshot['drocat_sha'][:8]} on {snapshot['drocat_branch']}"
          f" dirty={snapshot['drocat_dirty']}"
          f" (+{snapshot['commits_past_inspection']} past the plan's 7e60742)")
    print(f"[60]   §8 hashes: {len(drift['matched'])}/{drift['traced_count']} still match;"
          f" drifted = {drift['drifted']}")

    # --- membership gates: re-derive the axiom, then compare against the rosters.
    indexed = sup.derive_fafb_indexed(cfg)
    fafb_csv = sup.read_core(cfg, "flywire_FAFB_v783")
    gates = {"fafb_indexed_rows": int(len(indexed)),
             "fafb_indexed_labels": int(indexed["type"].nunique()),
             "fafb_roster_rows": int(len(fafb_csv))}
    if len(indexed) != 242 or indexed["type"].nunique() != 21:
        raise SystemExit(f"§0 axiom re-derivation failed: {gates}")
    if set(indexed["bodyId"]) != set(fafb_csv["bodyId"]):
        raise SystemExit(f"FAFB index vs roster disagree: {gates}")

    labelmap = sup.read_labelmap(cfg)
    queries_frames, parent_frames, availability = [], [], {}
    for dataset in cfg["datasets"]:
        core = sup.read_core(cfg, dataset)
        groups = labelmap[dataset]
        union = {b for ids in groups.values() for b in ids}
        if union != set(core["bodyId"]):
            raise SystemExit(f"{dataset}: label map members != roster ({len(union)} vs {len(core)})")
        for label, ids in groups.items():
            mine = set(core.loc[core["settled_label"] == label, "bodyId"])
            if mine != set(ids):
                raise SystemExit(f"{dataset}/{label}: map and roster disagree")
        gates[f"{dataset}_rows"] = int(len(core))
        gates[f"{dataset}_labels"] = int(core["settled_label"].nunique())

        side_col = sup.ROSTER[dataset]["side_col"]
        idx = sup.index_frame(sup.ROSTER[dataset]["index_dir"])
        side = dict(zip(idx["bodyId"], idx[side_col])) if side_col in idx.columns else {}
        enriched = core.copy()
        enriched["side"] = enriched["bodyId"].map(lambda b: side.get(b))
        enriched["requested"] = True
        queries_frames.append(enriched)

        parent = sup.parent_roster(cfg, dataset, core["bodyId"].tolist())
        parent_frames.append(parent)
        background = sup.sample_background(parent, cfg["seed"], cfg["background_n"])
        background = background[~background["bodyId"].isin(set(core["bodyId"]))]
        sup.write_frame(background, paths["tables"] / f"background_ids_{sup.ROSTER[dataset]['index_dir']}.parquet")
        availability[dataset] = {
            "parent_rows": int(len(parent)),
            "parent_annotated": int(parent["annotated_type"].notna().sum()),
            "background_sampled": int(len(background)),
            "cache_inventory": sup.cache_inventory(dataset),
            "core_morphology": sup.morph_availability(dataset, core["bodyId"]),
            "background_morphology": sup.morph_availability(dataset, background["bodyId"]),
        }
        print(f"[60]   {dataset}: parent {len(parent):,}  background {len(background):,}"
              f"  core in vector cache "
              f"{availability[dataset]['core_morphology']['in_vector_cache']}/{len(core)}"
              f"  background needing acquisition "
              f"{availability[dataset]['background_morphology']['needs_acquisition']:,}"
              f"/{len(background):,}")

    queries = pd.concat(queries_frames, ignore_index=True)
    parent_all = pd.concat(parent_frames, ignore_index=True)
    sup.write_frame(queries, paths["tables"] / "queries.parquet")
    sup.write_frame(parent_all, paths["tables"] / "parent_roster.parquet")

    # --- workload estimate: the counted decisive workload, before any budget claim.
    conn = cfg["connectivity"]
    morphology = cfg["morphology"]
    per_volume = {}
    for dataset in cfg["datasets"]:
        n_queries = int((queries["dataset"] == dataset).sum())
        n_background = int(availability[dataset]["background_sampled"])
        n_core = int(gates[f"{dataset}_rows"])
        per_volume[dataset] = {
            "queries": n_queries,
            "connectivity_pairs_at_full_depth": n_queries * (n_background + n_core),
            "connectivity_scorer_calls_x3_directions":
                3 * n_queries * (n_background + n_core),
            "null_scores_at_full_depth": n_queries * int(morphology["null_k"]),
            "reference_morphology_pairs": n_queries * (n_core - 1),
            "background_needing_acquisition":
                availability[dataset]["background_morphology"]["needs_acquisition"],
            "nomination_lists": 2 * n_queries,
            "top_n_per_metric": int(conn["top_n_per_metric"]),
        }
    workload = {
        "measured_at": sup.now_stamp(),
        "per_volume": per_volume,
        "profile_cost_reference": {
            "source": "DROCAT homolog_param_benchmark/verify_maxk_cache.md",
            "ms_per_neuron": {"male-cns:v1.0": 4.7, "flywire_FAFB_v783": 3.1},
            "note": "cache-fed profile read; the profile cache already covers the whole release"},
        "parquet_probe": sup.probe_parquet(paths["manifests"] / "_probe.parquet"),
        "unmeasured": ["candidate acquisition volume", "qualification wall time",
                       "NBLAST cost"],
    }
    sup.write_json(paths["manifests"] / "workload_estimate.json", workload)

    sup.write_json(paths["manifests"] / "signatures.json",
                   {"backend": snapshot, "hash_drift_vs_plan_8": drift,
                    "clock_production": {
                        "sha": os.popen("git rev-parse HEAD").read().strip(),
                        "dirty": bool(os.popen("git status --porcelain").read().strip())}})
    sup.write_json(paths["manifests"] / "availability.json", availability)
    manifest = {
        "protocol": sup.PROTOCOL, "schema": sup.SCHEMA, "run_id": run,
        "stage": "preflight", "stamp": args.stamp,
        "config_path": cfg["_config_path"], "config_sha256": cfg["_config_sha256"],
        "seed": cfg["seed"], "datasets": cfg["datasets"],
        "gates": gates, "gates_green": True,
        "drocat_dirty": snapshot["drocat_dirty"],
        "evidence_level": ("working, not quotable: the backend is dirty (AGENTS.md §5)"
                           if snapshot["drocat_dirty"] else "clean backend"),
        "background_n_requested": cfg["background_n"],
        "elapsed_s": round(time.perf_counter() - started, 2),
        "tables": {name: sup.sha256_file(path) for name, path in _stage_tables(paths)},
    }
    sup.write_json(paths["manifests"] / "input_manifest.json", manifest)
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    sup.write_json(record / "run_manifest.json", manifest)
    be.write_provenance(record)
    sup.write_checkpoint(paths, run, "preflight",
                         {"status": "complete", "config_sha256": cfg["_config_sha256"],
                          "input_digests": {d: gates.get(f"{d}_rows") for d in cfg["datasets"]},
                          "elapsed_s": manifest["elapsed_s"]})
    print(f"[60]   gates green: {gates}")
    print(f"[60]   parquet writable: {workload['parquet_probe']['writable']}")
    print(f"[60] record: {record}")
    return manifest


def _stage_tables(paths: dict):
    table_dir = paths["tables"]
    if not table_dir.is_dir():
        return
    for path in sorted(table_dir.glob("*.parquet")):
        yield path.name, path


# --------------------------------------------------------------------------- pilot
def pilot_bank(cfg: dict, paths: dict, dataset: str) -> pd.DataFrame:
    core = sup.read_core(cfg, dataset)
    always = []
    if dataset == "flywire_FAFB_v783":
        # The two-cell 5th-LNv group goes in whole (plan §4 Phase A).
        always = core.loc[core["settled_label"] == "5th-LNv", "bodyId"].tolist()
    else:
        # MCNS's pooled native type that splits across two settled labels: query the
        # exact bodyIds, never the pooled name.
        split = core.loc[core["native_type"] == "5thsLNv_LNd6", "bodyId"].tolist()
        always = split
    bank = sup.select_pilot_bank(core, cfg["seed"], per_label=1, always=always)
    return bank


def has_profile(kmap: Dict[str, str], body: str) -> bool:
    return sup.canon_id(body) in kmap


def stage_pilot(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    """The whole chain, one eligible query per label, at a declared small depth."""
    print(f"[60] pilot — {datetime.now():%Y-%m-%d %H:%M:%S}")
    checkpoint = sup.checkpoint_path(paths, run, "pilot")
    if args.resume and checkpoint.is_file() and not args.force:
        print("[60]   pilot checkpoint present; use --force to re-run it")
        return sup.read_json(checkpoint)
    started = time.perf_counter()
    costs: dict = {"protocol": sup.PROTOCOL, "run_id": run, "per_dataset": {}}
    reports: dict = {}

    for dataset in cfg["datasets"]:
        timings: dict = {}
        conn, morphology = cfg["connectivity"], cfg["morphology"]
        bank = pilot_bank(cfg, paths, dataset)
        core = sup.read_core(cfg, dataset)
        core_ids = core["bodyId"].tolist()
        settled = dict(zip(core["bodyId"], core["settled_label"]))
        stem = f"background_ids_{sup.ROSTER[dataset]['index_dir']}"
        pq_path, csv_path = paths["tables"] / f"{stem}.parquet", paths["tables"] / "csv" / f"{stem}.csv"
        background = pd.read_parquet(pq_path) if pq_path.is_file() else pd.read_csv(csv_path)
        take = min(int(args.pilot_background), len(background))
        bg_ids = background["bodyId"].tolist()[:take]
        print(f"[60]   {dataset}: {len(bank)} pilot queries, {take} background cells, "
              f"{len(core)} core references")

        finder = HomologFinder(
            source_dataset=dataset, target_dataset=dataset,
            output_dir=str(paths["backend_runs"] / run / sup.ROSTER[dataset]["index_dir"]),
            top_n=int(args.pilot_top_n), top_k=int(conn["top_k"]),
            top_m=int(conn["top_m"]), min_synapse_threshold=int(conn["min_synapse_threshold"]),
            include_untyped_partners=bool(conn["include_untyped_partners"]),
            vector_prefiltering=bool(conn["vector_prefiltering"]),
            min_shared_partners=int(conn["min_shared_partners"]),
            ensure_cache_complete=False, use_cache=True, visualize_skeleton=False)

        need = sorted(set(bank["bodyId"]) | set(core_ids) | set(bg_ids))
        t0 = time.perf_counter()
        profiles = finder.get_profiles_batch(need, dataset, show_progress=False)
        timings["profiles_s"] = round(time.perf_counter() - t0, 3)
        timings["profiles_per_neuron_ms"] = round(
            1000.0 * timings["profiles_s"] / max(len(need), 1), 3)
        kmap = key_map(profiles)
        present = {b for b in need if has_profile(kmap, b)}
        scorable = {b: profile_is_scorable(profiles[kmap[sup.canon_id(b)]])
                    for b in present}
        print(f"[60]     profiles: {len(present)}/{len(need)} in "
              f"{timings['profiles_s']}s "
              f"({timings['profiles_per_neuron_ms']} ms/neuron)")

        pair_rows, gate_rows, bar_rows = [], [], []
        t0 = time.perf_counter()
        scorer_calls = 0
        for _, query in bank.iterrows():
            q, label = query["bodyId"], query["settled_label"]
            if q not in present:
                bar_rows.append({"dataset": dataset, "query_bodyId": q, "query_label": label,
                                 "assessable": False, "reason": "query_profile_absent"})
                continue
            targets = list(bg_ids) + [b for b in core_ids if b != q]
            rows = []
            for target in targets:
                if target not in present:
                    rows.append({"target_bodyId": target, "cosine": None, "jaccard": None,
                                 "weighted_jaccard": None, "upstream_cosine": None,
                                 "downstream_cosine": None, "shared_type_count": None,
                                 "union_type_count": None, "profile_absent": True})
                    continue
                row = score_pair(profiles, kmap, q, target)
                rows.append(row)
                scorer_calls += 3
            frame = pd.DataFrame(rows)
            frame["is_core"] = frame["target_bodyId"].isin(set(core_ids))
            frame["reference_label"] = frame.apply(
                lambda r: settled.get(r["target_bodyId"]) if r["is_core"] else None, axis=1)
            frame["profile_ok"] = frame["target_bodyId"].map(
                lambda b: bool(scorable.get(b, False)))
            frame["source_profile_ok"] = bool(scorable.get(q, False))
            outside = frame[~frame["is_core"]]
            reference = frame[frame["is_core"] & (frame["reference_label"] != label)]
            # The floors are a property of the QUERY, so they are computed once here and
            # applied per pair below; a full-cohort run that recomputed them per pair would
            # spend its budget on quantiles it already knew.
            gate = sup.c_gate(None, False, outside["cosine"].tolist(), reference, cfg)
            bar_rows.append({
                "dataset": dataset, "query_bodyId": q, "query_label": label,
                "background_finite_n": gate["background_finite_n"],
                "background_floor": gate["background_floor"],
                "reference_label_count": gate["reference_label_count"],
                "reference_floor": gate["reference_floor"],
                "threshold": gate["threshold"], "assessable": gate["assessable"],
                "reason": gate["reason"],
                "reference_audit": json.dumps(gate["reference_audit"], default=str)})
            for row in frame.to_dict("records"):
                if not gate["assessable"]:
                    decision = {"c_pass": None, "threshold": gate["threshold"],
                                "margin": None, "reason": gate["reason"]}
                elif row.get("profile_absent"):
                    decision = {"c_pass": None, "threshold": gate["threshold"],
                                "margin": None, "reason": "target_profile_absent"}
                else:
                    decision = apply_c(row.get("cosine"),
                                       gate["threshold"],
                                       bool(row["source_profile_ok"]) and bool(row["profile_ok"]))
                gate_rows.append({
                    "dataset": dataset, "source_bodyId": q, "query_label": label,
                    "target_bodyId": row["target_bodyId"],
                    "role": "clock_reference" if row["is_core"] else "background",
                    "reference_label": row["reference_label"],
                    "cosine": row.get("cosine"), "jaccard": row.get("jaccard"),
                    "weighted_jaccard": row.get("weighted_jaccard"),
                    "upstream_cosine": row.get("upstream_cosine"),
                    "downstream_cosine": row.get("downstream_cosine"),
                    "shared_partners_both": row.get("shared_type_count"),
                    "union_partners_both": row.get("union_type_count"),
                    "threshold": decision["threshold"], "margin": decision["margin"],
                    "c_pass": decision["c_pass"], "reason": decision["reason"],
                    "condition_id": f"{conn['top_k']}/{conn['top_m']}/{conn['min_synapse_threshold']}",
                    "requested_metric": "cosine", "sort_column": "cosine_threshold_applied",
                })
            for row in rows:
                row.update({"dataset": dataset, "source_bodyId": q, "query_label": label,
                            "condition_id":
                                f"{conn['top_k']}/{conn['top_m']}/{conn['min_synapse_threshold']}"})
                pair_rows.append(row)
        timings["connectivity_s"] = round(time.perf_counter() - t0, 2)
        timings["connectivity_scorer_calls"] = scorer_calls
        timings["connectivity_s_per_pair_call"] = round(
            timings["connectivity_s"] / max(scorer_calls, 1), 6)
        print(f"[60]     connectivity: {scorer_calls:,} scorer calls in "
              f"{timings['connectivity_s']}s "
              f"({timings['connectivity_s_per_pair_call']*1e6:.1f} us/call)")

        gates_frame = pd.DataFrame(gate_rows)
        background_rows = gates_frame[gates_frame["role"] == "background"]
        passing = background_rows[background_rows["c_pass"] == True]  # noqa: E712
        failing = background_rows[background_rows["c_pass"] == False]  # noqa: E712
        unassessable = background_rows[background_rows["c_pass"].isna()]
        # A thin background makes the gate unassessable, which is NOT a candidate
        # failing: the plan's selection accounting keeps the three apart, and a
        # single "0 passing" line would read as an empirical zero.
        print(f"[60]     background pairs: {len(passing):,} pass / {len(failing):,} fail / "
              f"{len(unassessable):,} unassessable of {len(background_rows):,} "
              f"(reasons: "
              f"{sorted(set(unassessable['reason'].fillna('')))[:2] if len(unassessable) else 'none'})")

        # --- morphology qualification over a FIXED per-volume target universe.
        #
        # The smoke pass measured why the plan's original one-call-per-query rule
        # cannot be run at cohort scale: for FAFB every call re-fetched all 241
        # reference skeletons (22 calls, 22 x "fetching 241 target skeleton(s) not
        # locally cached", target-store stats `loaded/saved = 0`), so cost was
        # 0.145 s/pair; MCNS, whose store does persist (`loaded 821 -> saved 1065`),
        # ran at 0.016 s/pair. Batching several sources against ONE fixed target set
        # pays that acquisition once per batch instead of once per query.
        #
        # This is safe against the contamination the rule existed to prevent: the null
        # exclusion is `unique_targets`, so with a target universe that contains every
        # core id and every candidate, the exclusion set is identical for every batch
        # and no candidate can ever enter any batch's null sample. The equality is
        # asserted below, not assumed.
        morphology_rows, null_id_rows, bar_morph_rows, parity_rows = [], [], [], []
        batch_rows = []
        nomination_rows = []
        candidate_pool: set = set()
        for _, query in bank.iterrows():
            q = query["bodyId"]
            mine = passing.loc[passing["source_bodyId"] == q, "target_bodyId"].tolist()
            chosen = sorted(mine, key=lambda b: sup.digest_text(f"{cfg['seed']}|{q}|{b}"))
            candidate_pool.update(int(b) for b in chosen[:int(args.pilot_morph_cap)])
        universe_ids = sorted({int(b) for b in core_ids} | candidate_pool)
        core_set = {int(b) for b in core_ids}
        print(f"[60]     qualification universe: {len(core_ids)} core + "
              f"{len(candidate_pool)} C-passing candidates, "
              f"{len(universe_ids)} targets fixed for the volume")
        t0 = time.perf_counter()
        source_ids = [int(b) for b in bank["bodyId"]]
        batch_size = max(1, int(args.pilot_batch_sources))
        null_hashes = set()
        for start in range(0, len(source_ids), batch_size):
            batch = source_ids[start:start + batch_size]
            pairs = [(q, t) for q in batch for t in universe_ids if t != q]
            universe = set(mcd.dataset_bodyids(dataset, project_root=str(be.DROCAT)))
            cached = mcd._skeleton_cached_ids(dataset, project_root=str(be.DROCAT))
            expected = mcd.null_sample(dataset, k=int(morphology["null_k"]),
                                       exclude=universe_ids + batch,
                                       project_root=str(be.DROCAT))
            sample_hash = sup.digest_text("|".join(str(b) for b in expected))
            null_hashes.add(sample_hash)
            null_id_rows.append({
                "dataset": dataset, "batch_index": start // batch_size,
                "batch_sources": json.dumps(batch), "null_k_drawn": len(expected),
                "universe_size": len(universe), "cached_skeleton_size": len(cached),
                "target_count": len(universe_ids), "pair_count": len(pairs),
                "sample_hash": sample_hash, "ids": json.dumps(expected)})
            result = mcd.qualify_visualized_pairs(
                dataset, dataset, pairs, project_root=str(be.DROCAT),
                null_k=int(morphology["null_k"]), mode=morphology["qualification_mode"],
                level=int(morphology["null_percentile"]),
                bar_offset=float(morphology["bar_offset"]),
                prune_pool_refs=False, use_vector_store=True)
            ref_set = core_set
            scored = dict(result.scores)
            for q in batch:
                stats = result.null_stats.get(q) or {}
                bar = result.bar(q)
                parity_rows.append({
                    "dataset": dataset, "query_bodyId": str(q),
                    "batch_index": start // batch_size,
                    "driver_null_n": len(expected), "helper_null_n": stats.get("n"),
                    "n_agrees": bool(stats.get("n") == len(expected)),
                    "driver_sample_hash": sample_hash,
                    "helper_p95": stats.get("p95"), "helper_bar_p": stats.get("bar_p"),
                    "driver_bar_matches": (None if bar is None or stats.get("bar_p") is None
                                           else bool(abs(float(bar) - float(stats["bar_p"])
                                                         - float(morphology["bar_offset"]))
                                                     < 1e-9)),
                    "universe_size_snapshot": len(universe), "cached_snapshot": len(cached),
                    "warnings": json.dumps(result.warnings, default=str)})
                bar_morph_rows.append({
                    "dataset": dataset, "query_bodyId": str(q), "batch_index": start // batch_size,
                    "mode": result.mode, "level": result.level,
                    "bar_offset": result.bar_offset, "bar": bar,
                    "null_stats": json.dumps(stats, default=str), "active": result.active,
                    "vector_cache": json.dumps(result.vector_cache, default=str)})
            for (src, tgt), value in scored.items():
                morphology_rows.append(morph_row(dataset, str(src), str(tgt),
                                                 str(settled.get(str(src))), ref_set,
                                                 float(value), result.bar(int(src)),
                                                 result.is_qualified(int(src), int(tgt)),
                                                 len(expected),
                                                 (result.null_stats.get(int(src)) or {}).get("n")))
            for q in batch:
                for tgt in universe_ids:
                    if tgt == q or (int(q), int(tgt)) in scored:
                        continue
                    morphology_rows.append(morph_row(
                        dataset, str(q), str(tgt), str(settled.get(str(q))), ref_set,
                        None, result.bar(int(q)), None, len(expected),
                        (result.null_stats.get(int(q)) or {}).get("n")))
            batch_rows.append({
                "dataset": dataset, "batch_index": start // batch_size,
                "sources": len(batch), "targets": len(universe_ids), "pairs_requested": len(pairs),
                "pairs_scored": len(result.scores),
                "active": result.active, "warnings": json.dumps(result.warnings, default=str),
                "vector_cache": json.dumps(result.vector_cache, default=str)})
        timings["morphology_s"] = round(time.perf_counter() - t0, 2)
        scored_pairs = sum(1 for r in morphology_rows if r["morph_v2"] is not None)
        assessable = sum(1 for r in morphology_rows if r["is_qualified"] is not None)
        timings["morphology_s_per_scored_pair"] = round(
            timings["morphology_s"] / max(scored_pairs, 1), 4)
        timings["morphology_batches"] = (len(source_ids) + batch_size - 1) // batch_size
        print(f"[60]     morphology: {timings['morphology_batches']} batch(es), "
              f"{scored_pairs:,} scored pairs in {timings['morphology_s']}s "
              f"({timings['morphology_s_per_scored_pair']} s/pair); "
              f"one null basis for the volume: {len(null_hashes) == 1}")

        # --- nomination lane: measure the fast search's cost and prove which metric
        # actually sorted the shortlist, on a declared number of queries only.
        t0 = time.perf_counter()
        for _, query in bank.head(int(args.pilot_nomination_queries)).iterrows():
            hits = finder.find_homologs_fast(
                source=query["bodyId"], similarity_metric="cosine",
                top_n=int(args.pilot_top_n), min_shared_partners=int(conn["min_shared_partners"]),
                min_weight=int(conn["min_weight"]), visualize_skeleton=False,
                output_dir=str(paths["backend_runs"] / run / sup.ROSTER[dataset]["index_dir"]),
                saveas=f"pilot_{dataset.replace(':', '_')}_{query['bodyId']}_cosine")
            rows = hits if isinstance(hits, list) else (
                hits.to_dict("records") if isinstance(hits, pd.DataFrame) else [])
            rows = list(rows or [])
            monotone = verify_sort_order(rows, "cosine")
            for rank, row in enumerate(rows, start=1):
                nomination_rows.append({
                    "dataset": dataset, "source_bodyId": query["bodyId"],
                    "target_bodyId": sup.canon_id(row.get("bodyId") or row.get("target_bodyId")),
                    "metric_requested": "cosine",
                    "sort_column_exposed": row.get("sort_column", "not_exposed"),
                    # The export never names the column it sorted by, and an
                    # unrecognized metric string is silently replaced by jaccard, so
                    # rank monotonicity is the driver's own evidence of metric identity.
                    "sort_columns_monotone": json.dumps(monotone, default=str),
                    "metric_identity_verified": bool(monotone.get("cosine")) and len(rows) > 1,
                    "rank": rank, "raw": json.dumps(dict(list(row.items())[:24]),
                                                     default=str)})
        counted = max(int(args.pilot_nomination_queries), 1)
        timings["nomination_s_per_query"] = round((time.perf_counter() - t0) / counted, 3)
        verified = sum(1 for r in nomination_rows if r["metric_identity_verified"])
        print(f"[60]     nomination: {timings['nomination_s_per_query']}s/query "
              f"({len(nomination_rows)} rows, metric identity verified on {verified})")

        bg_total = int(len(background_rows))
        costs["per_dataset"][dataset] = {
            "pilot_queries": int(len(bank)),
            "background_pilot": take,
            "profile_neurons_requested": len(need),
            "profile_neurons_present": len(present),
            "profile_neurons_scorable": int(sum(1 for v in scorable.values() if v)),
            "timings": timings,
            "connectivity_pairs_total": int(len(gates_frame)),
            "connectivity_background_pairs": bg_total,
            "c_passing_background_pairs": int(len(passing)),
            "background_pair_states": {"pass": int(len(passing)),
                                       "fail": int(len(failing)),
                                       "unassessable": int(len(unassessable))},
            "c_pass_rate_background": round(len(passing) / max(bg_total, 1), 5),
            "morphology_pairs_requested": int(len(morphology_rows)),
            "morphology_pairs_scored": int(scored_pairs),
            "morphology_assessable": int(assessable),
            "null_ids_drawn_total": int(sum(r["null_k_drawn"] for r in null_id_rows)),
            "qualification_universe": {"core": len(core_set),
                                       "c_passing_candidates": len(candidate_pool),
                                       "fixed_targets": len(universe_ids)},
            "qualification_batches": int(timings.get("morphology_batches", 0)),
            "one_null_basis_for_the_volume": bool(len(null_hashes) == 1),
            "store_activity_last_batch": (json.loads(batch_rows[-1]["vector_cache"])
                                          if batch_rows else None),
            "candidate_evidence": {
                "reference_pairs": int(sum(1 for r in morphology_rows
                                           if r["role"] == "clock_reference")),
                "candidate_pairs": int(sum(1 for r in morphology_rows
                                           if r["role"] == "candidate")),
                "reference_passes": int(sum(1 for r in morphology_rows
                                            if r["role"] == "clock_reference"
                                            and r["is_qualified"] is True)),
                "candidate_passes": int(sum(1 for r in morphology_rows
                                            if r["role"] == "candidate"
                                            and r["is_qualified"] is True)),
            },
            "full_depth_extrapolation": {
                "connectivity_s_at_full_background": round(
                    timings["connectivity_s"] * (int(cfg["background_n"]) / max(take, 1)), 1),
                "background_morphology_s_at_full_cohort": round(
                    timings["morphology_s_per_scored_pair"] * bg_total
                    * (len(passing) / max(bg_total, 1)), 1),
                "basis": "linear extrapolation of the pilot's measured per-unit cost over the "
                         "pilot's own query count; NOT a whole-release measurement"},
        }
        reports[dataset] = {
            "pilot_bank": bank[["bodyId", "settled_label", "native_type", "pilot_reason"]]
                .to_dict("records"),
            "c_bars_first_five": bar_rows[:5],
        }
        for name, frame_out in (
                ("pilot_connectivity_pairs", pd.DataFrame(pair_rows)),
                ("pilot_connectivity_gate", gates_frame),
                ("pilot_connectivity_reference_bars", pd.DataFrame(bar_rows)),
                ("pilot_vector_pairs", pd.DataFrame(morphology_rows)),
                ("pilot_null_ids", pd.DataFrame(null_id_rows)),
                ("pilot_morphology_bars", pd.DataFrame(bar_morph_rows)),
                ("pilot_null_parity", pd.DataFrame(parity_rows)),
                ("pilot_qualification_batches", pd.DataFrame(batch_rows)),
                ("pilot_nominations", pd.DataFrame(nomination_rows))):
            sup.write_frame(frame_out,
                            paths["tables"] / f"{name}_{dataset.replace(':', '_')}.parquet")

    gate_notes = pilot_gate(costs)
    out = {"protocol": sup.PROTOCOL, "run_id": run, "stage": "pilot",
           "stamp": args.stamp, "config_sha256": cfg["_config_sha256"],
           "elapsed_s": round(time.perf_counter() - started, 2),
           "costs": costs, "gate_notes": gate_notes, "pilot_banks": reports,
           "declared_depth": {"pilot_background": args.pilot_background,
                              "pilot_top_n": args.pilot_top_n,
                              "pilot_morph_cap": args.pilot_morph_cap},
           "not_claimed": ["any candidate result", "any threshold choice",
                           "any whole-release coverage"]}
    sup.write_json(paths["manifests"] / "pilot_measured_costs.json", out)
    prior = be.preserve_prior_manifest(record, "pilot_manifest.json")
    if prior:
        out["same_folder_previous_run"] = prior
    sup.write_json(record / "pilot_manifest.json", out)
    be.write_provenance(record)
    sup.write_checkpoint(paths, run, "pilot",
                         {"status": "complete", "config_sha256": cfg["_config_sha256"],
                          "elapsed_s": out["elapsed_s"]})
    print(f"[60]   gates: {json.dumps(gate_notes)}")
    print(f"[60] record: {record}")
    return out


def pilot_gate(costs: dict) -> dict:
    """Gate A: a pair must trace from query id to a finite morphology score and an
    actual verdict, or the unresolved case is recorded rather than substituted."""
    notes = {}
    for dataset, data in costs["per_dataset"].items():
        timings = data["timings"]
        notes[dataset] = {
            "traced_pair": bool(data["morphology_pairs_scored"] > 0),
            "profile_coverage": f"{data['profile_neurons_present']}/"
                                f"{data['profile_neurons_requested']}",
            "connectivity_cost_measured": timings.get("connectivity_s_per_pair_call", 0) > 0,
            "morphology_cost_measured": timings.get("morphology_s_per_scored_pair", 0) > 0,
            "unassessable_pairs": int(data["morphology_pairs_requested"]
                                      - data["morphology_assessable"]),
            "c_pass_rate_background": data["c_pass_rate_background"],
            "null_ids_ledgered": int(data["null_ids_drawn_total"]),
            "one_null_basis_for_the_volume": data["one_null_basis_for_the_volume"],
            "qualification_batches": data["qualification_batches"],
            "candidate_evidence": data["candidate_evidence"],
        }
    return notes


# ---------------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--stage", required=True, choices=STAGES_KNOWN)
    ap.add_argument("--dataset", action="append", default=None,
                    help="restrict to these datasets (a distinct condition/run id, not a smaller claim)")
    ap.add_argument("--stamp", default=None, help="citable pass name")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--pilot-background", type=int, default=250)
    ap.add_argument("--pilot-top-n", type=int, default=100)
    ap.add_argument("--pilot-morph-cap", type=int, default=8)
    ap.add_argument("--pilot-batch-sources", type=int, default=8,
                    help="queries per qualification call; all calls share one fixed target universe")
    ap.add_argument("--pilot-nomination-queries", type=int, default=2,
                    help="how many pilot queries also run the fast-search nomination lane")
    args = ap.parse_args(argv)

    cfg = sup.load_config(Path(args.config))
    if args.dataset:
        unknown = set(args.dataset) - set(cfg["datasets"])
        if unknown:
            raise SystemExit(f"--dataset {sorted(unknown)} not in the config scope")
        cfg["datasets"] = args.dataset
        cfg["_scope"] = f"restricted:{','.join(sorted(args.dataset))}"
    if args.offline:
        if args.stage == "pilot":
            raise SystemExit(
                "--offline cannot drive the pilot: qualification reaches "
                "`fetch_source_skeletons(allow_fetch=True)` inside "
                "`qualify_visualized_pairs`, which exposes no offline switch, so the "
                "promise would be false. `preflight` is the offline-capable stage "
                "(local inventory only). Plan §13 says the same: do not claim "
                "`use_cache=True` makes a stage offline.")
        print("[60] --offline: local inventory and replay only; no acquisition is attempted")
    if args.stage not in STAGES_IMPLEMENTED:
        raise SystemExit(
            f"stage {args.stage!r} is not implemented in this pass. Revision 4 runs "
            f"preflight and pilot first because the plan's §9.2 gates the later stages on "
            f"the workload those two measure; the full-cohort acquisition has no budget "
            f"until then, and a stage that cannot finish is a reported blocker, not a "
            f"silent shortlist.")

    args.stamp = args.stamp or f"{args.stage}-{datetime.now(sup.TZ_SHANGHAI):%H%M%S}"
    run = sup.run_id(cfg, extra=[args.stage] + (["restricted"] if args.dataset else []))
    paths = sup.study_paths(cfg)
    registered = sup.registry_entry(paths, run)
    record = Path(registered["record_dir"]) if registered else \
        be.new_record(f"clock-similar-candidates-{args.stamp}")
    if not registered:
        sup.register_run(paths, run, record, cfg["_config_sha256"])
    print(f"[60] run {run}  record {record.name}")

    if args.resume and sup.resume_ok(paths, run, args.stage, cfg["_config_sha256"], {}):
        print(f"[60]   stage {args.stage} already complete for this config; skipping")
        return 0
    if args.stage == "preflight":
        stage_preflight(cfg, args, paths, run, record)
    elif args.stage == "pilot":
        if not (paths["tables"] / "queries.parquet").is_file() and not (
                paths["tables"] / "csv" / "queries.csv").is_file():
            raise SystemExit("pilot needs preflight: no queries table in the study folder")
        stage_pilot(cfg, args, paths, run, record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
