#!/usr/bin/env python
"""75: append the validated soma side to BANC_validated_198.csv as a new table.

Question
    The validated BANC population (`BANC_validated_198.csv`) carries no side column, while the
    deck's page 3 cells publish `left|right` counts for the same 198 neurons. `36`/`37` already
    established the sides those counts use: the BANC index's own `Soma side`, completed for the
    six unannotated SMP217 neurons by `37`'s skeleton-density rule. Can that attribution be
    published as one column beside the validated rows, without editing the validated table or the
    index?

Inputs
    `data/clock_validated_expanded/BANC_validated_198.csv` (198 rows, eleven columns)
    `banc_v888` index, `Soma side` column
        `datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet` (via `drocat_backend`)
    `data/symmetry_per-type/BANC_unclassified_side_assignment.csv` — `37`'s six assignments
    `data/symmetry_per-type/BANC_symmetry_per_type.csv` — page 3 rows, the deck's own counts

Outputs
    `data/clock_validated_expanded/BANC_validated_198_somaSide.csv`
        the validated table verbatim, plus `soma_side` (`left`/`right`) appended last
    `records/<date>_type_mapper-banc-validated-soma-side/`
        `record.md`, `soma_side_manifest.json`, `provenance.json`

Side attribution
    192 rows take the volume's annotated `Soma side`. The six rows whose side is empty and whose
    `root_position_nm` is None (`CB3252`, `CB3192`, `CB2901`, `CB1770`, `CB1791`, `CB3508`) take
    `37`'s skeleton-density assignment, validated on the 207 labeled roster neurons (207/207
    in-sample; split-half CV mean 0.9906). Those six are included in the counts, not left as an
    unclassified bucket: the deck's page-3 captions are `101|97`, which this table reproduces
    per type.

Dataset: banc_v888. No DROCAT code is called; the index is read through `drocat_backend`.

Usage: python analysis/75_banc_validated_soma_side.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

VALIDATED_CSV = "data/clock_validated_expanded/BANC_validated_198.csv"
OUT_CSV = "data/clock_validated_expanded/BANC_validated_198_somaSide.csv"
BANC_INDEX = be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet"
ASSIGNMENT_CSV = "data/symmetry_per-type/BANC_unclassified_side_assignment.csv"
SYMMETRY_CSV = "data/symmetry_per-type/BANC_symmetry_per_type.csv"
EXPECT_ROWS = 198
EXPECT_LEFT, EXPECT_RIGHT = 101, 97
EXPECT_ASSIGNED = 6
SIDE_COLUMN = "soma_side"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and print the counts; write nothing")
    args = ap.parse_args()
    print(f"[75] dry_run={args.dry_run}")
    problems: list[str] = []

    validated = read(VALIDATED_CSV)
    original_columns = list(validated.columns)
    if len(validated) != EXPECT_ROWS:
        problems.append(f"validated table has {len(validated)} rows, expected {EXPECT_ROWS}")
    if validated.bodyId.duplicated().any():
        problems.append("validated table repeats a bodyId")
    validated["bodyId"] = validated.bodyId.astype(str)

    idx = pd.read_parquet(BANC_INDEX, columns=["bodyId", "Soma side"])
    idx["bodyId"] = idx.bodyId.astype(str)
    if idx.bodyId.duplicated().any():
        problems.append("BANC index repeats a bodyId")
    idx["side"] = idx["Soma side"].fillna("").astype(str).str.strip().str.lower()
    bad_values = sorted(set(idx.side) - {"left", "right", ""})
    if bad_values:
        problems.append(f"BANC index `Soma side` carries unexpected values: {bad_values}")

    merged = validated[["bodyId", "settled_type"]].merge(
        idx[["bodyId", "side"]], on="bodyId", how="left", validate="one_to_one")
    if merged.side.isna().any():
        problems.append(f"BANC index misses {int(merged.side.isna().sum())} validated bodyId(s)")
        merged["side"] = merged.side.fillna("")
    merged["side_source"] = "banc_index"
    empty = merged.side.eq("")
    missing_ids = set(merged.loc[empty, "bodyId"])
    print(f"[75] {len(merged)} rows: {int((~empty).sum())} annotated sides, "
          f"{len(missing_ids)} empty")

    assignment = read(ASSIGNMENT_CSV)
    if len(assignment) != EXPECT_ASSIGNED:
        problems.append(f"`37` assignment file has {len(assignment)} rows, "
                        f"expected {EXPECT_ASSIGNED}")
    if assignment.bodyId.duplicated().any():
        problems.append("`37` assignment file repeats a bodyId")
    assigned_ids = set(assignment.bodyId)
    if assigned_ids != missing_ids:
        problems.append(
            "the empty-sided set and `37`'s assignment set differ: "
            f"empty-only {sorted(missing_ids - assigned_ids)}, "
            f"assignment-only {sorted(assigned_ids - missing_ids)}")
    if set(assignment.assigned_side) - {"left", "right"}:
        problems.append("`37` assignment carries a side other than left/right")

    assigned = dict(zip(assignment.bodyId, assignment.assigned_side))
    merged.loc[empty, "side"] = merged.loc[empty, "bodyId"].map(assigned).fillna("")
    merged.loc[empty, "side_source"] = "skeleton_density_37"
    if merged.side.eq("").any():
        problems.append(f"{int(merged.side.eq('').sum())} validated row(s) still have no side")
    if set(merged.side) - {"left", "right"}:
        problems.append(f"final sides carry unexpected values: {sorted(set(merged.side))}")

    left = int(merged.side.eq("left").sum())
    right = int(merged.side.eq("right").sum())
    if (left, right) != (EXPECT_LEFT, EXPECT_RIGHT):
        problems.append(f"final split {left}L/{right}R, the deck's page 3 publishes "
                        f"{EXPECT_LEFT}L/{EXPECT_RIGHT}R")
    n_assigned = int(merged.side_source.eq("skeleton_density_37").sum())
    if n_assigned != EXPECT_ASSIGNED:
        problems.append(f"{n_assigned} row(s) sourced from `37`, expected {EXPECT_ASSIGNED}")
    print(f"[75] final: {left}L / {right}R ({n_assigned} side(s) from `37`)")

    per_type = (merged.groupby(["settled_type", "side"]).size().unstack(fill_value=0)
                .reindex(columns=["left", "right"], fill_value=0).astype(int).sort_index())
    sym = read(SYMMETRY_CSV)
    sym3 = sym[sym.page.eq("page3")].set_index("type")[["left", "right"]].astype(int)
    sym3 = sym3.sort_index()
    if not per_type.equals(sym3):
        differences = per_type.compare(sym3)
        problems.append(f"per-type sides differ from `BANC_symmetry_per_type.csv` page 3:\n"
                        f"{differences.to_string()}")
    print(f"[75] per-type sides match the page-3 symmetry table on {len(per_type)} types")

    out = validated.merge(merged[["bodyId", "side"]], on="bodyId", how="left", validate="one_to_one")
    out = out.rename(columns={"side": SIDE_COLUMN})
    if list(out.columns) != original_columns + [SIDE_COLUMN]:
        problems.append(f"output columns are {list(out.columns)}, expected "
                        f"{original_columns + [SIDE_COLUMN]}")
    if not out[original_columns].equals(validated[original_columns]):
        problems.append("the original eleven columns changed during the merge")

    if problems:
        raise SystemExit("[75] " + "; ".join(problems))

    print("[75] assignments from `37`:")
    print(assignment[["bodyId", "type", "n_nodes", "assigned_side", "confidence"]]
          .to_string(index=False))

    if args.dry_run:
        print("[75] --dry-run: nothing written")
        return 0

    dest = be.PROJECT / OUT_CSV
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(dest, index=False)
    reread = pd.read_csv(dest, dtype=str, keep_default_na=False)
    if not reread.equals(out):
        raise SystemExit("[75] written file does not re-read equal to the assembled table")
    print(f"[75] wrote {OUT_CSV} ({len(out)} rows x {len(out.columns)} columns)")

    record = be.new_record(f"{be.PRODUCER}-banc-validated-soma-side")
    manifest = {
        "stamp": time.strftime("%Y%m%d_%H%M%S"),
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {
            "path": OUT_CSV,
            "sha256": sha256(dest),
            "rows": len(out),
            "columns": list(out.columns),
        },
        "inputs": {
            VALIDATED_CSV: sha256(be.PROJECT / VALIDATED_CSV),
            str(BANC_INDEX.relative_to(be.DROCAT)): sha256(BANC_INDEX),
            ASSIGNMENT_CSV: sha256(be.PROJECT / ASSIGNMENT_CSV),
            SYMMETRY_CSV: sha256(be.PROJECT / SYMMETRY_CSV),
        },
        "side_attribution": {
            "banc_index": int((merged.side_source == "banc_index").sum()),
            "skeleton_density_37": int(n_assigned),
            "index_field": "Soma side (left/right; the six empty sides have "
                           "root_position_nm = None)",
            "assignment_source": ASSIGNMENT_CSV,
            "assignments": assignment.to_dict("records"),
            "validation": "207/207 labeled agreement in sample; split-half CV mean 0.9906 "
                          "(records/2026-10-06_type_mapper-banc-unclassified-side-assignment/)",
        },
        "totals": {"left": left, "right": right, "total": int(len(out))},
        "per_type": per_type.to_dict("index"),
        "gates": {
            "rows_198": True,
            "all_bodyIds_in_index_once": True,
            "empty_sides_equal_37_assignment_set": True,
            "final_split_101L_97R": True,
            "per_type_equals_page3_symmetry_table": True,
            "original_columns_unchanged": True,
            "output_columns_original_plus_soma_side": True,
            "written_file_reread_equal": True,
        },
        "not_claimed": "A side annotation for the validated table, not a claim-set change: the "
                       "sides are `36`/`37`'s validated attribution and no membership moves.",
    }
    (record / "soma_side_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[75] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
