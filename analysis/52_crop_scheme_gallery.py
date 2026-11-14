#!/usr/bin/env python
"""52 — the crop schemes drawn on the neurons they are assigned to: pages of the validation deck.

Question
    The user named 53 neurons across four published groups on 2026-10-09, added BANC's SMP217 (6
    more) on 2026-10-10, and the 198→197 fragment cut added the excluded CB3767, so the gallery is
    60 rows in 16 groups, each neuron visualized under
    **the crop scheme that applies to it** — its `block-wide` or `block-dorsal` frame, plus `mesh`,
    `population` and `skeleton` — following `docs/crop_guide.md`. The point is the comparison a single
    number cannot make: the same neurons, four framings, side by side.

Two page kinds, because the user's GROUPS are the unit (their instruction of 2026-10-09)
    1. **two group pages — male-CNS and BANC — one ROW PER GROUP, four columns for the four
       framings** ("write these 15 groups in two pages (BANC + MCNS), and remove the existed pages
       for the groups, 4 columns"). Each row is that group rendered as ONE scene whose members are
       layers sharing one legend name, so the exporter collapses them into a single profile while
       each neuron keeps its own colour (`07`'s documented trick) — crossing arbors blend the way
       DROCAT draws them instead of one overwriting another. Cropped by `mesh`, `population`,
       `skeleton` and the group's own `block`, a column compares the FRAME across groups;
    2. **per-neuron rows** (6 pages): one row per neuron, one column per scheme, packed group by
       group so a group never splits across a page except by a balanced split of its own. Each
       neuron's image is its own profile from the same render pass, at the same alpha and the same
       palette hue, so a row and the aggregate that contains it cannot disagree about what the
       neuron looks like.

The palette and the alpha are the user's (2026-10-10): "the neurons should use the palette of 21
types in figures/type_mapper-clock_profile_plate.pptx … Except the DN3 fragments, keep the current
red for it", and "use neuron alpha = 0.8 in these renderings". Both are render-time properties —
`05` refuses to plate a render whose palette sha differs from the table on disk, because the pixels
carry the palette they were drawn with — so this script renders rather than recolouring existing
PNGs, which would have stated an alpha the pixels never had.

One ink is overridden, and a colour change is a RE-RENDER, never a recolour
    The user (2026-11-10): the retyped CB2989 (`720575941473335616`, native `s-CPDN3E`, settled
    `s-CPDN3A`) is not discriminative in s-CPDN3A's palette green on BANC's green mesh — measured,
    CIE76 dE 32.5 from the mesh wash — so that ONE neuron draws `NEURON_HUE_OVERRIDE`'s darker,
    non-green purple instead of its settled letter's hue. Because a hue is a render-time property,
    changing it invalidates every scene that carries the neuron — the volume's portraits scene
    (one scene holds every neuron of the volume) and each group aggregate whose members include
    it — while the scenes that carry no overridden neuron are untouched. `--reuse-stamp NAME`
    reuses those scenes from NAME's stamp (the same reuse `--skip-render` does, per scene rather
    than per run), so a one-neuron recolour does not re-render seventeen scenes.
    Both are written INTO the deck `22.deck_path()` names — `figures/<producer>-validation-expansion
    .pptx` — because the user asked for A4 like that deck and its pages added there directly. The
    standalone A4-landscape gallery this script first produced is retired beside the other
    superseded generations: one figure family, one deck.

Why four framings and not three
    `mesh` on these files is nearly the file itself — they were cropped by `05.content_bbox` when
    `45`/`22` exported them — so a three-column page would show the baseline and two crops of the
    same frame. The user chose four: `mesh`, `population`, `skeleton`, and the neuron's own block.

Every pixel on these pages is drawn by this script, through DROCAT's own skeleton backend, at
`neuron_alpha 0.8`; the frames all come from `records/…/midline_measurement.json`, which `50` owns.
What is NOT re-rendered is anything above these pages: `22`'s and `45`'s pages keep their own
0.5-alpha pixels, so the deck is multi-alpha and each page's own note line names its alpha. `50`, `05` and `22` are IMPORTED, never
copied: the ink split, the box convention, the fraction projection, the padding, the block lookup,
the header-fit measurement and a page's picture identity all come from the files that define them.

The 60 neurons are DERIVED, not typed
    `MCNS_validated_245.csv`  the six `SMP227` rows (3 settling `s-CPDN3B`, 3 `s-CPDN3D`), the four
        `5thsLNv_LNd6` rows, and the 26 `route_added` rows grouped by source and settled letter
        (14 `s-CPDN3C`, 6 `s-CPDN3D`, 6 `s-CPDN3A`).
    `BANC_validated_197.csv`  the six rows whose `match_annotation` is `retyped_clock`, grouped by
        the letter each settles (`DN1pD` carries two, which is the user's "2 DN1pD together"), the
        six `SMP217` rows the user added on 2026-10-10 (gated to be exactly the table's `not_mapped`
        class, all settling `s-CPDN3A` on a curator's annotation with no token and no mapper value,
        which is a DIFFERENT basis from male-CNS's `SMP217 → s-CPDN3A` row of 24's window rule), and
        the one `verified_added` row (`SMP540`).
    `BANC_validated_unmatched22_edgelist.csv`  the ten curated neurons `46` draws into `DN3
        fragments`, plus the validated-table fragment exclusion CB3767 `720575941487532610` that
        the 2026-10-28 198→197 cut removed; the eleven make the `DN3 fragments` group, ten kept
        from the curation and one read out of `BANC_validated_198.csv` for its settled letter.
    A row that is asked for and not found in a table refuses the run, and so does a selected row with
    no image on disk — the deck's population is the intersection, measured both ways.

The groups are the user's enumeration, and it is finer than any column
    Sixteen groups: `SMP227` by letter (2), the double claim as {13531, 14633} + 11901 + 12254 (3),
    the 26 `route_added` by source and letter (3), BANC's retyped by letter (5), the fragments (1),
    `SMP540` (1), plus BANC's `SMP217` (1) added 2026-10-10. All but the double-claim split are read
    off the tables. That one is DECLARED
    (`DOUBLE_CLAIM_GROUPS`) and gated: it must partition exactly the rows the table holds for that
    type, AND the two-neuron group must be the volume's `_L` instance — which is what the user's list
    actually is, so the declaration stays a rule rather than a transcription, and a roster change
    names the drift instead of regrouping silently.

Which block, and the one borrowed answer
    `50.block_of(settled_type)` resolves a letter through the SAME `BLOCK_GROUPS` prefix rule that
    built the blocks, and a neuron resolving to zero or two blocks refuses the row. The ten curated
    DN3 fragments settle BLANK — they are in no block's population — and the user assigned them
    `block-dorsal` anyway, so `borrowed: true` rides in the row's caption and in the manifest rather
    than being silently folded into the column. The eleventh fragment is the validated exclusion
    CB3767: its settled letter is read from the 198 provenance (`s-CPDN3C`) and its own block is
    `block-dorsal`, but it keeps the borrowed frame and the group's red.

Gates (each refuses rather than drawing something plausible)
    1. the population: every asked id resolves through its table, every selected row is on disk, and
       the census is 60 rows / 16 groups / 9 of more than one neuron — printed from measurement,
       not asserted (53 and 15 were the 2026-10-09 census; BANC's SMP217 added 6 and 1, and the
       2026-10-28 fragment exclusion added 1);
    2. the block: one hit per settled letter, and ONE block per group — an aggregate panel carries
       one frame, so a group spanning two blocks is two pages or a refusal, never one lying panel;
    3. the alpha and the palette: every image — each of the 60 profiles and each of the 16
       aggregates — comes from a scene whose own `render_params.json` says `neuron_alpha 0.8`, this
       column, this dataset and this layer count, and its hues are read from
       `user_data/clock_neuron_palette.csv` through `04.load_palette`, which refuses a type with no
       entry or one colour serving two types. `22`/`45` drew their pages at 0.5 and `04` plates at
       0.6, so a page that states 0.8 has to prove it, not inherit it;
    4. the aggregate's alignment: the rendered group's mesh box must EQUAL the box its members'
       profiles share (male-CNS 1332×790 at (28,29,1304,761), BANC 1899×627 at (26,29,1871,598)).
       If it did not, the row and the aggregate containing it would be cropped by different frames,
       which is the one thing a row of comparisons may not do;
    5. containment: every member's core AND arbor box inside the group's projected `population` and
       `block` crops after clamping — the same law as the rows, now on the aggregate;
    6. the midline: each profile's own mirror fit, and each aggregate's, within `50.NOISE_PX` of the
       volume's projected line — a frame placed by fraction on the wrong brain is the failure;
    7. clamps published per crop, never absorbed (guide §8);
    8. the APPEND is additive: every pre-existing page's ordered list of embedded-picture digests is
       identical before and after, the pre-existing previews are byte-identical, the appended pages
       embed exactly the pictures this run wrote, and a title of this script's own already in the
       deck refuses the run rather than appending a second copy;
    9. every header passes `22.header_fits` before it is drawn, because a python-pptx box does not
       clip (AGENTS §7), and the saved deck is re-opened with `05.check_geometry`.

Outputs
    `figures/<producer>-validation-expansion.pptx` — this script's 9 pages over the deck's own 10,
    replacing its own earlier 9 (pages 11-19), and `figures/<deck stem>/<11..19>.png` previews.
    The pre-append bytes supersede to `archive/`; a scratch `--out-deck` leaves that decision to
    the caller.
    `data/processed/<producer>-crop-scheme-gallery-<stamp>/{crops,aggregates,gallery_rows.csv}`
    (ignored), and `records/<date>_<producer>-crop-scheme-gallery/{run_manifest.json, record.md,
    provenance.json}`.

Usage
    python analysis/52_crop_scheme_gallery.py [--stamp NAME] [--out-deck PATH]
        [--blocks groups,rows] [--skip-render] [--reuse-stamp NAME] [--only SUBSTR]
        [--no-page] [--consensus-src VOL=DIR,...] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

MEASUREMENT = (be.RECORDS / "2026-10-09_type_mapper-cropping-midline-test"
               / "midline_measurement.json")
TABLE_MCNS = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
TABLE_BANC = be.PROJECT / "data/clock_validated_expanded/BANC_validated_197.csv"
#: The pre-exclusion 198 table stays as PROVENANCE for the one fragment the 197 cut removed; the
#: active population and every membership gate read the 197 table.
TABLE_BANC_198 = be.PROJECT / "data/clock_validated_expanded/BANC_validated_198.csv"
LIST_46 = be.PROJECT / "data/clock_validated_expanded/BANC_validated_unmatched22_edgelist.csv"
#: The on-disk portrait inventory this script used to read (`px_<bodyId>.png` under three earlier
#: stamps' crop folders, plus a named fallback for SMP540's `full.png`) is GONE: since the
#: 2026-10-10 pass every image is rendered by this script and certified against its own scene's
#: `render_params.json`, so a lookup that could only ever find a pre-0.5 pixel was a surface that
#: reported its own absence. It was still here when that pass landed — pyflakes cannot see an
#: uncalled function, and only reading the population asked why nothing called it.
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
M04 = load_module("render04", "04_export_clock_profiles.py")
#: `219` owns the CIE76 Lab conversion the palette-separation floors are stated in; imported so
#: the override ink's gate reads the same dE the rest of the repo gates on, not a second copy of
#: the formula.
M219 = load_module("upstream_groups_palette", "219_upstream_bilateral_groups.py")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    """A project-relative path where one exists, absolute for a `--out-deck` scratch outside the
    repo. Delegates to `05.display_path`, which owns the rule: `45`'s scratch compose crashed twice
    — once in its own copy, once in `22`'s builder — because three files spelled one predicate."""
    return M05.display_path(path)


