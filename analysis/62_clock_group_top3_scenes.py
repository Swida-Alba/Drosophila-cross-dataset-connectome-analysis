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
    `…/clock_similar_candidates/manifests/{group_top3_manifest,group_top3_render_manifest}.json`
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


def per_type_tree_layers(dataset: str, metric: str, top: pd.DataFrame,
                         queries: pd.DataFrame) -> dict:
    """21 roots — one per clock type — each with a `clock` branch and a `similars` branch.

    The backend's tree legend is group > type > bodyId, where the group is the layer name up to
    its `' :: '` separator and the middle row is the neuron's type — and that middle row is a
    CALLER override (`_drocat_legend_type_overrides`, keyed by bodyId), the same mechanism
    DROCAT's own mapping-validation scenes use to stamp `query · APDN3` / `matched · CL125`
    rows. So here:

    - two layers per type, `DN1a :: clock` and `DN1a :: similars`, that merge into the root
      `DN1a` because the split drops the category from the group name;
    - branch stamps `clock` / `similars` on every bodyId;
    - the rank and the similarity value tagged at the BODYId leaf, so a leaf reads
      `43565_MeVP14_L (#2 RU -0.205)`.

    One wrinkle the maps force into the open: they are keyed by bodyId for the whole page, so a
    cell that is a similar under two roots can carry only one tag. When that happens the tag
    names every root it belongs to — `(#1 DN1a RU -0.205 · #3 LPN RU -0.188)` — because a leaf
    showing only the other root's rank would be a wrong claim, and the sort key takes the best
    rank so the cell sits high under both.
    """
    pal = p04.load_palette(sup.CLOCK_TYPES)
    here = top[(top.dataset == dataset) & (top.metric == metric)]
    memberships: Dict[int, list] = {}
    for r in here.itertuples():
        memberships.setdefault(int(r.target_bodyId), []).append(r)

    branch: Dict[int, str] = {}
    tags: Dict[int, str] = {}
    sorts: Dict[int, str] = {}
    shared = 0
    for r in here.itertuples():
        bid = int(r.target_bodyId)
        members = memberships[bid]
        if len(members) > 1:
            parts = [f"#{int(m.rank)} {m.settled_group} {METRIC_ABBR[metric]} {m.value:+.3f}"
                     for m in sorted(members, key=lambda m: int(m.rank))]
            tags[bid] = "(" + " · ".join(parts) + ")"
            best = min(int(m.rank) for m in members)
            shared += 1
        else:
            tags[bid] = f"(#{int(r.rank)} {METRIC_ABBR[metric]} {r.value:+.3f})"
            best = int(r.rank)
        branch[bid] = "similars"
        sorts[bid] = f"{best:02d}|{r.value:+.4f}|{bid}"
    names: List[str] = []
    layers: List[List[int]] = []
    colors: List[str] = []
    for group in sup.CLOCK_TYPES:
        cells = [int(b) for b in queries[(queries.dataset == dataset)
                                         & (queries.settled_label == group)].bodyId.tolist()]
        analog = [int(b) for b in here[here.settled_group == group]
                  .sort_values("rank").target_bodyId.tolist()]
        hue = pal[group]
        if cells:
            names.append(f"{group} :: clock")
            layers.append(cells)
            colors.append(hue)
            for b in cells:
                branch.setdefault(b, "clock")
                sorts.setdefault(b, f"00|+0.0000|{b}")
        if analog:
            names.append(f"{group} :: similars")
            layers.append(analog)
            colors.append(hue)
    if len(names) != len(layers) or len(names) != len(colors):
        raise SystemExit(f"[62] {dataset}/{metric}: {len(names)} names vs {len(layers)} "
                         f"layers vs {len(colors)} colours")
    return {"names": names, "layers": layers, "colors": colors,
            "branches": LegendMap(branch), "tags": LegendMap(tags),
            "sorts": LegendMap(sorts), "shared_similar_cells": shared}


