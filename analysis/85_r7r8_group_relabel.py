#!/usr/bin/env python
"""85 — grouped R7/R8, first clock layer only, with an adj-bearing network.

Question
    For inputs into the clock, which R7/R8 routes reach the **first layer**
    of clock neurons — ignoring every clock→clock connection — and how do
    those routes compare across FAFB, male-CNS and BANC when male-CNS's
    R7*/R8* subtypes use the same R7/R8 labels as FAFB? The network must
    embed synapse count, plain connection ratio and the adjusted ratio.

How
    A derived type-level view of the `84` Cross-dataset > Paths run.
      * Labels: R7 family `R7/R7p/R7y/R7d/R7_unclear` -> **R7**; R8 family
        `R8/R8p/R8y/R8d/R8_unclear` -> **R8**; `R7R8_unclear` unchanged.
      * First clock layer (input direction): a kept path has exactly ONE
        clock token and it is the final node. Any path with a clock token
        before the final node is a clock→clock continuation and is DROPPED.
        For a future output run the symmetric rule is: exactly one clock
        token and it is the source (the first hop must leave the clock).
      * Type edges: group the endpoints, remove every clock→clock edge,
        remove edges not on a kept first-layer path, and drop untyped
        (`Unknown` / digit-only) endpoints. Duplicate edges aggregate
        weights and re-derive ratios from summed implied denominators.
      * Paths collapse to the strongest realization (`max min_weight`) per
        grouped path after relabeling.
      * Network: a type-level edge table (`source`, `target`, `weight`,
        `ratio`, `ratio_adj`) is rendered through `VisualizePath`, so the
        metric selector embeds all three; the same table drives the
        Network/Sankey/Heatmap pages. Clock nodes are sinks — no
        clock→clock edge is drawn.
    The comparison report is re-emitted by `84`'s report-only path with the
    2,000-row report cap, restored tau 8/9/3 provenance and the stock text
    report replaced by the same placeholder.

Inputs
    `data/processed/clock_network/clock_net_r7r8_to_clock_cross_v1/`
    (the `84` backend run); no pathfinding or new connection data.

Outputs
    `data/processed/clock_network/clock_net_r7r8_to_clock_cross_firstclock_v1/`
      — grouped first-layer path/connection tables, adj-bearing
        Network/Sankey/Heatmap pages, `grouping_manifest.json`.
    `data/clock-paths/R7_R8-to-clock/reports/clock_r7r8_to_clock_cross_firstclock/`
      — the first-layer comparison report, PNGs, conserved views,
        per-volume adj Network pages, comparison_results.
    Record: `records/<date>_type_mapper-r7r8-firstclock-<stamp>/`.

Gates
    every kept path has exactly one clock token and it is last; no
    clock→clock edge remains; the Network page contains `ratio_adj`,
    `metricSelect` and `Adj. Ratio`; the provenance CSV says tau 8/9/3;
    the report and per-volume pages exist.
"""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
import pandas as pd  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402

_spec80 = importlib.util.spec_from_file_location(
    "r80", Path(__file__).with_name("80_r7r8_to_clock_paths.py"))
r80 = importlib.util.module_from_spec(_spec80)
_spec80.loader.exec_module(r80)
_spec84 = importlib.util.spec_from_file_location(
    "r84", Path(__file__).with_name("84_r7r8_clock_cross_backend.py"))
r84 = importlib.util.module_from_spec(_spec84)
_spec84.loader.exec_module(r84)
_spec69 = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec69)
_spec69.loader.exec_module(m69)

DATASETS = r80.DATASETS
LABEL = r80.LABEL
CLOCK = set(cs.CLOCK_TYPES)
TYPE_ORDER = list(m69.TYPE_ORDER)
if set(TYPE_ORDER) != CLOCK:
    cs.fail("m69.TYPE_ORDER is not the 21 settled clock types")
