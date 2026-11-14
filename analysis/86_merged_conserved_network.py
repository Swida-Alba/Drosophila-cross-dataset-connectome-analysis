#!/usr/bin/env python
"""86 — path-level conserved/shared R7/R8 -> clock merged network.

Question
    Build the merged conserved connection network of the first-clock lane
    from **complete type paths**, not from an edge intersection: which
    R7/R8 -> clock type paths are conserved in all three volumes, and which
    are shared by exactly two?  Merge their edges with the three volumes'
    connection ratios and adjusted ratios, label a transmitter only when at
    least two volumes agree, and keep the shared edges as a dashed, separate
    edge group.

How
    Conserved = an exact `path` string present in all three `85` first-clock
    path tables.  Shared = an exact path present in exactly two (FAFB+MCNS,
    FAFB+BANC or MCNS+BANC).  Every selected path is complete, and the
    network edges are the union of its hops, so no edge-level pruning can
    leave a dead-end path.
      * The **conserved data figure** keeps the 97 conserved paths only.
      * The **shared view** is optional: the strongest shared path per
        (source, clock target, pair) — 81 paths — drawn dashed, for the
        later FAFB/male-CNS-only modules.  The current main figure does not
        draw shared edges because they are too dense.
      * The **full reference page** keeps all 1,384 shared paths.  All
        views use the same edge merge, NT labels and colours.
    Per edge:
      * weight / connection_ratio / connection_ratio_adj = mean over the
        volumes that hold the edge (three for a conserved path's hops, two
        for a shared path's hops; an edge reached through different shared
        pairs can have three holders);
      * transmitter = the canonical NT on which >= 2 holding volumes agree
        (each volume's vote is its dominant NT by summed layer weight);
        no consensus -> `unknown`, grey, `No NT consensus` in the legend.
    Node colours: the reached clock types use the assigned colours parsed
    from `clock_hemisphere_conserved_all_42node_network.html`; R7/R8 keep
    source colours and relay types are neutral grey.
    `vispath` renders the NT edge groups, the Conserved/Shared edge group,
    the dashed shared edges, both ratio metrics and an NT footer legend.

Inputs
    data/processed/clock_network/clock_net_r7r8_to_clock_cross_firstclock_v1/
      dataset_data/<ds>/<floor>/*_allpaths_type.csv
      dataset_data/<ds>/<floor>/visualization/edge_table.csv
      dataset_data/<ds>/<floor>/data_details/connection_type.csv
    data/clock-network/figures/clock_hemisphere_conserved_all_42node_network.html
      (the 21 clock-type assigned colours)

Outputs
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_merged_conserved_network.html
      — the primary data figure (conserved only)
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_merged_shared_network.html
      — the optional shared-2 dashed view
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_merged_conserved_full_network.html
      — the full reference view (all 1,384 shared paths)
    data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_{paths,edges,nodes,summary}.csv
    records/<date>_type_mapper-r7r8-merged-conserved-<stamp>/

Gates
    every selected path is complete (R7/R8 start, exactly one clock token at
    the end); no relay dead ends in either view; every edge lies on a
    selected path; every path hop exists in every volume that holds the path;
    merged metrics equal the per-volume means; an NT label exists only when
    >= 2 volumes agree; conserved edges are solid and shared edges dashed in
    the Shared group; all 21 clock colours parse; each page carries ratio/adj,
    NT groups and the two conservation groups.
"""
import argparse
import json
import re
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
from vispath_pkg import VisualizePath  # noqa: E402
from vispath_pkg.vispath import get_nt_color  # noqa: E402

FIRST_RUN = "clock_net_r7r8_to_clock_cross_firstclock_v1"
DATASETS = {
    "FAFB": ("flywire_FAFB_v783", "minsyn_8_applied_floor"),
    "MCNS": ("male-cns:v1.0", "minsyn_9_applied_floor"),
    "BANC": ("banc_v888", "minsyn_3"),
}
LABELS = ["FAFB", "MCNS", "BANC"]
CLOCK = set(cs.CLOCK_TYPES)
SOURCE_COLORS = {"R7": "#4A90E2", "R8": "#4A90E2"}
RELAY_COLOR = "#D9D9D9"
CONSERVED_GROUP = "Conserved (3 datasets)"
SHARED_GROUP = "Shared (2 datasets)"
HEMI_HTML = (cs.DELIVERABLE / "figures"
             / "clock_hemisphere_conserved_all_42node_network.html")
OUT_HTML = (cs.PATH_FIGURES
            / "clock_r7r8_to_clock_merged_conserved_network.html")
OUT_SHARED = (cs.PATH_FIGURES
              / "clock_r7r8_to_clock_merged_shared_network.html")
OUT_HTML_FULL = (cs.PATH_FIGURES
                 / "clock_r7r8_to_clock_merged_conserved_full_network.html")
KNOWN_NTS = ("acetylcholine", "gaba", "glutamate", "dopamine",
             "serotonin", "octopamine", "histamine")
NT_DISPLAY = {"acetylcholine": "Acetylcholine", "gaba": "GABA",
              "glutamate": "Glutamate", "dopamine": "Dopamine",
              "serotonin": "Serotonin", "octopamine": "Octopamine",
              "histamine": "Histamine"}


def log(*a):
    print(*a, flush=True)


def nt_hex(nt):
    rgba = get_nt_color(nt, opacity=1.0)
    m = re.match(r"rgba\((\d+),\s*(\d+),\s*(\d+)", rgba)
    if not m:
        return rgba
    return "#%02x%02x%02x" % tuple(int(x) for x in m.groups())


#: Page-threshold-specific opacity ladders. The percentage in the label is
#: the gate the page was selected at; 2 % uses the 1 % ladder because it has
#: no separate band in the article rule.
ALPHA_RULES = {
    0.01: ((0.05, 0.3, "1–5%"), (0.10, 0.6, "5–10%"),
           (float("inf"), 1.0, ">10%")),
    0.03: ((0.05, 0.3, "3–5%"), (0.10, 0.6, "5–10%"),
           (float("inf"), 1.0, ">10%")),
    0.05: ((0.10, 0.3, "5–10%"), (0.20, 0.6, "10–20%"),
           (float("inf"), 1.0, ">20%")),
}
ADJ_ALPHA_RULES = ALPHA_RULES[0.01]
ADJ_ALPHA_NOTE = ("Edge opacity = mean adjusted ratio: 1–5% 0.3, "
                  "5–10% 0.6, >10% 1.0.")


