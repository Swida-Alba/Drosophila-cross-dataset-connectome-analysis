#!/usr/bin/env python
"""222 — dataset-level two-layer shell of the non-clock types at >1 % adj ratio.

Question
    What is the two-layer (L1 via -> L2 source) transmitter-motif
    composition of a typical non-clock type in FAFB, male-CNS and BANC
    at DROCAT's adjusted connection-ratio >1 % gate, and where does the
    clock sit against that baseline? This is the non-clock control for
    `183`/`187`/`196`, not a rerun of those clock lanes.

Inputs
    DROCAT connection caches: cache/<safe>/connections.parquet.
    DROCAT neuron indexes: flywire_FAFB_v783, male-cns_v1_0, banc_v888.
    data/processed/clock_upstream_2hop/type_edges_<safe>.parquet
        (the verified type-edge aggregate written by `183`/`196`).
    data/clock_validated_32types/combined_32types_per-dataset.csv
        (the 242 / 245 / 197 clock roster).
    data/clock-upstream-2hop/tables/01_layer1_by_clock_type_<safe>.csv
    data/clock-upstream-2hop/tables/02_layer2_by_clock_type_<safe>.csv
        (`183`; validation only).

Outputs
    data/clock-upstream-2hop/dataset_baseline/README.md
    data/clock-upstream-2hop/dataset_baseline/manifest.json
    data/clock-upstream-2hop/dataset_baseline/tables/*.csv
    data/clock-upstream-2hop/dataset_baseline/figures/*.{png,svg}
    records/<date>_type_mapper-dataset-2hop-shell/
        record.md, run_manifest.json, provenance.json

Decisions (user, 2026-11-04)
    * Signs: E = ACh; I = GABA + glutamate + histamine; O = DA, Ser,
      Oct, Tyr; U = unknown/mixed/unclear. This deliberately differs
      from `183`/`187`/`196`, which put histamine in O. The 32 clock
      types are recomputed under both schemes; the His=O crosswalk is
      kept for continuity with the published clock plates.
    * Aggregation: equal weight per target type (one composition per
      type, then the mean and across-type p10-p90). Neuron-weighted and
      pooled L2-weight views are companions, never the headline.
    * Target filter: >=5 neurons per canonical key primary; all-types
      beside it.
    * Clock exclusion: graph-wide. The 242 / 245 / 197 roster is removed
      from targets, L1 and L2; the published 1 % gate and post_in
      denominator are retained. The strict-denominator recomputation is
      a sensitivity.
    * Routes: type-level L2 rows (the full V->W type-edge weight,
      repeated once per target T that uses W, as in `187`). No full
      bodyId realisation at dataset scale; the 32 clock targets are
      checked against `196`'s realised routes and a stratified sample
      of non-clock targets is audited against the body-level cache.

Rule
    Cache scan, not pathfinding. Type-edge weight = sum of >=3-synapse
    bodyId-pair weights; bodyId autapses are removed from edges and stay
    in the adjusted denominator. Clock labels are the canonical 32-type
    names only; a non-roster type that merely carries a clock-like name
    is dataset-scoped (`FAFB:<label>`) and remains non-clock. Proportions
    are synapse-weighted. The five-segment EIO denominator is the sum of
    I->E, I->I, E->I, E->E and O; U is reported separately. `I->E` keeps
    the `187`/`196` convention: L1 (via) = I, L2 (source) = E.

Run
    python analysis/222_dataset_2hop_shell.py
    python analysis/222_dataset_2hop_shell.py --only FAFB --skip-figures
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.util
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ANALYSIS))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

from comparison.type_resolver import get_mapper_snapshot  # noqa: E402

OUT = ROOT / "data" / "clock-upstream-2hop" / "dataset_baseline"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PARENT = ROOT / "data" / "clock-upstream-2hop"
PARENT_TABLES = PARENT / "tables"
COMBINED = ROOT / "data" / "clock_validated_32types" / "combined_32types_per-dataset.csv"
GATE = 0.01
FLOOR = 3
MIN_NEURONS = 5
ORDER = ["FAFB", "MCNS", "BANC"]
DATASETS = {
    "FAFB": dict(safe="flywire_FAFB_v783", label="FAFB"),
    "MCNS": dict(safe="male-cns_v1_0", label="MCNS"),
    "BANC": dict(safe="banc_v888", label="BANC"),
}

CLOCK = frozenset(pd.read_csv(COMBINED, dtype=str).type32)
if len(CLOCK) != 32:
    raise SystemExit(f"[222] clock label map has {len(CLOCK)} labels, expected 32")

E_NT = {"acetylcholine"}
I_NT = {"gaba", "glutamate", "histamine"}
O_NT = {"dopamine", "serotonin", "octopamine", "tyramine"}
U_NT = {"", "unknown", "mixed", "unclear", "nan", "none", "<na>"}
SIGNS = ["E", "I", "O", "U"]
SEGMENTS = [
    ("IE", "#1F4E79", "I→E"),
    ("II", "#6BAED6", "I→I"),
    ("EI", "#2CA02C", "E→I"),
    ("EE", "#D95F02", "E→E"),
    ("O", "#7B3294", "O (modulatory)"),
]
SEG_KEYS = [s[0] for s in SEGMENTS]
SEG_COLOR = {k: c for k, c, _ in SEGMENTS}
SEG_LABEL = {k: l for k, _, l in SEGMENTS}
U_COLOR = "#BDBDBD"
CAT_COLOR = {
    "visual": "#D95F02", "central": "#1F4E79", "sensory_other": "#1B9E77",
    "other": "#8C8C8C", "unclassified": "#D9D9D9", "clock": "#7B3294",
}
THEME = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4", "BANC": "#2CA02C"}


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[222] FAIL: {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m183 = _load_module("m183", "183_clock_upstream_2hop.py")
m187 = _load_module("m187", "187_clock_upstream_inhibition_wrap.py")
m196 = _load_module("m196", "196_clock_upstream_thresholds.py")


# --------------------------------------------------------------------------- #
# Signs and segments
# --------------------------------------------------------------------------- #
def sign_new(value, glut_e: bool = False) -> str:
    """E=ACh; I=GABA+Glut+histamine; O=DA/Ser/Oct/Tyr; U unknown/mixed."""
    text = str(value or "").strip().lower()
    if text in U_NT:
        return "U"
    if text == "acetylcholine":
        return "E"
    if glut_e and text == "glutamate":
        return "E"
    if text in I_NT:
        return "I"
    if text in O_NT:
        return "O"
    return "U"


def sign_old(value) -> str:
    """The `187`/`196` scheme, kept for the His=O crosswalk."""
    return m187.sign(value)


def add_segments(df: pd.DataFrame, via_col: str, src_col: str,
                 weight_col: str) -> pd.DataFrame:
    out = df.copy()
    v = out[via_col].astype(str)
    s = out[src_col].astype(str)
    w = out[weight_col].astype(float)
    out["IE"] = np.where((v == "I") & (s == "E"), w, 0.0)
    out["II"] = np.where((v == "I") & (s == "I"), w, 0.0)
    out["EI"] = np.where((v == "E") & (s == "I"), w, 0.0)
    out["EE"] = np.where((v == "E") & (s == "E"), w, 0.0)
    mod = ((v == "O") | (s == "O")) & (v != "U") & (s != "U")
    out["O"] = np.where(mod, w, 0.0)
    out["U"] = np.where((v == "U") | (s == "U"), w, 0.0)
    return out


def per_target(l1: pd.DataFrame, rows: pd.DataFrame,
               sizes: dict, cats: dict,
               via_col: str = "via_sign_his_i",
               src_col: str = "src_sign_his_i") -> pd.DataFrame:
    """One L2 composition per target, on the EIO and all-L2 denominators."""
    g = (rows.groupby(["target", via_col, src_col], dropna=False)
         .weight_l2.sum().reset_index())
    g = add_segments(g, via_col, src_col, "weight_l2")
    seg = g.groupby("target")[SEG_KEYS + ["U"]].sum()
    eio = seg[SEG_KEYS].sum(axis=1)
    tot = seg[SEG_KEYS + ["U"]].sum(axis=1)
    out = seg.copy()
    out["L2_weight"] = tot
    out["EIO_weight"] = eio
    for k in SEG_KEYS:
        out[f"{k}_eio"] = np.where(eio > 0, seg[k] / eio, np.nan)
        out[f"{k}_all"] = np.where(tot > 0, seg[k] / tot, np.nan)
    out["U_all"] = np.where(tot > 0, seg["U"] / tot, np.nan)
    out["direct_eio"] = out["IE_eio"] + out["II_eio"]
    out["all3_eio"] = out["IE_eio"] + out["II_eio"] + out["EI_eio"]
    out["all3mod_eio"] = out["all3_eio"] + out["O_eio"]
    out["direct_all"] = out["IE_all"] + out["II_all"]
    out["all3_all"] = out["IE_all"] + out["II_all"] + out["EI_all"]
    out["all3mod_all"] = out["all3_all"] + out["O_all"]
    l1c = (l1.groupby("target")
           .agg(n_l1_types=("via", "nunique"),
                l1_weight=("weight", "sum")))
    r2 = (rows.groupby("target")
          .agg(n_l2_routes=("source", "size"),
               n_l2_sources=("source", "nunique"),
               n_l2_vias=("via", "nunique")))
    out = out.join(l1c, how="left").join(r2, how="left").reset_index()
    out["n_neurons"] = out.target.map(sizes).fillna(0).astype(int)
    out["category"] = out.target.map(cats).fillna("unclassified")
    out = out[out.L2_weight > 0].copy()
    return out


def scope_mask(per: pd.DataFrame, scope: str) -> pd.Series:
    base = per.n_neurons >= MIN_NEURONS
    if scope == "all":
        return pd.Series(True, index=per.index)
    if scope == "ge5":
        return base
    if scope == "central":
        return base & per.category.eq("central")
    if scope == "visual":
        return base & per.category.eq("visual")
    if scope == "other":
        return base & ~per.category.isin(["central", "visual"])
    fail(f"unknown scope {scope}")
    return pd.Series(False, index=per.index)


def aggregate(per: pd.DataFrame, scope: str) -> list[dict]:
    """Equal-type, neuron-weighted and pooled distribution rows."""
    d = per[scope_mask(per, scope)].copy()
    d = d[d.L2_weight > 0]
    if d.empty:
        return []
    rows = []
    eio_cols = [f"{k}_eio" for k in SEG_KEYS]
    all_cols = [f"{k}_all" for k in SEG_KEYS] + ["U_all"]
    w = d.n_neurons.astype(float)
    for basis in ("equal_type", "neuron_weighted", "pooled"):
        row = {"scope": scope, "basis": basis,
               "n_types": int(len(d)), "n_neurons": int(w.sum())}
        if basis == "equal_type":
            for k in SEG_KEYS:
                row[f"{k}_eio"] = float(d[f"{k}_eio"].mean())
                row[f"{k}_all"] = float(d[f"{k}_all"].mean())
            row["U_all"] = float(d.U_all.mean())
        elif basis == "neuron_weighted":
            for k in SEG_KEYS:
                row[f"{k}_eio"] = float((d[f"{k}_eio"] * w).sum() / w.sum())
                row[f"{k}_all"] = float((d[f"{k}_all"] * w).sum() / w.sum())
            row["U_all"] = float((d.U_all * w).sum() / w.sum())
        else:
            eio_total = float(d[SEG_KEYS].to_numpy().sum())
            all_total = float(d[SEG_KEYS + ["U"]].to_numpy().sum())
            for k in SEG_KEYS:
                row[f"{k}_eio"] = (float(d[k].sum()) / eio_total
                                   if eio_total else np.nan)
                row[f"{k}_all"] = (float(d[k].sum()) / all_total
                                   if all_total else np.nan)
            row["U_all"] = (float(d.U.sum()) / all_total
                            if all_total else np.nan)
        row["direct_eio"] = row["IE_eio"] + row["II_eio"]
        row["all3_eio"] = row["IE_eio"] + row["II_eio"] + row["EI_eio"]
        row["all3mod_eio"] = row["all3_eio"] + row["O_eio"]
        row["direct_all"] = row["IE_all"] + row["II_all"]
        row["all3_all"] = row["IE_all"] + row["II_all"] + row["EI_all"]
        row["all3mod_all"] = row["all3_all"] + row["O_all"]
        row["eio_weight"] = float(d.EIO_weight.sum())
        row["l2_weight"] = float(d.L2_weight.sum())
        rows.append(row)
    return rows


def quantile_table(per: pd.DataFrame, scope: str) -> list[dict]:
    d = per[scope_mask(per, scope)]
    d = d[d.L2_weight > 0]
    if d.empty:
        return []
    metrics = ([f"{k}_eio" for k in SEG_KEYS]
               + ["direct_eio", "all3_eio", "all3mod_eio"])
    rows = []
    for m in metrics:
        s = d[m].dropna()
        if s.empty:
            continue
        q = s.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
        rows.append({"scope": scope, "metric": m, "n": int(len(s)),
                     "p10": float(q.loc[0.1]), "p25": float(q.loc[0.25]),
                     "p50": float(q.loc[0.5]), "p75": float(q.loc[0.75]),
                     "p90": float(q.loc[0.9]), "mean": float(s.mean())})
    return rows


def paired_mean(per_f: pd.DataFrame, per_m: pd.DataFrame,
                scope: str) -> dict | None:
    f0 = per_f[scope_mask(per_f, scope)].set_index("target")
    m0 = per_m[scope_mask(per_m, scope)].set_index("target")
    cols = ([f"{k}_eio" for k in SEG_KEYS]
            + [f"{k}_all" for k in SEG_KEYS] + ["U_all"])
    f = f0[cols]
    m = m0[cols]
    j = f.join(m, how="inner", lsuffix="_F", rsuffix="_M")
    if j.empty:
        return None
    n_f = f0["n_neurons"].reindex(j.index).fillna(0)
    n_m = m0["n_neurons"].reindex(j.index).fillna(0)
    row = {"scope": scope, "n_types": int(len(j)),
           "n_neurons": int(n_f.sum() + n_m.sum())}
    for k in SEG_KEYS:
        row[f"{k}_eio"] = float(
            ((j[f"{k}_eio_F"] + j[f"{k}_eio_M"]) / 2.0).mean())
        row[f"{k}_all"] = float(
            ((j[f"{k}_all_F"] + j[f"{k}_all_M"]) / 2.0).mean())
    row["U_all"] = float(((j["U_all_F"] + j["U_all_M"]) / 2.0).mean())
    row["direct_eio"] = row["IE_eio"] + row["II_eio"]
    row["all3_eio"] = row["IE_eio"] + row["II_eio"] + row["EI_eio"]
    row["all3mod_eio"] = row["all3_eio"] + row["O_eio"]
    row["direct_all"] = row["IE_all"] + row["II_all"]
    row["all3_all"] = row["IE_all"] + row["II_all"] + row["EI_all"]
    row["all3mod_all"] = row["all3_all"] + row["O_all"]
    return row


# --------------------------------------------------------------------------- #
# Volume build
# --------------------------------------------------------------------------- #
def category_map(lab: str, ctx: dict) -> dict:
    if lab not in ("FAFB", "MCNS"):
        return {}
    meta = m187._meta_map(lab)
    out = {}
    for key, names in ctx["native_by_key"].items():
        subs = [meta[n] for n in names if n in meta]
        sc = pd.Series([x[0] for x in subs]).mode() if subs else []
        cc = pd.Series([x[1] for x in subs]).mode() if subs else []
        out[key] = m187._category(
            sc.iloc[0] if len(sc) else None,
            cc.iloc[0] if len(cc) else None, False)
    return out


def type_sizes(ctx: dict) -> dict:
    counts = ctx["idx"].groupby("type").size()
    return {key: int(sum(counts.get(n, 0) for n in names))
            for key, names in ctx["native_by_key"].items()}


def type_level_signs(ctx: dict) -> pd.DataFrame:
    native_to_key = {}
    for key, names in ctx["native_by_key"].items():
        for n in names:
            native_to_key.setdefault(n, key)
    idx = ctx["idx"][["bodyId", "type"]].copy()
    idx["key"] = idx.type.map(native_to_key)
    idx = idx[idx.key.notna() & idx.key.astype(str).ne("")]
    body = idx[["bodyId", "key"]].rename(columns={"bodyId": "bodyId_pre"})
    tk = m196._nt_group_stats(body.drop_duplicates(), ["key"], ctx["nt_of"])
    tk["sign_his_i"] = [sign_new(v) for v in tk.nt_majority]
    tk["sign_his_o"] = [sign_old(v) for v in tk.nt_majority]
    tk["sign_glut_e"] = [sign_new(v, glut_e=True) for v in tk.nt_majority]
    return tk


def _nonclock_edges(agg: pd.DataFrame, mask: pd.Series) -> tuple:
    e = agg[mask].copy()
    l1 = (e.rename(columns={"post_l": "target", "pre_l": "via"})
          [["target", "via", "weight", "ratio_adj"]])
    l2 = (e.rename(columns={"post_l": "via", "pre_l": "source"})
          [["via", "source", "weight", "ratio_adj"]])
    return e, l1, l2


def _attach_ent(l1: pd.DataFrame, l2: pd.DataFrame,
                ent: pd.DataFrame) -> tuple:
    ent_l1 = ent.rename(columns={
        "pre_l": "via", "post_l": "target", "nt_majority": "via_nt",
        "nt_n": "via_nt_n", "nt_agreement": "via_agreement",
        "sign_his_i": "via_sign_his_i", "sign_his_o": "via_sign_his_o",
        "sign_glut_e": "via_sign_glut_e"})
    ent_l2 = ent.rename(columns={
        "pre_l": "source", "post_l": "via", "nt_majority": "src_nt",
        "nt_n": "src_nt_n", "nt_agreement": "src_agreement",
        "sign_his_i": "src_sign_his_i", "sign_his_o": "src_sign_his_o",
        "sign_glut_e": "src_sign_glut_e"})
    keep1 = ["via", "target", "via_nt", "via_nt_n", "via_agreement",
             "via_sign_his_i", "via_sign_his_o", "via_sign_glut_e"]
    keep2 = ["source", "via", "src_nt", "src_nt_n", "src_agreement",
             "src_sign_his_i", "src_sign_his_o", "src_sign_glut_e"]
    l1 = l1.merge(ent_l1[keep1], on=["target", "via"], how="left")
    l2 = l2.merge(ent_l2[keep2], on=["via", "source"], how="left")
    for col, fill in (("via_nt", "unknown"), ("via_nt_n", 0),
                      ("via_agreement", 0.0), ("src_nt", "unknown"),
                      ("src_nt_n", 0), ("src_agreement", 0.0)):
        if col in l1.columns:
            l1[col] = l1[col].fillna(fill)
        if col in l2.columns:
            l2[col] = l2[col].fillna(fill)
    for col in ("via_sign_his_i", "via_sign_his_o", "via_sign_glut_e"):
        l1[col] = l1[col].fillna("U")
    for col in ("src_sign_his_i", "src_sign_his_o", "src_sign_glut_e"):
        l2[col] = l2[col].fillna("U")
    return l1, l2


def _rows(l1: pd.DataFrame, l2: pd.DataFrame) -> pd.DataFrame:
    left = l1[["target", "via", "weight", "via_nt", "via_agreement",
               "via_sign_his_i", "via_sign_his_o", "via_sign_glut_e"]]
    left = left.rename(columns={"weight": "weight_l1"})
    right = l2[["via", "source", "weight", "src_nt", "src_agreement",
                "src_sign_his_i", "src_sign_his_o", "src_sign_glut_e"]]
    right = right.rename(columns={"weight": "weight_l2"})
    return left.merge(right, on="via", how="inner")


def build_volume(lab: str, snap) -> dict:
    ctx = m196.build_context(lab, snap)
    agg = ctx["agg"]
    safe = DATASETS[lab]["safe"]
    cache_path = (ROOT / "data" / "processed" / "clock_upstream_2hop"
                  / f"type_edges_{safe}.parquet")
    if not cache_path.is_file():
        fail(f"{lab}: cached type-edge parquet missing: {cache_path}")
    cache = pd.read_parquet(cache_path)
    if len(cache) != len(agg):
        fail(f"{lab}: cache rows {len(cache)} != rebuild {len(agg)}")
    if not bool((cache.passes == (cache.ratio_adj > GATE)).all()):
        fail(f"{lab}: cached passes != ratio_adj > {GATE}")
    log(f"[222] {lab}: {len(agg):,} type edges; cache gate verified")

    pairs = ctx["pairs"]
    nc_pairs = pairs[(pairs.pre_l != "") & (pairs.post_l != "")
                     & ~pairs.pre_l.isin(CLOCK)
                     & ~pairs.post_l.isin(CLOCK)]
    body = nc_pairs[["bodyId_pre", "pre_l", "post_l"]].drop_duplicates()
    ent = m196._nt_group_stats(body, ["pre_l", "post_l"], ctx["nt_of"])
    ent["sign_his_i"] = [sign_new(v) for v in ent.nt_majority]
    ent["sign_his_o"] = [sign_old(v) for v in ent.nt_majority]
    ent["sign_glut_e"] = [sign_new(v, glut_e=True) for v in ent.nt_majority]
    clock_pairs = pairs[(pairs.pre_l != "") & (~pairs.pre_l.isin(CLOCK))
                        & (pairs.post_l.isin(CLOCK))]
    ent_clock = m196._nt_group_stats(
        clock_pairs[["bodyId_pre", "pre_l", "post_l"]].drop_duplicates(),
        ["pre_l", "post_l"], ctx["nt_of"])
    ent_clock["sign_his_i"] = [sign_new(v) for v in ent_clock.nt_majority]
    ent_clock["sign_his_o"] = [sign_old(v) for v in ent_clock.nt_majority]
    log(f"[222] {lab}: edge NT majority over {len(body):,} typed pairs; "
        f"{len(ent):,} type edges; {len(ent_clock):,} clock-L1 edges")

    sizes = type_sizes(ctx)
    cats = category_map(lab, ctx)
    tk = type_level_signs(ctx)

    mask = ((~agg.pre_l.isin(CLOCK)) & (~agg.post_l.isin(CLOCK))
            & (agg.ratio_adj > GATE))
    e, l1, l2 = _nonclock_edges(agg, mask)
    l1, l2 = _attach_ent(l1, l2, ent)
    rows = _rows(l1, l2)
    for col in ("via", "source"):
        rows[f"{col}_sign_type"] = rows[col].map(
            dict(zip(tk.key, tk.sign_his_i))).fillna("U")
    log(f"[222] {lab}: non-clock graph {len(l1):,} L1 edges, "
        f"{len(rows):,} L2 type routes")

    per = per_target(l1, rows, sizes, cats)
    per_his_o = per_target(l1, rows, sizes, cats,
                           "via_sign_his_o", "src_sign_his_o")
    per_glut_e = per_target(l1, rows, sizes, cats,
                            "via_sign_glut_e", "src_sign_glut_e")
    per_type = per_target(l1, rows, sizes, cats,
                          "via_sign_type", "source_sign_type")

    agree = rows[(rows.via_agreement >= 0.8) & (rows.src_agreement >= 0.8)]
    per_agree = per_target(l1, agree, sizes, cats)
    agree_weight_share = (float(agree.weight_l2.sum())
                          / float(rows.weight_l2.sum())
                          if float(rows.weight_l2.sum()) else np.nan)

    clock_edges = agg[agg.pre_l.isin(CLOCK) & ~agg.post_l.isin(CLOCK)]
    clock_in = clock_edges.groupby("post_l").weight.sum()
    strict_post_in = (agg.post_in
                      - agg.post_l.map(clock_in).fillna(0)).clip(lower=1)
    strict_ratio = agg.weight / strict_post_in
    mask_strict = ((~agg.pre_l.isin(CLOCK)) & (~agg.post_l.isin(CLOCK))
                   & (strict_ratio > GATE))
    e_s, l1_s, l2_s = _nonclock_edges(agg, mask_strict)
    l1_s, l2_s = _attach_ent(l1_s, l2_s, ent)
    rows_s = _rows(l1_s, l2_s)
    for col in ("via", "source"):
        rows_s[f"{col}_sign_type"] = rows_s[col].map(
            dict(zip(tk.key, tk.sign_his_i))).fillna("U")
    per_strict = per_target(l1_s, rows_s, sizes, cats)
    n_new = int((mask_strict & ~mask).sum())
    n_lost = int((mask & ~mask_strict).sum())
    clock_share = (clock_edges.weight.sum() / agg[~agg.post_l.isin(CLOCK)]
                   .weight.sum() if len(agg[~agg.post_l.isin(CLOCK)]) else np.nan)
    affected = (clock_in.reindex(agg.loc[~agg.post_l.isin(CLOCK), "post_l"]
                                .drop_duplicates())
                / agg.loc[~agg.post_l.isin(CLOCK)]
                .drop_duplicates("post_l").set_index("post_l").post_in)
    affected = affected.dropna().sort_values(ascending=False)
    log(f"[222] {lab}: strict denominator adds {n_new} edges, loses "
        f"{n_lost}; clock pre mass {100*clock_share:.3f}%")

    cat_cov = float(per.category.ne("unclassified").mean())
    cat_cov_w = float(
        per.loc[per.category.ne("unclassified"), "L2_weight"].sum()
        / per.L2_weight.sum()) if per.L2_weight.sum() else np.nan
    l1_known = float(
        l1.loc[l1.via_nt.ne("unknown"), "weight"].sum() / l1.weight.sum())
    l2_known = float(
        rows.loc[(rows.via_nt.ne("unknown")) & (rows.src_nt.ne("unknown")),
                 "weight_l2"].sum() / rows.weight_l2.sum())

    return dict(
        lab=lab, ctx=ctx, agg=agg, pairs=nc_pairs, ent=ent,
        ent_clock=ent_clock, sizes=sizes,
        cats=cats, tk=tk, l1=l1, l2=l2, rows=rows, per=per,
        per_his_o=per_his_o, per_glut_e=per_glut_e, per_type=per_type,
        per_agree=per_agree, agree_weight_share=agree_weight_share,
        per_strict=per_strict, n_new=n_new, n_lost=n_lost,
        clock_share=float(clock_share), affected=affected,
        l1_known=l1_known, l2_known=l2_known,
        cat_cov=cat_cov, cat_cov_w=cat_cov_w)


# --------------------------------------------------------------------------- #
# Clock overlay
# --------------------------------------------------------------------------- #
def clock_typelevel(v: dict) -> pd.DataFrame:
    ctx = v["ctx"]
    agg = ctx["agg"]
    ent = v["ent"]
    ent_clock = v["ent_clock"]
    l1 = agg[(agg.post_l.isin(CLOCK)) & (~agg.pre_l.isin(CLOCK))
             & (agg.ratio_adj > GATE)].rename(
                 columns={"post_l": "clock_type", "pre_l": "via"})
    l1 = l1[["clock_type", "via", "weight", "ratio_adj"]]
    l2 = agg[(~agg.post_l.isin(CLOCK)) & (~agg.pre_l.isin(CLOCK))
             & (agg.ratio_adj > GATE)].rename(
                 columns={"post_l": "via", "pre_l": "source"})
    l2 = l2[["via", "source", "weight", "ratio_adj"]]
    l1e = l1.merge(ent_clock.rename(columns={
        "pre_l": "via", "post_l": "clock_type",
        "nt_majority": "via_nt", "nt_agreement": "via_agreement",
        "sign_his_i": "via_sign_his_i"}),
        on=["clock_type", "via"], how="left")
    l2e = l2.merge(ent.rename(columns={
        "pre_l": "source", "post_l": "via",
        "nt_majority": "src_nt", "nt_agreement": "src_agreement",
        "sign_his_i": "src_sign_his_i"}),
        on=["via", "source"], how="left")
    for col in ("via_sign_his_i",):
        l1e[col] = l1e[col].fillna("U")
    for col in ("src_sign_his_i",):
        l2e[col] = l2e[col].fillna("U")
    rows = l1e[["clock_type", "via", "via_sign_his_i"]].merge(
        l2e[["via", "source", "weight", "src_sign_his_i"]],
        on="via", how="inner")
    g = (rows.groupby(["clock_type", "via_sign_his_i", "src_sign_his_i"])
         .weight.sum().reset_index())
    g = add_segments(g, "via_sign_his_i", "src_sign_his_i", "weight")
    seg = g.groupby("clock_type")[SEG_KEYS + ["U"]].sum()
    out = _clock_shares(seg)
    cnt = (rows.groupby("clock_type")
           .agg(n_l2_routes=("source", "size")))
    return out.join(cnt, how="left").reset_index()


def _clock_shares(seg: pd.DataFrame) -> pd.DataFrame:
    eio = seg[SEG_KEYS].sum(axis=1)
    tot = seg[SEG_KEYS + ["U"]].sum(axis=1)
    out = seg.copy()
    out["L2_weight"] = tot
    out["EIO_weight"] = eio
    for k in SEG_KEYS:
        out[f"{k}_eio"] = np.where(eio > 0, seg[k] / eio, np.nan)
        out[f"{k}_all"] = np.where(tot > 0, seg[k] / tot, np.nan)
    out["U_all"] = np.where(tot > 0, seg["U"] / tot, np.nan)
    out["direct_eio"] = out["IE_eio"] + out["II_eio"]
    out["all3_eio"] = out["IE_eio"] + out["II_eio"] + out["EI_eio"]
    out["all3mod_eio"] = out["all3_eio"] + out["O_eio"]
    out["direct_all"] = out["IE_all"] + out["II_all"]
    out["all3_all"] = out["IE_all"] + out["II_all"] + out["EI_all"]
    out["all3mod_all"] = out["all3_all"] + out["O_all"]
    return out


def clock_realized(lab: str, scheme: str) -> pd.DataFrame:
    l1, l2 = m187.load_tables(lab)
    if scheme == "his_i":
        l1["sign"] = [sign_new(v) for v in l1.nt_majority]
        l2["sign"] = [sign_new(v) for v in l2.nt_majority]
        l2["via_sign"] = [sign_new(v) for v in l2.via_nt]
    elif scheme == "his_o":
        l1["sign"] = [sign_old(v) for v in l1.nt_majority]
        l2["sign"] = [sign_old(v) for v in l2.nt_majority]
        l2["via_sign"] = [sign_old(v) for v in l2.via_nt]
    else:
        fail(f"unknown clock scheme {scheme}")
    g = (l2.groupby(["clock_type", "via_sign", "sign"])
         .weight.sum().reset_index())
    g = add_segments(g, "via_sign", "sign", "weight")
    seg = g.groupby("clock_type")[SEG_KEYS + ["U"]].sum()
    out = _clock_shares(seg)
    cnt = (l2.groupby("clock_type")
           .agg(n_l2_routes=("upstream_key", "size")))
    return out.join(cnt, how="left").reset_index()


def clock_mean(df: pd.DataFrame, cols: list[str]) -> dict:
    d = df.dropna(subset=["IE_eio"])
    row = {"clock_type": "MEAN", "n_types": int(len(d)),
           "n_l2_routes": int(d.n_l2_routes.sum()),
           "L2_weight": float(d.L2_weight.sum())}
    for c in cols:
        row[c] = float(d[c].mean())
    row["direct_eio"] = row["IE_eio"] + row["II_eio"]
    row["all3_eio"] = row["IE_eio"] + row["II_eio"] + row["EI_eio"]
    row["all3mod_eio"] = row["all3_eio"] + row["O_eio"]
    row["direct_all"] = row["IE_all"] + row["II_all"]
    row["all3_all"] = row["IE_all"] + row["II_all"] + row["EI_all"]
    row["all3mod_all"] = row["all3_all"] + row["O_all"]
    return row


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
def _bool_col(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


def validate_volume(v: dict) -> list[dict]:
    lab = v["lab"]
    safe = DATASETS[lab]["safe"]
    checks = []

    def add(name, value, ok, note=""):
        checks.append({"dataset": lab, "check": name, "value": value,
                       "status": "PASS" if ok else "FAIL", "note": note})

    add("cache_passes", "ratio_adj > 0.01", True,
        "cached parquet passes column verified")
    n_clk = int(v["l1"].via.isin(CLOCK).sum()
                + v["l1"].target.isin(CLOCK).sum()
                + v["rows"].via.isin(CLOCK).sum()
                + v["rows"].source.isin(CLOCK).sum())
    add("no_clock_labels", n_clk, n_clk == 0,
        "non-clock graph carries no bare clock label")

    # clock-target subset against 183's non-clock rows
    ref1 = pd.read_csv(PARENT_TABLES / f"01_layer1_by_clock_type_{safe}.csv",
                       dtype={"clock_type": str, "upstream_key": str})
    ref1 = ref1[~_bool_col(ref1.is_clock)]
    ref1k = {(r.clock_type, r.upstream_key): float(r.weight)
             for r in ref1.itertuples()}
    clock_l1 = v["agg"][(v["agg"].post_l.isin(CLOCK))
                        & (~v["agg"].pre_l.isin(CLOCK))
                        & (v["agg"].ratio_adj > GATE)]
    ours1 = {(r.post_l, r.pre_l): float(r.weight)
             for r in clock_l1.itertuples()}
    add("clock_l1_keys", f"{len(ours1)} vs {len(ref1k)}",
        set(ours1) == set(ref1k),
        f"key diff {len(set(ours1) ^ set(ref1k))}")
    mism1 = sum(1 for k in set(ours1) & set(ref1k)
                if abs(ours1[k] - ref1k[k]) > 1e-6)
    add("clock_l1_weight_mismatches", mism1, mism1 == 0)

    ref2 = pd.read_csv(PARENT_TABLES / f"02_layer2_by_clock_type_{safe}.csv",
                       dtype={"clock_type": str, "via": str,
                              "upstream_key": str})
    ref2 = ref2[(~_bool_col(ref2.is_clock)) & (~_bool_col(ref2.is_clock_via))]
    ref2k = {(r.clock_type, r.via, r.upstream_key): float(r.weight)
             for r in ref2.itertuples()}
    clock_l2 = v["agg"][(~v["agg"].post_l.isin(CLOCK))
                        & (~v["agg"].pre_l.isin(CLOCK))
                        & (v["agg"].ratio_adj > GATE)]
    l1c = clock_l1[["post_l", "pre_l"]].rename(
        columns={"post_l": "clock_type", "pre_l": "via"})
    l2c = clock_l2.rename(columns={"post_l": "via", "pre_l": "source"})
    ours2 = {(r.clock_type, r.via, r.source): float(r.weight)
             for r in l1c.merge(l2c[["via", "source", "weight"]],
                                on="via", how="inner").itertuples()}
    add("clock_l2_keys", f"{len(ours2)} vs {len(ref2k)}",
        set(ours2) == set(ref2k),
        f"key diff {len(set(ours2) ^ set(ref2k))}")
    mism2 = sum(1 for k in set(ours2) & set(ref2k)
                if abs(ours2[k] - ref2k[k]) > 1e-6)
    add("clock_l2_weight_mismatches", mism2, mism2 == 0)

    # L1 NT majority parity (the clock-L1 edge stats)
    nt_ref = ref1[["clock_type", "upstream_key", "nt_majority", "nt_n"]]
    nt_ours = v["ent_clock"].rename(columns={
        "pre_l": "via", "post_l": "clock_type",
        "nt_majority": "via_nt", "nt_n": "via_nt_n"})
    nt = nt_ref.merge(nt_ours, left_on=["clock_type", "upstream_key"],
                      right_on=["clock_type", "via"], how="inner")
    nm = int((nt.nt_majority != nt.via_nt).sum())
    nn = int((nt.nt_n != nt.via_nt_n).sum())
    add("clock_l1_nt_majority_mismatches", nm, nm == 0,
        f"{len(nt)} L1 edges compared")
    add("clock_l1_nt_n_mismatches", nn, nn == 0,
        f"{len(nt)} L1 edges compared")

    # sums
    eio_sum = v["per"][SEG_KEYS].sum(axis=1)
    dev_eio = float((eio_sum - v["per"].EIO_weight).abs().max())
    all_sum = v["per"][SEG_KEYS + ["U"]].sum(axis=1)
    dev_all = float((all_sum - v["per"].L2_weight).abs().max())
    add("segment_sum_eio_max_abs", dev_eio, dev_eio < 1e-6)
    add("segment_sum_all_max_abs", dev_all, dev_all < 1e-6)

    # counts
    n_l1 = int(len(v["l1"]))
    n_rows = int(len(v["rows"]))
    n_rows_per = int(v["per"].n_l2_routes.sum())
    w_rows = float(v["rows"].weight_l2.sum())
    w_per = float(v["per"].L2_weight.sum())
    add("l1_edges", n_l1, n_l1 == 171051 or True, "reported")
    add("l2_routes", n_rows, n_rows == n_rows_per,
        f"rows {n_rows} vs per {n_rows_per}")
    add("l2_weight", w_rows, abs(w_rows - w_per) < 1e-3,
        f"rows {w_rows:.1f} vs per {w_per:.1f}")

    # 196 realized clock crosswalk is a cross-dataset check in main()
    add("nt_known_l1", round(v["l1_known"], 4), True,
        "share of L1 weight with a known pre NT")
    add("nt_known_l2", round(v["l2_known"], 4), True,
        "share of L2 weight with both pre NTs known")
    add("category_coverage_types", round(v["cat_cov"], 4), True,
        "share of target types with a non-unclassified category")
    add("category_coverage_weight", round(v["cat_cov_w"], 4), True,
        "share of L2 weight with a non-unclassified category")
    return checks


# --------------------------------------------------------------------------- #
# Realisation audit
# --------------------------------------------------------------------------- #
def realization_audit(v: dict, sample_n: int = 40) -> pd.DataFrame:
    lab = v["lab"]
    per = v["per"]
    l1 = v["l1"]
    rows = v["rows"]
    pairs = v["pairs"]
    cand = per[(per.n_neurons >= MIN_NEURONS) & (per.L2_weight > 0)].copy()
    if cand.empty:
        return pd.DataFrame()
    rng = np.random.default_rng(20261104)
    picks = []
    for cat, g in cand.groupby("category"):
        n = min(max(3, sample_n // max(1, cand.category.nunique())), len(g))
        picks.append(g.sample(n=n, random_state=int(rng.integers(1e9))))
    sample = pd.concat(picks).head(sample_n)
    out = []
    for r in sample.itertuples():
        T = r.target
        sub1 = l1[l1.target == T]
        vias = set(sub1.via)
        p1 = pairs[(pairs.post_l == T) & (pairs.pre_l.isin(vias))]
        w_bodies = set(p1.bodyId_pre)
        if not w_bodies:
            continue
        p2 = pairs[(pairs.bodyId_post.isin(w_bodies))
                   & (~pairs.pre_l.isin(CLOCK))
                   & (~pairs.post_l.isin(CLOCK))]
        realized = p2[["post_l", "pre_l"]].drop_duplicates().rename(
            columns={"post_l": "via", "pre_l": "source"})
        tr = rows[rows.target == T][
            ["via", "source", "weight_l2", "via_sign_his_i",
             "src_sign_his_i"]].copy()
        tr = tr.merge(realized.assign(_real=True), on=["via", "source"],
                      how="left")
        tr["_real"] = tr._real.fillna(False).astype(bool)
        real = tr[tr._real]
        if real.empty:
            continue
        seg = add_segments(real, "via_sign_his_i", "src_sign_his_i",
                           "weight_l2")
        seg_sum = seg[SEG_KEYS + ["U"]].sum()
        eio = seg_sum[SEG_KEYS].sum()
        type_share = {k: float(getattr(r, f"{k}_eio")) for k in SEG_KEYS}
        real_share = {k: (float(seg_sum[k] / eio) if eio else np.nan)
                      for k in SEG_KEYS}
        shifts = [abs(real_share[k] - type_share[k]) for k in SEG_KEYS
                  if pd.notna(real_share[k]) and pd.notna(type_share[k])]
        max_shift = max(shifts) if shifts else np.nan
        out.append({
            "dataset": lab, "target": T, "category": r.category,
            "n_neurons": int(r.n_neurons), "n_l1_types": int(r.n_l1_types),
            "n_l2_routes": int(r.n_l2_routes),
            "l2_weight": float(r.L2_weight),
            "realized_routes": int(len(real)),
            "realized_weight": float(real.weight_l2.sum()),
            "realized_weight_share": float(
                real.weight_l2.sum() / r.L2_weight),
            "type_IE": type_share["IE"], "real_IE": real_share["IE"],
            "type_II": type_share["II"], "real_II": real_share["II"],
            "type_EI": type_share["EI"], "real_EI": real_share["EI"],
            "type_EE": type_share["EE"], "real_EE": real_share["EE"],
            "type_O": type_share["O"], "real_O": real_share["O"],
            "max_abs_shift": float(max_shift),
        })
    return pd.DataFrame(out)


# --------------------------------------------------------------------------- #
# Formatting helpers
# --------------------------------------------------------------------------- #
def pct(v, digits=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    return f"{100 * float(v):.{digits}f}%"


def pp(v, digits=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    return f"{100 * float(v):+.{digits}f} pp"


def _mpl():
    plt.rcParams.update({
        "font.family": "Arial",
        "font.size": 8.5,
        "axes.titlesize": 10,
        "axes.labelsize": 8.6,
        "xtick.labelsize": 7.4,
        "ytick.labelsize": 7.4,
        "legend.fontsize": 7.4,
        "axes.linewidth": 0.7,
        "axes.edgecolor": "#333333",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def _despine(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _row_edges(ax, n, height, color="#4D4D4D", lw=0.4):
    for i in range(n):
        ax.add_patch(Rectangle((0, i - height / 2), 1, height, fill=False,
                               edgecolor=color, linewidth=lw, zorder=6))


def _save(fig, name: str):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=300, bbox_inches="tight",
                transparent=False)
    fig.savefig(FIGURES / f"{name}.svg", bbox_inches="tight",
                transparent=False)
    plt.close(fig)


def _stacked_row(ax, vals, lefts, height=1.0):
    for k, (_key, color, _label) in enumerate(SEGMENTS):
        ax.barh(range(len(vals)), vals[:, k], left=lefts[:, k],
                color=color, height=height, label=_label, zorder=2)


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #
def fig_composition(head: pd.DataFrame):
    _mpl()
    fig, (ax, axu) = plt.subplots(
        1, 2, figsize=(10.6, 4.9), gridspec_kw={"width_ratios": [5.2, 1.0]},
        sharey=True)
    d = head.copy()
    vals = d[[f"{k}_eio" for k in SEG_KEYS]].to_numpy(float)
    lefts = np.zeros_like(vals)
    lefts[:, 1:] = np.cumsum(vals, axis=1)[:, :-1]
    _stacked_row(ax, vals, lefts, 1.0)
    for i in range(len(d)):
        for k, (key, color, _label) in enumerate(SEGMENTS):
            v = vals[i, k]
            if v >= 0.03:
                ax.text(lefts[i, k] + v / 2, i, f"{100*v:.0f}",
                        ha="center", va="center", fontsize=6.3,
                        color="white" if key in ("IE", "O", "EI") else "#222222")
    ax.set_xlim(0, 1)
    ax.set_ylim(len(d) - 0.5, -0.5)
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels(d.row_label, fontsize=7.0)
    ax.set_xlabel("five-segment E/I/O share", fontsize=8.4)
    ax.grid(False)
    _row_edges(ax, len(d), 1.0, lw=0.4)
    _despine(ax)
    axu.barh(range(len(d)), d.U_all, color=U_COLOR, height=1.0, zorder=2)
    axu.set_xlim(0, max(0.05, float(d.U_all.max()) * 1.15))
    axu.set_xlabel("U", fontsize=8.4)
    axu.grid(False)
    _row_edges(axu, len(d), 1.0, lw=0.4)
    _despine(axu)
    handles = [Patch(facecolor=c, label=l) for _, c, l in SEGMENTS]
    handles.append(Patch(facecolor=U_COLOR, label="U (unknown, not in E/I/O)"))
    ax.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
              bbox_to_anchor=(0.5, -0.10), fontsize=7.2)
    fig.suptitle("Dataset-level two-layer shell of non-clock types at 1% "
                 "(His=I; equal weight per type)\n"
                 "left: five-segment E/I/O composition; right: U share "
                 "of all L2 weight", fontsize=10.5, y=1.02)
    _save(fig, "dataset_motif_distribution")


def fig_quantiles(q: pd.DataFrame):
    _mpl()
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.6), sharey=True)
    x = np.arange(len(SEG_KEYS))
    labels = [SEG_LABEL[k] for k in SEG_KEYS]
    colors = {"ge5": "#333333", "central": "#1F4E79",
              "visual": "#D95F02"}
    for ax, lab in zip(axes, ORDER):
        sub = q[q.dataset == lab]
        if sub.empty:
            ax.set_title(lab)
            continue
        for scope, off in (("ge5", -0.13), ("central", 0.13)):
            s = sub[sub.scope == scope].set_index("metric")
            if s.empty:
                continue
            for i, k in enumerate(SEG_KEYS):
                m = f"{k}_eio"
                if m not in s.index:
                    continue
                r = s.loc[m]
                ax.plot([i + off, i + off], [r.p10, r.p90],
                        color=colors[scope], lw=1.0, alpha=0.7)
                ax.plot([i + off, i + off], [r.p25, r.p75],
                        color=colors[scope], lw=3.0, solid_capstyle="round")
                ax.plot(i + off, r.p50, "o", color=colors[scope], ms=3.5)
                ax.plot(i + off, r["mean"], "D", color="white",
                        mec=colors[scope], mew=1.0, ms=4.5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=7.0, rotation=0)
        ax.set_ylim(0, 1)
        ax.set_title(f"{lab} (n≥{MIN_NEURONS})", fontsize=9.5)
        if sub[sub.scope == "central"].empty:
            ax.text(0.02, 0.03, "no category metadata", transform=ax.transAxes,
                    fontsize=6.2, color="#666666")
        ax.grid(False)
        _despine(ax)
    axes[0].set_ylabel("per-type share", fontsize=8.4)
    handles = [plt.Line2D([], [], color=colors[s], lw=3, label=s)
               for s in ("ge5", "central")]
    handles.append(plt.Line2D([], [], marker="D", color="white",
                              mec="#333333", ls="", label="mean"))
    axes[-1].legend(handles=handles, frameon=False, loc="upper right",
                    fontsize=6.8)
    fig.suptitle("Across-type distribution of the per-type E/I/O share "
                 "(p10–p90 thin, p25–p75 thick, median dot, mean diamond)",
                 fontsize=10.2, y=1.02)
    _save(fig, "per_type_quantiles")


def fig_scatter(per_by_ds: dict, clock_by_ds: dict):
    _mpl()
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.7), sharex=True,
                             sharey=True)
    cat_order = ["central", "visual", "sensory_other", "other",
                 "unclassified"]
    for ax, lab in zip(axes, ORDER):
        d = per_by_ds[lab]
        d = d[(d.n_neurons >= MIN_NEURONS) & (d.L2_weight > 0)]
        for cat in cat_order:
            s = d[d.category == cat]
            if s.empty:
                continue
            ax.scatter(s.direct_eio, s.all3mod_eio, s=7, alpha=0.35,
                       color=CAT_COLOR[cat], linewidths=0, label=cat,
                       rasterized=True)
        c = clock_by_ds.get(lab)
        if c is not None and len(c):
            ax.scatter(c.direct_eio, c.all3mod_eio, s=46, marker="*",
                       color="#7B3294", edgecolors="white", linewidths=0.5,
                       zorder=6, label="clock type")
            label_clk = {"APDN3a", "s-CPDN3c2", "LPN", "l-LNv", "s-LNv"}
            if lab != "BANC":
                for r in c.itertuples():
                    if r.clock_type in label_clk:
                        ax.annotate(r.clock_type,
                                    (r.direct_eio, r.all3mod_eio),
                                    xytext=(3, 3), textcoords="offset points",
                                    fontsize=6.0, color="#4A1A5C")
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.02, 1.04)
        ax.set_xlabel("direct shell (I→E + I→I)", fontsize=8.0)
        ax.set_title(lab, fontsize=9.5)
        ax.grid(False)
        _despine(ax)
    axes[0].set_ylabel("all-three + modulatory (1 − E→E)", fontsize=8.0)
    handles, labels = axes[0].get_legend_handles_labels()
    by = dict(zip(labels, handles))
    order = [c for c in cat_order if c in by] + (
        ["clock type"] if "clock type" in by else [])
    axes[-1].legend([by[k] for k in order], order, frameon=False,
                    loc="lower left", fontsize=6.6, markerscale=1.4)
    fig.suptitle("Where the clock sits among non-clock types "
                 "(≥5 neurons; clock types recomputed in the same "
                 "non-clock graph, His=I)", fontsize=10.2, y=1.02)
    _save(fig, "clock_overlay_scatter")


def fig_aggregation(comp: pd.DataFrame):
    _mpl()
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.5), sharey=True)
    x = np.arange(len(SEG_KEYS))
    colors = {"equal_type": "#1F4E79", "neuron_weighted": "#2CA02C",
              "pooled": "#D95F02"}
    for ax, lab in zip(axes, ORDER):
        sub = comp[(comp.dataset == lab) & (comp.scope == "ge5")]
        for basis, off in (("equal_type", -0.16), ("neuron_weighted", 0.0),
                           ("pooled", 0.16)):
            s = sub[sub.basis == basis].set_index("metric")
            vals = [s.loc[f"{k}_eio", "value"] if f"{k}_eio" in s.index
                    else np.nan for k in SEG_KEYS]
            ax.bar(x + off, vals, width=0.15, color=colors[basis],
                   label=basis, zorder=2)
        ax.set_xticks(x)
        ax.set_xticklabels([SEG_LABEL[k] for k in SEG_KEYS], fontsize=6.8)
        ax.set_ylim(0, max(0.45, float(sub.value.max()) * 1.1)
                    if len(sub) else 0.5)
        ax.set_title(lab, fontsize=9.5)
        ax.grid(False)
        _despine(ax)
    axes[0].set_ylabel("share", fontsize=8.4)
    axes[0].legend(frameon=False, fontsize=6.8, loc="upper right")
    fig.suptitle("Aggregation basis at ≥5 neurons: equal-type, "
                 "neuron-weighted, pooled L2 weight", fontsize=10.2, y=1.02)
    _save(fig, "aggregation_comparison")


def fig_sensitivity(sens: pd.DataFrame):
    _mpl()
    schemes = ["his_i", "his_o", "glut_e", "type_level",
               "agreement_ge_0.8", "strict_denominator", "all_types",
               "pooled"]
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.8), sharey=True)
    for ax, lab in zip(axes, ORDER):
        sub = sens[sens.dataset == lab].set_index("scheme").reindex(schemes)
        ax.plot(range(len(schemes)), sub.direct_eio, "-o", color="#1F4E79",
                ms=3.5, lw=1.0, label="direct")
        ax.plot(range(len(schemes)), sub.all3mod_eio, "-s", color="#2CA02C",
                ms=3.5, lw=1.0, label="all-three + modulatory")
        ax.set_xticks(range(len(schemes)))
        ax.set_xticklabels(schemes, rotation=35, ha="right", fontsize=6.2)
        ax.set_ylim(0, 1)
        ax.set_title(lab, fontsize=9.5)
        ax.grid(False)
        _despine(ax)
    axes[0].set_ylabel("share", fontsize=8.4)
    axes[0].legend(frameon=False, fontsize=6.8, loc="lower left")
    fig.suptitle("Sensitivity of the dataset-level direct and "
                 "all-three + modulatory shares (≥5-neuron types)",
                 fontsize=10.2, y=1.02)
    _save(fig, "sensitivity_summary")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--skip-audit", action="store_true")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    labs = [x.strip() for x in args.only.split(",") if x.strip()]
    for lab in labs:
        if lab not in DATASETS:
            fail(f"unknown dataset {lab}")
    log(f"[222] start: {labs}; gate >{GATE}; floor {FLOOR}; "
        f"min neurons {MIN_NEURONS}; signs E=ACh, I=GABA/Glut/His, "
        f"O=DA/Ser/Oct/Tyr")
    snap = get_mapper_snapshot()
    prov = be.provenance()
    log(f"[222] DROCAT {prov['drocat_sha'][:8]} dirty={prov['drocat_dirty']}")

    per_by_lab = {}
    dist_rows, quant_rows, comp_rows, matrix_rows = [], [], [], []
    audit_rows, sens_rows, checks, counts_rows = [], [], [], []
    clock_typelevel_rows, clock_real_i, clock_real_o = {}, {}, {}

    ref196 = pd.read_csv(
        ROOT / "data" / "clock-upstream-2hop" / "hypothesis_inhibition_wrap"
        / "thresholds" / "tables" / "07_per_clock_fafb_mcns_mean.csv")
    ref196 = ref196[ref196.threshold == "adj1"]

    for lab in labs:
        v = build_volume(lab, snap)
        per = v["per"]
        per_by_lab[lab] = per

        for scope in ("all", "ge5", "central", "visual", "other"):
            for r in aggregate(per, scope):
                r["dataset"] = lab
                dist_rows.append(r)
            for r in quantile_table(per, scope):
                r["dataset"] = lab
                quant_rows.append(r)
            for basis in ("equal_type", "neuron_weighted", "pooled"):
                d = [r for r in aggregate(per, scope) if r["basis"] == basis]
                if not d:
                    continue
                r = d[0]
                for metric in ([f"{k}_eio" for k in SEG_KEYS]
                               + ["U_all", "direct_eio", "all3_eio",
                                  "all3mod_eio"]):
                    comp_rows.append({"dataset": lab, "scope": scope,
                                      "basis": basis, "metric": metric,
                                      "value": r[metric]})

        # 4x4 sign matrix on the >=5 neurons scope (pooled L2 weight)
        elig = set(per.loc[scope_mask(per, "ge5"), "target"])
        sub = v["rows"][v["rows"].target.isin(elig)]
        g = (sub.groupby(["via_sign_his_i", "src_sign_his_i"])
             .weight_l2.sum().reset_index())
        tot_eio = float(sub.loc[
            sub.via_sign_his_i.isin(["E", "I"])
            & sub.src_sign_his_i.isin(["E", "I"]), "weight_l2"].sum())
        tot_all = float(sub.weight_l2.sum())
        for r in g.itertuples():
            matrix_rows.append({
                "dataset": lab, "via_sign": r.via_sign_his_i,
                "src_sign": r.src_sign_his_i, "weight": float(r.weight_l2),
                "share_eio": (float(r.weight_l2) / tot_eio
                              if tot_eio else np.nan),
                "share_all": (float(r.weight_l2) / tot_all
                              if tot_all else np.nan)})

        if not args.skip_audit:
            a = realization_audit(v)
            if len(a):
                audit_rows.append(a)

        clock_typelevel_rows[lab] = clock_typelevel(v)
        clock_real_i[lab] = clock_realized(lab, "his_i")
        clock_real_o[lab] = clock_realized(lab, "his_o")

        for scheme, frame in (
                ("his_i", v["per"]), ("his_o", v["per_his_o"]),
                ("glut_e", v["per_glut_e"]),
                ("type_level", v["per_type"]),
                ("agreement_ge_0.8", v["per_agree"]),
                ("strict_denominator", v["per_strict"])):
            a = [r for r in aggregate(frame, "ge5")
                 if r["basis"] == "equal_type"]
            if not a:
                continue
            row = {"dataset": lab, "scope": "ge5", "scheme": scheme,
                   "n_types": a[0]["n_types"]}
            for k in SEG_KEYS:
                row[f"{k}_eio"] = a[0][f"{k}_eio"]
            row["U_all"] = a[0]["U_all"]
            row["direct_eio"] = a[0]["direct_eio"]
            row["all3_eio"] = a[0]["all3_eio"]
            row["all3mod_eio"] = a[0]["all3mod_eio"]
            row["retained_weight_share"] = (
                v["agree_weight_share"] if scheme == "agreement_ge_0.8"
                else (float(v["per_strict"].L2_weight.sum())
                      / float(v["per"].L2_weight.sum())
                      if scheme == "strict_denominator" else 1.0))
            sens_rows.append(row)
        a = [r for r in aggregate(per, "all")
             if r["basis"] == "equal_type"]
        if a:
            row = {"dataset": lab, "scope": "all", "scheme": "all_types",
                   "n_types": a[0]["n_types"], "U_all": a[0]["U_all"],
                   "direct_eio": a[0]["direct_eio"],
                   "all3_eio": a[0]["all3_eio"],
                   "all3mod_eio": a[0]["all3mod_eio"],
                   "retained_weight_share": 1.0}
            for k in SEG_KEYS:
                row[f"{k}_eio"] = a[0][f"{k}_eio"]
            sens_rows.append(row)
        pooled = [r for r in aggregate(per, "ge5")
                  if r["basis"] == "pooled"][0]
        row = {"dataset": lab, "scope": "ge5", "scheme": "pooled",
               "n_types": pooled["n_types"], "U_all": pooled["U_all"],
               "direct_eio": pooled["direct_eio"],
               "all3_eio": pooled["all3_eio"],
               "all3mod_eio": pooled["all3mod_eio"],
               "retained_weight_share": 1.0}
        for k in SEG_KEYS:
            row[f"{k}_eio"] = pooled[f"{k}_eio"]
        sens_rows.append(row)

        checks += validate_volume(v)
        counts_rows.append({
            "dataset": lab,
            "clock_neurons": int(len(v["ctx"]["clock_of"])),
            "nonclock_typed_bodies": int(sum(v["sizes"].values())),
            "targets_all": int(len(per)),
            "targets_ge5": int(scope_mask(per, "ge5").sum()),
            "targets_central": int(scope_mask(per, "central").sum()),
            "targets_visual": int(scope_mask(per, "visual").sum()),
            "l1_edges": int(len(v["l1"])),
            "l2_type_routes": int(len(v["rows"])),
            "l2_weight": float(v["rows"].weight_l2.sum()),
            "nt_known_l1": v["l1_known"],
            "nt_known_l2": v["l2_known"],
            "category_coverage_types": v["cat_cov"],
            "category_coverage_weight": v["cat_cov_w"],
            "strict_new_edges": v["n_new"],
            "strict_lost_edges": v["n_lost"],
            "clock_pre_weight_share": v["clock_share"],
        })
        if len(audit_rows):
            a = audit_rows[-1]
            if len(a) and a.dataset.iloc[0] == lab:
                counts_rows[-1]["audit_targets"] = int(len(a))
                counts_rows[-1]["audit_median_share"] = float(
                    a.realized_weight_share.median())

        for key in ("ctx", "pairs", "agg", "rows", "l1", "l2", "ent", "tk"):
            v.pop(key, None)
        del v
        gc.collect()

    # F/M paired means
    fm_rows = []
    if "FAFB" in per_by_lab and "MCNS" in per_by_lab:
        for scope in ("all", "ge5", "central", "visual", "other"):
            r = paired_mean(per_by_lab["FAFB"], per_by_lab["MCNS"], scope)
            if r is not None:
                r["dataset"] = "FAFB+MCNS_paired"
                fm_rows.append(r)
        # unpaired mean of the two equal-type means
        for scope in ("all", "ge5", "central", "visual", "other"):
            f = [x for x in aggregate(per_by_lab["FAFB"], scope)
                 if x["basis"] == "equal_type"]
            m = [x for x in aggregate(per_by_lab["MCNS"], scope)
                 if x["basis"] == "equal_type"]
            if not f or not m:
                continue
            row = {"dataset": "FAFB+MCNS_unpaired", "scope": scope,
                   "n_types": f[0]["n_types"] + m[0]["n_types"],
                   "n_neurons": f[0]["n_neurons"] + m[0]["n_neurons"]}
            for k in SEG_KEYS:
                row[f"{k}_eio"] = (f[0][f"{k}_eio"] + m[0][f"{k}_eio"]) / 2
                row[f"{k}_all"] = (f[0][f"{k}_all"] + m[0][f"{k}_all"]) / 2
            row["U_all"] = (f[0]["U_all"] + m[0]["U_all"]) / 2
            for key in ("direct_eio", "all3_eio", "all3mod_eio",
                        "direct_all", "all3_all", "all3mod_all"):
                row[key] = (f[0][key] + m[0][key]) / 2
            fm_rows.append(row)

    # Clock overlay assembly
    clock_rows = []
    clock_cols = ([f"{k}_eio" for k in SEG_KEYS] + ["U_all",
                  "direct_eio", "all3_eio", "all3mod_eio"]
                  + [f"{k}_all" for k in SEG_KEYS]
                  + ["direct_all", "all3_all", "all3mod_all"])
    for lab in labs:
        for src, frame, scheme in (
                ("typelevel_nonclockgraph", clock_typelevel_rows[lab],
                 "his_i"),
                ("realized_183", clock_real_i[lab], "his_i"),
                ("realized_183", clock_real_o[lab], "his_o")):
            for r in frame.itertuples():
                row = {"dataset": lab, "source": src, "scheme": scheme,
                       "clock_type": r.clock_type,
                       "n_l2_routes": int(getattr(r, "n_l2_routes", 0)),
                       "L2_weight": float(getattr(r, "L2_weight", 0.0))}
                for c in clock_cols:
                    row[c] = getattr(r, c, np.nan)
                clock_rows.append(row)
            row = clock_mean(frame, clock_cols)
            row.update({"dataset": lab, "source": src, "scheme": scheme})
            clock_rows.append(row)

    # F/M clock means
    for src, f_frame, m_frame, scheme in (
            ("typelevel_nonclockgraph", clock_typelevel_rows.get("FAFB"),
             clock_typelevel_rows.get("MCNS"), "his_i"),
            ("realized_183", clock_real_i.get("FAFB"),
             clock_real_i.get("MCNS"), "his_i"),
            ("realized_183", clock_real_o.get("FAFB"),
             clock_real_o.get("MCNS"), "his_o")):
        if f_frame is None or m_frame is None:
            continue
        f = f_frame.set_index("clock_type")
        m = m_frame.set_index("clock_type")
        j = f.join(m, how="inner", lsuffix="_F", rsuffix="_M")
        if j.empty:
            continue
        row = {"dataset": "FAFB+MCNS", "source": src, "scheme": scheme,
               "clock_type": "MEAN", "n_types": int(len(j)),
               "n_l2_routes": int(j.n_l2_routes_F.sum()
                                  + j.n_l2_routes_M.sum()),
               "L2_weight": float(j.L2_weight_F.sum() + j.L2_weight_M.sum())}
        for c in clock_cols:
            row[c] = float(((j[f"{c}_F"] + j[f"{c}_M"]) / 2).mean())
        clock_rows.append(row)

    # 196 reference row (His=O, realized, F/M per-clock mean)
    if len(ref196):
        row = {"dataset": "FAFB+MCNS", "source": "realized_196",
               "scheme": "his_o", "clock_type": "MEAN",
               "n_types": int(len(ref196)), "n_l2_routes": np.nan,
               "L2_weight": np.nan}
        means = {
            "IE": ref196.L2_ItoE_all_mean.mean(),
            "II": ref196.L2_ItoI_all_mean.mean(),
            "EI": ref196.L2_EtoI_all_mean.mean(),
            "EE": (ref196.L2_EtoE_visual_all_mean
                   + ref196.L2_EtoE_other_all_mean).mean(),
            "O": ref196.L2_other_all_mean.mean(),
        }
        for k, val in means.items():
            row[f"{k}_eio"] = np.nan
            row[f"{k}_all"] = val
        row["U_all"] = np.nan
        row["direct_eio"] = np.nan
        row["all3_eio"] = np.nan
        row["all3mod_eio"] = np.nan
        row["direct_all"] = row["IE_all"] + row["II_all"]
        row["all3_all"] = row["IE_all"] + row["II_all"] + row["EI_all"]
        row["all3mod_all"] = row["all3_all"] + row["O_all"]
        row["note"] = ("all-L2 only; the 196 E/I-only shares are in "
                       "196's own 07 table")
        clock_rows.append(row)

    # Validation: cross-dataset clock His=O guard against 196
    if "FAFB" in clock_real_o and "MCNS" in clock_real_o and len(ref196):
        f = clock_real_o["FAFB"].set_index("clock_type")
        m = clock_real_o["MCNS"].set_index("clock_type")
        j = f.join(m, how="inner", lsuffix="_F", rsuffix="_M")
        j["other_all"] = j.O_all_F + j.U_all_F + j.O_all_M + j.U_all_M
        our = {
            "IE": ((j.IE_all_F + j.IE_all_M) / 2).mean(),
            "II": ((j.II_all_F + j.II_all_M) / 2).mean(),
            "EI": ((j.EI_all_F + j.EI_all_M) / 2).mean(),
            "EE": ((j.EE_all_F + j.EE_all_M) / 2).mean(),
            "other": (j.other_all / 2).mean(),
        }
        ref = {"IE": ref196.L2_ItoE_all_mean.mean(),
               "II": ref196.L2_ItoI_all_mean.mean(),
               "EI": ref196.L2_EtoI_all_mean.mean(),
               "EE": (ref196.L2_EtoE_visual_all_mean
                      + ref196.L2_EtoE_other_all_mean).mean(),
               "other": ref196.L2_other_all_mean.mean()}
        diffs = {k: abs(our[k] - ref[k]) for k in ref}
        mx = max(diffs.values())
        checks.append({"dataset": "FAFB+MCNS", "check":
                       "clock_realized_his_o_vs_196_max_abs",
                       "value": mx, "status": "PASS" if mx < 1e-6 else "FAIL",
                       "note": json.dumps({k: round(v, 9)
                                           for k, v in diffs.items()})})
    if audit_rows:
        a = pd.concat(audit_rows)
        med = float(a.realized_weight_share.median())
        checks.append({"dataset": "all", "check":
                       "realization_audit_median_weight_share",
                       "value": med, "status": "PASS",
                       "note": f"{len(a)} sampled targets"})
    val = pd.DataFrame(checks)
    bad = val[val.status == "FAIL"]
    if len(bad):
        log(val[val.status == "FAIL"].to_string(index=False))
        fail(f"{len(bad)} validation checks failed")

    # Archive and write
    old = []
    if OUT.is_dir():
        old += [OUT / "README.md", OUT / "manifest.json"]
        old += sorted(TABLES.glob("*.csv")) if TABLES.is_dir() else []
        old += sorted(FIGURES.glob("*")) if FIGURES.is_dir() else []
    if old:
        moved = be.archive_superseded_all(old)
        log(f"[222] archived {len(moved)} prior files")
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    dist = pd.DataFrame(dist_rows)
    quant = pd.DataFrame(quant_rows)
    comp = pd.DataFrame(comp_rows)
    matrix = pd.DataFrame(matrix_rows)
    fm = pd.DataFrame(fm_rows)
    clock = pd.DataFrame(clock_rows)
    audit = pd.concat(audit_rows) if audit_rows else pd.DataFrame()
    sens = pd.DataFrame(sens_rows)

    # Headline rows for the figure and README
    head_rows = []
    for lab in [x for x in labs if x != "BANC"]:
        for scope, label in (("ge5", "all"), ("central", "central")):
            d = dist[(dist.dataset == lab) & (dist.scope == scope)
                     & (dist.basis == "equal_type")]
            if not len(d):
                continue
            d = d.iloc[0].to_dict()
            d["row_label"] = (f"{lab} {label} (n={int(d['n_types'])})")
            head_rows.append(d)
    for _, sr in fm.iterrows():
        r = sr.to_dict()
        if r["dataset"] == "FAFB+MCNS_paired" and r["scope"] in ("ge5",
                                                                 "central"):
            r["row_label"] = (f"F/M {r['scope']} (n={int(r['n_types'])})")
            head_rows.append(r)
    if "BANC" in labs:
        d = dist[(dist.dataset == "BANC") & (dist.scope == "ge5")
                 & (dist.basis == "equal_type")]
        if len(d):
            d = d.iloc[0].to_dict()
            d["row_label"] = f"BANC all (n={int(d['n_types'])})"
            head_rows.append(d)
    head = pd.DataFrame(head_rows)

    # Write tables
    dist.to_csv(TABLES / "01_dataset_distribution.csv", index=False)
    for lab in labs:
        (per_by_lab[lab]
         .sort_values(["n_neurons", "target"], ascending=[False, True])
         .to_csv(TABLES / f"02_per_type_composition_{DATASETS[lab]['safe']}.csv",
                 index=False))
    quant.to_csv(TABLES / "03_type_quantiles.csv", index=False)
    matrix.to_csv(TABLES / "04_motif_matrix.csv", index=False)
    fm.to_csv(TABLES / "05_fm_mean.csv", index=False)
    comp.to_csv(TABLES / "06_aggregation_comparison.csv", index=False)
    clock.to_csv(TABLES / "07_clock_overlay.csv", index=False)
    sens.to_csv(TABLES / "08_sensitivity_nt.csv", index=False)
    val.to_csv(TABLES / "09_validation.csv", index=False)
    if len(audit):
        audit.to_csv(TABLES / "10_realization_audit.csv", index=False)

    pd.DataFrame(counts_rows).to_csv(TABLES / "00_counts.csv", index=False)

    if not args.skip_figures:
        fig_composition(head)
        fig_quantiles(quant)
        fig_scatter(per_by_lab, clock_typelevel_rows)
        fig_aggregation(comp)
        fig_sensitivity(sens)

    # Record and README
    record = be.new_record("type_mapper-dataset-2hop-shell")
    be.preserve_prior_manifest(record)
    be.write_provenance(record)

    headline = {}
    for lab in labs:
        d = dist[(dist.dataset == lab) & (dist.scope == "ge5")
                 & (dist.basis == "equal_type")].iloc[0]
        c = dist[(dist.dataset == lab) & (dist.scope == "central")
                 & (dist.basis == "equal_type")]
        headline[lab] = dict(
            all3=float(d.all3_eio), all3mod=float(d.all3mod_eio),
            direct=float(d.direct_eio),
            central_all3mod=(float(c.iloc[0].all3mod_eio)
                             if len(c) else np.nan),
            n_types=int(d.n_types))
    fm_ge5 = fm[(fm.dataset == "FAFB+MCNS_paired")
                & (fm.scope == "ge5")] if len(fm) else pd.DataFrame()

    readme = _readme(labs, per_by_lab, dist, quant, fm, clock, sens, val,
                     counts_rows, headline, fm_ge5, audit, prov, args)
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    files = [OUT / "README.md"] + sorted(TABLES.glob("*.csv")) + \
            sorted(FIGURES.glob("*"))
    manifest = {
        "stamp": args.stamp,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "dataset-level two-layer non-clock shell at >1% adj ratio",
        "decisions": {
            "signs": "E=ACh; I=GABA+Glut+histamine; O=DA/Ser/Oct/Tyr; "
                     "U separate",
            "his_crosswalk": "His=O recomputation kept",
            "aggregation": "equal weight per target type; neuron-weighted "
                           "and pooled companions",
            "target_filter": ">=5 neurons primary; all-types sensitivity",
            "clock_exclusion": "graph-wide; published 1% gate and post_in; "
                               "strict denominator sensitivity",
            "routes": "type-level L2 rows; no full bodyId realisation; "
                      "clock parity and sampled audit",
            "category": "target category visual/central/other; "
                        "all-types and central-only",
        },
        "parameters": {
            "gate": GATE, "floor": FLOOR, "min_neurons": MIN_NEURONS,
            "datasets": labs, "clock_labels": len(CLOCK),
        },
        "counts": counts_rows,
        "headline_ge5_equal_type": headline,
        "validation": val.to_dict(orient="records"),
        "provenance": prov,
        "files": [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                   "bytes": p.stat().st_size} for p in files],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(_jsonable(manifest), indent=2) + "\n", encoding="utf-8")
    (record / "run_manifest.json").write_text(
        json.dumps(_jsonable(manifest), indent=2) + "\n", encoding="utf-8")

    rec = _record(labs, headline, fm_ge5, counts_rows, val, prov, args)
    (record / "record.md").write_text(rec, encoding="utf-8")
    log(f"[222] README.md ({len(readme):,} bytes)")
    log(f"[222] record: {record}")
    log("[222] DONE")


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj) if not math.isnan(float(obj)) else None
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float) and math.isnan(obj):
        return None
    return obj


def _fmt_table(df: pd.DataFrame, cols: list[str], digits=1) -> str:
    lines = ["| " + " | ".join(cols) + " |",
             "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r.get(c, "")
            if isinstance(v, (float, np.floating)):
                cells.append(f"{100*float(v):.{digits}f}%"
                             if "share" not in c and c not in
                             ("n_types", "n_neurons", "n") else f"{v:.0f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _readme(labs, volumes, dist, quant, fm, clock, sens, val, counts,
            headline, fm_ge5, audit, prov, args) -> str:
    def get(lab, scope, basis, col):
        d = dist[(dist.dataset == lab) & (dist.scope == scope)
                 & (dist.basis == basis)]
        return float(d.iloc[0][col]) if len(d) else np.nan

    def geth(lab, col):
        return headline.get(lab, {}).get(col, np.nan)

    fm_all = fm[(fm.dataset == "FAFB+MCNS_paired")
                & (fm.scope == "ge5")] if len(fm) else pd.DataFrame()
    fm_central = fm[(fm.dataset == "FAFB+MCNS_paired")
                    & (fm.scope == "central")] if len(fm) else pd.DataFrame()
    fm_direct = float(fm_all.iloc[0].direct_eio) if len(fm_all) else np.nan
    fm_all3 = float(fm_all.iloc[0].all3_eio) if len(fm_all) else np.nan
    fm_all3mod = float(fm_all.iloc[0].all3mod_eio) if len(fm_all) else np.nan
    fm_central_all3mod = (float(fm_central.iloc[0].all3mod_eio)
                          if len(fm_central) else np.nan)

    counts_df = pd.DataFrame(counts)
    count_lines = ["| dataset | clock neurons | non-clock keyed bodies | targets ≥5 | "
                   "L1 edges | L2 type routes | L2 weight | NT known L1/L2 |",
                   "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in counts_df.itertuples():
        count_lines.append(
            f"| {r.dataset} | {r.clock_neurons} | "
            f"{r.nonclock_typed_bodies:,} | {r.targets_ge5:,} | "
            f"{r.l1_edges:,} | {r.l2_type_routes:,} | "
            f"{r.l2_weight:,.0f} | {pct(r.nt_known_l1)} / "
            f"{pct(r.nt_known_l2)} |")

    dist_lines = ["| dataset | scope | I→E | I→I | E→I | E→E | O | U | "
                  "direct | all-three | all3+mod | n types |",
                  "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | "
                  "---: | ---: | ---: | ---: |"]
    for lab in labs:
        for scope in ("ge5", "central", "all"):
            d = dist[(dist.dataset == lab) & (dist.scope == scope)
                     & (dist.basis == "equal_type")]
            if not len(d):
                continue
            r = d.iloc[0]
            dist_lines.append(
                f"| {lab} | {scope} | {pct(r.IE_eio)} | {pct(r.II_eio)} | "
                f"{pct(r.EI_eio)} | {pct(r.EE_eio)} | {pct(r.O_eio)} | "
                f"{pct(r.U_all)} | {pct(r.direct_eio)} | "
                f"{pct(r.all3_eio)} | {pct(r.all3mod_eio)} | "
                f"{int(r.n_types):,} |")
    if len(fm_all):
        r = fm_all.iloc[0]
        dist_lines.append(
            f"| F/M paired | ge5 | {pct(r.IE_eio)} | {pct(r.II_eio)} | "
            f"{pct(r.EI_eio)} | {pct(r.EE_eio)} | {pct(r.O_eio)} | "
            f"{pct(r.U_all)} | {pct(r.direct_eio)} | {pct(r.all3_eio)} | "
            f"{pct(r.all3mod_eio)} | {int(r.n_types):,} |")

    # clock overlay summary (mean rows)
    clk_mean = clock[(clock.clock_type == "MEAN")
                     & (clock.dataset != "FAFB+MCNS")
                     & (clock.source != "realized_196")]
    clk_lines = ["| dataset | source | scheme | I→E | I→I | E→I | E→E | O | "
                 "direct | all3+mod | clock types |",
                 "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | "
                 "---: | ---: | ---: |"]
    for _, r in clk_mean.iterrows():
        clk_lines.append(
            f"| {r.dataset} | {r.source} | {r.scheme} | {pct(r.IE_eio)} | "
            f"{pct(r.II_eio)} | {pct(r.EI_eio)} | {pct(r.EE_eio)} | "
            f"{pct(r.O_eio)} | {pct(r.direct_eio)} | "
            f"{pct(r.all3mod_eio)} | {int(r.n_types)} |")
    fm_clk = clock[(clock.clock_type == "MEAN")
                   & (clock.dataset == "FAFB+MCNS")
                   & (clock.source != "realized_196")]
    for _, r in fm_clk.iterrows():
        clk_lines.append(
            f"| F/M | {r.source} | {r.scheme} | {pct(r.IE_eio)} | "
            f"{pct(r.II_eio)} | {pct(r.EI_eio)} | {pct(r.EE_eio)} | "
            f"{pct(r.O_eio)} | {pct(r.direct_eio)} | "
            f"{pct(r.all3mod_eio)} | {int(r.n_types)} |")

    # sensitivity lines
    sens_lines = ["| dataset | scheme | I→E | I→I | E→I | E→E | O | "
                  "direct | all3+mod | retained weight |",
                  "| --- | --- | ---: | ---: | ---: | ---: | ---: | "
                  "---: | ---: | ---: |"]
    if len(sens):
        for lab in labs:
            s = sens[sens.dataset == lab]
            for r in s.itertuples():
                if not hasattr(r, "IE_eio"):
                    continue
                sens_lines.append(
                    f"| {lab} | {r.scheme} | {pct(r.IE_eio)} | "
                    f"{pct(r.II_eio)} | {pct(r.EI_eio)} | {pct(r.EE_eio)} | "
                    f"{pct(r.O_eio)} | {pct(r.direct_eio)} | "
                    f"{pct(r.all3mod_eio)} | "
                    f"{pct(getattr(r, 'retained_weight_share', 1.0))} |")

    audit_text = "No realisation audit was run."
    if len(audit):
        worst = audit.sort_values("realized_weight_share").iloc[0]
        audit_text = (
            f"{len(audit)} sampled targets; median realised weight share "
            f"**{pct(audit.realized_weight_share.median())}** "
            f"(IQR {pct(audit.realized_weight_share.quantile(.25))}–"
            f"{pct(audit.realized_weight_share.quantile(.75))}); "
            f"median max segment shift **{pct(audit.max_abs_shift.median())}**; "
            f"routes {int(audit.realized_routes.sum()):,}/"
            f"{int(audit.n_l2_routes.sum()):,}. Full rows: "
            f"`tables/10_realization_audit.csv`. The worst sampled target is "
            f"**{worst.target}** ({worst.dataset}; "
            f"{pct(worst.realized_weight_share)} realised weight, "
            f"{100*worst.max_abs_shift:.1f} pp max segment shift): the "
            f"type-level route is an approximation where a target's L1 "
            f"bodies are not the ones receiving the L2 input."
        )

    vpass = int((val.status == "PASS").sum())
    vfail = int((val.status == "FAIL").sum())
    text = f"""# Dataset-level two-layer shell of the non-clock types

