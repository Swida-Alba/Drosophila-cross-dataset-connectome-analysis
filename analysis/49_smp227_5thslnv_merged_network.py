#!/usr/bin/env python
"""49 — `41`'s SMP227 network and `47`'s double-claim network as ONE edge list and ONE view.

Question
    "Merge these two files and keep the current SMP227 layout. Merge the edge list and
    visualization from the sources." The two sources are the only two male-CNS figures in the
    family that draw a TYPE through its neurons to FAFB clock letters at bodyId level:

        `41`  MCNS_validated_SMP227_network      9 nodes / 12 edges — 1 type, 6 neurons, 2 letters,
                                                 every neuron settled to ONE drawn letter
        `47`  MCNS_validated_5thsLNv_LNd6_network 7 nodes / 12 edges — 1 type, 4 neurons, 2 letters,
                                                 each neuron drawn TWICE: the claim solid, the
                                                 valid-but-not-claimed letter faint

    They already share one arrangement convention (measured out of both filed views: type at
    y = -150, neurons on one row at 90 px pitch ordered by their letter, each letter at the mean x
    of the neurons it claims), so the merge is not a re-layout — it is one row of ten neurons under
    two types and over four letters, painted by the same rule. "Keep the SMP227 layout" is read as
    keeping that RULE and the ordering it implies, which moves SMP227's own neurons by a constant
    shift only: its six stay contiguous, in the same left-to-right order, with `s-CPDN3B` still
    left of `s-CPDN3D`.

Inputs (read, never written here)
    `data/clock_validated_expanded/SMP227_validated_edgelist.csv`      `41`'s filed list, read
        through `41.read_rows()` — the gated SMP227 settlement.
    `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv`  `47`'s filed list,
        whose rows this run rebuilds through `47.build_edges(47.read_rows())` and then compares
        back, so the merge cannot silently restate them.
    `data/clock_validated_expanded/MCNS_validated_245.csv`  `26`'s published table (both types'
        rows, and the claim count that must stay 204).
    `user_data/clock_plate_row_order.csv`  the curated letter order that sequences the shared row.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source.

Outputs
    `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv`
        (renamed 2026-10-10 so the list and its view share the stem
        `MCNS_validated_5thsLNv_LNd6_SMP227`, the way `48`'s type-level pair already files; the
        predecessor list retired to `archive/2026-10-10_superseded/174812/`, bytes re-hashed
        against `git show HEAD:`)
        22 edges / 18 nodes = the header route's 3 role nodes on 2 arrows, then 2 male-CNS types +
        10 neurons + 4 FAFB letters, in `47`'s eight-column shape (the columns are where each
        neuron's status, settlement basis and whole all-valid union live — `41`'s three-column
        curated shape has no room for them)
    `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html` (offline)
    `data/raw/network_scenes/plot-network_5thslnv-lnd6-smp227-merged_<stamp>/` (ignored)
    `records/<date>_<producer>-5thslnv-smp227-merged-settlement-only/{run_manifest.json, record.md,
        provenance.json}`
    The names put `5thsLNv_LNd6` FIRST, matching the sibling type-level figure `48` files as
    `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-…` (the user's correction of 2026-10-09:
    the two figures of one population pair disagreed about which type leads, because the names ran
    SMP227-first while the page draws it second).

    THE HEADER ROUTE (the user, 2026-10-10: "add a header route like" `46`'s BANC one) —
    `MCNS type -> MCNS bodyId -> settled FAFB type` — is the list's first two rows and a row of
    three role nodes above the type band, in `46`'s gate-12 shape: the route names the spine the
    twenty data edges below already draw, each hop states the class it stands for in its hover,
    and the route's ink is the style file's line colour, which no dataset group uses.

Backend — shared with `41`/`42`/`46`/`47`/`48`, never copied
    `41`'s `read_style_state`, `render_network`, `gate_payload`, `bake_view_state`, `gate_view`,
    `measure_label_px`, `versioned_name`, `archive_prior_generations`, `payload_arrays`;
    `46`'s `overlap_report`, `HEADER_DY` and the gate-10/gate-12 shape its header route proved;
    `47`'s `read_rows`, `build_edges`, `solve_zoom`, `UNCLAIMED_OPACITY`.
    Per-edge styles are keyed by the RENDERED endpoints, not the list's row order (`47`'s lesson:
    vispath reorders), and that matters more here than in either source because this figure has
    edges of two classes in BOTH halves of the row.

Gates
    1. the merge is a UNION and nothing else: each population's (source, target) pairs are
       set-equal to its own filed list — 12 + 12 = 24, no edge invented, none dropped;
    2. the two neuron sets are disjoint, and the ten ids are exactly `26`'s rows for the two types;
    3. every settlement is re-derived through `16.settled_type()` and agrees with the table, `16`'s
       roster and (for `5thsLNv_LNd6`) the curated double-claim assignment — the four-way agreement
       `47` gates, imported rather than restated;
    4. EXCLUSIVELY means one: every neuron has exactly one `neuron -> letter` edge and it is the
       letter `26` settles it on, checked from the list AND from the rendered payload (a rendered
       edge to a non-settled letter stops the run — `47` drew those faint, and here they are not a
       stray render but a different reading). The subtraction is gated too: the only edges the
       merge may drop are `47`'s own `claim:valid only` rows, read out of its filed list, so no
       claim can be quietly dropped to tidy the picture;
    5. all four letters are §0 `circadian_clock` types, re-derived from the index;
    6. `26`'s claim count re-measured at 204 after the derivation (§9: 9 claimed + 1 pooled + 4
       claimed here are not a mapping reach);
    7. every weight is 1 → width is schematic (`09`'s caveat, inherited from both sources);
    8. geometry: no node boxes overlap, and no two labels on the same band touch — measured per
       label in Chrome at the state's own `fontSize`, because the letters sit at group means and
       so are NOT on a uniform pitch (`46`: a size check cannot see a label); the header row is
       spaced by its own measured pitch, the widest adjacent pair of its three labels plus air;
    9. the rendered payload and the browser view, both imported: 18 nodes at the authored positions
       ≤0.5 px, the two imported hues plus the header's line ink, and exactly ONE painted edge
       style over the 22 edges — the header arrows are the figure's own ink, and the route's
       identity rides on its grey role nodes, not on a second line colour;
   10. the settlement census is re-measured as 2 / 2 / 3 / 3 (`5th-LNv` / `LNd_CRY+_ITP+` /
       `s-CPDN3B` / `s-CPDN3D`), which is the user's stated expectation checked against the table
       rather than agreed with;
   11. the DIRECTION as painted (`46`'s gate 10, ported): the arrow census by kind pair on the
       rendered payload — 10 `type -> neuron`, 10 `neuron -> settled letter`, and the header's 2 —
       refused if any class is drawn both ways, compared against the filed list's census, and then
       compared ENDPOINT for ENDPOINT, because a kind census cannot see one header arrow swapped
       with its own reverse;
   12. the header route is the sentence and nothing more (`46`'s gate 12, ported): the list OPENS
       with the two arrows in the order written, no role node appears in a data row, both ends of
       a header edge declare the HEADER group, the three role names collide with no data label and
       their ink with no data hue, and each arrow must stand for a class the figure ACTUALLY
       draws.

Usage
    python analysis/49_smp227_5thslnv_merged_network.py [--stamp NAME] [--dest-dir PATH]
        [--no-retire] [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

ANALYSIS = be.ANALYSIS
TABLE_26 = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
ROSTER_16 = be.PROJECT / "data/clock_native_and_mapper/MCNS_native_and_mapper.csv"
EDGELIST_41 = be.PROJECT / "data/clock_validated_expanded/SMP227_validated_edgelist.csv"
PLATE_ORDER = be.USER_DATA / "clock_plate_row_order.csv"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
#: Renamed 2026-10-10 so the list and its view share the stem `MCNS_validated_5thsLNv_LNd6_SMP227`
#: (the user's "unify the file naming"); the predecessor name
#: `5thsLNv_LNd6_SMP227_validated_edgelist.csv` retired to
#: `archive/2026-10-10_superseded/174812/` with its bytes re-hashed against `git show HEAD:`.
CSV_NAME = "MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv"
HTML_NAME = "MCNS_validated_5thsLNv_LNd6_SMP227_network.html"
WORK_ROOT = be.RAW / "network_scenes"
#: The type order in every one of these names is `5thsLNv_LNd6` first, which is the order the
#: sibling type-level figure (`48`) already uses and the order the merged row itself draws them in
#: (plate order puts `5th-LNv`/`LNd_CRY+_ITP+` left of `s-CPDN3B`/`s-CPDN3D`). The user set that on
#: 2026-10-09; the names used to run SMP227 first while the page drew it second, which made the two
#: figures of one population pair disagree about which is which.
GRAPH_NAME = "5thslnv-lnd6-smp227-merged"
RECORD_TOPIC = f"{be.PRODUCER}-5thslnv-smp227-merged-settlement-only"

SUBJECTS = ("SMP227", "5thsLNv_LNd6")
#: The two populations the merge joins, and the source generation each one retires.
POPULATIONS = (
    {"key": "smp227", "subject": "SMP227", "family_base": "MCNS_validated_SMP227_network",
     "expect_neurons": 6, "double_named": 0},
    {"key": "double", "subject": "5thsLNv_LNd6",
     "family_base": "MCNS_validated_5thsLNv_LNd6_network",
     "expect_neurons": 4, "double_named": 4},
)

#: `41`'s measured arrangement: GAP_X 90 between neurons, BAND_Y 150 above and below the row.
GAP_X = 90
BAND_Y = 150
REF_CANVAS = (1320, 822)
REF_MARGIN = 60
LABEL_AIR_PX = 14
ZOOM_FLOOR = 0.6


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load("smp227_network", "41_smp227_validated_network.py")
A46 = load("banc_unmatched22_network", "46_banc_unmatched22_network.py")
A47 = load("5thslnv_lnd6_double_claim_network", "47_5thslnv_lnd6_double_claim_network.py")
A16 = load("native_and_mapper_tables", "16_native_and_mapper_tables.py")

#: The HEADER ROUTE (the user, 2026-10-10: "add a header route like" `46`'s BANC one of
#: 2026-10-09) — `MCNS type -> MCNS bodyId -> settled FAFB type` — written as EDGE ROWS opening
#: the list and drawn as nodes in one row above the type band, in `46`'s gate-12 shape: the route
#: names the spine the twenty data edges below already draw, so each of its hops names a class of
#: edges this figure actually draws, and the gate refuses a hop whose class is empty. The role
#: names are this figure's own columns: the male-CNS native type, its bodyId, and the letter
#: `26`'s `settled_type` puts it on. (`46`'s last role reads `validated` because that curation's
#: outcomes include non-clock names and fragments; every outcome here IS a settled letter, so the
#: word is `settled` — each figure states its own basis, not a borrowed one.)
HEADER_GROUP = "HEADER"
HEADER_NODES = ["MCNS type", "MCNS bodyId", "settled FAFB type"]
HEADER_KIND_OF = {"MCNS type": "header_type", "MCNS bodyId": "header_neuron",
                  "settled FAFB type": "header_settled"}
#: The route's two arrows, left to right in the order the sentence reads, matching the direction
#: the data itself flows in this figure (type -> neuron -> letter; `46`'s arrows run away from its
#: neurons, so its header row does too — each route repeats its own figure's direction).
HEADER_EDGES = [("MCNS type", "MCNS bodyId"),
                ("MCNS bodyId", "settled FAFB type")]
#: Which of the neurons' own edge classes each hop stands for, as rendered kind pairs — gate 12
#: refuses a header arrow whose data class the figure does not draw.
HEADER_HOP_OF = {("header_type", "header_neuron"): (("mcns_type", "mcns_neuron"),),
                 ("header_neuron", "header_settled"): (("mcns_neuron", "fafb_type"),)}
#: The header row's height above the topmost band: `46`'s measured value, which clears the same
#: node geometry (45 x 20 at fontSize 8) this family renders with.
HEADER_DY = A46.HEADER_DY


def ids_of(cell: str) -> list:
    """The mapper's `;`-joined cell, in the order the file writes it (a set would lose the union)."""
    return [t.strip() for t in str(cell).replace(",", ";").split(";") if t.strip()]


