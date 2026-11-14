#!/usr/bin/env python
"""246 — the 6 excluded non-clock BANC neurons under the four crop schemes, one page after page 12.

Question
    Page 2 of `figures/type_mapper-validation-expansion_banc03.pptx` is `22`'s curator-22 review:
    10 fragments, 6 retyped by eye, and 6 EXCLUDED — wrong typing with nothing clock-like verified,
    so the neuron is removed from the validated table (`16.token_for('x', verified) ->
    unmatched_excluded`). Page 12 (`52`'s BANC groups page) gives the retyped BANC clock neurons
    four framings each — mesh, population, skeleton, block. The user (2026-11-10) asked that the 6
    excluded non-clock neurons get the SAME four crops, on a NEW page inserted directly after page
    12, so a reader can compare what the curator threw out against what was kept, frame for frame.

What this script is NOT
    It computes no new curation. The 6 ids are DERIVED from the versioned hand table through `22`'s
    own gated read (`22.agree` against the run folder, `22.group_of` -> `16.token_for`), and refused
    if they are not exactly 6, if any is back in the active 197 table, or if a claimed letter resolves
    to zero or two blocks. It does not rebuild `22`/`45`/`52`'s pages: it INSERTS one page by moving a
    single `<p:sldId>` entry (`57`'s mechanics), so every pre-existing page's embedded pictures stay
    byte-identical at their shifted positions.

The block is BORROWED, and a non-member may be cut
    An excluded neuron settles nothing, so it is in no block's population. Like `52`'s DN3 fragments
    (the user's borrowed block-dorsal), each row borrows the block of the letter the MAPPER claimed
    (`50.block_of(branch_source_type)`), marked `[borrowed]`. The population and block frames were
    fitted to the clock population, not to these neurons — so unlike `52`'s member-containment gate
    (which refuses when a frame cuts a MEMBER), here a cut is expected and is PUBLISHED per row as
    `overflow_px`, not refused. The midline gate still applies: a frame placed by fraction on a
    mis-landed template is a defect regardless of membership.

Colour and alpha are the deck's
    Grey is `22.GROUP_HUE['unmatched_excluded']` — the same ink page 2 draws the excluded in, imported
    not retyped. Neuron alpha 0.8 and the BANC native mesh at `04.mesh_alpha('BANC')` (0.03) are
    `52.render_scene`'s, so these pixels match page 12's grade; the mesh-subtraction consensus is the
    same 0.03 source the 2026-10-29 run used (`type_mapper-full5-banc03/BANC`).

Ownership / run order
    The page's title does NOT start with `52`'s `type_mapper crop schemes` prefix, so `52` treats it
    as a foreign page and never drops it. The cost is the same one `45` has to `22`: a full `52`
    rebuild appends its own pages after all foreign pages and relocates this one, so the run
    order is `52 -> 246` and a `52` rebuild is followed by a re-run of this script. Idempotent by
    placement: a deck where the page already sits directly after the BANC groups page refuses;
    a deck where a `52` rebuild left it elsewhere gets it MOVED back — the pages between slide up
    by one with their preview files, and the moved page's preview (which the `52` rebuild
    overwrote, since the page wore a foreign index) is redrawn from the placed slide by
    `28.preview_slide`.

Inputs
    `user_data/tmvev_banc_unmatched_annotations.csv` + the run folder's
        `validation/pool_categories_annotation.csv` (the two copies `22.agree` gates).
    `data/clock_validated_expanded/BANC_validated_197.csv`   the active table the 6 must NOT be in.
    `neuron_indexes/banc_v888/neuron_index.parquet`   native type / soma side / existence.
    `user_data/clock_plate_row_order.csv`   the claimed letters' anatomical order for the rows.
    `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json`   `50`'s frames.
    `data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC`   the 0.03 mesh consensus.

Outputs
    `data/processed/type_mapper-excluded-nonclock-crops-<stamp>/{crops/,rendered/,excluded_rows.csv}`
        (git-ignored) — the 24 crops, the render index and the per-row measurement.
    The deck: +1 page at position 13; previews 1-12 byte-identical, old 13-19 renamed 14-20
        byte-identical, a new 13.png. The pre-run deck and previews supersede to `archive/`.
    `records/<date>_type_mapper-excluded-nonclock-crop-page-banc03/{run_manifest.json, record.md,
        provenance.json}`.

Gates — refuse rather than write
    1. the population: exactly 6 `unmatched_excluded` rows, the two curation copies agree, none is in
       the 197 table, every id exists in banc_v888, every claimed letter resolves to ONE block;
    2. the render: one scene certified at neuron alpha 0.8, BANC, 6 layers;
    3. the midline: each profile's mirror fit within `50.NOISE_PX` of the projected volume line;
    4. the insert is additive: page count +1, the new page sits directly after the BANC groups page,
       every pre-existing page's ordered picture-digest list unchanged at its shifted position, the
       new page embeds exactly the 24 crops this run wrote, `05.check_geometry` clean;
    5. previews: 1-12 byte-identical, old 13-19 byte-identical at 14-20, nothing pruned;
    6. nothing is written while the deck is open in PowerPoint (the `~$` lock `45` records).

Usage
    python analysis/246_excluded_nonclock_crop_page.py [--stamp NAME] [--out-deck PATH]
        [--skip-render] [--no-page] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


#: `52` owns the crop-scheme machinery (measurement, render, gates, page geometry); importing it
#: brings its four loaded helpers too. Nothing here is copied — the ink split, the fraction
#: projection, the padding, the header-fit and a page's picture identity all stay in their owners.
M52 = load("crop_gallery_for246", "52_crop_scheme_gallery.py")
M50, M05, M22, M04 = M52.M50, M52.M05, M52.M22, M52.M04
#: `28.preview_slide` rebuilds a page's look-alike from the saved slide; the relocate mode needs it
#: because the moved page's own preview was overwritten by the `52` rebuild that misplaced it.
M28 = load("validated_grid_for246", "28_validated_plate_and_grid.py")

DECK = be.FIGURES / f"{be.PRODUCER}-validation-expansion_banc03.pptx"
AFTER_TITLE_PREFIX = f"{M52.TITLE_PREFIX} — BANC groups"        # page 12, found by title not index
NEW_TITLE = "Validation expansion — BANC's 6 excluded non-clock neurons, four crop schemes"
EXCLUDED_HUE = M22.GROUP_HUE["unmatched_excluded"]              # grey, the ink page 2 uses
VOL = "BANC"
#: the same 0.03 BANC consensus the 2026-10-29 deck run used; MCNS keeps 52's default (unused here,
#: but load_measurement builds both volumes' mesh_ink from the keys it is given).
CONSENSUS_SRC = {"MCNS": M52.CONSENSUS_SRC_DEFAULT["MCNS"],
                 "BANC": "data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC"}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_excluded() -> list:
    """The 6 `unmatched_excluded` rows, derived through `22`'s gated read, in plate order."""
    hand = pd.read_csv(be.PROJECT / M22.HAND, dtype=str, keep_default_na=False)
    run = pd.read_csv(be.PROJECT / M22.CELL / "validation/pool_categories_annotation.csv",
                      dtype=str, keep_default_na=False)
    run = run[run["category"] == "unmatched"]
    M22.agree(hand, run)                       # the versioned table and the run folder must agree
    rows = []
    for _, x in hand.iterrows():
        code = x.unmatched_annotation.strip()
        if not code or M22.group_of(code, x.human_verified_type) != "unmatched_excluded":
            continue
        rows.append({"vol": VOL, "bodyId": x.target_bodyId, "claimed": x.branch_source_type,
                     "native": x.branch_target_type, "verified": x.human_verified_type.strip(),
                     "side": x.banc_soma_side, "hue": EXCLUDED_HUE, "borrowed": True})
    if len(rows) != 6:
        raise SystemExit(f"[246] the curation resolves to {len(rows)} excluded non-clock neurons, "
                         "not the 6 page 2 draws — the population moved, re-ask rather than re-scope")
    active = pd.read_csv(M52.TABLE_BANC, dtype=str).fillna("")
    back = [r["bodyId"] for r in rows if r["bodyId"] in set(active.bodyId)]
    if back:
        raise SystemExit(f"[246] {back} are back in the active 197 table — an excluded neuron that "
                         "was re-admitted is not a crop of the excluded population")
    idx = pd.read_parquet(be.NEURON_INDEXES / "banc_v888/neuron_index.parquet")
    idx["bodyId"] = idx["bodyId"].astype(str)
    k = idx.set_index("bodyId")
    absent = [r["bodyId"] for r in rows if r["bodyId"] not in k.index]
    if absent:
        raise SystemExit(f"[246] {absent} are not in the banc_v888 index")
    for r in rows:
        hits = M50.block_of(r["claimed"])
        if len(hits) != 1:
            raise SystemExit(f"[246] {r['bodyId']} claims {r['claimed']!r}, which resolves to "
                             f"{hits} — the borrowed frame must be one block of the plate")
        r["block"] = hits[0]
        if str(k.at[r["bodyId"], "type"]) != r["native"]:
            raise SystemExit(f"[246] {r['bodyId']}: the curation names {r['native']!r} but the index "
                             f"says {k.at[r['bodyId'], 'type']!r} — the native name drifted")
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv", dtype=str, keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    rows.sort(key=lambda r: (rank[r["claimed"]], int(r["bodyId"])))
    print(f"[246] {len(rows)} excluded non-clock neurons, grey {EXCLUDED_HUE}, borrowed blocks "
          f"{ {r['claimed']: r['block'] for r in rows} }")
    return rows


