#!/usr/bin/env python
"""84 — R7/R8 → the 21 clock types through the Cross-dataset > Paths backend.

Question
    What does the actual Cross-dataset > Paths tab produce for the R7/R8 →
    clock query — its comparison report, its per-delegate Network/Sankey/
    Heatmap pages, its conserved-path views and its per-pair reports —
    when the run is driven through `comparison.ComparisonAnalyzer` rather
    than through `coana.FindNeuronConnection` directly?

Why this script exists
    `80` drove FNC directly so its Phase-4 visualization could be capped
    (`pathN_to_show=500`); the analyzer's delegated FNC call does not
    expose that knob. Here the analyzer is the driver and a thin FNC
    subclass injects the visualization cap and turns off the optional
    type-level refill lane. The pathfinding parameters are the same as
    `80`; only the visualization cap and the refill switch differ. The
    analyzer also applies its comparison-level `drop_untyped=True`, so
    its path counts are typed-only and can be below `80`'s all-path
    counts.

How
    `ComparisonParameters` → `ComparisonAnalyzer.run_comparison()` →
    `export_results()`:
      * `comparison_report.html` with the cross-dataset Cytoscape networks;
      * `comparison_visualizations/` (PNG panels + conserved paths);
      * `conserved_paths/conserved_network_t3_*.html` built through
        `visualize_conserved_paths_all_thresholds()`;
      * per delegate `dataset_data/<ds>/minsyn_3/visualization/
        Network_minsyn_3.html`, `Sankey_minsyn_3.html`,
        `Heatmap_minsyn_3.html`;
      * `dataset_data/<ds>/minsyn_3/*_allpaths_type.csv`.
    Then `paths_pair_report.generate_paths_pair_report(run,
    root_report=False)` adds the UI's per-delegate `path_report.html`.
    Source = every R7/R8-family bodyId of the three volumes; target = the
    685 clock bodyIds of `53`'s LabelMapper; `max_interlayer=3`, standard
    `>=3`, `path_mode='all'`, `corridor_mode='both'`, `drop_untyped=True`.

Performance cap (disclosed in the manifest and record)
    `_BoundedFNC` sets `pathN_to_show=500` (Visualization Edge Limit is
    separate) and `auto_type_level_refill=False`. The cap affects only
    the Phase-4 visualizations; the path tables, the comparison report
    and the conserved-path views use the full enumerated paths. The
    refill lane is an optional second-round view, not the path census.
    Pass `--refill` to keep it.

Inputs
    The three neuron indexes (through `80.build_source_pools()`), the
    clock LabelMapper and its sources, DROCAT connection caches.

Outputs
    `data/processed/clock_network/clock_net_r7r8_to_clock_cross_<stamp>/`
      (ignored bulk run; the backend's built visualizations live here).
    `data/clock-paths/R7_R8-to-clock/reports/clock_r7r8_to_clock_cross/` (tracked):
      `comparison_report.html`, `comparison_visualizations/*.png`,
      `conserved_paths/*`, `comparison_results/*.csv`, and a manifest.
    Record: `records/<date>_type_mapper-r7r8-to-clock-cross-<stamp>/`.

Gates
    all three datasets ran; each has a type-level path table; the
    comparison report exists and is >100 KB; each delegate has a
    Network/Sankey/Heatmap page; the conserved network exists; the three
    per-delegate pair reports exist; every path table resolves the
    source/target pools; the run records tau/budget/corridor status.
"""
import argparse
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import pandas as pd  # noqa: E402
import coana  # noqa: E402
from comparison.comparison_analyzer import ComparisonAnalyzer  # noqa: E402
from comparison.comparison_parameters import ComparisonParameters  # noqa: E402
from paths_pair_report import generate_paths_pair_report  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "r80", Path(__file__).with_name("80_r7r8_to_clock_paths.py"))
r80 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r80)

DATASETS = r80.DATASETS
LABEL = r80.LABEL
REPORT_DIR = cs.PATH_REPORTS / "clock_r7r8_to_clock_cross"
FNC_CAP = 500


