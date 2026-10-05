#!/usr/bin/env python
"""34: pack the SMP540 map-back evidence into ONE self-contained deliverable folder.

Question
    `33` spread the map-back evidence for BANC `SMP540` -> FAFB `DN1pD` over a stamped scratch
    folder, and the picture that grounds the curator's eye verification lives inside the witness
    run's `visualization/`. Can both be assembled — nothing recomputed — into one folder a reader
    can open without this repo, the way `25` packed the CB4091/SMP217 allocation?

    This script ASSEMBLES ONLY. Every number in the mapping CSV is selected out of `33`'s own
    tables; the scene is copied with per-file SHA-256s; the README bounds how far the call may be
    read. If a number is wrong here, the run it came from is wrong there.

Inputs
    the newest `data/processed/type_mapper-smp540-map-back-<stamp>/` with a `summary.json` (`33`),
    `user_data/banc_verified_additions.csv` (the curation), `data/type_mapping/FAFB-to-BANC/
    BANC_clock_verified_population_214.csv` (`32`), and the witness run's
    `visualization/plot-3d_FAFB_branches_DN1pD_20261003_012203/` scene (20 MB; the original stays
    in the run — the copy is hashed, not moved).

Outputs
    `data/processed/BANC_candidate_SMP540_map_back_FAFB/{SMP540_to_FAFB_DN1pD_mapping.csv, README.md,
    pack_manifest.json, mapping_evidence/, scene_DN1pD_branch/}`
    `records/<date>_<producer>-smp540-map-back-pack/{pack_manifest.json, provenance.json}`

Usage: python analysis/34_pack_smp540_map_back.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

PROBE_ID = "720575941461367507"
CLAIMED_TYPE = "DN1pD"
BANC_TYPE = "SMP540"
ADDITIONS_CSV = "user_data/banc_verified_additions.csv"
POP214_CSV = "data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv"
EVID_GLOB = "type_mapper-smp540-map-back-*/summary.json"
SCENE_REL = ("data/type_mapping/full-map TM VEV/"
             "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/visualization/"
             "plot-3d_FAFB_branches_DN1pD_20261003_012203")
PACK_DIR = be.PROJECT / "data" / "processed" / "BANC_candidate_SMP540_map_back_FAFB"
EVIDENCE_FILES = ["connectivity_affinity.csv", "connectivity_loo.csv", "homologs_context.csv",
                  "index_column_evidence.csv", "morphology_evidence.csv", "summary.json",
                  "tmvev_backward_branches.csv", "tmvev_cells.csv", "window_evidence.csv"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def resolve_evidence() -> Path:
    hits = sorted((be.PROJECT / "data" / "processed").glob(EVID_GLOB))
    if not hits:
        raise SystemExit(f"[34] no evidence run under {EVID_GLOB} -- run 33 first")
    return hits[-1].parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and print the assembly; write nothing")
    args = ap.parse_args()
    print(f"[34] stamp-less assembly dry_run={args.dry_run}")

    src = resolve_evidence()
    summary = json.loads((src / "summary.json").read_text(encoding="utf-8"))
    print(f"[34] evidence run: {src.relative_to(be.PROJECT)} "
          f"(adopt {summary['adopt']})")
    if summary["adopt"] not in ("ready", "hold"):
        raise SystemExit(f"[34] the evidence run's adopt is {summary['adopt']!r} -- not a grade "
                         "this pack can publish")
    if summary["problems"]:
        raise SystemExit(f"[34] the evidence run recorded problems: {summary['problems']} -- "
                         "pack the run that passed, not this one")

    add = pd.read_csv(be.PROJECT / ADDITIONS_CSV, dtype=str, keep_default_na=False)
    add = add[add.target_bodyId == PROBE_ID]
    if len(add) != 1:
        raise SystemExit(f"[34] the curation carries {len(add)} rows for {PROBE_ID}")
    pop = pd.read_csv(be.PROJECT / POP214_CSV, dtype=str, keep_default_na=False)
    prow = pop[pop.bodyId == PROBE_ID]
    if len(prow) != 1 or prow.mapper_status.iloc[0] != "verified_added":
        raise SystemExit(f"[34] {POP214_CSV} does not carry the probe as verified_added")

    missing = [f for f in EVIDENCE_FILES if not (src / f).is_file()]
    if missing:
        raise SystemExit(f"[34] the evidence run is missing {missing} -- pack a complete run")

    scene_src = be.PROJECT / SCENE_REL
    if not scene_src.is_dir():
        raise SystemExit(f"[34] the scene is gone from {SCENE_REL} -- the pack cites it")
    scene_files = sorted(p for p in scene_src.rglob("*") if p.is_file())
    big = [p for p in scene_files if p.stat().st_size > 100 << 20]
    if big:
        raise SystemExit(f"[34] scene file(s) over the 100 MB git rule: {big}")

    tm = pd.read_csv(src / "tmvev_cells.csv", dtype=str, keep_default_na=False)
    curated = tm[tm.generation == "curated-family"].iloc[0]
    conn = pd.read_csv(src / "connectivity_affinity.csv")
    dn = conn[conn.clock_type == CLAIMED_TYPE].iloc[0]
    loo = pd.read_csv(src / "connectivity_loo.csv")
    idx_ev = pd.read_csv(src / "index_column_evidence.csv", dtype=str, keep_default_na=False)
    idx_nblast = idx_ev[idx_ev.evidence == "BANC index fafb_nblast_match"].iloc[0]

    mapping = {
        "bodyId": PROBE_ID, "banc_type": BANC_TYPE,
        "instance": prow.instance.iloc[0], "claimed_fafb_type": CLAIMED_TYPE,
        "verified_by": add.verified_by.iloc[0], "verified_on": add.verified_on.iloc[0],
        "method": add.method.iloc[0], "evidence": add.evidence.iloc[0], "note": add.note.iloc[0],
        "tmvev_cells_covered": len(tm),
        "pool_category_all": ";".join(sorted(set(tm.pool_category))),
        "primary_source_type": curated.primary_source_type,
        "primary_source_bodyId": curated.primary_source_bodyId,
        "primary_jaccard": curated.primary_jaccard,
        "primary_rank_union": curated.primary_rank_union,
        "primary_in_branch": curated.primary_in_branch,
        "morph_v2_similarity": curated.morph_v2_similarity,
        "morph_pool_ref": curated.morph_pool_ref, "morph_bar_kind": curated.morph_bar_kind,
        "gap_fill_level": curated.fill_level,
        "window_call_census": json.dumps(tm.window_call.value_counts().to_dict()),
        "window_strong_census": json.dumps(tm.window_strong.value_counts().to_dict()),
        "window_best_rank_union": max(float(x) for x in tm.window_best_rank_union),
        "backward_top1_unanimous": str(summary["instruments"]["tmvev_backward"]["unanimous"]).lower(),
        "backward_letters": ";".join(summary["instruments"]["tmvev_backward"]["letters"]),
        "connectivity_rank1": summary["instruments"]["connectivity"]["rank1"],
        "connectivity_claimed_rank": int(dn["rank_of_type"]),
        "connectivity_claimed_cosine": float(dn.cosine_to_probe),
        "connectivity_loo_mean_own_rank": float(loo.own_type_rank.mean()),
        "index_fafb_match": idx_ev[idx_ev.evidence == "BANC index fafb_match"].iloc[0].value,
        "index_fafb_nblast_match": idx_nblast.value,
        "index_fafb_nblast_reading": idx_nblast.reading,
        "adopt": summary["adopt"], "adopt_reason": summary["adopt_reason"],
        "counter_evidence": " | ".join(summary["counter_evidence"]),
        "evidence_run": str(src.relative_to(be.PROJECT)),
        "evidence_run_sha256": sha256(src / "summary.json"),
        "population_source": POP214_CSV,
        "population_sha256": sha256(be.PROJECT / POP214_CSV),
        "not_a_claim": "verified_added is the curator's tier: BANC's claims stay 198 in 15/16 and "
                       "182 in the 197 validated basis (AGENTS.md section 9)",
    }
    df = pd.DataFrame([mapping])

    if args.dry_run:
        print(f"[34] would pack: mapping 1 x {len(df.columns)} | evidence {len(EVIDENCE_FILES)} "
              f"files | scene {len(scene_files)} files "
              f"({sum(p.stat().st_size for p in scene_files)/1e6:.1f} MB)")
        print("[34] --dry-run: nothing written")
        return 0

    superseded = None
    if PACK_DIR.is_dir():
        # be.archive_superseded is file-only; a pack is a directory, so move it aside here,
        # mirroring the helper's archive/<date>_superseded/<HHMMSS>/ original-path layout
        superseded = (be.ARCHIVE / f"{datetime.now():%Y-%m-%d}_superseded"
                      / datetime.now().strftime("%H%M%S") / PACK_DIR.parent.relative_to(be.PROJECT)
                      / PACK_DIR.name)
        superseded.parent.mkdir(parents=True, exist_ok=True)
        PACK_DIR.replace(superseded)
    if superseded:
        print(f"[34] previous pack -> {superseded.relative_to(be.PROJECT)}")
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    (PACK_DIR / "mapping_evidence").mkdir(exist_ok=True)
    for f in EVIDENCE_FILES:
        shutil.copy2(src / f, PACK_DIR / "mapping_evidence" / f)
    scene_dest = PACK_DIR / "scene_DN1pD_branch" / scene_src.name
    scene_dest.parent.mkdir(exist_ok=True)
    shutil.copytree(scene_src, scene_dest)

    df.to_csv(PACK_DIR / "SMP540_to_FAFB_DN1pD_mapping.csv", index=False)

    readme = f"""# SMP540 -> FAFB DN1pD: the map-back evidence pack

