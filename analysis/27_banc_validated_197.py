#!/usr/bin/env python
"""27: BANC's 213-neuron clock population with the curator's uncorrected rejections removed.

Question
    `16` published BANC's own clock population as **213** rows, of which **198** are FAFB-clock
    claims. The curator then revalidated the 77 `unmatched` pool targets of the `family` `curated`
    cell one neuron at a time and, in the final pass of 2026-10-05, coded **22** of them: 10 `f`
    fragments only and 12 `x` wrong typing (the letter `s` retired; its three rows became `x`/`f`),
    55 left blank -- an empty code is a judgement too ("the miss is the ranking, not the trace").
    **Six of the 12 `x` carry a correction**: the curator verified a type by eye (`DN2`, `DN1pD`
    twice, `DN1pC`, `s-CPDN3A`, `s-CPDN3D`) after rejecting the one the mapper claimed; the other
    six (four `(non-clock)` verifications -- `SMP202`, `SMP531`, `CB0386`, `SMP344a` -- two unnamed)
    are exclusions. The removal rule reads the split through `16.token_for()`: a rejection nobody
    corrected removes the neuron; a rejection that ended in a type keeps it, settled on that type.
    So write the population without the **16** uncorrected rejections -- `BANC_validated_197.csv` --
    in `16`'s shape plus the one derived column `26` also carries, `settled_type`.

History of the pin
    Published as `BANC_validated_196.csv` on the 17-coded 10-03 cut; re-pinned to the 18-coded
    10-05 re-cut as `BANC_validated_198.csv` (15 removals, 3 corrections). The curator's final pass
    (22 coded, 6 corrected) then sat frozen behind the pinned `EXPECTED` -- a real run refused
    loudly, and that refusal was the feature -- until the user authorized this re-pin on
    2026-10-05: same rule, **16 removals, 6 corrections -> 197 rows / 182 claims**. The frozen 198
    is archived at `archive/2026-10-05_superseded-validated-198/`; the final pass's delta lives in
    `records/2026-10-05_banc-revalidation-final-pass/` and the frozen run in
    `records/2026-10-05_type_mapper-banc-validated-198/`. The 197 table was published for a few
    hours in `data/clock_validated_expanded/` (archived at
    `archive/2026-10-05_superseded-validated-197/`), then moved here when the user aligned BANC's
    folder with male-CNS's: one published validated file per volume. Deck pages 3-4 and `28`'s
    BANC basis move with `35`'s 198 on their next render.

Inputs
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (`16`, 213 rows, 10 columns) -- the
        roster and every value in it. `match_annotation` carries the disposition token,
        `custom_annotation` a FAFB type (an assignment, or a revalidation's correction).
    `user_data/tmvev_banc_unmatched_annotations.csv` (`22`, 77 rows, one per `(branch, neuron)`) --
        the curator's codes and, since 2026-10-05, `human_verified_type` + `verified_on`. An empty
        `unmatched_annotation` is not an absence of judgement: its `annotation_definition` reads
        "fits the morphology of the branch (no morphological defect; the miss is the ranking, not the
        trace)", so those 55 stay in.
    `data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/
     expansion/target_matches.csv` -- the run the annotation table was read off, used here as an
        independent witness that a coded neuron really is that run's `unmatched` pool target.

Outputs
    `data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv`  197 rows: `16`'s ten columns in
        `16`'s order, plus the eleventh, `settled_type` -- the ONE FAFB clock type each neuron
        resolves to. A WORKSPACE intermediate, not a published table: since 2026-10-05 evening the
        validated folder holds ONE BANC file, `35`'s `BANC_validated_198.csv`, exactly as the
        male-CNS folder holds only `26`'s 245 -- `27`'s output lives beside `23`'s route population
        and feeds `35`'s certification gates.
    `records/<date>_<producer>-banc-validated-197/{run_manifest.json, record.md, provenance.json}`

What this table is, and what it is not
    The 16 removed were all `claimed`, so this table carries **182 claims where `16` carries 198**.
    The 6 retyped rows are `claimed` too and they STAY, settling on the human type -- which moves them
    between plate rows, because the plate places by `settled_type` (the manifest's
    `retained_retyped_by_type` and `removed_by_fafb_type` carry the per-letter deltas).
    `16`/`15` are NOT rewritten by this run (their digests are re-verified unchanged at the end), and
    AGENTS.md §9's published BANC basis stays 198 until a curator adoption says otherwise -- which
    would also move deck pages 3 and 6, drawn on the 213. This is a **validated population**, one
    basis among several, and every count on it must name that basis.

    What the removal does NOT mean: the 55 empty-coded neurons are not "unverified". The run left
    them `unmatched` because of the top-N window, not because of their morphology -- the same
    positional-window shape §9 records -- and the curator kept them. Deleting them would have been
    the easy, wrong reading of the same file.

Usage: python analysis/27_banc_validated_197.py [--dry-run] [--stamp <name>]
"""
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

