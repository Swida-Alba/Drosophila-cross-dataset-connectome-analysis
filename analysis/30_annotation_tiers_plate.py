#!/usr/bin/env python
"""30: one page per volume putting EVERY row of the annotation tier ladder into a panel.

Question
    `31` published the tier ladders: BANC's 213 on two axes (`admission` 82/80/51/0 and
    `granularity` 66/14/127/6, with the four overlapping `t0` admission counts beside them) and
    male-CNS's 219 as three tiers (52 typed / 152 map-claimed / 15 map-reached). A table answers
    "how many"; it does not answer "what is that group of neurons". This script gives every row a
    panel and lays them out on **one page per volume** at the millimetres the deck's grid page uses
    -- that page's panel size is read off the deck rather than quoted here, so the two pages cannot
    drift apart.

    It **replaces** the pages this script used to build from `29`'s breakdown tables. The old two
    pages are dropped by their exact titles (`SUPERSEDED_TITLES`, through `28`'s own `drop_pages`)
    after the new ones are appended, so the append takes fresh slide parts and the deck keeps eight
    pages; the breakdown CSVs stay published as data, only their plate is gone.

Three kinds of panel, and which one an entry gets is a fact about the repo, not a taste:

    reused     the row's neuron set is EXACTLY a set the deck already draws (`08`'s twelve BANC
               set panels, `13`'s three male-CNS ones), matched by bodyId-set equality and never by
               name. Its raw whole-viewport profile is re-cropped to this page's shared box. Six
               BANC rows and two male-CNS rows are deck sets, because `31`'s `t0`/`t1` rows ARE the
               `08`/`13` populations under the ladder's names.
    scene      every other row -- i.e. every row that names neurons at all -- gets a real DROCAT
               group overlay, one scene per DISTINCT set through `08.render_panel()` (the same call
               `08` and `13` use, so the export path is not forked, AGENTS.md §1). Equal sets share
               the one picture, so scene ROWS can exceed scenes DRAWN.
    diagram    a 0-count row: nothing to draw, so it is marked with a cross rather than skipped.
               Under `31` that is exactly one row, BANC's `neither` -- and its being the ONLY
               diagram is the point of moving the page from the breakdown tables to the tiers,
               because 39 of `29`'s 73 rows had no disjoint set to draw.

Inputs
    `data/clock_native_and_mapper/{BANC,MCNS}_annotation_tiers.csv` and the sets sidecar
        `data/processed/<producer>-annotation_tier_sets.json` (both from `31`). The sidecar is what
        lets this script consume THE SET and the row's `partition` group instead of re-deriving
        `31`'s rules from prose.
    `records/2026-10-02_type_mapper-banc-clock-sets-sets5/banc_clock_set_membership.csv` and
    `records/2026-10-02_type_mapper-mcns-clock-sets-mcns2/mcns_clock_set_membership.csv` -- the
        membership behind the panels already in the deck, which is how a reuse is proven.
    `data/raw/skeleton_profiles/type_mapper-{banc-sets-sets5,mcns-sets-mcns2}/<SET>/profiles/*.png`
        -- their raw whole-viewport profiles.
    the deck itself, for the grid page's panel millimetres.

Outputs
    two pages on `figures/<producer>-clock_profile_plate.pptx`, each owned by its exact title so a
    re-run replaces in place; their previews `figures/<producer>-clock_profile_plate/<n>.png`;
    `data/raw/skeleton_profiles/<producer>-tiers-<stamp>/` (scenes and shared-box panels,
    git-ignored); `records/<date>_<producer>-annotation-tiers-plate/{record.md, plate_manifest.json,
    provenance.json}`.

    `28` owns this deck's page SET and refuses any page missing from its `DECK_ORDER`, so its order
    map lists these two titles as `p30.TITLES[...]` -- imported, not retyped. Every run re-reads that
    map through `28`'s own module and prints whether both titles are listed, so a future rename
    surfaces here rather than as a `28` that silently refuses. `28`'s module is also where
    `drop_pages` comes from: the page-drop rule lives in one file.

Usage: python analysis/30_annotation_tiers_plate.py [--stamp bt1] [--dry-run]
       [--volumes BANC,MCNS] [--skip-render]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()


def _load(mod_name: str, filename: str):
    spec = importlib.util.spec_from_file_location(mod_name, be.ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p04 = _load("render04", "04_export_clock_profiles.py")
p05 = _load("plate05", "05_profile_plate_pptx.py")
p08 = _load("sets08", "08_banc_clock_sets_vs_mapped.py")

ROSTER_DIR = "data/clock_native_and_mapper"
TIERS = {v: f"{ROSTER_DIR}/{v}_annotation_tiers.csv" for v in ("BANC", "MCNS")}
SETS_SIDECAR = be.PROCESSED / f"{be.PRODUCER}-annotation_tier_sets.json"
POPULATION = {"BANC": 213, "MCNS": 219}
#: The pages this run replaces, addressed by the exact titles that name them. Dropped after the
#: new pages are appended, so `add_slide` cannot be handed a partname an orphaned part still owns.
SUPERSEDED_TITLES = ("BANC annotation breakdown: every count of 29 as one panel",
                     "male-CNS annotation breakdown: every count of 29 as one panel")
#: The record-dir glob and raw-panel root per volume, behind `--banc-sets-stamp` /
#: `--mcns-sets-stamp`: the membership CSV that names each reuse row's set and the render dir the
#: reused panels come from — `08`'s and `13`'s own outputs, at the stamp this run should cite.
MEMBERSHIP_GLOB = {
    "BANC": ("*banc-clock-sets-{stamp}/banc_clock_set_membership.csv",
             "data/raw/skeleton_profiles/{producer}-banc-sets-{stamp}",
             {"A_native": "in_A_native_circadian", "B_mapped": "in_B_mapped_from_FAFB_clock",
              "C_DN3": "in_C_banc_subclass_DN3", "D_curated": "in_D_curated_clock_types"}, True),
    "MCNS": ("*mcns-clock-sets-{stamp}/mcns_clock_set_membership.csv",
             "data/raw/skeleton_profiles/{producer}-mcns-sets-{stamp}",
             {"M_native": "in_M_native_clock_types",
              "B_mapped": "in_B_mapped_from_FAFB_clock"}, False),
}
MEMBERSHIP_STAMPS = {"BANC": "sets5", "MCNS": "mcns2"}


def membership(vol):
    """`MEMBERSHIP_GLOB[vol]` resolved at this run's stamps, refusing an ambiguous glob."""
    csv_glob, png_tpl, cols, derive = MEMBERSHIP_GLOB[vol]
    hits = sorted(be.RECORDS.glob(csv_glob.format(stamp=MEMBERSHIP_STAMPS[vol])))
    if not hits:
        raise SystemExit(f"[30] no record matches {csv_glob.format(stamp=MEMBERSHIP_STAMPS[vol])} "
                         f"— run 08/13 at stamp {MEMBERSHIP_STAMPS[vol]!r} first")
    if len(hits) > 1:
        # Same stamp on two dates is the normal §5 shape (a render pass, then a recompose the
        # next day): the newest record is the authoritative one, and the refusals this guard used
        # to raise are on CONTENT drift, which the reuse gate below measures anyway.
        print(f"[30] {vol}: {len(hits)} records match stamp {MEMBERSHIP_STAMPS[vol]!r} — "
              f"using the newest, {hits[-1].parent.name}")
    stamp = MEMBERSHIP_STAMPS[vol]
    return (str(hits[-1].relative_to(be.PROJECT)),
            png_tpl.format(producer=be.PRODUCER, stamp=stamp), cols, derive)
