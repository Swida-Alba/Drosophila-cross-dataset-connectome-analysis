#!/usr/bin/env python
"""58 — which settled clock types are NOT more similar to their own kind than
to other types? A per-type label-permutation test over `54`'s and `55`'s
per-neuron similarity matrices.

Question
    Every matrix in `data/profiling_and_comparison/` is read as a ranking
    ("label X is the most similar pair"), but a settled label is only a
    biological group if its own members sit closer to each other than they
    sit to members of other labels. For each of the 21 settled clock types,
    in each volume and under each similarity definition: is the WITHIN-type
    neuron-neuron similarity significantly higher than the BETWEEN-type
    similarity of that same type — and which types fail?

How
    The scored primitive is always the per-neuron matrix, never the label
    matrix: a label matrix's own diagonal is a group profile against itself,
    measured 1.0 on every one of `54`'s 45 label matrices, so it cannot
    state an intra-type figure at all. Per (volume, metric x direction)
    matrix M (N x N, axes = that volume's settled members), diagonal
    excluded and only the upper triangle read:
      within_t  = mean of M_ij over pairs with BOTH endpoints labelled t
      between_t = mean over pairs with EXACTLY ONE endpoint in t
      outside_t = mean over pairs with NEITHER endpoint in t (published for
                  transparency; the three classes partition all N(N-1)/2
                  pairs, gated per type)
      delta_t   = within_t - between_t  (the tested statistic)
    The null is a LABEL PERMUTATION: block sizes stay fixed and the labels
    are re-dealt to the neurons, so the null says "the settled label carries
    no information about similarity" while the type sizes — which drive the
    variance of a block mean — do not. One-sided
    p = (1 + #{delta_perm >= delta_obs}) / (P + 1), published beside its
    floor 1/(P+1). Two-sample Mann-Whitney is NOT used for significance: the
    within- and between-pairs of one type share neurons, so its independence
    assumption fails on this data by construction. U is still read as the
    effect-size engine — AUC = P(a within pair beats a between pair) — and
    its nominal p is kept in its own column, labelled nominal.
    Multiple comparisons are corrected per DECLARED family: the 21 types of
    one (lane, volume, metric x direction) cell, Benjamini-Hochberg. The 15
    connectivity cells of a volume are 15 views of the same neurons, not 15
    independent tests, so nothing is stacked across them; each type carries
    its consistency count (cohesive cells of 15) and only the primary
    cell carries the verdict. Primary cells: connectivity
    `jaccard_overall` (the metric `54` gates on) and morphology `vector_v2`.

    THREE LANES, so every similarity definition the generation publishes is
    asked. `connectivity` — 15 metric x direction cells per volume (all five
    metrics DROCAT's `profile_comparator.py:11895` lists, in all three
    directions). `morphology` — one cell per volume PER METHOD PRESENT:
    `vector_v2` always and `nblast` once `55 --method both` has run it; since
    the 2026-10-18 alignment, ONE suite folder holds every volume's
    `intra_dataset/<VOL>/` and the `cross_dataset/` half, and a `both` run
    writes both method matrices inside each intra folder. `morphology_cross`
    — the six ordered pairs of the cross half, a rectangular |source| x
    |target| matrix scored in the target's render space, whose null re-deals
    the TARGET labels (there is no self-pair to exclude: these three volumes
    share no numeric bodyId, measured).
    The one metric space this census cannot reach is `54`'s cross-dataset
    connectivity overview — the backend defines bodyId matrices intra-dataset
    only, so that folder holds no per-neuron cross connectivity matrix to test.

Inputs
    Newest run folder of each producer pattern under
    `data/profiling_and_comparison/` (every one is printed, with how many
    candidates were found):
        `profiling_*` ->
            `intra_dataset/<ds>/results/bodyid_similarity_{metric}_{direction}.csv`
            (N x N, the per-neuron scores) +
            `type_avg_bodyid_similarity_{metric}_{direction}.csv`
            (DROCAT's own label folding, read as the cross-check gate) +
            `profiles/<ds>/individual/*.json` (which members have no profile)
        `morphology_comparison_MCNS_FAFB_BANCv888_*` (the one suite folder) ->
            `intra_dataset/<VOL>/bodyid_level/bodyid_similarity_{method}.csv`
            (N x N, one per method present) and
            `cross_dataset/<SRC>_to_<TGT>/results/morph_bodyid_matrix.csv`
    The connectivity folder is chosen by CONTENT, not by folder order:
    `54 --lane tier0` writes the same `profiling_*` prefix, and `54`'s own
    cross-lane witness measured 38,202 of 60,025 male-CNS per-neuron cells
    differing between the two lanes (top-`k` churn at the
    `min_synapse_threshold` tie), while the label level is identical. A
    per-neuron statistic must therefore know which lane it read, so the
    newest folder whose `parameters.json` states the custom article lane is
    used and every skipped folder is named with its reason.
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`
        (`53`), re-gated through `54.gate_label_map()` — one gate, three
        consumers, no forked vocabulary.

Outputs
    `data/profiling_and_comparison/similarity_statistics/tables/similarity_per_cell_per_type.csv`
        — the full census: one row per (lane, volume, cell, type)
    `data/profiling_and_comparison/similarity_statistics/tables/not_cohesive_types.csv` —
        the answer: every (cell, type) that is not cohesive, smallest margin first
    `data/profiling_and_comparison/similarity_statistics/tables/summary_by_type.csv` — one row
        per (type, volume): the primary verdicts, the cohesive-cell count per
        lane, and the names of the cells that failed
    `data/profiling_and_comparison/similarity_statistics/tables/{summary_cross_by_label.csv,
        metric_audit.csv, comparator_swap_by_cell.csv}` — the cross-dataset roll-up,
        the realized distribution of every metric tested (the evidence behind the
        two-statistic design), and what survives swapping the comparator
    `records/<date>_<producer>-intra-vs-inter-similarity-<stamp>/{
        statistics_manifest.json, provenance.json}`

Gates — refuse rather than publish
    `54`'s label-map gate; the discovered folders and their candidate counts
    printed, and every skipped `profiling_*` named with the reason it is not
    the article lane (a folder with no custom-lane parameters.json is never
    read silently); every matrix symmetric to 1e-12 with row axes == column axes;
    every axis a settled member and every settled member an axis, except a
    member the generation itself reports as profile-less (read from the run
    folder, never assumed); no type below 2 axes (a type tested on zero
    within-pairs would read as "not cohesive" for a mechanical reason);
    within + between + outside pairs == N(N-1)/2 and outside == (N-n)(N-n-1)/2
    per type; the vectorised between-sum reproduced by a direct gather;
    **this script's within-type mean equals DROCAT's
    `type_avg_bodyid_similarity_*` diagonal to 1e-12 on every jaccard /
    weighted_jaccard / cosine / rank_corr_union cell (36 of 45)**, and on the
    9 `rank_corr` cells the backend's figure is gated as a BOUND instead — it
    must lie inside the observed within-block pair range — because
    `profile_comparator.py:12707` re-scores rank_corr pairs in list order
    rather than averaging the published symmetric cell, which is a
    DROCAT-side disagreement with its own matrix, measured and recorded here
    rather than hidden; each BH family holds exactly
    the 21 types; `--perm` refuses below 1000 so no cell can be published
    with a floor above its own alpha.

Usage: python analysis/58_intra_vs_inter_type_similarity.py
       [--stamp settled685] [--perm 20000] [--seed 20261013] [--alpha 0.05]
       [--lane connectivity,morphology,morphology_cross,all]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control, mannwhitneyu, rankdata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: the settled populations, the 21 labels, the member-set gate, the run
#: folder naming and the method label are `54`'s and `55`'s — this script
#: reads their outputs and their vocabulary, it does not redefine either.
p54 = _load("cmp54_for58", "54_connectivity_clock_comparison.py")
p55 = _load("cmp55_for58", "55_morphology_clock_comparison.py")

DELIVERABLE = p55.OUT_DIR
METRICS = ["cosine", "jaccard", "rank_corr", "rank_corr_union",
           "weighted_jaccard"]
DIRECTIONS = ["upstream", "downstream", "overall"]
#: the metrics whose `type_avg_bodyid_similarity_*` diagonal DROCAT folds
#: from the published per-neuron matrix — measured 1e-16 agreement.
#: `rank_corr` is the exception: `profile_comparator.py:12707` RE-SCORES each
#: within-type pair through `combined_score(a, b)` in `type_bodyids` list
#: order instead of averaging the published symmetric cell, and rank_corr is
#: the only direction-sensitive metric of the five, so its backend diagonal
#: disagrees with its own matrix (measured 2026-10-13: 12 of 21 male-CNS
#: types agree to 1e-16, the rest by up to 0.078, all in the big mixed
#: blocks). This script reads the published matrix, because that is the
#: primitive the deliverable ships; the disagreement is gated as a bound and
#: recorded, not waved through.
STRICT_FOLD_METRICS = ("jaccard", "weighted_jaccard", "cosine",
                       "rank_corr_union")
#: the cell whose verdict the article reads; `54` gates on jaccard overall.
PRIMARY_CONNECTIVITY = ("jaccard", "overall")
#: every morphology method the intra backends can write. `55` generated
#: vector_v2 first and the NBLAST pass (`--method nblast`) second, so a
#: consumer must discover the method per folder rather than take the newest
#: folder and assume it holds the method it wants.
MORPH_METHODS = [p55.METHOD, "nblast"]
#: the cross-dataset morphology space: |source| x |target| vectors scored in
#: the TARGET's render space, so the statistic is rectangular and there is no
#: self-pair to exclude (measured 2026-10-13: zero numeric bodyIds are shared
#: between any pair of these three volumes).
CROSS_PAIRS = [(a, b) for a in p54.DATASETS for b in p54.DATASETS if a != b]
#: the standalone home of this deliverable: tables, figures and the README that
#: explains them live in ONE folder, not split across data/ and figures/.
STATS_HOME = be.PROJECT / "data" / "profiling_and_comparison" / "similarity_statistics"
STATS_DIR = STATS_HOME / "tables"
LABELS = p54.CLOCK_TYPES


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def discover(pattern: str, what: str) -> Path:
    runs = sorted(DELIVERABLE.glob(pattern))
    if not runs:
        fail(f"no {what} run folder matches {pattern} under {DELIVERABLE} — "
             "the statistics read `54`/`55`'s per-neuron matrices and cannot "
             "run without them")
    print(f"[58] {what}: {runs[-1].name} (newest of {len(runs)} candidates)")
    return runs[-1]


def discover_connectivity() -> Path:
    """Newest `54` folder on the ARTICLE lane (the custom-group drive).

    `54 --lane tier0` writes the same `profiling_*` prefix, and the two lanes
    are one reading only at the label level: `54`'s tier-0 witness measured
    38,202 of 60,025 male-CNS per-neuron cells differing (top-k churn at the
    weight-3.0 tie). This statistic is computed on per-neuron matrices, so
    the lane is chosen from each folder's own `parameters.json`, never from
    the folder order.
    """
    runs = sorted(DELIVERABLE.glob("profiling_*"), reverse=True)
    if not runs:
        fail(f"no `54` connectivity run folder under {DELIVERABLE}")
    for run in runs:
        params = run / "parameters.json"
        if not params.is_file():
            print(f"[58] skip {run.name}: no parameters.json")
            continue
        p = json.loads(params.read_text(encoding="utf-8"))
        reasons = []
        if p.get("aggregation_level") != "custom":
            reasons.append(f"aggregation_level={p.get('aggregation_level')!r} "
                           "(the tier-0 lane)")
        if p.get("custom_mapping_file") != str(p54.LABEL_MAP):
            reasons.append("custom_mapping_file is not `53`'s map")
        if p.get("group_partners_by_mapping") is not True:
            reasons.append("partner grouping is off")
        if reasons:
            print(f"[58] skip {run.name}: {'; '.join(reasons)}")
            continue
        print(f"[58] `54` connectivity: {run.name} (custom article lane, "
              f"newest of {len(runs)} candidates)")
        return run
    fail(f"no `profiling_*` folder under {DELIVERABLE} is a custom-lane "
         f"`54` run — refusing to compute per-neuron statistics on the "
         "tier-0 lane, which is a different reading at this granularity")


def profile_less_members(conn_run: Path, ds: str, members: dict) -> set:
    """The members the generation itself reports as having no individual
    profile, read out of the run folder — the only members allowed to be
    missing from a connectivity matrix (`54` gates the same set)."""
    have = {p.name.split("_")[0].split(".")[0]
            for p in (conn_run / "profiles" / p54.SAFE[ds] / "individual")
            .glob("*.json")}
    want = {str(b) for ids in members[ds].values() for b in ids}
    return want - have


def discover_morph_suite() -> Path:
    """The newest `55` suite folder (intra per volume + cross, one folder)."""
    runs = sorted(DELIVERABLE.glob(p55.SUITE_PATTERN))
    if not runs:
        fail(f"no `55` suite folder ({p55.SUITE_PATTERN}) under {DELIVERABLE}")
    print(f"[58] morphology suite: {runs[-1].name} (newest of "
          f"{len(runs)} candidates)")
    return runs[-1]


def discover_morph_intra(suite_run: Path) -> dict:
    """(dataset, method) -> (intra folder, matrix).

    One suite folder holds every volume's intra half; a `both` run writes
    both method matrices inside the same `bodyid_level/`.
    """
    found = {}
    for ds in p54.DATASETS:
        run = suite_run / "intra_dataset" / p55.ABBREV[ds]
        if not run.is_dir():
            fail(f"suite folder has no intra run for {ds}: {run}")
        for method in MORPH_METHODS:
            src = run / "bodyid_level" / f"bodyid_similarity_{method}.csv"
            if src.is_file():
                found[(ds, method)] = (run, src)
                print(f"[58] morphology {method} ({ds}): {run.name}")
            else:
                print(f"[58] morphology {method} ({ds}): ABSENT — the suite "
                      f"folder carries no {method} matrix (run `55 --method "
                      f"{method}` or `both`)")
    return found


def discover_morph_cross(suite_run: Path) -> tuple[Path, list[tuple[str, tuple[str, str], Path]]]:
    """The suite's cross half and its six ordered-pair matrices."""
    run = suite_run / "cross_dataset"
    if not run.is_dir():
        fail(f"suite folder has no cross_dataset/ half: {run}")
    pairs = []
    for ds_src in p54.DATASETS:
        for ds_tgt in p54.DATASETS:
            if ds_src == ds_tgt:
                continue
            name = f"{p55.ABBREV[ds_src]}_to_{p55.ABBREV[ds_tgt]}"
            matrix = run / name / "results" / "morph_bodyid_matrix.csv"
            if not matrix.is_file():
                fail(f"cross pair {name} has no morph_bodyid_matrix.csv in "
                     f"{run.name}")
            pairs.append((name, (ds_src, ds_tgt), matrix))
    print(f"[58] cross-dataset morphology from {suite_run.name}, "
          f"{len(pairs)} ordered pairs")
    return run, pairs


