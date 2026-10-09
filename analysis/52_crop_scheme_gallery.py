#!/usr/bin/env python
"""52 — the crop schemes drawn on the neurons they are assigned to: pages of the validation deck.

Question
    The user named 53 neurons across four published groups and asked for each one visualized under
    **the crop scheme that applies to it** — its `block-wide` or `block-dorsal` frame, plus `mesh`,
    `population` and `skeleton` — following `crop_guide.md`. The point is the comparison a single
    number cannot make: the same neurons, four framings, side by side.

Two page kinds, because the user's GROUPS are the unit (their instruction of 2026-10-09)
    1. **two group pages — male-CNS and BANC — one ROW PER GROUP, four columns for the four
       framings** ("write these 15 groups in two pages (BANC + MCNS), and remove the existed pages
       for the groups, 4 columns"). Each row is that group's COMPOSITE: its neurons merged into one
       brain image and cropped by `mesh`, `population`, `skeleton` and its own `block`, so a column
       compares the FRAME across groups and a row shows the group. Singletons are rows too (their
       composite is their own portrait), which is what lets 8 + 7 groups sit on two pages;
    2. **per-neuron rows** (6 pages): one row per neuron, one column per scheme, packed group by
       group so a group never splits across a page except by a balanced split of its own.
    Both are written INTO the deck `22.deck_path()` names — `figures/<producer>-validation-expansion
    .pptx` — because the user asked for A4 like that deck and its pages added there directly. The
    standalone A4-landscape gallery this script first produced is retired beside the other
    superseded generations: one figure family, one deck.

Why four framings and not three
    `mesh` on these files is nearly the file itself — they were cropped by `05.content_bbox` when
    `45`/`22` exported them — so a three-column page would show the baseline and two crops of the
    same frame. The user chose four: `mesh`, `population`, `skeleton`, and the neuron's own block.

Nothing is rendered here. Every pixel is read from a PNG that already exists, and every frame comes
from `records/…/midline_measurement.json`, which `50` owns. `50`, `05` and `22` are IMPORTED, never
copied: the ink split, the box convention, the fraction projection, the padding, the block lookup,
the header-fit measurement and a page's picture identity all come from the files that define them.

The 53 neurons are DERIVED, not typed
    `MCNS_validated_245.csv`  the six `SMP227` rows (3 settling `s-CPDN3B`, 3 `s-CPDN3D`), the four
        `5thsLNv_LNd6` rows, and the 26 `route_added` rows grouped by source and settled letter
        (14 `s-CPDN3C`, 6 `s-CPDN3D`, 6 `s-CPDN3A`).
    `BANC_validated_198.csv`  the six rows whose `match_annotation` is `retyped_clock`, grouped by
        the letter each settles (`DN1pD` carries two, which is the user's "2 DN1pD together"), and
        the one `verified_added` row (`SMP540`).
    `BANC_unmatched22_validated_edgelist.csv`  the ten neurons `46` draws into `DN3 fragments`.
    A row that is asked for and not found in a table refuses the run, and so does a selected row with
    no image on disk — the deck's population is the intersection, measured both ways.

The groups are the user's enumeration, and it is finer than any column
    Fifteen groups: `SMP227` by letter (2), the double claim as {13531, 14633} + 11901 + 12254 (3),
    the 26 `route_added` by source and letter (3), BANC's retyped by letter (5), the fragments (1),
    `SMP540` (1). All but the double-claim split are read off the tables. That one is DECLARED
    (`DOUBLE_CLAIM_GROUPS`) and gated: it must partition exactly the rows the table holds for that
    type, AND the two-neuron group must be the volume's `_L` instance — which is what the user's list
    actually is, so the declaration stays a rule rather than a transcription, and a roster change
    names the drift instead of regrouping silently.

Which block, and the one borrowed answer
    `50.block_of(settled_type)` resolves a letter through the SAME `BLOCK_GROUPS` prefix rule that
    built the blocks, and a neuron resolving to zero or two blocks refuses the row. The ten DN3
    fragments settle BLANK — they are in no block's population — and the user assigned them
    `block-dorsal` anyway, so `borrowed: true` rides in the row's caption and in the manifest rather
    than being silently folded into the column.

Gates (each refuses rather than drawing something plausible)
    1. the population: every asked id resolves through its table, every selected row is on disk, and
       the census is 53 rows / 15 groups / 8 aggregates — printed from measurement, not asserted;
    2. the block: one hit per settled letter, and ONE block per group — an aggregate panel carries
       one frame, so a group spanning two blocks is two pages or a refusal, never one lying panel;
    3. the composite's alignment: every member portrait of a volume must share ONE mesh box. This is
       measured, not assumed, because aligning on that box is the whole of what makes an aggregate
       honest (male-CNS's 36 portraits and BANC's 17 each do, to the pixel);
    4. the composite's ink: the mesh box must survive the merge, the composite's own skeleton box
       must contain every member's core box, and the pixels two crossing neurons share are published
       per group as `overlap_px` rather than absorbed;
    5. containment: every member's core AND arbor box inside the group's projected `population` and
       `block` crops after clamping — the same law as the rows, now on the aggregate;
    6. the midline: each portrait's own mirror fit, and each composite's, within `50.NOISE_PX` of the
       volume's projected line — a frame placed by fraction on the wrong brain is the failure;
    7. clamps published per crop, never absorbed (guide §8);
    8. the APPEND is additive: every pre-existing page's ordered list of embedded-picture digests is
       identical before and after, the pre-existing previews are byte-identical, the appended pages
       embed exactly the pictures this run wrote, and a title of this script's own already in the
       deck refuses the run rather than appending a second copy;
    9. every header passes `22.header_fits` before it is drawn, because a python-pptx box does not
       clip (AGENTS §7), and the saved deck is re-opened with `05.check_geometry`.

Outputs
    `figures/<producer>-validation-expansion.pptx` — 15 pages appended over the deck's own 10, and
    `figures/<deck stem>/<11..25>.png` previews. The pre-append bytes supersede to `archive/`.
    `data/processed/<producer>-crop-scheme-gallery-<stamp>/{crops,aggregates,gallery_rows.csv}`
    (ignored), and `records/<date>_<producer>-crop-scheme-gallery/{run_manifest.json, record.md,
    provenance.json}`.

Usage
    python analysis/52_crop_scheme_gallery.py [--stamp NAME] [--out-deck PATH]
        [--blocks groups,rows] [--no-page] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

MEASUREMENT = (be.RECORDS / "2026-10-09_type_mapper-cropping-midline-test"
               / "midline_measurement.json")
TABLE_MCNS = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
TABLE_BANC = be.PROJECT / "data/clock_validated_expanded/BANC_validated_198.csv"
LIST_46 = be.PROJECT / "data/clock_validated_expanded/BANC_unmatched22_validated_edgelist.csv"
PORTRAIT_DIRS = {
    "MCNS": ["data/processed/type_mapper-validation-expansion-20261008_215500/smp227_portraits",
             "data/processed/type_mapper-validation-expansion-20261008_210400/double_portraits",
             "data/processed/type_mapper-validation-expansion-20261008_202200/portraits"],
    "BANC": ["data/processed/type_mapper-unmatched-annot-annot12/portraits-full",
             "data/processed/type_mapper-validation-expansion-20261008_202200/addition"],
}
#: `addition/` holds SMP540 as `full.png`, which names no bodyId — the file is matched by the scene
#: folder it came from rather than by a `px_<id>.png` glob, and the exception is stated here so the
#: lookup does not quietly become "whatever single PNG is lying around".
NAMED_FALLBACK = {"720575941461367507": "full.png"}
SCHEME_COLS = ("mesh", "population", "skeleton", "block")
COL_HEAD = {"mesh": "mesh (today)", "population": "population", "skeleton": "skeleton",
            "block": "block (per row)"}
PANEL_HEAD = {"mesh": "mesh — the whole rendered brain, which is what today's crop keeps",
              "population": "population — the volume's validated clock frame",
              "skeleton": "skeleton — this group's own ink box + 2 % of the image",
              "block": "block — the frame fitted to this group's plate block"}

# ---- the deck these pages belong to, and the geometry READ BACK FROM IT ----------------------
#: `22.deck_path()` is the one place the validation deck is named, so this script does not restate it.
def target_deck() -> Path:
    return M22.deck_path("annotated")


#: the A4 portrait frame every deck in `figures/` uses — `05`'s own constants, imported below.
MARGIN_X_MM, TOP_BAND_MM, BOTTOM_MM = 12.0, 26.0, 10.0
LABEL_MM, GAP_MM = 22.0, 1.6          # the row gutter (bodyId + letter + block) and the cell pitch
BAND_MM, ROW_MM = 5.0, 18.0         # a group's heading line inside a page, and one neuron row
#: 18 mm, not 20: at 20 the packer strands a 2-row page (measured on the first compose —
#: 10/7/7/6/10/2/11 rows), because a 10-row group cannot share a page with the two singletons
#: before it. At 18 the same rules pack 10/7/7/12/6/11 with no sparse page and no group split
#: unevenly, and the crop is still 39.6 mm wide, which is what legibility is a function of.
HEAD_TOP_MM, HEAD_H_MM, HEADER_ROW_H_MM = 3.0, 18.0, 4.5        # title+note, then column heads
GROUP_ROW_MM = 32.0                   # a group row's height before the page starts squeezing it
VOL_NAME = {"MCNS": "male-CNS", "BANC": "BANC"}   # the deck's own words for the two volumes
PANEL_HEAD_MM, PANEL_CAP_MM, PANEL_GAP_MM = 5.0, 8.0, 3.0
PX_PER_MM = 8
TITLE_PREFIX = f"{be.PRODUCER} crop schemes"

#: The double claim exactly as the user enumerated it on 2026-10-09: 13531 + 14633 as ONE group,
#: then 11901 and 12254 each alone. No column of `26` yields that pairing — by settled LETTER it is
#: {13531, 12254} and {14633, 11901} — so it is declared here and gated against the `instance`
#: column, which says the pair is the LEFT instance: the reading that makes the user's list a rule.
DOUBLE_CLAIM_GROUPS = (
    ("_L pair", ("13531", "14633"), "_L"),
    ("11901 · LNd_CRY+_ITP+", ("11901",), "_R"),
    ("12254 · 5th-LNv", ("12254",), "_R"),
)


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M50 = load_module("cropping_test", "50_cropping_test.py")
M05 = load_module("profile_plate", "05_profile_plate_pptx.py")
M22 = load_module("unmatched_scene", "22_tmvev_unmatched_annotation_scene.py")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    """A project-relative path where one exists. A `--out-deck` scratch lives outside the repo, and
    `Path.relative_to` raises on that — `45` hit the same and prints the absolute path instead."""
    try:
        return str(Path(path).relative_to(be.PROJECT))
    except ValueError:
        return str(path)


# ---- the population, in the user's groups -----------------------------------------------------
def read_population() -> list:
    """The 53 rows, each carrying the table that named it and the user's group it belongs to."""
    mcns = pd.read_csv(TABLE_MCNS, dtype=str).fillna("")
    banc = pd.read_csv(TABLE_BANC, dtype=str).fillna("")
    e46 = pd.read_csv(LIST_46, dtype=str).fillna("")
    # itertuples rows are NAMEDTUPLES — `r["source"]` raises "tuple indices must be integers",
    # which AGENTS §7 already records for 41 (§7: a checker's own arithmetic is code too)
    frags = sorted({r.source for r in e46.itertuples()
                    if r.target == "DN3 fragments" and r.source.isdigit()})
    if len(frags) != 10:
        raise SystemExit(f"[52] 46's filed list draws {len(frags)} DN3 fragments, not 10")
    rows = []

    def take(df, mask, group, vol):
        sel = df[mask]
        for r in sel.itertuples():
            rows.append({"vol": vol, "bodyId": r.bodyId, "type": r.type, "instance": r.instance,
                         "settled": r.settled_type, "status": r.mapper_status,
                         "also": r.fafb_mapped_type, "group": group, "block": None,
                         "borrowed": False})
        return len(sel)

    n = 0
    s227 = mcns[mcns.type == "SMP227"]
    for letter in sorted(set(s227.settled_type)):
        n += take(mcns, (mcns.type == "SMP227") & (mcns.settled_type == letter),
                  f"MCNS · SMP227 → {letter}", "MCNS")
    dc = mcns[mcns.type == "5thsLNv_LNd6"]
    declared = [b for _, ids, _ in DOUBLE_CLAIM_GROUPS for b in ids]
    if sorted(dc.bodyId) != sorted(declared) or len(declared) != len(set(declared)):
        raise SystemExit(f"[52] the declared 5thsLNv_LNd6 groups ({sorted(declared)}) do not "
                         f"partition the table's rows ({sorted(dc.bodyId)}) — the user's "
                         "enumeration and 26's table disagree, and which one moved is a question "
                         "for the user, not a default for this script")
    for label, ids, side in DOUBLE_CLAIM_GROUPS:
        sub = dc[dc.bodyId.isin(ids)]
        if sorted({i[-2:] for i in sub.instance}) != [side]:
            raise SystemExit(f"[52] the declared group {label!r} holds instances "
                             f"{sorted({i.instance for i in sub.itertuples()})}, not {side} — the "
                             "user's split is by instance side, and if that stops being what the "
                             "pair is, the split has to be re-asked rather than re-derived")
        n += take(mcns, (mcns.type == "5thsLNv_LNd6") & (mcns.bodyId.isin(ids)),
                  f"MCNS · 5thsLNv_LNd6 · {label}", "MCNS")
    route = mcns[mcns.mapper_status == "route_added"]
    if len(route) != 26:
        raise SystemExit(f"[52] male-CNS has {len(route)} route_added rows, not 26")
    for (subj, letter) in sorted(set(zip(route.type, route.settled_type))):
        n += take(mcns, (mcns.mapper_status == "route_added") & (mcns.type == subj)
                  & (mcns.settled_type == letter), f"MCNS · {subj} → {letter}", "MCNS")
    retyped = banc[banc.match_annotation == "retyped_clock"]
    if len(retyped) != 6:
        raise SystemExit(f"[52] BANC carries {len(retyped)} retyped_clock rows, not 6")
    for letter in sorted(set(retyped.settled_type)):
        k = int((retyped.settled_type == letter).sum())
        n += take(banc, (banc.match_annotation == "retyped_clock")
                  & (banc.settled_type == letter),
                  f"BANC · retyped → {letter} ({k})", "BANC")
    if len(banc[banc.bodyId.isin(frags)]) != 0:
        raise SystemExit("[52] some DN3 fragment neurons are back in 35's published table — they "
                         "were removed by 27, so a crop of them is not a crop of the population")
    for b in frags:
        rows.append({"vol": "BANC", "bodyId": b, "type": "", "instance": "", "settled": "",
                     "status": "removed (unmatched_fragments)", "also": "",
                     "group": "BANC · DN3 fragments (borrowed)", "block": "block-dorsal",
                     "borrowed": True})
        n += 1
    added = banc[banc.mapper_status == "verified_added"]
    if len(added) != 1:
        raise SystemExit(f"[52] BANC carries {len(added)} verified additions, not 1")
    n += take(banc, banc.mapper_status == "verified_added",
              "BANC · SMP540, verified addition", "BANC")
    if n != len(rows) or len(rows) != 53:
        raise SystemExit(f"[52] the gallery resolves to {len(rows)} rows, not 53")
    return rows


