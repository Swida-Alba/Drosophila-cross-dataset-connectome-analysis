#!/usr/bin/env python
"""17: do the six male-CNS SMP227 neurons still best-match the FAFB type they are assigned to?

Question
    `s-CPDN3B/C/D` each claim a block of male-CNS neurons, and six neurons that male-CNS calls
    ``SMP227`` sit across them (two to B, three to D by the mapper, one -- 105297 -- only by the
    custom annotation, since no adopted flow claims it). Connectivity is the evidence that decision
    rests on, so re-run it as a held-out test and ask, for each of the six, which reference group it
    matches best.

Method
    DROCAT's own comparator -- ``src/comparison/profile_comparator.py:10146
    ConnectivityProfileComparer`` with ``aggregation_level='custom'`` and a nested-list query, the
    same tool that produced ``data/raw/profiling/profiling_MCNS_5thsLNv_LNd6_*`` (the ``pairing``
    evidence behind ``user_data/mcns_double_claimed_assignments.csv``). Nothing here recomputes a
    profile or a similarity: the script assembles the groups, runs the tool, reads its matrices back.

    Three things make the read mean something, and all three are measured rather than assumed:

    *Held out.* No SMP227 neuron sits in a reference group -- inside its own group it would pull that
     group's mean toward itself, which is the artifact this test must avoid.

    *Controls.* An argmax from one metric on one direction is not evidence until we know how often
     that same cell gets a *known* answer right, so each reference group also lends five of its
     claimed non-SMP227 neurons as control probes -- out of the group, labelled with the type the
     mapper claims for them. What a probe is scored against is not a majority vote but that
     **calibration**: the distribution of argmaxes of the known-B, known-C and known-D controls,
     per view. A probe is called for the type whose control distribution its own vote pattern
     resembles most (multinomial log-likelihood, Laplace-smoothed), which is what lets a narrow win
     against a biased cell be read at its real strength rather than counted as a vote. The bias,
     once measured, is the finding that frames every other number here: how far the three types'
     controls can be told apart at all, and which direction leaks into which, is reported in
     ``smp227_resolution.csv`` rather than assumed by the scoring rule.

    *Two views, not three.* ``group_level`` compares a probe's profile against the *pooled* reference
     profile; ``bodyid_level`` compares it neuron-to-neuron with every reference member, averaged per
     group here. DROCAT's own ``type_avg_bodyid`` matrices fold those same pairs, so the script checks
     its member mean against them and reports the duplicate rather than counting it twice.

    *Two views, not three.* ``group_level`` compares a probe's profile against the *pooled* reference
     profile; ``bodyid_level`` compares it neuron-to-neuron with every reference member, averaged per
     group here. DROCAT's own ``type_avg_bodyid`` matrices fold those same pairs, so the script checks
     its member mean against them and reports the duplicate rather than counting it twice.

Inputs
    ``data/clock_mapped/fafb_clock_to_mcns_v1_0.csv`` (`15`) for the claimed blocks;
    ``data/clock_native_and_mapper/MCNS_native_and_mapper.csv`` (`16`) for the six neurons and what
    they are currently assigned to.

Outputs
    ``data/raw/profiling/profiling_MCNS_ref_s-CPDN3B_etc_<stamp>/`` (DROCAT's own layout, ignored)
    ``records/<date>_profiling-smp227-connectivity-<stamp>/``:
      ``smp227_best_match.csv``  probe and control rows, one per view x metric x direction
      ``smp227_resolution.csv``  per view x metric x direction x claimed type: where controls land
      ``smp227_calibration.csv`` pooled over cells: the same, which is what the verdict scores against
      ``smp227_calls.csv``       per probe x view: votes, call, log Bayes factor against the runner-up
      ``smp227_verdict.csv``     per probe: both views' calls, and whether they agree with the label
      ``smp227_siblings.csv``    the cluster's own substructure: each neuron vs the B-side and D-side
      ``smp227_fafb_homologs.csv`` the same six read against FAFB, from the cited find-homologs run
      ``smp227_context.csv``     is SMP227 one connectivity unit? its internal pair scores
      ``run_manifest.json``  ``provenance.json``

Versions
    dataset ``male-cns:v1.0``; top_k 25, top_m 5, min_synapse_threshold 3, direction both -- the
    values that 09-24 run's parameters.json recorded, so the two are like-for-like.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

DATASET = "male-cns:v1.0"
SERIES = ("s-CPDN3B", "s-CPDN3C", "s-CPDN3D")
PROBE_TYPE = "SMP227"
CONTROLS_PER_TYPE = 5
SMOOTHING = 0.5  # Laplace, so a zero cell in a control distribution cannot veto a probe
# the 09-24 run's parameters.json, so a comparison across the two runs is a like-for-like
PARAMS = dict(top_k=25, top_m=5, min_synapse_threshold=3, direction="both")
# the find-homologs run `user_data/mcns_mapped_type_annotations.csv` cites as its evidence
HOMOLOG_DIR = ("homologs/homologs_MCNS_to_FAFB_100133_105297_124307_94735_84060_42274_"
               "20260926_184810/by_type")
# (view label, DROCAT's matrix file stem) -- 'type_avg' is read only to be proven a duplicate
VIEWS = (("group", "group"), ("pair_mean", "bodyid"), ("type_avg", "type_avg_bodyid"))


def ids(cell):
    return {s.strip() for s in str(cell).split(";") if s.strip()}


def claim_partition(m: pd.DataFrame, probe_ids) -> dict:
    """bodyId -> the FAFB clock types whose adopted flow CLAIMS it, as a tuple.

    The sibling test needs a partition: a neuron sitting on two sides stops being a contrast. `03`'s
    curated override is what makes the claim sets disjoint, so the sides come from `15`'s
    `claimed_body_ids`. `16`'s `fafb_mapped_type` cell keeps the mapper's hesitation -- it names two
    types for the three neurons `03` settled -- and that is a fact to report beside the split, not a
    side to split on; reading the sides out of the cell would also have left the C side holding four
    neurons and the D side the same four, which is not a partition of anything.
    """
    out = {}
    for t_ in SERIES:
        claimed = {i for _, x in m[m.source_type == t_].iterrows() for i in ids(x.claimed_body_ids)}
        for b in claimed & set(probe_ids):
            out.setdefault(str(b), []).append(t_)
    clash = {b: v for b, v in out.items() if len(v) > 1}
    if clash:
        raise SystemExit(f"[17] the claim basis is not a partition of the probes: {clash}")
    return {b: tuple(v) for b, v in out.items()}


def groups(controls_per_type: int):
    """Reference groups minus every SMP227 neuron and minus their own controls, plus the six probes
    and the controls as single-member groups."""
    m = pd.read_csv(be.PROJECT / "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv",
                    dtype=str, keep_default_na=False)
    n = pd.read_csv(be.PROJECT / "data/clock_native_and_mapper/MCNS_native_and_mapper.csv",
                    dtype=str, keep_default_na=False)
    probe = n[n.type == PROBE_TYPE].copy()
    if len(probe) != 6:
        raise SystemExit(f"[17] expected 6 {PROBE_TYPE} neurons, found {len(probe)}")
    probe_ids = set(probe.bodyId)
    g, ref, controls = [], {}, {}
    for t in SERIES:
        claimed = {i for _, x in m[m.source_type == t].iterrows() for i in ids(x.claimed_body_ids)}
        rest = sorted(claimed - probe_ids, key=int)
        ctl = rest[:controls_per_type]
        members = [b for b in rest if b not in set(ctl)]
        if len(members) < 5:
            raise SystemExit(f"[17] reference group {t} has only {len(members)} held-out neurons")
        ref[t] = [int(b) for b in members]
        g.append([f"ref_{t}", ref[t]])
        for b in ctl:
            controls[b] = t
            g.append([f"ctrl_{b}", [int(b)]])
        print(f"[17] ref_{t}: {len(members)} in the group, {len(ctl)} lent as controls "
              f"(SMP227 removed: {sorted(claimed & probe_ids, key=int) or 'none'})")
    for b in sorted(probe.bodyId, key=int):
        g.append([f"probe_{b}", [int(b)]])
    return g, ref, probe, controls, claim_partition(m, probe_ids)


def find_run_dir(out_root: Path, before: set, res, stamp: str) -> Path:
    """DROCAT names the folder `profiling_<ds label>_<first group>_<its own timestamp>`, so the
    caller's stamp appears nowhere in it: diff the directory instead."""
    named = res.get("output_path") if isinstance(res, dict) else None
    if named and Path(named).is_dir():
        return Path(named)
    fresh = sorted(p for p in out_root.glob("profiling_*") if p.is_dir() and p.name not in before)
    if fresh:
        return fresh[-1]
    cand = sorted(out_root.glob("profiling_*"))
    if not cand:
        raise SystemExit(f"[17] no profiling run folder under {out_root} (stamp {stamp})")
    return cand[-1]


