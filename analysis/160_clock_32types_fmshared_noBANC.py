#!/usr/bin/env python
"""160 — FMshared_noBANC: the FMshared set drawn with BANC ignored.

Question
    What is the **FAFB∧MCNS shared** clock network when BANC is simply not
    consulted? The same page family as `149`, on the same ≥3 floor, holding
    the **full FM-shared set** — every directed type edge both FAFB and
    male-CNS carry, every mirror pair both carry, every exact FAFB+MCNS
    shared one-interlayer path, every shared I/O edge — with **no BANC
    data anywhere**: no support classing, no outlines, no solid/dashed
    BANC grammar, no BANC columns in hovers, no BANC fetch. "No BANC"
    means BANC is ignored, not subtracted: edges BANC happens to carry
    stay in.

Encoding
    One class everywhere — **FAFB∧MCNS shared** — coloured with the
    70 % FAFB + 30 % MCNS linear-RGB "light" mix of the two theme hues
    (`#DA7D69`), darkened 20 % of its HSL lightness and raised to 65 % HSL
    saturation → **`#D34D30`** (user's pick; computed from the theme hexes,
    never retyped); empty cells paint 250,250,250. The transmitter page
    resolves disagreements to the MCNS label, labels MCNS-unknown edges
    "unknown", and keeps grey only when both volumes are unknown; every
    transmitter ramps 250,250,250 -> its article NT colour, and its shade
    and colour bars show the FAFB+MCNS mean adj. ratio as one-decimal
    percentages on 0-20 % bars. Shade and every value are the
    FAFB+MCNS mean, exactly as in `FMshared_BANCsupported/`; heatmap
    domains are re-derived from the set (the type matrix keeps the shared
    0–800 domain); the 42/32-node hemisphere pages reuse `149`'s saved
    layouts. Every network edge is drawn with one uniform style (solid);
    hover carries FAFB/MCNS values only. The I/O top-10 networks are
    re-rendered with the `108` grammar minus its BANC fields; their files
    drop the `_BANC` part of the name.

Outputs
    `data/clock-network-32types/FMshared_noBANC/` — the `149`+`150`+`151`+
    `152` structure (16 pages, coverage/, adj1pct/, adj1pct/hemisphere/,
    README, manifest, tables).
"""
import argparse
import colorsys
import importlib.util
import json
import math
import re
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


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m149 = _load("m149", "149_clock_32types_fmshared.py")
m150 = _load("m150", "150_clock_32types_fmshared_coverage.py")
m151 = _load("m151", "151_clock_32types_fmshared_adj1pct.py")
m152 = _load("m152", "152_clock_32types_fmshared_hemi_adj1pct.py")
m108 = _load("m108", "108_clock_direct_io.py")
m66 = m149.m66
m69 = m149.m69
m79 = m149.m79

def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _blend_linear_rgb(weighted):
    """Weighted linear-RGB "light" average of theme hues, as an rgb tuple.

    Returned unrounded so a following HSL pass (the darkening) sees the same
    values the palette sheet was computed from.
    """
    assert abs(sum(w for _h, w in weighted) - 1.0) < 1e-9
    out = []
    for k in range(3):
        lin = sum(w * _srgb_to_linear(int(h[1 + 2 * k:3 + 2 * k], 16) / 255)
                  for h, w in weighted)
        out.append(_linear_to_srgb(lin) * 255)
    return tuple(out)


def _set_saturation(color, saturation):
    """Set the HSL saturation of a hex colour or rgb tuple, keeping H and L."""
    if isinstance(color, str):
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    else:
        rgb = [c / 255 for c in color]
    h, l, _s = colorsys.rgb_to_hls(*rgb)
    return "#%02X%02X%02X" % tuple(
        round(x * 255) for x in colorsys.hls_to_rgb(h, l, saturation))


def _darken_lightness(color, factor):
    """Scale the HSL lightness of a hex colour or rgb tuple (factor < 1 darkens)."""
    if isinstance(color, str):
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    else:
        rgb = [c / 255 for c in color]
    h, l, s = colorsys.rgb_to_hls(*rgb)
    return "#%02X%02X%02X" % tuple(
        round(x * 255) for x in colorsys.hls_to_rgb(h, l * factor, s))


OUT = cs.DELIVERABLE / "FMshared_noBANC"
TABLES = OUT / "tables"
TYPE32 = list(cs.CLOCK_TYPES)
#: The FM class colour is a 70 % FAFB + 30 % MCNS linear-RGB "light" mix of
#: the theme hues (#DA7D69), darkened by 20 % of its HSL lightness and then
#: raised to 65 % HSL saturation (user, 2026-11-11: #D34D30) — computed
#: from the theme hexes, never retyped. Empty cells paint 250,250,250.
FM_BLEND = [(m66.THEME_HEX["FAFB"], 0.70), (m66.THEME_HEX["MCNS"], 0.30)]
FM_HEX = _set_saturation(
    _darken_lightness(_blend_linear_rgb(FM_BLEND), 0.8), 0.65)
FM_LABEL = "FAFB+MCNS shared"
#: The per-dataset accessory pages use each volume's theme hue darkened by
#: 20 % of its HSL lightness (user, 2026-11-11).
DS_THEME_DARK = {"FAFB": _darken_lightness(m66.THEME_HEX["FAFB"], 0.8),
                 "MCNS": _darken_lightness(m66.THEME_HEX["MCNS"], 0.8)}
BANC_LEGEND = {"title": "BANC support",
               "items": [{"label": "not consulted (BANC data ignored)",
                          "color": "#d1d5db", "opacity": 1.0,
                          "line_style": "solid"}]}

# m149 render paths used by 160 draw FM rows; trimming the class map makes
# their legends and group selectors name the one real class.
m149.CLASSES = {FM_LABEL: FM_HEX}


def log(*a):
    print(*a, flush=True)


