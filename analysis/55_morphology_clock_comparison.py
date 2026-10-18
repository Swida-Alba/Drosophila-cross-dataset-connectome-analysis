#!/usr/bin/env python
"""55 — drive the multi-dataset Morphology > Comparison backend over the
settled clock populations of all three volumes, intra- and inter-dataset,
with the settled-type label mapping as the row vocabulary.

Question
    How similar are the clock neurons' SHAPES within each dataset (settled
    label to label, 21 x 21 per volume) and across datasets (every clock
    neuron of one volume scored against every clock neuron of another, in
    the target's render space, against a seeded null)?

How — ONE run, ONE folder (full parity with `54`)
    One headless call to DROCAT's `MultiDatasetMorphComparer.run()` — the
    backend behind UI > Similarity > Morphology > Comparison's
    multi-dataset mode. It writes one folder holding:
      * each volume's intra comparison under `intra_dataset/<VOL>/`, at the
        custom group level, with the method(s) selected by `--method`
        (`vector_v2`, `nblast`, or `both` — both methods share the folder,
        the morphology analogue of the connectivity comparison's metric
        set);
      * all six ordered cross-dataset pairs under `cross_dataset/`
        (vector_v2 only — the cross scorer is the only one defined across
        datasets), with the seeded null baseline per pair;
      * a hub `report.html` linking both halves, a combined
        `parameters.json`, and the per-volume/cross reports.
    The suite resolves the 685 bodyIds ONCE, applies the total cap ONCE,
    and hands the same member set to both phases (`resolved_members` /
    `members_override`), so no volume is compared against a larger pool in
    one half than in the other.
    `55` additionally derives the label-aligned view: per ordered pair, the
    mean vector_v2 score over the label map's member pairs, written inside
    `cross_dataset/derived_label_level/` and marked derived. The backend's
    own type-level comparison is `morph_labeltype_matrix.csv` (LabelMapper
    labels, not native type names); the **inter-dataset comparison** is
    `overview.csv` / `morph_matched_label.csv` — only the SAME label in
    source and target (the labeltype diagonal), the connectivity comparison
    tab's cross-overview shape. The native `morph_type_matrix.csv` remains a
    diagnostic CSV.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` —
        the 685-neuron settled label map (`53`); its member sets are
        re-gated against the three source tables through `54`'s gate.
    DROCAT's skeleton/vector caches (`cache/<ds>/{skeletons,morphology,
    find_similar}`); cache misses fetch online and persist.

Outputs
    `data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_<query>_<stamp>/` —
        `intra_dataset/<VOL>/{group_level,bodyid_level}/*_{method}.csv`,
        `members.csv`, per-volume `report.html`/`parameters.json`;
        `cross_dataset/<SRC>_to_<TGT>/results/{morph_labeltype_matrix,
        morph_matched_label, morph_type_matrix (native diagnostic),
        morph_bodyid_matrix, morph_bodyid_scores.csv, null_baseline.json}`,
        `cross_dataset/{overview.csv,members_summary.csv,report.html}`,
        `cross_dataset/derived_label_level/*.csv`;
        top-level `report.html`, `parameters.json`, `README.txt`,
        `user_warning_notes.txt`.
    `records/<date>_type_mapper-morphology-clock-comparison-<stamp>/` —
        `run_manifest.json`, `provenance.json`.

Gates — refuse rather than run / publish
    `54`'s label-map gate (member sets reproduce 242/245/198, 685 unique);
    the suite resolves each volume to exactly its settled population (no
    total-cap truncation); every intra run is at the custom level with 21
    group rows and every member `compared` for every requested method; every
    intra bodyId matrix is square over exactly that volume's members with the
    `{bodyId}_{label}({native})` axes; BANC's intra run carries the
    provisional-scores warning; the cross run writes all SIX ordered pairs
    with a null baseline each and bodyId matrices of exactly
    |source| x |target| settled members; every `morph_labeltype_matrix.csv`
    equals this script's independently derived label means at the published
    4-decimal precision; the report's Type-level cards link that matrix (not
    the native one); `overview.csv` is the 21-label x 6-pair matched-label
    matrix (same label in source and target only) and equals each pair's
    labeltype diagonal; each `morph_matched_label.csv` carries the same rows;
    `members_summary.csv` re-measures 242/245/198; the top-level
    `parameters.json` states the one shared population and `report.html`
    links both halves.

`--verify-only`
    Re-gates the newest suite folder without re-running anything. The
    numbers do not change on a rerun (the 2026-10-13 generation reproduced
    every score), so a certification pass can skip the expensive scoring.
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
from comparison.morph_multi_dataset import MultiDatasetMorphComparer  # noqa: E402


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
#: the suite's run-folder prefix for this exact three-volume population
SUITE_PATTERN = "morphology_comparison_MCNS_FAFB_BANCv888_*"
METHOD = "vector_v2"  # the cross method; intra methods come from --method

INTRA_GLOBS = ["parameters.json", "README.txt", "members.csv",
               "user_warning_notes.txt", "group_level/*.csv",
               "bodyid_level/*.csv"]
CROSS_GLOBS = ["parameters.json", "README.txt", "overview.csv",
               "members_summary.csv", "*_to_*/results/*.csv",
               "derived_label_level/*.csv"]
TOP_GLOBS = ["parameters.json", "README.txt", "report.html",
             "user_warning_notes.txt"]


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


def gate_intra(run: Path, ds: str, per_ds: dict, methods) -> dict:
    """Every intra gate, including the per-neuron level."""
    facts: dict = {"methods": list(methods), "group_matrix": {},
                   "bodyid_matrix": {}}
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
                     f"({bad['status'].value_counts().to_dict()}) — a NaN "
                     "cell would understate the matrix")
    got_rows = members["row"].value_counts()
    for label in p54.CLOCK_TYPES:
        if int(got_rows.get(label, 0)) != len(per_ds[ds][label]):
            fail_at(run, f"members.csv: {label} compared "
                         f"{int(got_rows.get(label, 0))}, map says "
                         f"{len(per_ds[ds][label])}")

    native_by_id = dict(zip(members["bodyId"], members["type"].fillna("")))
    want_ids = {int(b) for ids in per_ds[ds].values() for b in ids}
    for method in methods:
        group_csv = run / "group_level" / f"group_similarity_{method}.csv"
        if not group_csv.is_file():
            fail_at(run, f"missing {group_csv.name}")
        frame = pd.read_csv(group_csv, index_col=0)
        if sorted(frame.index) != sorted(p54.CLOCK_TYPES) or \
                sorted(frame.columns) != sorted(p54.CLOCK_TYPES):
            fail_at(run, f"{group_csv.name}: axes are not the 21 labels")
        facts["group_matrix"][method] = str(group_csv.relative_to(run))

        body_csv = run / "bodyid_level" / f"bodyid_similarity_{method}.csv"
        if not body_csv.is_file():
            fail_at(run, f"missing {body_csv.name} — the per-neuron level is "
                         "part of this deliverable")
        body = pd.read_csv(body_csv, index_col=0)
        formatted_ids = _gate_label_axes(body, members, body_csv.name, run)
        want_formatted = {int(b) for b in label_by_id
                          if native_by_id.get(b, "") != label_by_id[b]}
        if formatted_ids != want_formatted:
            fail_at(run, f"{body_csv.name}: {len(formatted_ids)} axes carry "
                         "the {bodyId}_{label}({native}) format, expected "
                         f"exactly {len(want_formatted)}")
        try:
            heads = {bodyid_of(ix) for ix in body.index}
            cols = {bodyid_of(ix) for ix in body.columns}
        except ValueError as exc:
            fail_at(run, f"{body_csv.name}: {exc}")
        if heads != want_ids or cols != want_ids:
            fail_at(run, f"{body_csv.name}: axes are not exactly the settled "
                         f"members ({len(heads)} row ids / {len(cols)} col "
                         f"ids vs {len(want_ids)})")
        if sorted(body.index) != sorted(body.columns):
            fail_at(run, f"{body_csv.name}: axes not aligned")
        facts["bodyid_matrix"][method] = {
            "csv": str(body_csv.relative_to(run)),
            "shape": [len(body.index), len(body.columns)],
            "formatted_axes": len(formatted_ids),
        }

    if ds == "banc_v888":
        notes = run / "user_warning_notes.txt"
        if not notes.is_file() or "provisional" not in notes.read_text(
                encoding="utf-8"):
            fail_at(run, "the BANC run does not carry the documented "
                         "provisional-scores warning")
    facts["run_folder"] = str(run.relative_to(be.PROJECT))
    facts["rows_compared"] = int(members["row"].nunique())
    facts["neurons_compared"] = int(len(members))
    facts["members"] = int(len(members))
    facts["files"] = core_inventory(run, INTRA_GLOBS)
    return facts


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
    labels = [str(x) for x in overview["label"]]
    if len(labels) != len(p54.CLOCK_TYPES) or set(labels) != set(
            p54.CLOCK_TYPES):
        fail_at(run, "overview.csv rows are not the 21 settled labels — the "
                     "inter-dataset comparison is not the matched-label view")
    pair_cols = {f"{ABBREV[a]}→{ABBREV[b]}": (a, b)
                 for a in p54.DATASETS for b in p54.DATASETS if a != b}
    if set(pair_cols) - set(overview.columns):
        fail_at(run, f"overview.csv is missing pair columns "
                     f"{sorted(set(pair_cols) - set(overview.columns))}")
    for col, (a, b) in pair_cols.items():
        base_col = f"{col} baseline_p95"
        if base_col not in overview.columns:
            fail_at(run, f"overview.csv is missing {base_col!r}")
        if overview[base_col].isna().any():
            fail_at(run, f"overview.csv {base_col!r} has a missing baseline "
                         "— the matched-label source members did not resolve")
        pair = f"{ABBREV[a]}_to_{ABBREV[b]}"
        matched_csv = run / pair / "results" / "morph_matched_label.csv"
        if not matched_csv.is_file():
            fail_at(run, f"{pair}/results missing morph_matched_label.csv — "
                         "the inter-dataset comparison is not matched-label")
        matched = pd.read_csv(matched_csv)
        if set(matched["label"].astype(str)) != set(p54.CLOCK_TYPES):
            fail_at(run, f"{pair}/morph_matched_label.csv: rows are not the "
                         "21 settled labels")
        lt = pd.read_csv(run / pair / "results"
                         / "morph_labeltype_matrix.csv", index_col=0)
        by_label = dict(zip(matched["label"].astype(str),
                            matched["morph_v2"]))
        for _, row in overview.iterrows():
            lab = str(row["label"])
            got = row[col]
            want = float(lt.loc[lab, lab])
            if pd.isna(got) or not np.isclose(float(got), want, atol=1e-4):
                fail_at(run, f"overview.csv {col} {lab}: {got!r} != the "
                             f"labeltype diagonal {want!r}")
            if not np.isclose(float(by_label[lab]), float(got), atol=1e-4):
                fail_at(run, f"{pair}/morph_matched_label.csv {lab}: "
                             f"{by_label[lab]!r} != overview {got!r}")
    report_text = (run / "report.html").read_text(encoding="utf-8")
    if "morph_labeltype_matrix.csv" not in report_text:
        fail_at(run, "report.html type-level cards do not link "
                     "morph_labeltype_matrix.csv — the comparison is still "
                     "native-type-keyed")
    if "matched labels" not in report_text:
        fail_at(run, "report.html does not present the matched-label "
                     "inter-dataset overview")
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
          f"label-axed, type-level view = LabelMapper labels, matched-label "
          f"overview 21 labels x {len(pair_cols)} pairs, derived "
          f"{n_derived}/6")
    return {"pairs": len(seen), "members_totals": totals,
            "matched_label_overview": {
                "rows": labels, "pair_columns": sorted(pair_cols),
                "rule": "same label in source and target only"},
            "files": core_inventory(run, CROSS_GLOBS)}


def derive_label_matrices(cross_run: Path, per_ds: dict) -> dict:
    """Per ordered pair: the backend's bodyId matrix averaged over the label
    map's member pairs. Written to `derived_label_level/` — this script's
    view, never citable as the backend's own output."""
    body_to_label = {int(b): lab
                     for ds in p54.DATASETS
                     for lab, ids in per_ds[ds].items() for b in ids}
    derived = cross_run / "derived_label_level"
    derived.mkdir(parents=True, exist_ok=True)
    out = {}
    for pair_dir in sorted(p for p in cross_run.iterdir()
                           if p.is_dir() and "_to_" in p.name):
        matrix_csv = pair_dir / "results" / "morph_bodyid_matrix.csv"
        if not matrix_csv.is_file():
            fail_at(cross_run, f"missing {matrix_csv}")
        frame = pd.read_csv(matrix_csv, index_col=0)
        try:
            rows = [body_to_label[bodyid_of(ix)] for ix in frame.index]
            cols = [body_to_label[bodyid_of(ix)] for ix in frame.columns]
        except ValueError as exc:
            fail_at(cross_run, f"{pair_dir.name}: {exc}")
        wide = pd.DataFrame(frame.to_numpy(), index=rows, columns=cols)
        mean = wide.groupby(level=0).mean().T.groupby(level=0).mean().T
        mean = mean.reindex(index=p54.CLOCK_TYPES, columns=p54.CLOCK_TYPES)
        dest = derived / f"{pair_dir.name}_label_mean_{METHOD}.csv"
        mean.to_csv(dest, index_label="settled_label")
        covered = int(mean.notna().to_numpy().sum())
        out[pair_dir.name] = {
            "csv": str(dest.relative_to(cross_run)), "cells": covered,
            "of": 21 * 21,
            "note": "derived by analysis/55: mean vector_v2 over the label "
                    "map's member pairs of the backend's bodyId matrix",
        }
        print(f"[55] derived {pair_dir.name}: {covered}/441 label cells "
              "carry member pairs")
    return out