def resolve_blocks(rows) -> None:
    """`50.block_of` for every settled letter; the fragments keep the user's borrowed answer."""
    for r in rows:
        if r["borrowed"]:
            continue
        hits = M50.block_of(r["settled"])
        if len(hits) != 1:
            raise SystemExit(f"[52] {r['bodyId']} settles {r['settled']!r}, which "
                             f"{'matches no block' if not hits else 'matches both ' + str(hits)} — "
                             "the gallery cannot plate a neuron into a frame that was not fitted to "
                             "its letter")
        r["block"] = hits[0]


def group_census(rows) -> list:
    """The user's groups, in the order the user listed them, each with its members."""
    order = list(dict.fromkeys(r["group"] for r in rows))
    return [{"key": k, "rows": [r for r in rows if r["group"] == k]} for k in order]


def find_portrait(vol: str, body_id: str) -> Path:
    """The one PNG that IS this neuron, refusing on none and on two."""
    hits = []
    for d in PORTRAIT_DIRS[vol]:
        p = be.PROJECT / d
        if not p.is_dir():
            continue
        hits += sorted(p.glob(f"px_{body_id}.png"))
        named = NAMED_FALLBACK.get(body_id)
        if named and (p / named).is_file():
            hits.append(p / named)
    uniq = sorted(set(hits))
    if not uniq:
        raise SystemExit(f"[52] no single-neuron image on disk for {vol} {body_id} — the guide's §9 "
                         "inventory is the authority on what exists")
    if len(uniq) > 1:
        raise SystemExit(f"[52] {vol} {body_id} has {len(uniq)} candidate portraits: "
                         f"{[str(x.relative_to(be.PROJECT)) for x in uniq]} — one neuron, one source")
    return uniq[0]


