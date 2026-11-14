#!/usr/bin/env python
"""114 — 3 % and 5 % threshold views of the direct-edge-supported shared network.

Question
    What does the FAFB+MCNS shared 2 % production look like when the shared
    paths are filtered at 3 % and 5 % adjusted ratio, keeping the direct BANC
    edge support (>=3 synapses)?

Inputs
    data/clock-paths/photo-to-clock/2pct-direct/tables/
      113_shared_paths.csv, 113_shared_edges.csv, 113_shared_nodes.csv
    data/processed/clock_network/clock_net_photo_to_clock_2pct_fm_banc_v1/
      production/<ds>/route_paths_type.csv (for filtered hop metrics)

Outputs
    data/clock-paths/photo-to-clock/2pct-direct/tables/thresholds/<tag>/
      114_{paths,edges,nodes,summary}.csv
    data/clock-paths/photo-to-clock/2pct-direct/figures/thresholds/<tag>/
      photo_to_clock_2pct_shared_banc_direct_edge_support_<tag>_network.html

Rule
    The 2 % shared path table is the baseline. A threshold view keeps paths
    with shared_min_ratio_adj > t, rebuilds the edge/node union from those
    paths, and joins the stored direct BANC support table. Edges are solid
    where BANC has a direct >=3-synapse edge, dashed otherwise. Hue = NT,
    alpha = mean adjusted-ratio strength band. No pathfinding is run.
"""
import importlib.util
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
sys.path.insert(0, str(be.VISPATH))

_spec113 = importlib.util.spec_from_file_location(
    "m113", Path(__file__).with_name("113_photo_2pct_three_banc_support_networks.py"))
m113 = importlib.util.module_from_spec(_spec113)
_spec113.loader.exec_module(m113)
m86 = m113.m86

LANE = cs.CLOCK_PATHS / "photo-to-clock" / "2pct-direct"
TABLES = LANE / "tables" / "thresholds"
FIGS = LANE / "figures" / "thresholds"
THRESHOLDS = ((0.03, "3pct"), (0.05, "5pct"))
CLOCK = set(cs.CLOCK_TYPES)
PHOTO = set(m113.PHOTO_SOURCES)


def log(*a):
    print(*a, flush=True)


