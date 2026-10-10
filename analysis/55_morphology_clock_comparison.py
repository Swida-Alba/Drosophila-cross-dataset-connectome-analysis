#!/usr/bin/env python
"""55 — drive the Similarity > Morphology > Comparison backend over the
settled clock populations of all three volumes, intra- and inter-dataset,
with the settled-type label mapping as the row vocabulary.

Question
    How similar are the clock neurons' SHAPES within each dataset (settled
    label to label, 21 x 21 per volume) and across datasets (every clock
    neuron of one volume scored against every clock neuron of another, in
    the target's render space, against a seeded null)?

How
    Two headless backends behind UI > Similarity > Morphology > Comparison:
    intra-dataset, `MorphologyProfileComparer` once per volume with the
    label map as `custom_mapping_file` (rows = the 21 settled labels, each
    holding that volume's members; forces aggregation 'custom'); inter-
    dataset, ONE `CrossDatasetMorphComparer` run over all three volumes —
    the UI's own 3-dataset dispatch — with the 685 bodyIds as the query
    (bodyId tokens resolve dataset-locally, so each volume contributes
    exactly its own settled population) and `visualize=False` (the matrices
    are the deliverable; scenes belong to the visualization scripts).
    Method is `vector_v2` everywhere — the Find-Similar space, the only
    scorer defined cross-dataset; NBLAST is intra-only and is not run.
    The bodyId-level matrix is the scored primitive, so this script ALSO
    derives the label-aligned view: per ordered pair, the mean vector_v2
    score over the label map's member pairs, written beside the backend's
    own outputs as `derived_label_level/` and marked derived.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` —
        the 685-neuron settled label map (`53`); its member sets are
        re-gated against the three source tables through `54`'s gate.
    DROCAT's skeleton/vector caches (`cache/<ds>/{skeletons,morphology,
    find_similar}`); cache misses fetch online and persist.

Outputs
    `data/profiling_and_comparison/<intra run folders>/` — one per volume:
        `group_level/group_similarity_vector_v2.csv` (21 x 21),
        `bodyid_level/bodyid_similarity_vector_v2.csv`, `members.csv`,
        `user_warning_notes.txt`, `report.html`, `parameters.json`.
    `data/profiling_and_comparison/<cross run folder>/` — `overview.csv`
        (queried type x ordered pair: best target cell + null p95),
        `members_summary.csv`, per ordered pair
        `<ABBREV>_to_<ABBREV>/results/{morph_type_matrix.csv,
        morph_bodyid_matrix.csv, morph_bodyid_scores.csv,
        null_baseline.json}`, `derived_label_level/` (this script's
        label-mean matrices), `report.html`, `parameters.json`.
    `records/<date>_type_mapper-morphology-clock-comparison-<stamp>/` —
        `run_manifest.json`, `provenance.json`.

Gates — refuse rather than run / publish
    `54`'s label-map gate (member sets reproduce 242/245/198, 685 unique);
    every intra run resolves at the custom level with 21 label rows and
    per-group compared counts equal to the map (a `no vector` member
    refuses — a NaN cell would silently understate the matrix); BANC's
    intra run carries the documented provisional-scores warning; the cross
    run writes all SIX ordered pairs with a null baseline each, and
    `members_summary.csv` re-measures 242/245/198.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()
from morphology_comparison import MorphologyProfileComparer  # noqa: E402
from comparison.morph_cross_dataset import CrossDatasetMorphComparer  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: The settled populations, the 21 labels, the map path and the member-set
#: gate are `54`'s — one gate, two consumers, no forked vocabulary.
p54 = _load("cmp54_for55", "54_connectivity_clock_comparison.py")

OUT_DIR = be.PROJECT / "data" / "profiling_and_comparison"
ABBREV = {"male-cns:v1.0": "MCNS", "flywire_FAFB_v783": "FAFB",
          "banc_v888": "BANCv888"}
METHOD = "vector_v2"

INTRA_GLOBS = ["parameters.json", "README.txt", "members.csv",
               "user_warning_notes.txt", "group_level/*.csv",
               "bodyid_level/*.csv"]
CROSS_GLOBS = ["parameters.json", "README.txt", "overview.csv",
               "members_summary.csv", "*_to_*/results/*.csv",
               "derived_label_level/*.csv"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def core_inventory(run: Path, globs) -> dict:
    files = {}
    for pattern in globs:
        for path in sorted(run.glob(pattern)):
            if path.is_file():
                files[str(path.relative_to(run))] = {
                    "bytes": path.stat().st_size, "sha256": sha256(path)}
    return files


def fail_at(run: Path, msg: str):
    raise SystemExit(f"[GATE FAIL] {msg} (run folder: {run})")


def run_intra(ds: str, per_ds: dict) -> Path:
    n = sum(len(v) for v in per_ds[ds].values())
    print(f"[55] intra-dataset morphology: {ds} ({n} neurons, custom groups)")
    comparer = MorphologyProfileComparer(
        dataset=ds, custom_mapping_file=str(p54.LABEL_MAP), method=METHOD,
        max_members_per_type=50, max_total_neurons=300,
        generate_heatmaps=True, use_cache=True, verbose=True,
        output_dir=str(OUT_DIR))
    result = comparer.run()
    run = Path(result["output_folder"])
    if result.get("aggregation_level") != "custom":
        fail_at(run, f"aggregation_level = "
                     f"{result.get('aggregation_level')!r}, expected 'custom'")

    group_csv = run / "group_level" / f"group_similarity_{METHOD}.csv"
    if not group_csv.is_file():
        fail_at(run, f"missing {group_csv.name}")
    frame = pd.read_csv(group_csv, index_col=0)
    if sorted(frame.index) != sorted(p54.CLOCK_TYPES) or \
            sorted(frame.columns) != sorted(p54.CLOCK_TYPES):
        fail_at(run, f"{group_csv.name}: axes are not the 21 labels")

    members = pd.read_csv(run / "members.csv", dtype={"bodyId": str})
    bad = members[members["status"] != "compared"]
    if len(bad):
        fail_at(run, f"{len(bad)} members are not 'compared' "
                     f"({bad['status'].value_counts().to_dict()}) — a NaN cell "
                     "would understate the matrix")
    got = members["row"].value_counts()
    for label in p54.CLOCK_TYPES:
        if int(got.get(label, 0)) != len(per_ds[ds][label]):
            fail_at(run, f"members.csv: {label} compared "
                         f"{int(got.get(label, 0))}, map says "
                         f"{len(per_ds[ds][label])}")
    print(f"[55] {ds}: 21 x 21 group matrix, "
          f"{len(members)} members all compared")

    if ds == "banc_v888":
        notes = run / "user_warning_notes.txt"
        if not notes.is_file() or "provisional" not in notes.read_text(
                encoding="utf-8"):
            fail_at(run, "the BANC run does not carry the documented "
                         "provisional-scores warning")
        print("[55] BANC provisional-scores warning present")
    return run


def label_of(axis_label: str) -> int:
    """A tree-legend axis label (`{bodyId}_{instance}` or
    `{bodyId}_{type}_{L|R}`) -> the bodyId that heads it."""
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return int(head)


def derive_label_matrices(run: Path, per_ds: dict) -> dict:
    """Per ordered pair: the backend's bodyId matrix averaged over the label
    map's member pairs. Written to `derived_label_level/` — this script's
    view, never citable as the backend's own output."""
    body_to_label = {int(b): lab
                     for ds in p54.DATASETS
                     for lab, ids in per_ds[ds].items() for b in ids}
    derived = run / "derived_label_level"
    derived.mkdir(parents=True, exist_ok=True)
    out = {}
    for pair_dir in sorted(p for p in run.iterdir()
                           if p.is_dir() and "_to_" in p.name):
        matrix_csv = pair_dir / "results" / "morph_bodyid_matrix.csv"
        if not matrix_csv.is_file():
            fail_at(run, f"missing {matrix_csv}")
        frame = pd.read_csv(matrix_csv, index_col=0)
        try:
            rows = [body_to_label[label_of(ix)] for ix in frame.index]
            cols = [body_to_label[label_of(ix)] for ix in frame.columns]
        except ValueError as exc:
            fail_at(run, f"{pair_dir.name}: {exc}")
        wide = pd.DataFrame(frame.to_numpy(), index=rows, columns=cols)
        mean = wide.groupby(level=0).mean().T.groupby(level=0).mean().T
        mean = mean.reindex(index=p54.CLOCK_TYPES, columns=p54.CLOCK_TYPES)
        dest = derived / f"{pair_dir.name}_label_mean_{METHOD}.csv"
        mean.to_csv(dest, index_label="settled_label")
        covered = int(mean.notna().to_numpy().sum())
        out[pair_dir.name] = {
            "csv": str(dest.relative_to(run)), "cells": covered, "of": 21 * 21,
            "note": "derived by analysis/55: mean vector_v2 over the label "
                    "map's member pairs of the backend's bodyId matrix",
        }
        print(f"[55] derived {pair_dir.name}: {covered}/441 label cells "
              "carry member pairs")
    return out