def render(rows: list, out_dir: Path, skip: bool) -> dict:
    """One scene, six layers, through `52.render_scene`; --skip-render reuses its indexed profiles."""
    render_root = out_dir / "rendered"
    idx_file = render_root / "render_index.json"
    if skip:
        if not idx_file.is_file():
            raise SystemExit(f"[246] --skip-render but {idx_file} does not exist — render once first")
        profiles = {k: Path(v) for k, v in json.loads(idx_file.read_text()).items()}
        missing = [r["bodyId"] for r in rows if r["bodyId"] not in profiles]
        if missing:
            raise SystemExit(f"[246] --skip-render cannot serve {missing}")
        for r in rows:
            p = profiles[r["bodyId"]]
            if not p.is_file():
                raise SystemExit(f"[246] the index names {p}, which is not on disk")
            scene = p.parent.parent
            M52.certify(scene, VOL, json.loads((scene / "render_params.json").read_text())["layers"])
        return profiles
    scene = M52.render_scene(VOL, [[int(r["bodyId"])] for r in rows],
                             [f"n{r['bodyId']}" for r in rows], [r["hue"] for r in rows],
                             render_root / "portraits" / VOL, "BANC excluded non-clock")
    M52.certify(scene, VOL, len(rows))
    profiles = {}
    for r in rows:
        hit = sorted((scene / "individual_profiles").glob(f"front_*n{r['bodyId']}*.png"))
        if len(hit) != 1:
            raise SystemExit(f"[246] {r['bodyId']} matched {len(hit)} profiles — one neuron, one image")
        profiles[r["bodyId"]] = hit[0]
    idx_file.parent.mkdir(parents=True, exist_ok=True)
    idx_file.write_text(json.dumps({k: str(v) for k, v in profiles.items()}, indent=2) + "\n",
                        encoding="utf-8")
    return profiles


