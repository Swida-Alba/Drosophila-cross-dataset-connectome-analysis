#!/usr/bin/env python
"""52 — the crop schemes drawn on the neurons they are assigned to: a gallery deck.

Question
    The user named 53 neurons across four published groups and asked for each one visualized under
    **the crop scheme that applies to it** — its `block-wide` or `block-dorsal` frame, plus `mesh`
    and `skeleton` — following `crop_guide.md`. The point of the deck is the comparison a single
    number cannot make: the same neuron, four framings, on one row.

Why four columns and not three
    `mesh` on these files is nearly the file itself — they were cropped by `05.content_bbox` when
    `45`/`22` exported them — so a three-column page would show the baseline and two crops of the
    same frame. The user chose four: `mesh`, `population`, `skeleton`, and the neuron's own block.

Nothing is rendered here. Every pixel is read from a PNG that already exists, and every frame comes
from `records/…/midline_measurement.json`, which `50` owns. `50`, `05` and `22` are IMPORTED, never
copied (§1, §4): the ink split, the box convention, the fraction projection, the padding, the block
lookup and the header-fit measurement all come from the files that define them.

The 53 neurons are DERIVED, not typed
    `MCNS_validated_245.csv`  the six `SMP227` rows (3 settling `s-CPDN3B`, 3 `s-CPDN3D`), the four
        `5thsLNv_LNd6` rows, and the 26 `route_added` rows grouped by settled letter (14 `s-CPDN3C`,
        6 `s-CPDN3D`, 6 `s-CPDN3A`).
    `BANC_validated_198.csv`  the six rows whose `match_annotation` is `retyped_clock`, and the one
        `verified_added` row (`SMP540`).
    `BANC_unmatched22_validated_edgelist.csv`  the ten neurons `46` draws into `DN3 fragments`.
    A row that is asked for and not found in a table refuses the run, and so does a table row that
    appears in no group — the deck's population is the intersection, measured both ways.

Which block, and the one borrowed answer
    `50.block_of(settled_type)` resolves a letter through the SAME `BLOCK_GROUPS` prefix rule that
    built the blocks, and a neuron resolving to zero or two blocks refuses the row. The ten DN3
    fragments settle BLANK — they are in no block's population — and the user assigned them
    `block-dorsal` anyway; that is the one place the rule is overridden, so `borrowed: true` rides in
    the row's caption and in the manifest rather than being silently folded into the column.

Gates (each refuses rather than drawing something plausible)
    1. the population: every asked id resolves through its table, every table row selected is on
       disk, and the census is 53 rows / 9 slides / 212 crops — printed from the measurement;
    2. the block: one hit per settled letter, or the run names the letter and both block lists;
    3. containment: the neuron's own ink box must lie inside the projected `block-*` AND
       `population` crop AFTER clamping — checked on the `dev > 90` CORE and on the mesh-subtracted
       ARBOR (`50.arbor_measure`), because the core cut is what fitted the frames and the arbor is
       what the reader sees;
    4. the midline: each portrait's own mirror fit must agree with the volume's projected midline
       within `50.NOISE_PX`, or a frame placed by fraction is being placed on the wrong brain;
    5. clamps are published per crop, never absorbed (§8's rule);
    6. every header passes `22.header_fits` before it is drawn, because a python-pptx box does not
       clip (§7), and the saved deck is re-opened with `05.check_geometry`.

Outputs
    `figures/<producer>-crop_scheme_gallery.pptx` + `figures/<stem>/<n>.png` previews (TRACKED —
    the user chose a deliverable over a test artifact; a previous generation supersedes to
    `archive/`, never overwritten in place)
    `data/processed/<producer>-crop-scheme-gallery-<stamp>/` the 212 crops and the per-crop table (ignored)
    `records/<date>_<producer>-crop-scheme-gallery/{run_manifest.json, record.md, provenance.json}`

Usage
    python analysis/52_crop_scheme_gallery.py [--stamp NAME] [--out-deck PATH] [--no-page] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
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
#: A4 LANDSCAPE, deliberately. Four crop columns at the plate's portrait width give each cell
#: 38.8 mm — on the 14-row page that is 29x17 mm, and a dorsal arbor in a full-brain frame stops
#: being readable at that size, which defeats the only thing this deck is for. Landscape gives
#: 62 mm per column (46x28 mm on the 14-row page). `05.check_geometry` reads the presentation's own
#: page size, so nothing else in the shared helpers assumes portrait.
PAGE_W_MM, PAGE_H_MM = 297.0, 210.0
MARGIN_MM, LABEL_MM, GAP_MM = 8.0, 30.0, 1.6
#: the head band is three stacked zones, and the first pass drew the note THROUGH the column
#: headers because both sat inside one box (found by rendering the deck, not by any gate)
HEAD_TOP_MM, HEAD_H_MM, HEADER_ROW_H_MM = 3.0, 14.0, 4.5
TOP_BAND_MM = HEAD_TOP_MM + HEAD_H_MM + HEADER_ROW_H_MM      # rows start below all of it
MAX_ROW_MM = 40.0
#: a group longer than this paginates: 14 rows on one page leaves 11 mm per
#: crop, which is a thumbnail of a thumbnail, and the deck exists to be READ
MAX_ROWS_PAGE = 8
PX_PER_MM = 8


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


def read_population() -> list:
    """The 53 rows, each carrying the table that named it and the slide it belongs on."""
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

    def take(df, mask, slide, vol, block=None, borrowed=False):
        sel = df[mask]
        for r in sel.itertuples():
            rows.append({"vol": vol, "bodyId": r.bodyId, "type": r.type,
                         "settled": r.settled_type, "status": r.mapper_status,
                         "also": r.fafb_mapped_type, "slide": slide,
                         "block": block, "borrowed": borrowed})
        return len(sel)

    s227 = mcns[mcns.type == "SMP227"]
    n = 0
    for letter in sorted(set(s227.settled_type)):
        n += take(mcns, (mcns.type == "SMP227") & (mcns.settled_type == letter),
                  f"MCNS · SMP227 settled {letter}", "MCNS")
    n += take(mcns, mcns.type == "5thsLNv_LNd6", "MCNS · 5thsLNv_LNd6 double claim", "MCNS")
    route = mcns[mcns.mapper_status == "route_added"]
    if len(route) != 26:
        raise SystemExit(f"[52] male-CNS has {len(route)} route_added rows, not 26")
    for (subj, letter), k in sorted(Counter(zip(route.type, route.settled_type)).items()):
        n += take(mcns, (mcns.mapper_status == "route_added") & (mcns.type == subj)
                  & (mcns.settled_type == letter), f"MCNS · {subj} → {letter}", "MCNS")
    retyped = banc[banc.match_annotation == "retyped_clock"]
    if len(retyped) != 6:
        raise SystemExit(f"[52] BANC carries {len(retyped)} retyped_clock rows, not 6")
    n += take(banc, banc.match_annotation == "retyped_clock", "BANC · retyped by eye", "BANC")
    bfrags = banc[banc.bodyId.isin(frags)]
    if len(bfrags) != 0:
        raise SystemExit(f"[52] {len(bfrags)} fragment neurons are in 35's published table — they "
                         "were removed by 27, so a crop of them is not a crop of the population")
    for b in frags:
        rows.append({"vol": "BANC", "bodyId": b, "type": "", "settled": "", "status":
                     "removed (unmatched_fragments)", "also": "", "slide":
                     "BANC · DN3 fragments", "block": "block-dorsal", "borrowed": True})
        n += 1
    added = banc[banc.mapper_status == "verified_added"]
    if len(added) != 1:
        raise SystemExit(f"[52] BANC carries {len(added)} verified additions, not 1")
    n += take(banc, banc.mapper_status == "verified_added", "BANC · SMP540, the verified addition",
              "BANC")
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


def measure_one(path: Path, m: dict, block: str) -> dict:
    """Every box this neuron can be cropped by, in THIS image's coordinates, with its clamps."""
    im, dev, mesh, skel = M50.ink_masks(path)
    anchor = M50.bbox(mesh)
    core = M50.bbox(skel)
    tpl = m["template_bbox"]
    boxes, clamps = {}, {}
    cur = M05.content_bbox(im)
    boxes["mesh"] = [cur[0], cur[1], cur[2] - 1, cur[3] - 1] if cur else None
    boxes["population"] = M50.from_fraction(m["pop_frac"], anchor)
    boxes["skeleton"], clamped_skel, _ = M50.pad_box(core, im.size)
    clamps["skeleton"] = clamped_skel
    boxes["block"] = M50.from_fraction(m["block_frac"][block], anchor)
    for name in ("mesh", "population", "block"):
        b = boxes[name]
        clamps[name] = {"left": max(0, -b[0]), "top": max(0, -b[1]),
                        "right": max(0, b[2] - (im.width - 1)),
                        "bottom": max(0, b[3] - (im.height - 1))}
        boxes[name] = [max(0, b[0]), max(0, b[1]), min(im.width - 1, b[2]),
                       min(im.height - 1, b[3])]
    arbor = M50.arbor_measure(dev, skel, m["mesh_ink"], anchor, tpl)
    own_fit = M50.mirror_axis(mesh)["axis_px"]
    frac_mid = (m["midline"] - tpl[0]) / (tpl[2] - tpl[0])
    aw = anchor[2] - anchor[0] + 1
    proj_mid = int(round(anchor[0] + frac_mid * aw))
    return {"im": im, "size": list(im.size), "anchor": list(anchor), "core_box": list(core),
            "arbor_box": list(arbor["arbor_box"]) if arbor else None,
            "arbor_ratio": arbor["ratio"] if arbor else None,
            "boxes": boxes, "clamps": clamps, "midline": {"projected": proj_mid,
                                                          "own_fit": own_fit,
                                                          "drift_px": abs(proj_mid - own_fit)}}


