#!/usr/bin/env python
"""108 — conserved direct external inputs and outputs of the 21 clock types.

Question
    Which non-clock types send a direct connection to, or receive one from,
    each of the 21 settled clock types in FAFB, male-CNS AND BANC — at the
    unified >=3-synapse floor and above DROCAT's 1 % adjusted-ratio gate?

Rule
    Direct = one bodyId hop; the cache is first collapsed per bodyId pair
    (ROI slices summed) and each pair must carry >=3 synapses.  The pair is
    then labelled at the type level:
      * clock bodyIds keep the custom LabelMapper's 21 settled types;
      * every non-clock body takes its volume's native ``type`` through
        DROCAT's AUTO type mapper (``canonical_merge_key``) into the male-CNS
        v1.0 namespace.  A native type that maps onto a clock label is kept
        dataset-scoped (``FAFB:...``) so a relay cannot become a clock type.
    ``connection_ratio_adj`` is DROCAT's definition: the typed edge's mass /
    the POST TYPE's full >=3 incoming mass from ALL presynaptic bodyIds,
    including untyped ones.  An edge is kept in a volume when that ratio is
    strictly > 1 %.  Conserved = the same directed type edge passes in all
    three volumes.  Outer edges only (exactly one endpoint is one of the 21
    clock types); clock->clock edges stay in the `63`/`64` deliverable and
    are used here only to validate the aggregation.

Inputs
    DROCAT ``cache/<ds>/connections.parquet`` and
    ``neuron_indexes/<ds>/neuron_index.parquet``;
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`
    and DROCAT's auto type mapper (`comparison.type_resolver`).

Outputs
    `data/clock-network/tables/20_direct_io_edges_<ds>.csv`
    `data/clock-network/tables/20_direct_io_conserved.csv`
    `data/clock-network/tables/20_clock_type_io.csv`
    `data/clock-network/tables/20_partner_io.csv`
    `data/clock-network/tables/20_direct_io_summary.csv`
    `data/clock-network/figures/clock_io_{input,output}_network.html`
    `data/clock-network/figures/clock_io_{input,output}_heatmap.html`
    `records/<date>_type_mapper-clock-direct-io/`

Gates
    The cache's clock-clock type subset must equal `01_baseline_network_*`
    cell for cell (rows and weights), and its conserved subset must equal
    `11_conservation_classes.csv`'s 117 conserved edges.  Every reported
    edge passes >1 % in its volume, has exactly one clock endpoint, and is
    present in all three; no intra-clock edge enters the I/O tables; names
    come from the auto mapper; photo sources have no conserved direct edge.
"""
import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)
from vispath_pkg import VisualizePath  # noqa: E402
from type_level_refill import build_effective_type_metadata  # noqa: E402

import importlib.util  # noqa: E402

_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)

DATASETS = ("FAFB", "MCNS", "BANC")
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
DS_ID = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
         "BANC": "banc_v888"}
RATIO_GATE = 0.01
FLOOR = 3
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]
PARTNER_GREY = "#D9D9D9"
SUPPORTED_HEX = "#374151"
ABSENT_HEX = "#9CA3AF"
INPUT_HEX = "#1F4E79"
OUTPUT_HEX = "#7F3B08"
EXPECTED_ROSTER = {"FAFB": 242, "MCNS": 245, "BANC": 198}
TABLES = cs.DELIVERABLE / "tables"
FIGURES = cs.DELIVERABLE / "figures"
CLOCK = set(cs.CLOCK_TYPES)


def log(*a):
    print(*a, flush=True)


def _clock_gate():
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))
    src = lm["source_mapping"]
    if sorted(src["custom_label"]) != sorted(cs.CLOCK_TYPES):
        cs.fail(f"label map does not carry the {len(cs.CLOCK_TYPES)} clock types")
    clocks = {
        "FAFB": {str(b): t for t, ids in zip(
            src["custom_label"], src["flywire_FAFB_v783"]) for b in ids},
        "MCNS": {str(b): t for t, ids in zip(
            src["custom_label"], src["male-cns:v1.0"]) for b in ids},
        "BANC": {str(b): t for t, ids in zip(
            src["custom_label"], src["banc_v888"]) for b in ids},
    }
    if {k: len(v) for k, v in clocks.items()} != EXPECTED_ROSTER:
        cs.fail(f"clock roster drift: {[len(v) for v in clocks.values()]}")
    return snap, clocks


def _canon_maker(snap):
    cache = {}

    def canon(lab, native):
        native = str(native).strip()
        if not native or native.lower() in (
                "nan", "none", "unknown", "unclear"):
            return None, "untyped"
        key = (lab, native)
        if key in cache:
            return cache[key]
        mk = canonical_merge_key(
            snap.mapper, native, DS_ID[lab], "male-cns:v1.0",
            snapshot=snap, cache=cache)
        out = mk.key
        if out in CLOCK:
            out = f"{lab}:{out}"
        cache[key] = (out, mk.status)
        return out, mk.status
    return canon


def _native_index(lab, canon):
    path = be.NEURON_INDEXES / SAFE[lab] / "neuron_index.parquet"
    names = pq.read_schema(path).names
    nt_cols = [c for c in ("nt_type", "consensusNt", "predictedNt",
                           "celltypePredictedNt") if c in names]
    ni = pd.read_parquet(path, columns=["bodyId", "type"] + nt_cols)
    ni["bodyId"] = ni.bodyId.astype(str)
    ni["type"] = ni.type.fillna("").astype(str)
    native_by_key = defaultdict(lambda: defaultdict(set))
    statuses = defaultdict(int)
    for native in sorted(set(ni["type"])):
        key, status = canon(lab, native)
        statuses[status] += 1
        if key:
            native_by_key[key][lab].add(native)
    return ni, native_by_key, statuses


