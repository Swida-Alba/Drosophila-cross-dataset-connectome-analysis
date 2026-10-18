#!/usr/bin/env python
"""68 — direct standalone comparisons for APDN3 and the s-CPDN3 families.

Question
    The 21-type census flags APDN3 and the s-CPDN3 subtypes as low-intra-type
    groups. Run their **own** connectivity and morphology comparisons through
    the current UI backends, not an extraction of the 21-type matrices, so the
    standalone folders inherit every current feature (LabelMapper axes,
    partner grouping, the label-level type cards, the matched-label
    inter-dataset overview, both morphology methods, reports).

How
    Three direct runs per backend, all three volumes:
      * connectivity — `ConnectivityProfileComparer` multi-dataset, query =
        the group labels, `label_mapping_file` = 53's map (the tier-0 label
        overlay), partner grouping ON, bodyId level ON, and the profile cache
        bypassed so every profile is rebuilt from the connection caches under
        the current auto partner typing (legacy rows would leave partners
        `untyped`). This produces the group's label matrices, its bodyId
        matrices and the matched-label cross overview in one 54-style folder.
      * morphology — `MultiDatasetMorphComparer`, method `both`:
        APDN3 at `aggregation_level='bodyid'`; s-CPDN3A-E and s-CPDN3B/C/D at
        `aggregation_level='custom'` with a group-only LabelMapper subset (the
        cross keeps the full preset for its labels). One suite folder per
        group with intra bodyId/group matrices, the six ordered cross pairs,
        the label-level type comparison and the matched-label overview.

Groups
    APDN3          — one settled label, bodyId-level comparison
    s-CPDN3A-E     — the five settled labels
    s-CPDN3B/C/D   — the three B/C/D labels

Outputs
    `data/profiling_and_comparison/standalone_type_comparisons/`
        `connectivity/<GROUP>/profiling_…/` + `morphology/<GROUP>/morphology_comparison_…/`
        `maps/<GROUP>_LabelMapper.json`
        `tables/within_between_summary.csv` (the direct matrices' per-label
        within/between means; the group subset, not the 21-type census)
        `report.html` (hub linking the six run reports + the summary)
        `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-standalone-clock-type-comparisons-direct-<stamp>/`
        `record.md`, `run_manifest.json`, `provenance.json`

Gates — refuse rather than publish
    54's label-map gate; each connectivity run's type labels/anchors are the
    group labels and every bodyId matrix covers exactly that group's members
    (the known BANC zero-connection member may be absent); each morphology
    suite states the group's intra level, both methods, the matched-label
    overview and the label-level type view; every run report exists; the
    within/between summary is computed from the direct matrices only.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.profile_comparator import ConnectivityProfileComparer  # noqa: E402
from comparison.morph_multi_dataset import MultiDatasetMorphComparer  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p54 = _load("cmp54_for68", "54_connectivity_clock_comparison.py")
p55 = _load("cmp55_for68", "55_morphology_clock_comparison.py")

OUT_DIR = p54.OUT_DIR
DELIVERABLE = OUT_DIR / "standalone_type_comparisons"
LABEL_MAP = p54.LABEL_MAP
ZERO_CONNECTION = "720575941487532610"

GROUPS = {
    "APDN3": {"labels": ["APDN3"], "morph_level": "bodyid"},
    "s-CPDN3A-E": {
        "labels": ["s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
                   "s-CPDN3E"],
        "morph_level": "custom"},
    "s-CPDN3B_C_D": {
        "labels": ["s-CPDN3B", "s-CPDN3C", "s-CPDN3D"],
        "morph_level": "custom"},
}
CONN_METRICS = ["jaccard", "weighted_jaccard", "cosine", "rank_corr",
                "rank_corr_union"]
DIRECTIONS = ["overall", "upstream", "downstream"]
METHODS = ["vector_v2", "nblast"]
PRIMARY_CONN = ("jaccard", "overall")


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> dict:
    return {str(p.relative_to(root)): {
        "bytes": p.stat().st_size, "sha256": sha256(p)}
        for p in sorted(root.rglob("*")) if p.is_file()}


def _core_inventory(root: Path, globs) -> dict:
    out = {}
    for pattern in globs:
        for p in sorted(root.glob(pattern)):
            if p.is_file():
                out[str(p.relative_to(root))] = {
                    "bytes": p.stat().st_size, "sha256": sha256(p)}
    return out


SUITE_CORE_GLOBS = [
    "parameters.json", "README.txt", "report.html",
    "user_warning_notes.txt",
    "intra_dataset/*/parameters.json", "intra_dataset/*/README.txt",
    "intra_dataset/*/members.csv", "intra_dataset/*/user_warning_notes.txt",
    "intra_dataset/*/group_level/*.csv",
    "intra_dataset/*/bodyid_level/*.csv",
    "cross_dataset/parameters.json", "cross_dataset/README.txt",
    "cross_dataset/overview.csv", "cross_dataset/members_summary.csv",
    "cross_dataset/*_to_*/results/*.csv",
    "cross_dataset/derived_label_level/*.csv",
]


def _bodyid_of(axis_label) -> int:
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return int(head)


def _subset_map(group: str, labels: list[str], path: Path):
    """A LabelMapper preset with only this group's labels and their members."""
    data = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    side = data.get("source_mapping") or {}
    all_labels = side.get("custom_label") or side.get("std_label") or []
    idx = [all_labels.index(label) for label in labels]
    subset = {"format": data.get("format"),
              "source_mapping": {"custom_label": list(labels)}}
    for key, rows in side.items():
        if key in ("custom_label", "std_label"):
            continue
        if isinstance(rows, list) and len(rows) == len(all_labels):
            subset["source_mapping"][key] = [rows[i] for i in idx]
    path.write_text(json.dumps(subset, indent=2), encoding="utf-8")


