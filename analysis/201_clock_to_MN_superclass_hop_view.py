#!/usr/bin/env python
"""201 - superclass x hop-layer view of the strict clock->DN paths.

Question
    The direct clock->DN edges hide the intermediate neurons. Add an
    additional, acyclic view that aggregates each intermediate hop position
    by MCNS superclass (cb_intrinsic / descending / ascending / vnc), with
    clock relays as a separate class.

Inputs
    data/clock-paths-32types/clock-to-MN_all-excitatory/tables/10_strict_paths.csv
    DROCAT datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv
      (type -> superclass)

Outputs
    data/clock-paths-32types/clock-to-MN_all-excitatory/
      tables/11_superclass_hop_nodes.csv
      tables/12_superclass_hop_edges.csv
      tables/13_superclass_hop_paths.csv
      tables/14_superclass_hop_relay_map.csv
      tables/15_superclass_hop_summary.csv
      figures/clock-to-MN_all-excitatory_superclass-hop_network.html
      figures/clock-to-MN_all-excitatory_superclass-hop_network_preview.png
    records/2026-11-02_type_mapper-clock-to-MN-superclass-hop/

Rule
    Each path token at intermediate position h becomes H<h> · <class>;
    consecutive positions are not collapsed. Clock relays (LNd_CRY+,
    LNd_CRY-) are their own class. Edges only move from clock/Hh to Hh+1
    or Hh to DN, so the graph is acyclic. Node color = superclass; edge
    width = strict path count; no on-edge hop labels.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402
import _clock_network_32types_support as cs32  # noqa: E402

ROOT = be.PROJECT
OUT = ROOT / "data" / "clock-paths-32types" / "clock-to-MN_all-excitatory"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PATHS = TABLES / "10_strict_paths.csv"
RECORD = be.new_record("type_mapper-clock-to-MN-superclass-hop")
NEURON = (be.DATASETS / "male-cns_v1_0"
          / "male-cns_v1_0_allneurons_neuron_df.csv")

CLOCK_COLOR = "#9CA3AF"
DN_COLOR = "#4C72B0"
CLASS_COLORS = {
    "cb_intrinsic": "#7C3AED",
    "descending_neuron": "#D97706",
    "ascending_neuron": "#059669",
    "vnc_intrinsic": "#DC2626",
    "clock_relay": "#EC4899",
}
CLASS_LABEL = {
    "cb_intrinsic": "cb_intrinsic",
    "descending_neuron": "descending",
    "ascending_neuron": "ascending",
    "vnc_intrinsic": "vnc_intrinsic",
    "clock_relay": "clock relay",
}
CLASS_ORDER = ["cb_intrinsic", "descending_neuron", "ascending_neuron",
               "vnc_intrinsic", "clock_relay"]
CLASS_SHORT = {
    "cb_intrinsic": "cb",
    "descending_neuron": "desc",
    "ascending_neuron": "asc",
    "vnc_intrinsic": "vnc",
    "clock_relay": "relay",
}


def fail(msg):
    raise SystemExit(f"[201] {msg}")


def log(*a):
    print("[201]", *a, flush=True)


def load():
    s = pd.read_csv(PATHS, dtype=str)
    if len(s) != 77:
        fail(f"expected 77 strict paths, got {len(s)}")
    nd = pd.read_csv(NEURON, usecols=["type", "superclass"], dtype=str)
    nd = nd.drop_duplicates("type")
    sc = dict(zip(nd.type, nd.superclass))
    clocks = set(s.source_clock)
    dns = set(s.target_dn)
    return s, sc, clocks, dns


def build(s, sc, clocks, dns):
    node_paths = Counter()
    node_relays = defaultdict(Counter)
    edges = Counter()
    path_rows = []
    relay_rows = defaultdict(lambda: {"occ": 0, "layers": set(),
                                      "sources": set(), "targets": set(),
                                      "class": None})
    max_mid = 0

    def group_of(x):
        if x in clocks:
            return "Clock"
        if x in dns:
            return "ACh DN"
        return relay_rows[x]["class"]

    for r in s.itertuples(index=False):
        toks = r.path.split("->")
        source, target = toks[0], toks[-1]
        mids = toks[1:-1]
        max_mid = max(max_mid, len(mids))
        seq_nodes = [source]
        seq_classes = []
        for h, x in enumerate(mids, 1):
            cls = "clock_relay" if x in clocks else sc.get(x)
            if cls is None or pd.isna(cls):
                fail(f"no superclass for relay {x}")
            node = f"H{h} · {CLASS_LABEL[cls]}"
            seq_nodes.append(node)
            seq_classes.append(f"H{h} · {cls}")
            node_paths[node] += 1
            node_relays[node][x] += 1
            rr = relay_rows[x]
            rr["occ"] += 1
            rr["layers"].add(f"H{h}")
            rr["sources"].add(source)
            rr["targets"].add(target)
            rr["class"] = cls
        seq_nodes.append(target)
        path_rows.append(dict(
            path=r.path, source_clock=source, target_dn=target,
            n_hops=int(r.hops), n_intermediates=len(mids),
            class_sequence=" -> ".join([source] + seq_classes + [target]),
            layer_sequence=" -> ".join(seq_nodes)))
        for a, b in zip(seq_nodes, seq_nodes[1:]):
            edges[(a, b)] += 1

    # Node table
    clock_paths = s.groupby("source_clock").size().to_dict()
    dn_paths = s.groupby("target_dn").size().to_dict()
    node_rows = []
    for clk in sorted(clocks):
        node_rows.append(dict(
            node=clk, layer="Clock", group="Clock", label=clk,
            color=cs32.normalized_clock_colors()[clk],
            degree=sum(1 for (a, b) in edges if a == clk or b == clk),
            weighted_degree=int(clock_paths.get(clk, 0)),
            n_relay_types=0, top_relays="",
            detail=f"{int(clock_paths.get(clk, 0))} strict paths"))
    for node, n in sorted(node_paths.items(),
                          key=lambda kv: (int(kv[0].split()[0][1:]),
                                          CLASS_ORDER.index(
                                              next(c for c in CLASS_ORDER
                                                   if CLASS_LABEL[c] in kv[0])))):
        layer = int(node.split()[0][1:])
        cls = next(c for c in CLASS_ORDER if CLASS_LABEL[c] in node)
        top = "; ".join(f"{k} ({v})" for k, v in
                        node_relays[node].most_common(3))
        node_rows.append(dict(
            node=node, layer=f"H{layer}", group=cls,
            label=node, color=CLASS_COLORS[cls],
            degree=sum(1 for (a, b) in edges if a == node or b == node),
            weighted_degree=int(n), n_relay_types=len(node_relays[node]),
            top_relays=top,
            detail=(f"H{layer} {cls}: {len(node_relays[node])} relay types; "
                    f"{int(n)} paths; top {top}")))
    for dn in sorted(dns):
        node_rows.append(dict(
            node=dn, layer="DN", group="ACh DN", label=dn, color=DN_COLOR,
            degree=sum(1 for (a, b) in edges if b == dn),
            weighted_degree=int(dn_paths.get(dn, 0)),
            n_relay_types=0, top_relays="",
            detail=f"ACh DN; {int(dn_paths.get(dn, 0))} strict paths"))
    nodes = pd.DataFrame(node_rows)

    # Edge table
    edge_rows = []
    for (a, b), w in edges.items():
        sa = next((r for r in node_rows if r["node"] == a), None)
        sb = next((r for r in node_rows if r["node"] == b), None)
        if sa is None or sb is None:
            fail(f"edge endpoint not in nodes: {a} -> {b}")
        edge_rows.append(dict(
            source=a, target=b, weight=int(w), color="#6B7280",
            edge_group="Strict path transition", line_style="solid",
            source_group=sa["group"], target_group=sb["group"],
            source_layer=sa["layer"], target_layer=sb["layer"],
            source_class=sa["group"], target_class=sb["group"]))
    edf = pd.DataFrame(edge_rows)
    if len(nodes) != 24 or len(edf) != 42 or max_mid != 6:
        fail(f"graph is {len(nodes)} nodes / {len(edf)} edges / max mid {max_mid}")

    # Acyclic gate: every edge moves forward in layer order.
    def lnum(n):
        if n in clocks:
            return 0
        if n in dns:
            return max_mid + 1
        return int(n.split()[0][1:])

    back = [(r.source, r.target) for r in edf.itertuples(index=False)
            if lnum(r.target) <= lnum(r.source)]
    if back:
        fail(f"non-forward edges: {back[:5]}")

    paths = pd.DataFrame(path_rows)
    relays = pd.DataFrame([dict(
        relay_type=k, superclass=v["class"], n_occurrences=v["occ"],
        layers=";".join(sorted(v["layers"])),
        source_clocks=";".join(sorted(v["sources"])),
        target_DNs=";".join(sorted(v["targets"]))) for k, v in relay_rows.items()])
    return nodes, edf, paths, relays, max_mid


def labels(edf):
    out = {}
    for r in edf.itertuples(index=False):
        out[(r.source, r.target)] = {
            "strict paths": int(r.weight),
            "transition": f"{r.source_layer} -> {r.target_layer}",
            "classes": f"{r.source_class} -> {r.target_class}",
        }
    return out


def positions(nodes, max_mid):
    clocks = [r.node for r in nodes.itertuples() if r.layer == "Clock"]
    dns = [r.node for r in nodes.itertuples() if r.layer == "DN"]
    out = {}
    for i, n in enumerate(clocks):
        out[n] = {"x": 0, "y": (i - (len(clocks) - 1) / 2) * 85}
    for h in range(1, max_mid + 1):
        layer = [r.node for r in nodes.itertuples() if r.layer == f"H{h}"]
        layer.sort(key=lambda n: (next(i for i, c in enumerate(CLASS_ORDER)
                                       if CLASS_LABEL[c] in n)))
        for j, n in enumerate(layer):
            out[n] = {"x": 260 + (h - 1) * 230,
                      "y": (j - (len(layer) - 1) / 2) * 120}
    for i, n in enumerate(dns):
        out[n] = {"x": 260 + max_mid * 230,
                  "y": (i - (len(dns) - 1) / 2) * 110}
    return out


def render(nodes, edf, labels_, node_groups, max_mid):
    note = (
        "Superclass × hop-layer aggregation of the 77 strict ACh clock→DN "
        "paths. Each Hh · class node aggregates every relay at intermediate "
        "position h with that MCNS superclass; clock relays are a separate "
        "class. Edges only move forward (clocks → H1 … H6 → DN), so the view "
        "is acyclic. Node color = superclass; edge width = strict path count; "
        "no on-edge hop labels. Conservation gate (15/15) and per-pair values "
        "remain in the primary page/tables.")
    vp = VisualizePath(
        path_file=edf, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout="dagre",
        edgeN_limit=5000, save_data_matrices=False,
        network_node_universe=nodes["node"].tolist(),
        network_node_colors={r.node: r.color for r in nodes.itertuples()},
        network_node_labels={
            r.node: (f"{r.node.split()[0]} · {CLASS_SHORT[r.group]}"
                     if r.layer.startswith("H") else r.label)
            for r in nodes.itertuples()
        },
        node_dataset_info={
            r.node: {"Superclass layer": r.detail}
            for r in nodes.itertuples()
            if r.layer.startswith("H")
        },
        node_groups=node_groups,
        network_role_legend=False, edge_labels=labels_,
        edge_group_legend=[{"label": "Strict path transition",
                            "color": "#6B7280"}],
        metric_option_label="Strict ACh paths",
        edge_weight_label="strict paths",
        metric_note=note, min_node_size=32, max_node_size=90,
        min_font_size=10, max_font_size=16, edge_label_font_size=9,
        min_edge_width=0.5, max_edge_width=12, edge_width_scale="log",
    )
    vp.dagre_rank_dir = "LR"
    vp.base_filename = "clock-to-MN_all-excitatory_superclass-hop"
    vp.build_network()
    page = Path(vp.create_network() or "")
    if not (page.is_file() and page.stat().st_size > 100_000):
        fail(f"page missing: {page}")
    html = page.read_text(encoding="utf-8")
    html = html.replace(
        "<title>Neural Pathway Network - Selected Paths</title>",
        "<title>Clock → superclass hop layers → DN</title>", 1)
    html = html.replace(
        '<option value="ratio">Connection Ratio</option>',
        '<option value="ratio" disabled>Connection Ratio (N/A)</option>', 1)
    anchor = "cy.layout(initialLayout).run();"
    if html.count(anchor) != 1:
        fail("initial-layout anchor missing")
    pos = positions(nodes, max_mid)
    snippet = (
        anchor + "\n\n        const PRESERVED_NODE_POSITIONS = "
        + json.dumps(pos, separators=(",", ":")) + ";\n"
        "        function applyPreservedPositions() {\n"
        "            Object.keys(PRESERVED_NODE_POSITIONS).forEach(function(id) {\n"
        "                const node = cy.getElementById(id);\n"
        "                if (node.length > 0) { node.position(PRESERVED_NODE_POSITIONS[id]); }\n"
        "            });\n"
        "        }\n"
        "        applyPreservedPositions();\n"
        "        cy.one('layoutstop', function() { applyPreservedPositions(); cy.fit(null, 40); });\n"
        "        cy.fit(null, 40);\n"
        "        setTimeout(function() {\n"
        "            var saved = null;\n"
        "            try { saved = localStorage.getItem(LAYOUT_STORAGE_KEY); } catch (e) {}\n"
        "            if (!saved) { applyPreservedPositions(); cy.fit(null, 120); }\n"
        "        }, 1500);\n")
    html = html.replace(anchor, snippet, 1)
    banner = (
        '<div id="superclassBanner" style="position:absolute;top:14px;'
        'left:50%;transform:translateX(-50%);z-index:20;background:rgba(255,255,255,0.94);'
        'border:1px solid #d1d5db;border-radius:6px;padding:6px 12px;'
        'font:600 13px Arial,sans-serif;color:#111827;white-space:nowrap;">'
        '77 strict ACh paths · 6 clocks · H1–H6 superclass layers · '
        '14 class-layer nodes · 4 ACh DNs · 42 transitions</div>')
    if html.count('<div id="cy">') != 1:
        fail("canvas anchor missing")
    html = html.replace('<div id="cy">', '<div id="cy">' + banner, 1)
    setup = (
        "<script>(function(){function paint(){try{"
        "if(typeof cy==='undefined')return;"
        "cy.nodes().addClass('labels-outside');"
        "}catch(e){}}"
        "if(document.readyState==='complete'){setTimeout(paint,900);}"
        "else{window.addEventListener('load',function(){setTimeout(paint,900);});}"
        "})();</script>")
    html = html.replace("</body>", setup + "</body>", 1)
    css = "<style>#hoverInfo{left:auto !important;right:12px !important;}</style>"
    html = html.replace("</head>", css + "</head>", 1)
    page.write_text(html, encoding="utf-8")
    if "PRESERVED_NODE_POSITIONS" not in html or "superclassBanner" not in html:
        fail("layout/banner not written")
    return page


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    s, sc, clocks, dns = load()
    nodes, edf, paths, relays, max_mid = build(s, sc, clocks, dns)
    nodes.to_csv(TABLES / "11_superclass_hop_nodes.csv", index=False)
    edf.to_csv(TABLES / "12_superclass_hop_edges.csv", index=False)
    paths.to_csv(TABLES / "13_superclass_hop_paths.csv", index=False)
    relays.sort_values(["superclass", "n_occurrences", "relay_type"],
                       ascending=[True, False, True]).to_csv(
        TABLES / "14_superclass_hop_relay_map.csv", index=False)
    summary = [
        dict(metric="strict_ACh_paths", value=77),
        dict(metric="clocks", value=6),
        dict(metric="ACh_DNs", value=4),
        dict(metric="intermediate_layers", value=max_mid),
        dict(metric="class_layer_nodes", value=int(
            sum(1 for r in nodes.itertuples() if r.layer.startswith("H")))),
        dict(metric="network_nodes", value=int(len(nodes))),
        dict(metric="network_edges", value=int(len(edf))),
        dict(metric="relay_types", value=int(len(relays))),
        dict(metric="clock_relay_types", value=int(
            sum(1 for c in relays.superclass if c == "clock_relay"))),
        dict(metric="max_intermediates", value=int(paths.n_intermediates.max())),
        dict(metric="min_intermediates", value=int(paths.n_intermediates.min())),
        dict(metric="acyclic", value=True),
    ]
    pd.DataFrame(summary).to_csv(
        TABLES / "15_superclass_hop_summary.csv", index=False)

    node_groups = [
        {"name": "Clock", "label": "Clock", "color": CLOCK_COLOR},
        {"name": "cb_intrinsic", "label": "cb_intrinsic",
         "color": CLASS_COLORS["cb_intrinsic"]},
        {"name": "descending_neuron", "label": "descending_neuron",
         "color": CLASS_COLORS["descending_neuron"]},
        {"name": "ascending_neuron", "label": "ascending_neuron",
         "color": CLASS_COLORS["ascending_neuron"]},
        {"name": "vnc_intrinsic", "label": "vnc_intrinsic",
         "color": CLASS_COLORS["vnc_intrinsic"]},
        {"name": "clock_relay", "label": "clock_relay",
         "color": CLASS_COLORS["clock_relay"]},
        {"name": "ACh DN", "label": "ACh DN", "color": DN_COLOR},
    ]
    page = render(nodes, edf, labels(edf), node_groups, max_mid)
    manifest = dict(
        script="analysis/201_clock_to_MN_superclass_hop_view.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="superclass x hop layer; acyclic; no on-edge hop labels",
        strict_paths=77,
        nodes=int(len(nodes)),
        edges=int(len(edf)),
        class_layer_nodes=int(sum(1 for r in nodes.itertuples()
                                  if r.layer.startswith("H"))),
        max_intermediates=int(paths.n_intermediates.max()),
        page=str(page.relative_to(ROOT)),
        record=str(RECORD.relative_to(ROOT)),
    )
    (OUT / "superclass_hop_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()