# ---- the population, in the user's groups -----------------------------------------------------
def read_population() -> list:
    """The 60 rows, each carrying the table that named it and the user's group it belongs to."""
    mcns = pd.read_csv(TABLE_MCNS, dtype=str).fillna("")
    banc = pd.read_csv(TABLE_BANC, dtype=str).fillna("")
    banc_198 = pd.read_csv(TABLE_BANC_198, dtype=str).fillna("")
    e46 = pd.read_csv(LIST_46, dtype=str).fillna("")
    # itertuples rows are NAMEDTUPLES — `r["source"]` raises "tuple indices must be integers",
    # which AGENTS §7 already records for 41 (§7: a checker's own arithmetic is code too)
    frags = sorted({r.source for r in e46.itertuples()
                    if r.target == "DN3 fragments" and r.source.isdigit()})
    if len(frags) != 11:
        raise SystemExit(f"[52] 46's filed list draws {len(frags)} DN3 fragments, not 11")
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
        raise SystemExit("[52] some DN3 fragment neurons are back in 35's published 197 table — "
                         "they were removed by 27 or the 2026-10-28 fragment cut, so a crop of "
                         "them is not a crop of the population")
    # Exactly one of the eleven is the fragment-only cell the 198→197 cut removed. Its native
    # name and settled letter live in the pre-exclusion table; reading them from there keeps the
    # deck's caption honest without putting the cell back into the active population.
    removed = banc_198[banc_198.bodyId.isin(frags)]
    if len(removed) != 1:
        raise SystemExit(f"[52] {len(removed)} filed fragments are in the 198 provenance table, "
                         "not the one validated exclusion the 197 cut removed")
    removed = removed.iloc[0]
    removed_block = M50.block_of(removed.settled_type)
    if len(removed_block) != 1:
        raise SystemExit(f"[52] the excluded fragment {removed.bodyId} settles "
                         f"{removed.settled_type!r}, which resolves to {removed_block} — the "
                         "borrowed frame is not a block of the table")
    for b in frags:
        if b == removed.bodyId:
            rows.append({"vol": "BANC", "bodyId": b, "type": removed.type,
                         "instance": removed.instance, "settled": removed.settled_type,
                         "status": "removed (validated fragment exclusion)",
                         "also": removed.fafb_mapped_type,
                         "group": "BANC · DN3 fragments (borrowed)",
                         "block": removed_block[0], "borrowed": True})
        else:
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
    # BANC's SMP217 joined by the user's request of 2026-10-10. Its key names its BASIS, the way
    # `retyped →` and `verified addition` name theirs, because male-CNS already carries a row called
    # `SMP217 → s-CPDN3A` whose six neurons arrived through 24's window rule: same name, same letter,
    # same count, different evidence, and a reader who confuses them would be reading a curator's
    # eye as an allocation.
    s217 = banc[banc.type == "SMP217"]
    if len(s217) != 6:
        raise SystemExit(f"[52] BANC carries {len(s217)} SMP217 rows, not 6")
    notmapped = sorted(banc[banc.mapper_status == "not_mapped"].bodyId)
    if notmapped != sorted(s217.bodyId):
        raise SystemExit("[52] BANC's `not_mapped` class is no longer exactly the SMP217 rows — the "
                         "group is named by a type and gated against a status, and if the two sets "
                         "part company the figure must be re-asked, not re-scoped silently")
    if set(s217.settled_type) != {"s-CPDN3A"} or set(s217.custom_annotation) != {"s-CPDN3A"}:
        raise SystemExit(f"[52] BANC's SMP217 settles {sorted(set(s217.settled_type))} on "
                         f"{sorted(set(s217.custom_annotation))} — the group's key states one letter")
    if (s217.fafb_mapped_type != "").any() or (s217.match_annotation != "").any():
        raise SystemExit("[52] BANC's SMP217 now carries a mapper value or a disposition token, so "
                         "`curated, no flow` in its key is no longer true of it")
    n += take(banc, banc.type == "SMP217",
              "BANC · SMP217 (curated, no flow) → s-CPDN3A", "BANC")
    if n != len(rows) or len(rows) != 60:
        raise SystemExit(f"[52] the gallery resolves to {len(rows)} rows, not 60")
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


