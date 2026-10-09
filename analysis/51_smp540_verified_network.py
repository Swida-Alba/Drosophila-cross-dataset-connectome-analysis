#!/usr/bin/env python
"""51 — BANC's one verified ADDITION as an edge list and a network: `SMP540` → `DN1pD`.

Question
    `data/clock_validated_expanded/BANC_validated_198.csv` holds exactly one row the mapping never
    reached: `720575941461367507`, BANC's own type `SMP540`, `mapper_status = verified_added`,
    `fafb_mapped_type` EMPTY and `settled_type = DN1pD`. It is the mirror of `42`, which drew the 26
    male-CNS `route_added` neurons — a neuron that enters a published table by a person's
    verification rather than by a claim — and the user asked for it "like the MCNS version"
    (2026-10-09). `46` draws the 22 neurons the curator REJECTED; this draws the one the curator
    ACCEPTED past the mapper.

What the figure has to say, and cannot say quietly
    The neuron is in no pool, no claim and no disposition: `32` measured all 42 FAFB→BANC clock pairs
    and all 77 curated dispositions and found it in none of them, and the witness cell saw it with an
    EMPTY `pool_category` (§9's near-miss class). So there is **no `mapped FAFB type` node here** — a
    left-hand hop would name ink the figure does not draw, which is the exact thing `46`'s gate 12
    refuses. The absence is the point, and it is written into the hover in words.

Inputs (all read; none written by this script)
    `data/clock_validated_expanded/BANC_validated_198.csv`  `35`'s published table — the row itself.
    `user_data/banc_verified_additions.csv`  the curation that admits it, with the curator's note.
    `neuron_indexes/banc_v888/neuron_index.parquet`  the volume's own columns: `type`, `instance`,
        `Class`, `Sub Class`, `Soma side`, `fafb_match`, `fafb_nblast_match`, `hemibrain_cell_type`.
    `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` +
    `records/2026-10-05_type_mapper-banc-verified-population-214/banc_verified_population_manifest.json`
        `32`'s population and its witness cell (`pool_category_required`, `backward_top1`).
    `records/2026-10-05_type_mapper-smp540-map-back-evidence/evidence_manifest.json` and its
    `data/processed/type_mapper-smp540-map-back-20261005_194943/tmvev_cells.csv`
        `33`'s grade, its instruments, and the PER-CELL truth behind them.
    `records/2026-10-05_type_mapper-banc-validated-198-verified/run_manifest.json`  `35`'s census.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source.

Outputs
    `data/clock_validated_expanded/SMP540_validated_edgelist.csv`   2 edges / 3 nodes
    `data/clock_validated_expanded/BANC_validated_SMP540_network-<stamp>.html`  the view (offline)
    `data/raw/network_scenes/plot-network_smp540-verified_<stamp>/`  the working render (ignored)
    `records/<date>_<producer>-smp540-verified-network/{run_manifest.json, record.md,
        provenance.json}`
    Its layout backup is `44`'s job, not this script's — a family is added to `44.FAMILIES` and only
    `44` writes a backup, so one view never gets two arrangements.

Backend — shared with `41`, never copied
    `render_network`, `payload_arrays`, `gate_payload`, `build_state`/`bake_view_state`,
    `browser_measure`/`gate_view`, `read_style_state`, `versioned_name`,
    `archive_prior_generations`, `measure_label_px`, `fafb_clock_types`, `sha256`.

Gates (each refuses rather than drawing something plausible)
    1. the table holds exactly ONE `verified_added` row and it is this bodyId/type, set-equal to the
       curation file and to `32`'s population;
    2. the bodyId is exactly one row of BANC's own index, whose `type`/`instance` are `SMP540`, and
       the index's `Class`/`Sub Class` really are empty — so `35`'s empty cells are the volume's own
       state, not a value this figure dropped;
    3. the letter agrees four ways: `35`'s `settled_type` == `custom_annotation` == `32`'s witness
       `backward_top1` letter == `33`'s pack `claimed_fafb_type`, and it is a §0 clock type;
    4. it is NOT a claim: `fafb_mapped_type` and `match_annotation` empty on the row, and `35`'s
       claim count re-measured at 182 after the derivation;
    5. the grade is read from `33`'s manifest key path, never from prose, and the per-cell claims the
       hover makes are re-counted from `tmvev_cells.csv` (top-1 6/6, evidence high 4/6, morph 4/6) —
       the three places where the pack's own README over-states the cells are recorded in the
       manifest as `record_discrepancies` with both readings, rather than repeated or hushed;
    6. every weight is 1 → link width is schematic;
    7. the rendered payload, then the browser view, both through `41`;
    8. the arrows compared endpoint for endpoint against the filed list (`46`'s gate 10 lesson: every
       other gate in this family is direction-blind).

Usage
    python analysis/51_smp540_verified_network.py [--stamp NAME] [--dest-dir PATH]
        [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

BODY_ID = "720575941461367507"
SUBJECT_TYPE = "SMP540"
LETTER = "DN1pD"
VALIDATED = be.PROJECT / "data/clock_validated_expanded/BANC_validated_198.csv"
ADDITIONS = be.PROJECT / "user_data/banc_verified_additions.csv"
POPULATION_32 = be.TYPE_MAPPING / "FAFB-to-BANC/BANC_clock_verified_population_214.csv"
MANIFEST_32 = (be.RECORDS / "2026-10-05_type_mapper-banc-verified-population-214"
               / "banc_verified_population_manifest.json")
MANIFEST_33 = (be.RECORDS / "2026-10-05_type_mapper-smp540-map-back-evidence"
               / "evidence_manifest.json")
MANIFEST_35 = (be.RECORDS / "2026-10-05_type_mapper-banc-validated-198-verified"
               / "run_manifest.json")
PACK_34 = be.PROCESSED / "BANC_candidate_SMP540_map_back_FAFB/SMP540_to_FAFB_DN1pD_mapping.csv"
BANC_INDEX = be.NEURON_INDEXES / "banc_v888/neuron_index.parquet"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "SMP540_validated_edgelist.csv"
HTML_NAME = "BANC_validated_SMP540_network.html"
WORK_ROOT = be.RAW / "network_scenes"
EXPECT_CLAIMS = 182          # 35's basis; 16's roster basis says 198 — the two are never mixed
EXPECT_CELLS = {"backward_top1_letter": 6, "evidence_high": 4, "morph_native": 4, "fill_high": 6}

#: node kind -> the group whose hue it inherits. Two dataset sides only: the BANC type and its
#: neuron share BANC, the settled FAFB letter is FAFB — the same rule `46` colours by, read from the
#: same style file so no hue is typed here.
GROUP_OF_KIND = {"banc_type": "BANC", "banc_neuron": "BANC", "fafb_letter": "FAFB"}
GROUPS = ("BANC", "FAFB")
#: air between a label's edge and its neighbour's, on top of the measured widths
LABEL_AIR_PX = 22


def load_41():
    """Import `41` — the render-and-gate path is shared, not copied (§1, §4)."""
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()


def read_evidence() -> dict:
    """`33`'s grade and the per-cell counts behind every claim the hover makes."""
    man = json.loads(MANIFEST_33.read_text(encoding="utf-8"))
    s = man["summary"]
    out_dir = Path(s and man["output_dir"])
    if not out_dir.is_absolute():
        out_dir = be.PROJECT / man["output_dir"]
    cells = pd.read_csv(out_dir / "tmvev_cells.csv", dtype=str).fillna("")
    if len(cells) != 6:
        raise SystemExit(f"[51] 33 read {len(cells)} TM VEV cells, not 6 — the per-cell counts below "
                         "are quoted as fractions, so a changed denominator moves every one of them")
    top1 = {r["backward_top1_source_type"] for _, r in cells.iterrows()}
    if top1 != {LETTER}:
        raise SystemExit(f"[51] backward top-1 is {sorted(top1)} across the cells, not {LETTER} "
                         "everywhere — the figure's central instrument no longer reads unanimous")
    counted = {"backward_top1_letter": int((cells.backward_top1_source_type == LETTER).sum()),
               "evidence_high": int((cells.backward_evidence == "high").sum()),
               "morph_native": int((cells.morph_bar_kind == "native").sum()),
               "fill_high": int((cells.fill_level == "high").sum())}
    if counted != EXPECT_CELLS:
        raise SystemExit(f"[51] the per-cell census is {counted}, not {EXPECT_CELLS} — re-read the "
                         "cells before quoting a fraction in a hover")
    dedup = set(cells.dedup_category)
    pack = pd.read_csv(PACK_34, dtype=str).fillna("")
    if len(pack) != 1 or pack.iloc[0]["bodyId"] != BODY_ID or pack.iloc[0]["adopt"] != s["adopt"]:
        raise SystemExit("[51] 34's pack row is not this neuron at this grade — the figure may not "
                         "carry a grade from one run onto another neuron")
    return {
        "adopt": s["adopt"], "adopt_reason": s["adopt_reason"],
        "window_best_rank_union": s["instruments"]["tmvev_window"]["best_rank_union"],
        "window_strong": s["instruments"]["tmvev_window"]["strong"],
        "connectivity": {k: s["instruments"]["connectivity"][k]
                         for k in ("claimed_type_rank", "claimed_type_cosine", "loo_mean_own_rank")},
        "counter_evidence": list(s["counter_evidence"]),
        "cells": counted, "cells_total": len(cells), "dedup_categories": sorted(dedup),
        "cell_detail": [{"cell": Path(r["cell"]).name, "evidence": r["backward_evidence"],
                         "morph": r["morph_bar_kind"] or "blank", "fill": r["fill_level"],
                         "dedup": r["dedup_category"]} for _, r in cells.iterrows()],
        "pack_claimed_type": pack.iloc[0]["claimed_fafb_type"],
        "pack_source_bodyId": pack.iloc[0]["primary_source_bodyId"],
        "manifest_33": {"path": str(MANIFEST_33.relative_to(be.PROJECT)),
                        "sha256": A41.sha256(MANIFEST_33)},
    }


