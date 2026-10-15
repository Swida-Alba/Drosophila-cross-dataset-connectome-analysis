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

    This script implements five stages, in the plan's order:

    `preflight`  re-derive the §0 axiom from the neuron index instead of trusting
        the CSV, gate roster/label-map equality, capture the live backend (sha,
        dirty flag, per-file digests against the plan's §8 block, the signatures
        this study calls), census the caches, freeze the parent rosters and the
        seeded background, and publish `workload_estimate.json`.
    `pilot`      revision 4's engineering pilot: one seeded eligible query per
        settled label through the whole chain, including null-baseline
        qualification, at a declared small depth. Kept because its measurements are
        what replaced three of the plan's own answers (plan §15).
    `homologs`   revision 5 (§16) step 1+2: ONE Connectivity Find Homolog run per
        clock type, fast mode, at the UI's own defaults (`UI_DEFAULTS` below —
        jaccard sort, vector pre-filtering on, Top N 100, K 25, M 5, synapse 3,
        morph qualification OFF), with that run's embedded visualization of the top
        6 candidate types. FAFB queries by type name because its settled label IS
        the native type, gated against the settled roster and falling back to exact
        bodyIds if the name resolves differently; male-CNS queries by exact member
        bodyIds because `HomologFinder` has no custom-group path and one native
        MCNS type straddles two settled labels.
    `visualize`  step 2's cohort: read the backend's own `visualized` /
        `visualization_rank` columns — the neurons the scenes contain — and never
        re-derive a top-6 of the driver's own.
    `morphvalues` step 3: production vector_v2 similarity for
        (group's clock cells) × (that group's rendered neurons), capped per type,
        through `fetch_source_skeletons` → `transform_queries` → `score_pairs`.
        VALUES ONLY: no null sample, no bar, no verdict, no target-vector-store
        write. Nothing this stage produces may be reported as qualified.

    The cohort stages (`nominate`, `prepare`, `vector`, `calibrate`, `sensitivity`)
    are NOT implemented and this script refuses to pretend: they exit with the stage
    name and the reason. Revision 5 is the shape the author chose instead, and §9.2's
    cohort specification stays written down as what this pass stops meeting.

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
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple  # noqa: E402

import numpy as np
import pandas as pd  # noqa: E402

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
    "HomologFinder.find_homologs_multi": HomologFinder.find_homologs_multi,
    "HomologFinder.get_bodyids_for_type": HomologFinder.get_bodyids_for_type,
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

STAGES_IMPLEMENTED = ("preflight", "pilot", "homologs", "visualize", "morphvalues", "report")
STAGES_KNOWN = STAGES_IMPLEMENTED + ("nominate", "prepare", "vector", "calibrate",
                                     "sensitivity", "all")


# ---------------------------------------------------------------- revision 5
#: The Find Homolog panel's own defaults, read from `ui/tabs/connectivity.py`
#: and `ui/config.py` `DEFAULTS` (`ui/local_config.json -> user_defaults` is empty,
#: so the built-ins are what the UI runs). Revision 5 searches each clock type the
#: way the default workflow does — including `jaccard` as the sort metric and
#: vector pre-filtering ON — because this pass reports what the default ranks.
UI_DEFAULTS = {
    "top_n": 100, "top_k": 25, "top_m": 5, "min_synapse_threshold": 3,
    "include_untyped_partners": True, "use_cache": True,
    "visualize_skeleton": True, "visualize_top_n": 6,
    "similarity_metric": "jaccard", "vector_prefiltering": True,
    "min_shared_partners": 2, "use_auto_type_mapping": True,
    "ensure_cache_complete": False, "output_folder_prefix": "homologs",
}

#: `TYPE_RENDER_MEMBER_CAP` in the backend's type-level scene (profile_comparator
#: .py:8871); the driver caps below it when `--morph-per-type` asks for fewer.
TYPE_RENDER_MEMBER_CAP = 20


