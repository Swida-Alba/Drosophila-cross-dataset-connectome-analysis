#!/usr/bin/env python
"""176 — DN BFS layers from photoreceptor types on the 1 % type graph.

No pathfinding.  Reads the stored `route_type_pairs_pruned.csv` from the
1 % clock→DN type production (the same pair-level graph the typed lane uses,
`connection_ratio_adj >= 0.01`) and runs a multi-source BFS from the photo
types.  DN exact types are **terminal**: the typed lane does not traverse a
DN target, so a DN node is recorded at its first layer and not expanded.

Sources
    FAFB: R7, R8, R1-6, HBeyelet
    MCNS: the R7/R8 native subtypes + R1-R6 + HBeyelet
    BANC: R7, R8 + the 11 layer-2 types

Outputs
    data/clock-paths-32types/photo-to-descending/bfs_layers/
      dn_bfs_layers.csv          per source group × DN type
      dn_layer_summary.csv       per source group × DN family
      dn_layer_counts.csv        per source group × layer
      README.md
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict, deque
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
ROOT = (cs32.PROCESSED_RUNS
        / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
        / "production" / "output_desc")
LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "bfs_layers"
THRESHOLD = 0.01
BANC_LAYER2 = ["L1", "L2", "L3", "L4", "T1", "aMe1", "aMe3", "aMe6a",
               "aMe10", "MTe40", "cM09"]


def log(*a):
    print("[176]", *a, flush=True)


def graph(lab):
    safe = SAFES[lab]
    p = ROOT / safe / "route_type_pairs_pruned.csv"
    if not p.is_file():
        cs32.fail(f"missing 1 % type graph: {p}")
    d = pd.read_csv(p)
    d = d[d.connection_ratio_adj >= THRESHOLD]
    adj = defaultdict(set)
    for r in d.itertuples(index=False):
        a, b = str(r.type_pre), str(r.type_post)
        adj[a].add(b)
    return adj, set(adj) | {b for v in adj.values() for b in v}


def source_groups(lab, nodes):
    labels = set(nodes)
    if lab == "FAFB":
        groups = {
            "R7": ["R7"], "R8": ["R8"], "R1-6": ["R1-6"],
            "HBeyelet": ["HBeyelet"],
        }
    elif lab == "MCNS":
        groups = {
            "R7": sorted(x for x in labels
                         if x == "R7" or x.startswith("R7")),
            "R8": sorted(x for x in labels
                         if x == "R8" or x.startswith("R8")),
            "R1-6": ["R1-R6"],
            "HBeyelet": ["HBeyelet"],
        }
    else:
        groups = {
            "R7": ["R7"], "R8": ["R8"],
            "layer2": [x for x in BANC_LAYER2 if x in labels],
        }
    groups = {k: [x for x in v if x in labels] for k, v in groups.items()}
    groups = {k: v for k, v in groups.items() if v}
    groups["all"] = sorted({x for v in groups.values() for x in v})
    return groups


def bfs(adj, sources, dn):
    dist = {s: 0 for s in sources if s in adj}
    q = deque(sorted(dist))
    while q:
        u = q.popleft()
        if u in dn:
            continue
        for v in adj.get(u, ()):
            if v in dist:
                continue
            dist[v] = dist[u] + 1
            if v not in dn:
                q.append(v)
    return dist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    LANE.mkdir(parents=True, exist_ok=True)
    type_rows = []
    counts_rows = []
    summary_rows = []
    for lab in only:
        adj, nodes = graph(lab)
        dn = {x for x in nodes if x.startswith("descending_")}
        groups = source_groups(lab, nodes)
        log(f"{lab}: {len(adj):,} nodes / {len(dn):,} DN types / "
            f"groups {list(groups)}")
        for group, sources in groups.items():
            dist = bfs(adj, sources, dn)
            layers = [dist.get(x) for x in sorted(dn)]
            reached = [x for x in layers if x is not None]
            counts = defaultdict(int)
            for x in reached:
                counts[x] += 1
            for layer in sorted(counts):
                counts_rows.append({
                    "volume": lab, "source_group": group,
                    "layer": layer, "dn_types": counts[layer],
                })
            for t in sorted(dn):
                type_rows.append({
                    "volume": lab, "source_group": group,
                    "dn_type": t,
                    "dn_family": t.split("::")[0],
                    "layer": dist.get(t),
                })
            for fam, sub in pd.DataFrame(
                    [{"dn_type": t, "dn_family": t.split("::")[0],
                      "layer": dist.get(t)} for t in sorted(dn)]
            ).groupby("dn_family"):
                vals = [x for x in sub.layer if pd.notna(x)]
                summary_rows.append({
                    "volume": lab, "source_group": group,
                    "dn_family": fam,
                    "dn_types": len(sub),
                    "reached": len(vals),
                    "layer_min": min(vals) if vals else None,
                    "layer_median": (sorted(vals)[len(vals) // 2]
                                     if vals else None),
                    "layer_max": max(vals) if vals else None,
                    "layer_counts": json.dumps(
                        {int(k): int(v) for k, v in
                         sub.layer.value_counts().sort_index().items()
                         if pd.notna(k)}),
                })
    types = pd.DataFrame(type_rows)
    counts = pd.DataFrame(counts_rows).sort_values(
        ["volume", "source_group", "layer"])
    summary = pd.DataFrame(summary_rows).sort_values(
        ["volume", "source_group", "dn_family"])
    types.to_csv(LANE / "dn_bfs_layers.csv", index=False)
    counts.to_csv(LANE / "dn_layer_counts.csv", index=False)
    summary.to_csv(LANE / "dn_layer_summary.csv", index=False)
    lines = [
        "# DN BFS layers from photoreceptor types (1 % type graph)",
        "",
        "No pathfinding. Multi-source BFS on the stored 1 % pruned type",
        "graph (`connection_ratio_adj >= 0.01`). DN exact types are",
        "terminal: they are recorded at their first layer and not expanded,",
        "matching the typed lane's target semantics.",
        "",
        "Sources: FAFB `R7 R8 R1-6 HBeyelet`; MCNS R7/R8 native subtypes +",
        "`R1-R6 HBeyelet`; BANC `R7 R8` + the 11 layer-2 types.",
        "",
        "## Layer totals",
        "",
    ]
    for lab in only:
        sub = counts[counts.source_group == "all"]
        lines.append(f"- **{lab}** (all photo sources): " + ", ".join(
            f"L{int(r.layer)}={int(r.dn_types)}" for r in sub.itertuples()))
    lines += [
        "",
        "## Files",
        "",
        "- `dn_bfs_layers.csv` — every DN exact type and its BFS layer.",
        "- `dn_layer_summary.csv` — per DN family min/median/max layer.",
        "- `dn_layer_counts.csv` — DN type counts per layer.",
        "",
        "The graph is the pair-level BFS universe used by the 1 % typed",
        "lane; the exact realized 1 % gate is applied later by a run, not",
        "by this BFS.",
        "",
    ]
    (LANE / "README.md").write_text("\n".join(lines))
    log(types.groupby(["volume", "source_group"]).layer.apply(
        lambda s: s.notna().sum()).to_string())
    log("DONE")


if __name__ == "__main__":
    main()