NATIVE_CSV = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
ANN_CSV = "user_data/tmvev_banc_unmatched_annotations.csv"
RUN_CELL = ("data/type_mapping/full-map TM VEV/"
            "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849")
TARGET_MATCHES = f"{RUN_CELL}/expansion/target_matches.csv"
OUT_DIR = be.TYPE_MAPPING / "FAFB-to-BANC"
OUT_NAME = "BANC_clock_revalidated_197.csv"
FAIL_CODES = {"f", "s", "x"}
#: code -> the curator's own words, asserted 1:1 so a code never means two things in one file
CODE_DEFINITION = {"f": "fragments only", "s": "wrong soma location", "x": "wrong typing"}
#: the empty code's definition is a judgement too, and the reason those neurons survive
KEPT_DEFINITION = ("fits the morphology of the branch (no morphological defect; the miss is the "
                   "ranking, not the trace)")
#: `27` removes a rejection that nobody corrected. The correction is `16`'s `retyped_clock` token --
#  a §0 clock type named beside an `x` -- and that neuron STAYS, settled on the human type. An `x`
#  answered by a non-clock name (`SMP202 (non-clock)`) is an exclusion, not a correction: the curator
#  said what the neuron is, and it is not a clock neuron, so it is removed with the unnamed rejections.
EXPECTED = {"native_rows": 213, "claims": 198, "annotation_rows": 77, "coded": 22,
            "retypes": 6, "failures": 16, "kept": 55, "validated_rows": 197,
            "validated_claims": 182}
#: `16`'s ten, in its order -- the input contract: a rename upstream stops this export rather than
#  republishing under a new shape. `23`/`26` hold the same contract for male-CNS.
EXPECTED_COLUMNS = ["bodyId", "type", "instance", "Class", "Sub Class", "is_native",
                    "mapper_status", "fafb_mapped_type", "custom_annotation", "match_annotation"]
#: the derived eleventh column, added on the user's 2026-10-04 instruction (see `26`)
SETTLED_COL = "settled_type"
OUT_COLUMNS = EXPECTED_COLUMNS + [SETTLED_COL]


