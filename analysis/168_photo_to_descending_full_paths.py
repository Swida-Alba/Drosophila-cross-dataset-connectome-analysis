#!/usr/bin/env python
"""168 — full path-level photo-to-descending networks (FAFB 1 %).

The summary pages collapse each path to source → first clock → DN family.
This script renders the **full path topology** instead: every relay node and
every hop of the selected FAFB 1 % paths, with no collapsing.

Two pages:
    * clock-including: the 1,423 paths carrying at least one interior clock
      label (309 nodes / 771 edges);
    * all accepted: the 23,486 FAFB 1 % paths (1,621 nodes / 6,519 edges).

Edges carry the FAFB mean weight/ratio/adj and the single-volume NT call;
BANC support is direct edge finding at >=3 synapses over the 32-label BANC
roster.  Only the FAFB 1 % production exists (MCNS/BANC 1 % direct were
stopped), so both pages are FAFB-only and say so.

Outputs
    data/clock-paths-32types/photo-to-descending/1pct/
      tables/full_paths_clock_including_{edges,nodes}.csv
      tables/full_paths_all_{edges,nodes}.csv
      figures/photo-to-descending_1pct_clock-including_full-paths.html
      figures/photo-to-descending_1pct_all_full-paths.html
"""
from __future__ import annotations

import importlib.util
import sys
from collections import Counter, defaultdict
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
m89 = _load("m89", "89_type_pruned_paths.py")
m166 = _load("m166", "166_photo_to_descending_views.py")

LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "1pct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
PROD = (cs32.PROCESSED_RUNS / "photo_to_descending_1pct_v1"
        / "production" / "family" / "flywire_FAFB_v783"
        / "route_paths_type.csv")
CLOCK = set(cs32.CLOCK_TYPES)
#: FAFB queried sources.  The BANC layer-2 labels in m166.PHOTO are relays
#: in an FAFB path and must stay grey, not source-blue.
PHOTO = {"R7", "R8", "R1-6", "HBeyelet"}
THRESHOLD = 0.01


def log(*a):
    print("[168]", *a, flush=True)


def full_edges(df, direct):
    """Single-volume edge table from full path rows."""
    canon, vis = direct
    rec = defaultdict(lambda: {
        "paths": set(), "w": 0.0, "r": 0.0, "adj": 0.0,
        "nt": Counter()})
    for r in df.itertuples(index=False):
        toks = str(r.path).split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["paths"].add(r.path)
            x["w"] += float(r.weights[i])
            x["r"] += float(r.ratios[i])
            x["adj"] += (float(r.ratios_adj[i])
                         if r.ratios_adj[i] is not None else 0.0)
            if r.nt_types[i]:
                x["nt"][r.nt_types[i]] += 1
    rows = []
    for e, x in sorted(rec.items()):
        d = (vis.get(e) if e[0] in m166.m113.VISUAL_LABELS
             else canon.get(e))
        n = len(x["paths"])
        nt = x["nt"].most_common(1)[0][0] if x["nt"] else None
        supported = bool(d is not None) and e[0] not in m166.m113.VISUAL_SOURCES
        rows.append({
            "source": e[0], "target": e[1],
            "weight": x["w"] / n, "ratio": x["r"] / n,
            "ratio_adj": x["adj"] / n,
            "nt_type": nt or "unknown", "nt_consensus": nt or "",
            "nt_agreement": "1/1" if nt else "0/1",
            "nt_votes": f"FAFB {nt or 'no call'}",
            "weight_FAFB": x["w"] / n, "ratio_FAFB": x["r"] / n,
            "adj_FAFB": x["adj"] / n, "nt_FAFB": nt or "",
            "weight_MCNS": float("nan"), "ratio_MCNS": float("nan"),
            "adj_MCNS": float("nan"), "nt_MCNS": "",
            "n_shared_paths": n, "is_visual_first": False,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": supported,
            "banc_direct_weight": (float(d["banc_direct_weight"])
                                   if d else None),
            "banc_direct_n_edges": (int(d["banc_direct_n_edges"])
                                    if d else None),
            "banc_direct_weight_max": (float(d["banc_direct_weight_max"])
                                       if d else None),
            "banc_direct_nt": (d.get("banc_direct_nt") if d else None),
            "banc_direct_ratio": (d.get("banc_direct_ratio") if d else None),
            "banc_direct_adj": (d.get("banc_direct_adj") if d else None),
        })
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def full_nodes(edges, names, dn_labels):
    colors = m86.clock_color_map()
    rows = []
    for n in sorted(set(edges.source) | set(edges.target),
                    key=lambda x: (0 if x in PHOTO else
                                   1 if x in dn_labels else
                                   2 if x in CLOCK else 3, x)):
        if n in PHOTO:
            role, color = "source", m166.SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", m166.TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", colors.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        inc = edges[(edges.source == n) | (edges.target == n)]
        nm = names.get(n, {})
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": nm.get("label", n),
            "name_FAFB": nm.get("name_FAFB", n),
            "name_MCNS": nm.get("name_MCNS", n),
            "name_BANC": nm.get("name_BANC", n),
            "dataset_info": nm.get("dataset_info", ""),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    return pd.DataFrame(rows)


