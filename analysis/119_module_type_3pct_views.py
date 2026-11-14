#!/usr/bin/env python
"""119 — type-level module 3 % top-3 / 5 % all views.

Question
    Build the directional module pages from the 3 % type-level production:
    one node per native type, 3 % = top-3 per (source type, target) pair,
    5 % = all accepted shared paths above 5 %. BANC support is direct edge
    finding. The sleep module is removed (ER5/ER2 -> EB, AstA1 -> other
    peptidergic); EB/FB are input-only.

Inputs
    data/processed/clock_network/clock_net_module_type_paths_3pct_v1/
      production/{input,output_nondesc,output_desc}/<ds>/route_paths_type.csv,
      route_topk_pairs.csv
    data/processed/clock_network/clock_net_module_type_paths_2pct_visceral_v1/
      production/input/male-cns_v1_0/route_paths_type.csv
    data/clock-paths/modules/census/module_scope_all.csv
    DROCAT direct connection fetch for BANC support

Outputs
    data/clock-paths/modules/3pct/
      source_data/<direction>/<ds>_{paths,edges,nodes}.csv
      tables/<direction>/<module>/{full,3pct_top3,5pct_all}_{paths,edges,nodes}.csv
      tables/pair_budget.csv, tables/module_network_summary.csv
      figures/<direction>/<module>-to-clock_{3,2}pct_shared.html
      figures/<direction>/..._5pct_shared.html
      README.md

Rule
    Shared = exact mapped type-level FAFB+MCNS path at 3 %; visceral is
    MCNS-only at 2 %. The 3 % page is pair_rank <= 3; the 5 % page is all
    shared paths with shared_min_ratio_adj > 0.05. No new pathfinding.
"""
import argparse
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

_spec117 = importlib.util.spec_from_file_location(
    "m117", Path(__file__).with_name("117_module_3pct_networks.py"))
m117 = importlib.util.module_from_spec(_spec117)
_spec117.loader.exec_module(m117)
m86, m89, m104, m113 = m117.m86, m117.m89, m117.m104, m117.m113
m115 = m117.m115

ROOT = cs.PROCESSED_RUNS / "clock_net_module_type_paths_3pct_v1"
GROUP_ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_3pct_v1"
VIS_ROOT = cs.PROCESSED_RUNS / "clock_net_module_type_paths_2pct_visceral_v1"
CENSUS = cs.CLOCK_PATHS / "modules" / "census"
LANE = cs.CLOCK_PATHS / "modules" / "3pct"
SRC = LANE / "source_data"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
SECRETORY = {
    "secretory_DILP", "secretory_DH44", "secretory_DMS", "secretory_ITP",
    "secretory_CRZ", "secretory_DH31", "secretory_CAPA",
    "secretory_Hugin", "secretory_NSC_unknown",
}
INPUT_MODULES = {
    "thermo_hygro", "sensory_ascending", "visceral", "dopamine",
    "octopamine_tyramine", "serotonin", "other_peptidergic", "EB", "FB",
} | SECRETORY
OUTPUT_MODULES = {
    "dopamine", "octopamine_tyramine", "serotonin", "other_peptidergic",
    "descending_DNge", "descending_DNpe", "descending_DNg", "descending_DNp",
    "descending_DNd", "descending_DNc", "descending_DN_other",
} | SECRETORY
DIRS = ("input", "output")
THRESHOLD = 0.03
SUMMARY = 0.05
VISCERAL = 0.02


def log(*a):
    print(*a, flush=True)


def group_name(module, label):
    if module == "secretory":
        return f"secretory_{label}"
    if module == "descending":
        return f"descending_{label}"
    return module


def load_catalog():
    cat = pd.read_csv(ROOT / "type_catalog.csv")
    cat["type_label"] = cat["type_label"].astype(str)
    cat = cat.drop_duplicates("type_label").set_index("type_label")
    c = pd.read_csv(CENSUS / "module_scope_all.csv", dtype={"bodyId": str})
    c = c[c["kept"].astype(bool)].copy()
    c["group"] = [group_name(r.module, r.module_label)
                  for r in c.itertuples(index=False)]
    c["type_key"] = c["type_key"].astype(str).str.replace(",", "|",
                                                           regex=False)
    c["type_label"] = c["group"] + "::" + c["type_key"]
    names = {}
    for r in c.itertuples(index=False):
        names.setdefault((r.type_label, r.dataset), set()).add(
            str(r.native_type))
    names = {k: ";".join(sorted(v)) for k, v in names.items()}
    return cat, c, names


