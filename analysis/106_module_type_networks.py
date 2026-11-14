#!/usr/bin/env python
"""106 — type-level module networks.

Question
    Draw the type-level module paths: every kept neuron is a cell type
    resolved by the type mapper, grouped and coloured by its module.

Inputs
    data/processed/clock_network/clock_net_module_type_paths_v1/production/
      input/<ds>/route_paths_type.csv
      output_nondesc/<ds>/route_paths_type.csv
      output_desc/<ds>/route_paths_type.csv
    data/processed/clock_network/clock_net_module_type_paths_v1/type_catalog.csv

Outputs
    data/clock-paths/modules/figures/type/{conserved,input,output}/...
    data/clock-paths/modules/tables/5x_*_{paths,edges,nodes,summary}.csv
    records/<date>_type_mapper-module-type-networks/

Rule
    Type labels are `group::canonical_key`; a type node is coloured by its
    module group. Top-3 is per (source type, target type) pair; shared and
    conserved pages use complete mapped paths. Edge alpha follows the
    assigned adjusted-ratio bands. Conserved pages are standalone under
    figures/type/conserved/.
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

ROOT = cs.PROCESSED_RUNS / "clock_net_module_type_paths_v1"
PROD = ROOT / "production"
LANE = cs.CLOCK_PATHS / "modules"
TABLES = LANE / "tables"
FIGS = LANE / "figures" / "type"
CAT = ROOT / "type_catalog.csv"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
DIRS = ("input", "output")
INCLUDE_DESC = True
DESC_ONLY = False
INPUT_FAMILIES = {
    "thermo_hygro", "sensory_ascending", "visceral", "dopamine",
    "octopamine_tyramine", "serotonin", "other_peptidergic",
    "secretory", "sleep",
}
OUTPUT_FAMILIES = {
    "dopamine", "octopamine_tyramine", "serotonin",
    "other_peptidergic", "secretory", "sleep", "descending",
}
GROUP_COLOR = {
    "thermo_hygro": "#08519C", "sensory_ascending": "#006D5B",
    "visceral": "#8C564B", "dopamine": "#A50F15",
    "octopamine_tyramine": "#E6550D", "serotonin": "#3F007D",
    "other_peptidergic": "#2CA02C", "sleep_ER5": "#6BAED6",
    "sleep_ER2": "#9E9AC8", "sleep_AstA1": "#CBC9E2",
    "secretory_DILP": "#238B45", "secretory_DH44": "#41AB5D",
    "secretory_DMS": "#74C476", "secretory_ITP": "#A1D99B",
    "secretory_CRZ": "#C7E9C0", "secretory_DH31": "#006D2C",
    "secretory_CAPA": "#31A354", "secretory_Hugin": "#78C679",
    "secretory_NSC_unknown": "#ADDD8E",
    "descending_DNge": "#E6550D", "descending_DNpe": "#FD8D3C",
    "descending_DNg": "#FDAE6B", "descending_DNp": "#FDD0A2",
    "descending_DNd": "#A63603", "descending_DNc": "#D94801",
    "descending_DN_other": "#F16913",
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


def fig_folder(direction, family, view):
    if view == "conserved":
        return FIGS / "conserved"
    return FIGS / direction / (family or "combined")


def load_catalog():
    d = pd.read_csv(CAT)
    return d, dict(zip(d.type_label, d.group)), dict(zip(d.type_label, d.family))


def canonicalize(lab, toks, mapper, cache, labels):
    out = [toks[0]]
    for t in toks[1:-1]:
        m, _ = m89.map_type(lab, t, mapper, cache)
        if m in CLOCK:
            m = t
        elif m in labels or m in ("R7", "R8"):
            m = f"{lab}:{t}"
        out.append(m)
    out.append(toks[-1])
    return "->".join(out)


def load_volume(direction, lab, mapper, catalog, label_group, label_family):
    paths = []
    if direction == "input":
        paths = [PROD / "input" / SAFES[lab] / "route_paths_type.csv"]
    else:
        if DESC_ONLY:
            paths = [
                PROD / "output_desc" / SAFES[lab] / "route_paths_type.csv"]
        else:
            paths = [
                PROD / "output_nondesc" / SAFES[lab] / "route_paths_type.csv"]
            if INCLUDE_DESC:
                paths.append(
                    PROD / "output_desc" / SAFES[lab] / "route_paths_type.csv")
    rows = []
    cache = {}
    nt_map = cs.live_nt_map()
    for p in paths:
        if not p.is_file():
            cs.fail(f"type-level production missing: {p}")
        d = pd.read_csv(p, dtype={"path": str})
        for r in d.itertuples():
            toks = [str(t).strip() for t in r.path.split("->")]
            if direction == "input":
                if toks[0] not in label_group:
                    cs.fail(f"{lab}: input source {toks[0]!r} not in catalog")
                if toks[-1] not in CLOCK:
                    cs.fail(f"{lab}: input target not clock")
            else:
                if toks[0] not in CLOCK:
                    cs.fail(f"{lab}: output source not clock")
                if toks[-1] not in label_group:
                    cs.fail(f"{lab}: output target {toks[-1]!r} not in catalog")
            mapped = canonicalize(lab, toks, mapper, cache, set(label_group))
            rows.append({
                "dataset": lab, "path": mapped, "native_path": r.path,
                "source": toks[0], "target": toks[-1],
                "source_group": label_group.get(toks[0], "clock"),
                "target_group": label_group.get(toks[-1], "clock"),
                "source_family": label_family.get(toks[0], "clock"),
                "target_family": label_family.get(toks[-1], "clock"),
                "weights": json.loads(r.weights),
                "ratios": json.loads(r.ratios),
                "ratios_adj": json.loads(r.ratios_adj),
                "nt_types": [m89.normalise_nt(x, nt_map)
                             for x in json.loads(r.nt_types)],
                "min_ratio_adj": float(r.min_ratio_adj),
                "min_weight": float(r.min_weight),
            })
    out = pd.DataFrame(rows)
    return (out.sort_values(["path", "min_ratio_adj", "min_weight",
                             "native_path"],
                            ascending=[True, False, False, True])
            .drop_duplicates("path").reset_index(drop=True))


def mean_metric(pm, p, field):
    return (sum(pm[p][lab][field] for lab in pm[p]) / len(pm[p]))


def top3(paths, pm):
    groups = defaultdict(list)
    for p in paths:
        rec = next(iter(pm[p].values()))
        groups[(rec["source"], rec["target"])].append(p)
    chosen = set()
    for g in groups.values():
        chosen.update(sorted(g, key=lambda p: (
            -mean_metric(pm, p, "min_ratio_adj"),
            -mean_metric(pm, p, "min_weight"), p))[:3])
    return chosen


def edges_table(selected, pm, view, all3, shared_all, label_group,
                label_family):
    vals = defaultdict(lambda: defaultdict(list))
    nts = defaultdict(lambda: defaultdict(list))
    edge_paths = defaultdict(set)
    for p in selected:
        toks = p.split("->")
        for lab, rec in pm[p].items():
            for i, e in enumerate(zip(toks, toks[1:])):
                vals[e][lab].append((float(rec["weights"][i]),
                                     float(rec["ratios"][i]),
                                     float(rec["ratios_adj"][i])))
                nt = rec["nt_types"][i]
                if nt:
                    nts[e][lab].append(nt)
                edge_paths[e].add(p)
    rows, labels = [], {}
    shared_paths = set().union(*shared_all.values()) if shared_all else set()
    for e in sorted(vals, key=lambda x: (x[0] != "source", x)):
        allv = [v for lab in vals[e] for v in vals[e][lab]]
        w = sum(v[0] for v in allv) / len(allv)
        r = sum(v[1] for v in allv) / len(allv)
        a = sum(v[2] for v in allv) / len(allv)
        lab_nt = {}
        for lab, xs in nts[e].items():
            if xs:
                lab_nt[lab] = Counter(xs).most_common(1)[0][0]
        votes = Counter(lab_nt.values())
        top = votes.most_common(1)
        cons = top[0][0] if top and top[0][1] >= 2 else None
        if view.startswith("native"):
            cls = ("conserved" if edge_paths[e] <= all3 else
                   "shared" if edge_paths[e] & shared_paths else "unique")
        elif view == "shared":
            cls = "shared"
        else:
            cls = "conserved"
        group = (m86.CONSERVED_GROUP if cls == "conserved" else
                 m86.SHARED_GROUP if cls == "shared" else "Dataset-unique")
        row = {
            "source": e[0], "target": e[1], "weight": w, "ratio": r,
            "ratio_adj": a, "nt_type": cons or "unknown",
            "nt_consensus": cons or "",
            "nt_agreement": f"{top[0][1] if top else 0}/{len(lab_nt)}",
            "nt_votes": "; ".join(f"{lab} {lab_nt.get(lab) or 'no call'}"
                                  for lab in sorted(vals[e])),
            "class": cls, "edge_group": group,
            "line_style": "solid" if cls == "conserved" else "dashed",
            "path_pairs": f"{len(edge_paths[e])} paths",
            "datasets": "+".join(sorted(vals[e])),
            "n_datasets": len(vals[e]),
            "source_group": label_group.get(e[0], "clock" if e[0] in CLOCK
                                            else "relay"),
            "target_group": label_group.get(e[1], "clock" if e[1] in CLOCK
                                            else "relay"),
            "figure_conserved": cls == "conserved",
            "figure_shared": cls == "shared",
        }
        for lab in LABELS:
            xs = vals[e].get(lab)
            if xs:
                row[f"weight_{lab}"] = sum(v[0] for v in xs) / len(xs)
                row[f"ratio_{lab}"] = sum(v[1] for v in xs) / len(xs)
                row[f"adj_{lab}"] = sum(v[2] for v in xs) / len(xs)
                row[f"nt_{lab}"] = lab_nt.get(lab, "")
            else:
                row[f"weight_{lab}"] = None
                row[f"ratio_{lab}"] = None
                row[f"adj_{lab}"] = None
                row[f"nt_{lab}"] = ""
        labels[e] = {
            "Conservation": ("Conserved path" if cls == "conserved"
                             else "Shared-2 path" if cls == "shared"
                             else "Dataset-unique path"),
            "NT": (f"{cons} ({top[0][1]}/{len(lab_nt)})" if cons
                   else f"none ({top[0][1] if top else 0}/{len(lab_nt)})"),
            "NT votes": row["nt_votes"],
            "Synapses": f"{w:g}", "Ratio": f"{r:.5g}",
            "Adj. ratio": f"{a:.5g}",
            "Datasets": row["datasets"],
        }
        rows.append(row)
    return pd.DataFrame(rows), labels


def nodes_table(edges, direction, label_group, label_family):
    rows = []
    clock_colors = m86.clock_color_map()
    for n in sorted(set(edges.source) | set(edges.target)):
        if n in CLOCK:
            role = "target" if direction == "input" else "source"
            color = clock_colors[n]
        elif n in label_group:
            role = "source" if direction == "input" else "target"
            color = GROUP_COLOR.get(label_group[n], "#6B7280")
        else:
            role = "relay"
            color = m86.RELAY_COLOR
        inc = (edges.source == n) | (edges.target == n)
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "figure_conserved": bool((inc & edges.figure_conserved).any()),
            "figure_shared": bool((inc & edges.figure_shared).any()),
        })
    return pd.DataFrame(rows)


def sel_block(selected, all3, shared_all):
    ec, nodes = {}, set()
    for p in selected:
        toks = p.split("->")
        k = "conserved" if p in all3 else "shared"
        for e in zip(toks, toks[1:]):
            ec[e] = k
            nodes.update(e)
    return {
        "all3": set(all3),
        "shared_all": {k: set(v) for k, v in shared_all.items()},
        "shared_fig": {k: set(v) for k, v in shared_all.items()},
        "selected_all": set(selected), "selected_fig": set(selected),
        "path_class": {p: ("conserved" if p in all3 else "shared")
                       for p in selected},
        "full": {"edge_class": ec, "nodes": nodes},
        "figure": {"edge_class": ec, "nodes": nodes},
    }


def render(direction, view, version, selected, pm, all3, shared_all,
           label_group, label_family, tag=None, family=None, by_path=None,
           type_labels=None):
    edges, labels = edges_table(selected, pm, view, all3, shared_all,
                                label_group, label_family)
    edges = m86.add_adj_alpha(edges)
    if edges.empty:
        return None
    nodes = nodes_table(edges, direction, label_group, label_family)
    labels_map = dict(type_labels or {})
    info = {}
    if by_path and view in ("shared", "conserved"):
        snap = m89.get_mapper_snapshot()
        if snap.loaded:
            relay_nodes = [n for n in nodes.node
                           if n not in labels_map and n not in CLOCK]
            rlabels, info = m89.display_node_names(
                relay_nodes, by_path, snap.mapper,
                verbatim=set(labels_map))
            labels_map.update(rlabels)
    nodes["label"] = [labels_map.get(n, display_name(n))
                      for n in nodes.node]
    nodes["dataset_info"] = [
        json.dumps(info[n], ensure_ascii=False, sort_keys=True)
        if n in info else "" for n in nodes.node]
    sel = sel_block(selected, all3, shared_all)
    tag = tag or direction
    out = fig_folder(direction, family, view)
    out.mkdir(parents=True, exist_ok=True)
    fig = out / f"types_{tag}_{view}_{version}_network.html"
    old = cs.PATH_FIGURES
    cs.PATH_FIGURES = out
    try:
        m86.render_network(
            edges, nodes, labels, sel, fig,
            "dataset" if view.startswith("native") else view,
            base_filename=f"types_{tag}_{view}_{version}",
            note_override=(
                f"Type-level {direction} module network, {view}/{version}. "
                "Every module neuron is labelled by its type-mapper-"
                "resolved type; colour groups the type by module. Top-3 is "
                "per (source type, target type) pair. Edge opacity follows "
                "the adjusted-ratio bands."),
            metric_label="Synapses (mean over holders)",
            unknown_nt_label="No NT consensus",
            network_layout="cose-bilkent", layout_randomize=True,
            group_colors=None,
            node_labels={r.node: r.label for r in nodes.itertuples()})
    finally:
        cs.PATH_FIGURES = old
    base = f"5x_{tag}_{view}_{version}"
    out_rows = []
    for p in sorted(selected):
        holders = sorted(pm[p])
        out_rows.append({
            "path": p,
            "class": ("conserved" if len(holders) == 3 else
                      "shared" if len(holders) == 2 else "unique"),
            "datasets": "+".join(holders), "n_datasets": len(holders),
            "source": p.split("->")[0], "target": p.split("->")[-1],
            "source_group": pm[p][holders[0]]["source_group"],
            "target_group": pm[p][holders[0]]["target_group"],
            "hops": p.count("->"),
            "min_ratio_adj": mean_metric(pm, p, "min_ratio_adj"),
            "min_weight": mean_metric(pm, p, "min_weight"),
        })
    pd.DataFrame(out_rows).to_csv(TABLES / f"{base}_paths.csv", index=False)
    edges.to_csv(TABLES / f"{base}_edges.csv", index=False)
    nodes.to_csv(TABLES / f"{base}_nodes.csv", index=False)
    pd.DataFrame([
        ("direction", direction), ("view", view), ("version", version),
        ("paths", len(selected)), ("edges", len(edges)),
        ("nodes", len(nodes)),
        ("conserved_paths", len(set(selected) & all3)),
        ("clock_nodes", len((set(edges.source) | set(edges.target))
                            & CLOCK)),
        ("drocat_head", be.provenance()["drocat_sha"]),
    ], columns=["metric", "value"]).to_csv(
        TABLES / f"{base}_summary.csv", index=False)
    return fig


def main():
    global DIRS
    import argparse
    ap = argparse.ArgumentParser(description="106 type-level networks")
    ap.add_argument("--direction", default="both",
                    choices=["input", "output", "both"])
    ap.add_argument("--no-desc", action="store_true",
                    help="output pages from the non-descending production "
                         "only (the descending run is separate)")
    ap.add_argument("--desc-only", action="store_true",
                    help="draw only the descending type targets into the "
                         "descending subfolder; keeps the non-desc output "
                         "tables separate")
    args = ap.parse_args()
    global INCLUDE_DESC, DESC_ONLY
    INCLUDE_DESC = not bool(args.no_desc)
    DESC_ONLY = bool(args.desc_only)
    DIRS = (("input", "output") if args.direction == "both"
            else (args.direction,))
    m86.apply_nt_palette()
    log(f"[106] type-level networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    catalog, label_group, label_family = load_catalog()
    coverage, made = [], []
    for direction in DIRS:
        frames = {lab: load_volume(direction, lab, snap.mapper, catalog,
                                   label_group, label_family)
                  for lab in LABELS}
        by_path = {lab: d.set_index("path") for lab, d in frames.items()}
        type_labels = {t: t.split("::", 1)[1] for t in label_group}
        tag_direction = ("output_desc" if DESC_ONLY else
                         "output_nondesc" if direction == "output"
                         else direction)
        families = ({"descending"} if DESC_ONLY else
                    INPUT_FAMILIES if direction == "input"
                    else OUTPUT_FAMILIES)
        pm = {}
        for lab, d in frames.items():
            for r in d.itertuples():
                pm.setdefault(r.path, {})[lab] = {
                    "source": r.source, "target": r.target,
                    "source_group": r.source_group,
                    "target_group": r.target_group,
                    "source_family": r.source_family,
                    "target_family": r.target_family,
                    "weights": r.weights, "ratios": r.ratios,
                    "ratios_adj": r.ratios_adj, "nt_types": r.nt_types,
                    "min_ratio_adj": r.min_ratio_adj,
                    "min_weight": r.min_weight,
                }
        all3 = {p for p, v in pm.items() if len(v) == 3}
        shared = defaultdict(set)
        for p, v in pm.items():
            if len(v) == 2:
                shared["+".join(sorted(v))].add(p)
        for lab in LABELS:
            paths = set(frames[lab].path)
            chosen = top3(paths, pm)
            fig = render(direction, f"native_{lab}", "top3", chosen, pm,
                         all3, shared, label_group, label_family,
                         tag=tag_direction,
                         family=("descending" if DESC_ONLY else None),
                         by_path=by_path, type_labels=type_labels)
            coverage.append({"direction": tag_direction,
                             "view": f"native_{lab}", "version": "top3",
                             "paths": len(chosen),
                             "volume_paths": len(paths),
                             "conserved": len(all3),
                             "shared": sum(len(v) for v in shared.values())})
            if fig: made.append(str(fig.relative_to(be.PROJECT)))
        sp = set().union(*shared.values()) if shared else set()
        st = top3(sp, pm) if sp else set()
        fig = render(direction, "shared", "top3", st, pm, all3, shared,
                     label_group, label_family, tag=tag_direction,
                     family=("descending" if DESC_ONLY else None),
                     by_path=by_path, type_labels=type_labels)
        coverage.append({"direction": tag_direction, "view": "shared",
                         "version": "top3", "paths": len(st),
                         "volume_paths": len(sp), "conserved": len(all3),
                         "shared": len(sp)})
        if fig: made.append(str(fig.relative_to(be.PROJECT)))
        fig = render(direction, "conserved", "all", all3, pm, all3, shared,
                     label_group, label_family, tag=tag_direction,
                     family=("descending" if DESC_ONLY else None),
                     by_path=by_path, type_labels=type_labels)
        coverage.append({"direction": tag_direction, "view": "conserved",
                         "version": "all", "paths": len(all3),
                         "volume_paths": len(all3),
                         "conserved": len(all3), "shared": len(sp)})
        if fig: made.append(str(fig.relative_to(be.PROJECT)))
        # per family
        for family in families:
            key = "source_family" if direction == "input" else "target_family"
            fpm = {p: recs for p, recs in pm.items()
                   if any(recs[lab][key] == family for lab in recs)}
            if not fpm:
                continue
            fa = {p for p, v in fpm.items() if len(v) == 3}
            fs = defaultdict(set)
            for p, v in fpm.items():
                if len(v) == 2:
                    fs["+".join(sorted(v))].add(p)
            tag = (f"{direction}_{family}" if direction == "input"
                   else f"{tag_direction}_{family}")
            for lab in LABELS:
                paths = {p for p in fpm if lab in fpm[p]}
                if not paths:
                    continue
                ch = top3(paths, fpm)
                fig = render(direction, f"native_{lab}", "top3", ch, fpm,
                             fa, fs, label_group, label_family,
                             tag=tag, family=family, by_path=by_path,
                             type_labels=type_labels)
                coverage.append({"direction": tag_direction, "family": family,
                                 "view": f"native_{lab}",
                                 "version": "top3", "paths": len(ch),
                                 "volume_paths": len(paths),
                                 "conserved": len(fa),
                                 "shared": sum(len(v) for v in fs.values())})
                if fig: made.append(str(fig.relative_to(be.PROJECT)))
            fsp = set().union(*fs.values()) if fs else set()
            if fsp:
                ch = top3(fsp, fpm)
                fig = render(direction, "shared", "top3", ch, fpm, fa, fs,
                             label_group, label_family, tag=tag,
                             family=family, by_path=by_path,
                             type_labels=type_labels)
                coverage.append({"direction": tag_direction, "family": family,
                                 "view": "shared", "version": "top3",
                                 "paths": len(ch), "volume_paths": len(fsp),
                                 "conserved": len(fa), "shared": len(fsp)})
                if fig: made.append(str(fig.relative_to(be.PROJECT)))
            if fa:
                fig = render(direction, "conserved", "all", fa, fpm, fa, fs,
                             label_group, label_family, tag=tag,
                             family=family, by_path=by_path,
                             type_labels=type_labels)
                coverage.append({"direction": tag_direction, "family": family,
                                 "view": "conserved", "version": "all",
                                 "paths": len(fa), "volume_paths": len(fa),
                                 "conserved": len(fa),
                                 "shared": len(fsp) if fs else 0})
                if fig: made.append(str(fig.relative_to(be.PROJECT)))
    cov = pd.DataFrame(coverage)
    cov.to_csv(TABLES / f"5x_coverage_{tag_direction}.csv", index=False)
    parts = [pd.read_csv(p) for p in
             sorted(TABLES.glob("5x_coverage_*.csv"))]
    pd.concat(parts, ignore_index=True).to_csv(
        TABLES / "5x_coverage.csv", index=False)
    rec = cs.write_record(
        f"{be.PRODUCER}-module-type-networks",
        {"script": "analysis/106_module_type_networks.py",
         "operation": "type-level module networks",
         "drocat_head": be.provenance()["drocat_sha"],
         "inputs": str(ROOT.relative_to(be.PROJECT)),
         "outputs": str(FIGS.relative_to(be.PROJECT)),
         "figures": made, "coverage": coverage},
        record_md_lines=[
            f"# 106 — type-level module networks  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Draw every module neuron as its type-mapper-",
            "resolved cell type, grouped and coloured by module.",
            "",
            "**Rule.** Type label = `<module group>::<canonical key>`.",
            "Top-3 per (source type, target type) pair; shared/conserved",
            "pages use complete mapped paths. Edge alpha follows the",
            "adjusted-ratio bands. Conserved pages are standalone under",
            "`figures/type/conserved/`.",
            "",
            "**Outputs.** `5x_*_{paths,edges,nodes,summary}.csv`,",
            "`5x_coverage.csv`, and the type-level pages.",
        ])
    log(f"[106] record: {rec}")
    log("[106] DONE")


if __name__ == "__main__":
    main()
