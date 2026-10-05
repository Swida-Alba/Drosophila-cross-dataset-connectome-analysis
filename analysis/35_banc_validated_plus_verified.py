#!/usr/bin/env python
"""35: publish BANC's validated clock table the way `26` publishes male-CNS's — one script, one published file.

Question
    `26` composes `MCNS_validated_245.csv` straight from `16`'s committed roster plus the route
    population and the pack: the published folder holds ONE male-CNS file, and no intermediate
    validated table ever sits beside it. BANC now has the same shape of answer — `27`'s revalidation
    removes 16 uncorrected rejections, `32`–`34` verify and pack one addition (`SMP540`
    `720575941461367507`, a FAFB `DN1pD` candidate) — so compose BANC the same way: from the
    ROSTER, plus the certified removal, plus the verified addition, into ONE published file.

The composition
    `16`'s committed roster (213 rows, drift-checked against a fresh build) MINUS the removal set
    `27` certified in its own run manifest (`removed_rows`, gated by input sha256 so it cannot
    apply to a roster that has moved) PLUS one `verified_added` row: `mapper_status =
    verified_added`, `fafb_mapped_type` and `match_annotation` BLANK, `custom_annotation = DN1pD`
    (the pack's letter, traced to `33`'s run bytes), `settled_type = DN1pD` by `16.settled_type()`
    (basis `curated`). Every surviving row's settled column is re-derived here by `16`'s rule,
    never copied — and the recomposed 197-row base must equal, cell for cell, the 197 table `27`
    published (archived at `archive/2026-10-05_superseded-validated-197/`), which is the proof
    that this script and `27` read the roster the same way.

Inputs
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (`16`) — the roster, the base, read
        verbatim; the freshly built table must equal it.
    `records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json` (`27`) — the removal
        certification: `removed_rows` plus the input digests that make it applicable.
    `archive/2026-10-05_superseded-validated-197/data/clock_validated_expanded/BANC_validated_197.csv`
        — the continuity witness: what `27` published, which the recomposition must reproduce.
    `data/processed/BANC_candidate_SMP540_map_back_FAFB/{SMP540_to_FAFB_DN1pD_mapping.csv,
    pack_manifest.json}` (`34`) — the evidence pack.
    `user_data/banc_verified_additions.csv` — the curation; curation set == pack set == added set.
    `analysis/16_native_and_mapper_tables.py` — imported for `settled_type()` and
        `fafb_clock_types()`, so `26`/`27`/`35` cannot drift on what one type per neuron means.

Outputs
    `data/clock_validated_expanded/BANC_validated_198.csv` — 198 rows × `27`'s eleven columns; the
        ONE published BANC validated file, as male-CNS's folder holds only the 245.
    `records/<date>_<producer>-banc-validated-198-verified/{run_manifest.json, provenance.json}`

Usage: python analysis/35_banc_validated_plus_verified.py [--dry-run]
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

ROSTER_CSV = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
REVAL_MANIFEST = "records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json"
WITNESS_197 = ("archive/2026-10-05_superseded-validated-197/"
               "data/clock_validated_expanded/BANC_validated_197.csv")
PACK_CSV = "data/processed/BANC_candidate_SMP540_map_back_FAFB/SMP540_to_FAFB_DN1pD_mapping.csv"
PACK_MANIFEST = "data/processed/BANC_candidate_SMP540_map_back_FAFB/pack_manifest.json"
ADDITIONS_CSV = "user_data/banc_verified_additions.csv"
OUT_NAME = "BANC_validated_198.csv"
#: the published basis this run is checked against, not a constant that defines the answer
EXPECT = {"roster_rows": 213, "roster_claims": 198, "removed": 16, "retyped": 6,
          "base_rows": 197, "base_claims": 182, "total": 198, "verified_added": 1,
          "banc_type": "SMP540", "claimed_fafb_type": "DN1pD"}
ADDED_STATUS = "verified_added"
SETTLED_COL = "settled_type"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_16():
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16_for35", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16_for35"] = mod
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="run the gates, write nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    roster = read(ROSTER_CSV)
    pack = read(PACK_CSV)
    pack_man = json.loads((be.PROJECT / PACK_MANIFEST).read_text(encoding="utf-8"))
    add = read(ADDITIONS_CSV)
    reval = json.loads((be.PROJECT / REVAL_MANIFEST).read_text(encoding="utf-8"))
    m16 = load_16()
    clock_types = m16.fafb_clock_types()
    columns = list(roster.columns)
    print(f"[35] roster {ROSTER_CSV}: {len(roster)} rows | pack: {len(pack)} row | "
          f"curation: {len(add)} rows | reval manifest: {len(reval['removed_rows'])} removed")

    problems: list[str] = []

    # --- the roster is live, and the removal certification applies to THIS roster ---------------
    base_built, _cols, base_counts, _meta = m16.build("BANC", m16.VOLUMES["BANC"])
    if not base_built.equals(roster):
        problems.append(f"freshly built 16 table != committed {ROSTER_CSV} -- re-run 14/15/16 "
                        "or expect this export to move")
    if sha256(be.PROJECT / ROSTER_CSV) != reval["inputs"][ROSTER_CSV]["sha256"]:
        problems.append(f"the roster's sha256 does not match `27`'s certification "
                        f"({REVAL_MANIFEST}) -- the roster moved after 27 ran; re-run 27 first")
    ann_csv = next(k for k in reval["inputs"] if k.endswith("tmvev_banc_unmatched_annotations.csv"))
    if sha256(be.PROJECT / ann_csv) != reval["inputs"][ann_csv]["sha256"]:
        problems.append("the curator's annotation file moved after 27 certified it -- re-run 27")

    removed = [r["bodyId"] for r in reval["removed_rows"]]
    retyped = list(reval["census"]["retained_retyped_bodyIds"])
    if len(removed) != EXPECT["removed"] or len(retyped) != EXPECT["retyped"]:
        problems.append(f"the certification carries {len(removed)} removed / {len(retyped)} "
                        f"retyped, expected {EXPECT['removed']} / {EXPECT['retyped']}")
    if set(removed) & set(retyped):
        problems.append("a bodyId is both removed and retyped in the certification")
    missing = sorted(set(removed) - set(roster.bodyId))
    if missing:
        problems.append(f"{len(missing)} certified removals are not roster rows: {missing[:4]}")
    if len(roster) != EXPECT["roster_rows"]:
        problems.append(f"roster has {len(roster)} rows, expected {EXPECT['roster_rows']}")
    if int((roster.mapper_status == "claimed").sum()) != EXPECT["roster_claims"]:
        problems.append(f"roster claims {int((roster.mapper_status=='claimed').sum())}, "
                        f"expected {EXPECT['roster_claims']}")

    # --- the three sources name the same ONE neuron, and the letter is traced ------------------
    added_ids = set(add.target_bodyId)
    pack_ids = set(pack.bodyId)
    if added_ids != pack_ids or len(added_ids) != 1:
        problems.append(f"curation {sorted(added_ids)} != pack {sorted(pack_ids)} -- the two "
                        "sources must tile exactly the added set")
    prow = pack.iloc[0] if len(pack) else None
    if prow is not None:
        if prow.claimed_fafb_type != EXPECT["claimed_fafb_type"]:
            problems.append(f"pack letter {prow.claimed_fafb_type} != the expected "
                            f"{EXPECT['claimed_fafb_type']} -- update EXPECT deliberately when the "
                            "claim genuinely changes")
        if prow.claimed_fafb_type not in clock_types:
            problems.append(f"pack letter {prow.claimed_fafb_type} is outside AGENTS.md §0's "
                            f"{len(clock_types)} clock types")
        if prow.banc_type != EXPECT["banc_type"]:
            problems.append(f"pack banc_type {prow.banc_type} != {EXPECT['banc_type']}")
        ev_run = be.PROJECT / prow.evidence_run
        summary = ev_run / "summary.json"
        if not summary.is_file():
            problems.append(f"the pack's evidence run {prow.evidence_run} is gone")
        elif sha256(summary) != prow.evidence_run_sha256:
            problems.append("the pack's evidence_run_sha256 does not match the summary.json on "
                            "disk -- the run moved after packing")
        if sha256(be.PROJECT / PACK_CSV) != pack_man["mapping_csv"]["sha256"]:
            problems.append("the pack manifest does not certify the mapping CSV on disk")
    if added_ids & (set(removed) | set(retyped)):
        problems.append("the addition sits in 27's removed/retyped lists -- a verified addition "
                        "comes from outside the disposition pass")
    if added_ids & set(roster.bodyId):
        problems.append("the addition is already a roster row -- it belongs to 16's tiers")

    # --- compose: roster verbatim MINUS the certified removals, order preserved -----------------
    base = roster[~roster.bodyId.isin(removed)].reset_index(drop=True)
    if len(base) != EXPECT["base_rows"]:
        problems.append(f"base has {len(base)} rows, expected {EXPECT['base_rows']}")
    if int((base.mapper_status == "claimed").sum()) != EXPECT["base_claims"]:
        problems.append(f"base carries {int((base.mapper_status=='claimed').sum())} claims, "
                        f"expected {EXPECT['base_claims']}")
    if not base[columns].equals(roster.loc[~roster.bodyId.isin(removed), columns]
                                .reset_index(drop=True)):
        problems.append("a surviving row is not 16's value -- this script edited the roster")

    # the settled column is derived by 16's rule for every surviving row, never copied, and the
    # recomposition must reproduce what 27 published -- cell for cell
    settled, basis = {}, {}
    for r in base.itertuples():
        settled[r.bodyId], basis[r.bodyId] = m16.settled_type(r.custom_annotation,
                                                              r.fafb_mapped_type,
                                                              r.match_annotation)
    base[SETTLED_COL] = [settled[b] for b in base.bodyId]
    witness = read(WITNESS_197)
    if list(witness.columns) != list(base.columns):
        problems.append(f"the continuity witness {WITNESS_197} has {len(witness.columns)} columns, "
                        f"the recomposition has {len(base.columns)}")
    elif not base.equals(witness):
        diff = [c for c in base.columns if not base[c].equals(witness[c])]
        problems.append(f"the recomposed base does not reproduce the 197 `27` published "
                        f"({WITNESS_197}): columns differing {diff} -- the removal/settle "
                        "re-derivation and the certification disagree")

    # --- the verified addition, appended last ----------------------------------------------------
    out = base
    if prow is not None and not problems:
        settled_value, settled_basis = m16.settled_type(EXPECT["claimed_fafb_type"], "", "")
        if settled_value != EXPECT["claimed_fafb_type"]:
            problems.append(f"16.settled_type() settled the added row to {settled_value!r} "
                            f"({settled_basis}) -- the rule and this run disagree")
        out = pd.concat([out, pd.DataFrame([{
            "bodyId": prow.bodyId, "type": prow.banc_type, "instance": prow.instance,
            "Class": "", "Sub Class": "", "is_native": "false",
            "mapper_status": ADDED_STATUS, "fafb_mapped_type": "",
            "custom_annotation": EXPECT["claimed_fafb_type"], "match_annotation": "",
            SETTLED_COL: settled_value}])], ignore_index=True)
    if len(out) != EXPECT["total"]:
        problems.append(f"output has {len(out)} rows, expected {EXPECT['total']}")
    if out.bodyId.duplicated().any():
        problems.append("duplicate bodyId in the output")
    if not out.iloc[:len(base)].equals(base):
        problems.append("a base row is not the recomposed value -- this script edited the base")
    added_out = out[out.mapper_status == ADDED_STATUS]
    if not added_out.fafb_mapped_type.eq("").all() or \
       not added_out.match_annotation.eq("").all():
        problems.append(f"a {ADDED_STATUS} row carries a mapped type or a token -- the mapping "
                        "never reached it and no disposition judged it")
    if int((out.mapper_status == "claimed").sum()) != EXPECT["base_claims"]:
        problems.append("the claim count moved -- an addition must not")
    if added_out.custom_annotation.ne(EXPECT["claimed_fafb_type"]).any():
        problems.append(f"the added row's annotation is not {EXPECT['claimed_fafb_type']}")

    # --- the settled column, re-derived over EVERY row including the addition -------------------
    for r in out.itertuples():
        s_val, b_val = m16.settled_type(r.custom_annotation, r.fafb_mapped_type,
                                        r.match_annotation)
        if getattr(r, SETTLED_COL) != s_val:
            problems.append(f"{r.bodyId}: the settled column {getattr(r, SETTLED_COL)!r} != "
                            f"16's rule {s_val!r}")
        settled[r.bodyId] = s_val
        basis[r.bodyId] = b_val
    bad = sorted(b for b, v in settled.items() if v and v not in clock_types)
    if bad:
        problems.append(f"{len(bad)} settled types sit outside §0's {len(clock_types)} types")
    ignored = sorted(r.bodyId for r in out.itertuples()
                     if r.custom_annotation and settled.get(r.bodyId) != r.custom_annotation)
    if ignored:
        problems.append(f"{len(ignored)} rows carry an annotation the settled column ignores")
    basis_census: dict[str, int] = {}
    for v in basis.values():
        basis_census[v] = basis_census.get(v, 0) + 1
    by_status: dict[str, dict[str, int]] = {}
    for r in out.itertuples():
        inner = by_status.setdefault(r.mapper_status, {})
        inner[basis[r.bodyId]] = inner.get(basis[r.bodyId], 0) + 1
    blank = [b for b, v in basis.items() if not settled.get(b)]
    if sum(basis_census.values()) != len(out):
        problems.append("the settled basis census does not close to the row count")
    if blank:
        problems.append(f"{len(blank)} rows settle blank -- BANC's validated table has never "
                        "carried a blank")

    if problems:
        raise SystemExit("[35] " + "; ".join(problems))

    print(f"[35] {len(out)} rows = roster {len(roster)} - {len(removed)} certified removals "
          f"(claims {EXPECT['roster_claims']} -> {EXPECT['base_claims']}) + 1 {ADDED_STATUS} "
          f"settled {EXPECT['claimed_fafb_type']} (adopt {prow.adopt}) | "
          f"basis {json.dumps(dict(sorted(basis_census.items())))} | continuity witness ok")

    new_bytes = out.to_csv(index=False).encode("utf-8")
    dest = be.PROJECT / "data" / "clock_validated_expanded" / OUT_NAME
    unchanged = dest.is_file() and dest.read_bytes() == new_bytes
    if args.dry_run:
        print(f"[35] --dry-run: output would be {'UNCHANGED' if unchanged else 'REWRITTEN'} "
              f"({len(new_bytes)} bytes, sha256 {hashlib.sha256(new_bytes).hexdigest()[:12]}…)")
        return 0

    superseded = None
    if not unchanged:
        superseded = be.archive_superseded(dest)
        if superseded:
            print(f"[35] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
        dest.write_bytes(new_bytes)
    else:
        print(f"[35] output UNCHANGED ({sha256(dest)[:12]}…) -- the derivation moved to the "
              "roster, the published bytes did not")

    record = be.new_record(f"{be.PRODUCER}-banc-validated-198-verified")
    arow = add.iloc[0]
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "columns": list(out.columns), "bytes": dest.stat().st_size,
                   "sha256": sha256(dest),
                   "superseded_to": (str(superseded.relative_to(be.PROJECT)) if superseded
                                     else None),
                   "unchanged": unchanged},
        "inputs": {ROSTER_CSV: {"sha256": sha256(be.PROJECT / ROSTER_CSV), "rows": len(roster)},
                   REVAL_MANIFEST: {"sha256": sha256(be.PROJECT / REVAL_MANIFEST)},
                   WITNESS_197: {"sha256": sha256(be.PROJECT / WITNESS_197)},
                   PACK_CSV: {"sha256": sha256(be.PROJECT / PACK_CSV)},
                   PACK_MANIFEST: {"sha256": sha256(be.PROJECT / PACK_MANIFEST)},
                   ADDITIONS_CSV: {"sha256": sha256(be.PROJECT / ADDITIONS_CSV)}},
        "base": {
            "derivation": "16's committed roster MINUS the removal set certified in 27's run "
                          "manifest PLUS the verified addition -- the MCNS alignment: 26 composes "
                          "the 245 from the roster, 35 composes the 198 from the roster; no "
                          "intermediate validated table is read",
            "roster": ROSTER_CSV,
            "removal_certification": REVAL_MANIFEST,
            "removed": len(removed), "retyped": len(retyped),
            "continuity_witness": WITNESS_197,
        },
        "census": {"rows": len(out), "claims": int((out.mapper_status == "claimed").sum()),
                   "mapper_status": {str(k): int(v) for k, v in
                                     out.mapper_status.value_counts().items()},
                   "settled_type_blank": len(blank),
                   "settled_basis_census": dict(sorted(basis_census.items())),
                   "settled_basis_by_mapper_status": {k: dict(sorted(v.items()))
                                                      for k, v in sorted(by_status.items())},
                   "types": int(out.type.nunique())},
        "graded_rows": [{"bodyId": prow.bodyId, "type": prow.banc_type,
                         "custom_annotation": EXPECT["claimed_fafb_type"],
                         "adopt": prow.adopt, "adopt_reason": prow.adopt_reason,
                         "window_call_census": prow.window_call_census,
                         "window_strong_census": prow.window_strong_census,
                         "window_best_rank_union": float(prow.window_best_rank_union),
                         "connectivity_rank1": prow.connectivity_rank1,
                         "connectivity_claimed_rank": int(prow.connectivity_claimed_rank),
                         "counter_evidence": prow.counter_evidence,
                         "evidence_run": prow.evidence_run}],
        "provenance_of_the_addition": {
            "who": arow.verified_by, "when": arow.verified_on, "method": arow.method,
            "evidence": arow.evidence, "pack": PACK_CSV,
            "population_table": "data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv",
        },
        "limits": [
            "this is a VALIDATED population, not a new claim basis: 15/16 are untouched and BANC's "
            "published claims stay 198 there, 182 here",
            "the name BANC_validated_198.csv was the FROZEN morning cut (198 rows / 183 claims, "
            "archived at archive/2026-10-05_superseded-validated-198/); THIS file is the roster "
            "minus 16 certified removals plus 1 verified -- same name, different table, and the "
            "run manifests disambiguate",
            f"the {ADDED_STATUS} row is the curator's tier: adopt {prow.adopt} with the window "
            "never strong and the nblast homonym recorded as counter-evidence; the grade lives "
            "HERE and in the pack, never as a CSV column",
            "27's own table is a WORKSPACE intermediate since this alignment "
            "(data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv); the published "
            "folder holds one file per volume, as male-CNS's does",
            "deck pages 3-4 and 28's BANC basis move with this file on their next render",
            "no DROCAT module ran here: 35 reads committed CSVs and the pack, so the dirty flag in "
            "provenance.json does not touch these numbers",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[35] {len(out)} rows -> {dest.relative_to(be.PROJECT)} "
          f"({dest.stat().st_size/1e3:.1f} kB, sha256 {sha256(dest)[:12]}…)"
          f"{' [unchanged]' if unchanged else ''}")
    print(f"[35] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
