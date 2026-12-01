"""Shared booktabs-style table renderer for publication-facing tables.

Draws a typeset table (heavy top/bottom rules, light header rule, optional
light block rules) with matplotlib on an exact-size canvas, and exports a
300 dpi PNG plus a PPT-safe SVG (``svg.fonttype='none'`` -> real ``<text>``
objects in Arial, never outlined). Used by `253` (selected driver lines) and
`254` (the per-bodyId 32-type annotation table).

The renderer measures text with an Agg renderer so column wrapping is exact,
supports multi-line cells, block-merged first columns (a type label printed
once per section), and block-aware pagination. It is deliberately a drawing
helper only: it owns no data and writes no record.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import re
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.backends.backend_agg import RendererAgg  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.text import Text  # noqa: E402

FONT = "Arial"

#: SVG namespaces, needed when the emitted file is re-parsed to regroup layers.
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"

#: A4 portrait in points (210 x 297 mm).
A4_PORTRAIT = (595.276, 841.890)


def _rc():
    plt.rcParams.update({
        "font.family": FONT,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


@dataclass
class Column:
    key: str
    header: str
    width: float                 # points
    align: str = "left"          # left | center | right
    fontsize: float = 9.0
    bold: bool = False
    wrap: bool = True
    color: str = "black"
    header_align: str | None = None
    #: When set, `row[bold_key]` holds the substrings of this cell to draw in
    #: bold (a list, or a `;`-separated string). The cell is then emitted as
    #: per-line runs instead of one text object, so the SVG keeps real Arial
    #: text with the right weight. Wrapping is measured in bold metrics, which
    #: is the conservative direction (never wider than the column).
    bold_key: str | None = None


@dataclass
class TableStyle:
    row_pad: float = 3.2         # pt above/below cell text
    col_pad: float = 5.0         # pt left/right inside a column
    line_gap: float = 1.22       # multi-line spacing factor
    heavy: float = 1.1           # top/bottom rule width (pt)
    light: float = 0.55          # header rule width
    block_rule: float = 0.4      # between-block rule width
    margin: float = 6.0          # outer canvas margin (pt)
    title_fontsize: float = 12.0
    subtitle_fontsize: float = 9.0
    footnote_fontsize: float = 8.0
    header_fontsize: float | None = None
    band_gap: float = 6.0        # vertical gap around title/footnote bands


def a4_style(fontsize: float = 5.0) -> TableStyle:
    """Compact 5 pt-Arial style sized for an A4 portrait page (15 mm margins)."""
    return TableStyle(row_pad=1.6, col_pad=3.0, line_gap=1.2, heavy=0.8,
                      light=0.4, block_rule=0.3, margin=42.52,
                      title_fontsize=fontsize, subtitle_fontsize=fontsize,
                      footnote_fontsize=fontsize, header_fontsize=fontsize,
                      band_gap=4.0)


def _fp(size: float, bold: bool = False):
    return font_manager.FontProperties(family=FONT, size=size,
                                       weight="bold" if bold else "normal")


class _Measurer:
    def __init__(self):
        self._r = RendererAgg(64, 64, 72)
        self._fig = plt.figure(figsize=(1, 1), dpi=72)

    def width(self, s: str, fp) -> float:
        if not s:
            return 0.0
        t = Text(0, 0, s, fontproperties=fp, figure=self._fig)
        return t.get_window_extent(self._r).width

    def close(self):
        plt.close(self._fig)


def _wrap(text: str, max_w: float, fp, measure: _Measurer) -> list[str]:
    words = str(text).split(" ")
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if not cur or measure.width(trial, fp) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines or [""]


def _bold_tokens(row: dict, col: Column) -> list[str]:
    """The substrings of this row's cell in `col` that are drawn bold."""
    if not col.bold_key:
        return []
    v = row.get(col.bold_key, "")
    if v is None or (not isinstance(v, (list, tuple, set))
                     and str(v).lower() in ("", "nan", "none")):
        return []
    items = list(v) if isinstance(v, (list, tuple, set)) else str(v).split(";")
    return [str(t).strip() for t in items if str(t).strip()]


