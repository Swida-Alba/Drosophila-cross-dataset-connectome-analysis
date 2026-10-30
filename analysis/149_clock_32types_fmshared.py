#!/usr/bin/env python
"""149 — FMshared: FAFB+MCNS shared clock-network figures, with BANC support.

Question
    The 32-type FMshared figure set, re-based on the **FAFB∧MCNS shared**
    set instead of the all-three set: which connections do FAFB and
    male-CNS both carry, and which of them does BANC also carry?

How
    The 32-type tables (the `11` class table, `12` hemisphere mirror
    tables, `20` direct I/O) carry FAFB, MCNS and BANC presence separately, so
    the FAFB∧MCNS set and its BANC support are read off directly. The heatmap
    classes follow the current class page: **Greens = BANC supported**,
    **Oranges = FAFB+MCNS only**. Every weight and matrix cell is the
    FAFB+MCNS mean — BANC support is annotation only, never folded into a
    value — and every network edge's hover carries the per-dataset values
    (FAFB / MCNS / BANC). Network edges use the same two hues; the relay pair
    page keeps its dashed stroke for the indirect route and encodes BANC
    support by colour. The two I/O shared top-10 networks are the current
    pages, copied unchanged (they already are FAFB+MCNS shared with BANC
    support).

Outputs
    `data/clock-network-32types/FMshared/` — 16 same-named pages, a README,
    a manifest and the derived FM tables.
"""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m66 = _load("m66", "66_clock_conservation_heatmap.py")
m69 = _load("m69", "69_clock_hemisphere_network.py")
m79 = _load("m79", "79_clock_relay_network.py")
m69.WEIGHT_BINS = cs.WEIGHT_BINS
m79.m69.WEIGHT_BINS = cs.WEIGHT_BINS

OUT = cs.DELIVERABLE / "FMshared"
TABLES = OUT / "tables"
TYPE32 = list(cs.CLOCK_TYPES)
LABEL_MAP = cs.LABEL_MAP
ORANGE = "#D95F02"       # BANC supported
GREEN = "#1B9E77"        # FAFB+MCNS only
NEUTRAL = "#6b7280"
ABBREV = {"flywire_FAFB_v783": "fafb_v783", "male-cns:v1.0": "mcns_v1_0",
          "banc_v888": "banc_v888"}
DS_LABEL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
            "banc_v888": "BANC"}
STEM = {"flywire_FAFB_v783": "flywire_FAFB_v783",
        "male-cns:v1.0": "male-cns_v1_0", "banc_v888": "banc_v888"}
CLASSES = {"BANC supported": GREEN, "FAFB+MCNS only": ORANGE}


def log(*a):
    print(*a, flush=True)


def _sha(path):
    return cs.sha256(path)


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
def read_01():
    out = {}
    for ds in ("flywire_FAFB_v783", "male-cns:v1.0"):
        d = pd.read_csv(cs.TABLES / f"01_baseline_network_{STEM[ds]}_type_edges.csv",
                        dtype={"type_pre": str, "type_post": str})
        out[ds] = {(r.type_pre, r.type_post): (float(r.connection_ratio),
                                               float(r.connection_ratio_adj))
                   for r in d.itertuples()}
    return out


def fm_classes():
    """The FAFB∧MCNS shared type edges, classed by BANC support."""
    d = pd.read_csv(cs.TABLES / "11_conservation_classes.csv",
                    dtype={"source": str, "target": str})
    fm = d[(d.fafb_present == 1) & (d.mcns_present == 1)].copy()
    ratios = read_01()
    rows = []
    for r in fm.itertuples():
        key = (r.source, r.target)
        rr = [ratios[ds][key] for ds in ratios if key in ratios[ds]]
        if len(rr) != 2:
            cs.fail(f"{key}: missing a FAFB/MCNS ratio row")
        rows.append({
            "source": r.source, "target": r.target,
            "support": "BANC supported" if r.banc_present == 1 else "FAFB+MCNS only",
            "banc_present": int(r.banc_present),
            "weight": (float(r.fafb_weight) + float(r.mcns_weight)) / 2.0,
            "ratio": float(np.mean([x[0] for x in rr])),
            "ratio_adj": float(np.mean([x[1] for x in rr])),
            "fafb_weight": float(r.fafb_weight),
            "mcns_weight": float(r.mcns_weight),
            "banc_weight": float(r.banc_weight),
        })
    out = pd.DataFrame(rows)
    if out.empty:
        cs.fail("FM shared set is empty")
    TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLES / "11_fm_shared_classes.csv", index=False)
    log(f"[149] FM shared: {len(out)} edges (BANC supported "
        f"{int((out['support'] == 'BANC supported').sum())})")
    return out


def render_class_page(fm):
    present = fm.set_index(["source", "target"])["support"].to_dict()
    fill = {(a, b): present.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    scale = {c: m66._colormap("Greens" if c == "BANC supported" else "Oranges")
             for c in CLASSES}
    scale["none"] = "#ffffff"
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_heatmap", log,
        fill_label="BANC support (green = FAFB+MCNS+BANC; "
                   "orange = FAFB+MCNS only)",
        fill_value=val, fill_range=(0.0, 800.0))


def render_mixer(fm):
    present = {(r.source, r.target):
               "3 F+M+B" if r.banc_present == 1 else "2 F+M"
               for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "0 none")
            for a in TYPE32 for b in TYPE32}
    scale = {k: m66.MIXER_SCALE[k] for k in ("2 F+M", "3 F+M+B", "0 none")}
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_colormixer", log,
        fill_label="Datasets sharing the edge (F=FAFB, M=male-CNS, B=BANC; "
                   "light-mixed)", fill_value=val, fill_range=(0.0, 800.0))


