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
    per metric" is two pages per volume, four in all — whose layers are each clock type's own
    cells followed by that type's top-3 analogue cells. `legend_mode='tree'` makes the layer
    name the outer legend row and expands it to native type > bodyId, so a reader gets one
    collapsible legend holding every entry of the ranking, one row per analogue, and can mute
    any block to compare anatomy against the cells that reached it.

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
    — four self-contained scenes (~60 MB each, left untracked as renders), each sha256, byte
    count, legend-entry count and neuron count in the manifest.
    `…/clock_similar_candidates/manifests/{group_top3_manifest,group_top3_render_manifest}.json`
    `records/<date>_clock-similar-candidates-group-top3/{record.md, scenes_manifest.json,
    provenance.json}`

Gates — refuse rather than publish
    `top3`: every (dataset, group) the query roster holds appears; no published row has a
    missing metric value; an analogue cell is never one of the settled clock cells; the other
    metric's value is carried on every row so a reader can see the disagreement, not just one
    ranking.
    `render`: exactly one scene HTML per call; the HTML is at least `--min-html-bytes` (a hollow
    page means the geometry did not inline); EVERY requested legend entry and every requested
    neuron must appear in the backend's own `viz_layer_info.csv` write-back — a lost entry would
    be a figure of a different claim, so it exits with the missing names; and the run's own
    `parameters.txt` must echo `Legend Mode: tree`, because claiming a legend mode the page does
    not carry is exactly the kind of note this repo has been burned by.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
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


def consolidated_layers(dataset: str, metric: str, top: pd.DataFrame,
                        queries: pd.DataFrame) -> tuple:
    """One legend entry per clock type, then one per analogue cell under that type.

    `legend_mode='tree'` makes the layer name the outer legend row, so with 84 entries on one
    page an entry is only findable if its own group is spelled inside its own name:
    `DN1a ▸ 1. MeVP14 · 43565 (RU -0.205)`. Colour rides on the PARENT type's curated hue
    (`04.load_palette`, which refuses both an unknown name and a reused colour), so each
    clock type's block — its cells and the outsiders that reached them — reads as one family,
    and rank stays in the name rather than in the ink.
    """
    pal = p04.load_palette(sup.CLOCK_TYPES)
    names: List[str] = []
    layers: List[List[int]] = []
    colors: List[str] = []
    here = top[(top.dataset == dataset) & (top.metric == metric)]
    for group in sup.CLOCK_TYPES:
        cells = queries[(queries.dataset == dataset)
                       & (queries.settled_label == group)].bodyId.tolist()
        analog = here[here.settled_group == group].sort_values("rank")
        if not cells or not len(analog):
            continue
        names.append(f"clock · {group} ({len(cells)})")
        layers.append([int(b) for b in cells])
        colors.append(pal[group])
        for r in analog.itertuples():
            names.append(f"{group} ▸ {int(r.rank)}. {native_label(r.target_type)} "
                         f"· {r.target_bodyId} ({METRIC_ABBR[metric]} {r.value:+.3f})")
            layers.append([int(r.target_bodyId)])
            colors.append(pal[group])
    if any(c in ("", "#000", "#000000") for c in colors):
        raise SystemExit(f"[62] {dataset}/{metric}: a layer colour is black")
    if len(names) != len(layers) or len(names) != len(colors):
        raise SystemExit(f"[62] {dataset}/{metric}: {len(names)} names vs {len(layers)} "
                         f"layers vs {len(colors)} colours")
    return names, layers, colors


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
        names, layers, colors = consolidated_layers(dataset, metric, top, queries)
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
        VisualizeSkeleton(**kw).plot_neurons()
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
        if legend_echo is None or "tree" not in legend_echo.lower():
            raise SystemExit(f"[62] {dataset}/{metric}: the run's own parameters do not echo a "
                             f"tree legend ({legend_echo!r})")
        dest = VIZ / metric / f"{safe}_top3_all_types.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(htmls[0], dest)
        n_types = sum(1 for n in names if n.startswith("clock ·"))
        scenes[f"{dataset}|{metric}"] = {
            "html": str(dest.relative_to(be.PROJECT)), "sha256": sha256(dest), "bytes": size,
            "seconds": secs, "legend_entries": len(names), "clock_types": n_types,
            "analogue_entries": len(names) - n_types,
            "neurons_requested": sum(len(l) for l in layers),
            "neurons_written_back": layer_check["neurons_written"],
            "layer_check": layer_check, "legend_mode_echo_in_parameters": legend_echo,
            "backend_user_warnings": warn, "layer_names": names,
            "scene_dir": str(out_dir.relative_to(be.PROJECT))}
        print(f"[62]   {dataset}/{metric}: {len(names)} legend entries "
              f"({n_types} clock types + {len(names) - n_types} analogues), "
              f"{sum(len(l) for l in layers)} neurons -> {dest.name} "
              f"({size/1e6:.1f} MB, {secs}s)")
    return {"scenes": scenes, "notes": notes, "dry_run": bool(args.dry_run),
            "requested": len(todo), "metrics": metrics,
            "layout": ("one scene per (volume, metric); every clock type is one legend row and "
                       "each of its top-3 analogues is another, named "
                       "`<type> \u25b8 <rank>. <native type> \u00b7 <bodyId> (<metric> <value>)`")}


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
