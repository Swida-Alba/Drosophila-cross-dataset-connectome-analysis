#!/usr/bin/env python
"""93 — verify the DROCAT per-pair validated shortest scope on R7/R8.

Question
    After DROCAT 4ce49fa6 (per-pair scope) and 78622540 (grouped-source
    discovery fix), does the scope run end-to-end on the 1 %
    R7/R8→clock data with grouped sources, and what does it discover?

Inputs
    archive/2026-10-22_superseded-pairscope-pilot/...  (native pilot)
    archive/2026-10-22_superseded-pairscope-grouped-pilot/...  (old bug)
    data/processed/clock_network/clock_net_r7r8_pairscope_grouped_fixed_v1/
      discover/male-cns_v1_0/...  (fixed grouped discovery)
    data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/
      scoped_simple_v1/external/scope_max_<ds>.csv
      scoped_simple_v1/production/<ds>/...  (type-simple production)
      scoped_env100000/banc_v888/...  (old-lane BANC baseline)

Outputs
    data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_summary.csv
    data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_maxlt.csv
    data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_status.csv
    records/<date>_<producer>-per-pair-scope-verification/

Rule
    Read-only verification. It does not replace `89` or the article's
    global-bound 1 % lane; it reports the feature's scope/discovery output,
    statuses, runtime and the source-grouping/cap caveats.
"""
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

BASE = (be.PROJECT / "archive/2026-10-22_superseded-pairscope-pilot/data/processed/clock_network/clock_net_r7r8_pairscope_1pct_v1")
GROUPED = (be.PROJECT / "archive/2026-10-22_superseded-pairscope-grouped-pilot/data/processed/clock_network/clock_net_r7r8_pairscope_grouped_v1")
FIXED = (cs.PROCESSED_RUNS / "clock_net_r7r8_pairscope_grouped_fixed_v1"
         / "discover")
SCOPED_ROOT = (cs.PROCESSED_RUNS / "clock_net_r7r8_grouped_scope_v1")
SIMPLE_ROOT = SCOPED_ROOT / "scoped_simple_v1"
SCOPED = SIMPLE_ROOT / "production"
BASELINE = SCOPED_ROOT / "scoped_env100000"
EXTERNAL = SIMPLE_ROOT / "external"
LOCAL_EXTERNAL = SIMPLE_ROOT / "external_local"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}


def family(t):
    t = str(t)
    if t.startswith("R7"):
        return "R7"
    if t.startswith("R8"):
        return "R8"
    return t


def read_run(folder):
    m = json.loads((folder / "type_prune_manifest.json").read_text())
    s = pd.read_csv(folder / "route_scope_pairs.csv")
    p = pd.read_csv(folder / "route_paths_type.csv", dtype=str)
    p["family"] = p.path.str.split("->").str[0].map(family)
    return m, s, p


def run_summary(kind, lab, folder):
    m, s, p = read_run(folder)
    status = Counter(s.status.fillna("no_path"))
    return {
        "kind": kind, "dataset": lab,
        "pairs": len(s),
        "exhausted": status.get("exhausted", 0),
        "capped": status.get("capped", 0),
        "no_path": status.get("no_path", 0),
        "validation_cap": status.get("validation_cap", 0),
        "paths": len(p), "unique_paths": int(p.path.nunique()),
        "targets": int(p.path.str.split("->").str[-1].nunique()),
        "source_families": "+".join(sorted(p.family.unique())),
        "elapsed_s": m.get("elapsed_s"),
        "time_capped": m.get("time_capped"),
        "type_pruned_complete": m.get("type_pruned_complete"),
        "filter_complete": m.get("filter_complete"),
        "scope_complete": m.get("scope_complete"),
        "scope_pairs_exhausted": m.get("scope_pairs_exhausted"),
        "scope_pairs_total": m.get("scope_pairs_total"),
        "validation_basis": m.get("validation_basis"),
        "revisit_policy": m.get("revisit_policy"),
        "revisit_semantics": m.get("revisit_semantics"),
        "bodyId_paths": m.get("bodyId_paths"),
        # Historical fields, present only on the old bodyId lane.
        "realization_envelope": m.get("realization_envelope"),
        "realization_truncated": m.get("realization_truncated"),
        "completeness_reason": m.get("completeness_reason"),
        "scope_lt": m.get("scope_lt"),
        "scope_hard_cap": m.get("scope_hard_cap"),
        "scope_capped_pairs": len(m.get("scope_capped_pairs") or []),
        "scope_no_path_pairs": len(m.get("scope_no_path_pairs") or []),
    }


