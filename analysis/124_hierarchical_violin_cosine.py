#!/usr/bin/env python
"""124 — hierarchical per-group violin with connectivity cosine replacing vector_v2.

Question
    Re-render `floor_scatter_group_violin_hierarchical_seaborn.png` with the
    vector_v2 series replaced by connectivity cosine, keeping the same
    no-sampling hierarchical cuts, Jaccard group values and reference style.

Method
    The jaccard and rank_union rows are the existing
    group_tests_hierarchical_nosample.csv (complete linkage). The new cosine
    row uses the bodyId connectivity cosine matrix and Ward linkage on
    1 - cosine, matching the reference treatment of a cosine affinity; each
    cut is repaired to the two-neuron floor and every violin value is the
    group's within-group Jaccard. The non-DN3 band and the two current-group
    reference lines are unchanged.

Outputs
    data/profiling_and_comparison/figures/floor_scatter/
        floor_scatter_group_violin_hierarchical_seaborn_cosine.png/.svg
        group_tests_hierarchical_nosample_cosine.csv
    records/<date>_type_mapper-hierarchical-violin-cosine/

Gates
    The jaccard/rank_union rows are unchanged; cosine covers every group,
    dataset and k=2..6 / 2..30; every cosine group has at least two neurons;
    the figure is above 50 KB.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import cut_tree, linkage
from scipy.spatial.distance import squareform

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_cosine", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_cosine"] = M73
SPEC.loader.exec_module(M73)
p71 = M73.p71

FLOOR = M73.FIGS / "floor_scatter"
OUT_PNG = FLOOR / "floor_scatter_group_violin_hierarchical_seaborn_cosine.png"
OUT_SVG = FLOOR / "floor_scatter_group_violin_hierarchical_seaborn_cosine.svg"
OUT_CSV = FLOOR / "group_tests_hierarchical_nosample_cosine.csv"


def fail(msg: str):
    raise SystemExit(f"[124 GATE FAIL] {msg}")


def cosine_rows() -> pd.DataFrame:
    maps = p71._side_maps()
    rows = []
    for group in M73.GROUPS:
        store = M73._profiling_store(group, maps)
        for dataset, safe, _abbrev in M73.VOLUMES:
            data = store["data"][dataset]
            info, mats = data["info"], data["mats"]
            J = mats["jaccard"]
            C = pd.read_csv(
                M73.TYPE_RUN / "intra_dataset" / safe / "results"
                / "bodyid_similarity_cosine_overall.csv", index_col=0)
            c_by = {p71._body_id(i): i for i in C.index}
            axes = [c_by.get(item["body_id"]) for item in info]
            if any(axis is None for axis in axes):
                fail(f"{group}/{dataset}: cosine axis missing a bodyId")
            Csub = C.loc[axes, axes].to_numpy(float)
            if not np.isfinite(Csub).all():
                fail(f"{group}/{dataset}: non-finite cosine")
            A = np.clip((Csub + Csub.T) / 2.0, 0.0, 1.0)
            np.fill_diagonal(A, 1.0)
            D = 1.0 - A
            np.fill_diagonal(D, 0.0)
            Z = linkage(squareform(D, checks=False), method="ward")
            for k in p71.K_RANGE[group]:
                ann = cut_tree(Z, n_clusters=k).ravel().astype(int)
                if len(np.unique(ann)) != k:
                    fail(f"{group}/{dataset}/cosine/k={k}: cut returned "
                         f"{len(np.unique(ann))} groups")
                raw_min = int(np.bincount(ann).min())
                ann = M73._repair(ann, J, k)
                stats = p71._partition_stats(J, ann)
                if stats["min_size"] < 2:
                    fail(f"{group}/{dataset}/cosine/k={k}: repair left a "
                         "group under two")
                sizes = json.loads(stats["sizes"])
                for group_index, (size, value) in enumerate(
                        zip(sizes, stats["within"])):
                    rows.append({
                        "group": group, "dataset": dataset,
                        "method": "cosine", "k": k,
                        "group_index": group_index, "n": int(size),
                        "within_jaccard": float(value),
                        "is_min": bool(abs(float(value)
                                           - stats["min_within"]) < 1e-12),
                        "repaired": raw_min < 2,
                    })
    return pd.DataFrame(rows)


def main() -> int:
    base = pd.read_csv(FLOOR / "group_tests_hierarchical_nosample.csv")
    base = base[base["method"].isin(("jaccard", "rank_union"))].copy()
    cos = cosine_rows()
    for method in ("jaccard", "rank_union"):
        part = base[base["method"] == method]
        for group in M73.GROUPS:
            for dataset, _safe, _abbrev in M73.VOLUMES:
                got = set(part[(part.group == group)
                               & (part.dataset == dataset)]["k"])
                want = set(p71.K_RANGE[group])
                if got != want:
                    fail(f"{method}/{group}/{dataset}: k set mismatch")
    for group in M73.GROUPS:
        for dataset, _safe, _abbrev in M73.VOLUMES:
            got = set(cos[(cos.group == group)
                          & (cos.dataset == dataset)]["k"])
            want = set(p71.K_RANGE[group])
            if got != want:
                fail(f"cosine/{group}/{dataset}: k set mismatch")
    table = pd.concat([base, cos], ignore_index=True)
    table.to_csv(OUT_CSV, index=False)

    p71.METHODS["cosine"] = ("cosine", "#33A7B3", "^")
    p71.PLOT_METHODS = ("jaccard", "rank_union", "cosine")
    M73._plot_group_violin_seaborn(
        table, M73._non_dn3_stats(), OUT_PNG, OUT_SVG,
        subtitle="one hierarchical cut per method/k on the full group; "
                 "complete linkage for jaccard/rank_union, Ward on "
                 "1 - connectivity cosine; cosine replaces vector_v2; "
                 "Seaborn KDE, bw_adjust 0.6, cut 0, width normalisation; "
                 "fill alpha 0.35, solid quartiles, marker = group mean",
        current=M73._reference_line_values())
    if OUT_PNG.stat().st_size < 50_000:
        fail("cosine violin PNG is under 50 KB")

    record = be.new_record("type_mapper-hierarchical-violin-cosine")
    manifest = {
        "script": "analysis/124_hierarchical_violin_cosine.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "figure": str(OUT_PNG.relative_to(be.PROJECT)),
        "table": str(OUT_CSV.relative_to(be.PROJECT)),
        "linkage": {"jaccard": "complete", "rank_union": "complete",
                    "cosine": "ward (1 - cosine)"},
        "methods": list(p71.PLOT_METHODS),
        "source": "group_tests_hierarchical_nosample.csv plus the 21-type "
                  "profiling cosine matrix; group values are Jaccard",
        "gates": [
            "jaccard and rank_union rows unchanged from the reference table",
            "cosine covers every group/dataset/k",
            "every cosine group has at least two neurons",
            "figure above 50 KB",
        ],
        "caveats": [
            "Figure-only variant; no new similarity score.",
            "Cosine is hierarchical-cut with Ward on 1 - cosine; changing "
            "the linkage would change the violins.",
            "The per-group y value remains within-group Jaccard.",
        ],
        "outputs": {name: str((FLOOR / name).relative_to(be.PROJECT))
                    for name in (OUT_PNG.name, OUT_SVG.name, OUT_CSV.name)},
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[124] figure: {OUT_PNG}")
    print(f"[124] record: {record}")
    print("[124] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
