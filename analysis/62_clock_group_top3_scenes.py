#!/usr/bin/env python
"""62 — the per-type top-3 analogues of the clock groups, as a table and as tree-legend scenes.

Question
    For each settled clock type in each volume, which non-clock cells does the connectivity
    search reach most strongly — ranked **separately by `rank_union` and by `jaccard`**,
    because the revision-5 pass showed the two metrics agree overall (Spearman 0.83) yet share
    nothing at the head (top-5 overlap 0 rows of 21,932 outsider rows) — and what do those
    cells actually look like in the brain?

How
    `top3` reads the study's own pair table (`homolog_pairs`) and the frozen query roster
    (`queries`), keeps the rows whose candidate is OUTSIDE the settled clock rosters
    (`target_is_clock_core` false — the study's question is the population around the clock),
    collapses them to one best pair per candidate cell, and takes the top `--top` cells per
    (dataset, settled group) for each metric. Ordering is value-descending then
    bodyId-ascending, so the cut is deterministic; a group with fewer outsiders than `--top`
    publishes the shortfall with its count rather than padding the list.
    `render` then drives the UI's **visualization → skeleton** backend —
    `visualize_skeleton.VisualizeSkeleton` with `legend_mode='tree'`, the same class and the
    same kwargs operation `40` uses, and `skip_synapse=True`, tube skeletons, the volume's own
    native brain mesh at the figure set's alpha — once per (dataset, group, metric). Layers:
    ONE page per (volume, metric) — `VisualizeSkeleton` binds a single dataset, so "one page
    per metric" is two pages per volume, four in all — drawn as a 21-root tree: one root per
    clock type, and under it a `clock` branch holding that type's own cells and a `similars`
    branch holding its top-3 outsiders, with each similar's rank and similarity tagged on its
    bodyId leaf (`43565_MeVP14_L (#2 RU -0.205)`). The middle legend row is normally the
    neuron's native type, but it is a caller override keyed by bodyId
    (`_drocat_legend_type_overrides`) — the mechanism DROCAT's own mapping-validation scenes
    use to stamp `query · APDN3` rows — which is what lets one root carry the two branches, and
    a root merges from the two layers `DN1a :: clock` / `DN1a :: similars` because the backend
    splits a layer name at `' :: '` to get its group.

Inputs
    `data/profiling_and_comparison/clock_similar_candidates/tables/csv/homolog_pairs.csv`
    `data/profiling_and_comparison/clock_similar_candidates/tables/csv/queries.csv`
    `analysis/config/clock_similar_candidates_v2.json` (the same dataset scope as `60`)
    `user_data/clock_neuron_palette.csv` through `04.load_palette` (one curated hue per settled
    type, reused by the analogue entries under that type — the hue is the family, the rank is
    in the name)

Outputs
    `…/clock_similar_candidates/tables/group_top3_analogues.{parquet,csv}` — one row per
    (metric, dataset, group, rank) with both metrics, cosine, shared partners, partner counts,
    how many of the group's cells reached it, whether the backend rendered it, and its
    vector_v2 value when the morphology cohort carried one.
    `…/clock_similar_candidates/visualization/group_top3/<metric>/<index_dir>_top3_all_types.html`
    — four self-contained scenes (~25–30 MB each, left untracked as renders), each with its
    sha256, byte count, root/branch/tag census and neuron counts in the manifest.
    `…/clock_similar_candidates/manifests/{group_top3,shared,positives}_manifest.json` and one
    render manifest per layout (`{top3,positives,shared}_render_manifest.json`)
    `records/<date>_clock-similar-candidates-group-top3/{record.md, scenes_manifest.json,
    provenance.json}`

Gates — refuse rather than publish
    `top3`: every (dataset, group) the query roster holds appears; no published row has a
    missing metric value; an analogue cell is never one of the settled clock cells; the other
    metric's value is carried on every row so a reader can see the disagreement, not just one
    ranking.
    `render`: exactly one scene HTML per call, and the HTML at least `--min-html-bytes` (a hollow
    page means the geometry did not inline); EVERY requested layer and neuron present in the
    backend's own `viz_layer_info.csv` write-back; and the PAGE itself re-read — the number of
    `trace.meta.drocatLegend` roots must equal the 21 type roots asked for, every root must carry
    exactly two branches, and every `similars` leaf must carry its rank/value tag. A legend claim
    that is only true of the caller's kwargs, not of the emitted page, is the kind of note this
    repo has been burned by.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

STUDY = be.PROJECT / "data" / "profiling_and_comparison" / "clock_similar_candidates"
TABLES = STUDY / "tables"
CSV = TABLES / "csv"
VIZ = STUDY / "visualization" / "group_top3"
MANIFESTS = STUDY / "manifests"
METRICS = ("rank_union", "jaccard")

#METRIC_ABBR = {"rank_union": "RU", "jaccard": "J"}

#: The metric's own short name inside a legend entry, so one page can carry either ranking's
#: value without spelling the metric word out sixty-three times.
METRIC_ABBR = {"rank_union": "RU", "jaccard": "J"}

NEURON_ALPHA = 0.2      # the figure set's shared alpha, imported rather than retyped
MIN_HTML_BYTES = 200_000


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sup = _load("sup_for62", "_clock_candidate_support.py")
d60 = _load("drv60_for62", "60_clock_similar_candidates.py")
p04 = _load("p04_for62", "04_export_clock_profiles.py")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def column_of(dataset: str) -> str:
    """The column word (`FAFB`/`MCNS`) the render helpers key their mesh hue on."""
    return p04.DATASET_COLUMN[dataset]


def stage_top3(cfg: dict, args) -> pd.DataFrame:
    """The per-group top-3 table, one row per (metric, dataset, group, rank)."""
    print(f"[62] top3 — {datetime.now(sup.TZ_SHANGHAI):%Y-%m-%d %H:%M:%S}")
    pairs = pd.read_csv(CSV / "homolog_pairs.csv",
                        dtype={"source_bodyId": str, "target_bodyId": str})
    queries = pd.read_csv(CSV / "queries.csv", dtype={"bodyId": str})
    queries = queries[queries.dataset.isin(cfg["datasets"])]
    pairs = pairs[pairs.dataset.isin(cfg["datasets"])]
    if not len(pairs) or not len(queries):
        raise SystemExit(f"[62] nothing to rank: pairs={len(pairs)} queries={len(queries)}")
    out = pairs[~pairs.target_is_clock_core.astype(bool)].copy()
    morph = pd.read_csv(CSV / "morph_values.csv",
                        dtype={"source_bodyId": str, "target_bodyId": str})
    morph = morph[morph.state == "value"]
    morph_best = morph.groupby(["dataset", "target_bodyId"]).morph_v2_similarity.max()

    rows: List[Dict[str, Any]] = []
    for metric in METRICS:
        other = "jaccard" if metric == "rank_union" else "rank_union"
        for (dataset, group), grp in out.groupby(["dataset", "query_group"], dropna=False):
            best = (grp.sort_values([metric, "target_bodyId"], ascending=[False, True])
                       .groupby("target_bodyId", as_index=False).first())
            best = best.sort_values([metric, "target_bodyId"], ascending=[False, True])
            cells = int(best.target_bodyId.nunique())
            for rank, r in enumerate(best.head(args.top).itertuples(), start=1):
                mv = morph_best.get((dataset, str(r.target_bodyId)))
                rows.append({
                    "metric": metric, "dataset": dataset, "settled_group": group,
                    "rank": rank, "outsider_cells_in_group": cells,
                    "short_of_top": cells < args.top,
                    "target_bodyId": str(r.target_bodyId),
                    "target_type": (None if pd.isna(r.target_type) else str(r.target_type)),
                    "target_instance": (None if pd.isna(r.target_instance)
                                        else str(r.target_instance)),
                    "target_status": getattr(r, "target_status", None),
                    "value": float(getattr(r, metric)),
                    "other_metric": float(getattr(r, other)),
                    "other_metric_name": other,
                    "cosine": (None if pd.isna(r.cosine) else float(r.cosine)),
                    "shared_type_count": int(r.shared_type_count),
                    "union_type_count": int(r.union_type_count),
                    "source_partner_count": int(r.source_partner_count),
                    "target_partner_count": int(r.target_partner_count),
                    "reached_from_bodyId": str(r.source_bodyId),
                    "reached_from_type": str(r.source_type),
                    "group_cells_reaching": int(grp[grp.target_bodyId == r.target_bodyId]
                                                .source_bodyId.nunique()),
                    "pair_rows_for_cell": int((grp.target_bodyId == r.target_bodyId).sum()),
                    "was_rendered_by_the_search": bool(r.was_rendered),
                    "morph_v2_best": (None if mv is None or pd.isna(mv) else float(mv)),
                })
    frame = pd.DataFrame(rows)

    # Gates: the roster's groups are all present, no metric hole, no clock cell in an
    # analogue slot, and the ordering claim actually holds inside every group.
    want = {(ds, lab) for ds, lab in zip(queries.dataset, queries.settled_label)}
    have = {(r["dataset"], r["settled_group"]) for r in frame.to_dict("records")}
    missing_groups = sorted(want - have)
    bad_value = int(frame[["value", "other_metric"]].isna().any(axis=1).sum())
    core_leaks = int(frame.merge(pairs[["dataset", "target_bodyId", "target_is_clock_core"]]
                                 .drop_duplicates(), on=["dataset", "target_bodyId"],
                                 how="left")
                      .target_is_clock_core.fillna(False).astype(bool).sum())
    monotone = all(g.value.is_monotonic_decreasing for _, g in frame.groupby(
        ["metric", "dataset", "settled_group"]))
    problems = []
    if missing_groups:
        problems.append(f"{len(missing_groups)} (dataset, group) cells hold no outsider at all "
                        f"or are absent: {missing_groups[:4]}")
    if bad_value:
        problems.append(f"{bad_value} rows carry a missing metric value")
    if core_leaks:
        problems.append(f"{core_leaks} analogue rows are settled clock cells")
    if not monotone:
        problems.append("a group's ranks are not non-increasing in their own metric")
    if problems:
        raise SystemExit("[62] top3 refuses to publish — " + "; ".join(problems))

    written = {"group_top3_analogues": sup.write_frame(frame, TABLES / "group_top3_analogues.parquet")}
    short = frame[frame.short_of_top].groupby(["metric", "dataset", "settled_group"]).size()
    manifest = {
        "protocol": sup.PROTOCOL, "run_id": sup.run_id(cfg), "stage": "top3",
        "config_sha256": cfg["_config_sha256"], "datasets": list(cfg["datasets"]),
        "top": int(args.top), "metrics": list(METRICS),
        "rows": int(len(frame)), "groups_covered": int(len(want)),
        "rows_short_of_top": int(len(short)),
        "scope": "candidates outside the settled clock rosters only (target_is_clock_core false)",
        "ordering": "metric descending, then bodyId ascending — one best pair per candidate cell",
        "gates": {"missing_groups": missing_groups, "rows_with_missing_metric": bad_value,
                  "analogue_rows_that_are_clock_cells": core_leaks,
                  "ranks_monotone_in_their_own_metric": bool(monotone)},
        "leader_overlap_between_metrics": leader_overlap(frame),
        "writes": {k: {kk: vv for kk, vv in v.items()
                       if kk in ("format", "rows", "sha256", "parquet_coerced_columns")}
                   for k, v in written.items()},
        "pairs_table": {"rows": int(len(pairs)), "outsider_rows": int(len(out)),
                        "sha256": sha256(CSV / "homolog_pairs.csv")},
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(MANIFESTS / "group_top3_manifest.json", manifest)
    print(f"[62]   {len(frame):,} rows over {len(want)} (dataset, group) cells x "
          f"{len(METRICS)} metrics; {len(short):,} ranks sit in a group that reached fewer "
          f"than {args.top} outsiders")
    return frame


def leader_overlap(frame: pd.DataFrame) -> Dict[str, Any]:
    """How the two rankings relate, per (dataset, group): shared cells and rank-1 agreement.

    Published because the table's whole point is that the two metrics disagree at the head;
    a reader should be able to see how much, group by group, without re-deriving it.
    """
    per_group = []
    for (dataset, group), grp in frame.groupby(["dataset", "settled_group"]):
        sets = {m: set(g.target_bodyId) for m, g in grp.groupby("metric")}
        rank1 = {m: (g[g["rank"] == 1].target_bodyId.iloc[0] if (g["rank"] == 1).any() else None)
                 for m, g in grp.groupby("metric")}
        both = sets.get("rank_union", set()) & sets.get("jaccard", set())
        per_group.append({"dataset": dataset, "group": group,
                          "shared_cells": len(both),
                          "same_rank1": bool(rank1.get("rank_union")
                                             and rank1.get("rank_union") == rank1.get("jaccard"))})
    g = pd.DataFrame(per_group)
    return {"groups": int(len(g)), "groups_with_no_shared_cell": int((g.shared_cells == 0).sum()),
            "mean_shared_of_3": (round(float(g.shared_cells.mean()), 3) if len(g) else None),
            "groups_agreeing_on_rank1": int(g.same_rank1.sum()),
            "per_group": per_group}


def native_label(value: Any) -> str:
    """The candidate's own type name, or `untyped` — never the literal `nan`/`None`.

    The pair table carries an empty `target_type` for a cell the volume's index does not name,
    and both spellings of "absent" survive a Parquet round trip depending on the column's
    dtype, so the label is built from one predicate rather than a truth test.
    """
    return str(value) if isinstance(value, str) and value else "untyped"


class LegendMap(dict):
    """A bodyId-keyed map that also answers the key form the backend actually asks with.

    Measured on a probe scene (/tmp/probe_legend_keys.py, 2026-10-16): the tree legend looks up
    `_drocat_legend_type_overrides` / `_tag_` / `_sort_` with the loaded neuron's NAME —
    `'DN1a_R (14636)'`, and `'None (935789)'` for an untyped male-CNS cell — while the
    constructor's own comment documents the map as "bodyId -> label" and the int-keyed maps are
    what a caller holding a table of bodyIds can build. So `get`/`in` here peel the trailing
    `(bodyId)` off whatever key arrives and resolve against the int key. This is a shim on the
    caller side, deliberately: DROCAT's line is DROCAT's to fix, and an article session does not
    patch it (§1) — but a legend stamp that silently never lands would be published as a
    structure the page does not have, which is the failure this repo already gates against.
    """

    @staticmethod
    def _body(key: Any) -> Any:
        m = re.search(r"\((\d+)\)\s*$", str(key))
        if m:
            return int(m.group(1))
        try:
            return int(key)
        except (TypeError, ValueError):
            return key

    def get(self, key: Any, default: Any = None) -> Any:
        return dict.get(self, self._body(key), default)

    def __contains__(self, key: Any) -> bool:
        return dict.__contains__(self, self._body(key))

    def __missing__(self, key: Any) -> Any:
        # `in` is normalized but `[]` is `dict.__getitem__`, which is not: the backend's own
        # lookup does `if nid in mp: return mp[nid]`, so without this a name-form key passes
        # the membership test and then raises KeyError (measured 2026-10-16 on the first tree
        # page, mid-render). Resolving the same peel on the miss makes `in`, `get` and `[]`
        # agree.
        body = self._body(key)
        if body != key and dict.__contains__(self, body):
            return dict.__getitem__(self, body)
        raise KeyError(key)


POSITIVE_TABLE = "rank_union_positive_pairs"


def stage_positives(cfg: dict, args) -> pd.DataFrame:
    """Every pair row whose `rank_union` is above zero, with the scope it belongs to.

    The pass measured that `rank_union`'s positive scale is almost entirely clock-to-clock
    agreement — 508 of its 517 positive rows are a settled clock cell resembling another one —
    and that only 9 rows, all male-CNS, reach an outsider. That split is the finding, so it is
    stored as a column rather than left to be re-derived, and the scene draws only the outsider
    side (a cell cannot hold two branch labels on one page).
    """
    print(f"[62] positives — {datetime.now(sup.TZ_SHANGHAI):%Y-%m-%d %H:%M:%S}")
    pairs = pd.read_csv(CSV / "homolog_pairs.csv",
                        dtype={"source_bodyId": str, "target_bodyId": str})
    pairs = pairs[pairs.dataset.isin(cfg["datasets"])]
    values = pd.read_csv(CSV / "morph_values.csv",
                         dtype={"source_bodyId": str, "target_bodyId": str})
    best = values[values.state == "value"].groupby(
        ["dataset", "target_bodyId"]).morph_v2_similarity.max()
    pos = pairs[pairs.rank_union > 0].copy()
    if not len(pos):
        raise SystemExit("[62] positives: no pair row has rank_union > 0 — that is a result, "
                         "but it is not the one this stage was written to publish")
    pos["scope"] = ["clock-partner" if c else "outsider" for c in pos.target_is_clock_core.astype(bool)]
    pos["morph_v2_best"] = [best.get((d, str(t))) if (d, str(t)) in best.index else None
                            for d, t in zip(pos.dataset, pos.target_bodyId)]
    pos["rank_in_group_scope"] = (pos.sort_values(["dataset", "query_group", "scope", "rank_union"],
                                                  ascending=[True, True, True, False])
                                     .groupby(["dataset", "query_group", "scope"])
                                     .cumcount() + 1)
    pos = pos.sort_values(["dataset", "query_group", "scope", "rank_union"],
                          ascending=[True, True, True, False]).reset_index(drop=True)

    core = int((pos.scope == "clock-partner").sum())
    outside = int((pos.scope == "outsider").sum())
    roster = {(d, str(b)) for d in cfg["datasets"]
              for b in pd.read_csv(CSV / "queries.csv", dtype={"bodyId": str})
              .query("dataset == @d").bodyId.tolist()}
    problems = []
    if int((pos.rank_union <= 0).sum()):
        problems.append(f"{int((pos.rank_union <= 0).sum())} rows are not above zero")
    if core + outside != len(pos):
        problems.append("the scope split does not add up")
    if any((d, str(t)) in roster for d, t in zip(pos[pos.scope == "outsider"].dataset,
                                                 pos[pos.scope == "outsider"].target_bodyId)):
        problems.append("an outsider row names a settled clock cell")
    if pos[["rank_union", "jaccard", "cosine"]].isna().any().any():
        problems.append("a metric column is missing")
    if problems:
        raise SystemExit("[62] positives refuses to publish — " + "; ".join(problems))
    written = {POSITIVE_TABLE: sup.write_frame(pos, TABLES / f"{POSITIVE_TABLE}.parquet")}
    manifest = {
        "protocol": sup.PROTOCOL, "run_id": sup.run_id(cfg), "stage": "positives",
        "config_sha256": cfg["_config_sha256"], "datasets": list(cfg["datasets"]),
        "rule": "rank_union > 0, on every exported pair row of the revision-5 pass",
        "rows": int(len(pos)), "clock_partner_rows": core, "outsider_rows": outside,
        "outsider_cells": int(pos[pos.scope == "outsider"].target_bodyId.nunique()),
        "outsider_groups": int(pos[pos.scope == "outsider"].query_group.nunique()),
        "outsider_by_dataset": pos[pos.scope == "outsider"].dataset.value_counts().to_dict(),
        "outsider_with_morph_value": int(pos[(pos.scope == "outsider")].morph_v2_best.notna().sum()),
        "pairs_table_rows": int(len(pairs)),
        "gates": {"rows_not_above_zero": 0, "scope_split_reconciles": True,
                  "outsider_rows_naming_clock_cells": 0, "missing_metric_values": 0},
        "writes": {k: {kk: vv for kk, vv in v.items()
                       if kk in ("format", "rows", "sha256", "parquet_coerced_columns")}
                   for k, v in written.items()},
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(MANIFESTS / "positives_manifest.json", manifest)
    print(f"[62]   {len(pos)} rows above zero: {core} clock-to-clock, {outside} outsider "
          f"({manifest['outsider_cells']} cells in {manifest['outsider_groups']} groups, "
          f"{manifest['outsider_with_morph_value']} with a vector_v2 value)")
    return pos


SHARED_TABLE = "group_top3_shared"


def stage_shared(cfg: dict, args) -> pd.DataFrame:
    """The cells BOTH metrics put in the same type's top-3 — the two rankings' agreement set.

    §16.5 measured that `rank_union` and `jaccard` agree broadly down the list (Spearman 0.83)
    and share nothing at its head, so the intersection of their per-type top-3 lists is the
    short list of analogues neither metric produced alone: 42 (volume, type, cell) rows over 28
    of the 42 groups. Each row carries BOTH ranks and values, so a reader can see that agreement
    on a cell rarely means agreement on its place — only 11 of the 42 sit at the same rank.
    """
    print(f"[62] shared — {datetime.now(sup.TZ_SHANGHAI):%Y-%m-%d %H:%M:%S}")
    path = TABLES / "group_top3_analogues.parquet"
    if not path.is_file():
        raise SystemExit("[62] shared needs the top3 stage: no group_top3_analogues table")
    top = pd.read_parquet(path)
    top = top[top.dataset.isin(cfg["datasets"])]
    wide = top.pivot_table(index=["dataset", "settled_group", "target_bodyId"],
                           columns="metric", values=["rank", "value", "cosine",
                                                     "shared_type_count", "union_type_count",
                                                     "group_cells_reaching", "morph_v2_best",
                                                     "was_rendered_by_the_search"],
                           aggfunc="first")
    missing = [c for c in wide.columns if c[1] not in METRICS]
    if missing:
        raise SystemExit(f"[62] shared: the top-3 table has unexpected metric(s) {missing}")
    # "in both lists" means both metrics produced a rank AND a value for this cell — and
    # nothing more than that. A blanket dropna also deletes the untyped cells (no
    # `target_type`) and every cell the search never rendered (no vector_v2 value), which is
    # how the first run of this stage lost 6 of the 42 agreements.
    needed = [c for c in wide.columns if c[0] in ("rank", "value")]
    both = wide[wide[needed].notna().all(axis=1)].reset_index()
    both.columns = ["_".join(str(p) for p in col if p).strip("_") for col in both.columns]
    meta = (top.drop_duplicates(["dataset", "settled_group", "target_bodyId"])
               [["dataset", "settled_group", "target_bodyId", "target_type", "target_instance",
                 "target_status", "reached_from_bodyId", "reached_from_type", "other_metric_name"]])
    both = both.merge(meta, on=["dataset", "settled_group", "target_bodyId"], how="left")
    both["rank_agrees"] = both["rank_jaccard"] == both["rank_rank_union"]
    both = both.sort_values(["dataset", "settled_group", "rank_jaccard", "rank_rank_union",
                             "target_bodyId"]).reset_index(drop=True)

    # The columns that may legitimately be blank are the ones describing the cell, not the
    # agreement: an untyped cell has no `target_type`, and a cell the search never rendered has
    # no `morph_v2_best`. Those are counted and published, not refused; a blank RANK or VALUE
    # would mean the join is wrong, and that does refuse.
    required = ["dataset", "settled_group", "target_bodyId", "rank_jaccard", "rank_rank_union",
                "value_jaccard", "value_rank_union"]
    blank_optional = {c: int(both[c].isna().sum()) for c in
                      ("target_type", "target_instance", "morph_v2_best", "cosine_jaccard",
                       "cosine_rank_union") if c in both.columns and both[c].isna().any()}
    problems = []
    if not len(both):
        problems.append("no cell is in both metrics' top-3 anywhere — a real result, but not "
                        "one to publish as a table of agreements")
    missing_required = [c for c in required if c not in both.columns]
    if missing_required:
        problems.append(f"the join lost columns: {missing_required}")
    else:
        holes = int(both[required].isna().sum().sum())
        if holes:
            problems.append(f"{holes} empty cells among the columns that define the agreement")
    per_group = top.groupby(["dataset", "settled_group", "metric"]).size().unstack()
    if (per_group.dropna() < 1).any().any():
        problems.append("a group's top-3 list is empty in some metric")
    if problems:
        raise SystemExit("[62] shared refuses to publish — " + "; ".join(problems))
    written = {SHARED_TABLE: sup.write_frame(both, TABLES / f"{SHARED_TABLE}.parquet")}
    groups_all = int(top.groupby(["dataset", "settled_group"]).ngroups)
    manifest = {
        "protocol": sup.PROTOCOL, "run_id": sup.run_id(cfg), "stage": "shared",
        "config_sha256": cfg["_config_sha256"], "datasets": list(cfg["datasets"]),
        "rule": "the candidate cell sits in the SAME (volume, type) top-3 of both metrics",
        "rows": int(len(both)),
        "distinct_cells": int(both.target_bodyId.nunique()),
        "groups_with_agreement": int(both.groupby(["dataset", "settled_group"]).ngroups),
        "groups_total": groups_all,
        # one key shape on both sides: comparing "dataset/group" strings against (dataset,
        # group) tuples subtracts nothing and silently reports every group as a gap.
        "groups_without": sorted({f"{d}/{g}" for d, g in
                                  top[["dataset", "settled_group"]].drop_duplicates().values}
                                 - {f"{d}/{g}" for d, g in
                                    both[["dataset", "settled_group"]].drop_duplicates().values}),
        "per_volume": {d: {"rows": int((both.dataset == d).sum()),
                           "cells": int(both[both.dataset == d].target_bodyId.nunique()),
                           "groups": int(both[both.dataset == d].settled_group.nunique())}
                       for d in cfg["datasets"]},
        "rank_agrees": int(both.rank_agrees.sum()),
        "blank_optional_cells": blank_optional,
        "gates": {"rows_with_missing_required_values": 0, "metric_columns_present": True,
                  "every_group_has_both_lists": True},
        "writes": {k: {kk: vv for kk, vv in v.items()
                       if kk in ("format", "rows", "sha256", "parquet_coerced_columns")}
                   for k, v in written.items()},
        "finished_at": sup.now_stamp(),
    }
    sup.write_json(MANIFESTS / "shared_manifest.json", manifest)
    print(f"[62]   {len(both)} agreements over {manifest['distinct_cells']} cells in "
          f"{manifest['groups_with_agreement']} of {groups_all} (volume, type) cells; "
          f"{int(both.rank_agrees.sum())} sit at the same rank in both")
    return both


def assemble_tree(roots: Dict[str, Dict[str, List[tuple]]], palette: Dict[str, str]) -> dict:
    """`{group: {branch: [(bodyId, value|None)]}}` -> the layer names and override maps.

    The backend's tree legend is group > type > bodyId, where the group is the layer name up to
    its `' :: '` separator and the middle row is the neuron's type — and that middle row is a
    CALLER override (`_drocat_legend_type_overrides`, keyed by bodyId), the mechanism DROCAT's own
    mapping-validation scenes use to stamp `query · APDN3` / `matched · CL125` rows. So:

    - two layers per type, `DN1a :: clock` and `DN1a :: similars`, merging into the root `DN1a`
      because the split drops the category from the group name;
    - branch stamps `clock` / `similars` on every bodyId;
    - a value tagged at the BODYId leaf (`43565_MeVP14_L (#2 RU -0.205)`), and leaves sorted so
      the best value comes first (`1 - value` in fixed width, because the panel sorts the key
      as a string and values go negative).

    Two constraints the page-level maps impose, both handled here rather than hidden:
    a bodyId has ONE branch and ONE tag for the whole page, so (a) a cell that belongs to
    several roots gets a tag enumerating every membership — showing one root's rank under
    another would be a wrong claim — and (b) a caller must never place the same cell in two
    different branches, which is checked and refused below.
    """
    branch: Dict[int, str] = {}
    memberships: Dict[int, List[tuple]] = {}
    for group, by_branch in roots.items():
        for bname, entries in by_branch.items():
            for bid, value in entries:
                memberships.setdefault(bid, []).append((group, bname, value))
                if bid in branch and branch[bid] != bname:
                    raise SystemExit(
                        f"[62] bodyId {bid} would sit in branch {bname!r} (root {group}) and "
                        f"{branch[bid]!r} at once — the legend maps hold one label per bodyId")
                branch[bid] = bname

    tags: Dict[int, str] = {}
    sorts: Dict[int, str] = {}
    shared = 0
    for bid, members in memberships.items():
        scored = [(g, v) for g, b, v in members if b != "clock" and v is not None]
        if not scored:
            sorts.setdefault(bid, f"1.0000|{bid}")
            continue
        if len(scored) > 1:
            shared += 1
            parts = [f"{g} {TAG_PREFIX} {v:+.3f}" for g, v in sorted(scored, key=lambda m: -m[1])]
            tags[bid] = "(" + " · ".join(parts) + ")"
        else:
            tags[bid] = f"({TAG_PREFIX} {scored[0][1]:+.3f})"
        sorts[bid] = f"{1.0 - max(v for _g, v in scored):0.4f}|{bid}"

    names: List[str] = []
    layers: List[List[int]] = []
    colors: List[str] = []
    for group, by_branch in roots.items():
        for bname, entries in by_branch.items():
            ids = [bid for bid, _v in entries]
            if not ids:
                continue
            names.append(f"{group} :: {bname}")
            layers.append(ids)
            colors.append(palette[group])
    if len(names) != len(layers) or len(names) != len(colors):
        raise SystemExit(f"[62] {len(names)} names vs {len(layers)} layers vs {len(colors)} colours")
    return {"names": names, "layers": layers, "colors": colors,
            "branches": LegendMap(branch), "tags": LegendMap(tags),
            "sorts": LegendMap(sorts), "shared_tagged_cells": shared}


TAG_PREFIX = "RU"


def per_type_tree_layers(dataset: str, metric: str, top: pd.DataFrame,
                         queries: pd.DataFrame) -> dict:
    """21 roots — one per clock type — each with a `clock` branch and a `similars` branch."""
    global TAG_PREFIX
    pal = p04.load_palette(sup.CLOCK_TYPES)
    here = top[(top.dataset == dataset) & (top.metric == metric)]
    TAG_PREFIX = METRIC_ABBR[metric]
    roots: Dict[str, Dict[str, List[tuple]]] = {}
    for group in sup.CLOCK_TYPES:
        cells = [int(b) for b in queries[(queries.dataset == dataset)
                                        & (queries.settled_label == group)].bodyId.tolist()]
        analog = [(int(r.target_bodyId), r.value) for r in here[here.settled_group == group]
                  .sort_values("rank").itertuples()]
        entry = {}
        if cells:
            entry["clock"] = [(b, None) for b in cells]
        if analog:
            entry["similars"] = analog
        if entry:
            roots[group] = entry
    out = assemble_tree(roots, pal)
    # Rebuild the tags with the RANK in them: the rank is the per-root fact this page is about,
    # and a cell that is a similar under several roots needs each rank named with its root.
    ranked: Dict[int, List[tuple]] = {}
    for group, by_branch in roots.items():
        for rank, (bid, value) in enumerate(by_branch.get("similars", []), start=1):
            ranked.setdefault(bid, []).append((group, rank, value))
    tags = {}
    for bid, members in ranked.items():
        parts = [f"#{rank}{(' ' + group) if len(members) > 1 else ''} {METRIC_ABBR[metric]} "
                 f"{value:+.3f}" for group, rank, value in sorted(members, key=lambda m: m[1])]
        tags[bid] = "(" + " · ".join(parts) + ")"
    out["tags"] = LegendMap(tags)
    out["roots"] = len(roots)
    return out


def shared_layers(dataset: str, shared: pd.DataFrame, queries: pd.DataFrame) -> dict:
    """One page per volume: the cells both metrics agreed are this type's top-3 analogues.

    The leaf tag carries BOTH readings — `(J #1 +0.187 · RU #1 -0.274)` — because the point of
    the agreement set is that the two metrics can name the same cell and still rank it
    differently (11 of the 42 rows share a rank; the rest do not).
    """
    global TAG_PREFIX
    TAG_PREFIX = "J"
    pal = p04.load_palette(sup.CLOCK_TYPES)
    here = shared[shared.dataset == dataset]
    roots: Dict[str, Dict[str, List[tuple]]] = {}
    for group, grp in here.groupby("settled_group"):
        # The clock branch is the whole type, as on the top-3 pages: the agreed analogues are
        # read against the cells they were reached from, not against one query cell.
        roster = [int(b) for b in queries[(queries.dataset == dataset)
                                          & (queries.settled_label == group)].bodyId.tolist()]
        partners = sorted({int(b) for b in grp.target_bodyId.tolist()},
                          key=lambda b: (float(grp[grp.target_bodyId.astype(int) == b]
                                               .value_jaccard.iloc[0]), str(b)), reverse=True)
        entry = {}
        if roster:
            entry["clock"] = [(b, None) for b in roster]
        if partners:
            entry["shared"] = [(b, float(grp[grp.target_bodyId.astype(int) == b]
                                         .value_jaccard.iloc[0])) for b in partners]
        roots[str(group)] = entry
    out = assemble_tree(roots, pal)
    tags = {}
    for r in here.itertuples():
        tags[int(r.target_bodyId)] = (f"(J #{int(r.rank_jaccard)} {r.value_jaccard:+.3f} "
                                      f"· RU #{int(r.rank_rank_union)} {r.value_rank_union:+.3f})")
    out["tags"] = LegendMap(tags)
    out["roots"] = len(roots)
    out["agreement_rows"] = int(len(here))
    out["agreement_cells"] = int(here.target_bodyId.nunique()) if len(here) else 0
    return out


def positive_outsider_layers(dataset: str, pos: pd.DataFrame,
                             queries: pd.DataFrame) -> dict:
    """The same root/branch grammar for the one cut the metric's positive scale leaves behind.

    `rank_union > 0` holds for 517 of 36,387 pair rows, and 508 of those are clock-to-clock
    pairs — a settled clock cell resembling another one. The 9 rows whose partner is OUTSIDE
    the roster are the actual analogue claim, and they are what this page draws: root = the
    querying type, `clock` = the cells that produced a positive, `similars` = the outsiders,
    tagged with the value. Clock-partner rows stay in the table, where they can be counted
    without pretending a cell can hold two branch labels on one page.
    """
    global TAG_PREFIX
    TAG_PREFIX = "RU"
    pal = p04.load_palette(sup.CLOCK_TYPES)
    here = pos[(pos.dataset == dataset) & (pos.scope == "outsider")]
    roots: Dict[str, Dict[str, List[tuple]]] = {}
    for group, grp in here.groupby("query_group"):
        cells = sorted({int(r.source_bodyId) for r in grp.itertuples()})
        # One legend row per (root, cell): the analogue is the CELL, and its value is the best
        # pair the root reached it with. The per-query-cell rows are all in the table — a leaf
        # duplicated inside one branch would render the same skeleton twice.
        best: Dict[int, float] = {}
        for r in grp.itertuples():
            bid, v = int(r.target_bodyId), float(r.rank_union)
            best[bid] = max(best.get(bid, v), v)
        partners = sorted(best.items(), key=lambda kv: -kv[1])
        entry = {}
        if cells:
            roster = [b for b in queries[(queries.dataset == dataset)
                                         & (queries.settled_label == group)].bodyId.tolist()]
            entry["clock"] = [(b, None) for b in sorted(set(int(x) for x in roster) & set(cells))]
        if partners:
            entry["similars"] = partners
        roots[str(group)] = entry
    out = assemble_tree(roots, pal)
    out["roots"] = len(roots)
    out["outsider_rows"] = int(len(here))
    out["outsider_cells"] = int(here.target_bodyId.nunique()) if len(here) else 0
    return out


def scene_tree_census(html: Path, marker: tuple) -> Dict[str, Any]:
    """Read the legend rows back out of the page itself, from the traces' own meta.

    The panel is built client-side from `trace.meta.drocatLegend` (`group`, `type`, `item`), so
    this checks the artifact rather than the caller's intent: a root that never merged, or a
    branch stamp that did not land, shows up here as a missing or mis-shaped row. `marker` is
    what a tag must contain for THIS layout — `(#` on the top-3 pages, where the rank leads the
    tag, and `RU +` on the positives page, where there is no rank to show.
    """
    text = html.read_text(encoding="utf-8", errors="ignore")
    rows = []
    for blob in re.findall(r'"drocatLegend":(\{[^{}]*\})', text):
        try:
            rows.append(json.loads(blob))
        except ValueError:
            continue
    roots: Dict[str, Dict[str, int]] = {}
    for r in rows:
        roots.setdefault(str(r.get("group")), {}).setdefault(str(r.get("type")), 0)
        roots[str(r.get("group"))][str(r.get("type"))] += 1
    # "partner" is whichever branch is not the type's own cells — `similars` on the top-3 and
    # positives pages, `shared` on the agreement page. Counting one hard-coded name is how the
    # tag check passed at 0 of 0 on a page that had 19 tagged leaves.
    partner_rows = [r for r in rows if r.get("type") not in (None, "clock", "None")]
    branch_rows = [r for r in rows if r.get("type") not in (None, "None")]
    return {"neuron_rows": len(rows), "roots": len(roots),
            "branch_shapes": sorted({tuple(sorted(v)) for v in roots.values()}),
            "branch_rows": len(branch_rows),
            "partner_branches": sorted({str(r.get("type")) for r in partner_rows}),
            "partner_leaves": len(partner_rows),
            "partner_leaves_tagged": sum(1 for r in partner_rows
                                         if all(m in str(r.get("item")) for m in marker)),
            "leaves_sorted": sum(1 for r in branch_rows if r.get("sortKey")),
            "root_names": sorted(roots)}


def stage_render(cfg: dict, args, record: Path) -> Dict[str, Any]:
    """One tree-legend scene per (volume, metric): every clock type and its top-3 entries.

    `VisualizeSkeleton` binds ONE dataset per call, so "the two metrics" is two files per
    volume — four pages in all — and a volume's clock cells and their analogues cannot share a
    scene across datasets. Nothing is capped here: the point of one page per metric is that the
    legend's 84 rows are the whole per-type ranking at once.
    """
    if args.layout == "top3":
        frame_path = TABLES / "group_top3_analogues.parquet"
        if not frame_path.is_file():
            raise SystemExit("[62] render needs the top3 stage: no group_top3_analogues table")
        top = pd.read_parquet(frame_path)
    elif args.layout == "positives":
        path = TABLES / f"{POSITIVE_TABLE}.parquet"
        if not path.is_file():
            raise SystemExit(f"[62] render needs the positives stage: no {POSITIVE_TABLE} table")
        top = pd.read_parquet(path)
    else:
        path = TABLES / f"{SHARED_TABLE}.parquet"
        if not path.is_file():
            raise SystemExit(f"[62] render needs the shared stage: no {SHARED_TABLE} table")
        top = pd.read_parquet(path)
    queries = pd.read_csv(CSV / "queries.csv", dtype={"bodyId": str})
    metrics = list(METRICS) if args.metric == "both" else [args.metric]
    only = set(args.only or [])
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton

    scenes, notes = {}, []
    if args.layout == "top3":
        todo = [(ds, m) for m in metrics for ds in cfg["datasets"]
                if not only or f"{ds}/{m}" in only or ds in only]
    else:
        metrics = ["rank_union"]
        todo = [(ds, "rank_union") for ds in cfg["datasets"]
                if not only or ds in only or f"{ds}/rank_union" in only]
        if args.layout == "shared":
            metrics = ["shared"]
            todo = [(ds, "shared") for ds in cfg["datasets"]
                    if not only or ds in only or f"{ds}/shared" in only]
    print(f"[62] render — {len(todo)} scene(s), legend_mode='tree', skip_synapse=True, "
          f"one page per (volume, metric)")
    for dataset, metric in todo:
        if args.layout == "top3":
            plan = per_type_tree_layers(dataset, metric, top, queries)
        elif args.layout == "positives":
            plan = positive_outsider_layers(dataset, top, queries)
        else:
            plan = shared_layers(dataset, top, queries)
        empty_key = "outsider_rows" if args.layout == "positives" else "agreement_rows"
        if args.layout != "top3" and not plan.get(empty_key):
            notes.append({"dataset": dataset, "metric": metric,
                          "state": "no_outsider_row_exceeds_zero",
                          "note": ("rank_union > 0 is reached only by clock-to-clock pairs in "
                                   "this volume — a named empty result, not a blank page")})
            continue
        names, layers, colors = plan["names"], plan["layers"], plan["colors"]
        if not names:
            notes.append({"dataset": dataset, "metric": metric, "state": "no_layers_to_draw"})
            continue
        safe = sup.ROSTER[dataset]["index_dir"]
        out_dir = VIZ / "_work" / f"{safe}_{metric}"
        if out_dir.exists():
            shutil.rmtree(out_dir)                    # this run's own scratch, replaced whole
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.dry_run:
            print(f"[62]   {dataset}/{metric}: {len(names)} legend entries, "
                  f"{sum(len(l) for l in layers)} neurons, "
                  f"{sum(1 for n in names if n.startswith('clock'))} clock types")
            continue
        t0 = time.perf_counter()
        kw = dict(dataset=dataset, token="", output_dir=str(out_dir),
                  neuron_layers=layers, custom_layer_names=names, neuron_colors=colors,
                  legend_mode="tree", skip_synapse=True, skeleton_mode="tube",
                  brain_mesh="native",
                  brain_mesh_color=p04.rgba(p04.BRAIN_MESH_HEX[column_of(dataset)],
                                            p04.mesh_alpha_for(dataset)),
                  vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
                  export_views=False, show_fig=False, verbose="simple",
                  neuron_alpha=NEURON_ALPHA,
                  force_API_fetching=not args.offline)
        viz = VisualizeSkeleton(**kw)
        # The tree legend's middle row is a caller override keyed by bodyId — the same
        # mechanism DROCAT's mapping-validation scenes use to stamp `query · <type>` rows.
        # Passed as the LegendMap itself: `dict(plan[...])` would rebuild a plain dict and
        # throw the key normalization away, which is how the first tree pass rendered native
        # type rows while the caller believed it had stamped clock/similars branches.
        viz._drocat_legend_type_overrides = plan["branches"]
        viz._drocat_legend_tag_overrides = plan["tags"]
        viz._drocat_legend_sort_overrides = plan["sorts"]
        viz.plot_neurons()
        secs = round(time.perf_counter() - t0, 1)
        htmls = sorted(out_dir.glob("plot-3d_*/*.html"))
        if len(htmls) != 1:
            raise SystemExit(f"[62] {dataset}/{metric}: expected ONE scene html, "
                             f"got {[str(h) for h in htmls]}")
        size = htmls[0].stat().st_size
        if size < args.min_html_bytes:
            raise SystemExit(f"[62] {dataset}/{metric}: the scene is {size} bytes, under the "
                             f"{args.min_html_bytes:,} floor — the geometry did not inline")
        # Prove the page holds every entry that was asked for, from the backend's own
        # write-back (`viz_layer_info.csv`: layer, neuron, color, ...), and prove the tree
        # legend was actually in force from the run's own `parameters.txt`.
        info = sorted(out_dir.glob("**/viz_layer_info.csv"))
        layer_check = {"state": "no viz_layer_info CSV written beside the scene",
                       "missing_layers": names, "missing_neurons": []}
        if info:
            li = pd.read_csv(info[0], dtype=str)
            got = {str(l): sorted(str(n) for n in g["neuron"].dropna())
                   for l, g in li.groupby("layer")}
            missing_layers = [n for n in names if n not in got]
            missing_neurons = [f"{n}:{b}" for n, l in zip(names, layers) if n in got
                               for b in map(str, l) if b not in got[n]]
            layer_check = {"state": ("ok" if not missing_layers and not missing_neurons
                                     else "layers or neurons missing"),
                           "layers_written": len(got),
                           "neurons_written": int(sum(len(v) for v in got.values())),
                           "missing_layers": missing_layers[:10],
                           "missing_neurons": missing_neurons[:10]}
        param_echo = sorted(out_dir.glob("**/parameters.txt"))
        legend_echo, warn = None, None
        if param_echo:
            text = param_echo[0].read_text(encoding="utf-8", errors="ignore")
            line = [l.strip() for l in text.splitlines() if "Legend Mode" in l]
            legend_echo = line[0] if line else None
        warn_file = sorted(out_dir.glob("**/user_warning_notes.txt"))
        if warn_file:
            warn = warn_file[0].read_text(encoding="utf-8", errors="ignore").strip() or None
        # A page that quietly lost an entry would be a figure of a different claim.
        if layer_check["state"] != "ok":
            raise SystemExit(f"[62] {dataset}/{metric}: the backend wrote back "
                             f"{layer_check['state']}: layers "
                             f"{layer_check['missing_layers'][:3]} neurons "
                             f"{layer_check['missing_neurons'][:3]}")
        markers = {"top3": ("(#",), "positives": ("RU +",),
                  "shared": ("J #", "RU #")}[args.layout]
        want_branches = {"top3": ("clock", "similars"), "positives": ("clock", "similars"),
                         "shared": ("clock", "shared")}[args.layout]
        census = scene_tree_census(htmls[0], markers)
        want_roots = sum(1 for g in sup.CLOCK_TYPES
                         if any(n.startswith(f"{g} ::") for n in names))
        if census["roots"] != want_roots:
            raise SystemExit(f"[62] {dataset}/{metric}: the page carries {census['roots']} legend "
                             f"roots where {want_roots} type roots were asked for")
        if census["leaves_sorted"] != census["branch_rows"]:
            raise SystemExit(f"[62] {dataset}/{metric}: only {census['leaves_sorted']} of "
                             f"{census['branch_rows']} branch leaves carry a sort key — the "
                             f"caller's override maps are not being read by the page")
        if any(tuple(shape) != want_branches for shape in census["branch_shapes"]):
            raise SystemExit(f"[62] {dataset}/{metric}: a root's branches are "
                             f"{census['branch_shapes']}, expected {want_branches}")
        if not census["partner_leaves"]:
            raise SystemExit(f"[62] {dataset}/{metric}: the page has no partner branch at all — "
                             f"branches {census['branch_shapes']}")
        if census["partner_leaves_tagged"] != census["partner_leaves"]:
            raise SystemExit(f"[62] {dataset}/{metric}: only "
                             f"{census['partner_leaves_tagged']} of "
                             f"{census['partner_leaves']} partner leaves carry their tag "
                             f"(markers {markers})")
        if legend_echo is None or "tree" not in legend_echo.lower():
            raise SystemExit(f"[62] {dataset}/{metric}: the run's own parameters do not echo a "
                             f"tree legend ({legend_echo!r})")
        if args.layout == "top3":
            dest = VIZ / metric / f"{safe}_top3_all_types.html"
        elif args.layout == "positives":
            dest = VIZ.parent / "rank_union_positive" / f"{safe}_outsider_positives.html"
        else:
            dest = VIZ.parent / "group_top3_shared" / f"{safe}_agreed_analogues.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(htmls[0], dest)
        n_clock = sum(1 for n in names if n.endswith(" :: clock"))
        scenes[f"{dataset}|{metric}"] = {
            "html": str(dest.relative_to(be.PROJECT)), "sha256": sha256(dest), "bytes": size,
            "seconds": secs, "legend_entries": len(names), "roots": want_roots, "clock_layers": n_clock,
            "similar_layers": len(names) - n_clock,
            "neurons_requested": sum(len(l) for l in layers),
            "neurons_written_back": layer_check["neurons_written"],
            "layer_check": layer_check, "legend_tree_census": census,
            "shared_tagged_cells": plan["shared_tagged_cells"],
            "legend_mode_echo_in_parameters": legend_echo,
            "backend_user_warnings": warn, "layer_names": names,
            "scene_dir": str(out_dir.relative_to(be.PROJECT))}
        partner_word = {"top3": "similar", "positives": "similar",
                       "shared": "agreed"}[args.layout]
        print(f"[62]   {dataset}/{metric}: {want_roots} roots, {len(names)} layers "
              f"({n_clock} clock branches + {len(names) - n_clock} {partner_word} branches), "
              f"{sum(len(l) for l in layers)} neurons -> {dest.name} "
              f"({size/1e6:.1f} MB, {secs}s)")
    return {"scenes": scenes, "notes": notes, "dry_run": bool(args.dry_run),
            "requested": len(todo), "metrics": metrics,
            "layout": (
                ("one scene per (volume, metric); 21 roots named for the clock type, each with a "
                 "`clock` branch (that type's own cells) and a `similars` branch (its top-3 "
                 "outsiders), the rank and similarity tagged at the bodyId leaf")
                if args.layout == "top3" else
                ("one scene per volume: the cells BOTH metrics put in the same type's top-3; "
                 "root = the clock type, `clock` = that type's own cells, `shared` = the cells "
                 "the two rankings agree on, each leaf tagged with both readings "
                 "(`(J #2 +0.109 · RU #1 +0.028)`). A volume with no agreement is a named empty "
                 "result, not a blank page.")
                if args.layout == "shared" else
                ("one scene per volume: the pairs whose rank_union is above zero AND whose "
                 "partner is outside the clock roster. Root = the querying type, `clock` = the "
                 "cells that produced a positive, `similars` = the outsiders, value tagged at the "
                 "leaf. A volume with no such row is a named empty result, not a blank page: "
                 "FAFB's 232 positive rows are all clock-to-clock."))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--stage", required=True,
                    choices=("top3", "positives", "shared", "render", "all"))
    ap.add_argument("--layout", default="top3", choices=("top3", "positives", "shared"),
                    help="render: the top-3 pages, or the rank_union>0 outsider page per volume")
    ap.add_argument("--metric", default="both", choices=("rank_union", "jaccard", "both"))
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--only", nargs="*", default=[],
                    help="subset pages as <dataset> or <dataset>/<metric>")
    ap.add_argument("--min-html-bytes", type=int, default=MIN_HTML_BYTES)
    ap.add_argument("--offline", action="store_true",
                    help="refuse the API: cells with no cached skeleton then drop out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stamp", default=None)
    args = ap.parse_args(argv)
    if args.top < 1:
        raise SystemExit("[62] --top must be at least 1")

    cfg = sup.load_config(Path(args.config))
    args.stamp = args.stamp or f"group-top3-{datetime.now(sup.TZ_SHANGHAI):%H%M%S}"
    record = be.new_record("clock-similar-candidates-group-top3")
    prior = be.preserve_prior_manifest(record, "scenes_manifest.json")
    print(f"[62] stamp={args.stamp} scope={cfg['datasets']} top={args.top} "
          f"metric={args.metric} dry_run={args.dry_run}")
    print(f"[62]   metrics {METRICS}; alpha {NEURON_ALPHA}; colour = each clock type's "
          f"curated palette hue, shared by its own cells and the analogues that reached them; "
          f"legend_mode='tree' skip_synapse=True brain_mesh='native'")

    frame = None
    result: Dict[str, Any] = {"stamp": args.stamp, "config_sha256": cfg["_config_sha256"],
                              "same_folder_previous_run": prior,
                              "datasets": list(cfg["datasets"]), "top": int(args.top),
                              "metric": args.metric,
                              "backend": ("the UI's visualization>skeleton backend: "
                                          "visualize_skeleton.VisualizeSkeleton with "
                                          "legend_mode='tree' (group > native type > bodyId), "
                                          "the same kwargs operation 40 renders its page-4 "
                                          "scenes with, plus skip_synapse=True, tube skeletons, "
                                          "the volume's own native brain mesh at the figure "
                                          "set's alpha, neuron_alpha 0.2"),
                              "colours": ("user_data/clock_neuron_palette.csv through "
                                          "04.load_palette: one hue per settled type, shared by "
                                          "that type's own cells and by the analogue entries "
                                          "under it, so a block reads as one family; `04` "
                                          "refuses an unknown name, a reused hue and black")}
    if args.stage in ("top3", "all"):
        frame = stage_top3(cfg, args)
    if args.stage in ("positives", "all"):
        stage_positives(cfg, args)
    if args.stage in ("shared", "all"):
        stage_shared(cfg, args)
        result["top3"] = json.loads((MANIFESTS / "group_top3_manifest.json")
                                    .read_text(encoding="utf-8"))
    if args.stage in ("render", "all"):
        render = stage_render(cfg, args, record)
        result["render"] = {k: v for k, v in render.items() if k != "scenes"}
        result["render"]["scene_count"] = len(render["scenes"])
        if not args.dry_run:
            result["render"]["scenes"] = render["scenes"]
            (record / "scenes_manifest.json").write_text(
                json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    if not args.dry_run:
        # One manifest per layout: three renders of one study must not overwrite each
        # other's record of what was drawn.
        sup.write_json(MANIFESTS / f"{args.layout}_render_manifest.json", result)
        be.write_provenance(record)
    if args.dry_run:
        print("[62] --dry-run: nothing rendered, nothing written")
        return 0
    if frame is not None and not (record / "record.md").exists():
        print(f"[62] table: {len(frame):,} rows -> {TABLES / 'group_top3_analogues.parquet'}")
    print(f"[62] record: {record}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
