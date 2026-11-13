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
    `data/clock-network-32types/FMshared_BANCsupported/` — 16 same-named
    pages, a README, a manifest and the derived FM tables.
"""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402
import coana  # noqa: E402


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

OUT = cs.DELIVERABLE / "FMshared_BANCsupported"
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


_H = None


def _h():
    """The BANC-free sibling (160), loaded lazily for its shared page helpers.

    Never imported at module top: 160 loads 149 at its top, so a top-level
    import here would recurse. The fresh 149 instance 160 loads does not call
    _h(), so the cycle terminates. Its CLASSES rewrite lands on that fresh
    instance, not on this running module's BANC classes.
    """
    global _H
    if _H is None:
        _H = _load("m160", "160_clock_32types_fmshared_noBANC.py")
    return _H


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
    scale = _h()._warm(scale)
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    return _bar_layout(m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_heatmap", log,
        fill_label="BANC support (green = FAFB+MCNS+BANC; "
                   "orange = FAFB+MCNS only)",
        fill_value=val, fill_range=(0.0, _ceil100(max(val.values())))))


def _ds_ramp_raw(ds):
    """The dataset's own theme hue (66.THEME_HEX), not the darkened variant."""
    return _h()._ramp_to(m66.THEME_HEX[ds])


def _ceil100(x):
    """Synapse colour bars close on the next round hundred."""
    return max(100.0, float(np.ceil(float(x) / 100.0) * 100.0))


def _bar_layout(path, short=None):
    """Compact multi-colourbar layout: 90-degree names above equal-height bars,
    packed tight; the bars share one range, so only the rightmost keeps its
    tick labels (user, 2026-11-13)."""
    page = Path(be.PROJECT / path)
    html = page.read_text(encoding="utf-8")
    js = (
        "<script>window.addEventListener('load', function(){"
        " setTimeout(function(){ try {"
        " var gd=document.querySelector('.js-plotly-plot');"
        " if(!gd||!window.Plotly) return;"
        " var SHORT=" + json.dumps(short or {}) + ";"
        " var cat=[], names=[];"
        " gd.data.forEach(function(t,i){"
        " if(t.colorbar&&t.colorbar.x!==undefined){"
        " cat.push(i);"
        " names.push(String((t.colorbar.title&&t.colorbar.title.text)||'')); }});"
        " if(cat.length<2) return;"
        " var n=cat.length, x0=1.015, dx=0.03, len=0.72, yc=0.44, th=8;"
        " cat.forEach(function(i,k){"
        " Plotly.restyle(gd,{'colorbar.x':x0+k*dx,'colorbar.len':len,"
        " 'colorbar.y':yc,'colorbar.thickness':th,'colorbar.xpad':0,"
        " 'colorbar.title.text':'','colorbar.showticklabels':(k===n-1)},[i]);});"
        " setTimeout(function(){"
        " var svg=gd.querySelector('svg.main-svg');"
        " var s=gd._fullLayout&&gd._fullLayout._size;"
        " if(!svg||!s) return; var NS='http://www.w3.org/2000/svg';"
        " cat.forEach(function(i,k){"
        " var sh=SHORT[names[k]]||names[k];"
        " var bx=s.l+(x0+k*dx)*s.w, byTop=s.t+(1-(yc+len/2))*s.h, cx=bx+th/2;"
        " var t=document.createElementNS(NS,'text');"
        " t.setAttribute('x',cx); t.setAttribute('y',byTop-6);"
        " t.setAttribute('transform','rotate(-90 '+cx+' '+(byTop-6)+')');"
        " t.setAttribute('text-anchor','start');"
        " t.setAttribute('font-size','11'); t.setAttribute('fill','#333');"
        " t.textContent=sh; svg.appendChild(t); });"
        " }, 300);"
        " } catch(e) {} }, 900); }); /* __fm_bar_compact */</script>")
    if "__fm_bar_compact" not in html:
        if "</body>" not in html:
            cs.fail(f"{page.name}: body close missing")
        html = html.replace("</body>", js + "\n</body>", 1)
    page.write_text(html, encoding="utf-8")
    return path


def _transmitter_page_defaults(path, cats):
    """Transmitter pages present the adjusted ratio by default (metric
    ratio_adj) with every cell-style colour bar pinned to 0-0.2 (20 %)."""
    page = Path(be.PROJECT / path)
    html = page.read_text(encoding="utf-8")
    a = "let currentMetric = 'weight';"
    if html.count(a) != 1:
        cs.fail(f"{page.name}: metric hook missing")
    html, n = re.subn(r'<option value="ratio_adj"',
                      '<option value="ratio_adj" selected', html, count=1)
    if n != 1:
        cs.fail(f"{page.name}: ratio_adj option missing")
    html = html.replace(a, "let currentMetric = 'ratio_adj';", 1)
    ranges = ", ".join(f'"{c}\\tratio_adj": [0, 0.2]' for c in sorted(cats))
    html, n2 = re.subn(r'"ranges": \{\}',
                       f'"ranges": {{"__fill__": {{{ranges}}}}}', html, count=1)
    if n2 != 1:
        cs.fail(f"{page.name}: cell-style range hook missing")
    # Short rotated transmitter names; the bars share one range, so only the
    # rightmost keeps its tick labels and the group is packed tight (user,
    # 2026-11-13). The names are real 90-degree SVG text above each bar.
    bar = (
        "<script>window.addEventListener('load', function(){"
        " setTimeout(function(){ try {"
        " var gd=document.querySelector('.js-plotly-plot');"
        " if(!gd||!window.Plotly) return;"
        " var SHORT={'acetylcholine':'ACh','glutamate':'Glut','gaba':'GABA',"
        "'serotonin':'5-HT','dopamine':'DA','unknown':'unclear',"
        "'no agreement':'unclear'};"
        " var cat=[], names=[];"
        " gd.data.forEach(function(t,i){"
        " if(t.colorbar&&t.colorbar.title&&t.colorbar.title.text"
        " && String(t.colorbar.title.text).indexOf('Adj')<0){"
        " cat.push(i); names.push(String(t.colorbar.title.text)); }});"
        " if(!cat.length) return;"
        " var n=cat.length, x0=1.015, dx=0.022, len=0.78, yc=0.47, th=8;"
        " cat.forEach(function(i,k){"
        " Plotly.restyle(gd, {'colorbar.x': x0+k*dx, 'colorbar.len': len,"
        " 'colorbar.y': yc, 'colorbar.thickness': th, 'colorbar.xpad': 0,"
        " 'colorbar.title.text': '',"
        " 'colorbar.showticklabels': (k===n-1)}, [i]); });"
        " setTimeout(function(){"
        " var svg=gd.querySelector('svg.main-svg');"
        " var s=gd._fullLayout&&gd._fullLayout._size;"
        " if(!svg||!s) return; var NS='http://www.w3.org/2000/svg';"
        " cat.forEach(function(i,k){"
        " var sh=SHORT[names[k]]||names[k];"
        " var bx=s.l+(x0+k*dx)*s.w, byTop=s.t+(1-(yc+len/2))*s.h, cx=bx+th/2;"
        " var t=document.createElementNS(NS,'text');"
        " t.setAttribute('x',cx); t.setAttribute('y',byTop-6);"
        " t.setAttribute('transform','rotate(-90 '+cx+' '+(byTop-6)+')');"
        " t.setAttribute('text-anchor','start');"
        " t.setAttribute('font-size','11'); t.setAttribute('fill','#333');"
        " t.textContent=sh; svg.appendChild(t); });"
        " }, 300);"
        " } catch(e) {} }, 900); }); /* __fm_bar_short */</script>")
    if "__fm_bar_short" not in html:
        if "</body>" not in html:
            cs.fail(f"{page.name}: body close missing")
        html = html.replace("</body>", bar + "\n</body>", 1)
    page.write_text(html, encoding="utf-8")
    return path


