#!/usr/bin/env python
"""307 — bodyId-level combined connectivity similarity of APDN3 + s-CPDN3A–E.

Question
    The `bodyid_jaccard_apdn3_cpdn3ae/` folder shows bodyId-level Jaccard and
    the combined score for the six APDN3 + s-CPDN3A–E labels, scattered among
    its other metric pages. This script writes a self-contained six-label
    combined folder for all three volumes:

        S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

    the combined connectivity metric used by `combined_21types/`, the 32-type
    inter-type pages and the s-CPDN3 bodyId pages. Jaccard and cosine are on
    [0, 1]; rank_union is the raw signed Spearman on [-1, 1], mapped to
    [0, 1] by (R + 1) / 2, so S is on [0, 1].

Inputs
    The live 21-type profiling run (73's TYPE_RUN), per volume:
        intra_dataset/<safe>/results/
            bodyid_similarity_jaccard_overall.csv
            bodyid_similarity_rank_corr_union_overall.csv
            bodyid_similarity_cosine_overall.csv
    The three component matrices must carry identical axes; the script
    subsets them to the six labels APDN3, s-CPDN3A, s-CPDN3B, s-CPDN3C,
    s-CPDN3D, s-CPDN3E (73's COMBINED_LABELS).

Outputs
    data/profiling_and_comparison/figures/bodyid_combined_apdn3_cpdn3ae/
        bodyid_combined_apdn3_cpdn3ae_<VOL>_heatmap.html   (3 pages)
        <VOL>_bodyid_combined_ordered.csv                 (3 matrices)
        <VOL>_bodyid_order.csv                            (3 axis orders)
        combined_metric_summary.csv
        combined_parameters.json
        README.md
    records/<date>_type_mapper-bodyid-combined-apdn3-cpdn3ae/
        record.md, run_manifest.json, provenance.json

Style (mirrors bodyid_jaccard_apdn3_cpdn3ae/)
    Six type blocks in the APDN3 -> s-CPDN3E order; bodyIds are clustered
    within each block by average linkage on 1 - S. Dotted type frames,
    reversed y-axis, the label toggle and the dataset-blended ramp
    (#FAFAFA, RGB 250,250,250, -> 80% theme + 20% Jaccard red) come from
    73's heatmap recipe, on a fixed 0..1 domain; the colorbar ticks are
    0, 0.2, 0.4, 0.6, 0.8, 1 (niceTicks count 6). One margin pair is shared
    by the three pages.

Gates — refuse rather than publish
    Exactly the six labels on every volume, each present and contiguous
    after ordering; the three component axes are identical; S is symmetric,
    finite, unit-diagonal and inside [0, 1]; the reordered Jaccard
    reproduces the profiling matrix; every page is above the hollow-page
    floor and names every ordered axis and all six labels; the summary
    carries five metric rows per volume; README and record present.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

SPEC = importlib.util.spec_from_file_location(
    "m307_73", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m307_73"] = M73
SPEC.loader.exec_module(M73)
p71 = M73.p71

OUT = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "bodyid_combined_apdn3_cpdn3ae")
TYPE_RUN = M73.TYPE_RUN
VOLUMES = M73.VOLUMES
LABELS = list(M73.COMBINED_LABELS)
COMPONENTS = (
    ("jaccard", "bodyid_similarity_jaccard_overall.csv", 0.0, 1.0),
    ("rank_union", "bodyid_similarity_rank_corr_union_overall.csv",
     -1.0, 1.0),
    ("cosine", "bodyid_similarity_cosine_overall.csv", 0.0, 1.0),
)
THEME_KEYS = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}


def fail(msg: str):
    raise SystemExit(f"[307 GATE FAIL] {msg}")


def load_components(safe: str, abbrev: str) -> dict[str, pd.DataFrame]:
    out = {}
    axes = None
    for short, filename, zmin, zmax in COMPONENTS:
        path = TYPE_RUN / "intra_dataset" / safe / "results" / filename
        if not path.is_file():
            fail(f"{abbrev}: missing {filename}")
        matrix = pd.read_csv(path, index_col=0)
        matrix.index = matrix.index.map(str)
        matrix.columns = matrix.columns.map(str)
        if list(matrix.index) != list(matrix.columns):
            fail(f"{abbrev}/{short}: index and columns differ")
        if axes is None:
            axes = list(matrix.index)
        elif list(matrix.index) != axes:
            fail(f"{abbrev}/{short}: axes differ from the Jaccard matrix")
        values = matrix.to_numpy(float)
        if not np.isfinite(values).all():
            fail(f"{abbrev}/{short}: non-finite value")
        if not np.allclose(values, values.T, atol=1e-9):
            fail(f"{abbrev}/{short}: not symmetric")
        if not np.allclose(np.diag(values), 1.0, atol=1e-12):
            fail(f"{abbrev}/{short}: diagonal is not 1")
        if values.min() < zmin - 1e-9 or values.max() > zmax + 1e-9:
            fail(f"{abbrev}/{short}: values outside [{zmin}, {zmax}]")
        info = [p71._axis_info(axis) for axis in matrix.index]
        present = sorted({item["settled"] for item in info
                          if item["settled"] in LABELS})
        if present != sorted(LABELS):
            fail(f"{abbrev}/{short}: labels {present} != the six")
        keep = [axis for axis, item in zip(matrix.index, info)
                if item["settled"] in LABELS]
        out[short] = matrix.loc[keep, keep]
    return out


def within_type_order(S: np.ndarray, info: list[dict]) -> list[str]:
    """Six type blocks in APDN3 -> E order; average linkage on 1 - S inside."""
    labels = [item["axis"] for item in info]
    grouped = pd.DataFrame(info).groupby("settled", sort=False)
    if set(grouped.groups) != set(LABELS):
        fail(f"bodyId types {sorted(grouped.groups)} != the six labels")
    ordered = []
    for typ in LABELS:
        idx = list(grouped.groups[typ])
        if len(idx) <= 2:
            ordered += idx
            continue
        sub = S[np.ix_(idx, idx)]
        D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
        np.fill_diagonal(D, 0.0)
        leaves = leaves_list(linkage(squareform(D, checks=False),
                                     method="average"))
        ordered += [idx[i] for i in leaves]
    return [labels[i] for i in ordered]


def blocks_for(labels: list[str], axis_type: dict[str, str]) -> list:
    blocks = []
    for pos, label in enumerate(labels):
        typ = axis_type[label]
        if blocks and blocks[-1][0] == typ:
            blocks[-1] = (typ, blocks[-1][1], blocks[-1][2] + 1)
        else:
            blocks.append((typ, pos, 1))
    return blocks


def main() -> int:
    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    prepared = []
    summary_rows = []
    for dataset, safe, abbrev in VOLUMES:
        matrices = load_components(safe, abbrev)
        J = matrices["jaccard"].to_numpy(float)
        R = matrices["rank_union"].to_numpy(float)
        C = matrices["cosine"].to_numpy(float)
        S = (J + (R + 1.0) / 2.0 + C) / 3.0
        if not np.allclose(S, S.T, atol=1e-12):
            fail(f"{abbrev}: combined matrix is not symmetric")
        if not np.allclose(np.diag(S), 1.0, atol=1e-12):
            fail(f"{abbrev}: combined diagonal is not 1")
        if not np.isfinite(S).all() or S.min() < 0.0 or S.max() > 1.0:
            fail(f"{abbrev}: combined values outside [0, 1]")

        axes = [str(x) for x in matrices["jaccard"].index]
        info = []
        for axis in axes:
            item = p71._axis_info(axis)
            item["axis"] = axis
            info.append(item)
        by_axis = {item["axis"]: item for item in info}
        order_labels = within_type_order(S, info)
        index = [axes.index(label) for label in order_labels]
        ordered = pd.DataFrame(S[np.ix_(index, index)],
                               index=order_labels, columns=order_labels)
        if sorted(order_labels) != sorted(axes):
            fail(f"{abbrev}: ordered axes are not a permutation")
        reordered_j = pd.DataFrame(J[np.ix_(index, index)],
                                   index=order_labels, columns=order_labels)
        if not np.allclose(reordered_j.to_numpy(float),
                           matrices["jaccard"].reindex(
                               index=order_labels, columns=order_labels)
                           .to_numpy(float), atol=1e-12):
            fail(f"{abbrev}: Jaccard component does not reproduce the source")

        axis_type = {item["axis"]: item["settled"] for item in info}
        blocks = blocks_for(order_labels, axis_type)
        if [b[0] for b in blocks] != LABELS:
            fail(f"{abbrev}: blocks {[b[0] for b in blocks]} != the six labels")
        if sum(b[2] for b in blocks) != len(order_labels):
            fail(f"{abbrev}: block counts do not cover the axes")

        csv = out / f"{abbrev}_bodyid_combined_ordered.csv"
        order_csv = out / f"{abbrev}_bodyid_order.csv"
        ordered.to_csv(csv)
        pd.DataFrame([
            {"order": n, "axis_label": label,
             "settled_label": by_axis[label]["settled"],
             "native": by_axis[label]["native"]}
            for n, label in enumerate(order_labels, 1)
        ]).to_csv(order_csv, index=False)

        values = ordered.to_numpy(float)
        off = values[~np.eye(len(values), dtype=bool)]
        for name, arr in (
                ("jaccard", J), ("rank_union", R),
                ("rank_union_0_1", (R + 1.0) / 2.0), ("cosine", C),
                ("combined", S)):
            flat = arr[~np.eye(len(arr), dtype=bool)]
            summary_rows.append({
                "dataset": abbrev, "metric": name,
                "min": float(flat.min()),
                "p25": float(np.percentile(flat, 25)),
                "median": float(np.median(flat)),
                "mean": float(flat.mean()),
                "p75": float(np.percentile(flat, 75)),
                "max": float(flat.max()),
                "negative_offdiag": int((flat < 0).sum()),
                "diagonal": float(np.diag(arr).min()),
                "n_neurons": len(arr)})
        prepared.append({
            "dataset": dataset, "abbrev": abbrev,
            "ordered": ordered, "order_csv": order_csv, "csv": csv,
            "blocks": blocks, "range": [float(off.min()),
                                        float(off.max())],
            "type_counts": {b[0]: b[2] for b in blocks},
            "mean": float(off.mean()), "median": float(np.median(off))})

    left, bottom = M73.heatmap_margins(
        [str(label) for item in prepared
         for label in item["ordered"].columns],
        [str(label) for item in prepared
         for label in item["ordered"].index])
    results = {}
    for item in prepared:
        theme = M73.p04.BRAIN_MESH_HEX[THEME_KEYS[item["abbrev"]]]
        top = M73._blend_linear(theme, M73.JACCARD_RED, 0.2)
        html = M73._heatmap(
            item["ordered"], out,
            f"bodyid_combined_apdn3_cpdn3ae_{item['abbrev']}",
            "Combined similarity (1/3 each)",
            color_scale=((0.0, "#FAFAFA"), (1.0, top)),
            blocks=(item["blocks"], item["blocks"]),
            margin_left=left, margin_bottom=bottom, zmin=0.0, zmax=1.0,
            colorbar_ticks=6,
            title=f"{THEME_KEYS[item['abbrev']]} bodyId combined "
                  "(Jaccard + rank-union + cosine, 1/3 each) — "
                  "APDN3 + s-CPDN3A–E")
        if html.stat().st_size < M73.MIN_HTML_BYTES:
            fail(f"{item['abbrev']}: HTML is under the hollow-page floor")
        text = html.read_text(encoding="utf-8", errors="ignore")
        missing = [t for t in LABELS if t not in text]
        if missing:
            fail(f"{item['abbrev']}: HTML misses labels {missing}")
        results[item["dataset"]] = {
            "html": html, "csv": item["csv"],
            "order_csv": item["order_csv"],
            "shape": list(item["ordered"].shape),
            "range": item["range"], "blocks": item["blocks"],
            "type_counts": item["type_counts"],
            "mean": item["mean"], "median": item["median"]}
        print(f"[307] {item['abbrev']}: {item['ordered'].shape}, "
              f"S mean {item['mean']:.3f} median {item['median']:.3f}, "
              f"range {item['range'][0]:.3f}..{item['range'][1]:.3f}, "
              f"{html.stat().st_size:,} bytes")

    summary = pd.DataFrame(summary_rows)
    if len(summary) != len(VOLUMES) * 5:
        fail(f"summary has {len(summary)} rows")
    summary.to_csv(out / "combined_metric_summary.csv", index=False)
    parameters = {
        "script": "analysis/307_bodyid_combined_apdn3_cpdn3ae.py",
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "raw_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "labels": LABELS,
        "type_axis": "APDN3, s-CPDN3A, s-CPDN3B, s-CPDN3C, s-CPDN3D, "
                     "s-CPDN3E (six blocks)",
        "clustering": "average linkage on 1 - S within each type block",
        "ramp": "#FAFAFA (RGB 250,250,250) -> 80% dataset theme + 20% "
                "Jaccard red, fixed 0..1",
        "colorbar": {"zmin": 0.0, "zmax": 1.0, "tick_step": 0.2,
                     "ticks": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]},
        "canvas_margins": {"left": left, "bottom": bottom},
        "datasets": {
            abbrev: {
                "raw_dataset": dataset,
                "n_neurons": results[dataset]["shape"][0],
                "type_counts": results[dataset]["type_counts"],
                "range": results[dataset]["range"],
                "offdiag_mean": results[dataset]["mean"],
                "offdiag_median": results[dataset]["median"]}
            for dataset, _safe, abbrev in VOLUMES},
    }
    (out / "combined_parameters.json").write_text(
        json.dumps(parameters, indent=2) + "\n", encoding="utf-8")

    readme = [
        "# BodyId-level combined connectivity similarity — APDN3 + "
        "s-CPDN3A–E",
        "",
        "One page per volume: the six DN3 labels (APDN3, s-CPDN3A, s-CPDN3B, "
        "s-CPDN3C, s-CPDN3D, s-CPDN3E) in one bodyId × bodyId matrix, "
        "scored by the combined connectivity similarity",
        "",
        "    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "",
        "Jaccard and cosine are on [0, 1]; rank_union is the raw signed "
        "Spearman on [−1, 1], mapped to [0, 1] by (R + 1) / 2. The three "
        "components come from the live 21-type profiling run — the same "
        "bodyId matrices the Jaccard pages use — and S is computed per "
        "bodyId pair before any averaging.",
        "",
        "| dataset | page | neurons | S mean (off-diagonal) | S range "
        "(off-diagonal) |",
        "|---|---|---:|---:|---|",
    ]
    for dataset, _safe, abbrev in VOLUMES:
        info = results[dataset]
        readme.append(
            f"| {dataset} | `{info['html'].name}` | {info['shape'][0]} | "
            f"{info['mean']:.3f} | {info['range'][0]:.3f} … "
            f"{info['range'][1]:.3f} |")
    readme += [
        "",
        "Type blocks run APDN3 → s-CPDN3E; bodyIds are clustered **within "
        "each type block** by average linkage on 1 − S, so blocks are "
        "contiguous and the dotted frames enclose each type's diagonal "
        "sub-matrix. The y-axis is reversed (APDN3 at the top), the label "
        "button collapses the six type labels, the colorbar runs 0 … 1 with "
        "0.2 steps, and the ramp is #FAFAFA (RGB 250,250,250) → the dataset "
        "blended top (80% theme + 20% Jaccard red) on a fixed 0–1 domain. "
        "One margin pair is shared by the three pages.",
        "",
        "Files per volume: `<VOL>_bodyid_combined_ordered.csv` (matrix), "
        "`<VOL>_bodyid_order.csv` (axis order). "
        "`combined_metric_summary.csv` lists component and combined "
        "distributions (off-diagonal min/max, diagonal separately); "
        "`combined_parameters.json` records the source run, counts, ramp "
        "and colorbar.",
        "",
        "BANC connectivity is reference only. This is an intra-dataset "
        "matrix, not a cross-dataset comparison.",
        "",
    ]
    (out / "README.md").write_text("\n".join(readme), encoding="utf-8")

    record = be.new_record("type_mapper-bodyid-combined-apdn3-cpdn3ae")
    manifest = {
        "script": "analysis/307_bodyid_combined_apdn3_cpdn3ae.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "formula": "S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "raw_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "labels": LABELS,
        "clustering": "average linkage on 1 - S within each type block",
        "ramp": "#FAFAFA -> dataset blended top, fixed 0..1",
        "colorbar": {"zmin": 0.0, "zmax": 1.0, "tick_step": 0.2,
                     "ticks": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]},
        "datasets": {
            abbrev: {
                "raw_dataset": dataset,
                "shape": results[dataset]["shape"],
                "type_counts": results[dataset]["type_counts"],
                "range": results[dataset]["range"],
                "offdiag_mean": results[dataset]["mean"],
                "offdiag_median": results[dataset]["median"],
                "outputs": {
                    "html": str(results[dataset]["html"]
                                .relative_to(be.PROJECT)),
                    "matrix": str(results[dataset]["csv"]
                                  .relative_to(be.PROJECT)),
                    "order": str(results[dataset]["order_csv"]
                                 .relative_to(be.PROJECT))},
            } for dataset, _safe, abbrev in VOLUMES},
        "gates": [
            "the six labels on every volume, each present and contiguous",
            "the three component matrices share one axis order",
            "S symmetric, finite, unit-diagonal, inside [0, 1]",
            "the reordered Jaccard reproduces the profiling matrix",
            "every page above the hollow-page floor and naming every axis",
            "the colorbar is 0..1 in 0.2 steps",
            "five metric summary rows per volume",
        ],
        "caveats": [
            "Intra-dataset only; not a cross-dataset matrix.",
            "Rank-union is mapped to [0, 1] before averaging.",
            "BANC connectivity is reference only.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[307] figures: {out}")
    print(f"[307] record: {record}")
    print("[307] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())