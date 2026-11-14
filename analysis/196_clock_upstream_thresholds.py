#!/usr/bin/env python
"""196 — gate sensitivity of the clock's two-layer upstream distribution.

Question
    `187` reports the layer-1 sign composition and the layer-2 motif
    distribution under one type-edge gate: `connection_ratio_adj > 1 %`
    on top of the >=3-synapse floor. How much do those proportions depend
    on that gate? This script rebuilds the same distribution at three
    gates from the same cache:

        syn3  every >=3-synapse type edge (no adjusted-ratio gate)
        adj1  connection_ratio_adj > 1 %  (the published `187` version)
        adj5  connection_ratio_adj > 5 %

Method
    Same L1/L2 construction as `183`/`187`. A type edge W -> V is an
    upstream type W feeding a downstream type V; its weight is the sum of
    the >=3-synapse bodyId-pair weights. The NT majority of an edge is
    counted over the neurons that actually participate in that edge, as in
    `183`. Layer 1 is W -> clock type T; layer 2 is W -> V where V is an
    L1 type of T. The L2 rows carry the full type-edge weight (all bodyId
    pairs W -> V), repeated for every clock type that shares V, exactly as
    in `187`.

    Every distribution is synapse-weighted and reported on two
    denominators:
        all L2 weight   all six segments (E/I + O + U) sum to 1
        E/I weight      the four E/I segments sum to 1; O/U excluded
    Signs: E = ACh only; I = GABA + glutamate; O = DA/Ser/Oct/Tyr/Hist
    (modulatory/other); U = unknown. Route counts are reported beside the
    weights; they are not the primary denominator.

Validation
    The adj1 rebuild is compared cell for cell with `183`'s published L1
    and L2 tables (keys, weight, neuron count, NT majority, NT votes) and
    with `187`'s motif matrix. Any drift fails the run.

Outputs
    data/clock-upstream-2hop/hypothesis_inhibition_wrap/thresholds/
      README.md, manifest.json
      tables/01_threshold_counts_<ds>.csv
      tables/02_l1_composition_<ds>.csv
      tables/03_motif_matrix_<ds>.csv
      tables/04_distribution_<ds>.csv
      tables/05_distribution_fafb_mcns_mean.csv
      tables/06_per_clock_<ds>.csv
      tables/07_per_clock_fafb_mcns_mean.csv
      tables/08_rank_shift.csv
      tables/09_validation.csv
      figures/motif_distribution_1pct.{png,svg}
      figures/l1_composition_1pct.{png,svg}
      figures/per_clock_composition_1pct.{png,svg}
      figures/per_clock_all3_heatmap_1pct.{png,svg}
      figures/comparison/threshold_motif_distribution.{png,svg}
      figures/comparison/threshold_shell_trend.{png,svg}
      figures/comparison/threshold_per_clock_heatmap.{png,svg}
      figures/comparison/threshold_rank_shift.{png,svg}
    records/<date>_type_mapper-clock-upstream-2hop-thresholds/

Presentation
    The figures show the FAFB+MCNS mean only; per-volume values stay in the
    tables. The main set is at the 1 % gate and the three-gate comparisons
    live under `figures/comparison/`. Rows and ranks are sorted by
    all-three + modulatory (I→E + I→I + E→I + Other = 1 − E→E). Every
    figure is written as PNG and editable SVG on a white background, with
    the top and right spines removed and a thin edge line around every
    stacked row. In `per_clock_composition_1pct` the bars fill the axis (no
    inter-row gap, no top/bottom margin) and each row labels its five
    widest blocks, leaving only the narrowest blank.

Rule
    Anatomy and transmitter identity, not physiology. Weight is synapse
    count, not functional strength. The gate changes which type edges are
    admitted, not the sign of a synapse or the receptor it acts on.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import _clock_network_32types_support as cs  # noqa: E402


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m183 = _load_module("m183", "183_clock_upstream_2hop.py")
m187 = _load_module("m187", "187_clock_upstream_inhibition_wrap.py")

ROOT = be.PROJECT / "data" / "clock-upstream-2hop"
PARENT = ROOT / "hypothesis_inhibition_wrap"
OUT = PARENT / "thresholds"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
COMPARISON = FIGURES / "comparison"
PARENT_TABLES = ROOT / "tables"
AGG_CACHE = be.PROCESSED / "clock_upstream_2hop"

ORDER = ["FAFB", "MCNS", "BANC"]
SAFE = {lab: m183.DATASETS[lab]["safe"] for lab in ORDER}
TYPE32 = list(m183.TYPE32)
CLOCK = frozenset(TYPE32)
SIGNS = list(m187.SIGNS)
EI = list(m187.EI)
THEME = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4", "BANC": "#2CA02C"}

#: label, long definition, adjusted-ratio cutoff (0 = no gate)
GATES = [
    ("syn3", "3 synapses (no ratio gate)", 0.0),
    ("adj1", ">1% adjusted ratio", 0.01),
    ("adj5", ">5% adjusted ratio", 0.05),
]
GATE_LABEL = {k: label for k, label, _ in GATES}
GATE_VALUE = {k: value for k, _, value in GATES}
THR_ORDER = [k for k, _, _ in GATES]
THR_SHORT = {"syn3": "3 syn", "adj1": "1% adj", "adj5": "5% adj"}

#: figure order (same as `187`'s final composition figure)
SEGMENTS = [
    ("L2_ItoE_all", "#1F4E79", "I→E"),
    ("L2_ItoI_all", "#6BAED6", "I→I"),
    ("L2_EtoI_all", "#2CA02C", "E→I"),
    ("L2_other_all", "#7B3294", "Other (modulatory)"),
    ("L2_EtoE_visual_all", "#FDB863", "E→E visual"),
    ("L2_EtoE_other_all", "#D95F02", "E→E other"),
]
PER_CLOCK_COLS = [
    "L1_ACh_share_all", "L1_inhibitory_share_all",
    "L2_ItoE_all", "L2_ItoI_all", "L2_EtoI_all",
    "L2_EtoE_visual_all", "L2_EtoE_other_all", "L2_other_all",
    "L2_direct_all", "L2_all3_all", "L2_all3_other_all",
    "L2_ItoE_EI", "L2_ItoI_EI", "L2_EtoI_EI", "L2_EtoE_EI",
    "L2_direct_EI", "L2_all3_EI",
    "gating_coverage",
]
#: the row-order metric: all three inhibitory motifs plus the modulatory
#: residual (= 1 − E→E), which is what the figures and ranks are sorted by
SORT_COL = "L2_all3_other_all"
SORT_LABEL = "all-three + modulatory"
MEAN_COLS = PER_CLOCK_COLS + ["n_l1_types", "n_l2_routes"]


def log(*a):
    print(*a, flush=True)


def _write(name: str, df: pd.DataFrame) -> Path:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / name
    df.to_csv(path, index=False)
    log(f"[196]   {name} ({len(df):,} rows)")
    return path


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def _pct(value) -> str:
    return "—" if value is None or pd.isna(value) else f"{100*float(value):.1f}%"


def _num(value) -> str:
    return "—" if value is None or pd.isna(value) else f"{float(value):,.0f}"


def _gate_mask(agg: pd.DataFrame, gate: str) -> pd.Series:
    if gate == "syn3":
        return agg.weight >= m183.FLOOR
    return agg.ratio_adj > GATE_VALUE[gate]


# --------------------------------------------------------------------------- #
# Rebuild the L1/L2 tables at one gate
# --------------------------------------------------------------------------- #
def _nt_group_stats(unique_bodies: pd.DataFrame, keys: list[str],
                    nt_of: dict) -> pd.DataFrame:
    """NT majority per edge, counted over the participating neurons.

    Mirrors `183._nt_stats`: unknown values are skipped; a tie for first
    place is `mixed`; agreement is top-vote count / known-neuron count.
    """
    d = unique_bodies.copy()
    d["nt"] = d.bodyId_pre.map(nt_of).fillna("unknown")
    known = d[~d.nt.isin(m183.UNKNOWN_NT)]
    n_all = (d.groupby(keys).bodyId_pre.nunique().rename("n_neurons"))
    if known.empty:
        out = n_all.reset_index()
        out["nt_majority"] = "unknown"
        out["nt_n"] = 0
        out["nt_agreement"] = 0.0
        return out
    cnt = known.groupby(keys + ["nt"]).size().rename("n").reset_index()
    g = cnt.groupby(keys)
    tot = g.n.sum().rename("nt_n")
    mx = g.n.max().rename("nt_max")
    top = cnt[cnt.n.eq(cnt.groupby(keys).n.transform("max"))]
    top_n = top.groupby(keys).size().rename("n_top")
    maj = (top.sort_values(keys + ["nt"]).drop_duplicates(keys)
           [keys + ["nt"]].set_index(keys))
    out = pd.concat([tot, mx, top_n, maj], axis=1).reset_index()
    out["nt_majority"] = out.nt.where(out.n_top == 1, "mixed")
    out["nt_agreement"] = (out.nt_max / out.nt_n).round(4)
    out = (out.drop(columns=["nt", "nt_max", "n_top"])
           .merge(n_all.reset_index(), on=keys, how="outer"))
    out["nt_n"] = out.nt_n.fillna(0).astype(int)
    out["nt_agreement"] = out.nt_agreement.fillna(0.0)
    out["nt_majority"] = out.nt_majority.fillna("unknown")
    return out


def build_context(lab: str, snap) -> dict:
    """Volume-level mappings, bodyId pairs and the full type-edge aggregate."""
    meta = m183.DATASETS[lab]
    idx = m183._native_index(lab)
    native = dict(zip(idx.bodyId, idx.type))
    nt_of = dict(zip(idx.bodyId, idx.nt_canon))

    lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
    clock_of = {str(b): str(t) for t, ids in
                zip(lm["custom_label"], lm[meta["dsid"]]) for b in ids}
    if len(clock_of) != cs.EXPECTED_NEURONS[meta["dsid"]]:
        cs.fail(f"{lab}: clock roster {len(clock_of)} != "
                f"{cs.EXPECTED_NEURONS[meta['dsid']]}")

    canon = m183._canon_maker(lab, meta["dsid"], snap)
    keys = {n: canon(n) for n in sorted(set(native.values()))}
    lab_of = {b: (clock_of.get(b) or keys.get(native.get(b, ""), ""))
              for b in native}
    native_by_key = defaultdict(set)
    for n, k in keys.items():
        if k:
            native_by_key[k].add(n)

    cache = m183._load_cache(lab)
    cache["pre_l"] = cache.bodyId_pre.map(lab_of).fillna("")
    cache["post_l"] = cache.bodyId_post.map(lab_of).fillna("")
    all_pairs = cache
    pairs = cache[cache.bodyId_pre != cache.bodyId_post].copy()

    typed = pairs[(pairs.pre_l != "") & (pairs.post_l != "")]
    den = (all_pairs[all_pairs.post_l != ""]
           .groupby("post_l", as_index=False).weight.sum()
           .rename(columns={"weight": "post_in"}))
    agg = (typed.groupby(["pre_l", "post_l"], as_index=False)
           .agg(weight=("weight", "sum"),
                n_bodyid_pairs=("weight", "size"))
           .merge(den, on="post_l", how="left"))
    agg["ratio_adj"] = agg.weight / agg.post_in
    if agg[["ratio_adj", "post_in"]].isna().any().any():
        cs.fail(f"{lab}: a type edge has no denominator")

    #: the ignored cache is a convenience copy; fail if it has drifted
    cached = AGG_CACHE / f"type_edges_{SAFE[lab]}.parquet"
    if cached.is_file():
        c = pd.read_parquet(cached)
        ours = agg.set_index(["pre_l", "post_l"]).sort_index()
        theirs = c.set_index(["pre_l", "post_l"]).sort_index()
        if not ours.index.equals(theirs.index):
            cs.fail(f"{lab}: cached type-edge keys differ from the rebuild")
        for col in ("weight", "ratio_adj"):
            if (ours[col] - theirs[col]).abs().max() > 1e-9:
                cs.fail(f"{lab}: cached type-edge {col} differs from rebuild")
        log(f"[196] {lab}: {len(agg):,} type edges (cached aggregate "
            f"verified)")
    else:
        log(f"[196] {lab}: {len(agg):,} type edges (rebuilt)")

    return dict(lab=lab, idx=idx, nt_of=nt_of, native_by_key=native_by_key,
                clock_of=clock_of, pairs=pairs, agg=agg)


def build_gate(ctx: dict, gate: str) -> dict:
    """The L1/L2 tables at one gate, with edge-level NT majority."""
    lab = ctx["lab"]
    agg = ctx["agg"]
    pairs = ctx["pairs"]
    nt_of = ctx["nt_of"]
    native_by_key = ctx["native_by_key"]
    mask = _gate_mask(agg, gate)

    #: layer 1 -------------------------------------------------------------- #
    l1_edges = agg[agg.post_l.isin(CLOCK) & mask].copy()
    l1_keys = set(zip(l1_edges.pre_l, l1_edges.post_l))
    l1_pairs = pairs[pairs.post_l.isin(CLOCK)].copy()
    l1_pairs["_k"] = list(zip(l1_pairs.pre_l, l1_pairs.post_l))
    l1_pairs = l1_pairs[l1_pairs._k.isin(l1_keys)].drop(columns="_k")
    stats1 = _nt_group_stats(
        l1_pairs[["post_l", "pre_l", "bodyId_pre"]].drop_duplicates(),
        ["post_l", "pre_l"], nt_of)
    l1 = l1_edges.merge(stats1, on=["post_l", "pre_l"], how="left")
    for col, fill in (("nt_majority", "unknown"), ("nt_n", 0),
                      ("nt_agreement", 0.0), ("n_neurons", 0)):
        l1[col] = l1[col].fillna(fill)
    l1["nt_n"] = l1.nt_n.astype(int)
    l1["n_neurons"] = l1.n_neurons.astype(int)
    l1["sign"] = [m187.sign(v) for v in l1.nt_majority]
    l1["is_clock"] = l1.pre_l.isin(CLOCK)
    l1["upstream_native_names"] = [
        ";".join(sorted(native_by_key.get(k, set()))) for k in l1.pre_l]
    l1["upstream_display"] = [
        m183._display(k, native_by_key.get(k, set())) for k in l1.pre_l]
    l1 = l1.rename(columns={"post_l": "clock_type",
                            "pre_l": "upstream_key"})

    #: layer 2 -------------------------------------------------------------- #
    l1_types = set(l1.upstream_key)
    l2_edges = agg[agg.post_l.isin(l1_types) & mask].copy()
    l2_keys = set(zip(l2_edges.pre_l, l2_edges.post_l))
    l1_body_set = set(l1_pairs.bodyId_pre)
    l1_body_map = (l1_pairs[["bodyId_pre", "post_l", "pre_l"]]
                   .rename(columns={"bodyId_pre": "bodyId_post",
                                    "post_l": "clock_type",
                                    "pre_l": "via"})
                   .drop_duplicates())
    l2_pairs = pairs[pairs.bodyId_post.isin(l1_body_set)].copy()
    l2_pairs["_k"] = list(zip(l2_pairs.pre_l, l2_pairs.post_l))
    l2_pairs = l2_pairs[l2_pairs._k.isin(l2_keys)].drop(columns="_k")
    l2_attr = l2_pairs.merge(l1_body_map, on="bodyId_post", how="inner")
    if not (l2_attr.post_l == l2_attr.via).all():
        cs.fail(f"{lab}: layer-2 via label disagrees with its post type")
    stats2 = _nt_group_stats(
        l2_attr[["clock_type", "via", "pre_l", "bodyId_pre"]]
        .drop_duplicates(), ["clock_type", "via", "pre_l"], nt_of)

    via_clock = (l1[["clock_type", "upstream_key"]]
                 .rename(columns={"upstream_key": "via"}).drop_duplicates())
    l2 = via_clock.merge(
        l2_edges.rename(columns={"post_l": "via",
                                 "pre_l": "upstream_key"}),
        on="via", how="inner")
    l2 = l2.merge(stats2.rename(columns={"pre_l": "upstream_key"}),
                  on=["clock_type", "via", "upstream_key"], how="left")
    for col, fill in (("nt_majority", "unknown"), ("nt_n", 0),
                      ("nt_agreement", 0.0), ("n_neurons", 0)):
        l2[col] = l2[col].fillna(fill)
    l2["nt_n"] = l2.nt_n.astype(int)
    l2["n_neurons"] = l2.n_neurons.astype(int)
    #: `183`'s bodyid_path flag: keep only routes with a realized clock path
    l2 = l2[l2.n_neurons > 0].copy()
    l2["sign"] = [m187.sign(v) for v in l2.nt_majority]

    via_meta = l1[["clock_type", "upstream_key", "sign", "nt_majority",
                   "nt_agreement", "is_clock"]].rename(columns={
                       "upstream_key": "via", "sign": "via_sign",
                       "nt_majority": "via_nt",
                       "nt_agreement": "via_agreement",
                       "is_clock": "via_is_clock"})
    l2 = l2.merge(via_meta, on=["clock_type", "via"], how="left")
    l2["is_clock"] = l2.upstream_key.isin(CLOCK)
    l2["is_clock_via"] = l2.via.isin(CLOCK)
    l2["upstream_native_names"] = [
        ";".join(sorted(native_by_key.get(k, set())))
        for k in l2.upstream_key]
    l2["via_native_names"] = [
        ";".join(sorted(native_by_key.get(k, set()))) for k in l2.via]
    l2["upstream_display"] = [
        m183._display(k, native_by_key.get(k, set()))
        for k in l2.upstream_key]
    l2["bodyid_path"] = True
    l2["path_weight"] = l2.weight
    l2 = m187._attach_category(l2, lab)
    return dict(l1=l1, l2=l2, l1_pairs=l1_pairs, l2_attr=l2_attr,
                l1_edges=l1_edges, l2_edges=l2_edges)


# --------------------------------------------------------------------------- #
# Distributions
# --------------------------------------------------------------------------- #
def overall_dist(l1: pd.DataFrame, l2: pd.DataFrame,
                 dataset: str, threshold: str,
                 n_l1_neurons: int, n_l2_neurons: int) -> dict:
    l1_total = float(l1.weight.sum())
    l1_counts = l1.groupby("sign").weight.sum()
    l2_total = float(l2.weight.sum())
    p = l2.groupby(["via_sign", "sign"]).weight.sum()

    def get(s1, s2):
        return float(p.get((s1, s2), 0.0))

    ee, ei = get("E", "E"), get("E", "I")
    ie, ii = get("I", "E"), get("I", "I")
    mixed = ee + ei + ie + ii
    other = l2_total - mixed
    ee_rows = l2[(l2.via_sign == "E") & (l2.sign == "E")]
    ee_vis = float(ee_rows.loc[ee_rows.category == "visual", "weight"].sum())
    ee_oth = ee - ee_vis
    l1_e = float(l1_counts.get("E", 0.0))
    l1_i = float(l1_counts.get("I", 0.0))
    row = {
        "dataset": dataset,
        "threshold": threshold,
        "gate": GATE_LABEL[threshold],
        "L1_edges": int(len(l1)),
        "L1_upstream_types": int(l1.upstream_key.nunique()),
        "L1_neurons": int(n_l1_neurons),
        "L1_weight": l1_total,
        "L2_routes": int(len(l2)),
        "L2_upstream_types": int(l2.upstream_key.nunique()),
        "L2_via_types": int(l2.via.nunique()),
        "L2_neurons": int(n_l2_neurons),
        "L2_weight": l2_total,
        "L1_E_share_all": l1_e / l1_total if l1_total else np.nan,
        "L1_I_share_all": l1_i / l1_total if l1_total else np.nan,
        "L1_O_share_all": (float(l1_counts.get("O", 0.0)) / l1_total
                           if l1_total else np.nan),
        "L1_U_share_all": (float(l1_counts.get("U", 0.0)) / l1_total
                           if l1_total else np.nan),
        "L1_E_share_EI": (l1_e / (l1_e + l1_i)
                          if (l1_e + l1_i) else np.nan),
        "L2_ItoE_all": ie / l2_total if l2_total else np.nan,
        "L2_ItoI_all": ii / l2_total if l2_total else np.nan,
        "L2_EtoI_all": ei / l2_total if l2_total else np.nan,
        "L2_EtoE_all": ee / l2_total if l2_total else np.nan,
        "L2_EtoE_visual_all": ee_vis / l2_total if l2_total else np.nan,
        "L2_EtoE_other_all": ee_oth / l2_total if l2_total else np.nan,
        "L2_other_all": other / l2_total if l2_total else np.nan,
        "L2_direct_all": (ie + ii) / l2_total if l2_total else np.nan,
        "L2_all3_all": (ei + ie + ii) / l2_total if l2_total else np.nan,
        "L2_all3_other_all": (ei + ie + ii + other) / l2_total
                             if l2_total else np.nan,
        "L2_ItoE_EI": ie / mixed if mixed else np.nan,
        "L2_ItoI_EI": ii / mixed if mixed else np.nan,
        "L2_EtoI_EI": ei / mixed if mixed else np.nan,
        "L2_EtoE_EI": ee / mixed if mixed else np.nan,
        "L2_direct_EI": (ie + ii) / mixed if mixed else np.nan,
        "L2_all3_EI": (ei + ie + ii) / mixed if mixed else np.nan,
    }
    return row


def l1_composition(l1: pd.DataFrame, dataset: str,
                   threshold: str) -> dict:
    total = float(l1.weight.sum())
    counts = l1.groupby("sign").weight.sum()
    e, i = float(counts.get("E", 0.0)), float(counts.get("I", 0.0))
    return {
        "dataset": dataset,
        "threshold": threshold,
        "gate": GATE_LABEL[threshold],
        "L1_edges": int(len(l1)),
        "L1_upstream_types": int(l1.upstream_key.nunique()),
        "L1_weight": total,
        "E_weight": e,
        "I_weight": i,
        "O_weight": float(counts.get("O", 0.0)),
        "U_weight": float(counts.get("U", 0.0)),
        "E_share_all": e / total if total else np.nan,
        "I_share_all": i / total if total else np.nan,
        "O_share_all": (float(counts.get("O", 0.0)) / total
                        if total else np.nan),
        "U_share_all": (float(counts.get("U", 0.0)) / total
                        if total else np.nan),
        "E_share_EI": e / (e + i) if (e + i) else np.nan,
    }


def motif_table(l2: pd.DataFrame, dataset: str,
                threshold: str) -> pd.DataFrame:
    total = float(l2.weight.sum())
    g = (l2.groupby(["via_sign", "sign"])
         .agg(weight=("weight", "sum"), routes=("weight", "size"))
         .reset_index())
    rows = []
    ei_total = float(g.loc[g.via_sign.isin(EI) & g.sign.isin(EI),
                           "weight"].sum())
    for s1 in SIGNS:
        for s2 in SIGNS:
            hit = g[(g.via_sign == s1) & (g.sign == s2)]
            weight = float(hit.weight.iloc[0]) if len(hit) else 0.0
            routes = int(hit.routes.iloc[0]) if len(hit) else 0
            rows.append({
                "dataset": dataset, "threshold": threshold,
                "L1_sign": s1, "L2_sign": s2,
                "weight": weight, "routes": routes,
                "share_all": weight / total if total else 0.0,
                "share_EI": (weight / ei_total
                             if ei_total and s1 in EI and s2 in EI
                             else np.nan),
            })
    return pd.DataFrame(rows)


def per_clock(l1: pd.DataFrame, l2: pd.DataFrame, agg: pd.DataFrame,
              dataset: str, threshold: str) -> pd.DataFrame:
    bc = m187.by_clock(l1, l2, agg).copy()
    rename = {
        "L2_ItoE_share": "L2_ItoE_EI",
        "L2_ItoI_share": "L2_ItoI_EI",
        "L2_EtoI_share": "L2_EtoI_EI",
        "L2_EtoE_share": "L2_EtoE_EI",
        "L2_shell_direct_share": "L2_direct_EI",
        "L2_shell_all_three_share": "L2_all3_EI",
        "L2_shell_direct_all": "L2_direct_all",
        "L2_shell_all_three_all": "L2_all3_all",
    }
    bc = bc.rename(columns=rename)
    bc[SORT_COL] = bc["L2_all3_all"] + bc["L2_other_all"]
    bc["dataset"] = dataset
    bc["threshold"] = threshold
    cols = (["dataset", "threshold", "clock_type"]
            + [c for c in PER_CLOCK_COLS if c in bc.columns])
    out = bc[cols].copy()
    out["_thr"] = pd.Categorical(out.threshold, THR_ORDER, ordered=True)
    out = (out.sort_values(["_thr", SORT_COL],
                           ascending=[True, False])
           .drop(columns="_thr").reset_index(drop=True))
    return out


def mean_per_clock(per: pd.DataFrame) -> pd.DataFrame:
    metrics = [c for c in MEAN_COLS if c in per.columns]
    f = per[per.dataset == "FAFB"].set_index(["threshold", "clock_type"])
    m = per[per.dataset == "MCNS"].set_index(["threshold", "clock_type"])
    mean = ((f[metrics] + m[metrics]) / 2.0).reset_index()
    mean = mean.rename(columns={c: f"{c}_mean" for c in metrics})
    mean["rank_sort"] = (mean.groupby("threshold")[f"{SORT_COL}_mean"]
                        .rank(ascending=False, method="min",
                              na_option="bottom").astype(int))
    mean["_thr"] = pd.Categorical(mean.threshold, THR_ORDER, ordered=True)
    mean = (mean.sort_values(["_thr", "rank_sort"])
            .drop(columns="_thr").reset_index(drop=True))
    return mean


def rank_shift(mean: pd.DataFrame) -> pd.DataFrame:
    wide = mean.pivot(index="clock_type", columns="threshold",
                      values=f"{SORT_COL}_mean")
    ranks = (wide.rank(ascending=False, method="min", na_option="bottom")
             .fillna(len(wide) + 1))
    rows = []
    for ct in wide.index:
        row = {"clock_type": ct}
        for t in THR_ORDER:
            row[f"sort_{t}"] = float(wide.loc[ct, t])
            row[f"rank_{t}"] = int(ranks.loc[ct, t])
        row["delta_syn3_to_adj1"] = row["rank_adj1"] - row["rank_syn3"]
        row["delta_adj1_to_adj5"] = row["rank_adj5"] - row["rank_adj1"]
        row["max_abs_delta"] = max(abs(row["delta_syn3_to_adj1"]),
                                   abs(row["delta_adj1_to_adj5"]))
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("rank_adj1").reset_index(drop=True)
    return out


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
def validate_adj1(lab: str, got: dict) -> dict:
    """Compare the 1% rebuild with `183`'s published L1/L2 tables."""
    safe = SAFE[lab]
    ref1 = pd.read_csv(
        PARENT_TABLES / f"01_layer1_by_clock_type_{safe}.csv",
        dtype={"clock_type": str, "upstream_key": str})
    ref2 = pd.read_csv(
        PARENT_TABLES / f"02_layer2_by_clock_type_{safe}.csv",
        dtype={"clock_type": str, "via": str, "upstream_key": str})
    ref2 = ref2[ref2.bodyid_path.astype(bool)].copy()
    l1, l2 = got["l1"], got["l2"]

    checks = []
    k1_ref = set(zip(ref1.clock_type, ref1.upstream_key))
    k1 = set(zip(l1.clock_type, l1.upstream_key))
    m1 = l1.merge(
        ref1[["clock_type", "upstream_key", "weight", "n_neurons",
              "nt_majority", "nt_n", "nt_agreement"]],
        on=["clock_type", "upstream_key"], suffixes=("", "_ref"))
    checks.append({
        "dataset": lab, "check": "L1 keys",
        "n_got": len(k1), "n_ref": len(k1_ref),
        "keys_equal": k1 == k1_ref,
        "max_weight_diff": (float((m1.weight - m1.weight_ref).abs().max())
                            if len(m1) else np.nan),
        "nt_majority_mismatch": int((m1.nt_majority
                                     != m1.nt_majority_ref).sum()),
        "nt_n_mismatch": int((m1.nt_n != m1.nt_n_ref).sum()),
        "n_neurons_mismatch": int((m1.n_neurons
                                   != m1.n_neurons_ref).sum()),
    })
    k2_ref = set(zip(ref2.clock_type, ref2.via, ref2.upstream_key))
    k2 = set(zip(l2.clock_type, l2.via, l2.upstream_key))
    m2 = l2.merge(
        ref2[["clock_type", "via", "upstream_key", "weight", "n_neurons",
              "nt_majority", "nt_n", "nt_agreement"]],
        on=["clock_type", "via", "upstream_key"], suffixes=("", "_ref"))
    checks.append({
        "dataset": lab, "check": "L2 keys",
        "n_got": len(k2), "n_ref": len(k2_ref),
        "keys_equal": k2 == k2_ref,
        "max_weight_diff": (float((m2.weight - m2.weight_ref).abs().max())
                            if len(m2) else np.nan),
        "nt_majority_mismatch": int((m2.nt_majority
                                     != m2.nt_majority_ref).sum()),
        "nt_n_mismatch": int((m2.nt_n != m2.nt_n_ref).sum()),
        "n_neurons_mismatch": int((m2.n_neurons
                                   != m2.n_neurons_ref).sum()),
    })
    #: the 2x2 motif matrix must reproduce `187`'s published weights
    refm = pd.read_csv(
        PARENT / "tables" / f"02_motif_matrix_{safe}.csv",
        dtype={"L1_sign": str, "L2_sign": str})
    mot = motif_table(l2, lab, "adj1")
    mm = mot.merge(refm[["L1_sign", "L2_sign", "weight"]],
                   on=["L1_sign", "L2_sign"], suffixes=("", "_ref"))
    checks.append({
        "dataset": lab, "check": "motif matrix",
        "n_got": len(mot), "n_ref": len(refm),
        "keys_equal": True,
        "max_weight_diff": (float((mm.weight - mm.weight_ref).abs().max())
                            if len(mm) else np.nan),
        "nt_majority_mismatch": 0, "nt_n_mismatch": 0,
        "n_neurons_mismatch": 0,
    })
    out = pd.DataFrame(checks)
    bad = out[(~out.keys_equal)
              | (out.max_weight_diff.fillna(0) > 1e-9)
              | (out.nt_majority_mismatch > 0)
              | (out.nt_n_mismatch > 0)
              | (out.n_neurons_mismatch > 0)]
    if len(bad):
        cs.fail(f"{lab}: 1% rebuild differs from the published tables\n"
                f"{bad.to_string(index=False)}")
    return out


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib as mpl
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })
    return mpl