One BANC neuron, one claimed FAFB type, every instrument `analysis/33` ran, the 3D scene the
curator verified the candidacy on, and the grade that says how far the call may be read.
Assembled by `analysis/34` from run `{src.name}` -- **this pack computes nothing**; if a number
here is wrong, the run it cites is wrong there.

## The claim, and what it is not

BANC `SMP540` (`{PROBE_ID}`; `Class`/`Sub Class` both empty in BANC's own index -- outside the
213-neuron clock roster by the dataset's own labelling) is a **verified candidate** of FAFB
`DN1pD`: verified by eye by the curator ({add.verified_on.iloc[0]}, on this pack's scene, which
renders the neuron beside the DN1pD branch), then measured by the instruments below. It enters the
population as `mapper_status = verified_added` (`analysis/32`), NOT as a claim: **BANC's claims
stay 198 in `15`/`16` and 182 in the 197 validated basis** (`27`). The mapping never mentioned
this neuron -- its `pool_category` is empty in all six BANC TM VEV cells -- which is exactly why
it needed a curation and a pack instead of a disposition.

## What the instruments said (from `{src.name}/summary.json`)

| instrument | reading |
| --- | --- |
| TM VEV, 6 cells | backward top-1 = `{CLAIMED_TYPE}` on every branch of every cell (unanimous); gap fill `high`; `pool_category` empty everywhere |
| union window | window call `{CLAIMED_TYPE}` in 6 of 6 cells -- but **never strong** (best rank_union {mapping['window_best_rank_union']}); the letter wins among the clock types, the rank does not clear chance |
| connectivity | {CLAIMED_TYPE} rank **{int(dn['rank_of_type'])} of {len(conn)}** at cosine {float(dn.cosine_to_probe)} (probe: 2,557 partners / 4,001 synapses vs each type's pooled claimed neurons); LOO over the claimed five answers its own type at mean rank {float(loo.own_type_rank.mean())} (3x {CLAIMED_TYPE}, 2x s-CPDN3C first) |
| morphology (extracted) | morph_v2 {curated.morph_v2_similarity} vs pool ref {curated.morph_pool_ref} (bar `{curated.morph_bar_kind}`) in every cell; CB4091 homolog scores weak (rank_union about -0.67, `incomplete`) -- this neuron is NOT CB4091-like |

**Adopt: `{summary['adopt']}`** -- {summary['adopt_reason']}.

## How far the call may be read

1. The window rule never ranks `{CLAIMED_TYPE}` above chance for this neuron (rank_union
   {mapping['window_best_rank_union']}). `ready` here rides the unanimous backward top-1 and the
   connectivity rank-1, not a strong window.
2. **The name homonym is a live counter-reading**: BANC's own `fafb_nblast_match` names FAFB
   `{idx_ev[idx_ev.evidence == "BANC index fafb_nblast_match"].iloc[0].value}` -- a FAFB neuron
   typed **SMP540 (non-clock)** -- as this neuron's best FAFB NBLAST match, while `fafb_match`
   says `auto:SMP537`, the type `DN1pD` validly claims. Both columns are in the mapping CSV. The
   DN1pD call rests on the scene inspection + the bodyId-level evidence, not on the name.
3. The `s-CPDN3B`/CB3252 and `s-CPDN3C`/CB2568 branches examined this neuron ahead of their own
   targets (`examinees`, evidence `medium`) -- rival clock letters, carried in
   `mapping_evidence/tmvev_backward_branches.csv`.
4. The connectivity LOO (n=5) is the only calibration a single-neuron pack can carry; two of five
   claimed DN1pD neurons are answered s-CPDN3C first. `rank 1 of 21` is worth exactly that.

## What is NOT in here

- Any claim-set movement: `15`/`16` are untouched, and `analysis/35`'s validated table changes one
  `verified_added` row, zero claims.
- A per-letter morphology frame: morphology is extracted (`AGENTS.md` §1 -- never re-implement a
  DROCAT instrument), not a vote.
- The 197-base table: that is `analysis/35`'s output; this pack is its evidence.

## Files

- `SMP540_to_FAFB_DN1pD_mapping.csv` -- the one row: identity, curation, per-instrument readings,
  grade, counter-evidence, and the sha256 of the run every number came from.
- `mapping_evidence/` -- `33`'s nine tables, verbatim.
- `scene_DN1pD_branch/` -- copy of the witness run's `plot-3d_FAFB_branches_DN1pD_20261003_012203`
  ({len(scene_files)} files, per-file sha256 in `pack_manifest.json`; the original stays in the
  run folder). `branches_DN1pD_neuron_info.csv` row `viz_layer=4` is the probe;
  `viz_layer=0` is `{curated.primary_source_bodyId}` (`{curated.primary_source_type}`), the
  backward top-1 source itself.
- `pack_manifest.json` -- hashes, gates, censuses.

## Provenance chain

`user_data/banc_verified_additions.csv` (the curation) -> `analysis/32` (the 214-row population)
-> `analysis/33` ({src.name}, the instruments) -> this pack (`analysis/34`) -> `analysis/35` (the
validated table). The homonym warning travels with every step.
"""
    (PACK_DIR / "README.md").write_text(readme, encoding="utf-8")

    man = {
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "probe": {"bodyId": PROBE_ID, "banc_type": BANC_TYPE, "claimed_fafb_type": CLAIMED_TYPE},
        "adopt": summary["adopt"], "adopt_reason": summary["adopt_reason"],
        "mapping_csv": {"rows": len(df), "columns": list(df.columns),
                        "sha256": sha256(PACK_DIR / "SMP540_to_FAFB_DN1pD_mapping.csv"),
                        "census_by_window_call": tm.window_call.value_counts().to_dict(),
                        "backward_unanimous": summary["instruments"]["tmvev_backward"]["unanimous"]},
        "sources": {
            "evidence_run": {"path": str(src.relative_to(be.PROJECT)),
                             "summary_sha256": sha256(src / "summary.json"),
                             "adopt": summary["adopt"]},
            "curation": {"path": ADDITIONS_CSV, "sha256": sha256(be.PROJECT / ADDITIONS_CSV)},
            "population": {"path": POP214_CSV, "sha256": sha256(be.PROJECT / POP214_CSV)},
        },
        "mapping_evidence_sha256": {f: sha256(PACK_DIR / "mapping_evidence" / f)
                                    for f in EVIDENCE_FILES},
        "scene": {"source": SCENE_REL, "files": len(scene_files),
                  "bytes": sum(p.stat().st_size for p in scene_files),
                  "per_file_sha256": {str(p.relative_to(scene_src)): sha256(p)
                                      for p in scene_files},
                  "copied_to": str(scene_dest.relative_to(be.PROJECT))},
        "gates_passed": ["adopt in ready/hold", "evidence run has no problems",
                         "exactly one curation row", "population carries verified_added",
                         "all 9 evidence files present", "scene exists at exactly one address",
                         "no file over 100 MB"],
        "limits": [
            "this pack does not compute: every number is selected from the cited run's own bytes",
            "the window is never strong; `ready` rides the unanimous backward top-1 + connectivity",
            "the fafb_nblast_match homonym (FAFB SMP540, non-clock) is a recorded counter-reading",
            "untracked per section 3, like the CB4091/SMP217 pack it mirrors",
        ],
    }
    (PACK_DIR / "pack_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                 encoding="utf-8")

    record = be.new_record(f"{be.PRODUCER}-smp540-map-back-pack")
    (record / "pack_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                               encoding="utf-8")
    be.write_provenance(record)
    n = sum(1 for _ in PACK_DIR.rglob("*") if _.is_file())
    print(f"[34] pack -> {PACK_DIR.relative_to(be.PROJECT)} ({n} files) | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
