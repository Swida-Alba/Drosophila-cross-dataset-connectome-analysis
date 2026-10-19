#!/usr/bin/env python
"""66 — render the clock conservation + transmitter results as per-cell-styled
connection heatmaps, using the heatmap feature filed in
`DROCAT_issue_heatmap_per_cell_style.md` (DROCAT `798c025d`).

Question
    Can ONE connection-matrix heatmap read the tiers at a glance —
      * conservation: **fill** = how many of FAFB / male-CNS / BANC carry the
        edge at the >=3 floor — one dataset grey, two green, all three orange,
        a pair nobody carries pure white; and
      * transmitter: **fill** = the bodyId-grounded transmitter status (agreeing /
        disagreeing / heterogeneous), **outline** = also agreed in BANC.

How
    Drive DROCAT's heatmap directly: `vispath_pkg.VisualizePath(path_file=<edges>)
    .build_network()` then `create_heatmap(cell_fill, cell_outline, fill_scale,
    fill_label)`. The cross-dataset producer
    (`comparison_analyzer.visualize_conserved_paths`) only styles the
    all-three-conserved subset and cannot express the one- and two-dataset
    classes — so this builds the base matrix itself from `64`'s all-three run
    and supplies the maps (keyed by label, the renderer's reorder-safe contract).

Inputs
    `06_cross_dataset_run_census.csv` → the `a3_std_t3_d0` run root →
        `comparison_results/unified_edge_comparison.csv` (the only place
        FAFB∧BANC, male-CNS∧BANC and BANC-only edges appear). The classified
        union is written to `11_conservation_classes.csv`; if that bulk run has
        been pruned the tracked table is used instead.
    `02_conserved_fafb_mcns.csv` + `09_nt_conservation_fafb_mcns.csv` for the
        transmitter page; the label map via `_clock_network_support`.
Outputs
    `data/clock-network/tables/11_conservation_classes.csv` (256 edges × class);
    `data/clock-network/figures/clock_conservation_heatmap_heatmap.html`
        (fill = conservation class) and `clock_transmitter_heatmap.html`
        (fill = transmitter agreed by >=2 datasets, outline = exactly 2,
        grey = no agreement / unknown);
    `records/<date>_...-clock-conservation-heatmap-<stamp>/`.
Gates
    all 21 labels; all 441 ordered pairs classed; every class priced; the
    conserved class equals `64`'s BANC-agrees count for the same run; each
    emitted HTML carries the style field, its classes and the fill label; the
    transmitter fill_scale prices every status present.
"""
import argparse
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.colors as pcolors

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402
from vispath_pkg.vispath import NT_COLORS  # noqa: E402

TABLES = cs.TABLES
FIGURES = cs.DELIVERABLE / "figures"

# Conservation page: one class per connection by how many of the three datasets
# carry it at the comparison floor (>=3), shaded INSIDE the class by the edge's
# mean synapse count using Plotly's embedded colormap — Greys for one dataset,
# Greens for two, Oranges for all three. Every ramp starts at t=0 (white) and all
# three share ONE domain, 0..800 synapses, so a shade means the same count in
# every class and 0 is exactly white. The three classes get parallel colourbars
# over that domain (a stitched bar cannot show three windows of one scale).
CLASS_MAPS = {"unique": "Greys", "shared": "Greens", "conserved": "Oranges"}
CLASS_RANGE = (0.0, 800.0)


def _colormap(name, samples=6):
    ts = [i / (samples - 1) for i in range(samples)]
    cols = [str(c) for c in pcolors.sample_colorscale(name, ts)]
    # Oranges and Greens open on a near-white, not #ffffff; pin the first stop so
    # value 0 is exactly white in every class, as on a two-point colormap.
    cols[0] = "#ffffff"
    return cols


#: Top-to-bottom order of the 21 types on page 1 of
#: `figures/type_mapper-clock_profile_plate_banc03.pptx` — the article's plate
#: order. Every heatmap opens on it (clustering off), so a reader can move
#: between the plate and the matrices without re-orienting.
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]

CLASS_SCALE = {cls: _colormap(name) for cls, name in CLASS_MAPS.items()}
CLASS_SCALE["none"] = "#ffffff"            # no dataset carries the pair

#: The three volumes' theme colours are the brain-mesh hues — imported, not
#: retyped, so a volume is the same colour here as in every skeleton figure.
_spec = importlib.util.spec_from_file_location(
    "theme04", Path(__file__).with_name("04_export_clock_profiles.py"))
_p04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p04)
THEME_HEX = dict(_p04.BRAIN_MESH_HEX)       # {"FAFB": "#FF7F0E", ...}

