#!/usr/bin/env python
"""183 — the 2-hop upstream population of the 32 clock types at >1 % adj ratio.

Question
    For every one of the 32 clock labels, which types feed it directly
    (layer 1) and which types feed those types (layer 2), in each volume,
    at DROCAT's adjusted connection-ratio >1 % gate? What is the
    transmitter composition of the upstream neurons, and how does it
    compare with the same volume's global NT annotation distribution?

Inputs
    DROCAT neuron indexes: flywire_FAFB_v783, male-cns_v1.0, banc_v888.
    DROCAT connection caches: cache/<safe>/connections.parquet.
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json
    data/clock_validated_32types/combined_32types_per-dataset.csv
    the published 01/20 32-type tables (validation only).

Outputs
    data/clock-upstream-2hop/README.md
    data/clock-upstream-2hop/manifest.json
    data/clock-upstream-2hop/tables/01_layer1_by_clock_type_<ds>.csv
    data/clock-upstream-2hop/tables/02_layer2_by_clock_type_<ds>.csv
    data/clock-upstream-2hop/tables/03_summary_by_clock_type_<ds>.csv
    data/clock-upstream-2hop/tables/04_nt_distribution_<ds>.csv
    data/clock-upstream-2hop/tables/05_nt_comparison_<ds>.csv
    data/clock-upstream-2hop/tables/06_nt_tests_<ds>.csv
    data/clock-upstream-2hop/tables/07_nt_by_clock_type_<ds>.csv
    data/clock-upstream-2hop/tables/08_nt_metadata_<ds>.csv
    data/clock-upstream-2hop/tables/09_fmshared_layer1.csv
    data/clock-upstream-2hop/tables/10_fmshared_layer2.csv
    data/clock-upstream-2hop/tables/11_fmshared_summary.csv
    data/clock-upstream-2hop/tables/12_banc_verified_sensitivity.csv
    data/clock-upstream-2hop/figures/*.png and *.svg
    records/<date>_type_mapper-clock-upstream-2hop/

Rule
    Cache scan, not pathfinding. BodyId pairs are collapsed across ROI
    slices; edges are the pairs at >=3 synapses with bodyId autapses
    removed (the 108/140 convention), while autapses stay in the adjusted
    denominator exactly as DROCAT defines it. Every clock bodyId keeps its
    32-type label; every non-clock body takes its native type through
    DROCAT's AUTO mapper into the male-CNS v1.0 namespace, and a native
    type that maps to a clock label is dataset-scoped so it cannot become
    a clock. `connection_ratio_adj` = the type edge's >=3 mass / the post
    type's full >=3 incoming mass from all presynaptic bodyIds (untyped
    included). The gate is strict `> 0.01`.

    Layer 1 = (upstream type, clock type) passing the gate.
    Layer 2 = (upstream type, layer-1 type) passing the gate, attributed
    to each clock type through the layer-1 type; a layer-2 row is a type
    route, and its neuron count is the number of upstream bodyIds that
    actually reach a layer-1 body of that clock type.

    Why not a Complete Paths run: the backend's `all_neurons` token forces
    `max_interlayer=0` (direct connections only), so a two-hop
    upstream-by-type scan cannot be expressed as one such run. The direct
    cache aggregation below reproduces the published 01 and 20 tables
    cell for cell (gated in the run), so it is the same >=3 and F9 basis.

Datasets
    flywire_FAFB_v783 (FAFB 242 clock neurons), male-cns:v1.0 (MCNS 245),
    banc_v888 (BANC 197; CB3767 excluded in the 32-type map). The
    32-type label map is canonical and is never rewritten here.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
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

import _clock_network_32types_support as cs  # noqa: E402
from comparison.type_resolver import canonical_merge_key, get_mapper_snapshot  # noqa: E402
from utils.label_utils import canonical_neurotransmitter  # noqa: E402

OUT = be.PROJECT / "data" / "clock-upstream-2hop"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
GATE = 0.01
FLOOR = 3
TYPE32 = list(cs.CLOCK_TYPES)
CLOCK = frozenset(TYPE32)

#: One NT column per volume: the broadest per-neuron annotation each
#: release carries. `consensusNt` is male-CNS's own consensus; the other
#: two release their predicted NT in `nt_type`. Confidence columns are
#: read only for the metadata audit, never to filter a call.
DATASETS = {
    "FAFB": dict(safe="flywire_FAFB_v783", dsid="flywire_FAFB_v783",
                 nt_col="nt_type", nt_desc="FlyWire predicted nt_type",
                 conf_col="nt_type_score", verified_col=None),
    "MCNS": dict(safe="male-cns_v1_0", dsid="male-cns:v1.0",
                 nt_col="consensusNt", nt_desc="male-CNS consensusNt",
                 conf_col="predictedNtConfidence", verified_col=None),
    "BANC": dict(safe="banc_v888", dsid="banc_v888",
                 nt_col="nt_type", nt_desc="BANC predicted nt_type",
                 conf_col="Predicted NT confidence",
                 verified_col="Verified NT type"),
}
ORDER = ["FAFB", "MCNS", "BANC"]

NT_ORDER = ["acetylcholine", "glutamate", "gaba", "histamine", "dopamine",
            "serotonin", "octopamine", "tyramine"]
NT_LABEL = {
    "acetylcholine": "ACh", "glutamate": "Glut", "gaba": "GABA",
    "histamine": "Hist", "dopamine": "DA", "serotonin": "Ser",
    "octopamine": "Oct", "tyramine": "Tyr", "unknown": "unknown",
    "mixed": "mixed", "unclear": "unclear",
}
NT_COLOR = {
    "acetylcholine": "#FFA500", "glutamate": "#008000", "gaba": "#0000FF",
    "histamine": "#00FFFF", "dopamine": "#B41E1E", "serotonin": "#B414B4",
    "octopamine": "#800080", "tyramine": "#7F7F7F",
}
UNKNOWN_NT = {"", "unknown", "unclear", "mixed", "nan", "none", "<na>"}


def log(*a):
    print(*a, flush=True)


def _nt_value(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "unknown"
    text = str(value).strip()
    if not text:
        return "unknown"
    out = canonical_neurotransmitter(text)
    return out if out not in ("", "nan", "none", "<na>") else "unknown"


def _canon_maker(lab: str, dsid: str, snap):
    cache: dict = {}

    def canon(native: str) -> str:
        text = str(native).strip()
        if not text or text.lower() in ("nan", "none", "unknown", "unclear"):
            return ""
        key = (native,)
        if key in cache:
            return cache[key]
        mk = canonical_merge_key(snap.mapper, text, dsid, "male-cns:v1.0",
                                 snapshot=snap, cache={})
        out = str(mk.key)
        if out in CLOCK:
            out = f"{lab}:{out}"
        cache[key] = out
        return out

    return canon


def _display(key: str, natives: set[str]) -> str:
    core = key.split(":", 1)[1] if ":" in key else key
    names = sorted(n for n in natives if n)
    if not names or (len(names) == 1 and names[0] == core):
        return core
    if core in names:
        return core
    return f"{core}({'/'.join(names)})"


def _nt_stats(bodies, nt_of: dict) -> dict:
    counts = Counter()
    for b in bodies:
        value = nt_of.get(b, "unknown")
        if value in UNKNOWN_NT:
            continue
        counts[value] += 1
    known = sum(counts.values())
    if not counts:
        return dict(nt_majority="unknown", nt_n=0, nt_agreement=0.0,
                    nt_votes="{}")
    ranked = counts.most_common()
    majority = ("mixed" if len(ranked) > 1 and ranked[0][1] == ranked[1][1]
                else ranked[0][0])
    return dict(
        nt_majority=majority, nt_n=known,
        nt_agreement=round(float(ranked[0][1]) / known, 4),
        nt_votes=json.dumps(dict(sorted(counts.items())), ensure_ascii=False))


def _dist(bodies, nt_of: dict) -> dict:
    """Known-NT counts for one population."""
    counts = Counter()
    for b in bodies:
        value = nt_of.get(b, "unknown")
        if value not in UNKNOWN_NT:
            counts[value] += 1
    return counts


def _chi_square(up: Counter, global_counts: Counter) -> dict:
    from scipy.stats import chi2_contingency

    nts = sorted(n for n in set(global_counts) | set(up)
                 if global_counts.get(n, 0) > 0)
    row_up = [int(up.get(n, 0)) for n in nts]
    row_rest = [int(global_counts.get(n, 0) - up.get(n, 0)) for n in nts]
    n_up, n_rest = sum(row_up), sum(row_rest)
    if not nts or n_up == 0 or n_rest == 0:
        return dict(chi2=np.nan, dof=np.nan, p=np.nan, cramers_v=np.nan,
                    n_up=n_up, n_rest=n_rest)
    chi2, p, dof, _ = chi2_contingency([row_up, row_rest], correction=False)
    cramers = math.sqrt(chi2 / ((n_up + n_rest) * (len(nts) - 1)))
    p_out = float(f"{p:.6g}")
    return dict(chi2=round(float(chi2), 4), dof=int(dof),
                p=(p_out if p_out > 0 else "<1e-300"),
                cramers_v=round(float(cramers), 4),
                n_up=n_up, n_rest=n_rest)


def _first_verified(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "unknown"
    text = str(value).strip()
    if not text:
        return "unknown"
    return _nt_value(text.split(",")[0])


def _native_index(lab: str) -> dict:
    meta = DATASETS[lab]
    cols = ["bodyId", "type", meta["nt_col"]]
    for extra in (meta["conf_col"], meta["verified_col"]):
        if extra and extra not in cols:
            cols.append(extra)
    idx = pd.read_parquet(be.NEURON_INDEXES / meta["safe"] / "neuron_index.parquet",
                          columns=cols)
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    idx["nt_canon"] = [_nt_value(v) for v in idx[meta["nt_col"]]]
    if meta["verified_col"]:
        idx["verified_nt"] = [_first_verified(v) for v in idx[meta["verified_col"]]]
    return idx


def _load_cache(lab: str) -> pd.DataFrame:
    meta = DATASETS[lab]
    d = pd.read_parquet(be.CACHE / meta["safe"] / "connections.parquet",
                        columns=["bodyId_pre", "bodyId_post", "weight"])
    d["bodyId_pre"] = d.bodyId_pre.astype(str)
    d["bodyId_post"] = d.bodyId_post.astype(str)
    d = d.groupby(["bodyId_pre", "bodyId_post"], as_index=False).weight.sum()
    return d[d.weight >= FLOOR].copy()


def _validate(lab: str, agg: pd.DataFrame):
    """The cache aggregation must reproduce the published 01/20 tables."""
    safe = DATASETS[lab]["safe"]
    ref = pd.read_csv(cs.TABLES / f"01_baseline_network_{safe}_type_edges.csv",
                      dtype={"type_pre": str, "type_post": str})
    ours = {(r.pre_l, r.post_l): (float(r.weight), float(r.ratio_adj))
            for r in agg.itertuples()
            if r.pre_l in CLOCK and r.post_l in CLOCK}
    theirs = {(r.type_pre, r.type_post):
              (float(r.weight), float(r.connection_ratio_adj))
              for r in ref.itertuples()}
    if set(ours) != set(theirs):
        cs.fail(f"{lab}: intra-clock key set differs from 01 "
                f"({len(ours)} vs {len(theirs)})")
    n_intra = len(ours)
    for key in ours:
        if abs(ours[key][0] - theirs[key][0]) > 1e-9:
            cs.fail(f"{lab}: intra-clock weight drift at {key}")
        if abs(ours[key][1] - theirs[key][1]) > 1e-9:
            cs.fail(f"{lab}: intra-clock ratio_adj drift at {key}")

    ext_ref = pd.read_csv(cs.TABLES / f"20_direct_io_edges_{safe}.csv",
                          dtype={"partner": str, "clock_type": str})
    ext_in = ext_ref[ext_ref.direction == "input"]
    ours = {(r.pre_l, r.post_l): (float(r.weight), float(r.ratio_adj))
            for r in agg.itertuples()
            if r.pre_l not in CLOCK and r.post_l in CLOCK}
    theirs = {(r.partner, r.clock_type): (float(r.weight), float(r.ratio_adj))
              for r in ext_in.itertuples()}
    if set(ours) != set(theirs):
        cs.fail(f"{lab}: external input key set differs from 20 "
                f"({len(ours)} vs {len(theirs)})")
    n_external = len(ours)
    for key in ours:
        if abs(ours[key][0] - theirs[key][0]) > 1e-9:
            cs.fail(f"{lab}: external input weight drift at {key}")
        if abs(ours[key][1] - theirs[key][1]) > 1e-9:
            cs.fail(f"{lab}: external input ratio_adj drift at {key}")
    log(f"[183] {lab}: cache aggregation reproduces 01 ({n_intra} intra) "
        f"and 20 ({n_external} external) exactly")


def build_volume(lab: str, snap) -> dict:
    meta = DATASETS[lab]
    idx = _native_index(lab)
    native = dict(zip(idx.bodyId, idx.type))
    nt_of = dict(zip(idx.bodyId, idx.nt_canon))
    verified_of = (dict(zip(idx.bodyId, idx.verified_nt))
                   if "verified_nt" in idx.columns else {})

    lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
    clock_of = {str(b): str(t) for t, ids in
                zip(lm["custom_label"], lm[meta["dsid"]]) for b in ids}
    if len(clock_of) != cs.EXPECTED_NEURONS[meta["dsid"]]:
        cs.fail(f"{lab}: clock roster {len(clock_of)} != "
                f"{cs.EXPECTED_NEURONS[meta['dsid']]}")

    canon = _canon_maker(lab, meta["dsid"], snap)
    keys = {n: canon(n) for n in sorted(set(native.values()))}
    lab_of = {b: (clock_of.get(b) or keys.get(native.get(b, ""), ""))
              for b in native}
    native_by_key = defaultdict(set)
    for n, k in keys.items():
        if k:
            native_by_key[k].add(n)

    cache = _load_cache(lab)
    cache["pre_l"] = cache.bodyId_pre.map(lab_of).fillna("")
    cache["post_l"] = cache.bodyId_post.map(lab_of).fillna("")
    all_pairs = cache
    pairs = cache[cache.bodyId_pre != cache.bodyId_post].copy()
    typed = pairs[(pairs.pre_l != "") & (pairs.post_l != "")]
    den = (all_pairs[all_pairs.post_l != ""]
           .groupby("post_l", as_index=False).weight.sum()
           .rename(columns={"weight": "post_in"}))
    agg = (typed.groupby(["pre_l", "post_l"], as_index=False)
           .agg(weight=("weight", "sum"), n_bodyid_pairs=("weight", "size")))
    agg = agg.merge(den, on="post_l", how="left")
    agg["ratio_adj"] = agg.weight / agg.post_in
    agg["passes"] = agg.ratio_adj > GATE
    if agg[["ratio_adj", "post_in"]].isna().any().any():
        cs.fail(f"{lab}: a type edge has no denominator")
    _validate(lab, agg)

    #: layer 1 -------------------------------------------------------------- #
    l1 = agg[agg.post_l.isin(CLOCK) & agg.passes].copy()
    l1["is_clock"] = l1.pre_l.isin(CLOCK)
    l1_keys = set(zip(l1.pre_l, l1.post_l))
    l1_pairs = pairs[pairs.post_l.isin(CLOCK)].copy()
    l1_pairs["_k"] = list(zip(l1_pairs.pre_l, l1_pairs.post_l))
    l1_pairs = l1_pairs[l1_pairs["_k"].isin(l1_keys)].drop(columns="_k")
    l1_stats = (l1_pairs.groupby(["post_l", "pre_l"], as_index=False)
                .agg(n_neurons=("bodyId_pre", "nunique"),
                     n_clock_targets=("bodyId_post", "nunique"),
                     n_path_pairs=("weight", "size"),
                     path_weight=("weight", "sum")))
    l1 = l1.merge(l1_stats, on=["post_l", "pre_l"], how="left")
    if not (l1.n_path_pairs == l1.n_bodyid_pairs).all():
        cs.fail(f"{lab}: layer-1 pair count differs from the type edge")
    if (abs(l1.path_weight - l1.weight) > 1e-6).any():
        cs.fail(f"{lab}: layer-1 path weight differs from the type edge")
    l1["layer"] = 1
    l1["via"] = ""
    l1["is_via_type"] = False
    l1["also_layer1"] = True
    l1["is_target_clock"] = l1.pre_l == l1.post_l
    l1["bodyid_path"] = True
    l1["upstream_display"] = [
        _display(k, native_by_key.get(k, set())) for k in l1.pre_l]
    l1["upstream_native_names"] = [
        ";".join(sorted(native_by_key.get(k, set()))) for k in l1.pre_l]
    l1 = l1.rename(columns={"post_l": "clock_type", "pre_l": "upstream_key"})
    l1["rank_in_clock_layer"] = (l1.sort_values(
        ["clock_type", "ratio_adj", "weight"], ascending=[True, False, False])
        .groupby("clock_type").cumcount() + 1)
    nt_rows = []
    for r in l1.itertuples():
        bodies = set(l1_pairs.loc[
            (l1_pairs.post_l == r.clock_type)
            & (l1_pairs.pre_l == r.upstream_key), "bodyId_pre"])
        nt_rows.append(_nt_stats(bodies, nt_of))
    l1 = pd.concat([l1.reset_index(drop=True),
                    pd.DataFrame(nt_rows)], axis=1)

    #: layer 2 -------------------------------------------------------------- #
    l1_types = set(l1.upstream_key)
    l2 = agg[agg.post_l.isin(l1_types) & agg.passes].copy()
    l2["is_clock"] = l2.pre_l.isin(CLOCK)
    l2["is_clock_via"] = l2.post_l.isin(CLOCK)
    l2_keys = set(zip(l2.pre_l, l2.post_l))
    l1_body_set = set(l1_pairs.bodyId_pre)
    l1_body_map = (l1_pairs[["bodyId_pre", "post_l", "pre_l"]]
                   .rename(columns={"bodyId_pre": "bodyId_post",
                                    "post_l": "clock_type", "pre_l": "via"})
                   .drop_duplicates())
    l2_pairs = pairs[pairs.bodyId_post.isin(l1_body_set)].copy()
    l2_pairs["_k"] = list(zip(l2_pairs.pre_l, l2_pairs.post_l))
    l2_pairs = l2_pairs[l2_pairs["_k"].isin(l2_keys)].drop(columns="_k")
    l2_attr = l2_pairs.merge(l1_body_map, on="bodyId_post", how="inner")
    if not (l2_attr.post_l == l2_attr.via).all():
        cs.fail(f"{lab}: layer-2 via label disagrees with its post type")
    l2_stats = (l2_attr.groupby(["clock_type", "via", "pre_l"], as_index=False)
                .agg(n_neurons=("bodyId_pre", "nunique"),
                     n_l1_bodies=("bodyId_post", "nunique"),
                     n_path_pairs=("weight", "size"),
                     path_weight=("weight", "sum")))
    via_clock = (l1[["clock_type", "upstream_key"]]
                 .rename(columns={"upstream_key": "via"}).drop_duplicates())
    l2_by_clock = via_clock.merge(
        l2.rename(columns={"post_l": "via", "pre_l": "upstream_key"}),
        on="via", how="inner")
    l2_by_clock = l2_by_clock.merge(
        l2_stats.rename(columns={"pre_l": "upstream_key"}),
        on=["clock_type", "via", "upstream_key"], how="left")
    l2_by_clock["n_neurons"] = l2_by_clock.n_neurons.fillna(0).astype(int)
    l2_by_clock["n_l1_bodies"] = l2_by_clock.n_l1_bodies.fillna(0).astype(int)
    l2_by_clock["n_path_pairs"] = l2_by_clock.n_path_pairs.fillna(0).astype(int)
    l2_by_clock["path_weight"] = l2_by_clock.path_weight.fillna(0.0)
    l2_by_clock["layer"] = 2
    l2_by_clock["is_via_type"] = l2_by_clock.upstream_key == l2_by_clock.via
    l2_by_clock["is_target_clock"] = (l2_by_clock.upstream_key
                                      == l2_by_clock.clock_type)
    l2_by_clock["bodyid_path"] = l2_by_clock.n_neurons > 0
    l1_type_sets = l1.groupby("clock_type").upstream_key.apply(set).to_dict()
    l2_by_clock["also_layer1"] = [
        k in l1_type_sets.get(t, set()) for t, k in
        zip(l2_by_clock.clock_type, l2_by_clock.upstream_key)]
    l2_by_clock["upstream_display"] = [
        _display(k, native_by_key.get(k, set()))
        for k in l2_by_clock.upstream_key]
    l2_by_clock["via_display"] = [
        _display(k, native_by_key.get(k, set())) for k in l2_by_clock.via]
    l2_by_clock["upstream_native_names"] = [
        ";".join(sorted(native_by_key.get(k, set())))
        for k in l2_by_clock.upstream_key]
    l2_by_clock = l2_by_clock.rename(
        columns={"post_in": "post_in"})
    l2_by_clock["rank_in_clock_layer"] = (l2_by_clock.sort_values(
        ["clock_type", "ratio_adj", "weight"], ascending=[True, False, False])
        .groupby("clock_type").cumcount() + 1)
    nt_rows = []
    for r in l2_by_clock.itertuples():
        bodies = set(l2_attr.loc[
            (l2_attr.clock_type == r.clock_type)
            & (l2_attr.via == r.via)
            & (l2_attr.pre_l == r.upstream_key), "bodyId_pre"])
        nt_rows.append(_nt_stats(bodies, nt_of))
    l2_by_clock = pd.concat([l2_by_clock.reset_index(drop=True),
                             pd.DataFrame(nt_rows)], axis=1)

    #: populations ---------------------------------------------------------- #
    l1_all = set(l1_pairs.bodyId_pre)
    l1_ext = set(l1_pairs.loc[~l1_pairs.pre_l.isin(CLOCK), "bodyId_pre"])
    l1_clock = set(l1_pairs.loc[l1_pairs.pre_l.isin(CLOCK), "bodyId_pre"])
    l2_all = set(l2_attr.bodyId_pre)
    l2_ext = set(l2_attr.loc[(~l2_attr.pre_l.isin(CLOCK))
                             & (~l2_attr.via.isin(CLOCK)), "bodyId_pre"])
    l2_clock = set(l2_attr.loc[l2_attr.pre_l.isin(CLOCK), "bodyId_pre"])
    union_all = l1_all | l2_all
    union_ext = l1_ext | l2_ext

    type2bodies = defaultdict(set)
    for b, key in lab_of.items():
        if key:
            type2bodies[key].add(b)
    l1_roster = set().union(*[type2bodies.get(t, set())
                              for t in l1_types]) if l1_types else set()
    l2_types = set(l2_by_clock.upstream_key)
    l2_roster = set().union(*[type2bodies.get(t, set())
                              for t in l2_types]) if l2_types else set()

    cache_bodies = set(all_pairs.bodyId_pre) | set(all_pairs.bodyId_post)
    global_all = set(idx.bodyId)
    global_connectome = global_all & cache_bodies
    global_nonclock = global_all - set(clock_of)

    pops = {
        "l1_participating_all": l1_all,
        "l1_participating_external": l1_ext,
        "l1_participating_clock": l1_clock,
        "l2_participating_all": l2_all,
        "l2_participating_external": l2_ext,
        "l2_participating_clock": l2_clock,
        "union_participating_all": union_all,
        "union_participating_external": union_ext,
        "l1_roster": l1_roster,
        "l2_roster": l2_roster,
        "global_all": global_all,
        "global_nonclock": global_nonclock,
        "global_connectome": global_connectome,
    }
    return dict(
        lab=lab, idx=idx, clock_of=clock_of, lab_of=lab_of, nt_of=nt_of,
        verified_of=verified_of, native_by_key=native_by_key,
        l1=l1, l2=l2_by_clock, l1_pairs=l1_pairs, l2_attr=l2_attr,
        pairs=pairs, agg=agg, pops=pops, l1_types=l1_types, l2_types=l2_types,
    )


def _summary(vol: dict) -> pd.DataFrame:
    lab = vol["lab"]
    l1, l2 = vol["l1"], vol["l2"]
    l1_pairs, l2_attr = vol["l1_pairs"], vol["l2_attr"]
    nt_of, clock_of = vol["nt_of"], vol["clock_of"]
    rows = []
    for typ in TYPE32:
        a = l1[l1.clock_type == typ]
        b = l2[l2.clock_type == typ]
        a_pairs = l1_pairs[l1_pairs.post_l == typ]
        b_attr = l2_attr[l2_attr.clock_type == typ]
        l1_bodies = set(a_pairs.bodyId_pre)
        l2_bodies = set(b_attr.bodyId_pre)
        l1_ext = set(a_pairs.loc[~a_pairs.pre_l.isin(CLOCK), "bodyId_pre"])
        l1_clk = set(a_pairs.loc[a_pairs.pre_l.isin(CLOCK), "bodyId_pre"])
        l2_ext = set(b_attr.loc[(~b_attr.pre_l.isin(CLOCK))
                                & (~b_attr.via.isin(CLOCK)), "bodyId_pre"])
        l2_clk = set(b_attr.loc[b_attr.pre_l.isin(CLOCK), "bodyId_pre"])
        any_l1 = vol["agg"][(vol["agg"].post_l == typ)
                            & (vol["agg"].weight >= FLOOR)]
        any_l2 = vol["agg"][(vol["agg"].post_l.isin(set(a.upstream_key)))
                            & (vol["agg"].weight >= FLOOR)]
        top_l1 = a.sort_values(["ratio_adj", "weight"], ascending=False).head(5)
        top_l2 = b[b.bodyid_path].sort_values(
            ["ratio_adj", "weight"], ascending=False).head(5)
        l1_nt = _nt_stats(l1_bodies, nt_of)
        l2_nt = _nt_stats(l2_bodies, nt_of)
        rows.append({
            "dataset": lab, "clock_type": typ,
            "n_l1_types_any_edge": int(any_l1.pre_l.nunique()),
            "n_l1_types_gt1pct": int(a.upstream_key.nunique()),
            "n_l1_types_external": int(a.loc[~a.is_clock, "upstream_key"].nunique()),
            "n_l1_types_clock": int(a.loc[a.is_clock, "upstream_key"].nunique()),
            "n_l1_neurons": len(l1_bodies),
            "n_l1_neurons_external": len(l1_ext),
            "n_l1_neurons_clock": len(l1_clk),
            "n_l1_bodyid_pairs": int(len(a_pairs)),
            "l1_weight": float(a.weight.sum()),
            "l1_top_types": "; ".join(
                f"{r.upstream_display} ({100*r.ratio_adj:.2f}%)"
                for r in top_l1.itertuples()),
            "l1_top_nt": l1_nt["nt_majority"],
            "l1_top_nt_agreement": l1_nt["nt_agreement"],
            "l1_nt_known": l1_nt["nt_n"],
            "l1_nt_coverage": round(len(l1_bodies) and
                                    l1_nt["nt_n"] / len(l1_bodies), 4),
            "n_l2_type_edges": int(len(b)),
            "n_l2_types_gt1pct": int(b.upstream_key.nunique()),
            "n_l2_types_external": int(b.loc[~b.is_clock, "upstream_key"].nunique()),
            "n_l2_types_clock": int(b.loc[b.is_clock, "upstream_key"].nunique()),
            "n_l2_types_bodyid_path": int(b.loc[b.bodyid_path, "upstream_key"].nunique()),
            "n_l2_neurons": len(l2_bodies),
            "n_l2_neurons_external": len(l2_ext),
            "n_l2_neurons_clock": len(l2_clk),
            "n_l2_bodyid_pairs_path": int(len(b_attr)),
            "l2_path_weight": float(b.path_weight.sum()),
            "l2_top_types": "; ".join(
                f"{r.upstream_display} via {r.via_display} "
                f"({100*r.ratio_adj:.2f}%)"
                for r in top_l2.itertuples()),
            "l2_top_nt": l2_nt["nt_majority"],
            "l2_top_nt_agreement": l2_nt["nt_agreement"],
            "l2_nt_known": l2_nt["nt_n"],
            "l2_nt_coverage": round(len(l2_bodies) and
                                    l2_nt["nt_n"] / len(l2_bodies), 4),
            "n_unique_upstream_neurons": len(l1_bodies | l2_bodies),
            "n_l2_via_types": int(b.via.nunique()),
            "n_l2_via_external": int(b.loc[~b.is_clock_via, "via"].nunique()),
            "n_l2_via_clock": int(b.loc[b.is_clock_via, "via"].nunique()),
            "n_l2_types_any_edge": int(any_l2.pre_l.nunique()),
        })
    return pd.DataFrame(rows)


def _nt_distribution(vol: dict) -> pd.DataFrame:
    lab = vol["lab"]
    nt_of = vol["nt_of"]
    global_counts = _dist(vol["pops"]["global_all"], nt_of)
    rows = []
    for name, bodies in vol["pops"].items():
        counts = _dist(bodies, nt_of)
        known = sum(counts.values())
        for nt in NT_ORDER + ["unknown", "mixed", "unclear"]:
            n = int(counts.get(nt, 0))
            if nt in ("unknown", "mixed", "unclear"):
                continue
            rows.append({
                "dataset": lab, "population": name, "nt": nt,
                "n_neurons": len(bodies), "n_known": known,
                "coverage": round(known / len(bodies), 4) if bodies else 0.0,
                "n": n,
                "fraction": round(n / known, 6) if known else 0.0,
                "global_fraction": round(global_counts.get(nt, 0)
                                         / sum(global_counts.values()), 6)
                if global_counts else 0.0,
            })
    return pd.DataFrame(rows)


def _nt_comparison(vol: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    lab = vol["lab"]
    nt_of = vol["nt_of"]
    global_counts = _dist(vol["pops"]["global_all"], nt_of)
    nonclock_counts = _dist(vol["pops"]["global_nonclock"], nt_of)
    populations = [p for p in vol["pops"] if not p.startswith("global_")]
    rows, tests = [], []
    for name in populations:
        up = _dist(vol["pops"][name], nt_of)
        test = _chi_square(up, global_counts)
        tests.append({
            "dataset": lab, "population": name,
            **test,
            "test": "upstream vs the rest of the volume (disjoint, known NT)",
        })
        for nt in sorted(set(global_counts) | set(up), key=lambda n: (
                NT_ORDER.index(n) if n in NT_ORDER else 99, n)):
            up_n = int(up.get(nt, 0))
            g_n = int(global_counts.get(nt, 0))
            up_frac = up_n / sum(up.values()) if sum(up.values()) else 0.0
            g_frac = g_n / sum(global_counts.values()) if global_counts else 0.0
            nc_n = int(nonclock_counts.get(nt, 0))
            nc_frac = nc_n / sum(nonclock_counts.values()) if nonclock_counts else 0.0
            rows.append({
                "dataset": lab, "population": name, "nt": nt,
                "upstream_n": up_n,
                "upstream_fraction": round(up_frac, 6),
                "global_n": g_n,
                "global_fraction": round(g_frac, 6),
                "fold_vs_global": round(up_frac / g_frac, 4) if g_frac else np.nan,
                "log2_fold_vs_global": round(math.log2(up_frac / g_frac), 4)
                if g_frac and up_frac else np.nan,
                "nonclock_n": nc_n,
                "nonclock_fraction": round(nc_frac, 6),
                "fold_vs_nonclock": round(up_frac / nc_frac, 4) if nc_frac else np.nan,
            })
    return pd.DataFrame(rows), pd.DataFrame(tests)


def _nt_by_clock(vol: dict) -> pd.DataFrame:
    lab = vol["lab"]
    l1, l2 = vol["l1"], vol["l2"]
    l1_pairs, l2_attr = vol["l1_pairs"], vol["l2_attr"]
    nt_of = vol["nt_of"]
    rows = []
    for typ in TYPE32:
        a = l1_pairs[l1_pairs.post_l == typ]
        b = l2_attr[l2_attr.clock_type == typ]
        scopes = {
            "l1_all": set(a.bodyId_pre),
            "l1_external": set(a.loc[~a.pre_l.isin(CLOCK), "bodyId_pre"]),
            "l2_all": set(b.bodyId_pre),
            "l2_external": set(b.loc[(~b.pre_l.isin(CLOCK))
                                     & (~b.via.isin(CLOCK)), "bodyId_pre"]),
        }
        for scope, bodies in scopes.items():
            counts = _dist(bodies, nt_of)
            known = sum(counts.values())
            for nt in sorted(counts, key=lambda n: (
                    NT_ORDER.index(n) if n in NT_ORDER else 99, n)):
                rows.append({
                    "dataset": lab, "clock_type": typ, "scope": scope,
                    "nt": nt, "n": int(counts[nt]), "n_known": known,
                    "n_neurons": len(bodies),
                    "fraction": round(counts[nt] / known, 6) if known else 0.0,
                })
    return pd.DataFrame(rows)


def _nt_metadata(vol: dict) -> pd.DataFrame:
    lab = vol["lab"]
    meta = DATASETS[lab]
    idx = vol["idx"]
    nt_of = vol["nt_of"]
    known = sum(1 for v in nt_of.values() if v not in UNKNOWN_NT)
    unknown = sum(1 for v in nt_of.values() if v == "unknown")
    unclear = sum(1 for v in nt_of.values() if v in ("unclear", "mixed"))
    conf = pd.to_numeric(idx[meta["conf_col"]], errors="coerce")
    rows = [{
        "dataset": lab, "nt_column": meta["nt_col"],
        "nt_description": meta["nt_desc"],
        "confidence_column": meta["conf_col"],
        "n_neurons": len(idx), "n_known": known,
        "n_unknown": unknown, "n_unclear_or_mixed": unclear,
        "coverage": round(known / len(idx), 4) if len(idx) else 0.0,
        "confidence_mean_all": round(float(conf.mean()), 4) if conf.notna().any() else np.nan,
        "confidence_median_all": round(float(conf.median()), 4) if conf.notna().any() else np.nan,
        "verified_column": meta["verified_col"] or "",
    }]
    for name in ("l1_participating_external", "l2_participating_external"):
        bodies = vol["pops"][name]
        sub = idx[idx.bodyId.isin(bodies)]
        sconf = pd.to_numeric(sub[meta["conf_col"]], errors="coerce")
        rows[-1][f"{name}_n"] = len(bodies)
        rows[-1][f"{name}_confidence_mean"] = (
            round(float(sconf.mean()), 4) if sconf.notna().any() else np.nan)
        if meta["verified_col"]:
            v = sub["verified_nt"]
            vk = v[~v.isin(UNKNOWN_NT)]
            rows[-1][f"{name}_verified_n"] = int(len(vk))
            rows[-1][f"{name}_verified_top"] = (
                vk.value_counts().head(1).index[0] if len(vk) else "")
    return pd.DataFrame(rows)


def _banc_verified(vols: dict) -> pd.DataFrame:
    if "BANC" not in vols:
        return pd.DataFrame()
    vol = vols["BANC"]
    rows = []
    for name in ("l1_participating_external", "l2_participating_external"):
        bodies = vol["pops"][name]
        pred = _dist(bodies, vol["nt_of"])
        ver = _dist(bodies, vol["verified_of"])
        for nt in sorted(set(pred) | set(ver), key=lambda n: (
                NT_ORDER.index(n) if n in NT_ORDER else 99, n)):
            rows.append({
                "dataset": "BANC", "population": name, "nt": nt,
                "predicted_n": int(pred.get(nt, 0)),
                "predicted_fraction": round(pred.get(nt, 0)
                                            / sum(pred.values()), 6)
                if sum(pred.values()) else 0.0,
                "verified_n": int(ver.get(nt, 0)),
                "verified_fraction": round(ver.get(nt, 0)
                                           / sum(ver.values()), 6)
                if sum(ver.values()) else 0.0,
                "n_neurons": len(bodies),
                "n_verified": int(sum(ver.values())),
            })
    return pd.DataFrame(rows)


def _fmshared(vols: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not {"FAFB", "MCNS", "BANC"} <= set(vols):
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    f, m, b = vols["FAFB"], vols["MCNS"], vols["BANC"]
    b_agg = {(r.pre_l, r.post_l): float(r.weight)
             for r in b["agg"].itertuples()}

    def one(layer: str) -> pd.DataFrame:
        if layer == "l1":
            key = ["clock_type", "upstream_key"]
            cols = key + ["upstream_display", "upstream_native_names",
                          "is_clock", "weight", "post_in", "ratio_adj",
                          "n_bodyid_pairs", "n_neurons", "nt_majority",
                          "nt_n", "nt_agreement"]
            f1 = f["l1"][cols].rename(columns={c: f"{c}_FAFB" for c in cols
                                               if c not in key})
            m1 = m["l1"][cols].rename(columns={c: f"{c}_MCNS" for c in cols
                                               if c not in key})
            out = f1.merge(m1, on=key, how="inner")
            out["banc_edge_weight"] = [
                b_agg.get((r.upstream_key, r.clock_type), np.nan)
                for r in out.itertuples()]
            out["banc_supported"] = out.banc_edge_weight.notna()
        else:
            key = ["clock_type", "via", "upstream_key"]
            cols = key + ["via_display", "upstream_display",
                          "upstream_native_names", "is_clock", "is_clock_via",
                          "weight", "post_in", "ratio_adj", "n_bodyid_pairs",
                          "n_neurons", "nt_majority", "nt_n", "nt_agreement",
                          "bodyid_path"]
            f1 = f["l2"][cols].rename(columns={c: f"{c}_FAFB" for c in cols
                                               if c not in key})
            m1 = m["l2"][cols].rename(columns={c: f"{c}_MCNS" for c in cols
                                               if c not in key})
            out = f1.merge(m1, on=key, how="inner")
            out["banc_edge_weight"] = [
                b_agg.get((r.upstream_key, r.via), np.nan)
                for r in out.itertuples()]
            out["banc_supported"] = out.banc_edge_weight.notna()
        out["dataset"] = "FAFB+MCNS"
        out["layer"] = 1 if layer == "l1" else 2
        out["nt_consensus"] = [
            a if a == c and a not in ("unknown", "mixed", "unclear")
            else "unknown" for a, c in zip(out.nt_majority_FAFB,
                                           out.nt_majority_MCNS)]
        #: a shared layer-2 type route exists only when both volumes
        #: actually carry a layer-1 body on it.
        if layer == "l2":
            out = out[(out.bodyid_path_FAFB) | (out.bodyid_path_MCNS)]
        return out.reset_index(drop=True)

    l1 = one("l1")
    l2 = one("l2")
    for df in (l1, l2):
        if "is_clock" not in df.columns and "is_clock_FAFB" in df.columns:
            df["is_clock"] = df["is_clock_FAFB"]
        if "is_clock_via" not in df.columns and "is_clock_via_FAFB" in df.columns:
            df["is_clock_via"] = df["is_clock_via_FAFB"]
    rows = []
    for layer, df in (("layer1", l1), ("layer2", l2)):
        rows.append({
            "layer": layer,
            "shared_keys": len(df),
            "external_keys": int((~df.is_clock).sum()) if "is_clock" in df else np.nan,
            "clock_keys": int(df.is_clock.sum()) if "is_clock" in df else np.nan,
            "banc_supported": int(df.banc_supported.sum()),
            "banc_absent": int((~df.banc_supported).sum()),
            "nt_consensus": json.dumps(
                dict(Counter(df.nt_consensus)), ensure_ascii=False),
        })
    summary = pd.DataFrame(rows)
    return l1, l2, summary


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib as mpl
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    return mpl


def _save(fig, name: str, mpl):
    import matplotlib.pyplot as plt
    FIGURES.mkdir(parents=True, exist_ok=True)
    png, svg = FIGURES / f"{name}.png", FIGURES / f"{name}.svg"
    fig.savefig(png, format="png", dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(svg, format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[183]   {png.name} / {svg.name}")


def _fig_nt_composition(named: dict, mpl):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    pops = [("l1_participating_all", "L1 all"),
            ("l1_participating_external", "L1 external"),
            ("l2_participating_all", "L2 all"),
            ("l2_participating_external", "L2 external"),
            ("union_participating_all", "Union all"),
            ("global_all", "All neurons")]
    nts = [n for n in NT_ORDER]
    present = set()
    for lab in ORDER:
        present |= set(named[lab]["nt_dist"].loc[
            named[lab]["nt_dist"].n > 0, "nt"])
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 5.6), sharey=True)
    for ax, lab in zip(axes, ORDER):
        d = named[lab]
        base = d["nt_dist"]
        x = np.arange(len(pops))
        bottom = np.zeros(len(pops))
        for nt in nts:
            vals = []
            for name, _label in pops:
                row = base[(base.population == name) & (base.nt == nt)]
                vals.append(float(row.fraction.iloc[0]) if len(row) else 0.0)
            vals = np.array(vals)
            if not vals.any():
                continue
            ax.bar(x, vals, bottom=bottom, width=0.72,
                   color=NT_COLOR.get(nt, "#7F7F7F"),
                   edgecolor="white", linewidth=0.4)
            bottom += vals
        ns = []
        for name, _label in pops:
            row = base[base.population == name]
            ns.append(int(row.n_neurons.iloc[0]) if len(row) else 0)
        for xi, n in zip(x, ns):
            ax.text(xi, 1.01, f"n={n:,}", ha="center", va="bottom",
                    fontsize=6.5, rotation=0, color="#333333")
        ax.set_xticks(x)
        ax.set_xticklabels([label for _name, label in pops], rotation=28,
                           ha="right", fontsize=7.5)
        ax.set_ylim(0, 1.10)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_yticklabels(["0", "25", "50", "75", "100 %"])
        ax.set_title(f"{lab} ({len(d['pops']['global_all']):,} neurons)")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[0].set_ylabel("share of neurons with a known NT call")
    handles = [Patch(facecolor=NT_COLOR.get(nt, "#7F7F7F"),
                     label=NT_LABEL.get(nt, nt))
               for nt in nts if nt in present]
    fig.legend(handles=handles, loc="lower center", ncol=8, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Transmitter composition of the 2-hop clock upstream "
                 "population vs the whole volume\n"
                 "(known NT calls only; L1 = direct, L2 = upstream of L1)",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _save(fig, "nt_composition_by_dataset", mpl)


def _fig_enrichment(named: dict, mpl):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.8), sharey=True)
    for ax, lab in zip(axes, ORDER):
        d = named[lab]["nt_comp"]
        pops = [("l1_participating_external", "#333333", "L1 external"),
                ("l2_participating_external", "#9CA3AF", "L2 external")]
        nts = [n for n in NT_ORDER
               if d[(d.population.isin([p[0] for p in pops]))
                    & (d.nt == n) & (d.upstream_n >= 10)].shape[0]]
        x = np.arange(len(nts))
        width = 0.38
        for i, (pop, color, label) in enumerate(pops):
            vals, counts = [], []
            for nt in nts:
                row = d[(d.population == pop) & (d.nt == nt)]
                if len(row):
                    vals.append(100.0 * (float(row.upstream_fraction.iloc[0])
                                         - float(row.global_fraction.iloc[0])))
                    counts.append(int(row.upstream_n.iloc[0]))
                else:
                    vals.append(0.0)
                    counts.append(0)
            ax.bar(x + (i - 0.5) * width, vals, width=width, color=color,
                   label=label)
            for xi, v, n in zip(x, vals, counts):
                if n == 0 or abs(v) < 2.0 or n < 50:
                    continue
                ax.text(xi + (i - 0.5) * width,
                        v + (0.6 if v >= 0 else -0.6), f"n={n:,}",
                        ha="center", va="bottom" if v >= 0 else "top",
                        fontsize=6, color="#333333")
        ax.axhline(0, color="#222222", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels([NT_LABEL.get(n, n) for n in nts], rotation=45,
                           ha="right", fontsize=8)
        ax.set_title(lab)
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[0].set_ylabel("percentage-point difference vs all annotated neurons")
    axes[0].legend(frameon=False, fontsize=8, loc="best")
    fig.suptitle("Transmitter over/under-representation in the external "
                 "2-hop upstream population\n"
                 "(percentage points vs the whole volume; n printed where "
                 "|change| >= 2 pp and n >= 50)",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    _save(fig, "nt_enrichment_upstream", mpl)


def _fig_structure(named: dict, mpl):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(16.8, 8.4), sharex=True)
    x = np.arange(len(TYPE32))
    for col, lab in enumerate(ORDER):
        s = named[lab]["summary"].set_index("clock_type").loc[TYPE32]
        ax = axes[0, col]
        ax.bar(x, s.n_l1_types_external, color="#7C8FA6",
               label="external", width=0.8)
        ax.bar(x, s.n_l1_types_clock, bottom=s.n_l1_types_external,
               color="#D95F02", label="clock", width=0.8)
        ax.set_title(f"{lab}: layer-1 upstream types per clock type")
        ax.set_ylabel("types")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax = axes[1, col]
        ax.bar(x, s.n_l1_neurons_external, color="#7C8FA6", width=0.8)
        ax.bar(x, s.n_l1_neurons_clock, bottom=s.n_l1_neurons_external,
               color="#D95F02", width=0.8)
        ax.set_title(f"{lab}: layer-1 upstream neurons per clock type")
        ax.set_ylabel("neurons")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[1, 0].set_xticks(x)
    axes[1, 0].set_xticklabels(TYPE32, rotation=90, fontsize=6)
    for ax in axes[1, 1:]:
        ax.set_xticks(x)
        ax.set_xticklabels(TYPE32, rotation=90, fontsize=6)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Layer-1 upstream structure of the 32 clock types at >1 % "
                 "adjusted ratio", fontsize=12)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    _save(fig, "upstream_structure_by_clock_type", mpl)


# --------------------------------------------------------------------------- #
# Writers
# --------------------------------------------------------------------------- #
def _write_frame(name: str, frame: pd.DataFrame) -> Path:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / name
    frame.to_csv(path, index=False)
    log(f"[183]   {path.name} ({len(frame):,} rows)")
    return path


def _manifest(vols: dict, files: list, counts: dict, stamp: str = "v1") -> dict:
    return {
        "script": "analysis/183_clock_upstream_2hop.py",
        "operation": "183 — 2-hop upstream types of the 32 clock types at "
                     "adjusted ratio >1 %",
        "stamp": stamp,
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "gate": {"min_synapse_num": FLOOR, "connection_ratio_adj": GATE,
                 "strict": True},
        "basis": "DROCAT connection cache; bodyId autapses removed from "
                 "edges and kept in the adjusted denominator; non-clock "
                 "types through the AUTO mapper into the male-CNS v1.0 "
                 "namespace",
        "nt_columns": {lab: DATASETS[lab]["nt_col"] for lab in ORDER},
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP)},
        "combined": {"path": str(cs.COMBINED.relative_to(be.PROJECT))
                     if hasattr(cs, "COMBINED") else "",
                     "sha256": cs.sha256(cs.COMBINED)
                     if hasattr(cs, "COMBINED") else ""},
        "counts": counts,
        "files": [str(Path(p).relative_to(be.PROJECT)) for p in files],
        "file_digests": [
            {"path": str(Path(p).relative_to(be.PROJECT)),
             "sha256": cs.sha256(Path(p)),
             "bytes": Path(p).stat().st_size} for p in files],
        "classes": {
            "layer1": "type edge U->T with ratio_adj > 0.01; T a 32 clock label",
            "layer2": "type edge W->U with ratio_adj > 0.01 for a layer-1 U of T",
            "participating": "bodyIds with a >=3 edge into the previous layer",
            "roster": "all bodyIds of the qualifying upstream types",
        },
    }


def _readme(vols: dict, files: list, counts: dict) -> str:
    lines = [
        "# `clock-upstream-2hop/` — two-hop upstream population of the 32 clock types",
        "",
        "Every **32-type clock label** (the canonical regrouping: 242 FAFB /",
        "245 male-CNS / 197 BANC) has two upstream layers at DROCAT's",
        "**adjusted connection-ratio >1 %** gate: the types that project to it",
        "(layer 1) and the types that project to those types (layer 2). The",
        "transmitter composition of the upstream neurons is compared with each",
        "volume's global NT annotation distribution.",
        "",
        "## Method",
        "",
        "- **Basis.** Direct bodyId edges from DROCAT's connection cache,",
        "  collapsed across ROI slices and kept at **>=3 synapses**; bodyId",
        "  autapses are removed from the edges and stay in the adjusted",
        "  denominator, the same convention as `108`/`140`. The run reproduces",
        "  `01_baseline_network_<ds>_type_edges.csv` and the input half of",
        "  `20_direct_io_edges_<ds>.csv` cell for cell.",
        "- **Types.** Clock bodyIds keep their canonical 32-type label. Every",
        "  non-clock body takes its native `type` through DROCAT's AUTO mapper",
        "  into the male-CNS v1.0 namespace; a native type that maps onto a",
        "  clock label is dataset-scoped (`FAFB:<label>`), so a non-roster body",
        "  cannot become a clock type. The display column carries the volume's",
        "  native spelling in parentheses when it differs.",
        "- **Adjusted ratio.** `connection_ratio_adj = type edge mass / the post",
        "  type's full >=3 incoming mass from all presynaptic bodyIds` (untyped",
        "  included). The gate is strict `> 0.01`; no edge exactly at 1 % is",
        "  accepted.",
        "- **Layer 1.** A type `U` is upstream of clock type `T` when the",
        "  aggregated `U -> T` edge passes the gate. **Layer 2** expands every",
        "  such `U`: a type `W` is upstream of `U` when `W -> U` passes, and the",
        "  row is attributed to `T` through `U` (`via`). A layer-2 type route",
        "  can have `n_neurons = 0` when no `W` body contacts a layer-1 body of",
        "  that clock type; the bodyId-path flag records the distinction.",
        "- **Neurons vs types.** `n_neurons` counts the bodyIds that actually",
        "  carry a >=3 edge into the previous layer; the `*_roster` populations",
        "  in the NT tables instead count every body of the qualifying types.",
        "  The two are reported separately so a large upstream type cannot",
        "  silently dominate the transmitter comparison.",
        "- **FM-shared.** `09`/`10` keep the exact `(clock type, upstream key)`",
        "  (layer 1) and `(clock type, via, upstream key)` (layer 2) routes",
        "  present at >1 % in **both FAFB and MCNS**; BANC support is the direct",
        "  BANC type edge at >=3, with no BANC ratio gate (the clock-paths",
        "  FM-shared support rule).",
        "",
        "**Why the cache, not a Complete Paths run.** The backend's",
        "`all_neurons` token is direct-only: it forces `max_interlayer=0`, so a",
        "two-hop upstream-by-type scan cannot be one such run. The cache",
        "aggregation is gated against the published direct tables, so it uses",
        "the same floor and the same adjusted-ratio definition.",
        "",
        "## Results (counts)",
        "",
        "| dataset | clock neurons | L1 edges | L1 types (ext/clock) | L2 type routes | L2 types (ext/clock) | L1 neurons (ext/clock) | L2 neurons (ext/clock) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lab in ORDER:
        c = counts[lab]
        lines.append(
            f"| {lab} | {c['clock_neurons']} | {c['l1_edges']:,} | "
            f"{c['l1_types']:,} ({c['l1_external_types']:,}/"
            f"{c['l1_clock_types']}) | "
            f"{c['l2_edges']:,} | {c['l2_types']:,} "
            f"({c['l2_external_types']:,}/{c['l2_clock_types']}) | "
            f"{c['l1_neurons']:,} ({c['l1_external_neurons']:,}/"
            f"{c['l1_clock_neurons']:,}) | "
            f"{c['l2_neurons']:,} ({c['l2_external_neurons']:,}/"
            f"{c['l2_clock_neurons']:,}) |")
    lines += [
        "",
        "The layer-2 route count is larger than the number of distinct",
        "layer-2 types because one `W` can reach a clock type through several",
        "layer-1 `via` types; `03_summary_by_clock_type_<ds>.csv` counts both.",
        "",
        "## Transmitter comparison",
        "",
        "| dataset | population | n | known NT | top NT | ACh | Glut | GABA | DA | Hist |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lab in ORDER:
        d = vols[lab]["nt_dist"]
        for pop in ("l1_participating_external", "l2_participating_external",
                    "union_participating_external", "global_all"):
            sub = d[d.population == pop]
            if sub.empty:
                continue
            n = int(sub.n_neurons.iloc[0])
            known = int(sub.n_known.iloc[0])
            frac = {r.nt: r.fraction for r in sub.itertuples()}
            top = max(frac, key=frac.get) if frac else "unknown"
            lines.append(
                f"| {lab} | {pop} | {n:,} | {known:,} | {NT_LABEL.get(top, top)} | "
                + " | ".join(f"{100*frac.get(nt, 0):.1f}%"
                             for nt in ("acetylcholine", "glutamate", "gaba",
                                        "dopamine", "histamine"))
                + " |")
    lines += [
        "",
        "Full NT counts, fractions, fold enrichment and chi-square tests are in",
        "`04_nt_distribution_<ds>.csv`, `05_nt_comparison_<ds>.csv` and",
        "`06_nt_tests_<ds>.csv`. Known calls exclude `unknown`, `unclear` and",
        "`mixed`; coverage is reported on every row.",
        "",
        "## Figures",
        "",
        "- `figures/nt_composition_by_dataset.{png,svg}` — stacked NT",
        "  composition of L1/L2/union upstream populations vs all annotated",
        "  neurons, one panel per volume.",
        "- `figures/nt_enrichment_upstream.{png,svg}` — percentage-point",
        "  difference of the external L1/L2 populations against the whole",
        "  volume; an NT category needs >= 10 known upstream calls in either",
        "  layer to be drawn, and a bar is labelled with its upstream count",
        "  only where it differs by >= 2 pp and has >= 50 neurons. Full counts",
        "  are in `04`/`05`.",
        "- `figures/upstream_structure_by_clock_type.{png,svg}` — external vs",
        "  clock layer-1 type and neuron counts for all 32 clock types.",
        "All SVG text is real text (`svg.fonttype='none'`); PNG is 300 dpi.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/01_layer1_by_clock_type_<ds>.csv` | one row per (clock type, upstream type): weight, `ratio_adj`, bodyId pairs, participating neurons, NT majority and vote counts |",
        "| `tables/02_layer2_by_clock_type_<ds>.csv` | one row per (clock type, via, upstream type): the type edge, its realized bodyId paths, participating neurons and NT majority |",
        "| `tables/03_summary_by_clock_type_<ds>.csv` | per-clock-type counts (types/neurons, external/clock, L1/L2), top routes and NT coverage |",
        "| `tables/04_nt_distribution_<ds>.csv` | NT counts/fractions for every population (participating, roster, global, non-clock, connectome) |",
        "| `tables/05_nt_comparison_<ds>.csv` | each population vs `global_all` / `global_nonclock`, with fold enrichment |",
        "| `tables/06_nt_tests_<ds>.csv` | chi-square (upstream vs the disjoint rest of the volume), Cramér's V |",
        "| `tables/07_nt_by_clock_type_<ds>.csv` | NT distribution per clock type and layer/scope |",
        "| `tables/08_nt_metadata_<ds>.csv` | NT column used, coverage, confidence summary, verified-NT coverage |",
        "| `tables/09_fmshared_layer1.csv` | FAFB+MCNS shared layer-1 routes with BANC direct-edge support |",
        "| `tables/10_fmshared_layer2.csv` | FAFB+MCNS shared layer-2 routes with BANC direct-edge support |",
        "| `tables/11_fmshared_summary.csv` | FM-shared counts and NT consensus |",
        "| `tables/12_banc_verified_sensitivity.csv` | BANC predicted vs verified NT for the external upstream populations |",
        "| `manifest.json` | parameters, counts, file list, digests |",
        "",
        "## Caveats",
        "",
        "- **NT columns differ by volume.** FAFB uses FlyWire `nt_type`, MCNS",
        "  uses `consensusNt`, BANC uses its predicted `nt_type`. The",
        "  within-volume comparison is valid; the between-volume composition is",
        "  confounded by annotation pipeline, not a like-for-like measurement.",
        "- **BANC's predicted `nt_type` is not reliable for this population.**",
        "  The external L1 set is 36.3 % dopamine by prediction, but the 86",
        "  bodies that carry a `Verified NT type` are ACh 45 / GABA 16 / Glut 16 /",
        "  Ser 5 / Tyr 4 / **DA 0**. The external L2 set repeats the",
        "  pattern: 26.9 % dopamine by prediction, **0 %** among its 737",
        "  verified bodies (`Verified NT type` is multi-valued; the",
        "  sensitivity uses its first token). The verified subset is small",
        "  and selected, so it cannot replace the predicted call; it does",
        "  show that BANC's dopamine enrichment is an annotation risk, not a",
        "  settled biological result. `12_banc_verified_sensitivity.csv`",
        "  carries both views.",
        "- **The adjusted denominator is whole-volume, not clock-only.** A",
        "  clock type's incoming mass includes untyped presynaptic bodies and",
        "  autapses (the latter are excluded from the edge table), exactly as",
        "  DROCAT defines `connection_ratio_adj`. This is not the share within",
        "  the 32-type induced sub-network.",
        "- **Layer 2 is a type route, not a bodyId path proof.** A `W -> U`",
        "  type edge can pass while only some `W` bodies contact the layer-1",
        "  bodies of a given clock type; `n_neurons` and `bodyid_path` report",
        "  the realized part. The run does not run Complete Paths, so it makes",
        "  no path-existence or path-uniqueness claim.",
        "- **The 32-type map is canonical.** Clock bodyIds are the validated",
        "  roster (242/245/197); non-roster bodies with a clock-like native type",
        "  stay dataset-scoped and are not treated as clock neurons.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/"
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/183_clock_upstream_2hop.py",
        "```",
        "",
        "The run rewrites `tables/` and `figures/` in place; an existing",
        "generation is moved to `archive/<date>_superseded/` first.",
        "",
        "## Follow-up",
        "",
        "[`hypothesis_inhibition_wrap/`](hypothesis_inhibition_wrap/README.md)",
        "tests whether the two layers form an inhibitory shell that stabilizes",
        "the clock (`187`). With ACh as the only excitatory transmitter (Glut",
        "inhibitory), the three inhibitory-involving motifs are the majority of",
        "layer-2 input (64.6/71.7 %; 31/32 clock types), but they gate ~48/52 %",
        "of the ACh layer-1 drive and form a feedforward shell, not a closed",
        "clock→layer-2 circle (~5 % 1 % feedback).",
        "",
        "[`bilateral/`](bilateral/README.md) lists the individual upstream neurons",
        "that synapse onto both left and right clock neurons of the same type",
        "(`193`).",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="183 two-hop clock upstream")
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    for lab in only:
        if lab not in DATASETS:
            cs.fail(f"unknown dataset {lab}")
    log(f"[183] 2-hop clock upstream — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"datasets={only} gate=ratio_adj>{GATE} floor={FLOOR}")
    cs.gate_label_map(log=log)
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")

    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png")) + \
        sorted(FIGURES.glob("*.svg"))
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[183] archived {len(moved)} prior deliverable files to "
            f"{moved[0].parent if moved else ''}")

    vols = {}
    for lab in ORDER:
        if lab not in only:
            continue
        log(f"[183] building {lab}")
        vol = build_volume(lab, snap)
        vol["summary"] = _summary(vol)
        vol["nt_dist"] = _nt_distribution(vol)
        vol["nt_comp"], vol["nt_tests"] = _nt_comparison(vol)
        vol["nt_by_clock"] = _nt_by_clock(vol)
        vol["nt_meta"] = _nt_metadata(vol)
        vols[lab] = vol
        log(f"[183] {lab}: L1 {len(vol['l1'])} edges / "
            f"{vol['l1'].upstream_key.nunique()} types; L2 {len(vol['l2'])} rows / "
            f"{vol['l2'].upstream_key.nunique()} types; "
            f"L1 neurons {len(vol['pops']['l1_participating_all']):,}, "
            f"L2 neurons {len(vol['pops']['l2_participating_all']):,}")

    files = []
    counts = {}
    for lab, vol in vols.items():
        safe = DATASETS[lab]["safe"]
        l1 = vol["l1"].copy()
        l1.insert(0, "dataset", lab)
        l1_cols = ["dataset", "clock_type", "layer", "upstream_key",
                   "upstream_display", "upstream_native_names", "via",
                   "is_clock", "is_target_clock", "is_via_type", "also_layer1",
                   "bodyid_path", "weight", "post_in", "ratio_adj",
                   "n_bodyid_pairs", "n_path_pairs", "path_weight",
                   "n_neurons", "n_clock_targets", "rank_in_clock_layer",
                   "nt_majority", "nt_n", "nt_agreement", "nt_votes"]
        files.append(_write_frame(f"01_layer1_by_clock_type_{safe}.csv",
                                  l1[l1_cols]))
        l2 = vol["l2"].copy()
        l2.insert(0, "dataset", lab)
        l2_cols = ["dataset", "clock_type", "layer", "via", "via_display",
                   "upstream_key", "upstream_display", "upstream_native_names",
                   "is_clock", "is_clock_via", "is_target_clock", "is_via_type",
                   "also_layer1", "bodyid_path", "weight", "post_in",
                   "ratio_adj", "n_bodyid_pairs", "n_path_pairs", "path_weight",
                   "n_neurons", "n_l1_bodies", "rank_in_clock_layer",
                   "nt_majority", "nt_n", "nt_agreement"]
        files.append(_write_frame(f"02_layer2_by_clock_type_{safe}.csv",
                                  l2[l2_cols]))
        files.append(_write_frame(f"03_summary_by_clock_type_{safe}.csv",
                                  vol["summary"]))
        files.append(_write_frame(f"04_nt_distribution_{safe}.csv",
                                  vol["nt_dist"]))
        files.append(_write_frame(f"05_nt_comparison_{safe}.csv",
                                  vol["nt_comp"]))
        files.append(_write_frame(f"06_nt_tests_{safe}.csv", vol["nt_tests"]))
        files.append(_write_frame(f"07_nt_by_clock_type_{safe}.csv",
                                  vol["nt_by_clock"]))
        files.append(_write_frame(f"08_nt_metadata_{safe}.csv",
                                  vol["nt_meta"]))
        s = vol["summary"]
        counts[lab] = {
            "clock_neurons": len(vol["clock_of"]),
            "l1_edges": len(vol["l1"]),
            "l1_types": int(vol["l1"].upstream_key.nunique()),
            "l1_external_types": int(
                vol["l1"].loc[~vol["l1"].is_clock, "upstream_key"].nunique()),
            "l1_clock_types": int(
                vol["l1"].loc[vol["l1"].is_clock, "upstream_key"].nunique()),
            "l2_edges": len(vol["l2"]),
            "l2_types": int(vol["l2"].upstream_key.nunique()),
            "l2_external_types": int(
                vol["l2"].loc[~vol["l2"].is_clock, "upstream_key"].nunique()),
            "l2_clock_types": int(
                vol["l2"].loc[vol["l2"].is_clock, "upstream_key"].nunique()),
            "l1_neurons": len(vol["pops"]["l1_participating_all"]),
            "l1_external_neurons": len(vol["pops"]["l1_participating_external"]),
            "l1_clock_neurons": len(vol["pops"]["l1_participating_clock"]),
            "l2_neurons": len(vol["pops"]["l2_participating_all"]),
            "l2_external_neurons": len(vol["pops"]["l2_participating_external"]),
            "l2_clock_neurons": len(vol["pops"]["l2_participating_clock"]),
            "l1_nt": {k: int(v) for k, v in _dist(
                vol["pops"]["l1_participating_external"], vol["nt_of"]).items()},
            "l2_nt": {k: int(v) for k, v in _dist(
                vol["pops"]["l2_participating_external"], vol["nt_of"]).items()},
        }

    fm_l1, fm_l2, fm_summary = _fmshared(vols)
    if not fm_l1.empty:
        files.append(_write_frame("09_fmshared_layer1.csv", fm_l1))
        files.append(_write_frame("10_fmshared_layer2.csv", fm_l2))
        files.append(_write_frame("11_fmshared_summary.csv", fm_summary))
    if "BANC" in vols:
        banc = _banc_verified(vols)
        if not banc.empty:
            files.append(_write_frame("12_banc_verified_sensitivity.csv", banc))

    if not args.skip_figures:
        named = {lab: dict(pops=vol["pops"], nt_dist=vol["nt_dist"],
                           nt_comp=vol["nt_comp"], summary=vol["summary"])
                 for lab, vol in vols.items()}
        mpl = _mpl()
        _fig_nt_composition(named, mpl)
        _fig_enrichment(named, mpl)
        _fig_structure(named, mpl)
        files += sorted(FIGURES.glob("*.png")) + sorted(FIGURES.glob("*.svg"))

    manifest = _manifest(vols, files, counts, args.stamp)
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (OUT / "README.md").write_text(_readme(vols, files, counts),
                                   encoding="utf-8")

    record = be.new_record("type_mapper-clock-upstream-2hop")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    prov = be.provenance()
    rec = [
        f"# 183 — 2-hop clock upstream at >1 % adjusted ratio  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** For each of the 32 clock types, which types feed it",
        "directly (layer 1) and which feed those types (layer 2), in FAFB,",
        "male-CNS and BANC at `connection_ratio_adj > 1 %`, and how do the",
        "upstream neurons' transmitter proportions compare with each volume's",
        "global NT annotation distribution?",
        "",
        "**Method.** Direct cache scan at >=3 synapses; bodyId autapses removed",
        "from edges and retained in the adjusted denominator; clock bodyIds",
        "through the canonical 32-type map; non-clock types through DROCAT's",
        "AUTO mapper into the male-CNS v1.0 namespace, with clock-like native",
        "types dataset-scoped. The run gates the cache aggregation against",
        "`01_baseline_network_*` (intra-clock) and `20_direct_io_edges_*`",
        "(external input) before writing. Layer 2 is attributed per clock type",
        "through each layer-1 `via` type; `n_neurons` counts realized bodyId",
        "participants, and the roster populations count all members of the",
        "qualifying types.",
        "",
        "**NT metadata.** FAFB `nt_type`, MCNS `consensusNt`, BANC predicted",
        "`nt_type`; confidence columns are audited but never filter a call.",
        "BANC's verified-NT subset is carried as a sensitivity.",
        "",
        "**Counts.**",
        "",
    ]
    for lab in ORDER:
        if lab in counts:
            c = counts[lab]
            rec.append(
                f"- **{lab}**: L1 **{c['l1_edges']}** edges / "
                f"**{c['l1_types']}** types ({c['l1_external_types']} ext / "
                f"{c['l1_clock_types']} clock), **{c['l1_neurons']:,}** neurons; "
                f"L2 **{c['l2_edges']:,}** routes / **{c['l2_types']:,}** types "
                f"({c['l2_external_types']:,} ext / {c['l2_clock_types']} clock), "
                f"**{c['l2_neurons']:,}** neurons.")
    if not fm_l1.empty:
        rec += ["", f"**FM-shared.** layer-1 **{len(fm_l1):,}** routes, "
                f"layer-2 **{len(fm_l2):,}** routes; BANC direct support "
                f"{int(fm_l1.banc_supported.sum()):,} / "
                f"{int(fm_l2.banc_supported.sum()):,}."]
    rec += [
        "",
        "**Caveat that matters.** BANC's predicted NT makes its external L1",
        "population 36.3 % dopamine, but its 86 verified bodies carry **no**",
        "dopamine call (ACh 45 / GABA 16 / Glut 16 / Ser 5 / Tyr 4); the",
        "external L2 set repeats it (26.9 % predicted, **0 %** among 737",
        "verified; `Verified NT type` is multi-valued and the sensitivity",
        "uses its first token). The verified subset is selected and small, so the primary",
        "table keeps the predicted call; `12_banc_verified_sensitivity.csv`",
        "records the contradiction rather than smoothing it. Cross-volume NT",
        "composition is not a like-for-like comparison because the three",
        "releases use different annotation pipelines.",
        "",
        "**Outputs.** `data/clock-upstream-2hop/` (README, manifest, 12 table",
        "families, 3 PNG+SVG figures).",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/183_clock_upstream_2hop.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[183] record: {record}")
    log("[183] DONE")


if __name__ == "__main__":
    main()
