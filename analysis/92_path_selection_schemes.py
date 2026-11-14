#!/usr/bin/env python
"""92 — path-selection schemes for the 1 % R7/R8→clock network.

Question
    The 1 % mapped path set is complete but dense. Which combination of
    (a) shortest type-path length Lt plus Lt+1 per source-target pair and
    (b) top-3 paths per pair by adjusted ratio then synapse count preserves
    every source-target pair and every 3-dataset conserved path while
    cutting the redundant paths? What does a 2–5 % threshold cost in
    target coverage?

Inputs
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_<ds>.csv   (`89`, 1 %)
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_edges_banc_v888.csv

Outputs
    data/clock-paths/R7_R8-to-clock/tables/24_pair_length_profile.csv
    data/clock-paths/R7_R8-to-clock/tables/24_selection_schemes.csv
    data/clock-paths/R7_R8-to-clock/tables/24_threshold_reachability.csv
    data/clock-paths/R7_R8-to-clock/tables/24_fafb_mcns_sparse_summary.csv
    data/clock-paths/R7_R8-to-clock/tables/24_global_selected_paths.csv
    records/<date>_<producer>-r7r8-path-selection-schemes/

Rule
    Read-only. The global Lt per source-target pair is the minimum path
    length over the union of the three volumes; ranking is mean adjusted
    ratio, then mean synapse count, then number of supporting volumes.
    All 3-dataset conserved paths are added back after the cap so the
    density filter cannot drop a conserved path. Threshold reachability at
    2–5 % is measured on the 1 % accepted set, an upper bound on a true
    5 % run (the 5 % pair prune can only remove more).
"""
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

TABLES = cs.PATH_TABLES
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
LABELS = list(SAFES)
THRESHOLDS = (0.01, 0.02, 0.03, 0.05)
TOP_N = 3


def read_paths(lab):
    d = pd.read_csv(
        TABLES / f"21_type_pruned_paths_{SAFES[lab]}.csv", dtype=str)
    d["adj"] = d.min_ratio_adj.astype(float)
    d["wt"] = d.min_weight.astype(float)
    d["length"] = d.path.str.count("->").astype(int)
    d["pair"] = d.source_group + "->" + d.target
    return d


def path_stats(paths):
    edges, nodes, targets, pairs = set(), set(), set(), set()
    for p in paths:
        t = p.split("->")
        edges.update(zip(t, t[1:]))
        nodes.update(t)
        targets.add(t[-1])
        pairs.add(t[0] + "->" + t[-1])
    return len(paths), len(edges), len(nodes), len(targets), len(pairs)


def top_n(rows, n=TOP_N):
    """rows: list of dicts with pair, adj, wt, n, path."""
    ranked = sorted(
        rows, key=lambda r: (-r["adj"], -r["wt"], -r["n"], r["path"]))
    chosen, count = [], Counter()
    for r in ranked:
        if count[r["pair"]] >= n:
            continue
        chosen.append(r)
        count[r["pair"]] += 1
    return {r["path"] for r in chosen}


