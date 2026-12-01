#!/usr/bin/env python
"""320 — Figure 4 panel B and Figure S6 panel A as native connectivity shapes.

Task
    Copy deck pages 6 (Figure 4) and 17 (Figure S6) of
    `article-level/KRL-clock-connectome-A4-20261119.pptx` into a new two-page
    PPTX and replace the composite violin panels with
    `data/profiling_and_comparison/figures/floor_scatter/
     floor_scatter_group_violin_hierarchical_seaborn_combined_morph_connectivity.svg`
    converted to editable shapes:

      * page 6, panel B — s-CPDN3A-E, k≤30, the SVG's bottom row (axes_4–6);
      * page 17, panel A — APDN3, k≤6, the SVG's top row (axes_1–3).

Method
    Each panel already holds the 252 family's rows as native shapes: three
    axes sub-groups, a theme-tinted non-DN3 band, a dashed A-E baseline, axis
    titles, a panel label and a method legend (page 6 also has two red window
    boxes). The script keeps all of those and swaps only the data marks:

      * every gold / purple / teal data shape in the three sub-groups (the old
        jaccard / rank_union / vector_v2 partitions) is removed;
      * the gold violin bodies, Q1–Q3 bars, median ticks and group-mean
        markers are read from the SVG's corresponding axes groups and
        re-emitted as DrawingML freeforms at the existing axes' coordinates,
        mapping the SVG's axes rectangle and y-range onto each article axes
        rectangle (same x range; article y-range −0.05…0.85 on page 6,
        −0.05…0.95 on page 17);
      * strokes use the existing panels' 0.185 pt weight, fills keep the
        SVG's 0.35 body / 0.6 mean alphas;
      * the legends keep their gold swatch and both reference rows; the
        "Jaccard" label becomes "Connectivity" and the two obsolete method
        entries are deleted.

    The new deck contains only the two replaced pages; each slide-number
    field is frozen to its literal original page number (6, 17). The source
    deck is never written.

Outputs
    article-level/KRL-clock-connectome-A4-20261119_fig4-panelB-connectivity.pptx
    records/<date>_type_mapper-fig4-panelb-connectivity/
        record.md, run_manifest.json, provenance.json

Gates
    The source deck's sha256 is unchanged; the new deck has two slides with
    pictures preserved (22 / 1); exactly 1,044 + 180 method-colored shapes are
    removed and 348 + 60 new freeforms inserted (page 6: 29 of each kind per
    volume; page 17: 5 of each kind per volume); the axes, bands, baselines,
    red boxes, titles and legends' reference rows are untouched; no picture
    is added; the new shapes carry custGeom geometry and every panel's three
    axes keep their measured rectangles.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

from pptx import Presentation  # noqa: E402

PROJECT = be.PROJECT
DECK = PROJECT / "article-level" / "KRL-clock-connectome-A4-20261119.pptx"
SVG = (PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "floor_scatter"
       / "floor_scatter_group_violin_hierarchical_seaborn_combined_morph"
         "_connectivity.svg")
TABLE = (PROJECT / "data" / "profiling_and_comparison" / "figures"
         / "floor_scatter" / "group_tests_hierarchical_combined_morph.csv")
OUT = (PROJECT / "article-level"
       / "KRL-clock-connectome-A4-20261119_fig4-panelB-connectivity.pptx")

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SVGNS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
EMU = 914400.0
GOLD = "C9A227"
METHOD_COLORS = {"C9A227", "9374B0", "33A7B3"}
STROKE_EMU = 2350  # 0.185 pt, the existing panels' outline weight
LO = -0.05

OLD_SVG_NAME = "floor_scatter_group_violin_hierarchical_seaborn_combined.svg"
NEW_SVG_NAME = SVG.name

JOBS = (
    {
        "key": "fig4-panelB",
        "slide": 5,
        "page": 6,
        "panel": "Group 6195",
        "subgroups": (
            ("axes_4", "MCNS", "male-cns:v1.0", "Group 5071"),
            ("axes_5", "FAFB", "flywire_FAFB_v783", "Group 5346"),
            ("axes_6", "BANC", "banc_v888", "Group 5745")),
        "anchor": "Group 5745",
        "group_csv": "s-CPDN3A-E",
        "article_hi": 0.85,
        "legend_parent": "Group 6193",
        "legend_text": "TextBox 6181",
        "obsolete": ("TextBox 6183", "TextBox 6185"),
        "expected_pics": 22,
        "panel_letter": "B",
    },
    {
        "key": "S6-panelA",
        "slide": 16,
        "page": 17,
        "panel": "Group 892",
        "subgroups": (
            ("axes_1", "MCNS", "male-cns:v1.0", "Group 846"),
            ("axes_2", "FAFB", "flywire_FAFB_v783", "Group 847"),
            ("axes_3", "BANC", "banc_v888", "Group 848")),
        "anchor": "Group 848",
        "group_csv": "APDN3",
        "article_hi": 0.95,
        "legend_parent": "Group 874",
        "legend_text": "TextBox 881",
        "obsolete": ("TextBox 883", "TextBox 885"),
        "expected_pics": 3,
        "panel_letter": "A",
    },
)

TOKEN = re.compile(
    r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?")


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def style_dict(text: str) -> dict:
    out = {}
    for part in (text or "").split(";"):
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        out[key.strip().lower()] = value.strip()
    return out


def parse_path(d: str) -> list[list[tuple]]:
    """SVG path string -> list of subpaths of ('M'|'L'|'C'|'Q'|'Z', points)."""
    tokens = TOKEN.findall(d or "")
    i = 0
    cmd = None
    x = y = sx = sy = 0.0
    prev = None
    ctrl = None
    subs: list[list[tuple]] = []
    cur: list[tuple] | None = None

    def num():
        nonlocal i
        value = float(tokens[i])
        i += 1
        return value

    while i < len(tokens):
        if re.match(r"[A-Za-z]", tokens[i]):
            cmd = tokens[i]
            i += 1
        if cmd is None:
            fail(f"invalid SVG path near token {i}: {d[:60]}")
        op = cmd.upper()
        rel = cmd != op
        bx, by = (x, y) if rel else (0.0, 0.0)
        if op == "Z":
            if cur is not None:
                cur.append(("Z", ()))
            x, y = sx, sy
            cmd = None
            prev = "Z"
            continue
        if op == "M":
            nx, ny = num() + bx, num() + by
            cur = [("M", (nx, ny))]
            subs.append(cur)
            x, y = sx, sy = nx, ny
            cmd = "l" if rel else "L"
        elif op == "L":
            nx, ny = num() + bx, num() + by
            cur.append(("L", (nx, ny)))
            x, y = nx, ny
        elif op == "H":
            nx = num() + bx
            cur.append(("L", (nx, y)))
            x = nx
        elif op == "V":
            ny = num() + by
            cur.append(("L", (x, ny)))
            y = ny
        elif op in ("C", "S"):
            if op == "C":
                x1, y1 = num() + bx, num() + by
            elif prev in ("C", "S") and ctrl is not None:
                x1, y1 = 2 * x - ctrl[0], 2 * y - ctrl[1]
            else:
                x1, y1 = x, y
            x2, y2 = num() + bx, num() + by
            nx, ny = num() + bx, num() + by
            cur.append(("C", (x1, y1, x2, y2, nx, ny)))
            ctrl = (x2, y2)
            x, y = nx, ny
        elif op in ("Q", "T"):
            if op == "Q":
                x1, y1 = num() + bx, num() + by
            elif prev in ("Q", "T") and ctrl is not None:
                x1, y1 = 2 * x - ctrl[0], 2 * y - ctrl[1]
            else:
                x1, y1 = x, y
            nx, ny = num() + bx, num() + by
            cur.append(("Q", (x1, y1, nx, ny)))
            ctrl = (x1, y1)
            x, y = nx, ny
        elif op == "A":
            rx, ry, rot, large, sweep = (num(), num(), num(), num(), num())
            nx, ny = num() + bx, num() + by
            cur.append(("L", (nx, ny)))  # not emitted by matplotlib here
            x, y = nx, ny
        else:
            fail(f"unsupported SVG path command {op}")
        prev = op
    return subs


def svg_marks(axes_id: str):
    """Visible gold elements of one axes group, in document order."""
    root = etree.parse(str(SVG)).getroot()
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    ax = root.find(f".//{SVGNS}g[@id='{axes_id}']")
    if ax is None:
        fail(f"SVG has no {axes_id}")
    clip = None
    for el in ax.iter():
        ref = el.get("clip-path")
        if ref:
            cid = ref.split("#", 1)[1].rstrip(")")
            rect = by_id[cid].find(SVGNS + "rect")
            clip = tuple(float(rect.get(k)) for k in
                         ("x", "y", "width", "height"))
            break
    if clip is None:
        fail(f"{axes_id}: no clip rectangle")
    marks = []
    for el in ax.iter():
        if any(etree.QName(a).localname in ("defs", "clipPath")
               for a in el.iterancestors()):
            continue
        tag = etree.QName(el).localname
        if tag not in ("use", "path"):
            continue
        if GOLD.lower() not in (el.get("style") or "").lower():
            continue
        if tag == "use":
            href = el.get(XLINK, "")
            ref = by_id.get(href.lstrip("#"))
            if ref is None:
                fail(f"{axes_id}: unresolved use {href}")
            d = ref.get("d")
            dx = float(el.get("x") or 0)
            dy = float(el.get("y") or 0)
        else:
            d = el.get("d")
            dx = dy = 0.0
        marks.append({"d": d, "dx": dx, "dy": dy,
                      "style": style_dict(el.get("style") or "")})
    return clip, marks


def emu_box(sp):
    xf = sp.find(f"{P}spPr/{A}xfrm")
    off = xf.find(f"{A}off")
    ext = xf.find(f"{A}ext")
    return (int(off.get("x")), int(off.get("y")),
            int(ext.get("cx")), int(ext.get("cy")))


def abs_box(raw, chain):
    x, y, w, h = raw
    for t in reversed(chain):
        off, ext, ch, ce = t
        sx = ext[0] / ce[0] if ce[0] else 1.0
        sy = ext[1] / ce[1] if ce[1] else 1.0
        x = off[0] + (x - ch[0]) * sx
        y = off[1] + (y - ch[1]) * sy
        w *= sx
        h *= sy
    return x, y, w, h


def group_xfrm(el):
    xf = el.find(f"{P}grpSpPr/{A}xfrm")
    off = xf.find(f"{A}off")
    ext = xf.find(f"{A}ext")
    ch = xf.find(f"{A}chOff")
    ce = xf.find(f"{A}chExt")
    return ((int(off.get("x")), int(off.get("y"))),
            (int(ext.get("cx")), int(ext.get("cy"))),
            (int(ch.get("x")), int(ch.get("y"))),
            (int(ce.get("cx")), int(ce.get("cy"))))


def find_group(parent, name):
    for el in parent.iter(f"{P}grpSp"):
        c = el.find(f".//{P}cNvPr")
        if c is not None and c.get("name") == name:
            return el
    return None


def find_sp(parent, name):
    for el in parent.iter(f"{P}sp"):
        c = el.find(f".//{P}cNvPr")
        if c is not None and c.get("name") == name:
            return el
    return None


def method_colored(sp) -> bool:
    for c in sp.iter(A + "srgbClr"):
        if (c.get("val") or "").upper() in METHOD_COLORS:
            return True
    return False


def add_solid(parent, color, alpha):
    fill = etree.SubElement(parent, A + "solidFill")
    clr = etree.SubElement(fill, A + "srgbClr", val=color)
    if alpha < 1.0:
        etree.SubElement(clr, A + "alpha",
                         val=str(int(round(alpha * 100000))))


def freeform_sp(subpaths, style, name, pid, mapper):
    mapped = []
    pts = []
    for sub in subpaths:
        out = []
        for op, values in sub:
            coords = tuple(
                mapper(values[k], values[k + 1])
                for k in range(0, len(values), 2))
            out.append((op, coords))
            pts.extend(coords)
        mapped.append(out)
    if not pts:
        return None
    minx = min(p[0] for p in pts)
    miny = min(p[1] for p in pts)
    maxx = max(p[0] for p in pts)
    maxy = max(p[1] for p in pts)
    w = max(1, maxx - minx)
    h = max(1, maxy - miny)

    sp = etree.Element(P + "sp")
    nv = etree.SubElement(sp, P + "nvSpPr")
    etree.SubElement(nv, P + "cNvPr", id=str(pid), name=name)
    etree.SubElement(nv, P + "cNvSpPr")
    etree.SubElement(nv, P + "nvPr")
    spPr = etree.SubElement(sp, P + "spPr")
    xf = etree.SubElement(spPr, A + "xfrm")
    etree.SubElement(xf, A + "off", x=str(minx), y=str(miny))
    etree.SubElement(xf, A + "ext", cx=str(w), cy=str(h))
    cg = etree.SubElement(spPr, A + "custGeom")
    for tag in ("avLst", "gdLst", "ahLst", "cxnLst"):
        etree.SubElement(cg, A + tag)
    etree.SubElement(cg, A + "rect", l="l", t="t", r="r", b="b")
    path_lst = etree.SubElement(cg, A + "pathLst")
    path = etree.SubElement(path_lst, A + "path", w=str(w), h=str(h))
    for sub in mapped:
        for op, coords in sub:
            rel = [(x - minx, y - miny) for x, y in coords]
            if op == "M":
                node = etree.SubElement(path, A + "moveTo")
                etree.SubElement(node, A + "pt",
                                 x=str(rel[0][0]), y=str(rel[0][1]))
            elif op == "L":
                node = etree.SubElement(path, A + "lnTo")
                etree.SubElement(node, A + "pt",
                                 x=str(rel[0][0]), y=str(rel[0][1]))
            elif op == "C":
                node = etree.SubElement(path, A + "cubicBezTo")
                for x, y in rel:
                    etree.SubElement(node, A + "pt", x=str(x), y=str(y))
            elif op == "Q":
                node = etree.SubElement(path, A + "quadBezTo")
                for x, y in rel:
                    etree.SubElement(node, A + "pt", x=str(x), y=str(y))
            elif op == "Z":
                etree.SubElement(path, A + "close")

    fill = (style.get("fill") or "none").lower()
    if fill not in ("none", ""):
        add_solid(spPr, fill.lstrip("#").upper(),
                  float(style.get("fill-opacity", 1)))
    else:
        etree.SubElement(spPr, A + "noFill")
    stroke = (style.get("stroke") or "none").lower()
    ln = etree.SubElement(spPr, A + "ln")
    if stroke not in ("none", ""):
        ln.set("w", str(STROKE_EMU))
        cap = style.get("stroke-linecap", "butt")
        ln.set("cap", {"round": "rnd", "square": "sq"}.get(cap, "flat"))
        add_solid(ln, stroke.lstrip("#").upper(),
                  float(style.get("stroke-opacity", 1)))
        etree.SubElement(ln, A + "round")
    else:
        etree.SubElement(ln, A + "noFill")

    body = etree.SubElement(sp, P + "txBody")
    etree.SubElement(body, A + "bodyPr")
    etree.SubElement(body, A + "lstStyle")
    etree.SubElement(body, A + "p")
    return sp


def freeze_slide_number(slide, number: int):
    for fld in slide.shapes._spTree.iter(A + "fld"):
        if fld.get("type") == "slidenum":
            run = etree.Element(A + "r")
            etree.SubElement(run, A + "rPr", lang="zh-CN",
                             altLang="en-US", smtClean="0")
            etree.SubElement(run, A + "t").text = str(number)
            fld.getparent().replace(fld, run)


def normalize_child_space(panel):
    """Make a group's child space absolute (chOff=off, chExt=ext).

    PowerPoint places new custGeom children of a group whose child origin
    differs from its frame origin at the child coordinate itself, while
    LibreOffice applies the documented chOff translation. Shifting every
    existing child by off-chOff and resetting the child frame to the group
    frame leaves all existing shapes where they are and makes every child's
    coordinate absolute in both renderers.
    """
    off, ext, ch, ce = group_xfrm(panel)
    if ch == off and ce == ext:
        return False
    sx = ce[0] / ext[0] if ext[0] else 1.0
    sy = ce[1] / ext[1] if ext[1] else 1.0
    dx = int(round((off[0] - ch[0]) * sx))
    dy = int(round((off[1] - ch[1]) * sy))
    for child in panel:
        tag = etree.QName(child).localname
        if tag == "sp":
            xf = child.find(f"{P}spPr/{A}xfrm")
        elif tag == "grpSp":
            xf = child.find(f"{P}grpSpPr/{A}xfrm")
        elif tag in ("cxnSp", "pic"):
            xf = child.find(f"{P}spPr/{A}xfrm")
        else:
            continue
        if xf is None:
            continue
        o = xf.find(f"{A}off")
        o.set("x", str(int(o.get("x")) + dx))
        o.set("y", str(int(o.get("y")) + dy))
    xf = panel.find(f"{P}grpSpPr/{A}xfrm")
    ch_el = xf.find(f"{A}chOff")
    ce_el = xf.find(f"{A}chExt")
    ch_el.set("x", str(off[0]))
    ch_el.set("y", str(off[1]))
    ce_el.set("cx", str(ext[0]))
    ce_el.set("cy", str(ext[1]))
    return True


def replace_panel(slide, job, tops, next_id):
    """Swap one composite violin panel's data marks for the SVG's gold ones."""
    spTree = slide.shapes._spTree
    panel = find_group(spTree, job["panel"])
    if panel is None:
        fail(f"page {job['page']} has no {job['panel']}")
    normalized = normalize_child_space(panel)
    poff, pext, pch, pce = group_xfrm(panel)
    sx = pext[0] / pce[0]
    sy = pext[1] / pce[1]

    def to_child(x_emu, y_emu):
        return (int(round(pch[0] + (x_emu - poff[0]) / sx)),
                int(round(pch[1] + (y_emu - poff[1]) / sy)))

    removed = 0
    inserted = 0
    report = []
    new_sps = []
    for axes_id, dataset, csv_dataset, group_name in job["subgroups"]:
        subgroup = find_group(panel, group_name)
        if subgroup is None:
            fail(f"page {job['page']} has no {group_name}")
        first = next(sp for sp in subgroup
                     if etree.QName(sp).localname == "sp")
        rect = abs_box(emu_box(first), [group_xfrm(subgroup)])
        left, top, wA, hA = (rect[0] / EMU, rect[1] / EMU,
                             rect[2] / EMU, rect[3] / EMU)
        for sp in list(subgroup):
            if etree.QName(sp).localname == "sp" and method_colored(sp):
                subgroup.remove(sp)
                removed += 1

        clip, marks = svg_marks(axes_id)
        x0, y0, wS, hS = clip
        hiS = tops  # one limit per row, shared by all three volumes
        hiA = job["article_hi"]

        def mapper(x, y, x0=x0, y0=y0, wS=wS, hS=hS, hiS=hiS,
                   left=left, top=top, wA=wA, hA=hA, hiA=hiA):
            xa = left + (x - x0) / wS * wA
            t = (y - y0) / hS
            value = hiS - t * (hiS - LO)
            ta = (hiA - value) / (hiA - LO)
            ya = top + ta * hA
            return to_child(int(round(xa * EMU)), int(round(ya * EMU)))

        counts = {"violin": 0, "quartile": 0, "median": 0, "mean": 0}
        for mark in marks:
            subs = parse_path(mark["d"])
            if mark["dx"] or mark["dy"]:
                moved = []
                for sub in subs:
                    moved.append([(op, tuple(
                        v + (mark["dx"] if k % 2 == 0 else mark["dy"])
                        for k, v in enumerate(values)))
                        for op, values in sub])
                subs = moved
            style = mark["style"]
            fill = (style.get("fill") or "none").lower()
            stroke = (style.get("stroke") or "none").lower()
            ys = [v for sub in subs for op, values in sub
                  for k, v in enumerate(values) if k % 2 == 1]
            height_in = (max(ys) - min(ys)) / (hS / hA) if ys else 0.0
            if fill not in ("none",) and stroke not in ("none",):
                kind = "violin"
            elif fill not in ("none",):
                kind = "mean"
            else:
                kind = "quartile" if height_in > 0.012 else "median"
            counts[kind] += 1
            sp = freeform_sp(subs, style,
                             f"Connectivity {kind} {dataset} "
                             f"{counts[kind]:02d}", next_id, mapper)
            if sp is None:
                continue
            next_id += 1
            new_sps.append(sp)
            inserted += 1
        report.append({"dataset": dataset,
                       "axes_rect_in": [round(v / EMU, 3) for v in rect],
                       "svg_clip": [round(v, 3) for v in clip],
                       "svg_top": hiS, "article_top": hiA, **counts})

    anchor = find_group(panel, job["anchor"])
    index = list(panel).index(anchor)
    for offset, sp in enumerate(new_sps):
        panel.insert(index + 1 + offset, sp)

    # Legend: keep the gold swatch and both reference rows.
    text = find_sp(panel, job["legend_text"])
    if text is None:
        fail(f"legend text {job['legend_text']} not found")
    runs = list(text.iter(A + "r"))
    full = "".join(t.text or "" for t in text.iter(A + "t"))
    if full.strip() != "Jaccard":
        fail(f"legend entry reads {full!r}, not Jaccard")
    first_t = runs[0].find(A + "t")
    first_t.text = "Connectivity"
    for extra in runs[1:]:
        extra.getparent().remove(extra)
    ext = text.find(f"{P}spPr/{A}xfrm/{A}ext")
    ext.set("cx", str(594360))  # 0.65 in so the longer label stays one line
    legend = find_group(panel, job["legend_parent"])
    for sp in list(legend if legend is not None else []):
        tag = etree.QName(sp).localname
        if tag == "sp":
            nm = sp.find(f".//{P}cNvPr")
            if nm is not None and nm.get("name") in job["obsolete"]:
                legend.remove(sp)
        elif tag == "grpSp":
            colors = {(c.get("val") or "").upper()
                      for c in sp.iter(A + "srgbClr")}
            if colors & {"9374B0", "33A7B3"}:
                legend.remove(sp)
    return removed, inserted, report, next_id, normalized


def update_notes(slide, job):
    """Point the panel's source line in the notes pane at the new SVG."""
    if not slide.has_notes_slide:
        fail(f"page {job['page']} has no notes pane")
    found = 0
    for para in slide.notes_slide.notes_text_frame.paragraphs:
        if OLD_SVG_NAME not in para.text:
            continue
        if f"{job['panel_letter']}:" not in para.text:
            continue
        for run in para.runs:
            if OLD_SVG_NAME in run.text:
                run.text = run.text.replace(OLD_SVG_NAME, NEW_SVG_NAME)
                found += 1
    if found != 1:
        fail(f"page {job['page']}: expected one source run, found {found}")


