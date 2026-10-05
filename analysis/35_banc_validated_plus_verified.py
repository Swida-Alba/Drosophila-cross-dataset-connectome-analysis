#!/usr/bin/env python
"""35: publish BANC's validated clock table WITH the verified addition — `27`'s 197 rows verbatim + one `verified_added` row.

Question
    `26` published male-CNS's validated table as `16`'s roster verbatim PLUS the 26 `route_added`
    rows with their allocation letters, claims untouched. BANC now has the same shape of answer:
    `27`'s 197-row validated table (the curator's final pass, claims 182), and ONE neuron a person
    verified outside every mapper flow — `SMP540` (`720575941461367507`), a candidate of FAFB
    `DN1pD`, packed with map-back evidence by `34`. Can the two be published as ONE table, the
    addition settled by `16`'s own rule and graded in the manifest, without moving a single claim?

The row
    `mapper_status = verified_added` (`32`'s tier), `fafb_mapped_type` and `match_annotation`
    BLANK — no flow reaches it and no disposition judges it — `custom_annotation = DN1pD` (the
    curator's verified type), `settled_type = DN1pD` by `16.settled_type()` (basis `curated`,
    exactly what the 6 `not_mapped` SMP217 rows do with their hand-assigned `s-CPDN3A`).

Inputs
    `data/clock_validated_expanded/BANC_validated_197.csv` (`27`) — the base, copied verbatim; its
        sha256 must equal the 197 run's own manifest.
    `records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json` — that witness.
    `data/processed/BANC_candidate_SMP540_map_back_FAFB/{SMP540_to_FAFB_DN1pD_mapping.csv, pack_manifest.json}`
        (`34`) — the evidence pack; the letter comes from ITS `claimed_fafb_type`, traced to `33`'s
        run bytes by the sha256 the pack records.
    `user_data/banc_verified_additions.csv` — the curation; curation set == pack set == added set.
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (`16`) — the roster, read only to
        prove the claim count behind the base has not moved.
    `analysis/16_native_and_mapper_tables.py` — imported for `settled_type()` and `fafb_clock_types()`,
        so `26`/`27`/`35` cannot drift on what one type per neuron means.

Outputs
    `data/clock_validated_expanded/BANC_validated_198.csv` — 198 rows × `27`'s eleven columns
        (the frozen predecessor of this name is the ARCHIVED morning cut at
        `archive/2026-10-05_superseded-validated-198/`; this file is 197 + 1 verified, a different
        table whose manifest says so).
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

BASE_CSV = "data/clock_validated_expanded/BANC_validated_197.csv"
BASE_MANIFEST = "records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json"
PACK_CSV = "data/processed/BANC_candidate_SMP540_map_back_FAFB/SMP540_to_FAFB_DN1pD_mapping.csv"
PACK_MANIFEST = "data/processed/BANC_candidate_SMP540_map_back_FAFB/pack_manifest.json"
ADDITIONS_CSV = "user_data/banc_verified_additions.csv"
ROSTER_CSV = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
OUT_NAME = "BANC_validated_198.csv"
#: the published basis this run is checked against, not a constant that defines the answer
EXPECT = {"base_rows": 197, "base_claims": 182, "total": 198, "verified_added": 1,
          "banc_type": "SMP540", "claimed_fafb_type": "DN1pD"}
ADDED_STATUS = "verified_added"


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

    base = read(BASE_CSV)
    pack = read(PACK_CSV)
    pack_man = json.loads((be.PROJECT / PACK_MANIFEST).read_text(encoding="utf-8"))
    add = read(ADDITIONS_CSV)
    roster = read(ROSTER_CSV)
    base_man = json.loads((be.PROJECT / BASE_MANIFEST).read_text(encoding="utf-8"))
    m16 = load_16()
    clock_types = m16.fafb_clock_types()
    columns = list(base.columns)
    print(f"[35] base {BASE_CSV}: {len(base)} rows | pack {PACK_CSV}: {len(pack)} row | "
          f"curation: {len(add)} rows")

    problems: list[str] = []

    # --- the base IS the file the 197 run wrote, and its claims have not moved -----------------
    if sha256(be.PROJECT / BASE_CSV) != base_man["output"]["sha256"]:
        problems.append(f"{BASE_CSV} is not the file the 197 run's manifest certifies "
                        f"({base_man['output']['sha256'][:12]}…) -- re-run 27 or expect this "
                        "export to move")
    if len(base) != EXPECT["base_rows"]:
        problems.append(f"base has {len(base)} rows, expected {EXPECT['base_rows']}")
    base_claims = int((base.mapper_status == "claimed").sum())
    if base_claims != EXPECT["base_claims"]:
        problems.append(f"base carries {base_claims} claims, expected {EXPECT['base_claims']}")
    if int((roster.mapper_status == "claimed").sum()) != 198:
        problems.append("16's roster claim count is not 198 -- the roster moved under the base")
    if set(base.mapper_status) & {ADDED_STATUS}:
        problems.append(f"the base already carries a {ADDED_STATUS} row -- re-running on the "
                        "output of an earlier run would double-add")
    settled_col = "settled_type"
    if settled_col not in columns or columns[-1] != settled_col:
        problems.append(f"base columns {columns} do not end with {settled_col} -- 27's shape moved")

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
        # trace the pack's letter to 33's own run bytes, the way 26 traced letters to 24's runs
        ev_run = be.PROJECT / prow.evidence_run
        summary = ev_run / "summary.json"
        if not summary.is_file():
            problems.append(f"the pack's evidence run {prow.evidence_run} is gone")
        elif sha256(summary) != prow.evidence_run_sha256:
            problems.append("the pack's evidence_run_sha256 does not match the summary.json on "
                            "disk -- the run moved after packing")
        else:
            s = json.loads(summary.read_text(encoding="utf-8"))
            if s["adopt"] not in ("ready", "hold"):
                problems.append(f"the evidence run's adopt is {s['adopt']!r}")
        if sha256(be.PROJECT / PACK_CSV) != pack_man["mapping_csv"]["sha256"]:
            problems.append("the pack manifest does not certify the mapping CSV on disk")

    # --- assemble: base verbatim, the addition appended ----------------------------------------
    out = base.copy()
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
            settled_col: settled_value}])], ignore_index=True)
    if len(out) != EXPECT["total"]:
        problems.append(f"output has {len(out)} rows, expected {EXPECT['total']}")
    if out.bodyId.duplicated().any():
        problems.append("duplicate bodyId in the output")
    if not out.iloc[:len(base)][columns].equals(base[columns]):
        problems.append("a base row is not 27's value -- this script edited the base instead of "
                        "extending it")
    added_out = out[out.mapper_status == ADDED_STATUS]
    if not added_out.fafb_mapped_type.eq("").all() or \
       not added_out.match_annotation.eq("").all():
        problems.append(f"a {ADDED_STATUS} row carries a mapped type or a token -- the mapping "
                        "never reached it and no disposition judged it")
    if int((out.mapper_status == "claimed").sum()) != EXPECT["base_claims"]:
        problems.append("the claim count moved -- an addition must not")
    if added_out.custom_annotation.ne(EXPECT["claimed_fafb_type"]).any():
        problems.append(f"the added row's annotation is not {EXPECT['claimed_fafb_type']}")

    # --- the settled column: derived by 16's rule for every row, never re-decided here ---------
    settled, basis = {}, {}
    for r in out.itertuples():
        settled[r.bodyId], basis[r.bodyId] = m16.settled_type(r.custom_annotation,
                                                              r.fafb_mapped_type,
                                                              r.match_annotation)
        if getattr(r, settled_col) != settled[r.bodyId]:
            problems.append(f"{r.bodyId}: 27's settled_type {getattr(r, settled_col)!r} != "
                            f"16's rule {settled[r.bodyId]!r} -- the base and the rule disagree")
    bad = sorted(b for b, v in settled.items() if v and v not in clock_types)
    if bad:
        problems.append(f"{len(bad)} settled types sit outside §0's {len(clock_types)} types")
    ignored = sorted(r.bodyId for r in out.itertuples()
                     if r.custom_annotation and settled[r.bodyId] != r.custom_annotation)
    if ignored:
        problems.append(f"{len(ignored)} rows carry an annotation the settled column ignores")
    basis_census: dict[str, int] = {}
    for v in basis.values():
        basis_census[v] = basis_census.get(v, 0) + 1
    by_status: dict[str, dict[str, int]] = {}
    for r in out.itertuples():
        inner = by_status.setdefault(r.mapper_status, {})
        inner[basis[r.bodyId]] = inner.get(basis[r.bodyId], 0) + 1
    blank = [b for b, v in settled.items() if not v]
    if sum(basis_census.values()) != len(out):
        problems.append("the settled basis census does not close to the row count")
    if blank:
        problems.append(f"{len(blank)} rows settle blank -- BANC's validated table has never "
                        "carried a blank (27's gate) and the addition settles")

    if problems:
        raise SystemExit("[35] " + "; ".join(problems))

    print(f"[35] {len(out)} rows = {len(base)} from 27 (claims {base_claims}) + 1 {ADDED_STATUS} "
          f"settled {EXPECT['claimed_fafb_type']} (basis curated, adopt "
          f"{prow.adopt}) | basis {json.dumps(dict(sorted(basis_census.items())))}")

    if args.dry_run:
        print("[35] --dry-run: nothing written")
        return 0

    dest = be.PROJECT / "data" / "clock_validated_expanded" / OUT_NAME
    superseded = be.archive_superseded(dest)
    if superseded:
        print(f"[35] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
    out.to_csv(dest, index=False)

    record = be.new_record(f"{be.PRODUCER}-banc-validated-198-verified")
    arow = add.iloc[0]
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "columns": list(out.columns), "bytes": dest.stat().st_size,
                   "sha256": sha256(dest),
                   "superseded_to": (str(superseded.relative_to(be.PROJECT)) if superseded
                                     else None)},
        "inputs": {BASE_CSV: {"sha256": sha256(be.PROJECT / BASE_CSV), "rows": len(base)},
                   PACK_CSV: {"sha256": sha256(be.PROJECT / PACK_CSV)},
                   PACK_MANIFEST: {"sha256": sha256(be.PROJECT / PACK_MANIFEST)},
                   ADDITIONS_CSV: {"sha256": sha256(be.PROJECT / ADDITIONS_CSV)},
                   ROSTER_CSV: {"sha256": sha256(be.PROJECT / ROSTER_CSV)}},
        "base": {"file": BASE_CSV, "run_manifest": BASE_MANIFEST,
                 "sha256_certified": base_man["output"]["sha256"]},
        "census": {"rows": len(out), "claims": int((out.mapper_status == "claimed").sum()),
                   "mapper_status": {str(k): int(v) for k, v in
                                     out.mapper_status.value_counts().items()},
                   "settled_type_filled": len(out) - len(blank), "settled_type_blank": len(blank),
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
            "archived at archive/2026-10-05_superseded-validated-198/); THIS file is 197 + 1 "
            "verified -- same name, different table, and the two manifests disambiguate",
            f"the {ADDED_STATUS} row is the curator's tier: adopt {prow.adopt} with the window "
            "never strong and the nblast homonym recorded as counter-evidence; the grade lives "
            "HERE and in the pack, never as a CSV column",
            "deck pages 3-4 and 28's BANC basis move with this file on their next render",
            "no DROCAT module ran here: 35 reads committed CSVs and the pack, so the dirty flag in "
            "provenance.json does not touch these numbers",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[35] {len(out)} rows -> {dest.relative_to(be.PROJECT)} "
          f"({dest.stat().st_size/1e3:.1f} kB, sha256 {sha256(dest)[:12]}…)")
    print(f"[35] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
