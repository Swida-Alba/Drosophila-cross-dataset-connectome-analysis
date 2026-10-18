#!/usr/bin/env python
"""67 — expand `53`'s LabelMapper into one padded, per-dataset table of the 21
clock types: 7 columns, 21 sections, empty cells where a volume has fewer neurons.

Question
    The LabelMapper deliverable (`53`) stores each type as ONE row with three
    semicolon-joined bodyId lists, so nothing can be read across the three
    volumes line by line. The user asked (2026-10-18) for the same mapping
    written as a combined table — `validated_type, FAFB bodyId, FAFB type, MCNS
    bodyId, MCNS type, BANC bodyId, BANC type` — with each type padded to the
    longest of its three member lists, giving a breakdown of 21 sections; then
    (same day) for those sections ordered by `docs/type_order.md`, the article's
    plate order, rather than the §0 inventory order.

How
    Read `LabelMapper_clock_FAFB-MCNS-BANC.csv` as the AUTHORITATIVE membership
    (which types, which members, in what order), parse the SECTION ORDER from
    `docs/type_order.md`'s own table, resolve every bodyId back to its own table
    for the native `type`, then emit one row per (type, slot) with
    `max(n_FAFB, n_MCNS, n_BANC)` slots per type and blanks for the short
    columns. Member order inside a block is copied verbatim from the LabelMapper
    cell, so reading one column down a section reproduces that cell exactly.
    `66.TYPE_ORDER` holds this same list hardcoded for the heatmaps; here the
    doc is the source and the parsed list is gated against §0's membership, so a
    renamed or dropped row in `type_order.md` fails the run rather than silently
    reordering the article's table.

Inputs
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.csv` — 21 rows.
    `docs/type_order.md` — the plate order of the 21 types (the deck page-1 order
        the six `66` heatmaps also open on). Its per-type counts are the plate's
        own labels, NOT re-counted, and are not read here.
    `data/clock_native/fafb_circadian_clock.csv` — 242, native `type`.
    `data/clock_validated_expanded/MCNS_validated_245.csv` — 245, native `type`.
    `data/clock_validated_expanded/BANC_validated_198.csv` — 198, native `type`.
    BodyIds are read as STRINGS throughout (§9: a float widen rounds 18-digit
    FAFB ids).

Outputs
    `data/clock_validated_expanded/combined_clock_21types_per-dataset.csv` —
    249 data rows + header, 7 columns, 21 sections in plate order.
    `records/<date>_type_mapper-combined-clock-21types-per-dataset/` —
    `combine_manifest.json` (per-file bytes + sha256, per-type counts, the
    section order and where it was read from), this record, `provenance.json`.

Gates — refuse rather than write
    `docs/type_order.md`: 21 rows, unique, exactly §0's 21 types.
    LabelMapper: exactly 21 rows, §0's 21 types in §0's order, 685 member cells.
    Every member resolves in its own source table, and that table's GROUPING
    label (FAFB `type`, MCNS/BANC `settled_type`) equals the row's `std_label`
    — i.e. this file is the `53` mapping, not a new one.
    Per-type member counts equal the counts re-derived by pivoting the three
    source tables directly, so the two producers of this mapping cannot drift
    silently.
    Native `type` is non-blank for every resolved bodyId.
    Written file: 249 rows, 685 non-blank bodyId cells split 242/245/198, every
    type block exactly `max(counts)` rows, the `validated_type` column exactly
    the plate order repeated per block, and each column's per-block
    concatenation byte-equal to the LabelMapper cell it came from.

Reported, not hidden
    FAFB's native `type` equals `validated_type` on all 242 rows BY CONSTRUCTION:
    `53` pivots FAFB on `type` and the two other volumes on `settled_type`, so
    this table's FAFB type column carries no independent information. MCNS and
    BANC native types DO differ from the settled label and are what makes the
    sections readable. The manifest records the per-dataset count of
    `native != validated` so the asymmetry is on the record.
    `docs/type_order.md`'s own `male-CNS / FAFB / BANC` column is the PLATE's
    label counts, which it states are not a re-count; several differ from the
    settled counts this table writes (e.g. `s-CPDN3C` 16/32/20 vs 36/32/19). The
    doc is read for ORDER only — never for a number — and the per-type tallies
    are gated against the three sources, not against the doc.
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()

VALIDATED = be.PROJECT / "data" / "clock_validated_expanded"
FAFB_CSV = be.PROJECT / "data" / "clock_native" / "fafb_circadian_clock.csv"
MCNS_CSV = VALIDATED / "MCNS_validated_245.csv"
BANC_CSV = VALIDATED / "BANC_validated_198.csv"
MAPPER_CSV = VALIDATED / "LabelMapper_clock_FAFB-MCNS-BANC.csv"
ORDER_DOC = be.PROJECT / "docs" / "type_order.md"
OUT_CSV = VALIDATED / "combined_clock_21types_per-dataset.csv"

# AGENTS.md §0 order — same list as `53.CLOCK_TYPES`
CLOCK_TYPES = [
    "5th-LNv", "APDN3", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE",
    "DN2", "LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-", "LPN", "l-CPDN3", "l-LNv",
    "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E", "s-LNv",
]

# dataset -> (source csv, mapper CSV column, grouping column, native-type column)
SOURCES = {
    "flywire_FAFB_v783": (FAFB_CSV, "flywire_FAFB_v783", "type", "type", 242),
    "male-cns:v1.0": (MCNS_CSV, "male_cns_v1_0", "settled_type", "type", 245),
    "banc_v888": (BANC_CSV, "banc_v888", "settled_type", "type", 198),
}
OUT_COLS = ["validated_type", "FAFB bodyId", "FAFB type", "MCNS bodyId",
            "MCNS type", "BANC bodyId", "BANC type"]
# output column name -> dataset key (the three bodyId columns, in output order)
BODY_COLS = {"FAFB bodyId": "flywire_FAFB_v783",
             "MCNS bodyId": "male-cns:v1.0",
             "BANC bodyId": "banc_v888"}


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def members(cell: str) -> list:
    """One semicolon-joined LabelMapper cell -> ordered, stripped bodyId list."""
    return [x.strip() for x in cell.split(";") if x.strip()]


#: `docs/type_order.md`'s table: | # | `type` | MCNS / FAFB / BANC |
ORDER_ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*`([^`]+)`\s*\|\s*([\d\s/]+)\|\s*$")


def load_section_order():
    """`docs/type_order.md` -> (ordered 21 types, {type: its plate count triple}).

    The doc's counts are the PLATE's own labels and it states they are not a
    re-count; they are parsed only to be reported against this table's settled
    tallies, never to gate them — the order is the only thing taken from here.
    """
    order, plate_counts = [], {}
    for line in ORDER_DOC.read_text(encoding="utf-8").splitlines():
        m = ORDER_ROW.match(line.strip())
        if not m:
            continue
        _, label, counts = m.groups()
        nums = [c.strip() for c in counts.split("/")]
        if len(nums) != 3 or not all(n.isdigit() for n in nums):
            fail(f"{ORDER_DOC.name}: row {label!r} has no MCNS/FAFB/BANC triple "
                 f"{counts!r}")
        order.append(label.strip())
        plate_counts[label.strip()] = nums
    if len(order) != 21:
        fail(f"{ORDER_DOC.name}: parsed {len(order)} ordered types, expected 21")
    if len(set(order)) != 21:
        fail(f"{ORDER_DOC.name}: duplicate type rows: {order}")
    if set(order) != set(CLOCK_TYPES):
        fail(f"{ORDER_DOC.name} membership is not §0's 21 types: "
             f"extra {sorted(set(order) - set(CLOCK_TYPES))}, "
             f"missing {sorted(set(CLOCK_TYPES) - set(order))}")
    print(f"[67] section order: {ORDER_DOC.name} (plate order), 21 types")
    return order, plate_counts


def load_native(path: Path, expected_rows: int, group_col: str, dataset_key: str):
    """Source table -> {bodyId: (grouping label, native type)} as STRINGS."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected_rows:
        fail(f"{path.name}: {len(df)} rows, expected {expected_rows}")
    if df["bodyId"].duplicated().any():
        fail(f"{path.name}: duplicate bodyIds")
    out = {str(r["bodyId"]).strip(): (str(r[group_col]).strip(), str(r["type"]).strip())
           for _, r in df.iterrows()}
    print(f"[67] {dataset_key}: {len(out)} rows from {path.name}")
    return out


