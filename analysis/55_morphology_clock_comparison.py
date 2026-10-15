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
    Method is `vector_v2` for the cross run (the Find-Similar space is the only
    scorer defined cross-dataset) and `--method` selects the intra ones:
    `vector_v2` (default), `nblast`, or `both`. NBLAST is intra-dataset by
    design (`morphology_comparison.py:17-22`), so a `--method nblast` pass adds
    three intra folders and no cross folder; the two methods therefore live in
    SEPARATE folders sharing one name prefix, and a consumer must discover the
    method per folder (`analysis/58` does) rather than take the newest folder
    and assume it holds the method it wants. Cost, measured 2026-10-13 on the
    685-neuron population: NBLAST scores every pair twice at ~4.4 ms/pair, so
    the three volumes are ~6 min of scoring (245/242/198 neurons), and the
    backend's own 30-neuron cost warning (`NBLAST_WARN_NEURONS`) fires by
    design at these sizes.
    The bodyId level is INTRINSIC to both backends — the bodyId x bodyId
    matrix is the scored primitive they aggregate from — so every level of
    this deliverable already carries per-neuron data: intra
    `bodyid_level/bodyid_similarity_{method}.csv` (N x N per volume), cross
    `<SRC>_to_<TGT>/results/morph_bodyid_matrix.csv` + `morph_bodyid_scores.csv`
    (per ordered pair). The script additionally derives the label-aligned
    view: per ordered pair, the mean vector_v2 score over the label map's
    member pairs, written beside the backend's own outputs as
    `derived_label_level/` and marked derived.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` —
        the 685-neuron settled label map (`53`); its member sets are
        re-gated against the three source tables through `54`'s gate.
    DROCAT's skeleton/vector caches (`cache/<ds>/{skeletons,morphology,
    find_similar}`); cache misses fetch online and persist.

Outputs
    `data/profiling_and_comparison/<intra run folders>/` — one per volume:
        `group_level/group_similarity_vector_v2.csv` (21 x 21),
        `bodyid_level/bodyid_similarity_vector_v2.csv` (N x N),
        `members.csv`, `user_warning_notes.txt`, `report.html`,
        `parameters.json`.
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
    refuses — a NaN cell would silently understate the matrix); every
    intra `bodyid_similarity_*.csv` is square over exactly that volume's
    settled members (245/242/198); BANC's intra run carries the documented
    provisional-scores warning; the cross run writes all SIX ordered pairs
    with a null baseline each and bodyId matrices of exactly
    |source| x |target| settled members; `members_summary.csv`
    re-measures 242/245/198.

`--verify-only`
    Re-gates the newest existing run folders without re-running anything:
    the morphology deliverable carried bodyId-level data from its first
    pass, so the user's "include the bodyId-level data" round adds the
    explicit per-neuron gates and re-certifies the live folders instead of
    paying a re-run for numbers that do not change.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np  # noqa: E402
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
#: the intra comparer's own run-folder prefix spells BANC without the version
GLOB_ABBREV = {"male-cns:v1.0": "MCNS", "flywire_FAFB_v783": "FAFB",
               "banc_v888": "BANC"}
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


def bodyid_of(axis_label: str) -> int:
    """A tree-legend axis label (`{bodyId}_{instance}` or
    `{bodyId}_{type}_{L|R}`) -> the bodyId that heads it."""
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return int(head)


def gate_intra(run: Path, ds: str, per_ds: dict, method: str = METHOD) -> dict:
    """Every intra gate, including the per-neuron level. Returns facts for
    the manifest."""
    group_csv = run / "group_level" / f"group_similarity_{method}.csv"
    if not group_csv.is_file():
        fail_at(run, f"missing {group_csv.name}")
    frame = pd.read_csv(group_csv, index_col=0)
    if sorted(frame.index) != sorted(p54.CLOCK_TYPES) or \
            sorted(frame.columns) != sorted(p54.CLOCK_TYPES):
        fail_at(run, f"{group_csv.name}: axes are not the 21 labels")

    members = pd.read_csv(run / "members.csv", dtype={"bodyId": str})
    if "label" not in members.columns:
        fail_at(run, "members.csv has no 'label' column — the label mapper "
                     "did not reach the member table")
    label_by_id = {b: lab for lab, ids in per_ds[ds].items() for b in ids}
    got = dict(zip(members["bodyId"], members["label"].fillna("")))
    wrong = [b for b, lab in label_by_id.items() if got.get(b) != lab]
    if wrong:
        fail_at(run, f"members.csv 'label' disagrees with the preset for "
                     f"{len(wrong)} members (e.g. {wrong[:3]})")
    bad = members[members["status"] != "compared"]
    if len(bad):
        fail_at(run, f"{len(bad)} members are not 'compared' "
                     f"({bad['status'].value_counts().to_dict()}) — a NaN cell "
                     "would understate the matrix")
    got_rows = members["row"].value_counts()
    for label in p54.CLOCK_TYPES:
        if int(got_rows.get(label, 0)) != len(per_ds[ds][label]):
            fail_at(run, f"members.csv: {label} compared "
                         f"{int(got_rows.get(label, 0))}, map says "
                         f"{len(per_ds[ds][label])}")

    body_csv = run / "bodyid_level" / f"bodyid_similarity_{method}.csv"
    if not body_csv.is_file():
        fail_at(run, f"missing {body_csv.name} — the per-neuron level is "
                     "part of this deliverable")
    body = pd.read_csv(body_csv, index_col=0)
    want_ids = {int(b) for ids in per_ds[ds].values() for b in ids}
    # native type per member (members.csv 'type' column); the landed format
    # drops the parenthetical when label == native, so FAFB (labels ARE the
    # native types) legitimately formats ZERO axes — expect the exact set
    native_by_id = dict(zip(members["bodyId"], members["type"].fillna("")))
    formatted_ids = _gate_label_axes(body, members, body_csv.name, run)
    want_formatted = {int(b) for b in label_by_id
                      if native_by_id.get(b, "") != label_by_id[b]}
    if formatted_ids != want_formatted:
        fail_at(run, f"{body_csv.name}: {len(formatted_ids)} axes carry the "
                     "{{bodyId}}_{{label}}({{native}}) format, expected "
                     f"exactly {len(want_formatted)}")
    try:
        heads = {bodyid_of(ix) for ix in body.index}
        cols = {bodyid_of(ix) for ix in body.columns}
    except ValueError as exc:
        fail_at(run, f"{body_csv.name}: {exc}")
    if heads != want_ids or cols != want_ids:
        fail_at(run, f"{body_csv.name}: axes are not exactly the settled "
                     f"members ({len(heads)} row ids / {len(cols)} col ids "
                     f"vs {len(want_ids)})")
    if sorted(body.index) != sorted(body.columns):
        fail_at(run, f"{body_csv.name}: axes not aligned")
    if ds == "banc_v888":
        notes = run / "user_warning_notes.txt"
        if not notes.is_file() or "provisional" not in notes.read_text(
                encoding="utf-8"):
            fail_at(run, "the BANC run does not carry the documented "
                         "provisional-scores warning")
    return {"group_matrix": f"group_level/group_similarity_{method}.csv "
                            "(21 x 21 settled labels)",
            "bodyid_matrix": f"{body_csv.name} "
                             f"({len(body.index)} x {len(body.columns)}, "
                             f"settled members; {len(formatted_ids)} axes in "
                             "the {bodyId}_{label}({native}) format)",
            "members": int(len(members)),
            "files": core_inventory(run, INTRA_GLOBS)}


def _gate_label_axes(body, members, name: str, run: Path) -> set:
    """Axes must read {bodyId}_{label}({native}) when label != native and
    {bodyId}_{label}[_{L|R}] when they agree. Returns the formatted ids."""
    label = dict(zip(members["bodyId"], members["label"].fillna("")))
    formatted = set()
    for ix in list(body.index) + list(body.columns):
        head = bodyid_of(ix)
        b = str(head)
        rest = str(ix).split("_", 1)[1] if "_" in str(ix) else ""
        want = label.get(b, "")
        if "(" in rest:
            if rest.split("(", 1)[0] != want:
                fail_at(run, f"{name}: axis {ix!r} label part != preset "
                             f"label {want!r}")
            formatted.add(head)
        elif rest == want or rest.startswith(want + "_"):
            pass  # label == native: the parenthetical is dropped by design
        else:
            fail_at(run, f"{name}: axis {ix!r} carries neither the label "
                         f"format nor the label==native legacy form")
    return formatted


def run_intra(ds: str, per_ds: dict, method: str = METHOD) -> tuple[Path, dict]:
    n = sum(len(v) for v in per_ds[ds].values())
    print(f"[55] intra-dataset morphology: {ds} ({n} neurons, custom groups, "
          f"method {method})")
    comparer = MorphologyProfileComparer(
        dataset=ds, custom_mapping_file=str(p54.LABEL_MAP), method=method,
        label_mapping_file=str(p54.LABEL_MAP),
        max_members_per_type=50, max_total_neurons=300,
        generate_heatmaps=True, use_cache=True, verbose=True,
        output_dir=str(OUT_DIR))
    result = comparer.run()
    run = Path(result["output_folder"])
    if result.get("aggregation_level") != "custom":
        fail_at(run, f"aggregation_level = "
                     f"{result.get('aggregation_level')!r}, expected 'custom'")
    facts = gate_intra(run, ds, per_ds, method)
    facts["method"] = method
    print(f"[55] {ds}: 21 x 21 group matrix + {facts['members']} members "
          "all compared, bodyId matrix over the settled members")
    if ds == "banc_v888":
        print("[55] BANC provisional-scores warning present")
    return run, facts


def gate_cross(run: Path, per_ds: dict, derived: dict | None = None) -> dict:
    expected = {f"{ABBREV[a]}_to_{ABBREV[b]}"
                for a in p54.DATASETS for b in p54.DATASETS if a != b}
    seen = {p.name for p in run.iterdir() if p.is_dir() and "_to_" in p.name}
    if seen != expected:
        fail_at(run, f"pair folders {sorted(seen)} != {sorted(expected)}")
    by_abbrev = {v: k for k, v in ABBREV.items()}
    label_by_ds = {ds: {int(b): lab for lab, ids in per_ds[ds].items()
                        for b in ids} for ds in p54.DATASETS}
    for pair in sorted(seen):
        src, tgt = pair.split("_to_")
        for name in ("morph_type_matrix.csv", "null_baseline.json"):
            if not (run / pair / "results" / name).is_file():
                fail_at(run, f"{pair}/results missing {name}")
        body_csv = run / pair / "results" / "morph_bodyid_matrix.csv"
        if not body_csv.is_file():
            fail_at(run, f"{pair}/results missing morph_bodyid_matrix.csv — "
                         "the per-neuron level is part of this deliverable")
        body = pd.read_csv(body_csv, index_col=0)
        src_ids = {int(b) for ids in per_ds[by_abbrev[src]].values()
                   for b in ids}
        tgt_ids = {int(b) for ids in per_ds[by_abbrev[tgt]].values()
                   for b in ids}
        try:
            r = {bodyid_of(ix) for ix in body.index}
            c = {bodyid_of(ix) for ix in body.columns}
        except ValueError as exc:
            fail_at(run, f"{pair}: {exc}")
        if r != src_ids or c != tgt_ids:
            fail_at(run, f"{pair}/morph_bodyid_matrix.csv: axes "
                         f"{len(r)} x {len(c)} are not exactly the settled "
                         f"members {len(src_ids)} x {len(tgt_ids)}")
        # axes carry the settled label: {bodyId}_{label}({native}) when it
        # differs from the native type, the legacy form when they agree
        native_csv = p54.SOURCES[by_abbrev[src]][0]
        src_tbl = pd.read_csv(native_csv, dtype=str, keep_default_na=False)
        native_of = dict(zip(src_tbl["bodyId"].str.strip(),
                             src_tbl["type"].str.strip()))
        formatted_src = set()
        for axis in body.index:
            head = bodyid_of(axis)
            rest = str(axis).split("_", 1)[1] if "_" in str(axis) else ""
            want = label_by_ds[by_abbrev[src]][head]
            if "(" in rest:
                if rest.split("(", 1)[0] != want:
                    fail_at(run, f"{pair}: axis {axis!r} label part != {want!r}")
                formatted_src.add(head)
            elif not (rest == want or rest.startswith(want + "_")):
                fail_at(run, f"{pair}: axis {axis!r} is neither label-formatted "
                             f"nor the label==native legacy form")
        want_formatted = {b for b in src_ids
                          if native_of.get(str(b), "") !=
                          label_by_ds[by_abbrev[src]][b]}
        if formatted_src != want_formatted:
            fail_at(run, f"{pair}: {len(formatted_src)} source axes formatted, "
                         f"expected exactly {len(want_formatted)}")
        # the backend's own label-aligned type matrix, BESIDE the native one,
        # cross-checked against this script's derived label means
        lt_csv = run / pair / "results" / "morph_labeltype_matrix.csv"
        if not lt_csv.is_file():
            fail_at(run, f"{pair}/results missing morph_labeltype_matrix.csv "
                         "— the LabelMapper folding did not run")
        lt = pd.read_csv(lt_csv, index_col=0)
        if sorted(lt.index) != sorted(p54.CLOCK_TYPES) or \
                sorted(lt.columns) != sorted(p54.CLOCK_TYPES):
            fail_at(run, f"{pair}/morph_labeltype_matrix.csv: axes are not "
                         "the 21 labels")
        if derived is not None and pair in derived:
            mine = pd.read_csv(run / derived[pair]["csv"], index_col=0)
            diff = np.nanmax(np.abs(
                lt.to_numpy() - mine.reindex(index=lt.index,
                                             columns=lt.columns).to_numpy()))
            # the backend publishes the labeltype matrix at 4 decimals, the
            # derived means keep full precision — measured max diff 4.98e-5,
            # exactly the half-ulp of the published digit
            if not np.isclose(diff, 0, atol=1e-4):
                fail_at(run, f"{pair}: morph_labeltype_matrix disagrees with "
                             f"the derived label means by {diff:.3g}")

    overview = pd.read_csv(run / "overview.csv")
    if "label" not in overview.columns:
        fail_at(run, "overview.csv has no 'label' column — the LabelMapper "
                     "folding did not reach the overview")
    summary = pd.read_csv(run / "members_summary.csv")
    totals = {c: int(summary[c].sum()) for c in summary.columns
              if c != "queried_type"}
    want = {ABBREV[ds]: sum(len(v) for v in per_ds[ds].values())
            for ds in p54.DATASETS}
    if totals != want:
        fail_at(run, f"members_summary totals {totals} != {want}")
    derived_dir = run / "derived_label_level"
    n_derived = len(sorted(derived_dir.glob("*.csv"))) \
        if derived_dir.is_dir() else 0
    if n_derived != len(expected):
        fail_at(run, f"derived_label_level holds {n_derived} CSVs, "
                     f"expected {len(expected)}")
    print(f"[55] cross gates: {len(seen)} ordered pairs, bodyId matrices "
          f"label-axed, morph_labeltype_matrix == derived means, overview "
          f"label column, derived {n_derived}/6")
    return {"pairs": len(seen), "members_totals": totals,
            "files": core_inventory(run, CROSS_GLOBS)}


def run_cross(per_ds: dict) -> Path:
    query = sorted({int(b) for ds in p54.DATASETS
                    for ids in per_ds[ds].values() for b in ids})
    n_pairs = len(p54.DATASETS) * (len(p54.DATASETS) - 1)
    print(f"[55] cross-dataset morphology: {p54.DATASETS}, "
          f"{len(query)} queried bodyIds, {n_pairs} ordered pairs, "
          "null_k=200, visualize=False")
    comparer = CrossDatasetMorphComparer(
        datasets=list(p54.DATASETS), query=query,
        label_mapping_file=str(p54.LABEL_MAP),
        max_members_per_type=50, null_k=200,
        visualize=False, generate_heatmaps=True,
        fetch_online=True, use_cache=True, verbose=True,
        output_dir=str(OUT_DIR))
    result = comparer.run()
    return Path(result["output_folder"])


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
            rows = [body_to_label[bodyid_of(ix)] for ix in frame.index]
            cols = [body_to_label[bodyid_of(ix)] for ix in frame.columns]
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


def read_derived_facts(run: Path) -> dict:
    """Manifest facts for derived matrices that previous passes wrote."""
    out = {}
    for dest in sorted((run / "derived_label_level").glob("*.csv")):
        frame = pd.read_csv(dest, index_col=0)
        covered = int(frame.notna().to_numpy().sum())
        out[dest.name.replace(f"_label_mean_{METHOD}.csv", "")] = {
            "csv": str(dest.relative_to(run)), "cells": covered, "of": 21 * 21,
            "note": "derived by analysis/55: mean vector_v2 over the label "
                    "map's member pairs of the backend's bodyId matrix",
        }
    return out


def newest_method(abbrev: str, method: str) -> Path:
    """Newest intra folder of this volume that actually carries `method`.

    The intra folders are per run, not per method, so a second method (the
    NBLAST pass) lands beside the vector one; a consumer that takes the newest
    folder by name would look for a file the folder never wrote.
    """
    for run in sorted(OUT_DIR.glob(f"morphology_comparison_{abbrev}_*"),
                      reverse=True):
        if (run / "bodyid_level" / f"bodyid_similarity_{method}.csv").is_file():
            return run
    raise SystemExit(f"[GATE FAIL] no morphology_comparison_{abbrev}_* folder "
                     f"carries method {method}")


def newest(pattern: str) -> Path:
    runs = sorted(OUT_DIR.glob(pattern))
    if not runs:
        raise SystemExit(f"[GATE FAIL] --verify-only: no {pattern} folder "
                         f"under {OUT_DIR}")
    return runs[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685",
                    help="citable name for this pass (record)")
    ap.add_argument("--phase", choices=["intra", "cross", "both"],
                    default="both")
    ap.add_argument("--method", default="vector_v2",
                    choices=["vector_v2", "nblast", "both"],
                    help="intra methods to run; the cross backend scores "
                         "vector_v2 only (NBLAST is intra-dataset by design, "
                         "morphology_comparison.py:17-22)")
    ap.add_argument("--verify-only", action="store_true",
                    help="re-gate the newest existing run folders without "
                         "re-running (numbers do not change)")
    args = ap.parse_args()

    print(f"[55] morphology clock comparison — {datetime.now():%Y-%m-%d %H:%M:%S}")
    # (the gate's '[54]'-prefixed lines are the shared gate module speaking)
    _, per_ds = p54.gate_label_map()

    intra_methods = (["vector_v2", "nblast"] if args.method == "both"
                     else [args.method])
    if args.phase == "cross" and intra_methods != [METHOD]:
        raise SystemExit("[GATE FAIL] --method applies to the intra phase only")
    intra_runs, intra_facts = {}, {}
    cross_run, cross_facts, derived = None, None, None
    multi = len(intra_methods) > 1
    if args.verify_only:
        for ds in p54.DATASETS:
            for method in intra_methods:
                key = f"{ds}|{method}" if multi else ds
                run = newest_method(GLOB_ABBREV[ds], method)
                intra_runs[key] = {"dataset": ds, "method": method, "run": run}
        cross_run = newest("morph_cross_*")
        print(f"[55] verify-only: "
              f"{sorted(v['run'].name for v in intra_runs.values())} "
              f"+ {cross_run.name}")
        for key, v in intra_runs.items():
            intra_facts[key] = gate_intra(v["run"], v["dataset"], per_ds,
                                          v["method"])
            print(f"[55] intra gates green ({v['method']}): {v['run'].name}")
        derived = read_derived_facts(cross_run)
        cross_facts = gate_cross(cross_run, per_ds, derived)
    else:
        if args.phase in ("intra", "both"):
            for ds in p54.DATASETS:
                for method in intra_methods:
                    key = f"{ds}|{method}" if multi else ds
                    run, facts = run_intra(ds, per_ds, method)
                    intra_runs[key] = {"dataset": ds, "method": method,
                                       "run": run}
                    intra_facts[key] = facts
        if args.phase in ("cross", "both"):
            cross_run = run_cross(per_ds)
            derived = derive_label_matrices(cross_run, per_ds)
            cross_facts = gate_cross(cross_run, per_ds, derived)

    # ---- record ----------------------------------------------------------
    record = be.new_record(
        f"{be.PRODUCER}-morphology-clock-comparison-{args.stamp}")
    population = {ds: sum(len(v) for v in per_ds[ds].values())
                  for ds in p54.DATASETS}
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/55_morphology_clock_comparison.py",
        "verify_only": bool(args.verify_only),
        "backends": [
            "morphology_comparison.MorphologyProfileComparer.run() "
            "(UI > Similarity > Morphology > Comparison, one dataset)",
            "comparison.morph_cross_dataset.CrossDatasetMorphComparer.run() "
            "(UI > Similarity > Morphology > Comparison, 3 datasets)",
        ],
        "deliverable_dir": str(OUT_DIR.relative_to(be.PROJECT)),
        "methods_intra": intra_methods,
        "method_cross": METHOD if cross_run is not None else None,
        "method": METHOD,
        "label_map": {
            "path": str(p54.LABEL_MAP.relative_to(be.PROJECT)),
            "bytes": p54.LABEL_MAP.stat().st_size,
            "sha256": sha256(p54.LABEL_MAP),
            "population": population,
        },
        "intra": {key: {
            "dataset": v["dataset"], "method": v["method"],
            "run_folder": str(v["run"].relative_to(be.PROJECT)),
            **intra_facts[key],
        } for key, v in intra_runs.items()},
        "cross": (None if cross_run is None else {
            "run_folder": str(cross_run.relative_to(be.PROJECT)),
            "null_k": 200, "visualize": False,
            "queried_bodyids": population,
            "derived_label_level": derived or read_derived_facts(cross_run),
            **cross_facts,
        }),
        "gates": ["label map re-pivots to its 3 sources (54's gate)",
                  "intra runs resolve at the custom level, 21 label rows",
                  "intra members.csv 'label' column equals the preset per "
                  "bodyId; compared counts equal the map per label",
                  "intra bodyId matrices square over the settled members, "
                  "axes in the {bodyId}_{label}({native}) format",
                  "BANC intra run carries the provisional-scores warning",
                  "cross run writes all 6 ordered pairs, null baseline each",
                  "cross bodyId matrices |source| x |target| settled members, "
                  "label-axed",
                  "morph_labeltype_matrix.csv per pair (21 labels) equals the "
                  "derived label means",
                  "overview.csv carries the 'label' column",
                  "members_summary.csv re-measures 245/242/198"],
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
