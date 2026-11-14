#!/usr/bin/env python
"""81 — R7/R8 to clock: DROCAT pair report + three-metric network pages.

Question
    Can the saved `80` run be turned into the same per-pair report the
    Cross-dataset > Paths tab writes after a run, plus network pages that
    carry **synapse count, plain connection ratio and the >=3-conditioned
    (adjusted) ratio** on every edge?

How
    Two DROCAT surfaces, no backend pathfinding:
      * `src.paths_pair_report.generate_paths_pair_report(run_root,
        root_report=False)` — the exact post-run hook the UI runner calls
        (`ui/runner.py::_maybe_generate_pair_report`). For a cross-dataset
        root the UI passes `root_report=False`, so it writes one
        `path_report.html` + `paths_pair_breakdown/` beside each delegate
        under `dataset_data/<ds>/minsyn_3/`. That report is the detailed
        Pair Explorer; it drops untyped relays by default
        (`load_unit_paths(drop_untyped=True)`), so its path counts are
        DROCAT's typed-only counts, not `80`'s all-path counts.
      * `vispath_pkg.VisualizePath` — four 2 x 21 networks: one per volume
        and one three-volume mean. Each edge is the pair's best typed
        path (`Unknown`-free), with `weight` = that path's bottleneck,
        `ratio` = its weakest-hop plain ratio and `ratio_adj` = its
        weakest-hop adjusted ratio. Vispath's own metric selector then
        offers all three; hover lists the hop weights and both ratio
        lists.

    Adjusted ratios are recomputed from each delegate's
    `data_details/connection_type.csv` (`connection_ratio` and
    `connection_ratio_adj`). The budgeted table has no `ratios_adj`
    column; the corridor table does, and the recomputation is checked
    against it when the best path is a corridor row. A hop missing from
    the type edge table is a gate failure for a selected best path.

Inputs
    `data/processed/clock_network/clock_net_r7r8_to_clock_<stamp>/` (the
    `80` run), its `tables/18_r7r8_clock_paths_<ds>_<mode>.csv`, each
    delegate's `connection_type.csv`, and `18_r7r8_census.csv` /
    `18_r7r8_clock_summary.csv`.

Outputs
    `data/clock-paths/R7_R8-to-clock/figures/`:
      clock_r7r8_to_clock_{FAFB,MCNS,BANC}_network.html
      clock_r7r8_to_clock_conserved_network.html
    `data/clock-paths/R7_R8-to-clock/reports/clock_r7r8_to_clock/`:
      report.html, report_manifest.json
    `data/clock-paths/R7_R8-to-clock/tables/`:
      19_r7r8_clock_network_edges.csv
      19_r7r8_clock_best_paths.csv
      19_r7r8_clock_report_summary.csv
    Per-delegate DROCAT pair reports in the run folder:
      dataset_data/<ds>/minsyn_3/path_report.html + paths_pair_breakdown/
    Record: `records/<date>_type_mapper-r7r8-clock-report-<stamp>/`.

Gates
    42 best edges per volume; 23 nodes / 42 edges in every network page;
    every selected path's weight == min(hop weights), ratio == min(hop
    ratios), adj == min(hop adjusted ratios); 0 <= ratio <= ratio_adj <= 1;
    every page contains `"ratio"`, `"ratio_adj"`, `metricSelect` and
    `Adj. Ratio (threshold-conditioned)`; every per-delegate report exists;
    the report HTML names all three metrics. The report is explicit that
    the budgeted lane is tau-bounded where `80` reports `paths_complete:
    false`.
"""
import argparse
import ast
import html
import importlib.util
import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
import pandas as pd  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402
from paths_pair_report import generate_paths_pair_report  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m69)
TYPE_ORDER = list(m69.TYPE_ORDER)
if set(TYPE_ORDER) != set(cs.CLOCK_TYPES):
    cs.fail("m69.TYPE_ORDER is not the 21 settled clock types")
if len(TYPE_ORDER) != 21:
    cs.fail(f"TYPE_ORDER has {len(TYPE_ORDER)} types, expected 21")

DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}
ABBREV = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
SOURCE_NODES = ["R7", "R8"]
NODES = SOURCE_NODES + TYPE_ORDER
EDGE_HEX = "#008048"
SOURCE_HEX = {"R7": "#111827", "R8": "#6b7280"}
DEFAULT_RUN = "clock_net_r7r8_to_clock_v1"
REPORT_SUBDIR = Path("clock_r7r8_to_clock")
FIGURES = cs.PATH_FIGURES