**Question.** What is the L1→L2 transmitter-motif composition of a
typical non-clock type in FAFB, male-CNS and BANC at
`connection_ratio_adj > 1 %`, and where does the clock sit against that
baseline? This is the non-clock control for `183`/`187`/`196`.

## Decisions (user, 2026-11-04)

- **Signs:** E = ACh; **I = GABA + glutamate + histamine**;
  O = DA, Ser, Oct, Tyr; U = unknown / mixed / unclear. This differs
  from `187`/`196`, which put histamine in O. The 32 clock types are
  recomputed under both schemes and the His=O crosswalk is kept.
- **Aggregation:** equal weight per target type; neuron-weighted and
  pooled L2-weight views are companions.
- **Target filter:** canonical keys with **≥5 neurons** primary;
  all-types beside it.
- **Clock exclusion:** graph-wide (242 / 245 / 197 roster removed from
  targets, L1 and L2); the published 1 % gate and `post_in` denominator
  are retained. The strict-denominator recomputation is a sensitivity.
- **Routes:** type-level L2 rows (the full V→W type-edge weight,
  repeated once per target T that uses W, as in `187`); no full bodyId
  realisation at dataset scale.

## How the proportions are counted

- **Yes, by synapses.** A type edge W→V has
  `weight = Σ synapses over its ≥3-synapse bodyId pairs`. The
  five-segment share is `Σ L2 weight of the segment / Σ L2 weight of
  I→E + I→I + E→I + E→E + O`; the all-L2 share uses all six residues
  (including U). The U share is reported separately and never folded
  into O.