# ---- the render: the plate's palette, at the alpha the user set -------------------------------
#: The user's instruction of 2026-10-10: the neurons carry the 21-type palette of
#: `figures/type_mapper-clock_profile_plate.pptx`, and these pages are drawn at neuron alpha 0.8.
#: Both are RENDER-time properties — `05` refuses to plate a render whose palette sha differs from
#: the table on disk, because "the pixels carry the palette they were rendered with" — so neither is
#: obtainable by editing the existing PNGs. `22` and `45` draw at 0.5 and `04` at 0.6; 0.8 is a third
#: value, which is exactly why every image below is certified against the scene that made it rather
#: than assumed to match.
NEURON_ALPHA = 0.8
VIEWPORT, SCALE = "1600x900", 2          # the plate's framing, so §4's projection still applies
DATASETS = {"MCNS": "male-cns:v1.0", "BANC": "banc_v888"}
#: the DN3 fragments (ten curated + the validated exclusion) keep red by the user's instruction.
#: It is `22.GROUP_HUE`'s fragments red —
#: imported, not retyped — and it is also the palette's own `LNd_CRY-`, which the record states: no
#: group in this figure contains an LNd_CRY- neuron, so the two do not collide here.
FRAGMENT_HUE = M22.GROUP_HUE["unmatched_fragments"]   # the token, which is what 22 keys on