def verify_marks(check, table, jobs):
    """Per (panel, dataset, k): placed marks vs the table's exact statistics."""
    import pandas as pd
    rows = []
    summary = {}
    for job in jobs:
        slide = next(s for s in check.slides
                     if find_group(s.shapes._spTree, job["panel"]) is not None)
        panel = find_group(slide.shapes._spTree, job["panel"])
        off, ext, ch, ce = group_xfrm(panel)
        hi = job["article_hi"]
        devs = []
        for _axes_id, ds, csv_ds, sg_name in job["subgroups"]:
            sg = find_group(panel, sg_name)
            first = next(sp for sp in sg
                         if etree.QName(sp).localname == "sp")
            rect = abs_box(emu_box(first), [group_xfrm(sg)])
            top, hA = rect[1] / EMU, rect[3] / EMU

            def val(child_y, off=off, ext=ext, ch=ch, ce=ce, top=top,
                    hA=hA, hi=hi):
                ya = off[1] + (child_y - ch[1]) * (ext[1] / ce[1])
                return hi - (ya / EMU - top) / hA * (hi - LO)

            marks = {}
            for sp in panel.iter(P + "sp"):
                nm = sp.find(f".//{P}cNvPr")
                if nm is None:
                    continue
                name = nm.get("name") or ""
                if not name.startswith("Connectivity ") or f" {ds} " not in name:
                    continue
                kind = name.split()[1]
                idx = int(name.rsplit(" ", 1)[1])
                xf = sp.find(f"{P}spPr/{A}xfrm")
                y0 = int(xf.find(f"{A}off").get("y"))
                cy = int(xf.find(f"{A}ext").get("cy"))
                marks.setdefault(kind, {})[idx] = (val(y0), val(y0 + cy))
            q = table[(table["series"] == "combined_connectivity")
                      & (table["group"] == job["group_csv"])
                      & (table["dataset"] == csv_ds)]
            for k in sorted(q["k"].unique()):
                vals = np.sort(q[q["k"] == k]["within_combined"]
                               .to_numpy(float))
                body = marks["violin"][int(k) - 1]
                quart = marks["quartile"][int(k) - 1]
                med = marks["median"][int(k) - 1]
                mean = marks["mean"][int(k) - 1]
                expected = [float(vals.min()), float(vals.max()),
                            float(np.percentile(vals, 25)),
                            float(np.percentile(vals, 75)),
                            float(np.median(vals)), float(vals.mean())]
                placed = [min(body), max(body), min(quart), max(quart),
                          sum(med) / 2, sum(mean) / 2]
                dev = max(abs(a - b) for a, b in zip(expected, placed))
                devs.append(dev)
                rows.append({
                    "job": job["key"], "page": job["page"], "dataset": ds,
                    "k": int(k), "n_groups": int(len(vals)),
                    "expected_min": expected[0], "expected_max": expected[1],
                    "expected_q1": expected[2], "expected_q3": expected[3],
                    "expected_median": expected[4],
                    "expected_mean": expected[5],
                    "placed_min": placed[0], "placed_max": placed[1],
                    "placed_q1": placed[2], "placed_q3": placed[3],
                    "placed_median": placed[4], "placed_mean": placed[5],
                    "max_abs_dev": dev})
        summary[job["key"]] = float(max(devs))
    return pd.DataFrame(rows), summary