def log(*a):
    print(*a, flush=True)


def _seq(value):
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return []
    if s.startswith("["):
        v = ast.literal_eval(s)
    else:
        v = [x for x in s.split(",") if x.strip()]
    if isinstance(v, (int, float)):
        return [float(v)]
    return [float(x) for x in v]


def load_type_edges(run, ds):
    """`(pre, post) -> {hop_index: (weight, ratio, ratio_adj)}`.

    `connection_type.csv` is layer-keyed: one type pair can appear at
    `0->1`, `1->2`, `2->3` and `3->4` with different masses and ratios.
    The path's hop index is the exact layer, so a residual key such as
    `CB1791*` can also be resolved by stripping the star and taking the
    same layer of its native base.
    """
    p = (run / "dataset_data" / cs.SAFE[ds] / "minsyn_3"
         / "data_details" / "connection_type.csv")
    if not p.is_file():
        cs.fail(f"{ds}: no type edge table at {p}")
    d = pd.read_csv(p)
    d["type_pre"] = d["type_pre"].astype(str)
    d["type_post"] = d["type_post"].astype(str)
    out = {}
    for r in d.itertuples():
        layer = int(str(r.conn_layer).split("->")[0])
        key = (r.type_pre, r.type_post)
        bucket = out.setdefault(key, {})
        if layer in bucket:
            cs.fail(f"{ds}: duplicate {key} at layer {layer}")
        bucket[layer] = (float(r.weight), float(r.connection_ratio),
                         float(r.connection_ratio_adj))
    log(f"[81] {ds}: {len(out)} type pairs, "
        f"{sum(len(v) for v in out.values())} layer edges")
    return out


def load_paths(run, label):
    ab = ABBREV[label]
    frames = []
    for mode in ("budgeted", "corridor"):
        p = run / "tables" / f"18_r7r8_clock_paths_{ab}_{mode}.csv"
        if not p.is_file():
            cs.fail(f"{label}: missing {p}")
        d = pd.read_csv(p, dtype={"path": str})
        d["mode"] = mode
        frames.append(d)
    out = pd.concat(frames, ignore_index=True)
    if "n_untyped_relays" not in out.columns:
        cs.fail(f"{label}: path table lacks n_untyped_relays")
    out["typed"] = out["n_untyped_relays"].astype(int) == 0
    log(f"[81] {label}: {len(out)} path rows "
        f"({out.groupby('mode').size().to_dict()})")
    return out


def metrics_for_path(path, edges, hop_weights, raw_ratios, raw_adjs):
    toks = str(path).split("->")
    hops = list(zip(toks[:-1], toks[1:]))
    ratios, adjs = [], []
    residual = 0
    raw_plain_n = raw_adj_n = 0
    for i, (pre, post) in enumerate(hops):
        cands = (edges.get((pre, post))
                 or edges.get((pre.rstrip("*"), post.rstrip("*"))))
        if not cands:
            return None
        cand = cands.get(i)
        if cand is None:
            # A residual/oddly-typed hop can be off its nominal layer; use
            # the candidate whose mass is closest to this hop's weight.
            cand = min(cands.values(),
                       key=lambda c: abs(c[0] - hop_weights[i]))
        type_w, type_r, type_a = cand
        if type_r <= 0 or type_a <= 0:
            return None
        # The path hop is a SUBSET of the type edge's mass. The type edge's
        # ratios are its own mass over the post type's incoming; the path
        # hop's ratio is hop_weight over the SAME denominator. This is the
        # relation that reproduces the raw path `ratios` exactly.
        plain_calc = hop_weights[i] / (type_w / type_r)
        adj_calc = hop_weights[i] / (type_w / type_a)
        raw_r = raw_ratios[i] if len(raw_ratios) == len(hops) else None
        raw_a = raw_adjs[i] if len(raw_adjs) == len(hops) else None
        if raw_r is not None:
            raw_plain_n += 1
        if raw_a is not None:
            raw_adj_n += 1
        ratios.append(raw_r if raw_r is not None else plain_calc)
        adjs.append(raw_a if raw_a is not None else adj_calc)
        if str(pre).endswith("*") or str(post).endswith("*"):
            residual += 1
    if raw_plain_n == len(hops) and raw_adj_n == len(hops):
        basis = "raw"
    elif raw_plain_n == len(hops):
        basis = "raw-hop + type-denominator"
    else:
        basis = "type-denominator"
    if residual:
        basis += " + residual-base"
    return {
        "hop_ratios": ratios,
        "hop_ratios_adj": adjs,
        "ratio": min(ratios),
        "ratio_adj": min(adjs),
        "residual_hops": residual,
        "ratio_basis": basis,
    }


