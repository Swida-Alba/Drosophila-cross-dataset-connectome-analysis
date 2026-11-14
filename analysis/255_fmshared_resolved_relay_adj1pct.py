#!/usr/bin/env python
"""255 — FMshared resolved-relay hop network at the 1 % edge adj-ratio gate.

Question
    `149`'s `clock_one_interlayer_resolved_relay_network.html` draws 91 hop
    edges over 60 nodes, each edge opaque by its synapse-strength band. Which
    of those hops actually carry a **>1 % adjusted connection ratio**, and how
    does the network read when the line opacity is the adj-ratio band instead
    — 1–3 % 0.4, 3–5 % 0.7, >5 % 1.0? The graph must then be pruned to the
    **clock–clock connections with one intermediate node**: drop every hop
    whose partner hop failed the gate, so nothing dead is drawn.

Method
    The edges are `149._hop_frame(data["rep_keys"], data)`: the strongest
    exact shared FAFB+MCNS one-interlayer path per clock pair, split into its
    two hops (source → relay class, relay class → target), each hop's weight
    the FAFB+MCNS mean. A hop's adj. ratio is the mean of the two volumes'
    `connection_ratio_adj` on that hop (the same value the page's hover shows
    as `Ratio (adj)`), so the gate and the bands read one number.

    A connection is **clock → ONE relay → clock**, so the graph is pruned at
    the route level: a route is kept only when **both** of its hops have mean
    adj. ratio **> 0.01** (strict; no hop in this set sits exactly at 1 %).
    Filtering hops singly would leave dead half-routes — a relay whose other
    side was gated — which is what this prune removes. The edge frame is then
    rebuilt from the surviving routes with the same `149._hop_frame` recipe,
    so every drawn edge serves at least one complete connection and its
    weight / ratio mean describes exactly the drawn routes (three edges'
    weights shift because a gated route no longer contributes). `edge_alpha`
    follows the lane's `149._adj_alpha` (1–3 % 0.4, 3–5 % 0.7, >5 % 1.0 — the
    collapsed-hemisphere grammar); node, hover and legend grammar stay
    `149`'s: 32-type class hues, grey relay classes, NT-consensus hue,
    solid = BANC direct type edge at >=3 / dashed = FM shared, relay node
    hover with per-dataset names. Nodes with no surviving route leave the
    page with it.

Inputs
    `149`'s tracked tables (`tables/16_one_interlayer_{shared,paths_*}.csv`)
    plus its hop tables and the BANC direct fetch, all through
    `149.shared_data()`; LabelMapper
    `data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json`.
    Datasets: flywire_FAFB_v783, male-cns:v1.0, banc_v888.

Outputs
    `data/clock-network-32types/FMshared_BANCsupported/`
      clock_one_interlayer_resolved_relay_adj1pct_network.html
      clock_one_interlayer_resolved_relay_adj1pct_manifest.json
      tables/16_resolved_relay_adj1pct_edges.csv
    `records/2026-11-13_type_mapper-fmshared-resolved-relay-adj1pct/`

Rule
    A NEW variant, additive to `149`'s three one-interlayer pages; those keep
    their own gates and strength ladders untouched.
"""
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402

sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m149 = _load("m149", "149_clock_32types_fmshared.py")

OUT = cs.DELIVERABLE / "FMshared_BANCsupported"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-13_type_mapper-fmshared-resolved-relay-adj1pct"
GATE = 0.01
NAME = "clock_one_interlayer_resolved_relay_adj1pct"

#: The adj-ratio ladder in band order (upper bound exclusive, lowest gate
#: strict), reused verbatim from `149`'s collapsed-hemisphere pages.
BANDS = ((">5 %", 1.0), ("3-5 %", 0.7), ("1-3 %", 0.4))


def log(*a):
    print(*a, flush=True)


def band_of(value):
    for label, alpha in BANDS:
        if alpha == m149._adj_alpha(value):
            return label
    cs.fail(f"adj ratio {value} matches no band")


def build():
    data = m149.shared_data()
    full, _full_labels, _rec = m149._hop_frame(data["rep_keys"], data)
    ok = {(r.source, r.target) for r in full.itertuples()
          if float(r.ratio_adj) > GATE}
    # A connection is clock -> ONE relay -> clock: keep a route only when both
    # of its hops clear the gate, so no drawn edge is a dead half-route.
    routes = {k for k in data["rep_keys"]
              if (k[0], k[1]) in ok and (k[1], k[2]) in ok}
    if not routes:
        cs.fail("no route keeps both hops above the 1 % gate")
    df, labels, _ = m149._hop_frame(routes, data)
    keep = df.sort_values(["source", "target"]).reset_index(drop=True).copy()
    keep["adj_band"] = [band_of(v) for v in keep["ratio_adj"]]
    keep["edge_alpha"] = [m149._adj_alpha(v) for v in keep["ratio_adj"]]
    edge_labels = {}
    for r in keep.itertuples():
        lab = dict(labels[(r.source, r.target)])
        lab["Adj. band"] = r.adj_band
        edge_labels[(r.source, r.target)] = lab
    return data, full, keep, edge_labels, len(routes)


