#!/usr/bin/env python
"""53 — export the settled-type label map as the toolkit's named deliverable
pair (`LabelMapper_clock_FAFB-MCNS-BANC.{csv,json}`) and re-validate the
mapping against the three published source tables.

Question
    The 685-neuron clock label map has existed since 2026-10-08 only as the
    driver-generated `clock_settled_type_label_map.json`. The user asked
    (2026-10-10) for the mapping to be filed as BOTH formats DROCAT's
    `LabelMapper` loads, under the deliverable name
    `LabelMapper_clock_FAFB-MCNS-BANC.{csv,json}` beside its sources, citing
    the three source tables in the files themselves — and for one more
    validation round of the mapping against those sources.

How
    Pivot the three published tables exactly as
    `local_data/drive_clock_label_mapper.py` does (the generator of the
    existing JSON), write BOTH formats from that ONE pivot, then load each
    back through DROCAT's real `LabelMapper` and gate the round trip.

Inputs
    `data/clock_native/fafb_circadian_clock.csv` — the §0 axiom set, 242
        neurons, label column `type` (identity: FAFB's native clock types).
    `data/clock_validated_expanded/MCNS_validated_245.csv` — 245, `settled_type`.
    `data/clock_validated_expanded/BANC_validated_198.csv` — 198, `settled_type`.
    `data/clock_validated_expanded/clock_settled_type_label_map.json` — the
        driver generation; equivalence witness (the two JSONs must agree).

Outputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` —
        `drocat_custom_groups/v1`, raw dataset keys, bodyIds as STRINGS
        (§9: a float widen rounds 18-digit FAFB ids), source+target identical.
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.csv` —
        the legacy `std_label` grammar (one row per label, semicolon-joined
        members, sanitized dataset columns; the loader's
        `_unsanitize_dataset_name` restores `male-cns:v1.0` exactly and
        round-trips the other two).
    `records/<date>_type_mapper-labelmapper-clock-fafb-mcns-banc/` —
        `export_manifest.json` (per-file bytes + sha256, input shas), this
        record, `provenance.json`.

Gates — refuse rather than write
    Sources: exact row counts 242/245/198; zero duplicate bodyIds per source
    AND across sources (685 unique); zero blank labels; every label inside
    §0's 21 clock types; all 21 present in every source.
Gates — refuse after writing
    `verify_json_format`/`verify_csv_format` valid with 0 errors; BOTH files
    load through the real `LabelMapper` and resolve 685/685 bodyIds back to
    their source label; per-(label, dataset) member sets identical across
    pivot, JSON and CSV; the new JSON equals the driver generation's labels
    and member sets; spot lookups agree with the source rows.
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.label_mapper import LabelMapper  # noqa: E402

VALIDATED = be.PROJECT / "data" / "clock_validated_expanded"
FAFB_CSV = be.PROJECT / "data" / "clock_native" / "fafb_circadian_clock.csv"
MCNS_CSV = VALIDATED / "MCNS_validated_245.csv"
BANC_CSV = VALIDATED / "BANC_validated_198.csv"
DRIVER_JSON = VALIDATED / "clock_settled_type_label_map.json"
OUT_JSON = VALIDATED / "LabelMapper_clock_FAFB-MCNS-BANC.json"
OUT_CSV = VALIDATED / "LabelMapper_clock_FAFB-MCNS-BANC.csv"

# AGENTS.md §0 order
CLOCK_TYPES = [
    "5th-LNv", "APDN3", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE",
    "DN2", "LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-", "LPN", "l-CPDN3", "l-LNv",
    "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E", "s-LNv",
]

# dataset registry key -> (csv, label column, expected row count)
SOURCES = {
    "flywire_FAFB_v783": (FAFB_CSV, "type", 242),
    "male-cns:v1.0": (MCNS_CSV, "settled_type", 245),
    "banc_v888": (BANC_CSV, "settled_type", 198),
}
# CSV columns use the sanitized spellings the loader unsanitizes
# (`male_cns_v1_0` -> `male-cns:v1.0`; the other two round-trip).
CSV_COLUMNS = {
    "flywire_FAFB_v783": "flywire_FAFB_v783",
    "male-cns:v1.0": "male_cns_v1_0",
    "banc_v888": "banc_v888",
}
SOURCES_CITED = [
    "_clock_production/data/clock_native/fafb_circadian_clock.csv",
    "_clock_production/data/clock_validated_expanded/BANC_validated_198.csv",
    "_clock_production/data/clock_validated_expanded/MCNS_validated_245.csv",
]


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pivot(path: Path, label_col: str, expected_rows: int, dataset_key: str):
    """Source table -> {label: [bodyId, ...]} with the write-refusing gates."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected_rows:
        fail(f"{path.name}: {len(df)} rows, expected {expected_rows}")
    if df["bodyId"].duplicated().any():
        fail(f"{path.name}: duplicate bodyIds")
    blanks = df[label_col].isna() | (df[label_col].str.strip() == "")
    if blanks.any():
        fail(f"{path.name}: {int(blanks.sum())} blank {label_col} values")
    observed = set(df[label_col].str.strip())
    unknown = observed - set(CLOCK_TYPES)
    if unknown:
        fail(f"{path.name}: labels outside the 21 clock types: {sorted(unknown)}")
    missing = set(CLOCK_TYPES) - observed
    if missing:
        fail(f"{dataset_key}: clock types absent from {label_col}: {sorted(missing)}")
    groups = {t: [] for t in CLOCK_TYPES}
    for body_id, label in zip(df["bodyId"], df[label_col]):
        groups[label.strip()].append(body_id.strip())
    rows = {str(b): str(l).strip()
            for b, l in zip(df["bodyId"], df[label_col])}
    return groups, rows