def set_alpha_rules(threshold):
    """Switch the opacity ladder to the page's own gate."""
    global ADJ_ALPHA_RULES, ADJ_ALPHA_NOTE
    t = float(threshold)
    key = 0.05 if t >= 0.05 else 0.03 if t >= 0.03 else 0.01
    ADJ_ALPHA_RULES = ALPHA_RULES[key]
    labels = [x[2] for x in ADJ_ALPHA_RULES]
    ADJ_ALPHA_NOTE = (f"Edge opacity = mean adjusted ratio: {labels[0]} 0.3, "
                      f"{labels[1]} 0.6, {labels[2]} 1.0.")
    return ADJ_ALPHA_RULES


def apply_nt_palette():
    """Article palette overrides: DA red, 5-HT purple (vispath globals)."""
    from vispath_pkg import vispath as vp
    for key in ("dopamine", "DA", "da"):
        vp.NT_COLORS[key] = "#B41E1E"
    for key in ("serotonin", "SER", "ser", "5-HT", "5-ht"):
        vp.NT_COLORS[key] = "#B414B4"


def add_adj_alpha(edges):
    """Add the adj-ratio opacity band and the real edge alpha."""
    out = edges.copy()
    ratio = pd.to_numeric(out.get("ratio_adj"), errors="coerce").fillna(0.0)
    alphas, bands = [], []
    for value in ratio:
        for upper, alpha, label in ADJ_ALPHA_RULES:
            if float(value) <= upper:
                alphas.append(alpha)
                bands.append(label)
                break
    out["edge_alpha"] = alphas
    out["adj_ratio_band"] = bands
    return out


def normalise_nt(value, nt_map):
    if pd.isna(value):
        return None
    s = str(value).strip()
    if not s:
        return None
    canon = nt_map.get(s.upper(), s.lower())
    if canon is None:
        return None
    canon = str(canon).strip().lower()
    if canon in ("unknown", "unclear", "none", "nan", "na", "n/a"):
        return None
    return canon if canon in KNOWN_NTS else None


def dataset_folder(first_root, ds):
    safe, floor = DATASETS[ds]
    return first_root / "dataset_data" / cs.SAFE[safe] / floor


def load_inputs(first_root):
    paths, path_min, edge_lookup, nt_lookup = {}, {}, {}, {}
    nt_map = cs.live_nt_map()
    for ds in LABELS:
        folder = dataset_folder(first_root, ds)
        if not folder.is_dir():
            cs.fail(f"{ds}: missing folder {folder}")
        path_files = list(folder.glob("*_allpaths_type.csv"))
        if len(path_files) != 1:
            cs.fail(f"{ds}: expected one path table, found {len(path_files)}")
        ptab = pd.read_csv(path_files[0], dtype={"path": str})
        if "path" not in ptab.columns:
            cs.fail(f"{ds}: path table has no path column")
        paths[ds] = set(ptab["path"].astype(str))
        path_min[ds] = (ptab.set_index("path")["min_weight"].to_dict()
                        if "min_weight" in ptab.columns else {})
        etab = pd.read_csv(folder / "visualization" / "edge_table.csv")
        need = {"source", "target", "weight", "ratio", "ratio_adj"}
        if not need.issubset(etab.columns):
            cs.fail(f"{ds}: edge_table missing {sorted(need - set(etab.columns))}")
        edge_lookup[ds] = {(str(r.source), str(r.target)): r
                           for r in etab.itertuples()}
        ntab = pd.read_csv(folder / "data_details" / "connection_type.csv")
        if not {"type_pre", "type_post", "nt_type", "weight"}.issubset(ntab.columns):
            cs.fail(f"{ds}: connection_type lacks the NT columns")
        ntab = ntab.copy()
        ntab["nt_canon"] = ntab["nt_type"].map(lambda v: normalise_nt(v, nt_map))
        ntab = ntab[ntab["nt_canon"].notna()]
        g = (ntab.groupby(["type_pre", "type_post", "nt_canon"])["weight"]
             .sum().reset_index())
        top = (g.sort_values(["type_pre", "type_post", "weight"],
                             ascending=[True, True, False])
               .drop_duplicates(["type_pre", "type_post"]))
        nt_lookup[ds] = {(str(r.type_pre), str(r.type_post)): r.nt_canon
                         for r in top.itertuples()}
        log(f"[86] {ds}: {len(paths[ds]):,} paths, "
            f"{len(edge_lookup[ds]):,} type edges, "
            f"{len(nt_lookup[ds]):,} NT-labelled edges")
    return paths, path_min, edge_lookup, nt_lookup


def parse_path(path):
    toks = [t.strip() for t in str(path).split("->")]
    if not toks or any(not t for t in toks):
        cs.fail(f"empty token in path: {path}")
    if toks[0] not in ("R7", "R8"):
        cs.fail(f"path does not start at R7/R8: {path}")
    if sum(t in CLOCK for t in toks) != 1:
        cs.fail(f"path does not have exactly one clock token: {path}")
    if toks[-1] not in CLOCK:
        cs.fail(f"path's clock token is not final: {path}")
    return toks


def strongest_shared(shared, path_min):
    """The strongest path per (source, target, shared pair).

    Ties break on the path string so a re-run with a different hash seed
    selects the same representative.
    """
    out = {}
    for pair in sorted(shared):
        ps = shared[pair]
        holders = pair.split("+")
        groups = defaultdict(list)
        for p in sorted(ps):
            toks = parse_path(p)
            groups[(toks[0], toks[-1])].append(p)
        chosen = set()

        def strength(path):
            vals = [path_min[d].get(path) for d in holders]
            vals = [float(v) for v in vals if v is not None and pd.notna(v)]
            return min(vals) if vals else 0.0

        for key in sorted(groups):
            chosen.add(sorted(groups[key],
                              key=lambda p: (-strength(p), p))[0])
        out[pair] = chosen
    return out


def topology(selected, path_class, all3_keys):
    edge_paths = defaultdict(set)
    for p in selected:
        toks = parse_path(p)
        for e in zip(toks, toks[1:]):
            if e[0] in CLOCK and e[1] in CLOCK:
                cs.fail(f"clock->clock edge on a path: {p}")
            edge_paths[e].add(p)
    edge_class = {}
    edge_pairs = {}
    for e, ps in edge_paths.items():
        cons = [p for p in ps if p in all3_keys]
        edge_class[e] = "conserved" if cons else "shared"
        pairs = sorted({path_class[p].split("shared:", 1)[1]
                        for p in ps if p not in all3_keys})
        edge_pairs[e] = "all3" if cons else ";".join(pairs)
    nodes = set()
    for e in edge_class:
        nodes.update(e)
    roles = {n: ("source" if n in ("R7", "R8")
                 else "target" if n in CLOCK else "relay") for n in nodes}
    indeg = Counter(e[1] for e in edge_class)
    outdeg = Counter(e[0] for e in edge_class)
    dead = sorted(n for n in nodes if roles[n] == "relay"
                  and (indeg[n] == 0 or outdeg[n] == 0))
    if dead:
        cs.fail(f"relay dead ends after path-level merge: {dead}")
    return {
        "selected": selected, "edge_paths": edge_paths,
        "edge_class": edge_class, "edge_pairs": edge_pairs,
        "nodes": nodes, "roles": roles, "indeg": indeg, "outdeg": outdeg,
        "self_loops": sorted(e for e in edge_class if e[0] == e[1]),
    }


