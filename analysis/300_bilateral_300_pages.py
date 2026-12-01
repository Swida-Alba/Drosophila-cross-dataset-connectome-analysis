#!/usr/bin/env python
"""300 — interactive pages for the 20-type 300-synapse summary.

Question
    The 20-type summary needs the same interactive pages as the 14-type
    folder: the 20 x 29 bilateral-cell heatmap, the FM-shared network, and
    the left/right concept page.

Inputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/tables/{01,14,18}
    data/clock-upstream-2hop/bilateral/selection_300/tables/{01,06}
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/top10/tables/41_fmshared_edge_cell_scopes.csv
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv
    user_data/network_layouts/clock_upstream_14type_{forward,reverse}_layout.json

Outputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/figures/
      upstream_clock_network.html
      upstream_clock_matrix_bilateral_cells_heatmap.html
      upstream_bilateral_sides_network.html
      clock_to_upstream_network.html
    records/<date>_type_mapper-clock-upstream-300-pages/
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

sys.path.insert(0, str(be.VISPATH))
from vispath_pkg.vispath import VisConnMatInteractive, VisualizePath  # noqa
from vispath_pkg import VisualizePath as _VP  # noqa: F401


def load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m202 = load("m202_260", "202_clock_upstream_hub_network.py")
m205 = load("m205_260", "205_clock_top10_hub_network.py")
m236 = load("m236_260", "236_clock_to_upstream_bilateral.py")
m66 = m205.m66

BIL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
SEL = BIL / "selection_300"
OUT = be.PROJECT / "data" / "clock-upstream-2hop" / \
    "bilateral-upstream-300synpases"
FIGURES = OUT / "figures"
SIDE_COLOR = {"L": "#1F4E79", "R": "#C0392B"}
LAYOUTS = be.PROJECT / "user_data" / "network_layouts"
FEEDBACK_COLOR = "#66BBE5"
NO_FEEDBACK_COLOR = "#CCCCCC"


def log(*a):
    print(*a, flush=True)


def _hex_color(value):
    m = re.match(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", str(value))
    return "#%02x%02x%02x" % tuple(map(int, m.groups())) if m else \
        str(value).lower()


def _page_elements(page):
    text = Path(page).read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\]),\s*"
                  r"edges:\s*(\[.*?\])\s*\};", text, re.S)
    if not m:
        raise SystemExit("[300 GATE FAIL] no embedded elements array")
    return json.loads(m.group(1)), json.loads(m.group(2))


def _bake_saved_style(page, layout_file, color_of, extra_positions, hidden,
                      fit=False):
    """Bake a saved 20-type network layout into a 20-type page.

    Positions and per-node colours/geometry come from the saved
    `network-state`; shared nodes keep their exact coordinates and the three
    types outside the 14 take the named vacated slots. The state is embedded
    as a vispath portable bundle, so the page opens on this arrangement and
    style instead of a fresh fcose layout.
    """
    ref = json.loads(Path(layout_file).read_text(encoding="utf-8"))
    rs = ref["state"]
    rpos = {p["id"]: p["position"] for p in rs["positions"]}
    rcol = {c["id"]: _hex_color(c["color"]) for c in rs["colors"]}
    rgrp = rs.get("assignedGroups") or {}
    nodes, edges = _page_elements(page)
    ids = [n["data"]["id"] for n in nodes]
    missing = [k for k in ids if k not in rpos and k not in extra_positions]
    if missing:
        raise SystemExit(f"[300 GATE FAIL] no saved position for {missing}")
    if set(color_of) != set(ids):
        raise SystemExit("[300 GATE FAIL] colour map is not the node set")
    pos = []
    for k in ids:
        p = rpos.get(k) or extra_positions[k]
        pos.append({"id": k, "position": {"x": float(p["x"]),
                                          "y": float(p["y"])}})
    colors = [{"id": k, "color": color_of[k], "opacity": 1} for k in ids]
    geometry = [{"id": k, "width": 120, "height": 40}
                for k in ids if k not in hidden]
    visibility = [{"id": k, "visible": k not in hidden,
                   "hidden": k in hidden} for k in ids]
    state = {
        "version": rs.get("version"),
        "positions": pos,
        "zoom": (None if fit else rs.get("zoom")),
        "pan": (None if fit else rs.get("pan")),
        "nodeGeometry": geometry,
        "edgeGeometry": [],
        "colors": colors,
        "edgeStyles": [],
        "visibility": visibility,
        "edgeVisibility": [],
        "assignedGroups": {k: rgrp.get(k, next(
            n["data"].get("role", "source") for n in nodes
            if n["data"]["id"] == k)) for k in ids},
        "groupDefaults": rs.get("groupDefaults") or {},
        "customGroups": rs.get("customGroups") or {},
        "background": rs.get("background"),
        "labelFontColor": rs.get("labelFontColor"),
        "labelsVisible": rs.get("labelsVisible"),
        "labelPosition": rs.get("labelPosition"),
        "edgeWeightLabels": rs.get("edgeWeightLabels"),
        "hemisphereMirrorEnabled": rs.get("hemisphereMirrorEnabled"),
        "reciprocal": rs.get("reciprocal"),
        "edgeRoute": rs.get("edgeRoute"),
        "edgeAnchor": {"mode": (rs.get("edgeAnchor") or {}).get(
            "mode", "center"), "overrides": []},
        "filter": rs.get("filter"),
        "hideToggles": rs.get("hideToggles"),
        "globalStyles": rs.get("globalStyles"),
        "edgeWidth": rs.get("edgeWidth"),
        "edgeWidthScale": rs.get("edgeWidthScale"),
        "arrowSize": rs.get("arrowSize"),
        "arrowsHidden": rs.get("arrowsHidden"),
        "fontSize": rs.get("fontSize"),
        "nodeSize": rs.get("nodeSize"),
        "timestamp": datetime.utcnow().isoformat(
            timespec="milliseconds") + "Z",
        "graphName": Path(page).stem,
    }
    for n in nodes:
        n["position"] = next(p["position"] for p in pos
                             if p["id"] == n["data"]["id"])
        n["data"]["color"] = color_of[n["data"]["id"]]
    bundle = {"version": 1, "state": state, "elements": nodes + edges}
    payload = json.dumps(bundle, ensure_ascii=False,
                         separators=(",", ":")).replace("<", "\\u003c")
    tag = ('<script id="vispath-portable-state" type="application/json">'
           f'{payload}</script>\n')
    text = Path(page).read_text(encoding="utf-8", errors="ignore")
    if 'id="vispath-portable-state"' in text:
        text = re.sub(
            r'<script id="vispath-portable-state" '
            r'type="application/json">.*?</script>\n?', tag, text,
            count=1, flags=re.S)
    else:
        if "</head>" not in text:
            raise SystemExit("[300 GATE FAIL] page has no </head>")
        text = text.replace("</head>", tag + "</head>", 1)
    Path(page).write_text(text, encoding="utf-8")
    # gates: bundle parses, covers every node, carries the manual style
    m = re.search(r'<script id="vispath-portable-state" '
                  r'type="application/json">(.*?)</script>', text, re.S)
    got = json.loads(m.group(1))
    gs = got["state"]
    if {p["id"] for p in gs["positions"]} != set(ids):
        raise SystemExit("[300 GATE FAIL] baked positions not the node set")
    if (gs["globalStyles"]["fontSize"], gs["globalStyles"]["nodeSize"],
            gs["globalStyles"]["edgeWidth"]) != (16, 60, 15):
        raise SystemExit("[300 GATE FAIL] manual size style not baked")
    if text.index('id="vispath-portable-state"') > \
            text.index("function readPortableNetwork"):
        raise SystemExit("[300 GATE FAIL] portable state is after the app")
    return len(ids), len(edges), len(hidden)


def main():
    log(f"[300] 300-synapse pages — {datetime.now():%Y-%m-%d %H:%M:%S}")
    FIGURES.mkdir(parents=True, exist_ok=True)
    sel = pd.read_csv(SEL / "tables" / "01_selection.csv",
                      dtype={"pre_key": str})
    colors = pd.read_csv(SEL / "tables" / "06_type_colors.csv",
                         dtype={"pre_key": str})
    mem = pd.read_csv(SEL / "tables" / "02_membership.csv",
                      dtype={"pre_key": str, "bodyId_pre": str})
    e10 = pd.read_csv(BIL / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str, "clock_type": str})
    e10 = e10[e10.pre_key.isin(sel.pre_key)].copy()
    sc = pd.read_csv(BIL / "top10" / "tables"
                     / "41_fmshared_edge_cell_scopes.csv",
                     dtype={"pre_key": str, "clock_type": str})
    sc = sc[sc.pre_key.isin(sel.pre_key)].copy()
    nodes15 = pd.read_csv(BIL / "top10_hub" / "tables"
                          / "15_top10_hub_nodes.csv", dtype={"node": str})
    hue = dict(zip(colors.pre_key, colors.type_color))
    keys = list(sel.sort_values("rank_syn").pre_key)
    #: upstream types that also receive clock feedback — the saved 20-type
    #: style paints these light blue and the rest grey (and hides the grey
    #: ones on the reverse page)
    feedback = set(pd.read_csv(
        BIL / "clock_to_upstream" / "tables"
        / "03_fmshared_clock_to_upstream.csv",
        dtype={"upstream_key": str}).upstream_key) & set(keys)
    fwd_state = json.loads(
        (LAYOUTS / "clock_upstream_14type_forward_layout.json")
        .read_text(encoding="utf-8"))["state"]
    rev_state = json.loads(
        (LAYOUTS / "clock_upstream_14type_reverse_layout.json")
        .read_text(encoding="utf-8"))["state"]
    fwd_pos = {p["id"]: p["position"] for p in fwd_state["positions"]}
    rev_pos = {p["id"]: p["position"] for p in rev_state["positions"]}
    fwd_col = {c["id"]: _hex_color(c["color"]) for c in fwd_state["colors"]}
    rev_col = {c["id"]: _hex_color(c["color"]) for c in rev_state["colors"]}

    #: 20 x 29 bilateral-cell heatmap
    names = pd.read_csv(OUT / "tables"
                        / "01_coverage_top20_bilateral_cells.csv",
                        dtype={"pre_key": str}).set_index("pre_key")
    mat = pd.read_csv(OUT / "tables"
                      / "14_upstream_clock_matrix_bilateral_cells.csv",
                      index_col=0)
    cols = list(mat.columns)
    fill, fill_value, outline = {}, {}, {}
    for r in e10.itertuples():
        row = names.loc[r.pre_key, "pre_display_bilateral_cells"]
        v = float(sc[(sc.pre_key == r.pre_key)
                     & (sc.clock_type == r.clock_type)]
                  .syn_bilateral_cells_fm_mean.iloc[0])
        fill[(row, r.clock_type)] = r.nt_label
        fill_value[(row, r.clock_type)] = v
        if r.banc_direct:
            outline[(row, r.clock_type)] = {"width": 1.6, "color": "#333333"}
    for row in mat.index:
        for col in cols:
            fill.setdefault((row, col), "None")
            fill_value.setdefault((row, col), 0.0)
    fill_scale = {"None": "#FFFFFF"}
    for nt in sorted(set(e10.nt)):
        label = m202.NT_LABELS[nt]
        if nt == "unknown":
            fill_scale[label] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        elif nt in m66.TX_RAMPS:
            fill_scale[label] = m66.TX_RAMPS[nt]
        else:
            fill_scale[label] = ["#FFFFFF", m202.NT_COLORS[nt]]
    page = FIGURES / "upstream_clock_matrix_bilateral_cells_heatmap.html"
    VisConnMatInteractive(
        cmat=mat, filename=str(page),
        title="20 upstream types > 300 synapses — bilateral-cell synapses "
              "(NT hue, shade = synapses; dark outline = BANC direct)",
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=[[0, "#ffffff"], [1, "#1F4E79"]],
        zmin=0.0, zmax=float(mat.values.max()),
        metric_name="bilateral-cell synapses (FAFB+MCNS mean)",
        square_cells=False, inline_plotly=True,
        margin_left=170, margin_bottom=190,
        init_width=1500, init_height=780,
        cell_fill=fill, fill_scale=fill_scale,
        fill_label="Transmitter (shade = synapses)",
        fill_value=fill_value, fill_range=(0.0, 800.0),
        cell_outline=outline, cell_value_decimals=0,
        cell_value_ignore="0", cell_value_integers_bare=True)
    if not page.is_file() or page.stat().st_size < 100_000:
        raise SystemExit("[300 GATE FAIL] heatmap page missing or too small")
    log(f"[300]   {page.name}")

    #: FM-shared network: 20 upstream + 27 reached clocks + 5 orphans
    up = pd.DataFrame([
        {"node": k, "label": k, "role": "upstream",
         "class": names.loc[k, "pre_class"], "color": m202.PARTNER_GREY,
         "orphan": False} for k in keys])
    clk = nodes15[nodes15.role == "clock"].copy()
    clk = clk[["node", "label", "role", "class", "color", "orphan"]]
    nodes = pd.concat([up, clk], ignore_index=True)
    if len(nodes) != 52:
        raise SystemExit(f"[300 GATE FAIL] expected 52 nodes, got {len(nodes)}")
    roster = m202.m193._roster()
    counts = {lab: {t: len(ids) for t, ids in roster[lab][1].items()}
              for lab in ("FAFB", "MCNS")}
    info = {}
    for r in nodes.itertuples():
        if r.role == "upstream":
            m = mem[mem.pre_key == r.node]
            info[r.node] = {
                lab: f"{names.loc[r.node, 'pre_display_bilateral_cells']} "
                     f"({int((m.dataset == lab).sum())} cells)"
                for lab in ("FAFB", "MCNS")}
        else:
            info[r.node] = {lab: f"{counts[lab].get(r.node, 0)} neurons"
                            for lab in ("FAFB", "MCNS")}
    old = m202.build_node_dataset_info
    m202.build_node_dataset_info = lambda n, include_banc=True: info
    m202.FIGURES = FIGURES
    raw = m202.render(
        e10, nodes.assign(label=nodes.node), "clock_bilateral_300",
        note_extra=" The 20 types are the FM-shared upstream types above "
                   "300 mean clock synapses; node labels are ids so an "
                   "exported position file applies on re-import. Isolated "
                   "clock nodes receive no bilateral upstream from these 20: "
                   + ", ".join(sorted(nodes.loc[nodes.orphan, "node"])) + ".",
        layout="fcose", fm_only=True)
    m202.build_node_dataset_info = old
    raw = Path(raw)
    target = FIGURES / "upstream_clock_network.html"
    if raw != target:
        raw.replace(target)
    if target.stat().st_size < 100_000:
        raise SystemExit("[300 GATE FAIL] network page too small")
    #: the 14-type summary page has no white label chip; match it
    text = target.read_text(encoding="utf-8", errors="ignore")
    needle_txt = "'text-halign': 'center',"
    if "'text-outline-width': '0px'" not in text:
        text = text.replace(
            needle_txt,
            needle_txt + "\n                        'text-outline-width': '0px',"
                         "\n                        'text-background-opacity': 0,"
                         "\n                        'text-margin-y': '0px',", 1)
        target.write_text(text, encoding="utf-8")
    for probe in ("'text-outline-width': '0px'",
                  "'text-background-opacity': 0",
                  "'text-margin-y': '0px'"):
        if probe not in text:
            raise SystemExit(f"[300 GATE FAIL] network page lacks {probe!r}")
    log(f"[300]   {target.name} ({len(e10)} edges / {len(nodes)} nodes)")
    #: the saved 20-type arrangement; colours are the current Category20 set
    #: their coordinates, the nine upstream types outside the 14 join a third
    #: column so the 20-type graph keeps the saved layout
    fcolors = {}
    for k in nodes.node:
        if k in keys:
            fcolors[k] = (FEEDBACK_COLOR if k in feedback
                          else NO_FEEDBACK_COLOR)
        else:
            if k not in fwd_col:
                raise SystemExit(f"[300 GATE FAIL] no saved colour for {k}")
            fcolors[k] = fwd_col[k]
    fnew = [k for k in keys if k not in fwd_pos]
    fextra = {k: {"x": 1302.5, "y": 373.7 + 130.0 * i}
              for i, k in enumerate(fnew)}
    count, ne, nh = _bake_saved_style(
        target, LAYOUTS / "clock_upstream_20type_forward_layout.json",
        fcolors, {}, set(), fit=False)
    log(f"[300]   baked manual layout/style: {count} nodes / {ne} edges, "
        f"feedback blue = {', '.join(sorted(feedback))}")

    #: the reverse network: clock types -> the 20 upstream types, in the
    #: 236/14-type grammar. `03` is the FM-shared reverse edge table; the
    #: BANC reverse table supplies direct-support flags.
    rev_src = pd.read_csv(BIL / "clock_to_upstream" / "tables"
                          / "03_fmshared_clock_to_upstream.csv",
                          dtype={"upstream_key": str, "clock_type": str})
    rev_src = rev_src[rev_src.upstream_key.isin(keys)].copy()
    banc_rev = pd.read_csv(BIL / "clock_to_upstream" / "tables"
                           / "01_clock_to_upstream_edges_banc_v888.csv",
                           dtype={"upstream_key": str, "clock_type": str})
    banc_rev = banc_rev[banc_rev.upstream_key.isin(keys)
                        & banc_rev.passes.eq(True)].copy()
    if not len(rev_src):
        raise SystemExit("[300 GATE FAIL] no 20-type reverse FM-shared edge")
    if set(rev_src.upstream_key) - set(keys):
        raise SystemExit("[300 GATE FAIL] reverse edges outside the 20")
    rev = m236._reverse_edges(rev_src, {"BANC": [banc_rev]})
    clock_set = set(rev.source)
    clock_colors = m202.m193.cs.normalized_clock_colors()
    rnodes = [{"node": c, "label": c, "role": "clock", "class": "clock",
               "color": clock_colors.get(c, m202.CLOCK)}
              for c in sorted(clock_set)]
    reached = set(rev.target)
    for k in keys:
        rnodes.append({"node": k, "label": k, "role": "upstream",
                       "class": "upstream", "color": m202.PARTNER_GREY})
    rnodes = pd.DataFrame(rnodes)
    rnodes["orphan"] = ~rnodes.node.isin(clock_set | reached)
    old_info = m202.build_node_dataset_info
    m202.build_node_dataset_info = lambda n, include_banc=True: info
    rraw = m202.render(
        rev, rnodes.assign(label=rnodes.node), "clock_to_upstream_300",
        note_extra=" Reverse of the upstream->clock network: clock types "
                   "presynaptic to the 20 upstream types above 300 FM-mean "
                   "synapses at >1 % adj ratio. Grey upstream nodes with no "
                   "edge receive no FM-shared clock feedback: "
                   + ", ".join(sorted(set(keys) - reached)) + ".",
        layout="fcose", fm_only=True)
    m202.build_node_dataset_info = old_info
    rraw = Path(rraw)
    rtarget = FIGURES / "clock_to_upstream_network.html"
    if rraw != rtarget:
        rraw.replace(rtarget)
    #: the 14-type reverse page's label style (no white chip)
    rtext = rtarget.read_text(encoding="utf-8", errors="ignore")
    rneedle = "'text-halign': 'center',"
    if "'text-background-opacity': 0" not in rtext:
        rtext = rtext.replace(
            rneedle, rneedle + "\n                        "
            "'text-background-opacity': 0,"
            "\n                        'text-margin-y': '0px',", 1)
        rtarget.write_text(rtext, encoding="utf-8")
    if rtarget.stat().st_size < 100_000:
        raise SystemExit("[300 GATE FAIL] reverse network too small")
    log(f"[300]   {rtarget.name} ({len(rev)} edges / {len(rnodes)} nodes; "
        f"{int(rnodes.orphan.sum())} orphan upstream)")
    #: the saved reverse arrangement: shared clock/feedback nodes keep their
    #: coordinates, the nine new upstream types join the hidden top row, and
    #: every no-feedback upstream is hidden as in the saved state
    rcolors = {}
    for r in rnodes.itertuples():
        if r.node in keys:
            rcolors[r.node] = (FEEDBACK_COLOR if r.node in reached
                               else NO_FEEDBACK_COLOR)
        else:
            if r.node not in rev_col:
                raise SystemExit(f"[300 GATE FAIL] no saved colour for {r.node}")
            rcolors[r.node] = rev_col[r.node]
    rhide = set(keys) - reached
    rnew = [k for k in keys if k not in rev_pos]
    rextra = {k: {"x": 452.0 + 72.0 * i,
                  "y": rev_pos["aMe12"]["y"]}
              for i, k in enumerate(rnew)}
    count, ne, nh = _bake_saved_style(
        rtarget, LAYOUTS / "clock_upstream_20type_reverse_layout.json",
        rcolors, {}, rhide, fit=False)
    log(f"[300]   baked manual layout/style: {count} nodes / {ne} edges, "
        f"{nh} hidden no-feedback upstreams")
    #: keep the summary README/index in step with this extra page
    rp = OUT / "README.md"
    rt = rp.read_text(encoding="utf-8")
    row = (f"| `figures/clock_to_upstream_network.html` | 20-type reverse "
           f"network: {len(clock_set)} clock types → the 20 upstream types "
           f"({len(reached)} receive feedback, {len(rhide)} hidden), same "
           "14-type styling |")
    if "clock_to_upstream_network.html" not in rt:
        anchor = ("| `figures/upstream_clock_network.html` | 20-type page; "
                  "interactive HTML from 300, static from 298 |")
        rt = rt.replace(anchor, anchor + "\n" + row, 1) if anchor in rt \
            else rt + "\n" + row + "\n"
        rp.write_text(rt, encoding="utf-8")
    si = OUT / "tables" / "19_sources_index.csv"
    st = si.read_text(encoding="utf-8")
    if "clock_to_upstream_network.html" not in st:
        st = st.rstrip("\n") + (
            f"\nfigures/clock_to_upstream_network.html,figure,20-type reverse "
            f"network ({len(rev)} edges / {len(rnodes)} nodes; "
            f"{len(rhide)} hidden upstream),300,"
            "published lane tables; see source\n")
        si.write_text(st, encoding="utf-8")
    mp = OUT / "manifest.json"
    if mp.is_file():
        mm = json.loads(mp.read_text(encoding="utf-8"))
        f = str(rtarget.relative_to(be.PROJECT))
        if f not in mm.get("files", []):
            mm.setdefault("files", []).append(f)
            mm["files"] = sorted(mm["files"])
            mp.write_text(json.dumps(mm, indent=2, ensure_ascii=False)
                          + "\n", encoding="utf-8")

    #: left/right concept page, one upstream node for the 20 types
    sides = pd.read_csv(OUT / "tables"
                        / "18_upstream_sides_bilateral_cells.csv")
    agg = (sides.groupby("side")
           .agg(syn=("synapses_fm_mean", "sum"),
                clocks=("clock_types", "max")).reset_index())
    total = float(agg.syn.sum())
    se = pd.DataFrame([{
        "source": "upstream", "target": f"{r.side} clock",
        "weight": float(r.syn), "edge_group": f"{r.side} side",
        "color": SIDE_COLOR[r.side], "arrow_color": SIDE_COLOR[r.side],
        "line_style": "solid", "direction": "upstream-to-side",
        "edge_label": f"{r.syn:,.1f} ({r.syn / total:.1%})",
        "clock_types": int(r.clocks)} for r in agg.itertuples()])
    sn = pd.DataFrame([
        {"node": "upstream", "label": "upstream (20 types)",
         "role": "source", "color": m202.PARTNER_GREY},
        {"node": "L clock", "label": "L clock", "role": "target",
         "color": SIDE_COLOR["L"]},
        {"node": "R clock", "label": "R clock", "role": "target",
         "color": SIDE_COLOR["R"]}])
    vp = VisualizePath(
        path_file=se, output_folder=str(FIGURES), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="dagre", edgeN_limit=500,
        separate_hemispheres=False, hemisphere_desaturate_factor=0.0,
        network_node_universe=sn.node.tolist(),
        network_node_colors=dict(zip(sn.node, sn.color)),
        network_node_labels=dict(zip(sn.node, sn.label)),
        edge_weight_label="synapses onto that side (FAFB+MCNS mean)",
        edge_labels={(r.source, r.target): r.edge_label
                     for r in se.itertuples()},
        edge_group_legend=[{"label": "L side", "color": SIDE_COLOR["L"]},
                           {"label": "R side", "color": SIDE_COLOR["R"]}],
        network_role_legend=False,
        network_edge_legend=["blue = onto left clock neurons",
                             "red = onto right clock neurons"],
        metric_option_label="Synapse strength onto that side "
                            "(FAFB+MCNS mean)",
        metric_note=("Concept: the 20 types > 300 synapses feed the left and "
                     "right clock. Edge width = summed bilateral-cell mass "
                     f"onto that side; L {float(agg.syn[agg.side == 'L'].iloc[0]):,.1f} "
                     f"vs R {float(agg.syn[agg.side == 'R'].iloc[0]):,.1f}. "
                     "Per-type split is table 18."),
        min_node_size=55, max_node_size=105, min_font_size=10,
        max_font_size=14, edge_label_font_size=10,
        min_edge_width=2.0, max_edge_width=16)
    vp.base_filename = "upstream_bilateral_sides"
    vp.dagre_rank_dir = "LR"
    vp.build_network()
    spage = Path(vp.create_network())
    text = spage.read_text(encoding="utf-8", errors="ignore")
    if "nodeSep: 60" not in text:
        text = text.replace("nodeSep: 50,", "nodeSep: 60,")
        text = text.replace("rankSep: 100,", "rankSep: 170,")
        spage.write_text(text, encoding="utf-8")
    log(f"[300]   {spage.name}")

    record = be.new_record("type_mapper-clock-upstream-300-pages")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    manifest = {"script": "analysis/300_bilateral_300_pages.py",
                "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
                "pages": [target.name, rtarget.name, page.name, spage.name],
                "types": keys, "edges": int(len(e10)), "nodes": int(len(nodes)),
                "style_layouts": [
                    "user_data/network_layouts/"
                    "clock_upstream_20type_forward_layout.json",
                    "user_data/network_layouts/"
                    "clock_upstream_20type_reverse_layout.json"]}
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 300 — 20-type interactive pages ({datetime.now():%Y-%m-%d})",
        "",
        "**Result.** The 20-type 300-synapse folder gains the 20 x 29",
        "bilateral-cell heatmap, the FM-shared network (20 upstream / 27",
        "reached / 5 orphan clock nodes, 75 edges) and the left/right",
        "concept page for the 20 types.",
        "",
        "**Style.** Both networks take the user's saved 20-type layouts",
        "(`user_data/network_layouts/clock_upstream_20type_*.json`): 52 /",
        "32 positions and their saved zoom/pan, with the current Category20",
        "colours, font 16, node 60, 120 x 40 ellipses, edge width 15 (sqrt),",
        "feedback `#66BBE5`, no-feedback `#CCCCCC`, and the reverse page",
        "hiding its 14 no-feedback upstreams.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/300_bilateral_300_pages.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[300] record: {record}")
    log("[300] ALL GATES GREEN")


if __name__ == "__main__":
    main()