def read_matrix(src: Path) -> pd.DataFrame:
    frame = pd.read_csv(src, index_col=0)
    if list(frame.index) != list(frame.columns):
        fail(f"{src.name}: row and column axes are not the same neurons")
    A = frame.to_numpy(dtype=float)
    if not np.isfinite(A).all():
        fail(f"{src.name}: {int((~np.isfinite(A)).sum())} non-finite cells")
    asym = float(np.abs(A - A.T).max())
    if asym > 1e-12:
        fail(f"{src.name}: matrix is not symmetric (max |M - M^T| = {asym:.3g})")
    return frame


def read_rect_matrix(src: Path) -> pd.DataFrame:
    """A cross-dataset matrix: |source| x |target|, no symmetry expected."""
    frame = pd.read_csv(src, index_col=0)
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        fail(f"{src.name}: non-finite cells")
    return frame


def cell_rows(lane, ds, metric, direction, frame, members, missing_ok,
              backend_avg, perm, seed, src):
    """Every statistic for one (volume, cell), one dict per settled type."""
    A = frame.to_numpy(dtype=float)
    n = A.shape[0]
    ids = [p54.bodyid_of(ix) for ix in frame.index]
    label_of = {int(b): lab for lab, bs in members[ds].items() for b in bs}
    for b in ids:
        if b not in label_of:
            fail(f"{src.name}: axis bodyId {b} is outside {ds}'s settled "
                 "population")
    gone = {b for b in label_of} - set(ids)
    if gone - {int(b) for b in missing_ok}:
        fail(f"{src.name}: members {sorted(gone - {int(b) for b in missing_ok})} "
             "have no axis and the generation reports no missing profile "
             "for them")
    inv = np.array([LABELS.index(label_of[b]) for b in ids], dtype=np.int64)
    counts = np.bincount(inv, minlength=len(LABELS)).astype(np.int64)
    if (counts < 2).any():
        fail(f"{src.name}: {LABELS[int(np.argmin(counts))]} holds "
             f"{int(counts.min())} axes — a type with fewer than 2 members "
             "has no within-pairs to test")

    r, c = np.triu_indices(n, 1)
    v = A[r, c]
    row_tot_all = A.sum(axis=1) - np.diag(A)
    same = inv[r] == inv[c]
    w_sum = np.bincount(inv[r], weights=v * same, minlength=len(LABELS))
    t_sum = np.bincount(inv, weights=row_tot_all, minlength=len(LABELS))
    b_sum = t_sum - 2 * w_sum
    total_sum = float(v.sum())
    o_sum = total_sum - w_sum - b_sum
    within_p = counts * (counts - 1) // 2
    between_p = counts * (n - counts)
    outside_p = n * (n - 1) // 2 - within_p - between_p

    # algebra gates, each against a direct computation rather than itself
    for i in range(len(LABELS)):
        if outside_p[i] != (n - counts[i]) * (n - counts[i] - 1) // 2:
            fail(f"{src.name}: {LABELS[i]} pair partition is off "
                 f"({within_p[i]} + {between_p[i]} + {outside_p[i]} != "
                 f"{n * (n - 1) // 2})")
        sel = inv == i
        direct_b = float(A[np.ix_(sel, ~sel)].sum())
        if abs(direct_b - b_sum[i]) > 1e-9:
            fail(f"{src.name}: {LABELS[i]} between-sum is "
                 f"{b_sum[i]:.10g} vectorised vs {direct_b:.10g} direct")
        direct_w = float(A[np.ix_(sel, sel)][np.triu_indices(counts[i], 1)].sum())
        if abs(direct_w - w_sum[i]) > 1e-9:
            fail(f"{src.name}: {LABELS[i]} within-sum is "
                 f"{w_sum[i]:.10g} vectorised vs {direct_w:.10g} direct")

    within_m = w_sum / within_p
    between_m = b_sum / between_p
    fold = None
    if backend_avg is not None:
        theirs = np.array([backend_avg.loc[l, l] for l in LABELS], dtype=float)
        diffs = np.abs(within_m - theirs)
        if metric in STRICT_FOLD_METRICS:
            if float(diffs.max()) > 1e-12:
                fail(f"{src.name}: this script's within-type mean disagrees "
                     f"with DROCAT's type_avg diagonal by {diffs.max():.3g} "
                     "on a metric the backend folds from this very matrix")
            fold = {"max_abs_diff": float(diffs.max()), "gate": "fold equality (1e-12)"}
        else:
            # rank_corr: the backend re-scores each within-type pair through
            # combined_score(a, b) in type_bodyids list order
            # (profile_comparator.py:12707) instead of averaging the published
            # symmetric cell, and rank_corr is the only direction-sensitive
            # metric — so its diagonal is a DIFFERENT number from this block's
            # own mean. Gated as a bound: it must still lie inside the
            # observed within-block pair range, i.e. be an averaging of the
            # same pairs and not another quantity.
            for i, lab in enumerate(LABELS):
                sel = inv == i
                vals = A[np.ix_(sel, sel)][np.triu_indices(int(counts[i]), 1)]
                if not (vals.min() - 1e-12 <= theirs[i] <= vals.max() + 1e-12):
                    fail(f"{src.name}: {lab} type_avg {theirs[i]:.6g} lies "
                         f"outside the observed within-block range "
                         f"[{vals.min():.6g}, {vals.max():.6g}] — that is not "
                         "a re-averaging of these pairs")
            fold = {"max_abs_diff": float(diffs.max()),
                    "worst_type": LABELS[int(diffs.argmax())],
                    "types_equal_to_1e-12": int((diffs <= 1e-12).sum()),
                    "gate": "bound to the within-block range (the backend "
                            "re-scores rank_corr pairs in list order)"}

    delta = within_m - between_m
    delta_out = within_m - o_sum / outside_p

    # ---- the scale-free co-primary statistic -------------------------------
    # The metrics do not share a distribution (measured, and published in
    # metric_audit.csv): the overlap family is zero-inflated on [0, 1] with
    # jaccard taking only ~200-670 distinct values over 30-60k pairs, while the
    # correlation family sits near its FLOOR (median ~ -0.86 of [-1, 1]) with
    # heavy ties. A permutation test is EXACT on any of them — it assumes
    # nothing about the shape — but the FUNCTION it tests is not equally
    # meaningful, and a delta of +0.2 on the saturated rank_corr scale is not
    # the size of effect a +0.2 on jaccard is. So each type is tested twice on
    # the SAME permutations: delta (the direct intra-vs-inter contrast, whose
    # scale is the metric's own) and `auc_pool`, the probability that a
    # within-type pair outranks a pair drawn from the whole matrix. Ranks are
    # uniform by construction, so auc_pool is comparable across metrics and
    # immune to skew, ties and floor-saturation. A type is called cohesive only
    # when BOTH pass its family.
    rank_all = rankdata(v)                     # 1..M over the off-diagonal pool
    m_pairs = float(len(v))
    sel_w = [(inv[r] == i) & (inv[c] == i) for i in range(len(LABELS))]
    mean_rank_obs = np.array([rank_all[w].mean() if w.any() else np.nan
                              for w in sel_w])
    auc_pool = (mean_rank_obs - 0.5) / m_pairs
    rng = np.random.default_rng(int(hashlib.sha256(
        f"{seed}|{lane}|{ds}|{metric}|{direction}".encode()).hexdigest()[:15],
        16))
    # the same permutation feeds BOTH comparators: `delta` against the pairs
    # with exactly one endpoint in the type, `delta_out` against the pairs with
    # NEITHER (the population baseline). Publishing the two together is what
    # lets a reader see that a small-block verdict depends on which cross-type
    # pairs were chosen as the contrast, without a separate probe.
    ge = np.zeros(len(LABELS), dtype=np.int64)
    ge_out = np.zeros(len(LABELS), dtype=np.int64)
    ge_auc = np.zeros(len(LABELS), dtype=np.int64)
    total_sum = float(v.sum())
    n_d, n_d2 = np.zeros(len(LABELS)), np.zeros(len(LABELS))
    for _ in range(perm):
        lp = inv[rng.permutation(n)]
        m = lp[r] == lp[c]
        pw = np.bincount(lp[r], weights=v * m, minlength=len(LABELS))
        pt = np.bincount(lp, weights=row_tot_all, minlength=len(LABELS))
        pb = pt - 2 * pw
        po = total_sum - pw - pb
        d = pw / within_p - pb / between_p
        ge += (d >= delta - 1e-15)
        ge_out += ((pw / within_p - po / outside_p) >= delta_out - 1e-15)
        pa = np.bincount(lp[r], weights=rank_all * m, minlength=len(LABELS))
        ge_auc += (pa / within_p >= mean_rank_obs - 1e-9)
        n_d += d
        n_d2 += d * d
    p_perm = (1 + ge) / (perm + 1)
    p_perm_out = (1 + ge_out) / (perm + 1)
    p_perm_auc = (1 + ge_auc) / (perm + 1)
    null_mean = n_d / perm
    null_sd = np.sqrt(np.maximum(n_d2 / perm - null_mean ** 2, 0.0))
    z_delta = np.where(null_sd > 0, (delta - null_mean) / null_sd, np.nan)

    rows = []
    for i, label in enumerate(LABELS):
        sel = inv == i
        w_vals = A[np.ix_(sel, sel)][np.triu_indices(counts[i], 1)]
        b_vals = A[np.ix_(sel, ~sel)].ravel()
        u = mannwhitneyu(w_vals, b_vals, alternative="two-sided").statistic
        mw = mannwhitneyu(w_vals, b_vals, alternative="greater")
        rows.append({
            "lane": lane, "dataset": ds, "metric": metric,
            "direction": direction, "settled_label": label,
            "n_members_on_axes": int(counts[i]),
            "n_target_members": int(counts[i]),
            "pairs_within": int(within_p[i]), "pairs_between": int(between_p[i]),
            "pairs_outside": int(outside_p[i]), "n_matrix_neurons": n,
            "within_mean": within_m[i], "between_mean": between_m[i],
            "outside_mean": o_sum[i] / outside_p[i], "delta": delta[i],
            "within_median": float(np.median(w_vals)),
            "between_median": float(np.median(b_vals)),
            "prevalence_within": float((w_vals != 0).mean()),
            "prevalence_between": float((b_vals != 0).mean()),
            "z_delta_in_null_sd": float(z_delta[i]),
            "auc_within_gt_between": float(u / (len(w_vals) * len(b_vals))),
            "auc_vs_whole_matrix": float(auc_pool[i]),
            "p_permutation": float(p_perm[i]),
            "p_permutation_auc": float(p_perm_auc[i]),
            "delta_vs_outside": delta_out[i],
            "p_permutation_vs_outside": float(p_perm_out[i]),
            "p_permutation_floor": 1.0 / (perm + 1),
            "p_mannwhitney_nominal": float(mw.pvalue),
            "source_matrix": str(src.relative_to(be.PROJECT)),
        })
    return rows, fold