def load_frames(direction, mapper, cat, names, root=None, parts=None, labs=None,
                keep_groups=None):
    roots = [ROOT] if root is None else (
        [Path(x) for x in root] if isinstance(root, (list, tuple))
        else [Path(root)])
    parts = (["input"] if direction == "input" else
             ["output_nondesc", "output_desc"]) if parts is None else parts
    nt_map = cs.live_nt_map()
    out = {}
    for lab in (LABELS if labs is None else labs):
        rows = []
        for part in parts:
          for root_i in roots:
            p = root_i / "production" / part / SAFES[lab] / "route_paths_type.csv"
            if not p.is_file():
                cs.fail(f"type-level production missing: {p}")
            d = pd.read_csv(p, dtype={"path": str})
            for r in d.itertuples(index=False):
                toks = [str(t).strip() for t in str(r.path).split("->")]
                source, target = toks[0], toks[-1]
                sg = source.split("::", 1)[0] if "::" in source else None
                tg = target.split("::", 1)[0] if "::" in target else None
                if keep_groups is not None:
                    module = sg if direction == "input" else tg
                    if module not in keep_groups:
                        continue
                weights = json.loads(r.weights) if isinstance(r.weights, str) else []
                ratios = json.loads(r.ratios) if isinstance(r.ratios, str) else []
                adjs = (json.loads(r.ratios_adj)
                        if isinstance(r.ratios_adj, str) else [])
                nts = json.loads(r.nt_types) if isinstance(r.nt_types, str) else []
                rows.append({
                    "dataset": lab, "direction": direction,
                    "path": str(r.path), "native_path": str(r.path),
                    "source": source, "target": target,
                    "source_group": sg, "target_group": tg,
                    "weights": weights, "ratios": ratios, "ratios_adj": adjs,
                    "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
                    "min_ratio_adj": float(r.min_ratio_adj),
                    "min_weight": float(r.min_weight),
                    "length": int(getattr(r, "length", len(toks) - 1)),
                    "clock_sequence": str(getattr(r, "clock_sequence", "") or ""),
                    "intra_clock_edges": int(
                        getattr(r, "intra_clock_edges", 0) or 0),
                })
        frame = pd.DataFrame(rows).sort_values(
            ["path", "min_ratio_adj", "min_weight"],
            ascending=[True, False, False]).drop_duplicates("path")
        out[lab] = frame.reset_index(drop=True)
    return out


def edge_table(df):
    rec = defaultdict(lambda: {"n": 0, "w": 0.0, "r": 0.0, "adj": 0.0,
                               "nt": Counter(), "sg": None, "tg": None})
    for r in df.itertuples(index=False):
        toks = str(r.path).split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["n"] += 1
            x["w"] += float(r.weights[i])
            x["r"] += float(r.ratios[i])
            x["adj"] += (float(r.ratios_adj[i])
                         if r.ratios_adj[i] is not None else 0.0)
            if r.nt_types[i]:
                x["nt"][r.nt_types[i]] += 1
            x["sg"] = e[0].split("::", 1)[0] if "::" in e[0] else None
            x["tg"] = e[1].split("::", 1)[0] if "::" in e[1] else None
    rows = []
    for (a, b), x in sorted(rec.items()):
        rows.append({
            "source": a, "target": b, "n_paths": x["n"],
            "weight": x["w"] / x["n"], "ratio": x["r"] / x["n"],
            "ratio_adj": x["adj"] / x["n"],
            "nt_type": x["nt"].most_common(1)[0][0] if x["nt"] else "unknown",
            "source_group": x["sg"], "target_group": x["tg"],
        })
    return pd.DataFrame(rows)


