#!/usr/bin/env python
"""100 — R1-6/HBeyelet → clock visual lane (five-page display).

Workflow
    Source groups are handled independently:
      R1-6   : FAFB `R1-6`, MCNS `R1-R6`; BANC starts at layer-2
      HBeyelet: FAFB/MCNS `HBeyelet`; BANC starts at layer-2
    BANC has no first-layer label, so its page is the native downstream
    network from the annotated layer-2 types. Conserved is downstream-
    conserved: the suffix from the layer-2 node is identical in all three
    volumes; the first-layer prefix is optional and never BANC-supported.
    Top-3 pages are top-3 per (source group, target) pair only. The
    conserved page uses ALL accepted top-1000 paths. The shared page uses
    path-level BANC support (complete downstream suffix), and only
    downstream edges can be solid.

Inputs
    data/processed/clock_network/clock_net_r1r6_hbeyelet_to_clock_v1/
      production/{flywire_FAFB_v783,male-cns_v1_0,banc_v888}/route_paths_type.csv
      discover/banc_v888/scope_table.csv
      external/scope_{max_flywire...,max_male-cns...,banc_v888}.csv

Outputs
    data/clock-paths/R1_R6_HBeyelet-to-clock/
      tables/30_*  figures/clock_r1r6_hbeyelet_to_clock_*_network.html
    records/<date>_type_mapper-r1r6-hbeyelet-visual-network/
"""
import importlib.util
import json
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

_spec89 = importlib.util.spec_from_file_location(
    "m89", Path(__file__).with_name("89_type_pruned_paths.py"))
m89 = importlib.util.module_from_spec(_spec89)
_spec89.loader.exec_module(m89)
_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)

BASE = cs.PROCESSED_RUNS / "clock_net_r1r6_hbeyelet_to_clock_v1"
PROD = BASE / "production"
LANE = cs.CLOCK_PATHS / "R1_R6_HBeyelet-to-clock"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
CLOCK = set(cs.CLOCK_TYPES)
SOURCES = {"R1-6", "HBeyelet"}
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
BANC_SOURCE = {
    "L1": "L1", "L2": "L2", "L3": "L3", "L4": "L4", "T1": "T1",
    "aMe1": "aMe1", "aMe3": "aMe3", "aMe6a": "aMe6a", "aMe10": "aMe10",
    "MTe40": "MTe40", "MeVP43": "MTe40", "cM09": "cM09",
}
PARENT = {
    "L1": "R1-6", "L2": "R1-6", "L3": "R1-6", "L4": "R1-6", "T1": "R1-6",
    "aMe1": "HBeyelet", "aMe3": "HBeyelet", "aMe6a": "HBeyelet",
    "aMe10": "HBeyelet", "MTe40": "HBeyelet", "cM09": "HBeyelet",
}
EXCLUDED_LAYER2 = {
    "Lai": "no BANC type", "aMe6b": "no BANC type",
    "aMe6c": "no BANC type", "aMe_unclear": "no BANC type",
    "optic": "aggregate label", "optic_lobes": "aggregate label",
}
INTRA = "Intra-clock relay"
INPUT_GROUP = "Visual input (FAFB/MCNS only)"
BANC_SUPPORTED = "BANC-supported shared path"
BANC_ABSENT = "Shared path (BANC absent)"
CONS_GROUP = m86.CONSERVED_GROUP
SHARED_GROUP = m86.SHARED_GROUP
DATASET_GROUP = "Non-conserved path"
GROUP_COLORS = {
    CONS_GROUP: "#374151",
    SHARED_GROUP: "#6B7280",
    DATASET_GROUP: "#6B7280",
    BANC_SUPPORTED: "#111827",
    BANC_ABSENT: "#9CA3AF",
    INPUT_GROUP: "#D97706",
    INTRA: "#7C3AED",
}
NATIVE_SETS = {
    "FAFB": lambda f: set(f["FAFB"].path),
    "MCNS": lambda f: set(f["MCNS"].path),
    "BANC": lambda f: set(f["BANC"].path),
}


def log(*a):
    print(*a, flush=True)


def norm_source(t):
    return "R1-6" if str(t) == "R1-R6" else str(t)