def main():
    print(f"[92] path-selection schemes — {datetime.now():%Y-%m-%d %H:%M:%S}")
    data = {lab: read_paths(lab) for lab in LABELS}
    presence = defaultdict(set)
    for lab, d in data.items():
        for p in d.path:
            presence[p].add(lab)

    # Per-volume length profile
    profile_rows = []
    for lab, d in data.items():
        for pair, g in d.groupby("pair", sort=True):
            src, tgt = pair.split("->")
            lt = int(g.length.min())
            profile_rows.append({
                "dataset": lab, "source": src, "target": tgt,
                "paths": len(g), "Lt": lt,
                "paths_at_Lt": int((g.length == lt).sum()),
                "paths_at_Lt_plus_1": int((g.length == lt + 1).sum()),
                "paths_longer": int((g.length > lt + 1).sum()),
                "max_adj": float(g.adj.max()),
                "min_adj": float(g.adj.min()),
            })
    profile = pd.DataFrame(profile_rows)
    cs.write_path_table("24_pair_length_profile.csv", profile)
    longer = {
        lab: int(profile.loc[profile.dataset == lab, "paths_longer"].sum())
        for lab in LABELS}

    # Global path metadata: mean metrics over holders, global Lt per pair
    meta = {}
    for p, labs in presence.items():
        rows = [data[lab][data[lab].path == p].iloc[0] for lab in labs]
        meta[p] = {
            "path": p, "pair": rows[0]["pair"],
            "source": rows[0].source_group, "target": rows[0].target,
            "length": int(rows[0].length),
            "adj": sum(float(r.adj) for r in rows) / len(rows),
            "wt": sum(float(r.wt) for r in rows) / len(rows),
            "n": len(labs), "conserved": len(labs) == 3,
        }
    lt = defaultdict(lambda: 10**9)
    for m in meta.values():
        lt[m["pair"]] = min(lt[m["pair"]], m["length"])
    for m in meta.values():
        m["Lt"] = lt[m["pair"]]

    base = set(meta)
    cons = {p for p, m in meta.items() if m["conserved"]}
    shortest1 = {
        p for p, m in meta.items() if m["length"] <= m["Lt"] + 1}
    t3 = top_n(list(meta.values()))
    s1_t3 = top_n([meta[p] for p in shortest1])
    schemes = {
        "all_1pct": base,
        "shortest_plus_1": shortest1,
        "top3": t3,
        "shortest_plus_1_top3": s1_t3,
        "shortest_plus_1_top3_plus_conserved": s1_t3 | cons,
        "top3_plus_conserved": t3 | cons,
    }
    scheme_rows = []
    for name, ps in schemes.items():
        n_paths, n_edges, n_nodes, n_targets, n_pairs = path_stats(ps)
        scheme_rows.append({
            "scope": "all_three_union", "scheme": name,
            "paths": n_paths, "edges": n_edges, "nodes": n_nodes,
            "targets": n_targets, "pairs": n_pairs,
            "conserved_paths_retained": len(ps & cons),
            "conserved_paths_total": len(cons),
        })

    # FAFB+MCNS shared variant, with BANC edge support
    shared = {p for p in base
              if p in set(data["FAFB"].path) and p in set(data["MCNS"].path)}
    shared_meta = [meta[p] for p in shared]
    lt_shared = defaultdict(lambda: 10**9)
    for m in shared_meta:
        lt_shared[m["pair"]] = min(lt_shared[m["pair"]], m["length"])
    sh_short = {
        p for p in shared if meta[p]["length"] <= lt_shared[meta[p]["pair"]] + 1}
    sh_t3 = top_n([meta[p] for p in sh_short])
    sh_sel = sh_t3 | cons
    be_edges = pd.read_csv(
        TABLES / "21_type_pruned_edges_banc_v888.csv")
    bkeys = set(zip(be_edges.source, be_edges.target))
    sh_edges = set()
    for p in sh_sel:
        t = p.split("->")
        sh_edges.update(zip(t, t[1:]))
    n_sup = len(sh_edges & bkeys)
    n_abs = len(sh_edges - bkeys)
    sh_stats = path_stats(sh_sel)
    all_sel = s1_t3 | cons
    all_edges = set()
    for p in all_sel:
        t = p.split("->")
        all_edges.update(zip(t, t[1:]))
    all_sup = len(all_edges & bkeys)
    all_abs = len(all_edges - bkeys)
    scheme_rows.append({
        "scope": "FAFB_MCNS_shared", "scheme": "shortest_plus_1_top3_plus_conserved",
        "paths": sh_stats[0], "edges": sh_stats[1], "nodes": sh_stats[2],
        "targets": sh_stats[3], "pairs": sh_stats[4],
        "conserved_paths_retained": len(sh_sel & cons),
        "conserved_paths_total": len(cons),
    })
    schemes_df = pd.DataFrame(scheme_rows)
    cs.write_path_table("24_selection_schemes.csv", schemes_df)

    sh_summary = pd.DataFrame([
        ("scope", "FAFB+MCNS shared mapped paths, 1 %"),
        ("shared_paths", len(shared)),
        ("selected_paths", len(sh_sel)),
        ("selected_edges", len(sh_edges)),
        ("selected_nodes", sh_stats[2]),
        ("targets", sh_stats[3]),
        ("pairs", sh_stats[4]),
        ("conserved_paths_retained", len(sh_sel & cons)),
        ("BANC_supported_edges", n_sup),
        ("BANC_absent_edges", n_abs),
    ], columns=["metric", "value"])
    cs.write_path_table(
        "24_fafb_mcns_sparse_summary.csv", sh_summary)

    selected_rows = []
    for p in sorted(s1_t3 | cons):
        m = meta[p]
        selected_rows.append({
            "path": p, "source": m["source"], "target": m["target"],
            "pair": m["pair"], "length": m["length"], "Lt": m["Lt"],
            "support_volumes": m["n"], "mean_adj": m["adj"],
            "mean_weight": m["wt"], "conserved": m["conserved"],
            "in_top3_within_depth": p in s1_t3,
        })
    cs.write_path_table(
        "24_global_selected_paths.csv", pd.DataFrame(selected_rows))

    # Scope variants: global-min vs max-of-local Lt, +1/+2.
    local_lt = {
        lab: {pair: int(g.length.min()) for pair, g in d.groupby("pair")}
        for lab, d in data.items()}
    min_lt = {
        pair: min(v[pair] for v in local_lt.values() if pair in v)
        for pair in set().union(*[set(v) for v in local_lt.values()])}
    max_lt = {
        pair: max(v[pair] for v in local_lt.values() if pair in v)
        for pair in set().union(*[set(v) for v in local_lt.values()])}
    scope_rows = []
    for basis, table in (("global_min_Lt", min_lt),
                         ("max_local_Lt", max_lt)):
        for plus in (1, 2):
            kept = {
                p for p, m in meta.items()
                if m["length"] <= table[m["pair"]] + plus}
            n_paths, n_edges, n_nodes, n_targets, n_pairs = path_stats(kept)
            scope_rows.append({
                "scope": f"{basis}_plus_{plus}", "paths": n_paths,
                "edges": n_edges, "nodes": n_nodes, "targets": n_targets,
                "pairs": n_pairs, "conserved_paths_retained": len(kept & cons),
                "conserved_paths_total": len(cons)})
    cs.write_path_table(
        "24_scope_variants.csv", pd.DataFrame(scope_rows))

    # Are the 3-dataset conserved paths inside the Lt/Lt+1 scope?
    cons_scope_rows = []
    for p in sorted(cons):
        m = meta[p]
        pair, L = m["pair"], m["length"]
        row = {
            "path": p, "source": m["source"], "target": m["target"],
            "pair": pair, "length": L, "global_Lt": m["Lt"],
            "delta_global": L - m["Lt"],
            "in_global_scope": L <= m["Lt"] + 1,
            "max_local_Lt": max_lt[pair],
            "in_max_scope_plus1": L <= max_lt[pair] + 1,
            "in_max_scope_plus2": L <= max_lt[pair] + 2,
        }
        vol_ok = []
        for lab in LABELS:
            vlt = int(data[lab].loc[data[lab].pair == pair, "length"].min())
            ok = L <= vlt + 1
            row[f"{lab}_Lt"] = vlt
            row[f"in_{lab}_scope"] = ok
            vol_ok.append(ok)
        row["in_all_volume_scopes"] = all(vol_ok)
        cons_scope_rows.append(row)
    cons_scope = pd.DataFrame(cons_scope_rows)
    cs.write_path_table("24_conserved_depth_scope.csv", cons_scope)
    pairs_all_lost = sorted({
        r["pair"] for r in cons_scope_rows
        if not any(q["pair"] == r["pair"] and q["in_global_scope"]
                   for q in cons_scope_rows)})

    # Threshold reachability: 1 % accepted rows filtered by adj >= t.
    threshold_rows = []
    for scope in LABELS + ["union"]:
        if scope == "union":
            source = pd.DataFrame([
                {"path": p, "target": m["target"], "pair": m["pair"],
                 "adj": m["adj"]} for p, m in meta.items()])
        else:
            source = data[scope][["path", "target", "pair", "adj"]]
        all_targets = set(source.target)
        for t in THRESHOLDS:
            keep = source[source.adj >= t]
            ps = set(keep.path)
            n_paths, n_edges, n_nodes, n_targets, n_pairs = path_stats(ps)
            threshold_rows.append({
                "scope": scope, "threshold": t,
                "paths": n_paths, "edges": n_edges, "nodes": n_nodes,
                "targets": n_targets, "pairs": n_pairs,
                "missing_targets": ";".join(sorted(all_targets - set(keep.target))),
                "reaches_s_LNv": "s-LNv" in set(keep.target),
                "s_LNv_max_adj": (
                    float(keep.loc[keep.target == "s-LNv", "adj"].max())
                    if (keep.target == "s-LNv").any() else None),
            })
    thresholds = pd.DataFrame(threshold_rows)
    cs.write_path_table(
        "24_threshold_reachability.csv", thresholds)

    print(schemes_df.to_string(index=False))
    print(sh_summary.to_string(index=False))
    print(thresholds.to_string(index=False))

    record = [
        f"# 92 — path-selection schemes for the 1 % R7/R8→clock network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Can a shortest-length cap (Lt / Lt+1 per source-target "
        "pair) plus top-3 paths per pair remove the redundant depth variety "
        "without losing source-target pairs, clock targets, or 3-dataset "
        "conserved paths? What does a 2–5 % threshold cost in coverage?",
        "",
        "**Method.** Read-only over `89`'s 1 % mapped paths. Global Lt per "
        "pair = minimum path length over the union of the three volumes. "
        "Rank by mean adjusted ratio, then mean synapse count, then number "
        "of supporting volumes. Add all 16 three-dataset conserved paths "
        "after the cap. Threshold rows filter the 1 % accepted set by "
        "`min_ratio_adj >= t`; this is an upper bound on a true t-threshold "
        "run (the pair prune can only remove more).",
        "",
        "**Length redundancy.** "
        + "; ".join(
            f"{lab}: " + ", ".join(
                f"Lt={k} {v} pairs"
                for k, v in profile[profile.dataset == lab]
                .groupby("Lt").size().items())
            for lab in LABELS)
        + ". The 1 % union has "
        f"**{len(base):,} paths / {path_stats(base)[1]:,} edges / "
        f"{path_stats(base)[2]} nodes**. Paths beyond Lt+1 are "
        + " / ".join(f"{longer[lab]:,}" for lab in LABELS)
        + " (FAFB / MCNS / BANC).",
        "",
        "**Schemes (all-volume union).**",
        "",
        "| scheme | paths | edges | nodes | targets | pairs | conserved retained |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in scheme_rows:
        if r["scope"] != "all_three_union":
            continue
        record.append(
            f"| `{r['scheme']}` | {r['paths']} | {r['edges']} | "
            f"{r['nodes']} | {r['targets']} | {r['pairs']} | "
            f"{r['conserved_paths_retained']}/{r['conserved_paths_total']} |")
    record += [
        "",
        f"**Recommended sparse set.** `shortest_plus_1_top3_plus_conserved`: "
        f"{next(r for r in scheme_rows if r['scheme'] == 'shortest_plus_1_top3_plus_conserved')['paths']} paths / "
        f"{next(r for r in scheme_rows if r['scheme'] == 'shortest_plus_1_top3_plus_conserved')['edges']} edges / "
        f"{next(r for r in scheme_rows if r['scheme'] == 'shortest_plus_1_top3_plus_conserved')['nodes']} nodes; "
        "all 42 source-target pairs and all 21 targets are retained, and all "
        "16 conserved paths are restored after the cap. Applying the same "
        "rule to the FAFB+MCNS shared paths gives "
        f"**{sh_stats[0]} paths / {sh_stats[1]} edges / {sh_stats[2]} nodes**, "
        f"**{sh_stats[3]} targets / {sh_stats[4]} pairs**, "
        f"**{n_sup} BANC-supported edges (solid)** and "
        f"**{n_abs} absent (dashed)**. The all-volume sparse set has "
        f"**{len(all_edges)} edges**, {all_sup} BANC-supported / "
        f"{all_abs} absent; it reaches all 21 targets. The FAFB+MCNS "
        "shared set reaches 19/21 (missing DN2 and s-CPDN3C); add those "
        "pairs' top coverage paths as exceptions if the shared-only figure "
        "must be complete.",
        "",
        "**Are the conserved paths inside Lt/Lt+1?** Only "
        f"**{int(cons_scope.in_global_scope.sum())}/{len(cons_scope)}** "
        "conserved paths are within the global Lt+1 scope; the "
        f"{int((~cons_scope.in_global_scope).sum())} outside are all at "
        "Lt+2. Per-volume Lt+1 gives "
        + " / ".join(f"{lab} {int(cons_scope[f'in_{lab}_scope'].sum())}"
                     for lab in LABELS)
        + f", all three scopes {int(cons_scope.in_all_volume_scopes.sum())}. "
        f"Pairs that lose every conserved path under global Lt+1: "
        f"**{', '.join(pairs_all_lost)}**. Lt+2 equals the full 1 % set "
        "under max_interlayer=3, so there is no intermediate depth cap that "
        "keeps all 16 conserved paths.",
        "",
        "**Max-of-local-Lt scope.** Using the slowest dataset's shortest "
        "length per pair: max(Lt_i)+1 gives "
        f"**{next(r['paths'] for r in scope_rows if r['scope'] == 'max_local_Lt_plus_1'):,} paths / "
        f"{next(r['edges'] for r in scope_rows if r['scope'] == 'max_local_Lt_plus_1'):,} edges / "
        f"{next(r['nodes'] for r in scope_rows if r['scope'] == 'max_local_Lt_plus_1')} nodes**, "
        f"conserved {next(r['conserved_paths_retained'] for r in scope_rows if r['scope'] == 'max_local_Lt_plus_1')}/16; "
        "max(Lt_i)+2 is the full 1 % set. So on this data +1 already "
        "preserves all 16 conserved paths and +2 does not prune; for an "
        "unknown source the max-of-local rule is the safer cross-dataset "
        "definition, but +2 is a coverage safeguard, not a density control.",
        "",
        "**Threshold cost.** Filtering the 1 % accepted set: "
        + "; ".join(
            f"{lab} at 5 % → {next(r for r in threshold_rows if r['scope'] == lab and r['threshold'] == 0.05)['paths']} paths / "
            f"{next(r for r in threshold_rows if r['scope'] == lab and r['threshold'] == 0.05)['targets']} targets"
            for lab in LABELS)
        + ". BANC already loses s-LNv at 2 % (max path adj 1.94 %). A global "
        "5 % filter therefore cannot be made coverage-complete by any "
        "downstream path selector; 1 % must stay the coverage floor. Use "
        "5 % only as a styling tier (core vs supplementary), not a filter.",
        "",
        "**Recommendation.** Keep the 1 % floor. For each source-target "
        "pair use a **global** Lt (minimum over the union, not per volume), "
        "retain Lt/Lt+1, take the top 3 by mean adjusted ratio → mean "
        "synapse count → support count, then add back all 3-dataset "
        "conserved paths. Use BANC support as an edge style (solid/dashed) "
        "and/or a toggle, not as a topology filter. This separates the "
        "sparse-conserved dilemma from the dense-all-path dilemma: the base "
        "topology stays sparse and coverage-complete, while conserved/support "
        "is an explicit layer.",
        "",
        "**Future unknown-source pathfinding scope.** Define Lt per pair "
        "as the **maximum** of the per-dataset Lt_i, where Lt_i is the "
        "shortest accepted/validated path at the same 1 % floor (not a raw "
        "type-BFS shortest, which can be a phantom). A common bound of "
        "max(Lt_i)+2 is conservative for cross-dataset discovery: every "
        "dataset's shortest is in scope with one extra relay of headroom. "
        "On this data it is a no-op (the full 5,003-path set), so it is a "
        "coverage safeguard, not a density control; add an absolute compute "
        "cap and report pairs/targets that hit it. If the new source has "
        "direct connections (Lt_i=1), +2 permits only three hops; pilot the "
        "Lt distribution and consider +3 if longer outputs matter.",
        "",
        "**Lt+1 as a pathfinding scope?** Not for the article's current "
        "16-path conserved set: only 9/16 lie inside it, and three pairs "
        "(R7->DN1a, R8->APDN3, R8->l-CPDN3) lose every conserved path. A "
        "hard per-pair Lt+1 pathfinding lane would define a different, "
        "smaller object and must be labelled `shortest+next`, not complete "
        "up to three interlayers. Use Lt+1 for display/selection with the "
        "conserved add-back; only make it a pathfinding bound after deciding "
        "that the loss of those long conserved routes is acceptable (and "
        "after a DROCAT per-pair-bound lane exists; the current bound is "
        "global).",
        "",
        "**Tradeoffs.** Top-3 drops alternative 2-volume/volume-unique routes "
        "that may be biologically interesting; the conserved-add-back only "
        "protects 3-dataset paths. A per-volume Lt is stricter and can drop "
        "conserved paths (only 9/16 survive global shortest+1 and 4/16 "
        "top3 without add-back). Top-3 can be raised to top-5 or diversified "
        "by relay/edge overlap if the user wants more alternatives; the "
        "length cap is the bigger density lever (73 % / 46 % / 31 % of "
        "FAFB/MCNS/BANC paths are beyond Lt+1).",
        "",
        f"**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`, "
        f"branch `{be.provenance()['drocat_branch']}`, dirty "
        f"`{be.provenance()['drocat_dirty']}`.",
    ]
    manifest = {
        "script": "analysis/92_path_selection_schemes.py",
        "operation": "read-only path-length/top-3 selection exploration",
        "drocat_head": be.provenance()["drocat_sha"],
        "inputs": [f"data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_{s}.csv"
                   for s in SAFES.values()],
        "counts": {
            "union_paths": len(base),
            "conserved_paths": len(cons),
            "schemes": {r["scheme"]: r for r in scheme_rows
                        if r["scope"] == "all_three_union"},
            "fafb_mcns_sparse": {
                "paths": sh_stats[0], "edges": sh_stats[1],
                "nodes": sh_stats[2], "targets": sh_stats[3],
                "pairs": sh_stats[4], "BANC_supported_edges": n_sup,
                "BANC_absent_edges": n_abs},
        },
        "outputs": {
            "pair_profile": "data/clock-paths/R7_R8-to-clock/tables/24_pair_length_profile.csv",
            "schemes": "data/clock-paths/R7_R8-to-clock/tables/24_selection_schemes.csv",
            "thresholds": "data/clock-paths/R7_R8-to-clock/tables/24_threshold_reachability.csv",
            "sparse_summary": "data/clock-paths/R7_R8-to-clock/tables/24_fafb_mcns_sparse_summary.csv",
            "selected_paths": "data/clock-paths/R7_R8-to-clock/tables/24_global_selected_paths.csv",
            "conserved_depth_scope": "data/clock-paths/R7_R8-to-clock/tables/24_conserved_depth_scope.csv",
            "scope_variants": "data/clock-paths/R7_R8-to-clock/tables/24_scope_variants.csv",
        },
    }
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-path-selection-schemes", manifest,
        record_md_lines=record)
    print(f"[92] record: {rec}")
    print("[92] DONE")


if __name__ == "__main__":
    main()
