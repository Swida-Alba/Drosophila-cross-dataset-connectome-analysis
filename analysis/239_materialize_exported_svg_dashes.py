#!/usr/bin/env python
"""239 — materialize dashed strokes in an exported vispath network SVG.

Question
    The vispath SVG export writes `stroke-dasharray` scaled by edge width
    (3w,2w), which reads sparse on thick edges, and PowerPoint/Illustrator
    "convert to editable object" re-maps stroke-dasharray to a preset dash
    style, changing the line density. How can the exported SVG keep its dash
    density through editable conversion?

How
    Replace every dashed stroke path with explicit gap-separated line
    segments (real geometry, no stroke-dasharray), reproducing vispath's
    width-scaled `edgeDashPattern`: dash = max(1.5, 3*w), gap = max(1.2, 2*w)
    for dashed (w = the path's stroke-width), so thicker edges get longer
    dashes AND gaps exactly as the interactive HTML does. Dotted strokes
    (near-zero first dash) become round-cap dots with gap = max(1.5, 2*w).
    Because the dashes are geometry, SVG -> editable-object conversion
    preserves the density. Curved commands (C/Q) are flattened first.

Inputs
    An exported network SVG (e.g. ~/Downloads/network_selected_paths (N).svg).

Outputs
    <input stem>_ppt.svg next to the input (or --out), plus a stdout summary.

Usage
    python analysis/239_materialize_exported_svg_dashes.py IN.svg [IN2.svg ...]
        [--dash-mult 3] [--gap-mult 2] [--out OUT.svg]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from lxml import etree

SVG = "http://www.w3.org/2000/svg"
NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")


def log(*a):
    print("[239]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[239] {msg}")


def parse_path(d):
    """Return a list of polylines (each a list of (x,y)) from absolute M/L/C/Q."""
    toks = NUM.findall(d.replace(",", " "))
    # rebuild command stream: letters separate numbers
    cmds = re.findall(r"[MLCQZmlcqz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", d)
    polylines = []
    cur = []
    i = 0
    pos = (0.0, 0.0)
    start = (0.0, 0.0)

    def nums(n):
        nonlocal i
        out = []
        for _ in range(n):
            out.append(float(cmds[i]))
            i += 1
        return out

    while i < len(cmds):
        c = cmds[i]
        if c in "MLCQZmlcqz":
            i += 1
            if c in "Mm":
                x, y = nums(2)
                if c == "m":
                    x += pos[0]
                    y += pos[1]
                if cur:
                    polylines.append(cur)
                cur = [(x, y)]
                pos = (x, y)
                start = pos
                # subsequent pairs are implicit lineto
                while i < len(cmds) and cmds[i] not in "MLCQZmlcqz":
                    x, y = nums(2)
                    if c == "m":
                        x += pos[0]
                        y += pos[1]
                    cur.append((x, y))
                    pos = (x, y)
            elif c in "Ll":
                while i < len(cmds) and cmds[i] not in "MLCQZmlcqz":
                    x, y = nums(2)
                    if c == "l":
                        x += pos[0]
                        y += pos[1]
                    cur.append((x, y))
                    pos = (x, y)
            elif c in "Cc":
                while i < len(cmds) and cmds[i] not in "MLCQZmlcqz":
                    x1, y1, x2, y2, x, y = nums(6)
                    if c == "c":
                        x1 += pos[0]; y1 += pos[1]; x2 += pos[0]; y2 += pos[1]
                        x += pos[0]; y += pos[1]
                    p0 = pos
                    for s in range(1, 25):
                        t = s / 24.0
                        mt = 1 - t
                        bx = (mt**3 * p0[0] + 3 * mt**2 * t * x1
                              + 3 * mt * t**2 * x2 + t**3 * x)
                        by = (mt**3 * p0[1] + 3 * mt**2 * t * y1
                              + 3 * mt * t**2 * y2 + t**3 * y)
                        cur.append((bx, by))
                    pos = (x, y)
            elif c in "Qq":
                while i < len(cmds) and cmds[i] not in "MLCQZmlcqz":
                    x1, y1, x, y = nums(4)
                    if c == "q":
                        x1 += pos[0]; y1 += pos[1]; x += pos[0]; y += pos[1]
                    p0 = pos
                    for s in range(1, 25):
                        t = s / 24.0
                        mt = 1 - t
                        bx = mt**2 * p0[0] + 2 * mt * t * x1 + t**2 * x
                        by = mt**2 * p0[1] + 2 * mt * t * y1 + t**2 * y
                        cur.append((bx, by))
                    pos = (x, y)
            elif c in "Zz":
                cur.append(start)
                pos = start
        else:
            i += 1
    if cur:
        polylines.append(cur)
    return polylines


def dash_polylines(polylines, dash, gap):
    segs = []
    for pl in polylines:
        acc = 0.0
        on = True
        remain = dash
        cur_start = None
        for a, b in zip(pl, pl[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = (dx * dx + dy * dy) ** 0.5
            if length == 0:
                continue
            t = 0.0
            while t < length:
                step = min(remain, length - t)
                p = (a[0] + dx * t / length, a[1] + dy * t / length)
                q = (a[0] + dx * (t + step) / length,
                     a[1] + dy * (t + step) / length)
                if on:
                    if cur_start is None:
                        cur_start = p
                    cur_end = q
                remain -= step
                t += step
                if remain <= 1e-9:
                    if on and cur_start is not None:
                        segs.append((cur_start, cur_end))
                        cur_start = None
                    on = not on
                    remain = dash if on else gap
        if on and cur_start is not None:
            segs.append((cur_start, cur_end))
    return segs


def materialize(src: Path, out: Path, dash_mult: float, gap_mult: float):
    tree = etree.parse(str(src), etree.XMLParser(remove_blank_text=False))
    root = tree.getroot()
    n = 0
    for el in list(root.iter(f"{{{SVG}}}path")):
        da = el.get("stroke-dasharray")
        stroke = el.get("stroke")
        if not da or not stroke or stroke == "none":
            continue
        d = el.get("d")
        if not d:
            continue
        try:
            w = float(el.get("stroke-width", "1"))
        except ValueError:
            w = 1.0
        first = float(NUM.findall(da.replace(",", " "))[0])
        dotted = first < 0.1
        if dotted:
            dash, gap = 0.01, max(1.5, gap_mult * w)
        else:
            dash, gap = max(1.5, dash_mult * w), max(1.2, gap_mult * w)
        segs = dash_polylines(parse_path(d), dash, gap)
        if not segs:
            continue
        newd = " ".join(
            f"M {a[0]:.3f} {a[1]:.3f} L {b[0]:.3f} {b[1]:.3f}"
            for a, b in segs)
        el.set("d", newd)
        del el.attrib["stroke-dasharray"]
        el.set("stroke-linecap", "round" if dotted else "butt")
        n += 1
    tree.write(str(out), encoding="utf-8", xml_declaration=True,
               doctype=tree.docinfo.doctype)
    text = out.read_text(encoding="utf-8")
    if "stroke-dasharray" in text:
        fail(f"{out.name}: stroke-dasharray still present")
    log(f"{src.name} -> {out.name}: materialized {n} dashed paths "
        f"(width-scaled dash={dash_mult:g}w, gap={gap_mult:g}w)")
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--dash-mult", type=float, default=3.0)
    ap.add_argument("--gap-mult", type=float, default=2.0)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    if args.out and len(args.inputs) != 1:
        fail("--out requires a single input")
    for src in args.inputs:
        if not src.is_file():
            fail(f"missing input {src}")
        out = args.out or src.with_name(src.stem + "_ppt.svg")
        materialize(src, out, args.dash_mult, args.gap_mult)


if __name__ == "__main__":
    main()