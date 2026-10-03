#!/usr/bin/env python
"""18: does MORPHOLOGY put the six male-CNS SMP227 neurons where connectivity and the mapper do?

Question
    `17` settled the connectivity side three ways. This asks the same question of the arbors
    themselves, because the annotation `105297` carries was made on a similarity ranking and the
    five claimed siblings were placed by flows whose evidence is partly morphological. Two frames:

    A. intra-male-CNS -- the six SMP227 neurons against the male-CNS neurons the mapping claims for
       `s-CPDN3B` / `s-CPDN3C` / `s-CPDN3D` (all SMP227 held out of the groups it belongs to).
    B. male-CNS -> FAFB -- the same neurons against the FAFB neurons of those three types
       (25 / 32 / 37 members read from the v783 index), which is the frame the annotation is about.

Method
    DROCAT's own morphometry, never a re-implementation:
      frame A -- ``src/morphology_comparison.py:187 MorphologyProfileComparer`` at
                 ``aggregation_level='bodyid'``, once per ``method`` (``vector_v2`` and ``nblast``,
                 two genuinely different morphometric instruments);
      frame B -- the cross-dataset path ``fetch_source_skeletons`` (:387) -> ``transform_queries``
                 (:450) -> ``score_pairs`` (:505), i.e. exactly what
                 ``src/comparison/morph_cross_dataset.py:1549 CrossDatasetMorphComparer.run()``
                 composes, called directly so the pair matrix can be averaged per group here.
                 Cross-dataset scoring is ``vector_v2`` only -- DROCAT never runs NBLAST across
                 datasets -- and each pair is scored in the TARGET's render space with a seeded null
                 baseline (``null_baselines``, :727), because a cross-dataset score is not comparable
                 between queries in absolute terms. So frame B reports the raw mean AND the share of
                 a query's pairs that clear its own null p95.

    Calibration, same rule as `17`: a morphological argmax earns nothing until it is shown to
    recover a KNOWN placement. Every reference group lends five of its claimed non-SMP227 members as
    controls, and an instrument is only credited if it puts those controls on their own type. The
    six probes are then read against that.

Inputs
    ``data/clock_mapped/fafb_clock_to_mcns_v1_0.csv`` (`15`) -- the claimed blocks;
    ``data/clock_native_and_mapper/MCNS_native_and_mapper.csv`` (`16`) -- the six SMP227 neurons;
    ``neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`` -- FAFB members of the three types.

Outputs
    ``data/raw/morphology/<run folders>`` (DROCAT's own layout, git-ignored)
    records/<date>_profiling-smp227-morphology-<stamp>/{morph_pairs.csv, morph_by_type.csv,
    morph_calibration.csv, morph_verdict.csv, run_manifest.json, provenance.json}

Versions
    ``male-cns:v1.0`` and ``flywire_FAFB_v783``; skeletons read locally (no online fetch); bodyIds
    carried as strings and converted with DROCAT's own canonicaliser, never through a float (§9).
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

MCNS = "male-cns:v1.0"
FAFB = "flywire_FAFB_v783"
SERIES = ("s-CPDN3B", "s-CPDN3C", "s-CPDN3D")
PROBE_TYPE = "SMP227"
CONTROLS_PER_TYPE = 5
METHODS = ("vector_v2", "nblast")


def ids(cell):
    return {s.strip() for s in str(cell).split(";") if s.strip()}


def claim_partition(m: pd.DataFrame, probe_ids) -> dict:
    """bodyId -> the FAFB clock type whose adopted flow CLAIMS it, as a tuple.

    `sibling_means` needs a partition -- a neuron on two sides stops being a contrast -- and `03`'s
    curated override is what makes the claim sets disjoint, so the sides come from `15`'s
    `claimed_body_ids`. `16`'s `fafb_mapped_type` cell keeps the mapper's hesitation (it names two
    types for the three neurons `03` settled), so that is reported beside the side, `named_by_mapper`,
    rather than used as one.
    """
    out = {}
    for t_ in SERIES:
        claimed = {i for _, x in m[m.source_type == t_].iterrows() for i in ids(x.claimed_body_ids)}
        for b in claimed & set(probe_ids):
            out.setdefault(str(b), []).append(t_)
    clash = {b: v for b, v in out.items() if len(v) > 1}
    if clash:
        raise SystemExit(f"[18] the claim basis is not a partition of the probes: {clash}")
    return {b: tuple(v) for b, v in out.items()}


def population():
    """Probes, the three held-out reference groups, and five lent controls per group."""
    m = pd.read_csv(be.PROJECT / "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv",
                    dtype=str, keep_default_na=False)
    n = pd.read_csv(be.PROJECT / "data/clock_native_and_mapper/MCNS_native_and_mapper.csv",
                    dtype=str, keep_default_na=False)
    probe = n[n.type == PROBE_TYPE].copy()
    if len(probe) != 6:
        raise SystemExit(f"[18] expected 6 {PROBE_TYPE} neurons, found {len(probe)}")
    probe_ids = set(probe.bodyId)
    groups, controls = {}, {}
    for t in SERIES:
        claimed = {i for _, x in m[m.source_type == t].iterrows() for i in ids(x.claimed_body_ids)}
        rest = sorted(claimed - probe_ids, key=int)
        ctl = rest[:CONTROLS_PER_TYPE]
        groups[t] = [b for b in rest if b not in set(ctl)]
        for b in ctl:
            controls[b] = t
        print(f"[18] {t}: {len(groups[t])} in the reference group, {len(ctl)} lent as controls, "
              f"{len(claimed & probe_ids)} {PROBE_TYPE} held out")
    return probe, probe_ids, groups, controls, claim_partition(m, probe_ids)


def fafb_by_type():
    d = pd.read_parquet(be.DROCAT / "neuron_indexes/flywire_FAFB_v783/neuron_index.parquet")
    out = {}
    for t in SERIES:
        s = d[d["type"] == t]
        if s.empty:
            raise SystemExit(f"[18] FAFB has no neurons of type {t}")
        out[t] = [str(b) for b in s.bodyId]
        print(f"[18] FAFB {t}: {len(out[t])} neurons")
    return out


# ---------------------------------------------------------------- frame A
def frame_a(run_root: Path, subjects: list, stamp: str, methods: list):
    """male-CNS neuron vs male-CNS neuron, through DROCAT's own intra-dataset comparer."""
    be.use_drocat()
    from morphology_comparison import MorphologyProfileComparer
    out = {}
    for method in methods:
        cmp = MorphologyProfileComparer(
            dataset=MCNS, query=[str(b) for b in subjects], method=method,
            aggregation_level="bodyid", output_dir=str(run_root), saveas=f"mcns-{method}-{stamp}",
            generate_heatmaps=False, visualize=False, verbose=True,
            max_total_neurons=max(200, len(subjects) + 10), fetch_online=False)
        res = cmp.run()
        folder = Path(res.get("output_folder") or "")
        f = folder / "bodyid_level" / f"bodyid_similarity_{method}.csv"
        if not f.is_file():
            raise SystemExit(f"[18] frame A wrote no pair matrix at {f}")
        out[method] = pd.read_csv(f, index_col=0, dtype=str, keep_default_na=False)
        print(f"[18] frame A {method}: {out[method].shape[0]}x{out[method].shape[1]} from {f.name}")
    return out