def cross_cell_rows(pair_name, ds_src, ds_tgt, frame, members, perm, seed, src):
    """The rectangular lane: one volume's neurons scored in another's space.

    Rows are the source, columns the target, and the three pair classes of
    label *i* are (both endpoints labelled i), (exactly one) and (neither) —
    they partition all |src| x |tgt| cells, and no self-pair is excluded
    because the two axis sets are different populations (measured: these three
    volumes share no numeric bodyId). The permutation re-deals the TARGET
    labels, holding target block sizes, so the null reads "the label carried
    across datasets says nothing about shape similarity".
    """
    A = frame.to_numpy(dtype=float)
    n_rows, n_cols = A.shape
    if not np.isfinite(A).all():
        fail(f"{src.name}: {int((~np.isfinite(A)).sum())} non-finite cells")
    k = len(LABELS)
    lab_src = {int(b): l for l, bs in members[ds_src].items() for b in bs}
    lab_tgt = {int(b): l for l, bs in members[ds_tgt].items() for b in bs}
    for ax, table, side in ((frame.index, lab_src, "source"),
                            (frame.columns, lab_tgt, "target")):
        for ix in ax:
            if p54.bodyid_of(ix) not in table:
                fail(f"{src.name}: {side} axis {ix!r} is outside the settled "
                     f"population")
    lr = np.array([LABELS.index(lab_src[p54.bodyid_of(i)]) for i in frame.index])
    lc = np.array([LABELS.index(lab_tgt[p54.bodyid_of(i)]) for i in frame.columns])
    n_r = np.bincount(lr, minlength=k).astype(np.int64)
    n_c = np.bincount(lc, minlength=k).astype(np.int64)
    if (n_r < 1).any() or (n_c < 1).any():
        fail(f"{src.name}: a label has no source or no target member")

    flat = A.ravel()
    lr_rep = np.repeat(lr, n_cols)
    lc_tile = np.tile(lc, n_rows)
    row_tot = A.sum(axis=1)
    col_tot = A.sum(axis=0)
    same = lr_rep == lc_tile
    w_sum = np.bincount(lr_rep[same], weights=flat[same], minlength=k)
    t_sum = np.bincount(lr, weights=row_tot, minlength=k)
    c_sum = np.bincount(lc, weights=col_tot, minlength=k)
    within_p = n_r * n_c
    between_p = n_r * (n_cols - n_c) + (n_rows - n_r) * n_c
    outside_p = (n_rows - n_r) * (n_cols - n_c)
    b_sum = t_sum + c_sum - 2 * w_sum
    o_sum = flat.sum() - t_sum - c_sum + w_sum

    within_m = w_sum / within_p
    between_m = b_sum / between_p
    outside_m = o_sum / outside_p
    delta = within_m - between_m
    delta_out = within_m - outside_m
    rows = []
    for i, label in enumerate(LABELS):
        sel_r, sel_c = lr == i, lc == i
        direct_w = float(A[np.ix_(sel_r, sel_c)].sum())
        direct_b = (float(A[np.ix_(sel_r, ~sel_c)].sum())
                    + float(A[np.ix_(~sel_r, sel_c)].sum()))
        if abs(direct_w - w_sum[i]) > 1e-8 or abs(direct_b - b_sum[i]) > 1e-8:
            fail(f"{src.name}: {label} sums are vectorised "
                 f"{w_sum[i]:.10g}/{b_sum[i]:.10g} vs direct "
                 f"{direct_w:.10g}/{direct_b:.10g}")
        if within_p[i] + between_p[i] + outside_p[i] != n_rows * n_cols:
            fail(f"{src.name}: {label} pair classes do not partition the "
                 f"{n_rows}x{n_cols} cells")
        w_vals = A[np.ix_(sel_r, sel_c)].ravel()
        b_vals = np.concatenate([A[np.ix_(sel_r, ~sel_c)].ravel(),
                                 A[np.ix_(~sel_r, sel_c)].ravel()])
        u = mannwhitneyu(w_vals, b_vals, alternative="two-sided").statistic
        mw = mannwhitneyu(w_vals, b_vals, alternative="greater")
        rows.append({
            "lane": "morphology_cross", "dataset": f"{ds_src}->{ds_tgt}",
            "metric": p55.METHOD, "direction": "cross",
            "settled_label": label,
            "n_members_on_axes": int(n_r[i]), "n_target_members": int(n_c[i]),
            "pairs_within": int(within_p[i]), "pairs_between": int(between_p[i]),
            "pairs_outside": int(outside_p[i]),
            "n_matrix_neurons": n_rows,
            "within_mean": within_m[i], "between_mean": between_m[i],
            "outside_mean": outside_m[i], "delta": delta[i],
            "auc_within_gt_between": float(u / (len(w_vals) * len(b_vals))),
            "within_median": float(np.median(w_vals)),
            "between_median": float(np.median(b_vals)),
            "prevalence_within": float((w_vals != 0).mean()),
            "prevalence_between": float((b_vals != 0).mean()),
            "p_permutation": 0.0,      # filled by the permutation below
            "p_permutation_auc": 0.0,
            "z_delta_in_null_sd": 0.0,
            "auc_vs_whole_matrix": 0.0,
            "delta_vs_outside": delta_out[i],
            "p_permutation_vs_outside": 0.0,
            "p_permutation_floor": 1.0 / (perm + 1),
            "p_mannwhitney_nominal": float(mw.pvalue),
            "source_matrix": str(src.relative_to(be.PROJECT)),
        })

    rng = np.random.default_rng(int(hashlib.sha256(
        f"{seed}|morphology_cross|{pair_name}".encode()).hexdigest()[:15], 16))
        # the same scale-free co-primary as the square lane: the probability that a
    # same-label cross-volume cell outranks a cell drawn from the whole
    # |source| x |target| matrix (ranks over all cells, ties averaged)
    rank_all = rankdata(flat)
    m_cells = float(len(flat))
    sel_w = [(lr_rep == i) & (lc_tile == i) for i in range(k)]
    mean_rank_obs = np.array([rank_all[w].mean() if w.any() else np.nan
                              for w in sel_w])
    auc_pool = (mean_rank_obs - 0.5) / m_cells
    ge = np.zeros(k, dtype=np.int64)
    ge_out = np.zeros(k, dtype=np.int64)
    ge_auc = np.zeros(k, dtype=np.int64)
    n_d, n_d2 = np.zeros(k), np.zeros(k)
    grand = float(flat.sum())
    for _ in range(perm):
        lcp = lc[rng.permutation(n_cols)]
        m = lr_rep == np.tile(lcp, n_rows)
        pw = np.bincount(lr_rep[m], weights=flat[m], minlength=k)
        pc = np.bincount(lcp, weights=col_tot, minlength=k)
        pb = t_sum + pc - 2 * pw
        po = grand - t_sum - pc + pw
        d = pw / within_p - pb / between_p
        ge += (d >= delta - 1e-15)
        ge_out += ((pw / within_p - po / outside_p) >= delta_out - 1e-15)
        pa = np.bincount(lr_rep[m], weights=rank_all[m], minlength=k)
        ge_auc += (pa / within_p >= mean_rank_obs - 1e-9)
        n_d += d
        n_d2 += d * d
    p_perm = (1 + ge) / (perm + 1)
    p_perm_out = (1 + ge_out) / (perm + 1)
    p_perm_auc = (1 + ge_auc) / (perm + 1)
    null_sd = np.sqrt(np.maximum(n_d2 / perm - (n_d / perm) ** 2, 0.0))
    z_delta = np.where(null_sd > 0, (delta - n_d / perm) / null_sd, np.nan)
    for i, row in enumerate(rows):
        row["p_permutation"] = float(p_perm[i])
        row["p_permutation_auc"] = float(p_perm_auc[i])
        row["p_permutation_vs_outside"] = float(p_perm_out[i])
        row["z_delta_in_null_sd"] = float(z_delta[i])
        row["auc_vs_whole_matrix"] = float(auc_pool[i])
    return rows


