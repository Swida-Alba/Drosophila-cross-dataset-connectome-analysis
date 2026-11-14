#!/usr/bin/env python
"""187 — does an inhibitory two-layer shell stabilize the clock?

Hypothesis (user, 2026-11-02)
    Clock neurons may be wrapped by an inhibition->inhibition,
    excitation->inhibition or inhibition->excitation two-layer motif, so
    most incoming signal cannot drive a large clock response and the
    clock stays stable.

Question
    Do the two upstream layers found by `183` actually form such a
    shell? Concretely: (1) is the clock's direct (layer-1) input
    inhibitory-dominated? (2) Is the layer-2 input onto layer-1 biased
    toward the three inhibitory-involving motifs, and does it cover most
    of the excitatory drive? (3) Are the two layers embedded in feedback
    cycles through the clock, or are they mostly feedforward?

Method
    Reads `183`'s per-dataset L1/L2 tables (types, NT majority, weight,
    participating neurons, realized bodyId paths) and its type-edge
    aggregate, rebuilt from the same cache when the ignored aggregate
    cache is absent. Transmitter signs:
        E = acetylcholine, glutamate
        I = GABA, glutamate
        O = dopamine, serotonin, octopamine, tyramine, histamine
            (modulatory/other)
        U = unknown / mixed / unclear
    A motif is a realized L2 route W -> U attributed to clock type T,
    paired with U's L1 sign. The analysis is weight-, neuron- and
    route-weighted; `glutamate = inhibitory` and `NT agreement >= 0.8`
    are run as sensitivities because glutamate can be inhibitory and a
    type majority can hide heterogeneity. BANC's predicted NT is carried
    but explicitly discounted after its verified-NT contradiction.

Outputs
    data/clock-upstream-2hop/hypothesis_inhibition_wrap/
      README.md, manifest.json
      tables/01_sign_composition_<ds>.csv
      tables/02_motif_matrix_<ds>.csv
      tables/03_motif_enrichment_<ds>.csv
      tables/04_by_clock_type_<ds>.csv
      tables/05_fmshared_motifs.csv
      tables/06_feedback_cycles_<ds>.csv
      tables/07_sensitivity_glut_E.csv
      tables/08_sensitivity_agreement.csv
      tables/09_verdict_summary.csv
      figures/sign_matrix_by_dataset.{png,svg}
      figures/motif_composition_by_clock_type.{png,svg}
      figures/hypothesis_summary.{png,svg}
    records/2026-11-02_type_mapper-clock-upstream-2hop-inhibition-wrap/

Rule
    Anatomy and transmitter identity, not physiology. A motif's presence
    or weight is not proof of shunting inhibition, receptor sign or
    functional suppression. The verdict is therefore about whether the
    anatomical motif is *dominant* enough to be a clock-wide shell, not
    whether any inhibitory synapse exists.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import _clock_network_32types_support as cs  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m183", Path(__file__).with_name("183_clock_upstream_2hop.py"))
m183 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m183)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop"
OUT = ROOT / "hypothesis_inhibition_wrap"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PARENT_TABLES = ROOT / "tables"
AGG_CACHE = be.PROCESSED / "clock_upstream_2hop"
ORDER = ["FAFB", "MCNS", "BANC"]
SAFE = {lab: m183.DATASETS[lab]["safe"] for lab in ORDER}
TYPE32 = list(m183.TYPE32)

E_NT = {"acetylcholine"}
I_NT = {"glutamate", "gaba"}
O_NT = {"dopamine", "serotonin", "octopamine", "tyramine", "histamine"}
U_NT = {"", "unknown", "mixed", "unclear", "nan", "none", "<na>"}
SIGNS = ["E", "I", "O", "U"]
EI = ["E", "I"]
NT_COLOR = {"E": "#D95F02", "I": "#1F4E79", "O": "#7B3294",
            "U": "#BDBDBD"}


def log(*a):
    print(*a, flush=True)


def sign(value, glut_e: bool = False) -> str:
    """ACh is the only excitatory transmitter; Glut and GABA are inhibitory.

    Histamine and the amine transmitters are `O` (modulatory/other); unknown
    is `U`. `glut_e=True` is the counterfactual (Glut excitatory) used only
    by the sensitivity table.
    """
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


def load_agg(lab: str, snap) -> pd.DataFrame:
    """The full type-edge aggregate; cached under the ignored prefix."""
    AGG_CACHE.mkdir(parents=True, exist_ok=True)
    cache = AGG_CACHE / f"type_edges_{SAFE[lab]}.parquet"
    if cache.is_file():
        log(f"[187] {lab}: aggregate cache {cache.name}")
        return pd.read_parquet(cache)
    log(f"[187] {lab}: rebuilding the type-edge aggregate (no cache)")
    vol = m183.build_volume(lab, snap)
    agg = vol["agg"].copy()
    agg.to_parquet(cache, index=False)
    log(f"[187] {lab}: aggregate cached ({len(agg):,} type edges)")
    return agg


def load_tables(lab: str):
    l1 = pd.read_csv(PARENT_TABLES / f"01_layer1_by_clock_type_{SAFE[lab]}.csv",
                     dtype={"clock_type": str, "upstream_key": str})
    l2 = pd.read_csv(PARENT_TABLES / f"02_layer2_by_clock_type_{SAFE[lab]}.csv",
                     dtype={"clock_type": str, "via": str,
                            "upstream_key": str})
    l1["sign"] = [sign(v) for v in l1.nt_majority]
    l2["sign"] = [sign(v) for v in l2.nt_majority]
    via = l1[["clock_type", "upstream_key", "sign", "nt_majority",
              "nt_agreement"]].rename(columns={
                  "upstream_key": "via", "sign": "via_sign",
                  "nt_majority": "via_nt", "nt_agreement": "via_agreement"})
    l2 = l2.merge(via, on=["clock_type", "via"], how="left")
    l2 = l2[l2.bodyid_path.astype(bool)].copy()
    return l1, l2


def _sign_cols(l1, l2, glut_e=False):
    l1 = l1.copy()
    l2 = l2.copy()
    l1["sign"] = [sign(v, glut_e) for v in l1.nt_majority]
    l2["sign"] = [sign(v, glut_e) for v in l2.nt_majority]
    l2["via_sign"] = [sign(v, glut_e) for v in l2.via_nt]
    return l1, l2


def motif_matrix(l2, weight_col="weight", agree=None,
                 neuron_col="n_neurons", path_col="path_weight"):
    sub = l2
    if agree is not None:
        sub = sub[(sub.nt_agreement >= agree)
                  & (sub.via_agreement >= agree)]
    rows = []
    for s1 in SIGNS:
        for s2 in SIGNS:
            g = sub[(sub.via_sign == s1) & (sub.sign == s2)]
            rows.append({"L1_sign": s1, "L2_sign": s2,
                         "routes": int(len(g)),
                         "weight": float(g[weight_col].sum()),
                         "path_weight": (float(g[path_col].sum())
                                         if path_col in g.columns else np.nan),
                         "neurons": (int(g[neuron_col].sum())
                                     if neuron_col in g.columns else 0)})
    out = pd.DataFrame(rows)
    total = out["weight"].sum()
    out["share"] = (out["weight"] / total) if total else 0.0
    return out


def _or_ci(a, b, c, d):
    """Odds ratio for I->E vs I->I, with a Woolf 95 % CI."""
    cells = [a, b, c, d]
    if min(cells) <= 0:
        return np.nan, np.nan, np.nan
    or_ = (b * c) / (a * d)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return or_, math.exp(math.log(or_) - 1.96 * se), math.exp(
        math.log(or_) + 1.96 * se)


def enrichment(matrix, weight_col="weight"):
    """2x2 E/I motif summary with OR, chi-square and shares."""
    from scipy.stats import chi2_contingency

    p = matrix.pivot(index="L1_sign", columns="L2_sign",
                     values=weight_col).reindex(index=EI, columns=EI).fillna(0)
    ee, ei = float(p.loc["E", "E"]), float(p.loc["E", "I"])
    ie, ii = float(p.loc["I", "E"]), float(p.loc["I", "I"])
    total = ee + ei + ie + ii
    or_, lo, hi = _or_ci(ee, ei, ie, ii)
    chi2 = pval = dof = np.nan
    if total > 0 and min(ee, ei, ie, ii) >= 0:
        try:
            chi2, pval, dof, _ = chi2_contingency(
                [[ee, ei], [ie, ii]], correction=False)
        except ValueError:
            pass
    return {
        "EE": ee, "EI": ei, "IE": ie, "II": ii,
        "total": total,
        "EtoE_share": ee / total if total else np.nan,
        "EtoI_share": ei / total if total else np.nan,
        "ItoE_share": ie / total if total else np.nan,
        "ItoI_share": ii / total if total else np.nan,
        "stabilizing_share": (ei + ie + ii) / total if total else np.nan,
        "suppressive_share": (ei + ie) / total if total else np.nan,
        "I_onto_E_share": ei / (ee + ei) if ee + ei else np.nan,
        "E_onto_I_share": ie / (ie + ii) if ie + ii else np.nan,
        "OR_I_onto_E": or_, "OR_CI_low": lo, "OR_CI_high": hi,
        "chi2": chi2, "dof": dof, "p": pval,
    }


def sign_composition(l1, l2):
    rows = []
    scopes = {
        "L1_all": l1,
        "L1_external": l1[~l1.is_clock.astype(bool)],
        "L1_clock": l1[l1.is_clock.astype(bool)],
        "L2_all": l2,
        "L2_via_external": l2[~l2.is_clock_via.astype(bool)],
    }
    for scope, frame in scopes.items():
        for metric, col in (("weight", "weight"), ("neurons", "n_neurons"),
                            ("routes", None)):
            if col is None:
                counts = frame.sign.value_counts()
            else:
                counts = frame.groupby("sign")[col].sum()
            total = counts.sum()
            for s in SIGNS:
                rows.append({"scope": scope, "metric": metric, "sign": s,
                             "value": float(counts.get(s, 0.0)),
                             "share": (float(counts.get(s, 0.0)) / total
                                       if total else 0.0)})
    return pd.DataFrame(rows)


def _weighted_median(values, weights):
    pairs = sorted((v, w) for v, w in zip(values, weights)
                   if pd.notna(v) and w > 0)
    if not pairs:
        return np.nan
    total = sum(w for _v, w in pairs)
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= total / 2:
            return float(v)
    return float(pairs[-1][0])


VIS_SUPER = {"optic", "visual_projection", "visual_centrifugal",
             "ol_intrinsic", "ol_sensory"}
CENTRAL_SUPER = {"central", "ascending", "descending", "cb_intrinsic",
                 "cb_sensory", "cb_motor", "ascending_neuron",
                 "descending_neuron", "sensory_ascending"}
SENSORY_OTHER_SUPER = {"sensory", "vnc_sensory", "olfactory"}
CAT_ORDER = ["visual", "central", "clock", "sensory_other", "other",
             "unclassified"]
CAT_COLOR = {"visual": "#D95F02", "central": "#1F4E79", "clock": "#7B3294",
             "sensory_other": "#1B9E77", "other": "#8C8C8C",
             "unclassified": "#D9D9D9"}


def _meta_map(lab: str):
    """Native type → (superclass, cell_class) mode, for visual/central split."""
    safe = SAFE[lab]
    if lab == "FAFB":
        cols = ["type", "super_class", "cell_class"]
    else:
        cols = ["type", "superclass", "class"]
    d = pd.read_parquet(be.NEURON_INDEXES / safe / "neuron_index.parquet",
                        columns=cols)
    d["type"] = d.type.fillna("").astype(str)
    d = d[d.type != ""]
    out = {}
    for t, g in d.groupby("type"):
        sc = g[cols[1]].mode()
        cc = g[cols[2]].mode()
        out[str(t)] = (sc.iloc[0] if len(sc) else None,
                       cc.iloc[0] if len(cc) else None)
    return out


def _category(superclass, cell_class, is_clock: bool) -> str:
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


def _attach_category(l2, lab: str):
    """Add superclass/cell_class/category to every L2 row (by upstream key)."""
    if lab not in ("FAFB", "MCNS"):
        out = l2.copy()
        out["superclass"] = None
        out["cell_class"] = None
        out["category"] = "unclassified"
        return out
    meta = _meta_map(lab)
    key_meta = {}
    for key, g in l2.groupby("upstream_key"):
        names = [x.strip() for x in
                 str(g.upstream_native_names.iloc[0]).split(";")
                 if x.strip()]
        subs = [meta[n] for n in names if n in meta]
        sc = pd.Series([x[0] for x in subs]).mode() if subs else []
        cc = pd.Series([x[1] for x in subs]).mode() if subs else []
        superclass = sc.iloc[0] if len(sc) else None
        cell_class = cc.iloc[0] if len(cc) else None
        key_meta[key] = (superclass, cell_class,
                         _category(superclass, cell_class,
                                   bool(g.is_clock.iloc[0])))
    out = l2.copy()
    out["superclass"] = [key_meta.get(k, (None, None, "unclassified"))[0]
                         for k in out.upstream_key]
    out["cell_class"] = [key_meta.get(k, (None, None, "unclassified"))[1]
                         for k in out.upstream_key]
    out["category"] = [key_meta.get(k, (None, None, "unclassified"))[2]
                       for k in out.upstream_key]
    return out


def _ee_by_type(lab: str, l1, l2):
    """E→E L2 routes aggregated by upstream type, with class metadata."""
    sub = l2[(l2.sign == "E") & (l2.via_sign == "E")].copy()
    meta = _meta_map(lab)
    rows = []
    for key, g in sub.groupby("upstream_key"):
        names = [x.strip() for x in
                 str(g.upstream_native_names.iloc[0]).split(";")
                 if x.strip()]
        subs = [meta[n] for n in names if n in meta]
        sc = pd.Series([x[0] for x in subs]).mode() if subs else []
        cc = pd.Series([x[1] for x in subs]).mode() if subs else []
        superclass = sc.iloc[0] if len(sc) else None
        cell_class = cc.iloc[0] if len(cc) else None
        rows.append({
            "upstream_key": key,
            "upstream_display": g.upstream_display.iloc[0],
            "upstream_native_names": g.upstream_native_names.iloc[0],
            "is_clock": bool(g.is_clock.iloc[0]),
            "superclass": superclass,
            "cell_class": cell_class,
            "category": _category(superclass, cell_class,
                                  bool(g.is_clock.iloc[0])),
            "path_weight": float(g.path_weight.sum()),
            "n_neurons": int(g.n_neurons.sum()),
            "routes": int(len(g)),
        })
    return pd.DataFrame(rows)


def _ee_fm(f, m):
    """Wide FAFB/MCNS/mean table from the two per-volume E→E aggregates."""
    f = f.rename(columns={c: f"{c}_FAFB" for c in
                          ("upstream_display", "upstream_native_names",
                           "is_clock", "superclass", "cell_class", "category",
                           "path_weight", "n_neurons", "routes")})
    m = m.rename(columns={c: f"{c}_MCNS" for c in
                          ("upstream_display", "upstream_native_names",
                           "is_clock", "superclass", "cell_class", "category",
                           "path_weight", "n_neurons", "routes")})
    a = f.merge(m, on="upstream_key", how="outer")
    for c in ("path_weight", "n_neurons", "routes"):
        a[f"{c}_mean"] = (a[f"{c}_FAFB"].fillna(0)
                          + a[f"{c}_MCNS"].fillna(0)) / 2.0
    a["category"] = a.category_FAFB.fillna(a.category_MCNS)
    a["display"] = a.upstream_display_FAFB.fillna(a.upstream_display_MCNS)
    return a.sort_values("path_weight_mean", ascending=False).reset_index(
        drop=True)


def _ee_category_summary(f, m):
    rows = []
    for lab, df in (("FAFB", f), ("MCNS", m)):
        total = float(df.path_weight.sum())
        for cat, w in df.groupby("category").path_weight.sum().items():
            rows.append({"dataset": lab, "category": cat,
                         "path_weight": float(w),
                         "share": float(w) / total if total else 0.0})
    fa = {r["category"]: r["share"] for r in rows if r["dataset"] == "FAFB"}
    mc = {r["category"]: r["share"] for r in rows if r["dataset"] == "MCNS"}
    fw = {r["category"]: r["path_weight"] for r in rows
          if r["dataset"] == "FAFB"}
    mw = {r["category"]: r["path_weight"] for r in rows
          if r["dataset"] == "MCNS"}
    for cat in CAT_ORDER:
        if cat not in fa and cat not in mc:
            continue
        rows.append({
            "dataset": "mean", "category": cat,
            "path_weight": (fw.get(cat, 0.0) + mw.get(cat, 0.0)) / 2.0,
            "share": (fa.get(cat, 0.0) + mc.get(cat, 0.0)) / 2.0,
        })
    return pd.DataFrame(rows)


def by_clock(l1, l2, agg):
    edge = {(r.pre_l, r.post_l): (float(r.weight), float(r.ratio_adj))
            for r in agg.itertuples()}
    rows = []
    for typ in TYPE32:
        a = l1[l1.clock_type == typ]
        b = l2[l2.clock_type == typ]
        m = motif_matrix(b)
        en = enrichment(m)
        ee_rows = b[(b.sign == "E") & (b.via_sign == "E")]
        ee_total = float(ee_rows.weight.sum())
        ee_vis = float(ee_rows[ee_rows.category == "visual"].weight.sum())
        vis_frac = ee_vis / ee_total if ee_total else np.nan
        l2_total = float(b.weight.sum())
        ie_w = float(b[(b.via_sign == "I") & (b.sign == "E")].weight.sum())
        ii_w = float(b[(b.via_sign == "I") & (b.sign == "I")].weight.sum())
        ei_w = float(b[(b.via_sign == "E") & (b.sign == "I")].weight.sum())
        ee_w = ee_total
        ee_other = ee_total - ee_vis
        eiw = ie_w + ii_w + ei_w + ee_w
        l1_total = float(a.weight.sum())
        l1_ach = (float(a[a.sign == "E"].weight.sum()) / l1_total
                  if l1_total else np.nan)
        l1_inh = (float(a[a.sign == "I"].weight.sum()) / l1_total
                  if l1_total else np.nan)
        l1_mod = (float(a[a.sign == "O"].weight.sum()) / l1_total
                  if l1_total else np.nan)
        l1_unk = (float(a[a.sign == "U"].weight.sum()) / l1_total
                  if l1_total else np.nan)
        l1_ei = (float(a[a.sign == "E"].weight.sum())
                 / float(a[a.sign.isin(EI)].weight.sum())
                 if a[a.sign.isin(EI)].weight.sum() else np.nan)
        shell_direct = en["ItoE_share"] + en["ItoI_share"]
        shell_all3 = (en["EtoI_share"] + en["ItoE_share"]
                      + en["ItoI_share"])
        if shell_direct > 0.5:
            shell_class = "direct >50%"
        elif shell_all3 > 0.5:
            shell_class = "all-three >50%, direct <=50%"
        else:
            shell_class = "all-three <=50%"
        # gating coverage over excitatory L1 types, weighted by L1->clock
        e_rows = a[a.sign == "E"]
        cov, wsum = 0.0, 0.0
        ratios, rw = [], []
        for r in e_rows.itertuples():
            sub = b[b.via == r.upstream_key]
            total = float(sub.weight.sum())
            if total <= 0:
                continue
            iw = float(sub[sub.sign == "I"].weight.sum())
            cov += float(r.weight) * (iw / total)
            wsum += float(r.weight)
            ratios.append(iw / float(r.weight) if r.weight else np.nan)
            rw.append(float(r.weight))
        gating = cov / wsum if wsum else np.nan
        gating_med = _weighted_median(ratios, rw)
        gating_gt1 = (sum(w for r_, w in zip(ratios, rw)
                          if pd.notna(r_) and r_ > 1) / sum(rw)) if rw else np.nan
        # excitatory L2 input onto inhibitory L1 types
        i_rows = a[a.sign == "I"]
        eratios, erw = [], []
        for r in i_rows.itertuples():
            sub = b[b.via == r.upstream_key]
            if float(sub.weight.sum()) <= 0:
                continue
            ew = float(sub[sub.sign == "E"].weight.sum())
            eratios.append(ew / float(r.weight) if r.weight else np.nan)
            erw.append(float(r.weight))
        e_med = _weighted_median(eratios, erw)
        e_gt1 = (sum(w for r_, w in zip(eratios, erw)
                     if pd.notna(r_) and r_ > 1) / sum(erw)) if erw else np.nan
        # feedback and cycles
        fb_l1_any = fb_l1_gt1 = 0
        for r in a.itertuples():
            e = edge.get((typ, r.upstream_key))
            if e:
                fb_l1_any += 1
                if e[1] > 0.01:
                    fb_l1_gt1 += 1
        fb_l2_any = fb_l2_gt1 = 0
        for r in b.itertuples():
            e = edge.get((typ, r.upstream_key))
            if e:
                fb_l2_any += 1
                if e[1] > 0.01:
                    fb_l2_gt1 += 1
        recip = sum(1 for r in b.itertuples()
                    if (r.via, r.upstream_key) in edge)
        rows.append({
            "clock_type": typ,
            "n_l1_types": len(a),
            "L1_E_share": l1_ei,
            "L1_ACh_share_EI": l1_ei,
            "L1_ACh_share_all": l1_ach,
            "L1_inhibitory_share_all": l1_inh,
            "L1_modulatory_share_all": l1_mod,
            "L1_unknown_share_all": l1_unk,
            "L2_EtoE_share": en["EtoE_share"],
            "L2_EtoE_visual_share": (en["EtoE_share"] * vis_frac
                                     if pd.notna(vis_frac) else np.nan),
            "L2_EtoE_other_share": (en["EtoE_share"] * (1 - vis_frac)
                                    if pd.notna(vis_frac) else np.nan),
            "EtoE_visual_fraction": vis_frac,
            "L2_EtoI_share": en["EtoI_share"],
            "L2_ItoE_share": en["ItoE_share"],
            "L2_ItoI_share": en["ItoI_share"],
            "L2_stabilizing_share": en["stabilizing_share"],
            "L2_total_weight": l2_total,
            "L2_ItoE_all": ie_w / l2_total if l2_total else np.nan,
            "L2_ItoI_all": ii_w / l2_total if l2_total else np.nan,
            "L2_EtoI_all": ei_w / l2_total if l2_total else np.nan,
            "L2_EtoE_all": ee_w / l2_total if l2_total else np.nan,
            "L2_EtoE_visual_all": (ee_vis / l2_total
                                   if l2_total else np.nan),
            "L2_EtoE_other_all": (ee_other / l2_total
                                  if l2_total else np.nan),
            "L2_other_all": (1 - eiw / l2_total
                             if l2_total else np.nan),
            "L2_shell_direct_all": ((ie_w + ii_w) / l2_total
                                    if l2_total else np.nan),
            "L2_shell_all_three_all": ((ei_w + ie_w + ii_w) / l2_total
                                       if l2_total else np.nan),
            "L2_shell_direct_share": shell_direct,
            "L2_shell_all_three_share": shell_all3,
            "shell_direct_dominant": bool(shell_direct > 0.5),
            "shell_all_three_dominant": bool(shell_all3 > 0.5),
            "shell_class": shell_class,
            "L2_suppressive_share": en["suppressive_share"],
            "gating_coverage": gating,
            "L2I_over_L1_weighted_median": gating_med,
            "L2I_over_L1_gt1_weight_share": gating_gt1,
            "L2E_over_L1I_weighted_median": e_med,
            "L2E_over_L1I_gt1_weight_share": e_gt1,
            "n_l2_routes": len(b),
            "l1_feedback_any": fb_l1_any,
            "l1_feedback_gt1": fb_l1_gt1,
            "l1_feedback_any_share": (fb_l1_any / len(a)) if len(a) else np.nan,
            "l1_feedback_gt1_share": (fb_l1_gt1 / len(a)) if len(a) else np.nan,
            "l2_feedback_any": fb_l2_any,
            "l2_feedback_gt1": fb_l2_gt1,
            "l2_feedback_any_share": (fb_l2_any / len(b)) if len(b) else np.nan,
            "l2_feedback_gt1_share": (fb_l2_gt1 / len(b)) if len(b) else np.nan,
            "l1_l2_reciprocal": recip,
            "l1_l2_reciprocal_share": (recip / len(b)) if len(b) else np.nan,
            "stabilizing_dominant": bool(pd.notna(en["stabilizing_share"])
                                         and en["stabilizing_share"] > 0.5),
        })
    return (pd.DataFrame(rows)
            .sort_values("L2_shell_all_three_all", ascending=False)
            .reset_index(drop=True))


def feedback_table(by_clock_df):
    num = by_clock_df.select_dtypes(include=[np.number]).sum()
    return pd.DataFrame([{
        "clock_types": len(by_clock_df),
        "l1_types": int(num.get("n_l1_types", 0)),
        "l2_routes": int(num.get("n_l2_routes", 0)),
        "l1_feedback_any": int(num.get("l1_feedback_any", 0)),
        "l1_feedback_gt1": int(num.get("l1_feedback_gt1", 0)),
        "l2_feedback_any": int(num.get("l2_feedback_any", 0)),
        "l2_feedback_gt1": int(num.get("l2_feedback_gt1", 0)),
        "l1_l2_reciprocal": int(num.get("l1_l2_reciprocal", 0)),
        "l1_feedback_any_share": (float(num["l1_feedback_any"])
                                  / float(num["n_l1_types"])),
        "l1_feedback_gt1_share": (float(num["l1_feedback_gt1"])
                                  / float(num["n_l1_types"])),
        "l2_feedback_any_share": (float(num["l2_feedback_any"])
                                  / float(num["n_l2_routes"])),
        "l2_feedback_gt1_share": (float(num["l2_feedback_gt1"])
                                  / float(num["n_l2_routes"])),
        "l1_l2_reciprocal_share": (float(num["l1_l2_reciprocal"])
                                   / float(num["n_l2_routes"])),
    }])


def fmshared_motifs():
    l1 = pd.read_csv(PARENT_TABLES / "09_fmshared_layer1.csv",
                     dtype={"clock_type": str, "upstream_key": str})
    l2 = pd.read_csv(PARENT_TABLES / "10_fmshared_layer2.csv",
                     dtype={"clock_type": str, "via": str,
                            "upstream_key": str})
    rows = []
    for vol in ("FAFB", "MCNS"):
        via = l1[["clock_type", "upstream_key", f"nt_majority_{vol}"]].rename(
            columns={"upstream_key": "via",
                     f"nt_majority_{vol}": "via_nt"})
        sub = l2[l2[f"bodyid_path_{vol}"].astype(bool)].merge(
            via, on=["clock_type", "via"], how="left")
        sub["sign"] = [sign(v) for v in sub[f"nt_majority_{vol}"]]
        sub["via_sign"] = [sign(v) for v in sub.via_nt]
        m = motif_matrix(sub, weight_col=f"weight_{vol}",
                         neuron_col=f"n_neurons_{vol}")
        en = enrichment(m)
        rows.append({"volume": vol, **{f"w_{k}": v for k, v in en.items()},
                     "routes": len(sub)})
    # consensus: both volumes' NT majority agree, via consensus agrees
    via = l1[["clock_type", "upstream_key", "nt_consensus"]].rename(
        columns={"upstream_key": "via", "nt_consensus": "via_nt"})
    sub = l2.merge(via, on=["clock_type", "via"], how="left")
    sub["sign"] = [sign(v) for v in sub.nt_consensus]
    sub["via_sign"] = [sign(v) for v in sub.via_nt]
    m = motif_matrix(sub, weight_col="weight_FAFB",
                     neuron_col="n_neurons_FAFB")
    # equal-volume mean weight
    m["mean_weight"] = 0.0
    for s1 in SIGNS:
        for s2 in SIGNS:
            g = sub[(sub.via_sign == s1) & (sub.sign == s2)]
            mask = (m.L1_sign == s1) & (m.L2_sign == s2)
            m.loc[mask, "mean_weight"] = (
                float(g.weight_FAFB.sum()) + float(g.weight_MCNS.sum())) / 2.0
    en = enrichment(m, weight_col="mean_weight")
    en["routes"] = len(sub[sub.sign.isin(EI) & sub.via_sign.isin(EI)])
    rows.append({"volume": "consensus", **{f"w_{k}": v for k, v in en.items()},
                 "routes": len(sub)})
    return pd.DataFrame(rows)


def sensitivity_glut_e(vols):
    rows = []
    for lab, (l1, l2, agg) in vols.items():
        l1g, l2g = _sign_cols(l1, l2, glut_e=True)
        m = motif_matrix(l2g)
        en = enrichment(m)
        bc = by_clock(l1g, l2g, agg)
        rows.append({"dataset": lab, "weighting": "weight",
                     "L1_E_share_all": (float(l1g[l1g.sign == "E"].weight.sum())
                                        / float(l1g.weight.sum())),
                     "L1_E_share_EI": (float(l1g[l1g.sign == "E"].weight.sum())
                                       / float(l1g[l1g.sign.isin(EI)].weight.sum())),
                     "gating_coverage_median": float(bc.gating_coverage.median()),
                     "n_clock_stabilizing_dominant": int(
                         bc.stabilizing_dominant.sum()),
                     "n_clock_gating_ge_20pct": int(
                         (bc.gating_coverage >= 0.2).sum()),
                     **{f"w_{k}": v for k, v in en.items()}})
    return pd.DataFrame(rows)


def sensitivity_agreement(vols):
    rows = []
    for lab, (l1, l2, _agg) in vols.items():
        m = motif_matrix(l2, agree=0.8)
        en = enrichment(m)
        kept = (l2[(l2.nt_agreement >= 0.8)
                   & (l2.via_agreement >= 0.8)].weight.sum()
                / l2.weight.sum()) if l2.weight.sum() else np.nan
        rows.append({"dataset": lab, "agreement_threshold": 0.8,
                     "weight_coverage": float(kept),
                     **{f"w_{k}": v for k, v in en.items()}})
    return pd.DataFrame(rows)


def feedback_by_motif(l2, agg):
    edge = {(r.pre_l, r.post_l): float(r.ratio_adj)
            for r in agg.itertuples()}
    rows = []
    for s1 in SIGNS:
        for s2 in SIGNS:
            g = l2[(l2.via_sign == s1) & (l2.sign == s2)]
            if not len(g):
                continue
            fb = sum(1 for r in g.itertuples()
                     if edge.get((r.clock_type, r.upstream_key), 0.0) > 0.01)
            rows.append({"L1_sign": s1, "L2_sign": s2,
                         "motif": f"{s2}->{s1}", "routes": int(len(g)),
                         "feedback_gt1": int(fb),
                         "feedback_gt1_share": fb / len(g)})
    return pd.DataFrame(rows)


def verdict_summary(by_clock_dfs, feedbacks, fm, sign_comps, matrices, glut):
    rows = []
    glut_idx = glut.set_index("dataset") if len(glut) else pd.DataFrame()
    for lab, df in by_clock_dfs.items():
        fb = feedbacks[lab].iloc[0]
        sc = sign_comps[lab]
        l1_all = (sc[(sc.scope == "L1_all") & (sc.metric == "weight")]
                  .set_index("sign")["share"])
        l1e = float(l1_all.get("E", 0.0))
        l1i = float(l1_all.get("I", 0.0))
        l1m = float(l1_all.get("O", 0.0))
        l1u = float(l1_all.get("U", 0.0))
        l1_ei = l1e / (l1e + l1i) if l1e + l1i else np.nan
        m = matrices[lab]
        ee = float(m[(m.L1_sign == "E") & (m.L2_sign == "E")].weight.iloc[0])
        ei = float(m[(m.L1_sign == "E") & (m.L2_sign == "I")].weight.iloc[0])
        ie = float(m[(m.L1_sign == "I") & (m.L2_sign == "E")].weight.iloc[0])
        ii = float(m[(m.L1_sign == "I") & (m.L2_sign == "I")].weight.iloc[0])
        total = ee + ei + ie + ii
        g = glut_idx.loc[lab] if lab in glut_idx.index else None
        rows.append({
            "dataset": lab,
            "L1_ACh_share_all": l1e,
            "L1_inhibitory_share_all": l1i,
            "L1_modulatory_share_all": l1m,
            "L1_unknown_share_all": l1u,
            "L1_ACh_share_EI": l1_ei,
            "L1_ACh_share_median_EI": float(df.L1_E_share.median()),
            "L2_EtoE_share_overall": ee / total if total else np.nan,
            "L2_EtoE_share_median": float(df.L2_EtoE_share.median()),
            "L2_stabilizing_share_overall": ((ei + ie + ii) / total
                                             if total else np.nan),
            "L2_stabilizing_share_median": float(
                df.L2_stabilizing_share.median()),
            "L2_shell_direct_share_overall": ((ie + ii) / total
                                              if total else np.nan),
            "L2_shell_direct_share_median": float(
                df.L2_shell_direct_share.median()),
            "L2_shell_all_three_share_overall": ((ei + ie + ii) / total
                                                 if total else np.nan),
            "L2_EtoI_share_overall": ei / total if total else np.nan,
            "L2_shell_direct_share_all": ((ie + ii) / float(m.weight.sum())
                                          if float(m.weight.sum()) else np.nan),
            "L2_shell_all_three_share_all": (
                (ei + ie + ii) / float(m.weight.sum())
                if float(m.weight.sum()) else np.nan),
            "L2_other_share_all": (
                1 - (ee + ei + ie + ii) / float(m.weight.sum())
                if float(m.weight.sum()) else np.nan),
            "n_clock_direct_all_dominant": int(
                (df.L2_shell_direct_all > 0.5).sum()),
            "n_clock_shell_direct_dominant": int(
                df.shell_direct_dominant.sum()),
            "n_clock_shell_all_three_dominant": int(
                df.shell_all_three_dominant.sum()),
            "gating_coverage_median": float(df.gating_coverage.median()),
            "n_clock_stabilizing_dominant": int(df.stabilizing_dominant.sum()),
            "n_clock_gating_ge_20pct": int((df.gating_coverage >= 0.2).sum()),
            "l1_feedback_gt1_share": float(fb.l1_feedback_gt1_share),
            "l2_feedback_gt1_share": float(fb.l2_feedback_gt1_share),
            "l1_l2_reciprocal_share": float(fb.l1_l2_reciprocal_share),
            "glut_E_L1_ACh_share_all": (float(g.L1_E_share_all)
                                        if g is not None else np.nan),
            "glut_E_L1_ACh_share_EI": (float(g.L1_E_share_EI)
                                       if g is not None else np.nan),
            "glut_E_stabilizing_share": (float(g.w_stabilizing_share)
                                         if g is not None else np.nan),
            "glut_E_gating_coverage_median": (
                float(g.gating_coverage_median) if g is not None else np.nan),
            "glut_E_n_clock_stabilizing_dominant": (
                int(g.n_clock_stabilizing_dominant) if g is not None else 0),
            "feedforward_shell_primary": bool(
                l1e < 0.5 and ((ei + ie + ii) / total if total else 0) > 0.5
                and df.gating_coverage.median() > 0.5),
            "global_shell_primary": bool(
                l1e < 0.5 and ((ei + ie + ii) / total if total else 0) > 0.5
                and df.gating_coverage.median() > 0.5
                and fb.l2_feedback_gt1_share > 0.5),
            "feedforward_shell_glut_E": bool(
                g is not None and g.L1_E_share_all < 0.5
                and g.w_stabilizing_share > 0.5
                and g.gating_coverage_median > 0.5),
            "global_shell_glut_E": bool(
                g is not None and g.L1_E_share_all < 0.5
                and g.w_stabilizing_share > 0.5
                and g.gating_coverage_median > 0.5
                and fb.l2_feedback_gt1_share > 0.5),
            "circle_supported": bool(fb.l2_feedback_gt1_share > 0.5),
        })
    return pd.DataFrame(rows)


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
    log(f"[187]   {name}.png / {name}.svg")


def _fig_sign_matrices(matrices):
    import matplotlib.pyplot as plt
    from matplotlib.colors import PowerNorm
    from matplotlib.patches import Rectangle
    themes = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4", "BANC": "#2CA02C"}
    fig, axes = plt.subplots(1, 3, figsize=(15.6, 5.2))
    for ax, lab in zip(axes, ORDER):
        m = matrices[lab]
        grid = np.zeros((4, 4))
        for r in m.itertuples():
            grid[SIGNS.index(r.L1_sign), SIGNS.index(r.L2_sign)] = r.share
        im = ax.imshow(grid, cmap={"FAFB": "Oranges", "MCNS": "Blues",
                                   "BANC": "Greens"}[lab],
                       norm=PowerNorm(gamma=0.5, vmin=0, vmax=1),
                       aspect="equal")
        for i in range(4):
            for j in range(4):
                val = grid[i, j]
                ax.text(j, i, f"{100*val:.1f}%", ha="center", va="center",
                        fontsize=7.5,
                        color="white" if val > 0.55 else "#222222")
        ax.set_xticks(range(4))
        ax.set_yticks(range(4))
        ax.set_xticklabels(SIGNS, fontsize=8)
        ax.set_yticklabels(SIGNS, fontsize=8)
        ax.set_xlabel("layer-2 sign")
        if lab == "FAFB":
            ax.set_ylabel("layer-1 sign")
        ax.set_title(lab, color=themes[lab], fontsize=10)
        ax.add_patch(Rectangle((-0.5, -0.5), 2, 2, fill=False,
                               edgecolor="#111111", linewidth=1.2))
        ax.grid(False)
    fig.suptitle("Layer-2 transmitter sign onto layer-1 sign "
                 "(share of all realized L2 route weight)\n"
                 "E = ACh, I = Glu/GABA, O = DA/Ser/Oct/Tyr/Hist, U = unknown",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    _save(fig, "sign_matrix_by_dataset")


def _fig_by_clock(by_clock_dfs, direct_avg):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(17.0, 8.6), sharex=True)
    x = np.arange(len(TYPE32))
    order = direct_avg.clock_type.tolist()
    colors = {"EtoE": "#BDBDBD", "EtoI": "#D95F02", "ItoE": "#1F4E79",
              "ItoI": "#7B3294", "other": "#EDEDED"}
    for col, lab in enumerate(ORDER):
        d = by_clock_dfs[lab].set_index("clock_type").loc[order]
        ax = axes[0, col]
        bottom = np.zeros(len(d))
        for key, colname in (("EtoE", "L2_EtoE_share"),
                             ("EtoI", "L2_EtoI_share"),
                             ("ItoE", "L2_ItoE_share"),
                             ("ItoI", "L2_ItoI_share")):
            vals = d[colname].fillna(0).values
            ax.bar(x, vals, bottom=bottom, color=colors[key],
                   width=0.82, label=key.replace("to", "→"))
            bottom += vals
        ax.axhline(0.5, color="#222222", lw=0.8, ls="--")
        ax.set_ylim(0, 1.0)
        ax.set_title(f"{lab}: L2 motif composition per clock type")
        ax.set_ylabel("share of E/I L2 weight")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax = axes[1, col]
        ax.bar(x - 0.19, d["gating_coverage"].fillna(0), width=0.38,
               color="#8C564B", label="ACh-L1 gating coverage")
        ax.bar(x + 0.19, d["l2_feedback_gt1_share"].fillna(0), width=0.38,
               color="#4D4D4D", label="L2 routes with 1% clock→W feedback")
        ax.set_ylim(0, 1.0)
        ax.set_ylabel("share")
        ax.set_title(f"{lab}: inhibitory coverage and feedback")
        ax.grid(False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    for ax in axes[1]:
        ax.set_xticks(x)
        ax.set_xticklabels(order, rotation=90, fontsize=6)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles2, labels2 = axes[1, 0].get_legend_handles_labels()
    fig.legend(handles + handles2, labels + labels2, loc="lower center",
               ncol=6, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Do the inhibitory-involving motifs dominate per clock type?",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    _save(fig, "motif_composition_by_clock_type")


def _fig_summary(verdict, sign_comp, matrices, by_clock_dfs):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15.6, 4.6))
    # panel 1: L1 sign composition by weight
    ax = axes[0]
    x = np.arange(len(ORDER))
    bottom = np.zeros(len(ORDER))
    for s in SIGNS:
        vals = []
        for lab in ORDER:
            d = sign_comp[lab]
            row = d[(d.scope == "L1_all") & (d.metric == "weight")
                    & (d.sign == s)]
            vals.append(float(row.share.iloc[0]) if len(row) else 0.0)
        vals = np.array(vals)
        ax.bar(x, vals, bottom=bottom, color=NT_COLOR[s], width=0.7,
               label=s)
        for xi, v, b in zip(x, vals, bottom):
            if v >= 0.05:
                ax.text(xi, b + v / 2, f"{100*v:.0f}%", ha="center",
                        va="center", fontsize=7,
                        color="white" if s != "U" else "#222222")
        bottom += vals
    ax.set_xticks(x)
    ax.set_xticklabels(ORDER)
    ax.set_ylim(0, 1)
    ax.set_ylabel("share of L1 input weight")
    ax.set_title("Layer-1 input to clock (all weight)")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    # panel 2: L2 motif shares
    ax = axes[1]
    bottom = np.zeros(len(ORDER))
    for key, colname in (("EtoE", "EtoE_share"), ("EtoI", "EtoI_share"),
                         ("ItoE", "ItoE_share"), ("ItoI", "ItoI_share")):
        vals = [float(by_clock_dfs[lab][f"L2_{colname}"].median())
                for lab in ORDER]
        vals = np.array(vals)
        ax.bar(x, vals, bottom=bottom,
               color={"EtoE": "#BDBDBD", "EtoI": "#D95F02",
                      "ItoE": "#1F4E79", "ItoI": "#7B3294"}[key],
               width=0.7, label=key.replace("to", "→"))
        bottom += vals
    ax.axhline(0.5, color="#222222", ls="--", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(ORDER)
    ax.set_ylim(0, 1)
    ax.set_ylabel("share of E/I L2 weight")
    ax.set_title("Layer-2 motif composition (median clock type)")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    # panel 3: gating coverage and feedback
    ax = axes[2]
    g = [float(verdict[verdict.dataset == lab].gating_coverage_median.iloc[0])
         if len(verdict[verdict.dataset == lab]) else 0.0 for lab in ORDER]
    f = [float(verdict[verdict.dataset == lab].l2_feedback_gt1_share.iloc[0])
         if len(verdict[verdict.dataset == lab]) else 0.0 for lab in ORDER]
    ax.bar(x - 0.19, g, width=0.38, color="#8C564B",
           label="median ACh-L1 gating coverage")
    ax.bar(x + 0.19, f, width=0.38, color="#4D4D4D",
           label="L2 routes with 1% feedback")
    for xi, v in zip(x, g):
        ax.text(xi - 0.19, v + 0.01, f"{100*v:.0f}%", ha="center",
                va="bottom", fontsize=6.5, color="#333333")
    for xi, v in zip(x, f):
        ax.text(xi + 0.19, v + 0.01, f"{100*v:.0f}%", ha="center",
                va="bottom", fontsize=6.5, color="#333333")
    ax.set_xticks(x)
    ax.set_xticklabels(ORDER)
    ax.set_ylim(0, 1)
    ax.set_ylabel("share")
    ax.set_title("Coverage (median gating; route feedback)")
    ax.legend(frameon=False, fontsize=7, loc="upper right")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.0))
    handles2, labels2 = axes[1].get_legend_handles_labels()
    fig.legend(handles2, labels2, loc="lower center", ncol=4, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle("ACh-only excitation (GABA+Glut inhibitory; other = purple): "
                 "the three inhibitory-involving motifs\ndominate layer-2 "
                 "input; the closed clock→layer-2 circle remains a minority",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.10, 1, 0.93))
    _save(fig, "hypothesis_summary")


# --------------------------------------------------------------------------- #
# Writers
# --------------------------------------------------------------------------- #
def _write(name, frame):
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / name
    frame.to_csv(path, index=False)
    log(f"[187]   {path.name} ({len(frame):,} rows)")
    return path


def _fig_direct_avg(direct_avg):
    import matplotlib.pyplot as plt
    d = direct_avg
    y = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(11.2, 11.0))
    segments = [
        ("L2_ItoE_all_mean", "#1F4E79", "I→E"),
        ("L2_ItoI_all_mean", "#6BAED6", "I→I"),
        ("L2_EtoI_all_mean", "#2CA02C", "E→I"),
        ("L2_other_all_mean", "#7B3294", "Other (modulatory)"),
        ("L2_EtoE_visual_all_mean", "#FDB863", "E→E visual"),
        ("L2_EtoE_other_all_mean", "#D95F02", "E→E other"),
    ]
    left = np.zeros(len(d))
    for col, color, label in segments:
        vals = d[col].fillna(0).values
        ax.barh(y, vals, left=left, color=color, height=0.74,
                label=label, edgecolor="white", linewidth=0.3)
        left += vals
    ax.axvline(0.5, color="#222222", ls="--", lw=0.8, zorder=0)
    for yi, r in enumerate(d.itertuples()):
        v = float(r.direct_all_mean)
        a = float(r.all3_all_mean)
        ax.plot([v, v], [yi - 0.37, yi + 0.37], color="#111111", lw=0.9,
                zorder=4)
        ax.plot([a, a], [yi - 0.37, yi + 0.37], color="#0B6B3A", lw=0.8,
                ls=":", zorder=4)
        ax.text(1.015, yi, f"direct {100*v:.0f}%", va="center", fontsize=7)
    ax.set_yticks(y)
    ax.set_yticklabels(d.clock_type, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.14)
    ax.set_xlabel("share of all L2 route weight (FAFB+MCNS mean)")
    ax.set_title("Per-clock-type L2 input composition — FAFB+MCNS mean\n"
                 "blue = direct shell (I→E + I→I); green = E→I; purple = "
                 "other; orange = E→E (light = visual, dark = other)\n"
                 "rows sorted by I→E + I→I + E→I (all L2 weight)",
                 fontsize=10)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=False,
               fontsize=7.2, bbox_to_anchor=(0.5, -0.01))
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    _save(fig, "direct_shell_by_clock_type_avg")


def _fig_ee(ee_fm, ee_cat):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    fig, axes = plt.subplots(
        1, 2, figsize=(17.0, 7.8), gridspec_kw={"width_ratios": [1.0, 1.7]})
    cats = [c for c in CAT_ORDER if c in set(ee_cat.category)]
    x = np.arange(len(cats))
    width = 0.26
    for i, (ds, color) in enumerate((("FAFB", "#FF7F0E"),
                                     ("MCNS", "#1F77B4"),
                                     ("mean", "#7F7F7F"))):
        vals = [float(ee_cat[(ee_cat.dataset == ds)
                             & (ee_cat.category == c)].share.sum())
                for c in cats]
        ax = axes[0]
        ax.bar(x + (i - 1) * width, vals, width, color=color, label=ds)
        for xi, v in zip(x + (i - 1) * width, vals):
            if v > 0.005:
                ax.text(xi, v + 0.01, f"{100*v:.0f}%", ha="center",
                        va="bottom", fontsize=6.5)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(cats, rotation=25, ha="right", fontsize=8)
    axes[0].set_ylim(0, 1.0)
    axes[0].set_ylabel("share of E→E path weight")
    axes[0].set_title("E→E input by broad class", fontsize=10)
    axes[0].legend(frameon=False, fontsize=7.5)
    axes[0].grid(False)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)

    top = ee_fm.head(20).iloc[::-1]
    colors = [CAT_COLOR.get(c, "#D9D9D9")
              for c in top.category.fillna("unclassified")]
    ax = axes[1]
    y = np.arange(len(top))
    ax.barh(y, top.path_weight_mean, color=colors, height=0.72)
    for yi, v in zip(y, top.path_weight_mean):
        ax.text(v + 10, yi, f"{v:,.0f}", va="center", fontsize=6.5)
    ax.set_yticks(y)
    ax.set_yticklabels(top.display, fontsize=7)
    ax.set_xlabel("mean path weight (FAFB+MCNS)/2")
    ax.set_title("Top 20 E→E upstream types", fontsize=10)
    handles = [Patch(facecolor=CAT_COLOR[c], label=c)
               for c in cats]
    ax.legend(handles=handles, frameon=False, fontsize=7,
              loc="lower right")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.suptitle("E→E input to the clock: visual vs central and the "
                 "top upstream types", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _save(fig, "ee_input_by_category")


def _per_clock_md(per_clock, verdict, direct_avg):
    def pct(x):
        return f"{100*float(x):.1f}%" if pd.notna(x) else "—"

    lines = [
        "# Per-clock-type summary — inhibitory-shell hypothesis",
        "",
        "**Sign convention.** E = acetylcholine; I = glutamate and GABA;",
        "O = dopamine, serotonin, octopamine, tyramine and histamine",
        "(modulatory/other, purple); U = unknown.",
        "",
        "**Two shell definitions.**",
        "",
        "- **Direct inhibitory shell = I→E + I→I.** L2 inhibition onto layer-1",
        "  neurons, whether layer 1 is excitatory or inhibitory. This is the",
        "  stricter test of an inhibitory wrap.",
        "- **All-three shell = E→I + I→E + I→I.** The three motifs named in the",
        "  hypothesis. It additionally counts E→I, excitatory drive onto",
        "  inhibitory layer-1 neurons, which activates inhibition rather than",
        "  being direct inhibition.",
        "",
        "Shares are fractions of realized L2 route weight; E/I shares are",
        "normalized to E+I. `L1 ACh` and `L1 I` are fractions of **all** L1",
        "weight. `gating` is the ACh L1→clock weight-weighted fraction whose L1",
        "type receives inhibitory L2 input. `1% fb` is the share of that clock",
        "type's L2 routes with a 1 %-gated clock→W feedback edge.",
        "",
        "## Dataset-level shell proportions",
        "",
        "| dataset | direct E/I | clock types >50% | direct all | other all | all-three E/I | clock types >50% | E→I |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in verdict.itertuples():
        lines.append(
            f"| {r.dataset} | {pct(r.L2_shell_direct_share_overall)} | "
            f"{r.n_clock_shell_direct_dominant}/32 | "
            f"{pct(r.L2_shell_direct_share_all)} | "
            f"{pct(r.L2_other_share_all)} | "
            f"{pct(r.L2_shell_all_three_share_overall)} | "
            f"{r.n_clock_shell_all_three_dominant}/32 | "
            f"{pct(r.L2_EtoI_share_overall)} |")
    lines += [
        "",
        "The **direct** shell is a minority of E/I L2 weight overall and is",
        ">50 % in only a subset of clock types. The **all-three** majority is",
        "carried substantially by E→I (excitation onto inhibitory L1); adding",
        "I→E and I→I raises the count, but does not make direct inhibition the",
        "majority. Per clock type, the direct-shell ordering below is the",
        "strict test.",
        "",
        "## FAFB+MCNS mean direct shell",
        "",
        "The mean table is over **all L2 weight** (Other included); the",
        "per-dataset tables below are E/I-normalized strict motif shares,",
        "with `other all` as the all-L2 purple residual. Rows are sorted by",
        "**I→E + I→I + E→I** (all L2 weight); the rank column is that sum's",
        "rank.",
        "",
        "| rank | clock | I→E all | I→I all | E→I all | other all | E→E visual all | E→E other all | direct all | all-three all | direct E/I | gating | class |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in direct_avg.itertuples():
        lines.append(
            f"| {r.rank_all3_all} | {r.clock_type} | "
            f"{pct(r.L2_ItoE_all_mean)} | {pct(r.L2_ItoI_all_mean)} | "
            f"{pct(r.L2_EtoI_all_mean)} | {pct(r.L2_other_all_mean)} | "
            f"{pct(r.L2_EtoE_visual_all_mean)} | "
            f"{pct(r.L2_EtoE_other_all_mean)} | "
            f"{pct(r.direct_all_mean)} | "
            f"**{pct(r.all3_all_mean)}** | {pct(r.direct_mean)} | "
            f"{pct(r.gating_mean)} | {r.shell_class_mean} |")
    lines += [
        "",
    ]
    for lab in ORDER:
        d = per_clock[per_clock.dataset == lab].copy()
        ranked = d.sort_values("L2_shell_all_three_all", ascending=False)
        top = ", ".join(ranked.head(5).clock_type)
        exceptions = ", ".join(
            ranked.loc[ranked.L2_shell_all_three_all <= 0.5, "clock_type"]
        ) or "none"
        d["rank_all3_all"] = d["L2_shell_all_three_all"].rank(
            ascending=False, method="min").astype(int)
        d = d.sort_values(
            "L2_shell_all_three_all", ascending=False).reset_index(drop=True)
        lines += [
            f"## {lab}",
            "",
            f"Top all-three clock types: **{top}**. All-three <=50 %: "
            f"**{exceptions}**.",
            "",
            "| rank | clock | L1 ACh/all | L1 I/all | I→E | I→I | E→I | other all | E→E | direct shell | all-three | gating | 1% fb | class |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
        for r in d.itertuples():
            lines.append(
                f"| {r.rank_all3_all} | {r.clock_type} | "
                f"{pct(r.L1_ACh_share_all)} | "
                f"{pct(r.L1_inhibitory_share_all)} | "
                f"{pct(r.L2_ItoE_share)} | {pct(r.L2_ItoI_share)} | "
                f"{pct(r.L2_EtoI_share)} | {pct(r.L2_other_all)} | "
                f"{pct(r.L2_EtoE_share)} | "
                f"{pct(r.L2_shell_direct_share)} | "
                f"{pct(r.L2_shell_all_three_share)} | "
                f"{pct(r.gating_coverage)} | "
                f"{pct(r.l2_feedback_gt1_share)} | {r.shell_class} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def _ee_md(ee_fm, ee_cat):
    def pct(x):
        return f"{100*float(x):.1f}%" if pd.notna(x) else "—"

    def num(x):
        return f"{float(x):,.0f}" if pd.notna(x) else "—"

    def txt(x):
        return str(x) if pd.notna(x) else "—"

    lines = [
        "# E→E input to the clock — which upstream neurons account for it",
        "",
        "E→E = an acetylcholine layer-2 type projecting to an acetylcholine",
        "layer-1 type (ACh is the only excitatory transmitter). `path_weight`",
        "is the realized bodyId-pair weight summed over that type's clock/via",
        "routes; `mean` is the equal-volume FAFB+MCNS average (a type absent",
        "from one volume contributes 0 there). A bodyId pair that feeds several",
        "clock types is counted on each route, so the totals are input mass per",
        "clock route, not unique synapses.",
        "",
        "## Category split",
        "",
        "| dataset | visual | central | clock | sensory_other | other | unclassified |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ds in ("FAFB", "MCNS", "mean"):
        vals = {r.category: r.share for r in ee_cat.itertuples()
                if r.dataset == ds}
        lines.append(
            f"| {ds} | " + " | ".join(pct(vals.get(c, 0.0))
                                     for c in CAT_ORDER) + " |")
    lines += [
        "",
        "`visual` = optic lobe / visual projection / visual centrifugal;",
        "`central` = central brain, ascending/descending and central sensory;",
        "`sensory_other` = non-visual sensory; `clock` = the 32 clock types.",
        "",
        "## Top upstream types by mean E→E path weight",
        "",
        "| rank | type | category FAFB | category MCNS | superclass FAFB | superclass MCNS | FAFB weight | MCNS weight | mean weight | mean neurons |",
        "| ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for i, r in enumerate(ee_fm.head(30).itertuples(), 1):
        lines.append(
            f"| {i} | {r.display} | {txt(r.category_FAFB)} | "
            f"{txt(r.category_MCNS)} | {txt(r.superclass_FAFB)} | "
            f"{txt(r.superclass_MCNS)} | {num(r.path_weight_FAFB)} | "
            f"{num(r.path_weight_MCNS)} | {num(r.path_weight_mean)} | "
            f"{num(r.n_neurons_mean)} |")
    lines += [
        "",
        "The top individual types are mostly visual, but central types are",
        "numerous enough that the two classes are nearly balanced overall.",
        "",
    ]
    return "\n".join(lines) + "\n"


def _readme(verdict, fm, feedbacks, fbm, direct_avg, ee_cat, ee_fm, files):
    def _share(ds, cat):
        row = ee_cat[(ee_cat.dataset == ds) & (ee_cat.category == cat)]
        return f"{100*float(row.share.iloc[0]):.1f}%" if len(row) else "—"

    top_direct = ", ".join(
        direct_avg.sort_values("direct_all_mean", ascending=False)
        .head(5).clock_type)
    top_ee = ", ".join(ee_fm.head(10).display)
    v = verdict.set_index("dataset")

    def _vp(lab, col):
        return f"{100*float(v.loc[lab, col]):.1f}%"

    lines = [
        "# Hypothesis test — is the clock wrapped by an inhibitory two-layer shell?",
        "",
        "**Hypothesis (user, 2026-11-02).** Clock neurons may be wrapped by an",
        "inhibition→inhibition, excitation→inhibition or inhibition→excitation",
        "two-layer motif, so most input cannot drive a large clock response and",
        "the clock stays stable.",
        "",
        "## Operationalization",
        "",
        "- **Sign.** **E = acetylcholine only**; I = glutamate and GABA;",
        "  O = dopamine, serotonin, octopamine, tyramine and histamine",
        "  (modulatory/other, purple); U = unknown/mixed/unclear. `Glut=E` is",
        "  a counterfactual sensitivity only.",
        "- **L1** = direct upstream type of a clock type (from `183`). **L2** =",
        "  upstream type of an L1 type, attributed to the clock through that",
        "  `via` type. Only realized bodyId routes (`bodyid_path=True`) enter",
        "  the sign analysis.",
        "- **The three motifs** are E→I, I→E and I→I; E→E is the",
        "  non-inhibitory comparator. `stabilizing_share` = (E→I + I→E + I→I)",
        "  / all E/I L2 weight. `gating_coverage` = the L1→clock weight-weighted",
        "  fraction of excitatory L1 types whose L2 input contains any",
        "  inhibition.",
        "- **Circle** = a 1 %-gated feedback edge from the same clock type to",
        "  the L1 type (2-cycle) or to the L2 type (3-cycle",
        "  clock→W→U→clock).",
        "",
        "## Verdict",
        "",
    ]
    for r in verdict.itertuples():
        lines += [
            f"### {r.dataset}",
            "",
            f"- Layer-1 input is **{100*r.L1_ACh_share_all:.1f} % ACh**, "
            f"**{100*r.L1_inhibitory_share_all:.1f} % inhibitory** "
            f"(GABA+Glut), **{100*r.L1_modulatory_share_all:.1f} % "
            f"other (modulatory)**, **{100*r.L1_unknown_share_all:.1f} % unknown** "
            f"of all L1 weight. ACh is **{100*r.L1_ACh_share_EI:.1f} %** of "
            f"the ACh-vs-inhibitory input "
            f"(**{100*r.L1_ACh_share_median_EI:.1f} %** at the median clock "
            f"type).",
            f"- Layer-2 ACh→ACh is **{100*r.L2_EtoE_share_overall:.1f} %** of E/I",
            f"  weight overall (**{100*r.L2_EtoE_share_median:.1f} %** median);",
            f"  the three inhibitory-involving motifs are",
            f"  **{100*r.L2_stabilizing_share_overall:.1f} %** overall",
            f"  (**{100*r.L2_stabilizing_share_median:.1f} %** median).",
            f"- Median **gating coverage** is",
            f"  **{100*r.gating_coverage_median:.1f} %** of ACh L1→clock weight.",
            f"- **{r.n_clock_stabilizing_dominant}/32** clock types have the",
            f"  three inhibitory motifs above 50 %;",
            f"  **{r.n_clock_gating_ge_20pct}/32** reach 20 % gating.",
            f"- **{100*r.l2_feedback_gt1_share:.1f} %** of L2 routes have 1 %",
            f"  clock→W feedback; **{100*r.l1_feedback_gt1_share:.1f} %** of L1",
            f"  types have 1 % clock→U feedback.",
            f"- **Feedforward shell (primary):",
            f"  {bool(r.feedforward_shell_primary)}; global shell incl. circle:",
            f"  {bool(r.global_shell_primary)}; closed circle:",
            f"  {bool(r.circle_supported)}.**",
            f"- **Counterfactual Glut=E:** the stabilizing share falls to",
            f"  **{100*r.glut_E_stabilizing_share:.1f} %**, median gating to",
            f"  **{100*r.glut_E_gating_coverage_median:.1f} %**, and the E",
            f"  (ACh+Glut) share rises to",
            f"  **{100*r.glut_E_L1_ACh_share_all:.1f} %** of all input",
            f"  (**{100*r.glut_E_L1_ACh_share_EI:.1f} %** of E/I)",
            f"  (**{r.glut_E_n_clock_stabilizing_dominant}/32** clock types",
            f"  above 50 %).",
            "",
        ]
        if r.dataset == "BANC":
            lines += [
                "  BANC's numbers are predicted-NT only: its verified bodies",
                "  contradict the dopamine calls, so BANC is not used for the",
                "  verdict.",
                "",
            ]
    lines += [
        "**Reading.** With **ACh as the only excitatory transmitter** (GABA",
        "and Glut inhibitory; modulatory/other in purple), the **feedforward",
        "inhibitory shell is",
        "supported**: the three inhibitory-involving motifs are a majority of",
        "the L2 weight, **31/32** clock types cross 50 %, and the clock's",
        "direct input is roughly balanced ACh vs inhibitory rather than",
        "excitatory-dominated. It is **not a clock-wide closed circle**: only",
        "~5 % of L2 routes have 1 % clock→W feedback. The loops that do exist",
        "preferentially involve the inhibitory motifs: I→I has the highest",
        "share (6.9 % FAFB/MCNS, 5.9 % BANC), above E→E (5.0 / 3.7 / 1.5 %);",
        "I→E is 5.6 / 4.7 / 4.0 %. So the circle is a minority motif, but its",
        "sign is consistent with the hypothesis. The **most input** claim is",
        "**partial**: gating covers ~48-52 % of the ACh L1→clock weight, not",
        "all of it. The strict three-test feedforward criterion passes in MCNS",
        "only; FAFB is a narrow miss on gating (47.6 %), even though ACh is",
        "only 46.9 % of all L1 input (51.8 % of ACh-vs-inhibitory).",
        "",
        "**The counterfactual Glut=E shows the dependence.** If glutamate were",
        "excitatory, the stabilizing share would fall to 22.1 / 28.7 / 29.6 %",
        "and the clock would look excitatory-dominated (83.6 / 85.1 / 59.6 %",
        "E); that is the reading the earlier version of this analysis",
        "reported. Under the user-specified ACh-only convention, the",
        "feedforward shell is the majority.",
        "",
        "**Normalization.** The 4×4 figure (`sign_matrix_by_dataset`) shows",
        "shares of **all** realized L2 weight, including O/U; the E/I shares",
        "quoted above and in `03_motif_enrichment_<ds>.csv` are normalized",
        "to E+I.",
        "",
        "## Shell proportion",
        "",
        "| dataset | direct E/I | clock types >50% | direct all | other all | all-three E/I | clock types >50% | E→I |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in verdict.itertuples():
        lines.append(
            f"| {r.dataset} | {100*r.L2_shell_direct_share_overall:.1f}% | "
            f"{r.n_clock_shell_direct_dominant}/32 | "
            f"{100*r.L2_shell_direct_share_all:.1f}% | "
            f"{100*r.L2_other_share_all:.1f}% | "
            f"{100*r.L2_shell_all_three_share_overall:.1f}% | "
            f"{r.n_clock_shell_all_three_dominant}/32 | "
            f"{100*r.L2_EtoI_share_overall:.1f}% |")
    lines += [
        "",
        "`direct E/I` and `all-three E/I` are normalized to ACh+inhibitory",
        "weight; `direct all` and `other all` are fractions of **all** L2",
        "weight, where `other all` is the purple modulatory/unknown residual.",
        "The **direct** shell is a minority of E/I L2 weight overall and is",
        ">50 % in only a subset of clock types; over all L2 weight it is",
        "lower still, because the purple residual is included. The",
        "**all-three** majority is carried substantially by E→I (excitation",
        "onto inhibitory L1); adding I→E and I→I raises the count but does",
        "not make direct inhibition the majority. Per-clock-type tables for",
        "both definitions: [`PER_CLOCK_TYPE.md`](PER_CLOCK_TYPE.md).",
        "",
        "## FAFB+MCNS average and E→E input",
        "",
        f"- **Average direct shell:** top mean types **{top_direct}**; the",
        "  per-type plot is `figures/direct_shell_by_clock_type_avg` and the",
        "  ranked table is `tables/13_direct_shell_avg_fafb_mcns.csv` plus",
        "  `PER_CLOCK_TYPE.md`. The plot is over **all L2 weight**: **blue**",
        "  for I→E/I→I (the direct shell), **green** for E→I, two **oranges**",
        "  for E→E visual/other, and **purple** for Other (modulatory/unknown).",
        "  The E/I-normalized direct shell is also in `13`/`PER_CLOCK_TYPE.md`.",
        "  Rows are sorted by **I→E + I→I + E→I** (all L2 weight); `13` and",
        "  `PER_CLOCK_TYPE.md` carry the rank columns.",
        f"- **All-input direct / Other:** FAFB "
        f"**{_vp('FAFB', 'L2_shell_direct_share_all')} / "
        f"{_vp('FAFB', 'L2_other_share_all')}**, MCNS "
        f"**{_vp('MCNS', 'L2_shell_direct_share_all')} / "
        f"{_vp('MCNS', 'L2_other_share_all')}**.",
        f"- **E→E input by class:** visual **{_share('FAFB', 'visual')} / "
        f"{_share('MCNS', 'visual')} / {_share('mean', 'visual')}**,",
        f"  central **{_share('FAFB', 'central')} / {_share('MCNS', 'central')} "
        f"/ {_share('mean', 'central')}**,",
        f"  clock **{_share('FAFB', 'clock')} / {_share('MCNS', 'clock')} / "
        f"{_share('mean', 'clock')}** (FAFB / MCNS / mean).",
        f"- **Top E→E types (mean):** {top_ee}. Full tables: `EE_INPUT.md`,",
        "  `tables/14_ee_input_by_type.csv`,",
        "  `tables/15_ee_input_by_category.csv`.",
        "",
        "## Sensitivity (counterfactual Glut=E)",
        "",
        "| dataset | Glut=E L1 E | Glut=E stabilizing | Glut=E median gating | Glut=E clock types >50% | agreement ≥0.8 coverage | agreement stabilizing |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    # filled by the caller through the tables; this block is replaced below
    lines += [
        "",
        "## FM-shared",
        "",
        "| volume | EE | EI | IE | II | stabilizing | OR I→E vs I→I |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in fm.itertuples():
        lines.append(
            f"| {r.volume} | {100*r.w_EtoE_share:.1f}% | "
            f"{100*r.w_EtoI_share:.1f}% | {100*r.w_ItoE_share:.1f}% | "
            f"{100*r.w_ItoI_share:.1f}% | "
            f"{100*r.w_stabilizing_share:.1f}% | "
            f"{r.w_OR_I_onto_E:.2f} |")
    lines += [
        "",
        "The exact FAFB+MCNS shared set is consistent with the per-volume",
        "result: the three motifs are 63.2 / 67.6 % of E/I weight and the",
        "I→E enrichment is 1.19 / 1.24.",
        "",
        "## Feedback / cycles",
        "",
        "| dataset | L1 2-cycles (1%) | L2 3-cycles (1%) | L1↔L2 reciprocal |",
        "| --- | ---: | ---: | ---: |",
    ]
    for lab in ORDER:
        fb = feedbacks[lab].iloc[0]
        lines.append(
            f"| {lab} | {100*fb.l1_feedback_gt1_share:.1f}% | "
            f"{100*fb.l2_feedback_gt1_share:.1f}% | "
            f"{100*fb.l1_l2_reciprocal_share:.1f}% |")
    lines += [
        "",
        "**Feedback by motif** (share of that motif's routes with a 1 %",
        "clock→W feedback edge):",
        "",
        "| dataset | E→E | E→I | I→E | I→I |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for lab in ORDER:
        d = fbm[lab].set_index("motif")["feedback_gt1_share"]
        lines.append(
            f"| {lab} | {100*d.get('E->E', 0):.1f}% | "
            f"{100*d.get('E->I', 0):.1f}% | "
            f"{100*d.get('I->E', 0):.1f}% | "
            f"{100*d.get('I->I', 0):.1f}% |")
    lines += [
        "",
        "## Caveats",
        "",
        "- **Anatomy, not physiology.** Transmitter identity is a coarse sign",
        "  proxy; synaptic weight is not functional strength, and receptor",
        "  sign, shunting inhibition and neuromodulation are not measured.",
        "- **Type-level majorities hide heterogeneity.** `nt_agreement` and",
        "  vote counts are in `183`'s tables; the ≥0.8-agreement sensitivity",
        "  checks the main pattern.",
        "- **BANC's predicted NT is unreliable for this population** (its",
        "  verified bodies carry no dopamine; see `183`'s `12` table). BANC is",
        "  shown but not used for the verdict.",
        "- **The 1 % adjusted-ratio gate and ≥3-synapse floor** are inherited",
        "  from `183`; weaker or sparser routes are outside the analysis.",
        "- **No stability measurement.** The test is about motif dominance,",
        "  not about whether the clock actually resists perturbation.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/01_sign_composition_<ds>.csv` | L1/L2 sign composition by weight, neurons and routes |",
        "| `tables/02_motif_matrix_<ds>.csv` | 4×4 L1×L2 sign matrix with weights, paths, neurons and shares |",
        "| `tables/03_motif_enrichment_<ds>.csv` | 2×2 E/I enrichment, OR, chi-square, stabilizing/suppressive shares |",
        "| `tables/04_by_clock_type_<ds>.csv` | per-clock stabilizing share, gating coverage, ratio and feedback |",
        "| `tables/05_fmshared_motifs.csv` | FAFB/MCNS shared and consensus motifs |",
        "| `tables/06_feedback_cycles_<ds>.csv` | per-clock feedback/reciprocity counts and totals |",
        "| `tables/10_feedback_by_motif_<ds>.csv` | per-motif 1 % clock feedback shares |",
        "| `tables/11_feedback_by_motif_summary.csv` | the four E/I motifs side by side |",
        "| `tables/12_per_clock_type_summary.csv` | per-clock-type summary of both shell definitions |",
        "| `tables/13_direct_shell_avg_fafb_mcns.csv` | FAFB+MCNS mean direct shell per clock type |",
        "| `tables/14_ee_input_by_type.csv` | E→E input per upstream type, per volume and mean |",
        "| `tables/15_ee_input_by_category.csv` | E→E input by broad class |",
        "| `PER_CLOCK_TYPE.md` | the same summary as readable per-dataset tables |",
        "| `EE_INPUT.md` | E→E class split and top upstream types |",
        "| `figures/direct_shell_by_clock_type_avg.{png,svg}` | per-type all-L2 composition: blue direct shell, green E→I, orange E→E visual/other, purple Other |",
        "| `figures/ee_input_by_category.{png,svg}` | E→E class split and top types |",
        "| `tables/07_sensitivity_glut_E.csv` | counterfactual Glut=E recomputation |",
        "| `tables/08_sensitivity_agreement.csv` | NT-agreement ≥0.8 recomputation |",
        "| `tables/09_verdict_summary.csv` | one row per dataset with the four dominance tests |",
        "| `figures/sign_matrix_by_dataset.{png,svg}` | 4×4 sign matrices |",
        "| `figures/motif_composition_by_clock_type.{png,svg}` | per-clock motif composition, gating and feedback |",
        "| `figures/hypothesis_summary.{png,svg}` | headline three-panel summary |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/"
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/"
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/187_clock_upstream_inhibition_wrap.py",
        "```",
        "",
        "Run `183` first; this analysis reads its tables and rebuilds the",
        "type-edge aggregate only if the ignored cache is absent.",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="187 inhibitory-shell hypothesis")
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    log(f"[187] inhibitory-shell hypothesis — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"datasets={only}")
    snap = m183.get_mapper_snapshot()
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
        log(f"[187] archived {len(moved)} prior deliverable files to "
            f"{moved[0].parent if moved else ''}")

    vols = {}
    matrices, sign_comps, by_clock_dfs, feedbacks, fbm_dfs = {}, {}, {}, {}, {}
    files = []
    for lab in ORDER:
        if lab not in only:
            continue
        log(f"[187] {lab}: loading tables and aggregate")
        l1, l2 = load_tables(lab)
        l2 = _attach_category(l2, lab)
        agg = load_agg(lab, snap)
        vols[lab] = (l1, l2, agg)
        sc = sign_composition(l1, l2)
        sign_comps[lab] = sc
        files.append(_write(f"01_sign_composition_{SAFE[lab]}.csv", sc))
        m = motif_matrix(l2)
        matrices[lab] = m
        files.append(_write(f"02_motif_matrix_{SAFE[lab]}.csv", m))
        rows = []
        for metric, weight_col in (("weight", "weight"),
                                   ("neurons", "neurons"),
                                   ("routes", "routes")):
            en = enrichment(m, weight_col=weight_col)
            rows.append({"dataset": lab, "weighting": metric, **en})
        en = pd.DataFrame(rows)
        files.append(_write(f"03_motif_enrichment_{SAFE[lab]}.csv", en))
        bc = by_clock(l1, l2, agg)
        by_clock_dfs[lab] = bc
        files.append(_write(f"04_by_clock_type_{SAFE[lab]}.csv", bc))
        fb = feedback_table(bc)
        feedbacks[lab] = fb
        files.append(_write(f"06_feedback_cycles_{SAFE[lab]}.csv", fb))
        fbm = feedback_by_motif(l2, agg)
        fbm_dfs[lab] = fbm
        files.append(_write(f"10_feedback_by_motif_{SAFE[lab]}.csv", fbm))
        log(f"[187] {lab}: L1 E share {bc.L1_E_share.median():.3f}; "
            f"L2 E->E {bc.L2_EtoE_share.median():.3f}; "
            f"stabilizing {bc.L2_stabilizing_share.median():.3f}; "
            f"gating {bc.gating_coverage.median():.3f}; "
            f"L2 1% feedback {fb.l2_feedback_gt1_share.iloc[0]:.3f}")

    fm = fmshared_motifs()
    files.append(_write("05_fmshared_motifs.csv", fm))
    per_clock = pd.concat(
        [df.assign(dataset=lab) for lab, df in by_clock_dfs.items()],
        ignore_index=True)
    per_clock_cols = [
        "dataset", "clock_type", "n_l1_types", "n_l2_routes",
        "L1_ACh_share_all", "L1_inhibitory_share_all", "L1_ACh_share_EI",
        "L2_EtoE_share", "L2_EtoE_visual_share", "L2_EtoE_other_share",
        "EtoE_visual_fraction",
        "L2_EtoI_share", "L2_ItoE_share", "L2_ItoI_share",
        "L2_shell_direct_share", "L2_shell_all_three_share",
        "L2_ItoE_all", "L2_ItoI_all", "L2_EtoI_all", "L2_EtoE_all",
        "L2_EtoE_visual_all", "L2_EtoE_other_all", "L2_other_all",
        "L2_shell_direct_all", "L2_shell_all_three_all",
        "gating_coverage", "l2_feedback_gt1_share", "shell_class",
    ]
    per_clock = per_clock[per_clock_cols]
    files.append(_write("12_per_clock_type_summary.csv", per_clock))

    direct_rows = []
    for ct in TYPE32:
        f = per_clock[(per_clock.dataset == "FAFB")
                      & (per_clock.clock_type == ct)].iloc[0]
        m = per_clock[(per_clock.dataset == "MCNS")
                      & (per_clock.clock_type == ct)].iloc[0]
        direct = (float(f.L2_shell_direct_share)
                  + float(m.L2_shell_direct_share)) / 2.0
        all3 = (float(f.L2_shell_all_three_share)
                + float(m.L2_shell_all_three_share)) / 2.0
        all3_all = (float(f.L2_shell_all_three_all)
                    + float(m.L2_shell_all_three_all)) / 2.0
        direct_all = (float(f.L2_shell_direct_all)
                      + float(m.L2_shell_direct_all)) / 2.0
        other_all = (float(f.L2_other_all) + float(m.L2_other_all)) / 2.0
        direct_rows.append({
            "clock_type": ct,
            "L1_ACh_share_all_mean": (float(f.L1_ACh_share_all)
                                      + float(m.L1_ACh_share_all)) / 2.0,
            "L1_inhibitory_share_all_mean": (
                float(f.L1_inhibitory_share_all)
                + float(m.L1_inhibitory_share_all)) / 2.0,
            "L2_EtoE_share_mean": (float(f.L2_EtoE_share)
                                   + float(m.L2_EtoE_share)) / 2.0,
            "L2_EtoE_visual_share_mean": (
                float(f.L2_EtoE_visual_share)
                + float(m.L2_EtoE_visual_share)) / 2.0,
            "L2_EtoE_other_share_mean": (
                float(f.L2_EtoE_other_share)
                + float(m.L2_EtoE_other_share)) / 2.0,
            "L2_EtoI_share_mean": (float(f.L2_EtoI_share)
                                   + float(m.L2_EtoI_share)) / 2.0,
            "L2_ItoE_share_mean": (float(f.L2_ItoE_share)
                                   + float(m.L2_ItoE_share)) / 2.0,
            "L2_ItoI_share_mean": (float(f.L2_ItoI_share)
                                   + float(m.L2_ItoI_share)) / 2.0,
            "L2_EtoE_all_mean": (float(f.L2_EtoE_all)
                                 + float(m.L2_EtoE_all)) / 2.0,
            "L2_EtoE_visual_all_mean": (
                float(f.L2_EtoE_visual_all)
                + float(m.L2_EtoE_visual_all)) / 2.0,
            "L2_EtoE_other_all_mean": (
                float(f.L2_EtoE_other_all)
                + float(m.L2_EtoE_other_all)) / 2.0,
            "L2_EtoI_all_mean": (float(f.L2_EtoI_all)
                                 + float(m.L2_EtoI_all)) / 2.0,
            "L2_ItoE_all_mean": (float(f.L2_ItoE_all)
                                 + float(m.L2_ItoE_all)) / 2.0,
            "L2_ItoI_all_mean": (float(f.L2_ItoI_all)
                                 + float(m.L2_ItoI_all)) / 2.0,
            "L2_other_all_mean": other_all,
            "direct_FAFB": float(f.L2_shell_direct_share),
            "direct_MCNS": float(m.L2_shell_direct_share),
            "direct_mean": direct,
            "direct_all_FAFB": float(f.L2_shell_direct_all),
            "direct_all_MCNS": float(m.L2_shell_direct_all),
            "direct_all_mean": direct_all,
            "all3_FAFB": float(f.L2_shell_all_three_share),
            "all3_MCNS": float(m.L2_shell_all_three_share),
            "all3_mean": all3,
            "all3_all_FAFB": float(f.L2_shell_all_three_all),
            "all3_all_MCNS": float(m.L2_shell_all_three_all),
            "all3_all_mean": all3_all,
            "gating_mean": (float(f.gating_coverage)
                            + float(m.gating_coverage)) / 2.0,
            "feedback_mean": (float(f.l2_feedback_gt1_share)
                              + float(m.l2_feedback_gt1_share)) / 2.0,
            "shell_class_mean": ("direct >50%" if direct > 0.5
                                 else "all-three >50%, direct <=50%"
                                 if all3 > 0.5 else "all-three <=50%"),
        })
    direct_avg = pd.DataFrame(direct_rows)
    direct_avg["rank_all3_all"] = direct_avg["all3_all_mean"].rank(
        ascending=False, method="min").astype(int)
    direct_avg["rank_all3_EI"] = direct_avg["all3_mean"].rank(
        ascending=False, method="min").astype(int)
    direct_avg["rank_direct_all"] = direct_avg["direct_all_mean"].rank(
        ascending=False, method="min").astype(int)
    direct_avg["rank_direct_EI"] = direct_avg["direct_mean"].rank(
        ascending=False, method="min").astype(int)
    direct_avg = direct_avg.sort_values(
        "all3_all_mean", ascending=False).reset_index(drop=True)
    files.append(_write("13_direct_shell_avg_fafb_mcns.csv", direct_avg))

    ee_f = _ee_by_type("FAFB", vols["FAFB"][0], vols["FAFB"][1])
    ee_m = _ee_by_type("MCNS", vols["MCNS"][0], vols["MCNS"][1])
    ee_fm = _ee_fm(ee_f, ee_m)
    ee_cols = [
        "upstream_key", "upstream_display_FAFB", "upstream_display_MCNS",
        "upstream_native_names_FAFB", "upstream_native_names_MCNS",
        "category_FAFB", "category_MCNS", "superclass_FAFB", "superclass_MCNS",
        "cell_class_FAFB", "cell_class_MCNS", "is_clock_FAFB", "is_clock_MCNS",
        "path_weight_FAFB", "path_weight_MCNS", "path_weight_mean",
        "n_neurons_FAFB", "n_neurons_MCNS", "n_neurons_mean",
        "routes_FAFB", "routes_MCNS",
    ]
    files.append(_write("14_ee_input_by_type.csv", ee_fm[ee_cols]))
    ee_cat = _ee_category_summary(ee_f, ee_m)
    files.append(_write("15_ee_input_by_category.csv", ee_cat))
    fbm_sum = pd.concat([df.assign(dataset=lab)
                         for lab, df in fbm_dfs.items()], ignore_index=True)
    fbm_sum = fbm_sum[fbm_sum.motif.isin(["E->E", "E->I", "I->E", "I->I"])]
    fbm_sum = fbm_sum[["dataset", "motif", "routes", "feedback_gt1",
                       "feedback_gt1_share"]]
    files.append(_write("11_feedback_by_motif_summary.csv", fbm_sum))
    glut = sensitivity_glut_e(vols)
    files.append(_write("07_sensitivity_glut_E.csv", glut))
    agree = sensitivity_agreement(vols)
    files.append(_write("08_sensitivity_agreement.csv", agree))
    verdict = verdict_summary(by_clock_dfs, feedbacks, fm, sign_comps,
                              matrices, glut)
    files.append(_write("09_verdict_summary.csv", verdict))
    md = _per_clock_md(per_clock, verdict, direct_avg)
    (OUT / "PER_CLOCK_TYPE.md").write_text(md, encoding="utf-8")
    files.append(OUT / "PER_CLOCK_TYPE.md")
    log(f"[187]   PER_CLOCK_TYPE.md ({len(per_clock):,} rows)")
    ee_md = _ee_md(ee_fm, ee_cat)
    (OUT / "EE_INPUT.md").write_text(ee_md, encoding="utf-8")
    files.append(OUT / "EE_INPUT.md")
    log(f"[187]   EE_INPUT.md ({len(ee_fm):,} types)")

    if not args.skip_figures:
        _fig_sign_matrices(matrices)
        _fig_by_clock(by_clock_dfs, direct_avg)
        _fig_summary(verdict, sign_comps, matrices, by_clock_dfs)
        _fig_direct_avg(direct_avg)
        _fig_ee(ee_fm, ee_cat)
        files += sorted(FIGURES.glob("*.png")) + sorted(FIGURES.glob("*.svg"))

    # fill the sensitivity block in the README with measured numbers
    readme = _readme(verdict, fm, feedbacks, fbm_dfs, direct_avg, ee_cat,
                     ee_fm, files)
    sens_rows = []
    for lab in ORDER:
        if lab not in vols:
            continue
        g = glut[glut.dataset == lab].iloc[0]
        a = agree[agree.dataset == lab].iloc[0]
        sens_rows.append(
            f"| {lab} | {100*g.L1_E_share_all:.1f}% | "
            f"{100*g.w_stabilizing_share:.1f}% | "
            f"{100*g.gating_coverage_median:.1f}% | "
            f"{int(g.n_clock_stabilizing_dominant)}/32 | "
            f"{100*a.weight_coverage:.1f}% | "
            f"{100*a.w_stabilizing_share:.1f}% |")
    readme = readme.replace(
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n\n## FM-shared",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        + "\n".join(sens_rows)
        + "\n\n## FM-shared")
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    manifest = {
        "script": "analysis/187_clock_upstream_inhibition_wrap.py",
        "operation": "187 — inhibitory two-layer shell hypothesis test",
        "stamp": args.stamp,
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "parent": "analysis/183_clock_upstream_2hop.py",
        "signs": {"E": sorted(E_NT), "I": sorted(I_NT), "O": sorted(O_NT),
                  "U": sorted(U_NT)},
        "verdict": verdict.to_dict(orient="records"),
        "fmshared": fm.to_dict(orient="records"),
        "files": [str(Path(p).relative_to(be.PROJECT)) for p in files],
        "file_digests": [
            {"path": str(Path(p).relative_to(be.PROJECT)),
             "sha256": cs.sha256(Path(p)),
             "bytes": Path(p).stat().st_size} for p in files],
        "caveat": "anatomy and transmitter identity, not physiology; BANC "
                  "predicted NT is unreliable and is not used for the verdict",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-clock-upstream-2hop-inhibition-wrap")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    prov = be.provenance()
    v = verdict.set_index("dataset")

    def _pct(lab, col):
        return f"{100*float(v.loc[lab, col]):.1f}" if lab in v.index else "—"

    def _n(lab, col):
        return f"{int(v.loc[lab, col])}" if lab in v.index else "—"

    def _cat_share(ds, cat):
        row = ee_cat[(ee_cat.dataset == ds) & (ee_cat.category == cat)]
        return f"{100*float(row.share.iloc[0]):.1f}" if len(row) else "—"

    rec = [
        f"# 187 — inhibitory two-layer shell hypothesis  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Is the clock wrapped by an inhibition→inhibition,",
        "excitation→inhibition or inhibition→excitation two-layer motif that",
        "keeps most input from driving it?",
        "",
        "**Method.** `183`'s realized L1/L2 routes, classified by transmitter",
        "sign (E = ACh only; I = Glut/GABA; O = modulatory/other incl. "
        "histamine; U = unknown);",
        "2×2 E/I motif matrices by weight, neurons and routes; per-clock",
        "stabilizing share and gating coverage; 1 %-gated feedback cycles.",
        "ACh is the only excitatory transmitter; Glut=E is a counterfactual",
        "sensitivity; NT-agreement ≥0.8 is a robustness check.",
        "",
        "**Verdict.** With **ACh as the only excitatory transmitter** (GABA and",
        "Glut inhibitory; modulatory/other purple), the **feedforward "
        "inhibitory shell**",
        "is supported: L1 input is ",
        f"**{_pct('FAFB', 'L1_ACh_share_all')} / "
        f"{_pct('MCNS', 'L1_ACh_share_all')} / "
        f"{_pct('BANC', 'L1_ACh_share_all')} % ACh**, "
        f"**{_pct('FAFB', 'L1_inhibitory_share_all')} / "
        f"{_pct('MCNS', 'L1_inhibitory_share_all')} / "
        f"{_pct('BANC', 'L1_inhibitory_share_all')} % inhibitory** of all "
        "weight (FAFB/MCNS/BANC); L2 ACh→ACh is "
        f"**{_pct('FAFB', 'L2_EtoE_share_overall')} / "
        f"{_pct('MCNS', 'L2_EtoE_share_overall')} / "
        f"{_pct('BANC', 'L2_EtoE_share_overall')} %** of E/I weight, while "
        "the three inhibitory motifs cover "
        f"**{_pct('FAFB', 'L2_stabilizing_share_overall')} / "
        f"{_pct('MCNS', 'L2_stabilizing_share_overall')} / "
        f"{_pct('BANC', 'L2_stabilizing_share_overall')} %**; the **direct "
        "I→E+I→I** shell is "
        f"**{_pct('FAFB', 'L2_shell_direct_share_overall')} / "
        f"{_pct('MCNS', 'L2_shell_direct_share_overall')} / "
        f"{_pct('BANC', 'L2_shell_direct_share_overall')} %** and >50 % in "
        f"**{_n('FAFB', 'n_clock_shell_direct_dominant')} / "
        f"{_n('MCNS', 'n_clock_shell_direct_dominant')} / "
        f"{_n('BANC', 'n_clock_shell_direct_dominant')}** clock types; "
        "median gating coverage is "
        f"**{_pct('FAFB', 'gating_coverage_median')} / "
        f"{_pct('MCNS', 'gating_coverage_median')} / "
        f"{_pct('BANC', 'gating_coverage_median')} %**; and "
        f"**{_n('FAFB', 'n_clock_stabilizing_dominant')} / "
        f"{_n('MCNS', 'n_clock_stabilizing_dominant')} / "
        f"{_n('BANC', 'n_clock_stabilizing_dominant')}** clock types cross "
        "50 %. The **most input** claim is partial: gating covers ~48-52 % "
        "of the ACh L1→clock weight; the strict three-test feedforward "
        "criterion passes in MCNS only (FAFB is a narrow miss). The "
        "**closed circle is a minority**: only "
        f"**{_pct('FAFB', 'l2_feedback_gt1_share')} / "
        f"{_pct('MCNS', 'l2_feedback_gt1_share')} / "
        f"{_pct('BANC', 'l2_feedback_gt1_share')} %** of L2 routes have "
        "1 % clock→W feedback, but the loops that do exist preferentially "
        "involve the inhibitory motifs: I→I is highest (6.9 / 6.9 / 5.9 %), "
        "above E→E (5.0 / 3.7 / 1.5 %), with I→E at 5.6 / 4.7 / 4.0 %. The "
        "circle is not clock-wide, but its sign is consistent with the "
        "hypothesis. The **Glut=E counterfactual** would reduce the "
        "stabilizing share to "
        f"**{_pct('FAFB', 'glut_E_stabilizing_share')} / "
        f"{_pct('MCNS', 'glut_E_stabilizing_share')} / "
        f"{_pct('BANC', 'glut_E_stabilizing_share')} %** and restore the "
        "excitatory-dominated reading. The exceptions to the 31/32 are listed "
        "in `04_by_clock_type_<ds>.csv`.",
        "",
        "**FAFB+MCNS average and E→E input.** Top mean direct-shell types: "
        f"**{', '.join(direct_avg.sort_values('direct_all_mean', ascending=False).head(5).clock_type)}**. E→E input by class "
        f"(FAFB/MCNS/mean): visual "
        f"**{_cat_share('FAFB', 'visual')} / "
        f"{_cat_share('MCNS', 'visual')} / {_cat_share('mean', 'visual')} %**; "
        f"central **{_cat_share('FAFB', 'central')} / "
        f"{_cat_share('MCNS', 'central')} / {_cat_share('mean', 'central')} %**; "
        f"clock **{_cat_share('FAFB', 'clock')} / "
        f"{_cat_share('MCNS', 'clock')} / {_cat_share('mean', 'clock')} %**. "
        f"Top types: **{', '.join(ee_fm.head(10).display)}**. All-input direct "
        f"shell / Other: FAFB **{_pct('FAFB', 'L2_shell_direct_share_all')} / "
        f"{_pct('FAFB', 'L2_other_share_all')} %**, MCNS "
        f"**{_pct('MCNS', 'L2_shell_direct_share_all')} / "
        f"{_pct('MCNS', 'L2_other_share_all')} %**. The per-type composition "
        "figure uses blue for I→E/I→I, green for E→I, two oranges for E→E "
        "visual/other, and purple for Other. Full per-type ",
        "tables in `PER_CLOCK_TYPE.md` / `EE_INPUT.md`.",
        "",
        "**Validation.** The type-edge aggregate reproduces `01` "
        "(337/356/225 intra) and `20` (1,922/2,690/1,159 input; "
        "2,031/2,365/1,260 output) cell for cell, so the feedback counts are "
        "tied to the clean published tables.",
        "",
        "**Caveats.** Anatomy, not physiology; type-level NT majorities;",
        "synaptic weight ≠ functional strength; BANC predicted NT is",
        "unreliable and excluded from the verdict.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/187_clock_upstream_inhibition_wrap.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[187] record: {record}")
    log("[187] DONE")


if __name__ == "__main__":
    main()
