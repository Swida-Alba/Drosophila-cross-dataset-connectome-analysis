#!/usr/bin/env python
"""254 — the 32-type clock membership as a per-bodyId table + article figure.

Question
    `combined_32types_per-dataset.csv` stores each of the 32 clock types as ONE
    row with three semicolon-joined bodyId lists, so nothing reads across the
    three volumes line by line. The user asked (2026-11-13) for the same
    membership written per-bodyId, exactly like the 21-type
    `combined_clock_21types_per-dataset.csv` (`67`): 7 columns, one row per
    (type, slot), each type padded to max(FAFB, MCNS, BANC), sections in the
    canonical 32 order — then rendered as a research-article-quality table.

    The per-type file is LEFT UNTOUCHED: ~10 downstream lanes parse its
    semicolon format (`_clock_network_32types_support`, 140/183/193/218/222/
    229/237). The per-bodyId expansion is a NEW sibling deliverable, mirroring
    how the 21-type set keeps LabelMapper + combined side by side.

How
    Read `LabelMapper_clock_32types_FAFB-MCNS-BANC.csv` as the AUTHORITATIVE
    membership (which types, which members, in what order), take the SECTION
    ORDER from `docs/type_order.md`'s canonical 32 table, resolve every bodyId
    to its own 32-type source table for the native `native_type`, and emit one
    row per (type, slot) with blanks for the short columns. Member order inside
    a block is copied verbatim from the LabelMapper cell.

Inputs
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.csv
    data/clock_validated_32types/FAFB_validated_242_32types.csv   (242)
    data/clock_validated_32types/MCNS_validated_245_32types.csv   (245)
    data/clock_validated_32types/BANC_validated_197_32types.csv   (197)
    data/clock_validated_32types/combined_32types_per-dataset.csv (cross-gate)
    docs/type_order.md                                            (canonical order)

Outputs
    data/clock_validated_32types/combined_32types_per-bodyId.csv  (252 rows)
    data/clock_validated_32types/figures/annotation_table_per-bodyId/
        annotation_table_32types_p<N>.png / .svg   (paginated article table)
        README.md
    records/<date>_combined-32types-per-bodyid/ (record.md, manifest, provenance)

Gates — refuse rather than write
    mapper 32 rows in canonical order; 684 member cells (242/245/197).
    every member resolves in its own source table, groups on its type32 label,
    and carries a non-blank native_type.
    per-type counts == a direct pivot of each source's type32.
    each block column reproduces BOTH the LabelMapper cell and the existing
    per-type combined cell verbatim (the two deliverables cannot drift).
    written file: 252 rows, 684 filled bodyId cells, 32 max-height blocks.

Run
    python analysis/254_combined_32types_per_bodyid.py
    python analysis/254_combined_32types_per_bodyid.py --figure-only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import drocat_backend as be  # noqa: E402
from _publication_table import (A4_PORTRAIT, Column, a4_style,  # noqa: E402
                                render_table)

be.use_drocat()

V32 = be.PROJECT / "data" / "clock_validated_32types"
MAPPER = V32 / "LabelMapper_clock_32types_FAFB-MCNS-BANC.csv"
PERTYPE = V32 / "combined_32types_per-dataset.csv"
ORDER_DOC = be.PROJECT / "docs" / "type_order.md"
OUT_CSV = V32 / "combined_32types_per-bodyId.csv"
FIGDIR = V32 / "figures" / "annotation_table_per-bodyId"

SOURCES = {
    "flywire_FAFB_v783": (V32 / "FAFB_validated_242_32types.csv",
                          "flywire_FAFB_v783", 242),
    "male-cns:v1.0": (V32 / "MCNS_validated_245_32types.csv",
                      "male_cns_v1_0", 245),
    "banc_v888": (V32 / "BANC_validated_197_32types.csv", "banc_v888", 197),
}
OUT_COLS = ["validated_type", "FAFB bodyId", "FAFB type", "MCNS bodyId",
            "MCNS type", "BANC bodyId", "BANC type"]
BODY_COLS = {"FAFB bodyId": "flywire_FAFB_v783",
             "MCNS bodyId": "male-cns:v1.0",
             "BANC bodyId": "banc_v888"}


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def members(cell: str) -> list:
    return [x.strip() for x in str(cell).split(";") if x.strip()]


def canonical_order() -> list[str]:
    order = []
    for line in ORDER_DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|\s*([A-Za-z0-9_+\-]+)\s*\|\s*"
                     r"(non-DN3|DN3)\s*\|", line.strip())
        if m:
            order.append(m.group(2))
    if len(order) != 32 or len(set(order)) != 32:
        fail(f"{ORDER_DOC.name}: parsed {len(order)} canonical types, expected 32")
    return order


def load_native(path: Path, expected: int, ds: str) -> dict:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected:
        fail(f"{path.name}: {len(df)} rows, expected {expected}")
    if df["bodyId"].duplicated().any():
        fail(f"{path.name}: duplicate bodyIds")
    out = {str(r["bodyId"]).strip(): (str(r["type32"]).strip(),
                                      str(r["native_type"]).strip())
           for _, r in df.iterrows()}
    print(f"[254] {ds}: {len(out)} rows from {path.name}")
    return out


def build(order: list[str]) -> tuple[list, dict, dict]:
    native = {ds: load_native(p, n, ds) for ds, (p, _c, n) in SOURCES.items()}
    with MAPPER.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != 32:
        fail(f"{MAPPER.name}: {len(rows)} rows, expected 32")
    labels = [r["std_label"].strip() for r in rows]
    if labels != order:
        fail(f"mapper label order != canonical order: {labels}")

    groups, counts = {}, {ds: Counter() for ds in SOURCES}
    for r in rows:
        label = r["std_label"].strip()
        groups[label] = {ds: members(r[col]) for ds, (_p, col, _n) in SOURCES.items()}
        for ds in SOURCES:
            counts[ds][label] = len(groups[label][ds])
    total = sum(sum(len(v) for v in g.values()) for g in groups.values())
    if total != 684:
        fail(f"member cells {total}, expected 684")

    # cross-gate against the existing per-type deliverable
    pt_col = {"flywire_FAFB_v783": "FAFB", "male_cns_v1_0": "MCNS",
              "banc_v888": "BANC"}
    pt = pd.read_csv(PERTYPE, dtype=str, keep_default_na=False).set_index("type32")
    for label in order:
        for ds, (_p, col, _n) in SOURCES.items():
            cell = ";".join(groups[label][ds])
            if cell != str(pt.loc[label, f"{pt_col[col]}_bodyIds"]).strip():
                fail(f"{label}/{ds}: mapper cell != per-type combined cell")

    # gates: resolve + group + native non-blank + direct pivot
    direct = {}
    for ds, (path, _c, _n) in SOURCES.items():
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        direct[ds] = Counter(str(v).strip() for v in df["type32"])
    resolved = 0
    for label in order:
        for ds in SOURCES:
            if counts[ds][label] != direct[ds][label]:
                fail(f"count drift ({label},{ds}): mapper {counts[ds][label]} "
                     f"vs pivot {direct[ds][label]}")
            for bid in groups[label][ds]:
                got = native[ds].get(bid)
                if got is None:
                    fail(f"{bid} ({label},{ds}) absent from {SOURCES[ds][0].name}")
                grp, nt = got
                if grp != label:
                    fail(f"{bid} ({ds}) groups on {grp!r}, mapper says {label!r}")
                if not nt:
                    fail(f"{bid} ({ds}) blank native_type")
                resolved += 1
    print(f"[254] {resolved}/684 members resolve, group on their label, native non-blank")

    table, block_rows = [], {}
    for label in order:
        h = max(len(groups[label][ds]) for ds in SOURCES)
        block_rows[label] = h
        for slot in range(h):
            row = [label]
            for col, ds in BODY_COLS.items():
                ids = groups[label][ds]
                bid = ids[slot] if slot < len(ids) else ""
                nt = native[ds][bid][1] if bid else ""
                row += [bid, nt]
            table.append(row)
    print(f"[254] padded rows: {sum(block_rows.values())}")
    return table, block_rows, counts


def write_csv(table: list) -> str:
    prev = sha256(OUT_CSV) if OUT_CSV.is_file() else None
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(OUT_COLS)
        w.writerows(table)
    out = sha256(OUT_CSV)
    verdict = ("first pass" if prev is None else
               "byte-identical re-run" if prev == out else f"moved from {prev[:12]}")
    print(f"[254] wrote {OUT_CSV.name} ({OUT_CSV.stat().st_size} B, {verdict})")
    return out


def readback_gate(order, block_rows, counts):
    back = pd.read_csv(OUT_CSV, dtype=str, keep_default_na=False)
    if list(back.columns) != OUT_COLS:
        fail(f"header {list(back.columns)}")
    if len(back) != sum(block_rows.values()):
        fail(f"rows {len(back)} != {sum(block_rows.values())}")
    for col, ds in BODY_COLS.items():
        filled = back[col].str.strip() != ""
        if int(filled.sum()) != sum(counts[ds].values()):
            fail(f"{col}: {int(filled.sum())} filled != {sum(counts[ds].values())}")
        for label in order:
            block = back[back["validated_type"] == label]
            if len(block) != block_rows[label]:
                fail(f"block {label}: {len(block)} != {block_rows[label]}")
    if list(back["validated_type"]) != [l for l in order for _ in range(block_rows[l])]:
        fail("validated_type not 32 contiguous canonical blocks")
    print(f"[254] read-back: {len(back)} rows, "
          f"{sum(sum(counts[ds].values()) for ds in SOURCES)} filled cells, 32 blocks")
    return back


def render_figure(back: pd.DataFrame):
    rows = back.to_dict("records")
    columns = [
        Column("validated_type", "Clock type", width=70, align="left",
               fontsize=5, bold=True, wrap=False),
        Column("FAFB bodyId", "FAFB bodyId", width=88, align="left",
               fontsize=5, wrap=False),
        Column("FAFB type", "FAFB type", width=64, align="left", fontsize=5),
        Column("MCNS bodyId", "MCNS bodyId", width=42, align="left",
               fontsize=5, wrap=False),
        Column("MCNS type", "MCNS type", width=62, align="left", fontsize=5),
        Column("BANC bodyId", "BANC bodyId", width=88, align="left",
               fontsize=5, wrap=False),
        Column("BANC type", "BANC type", width=50, align="left", fontsize=5),
    ]
    style = a4_style(5.0)
    style.row_pad = 1.4
    style.line_gap = 1.15
    title = "Annotated clock neuron membership across three connectomes (32 types)"
    subtitle = ("Per-bodyId rows; each type padded to max(FAFB, MCNS, BANC). "
                "Blank = that volume has no further member of the type.")
    footnote = ("FAFB = flywire_FAFB_v783 (242), MCNS = male-cns v1.0 (245), "
                "BANC = banc_v888 (197). Native type is each volume's own "
                "annotation; row position aligns types only and pairs no "
                "neurons across volumes. Source: "
                "combined_32types_per-bodyId.csv.")
    infos = render_table(columns, rows,
                         out_base=FIGDIR / "annotation_table_32types",
                         title=title, subtitle=subtitle, footnote=footnote,
                         merge_first=True, style=style, page_size=A4_PORTRAIT)
    for i in infos:
        print(f"[254] wrote {Path(i['png']).name} + .svg "
              f"({i['rows']} rows, {i['svg_text_objects']} text objects)")
    return infos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figure-only", action="store_true",
                    help="redraw the figure from the stored CSV, no rebuild")
    args = ap.parse_args()
    print(f"[254] 32-type per-bodyId table — {datetime.now():%Y-%m-%d %H:%M:%S}")
    order = canonical_order()

    if args.figure_only:
        if not OUT_CSV.is_file():
            fail("--figure-only needs the stored CSV; run without the flag first")
        back = pd.read_csv(OUT_CSV, dtype=str, keep_default_na=False)
        infos = render_figure(back)
        record = be.new_record("combined-32types-per-bodyid")
        be.write_provenance(record)
        print(f"[254] figure-only redraw, record: {record}")
        return

    table, block_rows, counts = build(order)
    out_sha = write_csv(table)
    back = readback_gate(order, block_rows, counts)
    infos = render_figure(back)

    FIGDIR.mkdir(parents=True, exist_ok=True)
    (FIGDIR / "README.md").write_text(
        "# annotation_table_per-bodyId — the 32-type membership as an article table\n\n"
        "A paginated, publication-quality rendering of\n"
        "`../../combined_32types_per-bodyId.csv`: one row per (type, slot),\n"
        "7 columns, 32 type blocks in canonical order, each padded to\n"
        "max(FAFB, MCNS, BANC). Booktabs rules, 5 pt Arial, real-text PPT-safe\n"
        "SVG + 300 dpi PNG on A4 portrait pages (type blocks never split).\n\n"
        "Script: `analysis/254_combined_32types_per_bodyid.py`\n"
        "(`--figure-only` redraws from the stored CSV).\n\n"
        f"Pages: {len(infos)}; rows total {len(back)}; filled bodyId cells 684 "
        "(242 FAFB / 245 MCNS / 197 BANC).\n", encoding="utf-8")

    record = be.new_record("combined-32types-per-bodyid")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "inputs": {str(p.relative_to(be.PROJECT)): {"bytes": p.stat().st_size,
                                                    "sha256": sha256(p)}
                   for p in (MAPPER, PERTYPE, ORDER_DOC,
                             *[s[0] for s in SOURCES.values()])},
        "output_csv": {"path": str(OUT_CSV.relative_to(be.PROJECT)),
                       "bytes": OUT_CSV.stat().st_size, "sha256": out_sha},
        "figures": [{k: i[k] for k in ("png", "svg", "rows", "svg_text_objects")}
                    for i in infos],
        "shape": {"columns": OUT_COLS, "data_rows": len(back),
                  "sections": 32, "section_order": order,
                  "rows_per_section": block_rows,
                  "filled_cells_per_dataset": {ds: sum(counts[ds].values())
                                               for ds in SOURCES}},
        "per_type_counts": {ds: {l: counts[ds][l] for l in order} for ds in SOURCES},
        "ordering_basis": "canonical 32 order from docs/type_order.md; member "
                          "order verbatim from each LabelMapper cell; row "
                          "position aligns types only, pairs no neurons",
        "sibling_note": "combined_32types_per-dataset.csv (per-type, semicolon) "
                        "left untouched for the downstream lane readers",
        "gates": ["mapper 32 rows canonical order, 684 cells",
                  "684/684 resolve, group on label, native non-blank",
                  "per-type counts == direct source pivot",
                  "block columns == LabelMapper cell == per-type combined cell",
                  "read-back 252 rows / 684 filled / 32 max-height blocks"],
    }
    be.preserve_prior_manifest(record, "combine_manifest.json")
    (record / "combine_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(
        f"# 254 — 32-type per-bodyId combined table + annotation figure\n\n"
        f"Run: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n"
        f"Question: expand the 32-type membership into per-bodyId rows like the "
        f"21-type `67` table, then render it as an article table.\n\n"
        f"Script: `analysis/254_combined_32types_per_bodyid.py`\n\n"
        f"Result: `data/clock_validated_32types/combined_32types_per-bodyId.csv` "
        f"— {len(back)} rows, 32 canonical-order blocks padded to "
        f"max(FAFB,MCNS,BANC), 684 filled bodyId cells (242/245/197). The "
        f"per-type `combined_32types_per-dataset.csv` is untouched (downstream "
        f"lanes parse it); every block column was gated equal to both the "
        f"LabelMapper cell and that per-type cell. Figure: "
        f"`figures/annotation_table_per-bodyId/` — {len(infos)} paginated "
        f"booktabs pages, 5 pt Arial real-text SVG + 300 dpi PNG on A4 portrait.\n\n"
        f"Next: none pending.\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[254] record: {record}")
    print("[254] ALL GATES GREEN")


if __name__ == "__main__":
    main()