def source_stores(frames, cat, names, direction):
    for lab, df in frames.items():
        d = SRC / direction
        d.mkdir(parents=True, exist_ok=True)
        pt = df[["path", "native_path", "source", "target", "source_group",
                 "target_group", "length", "min_ratio_adj", "min_weight",
                 "intra_clock_edges", "clock_sequence"]].copy()
        pt.to_csv(d / f"{lab}_paths.csv", index=False)
        et = edge_table(df)
        et.to_csv(d / f"{lab}_edges.csv", index=False)
        nodes = sorted(set(df.source) | set(df.target))
        rows = []
        for n in nodes:
            if "::" in n:
                group, key = n.split("::", 1)
                label = key
            else:
                group, key, label = None, None, n
            names_ds = names.get((n, lab), n) if "::" in n else n
            f = names.get((n, "FAFB"), "") if "::" in n else n
            m = names.get((n, "MCNS"), "") if "::" in n else n
            b = names.get((n, "BANC"), "") if "::" in n else n
            if direction == "input":
                role = ("target" if n in CLOCK else
                        "source" if ("::" in n and n.split("::", 1)[0]
                                     in INPUT_MODULES) else "relay")
            else:
                role = ("source" if n in CLOCK else
                        "target" if ("::" in n and n.split("::", 1)[0]
                                     in OUTPUT_MODULES) else "relay")
            rows.append({
                "node": n, "type_label": n if "::" in n else "",
                "group": group or "", "type_key": key or "", "label": label,
                "name_FAFB": f, "name_MCNS": m, "name_BANC": b,
                "role": role, "in_degree": int((df.target == n).sum()),
                "out_degree": int((df.source == n).sum()),
            })
        pd.DataFrame(rows).to_csv(d / f"{lab}_nodes.csv", index=False)
        log(f"[119] source {direction}/{lab}: {len(pt)} paths / "
            f"{len(et)} edges / {len(rows)} nodes")


def shared_path_table(shared, frames, cat, direction):
    by = {lab: frames[lab].drop_duplicates("path").set_index("path")
          for lab in LABELS}
    psets = {lab: set(frames[lab].path) for lab in LABELS}
    rows = []
    for p in shared:
        toks = p.split("->")
        holders = [lab for lab in ("FAFB", "MCNS") if p in psets[lab]]
        if not holders:
            continue
        vals = {lab: by[lab].loc[p] for lab in holders}
        if direction == "output":
            vals = {lab: (v.iloc[0] if isinstance(v, pd.DataFrame) else v)
                    for lab, v in vals.items()}
        ratios = [float(v.min_ratio_adj) for v in vals.values()]
        weights = [float(v.min_weight) for v in vals.values()]
        source, target = toks[0], toks[-1]
        sg = source.split("::", 1)[0] if "::" in source else None
        tg = target.split("::", 1)[0] if "::" in target else None
        b = by["BANC"].loc[p] if p in psets["BANC"] else None
        b = b.iloc[0] if isinstance(b, pd.DataFrame) else b
        if b is not None:
            holders_b = holders + ["BANC"]
            ratios_b = ratios + [float(b.min_ratio_adj)]
        else:
            holders_b = holders
            ratios_b = ratios
        first = next(iter(vals.values()))
        row = {
            "path": p, "native_path": p, "source": source, "target": target,
            "source_group": sg, "target_group": tg,
            "module": sg if direction == "input" else tg,
            "support_volumes": "+".join(holders),
            "conserved": b is not None and set(holders) >= {"FAFB", "MCNS"},
            "n_hops": len(toks) - 1,
            "intra_clock_edges": int(getattr(first, "intra_clock_edges", 0) or 0),
            "clock_sequence": str(getattr(first, "clock_sequence", "") or ""),
            "mean_min_ratio_adj": sum(ratios) / len(ratios),
            "min_ratio_adj": min(ratios),
            "shared_min_ratio_adj": min(ratios),
            "mean_min_weight": sum(weights) / len(weights),
            "min_weight": min(weights),
            "threshold": THRESHOLD,
            "banc_complete_path": b is not None,
        }
        for lab in LABELS:
            if lab in vals:
                row[f"min_ratio_adj_{lab}"] = float(vals[lab].min_ratio_adj)
                row[f"min_weight_{lab}"] = float(vals[lab].min_weight)
                row[f"native_path_{lab}"] = str(vals[lab].native_path)
            elif lab == "BANC" and b is not None:
                row[f"min_ratio_adj_{lab}"] = float(b.min_ratio_adj)
                row[f"min_weight_{lab}"] = float(b.min_weight)
                row[f"native_path_{lab}"] = str(b.native_path)
            else:
                row[f"min_ratio_adj_{lab}"] = None
                row[f"min_weight_{lab}"] = None
                row[f"native_path_{lab}"] = ""
        rows.append(row)
    out = pd.DataFrame(rows).sort_values(
        ["module", "source", "target", "mean_min_ratio_adj",
         "mean_min_weight", "path"],
        ascending=[True, True, True, False, False, True])
    out["pair_rank"] = out.groupby(
        ["module", "source", "target"]).cumcount() + 1
    out["pair_accepted"] = out.groupby(
        ["module", "source", "target"])["path"].transform("size")
    return out