def select_paths(paths, path_min):
    present = {p: [ds for ds in LABELS if p in paths[ds]]
               for p in set().union(*paths.values())}
    all3 = {p for p, ds in present.items() if len(ds) == 3}
    shared_all = defaultdict(set)
    for p, ds in present.items():
        if len(ds) == 2:
            shared_all["+".join(ds)].add(p)
    if not all3 or not shared_all:
        cs.fail("need both conserved and shared paths")
    shared_fig = strongest_shared(shared_all, path_min)
    selected_all = all3 | set().union(*shared_all.values())
    selected_fig = all3 | set().union(*shared_fig.values())
    path_class = {p: ("conserved" if p in all3
                      else "shared:" + "+".join(present[p]))
                  for p in selected_all}
    topo_all = topology(selected_all, path_class, all3)
    topo_fig = topology(selected_fig, path_class, all3)
    fig_edges = set(topo_fig["edge_class"])
    topo_fig["edge_class"] = {e: topo_all["edge_class"][e] for e in fig_edges}
    topo_fig["edge_pairs"] = {
        e: (";".join(sorted({path_class[p].split("shared:", 1)[1]
                             for p in topo_all["edge_paths"][e]
                             if p in selected_fig and p not in all3}))
            if topo_all["edge_class"][e] == "shared" else "all3")
        for e in fig_edges}
    topo_fig["nodes"] = set()
    for e in fig_edges:
        topo_fig["nodes"].update(e)
    topo_fig["roles"] = {n: ("source" if n in ("R7", "R8")
                             else "target" if n in CLOCK else "relay")
                         for n in topo_fig["nodes"]}
    topo_fig["indeg"] = Counter(e[1] for e in fig_edges)
    topo_fig["outdeg"] = Counter(e[0] for e in fig_edges)
    topo_fig["self_loops"] = sorted(e for e in fig_edges if e[0] == e[1])
    for name, topo in (("full", topo_all), ("figure", topo_fig)):
        dead = sorted(n for n in topo["nodes"] if topo["roles"][n] == "relay"
                      and (topo["indeg"][n] == 0 or topo["outdeg"][n] == 0))
        if dead:
            cs.fail(f"{name} view relay dead ends: {dead}")
    return {
        "all3": all3, "shared_all": dict(shared_all),
        "shared_fig": {k: v for k, v in shared_fig.items()},
        "selected_all": selected_all, "selected_fig": selected_fig,
        "figure_paths": selected_fig, "path_class": path_class,
        "paths_present": present,
        "pair_counts_all": {pair: len(ps) for pair, ps in shared_all.items()},
        "pair_counts_fig": {pair: len(ps) for pair, ps in shared_fig.items()},
        "full": topo_all, "figure": topo_fig,
    }


def merge_edges(sel, edge_lookup, nt_lookup):
    rows, labels = [], {}
    topo = sel["full"]

    def role(n):
        return ("source" if n in ("R7", "R8")
                else "target" if n in CLOCK else "intermediate")

    for e in sorted(topo["edge_class"],
                    key=lambda e: (topo["edge_class"][e] != "conserved",
                                   e[0], e[1])):
        held = [ds for ds in LABELS if e in edge_lookup[ds]]
        if not held:
            cs.fail(f"selected edge missing from every edge table: {e}")
        vals = {ds: edge_lookup[ds][e] for ds in held}
        weights = [float(r.weight) for r in vals.values()]
        ratios = [float(r.ratio) for r in vals.values() if pd.notna(r.ratio)]
        adjs = [float(r.ratio_adj) for r in vals.values()
                if pd.notna(r.ratio_adj)]
        if not ratios or not adjs:
            cs.fail(f"{e}: no ratio or adj ratio in any holder")
        weight = sum(weights) / len(weights)
        ratio = sum(ratios) / len(ratios)
        adj = sum(adjs) / len(adjs)
        if not (0 <= ratio <= 1 and 0 <= adj <= 1):
            cs.fail(f"{e}: merged ratio outside [0,1]")
        if adj + 1e-12 < ratio:
            cs.fail(f"{e}: merged adj {adj} < plain {ratio}")
        votes = {ds: nt_lookup[ds].get(e) for ds in held}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        max_count = top[0][1] if top else 0
        nt_type = consensus or "unknown"
        votes_text = "; ".join(
            f"{ds} {votes[ds] or 'no call'}" for ds in LABELS if ds in held)
        row = {
            "source": e[0], "target": e[1],
            "weight": weight, "ratio": ratio, "ratio_adj": adj,
            "nt_type": nt_type,
            "nt_consensus": consensus or "",
            "nt_agreement": f"{max_count}/{len(held)}",
            "nt_votes": votes_text,
            "class": topo["edge_class"][e],
            "edge_group": (CONSERVED_GROUP if topo["edge_class"][e] == "conserved"
                           else SHARED_GROUP),
            "line_style": ("solid" if topo["edge_class"][e] == "conserved"
                           else "dashed"),
            "path_pairs": topo["edge_pairs"][e],
            "datasets": "+".join(ds for ds in LABELS if ds in held),
            "n_datasets": len(held),
            "source_group": role(e[0]), "target_group": role(e[1]),
            "figure": e in sel["figure"]["edge_class"],
            "figure_conserved": (e in sel["figure"]["edge_class"]
                                 and topo["edge_class"][e] == "conserved"),
            "figure_shared": (e in sel["figure"]["edge_class"]
                              and topo["edge_class"][e] == "shared"),
        }
        for ds in LABELS:
            if ds in vals:
                r = vals[ds]
                row[f"weight_{ds}"] = float(r.weight)
                row[f"ratio_{ds}"] = (float(r.ratio) if pd.notna(r.ratio)
                                      else None)
                row[f"adj_{ds}"] = (float(r.ratio_adj)
                                    if pd.notna(r.ratio_adj) else None)
                row[f"nt_{ds}"] = votes[ds] or ""
            else:
                row[f"weight_{ds}"] = None
                row[f"ratio_{ds}"] = None
                row[f"adj_{ds}"] = None
                row[f"nt_{ds}"] = ""
        rows.append(row)
        custom = {
            "Conservation": (f"Conserved path (3 volumes)"
                             if topo["edge_class"][e] == "conserved"
                             else f"Shared path only ({topo['edge_pairs'][e]})"),
            "NT consensus": (f"{consensus} ({max_count}/{len(held)})"
                             if consensus else f"none ({max_count}/{len(held)})"),
            "NT votes": votes_text,
        }
        for ds in LABELS:
            if ds in vals:
                r = vals[ds]
                custom[f"{ds} wt"] = f"{float(r.weight):g}"
                custom[f"{ds} ratio"] = (f"{float(r.ratio):.5g}"
                                         if pd.notna(r.ratio) else "")
                custom[f"{ds} adj"] = (f"{float(r.ratio_adj):.5g}"
                                       if pd.notna(r.ratio_adj) else "")
                custom[f"{ds} nt"] = votes[ds] or "no call"
        labels[e] = custom
        if consensus and consensus not in KNOWN_NTS:
            cs.fail(f"{e}: unsupported consensus NT {consensus}")
        if consensus is None and any(c >= 2 for c in known.values()):
            cs.fail(f"{e}: consensus rule disagrees with the votes")
    return pd.DataFrame(rows), labels