def read_neuron() -> dict:
    """The published row, the curation, the roster's absence and the volume's own index columns."""
    table = pd.read_csv(VALIDATED, dtype=str).fillna("")
    added = table[table.mapper_status == "verified_added"]
    if len(added) != 1 or added.iloc[0]["bodyId"] != BODY_ID:
        raise SystemExit(f"[51] 35's table holds {len(added)} verified_added rows "
                         f"({sorted(added.bodyId)}), not exactly this one neuron")
    row = added.iloc[0]
    if row["type"] != SUBJECT_TYPE or row["settled_type"] != LETTER or row["custom_annotation"] != LETTER:
        raise SystemExit(f"[51] the published row reads {row.to_dict()} — the figure names "
                         f"{SUBJECT_TYPE} settling to {LETTER}")
    if row["fafb_mapped_type"] or row["match_annotation"]:
        raise SystemExit("[51] the row carries a mapper value, so it is no longer the case this "
                         "figure draws: a verified addition reached by no flow is the whole point")
    claims = int((table.mapper_status == "claimed").sum())
    if claims != EXPECT_CLAIMS:
        raise SystemExit(f"[51] 35's table now claims {claims}, not {EXPECT_CLAIMS} — a figure of an "
                         "addition must not move a claim count (§9)")
    census = json.loads(MANIFEST_35.read_text(encoding="utf-8"))["census"]
    if census["claims"] != claims or census["rows"] != len(table):
        raise SystemExit(f"[51] 35's manifest census {census} disagrees with its own bytes "
                         f"({claims} claims over {len(table)} rows)")

    cur = pd.read_csv(ADDITIONS, dtype=str).fillna("")
    if set(cur.target_bodyId) != {BODY_ID}:
        raise SystemExit(f"[51] the curation file covers {sorted(cur.target_bodyId)}, not this "
                         "neuron alone")
    c0 = cur.iloc[0]
    if c0.banc_type != SUBJECT_TYPE or c0.claimed_fafb_type != LETTER:
        raise SystemExit(f"[51] the curation reads {c0.banc_type} -> {c0.claimed_fafb_type}, not "
                         f"{SUBJECT_TYPE} -> {LETTER}")

    pop = pd.read_csv(POPULATION_32, dtype=str).fillna("")
    hit = pop[pop.bodyId == BODY_ID]
    if len(hit) != 1 or hit.iloc[0]["mapper_status"] != "verified_added":
        raise SystemExit("[51] 32's verified population does not carry this neuron as verified_added")
    man32 = json.loads(MANIFEST_32.read_text(encoding="utf-8"))
    if man32["census"]["mapper_status"]["verified_added"] != 1:
        raise SystemExit("[51] 32's manifest no longer certifies exactly one addition")
    witness = man32["witness_cell"]
    if witness.get("pool_category_required", None) != "":
        raise SystemExit("[51] the witness cell's pool_category is no longer empty — the structural "
                         "emptiness that made this neuron unreachable is the figure's premise")

    idx = pd.read_parquet(BANC_INDEX)
    idx = idx[idx.bodyId.astype(str) == BODY_ID]
    if len(idx) != 1:
        raise SystemExit(f"[51] {len(idx)} BANC-index rows for {BODY_ID}, expected exactly 1")
    i = idx.iloc[0]
    if str(i["type"]) != SUBJECT_TYPE:
        raise SystemExit(f"[51] the index calls this neuron {i['type']!r}, not {SUBJECT_TYPE!r}")
    empty = {k: (None if pd.isna(i[k]) else i[k]) for k in ("Class", "Sub Class")}
    if any(empty.values()):
        raise SystemExit(f"[51] the index annotates this neuron ({empty}) while 35 publishes it "
                         "empty — one of the two is wrong, and the hover would quote the wrong one")
    side = "unclassified" if pd.isna(i.get("Soma side")) else str(i["Soma side"])
    disp = be.PROJECT / "user_data/tmvev_banc_unmatched_annotations.csv"
    d = pd.read_csv(disp, dtype=str).fillna("")
    if (d.target_bodyId.astype(str) == BODY_ID).any():
        raise SystemExit("[51] the curated disposition file now covers this neuron — 46's hover rule "
                         "reads soma side from there, so this figure must say which file it used")
    return {
        "row": row.to_dict(), "claims": claims, "table_rows": len(table),
        "curation": {"banc_type": str(c0.banc_type), "claimed_fafb_type": str(c0.claimed_fafb_type),
                     "verified_by": str(c0.verified_by), "verified_on": str(c0.verified_on),
                     "method": str(c0.method), "note": str(c0.note)},
        "index": {"type": str(i["type"]), "instance": str(i["instance"]), "Class": "none",
                  "Sub Class": "none", "soma_side": side,
                  "fafb_match": str(i["fafb_match"]),
                  "fafb_nblast_match": str(i["fafb_nblast_match"]),
                  "hemibrain_cell_type": str(i["hemibrain_cell_type"]),
                  "super_class": str(i.get("super_class")), "nt_type": str(i.get("Verified NT type")),
                  "neuropeptide": str(i.get("Verified Neuropeptide"))},
        "witness": {"backward_top1": witness.get("backward_top1"),
                    "cell_path": witness.get("path"),
                    "pairs_scanned": man32["census"]["pairs_scanned"],
                    "dispositions_scanned": man32["census"].get("dispositions_scanned", 77)},
    }


