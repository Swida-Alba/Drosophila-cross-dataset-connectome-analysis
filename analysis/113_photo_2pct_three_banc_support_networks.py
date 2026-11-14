#!/usr/bin/env python
"""113 — the FAFB+MCNS shared 2 % photo→clock network under three BANC supports.

Question
    With FAFB, male-CNS and BANC each pathfound at the **2 % type-level
    adjusted-ratio** gate (>=3 synapses, top-1000 per source-target pair),
    which FAFB+MCNS shared type paths and edges does BANC support, and how
    do three defensible definitions of "support" differ?

Inputs
    data/processed/clock_network/clock_net_photo_to_clock_2pct_fm_banc_v1/
      production/<ds>/route_paths_type.csv   (`112` direct 2 % runs)
    DROCAT's canonical BANC connectivity cache
      cache/banc_v888/connections.parquet
    data/clock_validated_expanded/BANC_validated_198.csv (settled clock types)
    data/processed/clock_network/.../cache from `89`'s type-mapper snapshot

Outputs
    data/clock-paths/photo-to-clock/2pct-direct/tables/113_*
    data/clock-paths/photo-to-clock/2pct-direct/figures/
      photo_to_clock_2pct_shared_banc_direct_edge_support_network.html
      photo_to_clock_2pct_shared_banc_path_support_network.html
      photo_to_clock_2pct_shared_banc_path_edge_support_network.html
    records/<date>_type_mapper-photo-to-clock-2pct-direct/

Rule
    FAFB+MCNS shared = the exact mapped type path is present in both
    volumes.  Edges are the union of shared-path hops, never an edge
    intersection.  BANC support is tested three ways:
      1. direct edge: BANC has a direct mapped type edge at >=3 synapses
         (the canonical BANC connectivity cache, validated clock bodyIds
         use their settled type). The table also carries that edge's
         whole-mass adjusted ratio (mass / the post type's all-pres
         incoming) and a >=2 % flag; the page itself stays presence-only;
      2. path: the complete mapped shared path is present in BANC's
         accepted 2 % paths (R1-6/HBeyelet: the downstream suffix after the
         visual source, via the same borrowed first edge as `101`);
      3. path edge: the edge appears in the union of edges from BANC's
         accepted 2 % paths, even if no complete shared path is present.
    Visual source->first-BANC-layer edges are never BANC-supported in modes
    2/3 (the first BANC hop is borrowed); mode 1 has no BANC source label for
    them.  Clock targets keep the validated LabelMapper labels; relays use
    DROCAT's canonical mapper.

Direct-finding note
    Mode 1 uses DROCAT's direct connection fetch
    (`_fetch_path_connections`, the query behind `FindDirectConnections`)
    with explicit source/target bodyIds at `min_synapse_num=3`. The public
    wrapper's full bodyId matrices and generic plots are skipped because they
    are not part of the support set. `--cache-probe` reproduces the old cache
    aggregation for audit only; it is not the production path.
"""
import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402
sys.path.insert(0, str(be.VISPATH))

_spec101 = importlib.util.spec_from_file_location(
    "m101", Path(__file__).with_name("101_photo_to_clock.py"))
m101 = importlib.util.module_from_spec(_spec101)
_spec101.loader.exec_module(m101)
m99, m89, m86 = m101.m99, m101.m89, m101.m86

ROOT = cs.PROCESSED_RUNS / "clock_net_photo_to_clock_2pct_fm_banc_v1"
PROD = ROOT / "production"
DIRECT_ROOT = ROOT / "banc_direct_finding"
MAPPING = Path("/tmp/mcns_grouped_mapping.json")
LANE = cs.CLOCK_PATHS / "photo-to-clock" / "2pct-direct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
THRESHOLD = 0.02
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = ["FAFB", "MCNS", "BANC"]
CLOCK = set(cs.CLOCK_TYPES)
PHOTO_SOURCES = ["R7", "R8", "R1-6", "HBeyelet"]
VISUAL_SOURCES = {"R1-6", "HBeyelet"}
VISUAL_LABELS = {"L1", "L2", "L3", "L4", "T1", "aMe1", "aMe3", "aMe6a",
                 "aMe10", "MTe40", "cM09"}
#: the mapper's source-group families (the same grouping as `89`); unrelated
#: labels that merely map to R7/R8 (e.g. BANC `mALC6`) stay dataset-local.
R7_FAMILY = {"R7", "R7p", "R7y", "R7d", "R7_unclear"}
R8_FAMILY = {"R8", "R8p", "R8y", "R8d", "R8_unclear"}
#: the label each BANC visual source carries in a mapped path (`101`'s
#: BANC_SOURCE, including MeVP43 -> MTe40).
VISUAL_SOURCE_LABEL = dict(m101.BANC_SOURCE)
#: Ocellar-ganglion projection types are sources in their own lane. The
#: auto mapper can dataset-scope or collide them (BANC OCG01b/OCG01f,
#: OCG02a→OCG02b), so keep these native labels verbatim for BANC support.
OCG_SOURCE_LABELS = {"OCG01a", "OCG01b", "OCG01c", "OCG01d", "OCG01e",
                     "OCG01f", "OCG02a", "OCG02b", "OCG02c", "OCG08"}
MODES = [
    ("direct_edge", "banc_direct_support",
     "direct edge (BANC >=3-synapse type edge)"),
    ("path", "banc_path_support",
     "path (complete shared path in BANC)"),
    ("path_edge", "banc_path_edge_support",
     "path edge (edge in BANC accepted paths)"),
]


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------- #
# Mapped path frames (the same rule as `101`)
# --------------------------------------------------------------------------- #
def load_frames():
    if not (PROD / SAFES["FAFB"] / "route_paths_type.csv").is_file():
        cs.fail("112 production paths are missing; run `112 --stage produce`")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper, cache = snap.mapper, {}
    m101.PROD = PROD
    frames = {lab: m101.load_photo(lab, mapper) for lab in LABELS}
    first = m101.first_edges(frames)
    frames["BANC"] = m101.combine_banc(frames["BANC"], first)
    return frames, snap


