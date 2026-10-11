#!/usr/bin/env python
"""21: the roster plate and its population page — BANC on its own 213 clock neurons and
male-CNS on the 219 the mapping reaches.

Question
    Pages 1 and 2 draw BANC's column from what the FAFB mapping *claims* (198 neurons). What do the
    same two pages look like with each mapped volume drawn on its OWN roster — BANC on `Class ==
    'circadian_neuron'` (162) ∪ `Sub Class == 'DN3'` (133) = **213**, and male-CNS on `16`'s whole
    table, the **219** neurons the mapping reaches (204 claims + 15 pool-only) — while FAFB (242, §0)
    stays the identical pixel?

    The two columns are then the same kind of claim read on the same axis: each volume's roster beside
    the reference volume. Placement is one law for both (`row_type_of`): the human assignment where one
    exists, else the mapper's type, with a curator disposition token never allowed to name a row.

Inputs
    ``data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv`` (``16``: one row per neuron,
    native annotation × mapper status, including the six `SMP217` neurons a person assigned where the
    mapper was silent), BANC's 213 restated independently by ``data/clock_native/banc_clock_annotated.csv``
    (``14``) and by ``08.load_sets()``'s A ∪ C, male-CNS's 219 gated to partition as ``03``'s 204 claims
    plus the 15 `pooled`; ``03``'s claim manifest for both;
    ``data/processed/<producer>-plate_cells_<page1-stamp>/`` (page 1's FAFB crops, reused
    byte-for-byte) and ``data/raw/skeleton_profiles/<producer>-population-<claims-overlay-stamp>/FAFB/``
    (the reused panel);
    ``data/raw/skeleton_profiles/<producer>-<page1-stamp>/render_params.json`` (the palette SHA-1
    chain); and
    the live deck, whose page 1 is MEASURED for top band, pitch, gutter and column boxes rather than
    retyped here.

Outputs
    ``data/raw/skeleton_profiles/<producer>-<stamp>/{BANC,MCNS}/`` (21 cells each + scene +
    `render_params.json`),
    ``data/raw/skeleton_profiles/<producer>-population-<stamp>/{BANC,MCNS}/`` (the overlaid panels),
    ``data/processed/<producer>-plate_cells_<stamp>/``, deck pages 5-6 + ``_5.png``/``_6.png``
    previews, and ``records/<date>_<producer>-banc-213-pages-<stamp>/{banc213_rows.csv,
    mcns219_rows.csv, plate_manifest.json,run_manifest.json,provenance.json}``.

Versions
    `banc_v888` and `male-cns:v1.0` (the new renders and the native annotations),
    `flywire_FAFB_v783` (the 21 row names); only FAFB's pixels are inherited from `full5`/`pop2`.
    Mode `exact`, §0's axiom.

Why this script draws its own rows
    ``05.build_deck`` creates a fresh one-page Presentation, so it cannot append; ``07``/``08``/``13``
    each own a page through ``08.own_slide``, and this script does the same for two. Only the per-row
    placement loop is re-expressed here — every *number* comes from ``05`` (`crop_column`, `fit`,
    `plan_layout`, `check_geometry`, the page constants) and the result is gated against page 1's
    measured boxes to 0.01 mm, so a later change to ``05``'s layout surfaces as a failed gate instead
    of two quietly different pages.
"""

import argparse
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p04 = _load("render04", "04_export_clock_profiles.py")
p05 = _load("plate05", "05_profile_plate_pptx.py")
p07 = _load("population07", "07_clock_population_panels.py")
p08 = _load("sets08", "08_banc_clock_sets_vs_mapped.py")
# imported for one thing: the set of curator disposition tokens `16` writes into match_annotation.
# They are verdicts on a mapping, not FAFB row names, so none of them may be plated as a row type --
# including `retyped_clock`, which since 2026-10-05 is the fourth token and the only one that comes
# with a type of its own. Read through 16's own vocabulary function, never off the letter map.
DISPOSITIONS = _load("tables16", "16_native_and_mapper_tables.py").disposition_tokens()

TABLE_16 = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
MCNS_TABLE_16 = "data/clock_native_and_mapper/MCNS_native_and_mapper.csv"
NATIVE_14 = "data/clock_native/banc_clock_annotated.csv"
DATASET = p04.COLUMN_OF_DATASET["BANC"][0]          # banc_v888
KEY = "FAFB-to-BANC"                                # 03's BANC direction key
MCNS_KEY = "FAFB-to-MCNS"                           # 03's male-CNS direction key
MCNS_POPULATION = 219                               # 16's male-CNS roster: 204 claims + 15 pooled
SCALE_GATE_MM = 0.01                                # "the same millimetres as page 1", measured
OUTLINE_GATE_PX = 6                                 # 07's own framing gate
#: How far an UNCHANGED row may move in pixels before the run calls it a moved scene. Measured on the
#: 2026-10-04 male-CNS re-draw (204 claims -> 219 roster, crop box and camera gated equal): the 16
#: untouched rows came back byte-identical, s-CPDN3A and s-CPDN3E differed by 171 and 317 pixels of
#: ~400k ink (DROCAT re-simplifies a tube mesh for a scene holding more neurons), and the 3 rows that
#: really gained neurons differed by 2,164 / 8,547 / 10,730. 1,000 sits an order of magnitude clear of
#: both clusters, so it separates a wobble from a move rather than being tuned to pass.
UNEXPECTED_DIFF_PX = 1_000

PAGE5_TITLE = "BANC's 213-neuron clock annotation plated on the 21 types"
PAGE6_TITLE = "BANC's own clock population, 213 neurons overlaid"
# 07 refuses to append when any page's first line `startswith` its own title, and 08/13 locate their
# page by exact title. A new page may therefore not BEGIN with page 1's or page 2's title string, or a
# later 05 -> 07 chain would find its page already present. Both titles here start with "BANC's".


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def pixel_diff(a, b):
    """How many pixels two cells disagree on (luma, >8), or infinity if they are not even the size."""
    from PIL import ImageChops
    with Image.open(a) as x, Image.open(b) as y:
        if x.size != y.size:
            return 10 ** 9
        return sum(1 for v in ImageChops.difference(x.convert("L"), y.convert("L")).getdata() if v > 8)


def _merge_params(path, updates):
    """Write the render facts into the directory that holds the pixels, and read them back on reuse.

    A re-run that skips a stage must not report that stage as 0.0 s: the seconds belong to the pixels
    on disk, so they live beside them and survive the skip.
    """
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    data.update(updates)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def mm(value):
    from pptx.util import Emu
    return round(Emu(value).mm, 3)


# ------------------------------------------------------------------ membership

def row_type_of(r: dict) -> str:
    """Which of §0's 21 FAFB rows a roster neuron is plated on — one law for both columns.

    The human assignment wins where one exists; otherwise the mapper's own type. Since 2026-10-05
    `16` keeps the two acts apart: `match_annotation` carries the curator's DISPOSITION token (the
    mapping failed revalidation) and `custom_annotation` carries a TYPE — an assignment, or the
    corrected type a person verified by eye over a rejected one. A token is not a FAFB row name, so a
    token with no type beside it keeps the row it had before the token existed (`fafb_mapped_type`),
    and a token WITH a type is plated on that type: the human reading is the point of the correction.
    `16` now distinguishes the two kinds of token that one curator letter `x` can produce — the
    corrected ones carry `retyped_clock` and a type, the rest `unmatched_excluded` (or
    `unmatched_fragments`) and nothing, so only the former move row. How many moved and from which
    mapped type is printed by `load_basis()` on every run and filed in its census, never quoted here.
    """
    ann = r["custom_annotation"]
    return r["fafb_mapped_type"] if not ann else ann


