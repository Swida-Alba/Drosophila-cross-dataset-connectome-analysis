#!/usr/bin/env python
"""99 — relay-inclusive R7/R8→clock networks: native, shared, conserved.

Question
    From the Lt/Lt+1 + per-pair top-1000 clock-relay production, write the
    three network families required by data/clock-paths/R7_R8-to-clock/CRITERIA.md, each
    in a top-3 and an all-accepted version:
      * per-dataset FAFB / MCNS / BANC;
      * FAFB+MCNS shared paths with BANC edge support;
      * fully conserved paths.
    Intra-clock edges are one standalone, hideable vispath group.

Inputs
    data/processed/clock_network/clock_net_r7r8_relay_lt1_v1/
      production/<ds>/route_paths_type.csv, route_connection_type.csv
    (DROCAT 495a6ac5, type-simple, --type-top-k 1000 --allow-clock-relays,
     common max-of-local Lt scope, Lt+1.)

Outputs
    data/clock-paths/R7_R8-to-clock/tables/29_{view}_{version}_{paths,edges,nodes,summary}.csv
    data/clock-paths/R7_R8-to-clock/tables/29_network_coverage.csv
    data/clock-paths/R7_R8-to-clock/tables/29_mapping_drops.csv
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_{view}_{version}_network.html
    records/<date>_type_mapper-r7r8-relay-networks/

Rule
    Per-dataset all-accepted = every accepted mapped path. Shared = exact
    mapped paths present in FAFB and MCNS (complete paths, never an edge
    intersection). Conserved = exact mapped paths in all three. Top-3 =
    top-3 per (source type, target type) pair by realized adjusted ratio,
    then minimum weight, then support; the conserved top-3 is top-3 within
    conserved. No all-conserved padding is added to the top-3 pages.
    Shared BANC support is path-level: a path is supported only when the
    complete shared path is in BANC. Coverage is
    against each volume's native all-accepted mapped network.

    Paths whose mapped form re-enters the grouped R7/R8 source after
    position 0 are excluded (they would put the source group inside the
    path); equal mapped paths are collapsed to their strongest realization.
    Both effects are disclosed in `29_mapping_drops.csv`.
"""
import importlib.util
import json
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

# 97 loads 86 and 89 itself; reuse those instances instead of loading the
# same module names twice in one process.
_spec97 = importlib.util.spec_from_file_location(
    "m97", Path(__file__).with_name("97_relay_views_network.py"))
m97 = importlib.util.module_from_spec(_spec97)
_spec97.loader.exec_module(m97)
m86, m89 = m97.m86, m97.m89

ROOT = cs.PROCESSED_RUNS / "clock_net_r7r8_relay_lt1_v1" / "production"
RECORD_TOPIC = f"{be.PRODUCER}-r7r8-relay-networks"
DROCAT_NOTE = "DROCAT 495a6ac5"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
INTRA = "Intra-clock relay"
VISUAL_INPUT = "Visual input (FAFB/MCNS only)"
VISUAL_SOURCES = {"R1-6", "HBeyelet"}
PHOTO_SOURCES = {"R7", "R8", "R1-6", "HBeyelet"}
# BANC's visual bootstrap groups (R1-6/HBeyelet have no BANC first layer).
# They are grouping labels, not auto-resolved types, so they stay verbatim.
BANC_GROUP_SOURCES = {"L1", "L2", "L3", "L4", "T1", "aMe1", "aMe3",
                      "aMe6a", "aMe10", "MTe40", "cM09"}
CONS_GROUP = m86.CONSERVED_GROUP
DATASET_GROUP = "Non-conserved path"
SUPPORTED_GROUP = "BANC-supported shared path"
ABSENT_GROUP = "Shared path (BANC absent)"
VIEW_HOLDERS = {
    "native_FAFB": ["FAFB"],
    "native_MCNS": ["MCNS"],
    "native_BANC": ["BANC"],
    "shared_FAFB_MCNS_BANC": ["FAFB", "MCNS"],
    "conserved": ["FAFB", "MCNS", "BANC"],
}
GROUP_COLORS = {
    CONS_GROUP: "#374151",
    DATASET_GROUP: "#6B7280",
    SUPPORTED_GROUP: "#374151",
    ABSENT_GROUP: "#6B7280",
    INTRA: "#7C3AED",
    VISUAL_INPUT: "#D97706",
}