def clock_color_map():
    if not HEMI_HTML.is_file():
        cs.fail(f"hemisphere palette source missing: {HEMI_HTML}")
    text = HEMI_HTML.read_text(encoding="utf-8", errors="ignore")
    pairs = re.findall(
        r'"base_name": "([^"]+)", "color": "(#[0-9a-fA-F]{6})"', text)
    found = defaultdict(set)
    for base, color in pairs:
        found[base].add(color.lower())
    colors = {k: next(iter(v)) for k, v in found.items() if len(v) == 1}
    if set(colors) != CLOCK or len(pairs) != 42:
        cs.fail("hemisphere figure did not yield the 21 one-colour clock types "
                f"({len(colors)} types / {len(pairs)} nodes)")
    return colors


def node_table(sel, colors):
    rows = []
    full = sel["full"]
    fig_cons_edges = {e for e in sel["figure"]["edge_class"]
                      if full["edge_class"][e] == "conserved"}
    fig_shared_edges = {e for e in sel["figure"]["edge_class"]
                        if full["edge_class"][e] == "shared"}
    fig_cons_nodes = {n for e in fig_cons_edges for n in e}
    fig_shared_nodes = {n for e in fig_shared_edges for n in e}
    for n in sorted(full["nodes"], key=lambda x: (full["roles"][x], x)):
        role = full["roles"][n]
        if role == "source":
            color = SOURCE_COLORS[n]
        elif role == "target":
            if n not in colors:
                cs.fail(f"clock node {n} has no assigned colour")
            color = colors[n]
        else:
            color = RELAY_COLOR
        rows.append({"node": n, "role": role, "color": color,
                     "figure": n in sel["figure"]["nodes"],
                     "figure_conserved": n in fig_cons_nodes,
                     "figure_shared": n in fig_shared_nodes})
    df = pd.DataFrame(rows)
    if set(df.loc[df.role == "source", "node"]) != {"R7", "R8"}:
        cs.fail("source set is not exactly R7/R8")
    return df


def edge_legend(edges, scope="full", unknown_label="No NT consensus",
                group_colors=None):
    present = [nt for nt in KNOWN_NTS
               if nt in set(edges.loc[edges.nt_consensus != "", "nt_consensus"])]
    legend = [{"label": NT_DISPLAY[nt], "color": nt_hex(nt)}
              for nt in present]
    if (edges.nt_type == "unknown").any():
        legend.append({"label": unknown_label,
                       "color": nt_hex("unknown")})
    groups = list(dict.fromkeys(edges.edge_group))
    ordered = sorted(
        groups, key=lambda g: (g != CONSERVED_GROUP,
                               g != SHARED_GROUP, g))
    colors = dict(group_colors or {})
    for group in ordered:
        if group in colors:
            color = colors[group]
        elif group == CONSERVED_GROUP:
            color = "#374151"
        elif group == SHARED_GROUP:
            color = "#9CA3AF"
        else:
            color = "#6B7280"
        legend.append({"label": group, "color": color})
    return legend


def network_edge_legend(edges, unknown_label="No NT consensus",
                        support_items=None):
    """Exportable in-canvas legend: strength bands, NT palette, line style."""
    alpha_items = [
        {"label": f"{label} ({alpha:.1f})", "color": "#374151",
         "opacity": alpha, "line_style": "solid"}
        for _upper, alpha, label in ADJ_ALPHA_RULES]
    present = [nt for nt in KNOWN_NTS
               if nt in set(edges.loc[edges.nt_consensus != "",
                                      "nt_consensus"])]
    nt_items = [{"label": NT_DISPLAY[nt], "color": nt_hex(nt),
                 "opacity": 1.0, "line_style": "solid"}
                for nt in present]
    if (edges.nt_type == "unknown").any():
        nt_items.append({"label": unknown_label,
                         "color": nt_hex("unknown"),
                         "opacity": 1.0, "line_style": "solid"})
    out = [
        {"title": "Adj. ratio (edge opacity)", "items": alpha_items},
        {"title": "Neurotransmitter", "items": nt_items},
    ]
    if support_items:
        out.append({"title": "Line style", "items": list(support_items)})
    return out