def _ds_ratios(ds):
    """Per-dataset (ratio, ratio_adj) by type edge; BANC from its own table."""
    if ds == "BANC":
        b = pd.read_csv(
            cs.TABLES / "01_baseline_network_banc_v888_type_edges.csv",
            dtype={"type_pre": str, "type_post": str})
        return {(r.type_pre, r.type_post): (float(r.connection_ratio),
                                            float(r.connection_ratio_adj))
                for r in b.itertuples()}
    return read_01()[("flywire_FAFB_v783" if ds == "FAFB"
                      else "male-cns:v1.0")]


def render_class_page_ds(fm, ds):
    """Accessory class page per dataset, in its own theme hue."""
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    label = f"FM shared ({ds})"
    col = {"FAFB": "fafb_weight", "MCNS": "mcns_weight",
           "BANC": "banc_weight"}[ds]
    # BANC carries only its 155 supported edges; the rest stay 'none'.
    present = {(r.source, r.target): label for r in fm.itertuples()
               if ds != "BANC" or float(getattr(r, col)) > 0}
    fill = {(a, b): present.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}
    val = {(r.source, r.target): float(getattr(r, col))
           for r in fm.itertuples() if (r.source, r.target) in present}
    hi = _ceil100(max(val.values()))
    scale = _h()._warm({label: _ds_ramp_raw(ds), "none": "#ffffff"})
    src = "BANC-supported edges" if ds == "BANC" else "FAFB+MCNS shared edges"
    # The Show-Values labels read the edge weight matrix, so it must carry this
    # dataset's own weights (not the FAFB+MCNS mean).
    edges = fm[["source", "target", "weight", "ratio", "ratio_adj"]].copy()
    pairs = list(zip(edges["source"], edges["target"]))
    rr = _ds_ratios(ds)
    edges["weight"] = [val.get(p, 0.0) for p in pairs]
    edges["ratio"] = [rr.get(p, (0.0, 0.0))[0] for p in pairs]
    edges["ratio_adj"] = [rr.get(p, (0.0, 0.0))[1] for p in pairs]
    return m66.render(
        edges, fill, {}, scale, f"clock_FMshared_heatmap_{ds}", log,
        fill_label=f"{src} - {ds} synapses",
        fill_value=val, fill_range=(0.0, hi))


def render_mixer(fm):
    present = {(r.source, r.target):
               "3 F+M+B" if r.banc_present == 1 else "2 F+M"
               for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "0 none")
            for a in TYPE32 for b in TYPE32}
    scale = _h()._warm({k: m66.MIXER_SCALE[k]
                        for k in ("2 F+M", "3 F+M+B", "0 none")})
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_colormixer", log,
        fill_label="Datasets sharing the edge (F=FAFB, M=male-CNS, B=BANC; "
                   "light-mixed)", fill_value=val, fill_range=(0.0, 800.0))