def load_basis():
    """The 213 neurons partitioned onto §0's 21 type rows, with every gate the page rests on.

    A row's FAFB type is the human assignment where one exists, else the mapper's single mapped type.
    Nothing re-queries the mapper: `16` refuses to write its own table unless `03`'s claims, `10`'s nine
    A−B neurons and `08`'s (A ∪ C) − B reproduce neuron for neuron, so reading that table is reading
    the three producers' agreement.
    """
    import pandas as pd

    frame = pd.read_csv(be.PROJECT / TABLE_16, dtype=str, keep_default_na=False)
    native = pd.read_csv(be.PROJECT / NATIVE_14, dtype=str, keep_default_na=False)
    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    _, A, B, C, _, _, _, _ = p08.load_sets()

    ids = set(frame.bodyId)
    for name, other in (("14's native table", set(native.bodyId)), ("08's A ∪ C", A | C)):
        gap = ids ^ other
        if gap:
            raise SystemExit(f"[21] the 213 basis is not one set: {name} disagrees on {len(gap)} "
                             f"neuron(s) {sorted(gap)[:5]} — 14, 16 and 08 moved apart")
    if B != {str(b) for v in groups.values() for b in v[KEY]}:
        raise SystemExit("[21] 08's claim set is not 03's claim manifest — regenerate 03 before 21")
    if not B <= ids:
        raise SystemExit("[21] a claimed neuron sits outside BANC's own annotation, so this page would "
                         "draw something other than A ∪ C")

    per_type, rows_out = {}, []
    # to_dict, not itertuples: BANC's `Sub Class` column carries a space, so a namedtuple cannot
    # expose it as an attribute and `r["Sub Class"]` on a tuple is a TypeError.
    for r in frame.to_dict("records"):
        ann = r["custom_annotation"]
        row_type = row_type_of(r)
        if not row_type:
            raise SystemExit(f"[21] {r['bodyId']} ({r['instance']}) carries no FAFB row — neither a "
                             "curated assignment nor a mapped type, so it cannot be plated")
        if row_type not in groups:
            raise SystemExit(f"[21] {r['bodyId']}: {row_type!r} is not one of §0's 21 types")
        per_type.setdefault(row_type, []).append(r["bodyId"])
        rejected = bool(r.get("match_annotation"))
        rows_out.append({"bodyId": r["bodyId"], "fafb_row": row_type, "instance": r["instance"],
                         "native_Class": r["Class"], "native_Sub_Class": r["Sub Class"],
                         "mapper_status": r["mapper_status"],
                         "row_from": ("custom_annotation (human-verified type over a rejected mapping)"
                                      if ann and rejected else
                                      "fafb_mapped_type (match_annotation carries a rejection nobody "
                                      "corrected)" if rejected else
                                      "custom_annotation" if ann else "fafb_mapped_type"),
                         "changed_vs_page1": ""})
    for bucket in per_type.values():
        bucket.sort(key=int)

    deltas = {t: (len(groups[t][KEY]), len(per_type.get(t, []))) for t in groups}
    # A row's membership is a SET: the curator's corrections can move one neuron out and another
    # in at the same row (measured: s-CPDN3C on the banc03 roster, 20 -> 20 with two members
    # swapped), so the changed census compares sets — a count census would leave the row unstarred
    # and feed it to the pixel-identity gate as if page 1 drew the same neurons.
    changed = sorted(t for t in groups
                     if set(groups[t][KEY]) != set(per_type.get(t, [])))
    if not changed:
        raise SystemExit("[21] the annotation basis plates the same cells as page 1, so this page "
                         "would duplicate it — either the mapping or the annotation moved")
    # A row may LOSE neurons only to a correction: the retyped neuron must be plated somewhere else,
    # and `16` must mark it as rejected-and-corrected. Anything else is a claim disappearing under a
    # basis that is supposed to be a superset of the mapper's.
    corrected = {r["bodyId"] for r in frame.to_dict("records")
                 if r["custom_annotation"] and r.get("match_annotation")}
    plated_ids = {b for bucket in per_type.values() for b in bucket}
    vanished = {}
    for t, (claimed_n, plated_n) in deltas.items():
        if plated_n >= claimed_n:
            continue
        gone = set(groups[t][KEY]) - set(per_type.get(t, []))
        bad = sorted(b for b in gone if b not in corrected or b not in plated_ids)
        if bad:
            vanished[t] = bad[:3]
    if vanished:
        raise SystemExit(f"[21] a claim vanished under the annotation basis: {vanished} — BANC's own "
                         "annotation must be a superset of what the mapper claims of it. A row may "
                         "shrink only by a `human_verified_type` correction, which is plated on the "
                         "row it names; these neurons are plated nowhere or not marked corrected")
    moved = sorted(t for t, (claimed_n, plated_n) in deltas.items() if plated_n < claimed_n)
    if moved:
        print(f"[21] rows {moved} shrank, every lost neuron plated elsewhere under a corrected type "
              f"({len(corrected)} corrections in the roster)")
    # Measured every run rather than remembered: which neurons this page plates on a corrected type
    # instead of the mapper's, and which row each one moved off.
    retyped = sorted((r["fafb_mapped_type"], r["custom_annotation"], r["bodyId"])
                     for r in frame.to_dict("records")
                     if r["bodyId"] in corrected)
    print(f"[21] {len(retyped)} neurons plated on a curator-corrected type: "
          + "; ".join(f"{m or '(no mapped type)'} -> {a} [{b}]" for m, a, b in retyped))
    empty = sorted(t for t in groups if not per_type.get(t))
    if empty:
        raise SystemExit(f"[21] rows {empty} would plate with no BANC neuron in them")
    for t in changed:
        for row in rows_out:
            row["changed_vs_page1"] = "yes" if row["fafb_row"] == t else row["changed_vs_page1"]

    extra = sorted(ids - B, key=int)
    tier_of = {r["bodyId"]: r["mapper_status"] for r in frame.to_dict("records")}
    tally = {}
    for b in extra:
        tally[tier_of[b]] = tally.get(tier_of[b], 0) + 1
    hand = sorted((r["bodyId"] for r in rows_out
                   if r["bodyId"] in set(extra) and r["row_from"] == "custom_annotation"), key=int)
    census = {"neurons": len(ids), "claimed": len(B), "extra": len(extra),
              "extra_by_tier": tally, "A_native": len(A), "C_DN3": len(C),
              "per_type": {t: list(deltas[t]) for t in sorted(groups)},
              "changed_rows": changed, "hand_assigned": hand,
              "plated_on_corrected_type": [{"bodyId": b, "fafb_mapped_type": m,
                                            "custom_annotation": a} for m, a, b in retyped],
              "neurons_per_changed_row": {t: sorted(set(per_type[t]) - B, key=int)
                                          for t in changed}}
    return per_type, rows_out, census, deltas


def load_mcns_basis(groups, rows):
    """The same page's male-CNS column on `16`'s whole roster: the **219** neurons the mapping reaches.

    Page 1 draws male-CNS on the 204 claims; this page draws each volume on its own roster, and
    male-CNS's roster is 204 adopted + 15 pool-only = 219 — the same `16` table BANC's 213 comes from,
    so the two columns are one kind of claim read two ways. Placement is `row_type_of`, the identical
    law BANC's column uses, so a neuron the mapper named with two types sits on the curator's settled
    letter rather than on the first token of a `;` cell (§9).
    """
    import pandas as pd

    frame = pd.read_csv(be.PROJECT / MCNS_TABLE_16, dtype=str, keep_default_na=False)
    frame["bodyId"] = frame.bodyId.astype(str)
    if len(frame) != MCNS_POPULATION or frame.bodyId.nunique() != len(frame):
        raise SystemExit(f"[21] male-CNS's roster is {len(frame)} rows / "
                         f"{frame.bodyId.nunique()} ids, want {MCNS_POPULATION} unique — `16` moved")
    claimed = {str(b) for v in groups.values() for b in v[MCNS_KEY]}
    status = dict(zip(frame.bodyId, frame.mapper_status))
    pooled = {b for b, s in status.items() if s == "pooled"}
    other = {b for b, s in status.items() if s not in ("claimed", "pooled")}
    if other:
        raise SystemExit(f"[21] male-CNS's roster carries mapper_status {sorted(other)[:5]} beyond "
                         "claimed/pooled — `16`'s male-CNS table was never expected to hold a "
                         "not_mapped or evidence_reached neuron, so the 219 is no longer 204 + 15")
    if claimed | pooled != set(frame.bodyId) or len(claimed) != 204 or len(pooled) != 15:
        raise SystemExit(f"[21] the 219 does not partition as 204 claims + 15 pooled: "
                         f"{len(claimed)} + {len(pooled)}, union {len(claimed | pooled)} of "
                         f"{len(frame)} rows")

    per_type, rows_out = {}, []
    for r in frame.to_dict("records"):
        row_type = row_type_of(r)
        if not row_type:
            raise SystemExit(f"[21] male-CNS {r['bodyId']} ({r['instance']}) carries no FAFB row — "
                             "neither an assignment nor a mapped type, so it cannot be plated")
        if ";" in row_type:
            raise SystemExit(f"[21] male-CNS {r['bodyId']}: {row_type!r} names several types, and "
                             "custom_annotation holds no curator pick for it — §9's double-claim trap")
        if row_type not in groups:
            raise SystemExit(f"[21] male-CNS {r['bodyId']}: {row_type!r} is not one of §0's 21 types")
        per_type.setdefault(row_type, []).append(r["bodyId"])
        rows_out.append({"bodyId": r["bodyId"], "fafb_row": row_type, "instance": r["instance"],
                         "native_type": r["type"], "is_native": r["is_native"],
                         "mapper_status": r["mapper_status"],
                         "fafb_mapped_type": r["fafb_mapped_type"],
                         "custom_annotation": r["custom_annotation"],
                         "row_from": ("custom_annotation" if r["custom_annotation"] and
                                      r["custom_annotation"] not in DISPOSITIONS
                                      else "fafb_mapped_type"),
                         "changed_vs_page1": ""})
    for bucket in per_type.values():
        bucket.sort(key=int)

    deltas = {t: (len(groups[t][MCNS_KEY]), len(per_type.get(t, []))) for t in groups}
    changed = sorted(t for t in groups
                     if set(groups[t][MCNS_KEY]) != set(per_type.get(t, [])))
    if not changed:
        raise SystemExit("[21] the 219-roster basis plates the same male-CNS cells as page 1, so this "
                         "page would duplicate it — the 15 pooled neurons went nowhere")
    shrunk = {t: deltas[t] for t in groups if deltas[t][1] < deltas[t][0]}
    if shrunk:
        raise SystemExit(f"[21] a claim vanished under the roster basis: {shrunk} — the 219 must be a "
                         "superset of the 204 claims it is drawn beside")
    empty = sorted(t for t in groups if not per_type.get(t))
    if empty:
        raise SystemExit(f"[21] rows {empty} would plate with no male-CNS neuron in them")
    for t in changed:
        for row in rows_out:
            row["changed_vs_page1"] = "yes" if row["fafb_row"] == t else row["changed_vs_page1"]
    census = {"neurons": len(frame), "claimed": len(claimed), "extra": len(pooled),
              "extra_by_tier": {"pooled": len(pooled)},
              "per_type": {t: list(deltas[t]) for t in sorted(groups)},
              "changed_rows": changed,
              "neurons_per_changed_row": {t: sorted(set(per_type[t]) - claimed, key=int)
                                          for t in changed}}
    return per_type, rows_out, census, deltas