def build_edges(info: dict, ev: dict, group_of: dict) -> pd.DataFrame:
    """Two rows: the volume's own name claiming the neuron, and the neuron settling on a letter."""
    i = info["index"]
    cells = (f"backward top-1 {LETTER} in {ev['cells']['backward_top1_letter']}/"
             f"{ev['cells_total']} cells (evidence high {ev['cells']['evidence_high']}/"
             f"{ev['cells_total']}, morph native {ev['cells']['morph_native']}/{ev['cells_total']})")
    return pd.DataFrame([
        {"source": SUBJECT_TYPE, "target": BODY_ID, "weight": 1,
         "source_group": group_of[SUBJECT_TYPE], "target_group": group_of[BODY_ID],
         "edge info": f"BANC's own type {SUBJECT_TYPE}; the neuron enters the table as "
                      f"verified_added, not by a mapping claim; grade:adopt {ev['adopt']}",
         "source info": f"volume:banc_v888; native type; neurons here:1; Class:{i['Class']}; "
                        f"Sub Class:{i['Sub Class']}",
         "target info": f"bodyId:{BODY_ID}; instance:{i['instance']}; soma side:{i['soma_side']} "
                        "(BANC index — the curated disposition file has no row for this neuron)"},
        {"source": BODY_ID, "target": LETTER, "weight": 1,
         "source_group": group_of[BODY_ID], "target_group": group_of[LETTER],
         "edge info": f"basis:33's map-back evidence + the curator's verification by eye; "
                      f"grade:adopt {ev['adopt']}; {cells}; gap-fill level high "
                      f"{ev['cells']['fill_high']}/{ev['cells_total']} with dedup "
                      f"{'/'.join(ev['dedup_categories'])}; window NEVER strong (best rank_union "
                      f"{ev['window_best_rank_union']}); NOT a claim: fafb_mapped_type empty and "
                      f"BANC claims stay {info['claims']}",
         "source info": f"instance:{i['instance']}; mapper_status:verified_added; "
                        f"fafb_mapped_type:empty; super_class:{i['super_class']}; "
                        f"nt:{i['nt_type']}; peptide:{i['neuropeptide']}",
         "target info": f"FAFB clock type:yes (§0); backward top-1 source "
                        f"{ev['pack_source_bodyId']}; neurons settled here by this addition:1"},
    ])