def _nt_type_lookups():
    """Per-volume type-edge NT vote strings, keyed 'source -> target'."""
    out = {}
    for ds, stem in (("FAFB", "flywire_FAFB_v783"),
                     ("MCNS", "male-cns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"07_nt_per_type_edge_{stem}.csv")
        out[ds] = {str(e).strip(): str(c)
                   for e, c in zip(t["edge"], t["nt_counts"])}
    return out


def _edge_nt_resolved(lookups, a, b):
    """FAFB+MCNS agreement keeps the agreed NT; otherwise the MCNS label
    (an unknown MCNS call is grey 'unknown')."""
    votes = {}
    for ds in ("FAFB", "MCNS"):
        nt, state = m66._majority_nt(lookups[ds].get(f"{a} -> {b}", ""))
        votes[ds] = nt if state == "ok" else None
    if votes["FAFB"] and votes["FAFB"] == votes["MCNS"]:
        return votes["FAFB"]
    return votes["MCNS"] or "unknown"


def render_transmitter(fm):
    _h().m108.m86.apply_nt_palette()
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    lookups = _nt_type_lookups()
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
        # Outline = BANC edge presence, independent of transmitter agreement
        # (user, 2026-11-12): every BANC-supported edge is outlined, the grey
        # no-agreement cells included.
        if r.banc_present == 1:
            outline[(r.source, r.target)] = {"color": "#1A1A1A", "width": 2}
    present = set(fill)
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = _h()._transmitter_scale(tally)
    # The no-agreement colorbar also ramps from 250,250,250 (user, 2026-11-12),
    # like every NT bar; the shared helper keeps it flat for the BANC-free set.
    if "no agreement" in scale:
        scale["no agreement"] = [_h().NONE_HEX, m66.TX_NO_AGREEMENT]
    val = {(r.source, r.target): r.ratio_adj for r in fm.itertuples()}
    path = m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, outline, scale, "clock_transmitter", log,
        fill_label="Transmitter agreed by FAFB and MCNS (shade = mean adj. "
                   "ratio %, 0-20; outline = BANC also carries the edge)",
        fill_value=val, fill_range=(0.0, 0.2))
    return (_transmitter_page_defaults(_h()._ratio_decimals(path), tally),
            tally, len(outline))


def render_transmitter_ds(fm, ds):
    """Accessory transmitter page per dataset: its own majority NT."""
    _h().m108.m86.apply_nt_palette()
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    if ds == "BANC":
        t = pd.read_csv(cs.TABLES / "07_nt_per_type_edge_banc_v888.csv")
        nt_lookup = {str(e).strip(): str(c)
                     for e, c in zip(t["edge"], t["nt_counts"])}
        b = pd.read_csv(
            cs.TABLES / "01_baseline_network_banc_v888_type_edges.csv",
            dtype={"type_pre": str, "type_post": str})
        ratios = {(r.type_pre, r.type_post): (float(r.connection_ratio),
                                              float(r.connection_ratio_adj))
                  for r in b.itertuples()}
    else:
        nt_lookup = _h()._nt_lookups()[ds]
        ratios = read_01()[("flywire_FAFB_v783" if ds == "FAFB"
                            else "male-cns:v1.0")]
    fill, tally, val = {}, {}, {}
    for r in fm.itertuples():
        # BANC carries only its 155 supported edges; the rest stay 'none'.
        if ds == "BANC" and r.banc_present != 1:
            continue
        edge = f"{r.source} -> {r.target}"
        nt, state = m66._majority_nt(nt_lookup.get(edge, ""))
        cat = nt if state == "ok" else "unknown"
        fill[(r.source, r.target)] = cat
        tally[cat] = tally.get(cat, 0) + 1
        rr = ratios.get((r.source, r.target))
        if rr is not None:
            val[(r.source, r.target)] = rr[1]
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = _h()._transmitter_scale(tally)
    # The Show-Values labels read the edge weight matrix, so it must carry this
    # dataset's own weights and ratios (not the FAFB+MCNS mean).
    wcol = {"FAFB": "fafb_weight", "MCNS": "mcns_weight",
            "BANC": "banc_weight"}[ds]
    edges = fm[["source", "target", "weight", "ratio", "ratio_adj"]].copy()
    pairs = list(zip(edges["source"], edges["target"]))
    edges["weight"] = [float(getattr(r, wcol)) for r in fm.itertuples()]
    edges["ratio"] = [ratios.get(p, (0.0, 0.0))[0] for p in pairs]
    edges["ratio_adj"] = [ratios.get(p, (0.0, 0.0))[1] for p in pairs]
    path = m66.render(
        edges, fill, {}, scale, f"clock_transmitter_{ds}", log,
        fill_label=f"Transmitter identity - {ds} majority NT (grey = "
                   "unknown; shade = adj. ratio %, 0-20)",
        fill_value=val, fill_range=(0.0, 0.2))
    return _transmitter_page_defaults(_h()._ratio_decimals(path), tally), tally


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
        dom[c] = _ceil100(vals.max())
    scale = {c: m66._colormap("Greens" if c == "BANC supported" else "Oranges")
             for c in CLASSES}
    scale["none"] = "#ffffff"
    scale = _h()._warm(scale)
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        present = df.set_index(["base_pre", "base_post"])["support"].to_dict()
        fill = {(a, b): present.get((a, b), "none")
                for a in TYPE32 for b in TYPE32}
        val = {(r.base_pre, r.base_post): r.weight for r in df.itertuples()}
        paths[f"{cls}_heat"] = _bar_layout(m66.render(
            df.rename(columns={"base_pre": "source", "base_post": "target"})
              [["source", "target", "weight", "ratio", "ratio_adj"]],
            fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_all", log,
            fill_label="BANC support (green = FAFB+MCNS+BANC; "
                       "orange = FAFB+MCNS only)",
            fill_value=val,
            fill_range=(0.0, max(dom.values()))))
    return paths, dom


def _hemi_ds_ratio(hemi, ds):
    """Per-dataset (ratio, ratio_adj) by hemi pair, mirror-averaged like
    fm_hemi. BANC's hemisphere table carries only the plain ratio."""
    out = {}
    if ds == "BANC":
        for cls in ("ipsi", "contra"):
            t = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_banc_v888.csv",
                            dtype={"base_pre": str, "base_post": str})
            for r in t.itertuples():
                if bool(r.conserved):
                    out[(r.base_pre, r.base_post)] = (float(r.ratio), 0.0)
        return out
    ratios = _run_ratios()[("flywire_FAFB_v783" if ds == "FAFB"
                            else "male-cns:v1.0")]
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            vals = [ratios[(f"{r.base_pre}_{a}", f"{r.base_post}_{b}")]
                    for a, b in _mirror(cls)
                    if (f"{r.base_pre}_{a}", f"{r.base_post}_{b}") in ratios]
            if vals:
                out[(r.base_pre, r.base_post)] = tuple(np.mean(vals, axis=0))
    return out