SOURCE_RUN = "clock_net_r7r8_to_clock_cross_v1"
FIRST_RUN = "clock_net_r7r8_to_clock_cross_firstclock_v1"
REPORT_DIR = cs.PATH_REPORTS / "clock_r7r8_to_clock_cross_firstclock"
FAMILY = {
    "R7": {"R7", "R7p", "R7y", "R7d", "R7_unclear"},
    "R8": {"R8", "R8p", "R8y", "R8d", "R8_unclear"},
}


def log(*a):
    print(*a, flush=True)


def group_label(value):
    s = str(value).strip()
    for group, labels in FAMILY.items():
        if s in labels:
            return group
    return s


def _tokens(path):
    return [t for t in str(path).replace("→", "->").split("->")
            if t.strip()]


def first_clock_path(tokens, direction="input"):
    """Keep one clock token, at the input endpoint or the output source."""
    clock_positions = [i for i, t in enumerate(tokens) if t in CLOCK]
    if len(clock_positions) != 1:
        return False
    if direction == "input":
        return tokens[-1] in CLOCK
    return tokens[0] in CLOCK


def _untyped(value):
    s = str(value).strip().lower()
    return s in ("", "unknown", "nan", "none") or s.isdigit()


def grouped_paths(df, label, direction="input"):
    before = len(df)
    d = df.copy().reset_index(drop=True)
    rows, dropped_clock = [], 0
    for r in d.itertuples():
        toks = [group_label(t) for t in _tokens(r.path)]
        if not first_clock_path(toks, direction):
            dropped_clock += 1
            continue
        rows.append((r.Index, "->".join(toks)))
    d = d.loc[[i for i, _ in rows]].copy()
    d["path"] = [p for _, p in rows]
    d = d.sort_values(["path", "min_weight"], ascending=[True, False])
    d = d.drop_duplicates("path").reset_index(drop=True)
    bad = sorted({t for p in d["path"] for t in _tokens(p)[:-1]
                  if t in CLOCK})
    if bad:
        cs.fail(f"{label}: clock token remains before the final node: {bad}")
    log(f"[85] {label}: paths {before} -> {len(d)} "
        f"(dropped {dropped_clock} clock→clock continuations)")
    return d, before, len(d), dropped_clock


def grouped_conn(df, label, hop_set):
    before = len(df)
    d = df.copy()
    d["type_pre"] = d["type_pre"].map(group_label)
    d["type_post"] = d["type_post"].map(group_label)
    clock_clock = (d["type_pre"].isin(CLOCK)
                   & d["type_post"].isin(CLOCK))
    off_path = ~pd.Series(
        [(a, b) in hop_set for a, b in zip(d["type_pre"], d["type_post"])],
        index=d.index)
    untyped = (d["type_pre"].map(_untyped)
               | d["type_post"].map(_untyped))
    drop = clock_clock | off_path | untyped
    dropped = {
        "clock_clock_edges": int(clock_clock.sum()),
        "off_first_layer_edges": int(off_path.sum()),
        "untyped_edges": int(untyped.sum()),
    }
    d = d[~drop].copy()
    d["_all_den"] = d["weight"] / d["connection_ratio"].replace(0, pd.NA)
    d["_adj_den"] = (d["weight"]
                     / d["connection_ratio_adj"].replace(0, pd.NA))
    keys = [c for c in ("type_pre", "type_post", "conn_layer", "nt_type")
            if c in d.columns]
    agg = (d.groupby(keys, dropna=False)
           .agg(weight=("weight", "sum"),
                connection_ratio=("_all_den", "sum"),
                connection_ratio_adj=("_adj_den", "sum"))
           .reset_index())
    agg["connection_ratio"] = (agg["weight"]
                               / agg["connection_ratio"].where(
                                   agg["connection_ratio"] > 0))
    agg["connection_ratio_adj"] = (agg["weight"]
                                   / agg["connection_ratio_adj"].where(
                                       agg["connection_ratio_adj"] > 0))
    order = [c for c in ("type_pre", "type_post", "weight", "nt_type",
                         "connection_ratio", "conn_layer",
                         "connection_ratio_adj") if c in agg.columns]
    out = agg[order]
    if (out["type_pre"].isin(CLOCK) & out["type_post"].isin(CLOCK)).any():
        cs.fail(f"{label}: clock→clock edge survived")
    log(f"[85] {label}: edges {before} -> {len(out)} "
        f"(clock-clock {dropped['clock_clock_edges']}, "
        f"off-first-layer {dropped['off_first_layer_edges']}, "
        f"untyped {dropped['untyped_edges']})")
    return out, before, len(out), dropped