def plate_letter_order() -> list:
    """The curated plate row order — the family's one source for how letters sequence.

    Read here rather than passed in, so `read_merged()` cannot be called with a global left unset by
    `main()`: `48` and `05` order their letter columns by this same file, and a caller that silently
    got `[]` would fail inside `.index()` far from the cause.
    """
    order = pd.read_csv(PLATE_ORDER, dtype=str, keep_default_na=False)
    return [r.fafb_type.strip() for r in order.itertuples()]


def letters_in_plate_order(letters, where: str) -> list:
    """Sort letters by the curated order, refusing on one the file does not place."""
    plate = plate_letter_order()
    missing = sorted(set(letters) - set(plate))
    if missing:
        raise SystemExit(f"[49] {missing} is not placed by "
                         f"`user_data/clock_plate_row_order.csv`, so {where} would have no order — "
                         "the row is curated data, not a code constant (AGENTS §7)")
    return sorted(letters, key=plate.index)


def read_merged() -> tuple:
    """Both populations' rows, each through its OWN gated reader, plus the merged edge list."""
    table = pd.read_csv(TABLE_26, dtype=str, keep_default_na=False)
    roster = pd.read_csv(ROSTER_16, dtype=str, keep_default_na=False)

    smp = A41.read_rows(EDGELIST_41)                      # gates the curated list against 26 + §0
    if smp["subject"] != "SMP227":
        raise SystemExit(f"[49] 41.read_rows() resolved subject {smp['subject']!r}, not SMP227")
    dbl_rows, _dbl_table, claimed_by_letter = A47.read_rows()   # gates 4 ids across 4 files
    dbl = A47.build_edges(dbl_rows)                       # 47's own 12 rows, byte for byte

    # The merged neuron census must be 26's rows for BOTH types and nothing else.
    for pop in POPULATIONS:
        ids = set(table[table.type == pop["subject"]].bodyId)
        got = (set(smp["listed"]) if pop["key"] == "smp227"
               else {r["bodyId"] for r in dbl_rows})
        if got != ids:
            raise SystemExit(f"[49] {pop['subject']}: this figure draws {sorted(got)} but 26's "
                             f"table holds {sorted(ids)} — the merge would draw a population the "
                             "published table does not settle")
        if len(ids) != pop["expect_neurons"]:
            raise SystemExit(f"[49] {pop['subject']}: {len(ids)} neurons, expected "
                             f"{pop['expect_neurons']}")
    both = set(smp["listed"]) | {r["bodyId"] for r in dbl_rows}
    if len(both) != 10:
        raise SystemExit(f"[49] the two populations share neurons ({sorted(both)}) — one row would "
                         "draw one node for two claims")

    # Per-neuron reading the hover carries: the whole all-valid union, the settlement and its basis.
    info = {}
    for b in sorted(both):
        r26 = table[table.bodyId == b].iloc[0]
        r16 = roster[roster.bodyId == b]
        if len(r16) != 1:
            raise SystemExit(f"[49] {b}: {len(r16)} rows in 16's roster, expected exactly one")
        r16 = r16.iloc[0]
        want, basis = A16.settled_type(r26.custom_annotation, r26.fafb_mapped_type,
                                      r26.match_annotation)
        if want != r26.settled_type:
            raise SystemExit(f"[49] {b}: 16.settled_type() says {want!r} while 26 publishes "
                             f"{r26.settled_type!r} — the figure may not settle on another rule")
        if r16.fafb_mapped_type != r26.fafb_mapped_type:
            raise SystemExit(f"[49] {b}: 16's union cell {r16.fafb_mapped_type!r} differs from "
                             f"26's {r26.fafb_mapped_type!r}")
        info[b] = {"bodyId": b, "type": r26.type, "instance": r26.instance,
                   "status": r26.mapper_status, "settled": r26.settled_type, "basis": basis,
                   "union": ids_of(r26.fafb_mapped_type),
                   "side": r26.instance.rsplit("_", 1)[-1] if "_" in r26.instance else "n/a"}
        if r26.match_annotation:
            raise SystemExit(f"[49] {b} carries a disposition token — that column is empty for "
                             "male-CNS (26)")

    letters = letters_in_plate_order(set(smp["settle"].values()) | set(claimed_by_letter),
                                     "the merged letter row")
    axioms = A41.fafb_clock_types()
    if not set(letters) <= axioms:
        raise SystemExit(f"[49] letters outside §0: {sorted(set(letters) - axioms)}")
    claims = int((table.mapper_status == "claimed").sum())
    if claims != 204:
        raise SystemExit(f"[49] the table now claims {claims}, not 204 — a derivation may not move "
                         "a claim count (§9)")

    edges, dropped = build_merged(smp, dbl_rows, dbl, info)
    return edges, smp, dbl_rows, dbl, info, letters, table, claims, dropped


