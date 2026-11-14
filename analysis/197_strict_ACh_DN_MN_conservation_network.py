#!/usr/bin/env python
"""197 - strict ACh clock -> DN -> MN network with conservation colours.

Question
    Revise the strict clock->DN/MN view: remove the two schematic hop
    nodes, keep direct clock->DN edges (dashed, with the real hop range
    printed on the edge), connect DNs directly to MNs, and colour edges by
    their FAFB / MCNS / BANC conservation level.

Inputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      strict-ACh-clock-DN/tables/01_strict_clock_DN_edges.csv  (15 pairs)
      strict-ACh-clock-DN/tables/02_strict_paths.csv           (77 paths)
      tables/03_excitatory_DN_MN_edges.csv                      (61 pairs)
    data/processed/clock_network_32types_paths/
      clock_net_module_type_paths_1pct_capa_out_v1/production/output_nondesc/
        {flywire_FAFB_v783,male-cns_v1_0,banc_v888}/route_type_pairs_pruned.csv

Outputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      strict-ACh-clock-DN/direct/
        README.md, manifest.json
        tables/01_network_nodes.csv      (11)
        tables/02_network_edges.csv      (19)
        tables/03_clock_DN_edges.csv     (15)
        tables/04_DN_legMNs_edges.csv    (4)
        tables/05_DN_summary.csv         (4)
        tables/06_MN_summary.csv         (25)
        tables/07_summary.csv
        tables/08_conservation_gate.csv  (15)
        figures/strict_ACh_clock_DN_legMNs_conservation_network.html
        figures/strict_ACh_clock_DN_legMNs_conservation_network_preview.png
    records/2026-11-02_type_mapper-strict-ACh-DN-MN-conservation/

Rule
    Direct clock->DN edges: 15 pairs, dashed, width = 77 strict ACh paths,
    the real per-pair hop range is printed on the edge. Direct DN->MN
    edges: 61 ACh pairs, solid, width = MCNS bodyId pairs. Edge colour is
    the conservation set from the 1% clock->DN type graphs (FAFB, MCNS,
    BANC; path-level reachability, any transmitter) for clock->DN, and
    MCNS+BANC for DN->MN (FAFB has no leg MNs). MN transmitters are
    ignored; DN NT must be ACh.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict, deque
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
E_ROOT = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
          / "shared-leg-excitatory-network")
STRICT = E_ROOT / "strict-ACh-clock-DN" / "tables"
OUT = E_ROOT / "strict-ACh-clock-DN" / "direct"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.new_record("type_mapper-strict-ACh-DN-MN-conservation")
CONS_ROOT = (be.PROCESSED / "clock_network_32types_paths"
             / "clock_net_module_type_paths_1pct_capa_out_v1"
             / "production" / "output_nondesc")
CONS_SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
             "BANC": "banc_v888"}
MAX_HOPS = 8

DN_COLOR = "#4C72B0"
MN_COLOR = "#55A868"

# Leg-MN classes: a compact, name-based grouping of the 25 ACh-output MNs.
MN_CLASS = {}
for _name in ["Sternotrochanter MN", "Tergotr. MN",
              "Tergopleural/Pleural promotor MN",
              "Pleural remotor/abductor MN", "Sternal adductor MN",
              "Sternal anterior rotator MN", "Sternal posterior rotator MN",
              "Tr extensor MN", "Tr flexor MN", "Acc. tr flexor MN"]:
    MN_CLASS[_name] = "Coxa/thorax MNs"
for _name in ["Fe reductor MN", "ltm2-femur MN"]:
    MN_CLASS[_name] = "Femur MNs"
for _name in ["Ti extensor MN", "Ti flexor MN", "Acc. ti flexor MN",
              "ltm1-tibia MN"]:
    MN_CLASS[_name] = "Tibia MNs"
MN_CLASS["Ta levator MN"] = "Tarsus MNs"
for _name in ["MNhl01", "MNhl02", "MNhl62", "MNml78", "MNml80",
              "MNml82", "STTMm", "ltm MN"]:
    MN_CLASS[_name] = "Unassigned MNs"
CLASS_ORDER = ["Coxa/thorax MNs", "Femur MNs", "Tibia MNs", "Tarsus MNs",
               "Unassigned MNs"]
CLASS_COLORS = {
    "Coxa/thorax MNs": "#2E7D32",
    "Femur MNs": "#43A047",
    "Tibia MNs": "#66BB6A",
    "Tarsus MNs": "#A5D6A7",
    "Unassigned MNs": "#9CA3AF",
}
CONS_COLORS = {
    "FAFB+MCNS+BANC": "#0F766E",
    "FAFB+MCNS": "#2563EB",
    "MCNS+BANC": "#D97706",
    "FAFB+BANC": "#7C3AED",
    "FAFB": "#B45309",
    "MCNS": "#6B7280",
    "BANC": "#059669",
    "none": "#9CA3AF",
}


def fail(msg):
    raise SystemExit(f"[197] {msg}")


def log(*a):
    print("[197]", *a, flush=True)


def load():
    g = pd.read_csv(STRICT / "01_strict_clock_DN_edges.csv")
    s = pd.read_csv(STRICT / "02_strict_paths.csv")
    e = pd.read_csv(E_ROOT / "tables" / "03_excitatory_DN_MN_edges.csv")
    if len(g) != 15 or len(s) != 77 or len(e) != 61:
        fail(f"inputs {len(g)} pairs / {len(s)} paths / {len(e)} MN pairs")
    return g, s, e


def conservation(g):
    pairs = set(zip(g.source_clock, g.target_dn))
    clocks = sorted(g.source_clock.unique())
    dns = sorted(g.target_dn.unique())
    out = {}
    for lab, safe in CONS_SAFE.items():
        p = CONS_ROOT / safe / "route_type_pairs_pruned.csv"
        if not p.is_file():
            fail(f"missing 1 % type graph: {p}")
        d = pd.read_csv(p)
        d = d[d.connection_ratio_adj >= 0.01]
        adj = defaultdict(set)
        for r in d.itertuples(index=False):
            adj[str(r.type_pre)].add(str(r.type_post))
        for clock in clocks:
            dist = {clock: 0}
            q = deque([clock])
            while q:
                u = q.popleft()
                if u in dns:
                    continue
                if dist[u] >= MAX_HOPS:
                    continue
                for v in adj.get(u, ()):
                    if v not in dist:
                        dist[v] = dist[u] + 1
                        q.append(v)
            for dn in dns:
                if (clock, dn) in pairs:
                    out[(lab, clock, dn)] = dist.get(dn)
    rows = []
    for r in g.itertuples(index=False):
        support = [lab for lab in ("FAFB", "MCNS", "BANC")
                   if out.get((lab, r.source_clock, r.target_dn)) is not None]
        if "MCNS" not in support:
            fail(f"strict pair not in MCNS 1 % graph: {r.source_clock}->{r.target_dn}")
        rows.append(dict(
            clock=r.source_clock, dn=r.target_dn,
            strict_paths=int(r.n_paths),
            hops_min=int(r.hops_min), hops_median=float(r.hops_median),
            hops_max=int(r.hops_max),
            hop_label=(f"{int(r.hops_min)}–{int(r.hops_max)} hop"
                       if r.hops_min != r.hops_max else f"{int(r.hops_min)} hop"),
            support_FAFB=("FAFB" in support),
            support_MCNS=("MCNS" in support),
            support_BANC=("BANC" in support),
            shortest_hops_FAFB=out.get(("FAFB", r.source_clock, r.target_dn)),
            shortest_hops_MCNS=out.get(("MCNS", r.source_clock, r.target_dn)),
            shortest_hops_BANC=out.get(("BANC", r.source_clock, r.target_dn)),
            conservation_set="+".join(support),
            conservation_n=len(support),
        ))
    c = pd.DataFrame(rows)
    c["color"] = c.conservation_set.map(CONS_COLORS)
    missing = c[c.conservation_n < 3]
    if len(missing):
        detail = "; ".join(f"{r.clock}->{r.dn} [{r.conservation_set}]"
                           for r in missing.itertuples(index=False))
        fail("clock->DN not conserved in all three datasets: " + detail)
    return c.sort_values(["clock", "dn"])


def nodes(g, e, c):
    clock_colors = cs32.normalized_clock_colors()
    rows = []
    for clk, n in (g.groupby("source_clock").n_paths.sum()
                   .sort_values(ascending=False).items()):
        rows.append(dict(node=clk, layer="Strict E clock", label=clk,
                         color=clock_colors[clk], degree=1,
                         weighted_degree=int(n),
                         detail=f"{int(n)} strict paths"))
    dn_strict = g.groupby("target_dn").n_paths.sum()
    dn_agg = e.groupby("source_dn").agg(
        mns=("mn_type", "nunique"), mcns=("mcns_weight", "sum"),
        banc=("banc_weight", "sum"), bodyid=("n_bodyid_pairs", "sum"))
    for dn, a in dn_agg.sort_values("mns", ascending=False).iterrows():
        rows.append(dict(node=dn, layer="ACh DN", label=dn, color=DN_COLOR,
                         degree=2,
                         weighted_degree=int(dn_strict.get(dn, 0) + a.bodyid),
                         detail=(f"ACh; {int(dn_strict.get(dn, 0))} strict paths; "
                                 f"{int(a.mns)} MNs")))
    ec = e.copy()
    ec["mn_class"] = ec.mn_type.map(MN_CLASS)
    if ec.mn_class.isna().any():
        fail("MN without a leg class: " +
             "; ".join(sorted(ec[ec.mn_class.isna()].mn_type.unique())))
    for cls in CLASS_ORDER:
        g = ec[ec.mn_class == cls]
        if g.empty:
            fail(f"empty leg-MN class: {cls}")
        rows.append(dict(
            node=cls, layer="Leg MN classes", label=cls,
            color=CLASS_COLORS[cls], degree=int(g.source_dn.nunique()),
            weighted_degree=int(g.n_bodyid_pairs.sum()),
            detail=(f"{int(g.mn_type.nunique())} MN types; {len(g)} ACh pairs; "
                    f"MCNS {int(g.mcns_weight.sum())}; "
                    f"BANC {int(g.banc_weight.sum())} synapses")))
    n = pd.DataFrame(rows)
    if len(n) != 15:
        fail(f"node table {len(n)}, expected 15")
    return n


def edges(g, e, c):
    left = c.rename(columns={"clock": "source", "dn": "target",
                             "strict_paths": "weight",
                             "conservation_set": "conservation"})
    left["edge_group"] = "Clock->DN"
    left["line_style"] = "dashed"
    left["source_group"] = "Strict E clock"
    left["target_group"] = "ACh DN"
    left["shortest_hops"] = left.apply(
        lambda r: "; ".join(
            f"{lab} {int(r['shortest_hops_' + lab])}"
            for lab in ("FAFB", "MCNS", "BANC")
            if pd.notna(r["shortest_hops_" + lab])), axis=1)
    left = left[["source", "target", "weight", "color", "edge_group",
                 "line_style", "source_group", "target_group", "conservation",
                 "hop_label", "hops_min", "hops_median", "hops_max",
                 "shortest_hops", "support_FAFB", "support_MCNS",
                 "support_BANC"]]

    ec = e.copy()
    ec["mn_class"] = ec.mn_type.map(MN_CLASS)
    if ec.mn_class.isna().any():
        fail("MN without a leg class in DN->MN edges")

    def top_mns(dn, cls):
        q = ec[(ec.source_dn == dn) & (ec.mn_class == cls)].sort_values(
            "banc_weight", ascending=False)
        return "; ".join(f"{r.mn_type} ({int(r.banc_weight)})"
                         for r in q.head(3).itertuples(index=False))

    right = (ec.groupby(["source_dn", "mn_class"])
             .agg(n_MNs=("mn_type", "nunique"),
                  mcns_weight=("mcns_weight", "sum"),
                  banc_weight=("banc_weight", "sum"),
                  weight=("n_bodyid_pairs", "sum"),
                  dn_nt=("dn_nt", "first"))
             .reset_index())
    right["top_MNs"] = [top_mns(r.source_dn, r.mn_class)
                        for r in right.itertuples(index=False)]
    right = right.rename(columns={"source_dn": "source",
                                  "mn_class": "target"})
    right["color"] = CONS_COLORS["MCNS+BANC"]
    right["edge_group"] = "DN->leg MN classes"
    right["line_style"] = "solid"
    right["source_group"] = "ACh DN"
    right["target_group"] = "Leg MN classes"
    right["conservation"] = "MCNS+BANC"
    right["support_FAFB"] = False
    right["support_MCNS"] = True
    right["support_BANC"] = True
    right["hop_label"] = ""
    right["edge_evidence"] = "direct MCNS DN->MN bodyId edge"
    right = right[["source", "target", "weight", "color", "edge_group",
                   "line_style", "source_group", "target_group", "conservation",
                   "hop_label", "n_MNs", "mcns_weight", "banc_weight", "dn_nt",
                   "top_MNs", "edge_evidence", "support_FAFB", "support_MCNS",
                   "support_BANC"]]
    out = pd.concat([left, right], ignore_index=True)
    if len(out) != 31:
        fail(f"edge table {len(out)}, expected 31")
    return out


def labels(edf):
    out = {}
    for r in edf.itertuples(index=False):
        if r.edge_group == "Clock->DN":
            out[(r.source, r.target)] = {
                "strict paths": int(r.weight),
                "hops": f"{int(r.hops_min)}–{int(r.hops_max)} "
                        f"(median {r.hops_median:g})",
                "conservation": r.conservation,
                "shortest hops": r.shortest_hops,
                "all hops": "ACh",
            }
        else:
            out[(r.source, r.target)] = {
                "ACh MN pairs": int(r.n_MNs),
                "MCNS bodyId pairs": int(r.weight),
                "BANC synapses": int(r.banc_weight),
                "top MNs": r.top_MNs,
                "path": "direct MCNS DN→MN bodyId edge",
                "conservation": "MCNS+BANC (FAFB no MN)",
            }
    return out


def positions(nodes):
    clocks = [r.node for r in nodes.itertuples()
              if r.layer == "Strict E clock"]
    dns = [r.node for r in nodes.itertuples() if r.layer == "ACh DN"]
    mns = [r.node for r in nodes.itertuples()
           if r.layer == "Leg MN classes"]
    out = {}
    for i, n in enumerate(clocks):
        out[n] = {"x": 0, "y": (i - (len(clocks) - 1) / 2) * 75}
    for i, n in enumerate(dns):
        out[n] = {"x": 430, "y": (i - (len(dns) - 1) / 2) * 120}
    for i, n in enumerate(mns):
        out[n] = {"x": 850, "y": (i - (len(mns) - 1) / 2) * 115}
    return out


def inject(html, pos):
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
    html = html.replace(anchor, snippet, 1)
    banner = (
        '<div id="conservationBanner" style="position:absolute;top:14px;'
        'left:50%;transform:translateX(-50%);z-index:20;background:rgba(255,255,255,0.94);'
        'border:1px solid #d1d5db;border-radius:6px;padding:6px 12px;'
        'font:600 13px Arial,sans-serif;color:#111827;white-space:nowrap;">'
        '77 strict ACh paths · 6 clocks · 15 dashed clock→DN edges '
        '· 4 ACh DNs · 16 DN→leg-MN-class edges · 5 classes · 25 MNs</div>')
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
    return html


def render(nodes, edges_, labels_, node_groups):
    note = (
        "Direct strict ACh network. Clock→DN edges are dashed; the legend "
        "summarizes the hop range (4–6 hop typical; one pair 7 hop), and "
        "per-pair values are in hover/table 03 (width = strict ACh paths). "
        "The 25 MNs are grouped into 5 leg classes (coxa/thorax, femur, "
        "tibia, tarsus, unassigned); DN→class edges aggregate direct MCNS "
        "DN→MN bodyId edges with no intermediate layer, solid, width = "
        "MCNS bodyId pairs. Conservation "
        "colours: clock→DN = FAFB+MCNS+BANC (all 15 pairs reachable in the "
        "three 1% type graphs, any transmitter); DN→leg MN classes = MCNS+BANC "
        "(all 61 pairs; FAFB has no leg MN). MN transmitters are ignored; "
        "DN NT must be ACh.")
    vp = VisualizePath(
        path_file=edges_, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout="dagre",
        edgeN_limit=5000, save_data_matrices=False,
        network_node_universe=nodes["node"].tolist(),
        network_node_colors={r.node: r.color for r in nodes.itertuples()},
        network_node_labels={r.node: r.label for r in nodes.itertuples()},
        node_dataset_info={
            r.node: {"Leg MN class": r.detail}
            for r in nodes.itertuples()
            if r.layer == "Leg MN classes"
        },
        node_groups=node_groups,
        network_role_legend=False, edge_labels=labels_,
        edge_group_legend=[
            {"label": "Clock→DN (FAFB+MCNS+BANC)",
             "color": CONS_COLORS["FAFB+MCNS+BANC"]},
            {"label": "DN→leg MN classes (MCNS+BANC)",
             "color": CONS_COLORS["MCNS+BANC"]},
        ],
        network_edge_legend=[
            {"title": "Conservation",
             "items": [
                 {"label": "FAFB+MCNS+BANC (3 volumes)",
                  "color": CONS_COLORS["FAFB+MCNS+BANC"],
                  "opacity": 1.0, "line_style": "solid"},
                 {"label": "MCNS+BANC (2 volumes; FAFB no MN)",
                  "color": CONS_COLORS["MCNS+BANC"],
                  "opacity": 1.0, "line_style": "solid"},
                 {"label": "clock→DN: 4–6 hop (one pair 7 hop)",
                  "color": CONS_COLORS["FAFB+MCNS+BANC"],
                  "opacity": 1.0, "line_style": "dashed"},
             ]},
        ],
        metric_option_label="Count (paths / bodyId pairs)",
        edge_weight_label="count (paths / bodyId pairs)",
        metric_note=note, min_node_size=26, max_node_size=88,
        min_font_size=8, max_font_size=14, edge_label_font_size=9,
        min_edge_width=0.5, max_edge_width=12, edge_width_scale="log",
    )
    vp.dagre_rank_dir = "LR"
    vp.base_filename = "strict_ACh_clock_DN_legMNclasses_conservation"
    vp.build_network()
    page = Path(vp.create_network() or "")
    if not (page.is_file() and page.stat().st_size > 100_000):
        fail(f"page missing: {page}")
    html = page.read_text(encoding="utf-8")
    html = html.replace(
        "<title>Neural Pathway Network - Selected Paths</title>",
        "<title>Strict ACh clock → DN → leg MN classes (conservation)</title>", 1)
    html = html.replace(
        '<option value="ratio">Connection Ratio</option>',
        '<option value="ratio" disabled>Connection Ratio (N/A)</option>', 1)
    html = inject(html, positions(nodes))
    page.write_text(html, encoding="utf-8")
    if "PRESERVED_NODE_POSITIONS" not in html or "conservationBanner" not in html:
        fail("layout/banner not written")
    return page


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    g, s, e = load()
    c = conservation(g)
    n = nodes(g, e, c)
    edf = edges(g, e, c)
    n.to_csv(TABLES / "01_network_nodes.csv", index=False)
    edf.to_csv(TABLES / "02_network_edges.csv", index=False)
    c.to_csv(TABLES / "03_clock_DN_edges.csv", index=False)
    e_out = edf[edf.edge_group == "DN->leg MN classes"].copy()
    e_out.to_csv(TABLES / "04_DN_legMNclasses_edges.csv", index=False)
    gate = c[["clock", "dn", "support_FAFB", "support_MCNS", "support_BANC",
              "shortest_hops_FAFB", "shortest_hops_MCNS",
              "shortest_hops_BANC", "conservation_set",
              "conservation_n"]].copy()
    gate["pass"] = gate.conservation_n == 3
    gate.to_csv(TABLES / "08_conservation_gate.csv", index=False)
    dn_sum = (c.groupby("dn").agg(
        strict_paths=("strict_paths", "sum"),
        clocks=("clock", "nunique")).reset_index())
    dn_agg = e.groupby("source_dn").agg(
        n_MNs=("mn_type", "nunique"), mcns_weight_sum=("mcns_weight", "sum"),
        banc_weight_sum=("banc_weight", "sum"),
        n_bodyid_pairs=("n_bodyid_pairs", "sum")).reset_index()
    dn_sum = dn_sum.rename(columns={"dn": "source_dn"}).merge(
        dn_agg, on="source_dn", how="left")
    dn_sum["conservation"] = "FAFB+MCNS+BANC (clock→DN); MCNS+BANC (DN→leg MN classes)"
    dn_sum.to_csv(TABLES / "05_DN_summary.csv", index=False)
    mn_agg = e.groupby("mn_type").agg(
        n_DNs=("source_dn", "nunique"),
        dn_list=("source_dn", lambda x: ";".join(sorted(set(x)))),
        mcns_weight_sum=("mcns_weight", "sum"),
        banc_weight_sum=("banc_weight", "sum"),
        n_bodyid_pairs=("n_bodyid_pairs", "sum")).reset_index()
    mn_agg["mn_class"] = mn_agg.mn_type.map(MN_CLASS)
    mn_agg["conservation"] = "MCNS+BANC (FAFB no MN)"
    mn_agg.sort_values(["n_DNs", "banc_weight_sum"],
                       ascending=False).to_csv(TABLES / "06_MN_summary.csv",
                                               index=False)
    ec = e.copy()
    ec["mn_class"] = ec.mn_type.map(MN_CLASS)
    class_sum = (ec.groupby("mn_class")
                 .agg(n_MN_types=("mn_type", "nunique"),
                      n_ACh_pairs=("mn_type", "size"),
                      mcns_weight_sum=("mcns_weight", "sum"),
                      banc_weight_sum=("banc_weight", "sum"),
                      n_bodyid_pairs=("n_bodyid_pairs", "sum"),
                      members=("mn_type", lambda x: ";".join(sorted(set(x)))))
                 .reindex(CLASS_ORDER).reset_index())
    class_sum["conservation"] = "MCNS+BANC (FAFB no MN)"
    class_sum.to_csv(TABLES / "07_leg_MN_classes.csv", index=False)
    summary = [
        dict(metric="strict_ACh_paths", value=77),
        dict(metric="strict_clocks", value=6),
        dict(metric="clock_DN_edges", value=15),
        dict(metric="clock_DN_hop_min", value=int(c.hops_min.min())),
        dict(metric="clock_DN_hop_max", value=int(c.hops_max.max())),
        dict(metric="ACh_DNs", value=4),
        dict(metric="DN_legMNclass_edges", value=16),
        dict(metric="leg_MN_classes", value=len(CLASS_ORDER)),
        dict(metric="MN_types", value=int(e.mn_type.nunique())),
        dict(metric="ACh_DN_MN_pairs", value=61),
        dict(metric="network_nodes", value=int(len(n))),
        dict(metric="network_edges", value=int(len(edf))),
        dict(metric="conservation_clock_DN", value="; ".join(
            sorted(c.conservation_set.unique()))),
        dict(metric="conservation_DN_legMNclasses", value="MCNS+BANC"),
        dict(metric="clock_DN_conservation_gate", value="PASS 15/15"),
        dict(metric="MCNS_bodyid_pairs_DN_MN", value=int(e.n_bodyid_pairs.sum())),
        dict(metric="BANC_synapses_DN_MN", value=int(e.banc_weight.sum())),
    ]
    pd.DataFrame(summary).to_csv(TABLES / "09_summary.csv", index=False)

    node_groups = [
        {"name": "Strict E clock", "label": "Strict E clock", "color": "#6B7280"},
        {"name": "ACh DN", "label": "ACh DN", "color": DN_COLOR},
        {"name": "Leg MN classes", "label": "Leg MN classes",
         "color": MN_COLOR},
    ]
    page = render(n, edf, labels(edf), node_groups)
    manifest = dict(
        script="analysis/197_strict_ACh_DN_MN_conservation_network.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="direct edges; leg MN classes; conservation gate; MN NT ignored",
        strict_paths=77,
        clocks=6,
        clock_DN_edges=15,
        ACh_DNs=4,
        DN_legMNclass_edges=16,
        leg_MN_classes=5,
        MN_types=25,
        ACh_DN_MN_pairs=61,
        network_nodes=int(len(n)),
        network_edges=int(len(edf)),
        conservation_clock_DN="; ".join(sorted(c.conservation_set.unique())),
        conservation_DN_legMNclasses="MCNS+BANC",
        clock_DN_conservation_gate="PASS 15/15",
        page=str(page.relative_to(ROOT)),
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
