#!/usr/bin/env python
"""42 — the expanded `CB4091` / `SMP217` allocation as an edge list and a Net-Viz network.

Question
    `26` published `MCNS_validated_245.csv` with 26 rows whose `mapper_status` is `route_added`:
    the male-CNS neurons no FAFB clock flow reaches at all, whose FAFB letter therefore comes from
    `24`'s s-CPDN3 allocation rather than from a mapping claim. `41` drew the one `type` name whose
    split the mapping DOES claim (`SMP227`). This run draws the other side of the same table —
    `CB4091` (20 neurons) and `SMP217` (6) — from the `settled_type` column alone, with no rival
    frame drawn (the user's decision of 2026-10-06: "based on the settled_type column, without
    rivals"; the allocation's grade stays in the hover).

Inputs (all read, none written by this script)
    `data/clock_validated_expanded/MCNS_validated_245.csv`  the published table — the list's only
        source of letters (`settled_type`, which on these 26 rows equals `custom_annotation`).
    `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv`  `23`'s route population,
        whose `route_added` ids must be the same 26.
    `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv`
        `25`'s pack table — `fafb_type_by_window_rule` is the third reading of each letter.
    `records/2026-10-05_type_mapper-mcns-validated-245/run_manifest.json`  `26`'s manifest, whose
        `graded_rows` is the only place the ready/hold grade lives (the CSV has no room for it).
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's axiom, re-derived.
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json`  the style source.

Outputs (the folder the user named for `41`, so the three files read as one family)
    `data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv`      52 edges / 31 nodes
    `data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network.html` the view
    `data/raw/network_scenes/plot-network_expanded-cpdn3_<stamp>/`            the working render
    `records/<date>_<producer>-expanded-cpdn3-network/{run_manifest.json, record.md,
        provenance.json}`

Backend — shared with `41`, never copied
    `analysis/41_smp227_validated_network.py` is imported and its `read_style_state`,
    `render_network` (DROCAT's `vispath_pkg.VisualizePath` headless), `gate_payload`,
    `bake_view_state` (§2.20's `tier_ladders_render.apply_on_load`) and `gate_view` (headless
    Chrome over the filed bytes) are called here. Two render paths would drift.

Gates (each refuses rather than drawing something plausible)
    1. the 26 rows are `26`'s `route_added` set — set-equal to the table, to `23`'s population and
       to `26`'s manifest `graded_rows` keys, with the per-type census 20 / 6;
    2. every neuron→letter edge equals `settled_type` AND `custom_annotation` AND `25`'s
       `fafb_type_by_window_rule` — the three files must say one letter, because the figure cites
       all three;
    3. it is still not a claim: `fafb_mapped_type` and `match_annotation` empty on all 26, and the
       table's claim count re-measured at 204 after the derivation;
    4. the three letters are §0 `circadian_clock` types, re-derived from the index;
    5. the grade is carried, not invented: ready 12 / hold 14, and the `hold` set must equal the
       `frames_agree == DISAGREE` set (measured identical today — an identity, not a coincidence
       to be assumed by the next reader);
    6. every weight is 1 → link width is schematic (`09`/`41`'s caveat);
    7. the rendered payload and the browser view, both imported from `41`.

Usage
    python analysis/42_expanded_cpdn3_network.py [--stamp NAME] [--dest-dir PATH]
        [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import math
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

VALIDATED = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
POPULATION = be.TYPE_MAPPING / "FAFB-to-MCNS/MCNS_clock_route_population_245.csv"
PACK = be.PROCESSED / "MCNS_candidate_CB4091_SMP217_map_back_FAFB/CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv"
MANIFEST_26 = be.RECORDS / "2026-10-05_type_mapper-mcns-validated-245/run_manifest.json"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "CB4091_SMP217_validated_edgelist.csv"
HTML_NAME = "MCNS_validated_CB4091_SMP217_network.html"
WORK_ROOT = be.RAW / "network_scenes"

SUBJECTS = ("CB4091", "SMP217")
EXPECT_CENSUS = {("CB4091", "s-CPDN3C"): 14, ("CB4091", "s-CPDN3D"): 6, ("SMP217", "s-CPDN3A"): 6}
EXPECT_GRADES = {"ready": 12, "hold": 14}

#: The authored arrangement: one row per (male-CNS type, published letter), the type name in a
#: left column and the letter in a right column. `41` keeps the template's own default 90 px
#: inter-node gap because its six neurons fit at zoom 1; here the widest row is 14, and at 90 px
#: the fit zoom comes out 0.72 (an 8 px label drawn at 5.8 px), so the gap is tightened to 70 px —
#: 25 px of air between two 45 px boxes — which lifts the fit to 0.85 and the label to 6.8 px.
#: ROW_Y and SIDE_DX are chosen for this figure's three rows and two side columns.
GAP_X = 70
ROW_Y = 300
SIDE_DX = 230
#: `41`'s measured canvas at a 1600x1000 window — the reference the zoom is solved against, then
#: re-measured against the real canvas by gate 7.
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


A41 = load_41()


def read_rows() -> tuple:
    """The 26 route_added rows, with the three-way letter agreement gated before anything uses it."""
    table = pd.read_csv(VALIDATED, dtype=str).fillna("")
    pop = pd.read_csv(POPULATION, dtype=str).fillna("")
    pack = pd.read_csv(PACK, dtype=str).fillna("")
    man26 = json.loads(MANIFEST_26.read_text(encoding="utf-8"))
    graded = man26["graded_rows"]

    rows = table[table.mapper_status == "route_added"].copy()
    if set(rows.type) != set(SUBJECTS):
        raise SystemExit(f"[42] route_added names {sorted(set(rows.type))}, not {list(SUBJECTS)}")
    ids = set(rows.bodyId)
    if ids != set(pop[pop.mapper_status == "route_added"].bodyId):
        raise SystemExit(f"[42] 23's population disagrees: "
                         f"{sorted(ids ^ set(pop[pop.mapper_status == 'route_added'].bodyId))[:6]}")
    if ids != set(graded):
        raise SystemExit("[42] 26's manifest grades a different set: "
                         f"{sorted(ids ^ set(graded))[:6]}")
    if len(rows) != 26 or Counter(rows.type) != Counter({SUBJECTS[0]: 20, SUBJECTS[1]: 6}):
        raise SystemExit(f"[42] census is {len(rows)} rows / {dict(Counter(rows.type))} — "
                         "expected 26 = CB4091 20 + SMP217 6")

    pack_letter = dict(zip(pack.bodyId, pack.fafb_type_by_window_rule))
    if set(pack_letter) != ids:
        raise SystemExit("[42] 25's pack table covers a different set of neurons")
    off = {b: (r.settled_type, r.custom_annotation, pack_letter[b])
           for b, r in zip(rows.bodyId, rows.itertuples())
           if not (r.settled_type == r.custom_annotation == pack_letter[b])}
    if off:
        raise SystemExit(f"[42] the three files do not settle one letter for: {off}")
    if (rows.fafb_mapped_type != "").any() or (rows.match_annotation != "").any():
        raise SystemExit("[42] a route_added row carries a mapper value — these 26 are reached by "
                         "no FAFB clock flow, which is the whole point of the figure (§9)")
    claims = int((table.mapper_status == "claimed").sum())
    if claims != 204:
        raise SystemExit(f"[42] the table now claims {claims}, not 204 — the derivation may not "
                         "move a claim count")

    fafb_types = A41.fafb_clock_types()
    letters = set(rows.settled_type)
    if not letters <= fafb_types:
        raise SystemExit(f"[42] letters outside §0's clock types: {sorted(letters - fafb_types)}")

    grades = {b: graded[b]["adopt"] for b in rows.bodyId}
    if Counter(grades.values()) != Counter(EXPECT_GRADES):
        raise SystemExit(f"[42] grade census {dict(Counter(grades.values()))} is not "
                         f"{EXPECT_GRADES}")
    hold = {b for b, g in grades.items() if g == "hold"}
    dis = {b for b, v in graded.items() if v["frames_agree"] == "DISAGREE"}
    if hold != dis:
        raise SystemExit(f"[42] hold and DISAGREE are no longer the same neurons: "
                         f"{sorted(hold ^ dis)[:6]} — re-read 26's limits before quoting a grade")
    return rows, grades, table


def build_edges(rows: pd.DataFrame, grades: dict, group_of: dict) -> pd.DataFrame:
    """source,target,weight + the group and hover columns, ordered deterministically."""
    letter_count = Counter(rows.settled_type)
    order = rows.assign(_s=[SUBJECTS.index(t) for t in rows.type]).sort_values(
        ["_s", "settled_type", "bodyId"], key=lambda c: (c.astype(int) if c.name == "bodyId"
                                                         else c))
    out = []
    for r in order.itertuples():
        instance = f"instance:{r.instance}"
        grade = f"grade:{grades[r.bodyId]}"
        out.append({"source": r.type, "target": r.bodyId, "weight": 1,
                    "source_group": group_of[r.type], "target_group": group_of[r.bodyId],
                    "edge info": f"male-CNS type {r.type}; {grade}",
                    "source info": "volume:male-cns:v1.0",
                    "target info": instance})
        out.append({"source": r.bodyId, "target": r.settled_type, "weight": 1,
                    "source_group": group_of[r.bodyId],
                    "target_group": group_of[r.settled_type],
                    "edge info": f"basis:24 window rule; {grade}",
                    "source info": instance,
                    "target info": f"FAFB clock type:yes; settled here:"
                                   f"{letter_count[r.settled_type]}"})
    return pd.DataFrame(out)


def expanded_layout(rows: pd.DataFrame) -> dict:
    """One origin-centred row per (male-CNS type, published letter)."""
    groups: dict[tuple, list[str]] = {}
    for r in rows.itertuples():
        groups.setdefault((r.type, r.settled_type), []).append(r.bodyId)
    ordered = sorted(groups, key=lambda k: (SUBJECTS.index(k[0]), k[1]))
    widest = max(len(groups[k]) for k in ordered)
    half_row = (widest - 1) * GAP_X / 2
    pos: dict[str, dict] = {}
    rows_y: dict[str, list[float]] = {}
    for i, key in enumerate(ordered):
        y = (i - (len(ordered) - 1) / 2) * ROW_Y
        for j, b in enumerate(sorted(groups[key], key=int)):
            pos[b] = {"x": j * GAP_X - half_row, "y": y}
        pos[key[1]] = {"x": half_row + SIDE_DX, "y": y}
        rows_y.setdefault(key[0], []).append(y)
    for subject, ys in rows_y.items():
        pos[subject] = {"x": -half_row - SIDE_DX, "y": sum(ys) / len(ys)}
    return pos


def solve_zoom(pos: dict, node_w: int, node_h: int) -> float:
    """Fit the authored box into the reference canvas, and refuse if labels would go unreadable."""
    xs = [p["x"] for p in pos.values()]
    ys = [p["y"] for p in pos.values()]
    wide = (max(xs) - min(xs)) + node_w
    high = (max(ys) - min(ys)) + node_h
    zoom = min((REF_CANVAS[0] - 2 * REF_MARGIN) / wide,
               (REF_CANVAS[1] - 2 * REF_MARGIN) / high, 1.0)
    if zoom < ZOOM_FLOOR:
        raise SystemExit(f"[42] the authored box is {wide:.0f}x{high:.0f} model px, which needs "
                         f"zoom {zoom:.2f} to sit inside {REF_CANVAS} — below the "
                         f"{ZOOM_FLOOR} floor at which an 8 px label stops being readable. "
                         "Split the figure or shorten a row; do not lower the floor.")
    # Truncate, never round up: rounding to 4 dp pushed the real fit from
    # 0.84806 to 0.8481 and the gate then refused a figure that just fitted.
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

    style = A41.read_style_state(A41.STYLE_STATE)
    hues = style["hues"]
    rows, grades, table = read_rows()

    kind = {}
    body_ids = set(table.bodyId)
    fafb_types = A41.fafb_clock_types()
    for r in rows.itertuples():
        for node in (r.type, r.bodyId, r.settled_type):
            kind[node] = A41.classify(node, set(table.type), body_ids, fafb_types)
    group_of = {n: A41.GROUP_OF_KIND[k] for n, k in kind.items()}
    edges = build_edges(rows, grades, group_of)
    nodes = sorted(set(edges.source) | set(edges.target))
    pos = expanded_layout(rows)
    if set(pos) != set(nodes):
        raise SystemExit(f"[42] the layout covers {sorted(set(pos) ^ set(nodes))} — every node "
                         "needs a position")
    zoom = solve_zoom(pos, style["node"]["width"], style["node"]["height"])

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted({group_of[n] for n in nodes})]
    want = {n: hues[group_of[n]]["color"].lower() for n in nodes}
    census = Counter((r.type, r.settled_type) for r in rows.itertuples())
    if dict(census) != {k: v for k, v in census.items()} or dict(census) != EXPECT_CENSUS:
        raise SystemExit(f"[42] the letter census is {dict(census)}, not {EXPECT_CENSUS}")
    print(f"[42] {len(nodes)} nodes / {len(edges)} edges from settled_type; census {dict(census)}; "
          f"grades {dict(Counter(grades.values()))}; zoom {zoom} for a {REF_CANVAS} reference canvas")

    work = WORK_ROOT / f"plot-network_expanded-cpdn3-{SUBJECTS[0].lower()}-{SUBJECTS[1].lower()}_" \
                       f"{args.stamp}"
    record = be.new_record(f"{be.PRODUCER}-expanded-cpdn3-network")

    if args.dry_run:
        print(f"[42] would write {out_csv}")
        print(f"[42] would render -> {work}/{work.name}_network.html and file the view as "
              f"{out_html}")
        print(f"[42] record -> {record.relative_to(be.PROJECT)}")
        return 0

    # the list first: it is the artifact the figure is a drawing of, and it must be byte-stable
    blob = edges.to_csv(index=False, lineterminator="\n")
    if out_csv.is_file() and out_csv.read_text(encoding="utf-8") != blob:
        raise SystemExit(f"[42] {out_csv} already holds DIFFERENT bytes — §3 forbids editing a "
                         "filed export in place; move it aside first")
    if not out_csv.is_file():
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        out_csv.write_text(blob, encoding="utf-8")
        print(f"[42] wrote {out_csv.relative_to(be.PROJECT)} "
              f"({len(edges)} edges, sha256 {sha256(out_csv)[:12]})")
    else:
        print(f"[42] {out_csv.name} unchanged — the derivation is deterministic")

    drawn = A41.render_network(frame, declared, style, work, tag="[42]")
    got = A41.gate_payload(drawn, nodes, len(edges), want, style, tag="[42]")
    A41.bake_view_state(drawn, nodes, pos, kind, style, len(edges), zoom,
                        "expanded-cpdn3", tag="[42]")

    # Keep only the newest generation of this view family (the user's rule of 2026-10-07).
    superseded = A41.archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[42] the filed view does not match what the renderer drew")

    measured = (A41.gate_view(out_html, pos, want, hues, tag="[42]")
                if not args.no_browser_gate else None)

    manifest = {
        "script": "analysis/42_expanded_cpdn3_network.py",
        "stamp": args.stamp,
        "subjects": list(SUBJECTS),
        "basis": "MCNS_validated_245.csv rows whose mapper_status is 'route_added', read on "
                 "settled_type only — the rival (male-CNS-internal) frame is NOT drawn, per the "
                 "user's decision of 2026-10-06",
        "inputs": {
            "published_table": {"path": str(VALIDATED.relative_to(be.PROJECT)),
                                "sha256": sha256(VALIDATED)},
            "route_population_23": {"path": str(POPULATION.relative_to(be.PROJECT)),
                                    "sha256": sha256(POPULATION)},
            "pack_mapping_25": {"path": str(PACK.relative_to(be.PROJECT)),
                                "sha256": sha256(PACK)},
            "manifest_26": {"path": str(MANIFEST_26.relative_to(be.PROJECT)),
                            "sha256": sha256(MANIFEST_26),
                            "graded_rows": len(grades)},
        },
        "gates": {
            "ids_set_equal_across_23_25_26": True,
            "letter_three_way_agreement": "settled_type == custom_annotation == 25's "
                                          "fafb_type_by_window_rule on all 26",
            "claims_still_204": int((table.mapper_status == "claimed").sum()),
            "fafb_mapped_type_and_match_annotation_empty_on_26": True,
            "letters_in_section_0": sorted({r.settled_type for r in rows.itertuples()}),
            "grade_census": dict(Counter(grades.values())),
            "hold_equals_disagree": True,
            "weights": sorted({int(w) for w in edges.weight}),
            "letter_census": {f"{t} {l}": n for (t, l), n in sorted(census.items())},
        },
        "style_source": style["source"],
        "style_imported": {"group_hues": hues, "node_geometry": style["node"],
                           "edge_base": style["edge"], "global_styles": style["globalStyles"]},
        "authored_layout": {
            "rule": "one row per (male-CNS type, published letter), ordered CB4091 s-CPDN3C, "
                    "CB4091 s-CPDN3D, SMP217 s-CPDN3A; the type name in a left column at the mean "
                    "height of its own rows, the letter in a right column on its row",
            "gap_x_px": GAP_X, "row_y_px": ROW_Y, "side_dx_px": SIDE_DX,
            "reference_canvas": REF_CANVAS, "reference_margin_px": REF_MARGIN,
            "zoom_solved": zoom, "zoom_floor": ZOOM_FLOOR,
            "effective_label_px_at_authored_zoom": round(
                style["globalStyles"]["fontSize"] * zoom, 2),
            "positions": pos,
        },
        "graph": {"nodes": len(nodes), "edges": len(edges),
                  "kinds": kind, "groups": group_of,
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
            "these 26 are reached by NO FAFB clock flow: the letters are 24's working allocation, "
            "not claims, and male-CNS claims stay 204 (AGENTS.md §9)",
            "every weight is 1, so link width is schematic and no flow quantity may be read off",
            "colour is dataset side (MCNS blue / FAFB orange), as in 41 and the style file; the "
            "type name and its neurons share the blue and are told apart by label and row",
            "14 of the 26 are graded hold by 26's manifest and the male-CNS-internal frame points "
            "elsewhere for exactly those 14 — visible in the hover, deliberately not drawn",
            "24 ran on a dirty DROCAT tree, so this is a working figure, not a quotable one",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[42] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size / 1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    print(f"[42] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[42] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