# ---------------------------------------------------------------- frame B
def frame_b(run_root: Path, queries: list, targets_by_type: dict, stamp: str):
    """male-CNS neuron vs FAFB neuron, on DROCAT's cross-dataset scoring path."""
    be.use_drocat()
    from comparison.morph_cross_dataset import (fetch_source_skeletons, transform_queries,
                                                score_pairs, null_baselines)
    skel = fetch_source_skeletons(MCNS, [int(b) for b in queries], allow_fetch=False)
    missing = [b for b in queries if str(b) not in set(str(k) for k in skel)]
    if missing:
        raise SystemExit(f"[18] no male-CNS skeleton locally for {missing}")
    neurons, bids = transform_queries(MCNS, FAFB, skel)
    print(f"[18] frame B: {len(neurons)} of {len(queries)} queries transformed into "
          f"FAFB's render space")
    all_targets = [int(b) for t in SERIES for b in targets_by_type[t]]
    df = score_pairs(MCNS, FAFB, neurons, bids, all_targets)
    if df is None or df.empty:
        raise SystemExit("[18] frame B scored no pairs")
    stats, sample = null_baselines(MCNS, FAFB, neurons, bids, all_targets,
                                   level=95, exclude=[int(b) for b in queries])
    print(f"[18] frame B: {len(df)} pairs scored against {len(all_targets)} FAFB neurons; "
          f"null baseline from {len(sample)} seeded neurons per query")
    run_root.mkdir(parents=True, exist_ok=True)
    df.to_csv(run_root / f"mcns-to-fafb-vector_v2-{stamp}.csv", index=False)
    return df, {int(k): v for k, v in (stats or {}).items()}