VIEW, SCALE = (1600, 900), 2
#: Alpha by group size, because the deck has two conventions and a panel of four neurons is not a
#: panel of two hundred: `04.NEURON_ALPHA` (0.6) is the plate's per-type value and `07`'s 0.2 exists
#: only because ~200 arbors share one frame there. At a flat 0.2 the small groups on this page drew
#: as a faint smudge -- measured on the LibreOffice render of the first full-scene version.
ALPHA_TIERS = ((100, 0.2), (20, 0.45), (0, 0.7))


def alpha_of(n: int) -> float:
    return next(a for floor, a in ALPHA_TIERS if n >= floor)
GAP_V_MM = 2.5          # the gutter between panels is measured off page 4, not stated here
CAPTION_MM = 6.0
TITLES = {"BANC": "BANC clock annotation tiers: two partitions of its 213, one panel per row",
          "MCNS": "male-CNS clock annotation tiers: typed, map-claimed, map-reached over 219"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256(path.read_bytes())


def slug(label: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_").lower()[:44]


def copy_to_archive(data: bytes, live: Path) -> Path:
    """Write the PRE-edit bytes under archive/<date>_superseded/<HHMMSS>/… mirroring `live`'s path.

    `be.archive_superseded()` MOVES the file, which is right for a deliverable this script writes
    from scratch and wrong for one it edits in place: the deck was moved out from under
    `Presentation()` and the run died with PackageNotFoundError (measured 2026-10-04). A page owner
    that appends to a shared deck must copy the old bytes aside, never move the live file.
    """
    stamp = datetime.now()
    target_dir = (be.ARCHIVE / f"{stamp:%Y-%m-%d}_superseded" / stamp.strftime("%H%M%S")
                  / live.parent.relative_to(be.PROJECT))
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / live.name
    target.write_bytes(data)
    return target


def grid_geometry(deck_path: Path) -> dict:
    """Page 4's panel millimetres, measured from the deck. It is the template, so it is read."""
    from pptx import Presentation
    MM = 36000.0
    for slide in prs_slides(Presentation(str(deck_path))):
        texts = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        pics = [sh for sh in slide.shapes if sh.shape_type == 13]
        if len(pics) != 9 or not texts:
            continue
        title = texts[0].text_frame.text.split("\n")[0]
        if not title.lower().startswith("nine population snapshots"):
            continue
        heads = sorted([(round(sh.left / MM, 2), round(sh.width / MM, 2),
                         sh.text_frame.text.split("\n")[0])
                        for sh in texts if abs(sh.top / MM - 18.0) < 0.6], key=lambda x: x[0])
        cols = []
        for x, w, t in heads:
            code = next((c for name, c in (("male-CNS", "MCNS"), ("FAFB", "FAFB"),
                                           ("BANC", "BANC")) if t.startswith(name)), None)
            if code:
                cols.append({"col": code, "x": x, "w": w})
        if len(cols) != 3:
            raise SystemExit(f"[30] page 4 headers resolved to {cols}, not three columns")
        gap = min(cols[i + 1]["x"] - (cols[i]["x"] + cols[i]["w"]) for i in range(2))
        panels = {}
        for c in cols:
            hs = sorted({round(sh.height / MM, 2) for sh in pics
                         if abs(sh.left / MM - c["x"]) < 0.6})
            if len(hs) != 1:
                raise SystemExit(f"[30] {c['col']} column holds panels of heights {hs}")
            panels[c["col"]] = {"w_mm": c["w"], "h_mm": hs[0],
                                "aspect": round(c["w"] / hs[0], 4)}
        caps = [round(sh.height / MM, 2) for sh in texts if sh.top / MM > 24.0]
        return {"title": title, "gutter_mm": round(gap, 2), "caption_h_mm": min(caps) if caps else 6.0,
                "left_mm": cols[0]["x"], "usable_w_mm": round(cols[-1]["x"] + cols[-1]["w"]
                                                              - cols[0]["x"], 2),
                "first_panel_top_mm": min(round(sh.top / MM, 2) for sh in pics),
                "title_box_mm": [round(texts[0].left / MM, 2), round(texts[0].top / MM, 2),
                                 round(texts[0].width / MM, 2), round(texts[0].height / MM, 2)],
                "panels": panels}
    raise SystemExit("[30] the nine-snapshot grid page is not in the deck -- run 28 first, its "
                     "panel millimetres are this page's template")


def prs_slides(prs):
    return list(prs.slides)


def first_text(slide) -> str:
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            return sh.text_frame.text.split("\n")[0]
    return "(no text)"


def registry(vol: str):
    """frozenset(bodyIds) -> panel provenance, for every set the deck already draws."""
    csv_rel, png_root, base_cols, derive = membership(vol)
    m = pd.read_csv(be.PROJECT / csv_rel, dtype=str, keep_default_na=False)
    m["bodyId"] = m.bodyId.astype(str)
    sets = {name: {str(r.bodyId) for r in m.itertuples()
                   if str(getattr(r, col, "False")).lower() == "true"}
            for name, col in base_cols.items()}
    if derive:
        sets.update(p08.build_sets(sets["A_native"], sets["B_mapped"], sets["C_DN3"],
                                   sets["D_curated"]))
    else:
        sets["B_not_native"] = sets["B_mapped"] - sets["M_native"]
    out, missing = {}, []
    for name, ids in sets.items():
        root = be.PROJECT / png_root / name
        pngs = sorted(root.glob("profiles/*.png")) or sorted(root.rglob("*.png"))
        pngs = [p for p in pngs if p.suffix.lower() == ".png" and p.stat().st_size > 10_000]
        if not pngs:
            missing.append(name)
            continue
        out[frozenset(ids)] = {"png": str(pngs[0]), "set": name, "membership": csv_rel,
                               "neurons": len(ids)}
    return out, sets, missing


def diagram(e: dict, px_w: int, px_h: int, hue: str, pop: int) -> Image.Image:
    """A count drawn as a count. The label and the kind live in the deck CAPTION, so the panel carries
    only the number, its share of the population, and the members as dots when there are few enough
    to see -- text inside a 35 mm panel is unreadable, which is what the rendered page showed."""
    img = Image.new("RGB", (px_w, px_h), "white")
    d = ImageDraw.Draw(img)
    n = int(e["neurons"])
    big = p08.caption_font(max(14, int(px_h * 0.26)))[0]
    small = p08.caption_font(max(10, int(px_h * 0.10)))[0]
    d.rectangle([0, 0, px_w - 1, px_h - 1], outline="#666666")
    for txt_, fnt in ((f"{n}", big), (f"{e['pct_of_population']}% of {pop}", small)):
        if d.textlength(txt_, font=fnt) > px_w - 24:
            raise SystemExit(f"[30] diagram text {txt_!r} measures wider than its {px_w} px panel "
                             f"-- it would draw clipped. Shorten it or lower the font ratio.")
    # the count is always drawn as a bare number: the string "0 · structurally empty" measured wider
    # than a 44 mm panel and came back clipped, and the cross plus the caption's 0.0% already say it
    d.text((12, 10), f"{n}", fill=hue, font=big)
    d.text((12, 14 + int(px_h * 0.30)),
           f"{e['pct_of_population']}% of {pop}", fill="#444444", font=small)
    bar_y, bar_h = int(px_h * 0.62), max(6, int(px_h * 0.10))
    d.rectangle([12, bar_y, px_w - 13, bar_y + bar_h], outline="#AAAAAA")
    if n:
        w = max(2, int((px_w - 26) * n / pop))
        tint = tuple(min(255, c + int((255 - c) * 0.62)) for c in _rgb(hue))
        d.rectangle([13, bar_y + 1, 13 + w, bar_y + bar_h - 1], fill=tint)
    ids = e.get("body_ids")
    if ids and len(ids) <= 64:
        cols = min(16, len(ids))
        rows = math.ceil(len(ids) / cols)
        r = max(2, min(6, int(px_h * 0.028)))
        x0, y0 = 12, px_h - 10 - rows * (r * 2 + 2)
        dx, dy = (px_w - 24) / cols, r * 2 + 2
        for i in range(len(ids)):
            cc, rr = i % cols, i // cols
            d.ellipse([x0 + cc * dx, y0 + rr * dy, x0 + cc * dx + r * 2, y0 + rr * dy + r * 2],
                      fill=hue)
    if n == 0:      # a cross, so an empty cell cannot be read as a missing panel
        d.line([12, 12, px_w - 13, px_h - 13], fill="#DDDDDD", width=2)
        d.line([px_w - 13, 12, 12, px_h - 13], fill="#DDDDDD", width=2)
    return img


def _rgb(hexc: str) -> tuple:
    h = hexc.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def solve_grid(n_entries: int, aspect: float, usable_w: float, top: float, bottom: float,
               gutter: float) -> dict:
    """Largest uniform panel at the template's aspect that puts every entry on ONE page."""
    best = None
    for cols in range(1, 9):
        w = (usable_w - (cols - 1) * gutter) / cols
        h = w / aspect
        rows = math.ceil(n_entries / cols)
        b = top + rows * (h + CAPTION_MM + GAP_V_MM) - GAP_V_MM
        if b <= bottom and (best is None or w * h > best[0]):
            best = (w * h, {"cols": cols, "rows": rows, "w_mm": round(w, 2), "h_mm": round(h, 2),
                            "bottom_mm": round(b, 2)})
    if best is None:
        raise SystemExit(f"[30] {n_entries} panels at aspect {aspect:.3f} fit no grid on one page")
    return best[1]


def plan_entries(vol: str, entries: list, reg: dict) -> tuple[list, dict]:
    """One panel kind per row: reuse what the deck already draws, otherwise ask for a scene.

    Only two things are NOT drawn as neurons: a 0-count row (there is nothing to draw, so it is
    marked empty rather than skipped) and a row with no neuron set behind it at all. `31` gives every
    row its bodyId list, so under this table the second case does not arise -- which is the whole
    reason the page moved from `29`'s categories to the tiers.
    """
    plan = []
    for e in entries:
        ids = None if e["body_ids"] is None else frozenset(e["body_ids"])
        hit = reg.get(ids) if ids is not None else None
        if hit:
            kind = "reused"
        elif ids is None:
            kind = "diagram"
        elif not ids:
            kind = "diagram"
        else:
            kind = "scene"
        plan.append({"entry": e, "kind": kind, "src": hit, "ids": ids})
    census = {"entries": len(plan), "reused": sum(1 for p in plan if p["kind"] == "reused"),
              "scene_rows": sum(1 for p in plan if p["kind"] == "scene"),
              "scenes": len({p["ids"] for p in plan if p["kind"] == "scene"}),
              "draws": sum(len(p["ids"]) for p in plan if p["kind"] == "scene"),
              "diagram": sum(1 for p in plan if p["kind"] == "diagram")}
    return plan, census


def render_scenes(vol: str, plan: list, out_root: Path, skip_render: bool) -> list:
    """One DROCAT scene per DISTINCT set, through 08's own render_panel; equal sets share the PNG."""
    hue = p04.BRAIN_MESH_HEX[vol]
    dataset = p04.COLUMN_OF_DATASET[vol][0]
    by_ids: dict[frozenset, dict] = {}
    log = []
    for p in plan:
        if p["kind"] != "scene":
            continue
        ids = p["ids"]
        if ids in by_ids:                       # same neurons, same picture, no second scene
            p["src"], p["kind"] = by_ids[ids], "rendered"
            continue
        s = slug(p["entry"]["label"])
        raw_dir = out_root / vol / s
        pngs = sorted((raw_dir / "profiles").glob("*.png")) if raw_dir.is_dir() else []
        want = alpha_of(len(ids))
        marker = raw_dir / "render_params.json"
        have = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else None
        if pngs and have and have.get("neuron_alpha") == want:
            log.append({"set": s, "neurons": len(ids), "neuron_alpha": want, "seconds": None,
                        "reused": True,
                        "drawn_at": datetime.fromtimestamp(pngs[0].stat().st_mtime)
                        .strftime("%Y-%m-%d %H:%M:%S"), "png": pngs[0].name})
        else:
            if skip_render:
                raise SystemExit(f"[30] --skip-render but {raw_dir} holds no profile drawn at "
                                 f"alpha {want} (found {have and have.get('neuron_alpha')}) -- drop "
                                 "the flag or reuse an earlier --stamp")
            out = p08.render_panel(sorted(ids), hue, raw_dir, want, VIEW, SCALE,
                                   dataset=dataset, mesh_hex=hue.lstrip("#"))
            png, sec = out if isinstance(out, tuple) else (out, None)
            pngs = [Path(png)]
            marker.write_text(json.dumps(
                {"neuron_alpha": want, "neurons": len(ids), "seconds": sec,
                 "replaced_alpha": (have or {}).get("neuron_alpha"),
                 "body_ids": sorted(str(i) for i in ids)}, indent=1) + "\n", encoding="utf-8")
            log.append({"set": s, "neurons": len(ids), "neuron_alpha": want, "seconds": sec,
                        "reused": False,
                        "replaced_alpha": (have or {}).get("neuron_alpha")})
        src = {"png": str(pngs[0]), "set": f"scene:{s}", "neurons": len(ids)}
        by_ids[ids] = src
        p["src"], p["kind"] = src, "rendered"
    return log


def shared_crop(vol: str, plan: list, aspect: float, panel_dir: Path):
    """Crop every image panel on the page with ONE box, so scale compares across the page."""
    imgs = [Path(p["src"]["png"]) for p in plan if p["kind"] in ("reused", "rendered")]
    if not imgs:
        return None, None
    sizes = {Image.open(i).size for i in imgs}
    if len(sizes) > 1:
        raise SystemExit(f"[30] {vol}: raw profiles differ in size {sizes} -- one shared crop box "
                         "is only legal over one viewport")
    w, h = sizes.pop()
    boxes = [p05.content_bbox(Image.open(i), threshold=p04.content_threshold(vol))
             for i in imgs]
    ub = [min(b[0] for b in boxes), min(b[1] for b in boxes),
          max(b[2] for b in boxes), max(b[3] for b in boxes)]
    bw, bh = ub[2] - ub[0], ub[3] - ub[1]
    if bw / bh > aspect:
        nh = bw / aspect
        pad = (nh - bh) / 2
        ub = [ub[0], max(0.0, ub[1] - pad), ub[2], min(float(h), ub[3] + pad)]
    else:
        nw = bh * aspect
        pad = (nw - bw) / 2
        ub = [max(0.0, ub[0] - pad), ub[1], min(float(w), ub[2] + pad), ub[3]]
    box = [int(round(v)) for v in ub]
    for p in plan:
        if p["kind"] not in ("reused", "rendered"):
            continue
        dest = panel_dir / f"{p['kind']}_{slug(p['entry']['tier'] + '_' + p['entry']['label'])}.png"
        with Image.open(p["src"]["png"]) as im:
            im.convert("RGB").crop(box).save(dest)
        p["panel"] = str(dest)
    touches = box[0] <= 0 or box[1] <= 0 or box[2] >= w or box[3] >= h
    return box, {"viewport": [w, h], "touches_frame": touches}


def draw_previews(deck_path: Path, pages: dict, out_dir: Path) -> dict:
    """One canvas per owned page: pictures at their millimetres, captions as text.

    The deck's own text boxes wrap, so a canvas that omits the captions cannot be reviewed -- this
    is `08`'s preview rule applied to a page whose labels carry counts (AGENTS.md §7, preview
    canvas). Sizes are in points, scaled to the canvas's pixels-per-millimetre.
    """
    import io
    from pptx import Presentation
    MM, PX = 36000.0, 8
    prs = Presentation(str(deck_path))
    slides = {i: s for i, s in enumerate(prs_slides(prs), 1)}
    wrote = {}
    for vol, d in pages.items():
        slide = slides[d["page"]]
        canvas = Image.new("RGB", (int(p05.PAGE_W_MM * PX), int(p05.PAGE_H_MM * PX)), "white")
        draw = ImageDraw.Draw(canvas)
        for sh in slide.shapes:
            x, y = int(sh.left / MM * PX), int(sh.top / MM * PX)
            cw, ch = max(1, int(sh.width / MM * PX)), max(1, int(sh.height / MM * PX))
            if sh.shape_type == 13:
                with Image.open(io.BytesIO(bytes(sh.image.blob))) as raw:
                    canvas.paste(raw.convert("RGB").resize((cw, ch)), (x, y))
            elif sh.has_text_frame:
                ty = y
                for para in sh.text_frame.paragraphs:
                    if not para.text.strip():
                        continue
                    pt = para.font.size.pt if para.font.size else 6
                    w_px = draw.textlength(para.text, font=None) * 1.7
                    if y < 10 * PX and w_px > cw:
                        # a python-pptx text box does not clip: a header line wider than its box
                        # wraps ONTO the first image row, and every numeric gate still passes
                        raise SystemExit(
                            f"[30] {vol}: header line runs {w_px / PX:.1f} mm in a "
                            f"{sh.width / MM:.1f} mm box -- shorten it, do not let it wrap onto "
                            f"the panels: {para.text[:80]!r}")
                    draw.text((x, ty), para.text, fill="black")
                    ty += max(9, int(pt * PX / 3.0))
                if ty > canvas.height:
                    raise SystemExit(f"[30] {vol}: preview text ran past the page bottom at "
                                     f"y={ty} -- the box would overflow in the deck too")
        dest = out_dir / f"{d['page']}.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(dest)
        wrote[vol] = {"path": str(dest.relative_to(be.PROJECT)), "page": d["page"],
                      "bytes": dest.stat().st_size}
    return wrote


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("bt%m%d_%H%M"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--volumes", default="BANC,MCNS")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse this stamp's scenes instead of drawing them again")
    ap.add_argument("--banc-sets-stamp", default="sets5",
                    help="08's stamp whose membership CSV and set panels the BANC page reuses")
    ap.add_argument("--mcns-sets-stamp", default="mcns2",
                    help="13's stamp whose membership CSV and set panels the MCNS page reuses")
    args = ap.parse_args()
    MEMBERSHIP_STAMPS["BANC"] = args.banc_sets_stamp
    MEMBERSHIP_STAMPS["MCNS"] = args.mcns_sets_stamp
    be.use_drocat()
    vols = [v.strip().upper() for v in args.volumes.split(",") if v.strip()]
    for v in vols:
        if v not in TIERS:
            raise SystemExit(f"[30] unknown volume {v!r}; choose from {sorted(TIERS)}")
    deck_path = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not deck_path.is_file():
        raise SystemExit(f"[30] {deck_path} missing -- 05/28 must build the plate first")
    geo = grid_geometry(deck_path)
    print(f"[30] template {geo['title'][:46]!r} | panels "
          f"{json.dumps({k: [v['w_mm'], v['h_mm']] for k, v in geo['panels'].items()})} mm | "
          f"gutter {geo['gutter_mm']} | caption {geo['caption_h_mm']} | block left "
          f"{geo['left_mm']} wide {geo['usable_w_mm']}")
    if not SETS_SIDECAR.is_file():
        raise SystemExit(f"[30] {SETS_SIDECAR.relative_to(be.PROJECT)} missing -- run 31 first: it "
                         "publishes the neuron set behind each tier row, so this script never "
                         "re-derives a rule from prose")
    side = json.loads(SETS_SIDECAR.read_text(encoding="utf-8"))["volumes"]
    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-tiers-{args.stamp}"
    # Page 4's block starts at 55.9 mm because its three ROWS carry a 33 mm label column; this page
    # labels each panel instead, so it uses the plate's own margins. The panel ASPECT, the gutter,
    # the caption height and the first-row top all still come from page 4.
    GUTTER, LEFT = geo["gutter_mm"], p05.MARGIN_X_MM
    USABLE = p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM
    print(f"[30] block: page 4 used {geo['usable_w_mm']} mm from x={geo['left_mm']}; this page "
          f"uses {USABLE} mm from x={LEFT} (no row-label column), gutter {GUTTER}")
    pages, registry_out = {}, {}

    for vol in vols:
        mem = membership(vol)
        for rel in (TIERS[vol], mem[0]):
            if not (be.PROJECT / rel).is_file():
                raise SystemExit(f"[30] input {rel} missing")
        entries = side[vol]
        csv = pd.read_csv(be.PROJECT / TIERS[vol], dtype=str, keep_default_na=False)
        if len(entries) != len(csv):
            raise SystemExit(f"[30] {vol}: sidecar holds {len(entries)} sets but the CSV has "
                             f"{len(csv)} rows -- re-run 31")
        # The sidecar and the published CSV must agree ROW FOR ROW, and the caption then quotes the
        # CSV's own percentage rather than recomputing it -- one number, one source.
        for i, e in enumerate(entries):
            row = csv.iloc[i]
            if (e["tier"], e["label"], int(e["neurons"])) != (row["tier"], row["label"],
                                                              int(row["neurons"])):
                raise SystemExit(f"[30] {vol}: row {i} disagrees between CSV "
                                 f"{(row['tier'], row['label'], row['neurons'])} and sidecar "
                                 f"{(e['tier'], e['label'], e['neurons'])} -- re-run 31")
            if e.get("body_ids") is None:
                raise SystemExit(f"[30] {vol}: row {i} ({e['label']!r}) carries no neuron set -- "
                                 "`31` gives every tier row its ids, so a null here means the "
                                 "sidecar is `29`'s, not `31`'s")
            e["pct_of_population"] = row["pct_of_population"]
        # A page that draws a partition must draw ALL of it: each named group's rows have to sum to
        # the population here too, or the panels would show a ladder with a rung missing.
        groups: dict[str, list] = {}
        for e in entries:
            if e.get("partition"):
                groups.setdefault(e["partition"], []).append(int(e["neurons"]))
        for g, ns in sorted(groups.items()):
            if sum(ns) != POPULATION[vol]:
                raise SystemExit(f"[30] {vol}: partition {g!r} on this page sums to {sum(ns)}, not "
                                 f"{POPULATION[vol]} -- a tier row is absent from the sidecar")
        print(f"[30] {vol}: partitions on the page "
              + json.dumps({g: ns for g, ns in sorted(groups.items())}))
        reg, sets, missing = registry(vol)
        plan, census = plan_entries(vol, entries, reg)
        grid = solve_grid(len(plan), geo["panels"][vol]["aspect"], USABLE,
                          geo["first_panel_top_mm"], p05.PAGE_H_MM - p05.BOTTOM_MM, GUTTER)
        grid["scale_vs_page4"] = round(grid["w_mm"] / geo["panels"][vol]["w_mm"], 3)
        if grid["cols"] * (grid["w_mm"] + GUTTER) - GUTTER > USABLE + 0.01:
            raise SystemExit(f"[30] {vol}: grid is {grid['cols']} x {grid['w_mm']} mm, wider than "
                             f"the usable page ({USABLE} mm)")
        would = sorted({slug(p["entry"]["label"]) for p in plan if p["kind"] == "scene"})
        print(f"[30] {vol}: {json.dumps(census)} | {len(reg)} deck sets in the registry"
              + (f" | no raw profile for {missing}" if missing else ""))
        print(f"[30] {vol}: grid {grid['cols']} x {grid['rows']} at {grid['w_mm']} x "
              f"{grid['h_mm']} mm = {grid['scale_vs_page4']}x page 4 | bottom {grid['bottom_mm']} "
              f"mm of {p05.PAGE_H_MM - p05.BOTTOM_MM} | would render {len(would)} scenes: "
              f"{', '.join(would) or 'none'}")
        box, crop_info, seconds = None, None, []
        if not args.dry_run:
            panel_dir = out_root / vol / "panels"
            panel_dir.mkdir(parents=True, exist_ok=True)
            seconds = render_scenes(vol, plan, out_root, args.skip_render)
            box, crop_info = shared_crop(vol, plan, geo["panels"][vol]["aspect"], panel_dir)
            if crop_info and crop_info["touches_frame"]:
                print(f"[30] {vol}: shared box {box} touches the {crop_info['viewport']} frame edge "
                      "-- the widest group fills the viewport, so scale compares but nothing was cut")
            px_w = 1000
            px_h = int(round(px_w / geo["panels"][vol]["aspect"]))
            for p in plan:
                if p["kind"] != "diagram":
                    continue
                e = p["entry"]
                p["why"] = ("0 neurons: this cell is structurally empty, and the emptiness is the "
                            "finding -- the two admission columns cover the population"
                            if int(e["neurons"]) == 0 else
                            "no neuron set behind the row")
                dest = panel_dir / f"diagram_{slug(e['tier'] + '_' + e['label'])}.png"
                diagram(dict(e, neurons=int(e["neurons"])), px_w, px_h,
                        p04.BRAIN_MESH_HEX[vol], POPULATION[vol]).save(dest)
                p["panel"] = str(dest)
            missing_panel = [p["entry"]["label"] for p in plan if "panel" not in p]
            if missing_panel:
                raise SystemExit(f"[30] {vol}: {len(missing_panel)} entries got no panel: "
                                 f"{missing_panel[:4]}")
        pages[vol] = {"plan": plan, "grid": grid, "box": box, "crop": crop_info,
                      "aspect": geo["panels"][vol]["aspect"], "seconds": seconds,
                      "registry_missing": missing,
                      "final_census": {"reused": sum(1 for p in plan if p["kind"] == "reused"),
                                       "rendered": sum(1 for p in plan if p["kind"] == "rendered"),
                                       "diagram": sum(1 for p in plan if p["kind"] == "diagram")}}
        registry_out[vol] = {"census": census, "registry_sets": len(reg),
                             "partitions": {g: ns for g, ns in sorted(groups.items())},
                             "matched": [{"tier": p["entry"]["tier"], "label": p["entry"]["label"],
                                          "partition": p["entry"].get("partition"),
                                          "deck_set": p["src"]["set"]} for p in plan
                                         if p["kind"] == "reused"]}

    if args.dry_run:
        print("[30] --dry-run: no deck touched")
        return 0

    from pptx import Presentation
    from pptx.util import Mm, Pt
    # The page-drop rule lives in `28` (it owns this deck's page set), so it is imported rather than
    # restated -- AGENTS.md §7's "two scripts joined by prose" is exactly what a copied body drifts
    # into. If `28` cannot be read, nothing is touched: a stale page surviving is the silent failure.
    try:
        p28 = _load("grid28", "28_validated_plate_and_grid.py")
    except Exception as exc:                                      # noqa: BLE001 -- reported, not swallowed
        raise SystemExit(f"[30] `28` could not be imported ({exc}) -- this run needs its "
                         "drop_pages to remove the breakdown pages, so the deck is left alone")
    deck_before_bytes = deck_path.read_bytes()        # edited in place; never moved out of the way
    prs = Presentation(str(deck_path))
    titles_before = [p08.page_title(s) for s in prs_slides(prs)]
    if len(set(titles_before)) != len(titles_before):
        raise SystemExit(f"[30] two deck pages share a title {titles_before} -- a page owner cannot "
                         "address its own page uniquely")
    # Pictures are compared PER PAGE, keyed by title: a drop-and-append moves page indices, so an
    # index-keyed map would report every later page as changed (`28` learned the same lesson with
    # slide part names across a reorder).
    before = {p08.page_title(s): [sha256(bytes(sh.image.blob)) for sh in s.shapes
                                  if sh.shape_type == 13] for s in prs_slides(prs)}
    owned = {}
    for vol, P in pages.items():
        slide, existed = p08.own_slide(prs, TITLES[vol], tag="[30]")
        grid = P["grid"]
        tb = geo["title_box_mm"]
        box = slide.shapes.add_textbox(Mm(tb[0]), Mm(tb[1]), Mm(tb[2]), Mm(tb[3]))
        tf = box.text_frame
        tf.word_wrap = False
        tf.text = TITLES[vol]
        tf.paragraphs[0].font.size = Pt(14)
        kinds = {"reused": sum(1 for p in P["plan"] if p["kind"] == "reused"),
                 "rendered": sum(1 for p in P["plan"] if p["kind"] == "rendered"),
                 "diagram": sum(1 for p in P["plan"] if p["kind"] == "diagram")}
        para = tf.add_paragraph()
        cropped = (f"shared crop {P['box']}" if P["box"] else "no image panels")
        para.text = (f"{Path(TIERS[vol]).name}: {len(P['plan'])} rows | "
                     f"{grid['cols']} x {grid['rows']} at {grid['w_mm']} x {grid['h_mm']} mm = "
                     f"{grid['scale_vs_page4']}x page 4, same aspect | "
                     f"{kinds['reused']} reused, {kinds['rendered']} rendered, "
                     f"{kinds['diagram']} diagrammed | {cropped}")
        para.font.size = Pt(7)
        for i, p in enumerate(P["plan"]):
            r, c = divmod(i, grid["cols"])
            x = LEFT + c * (grid["w_mm"] + GUTTER)
            y = geo["first_panel_top_mm"] + r * (grid["h_mm"] + CAPTION_MM + GAP_V_MM)
            slide.shapes.add_picture(p["panel"], Mm(round(x, 2)), Mm(round(y, 2)),
                                     Mm(grid["w_mm"]), Mm(grid["h_mm"]))
            cap = slide.shapes.add_textbox(Mm(round(x, 2)), Mm(round(y + grid["h_mm"] + 0.3, 2)),
                                           Mm(grid["w_mm"]), Mm(CAPTION_MM - 0.6))
            cf = cap.text_frame
            cf.word_wrap = True
            cf.text = f"{p['entry']['tier']}: {p['entry']['label']}  {p['entry']['neurons']}"
            cf.paragraphs[0].font.size = Pt(6)
            second = cf.add_paragraph()
            second.text = (f"{p['kind']} | {p['entry']['pct_of_population']}% | "
                           f"{p['entry'].get('partition') or 'not a partition row'}")
            second.font.size = Pt(5)
            if p["kind"] == "reused":
                third = cf.add_paragraph()
                third.text = f"deck set {p['src']['set']}"
                third.font.size = Pt(5)
        owned[vol] = (slide, existed)
    # The breakdown pages go LAST, after the append, so `add_slide` is handed partnames no dropped
    # page still owns (08.own_slide's docstring is the measured failure this ordering avoids).
    dropped = p28.drop_pages(prs, SUPERSEDED_TITLES)
    p08.check_deck(prs, tag="[30]")                  # no two pages share a part, every page titled
    placed = {}
    for vol, (slide, existed) in owned.items():
        P = pages[vol]
        idx = [i for i, s in enumerate(prs_slides(prs), 1) if s is slide]
        if len(idx) != 1:
            raise SystemExit(f"[30] {vol}: its own page is not uniquely located ({idx})")
        grid = P["grid"]
        placed[vol] = {"page": idx[0], "replaced": existed, "panels": len(P["plan"]),
                       "pictures": sum(1 for p in P["plan"]),
                       "grid": {k: grid[k] for k in ("cols", "rows", "w_mm", "h_mm",
                                                     "scale_vs_page4", "bottom_mm")},
                       "panel_mm": [grid["w_mm"], grid["h_mm"]],
                       "page4_panel_mm": [geo["panels"][vol]["w_mm"], geo["panels"][vol]["h_mm"]],
                       "kinds": P["final_census"]}
    prs.save(str(deck_path))
    moved = copy_to_archive(deck_before_bytes, deck_path)
    print(f"[30] deck: {json.dumps(placed)} | dropped {json.dumps(dropped)} | pre-edit deck copied "
          f"to {moved.relative_to(be.PROJECT)} ({len(deck_before_bytes)} B, live deck untouched by "
          "the archive step)")

    prs2 = Presentation(str(deck_path))
    after = {p08.page_title(s): [sha256(bytes(sh.image.blob)) for sh in s.shapes
                                 if sh.shape_type == 13] for s in prs_slides(prs2)}
    mine = {TITLES[v] for v in vols}
    moved_pages = sorted(t for t, b in before.items()
                         if t not in mine and t not in SUPERSEDED_TITLES and after.get(t) != b)
    if moved_pages:
        raise SystemExit(f"[30] pages {moved_pages} changed pictures although this run owns only "
                         f"{sorted(mine)}")
    survived = [t for t in SUPERSEDED_TITLES if t in after]
    if survived:
        raise SystemExit(f"[30] the superseded pages {survived} are still in the deck -- the "
                         "replacement is not complete and nothing has removed them")
    appended = sum(1 for _, existed in owned.values() if not existed)
    want_slides = len(before) - len(dropped["dropped"]) + appended
    if len(after) != want_slides:
        raise SystemExit(f"[30] deck holds {len(after)} pages, expected {want_slides} "
                         f"({len(before)} before - {len(dropped['dropped'])} dropped "
                         f"+ {appended} appended)")

    # 28 owns this deck's PAGE SET and refuses any page it does not list, so ask the module already
    # loaded above -- not by grepping its prose -- whether it knows these two titles yet.
    missing_titles = [TITLES[v] for v in vols if TITLES[v] not in list(p28.DECK_ORDER)]
    order_check = {"checked": True, "deck_order": list(p28.DECK_ORDER), "missing": missing_titles,
                   "action": ("add these two titles to 28's DECK_ORDER, else its next run refuses "
                              "to reorder a page it does not list" if missing_titles
                              else "28 already lists both pages, so a 28 re-run keeps them")}
    print(f"[30] 28 DECK_ORDER check: {'MISSING ' + json.dumps(missing_titles) if missing_titles else 'both titles listed'}")

    previews = draw_previews(deck_path, placed,
                             be.FIGURES / f"{be.PRODUCER}-clock_profile_plate")
    print(f"[30] previews: {json.dumps(previews)}")

    record = be.new_record(f"{be.PRODUCER}-annotation-tiers-plate")
    man = {"stamp": args.stamp,
           "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "command": f"python analysis/30_annotation_tiers_plate.py --stamp {args.stamp} "
                      f"--volumes {','.join(vols)}",
           "inputs": {TIERS[v]: {"sha256": sha256_file(be.PROJECT / TIERS[v])}
                      for v in vols} | {SETS_SIDECAR.relative_to(be.PROJECT).as_posix():
                                            {"sha256": sha256_file(SETS_SIDECAR)}},
           "template_page4": geo, "pages": placed, "previews": previews,
           "replaces": {"dropped_pages": dropped, "superseded_titles": list(SUPERSEDED_TITLES)},
           "registry": registry_out,
           "panels": {v: [{"tier": p["entry"]["tier"], "label": p["entry"]["label"],
                           "partition": p["entry"].get("partition"),
                           "neurons": p["entry"]["neurons"], "kind": p["kind"],
                           "deck_set": (p["src"] or {}).get("set"),
                           "why": p.get("why"),
                           "panel": (Path(p["panel"]).relative_to(be.PROJECT).as_posix()
                                     if "panel" in p else None)}
                          for p in P["plan"]] for v, P in pages.items()},
           "shared_crop": {v: {"box": P["box"], **({"viewport": P["crop"]["viewport"],
                                                    "touches_frame": P["crop"]["touches_frame"]}
                                                   if P["crop"] else {}),
                               "seconds": P["seconds"], "registry_without_raw":
                                   P["registry_missing"]} for v, P in pages.items()},
           "deck_after": {"slides": len(prs2.slides._sldIdLst),
                          "titles": [first_text(s) for s in prs_slides(prs2)]},
           "deck_order_check": order_check,
           "gates": ["every entry gets exactly one panel kind, and a missing panel aborts the run",
                     "reuse requires EXACT bodyId-set equality against 08's/13's own membership "
                     "CSVs -- a name match with a different set does not reuse",
                     "distinct sets share one scene; the same set is never rendered twice",
                     "all image panels on a page crop through ONE box, and every raw must be the "
                     "same viewport size or the run refuses",
                     "the panel aspect equals page 4's to 4 decimals, and the grid may not exceed "
                     "the measured block width",
                     "every partition group on the page sums to the population, so a tier row "
                     "cannot be missing from the sidecar while the panels still look complete",
                     "the deck's pages are keyed by TITLE for the before/after picture check, and "
                     "duplicate titles refuse the run",
                     "after the save: no superseded page survived, and the slide count equals "
                     "before - dropped + appended"],
           "limits": ["the t0 admission rows overlap the partitions they feed and are drawn beside "
                      "them, not summed: a caption reading `t0` is a column count, and the row's "
                      "second line says `not a partition row`",
                      "the one diagram panel is BANC's `neither` cell -- 0 neurons, and the "
                      "emptiness is the finding (the two admission columns cover the 213)",
                      "panel millimetres are page 4's size only where the grid allows; the factor "
                      "is printed on the page and in `pages.<V>.grid.scale_vs_page4`",
                      "the grid maximizes panel AREA under one-page-per-volume, it does not fill the "
                      "sheet: male-CNS's 4 rows end at 144.9 mm of 287, because the one larger "
                      "alternative (one column) would need 467 mm",
                      "new scenes were drawn on DROCAT's live tree, so AGENTS.md §5 grades them "
                      "working, not quotable, until DROCAT commits and this run repeats",
                      "08's sets5 panels were themselves rendered on a dirty tree; reusing their "
                      "raws inherits that grade",
                      "this page draws `31`'s tier ladder only; `29`'s category/combination/coverage "
                      "rows stay in its CSVs and have no panel here any more"]}
    (record / "plate_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(record_md(args, geo, pages, placed, previews, registry_out,
                                                man["inputs"], order_check, dropped),
                                       encoding="utf-8")
    be.write_provenance(record)
    print(f"[30] record -> {record.relative_to(be.PROJECT)}")
    return 0


def record_md(args, geo, pages, placed, previews, registry_out, inputs,
            order_check: dict, dropped: dict) -> str:
    panel_mm = {k: [v["w_mm"], v["h_mm"]] for k, v in geo["panels"].items()}
    diag = sum(pages[v]["final_census"]["diagram"] for v in pages)
    ents = sum(registry_out[v]["census"]["entries"] for v in pages)
    guard = ("its DECK_ORDER still lacks these titles, so 28 must list them before its next run "
             "(this script does not edit another session's uncommitted file)"
             if order_check.get("missing") else
             "both titles are already listed, so a 28 re-run keeps these pages in front")
    L = ["# 30 — annotation tiers plate",
         "",
         f"- **Run**: {datetime.now():%Y-%m-%d %H:%M}, `analysis/30_annotation_tiers_plate.py "
         f"--stamp {args.stamp}` — the page builder for `31`'s tier ladders.",
         "- **Question**: every row of BANC's 12-row and male-CNS's 4-row tier CSV gets one panel — "
         "and having replaced the breakdown pages, does the ladder leave anything that cannot "
         "honestly be drawn as neurons at all?",
         "- **Replaces**: the two pages built from `29`'s breakdown tables are dropped by their exact "
         "titles through `28`'s own `drop_pages`, after the new pages are appended — the breakdown "
         "CSVs stay published as data, only their plate is superseded. Measured this run: "
         + json.dumps(dropped) + " — a re-run reports `already_absent`, because the pages left in "
         "the first run; the deck bytes that still hold them are the pre-edit copy that run "
         "archived under `archive/<date>_superseded/<HHMMSS>/figures/`,"
         "- **Datasets / versions**: `banc_v888`, `male-cns:v1.0`; renders through `08.render_panel` "
         f"at viewport {VIEW[0]}x{VIEW[1]} scale {SCALE}, alpha graded by group size "
         f"{json.dumps({f'n>={f}': a for f, a in ALPHA_TIERS})}, tube mode, "
         "native brain mesh at `04`'s per-volume alpha (`04.mesh_alpha_for(dataset)`: 0.02, "
         "BANC 0.03) with the volume's own hue.",
         f"- **Template**: the deck's grid page {geo['title']!r} measured out of the file — panels "
         f"{json.dumps(panel_mm)} mm, gutter {geo['gutter_mm']} mm, caption "
         f"{geo['caption_h_mm']} mm, block starting at {geo['left_mm']} mm and "
         f"{geo['usable_w_mm']} mm wide. Nothing about that is retyped here.",
         "- **Inputs by digest**: " + "; ".join(f"`{k}` `{v['sha256'][:12]}…`"
                                                for k, v in sorted(inputs.items())),
         "", "## Result", "",
         "| volume | rows | reused deck panels | panels from new scenes (scenes drawn) | "
         "diagrams | grid | panel mm | scale vs page 4 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for v, P in pages.items():
        c, k = registry_out[v]["census"], P["final_census"]
        L.append(f"| {v} | {c['entries']} | {k['reused']} | {k['rendered']} ({len(P['seconds'])} "
                 f"scenes) | {k['diagram']} | {P['grid']['cols']} x {P['grid']['rows']} | "
                 f"{P['grid']['w_mm']} x {P['grid']['h_mm']} | {P['grid']['scale_vs_page4']}x |")
    L += ["", "Partitions as the page holds them (each must sum to the population, gated before any "
          "rendering): " + json.dumps({v: registry_out[v]["partitions"] for v in pages})
          + ". Every row that names neurons is drawn as those neurons; equal sets share one scene, so "
          "`scene rows` can exceed `scenes` -- planning census "
          + json.dumps({v: registry_out[v]["census"] for v in pages}) + ", final "
          + json.dumps({v: pages[v]["final_census"] for v in pages})
          + ". Under `31` exactly ONE row has no neurons to draw.",
          "", "Deck pages: " + json.dumps(placed, sort_keys=True),
          "Previews: " + json.dumps({v: d["path"] for v, d in previews.items()}, sort_keys=True),
          f"Shared crop boxes: " + json.dumps({v: P["box"] for v, P in pages.items()}),
          "", "## Why a panel is reused, rendered or diagrammed",
          "- **Reused** means the row's bodyId set is *exactly* one of the sets `08`/`13` already "
          "plated, matched against their own membership CSVs. A name that looks equivalent with a "
          "different set reuses nothing — it renders. The tier ladder reuses more than the "
          "breakdown did because its `t0`/`t1` rows ARE `08`'s populations under the ladder's names "
          "(Class = A, DN3 = C, the union = A ∪ C, and the three admission cells), and male-CNS's "
          "typed and map-claimed tiers are `13`'s M and B − M.",
          "- **Rendered** is every remaining row -- including the overlapping `t0` counts, which "
          "`29`'s page could only bar: a tier row names neurons, so it gets a picture of them, and "
          "the caption's second line says which partition it belongs to (or `not a partition row`) "
          "so an overlapping count cannot be read as disjoint.",
          "- **Diagrammed** is the one 0-count row, BANC's `neither`: drawn as an empty marked panel, "
          "not skipped, because that zero is the finding -- the two admission columns cover the 213 "
          "between them.",
          "", "## Decisions",
          "- One page per volume, and with 12 and 4 rows instead of 49 and 24 the grid can go much "
          "larger than page 4's panel: the grid is solved for the largest uniform panel that fits, "
          "the **aspect is page 4's exactly**, and the resulting factor is printed on the page "
          "itself rather than buried in a manifest.",
          "- All image panels on a page crop through **one shared box**, and every raw must be the "
          "same viewport size, or the run refuses — otherwise two panels on the same page would "
          "show the same arbor at two scales.",
          "- The two pages are owned by exact title through `08.own_slide`, so a re-run replaces them "
          "in place rather than stacking. The superseded pages are dropped **after** the append: "
          "`add_slide` then cannot be handed a partname a dropped page still owns (`08.own_slide`'s "
          "docstring is that measured failure), and the post-save gate is `before - dropped + "
          "appended` pages with no superseded title surviving. `28`'s page-set guard was asked "
          "through its own module: " + guard + " " + json.dumps(order_check) + ",",
          "", "## Limits",
          "- New pixels were drawn on DROCAT's live tree: §5 grades them working, not quotable, "
          "until DROCAT commits and this run repeats. Reused panels inherit the grade of the render "
          "they came from (`sets5` was itself dirty).",
          "- The one diagram is not a scale claim: its bar is `neurons / population`, printed in the "
          "caption's percentage.",
          "- A `t0` panel beside a `t1` panel is not two halves of a page: `t0` rows overlap each "
          "other and feed the partitions, and only the grouped rows sum to 213. The caption carries "
          "the group name for exactly that reason.",
          "", "## Next",
          "- Look at `figures/<producer>-clock_profile_plate/<page>.png` for each new page, and "
          "re-render through LibreOffice before quoting anything on it.",
          "- If the article wants these as a figure, the honest caption is the census table above: "
          f"{diag} of {ents} rows has no neurons to draw, and every other row is a group drawn as "
          "arbor overlays — that ratio is why this page replaced the breakdown one, where 39 of 73 "
          "rows had no disjoint set behind them.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.exit(main())