def render(keep, edge_labels):
    used = set(keep["source"]) | set(keep["target"])
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    classes = used - set(clock_types)
    colors = m149.palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(classes):
        info = m149.shared_data()["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m149.m79.class_label(info)
        node_info[cls] = m149.m79.class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
    present_nt = sorted(set(keep["nt_type"]))
    legend = [g for g in (m149._nt_legend(present_nt), m149._adj_legend(),
                          m149._support_legend()) if g]
    vp = VisualizePath(path_file=keep, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=[{"label": "BANC supported",
                                           "color": "#6b7280"},
                                          {"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note="Strongest exact FAFB+MCNS shared path "
                                   "per pair, pruned to the routes whose BOTH "
                                   "hops clear adj. ratio >1 % (clock -> one "
                                   "relay -> clock; dead half-routes "
                                   "dropped). Solid = BANC direct type edge at "
                                   ">=3 synapses; dashed = FM shared. Hue = "
                                   "FAFB+MCNS NT consensus; opacity = adj. "
                                   "ratio band (1-3 % 0.4, 3-5 % 0.7, >5 % "
                                   "1.0). Value = mean of the FAFB/MCNS hop "
                                   "synapses over the drawn routes.",
                       edge_labels=edge_labels)
    vp.base_filename = NAME
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{page}: page missing / too small")
    html = page.read_text(encoding="utf-8")
    flat = html.replace("\\u2013", "–").replace("\\u003e", ">")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Adj. ratio (1 % floor)", "1-3 % (40 %)", "3-5 % (70 %)",
                   ">5 % (100 %)", "BANC direct edge support",
                   "BANC supported (solid)", "FM shared (dashed)"):
        if needle not in flat:
            cs.fail(f"{page.name}: page lacks {needle!r}")
    nodes, edges = m149.m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != used:
        cs.fail(f"{page.name}: {len(nodes)} nodes, expected {len(used)}")
    if len(edges) != len(keep):
        cs.fail(f"{page.name}: {len(edges)} edges, expected {len(keep)}")
    alphas = {e["data"].get("edge_alpha") for e in edges}
    if not alphas <= {0.4, 0.7, 1.0}:
        cs.fail(f"{page.name}: unexpected alphas {sorted(alphas)}")
    src = {e["data"]["source"] for e in edges}
    tgt = {e["data"]["target"] for e in edges}
    for e in edges:
        s, t = e["data"]["source"], e["data"]["target"]
        if (s in cs.CLOCK_TYPE_SET) == (t in cs.CLOCK_TYPE_SET):
            cs.fail(f"{page.name}: edge {s!r}->{t!r} is not a clock--relay hop")
        if not float(e["data"]["ratio_adj"]) > GATE:
            cs.fail(f"{page.name}: edge under the gate {e['data']['id']}")
        if e["data"].get("line_style") not in ("solid", "dashed"):
            cs.fail(f"{page.name}: edge without a line style")
    for r in used - cs.CLOCK_TYPE_SET:
        if r not in src or r not in tgt:
            cs.fail(f"{page.name}: relay {r!r} is not a two-sided "
                    "one-intermediate pass")
    log(f"[255]   {page.name}: {len(nodes)} nodes / {len(edges)} edges; "
        f"alpha bands {dict(Counter(r.adj_band for r in keep.itertuples()))}")
    return page, used


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[255] FMshared resolved-relay 1 % edge-adj network — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
    data, full, keep, edge_labels, n_routes = build()
    page, used = render(keep, edge_labels)
    cols = ["source", "target", "weight", "ratio", "ratio_adj", "nt_type",
            "adj_band", "edge_alpha", "edge_group", "line_style"]
    keep[cols].to_csv(TABLES / "16_resolved_relay_adj1pct_edges.csv",
                      index=False)
    bands = Counter(keep["adj_band"])
    support = Counter(keep["edge_group"])
    manifest = {
        "script": "analysis/255_fmshared_resolved_relay_adj1pct.py",
        "operation": "255 — resolved relay routes at edge adj >1 %",
        "gate": {"edge_ratio_adj": GATE, "strict": True,
                 "rule": "a clock->relay->clock route is kept only when both "
                         "of its hops clear the gate",
                 "basis": "149 hop mean of FAFB/MCNS connection_ratio_adj"},
        "basis": "strongest exact FAFB+MCNS shared one-interlayer path per "
                 "clock pair (149 rep_keys), split into its two hops",
        "support": "BANC direct type edge >=3, DROCAT direct connection fetch",
        "alpha_bands": {label: alpha for label, alpha in BANDS},
        "counts": {"source_routes": len(data["rep_keys"]),
                   "routes": n_routes,
                   "source_edges": int(len(full)),
                   "source_nodes": int(len(set(full["source"]) | set(full["target"]))),
                   "edges": int(len(keep)), "nodes": int(len(used)),
                   "clock_nodes": int(len([u for u in used
                                           if u in cs.CLOCK_TYPE_SET])),
                   "relay_nodes": int(len([u for u in used
                                           if u not in cs.CLOCK_TYPE_SET])),
                   "support": dict(support), "adj_bands": dict(bands)},
        "label_map": {
            "path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
            "sha256": cs.sha256(cs.LABEL_MAP)},
        "figure": str(page.relative_to(be.PROJECT)),
        "edges_table": str((TABLES / "16_resolved_relay_adj1pct_edges.csv")
                           .relative_to(be.PROJECT)),
        "additive_to": "analysis/149_clock_32types_fmshared.py",
    }
    (OUT / f"{NAME}_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(f"[255] routes {n_routes}/{len(data['rep_keys'])}; "
        f"edges {len(keep)}/{len(full)}; nodes {len(used)}; "
        f"support {dict(support)}; bands {dict(bands)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