def main():
    print(f"[67] combined 21-type per-dataset table — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[67] structure: {MAPPER_CSV.name}; native types: FAFB/MCNS/BANC own `type`")

    section_order, plate_counts = load_section_order()
    native = {ds: load_native(path, expected, group_col, ds)
              for ds, (path, _col, group_col, _native, expected) in SOURCES.items()}

    # ---- read the LabelMapper as the authoritative structure -------------
    with MAPPER_CSV.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != 21:
        fail(f"{MAPPER_CSV.name}: {len(rows)} rows, expected 21")
    labels = [r["std_label"].strip() for r in rows]
    if labels != CLOCK_TYPES:
        fail(f"label list/order is not AGENTS.md §0's 21 types: {labels}")

    groups, per_ds_counts = {}, {ds: Counter() for ds in SOURCES}
    for r in rows:
        label = r["std_label"].strip()
        groups[label] = {ds: members(r[col])
                         for ds, (_p, col, _g, _n, _e) in SOURCES.items()}
        for ds in SOURCES:
            per_ds_counts[ds][label] = len(groups[label][ds])
    total_cells = sum(sum(len(v) for v in g.values()) for g in groups.values())
    if total_cells != 685:
        fail(f"member cells: {total_cells}, expected 685")
    print(f"[67] mapper: 21 types, {total_cells} member cells")

    # ---- gate 1: every member resolves, and settles on this label --------
    # ---- gate 2: per-type counts match a direct pivot of the source ------
    direct = {}
    for ds, (path, _col, group_col, _native, expected) in SOURCES.items():
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        direct[ds] = Counter(str(v).strip() for v in df[group_col])
    resolved = 0
    for label in CLOCK_TYPES:
        for ds in SOURCES:
            if per_ds_counts[ds][label] != direct[ds][label]:
                fail(f"count drift at ({label}, {ds}): mapper "
                     f"{per_ds_counts[ds][label]} vs source pivot {direct[ds][label]}")
            for bid in groups[label][ds]:
                got = native[ds].get(bid)
                if got is None:
                    fail(f"{bid} ({label}, {ds}) absent from {SOURCES[ds][0].name}")
                group_label, native_type = got
                if group_label != label:
                    fail(f"{bid} ({ds}) groups on {group_label!r}, mapper row says "
                         f"{label!r}")
                if not native_type:
                    fail(f"{bid} ({ds}) has a blank native type")
                resolved += 1
    print(f"[67] all {resolved}/685 members resolve, group on their mapper label, "
          "and carry a native type")
    for ds in SOURCES:
        if sum(direct[ds].values()) != SOURCES[ds][4]:
            fail(f"{ds}: pivot total {sum(direct[ds].values())} != "
                 f"{SOURCES[ds][4]}")

    # ---- report the FAFB-basis asymmetry (see docstring) ----------------
    diff = {}
    for ds in SOURCES:
        n = sum(1 for label in CLOCK_TYPES for bid in groups[label][ds]
                if native[ds][bid][1] != label)
        diff[ds] = {"native_type_differs_from_validated": n,
                    "total": sum(len(groups[l][ds]) for l in CLOCK_TYPES)}
        print(f"[67] {ds}: {n}/{diff[ds]['total']} native types differ from "
              "validated_type")

    # ---- build the padded rows, in PLATE order --------------------------
    table, block_rows = [], {}
    for label in section_order:
        height = max(len(groups[label][ds]) for ds in SOURCES)
        block_rows[label] = height
        for slot in range(height):
            row = [label]
            for col, ds in BODY_COLS.items():
                ids = groups[label][ds]
                bid = ids[slot] if slot < len(ids) else ""
                ntype = native[ds][bid][1] if bid else ""
                row += [bid, ntype]
            table.append(row)
    print(f"[67] blocks (plate order): "
          + ", ".join(f"{l}={h}" for l, h in block_rows.items()))
    print(f"[67] data rows: {sum(block_rows.values())}")
    for ds in SOURCES:
        pad = {l: block_rows[l] - per_ds_counts[ds][l] for l in section_order
               if block_rows[l] > per_ds_counts[ds][l]}
        print(f"[67] {ds} pads in {len(pad)}/{len(section_order)} sections, "
              f"{sum(pad.values())} cells: "
              + ", ".join(f"{l} {v}" for l, v in pad.items()))

    # ---- report the doc's plate labels against this table's tallies -----
    # Stated, not gated: `type_order.md` says its counts are the plate's own
    # labels and not a re-count, so a difference is a basis difference, and the
    # doc is used here for ORDER only.
    plate_diff = {}
    for label in section_order:
        mine = [str(per_ds_counts[ds][label])
                for ds in ("male-cns:v1.0", "flywire_FAFB_v783", "banc_v888")]
        if mine != plate_counts[label]:
            plate_diff[label] = {"plate_labels_MCNS_FAFB_BANC": plate_counts[label],
                                 "this_table_MCNS_FAFB_BANC": mine}
    print(f"[67] {ORDER_DOC.name} plate labels differ from these settled tallies "
          f"on {len(plate_diff)}/21 types (order taken, numbers not): "
          + ", ".join(f"{l} {'/'.join(v['plate_labels_MCNS_FAFB_BANC'])}->"
                      f"{'/'.join(v['this_table_MCNS_FAFB_BANC'])}"
                      for l, v in list(plate_diff.items())[:6]))

    prev_sha = sha256(OUT_CSV) if OUT_CSV.is_file() else None
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        # LF, not csv.writer's default CRLF — `.gitattributes` normalizes *.csv
        # to LF, and a CRLF write stops the tracked copy matching this digest
        # (the `53` finding, same folder).
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(OUT_COLS)
        writer.writerows(table)
    out_sha = sha256(OUT_CSV)
    # A re-run that does not change the mapping must not change the bytes. Printed
    # rather than failed: an intentional order or membership change is a legitimate
    # reason to move the digest, and the manifest records which case this was.
    re_run = ("first pass of this output" if prev_sha is None
              else "byte-identical re-run" if prev_sha == out_sha
              else f"content moved from {prev_sha[:12]}…")
    print(f"[67] wrote {OUT_CSV.name} ({OUT_CSV.stat().st_size} B, "
          f"sha256 {out_sha[:12]}…, {re_run})")

    # ---- gate 3: read the written file back ------------------------------
    back = pd.read_csv(OUT_CSV, dtype=str, keep_default_na=False)
    if list(back.columns) != OUT_COLS:
        fail(f"header: {list(back.columns)}")
    if len(back) != 249:
        fail(f"rows: {len(back)}, expected 249")
    for col, ds in BODY_COLS.items():
        filled = back[col].astype(str).str.strip() != ""
        if int(filled.sum()) != diff[ds]["total"]:
            fail(f"{col}: {int(filled.sum())} filled, expected {diff[ds]['total']}")
        for label in section_order:
            block = back[back["validated_type"] == label]
            if len(block) != block_rows[label]:
                fail(f"block {label}: {len(block)} rows, expected {block_rows[label]}")
            # reading the column down the block must reproduce the mapper cell
            got = ";".join(x for x in block[col] if str(x).strip())
            if got != ";".join(groups[label][ds]):
                fail(f"block {label}/{col} does not reproduce the mapper cell")
            named = [str(x) for x in block[col.replace("bodyId", "type")] if str(x).strip()]
            if len(named) != len([x for x in block[col] if str(x).strip()]):
                fail(f"block {label}/{col}: type cell missing beside a bodyId")
    if list(back["validated_type"]) != [l for l in section_order
                                        for _ in range(block_rows[l])]:
        fail("validated_type column is not 21 contiguous blocks in "
             f"{ORDER_DOC.name}'s order")
    print(f"[67] read-back: 249 rows, 685 filled bodyId cells (242/245/198), "
          f"21 blocks reproduce their mapper cells, sections in "
          f"{ORDER_DOC.name} order")

    # ---- record -----------------------------------------------------------
    order_preview = (" · ".join(section_order[:4]) + " … " + section_order[-1])
    record = be.new_record("type_mapper-combined-clock-21types-per-dataset")
    # A second pass lands in the same date+topic folder (§5 allows the folder to
    # be UPDATED), so the previous pass's record.md is kept beside this one
    # rather than overwritten — otherwise the folder would describe only the
    # newer pass while holding the bytes of both.
    prev_record = record / "record.md"
    kept = ""
    if prev_record.is_file():
        stamp = f"{datetime.fromtimestamp(prev_record.stat().st_mtime):%Y%m%d_%H%M%S}"
        aside = record / f"record-{stamp}.md"
        n = 1
        while aside.exists():
            aside = record / f"record-{stamp}-{n}.md"
            n += 1
        prev_record.replace(aside)
        # Enumerate, do not characterise: this pass cannot know what an earlier
        # pass claimed, and naming its content here is how a stale note survives
        # into a third pass (measured 2026-10-18, when a hardcoded "§0 order"
        # description outlived the pass it described).
        prior = sorted(f.name for f in record.glob("record-*.md"))
        kept = ("\nMultiple passes in this one date+topic folder (§5 allows a folder to be "
                f"UPDATED). The record of each earlier pass is kept beside this one: "
                f"{', '.join('`' + x + '`' for x in prior)}, each paired with its own "
                "`combine_manifest-<stamp>.json` — this file describes only the table "
                f"now on disk, whose digest is in `combine_manifest.json`.\n")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "inputs": {
            str(p.relative_to(be.PROJECT)): {"bytes": p.stat().st_size,
                                             "sha256": sha256(p)}
            for p in (MAPPER_CSV, ORDER_DOC, FAFB_CSV, MCNS_CSV, BANC_CSV)},
        "output": {str(OUT_CSV.relative_to(be.PROJECT)):
                   {"bytes": OUT_CSV.stat().st_size, "sha256": out_sha}},
        "re_run_digest_witness": {"previous_sha256": prev_sha,
                                  "this_sha256": out_sha, "verdict": re_run},
        "shape": {"columns": OUT_COLS, "data_rows": len(back),
                  "sections": len(section_order),
                  "section_order": section_order,
                  "section_order_source": str(ORDER_DOC.relative_to(be.PROJECT)),
                  "rows_per_section": block_rows,
                  "filled_cells_per_dataset": {ds: diff[ds]["total"]
                                               for ds in SOURCES},
                  # Every blank in the 249 × 3 bodyId grid is INSIDE a section: the
                  # grid holds 747 cells, 685 are filled, so 62 pad — and they are
                  # not spread evenly, because each column is only as tall as the
                  # tallest volume per type. Reported per column for that reason.
                  "blank_cells": len(back) * 3 - sum(diff[ds]["total"]
                                                     for ds in SOURCES),
                  "blank_cells_per_dataset": {
                      ds: len(back) - diff[ds]["total"] for ds in SOURCES},
                  # Which SECTIONS pad, and by how much — so a doc sentence about
                  # where the padding concentrates is read off this run, not
                  # estimated by hand.
                  "padding_by_section": {
                      ds: {l: block_rows[l] - per_ds_counts[ds][l]
                           for l in section_order
                           if block_rows[l] - per_ds_counts[ds][l] > 0}
                      for ds in SOURCES},},
        "per_type_counts": {ds: {l: per_ds_counts[ds][l] for l in section_order}
                            for ds in SOURCES},
        "native_vs_validated": diff,
        "type_order_md_plate_labels_vs_this_table": {
            "note": f"{ORDER_DOC.name} states its MCNS/FAFB/BANC numbers are the "
                    "deck's own labels, not a re-count; they are reported, never "
                    "gated — this run takes only the ORDER from that doc",
            "differing_types": plate_diff},
        "ordering_basis": "sections in plate order; member order inside a block "
                          "copied verbatim from each LabelMapper cell; no "
                          "cross-dataset pairing is implied by row position",
        "gates": [f"{ORDER_DOC.name}: 21 unique rows, exactly §0's 21 types",
                  "mapper 21 rows in §0 order, 685 member cells",
                  "685/685 members resolve in their own source table",
                  "source grouping label == std_label on every member",
                  "per-type counts == a direct pivot of the three sources",
                  "non-blank native type per member",
                  "written file: 249 rows / 242+245+198 filled / 21 max-height blocks",
                  "every block column reproduces its mapper cell verbatim",
                  "validated_type column == plate order repeated per block",
                  f"re-run digest witness: {re_run}"],
    }
    prior = be.preserve_prior_manifest(record, "combine_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "combine_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(
        f"# 67 — combined 21-type per-dataset clock table\n\n"
        f"Run: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n"
        f"Question: expand `53`'s LabelMapper into a padded, per-dataset 7-column "
        f"table of the 21 clock types, its sections ordered by "
        f"`{ORDER_DOC.relative_to(be.PROJECT)}` (the user, 2026-10-18: \"sort by the "
        f"docs/type_order.md\").\n\n"
        f"Script: `analysis/67_combined_clock_21types_per_dataset.py`\n\n"
        f"Inputs: LabelMapper CSV (membership + member order) + "
        f"`docs/type_order.md` (section order only) + the three published source "
        f"tables (FAFB 242 native `type`, MCNS 245, BANC 198).\n\n"
        f"Result: `data/clock_validated_expanded/"
        f"{OUT_CSV.name}` — {len(back)} rows, 21 sections of height "
        f"max(FAFB, MCNS, BANC) in plate order "
        f"({order_preview}), "
        f"{sum(diff[ds]['total'] for ds in SOURCES)} filled "
        f"bodyId cells (242/245/198) over a 249 × 3 grid, so "
        f"{manifest['shape']['blank_cells']} are padded — every one inside a "
        f"section, and not spread evenly: FAFB 7, male-CNS 4, BANC 51.\n\n"
        f"Stated, not smoothed: FAFB's native `type` equals `validated_type` on all "
        f"242 rows because `53` pivots FAFB on `type` while MCNS/BANC settle on "
        f"`settled_type`; MCNS differs on "
        f"{diff['male-cns:v1.0']['native_type_differs_from_validated']} and BANC on "
        f"{diff['banc_v888']['native_type_differs_from_validated']}. Row position "
        f"aligns sections only — it pairs no neurons across volumes. And "
        f"`{ORDER_DOC.name}`'s own MCNS/FAFB/BANC labels disagree with these settled "
        f"tallies on {len(plate_diff)}/21 types; the doc is read for order, never "
        f"for a number, and the differences are listed in the manifest.\n"
        f"{kept}\n"
        f"Next: none pending.\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[67] record: {record}")
    print("[67] ALL GATES GREEN")


if __name__ == "__main__":
    main()
