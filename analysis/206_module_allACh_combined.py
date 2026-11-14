#!/usr/bin/env python
"""206 — one combined all-ACh network for all modules (input + output).

Reads the `203` summary edge table and draws one vispath graph:
input-only module nodes (left) -> clock types (centre ring) -> output module
nodes (right). No relay nodes. The seven descending families are merged into
one DN node, which is reciprocal: its `209`/`210` DN -> clock boundary paths
(all-excitatory, truncated at the first clock) are added as DN -> clock edges.
The ascending module AN is a third left node carrying its `212` all-excitatory
AN -> clock boundary paths.
Edge label = hops (compact `4h` / `4–7h`), edge width = number of all-ACh
paths; hover carries the full distribution.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter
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
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m86)

LANE = cs32.CLOCK_PATHS / "module-summary"
TABLES, FIGS = LANE / "tables", LANE / "figures"
LAYOUT_FILE = LANE / "module-summary-layout-bak.json"
THRESHOLD = 0.01
LANE_NAME = "module-summary"
CLOCK = set(cs32.CLOCK_TYPES)
COLORS = cs32.normalized_clock_colors()
INPUT_COLOR = "#5096e6"
OUTPUT_COLOR = "#b43030"
MODULE_LABELS = {
    "thermo_hygro": "HRNs/TRNs",
    "FB": "FB",
    "other_peptidergic": "peptidergic",
    "octopamine_tyramine": "OANs",
    "secretory_Hugin": "Hugin",
    "DN": "DNs",
    "AN": "ANs",
    "serotonin": "5-HT",
    "dopamine": "DANs",
}


def configure(threshold, lane_name):
    global THRESHOLD, LANE_NAME, LANE, TABLES, FIGS, LAYOUT_FILE
    THRESHOLD = float(threshold)
    LANE_NAME = lane_name
    LANE = cs32.CLOCK_PATHS / lane_name
    TABLES, FIGS = LANE / "tables", LANE / "figures"
    LAYOUT_FILE = LANE / "module-summary-layout-bak.json"


def log(*a):
    print("[206]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[206] {msg}")


def short_hops(label):
    return str(label).replace(" hops", "h")


def hop_script():
    return (
        "<script>(function(){function paint(){"
        "if(typeof cy==='undefined')return;"
        "cy.edges().forEach(function(e){var c=e.data('custom_labels')||{};"
        "var h=c['Hops'];if(h){e.data('display_label',h);"
        "e.addClass('wlabel');}});"
        "cy.style().selector('edge.wlabel').style({"
        "'font-size':'11px','text-max-width':'130px'}).update();}"
        "if(document.readyState==='complete'){setTimeout(paint,1600);}"
        "else{window.addEventListener('load',function(){"
        "setTimeout(paint,1600);});}})();</script>"
    )


def legend_spec():
    return [
        {"title": "Edge label",
         "items": [{"label": "hops (h); range if mixed", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"}]},
        {"title": "Edge width",
         "items": [{"label": "number of all-ACh paths",
                    "color": "#FFA500", "opacity": 1.0,
                    "line_style": "solid"}]},
        {"title": "Edge style",
         "items": [{"label": "has a 1-hop path (solid)", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"},
                   {"label": "min hop > 1 (dashed)", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "dashed"}]},
        {"title": "Neurotransmitter",
         "items": [{"label": "Acetylcholine", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"}]},
    ]


def bake_positions(html_path, input_mods, output_mods):
    """Bake the saved positions; fall back to a generated layout."""
    import math
    if LAYOUT_FILE.exists():
        saved = json.loads(LAYOUT_FILE.read_text(encoding="utf-8"))
        state = saved.get("state", saved)
        positions = state.get("positions")
        if not positions:
            positions = [{"id": key, "position": pos}
                         for key, pos in saved["layout"].items()]
        expected = ({f"IN::{m}" for m in input_mods}
                    | {f"OUT::{m}" for m in output_mods} | set(CLOCK))
        got = {item["id"] for item in positions}
        extra = got - expected
        if extra:
            fail(f"layout ids do not match graph: extra {sorted(extra)}")
        missing = expected - got
        if missing:
            left = [item["position"]["y"] for item in positions
                    if item["id"].startswith("IN::")]
            right = [item["position"]["y"] for item in positions
                     if item["id"].startswith("OUT::")]
            y_in = (max(left) + 100.0) if left else 0.0
            y_out = (max(right) + 100.0) if right else 0.0
            added = []
            for node_id in sorted(missing):
                if node_id.startswith("IN::"):
                    positions.append({"id": node_id,
                                      "position": {"x": -720.0, "y": y_in}})
                    y_in += 100.0
                elif node_id.startswith("OUT::"):
                    # a new output module joins the right-hand column below
                    # the saved ones; the clock ring keeps its own positions
                    positions.append({"id": node_id,
                                      "position": {"x": 720.0, "y": y_out}})
                    y_out += 100.0
                else:
                    fail(f"cannot place new node {node_id}")
                added.append(node_id)
            log(f"[206] layout extended with {added}")
    else:
        positions = []
        # input modules on the left
        if input_mods:
            y0 = -100.0 * (len(input_mods) - 1) / 2
            for i, m in enumerate(input_mods):
                positions.append({"id": f"IN::{m}",
                                  "position": {"x": -720.0, "y": y0 + 100.0 * i}})
        # output modules on the right
        if output_mods:
            y0 = -100.0 * (len(output_mods) - 1) / 2
            for i, m in enumerate(output_mods):
                positions.append({"id": f"OUT::{m}",
                                  "position": {"x": 720.0, "y": y0 + 100.0 * i}})
        # clock ring in the centre
        radius = 360.0
        clocks = sorted(CLOCK)
        for i, t in enumerate(clocks):
            theta = -math.pi / 2 + 2 * math.pi * i / len(clocks)
            positions.append({"id": t,
                              "position": {"x": radius * math.cos(theta),
                                           "y": radius * math.sin(theta)}})
    baked_state = {"version": 2, "positions": positions}
    baked = json.dumps(baked_state, separators=(",", ":"))
    html = html_path.read_text(encoding="utf-8")
    marker = "        let savedLayoutJson = null;\n"
    if marker not in html:
        fail(f"layout marker missing in {html_path}")
    html = html.replace(marker, "        const BAKED_LAYOUT = "
                        + baked + ";\n" + marker, 1)
    old = """        } else {
            // One-time fit at open"""
    new = """        } else if (typeof BAKED_LAYOUT !== 'undefined' && BAKED_LAYOUT) {
            setTimeout(function() {
                applyNetworkState(BAKED_LAYOUT);
                cy.resize();
                cy.fit(null, 120);
                showToast('Saved summary layout', 'success', {
                    label: 'Fit',
                    onClick: function() { cy.fit(null, 90); }
                });
                setTimeout(function() {
                    cy.resize();
                    cy.fit(null, 120);
                }, 1400);
                setTimeout(function() {
                    cy.resize();
                    cy.fit(null, 120);
                }, 1900);
            }, 250);
        } else {
            // One-time fit at open"""
    if old not in html:
        fail(f"open-view branch missing in {html_path}")
    html = html.replace(old, new, 1)
    html_path.write_text(html, encoding="utf-8")
    log(f"[206] baked layout from {LAYOUT_FILE if LAYOUT_FILE.exists() else 'generated ring'}"
        f" ({len(positions)} positions; fit on open)")


def descending_input_edges():
    """DN -> clock all-ACh boundary edges from the 209/210 descending lane."""
    table = (cs32.CLOCK_PATHS / "module-summary" / "descending-to-clock"
             / "tables" / "FM_shared_paths.csv")
    if not table.is_file():
        fail(f"missing descending shared table: {table}")
    src = pd.read_csv(table, dtype={"path": str})
    src = src[src.all_excitatory.astype(str).str.lower().eq("true")]
    src = src[src.shared_min_ratio_adj >= THRESHOLD]
    if src.empty:
        fail(f"no all-excitatory descending paths at {THRESHOLD*100:g} %")
    rows = []
    for r in src.itertuples(index=False):
        toks = r.path.split("->")
        first = next((i for i, t in enumerate(toks) if t in CLOCK), None)
        if first is None:
            fail(f"descending path reaches no clock: {r.path}")
        rows.append({"family": r.family, "clock": toks[first],
                     "path": "->".join(toks[:first + 1]), "n_hops": first})
    boundary = pd.DataFrame(rows).drop_duplicates("path")
    recs = []
    for clock, g in boundary.groupby("clock", sort=True):
        hops = Counter(int(x) for x in g.n_hops)
        hs = sorted(hops)
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        recs.append({
            "direction": "input", "module": "DN", "clock": clock,
            "source": "IN::DN", "target": clock,
            "weight": len(g), "n_paths": len(g),
            "hops_min": hs[0], "hops_max": hs[-1], "hops_label": label,
            "hop_distribution": "; ".join(f"{h} hops: {hops[h]}" for h in hs),
            "nt_type": "acetylcholine", "nt_consensus": "acetylcholine",
            "nt_agreement": "2/2",
            "nt_votes": "FAFB acetylcholine; MCNS acetylcholine",
            "edge_alpha": 1.0,
            "line_style": "dashed" if hs[0] > 1 else "solid",
            "edge_group": "All-ACh", "class": "all-ACh", "color": "#FFA500",
            "ratio": 0.0, "ratio_adj": 0.0,
            "hops_short": short_hops(label),
            "merged_from": "; ".join(sorted(g.family.unique())),
        })
    return pd.DataFrame(recs), len(src), len(boundary)


def ascending_input_edges():
    """AN -> clock all-ACh boundary edges from the 211/212 ascending lane."""
    table = (cs32.CLOCK_PATHS / "ascending" / "1pct" / "tables"
             / "input_FM_shared_paths.csv")
    if not table.is_file():
        fail(f"missing ascending shared table: {table}")
    src = pd.read_csv(table, dtype={"path": str})
    src = src[src.all_excitatory.astype(str).str.lower().eq("true")]
    src = src[src.shared_min_ratio_adj >= THRESHOLD]
    if src.empty:
        fail(f"no all-excitatory ascending paths at {THRESHOLD*100:g} %")
    rows = []
    for r in src.itertuples(index=False):
        toks = r.path.split("->")
        first = next((i for i, t in enumerate(toks) if t in CLOCK), None)
        if first is None:
            fail(f"ascending path reaches no clock: {r.path}")
        rows.append({"clock": toks[first],
                     "path": "->".join(toks[:first + 1]), "n_hops": first})
    boundary = pd.DataFrame(rows).drop_duplicates("path")
    recs = []
    for clock, g in boundary.groupby("clock", sort=True):
        hops = Counter(int(x) for x in g.n_hops)
        hs = sorted(hops)
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        recs.append({
            "direction": "input", "module": "AN", "clock": clock,
            "source": "IN::AN", "target": clock,
            "weight": len(g), "n_paths": len(g),
            "hops_min": hs[0], "hops_max": hs[-1], "hops_label": label,
            "hop_distribution": "; ".join(f"{h} hops: {hops[h]}" for h in hs),
            "nt_type": "acetylcholine", "nt_consensus": "acetylcholine",
            "nt_agreement": "2/2",
            "nt_votes": "FAFB acetylcholine; MCNS acetylcholine",
            "edge_alpha": 1.0,
            "line_style": "dashed" if hs[0] > 1 else "solid",
            "edge_group": "All-ACh", "class": "all-ACh", "color": "#FFA500",
            "ratio": 0.0, "ratio_adj": 0.0,
            "hops_short": short_hops(label),
            "merged_from": "",
        })
    return pd.DataFrame(recs), len(src), len(boundary)


def merge_dn(edges, paths):
    """Collapse the six descending output modules into one DN node."""
    mask = (edges.direction == "output") & edges.module.str.startswith(
        "descending_")
    dn_paths = paths[(paths.direction == "output")
                     & paths.module.str.startswith("descending_")]
    if dn_paths.empty:
        return edges
    base = edges.loc[mask].iloc[0].to_dict()
    recs = []
    for clock, g in dn_paths.groupby("clock", sort=True):
        hops = Counter(int(x) for x in g.n_hops)
        hs = sorted(hops)
        label = (f"{hs[0]} hops" if len(hs) == 1
                 else f"{hs[0]}–{hs[-1]} hops")
        rec = dict(base)
        rec.update({
            "module": "DN", "clock": clock, "n_paths": len(g),
            "weight": len(g), "hops_min": hs[0], "hops_max": hs[-1],
            "hops_label": label,
            "hop_distribution": "; ".join(
                f"{h} hops: {hops[h]}" for h in hs),
            "merged_from": "; ".join(sorted(g.module.unique())),
            "line_style": "dashed" if hs[0] > 1 else "solid",
        })
        recs.append(rec)
    return pd.concat([edges.loc[~mask], pd.DataFrame(recs)],
                     ignore_index=True)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.01)
    ap.add_argument("--lane", default="module-summary")
    args = ap.parse_args()
    configure(args.threshold, args.lane)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    log(f"[206] combined all-ACh module network at {THRESHOLD*100:g} % — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    src = pd.read_csv(TABLES / "allACh_edges.csv")
    paths = pd.read_csv(TABLES / "allACh_paths.csv")
    if src.empty:
        fail("no all-ACh summary edges")
    src = merge_dn(src, paths)
    dn_in, n_desc_full, n_desc_boundary = descending_input_edges()
    log(f"[206] descending DN -> clock: {n_desc_full} all-excitatory full "
        f"paths -> {n_desc_boundary} boundary paths / {len(dn_in)} clock edges")
    an_in, n_an_full, n_an_boundary = ascending_input_edges()
    log(f"[206] ascending AN -> clock: {n_an_full} all-excitatory full "
        f"paths -> {n_an_boundary} boundary paths / {len(an_in)} clock edges")
    src = pd.concat([src, dn_in, an_in], ignore_index=True)
    input_mods = sorted(src.loc[src.direction == "input", "module"].unique())
    output_mods = sorted(src.loc[src.direction == "output", "module"].unique())
    edges = src.copy()
    edges["line_style"] = ["dashed" if h > 1 else "solid"
                           for h in edges.hops_min]
    edges["source"] = [
        f"IN::{r.module}" if r.direction == "input" else r.clock
        for r in edges.itertuples(index=False)]
    edges["target"] = [
        r.clock if r.direction == "input" else f"OUT::{r.module}"
        for r in edges.itertuples(index=False)]
    edges["hops_short"] = edges.hops_label.map(short_hops)
    nodes = []
    for m in input_mods:
        nodes.append({"node": f"IN::{m}", "role": "source",
                      "color": INPUT_COLOR, "figure": True,
                      "label": MODULE_LABELS.get(m, m)})
    for t in sorted(CLOCK):
        nodes.append({"node": t, "role": "intermediate",
                      "color": COLORS[t], "figure": True, "label": t})
    for m in output_mods:
        nodes.append({"node": f"OUT::{m}", "role": "target",
                      "color": OUTPUT_COLOR, "figure": True,
                      "label": MODULE_LABELS.get(m, m)})
    nodes = pd.DataFrame(nodes)
    labels = {}
    for r in edges.itertuples(index=False):
        labels[(r.source, r.target)] = {
            "Hops": r.hops_short,
            "All-ACh paths": int(r.n_paths),
            "Hop distribution": r.hop_distribution,
            "DN families": (r.merged_from
                            if isinstance(getattr(r, "merged_from", None), str)
                            else ""),
        }
    note = (
        f"Combined all-ACh module network at {THRESHOLD*100:g} %: "
        f"{len(edges)} summary edges "
        f"over {int(edges.n_paths.sum()):,} all-ACh paths. Input-only modules "
        "are on the left, output modules on the right, and the 32 clock types "
        "in the centre; relays are removed. Edge label = hops (h; range if "
        "mixed), edge width = number of all-ACh paths, edge style = solid "
        "only when the edge has a 1-hop path and dashed when every path is "
        "> 1 hop; hover gives the hop distribution. "
        "Clock-presynaptic edges are ignored, and clock-clock hops are removed "
        "(input stops at the first clock, output starts at the last), and "
        "output is restricted to excitatory (ACh) clock sources. The seven "
        "descending families are merged into one DN module shown as two "
        "nodes: an input **DNs** node on the left carries the DN→clock edges "
        "(from the 209/210 lane, truncated at the first clock), and an output "
        "**DNs** node on the right carries the clock→DN edges. The ascending "
        "module AN is on the left and contributes its "
        f"all-excitatory AN→clock subset ({len(an_in)} clock edges / "
        f"{n_an_boundary} boundary paths from {n_an_full} all-exc shared "
        "paths); clock→AN has no exact FAFB+MCNS shared path and is not "
        "drawn (see `ascending/1pct/`). The per-DN pages remain the "
        "drill-down."
    )
    out_html = FIGS / "allACh_all_modules_summary.html"
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"All-ACh": set()},
         "shared_all": {"All-ACh": set()},
         "selected_all": set(), "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="All-ACh paths",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"All-ACh": "#FFA500"}, out_dir=FIGS)
    html = out_html.read_text(encoding="utf-8")
    html = html.replace("</body>", hop_script() + "</body>")
    spec = json.dumps(legend_spec(), separators=(",", ":"))
    patched, n = re.subn(r"const edgeLegendSpec = \[.*?\];",
                         f"const edgeLegendSpec = {spec};", html, count=1,
                         flags=re.S)
    if n != 1:
        fail(f"edge legend spec not found in {out_html}")
    out_html.write_text(patched, encoding="utf-8")
    bake_positions(out_html, input_mods, output_mods)
    edges.to_csv(TABLES / "allACh_combined_edges.csv", index=False)
    nodes.to_csv(TABLES / "allACh_combined_nodes.csv", index=False)
    summary = pd.DataFrame([
        ("modules", len(set(input_mods) | set(output_mods))),
        ("input_modules", len(input_mods)),
        ("input_only_modules", len([m for m in input_mods if m not in output_mods])),
        ("output_modules", len(output_mods)),
        ("reciprocal_modules", 0),
        ("clock_types", len(CLOCK)),
        ("summary_edges", len(edges)),
        ("all_ACh_paths", int(edges.n_paths.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "allACh_combined_summary.csv", index=False)
    readme = LANE / "README.md"
    dn_out_paths = int(edges.loc[edges.target == 'OUT::DN', 'n_paths'].sum())
    dn_in_paths = int(edges.loc[edges.source == 'IN::DN', 'n_paths'].sum())
    an_paths = int(edges.loc[edges.source == 'IN::AN', 'n_paths'].sum())
    block = (
        "\n\n## Combined all-module network\n\n"
        "`figures/allACh_all_modules_summary.html` combines all modules with "
        f"at least one boundary all-ACh path: {len(input_mods)} "
        "input modules on the left, the 32 clock types in the centre, and "
        f"{len(output_mods)} output modules on the right. The seven "
        "`descending_*` families are merged into one **DN** module shown as "
        "two nodes: the input **DNs** node carries the DN→clock edges "
        "(from the `209`/`210` production) and the output **DNs** node "
        "carries the clock→DN edges. "
        f"**{len(nodes)} nodes / {len(edges)} edges / "
        f"{int(edges.n_paths.sum()):,} paths**. The input **DNs** node "
        f"carries **{int((edges.source == 'IN::DN').sum())} DN→clock edges / "
        f"{dn_in_paths:,} paths** (from {n_desc_boundary} boundary paths out "
        f"of {n_desc_full} all-excitatory full paths, truncated at the first "
        "clock and deduplicated); the output **DNs** node carries "
        f"**{int((edges.target == 'OUT::DN').sum())} clock→DN edges / "
        f"{dn_out_paths:,} paths**. The ascending module **AN** sits on "
        f"the left with **{int((edges.source == 'IN::AN').sum())} AN→clock "
        f"edges / {an_paths} paths** — its all-excitatory subset "
        f"({n_an_boundary} boundary paths from {n_an_full} all-exc shared "
        "paths); clock→AN has no exact FAFB+MCNS shared path and is not "
        "drawn. Edge labels are compact hops (`4h`, "
        "`4–7h`), width = all-ACh path count, style = solid when the edge has "
        "a 1-hop path and dashed when every path is > 1 hop. The "
        "manual node arrangement is baked from `module-summary-layout-bak.json` "
        "(40 saved positions + three generated: `IN::AN`, `IN::DN`, `OUT::FB`). "
        "Type-level heatmaps: `type-heatmap/README.md`. Tables: "
        "`tables/allACh_combined_{edges,nodes,summary}.csv`.\n\n"
        "## Related subfolders\n\n"
        "- `all-excitatory-proportions/` (`208`) — per-module input/output "
        "share of all-excitatory paths over the *full* shared 1 % set, before "
        "clock-boundary truncation and the excitatory-clock filter.\n"
        "- `descending-to-clock/` (`209`/`210`) — the reciprocal descending DN "
        "→ clock production; its seven families are pooled into the `DN` "
        "input row of the summary above and supply the combined page's "
        "DN→clock edges. The per-module pages remain clock→module output-only.\n"
        "- `../ascending/1pct/` (`211`–`213`) — the AN module: 719 exact F/M "
        "shared AN→clock paths, the clock→AN per-volume tables and 2-hop "
        "backbone, and the two AN networks. The combined page draws only AN's "
        "all-excitatory subset.\n")
    if readme.is_file() and LANE_NAME == "module-summary":
        text = readme.read_text()
        marker = "\n## Combined all-module network\n"
        if marker in text:
            text = text.split(marker)[0].rstrip()
        readme.write_text(text + block)
    log(f"[206] {len(edges)} edges / {int(edges.n_paths.sum())} paths / "
        f"{len(nodes)} nodes -> {out_html}")
    log("[206] DONE")


if __name__ == "__main__":
    main()