def _segments(line: str, tokens: list[str]) -> list[tuple[str, bool]]:
    """Split one wrapped cell line into (text, bold) runs."""
    if not tokens:
        return [(line, False)]
    pat = re.compile("(" + "|".join(re.escape(t) for t in
                                    sorted(tokens, key=len, reverse=True)) + ")")
    out = [(part, bool(k % 2)) for k, part in enumerate(pat.split(line))
           if part != ""]
    return out or [(line, False)]


def _cell_lines(value, col: Column, measure: _Measurer,
                tokens: list[str] | None = None) -> list[str]:
    s = "" if value is None else str(value)
    fp = _fp(col.fontsize, col.bold or bool(tokens))
    if not col.wrap:
        return [s]
    return _wrap(s, col.width - 2 * TableStyle().col_pad, fp, measure)


def _layout(columns, rows, style: TableStyle, merge_first: bool):
    """Return (wrapped_rows, row_heights, block_starts, total_width)."""
    measure = _Measurer()
    total_w = sum(c.width for c in columns)
    wrapped, heights, blocks = [], [], []
    prev_first = object()
    for i, row in enumerate(rows):
        cells = {}
        nlines = 1
        max_fs = max(c.fontsize for c in columns)
        for c in columns:
            val = row.get(c.key, "")
            if merge_first and c is columns[0]:
                if val == prev_first:
                    val = ""
                else:
                    blocks.append(i)
                prev_first = row.get(c.key, "")
            ls = _cell_lines(val, c, measure, _bold_tokens(row, c))
            cells[c.key] = ls
            nlines = max(nlines, len(ls))
            max_fs = max(max_fs, c.fontsize)
        wrapped.append(cells)
        heights.append(nlines * max_fs * style.line_gap + 2 * style.row_pad)
    measure.close()
    return wrapped, heights, blocks, total_w