#: The user's instruction of 2026-11-10: the retyped CB2989 (`720575941473335616`, native
#: `s-CPDN3E`, settled `s-CPDN3A`) is not discriminative in s-CPDN3A's palette green on BANC's
#: green mesh — measured, CIE76 dE 32.5 from the mesh wash — so this ONE neuron draws a darker,
#: non-green ink instead of its settled letter's. `#8e24aa` is `219`'s deck purple: L* 37.7,
#: dark enough that `50`'s `dev > 90` classifier reads the tubes as skeleton ink, and its
#: closest in-use page mate (DN2's `#393b79`) sits 46.5 dE away — past the floor below. Declared
#: by bodyId and gated: an id the population does not hold refuses the run.
NEURON_HUE_OVERRIDE = {
    "720575941473335616": {
        "color": "#8e24aa",
        "reason": "the user, 2026-11-10: the palette green is not discriminative on BANC's "
                  "green mesh — darker, non-green ink for this retyped neuron",
    },
}
OVERRIDE_DE_FLOOR = 25   # `219`'s deck-wide CIE76 floor, applied to the override ink vs page mates


def hue_of(r: dict, palette: dict) -> str:
    """The palette colour for one neuron: its settled letter, the fragments' red, or an override."""
    if r["bodyId"] in NEURON_HUE_OVERRIDE:
        return NEURON_HUE_OVERRIDE[r["bodyId"]]["color"]
    if r["settled"] in M04.TYPE_HUE_OVERRIDE:
        return M04.TYPE_HUE_OVERRIDE[r["settled"]]
    if r["borrowed"]:
        return FRAGMENT_HUE
    if r["settled"] in palette:
        return palette[r["settled"]]
    raise SystemExit(f"[52] {r['bodyId']} settles {r['settled']!r}, which has no entry in "
                     f"{M04.PALETTE_FILE} — the deck cannot colour a neuron the plate has no hue for, "
                     "and inventing one here is how a figure leaves the shared vocabulary")


def carries_override(r: dict) -> bool:
    """True when a row's ink differs from the plain palette — any scene holding it must re-render,
    because a hue is a render-time property (`--reuse-stamp` refreshes exactly these scenes)."""
    return r["bodyId"] in NEURON_HUE_OVERRIDE or r["settled"] in M04.TYPE_HUE_OVERRIDE


def render_scene(col: str, layers: list, labels: list, hues: list, out_dir: Path, tag: str) -> Path:
    """One scene through DROCAT's own skeleton backend, then its per-layer export.

    The kwargs are `45.scene_for`'s — viewport 1600x900 at scale 2, tube mode, the column's native
    mesh at `04.mesh_alpha(col)`, synapses skipped — because a figure that changes the framing changes
    where §3's frames land, and §4's whole argument is that the fraction travels only when the
    template lands where it was measured. What differs is `neuron_alpha` (0.8, the user's) and that
    the hues come from the plate's palette table.
    """
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html

    out_dir.mkdir(parents=True, exist_ok=True)
    before = {s.name for s in out_dir.glob("plot-3d_*")}
    hexv = M04.BRAIN_MESH_HEX[col].lstrip("#")
    vs = VisualizeSkeleton(
        dataset=DATASETS[col], token="", output_dir=str(out_dir),
        neuron_layers=[[int(b) for b in grp] for grp in layers],
        custom_layer_names=labels, neuron_colors=hues, legend_mode="layer",
        skip_synapse=True, neuron_alpha=NEURON_ALPHA, skeleton_mode="tube",
        synapse_mode="cone", brain_mesh="native",
        brain_mesh_color=(int(hexv[0:2], 16), int(hexv[2:4], 16), int(hexv[4:6], 16),
                          M04.mesh_alpha(col)),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=SCALE)
    started = time.time()
    vs.plot_neurons()
    fresh = sorted({s.name for s in out_dir.glob("plot-3d_*")} - before)
    if not fresh:
        raise SystemExit(f"[52] {tag}: plot_neurons() wrote no new scene folder in {out_dir}")
    scene = out_dir / fresh[-1]
    pages = sorted(scene.glob("*.html"))
    if not pages:
        raise SystemExit(f"[52] {tag}: {scene.name} holds no page HTML")
    w, h = (int(v) for v in VIEWPORT.lower().split("x"))
    export_individuals_from_html(str(pages[0]),
                                 output_dir=str(scene / "individual_profiles"),
                                 granularity="legend", views=["front"], scale=SCALE,
                                 width=w, height=h, auto_crop=True, background_color=None,
                                 verbose=True)
    secs = round(time.time() - started, 1)
    (scene / "render_params.json").write_text(json.dumps(
        {"column": col, "tag": tag, "layers": len(labels), "granularity": "legend",
         "dataset": DATASETS[col], "neuron_alpha": NEURON_ALPHA, "mesh_alpha": M04.mesh_alpha(col),
         "palette_file": M04.PALETTE_FILE, "viewport": VIEWPORT, "scale": SCALE,
         "seconds": secs, "rendered_at": time.strftime("%F %T")}, indent=2) + "\n",
        encoding="utf-8")
    print(f"   scene {tag:<46s} {scene.name} | {len(labels)} layers | {secs} s")
    return scene


def certify(scene: Path, col: str, layers: int) -> dict:
    """The certificate: this image was drawn by THIS scene, at 0.8, on this column, of these layers.

    `21` records why a reused stage must not be trusted from a directory listing: one stamp folder
    can hold two volumes, and the last writer wins a shared key. So the alpha, the column and the
    layer count are read back from the scene's own `render_params.json`, and an absent or mismatched
    field refuses rather than defaulting.
    """
    f = scene / "render_params.json"
    if not f.is_file():
        raise SystemExit(f"[52] {scene.name} records no render_params.json — an uncertified render is "
                         "not evidence of the alpha its pixels carry")
    p = json.loads(f.read_text(encoding="utf-8"))
    for key, want in (("neuron_alpha", NEURON_ALPHA), ("column", col), ("layers", layers),
                      ("dataset", DATASETS[col])):
        if p.get(key) != want:
            raise SystemExit(f"[52] {scene.name}: render_params {key}={p.get(key)!r}, expected "
                             f"{want!r} — the figure claims {NEURON_ALPHA} on a scene drawn otherwise")
    return p


