#!/usr/bin/env python
"""194 - shared DN/leg-MN block and a four-layer vispath summary network.

Question
    The all-photo circuit (`192`) ends in 6,138 BANC clock->DN->MN chains.
    Which DNs and leg MNs are shared by every clock type with typed output,
    how do the clock types converge on them, and what does the whole
    photo -> clock -> shared DN -> shared leg-MN structure look like as one
    vispath network?

Inputs
    data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/tables/
      01_photo_clock_paths.csv
      03_clock_DN_MN_chains.csv
    data/processed/clock_ame12_glutI/typed_paths_glutI.csv
    data/processed/clock_ame12_glutI/dn_mn_glutI.csv

Outputs
    data/clock-paths-32types/aMe12-masking/shared-leg-network/
      README.md, manifest.json
      tables/01_shared_DN_summary.csv
      tables/02_shared_MN_summary.csv
      tables/03_shared_DN_MN_edges.csv
      tables/04_photo_clock_edges.csv
      tables/05_clock_DN_edges.csv
      tables/06_network_nodes.csv
      tables/07_network_edges.csv
      tables/08_summary.csv
      tables/09_shared_by_clock.csv
      figures/shared_leg_photo_clock_DN_MN_summary_network.html
    records/2026-11-02_type_mapper-shared-leg-network/

Rule
    The shared block is the intersection over all clock types that carry a
    typed clock->DN path (31; l-LNv has none). A shared DN/MN must occur in
    every such clock's chain set. The page is a type-level summary: photo
    sources -> clock types -> shared DNs -> shared leg MNs. Photo->clock
    edges aggregate FM-shared photo/OCG paths; clock->DN edges aggregate
    typed MCNS paths; DN->MN edges are BANC-supported type pairs. Edge style
    is the median hop band (solid <=5, dashed 6-7, dotted >=8); edge width
    is the connection count (photo paths / typed paths / MCNS bodyId pairs).
    Glut=I is annotation only, not a filter.
"""
from __future__ import annotations

import json
import math
import re
import sys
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
ALLPHOTO = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
            / "all-photo-clock-MN" / "tables")
GLUT = be.PROCESSED / "clock_ame12_glutI"
OUT = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
       / "shared-leg-network")
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.new_record("type_mapper-shared-leg-network")

PHOTO_COLOR = "#5096e6"   # module-summary source colour
DN_COLOR = "#b43030"      # module-summary target colour
MN_COLOR = "rgba(72,157,89,0.8)"   # #489d59 at 80% opacity
SEGMENTS = {
    "Photo->clock": "#6B7280",
    "Clock->DN": "#7C3AED",
    "DN->MN (BANC)": "#059669",
}
BANDS = [("<=5 hops", "solid"), ("6-7 hops", "dashed"), (">=8 hops", "dotted")]


def fail(msg):
    raise SystemExit(f"[194] {msg}")


def log(*a):
    print("[194]", *a, flush=True)


def ints(x):
    return int(round(float(x)))


def hop_band(median_hops):
    if median_hops <= 5:
        return "solid"
    if median_hops <= 7:
        return "dashed"
    return "dotted"


def hop_text(row):
    return f"{int(row.hops_min)}-{int(row.hops_max)} (median {row.hops_median:g})"


def load():
    p = pd.read_csv(ALLPHOTO / "01_photo_clock_paths.csv")
    ch = pd.read_csv(ALLPHOTO / "03_clock_DN_MN_chains.csv")
    t = pd.read_csv(GLUT / "typed_paths_glutI.csv")
    mn = pd.read_csv(GLUT / "dn_mn_glutI.csv")
    mn["banc_supported"] = (mn.banc_supported.astype(str).str.lower()
                            == "true")
    return p, ch, t, mn


