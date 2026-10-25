#!/usr/bin/env python
"""118 — s-CPDN3 bodyIds with rare partner profiles.

Question
    Which s-CPDN3A-E bodyIds have a connectivity profile with at most three
    upstream or at most three downstream partners?

Method
    Read the 21-type profiling run's individual bodyId profiles, the same
    profiles behind the bodyId Jaccard matrices. A profile's partner set is
    its partner-**type** set: top-k bodyIds (K=25, expanded to top-m=5 types)
    at a minimum of 3 synapses, mapped to partner types. A bodyId is flagged
    when either direction has <=3 partner types. This is a stricter version
    of DROCAT's ``connectivity_status='rare'`` (<5 partner types).

    Two diagnostics are reported beside the primary flag: the retained
    profile partner-bodyId count (typed plus untyped) and a full-cache raw
    bodyId count (distinct partners at >=3 synapses, without top-k or typing).
    The raw count is not the Jaccard profile; it shows which type-sparse
    profiles still have many individual partner neurons.

Inputs
    data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/
        profiles/<dataset>/individual/*_s-CPDN3[A-E]_profile.json
        parameters.json
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
        <dataset>_bodyid_order.csv
    DROCAT cache/<dataset>/connections.parquet (raw bodyId diagnostic only)

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_rare_partners/
        cpdn3_rare_partner_profiles.csv
        cpdn3_rare_partner_flagged_types.csv
        cpdn3_rare_partner_flagged_raw.csv
        cpdn3_rare_partner_summary.csv
        README.md
    records/<date>_type_mapper-s-cpdn3-rare-partners/

Gates
    Every s-CPDN3 bodyId in the Jaccard axes has one profile and vice versa;
    the profile type counts agree with ``unique_types_*`` and
    ``actual_*_count``; typed and untyped bodyId sets are disjoint; a raw
    bodyId-flagged profile is also type-flagged; every flagged row has at
    least one direction <=3.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

BASE = be.PROJECT / "data/profiling_and_comparison"
OUT = BASE / "figures/s_cpdn3_rare_partners"
J_DIR = BASE / "figures/bodyid_jaccard_apdn3_cpdn3ae"
PROFILE_RUN = next(BASE.glob("profiling_MCNS_FAFB_BANC_5th-LNv_etc_*"))
DATASETS = (("MCNS", "male-cns_v1_0", "MCNS"),
            ("FAFB", "flywire_FAFB_v783", "FAFB"),
            ("BANC", "banc_v888", "BANCv888"))
SUBTYPES = ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E")
THRESHOLD = 3
MIN_SYNAPSE = 3
THEME_HEX = {"MCNS": "#1F77B4", "FAFB": "#FF7F0E", "BANC": "#2CA02C"}
DIRECTIONS = (("n_upstream_types", "input (upstream)"),
              ("n_downstream_types", "output (downstream)"))
HIST_COUNTS = np.arange(0, 26)


def fail(msg: str):
    raise SystemExit(f"[118 GATE FAIL] {msg}")


def profile_counts(profile: dict, name: str) -> dict:
    up_types = len(profile.get("upstream_partners") or {})
    down_types = len(profile.get("downstream_partners") or {})
    up_typed = set((profile.get("typed_upstream_bodyids") or {}).keys())
    down_typed = set((profile.get("typed_downstream_bodyids") or {}).keys())
    up_untyped = set((profile.get("untyped_upstream_bodyids") or {}).keys())
    down_untyped = set((profile.get("untyped_downstream_bodyids") or {}).keys())
    if up_typed & up_untyped or down_typed & down_untyped:
        fail(f"{name}: a partner bodyId is both typed and untyped")
    checks = (
        ("unique_types_upstream", up_types,
         profile.get("unique_types_upstream")),
        ("unique_types_downstream", down_types,
         profile.get("unique_types_downstream")),
        ("actual_upstream_count", up_types,
         profile.get("actual_upstream_count")),
        ("actual_downstream_count", down_types,
         profile.get("actual_downstream_count")),
    )
    for field, expected, found in checks:
        if found != expected:
            fail(f"{name}: {field}={found}, profile set has {expected}")
    return {
        "n_upstream_types": up_types,
        "n_downstream_types": down_types,
        "n_upstream_bodyids_profile": len(up_typed | up_untyped),
        "n_downstream_bodyids_profile": len(down_typed | down_untyped),
    }


def raw_counts(safe: str, ids: list[str]) -> tuple[dict, dict]:
    cache = be.DROCAT / "cache" / safe / "connections.parquet"
    if not cache.is_file():
        fail(f"missing raw connection cache: {cache}")
    lf = pl.scan_parquet(cache).select(
        ["bodyId_pre", "bodyId_post", "weight"])
    up = (
        lf.filter(pl.col("bodyId_post").is_in(ids)
                  & (pl.col("weight") >= MIN_SYNAPSE))
        .group_by("bodyId_post")
        .agg(pl.col("bodyId_pre").n_unique().alias("n"))
        .collect()
    )
    down = (
        lf.filter(pl.col("bodyId_pre").is_in(ids)
                  & (pl.col("weight") >= MIN_SYNAPSE))
        .group_by("bodyId_pre")
        .agg(pl.col("bodyId_post").n_unique().alias("n"))
        .collect()
    )
    up_map = dict(zip(up["bodyId_post"].to_list(), up["n"].to_list()))
    down_map = dict(zip(down["bodyId_pre"].to_list(), down["n"].to_list()))
    return up_map, down_map


def make_histograms(frame: pd.DataFrame, png: Path, svg: Path) -> pd.DataFrame:
    """One histogram per dataset and direction; shared axes and <=3 band."""
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.0),
                             sharex=True, sharey=True)
    edges = np.arange(-0.5, HIST_COUNTS[-1] + 1.5, 1.0)
    panels = {}
    bin_rows = []
    for row, (column, label) in enumerate(DIRECTIONS):
        for col, (dataset, _safe, _suffix) in enumerate(DATASETS):
            vals = frame.loc[frame["dataset"] == dataset, column].to_numpy(int)
            if vals.min() < 0 or vals.max() > HIST_COUNTS[-1]:
                fail(f"{dataset}/{label}: partner count outside the histogram")
            counts, _ = np.histogram(vals, bins=edges)
            panels[(row, col)] = (dataset, label, vals, counts)
            for value, n in zip(HIST_COUNTS, counts):
                bin_rows.append({
                    "dataset": dataset,
                    "direction": label.split(" ")[0],
                    "partner_count": int(value),
                    "n_neurons": int(n),
                })
    ymax = max(int(counts.max()) for *_rest, counts in panels.values())

    for (row, col), (dataset, label, vals, counts) in panels.items():
        ax = axes[row, col]
        color = THEME_HEX[dataset]
        ax.axvspan(-0.5, THRESHOLD + 0.5, color="#8C8C8C", alpha=0.12,
                   lw=0, zorder=0)
        ax.bar(HIST_COUNTS, counts, width=0.9, color=color, alpha=0.72,
               edgecolor=color, linewidth=0.55, zorder=3)
        ax.axvline(THRESHOLD + 0.5, color="#555555",
                   ls=(0, (1.4, 1.8)), lw=1.0, zorder=4)
        ax.set_xlim(-0.5, HIST_COUNTS[-1] + 0.5)
        ax.set_ylim(0, max(1, ymax * 1.10))
        ax.set_xticks(np.arange(0, HIST_COUNTS[-1] + 1, 5))
        ax.set_xticklabels([str(v) for v in
                            np.arange(0, HIST_COUNTS[-1] + 1, 5)])
        ax.set_title(
            f"{dataset} · {label}\n"
            f"n={len(vals)} · median {np.median(vals):g} · "
            f"≤{THRESHOLD}: {int((vals <= THRESHOLD).sum())}",
            fontsize=9.5)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_linewidth(0.8)
        ax.spines["left"].set_linewidth(0.8)
        ax.tick_params(width=0.8, length=3, labelsize=8.5)
        if col == 0:
            ax.set_ylabel("s-CPDN3 neurons", fontsize=9.5)
        if row == 1:
            ax.set_xlabel("partner count (profile types)", fontsize=9.5)

    handles = [Patch(facecolor="#8C8C8C", alpha=0.18,
                     edgecolor="#555555", linestyle=(0, (1.4, 1.8)),
                     linewidth=1.0,
                     label=f"≤{THRESHOLD} partner types "
                           "(rare-profile band)")]
    fig.legend(handles=handles, loc="lower center", frameon=False,
               fontsize=8.5, bbox_to_anchor=(0.5, -0.005))
    fig.suptitle("s-CPDN3 partner-count distributions by dataset and "
                 "direction", fontsize=12, y=0.985)
    fig.text(0.5, 0.952,
             "Profile partner types: top-25 bodyIds mapped to types, "
             "≥3 synapses; rows separate inputs (upstream) from outputs "
             "(downstream).",
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.035, 1, 0.93))
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    bins = pd.DataFrame(bin_rows)
    for dataset, _safe, _suffix in DATASETS:
        for column, label in DIRECTIONS:
            n_cells = int((frame["dataset"] == dataset).sum())
            n_bins = int(bins[(bins.dataset == dataset)
                              & (bins.direction == label.split(" ")[0])
                              ]["n_neurons"].sum())
            if n_bins != n_cells:
                fail(f"{dataset}/{label}: histogram counts {n_bins} != "
                     f"{n_cells} neurons")
    bins.to_csv(OUT / "cpdn3_partner_count_histogram_bins.csv", index=False)
    return bins


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    parameters = json.loads(
        (PROFILE_RUN / "parameters.json").read_text(encoding="utf-8"))
    rows = []
    for dataset, safe, suffix in DATASETS:
        order = pd.read_csv(J_DIR / f"{suffix}_bodyid_order.csv")
        order["bodyId"] = order["axis_label"].str.split("_", n=1).str[0]
        order = order[order["settled_label"].isin(SUBTYPES)].copy()
        if order["bodyId"].duplicated().any():
            fail(f"{dataset}: duplicate bodyId in the Jaccard order")
        by_id = order.set_index("bodyId")
        want = set(order["bodyId"].astype(str))

        profiles = {}
        for path in sorted((PROFILE_RUN / "profiles" / safe / "individual")
                           .glob("*_s-CPDN3[A-E]_profile.json")):
            match = re.fullmatch(
                r"(\d+)_s-CPDN3([A-E])_profile\.json", path.name)
            if not match:
                fail(f"{dataset}: unexpected profile name {path.name}")
            body_id, subtype = match.group(1), f"s-CPDN3{match.group(2)}"
            profile = json.loads(path.read_text(encoding="utf-8"))
            if str(profile["neuron_id"]) != body_id:
                fail(f"{dataset}/{path.name}: neuron_id mismatch")
            if body_id not in by_id.index:
                fail(f"{dataset}/{body_id}: profile has no Jaccard axis")
            if by_id.at[body_id, "settled_label"] != subtype:
                fail(f"{dataset}/{body_id}: profile/Jaccard subtype mismatch")
            profiles[body_id] = (subtype, path, profile)

        if set(profiles) != want:
            fail(f"{dataset}: profile set != Jaccard axes "
                 f"({len(profiles)} vs {len(want)})")
        up_raw, down_raw = raw_counts(safe, sorted(want))

        for body_id in sorted(want, key=int):
            subtype, path, profile = profiles[body_id]
            counts = profile_counts(profile, f"{dataset}/{path.name}")
            axis = str(by_id.at[body_id, "axis_label"])
            native = str(by_id.at[body_id, "native"])
            rows.append({
                "dataset": dataset,
                "bodyId": body_id,
                "subtype": subtype,
                "native_type": native,
                "axis_label": axis,
                "n_upstream_types": counts["n_upstream_types"],
                "n_downstream_types": counts["n_downstream_types"],
                "n_upstream_bodyids_profile":
                    counts["n_upstream_bodyids_profile"],
                "n_downstream_bodyids_profile":
                    counts["n_downstream_bodyids_profile"],
                "n_upstream_bodyids_raw": int(up_raw.get(body_id, 0)),
                "n_downstream_bodyids_raw": int(down_raw.get(body_id, 0)),
                "profile_status": profile.get("connectivity_status"),
                "is_sparse": bool(profile.get("is_sparse")),
                "profile_file": str(path.relative_to(be.PROJECT)),
            })
        print(f"[118] {dataset}: {len(want)} s-CPDN3 profiles")

    frame = pd.DataFrame(rows)
    frame["rare_partner_types"] = (
        (frame["n_upstream_types"] <= THRESHOLD)
        | (frame["n_downstream_types"] <= THRESHOLD))
    frame["rare_partner_bodyids_profile"] = (
        (frame["n_upstream_bodyids_profile"] <= THRESHOLD)
        | (frame["n_downstream_bodyids_profile"] <= THRESHOLD))
    frame["rare_partner_bodyids_raw"] = (
        (frame["n_upstream_bodyids_raw"] <= THRESHOLD)
        | (frame["n_downstream_bodyids_raw"] <= THRESHOLD))

    for dataset in frame["dataset"].unique():
        here = frame[frame["dataset"] == dataset]
        raw_flag = here[here["rare_partner_bodyids_raw"]]
        type_flag = here[here["rare_partner_types"]]
        if not set(raw_flag["bodyId"]) <= set(type_flag["bodyId"]):
            fail(f"{dataset}: a raw-bodyId flag is missing from the type flag")
        if not here["rare_partner_types"].equals(
                (here["n_upstream_types"] <= THRESHOLD)
                | (here["n_downstream_types"] <= THRESHOLD)):
            fail(f"{dataset}: type flag does not match the counts")
        if here["rare_partner_types"].any():
            flagged = here[here["rare_partner_types"]]
            if not ((flagged["n_upstream_types"] <= THRESHOLD)
                    | (flagged["n_downstream_types"] <= THRESHOLD)).all():
                fail(f"{dataset}: type-flagged row has both directions >3")

    dataset_order = [d[0] for d in DATASETS]
    frame["_dataset_order"] = pd.Categorical(
        frame["dataset"], dataset_order, ordered=True)
    frame["_subtype_order"] = pd.Categorical(
        frame["subtype"], SUBTYPES, ordered=True)
    flagged_types = frame[frame["rare_partner_types"]].sort_values(
        ["_dataset_order", "_subtype_order", "n_upstream_types",
         "n_downstream_types", "bodyId"]).drop(
        columns=["_dataset_order", "_subtype_order"])
    flagged_raw = frame[frame["rare_partner_bodyids_raw"]].sort_values(
        ["_dataset_order", "_subtype_order", "n_upstream_bodyids_raw",
         "n_downstream_bodyids_raw", "bodyId"]).drop(
        columns=["_dataset_order", "_subtype_order"])
    frame = frame.drop(columns=["_dataset_order", "_subtype_order"])

    summary_rows = []
    for dataset, _safe, _suffix in DATASETS:
        here = frame[frame["dataset"] == dataset]
        for subtype in SUBTYPES + ("ALL",):
            group = here if subtype == "ALL" else here[here["subtype"] == subtype]
            summary_rows.append({
                "dataset": dataset,
                "subtype": subtype,
                "n_neurons": len(group),
                "n_rare_types": int(group["rare_partner_types"].sum()),
                "n_rare_bodyids_profile":
                    int(group["rare_partner_bodyids_profile"].sum()),
                "n_rare_bodyids_raw":
                    int(group["rare_partner_bodyids_raw"].sum()),
                "n_status_rare":
                    int((group["profile_status"] == "rare").sum()),
                "n_status_unidirectional":
                    int((group["profile_status"] == "unidirectional").sum()),
                "min_upstream_types":
                    int(group["n_upstream_types"].min()),
                "min_downstream_types":
                    int(group["n_downstream_types"].min()),
            })
    summary = pd.DataFrame(summary_rows)

    frame.to_csv(OUT / "cpdn3_rare_partner_profiles.csv", index=False)
    flagged_types.to_csv(
        OUT / "cpdn3_rare_partner_flagged_types.csv", index=False)
    flagged_raw.to_csv(
        OUT / "cpdn3_rare_partner_flagged_raw.csv", index=False)
    summary.to_csv(OUT / "cpdn3_rare_partner_summary.csv", index=False)
    hist_png = OUT / "cpdn3_partner_count_histograms.png"
    hist_svg = OUT / "cpdn3_partner_count_histograms.svg"
    make_histograms(frame, hist_png, hist_svg)
    if hist_png.stat().st_size < 50_000:
        fail("partner-count histogram PNG is under 50 KB")
    if hist_svg.stat().st_size < 10_000:
        fail("partner-count histogram SVG is under 10 KB")

    headline = summary[summary["subtype"] == "ALL"].set_index("dataset")
    subtype_headline = summary[summary["subtype"] != "ALL"]
    lines = []
    for dataset, _safe, _suffix in DATASETS:
        h = headline.loc[dataset]
        lines.append(
            f"{dataset}: {h['n_rare_types']}/{h['n_neurons']} "
            f"(types), {h['n_rare_bodyids_raw']}/{h['n_neurons']} "
            f"(raw bodyIds)")
    flagged_lines = []
    for _, row in flagged_types.iterrows():
        flagged_lines.append(
            f"| {row.dataset} | {row.subtype} | `{row.bodyId}` | "
            f"{row.native_type} | {row.n_upstream_types} | "
            f"{row.n_downstream_types} | {row.n_upstream_bodyids_raw} | "
            f"{row.n_downstream_bodyids_raw} | {row.profile_status} |")
    subtype_lines = []
    for _, row in subtype_headline.iterrows():
        if row["n_neurons"]:
            subtype_lines.append(
                f"| {row.dataset} | {row.subtype} | {row.n_neurons} | "
                f"{row.n_rare_types} | {row.n_rare_bodyids_raw} |")
    dist_lines = []
    for dataset, _safe, _suffix in DATASETS:
        for column, label in DIRECTIONS:
            vals = frame.loc[frame["dataset"] == dataset,
                             column].to_numpy(int)
            dist_lines.append(
                f"| {dataset} | {label.split(' ')[0]} | {len(vals)} | "
                f"{np.median(vals):g} | {vals.mean():.2f} | "
                f"{int((vals <= THRESHOLD).sum())} |")
    (OUT / "README.md").write_text(
        "# s-CPDN3 bodyIds with rare partner profiles\n\n"
        "A bodyId is flagged when its **profile partner-type set** has <=3 "
        "types upstream OR <=3 types downstream. The profile is the 21-type "
        "profiling run's individual bodyId profile: top-25 partner bodyIds "
        "(expanded to at least 5 types), minimum 3 synapses, mapped to partner "
        "types. This is the partner set behind the bodyId Jaccard. It is a "
        "stricter version of DROCAT's `connectivity_status='rare'` (<5 "
        "partner types).\n\n"
        "Headline (type definition / raw bodyId definition): "
        + "; ".join(lines) + ".\n\n"
        "The **raw bodyId** columns are a diagnostic, not the Jaccard "
        "profile: they count distinct partners at >=3 synapses in the full "
        "cache, without top-k or marking partners untyped. A profile can be "
        "type-sparse but still have many individual partner neurons.\n\n"
        "## Partner-count distributions\n\n"
        "![partner-count histograms](cpdn3_partner_count_histograms.png)\n\n"
        "One histogram per dataset and direction: top row input/upstream, "
        "bottom row output/downstream. Bars count s-CPDN3 neurons, axes are "
        "shared, and the gray band is the <=3 partner-type threshold. Exact "
        "bin counts are in `cpdn3_partner_count_histogram_bins.csv`.\n\n"
        "| dataset | direction | n | median | mean | <=3 |\n"
        "|---|---|---:|---:|---:|---:|\n"
        + "\n".join(dist_lines) + "\n\n"
        "## Flagged by partner types (primary)\n\n"
        f"{len(flagged_types)} bodyIds: "
        + ", ".join(
            f"{dataset} {int((flagged_types['dataset'] == dataset).sum())}"
            for dataset, _safe, _suffix in DATASETS) + ".\n\n"
        "| dataset | subtype | bodyId | native type | up types | down types | up raw | down raw | status |\n"
        "|---|---|---|---|---:|---:|---:|---:|---|\n"
        + "\n".join(flagged_lines) + "\n\n"
        "## Summary by subtype\n\n"
        "| dataset | subtype | n | rare types | rare raw |\n"
        "|---|---|---:|---:|---:|\n"
        + "\n".join(subtype_lines) + "\n\n"
        "## Files\n\n"
        "- `cpdn3_rare_partner_profiles.csv` — one row per s-CPDN3 bodyId "
        "(430), all three flags and all counts.\n"
        "- `cpdn3_rare_partner_flagged_types.csv` — the primary <=3 partner-"
        "type list.\n"
        "- `cpdn3_rare_partner_flagged_raw.csv` — the <=3 raw partner-bodyId "
        "list.\n"
        "- `cpdn3_rare_partner_summary.csv` — dataset/subtype counts.\n"
        "- `cpdn3_partner_count_histograms.png/.svg` — dataset × direction "
        "histograms.\n"
        "- `cpdn3_partner_count_histogram_bins.csv` — exact bin counts.\n\n"
        "## Caveats\n\n"
        "- Partner counts are the retained profile sets, not all anatomical "
        "partners: untyped partners are excluded from the type profile and "
        "top-k keeps 25 bodyIds before type aggregation.\n"
        "- The raw diagnostic counts bodyIds with at least one row at >=3 "
        "synapses; it does not sum ROIs or apply the profile's top-k.\n"
        "- The profile run reports `incomplete` for most s-CPDN3 neurons "
        "because fewer than 25 partner types remain after typing; this is a "
        "profile-shape status, not a failed run.\n"
        "- Full-set analysis, no hemisphere-balanced draws.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-s-cpdn3-rare-partners")
    manifest = {
        "script": "analysis/118_cpdn3_rare_partners.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "profile_run": str(PROFILE_RUN.relative_to(be.PROJECT)),
        "profile_parameters": {
            k: parameters.get(k) for k in (
                "top_k", "top_m", "min_synapse_threshold", "direction",
                "aggregation_level", "group_partners_by_mapping")},
        "definitions": {
            "primary": "len(upstream_partners) <= 3 OR "
                       "len(downstream_partners) <= 3 (partner types)",
            "profile_bodyids": "retained typed+untyped partner bodyIds <= 3",
            "raw_bodyids": "distinct cache partner bodyIds at >=3 synapses "
                           "<= 3 (no top-k/typing)",
        },
        "counts": {
            dataset: {
                "n_neurons": int(headline.loc[dataset, "n_neurons"]),
                "n_rare_types": int(headline.loc[dataset, "n_rare_types"]),
                "n_rare_bodyids_profile": int(
                    headline.loc[dataset, "n_rare_bodyids_profile"]),
                "n_rare_bodyids_raw": int(
                    headline.loc[dataset, "n_rare_bodyids_raw"]),
                "n_status_rare": int(headline.loc[dataset, "n_status_rare"]),
            } for dataset, _safe, _suffix in DATASETS},
        "outputs": {n: str((OUT / n).relative_to(be.PROJECT)) for n in (
            "cpdn3_rare_partner_profiles.csv",
            "cpdn3_rare_partner_flagged_types.csv",
            "cpdn3_rare_partner_flagged_raw.csv",
            "cpdn3_rare_partner_summary.csv",
            "cpdn3_partner_count_histograms.png",
            "cpdn3_partner_count_histograms.svg",
            "cpdn3_partner_count_histogram_bins.csv", "README.md")},
        "gates": [
            "every Jaccard-axis s-CPDN3 bodyId has exactly one profile",
            "profile type counts equal unique_types_* and actual_*_count",
            "typed and untyped partner bodyId sets are disjoint",
            "raw-bodyId flags are a subset of partner-type flags",
            "every flagged row has at least one direction <=3",
            "histogram bin counts sum to the panel neuron count",
            "histogram PNG above 50 KB and SVG above 10 KB",
        ],
        "caveats": [
            "Partner types exclude untyped partners and are top-k limited.",
            "The raw bodyId diagnostic does not apply typing or top-k.",
            "The profile run reports incomplete for most s-CPDN3 neurons.",
            "Full-set first pass; no hemisphere-balanced draws.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[118] outputs: {OUT}")
    print(f"[118] record: {record}")
    print("[118] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
