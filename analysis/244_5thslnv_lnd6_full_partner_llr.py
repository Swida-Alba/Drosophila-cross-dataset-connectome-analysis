#!/usr/bin/env python
"""244 — separate the two R-side `5thsLNv_LNd6` neurons by their FULL connectivity
profile (all partners, no top-25), via a log-likelihood-ratio template match.

Question
    The male-CNS `5thsLNv_LNd6` R pair (12254, 11901) must be split into
    `5th-LNv` and `LNd_CRY+_ITP+` by connectivity; the L pair (13531, 14633) is
    the morphologically-established anchor for each type.  The UI lane and the
    original pairing truncate each profile to top_k=25 partner bodyIds, which
    starves the differential signal (243's stripped residual was 3-4 types).
    The user asks to use ALL partners and separate the R pair gracefully.

Method
    Full partner-TYPE profiles are read from DROCAT's male-cns connection cache
    (every edge >= threshold, aggregated by native partner type; no top-k).
    Partner types are the side-agnostic unit, avoiding the bodyId hemisphere
    confound (records/2026-10-27_...shared-partner-validation).

    The two L anchors are templates.  With per-direction proportions
    p = share(13531) [5th-LNv] and q = share(14633) [LNd], each R neuron r is
    scored by the cross-entropy / log-likelihood ratio over ALL its partners:

        LLR(r) = sum_t share_r(t) * log2( (p_t + eps) / (q_t + eps) )      [bits]

    Generic partners have p~q so log2~0 and contribute nothing automatically —
    no arbitrary strip set is needed; only type-differential partners drive the
    sign.  LLR > 0 => 5th-LNv-like, LLR < 0 => LNd-like.  Equivalently
    LLR = KL(r||q) - KL(r||p): positive means r's connectome is closer to the
    5th template in KL divergence.  Templates use only the L anchors, so the R
    test is non-circular.  Directions are scored separately and summed (bits
    add) for a combined score.

    Robustness: synapse-threshold sweep, leave-one-partner-type-out jackknife
    (fraction of replicates keeping the assigned sign), and eps sensitivity.
    Baseline: full-profile cosine-to-anchor margin (the metric that left the
    input-side 11901 a near tie), reported beside the LLR.

Inputs
    user_data/mcns_double_claimed_assignments.csv
    DROCAT datasets/male-cns_v1_0/..._allneurons_neuron_df.csv
    DROCAT cache/male-cns_v1_0/connections.parquet

Outputs
    data/profiling_and_comparison/figures/5thslnv_lnd6_full_partner_llr/
      llr_scores.csv, llr_contributions.csv, llr_robustness.csv,
      baseline_cosine.csv, llr_separation.{png,svg}, README.md
    records/<date>_type_mapper-5thslnv-lnd6-full-partner-llr/
      record.md, provenance.json, run_manifest.json

Gates
    curation ids/letters equal the settlement; native type/side/instance agree;
    cache rows unique and positive; no autapses; typed+untyped partition the
    rows; at the primary threshold each direction has >=20 partner types; the
    LLR sign assignment is a bijection equal to the curation; figure size
    floors; output digests.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory
import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

SAFE = "male-cns_v1_0"
DATASET = "male-cns:v1.0"
CURATION = be.USER_DATA / "mcns_double_claimed_assignments.csv"
NEURON_TABLE = be.DATASETS / SAFE / f"{SAFE}_allneurons_neuron_df.csv"
CONNECTIONS = be.CACHE / SAFE / "connections.parquet"
OUT = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "5thslnv_lnd6_full_partner_llr")

IDS = ("12254", "13531", "11901", "14633")
ASSIGNED = {"12254": "5th-LNv", "13531": "5th-LNv",
            "11901": "LNd_CRY+_ITP+", "14633": "LNd_CRY+_ITP+"}
ANCHOR = {"5th-LNv": "13531", "LNd_CRY+_ITP+": "14633"}
RN = ("12254", "11901")
DIRECTIONS = (("out", "bodyId_pre", "bodyId_post"),
              ("in", "bodyId_post", "bodyId_pre"))
THRESHOLDS = (1, 2, 3, 4, 5, 6, 8, 10)
PRIMARY = 3
EPS = 1e-3
EPS_SENS = (1e-4, 1e-3, 1e-2)
SEED = 20261110
B_BOOT = 2000
B_PERM = 20000
NEURON_COLOR = {"12254": "#1f77b4", "11901": "#ff7f0e"}


def fail(m):
    raise SystemExit(f"[244] {m}")


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_curation():
    d = pd.read_csv(CURATION, dtype=str)
    d = d[d.bodyId.isin(IDS)]
    if set(d.bodyId) != set(IDS) or d.bodyId.duplicated().any():
        fail("curation ids mismatch")
    if dict(zip(d.bodyId, d.assigned_fafb_type)) != ASSIGNED:
        fail("curation assignment mismatch")
    return d


def load_meta():
    d = pd.read_csv(NEURON_TABLE, dtype={"bodyId": str}, low_memory=False)
    if d.bodyId.duplicated().any():
        fail("neuron table duplicated bodyId")
    return d.set_index("bodyId")


def load_edges():
    if not CONNECTIONS.is_file():
        fail(f"missing cache {CONNECTIONS}")
    lf = pl.scan_parquet(CONNECTIONS).select(["bodyId_pre", "bodyId_post", "weight"])
    frames = {}
    for name, selfc, partc in DIRECTIONS:
        col = "bodyId_pre" if name == "out" else "bodyId_post"
        d = lf.filter(pl.col(col).is_in(list(IDS))).collect().to_pandas()
        d["bodyId_pre"] = d.bodyId_pre.astype(str)
        d["bodyId_post"] = d.bodyId_post.astype(str)
        if d.duplicated(["bodyId_pre", "bodyId_post"]).any():
            fail(f"{name}: duplicated pre/post")
        if (d.weight <= 0).any():
            fail(f"{name}: non-positive weight")
        frames[name] = d
    return frames


def typed_profile(edges, selfc, partc, meta, thr):
    x = edges[edges.weight >= thr].copy()
    x["t"] = x[partc].map(meta["type"])
    typed = x.dropna(subset=["t"])
    piv = (typed.pivot_table(index="t", columns=selfc, values="weight",
                             aggfunc="sum", fill_value=0)
           .reindex(columns=list(IDS), fill_value=0))
    return piv, {"rows": int(len(x)), "untyped_rows": int(len(x) - len(typed))}


def proportions(t):
    tot = t.sum(axis=0)
    if (tot <= 0).any():
        fail("a neuron has zero weight at this threshold")
    return t.div(tot, axis=1)


def llr(P, r, eps=EPS):
    p = P[ANCHOR["5th-LNv"]].to_numpy(float)
    q = P[ANCHOR["LNd_CRY+_ITP+"]].to_numpy(float)
    lr = np.log2((p + eps) / (q + eps))
    return float(P[r].to_numpy(float) @ lr), lr


def cos(a, b):
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / na / nb) if na and nb else float("nan")


def synapse_bootstrap(profiles):
    """Multinomial bootstrap over each neuron's synapses (counting-noise model).

    Each neuron's synapse total is resampled multinomially over its partner
    types; the two L anchors are resampled ONCE per replicate and shared by
    both R neurons, so template noise enters the 12254-11901 difference with
    the correct coupling.  Returns {threshold: {r: B combined-LLR samples}}.
    """
    rng = np.random.default_rng(SEED)
    out = {}
    for thr in THRESHOLDS:
        frames = {d: profiles[d][thr] for d in profiles}
        totals = {d: frames[d].sum(axis=0) for d in frames}
        samples = {r: np.empty(B_BOOT) for r in RN}
        for b in range(B_BOOT):
            lr_star, sh_star = {}, {}
            for d, t in frames.items():
                tot = totals[d]
                sh, lrv = {}, None
                p = q = None
                for bid in IDS:
                    w = rng.multinomial(int(round(tot[bid])),
                                        t[bid].to_numpy(float) / tot[bid])
                    sh[bid] = w / tot[bid]
                lrv = np.log2((sh["13531"] + EPS) / (sh["14633"] + EPS))
                lr_star[d] = lrv
                sh_star[d] = sh
            for r in RN:
                samples[r][b] = sum(float(sh_star[d][r] @ lr_star[d])
                                    for d in frames)
        out[thr] = samples
    return out


def bootstrap_stats(obs_by_thr, boot):
    """95% percentile CIs, P(wrong sign) per neuron, and the 12254-11901
    difference (coupled through the shared anchor resamples)."""
    rows = []
    for thr in THRESHOLDS:
        for r in RN:
            s = boot[thr][r]
            obs = obs_by_thr[thr][r]
            lo, hi = np.percentile(s, [2.5, 97.5])
            rows.append({"threshold": thr, "r_neuron": r, "llr_obs": obs,
                         "ci95_lo": float(lo), "ci95_hi": float(hi),
                         "p_wrong_sign": float(np.mean(np.sign(s) != np.sign(obs)))})
        delta = boot[thr]["12254"] - boot[thr]["11901"]
        dobs = obs_by_thr[thr]["12254"] - obs_by_thr[thr]["11901"]
        dlo, dhi = np.percentile(delta, [2.5, 97.5])
        rows.append({"threshold": thr, "r_neuron": "difference_12254_minus_11901",
                     "llr_obs": dobs, "ci95_lo": float(dlo), "ci95_hi": float(dhi),
                     "p_wrong_sign": float(np.mean(delta <= 0))})
    return pd.DataFrame(rows)


def permutation_null(profiles):
    """Assumption-light cross-check: permute the anchor log-ratio across
    partner types and ask whether each R neuron's partner mass aligns with the
    anchor differential more than chance.  Two-sided p on |LLR|."""
    rng = np.random.default_rng(SEED + 1)
    rows = []
    for thr in THRESHOLDS:
        nulls, obs = {}, {}
        for d in profiles:
            t = profiles[d][thr]
            P = proportions(t)
            lrv = np.log2((P["13531"].to_numpy(float) + EPS)
                          / (P["14633"].to_numpy(float) + EPS))
            idx = rng.random((B_PERM, len(lrv))).argsort(axis=1)
            for r in RN:
                sv = P[r].to_numpy(float)
                nulls[(d, r)] = lrv[idx] @ sv
                obs[(d, r)] = float(sv @ lrv)
        for r in RN:
            comb_null = sum(nulls[(d, r)] for d in profiles)
            comb_obs = sum(obs[(d, r)] for d in profiles)
            rows.append({"threshold": thr, "r_neuron": r, "scope": "combined",
                         "llr_obs": comb_obs,
                         "p_two_sided": float(np.mean(
                             np.abs(comb_null) >= abs(comb_obs) - 1e-12))})
            if thr == PRIMARY:
                for d in profiles:
                    rows.append({"threshold": thr, "r_neuron": r, "scope": d,
                                 "llr_obs": obs[(d, r)],
                                 "p_two_sided": float(np.mean(
                                     np.abs(nulls[(d, r)])
                                     >= abs(obs[(d, r)]) - 1e-12))})
    return pd.DataFrame(rows)


def setup_mpl():
    mpl.rcParams.update({"svg.fonttype": "none", "pdf.fonttype": 42,
                         "font.family": "Arial", "axes.linewidth": 0.8})


def draw(comb_all, bstats, png, svg):
    """Full-size figure; the AXES box alone is 1/3 linear scale. Lines with
    95% bootstrap CI error bars."""
    setup_mpl()
    fig = plt.figure(figsize=(7.6, 5.4))
    # original axes box was ~0.82 x 0.73 of the figure; one third of that:
    ax1 = fig.add_axes([0.13, 0.42, 0.273, 0.243])
    color = NEURON_COLOR["12254"]
    ci = bstats.set_index(["r_neuron", "threshold"])
    for r, ls, lbl in (("12254", "-", "12254 (5th-LNv): solid line"),
                       ("11901", "--", "11901 (LNd_CRY+_ITP+): dashed line")):
        x = comb_all[comb_all.r_neuron == r].sort_values("threshold")
        thr = x.threshold.to_numpy(float)
        y = x.combined_bits.to_numpy(float)
        lo = np.array([ci.loc[(r, t), "ci95_lo"] for t in thr])
        hi = np.array([ci.loc[(r, t), "ci95_hi"] for t in thr])
        ax1.errorbar(thr, y, yerr=np.vstack([y - lo, hi - y]), fmt="none",
                     ecolor=color, elinewidth=1.0, capsize=2.5, alpha=0.9,
                     zorder=1)
        ax1.plot(thr, y, ls=ls, lw=2.0, color=color, label=lbl, zorder=2)
    ax1.axhline(0, color="#222222", lw=0.9)
    ax1.axvline(PRIMARY, color="#bbbbbb", ls=":", lw=0.9)
    ax1.set_xlabel("edge threshold (synapses)", fontsize=9)
    ax1.set_ylabel("log-likelihood ratio", fontsize=9)
    ax1.set_xticks(THRESHOLDS)
    rnb = bstats[bstats.r_neuron.isin(RN)]
    ymin = min(float(rnb.ci95_lo.min()), -0.8)
    ymax = max(float(rnb.ci95_hi.max()), 0.4)
    ax1.set_ylim(ymin - 0.04, ymax + 0.04)
    ax1.set_yticks(np.round(np.arange(np.floor(ymin / 0.2) * 0.2,
                                      ymax + 0.001, 0.2), 1))
    ax1.set_title("Combined in+out LLR vs synapse threshold",
                  fontsize=10, loc="left", pad=8)
    trans = blended_transform_factory(ax1.transAxes, ax1.transData)
    ax1.text(0.99, 0.05, "+ 5th-LNv", transform=trans, ha="right", va="bottom",
             fontsize=7.6, color="#777777")
    ax1.text(0.99, -0.07, "- LNd_CRY+_ITP+", transform=trans, ha="right",
             va="top", fontsize=7.6, color="#777777")
    ax1.legend(fontsize=8, frameon=False, loc="upper center",
               bbox_to_anchor=(0.5, -0.42), handlelength=2.6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(labelsize=8, length=2.5)
    fig.suptitle("R-side 5thsLNv_LNd6 on ALL partners (male-cns:v1.0, >=3 primary)",
                 fontsize=11, y=0.97)
    fig.text(0.5, 0.05, "LLR = sum_t share_r(t) * log2((p_t+eps)/(q_t+eps)); "
             "p = share of 13531 (5th-LNv), q = share of 14633 (LNd_CRY+_ITP+); "
             "templates = the two L anchors only; error bars: 95% CI, "
             f"multinomial synapse bootstrap (B={B_BOOT}, seed={SEED})",
             ha="center", fontsize=7.4, color="#444444")
    fig.savefig(png, format="png", dpi=300, facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(svg, format="svg", facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return {"png_bytes": png.stat().st_size, "svg_bytes": svg.stat().st_size}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"[244] {DATASET}; full partners (no top-k); primary >={PRIMARY}; eps={EPS}")
    load_curation()
    meta = load_meta()
    for i in IDS:
        row = meta.loc[i]
        side = "R" if i in RN else "L"
        if row["type"] != "5thsLNv_LNd6" or str(row["somaSide"]) != side:
            fail(f"{i}: type/side mismatch")
    edges = load_edges()
    for name, selfc, partc in DIRECTIONS:
        x = edges[name]
        if len(x[(x[selfc].isin(IDS)) & (x.bodyId_pre == x.bodyId_post)]):
            fail(f"{name}: autapse among the four")

    profiles, untyped = {}, {}
    for name, selfc, partc in DIRECTIONS:
        profiles[name], untyped[name] = {}, {}
        for thr in THRESHOLDS:
            t, u = typed_profile(edges[name], selfc, partc, meta, thr)
            profiles[name][thr] = t
            untyped[name][thr] = u
    for name in profiles:
        if len(profiles[name][PRIMARY]) < 20:
            fail(f"{name}: <20 partner types at primary")

    # scores across thresholds + combined
    srows = []
    for name in profiles:
        for thr in THRESHOLDS:
            P = proportions(profiles[name][thr])
            for r in RN:
                s, _ = llr(P, r)
                srows.append({"direction": name, "threshold": thr, "r_neuron": r,
                              "llr_bits": s, "assigned_by_sign":
                              "5th-LNv" if s > 0 else "LNd_CRY+_ITP+"})
    scores = pd.DataFrame(srows)
    comb_all = (scores.groupby(["threshold", "r_neuron"]).llr_bits.sum()
                .rename("combined_bits").reset_index())
    comb_all["assigned_by_sign"] = np.where(comb_all.combined_bits > 0, "5th-LNv",
                                           "LNd_CRY+_ITP+")
    comb_all["LNd_favoring_bits"] = -comb_all.combined_bits
    comb_all.to_csv(OUT / "llr_combined.csv", index=False)
    for _, r in comb_all.iterrows():
        if r.assigned_by_sign != ASSIGNED[r.r_neuron]:
            fail(f"combined sign at thr {r.threshold} for {r.r_neuron} != curation")
    comb = comb_all[comb_all.threshold == PRIMARY].reset_index(drop=True)
    scores.to_csv(OUT / "llr_scores.csv", index=False)

    boot = synapse_bootstrap(profiles)
    obs_by_thr = {thr: dict(zip(comb_all[comb_all.threshold == thr].r_neuron,
                                comb_all[comb_all.threshold == thr].combined_bits))
                  for thr in THRESHOLDS}
    bstats = bootstrap_stats(obs_by_thr, boot)
    bstats.to_csv(OUT / "llr_bootstrap.csv", index=False)
    perm = permutation_null(profiles)
    perm.to_csv(OUT / "llr_permutation.csv", index=False)
    for _, r in bstats[bstats.r_neuron.isin(RN)].iterrows():
        if not (r.ci95_lo <= r.llr_obs <= r.ci95_hi):
            fail(f"bootstrap CI does not bracket the observed score at thr {r.threshold}")
        if not 0.0 <= r.p_wrong_sign <= 1.0:
            fail("p_wrong_sign out of range")
    if not ((perm.p_two_sided >= 0) & (perm.p_two_sided <= 1)).all():
        fail("permutation p out of range")
    print("[244] bootstrap B=%d seed=%d; permutation B=%d"
          % (B_BOOT, SEED, B_PERM))

    # primary-threshold assignment gate: bijection equal to curation
    prim = scores[scores.threshold == PRIMARY]
    assign = {}
    for name in profiles:
        for r in RN:
            s = float(prim[(prim.direction == name) & (prim.r_neuron == r)].llr_bits.iloc[0])
            assign[(name, r)] = "5th-LNv" if s > 0 else "LNd_CRY+_ITP+"
    for r in RN:
        if assign[("out", r)] != ASSIGNED[r] or assign[("in", r)] != ASSIGNED[r]:
            fail(f"primary sign assignment for {r} != curation: {assign}")
    if {assign[("out", r)] for r in RN} != set(ASSIGNED.values()):
        fail("out assignment is not a bijection over the two types")

    # per-type contributions at primary (out+in)
    crows = []
    for name in profiles:
        P = proportions(profiles[name][PRIMARY])
        p = P[ANCHOR["5th-LNv"]].to_numpy(float)
        q = P[ANCHOR["LNd_CRY+_ITP+"]].to_numpy(float)
        lr = np.log2((p + EPS) / (q + EPS))
        for i, t in enumerate(P.index):
            crows.append({"direction": name, "partner_type": t,
                          "share_13531": p[i], "share_14633": q[i],
                          "log2_ratio": lr[i],
                          "c_12254": float(P["12254"].to_numpy()[i] * lr[i]),
                          "c_11901": float(P["11901"].to_numpy()[i] * lr[i])})
    contrib_long = pd.DataFrame(crows)
    contrib = (contrib_long.groupby("partner_type")[["c_12254", "c_11901"]]
               .sum().reset_index())
    contrib["abs_sum"] = contrib.c_12254.abs() + contrib.c_11901.abs()
    lr_mean = contrib_long.groupby("partner_type").log2_ratio.mean()
    contrib["log2_ratio"] = contrib.partner_type.map(lr_mean)
    contrib = contrib.sort_values(["abs_sum", "partner_type"],
                                  ascending=[False, True]).reset_index(drop=True)
    contrib_long.to_csv(OUT / "llr_contributions.csv", index=False)

    # robustness: jackknife + eps at primary
    rrows = []
    for name in profiles:
        t = profiles[name][PRIMARY]
        P = proportions(t)
        for r in RN:
            base, lr = llr(P, r)
            keep = 0
            n = 0
            margins = []
            for i in range(len(P)):
                Pv = P.drop(P.index[i])
                s, _ = llr(Pv, r)
                n += 1
                margins.append(s)
                if (s > 0) == (base > 0):
                    keep += 1
            for eps in EPS_SENS:
                s, _ = llr(P, r, eps)
                rrows.append({"direction": name, "r_neuron": r, "kind": "eps",
                              "value": eps, "llr_bits": s,
                              "sign_keeps": (s > 0) == (base > 0)})
            rrows.append({"direction": name, "r_neuron": r, "kind": "jackknife",
                          "value": np.nan, "llr_bits": base,
                          "sign_keeps": keep / n,
                          "jackknife_min": min(margins), "jackknife_max": max(margins)})
    rob = pd.DataFrame(rrows)
    rob.to_csv(OUT / "llr_robustness.csv", index=False)

    # baseline full-profile cosine margin
    brows = []
    for name in profiles:
        P = proportions(profiles[name][PRIMARY])
        for r in RN:
            rv = P[r].to_numpy(float)
            cp = cos(rv, P[ANCHOR["5th-LNv"]].to_numpy(float))
            cq = cos(rv, P[ANCHOR["LNd_CRY+_ITP+"]].to_numpy(float))
            brows.append({"direction": name, "r_neuron": r, "cos_5th": cp,
                          "cos_LNd": cq, "margin": cp - cq})
    pd.DataFrame(brows).to_csv(OUT / "baseline_cosine.csv", index=False)

    png, svg = OUT / "llr_separation.png", OUT / "llr_separation.svg"
    gate = draw(comb_all, bstats, png, svg)
    if png.stat().st_size < 15_000 or svg.stat().st_size < 5_000:
        fail("figure under size floor")

    write_readme(scores, comb, contrib, rob, bstats, perm, untyped, gate)
    record = be.new_record("type_mapper-5thslnv-lnd6-full-partner-llr")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    outputs = [p.name for p in sorted(OUT.iterdir()) if p.is_file()]
    manifest = {
        "script": "analysis/244_5thslnv_lnd6_full_partner_llr.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "dataset": DATASET, "ids": list(IDS), "assignment": ASSIGNED,
        "anchors": ANCHOR, "primary_threshold": PRIMARY, "eps": EPS,
        "method": "LLR(r)=sum_t share_r(t)*log2((p_t+eps)/(q_t+eps)); p/q from L anchors",
        "n_partner_types_primary": {n: len(profiles[n][PRIMARY]) for n in profiles},
        "untyped_primary": {n: untyped[n][PRIMARY] for n in profiles},
        "scores_primary": prim.to_dict(orient="records"),
        "combined": comb.to_dict(orient="records"),
        "robustness": rob.to_dict(orient="records"),
        "bootstrap": {"model": "multinomial synapse resampling, anchors "
                               "resampled once per replicate (coupled)",
                      "B": B_BOOT, "seed": SEED,
                      "primary": bstats[bstats.threshold == PRIMARY].to_dict(
                          orient="records")},
        "permutation": {"model": "anchor log-ratio permuted across partner "
                                 "types; two-sided on |LLR|",
                        "B": B_PERM, "seed": SEED + 1,
                        "primary": perm[perm.threshold == PRIMARY].to_dict(
                            orient="records")},
        "figure": gate,
        "outputs": {n: str((OUT / n).relative_to(be.PROJECT)) for n in outputs},
        "digests": {n: sha256(OUT / n) for n in outputs},
        "same_folder_previous_run": prior,
        "gates": ["curation/type/side agree; cache unique+positive; no autapses",
                  ">=20 partner types per direction at primary",
                  "primary LLR sign assignment is a bijection equal to curation",
                  "combined sign equals the curation at every threshold",
                  "bootstrap/permutation p-values in [0,1]; CI brackets the "
                  "observed combined score",
                  "figure size floors"],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    write_record(record, scores, comb, rob, bstats, perm)
    print(f"[244] wrote {OUT.relative_to(be.PROJECT)} and {record.name}")
    print(prim[["direction", "r_neuron", "llr_bits", "assigned_by_sign"]].to_string(index=False))
    print(comb.to_string(index=False))
    return 0


def write_readme(scores, comb, contrib, rob, bstats, perm, untyped, gate):
    prim = scores[scores.threshold == PRIMARY]
    rows = []
    for _, r in prim.iterrows():
        rows.append(f"| {r.direction} | {r.r_neuron} | {r.llr_bits:+.4f} | {r.assigned_by_sign} |")
    jk = rob[rob.kind == "jackknife"]
    jrows = [f"| {r.direction} | {r.r_neuron} | {r.sign_keeps:.2f} | "
             f"[{r.jackknife_min:+.3f}, {r.jackknife_max:+.3f}] |"
             for _, r in jk.iterrows()]
    top = contrib.head(10)
    trows = [f"| {r.partner_type} | {r.log2_ratio:+.2f} | {r.c_12254:+.3f} | {r.c_11901:+.3f} |"
             for _, r in top.iterrows()]
    sig = bstats[bstats.threshold == PRIMARY]
    srows = []
    for _, r in sig.iterrows():
        srows.append(f"| {r.r_neuron} | {r.llr_obs:+.3f} | "
                     f"[{r.ci95_lo:+.3f}, {r.ci95_hi:+.3f}] | "
                     f"{r.p_wrong_sign:.4f} |")
    pm = perm[perm.threshold == PRIMARY]
    prows = [f"| {r.r_neuron} | {r.scope} | {r.llr_obs:+.3f} | {r.p_two_sided:.4f} |"
             for _, r in pm.iterrows()]
    lines = [
        "# Separating the R-side `5thsLNv_LNd6` pair on ALL partners (LLR)",
        "",
        "**Why not top-25.** The UI lane / original pairing truncate profiles to "
        "top_k=25 partner bodyIds; the differential residual then has only a few "
        "types (243). Here every edge >= threshold is aggregated by partner type "
        f"(no top-k): at >=3, {len(contrib)} union types carry evidence.",
        "",
        "**Method.** LLR(r) = sum_t share_r(t) * log2((p_t+eps)/(q_t+eps)), "
        "p=share(13531)=5th-LNv template, q=share(14633)=LNd template, eps=1e-3. "
        "Generic partners (p~q) contribute ~0 automatically; only differential "
        "partners drive the sign. + = 5th-LNv, - = LNd. Templates use only the L "
        "anchors (non-circular). Equivalent to KL(r||q)-KL(r||p).",
        "",
        "## Primary (>=3) scores",
        "",
        "| direction | R neuron | LLR (bits) | assigned |",
        "|---|---|---:|---|",
        *rows,
        "",
        "Combined (out+in): "
        + "; ".join(f"{r.r_neuron} {r.combined_bits:+.3f} -> {r.assigned_by_sign}"
                    for _, r in comb.iterrows()) + ".",
        "",
        "## Leave-one-type-out jackknife (sign stability)",
        "",
        "| direction | R neuron | fraction keeping sign | score range |",
        "|---|---|---:|---|",
        *jrows,
        "",
        "## Is the separation significant? (>=3)",
        "",
        "There is one neuron per (side x type) cell, so no across-neuron test "
        "exists; the question posed is whether **counting noise in the synapses "
        "could flip the assignment**. (a) Multinomial synapse bootstrap: each "
        f"neuron's synapses resampled over its partner types (B={B_BOOT}, "
        f"seed={SEED}); the two L anchors are resampled once per replicate and "
        "shared, so template noise couples correctly into the difference. "
        "(b) Permutation cross-check: the anchor log-ratio is permuted across "
        f"partner types (B={B_PERM}); two-sided p on |LLR|.",
        "",
        "| quantity | LLR (bits) | 95% CI | P(wrong sign) |",
        "|---|---:|---|---:|",
        *srows,
        "",
        "Permutation cross-check (>=3):",
        "",
        "| R neuron | scope | LLR | p (two-sided) |",
        "|---|---|---:|---:|",
        *prows,
        "",
        "## Top partner-type drivers (out+in contribution)",
        "",
        "| type | log2(5th/LNd) | contrib 12254 | contrib 11901 |",
        "|---|---:|---:|---:|",
        *trows,
        "",
        "## Figure",
        "",
        "![LLR separation](llr_separation.png)",
        "",
        "Full-size figure with the AXES box alone at 1/3 linear scale: the "
        "combined in+out LLR vs synapse threshold with **95% bootstrap CI "
        "error bars**; y-axis reads `log-likelihood ratio`, with '+ 5th-LNv' "
        "above and '- LNd_CRY+_ITP+' below the zero line. Lines only — 12254 "
        "solid, 11901 dashed, one colour, no markers; the legend names the "
        "line style. PPT-safe SVG beside the PNG.",
        "",
        "## Files",
        "- llr_scores.csv (per direction, all thresholds), llr_combined.csv "
        "(combined per threshold, plus LNd_favoring_bits = -combined), "
        "llr_bootstrap.csv (CIs + P(wrong sign) per threshold, incl. the "
        "12254-11901 difference), llr_permutation.csv (permutation p-values), "
        "llr_contributions.csv (per type per direction), llr_robustness.csv "
        "(jackknife + eps), baseline_cosine.csv.",
        "",
        "## Caveats",
        "- Partner types are the native MCNS type column; untyped partners dropped "
        f"({untyped['out'][PRIMARY]['untyped_rows']} out / {untyped['in'][PRIMARY]['untyped_rows']} in "
        "rows at >=3).",
        "- Headline = combined in+out LLR: per-direction bit scores add as "
        "log-evidence (each scored on its own partner set; this is NOT pooling "
        "the partner vectors). The combined sign equals the curation at EVERY "
        "threshold 1-10 (llr_combined.csv), even where a single direction flips "
        "(12254-out at 4; 11901-in at 1, 10). Per-direction, 12254-inputs and "
        "11901-outputs are sign-invariant; the complementary cells hold at >=3. "
        ">=3 (the article floor) is primary.",
        "- Connectivity only; the L-anchor morphology premise is the visual review.",
        "",
        f"Reproduce: python analysis/244_5thslnv_lnd6_full_partner_llr.py "
        f"(DROCAT {be.provenance()['drocat_sha'][:8]}, dirty={be.provenance()['drocat_dirty']}).",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_record(record, scores, comb, rob, bstats, perm):
    prim = scores[scores.threshold == PRIMARY]
    rows = [f"| {r.direction} | {r.r_neuron} | {r.llr_bits:+.4f} | {r.assigned_by_sign} |"
            for _, r in prim.iterrows()]
    jk = rob[rob.kind == "jackknife"]
    text = f"""# 2026-11-10 — `244`: R-side `5thsLNv_LNd6` separated on ALL partners (LLR)

