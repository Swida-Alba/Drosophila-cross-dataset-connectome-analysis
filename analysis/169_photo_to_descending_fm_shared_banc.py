#!/usr/bin/env python
"""169 — FAFB+MCNS shared clock-including bridge network with BANC support.

The exact FAFB+MCNS full-path shared set is empty and the MCNS 1 % direct
production was stopped, so the shared unit is the **bridge triple** from
`clock_bridge_shared.csv`:

    source → first interior clock → DN family

This page keeps only the 316 triples present in both FAFB and MCNS.  Solid
edges are segment-level BANC direct support at >=3 synapses (the segment
source→clock or clock→DN has a BANC type edge); dashed = absent.  Every
edge and node hover carries FAFB, MCNS and BANC information.

Outputs
    data/clock-paths-32types/photo-to-descending/clock_including_summary/
      tables/bridge_shared_banc_{edges,nodes}.csv
      figures/photo-to-descending_1pct_clock-including_bridge-summary_shared_banc.html
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m86 = _load("m86", "86_merged_conserved_network.py")
m166 = _load("m166", "166_photo_to_descending_views.py")

LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "clock_including_summary"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO = {"R7", "R8", "R1-6", "HBeyelet"}
THRESHOLD = 0.01


def log(*a):
    print("[169]", *a, flush=True)


def direct_support(pairs, nodes):
    bodies = m166.banc_bodies_with_dn()
    m166.m113.DIRECT_ROOT = (
        cs32.PROCESSED_RUNS / "photo_to_descending_1pct_v1"
        / "banc_direct_finding")
    m166.m113.MAPPING = cs32.LABEL_MAP
    m166.m113.THRESHOLD = THRESHOLD
    direct = m166.m113.banc_direct_edges_finddirect(pairs, nodes, bodies)
    m166.add_banc_metrics(direct, bodies)
    return direct


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    cnt = pd.read_csv(TABLES / "clock_bridge_shared.csv")
    shared = cnt[cnt.shared_fm].copy()
    if shared.empty:
        cs32.fail("no FAFB+MCNS shared bridge triples")
    log(f"shared triples {len(shared):,}")
    edge_acc = defaultdict(lambda: {
        "fafb": 0, "mcns": 0, "n": 0,
        "rf": 0.0, "rm": 0.0, "df": 0, "dm": 0, "hops": 0})
    for r in shared.itertuples(index=False):
        if int(r.FAFB) <= 0 or int(r.MCNS) <= 0:
            continue
        for e in ((r.source, r.first_clock),
                  (r.first_clock, r.dn_family)):
            x = edge_acc[e]
            x["fafb"] += int(r.FAFB)
            x["mcns"] += int(r.MCNS)
            x["n"] += 1
            x["rf"] += float(r.min_ratio) * int(r.FAFB)
            x["rm"] += float(r.min_ratio) * int(r.MCNS)
            x["df"] += int(r.FAFB)
            x["dm"] += int(r.MCNS)
            x["hops"] = min(x["hops"] or 10**9, int(r.min_hops))
    pairs = sorted(edge_acc)
    nodes = {n for e in pairs for n in e}
    direct = direct_support(pairs, nodes)
    canon, vis = direct
    edge_rows = []
    for e, x in sorted(edge_acc.items()):
        d = (vis.get(e) if e[0] in m166.m113.VISUAL_LABELS
             else canon.get(e))
        supported = bool(d is not None) and e[0] not in m166.m113.VISUAL_SOURCES
        nt = d.get("banc_direct_nt") if d else None
        rf = x["rf"] / x["df"] if x["df"] else 0.0
        rm = x["rm"] / x["dm"] if x["dm"] else 0.0
        edge_rows.append({
            "source": e[0], "target": e[1],
            "weight": (x["fafb"] + x["mcns"]) / 2,
            "ratio": (rf + rm) / 2, "ratio_adj": (rf + rm) / 2,
            "nt_type": nt or "unknown", "nt_consensus": nt or "",
            "nt_agreement": "1/1" if nt else "0/1",
            "nt_votes": (f"FAFB/MCNS no call; BANC {nt or 'no call'}"),
            "weight_FAFB": x["fafb"], "ratio_FAFB": rf, "adj_FAFB": rf,
            "nt_FAFB": "", "weight_MCNS": x["mcns"],
            "ratio_MCNS": rm, "adj_MCNS": rm, "nt_MCNS": "",
            "n_shared_paths": x["n"], "is_visual_first": False,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": supported,
            "banc_direct_weight": (float(d["banc_direct_weight"])
                                   if d else None),
            "banc_direct_n_edges": (int(d["banc_direct_n_edges"])
                                    if d else None),
            "banc_direct_weight_max": (float(d["banc_direct_weight_max"])
                                       if d else None),
            "banc_direct_nt": nt,
            "banc_direct_ratio": (d.get("banc_direct_ratio") if d else None),
            "banc_direct_adj": (d.get("banc_direct_adj") if d else None),
        })
    edges = pd.DataFrame(edge_rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    edges = m86.add_adj_alpha(edges)
    # Node roles and per-dataset hover info.
    dn_labels = set(shared.dn_family)
    palette = cs32.normalized_clock_colors()
    node_rows = []
    for n in sorted(nodes):
        if n in PHOTO:
            role, color = "source", m166.SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", m166.TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", palette.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        sub = shared[(shared.source == n) | (shared.first_clock == n)
                     | (shared.dn_family == n)]
        fafb = int(sub.FAFB.sum())
        mcns = int(sub.MCNS.sum())
        inc = edges[(edges.source == n) | (edges.target == n)]
        supp = inc[inc.banc_direct_support]
        banc = (f"{len(supp)} direct edges / "
                f"{supp.banc_direct_weight.sum():g} wt"
                if len(supp) else "absent")
        if n in ("R1-6", "HBeyelet"):
            banc = "absent (no BANC source bodyIds)"
        info = {
            "FAFB": f"incident composed paths: {fafb}",
            "MCNS": f"incident composed paths: {mcns}",
            "BANC": banc,
        }
        node_rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": n, "name_FAFB": n, "name_MCNS": n, "name_BANC": n,
            "dataset_info": json.dumps(info, sort_keys=True),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    nodes_df = pd.DataFrame(node_rows)
    role_map = dict(zip(nodes_df.node, nodes_df.role))
    edges["source_group"] = edges.source.map(role_map).fillna("intermediate")
    edges["target_group"] = edges.target.map(role_map).fillna("intermediate")
    labels = {}
    for r in edges.itertuples(index=False):
        w = r.banc_direct_weight
        if w is None or not pd.notna(w):
            banc_txt = "absent"
        else:
            ratio = r.banc_direct_ratio
            adj = r.banc_direct_adj
            ratio_txt = (f"{float(ratio):.5g}"
                         if ratio is not None and pd.notna(ratio) else "NA")
            adj_txt = (f"{float(adj):.5g}"
                       if adj is not None and pd.notna(adj) else "NA")
            banc_txt = (f"{float(w):g} wt / {ratio_txt} ratio / "
                        f"{adj_txt} adj / {r.banc_direct_n_edges} edges")
        labels[(r.source, r.target)] = {
            "FAFB": (f"{int(r.weight_FAFB):,} composed paths / "
                     f"{float(r.ratio_FAFB):.4g} min-adj mean"),
            "MCNS": (f"{int(r.weight_MCNS):,} composed paths / "
                     f"{float(r.ratio_MCNS):.4g} min-adj mean"),
            "BANC direct": banc_txt,
            "NT": r.nt_votes,
            "Shared triples": int(r.n_shared_paths),
        }
    out_html = FIGS / ("photo-to-descending_1pct_clock-including_"
                       "bridge-summary_shared_banc.html")
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(THRESHOLD)
    m86.render_network(
        edges, nodes_df, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set()},
         "shared_all": {"FAFB+MCNS": set()}, "selected_all": set(),
         "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=(
            f"FAFB+MCNS shared bridge triples ({len(shared):,}); "
            "source → first clock → DN family. Solid = the segment has a "
            "BANC direct type edge at >=3 synapses; dashed = absent. "
            "Hover carries FAFB, MCNS and BANC values on every edge and "
            "node. This is a summary graph, not a continuous bodyId path "
            "topology; the FAFB 1 % full-path page is the path-level "
            "evidence."),
        metric_label="Composed paths (FAFB/MCNS mean)",
        unknown_nt_label="No NT call (F/M bridge)",
        network_layout="dagre", layout_randomize=False,
        group_colors={"BANC supported": "#374151",
                      "Shared (BANC absent)": "#9CA3AF"},
        out_dir=FIGS)
    edges.to_csv(TABLES / "bridge_shared_banc_edges.csv", index=False)
    nodes_df.to_csv(TABLES / "bridge_shared_banc_nodes.csv", index=False)
    log(f"edges {len(edges)} / nodes {len(nodes_df)}; "
        f"supported {int(edges.banc_direct_support.sum())} -> {out_html}")


if __name__ == "__main__":
    main()