def type_bodies(mapper, cat, c):
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["bodyId", "type", "nt_type"]).drop_duplicates("bodyId")
    idx["bodyId"] = idx.bodyId.astype(str)
    val = pd.read_csv(cs.BANC_CSV, dtype=str)
    label_col = "type32" if "type32" in val.columns else "settled_type"
    settled = dict(zip(val.bodyId.astype(str), val[label_col]))
    cb = c[c.dataset == "BANC"].copy()
    member = dict(zip(cb.bodyId.astype(str), cb.type_label))
    module_labels = set(c.type_label)
    groups = set(c.group)
    nt_map = cs.live_nt_map()
    cache, mapped = {}, {}
    for native in [str(x) for x in idx.type.dropna().unique()]:
        m, _ = m89.map_type("BANC", native, mapper, cache)
        if m in CLOCK or m in module_labels or m in groups:
            m = f"banc_v888:{native}"
        mapped[native] = m
    idx["canon"] = idx.type.map(
        lambda x: mapped.get(str(x)) if pd.notna(x) else None)
    idx["canon"] = [member.get(b) or x for b, x in zip(idx.bodyId, idx.canon)]
    is_clock = idx.bodyId.isin(settled)
    idx.loc[is_clock, "canon"] = idx.loc[is_clock, "bodyId"].map(settled)
    idx["vis"] = idx["canon"]
    idx["nt"] = idx.nt_type.map(lambda x: m89.normalise_nt(x, nt_map))
    idx["native"] = idx.type.map(lambda x: None if pd.isna(x) else str(x))
    return idx[["bodyId", "native", "canon", "vis", "nt"]]


def direct_tables(edges, bodies, tag, direct_root=None, mapping=None):
    m113.DIRECT_ROOT = (Path(direct_root) if direct_root is not None
                        else ROOT / "banc_direct_finding")
    m113.MAPPING = (Path(mapping) if mapping is not None
                    else GROUP_ROOT / "mappings" / "module_input_mapping.json")
    m113.THRESHOLD = THRESHOLD
    direct = m113.banc_direct_edges_finddirect(
        sorted(edges), {n for e in edges for n in e}, bodies)
    for table in direct:
        for (a, b), rec in table.items():
            rec["target"] = b
    m115.add_banc_metrics(direct, bodies)
    rows = []
    for name, table in (("canonical", direct[0]), ("visual", direct[1])):
        for (a, b), r in table.items():
            rows.append({"tag": tag, "table": name, "source": a,
                         "target": b,
                         **{k: r.get(k) for k in (
                             "banc_direct_weight", "banc_direct_n_edges",
                             "banc_direct_weight_max", "banc_direct_nt",
                             "banc_direct_denom", "banc_direct_ratio",
                             "banc_direct_adj")}})
    return direct, pd.DataFrame(rows)


def make_nodes(edges, names, direction, module, cat, c):
    colors = m86.clock_color_map()
    rows = []
    nodes = sorted(set(edges.source) | set(edges.target))
    for n in nodes:
        if n in CLOCK:
            label = n
            group = family = ""
            f = m = b = n
            color = colors[n]
            role = "source" if direction == "output" else "target"
        elif "::" in n:
            group, key = n.split("::", 1)
            label = key
            fam = cat.loc[n, "family"] if n in cat.index else group
            family = fam
            f = names.get((n, "FAFB"), "")
            m = names.get((n, "MCNS"), "")
            b = names.get((n, "BANC"), "")
            color = m104.GROUP_COLOR.get(group, "#6B7280")
            role = ("source" if direction == "input" and group == module
                    else "target" if direction == "output" and group == module
                    else "relay")
        else:
            inf = names.get(n, {})
            label = n
            group = family = ""
            f = inf.get("FAFB", "")
            m = inf.get("MCNS", "")
            b = inf.get("BANC", "")
            color = m86.RELAY_COLOR
            role = "relay"
        inc = edges[(edges.source == n) | (edges.target == n)]
        nm = names.get(n, {})
        if n in CLOCK:
            dataset_info = json.dumps(
                {"FAFB": n, "MCNS": n, "BANC": n}, sort_keys=True)
        elif "::" in n:
            info = {lab: names.get((n, lab), "") for lab in LABELS}
            info = {k: v for k, v in info.items() if v}
            dataset_info = json.dumps(info, sort_keys=True) if info else ""
        else:
            dataset_info = nm.get("dataset_info", "")
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": label, "type_label": n if "::" in n else "",
            "group": group, "family": family,
            "name_FAFB": f, "name_MCNS": m, "name_BANC": b,
            "dataset_info": dataset_info,
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    return pd.DataFrame(rows)


