#!/usr/bin/env python
"""47 — the `5thsLNv_LNd6` double claim as an edge list and one Net-Viz network.

Question
    `41` drew the one male-CNS type whose six neurons the mapping split cleanly over two FAFB
    clock types — one settled letter each, twelve edges, no ambiguity. `5thsLNv_LNd6` is the
    other case, and the one AGENTS §9 warns about: the mapper validly names **both** `5th-LNv`
    and `LNd_CRY+_ITP+` for **all four** of its neurons, so the all-valid union says two types
    per neuron and only the curation decides which one claims it. `03`'s partition
    (`user_data/mcns_double_claimed_assignments.csv`, from the cited profiling run) assigns
    13531/12254 → `5th-LNv` and 11901/14633 → `LNd_CRY+_ITP+`, and `16`/`26` publish that as
    `custom_annotation` / `settled_type`. The figure has to show BOTH facts at once — the
    two-way claim and the one-way settlement — because a graph drawn from `settled_type` alone
    (which is right for `42`) would state that the mapper named one type per neuron here, and
    that is precisely the sentence §9 forbids.

    So this is `41`'s shape with a second edge class: `type → neuron` once, and
    `neuron → letter` TWICE, the claimed edge painted at the style file's own edge opacity and
    the valid-but-not-claimed edge at a reduced one. Nothing is invented: both weights are 1,
    both hues are imported, and the reduced opacity is the same base colour with its alpha
    lowered — a third edge colour would be a claim no file makes.

Inputs (all read, none written by this script)
    `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv`  `15`'s pair table: per FAFB type,
        `claimed_body_ids` (the adoption) beside `valid_target_body_ids` (the all-valid union).
        The two columns are the whole distinction this figure draws.
    `data/clock_native_and_mapper/MCNS_native_and_mapper.csv`  `16`'s roster — `fafb_mapped_type`
        is the `;`-joined union, `custom_annotation` the curated letter.
    `data/clock_validated_expanded/MCNS_validated_245.csv`  `26`'s published table
        (`settled_type`, and the claim count that must stay 204).
    `user_data/mcns_double_claimed_assignments.csv`  the curation itself, with its
        `evidence_run` naming the profiling run behind each assignment.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source
        (MCNS/FAFB hues, geometry, the uniform edge base and its opacity).

Outputs (the same family folder as `41`/`42`/`46`)
    `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv`
        12 edges / 7 nodes = 1 male-CNS type + 4 neurons + 2 FAFB letters
    `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_network-<stamp>.html` (offline)
    `data/raw/network_scenes/plot-network_5thslnv-lnd6-double-claim_<stamp>/` (ignored)
    `records/<date>_<producer>-5thslnv-lnd6-double-claim/{run_manifest.json, record.md,
        provenance.json}`

Backend — shared with `41`/`42`/`46`, never copied
    `41`'s `read_style_state` (asked for MCNS/FAFB), `render_network`, `gate_payload`,
    `bake_view_state`, `gate_view`, `versioned_name`, `archive_prior_generations`. The baked
    state's `edgeStyles` are keyed here by the RENDERED edge endpoints, because vispath does not
    keep the edge-list order in the payload (measured on `42`'s filed view: `edge_0` is
    `103556 -> s-CPDN3A` while CSV row 0 is `CB4091 -> 18681`); an index-keyed per-edge style
    would land on the wrong edges, and only a figure that varies its edges can expose that.

Gates
    1. the 4 neurons are the same set in all four places that name them: `26`'s rows for this
       type, both pairs' `valid_target_body_ids` in `15`, `16`'s roster rows whose
       `fafb_mapped_type` names both letters, and the curated file's rows for this type;
    2. every one of the four is DOUBLE-named: `fafb_mapped_type` is exactly the two letters, in
       both `15`'s union and `16`'s/`26`'s cell — a row that names one letter is not this case;
    3. the claims partition them 2 + 2: each pair's `claimed_body_ids` equals the ids `26`
       settles on that letter, the two claimed sets are disjoint and cover all four;
    4. the settlement agrees four ways: `26.settled_type` == `16.custom_annotation` ==
       `03`'s `assigned_fafb_type` == membership in that pair's `claimed_body_ids`; and for each
       neuron the OTHER letter is in its pair's valid union but NOT in its claimed set — that is
       the edge drawn faint;
    5. both letters are §0 `circadian_clock` types, re-derived from the index;
    6. it is still not more than four claims: `26`'s claim count re-measured at 204 after the
       derivation, and no row of this type carries a `match_annotation` token (§9);
    7. every weight is 1 → width is schematic (`09`/`41`'s caveat);
    8. the two edge classes survive into what the viewer paints: exactly two rendered line
       styles, each edge carrying the one its endpoints decide, at the state's own base colour;
    9. the rendered payload and the browser view, both imported from `41`.

Usage
    python analysis/47_5thslnv_lnd6_double_claim_network.py [--stamp NAME] [--dest-dir PATH]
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

PAIRS_15 = be.PROJECT / "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv"
ROSTER_16 = be.PROJECT / "data/clock_native_and_mapper/MCNS_native_and_mapper.csv"
TABLE_26 = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
CURATED = be.USER_DATA / "mcns_double_claimed_assignments.csv"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "5thsLNv_LNd6_double_claim_edgelist.csv"
HTML_NAME = "MCNS_validated_5thsLNv_LNd6_network.html"
WORK_ROOT = be.RAW / "network_scenes"
GRAPH_NAME = "5thslnv-lnd6-double-claim"

SUBJECT = "5thsLNv_LNd6"
LETTERS = ("5th-LNv", "LNd_CRY+_ITP+")
#: The claimed edge keeps the style file's own edge opacity; the valid-but-not-claimed edge is
#: the SAME base colour at this alpha. Lowering an alpha is a de-emphasis, not a new hue — a
#: third colour would read as a third kind of statement about the mapping.
UNCLAIMED_OPACITY = 0.22

#: `41`'s three-band arrangement (type, neurons, letters) at the gap `46` measured: the widest
#: label here is `LNd_CRY+_ITP+`, and the gate re-measures it rather than trusting that.
GAP_X = 90
BAND_Y = 150
SIDE_DX = 0
REF_CANVAS = (1320, 822)
REF_MARGIN = 60
LABEL_AIR_PX = 14
ZOOM_FLOOR = 0.6


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_41():
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()


def ids_of(cell: str) -> set:
    """`15` writes `;`-joined ids; `16`/`26` write `;`-joined type names. Both, defensively."""
    return {t.strip() for t in cell.replace(",", ";").split(";") if t.strip()}


def read_rows() -> tuple:
    """The four double-claimed neurons, gated across the four files that name them."""
    table = pd.read_csv(TABLE_26, dtype=str, keep_default_na=False)
    roster = pd.read_csv(ROSTER_16, dtype=str, keep_default_na=False)
    pairs = pd.read_csv(PAIRS_15, dtype=str, keep_default_na=False)
    cur = pd.read_csv(CURATED, dtype=str, keep_default_na=False)

    rows = table[table.type == SUBJECT].copy()
    ids = set(rows.bodyId)
    if len(rows) != 4:
        raise SystemExit(f"[47] {SUBJECT} has {len(rows)} rows in 26's table, not the 4 the "
                         "double-claim curation assigns")
    r16 = roster[roster.type == SUBJECT]
    if set(r16.bodyId) != ids:
        raise SystemExit(f"[47] 16's roster covers {sorted(set(r16.bodyId) ^ ids)} differently")
    cur = cur[cur.bodyId.isin(ids)]
    if set(cur.bodyId) != ids:
        raise SystemExit(f"[47] the curated double-claim file names "
                         f"{sorted(set(cur.bodyId) ^ ids)} outside this type")

    pr = {r.source_type: r for r in pairs[pairs.target_type == SUBJECT].itertuples()
          if r.source_type in LETTERS}
    if set(pr) != set(LETTERS):
        raise SystemExit(f"[47] 15's table holds pairs for {sorted(pr)}, not both of "
                         f"{list(LETTERS)}")
    for letter, r in pr.items():
        valid, claimed = ids_of(r.valid_target_body_ids), ids_of(r.claimed_body_ids)
        if valid != ids:
            raise SystemExit(f"[47] {letter}: 15's all-valid union is {sorted(valid)}, not the "
                             f"four {SUBJECT} neurons — the figure's crossing edges would be a "
                             "claim about a pool this run is not reading")
        settled = {b for b, s in zip(rows.bodyId, rows.settled_type) if s == letter}
        if claimed != settled:
            raise SystemExit(f"[47] {letter}: 15 claims {sorted(claimed)} while 26 settles "
                             f"{sorted(settled)} — claim and settlement must be one partition")

    out = []
    for r in rows.itertuples():
        named = ids_of(r.fafb_mapped_type)
        if named != set(LETTERS):
            raise SystemExit(f"[47] neuron {r.bodyId} is named by {sorted(named)}; this figure "
                             "draws neurons the mapper named TWICE (§9's double-claim set)")
        c16 = next(x for x in r16.itertuples() if x.bodyId == r.bodyId)
        if ids_of(c16.fafb_mapped_type) != set(LETTERS):
            raise SystemExit(f"[47] {r.bodyId}: 16's union cell {c16.fafb_mapped_type!r} is not "
                             "the two letters")
        cc = next(x for x in cur.itertuples() if x.bodyId == r.bodyId)
        if not (r.settled_type == c16.custom_annotation == cc.assigned_fafb_type):
            raise SystemExit(f"[47] {r.bodyId} settles three ways: 26 {r.settled_type!r}, "
                             f"16 {c16.custom_annotation!r}, curation {cc.assigned_fafb_type!r}")
        if r.settled_type not in LETTERS:
            raise SystemExit(f"[47] {r.bodyId} settles outside the two letters")
        other = next(x for x in LETTERS if x != r.settled_type)
        if r.bodyId in ids_of(pr[other].claimed_body_ids):
            raise SystemExit(f"[47] {r.bodyId} is claimed by BOTH {r.settled_type} and {other} — "
                             "the claim sets are no longer disjoint, so the partition this "
                             "figure's faint edges depend on has gone")
        if r.match_annotation:
            raise SystemExit(f"[47] {r.bodyId} carries a disposition token "
                             f"{r.match_annotation!r} — that column is empty for male-CNS (26)")
        out.append({"bodyId": r.bodyId, "instance": r.instance, "type": r.type,
                    "claimed": r.settled_type, "unclaimed": other,
                    "union": r.fafb_mapped_type, "evidence_run": cc.evidence_run,
                    "laterality": cc.laterality, "assigned_on": cc.assigned_on})

    census = Counter(o["claimed"] for o in out)
    if dict(census) != {LETTERS[0]: 2, LETTERS[1]: 2}:
        raise SystemExit(f"[47] the claim partition is {dict(census)}, not 2 + 2")
    claims = int((table.mapper_status == "claimed").sum())
    if claims != 204:
        raise SystemExit(f"[47] the table now claims {claims}, not 204 — a derivation may not "
                         "move a claim count (§9)")
    axioms = A41.fafb_clock_types()
    if not set(LETTERS) <= axioms:
        raise SystemExit(f"[47] letters outside §0: "
                         f"{sorted(set(LETTERS) - axioms)}")
    return out, table, {k: sorted(ids_of(v.claimed_body_ids)) for k, v in pr.items()}


def build_edges(rows: list) -> pd.DataFrame:
    """type → neuron once, neuron → each of the two letters, the claimed one first."""
    order = sorted(rows, key=lambda r: (LETTERS.index(r["claimed"]), int(r["bodyId"])))
    n_by_letter = Counter(r["claimed"] for r in order)
    out = []
    for r in order:
        who = (f"bodyId:{r['bodyId']}; instance:{r['instance']}; "
               f"named by both:{r['union']}")
        out.append({"source": SUBJECT, "target": r["bodyId"], "weight": 1,
                    "source_group": "MCNS", "target_group": "MCNS",
                    "edge info": f"male-CNS type {SUBJECT}; assigned side:{r['laterality'] or 'n/a'}",
                    "source info": "volume:male-cns:v1.0; type named by the mapper",
                    "target info": who})
        for letter, kind in ((r["claimed"], "claimed"), (r["unclaimed"], "valid only")):
            out.append({"source": r["bodyId"], "target": letter, "weight": 1,
                        "source_group": "MCNS", "target_group": "FAFB",
                        "edge info": (f"claim:{kind}; settled here" if kind == "claimed" else
                                      f"claim:{kind}; 15's all-valid union, not adopted"),
                        "source info": who,
                        "target info": (f"FAFB clock type:yes; claims this neuron:"
                                        f"{n_by_letter[letter]}" if kind == "claimed" else
                                        "FAFB clock type:yes; claims this neuron:0")})
    return pd.DataFrame(out)


def double_claim_layout(rows: list) -> dict:
    """Three bands: the type, its four neurons in claim order, the two letters under their own."""
    order = sorted(rows, key=lambda r: (LETTERS.index(r["claimed"]), int(r["bodyId"])))
    half = GAP_X * (len(order) - 1) / 2
    pos = {SUBJECT: {"x": 0.0, "y": -BAND_Y}}
    for j, r in enumerate(order):
        pos[r["bodyId"]] = {"x": j * GAP_X - half, "y": 0.0}
    for letter in LETTERS:
        xs = [pos[r["bodyId"]]["x"] for r in order if r["claimed"] == letter]
        pos[letter] = {"x": sum(xs) / len(xs), "y": BAND_Y}
    return pos


def solve_zoom(pos: dict, node_w: int, node_h: int) -> float:
    xs = [p["x"] for p in pos.values()]
    ys = [p["y"] for p in pos.values()]
    wide = (max(xs) - min(xs)) + node_w
    high = (max(ys) - min(ys)) + node_h
    zoom = min((REF_CANVAS[0] - 2 * REF_MARGIN) / wide,
               (REF_CANVAS[1] - 2 * REF_MARGIN) / high, 1.0)
    if zoom < ZOOM_FLOOR:
        raise SystemExit(f"[47] the authored box is {wide:.0f}x{high:.0f} model px, needing zoom "
                         f"{zoom:.2f} for {REF_CANVAS} — below the {ZOOM_FLOOR} floor")
    return math.floor(zoom * 1000) / 1000


def edge_styles_for(drawn: Path, rows: list, style: dict) -> list:
    """Key each RENDERED edge to its class by ENDPOINTS — never by the edge-list row order."""
    claimed = {r["bodyId"]: r["claimed"] for r in rows}
    base, opacity = style["edge"]["baseColor"], style["edge"]["baseOpacity"]
    _, gedges = A41.payload_arrays(drawn)
    out, seen = [], {}
    for e in gedges:
        d = e["data"]
        eid, src, tgt = d["id"], d.get("source"), d.get("target")
        if src == SUBJECT and tgt in claimed:
            kind, op = "type", opacity          # the type names all four: always solid
        elif tgt == SUBJECT and src in claimed:
            kind, op = "type", opacity
        elif src in claimed and tgt in LETTERS:
            want = claimed[src] == tgt
            kind, op = ("claimed", opacity) if want else ("valid only", UNCLAIMED_OPACITY)
        elif tgt in claimed and src in LETTERS:               # vispath may flip the pair
            want = claimed[tgt] == src
            kind, op = ("claimed", opacity) if want else ("valid only", UNCLAIMED_OPACITY)
        else:
            raise SystemExit(f"[47] rendered edge {eid} ({src} -> {tgt}) matches no relation this "
                             "figure draws — the payload is not the graph the list describes")
        out.append({"id": eid, "baseColor": base, "baseOpacity": op})
        seen[eid] = kind
    return out, seen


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

    style = A41.read_style_state(A41.STYLE_STATE, groups=("MCNS", "FAFB"))
    hues = style["hues"]
    rows, table, claimed_by_letter = read_rows()
    edges = build_edges(rows)
    nodes = sorted(set(edges.source) | set(edges.target))
    kinds = {SUBJECT: "mcns_type"}
    kinds.update({r["bodyId"]: "mcns_neuron" for r in rows})
    kinds.update({l: "fafb_type" for l in LETTERS})
    groups = {n: A41.GROUP_OF_KIND[k] for n, k in kinds.items()}
    if set(kinds) != set(nodes):
        raise SystemExit(f"[47] {sorted(set(kinds) ^ set(nodes))} — every node needs a kind")
    weights = {int(w) for w in pd.to_numeric(edges.weight)}
    if weights != {1}:
        raise SystemExit(f"[47] weights {sorted(weights)}: link width is only schematic while "
                         "every weight is 1")
    pos = double_claim_layout(rows)
    if set(pos) != set(nodes):
        raise SystemExit(f"[47] the layout covers {sorted(set(pos) ^ set(nodes))}")

    widest_label, widest_text = A41.measure_label_px(nodes, style["globalStyles"]["fontSize"],
                                                     tag="[47]")
    if GAP_X < widest_label + LABEL_AIR_PX:
        raise SystemExit(f"[47] GAP_X {GAP_X} px cannot hold the widest label ({widest_text!r} = "
                         f"{widest_label:.0f} px at "
                         f"{style['globalStyles']['fontSize']} px) plus {LABEL_AIR_PX} px of air "
                         "— the labels would touch, and the browser gate measures node boxes, "
                         "not text")
    print(f"[47] widest label {widest_text!r} = {widest_label:.1f} px at "
          f"{style['globalStyles']['fontSize']} px against GAP_X {GAP_X}")

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted(set(groups.values()))]
    want = {n: hues[groups[n]]["color"].lower() for n in nodes}
    print(f"[47] {SUBJECT}: {len(nodes)} nodes / {len(edges)} edges "
          f"({len(rows)} neurons x 2 letters + {len(rows)} type edges); claims "
          f"{ {k: len(v) for k, v in claimed_by_letter.items()} }; all four named by both letters")
    print(f"[47] style: { {g: h['color'] + '@' + str(h['opacity']) for g, h in hues.items()} }, "
          f"edge base {style['edge']['baseColor']} @ {style['edge']['baseOpacity']} claimed / "
          f"@ {UNCLAIMED_OPACITY} valid-only")

    work = WORK_ROOT / f"plot-network_5thslnv-lnd6-double-claim_{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-5thslnv-lnd6-double-claim")
    if args.dry_run:
        print(f"[47] would write {out_csv}")
        print(f"[47] would render -> {work}/{work.name}_network.html, bake the two edge classes, "
              f"file the view as {out_html}")
        print(f"[47] record -> {record.relative_to(be.PROJECT)}")
        return 0

    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[47] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a "
                         "filed export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[47] wrote {out_csv.relative_to(be.PROJECT)} ({len(edges)} edges, "
              f"sha256 {sha256(out_csv)[:12]})")
    else:
        print(f"[47] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[47]")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[47]")
    estyles, eclass = edge_styles_for(drawn, rows, style)
    if len(estyles) != len(edges) or len(set(eclass)) != len(edges):
        raise SystemExit(f"[47] the rendered edges do not map one-to-one onto the list "
                         f"({len(estyles)} styles for {len(edges)} edges) — the endpoint keying "
                         "is not exhaustive")
    A41.bake_view_state(drawn, nodes, pos, kinds, style, len(edges), solve_zoom(
        pos, style["node"]["width"], style["node"]["height"]), GRAPH_NAME, tag="[47]",
        groups=groups, edge_styles=estyles)

    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[47] the filed view does not match what the renderer drew")

    # gate 8: the two edge classes survive into what the viewer PAINTS
    measured = (A41.gate_view(out_html, pos, want, hues, tag="[47]")
                if not args.no_browser_gate else None)
    painted = {}
    if measured:
        for e in measured["edges"]:
            painted.setdefault(("".join(str(e["color"]).split()), round(float(e["op"]), 2)), 0)
            painted[("".join(str(e["color"]).split()), round(float(e["op"]), 2))] += 1
        want_base = "rgb(%s)" % ",".join(re.findall(r"\d+", style["edge"]["baseColor"]))
        bad = {k: v for k, v in painted.items() if k[0] != want_base}
        if bad:
            raise SystemExit(f"[47] the viewer paints an edge in a colour the style file does "
                             f"not give ({bad}) — both classes must share the base colour")
        if len(painted) != 2 or sorted(painted.values()) != [4, 8]:
            raise SystemExit(f"[47] expected two painted edge styles in a 4 faint / 8 solid split "
                             f"(4 valid-only; 4 claimed + 4 type edges), measured {painted}")
        kinds_count = Counter(eclass.values())
        if dict(kinds_count) != {"type": 4, "claimed": 4, "valid only": 4}:
            raise SystemExit(f"[47] the rendered edges are not 4 type + 4 claimed + 4 valid-only: "
                             f"{dict(kinds_count)}")

    manifest = {
        "script": "analysis/47_5thslnv_lnd6_double_claim_network.py",
        "stamp": args.stamp,
        "subject_type": SUBJECT,
        "letters": list(LETTERS),
        "basis": "the four neurons 15's table names for BOTH letters, split 2 + 2 by 03's "
                 "curated double-claim assignment and published as 16.custom_annotation / "
                 "26.settled_type — the figure draws the all-valid union AND the claim, which is "
                 "the distinction AGENTS §9 exists for",
        "inputs": {
            "pairs_15": {"path": str(PAIRS_15.relative_to(be.PROJECT)), "sha256": sha256(PAIRS_15),
                         "claimed_by_letter": claimed_by_letter},
            "roster_16": {"path": str(ROSTER_16.relative_to(be.PROJECT)),
                          "sha256": sha256(ROSTER_16)},
            "table_26": {"path": str(TABLE_26.relative_to(be.PROJECT)),
                         "sha256": sha256(TABLE_26),
                         "claims_re_measured": int((table.mapper_status == "claimed").sum())},
            "curated": {"path": str(CURATED.relative_to(be.PROJECT)), "sha256": sha256(CURATED),
                        "evidence_runs": sorted({r["evidence_run"] for r in rows})},
        },
        "gates": {
            "ids_set_equal_26_16_15_curation": sorted(r["bodyId"] for r in rows),
            "every_neuron_named_by_both_letters": True,
            "claim_partition_2_plus_2": {k: len(v) for k, v in claimed_by_letter.items()},
            "settlement_agrees_four_ways": {r["bodyId"]: r["claimed"] for r in rows},
            "other_letter_valid_but_unclaimed": {r["bodyId"]: r["unclaimed"] for r in rows},
            "letters_in_section_0": sorted(set(LETTERS) & A41.fafb_clock_types()),
            "claims_still_204": int((table.mapper_status == "claimed").sum()),
            "no_disposition_token_on_this_type": True,
            "weights": sorted(weights),
            "edge_classes_painted": ([{"color": c, "opacity": o, "edges": n}
                                      for (c, o), n in sorted(painted.items())]
                                     or "browser gate skipped"),
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"],
                           "unclaimed_edge_opacity": UNCLAIMED_OPACITY},
        "edge_style_keying": "by the RENDERED edge's endpoints read back from the payload, not by "
                             "the edge-list row order (vispath reorders: measured on 42's view, "
                             "edge_0 is 103556 -> s-CPDN3A while CSV row 0 is CB4091 -> 18681)",
        "authored_layout": {
            "rule": "three bands as 41 draws them: the male-CNS type on top, its four neurons in a "
                    "row ordered by the letter that claims them, and each letter under the mean x "
                    "of the two neurons it claims",
            "gap_x_px": GAP_X, "band_y_px": BAND_Y, "reference_canvas": REF_CANVAS,
            "reference_margin_px": REF_MARGIN, "zoom_floor": ZOOM_FLOOR,
            "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges), "kinds": kinds, "groups": groups,
                  "edge_classes": eclass,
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
        "superseded": superseded,
        "caveats": [
            "the crossing faint edges are the mapper's ALL-VALID union, not claims: only the 4 "
            "solid edges are adopted, and 26's claim count stays 204 (gate 6). Say 'the mapping "
            "claims 2 of the 4 for each letter' and 'named both for all 4' — never one number "
            "for both (AGENTS §9)",
            "the settlement (which letter claims which neuron) is 03's curation from the cited "
            "profiling run, not a mapper verdict; the run name is in every row's hover through "
            "the manifest",
            "every weight is 1, so link width is schematic and no flow quantity may be read off",
            "colour is dataset side (MCNS blue / FAFB orange) as in 41/42; the two edge classes "
            "share the style file's single base colour and differ only in opacity, because no "
            "file gives a third edge a claim to stand on",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[47] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size / 1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    print(f"[47] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[47] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