def render_network(df, universe, colors, labels, name, metric_label, note,
                   layout="distributed", hemi=False, dashed=False,
                   preserved_layout=None, edge_labels=None,
                   weight_label="synapses (FAFB+MCNS mean)", legend=None,
                   legend_needles=("Synapse strength",), out=None):
    """`149.render_network` with honest needles: no BANC support grammar."""
    if legend is None:
        legend = [BANC_LEGEND,
                  {"title": "Synapse strength",
                   "items": m79._strength_legend(FM_HEX)}]
    vp = VisualizePath(path_file=df, output_folder=str(out or OUT),
                       showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout=layout,
                       edgeN_limit=max(500, len(df) + 10),
                       separate_hemispheres=hemi,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=universe,
                       network_node_colors=colors,
                       network_node_labels=labels,
                       edge_weight_label=weight_label,
                       edge_labels=edge_labels,
                       edge_group_legend=[{"label": FM_LABEL,
                                           "color": FM_HEX}],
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
                   FM_LABEL, *legend_needles):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(universe):
        cs.fail(f"{name}: {len(ids)} nodes, expected {len(universe)}")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    log(f"[160]   {page.name}: {len(ids)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT))


GROUP_SEPARATOR_JS = """<script>
/* __fm_group_separators — dashed boundaries around the 5th-LNv +
   LNd_CRY+_ITP+, APDN3 and s-CPDN3 blocks (a block touching an axis end is
   closed against that end too). Rows read top-down (the y axis is reversed,
   row 0 on top) and the axis ranges end exactly on the outer cell edges.
   The 250,250,250 paint lives on the zero/none CELLS only, never on the
   plot background: Plotly draws its background rectangle a few px outside
   the axes area, which showed as a grey rim beyond the boundary cells. The
   lines are recomputed from each plot's own axis ticktext, so they follow
   transpose, clustering and order changes; Plotly.newPlot is wrapped once
   per page. */
(function(){
  if (window.__fmGroupSeparatorsInstalled) return;
  window.__fmGroupSeparatorsInstalled = true;
  var SETS = [
    ['5th-LNv','LNd_CRY+_ITP+'],
    ['APDN3a','APDN3b','APDN3c','APDN3d']
  ].map(function(a){ return new Set(a); });
  function groupOf(t){
    var s = String(t == null ? '' : t);
    for (var i = 0; i < SETS.length; i++) if (SETS[i].has(s)) return 'g' + i;
    if (s.indexOf('s-CPDN3') === 0) return 'sCPDN3';
    return null;
  }
  function boundaries(labels){
    var out = [];
    if (!Array.isArray(labels) || !labels.length) return out;
    if (groupOf(labels[0]) !== null) out.push(-0.5);
    for (var i = 0; i < labels.length - 1; i++){
      var a = groupOf(labels[i]), b = groupOf(labels[i + 1]);
      if (a !== b && (a !== null || b !== null)) out.push(i + 0.5);
    }
    if (groupOf(labels[labels.length - 1]) !== null) {
      out.push(labels.length - 0.5);
    }
    return out;
  }
  function shapesFor(layout){
    layout = layout || {};
    var line = {color: '#555555', width: 1.4, dash: 'dash'};
    var shapes = [];
    boundaries((layout.xaxis || {}).ticktext).forEach(function(p){
      shapes.push({type: 'line', xref: 'x', yref: 'paper',
                   x0: p, x1: p, y0: 0, y1: 1, line: line, layer: 'above'});
    });
    boundaries((layout.yaxis || {}).ticktext).forEach(function(p){
      shapes.push({type: 'line', xref: 'paper', yref: 'y',
                   x0: 0, x1: 1, y0: p, y1: p, line: line, layer: 'above'});
    });
    return shapes;
  }
  function prepare(layout){
    layout = layout || {};
    var xa = layout.xaxis || {}, ya = layout.yaxis || {};
    if (Array.isArray(xa.ticktext) && xa.ticktext.length >= 2) {
      var nx = xa.ticktext.length;
      xa.range = [-0.5, nx - 0.5];
      xa.autorange = false;
    }
    if (Array.isArray(ya.ticktext) && ya.ticktext.length >= 2) {
      var ny = ya.ticktext.length;
      /* row 0 on top: a descending range reverses the y axis */
      ya.range = [ny - 0.5, -0.5];
      ya.autorange = false;
    }
  }
  var origNewPlot = Plotly.newPlot;
  Plotly.newPlot = function(gd, data, layout, config){
    prepare(layout);
    /* Merge, never replace: the page's cell-style outlines (the BANC-support
       presence border) also live in layout.shapes, built before this newPlot. */
    var shapes = (layout.shapes || []).concat(shapesFor(layout));
    var done = origNewPlot.apply(Plotly, arguments);
    Promise.resolve(done).then(function(){
      try { Plotly.relayout(gd, {shapes: shapes}); } catch (e) {}
    });
    return done;
  };
})();
</script>"""


def apply_scale_default(path, scale):
    """Open one heatmap on a non-sqrt scale (linear / log10)."""
    p = Path(path)
    if not p.is_file():
        cs.fail(f"{p}: missing page for the scale default")
    html = p.read_text(encoding="utf-8")
    m = re.search(r"let currentScale = '(linear|sqrt|log10)';", html)
    if not m:
        cs.fail(f"{p.name}: currentScale hook missing")
    html = html.replace(m.group(0), f"let currentScale = '{scale}';", 1)
    for btn in ("linear", "sqrt", "log10"):
        html = html.replace(f'<button id="btn-{btn}" class="active"',
                            f'<button id="btn-{btn}"')
    tag = f'<button id="btn-{scale}"'
    if f'id="btn-{scale}" class="active"' not in html:
        html = html.replace(tag, f'<button id="btn-{scale}" class="active"', 1)
    p.write_text(html, encoding="utf-8")
    log(f"[160]   scale {scale}: {p.name}")


def apply_group_separators(path):
    """Dashed lines around the named 32-type groups on one heatmap page.

    A previously injected block is replaced, so a changed group set
    re-applies cleanly without re-rendering the page.
    """
    p = Path(path)
    html = p.read_text(encoding="utf-8")
    html, n_old = re.subn(
        r"<script>\n/\* __fm_group_separators.*?</script>\n?", "", html,
        flags=re.S)
    if "</body>" not in html:
        cs.fail(f"{p.name}: body close missing for group separators")
    html = html.replace("</body>", GROUP_SEPARATOR_JS + "\n</body>", 1)
    p.write_text(html, encoding="utf-8")
    log(f"[160]   separators: {p.name}"
        + (f" (replaced {n_old})" if n_old else ""))


NONE_HEX = "#fafafa"


def _ramp_to(top, samples=6):
    """White -> one hex colour, sampled in linear RGB.

    The first stop is #ffffff so `_warm` repaints it with the empty-cell
    colour; the rest adds light toward the top colour the way the guide's
    linear mixes do.
    """
    lin = [_srgb_to_linear(int(top[i:i + 2], 16) / 255) for i in (1, 3, 5)]
    stops = ["#ffffff"]
    for k in range(1, samples):
        u = k / (samples - 1)
        stops.append("#%02X%02X%02X" % tuple(
            round(_linear_to_srgb(1 - u * (1 - c)) * 255) for c in lin))
    return stops


def _fm_ramp(samples=6):
    return _ramp_to(FM_HEX, samples)


def _ds_ramp(ds, samples=6):
    return _ramp_to(DS_THEME_DARK[ds], samples)


def _warm(scale):
    """Replace every white in a fill scale with the 250,250,250 empty-cell colour."""
    def warm(v):
        if isinstance(v, str):
            if v.lower() in ("#ffffff", "white", "rgb(255,255,255)"):
                return NONE_HEX
            return v
        if isinstance(v, list):
            return [warm(x) for x in v]
        if isinstance(v, dict):
            return {k: warm(x) for k, x in v.items()}
        if isinstance(v, tuple):
            return tuple(warm(x) for x in v)
        return v
    return warm(scale)


def palette32():
    return cs.normalized_clock_colors()


def _edge_frame(rows):
    df = pd.DataFrame(rows)
    df["weight"] = pd.to_numeric(df["weight"], errors="raise")
    df["ratio"] = pd.to_numeric(df["ratio"], errors="raise")
    df["ratio_adj"] = pd.to_numeric(df["ratio_adj"], errors="raise")
    return df


def _num(x):
    x = float(x)
    return int(round(x)) if abs(x - round(x)) < 1e-9 else round(x, 2)


# --------------------------------------------------------------------------- #
# Type edges
# --------------------------------------------------------------------------- #
def fm_classes():
    """The full FAFB∧MCNS shared type edges — BANC columns dropped."""
    d = pd.read_csv(cs.TABLES / "11_conservation_classes.csv",
                    dtype={"source": str, "target": str})
    fm = d[(d.fafb_present == 1) & (d.mcns_present == 1)].copy()
    ratios = m149.read_01()
    rows = []
    for r in fm.itertuples():
        key = (r.source, r.target)
        rr = [ratios[ds][key] for ds in ratios if key in ratios[ds]]
        if len(rr) != 2:
            cs.fail(f"{key}: missing a FAFB/MCNS ratio row")
        rows.append({
            "source": r.source, "target": r.target,
            "weight": (float(r.fafb_weight) + float(r.mcns_weight)) / 2.0,
            "ratio": float(np.mean([x[0] for x in rr])),
            "ratio_adj": float(np.mean([x[1] for x in rr])),
            "fafb_weight": float(r.fafb_weight),
            "mcns_weight": float(r.mcns_weight),
        })
    out = pd.DataFrame(rows)
    if out.empty:
        cs.fail("the FM shared set is empty")
    TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLES / "11_fm_shared_classes.csv", index=False)
    log(f"[160] FM shared: {len(out)} type edges (BANC ignored)")
    return out


def render_class_page(fm):
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    present = {(r.source, r.target): FM_LABEL for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    scale = _warm({FM_LABEL: _fm_ramp(), "none": "#ffffff"})
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_heatmap", log,
        fill_label="FAFB+MCNS shared (both volumes carry the edge at the "
                   "3-synapse floor; BANC not consulted)",
        fill_value=val, fill_range=(0.0, 800.0))


def render_class_page_ds(fm, ds):
    """One accessory class page per dataset, in its darkened theme hue."""
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    label = f"FM shared ({ds})"
    col = "fafb_weight" if ds == "FAFB" else "mcns_weight"
    present = {(r.source, r.target): label for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}
    val = {(r.source, r.target): float(getattr(r, col))
           for r in fm.itertuples()}
    hi = max(25.0, float(np.ceil(max(val.values()) / 25.0) * 25.0))
    scale = _warm({label: _ds_ramp(ds), "none": "#ffffff"})
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, f"clock_FMshared_heatmap_{ds}", log,
        fill_label=f"FAFB+MCNS shared edges - {ds} synapses (BANC not "
                   "consulted)",
        fill_value=val, fill_range=(0.0, hi))


def render_mixer(fm):
    present = {(r.source, r.target): "2 F+M" for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "0 none")
            for a in TYPE32 for b in TYPE32}
    scale = _warm({k: m66.MIXER_SCALE[k] for k in ("2 F+M", "0 none")})
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_colormixer", log,
        fill_label="Datasets sharing the edge (F=FAFB, M=male-CNS; BANC "
                   "not consulted)",
        fill_value=val, fill_range=(0.0, 800.0))


