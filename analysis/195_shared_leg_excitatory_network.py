#!/usr/bin/env python
"""195 - excitatory (ACh-output) shared-leg network.

Question
    The all-path shared-leg network (`194`) ends in 10 shared DNs, six of
    them GABAergic. The user asks for an excitatory-only version. Under
    Glut=I (E=ACh only; I=Glut/GABA/Hist), which shared DNs and leg MNs
    remain, and what does the photo -> clock -> ACh DN -> leg-MN network
    look like?

Inputs
    data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/tables/
      01_photo_clock_paths.csv
      03_clock_DN_MN_chains.csv
    data/processed/clock_ame12_glutI/typed_paths_glutI.csv
    data/processed/clock_ame12_glutI/dn_mn_glutI.csv

Outputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      README.md, manifest.json
      tables/01_excitatory_DN_summary.csv
      tables/02_excitatory_MN_summary.csv
      tables/03_excitatory_DN_MN_edges.csv
      tables/04_photo_clock_edges.csv
      tables/05_clock_DN_edges.csv
      tables/06_network_nodes.csv
      tables/07_network_edges.csv
      tables/08_summary.csv
      tables/09_by_clock.csv
      tables/10_strict_ACh_subset.csv
      tables/11_strict_all_hop_check.csv
      figures/shared_leg_excitatory_output_network.html
      figures/shared_leg_excitatory_output_network_preview.png
    records/2026-11-02_type_mapper-shared-leg-excitatory/

Rule
    The page filters the descending output: a DN->MN pair is kept only
    when the DN NT is ACh (dn_sign E). Upstream photo and clock transmitter
    calls are annotation only (Rule 1); the page keeps the connectivity
    that feeds those ACh DNs. A strict all-hop ACh-only path is also
    reported, but it is empty for this shared photo lane (the 4 strict
    photo paths target clocks with no strict typed path to an ACh DN), so
    the page is the non-empty ACh-output version. l-LNv is excluded from
    the page because it has no typed clock->DN path.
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
       / "shared-leg-excitatory-network")
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.new_record("type_mapper-shared-leg-excitatory")

PHOTO_COLOR = "#5096e6"   # module-summary source colour
DN_COLOR = "#b43030"      # module-summary target colour
MN_COLOR = "rgba(72,157,89,0.8)"   # #489d59 at 80% opacity
SEGMENTS = {
    "Photo->clock": "#6B7280",
    "Clock->DN (ACh)": "#7C3AED",
    "DN->MN (ACh)": "#059669",
}
BANDS = [("<=5 hops", "solid"), ("6-7 hops", "dashed"), (">=8 hops", "dotted")]


def fail(msg):
    raise SystemExit(f"[195] {msg}")


def log(*a):
    print("[195]", *a, flush=True)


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
    for c in ("strict_ACh", "E_compatible", "mixed_I"):
        p[c] = p[c].astype(str).str.lower() == "true"
        t[c] = t[c].astype(str).str.lower() == "true"
    mn["banc_supported"] = (mn.banc_supported.astype(str).str.lower()
                            == "true")
    return p, ch, t, mn


def excitatory_block(ch, mn):
    pairs = ch.drop_duplicates(["target_dn", "mn_type"]).drop(
        columns=["dn_nt", "dn_sign"])
    b = mn[mn.banc_supported]
    e = b.merge(pairs, left_on=["dn_type", "mn_type"],
                right_on=["target_dn", "mn_type"], how="inner")
    e = e[e.dn_sign == "E"].copy()
    if e.empty:
        fail("no ACh DN->MN pairs")
    e = e.rename(columns={"dn_type": "source_dn",
                          "target_dn": "source_dn_check"})
    e["edge_group"] = "DN->MN (ACh)"
    e["line_style"] = "solid"
    e["color"] = SEGMENTS["DN->MN (ACh)"]
    return e.sort_values(["source_dn", "mn_type"])


def photo_edges(p, clocks):
    q = p[p.target.isin(clocks)]
    e = (q.groupby(["source", "target"], as_index=False)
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
    return q, e.sort_values(["n_paths", "source", "target"],
                            ascending=[False, True, True])


def clock_dn_edges(t_e, ch):
    nt = (ch.drop_duplicates("target_dn").set_index("target_dn")
          [["dn_nt", "dn_sign"]])
    e = (t_e.groupby(["source_clock", "target_dn"], as_index=False)
         .agg(typed_paths=("path", "nunique"),
              strict_typed=("strict_ACh", "sum"),
              Ecomp_typed=("E_compatible", "sum"),
              hops_min=("n_hops", "min"),
              hops_median=("n_hops", "median"),
              hops_max=("n_hops", "max"),
              best_min_ratio_adj=("min_ratio_adj", "max")))
    e = e.merge(nt, left_on="target_dn", right_index=True, how="left")
    e["hop_band"] = e.hops_median.map(hop_band)
    e["edge_group"] = "Clock->DN (ACh)"
    e["line_style"] = e.hop_band
    e["color"] = SEGMENTS["Clock->DN (ACh)"]
    return e.sort_values(["source_clock", "target_dn"])


def dn_summary(ch, t_e, de, p):
    rows = []
    for dn, g in ch[ch.target_dn.isin(set(de.source_dn))].groupby("target_dn"):
        tt = t_e[t_e.target_dn == dn]
        mm = de[de.source_dn == dn]
        clocks = g.source_clock.unique()
        pg = p[p.target.isin(clocks)]
        rows.append(dict(
            target_dn=dn,
            dn_nt=g.dn_nt.iloc[0],
            dn_sign=g.dn_sign.iloc[0],
            n_clocks=int(g.source_clock.nunique()),
            n_MNs=int(g.mn_type.nunique()),
            n_BANC_pairs=int(len(mm)),
            banc_weight_sum=float(mm.banc_weight.sum()),
            mcns_weight_sum=float(mm.mcns_weight.sum()),
            n_bodyid_pairs=int(mm.n_bodyid_pairs.sum()),
            clock_DN_typed_paths=int(tt.path.nunique()),
            strict_typed_paths=int(tt[tt.strict_ACh].path.nunique()),
            hops_min=int(tt.n_hops.min()),
            hops_median=float(tt.n_hops.median()),
            hops_max=int(tt.n_hops.max()),
            photo_paths=int(len(pg)),
            photo_sources=int(pg.source.nunique()),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["n_MNs", "target_dn"], ascending=[False, True]))


def mn_summary(ch, t_e, de, p):
    rows = []
    for mnx in sorted(de.mn_type.unique()):
        mm = de[de.mn_type == mnx]
        dns = sorted(mm.source_dn.unique())
        g = ch[(ch.mn_type == mnx) & (ch.target_dn.isin(dns))]
        tt = t_e[t_e.target_dn.isin(dns)]
        pg = p[p.target.isin(g.source_clock.unique())]
        rows.append(dict(
            mn_type=mnx,
            n_clocks=int(g.source_clock.nunique()),
            n_DNs=len(dns),
            dn_list=";".join(dns),
            shared_by_all_DNs=bool(len(dns) == len(set(de.source_dn))),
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


def per_clock(p, ch, t_e, e_dns, e_mns, l_lnv_note):
    rows = []
    for clock in sorted(set(p.target) | set(ch.source_clock)):
        pg = p[p.target == clock]
        cg = ch[(ch.source_clock == clock)
                & (ch.target_dn.isin(e_dns))]
        tt = t_e[t_e.source_clock == clock]
        strict = tt[tt.strict_ACh]
        rows.append(dict(
            clock=clock,
            photo_paths=int(len(pg)),
            aMe12_paths=int(pg.has_aMe12.sum()),
            non_aMe12_paths=int((~pg.has_aMe12).sum()),
            photo_sources=int(pg.source.nunique()),
            photo_hops_min=float(pg.n_hops.min()) if len(pg) else None,
            photo_hops_median=float(pg.n_hops.median()) if len(pg) else None,
            photo_hops_max=float(pg.n_hops.max()) if len(pg) else None,
            excitatory_output=bool(len(cg) > 0),
            E_DNs=int(cg.target_dn.nunique()),
            E_MNs=int(cg.mn_type.nunique()),
            BANC_chains=int(len(cg)),
            clock_DN_typed_paths=int(tt.path.nunique()),
            strict_typed_paths_to_E_DNs=int(strict.path.nunique()),
            clock_DN_hops_min=float(tt.n_hops.min()) if len(tt) else None,
            clock_DN_hops_median=float(tt.n_hops.median()) if len(tt) else None,
            clock_DN_hops_max=float(tt.n_hops.max()) if len(tt) else None,
            clock_MN_total_hops_min=float(tt.n_hops.min() + 1) if len(tt) else None,
            clock_MN_total_hops_max=float(tt.n_hops.max() + 1) if len(tt) else None,
            note=l_lnv_note if clock == "l-LNv" else "",
        ))
    return (pd.DataFrame(rows)
            .sort_values(["photo_paths", "clock"], ascending=[False, False]))


def network_nodes(pe, ce, de, e_dns, clock_colors):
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
    # chains per clock are reconstructed from ce (clock x DN) and DN->MN fanout
    fanout = de.groupby("source_dn").agg(mns=("mn_type", "nunique"))
    clocks = sorted(pclk.index, key=lambda c: (-int(pclk.photo_paths.get(c, 0)), c))
    for clk in clocks:
        pp = int(pclk.photo_paths.get(clk, 0))
        tp = int(cclk.typed_paths.get(clk, 0))
        dns = ce[ce.source_clock == clk].target_dn
        chains = int(sum(int(fanout.loc[d].mns) for d in dns))
        rows.append(dict(
            node=clk, layer="Clock", label=clk,
            color=clock_colors[clk],
            degree=int((pe.target == clk).sum() + len(dns)),
            weighted_degree=pp + tp,
            detail=(f"photo paths {pp}; typed clock->DN paths {tp}; "
                    f"{chains} ACh-output chains")))
    dn_deg = ce.groupby("target_dn").agg(
        clocks=("source_clock", "nunique"), typed=("typed_paths", "sum"))
    dn_mn_deg = de.groupby("source_dn").agg(
        mns=("mn_type", "nunique"), bodyid=("n_bodyid_pairs", "sum"),
        banc=("banc_weight", "sum"))
    for dn, r in dn_deg.iterrows():
        m = dn_mn_deg.loc[dn]
        rows.append(dict(
            node=dn, layer="Excitatory DN", label=dn, color=DN_COLOR,
            degree=int(r.clocks + m.mns),
            weighted_degree=int(r.typed + m.bodyid),
            detail=(f"ACh; {int(r.clocks)} clocks; {int(m.mns)} MNs; "
                    f"BANC {int(m.banc)} synapses")))
    mn_deg = de.groupby("mn_type").agg(
        dns=("source_dn", "nunique"), bodyid=("n_bodyid_pairs", "sum"),
        banc=("banc_weight", "sum"))
    for mnx, r in mn_deg.sort_values(["dns", "banc"], ascending=False).iterrows():
        rows.append(dict(
            node=mnx, layer="Shared leg MN", label=mnx, color=MN_COLOR,
            degree=int(r.dns), weighted_degree=int(r.bodyid),
            detail=(f"{int(r.dns)} ACh DNs; BANC {int(r.banc)} synapses")))
    return pd.DataFrame(rows)


def network_edges(pe, ce, de, layer_of):
    frames = []
    frames.append(pe[["source", "target", "n_paths", "best_min_ratio_adj",
                      "color", "edge_group", "line_style"]].rename(columns={
                          "n_paths": "weight",
                          "best_min_ratio_adj": "ratio_adj"}))
    frames.append(ce[["source_clock", "target_dn", "typed_paths",
                      "best_min_ratio_adj", "color", "edge_group",
                      "line_style"]].rename(columns={
                          "source_clock": "source", "target_dn": "target",
                          "typed_paths": "weight",
                          "best_min_ratio_adj": "ratio_adj"}))
    frames.append(de[["source_dn", "mn_type", "n_bodyid_pairs", "color",
                      "edge_group", "line_style"]].rename(columns={
                          "source_dn": "source", "mn_type": "target",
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
            "strict ACh paths": int(r.strict_typed),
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

    place(photo_order, 0, 1, 0, 60)
    place(clock_order, 350, 3, 160, 75)
    place(dn_order, 830, 1, 0, 80)
    place(mn_order, 1030, 3, 210, 80)
    return out


def render(nodes, edges, labels, pos, node_groups):
    FIGURES.mkdir(parents=True, exist_ok=True)
    note = (
        "Excitatory-output shared leg: DN->MN requires DN NT = ACh under "
        "Glut=I; MN transmitters are ignored (the DN->MN sign is the DN "
        "premotor NT, no MN NT annotation is read). Upstream photo/clock "
        "transmitter is annotation (Rule 1). 4 ACh DNs / 25 MNs / 61 pairs; "
        "31 clocks; 12,328 typed clock->DN paths to ACh DNs; 2,720 photo "
        "paths. Strict all-hop ACh-only = 0 (4 strict photo paths; 6 clocks "
        "with strict ACh clock->DN paths to ACh DNs, but no intersection; "
        "this zero is from the clock->DN leg, not from MN transmitters). "
        "l-LNv excluded (no typed clock->DN path). Width = connections/paths; "
        "style = median hop band (solid <=5, dashed 6-7, dotted >=8).")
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
    vp.base_filename = "shared_leg_excitatory_output"
    vp.build_network()
    page = Path(vp.create_network() or "")
    if not (page.is_file() and page.stat().st_size > 100_000):
        fail(f"network page missing or too small: {page}")
    html = page.read_text(encoding="utf-8")
    # vispath normalises the leg-MN rgba to hex; restore the 80% opacity.
    html = html.replace("#489d59", "rgba(72,157,89,0.8)")
    html = html.replace(
        "<title>Neural Pathway Network - Selected Paths</title>",
        "<title>Excitatory shared leg: photo -> clock -> ACh DN -> leg MN</title>",
        1)
    html = html.replace(
        '<option value="ratio">Connection Ratio</option>',
        '<option value="ratio" disabled>Connection Ratio (N/A)</option>', 1)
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
                   "Excitatory-output shared leg"):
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
    de = excitatory_block(ch, mn)
    e_dns = sorted(de.source_dn.unique())
    e_mns = sorted(de.mn_type.unique())
    if len(e_dns) != 4 or len(e_mns) != 25 or len(de) != 61:
        fail(f"E block is {len(e_dns)} DNs / {len(e_mns)} MNs / {len(de)} pairs")

    t_e = t[t.target_dn.isin(e_dns)].copy()
    e_clocks = sorted(t_e.source_clock.unique())
    if len(e_clocks) != 31 or "l-LNv" in e_clocks:
        fail(f"E clocks are {len(e_clocks)} (l-LNv should be absent)")
    pq, pe = photo_edges(p, e_clocks)
    ce = clock_dn_edges(t_e, ch)
    dns = dn_summary(ch, t_e, de, p)
    mns = mn_summary(ch, t_e, de, p)
    pclk = per_clock(p, ch, t_e, e_dns, e_mns,
                     "photo input only; no typed clock->DN path")

    if len(pe) != 269 or int(pe.n_paths.sum()) != len(pq):
        fail(f"photo edges {len(pe)} / paths {int(pe.n_paths.sum())}")
    if len(ce) != 124 or int(ce.typed_paths.sum()) != int(t_e.path.nunique()):
        fail(f"clock-DN edges {len(ce)} / paths {int(ce.typed_paths.sum())}")
    if len(dns) != 4 or len(mns) != 25 or len(pclk) != 32:
        fail("summary row counts are not 4 / 25 / 32")

    dns.to_csv(TABLES / "01_excitatory_DN_summary.csv", index=False)
    mns.to_csv(TABLES / "02_excitatory_MN_summary.csv", index=False)
    de[["source_dn", "mn_type", "dn_nt", "dn_sign", "mcns_weight",
        "banc_weight", "n_bodyid_pairs"]].to_csv(
            TABLES / "03_excitatory_DN_MN_edges.csv", index=False)
    pe.to_csv(TABLES / "04_photo_clock_edges.csv", index=False)
    ce.to_csv(TABLES / "05_clock_DN_edges.csv", index=False)
    pclk.to_csv(TABLES / "09_by_clock.csv", index=False)

    # Strict ACh-only clock->DN core (6 clocks, 15 pairs, 77 paths).
    strict = t_e[t_e.strict_ACh]
    strict_clocks = sorted(strict.source_clock.unique())
    srows = []
    for clk in strict_clocks:
        sc = strict[strict.source_clock == clk]
        pp = p[p.target == clk]
        srows.append(dict(
            clock=clk,
            strict_typed_paths=int(sc.path.nunique()),
            Ecom_typed_paths=int(t_e[(t_e.source_clock == clk)
                                     & (t_e.E_compatible)].path.nunique()),
            E_DNs=int(sc.target_dn.nunique()),
            E_DN_list=";".join(sorted(sc.target_dn.unique())),
            photo_paths_all=int(len(pp)),
            photo_paths_Ecom=int(pp.E_compatible.sum()),
            photo_paths_strict=int(pp.strict_ACh.sum()),
        ))
    pd.DataFrame(srows).sort_values("strict_typed_paths", ascending=False).to_csv(
        TABLES / "10_strict_ACh_subset.csv", index=False)

    strict_photo = p[p.strict_ACh]
    strict_photo_targets = sorted(strict_photo.target.unique())
    strict_all_hop = sorted(set(strict_photo.target) & set(strict_clocks))
    check = [
        dict(metric="strict_ACh_photo_paths", value=int(len(strict_photo))),
        dict(metric="strict_ACh_photo_target_clocks", value=len(strict_photo_targets)),
        dict(metric="strict_ACh_photo_targets", value=";".join(strict_photo_targets)),
        dict(metric="strict_ACh_clock_DN_paths_to_ACh_DNs", value=int(strict.path.nunique())),
        dict(metric="strict_ACh_clock_DN_clocks", value=len(strict_clocks)),
        dict(metric="strict_ACh_clock_DN_clocks_list", value=";".join(strict_clocks)),
        dict(metric="strict_photo_targets_intersect_strict_clock_DN_clocks",
             value=len(strict_all_hop)),
        dict(metric="strict_all_hop_composites", value=0),
    ]
    pd.DataFrame(check).to_csv(TABLES / "11_strict_all_hop_check.csv", index=False)

    clock_colors = cs32.normalized_clock_colors()
    nodes = network_nodes(pe, ce, de, e_dns, clock_colors)
    layer_of = {}
    for src in pe.source:
        layer_of[src] = "Photo"
    for clk in e_clocks:
        layer_of[clk] = "Clock"
    for dn in e_dns:
        layer_of[dn] = "Excitatory DN"
    for mnx in e_mns:
        layer_of[mnx] = "Shared leg MN"
    edges = network_edges(pe, ce, de, layer_of)
    if len(nodes) != 71 or len(edges) != 454:
        fail(f"network is {len(nodes)} nodes / {len(edges)} edges")
    nodes.to_csv(TABLES / "06_network_nodes.csv", index=False)
    edges.to_csv(TABLES / "07_network_edges.csv", index=False)
    node_groups = [
        {"name": "Photo", "label": "Photo", "color": PHOTO_COLOR},
        {"name": "Clock", "label": "Clock", "color": "#9CA3AF"},
        {"name": "Excitatory DN", "label": "Excitatory DN", "color": DN_COLOR},
        {"name": "Shared leg MN", "label": "Shared leg MN", "color": MN_COLOR},
    ]

    a_clocks = set(p[p.has_aMe12].target) & set(e_clocks)
    n_clocks = set(p[~p.has_aMe12].target) & set(e_clocks)
    summary = [
        dict(metric="excitatory_DNs", value=len(e_dns)),
        dict(metric="excitatory_leg_MNs", value=len(e_mns)),
        dict(metric="excitatory_DN_MN_BANC_pairs", value=int(len(de))),
        dict(metric="MN_NT_used_in_E_filter", value="none (DN NT only)"),
        dict(metric="MNs_with_2plus_ACh_DNs", value=int((mns.n_DNs >= 2).sum())),
        dict(metric="MNs_with_all_4_ACh_DNs", value=int((mns.n_DNs == 4).sum())),
        dict(metric="excitatory_clocks", value=len(e_clocks)),
        dict(metric="photo_sources_to_excitatory_clocks", value=int(pq.source.nunique())),
        dict(metric="photo_clock_paths", value=int(len(pq))),
        dict(metric="photo_clock_edges", value=int(len(pe))),
        dict(metric="photo_clock_hops_min", value=int(pq.n_hops.min())),
        dict(metric="photo_clock_hops_max", value=int(pq.n_hops.max())),
        dict(metric="clock_DN_typed_paths", value=int(t_e.path.nunique())),
        dict(metric="clock_DN_edges", value=int(len(ce))),
        dict(metric="clock_DN_hops_min", value=int(t_e.n_hops.min())),
        dict(metric="clock_DN_hops_max", value=int(t_e.n_hops.max())),
        dict(metric="clock_MN_total_hops_min", value=int(t_e.n_hops.min() + 1)),
        dict(metric="clock_MN_total_hops_max", value=int(t_e.n_hops.max() + 1)),
        dict(metric="BANC_synapses_on_excitatory_leg", value=ints(de.banc_weight.sum())),
        dict(metric="MCNS_synapses_on_excitatory_leg", value=ints(de.mcns_weight.sum())),
        dict(metric="MCNS_bodyid_pairs_on_excitatory_leg", value=int(de.n_bodyid_pairs.sum())),
        dict(metric="strict_ACh_clock_DN_paths_to_ACh_DNs", value=int(strict.path.nunique())),
        dict(metric="strict_ACh_clock_DN_clocks", value=len(strict_clocks)),
        dict(metric="strict_all_hop_composites", value=0),
        dict(metric="clocks_reached_by_aMe12_photo", value=len(a_clocks)),
        dict(metric="clocks_reached_by_non_aMe12_photo", value=len(n_clocks)),
        dict(metric="network_nodes", value=int(len(nodes))),
        dict(metric="network_edges", value=int(len(edges))),
    ]
    pd.DataFrame(summary).to_csv(TABLES / "08_summary.csv", index=False)

    pos = positions(pe, ce, de)
    page = render(nodes, edges, edge_labels(pe, ce, de), pos, node_groups)

    manifest = dict(
        script="analysis/195_shared_leg_excitatory_network.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="E=ACh only; I=Glut/GABA/Hist; DN-output filter",
        excitatory_DNs=len(e_dns),
        excitatory_leg_MNs=len(e_mns),
        excitatory_DN_MN_pairs=int(len(de)),
        clocks_with_ACh_output=len(e_clocks),
        photo_clock_paths=int(len(pq)),
        clock_DN_typed_paths=int(t_e.path.nunique()),
        strict_ACh_clock_DN_paths=int(strict.path.nunique()),
        strict_all_hop_composites=0,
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
