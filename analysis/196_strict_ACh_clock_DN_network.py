#!/usr/bin/env python
"""196 - visualize the 77 strict ACh clock->ACh-DN paths.

Question
    The excitatory-output page (`195`) reports 77 strict ACh-only typed
    clock->DN paths across six clocks. The user asks to visualize this
    part: which clocks reach which ACh DNs, how many strict paths per pair,
    and what relay types carry them.

Inputs
    data/processed/clock_ame12_glutI/typed_paths_glutI.csv
    data/processed/clock_ame12_glutI/dn_mn_glutI.csv

Outputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      strict-ACh-clock-DN/
        README.md, manifest.json
        tables/01_strict_clock_DN_edges.csv   (15 pairs)
        tables/02_strict_paths.csv            (77 paths)
        tables/03_relay_usage.csv             (107 relays)
        tables/04_summary_nodes.csv           (10)
        tables/05_summary_edges.csv           (15)
        tables/06_relay_nodes.csv             (115)
        tables/07_relay_edges.csv             (169)
        tables/08_summary.csv
        tables/09_hop_summary.csv
        figures/strict_ACh_clock_DN_summary_network.html
        figures/strict_ACh_clock_DN_summary_network_preview.png
        figures/strict_ACh_clock_DN_relay_network.html
        figures/strict_ACh_clock_DN_relay_network_preview.png
    records/2026-11-02_type_mapper-strict-ACh-clock-DN/

Rule
    Strict ACh-only typed paths from `190`/`191` whose target is an ACh
    DN (DN NT = ACh; MN transmitters are irrelevant here because the paths
    end at the DN). All hops are ACh. The summary page aggregates the 77
    paths to their 15 clock->DN pairs; the relay page keeps every unique
    edge of the 77 complete paths (no edge intersection).
"""
from __future__ import annotations

import json
import math
import re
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
GLUT = be.PROCESSED / "clock_ame12_glutI"
E_ROOT = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
          / "shared-leg-excitatory-network")
OUT = E_ROOT / "strict-ACh-clock-DN"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.new_record("type_mapper-strict-ACh-clock-DN")

CLOCK_COLOR = None
DN_COLOR = "#4C72B0"
RELAY_COLOR = "#9CA3AF"
EDGE_COLOR = "#0F766E"


def fail(msg):
    raise SystemExit(f"[196] {msg}")


def log(*a):
    print("[196]", *a, flush=True)


def load_paths():
    t = pd.read_csv(GLUT / "typed_paths_glutI.csv")
    t["strict_ACh"] = t.strict_ACh.astype(str).str.lower() == "true"
    mn = pd.read_csv(GLUT / "dn_mn_glutI.csv")
    mn["banc_supported"] = (mn.banc_supported.astype(str).str.lower()
                            == "true")
    e_dns = set(mn[(mn.banc_supported) & (mn.dn_sign == "E")].dn_type)
    s = t[(t.strict_ACh) & (t.target_dn.isin(e_dns))].copy()
    s["hops"] = s.path.str.count("->")
    if len(s) != 77:
        fail(f"expected 77 strict paths, got {len(s)}")
    return s, e_dns


def pair_summary(s):
    g = (s.groupby(["source_clock", "target_dn"], as_index=False)
         .agg(n_paths=("path", "size"),
              hops_min=("hops", "min"),
              hops_median=("hops", "median"),
              hops_max=("hops", "max"),
              best_min_ratio_adj=("min_ratio_adj", "max")))
    return g.sort_values(["source_clock", "target_dn"])


def relay_usage(s):
    rows = []
    usage = defaultdict(list)
    targets = defaultdict(set)
    for r in s.itertuples(index=False):
        toks = r.path.split("->")
        for i, x in enumerate(toks[1:-1], start=1):
            usage[x].append((r.source_clock, r.target_dn, i, r.path))
            targets[x].add(r.target_dn)
    for node, us in usage.items():
        rows.append(dict(
            node=node,
            n_paths=len({u[3] for u in us}),
            source_clocks=";".join(sorted({u[0] for u in us})),
            target_DNs=";".join(sorted(targets[node])),
            hop_min=min(u[2] for u in us),
            hop_max=max(u[2] for u in us),
            n_occurrences=len(us),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["n_paths", "node"], ascending=[False, True]))