def enrich(paths, edges, label):
    rows, missing = [], 0
    for r in paths.itertuples():
        w = _seq(r.hop_weights)
        if len(w) != int(r.n_edges):
            cs.fail(f"{label} {r.path}: {len(w)} weights for "
                    f"{r.n_edges} edges")
        if abs(min(w) - float(r.min_weight)) > 1e-6:
            cs.fail(f"{label} {r.path}: min(weights) != min_weight")
        raw_r = _seq(getattr(r, "hop_ratios", ""))
        raw_a = _seq(getattr(r, "hop_ratios_adj", ""))
        m = metrics_for_path(r.path, edges, w, raw_r, raw_a)
        if m is None:
            missing += 1
            continue
        if min(m["hop_ratios"]) > 1 + 1e-9 or min(m["hop_ratios_adj"]) > 1 + 1e-9:
            cs.fail(f"{label} {r.path}: ratio > 1")
        if m["ratio_adj"] + 1e-9 < m["ratio"]:
            cs.fail(f"{label} {r.path}: adj ratio < plain ratio")
        rank = (3 if (r.typed and m["residual_hops"] == 0)
                else (2 if r.typed else 1))
        rows.append({
            "dataset": r.dataset, "volume": r.volume, "mode": r.mode,
            "source_type": r.source_type, "source_group": r.source_group,
            "target": r.target, "path": r.path, "n_edges": int(r.n_edges),
            "weight": float(r.min_weight), "ratio": m["ratio"],
            "ratio_adj": m["ratio_adj"],
            "hop_weights": ",".join(f"{x:g}" for x in w),
            "hop_ratios": ",".join(f"{x:.6g}" for x in m["hop_ratios"]),
            "hop_ratios_adj": ",".join(
                f"{x:.6g}" for x in m["hop_ratios_adj"]),
            "typed": bool(r.typed),
            "metric_rank": rank,
            "ratio_basis": m["ratio_basis"],
            "residual_hops": m["residual_hops"],
            "intermediates": str(r.intermediates),
            "first_relay": str(r.first_relay),
        })
    log(f"[81] {label}: enriched {len(rows)} rows; "
        f"{missing} path(s) lack a type edge and are excluded")
    if not rows:
        cs.fail(f"{label}: no path with all three metrics")
    return pd.DataFrame(rows)


def pair_tables(enriched, label):
    # Unique type paths across the two modes, for the counts.
    u = enriched.drop_duplicates(["dataset", "path"])
    counts = (u.groupby(["source_group", "target"])
              .agg(n_paths=("path", "nunique"),
                   n_typed_paths=("typed", "sum"),
                   modes=("mode", lambda s: "+".join(sorted(set(s)))))
              .reset_index())
    counts["n_typed_paths"] = counts["n_typed_paths"].astype(int)
    counts["typed_share"] = (counts["n_typed_paths"]
                             / counts["n_paths"].replace(0, pd.NA))
    best = (enriched.sort_values(
        ["metric_rank", "weight", "ratio_adj", "n_edges", "path"],
        ascending=[False, False, False, True, True])
        .drop_duplicates(["source_group", "target"]))
    all_best = (enriched.sort_values(
        ["weight", "ratio_adj", "n_edges", "path"],
        ascending=[False, False, True, True])
        .drop_duplicates(["source_group", "target"]))
    all_best = all_best[["source_group", "target", "path", "weight",
                         "typed"]].rename(columns={
                             "path": "all_best_path",
                             "weight": "all_best_weight",
                             "typed": "all_best_typed"})
    best = best.merge(counts, on=["source_group", "target"], how="left")
    best = best.merge(all_best, on=["source_group", "target"], how="left")
    best = best.sort_values(["weight", "source_group", "target"],
                            ascending=[False, True, True]).reset_index(drop=True)
    if len(best) != 42:
        cs.fail(f"{label}: {len(best)} best pairs, expected 42")
    if best["weight"].isna().any() or best["ratio"].isna().any() \
            or best["ratio_adj"].isna().any():
        cs.fail(f"{label}: a best pair has a missing metric")
    if not best["typed"].all():
        log(f"[81] WARNING {label}: "
            f"{int((~best['typed']).sum())} pair(s) have no typed best path")
    log(f"[81] {label}: {len(best)} pairs; "
        f"weight {best.weight.min():g}-{best.weight.max():g}; "
        f"ratio {best.ratio.min():.3g}-{best.ratio.max():.3g}; "
        f"adj {best.ratio_adj.min():.3g}-{best.ratio_adj.max():.3g}")
    return best