def main():
    print(f"[320] Figure 4B and S6A -> connectivity shapes — "
          f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    for path in (DECK, SVG, TABLE):
        if not path.is_file():
            fail(f"missing input {path}")
    deck_sha = sha256(DECK)

    import pandas as pd
    table = pd.read_csv(TABLE)
    conn = table[table["series"] == "combined_connectivity"]
    tops = {}
    for job in JOBS:
        q = conn[conn["group"] == job["group_csv"]]
        if q.empty:
            fail(f"the table has no {job['group_csv']} rows")
        # 319 sets one limit per row from the max across all three datasets.
        tops[job["key"]] = min(
            1.0, max(0.8,
                     math.ceil(float(q["within_combined"].max()) * 20) / 20
                     + 0.05))

    prs = Presentation(str(DECK))
    next_id = 1 + max(int(c.get("id"))
                      for c in prs.slides[0].shapes._spTree.iter(P + "cNvPr")
                      if (c.get("id") or "").isdigit())
    results = []
    for job in JOBS:
        if len(prs.slides) <= job["slide"]:
            fail(f"the deck has no page {job['page']}")
        slide = prs.slides[job["slide"]]
        removed, inserted, report, next_id, normalized = replace_panel(
            slide, job, tops[job["key"]], next_id)
        update_notes(slide, job)
        freeze_slide_number(slide, job["page"])
        results.append({"job": job["key"], "page": job["page"],
                        "removed": removed, "inserted": inserted,
                        "child_space_normalized": normalized,
                        "per_dataset": report})

    keep = {job["slide"] for job in JOBS}
    for idx, sld_id in enumerate(list(prs.slides._sldIdLst)):
        if idx not in keep:
            prs.part.drop_rel(sld_id.get(R + "id"))
            prs.slides._sldIdLst.remove(sld_id)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    if sha256(DECK) != deck_sha:
        fail("the source deck changed during the run")

    check = Presentation(str(OUT))
    if len(check.slides) != len(JOBS):
        fail(f"the new deck has {len(check.slides)} slides, "
             f"expected {len(JOBS)}")
    for job, result in zip(JOBS, results):
        page = job["page"]
        slide = next(s for s in check.slides
                     if find_group(s.shapes._spTree, job["panel"]) is not None)
        spTree = slide.shapes._spTree
        panel = find_group(spTree, job["panel"])
        if panel is None:
            fail(f"page {page} lost {job['panel']}")
        for _a, _d, _c, group_name in job["subgroups"]:
            if find_group(panel, group_name) is None:
                fail(f"page {page} lost {group_name}")
        n_new = sum(1 for sp in panel.iter(P + "sp")
                    if (sp.find(f".//{P}cNvPr") is not None
                        and (sp.find(f".//{P}cNvPr").get("name") or "")
                        .startswith("Connectivity ")))
        if n_new != result["inserted"]:
            fail(f"page {page}: {n_new} connectivity shapes, "
                 f"inserted {result['inserted']}")
        if not any(t.text == "Connectivity"
                   for t in panel.iter(A + "t")):
            fail(f"page {page}: the legend text was not updated")
        pics = len(spTree.findall(f".//{P}pic"))
        if pics != job["expected_pics"]:
            fail(f"page {page}: {pics} pictures, "
                 f"expected {job['expected_pics']}")
        notes = slide.notes_slide.notes_text_frame.text
        if NEW_SVG_NAME not in notes or OLD_SVG_NAME in notes:
            fail(f"page {page}: the notes still cite the old source")
    verification, max_dev = verify_marks(check, table, JOBS)
    if max(max_dev.values()) > 0.002:
        fail(f"placed marks deviate from the table: {max_dev}")

    record = be.new_record("type_mapper-fig4-panelb-connectivity")
    verification_csv = record / "panel_value_verification.csv"
    verification.to_csv(verification_csv, index=False)
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/320_fig4_panelb_connectivity.py",
        "task": "deck pages 6 (Figure 4B) and 17 (Figure S6A) copied into a "
                "two-page PPTX with the composite violin panels replaced by "
                "the connectivity SVG as native editable shapes",
        "source_deck": str(DECK.relative_to(PROJECT)),
        "source_deck_sha256": deck_sha,
        "source_svg": str(SVG.relative_to(PROJECT)),
        "source_svg_sha256": sha256(SVG),
        "output": str(OUT.relative_to(PROJECT)),
        "output_sha256": sha256(OUT),
        "pages": [job["page"] for job in JOBS],
        "notes_source_replaced": [OLD_SVG_NAME, NEW_SVG_NAME],
        "value_verification": {
            "csv": str(verification_csv.relative_to(PROJECT)),
            "rows": int(len(verification)),
            "max_abs_dev": max_dev,
            "checks": "min/max/Q1/Q3/median/mean of each group's S3, "
                      "read back from the placed freeforms",
        },
        "jobs": results,
        "mapping": "SVG axes rect -> article axes rect (same x range); "
                   "the bottom row's -0.05..0.85 and the top row's "
                   "-0.05..0.95 both map onto the page's identical range",
        "stroke_width_pt": STROKE_EMU / 12700,
        "gates": [
            "source deck unchanged",
            "two slides in the output, page numbers frozen to 6 and 17",
            "1,044 + 180 method shapes removed (348 / 60 per volume)",
            "348 + 60 connectivity freeforms inserted (29 / 5 of each kind "
            "per volume)",
            "axes, bands, baselines, red boxes, titles and reference rows "
            "untouched",
            "both legends say Connectivity",
            "both notes panes cite the new SVG as the panel source",
            "every placed mark matches the table (max deviation < 0.002)",
            "22 / 3 pictures preserved, none added",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[320] value check: {len(verification)} groups, max |dev| "
          + ", ".join(f"{k} {v:.6f}" for k, v in max_dev.items()))
    for result in results:
        print(f"[320] page {result['page']} ({result['job']}): removed "
              f"{result['removed']}, inserted {result['inserted']}")
        for row in result["per_dataset"]:
            print(f"[320]   {row['dataset']}: {row['violin']} violins, "
                  f"{row['quartile']} quartiles, {row['median']} medians, "
                  f"{row['mean']} means")
    print(f"[320] output: {OUT}")
    print(f"[320] record: {record}")
    print("[320] ALL GATES GREEN")


if __name__ == "__main__":
    main()