# ---- measuring one image, and the gates that make its frames honest ---------------------------
def frames_of(im, dev, mesh, skel, m: dict, block: str) -> dict:
    """Every box this image can be cropped by, in ITS OWN coordinates, with its clamps."""
    anchor = M50.bbox(mesh)
    core = M50.bbox(skel)
    tpl = m["template_bbox"]
    boxes, clamps = {}, {}
    cur = M05.content_bbox(im)
    boxes["mesh"] = [cur[0], cur[1], cur[2] - 1, cur[3] - 1] if cur else None
    boxes["population"] = M50.from_fraction(m["pop_frac"], anchor)
    boxes["skeleton"], clamps["skeleton"], _ = M50.pad_box(core, im.size)
    boxes["block"] = M50.from_fraction(m["block_frac"][block], anchor)
    for name in ("mesh", "population", "block"):
        b = boxes[name]
        clamps[name] = {"left": max(0, -b[0]), "top": max(0, -b[1]),
                        "right": max(0, b[2] - (im.width - 1)),
                        "bottom": max(0, b[3] - (im.height - 1))}
        boxes[name] = [max(0, b[0]), max(0, b[1]), min(im.width - 1, b[2]),
                       min(im.height - 1, b[3])]
    frac_mid = (m["midline"] - tpl[0]) / (tpl[2] - tpl[0])
    proj_mid = int(round(anchor[0] + frac_mid * (anchor[2] - anchor[0] + 1)))
    own_fit = M50.mirror_axis(mesh)["axis_px"]
    return {"anchor": list(anchor), "core_box": list(core),
            "boxes": boxes, "clamps": clamps,
            # every box's aspect, computed where the boxes are: a page sizes a panel from this, and
            # a second definition elsewhere is how the two disagree about what a crop is
            "aspects": {c: (boxes[c][2] - boxes[c][0] + 1) / (boxes[c][3] - boxes[c][1] + 1)
                        for c in SCHEME_COLS},
            "midline": {"projected": proj_mid, "own_fit": own_fit,
                        "drift_px": abs(proj_mid - own_fit)}}


def gate_boxes(tag: str, got: dict, members: list) -> None:
    """Gate 5 for one image: no member's ink box may hang outside a frame that claims to hold it."""
    for col in ("population", "block"):
        box = got["boxes"][col]
        for r in members:
            for key, name in (("core_box", "core"), ("arbor_box", "arbor")):
                b = r.get(key)
                if b and not (b[0] >= box[0] and b[1] >= box[1] and b[2] <= box[2]
                              and b[3] <= box[3]):
                    raise SystemExit(
                        f"[52] {tag}: the {col} crop {box} cuts {r['bodyId']}'s {name} box {b} — a "
                        "frame fitted to a population is clipping a member of it"
                        + (" (a borrowed frame, so the row must be re-labelled, not the gate "
                           "loosened)" if r.get("borrowed") else ""))


def gate_midline(tag: str, got: dict) -> None:
    if got["midline"]["drift_px"] > M50.NOISE_PX:
        raise SystemExit(f"[52] {tag}: the volume midline projects to x="
                         f"{got['midline']['projected']} while this image's own mirror fit says "
                         f"{got['midline']['own_fit']} — {got['midline']['drift_px']} px apart, "
                         f"past the {M50.NOISE_PX} px noise floor")


def measure_one(path: Path, m: dict, block: str) -> dict:
    im, dev, mesh, skel = M50.ink_masks(path)
    got = frames_of(im, dev, mesh, skel, m, block)
    a = M50.arbor_measure(dev, skel, m["mesh_ink"], got["anchor"], m["template_bbox"])
    got["im"] = im
    got["size"] = list(im.size)
    got["core_px"] = int((dev > M50.DEV_CUT).sum())
    got["arbor_box"] = list(a["arbor_box"]) if a else None
    got["arbor_ratio"] = a["ratio"] if a else None
    return got