def fresh_portraits(col: str, mine: list, root: Path) -> dict:
    """One volume's portraits scene, exported per neuron — the inner half of `render_all`, shared
    with `mixed_render` so the two render paths cannot drift about what a portrait is."""
    scene = render_scene(col, [[int(r["bodyId"])] for r in mine],
                         [f"n{r['bodyId']}" for r in mine], [r["hue"] for r in mine],
                         root / "portraits" / col, f"{col} portraits")
    certify(scene, col, len(mine))
    profiles = scene / "individual_profiles"
    out = {}
    for r in mine:
        hit = sorted(profiles.glob(f"front_*n{r['bodyId']}*.png"))
        if len(hit) != 1:
            raise SystemExit(f"[52] {r['bodyId']} matched {len(hit)} exported profiles in "
                             f"{profiles} — one neuron, one source image")
        out[r["bodyId"]] = hit[0]
    return out


def fresh_aggregate(g: dict, root: Path) -> Path:
    """One group's aggregate scene — every member as its own layer under ONE shared name: at
    granularity 'legend' the exporter collapses the layers into a single profile while each
    neuron keeps its own colour, which is `07`'s documented trick and what makes an aggregate a
    RENDER rather than a merge — so crossing arbors blend the way DROCAT draws them and no pixel
    is lost to a max operator."""
    col = g["rows"][0]["vol"]
    scene = render_scene(col, [[int(r["bodyId"])] for r in g["rows"]],
                         [group_slug(g["key"])] * len(g["rows"]),
                         [r["hue"] for r in g["rows"]],
                         root / "aggregates" / col, f"{col} · {g['key']}")
    certify(scene, col, len(g["rows"]))
    hit = sorted((scene / "individual_profiles").glob(f"front_*{group_slug(g['key'])}*.png"))
    if len(hit) != 1:
        raise SystemExit(f"[52] group {g['key']} matched {len(hit)} aggregate profiles — "
                         "the exporter names a collapsed layer by its shared label")
    return hit[0]


def render_all(rows: list, groups: list, root: Path, only: str) -> dict:
    """Draw every neuron once (the rows) and every group once (the aggregates)."""
    out = {"portraits": {}, "aggregates": {}}
    for col in ("MCNS", "BANC"):
        mine = [r for r in rows if r["vol"] == col]
        if only and only.lower() not in col.lower():
            continue
        out["portraits"].update(fresh_portraits(col, mine, root))
    for g in groups:
        if only and only.lower() not in g["key"].lower():
            continue
        out["aggregates"][g["key"]] = fresh_aggregate(g, root)
    (root / "render_index.json").write_text(json.dumps(
        {k: {kk: str(vv) for kk, vv in v.items()} for k, v in out.items()}, indent=2) + "\n",
        encoding="utf-8")
    return out


def reuse_render(root: Path, rows: list, groups: list) -> dict:
    """--skip-render: read the scene index this stamp wrote, and certify each file still exists.

    `21`'s rule for a reused stage: the marker decides, and an absent or ambiguous one redraws
    rather than being assumed. Here an absent index is a refusal, because silently falling back to
    the pre-2026-10-10 portraits would put 0.5-alpha pixels into a page that says 0.8.
    """
    f = root / "rendered" / "render_index.json"
    if not f.is_file():
        raise SystemExit(f"[52] --skip-render but {f} does not exist — render once, or drop the flag")
    idx = json.loads(f.read_text(encoding="utf-8"))
    out = {"portraits": {k: Path(v) for k, v in idx["portraits"].items()},
           "aggregates": {k: Path(v) for k, v in idx["aggregates"].items()}}
    missing = [r["bodyId"] for r in rows if r["bodyId"] not in out["portraits"]]
    missing += [g["key"] for g in groups if g["key"] not in out["aggregates"]]
    if missing:
        raise SystemExit(f"[52] --skip-render cannot serve {missing[:4]} — no rendered file indexed "
                         f"for them under {root}")
    for pth in list(out["portraits"].values()) + list(out["aggregates"].values()):
        if not pth.is_file():
            raise SystemExit(f"[52] the index names {pth}, which is not on disk")
        # .../rendered/<KIND>/<COL>/plot-3d_*/individual_profiles/<file>.png
        scene, col = pth.parent.parent, pth.parent.parent.parent.name
        params = certify(scene, col, json.loads((scene / "render_params.json").read_text(
            encoding="utf-8"))["layers"])
        assert params["granularity"] == "legend"
    return out


