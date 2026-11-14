#!/usr/bin/env python
"""193 — non-clock upstream neurons projecting to both sides of a clock type.

Question
    For each of the 32 clock types, which individual **non-clock**
    presynaptic neurons synapse (>=3 synapses) onto at least one
    left-side and one right-side clock neuron of that **same type**, in
    each volume? A second table keeps the looser case where no single
    neuron is bilateral but the upstream type collectively reaches both
    sides (population-only). Clock-to-clock pairs are excluded.

Inputs
    DROCAT connection caches: cache/<safe>/connections.parquet.
    DROCAT neuron indexes (side, native type, NT).
    data/clock_validated_32types/combined_32types_per-dataset.csv.
    data/clock_validated_expanded/BANC_validated_197_somaSide.csv
        (the curated BANC sides; the release leaves six clock neurons blank).

Outputs
    data/clock-upstream-2hop/bilateral/
      README.md, manifest.json
      tables/01_bilateral_neurons_<ds>.csv
      tables/02_summary_by_clock_type_<ds>.csv
      tables/03_bilateral_types_<ds>.csv
      tables/04_fmshared_bilateral_types.csv
      tables/05_top_upstream_neurons_<ds>.csv
      tables/06_lr_merge_by_type_<ds>.csv
      tables/07_fm_aligned_types.csv
      tables/08_hub_clock_upstream.csv
      tables/09_hub_upstream_by_type.csv
      figures/bilateral_counts_by_clock_type.{png,svg}
    records/<date>_type_mapper-clock-upstream-bilateral/

Rule
    Direct bodyId pairs are collapsed across ROI slices, kept at >=3
    synapses and with bodyId autapses removed. Clock membership is the
    canonical 32-type roster. Sides: FAFB `hemisphere`; MCNS `somaSide`
    with `rootSide` fallback; BANC the curated 197 side table, with the
    release `Soma side` as fallback for non-clock bodies. A **strict
    bilateral neuron** is one bodyId with >=1 pair to an L clock body of
    the type and >=1 pair to an R clock body of the same type. The
    upstream type -> clock-type edge must also clear `connection_ratio_adj
    > 1 %` in `183`'s L1 table; a strict body of a failing type is
    dropped and counted. Upstream types are AUTO-mapped to the male-CNS
    v1.0 namespace for the FAFB+MCNS shared table; native spellings are
    kept.
"""
from __future__ import annotations

import argparse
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

import _clock_network_32types_support as cs  # noqa: E402
from comparison.type_resolver import canonical_merge_key, get_mapper_snapshot  # noqa: E402
from utils.label_utils import canonical_neurotransmitter  # noqa: E402

ROOT = be.PROJECT / "data" / "clock-upstream-2hop"
OUT = ROOT / "bilateral"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
COMBINED = be.PROJECT / "data" / "clock_validated_32types" / \
    "combined_32types_per-dataset.csv"
BANC_SIDES = be.PROJECT / "data" / "clock_validated_expanded" / \
    "BANC_validated_197_somaSide.csv"
ORDER = ["FAFB", "MCNS", "BANC"]
META = {
    "FAFB": dict(safe="flywire_FAFB_v783", dsid="flywire_FAFB_v783",
                 nt_col="nt_type", side_col="hemisphere",
                 sc_col="super_class", cc_col="cell_class"),
    "MCNS": dict(safe="male-cns_v1_0", dsid="male-cns:v1.0",
                 nt_col="consensusNt", side_col="somaSide",
                 sc_col="superclass", cc_col="class"),
    "BANC": dict(safe="banc_v888", dsid="banc_v888",
                 nt_col="nt_type", side_col="Soma side",
                 sc_col="super_class", cc_col="Class"),
}
FLOOR = 3
GATE = 0.01
#: L/R merge: synapse-weighted clock-target cosine and target-set Jaccard.
MERGE_COS = 0.70
MERGE_JAC = 0.50
TYPE32 = list(cs.CLOCK_TYPES)
CLOCK_SET = frozenset(TYPE32)
HUB_TYPES = ["5th-LNv", "LNd_CRY+_ITP+", "DN1pA"]

VIS_SUPER = {"optic", "visual_projection", "visual_centrifugal",
             "ol_intrinsic", "ol_sensory", "optic_lobe_intrinsic"}
CENTRAL_SUPER = {"central", "ascending", "descending", "cb_intrinsic",
                 "cb_sensory", "cb_motor", "ascending_neuron",
                 "descending_neuron", "sensory_ascending",
                 "central_brain_intrinsic"}
SENSORY_OTHER_SUPER = {"sensory", "vnc_sensory", "olfactory"}
CLASS_ORDER = ["visual", "central", "sensory_other", "clock", "other",
               "unclassified"]
CLASS_COLOR = {"visual": "#D95F02", "central": "#1F4E79",
               "sensory_other": "#1B9E77", "clock": "#7B3294",
               "other": "#8C8C8C", "unclassified": "#D9D9D9"}


def log(*a):
    print(*a, flush=True)


def _side(value, lab):
    text = str(value or "").strip().lower()
    if text in ("l", "left"):
        return "L"
    if text in ("r", "right"):
        return "R"
    return "U"


def _category(superclass, cell_class, is_clock=False):
    if is_clock:
        return "clock"
    sc = str(superclass or "")
    cc = str(cell_class or "")
    if sc in VIS_SUPER or cc == "visual":
        return "visual"
    if sc in CENTRAL_SUPER or cc in ("CX", "Kenyon_Cell"):
        return "central"
    if sc in SENSORY_OTHER_SUPER or cc in ("mechanosensory", "olfactory",
                                           "gustatory"):
        return "sensory_other"
    if sc in ("", "None", "nan"):
        return "unclassified"
    return "other"


def _nt(value):
    text = str(value or "").strip()
    if not text or text.lower() in ("nan", "none", "unknown", "unclear"):
        return "unknown"
    out = canonical_neurotransmitter(text)
    return out if out else "unknown"


def _majority_nt(values):
    c = Counter(v for v in values
                if v and v not in ("unknown", "unclear", "mixed"))
    if not c:
        return "unknown", "{}"
    top = c.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return "mixed", json.dumps(dict(sorted(c.items())))
    return top[0][0], json.dumps(dict(sorted(c.items())))


def _meta_map(lab):
    m = META[lab]
    d = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=["type", m["sc_col"], m["cc_col"]])
    d["type"] = d.type.fillna("").astype(str)
    d = d[d.type != ""]
    out = {}
    for t, g in d.groupby("type"):
        sc = g[m["sc_col"]].mode()
        cc = g[m["cc_col"]].mode()
        out[str(t)] = (sc.iloc[0] if len(sc) else None,
                       cc.iloc[0] if len(cc) else None)
    return out


def _canon_maker(lab, dsid, snap):
    cache = {}

    def canon(native):
        text = str(native or "").strip()
        if not text or text.lower() in ("nan", "none", "unknown", "unclear"):
            return ""
        if text in cache:
            return cache[text]
        mk = canonical_merge_key(snap.mapper, text, dsid, "male-cns:v1.0",
                                 snapshot=snap)
        out = str(mk.key)
        if out in CLOCK_SET:
            out = f"{lab}:{out}"
        cache[text] = out
        return out

    return canon


def _display(key, natives):
    if key in CLOCK_SET:
        return key
    core = key.split(":", 1)[1] if ":" in key else key
    names = sorted(n for n in natives if n)
    if not names or (len(names) == 1 and names[0] == core):
        return core
    if core in names:
        return core
    return f"{core}({'/'.join(names)})"


def _cosine(a, b):
    keys = set(a) | set(b)
    num = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    da = sum(v * v for v in a.values()) ** 0.5
    db = sum(v * v for v in b.values()) ** 0.5
    return float(num / (da * db)) if da and db else np.nan


def _jaccard(a, b):
    sa, sb = set(a), set(b)
    return float(len(sa & sb) / len(sa | sb)) if (sa | sb) else np.nan


def _roster():
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order")
    labels = list(d.type32)
    if labels != TYPE32:
        cs.fail("combined table order differs from the canonical 32 order")
    members = {}
    for lab, col, expected in (
            ("FAFB", "FAFB_bodyIds", 242),
            ("MCNS", "MCNS_bodyIds", 245),
            ("BANC", "BANC_bodyIds", 197)):
        clock = {}
        by_type = {}
        for r in d.itertuples():
            ids = [x.strip() for x in str(getattr(r, col)).split(";")
                   if x.strip()]
            if len(ids) != int(getattr(r, f"{col.split('_')[0]}_n")):
                cs.fail(f"{lab}/{r.type32}: bodyId count mismatch")
            by_type[r.type32] = ids
            for b in ids:
                clock[str(b)] = r.type32
        if len(clock) != expected:
            cs.fail(f"{lab}: {len(clock)} clock neurons, expected {expected}")
        members[lab] = (clock, by_type)
    return members


