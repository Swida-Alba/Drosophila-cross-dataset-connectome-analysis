#!/usr/bin/env python
"""91 — FAFB+MCNS shared R7/R8→clock connections with BANC edge support.

Question
    At the 1 % type-level adjusted-ratio gate, which mapped type connections
    are shared by FAFB and male-CNS, and which edges does BANC also support?
    Solid = BANC has the mapped edge; dashed = BANC absent.

Inputs
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_<ds>.csv   (`89`, 1 % +
    canonical relay mapping) and 21_type_pruned_edges_<ds>.csv.

Outputs
    data/clock-paths/R7_R8-to-clock/figures/
      clock_r7r8_to_clock_typepruned_fafb_mcns_shared_banc_support_network.html
    data/clock-paths/R7_R8-to-clock/tables/23_fafb_mcns_shared_{paths,edges,nodes,summary}.csv
    records/<date>_type_mapper-r7r8-fafb-mcns-shared-banc-support/

Rule
    Topology is the FAFB∩MCNS mapped edge intersection; complete shared
    paths are counted in the summary and the hover. BANC support is evaluated at EDGE level against BANC's
    mapped type-edge table, not as full-path conservation. Clock targets
    keep the custom LabelMapper labels; other nodes are canonical (89).
"""
import importlib.util
import json
from collections import Counter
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
_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)

TABLES = cs.PATH_TABLES
FIGURES = cs.PATH_FIGURES
CLOCK = set(cs.CLOCK_TYPES)
SOURCE_COLOR = "#4A90E2"
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
OUT = (FIGURES
       / "clock_r7r8_to_clock_typepruned_fafb_mcns_shared_banc_support_network.html")


def log(*a):
    print(*a, flush=True)


def read_paths(lab):
    return pd.read_csv(
        TABLES / f"21_type_pruned_paths_{SAFES[lab]}.csv", dtype=str)


def read_edges(lab):
    d = pd.read_csv(TABLES / f"21_type_pruned_edges_{SAFES[lab]}.csv")
    return {(r.source, r.target): r for r in d.itertuples(index=False)}


def role(n):
    return ("source" if n in ("R7", "R8")
            else "target" if n in CLOCK else "intermediate")


def node_table(edges):
    colors = m86.clock_color_map()
    sup_nodes = {n for u, v, k in zip(edges.source, edges.target,
                                      edges["class"])
                 if k == "supported" for n in (u, v)}
    abs_nodes = {n for u, v, k in zip(edges.source, edges.target,
                                      edges["class"])
                 if k == "absent" for n in (u, v)}
    rows = []
    for n in sorted(set(edges.source) | set(edges.target),
                    key=lambda x: (role(x), x)):
        r = role(n)
        if r == "source":
            color = SOURCE_COLOR
        elif r == "target":
            if n not in colors:
                cs.fail(f"clock node {n} has no assigned colour")
            color = colors[n]
        else:
            color = m86.RELAY_COLOR
        rows.append({
            "node": n, "role": r, "color": color, "figure": True,
            "figure_supported": n in sup_nodes,
            "figure_absent": n in abs_nodes,
        })
    return pd.DataFrame(rows)


