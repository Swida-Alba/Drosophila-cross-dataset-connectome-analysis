#!/usr/bin/env python
"""94 — grouped-source per-pair scoped R7/R8→clock coverage network.

Question
    After DROCAT efad4b43, the three grouped-source per-pair runs are
    complete with the type-simple universe (no type revisits), the
    max-of-local Lt+2 scope and one layered forward/backward validation
    pass per type walk. Which 3-dataset conserved paths and which
    top-3-per-pair coverage paths should the sparse R7/R8→clock network
    carry?

Inputs
    data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/
      scoped_simple_v1/production/<ds>/route_paths_type.csv,
      route_connection_type.csv, type_prune_manifest.json
      scoped_simple_v1/external/scope_max_<ds>.csv
    The grouped mapping is
    data/clock_validated_expanded/LabelMapper_clock_plus_R7R8_families.json.

Outputs
    data/clock-paths/R7_R8-to-clock/tables/26_grouped_scope_{paths,edges,nodes,summary}.csv
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_grouped_scope_coverage_network.html
    records/<date>_type_mapper-r7r8-grouped-scope-analysis/

Rule
    Per source-target pair, Lt is the max of the three volumes' validated
    shortest lengths from the production external scope table (the same
    Lt that drove pathfinding). Candidate coverage paths are Lt/Lt+1; keep
    top-3 per pair by realized adjusted ratio, then weight, then support
    count, and add all 3-dataset conserved paths. The drawn edges are the
    union of those complete paths; conserved edges are solid and
    non-conserved coverage edges are dashed. This replaces the
    exploration's display suggestion with one concrete figure; the
    global-bound `89` lane remains the article reference.
"""
import importlib.util
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)
_spec89 = importlib.util.spec_from_file_location(
    "m89", Path(__file__).with_name("89_type_pruned_paths.py"))
m89 = importlib.util.module_from_spec(_spec89)
_spec89.loader.exec_module(m89)

RUN_ROOT = cs.PROCESSED_RUNS / "clock_net_r7r8_grouped_scope_v1"
SIMPLE_ROOT = RUN_ROOT / "scoped_simple_v1"
SCOPED_ROOT = SIMPLE_ROOT / "production"
EXTERNAL = SIMPLE_ROOT / "external"
LOCAL_EXTERNAL = SIMPLE_ROOT / "external_local"
OUT_FIG = (cs.PATH_FIGURES
           / "clock_r7r8_to_clock_grouped_scope_coverage_network.html")
LABELS = ["FAFB", "MCNS", "BANC"]


def log(*a):
    print(*a, flush=True)