def _nt_lookups():
    lookups = {}
    for ds, stem in (("FAFB", "flywire_FAFB_v783"),
                     ("MCNS", "male-cns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"07_nt_per_type_edge_{stem}.csv")
        lookups[ds] = {str(e).strip(): str(c)
                       for e, c in zip(t["edge"], t["nt_counts"])}
    return lookups


def _transmitter_scale(tally):
    # Every transmitter ramps 250,250,250 -> its own article NT colour
    # (user, 2026-11-11); no custom two-point ramps in this family.
    scale = {"none": "#ffffff"}
    for cat in set(tally):
        if cat == "no agreement":
            scale[cat] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        else:
            scale[cat] = ["#ffffff", m66.NT_COLORS.get(cat, "#95A5A6")]
    return _warm(scale)


def _ratio_decimals(path):
    """Ratio pages label Show-Values as one-decimal percentage numbers."""
    page = Path(be.PROJECT / path)
    html = page.read_text(encoding="utf-8")
    if "const CELL_VALUE_DECIMALS = null;" not in html:
        cs.fail(f"{page.name}: decimals hook missing")
    html = html.replace("const CELL_VALUE_DECIMALS = null;",
                        "const CELL_VALUE_DECIMALS = 1;", 1)
    page.write_text(html, encoding="utf-8")
    return path


def render_transmitter(fm):
    # Article NT palette (the guide's dopamine #B41E1E / serotonin #B414B4
    # overrides) — the identity and accessory transmitter pages use it.
    m108.m86.apply_nt_palette()
    lookups = _nt_lookups()
    fill, tally = {}, {}
    for r in fm.itertuples():
        edge = f"{r.source} -> {r.target}"
        votes = []
        for ds in ("FAFB", "MCNS"):
            nt, state = m66._majority_nt(lookups[ds][edge])
            votes.append(nt if state == "ok" else None)
        v_f, v_m = votes
        # Identity rule (user, 2026-11-11): agreement keeps the agreed label;
        # no agreement resolves to the MCNS label; an unknown MCNS labels the
        # edge "unknown"; grey only when both volumes are unknown.
        if v_f and v_m and v_f == v_m:
            cat = v_f
        elif v_m:
            cat = v_m
        elif v_f:
            cat = "unknown"
        else:
            cat = "no agreement"
        fill[(r.source, r.target)] = cat
        tally[cat] = tally.get(cat, 0) + 1
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = _transmitter_scale(tally)
    val = {(r.source, r.target): 100.0 * r.ratio_adj for r in fm.itertuples()}
    path = m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_transmitter", log,
        fill_label="Transmitter identity: FAFB+MCNS agreement, else the MCNS "
                   "label; unknown = MCNS unknown; grey = both unknown "
                   "(shade = FAFB+MCNS mean adj. ratio %, 0-20; BANC not "
                   "consulted)",
        fill_value=val, fill_range=(0.0, 20.0))
    return _ratio_decimals(path), tally


def render_transmitter_ds(fm, ds):
    """One accessory transmitter page per dataset: its own majority NT."""
    m108.m86.apply_nt_palette()
    lookups = _nt_lookups()
    ratios = m149.read_01()[("flywire_FAFB_v783" if ds == "FAFB"
                             else "male-cns:v1.0")]
    fill, tally = {}, {}
    for r in fm.itertuples():
        edge = f"{r.source} -> {r.target}"
        nt, state = m66._majority_nt(lookups[ds][edge])
        cat = nt if state == "ok" else "unknown"
        fill[(r.source, r.target)] = cat
        tally[cat] = tally.get(cat, 0) + 1
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = _transmitter_scale(tally)
    val = {(r.source, r.target): 100.0 * ratios[(r.source, r.target)][1]
           for r in fm.itertuples()}
    path = m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, f"clock_transmitter_{ds}", log,
        fill_label=f"Transmitter identity - {ds} majority NT (grey = "
                   "unknown; shade = adj. ratio %, 0-20; BANC not consulted)",
        fill_value=val, fill_range=(0.0, 20.0))
    return _ratio_decimals(path), tally


# --------------------------------------------------------------------------- #
# Hemisphere
# --------------------------------------------------------------------------- #
def fm_hemi():
    ratios = m149._run_ratios()
    out = {}
    for cls in ("ipsi", "contra"):
        frames = {}
        for ds, ab in (("flywire_FAFB_v783", "fafb_v783"),
                       ("male-cns:v1.0", "mcns_v1_0")):
            frames[ds] = pd.read_csv(
                cs.TABLES / f"12_hemisphere_{cls}_{ab}.csv",
                dtype={"base_pre": str, "base_post": str})
        f, m = frames["flywire_FAFB_v783"], frames["male-cns:v1.0"]
        wcols = (("weight_L", "weight_R") if cls == "ipsi"
                 else ("weight_LR", "weight_RL"))
        dirs = m149._mirror(cls)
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
                "weight": float(np.mean(w)),
                "fafb_weight": w[0], "mcns_weight": w[1],
                "ratio": float(np.mean([x[0] for x in rr])),
                "ratio_adj": float(np.mean([x[1] for x in rr])),
            })
        df = pd.DataFrame(rows)
        out[cls] = df
        df.to_csv(TABLES / f"12_fm_hemisphere_{cls}.csv", index=False)
        log(f"[160] FM {cls}: {len(df)} pairs (BANC ignored)")
    return out


def render_hemi_heat(hemi):
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    vals = pd.concat([hemi[cls]["weight"] for cls in hemi])
    dom = max(25.0, float(np.ceil(vals.max() / 25.0) * 25.0))
    scale = _warm({FM_LABEL: _fm_ramp(), "none": "#ffffff"})
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        present = set(zip(df["base_pre"], df["base_post"]))
        fill = {(a, b): FM_LABEL if (a, b) in present else "none"
                for a in TYPE32 for b in TYPE32}
        val = {(r.base_pre, r.base_post): r.weight for r in df.itertuples()}
        paths[f"{cls}_heat"] = m66.render(
            df.rename(columns={"base_pre": "source", "base_post": "target"})
              [["source", "target", "weight", "ratio", "ratio_adj"]],
            fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_all", log,
            fill_label="FAFB+MCNS shared (mirror-paired in both volumes; "
                       "BANC not consulted)",
            fill_value=val, fill_range=(0.0, dom))
    return paths, dom


def render_hemi_heat_ds(hemi, ds):
    """Accessory hemisphere heatmaps per dataset (darkened theme hue)."""
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    col = "fafb_weight" if ds == "FAFB" else "mcns_weight"
    label = f"FM shared ({ds})"
    vals = pd.concat([hemi[cls][col] for cls in hemi])
    dom = max(25.0, float(np.ceil(vals.max() / 25.0) * 25.0))
    scale = _warm({label: _ds_ramp(ds), "none": "#ffffff"})
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        present = set(zip(df["base_pre"], df["base_post"]))
        fill = {(a, b): label if (a, b) in present else "none"
                for a in TYPE32 for b in TYPE32}
        val = {(r.base_pre, r.base_post): float(getattr(r, col))
               for r in df.itertuples()}
        paths[f"{cls}_heat_{ds}"] = m66.render(
            df.rename(columns={"base_pre": "source", "base_post": "target"})
              [["source", "target", "weight", "ratio", "ratio_adj"]],
            fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_{ds}", log,
            fill_label=f"FAFB+MCNS shared edges - {ds} synapses "
                       "(mirror-paired in both volumes; BANC not consulted)",
            fill_value=val, fill_range=(0.0, dom))
    return paths, dom