#: The colour-mixer page: one class per SET of datasets that carry the edge, its
#: colour the plain RGB mean of those datasets' theme hues. Single-dataset cells
#: are the theme colour itself; a pair or the trio is the mix a mixer would give.
def _srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _mix_hex(hexes):
    """Average the hues as LIGHT (linear RGB), not as paint (sRGB).

    Averaging sRGB values mixes pigments: orange + blue comes out a muddy taupe
    and the trio a dark moss. Light adds in linear space, so the same pair is a
    rose and the trio a warm taupe — the spectrum mixer the reader asked for.
    The values are averaged, not summed: summing three lights clips to white.
    """
    cs = [[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes]
    lin = [[_srgb_to_linear(v) for v in c] for c in cs]
    mean = [sum(ch[k] for ch in lin) / len(lin) for k in range(3)]
    return "#%02X%02X%02X" % tuple(round(_linear_to_srgb(m) * 255) for m in mean)


def _combo_name(flags):
    names = [ds for ds, on in zip(("FAFB", "MCNS", "BANC"), flags) if on]
    if not names:
        return "0 none"
    if len(names) == 3:
        return "3 F+M+B"
    short = {"FAFB": "F", "MCNS": "M", "BANC": "B"}
    if len(names) == 1:
        return "1 " + names[0]
    return "2 " + "+".join(short[n] for n in names)


MIXER_SCALE = {}
for _flags in [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]:
    _name = _combo_name(_flags)
    _on = [ds for ds, on in zip(("FAFB", "MCNS", "BANC"), _flags) if on]
    MIXER_SCALE[_name] = ("#FFFFFF" if not _on
                          else _mix_hex([THEME_HEX[d] for d in _on]))

DATASET_TABLES = {
    "FAFB": "01_baseline_network_flywire_FAFB_v783_type_edges.csv",
    "MCNS": "01_baseline_network_male-cns_v1_0_type_edges.csv",
    "BANC": "01_baseline_network_banc_v888_type_edges.csv",
}
CLASS_LABEL = "Conservation (datasets sharing the edge)"
CLASS_RUN = "a3_std_t3_d0"
CLASS_TABLE = "11_conservation_classes.csv"


def render(base_df, cell_fill, cell_outline, fill_scale, name, log,
           fill_label=None, fill_value=None, fill_range=None):
    # label-set gate: every map key must name a real 21-label pair we drew
    present = set(zip(base_df["source"], base_df["target"]))
    all_labels = set(base_df["source"]) | set(base_df["target"])
    if all_labels - cs.CLOCK_TYPE_SET:
        cs.fail(f"{name}: base edges outside the 21 labels: "
                f"{sorted(all_labels - cs.CLOCK_TYPE_SET)[:6]}")
    for key in list(cell_fill) + list(cell_outline):
        if key[0] not in cs.CLOCK_TYPE_SET or key[1] not in cs.CLOCK_TYPE_SET:
            cs.fail(f"{name}: style key {key} names a non-clock label")
    # transmitter fill must price every category present or the renderer raises
    cats = {str(v) for v in cell_fill.values()}
    missing = cats - {str(k) for k in fill_scale}
    if missing:
        cs.fail(f"{name}: fill categories with no colour in scale: {sorted(missing)}")
    log(f"[66] {name}: {len(present)} edges, {len(cell_fill)} filled, "
        f"{len(cell_outline)} outlined")
    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=base_df, output_folder=str(FIGURES),
                       showfig=False, verbose=False)
    vp.base_filename = name
    vp.build_network()
    out = vp.create_heatmap(cell_fill=cell_fill, cell_outline=cell_outline,
                            fill_scale=fill_scale, fill_label=fill_label,
                            fill_value=fill_value, fill_range=fill_range,
                            custom_row_order=TYPE_ORDER,
                            custom_col_order=TYPE_ORDER,
                            node_universe=TYPE_ORDER,
                            init_clustered=False)
    out = Path(out) if out else None
    if not (out and out.is_file() and out.stat().st_size > 200_000):
        cs.fail(f"{name}: heatmap not written / too small: {out}")
    html = out.read_text(encoding="utf-8")
    if "cellStyleFields" not in html:
        cs.fail(f"{name}: emitted page carries no style field (styling not applied)")
    if cell_outline and "cellOutlineMap" not in html:
        cs.fail(f"{name}: emitted page lacks the outline map (styling not applied)")
    for cat in cats:
        if f'"{cat}"' not in html:
            cs.fail(f"{name}: category {cat!r} missing from the emitted page")
    if fill_label and fill_label not in html:
        cs.fail(f"{name}: fill label {fill_label!r} missing from the emitted page")
    log(f"[66]   wrote {out.relative_to(be.PROJECT)} ({out.stat().st_size:,} bytes)")
    return str(out.relative_to(be.PROJECT))


def _classes_table(log):
    """64's 256-edge union with per-dataset presence, one class per edge.

    The all-three standard run is the only place the FAFB∧BANC, male-CNS∧BANC
    and BANC-only edges appear — `02`/`03` hold just the FAFB∧male-CNS sets.
    The table is written under `tables/` so a re-render needs no bulk run; if
    the run folder has been pruned, the tracked table is used instead.
    """
    out = TABLES / CLASS_TABLE
    census = pd.read_csv(TABLES / "06_cross_dataset_run_census.csv")
    row = census[census["run"] == CLASS_RUN]
    if row.empty:
        cs.fail(f"[66] {CLASS_RUN} missing from 06_cross_dataset_run_census.csv")
    run_root = Path(be.PROJECT) / str(row.iloc[0]["run_root"])
    unified = run_root / "comparison_results" / "unified_edge_comparison.csv"
    if not unified.is_file():
        if out.is_file():
            log(f"[66] run root pruned; using the tracked {out.name}")
            return pd.read_csv(out), str(out.relative_to(be.PROJECT))
        cs.fail(f"[66] neither {unified} nor {out} exists — re-run 64 first")
    d = pd.read_csv(unified)
    pres = {"fafb": "flywire_FAFB_v783_present",
            "mcns": "male-cns_v1_0_present",
            "banc": "banc_v888_present"}
    wts = {"fafb": "flywire_FAFB_v783_weight",
           "mcns": "male-cns_v1_0_weight",
           "banc": "banc_v888_weight"}
    for k in pres:
        d[f"{k}_present"] = pd.to_numeric(d[pres[k]], errors="coerce").fillna(0).astype(int)
        d[f"{k}_weight"] = pd.to_numeric(d[wts[k]], errors="coerce").fillna(0.0)
    cols = [f"{k}_present" for k in pres]
    d["n_datasets"] = d[cols].sum(axis=1).astype(int)
    d["class"] = d["n_datasets"].map({1: "unique", 2: "shared", 3: "conserved"})
    # the value a reader still sees is the mean over the datasets that CARRY the
    # edge — averaging in an absent dataset's 0 would halve a two-dataset edge
    d["weight"] = (sum(d[f"{k}_weight"] * d[f"{k}_present"] for k in pres)
                   / d[cols].sum(axis=1))
    d = d[["edge_key", "source", "target", "class", "n_datasets",
           "fafb_present", "mcns_present", "banc_present",
           "fafb_weight", "mcns_weight", "banc_weight", "weight"]]
    d.to_csv(out, index=False)
    tally = d["class"].value_counts()
    log(f"[66] wrote {out.relative_to(be.PROJECT)} ({len(d)} edges: "
        + ", ".join(f"{k} {tally.get(k, 0)}" for k in ("unique", "shared", "conserved"))
        + ")")
    return d, str(out.relative_to(be.PROJECT))