def gate_row(r: dict, m: dict) -> None:
    """Gates 3 and 4 on one neuron: containment on both masks, and the midline under the frame."""
    if r["midline"]["drift_px"] > M50.NOISE_PX:
        raise SystemExit(f"[52] {r['path'].name}: the volume midline projects to "
                         f"x={r['midline']['projected']} while this image's own mirror fit says "
                         f"{r['midline']['own_fit']} — {r['midline']['drift_px']} px apart, past the "
                         f"{M50.NOISE_PX} px noise floor")
    for col in ("population", "block"):
        box = r["boxes"][col]
        for tag, b in (("core", r["core_box"]), ("arbor", r["arbor_box"])):
            if b and not (b[0] >= box[0] and b[1] >= box[1] and b[2] <= box[2] and b[3] <= box[3]):
                raise SystemExit(f"[52] {r['path'].name}: the {col} crop {box} cuts this neuron's "
                                 f"{tag} box {b} — a frame that was fitted to a block is clipping a "
                                 f"member of it"
                                 + (" (a borrowed frame, so the row must be re-labelled, not the "
                                    "gate loosened)" if r.get("borrowed") else ""))


def compose(out_deck: Path, slides: list, note: str, title: str) -> dict:
    """Nine A4 pages: one row per neuron, one column per scheme, nothing stretched."""
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN

    prs = M05.new_deck()
    from pptx.util import Mm as _Mm
    prs.slide_width, prs.slide_height = _Mm(PAGE_W_MM), _Mm(PAGE_H_MM)   # landscape, see the constant
    blank = prs.slide_layouts[6]
    block_w = PAGE_W_MM - 2 * MARGIN_MM
    img_w = (block_w - LABEL_MM - (len(SCHEME_COLS) - 1) * GAP_MM) / len(SCHEME_COLS)
    previews, page = [], 0
    pages = []
    for s in slides:
        n = len(s["rows"])
        chunks = -(-n // MAX_ROWS_PAGE)
        # BALANCED, not greedy: 10 rows under a cap of 8 must become 5 + 5, not 8 + 2 — a two-row
        # tail page is the layout a reader takes for a defect, and the row height is set by the
        # page's own row count, so an even split also means every page of a group is comparable
        per = -(-n // chunks)
        for ci in range(chunks):
            pages.append({"key": s["key"], "part": (ci + 1, chunks),
                          "rows": s["rows"][ci * per:(ci + 1) * per]})
    layouts = []
    for s in pages:
        page += 1
        n = len(s["rows"])
        usable = PAGE_H_MM - MARGIN_MM - TOP_BAND_MM - 4
        row_h = min(MAX_ROW_MM, (usable - (n - 1) * GAP_MM) / n)
        col_h = {}
        for c in SCHEME_COLS:
            asp = max(r["aspects"][c] for r in s["rows"])
            col_h[c] = min(row_h, img_w / asp)
        part = "" if s["part"][1] == 1 else f" (part {s['part'][0]}/{s['part'][1]})"
        head_txt = f"{title} · {s['key']} — {n} neurons{part}"
        if not M22.header_fits(block_w, HEAD_H_MM, head_txt, note, 14.0, 8.0)["fits"]:
            raise SystemExit(f"[52] page {page}'s header does not fit its band — shorten it rather "
                             "than let python-pptx draw over the first row (§7)")
        slide = prs.slides.add_slide(blank)
        head = slide.shapes.add_textbox(Mm(MARGIN_MM), Mm(HEAD_TOP_MM), Mm(block_w),
                                        Mm(HEAD_H_MM)).text_frame
        head.text = head_txt
        head.paragraphs[0].font.size = Pt(14)
        para = head.add_paragraph()
        para.text = note
        para.font.size = Pt(8)
        canvas = Image.new("RGB", (int(PAGE_W_MM * PX_PER_MM), int(PAGE_H_MM * PX_PER_MM)), "white")
        d = ImageDraw.Draw(canvas)
        d.text((MARGIN_MM * PX_PER_MM, HEAD_TOP_MM * PX_PER_MM), head_txt, fill="black")
        x = MARGIN_MM + LABEL_MM
        for c in SCHEME_COLS:
            box = slide.shapes.add_textbox(Mm(x), Mm(HEAD_TOP_MM + HEAD_H_MM),
                                           Mm(img_w), Mm(HEADER_ROW_H_MM)).text_frame
            box.text = COL_HEAD[c]
            box.paragraphs[0].font.size = Pt(7)
            box.paragraphs[0].alignment = PP_ALIGN.CENTER
            d.text((x * PX_PER_MM, (HEAD_TOP_MM + HEAD_H_MM) * PX_PER_MM), COL_HEAD[c],
                   fill=(60, 60, 60))
            x += img_w + GAP_MM
        for i, r in enumerate(s["rows"]):
            top = TOP_BAND_MM + i * (row_h + GAP_MM)
            label = (f"{r['bodyId']}\n{r['settled'] or 'settled blank'} · {r['block']}"
                     if r["borrowed"] else f"{r['bodyId']}\n{r['settled']} · {r['block']}")
            tb = slide.shapes.add_textbox(Mm(MARGIN_MM), Mm(top), Mm(LABEL_MM),
                                          Mm(row_h)).text_frame
            tb.text = label.split("\n")[0]
            tb.paragraphs[0].font.size = Pt(6)
            p2 = tb.add_paragraph()
            p2.text = label.split("\n")[1] + (" [borrowed]" if r["borrowed"] else "")
            p2.font.size = Pt(5.5)
            d.text(((MARGIN_MM + 1) * PX_PER_MM, (top + 2) * PX_PER_MM), label.split("\n")[0],
                   fill=(20, 20, 120))
            d.text(((MARGIN_MM + 1) * PX_PER_MM, (top + 10) * PX_PER_MM),
                   label.split("\n")[1] + (" [borrowed]" if r["borrowed"] else ""), fill=(90, 90, 90))
            x = MARGIN_MM + LABEL_MM
            for c in SCHEME_COLS:
                path = r["crops"][c]
                # load() before the context closes: PIL keeps the file handle, and pasting the
                # image after `with` released it died on `fp.seek` — the compose path only runs on a
                # real page, which is why a --dry-run-clean script still had this in it (§7)
                with Image.open(path) as handle:
                    handle.load()
                    im = handle.copy()
                h = min(col_h[c], img_w / (im.width / im.height))
                w = h * im.width / im.height
                slide.shapes.add_picture(str(path), Mm(x + (img_w - w) / 2),
                                         Mm(top + (row_h - h) / 2), width=Mm(w), height=Mm(h))
                canvas.paste(im.resize((max(1, int(w * PX_PER_MM)), max(1, int(h * PX_PER_MM)))),
                             (int((x + (img_w - w) / 2) * PX_PER_MM),
                              int((top + (row_h - h) / 2) * PX_PER_MM)))
                x += img_w + GAP_MM
        target = M05.preview_file(out_deck, page)
        canvas.save(target)
        previews.append(str(target.relative_to(be.PROJECT)))
        layouts.append({"key": s["key"], "part": f"{s['part'][0]}/{s['part'][1]}", "rows": n,
                        "row_h_mm": round(row_h, 2),
                        "col_h_mm": {k: round(v, 2) for k, v in col_h.items()}})
    out_deck.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_deck)
    return {"pages": page, "previews": previews, "per_slide": layouts}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--out-deck", default=str(be.FIGURES / f"{be.PRODUCER}-crop_scheme_gallery.pptx"))
    ap.add_argument("--no-page", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    meas = json.loads(MEASUREMENT.read_text(encoding="utf-8"))
    per_vol = {}
    for vol in ("MCNS", "BANC"):
        m = meas[vol]
        cs = m["crop_schemes"]
        per_vol[vol] = {"template_bbox": m["template_bbox"], "midline": m["midline_px_in_render"],
                        "pop_frac": cs["population"]["as_fraction_of_template"],
                        # keyed by SCHEME name, which is what block_of returns — the JSON's own
                        # keys are the short block names, and mixing the two vocabularies here is a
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

    rows = read_population()
    resolve_blocks(rows)
    out_dir = be.PROCESSED / f"{be.PRODUCER}-crop-scheme-gallery-{args.stamp}"
    crops_dir = out_dir / "crops"
    print(f"[52] {len(rows)} neurons · {len({r['slide'] for r in rows})} slides · "
          f"{len(rows) * len(SCHEME_COLS)} crops planned")
    if args.dry_run:
        for r in rows[:60]:
            print(f"   {r['vol']:<5}{r['bodyId']:<21}{r['settled'] or '-':<16}{r['block']}"
                  f"{' (borrowed)' if r['borrowed'] else ''}   {r['slide']}")
        print(f"[52] would write {args.out_deck} and {crops_dir}")
        return 0

    crops_dir.mkdir(parents=True, exist_ok=True)
    table = []
    for r in rows:
        r["path"] = find_portrait(r["vol"], r["bodyId"])
        m = per_vol[r["vol"]]
        got = measure_one(r["path"], m, r["block"])
        for k in ("size", "anchor", "core_box", "arbor_box", "arbor_ratio", "boxes", "clamps",
                  "midline"):
            r[k] = got[k]
        r["aspects"] = {c: (got["boxes"][c][2] - got["boxes"][c][0] + 1)
                        / (got["boxes"][c][3] - got["boxes"][c][1] + 1) for c in SCHEME_COLS}
        r["crops"] = {}
        for c in SCHEME_COLS:
            out = crops_dir / f"{r['vol']}__{r['bodyId']}__{c}.png"
            M50.save_crop(got["im"], got["boxes"][c], out)
            r["crops"][c] = out
        gate_row(r, m)
        table.append({k: r[k] for k in ("vol", "bodyId", "type", "settled", "status", "also",
                                        "slide", "block", "borrowed")} | {
            "portrait": str(r["path"].relative_to(be.PROJECT)), "image_size": r["size"],
            "anchor_template_bbox": r["anchor"], "core_box": r["core_box"],
            "arbor_box": r["arbor_box"], "arbor_over_core_px": r["arbor_ratio"],
            "midline_projection": r["midline"], "boxes": r["boxes"], "clamps": r["clamps"],
            "aspect": r["aspects"]})
    drift = max(t["midline_projection"]["drift_px"] for t in table)
    clamped = {(t["bodyId"], c): v for t in table for c, v in t["clamps"].items()
               if any(v.values())}
    print(f"[52] {len(table)} rows cropped x {len(SCHEME_COLS)} schemes; worst midline drift "
          f"{drift} px (floor {M50.NOISE_PX}); {len(clamped)} crops clamped on at least one edge")

    order = list(dict.fromkeys(r["slide"] for r in rows))
    slides = [{"key": k, "rows": [r for r in rows if r["slide"] == k]} for k in order]
    out_deck = Path(args.out_deck)
    # 2 lines of 8 pt under a 14 pt title is what the 19 mm band holds (22.header_fits refuses
    # beyond that, and a python-pptx box does not clip), so the note is written to that budget
    note = ("One neuron per row, one scheme per column: mesh (what 05.content_bbox does today), "
            "population, skeleton, and the neuron's own block frame. Frames travel as fractions of "
            "the template (crop_guide.md §4). [borrowed] = the block is assigned, not derived.")
    moved = []
    if not args.no_page:
        if out_deck.is_file():
            olds = [out_deck] + sorted(M05.preview_dir(out_deck).glob("*.png"))
            moved = [str(p.relative_to(be.PROJECT)) for p in be.archive_superseded_all(olds)]
        composed = compose(out_deck, slides, note, f"{be.PRODUCER} crop schemes")
        geom = M05.check_geometry(out_deck)
        if geom:
            raise SystemExit(f"[52] the saved deck overruns the A4 page: {geom}")
        print(f"[52] deck -> {out_deck.relative_to(be.PROJECT)} "
              f"({composed['pages']} pages, {out_deck.stat().st_size // 1024} kB); "
              f"geometry: {len(geom)} shapes off-page")
    else:
        composed = {"pages": 0, "previews": [], "per_slide": []}

    record = be.new_record(f"{be.PRODUCER}-crop-scheme-gallery")
    (out_dir / "gallery_rows.csv").write_text(pd.DataFrame(table).to_json(
        orient="records", indent=1), encoding="utf-8")
    manifest = {
        "script": "analysis/52_crop_scheme_gallery.py", "stamp": args.stamp,
        "basis": "the four published tables and 46's filed list; the 53 ids are derived, not typed",
        "population": {"rows": len(rows), "slides": len(slides), "crops": len(rows) * len(SCHEME_COLS),
                       "by_slide": {s["key"]: len(s["rows"]) for s in slides},
                       "by_block": dict(Counter(r["block"] for r in rows)),
                       "borrowed_block_rows": [r["bodyId"] for r in rows if r["borrowed"]]},
        "schemes": {c: {"source_of_box": ("05.content_bbox on the image" if c == "mesh" else
                                          "50's as_fraction_of_template projected onto this "
                                          "image's own template bbox" if c != "skeleton" else
                                          "this image's dev>90 box + 2 % of the image"),
                        "column_head": COL_HEAD[c]} for c in SCHEME_COLS},
        "measurement_source": {"path": str(MEASUREMENT.relative_to(be.PROJECT)),
                               "sha256": sha256(MEASUREMENT),
                               "keys_used": ["template_bbox", "midline_px_in_render",
                                             "crop_schemes.population.as_fraction_of_template",
                                             "block_groups.<block>.as_fraction_of_template"]},
        "gates": {"midline_drift_px_worst": drift, "noise_floor_px": M50.NOISE_PX,
                  "containment": "core and mesh-subtracted arbor boxes inside population and block, "
                                 "after clamping — 53/53 passed by construction of the refusal",
                  "crops_clamped": {f"{b}/{c}": v for (b, c), v in clamped.items()},
                  "arbor_over_core_px": {t["bodyId"]: t["arbor_over_core_px"] for t in table}},
        "layout": composed, "deck": ({"path": str(out_deck.relative_to(be.PROJECT)),
                                      "bytes": out_deck.stat().st_size,
                                      "sha256": sha256(out_deck)} if not args.no_page else {"skipped": True}),
        "superseded": moved, "crops_dir": str(out_dir.relative_to(be.PROJECT)),
        "caveats": [
            "mesh on these files is nearly the file itself: they were cropped by content_bbox at "
            "export, which is why the deck shows four framings rather than three",
            "every ink percentage in 50's measurement is a share of the dev>90 CORE; the arbor "
            "holds 1.09x..3.47x as many pixels depending on the image (crop_schemes.ink_measure)",
            "the ten DN3 fragments are plated under block-dorsal by the user's instruction, not by "
            "derivation — they settle blank, so they are in no block's population",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[52] crops -> {out_dir.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[52] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