def log(*a):
    print(*a, flush=True)


def display_names(nodes, by_path):
    """MCNS-main labels + per-dataset native names for cross-dataset views."""
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    return m89.display_node_names(
        nodes, by_path, snap.mapper, verbatim=BANC_GROUP_SOURCES)


def load_frames():
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    m97.ROOT = ROOT
    frames = {}
    rows = []
    for lab in LABELS:
        table = ROOT / SAFES[lab] / "route_paths_type.csv"
        if not table.is_file():
            cs.fail(f"relay path table missing: {table}")
        raw = pd.read_csv(table, usecols=["path"])
        frames[lab] = m97.load_lab(lab, snap.mapper)
        rows.append({
            "dataset": lab,
            "production_rows": len(raw),
            "mapped_paths_kept": len(frames[lab]),
            "dropped_or_collapsed": len(raw) - len(frames[lab]),
            "note": ("source-revisit after mapping and equal-mapped-path "
                     "collapse; coverage denominators use the kept set"),
        })
    return frames, m97.load_src_nt(), pd.DataFrame(rows)


def precompute(frames):
    path_sets, by_path, edge_sets = {}, {}, {}
    for lab, d in frames.items():
        path_sets[lab] = set(d.path)
        by_path[lab] = d.drop_duplicates("path").set_index("path")
        edges = set()
        for p in d.path:
            toks = p.split("->")
            edges.update(zip(toks, toks[1:]))
        edge_sets[lab] = edges
    return path_sets, by_path, edge_sets


def native_edge_stats(df):
    """Per-edge mean hop metrics and NT votes over a volume's native paths."""
    out = defaultdict(lambda: {"n": 0, "w": 0.0, "r": 0.0, "adj": 0.0,
                               "nt": Counter()})
    for r in df.itertuples():
        toks = r.path.split("->")
        for i in range(len(toks) - 1):
            rec = out[(toks[i], toks[i + 1])]
            rec["n"] += 1
            rec["w"] += float(r.weights[i])
            rec["r"] += float(r.ratios[i])
            rec["adj"] += (float(r.ratios_adj[i])
                           if r.ratios_adj[i] is not None else 0.0)
            if r.nt_types[i]:
                rec["nt"][r.nt_types[i]] += 1
    return out


def build_rank(base, holders, by_path):
    """Rank key per path: mean realized ratio/weight over its holders."""
    rank = {}
    for p in base:
        vals = [(float(by_path[lab].loc[p].min_ratio_adj),
                 float(by_path[lab].loc[p].min_weight))
                for lab in holders if p in by_path[lab].index]
        if not vals:
            cs.fail(f"ranked path has no holder frame: {p}")
        rank[p] = {
            "ratio_adj": sum(v[0] for v in vals) / len(vals),
            "min_weight": sum(v[1] for v in vals) / len(vals),
            "support": len(vals),
        }
    return rank


def select_top3(base, rank):
    chosen, n = set(), Counter()
    for p in sorted(base, key=lambda p: (-rank[p]["ratio_adj"],
                                          -rank[p]["min_weight"],
                                          -rank[p]["support"], p)):
        pair = (p.split("->")[0], p.split("->")[-1])
        if n[pair] >= 3:
            continue
        chosen.add(p)
        n[pair] += 1
    return chosen


def clock_tokens(path):
    return [t for t in path.split("->") if t in m89.CLOCK]


def path_hops(path, holders, by_path):
    return max(int(by_path[lab].loc[path, "intra_clock_edges"] or 0)
               for lab in holders if path in by_path[lab].index)