def render_hemi_heat_ds(hemi, ds):
    """Accessory hemisphere heatmaps per dataset, in its own theme hue."""
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    label = f"FM shared ({ds})"
    banc = _banc_hemi_weights() if ds == "BANC" else None
    if ds == "BANC":
        dom = _ceil100(max(
            w for cls in banc for w in banc[cls].values()))
    else:
        col = "fafb_weight" if ds == "FAFB" else "mcns_weight"
        vals = pd.concat([hemi[cls][col] for cls in hemi])
        dom = _ceil100(vals.max())
    scale = _h()._warm({label: _ds_ramp_raw(ds), "none": "#ffffff"})
    dratio = _hemi_ds_ratio(hemi, ds)
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        wmap = (banc[cls] if ds == "BANC"
                else {(r.base_pre, r.base_post): float(getattr(r, col))
                      for r in df.itertuples()})
        fill = {(a, b): label if (a, b) in wmap else "none"
                for a in TYPE32 for b in TYPE32}
        val = {k: float(v) for k, v in wmap.items()}
        pairs = list(zip(df["base_pre"], df["base_post"]))
        edges = df.rename(columns={"base_pre": "source",
                                   "base_post": "target"})[
            ["source", "target", "weight", "ratio", "ratio_adj"]].copy()
        edges["weight"] = [float(wmap.get(p, 0.0)) for p in pairs]
        edges["ratio"] = [dratio.get(p, (0.0, 0.0))[0] for p in pairs]
        edges["ratio_adj"] = [dratio.get(p, (0.0, 0.0))[1] for p in pairs]
        paths[f"{cls}_heat_{ds}"] = m66.render(
            edges, fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_{ds}", log,
            fill_label=("BANC-supported mirror pairs - BANC synapses"
                        if ds == "BANC" else
                        f"FAFB+MCNS shared edges - {ds} synapses "
                        "(mirror-paired in both volumes)"),
            fill_value=val, fill_range=(0.0, dom))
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
                   weight_label="synapses (FAFB+MCNS mean)", legend=None,
                   legend_needles=("Synapse strength",),
                   edge_groups=None,
                   required_needles=("BANC support", "FAFB+MCNS only"), out=None):
    legend = support_legend() if legend is None else legend
    if dashed:
        legend[0]["items"].append({"label": "Indirect (one interlayer)",
                                   "color": NEUTRAL, "opacity": 1.0,
                                   "line_style": "dashed"})
    vp = VisualizePath(path_file=df, output_folder=str(out or OUT),
                       showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout=layout, edgeN_limit=500,
                       separate_hemispheres=hemi,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=universe,
                       network_node_colors=colors,
                       network_node_labels=labels,
                       edge_weight_label=weight_label,
                       edge_labels=edge_labels,
                       edge_group_legend=(
                           edge_groups if edge_groups is not None
                           else [{"label": c, "color": CLASSES[c]}
                                 for c in CLASSES]),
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
    for needle in ("vpEdgeLegendHost", "Legend SVG", *required_needles,
                   *legend_needles):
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


ADJ_FLOOR = 0.01
ADJ_BANDS = ((">5 %", 1.0), ("3-5 %", 0.7), ("1-3 %", 0.4))


def _adj_alpha(v):
    """Adj-ratio opacity band: >5 % 100 %, 3-5 % 70 %, 1-3 % 40 %."""
    return 1.0 if v >= 0.05 else (0.7 if v >= 0.03 else 0.4)


def _adj_legend():
    return {"title": "Adj. ratio (1 % floor)",
            "items": [{"label": f"{lab} ({int(round(a * 100))} %)",
                       "color": NEUTRAL, "opacity": a}
                      for lab, a in ADJ_BANDS]}


def hemi_networks(hemi):
    colors = palette32()
    banc_w = _banc_hemi_weights()
    def _layout(p):
        p = Path(p)
        return json.loads(p.read_text())["nodes"] if p.is_file() else None

    lay_dir = cs.PROCESSED_RUNS / "layouts_32"
    l32 = OUT / "layouts"
    full_layout = _layout(lay_dir / "clock_hemisphere_64node_layout.json")
    # The 32-node layouts are tracked in the deliverable; the data/processed
    # copy is only a fallback for an older working tree.
    ipsi_layout = (_layout(l32 / "clock_hemisphere_32node_layout.json")
                   or _layout(lay_dir / "clock_hemisphere_32node_layout.json"))
    contra_layout = _layout(l32 / "clock_hemisphere_32node_layout_contra.json")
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

    nt_look = _nt_type_lookups()
    for cls in ("ipsi", "contra"):
        rows, edge_labels = [], {}
        sub = hemi[cls][hemi[cls]["ratio_adj"] >= ADJ_FLOOR]
        for r in sub.itertuples():
            nt = _edge_nt_resolved(nt_look, r.base_pre, r.base_post)
            sup = "BANC supported" if r.banc_supported else "FM shared"
            rows.append({"source": r.base_pre, "target": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj, "support": r.support,
                         "nt_type": nt,
                         "color": NT_HEX.get(nt, NT_HEX["unknown"]),
                         "arrow_color": NT_HEX.get(nt, NT_HEX["unknown"]),
                         "line_style": "solid" if r.banc_supported
                                       else "dashed",
                         "edge_alpha": _adj_alpha(float(r.ratio_adj)),
                         "edge_group": sup})
            lab = _ds_labels(r, banc_w[cls])
            lab["Adj. ratio"] = f"{100.0 * float(r.ratio_adj):.1f} %"
            lab["BANC support"] = sup
            edge_labels[(r.base_pre, r.base_post)] = lab
        df = _edge_frame(rows)
        present_nt = sorted({e["nt_type"] for e in rows})
        legend = [g for g in (_nt_legend(present_nt), _adj_legend(),
                              _support_legend()) if g]
        paths[cls] = render_network(
            df, TYPE32, base_colors, labels_base,
            f"clock_hemisphere_{cls}_FMshared_all",
            "Synapse strength (FAFB+MCNS mean)",
            "FM shared mirror pairs above the 1 % adjusted-ratio floor; hue = "
            "FAFB+MCNS NT consensus, else the MCNS label; opacity = adj-ratio "
            "band (1-3 % 40 %, 3-5 % 70 %, >5 % 100 %); solid = BANC "
            "supported, dashed = FAFB+MCNS only (FM shared).", hemi=False,
            preserved_layout=(ipsi_layout if cls == "ipsi" else contra_layout),
            edge_labels=edge_labels, legend=legend,
            edge_groups=[{"label": "BANC supported", "color": NEUTRAL},
                         {"label": "FM shared", "color": "#d1d5db"}],
            legend_needles=("Neurotransmitter", "Adj. ratio",
                            "BANC direct edge support"),
            required_needles=("BANC supported (solid)", "FM shared (dashed)"))
    return paths


# --------------------------------------------------------------------------- #
# Relay pair page (resolved/all-paths in 150)
# --------------------------------------------------------------------------- #
NT_HEX = {
    "acetylcholine": "#FFA500", "glutamate": "#008000", "gaba": "#0000FF",
    "serotonin": "#B414B4", "dopamine": "#B41E1E", "octopamine": "#800080",
    "histamine": "#00FFFF", "unknown": "#95A5A6", "unclear": "#95A5A6",
    "mixed": "#95A5A6",
}
NT_LABEL = {
    "acetylcholine": "ACh", "glutamate": "Glut", "gaba": "GABA",
    "serotonin": "Ser", "dopamine": "DA", "octopamine": "Octopamine",
    "histamine": "Histamine", "unknown": "unknown",
}
NT_ORDER = ["acetylcholine", "glutamate", "gaba", "serotonin",
            "dopamine", "octopamine", "histamine", "unknown"]
SUPPORT_LABEL = {"BANC supported": "BANC supported",
                 "BANC absent": "BANC absent"}
_SHARED = None


def _hop_tables():
    out = {}
    for lab, ds in (("FAFB", "flywire_FAFB_v783"),
                    ("MCNS", "male-cns:v1.0")):
        p = (cs.PROCESSED_RUNS / "clock_net_one_interlayer_v2" / "dataset_data"
             / cs.SAFE[ds] / "minsyn_3" / "connections_edge.csv")
        if not p.is_file():
            cs.fail(f"missing relay hop table {p}")
        out[lab] = pd.read_csv(p).set_index(["type_pre", "type_post"])
    return out


def _banc_names(classes, cls):
    s = m79.class_dataset_names(classes[cls]).get("BANC") or ""
    return {x.strip() for x in re.split(r"\s*/\s*|,", s) if x.strip()}


def _banc_direct(classes):
    """Direct BANC type edges at >=3, by DROCAT's direct connection fetch.

    Clock bodyIds come from the 32-label map; a relay class uses the bodyIds
    of its BANC-native names (clock bodyIds excluded). One directed query per
    direction maps bodyId edges back to (clock label, class, direction).
    """
    lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
    clock_by_id, clock_ids = {}, set()
    for lab, ids in zip(lm["custom_label"], lm["banc_v888"]):
        for b in ids:
            clock_by_id[str(b)] = str(lab)
            clock_ids.add(str(b))
    name_classes = {}
    for cls in classes:
        for name in _banc_names(classes, cls):
            name_classes.setdefault(name, set()).add(cls)
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["bodyId", "type"]).drop_duplicates("bodyId")
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.astype(str)
    relay_by_id = {}
    for b, native in zip(idx["bodyId"], idx["type"]):
        if native in name_classes and b not in clock_by_id:
            relay_by_id.setdefault(b, set()).update(name_classes[native])
    relay_ids = set(relay_by_id)
    if not relay_ids:
        cs.fail("no BANC bodyId behind the relay classes")
    params = dict(
        dataset="banc_v888",
        sourceNeurons=sorted(name_classes),
        targetNeurons=sorted(name_classes),
        search_columns="type", min_synapse_num=3, min_ratio=0.0,
        min_traversal_probability=0.0,
        output_dir=str(cs.PROCESSED_RUNS),
        saveas=str(cs.PROCESSED_RUNS / "banc_direct_fm_shared_relay"),
        custom_source_name="fm_shared", custom_target_name="fm_shared",
        output_format="csv", skip_bodyId=True, drop_untyped=True,
        network_layout="distributed", use_cache=True, cache_only=False,
        force_API_fetching=False, showfig=False)
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params,
                                     log=log)
    if dropped:
        log(f"[149] direct finding dropped kwargs: {sorted(dropped)}")
    fc = coana.FindNeuronConnection(**kept)
    if hasattr(fc, "_ensure_banc_connection_cache"):
        fc._ensure_banc_connection_cache()
    out = {}
    for direction, src, dst in (
            ("output", sorted(clock_ids), sorted(relay_ids)),
            ("input", sorted(relay_ids), sorted(clock_ids))):
        raw = fc._fetch_path_connections(src, dst, return_polars=True)
        df = raw.to_pandas() if raw is not None else None
        if df is None or df.empty:
            continue
        for r in df.itertuples():
            pre, post = str(r.bodyId_pre), str(r.bodyId_post)
            if direction == "output":
                clock, tgt_classes = clock_by_id.get(pre), relay_by_id.get(post)
            else:
                clock, tgt_classes = clock_by_id.get(post), relay_by_id.get(pre)
            if not clock or not tgt_classes:
                continue
            for cls in tgt_classes:
                rec = out.setdefault((clock, cls, direction),
                                     {"weight": 0.0, "edges": 0,
                                      "max": 0.0, "nt": set()})
                rec["weight"] += float(r.weight)
                rec["edges"] += 1
                rec["max"] = max(rec["max"], float(r.weight))
                rec["nt"].add(str(getattr(r, "nt_type_pre", "")))
    log(f"[149] BANC direct finding: {len(relay_ids)} relay bodyIds, "
        f"{len(out)} directed hop supports")
    return out