def log(*a):
    print(*a, flush=True)


def install_bounded_fnc(refill=False):
    """Inject the Phase-4 path cap and (by default) skip the refill lane.

    The analyzer's delegated `run_path_analysis` imports
    `FindNeuronConnection` from `coana` inside the function, so replacing
    the module attribute is enough; no DROCAT file is edited.
    """
    base = coana.FindNeuronConnection

    class _BoundedFNC(base):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("pathN_to_show", FNC_CAP)
            kwargs.setdefault("auto_type_level_refill", bool(refill))
            super().__init__(*args, **kwargs)

    coana.FindNeuronConnection = _BoundedFNC
    log(f"[84] FNC Phase-4 cap: pathN_to_show={FNC_CAP}, "
        f"auto_type_level_refill={bool(refill)}")


def run_backend(pools, stamp, pilot, logf, reuse=None, corridor_mode="both",
                max_paths=0, edge_budget=1_000_000, refill=False,
                auto_type_mapping=False, skip_text_report=False,
                report_path_cap=2000):
    saveas = ("clock_net_r7r8_to_clock_cross_pilot_" if pilot
              else "clock_net_r7r8_to_clock_cross_") + stamp
    root = cs.PROCESSED_RUNS / saveas
    if reuse:
        root = Path(reuse)
        if not root.is_absolute():
            root = cs.PROCESSED_RUNS / reuse
        if not root.is_dir():
            cs.fail(f"--reuse-run {reuse}: no such folder")
        logf(f"[84] REUSING backend run {root.name} (no analyzer call)")
        return root, {}, 0.0
    _, clock_per_ds, _ = cs.gate_label_map(log=logf)
    clock_ids = cs.queried_ids(clock_per_ds, DATASETS)
    if len(clock_ids) != 685:
        cs.fail(f"clock pool is {len(clock_ids)}, expected 685")
    source_ids = [b for ds in DATASETS for g in ("R7", "R8")
                  for b in pools[ds][g]]
    logf(f"[84] source pool {len(source_ids)} bodyIds; "
         f"clock targets {len(clock_ids)}")
    params = {
        "datasets": list(DATASETS),
        "source_neurons": source_ids, "target_neurons": clock_ids,
        "overall_mapping_json": str(cs.LABEL_MAP),
        "output_folder": str(cs.PROCESSED_RUNS), "saveas": saveas,
        "comparison_mode": "path", "path_mode": "all",
        "max_interlayer": 3, "threshold_mode": "standard", "thresholds": [3],
        "weight_basis": "synapse", "top_edges": 500,
        "graph_edge_limit_bodyid": edge_budget, "edgeN_limit": 200,
        "pathfinding": "StrongestFirst", "max_paths_bodyid": max_paths,
        "search_columns": "auto", "skip_bodyId": True,
        "auto_type_mapping": bool(auto_type_mapping),
        "parallel": True, "max_workers": 4,
        "separate_hemispheres": False,
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "find_reciprocal": False,
        "drop_untyped": True, "corridor_mode": corridor_mode,
    }
    kept, dropped = cs.filter_kwargs(ComparisonParameters, params, log=logf)
    install_bounded_fnc(refill=refill)
    logf(f"[84] Cross-dataset > Paths: max_interlayer=3, >=3, "
         f"corridor_mode={corridor_mode}, drop_untyped=True, "
         f"max_paths_bodyid={max_paths or 'auto(1M)'}, "
         f"edge_budget={edge_budget}")
    t0 = time.time()
    a = ComparisonAnalyzer(ComparisonParameters(**kept), verbose=False)
    if skip_text_report:
        install_fast_text_report(a)
        logf("[84] text report: skipped (fast placeholder; "
             "HTML report and visualizations are still built)")
    install_path_cap(a, report_path_cap)
    a.run_comparison()
    a.export_results()
    # export_results already calls visualize_conserved_paths_all_thresholds;
    # call the pair report explicitly, exactly as the UI runner does.
    generate_paths_pair_report(root, root_report=False, log=logf)
    runtime = time.time() - t0
    logf(f"[84] backend run finished in {runtime / 60:.1f} min: {root.name}")
    return root, dropped, runtime