def measure_and_crop(rows: list, profiles: dict, per_vol: dict, crops_dir: Path) -> list:
    """Measure each profile, gate the midline, crop the four schemes, publish any frame overflow."""
    m = per_vol[VOL]
    table = []
    for r in rows:
        got = M52.measure_one(profiles[r["bodyId"]], m, r["block"])
        M52.gate_midline(r["bodyId"], got)         # a mis-landed template is a defect, member or not
        r["crops"] = {}
        for c in M52.SCHEME_COLS:
            out = crops_dir / f"{VOL}__{r['bodyId']}__{c}.png"
            M50.save_crop(got["im"], got["boxes"][c], out)
            r["crops"][c] = out
        # An excluded neuron is NOT a member of the clock population, so the population/block frames
        # may legitimately cut it — that cut is part of the evidence. Publish it; do not refuse (the
        # premise of 52's member-containment gate does not hold here).
        overflow = {}
        for col in ("population", "block"):
            box = got["boxes"][col]
            for key, name in (("core_box", "core"), ("arbor_box", "arbor")):
                b = got.get(key)
                if b:
                    out_px = [max(0, box[0] - b[0]), max(0, box[1] - b[1]),
                              max(0, b[2] - box[2]), max(0, b[3] - box[3])]
                    if any(out_px):
                        overflow[f"{col}/{name}"] = out_px
        r["overflow"] = overflow
        table.append({k: r[k] for k in ("vol", "bodyId", "claimed", "native", "verified", "side",
                                        "block", "borrowed", "hue")} | {
            "portrait": str(profiles[r["bodyId"]].relative_to(be.PROJECT)),
            "image_size": got["size"], "anchor_template_bbox": got["anchor"],
            "core_box": got["core_box"], "arbor_box": got["arbor_box"],
            "arbor_over_core_px": got["arbor_ratio"], "core_ink_px": got["core_px"],
            "midline_projection": got["midline"], "boxes": got["boxes"], "clamps": got["clamps"],
            "aspect": got["aspects"], "overflow_px": overflow})
    drift = max(t["midline_projection"]["drift_px"] for t in table)
    clamped = {(t["bodyId"], c): v for t in table for c, v in t["clamps"].items() if any(v.values())}
    cut = {t["bodyId"]: t["overflow_px"] for t in table if t["overflow_px"]}
    print(f"[246] {len(table)} rows x {len(M52.SCHEME_COLS)} schemes; worst midline drift {drift} px "
          f"(floor {M50.NOISE_PX}); {len(clamped)} crops clamped; {len(cut)} rows cut by a "
          f"population/block frame (published, not gated): {sorted(cut)}")
    return table


def build_page(prs, blank, geo, rows, note):
    """One page, one row per excluded neuron, four columns for the four framings (page 12's shape)."""
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    img_w = (geo["usable_w"] - M52.LABEL_MM - (len(M52.SCHEME_COLS) - 1) * M52.GAP_MM) \
        / len(M52.SCHEME_COLS)
    n = len(rows)
    row_h = min(M52.GROUP_ROW_MM, (geo["budget"] - (n - 1) * M52.GAP_MM) / n)
    slide, d, canvas = M52.new_slide(prs, blank, geo)
    M52.add_head(slide, d, geo, NEW_TITLE, note)
    x = M52.MARGIN_X_MM + M52.LABEL_MM
    for c in M52.SCHEME_COLS:
        box = slide.shapes.add_textbox(Mm(x), Mm(M52.HEAD_TOP_MM + M52.HEAD_H_MM), Mm(img_w),
                                       Mm(M52.HEADER_ROW_H_MM)).text_frame
        box.text = M52.COL_HEAD[c]
        box.paragraphs[0].font.size = Pt(7)
        box.paragraphs[0].alignment = PP_ALIGN.CENTER
        d.text((x * M52.PX_PER_MM, (M52.HEAD_TOP_MM + M52.HEAD_H_MM) * M52.PX_PER_MM),
               M52.COL_HEAD[c], fill=(60, 60, 60))
        x += img_w + M52.GAP_MM
    cursor = geo["rows_top"]
    band = "BANC · excluded non-clock (curator removed) — 6 neurons"
    hb = slide.shapes.add_textbox(Mm(M52.MARGIN_X_MM), Mm(cursor), Mm(geo["usable_w"]),
                                  Mm(M52.BAND_MM - 1)).text_frame
    hb.text = band
    hb.paragraphs[0].font.size = Pt(7)
    hb.paragraphs[0].font.bold = True
    d.text((M52.MARGIN_X_MM * M52.PX_PER_MM, cursor * M52.PX_PER_MM), band, fill=(20, 20, 120))
    cursor += M52.BAND_MM
    placed = []
    for r in rows:
        tb = slide.shapes.add_textbox(Mm(M52.MARGIN_X_MM), Mm(cursor), Mm(M52.LABEL_MM), Mm(row_h))
        tf = tb.text_frame
        tf.text = r["bodyId"]
        tf.paragraphs[0].font.size = Pt(6)
        p2 = tf.add_paragraph()
        p2.text = f"claimed {r['claimed']} -> {r['native']}"
        p2.font.size = Pt(5.5)
        p3 = tf.add_paragraph()
        p3.text = f"{r['verified'] or 'excluded'} · {r['block']} [borrowed]"
        p3.font.size = Pt(5.5)
        d.text((M52.MARGIN_X_MM * M52.PX_PER_MM, (cursor + 1) * M52.PX_PER_MM), r["bodyId"],
               fill=(20, 20, 120))
        d.text((M52.MARGIN_X_MM * M52.PX_PER_MM, (cursor + 9) * M52.PX_PER_MM),
               f"claimed {r['claimed']} -> {r['native']}", fill=(90, 90, 90))
        d.text((M52.MARGIN_X_MM * M52.PX_PER_MM, (cursor + 17) * M52.PX_PER_MM),
               f"{r['verified'] or 'excluded'} · {r['block']} [borrowed]", fill=(90, 90, 90))
        x = M52.MARGIN_X_MM + M52.LABEL_MM
        cells = []
        for c in M52.SCHEME_COLS:
            with Image.open(r["crops"][c]) as probe:
                w_px, h_px = probe.size
            w, h = M05.fit(w_px, h_px, img_w, row_h)
            M52.paste(slide, canvas, r["crops"][c], x + (img_w - w) / 2, cursor + (row_h - h) / 2, w, h)
            cells.append((c, w, h, w_px, h_px))
            x += img_w + M52.GAP_MM
        placed.append({"bodyId": r["bodyId"], "claimed": r["claimed"], "native": r["native"],
                       "block": r["block"], "hue": r["hue"], "neuron_alpha": M52.NEURON_ALPHA,
                       "overflow_px": r["overflow"],
                       "crops_mm": [[round(w, 2), round(h, 2)] for _, w, h, _, _ in cells],
                       "px": [[w_px, h_px] for _, _, _, w_px, h_px in cells]})
        cursor += row_h + M52.GAP_MM
    if cursor - M52.GAP_MM > geo["limit"]:
        raise SystemExit(f"[246] the page overflows: its last row ends at {cursor - M52.GAP_MM:.1f} "
                         f"mm against the {geo['limit']:.1f} mm band")
    layout = {"kind": "excluded_rows", "rows": n, "row_h_mm": round(row_h, 2),
              "img_w_mm": round(img_w, 2), "bottom_mm": round(cursor - M52.GAP_MM, 1),
              "placed": placed}
    return (NEW_TITLE, canvas), layout