#: Connection ratio per type-edge (63's `connection_ratio`), and the flag that
#: says which datasets carry a union edge — the ratio is the mean over those.
#: The adjusted ratio (`connection_ratio_adj`) is the same mean over the same
#: present set; it equals the plain ratio throughout this generation (BANC's
#: release is 3-floored, FAFB/MCNS run at 1) but stays a separate metric.
RATIO_FLAG = {"fafb": "fafb_present", "mcns": "mcns_present", "banc": "banc_present"}
RATIO_DATASET = {"fafb": "FAFB", "mcns": "MCNS", "banc": "BANC"}


def _ratio_maps(column="connection_ratio"):
    maps = {}
    for key, ds in RATIO_DATASET.items():
        t = pd.read_csv(TABLES / DATASET_TABLES[ds])
        maps[key] = {(str(a_).strip(), str(b_).strip()): float(v)
                     for a_, b_, v in zip(t["type_pre"], t["type_post"],
                                          pd.to_numeric(t[column],
                                                        errors="coerce").fillna(0.0))}
    return maps


def _union_ratio(d, maps):
    out = []
    for row in d.itertuples():
        key = (str(row.source).strip(), str(row.target).strip())
        vals = [maps[k][key] for k in maps
                if int(getattr(row, RATIO_FLAG[k])) and key in maps[k]]
        out.append(sum(vals) / len(vals) if vals else 0.0)
    return out


def _conservation_page(log):
    """Base edges + a class and a value for every one of the 441 type pairs."""
    d, source = _classes_table(log)
    edges = pd.DataFrame({"source": d["source"].astype(str).str.strip(),
                          "target": d["target"].astype(str).str.strip(),
                          "weight": d["weight"]})
    edges["ratio"] = _union_ratio(d, _ratio_maps())
    edges["ratio_adj"] = _union_ratio(d, _ratio_maps("connection_ratio_adj"))
    cls = dict(zip(zip(edges["source"], edges["target"]), d["class"]))
    val = dict(zip(zip(edges["source"], edges["target"]), d["weight"]))
    fill = {(a, b): cls.get((a, b), "none")
            for a in cs.CLOCK_TYPES for b in cs.CLOCK_TYPES}
    return edges, fill, val, source, d


def _colormixer_page(log):
    """The conservation grid with the three theme hues mixed by presence."""
    d, source = _classes_table(log)
    edges = pd.DataFrame({"source": d["source"].astype(str).str.strip(),
                          "target": d["target"].astype(str).str.strip(),
                          "weight": d["weight"]})
    edges["ratio"] = _union_ratio(d, _ratio_maps())
    edges["ratio_adj"] = _union_ratio(d, _ratio_maps("connection_ratio_adj"))
    combo = {(str(r.source).strip(), str(r.target).strip()):
             _combo_name((int(r.fafb_present), int(r.mcns_present),
                          int(r.banc_present)))
             for r in d.itertuples()}
    fill = {(a, b): combo.get((a, b), "0 none")
            for a in cs.CLOCK_TYPES for b in cs.CLOCK_TYPES}
    # Same 0..800 domain as the conservation page: 0 white, 800 the mixed hue.
    scale = {name: ("#ffffff" if name == "0 none" else ["#ffffff", colour])
             for name, colour in MIXER_SCALE.items()}
    return render(edges, fill, {}, scale,
                  "clock_conservation_colormixer", log,
                  fill_label="Datasets sharing the edge "
                             "(F=FAFB, M=male-CNS, B=BANC; light-mixed)",
                  fill_range=CLASS_RANGE)


#: Transmitter page: one flat colour per agreed transmitter, two neutrals for
#: the edges no single transmitter can be asserted for. The NT hues are the
#: backend's own network defaults (`vispath.vispath.NT_COLORS`), so a
#: glutamatergic edge is the same green here as in a network view.
NT_FILES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}
NT_SCALE = {
    "glutamate": NT_COLORS["glutamate"],
    "acetylcholine": NT_COLORS["acetylcholine"],
    "serotonin": NT_COLORS["serotonin"],
    "dopamine": NT_COLORS["dopamine"],
    "gaba": NT_COLORS["gaba"],
    "unknown": NT_COLORS["unknown"],
    "disagreed": "#7F7F7F",   # the datasets name different known transmitters
    "mixed": "#BFBFBF",       # no majority even after dropping the unknowns
    "0 none": "#FFFFFF",
}
NT_DROP = {"unknown", "unclear", "none", ""}