def render_transmitter(fm):
    lookups = {}
    for ds, stem in (("FAFB", "flywire_FAFB_v783"),
                     ("MCNS", "male-cns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"07_nt_per_type_edge_{stem}.csv")
        lookups[ds] = {str(e).strip(): str(c)
                       for e, c in zip(t["edge"], t["nt_counts"])}
    fill, outline, tally = {}, {}, {}
    for r in fm.itertuples():
        edge = f"{r.source} -> {r.target}"
        votes = []
        for ds in ("FAFB", "MCNS"):
            nt, state = m66._majority_nt(lookups[ds][edge])
            votes.append(nt if state == "ok" else None)
        cat = votes[0] if votes[0] and votes[0] == votes[1] else "no agreement"
        fill[(r.source, r.target)] = cat
        tally[cat] = tally.get(cat, 0) + 1
        # A grey no-agreement cell carries no support outline, even when BANC
        # has the edge: the outline would imply a transmitter agreement.
        if r.banc_present == 1 and cat != "no agreement":
            outline[(r.source, r.target)] = {"color": "#1A1A1A", "width": 2}
    present = set(fill)
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = {"none": "#ffffff"}
    for cat in set(tally):
        if cat == "no agreement":
            scale[cat] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        elif cat in m66.TX_RAMPS:
            scale[cat] = m66.TX_RAMPS[cat]
        else:
            scale[cat] = ["#ffffff", m66.NT_COLORS.get(cat, "#95A5A6")]
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    path = m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, outline, scale, "clock_transmitter", log,
        fill_label="Transmitter agreed by FAFB and MCNS (shade = synapses; "
                   "outline = BANC also carries, except grey no-agreement "
                   "cells)",
        fill_value=val, fill_range=(0.0, 800.0))
    return path, tally, len(outline)


# --------------------------------------------------------------------------- #
# Hemisphere
# --------------------------------------------------------------------------- #
def _mirror(cls):
    return (("L", "L"), ("R", "R")) if cls == "ipsi" else (("R", "L"), ("L", "R"))


def _run_ratios():
    out = {}
    for ds in ("flywire_FAFB_v783", "male-cns:v1.0"):
        p = (cs.PROCESSED_RUNS / f"network_{ABBREV[ds]}_v2" / "data_details"
             / "connection_type.csv")
        if not p.is_file():
            cs.fail(f"missing hemisphere run table {p}")
        t = pd.read_csv(p)
        out[ds] = {(str(a), str(b)): (float(cr), float(ca))
                   for a, b, cr, ca in zip(
                       t["type_pre"], t["type_post"],
                       pd.to_numeric(t["connection_ratio"], errors="coerce"),
                       pd.to_numeric(t["connection_ratio_adj"], errors="coerce"))}
    return out


def fm_hemi():
    ratios = _run_ratios()
    out = {}
    for cls in ("ipsi", "contra"):
        frames = {}
        for ds, ab in (("flywire_FAFB_v783", "fafb_v783"),
                       ("male-cns:v1.0", "mcns_v1_0"),
                       ("banc_v888", "banc_v888")):
            frames[ds] = pd.read_csv(
                cs.TABLES / f"12_hemisphere_{cls}_{ab}.csv",
                dtype={"base_pre": str, "base_post": str})
        f, m, b = frames["flywire_FAFB_v783"], frames["male-cns:v1.0"], frames["banc_v888"]
        bc = set(zip(b.loc[b["conserved"].astype(bool), "base_pre"],
                     b.loc[b["conserved"].astype(bool), "base_post"]))
        wcols = (("weight_L", "weight_R") if cls == "ipsi"
                 else ("weight_LR", "weight_RL"))
        dirs = _mirror(cls)
        mm = f.merge(m, on=["base_pre", "base_post"], suffixes=("_f", "_m"))
        rows = []
        for r in mm.itertuples():
            if not (bool(r.conserved_f) and bool(r.conserved_m)):
                continue
            key = (r.base_pre, r.base_post)
            w = [min(float(getattr(r, wcols[0] + "_f")),
                     float(getattr(r, wcols[1] + "_f"))),
                 min(float(getattr(r, wcols[0] + "_m")),
                     float(getattr(r, wcols[1] + "_m")))]
            rr = []
            for ds in ("flywire_FAFB_v783", "male-cns:v1.0"):
                vals = []
                for a, bb in dirs:
                    e = ratios[ds].get((f"{r.base_pre}_{a}",
                                        f"{r.base_post}_{bb}"))
                    if e is not None:
                        vals.append(e)
                rr.append(tuple(np.mean(vals, axis=0)) if vals else (0.0, 0.0))
            rows.append({
                "base_pre": key[0], "base_post": key[1],
                "support": "BANC supported" if key in bc else "FAFB+MCNS only",
                "banc_supported": int(key in bc),
                "weight": float(np.mean(w)),
                "fafb_weight": w[0], "mcns_weight": w[1],
                "ratio": float(np.mean([x[0] for x in rr])),
                "ratio_adj": float(np.mean([x[1] for x in rr])),
            })
        df = pd.DataFrame(rows)
        out[cls] = df
        df.to_csv(TABLES / f"12_fm_hemisphere_{cls}.csv", index=False)
        log(f"[149] FM {cls}: {len(df)} pairs (BANC supported "
            f"{int(df['banc_supported'].sum())})")
    return out


def render_hemi_heat(hemi):
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    # one domain per support class across both classes
    dom = {}
    for c in CLASSES:
        vals = pd.concat([hemi[cls][hemi[cls]["support"] == c]["weight"]
                          for cls in hemi])
        dom[c] = max(25.0, float(np.ceil(vals.max() / 25.0) * 25.0))
    scale = {c: m66._colormap("Greens" if c == "BANC supported" else "Oranges")
             for c in CLASSES}
    scale["none"] = "#ffffff"
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        present = df.set_index(["base_pre", "base_post"])["support"].to_dict()
        fill = {(a, b): present.get((a, b), "none")
                for a in TYPE32 for b in TYPE32}
        val = {(r.base_pre, r.base_post): r.weight for r in df.itertuples()}
        paths[f"{cls}_heat"] = m66.render(
            df.rename(columns={"base_pre": "source", "base_post": "target"})
              [["source", "target", "weight", "ratio", "ratio_adj"]],
            fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_all", log,
            fill_label="BANC support (green = FAFB+MCNS+BANC; "
                       "orange = FAFB+MCNS only)",
            fill_value=val,
            fill_range=(0.0, max(dom.values())))
    return paths, dom


# --------------------------------------------------------------------------- #
# Networks
# --------------------------------------------------------------------------- #
def support_legend(strength_color=NEUTRAL):
    return [
        {"title": "BANC support",
         "items": [{"label": c, "color": CLASSES[c], "opacity": 1.0,
                    "line_style": "solid"} for c in CLASSES]},
        {"title": "Synapse strength",
         "items": m79._strength_legend(strength_color)}]


def _edge_frame(rows):
    df = pd.DataFrame(rows)
    df["weight"] = pd.to_numeric(df["weight"], errors="raise")
    df["ratio"] = pd.to_numeric(df["ratio"], errors="raise")
    df["ratio_adj"] = pd.to_numeric(df["ratio_adj"], errors="raise")
    return df


def _num(x):
    x = float(x)
    return int(round(x)) if abs(x - round(x)) < 1e-9 else round(x, 2)


def render_network(df, universe, colors, labels, name, metric_label, note,
                   layout="distributed", hemi=False, dashed=False,
                   preserved_layout=None, edge_labels=None,
                   weight_label="synapses (FAFB+MCNS mean)"):
    legend = support_legend()
    if dashed:
        legend[0]["items"].append({"label": "Indirect (one interlayer)",
                                   "color": NEUTRAL, "opacity": 1.0,
                                   "line_style": "dashed"})
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout=layout, edgeN_limit=500,
                       separate_hemispheres=hemi,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=universe,
                       network_node_colors=colors,
                       network_node_labels=labels,
                       edge_weight_label=weight_label,
                       edge_labels=edge_labels,
                       edge_group_legend=[{"label": c, "color": CLASSES[c]}
                                          for c in CLASSES],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       metric_option_label=metric_label,
                       metric_note=note)
    vp.base_filename = name
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{name}: network missing / too small")
    html = page.read_text(encoding="utf-8")
    if preserved_layout:
        anchor = "cy.layout(initialLayout).run();"
        if html.count(anchor) != 1:
            cs.fail(f"{name}: initial-layout anchor missing")
        snippet = (
            anchor + "\n\n        const PRESERVED_NODE_POSITIONS = "
            + json.dumps(preserved_layout, separators=(",", ":")) + ";\n"
            "        function applyPreservedPositions() {\n"
            "            Object.keys(PRESERVED_NODE_POSITIONS).forEach(function(id) {\n"
            "                const node = cy.getElementById(id);\n"
            "                if (node.length > 0) { node.position(PRESERVED_NODE_POSITIONS[id]); }\n"
            "            });\n"
            "        }\n"
            "        applyPreservedPositions();\n"
            "        cy.one('layoutstop', function() { applyPreservedPositions(); cy.fit(undefined, 40); });\n"
            "        cy.fit(undefined, 40);\n"
            "        setTimeout(function() { cy.fit(undefined, 40); }, 150);\n")
        html = html.replace(anchor, snippet, 1)
        page.write_text(html, encoding="utf-8")
        if "PRESERVED_NODE_POSITIONS" not in html:
            cs.fail(f"{name}: preserved layout not written")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "BANC support",
                   "FAFB+MCNS only", "Synapse strength"):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(universe):
        cs.fail(f"{name}: {len(ids)} nodes, expected {len(universe)}")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    log(f"[149]   {page.name}: {len(ids)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT))


def palette32():
    return cs.normalized_clock_colors()


def _banc_hemi_weights():
    """BANC's own pair strength on the FM hemisphere pairs (BANC table only)."""
    out = {}
    for cls in ("ipsi", "contra"):
        b = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_banc_v888.csv",
                        dtype={"base_pre": str, "base_post": str})
        cols = (("weight_L", "weight_R") if cls == "ipsi"
                else ("weight_LR", "weight_RL"))
        out[cls] = {
            (r.base_pre, r.base_post):
                min(float(getattr(r, cols[0])), float(getattr(r, cols[1])))
            for r in b.itertuples() if bool(r.conserved)}
    return out


