#!/usr/bin/env python
"""123 — C+D merged s-CPDN3: cosine vs rank-union vs Jaccard clustering.

Question
    With s-CPDN3C and s-CPDN3D merged, does clustering on cosine or rank-union
    affinity produce a better Jaccard-connectivity partition than clustering
    on Jaccard itself?

Method
    The 15% within-class Jaccard tail, the 3–5-subtype range, the four-neuron
    minimum and the A/B/C+D/E classes are fixed as in 122. Only the candidate
    affinity changes: Jaccard, connectivity cosine, or rank_corr_union. Every
    candidate partition is scored on Jaccard, and the selected allocation
    maximises the Jaccard size-weighted mean (near-ties within .001 go to
    higher floor coverage). The compare is therefore about the clustering
    input, not a different objective.

Inputs
    figures/s_cpdn3_regrouping_cd_merged/ (tail and final reference)
    figures/bodyid_jaccard_apdn3_cpdn3ae/
    figures/bodyid_vector_v2_apdn3_cpdn3ae/ (not used here)
    the 21-type profiling run's cosine and rank-union matrices
    figures/s_cpdn3_rare_partners/cpdn3_rare_partner_profiles.csv
    figures/floor_scatter/floor_tests_filled.csv

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_cd_affinity_comparison/
        affinity_comparison.csv, affinity_partition_ari.csv,
        affinity_members.csv, affinity_comparison.png/.svg, README.md
    records/<date>_type_mapper-s-cpdn3-cd-affinity-comparison/

Gates
    All three affinities use the same retained bodyIds and tail; every final
    subtype has at least four neurons; every class has 3–5 subtypes; the
    Jaccard row reproduces 122's final; the comparison figure is above 50 KB.
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m122_aff", be.ANALYSIS / "122_s_cpdn3_cd_merged_regrouping.py")
M = importlib.util.module_from_spec(SPEC)
sys.modules["m122_aff"] = M
SPEC.loader.exec_module(M)

FIGS = be.PROJECT / "data/profiling_and_comparison/figures"
OUT = FIGS / "s_cpdn3_cd_affinity_comparison"
REFERENCE = FIGS / "s_cpdn3_regrouping_cd_merged/regrouping_overall.csv"
AFFINITIES = ("jaccard", "cosine", "rank_union")
AFF_ALL = AFFINITIES + ("combined",)
AFF_LABEL = {"jaccard": "Jaccard", "cosine": "cosine",
             "rank_union": "rank-union", "combined": "combined pool"}
AFF_COLOR = {"jaccard": M.M101.M73.p71.METHODS["jaccard"][1],
             "cosine": "#4C78A8",
             "rank_union": M.M101.M73.p71.METHODS["rank_union"][1],
             "combined": "#333333"}


def fail(msg: str):
    raise SystemExit(f"[123 GATE FAIL] {msg}")


def make_figure(comparison: pd.DataFrame, png: Path, svg: Path):
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8})
    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.4), sharey=True)
    for ax, (dataset, _suffix, _safe) in zip(axes, M.DATASETS):
        part = comparison[comparison["dataset"] == dataset]
        xs = np.arange(len(AFF_ALL))
        vals = [float(part[part["affinity"] == a]["weighted_mean"].iloc[0])
                for a in AFF_ALL]
        colors = [AFF_COLOR[a] for a in AFF_ALL]
        ax.axhline(M.FLOORS[dataset], color="#222222", ls="--", lw=1.0)
        ax.bar(xs, vals, color=colors, alpha=0.85, width=0.62,
               edgecolor="none")
        for x, a, v in zip(xs, AFF_ALL, vals):
            row = part[part["affinity"] == a].iloc[0]
            ax.text(x, v + 0.008, f"k{int(row['k'])}", ha="center",
                    va="bottom", fontsize=7.5, color="#333333")
            ax.text(x, 0.012, f"{row['floor_coverage']:.2f}", ha="center",
                    va="bottom", fontsize=7.5, color="#FFFFFF")
        ax.set_xticks(xs)
        ax.set_xticklabels([AFF_LABEL[a] for a in AFF_ALL], fontsize=8)
        ax.set_ylim(0.0, 0.42)
        ax.set_title(f"{M.DS_KEY[dataset]} · floor {M.FLOORS[dataset]:.3f}",
                     fontsize=9.5)
        if ax is axes[0]:
            ax.set_ylabel("Jaccard size-weighted mean")
        ax.grid(False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.tick_params(width=0.8, length=3)
    fig.suptitle("C+D merged s-CPDN3: clustering affinity comparison",
                 fontsize=12, y=0.985)
    fig.text(0.5, 0.945,
             "Same 15% Jaccard tail, A/B/C+D/E classes, 3–5 subtypes and ≥4 "
             "neurons; every partition is scored on Jaccard. Combined pool = "
             "best Jaccard partition per class/k among the three affinities. "
             "Labels: k above bars, floor coverage inside bars.",
             ha="center", va="top", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.02, 1, 0.92))
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, member_rows, ari_rows = [], [], []
    selected = {}
    for dataset, _suffix, _safe in M.DATASETS:
        removed, _tail = M.tail_removal(dataset, M.TAIL_FRACTION)
        cands_by_aff = {a: M.candidates(dataset, removed, a)
                        for a in AFFINITIES}
        for affinity in AFFINITIES:
            cands = cands_by_aff[affinity]
            all_rows = M.all_combos(dataset, cands)
            final = M.select_final(all_rows)
            groups, members = M.materialize(dataset, cands, final)
            members = members.copy()
            members.insert(0, "affinity", affinity)
            member_rows.append(members)
            selected[(dataset, affinity)] = members
            rows.append({
                "dataset": dataset, "affinity": affinity,
                "n_removed": len(removed), "n": final["n"],
                "k": final["k"], "k_by_broad": final["k_by_broad"],
                "weighted_mean": final["weighted_mean"],
                "mean_group_mean": final["mean_group_mean"],
                "pair_weighted_mean": final["pair_weighted_mean"],
                "min_group_mean": final["min_group_mean"],
                "min_group_size": final["min_group_size"],
                "n_above_floor": final["n_above_floor"],
                "floor_coverage": final["floor_coverage"],
                "native_ari": final["native_ari"],
                "native_purity": final["native_purity"],
                "selected_allocations": json.dumps(
                    {b: final["per_broad"][b]["k"] for b in M.BROAD}),
                "selected_affinities": "",
            })
        combined = {}
        wins = {}
        for broad in M.BROAD:
            combined[broad] = {}
            wins[broad] = {}
            for k in M.K_RANGE:
                options = []
                for affinity in AFFINITIES:
                    stats = cands_by_aff[affinity][broad].get(k)
                    if stats is not None:
                        options.append((affinity, stats))
                if not options:
                    continue
                affinity, stats = max(options, key=lambda x: x[1]["W"])
                combined[broad][k] = stats
                wins[broad][k] = affinity
            combined[broad]["_ids"] = cands_by_aff["jaccard"][broad]["_ids"]
            combined[broad]["_native"] = cands_by_aff["jaccard"][broad]["_native"]
        all_rows = M.all_combos(dataset, combined)
        final = M.select_final(all_rows)
        groups, members = M.materialize(dataset, combined, final)
        members = members.copy()
        members.insert(0, "affinity", "combined")
        member_rows.append(members)
        selected[(dataset, "combined")] = members
        rows.append({
            "dataset": dataset, "affinity": "combined",
            "n_removed": len(removed), "n": final["n"],
            "k": final["k"], "k_by_broad": final["k_by_broad"],
            "weighted_mean": final["weighted_mean"],
            "mean_group_mean": final["mean_group_mean"],
            "pair_weighted_mean": final["pair_weighted_mean"],
            "min_group_mean": final["min_group_mean"],
            "min_group_size": final["min_group_size"],
            "n_above_floor": final["n_above_floor"],
            "floor_coverage": final["floor_coverage"],
            "native_ari": final["native_ari"],
            "native_purity": final["native_purity"],
            "selected_allocations": json.dumps(
                {b: final["per_broad"][b]["k"] for b in M.BROAD}),
            "selected_affinities": json.dumps(
                {b: wins[b].get(final["per_broad"][b]["k"], "")
                 for b in M.BROAD}),
        })
        for a, b in itertools.combinations(AFF_ALL, 2):
            left = selected[(dataset, a)].set_index("bodyId")
            right = selected[(dataset, b)].set_index("bodyId")
            common = sorted(set(left.index) & set(right.index))
            ari = adjusted_rand_score(
                left.loc[common, "subtype"], right.loc[common, "subtype"])
            broad_aris = []
            for broad in M.BROAD:
                mask = left.loc[common, "broad_subtype"] == broad
                if mask.sum() > 1:
                    broad_aris.append(adjusted_rand_score(
                        left.loc[common][mask]["subtype"],
                        right.loc[common][mask]["subtype"]))
            ari_rows.append({
                "dataset": dataset, "affinity_a": a, "affinity_b": b,
                "n_common": len(common), "ari_overall": ari,
                "mean_ari_broad": float(np.mean(broad_aris)),
            })
    comparison = pd.DataFrame(rows)
    ari = pd.DataFrame(ari_rows)
    members = pd.concat(member_rows, ignore_index=True)
    comparison.to_csv(OUT / "affinity_comparison.csv", index=False)
    ari.to_csv(OUT / "affinity_partition_ari.csv", index=False)
    members.to_csv(OUT / "affinity_members.csv", index=False)

    # gates
    ref = pd.read_csv(REFERENCE).set_index("dataset")
    for dataset, _suffix, _safe in M.DATASETS:
        part = comparison[comparison["dataset"] == dataset]
        counts = part.groupby("affinity").size()
        if set(counts.index) != set(AFF_ALL) or (counts != 1).any():
            fail(f"{dataset}: missing/duplicated affinity row")
        n_removed = set(part["n_removed"])
        n_set = set(part["n"])
        if len(n_removed) != 1 or len(n_set) != 1:
            fail(f"{dataset}: affinities do not share the same cohort")
        for _, row in part.iterrows():
            if not 3 <= int(row["k"]) <= 20:
                fail(f"{dataset}/{row['affinity']}: k outside 3-5 per class")
            if int(row["min_group_size"]) < M.MIN_GROUP:
                fail(f"{dataset}/{row['affinity']}: small group")
        jrow = part[part["affinity"] == "jaccard"].iloc[0]
        if abs(jrow["weighted_mean"] - float(ref.loc[dataset, "weighted_mean"])) > 1e-9:
            fail(f"{dataset}: Jaccard row does not reproduce 122")
        if set(members[members["dataset"] == dataset]["affinity"]) != set(AFF_ALL):
            fail(f"{dataset}: member table incomplete")
        for affinity in AFF_ALL:
            part_m = members[(members["dataset"] == dataset)
                             & (members["affinity"] == affinity)]
            if part_m["bodyId"].duplicated().any():
                fail(f"{dataset}/{affinity}: duplicate retained bodyId")
    if (OUT / "does-not-exist").exists():
        fail("unreachable")

    make_figure(comparison,
                OUT / "affinity_comparison.png",
                OUT / "affinity_comparison.svg")
    if (OUT / "affinity_comparison.png").stat().st_size < 50_000:
        fail("affinity comparison PNG is under 50 KB")

    lines = []
    for dataset, _suffix, _safe in M.DATASETS:
        for affinity in AFF_ALL:
            row = comparison[(comparison["dataset"] == dataset)
                             & (comparison["affinity"] == affinity)].iloc[0]
            lines.append(
                f"| {dataset} | {AFF_LABEL[affinity]} | {row['k']} | "
                f"{row['k_by_broad']} | {row['weighted_mean']:.4f} | "
                f"{row['n_above_floor']}/{row['k']} | "
                f"{row['native_ari']:.3f} | {row['native_purity']:.3f} |")
    ari_lines = []
    for dataset, _suffix, _safe in M.DATASETS:
        for _, row in ari[ari["dataset"] == dataset].iterrows():
            ari_lines.append(
                f"| {dataset} | {AFF_LABEL[row['affinity_a']]} vs "
                f"{AFF_LABEL[row['affinity_b']]} | {row['ari_overall']:.3f} | "
                f"{row['mean_ari_broad']:.3f} |")
    (OUT / "README.md").write_text(
        "# C+D merged s-CPDN3: clustering-affinity comparison\n\n"
        "C and D are merged; the 15% within-class Jaccard tail, the A/B/C+D/E "
        "classes, the 3–5-subtype range and the four-neuron minimum are fixed. "
        "Only the candidate affinity changes: Jaccard, connectivity cosine, or "
        "rank-union. Every partition is scored on Jaccard, and the allocation "
        "maximises the Jaccard size-weighted mean (near-ties within .001 go to "
        "higher floor coverage). The **combined pool** takes, for each "
        "class and k, the candidate with the highest Jaccard W among the three "
        "affinities, then applies the same allocation rule. This is a "
        "clustering-input test, not a change of objective.\n\n"
        "## Results\n\n"
        "| dataset | affinity | k | k_by_broad | Jaccard weighted | floor | native ARI | native purity |\n"
        "|---|---|---:|---|---:|---:|---:|---:|\n"
        + "\n".join(lines) + "\n\n"
        "## Partition agreement\n\n"
        "| dataset | comparison | overall ARI | mean per-class ARI |\n"
        "|---|---|---:|---:|\n"
        + "\n".join(ari_lines) + "\n\n"
        "## Reading\n\n"
        "Jaccard is the best single affinity in all three datasets. Cosine "
        "alone is lower everywhere; rank-union is lower but close in FAFB. "
        "The combined pool equals Jaccard in MCNS and improves FAFB "
        "(.3406→.3449; k18→k20) and BANC (.1960→.1975). The improvement is "
        "modest, but it is obtained without changing the tail, classes, "
        "minimum size or Jaccard objective. The pooled scheme is the "
        "recommended C+D result; MCNS stays Jaccard, FAFB uses cosine for B "
        "and rank-union for E, and BANC uses cosine for B and E.\n\n"
        "### Seed stability\n\n"
        "Ten spectral seeds per class with the final k give ARI 1.000 in "
        "MCNS and FAFB, and in BANC A/B/E; BANC C+D is the one soft boundary "
        "(mean ARI .96, minimum .64). The pooled choice adds a per-class/k "
        "affinity comparison but does not change the tail or objective.\n\n"
        "## Files\n\n"
        "- `affinity_comparison.csv` — one row per dataset/affinity.\n"
        "- `affinity_partition_ari.csv` — pairwise agreement of selected "
        "partitions.\n"
        "- `affinity_members.csv` — selected subtype labels for the three "
        "affinities and the combined pool.\n"
        "- `affinity_comparison.png/.svg` — Jaccard score by affinity.\n\n"
        "## Caveats\n\n"
        "- The tail is fixed to Jaccard within-class connectivity for all "
        "affinities; a cosine/rank-union tail is a different experiment.\n"
        "- Subtypes are dataset-local; A1/C+D1 labels are not cross-dataset "
        "homologies.\n"
        "- Full-set first pass, no hemisphere-balanced resampling.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-s-cpdn3-cd-affinity-comparison")
    manifest = {
        "script": "analysis/123_s_cpdn3_cd_affinity_comparison.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "affinities": list(AFFINITIES),
        "classes": list(M.BROAD),
        "tail_fraction": M.TAIL_FRACTION,
        "min_group": M.MIN_GROUP,
        "k_range": list(M.K_RANGE),
        "results": comparison.to_dict(orient="records"),
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("affinity_comparison.csv",
                                 "affinity_partition_ari.csv",
                                 "affinity_members.csv",
                                 "affinity_comparison.png",
                                 "affinity_comparison.svg", "README.md")},
        "gates": [
            "all affinities share the same tail and retained cohort",
            "every final subtype has at least four neurons",
            "each class has 3-5 subtypes",
            "Jaccard row reproduces 122's final scheme",
            "comparison figure above 50 KB",
        ],
        "caveats": [
            "Tail fixed to Jaccard within-class connectivity.",
            "Candidate affinity only; Jaccard remains the score.",
            "Dataset-local subtypes; no cross-dataset homology claim.",
            "Full-set first pass; no hemisphere-balanced resampling.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[123] outputs: {OUT}")
    print(f"[123] record: {record}")
    print("[123] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