#: The user's saved UI colormaps for the transmitter page (Chrome
#: localStorage, 2026-10-18): custom two-point ramps for the two transmitters
#: that reach agreement, the no-agreement grey, and the storage key their
#: browser settings live under. Re-rendering preserves that key so the saved
#: scale/ranges/metric keep loading in the user's browser.
TX_RAMPS = {
    "glutamate": ["#8accff", "#32d262"],
    "acetylcholine": ["#ffe229", "#ff5005"],
}
TX_NO_AGREEMENT = "#4c4848"
TX_SAVED_STORAGE_KEY = "heatmap_settings_clock_transmitter_heatmap#20261018214925"

#: The user's custom BANC per-volume transmitter page (Chrome localStorage,
#: 2026-10-19): four white-based category ramps, sqrt scale, the adjusted-ratio
#: metric, and every category's ceiling at 30%. Baked into all three
#: per-volume transmitter pages as their default state.
TX_PRESET_RAMPS = {
    "glutamate": ["#ffffff", "#32d262"],
    "acetylcholine": ["#ffffff", "#ffbb00"],
    "unknown": ["#ffffff", "#000000"],
    "mixed": ["#ffffff", "#00eeff"],
}
TX_PRESET_CEIL = 0.3
TX_PRESET_METRIC = "ratio_adj"
TX_PRESET_SCALE = "sqrt"
#: Display names for the per-volume transmitter pages (user, 2026-10-19).
NT_ABBREV = {"acetylcholine": "ACh", "glutamate": "Glut",
             "serotonin": "Ser", "dopamine": "DA", "gaba": "GABA"}
TX_PRESET_RAMPS_DISPLAY = {
    NT_ABBREV.get(k, k): v for k, v in TX_PRESET_RAMPS.items()}


def _apply_transmitter_preset(page_rel, categories, log):
    """Write the custom BANC transmitter settings into one page's default.

    The preset is stored under the page's own storage key only when that key is
    empty, then the page's normal silent load applies it (metric, scale, ramps,
    ranges); Save/Reset still override it afterwards.
    """
    page = Path(be.PROJECT) / page_rel
    html = page.read_text(encoding="utf-8")
    cats = [c for c in categories if c != "0 none"]
    ranges = {f"{cat}\t{metric}": [0, TX_PRESET_CEIL]
              for cat in cats for metric in ("ratio", "ratio_adj")}
    preset = {
        "scale": TX_PRESET_SCALE,
        "currentMetric": TX_PRESET_METRIC,
        "cellStyle": {
            "fillId": "__fill__", "colors": {},
            "ramps": {"__fill__": dict(TX_PRESET_RAMPS_DISPLAY)},
            "ranges": {"__fill__": ranges},
            "binCounts": {},
            "outlineId": "__caller__", "outlineColor": "#1A1A1A",
            "outlineWidth": 2,
        },
    }
    anchor = ("            const saved = localStorage.getItem(storageKey);\n"
              "            if (saved) {\n"
              "                loadSettings(false);  // Silent load on initialization")
    if html.count(anchor) != 1:
        cs.fail(f"preset: silent-load anchor occurs {html.count(anchor)} times")
    block = (
        "            // Baked transmitter preset (the user's custom BANC page, 2026-10-19):\n"
        "            // write it only when this page has no saved state, then the normal\n"
        "            // silent load applies it; Save/Reset still override it.\n"
        "            try {\n"
        "                if (!localStorage.getItem(storageKey)) {\n"
        "                    localStorage.setItem(storageKey, JSON.stringify("
        + json.dumps(preset) + "));\n"
        "                }\n"
        "            } catch (e) { /* privacy mode */ }\n"
        + anchor)
    html = html.replace(anchor, block, 1)
    page.write_text(html, encoding="utf-8")
    for cat, ramp in TX_PRESET_RAMPS_DISPLAY.items():
        if cat in cats and ramp[1] not in html:
            cs.fail(f"preset: {cat} endpoint {ramp[1]} missing from {page.name}")
    log(f"[66]   preset: {page.name} (metric {TX_PRESET_METRIC}, scale "
        f"{TX_PRESET_SCALE}, ceilings {TX_PRESET_CEIL:g}; {len(cats)} categories)")


def _majority_nt(counts):
    """The most common KNOWN transmitter in one type-edge's bodyId calls.

    Unknown/unclear calls are missing information, not a competing transmitter,
    so they are dropped before the vote: `serotonin:6;unknown:4` is serotonin.
    Returns (nt, 'ok'), (None, 'tie') when the known calls are level, or
    (None, 'none') when nothing but unknowns was called.
    """
    known = {}
    for part in str(counts).split(";"):
        if ":" not in part:
            continue
        name, count = part.split(":", 1)
        name = name.strip().lower()
        if name in NT_DROP:
            continue
        known[name] = known.get(name, 0) + int(float(count))
    if not known:
        return None, "none"
    top = max(known.values())
    winners = [name for name, count in known.items() if count == top]
    return (winners[0], "ok") if len(winners) == 1 else (None, "tie")