def main():
    print(f"[53] label-mapper export + validation — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[53] sources: FAFB {FAFB_CSV.name} (type), MCNS {MCNS_CSV.name} "
          f"(settled_type), BANC {BANC_CSV.name} (settled_type)")

    # ---- sources: pivot + gates -----------------------------------------
    per_dataset, per_row = {}, {}
    for ds_key, (path, col, expected) in SOURCES.items():
        groups, rows = pivot(path, col, expected, ds_key)
        per_dataset[ds_key] = groups
        per_row[ds_key] = rows
        print(f"[53] {ds_key}: {len(rows)} rows, "
              f"{sum(1 for v in groups.values() if v)}/21 labels populated")

    all_ids = [b for rows in per_row.values() for b in rows]
    if len(all_ids) != 685 or len(set(all_ids)) != 685:
        fail(f"bodyId pool: {len(all_ids)} rows / {len(set(all_ids))} unique, "
             "expected 685/685")
    print("[53] cross-source bodyIds: 685 rows, 685 unique")

    # ---- write BOTH formats from the one pivot ---------------------------
    groups_meta = {
        "updated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "origin": "_clock_production/analysis/53_labelmapper_clock_export.py",
        "basis": "settled_type (MCNS_validated_245, BANC_validated_198) and "
                 "native type (fafb_circadian_clock, 242)",
        "sources": SOURCES_CITED,
        "sibling_generation": "clock_settled_type_label_map.json "
                              "(drive_clock_label_mapper.py, 2026-10-08)",
    }
    mapping = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": groups_meta,
        "source_mapping": {
            "custom_label": list(CLOCK_TYPES),
            **{ds: [per_dataset[ds][t] for t in CLOCK_TYPES]
               for ds in SOURCES},
        },
    }
    mapping["target_mapping"] = json.loads(json.dumps(mapping["source_mapping"]))
    OUT_JSON.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")

    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        # `csv.writer`'s default dialect ends lines with CRLF, and this repo's `.gitattributes`
        # normalizes `*.csv` to LF on commit — so the tracked copy stopped being the bytes this
        # run hashed into its own manifest (measured 2026-10-10: work `24b61e1267dd`, blob
        # `8503d25c0a79`). Every other CSV in this folder is LF because its writer passes
        # lineterminator; this one is now the same, so a checkout reproduces the pinned digest.
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["std_label", *[CSV_COLUMNS[ds] for ds in SOURCES]])
        for t in CLOCK_TYPES:
            writer.writerow(
                [t, *[";".join(per_dataset[ds][t]) for ds in SOURCES]])
    print(f"[53] wrote {OUT_JSON.name} ({OUT_JSON.stat().st_size} B) and "
          f"{OUT_CSV.name} ({OUT_CSV.stat().st_size} B)")

    # ---- reload through the REAL LabelMapper -----------------------------
    jmap = LabelMapper(overall_mapping_json=str(OUT_JSON))
    cmap = _load_csv_mapper(OUT_CSV)

    for name, res in (("verify_json_format",
                       LabelMapper.verify_json_format(str(OUT_JSON))),
                      ("verify_csv_format",
                       LabelMapper.verify_csv_format(str(OUT_CSV)))):
        if not res.get("valid"):
            fail(f"{name}: {res.get('errors')[:5]}")
        print(f"[53] {name}: valid, 0 errors")

    # 685/685 bodyId -> source label, on BOTH loaded mappers
    for mapper_name, mapper in (("json", jmap), ("csv", cmap)):
        resolved = 0
        for ds_key, rows in per_row.items():
            for body_id, label in rows.items():
                got = mapper.get_label(ds_key, body_id)
                if got != label:
                    fail(f"{mapper_name} mapper: get_label({ds_key}, {body_id}) "
                         f"= {got!r}, source says {label!r}")
                resolved += 1
        print(f"[53] {mapper_name} mapper: {resolved}/685 bodyIds resolve to "
              "their source label")

    # per-(label, dataset) member sets: pivot == json mapper == csv mapper
    for ds_key in SOURCES:
        for t in CLOCK_TYPES:
            expect = set(per_dataset[ds_key][t])
            jset = set(map(str, jmap.get_neurons_for_label(t, ds_key, "source")))
            cset = set(map(str, cmap.get_neurons_for_label(t, ds_key, "source")))
            if not (expect == jset == cset):
                fail(f"member set drift at ({t}, {ds_key}): pivot {len(expect)}, "
                     f"json {len(jset)}, csv {len(cset)}")
    print("[53] member sets: pivot == json mapper == csv mapper on all 63 cells")

    # reverse maps: no bodyId resolves in two datasets
    for mapper_name, mapper in (("json", jmap), ("csv", cmap)):
        for ds_key, rows in per_row.items():
            for body_id in rows:
                for other in SOURCES:
                    if other == ds_key:
                        continue
                    hit = mapper.get_label(other, body_id)
                    if hit != body_id:
                        fail(f"{mapper_name} mapper: {body_id} resolves in "
                             f"{other} too ({hit!r}) — datasets not disjoint")
    print("[53] reverse maps: every bodyId resolves in its home dataset only")

    # equivalence with the driver generation
    driver = json.loads(DRIVER_JSON.read_text(encoding="utf-8"))
    for role in ("source_mapping", "target_mapping"):
        if sorted(driver[role]["custom_label"]) != sorted(CLOCK_TYPES):
            fail(f"driver {role}: label list drift")
        for ds_key in SOURCES:
            d_groups = driver[role][ds_key]
            d_map = dict(zip(driver[role]["custom_label"], d_groups))
            for t in CLOCK_TYPES:
                if set(d_map.get(t, [])) != set(per_dataset[ds_key][t]):
                    fail(f"driver {role} drift at ({t}, {ds_key})")
    print(f"[53] equivalence: {DRIVER_JSON.name} labels + member sets reproduced")

    # spot lookups (first member of three labels, one per dataset)
    for ds_key, t in (("flywire_FAFB_v783", "5th-LNv"),
                      ("male-cns:v1.0", "s-CPDN3A"),
                      ("banc_v888", "DN1pD")):
        body_id = per_dataset[ds_key][t][0]
        for mapper_name, mapper in (("json", jmap), ("csv", cmap)):
            got = mapper.get_label(ds_key, body_id)
            if got != t:
                fail(f"spot {mapper_name}: {body_id} -> {got!r}, expected {t!r}")
        print(f"[53] spot {ds_key} {t}: {body_id} -> {t} (both mappers)")

    # ---- record: manifest + provenance -----------------------------------
    record = be.new_record("type_mapper-labelmapper-clock-fafb-mcns-banc")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "sources": {
            str(p.relative_to(be.PROJECT)): {"bytes": p.stat().st_size,
                                             "sha256": sha256(p)}
            for p in (FAFB_CSV, MCNS_CSV, BANC_CSV)},
        "outputs": {
            str(p.relative_to(be.PROJECT)): {"bytes": p.stat().st_size,
                                             "sha256": sha256(p)}
            for p in (OUT_JSON, OUT_CSV)},
        "shapes": {
            "labels": len(CLOCK_TYPES),
            "datasets": {ds: sum(len(v) for v in per_dataset[ds].values())
                         for ds in SOURCES},
            "per_label_members": {t: {ds: len(per_dataset[ds][t])
                                      for ds in SOURCES}
                                  for t in CLOCK_TYPES},
        },
        "equivalence_witness": str(DRIVER_JSON.relative_to(be.PROJECT)),
        "gates": ["source counts 242/245/198", "685/685 unique bodyIds",
                  "0 blank labels", "labels within the 21 clock types",
                  "all 21 labels present per source",
                  "verify_json_format/verify_csv_format valid",
                  "685/685 get_label round trip on both mappers",
                  "member sets pivot==json==csv (63 cells)",
                  "datasets disjoint in both reverse maps",
                  "driver-generation equivalence",
                  "3 spot lookups on both mappers"],
    }
    prior = be.preserve_prior_manifest(record, "export_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "export_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[53] record: {record}")
    print("[53] ALL GATES GREEN")


def _load_csv_mapper(path: Path) -> LabelMapper:
    """Load the legacy CSV grammar through a fresh LabelMapper (both roles)."""
    mapper = LabelMapper()
    mapper._load_from_csv(str(path), "source")
    mapper._load_from_csv(str(path), "target")
    return mapper


if __name__ == "__main__":
    main()