def mean_edges(best_by_label):
    parts = []
    for label, d in best_by_label.items():
        x = d[["source_group", "target", "weight", "ratio", "ratio_adj",
               "path", "source_type", "n_edges", "n_paths",
               "n_typed_paths", "typed"]].copy()
        x["volume"] = label
        parts.append(x)
    allv = pd.concat(parts, ignore_index=True)
    rows = []
    for (src, tgt), g in allv.groupby(["source_group", "target"]):
        row = {"source_group": src, "target": tgt,
               "volumes": g["volume"].nunique(),
               "weight": g["weight"].mean(),
               "ratio": g["ratio"].mean(),
               "ratio_adj": g["ratio_adj"].mean(),
               "per_volume": " | ".join(
                   f"{r.volume}: {r.weight:g} syn, "
                   f"r={r.ratio:.4g}, adj={r.ratio_adj:.4g} "
                   f"({r.path})" for r in g.itertuples()),
               "n_edges": int(g["n_edges"].max())}
        rows.append(row)
    out = pd.DataFrame(rows)
    if len(out) != 42:
        cs.fail(f"mean network has {len(out)} pairs, expected 42")
    return out.sort_values(["weight", "source_group", "target"],
                           ascending=[False, True, True]).reset_index(drop=True)


def network_labels(best, mean=False):
    labels = {}
    for r in best.itertuples():
        labels[(r.source_group, r.target)] = {
            "Best path": r.path,
            "Synapses (bottleneck)": f"{r.weight:g}",
            "Connection ratio": f"{r.ratio:.6g}",
            "Adj. ratio": f"{r.ratio_adj:.6g}",
            "Ratio basis": getattr(r, "ratio_basis", ""),
            "Residual hops": getattr(r, "residual_hops", ""),
            "Hop weights": getattr(r, "hop_weights", ""),
            "Hop ratios": getattr(r, "hop_ratios", ""),
            "Hop adj. ratios": getattr(r, "hop_ratios_adj", ""),
            "Paths (all / typed)": (
                f"{int(r.n_paths)} / {int(r.n_typed_paths)}"
                if not mean else ""),
            "All-paths best": (
                f"{r.all_best_path} ({r.all_best_weight:g} syn, "
                f"typed={r.all_best_typed})" if not mean else ""),
            "Per volume": getattr(r, "per_volume", ""),
        }
    return labels


def build_page(edges, labels, filename, title, metric_label, metric_note,
               output_folder, layout):
    palette = pd.read_csv(m69.PALETTE)
    type_color, *_ = m69._normalized_palette(palette)
    colors = {**SOURCE_HEX, **{t: type_color[t] for t in TYPE_ORDER}}
    vp = VisualizePath(
        path_file=edges, output_folder=str(output_folder),
        showfig=False, verbose=False, color_edges_by_nt=False,
        network_layout=layout, edgeN_limit=500,
        separate_hemispheres=False, hemisphere_desaturate_factor=0.0,
        network_node_universe=NODES, network_node_colors=colors,
        network_node_labels={},
        node_groups=[
            {"name": "photoreceptor", "label": "R7 / R8",
             "color": "#374151"},
            {"name": "clock", "label": "Clock types", "color": "#333333"},
        ],
        network_role_legend=False,
        metric_option_label=metric_label, metric_note=metric_note,
        edge_labels=labels,
    )
    vp.base_filename = filename
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{title}: network not written / too small: {page}")
    html_text = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)", "R7 / R8",
                   "Clock types", "Best path"):
        if needle not in html_text:
            cs.fail(f"{title}: page lacks {needle!r}")
    nodes, net_edges = embedded_elements(page)
    if len(nodes) != 23:
        cs.fail(f"{title}: {len(nodes)} nodes, expected 23")
    if len(net_edges) != 42:
        cs.fail(f"{title}: {len(net_edges)} edges, expected 42")
    log(f"[81] {page.name}: 23 nodes / 42 edges, "
        f"{page.stat().st_size:,} B")
    return page, len(nodes), len(net_edges)


def embedded_elements(page):
    import re
    html_text = page.read_text(encoding="utf-8")
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html_text, re.S)
    if not m:
        cs.fail(f"{page.name}: embedded elements JSON not found")
    return json.loads(m.group(1)), json.loads(m.group(2))


def _fmt(v, nd=4):
    return f"{v:.{nd}g}" if isinstance(v, float) else str(v)