def mixed_render(rows: list, groups: list, root: Path, old_stamp: str) -> tuple:
    """--reuse-stamp OLD: reuse every scene that carries no overridden neuron, re-render the rest.

    A hue is a render-time property, so a one-neuron recolour invalidates only the scenes that
    carry that neuron — the volume's portraits scene (one scene holds every neuron of the volume)
    and each group aggregate whose members include it. Everything else keeps OLD's pixels, which
    `certify` still vouches for: the alpha, the column, the layer count and the dataset live in
    each scene's own render_params.json, and the scenes that stay were drawn with the same hues
    they would be drawn with now. The merged index lands under THIS stamp's rendered/, so a later
    --skip-render reads one generation's description no matter which stamp its pixels came from.
    """
    old_file = (be.PROCESSED / f"{be.PRODUCER}-crop-scheme-gallery-{old_stamp}"
                / "rendered" / "render_index.json")
    if not old_file.is_file():
        raise SystemExit(f"[52] --reuse-stamp {old_stamp}: {old_file} does not exist — there is "
                         "nothing to partially reuse; render fresh or drop the flag")
    old = json.loads(old_file.read_text(encoding="utf-8"))
    out = {"portraits": {}, "aggregates": {}}
    reused = {"portraits": [], "aggregates": []}
    fresh = {"portraits": [], "aggregates": []}

    def take_reused(kind: str, key, pth):
        p = Path(pth) if pth else None
        if not p or not p.is_file():
            raise SystemExit(f"[52] --reuse-stamp: no reused {kind} on disk for {key!r} ({pth})")
        scene, col = p.parent.parent, p.parent.parent.parent.name
        params = certify(scene, col, json.loads((scene / "render_params.json").read_text(
            encoding="utf-8"))["layers"])
        assert params["granularity"] == "legend"
        return p

    for col in ("MCNS", "BANC"):
        mine = [r for r in rows if r["vol"] == col]
        if any(carries_override(r) for r in mine):
            out["portraits"].update(fresh_portraits(col, mine, root))
            fresh["portraits"].append(f"{col} portraits ({len(mine)} neurons re-exported)")
        else:
            for r in mine:
                out["portraits"][r["bodyId"]] = take_reused("portrait", r["bodyId"],
                                                            old["portraits"].get(r["bodyId"]))
            reused["portraits"].append(f"{col} portraits ({len(mine)} neurons)")
    for g in groups:
        if any(carries_override(r) for r in g["rows"]):
            out["aggregates"][g["key"]] = fresh_aggregate(g, root)
            fresh["aggregates"].append(g["key"])
        else:
            out["aggregates"][g["key"]] = take_reused("aggregate", g["key"],
                                                      old["aggregates"].get(g["key"]))
            reused["aggregates"].append(g["key"])
    (root / "render_index.json").write_text(json.dumps(
        {k: {kk: str(vv) for kk, vv in out[k].items()} for k in ("portraits", "aggregates")},
        indent=2) + "\n", encoding="utf-8")
    print(f"[52] mixed render from stamp {old_stamp}: reused "
          f"{len(reused['portraits']) + len(reused['aggregates'])} scene sets, re-rendered "
          f"{fresh['portraits']} + {fresh['aggregates']} (the scenes carrying an overridden hue)")
    return out, {"mode": f"mixed reuse of stamp {old_stamp}", "reused": reused, "fresh": fresh}


# ---- the aggregate: one image per group, built from the members' own pixels -------------------
def group_slug(key: str) -> str:
    """A filesystem-safe name for one group, unique among the 15.

    The first pass named a composite `<vol>__<n members>__<block>`, which is NOT an identity: the two
    3-neuron male-CNS groups are both `MCNS__3__block-dorsal`, so the second overwrote the first and
    two deck pages drew one picture. The user found it by looking. A name two groups can share is a
    bug waiting for the second one, so the slug carries the group's own words — and it is also the
    legend name the aggregate scene is exported under, so the file a page reads is named by the thing
    it shows.
    """
    return re.sub(r"[^A-Za-z0-9.+-]+", "_", key.replace("·", "-")).strip("_")