def _labels_in(matrix_axes, label_by_id: dict) -> list[str]:
    out = []
    for ix in matrix_axes:
        label = label_by_id.get(str(_bodyid_of(ix)), "")
        if label and label not in out:
            out.append(label)
    return out


def _within_between(matrix: pd.DataFrame, label_by_id: dict,
                    group_labels: list[str]) -> list[dict]:
    """Per-label within/between means over the DIRECT group bodyId matrix.

    within = both endpoints in the label; between = one endpoint in the label
    and the other in a different label OF THE GROUP (the direct comparison's
    universe). The diagonal and cross-group cells are excluded pairwise.
    """
    labels = [label_by_id.get(str(_bodyid_of(ix)), "") for ix in matrix.index]
    values = matrix.to_numpy(dtype=float)
    out = []
    from scipy.stats import mannwhitneyu
    for label in group_labels:
        idx = [i for i, lab in enumerate(labels) if lab == label]
        other = [i for i, lab in enumerate(labels) if lab and lab != label]
        within, between = [], []
        for a in idx:
            for b in idx:
                if a != b and np.isfinite(values[a, b]):
                    within.append(values[a, b])
        for a in idx:
            for b in other:
                if np.isfinite(values[a, b]):
                    between.append(values[a, b])
        w = float(np.mean(within)) if within else np.nan
        b = float(np.mean(between)) if between else np.nan
        auc = np.nan
        if within and between:
            u = mannwhitneyu(within, between, alternative="greater")
            auc = float(u.statistic) / (len(within) * len(between))
        out.append({
            "settled_label": label,
            "n_members": len(idx),
            "pairs_within": len(within),
            "pairs_between": len(between),
            "within_mean": w,
            "between_mean": b,
            "delta": (w - b) if np.isfinite(w) and np.isfinite(b) else np.nan,
            "auc_within_gt_between": auc,
        })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685")
    args = ap.parse_args()

    print(f"[68] direct standalone comparisons — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    labels_all, per_ds = p54.gate_label_map()
    labels_by_ds = {ds: {str(b): label for label in p54.CLOCK_TYPES
                         for b in per_ds[ds][label]}
                    for ds in p54.DATASETS}
    for group, spec in GROUPS.items():
        for label in spec["labels"]:
            if label not in p54.CLOCK_TYPES:
                fail(f"{group}: {label!r} is not a settled clock type")

    if DELIVERABLE.exists():
        shutil.rmtree(DELIVERABLE)
    (DELIVERABLE / "maps").mkdir(parents=True)
    (DELIVERABLE / "tables").mkdir()
    (DELIVERABLE / "connectivity").mkdir()
    (DELIVERABLE / "morphology").mkdir()
    for group, spec in GROUPS.items():
        if spec["morph_level"] == "custom":
            _subset_map(group, spec["labels"],
                        DELIVERABLE / "maps"
                        / f"{group.replace('/', '_')}_LabelMapper.json")

    runs = {}
    summary_rows = []
    gates = ["54's label-map gate (242/245/198, 685 unique bodyIds)"]
    for group, spec in GROUPS.items():
        group_labels = spec["labels"]
        safe_group = group.replace("/", "_")
        print("=" * 60)
        print(f"[68] {group}: {', '.join(group_labels)}")
        # ---- connectivity: tier-0 label overlay, bodyId level ON --------
        cdir = DELIVERABLE / "connectivity" / safe_group
        comp = ConnectivityProfileComparer(
            query=list(group_labels), datasets=list(p54.DATASETS),
            label_mapping_file=str(LABEL_MAP),
            group_partners_by_mapping=True, skip_bodyId_level=False,
            # The profile cache's legacy rows predate auto partner typing:
            # a <=100-neuron query would reuse them (the 21-type lane skipped
            # the cache at >100 and rebuilt). Force a fresh build from the
            # connection caches so the scores are current.
            use_cache=False, ensure_cache_complete=False,
            generate_heatmaps=True, verbose=True, output_dir=str(cdir))
        result = comp.run()
        crun = Path(result.get("output_path") or result.get("output_folder"))
        if sorted(result.get("type_labels") or []) != sorted(group_labels):
            fail(f"{group}: connectivity type_labels "
                 f"{result.get('type_labels')} != {group_labels}")
        if result.get("bodyid_level_skipped", False):
            fail(f"{group}: connectivity skipped the bodyId level")
        if sorted(result.get("inter_anchors") or []) != sorted(group_labels):
            fail(f"{group}: connectivity inter_anchors "
                 f"{result.get('inter_anchors')} != {group_labels}")
        if result.get("dropped_inter_anchors"):
            fail(f"{group}: connectivity dropped anchors "
                 f"{result.get('dropped_inter_anchors')}")
        cparams = json.loads((crun / "parameters.json").read_text())
        if cparams.get("label_mapping_file") != str(LABEL_MAP):
            fail(f"{group}: connectivity run did not use 53's map")
        if cparams.get("aggregation_level") != "type":
            fail(f"{group}: connectivity lane is not the tier-0 type overlay")
        # gates on the output matrices
        for ds in p54.DATASETS:
            safe_ds = p54.SAFE[ds]
            if len(group_labels) >= 2:
                label_csv = (crun / "intra_dataset" / safe_ds / "results"
                             / "similarity_overall_jaccard.csv")
                frame = pd.read_csv(label_csv, index_col=0)
                if sorted(map(str, frame.index)) != sorted(group_labels):
                    fail(f"{group}/{ds}: connectivity label rows "
                         f"{list(frame.index)} != {group_labels}")
            else:
                # a single queried label has no intra label pair; the
                # comparer skips the type-level matrices by design
                agg_csv = (crun / "intra_dataset" / safe_ds / "results"
                           / "type_avg_bodyid_similarity_jaccard_overall.csv")
                agg = pd.read_csv(agg_csv, index_col=0)
                if agg.shape != (1, 1):
                    fail(f"{group}/{ds}: single-label aggregated profile "
                         f"is {agg.shape}, expected 1x1")
            body_csv = (crun / "intra_dataset" / safe_ds / "results"
                        / "bodyid_similarity_jaccard_overall.csv")
            body = pd.read_csv(body_csv, index_col=0)
            want = {int(b) for label in group_labels
                    for b in per_ds[ds][label]}
            heads = {_bodyid_of(ix) for ix in body.index}
            missing = want - heads
            if missing - {int(ZERO_CONNECTION)}:
                fail(f"{group}/{ds}: bodyId axes miss {sorted(missing)}")
            if any(str(b) == ZERO_CONNECTION for b in missing):
                print(f"[68] {group}/{ds}: zero-connection member absent "
                      f"from the bodyId matrix (expected)")
            # summary from the direct jaccard-overall body matrix
            label_by_id = labels_by_ds[ds]
            for row in _within_between(body, label_by_id, group_labels):
                summary_rows.append({"group": group, "dataset": ds,
                                     "backend": "connectivity",
                                     "cell": f"{PRIMARY_CONN[0]}_"
                                             f"{PRIMARY_CONN[1]}",
                                     **row})
        cross_csv = (crun / "cross_dataset" / "all_types" / "results"
                     / "similarity_overall_jaccard.csv")
        cross = pd.read_csv(cross_csv, index_col=0)
        if sorted(map(str, cross.index)) != sorted(group_labels):
            fail(f"{group}: cross overview rows "
                 f"{list(cross.index)} != {group_labels}")
        if not (crun / "report.html").is_file():
            fail(f"{group}: connectivity report missing")
        runs[f"{group}|connectivity"] = {
            "group": group, "run_folder": str(crun.relative_to(DELIVERABLE)),
            "parameters": {k: cparams.get(k) for k in (
                "datasets", "label_mapping_file", "aggregation_level",
                "group_partners_by_mapping", "top_k", "top_m",
                "min_synapse_threshold", "direction", "inter_anchors",
                "dropped_inter_anchors")},
            "type_labels": list(result.get("type_labels") or []),
            "profile_cache_bypassed": True,
            "report": str(crun.relative_to(DELIVERABLE) / "report.html"),
            "core": _core_inventory(crun, p54.CORE_GLOBS),
        }
        gates.append(f"{group}: connectivity type labels/anchors = the "
                     "group labels; bodyId matrices cover the group members; "
                     "profiles rebuilt from the connection caches")
        print(f"[68] connectivity folder: {crun}")

        # ---- morphology: suite, both methods, matched-label cross --------
        mdir = DELIVERABLE / "morphology" / safe_group
        subset = (DELIVERABLE / "maps"
                  / f"{safe_group}_LabelMapper.json")
        suite = MultiDatasetMorphComparer(
            datasets=list(p54.DATASETS), query=list(group_labels),
            method="both", aggregation_level=spec["morph_level"],
            custom_mapping_file=str(subset)
            if spec["morph_level"] == "custom" else None,
            label_mapping_file=str(LABEL_MAP),
            max_members_per_type=50, max_total_neurons=300, null_k=200,
            visualize=False, intra_visualize=False,
            fetch_online=True, use_cache=True,
            generate_heatmaps=True, show_figures=False,
            output_dir=str(mdir), verbose=True)
        mresult = suite.run()
        mrun = Path(mresult["output_folder"])
        mparams = json.loads((mrun / "parameters.json").read_text())
        if mparams.get("aggregation_level_intra") != spec["morph_level"]:
            fail(f"{group}: morphology level "
                 f"{mparams.get('aggregation_level_intra')} != "
                 f"{spec['morph_level']}")
        if mparams.get("methods_intra") != METHODS:
            fail(f"{group}: morphology methods {mparams.get('methods_intra')}")
        if mparams.get("label_mapping_file") != str(LABEL_MAP):
            fail(f"{group}: morphology cross did not use 53's map")
        if spec["morph_level"] == "custom" and \
                mparams.get("custom_mapping_file") != str(subset):
            fail(f"{group}: morphology intra did not use the group subset")
        cross_params = mparams.get("cross_parameters") or {}
        if cross_params.get("overview_kind") != "matched_label" or \
                cross_params.get("type_level_view") != "labeltype":
            fail(f"{group}: morphology cross is not the matched-label / "
                 "label-level contract")
        overview = pd.read_csv(mrun / "cross_dataset" / "overview.csv")
        if sorted(map(str, overview["label"])) != sorted(group_labels):
            fail(f"{group}: morphology matched overview rows "
                 f"{list(overview['label'])} != {group_labels}")
        mreport = mrun / "cross_dataset" / "report.html"
        if not mreport.is_file() or \
                "morph_labeltype_matrix.csv" not in mreport.read_text(
                    encoding="utf-8"):
            fail(f"{group}: morphology cross report missing the label view")
        for ds in p54.DATASETS:
            abbr = p55.ABBREV[ds]
            body_csv = (mrun / "intra_dataset" / abbr / "bodyid_level"
                        / "bodyid_similarity_vector_v2.csv")
            body = pd.read_csv(body_csv, index_col=0)
            want = {int(b) for label in group_labels
                    for b in per_ds[ds][label]}
            heads = {_bodyid_of(ix) for ix in body.index}
            if heads != want:
                fail(f"{group}/{ds}: morphology bodyId axes "
                     f"{len(heads)} != group members {len(want)}")
            if spec["morph_level"] == "custom":
                group_csv = (mrun / "intra_dataset" / abbr / "group_level"
                             / "group_similarity_vector_v2.csv")
                group_matrix = pd.read_csv(group_csv, index_col=0)
                if sorted(map(str, group_matrix.index)) != sorted(group_labels):
                    fail(f"{group}/{ds}: morphology group rows "
                         f"{list(group_matrix.index)} != {group_labels}")
            label_by_id = labels_by_ds[ds]
            for row in _within_between(body, label_by_id, group_labels):
                summary_rows.append({"group": group, "dataset": ds,
                                     "backend": "morphology",
                                     "cell": "vector_v2_intra", **row})
            nblast_csv = (mrun / "intra_dataset" / abbr / "bodyid_level"
                          / "bodyid_similarity_nblast.csv")
            nblast = pd.read_csv(nblast_csv, index_col=0)
            for row in _within_between(nblast, label_by_id, group_labels):
                summary_rows.append({"group": group, "dataset": ds,
                                     "backend": "morphology",
                                     "cell": "nblast_intra", **row})
        runs[f"{group}|morphology"] = {
            "group": group, "run_folder": str(mrun.relative_to(DELIVERABLE)),
            "level": spec["morph_level"],
            "custom_mapping_file": (
                str(subset.relative_to(DELIVERABLE))
                if spec["morph_level"] == "custom" else None),
            "methods": list(mparams.get("methods_intra") or []),
            "resolved_population": mparams.get("resolved_population"),
            "report": str(mrun.relative_to(DELIVERABLE) / "report.html"),
            "cross_report": str(mrun.relative_to(DELIVERABLE)
                                / "cross_dataset" / "report.html"),
            "core": _core_inventory(mrun, SUITE_CORE_GLOBS),
        }
        gates.append(f"{group}: morphology suite level/methods/maps; "
                     "matched overview and label-level type view")
        print(f"[68] morphology folder: {mrun}")

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(DELIVERABLE / "tables" / "within_between_summary.csv",
                   index=False)
    print(f"[68] within/between summary rows: {len(summary)}")

    # ---- hub report ---------------------------------------------------
    def _table(df):
        return df.to_html(index=False, na_rep="—", border=0,
                          classes="mapping-table", float_format=lambda x:
                          f"{x:.4f}" if isinstance(x, float) else str(x))

    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Standalone clock-type comparisons (direct runs)</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1500px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}a{color:#1a5fb4}</style></head><body>",
        "<h1>Standalone clock-type comparisons — direct runs</h1>",
        "<p class='note'>Fresh runs of the current UI backends for "
        "<b>APDN3</b> (bodyId-level comparison), <b>s-CPDN3A-E</b> and "
        "<b>s-CPDN3B/C/D</b>, all three volumes. Each connectivity folder is "
        "a 54-style tier-0 label-overlay run; each morphology folder is a "
        "55-style multi-dataset suite with both methods and the matched-label "
        "cross view. Open the six run reports below.</p>",
    ]
    for group, spec in GROUPS.items():
        lines.append(f"<h2>{group}</h2>")
        lines.append("<p class='note'>Labels: "
                     + ", ".join(spec["labels"]) + "</p>")
        c = runs[f"{group}|connectivity"]
        m = runs[f"{group}|morphology"]
        lines.append("<ul>")
        lines.append(f"<li>Connectivity: <a href='{c['report']}'>"
                     f"{c['run_folder']}/report.html</a> — tier-0 label "
                     "overlay, bodyId level, matched-label cross.</li>")
        lines.append(f"<li>Morphology: <a href='{m['report']}'>"
                     f"{m['run_folder']}/report.html</a> — suite, "
                     f"{m['level']} intra, both methods; cross: "
                     f"<a href='{m['cross_report']}'>cross_dataset/report.html</a>"
                     " (LabelMapper type cards + matched-label overview).</li>")
        lines.append("</ul>")
        sub = summary[summary["group"] == group]
        lines.append("<h3>Direct within/between summary (group subset)</h3>")
        lines.append(_table(sub))
    lines.append("<p class='note'>The summary uses only the direct group "
                 "bodyId matrices: within = both endpoints in the label; "
                 "between = the label against the other labels of the group. "
                 "The 21-type census's between/outside pools are not used "
                 "here.</p>")
    lines.append("</body></html>")
    (DELIVERABLE / "report.html").write_text("\n".join(lines),
                                             encoding="utf-8")

    # ---- README -------------------------------------------------------
    readme = [
        "# Standalone clock-type comparisons — direct runs",
        "",
        "Fresh comparisons of the current UI backends for the low-intra-type",
        "groups, all three volumes:",
        "",
        "| group | labels | connectivity | morphology intra level |",
        "| --- | --- | --- | --- |",
    ]
    for group, spec in GROUPS.items():
        readme.append(f"| {group} | {', '.join(spec['labels'])} | "
                      "tier-0 label overlay, bodyId ON | "
                      f"{spec['morph_level']} |")
    readme += [
        "",
        "## Contents",
        "",
        "- `report.html` — hub linking the six run reports and the direct",
        "  within/between summary; `open_report_in_chrome.command` serves it",
        "  on localhost for Chrome.",
        "- `connectivity/<GROUP>/profiling_…/` — 54-style run: the group's",
        "  label matrices for multi-label groups (`similarity_{direction}_{"
        "metric}.csv`; a single-label group has no intra label pair, so its",
        "  bodyId matrices and 1x1 aggregated profile are the comparison);",
        "  bodyId matrices (`bodyid_similarity_{metric}_{direction}.csv`),",
        "  profiles, matched-label cross overview and reports.",
        "- `morphology/<GROUP>/morphology_comparison_…/` — 55-style suite:",
        "  intra `group_level/` (custom groups) and `bodyid_level/` per",
        "  volume, both methods, the six ordered cross pairs with the",
        "  LabelMapper label matrix and matched-label overview.",
        "- `maps/<GROUP>_LabelMapper.json` — the group-only preset used by",
        "  the morphology custom intra phase (the cross uses 53's full map).",
        "- `tables/within_between_summary.csv` — the direct group bodyId",
        "  matrices' per-label within/between means (connectivity jaccard",
        "  overall; morphology vector_v2 and NBLAST).",
        "",
        "## Notes",
        "",
        "These are new runs, not extractions: the connectivity runs use the",
        "full 53 map as the tier-0 label overlay and the partner fold, and",
        "bypass the profile cache so every profile is rebuilt under the",
        "current auto partner typing (the 21-type lane skipped the cache at",
        ">100 neurons; a small query would otherwise reuse legacy rows whose",
        "partners stay `untyped`). The",
        "morphology suites use the group-only custom preset for the intra",
        "rows and the full map for the cross labels. BANC's zero-connection",
        "neuron `720575941487532610` is absent from the connectivity bodyId",
        "matrices by design (no profile) and present in the morphology",
        "matrices. The within/between summary's `between` pool is the other",
        "labels of the group, so it answers the group's internal contrasts,",
        "not the 21-type census's whole-matrix contrast.",
        "",
    ]
    (DELIVERABLE / "README.md").write_text("\n".join(readme),
                                            encoding="utf-8")
    launcher = DELIVERABLE / "open_report_in_chrome.command"
    launcher.write_text(
        "#!/bin/zsh\n"
        "set -e\n"
        'cd "$(dirname "$0")"\n'
        'PORT=$(python3 - <<\'PY\'\n'
        "import socket\n"
        "s = socket.socket(); s.bind(('127.0.0.1', 0))\n"
        "print(s.getsockname()[1]); s.close()\n"
        "PY\n"
        ")\n"
        'nohup python3 -m http.server "$PORT" --bind 127.0.0.1 '
        ">/tmp/drocat_standalone_server.log 2>&1 &\n"
        "sleep 1\n"
        'open -a "Google Chrome" "http://127.0.0.1:$PORT/report.html" '
        '2>/dev/null || open "http://127.0.0.1:$PORT/report.html"\n',
        encoding="utf-8")
    launcher.chmod(0o755)

    # ---- record -------------------------------------------------------
    record = be.new_record(
        f"{be.PRODUCER}-standalone-clock-type-comparisons-direct-"
        f"{args.stamp}")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/68_standalone_clock_type_comparisons.py",
        "method": "direct backend runs (54 tier-0 connectivity; 55 "
                  "multi-dataset morphology suite), no extraction",
        "deliverable_dir": str(DELIVERABLE.relative_to(be.PROJECT)),
        "groups": {group: spec for group, spec in GROUPS.items()},
        "label_map": {
            "path": str(LABEL_MAP.relative_to(be.PROJECT)),
            "sha256": sha256(LABEL_MAP),
        },
        "runs": runs,
        "summary_rows": len(summary),
        "gates": gates,
        "outputs": _core_inventory(
            DELIVERABLE, ["README.md", "report.html",
                          "open_report_in_chrome.command", "maps/*.json",
                          "tables/*.csv"]),
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    print(f"[68] deliverables: {DELIVERABLE}")
    print(f"[68] record: {record}")
    print("[68] ALL GATES GREEN")


if __name__ == "__main__":
    main()