def load_lab(lab, mapper, cache):
    path = PROD / SAFES[lab] / "route_paths_type.csv"
    if not path.is_file():
        cs.fail(f"production path table missing: {path}")
    d = pd.read_csv(path, dtype={"path": str})
    rows = []
    for r in d.itertuples():
        toks = [str(t).strip() for t in r.path.split("->")]
        out = [norm_source(toks[0])]
        for i, t in enumerate(toks[1:-1], 1):
            if lab != "BANC" and i == 1 and t in BANC_SOURCE:
                mapped, status = BANC_SOURCE[t], "banc_source"
            else:
                mapped, status = m89.map_type(lab, t, mapper, cache)
                if mapped in ("R7", "R8"):
                    mapped, status = f"{lab}:{t}", "r7r8_collision"
            out.append(mapped)
        if toks[-1] not in CLOCK:
            cs.fail(f"{lab}: path does not end at a clock label: {r.path}")
        out.append(toks[-1])
        if any(x in SOURCES for x in out[1:]):
            continue
        rows.append({
            "path": "->".join(out), "native_path": r.path,
            "source": out[0], "target": out[-1],
            "weights": json.loads(r.weights) if isinstance(r.weights, str)
                       else list(r.weights),
            "ratios": json.loads(r.ratios) if isinstance(r.ratios, str)
                      else list(r.ratios),
            "ratios_adj": json.loads(r.ratios_adj)
                          if isinstance(r.ratios_adj, str)
                          else list(r.ratios_adj),
            "nt_types": json.loads(r.nt_types)
                        if isinstance(r.nt_types, str) else list(r.nt_types),
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "intra_clock_edges": int(
                getattr(r, "intra_clock_edges", 0) or 0),
            "status": status,
        })
    out = pd.DataFrame(rows)
    return (out.sort_values(
        ["path", "min_ratio_adj", "min_weight", "native_path"],
        ascending=[True, False, False, True])
        .drop_duplicates("path").reset_index(drop=True))


def first_edge_map(frames):
    out = {}
    for lab in ("FAFB", "MCNS"):
        for r in frames[lab].itertuples():
            toks = r.native_path.split("->")
            if len(toks) < 2:
                continue
            b = BANC_SOURCE.get(toks[1])
            if not b:
                continue
            parent = norm_source(toks[0])
            rec = {"parent": parent, "layer2": toks[1], "banc_source": b,
                   "dataset": lab, "weight": float(r.weights[0]),
                   "ratio": float(r.ratios[0]),
                   "ratio_adj": float(r.ratios_adj[0]),
                   "nt": r.nt_types[0], "path": r.path}
            key = (parent, b)
            prev = out.get(key)
            if prev is None or (rec["ratio_adj"], rec["weight"]) > (
                    prev["ratio_adj"], prev["weight"]):
                out[key] = rec
    return out


def combine_banc(frame, edges):
    rows = []
    for r in frame.itertuples():
        b = r.path.split("->")[0]
        parent = PARENT.get(b)
        fe = edges.get((parent, b)) if parent else None
        if fe is None:
            continue
        toks = r.path.split("->")
        rows.append({
            "path": "->".join([parent] + toks), "native_path": r.native_path,
            "source": parent, "target": toks[-1],
            "weights": [fe["weight"]] + list(r.weights),
            "ratios": [fe["ratio"]] + list(r.ratios),
            "ratios_adj": [fe["ratio_adj"]] + list(r.ratios_adj),
            "nt_types": [fe["nt"]] + list(r.nt_types),
            "min_ratio_adj": min(fe["ratio_adj"], r.min_ratio_adj),
            "min_weight": min(fe["weight"], r.min_weight),
            "intra_clock_edges": int(r.intra_clock_edges),
            "borrowed_first_hop": True,
            "status": "banc_bootstrapped",
        })
    out = pd.DataFrame(rows)
    return (out.sort_values(
        ["path", "min_ratio_adj", "min_weight", "native_path"],
        ascending=[True, False, False, True])
        .drop_duplicates("path").reset_index(drop=True))


def suffix(path):
    return path.split("->", 1)[1]


def edge_set(paths):
    return {(p.split("->")[i], p.split("->")[i + 1])
            for p in paths for i in range(len(p.split("->")) - 1)}


def rank_of(frame):
    rank = {}
    for r in frame.itertuples():
        prev = rank.get(r.path)
        val = (float(r.min_ratio_adj), float(r.min_weight))
        if prev is None or val > prev:
            rank[r.path] = val
    return rank


def select_top3(frame, pair_key):
    chosen, n = set(), Counter()
    for r in frame.sort_values(
            ["min_ratio_adj", "min_weight", "path"],
            ascending=[False, False, True]).itertuples():
        key = pair_key(r)
        if n[key] >= 3:
            continue
        chosen.add(r.path)
        n[key] += 1
    return chosen