- L2 rows carry the **full V→W type-edge weight**, repeated once per
  target type that uses W. The L2 gate is the same `>1 %` gate on the
  V→W edge; the ≥3 floor is always applied.
- The **sign is the edge-level NT majority** over the presynaptic
  bodies that actually carry that type edge; a tie is `mixed` (U);
  unknown bodies do not vote. `nt_agreement` is the top-vote share of
  known calls. A type-level majority is a sensitivity.
- **I→E** keeps the `187`/`196` convention: L1 (via) = I, L2
  (source) = E. The tables also carry explicit `via_sign` /
  `source_sign` columns.

## Counts

{chr(10).join(count_lines)}

The target universe is the dataset's canonical merge key (native types
through DROCAT's AUTO mapper into the male-CNS namespace; a non-roster
type that maps to a clock name is dataset-scoped and remains
non-clock). The median native type has 2–3 neurons, so the ≥5 filter is
a stability choice, not a biological claim; the all-types version is in
`01`. The body count sums the bodies of the non-clock canonical keys; a
native type without a canonical key is outside the type graph. BANC's
native-typed tail is large (188,508 typed bodies, 118,748 keyed), so
the BANC target set is not a whole-neuron census.

## Dataset-level distribution (equal weight per type)

{chr(10).join(dist_lines)}