def _banc_support(data, u, v):
    """BANC direct edge for one hop (clock type <-> relay class)."""
    clock = u if u in cs.CLOCK_TYPE_SET else v
    cls = v if clock == u else u
    direction = "output" if clock == u else "input"
    rec = data["direct"].get((clock, cls, direction))
    if not rec:
        return {"supported": False, "weight": 0.0, "edges": 0, "nt": ""}
    return {"supported": True, "weight": rec["weight"],
            "edges": rec["edges"],
            "nt": ", ".join(sorted(x for x in rec["nt"] if x and x != "None"))}


def _majority_nt(counter):
    known = [(nt, n) for nt, n in counter.items()
             if nt and nt not in ("unclear", "mixed", "unknown")]
    if not known:
        return None
    return max(known, key=lambda x: x[1])[0]


def _pair_nt(data):
    """Presynaptic (source clock -> relay) NT consensus of a pair's shared paths."""
    votes = {}
    for k in data["keys"]:
        pair = (k[0], k[2])
        cnt = votes.setdefault(pair, Counter())
        for lab in ("FAFB", "MCNS"):
            _minw, _h1, _h2, relay = data["reps"][lab][k]
            e = data["hops"][lab].loc[(k[0], relay)]
            nt = m79.canonical_nt(e.get("nt_type"))
            if nt not in ("unclear", "mixed", "unknown"):
                cnt[nt] += 1
    out = {}
    for pair, cnt in votes.items():
        ranked = cnt.most_common()
        if not ranked:
            out[pair] = "unknown"
        elif len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            out[pair] = "unknown"
        else:
            out[pair] = ranked[0][0]
    return out


def shared_data():
    """Exact mapped FAFB+MCNS one-interlayer paths and their data."""
    global _SHARED
    if _SHARED is not None:
        return _SHARED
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
    paths, cells = {}, []
    for lab, ab in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        d = pd.read_csv(cs.TABLES / f"16_one_interlayer_paths_{ab}.csv",
                        dtype={"source": str, "target": str})
        d = d[[(a, b) in support for a, b in
               zip(d["source"], d["target"])]].copy()
        paths[lab] = d
        for r in d.itertuples():
            cells.append({"volume": lab, "source": r.source,
                          "target": r.target, "relay": str(r.intermediate)})
    snapshot = m79.get_mapper_snapshot()
    if not snapshot.loaded:
        cs.fail(f"type mapper unavailable: {snapshot.load_error}")
    nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes, class_of, _ = m79.resolve_relay_classes(nodes, cells, snapshot)
    reps = {lab: {} for lab in paths}
    for lab, d in paths.items():
        for r in d.itertuples():
            key = (r.source, class_of[(lab, str(r.intermediate))], r.target)
            rec = (float(r.min_weight), int(r.hop1), int(r.hop2),
                   str(r.intermediate))
            if key not in reps[lab] or rec[0] > reps[lab][key][0]:
                reps[lab][key] = rec
    keys = set(reps["FAFB"]) & set(reps["MCNS"])
    if not keys:
        cs.fail("no exact FAFB+MCNS shared one-interlayer path")
    pair_sums = {}
    for (a, _cls, b) in keys:
        rec = pair_sums.setdefault((a, b), {"FAFB": 0.0, "MCNS": 0.0,
                                            "paths": 0})
        for lab in ("FAFB", "MCNS"):
            rec[lab] += reps[lab][(a, _cls, b)][0]
        rec["paths"] += 1
    by_pair = {}
    for k in keys:
        by_pair.setdefault((k[0], k[2]), []).append(k)
    rep_keys = {max(v, key=lambda k: (reps["FAFB"][k][0]
                                      + reps["MCNS"][k][0]) / 2.0)
                for v in by_pair.values()}
    _SHARED = {"classes": classes, "class_of": class_of, "reps": reps,
               "keys": keys, "rep_keys": rep_keys, "pair_sums": pair_sums,
               "support": support, "pair_vals": pair_vals,
               "hops": _hop_tables(), "direct": _banc_direct(classes)}
    log(f"[149] shared paths: {len(keys)} exact FAFB+MCNS paths, "
        f"{len({k[1] for k in keys})} classes, {len(by_pair)} pairs; "
        f"strongest-per-pair {len(rep_keys)}")
    return _SHARED


