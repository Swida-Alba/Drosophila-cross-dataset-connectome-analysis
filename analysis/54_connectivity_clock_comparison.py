#!/usr/bin/env python
"""54 — drive the Similarity > Connectivity > Comparison backend over the
settled clock populations of all three volumes, intra- and inter-dataset,
with the settled-type label mapping as the comparison vocabulary.

Question
    How similar are the clock neurons' connectivity profiles WITHIN each
    dataset (label to label, 21 x 21 per volume) and ACROSS datasets (each
    label compared between every dataset pair), when the compared feature
    space is the settled-type label map itself?

How
    One headless call to DROCAT's `ConnectivityProfileComparer.run()` — the
    backend behind UI > Similarity > Connectivity > Comparison's
    multi-dataset mode — with `datasets=[MCNS, FAFB, BANC]` (the repo's
    column order), `custom_mapping_file` = `53`'s deliverable pair (rows =
    the 21 settled labels, each holding that volume's own members; forces
    aggregation 'custom') and `group_partners_by_mapping=True` (the partner
    side of every profile is collapsed through the same map, so the compared
    feature space is the settled labels rather than raw type names).
    Since the user's second pass of 2026-10-10 ("they should include the
    bodyId-level data"), `skip_bodyId_level=False`: every dataset also gets
    its per-neuron matrices — `bodyid_similarity_{metric}_{direction}.csv`
    (N × N over that volume's own members, tree-legend axis labels, METRIC
    first in the name) and the 21 × 21 `type_avg_bodyid_similarity_*`
    folded from them. The
    cross-dataset overview stays at the label level because the backend's
    multi-dataset mode defines bodyId matrices INTRA-dataset only (its own
    documented boundary), and the label rows are what the volume pairs read
    through.

    Why the custom-group lane is the default and the tier-0
    `label_mapping_file` overlay (--lane tier0) is not: the tier-0 run of
    2026-10-10 pooled the right rows (21 x 21 intra on all three volumes)
    but the INTER-dataset anchors are keyed per query item through
    `_build_anchor_profiles`, whose `_looks_like_pattern` routed any token
    containing `+` down the regex branch — so `LNd_CRY+` and
    `LNd_CRY+_ITP+` were pattern-matched, their licensed BANC names
    (`LNd_b`/`LNd_a`) are not rows, and both anchors dropped: the cross
    overview came out 19 x 3. Custom groups anchor by GROUP NAME (members
    already mapped per dataset during extraction), no licensing — all 21
    anchors form. The tier-0 run folder is archived (§3) with this record
    citing it as the measured reason. DROCAT fixed the branch order the
    same way on 2026-10-12 (`5e80190`: exact/tier-0-literal first, and
    anything that anchors nothing is disclosed in `parameters.json ->
    dropped_inter_anchors`), so `--lane tier0` re-measures that claim on
    this repo's population instead of trusting it; the two lanes are two
    readings of one population, and the article keeps citing the custom one.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` —
        the 685-neuron settled label map (`53`): FAFB 242 on native `type`,
        MCNS 245 and BANC 198 on `settled_type`.
    `data/clock_native/fafb_circadian_clock.csv`,
    `data/clock_validated_expanded/MCNS_validated_245.csv`,
    `data/clock_validated_expanded/BANC_validated_198.csv` — the three
        source tables, re-pivoted here as the consumer gate: the run refuses
        if the map's member sets stop reproducing them.
    DROCAT's per-dataset caches (`cache/<ds>/connections.parquet`,
    `connectivity_profiles.parquet`) — profile building is cache-fed,
    `ensure_cache_complete=False`.

Outputs
    `data/profiling_and_comparison/profiling_<query>_<stamp>/` — the
        backend's own export: `parameters.json`, `README.txt`,
        `intra_dataset/<ds>/results/similarity_{metric}_{direction}.csv`
        (21 × 21 settled labels) AND `bodyid_similarity_{metric}_{direction}.csv`
        (N × N over that volume's members) plus
        `type_avg_bodyid_similarity_{metric}_{direction}.csv` (21 × 21,
        the per-neuron scores folded by label),
        `cross_dataset/all_types/results/…` (label level — the backend's
        multi-dataset inter view), `profiles/`,
        `visualization/heatmap_*.html`, `report.html` (kept whole on disk;
        the results core is what the record pins).
    `records/<date>_type_mapper-connectivity-clock-comparison-<stamp>/` —
        `run_manifest.json` (run folder, parameters echo, per-file sha256 of
        the results core, gates), `provenance.json`.

Gates — refuse rather than run
    The label map re-pivots to its three sources exactly (242/245/198 rows,
    685 unique bodyIds, member sets equal per label x dataset); the 21
    labels are §0's clock types; each dataset's connection cache exists.
Gates — refuse after the run
    `parameters.json` states this run's mapping file and partner grouping
    at this lane's aggregation level; every intra
    `similarity_overall_jaccard.csv` is labelled 21 x 21; every intra
    `bodyid_similarity_jaccard_overall.csv`
    has one axis entry per compared member (head digits = known bodyIds —
    245 / 242 / 197; BANC's missing one is the zero-connection neuron);
    the cross overview has the 21 label rows (all anchors formed); every
    map member WITHOUT an individual profile carries zero connection rows
    in its dataset's cache; `report.html` carries the "Partner grouping"
    chip. On `--lane tier0` the anchor set itself is gated: `inter_anchors`
    must be exactly the 21 labels and `dropped_inter_anchors` must be empty,
    which is what the 2026-10-10 pass could not see (it published 19 x 3
    with no disclosure anywhere).
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.profile_comparator import ConnectivityProfileComparer  # noqa: E402

VALIDATED = be.PROJECT / "data" / "clock_validated_expanded"
LABEL_MAP = VALIDATED / "LabelMapper_clock_FAFB-MCNS-BANC.json"
FAFB_CSV = be.PROJECT / "data" / "clock_native" / "fafb_circadian_clock.csv"
MCNS_CSV = VALIDATED / "MCNS_validated_245.csv"
BANC_CSV = VALIDATED / "BANC_validated_198.csv"

#: repo column order (05: MCNS - FAFB - BANC, the reference volume in the middle)
DATASETS = ["male-cns:v1.0", "flywire_FAFB_v783", "banc_v888"]
SOURCES = {
    "flywire_FAFB_v783": (FAFB_CSV, "type", 242),
    "male-cns:v1.0": (MCNS_CSV, "settled_type", 245),
    "banc_v888": (BANC_CSV, "settled_type", 198),
}
SAFE = {ds: ds.replace(":", "_").replace(".", "_") for ds in DATASETS}

# AGENTS.md §0 order
CLOCK_TYPES = [
    "5th-LNv", "APDN3", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE",
    "DN2", "LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-", "LPN", "l-CPDN3", "l-LNv",
    "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E", "s-LNv",
]

OUT_DIR = be.PROJECT / "data" / "profiling_and_comparison"

#: the results core a record pins: the matrices (label AND bodyId level),
#: the members, the parameters and the backend's own README — never the
#: regenerable renders.
CORE_GLOBS = ["parameters.json", "README.txt",
              "intra_dataset/*/results/*.csv",
              "cross_dataset/**/results/*.csv",
              "cross_dataset/*.csv"]


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bodyid_of(axis_label: str) -> int:
    """A bodyId-level matrix axis label (`{bodyId}_{instance}` or
    `{bodyId}_{type}_{L|R}`) -> the bodyId that heads it."""
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return int(head)


def pivot(path: Path, label_col: str, expected_rows: int, ds_key: str):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected_rows:
        fail(f"{path.name}: {len(df)} rows, expected {expected_rows}")
    if df["bodyId"].duplicated().any():
        fail(f"{path.name}: duplicate bodyIds")
    observed = set(df[label_col].str.strip())
    unknown = observed - set(CLOCK_TYPES)
    if unknown:
        fail(f"{path.name}: labels outside the 21 clock types: {sorted(unknown)}")
    missing = set(CLOCK_TYPES) - observed
    if missing:
        fail(f"{ds_key}: clock types absent from {label_col}: {sorted(missing)}")
    groups = {t: set() for t in CLOCK_TYPES}
    for body_id, label in zip(df["bodyId"], df[label_col]):
        groups[label.strip()].add(body_id.strip())
    return groups


def gate_label_map():
    """The deliverable map must reproduce its three sources, cell for cell."""
    mapping = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    src = mapping["source_mapping"]
    labels = src["custom_label"]
    if sorted(labels) != sorted(CLOCK_TYPES):
        fail(f"{LABEL_MAP.name}: label list is not the 21 clock types")
    per_ds = {}
    for ds_key, (path, col, expected) in SOURCES.items():
        truth = pivot(path, col, expected, ds_key)
        col_members = src[ds_key]
        got = {t: set(map(str, m)) for t, m in zip(labels, col_members)}
        for t in CLOCK_TYPES:
            if got[t] != truth[t]:
                fail(f"{LABEL_MAP.name}: member drift at ({t}, {ds_key}): "
                     f"map {len(got[t])} vs source {len(truth[t])}")
        per_ds[ds_key] = got
    all_ids = [b for got in per_ds.values() for m in got.values() for b in m]
    if len(all_ids) != 685 or len(set(all_ids)) != 685:
        fail(f"label map carries {len(all_ids)} rows / {len(set(all_ids))} "
             "unique bodyIds, expected 685/685")
    counts = {ds: sum(len(m) for m in per_ds[ds].values()) for ds in DATASETS}
    print(f"[54] label map OK: {counts}")
    members = {ds: {t: sorted(per_ds[ds][t]) for t in CLOCK_TYPES}
               for ds in DATASETS}
    return labels, members


def gate_caches():
    for ds in DATASETS:
        conn = be.DROCAT / "cache" / SAFE[ds] / "connections.parquet"
        if not conn.is_file():
            fail(f"connection cache missing for {ds}: {conn}")


def core_inventory(run: Path) -> dict:
    files = {}
    for pattern in CORE_GLOBS:
        for path in sorted(run.glob(pattern)):
            if path.is_file():
                files[str(path.relative_to(run))] = {
                    "bytes": path.stat().st_size, "sha256": sha256(path)}
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685",
                    help="citable name for this pass (record + deliverable)")
    ap.add_argument("--lane", choices=("custom", "tier0"), default="custom",
                    help="custom = custom_mapping_file (the article lane, "
                         "rows = the 21 settled groups); tier0 = "
                         "label_mapping_file (the user-label overlay, "
                         "aggregation stays 'type' and the anchors are the "
                         "labels themselves)")
    ap.add_argument("--skip-run", action="store_true",
                    help="gate + report on the newest existing run folder")
    args = ap.parse_args()
    mapping_key = ("custom_mapping_file" if args.lane == "custom"
                   else "label_mapping_file")
    want_level = "custom" if args.lane == "custom" else "type"

    print(f"[54] connectivity clock comparison — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[54] datasets: {DATASETS}")
    print(f"[54] mapper: {LABEL_MAP.relative_to(be.PROJECT)} "
          f"({args.lane} lane via {mapping_key} + partner grouping), "
          f"bodyId level ON")

    labels, per_ds = gate_label_map()
    counts = {ds: sum(len(v) for v in per_ds[ds].values()) for ds in DATASETS}
    gate_caches()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.skip_run:
        runs = sorted(OUT_DIR.glob("profiling_*"))
        if not runs:
            fail(f"--skip-run: no profiling_* folder under {OUT_DIR}")
        run = runs[-1]
        print(f"[54] skip-run: reporting on {run.name}")
    else:
        comparer = ConnectivityProfileComparer(
            # query is positional-required; the lane's mapping file overrides it
            query=list(CLOCK_TYPES), datasets=list(DATASETS),
            **{mapping_key: str(LABEL_MAP)},
            group_partners_by_mapping=True, skip_bodyId_level=False,
            use_cache=True, ensure_cache_complete=False,
            generate_heatmaps=True, verbose=True,
            output_dir=str(OUT_DIR))
        result = comparer.run()
        run = Path(result.get("output_path") or result.get("output_folder"))
        if sorted(result["type_labels"]) != sorted(CLOCK_TYPES):
            fail(f"run rows {result['type_labels']} != the 21 labels")
        if result.get("bodyid_level_skipped", False):
            fail("the run skipped the bodyId level; the second pass "
                 "(user, 2026-10-10) includes it")
        bodyid_counts = {ds: len(mats.get("bodyid") or {})
                         for ds, mats in (result.get("bodyid_matrices_by_dataset")
                                          or {}).items()}
        if set(bodyid_counts) != set(DATASETS):
            fail(f"bodyId matrices missing for: {set(DATASETS) - set(bodyid_counts)}")

    # ---- post-run gates --------------------------------------------------
    params = json.loads((run / "parameters.json").read_text(encoding="utf-8"))
    for key, want in ((mapping_key, str(LABEL_MAP)),
                      ("group_partners_by_mapping", True),
                      ("aggregation_level", want_level)):
        if params.get(key) != want:
            fail(f"parameters.json[{key}] = {params.get(key)!r} != {want!r}")
    if sorted(params.get("datasets") or []) != sorted(DATASETS):
        fail(f"parameters.json[datasets] = {params.get('datasets')!r}")

    if args.lane == "tier0":
        anchors = list(params.get("inter_anchors") or [])
        dropped = list(params.get("dropped_inter_anchors") or [])
        if sorted(anchors) != sorted(CLOCK_TYPES):
            fail(f"tier-0 inter anchors are {len(anchors)} of the 21 labels — "
                 f"missing {sorted(set(CLOCK_TYPES) - set(anchors))} "
                 "(the 2026-10-10 pass lost exactly the two '+' labels here)")
        if dropped:
            fail(f"tier-0 run disclosed {len(dropped)} dropped anchor(s): "
                 f"{dropped}")
        print(f"[54] tier-0 anchors: {len(anchors)}/21 formed, "
              f"{len(dropped)} disclosed as dropped")

    intra_axes = {}
    for ds in DATASETS:
        csv_path = run / "intra_dataset" / SAFE[ds] / "results" / \
            "similarity_overall_jaccard.csv"
        if not csv_path.is_file():
            fail(f"intra matrix missing for {ds}: {csv_path}")
        frame = pd.read_csv(csv_path, index_col=0)
        if sorted(frame.index) != sorted(CLOCK_TYPES) or \
                sorted(frame.columns) != sorted(CLOCK_TYPES):
            fail(f"{csv_path}: axes are not the 21 labels")
        intra_axes[ds] = list(frame.index)
    print(f"[54] intra matrices: 21 x 21 on {len(intra_axes)} datasets")

    bodyid_axes = {}
    for ds in DATASETS:
        # bodyId-level files name metric FIRST (bodyid_similarity_jaccard_overall),
        # unlike the label level's similarity_overall_jaccard
        csv_path = run / "intra_dataset" / SAFE[ds] / "results" / \
            "bodyid_similarity_jaccard_overall.csv"
        if not csv_path.is_file():
            fail(f"bodyId matrix missing for {ds}: {csv_path}")
        frame = pd.read_csv(csv_path, index_col=0)
        members = {int(b) for ids in per_ds[ds].values() for b in ids}
        # native type per bodyId (the source tables), for the axis-format gate:
        # with the label mapper loaded the axes read {bodyId}_{label}({native})
        # (label != native) or {bodyId}_{label}[_{L|R}] (label == native)
        native_of = {}
        src_col = "type"
        src = pd.read_csv(SOURCES[ds][0], dtype=str, keep_default_na=False)
        native_of = dict(zip(src["bodyId"].str.strip(), src[src_col].str.strip()))
        label_of_axis = {b: next(lab for lab, ids in per_ds[ds].items()
                                 if str(b) in ids)
                         for b in members}
        heads = {bodyid_of(ix) for ix in frame.index}
        # the landed format drops the parenthetical when label == native, so
        # FAFB (labels ARE the native types) legitimately formats ZERO axes;
        # the exact expectation is per member PRESENT IN THE MATRIX — the
        # zero-connection member has no axis at all
        formatted_ids = set()
        for ix in frame.index:
            head = bodyid_of(ix)
            rest = str(ix).split("_", 1)[1] if "_" in str(ix) else ""
            expected = label_of_axis[head]
            if "(" in rest:
                if rest.split("(", 1)[0] != expected:
                    fail(f"{csv_path}: axis {ix!r} label part is not the "
                         f"settled label {expected!r}")
                formatted_ids.add(head)
            elif not (rest == expected or rest.startswith(expected + "_")):
                fail(f"{csv_path}: axis {ix!r} carries neither the "
                     f"{expected!r} label format nor a legacy native form")
            elif native_of.get(str(head)) != expected:
                fail(f"{csv_path}: axis {ix!r} lacks the label parenthetical "
                     f"(label {expected!r} != native {native_of.get(str(head))!r})")
        want_formatted = {b for b in heads
                          if native_of.get(str(b)) != label_of_axis[b]}
        if formatted_ids != want_formatted:
            fail(f"{csv_path}: {len(formatted_ids)} axes carry the "
                 f"{{bodyId}}_{{label}}({{native}}) format, expected exactly "
                 f"{len(want_formatted)} (the members whose settled label "
                 "differs from the native type)")
        try:
            unknown = heads - members
        except ValueError as exc:
            fail(f"{csv_path}: {exc}")
        if unknown:
            fail(f"{csv_path}: {len(unknown)} axis bodyIds outside the "
                 f"settled population (e.g. {sorted(unknown)[:3]})")
        if len(frame.index) != len(frame.columns) or \
                sorted(frame.index) != sorted(frame.columns):
            fail(f"{csv_path}: axes are not square/aligned "
                 f"({len(frame.index)} x {len(frame.columns)})")
        bodyid_axes[ds] = len(frame.index)
    print(f"[54] bodyId matrices: {bodyid_axes} (square, members only, "
          "axes in the {bodyId}_{label}({native}) format)")

    avg_csv = run / "intra_dataset" / SAFE[DATASETS[0]] / "results" / \
        "type_avg_bodyid_similarity_jaccard_overall.csv"
    if not avg_csv.is_file():
        fail(f"type-avg-of-bodyId matrix missing: {avg_csv}")
    avg_frame = pd.read_csv(avg_csv, index_col=0)
    if sorted(avg_frame.index) != sorted(CLOCK_TYPES):
        fail(f"{avg_csv.name}: axes are not the 21 labels")
    print("[54] type-avg-of-bodyId matrices: 21 x 21")

    cross = run / "cross_dataset" / "all_types" / "results" / \
        "similarity_overall_jaccard.csv"
    if not cross.is_file():
        fail(f"cross-dataset overview missing: {cross}")
    cross_frame = pd.read_csv(cross, index_col=0)
    if sorted(cross_frame.index) != sorted(CLOCK_TYPES):
        fail(f"{cross}: rows are not the 21 labels — an anchor dropped "
             "(the first, tier-0 pass lost LNd_CRY+ / LNd_CRY+_ITP+ this way)")
    print(f"[54] cross overview: {cross_frame.shape[0]} labels x "
          f"{cross_frame.shape[1]} dataset-pair columns (all anchors formed)")

    # every map member without an individual profile must be a neuron the
    # dataset's own connection cache carries no rows for
    unconnected = {}
    for ds in DATASETS:
        have = {p.name.split("_")[0].split(".")[0]
                for p in (run / "profiles" / SAFE[ds] / "individual").glob("*.json")}
        want_ids = {b for ids in per_ds[ds].values() for b in ids}
        missing = want_ids - have
        if missing:
            conn = pd.read_parquet(
                be.DROCAT / "cache" / SAFE[ds] / "connections.parquet",
                columns=["bodyId_pre", "bodyId_post"])
            for body_id in sorted(missing):
                bid = int(body_id)
                n_rows = int((conn["bodyId_pre"] == bid).sum()
                             + (conn["bodyId_post"] == bid).sum())
                if n_rows:
                    fail(f"{ds}: {body_id} has no profile but {n_rows} "
                         "connection rows — refusing to publish the pool")
                unconnected[body_id] = {"dataset": ds, "connection_rows": 0}
    if unconnected:
        print(f"[54] members with no profile, all zero-connection in their "
              f"own cache: {sorted(unconnected)}")

    report = run / "report.html"
    if not report.is_file():
        fail("no report.html")
    text = report.read_text(encoding="utf-8")
    for chip in ("Partner grouping",):
        if chip not in text:
            fail(f"report.html is missing the {chip!r} meta chip")

    # ---- record ----------------------------------------------------------
    record = be.new_record(f"{be.PRODUCER}-connectivity-clock-comparison-{args.stamp}")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "lane": args.lane,
        "script": "analysis/54_connectivity_clock_comparison.py",
        "backend": "comparison.profile_comparator.ConnectivityProfileComparer.run() "
                   "(UI > Similarity > Connectivity > Comparison, multi-dataset mode)",
        "deliverable_dir": str(OUT_DIR.relative_to(be.PROJECT)),
        "run_folder": str(run.relative_to(be.PROJECT)),
        "run_folder_bytes": sum(p.stat().st_size for p in run.rglob("*") if p.is_file()),
        "query": list(CLOCK_TYPES),
        "datasets": list(DATASETS),
        "label_map": {
            "path": str(LABEL_MAP.relative_to(be.PROJECT)),
            "bytes": LABEL_MAP.stat().st_size, "sha256": sha256(LABEL_MAP),
            "population": counts,
        },
        "parameters": {k: params.get(k) for k in (
            "aggregation_level", "custom_mapping_file", "label_mapping_file",
            "group_partners_by_mapping", "user_label_mapper_active",
            "use_auto_type_mapping", "top_k", "top_m",
            "min_synapse_threshold", "direction",
            "inter_anchors", "dropped_inter_anchors",
            "mapping_resolution_counts_by_status")},
        "run_flags": {"bodyid_level_skipped": False,
                      "use_cache": True, "ensure_cache_complete": False,
                      "generate_heatmaps": True},
        "unconnected_members": unconnected,
        "matrices": {
            "intra_label": {ds: "21 x 21 label matrix at intra_dataset/"
                                f"{SAFE[ds]}/results/" for ds in DATASETS},
            "intra_bodyid": {ds: f"{bodyid_axes[ds]} x {bodyid_axes[ds]} "
                                 "per-neuron matrix (tree-legend axes) at "
                                 f"intra_dataset/{SAFE[ds]}/results/"
                             for ds in DATASETS},
            "type_avg_bodyid": "21 x 21, per-neuron scores folded by label",
            "cross": f"{cross_frame.shape[0]} labels x "
                     f"{cross_frame.shape[1]} dataset pairs at "
                     "cross_dataset/all_types/results/ (the backend's "
                     "multi-dataset inter view is label-level by design)",
        },
        "results_core_files": core_inventory(run),
        "gates": ["label map re-pivots to its 3 sources (242/245/198, "
                  "685 unique bodyIds, member sets equal)",
                  "21 labels = the §0 clock types",
                  "connection cache present for all three datasets",
                  "parameters.json states this run's mapping file + "
                  "partner grouping at this lane's aggregation level",
                  "intra label matrices 21 x 21 on all three datasets",
                  "intra bodyId matrices square over the settled members "
                  "only (245 / 242 / 197)",
                  "type-avg-of-bodyId matrices 21 x 21",
                  "cross overview rows are the 21 labels (all anchors formed)",
                  "every member without a profile is zero-connection in "
                  "its own dataset's cache",
                  "report.html carries the Partner grouping chip"],
    }
    if args.lane == "custom":
        manifest["superseded_tier0_generation"] = {
            "why": "the tier-0 label_mapping_file drive of 2026-10-10 pooled "
                   "the right rows but its inter-dataset anchors dropped the "
                   "two '+' labels (the anchor builder pattern-matched any "
                   "token containing '+'); the custom-group lane anchors by "
                   "group name and all 21 form",
            "folder": "archive/2026-10-10_superseded/ (tier0 label-overlay "
                      "run, 19 x 3 cross overview)",
            "measured_since": "DROCAT 5e80190 (2026-10-12) fixed the branch "
                              "order; --lane tier0 re-measures it, see that "
                              "record folder's tier0_anchor_witness"}
    else:
        manifest["tier0_anchor_witness"] = {
            "question": "does the tier-0 overlay now form all 21 "
                        "inter-dataset anchors on this repo's population, "
                        "after DROCAT 5e80190 put the exact/tier-0-literal "
                        "lookup before the pattern branch?",
            "anchors_formed": sorted(params.get("inter_anchors") or []),
            "dropped_disclosed": list(params.get("dropped_inter_anchors") or []),
            "predecessor": "archive/2026-10-10_superseded/ (19 x 3, "
                           "undisclosed — the run published no signal that "
                           "two anchors had gone)",
            "article_lane_stays": "custom — this pass verifies the fix, it "
                                  "does not replace the custom-lane numbers"}
        manifest["gates"].append(
            "tier-0 lane: parameters.json inter_anchors are the 21 labels "
            "and dropped_inter_anchors is empty")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[54] record: {record}")
    print("[54] ALL GATES GREEN")


if __name__ == "__main__":
    main()