def shared_sets(ch):
    clocks = sorted(ch.source_clock.unique())
    dn_sets = {c: set(g.target_dn) for c, g in ch.groupby("source_clock")}
    mn_sets = {c: set(g.mn_type) for c, g in ch.groupby("source_clock")}
    if len(dn_sets) != 31 or len(mn_sets) != 31:
        fail(f"expected 31 clocks with typed chains, got {len(dn_sets)}")
    shared_dn = set.intersection(*dn_sets.values())
    shared_mn = set.intersection(*mn_sets.values())
    if shared_dn != set(ch.target_dn) or shared_mn != set(ch.mn_type):
        fail("shared DN/MN intersection is not the full chain set")
    if not all(s == shared_dn for s in dn_sets.values()):
        fail("DN sets differ between clock types")
    if not all(s == shared_mn for s in mn_sets.values()):
        fail("MN sets differ between clock types")
    return clocks, sorted(shared_dn), sorted(shared_mn)


def dn_summary(ch, t_shared, b2, p):
    rows = []
    for dn, g in ch.groupby("target_dn"):
        tt = t_shared[t_shared.target_dn == dn]
        mm = b2[b2.source_dn == dn]
        clocks = g.source_clock.unique()
        pg = p[p.target.isin(clocks)]
        rows.append(dict(
            target_dn=dn,
            dn_nt=g.dn_nt.iloc[0],
            dn_sign=g.dn_sign.iloc[0],
            n_clocks=int(g.source_clock.nunique()),
            shared_in_all_clocks=bool(g.source_clock.nunique() == 31),
            n_MNs=int(g.mn_type.nunique()),
            n_BANC_pairs=int(len(mm)),
            banc_weight_sum=float(mm.banc_weight.sum()),
            mcns_weight_sum=float(mm.mcns_weight.sum()),
            n_bodyid_pairs=int(mm.n_bodyid_pairs.sum()),
            clock_DN_typed_paths=int(tt.path.nunique()),
            hops_min=int(tt.n_hops.min()),
            hops_median=float(tt.n_hops.median()),
            hops_max=int(tt.n_hops.max()),
            photo_paths=int(len(pg)),
            photo_sources=int(pg.source.nunique()),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["n_MNs", "target_dn"], ascending=[False, True]))


def mn_summary(ch, t_shared, b2, p):
    rows = []
    for mn, g in ch.groupby("mn_type"):
        dns = sorted(g.target_dn.unique())
        tt = t_shared[t_shared.target_dn.isin(dns)]
        mm = b2[b2.mn_type == mn]
        pg = p[p.target.isin(g.source_clock.unique())]
        rows.append(dict(
            mn_type=mn,
            n_clocks=int(g.source_clock.nunique()),
            shared_in_all_clocks=bool(g.source_clock.nunique() == 31),
            n_DNs=len(dns),
            dn_list=";".join(dns),
            dn_nt_list=";".join(sorted(set(g.dn_nt))),
            dn_sign_list=";".join(sorted(set(g.dn_sign))),
            shared_across_DNs=bool(len(dns) >= 2),
            shared_by_all_DNs=bool(len(dns) == 10),
            n_BANC_pairs=int(len(mm)),
            banc_weight_sum=float(mm.banc_weight.sum()),
            mcns_weight_sum=float(mm.mcns_weight.sum()),
            n_bodyid_pairs=int(mm.n_bodyid_pairs.sum()),
            clock_DN_typed_paths=int(tt.path.nunique()),
            hops_min=int(tt.n_hops.min()),
            hops_median=float(tt.n_hops.median()),
            hops_max=int(tt.n_hops.max()),
            photo_paths=int(len(pg)),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["n_DNs", "mn_type"], ascending=[False, True]))