def _hop_frame(keys, data):
    rec = {}
    for k in keys:
        for lab in ("FAFB", "MCNS"):
            _minw, h1, h2, relay = data["reps"][lab][k]
            for u, v, typ_u, typ_v, w in (
                    (k[0], k[1], k[0], relay, h1),
                    (k[1], k[2], relay, k[2], h2)):
                r = rec.setdefault((u, v), {
                    "w": {"FAFB": [], "MCNS": []},
                    "ratio": {"FAFB": [], "MCNS": []},
                    "adj": {"FAFB": [], "MCNS": []},
                    "nt": {"FAFB": Counter(), "MCNS": Counter()},
                    "paths": set(), "pairs": set()})
                r["w"][lab].append(float(w))
                e = data["hops"][lab].loc[(typ_u, typ_v)]
                r["ratio"][lab].append(float(e["connection_ratio"]))
                r["adj"][lab].append(float(e["connection_ratio_adj"]))
                nt = m79.canonical_nt(e.get("nt_type"))
                r["nt"][lab][nt] += 1
                r["paths"].add(k)
                r["pairs"].add((k[0], k[2]))
    if not rec:
        cs.fail("no hop survives the shared-path set")
    bins = {label: alpha for label, _u, alpha in cs.PATH_WEIGHT_BINS}
    rows, labels = [], {}
    for (u, v), r in rec.items():
        w_f = float(np.mean(r["w"]["FAFB"]))
        w_m = float(np.mean(r["w"]["MCNS"]))
        w = (w_f + w_m) / 2.0
        votes = {lab: _majority_nt(r["nt"][lab]) for lab in ("FAFB", "MCNS")}
        nt = (votes["FAFB"] if votes["FAFB"]
              and votes["FAFB"] == votes["MCNS"] else "unknown")
        sup = _banc_support(data, u, v)
        sup_label = "BANC supported" if sup["supported"] else "FM shared"
        rows.append({
            "source": u, "target": v, "weight": w,
            "ratio": (float(np.mean(r["ratio"]["FAFB"]))
                      + float(np.mean(r["ratio"]["MCNS"]))) / 2.0,
            "ratio_adj": (float(np.mean(r["adj"]["FAFB"]))
                          + float(np.mean(r["adj"]["MCNS"]))) / 2.0,
            "nt_type": nt,
            "color": NT_HEX.get(nt, NT_HEX["unknown"]),
            "arrow_color": NT_HEX.get(nt, NT_HEX["unknown"]),
            "edge_alpha": bins[m69._weight_bin(w)[0]],
            "edge_group": sup_label,
            "line_style": "solid" if sup["supported"] else "dashed"})
        labels[(u, v)] = {
            "FAFB": _num(w_f), "MCNS": _num(w_m),
            "BANC direct": (f"{_num(sup['weight'])} ({sup['edges']} bodyId edges)"
                            if sup["supported"] else "absent"),
            "BANC support": sup_label,
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Shared paths": len(r["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(r["pairs"]))}
    return pd.DataFrame(rows), labels, rec


def _support_legend():
    return {"title": "BANC direct edge support",
            "items": [{"label": "BANC supported (solid)", "color": NEUTRAL,
                       "opacity": 1.0, "line_style": "solid"},
                      {"label": "FM shared (dashed)", "color": NEUTRAL,
                       "opacity": 1.0, "line_style": "dashed"}]}


def _nt_legend(present):
    items = [{"label": NT_LABEL[n], "color": NT_HEX[n], "opacity": 1.0}
             for n in NT_ORDER if n in present]
    return {"title": "Neurotransmitter", "items": items} if items else None


def _strength_legend():
    return {"title": "Synapse strength",
            "items": [{"label": f"{label} ({int(round(alpha * 100))}%)",
                       "color": "#6b7280", "opacity": alpha}
                      for label, _u, alpha in cs.PATH_WEIGHT_BINS]}