def build_aggregates(groups: list, per_vol: dict, agg_dir: Path, rendered: dict) -> list:
    """Measure, crop and gate each group's RENDERED aggregate.

    The merge that used to live here (`composite_group`, per-pixel max deviation over the members'
    portraits) is gone: the user asked for the plate's palette and neuron alpha 0.8, both of which
    are render-time properties, so an aggregate is now drawn as one scene with its members as
    layers sharing one legend name — which blends crossing arbors the way DROCAT does instead of
    collapsing them, and retires the `overlap_px` caveat with it. What the merge owned and this
    keeps is the precondition: every member portrait and the aggregate must land on ONE mesh box,
    because §4's fraction projection is only meaningful if it is.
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
        src = rendered["aggregates"][g["key"]]
        got = measure_one(src, m, block)
        im = got["im"]
        shared = {tuple(r["anchor"]) for r in g["rows"]}
        if shared != {tuple(got["anchor"])}:
            raise SystemExit(
                f"[52] {g['key']}: the rendered aggregate's mesh box {tuple(got['anchor'])} is not "
                f"the box its members' portraits share {shared.pop()} — the aggregate and the rows "
                "would then be cropped by different frames, which is the one thing a row of "
                "comparisons may not do")
        gate_midline(f"{g['key']} (aggregate)", got)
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
            p = agg_dir / f"{vol}__{group_slug(g['key'])}__{c}.png"
            M50.save_crop(im, got["boxes"][c], p)
            crops[c] = p
        summed = sum(r["core_px"] for r in g["rows"])
        built.append({"key": g["key"], "rows": g["rows"], "block": block, "vol": vol,
                      "source": src, "crops": crops, "size": list(im.size),
                      "boxes": got["boxes"], "clamps": got["clamps"], "aspects": got["aspects"],
                      "midline": got["midline"], "core_box": got["core_box"],
                      "aggregate_core_px": got["core_px"], "sum_member_core_px": summed,
                      "hue": g["rows"][0]["hue"]})
        print(f"   aggregate {g['key']:<48s} {len(g['rows']):2d} members rendered as one scene | "
              f"core {got['core_px']} px (members alone sum to {summed}) | midline drift "
              f"{got['midline']['drift_px']} px | {g['rows'][0]['hue']}")
    # the collision gate, kept from the merge pass and now pointed at the render: two groups with
    # different members must never land on the same bytes in any column. It fired on the first pass,
    # where composites were named by member COUNT and male-CNS's two 3-neuron groups overwrote each
    # other — a name two things can share is not an identity, and no in-memory gate can see it.
    for c in SCHEME_COLS:
        by_digest = {}
        for a in built:
            by_digest.setdefault(sha256(a["crops"][c]), []).append(a["key"])
        for digest, keys in by_digest.items():
            members = {k: tuple(sorted(x["bodyId"] for x in next(
                b for b in built if b["key"] == k)["rows"])) for k in keys}
            if len(set(members.values())) != len(members):
                raise SystemExit(f"[52] the {c} crop is byte-identical for {list(members)} though "
                                 f"their members differ {list(members.values())} — two groups drew "
                                 "one picture")
    print(f"[52] {len(built)} group aggregates measured and cropped, all distinct per column "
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
                excluded = (" (excluded)" if r["status"]
                            == "removed (validated fragment exclusion)" else "")
                sub = ((r["settled"] or "settled blank") + excluded + " · " + r["block"]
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
                + f" | rendered, \u03b1 {NEURON_ALPHA}"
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
                           "hue": a["hue"], "neuron_alpha": NEURON_ALPHA,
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
#: Where each volume's mesh-subtraction consensus comes from. The consensus must be built from
#: renders drawn with the SAME mesh alpha as this run's own scenes: the arbor mask is
#: `(dev > ARBOR_MIN) & ~consensus`, and a consensus measured on 0.02-alpha mesh leaves the
#: darker 0.03 mesh (BANC since 2026-10-10) standing after subtraction — the leftover ink then
#: inflates every member's arbor box to the mesh extent and gate 5 rightly refuses. Measured on
#: the SMP217 fragment scene before this was parameterized.
CONSENSUS_SRC_DEFAULT = {
    "MCNS": "data/raw/skeleton_profiles/type_mapper-validated2/MCNS",
    "BANC": "data/raw/skeleton_profiles/type_mapper-validated2/BANC",
}


def load_measurement(consensus_src: dict) -> dict:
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
    # the arbor mask is a pixel array, so it is rebuilt here through 50's own instrument rather
    # than read out of the JSON, which stores only its summary — from `consensus_src`, the
    # same-alpha render set per volume
    for vol, src in consensus_src.items():
        files = sorted((be.PROJECT / src).glob("*.png"))
        if not files:
            raise SystemExit(f"[52] {vol}: consensus source {be.PROJECT / src} holds no PNG — "
                             "the mesh subtraction has nothing to subtract")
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
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse the scenes this stamp already rendered (their render_index.json "
                         "certifies the alpha); an absent index refuses, because the alternative is "
                         "0.5-alpha pixels on a page that states 0.8")
    ap.add_argument("--reuse-stamp", default=None, metavar="NAME",
                    help="reuse every scene of this earlier stamp that carries no overridden hue "
                         "(NEURON_HUE_OVERRIDE), re-render the rest — a hue is a render-time "
                         "property, so the scenes carrying the neuron recolour only by re-render; "
                         "the merged render index lands under this --stamp")
    ap.add_argument("--only", default=None, metavar="SUBSTR",
                    help="render only the scenes whose volume or group key contains SUBSTR — the "
                         "smallest group is a 30-second check that the pipeline works before the "
                         "seventeen-scene run")
    ap.add_argument("--no-page", action="store_true")
    ap.add_argument("--consensus-src", default=None,
                    help="VOL=DIR pairs — the per-volume render set the mesh-subtraction "
                         "consensus is built from, relative to the project root. Must be drawn "
                         "with the SAME mesh alpha as this run's scenes; default: "
                         "MCNS/BANC from type_mapper-validated2")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    blocks = [b.strip() for b in args.blocks.split(",") if b.strip()]
    for b in blocks:
        if b not in ("groups", "rows"):
            raise SystemExit(f"[52] --blocks takes groups/rows, not {b!r}")
    consensus_src = dict(CONSENSUS_SRC_DEFAULT)
    if args.consensus_src:
        for pair in args.consensus_src.split(","):
            vol, _, path = pair.partition("=")
            if vol.strip() not in consensus_src or not path.strip():
                raise SystemExit(f"[52] --consensus-src takes VOL=DIR with VOL in "
                                 f"{sorted(consensus_src)}, got {pair!r}")
            consensus_src[vol.strip()] = path.strip()

    per_vol = load_measurement(consensus_src)
    rows = read_population()
    resolve_blocks(rows)
    # the hue belongs to the neuron, not to the render: a --skip-run reuse must colour the same way
    # a fresh render does, so the palette is read here and `r["hue"]` is set once for both paths
    palette = M04.load_palette(sorted({r["settled"] for r in rows if r["settled"]}))
    for r in rows:
        r["hue"] = hue_of(r, palette)
    dead = sorted(set(NEURON_HUE_OVERRIDE) - {r["bodyId"] for r in rows})
    dead_types = sorted(set(M04.TYPE_HUE_OVERRIDE) - {r["settled"] for r in rows})
    if dead or dead_types:
        raise SystemExit(f"[52] overrides name absent population members: ids {dead}, types "
                         f"{dead_types} — a dead override is a silent promise, so it refuses rather "
                         "than colouring nothing")
    for r in (x for x in rows if carries_override(x)):
        # only DIFFERENT inks are page mates to separate from: neurons of one type legitimately
        # share a hue (the palette convention), so equal hues are not a discriminability failure.
        mates = {x["hue"] for x in rows if x["vol"] == r["vol"] and x["hue"] != r["hue"]}
        mates.add(FRAGMENT_HUE)
        close = {m: round(M219.de76(r["hue"], m), 1) for m in sorted(mates)
                 if M219.de76(r["hue"], m) < OVERRIDE_DE_FLOOR}
        if close:
            raise SystemExit(f"[52] the override ink {r['hue']} for {r['bodyId']} sits closer than "
                             f"{OVERRIDE_DE_FLOOR} CIE76 dE to {close} — a hue that near a page "
                             "mate recreates the indistinguishability the override exists to fix")
        print(f"[52] hue override: {r['bodyId']} (settled {r['settled']}) draws {r['hue']} "
              f"(L* {M219.lab76(r['hue'])[0]:.0f}), not the palette's {palette[r['settled']]}")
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
    render_root = out_dir / "rendered"
    render_info = None
    if args.skip_render:
        rendered = reuse_render(out_dir, rows, groups)
    elif args.reuse_stamp:
        rendered, render_info = mixed_render(rows, groups, render_root, args.reuse_stamp)
    else:
        rendered = render_all(rows, groups, render_root, args.only)
    crops_dir.mkdir(parents=True, exist_ok=True)
    agg_dir.mkdir(parents=True, exist_ok=True)
    table = []
    for r in rows:
        # the row image is the neuron's OWN rendered profile, at the same alpha and from the same
        # palette as its group's aggregate — the two are now two exports of one render, so a row and
        # the aggregate that contains it cannot disagree about what the neuron looks like
        r["path"] = rendered["portraits"][r["bodyId"]]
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
    aggs = build_aggregates(groups, per_vol, agg_dir, rendered)

    out_deck = Path(args.out_deck) if args.out_deck else target_deck()
    note = ("One row per group on the two volume pages, each group rendered as ONE scene; one row "
            "per neuron on the detail pages. Four framings per row: mesh (what 05.content_bbox keeps "
            "today), population, skeleton, the block frame fitted to these neurons. Colour is the "
            "plate's 21-type palette at neuron alpha 0.8; [borrowed] = the block is assigned.")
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
        "basis": "the four published tables and 46's filed list; the 60 ids are derived, not typed, "
                 "and the 16 groups are that enumeration plus BANC's SMP217 (2026-10-10) and the "
                 "validated fragment exclusion (2026-10-28)",
        "population": {"rows": len(rows), "groups": len(groups),
                       # `len(aggs)` stood here, which is EVERY group: an aggregate is drawn for a
                       # singleton too, so the field reported 16 while the line above printed 9 for
                       # the same fact. One computation, read by both (`multi` at the census print).
                       "groups_of_more_than_one": len(multi),
                       "crops": len(rows) * len(SCHEME_COLS),
                       "by_group": {g["key"]: len(g["rows"]) for g in groups},
                       "by_block": dict(Counter(r["block"] for r in rows)),
                       "borrowed_block_rows": [r["bodyId"] for r in rows if r["borrowed"]],
                       "neuron_hue_override": {
                           k: {**v, "settled": next(r["settled"] for r in rows if r["bodyId"] == k)}
                           for k, v in NEURON_HUE_OVERRIDE.items()}},
        "render": render_info or {"mode": "reuse of this stamp (--skip-render)" if args.skip_render
                                  else "fresh render of every scene"},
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
        # Two numbers, two names. `drift` is the WORST OVER THE ROWS (each is one neuron against
        # its own mirror fit); the aggregates drift more because a wide group's mesh box is wider
        # than any member's, and the fourth pass measured 3 px on the fourteen-neuron
        # `CB4091 -> s-CPDN3C` scene while the row worst was 1 px. One field called
        # `midline_drift_px_worst` published the row number beside an aggregate claim, which is
        # §7's "one fact, two values" in a manifest key.
        "gates": {"midline_drift_px_worst_rows": drift,
                  "midline_drift_px_worst_aggregates":
                      max((a["midline"]["drift_px"] for a in aggs), default=0),
                  "noise_floor_px": M50.NOISE_PX,
                  "containment": "core and mesh-subtracted arbor boxes inside population and block, "
                                 "after clamping — per row AND per aggregate, enforced by refusal",
                  "alignment": "one mesh box per volume across every member of a group, measured per "
                               "group; the composite's own mesh box must equal it",
                  "crops_clamped": {f"{b}/{c}": v for (b, c), v in clamped.items()},
                  "arbor_over_core_px": {t["bodyId"]: t["arbor_over_core_px"] for t in table}},
        "aggregates": [{"group": a["key"], "neurons": len(a["rows"]), "block": a["block"],
                        "source_scene": rel(a["source"].parent), "aggregate_png": rel(a["source"]),
                        "size": a["size"], "hue": a["hue"], "neuron_alpha": NEURON_ALPHA,
                        "midline_drift_px": a["midline"]["drift_px"],
                        "sum_member_core_px": a["sum_member_core_px"],
                        "aggregate_core_px": a["aggregate_core_px"],
                        "boxes": a["boxes"], "clamps": a["clamps"],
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
            "the ten curated DN3 fragments are plated under block-dorsal by the user's instruction, "
            "not by derivation — they settle blank, so they are in no block's population; the "
            "eleventh is the validated exclusion CB3767 720575941487532610, whose s-CPDN3C is read "
            "from the 198 provenance and whose own block is block-dorsal",
            f"every pixel of both page kinds was drawn at neuron alpha {NEURON_ALPHA} from "
            f"{M04.PALETTE_FILE}; 22's and 45's pages above these were drawn at 0.5, so the deck is "
            "multi-alpha and each page's own note line names its alpha",
            "the double claim's three groups are the user's enumeration, declared here and gated to "
            "the table's rows and instance sides — no column of 26 yields that pairing",
            "the retyped CB2989 720575941473335616 draws NEURON_HUE_OVERRIDE's purple, not its "
            "settled letter's palette green (the user, 2026-11-10: green is not discriminative on "
            "BANC's green mesh); BANC's other s-CPDN3A-settled neurons (the SMP217 group) keep the "
            "palette green, because the override is by bodyId for the one neuron it names",
        ],
    }
    # A date-keyed record folder holds ONE manifest (§7), so a second pass of this topic on the
    # same day lands HERE and would replace the first pass's paper. Measured 2026-10-10: the fifth
    # pass overwrote the fourth's, and only `git show HEAD:` brought it back.
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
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
            "per_page": layouts, "midline_drift_px_worst_rows": drift,
            "midline_drift_px_worst_aggregates": max((a["midline"]["drift_px"] for a in aggs),
                                                     default=0)}


if __name__ == "__main__":
    sys.exit(main())