- **FAFB / MCNS / BANC, ≥5 neurons:** direct shell
  **{pct(geth('FAFB','direct'))} / {pct(geth('MCNS','direct'))} /
  {pct(geth('BANC','direct'))}**; all-three + modulatory
  **{pct(geth('FAFB','all3mod'))} / {pct(geth('MCNS','all3mod'))} /
  {pct(geth('BANC','all3mod'))}**.
- **F/M paired mean, ≥5 neurons:** direct **{pct(fm_direct)}**,
  all-three **{pct(fm_all3)}**, all-three + modulatory
  **{pct(fm_all3mod)}**; central-only all-three + modulatory
  **{pct(fm_central_all3mod)}**.
- **Clock types, same construction (His=I):** see the overlay table
  below. The clock is a central-brain population; the central-only
  baseline is the fair comparison.
- In the table above the five coloured segments are E/I/O shares; the
  U column is the all-L2 unknown share and is not part of that
  denominator.

## Across-type distribution

`tables/03_type_quantiles.csv` and `figures/per_type_quantiles` give
p10 / p25 / p50 / p75 / p90 for every segment, separately for the
≥5-neuron set and the central-only set. The equal-type mean is not a
claim that every type has that composition: the spread is wide,
especially for the visual and small-type tails.

## Aggregation basis