def render_view(selected, by_path, direct, mapper, direction, module,
                threshold, out_html, note, cat, c, names):
    m86.set_alpha_rules(threshold)
    holders = ("MCNS",) if module == "visceral" and direction == "input" \
        else ("FAFB", "MCNS")
    edges = m117.shared_edges(selected, by_path, direct, holders)
    if edges.empty:
        return None, None
    # relay labels via the shared helper; type nodes override below
    relay_nodes = [n for n in set(edges.source) | set(edges.target)
                   if "::" not in n and n not in CLOCK]
    relay_info = m117.node_names(relay_nodes, by_path, mapper) \
        if relay_nodes else {}
    names_all = dict(names)
    names_all.update({n: v for n, v in relay_info.items()})
    nodes = make_nodes(edges, names_all, direction, module, cat, c)
    labels = m117.edge_labels(edges, holders)
    out_dir = out_html.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"+".join(holders): set(selected)},
         "shared_all": {"+".join(holders): set(selected)},
         "selected_all": set(selected), "selected_fig": set(selected)},
        out_html, "support", base_filename=out_html.stem,
        note_override=note,
        metric_label=("Synapses (MCNS)" if holders == ("MCNS",)
                      else "Synapses (FAFB+MCNS mean)"),
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=out_dir)
    return edges, nodes


def pair_budget():
    rows = []
    for direction in DIRS:
        parts = ["input"] if direction == "input" else \
            ["output_nondesc", "output_desc"]
        for lab in LABELS:
            for part in parts:
                p = ROOT / "production" / part / SAFES[lab] / "route_topk_pairs.csv"
                if not p.is_file():
                    continue
                d = pd.read_csv(p)
                for r in d.itertuples(index=False):
                    topk = int(r.topk)
                    accepted = int(r.accepted)
                    stop = str(getattr(r, "stop_reason", ""))
                    bound = (float(r.bound) if pd.notna(r.bound) else None)
                    capped = (accepted >= topk or stop in m117.BUDGET_STOPS
                              or (stop == "certified" and accepted >= topk))
                    rows.append({
                        "direction": direction, "part": part, "dataset": lab,
                        "source_type": str(r.source_type),
                        "target_type": str(r.target_type),
                        "topk": topk, "accepted": accepted,
                        "certified": bool(r.certified) if pd.notna(r.certified)
                                     else None,
                        "stop_reason": stop,
                        "scope_bound": (float(r.scope_bound)
                                        if pd.notna(r.scope_bound) else None),
                        "weakest_accepted_adj": bound if accepted > 0 else None,
                        "next_bound": (float(r.next_bound)
                                       if pd.notna(r.next_bound) else None),
                        "applied_adj_threshold": (bound if capped and accepted > 0
                                                  else None),
                        "budget_blocked": bool(stop in m117.BUDGET_STOPS
                                               and accepted == 0),
                        "threshold_requested": THRESHOLD,
                    })
    out = pd.DataFrame(rows)
    cut = {}
    for r in out[out.dataset.isin(["FAFB", "MCNS"])].itertuples(index=False):
        if r.applied_adj_threshold is not None:
            key = (r.direction, r.source_type, r.target_type)
            cut[key] = max(cut.get(key, 0.0), float(r.applied_adj_threshold))
    out["shared_applied_adj_threshold"] = [
        cut.get((r.direction, r.source_type, r.target_type))
        if r.dataset in ("FAFB", "MCNS") else None
        for r in out.itertuples(index=False)]
    out["five_pct_complete"] = [
        pd.isna(x) or x <= SUMMARY
        for x in out["shared_applied_adj_threshold"]]
    return out