def load_src_nt():
    out = {}
    for lab in ("FAFB", "MCNS"):
        p = PROD / SAFES[lab] / "route_connection_type.csv"
        if not p.is_file():
            continue
        c = pd.read_csv(p)
        if "nt_agreement" not in c.columns:
            continue
        sub = c[c.type_pre.isin(["R1-6", "R1-R6", "HBeyelet"])]
        out[lab] = {
            ("R1-6" if str(r.type_pre) == "R1-R6" else str(r.type_pre)): {
                "nt_type": r.nt_type,
                "nt_agreement": float(r.nt_agreement),
                "nt_n": int(r.nt_n),
                "nt_ambiguous": bool(r.nt_ambiguous),
            } for r in sub.itertuples()}
    return out


def edge_label(a, b, cons, intra, borrowed=False, source_edge=False,
               supported=False, n_sup=0, n_unsup=0, nt_votes="",
               clock_seq=""):
    if intra:
        group = INTRA
    elif source_edge or borrowed:
        group = INPUT_GROUP
    elif supported:
        group = BANC_SUPPORTED
    elif cons:
        group = CONS_GROUP
    else:
        group = BANC_ABSENT
    return {
        "Conservation": ("Conserved downstream (3 volumes)"
                         if cons else "Not conserved"),
        "Intra-clock edge": "yes" if intra else "no",
        "First-layer edge": "yes" if (source_edge or borrowed) else "no",
        "BANC support": ("yes (downstream)" if supported
                         else "no (downstream absent)" if not source_edge
                         else "not applicable (first layer)"),
        "BANC-supported paths using edge": n_sup,
        "Unsupported selected paths using edge": n_unsup,
        "NT votes": nt_votes,
        "Clock sequence": clock_seq,
    }


