#!/usr/bin/env python
"""78 — the 117 clock connections conserved in all three datasets, as a network.

Question
    Which direct clock-to-clock type connections are conserved in FAFB, male-CNS
    AND BANC, and what do they look like as one 21-node network carrying the
    three metrics the Network tab offers (synapse count, connection ratio,
    adjusted ratio)?

How
    The conserved set is `11_conservation_classes.csv` rows with
    `class == 'conserved'` (117 directed type pairs, all three datasets
    present). Edge values are the means over the three datasets of each
    dataset's own `01_baseline_network_<ds>_type_edges.csv` row:
    `weight` (synapses), `connection_ratio` (threshold-free F9 share) and
    `connection_ratio_adj` (>=3-conditioned share) — so the page's Connection
    Metric can switch between all three. Nodes are the 21 clock types in the
    plate-page-1 colours of the network family (S 0.80x / L 1.21x the palette
    mean, close hues re-spaced), imported from `69`.

Outputs
    `data/clock-network/figures/clock_conserved_all_datasets_network.html` —
        one 21-node network, 117 directed edges, built with
        `VisualizePath(...).build_network().create_network()`.
    `records/<date>_type_mapper-clock-conserved-network-<stamp>/`.

Gates
    the conserved class has 117 rows; every row is present in all three
    datasets; each dataset's table has exactly one row per edge with finite
    weight/ratio/ratio_adj; the page embeds 21 nodes and 117 edges and offers
    all three metrics.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import pandas as pd  # noqa: E402
import plotly.colors as pcolors  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402

#: 69 owns the normalized palette (and its gates); import it as a module.
_spec = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m69)

TYPE_ORDER = m69.TYPE_ORDER
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}
FIGURES = cs.DELIVERABLE / "figures"
#: The conservation page's `conserved` class is Oranges; its darkest sampled
#: stop is the edge hue, so the network reads as the same class.
EDGE_HEX = "#7f2704"   # the Oranges ramp's darkest stop (plotly Oranges 1.0)


def main():
    ap = argparse.ArgumentParser(description="78 conserved-in-3 network")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[78] conserved-in-3 clock network — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    cs.gate_label_map(log=log)

    u = pd.read_csv(cs.TABLES / "11_conservation_classes.csv")
    cons = u[u["class"] == "conserved"].copy()
    if len(cons) != 117:
        cs.fail(f"conserved class has {len(cons)} rows, expected 117")
    if not (cons[["fafb_present", "mcns_present", "banc_present"]]
            .astype(int).eq(1).all().all()):
        cs.fail("a 'conserved' row is not present in all three datasets")

    per = {}
    for label, stem in DATASETS.items():
        t = pd.read_csv(cs.TABLES
                        / f"01_baseline_network_{stem}_type_edges.csv")
        t["source"] = t["type_pre"].astype(str)
        t["target"] = t["type_post"].astype(str)
        t = t.set_index(["source", "target"])
        if t.index.duplicated().any():
            cs.fail(f"{label}: duplicated type pair in its 01 table")
        per[label] = t

    rows = []
    for r in cons.to_dict("records"):
        key = (str(r["source"]), str(r["target"]))
        vals = []
        for label in DATASETS:
            if key not in per[label].index:
                cs.fail(f"{key}: missing from {label}'s direct table")
            row = per[label].loc[key]
            vals.append((float(row["weight"]),
                         float(row["connection_ratio"]),
                         float(row["connection_ratio_adj"])))
        if any(not all(pd.notna(v) for v in t) for t in vals):
            cs.fail(f"{key}: non-finite metric in a dataset")
        rows.append({
            "source": key[0], "target": key[1],
            "weight": sum(v[0] for v in vals) / 3.0,
            "ratio": sum(v[1] for v in vals) / 3.0,
            "ratio_adj": sum(v[2] for v in vals) / 3.0,
        })
    edges = pd.DataFrame(rows)
    edges["color"] = EDGE_HEX
    edges = edges.sort_values(["source", "target"]).reset_index(drop=True)
    if len(edges) != 117 or edges[["source", "target"]].duplicated().any():
        cs.fail("edge table is not 117 unique directed pairs")

    palette = pd.read_csv(m69.PALETTE)
    type_color, avg_s, avg_l, target_s, target_l = m69._normalized_palette(
        palette)
    node_colors = {t: type_color[t] for t in TYPE_ORDER}

    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=edges, output_folder=str(FIGURES),
                       showfig=False, verbose=False,
                       color_edges_by_nt=False,
                       network_layout="distributed", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=TYPE_ORDER,
                       network_node_colors=node_colors,
                       network_node_labels={},
                       network_role_legend=False)
    vp.base_filename = "clock_conserved_all_datasets"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)"):
        if needle not in html:
            cs.fail(f"page lacks {needle!r}")
    import re
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        cs.fail("embedded elements JSON not found")
    nodes = json.loads(m.group(1))
    net_edges = json.loads(m.group(2))
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(TYPE_ORDER):
        cs.fail(f"{len(ids)} nodes, expected the 21 types")
    if len(net_edges) != 117:
        cs.fail(f"{len(net_edges)} edges, expected 117")
    log(f"[78]   {page.name}: {len(ids)} nodes / {len(net_edges)} edges, "
        f"three metrics offered ({page.stat().st_size:,} B)")

    manifest = {
        "script": "analysis/78_clock_conserved_network.py",
        "operation": "78 — the 117 direct clock connections conserved in all "
                     "three datasets, drawn as one 21-node vispath network "
                     "with synapse count, connection ratio and adjusted ratio",
        "stamp": args.stamp,
        "inputs": [
            {"path": str((cs.TABLES / "11_conservation_classes.csv")
                         .relative_to(be.PROJECT)),
             "sha256": cs.sha256(cs.TABLES / "11_conservation_classes.csv")},
            *[{"path": str((cs.TABLES / f"01_baseline_network_{stem}_type_edges.csv")
                           .relative_to(be.PROJECT)),
               "sha256": cs.sha256(cs.TABLES
                                   / f"01_baseline_network_{stem}_type_edges.csv")}
              for stem in DATASETS.values()]],
        "edge_values": "mean over the three datasets of each dataset's own "
                       "weight / connection_ratio / connection_ratio_adj",
        "figure": {"path": str(page.relative_to(be.PROJECT)),
                   "nodes": len(ids), "edges": len(net_edges),
                   "edge_hex": EDGE_HEX,
                   "node_fills": "plate-page-1 hues, S 0.80x / L 1.21x the "
                                 "palette mean, close hues re-spaced (69)",
                   "avg_saturation": round(avg_s, 6),
                   "avg_lightness": round(avg_l, 6),
                   "target_saturation": round(target_s, 6),
                   "target_lightness": round(target_l, 6)},
        "gates": [
            "the conserved class has 117 rows, all present in three datasets",
            "each dataset's 01 table holds every edge once with finite "
            "weight/ratio/ratio_adj",
            "the page embeds the 21 declared nodes and 117 edges",
            "the page offers Synapse Count / Connection Ratio / Adj. Ratio",
        ],
    }
    record_md = [
        f"# 78 — the conserved-in-3 clock network  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** What do the connections conserved in **all three** "
        "datasets look like as one type-level network, with the Network tab's "
        "three metrics?",
        "",
        "**Method.** `11_conservation_classes.csv → class == 'conserved'` "
        "(117 directed type pairs, every dataset present); each edge's "
        "`weight`, `connection_ratio` and `connection_ratio_adj` are the means "
        "over the three datasets of that dataset's own `01_baseline_network_"
        "<ds>_type_edges.csv` row. Nodes are the 21 clock types in the "
        "family's normalized plate-page-1 fills (S 0.80× / L 1.21× the palette "
        "mean, close hues re-spaced); the edges carry the conservation page's "
        f"conserved-class hue `{EDGE_HEX}`.",
        "",
        f"**Figure.** `{page.relative_to(be.PROJECT)}` — 21 nodes / 117 "
        "directed edges; the Connection Metric offers **Synapse Count / "
        "Connection Ratio / Adj. Ratio**, and the hover lists all three.",
        "",
        "**Deliverables.** The one HTML page (5 MB class) and this record.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-conserved-network-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[78] record: {record}")
    log("[78] ALL GATES GREEN")


if __name__ == "__main__":
    main()