def label(bid: str, labels: dict) -> str:
    return labels.get(str(bid), "")


def bid_of(label) -> str:
    """DROCAT labels a bodyId-level row/column `<bodyId>_<instance-or-type>`, while the cross-dataset
    scorer returns bare integer ids. Both are reduced to the bare id string here so one averaging
    pass serves both frames."""
    return str(label).split("_")[0].strip()


def by_type(pairs: pd.DataFrame, groups: dict, controls: dict, probes: list,
            instrument: str, metric: str, nulls: dict = None) -> pd.DataFrame:
    """Mean pair similarity from each subject to each reference group, plus its argmax.

    Roles are three, not two: a probe (one of the six), a control (a claimed member lent out of its
    group, whose true type is known), or a reference member (still inside a group, so it scores high
    against its own type by construction and must never be counted as a control).
    """
    p = pairs.copy()
    p["src"] = p.source_bodyId.map(bid_of)
    p["tgt"] = p.target_bodyId.map(bid_of)
    p = p[p.src != p.tgt]          # a reference member scored against its own group would pay 1.0
    p[metric] = pd.to_numeric(p[metric], errors="coerce")
    in_group = {bid_of(b) for t in SERIES for b in groups[t]}
    rows = []
    for bid, sub in p.groupby("src"):
        scores, above = {}, {}
        for t in SERIES:
            members = {bid_of(x) for x in groups[t]}
            sel = sub[sub.tgt.isin(members)][metric]
            v = [float(x) for x in sel if pd.notna(x) and np.isfinite(float(x))]
            scores[t] = float(np.mean(v)) if v else float("nan")
            if nulls and bid in nulls and v:
                p95 = nulls[bid]["p95"]
                above[t] = round(float(np.mean([x > p95 for x in v])), 4)
        ok = {t: s for t, s in scores.items() if pd.notna(s)}
        if len(ok) < 2:
            continue
        best = max(ok, key=ok.get)
        ordered = sorted(ok.values(), reverse=True)
        rows.append({
            "source_bodyId": bid, "instrument": instrument,
            "role": ("probe" if bid in probes else
                     "control" if bid in controls else
                     "reference" if bid in in_group else "other"),
            "claimed": label(bid, controls), "best_type": best,
            "n_per_type": ";".join(f"{t}={int(sub.tgt.isin({bid_of(x) for x in groups[t]}).sum())}"
                                   for t in SERIES),
            "scores": ";".join(f"{t}={scores[t]:.4f}" for t in SERIES),
            "margin": round(ordered[0] - ordered[1], 4),
            **({"above_null_share": ";".join(f"{t}={above.get(t, float('nan')):.4f}"
                                             for t in SERIES)} if above else {})})
    return pd.DataFrame(rows)


def sibling_means(pairs: pd.DataFrame, probes: list, claims: dict, instrument: str,
                  metric: str) -> pd.DataFrame:
    """The morphological analogue of `17`'s decisive test: the six neurons measured only against
    each other, split by the side the mapper put each on. No reference group, no FAFB -- so it cannot
    inherit either one's choices."""
    p = pairs.copy()
    p["src"] = p.source_bodyId.map(bid_of)
    p["tgt"] = p.target_bodyId.map(bid_of)
    p = p[(p.src.isin(probes)) & (p.tgt.isin(probes)) & (p.src != p.tgt)]
    p[metric] = pd.to_numeric(p[metric], errors="coerce")
    # the claim basis, not `claim_set`: a probe the mapper named twice was settled to one letter by
    # 03, and putting it on both sides would compare a group with itself
    side = {t[-1]: [b for b in probes
                    if t in {x.strip() for x in claims_by_id.get(b, "").split(";") if x.strip()}]
            for t in SERIES}
    rows = []
    for bid, sub in p.groupby("src"):
        row = {"source_bodyId": bid, "instrument": instrument}
        for k, members in side.items():
            v = [float(x) for x in sub[sub.tgt.isin([m for m in members if m != bid])][metric]
                 if pd.notna(x)]
            row[f"vs_{k}"] = round(float(np.mean(v)), 4) if v else float("nan")
        have = {k: v for k, v in row.items() if k.startswith("vs_") and pd.notna(v)}
        row["side"] = max(have, key=have.get)[-1] if have else ""
        row["gap"] = (round(max(have.values()) - sorted(have.values())[-2], 4)
                      if len(have) > 1 else "")
        rows.append(row)
    return pd.DataFrame(rows)


