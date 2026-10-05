#!/usr/bin/env python
"""26: publish the 245-neuron male-CNS clock route population with the s-CPDN3 allocation on it.

Question
    `23` built the route population (245 male-CNS neurons: 204 claimed + 15 pool-only + 26
    `route_added`), and `24`/`25` allocated those 26 -- the male-CNS `CB4091` and `SMP217` neurons --
    to a FAFB `s-CPDN3` letter. Write the population as ONE ROW PER NEURON in the shape the article
    already reads: `16`'s `MCNS_native_and_mapper.csv` columns, unchanged, carrying the allocation in
    the column that already exists for a curated type assignment -- `custom_annotation` -- plus the
    one column the article keeps asking for, `settled_type`: the single FAFB clock type each neuron
    resolves to once the mapper's answer and the annotation are read together.

Inputs
    `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` (`16`) -- the 219 pool-union rows,
        copied verbatim in its nine columns; this script writes no value into a row that `16`
        produced, and adds only the derived tenth.
    `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23`) -- where the 26
        `route_added` rows come from.
    `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv` (`24` via
        `25`) -- the allocation: `fafb_type_by_window_rule`, the union-window rule the user's
        "mostly `s-CPDN3C`/`D`" assertion was made on (top-3 by `rank_union` plus top-3 by `jaccard`).
    `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/pack_manifest.json` (`25`) -- its recorded census is
        the target this run must reproduce, so a pack that drifted is caught here, not published.
    `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` (`15`) -- the claim set, read only to prove it
        does not move.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` -- AGENTS.md §0's 21 clock types,
        re-derived through `16.fafb_clock_types()` rather than restated.

Outputs
    `data/clock_validated_expanded/MCNS_validated_245.csv`  245 rows: `16`'s nine columns in `16`'s
        order, plus the tenth, `settled_type` -- the ONE FAFB clock type each neuron resolves to
    `match_annotation` (BANC's revalidation column, added to `16` on 2026-10-05) is published EMPTY
        here: no disposition exists for male-CNS, and a gate refuses the run if `16` ever writes one
    `records/<date>_<producer>-mcns-validated-245/{run_manifest.json, provenance.json}`

What this table is, and what it is not
    `fafb_mapped_type` is untouched everywhere: male-CNS claims stay **204**, and the 26 `route_added`
    rows stay blank there. The allocation is an *annotation on the population*, not a mapper claim --
    adopting it into the claims is a `user_data/` curation that cascades `03 -> 15 -> 16 -> 23`.
    `settled_type` is the column the user asked for on 2026-10-04 to widen the original
    "no more columns than `16`'s table" contract by exactly one: it resolves the mapper's answer and
    the annotation into a single letter, through `16.settled_type()`, so it is derived here and never
    re-decided -- and it is NOT a claim, because on the 26 `route_added` rows it carries `24`'s working
    allocation, which `fafb_mapped_type` still refuses to show. A figure that needs one type per neuron
    reads `settled_type`; a figure that needs the mapper's hesitation reads `fafb_mapped_type`; a figure
    that needs the mapper's *adoption* reads `mapper_status == "claimed"`.
    `25` grades 12 of the 26 `ready` and 14 `hold`, and that grade is still NOT a column, so read
    `pack_manifest.json` or the record before quoting a letter. `24` ran on a **dirty** DROCAT, so per
    AGENTS.md §5 these are working annotations.
    The 219 rows are `16`'s, including the 8 it already annotated from `user_data/`; a `custom_annotation`
    value from a person and a value from `24` are the same column with different provenance, which is
    why the manifest lists the source of every annotated row.

Usage: python analysis/26_mcns_validated_245.py [--dry-run]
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

BASE_CSV = "data/clock_native_and_mapper/MCNS_native_and_mapper.csv"
ROUTE_CSV = "data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv"
PACK_DIR = "data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB"
PACK_CSV = f"{PACK_DIR}/CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv"
PACK_MANIFEST = f"{PACK_DIR}/pack_manifest.json"
CLAIM_CSV = "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv"
OUT_DIR = be.PROJECT / "data" / "clock_validated_expanded"
OUT_NAME = "MCNS_validated_245.csv"
ADDED_STATUS = "route_added"
#: the column `24`'s allocation is published in
LETTER_COL = "fafb_type_by_window_rule"
#: `16`'s nine, in its order. Two gates use it: `16`'s live header must equal this list (an upstream
#  rename fails here rather than republishing under a new shape), and `23`'s header must equal it minus
#  the column `26` itself supplies (below). `match_annotation` is BANC's revalidation column, added to
#  `16` on 2026-10-05; male-CNS carries no dispositions, so it is published empty here.
MATCH_COL = "match_annotation"
EXPECTED_COLUMNS = ["bodyId", "type", "instance", "fafb_clock_type", "is_native",
                    "mapper_status", "fafb_mapped_type", "custom_annotation", MATCH_COL]
#: the tenth column, added on the user's 2026-10-04 instruction: the one type each neuron settles to.
#  It goes last, so `16`'s nine stay positionally where `16` put them and the verbatim check below
#  still compares cell for cell rather than by name.
SETTLED_COL = "settled_type"
OUT_COLUMNS = EXPECTED_COLUMNS + [SETTLED_COL]
#: `24`'s own column name for the same call, in the run folders `25` packed
RUN_LETTER_COL = "fafb_window_call"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_16():
    """AGENTS.md §0's clock-type set, via `16`'s own re-derivation (as `23` reuses `16.build()`)."""
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16_for26", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16_for26"] = mod
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="run the gates, write nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    base, route, pack = read(BASE_CSV), read(ROUTE_CSV), read(PACK_CSV)
    man25 = json.loads((be.PROJECT / PACK_MANIFEST).read_text(encoding="utf-8"))
    mod16 = load_16()          # the module owns both helpers this run reads: §0's types and the settle rule
    clock_types = mod16.fafb_clock_types()
    claims = read(CLAIM_CSV)

    print(f"[26] base {BASE_CSV}: {len(base)} rows | route {ROUTE_CSV}: {len(route)} rows "
          f"| pack {PACK_CSV}: {len(pack)} rows")
    print(f"[26] AGENTS.md §0 clock types re-derived: {len(clock_types)}"
          f" | claim pairs in {CLAIM_CSV}: {len(claims)}")

    added = route[route.mapper_status == ADDED_STATUS]
    problems: list[str] = []

    # --- shape: the published table is 16's columns, and 23's rows are the extra ones ---------
    if list(base.columns) != EXPECTED_COLUMNS:
        problems.append(f"16's live header is {list(base.columns)}, not the expected nine "
                        f"{EXPECTED_COLUMNS} -- update this script deliberately, not by relaxing it")
    if list(route.columns) != [c for c in EXPECTED_COLUMNS if c != MATCH_COL]:
        problems.append(f"23's header is {list(route.columns)}; this script publishes 16's nine, so "
                        f"23 must be those nine without {MATCH_COL}, the column 26 itself supplies "
                        "empty for male-CNS -- an upstream rename fails here, not in the output")
    if int(base[MATCH_COL].ne("").sum()):
        problems.append(f"{int(base[MATCH_COL].ne('').sum())} male-CNS rows carry a disposition in "
                        f"{MATCH_COL} -- that column is BANC's revalidation of a mapping, and there "
                        "is no such act in this roster (29 refuses a token here too)")
    if len(added) != len(pack):
        problems.append(f"{len(added)} route_added rows vs {len(pack)} allocation rows")
    if len(set(base.bodyId) | set(added.bodyId)) != len(route):
        problems.append(f"base ({len(base)}) + route_added ({len(added)}) does not tile the "
                        f"{len(route)}-row population")
    if set(base.bodyId) & set(added.bodyId):
        problems.append(f"a bodyId is both in 16's table and route_added: "
                        f"{sorted(set(base.bodyId) & set(added.bodyId))}")
    if base.bodyId.duplicated().any() or route.bodyId.duplicated().any():
        problems.append("a source table repeats a bodyId")

    # --- the 26 rows must be blank where the annotation is about to be written ----------------
    if not added.fafb_mapped_type.eq("").all():
        problems.append("a route_added row already carries a fafb_mapped_type, so it is a claim, "
                        "not an allocation")
    if not added.custom_annotation.eq("").all():
        problems.append("a route_added row already carries a custom_annotation -- 23 writes these "
                        "blank by gate, so a value here came from somewhere unrecorded")

    # --- the allocation itself -----------------------------------------------------------------
    dup = pack.bodyId[pack.bodyId.duplicated()].tolist()
    if dup:
        problems.append(f"the pack CSV repeats a bodyId: {sorted(set(dup))}")
    if set(pack.bodyId) != set(added.bodyId):
        problems.append(f"allocation/route_added bodyId sets differ: "
                        f"{sorted(set(pack.bodyId) ^ set(added.bodyId))}")
    letter = dict(zip(pack.bodyId, pack[LETTER_COL]))
    for b in sorted(set(added.bodyId)):
        v = letter.get(b, "")
        if not v:
            problems.append(f"{b}: no allocation letter in the pack CSV")
        elif v not in clock_types:
            problems.append(f"{b}: allocated {v!r} is not one of AGENTS.md §0's "
                            f"{len(clock_types)} FAFB clock types")
    census = {str(t): {str(k): int(v) for k, v in sub[LETTER_COL].value_counts().items()}
              for t, sub in pack.groupby("mcns_type")}
    if census != {k: {str(a): int(b) for a, b in v.items()}
                  for k, v in man25["mapping_csv"]["census_by_window_rule"].items()}:
        problems.append(f"allocation census {census} disagrees with 25's manifest "
                        f"{man25['mapping_csv']['census_by_window_rule']} -- repack with 25 first")
    # trace every published letter to `24`'s OWN run bytes, not to `25`'s derived CSV: the pack CSV is
    # a rebuild, so agreement with the run folders' `allocation.csv` is what makes a letter citable
    run_letters, run_sha = {}, {}
    for reading in man25["sources"]:
        f = be.PROJECT / PACK_DIR / "runs" / reading / "allocation.csv"
        if not f.is_file():
            problems.append(f"{reading}: the pack holds no allocation.csv to trace a letter to")
            continue
        run_sha[reading] = sha256(f)
        a = pd.read_csv(f, dtype=str, keep_default_na=False)
        if RUN_LETTER_COL not in a.columns:
            problems.append(f"{reading}: allocation.csv has no {RUN_LETTER_COL} column")
            continue
        run_letters[reading] = dict(zip(a.bodyId, a[RUN_LETTER_COL]))
    if len(run_letters) != len(man25["sources"]):
        problems.append(f"traced only {len(run_letters)} of {len(man25['sources'])} readings")
    for reading, m in run_letters.items():
        drift = sorted(b for b, v in m.items() if letter.get(b) != v)
        if drift:
            problems.append(f"{reading}: 25's pack letter differs from 24's own allocation.csv on "
                            f"{drift[:5]} -- the pack was rebuilt from something else")
    if len(run_letters) > 1 and len({frozenset(m.items()) for m in run_letters.values()}) > 1:
        problems.append("the two candidate-set readings no longer give the same letters")
    # 23 keeps 16's row order for its 219 rows and appends the 26, so the output can be 23's table with
    # one column filled -- which is what makes "the 219 are 16's verbatim" a positional check.
    if list(route[route.mapper_status != ADDED_STATUS].bodyId) != list(base.bodyId):
        problems.append("23's row order no longer carries 16's rows in 16's order, so the "
                        "positional verbatim check below would compare the wrong pairs")

    # --- the claim set does not move ----------------------------------------------------------
    claimed_now = int((base.mapper_status == "claimed").sum())
    if claimed_now != 204:
        problems.append(f"16's claimed count is {claimed_now}, not the published 204")
    claim_ids = set()
    for cell in claims.claimed_body_ids:
        claim_ids |= {s.strip() for s in str(cell).split(";") if s.strip()}
    overlap = sorted(set(added.bodyId) & claim_ids)
    if overlap:
        problems.append(f"a route_added neuron is in 15's claim set: {overlap} -- the two bases "
                        "of AGENTS.md §9 have been merged")

    if problems:
        raise SystemExit("[26] " + "; ".join(problems))

    out = route.copy()
    # 16's ninth column, published empty for every male-CNS row: the revalidation that fills it is a
    # BANC act (`22`/`27`), and the gate above refuses if 16 ever puts a token in this roster. The 26
    # route_added rows have no mapping to invalidate at all.
    out.insert(EXPECTED_COLUMNS.index(MATCH_COL), MATCH_COL, [""] * len(out))
    out["custom_annotation"] = [letter[b] if st == ADDED_STATUS else ca for b, st, ca in
                                zip(out.bodyId, out.mapper_status, out.custom_annotation)]

    # the tenth column, derived by 16's own rule so this script never re-decides a neuron
    settled, basis = {}, {}
    for r in out.itertuples():
        try:
            settled[r.bodyId], basis[r.bodyId] = mod16.settled_type(r.custom_annotation,
                                                                    r.fafb_mapped_type,
                                                                    r.match_annotation)
        except ValueError as e:
            raise SystemExit(f"[26] {r.bodyId} ({r.type}): {e} -- the rule in 16.settled_type() "
                             "cannot be published for this row")
    out[SETTLED_COL] = [settled[b] for b in out.bodyId]

    # the 219 rows `16` produced must come out exactly as they went in, positionally: same rows,
    # same order, same eight cells -- only the 26 route_added rows' custom_annotation differs
    untouched = out[out.mapper_status != ADDED_STATUS].reset_index(drop=True)
    # the derived ninth column is deliberately NOT in this comparison: `settled_type` is this script's
    # addition, so the verbatim check is `16`'s eight, and a header rename upstream is refused above
    if not untouched[EXPECTED_COLUMNS].equals(base[EXPECTED_COLUMNS].reset_index(drop=True)):
        bad = [f"{c} ({int((untouched[c] != base[c]).sum())} rows)"
               for c in EXPECTED_COLUMNS if (untouched[c] != base[c]).any()]
        raise SystemExit(f"[26] the 219 rows are not 16's table verbatim; columns differing: {bad}")
    if list(out.columns) != OUT_COLUMNS or len(out) != 245:
        raise SystemExit(f"[26] wrote {len(out)} rows x {list(out.columns)}, wanted 245 x {OUT_COLUMNS}")

    # --- what settled_type may and may not say ---------------------------------------------------
    bad_letters = sorted({(b, v) for b, v in settled.items() if v and v not in clock_types})
    if bad_letters:
        raise SystemExit(f"[26] {len(bad_letters)} settled types sit outside AGENTS.md §0's "
                         f"{len(clock_types)} clock types: {bad_letters[:5]}")
    # the gate a `split(";")[0]` implementation breaks, which is the whole reason this column has a
    # rule: where a person or `24` settled a neuron, the settled letter IS the annotation
    ignored = sorted((r.bodyId, r.custom_annotation, getattr(r, SETTLED_COL)) for r in out.itertuples()
                     if r.custom_annotation and getattr(r, SETTLED_COL) != r.custom_annotation)
    if ignored:
        raise SystemExit(f"[26] {len(ignored)} rows carry an annotation the settled column ignores: "
                         f"{ignored[:3]}")
    guessed = sorted(r.bodyId for r in out.itertuples()
                     if not r.custom_annotation and len(mod16.split(r.fafb_mapped_type)) > 1
                     and getattr(r, SETTLED_COL))
    if guessed:
        raise SystemExit(f"[26] {len(guessed)} rows name two FAFB types with no curated pick yet still "
                         f"print a settled type ({guessed[:5]}) -- this column must stay blank where "
                         "nothing has settled the neuron")
    blank_claimed = sorted(out.loc[(out.mapper_status == "claimed") & out[SETTLED_COL].eq(""), "bodyId"])
    if blank_claimed:
        raise SystemExit(f"[26] {len(blank_claimed)} claimed rows settle to nothing "
                         f"({blank_claimed[:5]}) -- a claimed neuron is named by exactly one type or "
                         "carries a curated pick, so a blank here means those two columns disagree")
    branch_census = {}
    for v in basis.values():
        branch_census[v] = branch_census.get(v, 0) + 1
    if sum(branch_census.values()) != len(out):
        raise SystemExit(f"[26] settled basis census {branch_census} does not close to {len(out)} rows")
    blank = [b for b, v in settled.items() if not v]
    if len(blank) != branch_census.get("ambiguous", 0) + branch_census.get("none", 0):
        raise SystemExit(f"[26] {len(blank)} rows settle to nothing but the basis census reports "
                         f"{branch_census}")
    # how often the settled letter is NOT the cell's first token: the measurement that says this column
    # carries something a sorted cell does not, and that no positional read may stand in for it
    off_first_token = sorted(int(r.bodyId) for r in out.itertuples()
                             if r.custom_annotation and mod16.split(r.fafb_mapped_type)
                             and mod16.split(r.fafb_mapped_type)[0] != getattr(r, SETTLED_COL))
    if set(out.loc[out.mapper_status == ADDED_STATUS, "custom_annotation"]) & set(
            out.loc[out.mapper_status == ADDED_STATUS, "fafb_mapped_type"]):
        raise SystemExit("[26] a route_added row's annotation names a type its mapper cell claims")
    annotated = out[out.custom_annotation != ""]
    from_base = int(annotated.bodyId.isin(set(base.bodyId)).sum())
    if from_base + len(added) != len(annotated):
        raise SystemExit(f"[26] annotation census does not close: {len(annotated)} annotated, "
                         f"{from_base} from 16, {len(added)} from 24")

    basis_by_status = {}
    for r in out.itertuples():
        inner = basis_by_status.setdefault(r.mapper_status, {})
        inner[basis[r.bodyId]] = inner.get(basis[r.bodyId], 0) + 1
    basis_by_status = {k: dict(sorted(v.items())) for k, v in sorted(basis_by_status.items())}
    adopted_by = {"letter_by_type": {t: dict(sorted(v.items())) for t, v in census.items()},
                  "mapper_status": dict(sorted(out.mapper_status.value_counts().items())),
                  "rows": len(out), "columns": list(out.columns),
                  "custom_annotation_filled": len(annotated),
                  "from_16_user_data": from_base, "from_24_allocation": len(added),
                  "fafb_mapped_type_nonempty": int((out.fafb_mapped_type != "").sum()),
                  "route_added_with_mapped_type": int(
                      (out[out.mapper_status == ADDED_STATUS].fafb_mapped_type != "").sum()),
                  "settled_type_filled": len(out) - len(blank),
                  "settled_type_blank": len(blank),
                  "settled_basis_census": dict(sorted(branch_census.items())),
                  "settled_basis_by_mapper_status": basis_by_status,
                  # 5 of the 8 multi-valued cells settle to something other than their own first token:
                  # the measurement that this column is not a positional read of fafb_mapped_type
                  "settled_type_differs_from_cell_first_token": off_first_token}
    print("[26] gates passed. " + json.dumps(adopted_by["mapper_status"]) +
          f" | annotated {from_base} (16) + {len(added)} (24) = {len(annotated)}"
          f" | letter census {json.dumps(adopted_by['letter_by_type'])}")
    print(f"[26] settled_type: {adopted_by['settled_type_filled']} of {len(out)} rows carry one letter, "
          f"{len(blank)} blank | basis {json.dumps(adopted_by['settled_basis_census'])}"
          f" | {len(off_first_token)} settle AWAY from their cell's first token "
          f"({', '.join(str(b) for b in off_first_token) or 'none'})")
    print(f"[26] fafb_mapped_type still non-empty on {adopted_by['fafb_mapped_type_nonempty']} rows "
          f"and on 0 of the 26 route_added rows -- the claim set did not move")
    print("[26] every published letter traced to `24`'s own run bytes: "
          + ", ".join(f"runs/{r}/allocation.csv {s[:12]}…" for r, s in run_sha.items())
          + " | the two candidate-set readings give identical letters "
            f"{len(run_letters) > 1 and len({frozenset(m.items()) for m in run_letters.values()}) == 1}")

    if args.dry_run:
        print("[26] --dry-run: nothing written")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR / OUT_NAME
    superseded = be.archive_superseded(dest)
    if superseded:
        print(f"[26] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
    out.to_csv(dest, index=False)

    record = be.new_record(f"{be.PRODUCER}-mcns-validated-245")
    grade = {str(r.bodyId): {"type": r.mcns_type, "custom_annotation": getattr(r, LETTER_COL),
                             "window_strength": r.window_strength, "adopt": r.adopt,
                             "internal_frame_letter": r.fafb_type_by_internal_frame,
                             "frames_agree": r.frames_agree,
                             "adopt_reason": r.adopt_reason}
             for r in pack.itertuples()}
    hold_n = sum(1 for v in grade.values() if v["adopt"] == "hold")
    ready_n = sum(1 for v in grade.values() if v["adopt"] == "ready")
    agree_n = sum(1 for v in grade.values() if v["frames_agree"] == "agree")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "columns": list(out.columns), "bytes": dest.stat().st_size,
                   "sha256": sha256(dest),
                   "superseded_to": (str(superseded.relative_to(be.PROJECT)) if superseded else None)},
        "inputs": {rel: {"sha256": sha256(be.PROJECT / rel)}
                   for rel in (BASE_CSV, ROUTE_CSV, PACK_CSV, PACK_MANIFEST, CLAIM_CSV)},
        "row_order": "23's route-population order: 16's 219 rows in 16's own order, then the 26 "
                     "route_added rows (checked positionally, not assumed)",
        "census": adopted_by,
        "graded_rows": grade,
        "provenance_of_the_column": {
            "16 rows": "unchanged, including the custom_annotation values `16` took from "
                       "`user_data/mcns_{double_claimed_assignments,mapped_type_annotations}.csv`",
            "26 route_added rows": f"`{PACK_CSV}` column `{LETTER_COL}` -- the union window "
                                   "(top-3 rank_union + top-3 jaccard) of the MCNS->FAFB `family` "
                                   "curated cell, `24`'s reading of the run's own "
                                   "`expansion/target_matches.csv`",
            "traced_to_run_bytes": {
                f"runs/{r}/allocation.csv": {"sha256": s, "column": RUN_LETTER_COL}
                for r, s in run_sha.items()},
            "both_readings_give_the_same_letters": len(run_letters) > 1,
            SETTLED_COL: "derived from the two columns above by `16.settled_type()` -- the annotation "
                         "when there is one, else the mapper's sole named type, else blank. Not a third "
                         "opinion: it re-decides nothing, and on the 26 route_added rows it carries "
                         "`24`'s working allocation, which fafb_mapped_type still refuses to show",
        },
        "limits": [
            "custom_annotation on a route_added row is NOT a mapper claim: fafb_mapped_type stays "
            "blank there and male-CNS claims stay 204 (AGENTS.md §9)",
            f"{SETTLED_COL} is not a claim either: on the 26 route_added rows it repeats that same "
            "working allocation, and it is blank exactly where two FAFB types are named with no pick -- "
            f"today that is {len(blank)} of {len(out)} rows",
            f"{hold_n} of the 26 are graded hold by 25, {ready_n} ready -- see graded_rows or "
            "pack_manifest.json before quoting a letter",
            f"the two frames disagree (window rule C 14 / D 6 vs male-CNS-internal D 15 / B 5, "
            f"agreeing on {agree_n} of 26); this table publishes the window rule and nothing else",
            "24 ran on a dirty DROCAT tree, so per AGENTS.md §5 this is a working table",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[26] {len(out)} rows -> {dest.relative_to(be.PROJECT)} "
          f"({dest.stat().st_size/1e3:.1f} kB, sha256 {sha256(dest)[:12]}…)")
    print(f"[26] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