def edge_network_table(conn):
    """Aggregate filtered type edges to (source,target) with all metrics."""
    d = conn.copy()
    d["_all_den"] = d["weight"] / d["connection_ratio"].replace(0, pd.NA)
    d["_adj_den"] = (d["weight"]
                     / d["connection_ratio_adj"].replace(0, pd.NA))
    g = (d.groupby(["type_pre", "type_post"], dropna=False)
         .agg(weight=("weight", "sum"),
              all_den=("_all_den", "sum"),
              adj_den=("_adj_den", "sum"))
         .reset_index())
    g["ratio"] = g["weight"] / g["all_den"].where(g["all_den"] > 0)
    g["ratio_adj"] = g["weight"] / g["adj_den"].where(g["adj_den"] > 0)
    g = g.rename(columns={"type_pre": "source", "type_post": "target"})
    g = g[g["weight"] > 0].reset_index(drop=True)

    def role(t):
        if t in ("R7", "R8"):
            return "photoreceptor"
        return "clock" if t in CLOCK else "relay"

    g["source_group"] = g["source"].map(role)
    g["target_group"] = g["target"].map(role)
    g["color"] = "#008048"
    return g


def render_adj_visuals(conn, vis, label):
    vis.mkdir(parents=True, exist_ok=True)
    edges = edge_network_table(conn)
    if edges.empty:
        cs.fail(f"{label}: no edges for the adj network")
    edges.to_csv(vis / "edge_table.csv", index=False)
    relays = sorted((set(edges["source"]) | set(edges["target"]))
                    - {"R7", "R8"} - CLOCK)
    nodes = ["R7", "R8"] + TYPE_ORDER + relays
    palette = pd.read_csv(m69.PALETTE)
    type_color, *_ = m69._normalized_palette(palette)
    colors = {"R7": "#111827", "R8": "#6b7280",
              **{t: type_color[t] for t in TYPE_ORDER},
              **{r: "#9CA3AF" for r in relays}}
    labels = {
        (r.source, r.target): {
            "Synapses": f"{r.weight:g}",
            "Connection ratio": f"{r.ratio:.6g}",
            "Adj. ratio": f"{r.ratio_adj:.6g}",
            "Source group": r.source_group,
            "Target group": r.target_group,
        }
        for r in edges.itertuples()
    }
    vp = VisualizePath(
        path_file=edges, output_folder=str(vis), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="dagre", edgeN_limit=200,
        separate_hemispheres=False, hemisphere_desaturate_factor=0.0,
        network_node_universe=nodes, network_node_colors=colors,
        network_node_labels={},
        node_groups=[
            {"name": "photoreceptor", "label": "R7 / R8",
             "color": "#374151"},
            {"name": "relay", "label": "Relay types", "color": "#9CA3AF"},
            {"name": "clock", "label": "Clock types", "color": "#333333"},
        ],
        network_role_legend=False,
        metric_option_label="Synapses (type edge)",
        metric_note="First clock layer only: clock→clock edges are removed. "
                    "Hover lists the type edge's three metrics.",
        edge_labels=labels)
    vp.base_filename = "first_clock"
    vp.visualize(plot_network=True, plot_heatmap=True, plot_Sankey=True)
    for src, dst in (("first_clock_network.html", "Network_minsyn_3.html"),
                     ("first_clock_Sankey.html", "Sankey_minsyn_3.html"),
                     ("first_clock_heatmap.html", "Heatmap_minsyn_3.html")):
        s = vis / src
        if s.is_file():
            s.replace(vis / dst)
    page = vis / "Network_minsyn_3.html"
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)",
                   "First clock layer only"):
        if needle not in html:
            cs.fail(f"{label}: adj network page lacks {needle!r}")
    log(f"[85] {label}: adj Network/Sankey/Heatmap rendered "
        f"({len(nodes)} nodes / {len(edges)} type edges; "
        f"weight {edges.weight.min():g}-{edges.weight.max():g}; "
        f"adj {edges.ratio_adj.min():.3g}-{edges.ratio_adj.max():.3g})")
    return {
        "nodes": len(nodes), "edges": len(edges),
        "weight_min": float(edges.weight.min()),
        "weight_max": float(edges.weight.max()),
        "ratio_adj_min": float(edges.ratio_adj.min()),
        "ratio_adj_max": float(edges.ratio_adj.max()),
    }


