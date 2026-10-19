#!/usr/bin/env python
"""72 — re-emit the live connectivity reports without re-scoring.

Question
    The connectivity reports must be self-contained (inline Plotly) and show
    only jaccard, cosine and rank_union in a one-column, three-row stack. The
    scores, matrices and CSVs are settled; this run rebuilds only the report
    HTML from the saved matrices.

How
    For the live 54 21-type custom lane and the three 68 standalone
    connectivity run folders:
      * move the old report HTMLs, the root plotly.min.js and the hidden
        metric heatmaps (weighted_jaccard, rank_corr) to
        archive/2026-10-19_superseded-connectivity-reports/;
      * instantiate ConnectivityProfileComparer with the run's own
        parameters (no run(), no profile extraction);
      * load the saved type/bodyId/type-average matrices and the inter-dataset
        summary for the three report metrics;
      * call the updated report generator in place, which embeds Plotly on
        the first card of every file and uses the one-column metric grid;
      * append a README note that the CSV matrices retain all five metrics.

Gates
    Every report has no external plotly.min.js reference, contains the
    inline bundle, the one-column grid and exactly 3 metric cards per
    level/direction panel (9 in the hub, 27 per dataset); no Weighted
    Jaccard or plain Rank Correlation card remains; the hidden heatmaps and
    old reports are archived; no score or CSV is touched.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.profile_comparator import ConnectivityProfileComparer  # noqa: E402

DATA = be.PROJECT / "data" / "profiling_and_comparison"
ARCHIVE = be.PROJECT / "archive" / "2026-10-19_superseded-connectivity-reports"
DIRECTIONS = ("overall", "upstream", "downstream")
METRICS = ConnectivityProfileComparer._REPORT_METRICS
README_NOTE = (
    "NOTE (2026-10-19): the report and VisPath heatmaps show jaccard, cosine "
    "and rank_corr_union; the CSV matrices retain all five metrics.")


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe(dataset: str) -> str:
    return dataset.replace(":", "_").replace(".", "_")


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while (path.parent / f"{path.name}-{n}").exists():
        n += 1
    return path.parent / f"{path.name}-{n}"


def _report_set(run: Path) -> list[Path]:
    return sorted(run.glob("report*.html"))


def _load_run(run: Path) -> tuple[ConnectivityProfileComparer,
                                  dict, dict, dict]:
    params = json.loads((run / "parameters.json").read_text(encoding="utf-8"))
    query = params.get("query") or []
    labels = [q["group"] if isinstance(q, dict) else q for q in query]
    kwargs = dict(
        query=labels,
        datasets=list(params.get("datasets") or []),
        group_partners_by_mapping=bool(
            params.get("group_partners_by_mapping")),
        aggregation_level=params.get("aggregation_level"),
        generate_heatmaps=False,
        verbose=False,
        output_dir=str(run),
    )
    for key in ("custom_mapping_file", "label_mapping_file"):
        if params.get(key):
            kwargs[key] = params[key]
    comparer = ConnectivityProfileComparer(**kwargs)
    comparer.query_name = params.get("query_name") or run.name
    if params.get("auto_type_mapping_active"):
        # the report only tests this attribute for its meta chip
        comparer._type_mapper = object()
    matrices: dict = {}
    for dataset in params["datasets"]:
        base = run / "intra_dataset" / _safe(dataset) / "results"
        levels = {}
        for level, prefix in (
                ("type", "similarity"),
                ("bodyid", "bodyid_similarity"),
                ("type_avg_bodyid", "type_avg_bodyid_similarity")):
            def path_for(metric: str, direction: str) -> Path:
                if level == "type":
                    return base / f"similarity_{direction}_{metric}.csv"
                return base / f"{prefix}_{metric}_{direction}.csv"

            present = any(
                path_for(metric, direction).is_file()
                for metric in METRICS for direction in DIRECTIONS)
            if not present:
                # a single-label tier-0 run skips the type-level matrices;
                # the report renders that level as "not computed".
                levels[level] = {}
                continue
            levels[level] = {
                direction: {
                    metric: pd.read_csv(
                        path_for(metric, direction), index_col=0)
                    for metric in METRICS
                } for direction in DIRECTIONS
            }
        matrices[dataset] = levels
    inter = {
        direction: {
            metric: pd.read_csv(
                run / "cross_dataset" / "all_types" / "results"
                / f"similarity_{direction}_{metric}.csv", index_col=0)
            for metric in METRICS
        } for direction in DIRECTIONS
    }
    summary = pd.read_csv(run / "cross_dataset" / "mapping_summary.csv",
                          dtype=str)
    anchors = {
        str(row["anchor"]): {
            dataset: (str(row[dataset]), None)
            for dataset in params["datasets"] if pd.notna(row[dataset])
        } for _, row in summary.iterrows()
    }
    return comparer, matrices, inter, anchors


def _archive_run(label: str, run: Path) -> list[str]:
    dest = _unique(ARCHIVE / f"{label.replace('/', '_')}_{run.name}")
    moved = []
    for report in _report_set(run):
        target = dest / report.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(report), str(target))
        moved.append(str(target.relative_to(be.PROJECT)))
    root_lib = run / "plotly.min.js"
    if root_lib.is_file():
        target = dest / root_lib.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(root_lib), str(target))
        moved.append(str(target.relative_to(be.PROJECT)))
    for path in sorted(run.rglob("*.html")):
        if "visualization" not in path.parts:
            continue
        name = path.name
        hidden = ("weighted_jaccard" in name
                  or (re.search(r"_rank_corr\.html$", name) is not None))
        if not hidden:
            continue
        rel = path.relative_to(run)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(target))
        moved.append(str(target.relative_to(be.PROJECT)))
    return moved


def _update_readme(run: Path) -> None:
    path = run / "README.txt"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    text = text.replace("five metrics", "three metrics")
    if README_NOTE not in text:
        text = text.rstrip() + "\n\n" + README_NOTE + "\n"
    path.write_text(text, encoding="utf-8")


def _check(report: Path, expected_cards: int):
    text = report.read_text(encoding="utf-8")
    if "src='plotly.min.js'" in text or "src=\"plotly.min.js\"" in text:
        fail(f"{report}: external plotly.min.js reference survived")
    if "plotly.js v" not in text:
        fail(f"{report}: no inline Plotly bundle")
    if "Plotly.newPlot" not in text:
        fail(f"{report}: no Plotly plot call")
    if "metric-grid one-column" not in text:
        fail(f"{report}: one-column grid class missing")
    cards = text.count("<article class='heatmap-card'>")
    if cards != expected_cards:
        fail(f"{report}: {cards} cards, expected {expected_cards}")
    if "Weighted Jaccard" in text or "Rank Correlation<" in text:
        fail(f"{report}: a hidden metric card survived")
    if report.stat().st_size < 1_000_000:
        fail(f"{report}: {report.stat().st_size} bytes — bundle did not inline")


def main():
    print(f"[72] re-emit connectivity reports — {datetime.now():%Y-%m-%d %H:%M:%S}")
    runs = []
    live = []
    for path in sorted(DATA.glob("profiling_*")):
        params = json.loads((path / "parameters.json").read_text(
            encoding="utf-8"))
        if params.get("aggregation_level") == "custom":
            live.append((f"54-{path.name}", path))
    if len(live) != 1:
        fail(f"expected one live 54 custom run, found {[p.name for _, p in live]}")
    runs += live
    for group in ("APDN3", "s-CPDN3A-E", "s-CPDN3B_C_D"):
        found = sorted((DATA / "standalone_type_comparisons" / "connectivity"
                        / group).glob("profiling_*"))
        if len(found) != 1:
            fail(f"{group}: expected one connectivity run, found "
                 f"{[p.name for p in found]}")
        runs.append((f"68-{group}", found[0]))

    record_entries = []
    for label, run in runs:
        print(f"[72] {label}: {run.name}")
        old_reports = {p.name: sha256(p) for p in _report_set(run)}
        archived = _archive_run(label, run)
        comparer, matrices, inter, anchors = _load_run(run)
        report_path = comparer._generate_overall_report(
            run, matrices, {}, anchors, inter_type_matrices=inter)
        _update_readme(run)
        new_reports = _report_set(run)
        if report_path not in new_reports:
            fail(f"{label}: hub report not in the written set")
        levels = sum(1 for level in next(iter(matrices.values())).values()
                     if level)
        for path in new_reports:
            expected = 9 if path.name == "report.html" else 9 * levels
            _check(path, expected)
        print(f"[72]   reports: {[p.name for p in new_reports]}; "
              f"archived {len(archived)} files")
        record_entries.append({
            "label": label, "run": str(run.relative_to(be.PROJECT)),
            "old_reports": old_reports,
            "levels_present": levels,
            "new_reports": {p.name: {
                "bytes": p.stat().st_size, "sha256": sha256(p),
                "cards": p.read_text(encoding="utf-8").count(
                    "<article class='heatmap-card'>")}
                for p in new_reports},
            "archived": archived,
            "readme_note": README_NOTE,
        })

    record = be.new_record("type_mapper-connectivity-report-refresh")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "method": "re-emit report HTML from saved matrices; no rescoring",
        "metrics": list(METRICS),
        "layout": "one column, three rows per level/direction panel",
        "plotly": "inline bundle on the first card of every report",
        "runs": record_entries,
        "gates": [
            "one live 54 custom run and one run per 68 connectivity group",
            "every report has the inline bundle and no external script",
            "every report has the one-column grid and 9/27 cards",
            "no Weighted Jaccard or plain Rank Correlation card",
            "hidden heatmaps and old reports archived; README notes the split",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[72] record: {record}")
    print("[72] ALL GATES GREEN")


if __name__ == "__main__":
    main()