def _ds_labels(row, banc_w):
    out = {"FAFB": _num(row.fafb_weight), "MCNS": _num(row.mcns_weight)}
    w = banc_w.get((row.base_pre, row.base_post))
    out["BANC"] = _num(w) if w is not None else "absent"
    return out


def hemi_networks(hemi):
    colors = palette32()
    banc_w = _banc_hemi_weights()
    lay_dir = cs.PROCESSED_RUNS / "layouts_32"
    full_layout = ipsi_layout = None
    if (lay_dir / "clock_hemisphere_64node_layout.json").is_file():
        full_layout = json.loads((lay_dir / "clock_hemisphere_64node_layout.json")
                                 .read_text())["nodes"]
    if (lay_dir / "clock_hemisphere_32node_layout.json").is_file():
        ipsi_layout = json.loads((lay_dir / "clock_hemisphere_32node_layout.json")
                                 .read_text())["nodes"]
    node_colors = {f"{t}[{s}]": colors[t] for t in TYPE32 for s in ("L", "R")}
    labels_full = {f"{t}[L]": f"{t}[L]" for t in TYPE32}
    labels_full.update({f"{t}[R]": t for t in TYPE32})
    labels_base = {t: t for t in TYPE32}
    base_colors = {t: colors[t] for t in TYPE32}
    bin_alpha = {label: alpha for label, _u, alpha in m69.WEIGHT_BINS}
    paths = {}

    def alpha(w):
        return bin_alpha[m69._weight_bin(float(w))[0]]

    # combined 64-node
    rows, edge_labels = [], {}
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            lab = _ds_labels(r, banc_w[cls])
            for a, b in _mirror(cls):
                rows.append({
                    "source": f"{r.base_pre}[{a}]",
                    "target": f"{r.base_post}[{b}]",
                    "base_pre": r.base_pre, "base_post": r.base_post,
                    "weight": r.weight, "ratio": r.ratio,
                    "ratio_adj": r.ratio_adj,
                    "support": r.support, "direction": f"{a}-{b}",
                    "color": CLASSES[r.support],
                    "arrow_color": CLASSES[r.support],
                    "edge_alpha": alpha(r.weight),
                    "edge_group": r.support})
                edge_labels[(f"{r.base_pre}[{a}]",
                             f"{r.base_post}[{b}]")] = lab
    df = _edge_frame(rows)
    paths["42node"] = render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "FAFB∧MCNS FMshared pairs; green = BANC also carries the pair, "
        "orange = FAFB+MCNS only. Both mirror directions are drawn.",
        hemi=True, preserved_layout=full_layout, edge_labels=edge_labels)

    # inter: right-sourced only
    rows, edge_labels = [], {}
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            if cls == "ipsi":
                src, tgt, direction = f"{r.base_pre}[R]", f"{r.base_post}[R]", "R-R"
            else:
                src, tgt, direction = f"{r.base_pre}[R]", f"{r.base_post}[L]", "R-L"
            rows.append({"source": src, "target": tgt,
                         "base_pre": r.base_pre, "base_post": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj, "support": r.support,
                         "direction": direction, "color": CLASSES[r.support],
                         "arrow_color": CLASSES[r.support],
                         "edge_alpha": alpha(r.weight),
                         "edge_group": r.support})
            edge_labels[(src, tgt)] = _ds_labels(r, banc_w[cls])
    df = _edge_frame(rows)
    paths["inter"] = render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_inter_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "Right-sourced view; green = BANC supported, orange = FAFB+MCNS only.",
        hemi=False, preserved_layout=full_layout, edge_labels=edge_labels)

    for cls in ("ipsi", "contra"):
        rows, edge_labels = [], {}
        for r in hemi[cls].itertuples():
            rows.append({"source": r.base_pre, "target": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj, "support": r.support,
                         "direction": r.support, "color": CLASSES[r.support],
                         "arrow_color": CLASSES[r.support],
                         "edge_alpha": alpha(r.weight),
                         "edge_group": r.support})
            edge_labels[(r.base_pre, r.base_post)] = _ds_labels(r, banc_w[cls])
        df = _edge_frame(rows)
        paths[cls] = render_network(
            df, TYPE32, base_colors, labels_base,
            f"clock_hemisphere_{cls}_FMshared_all",
            "Synapse strength (FAFB+MCNS mean)",
            "Mirror halves collapsed; green = BANC supported, "
            "orange = FAFB+MCNS only.", hemi=False,
            preserved_layout=(ipsi_layout if cls == "ipsi" else None),
            edge_labels=edge_labels)
    return paths