def add_family_q(df: pd.DataFrame, alpha: float) -> pd.DataFrame:
    keys = ["lane", "dataset", "metric", "direction"]
    df = df.sort_values(keys + ["settled_label"]).reset_index(drop=True)
    q = np.full(len(df), np.nan)
    for _, grp in df.groupby(keys, sort=False):
        if len(grp) != len(LABELS):
            fail(f"BH family {grp.iloc[0][keys].tolist()} holds "
                 f"{len(grp)} types, expected {len(LABELS)}")
        raw = grp["p_permutation"].to_numpy(dtype=float)
        if np.isnan(raw).any():
            fail("a BH family carries a NaN p value")
        q[list(grp.index)] = false_discovery_control(raw, method="bh")
    df["q_bh_within_family"] = q
    qa = np.full(len(df), np.nan)
    for _, grp in df.groupby(keys, sort=False):
        qa[list(grp.index)] = false_discovery_control(
            grp["p_permutation_auc"].to_numpy(dtype=float), method="bh")
    df["q_bh_auc"] = qa
    # BOTH statistics must pass: delta is the direct intra-vs-inter contrast on
    # the metric's own scale, auc_vs_whole_matrix is the scale-free one. Where
    # they disagree the metric's distribution is doing the work, and the type is
    # not called cohesive.
    df["cohesive_after_bh"] = ((df["q_bh_within_family"] <= alpha)
                               & (df["q_bh_auc"] <= alpha) & (df["delta"] > 0))
    df["verdict"] = np.where(df["delta"] <= 0, "intra-not-above-inter",
                             np.where(df["cohesive_after_bh"], "cohesive",
                                      "not-significant"))
    # WHICH test the call turned on, so a reader can see the two statistics
    # disagree rather than being handed a compound label: `delta` is the direct
    # intra-vs-inter contrast on the metric's own scale, `auc` the scale-free
    # rank contrast against the whole matrix.
    df["failed_statistic"] = np.where(
        df["verdict"] == "cohesive", "",
        np.where((df["q_bh_within_family"] > alpha)
                 & (df["q_bh_auc"] > alpha), "both",
        np.where(df["q_bh_within_family"] > alpha, "delta", "auc")))
    return df