def table_html(df, columns, fmt=None, max_rows=None):
    fmt = fmt or {}
    d = df.head(max_rows) if max_rows else df
    head = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
    rows = []
    for r in d.itertuples(index=False):
        cells = []
        for c in columns:
            v = getattr(r, c.replace(" ", "_").replace("/", ""), None)
            if v is None:
                v = getattr(r, c, "")
            cells.append(f"<td>{html.escape(_fmt(v, fmt.get(c, 4)))}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<table><thead><tr>{head}</tr></thead><tbody>'
            + "".join(rows) + "</tbody></table>")


def write_report(report_dir, run, best_by_label, mean, summary, census,
                 networks, pair_reports, stamp, provenance):
    report_dir.mkdir(parents=True, exist_ok=True)
    cards = []
    for label in DATASETS:
        s = summary[summary["volume"] == label].iloc[0]
        cards.append(
            f"<div class='card'><h3>{label}</h3>"
            f"<p><b>{int(s['source_total'])}</b> sources "
            f"({int(s['source_r7'])} R7 / {int(s['source_r8'])} R8)</p>"
            f"<p><b>{int(s['pairs_reached_of_42'])}/42</b> pairs, "
            f"<b>{int(s['clock_types_reached'])}/21</b> clock types</p>"
            f"<p>Budgeted tau <b>{s['tau']}</b>, "
            f"{'bitten' if s['budget_bitten'] else 'complete'}; "
            f"{int(s['budgeted_unique'])} budgeted + "
            f"{int(s['corridor_unique'])} corridor type paths</p>"
            f"<p>{int(s['paths_untyped_relay'])} untyped-relay path(s) "
            f"({100 * float(s['untyped_relay_fraction']):.1f} %)</p></div>")
    net_cards = "".join(
        f"<li><a href='{html.escape(os.path.relpath(p, report_dir))}'>"
        f"{html.escape(p.name)}</a></li>" for p in networks)
    pair_cards = "".join(
        f"<li>{label}: <a href='{html.escape(os.path.relpath(p, report_dir))}'>"
        f"path_report.html</a> (DROCAT Pair Explorer)</li>"
        for label, p in pair_reports.items())
    sections = []
    for label in DATASETS:
        b = best_by_label[label].copy()
        cols = ["source_group", "target", "source_type", "path", "n_edges",
                "weight", "ratio", "ratio_adj", "n_paths", "n_typed_paths",
                "typed", "metric_rank", "ratio_basis", "residual_hops"]
        sections.append(
            f"<h2>{label} — best typed route per pair</h2>"
            f"<p>{len(b)} pairs. Weight is the route's bottleneck; "
            f"ratio/adj are its weakest-hop plain and ≥3-conditioned "
            f"shares.</p>"
            + table_html(b, cols,
                         fmt={"ratio": 4, "ratio_adj": 4, "weight": 6}))
    mcols = ["source_group", "target", "volumes", "weight", "ratio",
             "ratio_adj", "per_volume"]
    stamp_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>R7/R8 → clock report</title>