def _despine(ax):
    """Drop the top and right frame lines (PPT-safe open box)."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _row_edges(ax, n: int, height: float, color: str = "#4D4D4D",
               lw: float = 0.4):
    """Outline every stacked row across its full 0-1 width."""
    from matplotlib.patches import Rectangle
    for i in range(n):
        ax.add_patch(Rectangle((0, i - height / 2), 1, height, fill=False,
                               edgecolor=color, linewidth=lw, zorder=5))


def _save(fig, name: str, folder: Path = FIGURES):
    import matplotlib.pyplot as plt
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{name}.png", format="png", dpi=300,
                transparent=False, bbox_inches="tight", pad_inches=0.1)
    fig.savefig(folder / f"{name}.svg", format="svg", transparent=False,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[196]   {folder.name}/{name}.png / {name}.svg")


def _fig_motif(mean_overall: pd.DataFrame):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    _mpl()
    d = mean_overall.set_index("threshold").loc[THR_ORDER]
    fig, ax = plt.subplots(figsize=(10.0, 4.4))
    left = np.zeros(len(THR_ORDER))
    for col, color, label in SEGMENTS:
        vals = d[col].to_numpy(float)
        ax.barh(range(len(THR_ORDER)), vals, left=left, color=color,
                height=0.62, label=label)
        for i, (l, v) in enumerate(zip(left, vals)):
            if v >= 0.035:
                ax.text(l + v / 2, i, f"{100*v:.1f}", ha="center",
                        va="center", fontsize=7.4,
                        color="white" if color in ("#1F4E79",
                                                   "#7B3294",
                                                   "#2CA02C") else "#222")
        left += vals
    for i, thr in enumerate(THR_ORDER):
        ax.text(1.015, i,
                f"direct {100*d.loc[thr, 'L2_direct_all']:.1f}%"
                f" · all3 {100*d.loc[thr, 'L2_all3_all']:.1f}%"
                f" · all3+mod {100*d.loc[thr, SORT_COL]:.1f}%",
                ha="left", va="center", fontsize=7.6, color="#333333")
    ax.set_yticks(range(len(THR_ORDER)))
    ax.set_yticklabels([f"{GATE_LABEL[t]}\n({t})" for t in THR_ORDER],
                       fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.34)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel("share of all L2 route weight", fontsize=8.5)
    ax.set_title("FAFB+MCNS mean: layer-2 transmitter-motif distribution "
                 "by type-edge gate\n"
                 "(synapse-weighted; E = ACh, I = GABA + glutamate, "
                 "O/U = other)", fontsize=10.5)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    ax.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
              fontsize=8, bbox_to_anchor=(0.5, -0.15))
    ax.grid(False)
    _row_edges(ax, len(THR_ORDER), 0.62)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "threshold_motif_distribution", COMPARISON)


def _fig_trend(mean_overall: pd.DataFrame):
    import matplotlib.pyplot as plt
    _mpl()
    d = mean_overall.set_index("threshold").loc[THR_ORDER]
    x = np.arange(len(THR_ORDER))
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.plot(x, d.L2_all3_all, "-o", color="#1F4E79", lw=1.8, ms=5,
            label="all-three shell")
    ax.plot(x, d[SORT_COL], "-s", color="#2CA02C", lw=1.6, ms=4,
            label=f"all-three + modulatory (row order)")
    ax.plot(x, d.L2_direct_all, "--o", color="#D95F02", lw=1.5, ms=4,
            mfc="white", label="direct shell")
    for xi, a in enumerate(d.L2_all3_all):
        ax.annotate(f"{100*a:.1f}", (xi, a), textcoords="offset points",
                    xytext=(0, -12), ha="center", fontsize=7.2,
                    color="#1F4E79")
    for xi, s in enumerate(d[SORT_COL]):
        ax.annotate(f"{100*s:.1f}", (xi, s), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=7.2,
                    color="#2CA02C")
    for xi, b in enumerate(d.L2_direct_all):
        ax.annotate(f"{100*b:.1f}", (xi, b), textcoords="offset points",
                    xytext=(0, -12), ha="center", fontsize=7.0,
                    color="#D95F02")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{GATE_LABEL[t]}\n({t})" for t in THR_ORDER],
                       fontsize=8.2)
    ax.set_ylabel("share of all L2 route weight", fontsize=8.8)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=7.6, ncol=3, loc="upper center")
    ax.set_title("FAFB+MCNS mean: shell sums across gates", fontsize=10.5)
    ax.grid(False)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "threshold_shell_trend", COMPARISON)


def _fig_heatmap(mean: pd.DataFrame):
    import matplotlib.pyplot as plt
    from matplotlib.colors import PowerNorm
    _mpl()
    order = (mean[mean.threshold == "adj1"]
             .sort_values("rank_sort").clock_type.tolist())
    grid = np.full((len(order), len(THR_ORDER)), np.nan)
    for i, ct in enumerate(order):
        for j, thr in enumerate(THR_ORDER):
            sel = mean[(mean.threshold == thr) & (mean.clock_type == ct)]
            if len(sel):
                grid[i, j] = float(sel[f"{SORT_COL}_mean"].iloc[0])
    fig, ax = plt.subplots(figsize=(4.6, 9.6))
    im = ax.imshow(grid, cmap="Purples", norm=PowerNorm(gamma=0.75, vmin=0,
                                                        vmax=1),
                   aspect="auto")
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            v = grid[i, j]
            if np.isnan(v):
                continue
            ax.text(j, i, f"{100*v:.0f}", ha="center", va="center",
                    fontsize=6.8,
                    color="white" if v > 0.62 else "#222222")
    ax.set_xticks(range(len(THR_ORDER)))
    ax.set_xticklabels([THR_SHORT[t] for t in THR_ORDER], fontsize=8)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.4)
    ax.set_title(f"FAFB+MCNS mean: per-clock {SORT_LABEL} share\n"
                 "(I→E + I→I + E→I + Other; share of all L2 weight)",
                 fontsize=10)
    ax.grid(False)
    _despine(ax)
    cbar = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.04)
    cbar.ax.tick_params(labelsize=6.8)
    cbar.set_label(f"{SORT_LABEL} share", fontsize=7)
    fig.tight_layout()
    _save(fig, "threshold_per_clock_heatmap", COMPARISON)


def _fig_rank(mean: pd.DataFrame):
    import matplotlib.pyplot as plt
    _mpl()
    ranks = rank_shift(mean).set_index("clock_type")
    focus = ranks.sort_values("max_abs_delta", ascending=False).head(7).index
    fig, ax = plt.subplots(figsize=(6.6, 7.4))
    x = np.arange(len(THR_ORDER))
    for ct, r in ranks.iterrows():
        ys = [r[f"rank_{t}"] for t in THR_ORDER]
        hot = ct in focus
        ax.plot(x, ys, "-", color="#C0392B" if hot else "#BDBDBD",
                lw=1.7 if hot else 0.8, alpha=1.0 if hot else 0.7,
                zorder=3 if hot else 1)
        if hot:
            ax.scatter(x, ys, s=16, color="#C0392B", zorder=4)
            ax.text(x[-1] + 0.08, ys[-1], ct, va="center", fontsize=7,
                    color="#C0392B")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{GATE_LABEL[t]}\n({t})" for t in THR_ORDER],
                       fontsize=8.2)
    ax.set_ylabel(f"rank by {SORT_LABEL} (1 = highest)", fontsize=8.8)
    ax.invert_yaxis()
    ax.set_xlim(-0.25, len(THR_ORDER) - 0.35)
    ax.grid(False)
    _despine(ax)
    ax.set_title(f"Per-clock rank across gates (FAFB+MCNS mean)\nsorted by "
                 f"{SORT_LABEL}; red = seven largest rank shifts",
                 fontsize=10)
    fig.tight_layout()
    _save(fig, "threshold_rank_shift", COMPARISON)


def _fig_1pct_motif(mean_overall: pd.DataFrame):
    """The main 1 % picture: the FAFB+MCNS mean."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    _mpl()
    d = mean_overall.set_index("threshold").loc["adj1"]
    fig, ax = plt.subplots(figsize=(9.2, 2.8))
    left = 0.0
    for col, color, label in SEGMENTS:
        v = float(d[col])
        ax.barh([0], [v], left=[left], color=color, height=0.62,
                label=label)
        if v >= 0.035:
            ax.text(left + v / 2, 0, f"{100*v:.1f}", ha="center",
                    va="center", fontsize=8,
                    color="white" if color in ("#1F4E79", "#7B3294",
                                               "#2CA02C") else "#222")
        left += v
    ax.text(1.015, 0,
            f"direct {100*d['L2_direct_all']:.1f}%"
            f" · all3 {100*d['L2_all3_all']:.1f}%"
            f" · all3+mod {100*d[SORT_COL]:.1f}%",
            ha="left", va="center", fontsize=8, color="#333333")
    ax.set_yticks([0])
    ax.set_yticklabels(["FAFB+MCNS mean"], fontsize=9.5)
    ax.set_xlim(0, 1.34)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel("share of all L2 route weight", fontsize=9)
    ax.set_title("FAFB+MCNS mean: layer-2 transmitter-motif distribution "
                 "at the 1% adjusted-ratio gate\n"
                 "(synapse-weighted; E = ACh, I = GABA + glutamate, "
                 "O/U = other)", fontsize=10.5)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    ax.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
              fontsize=7.2, bbox_to_anchor=(0.5, -0.34),
              handlelength=1.2, columnspacing=1.0)
    ax.grid(False)
    _row_edges(ax, 1, 0.62)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "motif_distribution_1pct")