def read_derived_facts(cross_run: Path) -> dict:
    """Manifest facts for derived matrices that previous passes wrote."""
    out = {}
    for dest in sorted((cross_run / "derived_label_level").glob("*.csv")):
        frame = pd.read_csv(dest, index_col=0)
        covered = int(frame.notna().to_numpy().sum())
        out[dest.name.replace(f"_label_mean_{METHOD}.csv", "")] = {
            "csv": str(dest.relative_to(cross_run)), "cells": covered,
            "of": 21 * 21,
            "note": "derived by analysis/55: mean vector_v2 over the label "
                    "map's member pairs of the backend's bodyId matrix",
        }
    return out


def newest(pattern: str = SUITE_PATTERN) -> Path:
    runs = sorted(OUT_DIR.glob(pattern))
    if not runs:
        raise SystemExit(f"[GATE FAIL] no {pattern} folder under {OUT_DIR}")
    return runs[-1]


def gate_suite(run: Path, per_ds: dict, methods) -> dict:
    params = json.loads((run / "parameters.json").read_text(encoding="utf-8"))
    for key, want in (
            ("datasets", list(p54.DATASETS)),
            ("methods_intra", list(methods)),
            ("aggregation_level_intra", "custom"),
            ("custom_mapping_file", str(p54.LABEL_MAP)),
            ("label_mapping_file", str(p54.LABEL_MAP)),
            ("method_cross", METHOD),
            ("max_members_per_type", 50),
            ("max_total_neurons", 300),
            ("null_k", 200)):
        if params.get(key) != want:
            fail_at(run, f"parameters.json[{key}] = {params.get(key)!r} != "
                         f"{want!r}")
    # The suite's resolved rows are NATIVE types (the cross phase's row
    # vocabulary); count them from the source tables rather than assuming one
    # native type per settled label (MCNS/BANC split several labels).
    expected_rows = {}
    for ds, (path, _col, _n) in p54.SOURCES.items():
        source = pd.read_csv(path, dtype=str, keep_default_na=False)
        ids = {str(b) for label in p54.CLOCK_TYPES
               for b in per_ds[ds][label]}
        sub = source[source["bodyId"].str.strip().isin(ids)]
        expected_rows[ds] = int(sub["type"].str.strip().nunique())
    want_population = {
        ds: {"rows": expected_rows[ds],
             "neurons": sum(len(v) for v in per_ds[ds].values())}
        for ds in p54.DATASETS}
    if params.get("resolved_population") != want_population:
        fail_at(run, f"resolved_population {params.get('resolved_population')}"
                     f" != {want_population} — a volume was capped or "
                     "resolved differently from the settled map")
    intra_keys = set(params.get("intra_dataset") or {})
    if intra_keys != set(ABBREV.values()):
        fail_at(run, f"intra_dataset keys {sorted(intra_keys)} != "
                     f"{sorted(ABBREV.values())}")
    cross = params.get("cross_dataset") or {}
    if cross.get("run_folder") != "cross_dataset":
        fail_at(run, f"cross_dataset.run_folder = {cross.get('run_folder')!r}")
    if len(cross.get("pairs") or []) != 6:
        fail_at(run, f"cross_dataset.pairs = {cross.get('pairs')!r}")
    cross_params = params.get("cross_parameters") or {}
    if cross_params.get("overview_kind") != "matched_label":
        fail_at(run, "cross_parameters.overview_kind is not 'matched_label' "
                     "— the inter-dataset comparison still carries the "
                     "native best-target search")
    if cross_params.get("type_level_view") != "labeltype":
        fail_at(run, "cross_parameters.type_level_view is not 'labeltype' "
                     "— the type-level comparison is still native-keyed")
    for name in ("report.html", "README.txt", "parameters.json"):
        if not (run / name).is_file():
            fail_at(run, f"missing top-level {name}")
    report = (run / "report.html").read_text(encoding="utf-8")
    for link in ("intra_dataset/", "cross_dataset/", "report.html"):
        if link not in report:
            fail_at(run, f"top-level report.html does not link {link!r}")
    return {
        "parameters": params,
        "intra": params.get("intra_dataset") or {},
        "cross": cross,
        "files": core_inventory(run, TOP_GLOBS),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685",
                    help="citable name for this pass (record + deliverable)")
    ap.add_argument("--method", default="vector_v2",
                    choices=["vector_v2", "nblast", "both"],
                    help="intra methods; the cross backend scores vector_v2 "
                         "only (NBLAST is intra-dataset by design)")
    ap.add_argument("--phase", choices=["intra", "cross", "both"],
                    default="both",
                    help="the suite writes both halves in one folder; only "
                         "'both' is supported now")
    ap.add_argument("--verify-only", action="store_true",
                    help="re-gate the newest existing suite folder without "
                         "re-running (numbers do not change)")
    args = ap.parse_args()

    if args.phase != "both":
        raise SystemExit("[GATE FAIL] the aligned multi-dataset run writes "
                         "intra + cross together; --phase intra/cross is no "
                         "longer supported")
    methods = (["vector_v2", "nblast"] if args.method == "both"
               else [args.method])
    print(f"[55] morphology clock comparison — {datetime.now():%Y-%m-%d %H:%M:%S}")
    # (the gate's '[54]'-prefixed lines are the shared gate module speaking)
    _, per_ds = p54.gate_label_map()

    if args.verify_only:
        run = newest()
        print(f"[55] verify-only: {run.name}")
        params = json.loads((run / "parameters.json").read_text(
            encoding="utf-8"))
        methods = list(params.get("methods_intra") or methods)
    else:
        query = sorted({int(b) for ds in p54.DATASETS
                        for ids in per_ds[ds].values() for b in ids})
        print(f"[55] one suite run: {p54.DATASETS}, {len(query)} bodyIds, "
              f"intra methods {'+'.join(methods)}, cross {METHOD}, "
              "null_k=200, visualize=False")
        comparer = MultiDatasetMorphComparer(
            datasets=list(p54.DATASETS),
            query=query,
            method=args.method,
            aggregation_level="custom",
            custom_mapping_file=str(p54.LABEL_MAP),
            label_mapping_file=str(p54.LABEL_MAP),
            max_members_per_type=50,
            max_total_neurons=300,
            null_k=200,
            visualize=False,
            intra_visualize=False,
            fetch_online=True,
            use_cache=True,
            generate_heatmaps=True,
            show_figures=False,
            output_dir=str(OUT_DIR),
            verbose=True)
        result = comparer.run()
        run = Path(result["output_folder"])
        if result.get("methods") != methods:
            raise SystemExit(f"[GATE FAIL] suite methods {result.get('methods')}"
                             f" != requested {methods}")
        if result.get("datasets") != list(p54.DATASETS):
            raise SystemExit(f"[GATE FAIL] suite datasets "
                             f"{result.get('datasets')}")

    # ---- post-run gates --------------------------------------------------
    suite_facts = gate_suite(run, per_ds, methods)
    intra_facts = {}
    for ds in p54.DATASETS:
        abbreviation = ABBREV[ds]
        intra_run = run / "intra_dataset" / abbreviation
        intra_facts[abbreviation] = gate_intra(
            intra_run, ds, per_ds, methods)
        print(f"[55] intra gates green ({'+'.join(methods)}): "
              f"{abbreviation}")
    cross_run = run / "cross_dataset"
    if args.verify_only:
        derived = read_derived_facts(cross_run)
    else:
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
        "backend": ("comparison.morph_multi_dataset.MultiDatasetMorphComparer"
                    ".run() (UI > Similarity > Morphology > Comparison, "
                    "multi-dataset mode: intra per volume + ordered cross "
                    "pairs in one folder)"),
        "deliverable_dir": str(OUT_DIR.relative_to(be.PROJECT)),
        "run_folder": str(run.relative_to(be.PROJECT)),
        "run_folder_bytes": sum(p.stat().st_size for p in run.rglob("*")
                                if p.is_file()),
        "methods_intra": list(methods),
        "method_cross": METHOD,
        "label_map": {
            "path": str(p54.LABEL_MAP.relative_to(be.PROJECT)),
            "bytes": p54.LABEL_MAP.stat().st_size,
            "sha256": sha256(p54.LABEL_MAP),
            "population": population,
        },
        "parameters": {k: suite_facts["parameters"].get(k) for k in (
            "datasets", "query", "aggregation_level_intra",
            "custom_mapping_file", "label_mapping_file",
            "max_members_per_type", "max_total_neurons", "null_k",
            "resolved_population", "methods_intra", "method_cross")},
        "intra": intra_facts,
        "cross": {
            "run_folder": "cross_dataset",
            "null_k": 200, "visualize": False,
            "queried_bodyids": population,
            "derived_label_level": derived,
            **cross_facts,
        },
        "gates": ["label map re-pivots to its 3 sources (54's gate)",
                  "one suite folder holds intra_dataset/ + cross_dataset/",
                  "top-level parameters.json states the one shared population"
                  " (no volume capped)",
                  "every intra run is at the custom level, 21 label rows",
                  "intra members.csv 'label' column equals the preset per "
                  "bodyId; compared counts equal the map per label; every "
                  "member compared for every requested method",
                  "intra bodyId matrices square over the settled members, "
                  "axes in the {bodyId}_{label}({native}) format",
                  "BANC intra run carries the provisional-scores warning",
                  "cross run writes all 6 ordered pairs, null baseline each",
                  "cross bodyId matrices |source| x |target| settled members, "
                  "label-axed",
                  "morph_labeltype_matrix.csv per pair (21 labels) equals the "
                  "derived label means; the report's Type-level cards link it",
                  "the inter-dataset comparison is matched-label only: "
                  "overview.csv is 21 labels x 6 pairs (same label in source "
                  "and target) and equals each pair's labeltype diagonal; "
                  "morph_matched_label.csv carries the same rows",
                  "members_summary.csv re-measures 245/242/198",
                  "top-level report.html links both halves"],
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