def header_edges(n_type: int, n_settled: int) -> list[dict]:
    """The header route as the list's first rows — `46`'s gate-12 shape, in this figure's words.

    Three role nodes, two arrows, in the order the sentence puts them, each hover carrying the
    count of the class the hop stands for; the gates refuse if ink and legend ever disagree.
    Nothing here is a neuron fact: the three ids name ROLES, not a type, a cell or a letter,
    which is why they get their own group, their own ink (the style file's line colour, which no
    dataset group uses) and the words `header route` first in every hover.
    """
    stands = {("MCNS type", "MCNS bodyId"): f"{n_type} type -> neuron edges",
              ("MCNS bodyId", "settled FAFB type"):
                  f"{n_settled} neuron -> settled-letter edges"}
    role = "role node:header route only; names no neuron, no type and no letter"
    out = []
    for a, b in HEADER_EDGES:
        out.append({"source": a, "target": b, "weight": 1,
                    "source_group": HEADER_GROUP, "target_group": HEADER_GROUP,
                    "edge info": (f"header route; hop:{a} -> {b}; stands for:{stands[(a, b)]}; "
                                  "the route reads:MCNS type -> MCNS bodyId -> settled FAFB "
                                  "type; the arrows are the figure's own, gated to the data "
                                  "class each hop names"),
                    "source info": f"{role}; the band below:{a}",
                    "target info": f"{role}; the band below:{b}"})
    return out


def build_merged(smp: dict, dbl_rows: list, dbl: pd.DataFrame, info: dict) -> tuple:
    """SMP227's 12 rows in `47`'s shape, then `47`'s own rows MINUS its valid-only edges.

    The user's instruction of 2026-10-09 is that `5thsLNv_LNd6`'s four neurons connect to
    `5th-LNv` (2) and `LNd_CRY+_ITP+` (2) EXCLUSIVELY, by `26`'s `settled_type`. That is what the
    table says already — `47`'s claim partition is 2 + 2 — so the change is not a recount, it is
    dropping the four edges that are NOT settlements: `47` drew each neuron's second valid letter
    faint, and this figure now draws the settlement only, for BOTH populations, which is also what
    makes the two halves symmetric (the asymmetry the first merge pass measured and published
    disappears with it). Nothing is hidden: every neuron's whole all-valid union still rides in its
    hover, the dropped pairs are returned for the manifest, and `47`'s own list and view stay filed
    as the figure that draws the union.
    """
    n_by_letter = Counter(smp["settle"].values())
    rows = []
    for b in sorted(smp["listed"], key=lambda x: int(x)):
        i = info[b]
        who = (f"bodyId:{b}; instance:{i['instance']}; status:{i['status']}; "
               f"settled_by:{i['basis']}; validly named by:{';'.join(i['union'])}")
        extra = ""
        if len(i["union"]) > 1:
            extra = (f"; {len(i['union']) - 1} further valid letter(s) NOT drawn here — this figure "
                     "draws the settlement only, see 47 for the double-claim reading")
        rows.append({"source": "SMP227", "target": b, "weight": 1,
                     "source_group": "MCNS", "target_group": "MCNS",
                     "edge info": f"male-CNS type SMP227; assigned side:{i['side']}",
                     "source info": "volume:male-cns:v1.0; native type",
                     "target info": who})
        rows.append({"source": b, "target": i["settled"], "weight": 1,
                     "source_group": "MCNS", "target_group": "FAFB",
                     "edge info": (f"claim:{'claimed' if i['status'] == 'claimed' else 'pooled'};"
                                   f" settled here{extra}"),
                     "source info": who,
                     "target info": ("FAFB clock type:yes; claims this neuron:"
                                     f"{n_by_letter[i['settled']]}"
                                     if i["status"] == "claimed" else
                                     "FAFB clock type:yes; this neuron is POOLED, not claimed")})
    keep = [r for r in dbl.to_dict("records")
            if not str(r["edge info"]).startswith("claim:valid only")]
    undrawn = [(r["source"], r["target"]) for r in dbl.to_dict("records")
               if str(r["edge info"]).startswith("claim:valid only")]
    n_type = sum(1 for r in rows + keep if r["source"] in SUBJECTS)
    n_settled = sum(1 for r in rows + keep if r["source"] in info)
    out = pd.DataFrame(header_edges(n_type, n_settled) + rows + keep)
    if len(out) != 22 or len(undrawn) != 4 or (n_type, n_settled) != (10, 10):
        raise SystemExit(f"[49] the list holds {len(out)} edges ({n_type} type + {n_settled} "
                         f"settled) and dropped {len(undrawn)} — expected 22 (2 header arrows + "
                         "10 + 10 data) and 4 (47's valid-only set)")
    return out, undrawn


def merged_layout(letters: list, info: dict, header_dx: float) -> tuple:
    """`41`'s three-band rule over the shared row, with the header route as one row above them.

    Neurons are ordered by their letter, in plate order. SMP227's six keep their relative order and
    their 90 px pitch; the whole block only shifts, so the arrangement the user pointed at is the
    one that survives. The header row is `46`'s placement rule: HEADER_DY above the topmost band,
    centred on the DATA nodes' own x span (the bands are not symmetric about x=0), spaced by its
    own measured pitch rather than by GAP_X — its three labels are not on the row's uniform grid.
    """
    settle = {b: info[b]["settled"] for b in info}
    order = sorted(info, key=lambda b: (letters.index(settle[b]), int(b)))
    half = GAP_X * (len(order) - 1) / 2
    pos = {s: {"x": 0.0, "y": -BAND_Y} for s in SUBJECTS}
    for j, b in enumerate(order):
        pos[b] = {"x": j * GAP_X - half, "y": 0.0}
    for letter in letters:
        xs = [pos[b]["x"] for b in order if settle[b] == letter]
        pos[letter] = {"x": sum(xs) / len(xs), "y": BAND_Y}
    for s in SUBJECTS:                                     # each type over its own neurons
        xs = [pos[b]["x"] for b in order if info[b]["type"] == s]
        pos[s] = {"x": sum(xs) / len(xs), "y": -BAND_Y}
    xs = [p["x"] for p in pos.values()]                    # data nodes only, so far
    centre = (min(xs) + max(xs)) / 2
    header_y = round(min(p["y"] for p in pos.values()) - HEADER_DY, 2)
    last = len(HEADER_NODES) - 1
    for i, k in enumerate(HEADER_NODES):
        pos[k] = {"x": round(centre + (i - last / 2) * header_dx, 2), "y": header_y}
    layout = {"header_row": {"y": header_y, "pitch_px": round(header_dx, 2),
                             "centre_x": round(centre, 2), "order": HEADER_NODES}}
    return pos, order, layout


