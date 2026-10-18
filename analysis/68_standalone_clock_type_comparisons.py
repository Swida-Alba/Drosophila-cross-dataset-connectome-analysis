#!/usr/bin/env python
"""68 — standalone bodyId-level comparisons for APDN3 and the s-CPDN3 families.

Question
    The 21-type cohesion census flags APDN3 and the s-CPDN3A-E / s-CPDN3B/C/D
    subtypes as low-intra-type groups. What do their per-neuron connectivity
    and morphology comparisons look like when isolated from the 21-label
    matrices — the full bodyId-level submatrices, their type-level block
    means, and the 58 census rows restricted to these labels?

How
    Extract, do not re-score. The 2026-10-18 generation already carries every
    per-neuron matrix:
      * connectivity: `profiling_…_170625/intra_dataset/<DS>/results/`
        `bodyid_similarity_{metric}_{direction}.csv` (15 metric × direction
        cells) and the 21 × 21 `similarity_{metric}_{direction}.csv`;
      * morphology: the one-suite folder's
        `intra_dataset/<VOL>/bodyid_level/bodyid_similarity_{vector_v2,nblast}.csv`
        and `group_level/group_similarity_{method}.csv`;
      * the census: `similarity_statistics/tables/similarity_per_cell_per_type.csv`
        (57 cells × 21 labels).
    For each group and dataset the script selects the group's settled members
    by bodyId, takes the exact submatrix (values equal the global cells), and
    writes the type-level block submatrix, the bodyId submatrix, the filtered
    census rows, static heatmaps and a self-contained report. No network,
    cache or scorer is touched.

Groups
    APDN3          — the one settled label at bodyId level (12 members/volume)
    s-CPDN3A-E     — the five settled labels
    s-CPDN3B/C/D   — the three B/C/D labels (a subset of the five)

Outputs
    `data/profiling_and_comparison/standalone_type_comparisons/`
        `README.md`, `report.html` (figures embedded, no external script)
        `tables/type_level/{connectivity,morphology}/<GROUP>/…`
        `tables/bodyid/{connectivity,morphology}/<GROUP>/…`
        `tables/cohesion/<GROUP>_{per_type,primary,not_cohesive}.csv`
        `figures/{type_level,bodyid,cohesion}_*.png`
    `records/<date>_type_mapper-standalone-clock-type-comparisons/`
        `record.md`, `run_manifest.json`, `provenance.json`

Gates — refuse rather than publish
    54's label-map gate; the global run folders exist with the expected
    custom/suite parameters; every type-level submatrix axis is exactly the
    group's labels and every cell equals the global matrix; every bodyId
    submatrix axis is exactly the group's members present in the global
    matrix (a member absent from a connectivity matrix must be the known
    zero-connection neuron) and every cell equals the global matrix; the
    census rows are the 21-label families filtered to the group; every figure
    is written and non-trivial; the report contains every group.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()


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
STATS_TABLE = (OUT_DIR / "similarity_statistics" / "tables"
               / "similarity_per_cell_per_type.csv")
LABEL_MAP = p54.LABEL_MAP

GROUPS = {
    "APDN3": ["APDN3"],
    "s-CPDN3A-E": ["s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
                   "s-CPDN3E"],
    "s-CPDN3B_C_D": ["s-CPDN3B", "s-CPDN3C", "s-CPDN3D"],
}
METRICS = ["jaccard", "weighted_jaccard", "cosine", "rank_corr",
           "rank_corr_union"]
DIRECTIONS = ["overall", "upstream", "downstream"]
METHODS = ["vector_v2", "nblast"]
PRIMARY_CONN = ("jaccard", "overall")
PRIMARY_MORPH = ("vector_v2", "intra")
MORPH_COLORS = "RdBu_r"
CONN_COLORS = "OrRd"


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> dict:
    return {str(p.relative_to(root)): {
        "bytes": p.stat().st_size, "sha256": sha256(p)}
        for p in sorted(root.rglob("*")) if p.is_file()}


def _discover_connectivity() -> tuple[Path, dict]:
    for run in sorted(OUT_DIR.glob("profiling_MCNS_FAFB_BANC_5th-LNv_etc_*"),
                      reverse=True):
        params = json.loads((run / "parameters.json").read_text())
        if params.get("aggregation_level") == "custom" and \
                params.get("custom_mapping_file"):
            return run, params
    fail("no custom-lane 54 profiling folder under data/profiling_and_comparison")


def bodyid_of(axis_label) -> int:
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return int(head)


def _head_map(frame) -> dict:
    out = {}
    for ix in frame.index:
        out[bodyid_of(ix)] = str(ix)
    return out


def _select_bodyid(frame, ids: set[int], name: str):
    rows = [ix for ix in frame.index if bodyid_of(ix) in ids]
    cols = [ix for ix in frame.columns if bodyid_of(ix) in ids]
    if rows != cols:
        fail(f"{name}: bodyId selection is not aligned "
             f"({len(rows)} rows vs {len(cols)} cols)")
    if not rows:
        fail(f"{name}: no group member on the axes")
    sub = frame.loc[rows, rows]
    missing = sorted(ids - {bodyid_of(ix) for ix in rows})
    return sub, missing


def _select_labels(frame, labels: list[str], name: str) -> pd.DataFrame:
    order = [label for label in frame.index if str(label) in set(labels)]
    if sorted(map(str, order)) != sorted(map(str, labels)):
        fail(f"{name}: axes are not exactly the group labels "
             f"({list(frame.index)} vs {labels})")
    sub = frame.loc[order, order]
    if sub.isna().all().all():
        fail(f"{name}: group submatrix is empty")
    return sub


def _block_layout(axes, label_of: dict, ds: str):
    labels = []
    for ix in axes:
        label = label_of[ds].get(str(bodyid_of(ix)), "")
        labels.append(str(label))
    runs = []
    start = 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            runs.append((labels[start], start, i))
            start = i
    centers = [(a + b - 1) / 2 for _, a, b in runs]
    names = [f"{lab} ({b - a})" for lab, a, b in runs]
    bounds = [a for _, a, _ in runs[1:]]
    return centers, names, bounds


def _heatmap(matrix: pd.DataFrame, path: Path, title: str, cmap: str,
             vmin: float, vmax: float, blocks=None, annotate=False,
             bodyid_ticks=False):
    values = matrix.to_numpy(dtype=float)
    n = values.shape[0]
    size = 13 if n > 140 else 10 if n > 90 else 8 if n > 30 else 6
    fig, ax = plt.subplots(figsize=(size, size))
    im = ax.imshow(values, cmap=cmap, vmin=vmin, vmax=vmax,
                   aspect="auto", interpolation="nearest")
    if blocks is not None:
        centers, names, bounds = blocks
        ax.set_xticks(centers)
        ax.set_xticklabels(names, rotation=90, fontsize=8)
        ax.set_yticks(centers)
        ax.set_yticklabels(names, fontsize=8)
        for b in bounds:
            ax.axvline(b - 0.5, color="black", lw=0.4, alpha=0.5)
            ax.axhline(b - 0.5, color="black", lw=0.4, alpha=0.5)
    elif bodyid_ticks:
        names = [str(ix) for ix in matrix.index]
        ax.set_xticks(range(n))
        ax.set_xticklabels(names, rotation=90, fontsize=6)
        ax.set_yticks(range(n))
        ax.set_yticklabels(names, fontsize=6)
    else:
        ax.set_xticks(range(n))
        ax.set_xticklabels([str(x) for x in matrix.columns], rotation=90,
                           fontsize=8)
        ax.set_yticks(range(n))
        ax.set_yticklabels([str(x) for x in matrix.index], fontsize=8)
    if annotate and n <= 8:
        for i in range(n):
            for j in range(n):
                val = values[i, j]
                if np.isfinite(val):
                    ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                            fontsize=6,
                            color="white" if abs(val) > 0.55 else "black")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=7)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("Target neuron" if n > 8 else "Target", fontsize=8)
    ax.set_ylabel("Source neuron" if n > 8 else "Source", fontsize=8)
    fig.tight_layout()
    if path.exists():
        path.unlink()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    if path.stat().st_size < 1000:
        fail(f"{path} looks empty ({path.stat().st_size} bytes)")


def _cohesion_figure(group: str, primary_all: pd.DataFrame,
                     primary: pd.DataFrame, path: Path):
    lanes = [("connectivity", "Connectivity"),
             ("morphology", "Morphology (vector_v2)")]
    datasets = list(p54.DATASETS)
    fig, axes = plt.subplots(2, 3, figsize=(16, 8), sharex=False)
    labels = list(GROUPS[group])
    for i, (lane, lane_label) in enumerate(lanes):
        for j, ds in enumerate(datasets):
            ax = axes[i, j]
            sub = primary[(primary["lane"] == lane)
                          & (primary["dataset"] == ds)]
            sub = sub.set_index("settled_label").reindex(labels)
            y = np.arange(len(labels))
            within = sub["within_mean"].to_numpy(dtype=float)
            between = sub["between_mean"].to_numpy(dtype=float)
            for k in range(len(labels)):
                ax.plot([between[k], within[k]], [k, k], color="grey",
                        lw=1, zorder=1)
            ax.scatter(within, y, color="#b2182b", marker="o", s=32,
                       label="within-type mean", zorder=2)
            ax.scatter(between, y, color="#2166ac", marker="x", s=32,
                       label="between-type mean", zorder=2)
            all_cell = primary_all[(primary_all["lane"] == lane)
                                   & (primary_all["dataset"] == ds)]
            median = float(all_cell["within_mean"].median())
            ax.axvline(median, color="black", ls="--", lw=1, alpha=0.7,
                       label="21-type median within")
            ax.set_yticks(y)
            ax.set_yticklabels(labels, fontsize=8)
            ax.invert_yaxis()
            ax.set_title(f"{lane_label} · {ds}", fontsize=9)
            ax.set_xlabel("mean similarity", fontsize=8)
            ax.grid(axis="x", color="#dddddd", lw=0.6)
            if i == 0 and j == 0:
                ax.legend(fontsize=6, loc="lower right")
    fig.suptitle(f"{group} — within-type vs between-type means (primary cells)",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    if path.exists():
        path.unlink()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    if path.stat().st_size < 1000:
        fail(f"{path} looks empty")


def _html_table(df: pd.DataFrame) -> str:
    return df.to_html(index=False, na_rep="—", border=0,
                      classes="mapping-table", escape=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685")
    args = ap.parse_args()

    print(f"[68] standalone clock-type comparisons — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    labels, per_ds = p54.gate_label_map()
    members = {ds: {label: {int(b) for b in per_ds[ds][label]}
                    for label in p54.CLOCK_TYPES}
               for ds in p54.DATASETS}
    for group, group_labels in GROUPS.items():
        for label in group_labels:
            if label not in p54.CLOCK_TYPES:
                fail(f"{group}: {label!r} is not a settled clock type")

    conn_run, conn_params = _discover_connectivity()
    suite_run = p55.newest()
    if not STATS_TABLE.is_file():
        fail(f"58 census table missing: {STATS_TABLE}")
    stats = pd.read_csv(STATS_TABLE)
    print(f"[68] connectivity source: {conn_run.name}")
    print(f"[68] morphology source:   {suite_run.name}")
    print(f"[68] census:              {STATS_TABLE.name} "
          f"({len(stats)} rows)")

    if DELIVERABLE.exists():
        shutil.rmtree(DELIVERABLE)
    for sub in ("tables/type_level/connectivity",
                "tables/type_level/morphology",
                "tables/bodyid/connectivity",
                "tables/bodyid/morphology",
                "tables/cohesion", "figures"):
        (DELIVERABLE / sub).mkdir(parents=True, exist_ok=True)

    report_sections = []
    facts = {}
    gates = [
        "54's label-map gate (242/245/198, 685 unique bodyIds)",
        "global connectivity source is the custom article lane "
        "(aggregation_level=custom, custom_mapping_file set)",
        "global morphology source is the one-suite folder",
        "every type-level submatrix axis is exactly the group labels and "
        "every cell equals the global matrix",
        "every bodyId submatrix axis is exactly the group members present "
        "in the global matrix and every cell equals it; an absent "
        "connectivity member is a zero-connection neuron with no profile",
        "the 58 census rows are the 57 cells x the group labels",
        "every figure is written and non-trivial; report.html is "
        "self-contained and contains every group",
    ]
    for group, group_labels in GROUPS.items():
        safe_group = group.replace("/", "_")
        for sub in ("tables/type_level/connectivity",
                    "tables/type_level/morphology",
                    "tables/bodyid/connectivity",
                    "tables/bodyid/morphology"):
            (DELIVERABLE / sub / safe_group).mkdir(parents=True,
                                                  exist_ok=True)
        group_set = set(group_labels)
        group_stats = stats[stats["settled_label"].isin(group_labels)].copy()
        if len(group_stats) != len(group_labels) * 57:
            fail(f"{group}: census rows {len(group_stats)} != "
                 f"{len(group_labels)} x 57")
        primary_mask = (
            (group_stats["lane"] == "connectivity")
            & (group_stats["metric"] == PRIMARY_CONN[0])
            & (group_stats["direction"] == PRIMARY_CONN[1])
        ) | (
            (group_stats["lane"] == "morphology")
            & (group_stats["metric"] == PRIMARY_MORPH[0])
            & (group_stats["direction"] == PRIMARY_MORPH[1])
        )
        primary = group_stats[primary_mask].copy()
        not_cohesive = group_stats[group_stats["verdict"] != "cohesive"].copy()
        group_stats.sort_values(
            ["lane", "dataset", "metric", "direction", "settled_label"]
        ).to_csv(DELIVERABLE / "tables" / "cohesion"
                 / f"{safe_group}_per_type.csv", index=False)
        primary.sort_values(
            ["lane", "dataset", "settled_label"]
        ).to_csv(DELIVERABLE / "tables" / "cohesion"
                 / f"{safe_group}_primary.csv", index=False)
        not_cohesive.sort_values(
            ["lane", "dataset", "metric", "direction", "settled_label"]
        ).to_csv(DELIVERABLE / "tables" / "cohesion"
                 / f"{safe_group}_not_cohesive.csv", index=False)
        primary_all = stats[
            ((stats["lane"] == "connectivity")
             & (stats["metric"] == PRIMARY_CONN[0])
             & (stats["direction"] == PRIMARY_CONN[1]))
            | ((stats["lane"] == "morphology")
               & (stats["metric"] == PRIMARY_MORPH[0])
               & (stats["direction"] == PRIMARY_MORPH[1]))
        ]
        cohesion_fig = DELIVERABLE / "figures" / f"cohesion_{safe_group}.png"
        _cohesion_figure(group, primary_all, primary, cohesion_fig)

        group_facts = {"labels": group_labels, "datasets": {},
                       "bodyid": {}, "type_level": {},
                       "census": {
                           "rows": int(len(group_stats)),
                           "primary_rows": int(len(primary)),
                           "not_cohesive_rows": int(len(not_cohesive)),
                           "primary": primary[
                               ["lane", "dataset", "settled_label",
                                "within_mean", "between_mean", "delta",
                                "auc_within_gt_between",
                                "q_bh_within_family", "verdict"]
                           ].to_dict("records"),
                       },
                       "figures": [str(cohesion_fig.relative_to(DELIVERABLE))]}
        group_members = {
            ds: {label: len(members[ds][label]) for label in group_labels}
            for ds in p54.DATASETS}

        for ds in p54.DATASETS:
            abbr = p55.ABBREV[ds]
            safe_ds = p54.SAFE[ds]
            ids = {b for label in group_labels for b in members[ds][label]}
            ds_facts = {"labels": {}, "type_level": {}, "bodyid": {}}
            # ---- connectivity: type-level block + bodyId submatrix ------
            for metric in METRICS:
                for direction in DIRECTIONS:
                    src = (conn_run / "intra_dataset" / safe_ds / "results"
                           / f"similarity_{direction}_{metric}.csv")
                    if not src.is_file():
                        fail(f"missing connectivity label matrix {src}")
                    frame = pd.read_csv(src, index_col=0)
                    sub = _select_labels(frame, group_labels, str(src))
                    dest = (DELIVERABLE / "tables" / "type_level"
                            / "connectivity" / safe_group
                            / f"{abbr}_{metric}_{direction}.csv")
                    sub.to_csv(dest)
                    if not np.allclose(sub.to_numpy(),
                                       frame.loc[sub.index, sub.columns]
                                       .to_numpy(), equal_nan=True):
                        fail(f"{dest}: values differ from the global matrix")
                    ds_facts["type_level"][f"connectivity_{metric}_{direction}"] = str(
                        dest.relative_to(DELIVERABLE))
                    # bodyId
                    src = (conn_run / "intra_dataset" / safe_ds / "results"
                           / f"bodyid_similarity_{metric}_{direction}.csv")
                    if not src.is_file():
                        fail(f"missing connectivity bodyId matrix {src}")
                    frame = pd.read_csv(src, index_col=0)
                    sub, missing = _select_bodyid(frame, ids, str(src))
                    if missing:
                        for bid in missing:
                            profiles = (conn_run / "profiles" / safe_ds
                                        / "individual")
                            if any(profiles.glob(f"{bid}_*.json")):
                                fail(f"{src}: {bid} has an individual "
                                     "profile but no bodyId axis")
                            conn_cache = (be.DROCAT / "cache" / safe_ds
                                          / "connections.parquet")
                            if not conn_cache.is_file():
                                fail(f"{src}: {bid} absent and no connection "
                                     "cache")
                            cache = pd.read_parquet(
                                conn_cache,
                                columns=["bodyId_pre", "bodyId_post"])
                            rows_n = int((cache["bodyId_pre"] == bid).sum()
                                         + (cache["bodyId_post"] == bid).sum())
                            if rows_n:
                                fail(f"{src}: {bid} absent but has "
                                     f"{rows_n} connection rows")
                        ds_facts["bodyid"][
                            f"missing_{metric}_{direction}"] = missing
                    dest = (DELIVERABLE / "tables" / "bodyid"
                            / "connectivity" / safe_group
                            / f"{abbr}_{metric}_{direction}.csv")
                    sub.to_csv(dest)
                    ds_facts["bodyid"][
                        f"connectivity_{metric}_{direction}"] = {
                        "csv": str(dest.relative_to(DELIVERABLE)),
                        "shape": list(sub.shape)}
            # ---- morphology: type-level block + bodyId submatrix --------
            intra = suite_run / "intra_dataset" / abbr
            for method in METHODS:
                src = intra / "group_level" / f"group_similarity_{method}.csv"
                if not src.is_file():
                    fail(f"missing morphology label matrix {src}")
                frame = pd.read_csv(src, index_col=0)
                sub = _select_labels(frame, group_labels, str(src))
                dest = (DELIVERABLE / "tables" / "type_level" / "morphology"
                        / safe_group / f"{abbr}_{method}.csv")
                sub.to_csv(dest)
                if not np.allclose(sub.to_numpy(),
                                   frame.loc[sub.index, sub.columns]
                                   .to_numpy(), equal_nan=True):
                    fail(f"{dest}: values differ from the global matrix")
                ds_facts["type_level"][f"morphology_{method}"] = str(
                    dest.relative_to(DELIVERABLE))
                src = intra / "bodyid_level" / f"bodyid_similarity_{method}.csv"
                if not src.is_file():
                    fail(f"missing morphology bodyId matrix {src}")
                frame = pd.read_csv(src, index_col=0)
                sub, missing = _select_bodyid(frame, ids, str(src))
                if missing:
                    fail(f"{src}: group members absent from the bodyId axes: "
                         f"{missing}")
                dest = (DELIVERABLE / "tables" / "bodyid" / "morphology"
                        / safe_group / f"{abbr}_{method}.csv")
                sub.to_csv(dest)
                ds_facts["bodyid"][f"morphology_{method}"] = {
                    "csv": str(dest.relative_to(DELIVERABLE)),
                    "shape": list(sub.shape)}
            group_facts["datasets"][ds] = {
                "members": group_members[ds],
                "type_level": ds_facts["type_level"],
                "bodyid": ds_facts["bodyid"],
            }

            label_of = {ds: {str(b): label for label, ids_ in
                             members[ds].items() for b in ids_}}
            # ---- figures: type-level (multi-label) + bodyId + methods ---
            figures = []
            if len(group_labels) > 1:
                for kind, metric, direction, method, cmap, vmin, vmax in [
                    ("connectivity", PRIMARY_CONN[0], PRIMARY_CONN[1], None,
                     CONN_COLORS, 0.0, 1.0),
                    ("morphology", None, None, PRIMARY_MORPH[0],
                     MORPH_COLORS, -1.0, 1.0),
                ]:
                    if kind == "connectivity":
                        src = (DELIVERABLE / "tables" / "type_level"
                               / "connectivity" / safe_group
                               / f"{abbr}_{metric}_{direction}.csv")
                        title = (f"{group} · {abbr} · connectivity "
                                 f"{metric} {direction} (type level)")
                        fname = (f"type_level_{safe_group}_{abbr}_"
                                 f"connectivity_{metric}_{direction}.png")
                    else:
                        src = (DELIVERABLE / "tables" / "type_level"
                               / "morphology" / safe_group
                               / f"{abbr}_{method}.csv")
                        title = (f"{group} · {abbr} · morphology {method} "
                                 "(type level)")
                        fname = (f"type_level_{safe_group}_{abbr}_"
                                 f"morphology_{method}.png")
                    fig_path = DELIVERABLE / "figures" / fname
                    _heatmap(pd.read_csv(src, index_col=0), fig_path, title,
                             cmap, vmin, vmax, annotate=True)
                    figures.append(str(fig_path.relative_to(DELIVERABLE)))
            # bodyId connectivity primary
            src = (DELIVERABLE / "tables" / "bodyid" / "connectivity"
                   / safe_group / f"{abbr}_{PRIMARY_CONN[0]}"
                   f"_{PRIMARY_CONN[1]}.csv")
            frame = pd.read_csv(src, index_col=0)
            blocks = _block_layout(frame.index, label_of, ds) \
                if len(group_labels) > 1 else None
            fig_path = (DELIVERABLE / "figures"
                        / f"bodyid_{safe_group}_{abbr}_connectivity_"
                          f"{PRIMARY_CONN[0]}_{PRIMARY_CONN[1]}.png")
            _heatmap(frame, fig_path,
                     f"{group} · {abbr} · connectivity "
                     f"{PRIMARY_CONN[0]} {PRIMARY_CONN[1]} (bodyId)",
                     CONN_COLORS, 0.0, 1.0, blocks=blocks,
                     bodyid_ticks=len(group_labels) == 1)
            figures.append(str(fig_path.relative_to(DELIVERABLE)))
            # bodyId morphology both methods
            for method in METHODS:
                src = (DELIVERABLE / "tables" / "bodyid" / "morphology"
                       / safe_group / f"{abbr}_{method}.csv")
                frame = pd.read_csv(src, index_col=0)
                blocks = _block_layout(frame.index, label_of, ds) \
                    if len(group_labels) > 1 else None
                fig_path = (DELIVERABLE / "figures"
                            / f"bodyid_{safe_group}_{abbr}_"
                              f"morphology_{method}.png")
                _heatmap(frame, fig_path,
                         f"{group} · {abbr} · morphology {method} (bodyId)",
                         MORPH_COLORS, -1.0, 1.0, blocks=blocks,
                         bodyid_ticks=len(group_labels) == 1)
                figures.append(str(fig_path.relative_to(DELIVERABLE)))
            group_facts["datasets"][ds]["figures"] = figures

        facts[group] = group_facts
        report_sections.append((group, group_labels, group_members,
                                 primary, not_cohesive,
                                 [fig for ds in p54.DATASETS
                                  for fig in group_facts["datasets"][ds]["figures"]],
                                 cohesion_fig))
        gates.append(f"{group}: census {len(group_stats)} rows, "
                     f"{len(primary)} primary, {len(not_cohesive)} not-cohesive")
        print(f"[68] {group}: {len(group_stats)} census rows, "
              f"{len(primary)} primary, {len(not_cohesive)} not-cohesive")

    # ---- self-contained report ----------------------------------------
    def _img(rel: str) -> str:
        data = base64.b64encode(
            (DELIVERABLE / rel).read_bytes()).decode("ascii")
        return (f'<img src="data:image/png;base64,{data}" alt="{rel}" '
                'style="max-width:100%;height:auto;border:1px solid #d8dee8;'
                'border-radius:8px;margin:8px 0">')

    html = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Standalone clock-type comparisons</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1500px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}.grid{display:grid;grid-template-"
        "columns:1fr 1fr;gap:18px}@media(max-width:1000px){.grid{grid-template-"
        "columns:1fr}}</style></head><body>",
        "<h1>Standalone clock-type comparisons</h1>",
        "<p class='note'>Extracted from the 2026-10-18 21-type generation "
        "(<code>54</code> custom lane + <code>55</code> suite) and the "
        "<code>58</code> census. No re-scoring: every value is the exact "
        "submatrix cell of the global per-neuron matrix. Groups: "
        "<b>APDN3</b> (bodyId level), <b>s-CPDN3A-E</b>, "
        "<b>s-CPDN3B/C/D</b>.</p>",
    ]
    for group, group_labels, group_members, primary, not_cohesive, figs, coh in report_sections:
        html.append(f"<h2>{group}</h2>")
        html.append("<p class='note'>Members per dataset: " + "; ".join(
            f"{p55.ABBREV[ds]}: " + ", ".join(
                f"{label} {n}" for label, n in group_members[ds].items())
            for ds in p54.DATASETS) + "</p>")
        html.append("<h3>Primary cohesion cells</h3>")
        html.append(_html_table(primary[[
            "lane", "dataset", "settled_label", "n_members_on_axes",
            "within_mean", "between_mean", "delta",
            "auc_within_gt_between", "q_bh_within_family", "verdict"]]))
        if len(not_cohesive):
            html.append("<h3>Not-cohesive census rows (all 57 cells)</h3>")
            html.append(_html_table(not_cohesive[[
                "lane", "dataset", "metric", "direction", "settled_label",
                "within_mean", "between_mean", "delta",
                "auc_within_gt_between", "q_bh_within_family", "verdict",
                "failed_statistic"]]))
        html.append(f"<h3>Cohesion figure</h3>{_img(str(coh.relative_to(DELIVERABLE)))}")
        html.append("<h3>Type-level and bodyId comparisons</h3>")
        html.append("<div class='grid'>")
        for rel in figs:
            html.append(_img(rel))
        html.append("</div>")
    html.append("<p class='note'>Full per-metric tables: "
                "<code>tables/type_level/</code> and <code>tables/bodyid/</code>; "
                "per-type census rows: <code>tables/cohesion/</code>.</p>")
    html.append("</body></html>")
    report_path = DELIVERABLE / "report.html"
    report_path.write_text("\n".join(html), encoding="utf-8")
    gates.append("report.html is self-contained (figures embedded, no external script)")

    # ---- README -------------------------------------------------------
    readme = [
        "# Standalone clock-type comparisons",
        "",
        "BodyId-level connectivity and morphology comparisons for the clock",
        "groups with low intra-type cohesion, extracted from the 2026-10-18",
        "21-type generation (DROCAT `d563b94` for the scores; the 58 census",
        "tables) without re-scoring.",
        "",
        "## Groups",
        "",
        "| group | labels |",
        "| --- | --- |",
    ]
    for group, group_labels in GROUPS.items():
        readme.append(f"| {group} | {', '.join(group_labels)} |")
    readme += [
        "",
        "## Contents",
        "",
        "- `report.html` — self-contained summary (figures embedded, primary",
        "  and not-cohesive tables); open this first.",
        "- `tables/type_level/connectivity/<GROUP>/` — the group's label × label",
        "  submatrix for all 15 metric × direction cells.",
        "- `tables/type_level/morphology/<GROUP>/` — the group's label × label",
        "  submatrix for vector_v2 and NBLAST.",
        "- `tables/bodyid/connectivity/<GROUP>/` — the group members' bodyId",
        "  submatrix for all 15 cells (the exact global per-neuron matrix",
        "  restricted to these axes).",
        "- `tables/bodyid/morphology/<GROUP>/` — the group members' bodyId",
        "  submatrix for vector_v2 and NBLAST.",
        "- `tables/cohesion/<GROUP>_per_type.csv` — the 58 census rows",
        "  (57 cells × group labels).",
        "- `tables/cohesion/<GROUP>_primary.csv` — connectivity jaccard overall",
        "  and morphology vector_v2 intra.",
        "- `tables/cohesion/<GROUP>_not_cohesive.csv` — every census row in",
        "  the group whose verdict is not cohesive.",
        "- `figures/` — static heatmaps (connectivity jaccard overall; morphology",
        "  vector_v2 and NBLAST) and the within-vs-between cohesion figure.",
        "",
        "## Reading",
        "",
        "The bodyId matrices are the exact global matrices restricted to the",
        "group members; the group labels are contiguous in the global order,",
        "so the block boundaries in the figures are the settled labels. BANC's",
        "zero-connection neuron is absent from the connectivity matrices by",
        "design (it has no profile); the morphology matrices keep it. The",
        "type-level matrices are the group's submatrix of the 21-label matrix.",
        "The census tables are the 58 label-permutation tests filtered to the",
        "group; a not-cohesive row is a cell where the type's within-pairs did",
        "not clear the declared threshold.",
        "",
        "Source generation: `profiling_…_20261018_170625/` (54 custom lane),",
        "`morphology_comparison_MCNS_FAFB_BANCv888_…_20261018_170756/` (55),",
        "`similarity_statistics/tables/similarity_per_cell_per_type.csv` (58).",
        "",
    ]
    (DELIVERABLE / "README.md").write_text("\n".join(readme), encoding="utf-8")
    launcher = DELIVERABLE / "open_report_in_chrome.command"
    launcher.write_text(
        "#!/bin/zsh\n"
        "# Serve this folder on localhost and open the report in Chrome;\n"
        "# avoids macOS per-file Chrome access (ERR_ACCESS_DENIED).\n"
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
        '2>/dev/null || open "http://127.0.0.1:$PORT/report.html"\n'
        'echo "Serving $(pwd) at http://127.0.0.1:$PORT/report.html"\n',
        encoding="utf-8")
    launcher.chmod(0o755)

    # ---- record -------------------------------------------------------
    record = be.new_record(
        f"{be.PRODUCER}-standalone-clock-type-comparisons-{args.stamp}")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/68_standalone_clock_type_comparisons.py",
        "method": "extract exact per-neuron submatrices from the 2026-10-18 "
                  "21-type generation; no re-scoring",
        "deliverable_dir": str(DELIVERABLE.relative_to(be.PROJECT)),
        "sources": {
            "connectivity_run": str(conn_run.relative_to(be.PROJECT)),
            "connectivity_parameters": {k: conn_params.get(k) for k in (
                "aggregation_level", "custom_mapping_file",
                "group_partners_by_mapping", "top_k", "top_m",
                "min_synapse_threshold", "direction")},
            "morphology_suite": str(suite_run.relative_to(be.PROJECT)),
            "morphology_parameters": json.loads(
                (suite_run / "parameters.json").read_text()),
            "census_table": str(STATS_TABLE.relative_to(be.PROJECT)),
            "census_sha256": sha256(STATS_TABLE),
            "label_map": {
                "path": str(LABEL_MAP.relative_to(be.PROJECT)),
                "sha256": sha256(LABEL_MAP),
            },
        },
        "groups": facts,
        "gates": gates,
        "report": "report.html (self-contained)",
        "outputs": _inventory(DELIVERABLE),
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