def hemi_networks(hemi):
    colors = palette32()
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

    def ds_labels(row):
        return {"FAFB": _num(row.fafb_weight), "MCNS": _num(row.mcns_weight)}

    # combined 64-node
    rows, edge_labels = [], {}
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            lab = ds_labels(r)
            for a, b in m149._mirror(cls):
                rows.append({
                    "source": f"{r.base_pre}[{a}]",
                    "target": f"{r.base_post}[{b}]",
                    "base_pre": r.base_pre, "base_post": r.base_post,
                    "weight": r.weight, "ratio": r.ratio,
                    "ratio_adj": r.ratio_adj,
                    "direction": f"{a}-{b}",
                    "color": FM_HEX, "arrow_color": FM_HEX,
                    "edge_alpha": alpha(r.weight),
                    "edge_group": FM_LABEL})
                edge_labels[(f"{r.base_pre}[{a}]",
                             f"{r.base_post}[{b}]")] = lab
    df = _edge_frame(rows)
    paths["42node"] = render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "FAFB∧MCNS FMshared pairs — BANC is not consulted. Both mirror "
        "directions are drawn.",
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
                         "ratio_adj": r.ratio_adj,
                         "direction": direction,
                         "color": FM_HEX, "arrow_color": FM_HEX,
                         "edge_alpha": alpha(r.weight),
                         "edge_group": FM_LABEL})
            edge_labels[(src, tgt)] = ds_labels(r)
    df = _edge_frame(rows)
    paths["inter"] = render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_inter_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "Right-sourced view; FAFB+MCNS shared pairs, BANC not consulted.",
        hemi=False, preserved_layout=full_layout, edge_labels=edge_labels)

    for cls in ("ipsi", "contra"):
        rows, edge_labels = [], {}
        for r in hemi[cls].itertuples():
            rows.append({"source": r.base_pre, "target": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj,
                         "direction": FM_LABEL,
                         "color": FM_HEX, "arrow_color": FM_HEX,
                         "edge_alpha": alpha(r.weight),
                         "edge_group": FM_LABEL})
            edge_labels[(r.base_pre, r.base_post)] = ds_labels(r)
        df = _edge_frame(rows)
        paths[cls] = render_network(
            df, TYPE32, base_colors, labels_base,
            f"clock_hemisphere_{cls}_FMshared_all",
            "Synapse strength (FAFB+MCNS mean)",
            "Mirror halves collapsed; FAFB+MCNS shared pairs, BANC not "
            "consulted.", hemi=False,
            preserved_layout=(ipsi_layout if cls == "ipsi" else None),
            edge_labels=edge_labels)
    return paths


# --------------------------------------------------------------------------- #
# Relay (one-interlayer): the full FAFB+MCNS shared-path set
# --------------------------------------------------------------------------- #
_SHARED = None


def shared_data():
    """The full exact FAFB+MCNS shared one-interlayer path set."""
    global _SHARED
    if _SHARED is not None:
        return _SHARED
    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv",
                         dtype={"source": str, "target": str})
    fm = shared[shared["FAFB"].notna() & shared["MCNS"].notna()].copy()
    support = {(r.source, r.target): FM_LABEL for r in fm.itertuples()}
    pair_vals = {(r.source, r.target):
                 {"FAFB": float(r.FAFB), "MCNS": float(r.MCNS)}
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
               "hops": m149._hop_tables()}
    log(f"[160] shared paths: {len(keys)} exact FAFB+MCNS paths over "
        f"{len(by_pair)} pairs ({len({k[1] for k in keys})} classes); "
        f"{len(rep_keys)} strongest-per-pair")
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
        votes = {lab: m149._majority_nt(r["nt"][lab]) for lab in ("FAFB", "MCNS")}
        nt = (votes["FAFB"] if votes["FAFB"]
              and votes["FAFB"] == votes["MCNS"] else "unknown")
        rows.append({
            "source": u, "target": v, "weight": w,
            "ratio": (float(np.mean(r["ratio"]["FAFB"]))
                      + float(np.mean(r["ratio"]["MCNS"]))) / 2.0,
            "ratio_adj": (float(np.mean(r["adj"]["FAFB"]))
                          + float(np.mean(r["adj"]["MCNS"]))) / 2.0,
            "nt_type": nt,
            "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "edge_alpha": bins[m69._weight_bin(w)[0]],
            "edge_group": FM_LABEL,
            "line_style": "solid"})
        labels[(u, v)] = {
            "FAFB": _num(w_f), "MCNS": _num(w_m),
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Shared paths": len(r["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(r["pairs"]))}
    return pd.DataFrame(rows), labels, rec