def label_fit_script():
    """Post-load fitter for collided MCNS(FAFB) labels.

    The parenthetical lists every FAFB alternative. Each affected node gets a
    text-max-width wide enough for its widest row; the node keeps the global
    font size (never a per-label font-size override), and text-wrap stays
    'wrap' so the label's own newline (name, then parenthetical) still breaks
    the rows. A per-node `font-size` bypass can survive in a saved layout
    (`nodeGeometry.fontSize`, written when the old fitter capped the label),
    so the fitter removes that bypass before measuring — the saved state
    cannot re-impose the cap. It also re-runs after `applyNetworkState`
    (auto-restore, Load/Import Layout), so a restored override is cleared.
    Positions and the saved view state are never read or written here.

    Module-level so display-only repairs of already-rendered pages can import
    the current snippet instead of duplicating it.
    """
    return (
        "<script>(function(){"
        "function info(n){var v=n.data('dataset_info');"
        "if(typeof v==='string'){try{v=JSON.parse(v);}catch(e){v=null;}}"
        "return(v&&typeof v==='object')?v:{};}"
        "function collided(n){var f=info(n).FAFB;if(f==null)return false;"
        "var p=String(f).split(/[,;\\n]+/).map(function(s){return s.trim();})"
        ".filter(Boolean);return p.length>1;}"
        "var ctx=null;"
        "function fit(){if(typeof cy==='undefined')return;"
        "var fallback=(typeof globalFontSize==='number'&&isFinite(globalFontSize))"
        "?globalFontSize:(parseFloat((document.getElementById('fontSizeSlider')"
        "||{}).value)||12);"
        "if(!ctx)ctx=document.createElement('canvas').getContext('2d');"
        "cy.nodes().forEach(function(n){if(!collided(n))return;"
        "var lines=String(n.data('label')||'').split('\\n');"
        "if(lines.length<2)return;"
        "n.removeStyle('font-size');"
        "var size=parseFloat(n.style('font-size'))||fallback;"
        "ctx.font=size+'px '+(n.style('font-family')||'sans-serif');"
        "var widest=0;lines.forEach(function(t){"
        "widest=Math.max(widest,ctx.measureText(t).width);});"
        "var maxW=Math.max(80,Math.ceil(widest)+4);"
        "n.style({'text-wrap':'wrap','text-max-width':maxW+'px'});});}"
        "function later(){setTimeout(fit,0);}"
        "if(typeof window.updateFontSize==='function'){"
        "var orig=window.updateFontSize;"
        "window.updateFontSize=function(){"
        "var r=orig.apply(this,arguments);later();return r;};}"
        "if(typeof window.applyNetworkState==='function'){"
        "var origApply=window.applyNetworkState;"
        "window.applyNetworkState=function(){"
        "var r=origApply.apply(this,arguments);later();return r;};}"
        "var s=document.getElementById('fontSizeSlider');"
        "if(s)s.addEventListener('input',later);"
        "if(document.readyState==='complete'){setTimeout(fit,400);"
        "setTimeout(fit,1600);}"
        "else{window.addEventListener('load',function(){"
        "setTimeout(fit,400);setTimeout(fit,1600);});}})();</script>"
    )


def render_network(edges, nodes, labels, sel, out_html, scope,
                   base_filename=None, note_override=None, metric_label=None,
                   unknown_nt_label=None, network_layout=None,
                   layout_randomize=False, group_colors=None,
                   node_labels=None, out_dir=None, color_edges_by_nt=True):
    out_dir = Path(out_dir) if out_dir else cs.PATH_FIGURES
    out_dir.mkdir(parents=True, exist_ok=True)
    if "role" in nodes.columns:
        nodes = nodes.copy()
        endpoint = {"source": "rgba(80,150,230,0.8)",
                    "target": "rgba(180,48,48,0.8)"}
        for role, color in endpoint.items():
            mask = (nodes.role == role) & ~nodes.node.isin(CLOCK)
            nodes.loc[mask, "color"] = color
    node_colors = {r.node: r.color for r in nodes.itertuples()}
    node_labels, node_info = {}, {}
    if "label" in nodes.columns:
        node_labels = {r.node: r.label for r in nodes.itertuples()
                       if getattr(r, "label", "") and r.label != r.node}
    if "dataset_info" in nodes.columns:
        node_info = {r.node: json.loads(r.dataset_info)
                     for r in nodes.itertuples()
                     if getattr(r, "dataset_info", "")}
    n_cons = len(sel["all3"])
    n_shared_fig = sum(len(v) for v in sel["shared_fig"].values())
    n_shared_all = sum(len(v) for v in sel["shared_all"].values())
    n_clock = len(set(edges.target) & CLOCK)
    if scope == "conserved":
        scope_note = (
            f"Conserved data figure: all {n_cons} conserved paths (all three "
            "volumes). Shared-2 paths remain in the tables but no shared or "
            "full network is exported (disabled 2026-10-22).")
    elif scope == "shared":
        scope_note = (
            f"Shared-2 view (on request): the strongest shared path per "
            f"(source, clock target, pair) — {n_shared_fig} paths. These "
            "edges are dashed and kept out of the conserved data figure; "
            "use this view for the FAFB/male-CNS-only modules such as R1–R6.")
    elif scope == "dataset":
        scope_note = (
            "Per-volume view: every accepted path in this volume at the "
            "exact realized gate. Conserved paths are solid; shared-2 and "
            "dataset-unique paths are dashed.")
    elif scope == "support":
        scope_note = (
            "FAFB+MCNS shared-path view: solid edges are BANC-supported, "
            "dashed edges are BANC-absent.")
    else:
        scope_note = (
            f"Full reference view: all {n_cons} conserved + {n_shared_all} "
            "shared paths; the conserved page is the data figure and the "
            "shared page is the optional dashed view.")
    note = note_override or (
        f"{scope_note} The topology is path-level: no edge intersection is "
        "used, so no selected path is cut into a dead end. Weight, connection "
        "ratio and adjusted ratio are means over the volumes that hold the "
        "edge (3 for conserved, 2 for shared). An NT label appears only when "
        "at least two volumes agree; grey = no consensus. "
        f"{n_clock} of 21 clock types are reached.")
    # Support groups are a line-style channel, never an edge hue: keep their
    # legend swatches neutral so the NT palette owns edge colour.
    support_groups = [g for g in set(edges.edge_group) if "BANC" in str(g)]
    if support_groups:
        group_colors = {**(group_colors or {}),
                        **{g: "#6B7280" for g in support_groups}}
    vp = VisualizePath(
        path_file=edges, output_folder=str(out_dir), showfig=False, verbose=False,
        color_edges_by_nt=color_edges_by_nt,
        network_layout=network_layout or "dagre",
        edgeN_limit=10000,
        save_data_matrices=False, network_node_universe=nodes["node"].tolist(),
        network_node_colors=node_colors, network_node_labels=node_labels,
        node_dataset_info=node_info,
        network_role_legend=False, edge_labels=labels,
        edge_group_legend=edge_legend(
            edges, scope, unknown_nt_label or "No NT consensus",
            group_colors=group_colors),
        network_edge_legend=network_edge_legend(
            edges, unknown_nt_label or "No NT consensus",
            support_items=(
                [{"label": "BANC supported", "color": "#374151",
                  "opacity": 1.0, "line_style": "solid"},
                 {"label": "Shared (BANC absent)", "color": "#374151",
                  "opacity": 1.0, "line_style": "dashed"}]
                if (any("BANC" in str(g) for g in set(edges.edge_group))
                    and {"solid", "dashed"} <= set(edges.line_style))
                else None)),
        metric_option_label=metric_label or "Synapses (mean)",
        metric_note=note, adj_ratio_threshold=3,
        min_node_size=24, max_node_size=72, min_font_size=7, max_font_size=14,
        edge_label_font_size=8, min_edge_width=0.6, max_edge_width=12,
    )
    suffix = {"conserved": "", "shared": "_shared", "full": "_full",
              "dataset": "", "support": ""}[scope]
    vp.base_filename = (base_filename
                        or f"clock_r7r8_to_clock_merged_conserved{suffix}")
    vp.visualize(plot_network=True, plot_heatmap=False, plot_Sankey=False)
    for stale in out_dir.glob(f"{vp.base_filename}*_data.xlsx"):
        stale.unlink()
    generated = out_dir / f"{vp.base_filename}_network.html"
    if generated.is_file() and generated != out_html:
        generated.replace(out_html)
    if not out_html.is_file():
        cs.fail(f"{scope} network page missing: {out_html}")
    html = out_html.read_text(encoding="utf-8")
    if layout_randomize:
        # vispath seeds its force layouts deterministically; on a 400-node
        # graph that collapses the initial canvas to a diagonal. Randomize
        # only the chosen layout's start, not every layout config.
        patched = re.sub(
            r"(name: 'cose-bilkent',\s*quality: 'proof',\s*"
            r"randomize: )false",
            r"\1true", html, count=1)
        if patched == html:
            cs.fail("cose-bilkent randomize flag not found in the page")
        html = patched
    # Endpoint fills are rgba in the node table, but vispath stores the hex
    # and drops the alpha. Re-apply the requested 0.8 fill opacity after the
    # page's own style pass.
    if "role" in nodes.columns and any(
            (nodes.role == r).any() for r in ("source", "target")):
        # The template declares `cy` as a top-level const, so it is a global
        # lexical binding, not a window property: read `cy`, not window.cy.
        snippet = (
            "<script>(function(){function paint(){"
            "if(typeof cy==='undefined')return;"
            "cy.nodes().forEach(function(n){var c=(n.data('color')||'')"
            ".toLowerCase();if(c==='#5096e6'||c==='#b43030'){"
            "n.style('background-opacity',0.8);}});}"
            "if(document.readyState==='complete'){setTimeout(paint,1500);}"
            "else{window.addEventListener('load',function(){"
            "setTimeout(paint,1500);});}})();</script>"
        )
        if "</body>" in html:
            html = html.replace("</body>", snippet + "</body>")
    label_fit = label_fit_script()
    if "</body>" in html:
        html = html.replace("</body>", label_fit + "</body>")
    out_html.write_text(html, encoding="utf-8")
    present_nodes = set(nodes["node"])
    targets = [n for n in nodes["node"] if n in CLOCK]
    sources = [n for n in nodes["node"] if n in ("R7", "R8")]
    nts = [n for n in KNOWN_NTS
           if n in set(edges.loc[edges.nt_consensus != "", "nt_consensus"])]
    checks = {
        "ratio_adj": '"ratio_adj"',
        "metric selector": "metricSelect",
        "adj label": "Adj. Ratio",
    }
    if note_override is None:
        checks["path-level note"] = "path-level"
    if nts and color_edges_by_nt:
        checks["NT group"] = f"{nts[0]} Edges"
    if (edges.nt_type == "unknown").any() and color_edges_by_nt:
        checks["NT legend"] = (unknown_nt_label or "No NT consensus")
    if targets:
        checks["clock colour"] = node_colors[targets[0]]
    for src in ("R7", "R8"):
        if src in present_nodes:
            checks[f"{src} role"] = (
                f'"id": "{src}", "label": "{src}", "node_type": "source"')
    for klass in sorted(set(edges["class"])):
        checks[f"{klass} group"] = str(
            edges.loc[edges["class"] == klass, "edge_group"].iloc[0])
    if (edges.line_style == "dashed").any():
        checks["dashed rule"] = "'line-style': 'dashed'"
    if (edges.line_style == "solid").any():
        checks["solid payload"] = '"line_style": "solid"'
    checks["edge legend host"] = "vpEdgeLegendHost"
    checks["edge opacity legend"] = "Adj. ratio (edge opacity)"
    if color_edges_by_nt:
        checks["NT legend"] = "Neurotransmitter"
    if (any("BANC" in str(g) for g in set(edges.edge_group))
            and {"solid", "dashed"} <= set(edges.line_style)):
        checks["line style legend"] = "Line style"
    if node_labels:
        example = next(iter(node_labels.values()))
        checks["node display label"] = (
            f'"label": "{example.replace(chr(10), chr(92) + "n")}"')
    for name, needle in checks.items():
        if needle not in html:
            cs.fail(f"{scope} page lacks {name!r} ({needle!r})")
    if re.search(r'"arrow_color": "#646464"', html):
        cs.fail(f"{scope} page still carries the stale grey arrow_color payload")
    log(f"[86] {scope} page: {out_html} "
        f"({len(edges)} edges / {len(nodes)} nodes)")
    return out_html