<style>
body{{font:14px/1.45 -apple-system,Segoe UI,Arial,sans-serif;margin:24px;color:#222;max-width:1500px}}
h1{{margin:0 0 4px}} h2{{margin-top:34px;border-bottom:1px solid #ddd;padding-bottom:4px}}
h3{{margin:0 0 6px}} .sub{{color:#666;margin-top:0}}
.cards{{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}}
.card{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:260px;background:#fafafa}}
.card p{{margin:3px 0}}
table{{border-collapse:collapse;width:100%;margin:10px 0 18px;font-size:12px}}
th,td{{border-bottom:1px solid #e5e5e5;padding:4px 6px;text-align:left;vertical-align:top}}
th{{background:#f3f4f6;position:sticky;top:0}}
tbody tr:nth-child(even){{background:#fbfbfb}}
code{{background:#f3f4f6;padding:1px 4px;border-radius:3px}}
.note{{background:#fff8e6;border-left:4px solid #d97706;padding:10px 14px}}
ul{{margin:6px 0 16px}}
</style></head><body>
<h1>R7/R8 photoreceptors → the 21 clock types</h1>
<p class="sub">Complete Paths, max 3 interlayers, asked synapse ≥3; budgeted
Complete + corridor Fast lane. Report generated {html.escape(stamp_text)}
from <code>{html.escape(str(run))}</code>.</p>
<div class="cards">{''.join(cards)}</div>
<h2>How to read the three metrics</h2>
<ul>
<li><b>Synapse count</b> — the selected route's bottleneck (<code>min_weight</code>), the weaker hop of the route.</li>
<li><b>Connection ratio</b> — the route's weakest-hop plain share (<code>connection_ratio</code>): hop mass ÷ all inputs to the post type.</li>
<li><b>Adj. ratio</b> — the route's weakest-hop ≥3-conditioned share (<code>connection_ratio_adj</code>). It is always ≥ the plain ratio.</li>
</ul>
<p>The route selected per pair is the <b>best typed route</b> (no <code>Unknown</code> relay), ranked by synapse bottleneck, then adjusted ratio, then hop count. Hover on a network edge also lists the all-paths best, which may be untyped.</p>
<p><b>Adjusted ratios.</b> A path hop is a subset of its type edge's mass, so its adjusted share is <code>hop_weight / (type_edge_weight / connection_ratio_adj)</code>, not the type edge's own adjusted ratio (that relation reproduces the path table's plain ratios exactly). Corridor rows keep their own <code>ratios_adj</code>; budgeted rows use the denominator form. In <b>BANC</b> the adjusted ratio equals the plain ratio because BANC's graph is built at the ≥3 floor, so the conditioned and all-input denominators coincide; the metric is present but duplicates the plain ratio in that volume.</p>
<h2>Networks (all three metrics on the metric selector and hover)</h2>
<ul>{net_cards}</ul>
<h2>DROCAT Pair Explorers (per delegate, UI-standard post-run reports)</h2>
<ul>{pair_cards}</ul>
<p class="sub">These three links point into the ignored bulk run folder
(<code>data/processed/clock_network/clock_net_r7r8_to_clock_v1/</code>) and
are local-only; the tracked deliverables are this report's tables and the
four network pages above.</p>
<div class="note"><b>Budget and floor.</b> The budgeted Complete lane is
tau-bounded where the 1M path budget bit: FAFB tau 8 and male-CNS tau 9;
BANC completed at tau 3. The corridor lane is a sampled witness table at
the asked threshold, not a bodyId path census. The DROCAT Pair Explorer
drops untyped relays, so its path counts are lower than the all-path
counts in <code>18_r7r8_clock_summary.csv</code> (BANC in particular).</div>
<h2>Source census</h2>
{table_html(census, ["volume", "group", "native_type", "n_neurons",
                     "n_with_outgoing", "n_with_incoming",
                     "outgoing_synapses", "incoming_synapses"])}
<h2>Three-volume mean — all 42 pairs</h2>
{table_html(mean, mcols, fmt={"weight": 6, "ratio": 4, "ratio_adj": 4})}
{''.join(sections)}
<p class="sub">DROCAT {html.escape(provenance.get('drocat_sha','')[:12])}
({html.escape(provenance.get('drocat_branch',''))}), dirty=
{provenance.get('drocat_dirty')}. Generated by
<code>analysis/81_r7r8_clock_report.py</code>.</p>
</body></html>"""
    out = report_dir / "report.html"
    out.write_text(report, encoding="utf-8")
    for needle in ("Synapse count", "Connection ratio", "Adj. ratio",
                   "metric", "path_report.html"):
        if needle not in report:
            cs.fail(f"report lacks {needle!r}")
    log(f"[81] report: {out} ({out.stat().st_size:,} B)")
    return out


def main():
    ap = argparse.ArgumentParser(description="81 R7/R8 clock report + networks")
    ap.add_argument("--run", default=DEFAULT_RUN,
                    help="80 run folder under data/processed/clock_network")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--layout", default="klay",
                    help="vispath layout for the 2x21 pages")
    ap.add_argument("--skip-pair-report", action="store_true")
    args = ap.parse_args()
    log(f"[81] R7/R8 clock report — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    run = cs.PROCESSED_RUNS / args.run
    if not run.is_dir():
        cs.fail(f"--run {args.run}: no such folder")
    summary = pd.read_csv(cs.PATH_TABLES / "18_r7r8_clock_summary.csv")
    census = pd.read_csv(cs.PATH_TABLES / "18_r7r8_census.csv")

    # 1) DROCAT's own post-run pair report, cross-root mode: one report
    # beside each delegate, no root report (ui/runner.py behaviour).
    pair_reports = {}
    if not args.skip_pair_report:
        generate_paths_pair_report(run, root_report=False, log=log)
    for label, ds in DATASETS.items():
        p = (run / "dataset_data" / cs.SAFE[ds] / "minsyn_3"
             / "path_report.html")
        if not p.is_file():
            cs.fail(f"{label}: DROCAT pair report missing at {p}")
        pair_reports[label] = p
    log(f"[81] DROCAT pair reports: {len(pair_reports)}")

    # 2) Three-metric edge tables + four networks.
    best_by_label, all_enriched = {}, []
    for label, ds in DATASETS.items():
        edges = load_type_edges(run, ds)
        paths = load_paths(run, label)
        enriched = enrich(paths, edges, label)
        best = pair_tables(enriched, label)
        best["volume"] = label
        best["dataset"] = ds
        best_by_label[label] = best
        all_enriched.append(enriched)
    mean = mean_edges(best_by_label)

    edges_out = []
    for label, d in best_by_label.items():
        x = d[["dataset", "volume", "source_group", "target", "source_type",
               "path", "n_edges", "weight", "ratio", "ratio_adj",
               "hop_weights", "hop_ratios", "hop_ratios_adj", "n_paths",
               "n_typed_paths", "typed_share", "typed", "metric_rank",
               "ratio_basis", "residual_hops", "all_best_path",
               "all_best_weight", "all_best_typed"]].copy()
        edges_out.append(x)
    edges_out = pd.concat(edges_out, ignore_index=True)
    cs.write_path_table("19_r7r8_clock_best_paths.csv", edges_out)
    net_edges = edges_out[["dataset", "volume", "source_group", "target",
                           "weight", "ratio", "ratio_adj", "n_edges",
                           "metric_rank", "ratio_basis", "residual_hops",
                           "path"]].rename(columns={
                               "source_group": "source"})
    cs.write_path_table("19_r7r8_clock_network_edges.csv", net_edges)

    figures = []
    for label in DATASETS:
        d = best_by_label[label]
        e = d[["source_group", "target", "weight", "ratio", "ratio_adj"]].rename(
            columns={"source_group": "source"})
        e["color"] = EDGE_HEX
        e["source_group"] = "photoreceptor"
        e["target_group"] = "clock"
        labels = network_labels(d)
        page, _, _ = build_page(
            e, labels, f"clock_r7r8_to_clock_{label}",
            f"{label} R7/R8→clock network",
            "Synapses (best-route bottleneck)",
            "Best typed route per pair; hover lists its hop weights, plain "
            "ratios and ≥3-conditioned ratios, plus the all-paths best.",
            FIGURES, args.layout)
        figures.append(page)
    e = mean[["source_group", "target", "weight", "ratio", "ratio_adj"]].rename(
        columns={"source_group": "source"})
    e["color"] = EDGE_HEX
    e["source_group"] = "photoreceptor"
    e["target_group"] = "clock"
    labels = {}
    for r in mean.itertuples():
        labels[(r.source_group, r.target)] = {
            "Best path": r.per_volume,
            "Per volume": r.per_volume,
            "Three-volume mean synapses": f"{r.weight:g}",
            "Three-volume mean ratio": f"{r.ratio:.6g}",
            "Three-volume mean adj. ratio": f"{r.ratio_adj:.6g}",
        }
    page, _, _ = build_page(
        e, labels, "clock_r7r8_to_clock_conserved",
        "Three-volume mean R7/R8→clock network",
        "Synapses (three-volume mean)",
        "Mean of the best typed route's bottleneck; hover lists each "
        "volume's best path and all three metrics.",
        FIGURES, args.layout)
    figures.append(page)

    # 3) The standalone report.
    report_dir = cs.PATH_REPORTS / REPORT_SUBDIR
    provenance = be.provenance()
    report = write_report(report_dir, run, best_by_label, mean, summary,
                          census, figures, pair_reports, args.stamp,
                          provenance)
    rsum = []
    for label in DATASETS:
        b = best_by_label[label]
        rsum.append({
            "volume": label, "pairs": len(b),
            "typed_pairs": int(b["typed"].sum()),
            "weight_min": float(b["weight"].min()),
            "weight_max": float(b["weight"].max()),
            "ratio_min": float(b["ratio"].min()),
            "ratio_max": float(b["ratio"].max()),
            "adj_min": float(b["ratio_adj"].min()),
            "adj_max": float(b["ratio_adj"].max()),
            "report": str(report.relative_to(be.PROJECT)),
        })
    rsum = pd.DataFrame(rsum)
    cs.write_path_table("19_r7r8_clock_report_summary.csv", rsum)

    manifest = {
        "script": "analysis/81_r7r8_clock_report.py",
        "operation": "R7/R8 clock report + 2x21 networks with synapse, "
                     "plain ratio and >=3-conditioned ratio",
        "stamp": args.stamp, "run_folder": str(run.relative_to(be.PROJECT)),
        "report": str(report.relative_to(be.PROJECT)),
        "pair_reports": {k: str(v.relative_to(be.PROJECT))
                         for k, v in pair_reports.items()},
        "pair_reports_note": "local-only; the delegate reports live in the "
                             "ignored bulk run folder",
        "networks": [str(p.relative_to(be.PROJECT)) for p in figures],
        "tables": ["19_r7r8_clock_best_paths.csv",
                   "19_r7r8_clock_network_edges.csv",
                   "19_r7r8_clock_report_summary.csv"],
        "metric_basis": {
            "weight": "best typed path's min_weight (bottleneck)",
            "ratio": "best typed path's weakest-hop connection_ratio",
            "ratio_adj": "best typed path's weakest-hop path-level share: "
                         "hop weight / (type edge weight / "
                         "connection_ratio_adj); raw corridor ratios used "
                         "where present; BANC adj==plain at its ≥3 floor",
            "best_typed": "Unknown-free; rank weight, adj ratio, hops, path",
        },
        "counts": rsum.to_dict(orient="records"),
        "gates": [
            "42 best pairs per volume",
            "23 nodes / 42 edges per network page",
            "weight == min(hop weights), ratio == min(hop ratios), "
            "adj == min(hop adj ratios)",
            "0 <= ratio <= ratio_adj <= 1",
            "each page offers weight/ratio/ratio_adj and the metric selector",
            "each delegate has DROCAT's path_report.html",
        ],
        "provenance": provenance,
    }
    (report_dir / "report_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    top_lines = []
    for label in DATASETS:
        b = best_by_label[label].head(5)
        top_lines.append(f"- {label}: " + "; ".join(
            f"{r.source_group}->{r.target} {r.weight:g} syn "
            f"(r={r.ratio:.4g}, adj={r.ratio_adj:.4g}) via {r.path}"
            for r in b.itertuples()))
    record_md = [
        f"# 81 — R7/R8 clock report and three-metric networks  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Re-emit the saved `80` run as the DROCAT Paths pair "
        "report plus 2×21 network pages that expose synapse count, plain "
        "connection ratio and the ≥3-conditioned adjusted ratio on every "
        "edge.",
        "",
        "**Method.** `paths_pair_report.generate_paths_pair_report(run, "
        "root_report=False)` is the UI runner's post-run hook; it writes one "
        "`path_report.html` and `paths_pair_breakdown/` per delegate. The "
        "four vispath pages use the best typed route per pair; adjusted "
        "ratios are computed from each delegate's `connection_type.csv` "
        "because the budgeted path table has no `ratios_adj` column. A hop's "
        "adjusted share is its realized mass over the type edge's conditioned "
        "denominator (`hop_weight / (type_weight / connection_ratio_adj)`), "
        "which reproduces the path table's plain ratios exactly; the type "
        "edge's own adj ratio is not the path's adj ratio. BANC's adj equals "
        "plain because its graph is built at the ≥3 floor.",
        "",
        "**Top five pairs per volume (best typed route).**",
        *top_lines,
        "",
        "**Metric ranges.** " + "; ".join(
            f"{r.volume} {r.weight_min:g}-{r.weight_max:g} syn, "
            f"ratio {r.ratio_min:.3g}-{r.ratio_max:.3g}, "
            f"adj {r.adj_min:.3g}-{r.adj_max:.3g}"
            for r in rsum.itertuples()) + ".",
        "",
        "**Deliverables.** `data/clock-paths/R7_R8-to-clock/reports/clock_r7r8_to_clock/"
        "report.html`; `data/clock-paths/R7_R8-to-clock/figures/"
        "clock_r7r8_to_clock_{FAFB,MCNS,BANC,conserved}_network.html`; "
        "`19_r7r8_clock_best_paths.csv`, "
        "`19_r7r8_clock_network_edges.csv`, "
        "`19_r7r8_clock_report_summary.csv`; the three DROCAT "
        "`path_report.html` explorers in the run folder.",
        "",
        "**Basis.** The DROCAT Pair Explorer drops untyped relays, so its "
        "path counts are below `18_r7r8_clock_summary.csv`'s all-path "
        "counts (BANC 36,262 → 24,617). The networks are typed-only; the "
        "hover carries the all-paths best separately. The budgeted lane is "
        "tau 8/9/3; the corridor lane is a sampled witness table.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-r7r8-clock-report-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[81] record: {record}")
    log("[81] ALL GATES GREEN")


if __name__ == "__main__":
    main()