def solve_zoom(pos: dict, node_w: int, node_h: int) -> float:
    xs = [p["x"] for p in pos.values()]
    ys = [p["y"] for p in pos.values()]
    wide = (max(xs) - min(xs)) + node_w
    high = (max(ys) - min(ys)) + node_h
    zoom = min((REF_CANVAS[0] - 2 * REF_MARGIN) / wide,
               (REF_CANVAS[1] - 2 * REF_MARGIN) / high, 1.0)
    if zoom < ZOOM_FLOOR:
        raise SystemExit(f"[49] the authored box is {wide:.0f}x{high:.0f} model px, needing zoom "
                         f"{zoom:.2f} for {REF_CANVAS} — below the {ZOOM_FLOOR} floor")
    return math.floor(zoom * 1000) / 1000


def label_clearance(pos: dict, widths: dict, clear_px: float) -> list:
    """Labels on the SAME band that would paint over one another.

    The letters sit at their group means, so their spacing is not a constant pitch and the widest
    label alone cannot answer the question — `46`'s "a size check cannot see a label", applied to a
    row whose gaps vary.
    """
    hits = []
    by_band: dict = {}
    for n, p in pos.items():
        by_band.setdefault(round(p["y"], 1), []).append(n)
    for _, names in sorted(by_band.items()):
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                need = (widths.get(a, 0.0) + widths.get(b, 0.0)) / 2 + clear_px
                gap = abs(pos[a]["x"] - pos[b]["x"])
                if gap < need:
                    hits.append((a, b, round(gap, 1), round(need, 1)))
    return hits