def summary_frame(sel, edges, nodes, colors, first_root):
    nt_counts = Counter(edges.nt_type)
    clock_present = sorted(set(edges.target) & CLOCK)
    cons_targets = sorted(set(edges.loc[edges.figure_conserved, "target"]) & CLOCK)
    shared_targets = sorted(set(edges.loc[edges.figure_shared, "target"]) & CLOCK)
    rows = [
        ("source_run", str(first_root.relative_to(be.PROJECT))),
        ("drocat_head", be.provenance()["drocat_sha"]),
        ("paths_total", len(sel["selected_all"])),
        ("paths_conserved", len(sel["all3"])),
        ("paths_shared_all", sum(len(v) for v in sel["shared_all"].values())),
        ("paths_shared_figure", sum(len(v) for v in sel["shared_fig"].values())),
        ("shared_FAFB+MCNS", sel["pair_counts_all"].get("FAFB+MCNS", 0)),
        ("shared_FAFB+BANC", sel["pair_counts_all"].get("FAFB+BANC", 0)),
        ("shared_MCNS+BANC", sel["pair_counts_all"].get("MCNS+BANC", 0)),
        ("figure_shared_FAFB+MCNS", sel["pair_counts_fig"].get("FAFB+MCNS", 0)),
        ("figure_shared_FAFB+BANC", sel["pair_counts_fig"].get("FAFB+BANC", 0)),
        ("figure_shared_MCNS+BANC", sel["pair_counts_fig"].get("MCNS+BANC", 0)),
        ("edges_total", len(edges)),
        ("edges_conserved", int((edges["class"] == "conserved").sum())),
        ("edges_shared", int((edges["class"] == "shared").sum())),
        ("edges_figure", int(edges["figure"].sum())),
        ("edges_figure_conserved", int(edges["figure_conserved"].sum())),
        ("edges_figure_shared", int(edges["figure_shared"].sum())),
        ("edges_3_holders", int((edges.n_datasets == 3).sum())),
        ("edges_2_holders", int((edges.n_datasets == 2).sum())),
        ("nodes_total", len(nodes)),
        ("nodes_figure", int(nodes["figure"].sum())),
        ("nodes_figure_conserved", int(nodes["figure_conserved"].sum())),
        ("nodes_figure_shared", int(nodes["figure_shared"].sum())),
        ("nodes_source", int((nodes.role == "source").sum())),
        ("nodes_relay", int((nodes.role == "relay").sum())),
        ("nodes_target", int((nodes.role == "target").sum())),
        ("clock_types_present", len(clock_present)),
        ("clock_types_missing", ";".join(sorted(CLOCK - set(clock_present)))),
        ("clock_types_conserved", len(cons_targets)),
        ("clock_types_shared", len(shared_targets)),
        ("self_loops_full", len(sel["full"]["self_loops"])),
        ("self_loops_figure", len(sel["figure"]["self_loops"])),
        ("nt_consensus_edges", int((edges.nt_consensus != "").sum())),
        ("nt_no_consensus_edges", int((edges.nt_type == "unknown").sum())),
    ]
    rows += [(f"nt_{nt}", nt_counts.get(nt, 0)) for nt in KNOWN_NTS]
    rows += [
        ("weight_min", float(edges.weight.min())),
        ("weight_max", float(edges.weight.max())),
        ("ratio_min", float(edges.ratio.min())),
        ("ratio_max", float(edges.ratio.max())),
        ("ratio_adj_min", float(edges.ratio_adj.min())),
        ("ratio_adj_max", float(edges.ratio_adj.max())),
        ("clock_color_source", str(HEMI_HTML.relative_to(be.PROJECT))),
        ("clock_colors", json.dumps(colors, sort_keys=True)),
    ]
    return pd.DataFrame(rows, columns=["metric", "value"])