def main():
    print(f"[93] per-pair scope verification — {datetime.now():%Y-%m-%d %H:%M:%S}")
    rows = []
    folders = []
    for lab in LABELS:
        folders += [
            ("discovery_local", lab, BASE / "discover" / SAFES[lab]),
            ("external_max_local", lab, BASE / "scoped" / SAFES[lab]),
            ("grouped_discovery_old", lab, GROUPED / "discover" / SAFES[lab]),
            ("grouped_discovery_fixed", lab, FIXED / SAFES[lab]),
            ("grouped_scoped", lab, SCOPED / SAFES[lab]),
        ]
    for kind, lab, folder in folders:
        if (folder / "type_prune_manifest.json").exists():
            rows.append(run_summary(kind, lab, folder))
    summary = pd.DataFrame(rows)
    cs.write_path_table("25_pair_scope_summary.csv", summary)

    # Family-target max-of-local Lt/bound table from the production scope
    # tables. All three volumes must agree on the per-dataset Lt_i columns.
    ext = {}
    for lab in LABELS:
        f = EXTERNAL / f"scope_max_{SAFES[lab]}.csv"
        if not f.exists():
            cs.fail(f"external scope table missing: {f}")
        ext[lab] = pd.read_csv(f).set_index(["source_type", "target_type"])
    base = ext["FAFB"]
    cols = ["Lt", "max_hops", "status"]
    for lab in LABELS[1:]:
        if not ext[lab][cols].equals(base[cols]):
            cs.fail("external scope tables disagree on Lt/max_hops/status")
    maxlt = base.reset_index().rename(columns={
        "source_type": "source_family", "Lt": "max_Lt",
        "max_hops": "scope_bound"})
    maxlt = maxlt[["source_family", "target_type", "Lt_FAFB", "Lt_MCNS",
                   "Lt_BANC", "max_Lt", "scope_bound", "status"]]
    if len(maxlt) != 42:
        cs.fail(f"external scope table has {len(maxlt)} rows, expected 42")
    if not (maxlt.scope_bound
            == (maxlt.max_Lt + 2).clip(upper=8)).all():
        cs.fail("common scope bound is not min(max_Lt + 2, 8)")
    maxlt = maxlt.rename(columns={"target_type": "target"})
    for lab in LABELS:
        p = LOCAL_EXTERNAL / f"scope_local_{SAFES[lab]}.csv"
        if not p.exists():
            cs.fail(f"local scope table missing: {p}")
        local = pd.read_csv(p).set_index(["source_type", "target_type"])
        maxlt[f"bound_{lab}"] = [
            (int(local.loc[(s, t), "max_hops"])
             if (s, t) in local.index and pd.notna(
                 local.loc[(s, t), "max_hops"]) else None)
            for s, t in zip(maxlt.source_family, maxlt.target)]
    cs.write_path_table("25_pair_scope_maxlt.csv", maxlt)

    status_rows = []
    for kind, lab, folder in folders:
        if not (folder / "route_scope_pairs.csv").exists():
            continue
        s = pd.read_csv(folder / "route_scope_pairs.csv")
        for st, n in Counter(s.status.fillna("no_path")).items():
            status_rows.append({
                "dataset": lab, "kind": kind, "status": st,
                "pairs": n})
    status = pd.DataFrame(status_rows)
    cs.write_path_table("25_pair_scope_status.csv", status)

    if not (summary.kind == "grouped_discovery_fixed").any():
        cs.fail("fixed grouped MCNS discovery is missing")
    scoped_rows = summary[summary.kind == "grouped_scoped"]
    if len(scoped_rows) != 3:
        cs.fail(f"expected 3 complete grouped scoped runs, got "
                f"{len(scoped_rows)}")
    if not (scoped_rows.type_pruned_complete.astype(bool).all()
            and scoped_rows.filter_complete.astype(bool).all()
            and scoped_rows.scope_complete.astype(bool).all()):
        cs.fail("a grouped scoped run is not fully complete")
    if not (scoped_rows.validation_basis == "layered_fwd_bwd").all():
        cs.fail("a grouped scoped run is not on the layered typed lane")
    if not (scoped_rows.revisit_policy == "simple").all():
        cs.fail("a grouped scoped run is not on the type-simple policy")
    if (scoped_rows.bodyId_paths.fillna(0) != 0).any():
        cs.fail("a grouped scoped run still carries bodyId paths")

    # Old-lane BANC baseline vs the layered lane: the type-simple subset
    # must be identical; revisiting paths may be added by the disclosed
    # layered-superset contract.
    base_p = BASELINE / "banc_v888" / "route_paths_type.csv"
    new_p = SCOPED / "banc_v888" / "route_paths_type.csv"
    banc_new_only = banc_only_base = banc_common = 0
    banc_revisit_new = 0
    if base_p.exists() and new_p.exists():
        old = pd.read_csv(base_p, dtype={"path": str})
        new = pd.read_csv(new_p, dtype={"path": str})
        old_simple = set(old.loc[~old.chain_revisit, "path"])
        new_simple = set(new.loc[~new.chain_revisit, "path"])
        banc_common = len(old_simple & new_simple)
        banc_only_base = len(old_simple - new_simple)
        banc_new_only = len(new_simple - old_simple)
        banc_revisit_new = int(new.chain_revisit.sum())

    def get(kind, lab):
        d = summary[(summary.kind == kind) & (summary.dataset == lab)]
        return d.iloc[0] if len(d) else None

    fafb_disc = get("discovery_local", "FAFB")
    banc_ext = get("external_max_local", "BANC")
    m_fixed = get("grouped_discovery_fixed", "MCNS")
    old_mcns = get("grouped_discovery_old", "MCNS")

    scoped_frames = {
        lab: pd.read_csv(SCOPED / SAFES[lab] / "route_paths_type.csv",
                         dtype={"path": str})
        for lab in LABELS}
    if any(f.chain_revisit.any() for f in scoped_frames.values()):
        cs.fail("a type-simple production run contains a revisiting path")
    scoped_sets = {lab: set(f.path) for lab, f in scoped_frames.items()}
    scoped_union = set().union(*scoped_sets.values())
    scoped_cons = set.intersection(*scoped_sets.values())

    def secs(v):
        return f"{float(v):.1f}s" if pd.notna(v) else "—"

    print(summary.to_string(index=False))
    print("\nmax-of-local Lt/bound:")
    print(maxlt.to_string(index=False))
    scoped_text = "; ".join(
        f"{r.dataset} {r.paths:,} paths / {r.targets} targets / "
        f"{secs(r.elapsed_s)}"
        for r in scoped_rows.itertuples())

    rec = cs.write_record(
        f"{be.PRODUCER}-per-pair-scope-verification",
        {
            "script": "analysis/93_per_pair_scope_verification.py",
            "operation": "verify the DROCAT per-pair validated shortest scope",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": {
                "pilot": str(BASE.relative_to(be.PROJECT)),
                "grouped_pilot": str(GROUPED.relative_to(be.PROJECT)),
                "fixed_discovery": str(FIXED.relative_to(be.PROJECT)),
                "scoped": str(SCOPED.relative_to(be.PROJECT)),
                "banc_baseline": str(BASELINE.relative_to(be.PROJECT)),
                "external": str(EXTERNAL.relative_to(be.PROJECT)),
            },
            "counts": {
                "summary": summary.to_dict(orient="records"),
                "banc_type_simple_common": banc_common,
                "banc_type_simple_only_baseline": banc_only_base,
                "banc_type_simple_only_layered": banc_new_only,
                "banc_layered_revisit_paths": banc_revisit_new,
                "maxlt_groups": len(maxlt),
                "maxlt_distribution": maxlt["max_Lt"].value_counts()
                .sort_index().to_dict(),
                "bound_distribution": maxlt["scope_bound"].value_counts()
                .sort_index().to_dict(),
                "maxlt_status": maxlt["status"].value_counts().to_dict(),
                "scoped_union_paths_native_labels": len(scoped_union),
                "scoped_conserved_paths_native_labels": len(scoped_cons),
            },
            "outputs": {
                "summary": "data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_summary.csv",
                "maxlt": "data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_maxlt.csv",
                "status": "data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_status.csv",
            },
        },
        record_md_lines=[
            f"# 93 — DROCAT per-pair validated shortest scope verification  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** After DROCAT `efad4b43` replaced the typed lane's"
            " bodyId witness sampling with one layered forward/backward pass"
            " (and `cbc45c3e`/`495a6ac5` added effective-label NT metadata),",
            " is the grouped-source per-pair production complete on all"
            " three volumes, and what changed relative to the old bodyId"
            " lane?",
            "",
            "**Tests.** The clean `495a6ac5` worktree passes the targeted"
            " route-plan, label-mapper, hop-budget and corridor-wiring"
            " suites (**205 passed**).",
            "",
            "**Runs.**",
            "",
            "| mode | dataset | pairs | exhausted | capped | no_path | paths | targets | elapsed | typed | filter | scope |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |",
        ] + [
            f"| `{r.kind}` | {r.dataset} | {r.pairs} | {r.exhausted} | "
            f"{r.capped} | {r.no_path} | {r.paths:,} | {r.targets} | "
            f"{secs(r.elapsed_s)} | {r.type_pruned_complete} | "
            f"{r.filter_complete} | {r.scope_complete} |"
            for r in summary.itertuples()
        ] + [
            "",
            f"**Max-of-local Lt.** {len(maxlt)} source-family/target pairs; "
            f"max Lt distribution {maxlt['max_Lt'].value_counts().sort_index().to_dict()}; "
            f"bounds {maxlt['scope_bound'].value_counts().sort_index().to_dict()}; "
            f"status {maxlt['status'].value_counts().to_dict()}.",
            "",
            "**Findings.**",
            "",
            f"1. **The type-simple BANC set is stable.** Against the old"
            f" bodyId lane's type-simple subset: **{banc_common:,} common"
            f" paths**, {banc_only_base} old-only and {banc_new_only}"
            f" new-only (the two Lt=6 pairs now have bound 8, so a longer"
            f" simple path can enter). The new lane writes no bodyId CSV"
            f" and has {banc_revisit_new} revisiting rows.",
            f"2. **The grouped scoped production is complete on all three"
            f" volumes.** {scoped_text}. Every run reports"
            f" `type_pruned_complete=true`, `filter_complete=true`,"
            f" `scope_complete=true`, `validation_basis=layered_fwd_bwd`,"
            f" `revisit_policy=simple`, `bodyId_paths=0`, and"
            f" {int(scoped_rows.scope_pairs_exhausted.min())}/"
            f"{int(scoped_rows.scope_pairs_total.min())} pairs exhausted.",
            f"3. **The simple scope reaches every pair.** The common"
            f" reference has 42 rows (R7/R8 × 21 targets), max Lt"
            f" {maxlt[['Lt_FAFB','Lt_MCNS','Lt_BANC']].max().max()} and"
            f" bounds {sorted(maxlt.scope_bound.unique())}; status"
            f" {maxlt.status.value_counts().to_dict()}. Production uses"
            f" per-volume local bounds: "
            + "; ".join(f"{lab} {sorted(maxlt[f'bound_{lab}'].dropna().unique())}"
                        for lab in LABELS)
            + ". The earlier common-max bound 8 made FAFB/MCNS enumerate"
            " beyond their local Lt5 and hit the 2M walk cap.",
            f"4. **No realization envelope remains.** The old `78622540`"
            f" pilot's {int(m_fixed.realization_truncated) if pd.notna(m_fixed.realization_truncated) else 0}"
            f" truncated realizations at envelope 100 are historical. The"
            f" layered lane has no envelope, no sampled witness columns and"
            f" no `realization_truncated` field; completeness is the"
            f" enumeration plus a layered verdict per walk.",
            f"5. **Policy: type-simple only.** `--type-revisit-policy"
            f" simple` excludes the revisiting paths (BANC's earlier"
            f" bounded-revisit run had 3,399 revisiting rows). This is a"
            f" deliberate smaller universe; `chain_revisit` must be false on"
            f" every accepted row.",
            f"6. **The scope is not a density control.** The production"
            f" union is **{len(scoped_union):,} native-label paths**"
            f" ({len(scoped_cons):,} exact native paths in all three), far"
            f" above the global-bound 1 % lane. A display cap is still"
            f" required; `94` keeps the top-3 per source-target pair within"
            f" Lt/Lt+1 plus all conserved paths.",
            "7. **Memory is bounded, CPU is the cost.** The old-lane"
            " FAFB/MCNS runs reached 38.8/31.5 GB footprints and were killed;"
            " the layered lane stays under ~11 GB. The type-simple discovery"
            " still takes minutes to tens of minutes; FAFB remains the"
            " slowest volume.",
            "8. **History.** The native-source and grouped-discovery pilot"
            " rows in this table are retained as provenance for the 2026-10-22"
            " scope work; their capped/no_path counts are not the layered"
            " production result.",
            "",
            "**NT fix.** `86e70a92` aggregates NT over the effective label and"
            " gives MCNS R7/R8 histamine on all 51 source edges; path and"
            " edge metrics are unchanged. The DROCAT-level metadata"
            " contract is requested in `DROCAT_issue_labelmapper_group_nt.md`."
            "",
            "**Decision.** The type-simple grouped-source per-pair scope is"
            " verified and complete at per-volume local Lt+2 on DROCAT"
            " `efad4b43`; the common max-of-local table remains the display"
            " reference. `94` uses the scoped runs for a sparse top-3"
            " coverage display; the global-bound `89` lane remains the"
            " article reference and needs its own layered-lane rerun.",
        ])
    print(f"[93] record: {rec}")
    print("[93] DONE")


if __name__ == "__main__":
    main()