def edge_labels(edges):
    out = {}
    for r in edges.itertuples(index=False):
        out[(r.source, r.target)] = {
            "FAFB": f"{r.weight_FAFB:g} wt / {r.ratio_FAFB:.5g} ratio / "
                    f"{r.adj_FAFB:.5g} adj",
            "BANC direct": (f"{r.banc_direct_weight:g} wt / "
                            f"{r.banc_direct_ratio:.5g} ratio / "
                            f"{r.banc_direct_adj:.5g} adj"
                            if (pd.notna(r.banc_direct_weight)
                                and pd.notna(r.banc_direct_ratio))
                            else "absent"),
            "NT": r.nt_votes,
            "FAFB paths": int(r.n_shared_paths),
        }
    return out


def render(df, tag, title, note, direct):
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(THRESHOLD)
    frame = df.drop_duplicates("path").reset_index(drop=True)
    frame["native_path"] = frame.path
    edges = full_edges(frame, direct)
    by_path = {"FAFB": frame.set_index("path")}
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs32.fail(f"type mapper unavailable: {snap.metadata()}")
    names = m166.node_names(
        set(edges.source) | set(edges.target), by_path, snap.mapper,
        CLOCK | PHOTO | set(df.dn_family))
    nodes = full_nodes(edges, names, set(df.dn_family))
    # The viewer otherwise infers a role from in/out degree, which turns a
    # queried source that also receives an intra-source edge into an
    # intermediate.  Pass the declared roles through the edge-list group
    # columns, as 115's FORCE_ROLES path does.
    role_map = dict(zip(nodes.node, nodes.role))
    edges["source_group"] = edges.source.map(role_map).fillna("intermediate")
    edges["target_group"] = edges.target.map(role_map).fillna("intermediate")
    labels = edge_labels(edges)
    out_html = FIGS / f"photo-to-descending_1pct_{tag}_full-paths.html"
    FIGS.mkdir(parents=True, exist_ok=True)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB": set(frame.path)},
         "shared_all": {"FAFB": set(frame.path)},
         "selected_all": set(frame.path), "selected_fig": set(frame.path)},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="Synapses (FAFB mean)",
        unknown_nt_label="No NT call", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=FIGS)
    stem = tag.replace("-", "_")
    edges.to_csv(TABLES / f"full_paths_{stem}_edges.csv", index=False)
    nodes.to_csv(TABLES / f"full_paths_{stem}_nodes.csv", index=False)
    log(f"{tag}: {len(frame):,} paths / {len(edges):,} edges / "
        f"{len(nodes):,} nodes -> {out_html}")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    if not PROD.is_file():
        cs32.fail(f"missing FAFB 1 % production: {PROD}")
    raw = pd.read_csv(PROD, dtype={"path": str})
    nt_map = cs32.live_nt_map()
    rows = []
    for r in raw.itertuples(index=False):
        rows.append({
            "path": r.path, "source": r.path.split("->")[0],
            "target": r.path.split("->")[-1],
            "weights": m166._json_list(r.weights),
            "ratios": m166._json_list(r.ratios),
            "ratios_adj": m166._json_list(r.ratios_adj),
            "nt_types": [m89.normalise_nt(x, nt_map)
                         for x in m166._json_list(r.nt_types)],
            "min_ratio_adj": float(r.min_ratio_adj),
        })
    df = pd.DataFrame(rows)
    info = df.path.apply(m166.path_clock_info)
    df = pd.concat([df, pd.DataFrame(list(info))], axis=1)
    df["dn_family"] = df.target
    df["passes_3pct"] = df.min_ratio_adj > 0.03
    df["passes_5pct"] = df.min_ratio_adj > 0.05
    log(f"FAFB 1 %: {len(df):,} paths; "
        f"{int(df.clock_including.sum()):,} clock-including")
    direct = m166.direct_support(df)
    ci = df[df.clock_including].copy()
    render(
        ci, "clock-including",
        "Clock-including photo-to-descending full paths",
        f"FAFB 1 % full path topology: {len(ci):,} clock-including paths, "
        "every relay node included; no collapsing. Solid = BANC direct "
        "edge support at >=3 synapses; dashed = absent. Clock nodes use the "
        "32-type palette; DN families are red. FAFB-only: MCNS/BANC 1 % "
        "direct productions were stopped.",
        direct)
    # The all-path page (6,519 edges) is intentionally not rendered: too
    # dense to read.  The clock-including page is the path-level evidence.
    log("all-path page skipped (6,519 edges; too dense by request)")
    log("DONE")


if __name__ == "__main__":
    main()