def slug(label: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", str(label)).strip("_").lower()


def saveas_map(labels: Sequence[str] | None = None) -> Dict[str, str]:
    """Folder names for the 21 clock labels, made unique where the plain slug collides.

    Measured 2026-10-15: `LNd_CRY+` and `LNd_CRY-` both slug to `lnd_cry`, so the
    second group's export overwrote the first one's rendered scenes and the tree held
    20 folders for 21 groups. Only the colliding labels get a suffix, so every
    already-written folder keeps its name and a resumed pass still skips it.
    """
    labels = list(labels or sup.CLOCK_TYPES)
    base = {lab: slug(lab) for lab in labels}
    counts: Dict[str, int] = {}
    for name in base.values():
        counts[name] = counts.get(name, 0) + 1
    out: Dict[str, str] = {}
    for lab in labels:
        name = base[lab]
        if counts[name] > 1:
            suffix = ("plus" if "+" in lab else "minus" if "-" in lab
                      else sup.digest_text(lab)[:6])
            name = f"{name}_{suffix}"
        out[lab] = name
    return out


def type_resolver(probe):
    """Cached dataset-side resolution of a type name to its cells."""
    cache: Dict[str, set] = {}

    def resolve(name: str) -> set:
        if name not in cache:
            try:
                cache[name] = {sup.canon_id(b) for b in
                               probe.get_bodyids_for_type(str(name), probe.source_dataset)}
            except Exception:                              # noqa: BLE001
                cache[name] = set()
        return cache[name]
    return resolve


def group_query(dataset: str, label: str, members: Sequence[str], core: pd.DataFrame,
                resolve) -> Tuple[List[Any], str, str]:
    """The query list for one settled group, and why it is shaped that way.

    Both volumes go through the type-NAME path wherever a name is sound, because the
    numeric path costs ~134 s per cell while a name group costs ~150 s whatever its
    size. A name is sound only if every cell it resolves to belongs to this settled
    group — for FAFB that is the §0 identity, and for male-CNS it fails only for the
    three native types that straddle two settled labels, whose cells go in as exact
    bodyIds instead of dragging a sibling group's cells into this search.
    """
    want = {sup.canon_id(b) for b in members}
    straddling = sup.straddling_native_types(dataset, core)
    names, ids = sup.group_query_plan(core, label, members, straddling)
    accepted, notes = [], []
    for name in names:
        got = resolve(name)
        if got and got <= want:
            accepted.append(name)
        elif got:
            notes.append(f"{name} resolves outside the group ({len(got - want)} cells)")
        else:
            notes.append(f"{name} unresolved")
    covered = set()
    for name in accepted:
        covered |= resolve(name)
    leftover = sorted(want - covered)
    body_ids = sorted(set(ids) | set(leftover))
    if not accepted and not body_ids:
        return list(members), "bodyId_list", "no sound name query; whole group by bodyId"
    query = accepted + body_ids
    mode = ("type_name" if accepted and not body_ids else
            "mixed_names_bodyIds" if accepted and body_ids else "bodyId_list")
    reason = "; ".join(notes) if notes else (
        "all cells reached by sound native-type names" if not body_ids else
        f"{len(accepted)} name units + {len(body_ids)} exact bodyIds")
    return query, mode, reason


def find_run_folder(output_dir: Path, saveas: str, after: float) -> Path | None:
    """The folder this call wrote, found by name and mtime, never assumed."""
    candidates = sorted((p for p in output_dir.glob(f"*{saveas}*")
                         if p.is_dir() and p.stat().st_mtime >= after),
                        key=lambda p: p.stat().st_mtime)
    return candidates[-1] if candidates else None


def rendered_marks(ranks: pd.DataFrame, visualize_types: int) -> Dict[tuple, tuple]:
    """(queried type, candidate type) -> (rendered?, backend rank), from one folder.

    The backend writes these markers on the per-query summary, so they are read in the
    folder that produced them: a native type queried by two settled groups (male-CNS's
    three straddles) then carries each folder's own rendering, never a merged one.
    """
    marks: Dict[tuple, tuple] = {}
    if ranks is None or not len(ranks) or "target_type" not in ranks.columns:
        return marks
    query_col = "query" if "query" in ranks.columns else (
        "settled_query_label" if "settled_query_label" in ranks.columns else None)
    if query_col is None or "visualization_rank" not in ranks.columns:
        # A folder-level summary aggregates without the rendering columns; the
        # per-query summaries underneath it are what carry them.
        return marks
    rank_num = pd.to_numeric(ranks["visualization_rank"], errors="coerce")
    flag = (ranks["visualized"].astype(str).str.lower().isin(["true", "1"])
            if "visualized" in ranks.columns
            else pd.Series([False] * len(ranks), index=ranks.index))
    for q, t, rk, fl in zip(ranks[query_col].astype(str), ranks["target_type"].astype(str),
                             rank_num, flag):
        if bool(fl) or (rk == rk and rk <= int(visualize_types)):
            prev = marks.get((q, t))
            if prev is None or (rk == rk and (prev[1] != prev[1] or rk < prev[1])):
                marks[(q, t)] = (True, rk)
    return marks


def read_ranking(folder: Path) -> pd.DataFrame:
    """Every type-summary under one group folder, folder-level and per native query.

    The nested `by_type/<name>/results/type_summary.csv` files are the ones carrying
    `visualized` and `visualization_rank`, because the visualization runs per query;
    the folder-level summary aggregates without those columns.
    """
    frames = []
    top = folder / "results" / "type_summary.csv"
    if top.is_file():
        frames.append(pd.read_csv(top))
    frames += [pd.read_csv(nested) for nested in
               sorted((folder / "by_type").glob("*/results/type_summary.csv"))]
    if not frames:
        return pd.DataFrame()
    return (frames[0] if len(frames) == 1
            else pd.concat(frames, ignore_index=True))


def read_export(folder: Path, rel: str) -> pd.DataFrame:
    path = folder / rel
    if not path.is_file():
        return pd.DataFrame()
    return pd.read_csv(path, dtype={"bodyId": str, "source_bodyId": str,
                                   "target_bodyId": str})


def attach_settled(pairs: pd.DataFrame, settled: Dict[str, str], dataset: str) -> pd.DataFrame:
    """Candidate-level settled labels, joined per bodyId, with outsiders named by
    their native type. `is_same_type` stays native-level and is never relabelled."""
    out = pairs.copy()
    out["target_settled_label"] = out["target_bodyId"].map(
        lambda b: settled.get(sup.canon_id(b)))
    out["target_is_clock_core"] = out["target_settled_label"].notna()
    out["target_group_key"] = np.where(
        out["target_is_clock_core"], "clock:" + out["target_settled_label"].astype("string"),
        "outside:" + out.get("target_type", pd.Series("", index=out.index)).astype("string"))
    out["source_settled_label"] = out["source_bodyId"].map(
        lambda b: settled.get(sup.canon_id(b)))
    out["dataset"] = dataset
    return out


def gate_homolog_tables(groups: pd.DataFrame, pairs: pd.DataFrame) -> dict:
    """Refuse a pair table that cannot carry the group-level claim printed beside it.

    Three properties the delivered tables did not have, each measured on the
    contaminated generation (plan §16.5): a rebuild that swept the export directory wider
    than this protocol added the `pilot` stage's four single-cell exports, which named 4
    extra groups and 138 duplicated pairs; group labels that were the backend's `query`
    string rather than the §0 settled type; and a cohort built by appending both halves of
    the same frame. A gate on each, so the same mistake exits instead of publishing.
    """
    problems = []
    for ds, labels in groups.groupby("dataset")["settled_label"]:
        unknown = sorted(set(labels) - set(sup.CLOCK_TYPES))
        if unknown:
            problems.append(f"{ds}: {len(unknown)} group label(s) outside the 21 settled "
                            f"clock types, e.g. {unknown[:3]}")
        twice = [l for l, n in labels.value_counts().items() if n > 1]
        if twice:
            problems.append(f"{ds}: settled label searched twice: {twice[:3]}")
    if len(pairs):
        dup = int(pairs.duplicated(
            subset=["dataset", "source_bodyId", "target_bodyId"]).sum())
        if dup:
            problems.append(f"homolog_pairs: {dup} duplicate (dataset, source, target) "
                            "row(s) — the export sweep reached folders outside this "
                            "protocol's 21 groups per volume")
        stray = sorted(set(pairs["query_group"].dropna()) - set(sup.CLOCK_TYPES))
        if stray:
            problems.append(f"homolog_pairs.query_group: {stray[:3]} "
                            "is not a settled clock label")
    if problems:
        raise SystemExit("homologs refuses to publish — " + "; ".join(problems))
    return {"groups": int(len(groups)), "datasets": int(groups.dataset.nunique()),
            "duplicate_pair_rows": 0, "stray_group_labels": 0}


def rebuild_tables_from_exports(cfg: dict, args, paths: dict, run: str) -> dict:
    """Reassemble the homolog tables from the backend's own export folders.

    A scoped pass must not lose a sibling dataset's rows, and re-searching to recover
    them would cost an hour of adjacency expansion. The exports are the record: read
    them back and rebuild. Newest export folder wins per (dataset, settled group).

    The repair is a WHITELIST of this study's own 21 folder names per volume, not a
    sweep of the dataset directory. Measured 2026-10-16: a plain sweep also picked up
    the `pilot` stage's per-cell exports, whose query spelling is a bodyId, so they
    keyed separately instead of colliding with their own group — 46 group rows where
    the protocol has 42, 400 pilot rows folded into the 36,787 published pairs, and 138
    (dataset, source, target) pairs counted twice. Keying on the folder's own slug names
    each row by the settled label the protocol asked for, which the summary's `query`
    string never is for a group searched as several native types.
    """
    pair_frames, rank_frames, group_rows = [], [], []
    frames_before = 0
    slugs = {label: slug_ for label, slug_ in saveas_map().items()}
    by_length = sorted(slugs.items(), key=lambda kv: -len(kv[1]))
    for dataset in cfg["datasets"]:
        safe = sup.ROSTER[dataset]["index_dir"]
        core = sup.read_core(cfg, dataset)
        settled = dict(zip(core["bodyId"], core["settled_label"]))
        roots = {}
        for folder in sorted(paths["backend_runs"].glob(f"*/{safe}/*"),
                             key=lambda p: p.stat().st_mtime):
            if not (folder / "results" / "bodyid_results.csv").is_file():
                continue
            rest = folder.name[len(f"{safe}_"):] if folder.name.startswith(f"{safe}_") else ""
            label = next((lab for lab, slug_ in by_length
                          if rest == slug_ or rest.startswith(f"{slug_}_")), None)
            if label is None:
                continue
            # Newest export wins per settled group: a re-run writes a sibling folder,
            # and keeping both would double-count the same search.
            roots[label] = folder
        for name, folder in sorted(roots.items()):
            body = read_export(folder, "results/bodyid_results.csv")
            # Ranking comes from the per-query summaries: a group searched as several
            # native types has one `by_type/<name>/` subtree each, and only THOSE carry
            # `visualized`/`visualization_rank` — the folder-level summary is written
            # without them, which is why 12 of 21 male-CNS groups had nothing to join
            # against (measured 2026-10-16). Read both.
            ranks = read_ranking(folder)
            if not len(body):
                group_rows.append({"dataset": dataset, "settled_label": name,
                                   "query_mode": "rebuilt", "query_note": "no rows",
                                   "state": "no_rows", "elapsed_s": None})
                continue
            # The backend's own query spelling, kept beside the settled label it was
            # asked under: `LNd_CRY+_ITP+` searched as a name reads back the same, but
            # a group narrowed to exact ids reads back as that id list.
            query_spelling = (str(ranks["query"].iloc[0]) if len(ranks) and "query" in ranks
                              else str(body["source_type"].iloc[0]))
            pairs = attach_settled(body, settled, dataset)
            pairs["query_group"] = name
            pairs["query_spelling"] = query_spelling
            marks = rendered_marks(ranks, int(args.visualize_types))
            # A group searched as exact bodyIds has its per-query subtree keyed by the
            # id, so a row counts as rendered under either spelling.
            def _mark(a: str, b: str, body: str):
                hit = marks.get((str(a), str(b))) or marks.get((str(body), str(b)))
                return hit
            hits = [_mark(a, b, c) for a, b, c in
                    zip(pairs["source_type"], pairs["target_type"],
                        pairs["source_bodyId"])]
            pairs["was_rendered"] = [h is not None for h in hits]
            pairs["rendered_type_rank"] = [None if h is None else h[1] for h in hits]
            monotone = verify_sort_order(
                [r for r in pairs.to_dict("records")
                 if sup.canon_id(r["source_bodyId"]) == sup.canon_id(pairs.source_bodyId.iloc[0])],
                UI_DEFAULTS["similarity_metric"])
            group_rows.append({
                "dataset": dataset, "settled_label": name, "query_mode": "rebuilt",
                "query_spelling": query_spelling,
                "query_note": f"from {folder.name}", "members": int(
                    pairs["source_bodyId"].nunique()),
                "pairs_rows": int(len(pairs)),
                "distinct_targets": int(pairs["target_bodyId"].nunique()),
                "type_summary_rows": int(len(ranks)),
                "export_folder": str(folder),
                "monotone_in_requested_metric": bool(monotone.get("jaccard")),
                "monotone_columns": json.dumps(monotone, default=str),
                "elapsed_s": None, "state": "ok"})
            pair_frames.append(pairs)
            if len(ranks):
                ranks = ranks.copy()
                ranks["settled_query_label"] = name
                ranks["dataset"] = dataset
                rank_frames.append(ranks)
        rows_here = sum(len(f) for f in pair_frames[frames_before:])
        print(f"[60]   {dataset}: rebuilt {rows_here:,} rows from "
              f"{len(roots)} export folders")
        frames_before = len(pair_frames)
    pairs_all = pd.concat(pair_frames, ignore_index=True) if pair_frames else pd.DataFrame()
    ranks_all = pd.concat(rank_frames, ignore_index=True) if rank_frames else pd.DataFrame()
    groups = pd.DataFrame(group_rows)
    gates = gate_homolog_tables(groups, pairs_all)
    scoped = cfg["datasets"]
    writes = {"homolog_pairs": sup.write_scoped_frame(pairs_all, paths, "homolog_pairs", scoped),
              "group_type_ranking": sup.write_scoped_frame(ranks_all, paths,
                                                           "group_type_ranking", scoped),
              "homolog_groups": sup.write_scoped_frame(groups, paths, "homolog_groups", scoped)}

    manifest = {"protocol": sup.PROTOCOL, "revision": 5, "run_id": run,
                "stage": "homologs", "mode": "rebuilt_from_exports",
                "config_sha256": cfg["_config_sha256"], "datasets": list(scoped),
                "groups": int(len(groups)),
                "groups_with_rows": int((groups.state == "ok").sum()),
                "pairs_total": int(len(pairs_all)),
                "distinct_candidate_cells": int(pairs_all["target_bodyId"].nunique())
                if len(pairs_all) else 0,
                "sort_verified": int(groups.monotone_in_requested_metric.fillna(False).sum()),
                "gates": gates,
                "writes": {k: {kk: vv for kk, vv in v.items()
                               if kk in ("format", "rows", "parquet_error", "sha256",
                                         "parquet_coerced_columns")}
                           for k, v in writes.items()},
                "finished_at": sup.now_stamp()}
    # One naming rule for both modes, so a rebuild replaces its own generation.
    sup.write_json(paths["manifests"] / sup.manifest_name("homologs_manifest", scoped),
                   manifest)
    return manifest


def stage_homologs(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    """Revision 5 step 1+2: one fast-mode, UI-default search per settled type,
    with that run's own embedded top-6-type visualization."""
    if args.rebuild_from_exports:
        print(f"[60] homologs (rebuild from exports) — {datetime.now():%Y-%m-%d %H:%M:%S}")
        return rebuild_tables_from_exports(cfg, args, paths, run)
    print(f"[60] homologs — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[60]   UI defaults in force: {UI_DEFAULTS}")
    started = time.perf_counter()
    pair_frames, rank_frames, group_rows = [], [], []
    for dataset in cfg["datasets"]:
        safe = sup.ROSTER[dataset]["index_dir"]
        core = sup.read_core(cfg, dataset)
        settled = dict(zip(core["bodyId"], core["settled_label"]))
        labelmap = sup.read_labelmap(cfg)[dataset]
        out_dir = paths["backend_runs"] / run / safe
        out_dir.mkdir(parents=True, exist_ok=True)
        probe = HomologFinder(source_dataset=dataset, target_dataset=dataset,
                              output_dir=str(out_dir), verbose=False)
        resolve = type_resolver(probe)
        slugs = saveas_map()
        for label in sup.CLOCK_TYPES:
            members = labelmap.get(label, [])
            if not members:
                group_rows.append({"dataset": dataset, "settled_label": label,
                                   "state": "no_members_in_labelmap", "elapsed_s": 0.0})
                continue
            query, mode, reason = group_query(dataset, label, members, core, resolve)
            name_units = sum(1 for q in query if not str(q).isdigit())
            body_units = len(query) - name_units
            saveas = f"{safe}_{slugs[label]}"
            if args.skip_existing_exports:
                # A resumed pass must not re-search what an interrupted one already
                # exported; the exports are the record and the rebuild path reads them.
                done = sorted(paths["backend_runs"].glob(
                    f"*/{safe}/{saveas}*/results/bodyid_results.csv"))
                if done:
                    group_rows.append({
                        "dataset": dataset, "settled_label": label, "query_mode": mode,
                        "query_note": "skipped: export already present",
                        "members": len(members), "name_units": name_units,
                        "bodyId_units": body_units,
                        "pairs_rows": None, "distinct_targets": None,
                        "type_summary_rows": None,
                        "export_folder": str(done[-1].parent.parent),
                        "monotone_in_requested_metric": None, "monotone_columns": None,
                        "elapsed_s": 0.0, "state": "skipped_existing_export"})
                    print(f"[60]   {dataset}/{label}: skipped — export exists at "
                          f"{done[-1].parent.parent.name}")
                    continue
            finder = HomologFinder(source_dataset=dataset, target_dataset=dataset,
                                   output_dir=str(out_dir), saveas=saveas,
                                   verbose=args.verbose, **UI_DEFAULTS)
            t0 = time.perf_counter()
            result = finder.find_homologs_multi(
                source=query, use_fast=True, similarity_metric=UI_DEFAULTS["similarity_metric"],
                visualize_skeleton=True, visualize_top_n=UI_DEFAULTS["visualize_top_n"],
                morph_qualify=False, output_dir=str(out_dir), saveas=saveas,
                show_progress=False)
            elapsed = round(time.perf_counter() - t0, 2)
            frame = (result if isinstance(result, pd.DataFrame)
                     else pd.DataFrame(result or []))
            folder = find_run_folder(out_dir, saveas, t0 - 1)
            pairs = attach_settled(frame, settled, dataset) if len(frame) else pd.DataFrame()
            ranks = read_ranking(folder) if folder else pd.DataFrame()
            spelling = (str(ranks["query"].iloc[0]) if len(ranks) and "query" in ranks
                        else ",".join(str(q) for q in query))
            if len(pairs):
                pairs["query_group"] = label
                pairs["query_spelling"] = spelling
                marks = rendered_marks(ranks, int(args.visualize_types))
                hits = [marks.get((str(a), str(b))) or marks.get((str(c), str(b)))
                        for a, b, c in zip(pairs["source_type"], pairs["target_type"],
                                           pairs["source_bodyId"])]
                pairs["was_rendered"] = [h is not None for h in hits]
                pairs["rendered_type_rank"] = [None if h is None else h[1] for h in hits]
            monotone = verify_sort_order(
                pairs[pairs.source_bodyId.astype(str) == str(pairs.source_bodyId.iloc[0])]
                .to_dict("records"), UI_DEFAULTS["similarity_metric"]) if len(pairs) else {}
            group_rows.append({
                "dataset": dataset, "settled_label": label, "query_mode": mode,
                "query_spelling": spelling,
                "query_note": reason, "members": len(members),
                "name_units": name_units, "bodyId_units": body_units,
                "pairs_rows": int(len(pairs)), "distinct_targets": int(
                    pairs["target_bodyId"].nunique()) if len(pairs) else 0,
                "type_summary_rows": int(len(ranks)),
                "export_folder": str(folder) if folder else None,
                "monotone_in_requested_metric": bool(monotone.get("jaccard")),
                "monotone_columns": json.dumps(monotone, default=str),
                "elapsed_s": elapsed,
                "state": "ok" if len(pairs) else "no_rows",
            })
            print(f"[60]   {dataset}/{label}: {mode} {len(members)} cells -> "
                  f"{len(pairs):,} rows in {elapsed}s "
                  f"{'(sort=ok)' if monotone.get('jaccard') else '(SORT NOT VERIFIED)'}")
            if len(pairs):
                pair_frames.append(pairs)
            if len(ranks):
                ranks = ranks.copy()
                ranks["settled_query_label"] = label
                ranks["dataset"] = dataset
                rank_frames.append(ranks)
    pairs_all = pd.concat(pair_frames, ignore_index=True) if pair_frames else pd.DataFrame()
    ranks_all = pd.concat(rank_frames, ignore_index=True) if rank_frames else pd.DataFrame()
    groups = pd.DataFrame(group_rows)
    # Gate BEFORE writing: a table that fails this must not reach the study folder even
    # for the seconds it takes the next stage to read it back.
    gates = gate_homolog_tables(groups, pairs_all)
    sup.write_scoped_frame(pairs_all, paths, "homolog_pairs", cfg["datasets"])
    sup.write_scoped_frame(ranks_all, paths, "group_type_ranking", cfg["datasets"])
    sup.write_scoped_frame(groups, paths, "homolog_groups", cfg["datasets"])
    manifest = {
        "protocol": sup.PROTOCOL, "revision": 5, "run_id": run, "stage": "homologs",
        "mode": "searched", "stamp": args.stamp, "config_sha256": cfg["_config_sha256"],
        "datasets": list(cfg["datasets"]),
        "ui_defaults": UI_DEFAULTS, "type_render_member_cap": TYPE_RENDER_MEMBER_CAP,
        "groups_requested": int(len(groups)), "groups_with_rows": int((groups.state == "ok").sum()),
        "query_modes": groups.query_mode.value_counts().to_dict(),
        "sort_verified": int(groups.monotone_in_requested_metric.fillna(False).sum()),
        "gates": gates,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "pairs_total": int(len(pairs_all)),
        "distinct_candidate_cells": int(pairs_all["target_bodyId"].nunique()) if len(pairs_all) else 0,
        "candidates_in_clock_core": int(pairs_all["target_is_clock_core"].sum()) if len(pairs_all) else 0,
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(paths["manifests"] / sup.manifest_name("homologs_manifest", cfg["datasets"]),
                   manifest)
    sup.write_checkpoint(paths, run, "homologs", {"status": "complete",
                                                 "config_sha256": cfg["_config_sha256"]})
    print(f"[60]   groups {manifest['groups_with_rows']}/{manifest['groups_requested']}, "
          f"{manifest['pairs_total']:,} pair rows, "
          f"{manifest['distinct_candidate_cells']:,} distinct candidates")
    if manifest["groups_with_rows"] != manifest["groups_requested"]:
        print("[60]   GATE: some groups returned no rows — see homolog_groups")
    print(f"[60] record: {record}")
    return manifest


def read_view(csv_dir: Path, name: str, dtype: dict | None = None) -> pd.DataFrame:
    """A table view, tolerating an absent or zero-column file.

    An empty CSV (a stage that legitimately wrote no rows) makes pandas raise
    `EmptyDataError`, which is a coverage state, not a crash: measured on the first
    revision-5 downstream pass, where a 0-byte `rendered_candidate_pairs.csv` turned
    the report stage into a traceback.
    """
    path = csv_dir / f"{name}.csv"
    if not path.is_file() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path, dtype=dtype or {})
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def stage_visualize(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    """Revision 5 step 2: publish the cohort the embedded type-level scene rendered.

    The backend chose it — `type_summary.csv` carries `visualized` and
    `visualization_rank` — so this stage reads that ranking instead of re-deriving a
    top-6 of its own, which is what keeps the reviewed set and the recorded set one set.
    """
    print(f"[60] visualize — {datetime.now():%Y-%m-%d %H:%M:%S}")
    started = time.perf_counter()
    csv_dir = paths["tables"] / "csv"
    if not (csv_dir / "homolog_pairs.csv").is_file() or not (
            csv_dir / "group_type_ranking.csv").is_file():
        raise SystemExit("visualize needs the homologs stage: no homolog_pairs/group_type_ranking view")
    pairs = read_view(csv_dir, "homolog_pairs",
                      dtype={"source_bodyId": str, "target_bodyId": str})
    ranks = read_view(csv_dir, "group_type_ranking")
    queries = read_view(csv_dir, "queries", dtype={"bodyId": str})
    if not len(pairs) or not len(ranks) or not len(queries):
        raise SystemExit(f"visualize has nothing to join: pairs={len(pairs)} "
                         f"ranks={len(ranks)} queries={len(queries)}")
    if "visualization_rank" not in ranks.columns and "visualized" not in ranks.columns:
        raise SystemExit("group_type_ranking carries neither visualization_rank nor visualized")
    ranks["rank_num"] = pd.to_numeric(ranks.get("visualization_rank"), errors="coerce")
    flagged = ranks.get("visualized").astype(str).str.lower().isin(["true", "1"])
    selected = ranks[(ranks.rank_num <= int(args.visualize_types)) | flagged].copy()

    # Which candidates were rendered, per SETTLED group. The backend's ranking is
    # keyed by the queried type name, and one male-CNS group is searched as several
    # native names, so keying the cohort by that spelling collapsed a folder's rows
    # onto one label and left 12 of 21 male-CNS groups with no cohort at all
    # (measured 2026-10-16). The marker is therefore joined onto the pair rows
    # themselves: a row is rendered when its own (queried type, candidate type) pair
    # carries the backend's `visualized`/`visualization_rank`, and its group is the
    # source cell's settled label, which the export already states.
    if "was_rendered" not in pairs.columns:
        raise SystemExit("homolog_pairs carries no was_rendered column; re-run the "
                         "homologs stage (the marker is attached where the folder that "
                         "rendered it is still known)")
    marked = pairs[pairs["was_rendered"] == True].copy()  # noqa: E712
    unmapped = int(len(pairs) - len(marked))
    print(f"[60]   rendered pairs marked by the backend's own per-query summary: "
          f"{len(marked):,} of {len(pairs):,} rows, "
          f"{marked.groupby(['dataset', 'source_settled_label']).ngroups} (dataset, group) cells")

    qmap = {(ds, lab): set(g["bodyId"].astype(str))
            for (ds, lab), g in queries.groupby(["dataset", "settled_label"])}
    keep_per_type = min(int(args.morph_per_type), TYPE_RENDER_MEMBER_CAP)
    cohort_frames, per_type_rows = [], []
    rows_in_groups = 0
    for (dataset, group), grp in marked.groupby(["dataset", "source_settled_label"],
                                                dropna=False):
        if not isinstance(group, str):
            continue
        members = qmap.get((dataset, group), set())
        cand = grp.copy()
        if not len(cand):
            continue
        cand["settled_group"] = group
        cand["target_in_own_query_group"] = cand["target_bodyId"].astype(str).isin(members)
        rows_in_groups += len(cand)
        # Collect the kept ids FIRST and filter once: filtering `cand` inside the
        # per-type loop emptied it for every type after the first, which is how the
        # first downstream pass produced 461 ranked types and a zero-cell cohort.
        keep_ids: set = set()
        for type_name, sub in cand.groupby(cand["target_type"].astype(str)):
            ids = sorted(set(sub["target_bodyId"].astype(str)))
            kept = ids[:keep_per_type]
            keep_ids |= set(kept)
            per_type_rows.append({
                "dataset": dataset, "settled_group": group, "candidate_type": type_name,
                "rendered_type_rank": (sub["rendered_type_rank"].iloc[0]
                                       if "rendered_type_rank" in sub
                                       and sub["rendered_type_rank"].notna().any() else None),
                "members_in_export": len(ids), "members_kept": len(kept),
                "kept_bodyIds": json.dumps(kept), "cap_applied": len(ids) > len(kept),
                "cap": keep_per_type})
        cohort_frames.append(cand[cand["target_bodyId"].astype(str).isin(keep_ids)].assign(
            within_per_type_cap=True))
        cohort_frames.append(cand[~cand["target_bodyId"].astype(str).isin(keep_ids)].assign(
            within_per_type_cap=False))
    cohort = pd.concat(cohort_frames, ignore_index=True) if cohort_frames else pd.DataFrame()
    # One row per marked pair, no more: the first cohort frame appended the capped and
    # the uncapped halves of the same group, which published 34,067 rows for 19,152
    # marked pairs and left the per-type cap binding nothing (plan §16.5).
    if len(cohort) != rows_in_groups:
        raise SystemExit(f"visualize refuses: the cohort has {len(cohort)} rows for "
                         f"{rows_in_groups} marked pair rows inside a settled group — a "
                         f"group's capped and uncapped frames were both appended")
    per_type_frame = pd.DataFrame(per_type_rows)
    sup.write_scoped_frame(marked[["dataset", "source_settled_label", "source_type",
                                   "target_type", "rendered_type_rank",
                                   "jaccard"]].drop_duplicates(),
                           paths, "rendered_types", cfg["datasets"])
    sup.write_scoped_frame(per_type_frame, paths, "rendered_neurons", cfg["datasets"])
    sup.write_scoped_frame(cohort, paths, "rendered_candidate_pairs", cfg["datasets"])

    pairs_to_score = 0
    for (dataset, group), grp in cohort.groupby(["dataset", "settled_group"], dropna=False):
        q_cells = queries[(queries.dataset == dataset)
                          & (queries.settled_label == group)]["bodyId"].tolist()
        pairs_to_score += len(q_cells) * grp["target_bodyId"].nunique()
    manifest = {
        "protocol": sup.PROTOCOL, "revision": 5, "run_id": run, "stage": "visualize",
        "config_sha256": cfg["_config_sha256"],
        "visualize_types": int(args.visualize_types), "morph_per_type": int(args.morph_per_type),
        "effective_cap_per_type": keep_per_type, "type_render_member_cap": TYPE_RENDER_MEMBER_CAP,
        "ranking_rows": int(len(ranks)), "selected_type_rows": int(len(selected)),
        "marked_pair_rows": int(len(marked)), "cohort_rows": int(len(cohort)),
        "cohort_rows_equal_marked": bool(len(cohort) == rows_in_groups),
        "groups_with_candidates": int(cohort["settled_group"].nunique()) if len(cohort) else 0,
        "pair_rows_not_marked_rendered": unmapped,
        "candidate_types": int(per_type_frame.candidate_type.nunique()) if len(per_type_frame) else 0,
        "distinct_candidate_cells": int(cohort["target_bodyId"].nunique()) if len(cohort) else 0,
        # The per-type cap is a GRADE on the cohort, not a filter on the scoring: the
        # scored set is every cell the backend rendered, and `within_per_type_cap` says
        # which cells the cap would have kept. Measured 2026-10-16 — the first pass
        # appended the capped and uncapped rows together, so the table held 34,067 rows
        # for 19,152 marked pairs and the cap silently bound nothing.
        "candidate_cells_within_cap": int(cohort[cohort.within_per_type_cap]
                                          ["target_bodyId"].nunique()) if len(cohort) else 0,
        "cap_semantics": ("scored = every rendered candidate cell; per-type cap "
                          f"{keep_per_type} recorded, not applied"),
        "candidate_neuron_slots": int(per_type_frame.members_kept.sum()) if len(per_type_frame) else 0,
        "pairs_to_score": int(pairs_to_score),
        "elapsed_s": round(time.perf_counter() - started, 2),
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(paths["manifests"] / "visualize_manifest.json", manifest)
    sup.write_checkpoint(paths, run, "visualize", {"status": "complete",
                                                  "config_sha256": cfg["_config_sha256"]})
    print(f"[60]   {manifest['selected_type_rows']:,} rendered type rows -> "
          f"{manifest['distinct_candidate_cells']:,} candidate cells, "
          f"{manifest['candidate_neuron_slots']:,} per-type slots, "
          f"{manifest['pairs_to_score']:,} pairs to score")
    print(f"[60] record: {record}")
    return manifest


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


def stage_morphvalues(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    """Revision 5 step 3: production vector_v2 VALUES for the visualized cohort.

    `fetch_source_skeletons` -> `transform_queries` -> `score_pairs`, which is the
    qualification path's scoring kernel with the baseline removed: no null sample is
    drawn, no bar is computed, no verdict is written, and no `TargetVectorStore` is
    touched (the caches passed here are in-memory dicts, so a repeated candidate is
    vectorized once per volume and nothing lands on disk).
    """
    print(f"[60] morphvalues — {datetime.now():%Y-%m-%d %H:%M:%S}")
    started = time.perf_counter()
    csv_dir = paths["tables"] / "csv"
    cohort_path = csv_dir / "rendered_candidate_pairs.csv"  # read via read_view below
    if not cohort_path.is_file():
        raise SystemExit("morphvalues needs the visualize stage: no rendered_candidate_pairs view")
    cohort = read_view(csv_dir, "rendered_candidate_pairs",
                       dtype={"source_bodyId": str, "target_bodyId": str})
    if not len(cohort):
        raise SystemExit("morphvalues has an empty rendered cohort; re-run `visualize` — an "
                         "empty cohort means the ranking/type join produced nothing, not "
                         "that there is nothing to score")
    queries = read_view(csv_dir, "queries", dtype={"bodyId": str})
    queries = pd.read_csv(csv_dir / "queries.csv", dtype={"bodyId": str})
    morphology = cfg["morphology"]
    rows, states, timings = [], [], {}
    for dataset in cfg["datasets"]:
        vector_cache: dict = {}
        side_cache: dict = {}
        # Why a pair can carry no value: `score_pairs` scores from local material,
        # so a target outside the vector cache AND the skeleton cache is a coverage
        # gap with a name, not a silent hole (measured: 144 male-CNS outsider cells).
        local_universe = set(mcd.dataset_bodyids(dataset, project_root=str(be.DROCAT)))
        local_skels = set(mcd._skeleton_cached_ids(dataset, project_root=str(be.DROCAT)))
        local_ids = local_universe | local_skels
        here = cohort[cohort.dataset == dataset]
        qmap = {lab: sorted(set(g["bodyId"])) for lab, g in
                queries[queries.dataset == dataset].groupby("settled_label")}
        for group, grp in here.groupby("settled_group", dropna=False):
            q_ids = qmap.get(group, [])
            t_ids = sorted(set(grp["target_bodyId"].astype(str)))
            if not q_ids or not t_ids:
                states.append({"dataset": dataset, "settled_group": group, "state":
                               "no_query_cells" if not q_ids else "no_candidates",
                               "queries": len(q_ids), "targets": len(t_ids)})
                continue
            t0 = time.perf_counter()
            # `score_pairs` scores from local material only, so an outsider cell with
            # no cached skeleton comes back valueless. The fix is the acquisition the
            # visualization already does — DROCAT's own fetcher, NeuPrint online for
            # male-CNS and the release bundle for FAFB, persisting into the cache the
            # scorer reads — but driven off actual starvation rather than a membership
            # guess: score first, then fetch only the targets that produced nothing,
            # so FAFB's cells (already served by the vector cache) are never re-fetched.
            skeletons = mcd.fetch_source_skeletons(
                dataset, [int(b) for b in q_ids], project_root=str(be.DROCAT),
                allow_fetch=not args.offline)
            q_neurons, ok_bids = mcd.transform_queries(dataset, dataset, skeletons)
            fetch_s = round(time.perf_counter() - t0, 2)
            got: dict = {}
            score_s, targets_fetched, starved_first = 0.0, 0, 0
            for attempt in (1, 2):
                t0s = time.perf_counter()
                frame = mcd.score_pairs(dataset, dataset, q_neurons,
                                        [int(b) for b in ok_bids], [int(b) for b in t_ids],
                                        project_root=str(be.DROCAT),
                                        vector_cache=vector_cache, side_cache=side_cache)
                score_s = round(score_s + time.perf_counter() - t0s, 2)
                got = {}
                if frame is not None and len(frame):
                    for rec in frame.to_dict("records"):
                        key = (sup.canon_id(rec["source_bodyId"]),
                               sup.canon_id(rec["target_bodyId"]))
                        value = rec.get("morph_v2_similarity")
                        got[key] = (None if value is None or pd.isna(value) else float(value),
                                    rec.get("query_side"), rec.get("target_side"),
                                    rec.get("pair_side"))
                if attempt == 2 or args.offline:
                    break
                starved = [t for t in t_ids
                           if all(got.get((sup.canon_id(q), sup.canon_id(t)), (None,))[0] is None
                                  for q in q_ids)]
                starved_first = len(starved)
                if not starved:
                    break
                fetched = mcd.fetch_source_skeletons(
                    dataset, [int(t) for t in starved], project_root=str(be.DROCAT),
                    allow_fetch=True) or {}
                targets_fetched = len(fetched)
                if not targets_fetched:
                    break
                local_ids |= {int(t) for t in fetched}
            for q in q_ids:
                for t in t_ids:
                    value, qs, ts, side = got.get((q, t), (None, None, None, None))
                    row_ref = grp[grp["target_bodyId"].astype(str) == t]
                    rows.append({
                        "dataset": dataset, "settled_group": group,
                        "source_bodyId": q, "target_bodyId": t,
                        "target_type": row_ref["target_type"].iloc[0],
                        "rendered_type_rank": row_ref["rendered_type_rank"].iloc[0],
                        "target_in_own_query_group": bool(
                            row_ref.get("target_in_own_query_group", pd.Series([False])).iloc[0]),
                        "target_settled_label": (
                            row_ref["target_settled_label"].iloc[0]
                            if "target_settled_label" in row_ref.columns else None),
                        "morph_v2_similarity": value,
                        "query_side": qs, "target_side": ts, "pair_side": side,
                        "state": "value" if value is not None else "no_value",
                        "reason": ("scored" if value is not None else
                                   "query_skeleton_unavailable"
                                   if sup.canon_id(q) not in {sup.canon_id(b) for b in ok_bids}
                                   else "target_not_in_local_morphology_cache"
                                   if int(t) not in local_ids
                                   else "target_scored_but_no_finite_value"),
                        "target_in_local_morphology_cache": bool(int(t) in local_ids),
                        "baseline": "none: no null sample, no bar, no verdict",
                        "weights": json.dumps(morphology["weights"]),
                        "spatial_overlap": bool(morphology["spatial_overlap"]),
                    })
            timings[f"{dataset}|{group}"] = {"queries": len(q_ids), "targets": len(t_ids),
                                             "targets_starved_first_pass": starved_first,
                                             "targets_acquired": targets_fetched,
                                             "queried_pairs": len(q_ids) * len(t_ids),
                                             "values": sum(1 for r in rows
                                                           if r["dataset"] == dataset
                                                           and r["settled_group"] == group
                                                           and r["state"] == "value"),
                                             "fetch_s": fetch_s, "score_s": score_s}
            print(f"[60]   {dataset}/{group}: {len(q_ids)}x{len(t_ids)} pairs, "
                  f"{timings[f'{dataset}|{group}']['values']} values "
                  f"(fetch {fetch_s}s, score {score_s}s)")
    values = pd.DataFrame(rows)
    sup.write_scoped_frame(values, paths, "morph_values", cfg["datasets"])
    if len(states):
        sup.write_frame(pd.DataFrame(states), paths["tables"] / "morphvalue_states.parquet")
    scored = int((values.state == "value").sum()) if len(values) else 0
    manifest = {
        "protocol": sup.PROTOCOL, "revision": 5, "run_id": run, "stage": "morphvalues",
        "config_sha256": cfg["_config_sha256"], "method": "vector_v2",
        "weights": morphology["weights"], "spatial_overlap": morphology["spatial_overlap"],
        "baseline": "none (values only, per the author's revision 5 directive)",
        "pairs_requested": int(len(values)), "pairs_with_value": scored,
        "pairs_without_value": int(len(values) - scored),
        "distinct_neurons_scored": int(values.target_bodyId.nunique()) if len(values) else 0,
        "value_summary": (None if not scored else
                          {k: float(v) for k, v in values.loc[values.state == "value",
                                                              "morph_v2_similarity"]
                           .describe().items() if k in
                           ("count", "mean", "std", "min", "25%", "50%", "75%", "max")}),
        "targets_acquired_online": int(sum(d.get("targets_acquired", 0)
                                          for d in timings.values())),
        "store_writes": "none: score_pairs takes in-memory caches only",
        "per_group": timings, "elapsed_s": round(time.perf_counter() - started, 1),
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(paths["manifests"] / "morphvalues_manifest.json", manifest)
    sup.write_checkpoint(paths, run, "morphvalues", {"status": "complete",
                                                    "config_sha256": cfg["_config_sha256"]})
    print(f"[60]   {scored:,}/{len(values):,} pairs carry a vector_v2 value")
    print(f"[60] record: {record}")
    return manifest


def top_outsider(grp: pd.DataFrame, what: str):
    """The outsider candidate type with the best mean value, or the mean itself.

    `None` when the group reached no outsider at all, so the column cannot be read as
    a zero.
    """
    out = grp[grp.target_settled_label.isna()]
    if not len(out):
        return None
    if what == "value":
        return round(float(out.morph_v2_similarity.max()), 4)
    means = out.groupby("target_type").morph_v2_similarity.mean()
    return str(means.sort_values(ascending=False).index[0])


def stage_report(cfg: dict, args, paths: dict, run: str, record: Path) -> dict:
    """Revision 5 step 4: the readable outputs — per-group summary, the outsider-type
    rollup, and a study README that states what these numbers are and are not."""
    print(f"[60] report — {datetime.now():%Y-%m-%d %H:%M:%S}")
    csv_dir = paths["tables"] / "csv"
    groups = read_view(csv_dir, "homolog_groups")
    per_type = read_view(csv_dir, "rendered_neurons")
    cohort = read_view(csv_dir, "rendered_candidate_pairs",
                       dtype={"source_bodyId": str, "target_bodyId": str})
    values = read_view(csv_dir, "morph_values", dtype={"source_bodyId": str,
                                                      "target_bodyId": str})
    missing = [n for n, frame in (("homolog_groups", groups),
                                  ("rendered_neurons", per_type),
                                  ("rendered_candidate_pairs", cohort),
                                  ("morph_values", values)) if not len(frame)]
    if missing:
        raise SystemExit(f"report needs earlier stages; empty or absent: {missing}")
    have = values[values.state == "value"].copy()

    rows = []
    for (dataset, group), grp in have.groupby(["dataset", "settled_group"], dropna=False):
        rows.append({
            "dataset": dataset, "settled_group": group,
            "candidate_cells": int(grp.target_bodyId.nunique()),
            "candidate_types": int(grp.target_type.nunique()),
            "pairs_with_value": int(len(grp)),
            "value_mean": round(float(grp.morph_v2_similarity.mean()), 4),
            "value_median": round(float(grp.morph_v2_similarity.median()), 4),
            "value_max": round(float(grp.morph_v2_similarity.max()), 4),
            "outside_core_share": round(float((~grp.target_settled_label.notna()).mean()), 4),
            "top_type_by_mean": (grp.groupby("target_type").morph_v2_similarity.mean()
                                 .sort_values(ascending=False).index[0]),
            # The backend's top-6 scene usually contains the group's own type, so the
            # plain leader is often a clock cell; the outsider leader is the column
            # that answers the question the pass was asked.
            "top_outsider_type_by_mean": top_outsider(grp, "target_type"),
            "top_outsider_value_mean": top_outsider(grp, "value"),
            "outsider_cells": int(grp[grp.target_settled_label.isna()]
                                  .target_bodyId.nunique()),
        })
    summary = pd.DataFrame(rows)
    sup.write_frame(summary, paths["tables"] / "summary_by_group.parquet")

    rollup = (have[have.target_settled_label.isna()]
              .groupby(["dataset", "target_type"])
              .agg(candidate_cells=("target_bodyId", "nunique"),
                   groups_reaching_it=("settled_group", "nunique"),
                   pairs=("morph_v2_similarity", "size"),
                   value_mean=("morph_v2_similarity", "mean"),
                   value_max=("morph_v2_similarity", "max")).reset_index()
              .sort_values(["groups_reaching_it", "value_mean"], ascending=False))
    rollup["value_mean"] = rollup.value_mean.round(4)
    rollup["value_max"] = rollup.value_max.round(4)
    sup.write_frame(rollup, paths["tables"] / "outsider_type_rollup.parquet")

    # Published from the manifest that wrote the tables, not asserted here: an integrity
    # line in a README has to name the run it describes.
    homologs_manifest = paths["manifests"] / sup.manifest_name("homologs_manifest",
                                                               cfg["datasets"])
    gates = (json.loads(homologs_manifest.read_text()).get("gates")
             if homologs_manifest.is_file() else None)
    manifest = {
        "protocol": sup.PROTOCOL, "revision": 5, "run_id": run, "stage": "report",
        "config_sha256": cfg["_config_sha256"],
        "groups_searched": int(len(groups)), "groups_with_rows": int((groups.state == "ok").sum()),
        "query_modes": groups.query_mode.value_counts().to_dict() if "query_mode" in groups else {},
        "pairs_requested": int(len(values)), "pairs_with_value": int(len(have)),
        "pairs_without_value": int(len(values) - len(have)),
        "reasons": values.state.value_counts().to_dict(),
        "distinct_candidate_cells_scored": int(have.target_bodyId.nunique()) if len(have) else 0,
        "candidate_type_slots_kept": int(per_type.members_kept.sum()) if len(per_type) else 0,
        "candidate_types_where_cap_bit": int(per_type.cap_applied.sum()) if len(per_type) else 0,
        "rendered_type_rows": int(len(per_type)) if len(per_type) else 0,
        # The cap is a grade on the cohort, so the README must say how many of the scored
        # cells the cap would have kept — the scored set is every rendered cell (§16.5).
        "cohort_rows": int(len(cohort)),
        "cohort_cells_within_cap": (int(cohort[cohort["within_per_type_cap"] == True]  # noqa: E712
                                        ["target_bodyId"].nunique())
                                    if "within_per_type_cap" in cohort else None),
        "homologs_gates": gates,
        "outsider_cells": int(have[have.target_settled_label.isna()].target_bodyId.nunique())
        if len(have) else 0,
        "summary_by_group_rows": int(len(summary)),
        "outsider_types": int(len(rollup)),
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(paths["manifests"] / "report_manifest.json", manifest)

    hero = rollup.head(12).to_dict("records") if len(rollup) else []
    readme = [
        "# Clock-like candidates: type-level homolog finding, top-6 visualization, vector_v2 values",
        "",
        f"Protocol `drocat_clock_candidates/v2`, plan **revision 5** (§16 of "
        "`todo-list/plan-2026-10-14-clock-similar-candidates.md`). Run "
        f"`{run}` on {sup.now_stamp()}.",
        "",
        "**What this folder holds.** One Connectivity Find Homolog run per settled clock "
        "type at the UI's own defaults (fast mode, jaccard sort, vector pre-filtering on, "
        "Top N 100 / K 25 / M 5 / synapse 3, morphology qualification OFF); that run's own "
        "embedded top-6-candidate-type visualization; and production vector_v2 similarity "
        "VALUES for the clock cells of a group against the neurons those scenes rendered.",
        "",
        "**What these numbers are NOT.** There is no null sample, no reference bar and no "
        "qualification verdict anywhere in this folder, by the author's directive. A high "
        "`morph_v2_similarity` here is a measured resemblance, not evidence that a cell is "
        "clock-like, and nothing here counts as a qualified candidate census or supports a "
        "Figure 3 claim. The revision 4 machinery (background cohort, null ledger, "
        "qualification, folds, NBLAST) is specified in §9-§12 and was not run.",
        "",
        f"- Groups searched: {manifest['groups_searched']} "
        f"({manifest['groups_with_rows']} returned rows; query modes "
        f"{manifest['query_modes']}).",
        f"- Pair rows: {manifest['pairs_requested']:,} requested, "
        f"{manifest['pairs_with_value']:,} carry a value, "
        f"{manifest['pairs_without_value']:,} do not.",
        f"- Distinct candidate cells scored: {manifest['distinct_candidate_cells_scored']:,}, "
        f"of which {manifest['outsider_cells']:,} are outside the settled clock rosters.",
        f"- Cohort slots kept under the per-type cap: {manifest['candidate_type_slots_kept']:,} "
        f"across {manifest['rendered_type_rows']} rendered (group, type) pairs; the cap bound "
        f"the member list in {manifest['candidate_types_where_cap_bit']} of them.",
        f"- The scored cohort is every rendered cell ({manifest['cohort_rows']:,} marked pairs), "
        f"of which {manifest['cohort_cells_within_cap']:,} cells sit within the per-type cap — "
        f"the cap is published as `within_per_type_cap` on each cohort row, not applied as a "
        f"filter, so a capped reading is recoverable from these tables without re-scoring.",
        f"- Table gates recorded with the run that wrote them: {manifest['homologs_gates']}.",
        "",
        "## Tables",
        "",
        "| File | Rows | Reading |",
        "| --- | --- | --- |",
        "| `tables/csv/homolog_pairs.csv` | every exported bodyId row per group, with the "
        "candidate's settled label attached by bodyId (or `outside:<native type>`) | the "
        "connectivity evidence |",
        "| `tables/csv/homolog_groups.csv` | one row per settled group per volume: the label "
        "asked for, the backend's own query spelling, members, rows, monotonicity | what was "
        "searched, in whose words |",
        "| `tables/csv/group_type_ranking.csv` | the backend's type summary, including its "
        "own `visualized` / `visualization_rank` | what the default workflow ranked |",
        "| `tables/csv/rendered_neurons.csv` | per (group, candidate type): members in the "
        "export, members kept under the cap, whether the cap bit | the cohort that was scored |",
        "| `tables/csv/rendered_candidate_pairs.csv` | one row per marked (query cell, "
        "candidate cell), with `within_per_type_cap` | the scored cohort, and its cap grade |",
        "| `tables/csv/morph_values.csv` | per pair: `morph_v2_similarity`, sides, and state "
        "(value / no_value + reason) | the values only |",
        f"| `tables/csv/summary_by_group.csv` | {manifest['summary_by_group_rows']} rows | "
        "one line per settled group |",
        f"| `tables/csv/outsider_type_rollup.csv` | {manifest['outsider_types']} rows | which "
        "non-clock types the clock groups keep reaching, and how strongly |",
        "",
        "## Outsider types reached by the most clock groups",
        "",
        "| Dataset | Candidate type | Clock groups reaching it | Candidate cells | "
        "Mean vector_v2 | Max |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in hero:
        readme.append(f"| {row['dataset']} | `{row['target_type']}` | "
                      f"{row['groups_reaching_it']} | {row['candidate_cells']} | "
                      f"{row['value_mean']} | {row['value_max']} |")
    readme += [
        "",
        "## MCNS relabeling",
        "",
        "male-CNS settled labels are not queryable names (`HomologFinder` has no custom-group "
        "path), so each group was searched as its exact member bodyIds, and candidate "
        "settlement is joined per `target_bodyId` from `MCNS_validated_245.csv`. One native "
        "type straddles two settled labels (`5thsLNv_LNd6` = `5th-LNv` + `LNd_CRY+_ITP+`), so "
        "`native_type` and `settled_label` are kept as separate columns everywhere and the "
        "many-to-many mapping is never forced. `is_same_type` in the backend export is "
        "native-level and is not a settled-level statement.",
        "",
        "## Provenance",
        "",
        "DROCAT is dirty for this pass, so every number here is working evidence, not a "
        "quotable figure (AGENTS.md §5). `manifests/signatures.json` records the sha, branch, "
        "dirty paths and the backend signatures in force; `records/` holds the run record.",
        "",
    ]
    (paths["root"] / "README.md").write_text("\n".join(readme), encoding="utf-8")
    prior = be.preserve_prior_manifest(record, "report_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    sup.write_json(record / "report_manifest.json", manifest)
    be.write_provenance(record)
    sup.write_checkpoint(paths, run, "report", {"status": "complete",
                                               "config_sha256": cfg["_config_sha256"]})
    print(f"[60]   {manifest['pairs_with_value']:,} values over "
          f"{manifest['distinct_candidate_cells_scored']:,} candidate cells; "
          f"README + {manifest['outsider_types']} outsider-type rows")
    print(f"[60] record: {record}")
    return manifest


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
    ap.add_argument("--visualize-types", type=int, default=6,
                    help="revision 5 step 2: how many candidate types the embedded scene renders")
    ap.add_argument("--morph-per-type", type=int, default=10,
                    help=f"revision 5 step 3: neurons per rendered type to score "
                         f"(backend cap is {TYPE_RENDER_MEMBER_CAP})")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--rebuild-from-exports", action="store_true",
                    help="homologs only: reassemble the tables from the backend's export "
                         "folders instead of searching again")
    ap.add_argument("--skip-existing-exports", action="store_true",
                    help="homologs only: skip a group whose export folder already exists "
                         "(resume an interrupted pass without re-searching it)")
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
        if args.stage == "morphvalues":
            print("[60] --offline: skeleton acquisition is refused per id and those pairs "
                  "come back `no_value`, which is a coverage limit, not a zero")
        print("[60] --offline: local inventory and replay only; no acquisition is attempted")
    if args.stage not in STAGES_IMPLEMENTED:
        raise SystemExit(
            f"stage {args.stage!r} is not implemented. Revision 5 (§16) replaced the cohort "
            f"shape for this pass with `homologs` -> `visualize` -> `morphvalues`; the §9.2 "
            f"cohort stages (background cohort, null ledger, qualification, folds) stay as "
            f"the specification they stopped meeting, and they return if a later analysis "
            f"needs a qualified cohort.")

    args.stamp = args.stamp or f"{args.stage}-{datetime.now(sup.TZ_SHANGHAI):%H%M%S}"
    # The run id is the config plus its dataset scope, NOT the stage: one study run keeps
    # one record folder and one checkpoint set, so a multi-stage pass does not scatter its
    # evidence across a folder per stage.
    run = sup.run_id(cfg, extra=(["restricted"] if args.dataset else []))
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
    elif args.stage == "homologs":
        stage_homologs(cfg, args, paths, run, record)
    elif args.stage == "visualize":
        stage_visualize(cfg, args, paths, run, record)
    elif args.stage == "morphvalues":
        stage_morphvalues(cfg, args, paths, run, record)
    elif args.stage == "report":
        stage_report(cfg, args, paths, run, record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