def relay_pair():
    data = shared_data()
    pairs = sorted(data["pair_sums"])
    nt_of = m149._pair_nt(data)
    bins = {label: alpha for label, _u, alpha in cs.PATH_WEIGHT_BINS}
    rows, edge_labels = [], {}
    for a, b in pairs:
        sums = data["pair_sums"][(a, b)]
        w = (sums["FAFB"] + sums["MCNS"]) / 2.0
        nt = nt_of.get((a, b), "unknown")
        rows.append({"source": a, "target": b, "weight": w,
                     "ratio": 0.0, "ratio_adj": 0.0,
                     "nt_type": nt,
                     "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
                     "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
                     "edge_alpha": bins[m69._weight_bin(w)[0]],
                     "edge_group": FM_LABEL,
                     "line_style": "solid"})
        edge_labels[(a, b)] = {
            "FAFB": _num(sums["FAFB"]), "MCNS": _num(sums["MCNS"]),
            "Shared paths": sums["paths"]}
    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "16_fm_relay_pairs.csv", index=False)
    colors = palette32()
    present_nt = sorted({r["nt_type"] for r in rows})
    legend = [BANC_LEGEND]
    legend += [g for g in (m149._nt_legend(present_nt),
                           m149._strength_legend()) if g]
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
                       edge_group_legend=[{"label": FM_LABEL,
                                           "color": FM_HEX}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       metric_option_label="Shared-path Synapses (FAFB+MCNS mean)",
                       metric_note="All pair edges are indirect (one non-clock "
                                   "relay); every pair is the exact FAFB+MCNS "
                                   "shared set — BANC is not consulted. Hue = "
                                   "dominant hop NT across the pair's shared "
                                   "paths. Value = mean over FAFB/MCNS of the "
                                   "summed bottleneck over the exact shared "
                                   "paths.")
    vp.base_filename = "clock_one_interlayer_FMshared"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail("relay pair page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Shared-path Synapses"):
        if needle not in html:
            cs.fail(f"relay pair page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(nodes) != 32 or len(edges) != len(df):
        cs.fail(f"relay pair page: {len(nodes)} nodes / {len(edges)} edges")
    log(f"[160]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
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
    legend = [BANC_LEGEND]
    legend += [g for g in (m149._nt_legend(present_nt),
                           m149._strength_legend()) if g]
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
                       edge_group_legend=[{"label": FM_LABEL,
                                           "color": FM_HEX}],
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
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Synapse strength", "line-style"):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != set(clock_types) | keep_classes:
        cs.fail(f"{name}: node set mismatch")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    log(f"[160]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(keep_classes)


def relay_resolved():
    data = shared_data()
    return _render_hop(
        data["rep_keys"], "clock_one_interlayer_resolved_relay",
        "Strongest exact FAFB+MCNS shared path per clock pair — BANC is "
        "not consulted. Hue = FAFB+MCNS NT consensus; opacity = strength "
        "band. Value = mean of the FAFB/MCNS hop synapses.", "resolved")


def relay_allpaths():
    data = shared_data()
    return _render_hop(
        data["keys"], "clock_one_interlayer_all_FMshared_paths",
        "Every exact FAFB+MCNS shared one-interlayer path — BANC is not "
        "consulted. Hue = FAFB+MCNS NT consensus; opacity = strength band. "
        "Value = mean of the FAFB/MCNS hop synapses.", "all")


# --------------------------------------------------------------------------- #
# Direct I/O
# --------------------------------------------------------------------------- #
def _display_from_table(shared):
    labels, info = {}, {}
    for r in shared.itertuples():
        p = str(r.partner)
        if p not in labels:
            labels[p] = (str(r.partner_display) if pd.notna(r.partner_display)
                         else p)
            info[p] = (json.loads(str(r.partner_names))
                       if pd.notna(r.partner_names) else {})
    if len(set(labels.values())) != len(labels):
        cs.fail("partner display labels are not unique")
    return labels, info


def _network_shared_nb(edges, labels, info, direction):
    """The 108 shared top-10 network with every BANC field stripped."""
    direction_words = ("partner → clock type" if direction == "input"
                       else "clock type → partner")
    m86 = m108.m86
    e = edges.copy()
    e["source"] = np.where(direction == "input", e.partner, e.clock_type)
    e["target"] = np.where(direction == "input", e.clock_type, e.partner)
    e["source_group"] = np.where(direction == "input", "partner", "clock")
    e["target_group"] = np.where(direction == "input", "clock", "partner")
    e["weight"] = e.weight_mean
    e["ratio_adj"] = e.ratio_adj_mean
    e["line_style"] = "solid"
    e["edge_group"] = FM_LABEL
    e["nt_consensus"] = e.nt_type.where(e.nt_type != "unknown", "")
    e["color"] = [m86.nt_hex(nt if nt != "unknown" else "unknown")
                  for nt in e.nt_type]
    e = m86.add_adj_alpha(e)
    partners = sorted(set(e.partner))
    colors = m108.m86.clock_color_map()
    node_colors = {t: colors[t] for t in TYPE32}
    node_colors.update({p: m108.PARTNER_GREY for p in partners})
    node_labels = {t: t for t in TYPE32}
    node_labels.update({p: labels[p] for p in partners})
    edge_labels = {}
    for r in e.itertuples():
        edge_labels[(r.source, r.target)] = {
            "Direction": direction_words,
            "Mean F/M synapses": f"{r.weight_mean:.1f}",
            "FAFB / MCNS synapses":
                f"{r.weight_FAFB:g} / {r.weight_MCNS:g}",
            "Adj. ratio F/M":
                f"{100*r.ratio_adj_FAFB:.2f}% / "
                f"{100*r.ratio_adj_MCNS:.2f}%",
            "NT consensus": f"{r.nt_type} ({r.nt_agreement})",
            "NT votes": r.nt_votes,
        }
    note = (
        f"FAFB+MCNS shared direct {direction}, top-10 partners per clock "
        f"type by mean F/M synapses (no 1 % gate). Shared = the same "
        f"directed type edge at >=3 in FAFB and MCNS; BANC is not "
        f"consulted. Node labels: clock types verbatim; partners use the "
        f"auto mapper's male-CNS main name with differing FAFB spellings "
        f"in parentheses. " + m86.ADJ_ALPHA_NOTE)
    vp = VisualizePath(
        path_file=e, output_folder=str(OUT), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="fcose", edgeN_limit=1000,
        network_node_universe=list(TYPE32) + partners,
        network_node_colors=node_colors,
        network_node_labels=node_labels,
        node_dataset_info={p: info[p] for p in partners},
        node_groups=[
            {"name": "clock", "label": "Clock types", "color": "#333333"},
            {"name": "partner", "label": "External partners",
             "color": m108.PARTNER_GREY}],
        network_role_legend=False, edge_labels=edge_labels,
        network_edge_legend=(
            m86.network_edge_legend(e, "No NT consensus") + [BANC_LEGEND]),
        metric_option_label="Mean F/M synapses", metric_note=note,
        adj_ratio_threshold=3, min_node_size=22, max_node_size=64,
        min_font_size=7, max_font_size=13,
        edge_label_font_size=8, min_edge_width=0.7, max_edge_width=11,
    )
    base = f"clock_io_{direction}_shared_FAFB_MCNS_top10"
    vp.base_filename = base
    vp.visualize(plot_network=True, plot_heatmap=False, plot_Sankey=False)
    cand = [c for c in OUT.glob(f"{base}*.html") if "heatmap" not in c.name]
    if not cand:
        cs.fail(f"{direction} shared network page missing")
    page = cand[0]
    html = page.read_text(encoding="utf-8")
    for needle in ("dataset_info", labels[partners[0]],
                   "BANC support", "Neurotransmitter"):
        if needle not in html:
            cs.fail(f"{direction} shared network lacks {needle!r}")
    log(f"[160]   {page.name}: {len(e)} edges / "
        f"{len(partners) + len(TYPE32)} nodes")
    return str(page.relative_to(be.PROJECT))


def io_heatmaps():
    shared = pd.read_csv(cs.TABLES / "20_direct_io_shared_fafb_mcns.csv",
                         dtype={"clock_type": str, "partner": str})
    shared["fm_weight"] = (shared["weight_FAFB"] + shared["weight_MCNS"]) / 2.0
    shared["fm_ratio_adj"] = (shared["ratio_adj_FAFB"]
                              + shared["ratio_adj_MCNS"]) / 2.0
    keep_cols = ["direction", "clock_type", "clock_display", "partner",
                 "partner_display", "partner_names", "weight_FAFB",
                 "weight_MCNS", "weight_mean", "ratio_adj_FAFB",
                 "ratio_adj_MCNS", "ratio_adj_mean", "n_bodyid_pairs_FAFB",
                 "n_bodyid_pairs_MCNS", "nt_type", "nt_votes", "nt_agreement",
                 "fm_weight", "fm_ratio_adj"]
    shared[keep_cols].to_csv(TABLES / "20_fm_direct_io_shared.csv",
                             index=False)
    labels, info = _display_from_table(shared)
    cols = TYPE32
    paths = {}

    def write_page(edge_df, name, fill, val, scale, fill_label, title, hi):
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
        log(f"[160]   {final.name}: {len(order)} x {len(cols)}")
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
        d["fill_class"] = FM_LABEL
        word = "input" if direction == "input" else "output"
        arrow = "partner → clock type" if direction == "input" \
            else "clock type → partner"
        hi = max(25.0, float(np.ceil(d["fm_weight"].max() / 25.0) * 25.0))
        base = d.rename(columns={
            "row_key": "source", "clock_type": "target",
            "fm_weight": "weight", "fm_ratio_adj": "ratio_adj"})[
            ["source", "target", "weight", "ratio_adj"]]
        fill = {(r.row_key, r.clock_type): r.fill_class for r in d.itertuples()}
        val = {(r.row_key, r.clock_type): float(r.fm_weight)
               for r in d.itertuples()}
        paths[direction] = write_page(
            base, f"clock_io_{direction}", fill, val,
            _warm({FM_LABEL: _fm_ramp(), "none": "#ffffff"}),
            "FAFB+MCNS shared (both volumes carry the edge at the 3-synapse "
            "floor; BANC not consulted)",
            f"FAFB+MCNS shared direct {word} partners, BANC not consulted "
            f"({arrow}) — top {len(order)} of {total_partners} partners x "
            f"{len(cols)} clock types", hi)
        # accessory pages: the same rows, the volume's own weights and hue
        for ds, wcol in (("FAFB", "weight_FAFB"), ("MCNS", "weight_MCNS")):
            lab = f"FM shared ({ds})"
            dd = d.copy()
            dd["fill_class"] = np.where(dd[wcol] > 0, lab, "none")
            dhi = max(25.0, float(np.ceil(dd[wcol].max() / 25.0) * 25.0))
            dbase = dd.rename(columns={
                "row_key": "source", "clock_type": "target",
                wcol: "weight", "fm_ratio_adj": "ratio_adj"})[
                ["source", "target", "weight", "ratio_adj"]]
            dfill = {(r.row_key, r.clock_type): r.fill_class
                     for r in dd.itertuples()}
            dval = {(r.row_key, r.clock_type): float(getattr(r, wcol))
                    for r in dd.itertuples() if r.fill_class != "none"}
            paths[f"{direction}_{ds}"] = write_page(
                dbase, f"clock_io_{direction}_{ds}", dfill, dval,
                _warm({lab: _ds_ramp(ds), "none": "#ffffff"}),
                f"FAFB+MCNS shared edges - {ds} synapses (BANC not "
                "consulted)",
                f"FAFB+MCNS shared direct {word} partners - {ds} synapses, "
                f"BANC not consulted ({arrow}) — top {len(order)} of "
                f"{total_partners} partners x {len(cols)} clock types", dhi)
    for direction in ("input", "output"):
        d = shared[shared["direction"] == direction].copy()
        top = m108._top10(d)
        paths[f"{direction}_network"] = _network_shared_nb(
            top, labels, info, direction)
    return paths, len(shared)


# --------------------------------------------------------------------------- #
# Coverage (the 150 pipeline on the FM-shared set)
# --------------------------------------------------------------------------- #
def coverage(fm):
    keys = set(zip(fm["source"], fm["target"]))
    labels, per_ds, counts = cs.gate_label_map(log=log)
    m76 = m150.m76
    m76.cs = cs
    m76.TYPE_ORDER = TYPE32
    m76.OUT = OUT / "coverage"
    tables = {}
    for lab, stem in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"15_bodyid_pair_edges_{stem}.csv",
                        dtype={"bodyId_pre": str, "bodyId_post": str})
        t = t[[(a, b) in keys for a, b in
               zip(t["type_pre"], t["type_post"])]].copy()
        got = set(zip(t["type_pre"], t["type_post"]))
        if got != keys:
            cs.fail(f"{lab}: FM type cells {len(got)} != {len(keys)}")
        tables[lab] = t
    mats = m150.matrices(tables, per_ds)
    cov_dir = OUT / "coverage"
    cov_dir.mkdir(parents=True, exist_ok=True)
    strength_peak = max(mats[lab]["strength"].to_numpy().max()
                        for lab in ("FAFB", "MCNS", "average"))
    strength_domain = max(25.0, math.ceil(float(strength_peak) / 25.0) * 25.0)
    support = {(r.source, r.target): FM_LABEL for r in fm.itertuples()}
    support = {(a, b): support.get((a, b), "none")
               for a in TYPE32 for b in TYPE32}
    scale_support = _warm({FM_LABEL: _fm_ramp(), "none": "#ffffff"})
    figures, values = {}, {}
    side_word = {"presynaptic": "Presynaptic", "postsynaptic": "Postsynaptic",
                 "connection": "Connection"}
    for lab in ("FAFB", "MCNS", "average"):
        for side in ("presynaptic", "postsynaptic", "connection"):
            m = mats[lab][side]
            edges = m76._edges(m)
            if lab == "average":
                fill = support
                scale = scale_support
                label = "FAFB+MCNS shared (BANC not consulted)"
            else:
                fill = {(a, b): "coverage" for a in TYPE32 for b in TYPE32}
                scale = _warm({"coverage": ["#ffffff", DS_THEME_DARK[lab]]})
                label = (f"{side_word[side]} coverage (%) — {lab} volume "
                         "(FM-shared pairs)")
            fig = m76._render(
                f"clock_{side}_coverage_{lab}", edges, fill, scale, label,
                label, log, fill_value=None, fill_range=(0.0, 100.0))
            figures[f"{side}_{lab}"] = fig
            values[f"{side}_{lab}"] = {
                "filled_cells": int((m.to_numpy() > 0).sum()),
                "min": round(float(m[m > 0].min().min()), 3),
                "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
                "max": round(float(m.to_numpy().max()), 3)}
        m = mats[lab]["strength"]
        edges = m76._edges(m)
        if lab == "average":
            fill = support
            scale = scale_support
            label = "FAFB+MCNS shared (BANC not consulted)"
        else:
            fill = {(a, b): "strength" for a in TYPE32 for b in TYPE32}
            scale = _warm({"strength": ["#ffffff", DS_THEME_DARK[lab]]})
            label = (f"Mean bodyId-pair strength (synapses) — {lab} volume "
                     "(FM-shared pairs)")
        fig = m76._render(
            f"clock_bodyid_pair_strength_{lab}", edges, fill, scale, label,
            label, log, fill_value=None, fill_range=(0.0, strength_domain))
        figures[f"strength_{lab}"] = fig
        values[f"strength_{lab}"] = {
            "filled_cells": int((m.to_numpy() > 0).sum()),
            "min": round(float(m[m > 0].min().min()), 3),
            "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
            "max": round(float(m.to_numpy().max()), 3)}
    man = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (coverage)",
        "operation": "160 — FMshared_noBANC coverage and mean bodyId-pair strength",
        "basis": f"the {len(keys)} FAFB∧MCNS shared type edges; FAFB/MCNS "
                 "per volume and their elementwise average; BANC not consulted",
        "inputs": [str((cs.TABLES / f"15_bodyid_pair_edges_{ab}.csv")
                       .relative_to(be.PROJECT)) for ab in ("fafb_v783", "mcns_v1_0")],
        "counts": {"fm_edges": len(keys), "filled_cells": len(keys),
                   "coverage_range": [0.0, 100.0],
                   "strength_domain": [0.0, strength_domain],
                   "pages": len(figures)},
        "values": values,
        "figures": {k: v["html"] for k, v in figures.items()},
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load",
                          "cell_value_ignore": "0", "square_cells": True},
        "gates": [f"the FM set is {len(keys)} type edges",
                  "both volumes carry all of them",
                  "coverage lies in [0, 100]", "twelve pages written"],
    }
    (cov_dir / "coverage_manifest.json").write_text(
        json.dumps(man, indent=2) + "\n", encoding="utf-8")
    return figures, len(keys)