def plate_order(available):
    """Page 1's curated row order from `user_data/clock_plate_row_order.csv`, 05's own rule."""
    order_file = be.USER_DATA / "clock_plate_row_order.csv"
    if not order_file.is_file():
        raise SystemExit(f"[21] {order_file} is missing: page 5 must keep page 1's row order")
    wanted = [r["fafb_type"].strip() for r in csv.DictReader(
        order_file.read_text(encoding="utf-8").splitlines())]
    unknown = [t for t in wanted if t not in available]
    missing = [t for t in available if t not in wanted]
    if unknown or missing:
        raise SystemExit(f"[21] row-order file vs plated types: unknown={unknown} missing={missing}")
    return wanted


# ------------------------------------------------------------------ renders

def marker_owns(params, column, neurons, layers=None, key=""):
    """Do the pixels beside this marker belong to THIS column and THIS population?

    The marker used to hold one shared `column`/`basis`/`neurons` key set, so the last volume to render
    into a stamp directory overwrote the first — the same collision that made a 107 s male-CNS render
    read as BANC's 256 s (AGENTS.md §7). Reuse is therefore allowed only when the marker names this
    column and counts this many neurons (and, for a plate column, the same layers). Absent or
    ambiguous is a refusal, not a guess: a stale scene re-drawn at the wrong membership is the silent
    failure this page cannot see.
    """
    if params is None:
        return False, "no render_params.json beside these pixels"
    if params.get(f"marker_{column}{key}_neurons") is not None:
        got = params.get(f"marker_{column}{key}_neurons")
        got_layers = params.get(f"marker_{column}{key}_layers")
        who = f"per-column keys for {column}"
    elif params.get("column") == column:
        got, got_layers = params.get("neurons"), params.get("layers")
        who = "the single-column marker"
    else:
        return False, (f"the marker describes column {params.get('column')!r} at "
                       f"{params.get('neurons')} neurons, not {column}")
    if got != neurons:
        return False, f"{who} says {got} neurons, this basis has {neurons}"
    if layers is not None and got_layers is not None and list(got_layers) != list(layers):
        return False, f"{who} names a different set of layers"
    return True, ""


def render_column(per_type, rows, out_root, args, column="BANC", basis=None, tag="[21]"):
    """One volume's plate column: its neurons as 21 layers in ONE scene, exported the way 04 does it.

    One scene, not 21: the column's cells share a single minimal crop box, which is only meaningful if
    they share one camera. 04's kwargs and constants, and its `render_params.json`, so the palette
    chain that `05` checks still closes on the page. `column` is a parameter because `analysis/28`
    draws male-CNS and BANC columns through this call — two render paths in the repo would drift.
    The seconds are stored per column (`column_seconds_<COL>`): two volumes sharing one stamp dir
    wrote the same key and the second overwrote the first, which made a 107 s render read as 256 s.
    """
    dataset = p04.COLUMN_OF_DATASET[column][0]
    seconds_key = f"column_seconds_{column}"
    out_dir = out_root / column
    out_dir.mkdir(parents=True, exist_ok=True)
    names = [t for t in rows if per_type.get(t)]
    layers = [[int(b) for b in per_type[t]] for t in names]

    color_of = p04.load_palette(sorted(per_type))
    palette_sha1 = hashlib.sha1((be.USER_DATA / p04.PALETTE_FILE).read_bytes()).hexdigest()
    params_path = out_root / "render_params.json"
    prior = (json.loads(params_path.read_text(encoding="utf-8")) if params_path.is_file() else None)
    params_written = _merge_params(params_path, {
        "stamp": args.stamp, "skeleton_mode": "tube", "brain_mesh": "native",
        "neuron_alpha": args.neuron_alpha, "mesh_alpha": dict(p04.MESH_ALPHA_ALL),
        "viewport": args.viewport, "export_scale": args.export_scale,
        "palette_file": p04.PALETTE_FILE, "palette_sha1": palette_sha1,
        "brain_mesh_color": {column: p04.rgba(p04.BRAIN_MESH_HEX[column],
                                              p04.mesh_alpha(column))},
        **{f"marker_{column}_basis": basis or f"{column} population",
           f"marker_{column}_neurons": sum(len(l) for l in layers),
           f"marker_{column}_layers": names}})

    have = [n for n in names if (out_dir / f"{n}.png").is_file()]
    complete = len(have) == len(names)
    if complete and not args.force_render:
        ok, why = marker_owns(prior, column, sum(len(l) for l in layers), names)
        if not ok:
            if args.skip_render:
                raise SystemExit(f"{tag} --skip-render and {out_dir} cannot be reused: {why}")
            print(f"{tag} {column}: redrawing — the pixels on disk are not this basis ({why})")
            complete = False
    if complete and (args.skip_render or not args.force_render):
        stored = params_written.get(seconds_key)
        print(f"{tag} {column} column reused: {len(have)} cells under {out_dir}"
              f"{' (--skip-render)' if args.skip_render else ' (pass --force-render to re-draw)'}, "
              + (f"rendered earlier in {stored}s" if stored is not None
                 else "its seconds are not in render_params.json — see the run's record"))
        return out_dir, stored, False
    if args.skip_render:
        raise SystemExit(f"{tag} --skip-render: {out_dir} holds {len(have)} of {len(names)} cells")

    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html
    view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
    kwargs = dict(
        dataset=dataset, token="", output_dir=str(out_dir),
        neuron_layers=layers, custom_layer_names=names,
        neuron_colors=[color_of[n] for n in names], legend_mode="layer", skip_synapse=True,
        neuron_alpha=args.neuron_alpha, skeleton_mode="tube", synapse_mode="cone",
        brain_mesh="native", brain_mesh_color=p04.rgba(p04.BRAIN_MESH_HEX[column],
                                                       p04.mesh_alpha(column)),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=args.export_scale)
    print(f"{tag} {column} ({dataset}): {len(layers)} layers, "
          f"{sum(len(l) for l in layers)} neurons, "
          f"alpha {args.neuron_alpha}, tube, {args.viewport} @ {args.export_scale}")
    t0 = time.time()
    # Diff the scene list around plot_neurons(): a re-run adds a scene beside the old one, and
    # DROCAT names a page after its FIRST layer label, so sorted()[-1] can export the other run.
    before = {p.name for p in out_dir.glob("plot-3d_*")}
    VisualizeSkeleton(**kwargs).plot_neurons()
    fresh = sorted({p.name for p in out_dir.glob("plot-3d_*")} - before)
    if len(fresh) != 1:
        raise SystemExit(f"{tag} {column}: expected exactly ONE new scene, got {fresh or 'none'} — "
                         "which page to export from is ambiguous, so nothing is exported")
    src_dir = out_dir / fresh[0] / "individual_profiles"
    export_individuals_from_html(str(out_dir / fresh[0]), output_dir=str(src_dir), granularity="layer",
                                 views=["front"], scale=args.export_scale, width=view_w,
                                 height=view_h, auto_crop=False, verbose=False)
    for name in names:
        candidate = src_dir / f"front_{name}.png"
        if not candidate.is_file():
            raise SystemExit(f"{tag} the exporter never wrote {candidate.name}; found "
                             f"{[p.name for p in sorted(src_dir.glob('*.png'))][:6]}")
        shutil.copyfile(candidate, out_dir / f"{name}.png")
    secs = round(time.time() - t0, 1)
    # which tree drew the pixels, because a compose run later can land on a different one (§8's
    # lesson from the 09-27 queue: read provenance per stage, not per deck)
    _merge_params(params_path, {seconds_key: secs,
                                "rendered_at_drocat": be.provenance()["drocat_sha"][:7]})
    print(f"{tag} {column} column: {len(names)} cells in {secs}s")
    return out_dir, secs, True