**Question.** Separate the two R neurons (12254, 11901) by connectivity, gracefully,
using ALL partners rather than the UI's top-25 truncation (user, 2026-11-10).

**Method.** Full partner-type profiles from the male-cns cache (no top-k). Each R
neuron scored by LLR = sum_t share_r(t)*log2((p_t+eps)/(q_t+eps)) against the two
L-anchor templates (13531=5th-LNv, 14633=LNd); generic partners contribute ~0, so
no arbitrary strip is needed. + = 5th-LNv, - = LNd. Non-circular (L templates only).

**Primary (>=3).**

| direction | R | LLR bits | assigned |
|---|---|---:|---|
{chr(10).join(rows)}

Combined: """ + "; ".join(f"{r.r_neuron} {r.combined_bits:+.3f}" for _, r in comb.iterrows()) + f""".

Both directions assign 12254->5th-LNv and 11901->LNd at >=3, a bijection equal to
the curation. This resolves the input-side 11901 near-tie that plain cosine left
(margin ~0); the LLR uses the long tail of weak differential partners.

**Robustness.** The headline is the COMBINED in+out LLR (per-direction bit scores
add as log-evidence; each direction is scored on its own partner set, so this is
not pooling partner vectors). The combined sign equals the curation at every
threshold 1-10 (llr_combined.csv), even where a single direction flips
(12254-out at 4; 11901-in at 1, 10). Per-direction, 12254-inputs and 11901-outputs
are sign-invariant; the complementary cells hold at >=3. Leave-one-type-out
jackknife at >=3 keeps the sign 100% (in-12254, out-11901), 98.4% (out-12254) and
92.2% (in-11901); eps=1e-2 flips in-11901. Details in llr_robustness.csv,
llr_scores.csv, llr_combined.csv.