def _draw_page(columns, rows, wrapped, heights, blocks, *, out_base: Path,
               style: TableStyle, title, subtitle, footnote, merge_first,
               page_label: str | None, dpi: int, page_size=None):
    _rc()
    measure = _Measurer()
    total_w = sum(c.width for c in columns)
    W = total_w + 2 * style.margin
    header_fs = style.header_fontsize or max(c.fontsize for c in columns)
    foot_lines = (_wrap(footnote, total_w, _fp(style.footnote_fontsize), measure)
                  if footnote else [])
    sub_lines = (_wrap(subtitle, total_w, _fp(style.subtitle_fontsize), measure)
                 if subtitle else [])

    # header height
    h_lines = 1
    for c in columns:
        fp = _fp(header_fs, True)
        h_lines = max(h_lines, len(_wrap(c.header, c.width - 2 * style.col_pad,
                                         fp, measure)))
    header_h = h_lines * header_fs * style.line_gap + 2 * style.row_pad

    # vertical bands
    top = style.margin
    title_h = (style.title_fontsize * style.line_gap + style.band_gap) if title else 0
    sub_h = (len(sub_lines) * style.subtitle_fontsize * style.line_gap
             + style.band_gap) if subtitle else 0
    foot_h = (len(foot_lines) * style.footnote_fontsize * style.line_gap
              + style.band_gap) if footnote else 0
    body_h = sum(heights)
    H = (top + title_h + sub_h + style.heavy + header_h + style.light
         + body_h + style.heavy + foot_h + style.margin)

    if page_size:
        W, H = page_size

    fig = plt.figure(figsize=(W / 72.0, H / 72.0), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    x0 = style.margin
    x1 = style.margin + total_w
    y = top

    def rule(yy, lw, gid):
        ln = Line2D([x0, x1], [yy, yy], lw=lw, color="black",
                    solid_capstyle="butt")
        ln.set_gid(gid)
        ax.add_line(ln)

    if title:
        t = ax.text(x0, y, title, ha="left", va="top",
                    fontproperties=_fp(style.title_fontsize, True), color="black")
        t.set_gid("title")
        y += title_h
    if subtitle:
        t = ax.text(x0, y, "\n".join(sub_lines), ha="left", va="top",
                    fontproperties=_fp(style.subtitle_fontsize), color="#333333",
                    linespacing=style.line_gap)
        t.set_gid("subtitle")
        y += sub_h

    rule(y, style.heavy, "rule-top")
    y += style.heavy

    # header
    cx = x0
    for c in columns:
        ha = c.header_align or c.align
        tx = _tx(cx, c, ha, style.col_pad)
        fp = _fp(header_fs, True)
        ls = _wrap(c.header, c.width - 2 * style.col_pad, fp, measure)
        t = ax.text(tx, y + style.row_pad, "\n".join(ls), ha=ha, va="top",
                    fontproperties=fp, color="black", linespacing=style.line_gap)
        t.set_gid(f"header-{c.key}")
        cx += c.width
    y += header_h
    rule(y, style.light, "rule-header")
    y += style.light
    measure.close()

    # body
    measure = _Measurer()
    block_set = set(blocks) if merge_first else set()
    for i, (cells, rh) in enumerate(zip(wrapped, heights)):
        if merge_first and i in block_set and i != 0:
            rule(y, style.block_rule, f"rule-block-{i}")
        cx = x0
        for c in columns:
            ls = cells[c.key]
            if not any(s.strip() for s in ls):
                cx += c.width
                continue
            tx = _tx(cx, c, c.align, style.col_pad)
            fp = _fp(c.fontsize, c.bold)
            tokens = _bold_tokens(rows[i], c) if i < len(rows) else []
            if not tokens:
                t = ax.text(tx, y + style.row_pad, "\n".join(ls), ha=c.align,
                            va="top", fontproperties=fp, color=c.color,
                            linespacing=style.line_gap)
                t.set_gid(f"row{i}-{c.key}")
            else:
                # One run per (bold | regular) segment, on the same baseline
                # grid the multi-line text object would have used.
                fp_b = _fp(c.fontsize, True)
                for j, line in enumerate(ls):
                    segs = _segments(line, tokens)
                    widths = [measure.width(s, fp_b if b else fp)
                              for s, b in segs]
                    total = sum(widths)
                    cursor = (tx if c.align == "left" else
                              tx - total if c.align == "right" else
                              tx - total / 2.0)
                    yy = y + style.row_pad + j * c.fontsize * style.line_gap
                    for k, ((s, b), w) in enumerate(zip(segs, widths)):
                        t = ax.text(cursor, yy, s, ha="left", va="top",
                                    fontproperties=fp_b if b else fp,
                                    color=c.color)
                        t.set_gid(f"row{i}-{c.key}-{j}-{k}")
                        cursor += w
            cx += c.width
        y += rh
    measure.close()

    rule(y, style.heavy, "rule-bottom")
    y += style.heavy
    if footnote:
        fy = (H - style.margin - foot_h) if page_size else y + style.band_gap * 0.4
        t = ax.text(x0, fy, "\n".join(foot_lines),
                    ha="left", va="top",
                    fontproperties=_fp(style.footnote_fontsize), color="#333333",
                    linespacing=style.line_gap)
        t.set_gid("footnote")

    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    png = out_base.with_suffix(".png")
    svg = out_base.with_suffix(".svg")
    bb = None if page_size else "tight"
    pad = 0.0 if page_size else 0.04
    fig.savefig(png, dpi=dpi, facecolor="white", bbox_inches=bb, pad_inches=pad)
    fig.savefig(svg, facecolor="white", bbox_inches=bb, pad_inches=pad)
    plt.close(fig)
    layers = group_svg_layers(svg)
    n_text = svg.read_text(encoding="utf-8").count("<text")
    return {"png": str(png), "svg": str(svg), "width_pt": W, "height_pt": H,
            "rows": len(rows), "svg_text_objects": n_text,
            "svg_rules": layers["rules"], "svg_grouped": layers["grouped"],
            "page_label": page_label}


def group_svg_layers(svg: Path) -> dict:
    """Rewrite the SVG so the booktabs rules and the text are two groups.

    matplotlib emits one ``<g id=...>`` per artist, so a table's rules and its
    ~150 text runs are siblings in drawing order. PowerPoint selects by group,
    so they are separated into ``<g id="table-rules">`` and
    ``<g id="table-text">``, each element keeping its own id (``rule-top-0``,
    ``p0-row8-lines-0-1``, ``footnote`` …) so individual items stay selectable.
    Idempotent: a file that is already grouped is returned untouched.
    """
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)
    tree = ET.parse(svg)
    target, kids = None, []
    for g in tree.getroot().iter(f"{{{SVG_NS}}}g"):
        children = list(g)
        ids = [c.get("id", "") for c in children]
        if any(i in ("table-rules", "table-text") for i in ids):
            return {"grouped": True, "rules": _count(children, "table-rules"),
                    "text": _count(children, "table-text"), "skipped": True}
        if (any(i.startswith("rule-") for i in ids)
                and any(c.find(f"{{{SVG_NS}}}text") is not None for c in children)):
            target, kids = g, children
            break
    if target is None:
        return {"grouped": False, "rules": 0, "text": 0, "skipped": False}

    rules = [c for c in kids if c.get("id", "").startswith("rule-")]
    texts = [c for c in kids if c.find(f"{{{SVG_NS}}}text") is not None]
    rest = [c for c in kids if c not in rules and c not in texts]
    for c in kids:
        target.remove(c)
    gr = ET.SubElement(target, f"{{{SVG_NS}}}g")
    gr.set("id", "table-rules")
    for c in rules:
        gr.append(c)
    gt = ET.SubElement(target, f"{{{SVG_NS}}}g")
    gt.set("id", "table-text")
    for c in texts:
        gt.append(c)
    for c in rest:
        target.append(c)
    tree.write(svg, xml_declaration=True, encoding="utf-8")
    return {"grouped": True, "rules": len(rules), "text": len(texts),
            "skipped": False}