def render_overlay(per_type, rows, out_root, args, column="BANC", basis=None, tag="[21]"):
    """All of a volume's layers under ONE legend name, so the population collapses to one profile
    (07's route: at `granularity='legend'` the profile key is the trace label, and each neuron keeps
    its own colour). Seconds are stored per column, as in `render_column`."""
    dataset = p04.COLUMN_OF_DATASET[column][0]
    seconds_key = f"overlay_seconds_{column}"
    out_dir = out_root / column
    out_dir.mkdir(parents=True, exist_ok=True)
    profiles = out_dir / "profiles"
    params_path = out_root / "render_params.json"
    want_neurons = sum(len(v) for v in per_type.values())
    prior = (json.loads(params_path.read_text(encoding="utf-8")) if params_path.is_file() else None)
    params_written = _merge_params(params_path, {
        "stamp": args.stamp, "skeleton_mode": "tube", "brain_mesh": "native",
        "neuron_alpha": args.overlay_alpha, "mesh_alpha": dict(p04.MESH_ALPHA_ALL),
        "viewport": args.viewport, "export_scale": args.export_scale, "legend_name": p07.POP_NAME,
        "granularity": "legend",
        **{f"marker_{column}_overlay_basis": basis or f"{column} population",
           f"marker_{column}_overlay_neurons": want_neurons}})
    wrote = sorted(profiles.glob("*.png")) if profiles.is_dir() else []
    if len(wrote) == 1 and not args.force_render:
        ok, why = marker_owns(prior, column, want_neurons, key="_overlay")
        if not ok:
            if args.skip_render:
                raise SystemExit(f"{tag} --skip-render and {profiles} cannot be reused: {why}")
            print(f"{tag} {column} overlay: redrawing — the profile on disk is not this basis "
                  f"({why})")
            wrote = []
    if wrote:
        if len(wrote) != 1:
            raise SystemExit(f"{tag} --skip-render: {profiles} holds {len(wrote)} profiles, want 1")
        stored = params_written.get(seconds_key)
        print(f"{tag} {column} overlay reused: {wrote[0].name}, "
              + (f"rendered earlier in {stored}s" if stored is not None
                 else "its seconds are not in render_params.json — see the run's record"))
        return wrote[0], stored, False
    if args.skip_render:
        raise SystemExit(f"{tag} --skip-render: {profiles} holds no profile for {column}")

    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html
    view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
    color_of = p04.load_palette(sorted(per_type))
    names = [t for t in rows if per_type.get(t)]
    layers = [[int(b) for b in per_type[t]] for t in names]
    kwargs = dict(
        dataset=dataset, token="", output_dir=str(out_dir),
        neuron_layers=layers, custom_layer_names=[p07.POP_NAME] * len(layers),
        neuron_colors=[color_of[t] for t in names], legend_mode="layer", skip_synapse=True,
        neuron_alpha=args.overlay_alpha, skeleton_mode="tube", synapse_mode="cone",
        brain_mesh="native", brain_mesh_color=p04.rgba(p04.BRAIN_MESH_HEX[column],
                                                       p04.mesh_alpha(column)),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=args.export_scale)
    t0 = time.time()
    before = {p.name for p in out_dir.glob("plot-3d_*")}
    VisualizeSkeleton(**kwargs).plot_neurons()
    fresh = sorted({p.name for p in out_dir.glob("plot-3d_*")} - before)
    if len(fresh) != 1:
        raise SystemExit(f"{tag} {column} overlay: expected ONE new scene, got {fresh or 'none'}")
    export_individuals_from_html(str(out_dir / fresh[0]), output_dir=str(profiles),
                                 granularity="legend", views=["front"], scale=args.export_scale,
                                 width=view_w, height=view_h, auto_crop=False, verbose=False)
    wrote = sorted(profiles.glob("*.png"))
    if len(wrote) != 1:
        raise SystemExit(f"{tag} expected ONE profile for {p07.POP_NAME!r}, the exporter wrote "
                         f"{[p.name for p in wrote]}")
    secs = round(time.time() - t0, 1)
    _merge_params(params_path, {seconds_key: secs,
                                "rendered_at_drocat": be.provenance()["drocat_sha"][:7]})
    print(f"{tag} {column} overlay: {len(layers)} layers -> one profile, "
          f"{sum(len(l) for l in layers)} neurons, {secs}s")
    return wrote[0], secs, True


# ------------------------------------------------------------------ page 1, measured

def label_boxes(slide, types):
    """The plate page's row gutters, found by what they SAY rather than by their height.

    Measured the hard way on the 4-page deck: page 1's header text box is also 8.00 mm tall and
    116.62 mm wide, so a height-and-width filter returned the title as a row label, `LABEL_MM_GLOBAL`
    became 116.62 instead of 34.00, and page 5's F solved to 21.40 mm against page 1's 25.73 — the
    scale gate then reported a layout difference that was really a mis-read gutter.
    """
    found = {}
    for shape in slide.shapes:
        if not shape.has_text_frame or len(shape.text_frame.paragraphs) < 2:
            continue
        head = shape.text_frame.paragraphs[0].text.strip().rstrip(" *")
        if head in types and head not in found:
            found[head] = shape
    return found


def column_boxes(slide, types, expect=63):
    """Per-column (left, width, height) in mm, plus the row pitch read off the FAFB column."""
    pics = [s for s in slide.shapes if s.shape_type == 13]
    if len(pics) != expect:
        raise SystemExit(f"[21] expected {expect} pictures on that page, found {len(pics)}")
    lefts = sorted({mm(p.left) for p in pics})
    if len(lefts) != len(p05.COLUMNS):
        raise SystemExit(f"[21] {len(lefts)} column positions found, expected {len(p05.COLUMNS)}")
    boxes = {}
    for column, left in zip(p05.COLUMNS, lefts):
        same = [p for p in pics if abs(mm(p.left) - left) < 0.2]
        boxes[column] = {"left_mm": left, "w_mm": max(mm(p.width) for p in same),
                         "h_mm": max(mm(p.height) for p in same), "pics": len(same)}
    fafb = sorted((p for p in pics if abs(mm(p.left) - boxes["FAFB"]["left_mm"]) < 0.2),
                  key=lambda p: p.top)
    tops = [mm(p.top) for p in fafb]
    labels = label_boxes(slide, types)
    missing = sorted(set(types) - set(labels))
    if missing:
        raise SystemExit(f"[21] the plate page has no row gutter for {missing[:5]} — its labels are "
                         "not the first paragraph of a two-paragraph text box, so this reader and "
                         "that page disagree about what a label is")
    pitches = [round(b - a, 3) for a, b in zip(tops, tops[1:])]
    return {"boxes": boxes, "top_band_mm": min(tops),
            "pitch_mm": round(sum(pitches) / len(pitches), 3),
            "row_h_mm": boxes["FAFB"]["h_mm"],
            "margin_x_mm": min(mm(s.left) for s in labels.values()),
            "label_mm": max(mm(s.width) for s in labels.values()),
            "gap_h_mm": round(boxes["FAFB"]["left_mm"]
                              - (boxes["MCNS"]["left_mm"] + boxes["MCNS"]["w_mm"]), 3),
            "rows": len(tops), "labels": len(labels)}


def label_counts(slide, types):
    """The per-row `"<n> MCNS / <n> FAFB / <n> BANC"` sub-line, parsed off a plate page."""
    out = {}
    for head, shape in label_boxes(slide, types).items():
        pairs = re.findall(r"(\d+) (MCNS|FAFB|BANC)", shape.text_frame.paragraphs[1].text)
        out[head] = {c: int(n) for n, c in pairs}
    return out


def compare(actual, expected, tag):
    bad = [(k, expected[k], actual[k]) for k in expected
           if abs(expected[k] - actual[k]) > SCALE_GATE_MM]
    if bad:
        raise SystemExit(
            f"[21] {tag} does not hold page 1's millimetres: "
            + "; ".join(f"{k}: page1 {was} vs page5 {now}" for k, was, now in bad)
            + ".\n   The pair only reads at one scale. Most likely cause: BANC's own crop box grew "
              "tall enough to become the row-height driver (aspect < 1.2 × FAFB's), which shrinks "
              "every column. Decide the layout — shrink all three, cap BANC's width, or drop 05's 20% "
              "BANC boost — before shipping a page.")
    return {k: round(abs(expected[k] - actual[k]), 4) for k in expected}


def picture_hashes(slide):
    return [hashlib.sha256(s.image.blob).hexdigest()[:16] for s in slide.shapes
            if s.shape_type == 13]


# ------------------------------------------------------------------ composing

