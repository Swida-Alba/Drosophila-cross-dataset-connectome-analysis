#!/usr/bin/env python
"""237 — photo -> clock all-excitatory path summary at min adj ratio >= 3 %.

Question
    Which photoreceptor / ocellar sources reach which clock types through
    all-excitatory relays at the 3 % gate, plus the DIRECT (1-hop)
    photo -> clock connections, with the relay neurons removed?

How
    Two edge classes are drawn on one page:
    * **>= 2-hop (3 % gate).** The integrated photo+OCG 3 % lane's exact
      FAFB+MCNS shared paths (`115_shared_paths.csv`, 2,747 paths) filtered by
      `235`'s all-excitatory rule (every non-clock presynaptic hop AFTER the
      photo source is FAFB+MCNS consensus ACh; the source transmitter and
      clock hops are ignored), keeping only paths with >= 2 hops. The 3 %
      adjusted-ratio gate applies to THIS class only. Each full path collapses
      to one source -> target-clock edge; edge weight = the SUM of the
      constituent paths' min adjusted ratios.
    * **1-hop / direct.** Direct photo -> clock connections at the
      >= 3-synapse floor in BOTH FAFB and male-CNS (shared), read from the
      DROCAT connection cache via the verified direct-fetch recipe. These are
      NOT ratio-gated (the 3 % gate only gates >= 2 hops). A direct edge
      supported by a single bodyId pair in either volume is dropped. Edge
      weight = the sum of the FAFB and MCNS direct adjusted ratios (synapses /
      the clock type's total >=3 incoming mass); hover carries per-dataset
      pairs/synapses/ratios.
    ALL edges are solid and orange; edge opacity encodes the hop count
    (1=1.0, 2=0.8, 3-4=0.6, 5-6=0.4, >=7=0.25), so direct/short connections
    read strongest. The node arrangement baked in the current page is
    preserved across re-runs (only newly added nodes get a generated
    position).

Inputs
    data/clock-paths-32types/photo-to-clock/3pct/tables/115_shared_paths.csv
    data/clock-paths-32types/photo-to-clock/3pct/source_data/{FAFB,MCNS}_paths.csv
    data/processed/clock_network_32types_paths/{photo3pct,ocg3pct}/production/
        <ds>/route_paths_type.csv   (nt_types only)
    DROCAT connection caches (FAFB / male-CNS) for the direct edges
    data/clock_validated_32types/combined_32types_per-dataset.csv (clock bodies)

Outputs
    data/clock-paths-32types/photo-to-clock/3pct/all-excitatory-summary/
      figures/photo_to_clock_all_excitatory_3pct_summary.html
      tables/01_all_excitatory_paths.csv, 02_summary_edges.csv,
             03_summary_nodes.csv, 04_summary.csv,
             05_direct_photo_clock_edges.csv
      README.md, manifest.json
    records/<date>_type_mapper-photo-clock-all-excitatory-summary-3pct/

Gates
    The >= 2-hop all-excitatory path count equals the `208` visual (3 %)
    permissive row minus its 1-hop paths; every direct edge is 1-hop and
    present in both FAFB and MCNS at >= 3 synapses; no relay node is drawn.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "analysis" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m86 = _load("m86", "86_merged_conserved_network.py")
m235 = _load("m235", "235_clock_to_MN_photo_network.py")
m206 = _load("m206", "206_module_allACh_combined.py")

LANE = cs32.CLOCK_PATHS / "photo-to-clock" / "3pct" / "all-excitatory-summary"
TABLES, FIGS = LANE / "tables", LANE / "figures"
CLOCK = set(cs32.CLOCK_TYPES)
COLORS = cs32.normalized_clock_colors()
EDGE_COLOR = "#FFA500"
THRESHOLD = 0.03
SYN_FLOOR = 3
# All edges are solid orange; opacity encodes the hop count (shortest path of
# the pair), so short/direct connections read strongest.
HOP_ALPHA = [(1, 1.0), (2, 0.8), (4, 0.6), (6, 0.4), (99, 0.25)]


def alpha_for(hops):
    for upper, a in HOP_ALPHA:
        if hops <= upper:
            return a
    return HOP_ALPHA[-1][1]
EXPECTED_PATHS = 211  # 208 visual (3 %) permissive row (incl. its 1-hop paths)

# Native source labels per dataset. MCNS splits R7/R8 into d/p/y subtypes and
# spells the R1-6 group `R1-R6`; OCG02a has no MCNS native label.
SRC_NATIVE = {
    "FAFB": {"R1-6": ["R1-6"], "R7": ["R7"], "R8": ["R8"],
             "HBeyelet": ["HBeyelet"],
             **{o: [o] for o in ["OCG01a", "OCG01b", "OCG01d", "OCG01e",
                                 "OCG01f", "OCG02a", "OCG02c"]}},
    "MCNS": {"R1-6": ["R1-R6"], "R7": ["R7d", "R7p", "R7y"],
             "R8": ["R8d", "R8p", "R8y"], "HBeyelet": ["HBeyelet"],
             **{o: [o] for o in ["OCG01a", "OCG01b", "OCG01d", "OCG01e",
                                 "OCG01f", "OCG02c"]}},
}
DS = {"FAFB": ("flywire_FAFB_v783", "FAFB_bodyIds", "flywire_FAFB_v783"),
      "MCNS": ("male-cns:v1.0", "MCNS_bodyIds", "male-cns_v1_0")}


def log(*a):
    print("[237]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[237] {msg}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def multi_edges(paths):
    """ >= 2-hop all-excitatory edges (3 % gate class); solid orange with
    opacity set by the hop count.

    Edge weight = the SUM of the constituent paths' min adjusted ratios.
    """
    rec = {}
    for r in paths.itertuples(index=False):
        x = rec.setdefault((r.source, r.target),
                           {"n": 0, "hops": Counter(), "ratio": 0.0})
        x["n"] += 1
        x["hops"][int(r.hops)] += 1
        x["ratio"] += float(r.min_ratio_adj)
    rows = []
    for (source, target), x in sorted(rec.items()):
        hs = sorted(x["hops"])
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        rows.append({
            "source": source, "target": target, "edge_class": "multi",
            "weight": x["ratio"], "n_paths": x["n"],
            "sum_min_ratio_adj": x["ratio"],
            "hops_min": hs[0], "hops_max": hs[-1], "hops_label": label,
            "hops_short": label.replace(" hops", "h"),
            "hop_distribution": "; ".join(
                f"{h} hops: {x['hops'][h]}" for h in hs),
            "nt_type": "acetylcholine", "nt_consensus": "acetylcholine",
            "nt_agreement": "2/2",
            "nt_votes": "FAFB acetylcholine; MCNS acetylcholine",
            "edge_alpha": alpha_for(hs[0]), "line_style": "solid",
            "edge_group": "All-ACh", "class": "all-ACh",
            "color": EDGE_COLOR, "ratio": 0.0, "ratio_adj": 0.0,
        })
    return pd.DataFrame(rows)


def clock_denominators(idxdir, clock):
    """Per clock-type total >=3-synapse incoming mass (all pres), from the
    whole-brain incoming cache; the adjusted-ratio denominator."""
    import polars as pl
    df = pl.read_parquet(be.CACHE / idxdir / "incoming_connections.parquet")
    pair = (df.group_by(["bodyId_pre", "bodyId_post"])
              .agg(pl.sum("weight").alias("w")))
    pair = pair.filter((pl.col("w") >= SYN_FLOOR)
                       & pl.col("bodyId_post").is_in(list(clock)))
    out = {}
    for r in pair.iter_rows(named=True):
        t = clock.get(r["bodyId_post"])
        if t:
            out[t] = out.get(t, 0) + int(r["w"])
    return out


def direct_edges(min_pairs=2):
    """Shared (FAFB+MCNS) direct photo -> clock edges at >= 3 synapses.

    Edges supported by fewer than `min_pairs` bodyId pairs in either volume
    are dropped (a single-pair direct connection is not drawn). Edge weight =
    the sum of the FAFB and MCNS direct adjusted ratios (synapses / the clock
    type's total >=3 incoming mass).
    """
    import coana
    comb = pd.read_csv(
        ROOT / "data/clock_validated_32types/combined_32types_per-dataset.csv",
        dtype=str)
    per = {}
    ratio = {}
    detail = []
    for lab, (ds, col, idxdir) in DS.items():
        clock = {}
        for r in comb.itertuples(index=False):
            ids = getattr(r, col)
            if isinstance(ids, str) and ids:
                for b in ids.split(";"):
                    clock[b.strip()] = r.type32
        den = clock_denominators(idxdir, clock)
        idx = pd.read_parquet(be.NEURON_INDEXES / idxdir / "neuron_index.parquet")
        idx["type"] = idx.type.astype(str).str.strip()
        idx["bodyId"] = idx.bodyId.astype(str)
        agg = {}
        for canon, natives in SRC_NATIVE[lab].items():
            src_ids = sorted(idx[idx.type.isin(natives)].bodyId)
            if not src_ids:
                continue
            fc = coana.FindNeuronConnection(
                dataset=ds, sourceNeurons=natives, targetNeurons=["dummy"],
                min_synapse_num=SYN_FLOOR, skip_bodyId=True, showfig=False,
                use_cache=True, verbose=False)
            raw = fc._fetch_path_connections(src_ids, sorted(clock),
                                             return_polars=True)
            if raw is None:
                continue
            df = raw.to_pandas()
            df["bodyId_pre"] = df.bodyId_pre.astype(str)
            df["bodyId_post"] = df.bodyId_post.astype(str)
            g = (df.groupby(["bodyId_pre", "bodyId_post"], as_index=False)
                   .agg(weight=("weight", "sum")))
            g = g[g.weight >= SYN_FLOOR].copy()
            g["clock"] = g.bodyId_post.map(clock)
            for r in g.itertuples(index=False):
                detail.append({"dataset": lab, "source": canon,
                               "bodyId_pre": r.bodyId_pre,
                               "bodyId_post": r.bodyId_post,
                               "clock": r.clock, "synapses": int(r.weight)})
            for clock_type, gg in g.groupby("clock"):
                a = agg.setdefault((canon, clock_type), [0, 0])
                a[0] += int(len(gg))
                a[1] += int(gg.weight.sum())
        per[lab] = agg
        ratio[lab] = {k: (v[1] / den[k[1]] if den.get(k[1]) else 0.0)
                      for k, v in agg.items()}
    shared = [k for k in sorted(set(per["FAFB"]) & set(per["MCNS"]))
              if min(per["FAFB"][k][0], per["MCNS"][k][0]) >= min_pairs]
    rows = []
    for (source, target) in shared:
        pF, sF = per["FAFB"][(source, target)]
        pM, sM = per["MCNS"][(source, target)]
        rF = ratio["FAFB"][(source, target)]
        rM = ratio["MCNS"][(source, target)]
        weight = rF + rM
        rows.append({
            "source": source, "target": target, "edge_class": "direct",
            "weight": weight, "n_paths": weight,
            "sum_min_ratio_adj": weight,
            "ratio_FAFB": rF, "ratio_MCNS": rM,
            "hops_min": 1, "hops_max": 1, "hops_label": "1 hop (direct)",
            "hops_short": "1h",
            "hop_distribution": f"direct: FAFB {pF}p/{sF}s; MCNS {pM}p/{sM}s",
            "pairs_FAFB": pF, "syn_FAFB": sF, "pairs_MCNS": pM, "syn_MCNS": sM,
            "nt_type": "", "nt_consensus": "", "nt_agreement": "",
            "nt_votes": "", "edge_alpha": alpha_for(1), "line_style": "solid",
            "edge_group": "Direct", "class": "direct",
            "color": EDGE_COLOR, "ratio": 0.0, "ratio_adj": 0.0,
        })
    return pd.DataFrame(rows), pd.DataFrame(detail)


def make_nodes(edges):
    rows = []
    for s in sorted(edges.source.unique()):
        rows.append({"node": s, "role": "source", "color": "#5096e6",
                     "figure": True, "label": s})
    for t in sorted(edges.target.unique()):
        rows.append({"node": t, "role": "target", "color": COLORS[t],
                     "figure": True, "label": t})
    return pd.DataFrame(rows)


def legend_spec():
    return [
        {"title": "Edge label",
         "items": [{"label": "hops (h); range if mixed", "color": EDGE_COLOR,
                    "opacity": 1.0, "line_style": "solid"}]},
        {"title": "Edge width",
         "items": [{"label": "sum of min adjusted ratios (added over the "
                    "edge's paths / direct connections)", "color": EDGE_COLOR,
                    "opacity": 1.0, "line_style": "solid"}]},
        {"title": "Edge opacity = hops (all solid orange)",
         "items": [{"label": "1 hop (direct)", "color": EDGE_COLOR,
                    "opacity": 1.0, "line_style": "solid"},
                   {"label": "2 hops", "color": EDGE_COLOR, "opacity": 0.8,
                    "line_style": "solid"},
                   {"label": "3-4 hops", "color": EDGE_COLOR, "opacity": 0.6,
                    "line_style": "solid"},
                   {"label": "5-6 hops", "color": EDGE_COLOR, "opacity": 0.4,
                    "line_style": "solid"},
                   {"label": ">=7 hops", "color": EDGE_COLOR, "opacity": 0.25,
                    "line_style": "solid"}]},
    ]


def read_saved_positions(html_path):
    """Reuse the arrangement already baked in the current page, if any."""
    if not html_path.is_file():
        return {}
    m = re.search(r"const BAKED_LAYOUT = (\{.*?\});\s*\n",
                  html_path.read_text(encoding="utf-8"), re.S)
    if not m:
        return {}
    try:
        return {e["id"]: e["position"]
                for e in json.loads(m.group(1))["positions"]}
    except (ValueError, KeyError):
        return {}


def bake_layout(html_path, edges, saved=None):
    saved = saved or {}
    sources = sorted(edges.source.unique())
    clocks = sorted(edges.target.unique())
    positions = []
    y0 = -120.0 * (len(sources) - 1) / 2
    for i, s in enumerate(sources):
        positions.append({"id": s, "position": saved.get(
            s, {"x": -680.0, "y": y0 + 120.0 * i})})
    radius = 430.0
    for i, t in enumerate(clocks):
        theta = -math.pi / 2 + 2 * math.pi * i / len(clocks)
        positions.append({"id": t, "position": saved.get(
            t, {"x": radius * math.cos(theta),
                "y": radius * math.sin(theta)})})
    baked = json.dumps({"version": 2, "positions": positions},
                       separators=(",", ":"))
    html = html_path.read_text(encoding="utf-8")
    marker = "        let savedLayoutJson = null;\n"
    if marker not in html:
        fail("layout marker missing")
    html = html.replace(
        marker, "        const BAKED_LAYOUT = " + baked + ";\n" + marker, 1)
    old = """        } else {
            // One-time fit at open"""
    new = """        } else if (typeof BAKED_LAYOUT !== 'undefined' && BAKED_LAYOUT) {
            setTimeout(function() {
                applyNetworkState(BAKED_LAYOUT);
                cy.resize();
                cy.fit(null, 120);
                showToast('Photo summary layout', 'success', {
                    label: 'Fit',
                    onClick: function() { cy.fit(null, 90); }
                });
                setTimeout(function() {
                    cy.resize();
                    cy.fit(null, 120);
                }, 1400);
            }, 250);
        } else {
            // One-time fit at open"""
    if old not in html:
        fail("open-view branch missing")
    html = html.replace(old, new, 1)
    html_path.write_text(html, encoding="utf-8")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    log(f"photo -> clock summary (>=2-hop at {THRESHOLD*100:g} % + direct "
        f">= {SYN_FLOOR} syn) — {datetime.now():%Y-%m-%d %H:%M:%S}")
    saved_positions = read_saved_positions(
        FIGS / "photo_to_clock_all_excitatory_3pct_summary.html")
    log(f"reusing {len(saved_positions)} saved node positions")
    paths = m235.strict_photo_paths(CLOCK)
    if len(paths) != EXPECTED_PATHS:
        fail(f"{len(paths)} all-excitatory paths, expected {EXPECTED_PATHS}")
    multi = paths[paths.hops >= 2].copy()
    if multi.min_ratio_adj.min() < THRESHOLD:
        fail("a >=2-hop path is below the 3 % gate")
    me = multi_edges(multi)
    de, detail = direct_edges()
    if not de.empty and not (de.hops_min == 1).all():
        fail("a direct edge is not 1-hop")
    # A pair can carry both a direct and a >=2-hop connection; vispath draws
    # one edge per pair, so fold the multi-hop count into the solid direct
    # edge (direct wins the style) instead of letting the renderer merge rows.
    de = de.copy()
    de["also_multi_paths"] = 0
    overlap = set(zip(me.source, me.target)) & set(zip(de.source, de.target))
    for (s, t) in sorted(overlap):
        mr = me[(me.source == s) & (me.target == t)].iloc[0]
        mask = (de.source == s) & (de.target == t)
        de.loc[mask, "also_multi_paths"] = int(mr.n_paths)
        de.loc[mask, "hops_label"] = f"1h direct + {mr.hops_label}"
        de.loc[mask, "hops_short"] = f"1h+{mr.hops_short}"
        de.loc[mask, "hop_distribution"] = (
            de.loc[mask, "hop_distribution"].iloc[0]
            + f"; >=2-hop: {int(mr.n_paths)} paths ({mr.hop_distribution})")
    edges = pd.concat([me[~me.apply(
        lambda r: (r.source, r.target) in overlap, axis=1)], de],
        ignore_index=True)
    nodes = make_nodes(edges)
    if int(me.n_paths.sum()) != len(multi):
        fail("multi edge path counts do not sum to the >=2-hop path count")
    if set(nodes.node) - (set(edges.source) | set(edges.target)):
        fail("a drawn node is not an edge endpoint (relay leaked)")
    paths.to_csv(TABLES / "01_all_excitatory_paths.csv", index=False)
    edges.to_csv(TABLES / "02_summary_edges.csv", index=False)
    nodes.to_csv(TABLES / "03_summary_nodes.csv", index=False)
    detail.to_csv(TABLES / "05_direct_photo_clock_edges.csv", index=False)
    log(f">=2-hop all-excitatory: {len(multi)} paths / {len(me)} edges "
        f"({len(overlap)} pairs also direct, folded into the solid edge); "
        f"direct shared >=3-syn: {len(de)} edges; drawn {len(edges)} edges / "
        f"{len(nodes)} nodes")

    labels = {}
    for r in edges.itertuples(index=False):
        if r.edge_class == "direct":
            lab = {
                "Hops": r.hops_short,
                "Sum min adj ratio (F+M)": round(r.weight, 4),
                "FAFB": f"{int(r.pairs_FAFB)}p / {int(r.syn_FAFB)}s / "
                        f"{r.ratio_FAFB:.4f}",
                "MCNS": f"{int(r.pairs_MCNS)}p / {int(r.syn_MCNS)}s / "
                        f"{r.ratio_MCNS:.4f}",
            }
            if int(r.also_multi_paths) > 0:
                lab[">=2-hop all-excitatory paths"] = int(r.also_multi_paths)
            labels[(r.source, r.target)] = lab
        else:
            labels[(r.source, r.target)] = {
                "Hops": r.hops_short,
                "All-excitatory paths": int(r.n_paths),
                "Sum min adj ratio": round(r.weight, 4),
                "Hop distribution": r.hop_distribution,
            }
    note = (
        f"Photo -> clock summary: {len(me)} >=2-hop all-excitatory edges over "
        f"{len(multi):,} paths at >= {THRESHOLD*100:g} % adjusted ratio, plus "
        f"{len(de)} direct (1-hop) photo -> clock edges at >= {SYN_FLOOR} "
        "synapses in both FAFB and male-CNS (the 3 % gate applies only to "
        ">=2 hops; direct edges are not ratio-gated). ALL edges are solid "
        "orange; opacity encodes hops (1=1.0, 2=0.8, 3-4=0.6, 5-6=0.4, "
        ">=7=0.25). Relays are removed. Every non-clock hop after the photo "
        "source is FAFB+MCNS consensus ACh; the source transmitter and clock "
        "hops are ignored. Direct edges with a single bodyId pair in either "
        "volume are not drawn. Edge width = the sum of min adjusted ratios; "
        "hover gives path counts and per-dataset pairs/synapses/ratios.")
    out_html = FIGS / "photo_to_clock_all_excitatory_3pct_summary.html"
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"All-ACh": set()},
         "shared_all": {"All-ACh": set()},
         "selected_all": set(), "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="Paths / direct synapses",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"All-ACh": EDGE_COLOR, "Direct": EDGE_COLOR},
        out_dir=FIGS, color_edges_by_nt=False)
    html = out_html.read_text(encoding="utf-8")
    html = html.replace("</body>", m206.hop_script() + "</body>")
    spec = json.dumps(legend_spec(), separators=(",", ":"))
    patched, n = re.subn(r"const edgeLegendSpec = \[.*?\];",
                         f"const edgeLegendSpec = {spec};", html, count=1,
                         flags=re.S)
    if n != 1:
        fail("edge legend spec not found")
    out_html.write_text(patched, encoding="utf-8")
    bake_layout(out_html, edges, saved_positions)

    summary = pd.DataFrame([
        ("threshold_ge2hop", THRESHOLD),
        ("direct_synapse_floor", SYN_FLOOR),
        ("shared_photo_paths", 2747),
        ("all_excitatory_paths_incl_1hop", len(paths)),
        ("ge2hop_all_excitatory_paths", len(multi)),
        ("ge2hop_edges", len(me)),
        ("ge2hop_edges_drawn", len(me) - len(overlap)),
        ("direct_shared_edges", len(de)),
        ("pairs_with_both_classes", len(overlap)),
        ("total_edges_drawn", len(edges)),
        ("photo_sources", int(edges.source.nunique())),
        ("clock_targets", int(edges.target.nunique())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "04_summary.csv", index=False)

    src_counts = multi.source.value_counts()
    dir_lines = "; ".join(
        f"{r.source}->{r.target} (FAFB {int(r.pairs_FAFB)}p/{int(r.syn_FAFB)}s, "
        f"MCNS {int(r.pairs_MCNS)}p/{int(r.syn_MCNS)}s)"
        for r in de.itertuples(index=False))
    readme = [
        f"# Photo -> clock summary (>=2-hop at {THRESHOLD*100:g} % + direct)",
        "",
        f"`figures/{out_html.name}` — **{len(edges)} edges / {len(nodes)} "
        f"nodes**: {len(me) - len(overlap)} >=2-hop all-excitatory edges over "
        f"{len(multi):,} paths (the 3 % gate), plus {len(de)} direct (1-hop) "
        f"edges at >= {SYN_FLOOR} synapses in both FAFB and male-CNS (not "
        "ratio-gated). ALL edges are solid orange; opacity encodes hops "
        "(1=1.0, 2=0.8, 3-4=0.6, 5-6=0.4, >=7=0.25). "
        f"{len(overlap)} pairs carry both classes and keep the >=2-hop path "
        "count in hover. Relays removed; direct edges with a single bodyId "
        "pair in either volume are omitted. Edge width = the sum of min "
        "adjusted ratios. The saved node layout is preserved.",
        "",
        f">=2-hop sources: " + ", ".join(f"{s} {int(c)}" for s, c in
                                        src_counts.items()) + ".",
        "",
        f"**Direct (1-hop) edges:** {dir_lines or 'none'}.",
        "",
        "Tables: `01_all_excitatory_paths.csv` (211 incl. 1-hop), "
        "`02_summary_edges.csv`, `03_summary_nodes.csv`, `04_summary.csv`, "
        "`05_direct_photo_clock_edges.csv` (per-dataset direct bodyId pairs).",
        "",
        "The >=2-hop class is the network form of the `208` visual (3 %) "
        "permissive row minus its 1-hop paths; the direct class adds the "
        "sub-3 % direct connections that the ratio gate would otherwise drop.",
    ]
    (LANE / "README.md").write_text("\n".join(readme) + "\n",
                                   encoding="utf-8")
    files = [TABLES / f"0{i}_{n}.csv" for i, n in
             enumerate(["all_excitatory_paths", "summary_edges",
                        "summary_nodes", "summary",
                        "direct_photo_clock_edges"], 1)]
    files += [out_html, LANE / "README.md"]
    manifest = {
        "script": "analysis/237_photo_clock_all_excitatory_summary_3pct.py",
        "written_at": datetime.now().isoformat(timespec="seconds"),
        "threshold_ge2hop": THRESHOLD, "direct_synapse_floor": SYN_FLOOR,
        "rule": ">=2-hop: all non-clock hops after source are F/M consensus "
                "ACh and >=3 % ratio. 1-hop: shared FAFB+MCNS direct >=3 "
                "synapses and >=2 bodyId pairs per volume, not ratio-gated. "
                "All edges solid orange; opacity = hops; weight = sum of min "
                "adjusted ratios. Saved node layout preserved.",
        "counts": {"ge2hop_paths": len(multi), "ge2hop_edges": len(me),
                   "ge2hop_edges_drawn": len(me) - len(overlap),
                   "direct_edges": len(de),
                   "pairs_with_both_classes": len(overlap),
                   "total_edges_drawn": len(edges), "nodes": len(nodes)},
        "files": {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size,
                                             "sha256": sha256(p)}
                  for p in files},
    }
    (LANE / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    record = be.new_record("type_mapper-photo-clock-all-excitatory-summary-3pct")
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 237 — photo -> clock summary (>=2-hop 3 % + direct)  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Add the 1-hop photo -> clock connections; the 3 % "
        "gate applies only to >=2 hops; all edges solid orange with opacity "
        "encoding hops; drop single-pair direct edges; keep the saved layout.",
        "",
        f"**Result.** {len(multi):,} >=2-hop all-excitatory paths at >=3 % "
        f"({len(me)} edges); {len(de)} direct edges at >=3 synapses shared by "
        f"FAFB+MCNS ({dir_lines or 'none'}); {len(overlap)} pairs carry both "
        f"classes (multi count in hover); {len(edges)} edges / {len(nodes)} "
        "nodes drawn, all solid orange, opacity = hops, width = sum of min "
        "adjusted ratios.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/237_photo_clock_all_excitatory_summary_3pct.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"{len(edges)} edges / {len(nodes)} nodes -> {out_html}")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()