def raw_path_counts():
    out = {}
    for lab in LABELS:
        d = pd.read_csv(PROD / SAFES[lab] / "route_paths_type.csv",
                        usecols=["path"])
        out[lab] = len(d)
    return out


BUDGET_STOPS = {"cap", "expansion_cap", "candidate_cap", "time_budget",
                "validation_cap"}


def pair_budget():
    """Per-volume top-1000/budget rows with the applied adjusted cutoff."""
    rows = []
    for lab in LABELS:
        p = PROD / SAFES[lab] / "route_topk_pairs.csv"
        if not p.is_file():
            continue
        d = pd.read_csv(p)
        for r in d.itertuples(index=False):
            src = str(r.source_type)
            if src == "R1-R6":
                src = "R1-6"
            topk = int(r.topk)
            accepted = int(r.accepted)
            stop = str(getattr(r, "stop_reason", ""))
            bound = (float(r.bound)
                     if hasattr(r, "bound") and pd.notna(r.bound) else None)
            capped = (accepted >= topk or stop in BUDGET_STOPS
                      or (stop == "certified" and accepted >= topk))
            applied = bound if capped and accepted > 0 else None
            rows.append({
                "dataset": lab, "source_type": src,
                "target_type": str(r.target_type),
                "topk": topk, "accepted": accepted,
                "certified": bool(r.certified) if hasattr(r, "certified")
                             and pd.notna(r.certified) else None,
                "stop_reason": stop,
                "scope_bound": (float(r.scope_bound)
                                if hasattr(r, "scope_bound")
                                and pd.notna(r.scope_bound) else None),
                "weakest_accepted_adj": bound if accepted > 0 else None,
                "next_bound": (float(r.next_bound)
                               if hasattr(r, "next_bound")
                               and pd.notna(r.next_bound) else None),
                "applied_adj_threshold": applied,
                "budget_blocked": bool(stop in BUDGET_STOPS and accepted == 0),
                "threshold_requested": THRESHOLD,
            })
    out = pd.DataFrame(rows)
    cut = {}
    for r in out[out.dataset.isin(["FAFB", "MCNS"])].itertuples(index=False):
        if r.applied_adj_threshold is not None:
            key = (r.source_type, r.target_type)
            cut[key] = max(cut.get(key, 0.0), float(r.applied_adj_threshold))
    out["shared_applied_adj_threshold"] = [
        cut.get((r.source_type, r.target_type))
        if r.dataset in ("FAFB", "MCNS") else None
        for r in out.itertuples(index=False)]
    return out


# --------------------------------------------------------------------------- #
# BANC direct type edges (validated, independent of the pathfinding result)
# --------------------------------------------------------------------------- #
def _banc_body_types():
    """bodyId -> (canonical type, visual-source type, NT) for every BANC neuron.

    Validated clock bodyIds take their settled type (their native BANC type is
    not the clock label, and several native types are shared by two settled
    types).  A non-validated neuron whose native label maps to a clock or photo
    source label is kept dataset-local so a relay can never become a clock or a
    source.  The `vis` column keeps a visual-source label for a BANC source type
    only, matching the way `101` writes the first BANC hop of a visual path.
    """
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["bodyId", "type", "nt_type"]).drop_duplicates("bodyId")
    idx["bodyId"] = idx.bodyId.astype(str)
    val = pd.read_csv(cs.BANC_CSV, dtype=str)
    label_col = "type32" if "type32" in val.columns else "settled_type"
    settled = dict(zip(val.bodyId.astype(str), val[label_col]))
    nt_map = cs.live_nt_map()
    snap = m89.get_mapper_snapshot()
    mapper, cache = snap.mapper, {}
    mapped = {}
    for native in [str(x) for x in idx.type.dropna().unique()]:
        m, _ = m89.map_type("BANC", native, mapper, cache)
        if native in R7_FAMILY:
            m = "R7"
        elif native in R8_FAMILY:
            m = "R8"
        elif native in OCG_SOURCE_LABELS:
            m = native
        elif m in CLOCK or m in PHOTO_SOURCES:
            m = f"banc_v888:{native}"
        mapped[native] = m
    vis = {}
    for native, m in mapped.items():
        if native in VISUAL_SOURCE_LABEL.values():
            vis[native] = native
        elif native in VISUAL_SOURCE_LABEL:
            vis[native] = VISUAL_SOURCE_LABEL[native]
        else:
            vis[native] = m
    idx["canon"] = idx.type.map(
        lambda x: mapped.get(str(x)) if pd.notna(x) else None)
    idx["vis"] = idx.type.map(
        lambda x: vis.get(str(x)) if pd.notna(x) else None)
    is_clock = idx.bodyId.isin(settled)
    idx.loc[is_clock, "canon"] = idx.loc[is_clock, "bodyId"].map(settled)
    idx.loc[is_clock, "vis"] = idx.loc[is_clock, "bodyId"].map(settled)
    idx["nt"] = idx.nt_type.map(lambda x: m89.normalise_nt(x, nt_map))
    idx["native"] = idx.type.astype(str)
    return idx[["bodyId", "native", "canon", "vis", "nt"]]


def _bodyid_edges():
    cache = be.CACHE / "banc_v888" / "connections.parquet"
    if not cache.is_file():
        cs.fail(f"BANC connectivity cache missing: {cache}")
    d = (pl.scan_parquet(cache)
         .select(pl.col("bodyId_pre").cast(pl.Utf8),
                 pl.col("bodyId_post").cast(pl.Utf8), "weight")
         .group_by(["bodyId_pre", "bodyId_post"])
         .agg(pl.col("weight").sum().alias("weight"))
         .filter(pl.col("weight") >= cs.MIN_SYNAPSE)
         .collect())
    return d