def compose(deck: Path, rows: list, note: str, scratch: bool) -> dict:
    """Insert the page after the BANC groups page; prove every other page's pictures did not move."""
    from pptx import Presentation
    lock = deck.parent / f"~${deck.name}"
    if lock.is_file():
        raise SystemExit(f"[246] {lock.name} exists — the deck is open in PowerPoint; a save from "
                         "that window overwrites whatever this run places. Close it and re-run.")
    if not deck.is_file():
        raise SystemExit(f"[246] {deck.name} does not exist")
    prs = Presentation(str(deck))
    geo = M52.page_geometry(deck)
    titles = M05.first_lines(prs)
    after_idx = next((i for i, t in enumerate(titles) if t.startswith(AFTER_TITLE_PREFIX)), None)
    if after_idx is None:
        raise SystemExit(f"[246] no page titled {AFTER_TITLE_PREFIX!r}… — page 12 is where this page "
                         "belongs; found: " + " | ".join(t[:30] for t in titles))
    if NEW_TITLE in titles:
        # the repair half of the documented 52 -> 246 order: `52` appends its own pages after every
        # foreign page, which relocates this one. Correct placement refuses (nothing to do); a
        # misplaced page is moved back, gated the same way, with its previews repaired.
        cur_idx = titles.index(NEW_TITLE)
        if cur_idx == after_idx + 1:
            raise SystemExit(f"[246] {NEW_TITLE!r} already sits directly after the BANC groups "
                             "page — idempotent by refusal, nothing to relocate")
        return relocate(deck, prs, after_idx, cur_idx, scratch)
    n_before = len(prs.slides)
    pics_before = M05.page_pictures(prs)
    prev_dir = M05.preview_dir(deck)
    previews_before = {p.name: sha(p) for p in sorted(prev_dir.glob("*.png"))} \
        if prev_dir.is_dir() else {}

    blank = prs.slide_layouts[6]
    (title, canvas), layout = build_page(prs, blank, geo, rows, note)
    id_list = prs.slides._sldIdLst
    new_el = list(id_list)[-1]
    id_list.remove(new_el)
    id_list.insert(after_idx + 1, new_el)        # `57`'s single-entry move
    new_pos = after_idx + 2                      # 1-based position of the inserted page

    staged = deck.with_name(deck.stem + ".staged.pptx")
    prs.save(str(staged))
    after = Presentation(str(staged))
    titles_after, pics_after = M05.first_lines(after), M05.page_pictures(after)
    if len(after.slides) != n_before + 1:
        staged.unlink()
        raise SystemExit(f"[246] the staged deck has {len(after.slides)} pages, expected {n_before + 1}")
    if titles_after[after_idx + 1] != NEW_TITLE:
        staged.unlink()
        raise SystemExit(f"[246] the new page landed at {titles_after[after_idx + 1]!r}, not after "
                         "the BANC groups page")
    moved = []
    for i in range(n_before):
        shifted = i + 1 if i >= after_idx + 1 else i
        if pics_after[shifted] != pics_before[i]:
            moved.append(i + 1)
    if moved:
        staged.unlink()
        raise SystemExit(f"[246] the insert changed pre-existing page(s) {moved} — this script adds "
                         "one page, it does not redraw the deck's")
    want = {sha(r["crops"][c])[:16] for r in rows for c in M52.SCHEME_COLS}
    new_pics = pics_after[after_idx + 1]
    if len(new_pics) != len(rows) * len(M52.SCHEME_COLS) or {d for d, _, _ in new_pics} != want:
        staged.unlink()
        raise SystemExit(f"[246] the new page embeds {len(new_pics)} pictures, "
                         f"{len({d for d, _, _ in new_pics} & want)} matching its "
                         f"{len(want)} crops — a crop was dropped between the folder and the page")
    bad = M05.check_geometry(staged)
    if bad:
        staged.unlink()
        raise SystemExit(f"[246] the saved deck overruns its page: {bad[:3]}")

    archive = None
    if not scratch:
        archive = be.archive_superseded(deck)
        if archive and prev_dir.is_dir():        # copy the prior previews beside the archived deck
            apre = archive.parent / prev_dir.name
            apre.mkdir(parents=True, exist_ok=True)
            for p in sorted(prev_dir.glob("*.png")):
                shutil.copy2(p, apre / p.name)
    staged.replace(deck)

    # previews: 1..new_pos-1 keep their bytes; old new_pos..n_before shift up one; the new page writes
    # at new_pos. Descending rename so 13->14 does not clobber the old 14 before it moves to 15.
    if prev_dir.is_dir():
        for n in range(n_before, new_pos - 1, -1):
            src = prev_dir / f"{n}.png"
            if src.is_file():
                src.replace(prev_dir / f"{n + 1}.png")
    canvas.save(M05.preview_file(deck, new_pos))
    for name, digest in previews_before.items():
        n = int(Path(name).stem)
        target = name if n < new_pos else f"{n + 1}.png"
        now = prev_dir / target
        if not now.is_file() or sha(now) != digest:
            raise SystemExit(f"[246] the insert disturbed preview {name} (now {target}) — a page a "
                             "reader already cites must keep its pixels")
    gone = M05.prune_previews(deck, len(after.slides))
    live = Presentation(str(deck))
    if M05.first_lines(live)[after_idx + 1] != NEW_TITLE:
        raise SystemExit("[246] the placed deck's inserted page is not the page this run built")
    print(f"[246] deck -> {M05.display_path(deck)}: {n_before} -> {len(live.slides)} pages, new page "
          f"at {new_pos}, {len(new_pics)} pictures, pre-pages {'unchanged' if not moved else 'CHANGED'}, "
          f"previews shifted {new_pos}..{n_before} -> {new_pos + 1}..{n_before + 1}, pruned {gone or []}")
    return {"mode": "insert", "pages_before": n_before, "pages_after": len(live.slides),
            "new_page": new_pos,
            "inserted_after_title": titles[after_idx], "title": NEW_TITLE,
            "pictures": len(new_pics), "pre_pages_untouched": not moved,
            "page_size_mm": [round(geo["w"], 1), round(geo["h"], 1)], "layout": layout,
            "previews_unchanged": sorted(n for n in previews_before if int(Path(n).stem) < new_pos),
            "previews_shifted": {n: f"{int(Path(n).stem) + 1}.png" for n in previews_before
                                 if int(Path(n).stem) >= new_pos},
            "preview_new": f"{new_pos}.png", "previews_pruned": gone,
            "superseded": (M05.display_path(archive) if archive else None)}


