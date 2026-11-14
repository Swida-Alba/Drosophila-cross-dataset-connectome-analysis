#!/usr/bin/env python
"""117 — per-module 3 % shared networks, direct BANC support, 5 % summaries.

Question
    Render each module's FAFB+MCNS shared 3 % input/output network with BANC
    direct edge support, plus its 5 % summary, and store the per-module path,
    edge and node tables under the new criteria.

Inputs
    data/processed/clock_network/clock_net_module_paths_3pct_v1/production/
      <direction>/<ds>/route_paths_type.csv, route_topk_pairs.csv (103 at 3 %)
    data/processed/clock_network/clock_net_module_paths_v1/production/input/
      male-cns_v1_0/route_paths_type.csv (visceral 2 % exception only)
    mappings/module_input_mapping.json (BANC module bodyIds)
    DROCAT direct connection fetch for BANC support

Outputs
    data/clock-paths/modules/3pct/
      source_data/                                 (116)
      tables/<direction>/<module>_{paths,edges,nodes}.csv
      tables/<direction>/5pct/<module>_{paths,edges,nodes}.csv
      tables/<direction>/<module>_summary.csv
      tables/pair_budget.csv
      tables/module_network_summary.csv
      figures/<direction>/<module>-to-clock_3pct_shared.html
      figures/<direction>/<module>-to-clock_5pct_shared.html
      README.md

Rule
    Shared = exact mapped FAFB+MCNS path at >3 %; topology is the union of
    complete shared paths. BANC support is direct edge finding at >=3
    synapses; only that direct view is drawn (solid supported, dashed
    absent). Visceral has no FAFB: it is MCNS-only at >2 %, with the same
    direct support. Edges carry per-dataset weight/ratio/adj and the BANC
    direct metrics; relay labels are MCNS name newline (FAFB name) only when
    they differ. The 5 % summary filters the stored 3 % paths; no pathfinding.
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

_spec104 = importlib.util.spec_from_file_location(
    "m104", Path(__file__).with_name("104_module_networks.py"))
m104 = importlib.util.module_from_spec(_spec104)
_spec104.loader.exec_module(m104)
_spec113 = importlib.util.spec_from_file_location(
    "m113", Path(__file__).with_name("113_photo_2pct_three_banc_support_networks.py"))
m113 = importlib.util.module_from_spec(_spec113)
_spec113.loader.exec_module(m113)
_spec115 = importlib.util.spec_from_file_location(
    "m115", Path(__file__).with_name("115_photo_3pct_production.py"))
m115 = importlib.util.module_from_spec(_spec115)
_spec115.loader.exec_module(m115)
m89, m86 = m113.m89, m113.m86

ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_3pct_v1"
PROD = ROOT / "production"
MAPPINGS = ROOT / "mappings"
OLD_ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_v1"
OLD_PROD = OLD_ROOT / "production"
LANE = cs.CLOCK_PATHS / "modules" / "3pct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
SRC = LANE / "source_data"
THRESHOLD = 0.03
SUMMARY = 0.05
VISCERAL = 0.02
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
MODULES = m104.INPUT_MODULES | m104.OUTPUT_MODULES
DIRS = ("input", "output")
BUDGET_STOPS = {
    "expansion_cap", "candidate_cap", "time_budget", "validation_cap",
    "walk_cap", "global_walk_cap",
}


def log(*a):
    print(*a, flush=True)


def module_threshold(direction, module):
    return VISCERAL if (direction == "input" and module == "visceral") \
        else THRESHOLD


def page_stem(direction, module):
    thr = f"{module_threshold(direction, module) * 100:g}pct"
    return (f"{module}-to-clock_{thr}_shared" if direction == "input"
            else f"clock-to-{module}_{thr}_shared")


def summary_stem(direction, module):
    return page_stem(direction, module).replace("_3pct_", "_5pct_") \
        .replace("_2pct_", "_5pct_")


def module_of(direction, path):
    return path.split("->")[0] if direction == "input" \
        else path.split("->")[-1]


def load_volume(direction, lab, mapper, root=PROD):
    old = m104.PROD
    m104.PROD = root
    try:
        return m104.load_volume(direction, lab, mapper)
    finally:
        m104.PROD = old


# --------------------------------------------------------------------------- #
# BANC direct finding with module-group labels
# --------------------------------------------------------------------------- #
def module_members():
    """BANC bodyId -> module group, from the 26-group census mapping."""
    payload = json.loads((MAPPINGS / "module_input_mapping.json").read_text())
    sm = payload["source_mapping"]
    out = {}
    for group, ids in zip(sm["custom_label"], sm["banc_v888"]):
        for body in ids:
            out[str(body)] = group
    return out


def module_bodies(mapper):
    """bodyId -> canonical/visual label, NT for every BANC neuron.

    Module members take their group label; validated clock bodyIds take their
    settled clock label; any other neuron whose native type maps to a clock or
    module label stays dataset-local so a relay can never become a source or a
    clock type.
    """
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["bodyId", "type", "nt_type"]).drop_duplicates("bodyId")
    idx["bodyId"] = idx.bodyId.astype(str)
    val = pd.read_csv(cs.BANC_CSV, dtype=str)
    settled = dict(zip(val.bodyId.astype(str), val.settled_type))
    members = module_members()
    nt_map = cs.live_nt_map()
    cache, mapped = {}, {}
    for native in [str(x) for x in idx.type.dropna().unique()]:
        m, _ = m89.map_type("BANC", native, mapper, cache)
        if m in CLOCK or m in MODULES:
            m = f"banc_v888:{native}"
        mapped[native] = m
    idx["canon"] = idx.type.map(
        lambda x: mapped.get(str(x)) if pd.notna(x) else None)
    idx["canon"] = [members.get(b) or c
                    for b, c in zip(idx.bodyId, idx.canon)]
    is_clock = idx.bodyId.isin(settled)
    idx.loc[is_clock, "canon"] = idx.loc[is_clock, "bodyId"].map(settled)
    idx["vis"] = idx["canon"]
    idx["nt"] = idx.nt_type.map(lambda x: m89.normalise_nt(x, nt_map))
    idx["native"] = idx.type.map(
        lambda x: None if pd.isna(x) else str(x))
    return idx[["bodyId", "native", "canon", "vis", "nt"]]


def direct_tables(edges, bodies, direction):
    m113.DIRECT_ROOT = ROOT / "banc_direct_finding"
    m113.MAPPING = MAPPINGS / "module_input_mapping.json"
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
            rows.append({"direction": direction, "table": name,
                         "source": a, "target": b,
                         **{k: r.get(k) for k in (
                             "banc_direct_weight", "banc_direct_n_edges",
                             "banc_direct_weight_max", "banc_direct_nt",
                             "banc_direct_denom", "banc_direct_ratio",
                             "banc_direct_adj")}})
    return direct, pd.DataFrame(rows)


def direct_from_csv(direction):
    """Rebuild the direct tables from a saved per-direction table (redraw)."""
    p = TABLES / direction / "direct_edges.csv"
    if not p.is_file():
        cs.fail(f"direct table for redraw missing: {p}")
    d = pd.read_csv(p)
    out = {}
    for name in ("canonical", "visual"):
        x = d[d.table == name]
        table = {}
        for r in x.itertuples(index=False):
            rec = r._asdict()
            for key in ("direction", "table", "source", "target"):
                rec.pop(key, None)
            table[(r.source, r.target)] = rec
        out[name] = table
    return out["canonical"], out["visual"]


# --------------------------------------------------------------------------- #
# Path and edge tables
# --------------------------------------------------------------------------- #
def row_at(by_path, lab, path):
    r = by_path[lab].loc[path]
    return r.iloc[0] if isinstance(r, pd.DataFrame) else r


def path_table(selected, by_path, holders, threshold):
    rows = []
    for p in selected:
        toks = p.split("->")
        extra = (["BANC"] if "BANC" in by_path
                 and p in by_path["BANC"].index else [])
        vals = {lab: row_at(by_path, lab, p)
                for lab in list(holders) + extra}
        ratios = [float(vals[lab].min_ratio_adj) for lab in holders]
        weights = [float(vals[lab].min_weight) for lab in holders]
        row = {
            "path": p, "source": toks[0], "target": toks[-1],
            "n_hops": len(toks) - 1,
            "intra_clock_edges": int(getattr(
                next(iter(vals.values())), "intra_clock_edges", 0) or 0),
            "clock_sequence": str(getattr(
                next(iter(vals.values())), "clock_sequence", "") or ""),
            "mean_min_ratio_adj": sum(ratios) / len(ratios),
            "min_ratio_adj": min(ratios),
            "shared_min_ratio_adj": (min(ratios) if len(ratios) > 1
                                     else ratios[0]),
            "mean_min_weight": sum(weights) / len(weights),
            "min_weight": min(weights),
            "native_path": str(vals[holders[0]].native_path),
            "threshold": threshold,
            "support_volumes": "+".join(holders),
        }
        for lab in LABELS:
            row[f"min_ratio_adj_{lab}"] = (
                float(vals[lab].min_ratio_adj) if lab in vals else None)
            row[f"min_weight_{lab}"] = (
                float(vals[lab].min_weight) if lab in vals else None)
            row[f"native_path_{lab}"] = (
                str(vals[lab].native_path) if lab in vals else "")
        rows.append(row)
    df = pd.DataFrame(rows).sort_values(
        ["source", "target", "mean_min_ratio_adj", "mean_min_weight", "path"],
        ascending=[True, True, False, False, True])
    df["pair_rank"] = df.groupby(["source", "target"]).cumcount() + 1
    df["pair_accepted"] = df.groupby(
        ["source", "target"])["path"].transform("size")
    return df


def shared_edges(selected, by_path, direct, holders):
    rec = defaultdict(lambda: {
        "paths": set(), "lab": defaultdict(
            lambda: {"w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()})})
    for p in selected:
        toks = p.split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["paths"].add(p)
            for lab in holders:
                r = by_path[lab].loc[p]
                r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
                z = x["lab"][lab]
                z["w"] += float(r.weights[i])
                z["r"] += float(r.ratios[i])
                z["adj"] += (float(r.ratios_adj[i])
                             if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    z["nt"][r.nt_types[i]] += 1
    canon, vis = direct
    rows = []
    for e, x in sorted(rec.items()):
        d = (vis.get(e) if e[0] in m113.VISUAL_LABELS else canon.get(e))
        votes = {lab: (x["lab"][lab]["nt"].most_common(1)[0][0]
                       if x["lab"][lab]["nt"] else None) for lab in holders}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = (top[0][0] if top and
                     (top[0][1] >= 2 or len(holders) == 1) else None)
        n = len(x["paths"])
        row = {
            "source": e[0], "target": e[1],
            "weight": sum(x["lab"][lab]["w"] / n for lab in holders) / len(holders),
            "ratio": sum(x["lab"][lab]["r"] / n for lab in holders) / len(holders),
            "ratio_adj": sum(x["lab"][lab]["adj"] / n for lab in holders) / len(holders),
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1]}/{len(holders)}" if consensus else
                            f"0/{len(holders)}",
            "nt_votes": "; ".join(f"{lab} {votes[lab] or 'no call'}"
                                  for lab in holders),
            "n_shared_paths": n,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": bool(d is not None),
            "banc_direct_weight": (float(d["banc_direct_weight"]) if d else None),
            "banc_direct_n_edges": (int(d["banc_direct_n_edges"]) if d else None),
            "banc_direct_weight_max": (float(d["banc_direct_weight_max"])
                                       if d else None),
            "banc_direct_nt": (d.get("banc_direct_nt") if d else None),
            "banc_direct_denom": (d.get("banc_direct_denom") if d else None),
            "banc_direct_ratio": (d.get("banc_direct_ratio") if d else None),
            "banc_direct_adj": (d.get("banc_direct_adj") if d else None),
        }
        for lab in LABELS:
            z = x["lab"][lab] if lab in holders else None
            row[f"weight_{lab}"] = z["w"] / n if z else None
            row[f"ratio_{lab}"] = z["r"] / n if z else None
            row[f"adj_{lab}"] = z["adj"] / n if z else None
            row[f"nt_{lab}"] = (votes.get(lab) or "") if z else ""
        rows.append(row)
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def node_names(nodes, by_path, mapper):
    labels, info = m89.display_node_names(
        nodes, by_path, mapper, verbatim=CLOCK | MODULES)
    present = {lab: {t for p in frame.index for t in str(p).split("->")}
               for lab, frame in by_path.items()}
    out = {}
    for n in nodes:
        inf = info.get(n, {})

        def pick(lab):
            return inf.get(lab) or (n if n in present.get(lab, set()) else "")
        fafb, mcns, banc = pick("FAFB"), pick("MCNS"), pick("BANC")
        if n in CLOCK or n in MODULES:
            label = n
        elif mcns:
            label = mcns + (f"\n({fafb})" if fafb and fafb != mcns else "")
        else:
            label = fafb or n
        out[n] = {"label": label, "name_FAFB": fafb, "name_MCNS": mcns,
                  "name_BANC": banc,
                  "dataset_info": json.dumps(inf, sort_keys=True) if inf else ""}
    return out


def make_nodes(edges, names, direction):
    colors = m86.clock_color_map()
    rows = []
    nodes = sorted(set(edges.source) | set(edges.target))
    for n in nodes:
        if direction == "input":
            role = ("source" if n in m104.INPUT_MODULES
                    else "target" if n in CLOCK else "relay")
        else:
            role = ("source" if n in CLOCK
                    else "target" if n in m104.OUTPUT_MODULES else "relay")
        if role == "relay":
            color = m86.RELAY_COLOR
        elif n in CLOCK:
            color = colors[n]
        else:
            color = m104.GROUP_COLOR.get(n, "#6B7280")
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


def edge_labels(edges, holders):
    out = {}
    for r in edges.itertuples(index=False):
        rec = {}
        for lab in ("FAFB", "MCNS"):
            w = getattr(r, f"weight_{lab}")
            ratio = getattr(r, f"ratio_{lab}")
            adj = getattr(r, f"adj_{lab}")
            rec[lab] = (f"{w:g} wt / {ratio:.5g} ratio / {adj:.5g} adj"
                        if pd.notna(w) else "absent")
        rec["BANC direct"] = (
            f"{r.banc_direct_weight:g} wt / {r.banc_direct_ratio:.5g} ratio / "
            f"{r.banc_direct_adj:.5g} adj"
            if (pd.notna(r.banc_direct_weight)
                and pd.notna(r.banc_direct_ratio)) else "absent")
        rec["NT"] = r.nt_votes
        rec["Shared paths"] = int(r.n_shared_paths)
        out[(r.source, r.target)] = rec
    return out


def render_view(selected, by_path, direct, mapper, direction, module,
                threshold, out_html, note):
    holders = ("MCNS",) if module == "visceral" and direction == "input" \
        else ("FAFB", "MCNS")
    edges = shared_edges(selected, by_path, direct, holders)
    if edges.empty:
        return None, None
    nodes_all = set(edges.source) | set(edges.target)
    names = node_names(nodes_all, by_path, mapper)
    nodes = make_nodes(edges, names, direction)
    labels = edge_labels(edges, ("FAFB", "MCNS"))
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
        for lab in LABELS:
            p = PROD / direction / SAFES[lab] / "route_topk_pairs.csv"
            if not p.is_file():
                continue
            d = pd.read_csv(p)
            for r in d.itertuples(index=False):
                topk = int(r.topk)
                accepted = int(r.accepted)
                stop = str(getattr(r, "stop_reason", ""))
                bound = (float(r.bound) if hasattr(r, "bound")
                         and pd.notna(r.bound) else None)
                capped = (accepted >= topk or stop in BUDGET_STOPS
                          or (stop == "certified" and accepted >= topk))
                rows.append({
                    "direction": direction, "dataset": lab,
                    "source_type": str(r.source_type),
                    "target_type": str(r.target_type),
                    "topk": topk, "accepted": accepted,
                    "certified": bool(r.certified) if hasattr(r, "certified")
                                 and pd.notna(r.certified) else None,
                    "stop_reason": stop,
                    "scope_bound": (float(r.scope_bound)
                                    if hasattr(r, "scope_bound")
                                    and pd.notna(r.scope_bound) else None),
                    "weakest_accepted_adj": bound if accepted > 0 else None,
                    "next_bound": (float(r.next_bound)
                                   if hasattr(r, "next_bound")
                                   and pd.notna(r.next_bound) else None),
                    "applied_adj_threshold": (bound if capped and accepted > 0
                                              else None),
                    "budget_blocked": bool(stop in BUDGET_STOPS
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
    # Visceral has no FAFB; its 2 % set is the old 1 % MCNS production
    # filtered down. A pair whose old top-1000 bound is already below 2 %
    # cannot be capped at 2 %, so its 2 % set is complete.
    old_p = OLD_PROD / "input" / "male-cns_v1_0" / "route_topk_pairs.csv"
    if old_p.is_file():
        old = pd.read_csv(old_p)
        for r in old[old.source_type == "visceral"].itertuples(index=False):
            bound = (float(r.bound) if pd.notna(r.bound) else None)
            capped = int(r.accepted) >= int(r.topk)
            out.loc[len(out)] = {
                "direction": "input", "dataset": "MCNS",
                "source_type": "visceral", "target_type": str(r.target_type),
                "topk": int(r.topk), "accepted": int(r.accepted),
                "certified": bool(r.certified) if pd.notna(r.certified)
                             else None,
                "stop_reason": str(r.stop_reason),
                "scope_bound": (float(r.scope_bound)
                                if pd.notna(r.scope_bound) else None),
                "weakest_accepted_adj": bound, "next_bound": None,
                "applied_adj_threshold": (
                    bound if capped and bound is not None
                    and bound > VISCERAL else None),
                "budget_blocked": False, "threshold_requested": VISCERAL,
                "shared_applied_adj_threshold": None,
            }
    return out


def write_readme(summary, budget):
    cut = budget[budget.applied_adj_threshold.notna()]
    lines = [
        "# modules 3 % shared networks", "",
        "> **Pre-change (2026-10-26).** These pages merge each module into one",
        "> source/target node and use the old 18/21-group, all-accepted",
        "> selection. The current rules require one node per",
        "> type-mapper-resolved native type, a type-level production, the",
        "> directional input/output sets restored, the sleep module removed",
        "> (ER5/ER2 → EB, AstA1 → other_peptidergic), EB/FB input-only at",
        "> precedence 0, 3 % top-3 per pair and 5 % all accepted paths. The",
        "> rerun is pending. See",
        "> [`CRITERIA.md`](../CRITERIA.md#type-level-endpoints-2026-10-26).",
        "",
        "Per-module FAFB+MCNS shared pages at the exact realized "
        "`min_ratio_adj > 3 %` gate, with BANC direct edge finding at "
        ">=3 synapses (solid = supported, dashed = absent). The 5 % pages "
        "filter the stored 3 % paths; no pathfinding was rerun.", "",
        "**Visceral** is the sole exception: MCNS-only `SNxx17` at exact "
        "`> 2 %`, with the same BANC direct support; no FAFB page.", "",
        "## Cutoffs", "",
        (f"{len(cut)} pair rows hit top-1000 or a budget; their "
         "`applied_adj_threshold` is the weakest accepted realized adjusted "
         "ratio. Shared `shared_applied_adj_threshold` = the maximum of the "
         "FAFB/MCNS cutoffs. See `tables/pair_budget.csv`."
         if len(cut) else
         "No pair hit top-1000 or another budget in any volume; "
         "`applied_adj_threshold` is blank throughout "
         "(`tables/pair_budget.csv`)."),
        "",
        "By direction: "
        + (", ".join(
            f"{d} {len(g)} pairs {g.applied_adj_threshold.min()*100:.3f}–"
            f"{g.applied_adj_threshold.max()*100:.3f} %"
            for d, g in cut.groupby("direction"))
           if len(cut) else "no capped pair")
        + ". Output has no top-k cutoff; its scope limit is the 6-hop "
        "discovery `validation_cap`.", "",
        "## Pages", "",
        "| Direction | Module | Threshold | Shared paths | Edges | "
        "Supported | 5 % paths | Page |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in summary.itertuples(index=False):
        lines.append(
            f"| {r.direction} | {r.module} | {r.threshold * 100:g} % | "
            f"{r.shared_paths:,} | {r.edges:,} | {r.supported_edges:,} | "
            f"{r.shared_5pct:,} | `{r.page}` |")
    lines += [
        "", "## Tables", "",
        "`tables/<direction>/<module>_{paths,edges,nodes}.csv` keep every "
        "accepted shared path, the per-hop mean metrics and the per-dataset "
        "node names. The 5 % equivalents live under "
        "`tables/<direction>/5pct/`. `source_data/` (from `116`) keeps each "
        "volume's complete 3 % production.", "",
        "The pre-change per-dataset top-3 and conserved 1 % pages remain "
        "under `../figures/group/` and `../figures/type/`; this 3 % "
        "generation renders the shared direct-support view and its 5 % "
        "summary only.", "",
    ]
    (LANE / "README.md").write_text("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description="117 module 3 % networks")
    ap.add_argument("--reuse-direct", action="store_true",
                    help="redraw from tables/<direction>/direct_edges.csv")
    args = ap.parse_args()
    log(f"[117] module 3 % networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    mapper = snap.mapper
    for direction in DIRS:
        if not (PROD / direction / SAFES["FAFB"] / "route_paths_type.csv").is_file():
            cs.fail(f"3 % production missing: {direction} FAFB")
    m86.apply_nt_palette()
    bodies = module_bodies(mapper)
    budget = pair_budget()
    TABLES.mkdir(parents=True, exist_ok=True)
    budget.to_csv(TABLES / "pair_budget.csv", index=False)
    cut = budget[budget.applied_adj_threshold.notna()]
    log(f"[117] pair budget: {len(cut)} capped/budget rows "
        f"of {len(budget)}")
    if len(cut):
        log(cut.groupby(["direction", "dataset"]).size().to_string())
    summary_rows = []
    visceral_paths = None
    for direction in DIRS:
        frames = {lab: load_volume(direction, lab, mapper) for lab in LABELS}
        by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
                   for lab in LABELS}
        psets = {lab: set(frames[lab].path) for lab in LABELS}
        shared = sorted(psets["FAFB"] & psets["MCNS"])
        log(f"[117] {direction}: shared FAFB+MCNS {len(shared):,} paths")
        base_edges = {(a, b) for p in shared
                      for a, b in zip(p.split("->"), p.split("->")[1:])}
        if direction == "input":
            old = load_volume("input", "MCNS", mapper, OLD_PROD)
            visceral_paths = sorted(
                old[(old.source == "visceral")
                    & (old.min_ratio_adj > VISCERAL)].path)
            old_by_path = {"MCNS": old.drop_duplicates("path")
                           .set_index("path")}
            base_edges |= {(a, b) for p in visceral_paths
                           for a, b in zip(p.split("->"), p.split("->")[1:])}
            log(f"[117] input: visceral MCNS-only {len(visceral_paths):,} "
                "paths (2 % exception) added to direct finding")
        out_dir = TABLES / direction
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.reuse_direct:
            direct = direct_from_csv(direction)
            log(f"[117] {direction}: reused direct table")
        else:
            direct, direct_rows = direct_tables(
                base_edges, bodies, direction)
            direct_rows.to_csv(out_dir / "direct_edges.csv", index=False)
        grouped = defaultdict(list)
        for p in shared:
            grouped[module_of(direction, p)].append(p)
        modules = sorted(grouped)
        if direction == "input":
            modules = sorted(set(modules) | {"visceral"})
        log(f"[117] {direction}: modules {len(modules)}")
        for module in modules:
            threshold = module_threshold(direction, module)
            fig_dir = FIGS / direction
            fig_dir.mkdir(parents=True, exist_ok=True)
            stem = page_stem(direction, module)
            if module == "visceral" and direction == "input":
                paths = visceral_paths
                holders = ("MCNS",)
                bpath = old_by_path
                direction_text = "visceral -> clock (MCNS-only, SNxx17)"
            else:
                paths = grouped.get(module, [])
                holders = ("FAFB", "MCNS")
                bpath = by_path
                direction_text = (f"{module} -> clock" if direction == "input"
                                  else f"clock -> {module}")
            if not paths:
                log(f"[117] {direction}/{module}: no shared path; skipped")
                continue
            ptab = path_table(paths, bpath, holders, threshold)
            ptab["banc_complete_path"] = [
                p in psets["BANC"] for p in ptab.path]
            ptab["conserved"] = (
                ptab.banc_complete_path
                & ptab[["min_ratio_adj_FAFB", "min_ratio_adj_MCNS",
                        "min_ratio_adj_BANC"]].notna().all(axis=1))
            ptab["conserved_min_ratio_adj"] = (
                ptab[["min_ratio_adj_FAFB", "min_ratio_adj_MCNS",
                      "min_ratio_adj_BANC"]].min(axis=1)
                .where(ptab.conserved))
            page = stem + ".html"
            note = (f"{direction_text}, {threshold * 100:g} % shared: "
                    f"{len(paths):,} paths. Solid = BANC direct edge support "
                    "at >=3 synapses; dashed = shared without BANC support. "
                    "NT hue, strength alpha; per-dataset values in hover.")
            edges, nodes = render_view(
                paths, bpath, direct, mapper, direction, module, threshold,
                fig_dir / page, note)
            if edges is None:
                continue
            ptab.to_csv(out_dir / f"{module}_paths.csv", index=False)
            edges.to_csv(out_dir / f"{module}_edges.csv", index=False)
            nodes.to_csv(out_dir / f"{module}_nodes.csv", index=False)
            sel5 = ptab[ptab.shared_min_ratio_adj > SUMMARY].path.tolist()
            page5 = ""
            if sel5:
                p5 = ptab[ptab.shared_min_ratio_adj > SUMMARY].copy()
                page5 = summary_stem(direction, module) + ".html"
                e5, n5 = render_view(
                    sel5, bpath, direct, mapper, direction, module,
                    SUMMARY, fig_dir / page5,
                    f"{direction_text}, 5 % summary of the "
                    f"{threshold * 100:g} % shared paths: {len(sel5):,} "
                    "paths. Solid = BANC direct edge support at >=3 "
                    "synapses; dashed = shared without BANC support.")
                t5 = out_dir / "5pct"
                t5.mkdir(parents=True, exist_ok=True)
                p5.to_csv(t5 / f"{module}_paths.csv", index=False)
                if e5 is not None:
                    e5.to_csv(t5 / f"{module}_edges.csv", index=False)
                    n5.to_csv(t5 / f"{module}_nodes.csv", index=False)
            row = {
                "direction": direction, "module": module,
                "threshold": threshold,
                "kind": ("mcns_2pct" if module == "visceral"
                         and direction == "input" else "fafb_mcns_3pct"),
                "FAFB_paths": sum(module_of(direction, p) == module
                                  for p in psets["FAFB"]),
                "MCNS_paths": sum(module_of(direction, p) == module
                                  for p in psets["MCNS"]),
                "BANC_paths": sum(module_of(direction, p) == module
                                  for p in psets["BANC"]),
                "shared_paths": len(paths),
                "shared_5pct": len(sel5),
                "edges": len(edges), "nodes": len(nodes),
                "supported_edges": int(edges.banc_direct_support.sum()),
                "absent_edges": int((~edges.banc_direct_support).sum()),
                "clock_types": len((set(edges.target) if direction == "input"
                                    else set(edges.source)) & CLOCK),
                "page": f"figures/{direction}/{page}",
                "summary_page": (f"figures/{direction}/{page5}"
                                 if page5 else ""),
            }
            summary_rows.append(row)
            pd.DataFrame([row]).to_csv(
                out_dir / f"{module}_summary.csv", index=False)
            log(f"[117] {direction}/{module}: {len(paths)} paths / "
                f"{len(edges)} edges / {len(nodes)} nodes / "
                f"{row['supported_edges']} supported / 5 % {len(sel5)}")
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(TABLES / "module_network_summary.csv", index=False)
    write_readme(summary, budget)
    log("[117] summary:\n" + summary.to_string(index=False))
    log("[117] DONE")


if __name__ == "__main__":
    main()