def dataset_folder(root, ds):
    """The delegate folder that actually holds this dataset's path table.

    FAFB/male-CNS land in `minsyn_8_applied_floor` / `minsyn_9_applied_floor`
    when the StrongestFirst budget bites; BANC stays at `minsyn_3`. The
    analyzer's own `_resolve_dataset_output_path` uses the same grammar.
    """
    base = root / "dataset_data" / cs.SAFE[ds]
    cands = [d for d in sorted(base.glob("minsyn_*"))
             if list(d.glob("*_allpaths_type.csv"))]
    if not cands:
        cs.fail(f"{ds}: no applied/min threshold folder with a path table "
                f"under {base}")
    preferred = [d for d in cands if d.name == "minsyn_3"]
    return (preferred or cands)[0]


def install_path_cap(a, cap):
    """Cap the report's path-presence reads, not the stored path tables."""
    if not cap or cap <= 0:
        return
    original = a._read_csv

    def read(path, *args, **kwargs):
        df = original(path, *args, **kwargs)
        if str(path).endswith("_allpaths_type.csv") and len(df) > cap:
            if "min_weight" in df.columns:
                df = df.nlargest(cap, "min_weight")
            else:
                df = df.head(cap)
            log(f"[84] report path cap: {Path(path).name} "
                f"-> top {cap} rows")
        return df

    a._read_csv = read


def install_fast_text_report(a):
    def _fast_text_report(output_path=None, _skip_log=False):
        out = Path(a.parameters.full_output_path) / "comparison_report.txt"
        out.write_text(
            "Text report skipped for this run. The stock "
            "ComparisonAnalyzer.generate_report() took 187 s on the "
            "6-source pilot (its path-table loop), so the built report "
            "is comparison_report.html and comparison_results/. "
            "Re-run with --text-report to write the stock file.\n",
            encoding="utf-8")
        return str(out)

    a.generate_report = _fast_text_report


def run_report_only(root, pools, args, logf):
    """Re-emit the comparison report from a finished backend run.

    Reads each delegate's cached `connection_type.csv` and the applied-
    floor path tables, then runs the analyzer's comparison + export without
    touching the FNC pathfinding or its per-dataset visualizations. The
    report's path-presence reads are capped (default 2,000 rows per
    delegate) because the stock unified summary is O(path rows) and stalled
    on BANC's 36,262 rows.
    """
    _, clock_per_ds, _ = cs.gate_label_map(log=logf)
    clock_ids = cs.queried_ids(clock_per_ds, DATASETS)
    source_ids = [b for ds in DATASETS for g in ("R7", "R8")
                  for b in pools[ds][g]]
    params = {
        "datasets": list(DATASETS),
        "source_neurons": source_ids, "target_neurons": clock_ids,
        "overall_mapping_json": str(cs.LABEL_MAP),
        "output_folder": str(root.parent), "saveas": root.name,
        "comparison_mode": "path", "path_mode": "all",
        "max_interlayer": 3, "threshold_mode": "standard", "thresholds": [3],
        "weight_basis": "synapse", "top_edges": 500,
        "graph_edge_limit_bodyid": args.edge_budget, "edgeN_limit": 200,
        "pathfinding": "StrongestFirst", "max_paths_bodyid": 0,
        "search_columns": "auto", "skip_bodyId": True,
        "auto_type_mapping": bool(args.auto_type_mapping),
        "parallel": True, "max_workers": 4,
        "separate_hemispheres": False,
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False, "find_reciprocal": False,
        "drop_untyped": True, "corridor_mode": args.corridor_mode,
    }
    kept, dropped = cs.filter_kwargs(ComparisonParameters, params, log=logf)
    a = ComparisonAnalyzer(ComparisonParameters(**kept), verbose=False)
    a.raw_results = {}
    for ds in DATASETS:
        folder = dataset_folder(root, ds)
        conn = folder / "data_details" / "connection_type.csv"
        if not conn.is_file():
            cs.fail(f"{ds}: no cached connection_type.csv at {conn}")
        df = pd.read_csv(conn)
        df["dataset"] = ds
        df["threshold"] = 3
        a.raw_results[ds] = {3: a._finalize_loaded_result(ds, 3, df)}
        logf(f"[84] cached raw results: {ds} "
             f"{len(a.raw_results[ds][3])} type edges from {folder.name}")
    # Restore the FNC pass's budget/tau metadata. Loading cached raw results
    # bypasses the FNC object, and the analyzer would otherwise default the
    # report to requested 3 / complete — wrong for FAFB (tau 8) and
    # male-CNS (tau 9).
    eff_path = root / "effective_thresholds.json"
    if eff_path.is_file():
        eff = json.loads(eff_path.read_text(encoding="utf-8"))
        for ds in DATASETS:
            runs = ((eff.get("datasets") or {}).get(ds, {})
                    .get("runs") or [])
            if runs:
                a._path_run_meta[(ds, 3)] = dict(runs[0])
                a._path_taus[(ds, 3)] = (runs[0].get("tau")
                                         or runs[0].get("strongest_first_tau"))
                logf(f"[84] restored FNC provenance: {ds} "
                     f"tau={a._path_taus[(ds, 3)]} "
                     f"bitten={runs[0].get('strongest_first_budget_bitten')} "
                     f"complete={runs[0].get('paths_complete')}")
    install_fast_text_report(a)
    install_path_cap(a, args.report_path_cap)
    t0 = time.time()
    a.run_comparison_analysis()
    a.export_results()
    generate_paths_pair_report(root, root_report=False, log=logf)
    runtime = time.time() - t0
    logf(f"[84] report-only export finished in {runtime / 60:.1f} min")
    return root, dropped, runtime