def _transmitter_page(log):
    """The CONSERVED-in-three edges, filled by the transmitter at least two of
    the three datasets name.

    Each dataset votes with the majority of its known bodyId calls
    (unknown/unclear dropped; a tie or an all-unknown edge abstains). A
    transmitter with 2 or 3 votes fills the cell in its NT colour, shaded by
    synapse strength; exactly two votes also get a dark outline. A cell with
    no transmitter reaching two votes — three different known calls, or
    unknowns — is flat grey.
    """
    d, source = _classes_table(log)
    d = d[d["class"] == "conserved"].reset_index(drop=True)
    log(f"[66] transmitter base: {len(d)} conserved-in-3 edges")
    edges = pd.DataFrame({"source": d["source"].astype(str).str.strip(),
                          "target": d["target"].astype(str).str.strip(),
                          "weight": d["weight"]})
    lookups = {}
    for ds, stem in NT_FILES.items():
        t = pd.read_csv(TABLES / f"07_nt_per_type_edge_{stem}.csv")
        if t["edge"].duplicated().any():
            cs.fail(f"[66] duplicate type-edges in 07 for {ds}")
        lookups[ds] = {str(e).strip(): str(c)
                       for e, c in zip(t["edge"], t["nt_counts"])}
    edges["ratio"] = _union_ratio(d, _ratio_maps())
    edges["ratio_adj"] = _union_ratio(d, _ratio_maps("connection_ratio_adj"))
    present = {(str(r.source).strip(), str(r.target).strip())
               for r in d.itertuples()}
    tally, fill, outline = {}, {}, {}
    for a_ in cs.CLOCK_TYPES:
        for b_ in cs.CLOCK_TYPES:
            edge = f"{a_} -> {b_}"
            if (a_, b_) not in present:
                fill[(a_, b_)] = "0 none"
                continue
            missing = [ds for ds in NT_FILES if edge not in lookups[ds]]
            if missing:
                cs.fail(f"[66] transmitter: {edge} is conserved but missing from "
                        f"the 07 table(s) {missing}")
            votes = []
            for ds in ("FAFB", "MCNS", "BANC"):
                nt, state = _majority_nt(lookups[ds][edge])
                votes.append(nt if state == "ok" else None)
            counts = {}
            for nt in votes:
                if nt:
                    counts[nt] = counts.get(nt, 0) + 1
            winners = [nt for nt, n in counts.items() if n >= 2]
            if len(winners) > 1:
                cs.fail(f"[66] transmitter: two transmitters each carry two "
                        f"votes on {edge} ({counts})")
            if winners:
                cat = winners[0]
                if counts[cat] == 2:
                    outline[(a_, b_)] = {"color": "#1A1A1A", "width": 2}
            else:
                cat = "no agreement"
            fill[(a_, b_)] = cat
            tally[cat] = tally.get(cat, 0) + 1
    # Two-point ramp per transmitter: white at 0, the NT colour at 800, so the
    # hue says WHICH transmitter and the shade how strong the connection is.
    # 'no agreement' is a flat grey (three different calls, or unknown); empty
    # cells stay pure white.
    scale = {nt: ["#ffffff", NT_COLORS[nt]] for nt in
             ("serotonin", "dopamine", "gaba")}
    scale.update(TX_RAMPS)
    # Its own STANDALONE grey band: both endpoints start at the user's
    # #4c4848, so the class gets a colourbar whose endpoints are editable
    # like the transmitters'. The class is a CATEGORICAL status, so the band
    # carries no strength shading (weak edges stay the same grey).
    scale["no agreement"] = [TX_NO_AGREEMENT, TX_NO_AGREEMENT]
    scale["0 none"] = "#ffffff"
    out = render(edges, fill, outline, scale, "clock_transmitter", log,
                 fill_label="Transmitter agreed by 2+ datasets "
                            "(shade = synapses; outline = exactly 2; "
                            "grey = no agreement / unknown)",
                 fill_range=CLASS_RANGE)
    # Keep the user's saved UI settings loading: the page's storage key
    # carries the render timestamp, so a re-render would orphan the saved
    # scale/ranges/custom ramps. Pin it to the key they saved under.
    page = Path(be.PROJECT) / out
    html = page.read_text(encoding="utf-8")
    html, n = re.subn(r"heatmap_settings_clock_transmitter_heatmap#\d+",
                      TX_SAVED_STORAGE_KEY, html)
    if n != 1:
        cs.fail(f"[66] transmitter: storage-key occurrences {n}, expected 1")
    page.write_text(html, encoding="utf-8")
    return out, tally, len(outline)

def _apply_dataset_tick_color(page_rel, theme_hex, log):
    """Colour the heatmap's row/column tick labels in the volume's theme hue."""
    page = Path(be.PROJECT) / page_rel
    html = page.read_text(encoding="utf-8")
    needle = "titlefont: {size: currentFontSize + 2, color: '#333333'},"
    if html.count(needle) != 2:
        cs.fail(f"axis colour: titlefont anchor occurs {html.count(needle)} times")
    html = html.replace(
        needle, needle + f" tickfont: {{color: '{theme_hex}'}},")
    page.write_text(html, encoding="utf-8")
    log(f"[66]   axis names: {page.name} in {theme_hex}")