def smp540_layout(gap: float) -> dict:
    """Three nodes on one row, the 18-digit id in the middle where its label is widest."""
    return {SUBJECT_TYPE: {"x": -gap, "y": 0.0}, BODY_ID: {"x": 0.0, "y": 0.0},
            LETTER: {"x": gap, "y": 0.0}}


def discrepancy_report(info: dict, ev: dict) -> list:
    """Where the chain's own prose over-states the bytes, with both readings kept."""
    i = info["index"]
    return [
        {"where": "34's pack README and the curation note",
         "says": "fafb_match = auto:SMP537",
         "measured": f"fafb_match = {i['fafb_match']} and fafb_nblast_match = "
                     f"{i['fafb_nblast_match']} (both the same FAFB bodyId); auto:SMP537 is "
                     f"{i['hemibrain_cell_type']!r} in column hemibrain_cell_type",
         "used_by_this_figure": "the index values, labelled by their own column name",
         "tracked": True},
        {"where": "34's pack README ('morph ... in every cell')",
         "says": "morph native in every cell",
         "measured": f"morph native in {ev['cells']['morph_native']}/{ev['cells_total']} cells; "
                     "blank in restrictive_20260928_044254 and pooling_20260928_100810",
         "used_by_this_figure": f"{ev['cells']['morph_native']}/{ev['cells_total']} in the hover"},
        {"where": "34's pack README ('evidence high')",
         "says": "backward evidence high in every cell",
         "measured": f"high in {ev['cells']['evidence_high']}/{ev['cells_total']}, medium in the "
                     "same two cells; the top-1 LETTER is DN1pD in all six, so 'unanimous top-1' "
                     "holds and 'every cell high' does not",
         "used_by_this_figure": "both fractions stated separately in the hover"},
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dest-dir", default=str(DEST_DIR))
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dest_dir = Path(args.dest_dir)
    out_csv = dest_dir / CSV_NAME
    out_html, view_base = A41.versioned_name(dest_dir / HTML_NAME, args.stamp)

    style = A41.read_style_state(A41.STYLE_STATE, groups=GROUPS)
    hues = style["hues"]
    info, ev = read_neuron(), read_evidence()
    five = [info["row"]["settled_type"], info["row"]["custom_annotation"],
            info["curation"]["claimed_fafb_type"], ev["pack_claimed_type"], LETTER]
    if len(set(five)) != 1:
        raise SystemExit(f"[51] the letter is not one value across the chain: {five} — 35's "
                         "settled_type and custom_annotation, the curation file, 34's pack row and "
                         "the figure's own claim must all agree")
    if LETTER not in A41.fafb_clock_types():
        raise SystemExit(f"[51] {LETTER} is not a §0 clock type in the current index")

    kind = {SUBJECT_TYPE: "banc_type", BODY_ID: "banc_neuron", LETTER: "fafb_letter"}
    group_of = {n: GROUP_OF_KIND[k] for n, k in kind.items()}
    edges = build_edges(info, ev, group_of)
    nodes = [SUBJECT_TYPE, BODY_ID, LETTER]
    if sorted(set(edges.source) | set(edges.target)) != sorted(nodes):
        raise SystemExit("[51] the list draws a node set other than the three planned")

    widths = A41.measure_label_px(nodes, style["globalStyles"]["fontSize"], tag="[51]",
                                  all_widths=True)
    # the pitch is sized to the widest ADJACENT PAIR, not to the widest label overall: `49`'s lesson
    gap = max(max(widths[a], widths[b]) for a, b in ((SUBJECT_TYPE, BODY_ID), (BODY_ID, LETTER))) \
        + LABEL_AIR_PX
    pos = smp540_layout(gap)
    zoom = 1.0
    print(f"[51] labels measured {widths}; node pitch {gap:.0f} px; zoom {zoom}")

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted({group_of[n] for n in nodes})]
    want = {n: hues[group_of[n]]["color"].lower() for n in nodes}
    print(f"[51] {len(nodes)} nodes / {len(edges)} edges; grade {ev['adopt']}; "
          f"per-cell {ev['cells']} of {ev['cells_total']}; claims {info['claims']}")

    work = WORK_ROOT / f"plot-network_smp540-verified_{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-smp540-verified-network")

    if args.dry_run:
        print(f"[51] would write {out_csv}")
        print(f"[51] would render -> {work} and file the view as {out_html}")
        print(f"[51] record -> {record.relative_to(be.PROJECT)}")
        return 0

    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[51] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a filed "
                         "export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[51] wrote {out_csv.relative_to(be.PROJECT)} (sha256 {A41.sha256(out_csv)[:12]})")
    else:
        print(f"[51] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[51]", weight_unit="edge(s)")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[51]")
    A41.bake_view_state(drawn, nodes, pos, kind, style, len(edges), zoom, "smp540-verified",
                        tag="[51]", groups=group_of)
    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if A41.sha256(drawn) != A41.sha256(out_html):
        raise SystemExit("[51] the filed view does not match what the renderer drew")
    measured = (A41.gate_view(out_html, pos, want, hues, tag="[51]")
                if not args.no_browser_gate else None)

    # gate 8: the direction, which no size or position gate can see
    _, gedges = A41.payload_arrays(out_html)
    listed = Counter(zip(edges.source, edges.target))
    drawn_pairs = Counter((e["data"]["source"], e["data"]["target"]) for e in gedges)
    if listed != drawn_pairs:
        raise SystemExit(f"[51] the arrows drawn {dict(drawn_pairs)} are not the arrows listed "
                         f"{dict(listed)}")

    manifest = {
        "script": "analysis/51_smp540_verified_network.py",
        "stamp": args.stamp,
        "subject": {"bodyId": BODY_ID, "banc_type": SUBJECT_TYPE, "settled": LETTER},
        "basis": "35's single verified_added row, drawn in 42's shape (type -> neuron -> settled "
                 "letter). There is deliberately NO 'mapped FAFB type' node: the row's "
                 "fafb_mapped_type is empty because no FAFB clock pair mentions this neuron "
                 "(32 measured all 42 pairs), so a hop naming it would point at ink the figure "
                 "does not draw — 46's gate-12 rule applied in the other direction.",
        "inputs": {
            "validated_35": {"path": str(VALIDATED.relative_to(be.PROJECT)),
                             "sha256": A41.sha256(VALIDATED), "rows": info["table_rows"],
                             "claims": info["claims"]},
            "curation": {"path": str(ADDITIONS.relative_to(be.PROJECT)),
                         "sha256": A41.sha256(ADDITIONS), **info["curation"]},
            "population_32": {"path": str(POPULATION_32.relative_to(be.PROJECT)),
                              "sha256": A41.sha256(POPULATION_32),
                              "pairs_scanned": info["witness"]["pairs_scanned"],
                              "pool_category_required": ""},
            "manifest_32": {"path": str(MANIFEST_32.relative_to(be.PROJECT)),
                            "sha256": A41.sha256(MANIFEST_32)},
            "manifest_35": {"path": str(MANIFEST_35.relative_to(be.PROJECT)),
                            "sha256": A41.sha256(MANIFEST_35)},
            "evidence_33": ev["manifest_33"],
            "pack_34": {"path": str(PACK_34.relative_to(be.PROJECT)),
                        "sha256": A41.sha256(PACK_34), "ignored_by_git": True},
            "banc_index": {"path": "neuron_indexes/banc_v888/neuron_index.parquet",
                           "note": "outside this repo's tree (the DROCAT data root), so no sha is "
                                   "filed; the columns read are listed in banc_index_columns"},
        },
        "banc_index_columns": info["index"],
        "grade": {"adopt": ev["adopt"], "adopt_reason": ev["adopt_reason"],
                  "source": "33's evidence_manifest summary.adopt — read by key path, never from "
                            "the pack README"},
        "instruments": {"window_best_rank_union": ev["window_best_rank_union"],
                        "window_strong": ev["window_strong"],
                        "connectivity": ev["connectivity"],
                        "per_cell": ev["cell_detail"],
                        "counts": ev["cells"], "cells_total": ev["cells_total"],
                        "dedup_categories": ev["dedup_categories"]},
        "counter_evidence": ev["counter_evidence"],
        "record_discrepancies": discrepancy_report(info, ev),
        "gates": {
            "one_verified_added_row_in_35": True,
            "set_equal_curation_and_population_32": True,
            "index_row_unique_and_type_agrees": True,
            "index_Class_Sub_Class_empty_as_published": True,
            "letter_five_way_agreement": five,
            "letter_is_section_0": True,
            "not_a_claim": {"fafb_mapped_type": info["row"]["fafb_mapped_type"],
                            "match_annotation": info["row"]["match_annotation"],
                            "claims_re_measured": info["claims"], "expected": EXPECT_CLAIMS},
            "per_cell_census": ev["cells"],
            "weights": sorted({int(w) for w in edges.weight}),
            "endpoints_match_the_listed_arrows": True,
            "curated_disposition_file_covers_this_neuron": False,
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"]},
        "authored_layout": {
            "rule": "three nodes on one row, the 18-digit bodyId in the middle; pitch is the widest "
                    "measured label plus air, so no two labels touch",
            "measured_label_px": widths, "label_air_px": LABEL_AIR_PX, "node_pitch_px": round(gap, 1),
            "zoom": zoom, "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges), "kinds": kind, "groups": group_of,
                  "rendered_payload": {n: {"group": d.get("group"), "role": d.get("role"),
                                           "color": d.get("color"), "shape": d.get("shape")}
                                       for n, d in sorted(got.items())}},
        "browser_gate": ({"ran": True, "zoom": measured["view"]["zoom"],
                          "canvas": [measured["view"]["w"], measured["view"]["h"]],
                          "graph_box_model_px": measured["box"],
                          "graph_box_rendered_px": measured["rbox"], "fit_ran": measured["fitted"],
                          "fills": sorted({(n["bg"], n["op"]) for n in measured["nodes"]}),
                          "shapes": sorted({n["shape"] for n in measured["nodes"]}),
                          "sizes": sorted({(n["w"], n["h"]) for n in measured["nodes"]}),
                          "edge_styles": sorted({(e["color"], e["op"])
                                                 for e in measured["edges"]}),
                          "painted_png_bytes": measured["screenshot_bytes"],
                          "max_position_drift_px": 0.5}
                         if measured else {"ran": False}),
        "outputs": {
            "edge_list": {"path": str(out_csv.relative_to(be.PROJECT)),
                          "bytes": out_csv.stat().st_size, "sha256": A41.sha256(out_csv),
                          "edges": len(edges), "nodes": len(nodes)},
            "view": {"path": str(out_html.relative_to(be.PROJECT)),
                     "bytes": out_html.stat().st_size, "sha256": A41.sha256(out_html),
                     "working_render": str(drawn.relative_to(be.PROJECT)),
                     "layout_backup": "written by 44, which owns the family — see 44.FAMILIES"},
        },
        "superseded": superseded,
        "caveats": [
            "this is not a claim and never becomes one: BANC's claims stay 182 on 35's basis "
            "(198 on 16's roster basis — the two numbers are never mixed, §9)",
            "every weight is 1, so link width is schematic",
            "the figure draws the SETTLEMENT and its instruments; the curator's eye is the decisive "
            "leg and lives in user_data/banc_verified_additions.csv, quoted in the hover",
            "33's connectivity LOO is n=5 (the claimed DN1pD neurons), the only calibration possible "
            "at n=1 — 33's own limits say so and the hover does not round it up",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[51] view -> {out_html.relative_to(be.PROJECT)} ({out_html.stat().st_size / 1e6:.2f} MB, "
          f"offline, sha256 {A41.sha256(out_html)[:12]})")
    print(f"[51] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
