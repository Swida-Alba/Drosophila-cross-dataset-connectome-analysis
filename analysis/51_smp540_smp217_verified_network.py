#!/usr/bin/env python
"""51 — BANC's two no-flow settlements as an edge list and a network: `SMP540` → `DN1pD`, `SMP217` → `s-CPDN3A`.

Question
    `data/clock_validated_expanded/BANC_validated_198.csv` holds seven rows the mapping never
    reached. Two subjects, drawn at two granularities:
      * `SMP540` — ONE neuron, `720575941461367507`, `mapper_status = verified_added`,
        `fafb_mapped_type` EMPTY, `settled_type = DN1pD`. It entered the table through `32`-`35`: a
        map-back evidence run (`33`) and a pack (`34`), so its route is drawn at bodyId level
        (`type -> neuron -> letter`) with the instruments in the hover. The mirror of `42`, and what
        the user asked for "like the MCNS version" (2026-10-09).
      * `SMP217` — SIX neurons, `mapper_status = not_mapped`, `fafb_mapped_type` EMPTY,
        `custom_annotation = settled_type = s-CPDN3A`, `match_annotation` EMPTY. No instrument at
        all: no pack, no grade, no disposition token — the curator's assignment is the only
        evidence, which is why `16` publishes these six as "a curator's assignment and no name from
        either source" and `31` lifts them out of the DN3 tier so that tier closes to 127. The user
        asked (2026-10-10) for it **as `SMP217 -> s-CPDN3A`, without bodyId nodes**: one type-level
        edge carrying six neurons, beside SMP540's route, on SMP540's layout.

What the figure has to say, and cannot say quietly
    Neither subject is in a pool, a claim or a disposition file: `32` measured all 42 FAFB→BANC clock
    pairs and all 77 curated dispositions and found SMP540 in none, and its witness cell saw the
    neuron with an EMPTY `pool_category` (§9's near-miss class). So there is **no `mapped FAFB type`
    node for either route** — a left-hand hop would name ink the figure does not draw, the exact
    thing `46`'s gate 12 refuses. The absence is the point, and it is written into both hovers.
    The two routes are also NOT equally evidenced, and the layout must not imply parity: SMP540's
    edge carries `grade:adopt ready` behind six TM VEV cells, SMP217's carries the words "no
    instrument, no grade" and the count. Weight is the neuron count on both (`1` and `6`) and the
    ink is authored from it through `48`'s ABSOLUTE law, so the 6-neuron edge is visibly twice the
    width of the 1-neuron edges — the alternative, a schematic width, would let one edge stand for
    six neurons and look exactly like its neighbour standing for one.

Inputs (all read; none written by this script)
    `data/clock_validated_expanded/BANC_validated_198.csv`  `35`'s published table — both populations.
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv`
        `16`'s roster, which is where the 6 `SMP217` `custom_annotation` values are published.
    `data/clock_native_and_mapper/BANC_annotation_tiers.csv`
        `31`'s ladder, whose `rule` column names the same 6 as the DN3 tier's subtraction.
    `user_data/banc_verified_additions.csv`  the curation that admits SMP540, with the curator's note.
    `neuron_indexes/banc_v888/neuron_index.parquet`  the volume's own columns for all 7 neurons:
        `type`, `instance`, `Class`, `Sub Class`, `Soma side`, `fafb_match`, `fafb_nblast_match`,
        `hemibrain_cell_type`.
    `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` +
    `records/2026-10-05_type_mapper-banc-verified-population-214/banc_verified_population_manifest.json`
        `32`'s population and its witness cell (`pool_category_required`, `backward_top1`).
    `records/2026-10-05_type_mapper-smp540-map-back-evidence/evidence_manifest.json` and its
    `data/processed/type_mapper-smp540-map-back-20261005_194943/tmvev_cells.csv`
        `33`'s grade, its instruments, and the PER-CELL truth behind them. SMP217 has no analogue,
        and the manifest says so in a field rather than by silence.
    `records/2026-10-05_type_mapper-banc-validated-198-verified/run_manifest.json`  `35`'s census.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source.

Outputs
    `data/clock_validated_expanded/SMP540_SMP217_validated_edgelist.csv`   3 edges / 5 nodes
    `data/clock_validated_expanded/BANC_validated_SMP540_SMP217_network-<stamp>.html`  the view
    `data/raw/network_scenes/plot-network_smp540-smp217-verified_<stamp>/`  the working render (ignored)
    `records/<date>_<producer>-smp540-smp217-verified-network/{run_manifest.json, record.md,
        provenance.json}`
    Its layout backup is `44`'s job, not this script's — a family is added to `44.FAMILIES` and only
    `44` writes a backup, so one view never gets two arrangements. The `SMP540_validated_edgelist.csv`
    and the `BANC_validated_SMP540_network` view this replaces retire together: §3 forbids editing a
    filed export in place, and a live folder must not hold a list naming one subject beside a view
    naming two.

Backend — shared, never copied
    `41`: `render_network`, `payload_arrays`, `gate_payload`, `build_state`/`bake_view_state`,
    `browser_measure`/`gate_view`, `read_style_state`, `versioned_name`,
    `archive_prior_generations`, `measure_label_px`, `fafb_clock_types`, `sha256`.
    `48`: `PX_PER_NEURON`, `authored_width`, `edge_geometry_for` — the ink law is imported, because a
    scale anchored inside one figure is a claim about that figure (`48`'s recorded lesson) and two
    figures of one dataset must paint a neuron the same thickness.
    `46.overlap_report`, `49.label_clearance` — the two layout gates a second row makes necessary.

Gates (each refuses rather than drawing something plausible)
    1. SMP540: the table holds exactly ONE `verified_added` row and it is this bodyId/type,
       set-equal to the curation file and to `32`'s population;
    2. SMP217: the table's `type == SMP217` rows are exactly SIX, they are exactly the table's
       `not_mapped` rows (both ways, so a seventh no-flow neuron cannot join silently), every one
       carries `custom_annotation == settled_type == s-CPDN3A` with `fafb_mapped_type` and
       `match_annotation` empty, and `16`'s roster agrees on all six;
    3. every one of the 7 bodyIds is exactly one row of BANC's own index, whose `type` agrees, and
       the index's `Class`/`Sub Class` match what `35` publishes — SMP540's really are empty (so its
       empty cells are the volume's state, not a dropped value) and SMP217's carry `Sub Class == DN3`
       in BOTH tables, which is the witness `46` set for a node named after a class;
    4. each letter agrees across every source that states it (SMP540 five ways, SMP217 four) and
       both are §0 clock types;
    5. neither is a claim: `fafb_mapped_type` empty on all 7 rows and `35`'s claim count re-measured
       at 182 after the derivation (§9: an addition or a curation must not move a claim);
    6. the grade is read from `33`'s manifest key path, never from prose, and the per-cell claims the
       hover makes are re-counted from `tmvev_cells.csv` (top-1 6/6, evidence high 4/6, morph 4/6) —
       the three places where the pack's own README over-states the cells are recorded in the
       manifest as `record_discrepancies` with both readings, rather than repeated or hushed;
    7. the weights are the neuron counts (1, 1, 6), the widths are AUTHORED from them at
       `48.PX_PER_NEURON` px per neuron keyed by rendered endpoints, and the browser re-measures the
       painted ink against the authored width and the proportionality ratio — so the count is in the
       pixels and not only in a cell;
    8. the rendered payload, then the browser view, both through `41`;
    9. the arrows compared endpoint for endpoint against the filed list (`46`'s gate 10 lesson: every
       other gate in this family is direction-blind);
   10. no node box overlaps and no two labels on one band touch (`46`/`49`), which a two-row layout
       can break in ways a single row cannot.

Usage
    python analysis/51_smp540_smp217_verified_network.py [--stamp NAME] [--dest-dir PATH]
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
#: the second subject: a TYPE-level route standing for six neurons, with no bodyId nodes (the user,
#: 2026-10-10). Its count is read from the table, never from this constant — `S217_N` is what the
#: measurement is EXPECTED to say, which is the only honest use of a number in a gate.
S217_TYPE = "SMP217"
S217_LETTER = "s-CPDN3A"
S217_N = 6
VALIDATED = be.PROJECT / "data/clock_validated_expanded/BANC_validated_198.csv"
ROSTER_16 = be.PROJECT / "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
TIERS_31 = be.PROJECT / "data/clock_native_and_mapper/BANC_annotation_tiers.csv"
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
CSV_NAME = "SMP540_SMP217_validated_edgelist.csv"
HTML_NAME = "BANC_validated_SMP540_SMP217_network.html"
WORK_ROOT = be.RAW / "network_scenes"
WORK_TAG = "smp540-smp217-verified"
RECORD_TOPIC = "smp540-smp217-verified-network"
EXPECT_CLAIMS = 182          # 35's basis; 16's roster basis says 198 — the two are never mixed
EXPECT_CELLS = {"backward_top1_letter": 6, "evidence_high": 4, "morph_native": 4, "fill_high": 6}

#: node kind -> the group whose hue it inherits. Two dataset sides only: the BANC type and its
#: neuron share BANC, the settled FAFB letter is FAFB — the same rule `46` colours by, read from the
#: same style file so no hue is typed here.
GROUP_OF_KIND = {"banc_type": "BANC", "banc_neuron": "BANC", "fafb_letter": "FAFB"}
GROUPS = ("BANC", "FAFB")
#: air between a label's edge and its neighbour's, on top of the measured widths
LABEL_AIR_PX = 22
#: the vertical pitch between SMP540's row and SMP217's. SMP540's three positions are NOT moved by
#: this pass (the user: "keeping the existed SMP540 layout"), so the second subject lands BELOW the
#: first in the same two columns — left is BANC's own name, right is the FAFB letter — and the empty
#: middle of the second row is the figure saying plainly that this route has no neuron nodes.
ROW_DY_PX = 130.0


def load_41():
    """Import `41` — the render-and-gate path is shared, not copied (§1, §4)."""
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_mod(name, fn):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / fn)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()
#: the ink law, imported rather than retyped: 48 already fixed px-per-neuron for this dataset family
A48 = load_mod("tl48", "48_mcns_type_level_network.py")
A46 = load_mod("un22", "46_banc_unmatched22_network.py")
A49 = load_mod("mrg49", "49_smp227_5thslnv_merged_network.py")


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


def read_smp540() -> dict:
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


def read_smp217() -> dict:
    """BANC's six `not_mapped` SMP217 neurons, settled by a curator's assignment and nothing else.

    Every number the hover makes is re-measured here rather than copied from `16` or `31`: the roster
    and the published table must agree row for row, and `31`'s tier rule (`Sub Class == 'DN3' AND
    fafb_mapped_type == ''`) is RE-DERIVED on the roster and compared with the six this figure draws.
    The id LIST is published, not just the count — `46`'s reason: a mis-parse of a cell moves a
    listed set where a number alone would stay plausible.
    """
    table = pd.read_csv(VALIDATED, dtype=str).fillna("")
    rows = table[table.type == S217_TYPE]
    if len(rows) != S217_N:
        raise SystemExit(f"[51] 35's table holds {len(rows)} {S217_TYPE} rows, not {S217_N}")
    ids = sorted(rows.bodyId)
    if len(set(ids)) != len(ids):
        raise SystemExit(f"[51] a bodyId appears twice under {S217_TYPE}: {ids}")
    notmapped = sorted(table[table.mapper_status == "not_mapped"].bodyId)
    if notmapped != ids:
        raise SystemExit(f"[51] the table's `not_mapped` class is {len(notmapped)} rows and is not "
                         f"the {S217_TYPE} set — this group is named by a type but derived from a "
                         "status, and when the two stop being the same set the figure has to be "
                         "re-asked rather than silently re-scoped")
    # `itertuples` renames a column that is not a valid identifier to a POSITIONAL alias, so
    # `getattr(r, "Sub_Class")` raises AttributeError on `Sub Class` — the trap `41` records for
    # namedtuple rows (§7) one level further along. These rows are read as plain records instead,
    # where the key is the column name exactly as the CSV spells it.
    recs = rows.to_dict("records")
    for r in recs:
        if r["settled_type"] != S217_LETTER or r["custom_annotation"] != S217_LETTER:
            raise SystemExit(f"[51] {r['bodyId']} reads settled={r['settled_type']!r} "
                             f"annotation={r['custom_annotation']!r}, not {S217_LETTER} both ways")
        if r["fafb_mapped_type"] or r["match_annotation"]:
            raise SystemExit(f"[51] {r['bodyId']} carries a mapper value or a disposition token "
                             f"(mapped type {r['fafb_mapped_type']!r}, annotation "
                             f"{r['match_annotation']!r}) — the figure's premise is a settlement "
                             "reached by no flow at all")
        if r["Class"] or r["Sub Class"] != "DN3":
            raise SystemExit(f"[51] {r['bodyId']} publishes Class={r['Class']!r} "
                             f"Sub Class={r['Sub Class']!r}, not the empty Class / DN3 the node's "
                             "hover quotes")

    ro = pd.read_csv(ROSTER_16, dtype=str).fillna("")
    rr = ro[ro.bodyId.isin(ids)]
    if len(rr) != S217_N:
        raise SystemExit(f"[51] 16's roster holds {len(rr)} of these {S217_N} bodyIds — the "
                         "annotation this figure draws is published there, so a missing row means "
                         "one of the two tables moved")
    cols = ("type", "instance", "Class", "Sub Class", "mapper_status", "fafb_mapped_type",
            "custom_annotation", "match_annotation")
    a = {r["bodyId"]: tuple(r[c] for c in cols) for r in rr.to_dict("records")}
    b = {r["bodyId"]: tuple(r[c] for c in cols) for r in recs}
    if a != b:
        diff = {k: (a[k], b[k]) for k in a if a[k] != b.get(k)}
        raise SystemExit(f"[51] 16's roster and 35's table disagree on {sorted(diff)[:3]} — the "
                         "same eight columns must read the same way in both published tables")

    tiers = pd.read_csv(TIERS_31, dtype=str).fillna("")
    trow = tiers[(tiers.tier == "t2") & (tiers.label.str.contains("SMP217", regex=False))]
    if len(trow) != 1:
        raise SystemExit(f"[51] 31's ladder holds {len(trow)} rows naming {S217_TYPE}, expected 1 — "
                         "the figure cites that row as the published witness for this class")
    if trow.iloc[0]["neurons"] != str(S217_N):
        raise SystemExit(f"[51] 31's unmapped tier says {trow.iloc[0]['neurons']}, not {S217_N}")
    # re-derive 31's own rule on 16's roster: Sub Class == 'DN3' AND fafb_mapped_type == ''
    derived = sorted(ro[(ro["Sub Class"] == "DN3") & (ro.fafb_mapped_type == "")].bodyId)
    if derived != ids:
        raise SystemExit(f"[51] 31's rule re-derived on 16's roster gives {len(derived)} neurons, "
                         "not the 6 this figure draws — the tier and the figure would be quoting "
                         "different populations while naming the same one")

    idx = pd.read_parquet(BANC_INDEX)
    idx = idx[idx.bodyId.astype(str).isin(ids)]
    if len(idx) != S217_N:
        raise SystemExit(f"[51] the BANC index holds {len(idx)} rows for these {S217_N} bodyIds")
    # `str(None)` is 'None' and `str(nan)` is 'nan', so an EMPTY index cell would refuse against an
    # empty published cell — a checker that fires on a correct artifact. Read a missing value as the
    # empty string, which is what both published tables write.
    def cell(v):
        return "" if pd.isna(v) else str(v)

    sub = {str(r["bodyId"]): (cell(r["type"]), cell(r["Sub Class"]), cell(r["Class"]))
           for r in idx.to_dict("records")}
    for r in recs:
        t, sc, cl = sub[r["bodyId"]]
        if t != S217_TYPE or sc != "DN3" or cl != "":
            raise SystemExit(f"[51] the index calls {r['bodyId']} type={t!r} Sub Class={sc!r} "
                             f"Class={cl!r} while 35 publishes {r['type']!r}/"
                             f"{r['Sub Class']!r}/{r['Class']!r} — a node named {S217_TYPE} is a "
                             "claim about the volume's own column, and both must say it "
                             "(46's fragment-node witness)")
    sides = Counter("unclassified" if pd.isna(v) else str(v)
                    for v in idx["Soma side"]).most_common()
    return {"ids": ids, "tier_row": trow.iloc[0].to_dict(),
            "roster_columns": {k: v for k, v in zip(cols, a[ids[0]])},
            "index_agreement": {k: list(v) for k, v in sorted(sub.items())},
            "soma_sides": dict(sides)}


def build_edges(info: dict, ev: dict, s217: dict, group_of: dict) -> pd.DataFrame:
    """Three rows: SMP540's type claiming its neuron and the neuron settling on a letter, then
    SMP217 settling on a letter in one type-level hop — six neurons, no bodyId nodes."""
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
        {"source": S217_TYPE, "target": S217_LETTER, "weight": len(s217["ids"]),
         "source_group": group_of[S217_TYPE], "target_group": group_of[S217_LETTER],
         "edge info": f"basis: the curator's assignment in 16's custom_annotation, published as "
                      f"settled_type by 35; mapper_status:not_mapped on all {len(s217['ids'])}; "
                      f"NO INSTRUMENT AND NO GRADE — unlike SMP540, no 33-style map-back run exists "
                      f"for these, so the eye is the whole basis; weight = the neuron count; "
                      f"not a claim: fafb_mapped_type empty and BANC claims stay {info['claims']}; "
                      f"bodyIds:{';'.join(s217['ids'])}",
         "source info": f"volume:banc_v888; native type; neurons here:{len(s217['ids'])}; "
                        f"Class:none; Sub Class:DN3; soma side:"
                        f"{','.join(f'{k}={v}' for k, v in sorted(s217['soma_sides'].items()))}; "
                        f"witness:31's tier t2 {s217['tier_row']['label']!r} = "
                        f"{s217['tier_row']['neurons']} ({s217['tier_row']['rule']})",
         "target info": f"FAFB clock type:yes (§0); neurons settled here by this curation:"
                        f"{len(s217['ids'])}; reached by no FAFB clock pair (16 publishes "
                        f"fafb_mapped_type empty on all {len(s217['ids'])})"},
    ])


def layout(gap: float) -> dict:
    """SMP540's row exactly as it was, and SMP217's type-level route on a second row beneath it.

    The user's instruction was to keep the existing SMP540 layout, so its three positions are the
    ones `44`'s backup restores; the second subject lands in the SAME two columns — left is BANC's
    own name, right is the FAFB letter — and leaves the middle deliberately empty, because the
    middle is where SMP540's 18-digit bodyId sits and this route draws no neuron nodes. That
    emptiness is the figure's shape saying what the hover says in words.
    """
    return {SUBJECT_TYPE: {"x": -gap, "y": 0.0}, BODY_ID: {"x": 0.0, "y": 0.0},
            LETTER: {"x": gap, "y": 0.0},
            S217_TYPE: {"x": -gap, "y": ROW_DY_PX}, S217_LETTER: {"x": gap, "y": ROW_DY_PX}}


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

    #: `41.archive_prior_generations` keys on the view's OWN base, so a rename leaves the whole
    #: previous generation live beside the new one: the old list, the old view and its backup. One
    #: population cannot have two live names (`45` refuses the same for a deck), and §3 forbids
    #: editing a filed export in place, so the predecessor is retired as its own act first.
    stale = ([p for p in (dest_dir / "SMP540_validated_edgelist.csv",) if p.is_file()]
             + sorted(dest_dir.glob("BANC_validated_SMP540_network-*.html"))
             + sorted(dest_dir.glob("BANC_validated_SMP540_network-*-layout-bak.json")))
    if stale and not args.dry_run:
        raise SystemExit(
            f"[51] the renamed generation cannot run beside its predecessor "
            f"{[p.name for p in stale]} — move them to archive/ first (each byte hashed against "
            "git show HEAD: before the move), then re-run")

    style = A41.read_style_state(A41.STYLE_STATE, groups=GROUPS)
    hues = style["hues"]
    info, ev = read_smp540(), read_evidence()
    s217 = read_smp217()
    five = [info["row"]["settled_type"], info["row"]["custom_annotation"],
            info["curation"]["claimed_fafb_type"], ev["pack_claimed_type"], LETTER]
    if len(set(five)) != 1:
        raise SystemExit(f"[51] the letter is not one value across the chain: {five} — 35's "
                         "settled_type and custom_annotation, the curation file, 34's pack row and "
                         "the figure's own claim must all agree")
    for letter in (LETTER, S217_LETTER):
        if letter not in A41.fafb_clock_types():
            raise SystemExit(f"[51] {letter} is not a §0 clock type in the current index")
    # vispath paints a node's ID as its label, so a name shared by two layers draws as ONE node
    # (`46`'s gate 8). The two BANC names and the two FAFB letters must be pairwise disjoint as drawn.
    banc_names, fafb_letters = {SUBJECT_TYPE, S217_TYPE}, {LETTER, S217_LETTER}
    if banc_names & fafb_letters or len(banc_names | fafb_letters) != 4:
        raise SystemExit(f"[51] the node names collide: {sorted(banc_names)} vs "
                         f"{sorted(fafb_letters)} — a merged node would draw two populations as one")

    kind = {SUBJECT_TYPE: "banc_type", BODY_ID: "banc_neuron", LETTER: "fafb_letter",
            S217_TYPE: "banc_type", S217_LETTER: "fafb_letter"}
    group_of = {n: GROUP_OF_KIND[k] for n, k in kind.items()}
    edges = build_edges(info, ev, s217, group_of)
    nodes = [SUBJECT_TYPE, BODY_ID, LETTER, S217_TYPE, S217_LETTER]
    if sorted(set(edges.source) | set(edges.target)) != sorted(nodes):
        raise SystemExit("[51] the list draws a node set other than the five planned")
    weight_of = {(r.source, r.target): int(r.weight) for r in edges.itertuples()}
    if sorted(weight_of.values()) != [1, 1, S217_N]:
        raise SystemExit(f"[51] the weights read {sorted(weight_of.values())} — each edge must weigh "
                         f"the neurons it stands for ({SUBJECT_TYPE}'s two hops are one neuron "
                         f"each, {S217_TYPE}'s hop is {S217_N})")

    widths = A41.measure_label_px(nodes, style["globalStyles"]["fontSize"], tag="[51]",
                                  all_widths=True)
    # the pitch is sized to the widest ADJACENT PAIR, not to the widest label overall: `49`'s lesson
    gap_smp540 = max(max(widths[a], widths[b]) for a, b in ((SUBJECT_TYPE, BODY_ID),
                                                            (BODY_ID, LETTER))) + LABEL_AIR_PX
    gap = max(gap_smp540,
              max(widths[S217_TYPE], widths[S217_LETTER]) + LABEL_AIR_PX)
    if gap != gap_smp540:
        raise SystemExit(f"[51] adding {S217_TYPE} widened {SUBJECT_TYPE}'s row pitch from "
                         f"{gap_smp540:.1f} to {gap:.1f} px — the user asked to KEEP the existing "
                         f"{SUBJECT_TYPE} layout, so the second subject has to be fitted to the "
                         "first row, not the other way round. Shorten a label or widen the row "
                         "deliberately; do not let a second subject move the first one's nodes.")
    pos = layout(gap)
    zoom = 1.0
    hits = A46.overlap_report(pos, style["node"]["width"], style["node"]["height"] + 24)
    if hits:
        raise SystemExit(f"[51] node boxes overlap: {hits} — a second row makes this a real "
                         "possibility, and no position or size gate downstream can see it")
    touching = A49.label_clearance(pos, widths, LABEL_AIR_PX)
    if touching:
        raise SystemExit(f"[51] labels on one band would paint over each other: {touching}")
    print(f"[51] labels measured {widths}; node pitch {gap:.0f} px; row pitch {ROW_DY_PX:.0f} px; "
          f"zoom {zoom}")

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted({group_of[n] for n in nodes})]
    want = {n: hues[group_of[n]]["color"].lower() for n in nodes}
    print(f"[51] {len(nodes)} nodes / {len(edges)} edges; weights {sorted(weight_of.values())} "
          f"= neurons, painted at {A48.PX_PER_NEURON} px each; grade {ev['adopt']} "
          f"(SMP540 only); per-cell {ev['cells']} of {ev['cells_total']}; claims {info['claims']}")

    work = WORK_ROOT / f"plot-network_{WORK_TAG}_{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-{RECORD_TOPIC}")

    if args.dry_run:
        print(f"[51] would write {out_csv}")
        print(f"[51] would render -> {work} and file the view as {out_html}")
        print(f"[51] predecessor still live: {[p.name for p in stale] or 'none'}")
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

    drawn = A41.render_network(frame, declared, style, work, tag="[51]", weight_unit="neuron(s)")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[51]")
    # the ink law, imported from `48`: an ABSOLUTE px-per-neuron authored as a per-edge bypass keyed
    # by rendered endpoints, because the renderer's own linear scale is min-max over the data and
    # would paint a 6-neuron edge and a 1-neuron edge from the same two numbers.
    geometry = A48.edge_geometry_for(drawn, weight_of)
    A41.bake_view_state(drawn, nodes, pos, kind, style, len(edges), zoom, WORK_TAG,
                        tag="[51]", groups=group_of, edge_weight_labels=True,
                        edge_geometry=geometry)
    baked = drawn.read_text(encoding="utf-8")
    for probe, why in (('"edgeWeightLabels": true', "the count would not be printed beside the ink "
                                                   "that encodes it"),
                       ('"edgeGeometry"', "the authored widths would not reach the viewer and the "
                                          "ink would fall back to the renderer's min-max scale")):
        if probe not in baked:
            raise SystemExit(f"[51] the baked state does not turn {probe} on, so {why}")
    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if A41.sha256(drawn) != A41.sha256(out_html):
        raise SystemExit("[51] the filed view does not match what the renderer drew")
    measured = (A41.gate_view(out_html, pos, want, hues, tag="[51]")
                if not args.no_browser_gate else None)

    # gate 7: the INK, per edge, keyed by endpoints. `48`'s lesson applied to a second figure: the
    # renderer's own linear scale is min-max over the data's range, so it paints rank rather than
    # count and would put the same thickness on a 6-neuron edge and a 1-neuron edge if the authored
    # bypass ever stopped reaching the viewer. Every other gate here is width-blind.
    width_gate = {"ran": False}
    if measured:
        authored = {g["id"]: g["width"] for g in geometry}
        seen, wrong = set(), {}
        for e in measured["edges"]:
            key = (e["source"], e["target"])
            if key not in weight_of:
                raise SystemExit(f"[51] the view paints an edge this list does not write: {key}")
            seen.add(key)
            painted = float(str(e["width"]).rstrip("px"))
            if abs(painted - authored[e["id"]]) > A48.WIDTH_TOL_PX:
                wrong[key] = (weight_of[key], round(painted, 3), round(authored[e["id"]], 3))
        if seen != set(weight_of):
            raise SystemExit(f"[51] these edges are listed but not painted: "
                             f"{sorted(set(weight_of) - seen)}")
        if wrong:
            raise SystemExit(f"[51] the viewer paints these edges away from the authored width "
                             f"(neurons, painted px, authored px): {wrong}")
        by_weight = sorted({weight_of[(e["source"], e["target"])]:
                            round(float(str(e["width"]).rstrip("px")), 3)
                            for e in measured["edges"]}.items())
        if len(by_weight) != 2 or by_weight[0][1] >= by_weight[1][1]:
            raise SystemExit(f"[51] the two weights paint {by_weight} — a figure whose ink encodes a "
                             "neuron count is worthless if the count cannot be seen, and the whole "
                             "point of the SMP217 edge is that it stands for six")
        ratio_ink = by_weight[1][1] / by_weight[0][1]
        ratio_count = by_weight[1][0] / by_weight[0][0]
        if abs(ratio_ink - ratio_count) / ratio_count > 0.02:
            raise SystemExit(f"[51] {by_weight[1][0]}:{by_weight[0][0]} neurons paints "
                             f"{ratio_ink:.2f}:1 rather than {ratio_count:.2f}:1 — the min-max scale "
                             "has taken over again")
        width_gate = {"ran": True, "law": f"authored per-edge bypass: {A48.PX_PER_NEURON} px * "
                                          "weight (absolute, shared with 48)",
                      "px_per_neuron": A48.PX_PER_NEURON,
                      "painted_px_per_weight": dict(by_weight),
                      "authored": geometry,
                      "proportionality_check": {"counts": f"{by_weight[1][0]}:{by_weight[0][0]}",
                                                "ink_ratio": round(ratio_ink, 3),
                                                "count_ratio": round(ratio_count, 3)}}

    # gate 8: the direction, which no size or position gate can see
    _, gedges = A41.payload_arrays(out_html)
    listed = Counter(zip(edges.source, edges.target))
    drawn_pairs = Counter((e["data"]["source"], e["data"]["target"]) for e in gedges)
    if listed != drawn_pairs:
        raise SystemExit(f"[51] the arrows drawn {dict(drawn_pairs)} are not the arrows listed "
                         f"{dict(listed)}")

    manifest = {
        "script": "analysis/51_smp540_smp217_verified_network.py",
        "stamp": args.stamp,
        "subjects": {
            SUBJECT_TYPE: {"bodyIds": [BODY_ID], "settled": LETTER, "granularity": "one neuron, "
                         "drawn type -> bodyId -> letter", "basis": "35's single verified_added row, "
                         "graded by 33's map-back evidence", "instrument": "yes (33, 34)"},
            S217_TYPE: {"bodyIds": s217["ids"], "settled": S217_LETTER,
                        "granularity": "six neurons, drawn type -> letter with NO bodyId nodes "
                                       "(the user's instruction of 2026-10-10)",
                        "basis": "16's custom_annotation, published as settled_type by 35",
                        "instrument": "none — no map-back run, no grade, no disposition token"}},
        "basis": "Two routes, one figure: both are BANC neurons that no FAFB clock flow reaches, "
                 "settled by a person. There is deliberately NO 'mapped FAFB type' node on either "
                 "route: `fafb_mapped_type` is empty on all seven rows because no FAFB clock pair "
                 "mentions them (32 measured all 42 pairs for SMP540; 16 publishes the six SMP217 "
                 "as not_mapped), so a hop naming a mapped type would point at ink the figure does "
                 "not draw — 46's gate-12 rule applied in the other direction.",
        "inputs": {
            "validated_35": {"path": str(VALIDATED.relative_to(be.PROJECT)),
                             "sha256": A41.sha256(VALIDATED), "rows": info["table_rows"],
                             "claims": info["claims"]},
            "roster_16": {"path": str(ROSTER_16.relative_to(be.PROJECT)),
                          "sha256": A41.sha256(ROSTER_16),
                          "note": "where the 6 SMP217 custom_annotation values are published; "
                                  "compared column for column with 35's rows"},
            "tiers_31": {"path": str(TIERS_31.relative_to(be.PROJECT)),
                         "sha256": A41.sha256(TIERS_31),
                         "witness_row": s217["tier_row"]},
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
        "banc_index_columns_smp217": s217["index_agreement"],
        "smp217_soma_sides": s217["soma_sides"],
        "grade": {"applies_to": SUBJECT_TYPE, "adopt": ev["adopt"],
                  "adopt_reason": ev["adopt_reason"],
                  "source": "33's evidence_manifest summary.adopt — read by key path, never from "
                            "the pack README",
                  "smp217": "NO GRADE. 33 exists for SMP540 because a map-back run was made for it; "
                            "nothing comparable was ever run for the six SMP217, and the hover says "
                            "so rather than letting the shared layout imply an equal footing."},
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
            "letter_is_section_0": [LETTER, S217_LETTER],
            "not_a_claim": {"fafb_mapped_type": info["row"]["fafb_mapped_type"],
                            "match_annotation": info["row"]["match_annotation"],
                            "claims_re_measured": info["claims"], "expected": EXPECT_CLAIMS},
            "per_cell_census": ev["cells"],
            "weights_are_neuron_counts": sorted(weight_of.values()),
            "endpoints_match_the_listed_arrows": True,
            "curated_disposition_file_covers_this_neuron": False,
            "smp217_rows_in_35": len(s217["ids"]),
            "smp217_is_exactly_the_not_mapped_class_both_ways": True,
            "smp217_annotation_equals_settlement": S217_LETTER,
            "smp217_roster_16_matches_35_column_for_column": True,
            "smp217_tier_31_rule_re_derived_on_16": s217["tier_row"]["rule"],
            "smp217_index_type_and_sub_class_agree": True,
            "node_names_pairwise_disjoint_as_drawn": sorted(nodes),
            "no_node_box_overlaps": True,
            "no_same_band_labels_touch": True,
            "edge_ink_matches_authored_width_px": width_gate,
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"]},
        "authored_layout": {
            "rule": "SMP540's row is UNCHANGED from the previous generation (the user's instruction: "
                    "keep the existing SMP540 layout) — three nodes on one row, the 18-digit bodyId "
                    "in the middle. SMP217's route is a SECOND row beneath it in the same two "
                    "columns, with the middle left empty because this subject draws no neuron nodes. "
                    "Pitch is the widest measured label plus air, over every adjacent pair on both "
                    "rows, so no two labels touch.",
            "measured_label_px": widths, "label_air_px": LABEL_AIR_PX, "node_pitch_px": round(gap, 1),
            "row_pitch_px": ROW_DY_PX, "zoom": zoom, "positions": pos,
            "smp540_row_pitch_px": round(gap_smp540, 1),
            "second_subject_widened_the_first_rows_pitch": gap != gap_smp540,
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
                          "edge_widths_px": {f"{e['source']} -> {e['target']}":
                                             str(e["width"]) for e in measured["edges"]},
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
        "superseded_note": "archive_prior_generations keys on THIS view's base, so it retires only "
                           "re-runs of this name; the SMP540-named predecessor (list, view and "
                           "backup) was retired as a separate act before this run, and the run "
                           "refuses while it is still live",
        "caveats": [
            "neither route is a claim and neither becomes one: BANC's claims stay 182 on 35's basis "
            "(198 on 16's roster basis — the two numbers are never mixed, §9)",
            "weight IS the neuron count here (1, 1, 6) and the ink is authored from it at "
            f"{A48.PX_PER_NEURON} px per neuron — the same absolute law as 48's two type-level "
            "figures, so a neuron is one thickness across the family. This replaces the previous "
            "generation's 'every weight is 1, so width is schematic'",
            "the two routes are NOT equally evidenced: SMP540's grade rides six TM VEV cells and a "
            "connectivity rank; SMP217 rests on the curator's assignment alone, with no instrument "
            "and no grade, and both hovers say so",
            "SMP217 is drawn type -> letter with no bodyId nodes because that is what the user asked "
            "for; the six ids are in the edge's own `edge info` cell and in this manifest, so the "
            "collapsed count is auditable rather than implied",
            "BANC's SMP217 and male-CNS's SMP217 (42, 45's route pages) are different neurons in "
            "different volumes that happen to share a name and, as it happens, both settle six "
            "neurons on s-CPDN3A — read the volume, not the name",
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