def _count(children: list, group_id: str) -> int:
    for c in children:
        if c.get("id", "") == group_id:
            return len(list(c))
    return 0


def _tx(cx, col: Column, ha: str, pad: float) -> float:
    if ha == "left":
        return cx + pad
    if ha == "right":
        return cx + col.width - pad
    return cx + col.width / 2.0


def _body_budget(columns, style, title, subtitle, footnote, page_size) -> float:
    """Usable body height on a fixed-size page after bands/header/rules."""
    m = _Measurer()
    usable_w = page_size[0] - 2 * style.margin
    header_fs = style.header_fontsize or max(c.fontsize for c in columns)
    h_lines = max(len(_wrap(c.header, c.width - 2 * style.col_pad,
                            _fp(header_fs, True), m)) for c in columns)
    header_h = h_lines * header_fs * style.line_gap + 2 * style.row_pad
    title_h = (style.title_fontsize * style.line_gap + style.band_gap) if title else 0
    sub_n = len(_wrap(subtitle, usable_w, _fp(style.subtitle_fontsize), m)) if subtitle else 0
    sub_h = (sub_n * style.subtitle_fontsize * style.line_gap + style.band_gap) if subtitle else 0
    foot_n = len(_wrap(footnote, usable_w, _fp(style.footnote_fontsize), m)) if footnote else 0
    foot_h = (foot_n * style.footnote_fontsize * style.line_gap + style.band_gap) if footnote else 0
    m.close()
    overhead = (2 * style.margin + title_h + sub_h + style.heavy + header_h
                + style.light + style.heavy + foot_h)
    return page_size[1] - overhead