def topology(s):
    edges = Counter()
    edge_sources = defaultdict(set)
    edge_targets = defaultdict(set)
    node_paths = Counter()
    for r in s.itertuples(index=False):
        toks = r.path.split("->")
        for x in toks:
            node_paths[x] += 1
        for a, b in zip(toks, toks[1:]):
            edges[(a, b)] += 1
            edge_sources[(a, b)].add(r.source_clock)
            edge_targets[(a, b)].add(r.target_dn)
    return edges, edge_sources, edge_targets, node_paths


def write_summary_tables(g, s, relays, hops):
    g.to_csv(TABLES / "01_strict_clock_DN_edges.csv", index=False)
    s[["path", "source_clock", "target_dn", "hops", "min_ratio_adj",
       "min_weight", "strict_ACh", "E_compatible", "signs"]].to_csv(
        TABLES / "02_strict_paths.csv", index=False)
    relays.to_csv(TABLES / "03_relay_usage.csv", index=False)
    hops.to_csv(TABLES / "09_hop_summary.csv", index=False)


def summary_nodes(g, e_dns, clock_colors):
    rows = []
    for clk, r in (g.groupby("source_clock").n_paths.sum()
                   .sort_values(ascending=False).items()):
        rows.append(dict(node=clk, layer="Strict E clock", label=clk,
                         color=clock_colors[clk], degree=int((g.source_clock == clk).sum()),
                         weighted_degree=int(r),
                         detail=f"{int(r)} strict paths"))
    for dn, r in (g.groupby("target_dn").n_paths.sum()
                  .sort_values(ascending=False).items()):
        rows.append(dict(node=dn, layer="ACh DN", label=dn, color=DN_COLOR,
                         degree=int((g.target_dn == dn).sum()),
                         weighted_degree=int(r),
                         detail=f"ACh; {int(r)} strict paths"))
    return pd.DataFrame(rows)


def summary_edges(g, layer_of):
    e = g.rename(columns={"source_clock": "source", "target_dn": "target",
                          "n_paths": "weight",
                          "best_min_ratio_adj": "ratio_adj"}).copy()
    e["color"] = EDGE_COLOR
    e["edge_group"] = "Strict ACh path"
    e["line_style"] = "solid"
    e["source_group"] = e.source.map(layer_of)
    e["target_group"] = e.target.map(layer_of)
    return e[["source", "target", "weight", "ratio_adj", "color", "edge_group",
              "line_style", "source_group", "target_group"]]


def relay_nodes(s, edges, node_paths, targets, clock_colors):
    nodes = set(node_paths)
    sources = set(s.source_clock)
    relay = nodes - sources - targets
    rows = []
    for node in sorted(nodes):
        if node in sources:
            layer, color = "Source clock", clock_colors[node]
        elif node in targets:
            layer, color = "ACh DN", DN_COLOR
        else:
            layer, color = "Relay", RELAY_COLOR
        deg = sum(1 for (a, b) in edges if a == node or b == node)
        rows.append(dict(node=node, layer=layer, label=node, color=color,
                         degree=deg, weighted_degree=int(node_paths[node]),
                         detail=f"{int(node_paths[node])} path occurrences"))
    return pd.DataFrame(rows), relay


def relay_edges(edges, edge_sources, edge_targets, layer_of):
    rows = []
    for (a, b), n in sorted(edges.items()):
        rows.append(dict(
            source=a, target=b, weight=int(n), color=EDGE_COLOR,
            edge_group="Strict ACh edge", line_style="solid",
            source_group=layer_of[a], target_group=layer_of[b],
            source_clocks=";".join(sorted(edge_sources[(a, b)])),
            target_DNs=";".join(sorted(edge_targets[(a, b)])),
        ))
    return pd.DataFrame(rows)


def edge_labels_summary(g):
    out = {}
    for r in g.itertuples(index=False):
        out[(r.source_clock, r.target_dn)] = {
            "strict ACh paths": int(r.n_paths),
            "hops": f"{int(r.hops_min)}-{int(r.hops_max)} "
                    f"(median {r.hops_median:g})",
            "best adj ratio": float(r.best_min_ratio_adj),
            "all hops": "ACh",
        }
    return out