# --------------------------------------------------------------------------- #
# 1 % path-adj variant (the 151 pipeline, BANC fields stripped)
# --------------------------------------------------------------------------- #
ADJ_DIR = OUT / "adj1pct"


def adj1pct():
    data = shared_data()
    ADJ_DIR.mkdir(parents=True, exist_ok=True)
    (ADJ_DIR / "tables").mkdir(parents=True, exist_ok=True)
    paths = m151.load_paths(data)
    qual, shared = m151.shared_paths(paths)
    rec = {}
    for r in qual.to_dict("records"):
        e1 = data["hops"][r["volume"]].loc[(r["source"], r["relay"])]
        e2 = data["hops"][r["volume"]].loc[(r["relay"], r["target"])]
        for u, v, typ_u, typ_v, e in (
                (r["source"], r["class"], r["source"], r["relay"], e1),
                (r["class"], r["target"], r["relay"], r["target"], e2)):
            z = rec.setdefault((u, v), {
                "w": {"FAFB": [], "MCNS": []},
                "ratio": {"FAFB": [], "MCNS": []},
                "adj": {"FAFB": [], "MCNS": []},
                "nt": {"FAFB": Counter(), "MCNS": Counter()},
                "paths": set(), "pairs": set()})
            z["w"][r["volume"]].append(float(e["weight"]))
            z["ratio"][r["volume"]].append(float(e["connection_ratio"]))
            z["adj"][r["volume"]].append(float(e["connection_ratio_adj"]))
            z["nt"][r["volume"]][m79.canonical_nt(e["nt_type"])] += 1
            z["paths"].add((r["source"], r["class"], r["target"]))
            z["pairs"].add((r["source"], r["target"]))
    rows, labels = [], {}
    for (u, v), z in rec.items():
        w = {lab: float(np.mean(z["w"][lab])) for lab in ("FAFB", "MCNS")}
        adj = {lab: float(np.mean(z["adj"][lab])) for lab in ("FAFB", "MCNS")}
        ratio = {lab: float(np.mean(z["ratio"][lab])) for lab in ("FAFB", "MCNS")}
        votes = {lab: m149._majority_nt(z["nt"][lab]) for lab in ("FAFB", "MCNS")}
        nt = (votes["FAFB"] if votes["FAFB"]
              and votes["FAFB"] == votes["MCNS"] else "unknown")
        mean_adj = (adj["FAFB"] + adj["MCNS"]) / 2.0
        alpha, band = m151.adj_band(mean_adj)
        rows.append({
            "source": u, "target": v,
            "weight": (w["FAFB"] + w["MCNS"]) / 2.0,
            "ratio": (ratio["FAFB"] + ratio["MCNS"]) / 2.0,
            "ratio_adj": mean_adj,
            "nt_type": nt,
            "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "edge_alpha": alpha, "adj_band": band,
            "edge_group": FM_LABEL, "line_style": "solid"})
        labels[(u, v)] = {
            "FAFB": f"{_num(w['FAFB'])} syn (adj {100*adj['FAFB']:.1f}%)",
            "MCNS": f"{_num(w['MCNS'])} syn (adj {100*adj['MCNS']:.1f}%)",
            "Adj. band": band,
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Paths": len(z["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(z["pairs"]))}
    df = pd.DataFrame(rows)
    if df.empty:
        cs.fail("no shared path clears the 1 % path gate")
    path_keys = {(r["source"], r["class"], r["target"])
                 for r in qual.to_dict("records")}
    pairs = sorted({(a, b) for a, _c, b in path_keys})
    classes = {k[1] for k in path_keys}
    qual[["volume", "source", "relay", "target", "class", "path_adj",
          "min_weight"]].to_csv(ADJ_DIR / "tables" / "16_adj1pct_paths.csv",
                                index=False)
    df.to_csv(ADJ_DIR / "tables" / "16_adj1pct_edges.csv", index=False)
    used = set(df["source"]) | set(df["target"])
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    class_ids = used - set(clock_types)
    colors = palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(class_ids):
        info = data["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m79.class_label(info)
        node_info[cls] = m79.class_dataset_names(info)
        node_info[cls]["Used in"] = "2 volumes"
    present_nt = sorted({r["nt_type"] for r in rows})
    legend = [BANC_LEGEND]
    legend += [g for g in (m149._nt_legend(present_nt),
                           m151.strength_legend()) if g]
    vp = VisualizePath(path_file=df, output_folder=str(ADJ_DIR), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(class_ids),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=[{"label": FM_LABEL,
                                           "color": FM_HEX}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note="Exact FAFB+MCNS shared one-interlayer "
                                   "paths with path min adj ratio >1%; BANC is "
                                   "not consulted. Hue = FAFB+MCNS NT "
                                   "consensus; opacity = mean adjusted ratio "
                                   "(1–5% 0.3, 5–10% 0.6, >10% 1.0).",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_FMshared_adj1pct"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{page}: page missing / too small")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Mean adjusted ratio"):
        if needle not in html:
            cs.fail(f"adj1pct page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(edges) != len(df):
        cs.fail(f"adj1pct: {len(edges)} edges, expected {len(df)}")
    bands = Counter(df["adj_band"])
    manifest = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (adj1pct)",
        "operation": "160 — FMshared_noBANC one-interlayer network at the 1 % path gate",
        "gate": {"path_min_ratio_adj": m151.GATE, "strict": True,
                 "basis": "77's *_allpaths_type.csv: min_ratio_adj > 1 % in "
                          "both volumes; BANC not consulted"},
        "counts": {"shared_paths": len(path_keys), "pairs": len(pairs),
                   "classes": len(classes), "nodes": len(nodes),
                   "edges": len(df), "adj_bands": dict(bands)},
        "figures": {"adj1pct": str(page.relative_to(be.PROJECT))},
        "tables": {
            "paths": str((ADJ_DIR / "tables" / "16_adj1pct_paths.csv")
                         .relative_to(be.PROJECT)),
            "edges": str((ADJ_DIR / "tables" / "16_adj1pct_edges.csv")
                         .relative_to(be.PROJECT))},
    }
    (ADJ_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    readme = f"""# `FMshared_noBANC/adj1pct` — one-interlayer network at the 1 % path gate

`clock_one_interlayer_FMshared_adj1pct_network.html` is the BANC-free variant
of the FMshared one-interlayer network at the 1 % path gate: exact FAFB+MCNS
shared class paths whose path-level `min_ratio_adj` is **>1 % in both
volumes**. BANC is not consulted — no support classing, no solid/dashed BANC
grammar. Hue = FAFB+MCNS transmitter consensus; opacity = mean
adjusted-ratio band (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0).

**Counts:** {len(path_keys)} shared paths / {len(pairs)} pairs /
{len(classes)} classes; {len(nodes)} nodes / {len(df)} edges. Bands:
{dict(bands)}.

Hover carries each volume's hop synapses and adj ratio, NT votes, path count
and pairs. Unknown/numeric relays are not drawn. The gate is strict (`>1 %`).
Tables: `tables/16_adj1pct_{{paths,edges}}.csv`.
"""
    (ADJ_DIR / "README.md").write_text(readme, encoding="utf-8")
    log(f"[160] adj1pct: {len(path_keys)} paths / {len(pairs)} pairs / "
        f"{len(classes)} classes; {len(nodes)} nodes / {len(df)} edges")
    return page, {"shared_paths": len(path_keys), "pairs": len(pairs),
                  "classes": len(classes), "nodes": len(nodes),
                  "edges": len(df), "adj_bands": dict(bands)}


# --------------------------------------------------------------------------- #
# 1 % pair-adj hemisphere variants (the 152 pipeline, BANC fields stripped)
# --------------------------------------------------------------------------- #
def adj1pct_hemi():
    hemi_dir = ADJ_DIR / "hemisphere"
    (hemi_dir / "tables").mkdir(parents=True, exist_ok=True)
    counts, figures, tables = {}, {}, {}
    for cls in ("ipsi", "contra"):
        d = pd.read_csv(TABLES / f"12_fm_hemisphere_{cls}.csv",
                        dtype={"base_pre": str, "base_post": str})
        for col in ("weight", "ratio", "ratio_adj"):
            d[col] = pd.to_numeric(d[col], errors="raise")
        d = d[d["ratio_adj"] >= m151.GATE].copy()
        if d.empty:
            cs.fail(f"{cls}: no pair clears adjusted-ratio >=1%")
        bands = [m151.adj_band(float(x)) for x in d["ratio_adj"]]
        d["edge_alpha"] = [b[0] for b in bands]
        d["adj_band"] = [b[1] for b in bands]
        d = d.reset_index(drop=True)
        lay = (cs.PROCESSED_RUNS / "layouts_32"
               / "clock_hemisphere_32node_layout.json")
        if not lay.is_file():
            cs.fail(f"missing saved 32-node layout {lay}")
        layout = json.loads(lay.read_text(encoding="utf-8"))["nodes"]
        rows, labels = [], {}
        for r in d.itertuples():
            rows.append({
                "source": r.base_pre, "target": r.base_post,
                "weight": float(r.weight), "ratio": float(r.ratio),
                "ratio_adj": float(r.ratio_adj),
                "fafb_weight": float(r.fafb_weight),
                "mcns_weight": float(r.mcns_weight),
                "direction": FM_LABEL,
                "color": FM_HEX, "arrow_color": FM_HEX,
                "edge_alpha": float(r.edge_alpha), "adj_band": r.adj_band,
                "edge_group": FM_LABEL})
            lab = {"FAFB": _num(r.fafb_weight),
                   "MCNS": _num(r.mcns_weight),
                   "Adj. ratio (F+M mean)": f"{100 * float(r.ratio_adj):.1f}%",
                   "Adj. band": r.adj_band}
            labels[(r.base_pre, r.base_post)] = lab
        df = _edge_frame(rows)
        legend = [BANC_LEGEND, m151.strength_legend()]
        page = render_network(
            df, TYPE32, palette32(), {t: t for t in TYPE32},
            f"clock_hemisphere_{cls}_FMshared_adj1pct",
            "Synapse strength (FAFB+MCNS mean)",
            "FAFB∧MCNS shared mirror pairs with pair adjusted ratio >=1% "
            "(FAFB+MCNS mean); BANC not consulted. Opacity = mean "
            "adjusted-ratio band (1–5% 0.3, 5–10% 0.6, >10% 1.0).",
            hemi=False, preserved_layout=layout,
            edge_labels=labels, legend=legend,
            legend_needles=("Mean adjusted ratio",), out=hemi_dir)
        html = (be.PROJECT / page).read_text(encoding="utf-8")
        flat = html.replace("\\u2013", "–").replace("\\u003e", ">")
        for needle in ("Mean adjusted ratio", "1–5% (30%)", "5–10% (60%)",
                       ">10% (100%)"):
            if needle not in flat:
                cs.fail(f"{page}: page lacks {needle!r}")
        tbl = df[["source", "target", "weight",
                  "fafb_weight", "mcns_weight", "ratio", "ratio_adj",
                  "edge_alpha", "adj_band"]].copy()
        tpath = hemi_dir / "tables" / f"17_adj1pct_hemisphere_{cls}.csv"
        tbl.to_csv(tpath, index=False)
        used = len(set(d["base_pre"]) | set(d["base_post"]))
        bands_c = Counter(df["adj_band"])
        counts[cls] = {
            "edges": len(df), "nodes_drawn": len(TYPE32),
            "nodes_with_edges": used,
            "adj_bands": dict(bands_c),
            "adj_range": [float(df["ratio_adj"].min()),
                          float(df["ratio_adj"].max())]}
        figures[cls] = page
        tables[cls] = str(tpath.relative_to(be.PROJECT))
        log(f"[160] adj1pct {cls}: {len(df)} edges / {used} connecting nodes")
    manifest = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (adj1pct hemi)",
        "operation": "160 — FMshared_noBANC hemisphere networks at pair adj >=1%",
        "gate": {"pair_ratio_adj": m151.GATE, "strict": False,
                 "basis": "12_fm_hemisphere_* (FM-shared tables): mean of "
                          "FAFB and MCNS pair-level adjusted ratio"},
        "support": "none — BANC not consulted",
        "alpha_bands": {label: alpha for _u, alpha, label in m151.ADJ_BINS},
        "counts": counts,
        "figures": figures,
        "tables": tables,
    }
    (hemi_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def line(cls):
        c = counts[cls]
        return (f"**{cls}:** {c['edges']} edges / {c['nodes_drawn']} nodes "
                f"drawn ({c['nodes_with_edges']} with a surviving edge); "
                f"bands 1–5 % {c['adj_bands'].get('1–5%', 0)} / "
                f"5–10 % {c['adj_bands'].get('5–10%', 0)} / "
                f">10 % {c['adj_bands'].get('>10%', 0)}; "
                f"adj {100 * c['adj_range'][0]:.2f}–"
                f"{100 * c['adj_range'][1]:.2f} %")

    readme = f"""# `FMshared_noBANC/adj1pct/hemisphere` — 1 % adjusted-ratio hemisphere variants

The BANC-free variants of the unfiltered per-volume hemisphere networks in
`../../`, built from the FM-shared mirror pairs thresholded at the
**pair-level mean adjusted ratio >= 1 %**.

- **Gate:** `ratio_adj >= 0.01` in `../../tables/12_fm_hemisphere_{{ipsi,contra}}.csv`
  (mean of FAFB and MCNS pair-level adjusted ratio; each volume's value is
  itself the mean over the two mirror directions).
- **BANC:** not consulted — one class, no support colouring.
- **Opacity:** mean adjusted-ratio band — 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.
- **Nodes:** the whole 32-type universe is drawn on both pages, keeping
  `149`'s saved 32-node layout, so types with no surviving edge appear
  isolated (and the ipsi/contra pages share node positions).

{line("ipsi")}

{line("contra")}

Hover carries each volume's pair weight and the pair's adjusted ratio. These
pages are additive to `../../clock_hemisphere_{{ipsi,contra}}_FMshared_all_network.html`
(synapse-strength opacity), which keep their own encoding.
Tables: `tables/17_adj1pct_hemisphere_{{ipsi,contra}}.csv`.
"""
    (hemi_dir / "README.md").write_text(readme, encoding="utf-8")
    return counts, figures


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="160 FMshared_noBANC figures")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--only", default="matrices,hemi,io,relay,coverage,adj1pct",
                    help="comma list of matrices,hemi,io,relay,coverage,adj1pct")
    ap.add_argument("--separators-only", action="store_true",
                    help="inject the dashed group separators into the "
                         "existing heatmap pages without re-rendering")
    args = ap.parse_args()
    if args.separators_only:
        for p in sorted(OUT.rglob("*_heatmap.html")):
            apply_group_separators(p)
        log("[160] separators-only done")
        return
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[160] FMshared_noBANC — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp} groups={sorted(groups)}")
    cs.gate_label_map(log=log)
    colour = cs.normalized_clock_colors()
    m108.cs = cs
    m108.m86.clock_color_map = lambda: {t: colour[t] for t in colour}
    figures, counts = {}, {}
    fm = fm_classes()
    if "matrices" in groups:
        figures["FMshared_matrix"] = render_class_page(fm)
        figures["colormixer"] = render_mixer(fm)
        figures["transmitter"], tally = render_transmitter(fm)
        counts["transmitter"] = tally
        counts["transmitter_ds"] = {}
        for ds in ("FAFB", "MCNS"):
            page, ds_tally = render_transmitter_ds(fm, ds)
            figures[f"transmitter_{ds}"] = page
            counts["transmitter_ds"][ds] = ds_tally
            figures[f"FMshared_matrix_{ds}"] = render_class_page_ds(fm, ds)
        counts["fm_edges"] = len(fm)
    if "hemi" in groups:
        hemi = fm_hemi()
        counts["hemisphere"] = {cls: {"pairs": len(df)}
                                for cls, df in hemi.items()}
        figures.update(render_hemi_heat(hemi)[0])
        for ds in ("FAFB", "MCNS"):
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
        io_paths, n_io = io_heatmaps()
        counts["io_edges"] = n_io
        counts["io_pages"] = io_paths
        figures.update({f"io_{k}": v for k, v in io_paths.items()})
    if "coverage" in groups:
        cov_figs, n_cov = coverage(fm)
        counts["coverage_pages"] = len(cov_figs)
        counts["coverage_edges"] = n_cov
        figures.update({f"coverage_{k}": v["html"]
                        for k, v in cov_figs.items()})
    if "adj1pct" in groups:
        if "hemi" not in groups:
            fm_hemi()
        _page, adj_counts = adj1pct()
        counts["adj1pct"] = adj_counts
        hemi_counts, _figs = adj1pct_hemi()
        counts["adj1pct_hemisphere"] = hemi_counts
    for p in sorted(OUT.rglob("*_heatmap.html")):
        m149.apply_heatmap_settings(p)
        apply_group_separators(p)
    # Scale defaults (user, 2026-11-11): the connection-coverage pages open
    # linear, the mean bodyId-pair-strength average opens Log10.
    for side in ("connection",):
        for lab in ("FAFB", "MCNS", "average"):
            apply_scale_default(
                OUT / "coverage" / f"clock_{side}_coverage_{lab}_heatmap.html",
                "linear")
    apply_scale_default(
        OUT / "coverage" / "clock_bodyid_pair_strength_average_heatmap.html",
        "log10")
    man = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py",
        "operation": "160 — the FAFB+MCNS shared figure set with BANC ignored",
        "stamp": args.stamp,
        "node_colors": cs.NODE_COLORS_NOTE,
        "node_hover": "relay nodes carry per-dataset names (FAFB / MCNS) in "
                      "the node hover; class nodes add the volume count",
        "node_label_rule": "relay class nodes label MCNS(FAFB) when the two "
                           "names differ, plain MCNS when equal; multi-name "
                           "sets stay in the hover",
        "edge_alpha": cs.PATH_STRENGTH_NOTE,
        "basis": "the full FAFB∧MCNS shared set at the >=3 floor — type "
                 "edges, mirror pairs, exact shared one-interlayer paths and "
                 "shared I/O edges — drawn with NO BANC data: no support "
                 "classing, no outlines, no solid/dashed BANC grammar, no "
                 "BANC hover fields, no BANC fetch. 'No BANC' means BANC is "
                 "ignored, not subtracted",
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP)},
        "counts": counts,
        "figures": figures,
        "accessory_heatmaps": {
            "rule": "every FM heatmap has FAFB and MCNS accessory pages on "
                    "the same rows/columns, coloured with the dataset theme "
                    "darkened 20 % in HSL lightness (FAFB #D76500, MCNS "
                    "#195F90, computed through _darken_lightness)",
            "pages": ["clock_FMshared_heatmap_{FAFB,MCNS}",
                      "clock_hemisphere_{ipsi,contra}_FMshared_{FAFB,MCNS}",
                      "clock_io_{input,output}_{FAFB,MCNS}",
                      "clock_transmitter_{FAFB,MCNS}",
                      "the existing coverage per-volume pages (recoloured)"],
        },
        "scale_defaults": {
            "connection_coverage_{FAFB,MCNS,average}": "linear",
            "bodyid_pair_strength_average": "log10",
            "all other heatmaps": "sqrt",
        },
        "transmitter_display": "adj. ratio as one-decimal percentage "
                               "numbers; every bar spans 0-20 % (2 of 264 "
                               "edges exceed 20 % and saturate); each "
                               "transmitter ramps 250,250,250 -> its "
                               "article NT colour",
        "group_separators": {
            "groups": [["5th-LNv", "LNd_CRY+_ITP+"],
                       ["APDN3a", "APDN3b", "APDN3c", "APDN3d"],
                       "s-CPDN3* (prefix)"],
            "closing_rule": "a group touching an axis end is closed against "
                            "that end too (plate order: s-CPDN3 closes after "
                            "s-CPDN3e2)",
            "style": "grey dashed lines, both axes, recomputed from the axis "
                     "labels on every redraw (transpose/reorder safe)",
            "row_order": "top-down — the y axis is reversed (row 0, l-LNv, "
                         "on top)",
            "ranges": "exact cell edges ([-0.5, n-0.5] and [n-0.5, -0.5]); "
                      "no padding band beyond the boundary cells",
            "frame": "none (the outer outline was removed on the user's "
                     "request)",
            "field_hex": "#fafafa (250,250,250) on the zero/none CELLS "
                         "only; the plot background stays default white "
                         "because Plotly's background rectangle extends a "
                         "few px beyond the axes",
            "pages": "every *_heatmap.html in the folder",
        },
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load "
                          "(deferred toggle; the initial render must stay off)",
                          "cell_value_ignore": "0", "square_cells": True},
        "encoding": {"heatmaps": "one class: FAFB+MCNS shared in the "
                                 "70/30 FAFB/MCNS linear-RGB blend "
                                 "darkened 20 % in HSL lightness and "
                                 "raised to 65 % saturation (#D34D30); "
                                 "shade = "
                                 "FAFB+MCNS mean synapses; domains "
                                 "re-derived from the set; zero/none cells "
                                 "250,250,250",
                     "values": "every weight and cell is the FAFB+MCNS mean",
                     "networks": "one uniform style; each page's BANC "
                                 "legend group states that BANC was not "
                                 "consulted",
                     "io_networks": "re-rendered with the 108 grammar minus "
                                    "its BANC fields; files drop the _BANC "
                                    "name part"},
        "gates": ["32-label map re-pivots",
                  "every page holds the full FAFB+MCNS shared set",
                  "no BANC field, colour or line style reaches a page",
                  "each page's declared nodes/edges"],
    }
    (OUT / "manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                       encoding="utf-8")
    log("[160] manifest written")
    record_md = [
        "# 160 — FMshared_noBANC: the FMshared set with BANC ignored "
        f"({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** The `149` FMshared figure family drawn with BANC "
        "simply not consulted: what does the FAFB∧MCNS shared 32-type clock "
        "network look like on its own, at the same ≥3 floor?",
        "",
        "**Basis.** The full FAFB∧MCNS shared set — 264 directed type edges, "
        "140/43 mirror pairs, 104 exact shared one-interlayer paths over 65 "
        "pairs, 2,267 shared I/O edges — with **no BANC data**: no support "
        "classing, no outlines, no solid/dashed BANC grammar, no BANC hover "
        "fields, no BANC fetch. \"No BANC\" means ignored, not subtracted: "
        "edges BANC happens to carry stay in.",
        "",
        f"**Groups run:** {sorted(groups)}.",
        "",
        "**Outputs.** `data/clock-network-32types/FMshared_noBANC/` — the "
        "`149`+`150`+`151`+`152` structure (16 pages, coverage/, adj1pct/, "
        "adj1pct/hemisphere/, README, manifest, tables).",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-fmshared-noBANC-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[160] record: {rec.relative_to(be.PROJECT)}")
    log("[160] DONE")


if __name__ == "__main__":
    main()