def banc_direct_edges(edges, nodes, bodies=None):
    """Direct mapped BANC type edges for the shared edge pairs.

    Returns (canonical_table, visual_table), both keyed by (source, target);
    either table may be empty when the pair is absent.  The visual table is
    consulted only when the shared edge starts at a visual source label.
    """
    bodies = _banc_body_types() if bodies is None else bodies
    conn = _bodyid_edges()
    body_map = pl.from_pandas(bodies.dropna(subset=["canon"]))
    j = (conn
         .join(body_map.rename({"bodyId": "bodyId_pre", "canon": "pre",
                                "vis": "vis_pre", "nt": "nt_pre"}),
               on="bodyId_pre", how="inner")
         .join(body_map.rename({"bodyId": "bodyId_post", "canon": "post",
                                "vis": "vis_post", "nt": "nt_post"}),
               on="bodyId_post", how="inner"))
    node_set = set(nodes)
    j = j.filter(pl.col("post").is_in(list(node_set)))
    # Denominator: every BANC presynaptic edge into the target type, including
    # pres whose own label is not in the shared topology. This is the same
    # all-pres, synapse-unit universe DROCAT's `connection_ratio_adj` uses.
    postmap = body_map.select(
        pl.col("bodyId").alias("bodyId_post"),
        pl.col("canon").alias("post"))
    den = (conn.join(postmap, on="bodyId_post", how="inner")
           .group_by("post").agg(pl.col("weight").sum().alias("denom")))
    # A visual source label (L1/L2/L3/L4) canonicalises to L5; keep the row
    # when EITHER representation is a shared node, then group under the
    # representation that matches the path convention.
    canon = j.filter(pl.col("pre").is_in(list(node_set)))
    vis = j.filter(pl.col("vis_pre").is_in(list(node_set)))
    pairs = pl.DataFrame({"source": [e[0] for e in edges],
                          "target": [e[1] for e in edges]})
    out = {}
    for name, frame, pcol in (("canonical", canon, "pre"),
                              ("visual", vis, "vis_pre")):
        x = (frame.select(pl.col(pcol).alias("source"),
                          pl.col("post").alias("target"), "weight", "nt_pre")
             .join(pairs, on=["source", "target"], how="inner")
             .group_by(["source", "target"])
             .agg([pl.col("weight").sum().alias("banc_direct_weight"),
                   pl.len().alias("banc_direct_n_edges"),
                   pl.col("weight").max().alias("banc_direct_weight_max"),
                   pl.col("nt_pre").drop_nulls().mode().first()
                   .alias("banc_direct_nt")])
             .join(den, left_on="target", right_on="post", how="left")
             .with_columns((pl.col("banc_direct_weight")
                            / pl.col("denom")).alias("banc_direct_adj"))
             .rename({"denom": "banc_direct_denom"}))
        out[name] = {(r["source"], r["target"]): r
                     for r in x.to_dicts()}
    return out["canonical"], out["visual"]