# --------------------------------------------------------------------------- #
# Relay pair page (resolved/all-paths in 150)
# --------------------------------------------------------------------------- #
def relay_pair():
    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv",
                         dtype={"source": str, "target": str})
    fm = shared[shared["FAFB"].notna() & shared["MCNS"].notna()].copy()
    # per-volume summed bottlenecks over parallel routes
    sums = {}
    for ds, ab in (("flywire_FAFB_v783", "fafb_v783"),
                   ("male-cns:v1.0", "mcns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"16_one_interlayer_paths_{ab}.csv",
                        dtype={"source": str, "target": str})
        sums[ds] = t.groupby(["source", "target"])["min_weight"].sum()
    rows, edge_labels = [], {}
    for r in fm.itertuples():
        key = (r.source, r.target)
        vals = [float(sums[ds].loc[key]) for ds in sums if key in sums[ds].index]
        if len(vals) != 2:
            cs.fail(f"relay FM {key}: missing a FAFB/MCNS route")
        support = "BANC supported" if pd.notna(r.BANC) else "FAFB+MCNS only"
        edge_labels[key] = {
            "FAFB": _num(sums["flywire_FAFB_v783"].loc[key]),
            "MCNS": _num(sums["male-cns:v1.0"].loc[key]),
            "BANC": _num(r.BANC) if pd.notna(r.BANC) else "absent"}
        rows.append({"source": r.source, "target": r.target,
                     "weight": float(np.mean(vals)),
                     "fafb_routes": float(sums["flywire_FAFB_v783"].loc[key]),
                     "mcns_routes": float(sums["male-cns:v1.0"].loc[key]),
                     "support": support, "color": CLASSES[support],
                     "arrow_color": CLASSES[support],
                     "edge_alpha": {label: a for label, _u, a in m69.WEIGHT_BINS}[
                         m69._weight_bin(float(np.mean(vals)))[0]],
                     "edge_group": support,
                     "line_style": "dashed"})
    df = pd.DataFrame(rows)
    df["ratio"] = 0.0
    df["ratio_adj"] = 0.0
    TABLES.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLES / "16_fm_relay_pairs.csv", index=False)
    colors = palette32()
    legend = support_legend()
    legend[0]["items"].append({"label": "Indirect (one interlayer)",
                               "color": NEUTRAL, "opacity": 1.0,
                               "line_style": "dashed"})
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="distributed", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=TYPE32,
                       network_node_colors=colors,
                       network_node_labels={},
                       edge_weight_label="synapses (FAFB+MCNS mean)",
                       edge_labels=edge_labels,
                       edge_group_legend=[{"label": c, "color": CLASSES[c]}
                                          for c in CLASSES],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       metric_option_label="Relayed Synapses (FAFB+MCNS mean)",
                       metric_note="Dashed = indirect (one non-clock relay). "
                                   "Green = BANC also relays the pair, orange = "
                                   "FAFB+MCNS only. Value = mean over FAFB/MCNS "
                                   "of the summed bottleneck over all parallel "
                                   "relay routes.")
    vp.base_filename = "clock_one_interlayer_FMshared"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail("relay pair page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "BANC support",
                   "Indirect (one interlayer)"):
        if needle not in html:
            cs.fail(f"relay pair page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(nodes) != 32 or len(edges) != len(df):
        cs.fail(f"relay pair page: {len(nodes)} nodes / {len(edges)} edges")
    log(f"[149]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(fm)



# --------------------------------------------------------------------------- #
# Relay resolved / all-FMshared-paths pages
# --------------------------------------------------------------------------- #
def _hop_tables():
    out = {}
    for lab, ds in (("FAFB", "flywire_FAFB_v783"),
                    ("MCNS", "male-cns:v1.0")):
        p = (cs.PROCESSED_RUNS / "clock_net_one_interlayer_v2" / "dataset_data"
             / cs.SAFE[ds] / "minsyn_3" / "connections_edge.csv")
        if not p.is_file():
            cs.fail(f"missing relay hop table {p}")
        t = pd.read_csv(p)
        out[lab] = t.set_index(["type_pre", "type_post"])
    return out


def _relay_sources():
    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv",
                         dtype={"source": str, "target": str})
    fm = shared[shared["FAFB"].notna() & shared["MCNS"].notna()].copy()
    support = {(r.source, r.target):
               "BANC supported" if pd.notna(r.BANC) else "FAFB+MCNS only"
               for r in fm.itertuples()}
    pair_vals = {(r.source, r.target):
                 {"FAFB": float(r.FAFB), "MCNS": float(r.MCNS),
                  "BANC": (float(r.BANC) if pd.notna(r.BANC) else None)}
                 for r in fm.itertuples()}
    hops = _hop_tables()
    pairs = {}
    for lab, ab in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        pairs[lab] = pd.read_csv(
            cs.TABLES / f"16_one_interlayer_pairs_{ab}.csv",
            dtype={"source": str, "target": str}).set_index(["source", "target"])
    cells = []
    for lab, t in pairs.items():
        for key, r in t.iterrows():
            if key not in support:
                continue
            if (key[0], str(r["intermediate"])) not in hops[lab].index or \
                    (str(r["intermediate"]), key[1]) not in hops[lab].index:
                continue
            cells.append({"volume": lab, "source": key[0], "target": key[1],
                          "relay": str(r["intermediate"]),
                          "hop1": int(r["hop1"]), "hop2": int(r["hop2"])})
    all_routes = []
    for lab, ab in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"16_one_interlayer_paths_{ab}.csv",
                        dtype={"source": str, "target": str})
        for r in t.itertuples():
            key = (r.source, r.target)
            if key not in support:
                continue
            if (key[0], str(r.intermediate)) not in hops[lab].index or \
                    (str(r.intermediate), key[1]) not in hops[lab].index:
                continue
            all_routes.append({"volume": lab, "source": key[0],
                               "target": key[1], "relay": str(r.intermediate),
                               "hop1": int(r.hop1), "hop2": int(r.hop2)})
    return cells, all_routes, support, hops, pair_vals


