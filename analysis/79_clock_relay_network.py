#!/usr/bin/env python
"""79 — the relay network: clock pairs connected through ONE non-clock neuron, no direct synapse.

Question
    The 13 clock type pairs that connect **only through a single non-clock
    relay neuron — with no direct synapse at any weight — in ALL THREE
    datasets**, drawn as a 21-node vispath network carrying synapse count,
    connection ratio and adjusted ratio, plus one network per volume that
    draws the relay neurons themselves on the two-hop paths.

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
    The pair edge carries the mean of each metric over the three volumes.

    The relay networks expand each pair into its TWO hop edges and add the
    volume's relay TYPES as intermediate nodes. The relay type differs
    between volumes, so each volume has its own page; a combined page would
    need 30 volume-tagged relay copies and its layered canvas exceeds the
    open-view zoom floor. A hop edge takes the hop's own type-edge weight /
    plain ratio / >=3-conditioned ratio from `connections_edge.csv`; the
    hover carries the conserved pair(s) routed through it with their path
    hop weights.

Outputs
    `data/clock-network/figures/clock_one_interlayer_conserved_network.html`
    (pair level) and `clock_one_interlayer_relay_network_{FAFB,MCNS,BANC}.html`
    (relay-resolved, one per volume).
    Record: `records/<date>_type_mapper-clock-relay-network-<stamp>/`.

Gates
    13 pairs qualify in all three volumes; every pair's strongest path exists
    in each volume; each hop's weight equals the path's hop weight and each hop
    ratio is the path's ratio; ratios in [0, 1] and adjusted >= plain; the pair
    page embeds 21 nodes / 13 edges; each relay page embeds the 13 clock types
    + that volume's 10 relay types (23 nodes) and its 23-24 hop edges, in the
    volume hue, with three metrics; the three pages name 20 distinct relays.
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
#: The pair page's single hue; its synapse-level alphas and their 1–20 /
#: 21–50 / 51–100 / >100 bands are the contra network's (`69.WEIGHT_BINS`),
#: so the same band means the same opacity across the family (user,
#: 2026-10-21). Every pair edge is indirect — dashed (DROCAT `5f3305de`).
EDGE_HEX = "#008048"
RELAY_HEX = "#6b7280"  # neutral fill for a non-clock relay type
THEME_HEX = dict(m69.THEME_HEX)   # FAFB #FF7F0E / MCNS #1F77B4 / BANC #2CA02C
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


def relay_edges(cells, hops, lab):
    """One volume's two-hop edges: clock type -> relay type -> clock type.

    The relay node is the relay TYPE of this volume. A hop edge takes the
    hop's own type-level >=3 weight / plain ratio / >=3-conditioned ratio from
    the volume's `connections_edge.csv`, not either pair's path subset. Two
    pairs may share a hop edge (e.g. CB1984 -> DN1pE); their path attributions
    join in the hover and the type-edge values must agree.
    """
    rows, notes, meta = {}, {}, {}
    for c in cells:
        if c["volume"] != lab:
            continue
        for u, v, typ_u, typ_v, path_w in (
                (c["source"], c["relay"], c["source"], c["relay"], c["hop1"]),
                (c["relay"], c["target"], c["relay"], c["target"], c["hop2"])):
            if (typ_u, typ_v) not in hops.index:
                cs.fail(f"{lab}: hop {typ_u}->{typ_v} absent from "
                        "connections_edge.csv")
            e = hops.loc[(typ_u, typ_v)]
            w, r, a = (float(e["weight"]), float(e["connection_ratio"]),
                       float(e["connection_ratio_adj"]))
            if not (0 <= r <= 1 and 0 <= a <= 1):
                cs.fail(f"{lab} {typ_u}->{typ_v}: hop ratio outside [0, 1]")
            if a < r - 1e-12:
                cs.fail(f"{lab} {typ_u}->{typ_v}: adjusted hop share below plain")
            key = (u, v)
            row = {"source": u, "target": v, "weight": w, "ratio": r,
                   "ratio_adj": a, "color": THEME_HEX[lab]}
            if key in rows:
                old = rows[key]
                if any(abs(old[k] - row[k]) > 1e-9
                       for k in ("weight", "ratio", "ratio_adj")):
                    cs.fail(f"{key}: shared hop edge carries different values")
            rows[key] = row
            notes.setdefault(key, []).append(
                f"{c['source']}→{c['target']}: path hop {path_w} of {w:g} syn")
            meta[key] = f"{typ_u} → {typ_v}"
    rel = pd.DataFrame(rows.values())
    rel["source_group"] = ["clock" if s in TYPE_ORDER else "relay"
                           for s in rel["source"]]
    rel["target_group"] = ["clock" if s in TYPE_ORDER else "relay"
                           for s in rel["target"]]
    labels = {key: {"Volume": lab, "Hop": meta[key],
                    "Relayed pair(s)": "; ".join(parts)}
              for key, parts in notes.items()}
    return rel, labels


def embedded_elements(page):
    """The `const elements = {nodes: [...], edges: [...]}` JSON of a page."""
    import re
    html = page.read_text(encoding="utf-8")
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        cs.fail(f"{page.name}: embedded elements JSON not found")
    return json.loads(m.group(1)), json.loads(m.group(2))


def main():
    ap = argparse.ArgumentParser(description="79 relay conserved network")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--run-root", default=DEFAULT_RUN,
                    help="77's run folder under data/processed/clock_network")
    ap.add_argument("--relay-layout", default="klay",
                    help="layout for the relay pages (klay's compact layered "
                         "flow fits the open view; dagre and fCoSE do not)")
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

    rows, labels, cells = [], {}, []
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
            cells.append({"volume": lab, "source": key[0], "target": key[1],
                          "relay": mid, "hop1": w1, "hop2": w2})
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
    # Synapse-level opacity bands from the contra network, one hue, plus the
    # dashed stroke that marks every edge as an indirect (one-interlayer)
    # connection. The band is also the edge's group, so the page offers
    # filter chips per band exactly like the contra page.
    edges["weight_bin"] = [m69._weight_bin(w)[0] for w in edges["weight"]]
    bin_alpha = {label: alpha for label, _upper, alpha in m69.WEIGHT_BINS}
    edges["edge_alpha"] = edges["weight_bin"].map(bin_alpha)
    edges["edge_group"] = edges["weight_bin"]
    edges["color"] = EDGE_HEX
    edges["arrow_color"] = EDGE_HEX
    edges["line_style"] = "dashed"
    bin_counts = {label: int((edges["weight_bin"] == label).sum())
                  for label, _upper, _alpha in m69.WEIGHT_BINS}
    bin_legend = [{"label": f"{label} ({int(round(alpha * 100))}%)",
                   "color": m69._rgba_hex(EDGE_HEX, alpha)}
                  for label, _upper, alpha in m69.WEIGHT_BINS]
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
                       edge_group_legend=bin_legend,
                       metric_note="Dashed edges are INDIRECT: one non-clock "
                                   "relay neuron between the clock types.",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_conserved"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)",
                   "Relay (FAFB / MCNS / BANC)",
                   'edge[line_style = "dashed"]',
                   "Dashed edges are INDIRECT", "1–20 (20%)"):
        if needle not in html:
            cs.fail(f"page lacks {needle!r}")
    nodes, net_edges = embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(TYPE_ORDER):
        cs.fail(f"{len(ids)} nodes, expected the 21 types")
    if len(net_edges) != 13:
        cs.fail(f"{len(net_edges)} edges, expected 13")
    look = edges.set_index(["source", "target"])
    for e in net_edges:
        d = e["data"]
        row = look.loc[(d["source"], d["target"])]
        if d.get("line_style") != "dashed":
            cs.fail(f"{d['source']}->{d['target']}: edge not dashed")
        if d.get("color") != EDGE_HEX:
            cs.fail(f"{d['source']}->{d['target']}: edge colour "
                    f"{d.get('color')} != {EDGE_HEX}")
        if abs(float(d.get("edge_alpha")) - float(row["edge_alpha"])) > 1e-9:
            cs.fail(f"{d['source']}->{d['target']}: edge alpha "
                    f"{d.get('edge_alpha')} != its band "
                    f"{row['edge_alpha']}")
        if d.get("direction") != row["weight_bin"]:
            cs.fail(f"{d['source']}->{d['target']}: band "
                    f"{d.get('direction')} != {row['weight_bin']}")
    if sum(bin_counts.values()) != len(edges):
        cs.fail(f"bin counts {bin_counts} do not sum to {len(edges)}")
    log("[79] pair-edge bands: " + ", ".join(
        f"{k} {v}" for k, v in bin_counts.items()))
    log(f"[79]   {page.name}: {len(ids)} nodes / {len(net_edges)} edges, "
        f"three metrics offered ({page.stat().st_size:,} B)")

    # ---- the relay-resolved networks: clock type -> relay type -> clock type
    # The relay TYPE differs between volumes, so each volume has its own page;
    # one combined page would need 30 volume-tagged relay copies and its
    # layered canvas exceeds the open-view zoom floor.
    clock_types = sorted({c["source"] for c in cells}
                         | {c["target"] for c in cells})
    if len(clock_types) != 13:
        cs.fail(f"{len(clock_types)} clock types carry a relayed pair, "
                "expected 13")
    relay_pages, relay_info, relay_type_all = {}, {}, set()
    for lab in DATASETS:
        rel_edges, rel_labels = relay_edges(cells, hops[lab], lab)
        endpoints = set(rel_edges["source"]) | set(rel_edges["target"])
        relay_types = sorted(endpoints - set(TYPE_ORDER))
        if endpoints - set(relay_types) != set(clock_types):
            cs.fail(f"{lab}: relay page endpoints are not the 13 clock types "
                    "+ its relays")
        if len(relay_types) != 10:
            cs.fail(f"{lab}: {len(relay_types)} relay types, expected 10")
        relay_type_all |= set(relay_types)
        vp2 = VisualizePath(path_file=rel_edges, output_folder=str(FIGURES),
                            showfig=False, verbose=False,
                            color_edges_by_nt=False,
                            network_layout=args.relay_layout, edgeN_limit=500,
                            separate_hemispheres=False,
                            hemisphere_desaturate_factor=0.0,
                            network_node_universe=clock_types + relay_types,
                            network_node_colors={
                                **{t: type_color[t] for t in clock_types},
                                **{r: RELAY_HEX for r in relay_types}},
                            network_node_labels={},
                            node_groups=[
                                {"name": "clock", "label": "Clock types",
                                 "color": "#333333"},
                                {"name": "relay", "label": "Relay neurons",
                                 "color": RELAY_HEX}],
                            network_role_legend=False,
                            edge_labels=rel_labels)
        vp2.base_filename = f"clock_one_interlayer_relay_{lab}"
        vp2.build_network()
        page2 = vp2.create_network()
        page2 = Path(page2) if page2 else None
        if not (page2 and page2.is_file() and page2.stat().st_size > 100_000):
            cs.fail(f"{lab}: relay network not written / too small: {page2}")
        html2 = page2.read_text(encoding="utf-8")
        for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                       "Adj. Ratio (threshold-conditioned)", "Relay neurons",
                       "Relayed pair(s)"):
            if needle not in html2:
                cs.fail(f"{lab}: relay page lacks {needle!r}")
        nodes2, edges2 = embedded_elements(page2)
        ids2 = {n["data"]["id"] for n in nodes2}
        if ids2 != set(clock_types) | set(relay_types):
            cs.fail(f"{lab}: relay page {len(ids2)} nodes, expected "
                    f"{len(clock_types) + len(relay_types)}")
        if len(edges2) != len(rel_edges):
            cs.fail(f"{lab}: relay page {len(edges2)} edges, expected "
                    f"{len(rel_edges)}")
        edge_hex = {e["data"].get("color") for e in edges2}
        if edge_hex != {THEME_HEX[lab]}:
            cs.fail(f"{lab}: relay page edge colours {sorted(edge_hex)} != "
                    f"the volume hue {THEME_HEX[lab]}")
        relay_pages[lab] = page2
        relay_info[lab] = {"path": str(page2.relative_to(be.PROJECT)),
                           "nodes": len(ids2), "edges": len(edges2),
                           "clock_types": len(clock_types),
                           "relay_types": len(relay_types),
                           "relay_names": relay_types,
                           "edge_hex": THEME_HEX[lab]}
        log(f"[79]   {page2.name}: {len(ids2)} nodes ({len(clock_types)} clock "
            f"+ {len(relay_types)} relays) / {len(edges2)} hop edges, "
            f"{page2.stat().st_size:,} B")
    if len(relay_type_all) != 20:
        cs.fail(f"{len(relay_type_all)} distinct relay types across the three "
                "volumes, expected 20")

    cell_df = pd.DataFrame(cells)
    busiest = cell_df.groupby(["volume", "relay"]).size().reset_index(name="pairs")
    busiest["vol_order"] = busiest["volume"].map(
        {k: i for i, k in enumerate(DATASETS)})
    busiest = (busiest.sort_values(["vol_order", "pairs"],
                                   ascending=[True, False])
               .groupby("volume").head(1))
    busiest_txt = ", ".join(f"{r.volume} {r.relay} ({r.pairs} pairs)"
                            for r in busiest.itertuples())
    manifest = {
        "script": "analysis/79_clock_relay_network.py",
        "operation": "79 — the clock pairs connected only through one NON-clock "
                     "neuron with no direct synapse, conserved in all three "
                     "datasets: the pair network (synapse count, connection "
                     "ratio, adjusted ratio) plus the relay-resolved two-hop "
                     "network with each volume's relay types drawn",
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
                   "line_style": "dashed",
                   "alpha_bands": [
                       {"label": label,
                        "upper": (None if upper == float("inf") else upper),
                        "alpha": alpha, "edges": bin_counts[label]}
                       for label, upper, alpha in m69.WEIGHT_BINS],
                   "edge_weights": [float(edges["weight"].min()),
                                    float(edges["weight"].max())]},
        "relay_values": "each hop edge = that hop's own type-level >=3 edge "
                        "(weight, plain ratio, >=3-conditioned ratio) from the "
                        "volume's connections_edge.csv, NOT either pair's path "
                        "subset; the hover carries the conserved pair(s) using "
                        "the hop and each path's hop weight",
        "figures_relays": {"clock_types": len(clock_types),
                           "distinct_relay_types": len(relay_type_all),
                           "per_volume": relay_info,
                           "busiest_relay": busiest_txt},
        "pairs": edges.to_dict("records"),
        "gates": [
            "13 pairs qualify in all three volumes",
            "each pair's strongest path exists in every volume",
            "each path hop weight equals 77's path table and never exceeds "
            "its type-edge weight",
            "hop ratios in [0, 1], adjusted >= plain",
            "the pair page embeds 21 nodes / 13 edges and offers the three "
            "metrics",
            "each relay page embeds the 13 clock types + that volume's 10 "
            "relay types and its 23-24 hop edges, every hop a type-level edge "
            "of the volume, in the volume hue, with the three metrics",
            "the three relay pages name 20 distinct relay types",
        ],
    }
    bin_txt = " / ".join(f"{label} {bin_counts[label]}"
                         for label, _upper, _alpha in m69.WEIGHT_BINS)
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
        "fills are the family's normalized plate-page-1 palette. Three more "
        "pages resolve the same pairs into their two hops and draw each "
        "volume's relay types.",
        "",
        f"**Figure 1 (pairs).** `{page.relative_to(be.PROJECT)}` — 21 nodes / "
        f"13 edges, all in `{EDGE_HEX}` with the contra network's "
        "synapse-level opacity bands (1–20 20% / 21–50 40% / 51–100 75% / "
        f">100 100%; edges per band: {bin_txt}) and **DASHED**, because every "
        "edge is an indirect one-interlayer connection. The Connection Metric "
        "offers **Synapse Count / Connection Ratio / Adj. Ratio**, and the "
        "hover names the three relay neurons.",
        "",
        "**Figures 2-4 (relays, one per volume).** "
        + ", ".join(f"`{p.relative_to(be.PROJECT)}` ({info['nodes']} nodes / "
                    f"{info['edges']} edges)" for p, info in
                    ((relay_pages[l], relay_info[l]) for l in DATASETS))
        + f" — {len(clock_types)} clock types + that volume's **10 relay "
        f"types** (20 distinct relay types across the three pages), edges in "
        "the volume hue (FAFB `#FF7F0E` / male-CNS `#1F77B4` / BANC "
        "`#2CA02C`), klay's layered flow so the open view frames the whole "
        "graph. A hop edge carries the hop's own type-level >=3 weight "
        "and both ratios, and its hover names the conserved pair(s) routed "
        "through it with the path's hop weight. The busiest relays by pair "
        f"count: {busiest_txt}.",
        "",
        "**The 13 pairs.** " + "; ".join(
            f"`{r.source}→{r.target}` ({r.weight:.1f} syn, via "
            f"{r.relay_fafb}/{r.relay_mcns}/{r.relay_banc})"
            for r in edges.itertuples()) + ".",
        "",
        "**Basis.** The pair-level hop ratios come from the canonical 77 run's "
        f"`{run_root.name}` per-dataset `connections_edge.csv`; the paths "
        "themselves are `77`'s tracked tables. The relay pages' hop edges are "
        "that same type-level table, so a hop shared by two pairs is one "
        "biological connection with one value.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-relay-network-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[79] record: {record}")
    log("[79] ALL GATES GREEN")


if __name__ == "__main__":
    main()
