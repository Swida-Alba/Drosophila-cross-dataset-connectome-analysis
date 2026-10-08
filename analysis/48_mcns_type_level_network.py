#!/usr/bin/env python
"""48 — the four validated male-CNS types as ONE type-level edge list, weighted by neuron count.

Question
    `41`, `42` and `47` draw three of these populations at bodyId level — type → neuron → letter —
    and `46` does the same on the BANC side. The user asked for the simple version of the male-CNS
    side: **no intermediate neurons, `MCNS type → FAFB type`, one edge per pair, the neuron count as
    the weight**, with `SMP227`, `5thsLNv_LNd6`, `CB4091` and `SMP217` in one list and one figure.
    That is 7 edges over 10 nodes carrying all 36 neurons, and it follows
    `data/clock_validated_expanded/MCNS_validated_245.csv` exactly: `SMP227` 3 → `s-CPDN3B` + 3 →
    `s-CPDN3D`, `5thsLNv_LNd6` 2 → `5th-LNv` + 2 → `LNd_CRY+_ITP+`, `CB4091` 14 → `s-CPDN3C` + 6 →
    `s-CPDN3D`, `SMP217` 6 → `s-CPDN3A`.

    What a weighted edge changes in this family. Every other network here is all-weights-1, which is
    why their rows can say "link width is schematic" (`09`'s caveat) and move on. Once the weight IS
    the finding, two things have to be measured rather than assumed, and both are gates below:
      * **the law the ink follows.** The user chose a linear scale over the style file's own
        `log_e`, so the first cut of this run authored `edgeWidthScale: linear` and predicted
        widths from `calculateEdgeWidth` — and its own gate refused, because that is not the
        function that runs on load. `updateEdgeWidths` (vispath.py:11088-11097) maps
        `mapData(scaled_width, min, max, 0.2 x edgeWidth, edgeWidth)` **over the data's own range**
        for every non-log method, so the smallest weight in the figure always paints the floor:
        measured here, 14 → 3.0 px, 6 → 1.4, 3 → 0.8, 2 → 0.6 px. That is rank, not count — add a
        1-neuron pair and every other edge moves. `log_e` is worse in the other direction: its
        range is FIXED for weights 1..10000, which compresses 14:2 neurons into 1.31:0.88 px. So
        this figure authors the width per edge as a cytoscape style BYPASS in the baked state's
        `edgeGeometry` — the same field that carries the mapping graph's hand-set node widths
        through `44`'s backup — at `5 px x weight / max(weight)`, and gates the PAINTED width of
        every edge against it, keyed by rendered endpoints, including a proportionality check that
        14 neurons must carry exactly 7x the ink of 2.
      * **what the 36 are.** Ten of them sit on the mapper's own adoption (9 `claimed` + 1 `pooled`);
        twenty-six are `24`'s window allocation to neurons no FAFB clock flow reaches at all, and
        `fafb_mapped_type` is empty on every one of those rows. So the edge list states its basis per
        edge (`edge info`, and the hover, whose unit label this figure sets to `neuron(s)`), while
        the figure itself stays one edge class — the user's choice of 2026-10-08. §9's sentence still
        may not be said about the sum: the mapping claims 204 male-CNS neurons overall and these 7
        edges carry 10 of them.

Inputs (all read, none written by this script)
    `data/clock_validated_expanded/MCNS_validated_245.csv`  `26`'s published table — the population,
        the settled letter on every row, and the claim count that must stay 204.
    `data/clock_validated_expanded/SMP227_validated_edgelist.csv`  read through `41.read_rows()`, so
        `SMP227`'s 3/3 here is the same derivation the network drew.
    `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv`  read through
        `47.read_rows()`: the 2/2 split is `47`'s claim census, not a recount.
    `data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv`  `42`'s filed list, whose
        neuron→letter rows must agree with `26` neuron for neuron.
    `user_data/clock_plate_row_order.csv`  the curated plate order the letters are stacked in.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source (hues,
        geometry, edge base, the eight `globalStyles` keys) — everything except the width scale.

Outputs
    `data/clock_validated_expanded/MCNS_type_level_validated_edgelist.csv`
        7 edges / 10 nodes = 4 male-CNS types + 6 FAFB clock letters, weight = neurons on that pair
    `data/clock_validated_expanded/MCNS_validated_type_level_network-<stamp>.html` (offline)
    `data/raw/network_scenes/plot-network_mcns-type-level_<stamp>/`  the working render (ignored)
    `records/<date>_<producer>-mcns-type-level-network/{run_manifest.json, record.md,
        provenance.json}`

Backend — shared with `41`/`42`/`46`/`47`, never copied
    `41` supplies `read_style_state`, `render_network` (here with `weight_unit="neuron(s)"`),
    `gate_payload`, `bake_view_state` (with `edge_weight_labels=True`, so the count is painted
    beside the ink that encodes it), `gate_view`, `measure_label_px`, `versioned_name` and
    `archive_prior_generations`; `46` supplies the two column-placement helpers, which are
    figure-agnostic.

Gates (each refuses rather than drawing something plausible)
    1. the four subjects exist in `26` with the row counts this list claims (20/6/6/4 = 36) and no
       bodyId appears under two of them;
    2. every row's `settled_type` is RE-DERIVED through `16.settled_type()` and must equal the
       published column, so the pair census is the table's own and not a recount;
    3. every letter is a §0 `circadian_clock` type, re-derived from the index;
    4. the three bodyId-level figures agree: `SMP227`'s 3/3 is `41.read_rows()`'s settlement,
       `5thsLNv_LNd6`'s 2/2 is `47.read_rows()`'s claim census, and `42`'s filed neuron→letter rows
       match `26` neuron for neuron on the 26 allocated ones;
    5. the basis split is what the columns say: the 10 mapper-side rows have a non-empty
       `fafb_mapped_type` containing their settled letter and a status of `claimed`/`pooled`; the 26
       allocated rows have `fafb_mapped_type` EMPTY, `match_annotation` EMPTY and status
       `route_added` — and `26`'s claim count is re-measured at 204 after the derivation (§9: an
       allocation is not a claim, and 36 may never be captioned as mapping reach);
    6. each weight equals the number of DISTINCT bodyIds behind that pair, the weights sum to the
       neuron total, and they are not all 1 — the figure is weighted by construction, so gate 7
       is load-bearing rather than decorative;
    7. no label is both a male-CNS type and a FAFB letter (a node's id is the text vispath paints,
      so a shared name would merge the two datasets into one node);
    8. the gap clears the widest label, measured in the renderer's own text engine, and the authored
       box sits inside the reference canvas above the 0.6 readability floor;
    9. the rendered payload (10 nodes, 7 edges, the two imported hues, 0 external references) and
       then the VIEWER: positions ≤0.5 px, fills as authored, and **every edge's painted width
       within 0.05 px of the linear law its weight predicts**, keyed by endpoints.

Usage
    python analysis/48_mcns_type_level_network.py [--stamp NAME] [--dest-dir PATH]
        [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

TABLE_26 = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
EDGELIST_41 = be.PROJECT / "data/clock_validated_expanded/SMP227_validated_edgelist.csv"
EDGELIST_42 = be.PROJECT / "data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv"
ROW_ORDER = be.USER_DATA / "clock_plate_row_order.csv"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "MCNS_type_level_validated_edgelist.csv"
HTML_NAME = "MCNS_validated_type_level_network.html"
WORK_ROOT = be.RAW / "network_scenes"
GRAPH_NAME = "mcns-type-level"

#: The four populations the user named, in the order the question asks them.
SUBJECTS = ("SMP227", "5thsLNv_LNd6", "CB4091", "SMP217")
EXPECT_ROWS = {"CB4091": 20, "SMP227": 6, "SMP217": 6, "5thsLNv_LNd6": 4}
MAPPER_STATUSES = {"claimed", "pooled"}
ALLOC_STATUS = "route_added"
BASIS_CLAIM = "mapper claim (26's settled_type on a claimed/pooled row)"
BASIS_ALLOC = "window allocation (24's rule; no FAFB clock flow reaches these)"

#: Two columns, one per dataset side. The widest label here is a 14-character type name, so the
#: columns sit far closer than `46`'s four-column figure needs to; gate 8 re-measures it.
COL_DX = 165
#: The row pitch is a LEGIBILITY number, not a taste one: at 62 px the midpoint label of
#: `SMP227 -> s-CPDN3D` sat on top of `CB4091 -> s-CPDN3C`'s where the two edges cross (the
#: pairs' barycentres are half a row apart, so their midpoints are a quarter-row apart and the
#: numbers read as one glyph). 96 px puts ~24 model px between those midpoints, which the
#: rendered screenshot shows as separated; the crossing itself stays, because the letter column
#: follows the curated plate order rather than the graph's topology.
PITCH_Y = 96
REF_CANVAS = (1320, 822)
REF_MARGIN = 60
LABEL_AIR_PX = 14
ZOOM_FLOOR = 0.6
#: Two width laws, both read from the renderer rather than invented:
#:  * the viewer's OWN linear scale maps the data's min and max onto `[0.2 x edgeWidth, edgeWidth]`
#:    (`updateEdgeWidths`, vispath.py:11088-11097), so the smallest weight in the figure always
#:    paints the floor whatever its value — measured on this graph: 14 -> 3.0, 6 -> 1.4, 3 -> 0.8,
#:    2 -> 0.6 px. That is rank, not count: add a 1-neuron pair and every other edge moves.
#:  * so this figure authors a proportional width per edge as a cytoscape style BYPASS, the same
#:    mechanism `44`'s backup carries for the mapping graph's hand-set node widths, which beats the
#:    stylesheet and therefore survives the viewer's recompute. `WIDE_PX` is the count-to-pixel
#:    anchor for the LARGEST edge; every other edge is that value times its count ratio, so 14
#:    neurons is exactly 7x the ink of 2.
WIDE_PX = 5.0
WIDTH_TOL_PX = 0.05
#: The type column alternates this much horizontal offset so two edges whose midpoints coincide in
#: y do not coincide in x, where the printed counts sit. `LABEL_CLEAR_PX` is the separation the
#: gate demands — the widest count label ("14") at the state's `edgeLabelFontSize` of 9 px measures
#: ~11 px, so 20 px of midpoint separation cannot overlap.
MCNS_STAGGER_DX = 40
LABEL_CLEAR_PX = 20


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_mod(stem, filename):
    spec = importlib.util.spec_from_file_location(stem, be.ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_mod("smp227_network", "41_smp227_validated_network.py")
A46 = load_mod("banc22_network", "46_banc_unmatched22_network.py")
A47 = load_mod("dc47", "47_5thslnv_lnd6_double_claim_network.py")
A16 = load_mod("p16", "16_native_and_mapper_tables.py")


def authored_width(weight: float, weights: list[float]) -> float:
    """The proportional ink this figure authors: count ratio against the largest edge."""
    return WIDE_PX * weight / max(weights)


def renderer_width(weight: float, weights: list[float], base: float) -> float:
    """What the viewer's own linear scale WOULD paint: the data's min-max onto [0.2b, b]."""
    lo, hi = min(weights), max(weights)
    norm = 0.5 if lo == hi else (weight - lo) / (hi - lo)
    return base * 0.2 + norm * (base - base * 0.2)


def edge_geometry_for(drawn: Path, weight_of: dict) -> list:
    """Author one width per RENDERED edge, keyed by endpoints — never by the list's row order.

    vispath reorders the edges it draws (measured on `42`'s filed view: `edge_0` is
    `103556 -> s-CPDN3A` while CSV row 0 is `CB4091 -> 18681`), which is why `47` keys its two edge
    CLASSES by endpoints too. A width authored by row index would put 14 neurons' ink on a
    2-neuron edge and every count check would still pass, because the number and the ink would
    disagree only on the page.
    """
    weights = list(weight_of.values())
    _, gedges = A41.payload_arrays(drawn)
    out, seen = [], set()
    for e in gedges:
        d = e["data"]
        src, tgt = d.get("source"), d.get("target")
        key = (src, tgt) if (src, tgt) in weight_of else ((tgt, src) if (tgt, src) in weight_of
                                                         else None)
        if key is None:
            raise SystemExit(f"[48] rendered edge {d['id']} ({src} -> {tgt}) matches no pair this "
                             "list writes — the payload is not the graph the list describes")
        out.append({"id": d["id"], "width": round(authored_width(weight_of[key], weights), 3)})
        seen.add(d["id"])
    if len(seen) != len(out):
        raise SystemExit("[48] two rendered edges share an id — the width authoring would collide")
    return out


def read_rows() -> tuple:
    """The 7 (male-CNS type, FAFB letter) pairs, gated against the table and the three networks."""
    table = pd.read_csv(TABLE_26, dtype=str, keep_default_na=False)
    sub = table[table.type.isin(SUBJECTS)]
    got_rows = dict(Counter(sub.type))
    if got_rows != EXPECT_ROWS:
        raise SystemExit(f"[48] `26` holds {got_rows} for these four types, not {EXPECT_ROWS} — "
                         "the pair counts below would be a recount of a different table")
    ids = list(sub.bodyId)
    if len(set(ids)) != len(ids):
        raise SystemExit("[48] a bodyId appears under two of the four types — the type-level edges "
                         "would double-count it")

    axioms = A41.fafb_clock_types()
    pairs: dict[tuple[str, str], list[str]] = {}
    statuses: dict[tuple[str, str], Counter] = {}
    deriv: dict[tuple[str, str], Counter] = {}
    for r in sub.itertuples():
        value, basis = A16.settled_type(r.custom_annotation, r.fafb_mapped_type, r.match_annotation)
        if value != r.settled_type:
            raise SystemExit(f"[48] {r.bodyId}: `16.settled_type()` gives {value!r} (basis "
                             f"{basis!r}) but `26` publishes {r.settled_type!r}")
        if r.settled_type not in axioms:
            raise SystemExit(f"[48] {r.bodyId} settles on {r.settled_type!r}, which is not a §0 "
                             "clock type in the current index")
        key = (r.type, r.settled_type)
        pairs.setdefault(key, []).append(r.bodyId)
        statuses.setdefault(key, Counter())[r.mapper_status] += 1
        # WHICH column settled it, per edge: `curated` is a person's assignment, `mapper_unique`
        # the mapper naming exactly one type. A type-level edge hides that difference, so the list
        # carries it in the hover instead of leaving it in the table.
        deriv.setdefault(key, Counter())[basis] += 1

    # The basis of each edge comes from the columns, not from a remembered rule.
    for (mtype, letter), members in pairs.items():
        st = statuses[(mtype, letter)]
        rows = sub[(sub.type == mtype) & (sub.settled_type == letter)]
        if mtype in ("SMP227", "5thsLNv_LNd6"):
            if set(st) - MAPPER_STATUSES:
                raise SystemExit(f"[48] {mtype} -> {letter} carries {dict(st)}, outside "
                                 f"{sorted(MAPPER_STATUSES)}: this edge is not a mapper reading")
            for r in rows.itertuples():
                named = {t.strip() for t in r.fafb_mapped_type.split(";") if t.strip()}
                if not r.fafb_mapped_type or letter not in named:
                    raise SystemExit(f"[48] {r.bodyId} is drawn on a mapper edge but its "
                                     f"fafb_mapped_type is {r.fafb_mapped_type!r}, which does not "
                                     f"name {letter!r}")
        else:
            for r in rows.itertuples():
                if r.mapper_status != ALLOC_STATUS or r.fafb_mapped_type or r.match_annotation:
                    raise SystemExit(f"[48] {r.bodyId} is drawn as an allocation but reads "
                                     f"status={r.mapper_status!r} mapped={r.fafb_mapped_type!r} "
                                     f"token={r.match_annotation!r} — a row the mapper reached "
                                     "cannot join the allocated edge class")

    # The three bodyId-level figures must say the same thing, neuron for neuron.
    s41 = A41.read_rows(EDGELIST_41)
    c41 = Counter(s41["settle"].values())
    mine41 = Counter({k[1]: len(v) for k, v in pairs.items() if k[0] == "SMP227"})
    if dict(c41) != dict(mine41):
        raise SystemExit(f"[48] SMP227 is {dict(c41)} in 41's gated read and {dict(mine41)} here")
    smp227_ids = sorted(b for (m, _l), v in pairs.items() if m == "SMP227" for b in v)
    if sorted(s41["settle"]) != smp227_ids:
        raise SystemExit(f"[48] 41's six neurons {sorted(s41['settle'])} are not the six this list "
                         f"aggregates {smp227_ids}")
    d47 = A47.read_rows()
    c47 = Counter(r["claimed"] for r in d47[0])
    mine47 = Counter({k[1]: len(v) for k, v in pairs.items() if k[0] == "5thsLNv_LNd6"})
    if dict(c47) != dict(mine47):
        raise SystemExit(f"[48] 5thsLNv_LNd6 is {dict(c47)} in 47's claim census and {dict(mine47)} "
                         "here — the user's 2/2 is the table's own split and both figures must "
                         "carry it")
    e42 = pd.read_csv(EDGELIST_42, dtype=str, keep_default_na=False)
    body = set(sub.bodyId)
    letter_of = {r.source: r.target for r in e42.itertuples()
                 if r.source in body and r.target not in body}
    t26 = sub.set_index("bodyId")
    disagree = {b: (l, str(t26.at[b, "settled_type"])) for b, l in letter_of.items()
                if b in t26.index and l != str(t26.at[b, "settled_type"])}
    if disagree:
        raise SystemExit(f"[48] 42's filed list wires these neurons elsewhere than the table: "
                         f"{disagree}")
    c42 = Counter(letter_of[b] for b in letter_of if t26.at[b, "type"] in ("CB4091", "SMP217"))
    mine42 = Counter({k[1]: len(v) for k, v in pairs.items() if k[0] in ("CB4091", "SMP217")})
    if dict(c42) != dict(mine42):
        raise SystemExit(f"[48] the allocated neurons are {dict(c42)} in 42's list and "
                         f"{dict(mine42)} here")

    claims = int((table.mapper_status == "claimed").sum())
    if claims != 204:
        raise SystemExit(f"[48] `26` now reports {claims} claims, not 204 — the whole claim-vs-"
                         "allocation reading of this figure would be stale (§9)")
    return pairs, statuses, deriv, sub, {"smp227_census": dict(c41), "double_census": dict(c47),
                                  "allocated_census": dict(c42), "claims_in_26": claims,
                                  "table_rows": len(table), "subject_row_counts": got_rows}


def build_edges(pairs: dict, statuses: dict, deriv: dict) -> pd.DataFrame:
    """One row per (male-CNS type, FAFB letter), weight = the neurons on that pair."""
    total = {m: sum(len(v) for (t, _l), v in pairs.items() if t == m) for m in SUBJECTS}
    out = []
    for (mtype, letter), members in sorted(pairs.items()):
        st = statuses[(mtype, letter)]
        db = ";".join(f"{k}={v}" for k, v in sorted(deriv[(mtype, letter)].items()))
        alloc = mtype not in ("SMP227", "5thsLNv_LNd6")
        basis = BASIS_ALLOC if alloc else BASIS_CLAIM
        pooled = (f"; {st['pooled']} of them pooled, not claimed" if st.get("pooled") else "")
        out.append({
            "source": mtype, "target": letter, "weight": len(members),
            "source_group": "MCNS", "target_group": "FAFB",
            # The SAME sentence the manifest publishes as this edge's basis, so the hover and the
            # record cannot drift into two different claims about what the edge means.
            "edge info": (f"{len(members)} neurons of {mtype} settle on {letter}; basis:{basis}"
                          f"{pooled}"),
            "source info": (f"volume:male-cns:v1.0; native type; neurons here:{total[mtype]}; "
                            f"statuses:{';'.join(f'{k}={v}' for k, v in sorted(st.items()))}; "
                            f"settled_by:{db}"),
            "target info": (f"FAFB clock type:yes (§0); neurons settled here from these four "
                            f"types:{sum(len(v) for (t, l), v in pairs.items() if l == letter)}; "
                            "basis:26 settled_type")})
    return pd.DataFrame(out)


def label_clearance_hits(pos: dict, edges: pd.DataFrame, clear_px: float) -> list:
    """Edge-label boxes that would print on top of each other.

    `46` learned that a node-box overlap check cannot see a LABEL; this is the same trap one level
    further along, for the weight numbers this figure prints at each edge's midpoint. The two
    crossings here are not merely close: with the letters in the curated plate order,
    `SMP227 -> s-CPDN3D` and `CB4091 -> s-CPDN3C` have midpoints at EXACTLY the same point, so the
    14 and the 3 render as one glyph. The layout is therefore gated on the numbers, not the ink.
    """
    mids = []
    for r in edges.itertuples():
        mids.append((f"{r.source} -> {r.target}",
                     (pos[r.source]["x"] + pos[r.target]["x"]) / 2,
                     (pos[r.source]["y"] + pos[r.target]["y"]) / 2))
    hits = []
    for i, (a, ax, ay) in enumerate(mids):
        for b, bx, by in mids[i + 1:]:
            if abs(ax - bx) < clear_px and abs(ay - by) < clear_px:
                hits.append((a, b, round(abs(ax - bx), 1), round(abs(ay - by), 1)))
    return hits


def type_level_layout(pairs: dict) -> tuple[dict, dict]:
    """Male-CNS types left, FAFB letters right, both stacked in the curated plate order.

    The type column alternates `MCNS_STAGGER_DX` in x so that edges whose midpoints coincide in y
    do not coincide in x — a layout device, not a data one: every type stays in the left column and
    the letter column stays a straight line, while the printed counts separate.
    """
    order = pd.read_csv(ROW_ORDER, dtype=str, keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    letters = sorted({l for _m, l in pairs}, key=lambda l: (rank[l], l))
    missing = [l for l in letters if l not in rank]
    if missing:
        raise SystemExit(f"[48] {missing} is not in `user_data/clock_plate_row_order.csv`, so the "
                         "letter column would have no order that the plates also use")
    top = -(len(letters) - 1) * PITCH_Y / 2
    lpos = {l: top + i * PITCH_Y for i, l in enumerate(letters)}
    want = []
    for m in SUBJECTS:
        ls = [l for (_m, l) in pairs if _m == m]
        if not ls:
            raise SystemExit(f"[48] {m} has no edge — the four populations are one list")
        want.append((m, sum(lpos[l] for l in ls) / len(ls)))
    mpos = A46.resolve_column(want, pitch=PITCH_Y)
    pos = {m: {"x": -COL_DX + (i % 2) * MCNS_STAGGER_DX, "y": y}
           for i, (m, y) in enumerate(sorted(mpos.items(), key=lambda kv: kv[1]))}
    pos.update({l: {"x": COL_DX, "y": y} for l, y in lpos.items()})
    return pos, {"letters_top_to_bottom": letters, "letter_y": lpos, "type_y": mpos,
                 "plate_ranks": {l: rank[l] for l in letters}}


def solve_zoom(pos: dict, node_w: int, node_h: int) -> float:
    xs = [p["x"] for p in pos.values()]
    ys = [p["y"] for p in pos.values()]
    wide = (max(xs) - min(xs)) + node_w
    high = (max(ys) - min(ys)) + node_h
    zoom = min((REF_CANVAS[0] - 2 * REF_MARGIN) / wide,
               (REF_CANVAS[1] - 2 * REF_MARGIN) / high, 1.0)
    if zoom < ZOOM_FLOOR:
        raise SystemExit(f"[48] the authored box is {wide:.0f}x{high:.0f} model px and needs zoom "
                         f"{zoom:.2f} to fit {REF_CANVAS}, below the {ZOOM_FLOOR} floor at which an "
                         "8 px label stops being readable")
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
    if not A41.CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[48] no browser at {A41.CHROME} for the width gate — pass "
                         "--no-browser-gate")

    style = A41.read_style_state(A41.STYLE_STATE, groups=("MCNS", "FAFB"))
    hues = style["hues"]
    # The ONE deliberate deviation from the style file, gated rather than assumed: the file scales
    # ink by ln(w+1), which on 2..14 neurons renders 1.9:1 for a 7:1 ratio. Width here IS the
    # finding, so this figure authors `linear` — and refuses if the file ever stops saying log_e,
    # because then the deviation would no longer be a decision anyone made.
    file_scale = style["globalStyles"].get("edgeWidthScale")
    if file_scale != "log_e":
        raise SystemExit(f"[48] the style file's edgeWidthScale is {file_scale!r}, not the 'log_e' "
                         "this run deviates from — re-read the law at vispath.py:13636 and decide "
                         "the width scale again")
    base_width = float(style["globalStyles"]["edgeWidth"])
    gstyles = dict(style["globalStyles"])
    gstyles["edgeWidthScale"] = "linear"
    style = {**style, "globalStyles": gstyles}

    pairs, statuses, deriv, sub, cross = read_rows()
    edges = build_edges(pairs, statuses, deriv)
    # The hover's sentence and the manifest's must be the same words, or a reader of one gets a
    # different account of what the edge means than a reader of the other.
    for (mtype, letter), members in pairs.items():
        want_basis = (BASIS_ALLOC if mtype not in ("SMP227", "5thsLNv_LNd6") else BASIS_CLAIM)
        row = edges[(edges.source == mtype) & (edges.target == letter)].iloc[0]
        if f"basis:{want_basis}" not in row["edge info"]:
            raise SystemExit(f"[48] {mtype} -> {letter}'s hover does not carry the basis the "
                             f"manifest publishes ({want_basis!r}): {row['edge info']!r}")
    nodes = sorted(set(edges.source) | set(edges.target))
    mcns_types = {m for m, _l in pairs}
    letters = {l for _m, l in pairs}
    shared = sorted(mcns_types & letters)
    if shared:
        raise SystemExit(f"[48] {shared} is both a male-CNS type and a FAFB letter — the renderer "
                         "paints a node's id as its label, so the two datasets would merge into "
                         "one node")
    kinds = {n: ("mcns_type" if n in mcns_types else "fafb_letter") for n in nodes}
    groups = {n: ("MCNS" if n in mcns_types else "FAFB") for n in nodes}
    if set(kinds) != set(nodes):
        raise SystemExit("[48] a node has no kind")

    weights = [int(w) for w in edges.weight]
    if sorted(set(weights)) == [1]:
        raise SystemExit("[48] every weight is 1, so this is not the weighted figure that was "
                         "asked for — and the width gate below would be vacuous")
    if sum(weights) != len(sub):
        raise SystemExit(f"[48] weights sum to {sum(weights)} against {len(sub)} neurons")
    for (mtype, letter), members in pairs.items():
        w = int(edges[(edges.source == mtype) & (edges.target == letter)].weight.iloc[0])
        if w != len(set(members)):
            raise SystemExit(f"[48] {mtype} -> {letter} weighs {w} but {len(set(members))} distinct "
                             "neurons sit behind it")
    status_census = dict(Counter(sub.mapper_status))
    if status_census.get("claimed", 0) + status_census.get("pooled", 0) != 10:
        raise SystemExit(f"[48] the mapper-side census is {status_census}, not 9 claimed + 1 "
                         "pooled — the basis split this figure publishes has moved")

    widest_label, widest_text = A41.measure_label_px(nodes, style["globalStyles"]["fontSize"],
                                                     tag="[48]")
    if 2 * COL_DX < widest_label + style["node"]["width"] + LABEL_AIR_PX:
        raise SystemExit(f"[48] the two columns are {2 * COL_DX} px apart, which cannot hold "
                         f"{widest_text!r} ({widest_label:.0f} px) plus a node and "
                         f"{LABEL_AIR_PX} px of air — the labels would touch")
    print(f"[48] widest label {widest_text!r} = {widest_label:.1f} px at "
          f"{style['globalStyles']['fontSize']} px (Chrome measureText) against a "
          f"{2 * COL_DX} px column separation")

    pos, layout = type_level_layout(pairs)
    if set(pos) != set(nodes):
        raise SystemExit(f"[48] the layout covers {sorted(set(pos) ^ set(nodes))}")
    hits = A46.overlap_report(pos, style["node"]["width"], style["node"]["height"] + 24)
    if hits:
        raise SystemExit(f"[48] these node boxes overlap and would read as one shape: {hits[:6]}")
    label_hits = label_clearance_hits(pos, edges, LABEL_CLEAR_PX)
    if label_hits:
        raise SystemExit(f"[48] these edges' printed counts would collide (each pair closer than "
                         f"{LABEL_CLEAR_PX} px in BOTH axes; edges, dx, dy): {label_hits[:6]} — "
                         f"the crossing is structural, so widen the stagger or drop the labels; "
                         "do not ship a figure whose two numbers read as one")
    zoom = solve_zoom(pos, style["node"]["width"], style["node"]["height"])
    pred = {w: authored_width(w, weights) for w in set(weights)}
    would = {w: renderer_width(w, weights, base_width) for w in set(weights)}

    print(f"[48] {len(nodes)} nodes / {len(edges)} edges over {len(sub)} neurons; pairs: " + ", ".join(
        f"{m} -> {l} = {len(v)}" for (m, l), v in sorted(pairs.items())))
    print(f"[48] basis census {status_census} — 10 neurons on the mapper's adoption, "
          f"{status_census.get(ALLOC_STATUS, 0)} on 24's window allocation; `26` claims "
          f"{cross['claims_in_26']} overall")
    print(f"[48] width law: the viewer's own linear scale min-max-normalises, so it would paint "
          f"{ {w: round(would[w], 2) for w in sorted(would)} } px (rank, not count: the 2-neuron "
          f"edge is pinned to the floor). This figure authors proportional widths instead — "
          f"{ {w: round(pred[w], 2) for w in sorted(pred)} } px on a {WIDE_PX} px anchor, so 14 "
          f"neurons is exactly {14 / min(weights):.0f}x the ink of {min(weights)}")
    print(f"[48] style: { {g: h['color'] + '@' + str(h['opacity']) for g, h in hues.items()} }, "
          f"node {style['node']['width']}x{style['node']['height']}, "
          f"edge {style['edge']['baseColor']}@{style['edge']['baseOpacity']}, zoom {zoom}")

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]} for g in ("MCNS", "FAFB")]
    want = {n: hues[groups[n]]["color"].lower() for n in nodes}

    work = WORK_ROOT / f"plot-network_mcns-type-level_{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-mcns-type-level-network")

    if args.dry_run:
        print(f"[48] would write {out_csv}")
        print(f"[48] would render -> {work}/{work.name}_network.html, bake the state "
              f"({len(nodes)} positions, {len(edges)} weighted edges, edge weight labels ON), "
              f"file the view as {out_html}")
        print(f"[48] record -> {record.relative_to(be.PROJECT)}")
        return 0

    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[48] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a "
                         "filed export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[48] wrote {out_csv.relative_to(be.PROJECT)} ({len(edges)} edges, "
              f"sha256 {sha256(out_csv)[:12]})")
    else:
        print(f"[48] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[48]", weight_unit="neuron(s)")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[48]")
    weight_of = {(s, t): int(w) for s, t, w in
                 zip(edges.source, edges.target, edges.weight)}
    geometry = edge_geometry_for(drawn, weight_of)
    A41.bake_view_state(drawn, nodes, pos, kinds, style, len(edges), zoom, GRAPH_NAME,
                        tag="[48]", groups=groups, edge_weight_labels=True,
                        edge_geometry=geometry)
    baked_text = drawn.read_text(encoding="utf-8")
    if '"edgeWeightLabels": true' not in baked_text:
        raise SystemExit("[48] the baked state does not turn the weight labels on, so the count "
                         "would not be printed beside the ink that encodes it")
    if '"edgeGeometry"' not in baked_text:
        raise SystemExit("[48] the baked state carries no edgeGeometry, so the authored widths "
                         "would not reach the viewer and the ink would fall back to the "
                         "renderer's min-max scale")

    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[48] the filed view does not match what the renderer drew")

    measured = None
    width_gate = {"ran": False}
    if not args.no_browser_gate:
        measured = A41.gate_view(out_html, pos, want, hues, tag="[48]")
        # Gate 9's second half: the weight is the finding, so the INK is checked per edge against
        # the authored width, keyed by endpoints — the payload reorders edges, so an index-keyed
        # check would compare a 14-neuron edge against a 2-neuron prediction and still look
        # plausible, and a min-max scale would look plausible while encoding rank.
        authored = {g["id"]: g["width"] for g in geometry}
        seen, wrong = set(), {}
        for e in measured["edges"]:
            key = f"{e['source']}|{e['target']}"
            if key not in {f"{s}|{t}" for s, t in weight_of}:
                raise SystemExit(f"[48] the view paints an edge this list does not write: {key}")
            seen.add(key)
            painted = float(str(e["width"]).rstrip("px"))
            want_w = authored[e["id"]]
            if abs(painted - want_w) > WIDTH_TOL_PX:
                wrong[key] = (weight_of[(e["source"], e["target"])], round(painted, 3),
                              round(want_w, 3))
        if seen != {f"{s}|{t}" for s, t in weight_of}:
            raise SystemExit(f"[48] these edges are in the list but not painted: "
                             f"{sorted({f'{s}|{t}' for s, t in weight_of} - seen)}")
        if wrong:
            raise SystemExit(f"[48] the viewer paints these edges away from the authored width "
                             f"(neurons, painted px, authored px): {wrong}")
        widths_by_weight = {weight_of[(e["source"], e["target"])]:
                            round(float(str(e["width"]).rstrip("px")), 3)
                            for e in measured["edges"]}
        ordered = sorted(widths_by_weight.items())
        if any(ordered[i + 1][1] <= ordered[i][1] for i in range(len(ordered) - 1)):
            raise SystemExit(f"[48] painted widths are not monotone in the neuron count: {ordered}")
        lo, hi = ordered[0], ordered[-1]
        ratio_ink = hi[1] / lo[1]
        ratio_count = hi[0] / lo[0]
        if abs(ratio_ink - ratio_count) / ratio_count > 0.02:
            raise SystemExit(f"[48] the ink is not proportional to the count: {hi[0]}:{lo[0]} "
                             f"neurons paints {ratio_ink:.2f}:1 rather than {ratio_count:.2f}:1 — "
                             "the min-max scale has taken over again")
        width_gate = {"ran": True,
                      "law": f"authored per-edge bypass: {WIDE_PX} px * weight / max(weight)",
                      "renderer_linear_would_paint_px": {w: round(would[w], 2)
                                                         for w in sorted(would)},
                      "style_file_scale": file_scale, "edge_width_slider_px": base_width,
                      "anchor_px_for_largest_edge": WIDE_PX, "max_weight": max(weights),
                      "painted_px_per_weight": dict(ordered),
                      "proportionality_check": {"counts": f"{hi[0]}:{lo[0]}",
                                                "ink_ratio": round(ratio_ink, 3),
                                                "count_ratio": round(ratio_count, 3)},
                      "tolerance_px": WIDTH_TOL_PX, "monotone_in_weight": True}
        print(f"[48] painted widths by neuron count: {widths_by_weight} "
              f"(ink ratio {ratio_ink:.2f} for a count ratio {ratio_count:.2f})")

    manifest = {
        "script": "analysis/48_mcns_type_level_network.py",
        "stamp": args.stamp,
        "basis": "the four validated male-CNS populations (SMP227, 5thsLNv_LNd6, CB4091, SMP217) "
                 "aggregated to (male-CNS type -> FAFB clock type) pairs with the neuron count as "
                 "the weight, read from 26's settled_type and cross-checked against 41/42/47's "
                 "bodyId-level lists",
        "subjects": list(SUBJECTS),
        "pairs": {f"{a} -> {b}": {"weight": len(v), "bodyIds": sorted(v),
                                  "statuses": dict(statuses[(a, b)]),
                                  "settled_by": dict(deriv[(a, b)]),
                                  "basis": BASIS_ALLOC if a not in ("SMP227", "5thsLNv_LNd6")
                                  else BASIS_CLAIM}
                  for (a, b), v in sorted(pairs.items())},
        "inputs": {
            "table_26": {"path": str(TABLE_26.relative_to(be.PROJECT)), "sha256": sha256(TABLE_26),
                         "rows": cross["table_rows"], "subset_rows": len(sub)},
            "edgelist_41": {"path": str(EDGELIST_41.relative_to(be.PROJECT)),
                            "sha256": sha256(EDGELIST_41)},
            "edgelist_42": {"path": str(EDGELIST_42.relative_to(be.PROJECT)),
                            "sha256": sha256(EDGELIST_42)},
            "edgelist_47": {"path": str((A47.DEST_DIR / A47.CSV_NAME).relative_to(be.PROJECT)),
                            "sha256": sha256(A47.DEST_DIR / A47.CSV_NAME)},
            "plate_row_order": {"path": str(ROW_ORDER.relative_to(be.PROJECT)),
                                "sha256": sha256(ROW_ORDER)},
        },
        "gates": {
            "subject_row_counts": cross["subject_row_counts"],
            "no_bodyId_under_two_subjects": True,
            "settled_type_re_derived_through_16": True,
            "letters_in_section_0": sorted(letters),
            "agrees_with_41_smp227_census": cross["smp227_census"],
            "agrees_with_47_double_claim_census": cross["double_census"],
            "agrees_with_42_allocated_census": cross["allocated_census"],
            "claims_in_26_re_measured": cross["claims_in_26"],
            "basis_census_of_the_36": status_census,
            "weights_equal_distinct_neuron_counts": True,
            "weights_sum_to_neuron_total": sum(weights),
            "no_label_is_both_type_and_letter": shared == [],
            "widths_not_all_one": sorted(set(weights)),
            "no_overlapping_node_boxes": hits == [],
            "edge_label_midpoints_clear": {
                "clearance_px": LABEL_CLEAR_PX, "collisions": label_hits},
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": gstyles},
        "width_law": {
            "why_the_renderer_scale_is_not_used": "the viewer's own linear method maps the DATA's "
                                                  "min and max onto [0.2 x edgeWidth, edgeWidth] "
                                                  "(updateEdgeWidths, vispath.py:11088-11097), so "
                                                  "the smallest weight always paints the floor and "
                                                  "the ink encodes rank, not count; log_e (the "
                                                  "style file's value) fixes its range to weights "
                                                  "1..10000 and compresses 14:2 neurons into "
                                                  "1.31:0.88 px",
            "measured_under_the_renderers_linear_px": {w: round(would[w], 2)
                                                       for w in sorted(would)},
            "measured_under_the_files_log_e_px": {
                w: round(base_width * 0.2 + (math.log(w + 1) / 9.2) * (base_width * 0.8), 2)
                for w in sorted(set(weights))},
            "authored": f"per-edge cytoscape width bypass in the baked state's edgeGeometry: "
                        f"{WIDE_PX} px x weight / max(weight), keyed by RENDERED endpoints",
            "authored_px": {w: round(pred[w], 2) for w in sorted(pred)},
            "mechanism_precedent": "the same state field carries the mapping graph's hand-set node "
                                   "widths (50/55/75 px) through 44's backup and restore",
            "caveat": "a bypass beats the stylesheet, so a reader who changes the width-scale "
                      "control will not move these edges — the ink is the count, not a setting",
            "edge_geometry_authored": geometry,
            **width_gate,
        },
        "authored_layout": {
            "rule": f"two columns {2 * COL_DX} px apart — male-CNS types left, FAFB clock letters "
                    f"right stacked in the curated plate order at a {PITCH_Y} px pitch, each type "
                    "at the mean height of its own letters and resolved to the same pitch",
            "col_dx_px": COL_DX, "mcns_stagger_dx_px": MCNS_STAGGER_DX,
            "pitch_y_px": PITCH_Y, "reference_canvas": REF_CANVAS,
            "reference_margin_px": REF_MARGIN, "widest_label_px": round(widest_label, 1),
            "widest_label": widest_text, "label_air_px": LABEL_AIR_PX,
            "zoom_solved": zoom, "zoom_floor": ZOOM_FLOOR,
            "letters_top_to_bottom": layout["letters_top_to_bottom"],
            "plate_ranks": layout["plate_ranks"], "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges), "kinds": kinds, "groups": groups,
                  "neurons": len(sub), "node_census": {"mcns_types": len(mcns_types),
                                                       "fafb_letters": len(letters)},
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
                          "edge_colours": sorted({(e["color"], e["op"])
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
            "the weight is a NEURON COUNT, so unlike 41/42/46/47 the link width carries a quantity "
            "— and it is a linear one authored against the style file's own log scale, with every "
            "painted width gated to the law",
            "the 36 neurons are not 36 mapping claims: 9 are claimed, 1 is pooled (SMP227's "
            "105297) and 26 are 24's window allocation to neurons no FAFB clock flow reaches. "
            "Say 'the mapping claims 204' of the claim set only (§9)",
            "aggregating to type level hides the double claims that 47 exists to show: all four "
            "5thsLNv_LNd6 neurons are named by BOTH letters, and three of SMP227's by both "
            "s-CPDN3C and s-CPDN3D. This figure draws the settlement only — one edge per pair — "
            "so it may not be read as the mapper's whole answer",
            "every edge is one class in ink: the basis is in the hover and in the edge info "
            "column, per the user's choice, so a crop of this figure without its note cannot tell "
            "a claim from an allocation",
            "the node label is the node id in this renderer, which is why gate 7 refuses any name "
            "shared by the male-CNS and FAFB columns",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[48] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size / 1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    print(f"[48] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[48] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
