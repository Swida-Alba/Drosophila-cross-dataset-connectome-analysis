#!/usr/bin/env python
"""23: the 245-neuron male-CNS clock route population, one row per neuron.

Question
    `ARTIFACT_INDEX.md` §2 publishes **245** as the male-CNS *route population* — 204 claimed +
    15 pool-only + `CB4091` (20) + `SMP217` (6) — and the MCNS->FAFB `family` cell of 2026-09-29
    was run against exactly its 42 MCNS types. Can that 245 be written out the way `16` writes
    the 219, so the 26 neurons the mapping does not reach sit in the same table as the ones it
    does, with their tier named instead of implied?

`mapper_status`
    `16`'s four tiers are kept verbatim for the 219 (`claimed` 204 · `pooled` 15 ·
    `evidence_reached` 0 · `not_mapped` 0), and one new tier is added:

      route_added   in the route population by the curator's decision (`12.ADDED_TYPES`), not by
                    the mapping: no FAFB clock pair's pool mentions the neuron at all, and the
                    MCNS->FAFB run dropped its type at stage 1 with `empty target pool — excluded`.

    So `claimed + pooled + evidence_reached + not_mapped = 219` still holds inside this table
    (it is `16`'s set, re-derived and compared row for row), and `route_added = 26` is the delta
    to 245. Nothing here moves a claim set: B stays 204 (`AGENTS.md` §9).

Inputs
    `data/type_mapping/*/TM VEV/type-map-validation_*` — the newest cell whose
    `parameters.json` says source `male-cns:v1.0` -> target `flywire_FAFB_v783`. Its `query_types`
    (42) defines the population and its `set_coverage.json -> source.per_type` key set (40)
    identifies the excluded types **structurally**, so a reworded run README cannot move this.
    `analysis/16_native_and_mapper_tables.py` is imported for the 219-row base (its tiers are not
    restated here) and its committed CSV is re-read as the drift check.
    `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` (`15`) — every pair's `claimed_body_ids` and
    `pool_target_body_ids`, to measure that no pool mentions the 26.
    `data/clock_native/mcns_native_clock.csv` (`14`) — `fafb_clock_type` and `is_native`.
    `neuron_indexes/male-cns_v1_0/neuron_index.parquet` — the volume's own `type`/`instance`,
    bodyId read as str.

Outputs
    `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (245 rows,
    the same 8 columns as `16`'s male-CNS table; git-ignored per §3, sha-256 recorded beside it)
    `records/<date>_<producer>-mcns-clock-route-population-245/{route_population_manifest.json,
    provenance.json}`

Versions
    target `male-cns:v1.0`; source `flywire_FAFB_v783`; mode `exact`. No DROCAT module is
    imported: this reads committed tables and one neuron index, as `16` does.

Usage: python analysis/23_mcns_clock_route_population_245.py [--stamp <name>] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SOURCE_DATASET = "flywire_FAFB_v783"
TARGET_DATASET = "male-cns:v1.0"
CELL_GLOB = "*/TM VEV/type-map-validation_*/parameters.json"
#: the direction root, NOT inside `TM VEV/`: this table is a derived roster, not validation
#: output, and §2 makes each folder's producer explicit. It lives beside the direction's two
#: producer folders because its subject is the direction's whole route population.
BASE_DIR = be.TYPE_MAPPING / "FAFB-to-MCNS"
OUT_NAME = "MCNS_clock_route_population_245.csv"
BASE_CSV = "data/clock_native_and_mapper/MCNS_native_and_mapper.csv"
MAPPED_CSV = "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv"
NATIVE_CSV = "data/clock_native/mcns_native_clock.csv"
#: the published basis this table is checked against, not a constant that defines the answer
EXPECT = {"total": 245, "base_rows": 219, "claimed": 204, "pooled": 15, "query_types": 42,
          "added_types": {"CB4091": 20, "SMP217": 6}}
ADDED_STATUS = "route_added"
COLUMNS = ["bodyId", "type", "instance", "fafb_clock_type", "is_native",
           "mapper_status", "fafb_mapped_type", "custom_annotation"]
#: a run names its stage-1 exclusions in prose; only the arrow pattern is load-bearing here
EXCLUDED_LINE = re.compile(r"^\s*-\s+(\S+)\s*->\s+\1:\s*empty target pool", re.M)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stamp_of(folder: Path) -> str:
    m = re.search(r"(\d{8}_\d{6})", folder.name)
    return m.group(1) if m else ""


def find_cell() -> Path:
    """Newest MCNS->FAFB TM VEV cell over EVERY direction folder.

    Direction-agnostic on purpose: `11`'s `FAFB-to-*` glob once sat over 40 dead scene links and
    reported "0 dead links" (`AGENTS.md` §7), so a walk that lists directions is the wrong shape.
    """
    roots = sorted((be.TYPE_MAPPING).glob(CELL_GLOB))
    cells = []
    for p in roots:
        try:
            params = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:  # a truncated copy is a discovery failure, not a skip
            raise SystemExit(f"[23] {p} unreadable: {exc}")
        if (params.get("source_dataset") == TARGET_DATASET
                and params.get("target_dataset") == SOURCE_DATASET):
            cells.append(p.parent)
    print(f"[23] TM VEV cells discovered ({len(roots)} folders scanned): "
          + ", ".join(str(c.relative_to(be.PROJECT)) for c in roots) or "none")
    if not cells:
        raise SystemExit(f"[23] no MCNS->FAFB cell under {CELL_GLOB} "
                         f"({len(roots)} folders scanned, none with this direction)")
    return max(cells, key=lambda c: (stamp_of(c), c.name))


def load_16():
    """Reuse `16`'s tier logic instead of restating it (`22` imports `12` the same way)."""
    p = be.ANALYSIS / "16_native_and_mapper_tables.py"
    spec = importlib.util.spec_from_file_location("tables16", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tables16"] = mod
    spec.loader.exec_module(mod)
    return mod


def mcns_index() -> pd.DataFrame:
    idx = pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet",
                          columns=["bodyId", "type", "instance"])
    idx["bodyId"] = idx.bodyId.astype(str)
    return idx.fillna("").astype(str)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and print the census; write nothing")
    args = ap.parse_args()

    print(f"[23] stamp={args.stamp} source={SOURCE_DATASET} target={TARGET_DATASET} "
          f"mode=exact dry_run={args.dry_run}")
    checks: dict[str, object] = {}
    problems: list[str] = []

    cell = find_cell()
    params = json.loads((cell / "parameters.json").read_text(encoding="utf-8"))
    query_types = list(params["query_types"])
    if len(query_types) != EXPECT["query_types"]:
        problems.append(f"query_types: got {len(query_types)}, published basis says "
                        f"{EXPECT['query_types']}")

    # The excluded types come from the run's own key set, not from its prose.
    cov = json.loads((cell / "set_coverage.json").read_text(encoding="utf-8"))
    per_type = set(cov["source"]["per_type"])
    excluded_types = sorted(set(query_types) - per_type)
    checks["run_source_total_queried"] = cov["source"]["total_queried"]
    checks["run_types_in_per_type"] = len(per_type)
    if set(query_types) & per_type != per_type:
        problems.append(f"set_coverage.source.per_type names types outside query_types: "
                        f"{sorted(per_type - set(query_types))}")
    # corroboration only: if the run's README moved wording the gate above still holds
    readme = (cell / "README.txt")
    prose = sorted(set(EXCLUDED_LINE.findall(readme.read_text(encoding="utf-8",
                                                               errors="replace")))) if readme.is_file() else []
    checks["readme_excluded_lines_agree"] = prose == excluded_types

    # --- the 219 base, built by 16 and checked against what 16 published -------------------
    m16 = load_16()
    base, native_cols, base_counts, _meta = m16.build("MCNS", m16.VOLUMES["MCNS"])
    committed = pd.read_csv(be.PROJECT / BASE_CSV, dtype=str, keep_default_na=False)
    b1 = base[COLUMNS].sort_values("bodyId").reset_index(drop=True)
    b2 = committed[COLUMNS].sort_values("bodyId").reset_index(drop=True)
    if b1.shape != b2.shape or not b1.equals(b2):
        diff = sorted(set(b1.columns) & set(b2.columns)) if b1.shape == b2.shape else []
        changed = [c for c in diff if b1.shape == b2.shape
                   and not b1[c].equals(b2[c])]
        problems.append(f"freshly built 16 table != committed {BASE_CSV} "
                        f"(rows {b1.shape[0]} vs {b2.shape[0]}, columns changed {changed}) "
                        f"-- re-run 14/15/16 or expect this export to move")
    checks["base_rows"] = len(base)
    checks["base_mapper_status"] = {k: int(v) for k, v in
                                    base.mapper_status.value_counts().items()}
    for tier in ("claimed", "pooled"):
        if checks["base_mapper_status"].get(tier, 0) != EXPECT[tier]:
            problems.append(f"{tier}: got {checks['base_mapper_status'].get(tier, 0)}, "
                            f"published basis says {EXPECT[tier]}")

    # --- the closure the run addressed, and the 26 it could not -----------------------------
    idx = mcns_index()
    compound = idx[idx.type.str.contains(",") & idx.type.apply(
        lambda s: any(x.strip() in set(query_types) for x in s.split(",")))]
    if len(compound):
        problems.append(f"{len(compound)} index rows carry a query type inside a comma-joined "
                        f"compound name; an exact match would silently drop them")
    pop = idx[idx.type.isin(query_types)].drop_duplicates("bodyId")
    if pop.bodyId.nunique() != len(pop):
        problems.append("closure has duplicate bodyIds")
    base_ids = set(base.bodyId)
    added = sorted(set(pop.bodyId) - base_ids)
    missing = sorted(base_ids - set(pop.bodyId))
    if missing:
        problems.append(f"{len(missing)} of 16's neurons are outside the run's 42-type closure "
                        f"({missing[:4]}) -- the two bases are not nested")
    added_census = pop[pop.bodyId.isin(added)].type.value_counts().to_dict()
    checks["closure_neurons"] = len(pop)
    checks["added_neurons"] = len(added)
    checks["added_type_census"] = added_census
    checks["added_types_excluded_by_run"] = excluded_types
    if sorted(added_census) != excluded_types:
        problems.append(f"types with no mapping ({sorted(added_census)}) != the types the run "
                        f"excluded at stage 1 ({excluded_types})")
    if added_census != EXPECT["added_types"]:
        problems.append(f"added type census {added_census} != the published "
                        f"{EXPECT['added_types']}")

    # Independent of the closure derivation: no FAFB clock pair's pool mentions any added neuron.
    mapped = pd.read_csv(be.PROJECT / MAPPED_CSV, dtype=str, keep_default_na=False)
    mentioned: set[str] = set()
    for _, r in mapped.iterrows():
        mentioned |= {str(x) for x in m16.split(r.claimed_body_ids)}
        mentioned |= {str(x) for x in m16.split(r.pool_target_body_ids)}
    overlap = sorted(mentioned & set(added))
    checks["pairs_scanned"] = len(mapped)
    checks["added_mentioned_by_any_pool"] = len(overlap)
    if overlap:
        problems.append(f"{len(overlap)} route-added neurons ARE in a FAFB clock pool "
                        f"({overlap[:4]}) -- they belong to 16's tiers, not to this tier")

    # --- assemble -------------------------------------------------------------------------
    native = pd.read_csv(be.PROJECT / NATIVE_CSV, dtype=str, keep_default_na=False)
    nat_ids = set(native.bodyId)
    fafb_native = dict(zip(native.bodyId, native.fafb_clock_type))
    own = pop.set_index("bodyId").to_dict("index")
    rows = base[COLUMNS].to_dict("records")
    for b in added:
        rows.append({"bodyId": b, "type": own[b]["type"], "instance": own[b]["instance"],
                     "fafb_clock_type": fafb_native.get(b, ""),
                     "is_native": str(b in nat_ids).lower(),
                     "mapper_status": ADDED_STATUS,
                     "fafb_mapped_type": "", "custom_annotation": ""})
    out = pd.DataFrame(rows, columns=COLUMNS)
    # 16's order: the FAFB clock type that reached each neuron, then the volume's own name;
    # neurons no flow reached sort last rather than to the top of an alphabetical pass
    out = (out.assign(_unreached=out.fafb_mapped_type.eq(""))
              .sort_values(["_unreached", "fafb_mapped_type", "type", "instance", "bodyId"])
              .drop(columns="_unreached").reset_index(drop=True))

    if len(out) != EXPECT["total"]:
        problems.append(f"total rows {len(out)} != the published route population "
                        f"{EXPECT['total']}")
    if out.bodyId.duplicated().any():
        problems.append("duplicate bodyId in the 245")
    if not out[out.mapper_status == ADDED_STATUS].fafb_mapped_type.eq("").all() or \
       not out[out.mapper_status == ADDED_STATUS].custom_annotation.eq("").all() or \
       out[out.mapper_status == ADDED_STATUS].is_native.eq("true").any():
        problems.append(f"a {ADDED_STATUS} row carries a mapped type, an annotation or "
                        f"is_native=true -- that neuron is not extra-mapper")
    # BANC's SMP217 curation names the SAME cluster name in a different volume; a bodyId
    # collision would mean an id space leak into this table.
    banc_cur = be.USER_DATA / "banc_mapped_type_annotations.csv"
    if banc_cur.is_file():
        bic = set(pd.read_csv(banc_cur, dtype=str, keep_default_na=False).bodyId)
        checks["banc_smp217_id_collision"] = len(bic & set(added))
    checks["type_closure"] = int(out.type.nunique())
    if checks["type_closure"] != EXPECT["query_types"]:
        problems.append(f"table names {checks['type_closure']} MCNS types, closure says "
                        f"{EXPECT['query_types']}")
    checks["is_native_true"] = int(out.is_native.eq("true").sum())
    checks["mapper_status"] = {k: int(v) for k, v in out.mapper_status.value_counts().items()}

    if problems:
        raise SystemExit("[23] " + "; ".join(problems))

    dest = BASE_DIR / OUT_NAME
    print(f"[23] {len(out)} rows = {len(base)} from 16 ({checks['base_mapper_status']}) "
          f"+ {len(added)} {ADDED_STATUS} ({added_census})")
    print(f"     MCNS types {checks['type_closure']} | is_native {checks['is_native_true']} | "
          f"cell {cell.name} @ {params.get('input_fingerprint', {}).get('git_rev')}")
    if args.dry_run:
        print("[23] --dry-run: nothing written")
        return 0

    superseded = be.archive_superseded(dest)
    if superseded:
        print(f"[23] previous {dest.name} -> {superseded.relative_to(be.PROJECT)}")
    out.to_csv(dest, index=False)

    record = be.new_record(f"{be.PRODUCER}-mcns-clock-route-population-245")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(dest.relative_to(be.PROJECT)), "rows": len(out),
                   "sha256": sha256(dest), "bytes": dest.stat().st_size,
                   "columns": COLUMNS, "superseded_to": (
                       str(superseded.relative_to(be.PROJECT)) if superseded else None)},
        "reference_format": {"file": BASE_CSV, "sha256": sha256(be.PROJECT / BASE_CSV),
                             "rows": len(committed)},
        "definition": {
            "total": "the route population of ARTIFACT_INDEX.md section 2: 204 claim + "
                     "15 pool-only + MCNS CB4091 (20) + SMP217 (6)",
            "tiers_kept_from_16": ["claimed", "pooled", "evidence_reached", "not_mapped"],
            ADDED_STATUS: "in the route population by the curator's decision (12.ADDED_TYPES), "
                         "not by the mapping: no FAFB clock pair pool mentions it (measured over "
                         f"{len(mapped)} pairs) and the MCNS->FAFB cell excluded its type at "
                         "stage 1 with 'empty target pool -- excluded'",
        },
        "run_cell": {
            "path": str(cell.relative_to(be.PROJECT)), "stamp": stamp_of(cell),
            "source_dataset": params["source_dataset"], "target_dataset": params["target_dataset"],
            "validation_mode": params.get("validation_mode"),
            "input_fingerprint": params.get("input_fingerprint"),
            "query_types": query_types,
            "excluded_types_structural": excluded_types,
            "excluded_types_from_run_readme_agree": checks["readme_excluded_lines_agree"],
        },
        "census": {**checks, "per_mcns_type": {k: int(v) for k, v in
                                              out.type.value_counts().items()}},
        "added_body_ids": {t: sorted(out.loc[(out.type == t) & (out.mapper_status == ADDED_STATUS),
                                             "bodyId"])
                           for t in sorted(added_census)},
        "not_claimed": "This table changes no claim set: 16's tiers are byte-identical here, so "
                       "BANC stays 198 and male-CNS 204 (AGENTS.md section 9).",
    }
    (record / "route_population_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                           encoding="utf-8")
    be.write_provenance(record)
    print(f"[23] wrote {dest.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