def per_clock(p, ch, t_shared):
    rows = []
    for clock in sorted(set(p.target) | set(ch.source_clock)):
        pg = p[p.target == clock]
        cg = ch[ch.source_clock == clock]
        tt = t_shared[t_shared.source_clock == clock]
        n_dn = int(cg.target_dn.nunique())
        n_mn = int(cg.mn_type.nunique())
        rows.append(dict(
            clock=clock,
            photo_paths=int(len(pg)),
            aMe12_paths=int(pg.has_aMe12.sum()),
            non_aMe12_paths=int((~pg.has_aMe12).sum()),
            photo_sources=int(pg.source.nunique()),
            photo_hops_min=float(pg.n_hops.min()),
            photo_hops_median=float(pg.n_hops.median()),
            photo_hops_max=float(pg.n_hops.max()),
            typed_output=bool(len(cg) > 0),
            shared_DNs=n_dn,
            shared_MNs=n_mn,
            BANC_clock_DN_MN_chains=int(len(cg)),
            clock_DN_typed_paths=int(tt.path.nunique()),
            clock_DN_hops_min=float(tt.n_hops.min()) if len(tt) else None,
            clock_DN_hops_median=float(tt.n_hops.median()) if len(tt) else None,
            clock_DN_hops_max=float(tt.n_hops.max()) if len(tt) else None,
            clock_MN_total_hops_min=float(tt.n_hops.min() + 1) if len(tt) else None,
            clock_MN_total_hops_max=float(tt.n_hops.max() + 1) if len(tt) else None,
            all_DNs_shared=bool(n_dn == 10),
            all_MNs_shared=bool(n_mn == 32),
            note=("photo input only; no typed clock->DN path in the 190 lane"
                  if len(cg) == 0 else ""),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["photo_paths", "clock"], ascending=[False, False]))


def photo_edges(p):
    e = (p.groupby(["source", "target"], as_index=False)
         .agg(n_paths=("path", "size"),
              aMe12_paths=("has_aMe12", "sum"),
              hops_min=("n_hops", "min"),
              hops_median=("n_hops", "median"),
              hops_max=("n_hops", "max"),
              best_min_ratio_adj=("min_ratio_adj", "max")))
    e["non_aMe12_paths"] = e.n_paths - e.aMe12_paths
    e["hop_band"] = e.hops_median.map(hop_band)
    e["edge_group"] = "Photo->clock"
    e["line_style"] = e.hop_band
    e["color"] = SEGMENTS["Photo->clock"]
    return e.sort_values(["n_paths", "source", "target"],
                         ascending=[False, True, True])


def clock_dn_edges(t_shared, ch):
    nt = ch.drop_duplicates("target_dn").set_index("target_dn")[["dn_nt", "dn_sign"]]
    e = (t_shared.groupby(["source_clock", "target_dn"], as_index=False)
         .agg(typed_paths=("path", "nunique"),
              hops_min=("n_hops", "min"),
              hops_median=("n_hops", "median"),
              hops_max=("n_hops", "max"),
              best_min_ratio_adj=("min_ratio_adj", "max")))
    e = e.merge(nt, left_on="target_dn", right_index=True, how="left")
    e["hop_band"] = e.hops_median.map(hop_band)
    e["edge_group"] = "Clock->DN"
    e["line_style"] = e.hop_band
    e["color"] = SEGMENTS["Clock->DN"]
    return e.sort_values(["source_clock", "target_dn"])


def dn_mn_edges(ch, mn):
    pairs = ch.drop_duplicates(["target_dn", "mn_type"]).drop(
        columns=["dn_nt", "dn_sign"])
    b = mn[mn.banc_supported]
    e = b.merge(pairs, left_on=["dn_type", "mn_type"],
                right_on=["target_dn", "mn_type"], how="inner")
    if len(e) != len(pairs):
        fail(f"{len(pairs)} chain DN-MN pairs but {len(e)} BANC rows")
    e = e.rename(columns={"dn_type": "source_dn", "target_dn": "source_dn_check"})
    e["edge_group"] = "DN->MN (BANC)"
    e["line_style"] = "solid"
    e["color"] = SEGMENTS["DN->MN (BANC)"]
    e["hop_band"] = "solid"
    return e.sort_values(["source_dn", "mn_type"])