def _load_volume(lab, snap, roster):
    m = META[lab]
    clock_of, by_type = roster[lab]
    clock_ids = set(clock_of)
    idx = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=["bodyId", "type", m["nt_col"], m["side_col"]]
        + (["rootSide"] if lab == "MCNS" else []))
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    idx["side"] = [_side(v, lab) for v in idx[m["side_col"]]]
    if lab == "MCNS":
        idx["side"] = [
            s if s != "U" else _side(r, lab)
            for s, r in zip(idx["side"], idx["rootSide"])]
    native = dict(zip(idx.bodyId, idx.type))
    nt = dict(zip(idx.bodyId, [_nt(v) for v in idx[m["nt_col"]]]))
    side = dict(zip(idx.bodyId, idx.side))

    # Clock sides: BANC uses the curated 197 side table, which fills six
    # release blanks; F/M use their index.
    clock_side = {b: side.get(b, "U") for b in clock_ids}
    if lab == "BANC":
        s = pd.read_csv(BANC_SIDES, dtype=str)
        cmap = {str(b): _side(v, lab)
                for b, v in zip(s.bodyId, s.soma_side)}
        clock_side = {b: cmap.get(b, side.get(b, "U")) for b in clock_ids}
        expected = Counter(clock_side.values())
        if expected.get("L") != 101 or expected.get("R") != 96:
            cs.fail(f"BANC curated sides {dict(expected)}, expected 101L/96R")
    clock_L = {t: sum(1 for b in ids if clock_side[b] == "L")
               for t, ids in by_type.items()}
    clock_R = {t: sum(1 for b in ids if clock_side[b] == "R")
               for t, ids in by_type.items()}
    clock_U = {t: sum(1 for b in ids if clock_side[b] == "U")
               for t, ids in by_type.items()}

    meta = _meta_map(lab)
    canon = _canon_maker(lab, m["dsid"], snap)
    key_of = {}
    native_by_key = defaultdict(set)
    for b, nat in native.items():
        if b in clock_of:
            key_of[b] = clock_of[b]
        else:
            k = canon(nat)
            key_of[b] = k or f"{lab}:unlabelled"
        if native[b]:
            native_by_key[key_of[b]].add(native[b])

    cache = pd.read_parquet(
        be.CACHE / m["safe"] / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"])
    cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    cache = cache.groupby(["bodyId_pre", "bodyId_post"],
                          as_index=False).weight.sum()
    cache = cache[(cache.weight >= FLOOR)
                  & (cache.bodyId_pre != cache.bodyId_post)]
    pairs = cache[cache.bodyId_post.isin(clock_ids)].copy()
    pairs["clock_type"] = pairs.bodyId_post.map(clock_of)
    pairs["post_side"] = pairs.bodyId_post.map(clock_side).fillna("U")
    pairs = pairs[pairs.post_side.isin(["L", "R"])].copy()
    pairs["pre_native"] = pairs.bodyId_pre.map(native).fillna("")
    pairs["pre_key"] = pairs.bodyId_pre.map(key_of).fillna(
        f"{lab}:unlabelled")
    pairs["pre_soma_side"] = pairs.bodyId_pre.map(side).fillna("U")
    pairs["pre_nt"] = pairs.bodyId_pre.map(nt).fillna("unknown")
    pairs["is_clock"] = pairs.bodyId_pre.isin(clock_ids)
    pairs["pre_clock_type"] = pairs.bodyId_pre.map(clock_of).fillna("")
    pairs["pre_class"] = [
        "clock" if c else _category(meta.get(n, (None, None))[0],
                                    meta.get(n, (None, None))[1])
        for n, c in zip(pairs.pre_native, pairs.is_clock)]
    pairs["pre_display"] = [
        _display(k, native_by_key.get(k, set())) for k in pairs.pre_key]
    #: Clock-to-clock pairs are a separate network question (63/131/132);
    #: this analysis keeps only non-clock presynaptic neurons.
    pairs = pairs[~pairs.is_clock].copy()

    # side-level aggregation per (clock type, upstream body)
    side_agg = (pairs.groupby(["clock_type", "bodyId_pre", "post_side"],
                              as_index=False)
                .agg(n_targets=("bodyId_post", "nunique"),
                     syn=("weight", "sum"), n_pairs=("weight", "size")))
    piv = side_agg.pivot(index=["clock_type", "bodyId_pre"],
                         columns="post_side",
                         values=["n_targets", "syn", "n_pairs"]).fillna(0)
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    piv = piv.reset_index()
    for col in ("n_targets_L", "n_targets_R", "syn_L", "syn_R",
                "n_pairs_L", "n_pairs_R"):
        if col not in piv.columns:
            piv[col] = 0
    strict = piv[(piv.n_targets_L > 0) & (piv.n_targets_R > 0)].copy()
    strict["syn_total"] = strict.syn_L + strict.syn_R
    strict["n_targets"] = strict.n_targets_L + strict.n_targets_R
    strict["n_pairs"] = strict.n_pairs_L + strict.n_pairs_R
    strict["same_type_clock"] = [
        bool(c) and t == k for c, t, k in
        zip(strict.bodyId_pre.isin(clock_ids),
            strict.clock_type, strict.bodyId_pre.map(clock_of).fillna(""))]
    # display/metadata are one row per body
    body_meta = (pairs[["bodyId_pre", "pre_key", "pre_display", "pre_native",
                        "pre_soma_side", "pre_nt", "is_clock",
                        "pre_clock_type", "pre_class"]]
                 .drop_duplicates("bodyId_pre"))
    strict = strict.merge(body_meta, on="bodyId_pre", how="left")
    strict["ipsi_syn"] = np.where(
        strict.pre_soma_side == "L", strict.syn_L,
        np.where(strict.pre_soma_side == "R", strict.syn_R, np.nan))
    strict["contra_syn"] = np.where(
        strict.pre_soma_side == "L", strict.syn_R,
        np.where(strict.pre_soma_side == "R", strict.syn_L, np.nan))

    #: Type-level 1 % adjusted-ratio gate. `183`'s L1 table contains exactly
    #: the upstream type -> clock type edges whose realized
    #: `connection_ratio_adj` clears >1 %; a strict body of a type that is
    #: not in that table is removed by the gate.
    gate_path = ROOT / "tables" / \
        f"01_layer1_by_clock_type_{META[lab]['safe']}.csv"
    if not gate_path.is_file():
        cs.fail(f"{lab}: missing {gate_path}; run analysis/183 first")
    gate = pd.read_csv(gate_path, dtype={"clock_type": str,
                                         "upstream_key": str})
    gate = gate[gate.ratio_adj > GATE]
    gate_map = {
        (r.clock_type, r.upstream_key):
            (float(r.ratio_adj), float(r.weight),
             int(r.n_bodyid_pairs), int(r.n_neurons))
        for r in gate.itertuples()}
    gated_pairs = pairs[[(t, k) in gate_map for t, k in
                         zip(pairs.clock_type, pairs.pre_key)]]
    per_neuron_gated = (
        gated_pairs.groupby("bodyId_pre", as_index=False)
        .agg(n_all_gated_clock_neurons=("bodyId_post", "nunique"),
             n_all_gated_clock_types=("clock_type", "nunique"),
             syn_all_gated=("weight", "sum")))
    strict["pass_1pct"] = [
        (t, k) in gate_map for t, k in
        zip(strict.clock_type, strict.pre_key)]
    vals = [gate_map.get((t, k)) for t, k in
            zip(strict.clock_type, strict.pre_key)]
    strict["type_ratio_adj"] = [v[0] if v else np.nan for v in vals]
    strict["type_weight"] = [v[1] if v else np.nan for v in vals]
    strict["type_n_bodyid_pairs"] = [v[2] if v else np.nan for v in vals]
    strict["type_n_neurons"] = [v[3] if v else np.nan for v in vals]
    strict_ungated = strict.copy()
    strict = strict[strict.pass_1pct].copy()
    strict["rank_in_clock_type"] = (
        strict.sort_values(["clock_type", "syn_total"], ascending=[True, False])
        .groupby("clock_type").cumcount() + 1)
    strict = strict.sort_values(["clock_type", "syn_total"],
                                ascending=[True, False]).reset_index(drop=True)

    # L/R merge: compare only bilateral targets, i.e. the clock types where
    # the body is strict on both sides. Unilateral clock contacts are kept
    # out of `06`/`07` (they remain in `05`'s all-gated column).
    strict_keys = set(zip(strict.clock_type, strict.bodyId_pre))
    bilateral_pairs = gated_pairs[[
        (t, b) in strict_keys for t, b in
        zip(gated_pairs.clock_type, gated_pairs.bodyId_pre)]]
    target_vec = {b: dict(zip(g.bodyId_post, g.weight))
                  for b, g in bilateral_pairs.groupby("bodyId_pre")}
    side_of = dict(zip(strict.bodyId_pre, strict.pre_soma_side))
    merge_rows = []
    target_sets = {}
    for key, grp in strict.groupby("pre_key", sort=False):
        cells = list(dict.fromkeys(grp.bodyId_pre))
        left = [b for b in cells if side_of.get(b) == "L"]
        right = [b for b in cells if side_of.get(b) == "R"]

        def _agg(bodies):
            out = {}
            for b in bodies:
                for t, w in target_vec.get(b, {}).items():
                    out[t] = out.get(t, 0.0) + float(w)
            return out

        vl, vr = _agg(left), _agg(right)
        target_sets[key] = set(vl) | set(vr)
        cos = _cosine(vl, vr) if left and right else np.nan
        jac = _jaccard(vl, vr) if left and right else np.nan
        if not left or not right:
            status = "one_side_only"
        elif cos >= MERGE_COS and jac >= MERGE_JAC:
            status = "merged"
        else:
            status = "kept_separate"
        merge_rows.append({
            "pre_key": key,
            "pre_display": grp.iloc[0].pre_display,
            "pre_class": grp.iloc[0].pre_class,
            "merge_status": status,
            "n_cells_L": len(left), "n_cells_R": len(right),
            "targets_L": len(vl), "targets_R": len(vr),
            "shared_targets": len(set(vl) & set(vr)),
            "union_targets": len(set(vl) | set(vr)),
            "cosine": cos, "jaccard": jac,
            "syn_L": float(sum(vl.values())),
            "syn_R": float(sum(vr.values())),
            "syn_total": float(sum(vl.values()) + sum(vr.values())),
            "bodyIds_L": ";".join(left), "bodyIds_R": ";".join(right),
        })
    lr_merge = pd.DataFrame(merge_rows)
    _status_order = {"merged": 0, "kept_separate": 1, "one_side_only": 2}
    lr_merge["_o"] = lr_merge.merge_status.map(_status_order)
    lr_merge = (lr_merge.sort_values(["_o", "union_targets", "cosine"],
                                     ascending=[True, False, False])
                .drop(columns="_o").reset_index(drop=True))
    lr_merge.insert(0, "dataset", lab)

    # Hub-clock upstream merged by type: pool cells and deduplicate targets.
    hub_pairs = bilateral_pairs[
        bilateral_pairs.clock_type.isin(HUB_TYPES)].copy()
    cell_side = dict(zip(pairs.bodyId_pre, pairs.pre_soma_side))
    hub_rows = []
    for key, g in hub_pairs.groupby("pre_key"):
        cells = list(dict.fromkeys(g.bodyId_pre))
        cts = sorted(g.clock_type.unique())
        posts = set(g.bodyId_post)
        if set(cts) <= {"5th-LNv", "LNd_CRY+_ITP+"}:
            group = "5th-LNv+LNd_CRY+_ITP+"
        elif cts == ["DN1pA"]:
            group = "DN1pA"
        else:
            group = "mixed"
        hub_rows.append({
            "pre_key": key,
            "pre_display": g.iloc[0].pre_display,
            "pre_class": g.iloc[0].pre_class,
            "group": group,
            "clock_types": ";".join(cts),
            "n_clock_types": len(cts),
            "n_cells": len(cells),
            "n_cells_L": sum(1 for b in cells
                             if cell_side.get(b) == "L"),
            "n_cells_R": sum(1 for b in cells
                             if cell_side.get(b) == "R"),
            "n_targets": len(posts),
            "targets_L": sum(1 for t in posts
                             if clock_side.get(t) == "L"),
            "targets_R": sum(1 for t in posts
                             if clock_side.get(t) == "R"),
            "syn_total": float(g.weight.sum()),
        })
    hub_by_type = pd.DataFrame(hub_rows).sort_values(
        ["n_targets", "syn_total"], ascending=False).reset_index(drop=True)
    hub_by_type.insert(0, "dataset", lab)

    # type-level collective reach (single-neuron and population-only)
    type_side = (pairs.groupby(["clock_type", "pre_key", "post_side"],
                               as_index=False)
                 .agg(n_targets=("bodyId_post", "nunique"),
                      syn=("weight", "sum"),
                      n_neurons=("bodyId_pre", "nunique")))
    tp = type_side.pivot(index=["clock_type", "pre_key"],
                         columns="post_side",
                         values=["n_targets", "syn", "n_neurons"]).fillna(0)
    tp.columns = [f"{a}_{b}" for a, b in tp.columns]
    tp = tp.reset_index()
    for col in ("n_targets_L", "n_targets_R", "syn_L", "syn_R",
                "n_neurons_L", "n_neurons_R"):
        if col not in tp.columns:
            tp[col] = 0
    total = (pairs.groupby(["clock_type", "pre_key"], as_index=False)
             .agg(n_neurons=("bodyId_pre", "nunique"),
                  n_pairs=("weight", "size"), syn_total=("weight", "sum")))
    types = tp.merge(total, on=["clock_type", "pre_key"], how="left")
    bib = (strict.groupby(["clock_type", "pre_key"], as_index=False)
           .agg(n_bilateral_neurons=("bodyId_pre", "nunique"),
                syn_bilateral=("syn_total", "sum")))
    types = types.merge(bib, on=["clock_type", "pre_key"], how="left")
    types[["n_bilateral_neurons", "syn_bilateral"]] = \
        types[["n_bilateral_neurons", "syn_bilateral"]].fillna(0)
    kmeta = (pairs[["clock_type", "pre_key", "pre_display", "pre_class",
                    "is_clock", "pre_native", "pre_nt"]]
             .drop_duplicates(["clock_type", "pre_key", "pre_display"]))
    kmeta = kmeta.groupby(["clock_type", "pre_key"], as_index=False).agg(
        pre_display=("pre_display", "first"),
        pre_class=("pre_class", "first"),
        is_clock=("is_clock", "first"),
        pre_native=("pre_native", "first"))
    types = types.merge(kmeta, on=["clock_type", "pre_key"], how="left")
    types["bilateral_mode"] = np.where(
        types.n_bilateral_neurons > 0, "single_neuron",
        np.where((types.n_targets_L > 0) & (types.n_targets_R > 0),
                 "population_only", "none"))
    types["pass_1pct"] = [
        (t, k) in gate_map for t, k in
        zip(types.clock_type, types.pre_key)]
    tvals = [gate_map.get((t, k)) for t, k in
             zip(types.clock_type, types.pre_key)]
    types["type_ratio_adj"] = [v[0] if v else np.nan for v in tvals]
    types["type_weight"] = [v[1] if v else np.nan for v in tvals]
    types["type_n_bodyid_pairs"] = [v[2] if v else np.nan for v in tvals]
    types["type_n_neurons"] = [v[3] if v else np.nan for v in tvals]
    types = types[types.pass_1pct & (types.bilateral_mode != "none")].copy()
    # majority NT over strict neurons; fall back to all type neurons
    nt_of_body = dict(zip(pairs.bodyId_pre, pairs.pre_nt))
    types["nt_majority"], types["nt_votes"] = zip(*[
        _majority_nt([nt_of_body[b] for b in
                      strict.loc[(strict.clock_type == r.clock_type)
                                 & (strict.pre_key == r.pre_key),
                                 "bodyId_pre"]])
        if r.n_bilateral_neurons else ("unknown", "{}")
        for r in types.itertuples()])
    types = types.sort_values(
        ["clock_type", "bilateral_mode", "n_bilateral_neurons", "syn_total"],
        ascending=[True, True, False, False]).reset_index(drop=True)

    rows = []
    for typ in TYPE32:
        a = strict[strict.clock_type == typ]
        b = types[types.clock_type == typ]
        ug = strict_ungated[strict_ungated.clock_type == typ]
        dropped_types = set(ug.pre_key) - set(a.pre_key)
        top_n = a.sort_values("syn_total", ascending=False).head(5)
        top_t = b.sort_values(["n_bilateral_neurons", "syn_total"],
                              ascending=False).head(5)
        rows.append({
            "clock_type": typ,
            "n_clock_L": int(clock_L[typ]), "n_clock_R": int(clock_R[typ]),
            "n_clock_U": int(clock_U[typ]),
            "two_sided_clock": bool(clock_L[typ] > 0 and clock_R[typ] > 0),
            "n_strict_before_gate": int(len(ug)),
            "n_gate_dropped": int(len(ug) - len(a)),
            "n_gate_types_dropped": int(len(dropped_types)),
            "n_bilateral_neurons": int(len(a)),
            "n_bilateral_types_single": int(a.pre_key.nunique()),
            "n_bilateral_types_all": int(b.pre_key.nunique()),
            "n_population_only_types": int(
                (b.bilateral_mode == "population_only").sum()),
            "bilateral_synapses": float(a.syn_total.sum()),
            "top_neurons": "; ".join(
                f"{r.pre_display} ({r.syn_total:.0f})"
                for r in top_n.itertuples()),
            "top_types": "; ".join(
                f"{r.pre_key} ({int(r.n_bilateral_neurons)})"
                for r in top_t.itertuples()),
        })
    summary = pd.DataFrame(rows)

    for df in (strict, types, summary):
        df.insert(0, "dataset", lab)
    return dict(lab=lab, strict=strict, strict_ungated=strict_ungated,
                types=types, summary=summary, by_type=by_type,
                clock_side=clock_side, per_neuron_gated=per_neuron_gated,
                lr_merge=lr_merge, lr_target_sets=target_sets,
                hub_by_type=hub_by_type)


def _fmshared(vols):
    if not {"FAFB", "MCNS", "BANC"} <= set(vols):
        return pd.DataFrame()
    f = vols["FAFB"]["types"].add_suffix("_FAFB").rename(
        columns={"dataset_FAFB": "dataset", "clock_type_FAFB": "clock_type",
                 "pre_key_FAFB": "pre_key"})
    m = vols["MCNS"]["types"].add_suffix("_MCNS").rename(
        columns={"dataset_MCNS": "dataset", "clock_type_MCNS": "clock_type",
                 "pre_key_MCNS": "pre_key"})
    b = vols["BANC"]["types"].add_suffix("_BANC").rename(
        columns={"dataset_BANC": "dataset", "clock_type_BANC": "clock_type",
                 "pre_key_BANC": "pre_key"})
    out = f.merge(m, on=["clock_type", "pre_key"], how="inner")
    out = out.merge(b, on=["clock_type", "pre_key"], how="left")
    out["strict_both"] = ((out.n_bilateral_neurons_FAFB > 0)
                          & (out.n_bilateral_neurons_MCNS > 0))
    out["collective_both"] = ((out.bilateral_mode_FAFB != "none")
                              & (out.bilateral_mode_MCNS != "none"))
    out = out[out.collective_both].copy()
    out["pre_display"] = out.pre_display_FAFB.fillna(
        out.pre_display_MCNS)
    cols = ["clock_type", "pre_key", "pre_display",
            "type_ratio_adj_FAFB", "type_ratio_adj_MCNS",
            "type_ratio_adj_BANC",
            "bilateral_mode_FAFB", "n_bilateral_neurons_FAFB",
            "bilateral_mode_MCNS", "n_bilateral_neurons_MCNS",
            "bilateral_mode_BANC", "n_bilateral_neurons_BANC",
            "syn_total_FAFB", "syn_total_MCNS", "strict_both"]
    out = out[[c for c in cols if c in out.columns]]
    out = out.sort_values(["clock_type", "strict_both",
                           "n_bilateral_neurons_FAFB"],
                          ascending=[True, False, False])
    return out.reset_index(drop=True)


def _fm_aligned(vols):
    """Outer-join FAFB and MCNS merged types on the mapper key; BANC ignored."""
    cols = ["pre_key", "pre_display", "pre_class", "merge_status",
            "n_cells_L", "n_cells_R", "union_targets"]
    f = vols["FAFB"]["lr_merge"][cols].copy()
    m = vols["MCNS"]["lr_merge"][cols].copy()
    for frame in (f, m):
        frame["n_cells"] = frame.n_cells_L + frame.n_cells_R
    f = f.drop(columns=["n_cells_L", "n_cells_R"]).rename(
        columns={c: f"{c}_FAFB" for c in f.columns if c != "pre_key"})
    m = m.drop(columns=["n_cells_L", "n_cells_R"]).rename(
        columns={c: f"{c}_MCNS" for c in m.columns if c != "pre_key"})
    out = f.merge(m, on="pre_key", how="outer", indicator=True)
    out["status"] = out._merge.map({"both": "shared",
                                    "left_only": "FAFB_only",
                                    "right_only": "MCNS_only"})
    out["pre_display"] = out.pre_display_FAFB.fillna(out.pre_display_MCNS)
    out["pre_class"] = out.pre_class_FAFB.fillna(out.pre_class_MCNS)
    out["targets_FAFB"] = out.union_targets_FAFB.fillna(0).astype(int)
    out["targets_MCNS"] = out.union_targets_MCNS.fillna(0).astype(int)
    out["targets_sum"] = out.targets_FAFB + out.targets_MCNS
    out = out.sort_values(["targets_sum", "targets_FAFB", "pre_key"],
                          ascending=[False, False, True]).reset_index(drop=True)
    out.insert(0, "rank", np.arange(1, len(out) + 1))

    seen = {"FAFB": set(), "MCNS": set()}
    rows = {"FAFB": ([], []), "MCNS": ([], [])}
    for r in out.itertuples():
        for lab in ("FAFB", "MCNS"):
            s = vols[lab]["lr_target_sets"].get(r.pre_key, set())
            new, cum = rows[lab]
            new.append(len(s - seen[lab]))
            seen[lab] |= s
            cum.append(len(seen[lab]))
    out["new_targets_FAFB"], out["cum_targets_FAFB"] = rows["FAFB"]
    out["new_targets_MCNS"], out["cum_targets_MCNS"] = rows["MCNS"]
    out["cum_targets_all"] = out.cum_targets_FAFB + out.cum_targets_MCNS

    def _cover(sub, lab):
        cover = set()
        for k in sub.pre_key:
            cover |= vols[lab]["lr_target_sets"].get(k, set())
        return len(cover)

    shared = out[out.status == "shared"]
    merged_both = out[(out.merge_status_FAFB == "merged")
                      & (out.merge_status_MCNS == "merged")]
    summary = {
        "types_total": int(len(out)),
        "shared": int(len(shared)),
        "FAFB_only": int((out.status == "FAFB_only").sum()),
        "MCNS_only": int((out.status == "MCNS_only").sum()),
        "merged_both_types": int(len(merged_both)),
        "merged_both_targets_FAFB": int(merged_both.targets_FAFB.sum()),
        "merged_both_targets_MCNS": int(merged_both.targets_MCNS.sum()),
        "merged_both_coverage_FAFB": _cover(merged_both, "FAFB"),
        "merged_both_coverage_MCNS": _cover(merged_both, "MCNS"),
        "targets_sum_FAFB": int(out.targets_FAFB.sum()),
        "targets_sum_MCNS": int(out.targets_MCNS.sum()),
        "targets_sum_all": int(out.targets_sum.sum()),
        "shared_coverage_FAFB": _cover(shared, "FAFB"),
        "shared_coverage_MCNS": _cover(shared, "MCNS"),
        "coverage_FAFB": int(out.cum_targets_FAFB.iloc[-1]),
        "coverage_MCNS": int(out.cum_targets_MCNS.iloc[-1]),
        "coverage_all": int(out.cum_targets_all.iloc[-1]),
        "clock_FAFB": len(vols["FAFB"]["clock_side"]),
        "clock_MCNS": len(vols["MCNS"]["clock_side"]),
    }
    out = out[["rank", "pre_key", "pre_display", "pre_display_FAFB",
               "pre_display_MCNS", "pre_class", "status",
               "merge_status_FAFB", "merge_status_MCNS",
               "n_cells_FAFB", "n_cells_MCNS",
               "targets_FAFB", "targets_MCNS", "targets_sum",
               "new_targets_FAFB", "cum_targets_FAFB",
               "new_targets_MCNS", "cum_targets_MCNS", "cum_targets_all"]]
    return out, summary


def _top_neurons(vols):
    """Rank strict bilateral neurons by bilateral and all-gated clock targets."""
    out = {}
    for lab in ORDER:
        v = vols[lab]
        g = (v["strict"].groupby("bodyId_pre", as_index=False)
             .agg(pre_display=("pre_display", "first"),
                  pre_key=("pre_key", "first"),
                  pre_class=("pre_class", "first"),
                  pre_soma_side=("pre_soma_side", "first"),
                  n_bilateral_clock_types=("clock_type", "nunique"),
                  n_bilateral_L=("n_targets_L", "sum"),
                  n_bilateral_R=("n_targets_R", "sum"),
                  n_bilateral_clock_neurons=("n_targets", "sum"),
                  syn_bilateral=("syn_total", "sum")))
        g = g.merge(v["per_neuron_gated"], on="bodyId_pre", how="left")
        for c in ("n_all_gated_clock_neurons", "n_all_gated_clock_types"):
            g[c] = g[c].fillna(0).astype(int)
        g["syn_all_gated"] = g.syn_all_gated.fillna(0.0)
        g["n_unilateral_only_clock_neurons"] = (
            g.n_all_gated_clock_neurons - g.n_bilateral_clock_neurons)
        g = g.sort_values(
            ["n_bilateral_clock_neurons", "syn_bilateral",
             "n_all_gated_clock_neurons"],
            ascending=False).reset_index(drop=True)
        g.insert(0, "rank", np.arange(1, len(g) + 1))
        g.insert(0, "dataset", lab)
        out[lab] = g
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
    })
    return mpl