def annotate_budget(budget, shared_by_direction):
    shared_keys = set()
    for direction, ptab in shared_by_direction.items():
        for r in ptab.itertuples(index=False):
            shared_keys.add((direction, r.source, r.target))
    budget["shared_pair"] = [
        (r.direction, r.source_type, r.target_type) in shared_keys
        for r in budget.itertuples(index=False)]
    cut = {}
    for r in budget[budget.dataset.isin(["FAFB", "MCNS"])].itertuples(index=False):
        key = (r.direction, r.source_type, r.target_type)
        if key in shared_keys and r.applied_adj_threshold is not None and pd.notna(r.applied_adj_threshold):
            cut[key] = max(cut.get(key, 0.0), float(r.applied_adj_threshold))
    budget["shared_applied_adj_threshold"] = [
        cut.get((r.direction, r.source_type, r.target_type))
        if r.shared_pair and r.dataset in ("FAFB", "MCNS") else None
        for r in budget.itertuples(index=False)]
    budget["five_pct_complete"] = [
        (None if not r.shared_pair else
         (pd.isna(r.shared_applied_adj_threshold) or
          r.shared_applied_adj_threshold <= SUMMARY))
        for r in budget.itertuples(index=False)]
    return budget


def page_stem(direction, module, threshold):
    tag = f"{threshold*100:g}pct"
    return (f"{module}-to-clock_{tag}_shared" if direction == "input"
            else f"clock-to-{module}_{tag}_shared")


def view_tag(threshold):
    return f"{threshold*100:g}pct"