def network_nodes(pe, ce, de, ch, p, clock_colors):
    rows = []
    photo_tot = pe.groupby("source").agg(
        degree=("target", "size"), weighted=("n_paths", "sum"),
        clocks=("target", "nunique"))
    for src, r in photo_tot.sort_values("weighted", ascending=False).iterrows():
        rows.append(dict(node=src, layer="Photo", label=src, color=PHOTO_COLOR,
                         degree=int(r.degree), weighted_degree=int(r.weighted),
                         detail=f"{int(r.clocks)} clock targets; {int(r.weighted)} paths"))
    pclk = pe.groupby("target").agg(
        photo_paths=("n_paths", "sum"), photo_sources=("source", "nunique"))
    cclk = ce.groupby("source_clock").agg(
        typed_paths=("typed_paths", "sum"), dns=("target_dn", "nunique"))
    chain_clk = ch.groupby("source_clock").agg(
        mns=("mn_type", "nunique"), chains=("mn_type", "size"))
    clocks = sorted(set(pclk.index) | set(cclk.index),
                    key=lambda c: (-int(pclk.photo_paths.get(c, 0)), c))
    for clk in clocks:
        pp = int(pclk.photo_paths.get(clk, 0))
        tp = int(cclk.typed_paths.get(clk, 0))
        rows.append(dict(
            node=clk, layer="Clock", label=clk,
            color=clock_colors[clk],
            degree=int((pe.target == clk).sum() + (ce.source_clock == clk).sum()),
            weighted_degree=pp + tp,
            detail=(f"photo paths {pp}; typed clock->DN paths {tp}; "
                    f"{int(chain_clk.chains.get(clk, 0))} BANC chains")))
    dn_deg = ce.groupby("target_dn").agg(
        clocks=("source_clock", "nunique"), typed=("typed_paths", "sum"))
    dn_mn_deg = de.groupby("source_dn").agg(
        mns=("mn_type", "nunique"), bodyid=("n_bodyid_pairs", "sum"),
        banc=("banc_weight", "sum"))
    for dn, r in dn_deg.iterrows():
        m = dn_mn_deg.loc[dn]
        rows.append(dict(
            node=dn, layer="Shared DN", label=dn, color=DN_COLOR,
            degree=int(r.clocks + m.mns),
            weighted_degree=int(r.typed + m.bodyid),
            detail=(f"{int(r.clocks)} clocks; {int(m.mns)} MNs; "
                    f"BANC {int(m.banc)} synapses")))
    mn_deg = de.groupby("mn_type").agg(
        dns=("source_dn", "nunique"), bodyid=("n_bodyid_pairs", "sum"),
        banc=("banc_weight", "sum"))
    for mn, r in mn_deg.sort_values(["dns", "banc"], ascending=False).iterrows():
        rows.append(dict(
            node=mn, layer="Shared leg MN", label=mn, color=MN_COLOR,
            degree=int(r.dns), weighted_degree=int(r.bodyid),
            detail=(f"{int(r.dns)} DNs; BANC {int(r.banc)} synapses")))
    return pd.DataFrame(rows)


def network_edges(pe, ce, de, layer_of):
    frames = []
    frames.append(pe.rename(columns={"source": "source", "target": "target"})[
        ["source", "target", "n_paths", "best_min_ratio_adj", "color",
         "edge_group", "line_style"]].rename(columns={
             "n_paths": "weight", "best_min_ratio_adj": "ratio_adj"}))
    frames.append(ce.rename(columns={"source_clock": "source",
                                    "target_dn": "target"})[
        ["source", "target", "typed_paths", "best_min_ratio_adj", "color",
         "edge_group", "line_style"]].rename(columns={
             "typed_paths": "weight", "best_min_ratio_adj": "ratio_adj"}))
    frames.append(de.rename(columns={"source_dn": "source",
                                    "mn_type": "target"})[
        ["source", "target", "n_bodyid_pairs", "color",
         "edge_group", "line_style"]].rename(columns={
             "n_bodyid_pairs": "weight"}))
    e = pd.concat(frames, ignore_index=True)
    e["ratio_adj"] = pd.to_numeric(e.get("ratio_adj"), errors="coerce")
    e["source_group"] = e.source.map(layer_of)
    e["target_group"] = e.target.map(layer_of)
    if e.source_group.isna().any() or e.target_group.isna().any():
        fail("an edge endpoint has no declared layer")
    e = e[["source", "target", "weight", "ratio_adj", "color", "edge_group",
           "line_style", "source_group", "target_group"]]
    dup = e.duplicated(["source", "target"])
    if dup.any():
        fail(f"{int(dup.sum())} duplicate network edges")
    return e