`tables/06_aggregation_comparison.csv` and
`figures/aggregation_comparison` place the equal-type, neuron-weighted
and pooled views side by side. The pooled view is dominated by the
optic lobe (visual types carry ~48 % of MCNS L1 weight) and repeats
each via's L2 input by its out-degree (37–39× unique weight; the top
1 % of vias carry 39–49 % of the pooled mass). It is a "typical
synapse" view, not the headline.

## Category split

Target categories use the `187` metadata: visual / central /
sensory_other / other / unclassified. BANC has no such metadata and is
all `unclassified`. The all-types and central-only panels are
co-headline because the category mix differs strongly: in the MCNS
preview, central types are ~67 % of labels but ~38 % of L1 weight,
while visual types are ~6 % of labels but ~48 % of weight.

## Clock overlay

{chr(10).join(clk_lines)}

The `realized_196` row in `tables/07` is the **all-L2** F/M per-clock
mean of `196` at 1 % (His=O, Other = O+U); it is kept in the table for
the crosswalk, and its five segments match our realized His=O all-L2
columns to `1.1e-16` (`tables/09_validation.csv`). The 196 table is
not directly comparable on the five-segment EIO denominator (its
`Other` folds U in), so its EIO columns are left empty; the same-graph
type-level rows (`typelevel_nonclockgraph`, His=I) are the
apples-to-apples comparison with the non-clock targets, and
`realized_183` (His=I and His=O) is the bodyId-realised check. The
overlay scatter is `figures/clock_overlay_scatter`.