def _paginate(heights, blocks, merge_first, n, *, budget=None, max_rows=None):
    pages, cur, cur_h = [], [], 0.0
    if merge_first:
        bounds = blocks + [n]
        spans = [(a, b) for a, b in zip(bounds[:-1], bounds[1:])]
    else:
        spans = [(i, i + 1) for i in range(n)]
    for a, b in spans:
        bh = sum(heights[a:b])
        over = (cur_h + bh > budget) if budget is not None else \
               (len(cur) + (b - a) > max_rows)
        if cur and over:
            pages.append(cur)
            cur, cur_h = [], 0.0
        cur.extend(range(a, b))
        cur_h += bh
    if cur:
        pages.append(cur)
    return pages


def render_table(columns, rows, *, out_base, title=None, subtitle=None,
                 footnote=None, merge_first=False, style: TableStyle | None = None,
                 max_rows_per_page: int | None = None, dpi: int = 300,
                 page_size=None):
    """Render one table (or paginated pages) to PNG + SVG.

    Returns a list of per-page info dicts. With ``page_size=(W,H)`` in points
    every page is exactly that canvas (e.g. A4 portrait), column widths are
    scaled to the usable width, and pages break on block boundaries by fitted
    height. Otherwise ``max_rows_per_page`` splits by row count and the canvas
    is content-sized.
    """
    style = style or TableStyle()
    columns = [replace(c) for c in columns]
    rows = list(rows)
    if page_size:
        usable_w = page_size[0] - 2 * style.margin
        total = sum(c.width for c in columns)
        if total > 0:
            f = usable_w / total
            for c in columns:
                c.width *= f
    wrapped, heights, blocks, _ = _layout(columns, rows, style, merge_first)

    if page_size:
        budget = _body_budget(columns, style, title, subtitle, footnote, page_size)
        pages = _paginate(heights, blocks, merge_first, len(rows), budget=budget)
    elif max_rows_per_page and len(rows) > max_rows_per_page:
        pages = _paginate(heights, blocks, merge_first, len(rows),
                          max_rows=max_rows_per_page)
    else:
        pages = [list(range(len(rows)))]

    out_base = Path(out_base)
    infos = []
    for p, idx in enumerate(pages, start=1):
        sub_rows = [rows[i] for i in idx]
        sub_wrap = [wrapped[i] for i in idx]
        sub_h = [heights[i] for i in idx]
        sub_blocks = [j for j, i in enumerate(idx) if i in set(blocks)]
        ttl = title if p == 1 else (f"{title} (continued)" if title else None)
        base = out_base if len(pages) == 1 else out_base.parent / f"{out_base.stem}_p{p}"
        info = _draw_page(columns, sub_rows, sub_wrap, sub_h, sub_blocks,
                          out_base=base, style=style, title=ttl,
                          subtitle=subtitle, footnote=footnote,
                          merge_first=merge_first,
                          page_label=(f"{p}/{len(pages)}" if len(pages) > 1 else None),
                          dpi=dpi, page_size=page_size)
        infos.append(info)
    return infos


def balanced_two_way(columns, rows, style: TableStyle, panel_w: float):
    """Split one continuous row sequence into left/right parts of minimal max
    height, preserving order (read down left, then down right).

    Column widths are scaled to ``panel_w`` first so the measured row heights
    (including wrapped cells) match what the panels will render. Returns
    ``(left_rows, right_rows, split_index)``.
    """
    cols = [replace(c) for c in columns]
    tot = sum(c.width for c in cols)
    for c in cols:
        c.width *= panel_w / tot
    _w, heights, _b, _t = _layout(cols, rows, style, False)
    total = sum(heights)
    best_k, best_max, acc = 1, float("inf"), 0.0
    for k in range(1, len(rows)):
        acc += heights[k - 1]
        m = max(acc, total - acc)
        if m < best_max:
            best_k, best_max = k, m
    return rows[:best_k], rows[best_k:], best_k


