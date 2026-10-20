#!/usr/bin/env python
"""79 — the relay network: clock pairs connected through ONE non-clock neuron, no direct synapse.

Question
    The 13 clock type pairs that connect **only through a single non-clock
    relay neuron — with no direct synapse at any weight — in ALL THREE
    datasets**, drawn as one 21-node vispath network carrying synapse count,
    connection ratio and adjusted ratio.

How
    Reads `77`'s tracked per-volume pair tables (`16_one_interlayer_pairs_<ds>.csv`
    — the strongest one-interlayer path per pair, already filtered to a
    non-clock intermediate and to pairs with no direct synapse at >= 1) and the
    canonical 77 run's per-dataset `data_details` edge table for the two hops'
    plain and adjusted ratios. A pair is drawn only if it qualifies in FAFB,
    male-CNS AND BANC (`16_one_interlayer_shared.csv`, volumes == 3).

    Per volume, the pair's strongest path gives:
      * synapse count  = min_weight, the weaker of the two hops;
      * connection ratio = the weaker hop's plain (F9) share;
      * adjusted ratio   = the weaker hop's >=3-conditioned share, scaled to
        the path's own mass (the emitted path carries a subset of the hop
        edge, e.g. 153 of BANC's 165 synapses) and gated against the path
        table's plain ratio.
    The edge carries the mean of each metric over the three volumes; the relay
    neuron (which may differ per volume) rides in the tooltip.

Outputs
    `data/clock-network/figures/clock_one_interlayer_conserved_network.html`.
    Record: `records/<date>_type_mapper-clock-relay-network-<stamp>/`.

Gates
    13 pairs qualify in all three volumes; every pair's strongest path exists
    in each volume; each hop's weight equals the path's hop weight and each hop
    ratio is the path's ratio; ratios in [0, 1] and adjusted >= plain; the page
    embeds 21 nodes / 13 edges and offers all three metrics.
"""
import argparse
import ast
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
from vispath_pkg import VisualizePath  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m69)
TYPE_ORDER = m69.TYPE_ORDER
FIGURES = cs.DELIVERABLE / "figures"
EDGE_HEX = "#7f2704"   # the conservation class's Oranges stop (as in 66)
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}
ABBREV = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
DEFAULT_RUN = "clock_net_one_interlayer_v1"


def allpaths(run_root, ds):
    import glob as _glob
    files = sorted(_glob.glob(str(run_root / "dataset_data" / ds / "minsyn_3"
                                 / "*_allpaths_type.csv")))
    if len(files) != 1:
        cs.fail(f"{ds}: expected one *_allpaths_type.csv in the 77 run")
    t = pd.read_csv(files[0])

    def _parse(s):
        try:
            return ast.literal_eval(s)
        except (ValueError, SyntaxError):
            return None      # a row without a finite weights/ratios list

    t["weights"] = t["weights"].map(_parse)
    t["ratios"] = t["ratios"].map(_parse)
    t = t[t["weights"].notna() & t["ratios"].notna()]
    return t.set_index("path")


def hop_ratios(run_root, ds):
    p = run_root / "dataset_data" / ds / "minsyn_3" / "connections_edge.csv"
    if not p.is_file():
        cs.fail(f"{ds}: no {p.name} in {run_root.name} (run 77 first)")
    t = pd.read_csv(p)
    t["source"] = t["type_pre"].astype(str)
    t["target"] = t["type_post"].astype(str)
    t = t.set_index(["source", "target"])
    if t.index.duplicated().any():
        cs.fail(f"{ds}: duplicated hop edge in connections_edge.csv")
    return t