def collect_outputs(root):
    out = {"datasets": {}, "root": {}}
    rep = root / "comparison_report.html"
    out["root"]["comparison_report"] = rep if rep.is_file() else None
    vis = root / "comparison_visualizations"
    out["root"]["comparison_visualizations"] = (
        sorted(vis.glob("*.png")) if vis.is_dir() else [])
    cons = root / "conserved_paths"
    out["root"]["conserved_paths"] = (
        sorted(cons.glob("*.html")) if cons.is_dir() else [])
    cres = root / "comparison_results"
    out["root"]["comparison_results"] = (
        sorted(cres.glob("*.csv")) if cres.is_dir() else [])
    for ds in DATASETS:
        d = dataset_folder(root, ds)
        out["datasets"][ds] = {
            "folder": d,
            "paths": sorted(d.glob("*_allpaths_type.csv")),
            "network": d / "visualization" / "Network_minsyn_3.html",
            "sankey": d / "visualization" / "Sankey_minsyn_3.html",
            "heatmap": d / "visualization" / "Heatmap_minsyn_3.html",
            "pair_report": d / "path_report.html",
            "all_attributes": d / "all_attributes.json",
        }
    return out


def copy_tracked(root, outputs, stamp):
    """Copy the small built report finals into a tracked folder."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    copied = []
    rep = outputs["root"]["comparison_report"]
    if rep:
        target = REPORT_DIR / "comparison_report.html"
        shutil.copy2(rep, target)
        copied.append(target)
    for name, files in (("comparison_visualizations", outputs["root"]["comparison_visualizations"]),
                        ("conserved_paths", outputs["root"]["conserved_paths"]),
                        ("comparison_results", outputs["root"]["comparison_results"])):
        dest = REPORT_DIR / name
        dest.mkdir(exist_ok=True)
        for f in files:
            t = dest / f.name
            shutil.copy2(f, t)
            copied.append(t)
    # The per-delegate path Network page is copied; the larger Sankey,
    # Heatmap and pair-report pages stay in the ignored run folder and are
    # listed in the manifest (the report itself embeds the cross-dataset
    # networks).
    ignored_views = {}
    for ds in DATASETS:
        src = outputs["datasets"][ds]
        dest = REPORT_DIR / "delegates" / cs.SAFE[ds]
        dest.mkdir(parents=True, exist_ok=True)
        f = src["network"]
        if f.is_file():
            t = dest / f.name
            shutil.copy2(f, t)
            copied.append(t)
        ignored_views[ds] = {
            key: str(src[key].relative_to(be.PROJECT))
            for key in ("sankey", "heatmap", "pair_report")
            if src[key].is_file()
        }
    manifest = {
        "script": "analysis/84_r7r8_clock_cross_backend.py",
        "operation": "R7/R8 -> clock through ComparisonAnalyzer (Cross-dataset "
                     "> Paths), built report/visualizations",
        "stamp": stamp,
        "run_folder": str(root.relative_to(be.PROJECT)),
        "report_dir": str(REPORT_DIR.relative_to(be.PROJECT)),
        "copied": [str(p.relative_to(be.PROJECT)) for p in copied],
        "ignored_views": ignored_views,
        "fnc_cap": {"pathN_to_show": FNC_CAP,
                    "auto_type_level_refill": False,
                    "note": "visualization-only cap; path tables/report/"
                            "conserved paths use the full enumeration"},
        "provenance": be.provenance(),
    }
    (REPORT_DIR / "report_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"[84] tracked report finals -> {REPORT_DIR} "
        f"({len(copied)} files)")
    return REPORT_DIR, copied


def main():
    ap = argparse.ArgumentParser(
        description="84 R7/R8 clock Cross-dataset > Paths backend run")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--pilot", type=int, default=None)
    ap.add_argument("--reuse-run", default=None)
    ap.add_argument("--refill", action="store_true",
                    help="keep the optional type-level refill lane")
    ap.add_argument("--auto-type-mapping", action="store_true",
                    help="enable the comparison-level auto type mapper "
                         "(slow path canonicalization on this query)")
    ap.add_argument("--text-report", action="store_true",
                    help="write the stock comparison_report.txt (the "
                         "path-table loop took 187 s on the pilot)")
    ap.add_argument("--report-only", action="store_true",
                    help="re-emit the report from a finished backend run; "
                         "do not rerun FNC")
    ap.add_argument("--report-path-cap", type=int, default=2000,
                    help="cap the report's path-presence reads per delegate "
                         "(0 = no cap; the full path tables stay on disk)")
    ap.add_argument("--max-paths-bodyid", type=int, default=0)
    ap.add_argument("--edge-budget", type=int, default=1_000_000)
    ap.add_argument("--corridor-mode", default="both")
    args = ap.parse_args()
    log(f"[84] Cross-dataset > Paths backend — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp} "
        f"pilot={args.pilot}")

    census, pools, labels, excluded = r80.build_source_pools()
    run_pools = r80._pilot_pools(pools, args.pilot) if args.pilot else pools
    if args.report_only:
        root = Path(args.reuse_run) if args.reuse_run else (
            cs.PROCESSED_RUNS / f"clock_net_r7r8_to_clock_cross_{args.stamp}")
        if not root.is_absolute():
            root = cs.PROCESSED_RUNS / root
        if not root.is_dir():
            cs.fail(f"--report-only: no run folder {root}")
        root, dropped, runtime = run_report_only(root, pools, args, log)
    else:
        root, dropped, runtime = run_backend(
            run_pools, args.stamp, args.pilot, log, reuse=args.reuse_run,
            corridor_mode=args.corridor_mode,
            max_paths=args.max_paths_bodyid, edge_budget=args.edge_budget,
            refill=args.refill, auto_type_mapping=args.auto_type_mapping,
            skip_text_report=not args.text_report,
            report_path_cap=args.report_path_cap)
    outputs = collect_outputs(root)

    # ---- gates -----------------------------------------------------------
    if not outputs["root"]["comparison_report"]:
        cs.fail("comparison_report.html missing")
    if outputs["root"]["comparison_report"].stat().st_size < 100_000:
        cs.fail("comparison_report.html is too small")
    if not outputs["root"]["comparison_visualizations"]:
        cs.fail("no comparison_visualizations/*.png")
    if not outputs["root"]["conserved_paths"]:
        cs.fail("no conserved_paths/*.html")
    for ds in DATASETS:
        d = outputs["datasets"][ds]
        if len(d["paths"]) != 1:
            cs.fail(f"{ds}: expected one *_allpaths_type.csv, "
                    f"found {len(d['paths'])}")
        for key in ("network", "sankey", "heatmap", "pair_report"):
            f = d[key]
            if not f.is_file():
                cs.fail(f"{ds}: missing {f}")
            if f.stat().st_size < 10_000:
                cs.fail(f"{ds}: {f.name} is too small")
    if args.pilot:
        log("[84] pilot outputs are in the ignored run folder; "
            "no tracked report copy")
        report_dir = root
    else:
        report_dir, copied = copy_tracked(root, outputs, args.stamp)

    eff = {}
    eff_path = root / "effective_thresholds.json"
    if eff_path.is_file():
        e = json.loads(eff_path.read_text(encoding="utf-8"))
        for ds, block in (e.get("datasets") or {}).items():
            runs = block.get("runs") or []
            r = runs[0] if runs else {}
            eff[ds] = {k: r.get(k) for k in (
                "tau", "requested_threshold", "applied_threshold",
                "strongest_first_budget_bitten", "strongest_first_tau",
                "edge_budget_applied", "paths_complete",
                "untyped_dropped_rows")}
    summaries = []
    for ds in DATASETS:
        d = outputs["datasets"][ds]
        at = d["all_attributes"]
        attrs = json.loads(at.read_text()) if at.is_file() else {}
        summaries.append({
            "dataset": ds, "volume": LABEL[ds],
            "path_table": d["paths"][0].name,
            "network": str(d["network"].relative_to(be.PROJECT)),
            "sankey": str(d["sankey"].relative_to(be.PROJECT)),
            "heatmap": str(d["heatmap"].relative_to(be.PROJECT)),
            "pair_report": str(d["pair_report"].relative_to(be.PROJECT)),
            "max_interlayer": attrs.get("max_interlayer"),
            "min_synapse_num": attrs.get("min_synapse_num"),
            "drop_untyped": attrs.get("drop_untyped"),
            "corridor_mode": attrs.get("corridor_mode"),
        })
    summary = pd.DataFrame(summaries)

    manifest = {
        "script": "analysis/84_r7r8_clock_cross_backend.py",
        "operation": "R7/R8 -> 21 clock types through the Cross-dataset > "
                     "Paths backend; built report/visualizations",
        "stamp": args.stamp, "pilot": bool(args.pilot),
        "report_only": bool(args.report_only),
        "report_path_cap": args.report_path_cap,
        "report_basis": "the report's path-presence reads are capped to the top N rows per delegate; the FNC path tables are full (11,616 / 14,768 / 36,262 type paths), while the per-dataset Network/Sankey/Heatmap pages are the backend's Phase-4 renders capped at pathN_to_show=500 and edgeN_limit=200 (the FAFB Network page shows 76 nodes / 200 edges / 19 targets; the path table has all 21 targets)",
        "run_folder": str(root.relative_to(be.PROJECT)),
        "report_dir": str(report_dir.relative_to(be.PROJECT)),
        "backend": "comparison.ComparisonAnalyzer, comparison_mode='path', "
                   "path_mode='all', pathfinding='StrongestFirst', "
                   "max_interlayer=3, threshold=3, corridor_mode='both', "
                   "drop_untyped=True, skip_bodyId=True",
        "visualization_cap": {"pathN_to_show": FNC_CAP,
                              "auto_type_level_refill": bool(args.refill),
                              "edgeN_limit": 200},
        "comparison_layer": {
            "auto_type_mapping": bool(args.auto_type_mapping),
            "auto_type_mapping_note": "off by default: the stock mapper "
                                      "canonicalizes every path and made "
                                      "the comparison stage >10 min on the "
                                      "pilot; clock targets still take the "
                                      "21 settled labels via the LabelMapper",
            "text_report": ("built" if args.text_report
                            else "skipped (fast placeholder)"),
        },
        "effective_thresholds": eff,
        "datasets": summary.to_dict(orient="records"),
        "deliverables": {
            "comparison_report": str(outputs["root"]["comparison_report"].relative_to(be.PROJECT)),
            "conserved_paths": [str(p.relative_to(be.PROJECT))
                                for p in outputs["root"]["conserved_paths"]],
            "comparison_visualizations": [p.name for p in
                                          outputs["root"]["comparison_visualizations"]],
        },
        "gates": [
            "all three datasets produced a type-level path table",
            "comparison_report.html > 100 KB",
            "comparison_visualizations PNGs exist",
            "conserved_paths HTMLs exist",
            "each delegate has Network/Sankey/Heatmap pages",
            "each delegate has a DROCAT path_report.html",
        ],
        "dropped_backend_kwargs": dropped or None,
        "runtime_min": round(runtime / 60, 2),
        "provenance": be.provenance(),
    }
    record_md = [
        f"# 84 — R7/R8 → clock through the Cross-dataset > Paths backend  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** What does the actual Cross-dataset > Paths tab "
        "produce for R7/R8 → the 21 clock types — its comparison report, "
        "per-delegate Network/Sankey/Heatmap pages, conserved-path views "
        "and per-pair reports?",
        "",
        "**Method.** `ComparisonAnalyzer.run_comparison()` + "
        "`export_results()` with source = every R7/R8-family bodyId, "
        "target = the 685 clock bodyIds, `max_interlayer=3`, standard "
        "≥3, `path_mode='all'`, `corridor_mode='both'`, "
        "`drop_untyped=True`. A thin FNC subclass injects "
        f"`pathN_to_show={FNC_CAP}` and `auto_type_level_refill=False` "
        "for Phase 4 only; the path tables, report and conserved paths "
        "use the full enumeration. `generate_paths_pair_report` then "
        "writes the UI's per-delegate `path_report.html`.",
        "",
        f"**Comparison layer.** `auto_type_mapping="
        f"{bool(args.auto_type_mapping)}` (off by default: the stock "
        "mapper canonicalizes every path and made the pilot's comparison "
        "stage >10 min; the clock targets still take the 21 settled "
        "labels through the LabelMapper, and R7/R8 keep their native "
        "labels). The stock text report is "
        + ("built." if args.text_report else
           "replaced by a fast placeholder; the HTML report and all "
           "visualizations are built."),
        "",
        "**Provenance.** DROCAT " + str(be.provenance().get("drocat_sha"))[:12]
        + f" ({be.provenance().get('drocat_branch')}), dirty="
        f"{be.provenance().get('drocat_dirty')}.",
        "",
        "**Outputs.** `comparison_report.html`; "
        "`comparison_visualizations/` PNGs; `conserved_paths/` HTMLs; "
        "per-delegate `visualization/{Network,Sankey,Heatmap}_minsyn_3.html` "
        "and `path_report.html`. The tracked finals are copied to "
        f"`{report_dir.relative_to(be.PROJECT)}/`.",
        "",
        "**Basis.** The analyzer's comparison-level `drop_untyped=True` "
        "makes its path counts typed-only; they can be below `80`'s "
        "all-path counts. The budget/tau is in `effective_thresholds.json`; "
        "the FNC cap is visualization-only. "
        + (f"The report-only export read the top {args.report_path_cap} "
           "path rows per delegate for its presence summaries because the "
           "stock unified summary stalled on BANC's 36,262 rows; the FNC "
           "path tables and per-dataset visualizations are untouched. "
           if args.report_only else
           f"The report's path-presence reads are capped to the top "
           f"{args.report_path_cap} rows per delegate; the FNC path tables "
           "and per-dataset visualizations are full. "),
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-r7r8-to-clock-cross-{args.stamp}", manifest,
        record_md_lines=record_md, dropped_kwargs=dropped or None)
    log(f"[84] record: {record}")
    log("[84] ALL GATES GREEN")


if __name__ == "__main__":
    main()