def main():
    ap = argparse.ArgumentParser(description="119 type-level 3 % views")
    ap.add_argument("--reuse-direct", action="store_true")
    ap.add_argument("--direction", default="both",
                    choices=["input", "output", "both"])
    args = ap.parse_args()
    log(f"[119] type-level module views — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    mapper = snap.mapper
    cat, c, type_names = load_catalog()
    m86.apply_nt_palette()
    bodies = type_bodies(mapper, cat, c)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)
    budget = pair_budget()
    budget.to_csv(TABLES / "pair_budget.csv", index=False)
    log(f"[119] pair budget rows {len(budget)}; "
        f"cutoffs {int(budget.applied_adj_threshold.notna().sum())}")
    summary = []
    shared_by_direction = {}
    dirs = DIRS if args.direction == "both" else (args.direction,)
    for direction in dirs:
        frames = load_frames(direction, mapper, cat, type_names)
        source_stores(frames, cat, type_names, direction)
        by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
                   for lab in LABELS}
        psets = {lab: set(frames[lab].path) for lab in LABELS}
        shared = sorted(psets["FAFB"] & psets["MCNS"])
        log(f"[119] {direction}: shared type-level {len(shared):,} paths")
        base_edges = {(a, b) for p in shared
                      for a, b in zip(p.split("->"), p.split("->")[1:])}
        vis_paths = []
        vis_by = None
        if direction == "input":
            vp = VIS_ROOT / "production" / "input" / SAFES["MCNS"] / "route_paths_type.csv"
            if vp.is_file():
                vf = load_frames("input", mapper, cat, type_names,
                                 root=VIS_ROOT, parts=["input"],
                                 labs=["MCNS"])["MCNS"]
                vf = vf[(vf.source_group == "visceral")
                        & (vf.min_ratio_adj > VISCERAL)]
                vis_paths = sorted(vf.path)
                vis_by = {"MCNS": vf.drop_duplicates("path").set_index("path")}
                base_edges |= {(a, b) for p in vis_paths
                               for a, b in zip(p.split("->"), p.split("->")[1:])}
        direct, direct_rows = direct_tables(base_edges, bodies, direction)
        out_dir = TABLES / direction
        out_dir.mkdir(parents=True, exist_ok=True)
        direct_rows.to_csv(out_dir / "direct_edges.csv", index=False)
        ptab = shared_path_table(shared, frames, cat, direction)
        shared_by_direction[direction] = ptab
        ptab.to_csv(out_dir / "all_shared_paths.csv", index=False)
        modules = sorted(ptab.module.dropna().unique())
        if direction == "input" and vis_paths:
            modules.append("visceral")
        for module in modules:
            threshold = VISCERAL if module == "visceral" else THRESHOLD
            if module == "visceral":
                # MCNS-only table
                vals = vis_by["MCNS"].loc[vis_paths]
                rows = []
                for p, r in vals.iterrows():
                    toks = p.split("->")
                    rows.append({
                        "path": p, "native_path": p, "source": toks[0],
                        "target": toks[-1], "source_group": "visceral",
                        "target_group": None, "module": "visceral",
                        "support_volumes": "MCNS", "conserved": False,
                        "n_hops": len(toks) - 1,
                        "intra_clock_edges": int(getattr(r, "intra_clock_edges", 0) or 0),
                        "clock_sequence": str(getattr(r, "clock_sequence", "") or ""),
                        "mean_min_ratio_adj": float(r.min_ratio_adj),
                        "min_ratio_adj": float(r.min_ratio_adj),
                        "shared_min_ratio_adj": float(r.min_ratio_adj),
                        "mean_min_weight": float(r.min_weight),
                        "min_weight": float(r.min_weight),
                        "threshold": VISCERAL, "banc_complete_path": False,
                    })
                mtab = pd.DataFrame(rows).sort_values(
                    ["source", "target", "mean_min_ratio_adj",
                     "mean_min_weight", "path"],
                    ascending=[True, True, False, False, True])
                mtab["pair_rank"] = mtab.groupby(["source", "target"]).cumcount() + 1
                mtab["pair_accepted"] = mtab.groupby(
                    ["source", "target"])["path"].transform("size")
                bpath = vis_by
            else:
                mtab = ptab[ptab.module == module].copy()
                bpath = by_path
            if mtab.empty:
                continue
            top3 = mtab[mtab.pair_rank <= 3].copy()
            all5 = mtab[mtab.shared_min_ratio_adj > SUMMARY].copy()
            adir = out_dir / module
            adir.mkdir(parents=True, exist_ok=True)
            mtab.to_csv(adir / "full_paths.csv", index=False)
            stem = page_stem(direction, module, threshold)
            page3 = FIGS / direction / f"{stem}.html"
            e3, n3 = render_view(
                top3.path.tolist(), bpath, direct, mapper, direction, module,
                threshold, page3,
                f"{module} {'-> clock' if direction == 'input' else '<- clock'}"
                f", {threshold*100:g} %: top-3 per pair, {len(top3)} paths. "
                "Solid = BANC direct support; dashed = absent.",
                cat, c, type_names)
            page5 = ""
            e5 = n5 = None
            if not all5.empty:
                page5 = FIGS / direction / f"{stem.replace(f'{threshold*100:g}pct', '5pct')}.html"
                e5, n5 = render_view(
                    all5.path.tolist(), bpath, direct, mapper, direction,
                    module, SUMMARY, page5,
                    f"{module} {'-> clock' if direction == 'input' else '<- clock'}"
                    f", 5 % all paths: {len(all5)} paths (not top-3). "
                    "Solid = BANC direct support; dashed = absent.",
                    cat, c, type_names)
            for tag, frame in (("3pct_top3" if module != "visceral" else "2pct_top3", top3),
                               ("5pct_all", all5)):
                if frame.empty:
                    continue
                tdir = adir / tag
                tdir.mkdir(parents=True, exist_ok=True)
                frame.to_csv(tdir / "paths.csv", index=False)
                if tag.startswith(("3pct", "2pct")):
                    if e3 is not None:
                        # per-view edges/nodes recomputed only for the page
                        ee = m117.shared_edges(
                            frame.path.tolist(), bpath, direct,
                            ("MCNS",) if module == "visceral" else ("FAFB", "MCNS"))
                        ee.to_csv(tdir / "edges.csv", index=False)
                        nn = make_nodes(ee, type_names, direction, module, cat, c)
                        nn.to_csv(tdir / "nodes.csv", index=False)
                else:
                    if e5 is not None:
                        ee = m117.shared_edges(
                            frame.path.tolist(), bpath, direct,
                            ("MCNS",) if module == "visceral" else ("FAFB", "MCNS"))
                        ee.to_csv(tdir / "edges.csv", index=False)
                        nn = make_nodes(ee, type_names, direction, module, cat, c)
                        nn.to_csv(tdir / "nodes.csv", index=False)
            cut = budget[(budget.direction == direction)
                         & (budget.source_type.isin(mtab.source.unique()))
                         & (budget.target_type.isin(mtab.target.unique()))]
            limited = bool((cut.shared_applied_adj_threshold > SUMMARY).any())
            summary.append({
                "direction": direction, "module": module,
                "threshold": threshold,
                "type_labels": mtab.source.nunique() if direction == "input"
                               else mtab.target.nunique(),
                "shared_paths": len(mtab), "top3_paths": len(top3),
                "all5_paths": len(all5),
                "edges_top3": len(e3) if e3 is not None else 0,
                "nodes_top3": len(n3) if n3 is not None else 0,
                "supported_top3": int(e3.banc_direct_support.sum())
                                   if e3 is not None else 0,
                "edges_all5": len(e5) if e5 is not None else 0,
                "nodes_all5": len(n5) if n5 is not None else 0,
                "supported_all5": int(e5.banc_direct_support.sum())
                                  if e5 is not None else 0,
                "five_pct_complete": not limited,
                "cutoff_limited": limited,
                "page": str(page3.relative_to(LANE)) if e3 is not None else "",
                "summary_page": str(Path(page5).relative_to(LANE)) if e5 is not None else "",
            })
            log(f"[119] {direction}/{module}: {len(top3)} top3 / "
                f"{len(all5)} all5; pages {e3 is not None}/{e5 is not None}")
    out = pd.DataFrame(summary).sort_values(["direction", "module"])
    out.to_csv(TABLES / "module_network_summary.csv", index=False)
    budget = annotate_budget(budget, shared_by_direction)
    budget.to_csv(TABLES / "pair_budget.csv", index=False)
    write_readme(out, budget)
    log("[119] summary:\n" + out.to_string(index=False))
    log("[119] DONE")