def metric_audit(df: pd.DataFrame) -> pd.DataFrame:
    """The realized distribution of every metric tested, so the reader can see
    WHY the primary statistic is paired with a rank-based one.

    The metrics do not share a range or a shape: the overlap family
    (jaccard / weighted_jaccard / cosine) is zero-inflated on [0, 1] with
    jaccard taking only a few hundred distinct values over tens of thousands of
    pairs, while the correlation family (rank_corr / rank_corr_union) sits near
    its floor with median around -0.86 on [-1, 1]. A permutation p is exact on
    any of them; a delta is not equally meaningful on any of them. This table is
    the measurement of that sentence.
    """
    keep = ["lane", "dataset", "metric", "direction", "n_matrix_neurons"]
    out = []
    for key, grp in df.groupby(keep, sort=False):
        w, b = grp["within_mean"].iloc[0], grp["between_mean"].iloc[0]
        out.append({
            "lane": key[0], "dataset": key[1], "metric": key[2],
            "direction": key[3], "n_neurons": key[4],
            "within_mean": round(float(w), 6), "between_mean": round(float(b), 6),
            "within_median": round(float(grp["within_median"].mean()), 6),
            "between_median": round(float(grp["between_median"].mean()), 6),
            "prevalence_within": round(float(grp["prevalence_within"].mean()), 4),
            "prevalence_between": round(float(grp["prevalence_between"].mean()), 4),
            "prevalence_contrast": round(float(grp["prevalence_within"].mean()
                                          - grp["prevalence_between"].mean()), 4),
            "delta": round(float(grp["delta"].mean()), 6),
            "auc_within_gt_between": round(float(grp["auc_within_gt_between"].mean()), 4),
            "cohesive": f"{int(grp['cohesive_after_bh'].sum())}/{len(grp)}",
        })
    return pd.DataFrame(out)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (type, volume): the primary verdicts plus the count of
    cells that failed. The 15 connectivity cells and the morphology methods of
    a volume are counted, never combined — they are views of one neuron set."""
    out = []
    morph_present = sorted(set(df[df["lane"] == "morphology"]["metric"]))
    for label in LABELS:
        for ds in p54.DATASETS:
            conn = df[(df["lane"] == "connectivity") & (df["dataset"] == ds)
                      & (df["settled_label"] == label)]
            row = {"settled_label": label, "dataset": ds}
            if len(conn):
                row["n_members_on_axes"] = int(conn["n_members_on_axes"].iloc[0])
            pc = conn[(conn["metric"] == PRIMARY_CONNECTIVITY[0])
                      & (conn["direction"] == PRIMARY_CONNECTIVITY[1])]
            if len(pc):
                row["conn_primary_delta"] = round(float(pc["delta"].iloc[0]), 6)
                row["conn_primary_q"] = float(pc["q_bh_within_family"].iloc[0])
                row["conn_primary_verdict"] = pc["verdict"].iloc[0]
            row["conn_cells"] = int(len(conn))
            row["conn_cells_cohesive"] = int(conn["cohesive_after_bh"].sum())
            row["conn_cells_failed"] = ";".join(
                f"{m} {d}" for m, d in
                conn.loc[~conn["cohesive_after_bh"], ["metric", "direction"]]
                .itertuples(index=False, name=None))
            row["conn_min_delta_cell"] = (
                f"{conn.loc[conn['delta'].idxmin(), 'metric']} "
                f"{conn.loc[conn['delta'].idxmin(), 'direction']}"
                if len(conn) else "")
            row["conn_min_delta"] = round(float(conn["delta"].min()), 6) if len(conn) else None
            row["conn_min_auc"] = round(float(conn["auc_within_gt_between"].min()), 4) if len(conn) else None
            for method in morph_present:
                mm = df[(df["lane"] == "morphology") & (df["dataset"] == ds)
                        & (df["metric"] == method) & (df["settled_label"] == label)]
                tag = method.replace("_", "")
                if len(mm):
                    row[f"morph_{tag}_delta"] = round(float(mm["delta"].iloc[0]), 6)
                    row[f"morph_{tag}_q"] = float(mm["q_bh_within_family"].iloc[0])
                    row[f"morph_{tag}_verdict"] = mm["verdict"].iloc[0]
                    row[f"morph_{tag}_auc"] = round(float(mm["auc_within_gt_between"].iloc[0]), 4)
                row[f"morph_{tag}_cells"] = int(len(mm))
                row[f"morph_{tag}_cells_cohesive"] = int(mm["cohesive_after_bh"].sum()) \
                    if len(mm) else 0
            morph_any = df[(df["lane"] == "morphology") & (df["dataset"] == ds)
                           & (df["settled_label"] == label)]
            row["morph_cells"] = int(len(morph_any))
            row["morph_cells_cohesive"] = int(morph_any["cohesive_after_bh"].sum())
            row["cells_total"] = row["conn_cells"] + row["morph_cells"]
            row["cells_cohesive"] = (row["conn_cells_cohesive"]
                                     + row["morph_cells_cohesive"])
            out.append(row)
    base = ["settled_label", "dataset", "n_members_on_axes",
            "conn_primary_delta", "conn_primary_q", "conn_primary_verdict",
            "conn_cells", "conn_cells_cohesive", "conn_cells_failed",
            "conn_min_delta_cell", "conn_min_delta", "conn_min_auc",
            "morph_cells", "morph_cells_cohesive", "cells_total",
            "cells_cohesive"]
    per_method = []
    for method in morph_present:
        tag = method.replace("_", "")
        per_method += [f"morph_{tag}_delta", f"morph_{tag}_q", f"morph_{tag}_auc",
                       f"morph_{tag}_verdict", f"morph_{tag}_cells",
                       f"morph_{tag}_cells_cohesive"]
    return pd.DataFrame(out)[base + per_method]


def summarize_cross(df: pd.DataFrame) -> pd.DataFrame:
    """One row per type in the cross-dataset space: each of the six ordered
    pairs scored, with the pairs that failed named."""
    cross = df[df["lane"] == "morphology_cross"]
    out = []
    for label in LABELS:
        rows = cross[cross["settled_label"] == label]
        if not len(rows):
            continue
        out.append({
            "settled_label": label,
            "pairs": int(len(rows)),
            "pairs_cohesive": int(rows["cohesive_after_bh"].sum()),
            "pairs_failed": ";".join(rows.loc[~rows["cohesive_after_bh"],
                                              "dataset"].tolist()),
            "min_delta": round(float(rows["delta"].min()), 6),
            "max_delta": round(float(rows["delta"].max()), 6),
            "median_delta": round(float(rows["delta"].median()), 6),
            "min_auc": round(float(rows["auc_within_gt_between"].min()), 4),
            "worst_pair": rows.loc[rows["delta"].idxmin(), "dataset"],
            "verdicts": ";".join(
                f"{d}={v}" for d, v in zip(rows["dataset"], rows["verdict"])),
        })
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="settled685",
                    help="citable name for this census (record)")
    ap.add_argument("--perm", type=int, default=20000,
                    help="label permutations per type per cell "
                         "(floor 1/(perm+1) is published with every p)")
    ap.add_argument("--seed", type=int, default=20261013)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--lane", default="all",
                    choices=["connectivity", "morphology",
                             "morphology_cross", "all"])
    args = ap.parse_args()
    if args.perm < 1000:
        fail(f"--perm {args.perm}: the p floor {1 / (args.perm + 1):.4f} is "
             f"coarser than any alpha worth quoting (floor must be <= "
             f"{args.alpha})")

    lanes = (["connectivity", "morphology", "morphology_cross"]
             if args.lane == "all" else [args.lane])
    print(f"[58] intra- vs inter-type similarity — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[58] perm={args.perm} (floor {1 / (args.perm + 1):.1e}) "
          f"seed={args.seed} alpha={args.alpha} lanes={lanes}; BH family = "
          f"the {len(LABELS)} types of one cell")

    _, members = p54.gate_label_map()

    conn_run = discover_connectivity() if "connectivity" in lanes else None
    suite_run = (discover_morph_suite()
                 if {"morphology", "morphology_cross"} & set(lanes) else None)
    morph_found = (discover_morph_intra(suite_run)
                   if "morphology" in lanes else {})
    cross_run, cross_pairs = (discover_morph_cross(suite_run)
                              if "morphology_cross" in lanes else (None, []))

    rows = []
    fold_facts = {}
    if "connectivity" in lanes:
        for ds in p54.DATASETS:
            res = conn_run / "intra_dataset" / p54.SAFE[ds] / "results"
            missing = profile_less_members(conn_run, ds, members)
            if missing:
                print(f"[58] {ds}: {len(missing)} member(s) with no "
                      f"profile, absent from every matrix: {sorted(missing)}")
            for metric in METRICS:
                for direction in DIRECTIONS:
                    src = res / f"bodyid_similarity_{metric}_{direction}.csv"
                    if not src.is_file():
                        fail(f"missing per-neuron matrix {src}")
                    avg = res / f"type_avg_bodyid_similarity_{metric}_{direction}.csv"
                    if not avg.is_file():
                        fail(f"missing DROCAT folding {avg}")
                    new_rows, fold = cell_rows(
                        "connectivity", ds, metric, direction,
                        read_matrix(src), members, missing,
                        pd.read_csv(avg, index_col=0), args.perm, args.seed, src)
                    rows.extend(new_rows)
                    fold_facts[f"connectivity|{ds}|{metric}|{direction}"] = fold
    for (ds, method), (run, src) in sorted(morph_found.items()):
        new_rows, fold = cell_rows(
            "morphology", ds, method, "intra", read_matrix(src), members,
            set(), None, args.perm, args.seed, src)
        rows.extend(new_rows)
        fold_facts[f"morphology|{ds}|{method}|intra"] = fold
    for name, (ds_src, ds_tgt), src in cross_pairs:
        rows.extend(cross_cell_rows(
            name, ds_src, ds_tgt, read_rect_matrix(src), members, args.perm,
            args.seed, src))

    df = add_family_q(pd.DataFrame(rows), args.alpha)

    for key, grp in df.groupby(["lane", "dataset", "metric", "direction"]):
        n = int(grp["n_matrix_neurons"].iloc[0])
        if grp["n_matrix_neurons"].nunique() != 1:
            fail(f"{key}: matrix sizes disagree within one cell")
        total = int(grp["n_members_on_axes"].sum())
        if total != n:
            fail(f"{'/'.join(map(str, key))}: the 21 per-type axis counts sum "
                 f"to {total}, the matrix holds {n} neurons")

    STATS_DIR.mkdir(parents=True, exist_ok=True)
    per_cell = STATS_DIR / "similarity_per_cell_per_type.csv"
    df.to_csv(per_cell, index=False)
    failing = df[~df["cohesive_after_bh"]].sort_values(
        ["delta", "q_bh_within_family"])
    fail_csv = STATS_DIR / "not_cohesive_types.csv"
    failing.to_csv(fail_csv, index=False)
    summary = summarize(df)
    sum_csv = STATS_DIR / "summary_by_type.csv"
    summary.to_csv(sum_csv, index=False)
    cross_summary = summarize_cross(df)
    cross_csv = STATS_DIR / "summary_cross_by_label.csv"
    cross_summary.to_csv(cross_csv, index=False)
    audit_csv = STATS_DIR / "metric_audit.csv"
    metric_audit(df).to_csv(audit_csv, index=False)
    swap_csv = STATS_DIR / "comparator_swap_by_cell.csv"
    # comparator robustness, in-table rather than in a probe: does a failing
    # type still fail when the contrast is the population baseline instead of
    # its own cross-type pairs — and does a PASSING type survive the swap?
    swap = df.groupby(["lane", "dataset", "metric", "direction"]).apply(
        lambda g: pd.Series({
            "failed": int((~g["cohesive_after_bh"]).sum()),
            "still_failed_vs_outside": int(
                (~g["cohesive_after_bh"]
                 & (g["p_permutation_vs_outside"] > args.alpha)).sum()),
            "passed": int(g["cohesive_after_bh"].sum()),
            "pass_lost_vs_outside": int(
                (g["cohesive_after_bh"]
                 & (g["p_permutation_vs_outside"] > args.alpha)).sum())}),
        ).reset_index()
    tot = swap[["failed", "still_failed_vs_outside", "passed",
                "pass_lost_vs_outside"]].sum()
    swap.to_csv(swap_csv, index=False)
    print(f"[58] comparator swap: {int(tot['failed'])} failing tests, "
          f"{int(tot['still_failed_vs_outside'])} still fail against the "
          f"population baseline; {int(tot['passed'])} passing tests, "
          f"{int(tot['pass_lost_vs_outside'])} of them lose significance "
          "under the swap (so a small-block verdict names its comparator)")
    out_paths = [per_cell, fail_csv, sum_csv, cross_csv, audit_csv,
                 swap_csv]

    n_cells = int(df.groupby(["lane", "dataset", "metric", "direction"]).ngroups)
    bad_cells = failing.groupby(["lane", "dataset", "metric", "direction"]).size()
    print(f"[58] census: {n_cells} cells x {len(LABELS)} types = {len(df)} rows")
    print(f"[58] verdicts: {df['verdict'].value_counts().to_dict()}")
    print(f"[58] which test the failures turned on: "
          f"{df[df['verdict'] != 'cohesive']['failed_statistic'].value_counts().to_dict()}")
    print(f"[58] {len(bad_cells)} of {n_cells} cells have at least one "
          f"failing type ({failing.groupby('verdict').size().to_dict()})")
    bounded = {k: v for k, v in fold_facts.items()
               if v and "bound" in str(v.get("gate", ""))}
    exact = {k: v for k, v in fold_facts.items()
             if v and "bound" not in str(v.get("gate", ""))}
    if exact:
        worst_exact = max(v["max_abs_diff"] for v in exact.values())
        print(f"[58] fold cross-check: {len(exact)} cells equal DROCAT's "
              f"type_avg diagonal to {worst_exact:.3g} (max over cells)")
    if bounded:
        w = max(bounded.values(), key=lambda v: v["max_abs_diff"])
        print(f"[58] {len(bounded)} rank_corr cells differ from the backend's "
              f"own fold instead (max |diff| {w['max_abs_diff']:.4g} at "
              f"{w['worst_type']}; {w['types_equal_to_1e-12']}/21 types still "
              "equal) — profile_comparator.py:12707 re-scores rank_corr pairs "
              "in list order rather than averaging the published symmetric "
              "cell; this script reads the published matrix and gates the "
              "backend's figure as a bound")
    prim = df[(df["metric"] == PRIMARY_CONNECTIVITY[0])
              & (df["direction"] == PRIMARY_CONNECTIVITY[1])]
    if len(prim):
        print(f"[58] primary connectivity cell (jaccard overall): "
              f"{int(prim['cohesive_after_bh'].sum())}/{len(prim)} cohesive")
    for lane in lanes:
        sub = df[df["lane"] == lane]
        if len(sub):
            print(f"[58] lane {lane}: {int(sub['cohesive_after_bh'].sum())}"
                  f"/{len(sub)} cohesive over "
                  f"{sub.groupby(['dataset', 'metric', 'direction']).ngroups} cells")
    print("[58] every failing (cell, type), worst margin first:")
    for (lane, ds, metric, direction), grp in failing.groupby(
            ["lane", "dataset", "metric", "direction"], sort=False):
        print(f"     {lane:17s} {ds:24s} {metric}_{direction}")
        for _, r in grp.iterrows():
            print(f"          {r['settled_label']:14s} n={int(r['n_members_on_axes']):3d} "
                  f"within-pairs={int(r['pairs_within']):6d} "
                  f"within={r['within_mean']:+.4f} between={r['between_mean']:+.4f} "
                  f"delta={r['delta']:+.4f} AUC={r['auc_within_gt_between']:.3f} "
                  f"p={r['p_permutation']:.4f} q={r['q_bh_within_family']:.3f} "
                  f"({r['verdict']})")

    record = be.new_record(f"{be.PRODUCER}-intra-vs-inter-similarity-{args.stamp}")
    run_folders = {
        "connectivity": (str(conn_run.relative_to(be.PROJECT))
                         if conn_run else None),
        "morphology_suite": (str(suite_run.relative_to(be.PROJECT))
                             if suite_run else None),
        "morphology_intra": {f"{ds}|{method}": str(run.relative_to(be.PROJECT))
                             for (ds, method), (run, _) in morph_found.items()},
        "morphology_cross": (str(cross_run.relative_to(be.PROJECT))
                             if cross_run else None)}
    man = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/58_intra_vs_inter_type_similarity.py",
        "question": "for each settled clock type, is its within-type "
                    "neuron-neuron similarity significantly above its "
                    "between-type similarity?",
        "parameters": {"lanes": lanes, "perm": args.perm, "seed": args.seed,
                       "alpha": args.alpha,
                       "null": "label permutation with fixed block sizes",
                       "BH_family": "the 21 types of one "
                                    "(lane, dataset, metric, direction) cell",
                       "primary_cells": {
                           "connectivity": list(PRIMARY_CONNECTIVITY),
                           "morphology": p55.METHOD}},
        "lane_selection": "the newest profiling_* whose own parameters.json "
                          "is the custom-group article lane — the tier-0 "
                          "lane shares the prefix and differs at the "
                          "per-neuron level",
        "backend_fold_crosscheck": fold_facts,
        "run_folders": run_folders,
        "census": {"cells": n_cells, "rows": len(df),
                   "verdicts": df["verdict"].value_counts().to_dict(),
                   "failing_rows": int(len(failing))},
        "failing_by_cell": {
            " | ".join(map(str, k)): int(len(g))
            for k, g in failing.groupby(["lane", "dataset", "metric", "direction"])},
        "failing_rows_detail": [
            {"lane": r["lane"], "dataset": r["dataset"],
             "cell": f"{r['metric']} {r['direction']}",
             "settled_label": r["settled_label"],
             "n_members": int(r["n_members_on_axes"]),
             "pairs_within": int(r["pairs_within"]),
             "within_mean": round(float(r["within_mean"]), 6),
             "between_mean": round(float(r["between_mean"]), 6),
             "outside_mean": round(float(r["outside_mean"]), 6),
             "delta": round(float(r["delta"]), 6),
             "auc": round(float(r["auc_within_gt_between"]), 4),
             "p": float(r["p_permutation"]), "q": float(r["q_bh_within_family"]),
             "verdict": r["verdict"]}
            for _, r in failing.iterrows()],
        "profile_less_members": {
            ds: sorted(profile_less_members(conn_run, ds, members))
            for ds in p54.DATASETS} if conn_run else {},
        "inputs_sha256": {
            rel: sha256(be.PROJECT / rel)
            for rel in sorted(set(df["source_matrix"]))},
        "comparator_swap_totals": {k: int(v) for k, v in tot.items()},
        "outputs": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                    for p in out_paths},
        "gates": [
            "54's label map re-pivots to its three sources (242/245/198, 685)",
            "discovered run folders printed with their candidate counts; the "
            "connectivity folder is the newest custom-lane generation by its "
            "own parameters.json, skips named with reasons",
            "every matrix symmetric to 1e-12, row axes == column axes, all "
            "finite, diagonal excluded from every statistic",
            "every axis a settled member; every member an axis unless the "
            "generation reports it profile-less",
            "no settled type below 2 axes in any matrix",
            "within+between+outside pairs == N(N-1)/2 and outside == "
            "(N-n)(N-n-1)/2 per type",
            "vectorised within-/between-sums reproduced by a direct gather "
            "per type per cell",
            "this script's within-type mean == DROCAT's "
            "type_avg_bodyid_similarity_* diagonal to 1e-12 on every "
            "jaccard/weighted_jaccard/cosine/rank_corr_union cell; on the "
            "rank_corr cells the backend figure is bounded to its block's "
            "observed pair range and the measured gap is recorded",
            "each BH family holds exactly the 21 types",
            "per-type axis counts sum to the matrix size, per lane and volume"],
    }
    prior = be.preserve_prior_manifest(record, "statistics_manifest.json")
    if prior:
        man["same_folder_previous_run"] = prior
    (record / "statistics_manifest.json").write_text(
        json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[58] record: {record}")
    print("[58] ALL GATES GREEN")


if __name__ == "__main__":
    main()