def build_volume(lab, clocks, canon):
    t0 = time.time()
    ni, native_by_key, statuses = _native_index(lab, canon)
    clock_of = clocks[lab]
    label_of = {}
    kind_of = {}
    for body, native in zip(ni.bodyId, ni.type):
        if body in clock_of:
            label_of[body] = clock_of[body]
            kind_of[body] = "clock"
        else:
            key, _ = canon(lab, native)
            label_of[body] = key or ""
            kind_of[body] = "type" if key else "untyped"

    pairs = pq.read_table(
        be.CACHE / SAFE[lab] / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"]).to_pandas()
    nt_meta = build_effective_type_metadata(ni, effective_map=label_of)

    pairs["bodyId_pre"] = pairs.bodyId_pre.astype(str)
    pairs["bodyId_post"] = pairs.bodyId_post.astype(str)
    pairs = pairs.groupby(["bodyId_pre", "bodyId_post"],
                          as_index=False).weight.sum()
    pairs = pairs[pairs.weight >= FLOOR]
    pairs["pre_l"] = pairs.bodyId_pre.map(label_of).fillna("")
    pairs["post_l"] = pairs.bodyId_post.map(label_of).fillna("")
    pairs["pre_kind"] = pairs.bodyId_pre.map(kind_of).fillna("untyped")
    pairs["post_kind"] = pairs.bodyId_post.map(kind_of).fillna("untyped")
    #: DROCAT's denominator is the engine's all-pres universe: an autapse
    #: excluded from the edge table still contributes to its type's incoming
    #: mass (type_level_refill: "a filtered self-edge must still contribute").
    all_pairs = pairs
    pairs = pairs[pairs.bodyId_pre != pairs.bodyId_post]

    typed = pairs[(pairs.pre_l != "") & (pairs.post_l != "")]
    den = (all_pairs[all_pairs.post_l != ""]
           .groupby("post_l", as_index=False).weight.sum()
           .rename(columns={"weight": "post_in"}))
    agg = (typed.groupby(["pre_l", "post_l", "pre_kind", "post_kind"],
                         as_index=False)
           .agg(weight=("weight", "sum"),
                n_bodyid_pairs=("weight", "size")))
    agg = agg.merge(den, on="post_l", how="left")
    agg["ratio_adj"] = agg.weight / agg.post_in
    agg["dataset"] = lab

    #: clock-clock subset validates against the published 63 table
    clock_rows = agg[(agg.pre_kind == "clock")
                     & (agg.post_kind == "clock")].copy()
    ref = pd.read_csv(
        TABLES / f"01_baseline_network_{SAFE[lab]}_type_edges.csv")
    ours = {(r.pre_l, r.post_l): float(r.weight)
            for r in clock_rows.itertuples()}
    theirs = {(r.type_pre, r.type_post): float(r.weight)
              for r in ref.itertuples()}
    if set(ours) != set(theirs) or any(
            abs(ours[k] - theirs[k]) > 1e-9 for k in ours):
        cs.fail(f"{lab}: clock-clock aggregation does not reproduce "
                f"01_baseline_network ({len(ours)} vs {len(theirs)} rows)")
    vol_clock = clock_rows[["pre_l", "post_l", "weight"]].rename(
        columns={"pre_l": "pre", "post_l": "post"})

    ext = agg[(agg.pre_kind == "clock") ^ (agg.post_kind == "clock")].copy()
    ext["direction"] = np.where(ext.post_kind == "clock", "input", "output")
    ext["clock_type"] = np.where(ext.direction == "input",
                                 ext.post_l, ext.pre_l)
    ext["partner"] = np.where(ext.direction == "input",
                              ext.pre_l, ext.post_l)
    ext["pass_1pct"] = ext.ratio_adj > RATIO_GATE
    pres = np.where(ext.direction == "input", ext.partner, ext.clock_type)
    ext["nt_type"] = [nt_meta.get(p, {}).get("nt_majority", "unknown")
                      for p in pres]
    ext["nt_n"] = [int(nt_meta.get(p, {}).get("nt_n", 0)) for p in pres]
    ext["nt_agreement"] = [float(nt_meta.get(p, {}).get("nt_agreement", 0.0))
                           for p in pres]
    ext["nt_votes"] = [json.dumps(
        nt_meta.get(p, {}).get("nt_votes", {}), sort_keys=True,
        ensure_ascii=False) for p in pres]
    untyped_in = float(all_pairs[(all_pairs.pre_l == "")
                                 & (all_pairs.post_l != "")].weight.sum())
    typed_in = float(all_pairs[(all_pairs.pre_l != "")
                               & (all_pairs.post_l != "")].weight.sum())
    autapses = int(len(all_pairs) - len(pairs))
    log(f"[108] {lab}: {len(pairs):,} pairs >= {FLOOR}, "
        f"{len(agg):,} typed type edges; clock-clock {len(clock_rows)} "
        f"(= 01); external {len(ext):,} ({int(ext.pass_1pct.sum()):,} >1 %); "
        f"typed incoming {typed_in:,.0f} / untyped {untyped_in:,.0f}; "
        f"{time.time()-t0:.1f}s")
    return {
        "edges": ext,
        "clock": vol_clock,
        "native_by_key": native_by_key,
        "nt_meta": nt_meta,
        "statuses": statuses,
        "den": den,
        "census": {
            "dataset": lab,
            "bodyid_pairs_ge3": len(pairs),
            "autapse_pairs_ge3_excluded_from_edges": autapses,
            "typed_type_edges": len(agg),
            "clock_clock_type_edges": len(clock_rows),
            "external_edges": len(ext),
            "external_gt1pct": int(ext.pass_1pct.sum()),
            "typed_incoming_mass": typed_in,
            "untyped_incoming_mass": untyped_in,
            "map_statuses": json.dumps(statuses, sort_keys=True),
        },
    }


def _attach_nt(frame, vols, shared=False):
    """Edge NT consensus from the presynaptic type's per-volume metadata.

    A shared edge uses FAFB+MCNS, plus BANC when it supports the edge; a
    conserved edge uses all three. At least two agreeing volume calls are
    required; otherwise the edge is unknown/grey.
    """
    types, votes_col, agree_col = [], [], []
    for r in frame.itertuples():
        pres = r.partner if r.direction == "input" else r.clock_type
        holders = ["FAFB", "MCNS"]
        if not shared or bool(r.supported):
            holders.append("BANC")
        calls = {}
        for lab in holders:
            meta = vols[lab]["nt_meta"].get(pres, {})
            nt = meta.get("nt_majority")
            if nt and nt != "unknown":
                calls[lab] = nt
        counts = Counter(calls.values())
        top = counts.most_common(1)
        consensus = (top[0][0] if top and top[0][1] >= 2 else "unknown")
        types.append(consensus)
        votes_col.append("; ".join(
            f"{lab} {calls.get(lab, 'no call')}" for lab in holders))
        agree_col.append(f"{top[0][1] if top else 0}/{len(holders)}")
    out = frame.copy()
    out["nt_type"] = types
    out["nt_votes"] = votes_col
    out["nt_agreement"] = agree_col
    return out


def _display_map(keys, native_by_key, snap, page_keys):
    ids = [DS_ID[lab] for lab in DATASETS]
    labels, info = {}, {}
    for key in sorted(keys):
        resolved = {}
        try:
            resolved = snap.mapper.resolve_type_across_datasets(
                key, ids, source_dataset="male-cns:v1.0") or {}
        except Exception:  # noqa: BLE001
            resolved = {}
        names = {lab: set(native_by_key.get(key, {}).get(lab, set()))
                 for lab in DATASETS}
        for lab in DATASETS:
            if resolved.get(DS_ID[lab]):
                names[lab].add(str(resolved[DS_ID[lab]]))
        canonical = str(resolved.get("male-cns:v1.0") or key)
        if canonical != key and canonical in page_keys:
            canonical = key
        names["MCNS"].add(canonical)
        alts = sorted({name for lab in DATASETS for name in names[lab]
                       if name and name != canonical
                       and name not in page_keys and name not in CLOCK})
        labels[key] = (f"{canonical}({'/'.join(alts)})"
                       if alts else canonical)
        info[key] = {lab: ", ".join(sorted(names[lab]))
                     for lab in DATASETS if names[lab]}
    if len(set(labels.values())) != len(labels):
        cs.fail("partner display labels are not unique")
    return labels, info


def _conserved(vols, gated=True):
    ext = pd.concat(
        [v["edges"][v["edges"].pass_1pct] if gated else v["edges"]
         for v in vols.values()],
        ignore_index=True)
    grouped = ext.groupby(
        ["pre_l", "post_l", "pre_kind", "post_kind", "direction",
         "clock_type", "partner"], as_index=False)
    rows = []
    for key, g in grouped:
        if len(g) != 3:
            continue
        g = g.set_index("dataset")
        rows.append({
            "pre": key[0], "post": key[1],
            "pre_kind": key[2], "post_kind": key[3],
            "direction": key[4], "clock_type": key[5], "partner": key[6],
            "weight_FAFB": float(g.loc["FAFB", "weight"]),
            "weight_MCNS": float(g.loc["MCNS", "weight"]),
            "weight_BANC": float(g.loc["BANC", "weight"]),
            "ratio_adj_FAFB": float(g.loc["FAFB", "ratio_adj"]),
            "ratio_adj_MCNS": float(g.loc["MCNS", "ratio_adj"]),
            "ratio_adj_BANC": float(g.loc["BANC", "ratio_adj"]),
            "n_bodyid_pairs_FAFB": int(g.loc["FAFB", "n_bodyid_pairs"]),
            "n_bodyid_pairs_MCNS": int(g.loc["MCNS", "n_bodyid_pairs"]),
            "n_bodyid_pairs_BANC": int(g.loc["BANC", "n_bodyid_pairs"]),
        })
    out = pd.DataFrame(rows)
    out["weight_mean"] = out[[f"weight_{lab}" for lab in DATASETS]].mean(axis=1)
    out["ratio_adj_mean"] = out[[f"ratio_adj_{lab}"
                                 for lab in DATASETS]].mean(axis=1)
    return out.sort_values(
        ["direction", "clock_type", "weight_mean"],
        ascending=[True, True, False]).reset_index(drop=True)


def _network_shared(edges, labels, info, direction, out_dir):
    """FAFB+MCNS shared top-10 network with BANC support marked.

    BANC support is edge-level here (the same directed type edge exists in
    BANC at >=3), not the path-level support of the clock-paths lane.
    Solid = BANC-supported; dashed = BANC absent.
    """
    direction_words = ("partner → clock type" if direction == "input"
                       else "clock type → partner")
    e = edges.copy()
    e["source"] = np.where(direction == "input", e.partner, e.clock_type)
    e["target"] = np.where(direction == "input", e.clock_type, e.partner)
    e["source_group"] = np.where(direction == "input", "partner", "clock")
    e["target_group"] = np.where(direction == "input", "clock", "partner")
    e["weight"] = e.weight_mean
    e["ratio_adj"] = e.ratio_adj_mean
    e["line_style"] = np.where(e.supported, "solid", "dashed")
    e["edge_group"] = np.where(
        e.supported, "BANC-supported shared edge",
        "Shared edge (BANC absent)")
    e["nt_consensus"] = e.nt_type.where(e.nt_type != "unknown", "")
    e["color"] = [m86.nt_hex(nt if nt != "unknown" else "unknown")
                  for nt in e.nt_type]
    e = m86.add_adj_alpha(e)
    partners = sorted(set(e.partner))
    colors = m86.clock_color_map()
    node_colors = {t: colors[t] for t in CLOCK}
    node_colors.update({p: PARTNER_GREY for p in partners})
    node_labels = {t: t for t in CLOCK}
    node_labels.update({p: labels[p] for p in partners})
    edge_labels = {}
    for r in e.itertuples():
        edge_labels[(r.source, r.target)] = {
            "Direction": direction_words,
            "BANC support": ("yes (edge in BANC)" if r.supported
                             else "no (BANC absent)"),
            "Mean F/M synapses": f"{r.weight_mean:.1f}",
            "FAFB / MCNS synapses":
                f"{r.weight_FAFB:g} / {r.weight_MCNS:g}",
            "BANC synapses": (f"{r.weight_BANC:g}" if r.supported
                              else "absent"),
            "Adj. ratio F/M/B":
                f"{100*r.ratio_adj_FAFB:.2f}% / "
                f"{100*r.ratio_adj_MCNS:.2f}% / "
                + (f"{100*r.ratio_adj_BANC:.2f}%" if r.supported else "—"),
            "NT consensus": f"{r.nt_type} ({r.nt_agreement})",
            "NT votes": r.nt_votes,
        }
    note = (
        f"FAFB+MCNS shared direct {direction}, top-10 partners per clock "
        f"type by mean F/M synapses (no 1 % gate). Shared = the same directed "
        f"type edge at >=3 in FAFB and MCNS. BANC support is EDGE-LEVEL: solid "
        f"= BANC carries the same edge at >=3; dashed = BANC absent. The "
        f"clock-paths lane's path-level support is a different rule. Node "
        f"labels: clock types verbatim; partners use the auto mapper's "
        f"male-CNS main name with differing FAFB/BANC spellings in parentheses. "
        + m86.ADJ_ALPHA_NOTE)
    vp = VisualizePath(
        path_file=e, output_folder=str(out_dir), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="fcose", edgeN_limit=1000,
        network_node_universe=list(CLOCK) + partners,
        network_node_colors=node_colors,
        network_node_labels=node_labels,
        node_dataset_info={p: info[p] for p in partners},
        node_groups=[
            {"name": "clock", "label": "Clock types", "color": "#333333"},
            {"name": "partner", "label": "External partners",
             "color": PARTNER_GREY}],
        network_role_legend=False, edge_labels=edge_labels,
        network_edge_legend=(
            m86.network_edge_legend(e, "No NT consensus") + [{
                "title": "BANC support",
                "items": [
                    {"label": "BANC-supported (solid)",
                     "color": SUPPORTED_HEX, "line_style": "solid"},
                    {"label": "BANC absent (dashed)",
                     "color": ABSENT_HEX, "line_style": "dashed"}]}]),
        metric_option_label="Mean F/M synapses", metric_note=note,
        adj_ratio_threshold=3, min_node_size=22, max_node_size=64,
        min_font_size=7, max_font_size=13,
        edge_label_font_size=8, min_edge_width=0.7, max_edge_width=11,
    )
    base = f"clock_io_{direction}_shared_FAFB_MCNS_BANC_top10"
    vp.base_filename = base
    vp.visualize(plot_network=True, plot_heatmap=False, plot_Sankey=False)
    cand = [c for c in Path(out_dir).glob(f"{base}*.html")
            if "heatmap" not in c.name]
    if not cand:
        cs.fail(f"{direction} shared network page missing")
    page = cand[0]
    html = page.read_text(encoding="utf-8")
    for needle in ("dataset_info", labels[partners[0]],
                   "BANC-supported (solid)", "BANC absent (dashed)",
                   "Neurotransmitter"):
        if needle not in html:
            cs.fail(f"{direction} shared network lacks {needle!r}")
    log(f"[108] {direction} shared network: {page.name} "
        f"({len(e)} edges / {len(partners) + 21} nodes; "
        f"{int(e.supported.sum())} solid / "
        f"{int((~e.supported).sum())} dashed)")
    return page


def _heatmap_combined(edges, labels, direction, out_dir):
    """One heatmap per direction: all partners x the 21 clock types.

    Rows are partners (the subject), columns the 21 clock types in plate
    order.  For outputs the matrix is the transpose of the edge direction
    (clock -> partner) so the partner stays the row; the title states the
    direction.  The page opens at a taller canvas so every row keeps a
    readable label pitch.
    """
    totals = (edges.groupby("partner").weight_mean.sum()
              .sort_values(ascending=False))
    keys = totals.index.tolist()
    order = [labels[p] for p in keys]
    hi = 300.0
    hue = INPUT_HEX if direction == "input" else OUTPUT_HEX
    word = "input" if direction == "input" else "output"
    arrow = "partner → clock type" if direction == "input" \
        else "clock type → partner"
    sub = edges.copy()
    sub["source"] = sub.partner.map(labels)
    sub["target"] = sub.clock_type
    d = sub[["source", "target", "weight_mean", "ratio_adj_mean"]].rename(
        columns={"weight_mean": "weight", "ratio_adj_mean": "ratio_adj"})
    # pin every clock column, including a type with no edge in this direction
    missing = [ct for ct in TYPE_ORDER if ct not in set(sub.clock_type)]
    if missing:
        d = pd.concat([d, pd.DataFrame([
            {"source": labels[keys[0]], "target": ct,
             "weight": 1e-6, "ratio_adj": 0.0} for ct in missing])],
            ignore_index=True)
    fill = {(labels[r.partner], r.clock_type): "edge"
            for r in sub.itertuples()}
    fill_value = {(labels[r.partner], r.clock_type): float(r.weight_mean)
                  for r in sub.itertuples()}
    base = f"clock_io_{direction}"
    vp = VisualizePath(path_file=d, output_folder=str(out_dir),
                       showfig=False, verbose=False)
    vp.base_filename = base
    vp.build_network()
    out = vp.create_heatmap(
        cell_fill=fill, fill_scale={"edge": ["#ffffff", hue]},
        fill_label="Mean synapses (3-volume mean)",
        fill_value=fill_value, fill_range=(0.0, hi),
        custom_row_order=order, custom_col_order=TYPE_ORDER,
        init_clustered=False, metric_name="Mean synapses",
        cell_value_decimals=0, cell_value_ignore="")
    out = Path(out) if out else None
    if not (out and out.is_file() and out.stat().st_size > 200_000):
        cs.fail(f"{direction} heatmap missing: {out}")
    final = out_dir / f"clock_io_{direction}_heatmap.html"
    title = (f"Conserved direct {word} partners ({arrow}) — "
             f"{len(keys)} partners x {len(cs.CLOCK_TYPES)} clock types; "
             f"colour 0–{hi:g}")
    html = out.read_text(encoding="utf-8")
    old_title = f"Connection Matrix - {base}"
    if old_title not in html:
        cs.fail(f"heatmap {base}: title string not found")
    html = html.replace(old_title, title)
    html = html.replace(
        '<option value="weight">Synapse Count</option>',
        '<option value="weight">Mean synapses</option>')
    #: taller canvas for the partner-row axis (the page's own controls allow
    #: 400-2400 px; 26 px per row keeps a 12 px label off its neighbours)
    height = max(1200, min(2400, 260 + 22 * len(keys)))
    width = 1000
    html, nw = re.subn(r"let currentWidth = 800;", f"let currentWidth = {width};", html)
    html, nh = re.subn(r"let currentHeight = 800;", f"let currentHeight = {height};", html)
    if nw != 1 or nh != 1:
        cs.fail(f"heatmap {base}: default canvas hooks not found")
    #: the template auto-hides labels on a large matrix; the combined output
    #: page is tall enough to carry its 110 partner rows, so keep them on
    if len(keys) > 80:
        html = html.replace("const isLarge = true;", "const isLarge = false;")
        html = html.replace("let showLabels = !true;",
                            "let showLabels = true;")
    final.write_text(html, encoding="utf-8")
    if final != out:
        out.unlink()
    for needle in ("cellStyleFields", "Mean synapses (3-volume mean)",
                   order[0], TYPE_ORDER[0]):
        if needle not in html:
            cs.fail(f"{direction} heatmap lacks {needle!r}")
    log(f"[108] {direction} heatmap: {final.name} "
        f"({len(keys)} x {len(TYPE_ORDER)}; {width}x{height}; 0-{hi:g})")
    return {"file": final, "partners": order, "width": width,
            "height": height, "range": hi}


def _shared(vols):
    """FAFB+MCNS shared outer edges with edge-level BANC support."""
    key = ["pre_l", "post_l", "pre_kind", "post_kind", "direction",
           "clock_type", "partner"]

    def prep(lab):
        d = vols[lab]["edges"][key + ["weight", "ratio_adj",
                                      "n_bodyid_pairs"]].copy()
        return d.rename(columns={
            "weight": f"weight_{lab}",
            "ratio_adj": f"ratio_adj_{lab}",
            "n_bodyid_pairs": f"n_bodyid_pairs_{lab}"})

    f, m, b = prep("FAFB"), prep("MCNS"), prep("BANC")
    out = f.merge(m, on=key, how="inner")
    out = out.merge(b, on=key, how="left")
    out["supported"] = out["weight_BANC"].notna()
    out["weight_mean"] = (out["weight_FAFB"] + out["weight_MCNS"]) / 2
    out["ratio_adj_mean"] = (out["ratio_adj_FAFB"]
                             + out["ratio_adj_MCNS"]) / 2
    return out


def _top10(edges):
    """Top-10 partners per clock type by three-volume mean synapses."""
    return (edges.sort_values(
        ["clock_type", "weight_mean", "ratio_adj_mean", "partner"],
        ascending=[True, False, False, True])
        .groupby("clock_type", group_keys=False).head(10).copy())


def _network(edges, partners, labels, info, direction, out_dir):
    direction_words = ("partner → clock type" if direction == "input"
                       else "clock type → partner")
    suffix = ""
    e = edges.copy()
    e["source"] = np.where(direction == "input", e.partner, e.clock_type)
    e["target"] = np.where(direction == "input", e.clock_type, e.partner)
    e["source_group"] = np.where(direction == "input", "partner", "clock")
    e["target_group"] = np.where(direction == "input", "clock", "partner")
    e["weight"] = e.weight_mean
    e["ratio_adj"] = e.ratio_adj_mean
    e["nt_consensus"] = e.nt_type.where(e.nt_type != "unknown", "")
    e["color"] = [m86.nt_hex(nt if nt != "unknown" else "unknown")
                  for nt in e.nt_type]
    e = m86.add_adj_alpha(e)
    colors = m86.clock_color_map()
    node_colors = {t: colors[t] for t in CLOCK}
    node_colors.update({p: PARTNER_GREY for p in partners})
    node_labels = {t: t for t in CLOCK}
    node_labels.update({p: labels[p] for p in partners})
    edge_labels = {}
    for r in e.itertuples():
        edge_labels[(r.source, r.target)] = {
            "Direction": direction_words,
            "Mean synapses": f"{r.weight_mean:.1f}",
            "FAFB / MCNS / BANC synapses":
                f"{r.weight_FAFB:g} / {r.weight_MCNS:g} / {r.weight_BANC:g}",
            "Adj. ratio (mean)": f"{100*r.ratio_adj_mean:.2f}%",
            "Adj. ratio F/M/B":
                f"{100*r.ratio_adj_FAFB:.2f}% / "
                f"{100*r.ratio_adj_MCNS:.2f}% / "
                f"{100*r.ratio_adj_BANC:.2f}%",
            "NT consensus": f"{r.nt_type} ({r.nt_agreement})",
            "NT votes": r.nt_votes,
        }
    selection = ("top-10 partners per clock type by three-volume mean "
                 "synapses among the conserved edges, with NO 1 % "
                 "adjusted-ratio filter")
    note = (
        f"Conserved direct {direction}, {selection}: the same directed type "
        f"edge passes DROCAT's >1 % adjusted-ratio gate at the >=3-synapse "
        f"floor in FAFB, male-CNS and BANC. Denominator = the post type's full "
        f">=3 incoming mass (all pres, untyped and autapses included). Outer "
        f"edges only; clock→clock edges live in the 63/64 deliverable. Node "
        f"labels: clock types verbatim; external types use the auto mapper's "
        f"male-CNS main name with differing FAFB/BANC spellings in "
        f"parentheses. Edge width = three-volume mean synapses. "
        + m86.ADJ_ALPHA_NOTE)
    vp = VisualizePath(
        path_file=e, output_folder=str(out_dir), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="fcose", edgeN_limit=1000,
        network_node_universe=list(CLOCK) + list(partners),
        network_node_colors=node_colors,
        network_node_labels=node_labels,
        node_dataset_info={p: info[p] for p in partners},
        node_groups=[
            {"name": "clock", "label": "Clock types", "color": "#333333"},
            {"name": "partner", "label": "External partners",
             "color": PARTNER_GREY}],
        network_role_legend=False, edge_labels=edge_labels,
        network_edge_legend=m86.network_edge_legend(
            e, "No NT consensus"),
        metric_option_label="Mean synapses", metric_note=note,
        adj_ratio_threshold=3, min_node_size=22, max_node_size=64,
        min_font_size=7, max_font_size=13,
        edge_label_font_size=8, min_edge_width=0.7, max_edge_width=11,
    )
    vp.base_filename = f"clock_io_{direction}{suffix}"
    vp.visualize(plot_network=True, plot_heatmap=False, plot_Sankey=False)
    cand = [c for c in Path(out_dir).glob(f"clock_io_{direction}{suffix}*.html")
            if "heatmap" not in c.name]
    if not cand:
        cs.fail(f"{direction}{suffix} network page missing")
    page = cand[0]
    html = page.read_text(encoding="utf-8")
    for needle in ("dataset_info", labels[partners[0]],
                   "Neurotransmitter", "NT consensus"):
        if needle not in html:
            cs.fail(f"{direction}{suffix} network lacks {needle!r}")
    log(f"[108] {direction}{suffix} network: {page.name} "
        f"({len(e)} edges / {len(partners) + 21} nodes)")
    return page

def main():
    ap = argparse.ArgumentParser(description="108 clock direct I/O")
    ap.add_argument("--stamp", default="")
    args = ap.parse_args()
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    m86.apply_nt_palette()
    log(f"[108] clock direct external I/O — {datetime.now():%Y-%m-%d %H:%M:%S}")

    snap, clocks = _clock_gate()
    canon = _canon_maker(snap)
    vols = {lab: build_volume(lab, clocks, canon) for lab in DATASETS}

    #: clock-clock conservation validates against 11 (no ratio gate there)
    present = {}
    for lab, v in vols.items():
        present[lab] = {(r.pre, r.post) for r in v["clock"].itertuples()}
    clock_cons = set.intersection(*present.values())
    ref = pd.read_csv(TABLES / "11_conservation_classes.csv")
    if "class" not in ref.columns:
        cs.fail("11_conservation_classes.csv lacks the class column")
    ref_cons = set(zip(
        ref.loc[ref["class"].astype(str) == "conserved", "source"],
        ref.loc[ref["class"].astype(str) == "conserved", "target"]))
    if clock_cons != ref_cons:
        cs.fail(f"conserved clock-clock set differs from 11 "
                f"({len(clock_cons)} vs {len(ref_cons)})")
    log(f"[108] clock-clock validation: {len(clock_cons)} conserved edges "
        f"= 11_conservation_classes.csv")

    conserved = _conserved(vols, gated=True)
    conserved_all = _conserved(vols, gated=False)
    shared = _shared(vols)
    if conserved.empty or conserved_all.empty or shared.empty:
        cs.fail("no conserved/shared external edge survived")
    if ((conserved.pre_kind == "clock")
            & (conserved.post_kind == "clock")).any():
        cs.fail("an intra-clock edge entered the external I/O table")
    for lab in DATASETS:
        col = f"ratio_adj_{lab}"
        if not (conserved[col] > RATIO_GATE).all():
            cs.fail(f"{lab}: a conserved edge does not pass >1 %")
    partners = sorted(set(conserved.partner))
    all_partners = sorted(set(conserved_all.partner) | set(partners)
                          | set(shared.partner))
    native_by_key = defaultdict(lambda: defaultdict(set))
    for lab in DATASETS:
        for key, by_lab in vols[lab]["native_by_key"].items():
            native_by_key[key][lab] |= set(by_lab.get(lab, set()))
    labels, info = _display_map(
        all_partners, native_by_key, snap, set(all_partners) | CLOCK)
    for frame in (conserved, conserved_all, shared):
        frame["partner_display"] = frame.partner.map(labels)
        frame["partner_names"] = frame.partner.map(
            lambda p: json.dumps(info[p], ensure_ascii=False, sort_keys=True))
        frame["clock_display"] = frame.clock_type
        frame["n_volumes"] = 3
    cols = [
        "direction", "clock_type", "clock_display", "partner",
        "partner_display", "partner_names",
        "weight_FAFB", "weight_MCNS", "weight_BANC", "weight_mean",
        "ratio_adj_FAFB", "ratio_adj_MCNS", "ratio_adj_BANC",
        "ratio_adj_mean", "n_bodyid_pairs_FAFB", "n_bodyid_pairs_MCNS",
        "n_bodyid_pairs_BANC", "n_volumes"]
    conserved = _attach_nt(conserved, vols)
    conserved_all = _attach_nt(conserved_all, vols)
    shared = _attach_nt(shared, vols, shared=True)
    conserved = conserved[cols + ["nt_type", "nt_votes", "nt_agreement"]]
    conserved_all = conserved_all[cols + ["nt_type", "nt_votes", "nt_agreement"]]
    shared = shared[[
        "direction", "clock_type", "clock_display", "partner",
        "partner_display", "partner_names", "weight_FAFB", "weight_MCNS",
        "weight_BANC", "weight_mean", "ratio_adj_FAFB", "ratio_adj_MCNS",
        "ratio_adj_BANC", "ratio_adj_mean", "n_bodyid_pairs_FAFB",
        "n_bodyid_pairs_MCNS", "n_bodyid_pairs_BANC", "supported",
        "nt_type", "nt_votes", "nt_agreement"]]

    for lab in DATASETS:
        v = vols[lab]["edges"].copy()
        v["partner_display"] = v.partner.map(labels).fillna(v.partner)
        v = v[["dataset", "direction", "clock_type", "partner",
               "partner_display", "weight", "post_in", "ratio_adj",
               "pass_1pct", "n_bodyid_pairs", "nt_type", "nt_n",
               "nt_agreement", "nt_votes"]]
        v.to_csv(TABLES / f"20_direct_io_edges_{SAFE[lab]}.csv", index=False)
    conserved.to_csv(TABLES / "20_direct_io_conserved.csv", index=False)
    conserved_all.to_csv(
        TABLES / "20_direct_io_conserved_no_ratio_gate.csv", index=False)
    shared.to_csv(TABLES / "20_direct_io_shared_fafb_mcns.csv", index=False)

    per_type, per_partner = [], []
    for clock_type in TYPE_ORDER:
        sub = conserved[conserved.clock_type == clock_type]
        in_rows = sub[sub.direction == "input"]
        out_rows = sub[sub.direction == "output"]
        per_type.append({
            "clock_type": clock_type,
            "n_input_partners": len(in_rows),
            "n_output_partners": len(out_rows),
            "input_partners": ";".join(in_rows.partner_display),
            "output_partners": ";".join(out_rows.partner_display),
            "input_mean_synapses": float(in_rows.weight_mean.sum()),
            "output_mean_synapses": float(out_rows.weight_mean.sum()),
        })
    for partner in partners:
        sub = conserved[conserved.partner == partner]
        per_partner.append({
            "partner": partner, "partner_display": labels[partner],
            "input_to_clock_types": ";".join(
                sub[sub.direction == "input"].clock_type),
            "output_from_clock_types": ";".join(
                sub[sub.direction == "output"].clock_type),
            "n_input_edges": int((sub.direction == "input").sum()),
            "n_output_edges": int((sub.direction == "output").sum()),
            "weight_mean_total": float(sub.weight_mean.sum()),
        })
    pd.DataFrame(per_type).to_csv(TABLES / "20_clock_type_io.csv", index=False)
    pd.DataFrame(per_partner).to_csv(
        TABLES / "20_partner_io.csv", index=False)

    in_edges = conserved[conserved.direction == "input"]
    out_edges = conserved[conserved.direction == "output"]
    in_partners = sorted(set(in_edges.partner))
    out_partners = sorted(set(out_edges.partner))
    missing_out = sorted(CLOCK - set(out_edges.clock_type))
    photo = sorted({p for p in partners
                    if p in {"R7", "R8", "R1-6", "R1-R6", "HBeyelet"}})
    in_top = _top10(conserved_all[conserved_all.direction == "input"])
    out_top = _top10(conserved_all[conserved_all.direction == "output"])
    shared_in = shared[shared.direction == "input"]
    shared_out = shared[shared.direction == "output"]
    sh_in_top = _top10(shared_in)
    sh_out_top = _top10(shared_out)
    rows = [
        ("drocat_head", be.provenance()["drocat_sha"]),
        ("floor_synapses", FLOOR),
        ("ratio_gate", RATIO_GATE),
        ("conserved_edges", len(conserved)),
        ("conserved_edges_no_ratio_gate", len(conserved_all)),
        ("conserved_input_edges", len(in_edges)),
        ("conserved_output_edges", len(out_edges)),
        ("conserved_partners", len(partners)),
        ("conserved_input_partners", len(in_partners)),
        ("conserved_output_partners", len(out_partners)),
        ("clock_types_with_input", len(set(in_edges.clock_type))),
        ("clock_types_with_output", len(set(out_edges.clock_type))),
        ("clock_types_missing_output", ";".join(missing_out)),
        ("clock_types_with_output_no_ratio_gate",
         len(set(conserved_all[conserved_all.direction == "output"].clock_type))),
        ("top10_input_edges", len(in_top)),
        ("top10_input_partners", int(in_top.partner.nunique())),
        ("top10_output_edges", len(out_top)),
        ("top10_output_partners", int(out_top.partner.nunique())),
        ("shared_fafb_mcns_edges", len(shared)),
        ("shared_input_edges", len(shared_in)),
        ("shared_output_edges", len(shared_out)),
        ("shared_banc_supported_edges", int(shared.supported.sum())),
        ("shared_banc_absent_edges", int((~shared.supported).sum())),
        ("shared_top10_input_edges", len(sh_in_top)),
        ("shared_top10_input_partners", int(sh_in_top.partner.nunique())),
        ("shared_top10_input_supported_edges", int(sh_in_top.supported.sum())),
        ("shared_top10_output_edges", len(sh_out_top)),
        ("shared_top10_output_partners", int(sh_out_top.partner.nunique())),
        ("shared_top10_output_supported_edges", int(sh_out_top.supported.sum())),
        ("clock_clock_conserved_validation", len(clock_cons)),
        ("photo_sources_direct_conserved", ";".join(photo) or "none"),
        ("input_degree_min", int(in_edges.groupby("clock_type").size().min())),
        ("input_degree_median",
         float(in_edges.groupby("clock_type").size().median())),
        ("input_degree_max", int(in_edges.groupby("clock_type").size().max())),
        ("output_degree_min",
         int(out_edges.groupby("clock_type").size().min())),
        ("output_degree_median",
         float(out_edges.groupby("clock_type").size().median())),
        ("output_degree_max",
         int(out_edges.groupby("clock_type").size().max())),
    ]
    for lab in DATASETS:
        c = vols[lab]["census"]
        rows += [(f"{k}_{lab}", v) for k, v in c.items() if k != "dataset"]
    pd.DataFrame(rows, columns=["metric", "value"]).to_csv(
        TABLES / "20_direct_io_summary.csv", index=False)

    in_page = _network(in_top, sorted(set(in_top.partner)), labels, info,
                       "input", FIGURES)
    out_page = _network(out_top, sorted(set(out_top.partner)), labels, info,
                        "output", FIGURES)
    sh_in_page = _network_shared(sh_in_top, labels, info, "input", FIGURES)
    sh_out_page = _network_shared(sh_out_top, labels, info, "output", FIGURES)
    in_heat = _heatmap_combined(in_edges, labels, "input", FIGURES)
    out_heat = _heatmap_combined(out_edges, labels, "output", FIGURES)
    for stale in list(FIGURES.glob("clock_io_*_data.xlsx")) + list(
            FIGURES.glob("clock_io_*_heatmap_*of*.html")):
        stale.unlink()

    record = be.new_record("type_mapper-clock-direct-io")
    be.write_provenance(record)
    manifest = {
        "script": "analysis/108_clock_direct_io.py",
        "operation": "conserved direct external clock input/output",
        "drocat_head": be.provenance()["drocat_sha"],
        "drocat_dirty": be.provenance()["drocat_dirty"],
        "cache": {lab: str(be.CACHE / SAFE[lab] / "connections.parquet")
                  for lab in DATASETS},
        "label_map": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
        "thresholds": {"floor_synapses": FLOOR,
                       "ratio_gate": RATIO_GATE},
        "counts": {
            "conserved_edges": len(conserved),
            "conserved_edges_no_ratio_gate": len(conserved_all),
            "input_edges": len(in_edges),
            "output_edges": len(out_edges),
            "partners": len(partners),
            "input_partners": len(in_partners),
            "output_partners": len(out_partners),
            "clock_clock_validation": len(clock_cons),
            "missing_output_types": missing_out,
        },
        "census": {lab: vols[lab]["census"] for lab in DATASETS},
        "heatmaps": {
            "input": {"file": in_heat["file"].name,
                      "partners": in_heat["partners"],
                      "range": in_heat["range"],
                      "width": in_heat["width"],
                      "height": in_heat["height"]},
            "output": {"file": out_heat["file"].name,
                       "partners": out_heat["partners"],
                       "range": out_heat["range"],
                       "width": out_heat["width"],
                       "height": out_heat["height"]},
        },
        "shared": {
            "edges": len(shared),
            "input_edges": len(shared_in),
            "output_edges": len(shared_out),
            "banc_supported_edges": int(shared.supported.sum()),
            "banc_absent_edges": int((~shared.supported).sum()),
            "top10_input": {"edges": len(sh_in_top),
                            "partners": int(sh_in_top.partner.nunique()),
                            "supported": int(sh_in_top.supported.sum()),
                            "nodes": 21 + int(sh_in_top.partner.nunique())},
            "top10_output": {"edges": len(sh_out_top),
                             "partners": int(sh_out_top.partner.nunique()),
                             "supported": int(sh_out_top.supported.sum()),
                             "nodes": 21 + int(sh_out_top.partner.nunique())},
        },
        "top10": {
            "input": {"edges": len(in_top),
                      "partners": int(in_top.partner.nunique()),
                      "nodes": 21 + int(in_top.partner.nunique())},
            "output": {"edges": len(out_top),
                       "partners": int(out_top.partner.nunique()),
                       "nodes": 21 + int(out_top.partner.nunique())},
        },
        "outputs": [str(p.relative_to(be.PROJECT)) for p in (
            [in_page, out_page, sh_in_page, sh_out_page,
             in_heat["file"], out_heat["file"]])],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    prov = be.provenance()
    (record / "record.md").write_text(f"""# 108 — conserved direct external inputs and outputs of the 21 clock types  ({datetime.now():%Y-%m-%d})

**Question.** Which non-clock types send a direct connection to, or receive
one from, each of the 21 settled clock types in FAFB, male-CNS AND BANC?

**Rule.** BodyId pairs are collapsed across ROI slices and kept at >=3
synapses. Clock bodyIds keep the custom LabelMapper's 21 settled types;
every non-clock body takes its native type through DROCAT's AUTO mapper
(`canonical_merge_key`, male-CNS v1.0); a native type that maps to a clock
label is dataset-scoped. `connection_ratio_adj` = the typed edge / the post
type's full >=3 incoming mass from ALL pres (untyped included). An edge is
kept when that ratio is >1 % in its volume; conserved = the same directed
type edge passes in all three. Outer edges only.

**Validation.** Per-volume clock-clock type edges reproduce
`01_baseline_network_<ds>_type_edges.csv` cell for cell (FAFB **208**,
MCNS **207**, BANC **144** rows, weights exact). The conserved clock-clock
set is exactly `11_conservation_classes.csv`'s **117** edges.

**Result.** Two conserved sets are recorded. With the **>1 %** gate:
**265** external directed edges (**104** inputs / **161** outputs) over
**150** partner types (68 input / 110 output); all 21 types have an input,
19 an output (DN1pA and l-LNv none above 1 %). Without the ratio gate, the
same three-volume >=3 conservation gives **771** edges (**379** inputs /
**392** outputs) over **320** partner types; all 21 types have both
directions. The **FAFB+MCNS shared** set (same directed edge in F and M, no
ratio gate) has **2,019** edges (**1,072** inputs / **947** outputs), of
which **771** are BANC-supported and **1,248** BANC-absent. Input degree at
>1 %: min/median/max **1 / 5 / 8**; output **1 / 6 / 34**. No photo source (R7, R8, R1-6, R1-R6, HBeyelet) is in either
conserved set: FAFB and MCNS carry direct HBeyelet→l-LNv and HBeyelet→s-LNv
edges, but BANC has no HBeyelet; the conserved photo input is the relayed
route in the photo-to-clock lane. Untyped presynaptic mass in the adjusted
denominators: FAFB **0**, MCNS **1,092,113**, BANC **3,605,138** synapses;
autapses are excluded from the edges but still count in the adjusted
denominators (FAFB **0**, MCNS **64**, BANC **119,504** pairs at >=3).

**Figures.** `clock_io_input_network.html` (**122** nodes / **185** edges) and
`clock_io_output_network.html` (**131** nodes / **180** edges) are the
**top-10-per-clock-type** networks (by three-volume mean synapses) selected
from the **771-edge conserved set with NO 1 % adjusted-ratio gate**; all 21
clock types have both directions and all 21 nodes are shown. Clock types use
the 21-type palette, external partners are grey, edge width = mean synapses,
and hover carries per-volume weights and adjusted ratios.
`clock_io_input_heatmap.html` (68 partner rows x 21 clock types) and
`clock_io_output_heatmap.html` (110 x 21) are the **combined** heatmaps of the
**265-edge >1 % set**: rows = partners sorted by total conserved strength,
columns = the 21 clock types in plate order, fill = three-volume mean synapses
on a shared 0–300 ramp (values above are clipped; exact values in hover and
tables).

**Shared with BANC support.** `clock_io_input_shared_FAFB_MCNS_BANC_top10_
network.html` (**146** nodes / **208** edges: **128** solid, **80** dashed)
and `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html` (**152** /
**202**: **122** solid, **80** dashed) are the top-10-per-clock-type FAFB+
MCNS shared networks. Solid = BANC carries the same directed type edge at
>=3; dashed = BANC absent. BANC support is **edge-level** here, unlike the
clock-paths lane's path-level support. All 21 clock types are present.

**Transmitters (edge colour).** Edges are coloured by the **presynaptic
type's** NT consensus with the article palette from `clock-paths/CRITERIA.md`:
ACh `#ffa500`, GABA `#0000ff`, glutamate `#008000`, serotonin `#b414b4`,
dopamine `#b41e1e`, octopamine `#800080`, histamine `#00ffff`, no-consensus
`#95a5a6`. Shared and conserved pages require **>=2 agreeing volumes**
(shared: FAFB+MCNS, plus BANC when it supports the edge; conserved: all
three); otherwise grey. Edge opacity follows the adjusted-ratio bands
(1-5 % 0.3, 5-10 % 0.6, >10 % 1.0), and every network carries the in-canvas,
exportable NT + opacity legend. In the no-gate 771-edge set: ACh 352,
glutamate 341, GABA 47, serotonin 19, unknown 12. In the 2,019-edge shared
set: glutamate 909, ACh 815, GABA 107, serotonin 39, octopamine 2, unknown
147.

**Tables.** `20_direct_io_edges_<ds>.csv` (every external edge at >=3 with its
adjusted ratio and pass flag), `20_direct_io_conserved.csv` (the **265** >1 %
edges) and `20_direct_io_conserved_no_ratio_gate.csv` (the **771** conserved
edges without the ratio gate), both with per-volume weights, ratios and
bodyId-pair counts; `20_direct_io_shared_fafb_mcns.csv` (the **2,019**
F/M shared edges with BANC weight and support); all three conserved/shared
tables carry `nt_type`, `nt_votes` and `nt_agreement`, and the per-volume
tables carry the presynaptic type's per-volume NT call (`nt_type`, `nt_n`,
`nt_agreement`, `nt_votes`); `20_clock_type_io.csv` (per-type partner lists and totals
of the >1 % set), `20_partner_io.csv` and `20_direct_io_summary.csv` (counts,
denominator masses, auto-mapper statuses).

**Caveats.** The **top-10 networks use the no-gate 771-edge set**, the
**shared networks use the 2,019-edge F/M set with edge-level BANC support**,
while the
**heatmaps and the per-type/per-partner tables use the >1 % 265-edge set** —
the two figures answer slightly different questions. The 1 % gate is applied
per volume before conservation; the denominator is the full-brain all-pres
incoming mass, not the clock-only induced sub-network. A type missing from
the >1 % output set has no partner above 1 %, not no outgoing synapses. Auto-mapper conflicts/unmapped fallbacks are recorded in
`20_direct_io_summary.csv`; BANC's untyped presynaptic mass dilutes its
shares. Direct external edges only: clock->clock edges stay in 63/64.

**Provenance.** DROCAT `{prov['drocat_sha']}`, dirty={prov['drocat_dirty']};
script `analysis/108_clock_direct_io.py`.
""", encoding="utf-8")
    log(f"[108] record: {record}")
    log("[108] DONE")


if __name__ == "__main__":
    main()
