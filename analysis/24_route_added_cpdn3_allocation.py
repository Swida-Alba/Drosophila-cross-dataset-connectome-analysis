#!/usr/bin/env python
"""24: allocate the 26 route-added male-CNS neurons (CB4091, SMP217) to a FAFB s-CPDN3 letter.

Question
    The route population is 245 male-CNS neurons, and 26 of them — `CB4091` (20) and `SMP217` (6) —
    are in it WITHOUT a FAFB clock type: no pair's pool mentions them, and `23` tiers them
    `route_added`. The user's reading is that these 26 came in from **TM VEV's candidates and
    relatives**, and that the connectivity evidence puts them on the **s-CPDN3** series —
    specifically "CB4091 are mostly s-CPDN3C/D", while the two neurons whose backward top-1 is a FAFB
    `CB*` type were looked at and "didn't look like CB4091". Does that hold **bodyId by bodyId**,
    measured against both reference frames the question names — FAFB's own annotated s-CPDN3A–E
    neurons, and the male-CNS neurons the mapper already assigns to them?

Instruments (four, and each is graded before it is allowed a vote)
    1. **male-CNS connectivity, within one volume.** `17`'s board and its calibration, on a
       five-letter series: reference groups = the male-CNS neurons `15` claims for each of
       s-CPDN3A–E, five of each lent out as controls and removed from their own group, the 26 probes
       as single-member groups. DROCAT `comparison.profile_comparator.ConnectivityProfileComparer`
       with `17.PARAMS` unchanged, so the two runs are like-for-like. A probe is called by the
       likelihood of its 30-cell vote pattern under the **control** argmax distributions
       (`17.calibration` + `17.call_probes`), not by a plurality.
    2. **morphology, two frames.** `18`'s frame A (`morphology_comparison.MorphologyProfileComparer`,
       `vector_v2` and `nblast`, intra male-CNS) and frame B (`comparison.morph_cross_dataset`
       fetch → transform → score → seeded null baselines) against **FAFB's own** s-CPDN3A–E neurons.
       Each instrument must put a known control on its own type better than chance (1/5 here) before
       it votes; `18`'s SMP227 run is why this gate exists — its `nblast` was a pure attractor for C
       and its `vector_v2` was D-blind, and both would have voted confidently.
    3. **TM VEV's own bodyId-level reads**, from BOTH `family` generations of the FAFB→male-CNS route
       (`20260928_020058` on `8bd99e6`, and the 2026-10-03 `family_curated` cell on `5c6b4fe`):
       `expansion/target_matches.csv` (primary FAFB source type, jaccard, rank_union,
       `primary_in_branch`, `morph_v2_similarity`, bar kind), `gap_fill/gap_fill_dedup.csv`
       (`dedup_category`, `backward_top1_source_type`, evidence), `gap_fill_levels.csv`,
       `expansion/out_map_expansion.csv` (which FAFB clock types reach each probe, and their ranks),
       `expansion/relatives.csv` and `validation/examinees.csv`. This is the instrument the question
       is about, so it is read as data rather than remembered: the two `CB*` top-1 rows are pulled
       out and scored against the alternatives, not accepted or dismissed by eye.
       **Its two generations must agree, and they do** — same type census for all 26.
    4. **the probes' own structure.** `17.coherence` run once per type: are the 20 CB4091 one
       connectivity unit, and the 6 SMP217 another, measured against the reference groups' internal
       means? A type that is not internally coherent cannot be allocated as a block, only per neuron.

What a vote is NOT
    A FAFB `CB*` type is **not** one of AGENTS.md §0's 21 clock types, so it can never be an
    allocation: it is recorded as counter-evidence against the s-CPDN3 call, and the script refuses
    to emit a `allocated` value outside the 21. Nothing here touches a claim set: `03`'s basis is
    untouched, B stays 204, and adopting any of these allocations is a separate decision that
    cascades `03 → 15 → 16 → 23` and deck pages 3–4.

Inputs
    `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23` — the ONLY place the
    26 are enumerated: `16`'s 219-row table cannot contain them, and `15`'s pair file names neither
    type in any column), `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` (`15`, the reference blocks),
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` (FAFB membership by `type` — `additional_type(s)`
    carries no CPDN3 value, measured), the two `family` run folders, and the adopted FAFB scene
    `…/MCNS_candidate_CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/plot-3d_…-CB4091_homolog_candidates/`
    whose 7 CB types the user inspected (it was adopted into `FAFB-to-MCNS/TM VEV/` and `25` moved it).

Outputs
    `data/processed/<producer>-cpdn3-allocation-<stamp>/{allocation.csv, connectivity_cells.csv,
      connectivity_calibration.csv, connectivity_calls.csv, coherence_<TYPE>.csv,
      morphology_by_type.csv, morphology_calibration.csv, tmvev_evidence.csv, tmvev_cb_top1.csv}`
    `records/<date>_<producer>-route-added-cpdn3-allocation/{allocation_manifest.json,
      provenance.json}`

Versions
    source `flywire_FAFB_v783`, target `male-cns:v1.0`, mode `exact`, series s-CPDN3A–E. Reuse rather
    than restatement: `17` and `18` are imported and their `SERIES`/`PROBE_TYPE` module constants
    rebound to this question, exactly as `22` imports `12.build_sheet`. DROCAT side:
    `ConnectivityProfileComparer` (`src/comparison/profile_comparator.py:10146`),
    `MorphologyProfileComparer` (`src/morphology_comparison.py:187`),
    `morph_cross_dataset.{fetch_source_skeletons:387, transform_queries:450, score_pairs:505,
    null_baselines:727}`.

Usage: python analysis/24_route_added_cpdn3_allocation.py [--stamp NAME] [--controls 5]
       [--frames A,B] [--skip-conn DIR] [--skip-morph DIR] [--evidence-only]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SERIES = ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E")
PROBE_TYPES = ("CB4091", "SMP217")
EXPECT_PROBES = {"CB4091": 20, "SMP217": 6}
ROUTE_CSV = "data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv"
CLAIM_CSV = "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv"
CELL_GLOB = "*/TM VEV/type-map-validation_FAFB_to_MCNS_family*"
#: the scene was adopted into `FAFB-to-MCNS/TM VEV/` and `25` moved it into the pack on
#: 2026-10-03, so it is found by name under `data/` rather than by one address -- a pointer that
#: knows only one home becomes a dead link the day the folder moves
SCENE_NAME = "plot-3d_*-CB4091_homolog_candidates"
DATASET = "male-cns:v1.0"
FAFB = "flywire_FAFB_v783"
SMOOTHING = 0.5
CHANCE = 1.0 / len(SERIES)      # a five-class argmax is worth nothing at <= 0.20


def ids(cell):
    return {s.strip() for s in str(cell).split(";") if s.strip()}


def load_sibling(name: str):
    """Import `17`/`18` for their scoring functions, then rebind the question constants."""
    p = be.ANALYSIS / name
    spec = importlib.util.spec_from_file_location(name[:2], p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    mod.SERIES = SERIES
    return mod


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probes_of() -> pd.DataFrame:
    pr = pd.read_csv(be.PROJECT / ROUTE_CSV, dtype=str, keep_default_na=False)
    pr = pr[pr.mapper_status == "route_added"].copy()
    got = dict(pr.type.value_counts())
    if got != EXPECT_PROBES:
        raise SystemExit(f"[24] route_added census is {got}, expected {EXPECT_PROBES}")
    if (pr.fafb_mapped_type != "").any():
        raise SystemExit("[24] a route_added neuron carries a mapped type -- 23 and this "
                         "instrument disagree about what is unclaimed")
    return (pr.assign(_b=pr.bodyId.astype(int)).sort_values(["type", "_b"])
              .drop(columns="_b").reset_index(drop=True))


def boards(controls_per_type: int, probe_ids: set):
    """Reference groups (claim blocks minus controls, and minus nothing else -- the probes are
    already outside them, which is asserted), plus controls, plus the probes as single-member groups."""
    m = pd.read_csv(be.PROJECT / CLAIM_CSV, dtype=str, keep_default_na=False)
    groups, controls, owner = {}, {}, {}
    for t in SERIES:
        claimed = sorted({i for _, x in m[m.source_type == t].iterrows()
                          for i in ids(x.claimed_body_ids)}, key=int)
        if not claimed:
            raise SystemExit(f"[24] no male-CNS neurons are claimed for {t}")
        ctl = [b for b in claimed if b not in probe_ids][:controls_per_type]
        members = [b for b in claimed if b not in set(ctl)]
        if len(members) < controls_per_type:
            raise SystemExit(f"[24] {t}: only {len(members)} held-out members left")
        groups[t] = members
        for b in ctl:
            controls[b] = t
        for b in members:
            owner[b] = t
    q = [list(x) for x in (["ref_" + t, groups[t]] for t in SERIES)]
    q += [[f"ctrl_{b}", [int(b)]] for b in sorted(controls, key=int)]
    q += [[f"probe_{b}", [int(b)]] for b in sorted(probe_ids, key=int)]
    return groups, controls, owner, q


def run_connectivity(boards_q, out_root: Path, m17, skip: str | None, stamp: str) -> Path:
    if skip:
        d = Path(skip).expanduser().resolve()
        if not d.is_dir():
            raise SystemExit(f"[24] --skip-conn is not a folder: {d}")
        print(f"[24] re-reading existing connectivity run {d.name}")
        return d
    out_root.mkdir(parents=True, exist_ok=True)
    print(f"[24] connectivity: dataset={DATASET} params={m17.PARAMS} groups={len(boards_q)}")
    before = {p.name for p in out_root.glob("profiling_*") if p.is_dir()}
    be.use_drocat()
    from comparison.profile_comparator import ConnectivityProfileComparer
    cmp = ConnectivityProfileComparer(query=boards_q, dataset=DATASET, aggregation_level="custom",
                                      output_dir=str(out_root), generate_heatmaps=False,
                                      show_figures=False, verbose=True, **m17.PARAMS)
    res = cmp.run()
    return m17.find_run_dir(out_root, before, res, stamp)


def run_morphology(m18, subjects, probes, controls, targets, groups, out_root: Path,
                   frames, methods, stamp, skip, save_dir: Path):
    """`18`'s two frames, over this board. Frame A = intra male-CNS, frame B = vs FAFB's own A-E.

    The pair matrix and the null baselines are persisted into `save_dir`, because scoring is the
    minutes-long stage (skeleton/vector cache warm-up, then O(N^2) NBLAST) and the scoring code above
    it is what gets iterated -- the same reuse `17 --skip-run` exists for.
    """
    if skip:
        d = Path(skip).expanduser().resolve()
        f, nf = d / "morph_pairs_long.csv", d / "morph_nulls.json"
        if not f.is_file():
            raise SystemExit(f"[24] --skip-morph folder has no morph_pairs_long.csv: {f}")
        nulls = json.loads(nf.read_text(encoding="utf-8")) if nf.is_file() else {}
        print(f"[24] re-reading morphology pairs from {d.name} "
              f"({sum(1 for _ in open(f)) - 1} pair rows, {len(nulls)} null baselines)")
        return (pd.read_csv(f, dtype={"source_bodyId": str, "target_bodyId": str}),
                {int(k): v for k, v in nulls.items()})
    out_root.mkdir(parents=True, exist_ok=True)
    pairs, nulls = [], {}
    if "A" in frames:
        for method, mat in m18.frame_a(out_root, subjects, stamp, methods).items():
            long = (mat.reset_index().rename(columns={"index": "source_bodyId"})
                        .melt(id_vars="source_bodyId", var_name="target_bodyId", value_name="score"))
            long["metric"] = method
            pairs.append(long[["source_bodyId", "target_bodyId", "score", "metric"]])
    if "B" in frames:
        q = sorted(set(probes) | set(controls), key=int)
        df, nulls = m18.frame_b(out_root, q, targets, stamp)
        df = df.rename(columns={"morph_v2_similarity": "score"}).copy()
        df["metric"] = "cross_v2"
        pairs.append(df[["source_bodyId", "target_bodyId", "score", "metric"]])
    if not pairs:
        raise SystemExit("[24] no morphology frame was run")
    pairs_long = pd.concat(pairs, ignore_index=True)
    pairs_long.to_csv(save_dir / "morph_pairs_long.csv", index=False)
    (save_dir / "morph_nulls.json").write_text(json.dumps({str(k): v for k, v in nulls.items()},
                                                           indent=1), encoding="utf-8")
    return pairs_long, nulls


def tmvev_cells() -> list[Path]:
    """Every FAFB->male-CNS `family` cell that wrote a target_matches, from BOTH folder shapes.

    `11`'s lesson (`AGENTS.md` section 7): a discovery that enumerates directories by name is the
    wrong shape, so both the docked `<direction>/TM VEV/` cells and the 2026-10-03 grid's
    `full-map TM VEV/` cells are globbed, and the discovery set is printed.
    """
    root = be.TYPE_MAPPING
    found = sorted({p for pat in ("*/TM VEV/type-map-validation_FAFB_to_MCNS_family*",
                                  "full-map TM VEV/type-map-validation_FAFB_to_MCNS_family*")
                    for p in root.glob(pat)
                    if p.is_dir() and (p / "expansion" / "target_matches.csv").is_file()},
                   key=lambda p: p.name)
    skipped = sorted({p.name for pat in ("*/TM VEV/type-map-validation_FAFB_to_MCNS_family*",
                                         "full-map TM VEV/type-map-validation_FAFB_to_MCNS_family*")
                      for p in root.glob(pat) if p.is_dir()} - {p.name for p in found})
    print(f"[24] family cells with a target_matches ({len(found)}): " +
          ", ".join(f"{p.parent.parent.name}/{p.name}" for p in found))
    if skipped:
        print(f"[24]   skipped for no expansion/target_matches.csv: {', '.join(skipped)}")
    if len(found) < 2:
        raise SystemExit(f"[24] need at least two family generations to cross-check, found "
                         f"{len(found)}")
    return found


def parse_window(cell: str) -> list:
    """`target_matches.backward_topN_union` — the run's own union window.

    Per the report's glossary: "the hover list is the UNION of the top-3 hits by rank_union and the
    top-3 by jaccard (deduped, listed in chain order)". Records are
    `<rank within its own source type>|<window position>|<source bodyId>|<source type>|<rank_union>|<jaccard>|<in_branch>`.
    """
    out = []
    for rec in str(cell).split(";"):
        f = rec.split("|")
        if len(f) >= 7 and f[3]:
            try:
                out.append({"pos": int(f[1]), "source_bodyId": f[2], "source_type": f[3],
                            "rank_union": float(f[4]), "jaccard": float(f[5]),
                            "in_branch": f[6] == "1"})
            except ValueError:
                continue
    return out


def window_evidence(w: list) -> dict:
    """The user's evidence rule: the top-3 by jaccard AND the top-3 by rank_union decide the letter,
    and a positive rank_union is what makes the call strong rather than merely ranked.
    """
    top_ru = sorted(w, key=lambda d: -d["rank_union"])[:3]
    top_jc = sorted(w, key=lambda d: -d["jaccard"])[:3]
    win = top_ru + [h for h in top_jc if h not in top_ru]
    clock = [h for h in win if h["source_type"] in SERIES]
    tally = Counter(h["source_type"] for h in clock)
    letter = max(tally, key=lambda t: (tally[t], -SERIES.index(t))) if tally else ""
    best_ru = max((h["rank_union"] for h in win), default=float("nan"))
    return {"window_n": len(win),
            "window_letters": ";".join(f"{h['source_type']}ru={h['rank_union']:+.3f}"
                                       f"j={h['jaccard']:.3f}{'ib' if h['in_branch'] else ''}"
                                       for h in win),
            "top3_by_rank_union": ";".join(f"{h['source_type']}({h['rank_union']:+.3f})" for h in top_ru),
            "top3_by_jaccard": ";".join(f"{h['source_type']}({h['jaccard']:.3f})" for h in top_jc),
            "window_call": letter,
            "window_best_rank_union": round(best_ru, 4) if best_ru == best_ru else "",
            "window_strong": "yes" if best_ru > 0 else "no",
            "window_non_clock": ";".join(sorted({h["source_type"] for h in win
                                                 if h["source_type"] not in SERIES})),
            "window_clock_in_branch": sum(1 for h in clock if h["in_branch"])}


def tmvev_rows(cell: Path, pr: pd.DataFrame, generation: str) -> pd.DataFrame:
    tm = pd.read_csv(cell / "expansion/target_matches.csv", dtype=str, keep_default_na=False)
    gd = pd.read_csv(cell / "gap_fill/gap_fill_dedup.csv", dtype=str, keep_default_na=False)
    gl = pd.read_csv(cell / "gap_fill/gap_fill_levels.csv", dtype=str, keep_default_na=False)
    om = pd.read_csv(cell / "expansion/out_map_expansion.csv", dtype=str, keep_default_na=False)
    idset = set(pr.bodyId)
    tm = tm[tm.target_bodyId.isin(idset)]
    gd = gd[gd.target_bodyId.isin(idset)]
    gl = gl[gl.target_bodyId.isin(idset)]
    om = om[om.target_bodyId.isin(idset)]
    if len(tm) != len(pr):
        raise SystemExit(f"[24] {generation}: target_matches has {len(tm)} of the 26 probes")
    rows = []
    for _, p_ in pr.iterrows():
        b = p_.bodyId
        t = tm[tm.target_bodyId == b].iloc[0]
        g = gd[gd.target_bodyId == b]
        l = gl[gl.target_bodyId == b]
        reach = Counter(om[om.target_bodyId == b].source_type)
        best = om[om.target_bodyId == b].copy()
        best["jr"] = pd.to_numeric(best.jaccard_rank, errors="coerce")
        best = best.sort_values(["jr", "jaccard"], ascending=[True, False]).head(1)
        rows.append({
            "generation": generation, "bodyId": b, "type": p_.type, "instance": p_.instance,
            "pool_category": t.pool_category, "primary_source_type": t.primary_source_type,
            "primary_jaccard": t.primary_jaccard, "primary_rank_union": t.primary_rank_union,
            "primary_in_branch": t.primary_in_branch, "morph_v2_similarity": t.morph_v2_similarity,
            "morph_bar_kind": t.morph_bar_kind, **window_evidence(parse_window(t.backward_topN_union)),
            "dedup_category": ";".join(sorted(set(g.dedup_category))) if len(g) else "",
            "backward_top1_source_type": ";".join(sorted(set(g.backward_top1_source_type))),
            "backward_evidence": ";".join(sorted(set(g.backward_evidence))),
            "fill_level": ";".join(sorted(set(l.level))),
            "n_clock_sources_reaching": sum(v for k, v in reach.items() if k in SERIES),
            "clock_sources_reaching": ";".join(f"{k}={v}" for k, v in sorted(reach.items())),
            "best_clock_source": best.iloc[0].source_type if len(best) else "",
            "best_clock_jaccard": best.iloc[0].jaccard if len(best) else "",
        })
    return pd.DataFrame(rows)


def cb_top1_detail(cell: Path, ev: pd.DataFrame) -> pd.DataFrame:
    """The neurons whose backward top-1 is a FAFB CB* rather than a clock type -- the rows the user
    looked at. Pulled with the FAFB ids and the rival s-CPDN3 scores on the same row."""
    hits = ev[~ev.backward_top1_source_type.isin(SERIES) & (ev.backward_top1_source_type != "")]
    rows = []
    om = pd.read_csv(cell / "expansion/out_map_expansion.csv", dtype=str, keep_default_na=False)
    rel = pd.read_csv(cell / "expansion/relatives.csv", dtype=str, keep_default_na=False)
    ex = pd.read_csv(cell / "validation/examinees.csv", dtype=str, keep_default_na=False)
    for _, r in hits.iterrows():
        sub = om[om.target_bodyId == r.bodyId]
        rows.append({
            "bodyId": r.bodyId, "type": r.type, "instance": r.instance,
            "backward_top1_source_type": r.backward_top1_source_type,
            "backward_top1_in_branch": "False", "fill_level": r.fill_level,
            "clock_sources_in_out_map": ";".join(f"{k}" for k in sorted(set(sub.source_type))),
            "n_out_map_rows": len(sub),
            "best_clock_jaccard": r.best_clock_jaccard, "best_clock_source": r.best_clock_source,
            "relative_branches": ";".join(sorted({f"{x.query}:{x.target_type}" for _, x in
                                                  rel[rel.ahead_target_bodyId == r.bodyId].iterrows()})),
            "examinee_rows": int((ex.ahead_target_bodyId == r.bodyId).sum())
            if "ahead_target_bodyId" in ex.columns else 0,
        })
    return pd.DataFrame(rows)


def morph_to_vote_frame(morph: pd.DataFrame) -> pd.DataFrame:
    """Re-label `18`'s per-instrument means into `17`'s cell schema, so the SAME likelihood machinery
    that handles connectivity's D-reads-as-C bias handles morphology's.

    A raw argmax is not a vote here: `18`'s SMP227 run found `vector_v2` D-blind and `nblast` a pure
    attractor for C, and both would have voted confidently. Scoring each probe's pattern of argmaxes
    against the distribution the CONTROLS produced is what makes a narrow win readable.
    """
    rows = []
    for _, r in morph.iterrows():
        if r.role not in ("probe", "control"):
            continue
        vals = dict(s.split("=") for s in str(r.scores).split(";"))
        rows.append({"bodyId": str(r.source_bodyId), "role": r.role,
                     "true_type": r.claimed if r.role == "control" else "",
                     "view": r.instrument, "metric": "morph_mean", "direction": "both",
                     "best_match": r.best_type,
                     "scores": ";".join(f"{t}={float(vals[t]):.4f}" for t in SERIES),
                     "margin": r.margin, "spread": 0.0})
    return pd.DataFrame(rows)


def pooled_likelihood(calls: pd.DataFrame, cal: pd.DataFrame, views) -> pd.DataFrame:
    """Pool every calibrated view into ONE log-likelihood per letter, instead of counting argmaxes.

    `17` scores each view separately and then requires the views to agree. Counting argmaxes across
    views is NOT the same thing and it breaks here: TM VEV contributes three columns
    (`primary_source_type`, `backward_top1_source_type`, `best_clock_source`) that are three views of
    ONE backward scan, so an unweighted count lets a single instrument hold three votes and out-shout
    the calibration. The pooled statistic is `17`'s formula summed over views:

        LL(letter) = sum over views of sum over observed argmaxes t of  count[t] * log p(view, letter, t)

    where p is the distribution the CONTROLS of that letter produced. A C plurality is discounted
    against the measured rate at which a known D answers C, which is the whole point.
    """
    rows = []
    pool = cal.set_index(["view", "claimed_type"])
    for bid, sub in calls.groupby("bodyId"):
        ll = {}
        for t in SERIES:
            tot = 0.0
            for _, c in sub.iterrows():
                if c["view"] not in views:
                    continue
                counts = dict(kv.split("=") for kv in str(c.votes).split(";"))
                for argmax, n in counts.items():
                    # 17 labels a vote by `type.split('-')[-1]`, so 'CPDN3A', and its calibration
                    # columns are p_CPDN3A -- the two must be keyed the same way or every lookup misses
                    try:
                        p = float(pool.loc[(c["view"], t), f"p_{argmax}"])
                    except KeyError:
                        continue
                    tot += int(n) * np.log(p)
            ll[t] = tot
        order = sorted(ll, key=ll.get, reverse=True)
        rows.append({"bodyId": bid, "stat_call": order[0],
                     "stat_margin_vs_next": round(ll[order[0]] - ll[order[1]], 3),
                     "stat_margin_vs_third": round(ll[order[0]] - ll[order[2]], 3) if len(order) > 2 else "",
                     "logll": ";".join(f"{t}={ll[t]:.3f}" for t in SERIES)})
    return pd.DataFrame(rows)


def letter_precision(cal: pd.DataFrame) -> pd.DataFrame:
    """Of the reads the instrument ANSWERED with a letter, how many were right — the statistic that
    decides how a call may be read, where `resolution` (right-answer rate per true letter) does not.

    A D-blind meter and a D-honest one can share a resolution; only precision separates "this letter
    is trustworthy when it appears" from "this letter is where the instrument puts everything".
    Counts come from n_reads x p_<letter>, so this is the control distribution read the other way.
    """
    rows = []
    for view, sub in cal.groupby("view"):
        called = {t: 0.0 for t in SERIES}
        right = {t: 0.0 for t in SERIES}
        for _, r in sub.iterrows():
            n = int(r.n_reads)
            for t in SERIES:
                share = float(r[f"p_{t.split('-')[1]}"])
                called[t] += n * share
                if t == r.claimed_type:
                    right[t] += n * share
        for t in SERIES:
            rows.append({"view": view, "letter": t, "reads_answered": round(called[t], 1),
                         "precision": round(right[t] / called[t], 4) if called[t] else "",
                         "resolution_mean": round(float(sub[sub.claimed_type == t].resolution.mean()), 4)
                         if (sub.claimed_type == t).any() else ""})
    return pd.DataFrame(rows)


def allocate(calls: pd.DataFrame, cal: pd.DataFrame, ev_latest: pd.DataFrame,
             ev_prev: pd.DataFrame, usable_note: dict, views) -> pd.DataFrame:
    """One row per probe: the pooled statistical call, the user's window rule beside it, and the
    independent-instrument votes.

    `fafb_window_call` is the evidence rule the article's claim came from — the union window of
    top-3 by rank_union and top-3 by jaccard, majority letter among clock types, **strong only when a
    window member's rank_union is positive**. `allocated` stays the pooled-likelihood call over the
    four calibrated instruments. Both are published because the two frames disagree; neither is
    averaged into the other.
    """
    stat = (pooled_likelihood(calls, cal, views).set_index("bodyId")
            if len(calls) and len(cal) and views else pd.DataFrame())
    rows = []
    for bid in ev_latest.bodyId:
        L = ev_latest[ev_latest.bodyId == bid].iloc[0]
        P = ev_prev[ev_prev.bodyId == bid]
        # TM VEV is ONE instrument: its three columns are one backward scan read three ways
        tm = L.primary_source_type if L.primary_source_type in SERIES else L.best_clock_source
        votes = {"tmvev": tm, "tmvev_backward_top1": L.backward_top1_source_type}
        cc = calls[calls.bodyId.astype(str) == str(bid)] if len(calls) else pd.DataFrame()
        notes, bf = [], {}
        for _, c in cc.iterrows():
            votes[f"call_{c['view']}"] = c["call"]
            notes.append(f"{c['view']} logBF={c.logBF_vs_next:.2f}")
            bf[c["call"]] = bf.get(c["call"], 0.0) + float(c.logBF_vs_next)
        if bid in stat.index:
            votes["POOLED_stat"] = stat.loc[bid, "stat_call"]
        # the grade counts only INDEPENDENT instruments: the pooled statistic is derived from these
        # same argmax patterns, so letting it vote for itself would grade 1/1 and prove nothing
        clock = {k: v for k, v in votes.items()
                 if v in SERIES and k not in ("tmvev_backward_top1", "POOLED_stat")}
        top = stat.loc[bid, "stat_call"] if bid in stat.index else ""
        tally = Counter(clock.values())
        n_agree = sum(1 for v in clock.values() if v == top)
        others = sorted(set(clock.values()) - {top})
        non_clock = sorted({v for k, v in votes.items() if v and v not in SERIES})
        agree = ("unanimous" if n_agree == len(clock)
                 else "majority" if n_agree * 2 > len(clock) else
                 "supported" if n_agree == 2 else "weak")
        gen = "" if P.empty else ("same" if P.iloc[0].primary_source_type == top
                                  else f"TM VEV said {P.iloc[0].primary_source_type} on 09-28 too")
        rows.append({
            "bodyId": bid, "type": L.type, "instance": L.instance,
            "allocated": top, "grade": f"{agree} {n_agree}/{len(clock)}",
            "fafb_window_call": L.window_call, "window_strong": L.window_strong,
            "window_best_rank_union": L.window_best_rank_union,
            "frames_agree": "" if not (top and L.window_call) else
                            ("agree" if top == L.window_call else "DISAGREE"),
            "window_top3_by_rank_union": L.top3_by_rank_union,
            "window_top3_by_jaccard": L.top3_by_jaccard,
            "window_all": L.window_letters,
            "window_non_clock": L.window_non_clock,
            "window_clock_in_branch": L.window_clock_in_branch,
            "stat_margin_vs_next": stat.loc[bid, "stat_margin_vs_next"] if bid in stat.index else "",
            "stat_margin_vs_third": stat.loc[bid, "stat_margin_vs_third"] if bid in stat.index else "",
            "logll": stat.loc[bid, "logll"] if bid in stat.index else "",
            "votes": ";".join(f"{k}={v}" for k, v in sorted(votes.items())),
            "argmax_votes": ";".join(f"{k}={v}" for k, v in sorted(clock.items())),
            "bf_by_argmax": ";".join(f"{k}={v:.2f}" for k, v in sorted(bf.items())),
            "rival_letters": ";".join(others),
            "non_clock_top_matches": ";".join(non_clock),
            "fill_level": L.fill_level, "dedup_category": L.dedup_category,
            "primary_jaccard": L.primary_jaccard, "primary_rank_union": L.primary_rank_union,
            "primary_in_branch": L.primary_in_branch, "morph_v2_similarity": L.morph_v2_similarity,
            "morph_bar_kind": L.morph_bar_kind,
            "clock_sources_reaching": L.clock_sources_reaching,
            "cross_generation": gen, "notes": "; ".join(notes),
            "excluded_instruments": ";".join(sorted(usable_note.get("excluded", []))),
        })
    out = pd.DataFrame(rows)
    bad = out[~out.allocated.isin(list(SERIES) + [""])]
    if len(bad):
        raise SystemExit(f"[24] an allocation left AGENTS.md §0's 21 clock types: {bad.bodyId.tolist()}")
    return out


def main() -> int:
    global SERIES, CHANCE
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--controls", type=int, default=5)
    ap.add_argument("--letters", default=",".join(x[-1] for x in SERIES),
                    help="which s-CPDN3 letters are in the candidate set. The question as asked is "
                         "A-D; E is included by default because leaving a real possibility out is a "
                         "hidden constraint, and the A-D reading is run separately as a sensitivity")
    ap.add_argument("--frames", default="A,B")
    ap.add_argument("--methods", default="vector_v2,nblast")
    ap.add_argument("--skip-conn", default=None, metavar="DIR")
    ap.add_argument("--skip-morph", default=None, metavar="DIR")
    ap.add_argument("--evidence-only", action="store_true",
                    help="read the TM VEV evidence and write nothing else -- no DROCAT run")
    args = ap.parse_args()
    picked = tuple(f"s-CPDN3{x.strip()}" for x in args.letters.split(",") if x.strip())
    missing = [p for p in picked if p not in SERIES]
    if missing or not picked:
        raise SystemExit(f"[24] --letters must be a subset of A-E, got {args.letters}")
    SERIES, CHANCE = picked, 1.0 / len(picked)
    frames = {f.strip().upper() for f in args.frames.split(",") if f.strip()}
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]

    print(f"[24] stamp={args.stamp} series={SERIES} chance={CHANCE:.3f} probes={EXPECT_PROBES} "
          f"controls/letter={args.controls}")
    pr = probes_of()
    probe_ids = set(pr.bodyId)
    groups, controls, owner, board = boards(args.controls, probe_ids)
    board_size = sum(len(v) for v in groups.values()) + len(controls) + len(probe_ids)
    print(f"[24] reference blocks " + ", ".join(f"{t}={len(groups[t])}+ctl" for t in SERIES) +
          f" | controls {len(controls)} | probes {len(probe_ids)} | board {board_size} neurons")
    for t in SERIES:
        inter = probe_ids & set(groups[t])
        if inter:
            raise SystemExit(f"[24] {t}: probes inside the reference group {sorted(inter)}")

    cells = tmvev_cells()
    # the curated-basis cells are the two generations of ONE measurement; a `_full_` cell is a
    # different scope, so it is tabulated for the scope effect but never used as the basis
    curated = [c for c in cells if "_full_" not in c.name]
    latest, prev = curated[-1], curated[0]
    gen_latest, gen_prev = latest.name, prev.name
    ev_all = {c.name: tmvev_rows(c, pr, c.name) for c in cells}
    for name, e in ev_all.items():
        scope = "full" if "_full_" in name else "curated"
        print(f"[24] primary FAFB source type, {scope} cell {name}: "
              f"{dict(Counter(e.primary_source_type))}")
    ev_latest, ev_prev = ev_all[latest.name], ev_all[prev.name]
    moved = (ev_latest.set_index("bodyId").primary_source_type !=
             ev_prev.set_index("bodyId").primary_source_type).sum()
    print(f"[24] TM VEV generations {gen_prev} vs {gen_latest}: primary FAFB type differs for "
          f"{moved} of {len(pr)} probes")
    census = Counter(ev_latest.primary_source_type)
    print(f"[24] primary FAFB source type census: {dict(census)}")
    cb = cb_top1_detail(latest, ev_latest)
    print(f"[24] non-clock backward top-1: {len(cb)} neuron(s) -- " +
          ", ".join(f"{r.bodyId} {r.instance} -> {r.backward_top1_source_type}"
                    for _, r in cb.iterrows()))

    out_dir = be.PROCESSED / f"{be.PRODUCER}-cpdn3-allocation-{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-route-added-cpdn3-allocation")
    out_dir.mkdir(parents=True, exist_ok=True)
    calls = morph = morph_cal = cal = pd.DataFrame()
    cal_all, views_all = pd.DataFrame(), []
    coherence = {}
    usable_note = {"excluded": [], "voting": []}

    if not args.evidence_only:
        m17, m18 = load_sibling("17_smp227_connectivity_check.py"), \
                   load_sibling("18_smp227_morphology_check.py")
        run_dir = run_connectivity(board, be.RAW / "profiling", m17, args.skip_conn, args.stamp)
        df, written, dup = m17.parse_matrices(run_dir, sorted(probe_ids, key=int), controls,
                                              {t: [str(b) for b in v] for t, v in groups.items()})
        cells_tbl = m17.cell_table(df)
        cal = m17.calibration(df)
        conn_calls = m17.call_probes(df, cal)
        cells_tbl.to_csv(out_dir / "connectivity_cells.csv", index=False)
        cal.to_csv(out_dir / "connectivity_calibration.csv", index=False)
        conn_calls.to_csv(out_dir / "connectivity_calls.csv", index=False)
        print(f"[24] connectivity matrices per view: {written}")
        if dup:
            print(f"[24] type_avg vs pair_mean: max |diff| {dup['max_abs_difference']:.2e} "
                  f"-> duplicate, not a third view")
        print("[24] connectivity calibration: where a CONTROL's argmax lands, per view "
              "(this is what makes a C vote readable against D)")
        print(cal.to_string(index=False))
        for t in PROBE_TYPES:
            ids_t = sorted(pr[pr.type == t].bodyId, key=int)
            cdf = m17.coherence(run_dir, ids_t, {k: [str(b) for b in v]
                                                 for k, v in groups.items()})
            coherence[t] = cdf
            # 17 names its own probe column after its probe type, so read the column that is not
            # a metric/dimension and is not a ref-group internal
            cols = [c for c in cdf.columns if c.endswith("_internal") and not c.startswith("ref_")]
            med = float(np.nanmedian(cdf[cols[0]])) if cols and len(cdf) else float("nan")
            refs = {c: float(np.nanmedian(cdf[c])) for c in cols if c not in (cols[0],)}
            print(f"[24] coherence {t}: own internal median {med:.4f} over {len(cdf)} cells; "
                  f"reference internals {refs}")
            cdf.to_csv(out_dir / f"coherence_{t}.csv", index=False)

        subjects = sorted(set(probe_ids) | set(controls) |
                          {b for t in SERIES for b in groups[t]}, key=int)
        targets = m18.fafb_by_type() if "B" in frames else {}
        pairs, nulls = run_morphology(m18, subjects, sorted(probe_ids, key=int), controls, targets,
                                      groups, be.RAW / "morphology", frames, methods, args.stamp,
                                      args.skip_morph, out_dir)
        summary = []
        for instr, sub in pairs.groupby("metric"):
            if instr == "cross_v2":
                summary.append(m18.by_type(sub, {t: targets[t] for t in SERIES}, controls,
                                           sorted(probe_ids, key=int), "MCNS->FAFB morph_v2", "score",
                                           nulls={str(k): v for k, v in nulls.items()}))
            else:
                summary.append(m18.by_type(sub, groups, controls, sorted(probe_ids, key=int),
                                           f"MCNS morph_{instr}", "score"))
        morph = pd.concat([x for x in summary if not x.empty], ignore_index=True)
        morph.to_csv(out_dir / "morphology_by_type.csv", index=False)
        # an instrument is credited only against chance AND against collapse on one letter
        rows = []
        for instr, sub in morph[morph.role == "control"].groupby("instrument"):
            lands = Counter(sub.best_type)
            rows.append({"instrument": instr, "n_controls": len(sub),
                         "correct": int((sub.best_type == sub.claimed).sum()),
                         "resolution": round(float((sub.best_type == sub.claimed).mean()), 4),
                         "chance": round(CHANCE, 4),
                         "largest_landing": max(lands.values()) / max(len(sub), 1),
                         "lands": ";".join(f"{x}={lands.get(x, 0)}" for x in SERIES)})
        morph_cal = pd.DataFrame(rows)
        morph_cal.to_csv(out_dir / "morphology_calibration.csv", index=False)
        print("\n[24] morphology calibration (chance for 5 letters is "
              f"{CHANCE:.2f}; collapse on one letter is an attractor, not an instrument)")
        print(morph_cal.to_string(index=False))
        # an instrument is credited only well above chance AND against collapse on one letter:
        # 0.24 against a 0.20 floor is a coin toss with a C preference, not a measurement
        usable_note["excluded"] = [r.instrument for _, r in morph_cal.iterrows()
                                   if r.resolution < 1.5 * CHANCE or r.largest_landing >= 0.5]
        vote = morph_to_vote_frame(morph[~morph.instrument.isin(usable_note["excluded"])])
        mcal = m17.calibration(vote)
        calls = pd.concat([conn_calls, m17.call_probes(vote, mcal)], ignore_index=True)
        cal_all = pd.concat([cal, mcal], ignore_index=True)
        views_all = sorted(set(calls.view))
        cal_all.to_csv(out_dir / "calibration_pooled.csv", index=False)
        prec = letter_precision(cal_all)
        prec.to_csv(out_dir / "letter_precision.csv", index=False)
        print("\n[24] PRECISION per letter (of the reads answering X, how many were truly X) -- "
              "this is how a call may be read, resolution cannot say that")
        print(prec.pivot_table(index="view", columns="letter", values="precision").to_string())
        mcal.to_csv(out_dir / "morphology_likelihood.csv", index=False)
        usable_note["voting"] = sorted(set(calls.view))
        print("\n[24] instruments casting a calibrated vote: "
              f"{', '.join(usable_note['voting']) or 'none'}"
              + (f" | excluded: {', '.join(usable_note['excluded'])}"
                 if usable_note["excluded"] else ""))
        out = allocate(calls, cal_all, ev_latest, ev_prev, usable_note, views_all)
    else:
        out = allocate(calls, cal, ev_latest, ev_prev, usable_note, [])

    out.to_csv(out_dir / "allocation.csv", index=False)
    ev_latest.to_csv(out_dir / "tmvev_evidence.csv", index=False)
    ev_prev.to_csv(out_dir / "tmvev_evidence_previous_generation.csv", index=False)
    cb.to_csv(out_dir / "tmvev_cb_top1.csv", index=False)
    for t, cdf in coherence.items():
        cdf.to_csv(out_dir / f"coherence_{t}.csv", index=False)

    print("\n[24] allocation, one row per probe")
    pd.set_option("display.width", 250)
    print(out[["bodyId", "instance", "fafb_window_call", "window_strong", "allocated", "grade",
               "frames_agree", "stat_margin_vs_next", "non_clock_top_matches",
               "fill_level"]].to_string(index=False))
    print("\n[24] by type — window rule (top-3 jaccard ∪ top-3 rank_union) vs pooled call:")
    for t in PROBE_TYPES:
        sub = out[out.type == t]
        print(f"     {t}: window {dict(Counter(sub.fafb_window_call))} "
              f"strong {dict(Counter(sub.window_strong))} | pooled {dict(Counter(sub.allocated))} "
              f"| frames agree {dict(Counter(sub.frames_agree))}")

    scene = sorted({p for p in (be.PROJECT / "data").rglob(SCENE_NAME) if p.is_dir()})
    man = {
        "stamp": args.stamp, "series": list(SERIES), "chance_per_letter": round(CHANCE, 4),
        "probes": {t: sorted(pr[pr.type == t].bodyId) for t in PROBE_TYPES},
        "reference_blocks": {t: len(v) for t, v in groups.items()},
        "controls": controls, "board_neurons": board_size,
        "tmvev_generations": {"compared": [gen_prev, gen_latest],
                              "primary_type_differences": int(moved),
                              "cells": [str(c.relative_to(be.PROJECT)) for c in cells]},
        "tmvev_primary_census": dict(census),
        "non_clock_backward_top1": cb.to_dict("records"),
        "scene_the_user_inspected": [str(s.relative_to(be.PROJECT)) for s in scene],
        "instruments": {"votes_cast": usable_note["voting"], "excluded": usable_note["excluded"],
                        "call_rows": len(calls),
                        "connectivity_calibration_csv": "connectivity_calibration.csv",
                        "morphology_calibration": morph_cal.to_dict("records")
                        if not morph_cal.empty else [],
                        "coherence_head": {t: c.to_dict("records")[:3]
                                           for t, c in coherence.items()}},
        "allocation_census": {t: dict(Counter(out[out.type == t].allocated)) for t in PROBE_TYPES},
        "window_rule_census": {t: dict(Counter(out[out.type == t].fafb_window_call))
                               for t in PROBE_TYPES},
        "window_strong_census": {t: dict(Counter(out[out.type == t].window_strong))
                                 for t in PROBE_TYPES},
        "frames_agreement": dict(Counter(out.frames_agree)),
        "not_changed": "No claim set moved: this allocates against reference frames only. Adopting "
                       "it is a curated decision (user_data/) that cascades 03 -> 15 -> 16 -> 23.",
        "inputs_hash": {ROUTE_CSV: sha(be.PROJECT / ROUTE_CSV),
                        CLAIM_CSV: sha(be.PROJECT / CLAIM_CSV)},
    }
    (record / "allocation_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                     encoding="utf-8")
    be.write_provenance(record)
    print(f"[24] wrote {out_dir.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