def _resolve(cells):
    snapshot = m79.get_mapper_snapshot()
    if not snapshot.loaded:
        cs.fail(f"type mapper unavailable: {snapshot.load_error}")
    nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes, class_of, _ = m79.resolve_relay_classes(nodes, cells, snapshot)
    return classes, class_of


def _relay_network(cells, support, hops, classes, class_of, pair_vals,
                   name, note, solid=True):
    clock_types = sorted({c["source"] for c in cells}
                         | {c["target"] for c in cells})
    bins = {label: alpha for label, _u, alpha in m69.WEIGHT_BINS}
    slots = {}
    for c in cells:
        cls = class_of[(c["volume"], c["relay"])]
        pair_support = support[(c["source"], c["target"])]
        for u, v, typ_u, typ_v in ((c["source"], cls, c["source"], c["relay"]),
                                   (cls, c["target"], c["relay"], c["target"])):
            e = hops[c["volume"]].loc[(typ_u, typ_v)]
            rec = (float(e["weight"]), float(e["connection_ratio"]),
                   float(e["connection_ratio_adj"]))
            if pd.isna(rec[1]) or pd.isna(rec[2]):
                rec = (rec[0], 0.0, 0.0)
            slot = slots.setdefault((u, v), [])
            slot.append((c["volume"], rec, pair_support,
                         (c["source"], c["target"]), float(e["weight"])))
    rows, labels, used = [], {}, set()
    for (u, v), recs in slots.items():
        # FMshared only: the hop must be carried by BOTH FAFB and MCNS. A
        # one-volume hop is a route of an FM pair, not an FM-shared edge.
        if {r[0] for r in recs} != {"FAFB", "MCNS"}:
            continue
        supports = {r[2] for r in recs}
        sup = recs[0][2] if len(supports) == 1 else "mixed"
        w = float(np.mean([r[1][0] for r in recs]))
        rows.append({"source": u, "target": v, "weight": w,
                     "ratio": float(np.mean([r[1][1] for r in recs])),
                     "ratio_adj": float(np.mean([r[1][2] for r in recs])),
                     "support": sup,
                     "color": CLASSES.get(sup, NEUTRAL),
                     "arrow_color": CLASSES.get(sup, NEUTRAL),
                     "edge_alpha": bins[m69._weight_bin(w)[0]],
                     "edge_group": sup,
                     "line_style": "solid" if solid else "dashed"})
        used.update((u, v))
        per_ds = {"FAFB": [], "MCNS": []}
        for vol, _rec, _sup, _pair, hop_w in recs:
            per_ds.setdefault(vol, []).append(hop_w)
        lab = {vol: (_num(max(vals)) if vals else "absent")
               for vol, vals in per_ds.items()}
        lab["BANC support"] = sup
        pairs = sorted({r[3] for r in recs})
        lab["Pairs (F/M/B route synapses)"] = "; ".join(
            f"{a}→{b} ({_num(pair_vals[(a, b)]['FAFB'])} / "
            f"{_num(pair_vals[(a, b)]['MCNS'])} / "
            f"{_num(pair_vals[(a, b)]['BANC']) if pair_vals[(a, b)]['BANC'] is not None else 'absent'})"
            for a, b in pairs)
        labels[(u, v)] = lab
    if not rows:
        cs.fail(f"{name}: no FM-shared hop survives the both-volume filter")
    df = pd.DataFrame(rows)
    # Only nodes incident to an FM-shared hop are drawn; the filtered view
    # must not keep isolated clock types the pair page still carries.
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    keep_classes = used - set(clock_types)
    colors = palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(keep_classes):
        info = classes[cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m79.class_label(info)
        node_info[cls] = m79.class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
    groups = [{"label": c, "color": CLASSES[c]} for c in CLASSES]
    groups.append({"label": "mixed", "color": NEUTRAL})
    legend = [{"title": "BANC support",
               "items": [{"label": c, "color": CLASSES[c], "opacity": 1.0,
                          "line_style": "solid"} for c in CLASSES]
               + [{"label": "mixed", "color": NEUTRAL, "opacity": 1.0,
                   "line_style": "solid"}]},
              {"title": "Synapse strength",
               "items": m79._strength_legend(NEUTRAL)}]
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(keep_classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=groups,
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note=note,
                       edge_labels=labels)
    vp.base_filename = name
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{name}: page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "BANC support",
                   "FAFB+MCNS only", "mixed"):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != set(clock_types) | keep_classes:
        cs.fail(f"{name}: node set mismatch")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    log(f"[149]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(keep_classes)


def relay_resolved():
    cells, _all, support, hops, pair_vals = _relay_sources()
    classes, class_of = _resolve(cells)
    return _relay_network(
        cells, support, hops, classes, class_of, pair_vals,
        "clock_one_interlayer_resolved_relay",
        "Resolved-intermediate view of the FAFB+MCNS shared relay pairs; "
        "green = BANC also relays the pair, orange = FAFB+MCNS only, "
        "grey = mixed.")


def relay_allpaths():
    cells, all_routes, support, hops, pair_vals = _relay_sources()
    strong_classes, strong_of = _resolve(cells)
    # pairs whose strongest route resolves to the same class in FAFB and MCNS
    by_pair = {}
    for c in cells:
        by_pair.setdefault((c["source"], c["target"]), {})[c["volume"]] = \
            strong_of[(c["volume"], c["relay"])]
    keep = {p for p, d in by_pair.items()
            if len(d) == 2 and len(set(d.values())) == 1}
    kept_routes = [c for c in all_routes
                   if (c["source"], c["target"]) in keep]
    if not kept_routes:
        cs.fail("no relay pair has a class shared by FAFB and MCNS")
    classes, class_of = _resolve(kept_routes)
    return _relay_network(
        kept_routes, support, hops, classes, class_of, pair_vals,
        "clock_one_interlayer_all_FMshared_paths",
        "All parallel routes of the pairs whose resolved relay class is "
        "shared by FAFB and MCNS; green = BANC supported, orange = "
        "FAFB+MCNS only, grey = mixed.")




SQUARE_ONLOAD = (
    "window.addEventListener('load', function() {"
    " setTimeout(function() {"
    " if (!window.__drocatHasSavedSettings && typeof makeSquareCells === 'function')"
    " { makeSquareCells(); }"
    " }, 300); });"
)


def apply_heatmap_settings(path):
    """Open a heatmap on sqrt scale, with values shown, 0 ignored and square cells.

    `showCellValues` cannot be set before the first render (the annotation pass
    runs inside createHeatmap and leaves the canvas blank); toggle it from the
    load handler instead.
    """
    p = Path(path)
    html = p.read_text(encoding="utf-8")
    n_scale = html.count("let currentScale = 'linear';")
    if n_scale == 1:
        html = html.replace("let currentScale = 'linear';",
                            "let currentScale = 'sqrt';")
        html = html.replace('<button id="btn-linear" class="active"',
                            '<button id="btn-linear"')
        html = html.replace('<button id="btn-sqrt" onclick="setScale(\'sqrt\')">',
                            '<button id="btn-sqrt" class="active" '
                            'onclick="setScale(\'sqrt\')">')
    elif "let currentScale = 'sqrt';" not in html:
        cs.fail(f"{p.name}: currentScale hook missing")
    html = html.replace("let showCellValues = true;",
                        "let showCellValues = false;")
    html = html.replace("\U0001f522 Hide Values", "\U0001f522 Show Values")
    n_ignore = html.count('id="ignoreValuesInput" value=""')
    if n_ignore == 1:
        html = html.replace('id="ignoreValuesInput" value=""',
                            'id="ignoreValuesInput" value="0"')
    elif 'id="ignoreValuesInput" value="0"' not in html:
        cs.fail(f"{p.name}: ignore-values hook missing")
    if "makeSquareCells();" not in html:
        if "</body>" not in html:
            cs.fail(f"{p.name}: body close missing")
        html = html.replace("</body>", f"<script>{SQUARE_ONLOAD}</script>\n</body>", 1)
    if "__fm_show_values" not in html:
        show_js = (
            "window.addEventListener('load', function() {"
            " setTimeout(function() {"
            " if (!showCellValues && typeof toggleCellValues === 'function')"
            " { toggleCellValues(); }"
            " }, 500); }); /* __fm_show_values */")
        html = html.replace("</body>", f"<script>{show_js}</script>\n</body>", 1)
    p.write_text(html, encoding="utf-8")
    log(f"[149]   settings: {p.name} (sqrt, values on load, 0 ignored, square cells)")


# --------------------------------------------------------------------------- #
# Direct I/O
# --------------------------------------------------------------------------- #
def io_heatmaps():
    shared = pd.read_csv(cs.TABLES / "20_direct_io_shared_fafb_mcns.csv",
                         dtype={"clock_type": str, "partner": str})
    shared["fm_weight"] = (shared["weight_FAFB"] + shared["weight_MCNS"]) / 2.0
    shared["fm_ratio_adj"] = (shared["ratio_adj_FAFB"]
                              + shared["ratio_adj_MCNS"]) / 2.0
    shared["banc_class"] = np.where(shared["supported"].astype(bool),
                                    "BANC supported", "FAFB+MCNS only")
    shared.to_csv(TABLES / "20_fm_direct_io_shared.csv", index=False)
    paths = {}
    for direction in ("input", "output"):
        d = shared[shared["direction"] == direction].copy()
        d["row_key"] = d["partner_display"].fillna(d["partner"]).astype(str)
        dup = d.groupby("row_key")["partner"].nunique()
        for key in dup[dup > 1].index:
            mask = d["row_key"] == key
            d.loc[mask, "row_key"] = (key + " ("
                                      + d.loc[mask, "partner"].astype(str) + ")")
        totals = d.groupby("row_key")["fm_weight"].sum().sort_values(
            ascending=False)
        total_partners = len(totals)
        order = totals.index.tolist()[:100]
        d = d[d["row_key"].isin(order)].copy()
        cols = TYPE32
        # pin every clock column even if this direction has no edge
        missing = [t for t in cols if t not in set(d["clock_type"])]
        extra = pd.DataFrame([{"row_key": order[0], "clock_type": t,
                               "fm_weight": 1e-6, "fm_ratio_adj": 0.0,
                               "banc_class": "none"} for t in missing])
        sel = ["row_key", "clock_type", "fm_weight", "fm_ratio_adj",
               "banc_class"]
        base = pd.concat([d[sel], extra], ignore_index=True) if missing else d[sel]
        fill = {(r.row_key, r.clock_type): r.banc_class for r in base.itertuples()}
        val = {(r.row_key, r.clock_type): float(r.fm_weight)
               for r in base.itertuples() if r.banc_class != "none"}
        scale = {c: m66._colormap("Greens" if c == "BANC supported"
                                  else "Oranges") for c in CLASSES}
        scale["none"] = "#ffffff"
        hi = max(25.0, float(np.ceil(d["fm_weight"].max() / 25.0) * 25.0))
        name = f"clock_io_{direction}"
        edge_df = base.rename(columns={
            "row_key": "source", "clock_type": "target",
            "fm_weight": "weight", "fm_ratio_adj": "ratio_adj"})[
            ["source", "target", "weight", "ratio_adj"]]
        # A standalone heatmap silently keeps only the top `edgeN_limit`
        # edges (default 1000); this matrix has ~3,200 FM cells, so an
        # unset limit zeroes every small-weight cell.
        vp = VisualizePath(path_file=edge_df, output_folder=str(OUT),
                           showfig=False, verbose=False,
                           edgeN_limit=len(edge_df))
        vp.base_filename = name
        vp.build_network()
        page = Path(vp.create_heatmap(
            cell_fill=fill, fill_scale=scale,
            fill_label="BANC support (green = FAFB+MCNS+BANC; "
                       "orange = FAFB+MCNS only)",
            fill_value=val, fill_range=(0.0, hi),
            custom_row_order=order, custom_col_order=cols,
            init_clustered=False, metric_name="Mean synapses",
            cell_value_decimals=0, cell_value_ignore=""))
        final = OUT / f"clock_io_{direction}_heatmap.html"
        html = page.read_text(encoding="utf-8")
        word = "input" if direction == "input" else "output"
        arrow = "partner → clock type" if direction == "input" \
            else "clock type → partner"
        title = (f"FAFB+MCNS shared direct {word} partners ({arrow}) — "
                 f"top {len(order)} of {total_partners} partners x "
                 f"{len(cols)} clock types; "
                 f"green = BANC supported, orange = FAFB+MCNS only")
        old = f"Connection Matrix - {name}"
        if old not in html:
            cs.fail(f"{name}: title hook missing")
        html = html.replace(old, title)
        html = html.replace('<option value="weight">Synapse Count</option>',
                            '<option value="weight">Mean synapses</option>')
        height = max(1200, min(2400, 260 + 22 * len(order)))
        html, nw = re.subn(r"let currentWidth = 800;",
                           "let currentWidth = 1000;", html)
        html, nh = re.subn(r"let currentHeight = 800;",
                           f"let currentHeight = {height};", html)
        if nw != 1 or nh != 1:
            cs.fail(f"{name}: canvas hooks missing")
        if len(order) > 80:
            html = html.replace("const isLarge = true;", "const isLarge = false;")
            html = html.replace("let showLabels = !true;",
                                "let showLabels = true;")
        final.write_text(html, encoding="utf-8")
        if page != final:
            page.unlink()
        log(f"[149]   {final.name}: {len(order)} x {len(cols)}")
        paths[direction] = str(final.relative_to(be.PROJECT))
    # the two current shared top-10 networks are already FM shared + BANC
    for direction in ("input", "output"):
        src = cs.DELIVERABLE / "figures" / (
            f"clock_io_{direction}_shared_FAFB_MCNS_BANC_top10_network.html")
        dst = OUT / src.name
        if not src.is_file():
            cs.fail(f"missing current shared network {src}")
        shutil.copyfile(src, dst)
        log(f"[149]   copied {dst.name} (already FM shared + BANC support)")
        paths[f"{direction}_network"] = str(dst.relative_to(be.PROJECT))
    return paths


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="149 FMshared figures")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--only", default="matrices,hemi,io,relay",
                    help="comma list of matrices,hemi,io,relay")
    ap.add_argument("--settings-only", action="store_true",
                    help="re-apply the heatmap page settings without rendering")
    args = ap.parse_args()
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    if args.settings_only:
        for p in sorted(OUT.glob("*_heatmap.html")):
            apply_heatmap_settings(p)
        log("[149] settings-only done")
        return
    log(f"[149] FMshared — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp} groups={sorted(groups)}")
    cs.gate_label_map(log=log)
    figures, counts = {}, {}
    if "matrices" in groups:
        fm = fm_classes()
        figures["FMshared_matrix"] = render_class_page(fm)
        figures["colormixer"] = render_mixer(fm)
        figures["transmitter"], tally, outlined = render_transmitter(fm)
        counts["transmitter"] = {"classes": tally, "outlined": outlined}
        counts["fm_edges"] = len(fm)
        counts["banc_supported"] = int((fm["support"] == "BANC supported").sum())
    if "hemi" in groups:
        hemi = fm_hemi()
        counts["hemisphere"] = {cls: {
            "pairs": len(df),
            "banc_supported": int(df["banc_supported"].sum())}
            for cls, df in hemi.items()}
        figures.update(render_hemi_heat(hemi)[0])
        figures.update(hemi_networks(hemi))
    if "relay" in groups:
        page, n = relay_pair()
        figures["relay_pair"] = page
        counts["relay_pairs"] = n
        figures["relay_resolved"], ncls = relay_resolved()
        counts["relay_resolved_classes"] = ncls
        figures["relay_allpaths"], ncls2 = relay_allpaths()
        counts["relay_allpaths_classes"] = ncls2
    if "io" in groups:
        counts["io"] = io_heatmaps()
        figures.update({f"io_{k}": v for k, v in counts["io"].items()})
    for path in figures.values():
        if str(path).endswith("_heatmap.html") and (be.PROJECT / path).is_file():
            apply_heatmap_settings(be.PROJECT / path)
    fm_t = pd.read_csv(TABLES / "11_fm_shared_classes.csv")
    fm_gate = len(fm_t)
    banc_gate = int((fm_t["support"] == "BANC supported").sum())
    man = {
        "script": "analysis/149_clock_32types_fmshared.py",
        "operation": "149 — FAFB+MCNS shared figure set with BANC support",
        "stamp": args.stamp,
        "node_colors": cs.NODE_COLORS_NOTE,
        "node_hover": "relay nodes carry per-dataset names (FAFB / MCNS / BANC) in the node hover; class nodes add the volume count",
        "node_label_rule": "relay class nodes label MCNS(FAFB) when the two names differ, plain MCNS when equal; BANC spellings and multi-name sets stay in the hover",
        "edge_alpha": cs.STRENGTH_NOTE,
        "basis": "FAFB∧MCNS shared; BANC support = the BANC type edge "
                 "(type edge) / BANC mirror pair (hemisphere) / "
                 "BANC I/O edge (I/O)",
        "label_map": {"path": str(LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": _sha(LABEL_MAP)},
        "counts": counts,
        "figures": figures,
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load "
                          "(deferred toggle; the initial render must stay off)",
                          "cell_value_ignore": "0", "square_cells": True},
        "encoding": {"heatmaps": "Greens = BANC supported, Oranges = "
                                 "FAFB+MCNS only; shade = FAFB+MCNS mean "
                                 "synapses",
                     "values": "every edge weight and every matrix cell is "
                               "the FAFB+MCNS mean; BANC support is annotation "
                               "only and is never folded into a value",
                     "edge_hover": "relay nodes carry per-dataset names; hop "
                                   "edges carry FAFB/MCNS hop synapses plus "
                                   "pair-level F/M/B route synapses",
                     "relay_hops": "both-volume FM-shared hops only; hover "
                                   "carries FAFB/MCNS hop synapses, the BANC "
                                   "support class, and each routed pair's "
                                   "F/M/B route synapses",
                     "networks": "edge colour = BANC support; alpha = "
                                 "strength band; relay pair keeps dashed = "
                                 "indirect",
                     "io_networks": "the two current shared top-10 pages "
                                    "are copied unchanged (solid/dashed BANC "
                                    "support)"},
        "gates": ["32-label map re-pivots", f"FM set = {fm_gate} type edges "
                  f"({banc_gate} BANC supported)",
                  "each page's declared nodes/edges",
                  "BANC support categories present in every page"],
    }
    (OUT / "manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                       encoding="utf-8")
    log("[149] manifest written")
    log("[149] DONE")


if __name__ == "__main__":
    main()