def split_name(stem: str):
    """`<kind>_similarity_<metric>_<direction>` -- a metric name carries underscores itself
    (`rank_corr_union`, `weighted_jaccard`), so split on the marker, never by counting cells."""
    kind, _, tail = stem.partition("_similarity_")
    if not tail:
        return None
    metric, _, direction = tail.rpartition("_")
    return kind, metric, direction


def parse_scores(cell: str):
    return [float(s.split("=")[1]) for s in str(cell).split(";")]


def parse_matrices(run_dir: Path, probe_ids: list, controls: dict, ref_members: dict):
    """The long table over every view the run wrote, plus the duplicate-view check."""
    files = sorted(run_dir.glob("**/*_similarity_*.csv"))
    if not files:
        raise SystemExit("[17] the run wrote no similarity CSV -- nothing to read")
    per_kind = {}
    for f in files:
        parsed = split_name(f.stem)
        if parsed:
            per_kind.setdefault(parsed[0], []).append((f, parsed[1], parsed[2]))

    rows, written = [], {}
    for view, kind in VIEWS:
        entries = per_kind.get(kind, [])
        written[view] = len(entries)
        if not entries:
            continue
        owner = {str(b): t for t in SERIES for b in ref_members[t]}
        for f, metric, direction in entries:
            mat = pd.read_csv(f, index_col=0, dtype=str, keep_default_na=False)
            ref_cols = [c for c in mat.columns if str(c).startswith("ref_")]
            scored = {}
            if len(ref_cols) == len(SERIES):
                # group x group: the rows this test owns are named probe_*/ctrl_*
                for body, prefix in [(p, f"probe_{p}") for p in probe_ids] + \
                                    [(c, f"ctrl_{c}") for c in controls]:
                    if prefix not in mat.index:
                        continue
                    vals = {str(c)[len("ref_"):]: float(mat.loc[prefix, c]) for c in ref_cols}
                    if all(np.isfinite(v) for v in vals.values()):
                        scored[body] = vals
            else:
                # bodyId x bodyId: fold each row's pair scores up per reference group
                for body in probe_ids + list(controls):
                    label = next((i for i in mat.index if str(i).split("_")[0] == str(body)), None)
                    if label is None:
                        continue
                    vals = {}
                    for t in SERIES:
                        sc = [float(mat.loc[label, c]) for c in mat.columns
                              if owner.get(str(c).split("_")[0]) == t]
                        if sc:
                            vals[t] = sum(sc) / len(sc)
                    if len(vals) == len(SERIES) and all(np.isfinite(v) for v in vals.values()):
                        scored[body] = vals
            for body, vals in scored.items():
                order = sorted(vals.values(), reverse=True)
                rows.append({"bodyId": body, "role": "probe" if body in probe_ids else "control",
                             "true_type": controls.get(str(body), ""),
                             "view": view, "metric": metric, "direction": direction,
                             "best_match": max(vals, key=vals.get),
                             "scores": ";".join(f"{t}={vals[t]:.4f}" for t in SERIES),
                             "margin": round(order[0] - order[1], 4),
                             "spread": round(order[0] - order[-1], 4)})

    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("[17] no probe or control rows found in any similarity matrix")

    dup = None
    a = df[df.view == "type_avg"].set_index(["bodyId", "metric", "direction"]).sort_index()
    b = df[df.view == "pair_mean"].set_index(["bodyId", "metric", "direction"]).sort_index()
    common = a.index.intersection(b.index)
    if len(common):
        sa = np.array([parse_scores(v) for v in a.loc[common, "scores"]])
        sb = np.array([parse_scores(v) for v in b.loc[common, "scores"]])
        dup = {"cells_compared": int(len(common)),
               "max_abs_difference": float(np.abs(sa - sb).max()),
               "same_argmax_share": float((a.loc[common, "best_match"].values ==
                                           b.loc[common, "best_match"].values).mean())}
    return df, written, dup