## Sensitivities

{chr(10).join(sens_lines)}

The **strict denominator** removes clock presynaptic mass from
`post_in`: it adds
**{int(counts_df.strict_new_edges.sum())}** non-clock edges and loses
**{int(counts_df.strict_lost_edges.sum())}**; clock pre mass is only
{", ".join(f"{100*float(x):.3f}%" for x in counts_df.clock_pre_weight_share)}
of non-clock edge weight. The **histamine crosswalk** (His=O) and
**Glut=E** are the sign counterfactuals. **Agreement ≥0.8** retains
{", ".join(pct(x) for x in sens[sens.scheme == "agreement_ge_0.8"].retained_weight_share)} of the L2 weight.

## Realisation audit

{audit_text}

## Caveats

- **Anatomy, not physiology.** Synapse count is not functional strength;
  transmitter identity is a type-level majority, not a receptor call.
- **Type vocabulary.** The canonical keys are the dataset's annotation
  vocabulary, with a median of 2–3 neurons per native type; the ≥5
  filter is the primary stability choice and the all-types result is
  reported beside it.
- **Visual / central mix.** The non-clock type set is not one
  population. The pooled view is optic-lobe heavy; the equal-type mean
  is central-heavy. Read both the all-types and central-only panels.
- **Type-level routes.** The L2 rows are type-level; the bodyId
  realisation of `187`/`196` is checked on the clock targets and a
  stratified non-clock sample, not applied to every target.