def scene_tree_census(html: Path) -> Dict[str, Any]:
    """Read the legend rows back out of the page itself, from the traces' own meta.

    The panel is built client-side from `trace.meta.drocatLegend` (`group`, `type`, `item`), so
    this checks the artifact rather than the caller's intent: a root that never merged, or a
    branch stamp that did not land, shows up here as a missing or mis-shaped row.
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
    similar_rows = [r for r in rows if r.get("type") == "similars"]
    return {"neuron_rows": len(rows), "roots": len(roots),
            "branch_shapes": sorted({tuple(sorted(v)) for v in roots.values()}),
            "branch_rows": sum(1 for r in rows
                               if r.get("type") in ("clock", "similars")),
            "similar_leaves": len(similar_rows),
            "similar_leaves_tagged": sum(1 for r in similar_rows
                                         if "(#" in str(r.get("item"))),
            "leaves_sorted": sum(1 for r in rows
                                 if r.get("type") in ("clock", "similars") and r.get("sortKey")),
            "root_names": sorted(roots)}


def stage_render(cfg: dict, args, record: Path) -> Dict[str, Any]:
    """One tree-legend scene per (volume, metric): every clock type and its top-3 entries.

    `VisualizeSkeleton` binds ONE dataset per call, so "the two metrics" is two files per
    volume — four pages in all — and a volume's clock cells and their analogues cannot share a
    scene across datasets. Nothing is capped here: the point of one page per metric is that the
    legend's 84 rows are the whole per-type ranking at once.
    """
    frame_path = TABLES / "group_top3_analogues.parquet"
    if not frame_path.is_file():
        raise SystemExit("[62] render needs the top3 stage: no group_top3_analogues table")
    top = pd.read_parquet(frame_path)
    queries = pd.read_csv(CSV / "queries.csv", dtype={"bodyId": str})
    metrics = list(METRICS) if args.metric == "both" else [args.metric]
    only = set(args.only or [])
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton

    scenes, notes = {}, []
    todo = [(ds, m) for m in metrics for ds in cfg["datasets"]
            if not only or f"{ds}/{m}" in only or ds in only]
    print(f"[62] render — {len(todo)} scene(s), legend_mode='tree', skip_synapse=True, "
          f"one page per (volume, metric)")
    for dataset, metric in todo:
        plan = per_type_tree_layers(dataset, metric, top, queries)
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
        census = scene_tree_census(htmls[0])
        want_roots = sum(1 for g in sup.CLOCK_TYPES
                         if any(n.startswith(f"{g} ::") for n in names))
        if census["roots"] != want_roots:
            raise SystemExit(f"[62] {dataset}/{metric}: the page carries {census['roots']} legend "
                             f"roots where {want_roots} type roots were asked for")
        if census["leaves_sorted"] != census["branch_rows"]:
            raise SystemExit(f"[62] {dataset}/{metric}: only {census['leaves_sorted']} of "
                             f"{census['branch_rows']} branch leaves carry a sort key — the "
                             f"caller's override maps are not being read by the page")
        if any(len(shape) != 2 for shape in census["branch_shapes"]):
            raise SystemExit(f"[62] {dataset}/{metric}: a root lacks the clock/similars branch "
                             f"pair — legend shapes {census['branch_shapes']}")
        if census["similar_leaves_tagged"] != census["similar_leaves"]:
            raise SystemExit(f"[62] {dataset}/{metric}: only "
                             f"{census['similar_leaves_tagged']} of "
                             f"{census['similar_leaves']} similar leaves carry their rank/value "
                             f"tag")
        if legend_echo is None or "tree" not in legend_echo.lower():
            raise SystemExit(f"[62] {dataset}/{metric}: the run's own parameters do not echo a "
                             f"tree legend ({legend_echo!r})")
        dest = VIZ / metric / f"{safe}_top3_all_types.html"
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
            "shared_similar_cells": plan["shared_similar_cells"],
            "legend_mode_echo_in_parameters": legend_echo,
            "backend_user_warnings": warn, "layer_names": names,
            "scene_dir": str(out_dir.relative_to(be.PROJECT))}
        print(f"[62]   {dataset}/{metric}: {want_roots} roots, {len(names)} layers "
              f"({n_clock} clock branches + {len(names) - n_clock} similar branches), "
              f"{sum(len(l) for l in layers)} neurons -> {dest.name} "
              f"({size/1e6:.1f} MB, {secs}s)")
    return {"scenes": scenes, "notes": notes, "dry_run": bool(args.dry_run),
            "requested": len(todo), "metrics": metrics,
            "layout": ("one scene per (volume, metric); 21 roots named for the clock type, "
                       "each with a `clock` branch (that type's own cells) and a `similars` "
                       "branch (its top-3 outsiders), the rank and similarity tagged at the "
                       "bodyId leaf")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--stage", required=True, choices=("top3", "render", "all"))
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
        sup.write_json(MANIFESTS / "group_top3_render_manifest.json", result)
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