def cell_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per view x metric x direction x claimed control type: how those controls' argmaxes
    distribute, and the probes' vote pattern in the same cell. This is the calibration the verdict is
    scored against, and it is also the table that shows which cells can tell the types apart."""
    out = []
    for (view, metric, direction), sub in df[df.view != "type_avg"].groupby(
            ["view", "metric", "direction"]):
        prb = sub[sub.role == "probe"]
        pv = ";".join(f"{t.split('-')[-1]}={int(prb.best_match.value_counts().get(t, 0))}"
                      for t in SERIES)
        for claimed, cs in sub[sub.role == "control"].groupby("true_type"):
            vc = cs.best_match.value_counts()
            correct = int(vc.get(claimed, 0))
            out.append({"view": view, "metric": metric, "direction": direction,
                        "claimed_type": claimed, "n_controls": len(cs),
                        "correct": correct, "resolution": round(correct / len(cs), 4),
                        "argmaxes": ";".join(f"{t.split('-')[-1]}={int(vc.get(t, 0))}"
                                             for t in SERIES),
                        "probe_votes": pv, "probe_unanimous": prb.best_match.nunique() == 1})
    return pd.DataFrame(out)


def calibration(df: pd.DataFrame) -> pd.DataFrame:
    """Pooled over every cell: for each view and each claimed type, the smoothed distribution of
    argmaxes. A probe is then scored by likelihood under these three distributions. `type_avg` is
    left out because the duplicate check proved it is the same statistic as `pair_mean`."""
    rows = []
    src = df[(df.role == "control") & (df.view != "type_avg")]
    for (view, claimed), sub in src.groupby(["view", "true_type"]):
        n = len(sub)
        vc = sub.best_match.value_counts()
        p = {t: (int(vc.get(t, 0)) + SMOOTHING) / (n + SMOOTHING * len(SERIES)) for t in SERIES}
        rows.append({"view": view, "claimed_type": claimed, "n_reads": n,
                     "correct": int(vc.get(claimed, 0)),
                     "resolution": round(int(vc.get(claimed, 0)) / n, 4),
                     **{f"p_{t.split('-')[-1]}": round(p[t], 4) for t in SERIES}})
    return pd.DataFrame(rows)


def call_probes(df: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Per probe x view: its vote counts and the log-likelihood of that pattern under each claimed
    type's control distribution."""
    rows = []
    src = df[(df.role == "probe") & (df.view != "type_avg")]
    for (body, view), sub in src.groupby(["bodyId", "view"]):
        n = len(sub)
        obs = sub.best_match.value_counts()
        counts = {t: int(obs.get(t, 0)) for t in SERIES}
        pool = cal[cal.view == view].set_index("claimed_type")
        ll = {}
        for t in SERIES:
            p = {s: pool.loc[t, f"p_{s.split('-')[-1]}"] for s in SERIES}
            ll[t] = sum(counts[s] * np.log(p[s]) for s in SERIES)
        order = sorted(ll, key=ll.get, reverse=True)
        rows.append({"bodyId": body, "view": view, "n_cells": n,
                     "votes": ";".join(f"{t.split('-')[-1]}={counts[t]}" for t in SERIES),
                     "call": order[0],
                     "logBF_vs_next": round(ll[order[0]] - ll[order[1]], 2),
                     "logll_next": round(ll[order[1]], 2),
                     "logll_third": round(ll[order[2]], 2)})
    return pd.DataFrame(rows)


