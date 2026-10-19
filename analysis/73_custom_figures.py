#!/usr/bin/env python
"""73 — custom figures under data/profiling_and_comparison/figures.

Question
    Three custom versions of existing results:
      1. the floor scatter, with every method present at every k;
      2. per-dataset Jaccard of the 21 clock types (type average of bodyIds),
         rows and columns in docs/type_order.md order, no clustering;
      3. bodyId Jaccard of APDN3 + s-CPDN3A-E, globally ordered by type name
         with within-type clustering, per type.

Why the original floor scatter had gaps
    The original grid skipped a (method, k, draw) whenever spectral clustering
    produced a group with fewer than two neurons. A singleton has no within
    pair, so the minimum within-group Jaccard is undefined. For this custom
    version every failing partition is repaired: the most similar donor
    neuron (or the donor outlier for an empty group) is moved into the small
    group until every group has at least two neurons. n is always at least 2k
    here, so the repair is feasible. Filled draws are flagged in the raw table;
    the original floor-test data is untouched.

Inputs
    `…/standalone_type_comparisons/floor_separation_tests/tables/`
    `…/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/`
    A new combined APDN3 + s-CPDN3A-E bodyId run inside
    `figures/bodyid_jaccard_apdn3_cpdn3ae/run/`.

Outputs
    `data/profiling_and_comparison/figures/`
        `floor_scatter/{floor_scatter.png,floor_scatter.svg,
          floor_tests_filled.csv,draw_tests_filled.csv}`
        `jaccard_21types/{jaccard_21types_<VOL>_heatmap.html,
          <VOL>_type_avg_jaccard.csv}`
        `bodyid_jaccard_apdn3_cpdn3ae/{bodyid_jaccard_<VOL>_heatmap.html,
          <VOL>_bodyid_jaccard_ordered.csv,<VOL>_bodyid_order.csv,
          combined_parameters.json}`
        `report.html`, `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-custom-figures/record.md`, manifest, provenance.

Gates — refuse rather than publish
    The filled floor table has ten draws and every method for every k; every
    group has at least two neurons; the 21-type matrices are 21x21 and their
    order equals the documented plate order; the combined bodyId matrices
    contain all six labels; every heatmap HTML is above the hollow-page floor
    and carries the requested order; the report and README exist.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402
from scipy.cluster.hierarchy import leaves_list, linkage  # noqa: E402
from scipy.spatial.distance import squareform  # noqa: E402

BASE = be.PROJECT / "data" / "profiling_and_comparison"
FIGS = BASE / "figures"
FLOOR = BASE / "standalone_type_comparisons" / "floor_separation_tests"
TYPE_RUN = next(BASE.glob("profiling_MCNS_FAFB_BANC_5th-LNv_etc_*"))
LABEL_MAP = (be.PROJECT / "data" / "clock_validated_expanded"
             / "LabelMapper_clock_FAFB-MCNS-BANC.json")
GROUPS = ["APDN3", "s-CPDN3A-E"]
COMBINED_LABELS = ["APDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C",
                   "s-CPDN3D", "s-CPDN3E"]
VOLUMES = [("male-cns:v1.0", "male-cns_v1_0", "MCNS"),
           ("flywire_FAFB_v783", "flywire_FAFB_v783", "FAFB"),
           ("banc_v888", "banc_v888", "BANCv888")]
MIN_HTML_BYTES = 200_000


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


p71 = _load("p71_for73", "71_floor_separation_tests.py")


def _type_order() -> list[str]:
    text = (be.PROJECT / "docs" / "type_order.md").read_text(encoding="utf-8")
    order = re.findall(r"^\|\s*\d+\s*\|\s*`([^`]+)`", text, re.M)
    if len(order) != 21:
        fail(f"type_order.md yielded {len(order)} types, expected 21")
    return order


def _repair(ann: np.ndarray, J: np.ndarray, k: int) -> np.ndarray:
    ann = np.asarray(ann).copy()
    while True:
        sizes = np.array([int((ann == g).sum()) for g in range(k)])
        if sizes.min() >= 2:
            return ann
        g = int(np.argmin(sizes))
        donors = [h for h in range(k) if sizes[h] > 2]
        if not donors:
            fail(f"cannot repair k={k}: no group has more than two donors")
        h = max(donors, key=lambda x: sizes[x])
        donor = np.where(ann == h)[0]
        if sizes[g] == 1:
            target = int(np.where(ann == g)[0][0])
            pick = int(donor[np.argmax(J[target, donor])])
        else:
            means = np.array([J[i, donor].mean() for i in donor])
            pick = int(donor[np.argmin(means)])
        ann[pick] = g


def _fill_floor() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    floor = pd.read_csv(FLOOR / "tables" / "floor_definition.csv")
    draws = pd.read_csv(FLOOR / "tables" / "draw_tests.csv")
    maps = p71._side_maps()
    stores = {g: p71._load_group(g, maps) for g in GROUPS}
    have = {(r.group, r.dataset, r.method, int(r.k), int(r.draw))
            for r in draws.itertuples()}
    added, repaired = [], 0
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            data = stores[group]["data"][dataset]
            info, mats = data["info"], data["mats"]
            aff = p71._affinities(mats)
            for d in range(p71.N_DRAWS):
                rng = np.random.default_rng(
                    np.random.SeedSequence(
                        [p71.SEED_BASE, d, p71.GROUPS.index(group),
                         [v[0] for v in p71.VOLUMES].index(dataset)]))
                idx, _l, _r, _u = p71._balanced_indices(info, rng)
                J = mats["jaccard"][np.ix_(idx, idx)]
                sub = {key: value[np.ix_(idx, idx)]
                       for key, value in aff.items()}
                for method, (key, _color, _marker) in p71.METHODS.items():
                    for k in p71.K_RANGE[group]:
                        if (group, dataset, method, k, d) in have:
                            continue
                        ann = p71._spectral(sub[key], k)
                        ann = _repair(ann, J, k)
                        stats = p71._partition_stats(J, ann)
                        if stats["min_size"] < 2:
                            fail(f"{group}/{dataset}/{method}/k={k}/d={d}: "
                                 "repair left a group under two neurons")
                        added.append({
                            "group": group, "dataset": dataset,
                            "method": method, "k": k, "draw": d, "n": len(idx),
                            "sizes": stats["sizes"],
                            "min_size": stats["min_size"],
                            "min_within": stats["min_within"],
                            "floor": float(floor[floor.dataset == dataset]
                                           ["within_mean"].iloc[0]),
                            "passes_floor": bool(stats["min_within"] >=
                                                 float(floor[floor.dataset == dataset]
                                                       ["within_mean"].iloc[0])),
                            "filled": True,
                        })
                        repaired += 1
    all_draws = pd.concat([draws.assign(filled=False),
                           pd.DataFrame(added)], ignore_index=True)
    # aggregate: every group/dataset/method/k now has all draws
    agg = all_draws.groupby(["group", "dataset", "method", "k"],
                            as_index=False).agg(
        draws=("draw", "nunique"),
        median_min_within=("min_within", "median"),
        p05_min_within=("min_within", lambda x: float(np.percentile(x, 5))),
        p95_min_within=("min_within", lambda x: float(np.percentile(x, 95))),
        median_min_size=("min_size", "median"),
        filled_draws=("filled", "sum"))
    reps = []
    for keys, grp in all_draws.groupby(["group", "dataset", "method", "k"]):
        med = grp["min_within"].median()
        row = grp.iloc[(grp["min_within"] - med).abs().argmin()]
        reps.append({"group": keys[0], "dataset": keys[1],
                     "method": keys[2], "k": keys[3],
                     "sizes": row["sizes"],
                     "floor": float(row["floor"])})
    agg = agg.merge(pd.DataFrame(reps),
                    on=["group", "dataset", "method", "k"])
    agg["passes_floor"] = agg["median_min_within"] >= agg["floor"]
    agg["passes_floor_p05"] = agg["p05_min_within"] >= agg["floor"]
    expected = sum(len(p71.K_RANGE[g]) * len(VOLUMES) * len(p71.METHODS)
                   * p71.N_DRAWS for g in GROUPS)
    if len(all_draws) != expected:
        fail(f"filled draw table has {len(all_draws)} rows, expected {expected}")
    return agg, all_draws, {"added_draws": repaired,
                            "original_draws": len(draws),
                            "filled_draws": len(all_draws)}


def _heatmap(edges: pd.DataFrame, out_dir: Path, name: str,
             order: list[str], label: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=edges, output_folder=str(out_dir),
                       showfig=False, verbose=False)
    vp.base_filename = name
    vp.build_network()
    result = vp.create_heatmap(
        custom_row_order=order, custom_col_order=order,
        node_universe=order, init_clustered=False, fill_label=label)
    if not result:
        fail(f"{name}: vispath returned no heatmap")
    path = Path(result)
    if not path.is_file() or path.stat().st_size < MIN_HTML_BYTES:
        fail(f"{name}: heatmap missing or under {MIN_HTML_BYTES:,} bytes")
    text = path.read_text(encoding="utf-8", errors="ignore")
    # The vispath heatmap's weight channel is labelled "Synapse Count" and
    # always offers a ratio toggle. These matrices are Jaccard values and
    # carry no ratio, so relabel the weight option and drop the ratio option.
    text = text.replace("Synapse Count", label)
    text = text.replace(
        '<option value="ratio">Connection Ratio</option>', "")
    text = text.replace("Connection Matrix - ", "Jaccard Matrix - ")
    if "Synapse Count" in text or "Connection Ratio" in text:
        fail(f"{name}: the backend weight/ratio labels survived the rewrite")
    path.write_text(text, encoding="utf-8")
    for node in order:
        if node not in text:
            fail(f"{name}: ordered node {node!r} absent from the page")
    return path


def _edge_frame(matrix: pd.DataFrame, order: list[str]) -> pd.DataFrame:
    mat = matrix.reindex(index=order, columns=order)
    return pd.DataFrame([
        {"source": i, "target": j, "weight": float(mat.loc[i, j])}
        for i in order for j in order])


def _type_heatmaps(order: list[str]) -> dict:
    out = FIGS / "jaccard_21types"
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for dataset, safe, abbrev in VOLUMES:
        path = (TYPE_RUN / "intra_dataset" / safe / "results"
                / "type_avg_bodyid_similarity_jaccard_overall.csv")
        matrix = pd.read_csv(path, index_col=0)
        if set(matrix.index) != set(order) or len(matrix) != 21:
            fail(f"{dataset}: type-average matrix labels differ from the "
                 "documented 21")
        matrix = matrix.reindex(index=order, columns=order)
        csv = out / f"{abbrev}_type_avg_jaccard.csv"
        matrix.to_csv(csv)
        html = _heatmap(_edge_frame(matrix, order), out,
                        f"jaccard_21types_{abbrev}", order,
                        "Jaccard (type-average bodyIds)")
        results[dataset] = {"csv": csv, "html": html, "shape": matrix.shape}
    return results


def _combined_run() -> Path:
    out = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    run_dir = out / "run"
    found = sorted(run_dir.glob("profiling_*")) if run_dir.exists() else []
    if found:
        run = found[-1]
        print(f"[73] reusing combined run {run.name}")
        return run
    from comparison.profile_comparator import ConnectivityProfileComparer
    run_dir.mkdir(parents=True, exist_ok=True)
    comparer = ConnectivityProfileComparer(
        query=list(COMBINED_LABELS), datasets=[v[0] for v in VOLUMES],
        label_mapping_file=str(LABEL_MAP),
        group_partners_by_mapping=True, skip_bodyId_level=False,
        use_cache=False, ensure_cache_complete=False,
        generate_heatmaps=False, verbose=True, output_dir=str(run_dir))
    result = comparer.run()
    run = Path(result.get("output_path") or result.get("output_folder"))
    if not run.is_dir():
        fail(f"combined run folder missing: {run}")
    return run


def _within_type_order(matrix: pd.DataFrame, info: list[dict],
                       type_order: list[str]) -> list[str]:
    labels = [i["axis"] for i in info]
    grouped = pd.DataFrame(info).groupby("settled", sort=False)
    present = [t for t in type_order if t in set(grouped.groups)]
    if set(present) != set(grouped.groups):
        fail(f"bodyId types {sorted(grouped.groups)} not covered by the "
             f"documented order {present}")
    ordered = []
    for typ in present:
        idx = list(grouped.groups[typ])
        if len(idx) <= 2:
            ordered += idx
            continue
        sub = matrix.iloc[idx, idx].to_numpy(float)
        D = 1.0 - sub
        np.fill_diagonal(D, 0.0)
        Z = linkage(squareform(D, checks=False), method="average")
        leaves = leaves_list(Z)
        ordered += [idx[i] for i in leaves]
    return [labels[i] for i in ordered]


def _bodyid_heatmaps(run: Path, order: list[str]) -> dict:
    out = FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for dataset, safe, abbrev in VOLUMES:
        path = (run / "intra_dataset" / safe / "results"
                / "bodyid_similarity_jaccard_overall.csv")
        matrix = pd.read_csv(path, index_col=0)
        info = []
        for label in matrix.index:
            item = p71._axis_info(label)
            item["axis"] = str(label)
            info.append(item)
        labels = [i["settled"] for i in info]
        if set(labels) != set(COMBINED_LABELS):
            fail(f"{dataset}: combined bodyId matrix labels {set(labels)}")
        order_labels = _within_type_order(matrix, info, order)
        ordered = matrix.reindex(index=order_labels, columns=order_labels)
        csv = out / f"{abbrev}_bodyid_jaccard_ordered.csv"
        ordered.to_csv(csv)
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        by_axis = {item["axis"]: item for item in info}
        pd.DataFrame([
            {"order": n, "axis_label": label,
             "settled_label": by_axis[label]["settled"],
             "native": by_axis[label]["native"]}
            for n, label in enumerate(order_labels, 1)
        ]).to_csv(order_csv, index=False)
        html = _heatmap(_edge_frame(ordered, order_labels), out,
                        f"bodyid_jaccard_{abbrev}", order_labels,
                        "Jaccard (bodyId)")
        results[dataset] = {"csv": csv, "order_csv": order_csv,
                            "html": html, "shape": ordered.shape}
    return results


def main():
    print(f"[73] custom figures — {datetime.now():%Y-%m-%d %H:%M:%S}")
    if FIGS.exists():
        shutil.rmtree(FIGS)
    FIGS.mkdir(parents=True)
    order = _type_order()
    floor, filled_draws, fill_stats = _fill_floor()
    floor_dir = FIGS / "floor_scatter"
    floor_dir.mkdir(parents=True)
    floor.to_csv(floor_dir / "floor_tests_filled.csv", index=False)
    filled_draws.to_csv(floor_dir / "draw_tests_filled.csv", index=False)
    p71._plot(floor, pd.read_csv(FLOOR / "tables" / "floor_definition.csv"),
              floor_dir / "floor_scatter.png",
              floor_dir / "floor_scatter.svg")
    for group in GROUPS:
        for dataset, _safe, _abbrev in VOLUMES:
            rows = floor[(floor.group == group) & (floor.dataset == dataset)]
            if rows.empty:
                fail(f"{group}/{dataset}: no filled floor rows")
            for (method, k), grp in rows.groupby(["method", "k"]):
                if int(grp["draws"].iloc[0]) != p71.N_DRAWS:
                    fail(f"{group}/{dataset}/{method}/k={k}: "
                         f"{int(grp['draws'].iloc[0])} draws, expected "
                         f"{p71.N_DRAWS}")
    type_maps = _type_heatmaps(order)
    run = _combined_run()
    params_src = run / "parameters.json"
    if params_src.is_file():
        shutil.copy2(params_src, FIGS / "bodyid_jaccard_apdn3_cpdn3ae"
                     / "combined_parameters.json")
    body_maps = _bodyid_heatmaps(run, order)

    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Custom figures — floor, 21 types, APDN3 + s-CPDN3A-E</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1400px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}img{max-width:100%;border:1px solid "
        "#d8dee8;border-radius:6px;margin:8px 0}a{color:#1a5fb4}</style>"
        "</head><body>",
        "<h1>Custom figures</h1>",
        "<h2>1. Floor scatter — all methods at every k</h2>",
        "<p class='note'>The gaps in the earlier scatter were high-k draws "
        "where spectral clustering produced a group with fewer than two "
        "neurons; a singleton has no within-group pair, so the minimum was "
        "undefined. In this custom version every failing partition is repaired "
        "by moving the most similar donor neuron (or the donor outlier for an "
        "empty group) until all groups have at least two neurons. "
        f"{fill_stats['added_draws']} draws were filled; the filled flags are "
        "in <code>draw_tests_filled.csv</code>.</p>",
        f"<p><a href='floor_scatter/floor_scatter.svg'>SVG</a> · "
        f"<a href='floor_scatter/floor_scatter.png'>PNG</a> · "
        f"<a href='floor_scatter/floor_tests_filled.csv'>filled grid</a></p>",
        "<img src='floor_scatter/floor_scatter.png' alt='floor scatter'>",
        "<h2>2. 21-type Jaccard (type average of bodyIds)</h2>",
        "<p class='note'>Rows and columns follow <code>docs/type_order.md</code>; "
        "no clustering. Three per-dataset vispath heatmaps.</p>",
    ]
    for ds, _safe, abbrev in VOLUMES:
        info = type_maps[ds]
        lines.append(f"<p><b>{ds}</b> — <a href='{info['html'].relative_to(FIGS)}'>"
                     f"heatmap</a> · <a href='{info['csv'].relative_to(FIGS)}'>"
                     f"CSV</a></p>")
    lines += [
        "<h2>3. APDN3 + s-CPDN3A-E bodyId Jaccard</h2>",
        "<p class='note'>One combined connectivity run; the axes are grouped by "
        "the six type names in the documented type order, and the bodyIds are "
        "clustered within each type (average linkage on 1 − Jaccard). No global "
        "clustering.</p>",
    ]
    for ds, _safe, abbrev in VOLUMES:
        info = body_maps[ds]
        lines.append(f"<p><b>{ds}</b> — <a href='{info['html'].relative_to(FIGS)}'>"
                     f"heatmap</a> · <a href='{info['csv'].relative_to(FIGS)}'>"
                     f"CSV</a> · <a href='{info['order_csv'].relative_to(FIGS)}'>"
                     f"axis order</a></p>")
    lines.append("</body></html>")
    (FIGS / "report.html").write_text("\n".join(lines), encoding="utf-8")
    readme = [
        "# Custom figures",
        "",
        "1. `floor_scatter/` — the hemisphere-balanced floor scatter with every "
        "method present at every k. Missing high-k draws were repaired to a "
        "minimum group size of 2; filled rows are flagged.",
        "2. `jaccard_21types/` — per-dataset type-average bodyId Jaccard, "
        "rows/columns in `docs/type_order.md` order, no clustering, vispath "
        "heatmaps.",
        "3. `bodyid_jaccard_apdn3_cpdn3ae/` — combined APDN3 + s-CPDN3A-E "
        "bodyId Jaccard, grouped by type name and clustered within each type, "
        "vispath heatmaps.",
        "",
        "Open `report.html` (or run `open_report_in_chrome.command`) for links "
        "to every heatmap and the floor figure.",
        "",
    ]
    (FIGS / "README.md").write_text("\n".join(readme), encoding="utf-8")
    launcher = FIGS / "open_report_in_chrome.command"
    launcher.write_text(
        "#!/bin/zsh\nset -e\ncd \"$(dirname \"$0\")\"\n"
        "PORT=$(python3 - <<'PY'\nimport socket\n"
        "s = socket.socket(); s.bind(('127.0.0.1', 0))\n"
        "print(s.getsockname()[1]); s.close()\nPY\n)\n"
        "nohup python3 -m http.server \"$PORT\" --bind 127.0.0.1 "
        ">/tmp/drocat_custom_figures.log 2>&1 &\nsleep 1\n"
        "open -a \"Google Chrome\" \"http://127.0.0.1:$PORT/report.html\" "
        "2>/dev/null || open \"http://127.0.0.1:$PORT/report.html\"\n",
        encoding="utf-8")
    launcher.chmod(0o755)

    record = be.new_record("type_mapper-custom-figures")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "method": "custom floor scatter (min-size-2 repair), 21-type vispath "
                  "heatmaps in plate order, combined bodyId heatmaps with "
                  "within-type clustering",
        "type_order": order,
        "floor_fill": fill_stats,
        "floor_rows": int(len(floor)),
        "floor_draws": int(len(filled_draws)),
        "type_heatmaps": {ds: {
            "html": str(v["html"].relative_to(FIGS)),
            "csv": str(v["csv"].relative_to(FIGS)),
            "shape": list(v["shape"])} for ds, v in type_maps.items()},
        "bodyid_heatmaps": {ds: {
            "html": str(v["html"].relative_to(FIGS)),
            "csv": str(v["csv"].relative_to(FIGS)),
            "order_csv": str(v["order_csv"].relative_to(FIGS)),
            "shape": list(v["shape"])} for ds, v in body_maps.items()},
        "combined_run": str(run.relative_to(be.PROJECT)),
        "combined_matrices": {ds: {
            "path": str(v["csv"].relative_to(be.PROJECT)),
            "sha256": sha256(v["csv"])} for ds, v in body_maps.items()},
        "gates": [
            "ten draws for every group/volume/method/k in the filled floor grid",
            "every filled partition has all groups at least two neurons",
            "21-type matrices are 21x21 in docs/type_order.md order",
            "combined bodyId matrices carry all six labels",
            "every heatmap HTML is above 200 KB and names every ordered node",
            "report and README present",
        ],
        "outputs": {
            str(p.relative_to(FIGS)): {"bytes": p.stat().st_size,
                                       "sha256": sha256(p)}
            for p in sorted(FIGS.rglob("*"))
            if p.is_file() and p.name != "open_report_in_chrome.command"
            and "bodyid_jaccard_apdn3_cpdn3ae/run/" not in str(p)
        },
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[73] figures: {FIGS}")
    print(f"[73] record: {record}")
    print("[73] ALL GATES GREEN")


if __name__ == "__main__":
    main()
