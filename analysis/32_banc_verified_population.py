#!/usr/bin/env python
"""32: BANC's verified clock population, one row per neuron — the roster plus the addition a person verified.

Question
    A BANC neuron can sit outside `16`'s 213-neuron clock roster and still be, by a person's verified
    reading, a candidate of a FAFB clock type. Male-CNS answered this with its 26 `route_added`
    neurons (`23`): a tier the mapping does not reach, added to the published population BY NAME so
    the validated table can carry it without implying the mapping ever claimed it. BANC's first such
    neuron is `SMP540` (`720575941461367507`): `pool_category` is EMPTY in every BANC TM VEV cell, so
    it is in no pool, no claim, and no disposition file — yet the backward pass names FAFB `DN1pD`
    as its top source in all six cells, gap fill grades it `high`, and the curator verified the
    candidacy by eye on the `DN1pD` branch scene. Can the 213 roster and the verified addition be
    written into ONE table, the way `23` wrote the 245?

`mapper_status`
    `16`'s four tiers are kept verbatim for the 213 (`claimed` 198 · `pooled` 2 · `evidence_reached` 7
    · `not_mapped` 6), and one new tier is added:

      verified_added   in this population by the curator's verification (`user_data/
                       banc_verified_additions.csv`), not by the mapping: no FAFB clock pair's pool
                       mentions the neuron at all (measured over `15`'s claimed/pool/valid columns),
                       it is in none of the 77 curated `unmatched` dispositions, and the witness run
                       left its `pool_category` empty — which is exactly WHY no downstream act ever
                       saw it.

    So `claimed + pooled + evidence_reached + not_mapped = 213` still holds inside this table (it is
    `16`'s set, re-derived and compared row for row), and `verified_added = 1` is the delta to 214.
    Nothing here moves a claim set: BANC stays 198 in `15`/`16` (AGENTS.md §9).

Inputs
    `user_data/banc_verified_additions.csv` — the hand-made curation: one row per verified addition
        (`volume`, `target_bodyId`, `banc_type`, `claimed_fafb_type`, `verified_by/on`, `method`,
        `evidence`, `note`). Read-only, as §3 requires.
    `analysis/16_native_and_mapper_tables.py` — imported for the 213-row base (its tiers are not
        restated here); the committed CSV is re-read as the drift check, as `23` does for male-CNS.
    `data/clock_mapped/fafb_clock_to_banc_v888.csv` (`15`) — every pair's `claimed_body_ids`,
        `pool_target_body_ids` and `valid_target_body_ids`, to measure that none mentions the addition.
    `user_data/tmvev_banc_unmatched_annotations.csv` — the 77 curated dispositions, to measure the
        addition is not among them.
    `data/clock_validated_expanded/BANC_validated_198.csv` (`35`) and `27`'s `run_manifest.json` —
        to measure the addition is not a removal or a retyped survivor, and that its only presence
        in the published table is this chain's own `verified_added` row.
    `data/clock_native/banc_clock_annotated.csv` (`14`) — `is_native` is `16`'s own membership test.
    `neuron_indexes/banc_v888/banc_v888_allneurons_neuron_df.parquet` — the volume's own
        `type`/`instance`/`Class`/`Sub Class` for the added row, bodyId read as str.
    `data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/`
        — the witness cell: the target's `target_matches` row must exist with an EMPTY
        `pool_category` (the structural why), and that cell's `backward_matches` top-1 source must be
        the claimed FAFB type.

Outputs
    `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` (214 rows, `16`'s ten
        columns; git-ignored per §3, sha-256 recorded beside it)
    `records/<date>_<producer>-banc-verified-population-214/{banc_verified_population_manifest.json,
    provenance.json}`

Versions
    target `banc_v888`; source `flywire_FAFB_v783`. No DROCAT module is imported: this reads
    committed tables, the curation, and one neuron index, as `16` does.

Usage: python analysis/32_banc_verified_population.py [--stamp <name>] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

WITNESS_CELL = ("data/type_mapping/full-map TM VEV/"
                "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849")
#: the direction root, NOT inside `TM VEV/`: a derived roster, not validation output, same reason
#: as `23`'s male-CNS table. It lives beside the direction's two producer folders because its
#: subject is the direction's whole verified population.
BASE_DIR = be.TYPE_MAPPING / "FAFB-to-BANC"
OUT_NAME = "BANC_clock_verified_population_214.csv"
BASE_CSV = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
MAPPED_CSV = "data/clock_mapped/fafb_clock_to_banc_v888.csv"
DISP_CSV = "user_data/tmvev_banc_unmatched_annotations.csv"
VALIDATED_CSV = "data/clock_validated_expanded/BANC_validated_198.csv"
VALIDATED_MANIFEST = ("records/2026-10-05_type_mapper-banc-validated-198-verified/run_manifest.json")
#: `27`'s certification keeps the removed/retyped lists the addition is gated against
REVAL_MANIFEST = ("records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json")
NATIVE_CSV = "data/clock_native/banc_clock_annotated.csv"
ADDITIONS_CSV = "user_data/banc_verified_additions.csv"
#: the published basis this table is checked against, not a constant that defines the answer
EXPECT = {"total": 214, "base_rows": 213, "claims": 198, "verified_added": 1,
          "banc_type": "SMP540", "claimed_fafb_type": "DN1pD"}
ADDED_STATUS = "verified_added"
#: the witness run must have seen the target but never pooled it — that emptiness is the why
WITNESS_POOL_CATEGORY = ""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_16():
    """Reuse `16`'s tier/settle logic instead of restating it (`23` imports it the same way)."""
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16"] = mod
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and print the census; write nothing")
    args = ap.parse_args()

    print(f"[32] stamp={args.stamp} target=banc_v888 source=flywire_FAFB_v783 "
          f"dry_run={args.dry_run}")
    checks: dict[str, object] = {}
    problems: list[str] = []

    # --- the curation: who verified what, and is it well-formed -------------------------------
    add = read(ADDITIONS_CSV)
    needed = {"volume", "target_bodyId", "banc_type", "instance", "claimed_fafb_type",
              "verified_by", "verified_on", "method", "evidence", "note"}
    if set(add.columns) != needed:
        problems.append(f"{ADDITIONS_CSV} columns {list(add.columns)} != {sorted(needed)}")
    if add.target_bodyId.duplicated().any():
        problems.append("the curation repeats a target_bodyId -- one neuron, two verdicts")
    if not (add.volume == "BANC").all():
        problems.append("a curation row names a volume other than BANC -- this script is the "
                        "BANC one, and a misfiled row would dock in the wrong direction")
    for r in add.itertuples():
        if r.banc_type != EXPECT["banc_type"] or r.claimed_fafb_type != EXPECT["claimed_fafb_type"]:
            problems.append(f"curation row {r.target_bodyId}: ({r.banc_type} -> "
                            f"{r.claimed_fafb_type}) is not the published addition "
                            f"({EXPECT['banc_type']} -> {EXPECT['claimed_fafb_type']}) -- update "
                            "this script's EXPECT deliberately when the curation genuinely grows")

    # --- the 213 base, built by 16 and checked against what 16 published ----------------------
    m16 = load_16()
    clock_types = m16.fafb_clock_types()
    base, _cols, base_counts, _meta = m16.build("BANC", m16.VOLUMES["BANC"])
    committed = read(BASE_CSV)
    if base.shape != committed.shape or not base.equals(committed):
        changed = [c for c in base.columns if c in committed.columns
                   and not base[c].equals(committed[c])] if base.shape == committed.shape else []
        problems.append(f"freshly built 16 table != committed {BASE_CSV} "
                        f"(rows {base.shape[0]} vs {committed.shape[0]}, columns changed {changed}) "
                        f"-- re-run 14/15/16 or expect this export to move")
    checks["base_rows"] = len(base)
    checks["base_mapper_status"] = {k: int(v) for k, v in
                                    base.mapper_status.value_counts().items()}
    if checks["base_mapper_status"].get("claimed", 0) != EXPECT["claims"]:
        problems.append(f"claimed: got {checks['base_mapper_status'].get('claimed', 0)}, "
                        f"published basis says {EXPECT['claims']}")
    columns = list(base.columns)

    # --- each verified addition must be the neuron the index says it is ------------------------
    idx = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet")
    idx["bodyId"] = idx.bodyId.astype(str)
    idx = idx.fillna("").astype(str)
    nat = read(NATIVE_CSV)
    nat_ids = set(nat.bodyId)
    base_ids = set(base.bodyId)
    validated = read(VALIDATED_CSV)
    validated_manifest = json.loads((be.PROJECT / VALIDATED_MANIFEST).read_text(encoding="utf-8"))
    reval_manifest = json.loads((be.PROJECT / REVAL_MANIFEST).read_text(encoding="utf-8"))
    mapped = read(MAPPED_CSV)
    mentioned: set[str] = set()
    for _, pr in mapped.iterrows():
        for col in ("claimed_body_ids", "pool_target_body_ids", "valid_target_body_ids"):
            mentioned |= {str(x) for x in m16.split(pr[col])}
    checks["pairs_scanned"] = len(mapped)
    disp = read(DISP_CSV)

    rows = base[columns].to_dict("records")
    added_ids: list[str] = []
    for r in add.itertuples():
        b = r.target_bodyId
        irow = idx[idx.bodyId == b]
        if len(irow) != 1:
            problems.append(f"{b}: the banc_v888 index has {len(irow)} rows for it -- the identity "
                            "of the addition is not one neuron")
            continue
        irow = irow.iloc[0]
        if irow["type"] != r.banc_type:
            problems.append(f"{b}: the curation says banc_type {r.banc_type}, the index says "
                            f"{irow['type']} -- the verified name and the volume disagree")
        if b in base_ids:
            problems.append(f"{b} is already a row of 16's 213 roster -- it belongs to 16's tiers, "
                            "not to this one")
        if b in set(validated.bodyId):
            present = validated.loc[validated.bodyId == b, "mapper_status"].tolist()
            if present and present != [ADDED_STATUS]:
                problems.append(f"{b} is a row of the validated table {VALIDATED_CSV} as "
                                f"{present} -- only this chain's own `{ADDED_STATUS}` row may be "
                                "there")
        if b in set(reval_manifest["census"]["retained_retyped_bodyIds"]) or \
                any(x["bodyId"] == b for x in reval_manifest["removed_rows"]):
            problems.append(f"{b} appears in 27's removed/retyped lists -- it went through the "
                            "disposition pass, which this tier must not double-report")
        if r.claimed_fafb_type not in clock_types:
            problems.append(f"{b}: claimed type {r.claimed_fafb_type} is not one of AGENTS.md §0's "
                            f"{len(clock_types)} clock types")
        if b in set(disp.target_bodyId):
            problems.append(f"{b} carries a curated disposition -- the unmatched pass already "
                            "judged it; a verified addition must come from outside that file")
        bmac = be.USER_DATA / "banc_mapped_type_annotations.csv"
        if bmac.is_file() and b in set(read("user_data/banc_mapped_type_annotations.csv").bodyId):
            problems.append(f"{b} is in banc_mapped_type_annotations.csv -- the roster-annotation "
                            "file and the verified-addition file must not name the same neuron")

        if b in mentioned:
            problems.append(f"{b} IS mentioned by a FAFB clock pair -- it belongs to 16's tiers, "
                            "not to this one")
        added_ids.append(b)
        rows.append({"bodyId": b, "type": irow["type"], "instance": irow["instance"],
                     "Class": irow["Class"], "Sub Class": irow["Sub Class"],
                     "is_native": str(b in nat_ids).lower(),
                     "mapper_status": ADDED_STATUS, "fafb_mapped_type": "",
                     "custom_annotation": "", "match_annotation": ""})

    # --- the witness cell saw the target and never pooled it -----------------------------------
    tm = pd.read_csv(be.PROJECT / WITNESS_CELL / "expansion" / "target_matches.csv",
                     dtype=str, keep_default_na=False)
    for b in added_ids:
        hit = tm[tm.target_bodyId == b]
        if len(hit) == 0:
            problems.append(f"{b}: the witness cell {WITNESS_CELL} has no target_matches row for "
                            "it -- the run the curation cites never saw the neuron")
            continue
        if set(hit.pool_category) != {WITNESS_POOL_CATEGORY}:
            problems.append(f"{b}: pool_category {sorted(set(hit.pool_category))} in the witness "
                            f"cell, expected only empty -- a pooled target belongs to 16's tiers, "
                            "not to this one")
        if set(hit.target_type) != {EXPECT["banc_type"]}:
            problems.append(f"{b}: the witness run's target_type {sorted(set(hit.target_type))} "
                            f"!= {EXPECT['banc_type']}")
    bw = pd.read_csv(be.PROJECT / WITNESS_CELL / "expansion" / "backward_matches.csv",
                     dtype=str, keep_default_na=False)
    for b in added_ids:
        hit = bw[bw.member_bodyId == b]
        if len(hit) == 0:
            problems.append(f"{b}: no backward_matches row in the witness cell")
            continue
        top1 = {f"{r.branch_source_type}/{r.branch_target_type}":
                f"{r.backward_top1_source_type}:{r.backward_top1_source_bodyId}"
                for r in hit.itertuples()}
        checks.setdefault("backward_top1_in_witness", {})[b] = top1
        wrong = {k: v for k, v in top1.items()
                 if not v.startswith(f"{EXPECT['claimed_fafb_type']}:")}
        if wrong:
            problems.append(f"{b}: the witness cell's backward top-1 source is not the verified "
                            f"{EXPECT['claimed_fafb_type']} on {sorted(wrong)} -- the curation and "
                            "the run disagree about what this neuron is a candidate OF")

    # --- assemble: 16's rows verbatim in 16's order, the addition appended last ----------------
    out = pd.DataFrame(rows, columns=columns)
    if len(out) != EXPECT["total"]:
        problems.append(f"total rows {len(out)} != the published verified population "
                        f"{EXPECT['total']}")
    if out.bodyId.duplicated().any():
        problems.append("duplicate bodyId in the 214")
    added_rows = out[out.mapper_status == ADDED_STATUS]
    if not added_rows.fafb_mapped_type.eq("").all() or \
       not added_rows.custom_annotation.eq("").all() or \
       not added_rows.match_annotation.eq("").all() or \
       added_rows.is_native.eq("true").any():
        problems.append(f"a {ADDED_STATUS} row carries a mapped type, an annotation, a token or "
                        "is_native=true -- that neuron is not extra-mapper")
    if not out.iloc[:len(base)][columns].equals(base[columns]):
        problems.append("a roster row is not 16's value -- this script edited the roster instead of "
                        "extending it")
    checks["banc_type_census"] = {k: int(v) for k, v in out.type.value_counts().items()}
    checks["mapper_status"] = {k: int(v) for k, v in out.mapper_status.value_counts().items()}

    if problems:
        raise SystemExit("[32] " + "; ".join(problems))

    dest = BASE_DIR / OUT_NAME
    print(f"[32] {len(out)} rows = {len(base)} from 16 ({checks['base_mapper_status']}) "
          f"+ {len(added_ids)} {ADDED_STATUS}")
    for b in added_ids:
        irow = idx[idx.bodyId == b].iloc[0]
        want = add.loc[add.target_bodyId == b, "claimed_fafb_type"].iloc[0]
        print(f"     {b} {irow['type']} ({irow['Class'] or 'no Class'}/"
              f"{irow['Sub Class'] or 'no Sub Class'}) -> {want} "
              f"| witness backward top-1 "
              f"{checks['backward_top1_in_witness'][b]}")
    if args.dry_run:
        print("[32] --dry-run: nothing written")
        return 0

    superseded = be.archive_superseded(dest)
    if superseded:
        print(f"[32] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
    out.to_csv(dest, index=False)

    record = be.new_record(f"{be.PRODUCER}-banc-verified-population-214")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "sha256": sha256(dest), "bytes": dest.stat().st_size,
                   "columns": columns, "superseded_to": (
                       str(superseded.relative_to(be.PROJECT)) if superseded else None)},
        "definition": {
            "total": "BANC's verified clock population: 16's 213-row roster + the additions "
                     "user_data/banc_verified_additions.csv verifies, mirroring 23's male-CNS "
                     "route population",
            "tiers_kept_from_16": ["claimed", "pooled", "evidence_reached", "not_mapped"],
            ADDED_STATUS: "in this population by the curator's verification, not by the mapping: "
                          "no FAFB clock pair mentions it (measured over "
                          f"{checks['pairs_scanned']} pairs, claimed/pool/valid columns), it is in "
                          "none of the 77 curated dispositions, and the witness cell left its "
                          "pool_category empty",
        },
        "curation": {c: add[c].tolist() for c in add.columns},
        "witness_cell": {"path": WITNESS_CELL,
                         "pool_category_required": WITNESS_POOL_CATEGORY,
                         "backward_top1": checks.get("backward_top1_in_witness", {})},
        "census": {**checks, "per_banc_type": checks["banc_type_census"]},
        "added_body_ids": sorted(added_ids),
        "validated_base": {"file": VALIDATED_CSV, "rows": len(validated),
                           "sha256": validated_manifest["output"]["sha256"]},
        "not_claimed": "This table changes no claim set: 16's tiers are byte-identical here, so "
                       "BANC stays 198 in 15/16 and 182 in the 197 validated basis (AGENTS.md "
                       "section 9).",
    }
    (record / "banc_verified_population_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                                   encoding="utf-8")
    be.write_provenance(record)
    print(f"[32] wrote {dest.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