def coherence(run_dir: Path, probe_ids: list, ref_members: dict) -> pd.DataFrame:
    """Is SMP227 one connectivity unit? Its own pairwise mean against each reference group's
    pairwise mean, read off the same bodyId-level matrices."""
    rows = []
    for f in sorted((run_dir / "bodyid_level" / "results").glob("bodyid_similarity_*.csv")):
        parsed = split_name(f.stem)
        if parsed is None:
            continue
        _, metric, direction = parsed
        mat = pd.read_csv(f, index_col=0, dtype=str, keep_default_na=False)
        lab = {str(i).split("_")[0]: i for i in mat.index}
        p_lab = [lab[str(b)] for b in probe_ids if str(b) in lab]
        if len(p_lab) < 2:
            continue

        def mean_pair(labels):
            vals = [float(mat.loc[x, y]) for i, x in enumerate(labels) for y in labels[i + 1:]
                    if y in mat.columns]
            return round(float(np.mean(vals)), 4) if vals else float("nan")

        def mine(labels):
            return [c for c in mat.columns if str(c).split("_")[0] in set(labels)]

        row = {"metric": metric, "direction": direction, "n_probes": len(p_lab),
               "smp227_internal": mean_pair(p_lab)}
        for t in SERIES:
            members = mine(ref_members[t])
            row[f"{t}_internal"] = mean_pair(members) if len(members) > 1 else float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def sibling_block(run_dir: Path, probe_ids: list, claims: dict) -> pd.DataFrame:
    """The one read that uses neither FAFB nor the mapper's claim blocks as its reference: how the
    six neurons sit among *each other*. Each neuron's mean similarity to the SMP227 neurons claimed
    for B is compared with its mean to those claimed for D, so the cluster's own substructure is
    tested against the partition the mapper drew -- an independent route to the same two groups, and
    the check that tells whether a neuron sitting between them is intermediate or just close to D.

    `claims[b]` is the **claim basis** from `claim_partition`, not `16`'s `fafb_mapped_type` cell: the
    cell names two FAFB types for 42274/94735/124307, so using it as the side would put those three on
    the C side *and* the D side, making the two sides the same four neurons and the contrast a
    comparison of a group with itself. Rebuilt from the 10-02 run folder it is byte-identical to the
    published table; the cell is reported beside the side instead (and the two readings each fail
    differently: the cell as one value loses all three D-side members and prints 4 `no`, the cell as a
    set flips every `side` from D to C).
    """
    rows = []
    by_side = {t: [b for b in probe_ids if t in claims.get(b, ())] for t in SERIES}
    for f in sorted((run_dir / "bodyid_level" / "results").glob("bodyid_similarity_*.csv")):
        parsed = split_name(f.stem)
        if parsed is None:
            continue
        _, metric, direction = parsed
        mat = pd.read_csv(f, index_col=0, dtype=str, keep_default_na=False)
        lab = {str(i).split("_")[0]: i for i in mat.index}
        if not all(b in lab for b in probe_ids):
            continue

        def mean_to(a, others):
            v = [float(mat.loc[lab[a], lab[o]]) for o in others if o != a and o in lab]
            return round(float(np.mean(v)), 4) if v else float("nan")

        row = {"metric": metric, "direction": direction}
        for b in probe_ids:
            for t in SERIES:
                row[f"{b}_vs{t[-1]}"] = mean_to(b, by_side[t]) if by_side[t] else float("nan")
            sides = {t[-1]: row[f"{b}_vs{t[-1]}"] for t in SERIES
                     if by_side[t] and pd.notna(row[f"{b}_vs{t[-1]}"])}
            row[f"{b}_side"] = max(sides, key=sides.get) if len(sides) > 1 else ""
        rows.append(row)
    return pd.DataFrame(rows)