def banc_direct_edges_finddirect(edges, nodes, bodies=None):
    """BANC direct edge finding at >=3 synapses, via DROCAT.

    Source/target are the BANC bodyIds behind the shared topology's pre/post
    labels (visual-source labels use the native source bodyIds). The direct
    finder returns bodyId-level connections; they are mapped to the same
    canonical/visual labels as the paths and grouped into type edges.
    """
    bodies = _banc_body_types() if bodies is None else bodies
    body_map = bodies.set_index("bodyId")
    canon_ids, vis_ids = defaultdict(set), defaultdict(set)
    for r in bodies.itertuples(index=False):
        canon_ids[r.canon].add(r.bodyId)
        vis_ids[r.vis].add(r.bodyId)
    pre_nodes = {e[0] for e in edges}
    post_nodes = {e[1] for e in edges}
    source_ids, target_ids = set(), set()
    missing_pre, missing_post = set(), set()
    for n in pre_nodes:
        ids = vis_ids.get(n, set()) if n in VISUAL_LABELS else canon_ids.get(n, set())
        if ids:
            source_ids |= ids
        else:
            missing_pre.add(n)
    for n in post_nodes:
        ids = canon_ids.get(n, set())
        if ids:
            target_ids |= ids
        else:
            missing_post.add(n)
    if not source_ids or not target_ids:
        cs.fail("BANC direct finding has no source or target bodyIds")
    # Query by native type labels: getNeurons resolves labels quickly, while
    # 13k individual bodyIds made InitializeNeuronInfo impractically slow.
    source_native = sorted({
        str(x) for x in bodies.loc[
            bodies.canon.isin(pre_nodes) | bodies.vis.isin(pre_nodes),
            "native"].dropna().unique()})
    target_native = sorted({
        str(x) for x in bodies.loc[
            bodies.canon.isin(post_nodes), "native"].dropna().unique()})
    log(f"[113] direct finding: pre {len(pre_nodes)} nodes "
        f"({len(missing_pre)} unmapped) -> {len(source_ids)} bodyIds / "
        f"{len(source_native)} native types; post {len(post_nodes)} nodes "
        f"({len(missing_post)} unmapped) -> {len(target_ids)} bodyIds / "
        f"{len(target_native)} native types")
    DIRECT_ROOT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saveas = DIRECT_ROOT / f"shared_{stamp}"
    params = {
        "dataset": "banc_v888",
        "sourceNeurons": source_native,
        "targetNeurons": target_native,
        "custom_mapping_file": str(MAPPING),
        "output_dir": str(DIRECT_ROOT),
        "saveas": str(saveas),
        "min_synapse_num": cs.MIN_SYNAPSE,
        "min_ratio": 0.0,
        "min_traversal_probability": 0.0,
        "search_columns": "type",
        "network_layout": "distributed",
        "use_cache": True,
        "cache_only": False,
        "force_API_fetching": False,
        "edgeN_limit": 500,
        "output_format": "csv",
        "skip_bodyId": True,
        "drop_untyped": True,
        "custom_source_name": "photo_2pct_shared",
        "custom_target_name": "photo_2pct_shared",
        "separate_hemispheres": False,
        "hemisphere_filter": "both",
        "keep_only_hemisphere_conserved_connections": False,
        "symmetry_analysis": False,
        "showfig": False,
    }
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    if dropped:
        log(f"[113] direct finding dropped kwargs: {sorted(dropped)}")
    fc = coana.FindNeuronConnection(**kept)
    # Use DROCAT's direct connection fetch (the same cache query that backs
    # FindDirectConnections) with the exact source/target bodyIds. The public
    # wrapper additionally builds full bodyId matrices and generic plots,
    # which dominate runtime here and are not part of this production.
    if hasattr(fc, "_ensure_banc_connection_cache"):
        fc._ensure_banc_connection_cache()
    raw = fc._fetch_path_connections(
        sorted(source_ids), sorted(target_ids), return_polars=True)
    df = raw.to_pandas() if raw is not None else None
    if df is None or df.empty:
        cs.fail(f"BANC direct finding returned no connections for {saveas}")
    df = df.copy()
    df["bodyId_pre"] = df.bodyId_pre.astype(str)
    df["bodyId_post"] = df.bodyId_post.astype(str)

    def mode_or_none(series):
        s = series.dropna()
        return s.mode().iloc[0] if len(s) else None

    df = (df.groupby(["bodyId_pre", "bodyId_post"], as_index=False)
          .agg(weight=("weight", "sum")))
    df["nt_pre"] = df.bodyId_pre.map(body_map["nt"])
    df["pre_canon"] = df.bodyId_pre.map(body_map["canon"])
    df["pre_vis"] = df.bodyId_pre.map(body_map["vis"])
    df["post_canon"] = df.bodyId_post.map(body_map["canon"])
    df["pre_nt"] = df.nt_pre.map(lambda x: m89.normalise_nt(x, cs.live_nt_map()))
    pair_set = set(edges)
    out = {}
    for name, pcol in (("canonical", "pre_canon"), ("visual", "pre_vis")):
        x = (df.groupby([pcol, "post_canon"], as_index=False)
             .agg(banc_direct_weight=("weight", "sum"),
                  banc_direct_n_edges=("weight", "size"),
                  banc_direct_weight_max=("weight", "max"),
                  banc_direct_nt=("pre_nt", mode_or_none)))
        x = x.rename(columns={pcol: "source", "post_canon": "target"})
        x = x[[(r.source, r.target) in pair_set for r in x.itertuples(index=False)]]
        out[name] = {(r.source, r.target): {
            "banc_direct_weight": float(r.banc_direct_weight),
            "banc_direct_n_edges": int(r.banc_direct_n_edges),
            "banc_direct_weight_max": float(r.banc_direct_weight_max),
            "banc_direct_nt": r.banc_direct_nt,
            "banc_direct_adj": None,
            "banc_direct_denom": None,
        } for r in x.itertuples(index=False)}
    log(f"[113] direct finding rows {len(df):,}; direct type edges "
        f"{len(out['canonical'])} canonical / {len(out['visual'])} visual; "
        f"run {saveas}")
    return out["canonical"], out["visual"]


# --------------------------------------------------------------------------- #
# Edge statistics and the three support fields
# --------------------------------------------------------------------------- #
def _row(by_path, lab, path):
    r = by_path[lab].loc[path]
    return r.iloc[0] if isinstance(r, pd.DataFrame) else r