def _fig_1pct_l1(mean_overall: pd.DataFrame):
    """Layer-1 sign composition of the FAFB+MCNS mean at 1 %."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    _mpl()
    d = mean_overall.set_index("threshold").loc["adj1"]
    segments = [
        ("L1_E_share_all", "#D95F02", "E (ACh)"),
        ("L1_I_share_all", "#1F4E79", "I (GABA + glutamate)"),
        ("L1_O_share_all", "#7B3294", "O (modulatory)"),
        ("L1_U_share_all", "#BDBDBD", "U (unknown)"),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 2.6))
    left = 0.0
    for col, color, label in segments:
        v = float(d[col])
        ax.barh([0], [v], left=[left], color=color, height=0.58,
                label=label)
        if v >= 0.04:
            ax.text(left + v / 2, 0, f"{100*v:.1f}", ha="center",
                    va="center", fontsize=8.6,
                    color="white" if color in ("#1F4E79", "#7B3294")
                    else "#222")
        left += v
    ax.set_yticks([0])
    ax.set_yticklabels(["FAFB+MCNS mean"], fontsize=9.5)
    ax.set_xlim(0, 1.01)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel("share of all L1 input weight", fontsize=9)
    ax.set_title("FAFB+MCNS mean: layer-1 input composition at the "
                 "1% adjusted-ratio gate", fontsize=10.5)
    handles = [Patch(facecolor=c, label=l) for _, c, l in segments]
    ax.legend(handles=handles, loc="upper center", ncol=4, frameon=False,
              fontsize=8, bbox_to_anchor=(0.5, -0.28))
    ax.grid(False)
    _row_edges(ax, 1, 0.58)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "l1_composition_1pct")


def _fig_1pct_per_clock(mean: pd.DataFrame):
    """Per-clock-type stacked composition of the FAFB+MCNS mean at 1 %."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    _mpl()
    m1 = mean[mean.threshold == "adj1"]
    order = m1.sort_values(f"{SORT_COL}_mean",
                           ascending=False).clock_type.tolist()
    d = m1.set_index("clock_type").loc[order]
    fig, ax = plt.subplots(figsize=(7.8, 7.65))
    vals = np.column_stack([d[f"{col}_mean"].to_numpy(float)
                            for col, _c, _l in SEGMENTS])
    lefts = np.zeros_like(vals)
    lefts[:, 1:] = np.cumsum(vals, axis=1)[:, :-1]
    for k, (_col, color, label) in enumerate(SEGMENTS):
        ax.barh(range(len(d)), vals[:, k], left=lefts[:, k], color=color,
                height=1.0, label=label)
    #: label the five widest blocks of every row and leave only the
    #: narrowest blank, so each block stays readable
    for i in range(len(d)):
        narrowest = int(np.argmin(vals[i]))
        for k in range(vals.shape[1]):
            v = vals[i, k]
            if k == narrowest or v <= 0:
                continue
            ax.text(lefts[i, k] + v / 2, i, f"{100*v:.0f}", ha="center",
                    va="center", fontsize=6.4 if v >= 0.04 else 5.0,
                    color="white" if SEGMENTS[k][1] in ("#1F4E79", "#7B3294",
                                                        "#2CA02C") else "#222")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.0)
    #: full-height bars: no gap between rows, no margin above or below
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of all L2 route weight", fontsize=8.6)
    ax.set_title("FAFB+MCNS mean: per-clock-type L2 motif composition "
                 "at the 1% gate\n"
                 f"rows sorted by {SORT_LABEL}; each row labels its five "
                 "widest blocks",
                 fontsize=10.5)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    ax.legend(handles=handles, loc="upper center", ncol=3, frameon=False,
              fontsize=7.8, bbox_to_anchor=(0.5, -0.08))
    ax.grid(False)
    _row_edges(ax, len(order), 1.0, lw=0.35)
    _despine(ax)
    fig.tight_layout()
    _save(fig, "per_clock_composition_1pct")


