#!/usr/bin/env python
"""162 — one merged `secretory` family plot at 1 %, independent submodule nodes.

Question
    The module lane runs nine `secretory_*` groups. The design treats
    `secretory` as one family. Merge the nine 1 % group productions into one
    family view per direction while keeping each substance group as its own
    node (never one merged secretory node), and give the output the same
    FAFB+MCNS shared-network treatment as the photo->clock lane.

Inputs
    data/processed/clock_network_32types_paths/clock_net_module_paths_1pct_v1/
      production/{input,output}/<dataset>/route_paths_type.csv
      mappings/module_input_mapping.json
    the 32-type clock map and the BANC validated roster

Outputs
    data/clock-paths-32types/modules/1pct_secretory/
      figures/output/clock-to-secretory_1pct_shared.html
      figures/input/secretory-to-clock_1pct_network.html
      tables/output/secretory_{paths,edges,nodes,summary}.csv
      tables/input/secretory_{paths,edges,nodes,summary}.csv
      tables/module_network_summary.csv, pair_budget.csv
      source_data/{input,output}/<dataset>/{paths,edges,nodes}.csv
      README.md

Rule
    Output: exact canonical FAFB+MCNS shared paths at the realized 1 % gate;
    BANC support is direct edge finding at >=3 synapses. Input: FAFB top-3
    per (secretory group, clock target) because MCNS has no secretory->clock
    paths at 1 %; the page is labelled a diagnostic, not a shared page.
    The nine substance groups stay independent nodes. This script only
    re-selects and renders the stored 1 % group productions; it does not
    pathfind again.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m117", Path(__file__).with_name("117_module_3pct_networks.py"))
m117 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m117)

ROOT = cs32.PROCESSED_RUNS / "clock_net_module_paths_1pct_v1"
PROD = ROOT / "production"
MAPPINGS = ROOT / "mappings"
LANE = cs32.CLOCK_PATHS / "modules" / "1pct_secretory"
TABLES, FIGS, SRC = LANE / "tables", LANE / "figures", LANE / "source_data"
THRESHOLD = 0.01
SUMMARY = 0.05
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
SECRETORY = {
    "secretory_DILP", "secretory_DH44", "secretory_DMS", "secretory_ITP",
    "secretory_CRZ", "secretory_DH31", "secretory_CAPA",
    "secretory_Hugin", "secretory_NSC_unknown",
}


def log(*a):
    print(*a, flush=True)


def configure():
    m117.ROOT = ROOT
    m117.PROD = PROD
    m117.MAPPINGS = MAPPINGS
    m117.LANE = LANE
    m117.TABLES, m117.FIGS, m117.SRC = TABLES, FIGS, SRC
    m117.THRESHOLD, m117.SUMMARY = THRESHOLD, SUMMARY
    m117.CLOCK = set(cs32.CLOCK_TYPES)
    m117.m89.CLOCK = m117.CLOCK
    m117.m86.CLOCK = m117.CLOCK
    colors = cs32.normalized_clock_colors()
    m117.m86.clock_color_map = lambda: colors
    m117.m86.set_alpha_rules(THRESHOLD)
    m117.m104.INPUT_MODULES |= {"EB", "FB"}
    m117.MODULES = m117.m104.INPUT_MODULES | m117.m104.OUTPUT_MODULES
    for d in (TABLES / "input", TABLES / "output", FIGS / "input",
              FIGS / "output", SRC / "input", SRC / "output"):
        d.mkdir(parents=True, exist_ok=True)


def module_bodies_32(mapper):
    """Bodies for BANC direct finding, with the 32-type clock labels."""
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["bodyId", "type", "nt_type"]).drop_duplicates("bodyId")
    idx["bodyId"] = idx.bodyId.astype(str)
    val = pd.read_csv(cs32.BANC_CSV, dtype=str)
    settled = dict(zip(val.bodyId.astype(str), val.type32))
    members = m117.module_members()
    nt_map = cs32.live_nt_map()
    cache, mapped = {}, {}
    for native in [str(x) for x in idx.type.dropna().unique()]:
        mm, _ = m117.m89.map_type("BANC", native, mapper, cache)
        if mm in m117.CLOCK or mm in m117.MODULES:
            mm = f"banc_v888:{native}"
        mapped[native] = mm
    idx["canon"] = idx.type.map(
        lambda x: mapped.get(str(x)) if pd.notna(x) else None)
    idx["canon"] = [members.get(b) or c
                    for b, c in zip(idx.bodyId, idx.canon)]
    is_clock = idx.bodyId.isin(settled)
    idx.loc[is_clock, "canon"] = idx.loc[is_clock, "bodyId"].map(settled)
    idx["vis"] = idx["canon"]
    idx["nt"] = idx.nt_type.map(lambda x: m117.m89.normalise_nt(x, nt_map))
    idx["native"] = idx.type.map(lambda x: None if pd.isna(x) else str(x))
    return idx[["bodyId", "native", "canon", "vis", "nt"]]


def group_frames(direction, mapper):
    return {lab: m117.load_volume(direction, lab, mapper, root=PROD)
            for lab in LABELS}


def write_source_stores(direction, frames, selected):
    for lab, frame in frames.items():
        d = SRC / direction / lab
        d.mkdir(parents=True, exist_ok=True)
        sub = frame[frame.path.isin(selected)].copy()
        sub.to_csv(d / "paths.csv", index=False)
        if sub.empty:
            pd.DataFrame().to_csv(d / "edges.csv", index=False)
            pd.DataFrame().to_csv(d / "nodes.csv", index=False)
            continue
        subpaths = sorted(sub.path)
        edges = m117.shared_edges(
            subpaths, {lab: frame.drop_duplicates("path").set_index("path")},
            ({}, {}), (lab,))
        nodes = sorted(set(sub.source) | set(sub.target))
        pd.DataFrame({"node": nodes}).to_csv(d / "nodes.csv", index=False)
        edges.to_csv(d / "edges.csv", index=False)


def render_input(selected, by_path, direct, mapper):
    holders = ("FAFB",)
    edges = m117.shared_edges(selected, by_path, direct, holders)
    if edges.empty:
        return None, None
    nodes_all = set(edges.source) | set(edges.target)
    names = m117.node_names(nodes_all, by_path, mapper)
    nodes = m117.make_nodes(edges, names, "input")
    labels = m117.edge_labels(edges, holders)
    page = FIGS / "input" / "secretory-to-clock_1pct_network.html"
    m117.m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB": set(selected)},
         "shared_all": {"FAFB": set(selected)},
         "selected_all": set(selected), "selected_fig": set(selected)},
        page, "support", base_filename=page.stem,
        note_override=(
            "Secretory -> clock, 1 % FAFB diagnostic: "
            f"{len(selected):,} top-3 paths, independent substance nodes. "
            "MCNS has no secretory->clock paths at 1 %, so this is not an "
            "FAFB+MCNS shared page. Solid = BANC direct edge support at "
            ">=3 synapses; dashed = absent."),
        metric_label="Synapses (FAFB)", unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=page.parent)
    return edges, nodes


def main():
    configure()
    log(f"[162] merged secretory 1 % — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m117.m89.get_mapper_snapshot()
    if not snap.loaded:
        cs32.fail("type mapper unavailable")
    mapper = snap.mapper
    m117.m86.apply_nt_palette()
    bodies = module_bodies_32(mapper)
    summary = []

    # ---- output: FAFB+MCNS shared, independent secretory nodes ----------
    frames = group_frames("output", mapper)
    by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
               for lab in LABELS}
    psets = {lab: set(frames[lab].path) for lab in LABELS}
    shared = sorted(
        p for p in psets["FAFB"] & psets["MCNS"]
        if p.split("->")[-1].split("::", 1)[0] in SECRETORY)
    base = {(a, b) for p in shared
            for a, b in zip(p.split("->"), p.split("->")[1:])}
    direct, direct_rows = m117.direct_tables(base, bodies, "output")
    direct_rows.to_csv(TABLES / "output" / "direct_edges.csv", index=False)
    ptab = m117.path_table(shared, by_path, ("FAFB", "MCNS"), THRESHOLD)
    ptab["banc_complete_path"] = [p in psets["BANC"] for p in ptab.path]
    ptab["conserved"] = (
        ptab.banc_complete_path
        & ptab[["min_ratio_adj_FAFB", "min_ratio_adj_MCNS",
                "min_ratio_adj_BANC"]].notna().all(axis=1))
    ptab.to_csv(TABLES / "output" / "secretory_paths.csv", index=False)
    edges, nodes = m117.render_view(
        shared, by_path, direct, mapper, "output", "secretory", THRESHOLD,
        FIGS / "output" / "clock-to-secretory_1pct_shared.html",
        "Clock -> secretory, 1 % FAFB+MCNS shared: "
        f"{len(shared):,} paths, independent substance nodes. "
        "Solid = BANC direct edge support at >=3 synapses; dashed = shared "
        "without BANC support. NT hue, strength alpha; per-dataset values "
        "in hover.")
    edges.to_csv(TABLES / "output" / "secretory_edges.csv", index=False)
    nodes.to_csv(TABLES / "output" / "secretory_nodes.csv", index=False)
    write_source_stores("output", frames, shared)
    out_summary = {
        "direction": "output", "module": "secretory",
        "threshold": THRESHOLD, "shared_paths": len(shared),
        "paths_FAFB": int(sum(p.split("->")[-1].split("::", 1)[0]
                              in SECRETORY for p in psets["FAFB"])),
        "paths_MCNS": int(sum(p.split("->")[-1].split("::", 1)[0]
                              in SECRETORY for p in psets["MCNS"])),
        "paths_BANC": int(sum(p.split("->")[-1].split("::", 1)[0]
                              in SECRETORY for p in psets["BANC"])),
        "edges": len(edges), "nodes": len(nodes),
        "supported_edges": int(edges.banc_direct_support.sum()),
        "absent_edges": int((~edges.banc_direct_support).sum()),
        "secretory_nodes": int((nodes.role == "target").sum()),
        "clock_types": len(set(edges.source) & m117.CLOCK),
        "page": "figures/output/clock-to-secretory_1pct_shared.html",
    }
    pd.DataFrame([out_summary]).to_csv(
        TABLES / "output" / "secretory_summary.csv", index=False)
    summary.append(out_summary)
    log(f"[162] output: {len(shared)} shared / {len(edges)} edges / "
        f"{len(nodes)} nodes / {out_summary['supported_edges']} supported")

    # ---- input: FAFB-only diagnostic, independent secretory nodes -------
    frames_in = group_frames("input", mapper)
    fafb = frames_in["FAFB"]
    fafb = fafb[fafb.source.isin(SECRETORY)].copy()
    by_f = {"FAFB": fafb.drop_duplicates("path").set_index("path")}
    ranked = m117.path_table(sorted(fafb.path), by_f, ("FAFB",), THRESHOLD)
    selected = sorted(ranked[ranked.pair_rank <= 3].path)
    base_in = {(a, b) for p in selected
               for a, b in zip(p.split("->"), p.split("->")[1:])}
    direct_in, rows_in = m117.direct_tables(base_in, bodies, "input")
    rows_in.to_csv(TABLES / "input" / "direct_edges.csv", index=False)
    ranked[ranked.pair_rank <= 3].to_csv(
        TABLES / "input" / "secretory_paths.csv", index=False)
    edges_in, nodes_in = render_input(selected, by_f, direct_in, mapper)
    edges_in.to_csv(TABLES / "input" / "secretory_edges.csv", index=False)
    nodes_in.to_csv(TABLES / "input" / "secretory_nodes.csv", index=False)
    write_source_stores("input", frames_in, selected)
    in_summary = {
        "direction": "input", "module": "secretory",
        "threshold": THRESHOLD, "shared_paths": 0,
        "paths_FAFB": len(fafb),
        "paths_MCNS": int(sum(p.split("->")[0] in SECRETORY
                              for p in frames_in["MCNS"].path)),
        "paths_BANC": int(sum(p.split("->")[0] in SECRETORY
                              for p in frames_in["BANC"].path)),
        "edges": len(edges_in), "nodes": len(nodes_in),
        "supported_edges": int(edges_in.banc_direct_support.sum()),
        "absent_edges": int((~edges_in.banc_direct_support).sum()),
        "secretory_nodes": int((nodes_in.role == "source").sum()),
        "clock_types": len(set(edges_in.target) & m117.CLOCK),
        "page": "figures/input/secretory-to-clock_1pct_network.html",
        "note": "FAFB diagnostic; MCNS has no secretory->clock paths at 1%",
    }
    pd.DataFrame([in_summary]).to_csv(
        TABLES / "input" / "secretory_summary.csv", index=False)
    summary.append(in_summary)
    log(f"[162] input: FAFB top-3 {len(selected)} / {len(edges_in)} edges / "
        f"{len(nodes_in)} nodes / {in_summary['supported_edges']} supported")

    pd.DataFrame(summary).to_csv(
        TABLES / "module_network_summary.csv", index=False)
    budget_rows = []
    for direction in ("input", "output"):
        for lab in LABELS:
            p = PROD / direction / SAFES[lab] / "route_topk_pairs.csv"
            if not p.is_file():
                continue
            d = pd.read_csv(p)
            key = "source_type" if direction == "input" else "target_type"
            d = d[d[key].isin(SECRETORY)].copy()
            if d.empty:
                continue
            d["direction"] = direction
            d["dataset"] = lab
            d["threshold_requested"] = THRESHOLD
            budget_rows.append(d)
    if budget_rows:
        pd.concat(budget_rows, ignore_index=True).to_csv(
            TABLES / "pair_budget.csv", index=False)
    log("[162] DONE")


if __name__ == "__main__":
    main()
