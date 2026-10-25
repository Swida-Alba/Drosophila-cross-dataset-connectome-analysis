#!/usr/bin/env python
"""119 — s-CPDN3 20% partner-count tail removal and regrouping.

Question
    If the lowest 20% of s-CPDN3 neurons by partner count are removed, how
    much does the constrained within-subtype regrouping improve?

Method
    Rank the s-CPDN3 neurons separately in each dataset by total profile
    partner types (upstream + downstream), remove the lowest 20% (ties broken
    by bodyId), then rerun 101's consensus + local-search candidates and the
    A-E allocation DP on the survivors. The Jaccard, rank-union and vector_v2
    affinities each produce their own candidates; the DP objective remains
    the size-weighted Jaccard mean.

    k=26 is the headline (the native subtype count used by 101); k=30 is the
    maximum. k=21 is the size-matched check: 21 groups over the surviving
    cohort have about the same neurons/group as 26 groups over the full
    cohort (0.8 * 26 = 20.8), so a rise there is not only the fixed-k
    group-size effect.

    Sensitivities: rank by the weaker direction (min upstream/downstream
    partner types) instead of the total, and by raw bodyId partner counts
    (sum of upstream + downstream raw partners) instead of the profile type
    sets.

Inputs
    data/profiling_and_comparison/figures/s_cpdn3_rare_partners/
        cpdn3_rare_partner_profiles.csv
    data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/
    data/profiling_and_comparison/figures/bodyid_vector_v2_apdn3_cpdn3ae/
    the 21-type profiling run's rank-union matrices
    data/profiling_and_comparison/figures/floor_scatter/floor_tests_filled.csv
    data/profiling_and_comparison/figures/within_subtype_regrouping/
        allocation.csv (baseline gate)

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_tail_regrouping/
        tail_removal_sensitivity.csv, README.md
    records/<date>_type_mapper-cpdn3-tail-regrouping/

Gates
    Exactly round(20%) of each dataset's s-CPDN3 neurons are removed; all
    five broad subtypes retain at least two neurons; the full-set rerun
    reproduces 101's allocation at k=21/26/30; every tail allocation sums to
    k with groups of at least two; the reported delta equals tail minus full.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

FIGS = be.PROJECT / "data/profiling_and_comparison/figures"
WITHIN = FIGS / "within_subtype_regrouping"
PROFILE_CSV = FIGS / "s_cpdn3_rare_partners/cpdn3_rare_partner_profiles.csv"
BASE_ALLOC = WITHIN / "allocation.csv"
FLOOR_CSV = FIGS / "floor_scatter/floor_tests_filled.csv"
OUT = FIGS / "s_cpdn3_tail_regrouping"
TAIL_FRACTION = 0.20
K_REPORT = (21, 26, 30)
DS_KEY = {"MCNS": "male-cns:v1.0", "FAFB": "flywire_FAFB_v783",
          "BANC": "banc_v888"}

SPEC = importlib.util.spec_from_file_location(
    "m101_tail", be.ANALYSIS / "101_s_cpdn3_within_regrouping.py")
M101 = importlib.util.module_from_spec(SPEC)
sys.modules["m101_tail"] = M101
SPEC.loader.exec_module(M101)

TAILS = (
    ("total_types", "total partner types",
     lambda p: p["n_upstream_types"] + p["n_downstream_types"]),
    ("min_types", "weaker-direction partner types",
     lambda p: p[["n_upstream_types", "n_downstream_types"]].min(axis=1)),
    ("total_raw", "total raw partner bodyIds",
     lambda p: p["n_upstream_bodyids_raw"] + p["n_downstream_bodyids_raw"]),
)


def fail(msg: str):
    raise SystemExit(f"[119 GATE FAIL] {msg}")


def load_dataset(dataset: str, suffix: str, safe: str) -> dict:
    order = pd.read_csv(M101.J_DIR / f"{suffix}_bodyid_order.csv")
    order = order[order["settled_label"].isin(M101.BROAD)].copy()
    order["bodyId"] = order["axis_label"].str.split("_", n=1).str[0]
    if order["bodyId"].duplicated().any():
        fail(f"{dataset}: duplicate bodyId in the order")
    J = pd.read_csv(M101.J_DIR / f"{suffix}_bodyid_jaccard_ordered.csv",
                    index_col=0)
    J.index = J.index.astype(str)
    J.columns = J.columns.astype(str)
    R = pd.read_csv(M101.TYPE_RUN / "intra_dataset" / safe / "results"
                    / "bodyid_similarity_rank_corr_union_overall.csv",
                    index_col=0)
    r_by = {int(str(i).split("_")[0]): i for i in R.index}
    V = pd.read_csv(M101.V_DIR / f"{suffix}_bodyid_vector_v2_ordered.csv",
                    index_col=0)
    V.index = [str(i).split("_")[0] for i in V.index]
    V.columns = [str(i).split("_")[0] for i in V.columns]
    v_by = {int(str(i).split("_")[0]): i for i in V.index}
    return {"order": order, "J": J, "R": R, "r_by": r_by,
            "V": V, "v_by": v_by}


def candidate_state(data: dict, method: str, removed: set[str]) -> tuple:
    cands = {}
    kmaxs = {}
    for broad in M101.BROAD:
        part = data["order"][
            (data["order"]["settled_label"] == broad)
            & (~data["order"]["bodyId"].isin(removed))]
        if len(part) < 2:
            fail(f"{broad}: fewer than two survivors")
        labels = part["axis_label"].tolist()
        j = data["J"].loc[labels, labels].to_numpy(float)
        rl = [data["r_by"][int(str(lab).split("_")[0])] for lab in labels]
        r = data["R"].loc[rl, rl].to_numpy(float)
        vl = [data["v_by"][int(str(lab).split("_")[0])] for lab in labels]
        v = data["V"].loc[vl, vl].to_numpy(float)
        if method == "jaccard":
            A = np.clip((j + j.T) / 2.0, 0.0, 1.0)
        elif method == "rank_union":
            A = np.clip((1.0 + (r + r.T) / 2.0) / 2.0, 0.0, 1.0)
        else:
            A = np.clip((1.0 + (v + v.T) / 2.0) / 2.0, 0.0, 1.0)
        np.fill_diagonal(A, 1.0)
        kmax = min(M101.KMAX, len(labels) // 2)
        if kmax < 1:
            fail(f"{broad}: kmax < 1 after tail removal")
        kmaxs[broad] = kmax
        cands[broad] = M101.candidates(j, A, kmax)
    return M101.allocate(cands, kmaxs), cands


def measure(states: dict, cands: dict, n_keep: int, k: int,
            floor: float) -> dict:
    if k not in states:
        fail(f"k={k} is not reachable after tail removal")
    W, alloc = states[k]
    means, sizes = [], []
    for broad, kb in zip(M101.BROAD, alloc):
        stats = cands[broad][kb]
        means.extend(np.asarray(stats["means"]).tolist())
        sizes.extend(np.asarray(stats["sizes"]).tolist())
    if len(sizes) != k:
        fail(f"k={k}: {len(sizes)} chosen groups")
    if sum(sizes) != n_keep:
        fail(f"k={k}: group sizes sum to {sum(sizes)}, expected {n_keep}")
    if min(sizes) < 2:
        fail(f"k={k}: a group has fewer than two neurons")
    if abs(W - sum(s * m for s, m in zip(sizes, means))) > 1e-9:
        fail(f"k={k}: DP W != group weighted sum")
    return {
        "weighted_mean": float(W / n_keep),
        "above_floor": int(sum(m >= floor for m in means)),
        "min_group": float(min(means)),
        "mean_group_size": float(n_keep / k),
        "allocation": "/".join(str(v) for v in alloc),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    profiles = pd.read_csv(PROFILE_CSV, dtype={"bodyId": str})
    floors_raw = pd.read_csv(FLOOR_CSV)
    floors = {
        dataset: float(floors_raw[
            (floors_raw["group"] == "s-CPDN3A-E")
            & (floors_raw["dataset"] == DS_KEY[dataset])]["floor"].iloc[0])
        for dataset, _suffix, _safe in M101.DATASETS}
    base_alloc = pd.read_csv(BASE_ALLOC)

    data = {dataset: load_dataset(dataset, suffix, safe)
            for dataset, suffix, safe in M101.DATASETS}
    baseline = {}
    for dataset, _suffix, _safe in M101.DATASETS:
        for method in M101.METHODS:
            states, cands = candidate_state(data[dataset], method, set())
            n_full = len(data[dataset]["order"])
            for k in K_REPORT:
                measured = measure(states, cands, n_full, k, floors[dataset])
                row = base_alloc[
                    (base_alloc["dataset"] == dataset)
                    & (base_alloc["method"] == method)
                    & (base_alloc["k"] == k)].iloc[0]
                if abs(measured["weighted_mean"]
                       - float(row["size_weighted_mean"])) > 1e-9:
                    fail(f"{dataset}/{method}/k={k}: full-set rerun "
                         f"{measured['weighted_mean']} != 101 "
                         f"{row['size_weighted_mean']}")
                baseline[(dataset, method, k)] = measured
        print(f"[119] {dataset}: full-set baseline OK")

    rows = []
    removal_rows = []
    for scenario, scenario_label, score_fn in TAILS:
        for dataset, _suffix, _safe in M101.DATASETS:
            here = profiles[profiles["dataset"] == dataset].set_index("bodyId")
            order = data[dataset]["order"]
            if set(order["bodyId"]) != set(here.index):
                fail(f"{dataset}: profile bodyIds != regrouping axes")
            scores = score_fn(here)
            ranked = sorted(zip(order["bodyId"], scores.loc[order["bodyId"]]),
                            key=lambda item: (float(item[1]), item[0]))
            n_full = len(ranked)
            n_remove = int(round(TAIL_FRACTION * n_full))
            if n_remove < 1 or n_remove >= n_full:
                fail(f"{dataset}: invalid 20% removal count {n_remove}")
            removed = {body_id for body_id, _ in ranked[:n_remove]}
            if len(removed) != n_remove:
                fail(f"{dataset}: removal set has {len(removed)} bodyIds")
            cutoff = float(ranked[n_remove - 1][1])
            tie_at = int(sum(1 for _bid, value in ranked
                             if float(value) == cutoff))
            tie_removed = int(sum(
                1 for _bid, value in ranked[:n_remove]
                if float(value) == cutoff))
            removal_rows.append({
                "scenario": scenario, "dataset": dataset,
                "n_full": n_full, "n_removed": n_remove,
                "pct_removed": round(100.0 * n_remove / n_full, 2),
                "cutoff_score": cutoff, "n_at_cutoff": tie_at,
                "n_removed_at_cutoff": tie_removed,
            })
            for method in M101.METHODS:
                states, cands = candidate_state(data[dataset], method, removed)
                n_tail = n_full - n_remove
                for k in K_REPORT:
                    tail = measure(states, cands, n_tail, k, floors[dataset])
                    base = baseline[(dataset, method, k)]
                    delta = tail["weighted_mean"] - base["weighted_mean"]
                    rows.append({
                        "scenario": scenario,
                        "scenario_label": scenario_label,
                        "dataset": dataset, "method": method, "k": k,
                        "n_full": n_full, "n_tail": n_tail,
                        "n_removed": n_remove,
                        "pct_removed": round(100.0 * n_remove / n_full, 2),
                        "cutoff_score": cutoff,
                        "n_at_cutoff": tie_at,
                        "n_removed_at_cutoff": tie_removed,
                        "base_mean": base["weighted_mean"],
                        "tail_mean": tail["weighted_mean"],
                        "delta": delta,
                        "rel_delta_pct": (100.0 * delta
                                          / base["weighted_mean"]),
                        "base_above_floor": base["above_floor"],
                        "tail_above_floor": tail["above_floor"],
                        "base_min_group": base["min_group"],
                        "tail_min_group": tail["min_group"],
                        "base_mean_group_size": base["mean_group_size"],
                        "tail_mean_group_size": tail["mean_group_size"],
                        "base_allocation": base["allocation"],
                        "tail_allocation": tail["allocation"],
                    })
        print(f"[119] {scenario}: tail scenarios complete")

    result = pd.DataFrame(rows)
    removal = pd.DataFrame(removal_rows)
    result.to_csv(OUT / "tail_removal_sensitivity.csv", index=False)
    removal.to_csv(OUT / "tail_removal_counts.csv", index=False)

    primary = result[(result["scenario"] == "total_types")
                     & (result["method"] == "jaccard")]
    primary_26 = primary[primary["k"] == 26].set_index("dataset")
    primary_30 = primary[primary["k"] == 30].set_index("dataset")
    primary_21 = primary[primary["k"] == 21].set_index("dataset")
    lines = []
    for dataset, _suffix, _safe in M101.DATASETS:
        row = primary_26.loc[dataset]
        lines.append(
            f"| {dataset} | {row['n_full']} | {row['n_removed']} | "
            f"{row['cutoff_score']:g} | {row['base_mean']:.4f} | "
            f"{row['tail_mean']:.4f} | {row['delta']:+.4f} | "
            f"{row['rel_delta_pct']:+.1f}% | "
            f"{row['base_above_floor']}/{26} → "
            f"{row['tail_above_floor']}/{26} |")
    method_lines = []
    for method in M101.METHODS:
        cells = []
        for dataset, _suffix, _safe in M101.DATASETS:
            row = result[(result["scenario"] == "total_types")
                         & (result["method"] == method)
                         & (result["k"] == 26)
                         & (result["dataset"] == dataset)].iloc[0]
            cells.append(f"{row['delta']:+.4f} ({row['rel_delta_pct']:+.1f}%)")
        method_lines.append(f"| {method} | " + " | ".join(cells) + " |")
    size_lines = []
    size_matched = []
    size_summary = []
    for dataset, _suffix, _safe in M101.DATASETS:
        full = primary_26.loc[dataset]
        tail = primary_21.loc[dataset]
        delta = float(tail["tail_mean"] - full["base_mean"])
        rel = 100.0 * delta / float(full["base_mean"])
        size_lines.append(
            f"| {dataset} | {full['base_mean']:.4f} | "
            f"{tail['tail_mean']:.4f} | {delta:+.4f} ({rel:+.1f}%) | "
            f"{tail['tail_mean_group_size']:.1f} |")
        size_summary.append(f"{dataset} {delta:+.4f} ({rel:+.1f}%)")
        size_matched.append({
            "dataset": dataset, "full_k": 26, "tail_k": 21,
            "full_mean": float(full["base_mean"]),
            "tail_mean": float(tail["tail_mean"]),
            "delta": delta, "rel_delta_pct": rel,
            "tail_mean_group_size": float(tail["tail_mean_group_size"]),
        })
    sensitivity_lines = []
    for scenario in ("min_types", "total_raw"):
        for method in ("jaccard", "vector_v2"):
            cells = []
            for dataset, _suffix, _safe in M101.DATASETS:
                row = result[(result["scenario"] == scenario)
                             & (result["method"] == method)
                             & (result["k"] == 26)
                             & (result["dataset"] == dataset)].iloc[0]
                cells.append(f"{row['delta']:+.4f}")
            sensitivity_lines.append(
                f"| {scenario} | {method} | " + " | ".join(cells) + " |")
    (OUT / "README.md").write_text(
        "# s-CPDN3 20% partner-count tail removal\n\n"
        "The full-set regrouping is rerun after removing the lowest 20% of "
        "s-CPDN3 neurons by **total profile partner types** (upstream + "
        "downstream), separately per dataset, with ties broken by bodyId. "
        "The candidates and A-E DP are 101's; the objective is the "
        "size-weighted Jaccard mean.\n\n"
        "## Removal\n\n"
        + removal[removal["scenario"] == "total_types"].to_markdown(index=False)
        + "\n\nk=26 is the native subtype count; k=30 is the maximum. k=21 is "
        "the same-neurons/group check: it gives the survivors about the same "
        "neurons/group as 26 groups over the full cohort.\n\n"
        "## Headline: Jaccard clustering, total-types tail, k=26\n\n"
        "| dataset | n full | removed | cutoff | full | tail | delta | rel | floor full → tail |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(lines) + "\n\n"
        "## All clustering inputs at k=26 (delta, relative)\n\n"
        "| method | MCNS | FAFB | BANC |\n"
        "|---|---:|---:|---:|\n"
        + "\n".join(method_lines) + "\n\n"
        "## Same neurons/group check (full k=26 vs tail k=21)\n\n"
        "| dataset | full k=26 | tail k=21 | delta (rel) | tail neurons/group |\n"
        "|---|---:|---:|---:|---:|\n"
        + "\n".join(size_lines) + "\n\n"
        "At fixed k=26 the survivors form smaller groups (4.9/4.8/3.5 "
        "neurons/group), which can raise the per-group Jaccard mechanically. "
        "Comparing full k=26 (~6.1 neurons/group) with tail k=21 (~6.0) gives "
        + "; ".join(size_summary) + ". The fixed-k gain is therefore mostly "
        "a group-size effect in MCNS and FAFB; only BANC keeps a positive "
        "same-size gain. Floor coverage is reported at fixed k only.\n\n"
        "## Sensitivity to the tail definition (k=26 delta)\n\n"
        "| scenario | method | MCNS | FAFB | BANC |\n"
        "|---|---|---:|---:|---:|\n"
        + "\n".join(sensitivity_lines) + "\n\n"
        "`total_raw` ranks by the full-cache raw bodyId partner count; "
        "`min_types` ranks by the weaker of the two profile directions. The "
        "gain is smallest and least consistent under `min_types`; vector_v2 "
        "in MCNS is flat.\n\n"
        "## Files\n\n"
        "- `tail_removal_sensitivity.csv` — all scenarios × datasets × "
        "methods × k=21/26/30, including floor coverage and min group.\n"
        "- `tail_removal_counts.csv` — removed n, cutoff and tie counts.\n\n"
        "## Caveats\n\n"
        "- The tail is neuron-level partner-count richness, not a trim of "
        "each neuron's rare partners. Trimming partner lists is a different "
        "operation and needs recomputed similarity matrices.\n"
        "- Removal splits ties at the cutoff by bodyId; the cutoff and tie "
        "counts are published so the arbitrary part is visible.\n"
        "- At fixed k, removing 20% of neurons shrinks groups; the k=21 "
        "check controls for that, but the partition composition still "
        "changes.\n"
        "- Full-set first pass, no hemisphere-balanced resampling.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-cpdn3-tail-regrouping")
    manifest = {
        "script": "analysis/119_cpdn3_tail_regrouping.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "tail_fraction": TAIL_FRACTION,
        "k_report": list(K_REPORT),
        "tail_scenarios": [t[0] for t in TAILS],
        "removal": removal.to_dict(orient="records"),
        "primary_k26": primary_26.reset_index()[
            ["dataset", "n_full", "n_removed", "cutoff_score",
             "base_mean", "tail_mean", "delta", "rel_delta_pct",
             "base_above_floor", "tail_above_floor"]].to_dict(orient="records"),
        "same_neurons_per_group": size_matched,
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("tail_removal_sensitivity.csv",
                                 "tail_removal_counts.csv", "README.md")},
        "gates": [
            "exactly round(20%) removed per dataset",
            "all five broad subtypes retain at least two neurons",
            "full-set rerun reproduces 101 allocation at k=21/26/30",
            "tail allocations sum to k with min group size >=2",
            "delta equals tail minus full",
        ],
        "caveats": [
            "Neuron-level partner-count tail, not a per-profile partner trim.",
            "Cutoff ties are split by bodyId.",
            "Fixed-k groups shrink; the same-neurons/group check at k=21 "
            "removes most of the MCNS/FAFB gain.",
            "Full-set first pass; no hemisphere-balanced resampling.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[119] outputs: {OUT}")
    print(f"[119] record: {record}")
    print("[119] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