def main():
    log(f"[94] grouped scoped coverage — {datetime.now():%Y-%m-%d %H:%M:%S}")
    m89.TYPED_ROOT = SCOPED_ROOT
    (paths, edge_lookup, edge_nt, manifests, native_counts, _last_meta,
     typed_paths, typed_edges, mapping_stats) = m89.load_typed()
    # `load_typed` keys path_meta globally, so a conserved path keeps the
    # last volume's realization. Rank on the strongest realization instead.
    path_meta = {}
    for lab in LABELS:
        for r in typed_paths[lab].itertuples():
            cand = {
                "min_ratio_adj": float(r.min_ratio_adj),
                "min_weight": float(r.min_weight),
                "realized_paths": int(r.realized_paths),
                "chain_revisit": bool(r.chain_revisit),
                "ratio_adj_complete": bool(r.ratio_adj_complete),
                "all_relays_confident": bool(r.all_relays_confident),
                "mapping_fallbacks": r.mapping_fallbacks,
            }
            prev = path_meta.get(r.path)
            if prev is None or (cand["min_ratio_adj"],
                                cand["min_weight"]) > (
                    prev["min_ratio_adj"], prev["min_weight"]):
                path_meta[r.path] = cand
    for lab in LABELS:
        m = manifests[lab]
        if not m.get("type_pruned_complete") or not m.get("filter_complete"):
            cs.fail(
                f"{lab}: scoped run is not complete "
                f"(type_pruned_complete={m.get('type_pruned_complete')}, "
                f"filter_complete={m.get('filter_complete')}, "
                f"reason={m.get('completeness_reason')})")
        if m.get("validation_basis") != "layered_fwd_bwd":
            cs.fail(f"{lab}: expected the layered typed lane, got "
                    f"validation_basis={m.get('validation_basis')!r}")
        if m.get("revisit_policy") != "simple":
            cs.fail(f"{lab}: expected the type-simple revisit policy, got "
                    f"{m.get('revisit_policy')!r}")
        if not m.get("scope_complete"):
            cs.fail(f"{lab}: per-pair scope is not complete")
    sel = m89.select(paths, path_meta)
    all_paths = set().union(*paths.values())
    present = {p: {lab for lab in LABELS if p in paths[lab]}
               for p in all_paths}
    length = {p: p.count("->") for p in all_paths}
    scope = pd.read_csv(EXTERNAL / "scope_max_flywire_FAFB_v783.csv")
    if len(scope) != 42 or scope.duplicated(
            ["source_type", "target_type"]).any():
        cs.fail("external scope table is not the 42-pair set")
    scope_meta = {(r.source_type, r.target_type): r
                  for r in scope.itertuples()}
    local_scope = {}
    for lab in LABELS:
        p = LOCAL_EXTERNAL / (
            f"scope_local_{cs.SAFE[m89.DATASETS[lab][0]]}.csv")
        local_scope[lab] = pd.read_csv(p).set_index(
            ["source_type", "target_type"])
    lt = {k: int(r.Lt) for k, r in scope_meta.items()
          if pd.notna(r.Lt)}
    bound = {k: int(r.max_hops) for k, r in scope_meta.items()
             if pd.notna(r.max_hops)}
    lt_data = defaultdict(lambda: 10**9)
    for p in all_paths:
        pair = (p.split("->")[0], p.split("->")[-1])
        lt_data[pair] = min(lt_data[pair], length[p])
    if not set(lt_data) <= set(lt):
        cs.fail("an accepted path pair has no scope Lt: "
                f"{sorted(set(lt_data) - set(lt))[:5]}")
    if any(length[p] > bound[(p.split("->")[0], p.split("->")[-1])]
           for p in all_paths):
        cs.fail("an accepted path exceeds its per-pair scope bound")

    # Top-3 per source-target pair within scope-Lt/Lt+1, by realized adj,
    # then weight, then support.
    candidates = {p for p in all_paths
                  if length[p] <= lt[(p.split("->")[0],
                                      p.split("->")[-1])] + 1}
    ranked = sorted(
        candidates,
        key=lambda p: (-path_meta[p]["min_ratio_adj"],
                       -path_meta[p]["min_weight"],
                       -len(present[p]), p))
    chosen, n_by_pair = set(), Counter()
    for p in ranked:
        pair = (p.split("->")[0], p.split("->")[-1])
        if n_by_pair[pair] >= 3:
            continue
        chosen.add(p)
        n_by_pair[pair] += 1
    conserved = set(sel["all3"])

    def top_conserved(group_col, k):
        per = {}
        for lab in LABELS:
            d = typed_paths[lab].copy()
            d["pair"] = d.source_group + "->" + d.target
            key = "pair" if group_col == "pair" else "target"
            per[lab] = set(d.sort_values(
                ["min_ratio_adj", "min_weight", "all_relays_confident",
                 "path"],
                ascending=[False, False, False, True])
                .groupby(key).head(k).path)
        return set.intersection(*per.values())

    conserved_top10_pair = top_conserved("pair", 10)
    conserved_top10_type = top_conserved("target", 10)
    conserved_top100_pair = top_conserved("pair", 100)
    conserved_top100_type = top_conserved("target", 100)
    conserved_top500_pair = top_conserved("pair", 500)
    conserved_top1000_pair = top_conserved("pair", 1000)
    conserved_top1000_type = top_conserved("target", 1000)
    top1000_candidates = {}
    for lab in LABELS:
        d = typed_paths[lab].copy()
        d["pair"] = d.source_group + "->" + d.target
        d = d.sort_values(
            ["min_ratio_adj", "min_weight", "all_relays_confident", "path"],
            ascending=[False, False, False, True])
        top1000_candidates[lab] = int(len(d.groupby("pair").head(1000)))
    selected = chosen | conserved

    # Build a sel-shaped object for the existing merge/render helpers.
    pair_paths = defaultdict(set)
    for p in selected:
        pair_paths["+".join(sorted(present[p]))].add(p)
    topo = m89.topology(selected, conserved)
    sparse_sel = {
        "all3": conserved,
        "shared_all": dict(pair_paths),
        "shared_fig": dict(pair_paths),
        "selected_all": selected, "selected_fig": selected,
        "path_class": {p: ("conserved" if p in conserved
                           else "shared:" + "+".join(sorted(present[p])))
                       for p in selected},
        "full": topo,
        "figure": {
            "edge_class": dict(topo["edge_class"]),
            "nodes": set(topo["nodes"]),
        },
    }
    edges, labels = m89.merge_edges(sparse_sel, edge_lookup, edge_nt)
    # All non-conserved coverage edges are one dashed group; `merges_edges`
    # only knows the 2-volume shared class, so rebuild the support text and
    # the hover conservation line for dataset-unique paths too.
    support = {e: sorted({"+".join(sorted(present[p]))
                          for p in ps})
               for e, ps in topo["edge_paths"].items()}
    non_cons = edges["class"] == "shared"
    edges.loc[non_cons, "edge_group"] = "Coverage (non-conserved)"
    edges.loc[non_cons, "line_style"] = "dashed"
    edges.loc[non_cons, "path_pairs"] = [
        ";".join(support[(s, t)])
        for s, t in zip(edges.loc[non_cons, "source"],
                        edges.loc[non_cons, "target"])]
    for e, custom in labels.items():
        custom["Conservation"] = (
            "Conserved path (3 volumes)"
            if topo["edge_class"][e] == "conserved"
            else "Coverage path (non-conserved)")

    # Source R7/R8 NT is a group majority, not a per-body measurement.
    # Carry each volume's agreement/votes into the source edge table and
    # hover so FAFB's heterogeneous R7 group is not hidden behind the
    # three-volume consensus label.
    src_nt = {}
    for lab in LABELS:
        p = (SCOPED_ROOT / cs.SAFE[m89.DATASETS[lab][0]]
             / "route_connection_type.csv")
        c = pd.read_csv(p)
        if "nt_agreement" not in c.columns:
            continue
        sub = c[c.type_pre.isin(["R7", "R8"])]
        src_nt[lab] = {
            str(r.type_pre): {
                "nt_type": r.nt_type,
                "nt_agreement": float(r.nt_agreement),
                "nt_n": int(r.nt_n),
                "nt_ambiguous": bool(r.nt_ambiguous),
                "nt_votes": r.nt_votes,
            }
            for r in sub.itertuples()}
    for lab in LABELS:
        edges[f"source_nt_agreement_{lab}"] = [
            (src_nt.get(lab, {}).get(r.source, {}).get("nt_agreement")
             if r.source in ("R7", "R8") else None)
            for r in edges.itertuples()]
        edges[f"source_nt_n_{lab}"] = [
            (src_nt.get(lab, {}).get(r.source, {}).get("nt_n")
             if r.source in ("R7", "R8") else None)
            for r in edges.itertuples()]
        edges[f"source_nt_ambiguous_{lab}"] = [
            (src_nt.get(lab, {}).get(r.source, {}).get("nt_ambiguous")
             if r.source in ("R7", "R8") else None)
            for r in edges.itertuples()]
    for e, custom in labels.items():
        if e[0] not in ("R7", "R8"):
            continue
        parts = []
        for lab in LABELS:
            m = src_nt.get(lab, {}).get(e[0])
            if not m:
                continue
            parts.append(
                f"{lab} {m['nt_type']} {m['nt_agreement']:.1%}"
                f" ({m['nt_n']} calls"
                + (", ambiguous" if m["nt_ambiguous"] else "") + ")")
        custom["Source NT agreement"] = "; ".join(parts)
    colors = m86.clock_color_map()
    nodes = m86.node_table(sparse_sel, colors)
    nodes.loc[nodes["role"] == "source", "color"] = m89.SOURCE_COLOR

    n_clock = len(set(edges.target) & m89.CLOCK)
    note = (
        f"Grouped-source per-pair scope (type-simple, per-volume local "
        f"Lt + 2; FAFB/MCNS <=7, BANC <=8; layered forward/backward "
        f"validation). Coverage display: top-3 per "
        f"source-target pair within scope-Lt/Lt+1 plus all 3-dataset "
        f"conserved paths. "
        f"{len(selected):,} paths / {len(edges):,} edges / "
        f"{len(nodes)} nodes; {len(conserved)} conserved paths solid; "
        f"{len(selected) - len(conserved):,} coverage paths dashed. Edge "
        "weights/ratios are means over holding volumes; NT labels only when "
        "at least two volumes agree. R7/R8 share one source colour; source "
        "NT is a group majority and the hover lists each volume's agreement "
        "(FAFB R7 is ambiguous). "
        f"{n_clock} of 21 clock types are reached.")
    page = m86.render_network(
        edges, nodes, labels, sparse_sel, OUT_FIG, "dataset",
        base_filename="clock_r7r8_to_clock_grouped_scope_coverage",
        note_override=note, metric_label="Synapses (mean over holders)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"Conserved (3 datasets)": "#374151",
                      "Coverage (non-conserved)": "#9CA3AF"})

    path_rows = []
    for p in sorted(selected):
        m = path_meta[p]
        path_rows.append({
            "path": p, "source": p.split("->")[0],
            "target": p.split("->")[-1],
            "pair": p.split("->")[0] + "->" + p.split("->")[-1],
            "length": length[p],
            "scope_Lt": lt[(p.split("->")[0], p.split("->")[-1])],
            "global_min_Lt": lt_data[(p.split("->")[0],
                                      p.split("->")[-1])],
            "support_volumes": len(present[p]),
            "datasets": "+".join(sorted(present[p])),
            "min_ratio_adj": m["min_ratio_adj"],
            "min_weight": m["min_weight"],
            "chain_revisit": m["chain_revisit"],
            "conserved": p in conserved,
            "coverage_top3": p in chosen,
        })
    path_df = pd.DataFrame(path_rows)
    def ival(v):
        return int(v) if pd.notna(v) else None

    pair_rows = []
    for (src, tgt), sm in sorted(scope_meta.items()):
        cand = {p for p in candidates
                if (p.split("->")[0], p.split("->")[-1]) == (src, tgt)}
        sel_i = {p for p in selected
                 if (p.split("->")[0], p.split("->")[-1]) == (src, tgt)}
        cons_i = sel_i & conserved
        row = {
            "source": src, "target": tgt,
            "Lt_FAFB": ival(sm.Lt_FAFB), "Lt_MCNS": ival(sm.Lt_MCNS),
            "Lt_BANC": ival(sm.Lt_BANC), "scope_Lt": ival(sm.Lt),
            "global_min_Lt": (lt_data[(src, tgt)]
                             if (src, tgt) in lt_data else None),
            "scope_bound": ival(sm.max_hops),
            "scope_status": sm.status,
            **{f"production_bound_{lab}":
               ival(local_scope[lab].loc[(src, tgt)].max_hops)
               for lab in LABELS},
            "candidate_paths": len(cand),
            "coverage_paths": len(chosen & sel_i),
            "conserved_paths": len(cons_i),
            "selected_paths": len(sel_i),
            "best_path": None, "best_length": None,
            "best_min_ratio_adj": None, "best_min_weight": None,
            "best_support": None,
        }
        if sel_i:
            best = max(sel_i, key=lambda p: (
                path_meta[p]["min_ratio_adj"],
                path_meta[p]["min_weight"], p))
            row.update({
                "best_path": best,
                "best_length": length[best],
                "best_min_ratio_adj": path_meta[best]["min_ratio_adj"],
                "best_min_weight": path_meta[best]["min_weight"],
                "best_support": len(present[best]),
            })
        pair_rows.append(row)
    pair_df = pd.DataFrame(pair_rows)
    if len(pair_df) != 42:
        cs.fail(f"expected 42 grouped source-target pairs, got {len(pair_df)}")
    summary = pd.DataFrame([
        ("scope", "grouped R7/R8, type-simple, per-volume local Lt + 2 "
                  "(FAFB/MCNS <=7, BANC <=8)"),
        ("display_scope", "common max-of-local reference"),
        ("validation_basis", "layered_fwd_bwd"),
        ("revisit_policy", "simple"),
        ("pairs_with_paths", int((pair_df.selected_paths > 0).sum())),
        ("scope_complete", all(manifests[l].get("scope_complete")
                               for l in LABELS)),
        ("filter_complete", all(manifests[l].get("filter_complete")
                                for l in LABELS)),
        ("typed_paths_native", " / ".join(
            f"{l} {native_counts[l]}" for l in LABELS)),
        ("typed_paths_mapped", " / ".join(
            f"{l} {len(paths[l])}" for l in LABELS)),
        ("union_paths", len(all_paths)),
        ("source_target_pairs", len(pair_df)),
        ("pairs_with_conserved", int((pair_df.conserved_paths > 0).sum())),
        ("coverage_candidate_paths", len(candidates)),
        ("coverage_selected_paths", len(selected)),
        ("conserved_paths", len(conserved)),
        ("conserved_top10_per_pair", len(conserved_top10_pair)),
        ("conserved_top10_per_type", len(conserved_top10_type)),
        ("conserved_top100_per_pair", len(conserved_top100_pair)),
        ("conserved_top100_per_type", len(conserved_top100_type)),
        ("conserved_top500_per_pair", len(conserved_top500_pair)),
        ("conserved_top1000_per_pair", len(conserved_top1000_pair)),
        ("conserved_top1000_per_type", len(conserved_top1000_type)),
        ("top1000_candidates_FAFB", top1000_candidates["FAFB"]),
        ("top1000_candidates_MCNS", top1000_candidates["MCNS"]),
        ("top1000_candidates_BANC", top1000_candidates["BANC"]),
        ("coverage_paths", len(selected - conserved)),
        ("selected_revisit_paths", int(path_df.chain_revisit.sum())),
        ("edges", len(edges)), ("nodes", len(nodes)),
        ("clock_types", n_clock),
        ("drocat_head", be.provenance()["drocat_sha"]),
    ], columns=["metric", "value"])
    outputs = {
        "paths": cs.write_path_table(
            "26_grouped_scope_paths.csv", path_df),
        "pairs": cs.write_path_table(
            "26_grouped_scope_pairs.csv", pair_df),
        "edges": cs.write_path_table(
            "26_grouped_scope_edges.csv", edges),
        "nodes": cs.write_path_table(
            "26_grouped_scope_nodes.csv", nodes),
        "summary": cs.write_path_table(
            "26_grouped_scope_summary.csv", summary),
        "figure": page,
    }
    for k, v in outputs.items():
        log(f"[94] {k}: {v}")

    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-grouped-scope-analysis",
        {
            "script": "analysis/94_grouped_scoped_analysis.py",
            "operation": "grouped-source per-pair scoped coverage network",
            "drocat_head": be.provenance()["drocat_sha"],
            "typed_root": str(SCOPED_ROOT.relative_to(be.PROJECT)),
            "counts": {
                "union_paths": len(all_paths),
                "source_target_pairs": len(pair_df),
                "pairs_with_conserved": int(
                    (pair_df.conserved_paths > 0).sum()),
                "coverage_candidates": len(candidates),
                "selected_paths": len(selected),
                "conserved_paths": len(conserved),
                "conserved_top10_per_pair": len(conserved_top10_pair),
                "conserved_top10_per_type": len(conserved_top10_type),
                "conserved_top100_per_pair": len(conserved_top100_pair),
                "conserved_top100_per_type": len(conserved_top100_type),
                "conserved_top500_per_pair": len(conserved_top500_pair),
                "conserved_top1000_per_pair": len(conserved_top1000_pair),
                "conserved_top1000_per_type": len(conserved_top1000_type),
                "top1000_candidates": top1000_candidates,
                "source_nt": {
                    lab: {src: src_nt.get(lab, {}).get(src)
                          for src in ("R7", "R8")}
                    for lab in LABELS},
                "coverage_paths": len(selected - conserved),
                "selected_revisit_paths": int(path_df.chain_revisit.sum()),
                "edges": len(edges), "nodes": len(nodes),
                "clock_types": n_clock,
            },
            "outputs": {k: str(v.relative_to(be.PROJECT))
                        for k, v in outputs.items()},
        },
        record_md_lines=[
            f"# 94 — grouped-source per-pair scoped coverage network  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** With DROCAT `efad4b43`'s layered typed lane "
            "(one forward/backward validation per type walk), the "
            "type-simple universe, and the max-of-local Lt+2 scope complete "
            "on all three volumes, which paths should the sparse "
            "R7/R8→clock coverage network carry?",
            "",
            "**Inputs.** The complete grouped-source scoped runs at "
            "`data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/"
            "scoped_simple_v1/production/`: 42 source-target pairs, grouped "
            "R7/R8 sources, type-simple policy (no type revisits), "
            "per-volume local Lt+2 (FAFB/MCNS <=7, BANC <=8), layered "
            "forward/backward validation, no bodyId witness rows. All three "
            "runs report `type_pruned_complete=true`, "
            "`filter_complete=true` and `scope_complete=true`.",
            "",
            f"**Display rule.** Scope Lt per source-target pair (the max of "
            f"the three validated shortest lengths from the external scope "
            f"table); keep Lt/Lt+1; top-3 per pair by realized adjusted "
            f"ratio → weight → support; add all 3-dataset conserved paths. "
            f"Selected "
            f"**{len(selected)} paths** ({len(conserved)} conserved + "
            f"{len(selected) - len(conserved)} coverage), "
            f"**{len(edges)} edges / {len(nodes)} nodes**, "
            f"**{n_clock}/21 targets** across "
            f"**{int((pair_df.selected_paths > 0).sum())}/42 pairs**. "
            "Conserved edges are solid; non-conserved coverage edges are "
            "one dashed group.",
            "",
            "**Caveat.** This is the sparse display; the scoped run itself "
            "is complete but much larger. The revisit policy is `simple`: "
            "type-revisit paths are excluded, so this is not the earlier "
            "bounded-revisit universe. Candidate-pool audits: top-10 per "
            f"pair keeps {len(conserved_top10_pair)}/{len(conserved)}, "
            f"top-10 per type {len(conserved_top10_type)}/{len(conserved)}, "
            f"top-100 per pair {len(conserved_top100_pair)}/{len(conserved)}, "
            f"top-100 per type {len(conserved_top100_type)}/{len(conserved)}, "
            f"top-500 per pair {len(conserved_top500_pair)}/{len(conserved)}, "
            f"top-1000 per pair {len(conserved_top1000_pair)}/{len(conserved)}. "
            "Top-100 is not safe for the conserved set; the full complete "
            "set is used. Source R7/R8 NT is a **group majority**, not a "
            "per-body measurement: FAFB R7 is glutamate 206/469 (43.9 %, "
            "ambiguous), FAFB R8 acetylcholine 281/482 (58.3 %), MCNS R7/R8 "
            "histamine 1300/1300 and 1329/1329, BANC R7 906/911 (99.5 %) "
            "and R8 894/900 (99.3 %); the edge hover lists each volume's "
            "calls. The "
            "global-bound `89` lane remains the article reference, and this "
            "figure does not replace it.",
        ])
    log(f"[94] record: {rec}")
    log("[94] DONE")


if __name__ == "__main__":
    main()