def _dataset_transmitter_page(ds, log):
    """One volume's own matrix, filled by its DOMINANT known transmitter.

    Each type-edge takes the majority transmitter of its bodyId calls after
    dropping unknown/unclear (the user, 2026-10-19); a tie among known calls is
    'mixed', and no known call is 'unknown'. Every edge whose bodyId calls are
    not 100% one value (07's `consistent=False`) gets a DOTTED outline, even
    when a majority names a transmitter. White -> NT ramps match the
    conserved-in-three transmitter page (including the user's saved
    glutamate/ACh ramps); absent cells are white, unknown/mixed are flat grey.
    """
    e = pd.read_csv(TABLES / DATASET_TABLES[ds])
    nt = pd.read_csv(TABLES / f"07_nt_per_type_edge_{NT_FILES[ds]}.csv")
    lut = {}
    for r in nt.itertuples():
        a_, b_ = [str(x).strip() for x in str(r.edge).split(" -> ", 1)]
        lut[f"{a_} -> {b_}"] = (str(r.nt_counts), bool(r.consistent))
    edges = pd.DataFrame({"source": e["type_pre"].astype(str).str.strip(),
                          "target": e["type_post"].astype(str).str.strip(),
                          "weight": pd.to_numeric(e["weight"], errors="coerce").fillna(0),
                          "ratio": pd.to_numeric(e["connection_ratio"],
                                                 errors="coerce").fillna(0),
                          "ratio_adj": pd.to_numeric(
                              e["connection_ratio_adj"],
                              errors="coerce").fillna(0)})
    combo, cons, tally = {}, {}, {}
    for r in edges.itertuples():
        key = (r.source, r.target)
        row = lut.get(f"{r.source} -> {r.target}")
        if row is None:
            cat, consistent = "unknown", None
        else:
            nt_counts, consistent = row
            nt_name, state = _majority_nt(nt_counts)
            cat = (NT_ABBREV.get(nt_name, nt_name) if state == "ok"
                   else ("mixed" if state == "tie" else "unknown"))
        combo[key] = cat
        cons[key] = consistent
        tally[cat] = tally.get(cat, 0) + 1
    outline = {(a_, b_): {"dash": "dot", "color": "#1A1A1A", "width": 2}
               for (a_, b_), c in cons.items() if c is False}
    scale = {}
    for cat in set(combo.values()):
        if cat == "unknown":
            colour = NT_COLORS["unknown"]
            scale[cat] = [colour, colour]
        elif cat == "mixed":
            scale[cat] = ["#BFBFBF", "#BFBFBF"]
        else:
            raw = {v: k for k, v in NT_ABBREV.items()}.get(cat, cat)
            scale[cat] = TX_RAMPS.get(raw, ["#ffffff", NT_COLORS[raw]])
    scale["0 none"] = "#ffffff"
    fill = {(a_, b_): combo.get((a_, b_), "0 none")
            for a_ in cs.CLOCK_TYPES for b_ in cs.CLOCK_TYPES}
    page = render(edges, fill, outline, scale,
                  f"clock_network_{ds}_transmitter", log,
                  fill_label=(f"{ds} dominant transmitter (shade = synapses; "
                              "dotted = not 100% consistent within the pair; "
                              "grey = unknown / mixed)").replace("shade = synapses", "shade = active metric"),
                  fill_range=CLASS_RANGE)
    _apply_dataset_tick_color(page, THEME_HEX[ds], log)
    _apply_transmitter_preset(page, sorted(set(combo.values())), log)
    return page, tally, len(outline)


def _dataset_page(ds, log):
    """One volume's own clock matrix on the shared 0..800 scale: a two-point
    colormap from white at 0 to that volume's theme colour at 800+."""
    d = pd.read_csv(TABLES / DATASET_TABLES[ds])
    edges = pd.DataFrame({"source": d["type_pre"].astype(str).str.strip(),
                          "target": d["type_post"].astype(str).str.strip(),
                          "weight": pd.to_numeric(d["weight"], errors="coerce").fillna(0),
                          "ratio": pd.to_numeric(d["connection_ratio"],
                                                 errors="coerce").fillna(0),
                          "ratio_adj": pd.to_numeric(
                              d["connection_ratio_adj"],
                              errors="coerce").fillna(0)})
    fill = {(a, b): ds for a in cs.CLOCK_TYPES for b in cs.CLOCK_TYPES}
    page = render(edges, fill, {}, {ds: ["#ffffff", THEME_HEX[ds]]},
                  f"clock_network_{ds}", log,
                  fill_label=f"{ds} synapses", fill_range=CLASS_RANGE)
    _apply_dataset_tick_color(page, THEME_HEX[ds], log)
    return page