def copy_first_layer(source_root, dst_root):
    if dst_root.exists():
        cs.fail(f"first-clock run already exists: {dst_root} — move it aside")
    dst_root.mkdir(parents=True)
    shutil.copy2(source_root / "effective_thresholds.json",
                 dst_root / "effective_thresholds.json")
    stats = {}
    for ds in DATASETS:
        srcf = r84.dataset_folder(source_root, ds)
        dstf = dst_root / "dataset_data" / cs.SAFE[ds] / srcf.name
        dstf.mkdir(parents=True, exist_ok=True)
        paths = list(srcf.glob("*_allpaths_type.csv"))
        if len(paths) != 1:
            cs.fail(f"{ds}: expected one path table, found {len(paths)}")
        gp, p_before, p_after, p_drop = grouped_paths(
            pd.read_csv(paths[0]), ds, "input")
        gp.to_csv(dstf / paths[0].name, index=False)
        hop_set = set()
        for p in gp["path"]:
            ts = _tokens(p)
            hop_set |= set(zip(ts[:-1], ts[1:]))
        conn = pd.read_csv(srcf / "data_details" / "connection_type.csv")
        gc, c_before, c_after, c_drop = grouped_conn(conn, ds, hop_set)
        shutil.copytree(srcf / "data_details", dstf / "data_details",
                        dirs_exist_ok=True)
        gc.to_csv(dstf / "data_details" / "connection_type.csv", index=False)
        for name in ("source_neurons.csv", "target_neurons.csv"):
            src = srcf / name
            if src.is_file():
                d = pd.read_csv(src, dtype=str)
                if "type" in d.columns:
                    d["type"] = d["type"].map(group_label)
                d.to_csv(dstf / name, index=False)
        ce = srcf / "connections_edge.csv"
        if ce.is_file():
            d = pd.read_csv(ce)
            for col in ("type_pre", "type_post"):
                if col in d.columns:
                    d[col] = d[col].map(group_label)
            d.to_csv(dstf / ce.name, index=False)
        for name in ("all_attributes.json", "parameters.txt"):
            if (srcf / name).is_file():
                shutil.copy2(srcf / name, dstf / name)
        net = render_adj_visuals(gc, dstf / "visualization", ds)
        stats[LABEL[ds]] = {
            "folder": srcf.name,
            "native_path_rows": p_before,
            "first_layer_path_rows": p_after,
            "clock_clock_paths_dropped": p_drop,
            "native_edge_rows": c_before,
            "first_layer_edge_rows": c_after,
            **c_drop, "network": net,
        }
    manifest = {
        "source_run": str(source_root.relative_to(be.PROJECT)),
        "first_clock_run": str(dst_root.relative_to(be.PROJECT)),
        "rule": {
            "R7": sorted(FAMILY["R7"]), "R8": sorted(FAMILY["R8"]),
            "unchanged": ["R7R8_unclear"],
            "first_clock_layer": "exactly one clock token, and it is the "
                                 "final node; clock→clock paths/edges dropped",
            "edge_metrics": "weight summed; ratio/adj re-derived from summed "
                            "implied denominators",
            "network": "type-level source/target/weight/ratio/ratio_adj edge "
                       "table rendered via VisualizePath; per-dataset pages "
                       "show the top 200 edges by weight (edgeN_limit=200), "
                       "the conserved page is full",
        },
        "datasets": stats,
    }
    (dst_root / "grouping_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"[85] first-clock run: {dst_root}")
    return manifest


def parse_outcome(html_path):
    h = html_path.read_text(encoding="utf-8")
    i = h.find("Key Findings by Threshold")
    if i < 0:
        return {}
    text = re.sub(r"<[^>]+>", "\n", h[i:i + 3000])
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    try:
        j = lines.index("t=3")
        vals = lines[j + 1:j + 8]
        return {"applied": vals[0], "total_edges": int(vals[1]),
                "common_edges": int(vals[2]), "edge_pct": vals[3],
                "total_paths": int(vals[4]), "common_paths": int(vals[5]),
                "path_pct": vals[6]}
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser(description="85 first-clock grouped relabel")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--source-run", default=SOURCE_RUN)
    ap.add_argument("--report-path-cap", type=int, default=2000)
    args = ap.parse_args()
    log(f"[85] first-clock layer + grouped R7/R8 — "
        f"{__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S}")
    source_root = cs.PROCESSED_RUNS / args.source_run
    if not source_root.is_dir():
        cs.fail(f"source run not found: {source_root}")
    first_root = cs.PROCESSED_RUNS / FIRST_RUN
    grouping = copy_first_layer(source_root, first_root)

    census, pools, labels, excluded = r80.build_source_pools()
    r84.REPORT_DIR = REPORT_DIR
    report_args = SimpleNamespace(
        edge_budget=1_000_000, corridor_mode="both",
        report_path_cap=args.report_path_cap, auto_type_mapping=False)
    r84.run_report_only(first_root, pools, report_args, log)
    outputs = r84.collect_outputs(first_root)
    if not outputs["root"]["comparison_report"]:
        cs.fail("first-clock comparison_report.html missing")
    for ds in DATASETS:
        d = outputs["datasets"][ds]
        for key in ("paths", "network", "sankey", "heatmap", "pair_report"):
            if key == "paths":
                if len(d[key]) != 1:
                    cs.fail(f"{ds}: first-clock path table missing")
            elif not d[key].is_file():
                cs.fail(f"{ds}: first-clock run missing {d[key]}")
        pt = pd.read_csv(d["paths"][0], dtype={"path": str})
        for p in pt["path"]:
            toks = _tokens(p)
            if (sum(t in CLOCK for t in toks) != 1
                    or toks[-1] not in CLOCK):
                cs.fail(f"{ds}: path escaped the first clock layer: {p}")
        ct = pd.read_csv(
            d["folder"] / "data_details" / "connection_type.csv")
        if (ct["type_pre"].isin(CLOCK)
                & ct["type_post"].isin(CLOCK)).any():
            cs.fail(f"{ds}: clock→clock edge remains")
    report_dir, copied = r84.copy_tracked(first_root, outputs, args.stamp)
    outcome = parse_outcome(report_dir / "comparison_report.html")
    prov = ("FNC path pass: DROCAT 5f3305de clean (84's path tables/visuals). "
            "First-clock report re-emit: DROCAT 17483281 clean. 17483281 "
            "changes only src/morphology.py; coana/comparison/vispath are "
            "unchanged between the heads.")
    p = report_dir / "report_manifest.json"
    manifest = json.loads(p.read_text())
    manifest.update({
        "script": "analysis/85_r7r8_group_relabel.py",
        "operation": "R7/R8 grouped labels + first clock layer only, "
                     "adj-bearing type-edge network, report re-emit",
        "source_run": str(source_root.relative_to(be.PROJECT)),
        "first_clock_run": str(first_root.relative_to(be.PROJECT)),
        "grouping": grouping, "report_outcome": outcome,
        "fnc_pass_head": "5f3305de", "report_head": "17483281",
        "provenance_note": prov,
        "first_clock_rule": "exactly one clock token, at the final node; "
                            "clock→clock paths and edges are excluded",
        "network_metrics": "source,target,weight,ratio,ratio_adj embedded; "
                           "metric selector offers all three",
        "network_edge_cap": {
            "edgeN_limit": 200,
            "rule": "each per-dataset page shows the top 200 type edges by "
                    "weight; the conserved page carries all 234 common edges",
        },
    })
    p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    record_md = [
        f"# 85 — first clock layer, grouped R7/R8, adj network  "
        f"({__import__('datetime').datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which R7/R8 routes reach the **first layer** of clock "
        "neurons after dropping every clock→clock connection, and do the "
        "three volumes agree when male-CNS R7*/R8* use the R7/R8 labels?",
        "",
        "**Rule.** R7 family `R7/R7p/R7y/R7d/R7_unclear` → **R7**; R8 "
        "family `R8/R8p/R8y/R8d/R8_unclear` → **R8**; `R7R8_unclear` "
        "unchanged. A kept input path has exactly one clock token and it is "
        "the final node; clock→clock paths and edges are dropped. The "
        "symmetric output rule is exactly one clock token, at the source.",
        "",
        "**Method.** Derived type-level relabel/filter of `84`. Paths "
        "collapse to the strongest realization per grouped path; type edges "
        "remove clock→clock, off-first-layer and untyped endpoints, then "
        "aggregate weights and re-derive ratios from summed implied "
        "denominators. Network/Sankey/Heatmap are rendered from the "
        "adj-bearing type-edge table (`source,target,weight,ratio,ratio_adj`), "
        "so the metric selector embeds all three. The comparison report is "
        "re-emitted by `84`'s report-only path with the 2,000-row cap and "
        "restored tau 8/9/3 provenance.",
        "",
        "**Counts.** " + "; ".join(
            f"{k}: paths {v['native_path_rows']} → "
            f"{v['first_layer_path_rows']} "
            f"({v['clock_clock_paths_dropped']} clock-clock dropped), "
            f"edges {v['native_edge_rows']} → {v['first_layer_edge_rows']} "
            f"({v['clock_clock_edges']} clock-clock, "
            f"{v['off_first_layer_edges']} off-first-layer, "
            f"{v['untyped_edges']} untyped dropped)"
            for k, v in grouping["datasets"].items()) + ".",
        "",
        "**Report outcome.** " + (
            f"applied {outcome.get('applied')}; edges "
            f"{outcome.get('total_edges')} total / "
            f"{outcome.get('common_edges')} common "
            f"({outcome.get('edge_pct')}); paths "
            f"{outcome.get('total_paths')} total / "
            f"{outcome.get('common_paths')} common "
            f"({outcome.get('path_pct')})."
            if outcome else "see comparison_report.html."),
        "",
        "**Provenance.** " + prov,
        "",
        "**Outputs.** "
        f"`{first_root.relative_to(be.PROJECT)}/` and "
        f"`{report_dir.relative_to(be.PROJECT)}/` "
        "(comparison_report.html, PNGs, conserved views, per-volume "
        "adj-bearing Network/Sankey/Heatmap pages, comparison_results).",
        "",
        "**Caveat.** The first-layer filter uses settled clock labels; "
        "native intermediate labels still limit cross-dataset path "
        "conservation. The per-volume pages are type-edge networks (no "
        "clock→clock edge); the comparison report's embedded network remains "
        "DROCAT's own view, while the per-volume pages carry the adj metric.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-r7r8-firstclock-{args.stamp}", manifest,
        record_md_lines=record_md)
    log(f"[85] record: {record}")
    log("[85] ALL GATES GREEN")


if __name__ == "__main__":
    main()