def edge_styles_for(drawn: Path, info: dict, letters: list, style: dict,
                    header: set) -> tuple:
    """Key each RENDERED edge to its class by ENDPOINTS — never by the edge-list row order.

    This is also the gate for the user's word EXCLUSIVELY: a rendered `neuron -> letter` edge whose
    letter is not that neuron's `settled_type` stops the run. `47` drew those as faint edges, so
    they are not a stray render — they are the union, and this figure no longer carries them. The
    endpoint keying still matters for the same reason `47` needed it (vispath reorders and may flip
    a pair), and it is what makes the refusal name the actual pair rather than a row index.
    The header's two arrows are a class of their own (`header`), and they must be drawn exactly as
    the list writes them — the route IS a sentence about direction.
    """
    claimed = {b: i["settled"] for b, i in info.items()}
    base, opacity = style["edge"]["baseColor"], style["edge"]["baseOpacity"]
    _, gedges = A41.payload_arrays(drawn)
    out, seen = [], {}
    for e in gedges:
        d = e["data"]
        eid, src, tgt = d["id"], d.get("source"), d.get("target")
        kind = None
        if src in header and tgt in header:
            if (src, tgt) not in HEADER_EDGES:
                raise SystemExit(f"[49] rendered header edge {eid} is {src} -> {tgt}, which is "
                                 "not one of the route's two arrows as written")
            kind = "header"
        elif src in SUBJECTS and tgt in claimed:
            kind = "type"
        elif tgt in SUBJECTS and src in claimed:
            kind = "type"
        elif src in claimed and tgt in letters:
            if claimed[src] != tgt:
                raise SystemExit(f"[49] {eid} draws {src} -> {tgt}, but 26 settles that neuron on "
                                 f"{claimed[src]!r} — this figure draws the settlement ONLY "
                                 "(the user's 'exclusively'), so a second letter is not a faint "
                                 "edge here, it is a refusal")
            kind = "claimed"
        elif tgt in claimed and src in letters:            # vispath may flip the pair
            if claimed[tgt] != src:
                raise SystemExit(f"[49] {eid} draws {src} -> {tgt}, but 26 settles {tgt} on "
                                 f"{claimed[tgt]!r} — settlement-only figure")
            kind = "claimed"
        if kind is None:
            raise SystemExit(f"[49] rendered edge {eid} ({src} -> {tgt}) matches no relation this "
                             "figure draws — the payload is not the graph the list describes")
        out.append({"id": eid, "baseColor": base, "baseOpacity": opacity})
        seen[eid] = kind
    return out, seen


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dest-dir", default=str(DEST_DIR))
    ap.add_argument("--no-retire", action="store_true",
                    help="file the merged view without archiving earlier generations (this "
                         "view's own prior stamp; the two source bases are a no-op check)")
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dest_dir = Path(args.dest_dir)
    out_csv = dest_dir / CSV_NAME
    out_html, view_base = A41.versioned_name(dest_dir / HTML_NAME, args.stamp)
    style = A41.read_style_state(A41.STYLE_STATE, groups=("MCNS", "FAFB"))
    hues = style["hues"]
    # The header's ink is the style file's own LINE colour — the one hue in it no node group
    # uses — so the route cannot read as a third dataset (`46`'s rule; gate 12 below refuses if
    # that ever stops holding). The header's ARROWS keep the same base the data edges carry: the
    # route's identity rides on its grey role nodes, not on a second line colour.
    header_hex = "#%02x%02x%02x" % tuple(int(c) for c in
                                         re.findall(r"\d+", style["edge"]["baseColor"]))
    hues[HEADER_GROUP] = {"color": header_hex, "opacity": style["hues"]["MCNS"]["opacity"]}

    edges, smp, dbl_rows, dbl, info, letters, table, claims, dropped_pairs = read_merged()
    nodes = sorted(set(edges.source) | set(edges.target))
    header_set = set(HEADER_NODES)
    kinds = {s: "mcns_type" for s in SUBJECTS}
    kinds.update({b: "mcns_neuron" for b in info})
    kinds.update({l: "fafb_type" for l in letters})
    kinds.update(HEADER_KIND_OF)
    groups = {n: (HEADER_GROUP if k.startswith("header_") else A41.GROUP_OF_KIND[k])
              for n, k in kinds.items()}
    if set(kinds) != set(nodes):
        raise SystemExit(f"[49] {sorted(set(kinds) ^ set(nodes))} — every node needs a kind")
    weights = {int(w) for w in pd.to_numeric(edges.weight)}
    if weights != {1}:
        raise SystemExit(f"[49] weights {sorted(weights)}: link width is only schematic while "
                         "every weight is 1")

    # Gate 1: the merge is the union of the two filed lists MINUS exactly the four edges that are
    # not settlements. Each list is scoped by ITS OWN node set — a merged pair belongs to a source
    # iff both endpoints are that source's nodes — which is only a sound test while the two node
    # sets are disjoint, so that is gated first rather than assumed from the type names. The
    # subtraction is not free-hand either: the dropped pairs must be `47`'s own `claim:valid only`
    # set, so the figure cannot quietly drop a claim to look tidier.
    mine = {(r.source, r.target) for r in edges.itertuples()}
    valid_only = {(r["source"], r["target"]) for r in dbl.to_dict("records")
                  if str(r["edge info"]).startswith("claim:valid only")}
    if len(valid_only) != 4 or not valid_only:
        raise SystemExit(f"[49] 47's filed list yields {len(valid_only)} valid-only pairs, "
                         "expected its 4 — the set this figure drops must be measured, not typed")
    if not valid_only <= {(s, t) for (s, t) in
                          {(r.source, r.target) for r in dbl.itertuples()}}:
        raise SystemExit("[49] a dropped pair is not one of 47's edges at all")
    scopes = {
        "41": (EDGELIST_41,
               {SUBJECTS[0]} | set(smp["listed"]) | set(smp["settle"].values()),
               {(r.source, r.target) for r in smp["edges"].itertuples()}),
        "47": (A47.DEST_DIR / A47.CSV_NAME,
               {SUBJECTS[1]} | {r["bodyId"] for r in dbl_rows} | set(A47.LETTERS),
               {(r.source, r.target) for r in dbl.itertuples()} - valid_only),
    }
    overlap = sorted(scopes["41"][1] & scopes["47"][1])
    if overlap:
        raise SystemExit(f"[49] the two source node sets share {overlap}, so 'every merged edge is "
                         "one source's edge' would not be a decidable question here")
    for name, (path, scope, want) in scopes.items():
        got = {(s, t) for (s, t) in mine if s in scope and t in scope}
        if got != want:
            raise SystemExit(f"[49] against {name}'s filed list ({path.name}) the merge is not "
                             f"the stated union: only-in-merge {sorted(got - want)[:4]}, "
                             f"only-in-source {sorted(want - got)[:4]}")
    if sum(len(v[2]) for v in scopes.values()) + len(HEADER_EDGES) != len(mine):
        raise SystemExit(f"[49] the merged list holds {len(mine)} pairs against "
                         f"{sum(len(v[2]) for v in scopes.values())} data pairs in the two "
                         f"sources plus the {len(HEADER_EDGES)} header arrows")
    if len(mine) != len(edges):
        raise SystemExit(f"[49] the list has {len(edges)} rows but {len(mine)} distinct pairs — a "
                         "duplicate edge would paint twice and read as one")
    # The user's word is EXCLUSIVELY: one and only one letter edge per neuron, and it is the
    # settled one. Counted from the list, not from the layout.
    per_neuron = Counter(r.source for r in edges.itertuples() if r.target in letters)
    counts = {b: per_neuron.get(b, 0) for b in info}
    if any(v != 1 for v in counts.values()):
        raise SystemExit(f"[49] a neuron does not have exactly one letter edge: {counts}")
    drawn_letters = {(r.source, r.target) for r in edges.itertuples() if r.target in letters}
    wrong = {p for p in drawn_letters if info[p[0]]["settled"] != p[1]}
    if wrong:
        raise SystemExit(f"[49] these neuron->letter edges disagree with 26's settled_type: "
                         f"{sorted(wrong)}")
    census_by_letter = Counter(info[b]["settled"] for b in info)
    if dict(census_by_letter) != {"5th-LNv": 2, "LNd_CRY+_ITP+": 2,
                                  "s-CPDN3B": 3, "s-CPDN3D": 3}:
        raise SystemExit(f"[49] the settlement census is {dict(census_by_letter)}, not the "
                         "2 / 2 / 3 / 3 the table gives — the user's expectation is re-measured "
                         "here, not assumed")

    # gate 12 (list side): the header route is the sentence and nothing more — `46`'s shape. The
    # list OPENS with the two arrows in the order written, no role node touches a data row, both
    # ends of a header edge declare the HEADER group, the kinds cover exactly the three roles, and
    # neither the role names nor the header ink collide with a data label or hue (a node id IS the
    # painted label, so a collision would draw two things as one node). Whether each arrow stands
    # for a class the figure ACTUALLY draws is gated below, against the rendered payload.
    head_rows = list(edges.itertuples())[:len(HEADER_EDGES)]
    if [(r.source, r.target) for r in head_rows] != HEADER_EDGES:
        raise SystemExit(f"[49] the list does not open with the header route as written: "
                         f"{[(r.source, r.target) for r in head_rows]}")
    rest = list(edges.itertuples())[len(HEADER_EDGES):]
    stray = [(r.source, r.target) for r in rest
             if r.source in header_set or r.target in header_set]
    if stray:
        raise SystemExit(f"[49] the header's role nodes appear in {len(stray)} data row(s) "
                         f"{stray[:4]} — the route would then carry neuron facts, and nothing on "
                         "the page would tell a reader which arrows are legend and which are data")
    if ({r.source_group for r in head_rows} != {HEADER_GROUP}
            or {r.target_group for r in head_rows} != {HEADER_GROUP}):
        raise SystemExit("[49] a header edge is not declared in the HEADER group, so the viewer "
                         "would paint it in a dataset's colour")
    if {n for n, k in kinds.items() if k.startswith("header_")} != header_set:
        raise SystemExit("[49] the header kinds and the route's three names disagree")
    shared = header_set & ({s for s in SUBJECTS} | set(info) | set(letters))
    if shared:
        raise SystemExit(f"[49] a header role name is also a data label ({sorted(shared)}) — a "
                         "node id is the painted label, so the two would draw as ONE node")
    if header_hex.lower() in {h["color"].lower() for g, h in hues.items() if g != HEADER_GROUP}:
        raise SystemExit(f"[49] the header takes a colour a data group already uses "
                         f"({header_hex}) — the route would read as a third dataset")

    widths = A41.measure_label_px(nodes, style["globalStyles"]["fontSize"], tag="[49]",
                                  all_widths=True)
    header_widths = {k: widths[k] for k in HEADER_NODES}
    header_dx = math.ceil(max((header_widths[a] + header_widths[b]) / 2 + LABEL_AIR_PX
                              for a, b in zip(HEADER_NODES, HEADER_NODES[1:])) * 100) / 100
    print(f"[49] header route: {len(HEADER_NODES)} role nodes / {len(HEADER_EDGES)} arrows, "
          f"labels {header_widths} -> pitch {header_dx} px (widest adjacent pair plus "
          f"{LABEL_AIR_PX} px of air); ink {header_hex} = the style file's edge base "
          f"{style['edge']['baseColor']}, which no node group uses")
    pos, order, layout = merged_layout(letters, info, header_dx)
    if set(pos) != set(nodes):
        raise SystemExit(f"[49] the layout covers {sorted(set(pos) ^ set(nodes))}")
    hits = A46.overlap_report(pos, style["node"]["width"], style["node"]["height"] + 24)
    if hits:
        raise SystemExit(f"[49] these node boxes overlap and would read as one shape: {hits[:6]}")
    label_hits = label_clearance(pos, widths, LABEL_AIR_PX)
    if label_hits:
        raise SystemExit(f"[49] these same-band labels would paint over one another "
                         f"(nodes, gap px, needed px): {label_hits[:6]} — widen the pitch or drop "
                         "a label; the browser gate measures node BOXES, not text")
    zoom = solve_zoom(pos, style["node"]["width"], style["node"]["height"])

    # The asymmetry the merge makes VISIBLE, measured per population rather than counted once:
    # a neuron can be validly named by letters this figure does not draw at all (SMP227's, because
    # `41` draws the settlement only) or by a second letter it DOES draw faint (5thsLNv's, which is
    # `47`'s whole subject). One number for both would hide the difference the two sources disagree
    # What the figure does NOT draw, measured per neuron. After the settlement-only pass this is
    # UNIFORM across the two halves (that uniformity is what the user's 'exclusively' buys), and it
    # is the reading §9 forbids losing: eight of the ten neurons are validly named by more letters
    # than they are wired to, so the page must not be read as "the mapper named one type each".
    union_not_drawn = {b: [l for l in info[b]["union"] if l != info[b]["settled"]] for b in info
                       if len(info[b]["union"]) > 1}
    undrawn_relations = sum(len(v) for v in union_not_drawn.values())
    status_census = Counter(i["status"] for i in info.values())
    basis_census = Counter(i["basis"] for i in info.values())

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted(set(groups.values()))]
    want_colors = {n: hues[groups[n]]["color"].lower() for n in nodes}

    per_subject = {s: sum(1 for i in info.values() if i["type"] == s) for s in SUBJECTS}
    print(f"[49] merged: {len(nodes)} nodes / {len(edges)} edges over {len(info)} neurons ("
          + ", ".join(f"{s} {per_subject[s]}" for s in SUBJECTS) + ")")
    print(f"[49] letters in plate order {letters}; status {dict(status_census)}; "
          f"settlement basis {dict(basis_census)}; 26's claims re-measured {claims}")
    print(f"[49] row order: {' '.join(order)}")
    print(f"[49] settlement census per letter: {dict(census_by_letter)} — one edge per neuron, "
          f"none faint; {len(dropped_pairs)} of 47's edges dropped (its valid-only set): "
          f"{sorted(dropped_pairs)}")
    print(f"[49] neurons validly named by MORE letters than drawn: {len(union_not_drawn)} of "
          f"{len(info)} ({undrawn_relations} relations) {sorted(union_not_drawn)} — the union is in "
          "every hover, not on the page (§9)")
    print(f"[49] style: hues { {g: h['color'] + '@' + str(h['opacity']) for g, h in hues.items()} }, "
          f"edge base {style['edge']['baseColor']} @ {style['edge']['baseOpacity']} for every edge "
          f"(one line colour on the page; the header route is its grey role nodes); zoom {zoom}")

    work = WORK_ROOT / f"plot-network_{GRAPH_NAME}_{args.stamp}"
    record = be.new_record(RECORD_TOPIC)
    if args.dry_run:
        print(f"[49] would write {out_csv.relative_to(be.PROJECT)} ({len(edges)} edges, the first "
              f"{len(HEADER_EDGES)} the header route)")
        print(f"[49] would render -> {work.name}, bake ({len(nodes)} positions, {len(edges)} "
              f"edge styles) and file {out_html.name}")
        print(f"[49] would retire earlier generations (this view's own, then the two retired "
              f"sources' bases as a no-op check) with their backups "
              f"{'(SKIPPED by --no-retire)' if args.no_retire else ''}")
        print(f"[49] record -> {record.relative_to(be.PROJECT)}")
        return 0

    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[49] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a "
                         "filed export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[49] wrote {out_csv.relative_to(be.PROJECT)} ({len(edges)} edges, "
              f"sha256 {sha256(out_csv)[:12]})")
    else:
        print(f"[49] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[49]")
    got = A41.gate_payload(drawn, nodes, len(edges), want_colors, style, tag="[49]")
    estyles, eclass = edge_styles_for(drawn, info, letters, style, header_set)
    if len(estyles) != len(edges) or len(set(eclass)) != len(edges):
        raise SystemExit(f"[49] the rendered edges do not map one-to-one onto the list "
                         f"({len(estyles)} styles for {len(edges)} edges) — the endpoint keying is "
                         "not exhaustive")

    # gate 11: the DIRECTION, as painted — `46`'s gate 10, ported. Every other gate here is
    # direction-blind (payload, positions, fills, fit) and vispath is known to flip a pair, so the
    # arrow census is counted on the rendered payload by kind pair, refused if any class is drawn
    # BOTH ways, compared against the filed list's own census — and then compared ENDPOINT for
    # ENDPOINT, the strict form, because a kind census cannot see one header arrow swapped with
    # its own reverse.
    want_dirs = {("mcns_type", "mcns_neuron"): sum(1 for r in edges.itertuples()
                                                   if r.source in SUBJECTS),
                 ("mcns_neuron", "fafb_type"): sum(1 for r in edges.itertuples()
                                                   if r.source in info),
                 ("header_type", "header_neuron"): 1,
                 ("header_neuron", "header_settled"): 1}
    _, gedges = A41.payload_arrays(drawn)
    painted_dirs = Counter((kinds[e["data"]["source"]], kinds[e["data"]["target"]])
                           for e in gedges)
    both = {f"{a} <-> {b}": (n, painted_dirs.get((b, a), 0))
            for (a, b), n in painted_dirs.items() if painted_dirs.get((b, a), 0)}
    if both:
        raise SystemExit(f"[49] the renderer drew these edge classes in BOTH directions "
                         f"(forward, reversed): {both} — vispath flipped some pairs, so the "
                         "figure's arrows would contradict its own CSV")
    if dict(painted_dirs) != want_dirs:
        raise SystemExit(f"[49] the rendered directions are {dict(painted_dirs)}, expected "
                         f"{want_dirs}")
    listed_dirs = Counter((kinds[r.source], kinds[r.target]) for r in edges.itertuples())
    if listed_dirs != painted_dirs:
        raise SystemExit(f"[49] the filed list and the rendered payload disagree about direction "
                         f"(list {dict(listed_dirs)} vs drawn {dict(painted_dirs)})")
    pairs_listed = Counter(zip(edges.source, edges.target))
    pairs_drawn = Counter((e["data"]["source"], e["data"]["target"]) for e in gedges)
    if pairs_listed != pairs_drawn:
        moved = {f"{a} -> {b}": (pairs_listed.get((a, b), 0), pairs_drawn.get((a, b), 0))
                 for (a, b) in set(pairs_listed) | set(pairs_drawn)
                 if pairs_listed.get((a, b), 0) != pairs_drawn.get((a, b), 0)}
        raise SystemExit(f"[49] the rendered arrows are not the filed list's endpoint for "
                         f"endpoint (list, drawn): {sorted(moved.items())[:6]}")

    # gate 12 (payload side): each header arrow must stand for a class the figure ACTUALLY draws —
    # a legend may not point at ink the figure does not paint (`46`'s rule).
    legend = {}
    for a, b in HEADER_EDGES:
        hop = (HEADER_KIND_OF[a], HEADER_KIND_OF[b])
        if hop not in HEADER_HOP_OF:
            raise SystemExit(f"[49] the header arrow {a} -> {b} declares no data class it stands "
                             "for, so its count could not be gated")
        n_data = sum(painted_dirs.get(d, 0) for d in HEADER_HOP_OF[hop])
        if painted_dirs.get(hop, 0) != 1 or n_data == 0:
            raise SystemExit(f"[49] the header hop {hop} is drawn {painted_dirs.get(hop, 0)} "
                             f"time(s) and stands for {n_data} data edge(s) — the route must "
                             "carry exactly one arrow for a class the data rows draw")
        legend[f"{a} -> {b}"] = {"as_rendered_kind_pair": f"{hop[0]} -> {hop[1]}",
                                 "data_edges": n_data,
                                 "data_classes": [f"{x} -> {y}" for x, y in HEADER_HOP_OF[hop]]}
    print(f"[49] header route as rendered, each arrow against the class it names: "
          f"{ {k: v['data_edges'] for k, v in legend.items()} }; directions as rendered: "
          f"{ {f'{a} -> {b}': n for (a, b), n in sorted(painted_dirs.items())} }")

    A41.bake_view_state(drawn, nodes, pos, kinds, style, len(edges), zoom, GRAPH_NAME,
                        tag="[49]", groups=groups, edge_styles=estyles)

    superseded = []
    if not args.no_retire:
        for pop in POPULATIONS:
            superseded += A41.archive_prior_generations(dest_dir, pop["family_base"])
        # This run's own family: a re-render must not leave an older stamp of the same base live
        # beside the new one — `46`'s retention rule, which also moves the retiring generation's
        # `-layout-bak.json` with it, so no stale backup ever describes the new arrangement.
        superseded += A41.archive_prior_generations(dest_dir, view_base)

    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[49] the filed view does not match what the renderer drew")

    painted = {}
    measured = (A41.gate_view(out_html, pos, want_colors, hues, tag="[49]")
                if not args.no_browser_gate else None)
    if measured:
        for e in measured["edges"]:
            key = ("".join(str(e["color"]).split()), round(float(e["op"]), 2))
            painted[key] = painted.get(key, 0) + 1
        base_hex = "rgb(%s)" % ",".join(str(int(x)) for x in
                                        re.findall(r"\d+", style["edge"]["baseColor"]))
        bad = {k: v for k, v in painted.items() if k[0] != base_hex}
        if bad:
            raise SystemExit(f"[49] the viewer paints an edge in a colour the style file does not "
                             f"give ({bad}) — both classes must share the base colour")
        if len(painted) != 1 or sum(painted.values()) != 22:
            raise SystemExit(f"[49] expected ONE painted edge style over 22 edges (20 data edges "
                             f"plus the 2 header arrows, which are the figure's own ink — the "
                             f"route's identity rides on its role nodes), measured {painted}")
        cc = Counter(eclass.values())
        if dict(cc) != {"type": 10, "claimed": 10, "header": 2}:
            raise SystemExit(f"[49] the rendered edges are not 10 type + 10 claimed + 2 header: "
                             f"{dict(cc)}")

    manifest = {
        "script": "analysis/49_smp227_5thslnv_merged_network.py",
        "stamp": args.stamp,
        "subjects": list(SUBJECTS),
        "letters": letters,
        "basis": "the union of 41's SMP227 network and 47's double-claim network, reduced to what "
                 "26 settles: one row of ten neurons under two male-CNS types and over four FAFB "
                 "clock letters, on 41's three-band layout rule, ONE letter edge per neuron, with "
                 "a header route — `MCNS type -> MCNS bodyId -> settled FAFB type` — as the "
                 "list's first two rows and one row of role nodes above the type band (46's "
                 "gate-12 shape, the user's request of 2026-10-10). Nothing is re-derived into a "
                 "new claim — each half is read through its own source's gated reader, and the "
                 "only subtraction is 47's own valid-only set",
        "naming_unification": {
            "asked": "unify the file naming (the user, 2026-10-10) — the list and its view are "
                     "one deliverable pair and now share one stem",
            "list": {"was": "5thsLNv_LNd6_SMP227_validated_edgelist.csv",
                     "is": CSV_NAME,
                     "why": "the view side of the family files `<VOL>_validated_<subject>_…` "
                            "(48's type-level pair included), so the volume prefix moves onto "
                            "the list rather than a second convention onto the views; the "
                            "predecessor retired to "
                            "archive/2026-10-10_superseded/174812/data/clock_validated_expanded/, "
                            "bytes re-hashed against `git show HEAD:` before the move",
                     "predecessor_sha256": "48c7cee2a3de6645a1bffe10d1379844a841d508c1f34013ed0fd2"
                                           "c1689068e8"},
            "view": {"is": "MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html",
                     "why": "already the family's shape; only its stamp moves with this re-render, "
                            "which is why the run itself can retire the prior generation"},
            "sibling_renamed_same_day": {
                "list": {"was": "BANC_unmatched22_validated_edgelist.csv",
                         "is": "BANC_validated_unmatched22_edgelist.csv"},
                "view": "BANC_validated_unmatched22_network-20261009_111337.html (unchanged)",
                "why": "46's pair had the same defect mirrored — the list carried the volume "
                       "prefix but read `<subject>_validated`, the view read "
                       "`<vol>_validated_<subject>`; the view's shape is the family's, so the "
                       "list moved (bytes unchanged, 18d707609727…)"},
        },
        "header_route": {
            "asked": "add a header route like 46's BANC files (the user, 2026-10-10), answered in "
                     "46's proven shape: edge rows opening the list, role nodes in one row above "
                     "the type band, the route's ink the style file's line colour",
            "as_written_verbatim": "MCNS type -> MCNS bodyId -> settled FAFB type",
            "nodes": HEADER_NODES,
            "arrows": [f"{a} -> {b}" for a, b in HEADER_EDGES],
            "count_measured": {"role_nodes": len(HEADER_NODES), "arrows": len(HEADER_EDGES),
                               "csv_rows": len(HEADER_EDGES),
                               "why": "the sentence contains three names and TWO arrows, so the "
                                      "route is 3 nodes / 2 edges — writing a third arrow would "
                                      "have meant inventing a hop the route does not state"},
            "each_arrow_stands_for": legend,
            "why_settled_not_validated": "46's last role reads `validated FAFB type` because that "
                                         "curation's outcomes include non-clock names and "
                                         "fragments; every outcome on THIS page is the letter "
                                         "26's settled_type puts the neuron on, so the role name "
                                         "is `settled FAFB type` — each figure states its own "
                                         "basis, not a borrowed word",
            "weight": 1,
            "group": {"name": HEADER_GROUP, "color": header_hex,
                      "opacity": style["hues"]["MCNS"]["opacity"],
                      "reason": "the style file's own edge base — the only ink in it that no "
                                "node group uses — so the legend is not a third dataset; gate 12 "
                                "refuses if the two ever coincide"},
        },
        "inputs": {
            "edgelist_41": {"path": str(EDGELIST_41.relative_to(be.PROJECT)),
                            "sha256": sha256(EDGELIST_41),
                            "read_through": "41.read_rows()"},
            "edgelist_47": {"path": str((A47.DEST_DIR / A47.CSV_NAME).relative_to(be.PROJECT)),
                            "sha256": sha256(A47.DEST_DIR / A47.CSV_NAME),
                            "read_through": "47.read_rows() + 47.build_edges()"},
            "table_26": {"path": str(TABLE_26.relative_to(be.PROJECT)), "sha256": sha256(TABLE_26),
                         "claims_re_measured": claims},
            "roster_16": {"path": str(ROSTER_16.relative_to(be.PROJECT)),
                          "sha256": sha256(ROSTER_16)},
            "plate_row_order": {"path": str(PLATE_ORDER.relative_to(be.PROJECT)),
                                "sha256": sha256(PLATE_ORDER),
                                "role": "sequences the four letters along the shared row"},
        },
        "gates": {
            "union_minus_the_non_settlement_edges": {
                "edges_in_41s_list": 12, "edges_in_47s_list": 12,
                "dropped_as_not_settlements": sorted(dropped_pairs), "merged": len(edges),
                "rule": "the merge may only SUBTRACT 47's own `claim:valid only` rows, never a "
                        "claim — the dropped set is read out of 47's filed list, not typed here"},
            "one_letter_edge_per_neuron_and_it_is_the_settled_one": counts,
            "settlement_census_per_letter": dict(census_by_letter),
            "populations_disjoint": sorted(info),
            "settlement_re_derived_through_16": {b: info[b]["settled"] for b in sorted(info)},
            "settled_by_basis": {b: info[b]["basis"] for b in sorted(info)},
            "status_census": dict(status_census),
            "union_not_drawn": {
                "neurons_named_by_more_letters_than_they_are_wired_to": {
                    b: union_not_drawn[b] for b in sorted(union_not_drawn)},
                "relations": undrawn_relations,
                "uniform_across_both_halves": True,
                "why": "the settlement-only pass made the two halves agree with each other, which "
                       "is what the user's 'exclusively' buys — but eight of the ten neurons are "
                       "still validly named by more letters than this page draws, so the figure "
                       "must not be read as the mapper's whole answer. The union rides in every "
                       "hover and 47's own list and view stay filed as the figure that draws it "
                       "(§9)",
            },
            "letters_in_section_0": letters,
            "claims_still_204": claims,
            "weights": sorted(weights),
            "no_overlapping_node_boxes": True,
            "same_band_label_clearance": {"clear_px": LABEL_AIR_PX, "collisions": [],
                                          "widest": {k: widths[k] for k in sorted(
                                              widths, key=widths.get, reverse=True)[:4]}},
            "header_route_is_the_users_sentence": {
                "first_rows": [f"{r.source} -> {r.target}" for r in head_rows],
                "role_nodes": HEADER_NODES, "group": HEADER_GROUP, "ink": header_hex,
                "ink_from": "the style file's edgeStyles base, which no node group uses",
                "no_header_node_in_a_data_row": stray == [],
                "kinds": HEADER_KIND_OF,
                "pitch_px_measured_from": header_widths,
                "pitch_px": header_dx,
                "each_arrow_stands_for_drawn_data": legend},
            "arrows_endpoint_for_endpoint": {
                "rule": "the payload's (source,target) multiset equals the filed list's, so no "
                        "arrow — including a header one, whose kind census could not see a "
                        "swap — is drawn against its own CSV (46's gate 10, ported)",
                "directions_as_rendered": {f"{a} -> {b}": n
                                           for (a, b), n in sorted(painted_dirs.items())},
                "edges": len(edges)},
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"],
                           "unclaimed_edge_opacity": A47.UNCLAIMED_OPACITY},
        "edge_style_keying": "by the RENDERED edge's endpoints read back from the payload, not by "
                             "the edge-list row order (47's lesson; this figure needs it more, "
                             "because both halves of the row carry different classes)",
        "authored_layout": {
            "rule": "41's three bands kept as a RULE over the merged population: the ten neurons on "
                    "one row at 90 px pitch ordered by (their letter in plate order, bodyId), each "
                    "type centred over its own neurons, each letter at the mean x of the neurons it "
                    "claims. SMP227's six keep their order and pitch and only shift, which is what "
                    "'keep the current SMP227 layout' asks for. The header route is ONE row "
                    f"{HEADER_DY} px above the topmost band (46's measured value, imported), "
                    "centred on the data nodes' own x span and spaced by its own measured pitch — "
                    "the widest adjacent pair of its three labels plus air — because its labels "
                    "are not on the row's uniform grid",
            "gap_x_px": GAP_X, "band_y_px": BAND_Y, "reference_canvas": REF_CANVAS,
            "reference_margin_px": REF_MARGIN, "zoom_floor": ZOOM_FLOOR,
            "header_label_px": {k: round(v, 1) for k, v in header_widths.items()},
            "header_pitch_px": header_dx,
            "header_row": layout["header_row"],
            "row_order": order, "letters_left_to_right": letters, "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges), "kinds": kinds, "groups": groups,
                  "edge_classes": eclass,
                  "directions_as_rendered": {f"{a} -> {b}": n
                                             for (a, b), n in sorted(painted_dirs.items())},
                  "node_census": {"mcns_types": len(SUBJECTS), "neurons": len(info),
                                  "fafb_letters": len(letters),
                                  "header_role_nodes": len(HEADER_NODES),
                                  "header_arrows": len(HEADER_EDGES)},
                  "neuron_census": {s: sum(1 for i in info.values() if i["type"] == s)
                                    for s in SUBJECTS},
                  "rendered_payload": {n: {"group": d.get("group"), "color": d.get("color"),
                                           "shape": d.get("shape")}
                                       for n, d in sorted(got.items())}},
        "browser_gate": ({"ran": True, "zoom": measured["view"]["zoom"],
                          "canvas": [measured["view"]["w"], measured["view"]["h"]],
                          "graph_box_model_px": measured["box"],
                          "graph_box_rendered_px": measured["rbox"],
                          "fit_ran": measured["fitted"],
                          "fills": sorted({(n["bg"], n["op"]) for n in measured["nodes"]}),
                          "shapes": sorted({n["shape"] for n in measured["nodes"]}),
                          "sizes": sorted({(n["w"], n["h"]) for n in measured["nodes"]}),
                          "edge_styles_painted": [{"color": c, "opacity": o, "edges": n}
                                                  for (c, o), n in sorted(painted.items())],
                          "painted_png_bytes": measured["screenshot_bytes"],
                          "max_position_drift_px": 0.5}
                         if measured else {"ran": False}),
        "outputs": {
            "edge_list": {"path": str(out_csv.relative_to(be.PROJECT)),
                          "bytes": out_csv.stat().st_size, "sha256": sha256(out_csv),
                          "edges": len(edges), "nodes": len(nodes)},
            "view": {"path": str(out_html.relative_to(be.PROJECT)),
                     "bytes": out_html.stat().st_size, "sha256": sha256(out_html),
                     "working_render": str(drawn.relative_to(be.PROJECT))},
        },
        "retired_generations": superseded,
        "source_edge_lists": "both stay live: 45's smp227/double deck blocks and 48's cross-checks "
                             "read them through 41.read_rows()/47.read_rows(), and neither reads a "
                             "view — measured before the retirement, not assumed",
        "caveats": [
            "the first two CSV rows and the top row of nodes are the HEADER ROUTE, not evidence: "
            "they state what the bands mean, they name roles rather than neurons, and they are "
            "painted in the style file's LINE ink so no reader can take them for a third dataset. "
            "The sentence contains three names and two arrows, so the route is 3 nodes / 2 edges / "
            "2 CSV rows — a third arrow would be an invented hop",
            "THIS FIGURE DRAWS THE SETTLEMENT ONLY, for both populations: each of the ten neurons "
            "is wired to exactly the one letter 26's settled_type gives it, so 5thsLNv_LNd6 reads "
            "as 2 -> 5th-LNv and 2 -> LNd_CRY+_ITP+ and nothing else (the user's instruction of "
            "2026-10-09). That makes the two halves symmetric, but it is NOT the mapper's whole "
            "answer: eight of the ten are validly named by more letters than they are wired to "
            "(124307/42274/94735 also s-CPDN3C, 105297 by B;C;D, and all four 5thsLNv_LNd6 neurons "
            "by both their letters), s-CPDN3C is not even a node here, and 47 remains the figure "
            "that draws the union. Every neuron's whole union rides in its hover and the dropped "
            "pairs are listed in the manifest (§9)",
            "the 10 neurons are 9 claimed + 1 pooled (105297): the figure is not a mapping reach, "
            "and 26's claim count stays 204",
            "every weight is 1, so link width is schematic and no flow quantity may be read off "
            "(48 is the family's weighted figure)",
            "colour is dataset side (MCNS blue / FAFB orange) as in 41/42/46/47, with the header "
            "route in the style file's line grey; every edge — data and header arrows alike — is "
            "the style file's single base colour at its own opacity, so there is no second line "
            "ink on this page to explain",
            "the merged list keeps 47's eight-column shape (the header rows included), because the "
            "columns are where each neuron's status, settlement basis and whole all-valid union "
            "live — 41's three-column curated shape could not carry them",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[49] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size / 1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    if superseded:
        print(f"[49] retired {len(superseded)} file(s) (earlier generations of the merged view, "
              f"each with its backup) -> archive/")
    print(f"[49] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[49] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
