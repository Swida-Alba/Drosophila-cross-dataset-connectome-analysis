#!/usr/bin/env python
"""46 — the 22 curated `unmatched` BANC neurons as an edge list and a Net-Viz network.

Question
    `22` draws these 22 neurons as skeletons (the deck's portraits), and `16` publishes their
    dispositions as a tenth column, but nothing yet states the CURATION itself as a graph: which
    BANC cell the volume itself calls each neuron, and what the revalidation left it settled on.
    `42` does exactly that for the male-CNS side (26 `route_added` neurons drawn from
    `settled_type` alone, no rival frame). This run is its BANC mirror: the 22 coded rows of
    `user_data/tmvev_banc_unmatched_annotations.csv` as
    `mapped FAFB type <- native type <- bodyId -> outcome` (the directions the user set on
    2026-10-09: the NEURON is the subject and its arrows run outward — to its own name, to the FAFB
    letter whose flow claimed that name, and to what became of it), where
      * the LEFT column is the FAFB clock type whose flow claims the neuron — `16`'s
        `fafb_mapped_type`, gated to that pair's `claimed_body_ids` in `15` (the CLAIM basis, not
        the pool) — aggregated to one edge per (BANC native type, FAFB type) PAIR, because that
        pair is what the mapping itself publishes: measured here, all 22 neurons' rows in `15`
        carry a `target_type` equal to the volume's own native `type` for that neuron, so the
        upstream edge restates the mapper's claim rather than inferring a target from the label;
      * the middle is the neuron and what BANC itself calls it — the arrow leaves the neuron and
        points at its name, one column to the left;
      * the right-hand node is the outcome the curation left, and the only arrow that still runs
        rightward from the neuron:
        - the FAFB clock letter the curator verified BY EYE when they rejected the mapper's
          (token `retyped_clock`, 6 neurons) — the settled reading, as `42` draws it; the letter
          the mapper claimed and was rejected now sits in the SAME figure one column to the left,
          so a rejected claim and a verified settlement are visibly two different letters;
        - the name the curator gave a NON-CLOCK cell, tagged `(non-clock)` (4 neurons);
        - `unknown (non-clock)` when they named nothing clock-like (2);
        - `DN3 fragments` when the trace is not one cell at all (10) — the word `DN3` is BANC's own
          `Sub Class` for every one of the ten, re-read from the volume's index and gated there (the
          user's rename of 2026-10-09), while the DISPOSITION stays `unmatched_fragments`.
    So one figure carries the mapping's claim, the three failure modes AND the one success mode,
    told apart by colour, because a single-hue "mapped type" column would draw a retype (kept in
    the published table) and an exclusion (removed from it) as the same kind of statement.

    The HEADER ROUTE (the user, 2026-10-09): `mapped FAFB type <- BANC type <- BANC bodyId ->
    validated FAFB type`, written as edge rows in the list and as nodes in the view rather than as a
    comment line or the page title, and placed minimally because they are re-laying it out by hand.
    Four role nodes joined by the three arrows the sentence contains — the route is this figure's own
    spine, so each hop names a class of edges gate 10 counts, and gate 12 refuses a hop standing for
    no ink. It takes the style file's LINE colour so the legend cannot read as a fifth dataset.

    Why the upstream labels carry the `(mapped)` suffix: vispath paints a node's ID as its label
    (`custom_labels` is an EDGE feature, measured in `vispath.py`), so two layers sharing a string
    draw as ONE node. Measured on this population the eight claimed letters collide with BANC's own
    native `DN1pA` (neuron `720575941442027983`, which the curator retyped to `DN2`) and with three
    settled letters (`DN1pC`, `s-CPDN3A`, `s-CPDN3D`), and gate 8 already refuses a shared label —
    so the layers get distinct names (the user's choice, 2026-10-08). The suffix costs no geometry:
    `s-CPDN3A (mapped)` measures 75.6 px against the 18-digit bodyId's 80.1 px, which stays the
    widest label, so `GAP_X`/`SIDE_DX` keep their values and only the fourth column is new.

Inputs (all read, none written by this script)
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv`  `16`'s published 213-row roster —
        the 22 are exactly its rows with a non-empty `match_annotation`, and it supplies the native
        `type`, the `fafb_mapped_type` the curator rejected, and the token.
    `data/clock_mapped/fafb_clock_to_banc_v888.csv`  `15`'s published 42 pair-table — the ONLY
        basis for the upstream layer: each neuron's claimed letter must appear in that pair's
        `claimed_body_ids`, and the pair's own `target_type` must be the native type the edge
        points at (both measured true for all 22; §9's claim-vs-pool distinction applies here,
        since `16`'s column is the adoption ∪ all-valid union and this figure draws claims).
    `user_data/tmvev_banc_unmatched_annotations.csv`  the curator's letters and words, including
        `human_verified_type` (a §0 letter for a retype, `NAME (non-clock)` for an exclusion, empty
        for a fragment row and for the two unnamed exclusions).
    `records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json`  `27`'s certified
        split: `removed_rows` (16) and `retained_retyped_rows` (6).
    `records/2026-10-05_native-and-mapper-clock-tables/run_manifest.json`  `16`'s manifest, whose
        `human_verified_nonclock_names` is the only published home of the four non-clock names.
    `data/clock_validated_expanded/BANC_validated_198.csv`  `35`'s published table — the six
        retyped neurons must still be there, settling on the letter this figure draws.
    `neuron_indexes/banc_v888/neuron_index.parquet`  the volume's own `type`, cross-checked against
        `16`'s column.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source (BANC and
        FAFB hues + geometry + edge base), and `analysis/22_...py`'s `GROUP_HUE` for the two
        failure hues — every colour is imported from a file that already publishes it.

Outputs (the folder `41`/`42` file into, so the family reads as one set)
    `data/clock_validated_expanded/BANC_validated_unmatched22_edgelist.csv`
        (renamed 2026-10-10 so the list and its view share the stem
        `BANC_validated_unmatched22`; the bytes did not move)
        62 edges / 60 nodes = the header route's 4 role nodes on 3 arrows, then 8 mapped FAFB types +
        15 native types + 22 neurons + 11 outcome nodes; the 15 upstream edges are (FAFB type, native
        type) PAIRS with their witness bodyIds in `edge info`, the 44 lower edges are the 22 neurons'
        two sides. The header is the file's FIRST three rows, in the order the sentence reads
    `data/clock_validated_expanded/BANC_validated_unmatched22_network-<stamp>.html` (offline)
    `data/raw/network_scenes/plot-network_banc-unmatched22_<stamp>/`  the working render (ignored)
    `records/<date>_<producer>-banc-unmatched22-network/{run_manifest.json, record.md,
        provenance.json}`

Backend — shared with `41`/`42`/`43`, never copied
    `analysis/41_smp227_validated_network.py` supplies `read_style_state` (now able to ask the state
    for the BANC group too), `render_network`, `gate_payload`, `bake_view_state`, `gate_view`,
    `versioned_name` and `archive_prior_generations`. The state's `groups` map is passed explicitly
    here, because this figure has five groups, not the two dataset sides.

Gates (each refuses rather than drawing something plausible)
    1. the 22 are set-equal across THREE sources: `16`'s roster rows carrying a token, the curated
       file's coded rows, and `27`'s manifest (removed 16 + retained retyped 6);
    2. the token is re-derived, not read: `16.token_for(code, human_verified_type)` must equal the
       roster's `match_annotation` on all 22 (AGENTS §9: a consumer that reads the letter map is a
       bug), and the census must equal `16`'s own published `dispositions_by_token`;
    3. every one of the 22 is a `claimed` roster row — the miss is inside the claim set, which is
       what makes this figure about the mapping rather than about the pool;
    4. a retype settles on a §0 type: the letter is re-derived from `flywire_FAFB_v783`, equals
       `27`'s `human_verified_type` AND `settled_type_in_this_table`, and the row is STILL in `35`'s
       published table with `settled_type` equal to it — the figure may not draw a neuron as kept if
       the table removed it;
    5. an exclusion is removed: all 16 excluded/fragment rows are ABSENT from `35`'s table, and the
       four non-clock names equal `16`'s manifest names plus the `(non-clock)` tag, verbatim against
       the curated file;
    6. a fragment names nothing and IS a DN3 fragment: `human_verified_type` is empty on all 10 `f`
       rows, each carries `Sub Class == DN3` in `16`'s roster, and the roster's `Sub Class` equals
       BANC's OWN index column for all 22 rows — the witness for the node's name is the volume, not
       this script's reading of a CSV;
    7. the native type agrees between `16`'s column and the BANC index for all 22;
    8. no node label means two things: the native-type set, the outcome set, the mapped-FAFB set and
       the four header roles are pairwise disjoint (measured here, not assumed — BANC and FAFB both
       carry `DN1p*` names, and the RAW claimed letters do collide with a native type and with three
       settled letters, which is what the `(mapped)` suffix exists to prevent), and every weight is 1;
    9. the upstream layer is the mapping's own claim: every (BANC native type, FAFB type) edge
       drawn is a row of `15` whose `claimed_body_ids` contains each witness neuron, whose
       `target_type` is that native type, and whose letter is in §0 — and no native type is drawn
       under two different letters, which is what makes one edge per pair loss-free (measured:
       15 natives → 15 distinct pairs, so the native→letter map is a function on this population);
   10. the ARROWS, counted in the rendered payload by kind pair: 15 native→mapped-FAFB, 22
       neuron→native and 22 neuron→outcome (6 letter / 6 non-clock / 10 DN3-fragment), plus the
       header's three, each equal to the filed list's own multiset — AND endpoint for endpoint, which
       is the strict form: a kind census cannot see one header arrow swapped with its own reverse.
       This is the only gate in the family that can see a direction — payload, colours, positions and
       the fit are all direction-blind — and `47` measured that vispath does not preserve endpoint
       order, so a reversal the renderer quietly undid would otherwise ship a figure whose arrows
       contradict its CSV (the endpoint equality was first measured over all 59 data edges of the
       filed `-20261009_021500` view before it was written as a gate);
   11. the rendered payload and the browser view, both imported from `41`;
   12. the header route is the sentence and nothing more: the list OPENS with the three arrows in the
       order written, no header role appears in a data row, all four sit in one group whose ink is the
       style file's edge base and matches no data hue, each role node gets a kind, the row's pitch is
       solved from the four labels measured in Chrome (they differ by 32 px among themselves, so a
       pitch taken from `GAP_X` would be the wrong question), and every arrow stands for a class of
       data edges that is actually drawn — a legend may not point at ink the figure does not paint.

Usage
    python analysis/46_banc_unmatched22_network.py [--stamp NAME] [--dest-dir PATH]
        [--no-browser-gate] [--dry-run]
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

ROSTER = be.PROJECT / "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
PAIRED_15 = be.PROJECT / "data/clock_mapped/fafb_clock_to_banc_v888.csv"
CURATED = be.PROJECT / "user_data/tmvev_banc_unmatched_annotations.csv"
MANIFEST_27 = be.RECORDS / "2026-10-05_type_mapper-banc-validated-197/run_manifest.json"
MANIFEST_16 = be.RECORDS / "2026-10-05_native-and-mapper-clock-tables/run_manifest.json"
VALIDATED_35 = be.PROJECT / "data/clock_validated_expanded/BANC_validated_198.csv"
DATASET = "banc_v888"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "BANC_validated_unmatched22_edgelist.csv"
HTML_NAME = "BANC_validated_unmatched22_network.html"
WORK_ROOT = be.RAW / "network_scenes"
GRAPH_NAME = "banc-unmatched22"

#: The HEADER ROUTE the user asked for on 2026-10-09 — `mapped FAFB type <- BANC type <- BANC bodyId
#: -> validated FAFB type` — written as EDGE ROWS in the list and as nodes in the view, in their
#: words, rather than as a `#` comment line (which `pd.read_csv` would have to be told to skip) or as
#: the page title (which vispath only paints in the browser tab). Four role nodes and the three
#: arrows the sentence contains, and that is the whole of the point: the route IS this figure's spine,
#: so each of its three hops names a class of edges gate 10 already counts by kind pair, and the
#: header is a reading of the data that the same gate proves instead of prose sitting beside it.
#: Gate 12 refuses a header hop whose data class is empty — a legend may not point at ink the figure
#: does not draw.
HEADER_GROUP = "HEADER"
HEADER_NODES = ["mapped FAFB type", "BANC type", "BANC bodyId", "validated FAFB type"]
HEADER_KIND_OF = {"mapped FAFB type": "header_mapped", "BANC type": "header_native",
                  "BANC bodyId": "header_neuron", "validated FAFB type": "header_validated"}
#: The route's three arrows, left to right in the order the user wrote them, so the row reads the
#: same way the sentence does: `<-` and `<-` run leftward across the page, `->` runs rightward.
HEADER_EDGES = [("BANC type", "mapped FAFB type"),
                ("BANC bodyId", "BANC type"),
                ("BANC bodyId", "validated FAFB type")]
#: Which of the neurons' own edge classes each hop stands for, as rendered kind pairs. The third hop
#: is a UNION of three: the user's words name the outcome `validated FAFB type`, and only 6 of the
#: 22 outcomes are in fact a §0 letter — the other 16 are a named non-clock cell or `fragments`, so
#: the hover says what the label does not, and the colour legend carries the split.
HEADER_HOP_OF = {("header_native", "header_mapped"): (("banc_native", "fafb_mapped"),),
                 ("header_neuron", "header_native"): (("banc_neuron", "banc_native"),),
                 ("header_neuron", "header_validated"): (("banc_neuron", "fafb_letter"),
                                                         ("banc_neuron", "nonclock"),
                                                         ("banc_neuron", "fragments"))}
#: The header row is furniture above the four columns, so it gets the style file's own LINE ink —
#: the `edgeStyles` base, which no node group uses — at the same opacity every other node is painted
#: with. Nothing about it is typed: the hue is read out of the state file, and gate 12 refuses if the
#: two ever coincide, because a header that shares a dataset's colour is a fourth dataset claim.
HEADER_DY = 130

#: The five groups. `BANC` / `FAFB` come from the exported view state's own `groupDefaults` (which
#: carry exactly `04.BRAIN_MESH_HEX`'s dataset hues); the two failure hues come from `22`, so the
#: network and the deck's portrait pages colour a fragment and an exclusion the same way; `HEADER`
#: is the route's own group and takes the state file's line ink (see `HEADER_GROUP` above).
GROUP_OF_KIND = {"banc_native": "BANC", "banc_neuron": "BANC", "fafb_letter": "FAFB",
                 "fafb_mapped": "FAFB", "fragments": "FRAGMENTS", "nonclock": "NON_CLOCK",
                 "header_mapped": HEADER_GROUP, "header_native": HEADER_GROUP,
                 "header_neuron": HEADER_GROUP, "header_validated": HEADER_GROUP}
NONCLOCK_SUFFIX = " (non-clock)"
#: The upstream FAFB layer's label suffix. A node's ID is what the viewer paints, so the mapped
#: letters must not share a string with either (a) BANC's own native `DN1pA`, which the mapper also
#: claims, or (b) the settled letters on the right (`DN1pC`, `s-CPDN3A`, `s-CPDN3D` are both claimed
#: by one neuron and verified for another). Gate 8 proves the label layers disjoint — the three type
#: sets and the header's four roles, pairwise.
MAPPED_SUFFIX = " (mapped)"
#: The fragment outcome node's name, and why the word `DN3` is in it. The user renamed it on
#: 2026-10-09, and the rename is a CLAIM about ten neurons, so it is gated rather than typed: every
#: `unmatched_fragments` row must carry `Sub Class == DN3` in BANC's OWN index, not merely in `16`'s
#: copy of it (measured: all 10 do — `CB1791` x3, `CB2438`, `CB3508`, `CB3764` x2, `CB3765`, `CB2901`,
#: `CB2989`; 7 of them also carry `Class == circadian_neuron` and 3 name only an accession). So the
#: node says what the volume says about those traces: they are DN3's fragments. The DISPOSITION stays
#: `unmatched_fragments` everywhere — the token, the `22` hue and `16`'s census are vocabulary, and a
#: figure that renamed a disposition would stop agreeing with the table that publishes it.
FRAGMENTS_LABEL = "DN3 fragments"
FRAGMENTS_SUB_CLASS = "DN3"
UNKNOWN_LABEL = f"unknown{NONCLOCK_SUFFIX}"

#: The authored arrangement: four columns — the mapped FAFB types, the BANC native types, three
#: disposition bands of neurons, and the outcome nodes. The two left columns are one `SIDE_DX`
#: apart, because the claim edge between a FAFB letter and the BANC type it claims is the thing
#: this layer exists to show.
#:
#: GAP_X is NOT a taste number: an 18-digit FAFB/BANC bodyId is the widest label in the figure, and
#: at the imported `fontSize` of 8 px it measures ~80 px in the same engine the view runs in
#: (`measure_label_px`, below). At the 70 px gap `42` uses, those labels touch — the browser gate
#: cannot see it, because it measures node BOXES, not the text the viewer paints inside them
#: (AGENTS §7's "a size check cannot see a position error", one level further along). The gap is
#: therefore gated to the measured label width plus air, and the `(mapped)` suffix is gated with it:
#: 75.6 px against the bodyId's 80.1 px, so adding the layer costs no gap, only one more `SIDE_DX`.
GAP_X = 104
MAX_PER_ROW = 5
SUBROW_Y = 70
BAND_Y = 220
SIDE_DX = 250
PITCH = 44
LABEL_AIR_PX = 14
REF_CANVAS = (1320, 822)
REF_MARGIN = 60
ZOOM_FLOOR = 0.6





def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_41():
    """Import `41` — the render-and-gate path is shared, not copied (§1, §4)."""
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_mod(stem, filename):
    spec = importlib.util.spec_from_file_location(stem, be.ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()
A16 = load_mod("p16", "16_native_and_mapper_tables.py")
A22 = load_mod("scene22", "22_tmvev_unmatched_annotation_scene.py")


def read_rows() -> tuple:
    """The 22 curated rows, gated four ways before a single node is drawn."""
    roster = pd.read_csv(ROSTER, dtype=str, keep_default_na=False)
    hand = pd.read_csv(CURATED, dtype=str, keep_default_na=False)
    man27 = json.loads(MANIFEST_27.read_text(encoding="utf-8"))
    man16 = json.loads(MANIFEST_16.read_text(encoding="utf-8"))
    table35 = pd.read_csv(VALIDATED_35, dtype=str, keep_default_na=False)

    coded = hand[hand.unmatched_annotation != ""]
    if hand.target_bodyId.nunique() != len(hand):
        dup = [b for b, n in Counter(hand.target_bodyId).items() if n > 1]
        raise SystemExit(f"[46] {dup[:3]} are annotated on more than one branch — the graph would "
                         "draw one neuron twice under two outcomes (`22` refuses the same way)")
    from_roster = roster[roster.match_annotation != ""]
    if set(coded.target_bodyId) != set(from_roster.bodyId):
        raise SystemExit(f"[46] the curated file and `16`'s roster disagree on which rows carry a "
                         f"disposition: {sorted(set(coded.target_bodyId) ^ set(from_roster.bodyId))}")
    removed = {r["bodyId"] for r in man27["removed_rows"]}
    retyped = {r["bodyId"] for r in man27["retained_retyped_rows"]}
    ids = set(from_roster.bodyId)
    if ids != removed | retyped or removed & retyped:
        raise SystemExit(f"[46] `27` certifies {len(removed)} removals + {len(retyped)} retypes = "
                         f"{len(removed | retyped)} of {len(ids)} — the figure would be citing a "
                         "different curation than the one the table was built from")
    if len(ids) != 22:
        raise SystemExit(f"[46] {len(ids)} coded rows, not the 22 the curator's final pass left")

    r16 = from_roster.set_index("bodyId")
    h = coded.set_index("target_bodyId")
    nonclock_names = man16["census"]["BANC"]["human_verified_nonclock_names"]
    # `16` keeps the disposition census inside its `mapper_status` block — the key path is read
    # from the file, never remembered: `dispositions_by_token` is not a top-level census key.
    tokens_pub = man16["census"]["BANC"]["mapper_status"]["dispositions_by_token"]

    rows = []
    for b in sorted(ids):
        rr, hh = r16.loc[b], h.loc[b]
        code, verified = hh["unmatched_annotation"], hh["human_verified_type"]
        token = A16.token_for(code, verified)
        if token != rr["match_annotation"]:
            raise SystemExit(f"[46] {b}: `16.token_for({code!r},{verified!r})` = {token!r} but the "
                             f"published roster says {rr['match_annotation']!r}")
        if b in retyped and b in removed:
            raise SystemExit(f"[46] {b} is in both of 27's lists")
        row = {"bodyId": b, "native": rr["type"], "Class": rr["Class"], "Sub Class": rr["Sub Class"],
               "mapper_claimed": rr["fafb_mapped_type"], "code": code, "token": token,
               "verified": verified, "kept": b in retyped,
               "side": hh["banc_soma_side"], "cable": hh["cable_length_nm_banc_index"]}
        if token == "retyped_clock":
            if verified != rr["custom_annotation"]:
                raise SystemExit(f"[46] {b}: the curated letter {verified!r} is not the roster's "
                                 f"custom_annotation {rr['custom_annotation']!r}")
            src27 = next(x for x in man27["retained_retyped_rows"] if x["bodyId"] == b)
            if verified != src27["human_verified_type"]:
                raise SystemExit(f"[46] {b}: `27` retained it on {src27['human_verified_type']!r}")
            if row["mapper_claimed"] != src27["mapper_type_rejected"]:
                raise SystemExit(f"[46] {b}: the rejected letter differs between the roster "
                                 f"({row['mapper_claimed']!r}) and `27` "
                                 f"({src27['mapper_type_rejected']!r})")
            row["outcome"] = verified
            row["kind"] = "fafb_letter"
            row["basis"] = "curator verified by eye"
        elif token == "unmatched_fragments":
            if verified:
                raise SystemExit(f"[46] {b}: a fragment row names {verified!r} — the fragment "
                                 "verdict settles nothing")
            if rr["Sub Class"] != FRAGMENTS_SUB_CLASS:
                raise SystemExit(f"[46] {b}: the outcome node is named {FRAGMENTS_LABEL!r}, but "
                                 f"`16`'s roster puts it in Sub Class {rr['Sub Class']!r} — the name "
                                 "would claim a DN3 fragment the annotation does not support")
            row["outcome"], row["kind"] = FRAGMENTS_LABEL, "fragments"
            row["basis"] = (f"trace is fragments, not a cell; BANC's own Sub Class:"
                            f"{rr['Sub Class']}")
        elif token == "unmatched_excluded":
            if verified:
                bare = verified.removesuffix(NONCLOCK_SUFFIX)
                if bare != nonclock_names.get(b):
                    raise SystemExit(f"[46] {b}: `16` published {nonclock_names.get(b)!r} as the "
                                     f"non-clock name, the curated file says {verified!r}")
                row["outcome"] = f"{bare}{NONCLOCK_SUFFIX}"
            else:
                row["outcome"] = UNKNOWN_LABEL
            row["kind"] = "nonclock"
            row["basis"] = ("named a non-clock cell by eye" if verified
                            else "nothing clock-like named")
        else:
            raise SystemExit(f"[46] {b}: token {token!r} has no node vocabulary in this figure")
        if b in removed and row["kind"] == "fafb_letter":
            raise SystemExit(f"[46] {b} is both removed and retyped in `27`'s manifest")
        rows.append(row)

    census = Counter(r["token"] for r in rows)
    if dict(census) != tokens_pub:
        raise SystemExit(f"[46] token census {dict(census)} is not `16`'s published "
                         f"{tokens_pub} — the figure would restate a retired curation")

    # The published table is the last word on kept vs removed.
    in35 = set(table35.bodyId)
    kept = {r["bodyId"] for r in rows if r["kind"] == "fafb_letter"}
    gone = ids - kept
    missing = sorted(kept - in35)
    if missing:
        raise SystemExit(f"[46] {missing} are drawn as settled but `35`'s table does not hold them")
    leaked = sorted(gone & in35)
    if leaked:
        raise SystemExit(f"[46] {leaked} are drawn as a failure yet `35` still publishes them")
    t35 = table35.set_index("bodyId")
    off = {r["bodyId"]: (r["outcome"], t35.loc[r["bodyId"], "settled_type"])
           for r in rows if r["kind"] == "fafb_letter"
           and t35.loc[r["bodyId"], "settled_type"] != r["outcome"]}
    if off:
        raise SystemExit(f"[46] the figure settles elsewhere than the published table: {off}")

    if (from_roster.mapper_status != "claimed").any():
        bad = from_roster[from_roster.mapper_status != "claimed"][["bodyId", "mapper_status"]]
        raise SystemExit(f"[46] these disposition rows are not inside the claim set:\n{bad}")

    idx = pd.read_parquet(be.NEURON_INDEXES / DATASET / "neuron_index.parquet",
                          columns=["bodyId", "type", "Sub Class"])
    idx["bodyId"] = idx["bodyId"].astype(str)
    k = idx.set_index("bodyId")
    wrong_native = {r["bodyId"]: (r["native"], str(k.at[r["bodyId"], "type"]))
                    for r in rows if r["bodyId"] in k.index and str(k.at[r["bodyId"], "type"]) != r["native"]}
    absent = [r["bodyId"] for r in rows if r["bodyId"] not in k.index]
    if absent:
        raise SystemExit(f"[46] {absent[:3]} are not in the {DATASET} index")
    if wrong_native:
        raise SystemExit(f"[46] `16`'s native type and the volume's own index disagree: "
                         f"{wrong_native}")
    # `DN3 fragments` is a statement about the neurons, so its witness is the volume's OWN column,
    # not `16`'s copy of it — and it is checked over all 22 rows, because a one-sided check (only the
    # fragment rows) could not see a roster whose `Sub Class` had drifted empty.
    wrong_sub = {r["bodyId"]: (r["Sub Class"], str(k.at[r["bodyId"], "Sub Class"]))
                 for r in rows if r["bodyId"] in k.index
                 and str(k.at[r["bodyId"], "Sub Class"]) != r["Sub Class"]}
    if wrong_sub:
        raise SystemExit(f"[46] `16`'s Sub Class and the volume's own index disagree: {wrong_sub}")
    dn3 = sorted(r["bodyId"] for r in rows if r["Sub Class"] == FRAGMENTS_SUB_CLASS)
    frags = sorted(r["bodyId"] for r in rows if r["kind"] == "fragments")
    if not set(frags) <= set(dn3):
        raise SystemExit(f"[46] {sorted(set(frags) - set(dn3))} are drawn as {FRAGMENTS_LABEL!r} "
                         f"without {FRAGMENTS_SUB_CLASS} in the index")
    return rows, roster, census


def mapped_pair_edges(rows: list[dict]) -> list[dict]:
    """The upstream FAFB layer: one (BANC native type -> claimed letter) pair, with its witnesses.

    Aggregating by PAIR rather than by neuron is what the measurement licenses: 15 native types
    give 15 distinct (letter, native) pairs on this population, so no native type is ever drawn
    under two letters and a pair edge hides nothing. The witness bodyIds ride in the edge's own
    `edge info`, and `15` is re-read here so the edge is the mapper's published claim, not an
    inference from `16`'s column (which is the adoption UNION all-valid, §9).
    """
    pairs: dict[tuple[str, str], list[str]] = {}
    for r in rows:
        pairs.setdefault((r["mapper_claimed"], r["native"]), []).append(r["bodyId"])
    for native, letters in _letters_by_native(rows).items():
        if len(letters) > 1:
            raise SystemExit(f"[46] BANC calls {native} both {sorted(letters)} across these 22 — "
                             "one edge per (FAFB type, native type) pair would merge two different "
                             "claims, so the aggregation rule no longer holds (the witnesses would "
                             "have to become per-neuron edges)")

    paired = pd.read_csv(PAIRED_15, dtype=str, keep_default_na=False)
    claimed_by, target_of = {}, {}
    for p in paired.itertuples():
        for b in [s.strip() for s in p.claimed_body_ids.split(";") if s.strip()]:
            claimed_by.setdefault(b, set()).add(p.source_type)
            target_of[(p.source_type, b)] = p.target_type
    axioms = A41.fafb_clock_types()

    out = []
    for (letter, native), witnesses in sorted(pairs.items()):
        if letter not in axioms:
            raise SystemExit(f"[46] the upstream node {letter!r} is not a §0 clock type")
        not_claimed = [b for b in witnesses if letter not in claimed_by.get(b, set())]
        if not_claimed:
            raise SystemExit(f"[46] {native} -> {letter} is drawn for {not_claimed}, which `15` "
                             "does not list in that pair's `claimed_body_ids` — the figure would "
                             "state a pool reach as a claim (§9)")
        double = [b for b in witnesses if len(claimed_by.get(b, set())) > 1]
        if double:
            raise SystemExit(f"[46] {double} are claimed by more than one FAFB clock type in `15`; "
                             "this figure draws claims, and a multi-claim neuron needs the rival "
                             "frame `47` gives it, not a silent pick")
        wrong_target = [b for b in witnesses
                        if target_of.get((letter, b)) != native]
        if wrong_target:
            raise SystemExit(f"[46] {native} -> {letter} is drawn as the mapper's own pair, but `15` "
                             f"adopts it onto { {b: target_of.get((letter, b)) for b in wrong_target} }")
        out.append({"letter": letter, "label": f"{letter}{MAPPED_SUFFIX}", "native": native,
                    "witnesses": sorted(witnesses)})
    return out


def _letters_by_native(rows: list[dict]) -> dict:
    by_native: dict[str, set] = {}
    for r in rows:
        by_native.setdefault(r["native"], set()).add(r["mapper_claimed"])
    return by_native


def header_edges(rows: list[dict], pairs: list[dict]) -> list[dict]:
    """The header route as edge rows — the user's words, each carrying the count it stands for.

    Four role nodes, three arrows, in the order the sentence puts them: the route names the spine the
    59 data edges below already draw, so a hop's hover says how many edges of that class live in the
    figure and gate 12 refuses if the ink and the legend ever disagree. Nothing here is a neuron
    fact: the four ids name ROLES, not types or cells, which is why they get their own group, their
    own ink and the words `header route` as the first key of every hover.

    The third hop keeps the user's wording (`validated FAFB type`) even though only 6 of the 22
    outcomes are a §0 letter — measured on this population, the other 16 are 6 named non-clock cells
    and 10 `DN3 fragments`. So the label states the role and the hover states the split, rather than the
    file inventing a fourth name the user did not ask for.
    """
    kinds = Counter(r["kind"] for r in rows)
    stands = {("BANC type", "mapped FAFB type"):
                  f"{len(pairs)} native -> mapped-FAFB pair edges (15's claimed pairs)",
              ("BANC bodyId", "BANC type"):
                  f"{len(rows)} neuron -> native-name edges",
              ("BANC bodyId", "validated FAFB type"):
                  f"{len(rows)} neuron -> outcome edges ({kinds['fafb_letter']} a §0 letter, "
                  f"{kinds['nonclock']} a named non-clock cell, "
                  f"{kinds['fragments']} {FRAGMENTS_LABEL})"}
    role = "role node:header route only; names no neuron, no type and no outcome"
    out = []
    for a, b in HEADER_EDGES:
        out.append({"source": a, "target": b, "weight": 1,
                    "source_group": GROUP_OF_KIND[HEADER_KIND_OF[a]],
                    "target_group": GROUP_OF_KIND[HEADER_KIND_OF[b]],
                    "edge info": (f"header route; hop:{a} -> {b}; stands for:{stands[(a, b)]}; "
                                  "the route reads:mapped FAFB type <- BANC type <- BANC bodyId "
                                  "-> validated FAFB type; the arrows are the figure's own, gated "
                                  "to the data class each hop names"),
                    "source info": f"{role}; the layer below:{a}",
                    "target info": f"{role}; the layer below:{b}"})
    return out


def build_edges(rows: list[dict]) -> pd.DataFrame:
    """source,target,weight + the group and hover columns, in the same column order as `42`.

    DIRECTION (the user's instruction of 2026-10-09): the NEURON is the subject, so the two
    left-hand hops point LEFT, away from it — `BANC native type -> mapped FAFB type` and
    `bodyId -> BANC native type` — while the third hop keeps flowing right,
    `bodyId -> outcome`. The figure therefore reads outward from each neuron: its own name, the FAFB
    letter whose flow claimed that name, and what became of it. The columns do not move for this
    (gate 10 proves the arrows, not the layout): the neuron band is already between the two side
    columns, so a hub that sends edges left to its name and right to its outcome is the one
    arrangement the reversed chain can be drawn in without crossing itself.

    The upstream (BANC native type -> mapped FAFB type) edges come after the header because the
    header is the file's own first statement of what the arrows mean; the 22 neurons' own two edges
    follow in `42`'s order.
    """
    by_outcome = Counter(r["outcome"] for r in rows)
    by_native = Counter(r["native"] for r in rows)
    pairs = mapped_pair_edges(rows)
    out = header_edges(rows, pairs)
    for pair in pairs:
        out.append({
            "source": pair["native"], "target": pair["label"], "weight": 1,
            "source_group": GROUP_OF_KIND["banc_native"],
            "target_group": GROUP_OF_KIND["fafb_mapped"],
            "edge info": (f"BANC's own name is claimed by this FAFB flow; letter:{pair['letter']}; "
                          f"witnesses:{len(pair['witnesses'])};"
                          f"bodyIds:{';'.join(pair['witnesses'])}"),
            "source info": (f"volume:{DATASET}; native type; neurons here:{by_native[pair['native']]}"
                            "; 15's target_type for this pair agrees"),
            "target info": ("FAFB clock type:yes (mapped, 15's claimed_body_ids); "
                            f"neurons claimed by this letter:"
                            f"{sum(1 for r in rows if r['mapper_claimed'] == pair['letter'])}")})
    for r in sorted(rows, key=lambda x: (x["token"], x["native"], x["bodyId"])):
        who = (f"bodyId:{r['bodyId']}; Class:{r['Class'] or 'unlabelled'}; "
               f"Sub Class:{r['Sub Class'] or 'none'}; soma side:{r['side'] or 'unclassified'}")
        out.append({"source": r["bodyId"], "target": r["native"], "weight": 1,
                    "source_group": GROUP_OF_KIND["banc_neuron"],
                    "target_group": GROUP_OF_KIND["banc_native"],
                    "edge info": (f"BANC name of this neuron:{r['native']}; claimed by FAFB "
                                  f"{r['mapper_claimed']}; disposition:{r['token']}"),
                    "source info": who,
                    "target info": f"volume:{DATASET}; native type"})
        out.append({"source": r["bodyId"], "target": r["outcome"], "weight": 1,
                    "source_group": GROUP_OF_KIND["banc_neuron"],
                    "target_group": GROUP_OF_KIND[r["kind"]],
                    "edge info": f"{r['basis']}; mapper claimed:{r['mapper_claimed']}",
                    "source info": who,
                    "target info": ("FAFB clock type:yes" if r["kind"] == "fafb_letter"
                                    else "FAFB clock type:no")
                                   + f"; neurons here:{by_outcome[r['outcome']]}"})
    return pd.DataFrame(out)


def resolve_column(wants: list[tuple[str, float]], pitch: float = PITCH) -> dict:
    """Put one node per label in a side column, at the wanted height but never overlapping.

    The walk keeps the LAST placed height, not the last requested one: five outcome nodes that all
    want the middle of the same band must fan out from each other, and comparing each request
    against the previous request instead left them stacked on one another — which the overlap gate
    caught (measured: 6 colliding pairs before the fix, 0 after).
    """
    order = sorted(wants, key=lambda w: (w[1], w[0]))
    ys, prev = [], None
    for _, y in order:
        ys.append(y if prev is None else max(y, prev + pitch))
        prev = ys[-1]
    shift = (ys[0] + ys[-1]) / 2 - (order[0][1] + order[-1][1]) / 2
    return {label: round(y - shift, 2) for (label, _), y in zip(order, ys)}


def banc_layout(rows: list[dict], header_dx: float) -> tuple[dict, dict]:
    """Four columns: the mapped FAFB types, the BANC native types, the neurons in three
    disposition bands, and the outcomes — with the header route as one row above them all.

    The two left columns are one pitch (`SIDE_DX`) apart rather than sharing a column, because a
    mapped letter and the native type it claims are two nodes of two datasets — BANC's `DN1pA` and
    FAFB's `DN1pA (mapped)` sit in adjacent columns and the edge between them is the claim itself.

    The header row is centred on the COLUMNS' own x span, not on the model origin, because the four
    columns are not symmetric about x=0 (the mapped layer sits two `SIDE_DX` left of the neurons and
    the outcomes only one right); `HEADER_DY` clears the topmost node box plus its label, and the
    pitch is measured from the four labels rather than taken from `GAP_X`, because the route's words
    are not on the neurons' uniform pitch. The user is re-laying this out by hand later (2026-10-09),
    so the row is placed minimally: legible, clear of the data, one line, no invented arrangement.
    """
    bands = [g for g in A22.GROUP_ORDER if any(r["token"] == g for r in rows)]
    pos: dict[str, dict] = {}
    widest = 0
    band_rows: dict[str, list[dict]] = {}
    for bi, g in enumerate(bands):
        members = sorted((r for r in rows if r["token"] == g),
                         key=lambda r: (r["native"], int(r["bodyId"])))
        top = (bi - (len(bands) - 1) / 2) * BAND_Y
        half = (min(len(members), MAX_PER_ROW) - 1) * GAP_X / 2
        widest = max(widest, half)
        band_rows[g] = members
        for j, r in enumerate(members):
            srow, col = divmod(j, MAX_PER_ROW)
            # centre each sub-row of its own width, so a short tail row does not hang left
            w = (min(len(members) - srow * MAX_PER_ROW, MAX_PER_ROW) - 1) * GAP_X / 2
            pos[r["bodyId"]] = {"x": col * GAP_X - w, "y": top + srow * SUBROW_Y}
    want_native: dict[str, list[float]] = {}
    want_out: dict[str, list[float]] = {}
    for r in rows:
        p = pos[r["bodyId"]]
        want_native.setdefault(r["native"], []).append(p["y"])
        want_out.setdefault(r["outcome"], []).append(p["y"])
    native_y = resolve_column([(k, sum(v) / len(v)) for k, v in want_native.items()])
    out_y = resolve_column([(k, sum(v) / len(v)) for k, v in want_out.items()])
    want_mapped: dict[str, list[float]] = {}
    for pair in mapped_pair_edges(rows):
        want_mapped.setdefault(pair["label"], []).append(native_y[pair["native"]])
    mapped_y = resolve_column([(k, sum(v) / len(v)) for k, v in want_mapped.items()])
    for k, y in mapped_y.items():
        pos[k] = {"x": -widest - 2 * SIDE_DX, "y": y}
    for k, y in native_y.items():
        pos[k] = {"x": -widest - SIDE_DX, "y": y}
    for k, y in out_y.items():
        pos[k] = {"x": widest + SIDE_DX, "y": y}
    xs = [p["x"] for p in pos.values()]
    centre = (min(xs) + max(xs)) / 2
    header_y = round(min(p["y"] for p in pos.values()) - HEADER_DY, 2)
    last = len(HEADER_NODES) - 1
    for i, k in enumerate(HEADER_NODES):
        pos[k] = {"x": round(centre + (i - last / 2) * header_dx, 2), "y": header_y}
    return pos, {"bands": bands, "band_rows": {g: [r["bodyId"] for r in band_rows[g]]
                                               for g in bands},
                "mapped_column_y": mapped_y,
                "native_column_y": native_y, "outcome_column_y": out_y,
                "header_row": {"y": header_y, "pitch_px": round(header_dx, 2),
                               "centre_x": round(centre, 2), "order": HEADER_NODES}}


def overlap_report(pos: dict, node_w: int, node_h: int) -> list:
    """Node boxes that overlap — the layout defect a zoom check cannot see."""
    names = list(pos)
    hits = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (abs(pos[a]["x"] - pos[b]["x"]) < node_w - 1
                    and abs(pos[a]["y"] - pos[b]["y"]) < node_h - 1):
                hits.append((a, b))
    return hits


def solve_zoom(pos: dict, node_w: int, node_h: int) -> float:
    xs = [p["x"] for p in pos.values()]
    ys = [p["y"] for p in pos.values()]
    wide = (max(xs) - min(xs)) + node_w
    high = (max(ys) - min(ys)) + node_h
    zoom = min((REF_CANVAS[0] - 2 * REF_MARGIN) / wide,
               (REF_CANVAS[1] - 2 * REF_MARGIN) / high, 1.0)
    if zoom < ZOOM_FLOOR:
        raise SystemExit(f"[46] the authored box is {wide:.0f}x{high:.0f} model px, which needs "
                         f"zoom {zoom:.2f} to sit inside {REF_CANVAS} — below the {ZOOM_FLOOR} "
                         "floor at which an 8 px label stops being readable. Split the figure; "
                         "do not lower the floor.")
    return math.floor(zoom * 1000) / 1000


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

    style = A41.read_style_state(A41.STYLE_STATE, groups=("BANC", "FAFB"))
    opacity = style["hues"]["BANC"]["opacity"]
    style["hues"]["FRAGMENTS"] = {"color": A22.GROUP_HUE["unmatched_fragments"],
                                  "opacity": opacity}
    style["hues"]["NON_CLOCK"] = {"color": A22.GROUP_HUE["unmatched_excluded"],
                                  "opacity": opacity}
    # The header route's ink is the same file's own LINE colour, converted to the hex form the payload
    # carries: the one colour in the state that no node group uses, so the legend cannot be read as a
    # fifth dataset. Read out of `edgeStyles`, never typed — gate 12 refuses if the two ever meet.
    header_hex = "#%02x%02x%02x" % tuple(int(c) for c in
                                         re.findall(r"\d+", style["edge"]["baseColor"]))
    style["hues"][HEADER_GROUP] = {"color": header_hex, "opacity": opacity}
    hues = style["hues"]

    rows, roster, census = read_rows()
    pairs = mapped_pair_edges(rows)
    edges = build_edges(rows)
    nodes = sorted(set(edges.source) | set(edges.target))
    kinds = {}
    for r in rows:
        kinds[r["native"]] = "banc_native"
        kinds[r["bodyId"]] = "banc_neuron"
        kinds[r["outcome"]] = r["kind"]
    for p in pairs:
        kinds[p["label"]] = "fafb_mapped"
    for k, kind in HEADER_KIND_OF.items():
        kinds[k] = kind
    if set(kinds) != set(nodes):
        raise SystemExit(f"[46] {sorted(set(kinds) ^ set(nodes))} — every node needs a kind")
    groups = {n: GROUP_OF_KIND[k] for n, k in kinds.items()}

    # gate 8: a label that means two things would draw as ONE node (a node id IS the painted label —
    # `custom_labels` is an edge-only feature in vispath), so the three type layers and the four
    # header roles must be pairwise disjoint. The RAW claimed letters are NOT disjoint from the other
    # two (measured: `DN1pA` is also a BANC native type, and `DN1pC`/`s-CPDN3A`/`s-CPDN3D` are both
    # claimed for one neuron and verified for another), which is exactly why they enter the figure
    # suffixed. The header words could in principle collide with a data node too — `BANC type` names
    # no neuron here, but that is a measurement, not a guess.
    native_set = {r["native"] for r in rows}
    outcome_set = {r["outcome"] for r in rows}
    mapped_set = {p["label"] for p in pairs}
    neuron_set = {r["bodyId"] for r in rows}
    header_set = set(HEADER_NODES)
    raw_claim = {r["mapper_claimed"] for r in rows}
    collisions = {"native_vs_outcome": sorted(native_set & outcome_set),
                  "mapped_vs_native": sorted(mapped_set & native_set),
                  "mapped_vs_outcome": sorted(mapped_set & outcome_set),
                  "header_vs_native": sorted(header_set & native_set),
                  "header_vs_outcome": sorted(header_set & outcome_set),
                  "header_vs_mapped": sorted(header_set & mapped_set),
                  "header_vs_neuron": sorted(header_set & neuron_set),
                  "raw_claim_vs_native": sorted(raw_claim & native_set),
                  "raw_claim_vs_outcome": sorted(raw_claim & outcome_set)}
    shared = {k: v for k, v in collisions.items() if not k.startswith("raw_") and v}
    if shared:
        raise SystemExit(f"[46] these labels mean two things and would merge into one node: "
                         f"{shared} (AGENTS §9's homonym trap)")
    fafb_letters = {r["outcome"] for r in rows if r["kind"] == "fafb_letter"}
    axioms = A41.fafb_clock_types()
    if not fafb_letters <= axioms:
        raise SystemExit(f"[46] letters outside §0: {sorted(fafb_letters - axioms)}")
    if not raw_claim <= axioms:
        raise SystemExit(f"[46] mapped letters outside §0: {sorted(raw_claim - axioms)}")
    nonclock = {r["outcome"] for r in rows if r["kind"] == "nonclock"}
    if nonclock & axioms:
        raise SystemExit(f"[46] a node tagged non-clock is a §0 type: {sorted(nonclock & axioms)}")
    weights = {int(w) for w in pd.to_numeric(edges.weight)}
    if weights != {1}:
        raise SystemExit(f"[46] weights {sorted(weights)}: link width is only schematic while "
                         "every weight is 1 (the 09 caveat)")

    # gate 12: the header route is the user's sentence, not a paraphrase of it. Four role names
    # verbatim, the three arrows they wrote, in the list's FIRST rows, in one group whose ink no data
    # layer uses, and touching no neuron — a legend that carried a data row would make the route's
    # arrows claims rather than a reading. (`HEADER_HOP_OF`'s counterpart — whether each arrow's data
    # class is actually DRAWN — is gated below against the rendered payload, because a legend may not
    # point at ink the figure does not paint.)
    head_rows = list(edges.itertuples())[:len(HEADER_EDGES)]
    if [(r.source, r.target) for r in head_rows] != HEADER_EDGES:
        raise SystemExit(f"[46] the list does not open with the header route as written: "
                         f"{[(r.source, r.target) for r in head_rows]}")
    rest = list(edges.itertuples())[len(HEADER_EDGES):]
    stray = [(r.source, r.target) for r in rest
             if r.source in header_set or r.target in header_set]
    if stray:
        raise SystemExit(f"[46] the header's role nodes appear in {len(stray)} data row(s) "
                         f"{stray[:4]} — the route would then carry neuron facts, and nothing on the "
                         "page would tell a reader which arrows are legend and which are evidence")
    if ({r.source_group for r in head_rows} != {HEADER_GROUP}
            or {r.target_group for r in head_rows} != {HEADER_GROUP}):
        raise SystemExit("[46] a header edge is not declared in the HEADER group, so the viewer "
                         "would paint it in a dataset's colour")
    if {n for n, k in kinds.items() if k.startswith("header_")} != header_set:
        raise SystemExit("[46] the header kinds and the route's four names disagree")
    if header_hex.lower() in {h["color"].lower() for g, h in hues.items() if g != HEADER_GROUP}:
        raise SystemExit(f"[46] the header takes a colour a data group already uses ({header_hex}) "
                         "— the legend would read as a fifth dataset")

    data_nodes = [n for n in nodes if n not in header_set]
    widest_label, widest_text = A41.measure_label_px(
        data_nodes, style["globalStyles"]["fontSize"], tag="[46]")
    tight = [n for n in data_nodes if GAP_X < widest_label + LABEL_AIR_PX]
    if tight:
        raise SystemExit(f"[46] GAP_X {GAP_X} px cannot hold the widest label "
                         f"({widest_text!r} = {widest_label:.0f} px at "
                         f"{style['globalStyles']['fontSize']} px) plus "
                         f"{LABEL_AIR_PX} px of air — the labels would touch, and the browser "
                         "gate measures node boxes, not text. Widen GAP_X or split the figure.")
    if SIDE_DX < widest_label / 2 + style["node"]["width"] / 2 + LABEL_AIR_PX:
        raise SystemExit(f"[46] SIDE_DX {SIDE_DX} px leaves a side column inside the reach of a "
                         f"{widest_label:.0f} px label — move the columns apart")
    # The mapped column is a THIRD side column at one more SIDE_DX, so the claim is re-measured
    # for it rather than inherited from the two-column case.
    mapped_widths = {p["label"]: A41.measure_label_px([p["label"]], style["globalStyles"]["fontSize"],
                                                      tag="[46]")[0] for p in pairs}
    # The header row is NOT on the neurons' pitch: its four labels differ by 32 px among themselves,
    # so its spacing is solved from the measured pair that needs the most room (49's lesson — a
    # uniform pitch sized to the widest label is the wrong question when nodes are not on a grid).
    header_widths = A41.measure_label_px(HEADER_NODES, style["globalStyles"]["fontSize"],
                                         tag="[46]", all_widths=True)
    header_spread = round(max(header_widths.values()) - min(header_widths.values()), 1)
    header_dx = math.ceil(max((header_widths[a] + header_widths[b]) / 2 + LABEL_AIR_PX
                              for a, b in zip(HEADER_NODES, HEADER_NODES[1:])) * 100) / 100
    print(f"[46] widest label {widest_text!r} = {widest_label:.1f} px at "
          f"{style['globalStyles']['fontSize']} px (measured in Chrome) against GAP_X {GAP_X} / "
          f"SIDE_DX {SIDE_DX}; mapped-layer widest "
          f"{max(mapped_widths, key=mapped_widths.get)!r} = "
          f"{max(mapped_widths.values()):.1f} px")
    print(f"[46] header route: {len(HEADER_NODES)} role nodes / {len(HEADER_EDGES)} arrows, "
          f"labels {header_widths} -> pitch {header_dx} px (widest adjacent pair plus "
          f"{LABEL_AIR_PX} px of air); ink {header_hex} = the state file's edge base "
          f"{style['edge']['baseColor']}, which no node group uses")

    pos, layout = banc_layout(rows, header_dx)
    if set(pos) != set(nodes):
        raise SystemExit(f"[46] the layout covers {sorted(set(pos) ^ set(nodes))} — every node "
                         "needs a position")
    hits = overlap_report(pos, style["node"]["width"], style["node"]["height"] + 24)
    if hits:
        raise SystemExit(f"[46] these node boxes overlap and would read as one shape: {hits[:6]}")
    zoom = solve_zoom(pos, style["node"]["width"], style["node"]["height"])

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted(set(groups.values()))]
    want = {n: hues[groups[n]]["color"].lower() for n in nodes}
    print(f"[46] {len(nodes)} nodes / {len(edges)} edges from the {len(rows)} coded rows "
          f"(+ {len(HEADER_NODES)} header role nodes and {len(HEADER_EDGES)} header arrows); "
          f"tokens {dict(census)}; upstream {len(mapped_set)} mapped FAFB types on {len(pairs)} "
          f"pair edges; right-hand nodes {len(outcome_set)} "
          f"({len(fafb_letters)} clock-letter nodes, {len(nonclock)} non-clock nodes, "
          f"{sum(1 for o in outcome_set if o == FRAGMENTS_LABEL)} {FRAGMENTS_LABEL!r} node)")
    print(f"[46] style: { {g: h['color'] + '@' + str(h['opacity']) for g, h in hues.items()} } "
          f"(BANC/FAFB from {style['source']['path']}, the two failure hues from `22`'s GROUP_HUE, "
          f"HEADER from the same state file's edge base); "
          f"zoom {zoom} for a {REF_CANVAS} reference canvas")

    work = WORK_ROOT / f"plot-network_banc-unmatched22_{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-banc-unmatched22-network")

    if args.dry_run:
        print(f"[46] would write {out_csv}")
        print(f"[46] would render -> {work}/{work.name}_network.html, bake the state, file the "
              f"view as {out_html}")
        print(f"[46] record -> {record.relative_to(be.PROJECT)}")
        return 0

    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[46] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a "
                         "filed export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[46] wrote {out_csv.relative_to(be.PROJECT)} ({len(edges)} edges, "
              f"sha256 {sha256(out_csv)[:12]})")
    else:
        print(f"[46] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[46]")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[46]")

    # gate 10: the DIRECTION, as painted. Reversing an edge is a claim about the figure that no
    # other gate in this family can see — payload, colours, positions and the fit all hold whatever
    # way an arrow points — and `47` measured that vispath does not keep the list's endpoint order
    # (it may flip a pair), so a reversal that the renderer quietly undid would ship as a figure
    # whose arrows contradict its own CSV. Counted by KIND PAIR, because that is what the request
    # names: native -> mapped FAFB, neuron -> native, neuron -> outcome — and now also the header's
    # three arrows, which are given one kind per role node so the census reads as the route does.
    want_dirs = {("banc_native", "fafb_mapped"): len(pairs),
                 ("banc_neuron", "banc_native"): len(rows),
                 ("banc_neuron", "fafb_letter"): sum(1 for r in rows if r["kind"] == "fafb_letter"),
                 ("banc_neuron", "nonclock"): sum(1 for r in rows if r["kind"] == "nonclock"),
                 ("banc_neuron", "fragments"): sum(1 for r in rows if r["kind"] == "fragments"),
                 ("header_native", "header_mapped"): 1,
                 ("header_neuron", "header_native"): 1,
                 ("header_neuron", "header_validated"): 1}
    _, gedges = A41.payload_arrays(drawn)
    painted = Counter((kinds[e["data"]["source"]], kinds[e["data"]["target"]]) for e in gedges)
    # A class drawn BOTH ways is what a renderer flip looks like: some pairs kept, some swapped.
    # (The obvious wrong test — comparing the counter to its own reversal — fires on every directed
    # graph, because `a -> b` reversed is `b -> a`, which a one-directional figure never contains.
    # It refused this figure correctly, which is how it was caught.)
    both = {f"{a} <-> {b}": (n, painted.get((b, a), 0))
            for (a, b), n in painted.items() if painted.get((b, a), 0)}
    if both:
        raise SystemExit(f"[46] the renderer drew these edge classes in BOTH directions "
                         f"(forward, reversed): {both} — vispath flipped some pairs, so the "
                         "figure's arrows would contradict its own CSV")
    if dict(painted) != {k: v for k, v in want_dirs.items() if v}:
        raise SystemExit(f"[46] the rendered directions are {dict(painted)}, expected "
                         f"{ {k: v for k, v in want_dirs.items() if v} }")
    listed = Counter((kinds[r.source], kinds[r.target]) for r in edges.itertuples())
    if listed != painted:
        raise SystemExit(f"[46] the filed list and the rendered payload disagree about direction "
                         f"(list {dict(listed)} vs drawn {dict(painted)})")
    # The strict form of the same claim, endpoint by endpoint. The kind census can see a CLASS drawn
    # the wrong way, but a header arrow swapped with its own reverse would still count as one header
    # edge and stay invisible — so the census is compared against the payload's actual (source,
    # target) pairs. Measured on the filed generation BEFORE this route was added: all 59 pairs equal
    # (probe over the `-20261009_021500` bytes), which is what makes the comparison a gate rather than
    # a guess about what vispath does to endpoint order.
    pairs_listed = Counter(zip(edges.source, edges.target))
    pairs_drawn = Counter((e["data"]["source"], e["data"]["target"]) for e in gedges)
    if pairs_listed != pairs_drawn:
        moved = {f"{a} -> {b}": (pairs_listed.get((a, b), 0), pairs_drawn.get((a, b), 0))
                 for (a, b) in set(pairs_listed) | set(pairs_drawn)
                 if pairs_listed.get((a, b), 0) != pairs_drawn.get((a, b), 0)}
        raise SystemExit(f"[46] the rendered arrows are not the filed list's endpoint for endpoint "
                         f"(list, drawn): {sorted(moved.items())[:6]}")
    # gate 12, the other half: each header arrow must name a class the figure ACTUALLY draws. A hop
    # whose data class is empty would make the route a statement about a graph this is not — the
    # third hop is the one at risk, because its label is the user's wording for the outcome role
    # while 16 of the 22 outcomes are a non-clock name or fragments rather than a FAFB letter, so it
    # stands for the union of all three outcome classes rather than for the letter class alone.
    legend = {}
    for a, b in HEADER_EDGES:
        hop = (HEADER_KIND_OF[a], HEADER_KIND_OF[b])
        if hop not in HEADER_HOP_OF:
            raise SystemExit(f"[46] the header arrow {a} -> {b} declares no data class it stands "
                             "for, so its count could not be gated")
        n_data = sum(painted.get(d, 0) for d in HEADER_HOP_OF[hop])
        if painted.get(hop, 0) != 1 or n_data == 0:
            raise SystemExit(f"[46] the header hop {hop} is drawn {painted.get(hop, 0)} time(s) and "
                             f"stands for {n_data} data edge(s) — the route must carry exactly one "
                             "arrow for a class the neurons' own rows draw")
        legend[f"{a} -> {b}"] = {"as_rendered_kind_pair": f"{hop[0]} -> {hop[1]}",
                                 "data_edges": n_data,
                                 "data_classes": [f"{x} -> {y}" for x, y in HEADER_HOP_OF[hop]]}
    print(f"[46] header route as rendered, each arrow against the class it names: "
          f"{ {k: v['data_edges'] for k, v in legend.items()} }")
    directions = {f"{a} -> {b}": n for (a, b), n in sorted(painted.items())}
    print(f"[46] directions as rendered: {directions}")

    A41.bake_view_state(drawn, nodes, pos, kinds, style, len(edges), zoom, GRAPH_NAME,
                        tag="[46]", groups=groups)

    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[46] the filed view does not match what the renderer drew")

    measured = (A41.gate_view(out_html, pos, want, hues, tag="[46]")
                if not args.no_browser_gate else None)

    manifest = {
        "script": "analysis/46_banc_unmatched22_network.py",
        "stamp": args.stamp,
        "basis": "the 22 BANC roster rows that carry a `match_annotation` token — read as "
                 "native type -> mapped FAFB type <- bodyId -> outcome: the neuron is the subject, its two "
                 "left-hand arrows point AWAY from it (the user's reversal of 2026-10-09) and the "
                 "outcome hop still flows right, where the outcome is the "
                 "curator's verified §0 letter (retyped, kept in 35's table), the named non-clock "
                 f"cell, {UNKNOWN_LABEL!r}, or {FRAGMENTS_LABEL!r}, and the upstream node is the "
                 "letter whose FAFB flow claims the neuron in 15's own pair table",
        "header_route": {
            "asked": "add one header route for the edge list, and visualized: `mapped FAFB type <- "
                     "BANC type <- BANC bodyId -> validated FAFB type` (the user, 2026-10-09), "
                     "answered as `write as 4 edges in the csv and visualized in the network. I will "
                     "layout if later` — so the route is DATA rows and drawn nodes, not a comment "
                     "line and not the page title, and its placement is deliberately minimal",
            "as_written_verbatim": "mapped FAFB type <- BANC type <- BANC bodyId -> validated "
                                   "FAFB type",
            "nodes": HEADER_NODES,
            "arrows": [f"{a} -> {b}" for a, b in HEADER_EDGES],
            "count_measured": {"role_nodes": len(HEADER_NODES), "arrows": len(HEADER_EDGES),
                               "csv_rows": len(HEADER_EDGES),
                               "why": "the sentence contains four names and THREE arrows, so the "
                                      "route is 4 nodes / 3 edges: `BANC type -> mapped FAFB`, "
                                      "`BANC bodyId -> BANC type`, `BANC bodyId -> validated FAFB`. "
                                      "Writing a fourth edge would have meant inventing a hop the "
                                      "route does not state, so the count is the sentence's, and "
                                      "every arrow is exactly as pointed"},
            "each_arrow_stands_for": legend,
            "weight": 1,
            "group": {"name": HEADER_GROUP, "color": header_hex, "opacity": opacity,
                      "reason": "the state file's own edge base — the only ink in it that no node "
                                "group uses — so the legend is not a fifth dataset; gate 12 refuses "
                                "if the two ever coincide"},
            "wording_kept": "the last hop is the user's words, `validated FAFB type`, even though "
                            "only 6 of the 22 outcomes are a §0 letter (measured, this run: "
                            f"{dict(Counter(r['kind'] for r in rows))}). The hover states the split "
                            "and the colour legend carries it: 6 FAFB letters, 6 named non-clock "
                            "cells, 10 DN3 fragments — so the header names the ROLE while the file's "
                            "target_group column, not the label, says which class each outcome is",
        },
        "inputs": {
            "roster_16": {"path": str(ROSTER.relative_to(be.PROJECT)), "sha256": sha256(ROSTER),
                          "rows": len(roster), "disposition_rows": 22},
            "paired_15": {"path": str(PAIRED_15.relative_to(be.PROJECT)),
                          "sha256": sha256(PAIRED_15),
                          "note": "the claim basis for the upstream layer: claimed_body_ids and "
                                  "target_type per (FAFB type, BANC type) pair"},
            "curated": {"path": str(CURATED.relative_to(be.PROJECT)), "sha256": sha256(CURATED)},
            "manifest_27": {"path": str(MANIFEST_27.relative_to(be.PROJECT)),
                            "sha256": sha256(MANIFEST_27),
                            "removed_rows": len(json.loads(MANIFEST_27.read_text())["removed_rows"]),
                            "retained_retyped_rows":
                                len(json.loads(MANIFEST_27.read_text())["retained_retyped_rows"])},
            "manifest_16": {"path": str(MANIFEST_16.relative_to(be.PROJECT)),
                            "sha256": sha256(MANIFEST_16)},
            "validated_35": {"path": str(VALIDATED_35.relative_to(be.PROJECT)),
                             "sha256": sha256(VALIDATED_35)},
            "banc_index": {"dataset": DATASET, "columns": ["bodyId", "type", "Sub Class"],
                           "why_sub_class": "the fragment outcome node is named DN3 fragments, so "
                                            "the witness is the volume's own annotation column and "
                                            "not 16's copy of it (checked on all 22 rows, in both "
                                            "directions)"},
        },
        "gates": {
            "ids_set_equal_roster_curated_manifest27": sorted(r["bodyId"] for r in rows),
            "token_rederived_through_16_token_for": dict(census),
            "token_census_equals_16_published":
                json.loads(MANIFEST_16.read_text())["census"]["BANC"]["mapper_status"][
                    "dispositions_by_token"],
            "all_22_are_claimed_rows": True,
            "retyped_settled_same_as_35": sorted(fafb_letters),
            "excluded_and_fragments_absent_from_35": sorted(
                {r["bodyId"] for r in rows if r["kind"] != "fafb_letter"}),
            "nonclock_names_equal_16_manifest": {
                r["bodyId"]: r["outcome"] for r in rows
                if r["kind"] == "nonclock" and r["outcome"] != UNKNOWN_LABEL},
            "fragment_rows_name_nothing": [r["bodyId"] for r in rows
                                           if r["token"] == "unmatched_fragments"],
            "native_type_agrees_with_banc_index": sorted(native_set),
            "no_label_is_shared_by_two_layers": collisions,
            "raw_claim_names_that_would_collide": {
                "reason": "the suffixed labels are disjoint; these are the collisions the suffix "
                          "prevents, measured before suffixing",
                "claim_vs_native": collisions["raw_claim_vs_native"],
                "claim_vs_outcome": collisions["raw_claim_vs_outcome"]},
            "upstream_edges_are_15_pairs": {
                "rule": "one edge per (FAFB claimed letter, BANC native type) pair; `15`'s "
                        "claimed_body_ids carries every witness, its target_type equals the "
                        "native type, no neuron is claimed by two letters, and no native type is "
                        "claimed by two letters — measured, so the aggregation hides nothing",
                "pairs": {f"{p['native']} -> {p['letter']}{MAPPED_SUFFIX}": p["witnesses"]
                          for p in pairs}},
            "clock_letters_in_section_0": sorted(fafb_letters),
            "mapped_letters_in_section_0": sorted(raw_claim),
            "weights": sorted(weights),
            "no_overlapping_node_boxes": hits == [],
            "fragment_rows_are_dn3_in_bancs_own_index": {
                "label": FRAGMENTS_LABEL, "sub_class": FRAGMENTS_SUB_CLASS,
                "neurons": sorted(r["bodyId"] for r in rows if r["kind"] == "fragments"),
                "dn3_rows_among_the_22": sorted(r["bodyId"] for r in rows
                                                if r["Sub Class"] == FRAGMENTS_SUB_CLASS),
                "rule": "the node is NAMED for a fact about the ten neurons, so the fact is read "
                        "from the volume's own `Sub Class` column for all 22 rows and both the "
                        "fragment rows and the roster copy must agree; the disposition token stays "
                        "`unmatched_fragments`, because renaming a token would put this figure out "
                        "of vocabulary with the tables that publish it"},
            "header_route_is_the_users_sentence": {
                "first_rows": [f"{r.source} -> {r.target}" for r in head_rows],
                "role_nodes": HEADER_NODES, "group": HEADER_GROUP, "ink": header_hex,
                "ink_from": "the style file's edgeStyles base, which no node group uses",
                "no_header_node_in_a_data_row": stray == [],
                "kinds": HEADER_KIND_OF,
                "pitch_px_measured_from": header_widths},
            "arrows_endpoint_for_endpoint": {
                "rule": "the payload's (source,target) multiset equals the filed list's, so no "
                        "arrow — including a header one, whose kind census could not see a swap — "
                        "is drawn against its own CSV",
                "edges": len(edges)},
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"],
                           "failure_hues_from": "analysis/22_tmvev_unmatched_annotation_scene.py "
                                                ":: GROUP_HUE (the fragments disposition #d62728, "
                                                "excluded #7f7f7f) — the same ink the deck's portrait "
                                                "pages use",
                           "header_group_from": "the same state file's edgeStyles base colour, "
                                                "converted to hex — the route is drawn in the file's "
                                                "LINE ink, so it cannot read as a fifth dataset"},
        "authored_layout": {
            "rule": "four columns, unchanged by the reversal: the mapped FAFB types at 2 x SIDE_DX left, the BANC native "
                    "types at 1 x SIDE_DX left, three disposition bands (the order 22's GROUP_ORDER "
                    f"gives) holding their neurons in sub-rows of up to {MAX_PER_ROW} at {GAP_X} px, "
                    "and the outcome nodes at 1 x SIDE_DX right; each side column is resolved to a "
                    f"{PITCH} px minimum pitch about the mean height of its own neurons (the mapped "
                    "column about the mean of the native nodes it claims). The header route is ONE "
                    f"row {HEADER_DY} px above the topmost node, centred on the COLUMNS' own x span "
                    "(they are not symmetric about x=0) and spaced by its own measured pitch, not by "
                    "GAP_X — the user is re-laying it out by hand, so it is placed legibly and "
                    "minimally rather than designed",
            "gap_x_px": GAP_X, "subrow_y_px": SUBROW_Y, "band_y_px": BAND_Y,
            "side_dx_px": SIDE_DX, "min_column_pitch_px": PITCH,
            "reference_canvas": REF_CANVAS, "reference_margin_px": REF_MARGIN,
            "widest_label_px": round(widest_label, 1), "widest_label": widest_text,
            "mapped_layer_widest_label": {max(mapped_widths, key=mapped_widths.get):
                                          round(max(mapped_widths.values()), 1)},
            "label_measured_by": "CanvasRenderingContext2D.measureText in headless Chrome, at the "
                                 "style file's fontSize — the same text engine the viewer paints "
                                 "with",
            "label_air_px": LABEL_AIR_PX,
            "zoom_solved": zoom, "zoom_floor": ZOOM_FLOOR,
            "effective_label_px_at_authored_zoom": round(
                style["globalStyles"]["fontSize"] * zoom, 2),
            "bands": layout["bands"], "band_members": layout["band_rows"],
            "header_row": layout["header_row"],
            "header_label_px": {k: round(v, 1) for k, v in header_widths.items()},
            "header_pitch_px": header_dx,
            "header_pitch_rule": "the widest adjacent PAIR of the four labels plus "
                                 f"{LABEL_AIR_PX} px of air — the labels differ by "
                                 f"{header_spread} px among themselves, so `49`'s lesson applies: a "
                                 "pitch sized to the single widest label on a uniform grid is the "
                                 "wrong question when the nodes are not on a grid",
            "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges), "kinds": kinds, "groups": groups,
                  "directions_as_rendered": directions,
                  "direction_note": "the two left-hand hops run right-to-left on the page by "
                                    "request (native -> mapped FAFB, neuron -> native) and the "
                                    "outcome hop runs left-to-right, and the header row repeats that "
                                    "shape in its own four role nodes; gate 10 counts the arrows by "
                                    "kind pair AND endpoint for endpoint in the payload, because "
                                    "every other gate in this family is direction-blind and vispath "
                                    "is known to flip a pair",
                  "node_census": {"mapped_fafb_types": len(mapped_set),
                                  "native_types": len(native_set), "neurons": len(rows),
                                  "outcomes": len(outcome_set),
                                  "mapped_pair_edges": len(pairs),
                                  "header_role_nodes": len(HEADER_NODES),
                                  "header_arrows": len(HEADER_EDGES),
                                  "outcome_labels": sorted(outcome_set),
                                  "outcome_kinds": dict(Counter(r["kind"] for r in rows))},
                  "rendered_payload": {n: {"group": d.get("group"), "role": d.get("role"),
                                           "color": d.get("color"), "shape": d.get("shape")}
                                       for n, d in sorted(got.items())}},
        "browser_gate": ({"ran": True, "zoom": measured["view"]["zoom"],
                          "canvas": [measured["view"]["w"], measured["view"]["h"]],
                          "graph_box_model_px": measured["box"],
                          "graph_box_rendered_px": measured["rbox"],
                          "fit_ran": measured["fitted"],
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
                          "bytes": out_csv.stat().st_size, "sha256": sha256(out_csv),
                          "edges": len(edges), "nodes": len(nodes)},
            "view": {"path": str(out_html.relative_to(be.PROJECT)),
                     "bytes": out_html.stat().st_size, "sha256": sha256(out_html),
                     "working_render": str(drawn.relative_to(be.PROJECT))},
        },
        "superseded": superseded,
        "caveats": [
            "the first three rows and the top row of nodes are the HEADER ROUTE, not evidence: they "
            "state what the columns mean in the user's own words, they name roles rather than "
            "neurons, and they are painted in the style file's LINE ink so no reader can take them "
            "for a fifth dataset. The sentence contains four names and three arrows, so the route is "
            "4 nodes / 3 edges / 3 CSV rows — writing a fourth edge would have meant inventing a hop "
            "the route does not state. Its position is deliberately plain: the user is re-laying it "
            "out by hand",
            "the header's last hop keeps the user's wording `validated FAFB type` while the file's "
            "own target_group column says the truth: only 6 of the 22 outcomes are a FAFB clock "
            "letter, and the other 16 are a named non-clock cell or a DN3 fragment. So the route "
            "names the ROLE and the ink plus the hover carry the split; the figure may not be read as "
            "'22 neurons were each validated onto a FAFB type'",
            "the fragment outcome node is named `DN3 fragments` (the user's rename of 2026-10-09) "
            "and the word is gated, not typed: all ten carry `Sub Class == DN3` in BANC's OWN index, "
            "re-read here and compared against `16`'s roster over all 22 rows. The DISPOSITION is "
            "unchanged — `unmatched_fragments` remains the token, the `22` hue key and `16`'s census "
            "word, because renaming a token would put this figure out of vocabulary with the tables "
            "that publish it",
            "the arrows do not all run the same way: two of the three classes point LEFT "
            "(BANC's own name -> the mapped FAFB letter, the neuron -> BANC's name) and only the "
            "outcome hop points RIGHT, because the neuron is the subject and its facts radiate "
            "from it (the user's reversal of 2026-10-09). The columns did not move for this, so a "
            "reader who follows the page left to right must not take the left-hand FAFB column as "
            "a source; gate 10 counts the directions as painted and the manifest publishes them",
            "this is a restatement of 16's tenth column and 27's certified split — it is not new "
            "evidence, and gate 4 refuses if the published table and the figure disagree about "
            "which neurons were kept",
            "the 16 removed rows and the 6 retained retypes are drawn in one graph: colour is the "
            "only thing that tells a reader which outcome stayed in BANC_validated_198.csv, so the "
            "legend must travel with any crop of this figure",
            "for the six retyped neurons the right-hand node is the letter the CURATOR verified, "
            "not the one the mapper claimed — and the claimed letter is now a node of its own in "
            "the upstream column, so a reader can see the two letters are different ones without "
            "opening a hover (measured: they differ in all six cases)",
            "the upstream nodes are the mapper's CLAIMS, not its candidates: each is gated to "
            "15's claimed_body_ids, and a neuron claimed by two FAFB clock types would refuse the "
            "run rather than pick one silently (§9's claim-vs-pool line; BANC has no double claims "
            "on this population, and MCNS's four live in 47's figure instead)",
            "BANC and FAFB both use DN1p*-style names, so the upstream labels carry the (mapped) "
            "suffix: measured before suffixing, FAFB's DN1pA is also the name BANC gives one of "
            "these neurons, and DN1pC/s-CPDN3A/s-CPDN3D are claimed for one neuron and verified for "
            "another. A node id IS the painted label in this renderer, so an unsuffixed shared name "
            "would draw as one node — gate 8 refuses that for the three suffixed layers and the "
            "manifest publishes the raw collisions it prevents",
            "every weight is 1, so link width is schematic and no flow quantity may be read off "
            "(the 09 caveat), including on the aggregated pair edges, whose witness count lives in "
            "edge info rather than in the ink",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[46] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size / 1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    print(f"[46] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[46] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