def run_cross(per_ds: dict) -> Path:
    query = sorted({int(b) for ds in p54.DATASETS
                    for ids in per_ds[ds].values() for b in ids})
    n_pairs = len(p54.DATASETS) * (len(p54.DATASETS) - 1)
    print(f"[55] cross-dataset morphology: {p54.DATASETS}, "
          f"{len(query)} queried bodyIds, {n_pairs} ordered pairs, "
          "null_k=200, visualize=False")
    comparer = CrossDatasetMorphComparer(
        datasets=list(p54.DATASETS), query=query,
        max_members_per_type=50, null_k=200,
        visualize=False, generate_heatmaps=True,
        fetch_online=True, use_cache=True, verbose=True,
        output_dir=str(OUT_DIR))
    result = comparer.run()
    run = Path(result["output_folder"])

    expected = {f"{ABBREV[a]}_to_{ABBREV[b]}"
                for a in p54.DATASETS for b in p54.DATASETS if a != b}
    seen = {p.name for p in run.iterdir() if p.is_dir() and "_to_" in p.name}
    if seen != expected:
        fail_at(run, f"pair folders {sorted(seen)} != {sorted(expected)}")
    for pair in sorted(seen):
        for name in ("morph_bodyid_matrix.csv", "morph_type_matrix.csv",
                     "null_baseline.json"):
            if not (run / pair / "results" / name).is_file():
                fail_at(run, f"{pair}/results missing {name}")

    summary = pd.read_csv(run / "members_summary.csv")
    totals = {c: int(summary[c].sum()) for c in summary.columns
              if c != "queried_type"}
    want = {ABBREV[ds]: sum(len(v) for v in per_ds[ds].values())
            for ds in p54.DATASETS}
    if totals != want:
        fail_at(run, f"members_summary totals {totals} != {want}")
    print(f"[55] cross run: {len(seen)} ordered pairs, compared totals {totals}")
    return run


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685",
                    help="citable name for this pass (record)")
    ap.add_argument("--phase", choices=["intra", "cross", "both"],
                    default="both")
    args = ap.parse_args()

    print(f"[55] morphology clock comparison — {datetime.now():%Y-%m-%d %H:%M:%S}")
    # (the gate's '[54]'-prefixed lines are the shared gate module speaking)
    _, per_ds = p54.gate_label_map()

    intra_runs, cross_run = {}, None
    if args.phase in ("intra", "both"):
        for ds in p54.DATASETS:
            intra_runs[ds] = run_intra(ds, per_ds)
    if args.phase in ("cross", "both"):
        cross_run = run_cross(per_ds)
        derived = derive_label_matrices(cross_run, per_ds)

    # ---- record ----------------------------------------------------------
    record = be.new_record(
        f"{be.PRODUCER}-morphology-clock-comparison-{args.stamp}")
    population = {ds: sum(len(v) for v in per_ds[ds].values())
                  for ds in p54.DATASETS}
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/55_morphology_clock_comparison.py",
        "backends": [
            "morphology_comparison.MorphologyProfileComparer.run() "
            "(UI > Similarity > Morphology > Comparison, one dataset)",
            "comparison.morph_cross_dataset.CrossDatasetMorphComparer.run() "
            "(UI > Similarity > Morphology > Comparison, 3 datasets)",
        ],
        "deliverable_dir": str(OUT_DIR.relative_to(be.PROJECT)),
        "method": METHOD,
        "label_map": {
            "path": str(p54.LABEL_MAP.relative_to(be.PROJECT)),
            "bytes": p54.LABEL_MAP.stat().st_size,
            "sha256": sha256(p54.LABEL_MAP),
            "population": population,
        },
        "intra": {ds: {
            "run_folder": str(run.relative_to(be.PROJECT)),
            "group_matrix": f"group_level/group_similarity_{METHOD}.csv "
                            "(21 x 21 settled labels)",
            "members": population[ds],
            "files": core_inventory(run, INTRA_GLOBS),
        } for ds, run in intra_runs.items()},
        "cross": (None if cross_run is None else {
            "run_folder": str(cross_run.relative_to(be.PROJECT)),
            "null_k": 200, "visualize": False,
            "queried_bodyids": population,
            "derived_label_level": derived,
            "files": core_inventory(cross_run, CROSS_GLOBS),
        }),
        "gates": ["label map re-pivots to its 3 sources (54's gate)",
                  "intra runs resolve at the custom level, 21 label rows",
                  "intra members.csv compared counts equal the map per label",
                  "BANC intra run carries the provisional-scores warning",
                  "cross run writes all 6 ordered pairs, null baseline each",
                  "members_summary.csv re-measures 242/245/198"],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[55] record: {record}")
    print("[55] ALL GATES GREEN")


if __name__ == "__main__":
    main()