**Significance (>=3).** One neuron per (side x type) cell means no across-neuron
test exists; the posed question is whether counting noise could flip the
assignment. Multinomial synapse bootstrap (B={B_BOOT}, seed={SEED}; anchors
resampled once per replicate, coupled):
""" + "; ".join(
    f"{r.r_neuron} {r.llr_obs:+.3f} [{r.ci95_lo:+.3f}, {r.ci95_hi:+.3f}] "
    f"P(wrong sign)={r.p_wrong_sign:.4f}"
    for _, r in bstats[bstats.threshold == PRIMARY].iterrows()) + f""".
Permutation cross-check (anchor log-ratio permuted across partner types, B={B_PERM},
two-sided): """ + "; ".join(
    f"{r.r_neuron}/{r.scope} p={r.p_two_sided:.4f}"
    for _, r in perm[(perm.threshold == PRIMARY)
                     & (perm.scope == "combined")].iterrows()) + """.
Full tables: llr_bootstrap.csv, llr_permutation.csv. Caveats: synapses within a
connection are clumped (multinomial is anti-conservative); partner-type support is
held fixed (bootstrap cannot invent unobserved partners).

**Decisions.** Read-only; no curation/deck/table edited. The settlement stands;
this is the graceful full-partner connectivity confirmation the user asked for.

**Files.** analysis/244_...; data/profiling_and_comparison/figures/
5thslnv_lnd6_full_partner_llr/ (scores, combined, bootstrap, permutation,
contributions, robustness, baseline cosine, error-bar figure, README);
this record + provenance + manifest.
"""
    (record / "record.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())