def relocate(deck: Path, prs, after_idx: int, cur_idx: int, scratch: bool) -> dict:
    """Move the page from cur_idx to after_idx + 1 (0-based) and repair the previews the move shifts.

    The repair half of the documented `52 -> 246` order: `52`'s rebuild appends its own pages after
    every foreign page, so this page ends up first among the foreign tail. The pages between the
    two positions slide up by one; their preview files slide with them (ascending rename, so each
    file moves before the file that would take its old name), and this page's own preview — which
    the `52` rebuild overwrote, since the page wore a foreign index there — is redrawn from the
    placed slide by `28.preview_slide`. Every page's picture digests must move as a block, and
    every preview outside the moved span must stay byte-identical.
    """
    from pptx import Presentation

    n_before = len(prs.slides)
    pics_before = M05.page_pictures(prs)
    prev_dir = M05.preview_dir(deck)
    previews_before = {p.name: sha(p) for p in sorted(prev_dir.glob("*.png"))} \
        if prev_dir.is_dir() else {}
    if cur_idx > after_idx:
        raise SystemExit(f"[246] the page sits at position {cur_idx + 1}, AFTER the BANC groups "
                         f"page at {after_idx + 1} — a `52` rebuild moves this page earlier, never "
                         "later, so this is not the documented repair case; re-ask rather than "
                         "guessing the direction")
    id_list = prs.slides._sldIdLst
    el = list(id_list)[cur_idx]
    # removing an element BEFORE the anchor shifts the anchor down one, so the element goes back at
    # `after_idx` (post-removal) to sit directly after it — the insert path's `after_idx + 1` is
    # correct only because nothing has been removed yet.
    insert_at = after_idx if cur_idx < after_idx else after_idx + 1
    id_list.remove(el)
    id_list.insert(insert_at, el)
    target = insert_at + 1                       # 1-based final position
    old1 = cur_idx + 1                           # 1-based old position

    staged = deck.with_name(deck.stem + ".staged.pptx")
    prs.save(str(staged))
    after = Presentation(str(staged))
    titles_after, pics_after = M05.first_lines(after), M05.page_pictures(after)
    if len(after.slides) != n_before:
        staged.unlink()
        raise SystemExit(f"[246] the relocate changed the page count to {len(after.slides)}")
    if titles_after[insert_at] != NEW_TITLE:
        staged.unlink()
        raise SystemExit(f"[246] the relocated page landed at {titles_after[insert_at]!r}, "
                         "not directly after the BANC groups page")
    bad = []
    for i in range(n_before):
        newpos = (target - 1) if i == cur_idx else (i - 1 if cur_idx < i <= target - 1 else i)
        if pics_after[newpos] != pics_before[i]:
            bad.append(i + 1)
    if bad:
        staged.unlink()
        raise SystemExit(f"[246] the relocate changed page(s) {bad[:3]} — a move reorders, it "
                         "does not redraw")
    bad_geo = M05.check_geometry(staged)
    if bad_geo:
        staged.unlink()
        raise SystemExit(f"[246] the saved deck overruns its page: {bad_geo[:3]}")
    archive = None
    if not scratch:
        archive = be.archive_superseded(deck)
        if archive and prev_dir.is_dir():
            apre = archive.parent / prev_dir.name
            apre.mkdir(parents=True, exist_ok=True)
            for p in sorted(prev_dir.glob("*.png")):
                shutil.copy2(p, apre / p.name)
    staged.replace(deck)

    for n in range(old1 + 1, target + 1):
        src = prev_dir / f"{n}.png"
        if src.is_file():
            src.replace(prev_dir / f"{n - 1}.png")
    live = Presentation(str(deck))
    M28.preview_slide(live.slides[after_idx + 1], M05.preview_file(deck, target))
    for name, digest in previews_before.items():
        n = int(Path(name).stem)
        if n == old1:
            continue          # the moved page's old slot is refilled by the shift above
        tgt = f"{n - 1}.png" if old1 < n <= target else name
        now = prev_dir / tgt
        if not now.is_file() or sha(now) != digest:
            raise SystemExit(f"[246] the relocate disturbed preview {name} (now {tgt}) — a page a "
                             "reader already cites must keep its pixels")
    print(f"[246] relocate -> {M05.display_path(deck)}: page {old1} -> {target} of {n_before}, "
          f"picture digests moved as a block, previews {old1 + 1}..{target} shifted to "
          f"{old1}..{target - 1}, fresh {target}.png drawn from the placed slide")
    return {"mode": "relocate", "pages_before": n_before, "pages_after": n_before,
            "from_position": old1, "new_page": target, "title": NEW_TITLE,
            "inserted_after_title": M05.first_lines(live)[after_idx],
            "pictures": 0, "pre_pages_untouched": True,
            "previews_shifted": {f"{n}.png": f"{n - 1}.png" for n in range(old1 + 1, target + 1)},
            "preview_redrawn": f"{target}.png",
            "previews_unchanged": sorted(n for n in previews_before
                                         if int(Path(n).stem) < old1 or int(Path(n).stem) > target),
            "previews_pruned": [],
            "superseded": (M05.display_path(archive) if archive else None)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--out-deck", default=None,
                    help="compose into THIS scratch copy instead of the live banc03 deck; no archive")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse this stamp's indexed profiles (certified at alpha 0.8) instead of rendering")
    ap.add_argument("--no-page", action="store_true", help="render and crop only; touch no deck")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    deck = Path(args.out_deck).resolve() if args.out_deck else DECK
    scratch = bool(args.out_deck)
    rows = read_excluded()
    per_vol = M52.load_measurement(CONSENSUS_SRC)
    out_dir = be.PROCESSED / f"{be.PRODUCER}-excluded-nonclock-crops-{args.stamp}"
    if args.dry_run:
        for r in rows:
            print(f"   {r['bodyId']} claimed {r['claimed']:9s} -> {r['native']:8s} "
                  f"block {r['block']} [borrowed] verified {r['verified'] or '(blank)'}")
        print(f"[246] would write {out_dir.relative_to(be.PROJECT)} (git-ignored) and insert one "
              f"page after {AFTER_TITLE_PREFIX!r} in {deck.name}")
        return 0

    # A deck that already carries the page needs no pixels: the relocate mode moves it back after a
    # `52` rebuild and repairs its previews, so the render/crop pipeline is skipped entirely.
    relocate_only = False
    if not args.no_page and deck.is_file():
        from pptx import Presentation
        relocate_only = NEW_TITLE in M05.first_lines(Presentation(str(deck)))
    if relocate_only:
        print("[246] the deck already carries the page — relocate mode (a 52 rebuild moved it); "
              "no render, no crops")
        composed = compose(deck, [], "", scratch)
        probe = scratch
        record = be.new_record(f"{be.PRODUCER}-excluded-nonclock-crop-page-banc03"
                               + ("-probe-run" if probe else ""))
        prior = be.preserve_prior_manifest(record, "run_manifest.json")
        prov = be.provenance()
        manifest = {
            "script": "analysis/246_excluded_nonclock_crop_page.py", "stamp": args.stamp,
            "run_kind": ("PROBE — a scratch --out-deck relocate; the deliverable deck and its "
                         "record are untouched" if probe else "the deliverable run"),
            "run_mode": "relocate — the deck already carried the page (a 52 rebuild relocated it); "
                        "no render, no crops: the pixels and their gates are the inserting run's, "
                        "preserved as same_folder_previous_run",
            "population": {"rows": len(rows), "ids": [r["bodyId"] for r in rows],
                           "claimed": {r["bodyId"]: r["claimed"] for r in rows},
                           "native": {r["bodyId"]: r["native"] for r in rows},
                           "verified": {r["bodyId"]: r["verified"] for r in rows}},
            "hue": EXCLUDED_HUE, "neuron_alpha": M52.NEURON_ALPHA,
            "layout": composed,
            "deck": {"path": M05.display_path(deck), "bytes": deck.stat().st_size,
                     "sha256": sha(deck)},
            "grade": {"composed_on": str(prov["drocat_sha"])[:7],
                      "drocat_dirty": bool(prov["drocat_dirty"])},
        }
        if prior:
            manifest["same_folder_previous_run"] = prior
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        if not probe:
            (record / "record.md").write_text(record_md(args, rows, [], composed, 0, prov),
                                              encoding="utf-8")
        pv = json.loads((record / "provenance.json").read_text())
        print(f"[246] record -> {record.relative_to(be.PROJECT)}  "
              f"drocat {pv['drocat_sha'][:7]} dirty={pv['drocat_dirty']}")
        return 0

    crops_dir = out_dir / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)
    profiles = render(rows, out_dir, args.skip_render)
    table = measure_and_crop(rows, profiles, per_vol, crops_dir)
    (out_dir / "excluded_rows.csv").write_text(
        pd.DataFrame(table).to_json(orient="records", indent=1), encoding="utf-8")
    drift = max(t["midline_projection"]["drift_px"] for t in table)

    prov = be.provenance()
    grade = (f"Rendered at neuron alpha {M52.NEURON_ALPHA:g}, BANC mesh {M04.mesh_alpha(VOL):g}"
             if not args.skip_render else
             f"Pixels from the {args.stamp} render, alpha {M52.NEURON_ALPHA:g}, BANC mesh "
             f"{M04.mesh_alpha(VOL):g}")
    grade += f" | DROCAT {str(prov['drocat_sha'])[:7]} {'dirty' if prov['drocat_dirty'] else 'clean'}"
    note = (f"One row per neuron x four framings (mesh/population/skeleton/block): the 6 BANC neurons "
            f"the curator excluded as non-clock (16 -> unmatched_excluded), removed from the "
            f"validated table. Block borrowed from the claimed letter; grey = 22's excluded hue. "
            f"{grade}")

    composed = {"skipped": True}
    if not args.no_page:
        composed = compose(deck, rows, note, scratch)
    else:
        print("[246] --no-page: crops written, the deck untouched")

    probe = scratch or args.no_page
    record = be.new_record(f"{be.PRODUCER}-excluded-nonclock-crop-page-banc03"
                           + ("-probe-run" if probe else ""))
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    manifest = {
        "script": "analysis/246_excluded_nonclock_crop_page.py", "stamp": args.stamp,
        "run_kind": ("PROBE — a scratch --out-deck or --no-page run; the deliverable deck and its "
                     "record are untouched" if probe else "the deliverable run"),
        "basis": "the 6 unmatched_excluded rows of the versioned curation, derived through 22.agree "
                 "and 16.token_for; the block is borrowed from the mapper's claimed letter",
        "population": {"rows": len(rows), "by_block": {b: sum(1 for r in rows if r["block"] == b)
                                                       for b in sorted({r["block"] for r in rows})},
                       "ids": [r["bodyId"] for r in rows],
                       "claimed": {r["bodyId"]: r["claimed"] for r in rows},
                       "native": {r["bodyId"]: r["native"] for r in rows},
                       "verified": {r["bodyId"]: r["verified"] for r in rows}},
        "schemes": {c: M52.COL_HEAD[c] for c in M52.SCHEME_COLS},
        "hue": EXCLUDED_HUE, "neuron_alpha": M52.NEURON_ALPHA, "mesh_alpha_banc": M04.mesh_alpha(VOL),
        "consensus_src": CONSENSUS_SRC,
        "measurement_source": {"path": str(M52.MEASUREMENT.relative_to(be.PROJECT)),
                               "sha256": sha(M52.MEASUREMENT)},
        "gates": {"midline_drift_px_worst": drift, "noise_floor_px": M50.NOISE_PX,
                  "containment": "NOT gated for this population: an excluded neuron is not a member "
                                 "of the clock population, so the population/block frames may cut "
                                 "it; the cut is published per row as overflow_px",
                  "overflow_px": {t["bodyId"]: t["overflow_px"] for t in table if t["overflow_px"]},
                  "crops_clamped": {f"{t['bodyId']}/{c}": v for t in table
                                    for c, v in t["clamps"].items() if any(v.values())}},
        "rows": table, "layout": composed,
        "deck": ({"path": M05.display_path(deck), "bytes": deck.stat().st_size, "sha256": sha(deck)}
                 if not args.no_page else {"skipped": True}),
        "crops_dir": str(out_dir.relative_to(be.PROJECT)),
        "grade": {"composed_on": str(prov["drocat_sha"])[:7], "drocat_dirty": bool(prov["drocat_dirty"])},
        "caveats": [
            "the block frame is borrowed from the mapper's claimed letter (50.block_of), marked "
            "[borrowed]; the neuron settles nothing and is in no block's population",
            "grey is 22.GROUP_HUE['unmatched_excluded'], the same ink page 2 draws the excluded in",
            "the page title is foreign to 52 (no 'type_mapper crop schemes' prefix) so 52 never drops "
            "it; a full 52 rebuild relocates it, so the run order is 52 -> 246",
            "previews 1-12 keep their bytes and old 13-19 shift to 14-20 byte-identical; only the new "
            "13.png is drawn fresh, because a position-named preview cannot stay put across an insert",
        ],
    }
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    if not probe:
        (record / "record.md").write_text(record_md(args, rows, table, composed, drift, prov),
                                          encoding="utf-8")
    pv = json.loads((record / "provenance.json").read_text())
    print(f"[246] crops -> {out_dir.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[246] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {pv['drocat_sha'][:7]} dirty={pv['drocat_dirty']}")
    return 0