def network(selected, view, version, by_path, path_sets, edge_sets,
            banc_edge_stats, rank, src_nt):
    holders = (["FAFB", "MCNS", "BANC"]
               if view == "shared_FAFB_MCNS_BANC" else VIEW_HOLDERS[view])
    presence = {p: frozenset(lab for lab in LABELS
                             if p in path_sets[lab]) for p in selected}
    all3 = {p for p in selected if len(presence[p]) == 3}
    edge_lab = defaultdict(lambda: defaultdict(lambda: {
        "n": 0, "w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()}))
    edge_paths = defaultdict(set)
    edge_path_support = defaultdict(lambda: [0, 0])
    for lab in holders:
        d = by_path[lab]
        for p in selected:
            if p not in d.index:
                continue
            r = d.loc[p]
            if isinstance(r, pd.DataFrame):
                r = r.iloc[0]
            toks = p.split("->")
            for i in range(len(toks) - 1):
                e = (toks[i], toks[i + 1])
                edge_paths[e].add(p)
                if view == "shared_FAFB_MCNS_BANC":
                    if p in path_sets["BANC"]:
                        edge_path_support[e][0] += 1
                    else:
                        edge_path_support[e][1] += 1
                if (lab == "BANC" and i == 0 and e[0] in VISUAL_SOURCES
                        and view in ("shared_FAFB_MCNS_BANC", "conserved")):
                    continue
                rec = edge_lab[e][lab]
                rec["n"] += 1
                rec["w"] += float(r.weights[i])
                rec["r"] += float(r.ratios[i])
                rec["adj"] += (float(r.ratios_adj[i])
                               if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    rec["nt"][r.nt_types[i]] += 1

    rows, labels = [], {}
    for e, ps in sorted(edge_paths.items()):
        a, b = e
        vals = edge_lab[e]
        held = [lab for lab in LABELS if lab in vals]
        weights = [vals[lab]["w"] / vals[lab]["n"] for lab in held]
        ratios = [vals[lab]["r"] / vals[lab]["n"] for lab in held]
        adjs = [vals[lab]["adj"] / vals[lab]["n"] for lab in held]
        votes = {lab: (vals[lab]["nt"].most_common(1)[0][0]
                       if vals[lab]["nt"] else None) for lab in held}
        is_visual_first = a in VISUAL_SOURCES
        support = (("BANC" in held) and not is_visual_first
                   if view == "shared_FAFB_MCNS_BANC" else False)
        n_sup, n_unsup = edge_path_support[e]
        if view in ("native_FAFB", "native_MCNS", "native_BANC"):
            # A one-volume page cannot have a cross-volume consensus; its
            # single native call is shown as 1/1 and named in the note.
            consensus = votes[held[0]]
            n_known = 1 if consensus else 0
        else:
            known = Counter(v for v in votes.values() if v)
            top = known.most_common(1)
            consensus = top[0][0] if top and top[0][1] >= 2 else None
            n_known = top[0][1] if consensus else 0
        ps_support = max(len(presence[p]) for p in ps)
        cons = any(p in all3 for p in ps)
        is_intra = a in m89.CLOCK and b in m89.CLOCK
        if view == "shared_FAFB_MCNS_BANC":
            group = (INTRA if is_intra else VISUAL_INPUT if is_visual_first
                     else SUPPORTED_GROUP if support else ABSENT_GROUP)
            style = "solid" if support else "dashed"
        elif is_intra:
            group = INTRA
            style = "solid" if cons else "dashed"
        elif view in ("native_FAFB", "native_MCNS", "native_BANC"):
            group = (INTRA if is_intra else VISUAL_INPUT if is_visual_first
                     else CONS_GROUP if cons else DATASET_GROUP)
            style = "solid" if cons and not is_visual_first else "dashed"
        else:
            group = (INTRA if is_intra else VISUAL_INPUT if is_visual_first
                     else CONS_GROUP)
            style = "solid" if not is_visual_first else "dashed"
        rep = max(ps, key=lambda q: (rank[q]["ratio_adj"],
                                      rank[q]["min_weight"], q))
        seq = clock_tokens(rep)
        targets = sorted({p.split("->")[-1] for p in ps})
        row = {
            "source": a, "target": b,
            "weight": sum(weights) / len(weights),
            "ratio": sum(ratios) / len(ratios),
            "ratio_adj": sum(adjs) / len(adjs),
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": (f"{n_known}/{len(votes)}" if consensus
                             else f"0/{len(votes)}"),
            "nt_votes": "; ".join(f"{lab} {votes.get(lab) or 'no call'}"
                                  for lab in LABELS if lab in votes),
            "class": "conserved" if cons else "shared",
            "conservation": ("conserved" if cons else
                             "shared_2" if ps_support == 2 else
                             "dataset_only"),
            "edge_group": group,
            "line_style": style,
            "intra_clock": bool(is_intra),
            "clock_relay": bool(len(seq) > 1 or any(
                path_hops(p, holders, by_path) > 0 for p in ps)),
            "banc_supported": bool(support),
            "banc_supported_paths_using_edge": int(n_sup),
            "unsupported_paths_using_edge": int(n_unsup),
            "n_clock_targets": len(targets),
            "clock_targets": ",".join(targets),
            "clock_sequence": ",".join(seq),
            "intra_clock_hops": max(path_hops(p, holders, by_path)
                                    for p in ps),
            "path_support_max": ps_support,
            "path_pairs": ";".join(sorted(
                {"+".join(sorted(presence[p])) for p in ps})),
            "datasets": "+".join(held),
            "n_datasets": len(held),
        }
        for lab in LABELS:
            row[f"weight_{lab}"] = (
                vals[lab]["w"] / vals[lab]["n"] if lab in vals else None)
            row[f"ratio_{lab}"] = (
                vals[lab]["r"] / vals[lab]["n"] if lab in vals else None)
            row[f"adj_{lab}"] = (
                vals[lab]["adj"] / vals[lab]["n"] if lab in vals else None)
            row[f"nt_{lab}"] = votes.get(lab, "")
            sm = src_nt.get(lab, {}).get(a) if a in PHOTO_SOURCES else None
            row[f"source_nt_agreement_{lab}"] = (
                sm["nt_agreement"] if sm else None)
            row[f"source_nt_n_{lab}"] = sm["nt_n"] if sm else None
        if view == "shared_FAFB_MCNS_BANC" and support:
            row["weight_BANC"] = vals["BANC"]["w"] / vals["BANC"]["n"]
            row["ratio_BANC"] = vals["BANC"]["r"] / vals["BANC"]["n"]
            row["adj_BANC"] = vals["BANC"]["adj"] / vals["BANC"]["n"]
            row["nt_BANC"] = votes.get("BANC") or ""
        rows.append(row)
        custom = {
            "Conservation": ("Conserved path (3 volumes)" if cons else
                             f"Path support: {ps_support} volume(s)"),
            "Intra-clock edge": "yes" if is_intra else "no",
            "BANC path support": ("no (visual first layer)"
                                  if is_visual_first else
                                  "yes" if support else "no"),
            "BANC-supported paths using edge": n_sup,
            "Unsupported paths using edge": n_unsup,
            "NT votes": row["nt_votes"],
            "Clock sequence": row["clock_sequence"],
            "Intra-clock hops (max)": row["intra_clock_hops"],
            "Clock targets": row["clock_targets"],
        }
        for lab in held:
            custom[f"{lab} wt"] = f"{vals[lab]['w'] / vals[lab]['n']:g}"
            custom[f"{lab} adj"] = f"{vals[lab]['adj'] / vals[lab]['n']:.5g}"
        if view == "shared_FAFB_MCNS_BANC" and support:
            custom["BANC path wt"] = f"{vals['BANC']['w'] / vals['BANC']['n']:g}"
            custom["BANC path adj"] = f"{vals['BANC']['adj'] / vals['BANC']['n']:.5g}"
        if a in PHOTO_SOURCES:
            parts = []
            for lab in LABELS:
                m = src_nt.get(lab, {}).get(a)
                if m:
                    parts.append(f"{lab} {m['nt_type']} "
                                 f"{m['nt_agreement']:.1%} "
                                 f"({m['nt_n']} calls"
                                 + (", ambiguous" if m["nt_ambiguous"] else "")
                                 + ")")
            custom["Source NT agreement"] = "; ".join(parts)
        labels[e] = custom

    edges = pd.DataFrame(rows)
    nodes = set()
    for e in edge_paths:
        nodes.update(e)
    colors = m86.clock_color_map()
    node_rows = []
    for n in sorted(nodes):
        role = ("source" if n in PHOTO_SOURCES
                else "target" if n in m89.CLOCK else "relay")
        color = (m89.SOURCE_COLOR if role == "source"
                 else colors[n] if role == "target" else m86.RELAY_COLOR)
        node_rows.append({"node": n, "role": role, "color": color,
                          "figure": True})
    nodes_df = pd.DataFrame(node_rows)
    if view in ("shared_FAFB_MCNS_BANC", "conserved"):
        node_labels, node_info = display_names(nodes, by_path)
    else:
        node_labels, node_info = {}, {}
    nodes_df["label"] = [node_labels.get(n, n) for n in nodes_df.node]
    nodes_df["dataset_info"] = [
        json.dumps(node_info[n], ensure_ascii=False, sort_keys=True)
        if n in node_info else "" for n in nodes_df.node]

    path_rows = []
    for p in sorted(selected):
        toks = p.split("->")
        held_p = sorted(presence[p])
        intra = path_hops(p, holders, by_path)
        seq = clock_tokens(p)
        row = {
            "path": p, "source": toks[0], "target": toks[-1],
            "support_volumes": len(held_p),
            "datasets": "+".join(held_p),
            "conserved": len(held_p) == 3,
            "intra_clock_edges": intra,
            "clock_sequence": ",".join(seq),
            "first_clock": seq[0] if seq else "",
            "min_ratio_adj": rank[p]["ratio_adj"],
            "min_weight": rank[p]["min_weight"],
        }
        for lab in held_p:
            r = by_path[lab].loc[p]
            if isinstance(r, pd.DataFrame):
                r = r.iloc[0]
            row[f"min_ratio_adj_{lab}"] = float(r.min_ratio_adj)
            row[f"min_weight_{lab}"] = float(r.min_weight)
        path_rows.append(row)
    paths_df = pd.DataFrame(path_rows)

    edge_class = {e: ("conserved" if any(p in all3 for p in ps)
                      else "shared") for e, ps in edge_paths.items()}
    shared_pairs = defaultdict(set)
    for p in selected:
        if len(presence[p]) == 2:
            shared_pairs["+".join(sorted(presence[p]))].add(p)
    sel = {
        "all3": all3,
        "shared_all": dict(shared_pairs),
        "shared_fig": dict(shared_pairs),
        "selected_all": selected,
        "selected_fig": selected,
        "full": {"edge_class": edge_class, "nodes": nodes},
        "figure": {"edge_class": edge_class, "nodes": nodes},
    }
    note = (
        f"{view} / {version}: {len(selected):,} mapped paths, "
        f"{len(edges):,} edges, {len(nodes_df)} nodes; "
        f"{len(all3):,} conserved paths. Top-1000 per source-target pair "
        "(certified, not exhaustive). Lt/Lt+1 includes intra-clock hops; "
        "the `Intra-clock relay` group is standalone and hideable, no path "
        "or edge is cut. "
        + ("Solid = BANC carries the mapped edge; dashed = BANC absent "
           "(path-level support: a path is supported only when the complete "
           "shared path is in BANC; an edge is solid if at least one "
           "selected supported path uses it). "
           if view == "shared_FAFB_MCNS_BANC" else
           "Solid = conserved path; dashed = not conserved. "
           if view in ("native_FAFB", "native_MCNS", "native_BANC") else "")
        + "Edge values are means over path-holding volumes; NT colour needs "
        "two agreeing volumes (a per-dataset page shows that volume's own "
        "call as 1/1). Source R7/R8 NT is a group majority; hover carries "
        "agreement. Coverage is against each volume's native all-accepted "
        "mapped network.")
    return edges, nodes_df, labels, sel, paths_df, note


def missing_target_report(all3, path_sets):
    reached = {p.split("->")[-1] for p in all3}
    shared = path_sets["FAFB"] & path_sets["MCNS"]
    report = {}
    for target in sorted(set(cs.CLOCK_TYPES) - reached):
        entry = {lab: sum(1 for p in path_sets[lab]
                          if p.endswith(f"->{target}")) for lab in LABELS}
        entry["FAFB_MCNS_shared"] = sum(
            1 for p in shared if p.endswith(f"->{target}"))
        report[target] = entry
    return report


def coverage_rows(view, version, selected, edges, path_sets, edge_sets):
    M = set(selected)
    E = set(zip(edges.source.astype(str), edges.target.astype(str)))
    rows = []
    for lab in LABELS:
        P, Ed = path_sets[lab], edge_sets[lab]
        used_p, used_e = len(M & P), len(E & Ed)
        banc_e = len(E & edge_sets["BANC"])
        banc_p = len(M & path_sets["BANC"])
        rows.append({
            "view": view, "version": version, "dataset": lab,
            "network_paths": len(M), "network_edges": len(E),
            "native_paths": len(P), "native_edges": len(Ed),
            "paths_used": used_p,
            "path_coverage": used_p / len(P) if P else 0.0,
            "edges_used": used_e,
            "edge_coverage": used_e / len(Ed) if Ed else 0.0,
            "banc_supported_edges": banc_e,
            "banc_supported_edge_share": banc_e / len(E) if E else 0.0,
            "banc_supported_paths": banc_p,
            "banc_supported_path_share": banc_p / len(M) if M else 0.0,
        })
    return rows


def main():
    m86.apply_nt_palette()
    log(f"[99] relay networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    frames, src_nt, drops = load_frames()
    for lab, d in frames.items():
        log(f"[99] {lab}: {len(d):,} mapped paths")
    path_sets, by_path, edge_sets = precompute(frames)
    banc_edge_stats = native_edge_stats(frames["BANC"])
    all3 = set.intersection(*path_sets.values())
    shared_p = path_sets["FAFB"] & path_sets["MCNS"]
    if not all3:
        cs.fail("no mapped path is conserved across all three volumes")
    if not shared_p:
        cs.fail("no mapped path is shared by FAFB and MCNS")
    log(f"[99] conserved {len(all3):,}; shared FAFB+MCNS {len(shared_p):,}")
    cs.write_path_table("29_mapping_drops.csv", drops)

    bases = {
        "native_FAFB": path_sets["FAFB"],
        "native_MCNS": path_sets["MCNS"],
        "native_BANC": path_sets["BANC"],
        "shared_FAFB_MCNS_BANC": shared_p,
        "conserved": all3,
    }
    cov, made = [], []
    for view, base in bases.items():
        rank = build_rank(base, VIEW_HOLDERS[view], by_path)
        for version in ("top3", "all"):
            if version == "all":
                selected = set(base)
            else:
                selected = select_top3(base, rank)
            if not selected:
                cs.fail(f"{view}/{version} selected no paths")
            missing = selected - path_sets[VIEW_HOLDERS[view][0]]
            if missing:
                cs.fail(f"{view}/{version}: selected path outside holder: "
                        f"{sorted(missing)[:3]}")
            edges, nodes, labels, sel, paths_df, note = network(
                selected, view, version, by_path, path_sets, edge_sets,
                banc_edge_stats, rank, src_nt)
            edges = m86.add_adj_alpha(edges)
            note = note + " " + m86.ADJ_ALPHA_NOTE
            base_name = f"clock_r7r8_to_clock_{view}_{version}"
            fig = cs.PATH_FIGURES / f"{base_name}_network.html"
            m86.render_network(
                edges, nodes, labels, sel, fig, "dataset",
                base_filename=base_name, note_override=note,
                metric_label="Synapses (mean over path-holding volumes)",
                unknown_nt_label="No NT consensus",
                network_layout="cose-bilkent", layout_randomize=True,
                group_colors=GROUP_COLORS)
            cs.write_path_table(f"29_{view}_{version}_paths.csv", paths_df)
            cs.write_path_table(f"29_{view}_{version}_edges.csv", edges)
            cs.write_path_table(f"29_{view}_{version}_nodes.csv", nodes)
            cs.write_path_table(f"29_{view}_{version}_summary.csv",
                                pd.DataFrame([
                                    ("view", view), ("version", version),
                                    ("paths", len(selected)),
                                    ("conserved_paths", len(sel["all3"])),
                                    ("shared2_paths", sum(
                                        len(v) for v in
                                        sel["shared_all"].values())),
                                    ("intra_clock_paths", int(
                                        (paths_df.intra_clock_edges > 0).sum())),
                                    ("edges", len(edges)),
                                    ("intra_clock_edges",
                                     int(edges.intra_clock.sum())),
                                    ("nodes", len(nodes)),
                                    ("clock_types",
                                     len(set(edges.target) & m89.CLOCK)),
                                    ("missing_clock_types", ",".join(sorted(
                                        m89.CLOCK
                                        - set(edges.target)))),
                                    ("banc_path_supported_edges",
                                     int(edges.banc_supported.sum())
                                     if view == "shared_FAFB_MCNS_BANC"
                                     else len(edges)
                                     if view == "conserved" else 0),
                                    ("banc_supported_paths",
                                     len(set(selected)
                                         & path_sets["BANC"])
                                     if view in (
                                         "shared_FAFB_MCNS_BANC",
                                         "conserved") else 0),
                                    ("drocat_head",
                                     be.provenance()["drocat_sha"]),
                                ], columns=["metric", "value"]))
            cov.extend(coverage_rows(
                view, version, selected, edges, path_sets, edge_sets))
            made.append({"view": view, "version": version,
                         "paths": len(selected),
                         "conserved": len(sel["all3"]),
                         "edges": len(edges), "nodes": len(nodes),
                         "intra_edges": int(edges.intra_clock.sum()),
                         "clock_types": len(set(edges.target) & m89.CLOCK),
                         "banc_supported_edges":
                             int(edges.banc_supported.sum())})
            log(f"[99] {view}/{version}: {len(selected)} paths / "
                f"{len(edges)} edges / {len(nodes)} nodes / "
                f"{made[-1]['clock_types']} clock types")
    cov_df = pd.DataFrame(cov)
    cs.write_path_table("29_network_coverage.csv", cov_df)
    missing = missing_target_report(all3, path_sets)

    by = {(r["view"], r["version"]): r for r in made}
    shared_all = by[("shared_FAFB_MCNS_BANC", "all")]
    shared_top = by[("shared_FAFB_MCNS_BANC", "top3")]
    cons_all = by[("conserved", "all")]
    cov_shared = cov_df[(cov_df.view == "shared_FAFB_MCNS_BANC")
                        & (cov_df.version == "all")].set_index("dataset")
    rec = cs.write_record(
        RECORD_TOPIC,
        {
            "script": "analysis/99_relay_network_families.py",
            "operation": "relay-inclusive native/shared/conserved networks",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(ROOT.relative_to(be.PROJECT)),
            "criteria": "data/clock-paths/R7_R8-to-clock/CRITERIA.md",
            "selection": {
                "ranking": ("mean realized min_ratio_adj, then mean "
                            "min_weight, then support, over path-holding "
                            "volumes"),
                "top3_per": "(source type, target type) pair",
                "top3_plus_all_conserved": False,
                "shared_banc_support": "path-level complete shared path",
                "budget": "top-1000 per source-target pair (certified)",
            },
            "mapping_drops": drops.to_dict(orient="records"),
            "counts": {
                "conserved": len(all3),
                "shared_fafb_mcns": len(shared_p),
                "networks": made,
                "missing_conserved_targets": missing,
            },
            "shared_all_coverage": {
                lab: {
                    "paths": int(r.paths_used),
                    "path_coverage": float(r.path_coverage),
                    "edges": int(r.edges_used),
                    "edge_coverage": float(r.edge_coverage),
                    "banc_supported_edge_share":
                        float(r.banc_supported_edge_share),
                } for lab, r in cov_shared.iterrows()},
            "outputs": "data/clock-paths/R7_R8-to-clock/tables/29_*",
        },
        record_md_lines=[
            f"# 99 — relay-inclusive native/shared/conserved networks  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Under `CRITERIA.md`, what do the per-dataset,",
            "FAFB+MCNS shared-path and fully conserved networks look like",
            "with clock relays allowed and intra-clock edges hideable?",
            "",
            "**Inputs.** `clock_net_r7r8_relay_lt1_v1/production/`:",
            f"{DROCAT_NOTE}, type-simple, `--type-top-k 1000`,",
            "`--allow-clock-relays`, common max-of-local Lt, bound Lt+1.",
            "",
            f"**Result.** Conserved **{len(all3)}**, shared FAFB+MCNS "
            f"**{len(shared_p):,}**. Ten pages: per-dataset (3 volumes), "
            "shared with BANC path support, conserved; each top-3 and "
            "all-accepted. The top-3 page keeps top-3 per (source type, "
            "target type) pair (mean realized adjusted ratio, then weight, "
            "then support); no all-conserved padding. Shared BANC support "
            "is path-level on the complete shared path; the conserved top-3 "
            "ranks within the conserved set. Intra-clock edges are the standalone "
            "`Intra-clock relay` group; hiding it is the first-clock view.",
            "",
            f"**Shared all-accepted coverage.** "
            f"FAFB {cov_shared.loc['FAFB', 'paths_used']:,}/"
            f"{cov_shared.loc['FAFB', 'native_paths']:,} paths "
            f"({cov_shared.loc['FAFB', 'path_coverage']:.1%}), "
            f"MCNS {cov_shared.loc['MCNS', 'paths_used']:,}/"
            f"{cov_shared.loc['MCNS', 'native_paths']:,} "
            f"({cov_shared.loc['MCNS', 'path_coverage']:.1%}), "
            f"BANC {cov_shared.loc['BANC', 'paths_used']:,}/"
            f"{cov_shared.loc['BANC', 'native_paths']:,} "
            f"({cov_shared.loc['BANC', 'path_coverage']:.1%}); "
            f"BANC supports {int(cov_shared.loc['BANC', 'banc_supported_paths']):,}/"
            f"{shared_all['paths']:,} shared paths "
            f"({cov_shared.loc['BANC', 'banc_supported_path_share']:.1%}) "
            "at path level; "
            f"{shared_all['banc_supported_edges']:,}/"
            f"{shared_all['edges']:,} shared-topology edges lie on at least "
            f"one supported path ({shared_all['banc_supported_edges'] / shared_all['edges']:.1%}), "
            f"while {int(cov_shared.loc['BANC', 'banc_supported_edges']):,}/"
            f"{shared_all['edges']:,} edges are present somewhere in BANC "
            f"({cov_shared.loc['BANC', 'banc_supported_edge_share']:.1%}, "
            "edge-level diagnostic only).",
            "",
            f"**Conserved network.** {cons_all['paths']} paths, "
            f"{cons_all['edges']} edges, {cons_all['nodes']} nodes, "
            f"{cons_all['clock_types']}/{len(m89.CLOCK)} clock types, "
            f"{cons_all['intra_edges']} clock→clock edges; shared top-3 "
            f"{shared_top['paths']} paths / {shared_top['edges']} edges.",
            "",
            *([] if not missing else [
                "**Missing conserved target(s).** " + "; ".join(
                    f"{t} has no all-three path (FAFB {m['FAFB']:,}, "
                    f"MCNS {m['MCNS']:,}, BANC {m['BANC']:,}; "
                    f"FAFB+MCNS shared {m['FAFB_MCNS_shared']:,})"
                    for t, m in missing.items())
                + ". The per-dataset and shared networks do reach it."]),
            "",
            "**Mapping disclosure.** Paths whose mapped form re-enters the",
            "grouped R7/R8 source after position 0 are excluded, and equal",
            "mapped paths collapse to the strongest realization:",
            *[f"{r.dataset} {r.production_rows:,} -> "
              f"{r.mapped_paths_kept:,} "
              f"({r.dropped_or_collapsed:,} dropped/collapsed)"
              for r in drops.itertuples()],
            "Coverage denominators use the kept native path sets.",
            "",
            "**Outputs.** `29_{view}_{version}_{paths,edges,nodes,summary}.csv`,",
            "`29_network_coverage.csv`, `29_mapping_drops.csv`, and",
            "`clock_r7r8_to_clock_{view}_{version}_network.html`.",
        ])
    log(f"[99] record: {rec}")
    log("[99] DONE")


if __name__ == "__main__":
    main()