def homolog_lines(probe_ids: list, claims: dict) -> pd.DataFrame:
    """The other instrument, read from the tracked find-homologs run rather than re-run here: for
    each of the six, this neuron's similarity to every FAFB clock neuron of each rival type. This is
    the only line that faces FAFB directly, so it is scored the same way the annotation was -- by the
    best partner -- and also by top-3 mean and mean, because a max over a type's partners is biased
    toward whichever type has more of them (B 6 vs C 15 vs D 12 for 105297, so a B win on the max is
    not the pool-size artifact it could have been).

    `claimed` is the claim basis (see `claim_partition`), so a double claim settled by `03` prints as
    the one letter it was settled to; `correct_by_*` is yes when the homologs pick is *a member* of
    that set, so the test cannot be broken by a future claim basis that names two types for one neuron
    -- requiring equality with a single type would call a C-or-D neuron wrong for choosing C. `16`'s
    wider cell is the `named` dict the caller prints next to this.
    """
    base = be.RAW / HOMOLOG_DIR
    if not base.is_dir():
        raise SystemExit(f"[17] the cited find-homologs run is not where the annotation says it is: "
                         f"{base}")
    rows = []
    for b in probe_ids:
        f = base / str(b) / "results" / "homolog_results.csv"
        if not f.is_file():
            raise SystemExit(f"[17] no homolog results for {b} at {f}")
        h = pd.read_csv(f)
        h = h[h.target_type.isin(SERIES)]
        row = {"bodyId": b, "claimed": ";".join(sorted(claims.get(b) or ()))}
        for t in SERIES:
            s = h[h.target_type == t].sort_values("rank_union", ascending=False)
            k = t[-1]
            row[f"n{k}"] = len(s)
            row[f"max{k}"] = round(float(s.rank_union.max()), 4) if len(s) else float("nan")
            row[f"top3{k}"] = round(float(s.rank_union.nlargest(3).mean()), 4) if len(s) else float("nan")
            row[f"mean{k}"] = round(float(s.rank_union.mean()), 4) if len(s) else float("nan")
            if len(s):
                row[f"best{k}"] = f"{s.iloc[0].target_instance} j={s.iloc[0].jaccard:.4f} " \
                                  f"c={s.iloc[0].cosine:.4f}"
        for stat in ("max", "top3", "mean"):
            pick = max((t[-1] for t in SERIES if row[f"n{t[-1]}"] > 0), key=lambda k: row[f"{stat}{k}"])
            row[f"by_{stat}"] = f"s-CPDN3{pick}"
            # 'yes'/'no' not True/False: beside an empty cell the bools parse back as a mixed
            # object column, and a reader comparing to "True" silently counts zero.
            row[f"correct_by_{stat}"] = ("yes" if claims.get(b) and row[f"by_{stat}"] in claims[b]
                                         else "no" if claims.get(b) else "")
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--controls", type=int, default=CONTROLS_PER_TYPE)
    ap.add_argument("--skip-run", default=None, metavar="DIR",
                    help="re-parse an existing profiling run folder instead of running DROCAT")
    args = ap.parse_args()

    g, ref, probe, controls, probe_claims = groups(args.controls)
    probe_ids = sorted(probe.bodyId, key=int)
    ref_members = {t: [str(b) for b in v] for t, v in ref.items()}
    out_root = be.RAW / "profiling"
    out_root.mkdir(parents=True, exist_ok=True)

    if args.skip_run:
        run_dir = Path(args.skip_run).expanduser().resolve()
        if not run_dir.is_dir():
            raise SystemExit(f"[17] --skip-run path is not a folder: {run_dir}")
        print(f"[17] re-reading existing run {run_dir.name}")
    else:
        print(f"[17] dataset={DATASET} {PARAMS}")
        print(f"[17] probes: {', '.join('probe_' + b for b in probe_ids)}")
        ctl_mix = " / ".join(f"{sum(1 for v in controls.values() if v == t)} {t}" for t in SERIES)
        print(f"[17] controls: {len(controls)} neurons ({ctl_mix})")
        before = {p.name for p in out_root.glob("profiling_*") if p.is_dir()}
        be.use_drocat()
        from comparison.profile_comparator import ConnectivityProfileComparer
        cmp = ConnectivityProfileComparer(
            query=g, dataset=DATASET, aggregation_level="custom", output_dir=str(out_root),
            generate_heatmaps=False, show_figures=False, verbose=True, **PARAMS)
        res = cmp.run()
        run_dir = find_run_dir(out_root, before, res, args.stamp)
        print(f"[17] run dir -> {run_dir.name}")

    df, written, dup = parse_matrices(run_dir, probe_ids, controls, ref_members)
    cells = cell_table(df)
    print(f"\n[17] similarity matrices found per view: {written}")
    if dup:
        print(f"[17] DROCAT's type_avg vs this script's member mean: {dup['cells_compared']} rows, "
              f"max |diff| {dup['max_abs_difference']:.2e}, same argmax "
              f"{dup['same_argmax_share']:.0%} -> not counted as a third view")
    cal = calibration(df)
    calls = call_probes(df, cal)
    print("\n[17] calibration: pooled over all cells, where a control's argmax lands by type")
    print(cal.to_string(index=False))
    print("\n[17] per-cell resolution (5 controls per claimed type per cell): cells with any miss")
    bad = cells[cells.resolution < 1.0]
    print(bad.sort_values(["view", "metric", "direction", "claimed_type"]).to_string(index=False))
    print(f"[17] {len(bad)} of {len(cells)} type-cells miss at least one control; "
          f"full table in smp227_resolution.csv")

    assign = {}
    for _, r in probe.iterrows():
        reached = [s.strip() for s in str(r.fafb_mapped_type).split(";") if s.strip()]
        assign[str(r.bodyId)] = {
            "mapper_status": r.mapper_status,
            "reached_by_fafb": ";".join(sorted(reached)),
            "single_claim": reached[0] if len(reached) == 1 else "",
            "custom_annotation": r["custom_annotation"] if "custom_annotation" in probe else "",
        }

    verdict = []
    for p in probe_ids:
        a = assign[str(p)]
        expect = a["custom_annotation"] or a["single_claim"]
        sub = calls[calls.bodyId.astype(str) == str(p)].set_index("view")
        row = {"bodyId": p, "instance": probe[probe.bodyId == p].instance.iloc[0],
               "mapper_status": a["mapper_status"], "reached_by_fafb": a["reached_by_fafb"],
               "annotation": expect}
        for view in ("group", "pair_mean"):
            if view not in sub.index:
                continue
            c = sub.loc[view]
            row[f"{view}_votes"] = c.votes
            row[f"{view}_call"] = c.call
            row[f"{view}_logBF_vs_next"] = c.logBF_vs_next
        both = [row[f"{v}_call"] for v in ("group", "pair_mean") if f"{v}_call" in row]
        row["calls_agree"] = len(set(both)) == 1
        row["call"] = both[0] if row["calls_agree"] else "|".join(sorted(set(both)))
        row["call_matches_annotation"] = bool(both) and all(b == expect for b in both)
        row["call_inside_mapper_reached"] = all(
            b in set(a["reached_by_fafb"].split(";")) for b in both)
        verdict.append(row)
    vdf = pd.DataFrame(verdict)
    print("\n[17] verdict")
    print(vdf.to_string(index=False))

    ctx = coherence(run_dir, probe_ids, ref_members)
    # the SIDE is the claim basis (a partition, so the sibling contrast is a contrast); the mapper's
    # own cell may name two types for one neuron since `16` widened it, and that goes in `named`,
    # which the tables below print next to the side. `single_claim` stays in `assign` for the verdict.
    claims = {p: set(probe_claims.get(str(p), ())) for p in probe_ids}
    named = {p: {s for s in assign[p]["reached_by_fafb"].split(";") if s} for p in probe_ids}
    by_side_report = {t[-1]: [b for b in probe_ids if t in claims[b]] for t in SERIES}
    sib = sibling_block(run_dir, probe_ids, claims)
    hom = homolog_lines(probe_ids, claims)
    ctl = df[(df.role == "control") & (df.view != "type_avg")]
    rate = float((ctl.best_match == ctl.true_type).mean())
    print(f"\n[17] controls overall: {rate:.1%} recovered "
          f"({int((ctl.best_match == ctl.true_type).sum())}/{len(ctl)} control-cell reads)")
    if not ctx.empty:
        print("\n[17] is SMP227 one unit? its internal pair mean vs each reference group's own")
        print(ctx.to_string(index=False))
    if not sib.empty:
        print("\n[17] the cluster's own substructure (no FAFB and no claim block as reference):")
        for p in probe_ids:
            vb, vd = sib[f"{p}_vsB"].mean(), sib[f"{p}_vsD"].mean()
            side_votes = sib[f"{p}_side"].value_counts().to_dict()
            print(f"  {p} (side {'+'.join(sorted(claims.get(p) or []) ) or 'none'}; mapper names "
                  f"{'+'.join(sorted(named[p])) or 'nothing'}): "
                  f"mean vs B-side {vb:.4f} "
                  f"({len(by_side_report['B'])} neurons), vs D-side {vd:.4f} "
                  f"({len(by_side_report['D'])}) -> per-cell "
                  + " ".join(f"{k}={v}" for k, v in sorted(side_votes.items())))
        sides = {k: len(v) for k, v in sorted(by_side_report.items())}
        two = sorted(b for b in probe_ids if len(named[b]) > 1)
        print(f"  sides on the claim basis {json.dumps(sides)}; the mapper names two FAFB types for "
              f"{len(two)} of the six ({', '.join(str(b) for b in two) or 'none'}) and 03 settled "
              f"each to one, so the contrast stays a partition while the hesitation stays visible "
              f"in reached_by_fafb and in custom_annotation")
        print("\n[17] the FAFB-facing line, from the tracked find-homologs run this annotation cited")
        cols = ["bodyId", "claimed", "nB", "maxB", "top3B", "meanB", "nC", "maxC", "top3C", "meanC",
                "nD", "maxD", "top3D", "meanD", "by_max", "by_top3", "by_mean",
                "correct_by_max", "correct_by_top3", "correct_by_mean"]
        print(hom[[c for c in cols if c in hom]].to_string(index=False))

    record = be.new_record(f"profiling-smp227-connectivity-{args.stamp}")
    df.to_csv(record / "smp227_best_match.csv", index=False)
    cells.to_csv(record / "smp227_resolution.csv", index=False)
    cal.to_csv(record / "smp227_calibration.csv", index=False)
    calls.to_csv(record / "smp227_calls.csv", index=False)
    sib.to_csv(record / "smp227_siblings.csv", index=False)
    hom.to_csv(record / "smp227_fafb_homologs.csv", index=False)
    vdf.to_csv(record / "smp227_verdict.csv", index=False)
    ctx.to_csv(record / "smp227_context.csv", index=False)
    man = {
        "stamp": args.stamp, "dataset": DATASET, "params": PARAMS,
        "aggregation_level": "custom",
        "run_dir": str(run_dir.relative_to(be.PROJECT)),
        "reference_sizes": {t: len(v) for t, v in ref.items()},
        "controls_per_type": args.controls, "smoothing": SMOOTHING,
        "matrices_per_view": written, "type_avg_vs_pair_mean": dup,
        "n_type_cells": int(len(cells)),
        "n_type_cells_with_a_miss": int((cells.resolution < 1.0).sum()),
        "probes": {str(r.bodyId): {"instance": r.instance, "type": r.type}
                   for _, r in probe.iterrows()},
        "control_labels": {k: v for k, v in sorted(controls.items(), key=lambda x: int(x[0]))},
        "control_recovery_overall": round(rate, 4),
        "calibration": cal.to_dict("records"),
        "verdict": verdict, "coherence": ctx.to_dict("records"),
        "sibling_block": {"claimed_by_side": dict(by_side_report),
                          "cells": sib.to_dict("records")},
        "fafb_homolog_lines": {
            "source": "data/raw/" + HOMOLOG_DIR,
            "rows": hom.to_dict("records")},
        "rows": int(len(df)),
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"\n[17] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