def record_md(args, rows, table, composed, drift, prov) -> str:
    rel = isinstance(composed, dict) and composed.get("mode") == "relocate"
    ins = isinstance(composed, dict) and not composed.get("skipped") and not rel
    lines = [
        f"# {time.strftime('%Y-%m-%d')} — the 6 excluded non-clock BANC neurons under four crop schemes",
        "",
        "## Question",
        "",
        "Give the 6 BANC neurons page 2's curator coded `wrong typing, excluded` (nothing clock-like",
        "verified, removed from the validated table) the same four framings page 12 gives the retyped",
        "BANC clock neurons — mesh, population, skeleton, block — on a new page inserted directly",
        "after page 12 of `figures/type_mapper-validation-expansion_banc03.pptx` (user, 2026-11-10).",
        "",
        "## Inputs",
        "",
        "- `user_data/tmvev_banc_unmatched_annotations.csv` + the run folder's",
        "  `pool_categories_annotation.csv`, gated equal by `22.agree`; the 6 are",
        "  `16.token_for('x', verified) == unmatched_excluded`.",
        "- `data/clock_validated_expanded/BANC_validated_197.csv` (the 6 must NOT be in it),",
        "  `neuron_indexes/banc_v888`, `user_data/clock_plate_row_order.csv`.",
        "- `50`'s `midline_measurement.json`; BANC mesh consensus",
        "  `data/raw/skeleton_profiles/type_mapper-full5-banc03/BANC` (0.03, same as the deck).",
        "",
        "## Result",
        "",
        f"- Population {len(rows)} rows; borrowed blocks "
        f"{ {r['claimed']: r['block'] for r in rows} }; grey {EXCLUDED_HUE}, neuron alpha "
        f"{M52.NEURON_ALPHA}.",
        f"- {len(rows) * len(M52.SCHEME_COLS)} crops; worst midline drift {drift} px (floor "
        f"{M50.NOISE_PX}).",
    ]
    if rel:
        lines += [
            f"- RELOCATE run: a `52` rebuild had appended its pages ahead of this one (position "
            f"{composed['from_position']}); this run moved it back to {composed['new_page']}, "
            "directly after the BANC groups page. No render, no crops — the page's pixels and "
            "their gates are the inserting run's (same-folder previous run).",
            f"- Picture digests moved as a block; previews "
            f"{composed['previews_shifted']} shifted byte-identical, a fresh "
            f"{composed['preview_redrawn']} drawn from the placed slide (`28.preview_slide`, whose "
            "text style differs slightly from the canvas-built previews of the sibling pages), "
            "every other preview byte-identical.",
            f"- Pre-run deck + previews archived at `{composed.get('superseded')}`.",
            "",
            "## Gates",
            "",
            "- The 6 ids still derive through `22.agree` + `16.token_for`, stay absent from the 197",
            "  table, and exist in banc_v888 (the population gate runs on every relocate too).",
            "- The move is gated: page count unchanged, the page lands directly after the BANC",
            "  groups page, every page's ordered picture digests equal its pre-move list at the",
            "  shifted position, `05.check_geometry` clean, previews outside the moved span",
            "  byte-identical.",
        ]
    else:
        if ins:
            lines += [
                f"- Deck {composed['pages_before']} -> {composed['pages_after']} pages; new page at "
                f"{composed['new_page']} (after `{composed['inserted_after_title']}`), "
                f"{composed['pictures']} pictures; pre-existing pages' pictures unchanged.",
                "- Previews 1-12 byte-identical; old 13-19 renamed 14-20 byte-identical; new 13.png.",
                f"- Pre-run deck + previews archived at `{composed.get('superseded')}`.",
            ]
        cut = {t["bodyId"]: t["overflow_px"] for t in table if t["overflow_px"]}
        lines += [
            "",
            "## Gates",
            "",
            "- The 6 ids derive through `22.agree` + `16.token_for`, are absent from the 197 table,",
            "  exist in banc_v888, and each claimed letter resolves to one borrowed block.",
            "- The render is certified at alpha 0.8 / BANC / 6 layers; each profile's midline within",
            "  the noise floor.",
            "- Containment is NOT gated: an excluded neuron is not a member of the clock population,",
            "  so the population/block frames may cut it; the cut is published as `overflow_px`.",
            "- The insert is additive: page count +1, the new page directly after the BANC groups",
            "  page, every pre-existing page's ordered picture digests unchanged at its shifted",
            "  position, the new page embeds exactly its 24 crops, `05.check_geometry` clean.",
            "",
            "## Caveats",
            "",
            f"- {len(cut)} of {len(rows)} rows are cut by a population/block frame (expected for "
            "non-members): " + (", ".join(sorted(cut)) if cut else "none") + ".",
        ]
    lines += [
        "",
        "## Caveats",
        "",
        "- The block is borrowed from the mapper's claimed letter; the neuron settles nothing.",
        "- The page title is foreign to `52`, so a full `52` rebuild relocates it — run order",
        "  52 -> 246 (this script relocates it back and repairs the previews).",
        f"- DROCAT {str(prov['drocat_sha'])[:7]} "
        f"{'dirty (working figure, not quotable)' if prov['drocat_dirty'] else 'clean'}.",
        "",
        "## Reproduction",
        "",
        "```bash",
        f"python analysis/246_excluded_nonclock_crop_page.py --stamp {args.stamp}"
        + (" --skip-render" if args.skip_render and not rel else ""),
        "```",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())