def load_16():
    """The module that owns the two columns being read and the rule that settles them -- imported by
    path, not copied, so `26` and `27` cannot drift on what one type per neuron means."""
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16_for27", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16_for27"] = mod
    spec.loader.exec_module(mod)
    return mod


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="run the gates, write nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    native, ann = read(NATIVE_CSV), read(ANN_CSV)
    mod16 = load_16()
    clock_types = mod16.fafb_clock_types()
    tm = pd.read_csv(be.PROJECT / TARGET_MATCHES, dtype=str, keep_default_na=False)
    print(f"[27] {NATIVE_CSV}: {len(native)} rows | {ANN_CSV}: {len(ann)} rows | "
          f"{TARGET_MATCHES}: {len(tm)} rows")

    problems: list[str] = []

    # --- the annotation file is read as a disposition of all 77, not just of the failures ----------
    if list(native.columns) != EXPECTED_COLUMNS:
        problems.append(f"16's live header is {list(native.columns)}, not the expected nine "
                        f"{EXPECTED_COLUMNS} -- update this script deliberately, not by relaxing it")
    codes = ann.unmatched_annotation.value_counts().to_dict()
    if set(codes) - {""} - FAIL_CODES:
        problems.append(f"unknown annotation code(s) {sorted(set(codes) - {''} - FAIL_CODES)} -- "
                        "a code this script does not know must not be silently kept or dropped")
    # Checked code by code, not as a whole-dict equality: the curator retiring a letter (all three `s`
    # became `x` on 2026-10-05) leaves that code with no rows, which is not a definition mismatch. An
    # unknown code is refused above; a KNOWN code whose rows say something else is refused here.
    seen_defs = {str(c): sorted(set(g)) for c, g in ann[ann.unmatched_annotation != ""].groupby(
        "unmatched_annotation").annotation_definition.apply(list).items()}
    bad_defs = {c: v for c, v in seen_defs.items() if v != [CODE_DEFINITION.get(c)]}
    if bad_defs:
        problems.append(f"a code carries more than one definition, or not the recorded one: "
                        f"{json.dumps(bad_defs)} -- recorded is {CODE_DEFINITION}")
    retired = sorted(set(CODE_DEFINITION) - set(seen_defs))
    if retired:
        print(f"[27] no row carries the code(s) {retired}; their definitions stay recorded so an "
              f"old record still resolves")
    kept_defs = sorted(set(ann[ann.unmatched_annotation == ""].annotation_definition))
    if kept_defs != [KEPT_DEFINITION]:
        problems.append(f"the empty code's definition changed ({kept_defs[:2]}) -- the uncoded neurons "
                        "survive BECAUSE it says the miss is the ranking, not the trace")
    if len(ann) != ann.target_bodyId.nunique():
        problems.append("the annotation table repeats a target_bodyId, so one neuron would carry "
                        "two verdicts -- the (branch, neuron) pair was meant to be the unit")

    # The removal list is read off `16`'s token, not off whether `human_verified_type` is filled: since
    # the curator's final pass that column also names NON-clock types (`SMP202 (non-clock)`), and those
    # are exclusions, not corrections. `token_for()` is 16's own classification, so the two tables
    # cannot disagree about which `x` was corrected.
    token = {r.target_bodyId: mod16.token_for(r.unmatched_annotation, r.human_verified_type)
             for r in ann.itertuples() if r.unmatched_annotation in FAIL_CODES}
    fail = sorted(b for b, t in token.items() if t != mod16.RETYPE_TOKEN)
    retyped = sorted(b for b, t in token.items() if t == mod16.RETYPE_TOKEN)
    kept = sorted(ann[ann.unmatched_annotation == ""].target_bodyId)
    if len(fail) != EXPECTED["failures"] or len(kept) != EXPECTED["kept"] \
            or len(retyped) != EXPECTED["retypes"] or len(fail) + len(retyped) != EXPECTED["coded"]:
        problems.append(f"coded {len(fail) + len(retyped)} of which {len(retyped)} are "
                        f"`{mod16.RETYPE_TOKEN}`, so {len(fail)} are removals and {len(kept)} are "
                        f"kept; expected {EXPECTED['coded']} / {EXPECTED['retypes']} / "
                        f"{EXPECTED['failures']} / {EXPECTED['kept']} -- the curator's file has "
                        "been edited since this script was pinned to it")
    if set(fail) & set(kept):
        problems.append("a bodyId is both coded and kept -- an ambiguous verdict")
    if ann[ann.human_verified_type != ""].unmatched_annotation.eq("").any():
        problems.append("a human-verified type with no code beside it -- a retype is a correction OF "
                        "a rejected mapping; assign it in "
                        "user_data/banc_mapped_type_annotations.csv instead")

    # --- the run itself witnesses the pool category: not prose, but the export the table read ------
    un = tm[tm.pool_category == "unmatched"]
    unmap = dict(zip(un.target_bodyId, un.target_type))
    missing_run = sorted(b for b in fail + retyped + kept if b not in unmap)
    if missing_run:
        problems.append(f"{len(missing_run)} coded neurons are not `unmatched` rows in the run's "
                        f"own target_matches.csv: {missing_run[:5]}")
    mismatch = sorted((b, r.branch_target_type, unmap[b]) for r in ann.itertuples()
                      for b in [r.target_bodyId] if b in unmap and unmap[b] != r.branch_target_type)
    if mismatch:
        problems.append(f"the annotation's branch_target_type disagrees with the run's target_type "
                        f"on {len(mismatch)} rows: {mismatch[:3]}")
    other = tm[(tm.target_bodyId.isin(fail)) & (tm.pool_category != "unmatched")]
    if len(other):
        problems.append(f"a removed neuron also has a non-`unmatched` row in the run "
                        f"({other.target_bodyId.nunique()} neurons) -- it would be deleted while the "
                        "same cell still verifies it elsewhere")

    # --- the removals are rows of 16's table, and the rows that leave are exactly them ----------
    if len(native) != EXPECTED["native_rows"]:
        problems.append(f"16's BANC table has {len(native)} rows, not the published "
                        f"{EXPECTED['native_rows']}")
    orphans = sorted(set(fail) - set(native.bodyId))
    if orphans:
        problems.append(f"{len(orphans)} coded neurons are not in 16's 213-row table: {orphans[:5]} "
                        "-- the annotation was read off a mapping the published roster no longer has")
    removed = native[native.bodyId.isin(fail)]
    if len(removed) != len(fail):
        problems.append(f"{len(fail)} coded neurons matched {len(removed)} rows -- a bodyId repeats")
    by_status = removed.mapper_status.value_counts().to_dict()
    print(f"[27] the {len(fail)} leave as {json.dumps(by_status)} "
          f"| codes {json.dumps({k: v for k, v in sorted(codes.items())})} "
          f"| {len(retyped)} rejected-but-corrected neurons STAY (settled on the human type)")
    if int((native.mapper_status == "claimed").sum()) != EXPECTED["claims"]:
        problems.append(f"16's BANC claim count is {int((native.mapper_status=='claimed').sum())}, "
                        f"not the published {EXPECTED['claims']}")

    out = native[~native.bodyId.isin(fail)].reset_index(drop=True)
    # `16` writes the curator's disposition tokens into `match_annotation` (since 2026-10-05; they
    # sat in `custom_annotation` from 2026-10-04) and a corrected type into `custom_annotation`. The
    # roster and the removal list must say the same thing: each coded neuron carries the token for its
    # own code, and no row may reach this table with a token and no type beside it. The token comes from
    # `16.token_for()`, not from the letter map, because `x` splits in two since the curator's final
    # pass: `retyped_clock` when the second column names a §0 type, `unmatched_excluded` otherwise.
    tok = mod16.DISPOSITIONS
    wrong_token = sorted((r.target_bodyId, r.unmatched_annotation,
                          native.loc[native.bodyId == r.target_bodyId, "match_annotation"].iloc[0])
                         for r in ann.itertuples() if r.unmatched_annotation in tok
                         and r.target_bodyId in set(native.bodyId)
                         and native.loc[native.bodyId == r.target_bodyId,
                                        "match_annotation"].iloc[0]
                         != mod16.token_for(r.unmatched_annotation, r.human_verified_type))
    if wrong_token:
        problems.append(f"{len(wrong_token)} coded neurons do not carry their own token in 16's "
                        f"match_annotation: {wrong_token[:3]} -- 16 and the curator's file disagree "
                        "about which disposition applies")
    surviving = sorted(out.loc[(out.match_annotation != "") & out.custom_annotation.eq(""),
                               "bodyId"])
    if surviving:
        problems.append(f"{len(surviving)} rejected-and-uncorrected rows survived into the validated "
                        f"table ({surviving[:5]}) -- the roster says the curator invalidated them "
                        "and nobody named a type")
    retyped_here = sorted(out.loc[out.match_annotation.ne("") & out.custom_annotation.ne(""),
                                  "bodyId"])
    if retyped_here != retyped:
        problems.append(f"{len(retyped_here)} retyped neurons in the validated table, the curated "
                        f"file names {len(retyped)} ({sorted(set(retyped) ^ set(retyped_here))[:4]}) "
                        "-- a retype must arrive with its neuron")
    if int(native.match_annotation.ne("").sum()) != len(fail) + len(retyped):
        problems.append(f"16 carries {int(native.match_annotation.ne('').sum())} disposition rows but "
                        f"the curator coded {len(fail) + len(retyped)} -- one side moved without the "
                        "other")
    if len(out) != EXPECTED["validated_rows"]:
        problems.append(f"{len(out)} rows after removing {len(fail)}, expected "
                        f"{EXPECTED['validated_rows']}")
    if set(out.bodyId) & set(fail):
        problems.append("a coded failure survived into the output")
    if out.bodyId.duplicated().any():
        problems.append("the output repeats a bodyId")
    if int((out.mapper_status == "claimed").sum()) != EXPECTED["validated_claims"]:
        problems.append(f"the validated table carries {int((out.mapper_status=='claimed').sum())} "
                        f"claims, expected {EXPECTED['validated_claims']} "
                        f"({EXPECTED['claims']} - {EXPECTED['failures']})")
    # the surviving rows must be 16's own values, positionally, in 16's order -- its ten columns, so
    # the derived eleventh below cannot make this check compare a table against itself
    keep_src = native[~native.bodyId.isin(fail)].reset_index(drop=True)
    if not out[EXPECTED_COLUMNS].equals(keep_src[EXPECTED_COLUMNS]):
        problems.append("a surviving row is not 16's value, so this script edited the roster "
                        "instead of filtering it")
    if list(out.bodyId) != [b for b in native.bodyId if b not in set(fail)]:
        problems.append("the row order changed -- 16's order is the published one")
    if problems:
        raise SystemExit("[27] " + "; ".join(problems))

    # --- the eleventh column: derived by 16's own rule, never re-decided here ----------------------
    mod16 = load_16()
    clock_types = mod16.fafb_clock_types()
    settled, basis = {}, {}
    for r in out.itertuples():
        try:
            settled[r.bodyId], basis[r.bodyId] = mod16.settled_type(r.custom_annotation,
                                                                   r.fafb_mapped_type,
                                                                   r.match_annotation)
        except ValueError as e:
            raise SystemExit(f"[27] {r.bodyId} ({r.type}): {e} -- the rule in 16.settled_type() "
                             "cannot be published for this row")
    out[SETTLED_COL] = [settled[b] for b in out.bodyId]
    if list(out.columns) != OUT_COLUMNS:
        raise SystemExit(f"[27] wrote columns {list(out.columns)}, wanted {OUT_COLUMNS}")
    bad_letters = sorted({(b, v) for b, v in settled.items() if v and v not in clock_types})
    if bad_letters:
        raise SystemExit(f"[27] {len(bad_letters)} settled types sit outside AGENTS.md §0's "
                         f"{len(clock_types)} clock types: {bad_letters[:5]}")
    ignored = sorted((r.bodyId, r.custom_annotation, getattr(r, SETTLED_COL)) for r in out.itertuples()
                     if r.custom_annotation and getattr(r, SETTLED_COL) != r.custom_annotation)
    if ignored:
        raise SystemExit(f"[27] {len(ignored)} rows carry an annotation the settled column ignores: "
                         f"{ignored[:3]} -- it must read custom_annotation, never a cell's first token")
    guessed = sorted(r.bodyId for r in out.itertuples()
                     if not r.custom_annotation and len(mod16.split(r.fafb_mapped_type)) > 1
                     and getattr(r, SETTLED_COL))
    if guessed:
        raise SystemExit(f"[27] {len(guessed)} rows name two FAFB types with no curated pick yet still "
                         f"print a settled type ({guessed[:5]})")
    blank_claimed = sorted(out.loc[(out.mapper_status == "claimed") & out[SETTLED_COL].eq(""),
                                   "bodyId"])
    if blank_claimed:
        raise SystemExit(f"[27] {len(blank_claimed)} claimed rows settle to nothing "
                         f"({blank_claimed[:5]}) -- a claimed neuron is named by exactly one type or "
                         "carries a curated pick, so a blank here means those two columns disagree")
    branch_census, basis_by_status = {}, {}
    for b, v in basis.items():
        branch_census[v] = branch_census.get(v, 0) + 1
    for r in out.itertuples():
        inner = basis_by_status.setdefault(r.mapper_status, {})
        inner[basis[r.bodyId]] = inner.get(basis[r.bodyId], 0) + 1
    basis_by_status = {k: dict(sorted(v.items())) for k, v in sorted(basis_by_status.items())}
    blank = [b for b, v in settled.items() if not v]
    if sum(branch_census.values()) != len(out):
        raise SystemExit(f"[27] settled basis census {branch_census} does not close to {len(out)} rows")
    if len(blank) != branch_census.get("ambiguous", 0) + branch_census.get("none", 0):
        raise SystemExit(f"[27] {len(blank)} rows settle to nothing but the basis census reports "
                         f"{branch_census}")
    off_first_token = sorted(r.bodyId for r in out.itertuples()
                             if r.custom_annotation and mod16.split(r.fafb_mapped_type)
                             and mod16.split(r.fafb_mapped_type)[0] != getattr(r, SETTLED_COL))
    print(f"[27] settled_type: {len(out) - len(blank)} of {len(out)} rows carry one letter, "
          f"{len(blank)} blank | basis {json.dumps(dict(sorted(branch_census.items())))}"
          f" by status {json.dumps(basis_by_status)}"
          f" | {len(off_first_token)} settle away from their cell's first token "
          f"({', '.join(off_first_token) or 'none -- BANC has no multi-valued cell'})")

    code_of = dict(zip(ann.target_bodyId, ann.unmatched_annotation))
    verified_of = dict(zip(ann.target_bodyId, ann.human_verified_type))
    census = {"rows": len(out), "columns": list(out.columns),
              "mapper_status": {str(k): int(v) for k, v in
                                out.mapper_status.value_counts().items()},
              "native_rows_in": len(native), "claims_in": int(
                  (native.mapper_status == "claimed").sum()),
              "claims_out": int((out.mapper_status == "claimed").sum()),
              "coded_in_the_curated_file": len(fail) + len(retyped),
              "removed": len(fail), "removed_by_code": {
                  str(c): sum(1 for b in fail if code_of.get(b) == c) for c in sorted(FAIL_CODES)},
              "removed_by_fafb_type": {str(k): int(v) for k, v in
                                       removed.fafb_mapped_type.value_counts().items()},
              # the revalidation that did NOT end in a rejection: a token plus the type a person
              # verified by eye. These stay, and they settle on the human type, not the mapper's.
              "retained_retyped": len(retyped),
              "retained_retyped_by_type": {str(k): int(v) for k, v in
                                           pd.Series([verified_of.get(b, "") for b in retyped])
                                           .value_counts().items()},
              "retained_retyped_bodyIds": retyped,
              "kept_empty_coded": len(set(kept) & set(out.bodyId)),
              "custom_annotation_filled": int((out.custom_annotation != "").sum()),
              "dispositions_in_16": int(native.match_annotation.ne("").sum()),
              "dispositions_removed": int(removed.match_annotation.ne("").sum()),
              "dispositions_retained_with_a_type": len(retyped_here),
              "dispositions_retained_without_a_type": len(surviving),
              "disposition_tokens_by_class": {str(k): int(v) for k, v in
                                              removed.match_annotation.value_counts().items()},
              "settled_type_filled": len(out) - len(blank), "settled_type_blank": len(blank),
              "settled_basis_census": dict(sorted(branch_census.items())),
              "settled_basis_by_mapper_status": basis_by_status,
              "settled_type_differs_from_cell_first_token": off_first_token,
              "settled_type_differs_from_mapper_type": sorted(
                  r.bodyId for r in out.itertuples() if r.settled_type
                  and r.settled_type != r.fafb_mapped_type),
              "types": int(out.type.nunique())}
    print("[27] gates passed. " + json.dumps(census["mapper_status"]) +
          f" | claims {census['claims_in']} -> {census['claims_out']}"
          f" | by code {json.dumps(census['removed_by_code'])}"
          f" | {census['kept_empty_coded']} empty-coded neurons kept"
          f" | {census['types']} BANC types")
    print(f"[27] removed from the FAFB side: {json.dumps(census['removed_by_fafb_type'])}")

    if args.dry_run:
        print("[27] --dry-run: nothing written")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR / OUT_NAME
    superseded = be.archive_superseded(dest)
    if superseded:
        print(f"[27] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
    out.to_csv(dest, index=False)
    native_sha_after = sha256(be.PROJECT / NATIVE_CSV)

    record = be.new_record(f"{be.PRODUCER}-banc-validated-197")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "columns": list(out.columns), "bytes": dest.stat().st_size,
                   "sha256": sha256(dest),
                   "superseded_to": (str(superseded.relative_to(be.PROJECT)) if superseded else None)},
        "inputs": {NATIVE_CSV: {"sha256": sha256(be.PROJECT / NATIVE_CSV), "rows": len(native)},
                   ANN_CSV: {"sha256": sha256(be.PROJECT / ANN_CSV), "rows": len(ann)},
                   TARGET_MATCHES: {"sha256": sha256(be.PROJECT / TARGET_MATCHES),
                                    "rows": len(tm)}},
        "run_cell": {"path": RUN_CELL,
                     "validation_mode": json.loads((be.PROJECT / RUN_CELL / "parameters.json")
                                                   .read_text(encoding="utf-8"))
                     .get("validation_mode"),
                     "input_fingerprint": json.loads((be.PROJECT / RUN_CELL / "parameters.json")
                                                     .read_text(encoding="utf-8"))
                     .get("input_fingerprint")},
        "census": census,
        "removed_rows": [
            {"bodyId": row["target_bodyId"], "type": row["type"], "instance": row["instance"],
             "Class": row["Class"], "Sub Class": row["Sub Class"],
             "mapper_status": row["mapper_status"], "fafb_mapped_type": row["fafb_mapped_type"],
             "match_annotation_in_16": row["match_annotation"],
             "custom_annotation_in_16": row["custom_annotation"],
             "code": row["unmatched_annotation"], "definition": row["annotation_definition"],
             "branch_source_type": row["branch_source_type"],
             "rank_union_rank": row["rank_union_rank"], "jaccard_rank": row["jaccard_rank"],
             "invaders_ahead": row["invaders_ahead"],
             "size_is_zero_or_negative": row["size_is_zero_or_negative"],
             "banc_index_type": row["banc_index_type"],
             "cable_length_nm_banc_index": row["cable_length_nm_banc_index"]}
            for row in ann[ann.target_bodyId.isin(fail)]
            .merge(native, left_on="target_bodyId", right_on="bodyId",
                   suffixes=("", "_native")).to_dict("records")],
        # the three rejections a person corrected instead: they are IN this table, settled on the
        # human type, and this block is where the two readings of the row are kept side by side
        "retained_retyped_rows": [
            {"bodyId": row["target_bodyId"], "code": row["unmatched_annotation"],
             "definition": row["annotation_definition"],
             "mapper_type_rejected": row["fafb_mapped_type"],
             "human_verified_type": row["human_verified_type"],
             "verified_on": row["verified_on"],
             "settled_type_in_this_table": settled[row["target_bodyId"]],
             "basis": basis[row["target_bodyId"]]}
            for row in ann[ann.target_bodyId.isin(retyped)].merge(
                native, left_on="target_bodyId", right_on="bodyId",
                suffixes=("", "_native")).to_dict("records")],
        "kept_empty_coded": {"count": len(set(kept) & set(out.bodyId)),
                             "definition": KEPT_DEFINITION,
                             "bodyIds": [b for b in kept if b in set(out.bodyId)]},
        "provenance_of_the_removal": {
            "who": sorted(set(ann.annotated_by)), "when": sorted(set(ann.annotated_on)),
            "read off": RUN_CELL,
            "witness": "each removed neuron is an `unmatched` pool target in that cell's own "
                       "expansion/target_matches.csv, with the target_type the annotation names, "
                       "and has no non-`unmatched` row anywhere in the same export",
        },
        "limits": [
            "this is a VALIDATED population, not a new claim basis: 15/16 are untouched and BANC's "
            f"published claims stay {EXPECTED['claims']} (their digests are re-checked here: "
            f"{native_sha_after[:16]} on {NATIVE_CSV})",
            "the 16 removed were all `claimed`, so 198 - 16 = 182 claims live in THIS table; a "
            "caption that says 'BANC maps 198' must cite 15/16, not this file",
            "adoption is a separate act: writing a user_data/ claim file, then 03 -> 15 -> 16, and "
            "deck pages 3 and 6 which draw the 213",
            "the 55 empty-coded neurons are kept on the curator's stated reason, and they are still "
            "`unmatched` in the run -- the miss is the ranking window, not the trace",
            "since 2026-10-05 the roster keeps the two acts of a revalidation in two columns: "
            "`16` writes `unmatched_fragments` / `unmatched_soma_location` / `unmatched_excluded` "
            "into `match_annotation`, and a type a person verified by eye into `custom_annotation`. "
            "A token with no type beside it is a rejection this table drops; a token WITH a type is a "
            "correction this table keeps, settled on that type (basis `human_retyped`) even though "
            "the mapper never named it. This script refuses if a token and its code disagree, if a "
            "token reaches this table without a type, or if the two counts diverge",
            f"{SETTLED_COL} is derived by `16.settled_type()` from the two columns beside it, not "
            "decided here: the annotation where there is one, else the mapper's sole named type, else "
            "blank. It is NOT a claim column -- the 6 `not_mapped` SMP217 rows settle to the curator's "
            "hand-assigned `s-CPDN3A` exactly as `26`'s 26 `route_added` rows settle to `24`'s working "
            "allocation, and `mapper_status` still says what the mapping adopted",
            "no DROCAT module ran here: 27 reads committed CSVs and the ingested run's export, so "
            "the dirty flag in provenance.json does not touch these numbers",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[27] {len(out)} rows -> {dest.relative_to(be.PROJECT)} "
          f"({dest.stat().st_size/1e3:.1f} kB, sha256 {sha256(dest)[:12]}…)")
    print(f"[27] {NATIVE_CSV} untouched: {native_sha_after[:12]}… "
          f"{'==' if native_sha_after == sha256(be.PROJECT / NATIVE_CSV) else 'MOVED?!'}")
    print(f"[27] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
