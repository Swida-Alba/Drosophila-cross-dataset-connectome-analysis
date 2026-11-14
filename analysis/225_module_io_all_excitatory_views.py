#!/usr/bin/env python
"""225 — views of the per-module all-excitatory I/O share (`208`).

Question
    The `208` table gives one all-excitatory share per module and direction.
    How can those proportions be read at a glance by module, input and
    output, without losing the zero-vs-empty distinction?

Inputs
    data/clock-paths-32types/module-summary/all-excitatory-proportions/
      tables/module_io_all_excitatory_proportions.csv
      tables/module_io_all_excitatory_proportions_summary.csv
      README.md

Outputs
    data/clock-paths-32types/module-summary/all-excitatory-proportions/
      figures/module_io_all_excitatory_proportions.{png,svg}
      figures/module_io_all_excitatory_proportions_heatmap.html
      README.md (Figures section)
      manifest.json (figures block)
    records/<date>_type_mapper-module-io-all-excitatory-views/
      record.md, run_manifest.json, provenance.json

Views
    * A PPT-safe two-panel bar figure (PNG + editable SVG): input and output
      separately, one bar per module with shared paths, bar = all-excitatory
      / exact shared paths; zero-shared modules are marked at zero; empty
      modules are listed below each panel; each panel is sorted by its own
      share, descending.
    * A `207`-style vispath heatmap page: modules × input/output, values are
      the all-excitatory share (%); zero is shown and empty cells are blank;
      labels visible; the backend's scale controls are kept.
    Both views omit `sensory_ascending` (its AN replacement overlaps it) and
    merge every `secretory_*` row into one `secretory` row; the `208` table
    keeps the individual rows.

Rule
    This is a display pass over `208`; no path is recounted and no gate is
    changed. "All-excitatory" is the all-ACh path rule, full paths before
    clock-boundary truncation and the ACh-output filter. DN is pooled from
    seven descending families; AN is the ascending lane and overlaps
    `sensory_ascending`, so the all row is not a disjoint partition.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import textwrap
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisConnMatInteractive  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = ROOT / "data" / "clock-paths-32types" / "module-summary" \
    / "all-excitatory-proportions"
TABLES = OUT / "tables"
FIGS = OUT / "figures"
TABLE = TABLES / "module_io_all_excitatory_proportions.csv"
SUMMARY = TABLES / "module_io_all_excitatory_proportions_summary.csv"
COLOR = {"input": "#5096e6", "output": "#b43030"}
COLOR_HEAT = "#5096e6"
XMAX = {"input": 40.0, "output": 11.0}
# AN is the ascending lane and overlaps the census sensory_ascending module;
# the input-side sensory_ascending row is omitted from the views by user request.
EXCLUDE = {"sensory_ascending"}
# 208 drops hop 0 (the module source) on the input side; the solid input bar
# follows that rule and the hatched overlay includes the source transmitter.
RECORD_TOPIC = "type_mapper-module-io-all-excitatory-views"


def log(*a):
    print("[225]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[225] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _mpl():
    plt.rcParams.update({
        "font.family": "Arial",
        "font.size": 8.5,
        "axes.titlesize": 10,
        "axes.labelsize": 8.0,
        "xtick.labelsize": 7.4,
        "ytick.labelsize": 7.6,
        "legend.fontsize": 7.2,
        "axes.linewidth": 0.7,
        "axes.edgecolor": "#333333",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "hatch.linewidth": 0.8,
    })


def _despine(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _save(fig, name):
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / f"{name}.png", dpi=300, bbox_inches="tight",
                transparent=False)
    fig.savefig(FIGS / f"{name}.svg", bbox_inches="tight",
                transparent=False)
    plt.close(fig)


def load():
    if not TABLE.is_file() or not SUMMARY.is_file():
        fail(f"missing 208 tables under {TABLES}")
    t = pd.read_csv(TABLE, dtype={"module": str, "module_label": str})
    summary = pd.read_csv(SUMMARY).set_index("direction")
    for col in ("proportion", "percent"):
        t[col] = pd.to_numeric(t[col], errors="coerce")
    for col in ("restrictive_proportion", "restrictive_percent",
                "restrictive_all_excitatory_paths"):
        if col not in t:
            fail(f"208 table lacks {col}; re-run 208")
        t[col] = pd.to_numeric(t[col], errors="coerce")
    return t, summary


def merge_secretory(t: pd.DataFrame) -> pd.DataFrame:
    """Collapse every secretory_* row into one secretory module per direction."""
    out = []
    for direction in ("input", "output"):
        d = t[t.direction == direction]
        sec = d[d.module.str.startswith("secretory_")]
        rest = d[~d.module.str.startswith("secretory_")]
        if len(sec):
            row = sec.iloc[0].copy()
            row["module"] = "secretory"
            row["module_label"] = "secretory"
            for col in ("total_shared_paths", "ilpn_module_paths_excluded",
                        "denominator_shared_paths", "all_excitatory_paths",
                        "FAFB_paths", "MCNS_paths", "BANC_paths"):
                row[col] = pd.to_numeric(sec[col], errors="coerce").sum()
            den = float(row["denominator_shared_paths"])
            num = float(row["all_excitatory_paths"])
            row["proportion"] = (num / den) if den else np.nan
            row["percent"] = row["proportion"] * 100 if den else np.nan
            row["module_status"] = "shared" if den else "empty"
            row["empty_reason"] = (None if den else "all secretory_* input rows empty")
            row["dataset_presence"] = "merged secretory_*"
            out.append(pd.concat([rest, pd.DataFrame([row])], ignore_index=True))
        else:
            out.append(rest)
    return pd.concat(out, ignore_index=True)


def modules_all(t):
    """All modules in the input table order, retaining a useful family order."""
    return [m for m in dict.fromkeys(t.module.tolist())
            if m not in EXCLUDE]


def ordered_modules(t):
    """Modules by their best-direction share, empty rows last (heatmap order)."""
    mods = modules_all(t)
    score = {}
    for m in mods:
        v = pd.to_numeric(t.loc[t.module == m, "proportion"], errors="coerce")
        score[m] = float(v.max()) if v.notna().any() else np.nan
    finite = sorted([m for m in mods if pd.notna(score[m])],
                    key=lambda m: score[m], reverse=True)
    empty = [m for m in mods if pd.isna(score[m])]
    return finite + empty


def module_label(t, module):
    r = t[t.module == module]
    if len(r):
        return str(r.module_label.iloc[0])
    return module


def _empty_lists(t, direction):
    d = t[t.direction == direction]
    empty = d[d.module_status == "empty"]
    shared = d[d.module_status == "shared"]
    zero = shared[(shared.proportion == 0)
                  & (~shared.module.isin(EXCLUDE))]
    if direction == "input":
        no_row = [module_label(t, m) for m in modules_all(t)
                  if m not in set(t[t.direction == "output"].module)]
    else:
        no_row = []
    return ([str(x) for x in empty.module_label],
            [str(x) for x in zero.module_label], no_row)



def _materialize_hatch(path: Path, color="#1a1a1a", width=0.8,
                       spacing=6.0, legend_spacing=3.0):
    """Replace SVG pattern hatches with explicit 45-degree line segments.

    PowerPoint drops SVG <pattern> fills when an SVG is converted to editable
    shapes. Each pattern-filled rectangle (bars and legend swatch) is replaced
    by a solid-border rectangle plus explicit lines, pre-clipped to the
    rectangle so neither a pattern nor a hatch clipPath is needed.
    """
    import re

    from lxml import etree
    svg = "http://www.w3.org/2000/svg"
    tree = etree.parse(str(path), etree.XMLParser(remove_blank_text=False))
    root = tree.getroot()
    num = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")
    replaced = 0
    for el in list(root.iter(f"{{{svg}}}path")):
        style = el.get("style", "")
        if not re.search(r"fill:\s*url\(#", style):
            continue
        vals = [float(x) for x in num.findall(el.get("d", ""))]
        if len(vals) < 8:
            continue
        xs, ys = vals[0::2], vals[1::2]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0:
            el.getparent().remove(el)
            continue
        parent = el.getparent()
        idx = parent.index(el)
        grp = etree.Element(f"{{{svg}}}g")
        border = etree.SubElement(grp, f"{{{svg}}}rect")
        border.set("x", f"{x0:.6f}")
        border.set("y", f"{y0:.6f}")
        border.set("width", f"{w:.6f}")
        border.set("height", f"{h:.6f}")
        border.set("fill", "none")
        border.set("stroke", color)
        border.set("stroke-width", f"{width:g}")
        lines = etree.SubElement(grp, f"{{{svg}}}g")
        lines.set("style", f"stroke: {color}; stroke-width: {width:g}; "
                           "stroke-linecap: butt; fill: none")
        step = legend_spacing if h < 15 else spacing
        k = -h
        while k <= w:
            t0 = max(0.0, -k / h)
            t1 = min(1.0, (w - k) / h)
            if t0 < t1:
                line = etree.SubElement(lines, f"{{{svg}}}line")
                line.set("x1", f"{x0 + k + t0 * h:.6f}")
                line.set("y1", f"{y1 - t0 * h:.6f}")
                line.set("x2", f"{x0 + k + t1 * h:.6f}")
                line.set("y2", f"{y1 - t1 * h:.6f}")
            k += step
        parent.insert(idx, grp)
        parent.remove(el)
        replaced += 1
    for pat in list(root.iter(f"{{{svg}}}pattern")):
        pat.getparent().remove(pat)
    tree.write(str(path), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)
    text = path.read_text(encoding="utf-8")
    if "fill: url(#" in text or "<pattern" in text:
        fail(f"{path.name}: hatch pattern not fully materialized")
    log(f"materialized {replaced} hatches in {path.name}")


def _group_axis_ticks(path: Path):
    """Put each axis spine and its tick marks in one group.

    Matplotlib emits the spine and every tick as unrelated siblings. Wrapping
    the spine and the tick-mark groups in `x_axis_ticks_<n>` /
    `y_axis_ticks_<n>` lets an Illustrator/PowerPoint user move or restyle an
    axis without leaving its ticks behind. Tick labels stay in their own
    `text_*` groups, outside the wrapper. Also verifies that the tick bars are
    the doubled 7 pt length set in `static_figure`.
    """
    import re

    from lxml import etree
    svg = "http://www.w3.org/2000/svg"
    num = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")
    tree = etree.parse(str(path), etree.XMLParser(remove_blank_text=False))
    root = tree.getroot()
    axes = [g for g in root.iter(f"{{{svg}}}g")
            if (g.get("id") or "").startswith("axes_")]
    if not axes:
        fail(f"{path.name}: no axes groups")
    lengths = []
    tick_groups = 0
    for n, axg in enumerate(axes, 1):
        axis_groups = {}
        for g in list(axg):
            gid = g.get("id") or ""
            if not gid.startswith("matplotlib.axis_"):
                continue
            kids = [c.get("id") or "" for c in g.iter()
                    if (c.get("id") or "").startswith(("xtick_", "ytick_"))]
            key = ("x" if any(k.startswith("xtick_") for k in kids)
                   else "y" if any(k.startswith("ytick_") for k in kids)
                   else None)
            if key:
                axis_groups[key] = g
        if set(axis_groups) != {"x", "y"}:
            fail(f"{path.name}: axes_{n} lacks an x/y axis group")
        spines = []
        for g in list(axg):
            p = g.find(f"{{{svg}}}path")
            if p is None:
                continue
            style = p.get("style", "")
            if "fill: none" not in style or "#333333" not in style:
                continue
            vals = [float(x) for x in num.findall(p.get("d", ""))]
            if len(vals) != 4:
                continue
            x1, y1, x2, y2 = vals
            if abs(x1 - x2) < 0.01 and abs(y1 - y2) > 1.0:
                spines.append(("y", g))
            elif abs(y1 - y2) < 0.01 and abs(x1 - x2) > 1.0:
                spines.append(("x", g))
        if {k for k, _ in spines} != {"x", "y"}:
            fail(f"{path.name}: axes_{n} spines = {[k for k, _ in spines]}")
        marks = {"x": [], "y": []}
        for g in axg.iter(f"{{{svg}}}g"):
            gid = g.get("id") or ""
            if not gid.startswith(("xtick_", "ytick_")):
                continue
            key = "x" if gid.startswith("xtick_") else "y"
            for child in list(g):
                if (child.get("id") or "").startswith("line2d_"):
                    marks[key].append(child)
        if not marks["x"] or not marks["y"]:
            fail(f"{path.name}: axes_{n} tick marks = "
                 f"{ {k: len(v) for k, v in marks.items()} }")
        for key in ("x", "y"):
            spine = next(g for k, g in spines if k == key)
            idx = axg.index(spine)
            wrap = etree.Element(f"{{{svg}}}g")
            wrap.set("id", f"{key}_axis_ticks_{n}")
            axg.insert(idx, wrap)
            wrap.append(spine)
            for mark in marks[key]:
                wrap.append(mark)
            if any(el.tag == f"{{{svg}}}text" for el in wrap.iter()):
                fail(f"{path.name}: {key}_axis_ticks_{n} contains a label")
            tick_groups += len(marks[key])
            for mark in marks[key]:
                for p in mark.iter(f"{{{svg}}}path"):
                    vals = [float(x) for x in num.findall(p.get("d", ""))]
                    if len(vals) != 4:
                        continue
                    x1, y1, x2, y2 = vals
                    lengths.append(abs(y2 - y1) or abs(x2 - x1))
    if not lengths or min(lengths) < 6.5:
        fail(f"{path.name}: tick bars are not doubled ({lengths[:4]})")
    if tick_groups < 8:
        fail(f"{path.name}: only {tick_groups} tick groups found")
    ids = [g.get("id") for g in root.iter(f"{{{svg}}}g") if g.get("id")]
    if len(ids) != len(set(ids)):
        fail(f"{path.name}: duplicate group ids")
    tree.write(str(path), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)
    log(f"grouped axes with ticks in {path.name} "
        f"({tick_groups} tick groups; shared tick defs at "
        f"{min(lengths):g} pt)")


def static_figure(t, annotate=True,
                  name="module_io_all_excitatory_proportions",
                  vertical=False):
    _mpl()
    if vertical:
        # Keep each panel's plot rectangle at the horizontal layout's size:
        # 13.2 in * (0.985 - 0.17) / (2 + 0.48) = 4.339 in wide, and
        # 8.1 in * (0.84 - 0.10) = 5.994 in tall.
        ax_w = 13.2 * (0.985 - 0.17) / (2 + 0.48)
        fig_w = ax_w / (0.985 - 0.17)
        fig, axes = plt.subplots(
            2, 1, figsize=(fig_w, 14.16),
            gridspec_kw={"height_ratios": [1, 1], "hspace": 0.13})
    else:
        fig, axes = plt.subplots(
            1, 2, figsize=(13.2, 8.1),
            gridspec_kw={"width_ratios": [1, 1], "wspace": 0.48})
    for ax, direction in zip(axes, ("input", "output")):
        d = t[(t.direction == direction)
              & (t.module_status == "shared")
              & (~t.module.isin(EXCLUDE))].copy()
        d = d.sort_values(["proportion", "denominator_shared_paths"],
                          ascending=[False, False]).reset_index(drop=True)
        y = np.arange(len(d))
        vals = d.proportion.to_numpy(float) * 100.0
        svals = d.restrictive_proportion.to_numpy(float) * 100.0
        ax.barh(y, vals, height=0.70, color=COLOR[direction], zorder=2)
        ax.barh(y, svals, height=0.70, facecolor="none",
                edgecolor="#1A1A1A", hatch="//", linewidth=0.8,
                zorder=3)
        for i, r in enumerate(d.itertuples()):
            if r.proportion > 0:
                if annotate:
                    text = (f"{r.proportion*100:.1f}%  "
                            f"({int(r.all_excitatory_paths):,}/"
                            f"{int(r.denominator_shared_paths):,})")
                    if abs(r.restrictive_proportion - r.proportion) > 1e-12:
                        text += (f"\nstrict {r.restrictive_percent:.1f}%  "
                                 f"({int(r.restrictive_all_excitatory_paths):,}/"
                                 f"{int(r.denominator_shared_paths):,})")
                    ax.text(vals[i] + 0.45, i, text, va="center", ha="left",
                            fontsize=6.3, color="#222222", linespacing=0.95)
            else:
                ax.plot(0, i, marker="|", ms=7, mew=1.2,
                        color="#777777", zorder=3)
                if annotate:
                    ax.text(0.45, i,
                            f"0  (0/{int(r.denominator_shared_paths):,})",
                            va="center", ha="left", fontsize=6.5,
                            color="#555555")
        ax.set_yticks(y)
        ax.set_yticklabels(d.module_label.tolist(), fontsize=7.8)
        ax.set_ylim(len(d) - 0.5, -0.5)
        ax.set_xlim(0, XMAX[direction])
        if vertical:
            ax.set_xticks(np.arange(0.0, XMAX[direction] + 0.01,
                                    10.0 if direction == "input" else 5.0))
            ax.set_xlabel("All-excitatory share (%)", fontsize=8.2)
            ax.tick_params(axis="both", which="major", length=7.0, width=0.7)
        else:
            ax.set_xlabel("share of exact FAFB+MCNS shared 1% paths (%)",
                          fontsize=7.8)
        ax.set_title(direction, fontsize=10.2)
        ax.grid(False)
        _despine(ax)
        empty, zero, no_row = _empty_lists(t, direction)
        lines = []
        if direction == "input":
            lines.append("solid bar excludes the module-source hop; "
                         "hatched includes its transmitter")
            if (t.module == "visual").any():
                lines.append("visual = photo+OCG 3% lane "
                             "(separate gate; input only)")
        else:
            lines.append("hatched requires an ACh clock source "
                         "(non-ACh clock types excluded)")
        if empty:
            lines.append("empty (no exact F/M shared path): "
                         + textwrap.fill(", ".join(empty), width=76))
        if no_row:
            lines.append("no output module row: "
                         + textwrap.fill(", ".join(no_row), width=76))
        if zero:
            lines.append("zero bar = exact shared paths exist, "
                         "none all-excitatory: " + ", ".join(zero))
        footer = "\n".join(lines)
        if annotate and footer:
            ax.text(0, -0.155, footer, transform=ax.transAxes,
                    ha="left", va="top", fontsize=6.0, color="#555555",
                    linespacing=1.25)
    if not vertical:
        fig.suptitle(
            "Module-level share of all-excitatory FAFB+MCNS shared 1% I/O "
            "paths\nsolid = all-excitatory paths / exact shared paths; "
            "hatched = restrictive all-excitatory",
            fontsize=10.8, y=0.985)
    handles = [
        Patch(facecolor="#9A9A9A", edgecolor="none",
              label="permissive (solid bar)"),
        Patch(facecolor="none", edgecolor="#1A1A1A", hatch="////",
              linewidth=0.8,
              label="restrictive (source / clock transmitter included)"),
    ]
    fig.legend(handles=handles, loc="upper center",
               bbox_to_anchor=(0.5, 0.998 if vertical else 0.905),
               ncol=2, frameon=False,
               fontsize=6.8, handlelength=3.5, handleheight=1.8)
    if annotate:
        fig.text(
            0.5, 0.008,
            "Counts are full paths before clock-boundary truncation and the "
            "ACh-output filter. DN is pooled from seven descending families; "
            "AN is the ascending lane and overlaps sensory_ascending, so the "
            "all row is not a disjoint partition. Hatched input includes the "
            "module-source hop; hatched output requires an ACh clock source, "
            "so non-ACh clock types fail. Empty/no-row status is explained "
            "per volume in the 208 README. Source: 208.",
            ha="center", va="bottom", fontsize=6.0, color="#444444",
            wrap=True)
    if vertical:
        fig.subplots_adjust(left=0.17, right=0.985, top=0.944, bottom=0.042)
    else:
        fig.subplots_adjust(left=0.17, right=0.985, top=0.84,
                            bottom=0.22 if annotate else 0.10)
    _save(fig, name)
    _materialize_hatch(FIGS / f"{name}.svg")
    if vertical:
        _group_axis_ticks(FIGS / f"{name}.svg")


def heatmap_matrix(t, summary):
    order = ordered_modules(t)
    mat = pd.DataFrame(index=order, columns=["input", "output"], dtype=float)
    for direction in ("input", "output"):
        d = t[t.direction == direction].set_index("module")
        for m in order:
            if m in d.index:
                v = d.loc[m, "proportion"]
                mat.loc[m, direction] = (float(v) * 100.0
                                         if pd.notna(v) else np.nan)
    mat.index = [module_label(t, m) for m in order]
    return mat


def heatmap_page(t, summary):
    mat = heatmap_matrix(t, summary)
    FIGS.mkdir(parents=True, exist_ok=True)
    page = FIGS / "module_io_all_excitatory_proportions_heatmap.html"
    VisConnMatInteractive(
        mat,
        filename=str(page),
        title="All-excitatory share of module I/O paths — FAFB+MCNS shared 1%",
        showfig=False,
        matrices_dict=None,
        metric_name="all-excitatory share (%)",
        inline_plotly=True,
        fontsize=11,
        init_width=900,
        init_height=1050,
        margin_left=220,
        margin_bottom=90,
        color_scale=[[0, "#ffffff"], [1, COLOR_HEAT]],
        init_clustered=False,
        cell_value_decimals=2,
        cell_value_ignore="",
        cell_value_integers_bare=False,
    )
    if not (page.is_file() and page.stat().st_size > 20_000):
        fail(f"heatmap page not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    html = html.replace("let showLabels = !true;", "let showLabels = true;", 1)
    html = html.replace("let showLabels = !false;", "let showLabels = true;")
    html = html.replace("🏷️ Show Labels", "🏷️ Hide Labels", 1)
    html = html.replace("<b>Source</b>", "<b>Module</b>")
    html = html.replace("<b>Target</b>", "<b>Direction</b>")
    page.write_text(html, encoding="utf-8")
    for needle in ("all-excitatory share (%)", "let showLabels = true;",
                   "function formatColorbarValue(value, ratioMetric)",
                   "tickvals: colorTicks.map(v => scaleValue(v, currentScale))"):
        if needle not in html:
            fail(f"heatmap page lacks {needle!r}")
    log(f"heatmap: {page.name} ({mat.shape[0]} rows / {mat.shape[1]} cols)")
    return page


def update_readme(page_bar, page_heat, summary):
    path = OUT / "README.md"
    text = path.read_text(encoding="utf-8")
    begin = "<!-- 225-figures:begin -->"
    end = "<!-- 225-figures:end -->"
    block = f"""## Figures