claims_by_id = {}     # bodyId -> the FAFB type the claim sets put it on ("" when it claims nothing)
named_by_mapper = {}  # bodyId -> `16`'s fafb_mapped_type cell, which keeps a double claim visible


def claim_set(body_id: str) -> set:
    """The types the mapper named for one probe, double claim included -- reporting, not partitioning."""
    return {s.strip() for s in str(named_by_mapper.get(str(body_id), "")).split(";") if s.strip()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--frames", default="A,B", help="A (intra male-CNS), B (vs FAFB), or A,B")
    ap.add_argument("--methods", default=",".join(METHODS),
                    help="frame A instruments (vector_v2,nblast)")
    args = ap.parse_args()
    frames = {f.strip().upper() for f in args.frames.split(",") if f.strip()}
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]

    probe, probe_ids, groups, controls, probe_claims = population()
    probes = sorted(probe.bodyId, key=int)
    global claims_by_id, named_by_mapper
    named_by_mapper = {str(r.bodyId): r.fafb_mapped_type for _, r in probe.iterrows()}
    claims_by_id = {b: ";".join(probe_claims.get(str(b), ())) for b in probes}
    print("[18] what the mapper claims for the six: " + "; ".join(
        f"{b}={claims_by_id[b] or 'unclaimed'} (cell names {named_by_mapper[b] or 'nothing'})"
        for b in probes))
    dbl = {b: sorted(claim_set(b)) for b in probes if len(claim_set(b)) > 1}
    if dbl:
        print(f"[18] the mapper named two FAFB types for {len(dbl)} of the six ("
              + ", ".join(f"{b}={'+'.join(v)}" for b, v in sorted(dbl.items(), key=lambda kv: int(kv[0])))
              + "), 03 settled each to the one letter taken as its side, so the sibling contrast stays "
                "a partition")
    subjects = sorted(set(probes) | set(controls) |
                      {b for t in SERIES for b in groups[t]}, key=int)
    print(f"[18] {len(subjects)} male-CNS neurons profiled: 6 probes, "
          f"{len(controls)} controls, {len(subjects) - 6 - len(controls)} reference members")
    targets = fafb_by_type() if "B" in frames else {}

    run_root = be.RAW / "morphology"
    run_root.mkdir(parents=True, exist_ok=True)
    mats, pairs_long, nulls = {}, pd.DataFrame(), {}

    if "A" in frames:
        mats = frame_a(run_root, subjects, args.stamp, methods)
        for method, mat in mats.items():
            melt = mat.reset_index().rename(columns={"index": "source_bodyId"})
            long = melt.melt(id_vars="source_bodyId", var_name="target_bodyId",
                             value_name="score")
            long["metric"] = method
            pairs_long = pd.concat([pairs_long, long], ignore_index=True)

    if "B" in frames:
        q = sorted(set(probes) | set(controls), key=int)
        df, nulls = frame_b(run_root, q, targets, args.stamp)
        df = df.rename(columns={"morph_v2_similarity": "score"}).copy()
        df["metric"] = "cross_v2"
        pairs_long = pd.concat([pairs_long, df[["source_bodyId", "target_bodyId", "score", "metric"]]],
                               ignore_index=True)

    if pairs_long.empty:
        raise SystemExit("[18] nothing was scored")

    # per-group means: frame A's universe is the male-CNS reference groups, frame B's is FAFB's
    summary = []
    for instr, sub in pairs_long.groupby("metric"):
        if instr == "cross_v2":
            summary.append(by_type(sub, {t: targets[t] for t in SERIES}, controls, probes,
                                   "MCNS->FAFB morph_v2", "score",
                                   nulls={str(k): v for k, v in nulls.items()}))
        else:
            summary.append(by_type(sub, groups, controls, probes, f"MCNS morph_{instr}", "score"))
    s = pd.concat([x for x in summary if not x.empty], ignore_index=True)
    s["null_p95"] = s.source_bodyId.map(lambda b: nulls.get(int(b), {}).get("p95", "") if nulls else "")

    sibs = []
    for method in (methods if "A" in frames else []):
        sub = pairs_long[pairs_long.metric == method]
        sibs.append(sibling_means(sub, probes, {}, f"MCNS morph_{method}", "score"))
    sibdf = pd.concat([x for x in sibs if not x.empty], ignore_index=True) if sibs else pd.DataFrame()

    pd.set_option("display.width", 250)
    print("\n[18] per-instrument mean pair similarity to each reference group")
    print(s.sort_values(["instrument", "source_bodyId"]).to_string(index=False))

    cal_rows, verdict = [], []
    for instr, sub in s.groupby("instrument"):
        ctl = sub[sub.role == "control"]
        for claimed, cs in ctl.groupby("claimed"):
            cal_rows.append({"instrument": instr, "claimed_type": claimed,
                             "n_controls": len(cs),
                             "correct": int((cs.best_type == claimed).sum()),
                             "resolution": round(float((cs.best_type == claimed).mean()), 4),
                             "lands": ";".join(f"{t}={int((cs.best_type == t).sum())}"
                                               for t in SERIES)})
        for p_ in probes:
            r = sub[sub.source_bodyId == p_]
            if r.empty:
                continue
            r = r.iloc[0]
            expected = named_by_mapper.get(str(p_), "")
            annotation = (probe[probe.bodyId == p_].custom_annotation.iloc[0]
                          or claims_by_id.get(str(p_), ""))
            verdict.append({"instrument": instr, "bodyId": p_,
                            "instance": probe[probe.bodyId == p_].instance.iloc[0],
                            "mapper": expected, "annotation": annotation,
                            "call": r.best_type, "margin": r.margin, "scores": r.scores,
                            "matches_annotation": r.best_type == annotation})
    cdf = pd.DataFrame(cal_rows)
    vdf = pd.DataFrame(verdict)
    print("\n[18] calibration (does the instrument recover the five claimed placements?)")
    print(cdf.to_string(index=False))
    print("\n[18] verdict")
    print(vdf.to_string(index=False))
    if not sibdf.empty:
        print("\n[18] morphology inside the cluster (each probe vs the B-side and D-side siblings)")
        print(sibdf.to_string(index=False))
    piv = vdf.pivot_table(index=["bodyId", "instance", "annotation"], columns="instrument",
                          values="call", aggfunc="first")
    print("\n[18] call per instrument")
    print(piv.to_string())

    record = be.new_record(f"profiling-smp227-morphology-{args.stamp}")
    pairs_long.to_csv(record / "morph_pairs.csv", index=False)
    s.to_csv(record / "morph_by_type.csv", index=False)
    cdf.to_csv(record / "morph_calibration.csv", index=False)
    vdf.to_csv(record / "morph_verdict.csv", index=False)
    if not sibdf.empty:
        sibdf.to_csv(record / "morph_siblings.csv", index=False)
    man = {
        "stamp": args.stamp, "frames": sorted(frames), "methods": methods,
        "mcns_dataset": MCNS, "fafb_dataset": FAFB,
        "reference_sizes": {t: len(groups[t]) for t in SERIES},
        "fafb_target_sizes": {t: len(targets.get(t, [])) for t in SERIES},
        "controls": {k: v for k, v in sorted(controls.items(), key=lambda x: int(x[0]))},
        "probes": {str(r.bodyId): {"instance": r.instance, "mapper": r.fafb_mapped_type,
                                   "annotation": r.custom_annotation}
                   for _, r in probe.iterrows()},
        "null_p95": {str(k): v for k, v in nulls.items()},
        "calibration": cdf.to_dict("records"), "verdict": verdict,
        "calls_per_instrument": piv.reset_index().to_dict("records"),
        "pairs": int(len(pairs_long)),
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"\n[18] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