def main():
    ap = argparse.ArgumentParser(description="79 relay conserved network")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--run-root", default=DEFAULT_RUN,
                    help="77's run folder under data/processed/clock_network")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[79] relay conserved network — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    cs.gate_label_map(log=log)
    run_root = cs.PROCESSED_RUNS / args.run_root
    if not run_root.is_dir():
        cs.fail(f"--run-root {args.run_root}: no such folder")

    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv")
    cons = shared[shared["volumes"] == 3].copy()
    if len(cons) != 13:
        cs.fail(f"{len(cons)} pairs qualify in all three volumes, expected 13")
    log(f"[79] {len(cons)} pairs qualify in all three volumes")

    pairs = {lab: pd.read_csv(cs.TABLES
                              / f"16_one_interlayer_pairs_{ABBREV[lab]}.csv")
             .set_index(["source", "target"]) for lab in DATASETS}
    hops = {lab: hop_ratios(run_root, ds) for lab, ds in DATASETS.items()}
    paths = {lab: allpaths(run_root, ds) for lab, ds in DATASETS.items()}

    rows, labels = [], {}
    for r in cons.to_dict("records"):
        key = (r["source"], r["target"])
        vals, relays, detail = [], [], []
        for lab in DATASETS:
            if key not in pairs[lab].index:
                cs.fail(f"{key}: missing from {lab}'s pair table")
            pr = pairs[lab].loc[key]
            mid = str(pr["intermediate"])
            h1, h2 = (key[0], mid), (mid, key[1])
            pkey = f"{key[0]}->{mid}->{key[1]}"
            if pkey not in paths[lab].index:
                cs.fail(f"{lab}: path {pkey} absent from the 77 allpaths table")
            prow = paths[lab].loc[pkey]
            w1, w2 = int(pr["hop1"]), int(pr["hop2"])
            if [w1, w2] != [int(x) for x in prow["weights"]]:
                cs.fail(f"{lab} {key}: path weights differ from 77's table")
            # The emitted path carries a SUBSET of each type-edge's mass, so
            # scale the edge's plain/adjusted shares to the path's hop weight.
            hops_lab = []
            for (hop, w, p_ratio) in zip((h1, h2), (w1, w2), prow["ratios"]):
                if hop not in hops[lab].index:
                    cs.fail(f"{lab}: hop {hop} absent from connections_edge.csv")
                e = hops[lab].loc[hop]
                ew, er, ea = (float(e["weight"]), float(e["connection_ratio"]),
                              float(e["connection_ratio_adj"]))
                if w > ew + 1e-9:
                    cs.fail(f"{lab}: hop {hop} path weight {w} > edge {ew}")
                r = w * er / ew
                a = w * ea / ew
                if abs(r - float(p_ratio)) > 1e-9:
                    cs.fail(f"{lab} {key}: derived hop ratio {r:.6f} != path "
                            f"ratio {float(p_ratio):.6f}")
                hops_lab.append((w, r, a))
            weak = min(hops_lab, key=lambda x: x[0])
            if not (0 <= weak[1] <= 1 and 0 <= weak[2] <= 1):
                cs.fail(f"{lab} {key}: hop ratio outside [0, 1]")
            if weak[2] < weak[1] - 1e-12:
                cs.fail(f"{lab} {key}: adjusted hop share below plain")
            vals.append(weak)
            relays.append(mid)
            detail.append(f"{lab} {w1}+{w2}→{weak[0]}, {weak[1]:.4f}, "
                          f"{weak[2]:.4f}")
        rows.append({
            "source": key[0], "target": key[1],
            "weight": sum(v[0] for v in vals) / 3.0,
            "ratio": sum(v[1] for v in vals) / 3.0,
            "ratio_adj": sum(v[2] for v in vals) / 3.0,
            "relay_fafb": relays[0], "relay_mcns": relays[1],
            "relay_banc": relays[2],
            "per_volume": " | ".join(detail),
        })
    edges = pd.DataFrame(rows)
    if edges[["source", "target"]].duplicated().any() or len(edges) != 13:
        cs.fail("edge table is not 13 unique pairs")
    edges["color"] = EDGE_HEX
    edges = edges.sort_values(["weight", "source", "target"],
                              ascending=[False, True, True]).reset_index(drop=True)
    for r in edges.itertuples():
        labels[(r.source, r.target)] = {
            "Relay (FAFB / MCNS / BANC)":
                f"{r.relay_fafb} / {r.relay_mcns} / {r.relay_banc}",
            "Per volume (hops→bottleneck, ratio, adj)": r.per_volume,
        }
    log("[79] edges: " + "; ".join(
        f"{r.source}->{r.target} {r.weight:.1f} syn" for r in edges.head(6).itertuples()))

    palette = pd.read_csv(m69.PALETTE)
    type_color, avg_s, avg_l, target_s, target_l = m69._normalized_palette(
        palette)
    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=edges, output_folder=str(FIGURES),
                       showfig=False, verbose=False,
                       color_edges_by_nt=False,
                       network_layout="distributed", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=TYPE_ORDER,
                       network_node_colors={t: type_color[t] for t in TYPE_ORDER},
                       network_node_labels={},
                       network_role_legend=False,
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_conserved"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)", "Relay (FAFB / MCNS / BANC)"):
        if needle not in html:
            cs.fail(f"page lacks {needle!r}")
    import re
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        cs.fail("embedded elements JSON not found")
    nodes, net_edges = json.loads(m.group(1)), json.loads(m.group(2))
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(TYPE_ORDER):
        cs.fail(f"{len(ids)} nodes, expected the 21 types")
    if len(net_edges) != 13:
        cs.fail(f"{len(net_edges)} edges, expected 13")
    log(f"[79]   {page.name}: {len(ids)} nodes / {len(net_edges)} edges, "
        f"three metrics offered ({page.stat().st_size:,} B)")

    manifest = {
        "script": "analysis/79_clock_relay_network.py",
        "operation": "79 — the clock pairs connected only through one NON-clock "
                     "neuron with no direct synapse, conserved in all three "
                     "datasets, as a 21-node vispath network with synapse "
                     "count, connection ratio and adjusted ratio",
        "stamp": args.stamp,
        "inputs": [str((cs.TABLES / "16_one_interlayer_pairs_fafb_v783.csv")
                       .relative_to(be.PROJECT)),
                   str((cs.TABLES / "16_one_interlayer_shared.csv")
                       .relative_to(be.PROJECT)),
                   str(run_root.relative_to(be.PROJECT)) +
                   " (per-dataset connections_edge.csv for the hop ratios)"],
        "edge_values": "per volume, the strongest one-interlayer path's "
                       "bottleneck: min hop weight (synapses), the weaker hop's "
                       "plain ratio and >=3-conditioned ratio; edge = mean over "
                       "the three volumes",
        "figure": {"path": str(page.relative_to(be.PROJECT)),
                   "nodes": len(ids), "edges": len(net_edges),
                   "edge_hex": EDGE_HEX,
                   "edge_weights": [float(edges["weight"].min()),
                                    float(edges["weight"].max())]},
        "pairs": edges.to_dict("records"),
        "gates": [
            "13 pairs qualify in all three volumes",
            "each pair's strongest path exists in every volume",
            "each path hop weight equals 77's path table and never exceeds "
            "its type-edge weight",
            "hop ratios in [0, 1], adjusted >= plain",
            "the page embeds 21 nodes / 13 edges and offers the three metrics",
        ],
    }
    record_md = [
        f"# 79 — the relay network (one non-clock neuron, no direct synapse)  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which clock type pairs connect only through a single "
        "non-clock relay neuron — no direct synapse at any weight — in **all "
        "three datasets**, and how strong are those relayed connections?",
        "",
        "**Method.** `77`'s per-volume pair tables give the strongest "
        "one-interlayer path per pair (non-clock intermediate, no direct "
        "synapse); a pair enters the network only if it qualifies in FAFB, "
        "male-CNS AND BANC (13 pairs). Per volume the path's `min_weight` is "
        "the synapse count, the weaker hop's plain ratio the connection ratio, "
        "and the weaker hop's >=3-conditioned ratio the adjusted ratio; each "
        "edge carries the mean of the three metrics over the volumes. Node "
        "fills are the family's normalized plate-page-1 palette.",
        "",
        f"**Figure.** `{page.relative_to(be.PROJECT)}` — 21 nodes / 13 edges; "
        "the Connection Metric offers **Synapse Count / Connection Ratio / "
        "Adj. Ratio**, and the hover names the three relay neurons.",
        "",
        "**The 13 pairs.** " + "; ".join(
            f"`{r.source}→{r.target}` ({r.weight:.1f} syn, via "
            f"{r.relay_fafb}/{r.relay_mcns}/{r.relay_banc})"
            for r in edges.itertuples()) + ".",
        "",
        "**Basis.** The hop ratios come from the canonical 77 run's "
        f"`{run_root.name}` per-dataset `connections_edge.csv`; the paths "
        "themselves are `77`'s tracked tables.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-relay-network-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[79] record: {record}")
    log("[79] ALL GATES GREEN")


if __name__ == "__main__":
    main()