def main():
    print(f"[91] FAFB+MCNS shared / BANC support — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    p = {lab: read_paths(lab) for lab in SAFES}
    paths = {lab: set(d.path) for lab, d in p.items()}
    common = set(paths["FAFB"]) & set(paths["MCNS"])
    if not common:
        cs.fail("FAFB and MCNS share no mapped paths")
    e = {lab: read_edges(lab) for lab in SAFES}
    common_edges = set(e["FAFB"]) & set(e["MCNS"])
    if not common_edges:
        cs.fail("FAFB and MCNS share no mapped edges")
    info = {
        lab: {r.path: r for r in d.itertuples(index=False)}
        for lab, d in p.items()
    }
    confident = {
        path for path in common
        if str(info["FAFB"][path].all_relays_confident).lower() in
        ("true", "1")
        and str(info["MCNS"][path].all_relays_confident).lower() in
        ("true", "1")
    }

    hop_paths = {}
    for path in common:
        toks = path.split("->")
        for hop in set(zip(toks, toks[1:])):
            hop_paths.setdefault(hop, set()).add(path)

    bkeys = set(e["BANC"])
    rows = []
    for key in sorted(common_edges):
        rf, rm = e["FAFB"].get(key), e["MCNS"].get(key)
        if rf is None or rm is None:
            cs.fail(f"FAFB+MCNS shared edge missing from an edge table: {key}")
        support = key in bkeys
        rb = e["BANC"].get(key)
        votes = {
            "FAFB": rf.nt_type or None,
            "MCNS": rm.nt_type or None,
        }
        if support:
            votes["BANC"] = rb.nt_type or None
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        n_known = top[0][1] if top else 0
        rows.append({
            "source": key[0], "target": key[1],
            "weight": (float(rf.weight) + float(rm.weight)) / 2,
            "ratio": (float(rf.ratio) + float(rm.ratio)) / 2,
            "ratio_adj": (float(rf.ratio_adj) + float(rm.ratio_adj)) / 2,
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{n_known}/{len(votes)}",
            "nt_votes": "; ".join(
                f"{lab} {v or 'no call'}" for lab, v in votes.items()),
            "class": "supported" if support else "absent",
            "edge_group": ("BANC supported" if support
                           else "BANC absent"),
            "line_style": "solid" if support else "dashed",
            "path_pairs": (f"{len(hop_paths[key])} FAFB+MCNS shared paths"
                           if hop_paths.get(key) else
                           "FAFB+MCNS shared edge; no complete shared path"),
            "datasets": ("FAFB+MCNS+BANC" if support else "FAFB+MCNS"),
            "n_datasets": 3 if support else 2,
            "source_group": role(key[0]),
            "target_group": role(key[1]),
            "weight_FAFB": float(rf.weight),
            "ratio_FAFB": float(rf.ratio),
            "adj_FAFB": float(rf.ratio_adj),
            "nt_FAFB": rf.nt_type or "",
            "weight_MCNS": float(rm.weight),
            "ratio_MCNS": float(rm.ratio),
            "adj_MCNS": float(rm.ratio_adj),
            "nt_MCNS": rm.nt_type or "",
            "weight_BANC": float(rb.weight) if support else None,
            "ratio_BANC": float(rb.ratio) if support else None,
            "adj_BANC": float(rb.ratio_adj) if support else None,
            "nt_BANC": (rb.nt_type or "") if support else None,
        })
    edges = pd.DataFrame(rows)
    n_sup = int((edges["class"] == "supported").sum())
    n_abs = int((edges["class"] == "absent").sum())
    if n_sup + n_abs != len(edges):
        cs.fail("edge support classes do not partition the topology")
    if not n_sup or not n_abs:
        cs.fail(f"need both solid and dashed edges; got {n_sup}/{n_abs}")

    nodes = node_table(edges)
    n_clock = len(set(edges.target) & CLOCK)
    note = (
        "FAFB+MCNS shared mapped connections (edge intersection) at the "
        f"1 % gate: {len(common_edges):,} edges, {len(nodes)} nodes; "
        f"{len(common):,} complete paths are shared too ({len(confident):,} "
        f"fully confident). Solid = BANC has the mapped edge ({n_sup}); "
        f"dashed = BANC absent ({n_abs}). This is edge-level: "
        f"{sum(1 for k in common_edges if not hop_paths.get(k)):,} edges "
        "are not on a complete FAFB+MCNS shared path. Edge values are the "
        "FAFB+MCNS mean; hover adds BANC where supported. Clock targets keep "
        "the custom LabelMapper labels; other nodes are canonicalized (89). "
        f"{n_clock} of 21 clock types are reached.")

    edge_class = dict(zip(zip(edges.source, edges.target), edges["class"]))
    dsel = {
        "all3": set(),
        "shared_all": {"FAFB+MCNS": common},
        "shared_fig": {"FAFB+MCNS": common},
        "selected_all": common, "selected_fig": common,
        "path_class": {p: "fafb_mcns_shared" for p in common},
        "full": {"edge_class": edge_class, "nodes": set(nodes.node)},
        "figure": {"edge_class": edge_class, "nodes": set(nodes.node)},
    }
    page = m86.render_network(
        edges, nodes, {}, dsel, OUT, "support",
        base_filename="clock_r7r8_to_clock_typepruned_fafb_mcns_shared_banc_support",
        note_override=note,
        metric_label="Synapses (FAFB+MCNS mean)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#374151",
                      "BANC absent": "#9CA3AF"})

    paths_rows = []
    for path in sorted(common):
        f, m = info["FAFB"][path], info["MCNS"][path]
        fb = sorted({x for x in str(f.mapping_fallbacks).split(";") if x})
        mb = sorted({x for x in str(m.mapping_fallbacks).split(";") if x})
        paths_rows.append({
            "path": path,
            "all_relays_confident": path in confident,
            "mapping_fallbacks": ";".join(sorted(set(fb) | set(mb))),
            "FAFB_min_ratio_adj": float(f.min_ratio_adj),
            "MCNS_min_ratio_adj": float(m.min_ratio_adj),
            "FAFB_min_weight": float(f.min_weight),
            "MCNS_min_weight": float(m.min_weight),
        })
    paths_df = pd.DataFrame(paths_rows)
    summary = pd.DataFrame([
        ("threshold", "1 % type-level adjusted ratio"),
        ("FAFB_paths", len(paths["FAFB"])),
        ("MCNS_paths", len(paths["MCNS"])),
        ("FAFB_MCNS_shared_paths", len(common)),
        ("confident_shared_paths", len(confident)),
        ("fallback_shared_paths", len(common) - len(confident)),
        ("FAFB_MCNS_shared_edges", len(common_edges)),
        ("edges", len(edges)),
        ("BANC_supported_edges", n_sup),
        ("BANC_absent_edges", n_abs),
        ("nodes", len(nodes)),
        ("clock_types", n_clock),
        ("drocat_head", be.provenance()["drocat_sha"]),
    ], columns=["metric", "value"])

    outputs = {
        "page": page,
        "paths": cs.write_path_table("23_fafb_mcns_shared_paths.csv", paths_df),
        "edges": cs.write_path_table("23_fafb_mcns_shared_edges.csv", edges),
        "nodes": cs.write_path_table("23_fafb_mcns_shared_nodes.csv", nodes),
        "summary": cs.write_path_table(
            "23_fafb_mcns_shared_summary.csv", summary),
    }
    for k, v in outputs.items():
        log(f"[91] {k}: {v}")

    manifest = {
        "script": "analysis/91_fafb_mcns_shared_banc_support.py",
        "operation": "FAFB+MCNS shared mapped connections with BANC edge support",
        "drocat_head": be.provenance()["drocat_sha"],
        "inputs": {lab: f"data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_{s}.csv"
                   for lab, s in SAFES.items()},
        "counts": {
            "threshold": 0.01,
            "FAFB_paths": len(paths["FAFB"]),
            "MCNS_paths": len(paths["MCNS"]),
            "shared_paths": len(common),
            "confident_shared_paths": len(confident),
            "edges": len(edges),
            "supported_edges": n_sup,
            "absent_edges": n_abs,
            "nodes": len(nodes),
            "clock_types": n_clock,
        },
        "outputs": {k: str(v.relative_to(be.PROJECT))
                    for k, v in outputs.items()},
    }
    record_md = [
        f"# 91 — FAFB+MCNS shared R7/R8→clock connections with BANC edge support  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** At the 1 % type-level adjusted-ratio gate, which "
        "mapped type connections are shared by FAFB and male-CNS, and which "
        "edges does BANC also support?",
        "",
        "**Inputs and mapping.** `89`'s 1 % mapped path/edge tables. Clock "
        "targets keep the custom LabelMapper labels; every other node is "
        "canonicalized to male-CNS v1.0; R7/R8-family relays are folded into "
        "the grouped sources. BANC support is checked at edge level against "
        "BANC's mapped edge table.",
        "",
        f"**Result.** FAFB **{len(paths['FAFB']):,}** mapped paths, MCNS "
        f"**{len(paths['MCNS']):,}**; **{len(common):,}** complete paths "
        f"are shared ({len(confident):,} fully confident), and the FAFB∩MCNS "
        f"edge intersection has **{len(common_edges):,} edges / "
        f"{len(nodes)} nodes**; "
        f"{sum(1 for k in common_edges if not hop_paths.get(k)):,} of those "
        "edges are not on a shared complete path. BANC supports "
        f"**{n_sup}** edges (solid) and is absent from **{n_abs}** "
        f"(dashed). Clock types reached: **{n_clock}/21**.",
        "",
        "**Reading rule.** This is an edge-level intersection, not "
        "full-path conservation: an edge is in the topology when both FAFB "
        "and MCNS carry it, and is solid when BANC also carries it. Some "
        "edges are not on a complete shared path (the hover says so). Edge "
        "weights/ratios are the FAFB+MCNS mean; hover lists each dataset's "
        "value and NT call.",
        "",
        f"**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`, branch "
        f"`{be.provenance()['drocat_branch']}`, dirty "
        f"`{be.provenance()['drocat_dirty']}`.",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-fafb-mcns-shared-banc-support", manifest,
        record_md_lines=record_md)
    log(f"[91] record: {rec}")
    log("[91] DONE")


if __name__ == "__main__":
    main()