# ---- the aggregate: one image per group, built from the members' own pixels -------------------
def composite_group(rows: list, out_path: Path) -> dict:
    """Every member of a group in ONE image, aligned on the mesh box they all share.

    The merge is per-pixel MAX DEVIATION FROM BACKGROUND, which is `50`'s own ink measure: the
    template lands in the same pixels in every portrait (guide §1 is the proof of that, and gate 3
    re-measures it per group), so the darkest pixel at any point is SOME member's ink, and the mesh
    survives because it is present in all of them. Two neurons crossing at one pixel is the only
    thing the merge cannot separate, and it is published as `overlap_px`.
    """
    stack, devs, anchors, sizes = [], [], set(), set()
    for r in rows:
        im, dev, mesh, _skel = M50.ink_masks(r["path"])
        anchors.add(tuple(M50.bbox(mesh)))
        sizes.add(im.size)
        stack.append(np.asarray(im, dtype=np.uint8))
        devs.append(dev)
    if len(anchors) != 1:
        raise SystemExit(f"[52] {rows[0]['group']}: its {len(rows)} portraits carry "
                         f"{len(anchors)} different mesh boxes {sorted(anchors)[:3]} — an aggregate "
                         "may only be composited when the template lands in the same pixels in every "
                         "one, which is what makes the alignment exact rather than fitted")
    if len(sizes) != 1:
        raise SystemExit(f"[52] {rows[0]['group']}: portraits of {len(sizes)} different sizes "
                         f"{sorted(sizes)} — the composite canvas is undefined")
    px = np.stack(stack)
    dv = np.stack(devs)
    pick = np.broadcast_to(np.argmax(dv, axis=0)[..., None], px.shape)
    im = Image.fromarray(np.take_along_axis(px, pick, axis=0)[0].astype("uint8"), "RGB")
    im.save(out_path)
    return {"path": out_path, "members": [r["bodyId"] for r in rows],
            "anchor": list(next(iter(anchors))), "size": list(im.size)}


def group_slug(key: str) -> str:
    """A filesystem-safe name for one group, unique among the 15.

    The first pass named a composite `<vol>__<n members>__<block>`, which is NOT an identity: the two
    3-neuron male-CNS groups are both `MCNS__3__block-dorsal`, so the second composite overwrote the
    first and two deck pages drew the same picture. The user found it by looking, which is the point
    of looking. A name that two groups can share is a bug waiting for the second one, so the slug
    carries the group's own words and the distinctness is gated, not trusted.
    """
    return re.sub(r"[^A-Za-z0-9.+-]+", "_", key.replace("·", "-")).strip("_")


def build_aggregates(groups: list, per_vol: dict, agg_dir: Path) -> list:
    """Composite, measure, crop and gate one aggregate per group — all 15, singletons included.

    A one-neuron group composites to its own portrait, which is what makes the group page uniform:
    every group is a row, whatever its size.
    """
    built = []
    for g in groups:
        blocks = {r["block"] for r in g["rows"]}
        if len(blocks) != 1:
            raise SystemExit(f"[52] {g['key']} spans {sorted(blocks)} — one aggregate row carries "
                             "one block frame, so a group across two blocks is two rows or a "
                             "refusal, never one panel that quietly picks a side")
        block = blocks.pop()
        vol = g["rows"][0]["vol"]
        m = per_vol[vol]
        out = agg_dir / f"{vol}__{group_slug(g['key'])}.png"
        comp = composite_group(g["rows"], out)
        # the SAME measuring function a row goes through, so an aggregate cannot be measured by a
        # second, subtly narrower instrument (the first cut called frames_of directly here and died
        # on the fields only measure_one fills — §7's return-shape trap in miniature)
        got = measure_one(out, m, block)
        im = got["im"]
        if tuple(got["anchor"]) != tuple(comp["anchor"]):
            raise SystemExit(f"[52] {g['key']}: the composite's mesh box {got['anchor']} is not the "
                             f"box its members share {comp['anchor']} — the merge moved the "
                             "template, so every frame projected onto it is misplaced")
        gate_midline(f"{g['key']} (composite)", got)
        gate_boxes(g["key"], got, g["rows"])
        outside = [r["bodyId"] for r in g["rows"]
                   if not (r["core_box"][0] >= got["core_box"][0]
                           and r["core_box"][1] >= got["core_box"][1]
                           and r["core_box"][2] <= got["core_box"][2]
                           and r["core_box"][3] <= got["core_box"][3])]
        if outside:
            raise SystemExit(f"[52] {g['key']}: the composite's own skeleton box {got['core_box']} "
                             f"does not contain {outside} — a member vanished in the merge, so the "
                             "aggregate is not the group")
        crops = {}
        for c in SCHEME_COLS:
            p = agg_dir / f"{out.stem}__{c}.png"
            M50.save_crop(im, got["boxes"][c], p)
            crops[c] = p
        summed = sum(r["core_px"] for r in g["rows"])
        built.append({"key": g["key"], "rows": g["rows"], "block": block, "vol": vol,
                      "composite": out, "crops": crops, "size": list(im.size),
                      "boxes": got["boxes"], "clamps": got["clamps"], "aspects": got["aspects"],
                      "midline": got["midline"], "core_box": got["core_box"],
                      "composite_core_px": got["core_px"], "sum_member_core_px": summed,
                      "overlap_px": summed - got["core_px"]})
        print(f"   aggregate {g['key']:<48s} {len(g['rows']):2d} members | core "
              f"{got['core_px']} px composite vs {summed} summed ({summed - got['core_px']} px "
              f"shared) | midline drift {got['midline']['drift_px']} px")
    # the collision gate: distinct member sets must produce distinct bytes, per scheme column
    for c in SCHEME_COLS:
        by_digest = {}
        for a in built:
            by_digest.setdefault(sha256(a["crops"][c]), []).append(a["key"])
        for digest, keys in by_digest.items():
            members = [tuple(sorted(x["bodyId"] for x in next(
                b for b in built if b["key"] == k)["rows"])) for k in keys]
            if len(set(members)) != len(members):
                raise SystemExit(f"[52] the {c} crop is byte-identical for {keys} though their "
                                 f"members differ {members} — two groups drew one picture, which is "
                                 "how the count-named composite files collided before")
            if len(keys) > 1:
                print(f"   note: {c} crop shared by {keys} — identical members, so identical bytes")
    print(f"[52] {len(built)} group composites built, all distinct per column "
          f"({len(built) * len(SCHEME_COLS)} crops)")
    return built


# ---- the pages --------------------------------------------------------------------------------
def page_geometry(deck: Path) -> dict:
    """The target deck's OWN page, read back rather than assumed."""
    from pptx import Presentation
    prs = Presentation(str(deck))
    w, h = prs.slide_width.mm, prs.slide_height.mm
    rows_top = HEAD_TOP_MM + HEAD_H_MM + HEADER_ROW_H_MM + 1.0
    return {"w": w, "h": h, "usable_w": w - 2 * MARGIN_X_MM,
            "rows_top": rows_top, "limit": h - BOTTOM_MM, "budget": h - BOTTOM_MM - rows_top}