def edge_rows(shared, frames, by_path, banc_paths, banc_direct):
    banc_direct_c, banc_direct_v = banc_direct
    edges = {}
    path_edges = {}
    for p in shared:
        toks = p.split("->")
        path_edges[p] = list(zip(toks, toks[1:]))
        for i, e in enumerate(path_edges[p]):
            rec = edges.setdefault(e, {
                "paths": set(), "lab": defaultdict(
                    lambda: {"w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()})})
            rec["paths"].add(p)
            for lab in ("FAFB", "MCNS"):
                r = _row(by_path, lab, p)
                x = rec["lab"][lab]
                x["w"] += float(r.weights[i])
                x["r"] += float(r.ratios[i])
                x["adj"] += float(r.ratios_adj[i])
                if r.nt_types[i]:
                    x["nt"][r.nt_types[i]] += 1

    # BANC path-edge list (mode 3) and per-hop metrics for path-supported edges
    banc_edge_stats = defaultdict(lambda: {"n": 0, "w": 0.0, "adj": 0.0,
                                           "nt": Counter()})
    for p in banc_paths:
        toks = p.split("->")
        r = _row(by_path, "BANC", p)
        for i, e in enumerate(zip(toks, toks[1:])):
            if i == 0 and e[0] in VISUAL_SOURCES:
                continue
            rec = banc_edge_stats[e]
            rec["n"] += 1
            rec["w"] += float(r.weights[i])
            rec["adj"] += float(r.ratios_adj[i])
            if r.nt_types[i]:
                rec["nt"][r.nt_types[i]] += 1

    # mode 2: shared paths that are complete in BANC, and the edges they use
    supported_paths = {p for p in shared if p in banc_paths}
    supported_edge_paths = Counter()
    unsupported_edge_paths = Counter()
    for p in shared:
        target = supported_edge_paths if p in supported_paths else \
            unsupported_edge_paths
        for e in path_edges[p]:
            target[e] += 1

    rows = []
    for e, rec in sorted(edges.items()):
        a, b = e
        held = [lab for lab in ("FAFB", "MCNS") if lab in rec["lab"]]
        if len(held) != 2:
            cs.fail(f"shared edge {e} is not held by both FAFB and MCNS")
        w = sum(rec["lab"][lab]["w"] / len(rec["paths"])
                for lab in held) / len(held)
        r = sum(rec["lab"][lab]["r"] / len(rec["paths"])
                for lab in held) / len(held)
        adj = sum(rec["lab"][lab]["adj"] / len(rec["paths"])
                  for lab in held) / len(held)
        votes = {lab: (rec["lab"][lab]["nt"].most_common(1)[0][0]
                       if rec["lab"][lab]["nt"] else None) for lab in held}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        n_known = top[0][1] if consensus else 0
        is_visual_first = a in VISUAL_SOURCES
        direct_rec = (banc_direct_v.get(e) if a in VISUAL_LABELS
                      else banc_direct_c.get(e))
        direct = (direct_rec is not None) and not is_visual_first
        path_sup = (supported_edge_paths[e] > 0) and not is_visual_first
        pe = banc_edge_stats.get(e)
        path_edge_sup = (pe is not None) and pe["n"] > 0 and not is_visual_first
        rows.append({
            "source": a, "target": b,
            "weight": w, "ratio": r, "ratio_adj": adj,
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{n_known}/{len(votes)}" if consensus
                            else f"0/{len(votes)}",
            "nt_votes": "; ".join(f"{lab} {votes[lab] or 'no call'}"
                                  for lab in held),
            "weight_FAFB": rec["lab"]["FAFB"]["w"] / len(rec["paths"]),
            "ratio_FAFB": rec["lab"]["FAFB"]["r"] / len(rec["paths"]),
            "adj_FAFB": rec["lab"]["FAFB"]["adj"] / len(rec["paths"]),
            "nt_FAFB": votes.get("FAFB") or "",
            "weight_MCNS": rec["lab"]["MCNS"]["w"] / len(rec["paths"]),
            "ratio_MCNS": rec["lab"]["MCNS"]["r"] / len(rec["paths"]),
            "adj_MCNS": rec["lab"]["MCNS"]["adj"] / len(rec["paths"]),
            "nt_MCNS": votes.get("MCNS") or "",
            "n_shared_paths": len(rec["paths"]),
            "is_visual_first": bool(is_visual_first),
            "intra_clock": bool(a in CLOCK and b in CLOCK),
            "clock_relay": any(
                sum(t in CLOCK for t in p.split("->")) > 1 for p in rec["paths"]),
            "banc_direct_support": bool(direct),
            "banc_direct_weight": (float(direct_rec["banc_direct_weight"])
                                   if direct_rec else None),
            "banc_direct_n_edges": (int(direct_rec["banc_direct_n_edges"])
                                    if direct_rec else None),
            "banc_direct_weight_max": (float(direct_rec["banc_direct_weight_max"])
                                       if direct_rec else None),
            "banc_direct_nt": (direct_rec["banc_direct_nt"]
                               if direct_rec else None),
            "banc_direct_adj": (
                float(direct_rec["banc_direct_adj"])
                if direct_rec and direct_rec.get("banc_direct_adj") is not None
                else None),
            "banc_direct_denom": (
                float(direct_rec["banc_direct_denom"])
                if direct_rec and direct_rec.get("banc_direct_denom") is not None
                else None),
            "banc_direct_adj_support": bool(
                direct and direct_rec
                and direct_rec.get("banc_direct_adj") is not None
                and float(direct_rec["banc_direct_adj"]) >= THRESHOLD),
            "banc_path_support": bool(path_sup),
            "banc_supported_paths_using_edge": int(supported_edge_paths[e]),
            "unsupported_paths_using_edge": int(unsupported_edge_paths[e]),
            "banc_path_edge_support": bool(path_edge_sup),
            "banc_paths_using_edge": int(pe["n"]) if pe else 0,
            "banc_path_weight": (pe["w"] / pe["n"] if pe and pe["n"] else None),
            "banc_path_adj": (pe["adj"] / pe["n"] if pe and pe["n"] else None),
        })
        if direct and direct_rec:
            rows[-1]["banc_direct_rule"] = (
                "visual-source label" if a in VISUAL_LABELS
                else "canonical type edge")
        else:
            rows[-1]["banc_direct_rule"] = (
                "visual first layer" if is_visual_first
                else "no BANC >=3-synapse type edge")
    return pd.DataFrame(rows), supported_paths


# --------------------------------------------------------------------------- #
# Tables, nodes, summary
# --------------------------------------------------------------------------- #
def node_table(edges):
    colors = m86.clock_color_map()
    nodes = sorted(set(edges.source) | set(edges.target),
                   key=lambda x: (0 if x in PHOTO_SOURCES else
                                  1 if x in CLOCK else 2, x))
    rows = []
    for n in nodes:
        role = ("source" if n in PHOTO_SOURCES else
                "target" if n in CLOCK else "relay")
        color = (m89.SOURCE_COLOR if role == "source" else
                 colors[n] if role == "target" else m86.RELAY_COLOR)
        mask = (edges.source == n) | (edges.target == n)
        row = {"node": n, "role": role, "color": color, "figure": True,
               "n_edges": int(mask.sum()),
               "in_degree": int((edges.target == n).sum()),
               "out_degree": int((edges.source == n).sum())}
        for key, flag, _ in MODES:
            sup = mask & edges[flag]
            row[f"supported_edges_{key}"] = int(sup.sum())
            row[f"absent_edges_{key}"] = int((mask & ~edges[flag]).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def coverage(edges, supported_paths, shared_paths, nodes):
    rows = []
    for key, flag, label in MODES:
        sup = int(edges[flag].sum())
        rows.append({
            "view": key, "definition": label, "edges": len(edges),
            "supported_edges": sup, "absent_edges": len(edges) - sup,
            "supported_edge_share": (sup / len(edges) if len(edges) else 0.0),
            "shared_paths": len(shared_paths),
            "supported_shared_paths": (len(supported_paths)
                                       if key == "path" else None),
            "nodes": len(nodes),
            "clock_types": len(set(edges.target) & CLOCK),
            "visual_first_edges": int(edges.is_visual_first.sum()),
            "supported_visual_first_edges": int(
                (edges.is_visual_first & edges[flag]).sum()),
        })
    return pd.DataFrame(rows)


def page_note(key, edges, supported_paths, supported_nodes):
    sup = int(edges[flag_of(key)].sum())
    n = len(edges)
    if key == "direct_edge":
        rule = ("Solid = BANC-supported (DROCAT direct connection fetch at >=3 "
                "synapses, the FindDirectConnections query); dashed = shared "
                "without BANC support. Hue is NT; alpha is the adjusted-ratio "
                "strength band.")
    elif key == "path":
        rule = ("Solid = BANC path-supported (the edge lies on a shared path "
                "whose complete mapped path is in BANC's accepted 2 % paths); "
                "dashed = shared without BANC path support. R1-6/HBeyelet use "
                "the downstream suffix; the borrowed first edge is never "
                "support. Hue is NT; alpha is the strength band.")
    else:
        rule = ("Solid = BANC path-edge-supported (the edge appears in the "
                "union of BANC's accepted 2 % path edges); dashed = shared "
                "without that support. Visual source->first-BANC-layer edges "
                "are excluded. Hue is NT; alpha is the strength band.")
    return (f"{rule} {sup:,}/{n:,} edges supported "
            f"({sup / n:.1%})" if n else rule) + (
        f"; {len(supported_paths):,} of the shared paths are complete in BANC."
        if key == "path" else ".")


def flag_of(key):
    return dict((k, f) for k, f, _ in MODES)[key]


def render(edges, nodes, supported_paths, shared_paths):
    labels = {}
    for r in edges.itertuples():
        labels[(r.source, r.target)] = {
            "BANC direct edge": ("yes" if r.banc_direct_support else "no"),
            "BANC path support": ("yes" if r.banc_path_support else "no"),
            "BANC path-edge support": ("yes" if r.banc_path_edge_support
                                       else "no"),
            "BANC direct wt": (f"{r.banc_direct_weight:g}"
                               if pd.notna(r.banc_direct_weight) else "-"),
            **( {"BANC direct adj": f"{r.banc_direct_adj:.3%}",
                 "BANC direct adj >=2%": ("yes" if r.banc_direct_adj_support
                                          else "no")}
                if pd.notna(r.banc_direct_adj) else {} ),
            "BANC paths using edge": int(r.banc_paths_using_edge),
            "Shared paths using edge": int(r.n_shared_paths),
            "BANC-supported shared paths": int(
                r.banc_supported_paths_using_edge),
        }
    pages = {}
    for key, flag, _ in MODES:
        view = edges.copy()
        view["class"] = ["supported" if x else "absent" for x in view[flag]]
        view["edge_group"] = ["BANC supported" if x else "BANC absent"
                              for x in view[flag]]
        view["line_style"] = ["solid" if x else "dashed" for x in view[flag]]
        view = m86.add_adj_alpha(view)
        out = FIGS / f"photo_to_clock_2pct_shared_banc_{key}_support_network.html"
        m86.render_network(
            view, nodes, labels,
            {"all3": set(),
             "shared_fig": {"FAFB+MCNS": set(shared_paths)},
             "shared_all": {"FAFB+MCNS": set(shared_paths)},
             "selected_all": set(shared_paths),
             "selected_fig": set(shared_paths)},
            out, "support",
            base_filename=f"photo_to_clock_2pct_shared_banc_{key}_support",
            note_override=page_note(key, view, supported_paths, nodes),
            metric_label="Synapses (FAFB+MCNS mean)",
            unknown_nt_label="No NT consensus",
            network_layout="cose-bilkent", layout_randomize=True,
            group_colors={"BANC supported": "#6B7280",
                          "BANC absent": "#6B7280"},
            out_dir=FIGS)
        pages[key] = str(out.relative_to(be.PROJECT))
    return pages


def main():
    ap = argparse.ArgumentParser(description="113 three BANC support networks")
    ap.add_argument("--reuse-direct", action="store_true",
                    help="reuse the direct BANC table if it exists")
    ap.add_argument("--direct-finding", action="store_true", default=True,
                    help="build BANC support with DROCAT FindDirectConnections "
                         "(default; the unified contract)")
    ap.add_argument("--cache-probe", action="store_true",
                    help="use the legacy cache aggregation (prototype only)")
    args = ap.parse_args()
    m86.apply_nt_palette()
    log(f"[113] three BANC support networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    frames, snap = load_frames()
    raw = raw_path_counts()
    path_sets = {lab: set(frames[lab].path) for lab in LABELS}
    shared = sorted(path_sets["FAFB"] & path_sets["MCNS"])
    if not shared:
        cs.fail("FAFB and MCNS share no mapped path at 2 %")
    if (frames["FAFB"].min_ratio_adj <= THRESHOLD).any() or \
       (frames["MCNS"].min_ratio_adj <= THRESHOLD).any() or \
       (frames["BANC"].min_ratio_adj <= THRESHOLD).any():
        cs.fail("a mapped path fails the 2 % gate")
    for lab in LABELS:
        src = {p.split("->")[0] for p in path_sets[lab]}
        allowed_src = set(PHOTO_SOURCES) | (VISUAL_LABELS if lab == "BANC"
                                            else set())
        if src - allowed_src:
            cs.fail(f"{lab}: unknown source {sorted(src - allowed_src)}")
        tgt = {p.split("->")[-1] for p in path_sets[lab]}
        if tgt - CLOCK:
            cs.fail(f"{lab}: non-clock target {sorted(tgt - CLOCK)}")

    by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
               for lab in LABELS}
    edge_nodes = {t for p in shared for t in p.split("->")}
    direct_cache = TABLES / "113_banc_direct_shared_edges.csv"
    base_edges = pd.DataFrame(
        [(a, b) for p in shared for a, b in zip(p.split("->"), p.split("->")[1:])],
        columns=["source", "target"]).drop_duplicates()
    bodies = _banc_body_types()
    banc_nodes = set(bodies.canon.dropna()) | set(bodies.vis.dropna())
    if args.reuse_direct and direct_cache.is_file():
        dd = pd.read_csv(direct_cache)
        direct = tuple(
            {(r.source, r.target): {
                k: getattr(r, k) for k in (
                    "banc_direct_weight", "banc_direct_n_edges",
                    "banc_direct_weight_max", "banc_direct_nt",
                    "banc_direct_adj", "banc_direct_denom")}
             for r in dd[dd.table == name].itertuples(index=False)}
            for name in ("canonical", "visual"))
        log(f"[113] reused direct BANC table: {direct_cache}")
    elif args.direct_finding and not args.cache_probe:
        log("[113] BANC support via DROCAT direct connection fetch >=3")
        direct = banc_direct_edges_finddirect(
            list(zip(base_edges.source, base_edges.target)), edge_nodes,
            bodies=bodies)
        rows = []
        for name, table in zip(("canonical", "visual"), direct):
            for (a, b), r in table.items():
                rows.append({"table": name, "source": a, "target": b,
                             **{k: r.get(k) for k in (
                                 "banc_direct_weight", "banc_direct_n_edges",
                                 "banc_direct_weight_max", "banc_direct_nt",
                                 "banc_direct_adj", "banc_direct_denom")}})
        pd.DataFrame(rows).to_csv(direct_cache, index=False)
        log(f"[113] direct-finding BANC edges: {len(direct[0])} canonical / "
            f"{len(direct[1])} visual-source pairs")
    else:
        log("[113] querying BANC's canonical >=3-synapse connectivity cache")
        direct = banc_direct_edges(
            list(zip(base_edges.source, base_edges.target)), edge_nodes,
            bodies=bodies)
        rows = []
        for name, table in zip(("canonical", "visual"), direct):
            for (a, b), r in table.items():
                rows.append({"table": name, "source": a, "target": b,
                             **{k: r[k] for k in (
                                 "banc_direct_weight", "banc_direct_n_edges",
                                 "banc_direct_weight_max", "banc_direct_nt",
                                 "banc_direct_adj", "banc_direct_denom")}})
        pd.DataFrame(rows).to_csv(direct_cache, index=False)
        log(f"[113] direct BANC edges: "
            f"{len(direct[0])} canonical / "
            f"{len(direct[1])} visual-source pairs")

    edges, supported_paths = edge_rows(
        shared, frames, by_path, path_sets["BANC"], direct)
    edges["banc_representable"] = (edges.source.isin(banc_nodes)
                                   & edges.target.isin(banc_nodes))
    edges.loc[~edges.banc_representable & ~edges.banc_direct_support,
              "banc_direct_rule"] = "endpoint not representable in BANC mapper"
    if edges.duplicated(["source", "target"]).any():
        cs.fail("duplicate shared edge rows")
    if (edges.is_visual_first & edges.banc_direct_support).any():
        cs.fail("a visual first-layer edge received direct BANC support")
    if (edges.banc_direct_adj_support & ~edges.banc_direct_support).any():
        cs.fail("an adj-2 % edge lacks direct >=3 support")
    if (edges.is_visual_first & edges.banc_direct_adj_support).any():
        cs.fail("a visual first-layer edge received direct adj-2 % support")
    if (edges.is_visual_first & edges.banc_path_support).any():
        cs.fail("a visual first-layer edge received BANC path support")
    if (edges.is_visual_first & edges.banc_path_edge_support).any():
        cs.fail("a visual first-layer edge received BANC path-edge support")

    nodes = node_table(edges)
    if not set(edges.source) | set(edges.target) == set(nodes.node):
        cs.fail("node table does not cover every edge endpoint")
    for lab in LABELS:
        if not path_sets[lab]:
            cs.fail(f"{lab}: no mapped paths")
    edges.to_csv(TABLES / "113_shared_edges.csv", index=False)
    nodes.to_csv(TABLES / "113_shared_nodes.csv", index=False)

    supported_edges = {(r.source, r.target)
                       for r in edges[edges.banc_path_edge_support]
                       .itertuples(index=False)}
    path_rows = []
    for p in shared:
        f, m = _row(by_path, "FAFB", p), _row(by_path, "MCNS", p)
        holders = ["FAFB", "MCNS"]
        ratios = [float(f.min_ratio_adj), float(m.min_ratio_adj)]
        weights = [float(f.min_weight), float(m.min_weight)]
        b = _row(by_path, "BANC", p) if p in path_sets["BANC"] else None
        if b is not None:
            holders.append("BANC")
            ratios.append(float(b.min_ratio_adj))
            weights.append(float(b.min_weight))
        toks = p.split("->")
        path_rows.append({
            "path": p, "source": toks[0], "target": toks[-1],
            "support_volumes": "+".join(holders),
            "conserved": len(holders) == 3,
            "n_hops": len(toks) - 1,
            "FAFB_min_ratio_adj": float(f.min_ratio_adj),
            "MCNS_min_ratio_adj": float(m.min_ratio_adj),
            "BANC_min_ratio_adj": (float(b.min_ratio_adj) if b is not None
                                   else None),
            "FAFB_min_weight": float(f.min_weight),
            "MCNS_min_weight": float(m.min_weight),
            "BANC_min_weight": (float(b.min_weight) if b is not None else None),
            "mean_min_ratio_adj": sum(ratios) / len(ratios),
            "min_ratio_adj": min(ratios),
            "shared_min_ratio_adj": min(ratios[0], ratios[1]),
            "conserved_min_ratio_adj": (min(ratios) if len(ratios) == 3
                                        else None),
            "mean_min_weight": sum(weights) / len(weights),
            "banc_complete_path": bool(p in path_sets["BANC"]),
            "banc_support_rule": ("complete path" if toks[0] in ("R7", "R8")
                                  else "downstream suffix"),
            "banc_path_edge_support_all": bool(
                all(e in supported_edges for e in zip(toks, toks[1:])
                    if not (e[0] in VISUAL_SOURCES
                            and e == (toks[0], toks[1])))),
        })
    paths_df = pd.DataFrame(path_rows)
    paths_df = paths_df.sort_values(
        ["source", "target", "mean_min_ratio_adj", "mean_min_weight", "path"],
        ascending=[True, True, False, False, True])
    paths_df["pair_rank"] = paths_df.groupby(["source", "target"]).cumcount() + 1
    paths_df["pair_accepted"] = paths_df.groupby(
        ["source", "target"])["path"].transform("size")
    paths_df = paths_df.sort_values(
        ["banc_complete_path", "path"], ascending=[False, True])
    paths_df.to_csv(TABLES / "113_shared_paths.csv", index=False)

    budget = pair_budget()
    budget.to_csv(TABLES / "113_pair_budget.csv", index=False)
    capped = budget[budget.applied_adj_threshold.notna()]
    blocked = budget[budget.budget_blocked]
    log(f"[113] pair budget: {len(budget)} rows; "
        f"{len(capped)} capped (applied cutoff), "
        f"{len(blocked)} budget-blocked")

    cov = coverage(edges, supported_paths, shared, nodes)
    has_adj = edges.banc_direct_adj.notna().any()
    adj_sup = int(edges.banc_direct_adj_support.sum()) if has_adj else None
    if has_adj:
        cov = pd.concat([cov, pd.DataFrame([{
            "view": "direct_edge_adj2pct",
            "definition": "direct edge (BANC >=3-synapse type edge with "
                           "adjusted ratio >= 2 %)",
            "edges": len(edges), "supported_edges": adj_sup,
            "absent_edges": len(edges) - adj_sup,
            "supported_edge_share": (adj_sup / len(edges) if len(edges) else 0.0),
            "shared_paths": len(shared), "supported_shared_paths": None,
            "nodes": len(nodes),
            "clock_types": len(set(edges.target) & CLOCK),
            "visual_first_edges": int(edges.is_visual_first.sum()),
            "supported_visual_first_edges": int(
                (edges.is_visual_first & edges.banc_direct_adj_support).sum()),
        }])], ignore_index=True)
    cov.to_csv(TABLES / "113_support_by_view.csv", index=False)

    drops = pd.DataFrame([
        {"dataset": lab, "raw_paths": raw[lab],
         "mapped_paths": len(frames[lab]),
         "dropped_or_collapsed": raw[lab] - len(frames[lab]),
         "note": "source revisit after mapping / equal mapped path collapse"}
        for lab in LABELS])
    drops.to_csv(TABLES / "113_mapping_drops.csv", index=False)

    pages = render(edges, nodes, supported_paths, shared)
    summary = pd.DataFrame([
        ("threshold", "2 % type-level adjusted ratio (exact > 0.02)"),
        ("min_synapse", cs.MIN_SYNAPSE),
        ("top_k_per_pair", 1000),
        ("DROCAT HEAD", be.provenance()["drocat_sha"]),
        ("drocat_dirty", be.provenance()["drocat_dirty"]),
        ("FAFB_raw_paths", raw["FAFB"]),
        ("MCNS_raw_paths", raw["MCNS"]),
        ("BANC_raw_paths", raw["BANC"]),
        ("FAFB_mapped_paths", len(frames["FAFB"])),
        ("MCNS_mapped_paths", len(frames["MCNS"])),
        ("BANC_mapped_paths", len(frames["BANC"])),
        ("shared_FAFB_MCNS_paths", len(shared)),
        ("shared_edges", len(edges)),
        ("shared_nodes", len(nodes)),
        ("pair_budget_rows", len(budget)),
        ("pairs_with_applied_cutoff", len(capped)),
        ("budget_blocked_pairs", len(blocked)),
        ("clock_types_reached", len(set(edges.target) & CLOCK)),
        ("BANC_complete_shared_paths", len(supported_paths)),
        ("BANC_direct_supported_edges", int(edges.banc_direct_support.sum())),
        *( [("BANC_direct_adj2pct_edges", adj_sup),
            ("BANC_direct_adj2pct_share",
             (adj_sup / len(edges) if len(edges) else 0.0))]
           if has_adj else [] ),
        ("BANC_path_supported_edges", int(edges.banc_path_support.sum())),
        ("BANC_path_edge_supported_edges",
         int(edges.banc_path_edge_support.sum())),
        ("visual_first_edges", int(edges.is_visual_first.sum())),
        ("BANC_representable_shared_nodes",
         int(nodes.node.isin(banc_nodes).sum())),
        ("BANC_unrepresentable_shared_nodes",
         int((~nodes.node.isin(banc_nodes)).sum())),
        ("BANC_representable_shared_edges",
         int(edges.banc_representable.sum())),
        ("BANC_unrepresentable_shared_edges",
         int((~edges.banc_representable).sum())),
        ("BANC_representable_edges_direct_supported",
         int((edges.banc_representable
              & edges.banc_direct_support).sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "113_summary.csv", index=False)
    log("[113]\n" + summary.to_string(index=False))
    log("[113] pages:\n" + json.dumps(pages, indent=2))
    log("[113] DONE")


if __name__ == "__main__":
    main()