def edge_stats(selected, by_path):
    rec = defaultdict(lambda: {
        "paths": set(), "lab": defaultdict(
            lambda: {"w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()})})
    for p in selected:
        toks = p.split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            r = rec[e]
            r["paths"].add(p)
            for lab in ("FAFB", "MCNS"):
                row = m113._row(by_path, lab, p)
                x = r["lab"][lab]
                x["w"] += float(row.weights[i])
                x["r"] += float(row.ratios[i])
                x["adj"] += (float(row.ratios_adj[i])
                             if row.ratios_adj[i] is not None else 0.0)
                if row.nt_types[i]:
                    x["nt"][row.nt_types[i]] += 1
    return rec


def build_view(t, tag, paths, base_edges, by_path):
    selected = paths[paths.shared_min_ratio_adj > t].copy()
    if selected.empty:
        cs.fail(f"{tag}: no shared path above {t:.0%}")
    stats = edge_stats(selected.path, by_path)
    base = base_edges.set_index(["source", "target"])
    rows = []
    for e, rec in sorted(stats.items()):
        if e not in base.index:
            cs.fail(f"{tag}: edge {e} missing from the 2 % support table")
        b = base.loc[e]
        votes = {lab: (rec["lab"][lab]["nt"].most_common(1)[0][0]
                       if rec["lab"][lab]["nt"] else None)
                 for lab in ("FAFB", "MCNS")}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        n = len(rec["paths"])
        rows.append({
            "source": e[0], "target": e[1],
            "weight": sum(rec["lab"][lab]["w"]/n for lab in ("FAFB", "MCNS"))/2,
            "ratio": sum(rec["lab"][lab]["r"]/n for lab in ("FAFB", "MCNS"))/2,
            "ratio_adj": sum(rec["lab"][lab]["adj"]/n
                             for lab in ("FAFB", "MCNS"))/2,
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1]}/{len(votes)}" if consensus else "0/2",
            "nt_votes": "; ".join(f"{lab} {votes[lab] or 'no call'}"
                                  for lab in ("FAFB", "MCNS")),
            "n_shared_paths": n,
            "is_visual_first": e[0] in m113.VISUAL_SOURCES,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": bool(b.banc_direct_support),
            "banc_direct_weight": b.banc_direct_weight,
            "banc_direct_n_edges": b.banc_direct_n_edges,
            "banc_direct_nt": b.banc_direct_nt,
            "banc_representable": bool(b.banc_representable),
        })
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    edges = m86.add_adj_alpha(edges)

    colors = m86.clock_color_map()
    nodes = []
    for node in sorted(set(edges.source) | set(edges.target),
                       key=lambda x: (0 if x in PHOTO else 1 if x in CLOCK else 2, x)):
        role = "source" if node in PHOTO else "target" if node in CLOCK else "relay"
        color = (m113.m89.SOURCE_COLOR if role == "source"
                 else colors[node] if role == "target" else m86.RELAY_COLOR)
        inc = edges[(edges.source == node) | (edges.target == node)]
        nodes.append({"node": node, "role": role, "color": color,
                      "figure": True, "n_edges": len(inc),
                      "supported_edges": int(inc.banc_direct_support.sum()),
                      "absent_edges": int((~inc.banc_direct_support).sum())})
    nodes = pd.DataFrame(nodes)
    out_tab = TABLES / tag
    out_fig = FIGS / tag
    out_tab.mkdir(parents=True, exist_ok=True)
    out_fig.mkdir(parents=True, exist_ok=True)
    selected.to_csv(out_tab / "114_paths.csv", index=False)
    edges.to_csv(out_tab / "114_edges.csv", index=False)
    nodes.to_csv(out_tab / "114_nodes.csv", index=False)
    summary = pd.DataFrame([
        ("threshold", t),
        ("baseline", "2 % FAFB+MCNS shared paths"),
        ("paths", len(selected)),
        ("edges", len(edges)),
        ("nodes", len(nodes)),
        ("clock_types", len(set(edges.target) & CLOCK)),
        ("direct_supported_edges", int(edges.banc_direct_support.sum())),
        ("direct_absent_edges", int((~edges.banc_direct_support).sum())),
        ("direct_supported_share", float(edges.banc_direct_support.mean())),
        ("visual_first_edges", int(edges.is_visual_first.sum())),
        ("intra_clock_edges", int(edges.intra_clock.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(out_tab / "114_summary.csv", index=False)
    note = (
        f"{tag} threshold view of the 2 % FAFB+MCNS shared paths: "
        f"{len(selected):,} paths / {len(edges):,} edges / {len(nodes)} nodes. "
        f"Solid = BANC direct edge support at >=3 synapses; dashed = shared "
        f"without BANC support. Hue = NT; alpha = mean adjusted-ratio strength. "
        f"{int(edges.banc_direct_support.sum())}/{len(edges)} edges supported "
        f"({edges.banc_direct_support.mean():.1%}).")
    out_html = out_fig / (
        f"photo_to_clock_2pct_shared_banc_direct_edge_support_{tag}_network.html")
    m86.render_network(
        edges, nodes, {},
        {"all3": set(),
         "shared_fig": {"FAFB+MCNS": set(selected.path)},
         "shared_all": {"FAFB+MCNS": set(selected.path)},
         "selected_all": set(selected.path),
         "selected_fig": set(selected.path)},
        out_html, "support",
        base_filename=out_html.stem,
        note_override=note,
        metric_label="Synapses (FAFB+MCNS mean)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=out_fig)
    log(f"[114] {tag}: {len(selected)} paths / {len(edges)} edges / "
        f"{len(nodes)} nodes; direct {int(edges.banc_direct_support.sum())} "
        f"({edges.banc_direct_support.mean():.1%}); {out_html}")
    return summary


def main():
    m86.apply_nt_palette()
    log(f"[114] threshold direct-edge views — {datetime.now():%Y-%m-%d %H:%M:%S}")
    paths = pd.read_csv(LANE / "tables" / "113_shared_paths.csv")
    base_edges = pd.read_csv(LANE / "tables" / "113_shared_edges.csv")
    frames, snap = m113.load_frames()
    by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
               for lab in ("FAFB", "MCNS")}
    summaries = [build_view(t, tag, paths, base_edges, by_path)
                 for t, tag in THRESHOLDS]
    combined = pd.concat([s.assign(tag=tag) for s, (_, tag) in
                          zip(summaries, THRESHOLDS)], ignore_index=True)
    combined.to_csv(TABLES / "114_threshold_summary.csv", index=False)
    log("[114] DONE")


if __name__ == "__main__":
    main()