def write_readme(summary, budget):
    cut = budget[budget.applied_adj_threshold.notna()]
    lines = [
        "# modules 3 % type-level networks", "",
        "Per-module FAFB+MCNS type-level shared pages at the 3 % gate. "
        "Sleep is removed (ER5/ER2 → EB, AstA1 → other_peptidergic); EB/FB "
        "are input-only. The 3 % page is **top-3 per (source type, target) "
        "pair**; the 5 % page is **all accepted shared paths above 5 %**, "
        "not a top-3 subset.", "",
        "## Cutoffs", "",
        f"{len(cut)} pair rows hit top-1000 or a budget. "
        "`five_pct_complete` is null for pairs with no shared path, and "
        "false only for a shared pair whose cutoff exceeds 5 %.",
        "", "## Pages", "",
        "| Direction | Module | Threshold | Type labels | Shared paths | "
        "Top-3 | All >5 % | Page |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in summary.itertuples(index=False):
        lines.append(
            f"| {r.direction} | {r.module} | {r.threshold*100:g} % | "
            f"{r.type_labels} | {r.shared_paths} | {r.top3_paths} | "
            f"{r.all5_paths} | `{r.page}` |")
    lines += ["", "**Sparse output.** Only `secretory_CAPA` has a shared type-level output page: the exact type-level shared match and the inherited output scope leave the other output modules without shared paths. Their per-dataset paths remain in `source_data/` and the tables; no shared page is padded.", ""]
    diag_p = TABLES / "diagnostic_summary.csv"
    if diag_p.is_file():
        d = pd.read_csv(diag_p)
        lines += ["## Diagnostic pages", "",
                  f"{len(d)} single-volume top-3 diagnostic pages cover modules "
                  "without a shared type-level page but with per-dataset paths "
                  "(input `sensory_ascending`; output `descending_DNc` and the "
                  "secretory groups). They are **not** shared pages; see "
                  "`tables/diagnostic_summary.csv` and "
                  "`figures/<direction>/*_3pct_top3_diagnostic.html`.", ""]
    lines += ["## Source data", "",
              "`source_data/<direction>/<ds>_{paths,edges,nodes}.csv` keep "
              "the per-dataset type-level accepted paths, per-hop means and "
              "type nodes. Tables under `tables/<direction>/<module>/` keep "
              "the full, top-3 and all->5 % views.", ""]
    (LANE / "README.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