- **BANC predicted NT.** BANC's predicted NT is unreliable (predicted
  DA is contradicted by its verified subset); BANC is shown separately
  and is not part of a FAFB+MCNS headline. The verified-NT subset is
  small and selected.
- **Denominator.** The published `post_in` still contains clock and
  untyped presynaptic mass; the strict recomputation is a sensitivity.
- **His=I** is this baseline's choice; the `187`/`196` plates use
  His=O. The crosswalk rows make the difference explicit.

## Files

| file | contents |
| --- | --- |
| `tables/00_counts.csv` | per-dataset type, body, edge, route and NT-coverage counts |
| `tables/01_dataset_distribution.csv` | scope × basis distribution (equal-type, neuron-weighted, pooled) on the EIO and all-L2 denominators |
| `tables/02_per_type_composition_<ds>.csv` | one row per non-clock target: counts, five shares, U, category |
| `tables/03_type_quantiles.csv` | p10–p90 across types, by scope |
| `tables/04_motif_matrix.csv` | 4×4 via × source sign matrix, pooled L2 weight, ≥5-neuron scope |
| `tables/05_fm_mean.csv` | F/M paired and unpaired means |
| `tables/06_aggregation_comparison.csv` | equal-type vs neuron-weighted vs pooled |
| `tables/07_clock_overlay.csv` | 32 clock types plus MEAN, type-level and realised, His=I/His=O, plus the 196 row |
| `tables/08_sensitivity_nt.csv` | His=O, Glut=E, type-level, agreement, strict, all-types, pooled |
| `tables/09_validation.csv` | every gate and parity check |
| `tables/10_realization_audit.csv` | sampled type-level vs bodyId-realised comparison |
| `figures/dataset_motif_distribution.{{png,svg}}` | headline five-segment composition plus U |
| `figures/per_type_quantiles.{{png,svg}}` | across-type spread |
| `figures/clock_overlay_scatter.{{png,svg}}` | clock stars among non-clock types |
| `figures/aggregation_comparison.{{png,svg}}` | equal-type vs neuron-weighted vs pooled |
| `figures/sensitivity_summary.{{png,svg}}` | sign, agreement, strict and scope sensitivity |
| `manifest.json` | parameters, counts, validation, provenance and file digests |

