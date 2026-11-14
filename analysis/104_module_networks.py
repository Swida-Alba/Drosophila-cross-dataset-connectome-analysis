#!/usr/bin/env python
"""104 — module path networks.

Question
    What do the module→clock (input) and clock→module (output)
    productions look like per volume, in the FAFB+MCNS shared set, and in
    the three-volume conserved set?

Inputs
    data/processed/clock_network/clock_net_module_paths_v1/production/
      <direction>/<ds>/route_paths_type.csv
    data/clock-paths/modules/census/module_scope_all.csv (member map)

Outputs
    data/clock-paths/modules/tables/4x_{view}_{version}_{paths,edges,nodes,summary}.csv
    data/clock-paths/modules/tables/4x_coverage.csv
    data/clock-paths/modules/tables/4x_group_map.csv
    data/clock-paths/modules/figures/module_{direction}_{view}_{version}_network.html
    records/<date>_type_mapper-module-networks/

Rule
    Paths are canonicalized at relay types with DROCAT's
    canonical_merge_key; clock labels and custom module-group labels stay
    fixed. Per-dataset top-3 is per (source group, target) pair only.
    Shared = exact mapped path in exactly two volumes; conserved = all
    three. Edge metrics are means over the volumes that hold the path.
    NT is labelled only when at least two volumes agree. Input pages use
    module groups as sources and clock types as targets; output pages use
    clock types as sources and module groups as targets.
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

_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)

_spec89 = importlib.util.spec_from_file_location(
    "m89", Path(__file__).with_name("89_type_pruned_paths.py"))
m89 = importlib.util.module_from_spec(_spec89)
_spec89.loader.exec_module(m89)

ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_v1"
PROD = ROOT / "production"
CENSUS = cs.CLOCK_PATHS / "modules" / "census"
LANE = cs.CLOCK_PATHS / "modules"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
LABELS = ["FAFB", "MCNS", "BANC"]


def fig_folder(direction, family, view):
    """Category folders: conserved pages live standalone."""
    if view == "conserved":
        return FIGS / "group" / "conserved"
    return FIGS / "group" / direction / (family or "combined")
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
CLOCK = set(cs.CLOCK_TYPES)
INPUT_MODULES = {
    "thermo_hygro", "sensory_ascending", "visceral", "dopamine",
    "octopamine_tyramine", "serotonin", "other_peptidergic",
    "sleep_ER5", "sleep_ER2", "sleep_AstA1",
}
OUTPUT_MODULES = {
    "dopamine", "octopamine_tyramine", "serotonin",
    "other_peptidergic", "sleep_ER5", "sleep_ER2", "sleep_AstA1",
    "descending_DNge", "descending_DNpe", "descending_DNg",
    "descending_DNp", "descending_DNd", "descending_DNc",
    "descending_DN_other",
}
SECRETORY = {
    "secretory_DILP", "secretory_DH44", "secretory_DMS", "secretory_ITP",
    "secretory_CRZ", "secretory_DH31", "secretory_CAPA",
    "secretory_Hugin", "secretory_NSC_unknown",
}
INPUT_MODULES |= SECRETORY
OUTPUT_MODULES |= SECRETORY
DIRS = ("input", "output")
GROUP_COLOR = {
    "EB": "#6A3D9A",
    "FB": "#B15928",
    "thermo_hygro": "#1F77B4",
    "sensory_ascending": "#17BECF",
    "visceral": "#8C564B",
    "dopamine": "#D62728",
    "octopamine_tyramine": "#FF7F0E",
    "serotonin": "#9467BD",
    "other_peptidergic": "#2CA02C",
    "sleep_ER5": "#7B4173",
    "sleep_ER2": "#A55194",
    "sleep_AstA1": "#CE6DBD",
    "secretory_DILP": "#238B45",
    "secretory_DH44": "#41AB5D",
    "secretory_DMS": "#74C476",
    "secretory_ITP": "#A1D99B",
    "secretory_CRZ": "#C7E9C0",
    "secretory_DH31": "#006D2C",
    "secretory_CAPA": "#31A354",
    "secretory_Hugin": "#78C679",
    "secretory_NSC_unknown": "#ADDD8E",
    "descending_DNge": "#E6550D",
    "descending_DNpe": "#FD8D3C",
    "descending_DNg": "#FDAE6B",
    "descending_DNp": "#FDD0A2",
    "descending_DNd": "#A63603",
    "descending_DNc": "#D94801",
    "descending_DN_other": "#F16913",
}


INPUT_FAMILIES = {
    "thermo_hygro": {"thermo_hygro"},
    "sensory_ascending": {"sensory_ascending"},
    "visceral": {"visceral"},
    "dopamine": {"dopamine"},
    "octopamine_tyramine": {"octopamine_tyramine"},
    "serotonin": {"serotonin"},
    "secretory": SECRETORY,
    "other_peptidergic": {"other_peptidergic"},
    "sleep": {"sleep_ER5", "sleep_ER2", "sleep_AstA1"},
}
OUTPUT_FAMILIES = {
    "dopamine": {"dopamine"},
    "octopamine_tyramine": {"octopamine_tyramine"},
    "serotonin": {"serotonin"},
    "secretory": SECRETORY,
    "other_peptidergic": {"other_peptidergic"},
    "sleep": {"sleep_ER5", "sleep_ER2", "sleep_AstA1"},
    "descending": {"descending_DNge", "descending_DNpe",
                   "descending_DNg", "descending_DNp", "descending_DNd",
                   "descending_DNc", "descending_DN_other"},
}


def display_name(node):
    s = str(node)
    if s.startswith(("FAFB:", "MCNS:", "BANC:")):
        s = s.split(":", 1)[1]
    if "::" in s:
        s = s.split("::")[-1]
    return s


def log(*a):
    print(*a, flush=True)


def group_name(row):
    if row.module == "secretory":
        return f"secretory_{row.module_label}"
    if row.module == "descending":
        return f"descending_{row.module_label}"
    if row.module == "sleep":
        return f"sleep_{row.module_label}"
    return row.module


def load_members():
    d = pd.read_csv(CENSUS / "module_scope_all.csv", dtype={"bodyId": str})
    d = d[d["kept"].astype(bool)].copy()
    d["group"] = d.apply(group_name, axis=1)
    return d


def canonicalize(lab, toks, mapper, cache):
    out = [toks[0]]
    for t in toks[1:-1]:
        m, st = m89.map_type(lab, t, mapper, cache)
        if m in CLOCK:
            # A clock relay keeps its settled label.
            m = t
        elif (m in ("R7", "R8") or m in INPUT_MODULES
              or m in OUTPUT_MODULES):
            # A generated source group must not become a module relay.
            m = f"{lab}:{t}"
        out.append(m)
    out.append(toks[-1])
    return "->".join(out)


def load_volume(direction, lab, mapper):
    p = PROD / direction / SAFES[lab] / "route_paths_type.csv"
    if not p.is_file():
        cs.fail(f"production path table missing: {p}")
    d = pd.read_csv(p, dtype={"path": str})
    nt_map = cs.live_nt_map()
    cache = {}
    rows = []
    for r in d.itertuples():
        toks = [str(t).strip() for t in r.path.split("->")]
        if direction == "input":
            if toks[0] not in INPUT_MODULES:
                cs.fail(f"{lab}: input source {toks[0]!r} is not a group")
            if toks[-1] not in CLOCK:
                cs.fail(f"{lab}: input target {toks[-1]!r} is not clock")
        else:
            if toks[0] not in CLOCK:
                cs.fail(f"{lab}: output source {toks[0]!r} is not clock")
            if toks[-1] not in OUTPUT_MODULES:
                cs.fail(f"{lab}: output target {toks[-1]!r} is not a group")
        mapped = canonicalize(lab, toks, mapper, cache)
        weights = (json.loads(r.weights) if isinstance(r.weights, str)
                   else [])
        ratios = json.loads(r.ratios) if isinstance(r.ratios, str) else []
        adjs = json.loads(r.ratios_adj) if isinstance(r.ratios_adj, str) else []
        nts = json.loads(r.nt_types) if isinstance(r.nt_types, str) else []
        rows.append({
            "dataset": lab, "path": mapped, "native_path": r.path,
            "source": toks[0], "target": toks[-1],
            "weights": weights, "ratios": ratios, "ratios_adj": adjs,
            "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "length": int(r.length),
            "clock_sequence": (str(getattr(r, "clock_sequence", "") or "")),
            "intra_clock_edges": int(
                getattr(r, "intra_clock_edges", 0) or 0),
        })
    out = pd.DataFrame(rows)
    return (out.sort_values(
        ["path", "min_ratio_adj", "min_weight", "native_path"],
        ascending=[True, False, False, True])
        .drop_duplicates("path").reset_index(drop=True))


def mean_metric(path_meta, path, field):
    vals = [path_meta[path][lab][field] for lab in path_meta[path]]
    return sum(vals) / len(vals)


def select_top3(paths, path_meta, present):
    groups = defaultdict(list)
    for p in paths:
        groups[(path_meta[p][next(iter(path_meta[p]))]["source"],
                path_meta[p][next(iter(path_meta[p]))]["target"])].append(p)
    chosen = set()
    for group in groups.values():
        chosen.update(sorted(
            group,
            key=lambda p: (-mean_metric(path_meta, p, "min_ratio_adj"),
                           -mean_metric(path_meta, p, "min_weight"), p))[:3])
    return chosen


def edge_table(selected, path_meta, view, all3, shared_all):
    edge_vals = defaultdict(lambda: defaultdict(list))
    edge_lab_nts = defaultdict(lambda: defaultdict(list))
    edge_paths = defaultdict(set)
    for p in selected:
        for lab, rec in path_meta[p].items():
            toks = p.split("->")
            for i, edge in enumerate(zip(toks, toks[1:])):
                edge_vals[edge][lab].append(
                    (float(rec["weights"][i]), float(rec["ratios"][i]),
                     float(rec["ratios_adj"][i])))
                nt = rec["nt_types"][i]
                if nt:
                    edge_lab_nts[edge][lab].append(nt)
                edge_paths[edge].add(p)
    rows, labels = [], {}
    shared_paths = (set().union(*shared_all.values())
                    if shared_all else set())
    for edge in sorted(edge_vals, key=lambda e: (e[0] != "source", e)):
        vals = [v for lab in edge_vals[edge]
                for v in edge_vals[edge][lab]]
        weight = sum(v[0] for v in vals) / len(vals)
        ratio = sum(v[1] for v in vals) / len(vals)
        adj = sum(v[2] for v in vals) / len(vals)
        lab_nt = {}
        for lab, nts in edge_lab_nts[edge].items():
            if nts:
                lab_nt[lab] = Counter(nts).most_common(1)[0][0]
        votes = Counter(lab_nt.values())
        top = votes.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        nt_type = consensus or "unknown"
        holder_labs = sorted(edge_vals[edge])
        if view.startswith("native"):
            if edge_paths[edge] <= all3:
                klass = "conserved"
            elif edge_paths[edge] & shared_paths:
                klass = "shared"
            else:
                klass = "unique"
        elif view == "shared":
            klass = "shared"
        else:
            klass = "conserved"
        group = (m86.CONSERVED_GROUP if klass == "conserved"
                 else m86.SHARED_GROUP if klass == "shared"
                 else "Dataset-unique")
        line = "solid" if klass == "conserved" else "dashed"
        vote_text = "; ".join(
            f"{lab} {lab_nt.get(lab) or 'no call'}"
            for lab in holder_labs)
        row = {
            "source": edge[0], "target": edge[1],
            "weight": weight, "ratio": ratio, "ratio_adj": adj,
            "nt_type": nt_type, "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1] if top else 0}/{len(lab_nt)}",
            "nt_votes": vote_text,
            "class": klass, "edge_group": group, "line_style": line,
            "path_pairs": f"{len(edge_paths[edge])} paths",
            "datasets": "+".join(holder_labs), "n_datasets": len(holder_labs),
            "source_group": ("source" if edge[0] in INPUT_MODULES
                             else "target" if edge[0] in OUTPUT_MODULES
                             else "relay"),
            "target_group": ("target" if edge[1] in OUTPUT_MODULES
                             else "source" if edge[1] in INPUT_MODULES
                             else "relay"),
            "figure_conserved": klass == "conserved",
            "figure_shared": klass == "shared",
        }
        for lab in LABELS:
            if lab in edge_vals[edge]:
                lv = edge_vals[edge][lab]
                row[f"weight_{lab}"] = sum(v[0] for v in lv) / len(lv)
                row[f"ratio_{lab}"] = sum(v[1] for v in lv) / len(lv)
                row[f"adj_{lab}"] = sum(v[2] for v in lv) / len(lv)
                row[f"nt_{lab}"] = lab_nt.get(lab, "")
            else:
                row[f"weight_{lab}"] = None
                row[f"ratio_{lab}"] = None
                row[f"adj_{lab}"] = None
                row[f"nt_{lab}"] = ""
        labels[edge] = {
            "Conservation": ("Conserved path" if klass == "conserved"
                             else "Shared-2 path"),
            "NT": (f"{consensus} ({top[0][1]}/{len(lab_nt)})"
                   if consensus else f"none ({top[0][1] if top else 0}/"
                                     f"{len(lab_nt)})"),
            "NT votes": vote_text,
            "Synapses": f"{weight:g}",
            "Ratio": f"{ratio:.5g}",
            "Adj. ratio": f"{adj:.5g}",
            "Datasets": "+".join(holder_labs),
        }
        rows.append(row)
    return pd.DataFrame(rows), labels


def node_table(edges, direction):
    nodes = sorted(set(edges.source) | set(edges.target))
    rows = []
    for n in nodes:
        if direction == "input":
            role = ("source" if n in INPUT_MODULES
                    else "target" if n in CLOCK else "relay")
        else:
            role = ("source" if n in CLOCK
                    else "target" if n in OUTPUT_MODULES else "relay")
        if role == "relay":
            color = m86.RELAY_COLOR
        elif n in CLOCK:
            colors = m86.clock_color_map()
            color = colors[n]
        else:
            color = GROUP_COLOR.get(n, "#6B7280")
        incident = (edges.source == n) | (edges.target == n)
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "figure_conserved": bool(
                (incident & edges.figure_conserved).any()),
            "figure_shared": bool(
                (incident & edges.figure_shared).any()),
        })
    return pd.DataFrame(rows)


def path_table(selected, path_meta, present):
    rows = []
    for p in sorted(selected):
        holders = sorted(path_meta[p])
        rows.append({
            "path": p,
            "class": ("conserved" if len(holders) == 3
                      else "shared" if len(holders) == 2 else "unique"),
            "datasets": "+".join(holders),
            "n_datasets": len(holders),
            "source": p.split("->")[0], "target": p.split("->")[-1],
            "hops": p.count("->"),
            "min_ratio_adj": mean_metric(path_meta, p, "min_ratio_adj"),
            "min_weight": mean_metric(path_meta, p, "min_weight"),
        })
    return pd.DataFrame(rows)


def sel_block(selected, all3, shared_all, path_meta):
    edge_class, nodes = {}, set()
    for p in selected:
        toks = p.split("->")
        klass = "conserved" if p in all3 else "shared"
        for e in zip(toks, toks[1:]):
            edge_class[e] = klass
            nodes.update(e)
    return {
        "all3": set(all3),
        "shared_all": {k: set(v) for k, v in shared_all.items()},
        "shared_fig": {k: set(v) for k, v in shared_all.items()},
        "selected_all": set(selected),
        "selected_fig": set(selected),
        "path_class": {p: ("conserved" if p in all3 else "shared")
                       for p in selected},
        "full": {"edge_class": edge_class, "nodes": nodes},
        "figure": {"edge_class": edge_class, "nodes": nodes},
    }


def render(direction, view, version, selected, path_meta, all3, shared_all,
           tag=None, family=None, by_path=None, verbatim=()):
    edges, labels = edge_table(selected, path_meta, view, all3, shared_all)
    edges = m86.add_adj_alpha(edges)
    if edges.empty:
        log(f"[104] {direction}/{view}/{version}: no edges; skipped")
        return None
    nodes = node_table(edges, direction)
    labels_map = {}
    if by_path and view in ("shared", "conserved"):
        snap = m89.get_mapper_snapshot()
        if snap.loaded:
            labels_map, info = m89.display_node_names(
                nodes.node.tolist(), by_path, snap.mapper,
                verbatim=set(verbatim))
            nodes["label"] = [labels_map.get(n, display_name(n))
                              for n in nodes.node]
            nodes["dataset_info"] = [
                json.dumps(info[n], ensure_ascii=False, sort_keys=True)
                if n in info else "" for n in nodes.node]
    if "label" not in nodes.columns:
        nodes["label"] = [display_name(n) for n in nodes.node]
        nodes["dataset_info"] = ""
    sel = sel_block(selected, all3, shared_all, path_meta)
    tag = tag or direction
    out_dir = fig_folder(direction, family, view)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig = out_dir / f"module_{tag}_{view}_{version}_network.html"
    old = cs.PATH_FIGURES
    cs.PATH_FIGURES = out_dir
    try:
        m86.render_network(
            edges, nodes, labels, sel, fig,
            "dataset" if view.startswith("native") else view,
            base_filename=f"module_{tag}_{view}_{version}",
            note_override=(
                f"{direction} module network, {view} / {version}. "
                "Top-3 is per (source group, target) pair only; the shared "
                "and conserved pages use complete mapped paths. Relays are "
                "canonicalized to the male-CNS v1.0 namespace; clock labels "
                "and module-group labels stay fixed."),
            metric_label="Synapses (mean over holders)",
            unknown_nt_label="No NT consensus",
            network_layout="cose-bilkent", layout_randomize=True,
            group_colors=None,
            node_labels={r.node: r.label for r in nodes.itertuples()})
    finally:
        cs.PATH_FIGURES = old
    base = f"4x_{tag}_{view}_{version}"
    path_table(selected, path_meta, None).to_csv(
        TABLES / f"{base}_paths.csv", index=False)
    edges.to_csv(TABLES / f"{base}_edges.csv", index=False)
    nodes.to_csv(TABLES / f"{base}_nodes.csv", index=False)
    pd.DataFrame([
        ("direction", direction), ("view", view), ("version", version),
        ("paths", len(selected)), ("edges", len(edges)),
        ("nodes", len(nodes)),
        ("conserved_paths", len(set(selected) & all3)),
        ("shared_paths", len(set(selected) - all3)),
        ("clock_types", len(set(edges.target) & CLOCK)
         if direction == "input" else len(set(edges.source) & CLOCK)),
        ("drocat_head", be.provenance()["drocat_sha"]),
    ], columns=["metric", "value"]).to_csv(
        TABLES / f"{base}_summary.csv", index=False)
    log(f"[104] {tag}/{view}/{version}: {len(selected)} paths / "
        f"{len(edges)} edges / {len(nodes)} nodes")
    return fig


def main():
    global DIRS
    import argparse
    ap = argparse.ArgumentParser(description="104 module networks")
    ap.add_argument("--direction", default="both",
                    choices=["input", "output", "both"])
    args = ap.parse_args()
    DIRS = (("input", "output") if args.direction == "both"
            else (args.direction,))
    m86.apply_nt_palette()
    log(f"[104] module networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    members = load_members()
    members.to_csv(TABLES / "4x_group_map.csv", index=False)
    coverage = []
    made = []
    for direction in DIRS:
        frames = {lab: load_volume(direction, lab, snap.mapper)
                  for lab in LABELS}
        by_path = {lab: d.set_index("path") for lab, d in frames.items()}
        path_meta = {}
        for lab, d in frames.items():
            for r in d.itertuples():
                path_meta.setdefault(r.path, {})[lab] = {
                    "source": r.source, "target": r.target,
                    "weights": r.weights, "ratios": r.ratios,
                    "ratios_adj": r.ratios_adj, "nt_types": r.nt_types,
                    "min_ratio_adj": r.min_ratio_adj,
                    "min_weight": r.min_weight,
                }
        all_paths = set(path_meta)
        holders = {p: set(v) for p, v in path_meta.items()}
        all3 = {p for p, v in holders.items() if len(v) == 3}
        shared_all = defaultdict(set)
        for p, v in holders.items():
            if len(v) == 2:
                shared_all["+".join(sorted(v))].add(p)
        for lab in LABELS:
            paths = set(frames[lab].path)
            top3 = select_top3(paths, path_meta, None)
            fig = render(direction, f"native_{lab}", "top3", top3,
                         path_meta, all3, shared_all, by_path=by_path,
                         verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
            coverage.append({
                "direction": direction, "view": f"native_{lab}",
                "version": "top3", "paths": len(top3),
                "volume_paths": len(paths), "all3": len(all3),
                "shared": sum(len(v) for v in shared_all.values()),
            })
            if fig:
                made.append(str(fig.relative_to(be.PROJECT)))
        shared_paths = set().union(*shared_all.values())
        shared_top3 = select_top3(shared_paths, path_meta, holders)
        fig = render(direction, "shared", "top3", shared_top3,
                     path_meta, all3, shared_all, by_path=by_path,
                     verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
        coverage.append({
            "direction": direction, "view": "shared", "version": "top3",
            "paths": len(shared_top3), "volume_paths": len(shared_paths),
            "all3": len(all3),
            "shared": sum(len(v) for v in shared_all.values()),
        })
        if fig:
            made.append(str(fig.relative_to(be.PROJECT)))
        fig = render(direction, "conserved", "all", all3,
                     path_meta, all3, shared_all, by_path=by_path,
                     verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
        coverage.append({
            "direction": direction, "view": "conserved", "version": "all",
            "paths": len(all3), "volume_paths": len(all3),
            "all3": len(all3),
            "shared": sum(len(v) for v in shared_all.values()),
        })
        if fig:
            made.append(str(fig.relative_to(be.PROJECT)))
        # Per-module-family pages keep each module readable; the combined
        # pages above remain the overview.
        families = (INPUT_FAMILIES if direction == "input"
                    else OUTPUT_FAMILIES)
        for family, groups in families.items():
            fpm = {
                p: recs for p, recs in path_meta.items()
                if any(((recs[lab]["source"] if direction == "input"
                         else recs[lab]["target"]) in groups)
                       for lab in recs)}
            if not fpm:
                continue
            fholders = {p: set(v) for p, v in fpm.items()}
            fall3 = {p for p, v in fholders.items() if len(v) == 3}
            fshared = defaultdict(set)
            for p, v in fholders.items():
                if len(v) == 2:
                    fshared["+".join(sorted(v))].add(p)
            tag = f"{direction}_{family}"
            for lab in LABELS:
                paths = {p for p in fpm if lab in fpm[p]}
                if not paths:
                    continue
                top3 = select_top3(paths, fpm, None)
                fig = render(direction, f"native_{lab}", "top3", top3,
                             fpm, fall3, fshared, tag=tag, family=family,
                             by_path=by_path,
                             verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
                coverage.append({
                    "direction": direction, "family": family,
                    "view": f"native_{lab}", "version": "top3",
                    "paths": len(top3), "volume_paths": len(paths),
                    "all3": len(fall3),
                    "shared": sum(len(v) for v in fshared.values()),
                })
                if fig:
                    made.append(str(fig.relative_to(be.PROJECT)))
            fshared_paths = set().union(*fshared.values()) if fshared else set()
            if fshared_paths:
                top3 = select_top3(fshared_paths, fpm, fholders)
                fig = render(direction, "shared", "top3", top3,
                             fpm, fall3, fshared, tag=tag, family=family,
                             by_path=by_path,
                             verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
                coverage.append({
                    "direction": direction, "family": family,
                    "view": "shared", "version": "top3",
                    "paths": len(top3), "volume_paths": len(fshared_paths),
                    "all3": len(fall3),
                    "shared": len(fshared_paths),
                })
                if fig:
                    made.append(str(fig.relative_to(be.PROJECT)))
            if fall3:
                fig = render(direction, "conserved", "all", fall3,
                             fpm, fall3, fshared, tag=tag, family=family,
                             by_path=by_path,
                             verbatim=set(INPUT_MODULES) | set(OUTPUT_MODULES))
                coverage.append({
                    "direction": direction, "family": family,
                    "view": "conserved", "version": "all",
                    "paths": len(fall3), "volume_paths": len(fall3),
                    "all3": len(fall3),
                    "shared": len(fshared_paths) if fshared else 0,
                })
                if fig:
                    made.append(str(fig.relative_to(be.PROJECT)))
    pd.DataFrame(coverage).to_csv(TABLES / "4x_coverage.csv", index=False)
    rec = cs.write_record(
        f"{be.PRODUCER}-module-networks",
        {
            "script": "analysis/104_module_networks.py",
            "operation": "module input/output networks",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(ROOT.relative_to(be.PROJECT)),
            "outputs": str(LANE.relative_to(be.PROJECT)),
            "figures": made,
            "coverage": coverage,
        },
        record_md_lines=[
            f"# 104 — module path networks  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** What do the module→clock and clock→module path",
            "sets look like per volume, shared and conserved?",
            "",
            "**Rule.** Top-3 per (source group, target) pair only; shared",
            "and conserved pages carry complete mapped paths. Relays are",
            "canonicalized to male-CNS v1.0; clock and module-group labels",
            "stay fixed. Each direction has five combined views plus",
            "per-family pages.",
            "",
            "**Coverage.** " + "; ".join(
                f"{c['direction']}/{c['view']}/{c['version']} "
                f"{c['paths']} paths"
                for c in coverage),
            "",
            "**Outputs.** `4x_*_{paths,edges,nodes,summary}.csv`,",
            "`4x_coverage.csv`, `4x_group_map.csv` and",
            "`module_{direction}_{view}_{version}_network.html`.",
        ])
    log(f"[104] record: {rec}")
    log("[104] DONE")


if __name__ == "__main__":
    main()