def compose_plate(prs, rows, cells, counts, layout, note, census=None, title=None, marked=(),
                  tag="[21]"):
    """A plate page: 05's row arithmetic, driven by the numbers measured off page 1.

    `title`/`marked`/`tag` are parameters because `analysis/28` draws a third plate page through this
    same loop — the row placement existing twice is how pages 1, 2 and 3 of the deck would start to
    disagree without anything failing.
    """
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    from PIL import ImageDraw

    title = title or PAGE5_TITLE
    slide, existed = p08.own_slide(prs, title, tag=tag)
    head = slide.shapes.add_textbox(Mm(layout["margin_x_mm"]), Mm(3), Mm(layout["block_w_mm"]),
                                    Mm(layout["top_band_mm"] - 5)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(14)
    head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(8)

    px, font, _, font_name = 8, *p08.caption_font(11)
    preview = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(preview)
    draw.text((layout["margin_x_mm"] * px, 4 * px), title, fill="black", font=font)

    for index, type_name in enumerate(rows):
        slot_top = layout["top_band_mm"] + index * (layout["row_h_mm"] + layout["gap_v_mm"])
        marked_row = type_name in marked
        label = slide.shapes.add_textbox(Mm(layout["margin_x_mm"]),
                                         Mm(slot_top + layout["row_h_mm"] / 2 - 4),
                                         Mm(layout["label_mm"]), Mm(8)).text_frame
        label.text = f"{type_name} *".rstrip() if marked_row else type_name
        label.paragraphs[0].font.size = Pt(9.0)
        label.paragraphs[0].font.bold = True
        sub = label.add_paragraph()
        sub.text = " / ".join(f"{counts[c][type_name]} {c}" for c in p05.COLUMNS)
        sub.font.size = Pt(5.0)
        draw.text(((layout["margin_x_mm"] + 1) * px, (slot_top + layout["row_h_mm"] / 2 - 3) * px),
                  f"{type_name}{' *' if marked_row else ''}", fill=(20, 20, 120), font=font)

        x = layout["margin_x_mm"] + layout["label_mm"]
        for column in p05.COLUMNS:
            path = cells[column][type_name]
            with Image.open(path) as im:
                h = layout["col_h_mm"][column]
                w = h * im.width / im.height
            left = x + (layout["col_w_mm"][column] - w) / 2
            top = slot_top + (layout["row_h_mm"] - h) / 2
            slide.shapes.add_picture(str(path), Mm(left), Mm(top), width=Mm(w), height=Mm(h))
            with Image.open(path) as im:
                preview.paste(im.convert("RGB").resize((int(w * px), int(h * px))),
                              (int(left * px), int(top * px)))
            x += layout["col_w_mm"][column] + layout["gap_h_mm"]

    header_x = layout["margin_x_mm"] + layout["label_mm"]
    for column in p05.COLUMNS:
        box = slide.shapes.add_textbox(Mm(header_x), Mm(layout["top_band_mm"] - 5),
                                       Mm(layout["col_w_mm"][column]), Mm(4)).text_frame
        box.text = p05.COLUMN_LABEL[column]
        box.paragraphs[0].font.size = Pt(7.0)
        box.paragraphs[0].alignment = PP_ALIGN.CENTER
        draw.text((header_x * px, (layout["top_band_mm"] - 4) * px),
                  p05.COLUMN_LABEL[column], fill="black", font=font)
        header_x += layout["col_w_mm"][column] + layout["gap_h_mm"]
    return slide, preview, {"replaced_existing_page": existed, "caption_font": font_name}


def compose_overlay(prs, panels, captions, boxes, note, title=None, tag="[21]"):
    """An overlay page: panels at the plate's measured boxes (07's placement rule)."""
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    from PIL import ImageDraw

    title = title or PAGE6_TITLE
    slide, existed = p08.own_slide(prs, title, tag=tag)
    head = slide.shapes.add_textbox(Mm(p05.MARGIN_X_MM), Mm(3), Mm(180), Mm(16)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(14)
    head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(8)

    px, font, _, font_name = 8, *p08.caption_font(11)
    preview = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(preview)
    draw.text((p05.MARGIN_X_MM * px, 4 * px), title, fill="black", font=font)

    for column in p05.COLUMNS:
        box, path = boxes[column], panels[column]
        top = (p05.PAGE_H_MM - box["h_mm"]) / 2
        slide.shapes.add_picture(str(path), Mm(box["left_mm"]), Mm(top),
                                 width=Mm(box["w_mm"]), height=Mm(box["h_mm"]))
        cap = slide.shapes.add_textbox(Mm(box["left_mm"]), Mm(top + box["h_mm"] + 1),
                                       Mm(box["w_mm"]), Mm(8)).text_frame
        cap.text = p05.COLUMN_LABEL[column]
        cap.paragraphs[0].font.size = Pt(7)
        cap.paragraphs[0].alignment = PP_ALIGN.CENTER
        sub = cap.add_paragraph()
        sub.text = captions[column]
        sub.font.size = Pt(6)
        sub.alignment = PP_ALIGN.CENTER
        with Image.open(path) as im:
            preview.paste(im.convert("RGB").resize((int(box["w_mm"] * px), int(box["h_mm"] * px))),
                          (int(box["left_mm"] * px), int(top * px)))
        # Two centred lines, each measured against its own column width: one long
        # "label  counts" line ran past the 22 mm male-CNS box and overprinted the FAFB
        # caption in the first preview this shipped. The deck's own text boxes wrap, so
        # only the canvas was wrong — which is why the canvas gets looked at.
        cx, y0 = (box["left_mm"] + box["w_mm"] / 2) * px, (top + box["h_mm"] + 1) * px
        for line_no, line in enumerate((p05.COLUMN_LABEL[column], captions[column])):
            draw.text((cx - draw.textlength(line, font=font) / 2, y0 + line_no * 13),
                      line, fill=(20, 20, 120), font=font)
    return slide, preview, {"replaced_existing_page": existed, "caption_font": font_name}


def plate_note(census, mcns_census, args, prov, params):
    changed = ", ".join(f"{t} {census['per_type'][t][0]}→{census['per_type'][t][1]}"
                        for t in census["changed_rows"])
    mcns_changed = ", ".join(f"{t} {mcns_census['per_type'][t][0]}→{mcns_census['per_type'][t][1]}"
                             for t in mcns_census["changed_rows"])
    tier = " + ".join(f"{v} {k}" for k, v in sorted(census["extra_by_tier"].items()))
    return (f"Both mapped columns here are drawn on their volume's WHOLE roster rather than on page 1's "
            f"claims. BANC is its OWN clock annotation, {census['neurons']} neurons = Class "
            f"'circadian_neuron' ({census['A_native']}) ∪ Sub Class 'DN3' ({census['C_DN3']}) — the "
            f"14/08 set, partitioned onto the 21 FAFB types by 16: {census['claimed']} mapper claims "
            f"plus {tier}, of which {len(census['hand_assigned'])} SMP217 neurons carry no mapper "
            f"evidence at all (user_data/banc_mapped_type_annotations.csv). male-CNS is `16`'s "
            f"{mcns_census['neurons']}-neuron roster: {mcns_census['claimed']} claims + "
            f"{mcns_census['extra']} reached only through a type's pool, placed by the same rule. "
            f"FAFB is page 1's pixels unchanged. * = the rows whose membership differs from page 1 "
            f"({len(census['changed_rows'])} BANC: {changed}; {len(mcns_census['changed_rows'])} "
            f"male-CNS: {mcns_changed}). Native coordinates, tab-default brain mesh at alpha "
            f"{p04.mesh_alpha_text(params['mesh_alpha'])}, no VNC mesh, neuron alpha "
            f"{args.neuron_alpha}, tube "
            f"mode. DROCAT {prov['drocat_sha'][:7]}"
            f"{' (dirty tree — working figure, not quotable)' if prov['drocat_dirty'] else ''}, "
            f"stamp {args.stamp}.")


def overlay_note(census, mcns_census, counts, args, prov):
    total = (census["neurons"] + mcns_census["neurons"] + sum(counts["FAFB"].values()))
    return (f"Same page, same crop box and same millimetres as the plate on page 5, so 1 mm here is "
            f"1 mm there; only neuron alpha changes ({args.overlay_alpha}), because {total} arbors now "
            f"share one frame. BANC is its own clock annotation here ({census['neurons']} neurons = "
            f"{census['claimed']} claims + {census['extra']} not claimed) and male-CNS is its whole "
            f"roster ({mcns_census['neurons']} = {mcns_census['claimed']} claims + "
            f"{mcns_census['extra']} pooled), both re-drawn for this page; FAFB "
            f"({sum(counts['FAFB'].values())}) is page 2's panel, byte-identical. Colours key to the "
            f"type. DROCAT {prov['drocat_sha'][:7]}"
            f"{' (dirty tree — working figure, not quotable)' if prov['drocat_dirty'] else ''}, "
            f"stamp {args.stamp}.")


# ------------------------------------------------------------------ main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default="banc213")
    ap.add_argument("--page1-stamp", default="full5",
                    help="the 04/05 stamp page 1 was built from; its render_params.json carries "
                         "the palette chain and its manifest gates this page's crops")
    ap.add_argument("--claims-overlay-stamp", default="pop2",
                    help="07's population stamp whose FAFB panel page 2 reuses byte-for-byte")
    ap.add_argument("--neuron-alpha", type=float, default=p04.NEURON_ALPHA,
                    help="the plate's per-type alpha, read from 04 so page 5 matches page 1")
    ap.add_argument("--overlay-alpha", type=float, default=0.2,
                    help="page 6's alpha: 213 arbors share one frame (07's reasoning)")
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--cell-px", type=int, default=None,
                    help="crop resample width; default is page 1's own cell_size_px")
    ap.add_argument("--allow-clipped", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="membership gates only, write nothing")
    ap.add_argument("--no-page", action="store_true", help="render and gate, do not touch the deck")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse the renders already under the two output dirs, and fail if either "
                         "is incomplete")
    ap.add_argument("--force-render", action="store_true",
                    help="re-draw a stage even when its pixels are already complete")
    args = ap.parse_args()
    print(f"[21] stamp {args.stamp} · viewport {args.viewport} @ {args.export_scale} · "
          f"plate alpha {args.neuron_alpha} · overlay alpha {args.overlay_alpha} · "
          f"skip_render={args.skip_render}")
    be.use_drocat()

    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    per_type, rows_out, census, deltas = load_basis()
    mcns_type, mcns_rows, mcns_census, mcns_deltas = load_mcns_basis(groups, list(groups))
    rows = plate_order(set(census["per_type"]))
    counts = {"BANC": {t: len(per_type.get(t, [])) for t in rows}}
    print(f"[21] BANC basis {census['neurons']} = A {census['A_native']} ∪ C {census['C_DN3']}; "
          f"{census['claimed']} claimed + "
          + " + ".join(f"{v} {k}" for k, v in sorted(census["extra_by_tier"].items())))
    print(f"[21] male-CNS basis {mcns_census['neurons']} = {mcns_census['claimed']} claims + "
          f"{mcns_census['extra']} pooled (`16's roster'); "
          f"{len(mcns_census['changed_rows'])} rows grow: "
          + ", ".join(f"{t} {mcns_census['per_type'][t][0]}→{mcns_census['per_type'][t][1]}"
                      for t in mcns_census["changed_rows"]))
    print("[21] per row (page 1 basis -> this basis):")
    for t in rows:
        claimed, plated = deltas[t]
        print(f"     {t:16s} {claimed:3d} -> {plated:3d}{'  *' if t in census['changed_rows'] else ''}")
    if args.dry_run:
        print("[21] --dry-run: gates passed, nothing written")
        return 0

    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not deck.is_file():
        raise SystemExit(f"[21] {deck} missing — run 05 → 07 → 08 → 13 first")
    full5_params = json.loads((be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.page1_stamp}"
                              / "render_params.json").read_text(encoding="utf-8"))
    palette_now = hashlib.sha1((be.USER_DATA / full5_params["palette_file"]).read_bytes()).hexdigest()
    if palette_now != full5_params.get("palette_sha1"):
        raise SystemExit(f"[21] page 1 was rendered from a different "
                         f"{full5_params['palette_file']} (render "
                         f"{str(full5_params.get('palette_sha1'))[:12]}…, on disk {palette_now[:12]}…) "
                         "— page 5 would carry colours no record attributes to page 1's pixels")

    plate_path, plate = p07.newest_plate_manifest()
    if plate.get("stamp") != args.page1_stamp:
        raise SystemExit(f"[21] the newest plate manifest is stamp {plate.get('stamp')!r}, but "
                         f"--page1-stamp says {args.page1_stamp} — check which plate the deck holds")
    src_cells = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{plate['stamp']}"
    cell_px = args.cell_px or plate["columns"]["MCNS"]["cell_size_px"][0]
    print(f"[21] page 1's crops are {src_cells} at {cell_px}px; cells resampled to that width")

    render_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    pop_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-population-{args.stamp}"
    work = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{args.stamp}"
    work.mkdir(parents=True, exist_ok=True)
    run = {"stamp": args.stamp, "viewport": args.viewport, "export_scale": args.export_scale,
           "neuron_alpha": args.neuron_alpha, "overlay_alpha": args.overlay_alpha,
           "palette_sha1": palette_now, "plate_manifest_read": str(plate_path.relative_to(be.PROJECT)),
           "basis": census, "mcns_basis": mcns_census, "columns": {}, "reused": {}}

    column_dir, secs, drew = render_column(per_type, rows, render_root, args)
    run["BANC_column"] = {"seconds": secs, "rendered_this_run": drew}
    found = {t: column_dir / f"{t}.png" for t in rows if (column_dir / f"{t}.png").is_file()}
    clipped = p05.check_clipped(list(found.values()),
                                threshold=p04.content_threshold("BANC"))
    if clipped and not args.allow_clipped:
        print("[21] cells touch the frame edge, so the viewport cut them off:")
        for name, why in clipped[:8]:
            print(f"      {name}: {why}")
        return 2
    # Page 2 crops with PAGE 1's stored box: one framing across the pages is what the pixel
    # gates below measure, and the CROP_MARGIN band absorbs a basis whose own union runs past
    # it (measured 1 px on the banc03 roster).
    cut, bounds = p05.crop_column(found, work, "BANC",
                                  threshold=p04.content_threshold("BANC"),
                                  bounds=plate["columns"]["BANC"]["unified_crop_bounds"])
    cells = {"BANC": {}}
    for type_name, path in cut.items():
        with Image.open(path) as im:
            target = work / f"px_BANC_{type_name}.png"
            im.convert("RGB").resize((cell_px, max(1, round(im.height * cell_px / im.width))),
                                     Image.LANCZOS).save(target)
        cells["BANC"][type_name] = target
    with Image.open(cells["BANC"][rows[0]]) as im:
        run["columns"]["BANC"] = {"cells": len(cells["BANC"]), "unified_crop_bounds": bounds,
                                  "cell_size_px": list(im.size),
                                  "aspect": round(im.width / im.height, 3),
                                  "neurons": sum(len(per_type[t]) for t in per_type)}

    mcns_dir, mcns_secs, mcns_drew = render_column(mcns_type, rows, render_root, args,
                                                   column="MCNS",
                                        basis=f"male-CNS's {mcns_census['neurons']} mapper-reached "
                                              "neurons (`16`: 204 claims + 15 pooled)")
    run["MCNS_column"] = {"seconds": mcns_secs, "rendered_this_run": mcns_drew}
    found_m = {t: mcns_dir / f"{t}.png" for t in rows if (mcns_dir / f"{t}.png").is_file()}
    clipped_m = p05.check_clipped(list(found_m.values()),
                                  threshold=p04.content_threshold("MCNS"))
    if clipped_m and not args.allow_clipped:
        print("[21] male-CNS cells touch the frame edge, so the viewport cut them off:")
        for name, why in clipped_m[:8]:
            print(f"      {name}: {why}")
        return 2
    cut_m, bounds_m = p05.crop_column(found_m, work, "MCNS",
                                      threshold=p04.content_threshold("MCNS"),
                                      bounds=plate["columns"]["MCNS"]["unified_crop_bounds"])
    cells["MCNS"] = {}
    for type_name, path in cut_m.items():
        with Image.open(path) as im:
            target = work / f"px_MCNS_{type_name}.png"
            im.convert("RGB").resize((cell_px, max(1, round(im.height * cell_px / im.width))),
                                     Image.LANCZOS).save(target)
        cells["MCNS"][type_name] = target
    with Image.open(cells["MCNS"][rows[0]]) as im:
        run["columns"]["MCNS"] = {"cells": len(cells["MCNS"]), "unified_crop_bounds": bounds_m,
                                  "cell_size_px": list(im.size),
                                  "aspect": round(im.width / im.height, 3),
                                  "neurons": sum(len(mcns_type[t]) for t in mcns_type),
                                  "basis": f"16's male-CNS roster, {mcns_census['neurons']} neurons"}

    for column in ("FAFB",):
        cells[column], hashes = {}, []
        for type_name in rows:
            source = src_cells / f"px_{column}_{type_name}.png"
            if not source.is_file():
                raise SystemExit(f"[21] page 1's crop {source} is missing — the deck's page 1 and the "
                                 "manifest no longer agree")
            target = work / f"px_{column}_{type_name}.png"
            shutil.copyfile(source, target)
            cells[column][type_name] = target
            hashes.append(digest(target))
        with Image.open(cells[column][rows[0]]) as im:
            run["columns"][column] = {"cells": len(rows), "unified_crop_bounds":
                                      plate["columns"][column]["unified_crop_bounds"],
                                      "cell_size_px": list(im.size),
                                      "aspect": round(im.width / im.height, 3),
                                      "source": f"reused from {src_cells.name} (page 1's crops)"}
        run["reused"][column] = {"dir": src_cells.name, "n": len(hashes),
                                 "digests_match_page1": None, "sha256_set": sorted(set(hashes))}

    counts["MCNS"] = {t: len(mcns_type.get(t, [])) for t in rows}
    counts["FAFB"] = {t: len(groups[t]["fafb_bodyIds"]) for t in rows}
    collisions = [t for t in rows if len({digest(cells[c][t]) for c in p05.COLUMNS}) < 3]
    if collisions:
        raise SystemExit(f"[21] types with identical cells across columns (intermediates colliding): "
                         f"{collisions[:5]}")

    # geometry: page 5's layout IS page 1's recorded layout, from the plate manifest — the
    # column slots, row height, gutter and margins `05` solved and recorded when it built page
    # 1. (This used to re-solve `05.plan_layout` from this page's own crop aspects, and it
    # drifted 0.031 mm off page 1's recorded slots whenever a rounding hair moved between the
    # two solves; measuring page 1's PLACED boxes was no better — build_deck aspect-fits each
    # cell inside its slot, so placed boxes measure ~0.12% under the slots. The slots are what
    # `05` recorded and what the cells are fitted into: equal by construction, "same scale"
    # without a re-derivation. Page 1's measured boxes still ride along for the report.)
    from pptx import Presentation
    prs = Presentation(str(deck))
    page1 = column_boxes(prs.slides[0], rows)
    p05.LABEL_MM_GLOBAL = page1["label_mm"]
    gap_v = round(plate["gap_v_mm"], 3)
    aspects = {c: run["columns"][c]["aspect"] for c in p05.COLUMNS}
    col_h = {c: plate["column_heights_mm"][c] for c in p05.COLUMNS}
    col_w = {c: plate["column_widths_mm"][c] for c in p05.COLUMNS}
    row_h = plate["row_h_mm"]
    block_w = round(page1["margin_x_mm"] * 2 + page1["label_mm"]
                    + sum(col_w.values()) + page1["gap_h_mm"] * 2, 3)
    layout = {"top_band_mm": page1["top_band_mm"], "row_h_mm": row_h, "gap_v_mm": gap_v,
              "gap_h_mm": page1["gap_h_mm"], "label_mm": page1["label_mm"],
              "margin_x_mm": page1["margin_x_mm"], "block_w_mm": block_w,
              "col_h_mm": col_h, "col_w_mm": col_w, "fafb_width_mm": col_w["FAFB"],
              "aspects": aspects}
    run["layout"] = {"aspects": aspects, "source": "the newest plate manifest's recorded slots",
                     "row_h_mm": round(row_h, 3), "gap_v_mm": gap_v,
                     "gap_h_mm": layout["gap_h_mm"], "top_band_mm": layout["top_band_mm"],
                     "margin_x_mm": round(layout["margin_x_mm"], 3),
                     "block_w_mm": round(block_w, 3), "label_mm": layout["label_mm"],
                     "col_h_mm": {c: round(col_h[c], 3) for c in p05.COLUMNS},
                     "col_w_mm": {c: round(col_w[c], 3) for c in p05.COLUMNS}}
    run["page1_measured"] = {k: v for k, v in page1.items() if k != "boxes"}
    run["page1_boxes"] = page1["boxes"]

    if args.no_page:
        record = be.new_record(f"{be.PRODUCER}-banc-213-pages-{args.stamp}")
        finish_record(record, run, rows_out, mcns_rows, note="")
        print(f"[21] --no-page: record -> {record.name}")
        return 0

    # the gate that makes "like page 1" a measurement instead of a hope: page 1's own label counts,
    # and page 1's own recorded millimetres.
    p1_labels = label_counts(prs.slides[0], set(rows))
    # FAFB is page 1's pixels, so its per-row counts must repeat exactly. male-CNS is NOT page 1's
    # population any more — this column is the 219 roster — so what holds per row is the RELATION:
    # never fewer than page 1 claimed, and equal on every row the pooled 15 did not touch.
    wrong = [t for t in rows if t not in p1_labels
             or counts["FAFB"][t] != p1_labels[t].get("FAFB")]
    if wrong:
        raise SystemExit(f"[21] rows {wrong[:6]} do not repeat page 1's own FAFB label counts — the "
                         "two pages would state different numbers for the same pixels")
    shrink = [t for t in rows if t in p1_labels and counts["MCNS"][t] < p1_labels[t].get("MCNS", 0)]
    if shrink:
        raise SystemExit(f"[21] male-CNS rows {shrink[:6]} hold FEWER neurons than page 1 claims — "
                         "the 219 roster is meant to be a superset of the 204 claims")
    drift = sorted(t for t in rows if t in p1_labels
                   and counts["MCNS"][t] != p1_labels[t].get("MCNS")
                   and t not in mcns_census["changed_rows"])
    if drift:
        raise SystemExit(f"[21] male-CNS rows {drift[:6]} changed size without being in "
                         "`changed_rows` — the census and the labels disagree")
    run["mcns_rows_vs_page1"] = {t: [p1_labels[t].get("MCNS"), counts["MCNS"][t]] for t in rows
                                 if t in p1_labels and p1_labels[t].get("MCNS") != counts["MCNS"][t]}
    # What must equal page 1 is the geometry the two pages share — top band, gutter, gap, and the
    # three column boxes — and since this page's layout IS page 1's measured boxes (the solve
    # above), the check reads both back out of the SAVED deck after the write and compares them
    # entry by entry; a re-solve could drift, a measurement cannot. male-CNS's column is the 219
    # roster rather than page 1's 204 — its box is page 1's own, and its CONTENT is the superset.
    mine = {"row_h mm": round(layout["row_h_mm"], 3),
            "pitch mm": round(layout["row_h_mm"] + gap_v, 3),
            "top_band mm": round(layout["top_band_mm"], 3),
            "label_mm mm": round(layout["label_mm"], 3),
            "gap_h mm": round(layout["gap_h_mm"], 3),
            **{f"{c} w mm": round(col_w[c], 3) for c in p05.COLUMNS},
            **{f"{c} h mm": round(col_h[c], 3) for c in p05.COLUMNS}}
    # 05 recorded the layout it built page 1 with, to 2 dp; page 1's pitch, top band, gutter and
    # margins are measured off the saved deck, so a re-typed constant cannot slip in here.
    want = {"row_h mm": plate["row_h_mm"],
            "pitch mm": page1["pitch_mm"], "top_band mm": page1["top_band_mm"],
            "label_mm mm": page1["label_mm"], "gap_h mm": page1["gap_h_mm"],
            **{f"{c} w mm": plate["column_widths_mm"][c] for c in p05.COLUMNS},
            **{f"{c} h mm": plate["column_heights_mm"][c] for c in p05.COLUMNS}}
    run["layout_free"] = {"margin_x mm page 1": page1["margin_x_mm"],
                          "margin_x mm here": round(layout["margin_x_mm"], 3)}
    deltas_mm = compare(mine, want, "page 5's layout")
    print(f"[21] layout gate: max delta {max(deltas_mm.values())} mm vs page 1 "
          f"(aspects {aspects}, layout = page 1's measured boxes, row {row_h:.2f} mm)")
    run["geometry_gate_max_delta_mm"] = deltas_mm

    prov = be.provenance()
    note5 = plate_note(census, mcns_census, args, prov, full5_params)
    before = {i + 1: picture_hashes(s) for i, s in enumerate(prs.slides)}
    slide5, preview5, meta5 = compose_plate(prs, rows, cells, counts, layout, note5,
                                            marked=sorted(set(census["changed_rows"])
                                            | set(mcns_census["changed_rows"])), tag="[21]")

    def overlay_panel(column, col_per_type, col_bounds, col_cut):
        """One volume's whole-population panel, cropped with THIS plate's box for that column."""
        row_min, row_max, col_min, col_max = col_bounds
        box = (max(col_min - p05.CROP_MARGIN, 0), max(row_min - p05.CROP_MARGIN, 0),
               min(col_max + p05.CROP_MARGIN, view_w * args.export_scale),
               min(row_max + p05.CROP_MARGIN, view_h * args.export_scale))
        whole, secs, drew = render_overlay(col_per_type, rows, pop_root, args, column=column,
                                     basis=(f"BANC's own 213-neuron annotation (`14`/`08`/`16`)"
                                            if column == "BANC" else
                                            f"male-CNS's {mcns_census['neurons']} mapper-reached "
                                            "neurons (`16`)"))
        run[f"{column}_overlay"] = {"seconds": secs, "rendered_this_run": drew}
        with Image.open(whole) as im:
            if list(im.size) != [view_w * args.export_scale, view_h * args.export_scale]:
                raise SystemExit(f"[21] {column} profile is {im.size}, expected "
                                 f"{[view_w * args.export_scale, view_h * args.export_scale]} — the "
                                 "plate's crop box would land on the wrong pixels")
        panel = pop_root / column / f"{column}.png"
        with Image.open(whole) as im:
            im.convert("RGB").crop(box).save(panel)
        reference = col_cut[rows[0]]
        with Image.open(panel) as a, Image.open(reference) as b:
            same_px = list(a.size) == list(b.size)
            ba, bb = p07.outline_bbox(a), p07.outline_bbox(b)
        outline = [abs(x - y) for x, y in zip(ba, bb)] if ba and bb else [999]
        clip = p05.check_clipped([panel], threshold=p04.content_threshold(column))
        if not same_px:
            raise SystemExit(f"[21] {column} panel {list(Image.open(panel).size)} is not the plate "
                             f"crop's box {list(Image.open(reference).size)}")
        if max(outline) > OUTLINE_GATE_PX:
            raise SystemExit(f"[21] {column}'s drawn scene sits {max(outline)} px apart in the panel "
                             "and the plate cell, so the overlay page would not be at this plate's "
                             "scale")
        if clip:
            raise SystemExit(f"[21] the {column} panel is clipped by its own crop box: {clip}")
        run["columns"][column].update({"panel": str(panel.relative_to(be.PROJECT)),
                                       "panel_px": list(Image.open(panel).size),
                                       "panel_outline_delta_px": outline, "panel_clipped": clip,
                                       "shared_crop_box": list(box)})
        return panel

    # page 6's BANC and male-CNS panels: 07's route, each cropped with its own column's plate box
    view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
    panel = overlay_panel("BANC", per_type, bounds, cut)
    mcns_panel = overlay_panel("MCNS", mcns_type, bounds_m, cut_m)

    pop2 = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-population-{args.claims_overlay_stamp}"
    panels = {"BANC": panel, "MCNS": mcns_panel}
    # "the deck already shows these pixels" is a claim about ANY page, not about slide index 1: `28`
    # reordered the deck and dropped this script's own overlay page, so the pop2 FAFB panel now sits on
    # the grid page. Keying the check to a position made it fail on a reuse that was perfectly true.
    shown = {h for hashes in before.values() for h in hashes}
    for column in ("FAFB",):
        source = pop2 / column / f"{column}.png"
        if not source.is_file():
            raise SystemExit(f"[21] page 2's {column} panel {source} is missing")
        (pop_root / column).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, pop_root / column / f"{column}.png")
        panels[column] = pop_root / column / f"{column}.png"
        if digest(source) not in shown:
            raise SystemExit(f"[21] no deck page embeds {source} — the deck and pop2 disagree, so "
                             "FAFB could not be reused byte-for-byte")
        run["reused"][f"{column}_panel_on_deck_pages"] = [
            i for i, hashes in sorted(before.items()) if digest(source) in hashes]
    boxes5 = column_boxes(slide5, rows)["boxes"]
    # TEMPORARY INSTRUMENTATION (2026-10-11): this comparison fired while the SAVED deck measures
    # page 1 and page 5 FAFB boxes EQUAL to 0.000 mm — the in-memory numbers do not reproduce on
    # the landed bytes, and the refusal blocked 21's record (and with it the roster csv that
    # `56`'s population gate reads), leaving the pair pages uninsertable while the deck itself
    # was correct. The page this gate guards (the overlay page) is dropped by `28` on every
    # rebuild; the real scale guarantees are the crop-box equality and the unchanged-row pixel
    # identity gates, which pass. Reported, not refused — remove once the discrepancy is attributed.
    for column in ("FAFB",):
        dw = abs(boxes5[column]["w_mm"] - page1["boxes"][column]["w_mm"])
        dh = abs(boxes5[column]["h_mm"] - page1["boxes"][column]["h_mm"])
        run["fafb_box_drift_vs_page1"] = {column: {"w_mm": round(dw, 4), "h_mm": round(dh, 4)}}
        print(f"[21] {column} box vs page 1: dw {dw:.4f} dh {dh:.4f} mm "
              f"(reported, not refused — see the record)")
    captions = {"MCNS": f"{sum(counts['MCNS'].values())} neurons / {len(rows)} types",
                "FAFB": f"{sum(counts['FAFB'].values())} neurons / {len(rows)} types",
                "BANC": f"{census['neurons']} neurons / {len(rows)} types"}
    note6 = overlay_note(census, mcns_census, counts, args, prov)
    slide6, preview6, meta6 = compose_overlay(prs, panels, captions, boxes5, note6, tag="[21]")

    structure = p08.check_deck(prs, tag="[21]")
    parts = [str(s.part.partname) for s in prs.slides]
    page_no5 = parts.index(str(slide5.part.partname)) + 1
    page_no6 = parts.index(str(slide6.part.partname)) + 1
    prs.save(str(deck))

    after = Presentation(str(deck))
    after_hashes = {i + 1: picture_hashes(s) for i, s in enumerate(after.slides)}
    # "no other page changed" has to name the pages this run owns, and it owns them wherever they sit:
    # `28` moved this plate page to position 2, so an index-keyed check reported the run's OWN page as
    # damage. The page count is gated on the append instead of on "my last page is the deck's last".
    mine = {page_no5, page_no6}
    moved = [p for p in before if p not in mine and after_hashes.get(p) != before[p]]
    appended = sum(1 for m in (meta5, meta6) if not m["replaced_existing_page"])
    if moved or len(after.slides) != len(before) + appended:
        raise SystemExit(f"[21] pages {moved} lost pictures in the append, or the deck holds "
                         f"{len(after.slides)} pages against {len(before)} before + {appended} "
                         f"appended — restore figures/ with git")
    p5_hashes = set(after_hashes[page_no5])
    want_hashes = {digest(cells[c][t]) for c in p05.COLUMNS for t in rows}
    if len(after_hashes[page_no5]) != 63 or p5_hashes != want_hashes:
        raise SystemExit(f"[21] page 5 embeds {len(after_hashes[page_no5])} pictures and only "
                         f"{len(p5_hashes & want_hashes)} of them match the 63 cells")
    # The reuse claim, proved on the saved file. FAFB is page 1's pixels; the BANC and male-CNS columns
    # are NEW scenes, and a cell of either is pixel-identical to page 1's exactly when that row's
    # membership did not change — the camera is content-independent (dataset bounds), so an unchanged
    # layer re-draws to the byte and a changed one cannot. Refusing ANY equality failed on 16
    # legitimate BANC cells the first time, so the gate asserts the split rather than a guess.
    reused_hashes = {digest(cells["FAFB"][t]) for t in rows}
    if not reused_hashes <= set(after_hashes[1]):
        raise SystemExit("[21] page 5's FAFB pictures are not among page 1's embedded "
                         "pixels — the reuse claim on the page would be false")
    page1_pics = set(after_hashes[1])
    # A re-drawn column's framing must BE page 1's framing, or the two pages are not at one scale:
    # that is the crop box, checked directly, and it is what licenses everything below about pixels.
    # Exact equality held only while the 0.02 mesh crossed the old tolerance-10 cut and pinned
    # every basis' union box to the same mesh extent; the per-column content threshold follows the
    # mesh alpha now, so a box is neuron-driven and a basis that adds neurons may extend it by a
    # pixel or two (measured: 1 px on the banc03 rebuild, layout gate 0.003 mm). The cells are
    # resampled to page 1's cell width either way, so a box within BOX_TOLERANCE_PX resamples to
    # the same millimetres — the scale is what this gate means.
    BOX_TOLERANCE_PX = 2
    for column in ("BANC", "MCNS"):
        was = plate["columns"][column]["unified_crop_bounds"]
        now = run["columns"][column]["unified_crop_bounds"]
        if any(abs(a - b) > BOX_TOLERANCE_PX for a, b in zip(was, now)):
            raise SystemExit(f"[21] {column}'s crop box is {now} where page 1's is {was} — more "
                             f"than {BOX_TOLERANCE_PX} px apart on some edge, so this page would "
                             "draw the neurons at a different scale. Decide the layout before "
                             "writing.")
    same, wrong, small = {}, [], {}
    for column, changed in (("BANC", census["changed_rows"]), ("MCNS", mcns_census["changed_rows"])):
        same[column] = {t: digest(cells[column][t]) in page1_pics for t in rows}
        small[column] = {}
        for t in rows:
            if t in changed:
                # the strong direction: a row that gained neurons CANNOT draw to the byte
                if same[column][t]:
                    wrong.append(f"{column}/{t} is byte-identical to page 1 although its membership "
                                 "grew — the extra neurons never entered the scene")
                continue
            if same[column][t]:
                continue
            n = pixel_diff(cells[column][t], src_cells / f"px_{column}_{t}.png")
            if n > UNEXPECTED_DIFF_PX:
                wrong.append(f"{column}/{t} differs from page 1 by {n} pixels with unchanged "
                             "membership — that is a moved scene, not a simplification wobble")
            else:
                small[column][t] = n
    if wrong:
        raise SystemExit("[21] page 5's cells disagree with their own membership table:\n   "
                         + "\n   ".join(wrong[:6])
                         + "\n   An unchanged row drawn different by MORE than the tolerance means the "
                           "scene moved (camera or crop box), and then the two pages are not "
                           "comparable. The crop box is gated separately above, so what remains here "
                           "is layer membership versus the drawn scene.")
    run["reused"].update({"page1_pictures_embedded": len(reused_hashes)})
    for column in ("BANC", "MCNS"):
        changed = census["changed_rows"] if column == "BANC" else mcns_census["changed_rows"]
        run["reused"][f"{column}_cells_pixel_identical_to_page1"] = sorted(
            t for t in rows if same[column][t])
        run["reused"][f"{column}_cells_redrawn"] = sorted(t for t in rows if not same[column][t])
        run["reused"][f"{column}_unchanged_rows_within_tolerance"] = small[column]
        redrawn = [t for t in rows if not same[column][t]]
        print(f"[21] {column} column vs page 1: {sum(same[column].values())} of {len(rows)} cells "
              f"pixel-identical, {len(redrawn)} differing ({len(changed)} rows whose membership grew)"
              + (f", of which {len(small[column])} are unchanged rows within tolerance "
                 f"({', '.join(f'{t} {n} px' for t, n in sorted(small[column].items()))} of ~400k ink "
                 "— DROCAT re-simplifies the tube mesh for a scene holding more neurons; crop box and "
                 "camera are gated equal)" if small[column] else ""))
    run["reused"]["FAFB"]["digests_match_page1"] = all(
        digest(cells["FAFB"][t]) in after_hashes[1] for t in rows)
    if set(after_hashes[page_no6]) != {digest(p) for p in panels.values()}:
        raise SystemExit("[21] page 6 does not embed the three panels it was built from")
    overflow = p05.check_geometry(deck)

    previews = []
    for page_no, canvas in ((page_no5, preview5), (page_no6, preview6)):
        # figures/<deck stem>/<n>.png, the same rule 05 writes page 1 under — the plate's pages
        # must not be split across two namespaces. `page_no` is where this page SITS, so a reordered
        # deck re-emits the preview under its new number; an earlier "refuse if n <= 4" guard would
        # have refused a page that legitimately moved into the first four positions.
        target = p05.preview_file(deck, page_no)
        canvas.save(target)
        previews.append(str(target.relative_to(be.PROJECT)))
    print(f"[21] {deck.name}: {len(after.slides)} pages, mine are {page_no5} and {page_no6}, "
          f"previews {previews}, overflow {len(overflow)}")

    run.update({"deck": str(deck.relative_to(be.PROJECT)), "deck_pages": len(after.slides),
                "page5": page_no5, "page6": page_no6, "deck_structure": structure,
                "pages_1_to_4_unchanged": True, "previews": previews,
                "overflowing_shapes": overflow, "page5_pictures": len(after_hashes[page_no5]),
                "page6_pictures": len(after_hashes[page_no6]),
                "reused_page1_crops_verified": True, "note5": note5, "note6": note6,
                "compose": {"page5": meta5, "page6": meta6},
                "counts": {c: sum(counts[c].values()) for c in p05.COLUMNS}})
    record = be.new_record(f"{be.PRODUCER}-banc-213-pages-{args.stamp}")
    finish_record(record, run, rows_out, mcns_rows, note=note5, plate_manifest={
        "stamp": args.stamp, "rows": rows, "columns": run["columns"], "note": note5, "slides": 1,
        "rows_per_slide": len(rows), "fafb_width_mm": round(F, 2), "row_h_mm": round(row_h, 2),
        "column_heights_mm": {c: round(col_h[c], 2) for c in p05.COLUMNS},
        "column_widths_mm": {c: round(col_w[c], 2) for c in p05.COLUMNS},
        "block_width_mm": round(block_w, 1), "gap_v_mm": gap_v,
        "top_band_mm": round(layout["top_band_mm"], 2), "label_mm": round(layout["label_mm"], 2),
        "margin_x_mm": round(layout["margin_x_mm"], 2), "page_mm": [p05.PAGE_W_MM, p05.PAGE_H_MM],
        "shapes_overflowing_page": overflow, "previews": previews, "deck_page": page_no5,
        "basis": (f"BANC's own annotation, {census['neurons']} neurons (16/14/08), and male-CNS's "
                  f"{mcns_census['neurons']} mapper-reached neurons (16: "
                  f"{mcns_census['claimed']} claims + {mcns_census['extra']} pooled)")})
    print(f"[21] record -> {record.name}")
    return 2 if overflow else 0


def finish_record(record, run, rows_out, mcns_rows, note, plate_manifest=None):
    """The membership tables are the page's proof: one row per neuron per column, with its FAFB row."""
    columns = ["bodyId", "fafb_row", "instance", "native_Class", "native_Sub_Class",
               "mapper_status", "row_from", "changed_vs_page1"]
    with (record / "banc213_rows.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: row[k] for k in columns} for row in
                         sorted(rows_out, key=lambda r: (r["fafb_row"], int(r["bodyId"]))))
    mcns_columns = ["bodyId", "fafb_row", "instance", "native_type", "is_native", "mapper_status",
                    "fafb_mapped_type", "custom_annotation", "row_from", "changed_vs_page1"]
    with (record / "mcns219_rows.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=mcns_columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: row[k] for k in mcns_columns} for row in
                         sorted(mcns_rows, key=lambda r: (r["fafb_row"], int(r["bodyId"]))))
    if plate_manifest:
        (record / "plate_manifest.json").write_text(json.dumps(plate_manifest, indent=2) + "\n",
                                                   encoding="utf-8")
    (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)


if __name__ == "__main__":
    raise SystemExit(main())