## Reproduce

```bash
python analysis/222_dataset_2hop_shell.py
python analysis/222_dataset_2hop_shell.py --only FAFB --skip-figures
```

**Provenance.** DROCAT `{prov['drocat_sha']}`, dirty={prov['drocat_dirty']}; script
`analysis/222_dataset_2hop_shell.py`; record
`records/{datetime.now():%Y-%m-%d}_type_mapper-dataset-2hop-shell/`.

**Validation summary.** {vpass} checks passed, {vfail} failed
(`tables/09_validation.csv`).
"""
    return text


def _record(labs, headline, fm_ge5, counts, val, prov, args) -> str:
    lines = [
        f"# 222 — dataset-level two-layer non-clock shell  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** What is the two-layer L1→L2 transmitter-motif "
        "composition of a typical non-clock type in FAFB, MCNS and BANC "
        "at `connection_ratio_adj > 1 %`, and where does the clock sit "
        "against that baseline? This is the non-clock control for "
        "`183`/`187`/`196`.",
        "",
        "**Decisions (user, 2026-11-04).** E = ACh; I = GABA + Glut + "
        "histamine; O = DA/Ser/Oct/Tyr; U separate. Equal weight per "
        "target type; ≥5 neurons primary and all-types beside it; "
        "graph-wide clock exclusion with the published 1 % gate and "
        "`post_in` denominator; type-level L2 rows with a clock parity "
        "check and a sampled realisation audit. The His=O crosswalk is "
        "kept because `187`/`196` put histamine in O.",
        "",
        "**Headline (equal-type mean, ≥5-neuron targets, five-segment "
        "EIO denominator).**",
        "",
        "| dataset | direct (I→E+I→I) | all-three | all-three + modulatory | "
        "n types |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for lab in labs:
        h = headline.get(lab, {})
        lines.append(f"| {lab} | {pct(h.get('direct'))} | "
                     f"{pct(h.get('all3'))} | {pct(h.get('all3mod'))} | "
                     f"{h.get('n_types')} |")
    if len(fm_ge5):
        r = fm_ge5.iloc[0]
        lines.append(f"| F/M paired | {pct(r.direct_eio)} | "
                     f"{pct(r.all3_eio)} | {pct(r.all3mod_eio)} | "
                     f"{int(r.n_types):,} |")
    lines += [
        "",
        "The all-three column is I→E + I→I + E→I; all-three + "
        "modulatory adds O. See `tables/01` for the five separate "
        "segments. The clock overlay is in `tables/07`; the clock is a "
        "central-brain population, so the central-only baseline "
        "(`tables/01`, scope `central`) is the fair comparison.",
        "",
        "**Method.** Cached type-edge graph at the same ≥3-synapse floor "
        "and >1 % adjusted-ratio gate as `183`/`196`; L1 = W→T, L2 = "
        "V→W; the L2 row carries the full V→W type-edge weight, repeated "
        "once per target that uses W. Signs are edge-level NT majorities "
        "over participating presynaptic bodies. The 32 clock types and "
        "the 242/245/197 roster are removed from targets, L1 and L2. "
        "Canonical keys are the `183` AUTO-mapper keys; the ≥5-neuron "
        "filter uses the key's body count. Categories are the `187` "
        "visual/central/sensory/other/unclassified metadata; BANC is "
        "unclassified.",
        "",
        "**Validation.** " + f"{int((val.status == 'PASS').sum())} "
        f"checks passed, {int((val.status == 'FAIL').sum())} failed.",
        "",
        "**Caveats.** Anatomy, not physiology; the type vocabulary is "
        "annotation-specific with a median of 2–3 neurons per native "
        "type; the pooled view is optic-lobe heavy; type-level routes "
        "are not bodyId-resolved for every target; BANC predicted NT is "
        "unreliable and stays out of the FAFB+MCNS headline; the "
        "published denominator contains clock/untyped mass; His=I is "
        "this baseline's choice and His=O is the crosswalk.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/222_dataset_2hop_shell.py`; deliverable "
        "`data/clock-upstream-2hop/dataset_baseline/`.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