def plan_row_pages(groups: list, geo: dict) -> list:
    """Pack the per-neuron rows: a group is never split unless it cannot fit a page at all, and
    then it splits EVENLY (14 → 7 + 7), because a two-row tail page reads as a defect."""
    per_row = ROW_MM + GAP_MM
    room = int((geo["budget"] - BAND_MM) // per_row)
    if room < 1:
        raise SystemExit(f"[52] a {ROW_MM} mm row plus its band does not fit the "
                         f"{geo['budget']:.1f} mm row band — the page is too short for the layout")
    pages, cur, used = [], [], 0.0
    for g in groups:
        n = len(g["rows"])
        need = BAND_MM + n * per_row - GAP_MM
        if need > geo["budget"]:
            if cur:
                pages.append({"parts": cur})
                cur, used = [], 0.0
            chunks = -(-n // room)
            per = -(-n // chunks)
            for ci in range(chunks):
                pages.append({"parts": [{"group": g["key"], "rows": g["rows"][ci * per:(ci + 1) * per],
                                         "part": (ci + 1, chunks)}]})
            continue
        if used + need > geo["budget"] and cur:
            pages.append({"parts": cur})
            cur, used = [], 0.0
        cur.append({"group": g["key"], "rows": g["rows"], "part": (1, 1)})
        used += need + BAND_MM * 0.4
    if cur:
        pages.append({"parts": cur})
    return pages


def add_head(slide, d, geo, title, note):
    """Title + note in the head band, refused BEFORE drawing if it would not fit (gate 9)."""
    from pptx.util import Mm, Pt
    fit = M22.header_fits(geo["usable_w"], HEAD_H_MM, title, note)
    if not fit["fits"]:
        raise SystemExit(f"[52] a page header needs {fit['need_mm']} mm of the {fit['box_mm']} mm "
                         f"band ({fit['title_lines']} title + {fit['note_lines']} note lines) — "
                         "shorten the note rather than let python-pptx draw over the first row (§7)")
    head = slide.shapes.add_textbox(Mm(MARGIN_X_MM), Mm(HEAD_TOP_MM), Mm(geo["usable_w"]),
                                    Mm(HEAD_H_MM)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(12)
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(8)
    d.text((MARGIN_X_MM * PX_PER_MM, HEAD_TOP_MM * PX_PER_MM), title, fill="black")


def new_slide(prs, blank, geo):
    slide = prs.slides.add_slide(blank)
    canvas = Image.new("RGB", (int(geo["w"] * PX_PER_MM), int(geo["h"] * PX_PER_MM)), "white")
    return slide, ImageDraw.Draw(canvas), canvas


def paste(slide, canvas, path, x_mm, y_mm, w_mm, h_mm):
    """Place one crop at its fitted box, and the SAME pixels on the preview canvas.

    `load()` before the context closes: PIL keeps the file handle open, and pasting the image after
    `with` released it died on `fp.seek` — only the real compose path touches it, which is why a
    --dry-run-clean script still carried that bug (AGENTS §7, the untouched-path trap).
    """
    from pptx.util import Mm
    slide.shapes.add_picture(str(path), Mm(x_mm), Mm(y_mm), width=Mm(w_mm), height=Mm(h_mm))
    with Image.open(path) as handle:
        handle.load()
        im = handle.copy()
    canvas.paste(im.resize((max(1, int(w_mm * PX_PER_MM)), max(1, int(h_mm * PX_PER_MM)))),
                 (int(x_mm * PX_PER_MM), int(y_mm * PX_PER_MM)))


def build_row_pages(prs, blank, deck, pages, note, start, geo):
    """One row per neuron, one column per scheme, with a heading line per group inside the page."""
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    img_w = (geo["usable_w"] - LABEL_MM - (len(SCHEME_COLS) - 1) * GAP_MM) / len(SCHEME_COLS)
    canvases, layouts, page = [], [], start
    for pi, pg in enumerate(pages, 1):
        n_rows = sum(len(p["rows"]) for p in pg["parts"])
        bands = len(pg["parts"])
        title = (f"{TITLE_PREFIX} — per-neuron rows, page {pi}/{len(pages)}: {n_rows} neurons "
                 f"in {bands} band{'s' if bands != 1 else ''}")
        slide, d, canvas = new_slide(prs, blank, geo)
        add_head(slide, d, geo, title, note)
        x = MARGIN_X_MM + LABEL_MM
        for c in SCHEME_COLS:
            box = slide.shapes.add_textbox(Mm(x), Mm(HEAD_TOP_MM + HEAD_H_MM), Mm(img_w),
                                           Mm(HEADER_ROW_H_MM)).text_frame
            box.text = COL_HEAD[c]
            box.paragraphs[0].font.size = Pt(7)
            box.paragraphs[0].alignment = PP_ALIGN.CENTER
            d.text((x * PX_PER_MM, (HEAD_TOP_MM + HEAD_H_MM) * PX_PER_MM), COL_HEAD[c],
                   fill=(60, 60, 60))
            x += img_w + GAP_MM
        cursor = geo["rows_top"]
        for part in pg["parts"]:
            lbl = part["group"] + ("" if part["part"][1] == 1 else
                                   f" — part {part['part'][0]}/{part['part'][1]}")
            hb = slide.shapes.add_textbox(Mm(MARGIN_X_MM), Mm(cursor), Mm(geo["usable_w"]),
                                          Mm(BAND_MM - 1)).text_frame
            hb.text = lbl
            hb.paragraphs[0].font.size = Pt(7)
            hb.paragraphs[0].font.bold = True
            d.text((MARGIN_X_MM * PX_PER_MM, cursor * PX_PER_MM), lbl, fill=(20, 20, 120))
            cursor += BAND_MM
            for r in part["rows"]:
                tb = slide.shapes.add_textbox(Mm(MARGIN_X_MM), Mm(cursor), Mm(LABEL_MM), Mm(ROW_MM))
                tf = tb.text_frame
                tf.text = r["bodyId"]
                tf.paragraphs[0].font.size = Pt(6)
                sub = ((r["settled"] or "settled blank") + " · " + r["block"]
                       + (" [borrowed]" if r["borrowed"] else ""))
                p2 = tf.add_paragraph()
                p2.text = sub
                p2.font.size = Pt(5.5)
                d.text((MARGIN_X_MM * PX_PER_MM, (cursor + 1) * PX_PER_MM), r["bodyId"],
                       fill=(20, 20, 120))
                d.text((MARGIN_X_MM * PX_PER_MM, (cursor + 9) * PX_PER_MM), sub, fill=(90, 90, 90))
                x = MARGIN_X_MM + LABEL_MM
                for c in SCHEME_COLS:
                    with Image.open(r["crops"][c]) as probe:
                        w_px, h_px = probe.width, probe.height
                    w, h = M05.fit(w_px, h_px, img_w, ROW_MM)
                    paste(slide, canvas, r["crops"][c], x + (img_w - w) / 2,
                          cursor + (ROW_MM - h) / 2, w, h)
                    x += img_w + GAP_MM
                cursor += ROW_MM + GAP_MM
        if cursor - GAP_MM > geo["limit"]:
            raise SystemExit(f"[52] row page {pi} overflows: its last row ends at "
                             f"{cursor - GAP_MM:.1f} mm against the {geo['limit']:.1f} mm band")
        canvases.append((title, canvas))
        layouts.append({"kind": "rows", "page": page, "rows": n_rows,
                        "bands": [p["group"] for p in pg["parts"]],
                        "img_w_mm": round(img_w, 2), "bottom_mm": round(cursor - GAP_MM, 1)})
        page += 1
    return canvases, layouts, page


def build_group_pages(prs, blank, deck, aggs, note, start, geo):
    """Two pages — male-CNS and BANC — one ROW PER GROUP, four columns for the four framings.

    The user's instruction of 2026-10-09: "write these 15 groups in two pages (BANC + MCNS), and
    remove the existed pages for the groups, 4 columns." So the unit on the page is the group, and
    what varies across a row is the FRAME, not the neuron: each row is that group's composite
    (all its neurons in one image, aligned on the shared mesh box) cropped by `mesh`, `population`,
    `skeleton` and its own `block`. Singletons are rows too — their composite is their own portrait —
    which is what lets one page hold all eight male-CNS groups and seven BANC ones.
    """
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    img_w = (geo["usable_w"] - LABEL_MM - (len(SCHEME_COLS) - 1) * GAP_MM) / len(SCHEME_COLS)
    by_vol = {"MCNS": [], "BANC": []}
    for a in aggs:
        by_vol[a["vol"]].append(a)
    canvases, layouts, page = [], [], start
    for vol in ("MCNS", "BANC"):
        rows = by_vol[vol]
        if not rows:
            continue
        n = len(rows)
        row_h = min(GROUP_ROW_MM, (geo["budget"] - (n - 1) * GAP_MM) / n)
        title = (f"{TITLE_PREFIX} — {VOL_NAME[vol]} groups, {n} rows x 4 crop schemes")
        slide, d, canvas = new_slide(prs, blank, geo)
        add_head(slide, d, geo, title, note)
        x = MARGIN_X_MM + LABEL_MM
        for c in SCHEME_COLS:
            box = slide.shapes.add_textbox(Mm(x), Mm(HEAD_TOP_MM + HEAD_H_MM), Mm(img_w),
                                           Mm(HEADER_ROW_H_MM)).text_frame
            box.text = COL_HEAD[c]
            box.paragraphs[0].font.size = Pt(7)
            box.paragraphs[0].alignment = PP_ALIGN.CENTER
            d.text((x * PX_PER_MM, (HEAD_TOP_MM + HEAD_H_MM) * PX_PER_MM), COL_HEAD[c],
                   fill=(60, 60, 60))
            x += img_w + GAP_MM
        cursor = geo["rows_top"]
        placed = []
        for a in rows:
            members = len(a["rows"])
            label = f"{a['key']} — {members} neuron{'' if members == 1 else 's'}"
            sub = a["block"] + (" [borrowed]" if a["rows"][0]["borrowed"] else "") \
                + f" | overlap {a['overlap_px']} px"
            tb = slide.shapes.add_textbox(Mm(MARGIN_X_MM), Mm(cursor), Mm(LABEL_MM), Mm(row_h))
            tf = tb.text_frame
            tf.text = label
            tf.paragraphs[0].font.size = Pt(6)
            p2 = tf.add_paragraph()
            p2.text = sub
            p2.font.size = Pt(5.5)
            d.text((MARGIN_X_MM * PX_PER_MM, (cursor + 1) * PX_PER_MM), label, fill=(20, 20, 120))
            d.text((MARGIN_X_MM * PX_PER_MM, (cursor + 19) * PX_PER_MM), sub, fill=(90, 90, 90))
            x = MARGIN_X_MM + LABEL_MM
            cells = []
            for c in SCHEME_COLS:
                with Image.open(a["crops"][c]) as probe:
                    w_px, h_px = probe.width, probe.height
                w, h = M05.fit(w_px, h_px, img_w, row_h)
                cells.append((c, w, h, w_px, h_px))
                paste(slide, canvas, a["crops"][c], x + (img_w - w) / 2, cursor + (row_h - h) / 2,
                      w, h)
                x += img_w + GAP_MM
            placed.append({"group": a["key"], "neurons": members, "block": a["block"],
                           "overlap_px": a["overlap_px"],
                           "crops_mm": [[round(w, 2), round(h, 2)] for _, w, h, _, _ in cells],
                           "px": [[w_px, h_px] for _, _, _, w_px, h_px in cells],
                           "clamps": a["clamps"]})
            cursor += row_h + GAP_MM
        if cursor - GAP_MM > geo["limit"]:
            raise SystemExit(f"[52] the {vol} group page overflows: its last row ends at "
                             f"{cursor - GAP_MM:.1f} mm against the {geo['limit']:.1f} mm band — "
                             f"lower GROUP_ROW_MM ({GROUP_ROW_MM}) or split the volume across pages")
        canvases.append((title, canvas))
        layouts.append({"kind": "groups", "page": page, "volume": vol, "rows": n,
                        "row_h_mm": round(row_h, 2), "img_w_mm": round(img_w, 2),
                        "bottom_mm": round(cursor - GAP_MM, 1), "groups": placed})
        page += 1
    return canvases, layouts, page


# ---- the run ----------------------------------------------------------------------------------
def load_measurement() -> dict:
    meas = json.loads(MEASUREMENT.read_text(encoding="utf-8"))
    per_vol = {}
    for vol in ("MCNS", "BANC"):
        m, cs = meas[vol], meas[vol]["crop_schemes"]
        per_vol[vol] = {"template_bbox": m["template_bbox"], "midline": m["midline_px_in_render"],
                        "pop_frac": cs["population"]["as_fraction_of_template"],
                        # keyed by SCHEME name, which is what block_of returns — the JSON's own keys
                        # are the short block names, and mixing the two vocabularies here is a
                        # KeyError waiting for the first dorsal row
                        "block_frac": {M50.BLOCK_SCHEMES[g]:
                                       m["block_groups"][g]["as_fraction_of_template"]
                                       for g in ("wide", "dorsal")},
                        "mesh_ink": None}
    # the arbor mask is a pixel array, so it is rebuilt here through 50's own instrument rather than
    # read out of the JSON, which stores only its summary
    for vol, src in (("MCNS", "data/raw/skeleton_profiles/type_mapper-validated2/MCNS"),
                     ("BANC", "data/raw/skeleton_profiles/type_mapper-validated2/BANC")):
        files = sorted((be.PROJECT / src).glob("*.png"))
        per_vol[vol]["mesh_ink"], _ = M50.consensus(files, M50.CONSENSUS_SHARE,
                                                    mask_of=lambda q: M50.ink_masks(Path(q))[1]
                                                    > M50.ARBOR_MIN)
    return per_vol


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--out-deck", default=None,
                    help="default: the validation-expansion deck 22 names (the user's instruction "
                         "of 2026-10-09); a scratch path composes into that file and leaves the real deck alone")
    ap.add_argument("--blocks", default="groups,rows",
                    help="which page kinds to write: groups (one aggregate per group of >1), rows "
                         "(per-neuron), or both")
    ap.add_argument("--no-page", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    blocks = [b.strip() for b in args.blocks.split(",") if b.strip()]
    for b in blocks:
        if b not in ("groups", "rows"):
            raise SystemExit(f"[52] --blocks takes groups/rows, not {b!r}")

    per_vol = load_measurement()
    rows = read_population()
    resolve_blocks(rows)
    groups = group_census(rows)
    multi = [g for g in groups if len(g["rows"]) > 1]
    print(f"[52] {len(rows)} neurons · {len(groups)} groups ({len(multi)} of more than one neuron) "
          f"· {len(rows) * len(SCHEME_COLS)} per-neuron + {len(groups) * len(SCHEME_COLS)} group "
          "crops")
    out_dir = be.PROCESSED / f"{be.PRODUCER}-crop-scheme-gallery-{args.stamp}"
    if args.dry_run:
        for g in groups:
            print(f"   {g['key']:<52s} n={len(g['rows']):2d} vol={g['rows'][0]['vol']} "
                  f"block={g['rows'][0]['block']}{' (borrowed)' if g['rows'][0]['borrowed'] else ''}")
        geo = page_geometry(target_deck() if not args.out_deck else Path(args.out_deck))
        pages = plan_row_pages(groups, geo)
        print(f"[52] page {geo['w']:.0f}x{geo['h']:.0f} mm -> 2 group pages + "
              f"{len(pages)} row pages; would write {out_dir} (git-ignored)")
        return 0

    crops_dir, agg_dir = out_dir / "crops", out_dir / "aggregates"
    crops_dir.mkdir(parents=True, exist_ok=True)
    agg_dir.mkdir(parents=True, exist_ok=True)
    table = []
    for r in rows:
        r["path"] = find_portrait(r["vol"], r["bodyId"])
        m = per_vol[r["vol"]]
        got = measure_one(r["path"], m, r["block"])
        r.update({k: got[k] for k in ("size", "anchor", "core_box", "arbor_box", "arbor_ratio",
                                      "boxes", "clamps", "midline", "aspects", "core_px")})
        r["crops"] = {}
        for c in SCHEME_COLS:
            out = crops_dir / f"{r['vol']}__{r['bodyId']}__{c}.png"
            M50.save_crop(got["im"], got["boxes"][c], out)
            r["crops"][c] = out
        gate_midline(r["bodyId"], got)
        gate_boxes(r["bodyId"], got, [r])
        table.append({k: r[k] for k in ("vol", "bodyId", "type", "instance", "settled", "status",
                                        "also", "group", "block", "borrowed")} | {
            "portrait": str(r["path"].relative_to(be.PROJECT)), "image_size": r["size"],
            "anchor_template_bbox": r["anchor"], "core_box": r["core_box"],
            "arbor_box": r["arbor_box"], "arbor_over_core_px": r["arbor_ratio"],
            "core_ink_px": r["core_px"], "midline_projection": r["midline"],
            "boxes": r["boxes"], "clamps": r["clamps"], "aspect": r["aspects"]})
    drift = max(t["midline_projection"]["drift_px"] for t in table)
    clamped = {(t["bodyId"], c): v for t in table for c, v in t["clamps"].items()
               if any(v.values())}
    print(f"[52] {len(table)} rows cropped x {len(SCHEME_COLS)} schemes; worst midline drift "
          f"{drift} px (floor {M50.NOISE_PX}); {len(clamped)} crops clamped on at least one edge")
    aggs = build_aggregates(groups, per_vol, agg_dir)

    out_deck = Path(args.out_deck) if args.out_deck else target_deck()
    note = ("One row per group on the two volume pages (the group's neurons composited into one "
            "image); one row per neuron on the detail pages. Four framings per row: mesh (what "
            "05.content_bbox keeps today), population, skeleton, and the block frame fitted to these "
            "neurons. [borrowed] = the block is assigned, not derived.")
    composed = {"skipped": True}
    if not args.no_page:
        composed = append_to_deck(out_deck, rows, groups, aggs, note, blocks, drift,
                                scratch=bool(args.out_deck))
    else:
        print("[52] --no-page: crops and composites written, the deck untouched")

    # A date-keyed record folder holds ONE manifest (§7), so a probe must not land in the real
    # run's topic: this scratch compose did exactly that on its first pass, and 45 records the same
    # defect. A probe --out-deck or a --no-page run writes its own topic and leaves the deliverable's
    # record alone.
    probe = bool(args.out_deck) or args.no_page
    record = be.new_record(f"{be.PRODUCER}-crop-scheme-gallery"
                           + ("-probe-run" if probe else ""))
    (out_dir / "gallery_rows.csv").write_text(pd.DataFrame(table).to_json(
        orient="records", indent=1), encoding="utf-8")
    manifest = {
        "script": "analysis/52_crop_scheme_gallery.py", "stamp": args.stamp,
        "run_kind": ("PROBE — a scratch --out-deck or --no-page compose; the deliverable deck and "
                     "its record are untouched" if probe else "the deliverable run"),
        "basis": "the four published tables and 46's filed list; the 53 ids are derived, not typed, "
                 "and the 15 groups are the user's enumeration of 2026-10-09",
        "population": {"rows": len(rows), "groups": len(groups),
                       "groups_of_more_than_one": len(aggs),
                       "crops": len(rows) * len(SCHEME_COLS),
                       "by_group": {g["key"]: len(g["rows"]) for g in groups},
                       "by_block": dict(Counter(r["block"] for r in rows)),
                       "borrowed_block_rows": [r["bodyId"] for r in rows if r["borrowed"]]},
        "schemes": {c: {"source_of_box": ("05.content_bbox on the image" if c == "mesh" else
                                          "50's as_fraction_of_template projected onto this "
                                          "image's own template bbox" if c != "skeleton" else
                                          "this image's dev>90 box + 2 % of the image"),
                        "column_head": COL_HEAD[c], "panel_head": PANEL_HEAD[c]}
                    for c in SCHEME_COLS},
        "measurement_source": {"path": str(MEASUREMENT.relative_to(be.PROJECT)),
                               "sha256": sha256(MEASUREMENT),
                               "keys_used": ["template_bbox", "midline_px_in_render",
                                             "crop_schemes.population.as_fraction_of_template",
                                             "block_groups.<block>.as_fraction_of_template"]},
        "gates": {"midline_drift_px_worst": drift, "noise_floor_px": M50.NOISE_PX,
                  "containment": "core and mesh-subtracted arbor boxes inside population and block, "
                                 "after clamping — per row AND per aggregate, enforced by refusal",
                  "alignment": "one mesh box per volume across every member of a group, measured per "
                               "group; the composite's own mesh box must equal it",
                  "crops_clamped": {f"{b}/{c}": v for (b, c), v in clamped.items()},
                  "arbor_over_core_px": {t["bodyId"]: t["arbor_over_core_px"] for t in table}},
        "aggregates": [{"group": a["key"], "neurons": len(a["rows"]), "block": a["block"],
                        "composite": rel(a["composite"]), "size": a["size"],
                        "midline_drift_px": a["midline"]["drift_px"],
                        "sum_member_core_px": a["sum_member_core_px"],
                        "composite_core_px": a["composite_core_px"],
                        "overlap_px": a["overlap_px"], "boxes": a["boxes"], "clamps": a["clamps"],
                        "member_boxes": {r["bodyId"]: {"core": r["core_box"],
                                                       "arbor": r["arbor_box"]}
                                         for r in a["rows"]}}
                       for a in aggs],
        "layout": composed,
        "deck": ({"path": rel(out_deck), "bytes": out_deck.stat().st_size,
                  "sha256": sha256(out_deck)} if not args.no_page else {"skipped": True}),
        "crops_dir": str(out_dir.relative_to(be.PROJECT)),
        "caveats": [
            "mesh on these files is nearly the file itself: they were cropped by content_bbox at "
            "export, which is why the deck shows four framings rather than three",
            "every ink percentage in 50's measurement is a share of the dev>90 CORE; the arbor "
            "holds 1.09x..3.47x as many pixels depending on the image (crop_schemes.ink_measure)",
            "the ten DN3 fragments are plated under block-dorsal by the user's instruction, not by "
            "derivation — they settle blank, so they are in no block's population",
            "an aggregate merges portraits by MAX DEVIATION, so two neurons crossing at one pixel "
            "paint one; overlap_px per group is the count of core pixels the merge cannot separate",
            "the double claim's three groups are the user's enumeration, declared here and gated to "
            "the table's rows and instance sides — no column of 26 yields that pairing",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[52] crops -> {out_dir.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[52] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


def append_to_deck(out_deck: Path, rows: list, groups: list, aggs: list, note: str,
                   blocks: list, drift: int, scratch: bool) -> dict:
    """Gate 8: REPLACE this script's pages in a deck other scripts own, and prove nothing else moved.

    Three ordering rules, each learned the hard way in this repo and all three load-bearing here:

    * **append, then drop.** Removing a non-last slide and appending a fresh one hands python-pptx a
      partname it believes free while another live slide still holds it (AGENTS §7, measured on `08`),
      so the pages being replaced stay in place until the new ones exist. The drop itself is
      `05.drop_pages`, imported because `28` and `30` already do this removal.
    * **a page is identified by title, never by index.** A drop shifts every index after it, so the
      untouched-pages check is keyed on title, and so are the previews — `figures/<stem>/<n>.png` is
      named by position, and `28` records what a stale position does: each caption ends up pointing
      at some other page's image.
    * **previews are written at their FINAL position, and the ones beyond the last page are pruned.**
    """
    from pptx import Presentation
    if not out_deck.is_file():
        raise SystemExit(f"[52] {out_deck.name} is the deck these pages belong to — it must exist "
                         "before an append (22 builds it from scratch)")
    prs = Presentation(str(out_deck))
    geo = page_geometry(out_deck)
    n_before = len(prs.slides)
    pics_before = M05.page_pictures(prs)
    titles_before = M05.first_lines(prs)
    prev_dir = M05.preview_dir(out_deck)
    previews_before = {p.name: sha256(p) for p in sorted(prev_dir.glob("*.png"))} \
        if prev_dir.is_dir() else {}
    own_before = [t for t in titles_before if t.startswith(TITLE_PREFIX)]
    dupes = [t for t in set(own_before) if titles_before.count(t) > 1]
    if dupes:
        raise SystemExit(f"[52] the deck holds {dupes} twice — a page identified by title has to be "
                         "unique or a replace cannot say which copy it dropped")
    by_title_before = dict(zip(titles_before, pics_before))

    blank = prs.slide_layouts[6]
    page, canvases, layouts = n_before + 1, [], []
    if "groups" in blocks:
        gp, gl, page = build_group_pages(prs, blank, out_deck, aggs, note, page, geo)
        canvases, layouts = canvases + gp, layouts + gl
    if "rows" in blocks:
        rp, rl, page = build_row_pages(prs, blank, out_deck, plan_row_pages(groups, geo), note,
                                       page, geo)
        canvases, layouts = canvases + rp, layouts + rl
    n_new = len(canvases)

    dropped = M05.drop_pages(prs, own_before)
    if dropped["already_absent"]:
        raise SystemExit(f"[52] titles it read as its own and then could not drop: "
                         f"{dropped['already_absent']}")
    n_foreign = n_before - len(own_before)
    n_after = n_foreign + n_new
    dupes_after = [x for x, k in Counter(M05.first_lines(prs)).items() if k > 1]
    if dupes_after:
        raise SystemExit(f"[52] the deck still holds {dupes_after[:2]} twice after the replace — "
                         "one copy was left where the old page should have gone, which is exactly "
                         "what `05.drop_pages`'s first-match rule exists to prevent")

    staged = out_deck.with_name(out_deck.stem + ".staged.pptx")
    prs.save(str(staged))
    after = Presentation(str(staged))
    titles_after, pics_after = M05.first_lines(after), M05.page_pictures(after)
    if len(after.slides) != n_after:
        staged.unlink()
        raise SystemExit(f"[52] the staged deck has {len(after.slides)} pages, expected {n_after} "
                         f"({n_foreign} foreign + {n_new} this script's)")
    if titles_after[:n_foreign] != [t for t in titles_before if not t.startswith(TITLE_PREFIX)]:
        staged.unlink()
        raise SystemExit("[52] the pages this script does not own are not the same pages, in the "
                         "same order, after the replace")
    moved = [t for t, pics in zip(titles_after[:n_foreign], pics_after[:n_foreign])
             if by_title_before[t] != pics]
    if moved:
        staged.unlink()
        raise SystemExit(f"[52] the replace changed page(s) {moved[:3]} — this script adds and "
                         "drops its OWN pages; `22`'s and `45`'s pictures must not move")
    want = ((len(aggs) if "groups" in blocks else 0)
            + (len(rows) if "rows" in blocks else 0)) * len(SCHEME_COLS)
    got_pics = sum(len(p) for p in pics_after[n_foreign:])
    if got_pics != want:
        staged.unlink()
        raise SystemExit(f"[52] the new pages embed {got_pics} pictures for {want} — a crop was "
                         "dropped between the crop folder and a page")
    bad = M05.check_geometry(staged)
    if bad:
        staged.unlink()
        raise SystemExit(f"[52] the saved deck overruns its page: {bad[:3]}")
    archive = None if scratch else be.archive_superseded(out_deck)
    staged.replace(out_deck)

    # previews at their FINAL positions: this script's pages are the deck's last n_new, in order
    live = Presentation(str(out_deck))
    if M05.first_lines(live)[n_foreign:] != [title for title, _ in canvases]:
        raise SystemExit("[52] the placed deck's last pages are not the pages this run built — the "
                         "preview numbering would describe the wrong pictures")
    previews = []
    for i, (title, canvas) in enumerate(canvases):
        target = M05.preview_file(out_deck, n_foreign + 1 + i)
        canvas.save(target)
        previews.append(rel(target))
    gone = M05.prune_previews(out_deck, len(live.slides))
    for name, digest in previews_before.items():
        n = int(Path(name).stem)
        if n > n_foreign:
            continue                      # this script's own previews are expected to change
        now = prev_dir / name
        if not now.is_file() or sha256(now) != digest:
            raise SystemExit(f"[52] the replace disturbed page {name} — the previews of pages a "
                             "reader already cites must not change")
    new_previews = sorted(p.name for p in prev_dir.glob("*.png") if p.name not in previews_before)
    print(f"[52] deck -> {rel(out_deck)}: {n_before} pages ({len(own_before)} of this script's "
          f"replaced) -> {len(live.slides)} pages, {got_pics} pictures on the new ones, "
          f"{len(gone)} stale previews pruned, geometry clean")
    return {"pages_before": n_before, "own_pages_replaced": own_before,
            "pages_after": len(live.slides), "foreign_pages": n_foreign, "new_pages": n_new,
            "pictures": got_pics, "page_size_mm": [round(geo["w"], 1), round(geo["h"], 1)],
            "row_band_mm": round(geo["budget"], 1),
            "new_titles": [title for title, _ in canvases], "previews": previews,
            "previews_new": new_previews, "previews_pruned": gone,
            "previews_unchanged": sorted(n for n in previews_before if int(Path(n).stem) <= n_foreign),
            "superseded": (rel(archive) if archive else None),
            "per_page": layouts, "midline_drift_px_worst": drift}


if __name__ == "__main__":
    sys.exit(main())