def main():
    ap = argparse.ArgumentParser(description="66 conservation/transmitter heatmap")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--no-transmitter", action="store_true")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731

    log(f"[66] clock conservation heatmap — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    cs.gate_label_map(log=log)

    figures = {}

    # (1) conservation: one class per edge over the 256-edge union — a connection
    # carried by exactly one dataset is grey, by two green, by all three orange,
    # and a pair no dataset carries is pure white. The mean synapse count is no
    # longer the colour; it survives as the cell value and the hover.
    edges_c, fill_c, val_c, classes_src, dcls = _conservation_page(log)
    figures["conservation"] = render(
        edges_c, fill_c, {}, CLASS_SCALE, "clock_conservation_heatmap", log,
        fill_label=CLASS_LABEL, fill_value=val_c, fill_range=CLASS_RANGE)

    # (1b) the same grid with the three theme hues mixed by presence.
    figures["colormixer"] = _colormixer_page(log)

    ds_tx, ds_tx_out = {}, {}
    # (1c) each volume on its own, same 0..800 domain, two-point white -> theme.
    for ds in ("FAFB", "MCNS", "BANC"):
        figures[f"dataset_{ds}"] = _dataset_page(ds, log)
        (figures[f"dataset_{ds}_transmitter"], ds_tx[ds],
         ds_tx_out[ds]) = _dataset_transmitter_page(ds, log)

    # (2) transmitter: the SAME 256-edge union as the conservation page, filled
    # by the agreed transmitter with the backend's network NT palette.
    nt_tally = {}
    nt_outlined = 0
    if not args.no_transmitter:
        figures["transmitter"], nt_tally, nt_outlined = _transmitter_page(log)

    topic = f"{be.PRODUCER}-clock-conservation-heatmap-{args.stamp}"
    tally = dcls["class"].value_counts().to_dict()
    census = pd.read_csv(TABLES / "06_cross_dataset_run_census.csv")
    expect = int(census.loc[census["run"] == CLASS_RUN, "banc_agrees"].iloc[0])
    if len(fill_c) != len(cs.CLOCK_TYPES) ** 2:
        cs.fail(f"[66] {len(fill_c)} cells classed, expected "
                f"{len(cs.CLOCK_TYPES) ** 2}")
    if tally.get("conserved", 0) != expect:
        cs.fail(f"[66] conserved class {tally.get('conserved')} != 64's "
                f"banc_agrees {expect} for {CLASS_RUN}")
    manifest = {
        "script": "analysis/66_clock_conservation_heatmap.py",
        "backend": "vispath_pkg.VisualizePath.build_network()+create_heatmap("
                   "cell_fill, cell_outline, fill_scale, fill_label) — DROCAT "
                   "per-cell style API (DROCAT_issue_heatmap_per_cell_style.md, "
                   "commits 798c025d, 3119e8d5, d7193a6c, f18536a9, 2a041d70)",
        "operation": "66 — conservation + transmitter connection heatmaps",
        "stamp": args.stamp,
        "inputs": {"classes": classes_src,
                   "nt": [str((TABLES / f'07_nt_per_type_edge_{stem}.csv').relative_to(be.PROJECT))
                          for stem in NT_FILES.values()]},
        "figures": figures,
        "encoding": {
            "conservation": "fill = how many of FAFB / male-CNS / BANC carry the "
                            "edge at the >=3 floor (unique 1, shared 2, conserved 3), "
                            "shaded INSIDE the class by the mean synapse count over the "
                            "datasets present along Plotly's embedded Greys / Greens / "
                            "Oranges ramps. All three share ONE 0..800 domain and every "
                            "ramp starts at white, so 0 is pure white in every class and "
                            "a shade means the same count everywhere. One PARALLEL "
                            "colourbar per class spans that domain (a stitched bar cannot "
                            "show three windows of the same scale).",
            "colormixer": "fill = the SET of datasets carrying the edge, its hue the "
                          "LIGHT mix (linear-RGB average) of those datasets' theme "
                          "hues; shaded from white at 0 to that mix at 800 on the same "
                          "domain as the conservation page, one colourbar per membership "
                          "class.",
            "datasets": "one page per volume on the same 0..800 domain: a two-point "
                        "colormap from white at 0 to the volume's theme colour at 800 - "
                        "FAFB #FF7F0E, MCNS #1F77B4, BANC #2CA02C, imported from "
                        "04.BRAIN_MESH_HEX (the brain-mesh hues)",
            "dataset_transmitter": "labels use the abbreviations ACh / Glut / Ser / "
                        "DA / GABA; each page's row/column tick labels are drawn in "
                        "its dataset theme colour; the page fills with the "
                        "DOMINANT known transmitter (bodyId majority after dropping "
                        "unknown/unclear); a dotted outline marks every pair whose calls "
                        "are not 100% one value (heterogeneous or tied), including an "
                        "edge that still has a majority; 'unknown' = no known call, "
                        "'mixed' = a tie; ramps are white -> NT, with the user's saved "
                        "glutamate/ACh ramps and flat grey for unknown/mixed",
            "transmitter": "the CONSERVED-in-three edges of the conservation page, "
                           "filled by the transmitter named by AT LEAST TWO of "
                           "FAFB / male-CNS / BANC. Each dataset votes with the "
                           "MAJORITY of its bodyId calls after dropping "
                           "unknown/unclear; a transmitter with two or three votes "
                           "gets its NT_COLORS two-point ramp (white at 0, hue at "
                           "800, shade = synapses). Exactly two votes also add a dark "
                           "outline; no transmitter reaching two votes (three "
                           "different calls, or unknown) is flat grey.",
        },
        "counts": {"union_edges": len(edges_c),
                   "dataset_edges": {ds: int(len(pd.read_csv(TABLES / DATASET_TABLES[ds])))
                                     for ds in DATASET_TABLES},
                   "theme_hex": THEME_HEX,
                   "unique": tally.get("unique", 0),
                   "shared": tally.get("shared", 0),
                   "conserved": tally.get("conserved", 0),
                   "empty_cells": len(fill_c) - len(edges_c),
                   "transmitter_edges": int((dcls["class"] == "conserved").sum())
                   if not args.no_transmitter else None,
                   "transmitter_classes": nt_tally,
                   "transmitter_outlined": nt_outlined,
                   "dataset_transmitter_classes": ds_tx,
                   "dataset_transmitter_outlined": ds_tx_out,
                   "dataset_tick_colors": dict(THEME_HEX),
                   "transmitter_display": NT_ABBREV,
                   "dataset_transmitter_preset": {
                       "source": "Chrome localStorage BANC per-volume transmitter page #20261019144759",
                       "metric": TX_PRESET_METRIC, "scale": TX_PRESET_SCALE,
                       "ceil": TX_PRESET_CEIL,
                       "ramps": TX_PRESET_RAMPS_DISPLAY,
                       "applied_to": ["FAFB", "MCNS", "BANC"]}},
        "gates": [
            "label map re-pivots (242/245/198, 685 unique)",
            "base edges + every style key inside the 21 clock labels",
            "all 441 ordered pairs classed; every class priced, the three hue "
            "classes as embedded-colormap ramps",
            "conserved class == 64's BANC-agrees count for the same run",
            "every conserved edge resolves in all three 07 tables; every vote is a "
            "majority of known calls; every category priced",
            "each emitted HTML carries cellStyleFields, its classes and fill label",
        ],
    }
    record_md = [
        f"# 66 — clock conservation + transmitter heatmaps  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Render each clock↔clock connection's conservation class "
        "(one / two / three datasets) and the transmitter agreement as connection "
        "heatmaps using DROCAT's per-cell fill API.",
        "**Script.** `analysis/66_clock_conservation_heatmap.py`.",
        "**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap("
        "cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range)` — "
        "the feature requested in `DROCAT_issue_heatmap_per_cell_style.md`, shipped "
        "in DROCAT `798c025d`; ramps and parallel bars are later DROCAT commits.",
        "**Why direct, not the analyzer producer:** `visualize_conserved_paths` "
        "styles only the all-3-conserved subset (every cell would be filled AND "
        "outlined); this builds the class map from `64`'s all-three run and `65`'s "
        "tracked table and supplies the maps itself.",
        "",
        "**Figures.**",
        f"- conservation: `{figures['conservation']}` — fill = number of datasets "
        f"carrying the edge at the >=3 floor: **unique 1 {tally.get('unique', 0)}** "
        f"(Greys), **shared by 2 {tally.get('shared', 0)}** (Greens), "
        f"**conserved in 3 {tally.get('conserved', 0)}** (Oranges), and "
        f"**{len(fill_c) - len(edges_c)}** of the 441 pairs carried by nobody "
        f"(pure white). Inside each class the shade follows the edge's mean synapse "
        f"count over the datasets that carry it, on ONE shared 0..800 domain whose "
        f"ramps start at white; the three parallel colourbars are the value scale.",
        "",
        f"- colour mixer: `{figures['colormixer']}` — the same grid and 0..800 "
        f"domain, with the three theme hues mixed as LIGHT (linear-RGB average) by "
        f"which datasets carry the edge: orange FAFB, blue male-CNS, green BANC, "
        f"and the pair/trio mixes, each shaded from white at 0 to the mix at 800. "
        f"One colourbar per membership class.",
        "",
        "",
        f"**Per-volume transmitter pages** (dominant known transmitter; white -> NT "
        f"ramps; dotted outline = not 100% consistent within the pair): "
        + ", ".join(f"`{figures[f'dataset_{ds}_transmitter']}`" for ds in ("FAFB","MCNS","BANC"))
        + " — " + "; ".join(f"{ds}: " + ", ".join(f"{k} {v}" for k, v in sorted(ds_tx[ds].items()))
                            + f"; {ds_tx_out[ds]} dotted" for ds in ("FAFB","MCNS","BANC"))
        + ". Transmitter labels are abbreviated (ACh, Glut, Ser, DA, GABA); "
          "the row/column names are drawn in each volume's theme colour. All three "
          "carry the custom BANC preset: white-based ramps for Glut (#ffffff→#32d262), "
          "ACh (#ffffff→#ffbb00), unknown (#ffffff→#000000) and mixed "
          "(#ffffff→#00eeff), metric Adj. Ratio, scale sqrt, and every category "
          "ceiling at 30% (0.3).",
        "",
        "**Per-volume pages** (same 0..800 domain, two-point white -> theme): "
        + ", ".join(f"`{figures[f'dataset_{ds}']}` ({THEME_HEX[ds]})"
                    for ds in ("FAFB", "MCNS", "BANC")) + ".",
    ]
    if "transmitter" in figures:
        record_md.append(
            f"- transmitter: `{figures['transmitter']}` — the **conserved-in-3** "
            f"edges filled by the transmitter named by **at least two of FAFB / "
            f"male-CNS / BANC** (each votes with its bodyId majority after "
            f"dropping unknown/unclear), shaded by synapse strength; "
            f"**{nt_outlined} cells are outlined** because exactly two datasets "
            f"agree, and **grey** marks the rest (three different known calls, "
            f"or unknown). The ramps are the user's saved UI colormaps "
            f"(glutamate `#8accff` → `#32d262`, acetylcholine `#ffe229` → "
            f"`#ff5005`; no agreement's own standalone grey bar, both endpoints "
            f"`#4c4848`), and the page keeps the "
            f"storage key those settings were saved under, so the saved "
            f"scale/ranges/metric reload in the browser. Tally: "
            + ", ".join(f"{k} {v}" for k, v in sorted(nt_tally.items())) + ".")
    record_md += [
        "",
        "**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 "
        "PYTHONPATH=\"$DROOT/src:$DROOT:$DROOT/vispath-subproject/src\" "
        "<env py> analysis/66_clock_conservation_heatmap.py`.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md)
    log(f"[66] record: {record}")
    log("[66] ALL GATES GREEN")


if __name__ == "__main__":
    main()
