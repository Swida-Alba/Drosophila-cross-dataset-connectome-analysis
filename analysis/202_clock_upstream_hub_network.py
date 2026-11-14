#!/usr/bin/env python
"""202 — FM-shared clock-upstream network, with BANC direct support.

Question
    Across all clock types, which strict bilateral upstream type edges are
    shared by FAFB and MCNS, and which shared edges does BANC also carry
    directly at >=3 synapses? The 5th-LNv+LNd and DN1pA hub views are kept
    as detail pages inside the same network folder.

Inputs
    data/clock-upstream-2hop/bilateral/tables/03_bilateral_types_<ds>.csv
    data/clock-upstream-2hop/bilateral/tables/09_hub_upstream_by_type.csv
    DROCAT BANC neuron index and canonical connection cache; the BANC
    direct check uses DROCAT's direct connection fetch
    (`_fetch_path_connections`, the query behind `FindDirectConnections`)
    with the mapped source/target bodyIds at `min_synapse_num=3`.

Outputs
    data/clock-upstream-2hop/bilateral/network/
      README.md, manifest.json
      tables/10_hub_fmshared_edges.csv
      tables/11_hub_network_nodes.csv
      figures/clock_hub_upstream_FMshared_network.html
    records/<date>_type_mapper-clock-upstream-hub-network/

Rule
    An FM-shared edge is a strict bilateral type edge
    (`bilateral_mode == single_neuron` in `03`) present in both FAFB and
    MCNS for the same (clock type, mapper key). BANC support is a direct
    BANC bodyId edge at >=3 synapses between the mapped upstream type and
    the clock type; it is presence-only, never folded into the F/M weight.
    The rendering follows `clock-paths-32types`' FMshared grammar and
    `docs/color_guide.md`: edge hue = presynaptic NT consensus (>=2
    agreeing volumes), solid = BANC direct support, dashed = FAFB+MCNS
    only; edge width/alpha is the FAFB+MCNS mean synapse strength.
    Partner nodes are grey; clock nodes use the 32-type palette.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402

sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "network"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
DIRECT = be.PROJECT / "data" / "processed" / "clock_upstream_hub_network"
HUB_TYPES = ["5th-LNv", "LNd_CRY+_ITP+", "DN1pA"]
PARTNER_GREY = "#E6E6E6"
NT_COLORS = {
    "acetylcholine": "#FFA500", "gaba": "#0000FF",
    "glutamate": "#008000", "serotonin": "#B414B4",
    "dopamine": "#B41E1E", "octopamine": "#800080",
    "histamine": "#00FFFF", "unknown": "#95A5A6",
}
NT_LABELS = {
    "acetylcholine": "ACh", "gaba": "GABA", "glutamate": "Glut",
    "serotonin": "5-HT", "dopamine": "DA", "octopamine": "OA",
    "histamine": "Histamine", "unknown": "No consensus",
}
NT_ORDER = ["acetylcholine", "gaba", "glutamate", "serotonin", "dopamine",
            "octopamine", "histamine", "unknown"]


def norm_nt(value):
    text = str(value or "").strip().lower()
    return text if text in NT_COLORS else "unknown"
FAMILIES = {
    "5th-LNv/LNv": {"5th-LNv", "l-LNv", "s-LNv"},
    "LNd": {"LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-"},
    "DN1": {"DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE"},
    "DN2": {"DN2"},
    "APDN3": {"APDN3a", "APDN3b", "APDN3c", "APDN3d"},
    "CPDN3": {"l-CPDN3"} | {f"s-CPDN3{x}" for x in (
        "a1", "a2", "ab1", "b1", "bd1", "c1", "c2", "cd1", "d1", "d2",
        "d3", "e1", "e2")},
    "LPN": {"LPN"},
}


def family_of(ct):
    for name, members in FAMILIES.items():
        if ct in members:
            return name
    return "other"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
GREEN = "#2E7D32"
ORANGE = "#E07B39"
VISUAL = "#D95F02"
CENTRAL = "#1F4E79"
CLOCK = "#B43030"


def log(*args):
    print(*args, flush=True)


def load_03():
    out = {}
    for lab, safe in SAFES.items():
        d = pd.read_csv(ROOT / "tables" / f"03_bilateral_types_{safe}.csv",
                        dtype={"clock_type": str, "pre_key": str})
        out[lab] = d.copy()
    return out


def fm_edges(t03):
    f = t03["FAFB"][t03["FAFB"].bilateral_mode == "single_neuron"]
    m = t03["MCNS"][t03["MCNS"].bilateral_mode == "single_neuron"]
    cols = ["clock_type", "pre_key", "pre_display", "pre_class",
            "n_targets_L", "n_targets_R", "syn_total", "type_ratio_adj"]
    fm = f[cols].merge(m[cols], on=["clock_type", "pre_key"],
                       suffixes=("_FAFB", "_MCNS"), how="inner")
    fm = fm.sort_values(["clock_type", "pre_key"]).reset_index(drop=True)
    if len(fm) != 132:
        m193.cs.fail(f"expected 132 FM-shared clock edges, found {len(fm)}")
    return fm


def banc_direct(edges):
    """BANC direct bodyId edges at >=3 synapses for the FM edge pairs."""
    idx = pd.read_parquet(be.NEURON_INDEXES / "banc_v888" /
                          "neuron_index.parquet",
                          columns=["bodyId", "type"])
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    clock_of, _ = m193._roster()["BANC"]
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        m193.cs.fail(f"type mapper unavailable: {snap.metadata()}")
    canon = m193._canon_maker("BANC", "banc_v888", snap)
    key = {}
    for b, t in zip(idx.bodyId, idx.type):
        key[b] = clock_of.get(b) or canon(t) or "BANC:unlabelled"
    pre_keys = set(edges.pre_key)
    source_ids = {b for b, k in key.items() if k in pre_keys}
    target_ids = set(clock_of)
    src_native = sorted({t for b, t in zip(idx.bodyId, idx.type)
                         if b in source_ids and t})
    tgt_native = sorted({t for b, t in zip(idx.bodyId, idx.type)
                         if b in target_ids and t})
    if not source_ids or not target_ids:
        m193.cs.fail("BANC direct finding has no source/target bodyIds")
    DIRECT.mkdir(parents=True, exist_ok=True)
    log(f"[202] BANC direct: {len(source_ids)} source bodies / "
        f"{len(src_native)} native types -> {len(target_ids)} clock bodies")
    fc = coana.FindNeuronConnection(
        dataset="banc_v888", sourceNeurons=src_native,
        targetNeurons=tgt_native, min_synapse_num=3, showfig=False,
        saveas=str(DIRECT / "hub_fm_direct"), output_dir=str(DIRECT),
        use_cache=True, skip_bodyId=True, search_columns="type",
        verbose=False)
    if hasattr(fc, "_ensure_banc_connection_cache"):
        fc._ensure_banc_connection_cache()
    raw = fc._fetch_path_connections(sorted(source_ids), sorted(target_ids),
                                     return_polars=True)
    if raw is None:
        m193.cs.fail("BANC direct finding returned no table")
    df = raw.to_pandas()
    if df.empty:
        m193.cs.fail("BANC direct finding returned no rows")
    df["bodyId_pre"] = df.bodyId_pre.astype(str)
    df["bodyId_post"] = df.bodyId_post.astype(str)
    df = (df.groupby(["bodyId_pre", "bodyId_post"], as_index=False)
          .agg(weight=("weight", "sum")))
    df = df[df.weight >= 3].copy()
    df["pre_key"] = df.bodyId_pre.map(key)
    df["clock_type"] = df.bodyId_post.map(clock_of)
    out = {}
    for r in edges.itertuples():
        s = df[(df.clock_type == r.clock_type) & (df.pre_key == r.pre_key)]
        out[(r.clock_type, r.pre_key)] = {
            "banc_direct": bool(len(s)),
            "banc_direct_syn": float(s.weight.sum()),
            "banc_direct_targets": int(s.bodyId_post.nunique()),
            "banc_direct_pairs": int(len(s)),
        }
    log(f"[202] BANC direct rows {len(df):,}; "
        f"{sum(v['banc_direct'] for v in out.values())}/{len(edges)} "
        "FM edges supported")
    return out


def nt_consensus(fm, t03, direct):
    """Presynaptic NT consensus: >=2 agreeing volumes; else no consensus."""
    out = {}
    for r in fm.itertuples():
        votes = []
        for lab in ("FAFB", "MCNS"):
            q = t03[lab][(t03[lab].clock_type == r.clock_type)
                         & (t03[lab].pre_key == r.pre_key)]
            if len(q):
                votes.append(norm_nt(q.iloc[0].nt_majority))
        if direct[(r.clock_type, r.pre_key)]["banc_direct"]:
            q = t03["BANC"][(t03["BANC"].clock_type == r.clock_type)
                            & (t03["BANC"].pre_key == r.pre_key)]
            if len(q):
                votes.append(norm_nt(q.iloc[0].nt_majority))
        counts = Counter(v for v in votes if v != "unknown")
        top = counts.most_common(1)
        nt = top[0][0] if top and top[0][1] >= 2 else "unknown"
        out[(r.clock_type, r.pre_key)] = nt
    return out


def build_frames(fm, direct, t03):
    rows = []
    nt_map = nt_consensus(fm, t03, direct)
    for r in fm.itertuples():
        b = direct[(r.clock_type, r.pre_key)]
        nt = nt_map[(r.clock_type, r.pre_key)]
        nt_label = NT_LABELS[nt]
        nt_color = NT_COLORS[nt]
        syn_f = float(r.syn_total_FAFB)
        syn_m = float(r.syn_total_MCNS)
        weight = (syn_f + syn_m) / 2.0
        alpha = 0.35 if weight < 100 else (0.65 if weight < 200 else 1.0)
        support = "BANC direct" if b["banc_direct"] else "FAFB+MCNS only"
        mode = t03["BANC"].loc[
            (t03["BANC"].clock_type == r.clock_type)
            & (t03["BANC"].pre_key == r.pre_key), "bilateral_mode"]
        banc_mode = mode.iloc[0] if len(mode) else "absent"
        adj_f = float(r.type_ratio_adj_FAFB)
        adj_m = float(r.type_ratio_adj_MCNS)
        conn_f = float(getattr(r, "conn_ratio_FAFB", np.nan))
        conn_m = float(getattr(r, "conn_ratio_MCNS", np.nan))
        label = (f"NT {nt_label}; FAFB "
                 f"{int(r.n_targets_L_FAFB)}+{int(r.n_targets_R_FAFB)} "
                 f"targets / {syn_f:.0f} syn / adj {adj_f:.1%} / "
                 f"conn {conn_f:.1%}; MCNS "
                 f"{int(r.n_targets_L_MCNS)}+{int(r.n_targets_R_MCNS)} "
                 f"targets / {syn_m:.0f} syn / adj {adj_m:.1%} / "
                 f"conn {conn_m:.1%}; BANC direct "
                 f"{'yes' if b['banc_direct'] else 'no'}"
                 + (f" ({b['banc_direct_syn']:.0f} syn)" if b["banc_direct"]
                    else ""))
        group = ("DN1pA" if r.clock_type == "DN1pA"
                 else "5th-LNv+LNd_CRY+_ITP+")
        rows.append({
            "source": r.pre_key, "target": r.clock_type,
            "clock_type": r.clock_type, "pre_key": r.pre_key,
            "group": group, "family": family_of(r.clock_type),
            "pre_display": r.pre_display_FAFB, "pre_class": r.pre_class_FAFB,
            "weight": weight, "ratio": (conn_f + conn_m) / 2.0,
            "ratio_adj": (adj_f + adj_m) / 2.0,
            "ratio_adj_FAFB": adj_f, "ratio_adj_MCNS": adj_m,
            "conn_ratio_FAFB": conn_f, "conn_ratio_MCNS": conn_m,
            "n_targets_L_FAFB": int(r.n_targets_L_FAFB),
            "n_targets_R_FAFB": int(r.n_targets_R_FAFB),
            "syn_FAFB": syn_f,
            "n_targets_L_MCNS": int(r.n_targets_L_MCNS),
            "n_targets_R_MCNS": int(r.n_targets_R_MCNS),
            "syn_MCNS": syn_m,
            "banc_direct": b["banc_direct"],
            "banc_direct_syn": b["banc_direct_syn"],
            "banc_direct_targets": b["banc_direct_targets"],
            "banc_direct_pairs": b["banc_direct_pairs"],
            "banc_bilateral_mode": banc_mode,
            "nt": nt, "nt_label": nt_label, "nt_color": nt_color,
            "support": support, "edge_group": nt_label,
            "color": nt_color, "arrow_color": nt_color,
            "line_style": "solid" if b["banc_direct"] else "dashed",
            "edge_alpha": alpha, "direction": "upstream-to-clock",
            "edge_label": label,
        })
    edges = pd.DataFrame(rows)

    upstream = edges.drop_duplicates("pre_key")
    node_rows = []
    for r in upstream.itertuples():
        node_rows.append({
            "node": r.pre_key, "label": r.pre_display,
            "role": "upstream", "class": r.pre_class,
            "group": r.group, "family": "upstream",
            "color": PARTNER_GREY,
        })
    clock_colors = m193.cs.normalized_clock_colors()
    for ct in sorted(set(edges.target)):
        node_rows.append({
            "node": ct, "label": ct, "role": "clock", "class": "clock",
            "group": ("DN1pA" if ct == "DN1pA"
                      else "5th-LNv+LNd_CRY+_ITP+"),
            "family": family_of(ct),
            "color": clock_colors.get(ct, CLOCK),
        })
    nodes = pd.DataFrame(node_rows)
    return edges, nodes


def legend(edges):
    present = sorted(set(edges.nt), key=NT_ORDER.index)
    nt_items = [{"label": NT_LABELS[n], "color": NT_COLORS[n],
                 "opacity": 1.0, "line_style": "solid"} for n in present]
    return [
        {"title": "Transmitter (edge, presynaptic)", "items": nt_items},
        {"title": "BANC direct support", "items": [
            {"label": "BANC direct (>=3 syn)", "color": "#374151",
             "opacity": 1.0, "line_style": "solid"},
            {"label": "FAFB+MCNS only", "color": "#374151",
             "opacity": 1.0, "line_style": "dashed"}]},
        {"title": "Adj. ratio (≥ 3 syn; width + opacity)", "items": [
            {"label": "1-5%", "color": "#6B7280", "opacity": 0.35,
             "line_style": "solid"},
            {"label": "5-10%", "color": "#6B7280", "opacity": 0.65,
             "line_style": "solid"},
            {"label": ">10%", "color": "#6B7280", "opacity": 1.0,
             "line_style": "solid"}]},
        {"title": "Nodes", "items": [
            {"label": "Partner (grey)", "color": PARTNER_GREY,
             "opacity": 1.0},
            {"label": "Clock type (palette)", "color": CLOCK,
             "opacity": 1.0}]},
    ]


def build_node_dataset_info(nodes, include_banc=True):
    """Per-dataset hover info: upstream native name + cell count, clock roster.

    Returned as {node: {FAFB: str, MCNS: str[, BANC: str]}} for vispath's
    `node_dataset_info` (shown on node hover and in the edge hover/export).
    """
    p24 = (be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
           / "groups" / "tables" / "24_upstream_type_groups.csv")
    d24 = (pd.read_csv(p24, dtype={"pre_key": str})
           if p24.is_file() else None)
    labs = ("FAFB", "MCNS", "BANC") if include_banc else ("FAFB", "MCNS")
    roster = m193._roster()
    counts = {lab: {t: len(ids) for t, ids in roster[lab][1].items()}
              for lab in labs}
    info = {}
    for r in nodes.itertuples():
        if getattr(r, "role", "") == "upstream" and d24 is not None:
            row = d24[d24.pre_key == r.node]
            if len(row):
                q = row.iloc[0]
                info[r.node] = {
                    lab: (f"{q[f'pre_display_{lab}'] if pd.notna(q[f'pre_display_{lab}']) else r.node} "
                          f"({int(q[f'cells_{lab}'])} cells)")
                    for lab in labs}
                continue
        info[r.node] = {lab: f"{counts[lab].get(r.node, 0)} neurons"
                        for lab in labs}
    return info


def nt_by_dataset():
    """{FAFB/MCNS: {type key: majority canonical NT}} for clock + mapped types."""
    snap = m193.get_mapper_snapshot()
    out = {}
    for lab in ("FAFB", "MCNS"):
        m = m193.META[lab]
        idx = pd.read_parquet(
            be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
            columns=["bodyId", "type", m["nt_col"]])
        idx["bodyId"] = idx.bodyId.astype(str)
        idx["type"] = idx.type.fillna("").astype(str)
        lm = json.loads(m193.cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
        clock_of = {str(b): str(t) for t, ids in
                    zip(lm["custom_label"], lm[m["dsid"]]) for b in ids}
        canon = m193._canon_maker(lab, m["dsid"], snap)
        native = dict(zip(idx.bodyId, idx.type))
        keys = {n: canon(n) for n in set(native.values())}
        lab_of = {b: (clock_of.get(b) or keys.get(native.get(b, ""), ""))
                  for b in native}
        nt = {b: m193._nt(v) for b, v in zip(idx.bodyId, idx[m["nt_col"]])}
        votes = {}
        for b, t in lab_of.items():
            if t:
                votes.setdefault(t, []).append(nt.get(b, "unknown"))
        out[lab] = {t: m193._majority_nt(v)[0] for t, v in votes.items()}
    return out


_POST_INCOMING = {}


def post_incoming_by_dataset(lab):
    """Per post type key: the threshold-free and the >=3 incoming mass.

    The plain (unadjusted) connection ratio is the edge mass over the post
    type's **threshold-free** incoming mass (every pair, weight >= 1, as
    DROCAT's `connection_ratio` uses); the adjusted ratio divides the same
    edge mass by the post type's **>=3** incoming mass. The plain denominator
    therefore contains the adjusted one, so adj >= conn by construction.
    """
    if lab in _POST_INCOMING:
        return _POST_INCOMING[lab]
    m = m193.META[lab]
    idx = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=["bodyId", "type"])
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    lm = json.loads(m193.cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
    clock_of = {str(b): str(t) for t, ids in
                zip(lm["custom_label"], lm[m["dsid"]]) for b in ids}
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        m193.cs.fail(f"type mapper unavailable: {snap.metadata()}")
    canon = m193._canon_maker(lab, m["dsid"], snap)
    native = dict(zip(idx.bodyId, idx.type))
    keys = {n: canon(n) for n in set(native.values())}
    lab_of = {b: (clock_of.get(b) or keys.get(native.get(b, ""), ""))
              for b in native}
    cache = pd.read_parquet(
        be.CACHE / m["safe"] / "connections.parquet",
        columns=["bodyId_post", "weight"])
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    by_body = cache.groupby("bodyId_post").weight.sum()
    ge3_body = cache[cache.weight >= 3].groupby("bodyId_post").weight.sum()

    def _by_type(series):
        type_key = pd.Series([lab_of.get(b, "") for b in series.index],
                             index=series.index)
        g = series.groupby(type_key).sum()
        return g[g.index != ""]

    plain, ge3 = _by_type(by_body), _by_type(ge3_body)
    _POST_INCOMING[lab] = (plain, ge3)
    log(f"[202] incoming mass ({lab}): plain {float(plain.sum()):,.0f} / "
        f">=3 {float(ge3.sum()):,.0f}")
    return _POST_INCOMING[lab]


def attach_connection_ratios(edges, value_cols=None, post_col="target",
                             adj_cols=None):
    """Add `conn_ratio_FAFB/MCNS` (plain, threshold-free denominator).

    The numerator is the same per-dataset edge mass that `ratio_adj_*` uses
    (`syn_*` on the forward frame, `weight_*` on the reverse frame), so the
    adjusted ratio can only exceed the plain one.
    """
    if value_cols is None:
        value_cols = {"FAFB": ("syn_FAFB", "weight_FAFB"),
                      "MCNS": ("syn_MCNS", "weight_MCNS")}
    out = edges.copy()
    recs = out.to_dict("records")
    for lab in ("FAFB", "MCNS"):
        plain, _ = post_incoming_by_dataset(lab)
        vals = []
        for r in recs:
            num = next((r[c] for c in value_cols[lab]
                        if c in r and pd.notna(r[c])), np.nan)
            den = plain.get(r.get(post_col))
            vals.append(float(num) / float(den)
                        if pd.notna(num) and den and float(den) > 0
                        else np.nan)
        out[f"conn_ratio_{lab}"] = vals
        if len(out) and out[f"conn_ratio_{lab}"].isna().all():
            m193.cs.fail(f"{lab}: no connection ratio could be computed "
                         f"(post_col={post_col!r} absent?)")
        adj = (adj_cols or {}).get(lab, f"ratio_adj_{lab}")
        if adj in out.columns:
            bad = out[out[adj].notna() & out[f"conn_ratio_{lab}"].notna()
                      & (out[adj] + 1e-12 < out[f"conn_ratio_{lab}"])]
            if len(bad):
                cols = [c for c in ("source", "target", "pre_key",
                                    "clock_type") if c in bad.columns]
                m193.cs.fail(
                    f"{lab}: adjusted ratio below the plain connection ratio "
                    f"on {len(bad)} edges — "
                    f"{bad[cols].head(3).to_dict('records')}")
    return out


def _pct(v):
    return f"{100 * float(v):.1f}%" if pd.notna(v) else "n/a"


def _mean2(a, b):
    vals = [float(v) for v in (a, b) if pd.notna(v)]
    return sum(vals) / len(vals) if vals else np.nan


def render(edges, nodes, base="clock_hub_upstream_FMshared",
           note_extra="", layout="dagre", node_dataset_info=None,
           fm_only=False, node_legend_items=None):
    FIGURES.mkdir(parents=True, exist_ok=True)
    node_colors = dict(zip(nodes.node, nodes.color))
    node_labels = dict(zip(nodes.node, nodes.label))
    if node_dataset_info is None:
        node_dataset_info = build_node_dataset_info(nodes, include_banc=not fm_only)
    if fm_only:
        #: FM-shared only: every edge solid, no BANC; each edge carries the
        #: per-dataset synapse count, transmitter, plain connection ratio
        #: (threshold-free post mass) and adjusted ratio (>=3 post mass).
        ntds = nt_by_dataset()
        edges = attach_connection_ratios(edges)

        def _val(rec, *keys):
            for k in keys:
                v = rec.get(k)
                if v is not None and pd.notna(v):
                    return v
            return 0

        recs = []
        for r in edges.to_dict("records"):
            src, tgt = r["source"], r["target"]
            sf = _val(r, "syn_FAFB", "weight_FAFB")
            sm = _val(r, "syn_MCNS", "weight_MCNS")
            nf = ntds["FAFB"].get(src, "unknown")
            nm = ntds["MCNS"].get(src, "unknown")
            cf, cm = r.get("conn_ratio_FAFB"), r.get("conn_ratio_MCNS")
            af, am = r.get("ratio_adj_FAFB"), r.get("ratio_adj_MCNS")
            seg = [f"{src}→{tgt}",
                   f"FAFB {sf:.0f} syn [{NT_LABELS[nf]}] "
                   f"conn {_pct(cf)} / adj {_pct(af)}",
                   f"MCNS {sm:.0f} syn [{NT_LABELS[nm]}] "
                   f"conn {_pct(cm)} / adj {_pct(am)}"]
            if "bilateral_receiving_FAFB" in r:
                seg.append(f"recv-bilat F={'Y' if r['bilateral_receiving_FAFB'] else 'N'}"
                           f"/M={'Y' if r['bilateral_receiving_MCNS'] else 'N'}")
            r["edge_label"] = "; ".join(seg)
            r["nt_FAFB"], r["nt_MCNS"] = nf, nm
            r["ratio"] = _mean2(cf, cm)
            r["ratio_adj"] = _mean2(af, am)
            r["line_style"] = "solid"
            recs.append(r)
        edges = pd.DataFrame(recs)
    #: Default metric = adjusted ratio: edge width, the edge filter and the
    #: line opacity all follow it, binned 1-5 % / 5-10 % / >10 % (the three
    #: legend classes). The synapse-strength metric stays in the selector.
    def _adj_alpha(v):
        if pd.isna(v):
            return 0.65
        return 0.35 if v <= 0.05 else (0.65 if v <= 0.10 else 1.0)
    edges = edges.copy()
    edges["edge_alpha"] = [_adj_alpha(v) for v in edges["ratio_adj"]]
    edge_labels = {(r.source, r.target): r.edge_label
                   for r in edges.itertuples()}
    if fm_only:
        note = (
            "FAFB+MCNS FM-shared edges only (no BANC); all edges solid. "
            "Default metric = adjusted ratio: edge width and opacity follow "
            "adj (1-5 % = light, 5-10 % = mid, >10 % = full). Hover carries "
            "each volume's synapse count, transmitter, plain connection ratio "
            "and adjusted ratio. conn = edge mass / the post type's "
            "threshold-free incoming mass; adj = edge mass / its >=3 incoming "
            "mass, so adj >= conn by construction. Edge colour = "
            "presynaptic NT consensus; partner nodes are grey, clock nodes use "
            "the 32-type palette." + note_extra)
    else:
        note = (
            "FAFB+MCNS FMshared strict bilateral edges. Green solid = BANC "
            "direct edge >=3 synapses; orange dashed = no BANC direct edge. "
            "Default metric = adjusted ratio: edge width and opacity follow "
            "adj (1-5 % = light, 5-10 % = mid, >10 % = full). BANC support "
            "is solid/dashed and never folded into the weight. Edge colour = "
            "presynaptic NT consensus (>=2 volumes); partner nodes are grey, "
            "clock nodes use the 32-type palette. Hover: per-volume targets, "
            "synapses, adjusted ratio and plain connection ratio (plain "
            "denominator threshold-free, adjusted >=3, so adj >= conn)."
            + note_extra)
    nt_groups = [{"label": r.edge_group, "color": r.color}
                 for r in edges.drop_duplicates("edge_group").itertuples()]
    edge_legend = [g for g in legend(edges)
                   if not (fm_only and g["title"] == "BANC direct support")]
    if node_legend_items:
        for g in edge_legend:
            if g["title"] == "Nodes":
                g["items"] = list(node_legend_items) + g["items"]
    vp = VisualizePath(
        path_file=edges, output_folder=str(FIGURES), showfig=False,
        verbose=False, color_edges_by_nt=False, network_layout=layout,
        edgeN_limit=500, separate_hemispheres=False,
        hemisphere_desaturate_factor=0.0,
        network_node_universe=nodes.node.tolist(),
        network_node_colors=node_colors,
        network_node_labels=node_labels,
        node_dataset_info=node_dataset_info,
        edge_weight_label="synapses (FAFB+MCNS mean)",
        edge_labels=edge_labels,
        edge_group_legend=nt_groups,
        network_role_legend=False,
        network_edge_legend=edge_legend,
        metric_option_label="Synapse strength (FAFB+MCNS mean)",
        metric_note=note,
        adj_ratio_threshold=3,
        min_node_size=24, max_node_size=72,
        min_font_size=8, max_font_size=16,
        edge_label_font_size=8, min_edge_width=0.8, max_edge_width=12)
    vp.base_filename = base
    vp.dagre_rank_dir = "LR"
    vp.build_network()
    page = vp.create_network()
    generated = FIGURES / f"{base}_network.html"
    page = Path(page) if page else generated
    if page != generated:
        page.replace(generated)
    if not generated.is_file() or generated.stat().st_size < 100_000:
        m193.cs.fail("vispath network page missing or too small")
    html = generated.read_text(encoding="utf-8")
    needles = (("vpEdgeLegendHost",) if fm_only
               else ("BANC direct", "FAFB+MCNS only", "vpEdgeLegendHost"))
    for needle in needles:
        if needle not in html:
            m193.cs.fail(f"network page lacks {needle!r}")
    if html.count("</body>") != 1:
        m193.cs.fail("network page body anchor missing")
    #: Default metric = adjusted ratio (the user's ask, 2026-11-08): seed the
    #: page's `currentMetric` and the selector, then re-assert it after the
    #: saved settings have restored (a saved layout may carry its own value).
    if "let currentMetric = 'weight';" not in html:
        m193.cs.fail("network page lacks the currentMetric initializer")
    html = html.replace("let currentMetric = 'weight';",
                        "let currentMetric = 'ratio_adj';", 1)
    if '<option value="ratio_adj" >' in html:
        html = html.replace('<option value="ratio_adj" >',
                            '<option value="ratio_adj" selected >', 1)
    elif '<option value="ratio_adj" selected' not in html:
        m193.cs.fail("network page lacks the ratio_adj metric option")
    # Node labels sit *centred on the node* with no white halo box (the user's
    # ask, 2026-11-07): the earlier top-aligned 90 % white chip is gone, so the
    # name reads on the node's own colour and nothing pads the label.
    snippet = (
        "<script>\n(function () {\n"
        "  function patchLabels() {\n"
        "    if (typeof cy === 'undefined' || !cy) {\n"
        "      setTimeout(patchLabels, 100); return;\n"
        "    }\n"
        "    cy.style().selector('node').style({\n"
        "      'text-valign': 'center',\n"
        "      'text-halign': 'center',\n"
        "      'text-margin-y': 0,\n"
        "      'text-background-opacity': 0,\n"
        "      'text-outline-width': 0\n"
        "    }).update();\n"
        "    try {\n"
        "      cy.resize(); cy.fit(undefined, 40);\n"
        "      if (cy.zoom() > 1.2) { cy.zoom(1.2); cy.center(); }\n"
        "    } catch (e) {}\n"
        "  }\n"
        "  function patchMetric() {\n"
        "    if (typeof cy === 'undefined' || !cy) {\n"
        "      setTimeout(patchMetric, 200); return;\n"
        "    }\n"
        "    var sel = document.getElementById('metricSelect');\n"
        "    if (!sel) { return; }\n"
        "    if (sel.value !== 'ratio_adj') {\n"
        "      sel.value = 'ratio_adj';\n"
        "      if (typeof updateMetric === 'function') { updateMetric(); }\n"
        "    }\n"
        "  }\n"
        "  patchLabels();\n"
        "  patchMetric();\n"
        "  setTimeout(patchLabels, 400);\n"
        "  setTimeout(patchMetric, 400);\n"
        "  setTimeout(patchLabels, 1200);\n"
        "  setTimeout(patchMetric, 1200);\n"
        "})();\n</script>\n")
    generated.write_text(html.replace("</body>", snippet + "</body>", 1),
                         encoding="utf-8")
    text = generated.read_text(encoding="utf-8")
    for probe in ("let currentMetric = 'ratio_adj';",
                  '<option value="ratio_adj" selected', "patchMetric",
                  "Adj. ratio", "1-5%", "5-10%"):
        if probe not in text:
            m193.cs.fail(f"network page lacks {probe!r}")
    return generated


def readme(edges, nodes, pages):
    sup = int(edges.banc_direct.sum())
    lines = [
        "# `network/` — FM-shared clock-upstream network",
        "",
        "FAFB and MCNS strict bilateral type edges into **all clock types**,"
        " keeping only edges present in both volumes. Edge hue = the",
        "presynaptic NT consensus from `docs/color_guide.md` (>=2 agreeing",
        "volumes; grey = no consensus); solid = BANC direct at >=3 synapses,",
        "dashed = FAFB+MCNS only. Edge width/alpha = FAFB+MCNS mean synapse",
        "strength; partner nodes are grey and clock nodes use the 32-type",
        "palette. Hover carries the NT, per-volume targets, synapse count,",
        "plain connection ratio, adjusted ratio and BANC direct value.",
        "**Default metric = adjusted ratio**: edge width, the edge filter",
        "and the line opacity follow it, binned 1-5 % / 5-10 % / >10 % (the",
        "synapse-strength metric stays in the selector).",
        "",
        "The FMshared definition and the support grammar follow",
        "`data/clock-paths-32types/CRITERIA.md` §4: shared = exact mapped",
        "FAFB+MCNS edge, BANC support = direct edge finding at >=3 synapses.",
        "",
        "## Summary",
        "",
        f"**{len(edges)} FM-shared edges / {len(nodes)} nodes "
        f"({edges.pre_key.nunique()} upstream types + "
        f"{edges.clock_type.nunique()} clock types); BANC direct support "
        f"{sup}/{len(edges)} ({sup / len(edges):.1%}).** BANC strict",
        "bilateral support is narrower; direct support is the page rule.",
        "",
        "Top edges by FAFB+MCNS mean synapse strength:",
        "",
        "| upstream | clock | class | FAFB L+R / syn | MCNS L+R / syn | BANC direct |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    top = edges.copy()
    top["mean_syn"] = (top.syn_FAFB + top.syn_MCNS) / 2
    for r in top.sort_values("mean_syn", ascending=False).head(12).itertuples():
        lines.append(
            f"| {r.pre_display} | {r.clock_type} | {r.pre_class} | "
            f"{r.n_targets_L_FAFB}+{r.n_targets_R_FAFB} / "
            f"{r.syn_FAFB:.0f} | "
            f"{r.n_targets_L_MCNS}+{r.n_targets_R_MCNS} / "
            f"{r.syn_MCNS:.0f} | "
            f"{'yes' if r.banc_direct else '**no**'} "
            f"({r.banc_direct_pairs} pairs, {r.banc_direct_syn:.0f} syn) |")
    lines += [
        "",
        "Every edge is in `tables/10_fmshared_edges.csv`.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
    ]
    for p in pages:
        name = p.name
        if "clock_upstream_FMshared_all" in name:
            label = "combined all-clock overview"
        elif name.startswith("clock_hub_upstream_FMshared_"):
            label = "hub detail page"
        else:
            label = "clock-family page"
        lines.append(f"| `{p.relative_to(OUT)}` | vispath {label} |")
    lines += [
        "| `tables/10_fmshared_edges.csv` | all FM-shared edges: F/M targets and synapses, BANC direct metrics, support |",
        "| `tables/11_network_nodes.csv` | all network nodes: upstream types + clock targets |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/202_clock_upstream_hub_network.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.html"))
    for extra in (OUT / "README.md", OUT / "manifest.json"):
        if extra.is_file():
            existing.append(extra)
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[202] archived {len(moved)} prior deliverables")
    log(f"[202] FMshared clock-upstream network — {datetime.now():%Y-%m-%d %H:%M:%S}")
    t03 = load_03()
    fm = fm_edges(t03)
    direct = banc_direct(fm)
    fm = attach_connection_ratios(
        fm, post_col="clock_type",
        value_cols={"FAFB": ("syn_total_FAFB",),
                    "MCNS": ("syn_total_MCNS",)},
        adj_cols={"FAFB": "type_ratio_adj_FAFB",
                  "MCNS": "type_ratio_adj_MCNS"})
    edges, nodes = build_frames(fm, direct, t03)
    edges.to_csv(TABLES / "10_fmshared_edges.csv", index=False)
    nodes.to_csv(TABLES / "11_network_nodes.csv", index=False)
    pages = [render(
        edges, nodes, "clock_upstream_FMshared_all",
        note_extra=f" All {edges.clock_type.nunique()} clock types.",
        layout="fcose")]
    for fam, members in FAMILIES.items():
        sub = edges[edges.clock_type.isin(members)]
        if sub.empty:
            continue
        sub_nodes = nodes[nodes.node.isin(set(sub.source) | set(sub.target))]
        pages.append(render(
            sub, sub_nodes, f"clock_upstream_FMshared_{fam.replace('/', '')}",
            note_extra=f" Clock family: {fam} ({sub.clock_type.nunique()} "
                       "clock types).",
            layout="fcose"))
    for group, base in (
            ("DN1pA", "clock_hub_upstream_FMshared_DN1pA"),
            ("5th-LNv+LNd_CRY+_ITP+",
             "clock_hub_upstream_FMshared_5thLNd")):
        sub = edges[edges.group == group]
        sub_nodes = nodes[nodes.node.isin(set(sub.source) | set(sub.target))]
        pages.append(render(
            sub, sub_nodes, base, note_extra=f" Hub page: {group}."))
    (OUT / "README.md").write_text(readme(edges, nodes, pages),
                                   encoding="utf-8")
    manifest = {
        "script": "analysis/202_clock_upstream_hub_network.py",
        "operation": "202 — FM-shared clock-upstream network (all clocks)",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "FM-shared = strict bilateral type edge in both FAFB and "
                "MCNS; BANC support = direct BANC bodyId edge >=3 synapses "
                "via DROCAT direct connection fetch",
        "counts": {"edges": len(edges), "nodes": len(nodes),
                   "banc_direct": int(edges.banc_direct.sum())},
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  (TABLES / "10_fmshared_edges.csv",
                   TABLES / "11_network_nodes.csv", *pages,
                   OUT / "README.md")],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-hub-network")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 202 — FM-shared clock-upstream network  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which strict bilateral upstream edges of all clock",
        "types are shared by FAFB and MCNS, and which does BANC support",
        "directly at >=3 synapses?",
        "",
        f"**Result.** {len(edges)} FM-shared edges / {len(nodes)} nodes"
        f" ({edges.pre_key.nunique()} upstream types + "
        f"{edges.clock_type.nunique()} clock types); BANC direct support",
        f"{int(edges.banc_direct.sum())}/{len(edges)}. BANC strict bilateral",
        "support is narrower; the page uses direct support. The hub pages",
        "for 5th-LNv+LNd and DN1pA remain as detail views.",
        "",
        "**Method.** Edges are `03` strict bilateral type edges",
        "(`bilateral_mode == single_neuron`) present in both FAFB and MCNS.",
        "BANC support is DROCAT's direct connection fetch",
        "(`_fetch_path_connections`, the query behind",
        "`FindDirectConnections`) over mapped BANC source/clock bodyIds at",
        "`min_synapse_num=3`. The page follows `clock-paths-32types`'",
        "FMshared grammar and `docs/color_guide.md`: edge hue = presynaptic",
        "NT consensus (>=2 volumes); solid = BANC direct, dashed = FM only;",
        "partner nodes grey, clock nodes palette. Every edge hover carries,",
        "per volume, the targets, synapses, adjusted ratio and **plain",
        "connection ratio** — `conn` = edge mass / the post type's",
        "threshold-free incoming mass; `adj` = the same mass / its >=3",
        "incoming mass, so adj >= conn by construction (gated on all 132",
        "FM edges, both volumes). **Default metric = adjusted ratio**: edge",
        "width, the edge filter and the line opacity follow it, binned",
        "1-5 % / 5-10 % / >10 %; synapse strength stays in the selector.",
        "",
        "**Pages.** " + "; ".join(
            f"`{p.relative_to(be.PROJECT)}`" for p in pages) + ".",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/202_clock_upstream_hub_network.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[202] pages: {', '.join(str(p) for p in pages)}")
    log(f"[202] record: {record}")
    log("[202] DONE")


if __name__ == "__main__":
    main()