def best_bipartite_order(g):
    """Order clocks/DNs to minimise straight-edge crossings (6! x 4!)."""
    import itertools
    clocks = sorted(g.source_clock.unique())
    dns = sorted(g.target_dn.unique())
    pairs = set(zip(g.source_clock, g.target_dn))

    def crossings(co, do):
        ci = {c: i for i, c in enumerate(co)}
        di = {d: i for i, d in enumerate(do)}
        es = [(ci[c], di[d]) for c, d in pairs]
        n = 0
        for x in range(len(es)):
            for y in range(x + 1, len(es)):
                a, b = es[x]
                c, d = es[y]
                if a == c or b == d:
                    continue
                if (a - c) * (b - d) < 0:
                    n += 1
        return n

    best = None
    for co in itertools.permutations(clocks):
        for do in itertools.permutations(dns):
            n = crossings(co, do)
            if best is None or n < best[0]:
                best = (n, co, do)
    return list(best[1]), list(best[2])


def positions_summary(g):
    clocks, dns = best_bipartite_order(g)
    out = {}
    for i, n in enumerate(clocks):
        out[n] = {"x": 0, "y": (i - (len(clocks) - 1) / 2) * 90}
    for i, n in enumerate(dns):
        out[n] = {"x": 430, "y": (i - (len(dns) - 1) / 2) * 120}
    return out


def inject_positions(html, pos):
    anchor = "cy.layout(initialLayout).run();"
    if html.count(anchor) != 1:
        fail("initial-layout anchor missing")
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
    return html.replace(anchor, snippet, 1)


def patch_common(html, title, needle):
    html = html.replace(
        "<title>Neural Pathway Network - Selected Paths</title>",
        f"<title>{title}</title>", 1)
    html = html.replace(
        '<option value="ratio">Connection Ratio</option>',
        '<option value="ratio" disabled>Connection Ratio (N/A)</option>', 1)
    ratio_line = ("if (data.ratio_adj !== undefined && data.ratio_adj !== null"
                  " && !isNaN(data.ratio_adj)) {")
    ratio_patch = ("if (data.ratio_adj !== undefined && data.ratio_adj !== null"
                   " && !isNaN(data.ratio_adj) && String(data.direction || '')"
                   ".indexOf('DN->MN') !== 0) {")
    if html.count(ratio_line) == 1:
        html = html.replace(ratio_line, ratio_patch, 1)
    if needle not in html:
        fail(f"page lacks {needle!r}")
    return html