def build_edges(selected, view, frames, Bc, Bdown, conserved, supported, src_nt):
    """Return edges DataFrame + labels; metrics over native holders."""
    edge_lab = defaultdict(lambda: defaultdict(lambda: {
        "n": 0, "w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()}))
    edge_paths = defaultdict(set)
    edge_path_support = defaultdict(lambda: [0, 0])
    src_edges, borrowed_edges = set(), set()
    cons_set = ({suffix(p) for p in conserved}
                if view == "native_BANC" else conserved)
    for p in selected:
        toks = p.split("->")
        is_shared = view == "shared_FAFB_MCNS_BANC"
        is_cons = view == "conserved"
        for i in range(len(toks) - 1):
            e = (toks[i], toks[i + 1])
            edge_paths[e].add(p)
            if i == 0 and toks[0] in SOURCES:
                src_edges.add(e)
            # native holders; the first layer remains FAFB/MCNS-only
            for lab in ("FAFB", "MCNS"):
                if p not in set(frames[lab].path):
                    continue
                r = frames[lab].set_index("path").loc[p]
                if isinstance(r, pd.DataFrame):
                    r = r.iloc[0]
                rec = edge_lab[e][lab]
                rec["n"] += 1
                rec["w"] += float(r.weights[i])
                rec["r"] += float(r.ratios[i])
                rec["adj"] += (float(r.ratios_adj[i])
                               if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    rec["nt"][r.nt_types[i]] += 1
            if view == "native_BANC":
                r = frames["BANC"].set_index("path").loc[p]
                if isinstance(r, pd.DataFrame):
                    r = r.iloc[0]
                rec = edge_lab[e]["BANC"]
                rec["n"] += 1
                rec["w"] += float(r.weights[i])
                rec["r"] += float(r.ratios[i])
                rec["adj"] += (float(r.ratios_adj[i])
                               if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    rec["nt"][r.nt_types[i]] += 1
            elif view in ("shared_FAFB_MCNS_BANC", "conserved"):
                # BANC downstream only. Bc prepends the borrowed F/M first
                # hop to both path and weights, so combined edge i (i>=1)
                # reads Bc hop i (= native hop i-1); the borrowed first hop
                # (i==0) has no BANC edge of its own.
                if p not in set(Bc.path):
                    continue
                r = Bc.set_index("path").loc[p]
                if isinstance(r, pd.DataFrame):
                    r = r.iloc[0]
                if i == 0:
                    continue
                rec = edge_lab[e]["BANC"]
                rec["n"] += 1
                rec["w"] += float(r.weights[i])
                rec["r"] += float(r.ratios[i])
                rec["adj"] += (float(r.ratios_adj[i])
                               if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    rec["nt"][r.nt_types[i]] += 1
        if is_shared:
            n_sup, n_unsup = (1, 0) if p in supported else (0, 1)
            for i in range(len(toks) - 1):
                edge_path_support[(toks[i], toks[i + 1])][0] += n_sup
                edge_path_support[(toks[i], toks[i + 1])][1] += n_unsup
    rows, labels = [], {}
    for e, ps in sorted(edge_paths.items()):
        a, b = e
        vals = edge_lab[e]
        held = [lab for lab in ("FAFB", "MCNS", "BANC") if lab in vals]
        if not held:
            continue
        weights = [vals[lab]["w"] / vals[lab]["n"] for lab in held]
        ratios = [vals[lab]["r"] / vals[lab]["n"] for lab in held]
        adjs = [vals[lab]["adj"] / vals[lab]["n"] for lab in held]
        votes = {lab: (vals[lab]["nt"].most_common(1)[0][0]
                       if vals[lab]["nt"] else None) for lab in held}
        if view in ("native_FAFB", "native_MCNS", "native_BANC"):
            consensus = votes[held[0]]
            n_known = 1 if consensus else 0
        else:
            known = Counter(v for v in votes.values() if v)
            top = known.most_common(1)
            consensus = top[0][0] if top and top[0][1] >= 2 else None
            n_known = top[0][1] if consensus else 0
        cons = any(p in cons_set for p in ps)
        intra = a in CLOCK and b in CLOCK
        source_edge = a in SOURCES
        borrowed = view == "conserved" and source_edge
        n_sup, n_unsup = edge_path_support[e]
        supported = view == "shared_FAFB_MCNS_BANC" and n_sup > 0 and not source_edge
        if view in ("native_FAFB", "native_MCNS", "native_BANC"):
            group = (INTRA if intra else INPUT_GROUP if source_edge else
                     CONS_GROUP if cons else DATASET_GROUP)
            style = "solid" if cons and not source_edge else "dashed"
        elif view == "shared_FAFB_MCNS_BANC":
            group = (INTRA if intra else INPUT_GROUP if source_edge else
                     BANC_SUPPORTED if supported else BANC_ABSENT)
            style = ("solid" if (supported and not source_edge) else "dashed")
        else:  # conserved
            group = INTRA if intra else INPUT_GROUP if source_edge else CONS_GROUP
            style = "solid" if not source_edge else "dashed"
        rep = max(ps, key=lambda q: q)
        seq = [t for t in rep.split("->") if t in CLOCK]
        row = {
            "source": a, "target": b,
            "weight": sum(weights) / len(weights),
            "ratio": sum(ratios) / len(ratios),
            "ratio_adj": sum(adjs) / len(adjs),
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{n_known}/{len(held)}",
            "nt_votes": "; ".join(f"{lab} {votes.get(lab) or 'no call'}"
                                  for lab in held),
            "class": ("conserved" if cons else
                      "supported" if supported else
                      "absent" if view == "shared_FAFB_MCNS_BANC" else "shared"),
            "edge_group": group,
            "line_style": style,
            "intra_clock": bool(intra),
            "first_layer_edge": bool(source_edge or borrowed),
            "banc_supported": bool(supported),
            "banc_supported_paths_using_edge": int(n_sup),
            "unsupported_paths_using_edge": int(n_unsup),
            "clock_sequence": ",".join(seq),
            "datasets": "+".join(held),
            "n_datasets": len(held),
        }
        if a in SOURCES:
            for lab in ("FAFB", "MCNS"):
                m = src_nt.get(lab, {}).get(a)
                row[f"source_nt_agreement_{lab}"] = (
                    m["nt_agreement"] if m else None)
                row[f"source_nt_n_{lab}"] = m["nt_n"] if m else None
        else:
            for lab in ("FAFB", "MCNS"):
                row[f"source_nt_agreement_{lab}"] = None
                row[f"source_nt_n_{lab}"] = None
        for lab in ("FAFB", "MCNS", "BANC"):
            row[f"weight_{lab}"] = (
                vals[lab]["w"] / vals[lab]["n"] if lab in vals else None)
            row[f"ratio_{lab}"] = (
                vals[lab]["r"] / vals[lab]["n"] if lab in vals else None)
            row[f"adj_{lab}"] = (
                vals[lab]["adj"] / vals[lab]["n"] if lab in vals else None)
            row[f"nt_{lab}"] = votes.get(lab, "")
        rows.append(row)
        labels[e] = edge_label(a, b, cons, intra, borrowed, source_edge,
                               supported, n_sup, n_unsup, row["nt_votes"],
                               row["clock_sequence"])
        if a in SOURCES:
            parts = []
            for lab in ("FAFB", "MCNS"):
                m = src_nt.get(lab, {}).get(a)
                if m:
                    parts.append(f"{lab} {m['nt_type']} "
                                 f"{m['nt_agreement']:.1%} "
                                 f"({m['nt_n']} calls)")
            labels[e]["Source NT agreement"] = "; ".join(parts)
    return pd.DataFrame(rows), labels


def build_page(selected, view, frames, Bc, Bdown, conserved, supported,
               src_nt, rank, mapper):
    edges, labels = build_edges(selected, view, frames, Bc, Bdown,
                                conserved, supported, src_nt)
    if edges.empty:
        cs.fail(f"{view}: no edges")
    nodes = set()
    for e in zip(edges.source, edges.target):
        nodes.update(e)
    colors = m86.clock_color_map()
    banc_sources = set(PARENT)
    node_rows = []
    for n in sorted(nodes):
        if view == "native_BANC":
            role = ("source" if n in banc_sources else
                    "target" if n in CLOCK else "relay")
        else:
            role = ("source" if n in SOURCES else
                    "target" if n in CLOCK else "relay")
        color = (m89.SOURCE_COLOR if role == "source" else
                 colors[n] if role == "target" else m86.RELAY_COLOR)
        node_rows.append({"node": n, "role": role, "color": color,
                          "figure": True})
    nodes_df = pd.DataFrame(node_rows)
    if view in ("shared_FAFB_MCNS_BANC", "conserved"):
        by_path = {lab: d.drop_duplicates("path").set_index("path")
                   for lab, d in frames.items()}
        node_labels, node_info = m89.display_node_names(
            nodes, by_path, mapper, verbatim=set(PARENT))
    else:
        node_labels, node_info = {}, {}
    nodes_df["label"] = [node_labels.get(n, n) for n in nodes_df.node]
    nodes_df["dataset_info"] = [
        json.dumps(node_info[n], ensure_ascii=False, sort_keys=True)
        if n in node_info else "" for n in nodes_df.node]
    cons_set = ({suffix(p) for p in conserved}
                if view == "native_BANC" else conserved)
    all3 = {p for p in selected if p in cons_set}
    shared_two = defaultdict(set)
    for p in selected:
        support = sum(p in set(frames[lab].path)
                      for lab in ("FAFB", "MCNS", "BANC"))
        if support == 2:
            shared_two["2-volume"].add(p)
    sel = {
        "all3": all3, "shared_all": dict(shared_two),
        "shared_fig": dict(shared_two),
        "selected_all": selected, "selected_fig": selected,
        "full": {"edge_class": dict(zip(
            zip(edges.source, edges.target), edges["class"])), "nodes": nodes},
        "figure": {"edge_class": dict(zip(
            zip(edges.source, edges.target), edges["class"])), "nodes": nodes},
    }
    path_rows = []
    for p in sorted(selected):
        toks = p.split("->")
        held = [lab for lab in ("FAFB", "MCNS", "BANC")
                if p in set(frames[lab].path)]
        seq = [t for t in toks if t in CLOCK]
        path_rows.append({
            "path": p, "source": toks[0], "target": toks[-1],
            "support_volumes": len(held), "datasets": "+".join(held),
            "conserved": p in cons_set,
            "banc_path_supported": p in supported,
            "first_layer_present": toks[0] in SOURCES,
            "intra_clock_edges": max(
                [int(frames[lab].set_index("path").loc[p,
                     "intra_clock_edges"])
                 for lab in held] or [0]),
            "clock_sequence": ",".join(seq),
            "min_ratio_adj": rank.get(p, (0, 0))[0],
            "min_weight": rank.get(p, (0, 0))[1],
        })
    paths_df = pd.DataFrame(path_rows)
    note = {
        "native_FAFB": ("FAFB native top-3 per (source group, target) pair. "
                        "No all-conserved padding; the conserved page holds "
                        "the full conserved material."),
        "native_MCNS": ("MCNS native top-3 per (source group, target) pair. "
                        "No all-conserved padding; the conserved page holds "
                        "the full conserved material."),
        "native_BANC": ("BANC native downstream network. BANC has no R1-6/"
                        "HBeyelet, so the layer-2 types are the source nodes "
                        "(L1/L2/L3/L4/T1 for R1-6; aMe1/aMe3/aMe6a/aMe10/"
                        "MTe40/cM09 for HBeyelet). No borrowed first hop."),
        "shared_FAFB_MCNS_BANC": ("FAFB+MCNS shared top-3 per (source group, "
                                  "target) pair. BANC support is PATH-LEVEL "
                                  "and downstream-only: a shared path is "
                                  "solid only when its complete downstream "
                                  "suffix is in BANC. First-layer edges are "
                                  "not BANC-supported and stay dashed. An "
                                  "edge is solid if at least one selected "
                                  "BANC-supported path uses it; hover gives "
                                  "the supported and unsupported path counts."),
        "conserved": ("Conserved downstream: the exact suffix from the layer-2 "
                      "node is present in all three volumes. The first-layer "
                      "prefix is optional and FAFB/MCNS-only, so those edges "
                      "are dashed. Built from ALL accepted top-1000 paths, "
                      "not the top-3 subset."),
    }[view]
    return edges, nodes_df, labels, sel, paths_df, note


def coverage_rows(view, selected, edges, frames, Bdown, supported):
    M, E = set(selected), set(zip(edges.source.astype(str),
                                  edges.target.astype(str)))
    rows = []
    for lab in ("FAFB", "MCNS", "BANC"):
        P = set(frames[lab].path)
        Ed = edge_set(P)
        used_p, used_e = len(M & P), len(E & Ed)
        rows.append({
            "view": view, "dataset": lab,
            "network_paths": len(M), "network_edges": len(E),
            "native_paths": len(P), "native_edges": len(Ed),
            "paths_used": used_p,
            "path_coverage": used_p / len(P) if P else 0.0,
            "edges_used": used_e,
            "edge_coverage": used_e / len(Ed) if Ed else 0.0,
        })
    bsup = len(set(selected) & supported)
    bsup_edges = len(E & edge_set(set(Bdown.path)))
    rows.append({
        "view": view, "dataset": "BANC_SUPPORT",
        "network_paths": len(M), "network_edges": len(E),
        "native_paths": len(Bdown.path), "native_edges": len(edge_set(
            set(Bdown.path))),
        "paths_used": bsup,
        "path_coverage": bsup / len(M) if M else 0.0,
        "edges_used": bsup_edges,
        "edge_coverage": bsup_edges / len(E) if E else 0.0,
    })
    return rows


def main():
    m86.apply_nt_palette()
    log(f"[100] visual five-page lane — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    for stale in FIGS.glob("clock_r1r6_hbeyelet_to_clock_combined_*"):
        stale.unlink()
    for stale in TABLES.glob("30_combined_*"):
        stale.unlink()
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper, cache = snap.mapper, {}
    frames = {lab: load_lab(lab, mapper, cache)
              for lab in ("FAFB", "MCNS", "BANC")}
    fe = first_edge_map(frames)
    Bc = combine_banc(frames["BANC"], fe)
    Bdown = frames["BANC"]
    Bdown_set = set(Bdown.path)
    F, M = frames["FAFB"], frames["MCNS"]
    shared = set(F.path) & set(M.path)
    conserved = {p for p in shared if suffix(p) in Bdown_set}
    supported = set(conserved)
    missing = sorted(CLOCK - {p.split("->")[-1] for p in conserved})
    log(f"[100] F {len(F):,} / M {len(M):,} / BANC {len(Bdown):,}; "
        f"shared {len(shared):,}; conserved {len(conserved):,}; "
        f"missing {missing}")
    src_nt = load_src_nt()

    # Frames used for top-3 ranking.
    F_df, M_df, B_df = F.copy(), M.copy(), Bdown.copy()
    B_df["parent"] = B_df.source.map(PARENT)
    B_df = B_df[B_df.parent.notna()].copy()
    S_df = pd.DataFrame([
        {"path": p, "source": p.split("->")[0], "target": p.split("->")[-1],
         "min_ratio_adj": sum(
             [x for x in (F_df.set_index("path").loc[p, "min_ratio_adj"],
                          M_df.set_index("path").loc[p, "min_ratio_adj"])]) / 2,
         "min_weight": sum(
             [x for x in (F_df.set_index("path").loc[p, "min_weight"],
                          M_df.set_index("path").loc[p, "min_weight"])]) / 2}
        for p in shared])
    rank = {}
    for df in (F_df, M_df, B_df, S_df):
        for r in df.itertuples():
            rank[r.path] = (float(r.min_ratio_adj), float(r.min_weight))

    views = [
        ("native_FAFB", F_df, lambda r: (r.source, r.target)),
        ("native_MCNS", M_df, lambda r: (r.source, r.target)),
        ("native_BANC", B_df, lambda r: (r.parent, r.target)),
        ("shared_FAFB_MCNS_BANC", S_df, lambda r: (r.source, r.target)),
    ]
    cov, made = [], []
    for view, df, key in views:
        selected = select_top3(df, key)
        edges, nodes, labels, sel, paths_df, note = build_page(
            selected, view, frames, Bc, Bdown, conserved, supported,
            src_nt, rank, mapper)
        edges = m86.add_adj_alpha(edges)
        note = note + " " + m86.ADJ_ALPHA_NOTE
        base_name = f"clock_r1r6_hbeyelet_to_clock_{view}"
        fig = FIGS / f"{base_name}_network.html"
        m86.render_network(
            edges, nodes, labels, sel, fig, "dataset",
            base_filename=base_name, note_override=note,
            metric_label="Synapses (mean over native holders)",
            unknown_nt_label="No NT consensus",
            network_layout="cose-bilkent", layout_randomize=True,
            group_colors=GROUP_COLORS)
        paths_df.to_csv(TABLES / f"30_{view}_paths.csv", index=False)
        edges.to_csv(TABLES / f"30_{view}_edges.csv", index=False)
        nodes.to_csv(TABLES / f"30_{view}_nodes.csv", index=False)
        pd.DataFrame([
            ("view", view), ("selection", "top3 per source-target pair"),
            ("paths", len(selected)),
            ("conserved_paths", len(set(selected) & (
                {suffix(p) for p in conserved}
                if view == "native_BANC" else conserved))),
            ("edges", len(edges)), ("nodes", len(nodes)),
            ("intra_clock_edges", int(edges.intra_clock.sum())),
            ("first_layer_edges", int(edges.first_layer_edge.sum())),
            ("solid_edges", int((edges.line_style == "solid").sum())),
            ("dashed_edges", int((edges.line_style == "dashed").sum())),
            ("banc_supported_edges", int(edges.banc_supported.sum())),
            ("banc_supported_paths",
             len(set(selected) & supported)
             if view == "shared_FAFB_MCNS_BANC" else 0),
            ("clock_types", len(set(edges.target) & CLOCK)),
            ("drocat_head", be.provenance()["drocat_sha"]),
        ], columns=["metric", "value"]).to_csv(
            TABLES / f"30_{view}_summary.csv", index=False)
        cov.extend(coverage_rows(view, selected, edges, frames, Bdown,
                                 supported))
        made.append((view, len(selected), len(edges), len(nodes)))
        log(f"[100] {view}: {len(selected)} paths / {len(edges)} edges / "
            f"{len(nodes)} nodes")

    # conserved: ALL accepted top-1000 paths, not top3
    edges, nodes, labels, sel, paths_df, note = build_page(
        set(conserved), "conserved", frames, Bc, Bdown, conserved, supported,
        src_nt, rank, mapper)
    edges = m86.add_adj_alpha(edges)
    note = note + " " + m86.ADJ_ALPHA_NOTE
    base_name = "clock_r1r6_hbeyelet_to_clock_conserved"
    fig = FIGS / f"{base_name}_network.html"
    m86.render_network(
        edges, nodes, labels, sel, fig, "dataset",
        base_filename=base_name, note_override=note,
        metric_label="Synapses (mean over native holders)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors=GROUP_COLORS)
    paths_df.to_csv(TABLES / "30_conserved_paths.csv", index=False)
    edges.to_csv(TABLES / "30_conserved_edges.csv", index=False)
    nodes.to_csv(TABLES / "30_conserved_nodes.csv", index=False)
    pd.DataFrame([
        ("view", "conserved"), ("selection", "all accepted top-1000 paths"),
        ("paths", len(conserved)), ("edges", len(edges)),
        ("nodes", len(nodes)),
        ("intra_clock_edges", int(edges.intra_clock.sum())),
        ("first_layer_edges", int(edges.first_layer_edge.sum())),
        ("solid_edges", int((edges.line_style == "solid").sum())),
        ("dashed_edges", int((edges.line_style == "dashed").sum())),
        ("banc_supported_paths", len(conserved)),
        ("clock_types", len(set(edges.target) & CLOCK)),
        ("missing_clock_types", ",".join(missing)),
        ("drocat_head", be.provenance()["drocat_sha"]),
    ], columns=["metric", "value"]).to_csv(
        TABLES / "30_conserved_summary.csv", index=False)
    cov.extend(coverage_rows("conserved", conserved, edges, frames, Bdown,
                             supported))
    made.append(("conserved", len(conserved), len(edges), len(nodes)))
    log(f"[100] conserved: {len(conserved)} paths / {len(edges)} edges / "
        f"{len(nodes)} nodes")

    pd.DataFrame(cov).to_csv(TABLES / "30_visual_coverage.csv", index=False)
    # source map
    banc_counts = Counter(p.split("->")[1] for p in Bdown.path)
    banc_index = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["type"])
    banc_neurons = banc_index.type.value_counts().to_dict()
    map_rows = []
    for raw, b in BANC_SOURCE.items():
        f = fe.get((PARENT[b], b))
        map_rows.append({
            "raw_second_layer": raw, "banc_source": b,
            "parent_source": PARENT[b],
            "first_edge_dataset": f["dataset"] if f else None,
            "first_edge_weight": f["weight"] if f else None,
            "first_edge_ratio_adj": f["ratio_adj"] if f else None,
            "banc_paths": banc_counts.get(b, 0),
            "banc_neurons": int(banc_neurons.get(b, 0)),
            "mapping": "exact" if raw == b else "mapped",
            "note": ("capped at discovery cap 5; no accepted BANC path"
                     if b == "T1" else ""),
        })
    for raw, reason in EXCLUDED_LAYER2.items():
        map_rows.append({
            "raw_second_layer": raw, "banc_source": None,
            "parent_source": None, "first_edge_dataset": None,
            "first_edge_weight": None, "first_edge_ratio_adj": None,
            "banc_paths": 0, "banc_neurons": 0,
            "mapping": f"excluded: {reason}", "note": reason,
        })
    pd.DataFrame(map_rows).to_csv(TABLES / "30_visual_source_map.csv",
                                  index=False)
    # scope
    f = pd.read_csv(BASE / "external/scope_max_flywire_FAFB_v783.csv")
    m = pd.read_csv(BASE / "external/scope_max_male-cns_v1_0.csv")
    b = pd.read_csv(BASE / "external/scope_banc_v888.csv")
    f["volume"] = "FAFB"; m["volume"] = "MCNS"; b["volume"] = "BANC"
    pd.concat([f, m, b], ignore_index=True).to_csv(
        TABLES / "30_visual_scope.csv", index=False)
    rec = cs.write_record(
        f"{be.PRODUCER}-r1r6-hbeyelet-visual-network",
        {
            "script": "analysis/100_visual_combined_network.py",
            "operation": "R1-6/HBeyelet -> clock, five-page visual lane",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(BASE.relative_to(be.PROJECT)),
            "counts": {
                "fafb_paths": len(F), "mcns_paths": len(M),
                "banc_downstream_paths": len(Bdown),
                "shared_fafb_mcns": len(shared), "conserved": len(conserved),
                "missing_conserved_targets": missing,
                "supported_shared_paths": len(supported),
                "networks": made,
            },
            "rule": {
                "top3": "per (source group, target) pair",
                "conserved": "all accepted top-1000; downstream suffix",
                "banc_page": "native downstream layer-2 sources",
                "shared_support": "path-level downstream; first layer dashed",
            },
            "outputs": str(LANE.relative_to(be.PROJECT)),
        },
        record_md_lines=[
            f"# 100 — R1-6/HBeyelet visual lane  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Which clock types do R1-6 and HBeyelet reach,",
            "and what is the five-page visual set when BANC lacks both?",
            "",
            "**Rule.** Handle R1-6 and HBeyelet independently. FAFB/MCNS",
            "use the native first layer; BANC uses the native downstream",
            "layer-2 sources. Top-3 pages are top-3 per (source group,",
            "target) pair only. The conserved page uses all accepted",
            "top-1000 paths and is downstream-conserved: the suffix from",
            "the layer-2 node is exact in all three volumes; the first",
            "layer is optional and never BANC-supported. The shared page",
            "uses path-level BANC support, downstream-only.",
            "",
            f"**Result.** FAFB {len(F):,} / MCNS {len(M):,} / BANC "
            f"downstream {len(Bdown):,}; shared {len(shared):,}; "
            f"**conserved {len(conserved):,}**; missing conserved targets "
            f"{missing}. Five pages: FAFB top-3, MCNS top-3, BANC native "
            "downstream top-3, shared top-3 with path-level BANC support,",
            "conserved (all top-1000).",
            "",
            f"**Shared support.** {len(supported):,}/{len(shared):,} shared "
            "paths have a complete BANC downstream suffix; first-layer",
            "edges are not BANC-supported. The selected shared top-3 page",
            "marks an edge solid only if at least one selected supported",
            "path uses it.",
            "",
            "**Caveats.** T1 has no accepted BANC path at the 5-hop cap;",
            "Lai/aMe6b/aMe6c/aMe_unclear/optic/optic_lobes are excluded;",
            "BANC sources are type-level enrollments; canonical L1/L2/L3",
            "collapse to L5. DN1a has no conserved path.",
        ])
    log(f"[100] record: {rec}")
    log("[100] DONE")


if __name__ == "__main__":
    main()