def _save(fig, name):
    import matplotlib.pyplot as plt
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", format="png", dpi=300,
                transparent=True, bbox_inches="tight", pad_inches=0.1)
    fig.savefig(FIGURES / f"{name}.svg", format="svg", transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    log(f"[193]   {name}.png / {name}.svg")


def _fig_counts(vols):
    import matplotlib.pyplot as plt
    # common order: mean FAFB+MCNS strict bilateral neuron count
    f = vols["FAFB"]["summary"].set_index("clock_type")["n_bilateral_neurons"]
    m = vols["MCNS"]["summary"].set_index("clock_type")["n_bilateral_neurons"]
    order = ((f + m) / 2.0).sort_values(ascending=False).index.tolist()
    x = np.arange(len(order))
    fig, axes = plt.subplots(1, 3, figsize=(17.0, 5.8), sharey=True)
    for ax, lab in zip(axes, ORDER):
        s = vols[lab]["summary"].set_index("clock_type").loc[order]
        totals = s.n_bilateral_neurons.values
        ax.bar(x, totals, color="#7C8FA6", width=0.8)
        for xi, v in zip(x, totals):
            if v:
                ax.text(xi, v + 0.4, int(v), ha="center", va="bottom",
                        fontsize=5.5)
        ax.set_xticks(x)
        ax.set_xticklabels(order, rotation=90, fontsize=5.5)
        ax.set_title(lab)
        ax.set_ylabel("non-clock upstream neurons" if lab == "FAFB" else "")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.suptitle("Non-clock upstream neurons projecting to both L and R "
                 "clock neurons of the same type\n"
                 "(>=3 synapses per bodyId pair; FAFB+MCNS mean order)",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "bilateral_counts_by_clock_type")


def _fig_classes(vols):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    f = vols["FAFB"]["summary"].set_index("clock_type")["n_bilateral_neurons"]
    m = vols["MCNS"]["summary"].set_index("clock_type")["n_bilateral_neurons"]
    order = ((f + m) / 2.0).sort_values(ascending=False).index.tolist()
    x = np.arange(len(order))
    fig, axes = plt.subplots(1, 3, figsize=(17.0, 5.8), sharey=True)
    for ax, lab in zip(axes, ORDER):
        d = vols[lab]["strict"]
        counts = np.zeros((len(order), len(CLASS_ORDER)))
        for i, typ in enumerate(order):
            sub = d[d.clock_type == typ]
            for j, cls in enumerate(CLASS_ORDER):
                counts[i, j] = sub[sub.pre_class == cls].bodyId_pre.nunique()
        bottom = np.zeros(len(order))
        for j, cls in enumerate(CLASS_ORDER):
            vals = counts[:, j]
            if not vals.any():
                continue
            ax.bar(x, vals, bottom=bottom, color=CLASS_COLOR[cls],
                   width=0.8, label=cls)
            bottom += vals
        ax.set_xticks(x)
        ax.set_xticklabels(order, rotation=90, fontsize=5.5)
        ax.set_title(lab)
        ax.set_ylabel("non-clock upstream neurons" if lab == "FAFB" else "")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    handles = [Patch(facecolor=CLASS_COLOR[c], label=c)
               for c in CLASS_ORDER if c in set(
                   vols["FAFB"]["strict"].pre_class)
               | set(vols["MCNS"]["strict"].pre_class)
               | set(vols["BANC"]["strict"].pre_class)]
    fig.legend(handles=handles, loc="lower center", ncol=6, frameon=False,
               fontsize=7.5, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Non-clock bilateral upstream neurons by broad class, "
                 "per clock type", fontsize=11)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    _save(fig, "bilateral_classes_by_clock_type")


# --------------------------------------------------------------------------- #
# Writers
# --------------------------------------------------------------------------- #
def _write(name, frame):
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / name
    frame.to_csv(path, index=False)
    log(f"[193]   {path.name} ({len(frame):,} rows)")
    return path


def _readme(vols, fm, files, tops, aligned, aligned_summary, hub,
            hub_types):
    lines = [
        "# `bilateral/` — upstream neurons projecting to both sides of one clock type",
        "",
        "For each of the 32 clock types, which **individual non-clock",
        "presynaptic neurons** synapse (>=3 synapses) onto at least one",
        "**left** and one **right** clock neuron of that **same type**?",
        "The tables also keep the looser **population-only** case where no",
        "single neuron reaches both sides but the upstream type",
        "collectively does.",
        "",
        "## Method",
        "",
        "- Direct bodyId pairs from DROCAT's connection cache, ROI slices",
        "  collapsed, **>=3 synapses**, bodyId autapses removed.",
        "- Clock membership is the canonical 32-type roster (242 / 245 / 197).",
        "- **Non-clock upstream only.** Presynaptic clock neurons are removed;",
        "  clock-to-clock connectivity is covered by `63`/`131`/`132`.",
        "- Sides: FAFB `hemisphere`; MCNS `somaSide` (with `rootSide`",
        "  fallback); BANC the curated 197-neuron side table, which fills",
        "  six release blanks. BANC reads **101 L / 96 R / 0 U**; the",
        "  single BANC `s-CPDN3d3` neuron is right-side only, so no bilateral",
        "  upstream can exist for it there.",
        "- A **strict bilateral neuron** is one bodyId with >=1 >=3-synapse",
        "  pair to an L clock body of type T and >=1 to an R clock body of T.",
        "- **Type-level 1 % gate.** The upstream type -> clock-type edge must",
        "  clear `connection_ratio_adj > 1 %` in `183`'s L1 table. A strict",
        "  body whose upstream type fails the gate is removed and counted.",
        "  BodyId pairs still need >=3 synapses; the gate is type-level.",
        "- Upstream types are AUTO-mapped to the male-CNS v1.0 namespace for",
        "  the FAFB+MCNS shared table; native spellings stay in the tables.",
        "",
        "## Results",
        "",
        "| dataset | strict before gate | gate dropped | strict rows after | unique non-clock bodies | clock types with >=1 | single-neuron type routes | population-only type routes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lab in ORDER:
        s = vols[lab]["summary"]
        d = vols[lab]["strict"]
        ug = vols[lab]["strict_ungated"]
        lines.append(
            f"| {lab} | {len(ug):,} | {len(ug)-len(d):,} | {len(d):,} | "
            f"{d.bodyId_pre.nunique():,} | "
            f"{int((s.n_bilateral_neurons > 0).sum())}/32 | "
            f"{int(s.n_bilateral_types_single.sum()):,} | "
            f"{int(s.n_population_only_types.sum()):,} |")
    zero = {lab: vols[lab]["summary"].query(
        "n_bilateral_neurons == 0").clock_type.tolist() for lab in ORDER}
    n_unlab = vols["MCNS"]["strict_ungated"].loc[
        (vols["MCNS"]["strict_ungated"].pre_key == "MCNS:unlabelled")
        & (~vols["MCNS"]["strict_ungated"].pass_1pct),
        "bodyId_pre"].nunique()
    lines += [
        "",
        "**No strict bilateral neuron:** " + "; ".join(
            f"{lab}: " + (", ".join(zero[lab]) if zero[lab] else "none")
            for lab in ORDER) + ".",
        "",
        f"MCNS had **{n_unlab}** strict bodies of unlabelled upstream types",
        "before the gate; they fail the type gate and are dropped.",
        "",
        "**Top clock types by non-clock strict bilateral neuron count**",
        "",
    ]
    for lab in ORDER:
        s = vols[lab]["summary"].sort_values(
            "n_bilateral_neurons", ascending=False).head(8)
        lines.append(f"- **{lab}:** " + "; ".join(
            f"{r.clock_type} {int(r.n_bilateral_neurons)}"
            for r in s.itertuples()))
    lines += [
        "",
        "**Top non-clock upstream types across all clock types** (strict",
        "bilateral neurons):",
        "",
    ]
    for lab in ORDER:
        d = vols[lab]["strict"]
        if d.empty:
            continue
        g = (d.groupby(["pre_key", "pre_class"], dropna=False)
             .agg(n=("bodyId_pre", "nunique"),
                  syn=("syn_total", "sum"))
             .reset_index().sort_values(["n", "syn"], ascending=False).head(10))
        lines.append(f"- **{lab}:** " + "; ".join(
            f"{r.pre_key} ({int(r.n)})" for r in g.itertuples()))
    lines += [
        "",
        "**Top individual non-clock upstream neurons** (strict bilateral;",
        "`bil` = distinct clock neurons of the clock types reached on both sides,",
        "`L + R`; `gated` adds unilateral clock targets of upstream types",
        "that also pass the 1 % gate):",
        "",
    ]
    for lab in ORDER:
        lines.append(f"- **{lab}:** " + "; ".join(
            f"{r.rank}. {r.pre_display} {r.pre_soma_side} "
            f"({int(r.n_bilateral_L)} L + {int(r.n_bilateral_R)} R = "
            f"{int(r.n_bilateral_clock_neurons)} bil over "
            f"{int(r.n_bilateral_clock_types)} types; "
            f"{int(r.n_all_gated_clock_neurons)} gated; "
            f"{r.syn_bilateral:.0f} syn)"
            for r in tops[lab].head(8).itertuples()))
    lines += [
        "",
        "**Merged L/R upstream groups.** For each non-clock upstream type,",
        "the L-side and R-side cells' **bilateral** clock-target weight",
        "vectors are compared (only clock types where the cell is strict on",
        "both sides); the sides are merged when cosine >= 0.70 and",
        "target-set Jaccard >= 0.50. `union` is the number of distinct",
        "clock neurons reached by the merged group.",
        "",
    ]
    for lab in ORDER:
        lm = vols[lab]["lr_merge"]
        merged = lm[lm.merge_status == "merged"].head(8)
        n_m = int((lm.merge_status == "merged").sum())
        n_k = int((lm.merge_status == "kept_separate").sum())
        n_o = int((lm.merge_status == "one_side_only").sum())
        lines.append(
            f"- **{lab}** ({n_m} merged, {n_k} kept separate, "
            f"{n_o} one-sided): " + "; ".join(
                f"{r.pre_display} ({int(r.n_cells_L)}+{int(r.n_cells_R)} "
                f"cells; {int(r.targets_L)}+{int(r.targets_R)} -> "
                f"{int(r.union_targets)} union; cos {r.cosine:.2f}, "
                f"jac {r.jaccard:.2f}; {r.syn_total:.0f} syn)"
                for r in merged.itertuples()))
    lines += [
        "",
        "BANC's largest single-neuron hubs (SMP518 L, SMP517 R, SLP270 L)",
        "are one-sided, so they have no contralateral partner to merge.",
    ]
    if not fm.empty:
        lines += [
            "",
            f"**FAFB+MCNS shared type routes.** {len(fm):,} upstream types",
            f"collectively reach both sides in both volumes;",
            f"**{int(fm.strict_both.sum()):,}** have a strict single-neuron",
            "bilateral neuron in both. See `tables/04_fmshared_bilateral_types.csv`.",
        ]
    s = aligned_summary
    lines += [
        "",
        "**FAFB+MCNS aligned upstream types (BANC excluded).** FAFB and",
        "MCNS `pre_key` values are mapper keys in the male-CNS namespace;",
        "an outer join keeps shared and one-volume-only types. Per-type",
        "targets are the `06` **bilateral** union counts (overlaps between",
        "types count again); the `cum_*` columns add new distinct clock",
        "neurons in rank order.",
        "",
        f"- **{s['shared']} shared / {s['FAFB_only']} FAFB-only / "
        f"{s['MCNS_only']} MCNS-only** ({s['types_total']} aligned types).",
        f"- **Summed targets:** FAFB {s['targets_sum_FAFB']:,} + MCNS "
        f"{s['targets_sum_MCNS']:,} = **{s['targets_sum_all']:,}** "
        "target instances.",
        f"- **Unique coverage:** shared types alone cover "
        f"**{s['shared_coverage_FAFB']}/{s['clock_FAFB']}** FAFB and "
        f"**{s['shared_coverage_MCNS']}/{s['clock_MCNS']}** MCNS clock "
        f"neurons; all aligned types reach **{s['coverage_FAFB']}/"
        f"{s['clock_FAFB']}** and **{s['coverage_MCNS']}/"
        f"{s['clock_MCNS']}**. The unique types add "
        f"**{s['coverage_FAFB'] - s['shared_coverage_FAFB']}** FAFB and "
        f"**{s['coverage_MCNS'] - s['shared_coverage_MCNS']}** MCNS clock "
        "neurons.",
        f"- **Merged in both volumes:** {s['merged_both_types']} types, "
        f"{s['merged_both_targets_FAFB']}+"
        f"{s['merged_both_targets_MCNS']}="
        f"{s['merged_both_targets_FAFB'] + s['merged_both_targets_MCNS']} "
        f"target instances, unique coverage "
        f"{s['merged_both_coverage_FAFB']}/{s['clock_FAFB']} FAFB + "
        f"{s['merged_both_coverage_MCNS']}/{s['clock_MCNS']} MCNS.",
    ]
    top = aligned.head(10)
    lines.append("- **Top aligned types** (FAFB + MCNS = sum): " + "; ".join(
        f"{r.pre_display} ({int(r.targets_FAFB)}+{int(r.targets_MCNS)}="
        f"{int(r.targets_sum)}; {r.status})"
        for r in top.itertuples()))
    lines += [
        "",
        "**Hub-clock upstream neurons (FAFB/MCNS; BANC excluded).** Top",
        "strict bilateral non-clock neurons per clock type, ranked by the",
        "number of L+R clock targets (`05`-style; unilateral contacts are",
        "not counted here):",
        "",
    ]
    for ct in HUB_TYPES:
        for lab in ("FAFB", "MCNS"):
            sub = hub[(hub.clock_type == ct) & (hub.dataset == lab)].head(5)
            lines.append(f"- **{ct} / {lab}:** " + "; ".join(
                f"{r.pre_display} {r.pre_soma_side} "
                f"({int(r.n_targets_L)}+{int(r.n_targets_R)}="
                f"{int(r.n_targets)}; {r.syn_total:.0f} syn)"
                for r in sub.itertuples()))
    overlaps = {}
    for lab in ("FAFB", "MCNS"):
        s1 = set(hub[(hub.clock_type == "5th-LNv")
                     & (hub.dataset == lab)].bodyId_pre)
        s2 = set(hub[(hub.clock_type == "LNd_CRY+_ITP+")
                     & (hub.dataset == lab)].bodyId_pre)
        s3 = set(hub[(hub.clock_type == "DN1pA")
                     & (hub.dataset == lab)].bodyId_pre)
        overlaps[lab] = (len(s1 & s2), len(s3 & (s1 | s2)))
    lines += [
        "",
        "5th-LNv and LNd_CRY+_ITP+ share "
        f"**{overlaps['FAFB'][0]} FAFB / {overlaps['MCNS'][0]} MCNS** "
        "upstream bodies (all aMe12 here); DN1pA shares "
        f"**{overlaps['FAFB'][1]} / {overlaps['MCNS'][1]}** with them.",
        "",
        "**Hub upstream merged by type (FAFB/MCNS; BANC excluded).**",
        "Cells of one upstream type are pooled across the three hub clock",
        "types; `n_targets` is the union of distinct clock neurons, so a",
        "type feeding both 5th-LNv and LNd_CRY+_ITP+ is not double-counted.",
        "",
    ]
    for lab in ("FAFB", "MCNS"):
        t = hub_types[hub_types.dataset == lab]
        lines.append(f"- **{lab}** ({len(t)} types): " + "; ".join(
            f"{r.pre_display} [{r.group}; {int(r.n_cells)} cells; "
            f"{int(r.n_clock_types)} clock type(s); "
            f"{int(r.targets_L)}+{int(r.targets_R)}="
            f"{int(r.n_targets)} targets; {r.syn_total:.0f} syn]"
            for r in t.itertuples()))
    lines += [
        "",
        "No upstream type feeds both groups: DN1pA's central inputs and the",
        "5th-LNv/LNd visual inputs are disjoint.",
    ]
    lines += [
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/01_bilateral_neurons_<ds>.csv` | one row per strict bilateral non-clock neuron: clock type, bodyId, type/key, class, side, L/R target counts and synapses, ipsi/contra |",
        "| `tables/02_summary_by_clock_type_<ds>.csv` | per clock type: L/R/U clock counts, strict/population-only counts, synapses, top non-clock neurons/types |",
        "| `tables/03_bilateral_types_<ds>.csv` | per (clock type, non-clock upstream type): strict vs population-only mode and L/R reach |",
        "| `tables/04_fmshared_bilateral_types.csv` | FAFB+MCNS collective non-clock bilateral types, strict-both flag, BANC status |",
        "| `tables/05_top_upstream_neurons_<ds>.csv` | every strict bilateral non-clock neuron ranked, with bilateral L/R clock targets, clock types, and all 1 %-gated clock targets |",
        "| `tables/06_lr_merge_by_type_<ds>.csv` | per non-clock upstream type: L/R cell counts, L/R and union targets, shared targets, cosine/Jaccard, merge status, member bodyIds |",
        "| `tables/07_fm_aligned_types.csv` | FAFB+MCNS mapper-aligned upstream types (shared + unique), per-type targets and cumulative unique clock coverage; BANC excluded |",
        "| `tables/08_hub_clock_upstream.csv` | FAFB/MCNS strict bilateral non-clock neurons for 5th-LNv, LNd_CRY+_ITP+ and DN1pA, ranked by L+R clock targets |",
        "| `tables/09_hub_upstream_by_type.csv` | those neurons merged by upstream type, with group, cells, clock types, distinct L/R targets and synapses |",
        "| `figures/bilateral_counts_by_clock_type.{png,svg}` | strict bilateral non-clock neurons per clock type |",
        "| `figures/bilateral_classes_by_clock_type.{png,svg}` | the same, split by visual / central / sensory_other / other |",
        "",
        "## Caveats",
        "",
        "- **Clock-to-clock excluded.** Presynaptic clock neurons are removed",
        "  from every table; the intra-clock network is covered by",
        "  `63`/`131`/`132`.",
        "- **Aligned coverage.** `07` excludes BANC. Per-type target counts",
        "  overlap, so their sum is target instances, not unique coverage;",
        "  the `cum_*` columns are unique clock neurons per volume. FAFB and",
        "  MCNS clock bodyIds are dataset-specific, so the two coverages add",
        "  rather than deduplicate across volumes.",
        "- **Structural, not functional.** A neuron with synapses on both sides",
        "  is not proof of a functional bilateral drive; the >=3 floor is a",
        "  detection floor.",
        "- **Single-neuron vs population.** A strict row is one bodyId; a",
        "  population-only type reaches both sides through different neurons",
        "  and is flagged as such, not counted as a strict neuron.",
        "- **L/R merge is type-level.** All L cells and all R cells of a",
        "  non-clock upstream type are pooled; cosine >= 0.70 and target-set",
        "  Jaccard >= 0.50 on their **bilateral** clock-target vectors merge",
        "  the two sides. Unilateral clock contacts are excluded from `06`/",
        "  `07` (they remain in `05`'s all-gated column). It is a connectivity",
        "  grouping, not a morphological cell pairing; members are in `06`.",
        "- **Side assignment.** FAFB/MCNS use the release side columns; BANC",
        "  uses the curated 197-neuron table. Upstream body sides are reported",
        "  where known, but the bilateral test is about its L/R **targets**.",
        "- **Gate level.** The 1 % adjusted-ratio gate is applied to the",
        "  upstream **type** -> clock-type edge; an individual body can pass",
        "  that type edge without itself carrying 1 %. The strict bodyId",
        "  pairs still use the >=3-synapse floor.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/"
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/193_clock_upstream_bilateral.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="193 bilateral clock upstream")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--skip-figures", action="store_true")
    args = ap.parse_args()
    log(f"[193] bilateral clock upstream — {datetime.now():%Y-%m-%d %H:%M:%S}")
    roster = _roster()
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    existing = sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png")) \
        + sorted(FIGURES.glob("*.svg"))
    for extra in (OUT / "README.md", OUT / "manifest.json"):
        if extra.is_file():
            existing.append(extra)
    if existing:
        moved = be.archive_superseded_all(existing)
        log(f"[193] archived {len(moved)} prior deliverable files to "
            f"{moved[0].parent if moved else ''}")
    vols = {}
    files = []
    for lab in ORDER:
        log(f"[193] {lab}")
        v = _load_volume(lab, snap, roster)
        vols[lab] = v
        files.append(_write(f"01_bilateral_neurons_{META[lab]['safe']}.csv",
                            v["strict"]))
        files.append(_write(f"02_summary_by_clock_type_{META[lab]['safe']}.csv",
                            v["summary"]))
        files.append(_write(f"03_bilateral_types_{META[lab]['safe']}.csv",
                            v["types"]))
        s = v["summary"]
        log(f"[193] {lab}: strict {int(s.n_bilateral_neurons.sum()):,} "
            f"non-clock neurons / {int((s.n_bilateral_neurons > 0).sum())}/32 "
            f"types; unique {int(v['strict'].bodyId_pre.nunique()):,}")
    tops = _top_neurons(vols)
    for lab in ORDER:
        files.append(_write(
            f"05_top_upstream_neurons_{META[lab]['safe']}.csv", tops[lab]))
        t = tops[lab].head(3)
        log(f"[193] {lab} top bilateral: " + "; ".join(
            f"{r.pre_display} {r.pre_soma_side} "
            f"{int(r.n_bilateral_clock_neurons)}"
            for r in t.itertuples()))
        lm = vols[lab]["lr_merge"]
        files.append(_write(
            f"06_lr_merge_by_type_{META[lab]['safe']}.csv", lm))
        merged = lm[lm.merge_status == "merged"]
        log(f"[193] {lab} L/R merge: {len(merged)} types merged / "
            f"{int((lm.merge_status == 'kept_separate').sum())} kept / "
            f"{int((lm.merge_status == 'one_side_only').sum())} one-sided")
    fm = _fmshared(vols)
    if not fm.empty:
        files.append(_write("04_fmshared_bilateral_types.csv", fm))
    aligned, aligned_summary = _fm_aligned(vols)
    files.append(_write("07_fm_aligned_types.csv", aligned))
    log(f"[193] FAFB+MCNS aligned: {aligned_summary['shared']} shared / "
        f"{aligned_summary['FAFB_only']} FAFB-only / "
        f"{aligned_summary['MCNS_only']} MCNS-only; coverage "
        f"{aligned_summary['coverage_FAFB']}/"
        f"{aligned_summary['clock_FAFB']} + "
        f"{aligned_summary['coverage_MCNS']}/"
        f"{aligned_summary['clock_MCNS']} clock neurons")
    hub = pd.concat(
        [vols[lab]["strict"].assign(dataset=lab) for lab in ("FAFB", "MCNS")],
        ignore_index=True)
    hub = hub[hub.clock_type.isin(HUB_TYPES)].copy()
    hub["rank_by_targets"] = (
        hub.sort_values(["dataset", "clock_type", "n_targets", "syn_total"],
                        ascending=[True, True, False, False])
        .groupby(["dataset", "clock_type"]).cumcount() + 1)
    hub = hub.sort_values(
        ["clock_type", "dataset", "rank_by_targets"]).reset_index(drop=True)
    hub = hub[["dataset", "clock_type", "rank_by_targets", "bodyId_pre",
               "pre_display", "pre_key", "pre_class", "pre_soma_side",
               "n_targets_L", "n_targets_R", "n_targets", "syn_total",
               "n_pairs"]]
    files.append(_write("08_hub_clock_upstream.csv", hub))
    for ct in HUB_TYPES:
        n_f = int(hub[(hub.clock_type == ct) & (hub.dataset == "FAFB")]
                  .bodyId_pre.nunique())
        n_m = int(hub[(hub.clock_type == ct) & (hub.dataset == "MCNS")]
                  .bodyId_pre.nunique())
        log(f"[193] {ct}: {n_f} FAFB / {n_m} MCNS bilateral upstream neurons")
    hub_types = pd.concat(
        [vols[lab]["hub_by_type"] for lab in ("FAFB", "MCNS")],
        ignore_index=True)
    hub_types["rank"] = hub_types.groupby("dataset").cumcount() + 1
    hub_types = hub_types[[
        "dataset", "rank", "group", "pre_key", "pre_display", "pre_class",
        "clock_types", "n_clock_types", "n_cells", "n_cells_L", "n_cells_R",
        "n_targets", "targets_L", "targets_R", "syn_total"]]
    files.append(_write("09_hub_upstream_by_type.csv", hub_types))
    log(f"[193] hub upstream types: "
        f"{int((hub_types.dataset == 'FAFB').sum())} FAFB / "
        f"{int((hub_types.dataset == 'MCNS').sum())} MCNS")
    if not args.skip_figures:
        _fig_counts(vols)
        _fig_classes(vols)
        files += sorted(FIGURES.glob("*.png")) + sorted(FIGURES.glob("*.svg"))
    (OUT / "README.md").write_text(
        _readme(vols, fm, files, tops, aligned, aligned_summary, hub,
                hub_types),
        encoding="utf-8")
    manifest = {
        "script": "analysis/193_clock_upstream_bilateral.py",
        "operation": "193 — non-clock upstream neurons projecting to both "
                     "sides of the same clock type",
        "stamp": args.stamp,
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "basis": "direct bodyId pairs >=3; autapses removed; non-clock "
                 "upstream only (clock-to-clock excluded); canonical "
                 "32-type clock roster; type-level connection_ratio_adj "
                 ">1% gate from 183; strict single-neuron bilateral; L/R "
                 "type merge at cosine >=0.70 and target Jaccard >=0.50",
        "sides": {lab: "FAFB hemisphere / MCNS somaSide / BANC curated 197 "
                       "side table" for lab in ORDER},
        "counts": {lab: {
            "strict_before_gate": len(v["strict_ungated"]),
            "gate_dropped": len(v["strict_ungated"]) - len(v["strict"]),
            "before_unique": int(v["strict_ungated"].bodyId_pre.nunique()),
            "strict_rows": len(v["strict"]),
            "unique_bodies": int(v["strict"].bodyId_pre.nunique()),
            "clock_types_with_strict": int(
                (v["summary"].n_bilateral_neurons > 0).sum()),
            "non_clock_unique": int(v["strict"].bodyId_pre.nunique()),
            "population_only_types": int(
                v["summary"].n_population_only_types.sum()),
        } for lab, v in vols.items()},
        "fmshared": {"types": len(fm),
                     "strict_both": int(fm.strict_both.sum())
                     if not fm.empty else 0},
        "lr_merge": {lab: {
            "merged_types": int(
                (v["lr_merge"].merge_status == "merged").sum()),
            "kept_separate": int(
                (v["lr_merge"].merge_status == "kept_separate").sum()),
            "one_side_only": int(
                (v["lr_merge"].merge_status == "one_side_only").sum()),
        } for lab, v in vols.items()},
        "fm_aligned": aligned_summary,
        "files": [str(Path(p).relative_to(be.PROJECT)) for p in files],
        "file_digests": [
            {"path": str(Path(p).relative_to(be.PROJECT)),
             "sha256": cs.sha256(Path(p)),
             "bytes": Path(p).stat().st_size} for p in files],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-bilateral")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    prov = be.provenance()
    rec = [
        f"# 193 — non-clock bilateral clock upstream neurons  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** For each of the 32 clock types, which individual",
        "non-clock presynaptic neurons synapse (>=3) onto both a left and a",
        "right clock neuron of the same type, in FAFB, MCNS and BANC?",
        "",
        "**Method.** Direct bodyId cache scan at >=3 synapses, autapses",
        "removed; clock roster 242/245/197; sides from FAFB `hemisphere`,",
        "MCNS `somaSide` and the curated BANC 197 side table. A strict",
        "bilateral neuron has >=1 L and >=1 R target of the same clock type;",
        "population-only types are kept separately. The upstream type ->",
        "clock-type edge must clear `connection_ratio_adj > 1 %` in `183`'s",
        "L1 table; strict bodies of types that fail the gate are dropped.",
        "Only non-clock presynaptic neurons are kept; clock-to-clock pairs",
        "are excluded. Upstream types are AUTO-mapped for the F/M shared",
        "table.",
        "",
        "**Counts.** " + "; ".join(
            f"{lab} {v['strict'].bodyId_pre.nunique():,} unique strict "
            f"non-clock bodies / {len(v['strict']):,} body–clock-type rows "
            f"after a 1 % type gate ({len(v['strict_ungated']):,} before, "
            f"{len(v['strict_ungated'])-len(v['strict']):,} dropped) over "
            f"{int((v['summary'].n_bilateral_neurons > 0).sum())}/32 types"
            for lab, v in vols.items()) + ".",
        "",
        f"**FAFB+MCNS shared.** {len(fm):,} collective bilateral upstream",
        f"types; {int(fm.strict_both.sum()) if not fm.empty else 0:,} are",
        "strict in both volumes.",
        "",
        "**Top non-clock bilateral neuron.** " + "; ".join(
            f"{lab} {r.pre_display} {r.pre_soma_side} "
            f"({int(r.n_bilateral_clock_neurons)} clock neurons over "
            f"{int(r.n_bilateral_clock_types)} types)"
            for lab in ORDER
            for r in tops[lab].head(1).itertuples()) + ".",
        "",
        "**L/R merge.** " + "; ".join(
            f"{lab} {int((v['lr_merge'].merge_status == 'merged').sum())} "
            f"types merged (cos >= {MERGE_COS:.2f}, Jaccard >= "
            f"{MERGE_JAC:.2f})"
            for lab, v in vols.items()) + ".",
        "",
        "**Top merged group.** " + "; ".join(
            f"{lab} {r.pre_display} ({int(r.n_cells_L)}+{int(r.n_cells_R)} "
            f"cells; {int(r.targets_L)}+{int(r.targets_R)} -> "
            f"{int(r.union_targets)} union clock neurons)"
            for lab in ORDER
            for r in vols[lab]["lr_merge"]
            .query("merge_status == 'merged'").head(1).itertuples()) + ".",
        "",
        "**FAFB+MCNS aligned (BANC excluded).** "
        f"{aligned_summary['shared']} shared / "
        f"{aligned_summary['FAFB_only']} FAFB-only / "
        f"{aligned_summary['MCNS_only']} MCNS-only; summed targets "
        f"{aligned_summary['targets_sum_FAFB']:,} + "
        f"{aligned_summary['targets_sum_MCNS']:,} = "
        f"{aligned_summary['targets_sum_all']:,}; shared types cover "
        f"{aligned_summary['shared_coverage_FAFB']}/"
        f"{aligned_summary['clock_FAFB']} + "
        f"{aligned_summary['shared_coverage_MCNS']}/"
        f"{aligned_summary['clock_MCNS']} clock neurons, all aligned "
        f"{aligned_summary['coverage_FAFB']}/"
        f"{aligned_summary['clock_FAFB']} + "
        f"{aligned_summary['coverage_MCNS']}/"
        f"{aligned_summary['clock_MCNS']}. Merged-in-both subset: "
        f"{aligned_summary['merged_both_types']} types, "
        f"{aligned_summary['merged_both_targets_FAFB']+aligned_summary['merged_both_targets_MCNS']}"
        " instances, coverage "
        f"{aligned_summary['merged_both_coverage_FAFB']}/"
        f"{aligned_summary['clock_FAFB']} + "
        f"{aligned_summary['merged_both_coverage_MCNS']}/"
        f"{aligned_summary['clock_MCNS']}.",
        "",
        "**Top aligned types.** " + "; ".join(
            f"{r.pre_display} {int(r.targets_FAFB)}+"
            f"{int(r.targets_MCNS)}={int(r.targets_sum)}"
            for r in aligned.head(5).itertuples()) + ".",
        "",
        "**Hub-clock upstream.** " + "; ".join(
            f"{ct} {int(hub[(hub.clock_type == ct) & (hub.dataset == 'FAFB')].bodyId_pre.nunique())}"
            f" FAFB / {int(hub[(hub.clock_type == ct) & (hub.dataset == 'MCNS')].bodyId_pre.nunique())}"
            " MCNS" for ct in HUB_TYPES)
        + ". aMe12 dominates 5th-LNv and LNd_CRY+_ITP+; DN1pA's",
        "upstream set is disjoint from theirs.",
        "",
        "**Hub upstream merged by type.** " + "; ".join(
            f"{lab} {len(hub_types[hub_types.dataset == lab])} types ("
            + ", ".join(
                f"{g} {int((hub_types[(hub_types.dataset == lab) & (hub_types.group == g)]).shape[0])}"
                for g in ("5th-LNv+LNd_CRY+_ITP+", "DN1pA"))
            + "); top "
            + ", ".join(
                f"{r.pre_display} {int(r.n_targets)} targets/"
                f"{r.syn_total:.0f} syn"
                for r in hub_types[hub_types.dataset == lab].head(3)
                .itertuples())
            for lab in ("FAFB", "MCNS")) + ".",
        "",
        "**Caveat.** Structural >=3-synapse count, not a functional test;",
        "the 1 % adjusted-ratio gate is applied to the upstream type -> clock",
        "type edge, not to the individual body. Clock-to-clock pairs are",
        "excluded. BANC s-CPDN3d3 is right-side only.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`,",
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/193_clock_upstream_bilateral.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[193] record: {record}")
    log("[193] DONE")


if __name__ == "__main__":
    main()