def render_summary(nodes, edges, labels, pos, note, node_groups, clock_colors):
    vp = VisualizePath(
        path_file=edges, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout="dagre",
        edgeN_limit=5000, save_data_matrices=False,
        network_node_universe=nodes["node"].tolist(),
        network_node_colors={r.node: r.color for r in nodes.itertuples()},
        network_node_labels={r.node: r.label for r in nodes.itertuples()},
        node_groups=node_groups,
        network_role_legend=False, edge_labels=labels,
        edge_group_legend=[{"label": "Strict ACh path", "color": EDGE_COLOR}],
        metric_option_label="Strict ACh paths",
        edge_weight_label="strict paths",
        metric_note=note, min_node_size=34, max_node_size=84,
        min_font_size=9, max_font_size=15, edge_label_font_size=9,
        min_edge_width=0.8, max_edge_width=12, edge_width_scale="linear",
    )
    vp.dagre_rank_dir = "LR"
    vp.base_filename = "strict_ACh_clock_DN_summary"
    vp.build_network()
    page = Path(vp.create_network() or "")
    if not (page.is_file() and page.stat().st_size > 100_000):
        fail(f"summary page missing: {page}")
    html = page.read_text(encoding="utf-8")
    html = patch_common(html, "Strict ACh clock -> DN paths", "strict ACh-only")
    html = inject_positions(html, pos)
    banner = (
        '<div id="strictSummaryBanner" style="position:absolute;top:14px;'
        'left:50%;transform:translateX(-50%);z-index:20;background:rgba(255,255,255,0.94);'
        'border:1px solid #d1d5db;border-radius:6px;padding:6px 12px;'
        'font:600 13px Arial,sans-serif;color:#111827;white-space:nowrap;">'
        '77 strict ACh-only paths · 6 clocks · 4 ACh DNs · 15 clock→DN pairs · '
        'hops 4–7</div>')
    if html.count('<div id="cy">') != 1:
        fail("canvas anchor missing")
    html = html.replace('<div id="cy">', '<div id="cy">' + banner, 1)
    setup = (
        "<script>(function(){function setup(){try{"
        "if(typeof cy==='undefined')return;"
        "cy.nodes().addClass('labels-outside');"
        "}catch(e){}}"
        "if(document.readyState==='complete'){setTimeout(setup,900);}"
        "else{window.addEventListener('load',function(){setTimeout(setup,900);});}"
        "})();</script>")
    html = html.replace("</body>", setup + "</body>", 1)
    page.write_text(html, encoding="utf-8")
    if "PRESERVED_NODE_POSITIONS" not in html or "strictSummaryBanner" not in html:
        fail("summary layout/banner not written")
    return page


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    s, e_dns = load_paths()
    clock_colors = cs32.normalized_clock_colors()
    g = pair_summary(s)
    relays = relay_usage(s)
    hops = (s.hops.value_counts().sort_index()
            .rename_axis("hops").reset_index(name="n_paths"))
    write_summary_tables(g, s, relays, hops)
    if len(g) != 15 or g.n_paths.sum() != 77:
        fail(f"summary pairs {len(g)} / paths {int(g.n_paths.sum())}")
    if len(relays) != 107:
        fail(f"expected 107 relay types, got {len(relays)}")

    sn = summary_nodes(g, e_dns, clock_colors)
    layer_of = {}
    for r in sn.itertuples():
        layer_of[r.node] = r.layer
    se = summary_edges(g, layer_of)
    sn.to_csv(TABLES / "04_summary_nodes.csv", index=False)
    se.to_csv(TABLES / "05_summary_edges.csv", index=False)
    summary_note = (
        "77 strict ACh-only typed clock->DN paths from 6 clocks to 4 ACh "
        "DNs. Edge width = strict path count; all hops are ACh; hop range "
        "4-7. The full 77-path table and the 115-node / 169-edge relay "
        "graph data are in tables 02, 06 and 07.")
    summary_groups = [
        {"name": "Strict E clock", "label": "Strict E clock", "color": "#6B7280"},
        {"name": "ACh DN", "label": "ACh DN", "color": DN_COLOR},
    ]
    summary_page = render_summary(
        sn, se, edge_labels_summary(g), positions_summary(g),
        summary_note, summary_groups, clock_colors)

    edges, edge_sources, edge_targets, node_paths = topology(s)
    rn, relay_set = relay_nodes(s, edges, node_paths, set(s.target_dn),
                                clock_colors)
    layer_of2 = {r.node: r.layer for r in rn.itertuples()}
    re_df = relay_edges(edges, edge_sources, edge_targets, layer_of2)
    rn.to_csv(TABLES / "06_relay_nodes.csv", index=False)
    re_df.to_csv(TABLES / "07_relay_edges.csv", index=False)
    if len(rn) != 115 or len(re_df) != 169 or len(relay_set) != 105:
        fail(f"relay graph {len(rn)} nodes / {len(re_df)} edges / "
             f"{len(relay_set)} relays")
    summary = [
        dict(metric="strict_ACh_paths", value=int(len(s))),
        dict(metric="strict_ACh_clocks", value=int(s.source_clock.nunique())),
        dict(metric="strict_ACh_DNs", value=int(s.target_dn.nunique())),
        dict(metric="strict_ACh_clock_DN_pairs", value=int(len(g))),
        dict(metric="hops_min", value=int(s.hops.min())),
        dict(metric="hops_median", value=float(s.hops.median())),
        dict(metric="hops_max", value=int(s.hops.max())),
        dict(metric="summary_nodes", value=int(len(sn))),
        dict(metric="summary_edges", value=int(len(se))),
        dict(metric="relay_nodes_total", value=int(len(rn))),
        dict(metric="relay_edges_unique", value=int(len(re_df))),
        dict(metric="nonclock_relay_types", value=int(len(relay_set))),
        dict(metric="max_edge_paths", value=int(re_df.weight.max())),
        dict(metric="edges_used_by_one_path",
             value=int((re_df.weight == 1).sum())),
    ]
    pd.DataFrame(summary).to_csv(TABLES / "08_summary.csv", index=False)

    manifest = dict(
        script="analysis/196_strict_ACh_clock_DN_network.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="strict ACh-only; target = ACh DN",
        strict_paths=int(len(s)),
        clocks=int(s.source_clock.nunique()),
        DNs=int(s.target_dn.nunique()),
        clock_DN_pairs=int(len(g)),
        hops_min=int(s.hops.min()),
        hops_max=int(s.hops.max()),
        relay_nodes=int(len(rn)),
        relay_edges=int(len(re_df)),
        nonclock_relay_types=int(len(relay_set)),
        summary_page=str(summary_page.relative_to(ROOT)),
        record=str(RECORD.relative_to(ROOT)),
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()