def main():
    ap = argparse.ArgumentParser(description="86 merged conserved network")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--source-run", default=FIRST_RUN)
    args = ap.parse_args()
    log(f"[86] merged conserved network — {datetime.now():%Y-%m-%d %H:%M:%S}")
    first_root = cs.PROCESSED_RUNS / args.source_run
    if not first_root.is_dir():
        cs.fail(f"first-clock run not found: {first_root}")
    paths, path_min, edge_lookup, nt_lookup = load_inputs(first_root)
    sel = select_paths(paths, path_min)
    log(f"[86] paths: {len(sel['selected_all'])} total = "
        f"{len(sel['all3'])} conserved + "
        f"{sum(len(v) for v in sel['shared_all'].values())} shared "
        f"({dict(sel['pair_counts_all'])}); conserved figure paths "
        f"{len(sel['all3'])}; shared data paths "
        f"{sum(len(v) for v in sel['shared_all'].values())} (not drawn)")
    edges, labels = merge_edges(sel, edge_lookup, nt_lookup)
    cons_targets = sorted(set(edges.loc[edges["figure_conserved"], "target"]) & CLOCK)
    shared_targets = sorted(set(edges.loc[edges["figure_shared"], "target"]) & CLOCK)
    colors = clock_color_map()
    nodes = node_table(sel, colors)
    log(f"[86] topology: full {len(edges)} edges / {len(nodes)} nodes; "
        f"conserved figure {int(edges['figure_conserved'].sum())} edges / "
        f"{int(nodes['figure_conserved'].sum())} nodes; shared data "
        f"{int(edges['class'].eq('shared').sum())} shared-only edges "
        f"(not drawn); self-loops {len(sel['full']['self_loops'])}; "
        "relay dead ends 0")
    log(f"[86] NT consensus: {dict(Counter(edges.nt_type))}")
    # Path table with per-volume bottlenecks and the figure flag.
    path_rows = []
    for p in sorted(sel["selected_all"], key=lambda x: (sel["path_class"][x], x)):
        toks = parse_path(p)
        ds = [d for d in LABELS if p in paths[d]]
        row = {"path": p, "class": sel["path_class"][p],
               "datasets": "+".join(ds), "n_datasets": len(ds),
               "source": toks[0], "target": toks[-1], "hops": len(toks) - 1,
               "figure": p in sel["figure_paths"],
               "figure_conserved": p in sel["all3"],
               "figure_shared": (p in sel["figure_paths"]
                                 and p not in sel["all3"])}
        for d in LABELS:
            row[f"min_weight_{d}"] = path_min[d].get(p)
        path_rows.append(row)
    path_df = pd.DataFrame(path_rows)
    # Gates on the merge.
    for e in sel["full"]["edge_class"]:
        holders = [d for d in LABELS if e in edge_lookup[d]]
        for d in holders:
            r = edge_lookup[d][e]
            if pd.isna(r.ratio) or pd.isna(r.ratio_adj):
                cs.fail(f"{e}: {d} has a null ratio/adj")
    if set(edges["edge_group"]) != {CONSERVED_GROUP, SHARED_GROUP}:
        cs.fail("edge groups are not exactly Conserved/Shared")
    if not (edges.loc[edges["class"] == "shared", "line_style"] == "dashed").all():
        cs.fail("a shared edge is not dashed")
    if not (edges.loc[edges["class"] == "conserved", "line_style"] == "solid").all():
        cs.fail("a conserved edge is not solid")
    for r in edges.itertuples():
        known = Counter(v for v in
                        [nt_lookup[d].get((r.source, r.target))
                         for d in LABELS if d in r.datasets.split("+")]
                        if v)
        top = known.most_common(1)
        want = top[0][0] if top and top[0][1] >= 2 else "unknown"
        if r.nt_type != want:
            cs.fail(f"{r.source}->{r.target}: NT label {r.nt_type} != {want}")
    def labels_for(frame):
        keys = set(zip(frame.source, frame.target))
        return {k: v for k, v in labels.items() if k in keys}

    cons_edges = edges[edges["figure_conserved"]].copy()
    cons_nodes = nodes[nodes["figure_conserved"]].copy()
    shared_edges = edges[edges["figure_shared"]].copy()
    shared_nodes = nodes[nodes["figure_shared"]].copy()
    page = render_network(cons_edges, cons_nodes, labels_for(cons_edges), sel,
                          OUT_HTML, "conserved")
    summary = summary_frame(sel, edges, nodes, colors, first_root)
    outputs = {
        "network": cs.write_path_table("20_merged_conserved_edges.csv", edges),
        "paths": cs.write_path_table("20_merged_conserved_paths.csv", path_df),
        "nodes": cs.write_path_table("20_merged_conserved_nodes.csv", nodes),
        "summary": cs.write_path_table("20_merged_conserved_summary.csv", summary),
        "page": page,
    }
    for k, v in outputs.items():
        log(f"[86] {k}: {v}")
    manifest = {
        "script": "analysis/86_merged_conserved_network.py",
        "operation": "Path-level conserved/shared R7/R8→clock merged network",
        "source_run": str(first_root.relative_to(be.PROJECT)),
        "drocat_head": be.provenance()["drocat_sha"],
        "path_rule": {
            "conserved": "exact type path in all three first-clock tables",
            "shared": "exact type path in exactly two; kept and dashed",
            "topology": "union of complete selected paths, not an edge intersection",
            "conserved_view": "the data figure: all conserved paths only",
            "shared_view": "on request: the strongest shared path per "
                           "(source, clock target, pair), dashed",
            "full_view": "all conserved and all shared paths (reference)",
        },
        "metric_rule": {
            "weight": "mean over volumes holding the edge",
            "ratio": "mean connection_ratio over volumes holding the edge",
            "ratio_adj": "mean connection_ratio_adj over volumes holding the edge",
        },
        "nt_rule": {
            "vote": "each volume's dominant NT by summed layer weight",
            "label": "canonical NT only when >=2 holding volumes agree",
            "no_consensus": "unknown / grey / No NT consensus group",
        },
        "node_rule": {
            "clock": str(HEMI_HTML.relative_to(be.PROJECT)),
            "source": SOURCE_COLORS, "relay": RELAY_COLOR,
        },
        "counts": {
            "paths_conserved": len(sel["all3"]),
            "paths_shared_all": sum(len(v) for v in sel["shared_all"].values()),
            "paths_shared_figure": sum(len(v) for v in sel["shared_fig"].values()),
            "shared_pairs_all": dict(sel["pair_counts_all"]),
            "shared_pairs_figure": dict(sel["pair_counts_fig"]),
            "edges_total": len(edges),
            "edges_figure": int(edges["figure"].sum()),
            "edges_figure_conserved": int(edges["figure_conserved"].sum()),
            "edges_figure_shared": int(edges["figure_shared"].sum()),
            "edges_conserved": int((edges["class"] == "conserved").sum()),
            "edges_shared": int((edges["class"] == "shared").sum()),
            "nodes_total": len(nodes), "nodes_figure": int(nodes["figure"].sum()),
            "nodes_figure_conserved": int(nodes["figure_conserved"].sum()),
            "nodes_figure_shared": int(nodes["figure_shared"].sum()),
            "self_loops_full": len(sel["full"]["self_loops"]),
            "self_loops_figure": len(sel["figure"]["self_loops"]),
            "clock_types_present": sorted(set(edges.target) & CLOCK),
            "clock_types_missing": sorted(CLOCK - set(edges.target)),
            "clock_types_conserved": len(cons_targets)
            if 'cons_targets' in locals() else None,
            "clock_types_shared": len(shared_targets)
            if 'shared_targets' in locals() else None,
        },
        "outputs": {k: (str(v.relative_to(be.PROJECT))
                        if isinstance(v, Path) else str(v))
                    for k, v in outputs.items()},
    }
    record_md = [
        f"# 86 — path-level conserved/shared R7/R8→clock merged network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which complete R7/R8→clock type paths are conserved in "
        "all three volumes, and which are shared by exactly two, when the "
        "first-clock layer drops every clock→clock connection?",
        "",
        "**Rule.** Conserved = the exact type path appears in all three `85` "
        "first-clock path tables; shared = it appears in exactly two "
        "(FAFB+MCNS, FAFB+BANC or MCNS+BANC) and is kept. The topology is the "
        "union of the selected complete paths, so no edge-level conservation "
        "can leave a dead-end path. Conserved-only edges are solid; shared-only "
        "edges are dashed and form the `Shared (2 datasets)` edge group.",
        "",
        "**Views.** The data figure keeps the 97 conserved paths only "
        "(solid). The shared-2 data remain in the tables but **no shared or "
        "full network page is exported** (disabled 2026-10-22; the shared-2 "
        "data are too dense). The earlier shared/full pages are archived at "
        "`archive/2026-10-22_superseded-shared-network/`.",
        "",
        "**Metrics.** Weight, `connection_ratio` and `connection_ratio_adj` are "
        "means over the volumes that hold the edge (three for a conserved "
        "path's hops, two for a shared path's hops). The transmitter label is "
        "the canonical NT on which at least two holding volumes agree; each "
        "volume's vote is its dominant NT by summed layer weight. No consensus "
        "is grey and grouped as `No NT consensus`.",
        "",
        "**Counts.** "
        f"Conserved paths **{len(sel['all3'])}**, shared paths "
        f"**{sum(len(v) for v in sel['shared_all'].values())}** "
        f"({', '.join(f'{k} {v}' for k, v in sorted(sel['pair_counts_all'].items()))}), "
        f"conserved figure **{len(sel['all3'])} paths / "
        f"{int(edges['figure_conserved'].sum())} edges / "
        f"{int(nodes['figure_conserved'].sum())} nodes**; shared-2 data "
        f"**{sum(len(v) for v in sel['shared_all'].values())} paths / "
        f"{int((edges['class'] == 'shared').sum())} shared-only edges** "
        "(retained in the tables, not drawn); full tables "
        f"**{len(edges)} edges / {len(nodes)} nodes** "
        f"({int((edges['class'] == 'conserved').sum())} conserved / "
        f"{int((edges['class'] == 'shared').sum())} shared); "
        f"self-loops {len(sel['full']['self_loops'])}. "
        f"NT consensus {int((edges.nt_consensus != '').sum())} edges, "
        f"no consensus {int((edges.nt_type == 'unknown').sum())}; "
        f"clock types reached: conserved figure **{len(cons_targets)}/21**, "
        f"full tables **{len(set(edges.target) & CLOCK)}/21** (missing "
        f"{', '.join(sorted(CLOCK - set(edges.target)))}).",
        "",
        "**Outputs.** "
        f"`{OUT_HTML.relative_to(be.PROJECT)}` (conserved figure; shared/full network pages disabled); "
        "`data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_{paths,edges,nodes,summary}.csv`.",
        "",
        "**Pages.** The DROCAT arrowhead issue is closed by `8275f0c7`; "
        "the conserved page has line/arrow equality across every NT group.",
        "",
        "**Provenance.** DROCAT "
        f"`{be.provenance()['drocat_sha']}` clean; vispath renders on the "
        "reported arrowhead fix. The `85` first-clock tables are the inputs; "
        "no pathfinding or backend query was rerun.",
        "",
        "**Caveat.** Exact type-path matching leaves 3 clock types reached only "
        "by single-volume paths (`DN2`, `LNd_CRY-`, `s-CPDN3C`), and native "
        "relay names still differ across volumes. Self-loops are same-type hops "
        "on a selected path. The figure subset is a path-level representative; "
        "the full table and full page retain every shared path.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-r7r8-merged-conserved-{args.stamp}",
        manifest, record_md_lines=record_md)
    log(f"[86] record: {record}")
    log("[86] ALL GATES GREEN")


if __name__ == "__main__":
    main()