def _fig_1pct_heatmap(mean: pd.DataFrame):
    """Per-clock all-three + modulatory share of the FAFB+MCNS mean at 1 %."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import PowerNorm
    _mpl()
    m1 = mean[mean.threshold == "adj1"]
    order = m1.sort_values(f"{SORT_COL}_mean",
                           ascending=False).clock_type.tolist()
    grid = (m1.set_index("clock_type").loc[order, f"{SORT_COL}_mean"]
            .to_numpy(float).reshape(-1, 1))
    fig, ax = plt.subplots(figsize=(3.2, 9.6))
    im = ax.imshow(grid, cmap="YlGnBu", norm=PowerNorm(gamma=0.75, vmin=0,
                                                       vmax=1),
                   aspect="auto")
    for i in range(grid.shape[0]):
        v = grid[i, 0]
        ax.text(0, i, f"{100*v:.0f}", ha="center", va="center",
                fontsize=7,
                color="white" if v > 0.62 else "#222222")
    ax.set_xticks([0])
    ax.set_xticklabels(["FAFB+MCNS\nmean"], fontsize=8.2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.4)
    ax.set_title(f"FAFB+MCNS mean: per-clock {SORT_LABEL} share at 1%\n"
                 "(I→E + I→I + E→I + Other; share of all L2 weight)",
                 fontsize=10)
    ax.grid(False)
    _despine(ax)
    cbar = fig.colorbar(im, ax=ax, fraction=0.08, pad=0.08)
    cbar.ax.tick_params(labelsize=6.8)
    fig.tight_layout()
    _save(fig, "per_clock_all3_heatmap_1pct")


# --------------------------------------------------------------------------- #
# README
# --------------------------------------------------------------------------- #
def _readme(overall: pd.DataFrame, mean_overall: pd.DataFrame,
            counts: pd.DataFrame, mean: pd.DataFrame, shift: pd.DataFrame,
            spearman: list[dict], validation: pd.DataFrame) -> str:
    m = mean_overall.set_index("threshold")
    c = counts.set_index(["dataset", "threshold"])

    def mv(t, col):
        return _pct(m.loc[t, col])

    lines = [
        "# Gate sensitivity of the clock's two-layer upstream distribution  ",
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** `187` reports the shell proportions at one type-edge",
        "gate (`connection_ratio_adj > 1 %` plus the ≥3-synapse floor). How",
        "much do those proportions depend on the gate? The same distribution",
        "is rebuilt at **3 synapses (no ratio gate)**, **1 % adjusted ratio**",
        "and **5 % adjusted ratio**.",
        "",
        "## How the proportions are counted",
        "",
        "- **Yes, by synapses.** A type edge W → V has",
        "  `weight = Σ synapses over its ≥3-synapse bodyId pairs`. A motif's",
        "  share is `Σ weight of its L2 rows / denominator`. The primary",
        "  denominator is **all L2 route weight**; the E/I-normalised share",
        "  uses only the four E/I segments (O and U excluded).",
        "- L2 rows carry the **full type-edge weight W → V**, repeated for",
        "  every clock type that shares V, exactly as in `187`; the weight is",
        "  not split by which clock neuron the path ends on.",
        "- Route counts and neuron counts are shown beside the weights but",
        "  are **not** the denominator. `03` reports routes per motif; `01`",
        "  reports participating neurons.",
        "- The gate is on **both** the L1 edge (W → clock) and the L2 edge",
        "  (W → V). The ≥3-synapse floor is always applied. The adjusted-ratio",
        "  denominator is unchanged across gates: the post type's full",
        "  ≥3-synapse incoming mass, including untyped presynaptic bodies.",
        "",
        "## Gates",
        "",
        "| key | gate | L1 edges FAFB / MCNS / BANC | L1 edge retention vs 3-syn | L2 realized routes FAFB / MCNS / BANC |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for t in THR_ORDER:
        vals = []
        rets = []
        routes = []
        for ds in ORDER:
            vals.append(f"{int(c.loc[(ds, t), 'L1_edges']):,}")
            routes.append(f"{int(c.loc[(ds, t), 'L2_routes']):,}")
            rets.append(_pct(c.loc[(ds, t), "L1_edge_retention"]))
        lines.append(
            f"| `{t}` | {GATE_LABEL[t]} | {' / '.join(vals)} | "
            f"{' / '.join(rets)} | {' / '.join(routes)} |")

    lines += [
        "",
        "## Overall distribution (share of all L2 weight)",
        "",
        "| dataset | gate | I→E | I→I | E→I | Other | E→E visual | E→E other | direct | all-three | all-three + modulatory |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ds in ORDER:
        for t in THR_ORDER:
            r = overall[(overall.dataset == ds) & (overall.threshold == t)].iloc[0]
            lines.append(
                f"| {ds} | {t} | {_pct(r.L2_ItoE_all)} | "
                f"{_pct(r.L2_ItoI_all)} | {_pct(r.L2_EtoI_all)} | "
                f"{_pct(r.L2_other_all)} | {_pct(r.L2_EtoE_visual_all)} | "
                f"{_pct(r.L2_EtoE_other_all)} | {_pct(r.L2_direct_all)} | "
                f"{_pct(r.L2_all3_all)} | {_pct(r.L2_all3_other_all)} |")
    lines += [
        "",
        "**FAFB+MCNS mean:** direct shell "
        f"**{mv('syn3', 'L2_direct_all')} / {mv('adj1', 'L2_direct_all')} / "
        f"{mv('adj5', 'L2_direct_all')}** and all-three shell "
        f"**{mv('syn3', 'L2_all3_all')} / {mv('adj1', 'L2_all3_all')} / "
        f"{mv('adj5', 'L2_all3_all')}** at 3-syn / 1 % / 5 %. The "
        f"**all-three + modulatory** sum — the row-order metric below — is "
        f"**{mv('syn3', SORT_COL)} / {mv('adj1', SORT_COL)} / "
        f"{mv('adj5', SORT_COL)}** (= 1 − E→E). L1 ACh share is "
        f"**{mv('syn3', 'L1_E_share_all')} / {mv('adj1', 'L1_E_share_all')} / "
        f"{mv('adj5', 'L1_E_share_all')}**; the E/I-normalised direct shell is "
        f"**{mv('syn3', 'L2_direct_EI')} / {mv('adj1', 'L2_direct_EI')} / "
        f"{mv('adj5', 'L2_direct_EI')}**.",
        "",
        "## What changes",
        "",
    ]
    direct_range = (100*m[["L2_direct_all"]].min().iloc[0],
                    100*m[["L2_direct_all"]].max().iloc[0])
    all3_range = (100*m[["L2_all3_all"]].min().iloc[0],
                  100*m[["L2_all3_all"]].max().iloc[0])
    d15 = {col: 100*(float(m.loc["adj5", col]) - float(m.loc["adj1", col]))
           for col in ("L2_direct_all", "L2_all3_all", "L2_EtoE_visual_all",
                       "L2_EtoE_other_all", "L2_other_all",
                       "L1_E_share_all")}
    ret1 = {ds: 100*float(c.loc[(ds, "adj1"), "L2_weight_retention"])
            for ds in ORDER}
    ret5 = {ds: 100*float(c.loc[(ds, "adj5"), "L2_weight_retention"])
            for ds in ORDER}
    l1w1 = {ds: 100*float(c.loc[(ds, "adj1"), "L1_weight_retention"])
            for ds in ORDER}
    l1e1 = {ds: 100*float(c.loc[(ds, "adj1"), "L1_edge_retention"])
            for ds in ORDER}
    l2e1 = {ds: 100*float(c.loc[(ds, "adj1"), "L2_route_retention"])
            for ds in ORDER}
    ex = shift.set_index("clock_type")
    lines += [
        f"- **The aggregate stays in the same regime.** Across the three",
        f"  gates the mean direct shell spans **{direct_range[0]:.1f}–"
        f"{direct_range[1]:.1f}%** and the all-three shell "
        f"**{all3_range[0]:.1f}–{all3_range[1]:.1f}%**.",
        f"- **1 % → 5 % is the largest move:** direct "
        f"**{d15['L2_direct_all']:+.1f} pp**, all-three "
        f"**{d15['L2_all3_all']:+.1f} pp**, E→E visual "
        f"**{d15['L2_EtoE_visual_all']:+.1f} pp**, E→E other "
        f"**{d15['L2_EtoE_other_all']:+.1f} pp**, Other "
        f"**{d15['L2_other_all']:+.1f} pp**, L1 ACh "
        f"**{d15['L1_E_share_all']:+.1f} pp** (FAFB+MCNS mean).",
        f"- **Weight is concentrated.** At 1 % only "
        f"**{' / '.join(f'{l1e1[d]:.1f}' for d in ORDER)}%** of L1 edges "
        f"and **{' / '.join(f'{l2e1[d]:.1f}' for d in ORDER)}%** of L2 "
        f"routes survive, but "
        f"**{' / '.join(f'{l1w1[d]:.1f}' for d in ORDER)}%** of L1 weight "
        f"and **{' / '.join(f'{ret1[d]:.1f}' for d in ORDER)}%** of L2 "
        f"weight remain. The shell sums move little because the dropped "
        f"edges are spread across motifs; individual components move more "
        f"(E→E visual {d15['L2_EtoE_visual_all']:+.1f} pp). At 5 % the L2 "
        f"weight mass is only "
        f"**{' / '.join(f'{ret5[d]:.1f}' for d in ORDER)}%** of 3-syn.",
        f"- **Per-type ranks are not stable.** Spearman ρ falls from "
        f"**{spearman[0]['rho']:.2f}** (3-syn vs 1 %) to "
        f"**{spearman[1]['rho']:.2f}** (1 % vs 5 %). Examples: s-CPDN3d3 "
        f"moves **rank {int(ex.loc['s-CPDN3d3', 'rank_syn3'])} → "
        f"{int(ex.loc['s-CPDN3d3', 'rank_adj1'])}** from 3-syn to 1 %; "
        f"LPN **{int(ex.loc['LPN', 'rank_adj1'])} → "
        f"{int(ex.loc['LPN', 'rank_adj5'])}** and DN1pB "
        f"**{int(ex.loc['DN1pB', 'rank_adj1'])} → "
        f"{int(ex.loc['DN1pB', 'rank_adj5'])}** from 1 % to 5 %. The "
        f"aggregate is robust; a per-type ordering is gate-dependent.",
        "",
        "## Visualizations at the 1 % gate",
        "",
        "The visualizations show the **FAFB+MCNS mean only**; per-volume",
        "values remain in `tables/01`–`09`. The main figure set uses the",
        "**1 % gate** (`figures/`):",
        "",
        "- `motif_distribution_1pct` — mean L2 motif composition.",
        "- `l1_composition_1pct` — mean L1 E/I/O/U composition.",
        "- `per_clock_composition_1pct` — 32 clock types × six motifs, mean;",
        "  each row labels its five widest blocks and leaves only the",
        "  narrowest blank.",
        "- `per_clock_all3_heatmap_1pct` — per-clock all-three + modulatory",
        "  values, mean.",
        "",
        "Rows and ranks are sorted by **all-three + modulatory** (I→E + I→I",
        "+ E→I + Other = 1 − E→E), the same metric the heatmaps print.",
        "Every figure is written as PNG **and** editable SVG on a white",
        "background, with the top and right spines removed and a thin edge",
        "line around every stacked row. In `per_clock_composition_1pct` the",
        "bars fill the axis (no inter-row gap, no top/bottom margin).",
        "",
        "The three-gate comparisons are mean-only too and live under",
        "`figures/comparison/` (`threshold_motif_distribution`,",
        "`threshold_shell_trend`, `threshold_per_clock_heatmap`,",
        "`threshold_rank_shift`).",
        "",
        "## Counts and retention",
        "",
        "| dataset | gate | L1 edges | L1 types | L1 neurons | L2 realized routes | L2 types | L2 neurons | L1 ratio median | L2 ratio median |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ds in ORDER:
        for t in THR_ORDER:
            r = counts[(counts.dataset == ds) & (counts.threshold == t)].iloc[0]
            lines.append(
                f"| {ds} | {t} | {int(r.L1_edges):,} | "
                f"{int(r.L1_upstream_types):,} | {int(r.L1_neurons):,} | "
                f"{int(r.L2_routes):,} | {int(r.L2_upstream_types):,} | "
                f"{int(r.L2_neurons):,} | {100*r.L1_ratio_median:.2f}% | "
                f"{100*r.L2_ratio_median:.2f}% |")
    lines += [
        "",
        "The 3-synapse version admits every realized type edge, including",
        "very small adjusted ratios; the 5 % version keeps only the dominant",
        "routes. The 1 % version sits between them and is the published",
        "`187` distribution.",
        "",
        "## Per-clock-type stability",
        "",
        "The metric is **all-three + modulatory** (the row-order metric);",
        "Spearman ρ is over the 32 FAFB+MCNS mean values.",
        "",
        "| pair | Spearman ρ | p | n types | top-10 overlap |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s in spearman:
        lines.append(
            f"| {s['a']} vs {s['b']} | {s['rho']:.3f} | "
            f"{s['p']:.2g} | {s['n']} | {s['top10_overlap']:.1f} / 10 |")
    lines += [
        "",
        "Per-type values are in `06` (per dataset) and `07` (FAFB+MCNS mean,",
        "ranked); `08` gives each type's rank and rank change.",
        "",
        f"**Top / bottom by {SORT_LABEL} (FAFB+MCNS mean):**",
    ]
    for t in THR_ORDER:
        d = (mean[mean.threshold == t]
             .dropna(subset=[f"{SORT_COL}_mean"])
             .sort_values(f"{SORT_COL}_mean", ascending=False))
        top = ", ".join(f"{r.clock_type} {100*getattr(r, f'{SORT_COL}_mean'):.1f}%"
                        for r in d.head(5).itertuples())
        bot = ", ".join(f"{r.clock_type} {100*getattr(r, f'{SORT_COL}_mean'):.1f}%"
                        for r in d.tail(5).iloc[::-1].itertuples())
        lines.append(f"- **{t}:** top {top}; bottom {bot}.")
    lines += [
        "",
        "## Validation",
        "",
        "The 1 % rebuild reproduces `183`'s L1 and L2 tables cell for cell",
        "(keys, weight, neuron count, NT majority and NT vote count) and",
        "`187`'s motif matrix weights; `09` records every check. The",
        "aggregate itself is rebuilt from the connection cache and compared",
        "with the ignored parquet cache before use.",
        "",
        "## Caveats",
        "",
        "- **Anatomy, not physiology.** Synapse weight is not functional",
        "  strength; receptor sign and shunting inhibition are not measured.",
        "- **The 5 % gate is a dominance filter**, not a claim that weaker",
        "  routes do not exist. The 3-synapse version is the opposite extreme:",
        "  it includes edges with a negligible share of the target's input.",
        "- **L2 weight is type-edge weight**, so a type edge shared by several",
        "  clock types contributes its full weight to each. This is the",
        "  published `187` convention.",
        "- **BANC's predicted NT is unreliable** (see `183`/`187`); it is",
        "  shown but excluded from the verdict. BANC has no class metadata,",
        "  so its E→E visual/other split is unclassified.",
        "- **Type-level majorities** hide within-type heterogeneity; the",
        "  1 % tables' `nt_agreement` records the vote margin.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/01_threshold_counts_<ds>.csv` | edge/type/neuron counts, weights and retention per gate |",
        "| `tables/02_l1_composition_<ds>.csv` | L1 sign composition by weight |",
        "| `tables/03_motif_matrix_<ds>.csv` | 4×4 L1×L2 motif weights, routes, all-L2 and E/I shares |",
        "| `tables/04_distribution_<ds>.csv` | one wide distribution row per gate |",
        "| `tables/05_distribution_fafb_mcns_mean.csv` | FAFB+MCNS mean distribution |",
        "| `tables/06_per_clock_<ds>.csv` | per-clock-type motif shares per gate |",
        "| `tables/07_per_clock_fafb_mcns_mean.csv` | mean per-clock table with ranks |",
        "| `tables/08_rank_shift.csv` | rank and rank change per clock type |",
        "| `tables/09_validation.csv` | 1 % rebuild vs the published tables |",
        "| `figures/motif_distribution_1pct.{png,svg}` | 1 % main: FAFB+MCNS mean L2 motif composition |",
        "| `figures/l1_composition_1pct.{png,svg}` | 1 % main: mean L1 E/I/O/U composition |",
        "| `figures/per_clock_composition_1pct.{png,svg}` | 1 % main: mean per-clock stacked motif composition |",
        "| `figures/per_clock_all3_heatmap_1pct.{png,svg}` | 1 % main: mean per-clock all-three + modulatory heatmap |",
        "| `figures/comparison/threshold_motif_distribution.{png,svg}` | three-gate comparison: mean stacked motif composition |",
        "| `figures/comparison/threshold_shell_trend.{png,svg}` | three-gate comparison: mean direct and all-three shell |",
        "| `figures/comparison/threshold_per_clock_heatmap.{png,svg}` | three-gate comparison: mean per-clock all-three + modulatory |",
        "| `figures/comparison/threshold_rank_shift.{png,svg}` | three-gate comparison: mean per-clock ranks |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/"
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/196_clock_upstream_thresholds.py",
        "```",
        "",
        "Run `183` and `187` first; this script reads their published tables",
        "for validation and rebuilds the type-edge aggregate from the",
        "connection cache.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="196 upstream-gate thresholds")
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    log(f"[196] upstream-gate thresholds — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"datasets={only}")
    snap = m183.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png")) \
        + sorted(FIGURES.glob("*.svg")) \
        + sorted(COMPARISON.glob("*.png")) \
        + sorted(COMPARISON.glob("*.svg"))
    for extra in (OUT / "README.md", OUT / "manifest.json"):
        if extra.is_file():
            existing.append(extra)
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[196] archived {len(moved)} prior deliverable files to "
            f"{moved[0].parent if moved else ''}")

    files = []
    overall_rows, comp_rows, motif_dfs = [], [], {}
    per_dfs, count_rows, validations = {}, [], []
    gate_tables = {}
    for lab in ORDER:
        if lab not in only:
            continue
        log(f"[196] {lab}: rebuilding mappings and the type-edge aggregate")
        ctx = build_context(lab, snap)
        gate_tables[lab] = {}
        for gate in THR_ORDER:
            got = build_gate(ctx, gate)
            gate_tables[lab][gate] = got
            overall_rows.append(overall_dist(
                got["l1"], got["l2"], lab, gate,
                int(got["l1_pairs"].bodyId_pre.nunique()),
                int(got["l2_attr"].bodyId_pre.nunique())))
            comp_rows.append(l1_composition(got["l1"], lab, gate))
            motif_dfs[(lab, gate)] = motif_table(got["l2"], lab, gate)
            per_dfs[(lab, gate)] = per_clock(
                got["l1"], got["l2"], ctx["agg"], lab, gate)
        validations.append(validate_adj1(lab, gate_tables[lab]["adj1"]))
        log(f"[196] {lab}: 1% rebuild matches the published tables")

        base = {g: len(gate_tables[lab][g]["l1"]) for g in THR_ORDER}
        base_l2 = {g: len(gate_tables[lab][g]["l2"]) for g in THR_ORDER}
        base_w = {g: float(gate_tables[lab][g]["l1"].weight.sum())
                  for g in THR_ORDER}
        base_l2w = {g: float(gate_tables[lab][g]["l2"].weight.sum())
                    for g in THR_ORDER}
        adj1_types = set(gate_tables[lab]["adj1"]["l1"].upstream_key)
        for gate in THR_ORDER:
            d = gate_tables[lab][gate]
            l1, l2 = d["l1"], d["l2"]
            types = set(l1.upstream_key)
            l2_types = set(l2.upstream_key)
            count_rows.append({
                "dataset": lab,
                "threshold": gate,
                "gate": GATE_LABEL[gate],
                "ratio_gate": GATE_VALUE[gate],
                "synapse_floor": m183.FLOOR,
                "L1_edges": int(len(l1)),
                "L1_upstream_types": int(l1.upstream_key.nunique()),
                "L1_clock_types": int(l1.clock_type.nunique()),
                "L1_neurons": int(d["l1_pairs"].bodyId_pre.nunique()),
                "L1_weight": float(l1.weight.sum()),
                "L2_routes": int(len(l2)),
                "L2_upstream_types": int(l2.upstream_key.nunique()),
                "L2_via_types": int(l2.via.nunique()),
                "L2_neurons": int(d["l2_attr"].bodyId_pre.nunique()),
                "L2_weight": float(l2.weight.sum()),
                "L1_ratio_median": float(l1.ratio_adj.median()),
                "L1_ratio_p90": float(l1.ratio_adj.quantile(0.9)),
                "L2_ratio_median": float(
                    l2.drop_duplicates(["via", "upstream_key"])
                    .ratio_adj.median()),
                "L2_ratio_p90": float(
                    l2.drop_duplicates(["via", "upstream_key"])
                    .ratio_adj.quantile(0.9)),
                "L1_edge_retention": len(l1) / base["syn3"],
                "L2_route_retention": len(l2) / base_l2["syn3"],
                "L1_weight_retention": (float(l1.weight.sum())
                                        / base_w["syn3"]),
                "L2_weight_retention": (float(l2.weight.sum())
                                        / base_l2w["syn3"]),
                "L1_types_only_here": len(types - adj1_types),
                "L1_types_missing_vs_adj1": len(adj1_types - types),
                "L2_types_only_here": len(l2_types - set(
                    gate_tables[lab]["adj1"]["l2"].upstream_key)),
            })
        log(f"[196] {lab}: L1 edges {base['syn3']:,} / {base['adj1']:,} / "
            f"{base['adj5']:,} (syn3 / adj1 / adj5)")

    overall = pd.DataFrame(overall_rows)
    comp = pd.DataFrame(comp_rows)
    counts = pd.DataFrame(count_rows)
    validation = pd.concat(validations, ignore_index=True)
    per = pd.concat(per_dfs.values(), ignore_index=True)
    mean = mean_per_clock(per)
    shift = rank_shift(mean)

    for lab in ORDER:
        if lab not in only:
            continue
        safe = SAFE[lab]
        files.append(_write(f"01_threshold_counts_{safe}.csv",
                            counts[counts.dataset == lab]))
        files.append(_write(f"02_l1_composition_{safe}.csv",
                            comp[comp.dataset == lab]))
        files.append(_write(f"03_motif_matrix_{safe}.csv",
                            pd.concat([motif_dfs[(lab, g)]
                                       for g in THR_ORDER],
                                      ignore_index=True)))
        wide = overall[overall.dataset == lab].copy()
        files.append(_write(f"04_distribution_{safe}.csv", wide))
        files.append(_write(f"06_per_clock_{safe}.csv",
                            per[per.dataset == lab]))
    mean_cols = [c for c in overall.columns
                 if c not in ("dataset", "threshold", "gate")]
    mean_overall = (overall[overall.dataset.isin(["FAFB", "MCNS"])]
                    .groupby("threshold", as_index=False)[mean_cols].mean())
    mean_overall["dataset"] = "FAFB+MCNS"
    mean_overall["gate"] = mean_overall.threshold.map(GATE_LABEL)
    mean_overall["_thr"] = pd.Categorical(mean_overall.threshold, THR_ORDER,
                                          ordered=True)
    mean_overall = (mean_overall.sort_values("_thr")
                    .drop(columns="_thr")
                    [["dataset", "threshold", "gate"] + mean_cols])
    files.append(_write("05_distribution_fafb_mcns_mean.csv", mean_overall))
    files.append(_write("07_per_clock_fafb_mcns_mean.csv", mean))
    files.append(_write("08_rank_shift.csv", shift))
    files.append(_write("09_validation.csv", validation))

    #: rank stability between gates
    from scipy.stats import spearmanr
    spearman = []
    for a, b in (("syn3", "adj1"), ("adj1", "adj5"), ("syn3", "adj5")):
        x = mean[mean.threshold == a].set_index("clock_type")[
            f"{SORT_COL}_mean"]
        y = mean[mean.threshold == b].set_index("clock_type")[
            f"{SORT_COL}_mean"]
        pair = pd.concat([x, y], axis=1, keys=["a", "b"]).dropna()
        res = spearmanr(pair["a"], pair["b"])
        top_a = set(x.dropna().sort_values(ascending=False).head(10).index)
        top_b = set(y.dropna().sort_values(ascending=False).head(10).index)
        spearman.append({
            "a": a, "b": b,
            "n": int(len(pair)),
            "rho": float(res.statistic),
            "p": float(res.pvalue),
            "top10_overlap": float(len(top_a & top_b)),
        })
        log(f"[196] Spearman {a} vs {b}: rho={res.statistic:.3f}, "
            f"n={len(pair)}, top10={len(top_a & top_b)}/10")

    mean_overall = pd.read_csv(TABLES / "05_distribution_fafb_mcns_mean.csv")
    readme = _readme(overall, mean_overall, counts, mean, shift,
                     spearman, validation)
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    files.append(OUT / "README.md")
    log(f"[196]   README.md ({len(readme):,} bytes)")

    if not args.skip_figures:
        #: three-gate comparisons, FAFB+MCNS mean only
        _fig_motif(mean_overall)
        _fig_trend(mean_overall)
        _fig_heatmap(mean)
        _fig_rank(mean)
        #: main visualizations at the 1 % gate, FAFB+MCNS mean only
        _fig_1pct_motif(mean_overall)
        _fig_1pct_l1(mean_overall)
        _fig_1pct_per_clock(mean)
        _fig_1pct_heatmap(mean)
        files += (sorted(FIGURES.glob("*.png"))
                  + sorted(FIGURES.glob("*.svg"))
                  + sorted(COMPARISON.glob("*.png"))
                  + sorted(COMPARISON.glob("*.svg")))

    manifest = {
        "script": "analysis/196_clock_upstream_thresholds.py",
        "operation": "196 — upstream-gate sensitivity of the clock shell "
                     "distribution",
        "stamp": args.stamp,
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "parent": ["analysis/183_clock_upstream_2hop.py",
                   "analysis/187_clock_upstream_inhibition_wrap.py"],
        "gates": [{"key": k, "label": label, "ratio_gate": value,
                   "synapse_floor": m183.FLOOR}
                  for k, label, value in GATES],
        "figure_gate": "adj1",
        "figure_scope": "FAFB+MCNS mean only",
        "sort_metric": SORT_COL,
        "counts": _records(counts),
        "spearman": spearman,
        "validation": _records(validation),
        "files": [str(Path(p).relative_to(be.PROJECT)) for p in files],
        "file_digests": [
            {"path": str(Path(p).relative_to(be.PROJECT)),
             "sha256": cs.sha256(Path(p)),
             "bytes": Path(p).stat().st_size} for p in files],
        "caveat": "anatomy and transmitter identity, not physiology; "
                  "synapse weight is not functional strength; BANC "
                  "predicted NT is not used for the verdict",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-clock-upstream-2hop-thresholds")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    prov = be.provenance()

    m = mean_overall.set_index("threshold")
    c = counts.set_index(["dataset", "threshold"])

    def _p(t, col):
        return f"{100*float(m.loc[t, col]):.1f}"

    mo = mean_overall.set_index("threshold")

    def _delta(col):
        return 100*(float(mo.loc["adj5", col]) - float(mo.loc["adj1", col]))

    d_direct = _delta("L2_direct_all")
    d_all3 = _delta("L2_all3_all")
    d_eev = _delta("L2_EtoE_visual_all")
    d_eeo = _delta("L2_EtoE_other_all")
    rec = [
        f"# 196 — upstream-gate thresholds  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** How much do the layer-1 sign composition and the",
        "layer-2 motif distribution depend on the type-edge adjusted-ratio",
        "gate used in `187`?",
        "",
        "**Method.** The `183`/`187` L1/L2 construction rebuilt at three",
        "gates: ≥3 synapses with no ratio gate (`syn3`), >1 % adjusted ratio",
        "(`adj1`, the published version) and >5 % (`adj5`). NT majority is",
        "counted over the participating neurons per edge; shares are",
        "synapse-weighted, on the all-L2 and E/I denominators.",
        "",
        "**Counting basis.** Type-edge weight = Σ ≥3-synapse bodyId-pair",
        "weights. Motif share = Σ weight of its L2 rows / denominator. L2",
        "weight is the full type-edge weight, repeated across clock types",
        "sharing the via type, as in `187`. Route/neuron counts are",
        "reported but not the denominator.",
        "",
        "**Headline (FAFB+MCNS mean, all L2 weight).** Direct shell "
        f"**{_p('syn3', 'L2_direct_all')} / {_p('adj1', 'L2_direct_all')} / "
        f"{_p('adj5', 'L2_direct_all')} %** and all-three shell "
        f"**{_p('syn3', 'L2_all3_all')} / {_p('adj1', 'L2_all3_all')} / "
        f"{_p('adj5', 'L2_all3_all')} %** at syn3 / adj1 / adj5. L1 ACh "
        f"share **{_p('syn3', 'L1_E_share_all')} / "
        f"{_p('adj1', 'L1_E_share_all')} / {_p('adj5', 'L1_E_share_all')} %**.",
        "",
        "**What changes.** The aggregate stays in the same regime: the mean",
        "direct shell spans "
        f"{100*mean_overall.L2_direct_all.min():.1f}–"
        f"{100*mean_overall.L2_direct_all.max():.1f}% and the all-three "
        f"shell {100*mean_overall.L2_all3_all.min():.1f}–"
        f"{100*mean_overall.L2_all3_all.max():.1f}%. The 1%→5% move is the "
        f"largest: direct {d_direct:+.1f} pp, all-three {d_all3:+.1f} pp; "
        f"E→E visual {d_eev:+.1f} pp, E→E other {d_eeo:+.1f} pp.",
        "",
        "**Weight concentration.** At 1% only 29.0 / 21.8 / 35.8% of L1",
        "edges and 8.3 / 4.7 / 12.6% of L2 routes survive, while 81.2 /",
        "79.0 / 80.9% of L1 weight and 18.4 / 15.6 / 40.6% of L2 weight",
        "remain; the dropped edges are spread across motifs. At 5% the",
        "L2 weight mass is 2.6 / 1.9 / 3.6% of 3-syn.",
        "",
        "**Retention (FAFB / MCNS / BANC).** L1 edges retained at 1 % vs",
        "3-syn: "
        + " / ".join(f"{100*c.loc[(d, 'adj1'), 'L1_edge_retention']:.1f}%"
                     for d in ORDER)
        + "; at 5 %: "
        + " / ".join(f"{100*c.loc[(d, 'adj5'), 'L1_edge_retention']:.1f}%"
                     for d in ORDER)
        + ". L2 routes retained at 1 %: "
        + " / ".join(f"{100*c.loc[(d, 'adj1'), 'L2_route_retention']:.1f}%"
                     for d in ORDER)
        + "; at 5 %: "
        + " / ".join(f"{100*c.loc[(d, 'adj5'), 'L2_route_retention']:.1f}%"
                     for d in ORDER) + ".",
        "",
        "**Rank stability.** Spearman ρ across the 32 clock types (all-three",
        "+ modulatory, FAFB+MCNS mean): "
        + "; ".join(f"{s['a']}–{s['b']} {s['rho']:.3f}"
                    for s in spearman) + ". Top-10 overlap: "
        + "; ".join(f"{s['a']}–{s['b']} {s['top10_overlap']:.0f}/10"
                    for s in spearman) + ".",
        "",
        "**Validation.** The 1 % rebuild reproduces `183`'s L1 and L2 tables",
        "cell for cell and `187`'s motif-matrix weights; `09` records the",
        "checks. The aggregate is rebuilt and compared with the ignored",
        "parquet cache before use.",
        "",
        "**Visualizations.** The main figure set is rendered at the **1 %**",
        "gate (`figures/`): L2 motif distribution, L1 composition,",
        "per-clock stacked composition and per-clock all-three + modulatory",
        "heatmap. Rows and ranks are sorted by **all-three + modulatory**",
        "(I→E + I→I + E→I + Other = 1 − E→E). All figures show the",
        "**FAFB+MCNS mean only**; per-volume values remain in the tables.",
        "The three-gate comparisons are in `figures/comparison/`. Every",
        "figure is written as PNG **and** SVG (PPT-safe text, white",
        "background, no top or right spine, thin edge line per stacked",
        "row), and the per-clock composition bars fill the axis with no",
        "inter-row gap.",
        "",
        "**Caveats.** Anatomy, not physiology; synapse weight ≠ functional",
        "strength; the 5 % gate is a dominance filter, not absence of weaker",
        "routes; BANC predicted NT is excluded from the verdict.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/196_clock_upstream_thresholds.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[196] record: {record}")
    log("[196] DONE")


if __name__ == "__main__":
    main()