`figures/{page_bar.name}` + `figures/{page_bar.with_suffix('.svg').name}` —
PPT-safe PNG + SVG (Arial text stays editable on white). Two panels
(input, output); solid bars are `all_excitatory_paths /
denominator_shared_paths`, annotated with the counts; the hatched overlay is
the **restrictive** all-excitatory share: input includes the module-source
hop's transmitter, output requires an ACh clock source (non-ACh clock types
excluded). Rows where the two differ carry a second `strict` line; rows where
they agree are fully hatched. Zero-shared modules are marked at zero; empty
modules are listed below each panel. Each panel is sorted by its own share,
descending; the heatmap's rows keep the best-direction order. Input solid bars
exclude the first (module-source) hop because that source is not ACh —
peptidergic (GABA/5-HT), FB (Glu/GABA/mixed), EB (GABA), OANs (OA), DANs (DA),
5-HT (5-HT); the hatched overlay includes it. No asterisk tag is used because
the permissive and restrictive series are already separated by solid vs
hatch. AN, DNs and HRNs/TRNs have ACh sources, so their excluded hop is a
no-op. The input panel also carries **visual (3%)**, the photo+OCG lane's
exact FAFB+MCNS shared paths (**211/2,747 = 7.68 %** permissive;
**23/2,747 = 0.84 %** restrictive). It is a separate **3 % gate**, input
only, and is not part of the 1 % module totals. Totals: input
**12.99 % → 6.91 %** (3,790 → 2,017 of 29,170); output **7.10 % → 1.73 %**
(8,002 → 1,948 of 112,641). The SVG hatch is **PPT-safe**:
it is materialized as explicit 45° `<line>` elements with a solid 0.8 border,
with no `<pattern>` fills or hatch clipPath, so PowerPoint keeps it on
convert-to-editable (the same approach as `234`). A **no-annotation copy**
stacks the two axes vertically while keeping each panel's original
**4.34 x 5.99 in** plot rectangle, drops the main title, doubles the tick bars
and groups each axis spine with its tick marks in the SVG (labels stay in
their own `text_*` groups, outside the axis group), and
simplifies the x axis to 0/10/20/30/40 and 0/5/10 with the label
`All-excitatory share (%)`; bar values and footnotes stay omitted:
`figures/module_io_all_excitatory_proportions_no_annotation.{{png,svg}}`.

