#!/usr/bin/env python
"""33: the map-back evidence that BANC SMP540 (720575941461367507) is a candidate of FAFB DN1pD.

Question
    `32` added `SMP540` to BANC's verified population on the curator's eye verification plus one
    witness cell. `24` answered the same situation for male-CNS's 26 `route_added` neurons with
    calibrated, per-instrument evidence and a grade that says how far each call may be read. What
    does the evidence say for ONE neuron claimed to be FAFB `DN1pD` — assembled per instrument,
    with the counter-evidence carried beside the support and nothing recomputed that the runs
    already measured?

Instruments
    1. TM VEV, all six BANC cells (4 modes 09-28 + full-map + curated family 10-03): the target's
       `target_matches` row (pool_category must stay EMPTY — the structural why), `gap_fill`
       level/category, and every `backward_matches` branch row's top-1 source. Gate: the backward
       top-1 is the claimed type on every branch of every cell.
    2. The union window (`24.parse_window` + `24.window_evidence`, SERIES rebound to §0's 21 clock
       types — the same rebinding move `24` makes when it imports `17`/`18`): the run's own
       top-3-rank_union ∪ top-3-jaccard window decides the letter, and a positive rank_union is
       what makes it strong. Honest expectation from the curated cell: rank_union −0.35 → NOT
       strong.
    3. Connectivity (new, BANC-side): per-neuron partner profiles from
       `banc_v888_synapse_table.parquet` — sound for per-neuron lookups (AGENTS §9) — cosine
       between the probe's partner-type-count vector and each FAFB clock type's pooled vector over
       `15`'s claimed BANC neurons, plus leave-one-out within the claimed `DN1pD` five. The rank of
       `DN1pD` among the 21 is the vote; the LOO reads are the calibration, with their smallness
       stated.
    4. Morphology, EXTRACTED NOT RECOMPUTED (AGENTS §1): the runs' own `morph_v2_similarity` vs
       `morph_pool_ref` per cell, and the CB4091 find-homologs scores. NOT a letter vote — there is
       no calibrated per-letter morphology frame on BANC — and BANC's own index columns are carried
       beside them: `fafb_match` `auto:SMP537` (agrees, via `15`'s `DN1pD`→SMP537 pair) and
       `fafb_nblast_match` `720575940616330011` = FAFB `SMP540`, the NON-clock name homonym (the
       counter-reading the curation records).

Grade
    `adopt` mirrors `25`'s rule as far as these instruments reach: `ready` iff the window is strong
    OR (backward top-1 unanimous across all cells AND the window call AND the connectivity rank-1
    all equal the claimed type); otherwise `hold`, with the reason. The curator's verification is
    the decisive leg and this manifest is not where it is judged — it is where the evidence around
    it is measured.

Inputs
    `user_data/banc_verified_additions.csv` (`32`'s curation), the six BANC TM VEV cells,
    `data/clock_mapped/fafb_clock_to_banc_v888.csv` (`15`, claimed sets per type),
    `data/processed/type_mapper-banc-verified-population-214` is NOT needed here — `32`'s output
    table is read only to confirm the probe's tier, `neuron_indexes/banc_v888/
    banc_v888_allneurons_neuron_df.parquet` (partner types, index columns),
    `datasets/banc_v888/banc_v888_synapse_table.parquet` (per-neuron connectivity).

Outputs
    `data/processed/type_mapper-smp540-map-back-<stamp>/{tmvev_cells.csv,
    tmvev_backward_branches.csv, window_evidence.csv, connectivity_affinity.csv,
    connectivity_loo.csv, morphology_and_index_evidence.csv, summary.json}`
    `records/<date>_<producer>-smp540-map-back-evidence/{evidence_manifest.json, provenance.json}`

Usage: python analysis/33_smp540_map_back_evidence.py [--stamp <name>] [--dry-run]
       [--skip-conn]   reuse the previous run's connectivity tables (they are the slow part)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

PROBE_ID = "720575941461367507"
CLAIMED_TYPE = "DN1pD"
BANC_TYPE = "SMP540"
ADDITIONS_CSV = "user_data/banc_verified_additions.csv"
MAPPED_CSV = "data/clock_mapped/fafb_clock_to_banc_v888.csv"
POP214_CSV = "data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv"
HOMOLOGS_CSV = ("data/type_mapping/FAFB-to-MCNS/TM VEV/"
                "homologs_MCNS_to_BANC_CB4091_20260928_235945/results/bodyid_results.csv")
CELL_GLOB = "*/TM VEV/type-map-validation_FAFB_to_BANC_*/parameters.json"
FULLMAP_GLOB = "full-map TM VEV/type-map-validation_FAFB_to_BANC_*/parameters.json"
#: the newest curated cell is the witness `32` gated on; the sweep runs over every BANC cell
CURATED_CELL = ("data/type_mapping/full-map TM VEV/"
                "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stamp_of(folder: Path) -> str:
    import re
    m = re.search(r"(\d{8}_\d{6})", folder.name)
    return m.group(1) if m else ""


def load_16():
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16"] = mod
    spec.loader.exec_module(mod)
    return mod


def load_24():
    p = be.ANALYSIS / "24_route_added_cpdn3_allocation.py"
    spec = importlib.util.spec_from_file_location("alloc24", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["alloc24"] = mod
    spec.loader.exec_module(mod)
    return mod


def banc_cells() -> list[Path]:
    """Every FAFB-to-BANC TM VEV cell over BOTH roots, globbed, never listed.

    Two shapes exist: `<direction>/TM VEV/<run>/` and the `full-map TM VEV/<run>/` root (no
    direction segment — `27`'s witness lives there), so the discovery is two globs, and the
    parameters check decides direction, never the folder name.
    """
    cells = []
    seen = set()
    for pattern in (CELL_GLOB, FULLMAP_GLOB):
        for p in sorted((be.TYPE_MAPPING).glob(pattern)):
            if p.parent in seen:
                continue
            params = json.loads(p.read_text(encoding="utf-8"))
            if (params.get("source_dataset") == "flywire_FAFB_v783"
                    and params.get("target_dataset") == "banc_v888"):
                cells.append(p.parent)
                seen.add(p.parent)
    if not cells:
        raise SystemExit(f"[33] no FAFB-to-BANC cell under {CELL_GLOB} or {FULLMAP_GLOB}")
    return sorted(cells, key=lambda c: (stamp_of(c), c.name))


def tmvev_evidence(cells: list[Path], clock_types: list[str], m24) -> tuple[pd.DataFrame,
                                                                            pd.DataFrame,
                                                                            list[str]]:
    """Per-cell rows for the probe, plus every backward branch row, plus the per-cell window read."""
    tm_rows, bw_rows, windows = [], [], []
    for cell in cells:
        cell_rel = str(cell.relative_to(be.PROJECT))
        gen = ("curated-family" if "curated" in cell.name else
               "full-map" if "full-map" in str(cell.parent.name) else "09-28-matrix")
        tm = pd.read_csv(cell / "expansion/target_matches.csv", dtype=str, keep_default_na=False)
        hit = tm[tm.target_bodyId == PROBE_ID]
        if len(hit) != 1:
            raise SystemExit(f"[33] {cell_rel}: {len(hit)} target_matches rows for the probe")
        t = hit.iloc[0]
        gd = pd.read_csv(cell / "gap_fill/gap_fill_dedup.csv", dtype=str, keep_default_na=False)
        g = gd[gd.target_bodyId == PROBE_ID]
        gl = pd.read_csv(cell / "gap_fill/gap_fill_levels.csv", dtype=str, keep_default_na=False)
        l = gl[gl.target_bodyId == PROBE_ID]
        w = m24.parse_window(t.backward_topN_union)
        m24.SERIES = list(clock_types)
        win = m24.window_evidence(w)
        win["cell"] = cell_rel
        win["generation"] = gen
        windows.append(win)
        row = {
            "cell": cell_rel, "generation": gen, "cell_stamp": stamp_of(cell),
            "pool_category": t.pool_category, "primary_source_type": t.primary_source_type,
            "primary_source_bodyId": t.primary_source_bodyId,
            "primary_jaccard": t.primary_jaccard, "primary_rank_union": t.primary_rank_union,
            "primary_in_branch": t.primary_in_branch,
            "morph_v2_similarity": t.morph_v2_similarity, "morph_pool_ref": t.morph_pool_ref,
            "morph_bar_kind": t.morph_bar_kind,
            "dedup_category": ";".join(sorted(set(g.dedup_category))) if len(g) else "",
            "backward_top1_source_type": ";".join(sorted(set(g.backward_top1_source_type)))
            if len(g) else "",
            "backward_evidence": ";".join(sorted(set(g.backward_evidence))) if len(g) else "",
            "fill_level": ";".join(sorted(set(l.level))) if len(l) else "",
        }
        row.update(win)
        tm_rows.append(row)
        bw = pd.read_csv(cell / "expansion/backward_matches.csv", dtype=str, keep_default_na=False)
        hit = bw[bw.member_bodyId == PROBE_ID]
        for r in hit.itertuples():
            bw_rows.append({
                "cell": cell_rel, "generation": gen,
                "branch": f"{r.branch_source_type}/{r.branch_target_type}",
                "member_category": r.member_category, "backward_evidence": r.backward_evidence,
                "top1_source_type": r.backward_top1_source_type,
                "top1_source_bodyId": r.backward_top1_source_bodyId,
                "top1_in_branch": r.backward_top1_in_branch,
                "rank_union": r.backward_rank_union, "jaccard": r.backward_jaccard,
            })
    tm_df = pd.DataFrame(tm_rows)
    bw_df = pd.DataFrame(bw_rows)
    checks = []
    if not (tm_df.pool_category == "").all():
        checks.append("a cell's target_matches row pools the probe -- the structural why is gone")
    bad = bw_df[bw_df.top1_source_type != CLAIMED_TYPE]
    if len(bad):
        checks.append(f"backward top-1 is not {CLAIMED_TYPE} on {len(bad)} branch rows: "
                      f"{sorted(set(bad.cell))[:3]}")
    return tm_df, bw_df, checks


def connectivity(probe_id: str, claimed: dict[str, list[str]], idx_type: dict[str, str],
                 out_root: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict, list[str]]:
    """Cosine between partner-type-count vectors: the probe vs each clock type's pooled claims.

    One filtered pass over the synapse table (both directions OR'd), then everything in memory.
    """
    ids = sorted({probe_id, *{n for ns in claimed.values() for n in ns}})
    st = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_synapse_table.parquet",
                         filters=[[("pre_root_id", "in", ids)],
                                  [("post_root_id", "in", ids)]])
    st = st[st.syn_count > 0]
    st["pre_root_id"] = st.pre_root_id.astype(str)
    st["post_root_id"] = st.post_root_id.astype(str)
    partner_syn: dict[str, Counter] = {}
    for side_a, side_b in (("pre_root_id", "post_root_id"), ("post_root_id", "pre_root_id")):
        for of, g in st.groupby(side_a):
            c = partner_syn.setdefault(of, Counter())
            for to, syn in zip(g[side_b], g.syn_count):
                c[str(to)] += int(syn)

    def type_vector(counter: Counter) -> Counter:
        v: Counter = Counter()
        for partner, syn in counter.items():
            v[idx_type.get(partner, "(unannotated)")] += syn
        return v

    def cosine(a: Counter, b: Counter) -> float:
        keys = set(a) | set(b)
        va = np.array([a.get(k, 0) for k in keys], dtype=float)
        vb = np.array([b.get(k, 0) for k in keys], dtype=float)
        na, nb = np.linalg.norm(va), np.linalg.norm(vb)
        if na == 0 or nb == 0:
            return float("nan")
        return float(va @ vb / (na * nb))

    probe_vec = type_vector(partner_syn.get(probe_id, Counter()))
    rows = []
    for ctype, members in sorted(claimed.items()):
        pooled: Counter = Counter()
        per_member = {}
        for n in members:
            mv = type_vector(partner_syn.get(n, Counter()))
            per_member[n] = mv
            pooled += mv
        rows.append({"clock_type": ctype, "n_claimed": len(members),
                     "cosine_to_probe": round(cosine(probe_vec, pooled), 4),
                     "mean_member_cosine": round(float(np.mean(
                         [cosine(probe_vec, mv) for mv in per_member.values()])), 4)})
    aff = pd.DataFrame(rows).sort_values("cosine_to_probe", ascending=False).reset_index(drop=True)
    aff["rank_of_type"] = np.arange(1, len(aff) + 1)
    checks = []
    if aff.iloc[0].clock_type != CLAIMED_TYPE:
        checks.append(f"connectivity rank-1 is {aff.iloc[0].clock_type}, not {CLAIMED_TYPE}")
    # leave-one-out inside the claimed DN1pD five: each member scored against every type's OTHER
    # members; the own-type rank of those reads is the calibration, small n stated in the manifest
    loo = []
    for n in claimed[CLAIMED_TYPE]:
        own_vec = type_vector(partner_syn.get(n, Counter()))
        scores = []
        for ctype, members in sorted(claimed.items()):
            others = [m for m in members if m != n]
            if not others:
                continue
            pooled: Counter = Counter()
            for m in others:
                pooled += type_vector(partner_syn.get(m, Counter()))
            scores.append((ctype, cosine(own_vec, pooled)))
        scores.sort(key=lambda t: -t[1])
        rank = [c for c, _ in scores].index(CLAIMED_TYPE) + 1
        loo.append({"member": n, "own_type_rank": rank, "top_type": scores[0][0],
                    "reads": len(scores)})
    loo_df = pd.DataFrame(loo)
    aff.to_csv(out_root / "connectivity_affinity.csv", index=False)
    loo_df.to_csv(out_root / "connectivity_loo.csv", index=False)
    meta = {"probe_partner_bodyids": len(partner_syn.get(probe_id, {})),
            "probe_partner_synapses": sum(partner_syn.get(probe_id, {}).values()),
            "claimed_neurons_scored": len(ids) - 1,
            "loo_mean_own_rank": round(float(loo_df.own_type_rank.mean()), 2),
            "loo_top_type_census": {str(k): int(v) for k, v in
                                    loo_df.top_type.value_counts().items()}}
    return aff, loo_df, meta, checks


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and write the evidence tables, but no manifest/record -- "
                         "the connectivity pass is minutes of parquet scan, so its tables are "
                         "worth keeping across a dry run")
    ap.add_argument("--skip-conn", action="store_true",
                    help="reuse the newest existing run's connectivity tables")
    args = ap.parse_args()
    print(f"[33] stamp={args.stamp} probe={PROBE_ID} claimed={CLAIMED_TYPE} "
          f"skip_conn={args.skip_conn} dry_run={args.dry_run}")

    m16 = load_16()
    clock_types = sorted(m16.fafb_clock_types())
    m24 = load_24()

    add = pd.read_csv(be.PROJECT / ADDITIONS_CSV, dtype=str, keep_default_na=False)
    row = add[add.target_bodyId == PROBE_ID]
    if len(row) != 1 or row.claimed_fafb_type.iloc[0] != CLAIMED_TYPE:
        raise SystemExit(f"[33] {ADDITIONS_CSV} does not carry {PROBE_ID} -> {CLAIMED_TYPE}")
    if row.banc_type.iloc[0] != BANC_TYPE:
        raise SystemExit(f"[33] the curation's banc_type for {PROBE_ID} is "
                         f"{row.banc_type.iloc[0]}, not {BANC_TYPE}")
    pop = pd.read_csv(be.PROJECT / POP214_CSV, dtype=str, keep_default_na=False)
    prow = pop[pop.bodyId == PROBE_ID]
    if len(prow) != 1 or prow.mapper_status.iloc[0] != "verified_added":
        raise SystemExit(f"[33] {POP214_CSV} does not carry the probe as verified_added -- "
                         "run 32 first")

    problems: list[str] = []
    out_root = be.PROJECT / "data" / "processed" / f"type_mapper-smp540-map-back-{args.stamp}"
    out_root.mkdir(parents=True, exist_ok=True)

    cells = banc_cells()
    print(f"[33] TM VEV cells discovered: {len(cells)}")
    for c in cells:
        print(f"     {c.relative_to(be.PROJECT)}")
    tm_df, bw_df, tm_checks = tmvev_evidence(cells, clock_types, m24)
    problems += tm_checks
    tm_df.to_csv(out_root / "tmvev_cells.csv", index=False)
    bw_df.to_csv(out_root / "tmvev_backward_branches.csv", index=False)

    # the window per cell, imported from 24 with SERIES rebound (the per-cell window columns are
    # already in tm_df; write the window slice as its own table)
    win = tm_df
    win_cols = ["cell", "generation", "window_n", "window_letters", "top3_by_rank_union",
                "top3_by_jaccard", "window_call", "window_best_rank_union", "window_strong",
                "window_non_clock", "window_clock_in_branch"]
    win[win_cols].to_csv(out_root / "window_evidence.csv", index=False)
    calls = win.window_call.value_counts().to_dict()
    print(f"[33] window calls per cell: {calls} | strong: "
          f"{win.window_strong.value_counts().to_dict()}")

    # --- connectivity ------------------------------------------------------------------------
    mapped = pd.read_csv(be.PROJECT / MAPPED_CSV, dtype=str, keep_default_na=False)
    claimed: dict[str, list[str]] = {}
    for _, r in mapped.iterrows():
        claimed.setdefault(r.source_type, []).extend(
            str(x) for x in m16.split(r.claimed_body_ids))
    claimed = {k: sorted(set(v)) for k, v in claimed.items()}
    idx = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet",
                          columns=["bodyId", "type"])
    idx["bodyId"] = idx.bodyId.astype(str)
    idx_type = dict(zip(idx.bodyId, idx.type.fillna("").astype(str)))
    prev = sorted((be.PROJECT / "data" / "processed").glob(
        "type_mapper-smp540-map-back-*/connectivity_affinity.csv")) if args.skip_conn else []
    if prev:
        last = prev[-1].parent
        aff = pd.read_csv(last / "connectivity_affinity.csv")
        loo = pd.read_csv(last / "connectivity_loo.csv")
        conn_meta = {"reused_from": str(last.relative_to(be.PROJECT)),
                     "loo_mean_own_rank": round(float(loo.own_type_rank.mean()), 2),
                     "loo_top_type_census": {str(k): int(v) for k, v in
                                             loo.top_type.value_counts().items()}}
        print(f"[33] connectivity reused from {last.name}")
    else:
        t0 = time.time()
        aff, loo, conn_meta, conn_checks = connectivity(PROBE_ID, claimed, idx_type, out_root)
        conn_meta["seconds"] = round(time.time() - t0, 1)
        problems += conn_checks
        print(f"[33] connectivity done in {conn_meta['seconds']} s | rank-1 "
              f"{aff.iloc[0].clock_type} ({aff.iloc[0].cosine_to_probe}) | "
              f"{CLAIMED_TYPE} rank {int(aff.loc[aff.clock_type == CLAIMED_TYPE, 'rank_of_type'].iloc[0])}"
              f" | LOO mean own-rank {conn_meta['loo_mean_own_rank']}")
    dn_row = aff[aff.clock_type == CLAIMED_TYPE].iloc[0]
    conn_rank1 = aff.iloc[0].clock_type

    # --- morphology + index columns: extracted, not votes -------------------------------------
    morph_rows = []
    for _, r in tm_df.iterrows():
        morph_rows.append({"cell": r.cell, "generation": r.generation,
                           "morph_v2_similarity": r.morph_v2_similarity,
                           "morph_pool_ref": r.morph_pool_ref, "morph_bar_kind": r.morph_bar_kind,
                           "reading": "above the native bar" if r.morph_bar_kind == "native"
                           and float(r.morph_v2_similarity) >= float(r.morph_pool_ref)
                           else "below the pool reference"})
    hom = pd.read_csv(be.PROJECT / HOMOLOGS_CSV, dtype=str, keep_default_na=False)
    hom = hom[hom.target_bodyId == PROBE_ID].copy()
    hom.insert(0, "evidence", "CB4091 find-homologs run (context, not a DN1pD instrument)")
    full_idx = pd.read_parquet(
        be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet",
        columns=["bodyId", "fafb_match", "fafb_nblast_match", "nt_type",
                 "Verified Neuropeptide"])
    full_idx["bodyId"] = full_idx.bodyId.astype(str)
    ir = full_idx[full_idx.bodyId == PROBE_ID].iloc[0]
    fafb_idx = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet")
    fafb_idx["bodyId"] = fafb_idx.bodyId.astype(str)
    fafb_type = dict(zip(fafb_idx.bodyId, fafb_idx.type.fillna("").astype(str)))
    nblast_target = str(ir.fafb_nblast_match)
    nblast_target_type = fafb_type.get(nblast_target, "?")
    index_rows = [
        {"evidence": "BANC index fafb_match", "value": ir.fafb_match,
         "reading": "agrees via 15's DN1pD->SMP537 pair" if "SMP537" in str(ir.fafb_match)
         else "read beside the claim"},
        {"evidence": "BANC index fafb_nblast_match", "value": ir.fafb_nblast_match,
         "reading": f"COUNTER: the FAFB neuron {nblast_target} is typed {nblast_target_type} "
                    "(non-clock) by the FAFB index -- the name homonym, recorded in the curation"},
        {"evidence": "BANC index nt/np", "value": f"{ir.nt_type} / {ir['Verified Neuropeptide']}",
         "reading": "DN1p neurons are AstA+ in the literature; recorded, not gated on"},
    ]
    morph_df = pd.DataFrame(morph_rows)
    morph_df.to_csv(out_root / "morphology_evidence.csv", index=False)
    hom.to_csv(out_root / "homologs_context.csv", index=False)
    pd.DataFrame(index_rows).to_csv(out_root / "index_column_evidence.csv", index=False)

    # --- the grade, mirroring 25's rule as far as these instruments reach ---------------------
    backward_letters = set(bw_df.top1_source_type)
    backward_unanimous = backward_letters == {CLAIMED_TYPE}
    window_letter_all = set(win.window_call) == {CLAIMED_TYPE}
    if win.window_strong.eq("yes").any():
        adopt, reason = "ready", "window strong (a positive rank_union in the window)"
    elif backward_unanimous and window_letter_all and conn_rank1 == CLAIMED_TYPE:
        adopt, reason = ("ready", "backward top-1 unanimous AND every window call AND connectivity "
                                 "rank-1 all equal the claimed type")
    else:
        adopt = "hold"
        why = []
        if not win.window_strong.eq("yes").any():
            why.append(f"window not strong on any cell (best rank_union "
                       f"{win.window_best_rank_union.max()})")
        if not backward_unanimous:
            why.append(f"backward top-1 not unanimous ({sorted(backward_letters)})")
        if not window_letter_all:
            why.append(f"window calls {calls}")
        if conn_rank1 != CLAIMED_TYPE:
            why.append(f"connectivity rank-1 is {conn_rank1}")
        reason = "; ".join(why)
    print(f"[33] adopt: {adopt.upper()} -- {reason}")
    print(f"[33] connectivity: {CLAIMED_TYPE} rank "
          f"{int(dn_row['rank_of_type'])} of {len(aff)} at cosine {dn_row.cosine_to_probe} "
          f"(rank-1 {conn_rank1})")

    summary = {
        "probe": {"bodyId": PROBE_ID, "banc_type": BANC_TYPE, "claimed_fafb_type": CLAIMED_TYPE},
        "curation": {"verified_by": row.verified_by.iloc[0],
                     "verified_on": row.verified_on.iloc[0],
                     "method": row.method.iloc[0], "evidence": row.evidence.iloc[0],
                     "note": row.note.iloc[0]},
        "instruments": {
            "tmvev_backward": {"unanimous": backward_unanimous,
                               "letters": sorted(backward_letters),
                               "branch_rows": len(bw_df)},
            "tmvev_window": {"calls": calls,
                             "strong": win.window_strong.value_counts().to_dict(),
                             "best_rank_union": float(win.window_best_rank_union.max()),
                             "rule": "24's union window (top-3 rank_union + top-3 jaccard), SERIES "
                                     "rebound to the 21 clock types"},
            "connectivity": {"rank1": conn_rank1,
                             "claimed_type_rank": int(dn_row["rank_of_type"]),
                             "claimed_type_cosine": float(dn_row.cosine_to_probe),
                             **conn_meta},
            "morphology_and_index": {"note": "extracted, not votes: the runs' own morph_v2 vs pool "
                                             "ref per cell, the CB4091 homolog scores (weak, "
                                             "incomplete), and BANC's own index columns including "
                                             "the non-clock nblast counter-reading"},
        },
        "adopt": adopt, "adopt_reason": reason,
        "counter_evidence": [
            f"window best rank_union {win.window_best_rank_union.max()} -- the run's own window "
            "rule does not rank DN1pD above chance for this neuron",
            f"BANC index fafb_nblast_match {ir.fafb_nblast_match} is FAFB {nblast_target_type} "
            f"(non-clock) -- the homonym reading",
            "the s-CPDN3B/CB3252 and s-CPDN3C/CB2568 branches examined this neuron ahead of their "
            "own targets (examinees), evidence medium",
            "the CB4091 homolog scores are weak (rank_union about -0.67, status incomplete) -- "
            "SMP540 is NOT a CB4091-like neuron by that instrument",
        ],
        "problems": problems,
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    if problems:
        raise SystemExit("[33] " + "; ".join(problems))
    if args.dry_run:
        print("[33] --dry-run: tables written to the stamp folder, manifest and record not")
        return 0

    record = be.new_record(f"{be.PRODUCER}-smp540-map-back-evidence")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output_dir": str(out_root.relative_to(be.PROJECT)),
        "files": {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size}
                  for p in sorted(out_root.iterdir())},
        "inputs": {ADDITIONS_CSV: sha256(be.PROJECT / ADDITIONS_CSV),
                   MAPPED_CSV: sha256(be.PROJECT / MAPPED_CSV),
                   POP214_CSV: sha256(be.PROJECT / POP214_CSV),
                   HOMOLOGS_CSV: sha256(be.PROJECT / HOMOLOGS_CSV),
                   "cells": {str(c.relative_to(be.PROJECT)): stamp_of(c) for c in cells}},
        "summary": summary,
        "limits": [
            "single-neuron instruments: no control calibration is possible the way 24 calibrated "
            "26 probes, so the connectivity LOO (5 claimed DN1pD) is the only calibration and its "
            "n is stated beside it",
            "morphology is EXTRACTED (AGENTS §1: never re-implement a DROCAT instrument); it is "
            "not a letter vote here",
            "adopt is 25's rule read on these instruments; the curator's eye verification is the "
            "decisive leg and lives in the curation file, not here",
            "this pack changes no claim set: BANC stays 198 in 15/16 and 182 in the 197 basis",
        ],
    }
    (record / "evidence_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                    encoding="utf-8")
    be.write_provenance(record)
    print(f"[33] evidence -> {out_root.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