def edge_labels(pe, ce, de):
    out = {}
    for r in pe.itertuples(index=False):
        out[(r.source, r.target)] = {
            "paths": int(r.n_paths),
            "aMe12": int(r.aMe12_paths),
            "non-aMe12": int(r.non_aMe12_paths),
            "hops": hop_text(r),
        }
    for r in ce.itertuples(index=False):
        out[(r.source_clock, r.target_dn)] = {
            "typed paths": int(r.typed_paths),
            "hops": hop_text(r),
            "DN NT": str(r.dn_nt),
        }
    for r in de.itertuples(index=False):
        out[(r.source_dn, r.mn_type)] = {
            "BANC synapses": ints(r.banc_weight),
            "MCNS synapses": ints(r.mcns_weight),
            "MCNS bodyId pairs": int(r.n_bodyid_pairs),
            "DN NT": str(r.dn_nt),
        }
    return out


def positions(pe, ce, de):
    photo_order = list(pe.groupby("source").n_paths.sum()
                       .sort_values().index)
    clock_order = list(pe.groupby("target").n_paths.sum()
                       .sort_values(ascending=False).index)
    dn_order = list(de.groupby("source_dn").mn_type.nunique()
                    .sort_values(ascending=False).index)
    mn_order = list(de.groupby("mn_type").source_dn.nunique()
                    .sort_values(ascending=False).index)
    out = {}

    def place(items, x0, cols, dx, dy):
        rows = math.ceil(len(items) / cols)
        for i, item in enumerate(items):
            x = x0 + (i % cols) * dx
            y = (i // cols - (rows - 1) / 2) * dy
            out[item] = {"x": x, "y": y}

    place(photo_order, 0, 1, 0, 70)
    place(clock_order, 350, 3, 160, 75)
    place(dn_order, 830, 1, 0, 75)
    place(mn_order, 1030, 3, 210, 75)
    return out


def render(nodes, edges, labels, pos, node_groups):
    FIGURES.mkdir(parents=True, exist_ok=True)
    note = (
        "Shared downstream summary: photo sources -> clock types -> shared "
        "DNs -> shared leg MNs. Shared = present for all 31 clocks with typed "
        "downstream chains; l-LNv has photo input but no typed clock->DN path. "
        "Photo->clock: 2,747 FM-shared paths (1-9 hops). Clock->DN: 30,928 "
        "typed MCNS paths on the shared DNs (2-8 hops); add 1 BANC edge for the "
        "clock->MN total (3-9). DN->MN: 198 BANC-supported type pairs (41,642 "
        "BANC synapses). Width = connections/paths; style = median hop band "
        "(solid <=5, dashed 6-7, dotted >=8). Adjusted ratio is carried on "
        "photo->clock and clock->DN edges only; DN->MN edges are weight-only.")
    vp = VisualizePath(
        path_file=edges, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout="dagre",
        edgeN_limit=5000, save_data_matrices=False,
        network_node_universe=nodes["node"].tolist(),
        network_node_colors={r.node: r.color for r in nodes.itertuples()},
        network_node_labels={r.node: r.label for r in nodes.itertuples()},
        node_groups=node_groups,
        network_role_legend=False, edge_labels=labels,
        edge_group_legend=[{"label": k, "color": v}
                           for k, v in SEGMENTS.items()],
        network_edge_legend=[
            {"title": "Hop band (photo->clock / clock->DN)",
             "items": [{"label": lab, "color": "#374151", "opacity": 1.0,
                        "line_style": style} for lab, style in BANDS]},
        ],
        metric_option_label="Connections / paths",
        edge_weight_label="connections / paths",
        metric_note=note, min_node_size=30, max_node_size=80,
        min_font_size=8, max_font_size=14, edge_label_font_size=9,
        min_edge_width=0.5, max_edge_width=10, edge_width_scale="log",
    )
    vp.dagre_rank_dir = "LR"
    vp.base_filename = "shared_leg_photo_clock_DN_MN_summary"
    vp.build_network()
    page = Path(vp.create_network() or "")
    if not (page.is_file() and page.stat().st_size > 100_000):
        fail(f"network page missing or too small: {page}")
    html = page.read_text(encoding="utf-8")
    # vispath normalises the leg-MN rgba to hex; restore the 80% opacity.
    html = html.replace("#489d59", "rgba(72,157,89,0.8)")
    html = html.replace(
        "<title>Neural Pathway Network - Selected Paths</title>",
        "<title>Shared leg: photo -> clock -> DN -> leg MN</title>", 1)
    # Plain connection ratio is not carried in the inputs; only the adjusted
    # ratio is. Disable the option rather than let it read as a real zero.
    html = html.replace(
        '<option value="ratio">Connection Ratio</option>',
        '<option value="ratio" disabled>Connection Ratio (N/A)</option>', 1)
    # vispath's edge-list loader turns a NaN ratio_adj into 0; DN->MN edges
    # have no path-level ratio, so keep the hover honest.
    ratio_line = ("if (data.ratio_adj !== undefined && data.ratio_adj !== null"
                  " && !isNaN(data.ratio_adj)) {")
    ratio_patch = ("if (data.ratio_adj !== undefined && data.ratio_adj !== null"
                   " && !isNaN(data.ratio_adj) && String(data.direction || '')"
                   ".indexOf('DN->MN') !== 0) {")
    if html.count(ratio_line) != 1:
        fail("ratio_adj hover anchor missing")
    html = html.replace(ratio_line, ratio_patch, 1)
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
    page.write_text(html, encoding="utf-8")
    if "PRESERVED_NODE_POSITIONS" not in html:
        fail("preserved layout not written")
    for needle in ("vpEdgeLegendHost", "Hop band",
                   "Shared downstream summary"):
        if needle not in html:
            fail(f"page lacks {needle!r}")
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        fail("embedded elements JSON not found")
    emb_nodes = json.loads(m.group(1))
    emb_edges = json.loads(m.group(2))
    if len(emb_nodes) != len(nodes) or len(emb_edges) != len(edges):
        fail(f"embedded {len(emb_nodes)} nodes / {len(emb_edges)} edges, "
             f"expected {len(nodes)} / {len(edges)}")
    return page


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    p, ch, t, mn = load()
    clocks, shared_dn, shared_mn = shared_sets(ch)
    if len(shared_dn) != 10 or len(shared_mn) != 32:
        fail(f"shared block is {len(shared_dn)} DNs / {len(shared_mn)} MNs")

    t_shared = t[t.target_dn.isin(shared_dn)].copy()
    de = dn_mn_edges(ch, mn)
    pe = photo_edges(p)
    ce = clock_dn_edges(t_shared, ch)
    dns = dn_summary(ch, t_shared, de, p)
    mns = mn_summary(ch, t_shared, de, p)
    pclk = per_clock(p, ch, t_shared)

    if int(pe.n_paths.sum()) != len(p):
        fail("photo edge sum != photo path count")
    if int(ce.typed_paths.sum()) != int(t_shared.path.nunique()):
        fail("clock-DN edge sum != shared typed path count")
    if len(de) != len(ch.drop_duplicates(["target_dn", "mn_type"])):
        fail("DN-MN edge count != chain pair count")
    if len(dns) != 10 or len(mns) != 32 or len(pclk) != 32:
        fail("summary row counts are not 10 / 32 / 32")

    dns.to_csv(TABLES / "01_shared_DN_summary.csv", index=False)
    mns.to_csv(TABLES / "02_shared_MN_summary.csv", index=False)
    de[["source_dn", "mn_type", "dn_nt", "dn_sign", "mcns_weight",
        "banc_weight", "n_bodyid_pairs"]].to_csv(
            TABLES / "03_shared_DN_MN_edges.csv", index=False)
    pe.to_csv(TABLES / "04_photo_clock_edges.csv", index=False)
    ce.to_csv(TABLES / "05_clock_DN_edges.csv", index=False)
    pclk.to_csv(TABLES / "09_shared_by_clock.csv", index=False)

    clock_colors = cs32.normalized_clock_colors()
    if set(clock_colors) != set(clocks) | {"l-LNv"}:
        fail("32-type palette does not match the clock labels")
    nodes = network_nodes(pe, ce, de, ch, p, clock_colors)
    layer_of = {}
    for src in pe.source:
        layer_of[src] = "Photo"
    for clk in set(ce.source_clock) | set(p.target):
        layer_of[clk] = "Clock"
    for dn in de.source_dn:
        layer_of[dn] = "Shared DN"
    for mnt in de.mn_type:
        layer_of[mnt] = "Shared leg MN"
    edges = network_edges(pe, ce, de, layer_of)
    nodes.to_csv(TABLES / "06_network_nodes.csv", index=False)
    edges.to_csv(TABLES / "07_network_edges.csv", index=False)
    node_groups = [
        {"name": "Photo", "label": "Photo", "color": PHOTO_COLOR},
        {"name": "Clock", "label": "Clock", "color": "#9CA3AF"},
        {"name": "Shared DN", "label": "Shared DN", "color": DN_COLOR},
        {"name": "Shared leg MN", "label": "Shared leg MN", "color": MN_COLOR},
    ]

    photo_clocks = set(p.target)
    a_clocks = set(p[p.has_aMe12].target)
    n_clocks = set(p[~p.has_aMe12].target)
    summary = [
        dict(metric="photo_sources", value=int(p.source.nunique())),
        dict(metric="clocks_with_photo_input", value=len(photo_clocks)),
        dict(metric="clocks_with_typed_output", value=len(clocks)),
        dict(metric="shared_DNs", value=len(shared_dn)),
        dict(metric="shared_leg_MNs", value=len(shared_mn)),
        dict(metric="shared_DN_MN_BANC_pairs", value=int(len(de))),
        dict(metric="MNs_with_2plus_DNs", value=int((mns.n_DNs >= 2).sum())),
        dict(metric="MNs_with_all_10_DNs", value=int((mns.n_DNs == 10).sum())),
        dict(metric="photo_clock_paths", value=int(len(p))),
        dict(metric="photo_clock_paths_feeding_shared_leg",
             value=int(len(p[p.target.isin(clocks)]))),
        dict(metric="photo_clock_hops_min", value=int(p.n_hops.min())),
        dict(metric="photo_clock_hops_max", value=int(p.n_hops.max())),
        dict(metric="clock_DN_typed_paths_shared",
             value=int(t_shared.path.nunique())),
        dict(metric="clock_DN_typed_paths_excluded_nonshared_DNs",
             value=int(len(t) - len(t_shared))),
        dict(metric="clock_DN_hops_min", value=int(t_shared.n_hops.min())),
        dict(metric="clock_DN_hops_max", value=int(t_shared.n_hops.max())),
        dict(metric="clock_MN_total_hops_min",
             value=int(t_shared.n_hops.min() + 1)),
        dict(metric="clock_MN_total_hops_max",
             value=int(t_shared.n_hops.max() + 1)),
        dict(metric="BANC_synapses_on_shared_leg",
             value=ints(de.banc_weight.sum())),
        dict(metric="MCNS_synapses_on_shared_leg",
             value=ints(de.mcns_weight.sum())),
        dict(metric="clocks_reached_by_aMe12_photo", value=len(a_clocks)),
        dict(metric="clocks_reached_by_non_aMe12_photo", value=len(n_clocks)),
        dict(metric="clocks_reached_by_both_photo_groups",
             value=len(a_clocks & n_clocks)),
        dict(metric="network_nodes", value=int(len(nodes))),
        dict(metric="network_edges", value=int(len(edges))),
    ]
    pd.DataFrame(summary).to_csv(TABLES / "08_summary.csv", index=False)

    pos = positions(pe, ce, de)
    page = render(nodes, edges, edge_labels(pe, ce, de), pos, node_groups)

    manifest = dict(
        script="analysis/194_shared_leg_network.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="type-level; Glut=I annotation only",
        shared_DNs=len(shared_dn),
        shared_leg_MNs=len(shared_mn),
        shared_DN_MN_BANC_pairs=int(len(de)),
        photo_clock_paths=int(len(p)),
        clock_DN_typed_paths_shared=int(t_shared.path.nunique()),
        network_nodes=int(len(nodes)),
        network_edges=int(len(edges)),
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