`figures/{page_heat.name}` — `207`-style vispath heatmap: modules × direction,
value = the permissive all-excitatory share (%); zero cells show `0.00`,
empty/absent cells are blank; `Show Values` can be toggled; labels visible;
the backend's scale controls are kept. Clustering falls back to the chosen
module order because empty cells are non-finite. `sensory_ascending` is
omitted from both views because AN overlaps it; the `208` table keeps its
input 0/61. All `secretory_*`
rows are merged into one `secretory` row per direction: output **17 / 1,272 =
1.34 %** (CAPA 0 + DILP 0 + Hugin 17), input empty; the `208` table keeps the
individual rows. EB and FB were
input-only until `226` asked the clock -> EB/FB direction (1 %, FAFB+male-CNS
pathfinding, BANC hop support), so both now carry output rows: **EB 0.54 %**
(7/1,303) and **FB 5.66 %** (1,093/19,296) — small but non-zero, and not to be
read as zero or empty.

Both views read `tables/module_io_all_excitatory_proportions.csv`; counts are
full paths before the clock-boundary and ACh-output filters. The heatmap keeps
the permissive measure; only the bar figure carries the restrictive overlay.
All **38** rows pass the raw-path audit in the `208` README
(`tables/module_io_all_excitatory_audit.csv`); direct source/target paths
count under vacuous all-excitatory semantics.
Script `analysis/225_module_io_all_excitatory_views.py`; record
`records/{datetime.now():%Y-%m-%d}_{RECORD_TOPIC}/`."""
    block = f"{begin}\n{block}\n{end}"
    if begin in text and end in text:
        text = re.sub(re.escape(begin) + r".*?" + re.escape(end), block,
                      text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    path.write_text(text, encoding="utf-8")


def update_manifest(page_bar, page_heat, no_annotation=False):
    path = OUT / "manifest.json"
    man = json.loads(path.read_text(encoding="utf-8"))
    man["figures"] = {
        "bar_png": f"figures/{page_bar.name}",
        "bar_svg": "figures/module_io_all_excitatory_proportions.svg",
        "heatmap": f"figures/{page_heat.name}",
        "views_script": "analysis/225_module_io_all_excitatory_views.py",
        "views_record": f"records/{datetime.now():%Y-%m-%d}_{RECORD_TOPIC}/",
        "bar_rule": "two panels (input, output); solid = all_excitatory_paths / "
                    "denominator_shared_paths; hatched = restrictive "
                    "all-excitatory (input includes the module-source hop; "
                    "output requires an ACh clock source); zero and empty "
                    "are distinct; each panel sorted by its own permissive "
                    "share, descending; no asterisk tag (solid vs hatch "
                    "already separates the series)",
        "bar_formats": "PNG + PPT-safe SVG (editable Arial text, white "
                       "background); hatch materialized as explicit 45° lines "
                       "with a solid 0.8 border, no pattern/clip dependency",
        "heatmap_rule": "module × direction, value = all-excitatory share (%); "
                        "zero shown, empty blank",
    }
    if no_annotation:
        man["figures"]["bar_no_annotation_png"] = (
            "figures/module_io_all_excitatory_proportions_no_annotation.png")
        man["figures"]["bar_no_annotation_svg"] = (
            "figures/module_io_all_excitatory_proportions_no_annotation.svg")
    path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--skip-heatmap", action="store_true")
    ap.add_argument("--no-annotation", action="store_true")
    ap.add_argument("--no-annotation-only", action="store_true",
                    help="re-render only the vertical no-annotation variant")
    args = ap.parse_args()
    log("start; reading 208 tables")
    t, summary = load()
    t = merge_secretory(t)
    if not args.no_annotation_only:
        static_figure(t)
    no_annotation = args.no_annotation or args.no_annotation_only
    if no_annotation:
        static_figure(
            t, annotate=False, vertical=True,
            name="module_io_all_excitatory_proportions_no_annotation")
    bar_page = FIGS / "module_io_all_excitatory_proportions.png"
    heat_page = FIGS / "module_io_all_excitatory_proportions_heatmap.html"
    if not args.skip_heatmap:
        heatmap_page(t, summary)
    else:
        log("heatmap skipped")
    update_readme(bar_page, heat_page if not args.skip_heatmap else
                  Path("module_io_all_excitatory_proportions_heatmap.html"),
                  summary)
    update_manifest(bar_page, heat_page, no_annotation)
    log("figures written")

    record = be.new_record(RECORD_TOPIC)
    be.preserve_prior_manifest(record)
    be.write_provenance(record)
    prov = be.provenance()
    inputs = [TABLE, SUMMARY, OUT / "README.md"]
    outputs = [bar_page, bar_page.with_suffix(".svg")]
    if no_annotation:
        outputs += [FIGS / "module_io_all_excitatory_proportions_no_annotation.png",
                    FIGS / "module_io_all_excitatory_proportions_no_annotation.svg"]
    if not args.skip_heatmap:
        outputs.append(heat_page)
    outputs += [OUT / "README.md", OUT / "manifest.json"]
    run_manifest = {
        "stamp": args.stamp,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "views of the per-module all-excitatory I/O share (208)",
        "unit": "full FAFB+MCNS shared 1% paths before clock-boundary and "
                "ACh-output filters",
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size} for p in inputs],
        "outputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in outputs],
        "provenance": prov,
        "totals": json.loads(summary.reset_index().to_json(orient="records")),
    }
    (record / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    def _tot(d):
        r = summary.loc[d]
        return (f"**{int(r.all_excitatory_paths):,} / "
                f"{int(r.denominator_shared_paths):,} = {r.percent:.2f} %**")

    def _top(direction, n):
        sub = t[(t.direction == direction)
                & (t.module_status == "shared")].nlargest(n, "percent")
        return ", ".join(
            f"{r.module_label} **{r.percent:.2f} %** "
            f"({int(r.all_excitatory_paths):,}/{int(r.denominator_shared_paths):,})"
            for r in sub.itertuples())

    _p_in, _p_out, _p_all = _tot("input"), _tot("output"), _tot("all")
    def _rtot(d):
        r = summary.loc[d]
        return (f"**{int(r.restrictive_all_excitatory_paths):,} / "
                f"{int(r.denominator_shared_paths):,} = "
                f"{r.restrictive_percent:.2f} %**")
    _r_in, _r_out, _r_all = _rtot("input"), _rtot("output"), _rtot("all")
    _top_in, _top_out = _top("input", 5), _top("output", 6)
    rec = [
        f"# 225 — module all-excitatory I/O views  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** How can the per-module all-excitatory shares of `208` "
        "be read by module, input and output without losing the zero-vs-empty "
        "distinction?",
        "",
        "**Method.** Display pass over `208`: two bar panels (input and output; "
        "PNG + PPT-safe editable SVG; solid bar = all-excitatory / exact "
        "shared paths; hatched overlay = restrictive all-excitatory "
        "(input includes the module-source hop; output requires an ACh clock "
        "source, so non-ACh clock types fail); zero and empty kept distinct; "
        "each panel sorted by its own permissive share, descending; no "
        "asterisk tag because solid and hatch already separate the series) "
        "and a `207`-style "
        "vispath "
        "heatmap (modules × direction; value = all-excitatory share (%); "
        "zero shown; empty blank). No path is recounted.",
        "",
        "**Result.** Permissive: input " + _p_in + "; output " + _p_out
        + "; all " + _p_all + ". Restrictive overlay: input " + _r_in
        + "; output " + _r_out + "; all " + _r_all
        + ". Visual (photo+OCG 3%, input only): **211 / 2,747 = 7.68 %** "
        "permissive, **23 / 2,747 = 0.84 %** restrictive; separate 3% gate, "
        "excluded from module totals. Top input modules: " + _top_in
        + ". Top output: " + _top_out + ".",
        "",
        "**Figures.** `figures/module_io_all_excitatory_proportions.png` "
        "and `.svg` (PPT-safe, editable Arial text on white); "
        "`figures/module_io_all_excitatory_proportions_heatmap.html`."
        + (" No-annotation copy: "
           "`figures/module_io_all_excitatory_proportions_no_annotation.png` "
           "and `.svg` (vertical two-axis layout keeping each panel's original "
           "4.34 x 5.99 in plot rectangle, main title removed; each "
           "axis spine and its tick marks in one SVG group (tick labels stay "
           "outside it), with the tick bars doubled to 7 pt; x axis reduced "
           "to 0/10/20/30/40 "
           "and 0/5/10 with the label `All-excitatory share (%)`; bar values "
           "and footnotes removed)." if no_annotation else ""),
        "",
        "**Caveats.** Counts are full paths before clock-boundary "
        "truncation and the ACh-output filter. DN is pooled from seven "
        "descending families; AN is the ascending lane and overlaps "
        "sensory_ascending, so the all row is not a disjoint partition. "
        "Empty means no exact FAFB+MCNS shared path, not no paths anywhere; "
        "per-volume reasons are in the `208` README. The heatmap page's "
        "clustering falls back to the chosen module order because empty "
        "cells are non-finite; zero cells show 0.00 and empty cells blank. "
        "The solid input bar excludes the first (module-source) hop because "
        "that source is not ACh: peptidergic (GABA/5-HT), FB (Glu/GABA/"
        "mixed), EB (GABA), OANs (OA), DANs (DA), 5-HT (5-HT); AN, DNs and "
        "HRNs/TRNs have ACh sources, so the exclusion is a no-op there. "
        "No asterisk tag is used: the solid and hatched series already "
        "separate permissive and restrictive. "
        "The hatched overlay is the restrictive test: input includes that "
        "source hop (peptidergic/OANs/EB/DANs/5-HT fall to 0; FB keeps the "
        "ACh-source subset); output requires the clock source in 203's ACh "
        "clock set, so non-ACh clock types are excluded. "
        "sensory_ascending is omitted from the views because AN overlaps it; "
        "all `secretory_*` rows are merged into one `secretory` row in the "
        "views (output 17/1,272 = 1.34 %; input empty; the `208` table keeps "
        "the individual rows). "
        "EB and FB now carry output rows in the updated `208` table: "
        "EB 7/1,303 = 0.54 %, FB 1,093/19,296 = 5.66 % (the `226` lane); "
        "they are no longer input-only. The 2026-11-07 audit (208 README) "
        "passes 38/38 rows and restores direct source/target paths under "
        "vacuous all-excitatory semantics; AN/DN/HRNs permissive and strict "
        "numerators are identical (213/374/1,402). The SVG hatch is "
        "materialized as explicit 45° lines with a solid 0.8 border; no "
        "`<pattern>` fills or hatch clipPath remain, so PowerPoint keeps it "
        "on convert-to-editable (the `234` approach).",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/225_module_io_all_excitatory_views.py`; source `208`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()