def relay_pair():
    data = shared_data()
    pairs = sorted({(k[0], k[2]) for k in data["keys"]})
    nt_of = _pair_nt(data)
    bins = {label: alpha for label, _u, alpha in cs.PATH_WEIGHT_BINS}
    rows, edge_labels = [], {}
    for a, b in pairs:
        sums = data["pair_sums"][(a, b)]
        w = (sums["FAFB"] + sums["MCNS"]) / 2.0
        banc = data["pair_vals"][(a, b)]["BANC"]
        support = "BANC supported" if banc is not None else "FM shared"
        nt = nt_of.get((a, b), "unknown")
        rows.append({"source": a, "target": b, "weight": w,
                     "ratio": 0.0, "ratio_adj": 0.0,
                     "nt_type": nt, "color": NT_HEX.get(nt, NT_HEX["unknown"]),
                     "arrow_color": NT_HEX.get(nt, NT_HEX["unknown"]),
                     "edge_alpha": bins[m69._weight_bin(w)[0]],
                     "edge_group": support,
                     "line_style": "solid" if banc is not None else "dashed"})
        edge_labels[(a, b)] = {
            "FAFB": _num(sums["FAFB"]), "MCNS": _num(sums["MCNS"]),
            "BANC": _num(banc) if banc is not None else "absent",
            "BANC support": support, "Shared paths": sums["paths"]}
    df = pd.DataFrame(rows)
    colors = palette32()
    present_nt = sorted({r["nt_type"] for r in rows})
    legend = [g for g in (_nt_legend(present_nt), _strength_legend(),
                          _support_legend()) if g]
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
                       edge_group_legend=[{"label": "BANC supported",
                                           "color": "#6b7280"},
                                          {"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       metric_option_label="Shared-path Synapses (FAFB+MCNS mean)",
                       metric_note="All pair edges are indirect (one non-clock "
                                   "relay). Solid = BANC also relays the pair; "
                                   "dashed = FAFB+MCNS shared only (FM shared). "
                                   "Hue = dominant hop NT across the pair's shared "
                                   "paths. Value = mean over FAFB/MCNS of the "
                                   "summed bottleneck over the exact shared paths.")
    vp.base_filename = "clock_one_interlayer_FMshared"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail("relay pair page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "BANC support",
                   "FM shared (dashed)", "BANC supported (solid)",
                   "Neurotransmitter", "Shared-path Synapses"):
        if needle not in html:
            cs.fail(f"relay pair page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(nodes) != 32 or len(edges) != len(df):
        cs.fail(f"relay pair page: {len(nodes)} nodes / {len(edges)} edges")
    log(f"[149]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(df)


def _render_hop(keys, name, note, title):
    data = shared_data()
    df, labels, rec = _hop_frame(keys, data)
    used = {e["source"] for e in df.to_dict("records")} | \
        {e["target"] for e in df.to_dict("records")}
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    keep_classes = used - set(clock_types)
    colors = palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(keep_classes):
        info = data["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m79.class_label(info)
        node_info[cls] = m79.class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
    present_nt = sorted({e["nt_type"] for e in df.to_dict("records")})
    legend = [g for g in (_nt_legend(present_nt), _strength_legend(),
                          _support_legend()) if g]
    group_legend = [{"label": "BANC supported", "color": "#6b7280"},
                    {"label": "FM shared", "color": "#d1d5db"}]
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
                       edge_group_legend=group_legend,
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
    for needle in ("vpEdgeLegendHost", "Legend SVG",
                   "BANC direct edge support", "BANC supported (solid)",
                   "FM shared (dashed)", "Neurotransmitter",
                   "Synapse strength", "line-style"):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != set(clock_types) | keep_classes:
        cs.fail(f"{name}: node set mismatch")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    if any(e["data"].get("line_style") not in ("solid", "dashed")
           for e in edges):
        cs.fail(f"{name}: edge without an explicit line style")
    log(f"[149]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(keep_classes)


def relay_resolved():
    data = shared_data()
    return _render_hop(
        data["rep_keys"], "clock_one_interlayer_resolved_relay",
        "Strongest exact FAFB+MCNS shared path per clock pair. Solid = BANC "
        "has a direct type edge at >=3 synapses; dashed = FM shared. Hue = "
        "FAFB+MCNS NT consensus; opacity = strength band. Value = mean of the "
        "FAFB/MCNS hop synapses.", "resolved")


def relay_allpaths():
    data = shared_data()
    return _render_hop(
        data["keys"], "clock_one_interlayer_all_FMshared_paths",
        "Every exact FAFB+MCNS shared one-interlayer path. Solid = BANC has a "
        "direct type edge at >=3 synapses; dashed = FM shared. Hue = FAFB+MCNS "
        "NT consensus; opacity = strength band. Value = mean of the FAFB/MCNS "
        "hop synapses.", "all")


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
    # Reset any prior scale default (150 leaves coverage on linear/log10) so a
    # re-run is idempotent; the coverage scale defaults are re-applied after.
    m_scale = re.search(r"let currentScale = '(linear|sqrt|log10)';", html)
    if not m_scale:
        cs.fail(f"{p.name}: currentScale hook missing")
    cur = m_scale.group(1)
    if cur != "sqrt":
        html = html.replace(m_scale.group(0), "let currentScale = 'sqrt';", 1)
        html = html.replace(f'<button id="btn-{cur}" class="active"',
                            f'<button id="btn-{cur}"')
        html = html.replace('<button id="btn-sqrt" onclick="setScale(\'sqrt\')">',
                            '<button id="btn-sqrt" class="active" '
                            'onclick="setScale(\'sqrt\')">')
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


def _apply_page_pass():
    """Settings + dashed group separators on every heatmap, then the coverage
    scale defaults (connection coverage linear, mean-strength average log10).

    The coverage pages are 150's product; the scale defaults are guarded so a
    matrices-only run does not fail when coverage has not been rendered yet.
    """
    for p in sorted(OUT.rglob("*_heatmap.html")):
        apply_heatmap_settings(p)
        _h().apply_group_separators(p)
    cov = OUT / "coverage"
    for lab in ("FAFB", "MCNS", "average"):
        p = cov / f"clock_connection_coverage_{lab}_heatmap.html"
        if p.is_file():
            _h().apply_scale_default(p, "linear")
    p = cov / "clock_bodyid_pair_strength_average_heatmap.html"
    if p.is_file():
        _h().apply_scale_default(p, "log10")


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
    cols = TYPE32

    def write_page(edge_df, name, fill, val, scale, fill_label, title, hi,
                   order):
        # A standalone heatmap silently keeps only the top `edgeN_limit`
        # edges (default 1000); this matrix has ~3,200 FM cells, so an
        # unset limit zeroes every small-weight cell.
        vp = VisualizePath(path_file=edge_df, output_folder=str(OUT),
                           showfig=False, verbose=False,
                           edgeN_limit=len(edge_df))
        vp.base_filename = name
        vp.build_network()
        page = Path(vp.create_heatmap(
            cell_fill=fill, fill_scale=scale, fill_label=fill_label,
            fill_value=val, fill_range=(0.0, hi),
            custom_row_order=order, custom_col_order=cols,
            init_clustered=False, metric_name="Mean synapses",
            cell_value_decimals=0, cell_value_ignore=""))
        final = OUT / f"{name}_heatmap.html"
        html = page.read_text(encoding="utf-8")
        hook = f"Connection Matrix - {name}"
        if hook not in html:
            cs.fail(f"{name}: title hook missing")
        html = html.replace(hook, title)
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
        return str(final.relative_to(be.PROJECT))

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
        # pin every clock column even if this direction has no edge
        missing = [t for t in cols if t not in set(d["clock_type"])]
        extra = pd.DataFrame([{"row_key": order[0], "clock_type": t,
                               "fm_weight": 1e-6, "fm_ratio_adj": 0.0,
                               "banc_class": "none"} for t in missing])
        sel = ["row_key", "clock_type", "fm_weight", "fm_ratio_adj",
               "banc_class"]
        base = pd.concat([d[sel], extra], ignore_index=True) if missing else d[sel]
        word = "input" if direction == "input" else "output"
        arrow = "partner → clock type" if direction == "input" \
            else "clock type → partner"
        fill = {(r.row_key, r.clock_type): r.banc_class for r in base.itertuples()}
        val = {(r.row_key, r.clock_type): float(r.fm_weight)
               for r in base.itertuples() if r.banc_class != "none"}
        scale = {c: m66._colormap("Greens" if c == "BANC supported"
                                  else "Oranges") for c in CLASSES}
        scale["none"] = "#ffffff"
        scale = _h()._warm(scale)
        hi = _ceil100(d["fm_weight"].max())
        edge_df = base.rename(columns={
            "row_key": "source", "clock_type": "target",
            "fm_weight": "weight", "fm_ratio_adj": "ratio_adj"})[
            ["source", "target", "weight", "ratio_adj"]]
        title = (f"FAFB+MCNS shared direct {word} partners ({arrow}) — "
                 f"top {len(order)} of {total_partners} partners x "
                 f"{len(cols)} clock types; "
                 f"green = BANC supported, orange = FAFB+MCNS only")
        paths[direction] = _bar_layout(write_page(
            edge_df, f"clock_io_{direction}", fill, val, scale,
            "BANC support (green = FAFB+MCNS+BANC; orange = FAFB+MCNS only)",
            title, hi, order))
        # accessory pages: the same rows, the volume's own weights and hue
        for ds, wcol, rcol in (("FAFB", "weight_FAFB", "ratio_adj_FAFB"),
                               ("MCNS", "weight_MCNS", "ratio_adj_MCNS"),
                               ("BANC", "weight_BANC", "ratio_adj_BANC")):
            lab = f"FM shared ({ds})"
            dd = d.copy()
            dd["fill_class"] = np.where(dd[wcol] > 0, lab, "none")
            dhi = _ceil100(dd[wcol].max())
            dbase = dd.rename(columns={
                "row_key": "source", "clock_type": "target",
                wcol: "weight", rcol: "ratio_adj"})[
                ["source", "target", "weight", "ratio_adj"]]
            dfill = {(r.row_key, r.clock_type): r.fill_class
                     for r in dd.itertuples()}
            dval = {(r.row_key, r.clock_type): float(getattr(r, wcol))
                    for r in dd.itertuples() if r.fill_class != "none"}
            paths[f"{direction}_{ds}"] = write_page(
                dbase, f"clock_io_{direction}_{ds}", dfill, dval,
                _h()._warm({lab: _ds_ramp_raw(ds), "none": "#ffffff"}),
                ("BANC-supported edges" if ds == "BANC"
                 else "FAFB+MCNS shared edges") + f" - {ds} synapses",
                f"FAFB+MCNS shared direct {word} partners - {ds} synapses "
                f"({arrow}) — top {len(order)} of {total_partners} partners x "
                f"{len(cols)} clock types", dhi, order)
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
        _apply_page_pass()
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
        counts["transmitter_ds"] = {}
        for ds in ("FAFB", "MCNS", "BANC"):
            page, ds_tally = render_transmitter_ds(fm, ds)
            figures[f"transmitter_{ds}"] = page
            counts["transmitter_ds"][ds] = ds_tally
            figures[f"FMshared_matrix_{ds}"] = render_class_page_ds(fm, ds)
        counts["fm_edges"] = len(fm)
        counts["banc_supported"] = int((fm["support"] == "BANC supported").sum())
    if "hemi" in groups:
        hemi = fm_hemi()
        counts["hemisphere"] = {cls: {
            "pairs": len(df),
            "banc_supported": int(df["banc_supported"].sum())}
            for cls, df in hemi.items()}
        counts["hemisphere_networks"] = {cls: {
            "floor": "ratio_adj >= 1 %",
            "edges": int((df["ratio_adj"] >= ADJ_FLOOR).sum()),
            "banc_supported": int(((df["ratio_adj"] >= ADJ_FLOOR)
                                   & df["banc_supported"].astype(bool)).sum()),
            "bands": {"1-3 %": int(((df["ratio_adj"] >= 0.01)
                                    & (df["ratio_adj"] < 0.03)).sum()),
                      "3-5 %": int(((df["ratio_adj"] >= 0.03)
                                    & (df["ratio_adj"] < 0.05)).sum()),
                      ">5 %": int((df["ratio_adj"] >= 0.05).sum())}}
            for cls, df in hemi.items()}
        figures.update(render_hemi_heat(hemi)[0])
        for ds in ("FAFB", "MCNS", "BANC"):
            figures.update(render_hemi_heat_ds(hemi, ds)[0])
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
    _apply_page_pass()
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
        "edge_alpha": cs.PATH_STRENGTH_NOTE,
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
        "accessory_heatmaps": {
            "rule": "every per-volume heatmap has FAFB, MCNS and BANC "
                    "accessory pages on the same rows/columns, coloured with "
                    "the dataset's own theme hue (66.THEME_HEX: FAFB #FF7F0E, "
                    "MCNS #1F77B4, BANC #2CA02C); the BANC pages carry BANC's "
                    "own weights on its supported edges only; BANC support "
                    "stays on the main pages",
            "pages": ["clock_FMshared_heatmap_{FAFB,MCNS,BANC}",
                      "clock_hemisphere_{ipsi,contra}_FMshared_{FAFB,MCNS,BANC}",
                      "clock_io_{input,output}_{FAFB,MCNS,BANC}",
                      "clock_transmitter_{FAFB,MCNS,BANC}"],
        },
        "scale_defaults": {
            "connection_coverage_{FAFB,MCNS,average}": "linear",
            "bodyid_pair_strength_average": "log10",
            "all other heatmaps": "sqrt",
        },
        "transmitter_display": "adj. ratio as one-decimal percentage numbers; "
                               "every bar spans 0-20 %; each transmitter "
                               "ramps 250,250,250 -> its article NT colour "
                               "(no agreement ramps 250,250,250 -> grey); "
                               "the main page keeps the FAFB+MCNS agreement "
                               "identity and outlines every BANC-supported "
                               "edge by presence",
        "group_separators": {
            "groups": [["5th-LNv", "LNd_CRY+_ITP+"],
                       ["APDN3a", "APDN3b", "APDN3c", "APDN3d"],
                       "s-CPDN3* (prefix)"],
            "row_order": "top-down (y axis reversed)",
            "ranges": "exact cell edges; no padding band",
            "frame": "none",
            "field_hex": "#fafafa (250,250,250) on the zero/none CELLS only",
            "pages": "every *_heatmap.html in the folder (160 helpers)",
        },
        "encoding": {"heatmaps": "Greens = BANC supported, Oranges = "
                                 "FAFB+MCNS only; shade = FAFB+MCNS mean "
                                 "synapses; zero/none cells 250,250,250",
                     "values": "every edge weight and every matrix cell is "
                               "the FAFB+MCNS mean; BANC support is annotation "
                               "only and is never folded into a value",
                     "edge_hover": "hop edges carry FAFB/MCNS hop "
                                   "synapses, BANC direct weight/edges, NT "
                                   "votes, shared-path count and pairs; the "
                                   "pair page carries per-pair F/M/B sums",
                     "relay_hops": "exact FAFB+MCNS shared one-interlayer "
                                   "paths; hop edges solid/dashed by BANC "
                                   "direct type edge at >=3 (DROCAT direct "
                                   "connection fetch); hue = FAFB+MCNS NT "
                                   "consensus, alpha = strength band",
                     "networks": "all three one-interlayer pages: NT hue + "
                                 "strength alpha; solid = BANC supported, "
                                 "dashed = FM shared (pair page: pair-level "
                                 "relay support; hop pages: BANC direct edge "
                                 "support)",
                     "hemisphere_networks": "the collapsed ipsi/contra "
                                            "32-node pages keep only pairs "
                                            "with ratio_adj >= 1 %; hue = "
                                            "FAFB+MCNS NT consensus, else "
                                            "the MCNS label; opacity = "
                                            "adj-ratio band (1-3 % 40 %, "
                                            "3-5 % 70 %, >5 % 100 %); solid "
                                            "= BANC supported, dashed = "
                                            "FAFB+MCNS only (FM shared)",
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