def render_column_groups(groups, *, out_base, page_size, style: TableStyle | None = None,
                         title=None, subtitle=None, footnote=None, dpi: int = 300,
                         gutter: float = 12.0, heading_fontsize: float | None = None,
                         stretch: bool = False):
    """Draw several booktabs tables side by side on ONE fixed-size page.

    ``groups`` is a list of ``{"heading", "columns", "rows"}``. Each group's
    column widths are scaled to its panel width; all panels share the same top
    baseline, so the body occupies only the tallest panel's height. With
    ``stretch=True`` the shorter panels' row spacing is widened so every panel
    ends at the tallest panel's bottom rule.
    """
    style = style or TableStyle()
    _rc()
    m = _Measurer()
    W, H = page_size
    usable_w = W - 2 * style.margin
    n = len(groups)
    panel_w = (usable_w - gutter * (n - 1)) / n
    header_fs = style.header_fontsize or max(c.fontsize for g in groups
                                             for c in g["columns"])
    heading_fs = heading_fontsize or header_fs + 1

    panels = []
    for g in groups:
        cols = [replace(c) for c in g["columns"]]
        tot = sum(c.width for c in cols)
        for c in cols:
            c.width *= panel_w / tot
        wrapped, heights, _b, _w = _layout(cols, g["rows"], style, False)
        h_lines = max(len(_wrap(c.header, c.width - 2 * style.col_pad,
                                _fp(header_fs, True), m)) for c in cols)
        header_h = h_lines * header_fs * style.line_gap + 2 * style.row_pad
        heading_h = (heading_fs * style.line_gap + style.band_gap * 0.5) \
            if g.get("heading") else 0.0
        ph = (heading_h + style.heavy + header_h + style.light
              + sum(heights) + style.heavy)
        panels.append({"cols": cols, "wrapped": wrapped, "heights": heights,
                       "rows": g["rows"],
                       "heading": g.get("heading"), "header_h": header_h,
                       "heading_h": heading_h, "height": ph})

    if stretch and panels:
        target = max(sum(p["heights"]) for p in panels)
        for p in panels:
            s = sum(p["heights"])
            if p["heights"] and s < target:
                add = (target - s) / len(p["heights"])
                p["heights"] = [h + add for h in p["heights"]]
                p["height"] += target - s

    title_h = (style.title_fontsize * style.line_gap + style.band_gap) if title else 0
    sub_lines = _wrap(subtitle, usable_w, _fp(style.subtitle_fontsize), m) if subtitle else []
    sub_h = (len(sub_lines) * style.subtitle_fontsize * style.line_gap
             + style.band_gap) if subtitle else 0
    foot_lines = _wrap(footnote, usable_w, _fp(style.footnote_fontsize), m) if footnote else []
    foot_h = (len(foot_lines) * style.footnote_fontsize * style.line_gap
              + style.band_gap) if footnote else 0

    fig = plt.figure(figsize=(W / 72.0, H / 72.0), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    y = style.margin
    if title:
        t = ax.text(style.margin, y, title, ha="left", va="top",
                    fontproperties=_fp(style.title_fontsize, True))
        t.set_gid("title")
        y += title_h
    if subtitle:
        t = ax.text(style.margin, y, "\n".join(sub_lines), ha="left", va="top",
                    fontproperties=_fp(style.subtitle_fontsize), color="#333333",
                    linespacing=style.line_gap)
        t.set_gid("subtitle")
        y += sub_h
    y0 = y

    for i, p in enumerate(panels):
        px = style.margin + i * (panel_w + gutter)
        x0, x1 = px, px + panel_w
        yy = y0

        def rule(yv, lw, gid):
            ln = Line2D([x0, x1], [yv, yv], lw=lw, color="black",
                        solid_capstyle="butt")
            ln.set_gid(gid)
            ax.add_line(ln)

        if p["heading"]:
            t = ax.text(x0, yy, p["heading"], ha="left", va="top",
                        fontproperties=_fp(heading_fs, True))
            t.set_gid(f"heading-{i}")
            yy += p["heading_h"]
        rule(yy, style.heavy, f"rule-top-{i}")
        yy += style.heavy
        cx = x0
        for c in p["cols"]:
            ha = c.header_align or c.align
            ls = _wrap(c.header, c.width - 2 * style.col_pad,
                       _fp(header_fs, True), m)
            t = ax.text(_tx(cx, c, ha, style.col_pad), yy + style.row_pad,
                        "\n".join(ls), ha=ha, va="top",
                        fontproperties=_fp(header_fs, True),
                        linespacing=style.line_gap)
            t.set_gid(f"header-{i}-{c.key}")
            cx += c.width
        yy += p["header_h"]
        rule(yy, style.light, f"rule-header-{i}")
        yy += style.light
        for r, (cells, rh) in enumerate(zip(p["wrapped"], p["heights"])):
            cx = x0
            for c in p["cols"]:
                ls = cells[c.key]
                if not any(s.strip() for s in ls):
                    cx += c.width
                    continue
                tokens = _bold_tokens(p["rows"][r], c)
                fp = _fp(c.fontsize, c.bold)
                if not tokens:
                    t = ax.text(_tx(cx, c, c.align, style.col_pad),
                                yy + style.row_pad, "\n".join(ls), ha=c.align,
                                va="top", fontproperties=fp,
                                color=c.color, linespacing=style.line_gap)
                    t.set_gid(f"p{i}-row{r}-{c.key}")
                else:
                    fp_b = _fp(c.fontsize, True)
                    for j, line in enumerate(ls):
                        segs = _segments(line, tokens)
                        widths = [m.width(s, fp_b if b else fp)
                                  for s, b in segs]
                        total = sum(widths)
                        anchor = _tx(cx, c, c.align, style.col_pad)
                        cursor = (anchor if c.align == "left" else
                                  anchor - total if c.align == "right" else
                                  anchor - total / 2.0)
                        ly = yy + style.row_pad + j * c.fontsize * style.line_gap
                        for k, ((s, b), w) in enumerate(zip(segs, widths)):
                            t = ax.text(cursor, ly, s, ha="left", va="top",
                                        fontproperties=fp_b if b else fp,
                                        color=c.color)
                            t.set_gid(f"p{i}-row{r}-{c.key}-{j}-{k}")
                            cursor += w
                cx += c.width
            yy += rh
        rule(yy, style.heavy, f"rule-bottom-{i}")

    if footnote:
        t = ax.text(style.margin, H - style.margin - foot_h,
                    "\n".join(foot_lines), ha="left", va="top",
                    fontproperties=_fp(style.footnote_fontsize), color="#333333",
                    linespacing=style.line_gap)
        t.set_gid("footnote")

    m.close()
    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    png = out_base.with_suffix(".png")
    svg = out_base.with_suffix(".svg")
    fig.savefig(png, dpi=dpi, facecolor="white", bbox_inches=None, pad_inches=0.0)
    fig.savefig(svg, facecolor="white", bbox_inches=None, pad_inches=0.0)
    plt.close(fig)
    layers = group_svg_layers(svg)
    body_h = max(p["height"] for p in panels)
    return {"png": str(png), "svg": str(svg), "width_pt": W, "height_pt": H,
            "rows": sum(len(g["rows"]) for g in groups),
            "panels": n, "body_height_pt": body_h,
            "svg_rules": layers["rules"], "svg_grouped": layers["grouped"],
            "svg_text_objects": svg.read_text(encoding="utf-8").count("<text")}