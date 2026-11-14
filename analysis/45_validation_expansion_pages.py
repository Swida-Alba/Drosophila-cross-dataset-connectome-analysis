#!/usr/bin/env python
"""45 — append the validation-EXPANSION pages to the deck `22` renamed.

Question
    `figures/type_mapper-validation-expansion.pptx` (until 2026-10-08 named
    `type_mapper-tmvev_unmatched-annotated.pptx`) is `22`'s three-page review of the 22 BANC
    neurons a curator coded by eye. The article's expansion argument is wider than that one
    curation: the same validation also put neurons INTO the published tables that no FAFB clock
    flow reaches — male-CNS's 26 `route_added` neurons (`CB4091` 20, `SMP217` 6), which `26`
    settled over three s-CPDN3 letters and `42` drew as a network — and BANC's single verified
    addition `SMP540` (`720575941461367507`), which `32`-`35` carried from a top backward /
    gap-fill(`high`) candidate that no pool ever adopted into `BANC_validated_198.csv` as `DN1pD`.
    Can those two expansions join the deck as skeletons — merged into one view per settled letter,
    then broken down to one portrait per neuron, plus the added neuron framed twice — so a reader
    can put a face to the numbers `26`/`42`/`35` publish?

What this script is NOT
    It computes nothing. `26`/`42` are the gates on male-CNS's 26 and `32`-`35` on `SMP540`; this
    run only re-derives their ID sets from the published files and REFUSES to draw a neuron one of
    those files does not name. And it does not rebuild `22`'s three pages: it APPENDS to the deck
    on disk, so annot12's pixels stay the clean-`e005a35` render they were graded on (AGENTS §5).
    `22` composes its deck from scratch, so an owner rebuild drops these pages — the run order
    after `22` is `22 → 45`, the same relationship `38` has to `28`.

Inputs
    `data/clock_validated_expanded/MCNS_validated_245.csv`   the 26 `route_added` rows and their
        `settled_type` / `custom_annotation` / `instance`.
    `data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv`   `42`'s derived list —
        the same 26 ids are read from it, so the deck page and the network cannot drift apart.
    `records/2026-10-05_type_mapper-mcns-validated-245/run_manifest.json`   `26`'s `graded_rows`,
        which is the only place the ready/hold grade lives; it rides in each caption.
    `data/clock_validated_expanded/BANC_validated_197.csv` + `user_data/banc_verified_additions.csv`
        the added neuron, and the letter the curation promised for it.
    `neuron_indexes/{male-cns_v1_0,banc_v888}/neuron_index.parquet`   every id must exist in its
        own volume before a scene is asked to draw it.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`   §0's axiom, re-derived.
    `user_data/clock_neuron_palette.csv` (through `04.load_palette`) and
    `user_data/clock_plate_row_order.csv`   the letters' plate hues and anatomical order.

Outputs
    `data/raw/skeleton_profiles/<producer>-validation-expansion-<stamp>/{MCNS,BANC}/plot-3d_*/`
        (git-ignored) — three scenes: 26 per-neuron layers, 3 aggregate layers, 1 addition layer.
    `data/processed/<producer>-validation-expansion-<stamp>/{portraits/,bytype/,addition/}` —
        the cells the deck embeds.
    `figures/type_mapper-validation-expansion.pptx` — three pages appended, and
        `figures/type_mapper-validation-expansion/{4,5,6}.png` previews.
    `records/<date>_<producer>-validation-expansion-pages-<stamp>/{expansion_pages_manifest.json,
        record.md, provenance.json}`.

Backend — `22`'s builders and `05`'s frame, imported
    The scene pass is `22`'s `VisualizeSkeleton` kwargs (tube, native mesh at `04.mesh_alpha(col)`
    in `04.BRAIN_MESH_HEX[col]`, `skip_synapse`, `legend_mode='layer'`) then
    `export_individuals_from_html`; the pages are `22.build_bytype_deck` / `22.build_portrait_deck`,
    which compose through `05.build_deck` / `05.fit`; the deck's own path comes from
    `22.deck_path()`, because two scripts naming one deck is how a live copy gets duplicated.
    `22`'s builders gained two things this run needs and nothing else: a `column` name (an MCNS
    page must not print `n BANC`) and a `slide_start` for the aggregate page, whose previews used
    to be numbered from its own first page — measured, an appended aggregate would have written
    `1.png` over the deck's real page-1 preview.

Gates
    1. the 26 ids are set-equal across `26`'s table, `42`'s filed edge list and `25`'s pack table,
       and `settled_type` == `custom_annotation` on every row;
    2. the three letters are §0 types and their plate hues resolve from the palette file;
    3. the addition is exactly ONE `verified_added` row, it equals the curated file's bodyId, its
       `settled_type` equals the letter the curation promised, and it carries no mapper value;
    4. every id exists in its own volume's index;
    5. the append is additive: every pre-existing page's ordered list of embedded-picture digests
       is identical before and after, and the pre-existing previews are byte-identical — a page
       that moved or re-drew fails here rather than in the reader's copy;
    6. nothing is written while EITHER deck name is open in PowerPoint (the `~$` lock is the trap
       `22` records: a save from that window overwrites whatever the script just placed);
    7. the appended pages carry the picture counts they claim, `05.check_geometry` finds nothing
       outside A4, and every header passes `22.header_fits` BEFORE it is drawn;
    8. if this script's own pages are already in the deck they are found by exact title and the
       run refuses rather than appending a second copy.

Usage
    python analysis/45_validation_expansion_pages.py [--stamp NAME] [--framing full|content]
        [--grid 4x4] [--skip-render] [--no-page] [--dry-run]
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
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

TABLE_MCNS = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
EDGELIST_42 = be.PROJECT / "data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv"
EDGELIST_41 = be.PROJECT / "data/clock_validated_expanded/SMP227_validated_edgelist.csv"
PACK_25 = be.PROCESSED / ("MCNS_candidate_CB4091_SMP217_map_back_FAFB/"
                          "CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv")
MANIFEST_26 = be.RECORDS / "2026-10-05_type_mapper-mcns-validated-245/run_manifest.json"
TABLE_BANC = be.PROJECT / "data/clock_validated_expanded/BANC_validated_197.csv"
ADDITIONS = be.USER_DATA / "banc_verified_additions.csv"
PACK_34 = be.PROCESSED / "BANC_candidate_SMP540_map_back_FAFB/pack_manifest.json"
EVIDENCE_33 = be.PROCESSED / "type_mapper-smp540-map-back-20261005_194943/summary.json"
OLD_DECK_NAME = "type_mapper-tmvev_unmatched-annotated.pptx"

DATASETS = {"MCNS": "male-cns:v1.0", "BANC": "banc_v888"}
INDEX_DIRS = {"MCNS": "male-cns_v1_0", "BANC": "banc_v888"}
#: `22`'s scene kwargs. Its `neuron_alpha=0.5` is a literal inside that call, so it is named here
#: once rather than buried in two places. RAISED to 0.8 on 2026-10-10 at the user's instruction
#: ("use neuron alpha = 0.8 in these renderings"), which re-draws every page this script owns;
#: `22`'s three pages stay at 0.5 by the same user's decision, so the deck is two-alpha and each
#: page's own note line names the alpha its pixels were drawn at (AGENTS §7: one grade word on a
#: two-grade figure is the trap, and an alpha is the same kind of claim).
NEURON_ALPHA = 0.8
VIEWPORT = "1600x900"
SCALE = 2
SUBJECT_CAPTION_PT, DETAIL_CAPTION_PT = 8.0, 6.0
TITLES = {
    "aggregate": "Validation expansion — male-CNS's 26 route_added neurons, one panel per letter",
    "portraits": "Validation expansion — the same 26 neurons, one portrait each",
    "addition": "Validation expansion — BANC's verified addition SMP540, framed twice",
    "double_agg": "Validation expansion — the 5thsLNv_LNd6 double claim, one panel per letter",
    "double_portraits": "Validation expansion — the four neurons the mapper named twice",
    "smp227_agg": "Validation expansion — SMP227's six validated neurons, one panel per letter",
    "smp227_portraits": "Validation expansion — the six neurons SMP227 splits over",
}
#: The blocks this deck can carry. `--blocks` picks a subset, and a block whose titles are already
#: in the deck refuses the run, so appending the fourth does not re-render the first three.
BLOCK_KEYS = ("route", "addition", "double", "smp227")
BLOCK_SUMMARY = {
    "route": "the merged route_added aggregate + its 26 portraits",
    "addition": "the verified addition, framed twice",
    "double": "the 5thsLNv_LNd6 double claim: 2 panels + 4 portraits",
    "smp227": "the SMP227 validated split: 2 panels + 6 portraits",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_mod(stem, filename):
    spec = importlib.util.spec_from_file_location(stem, be.ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A22 = load_mod("scene22", "22_tmvev_unmatched_annotation_scene.py")
A04 = load_mod("exp04", "04_export_clock_profiles.py")
A05 = load_mod("plate05", "05_profile_plate_pptx.py")
A12 = load_mod("lookalike12", "12_route_lookalike_scene.py")


def parse_grid(text):
    m = re.fullmatch(r"\s*(\d+)\s*[x×]\s*(\d+)\s*", text or "")
    if not m:
        raise SystemExit(f"[45] --grid wants WxH (e.g. 4x4), got {text!r}")
    return int(m.group(1)), int(m.group(2))


def page_pictures(prs):
    """A page's visual identity — `05.page_pictures`, imported since 2026-10-09 because `52` appends
    to this same deck and two definitions of one contract is how the two checks drift apart."""
    return A05.page_pictures(prs)


def first_lines(prs):
    """Each slide's first non-empty text line — `05.first_lines`, same reason."""
    return A05.first_lines(prs)


def read_expansion() -> dict:
    """The 26 male-CNS neurons and the 1 BANC addition, gated against what publishes them."""
    table = pd.read_csv(TABLE_MCNS, dtype=str, keep_default_na=False)
    rows = table[table.mapper_status == "route_added"].copy()
    ids = set(rows.bodyId)
    el = pd.read_csv(EDGELIST_42, dtype=str, keep_default_na=False)
    # The list's nodes are type names AND bodyIds, and male-CNS ids are short numbers (103556),
    # so "which entries are neurons" is answered by the published table, not by a digit count —
    # a 15-digit test silently selected nothing and the gate then compared empty sets.
    all_ids = set(table.bodyId)
    el_ids = {v for v in set(el.source) | set(el.target) if v in all_ids}
    if ids != el_ids:
        raise SystemExit(f"[45] `42`'s filed edge list covers a different set: "
                         f"{sorted(ids ^ el_ids)[:4]}")
    pack = pd.read_csv(PACK_25, dtype=str, keep_default_na=False)
    if set(pack.bodyId) != ids:
        raise SystemExit("[45] `25`'s pack table covers a different set of neurons")
    off = {r.bodyId: (r.settled_type, r.custom_annotation) for r in rows.itertuples()
           if r.settled_type != r.custom_annotation or not r.settled_type}
    if off:
        raise SystemExit(f"[45] `settled_type` and `custom_annotation` disagree on {off}")
    if (rows.fafb_mapped_type != "").any():
        raise SystemExit("[45] a route_added row carries a mapper value — these 26 are reached by "
                         "no FAFB clock flow, which is the whole point (§9)")

    fafb = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783/neuron_index.parquet",
                           columns=["cell_type", "type"])
    axioms = set(fafb[fafb.cell_type == "circadian_clock"]["type"].astype(str))
    letters = set(rows.settled_type)
    if not letters <= axioms:
        raise SystemExit(f"[45] letters outside §0: {sorted(letters - axioms)}")
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv", dtype=str, keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    hues = A04.load_palette(sorted(letters))
    graded = json.loads(MANIFEST_26.read_text(encoding="utf-8"))["graded_rows"]
    if set(graded) != ids:
        raise SystemExit("[45] `26`'s manifest grades a different set: "
                         f"{sorted(set(graded) ^ ids)[:4]}")

    banc = pd.read_csv(TABLE_BANC, dtype=str, keep_default_na=False)
    added = banc[banc.mapper_status == "verified_added"]
    cur = pd.read_csv(ADDITIONS, dtype=str, keep_default_na=False)
    if len(added) != 1 or len(cur) != 1:
        raise SystemExit(f"[45] the addition is {len(added)} published row(s) read from "
                         f"{len(cur)} curated row(s) — this page draws exactly one neuron")
    arow, crow = added.iloc[0], cur.iloc[0]
    if arow.bodyId != crow.target_bodyId:
        raise SystemExit(f"[45] `35` publishes {arow.bodyId} while the curated addition names "
                         f"{crow.target_bodyId}")
    if arow.settled_type != crow.claimed_fafb_type:
        raise SystemExit(f"[45] the published row settles {arow.settled_type} but the curation "
                         f"promised {crow.claimed_fafb_type}")
    if arow.type != crow.banc_type:
        raise SystemExit(f"[45] the published row calls it {arow.type}, the curation "
                         f"{crow.banc_type}")
    if arow.fafb_mapped_type or arow.match_annotation:
        raise SystemExit("[45] the added row carries a mapper value — §9's point is that no pool "
                         "ever adopted it")
    if arow.settled_type not in axioms:
        raise SystemExit(f"[45] the addition settles {arow.settled_type}, outside §0")
    # The GRADE is `33`'s and `34`'s, read from their own bytes rather than restated here: the
    # caption that prints `adopt ready` has to be able to say which instrument said so.
    ev = json.loads(EVIDENCE_33.read_text(encoding="utf-8"))
    packman = json.loads(PACK_34.read_text(encoding="utf-8"))
    if ev["adopt"] != packman["adopt"]:
        raise SystemExit(f"[45] `33` grades the addition {ev['adopt']!r} and `34`'s pack says "
                         f"{packman['adopt']!r} — the page may not pick one")
    win = ev["instruments"]["tmvev_window"]
    if win["strong"].get("yes"):
        raise SystemExit("[45] `33` now reports a STRONG window cell — the record's reading that "
                         "the window is never strong for this neuron has to be re-written first")

    per_vol = {}
    for col, want in (("MCNS", ids), ("BANC", {arow.bodyId})):
        idx = pd.read_parquet(be.NEURON_INDEXES / INDEX_DIRS[col] / "neuron_index.parquet",
                              columns=["bodyId", "type"])
        idx["bodyId"] = idx["bodyId"].astype(str)
        k = idx.set_index("bodyId")
        absent = sorted(b for b in want if b not in k.index)
        if absent:
            raise SystemExit(f"[45] {absent[:3]} are not in the {INDEX_DIRS[col]} index")
        per_vol[col] = k
    print(f"[45] {len(rows)} route_added neurons over {sorted(letters, key=lambda t: rank[t])} "
          f"(grades {dict(Counter(graded[b]['adopt'] for b in ids))}); addition {arow.bodyId} "
          f"{crow.banc_type} -> {arow.settled_type} (adopt {ev['adopt']}, window "
          f"{win['strong']} in all {sum(win['calls'].values())} calls)")
    return {"rows": rows, "letters": sorted(letters, key=lambda t: rank[t]), "hues": hues,
            "rank": rank, "graded": graded, "addition": (arow, crow), "index": per_vol,
            "axiom_types": len(axioms),
            "evidence": {"adopt": ev["adopt"], "adopt_reason": ev["adopt_reason"],
                         "window_calls": win["calls"], "window_strong": win["strong"],
                         "best_rank_union": win["best_rank_union"],
                         "backward_unanimous": ev["instruments"]["tmvev_backward"]["unanimous"],
                         "connectivity_rank": ev["instruments"]["connectivity"]["claimed_type_rank"],
                         "pack_limits": packman["limits"]}}


def scene_for(col: str, layers: list, labels: list, hues: list, out_dir: Path,
              granularity: str, tag: str, stamp: str, skip_render: bool) -> tuple:
    """`22`'s scene pass for one column: VisualizeSkeleton, then the individuals export."""
    be.use_drocat()
    out_dir.mkdir(parents=True, exist_ok=True)
    if skip_render:
        # A reused scene is identified by the tag its OWN render wrote, not by how many profiles it
        # exported. Measured 2026-10-10: `double-claim-by-letter` and `smp227-by-letter` both export
        # 2 profiles, so the count picked the newest of the two — the s-CPDN3 scene — and the compose
        # died in `match_png` on labels that scene never drew. The alpha is gated rather than
        # filtered because pixels carry the alpha they were drawn with: composing a 0.5 scene under a
        # 0.8 caption is the same defect as a compose-only re-run flipping a grade without earning it.
        hits = []
        for sc in sorted(out_dir.glob("plot-3d_*")):
            rp = sc / "render_params.json"
            if not rp.is_file():
                continue
            d = json.loads(rp.read_text(encoding="utf-8"))
            if (d.get("tag"), d.get("column"), d.get("granularity")) != (tag, col, granularity):
                continue
            if len(list((sc / "individual_profiles").glob("front_*.png"))) != len(labels):
                continue
            if d.get("neuron_alpha") != NEURON_ALPHA:
                raise SystemExit(
                    f"[45] {sc.name} was rendered at neuron alpha {d.get('neuron_alpha')} but this "
                    f"script declares {NEURON_ALPHA} — drop --skip-render and re-render, or the page "
                    "would state an alpha its pixels do not carry")
            hits.append(sc)
        if not hits:
            raise SystemExit(f"[45] --skip-render but no {col} scene tagged {tag!r} at granularity "
                             f"{granularity!r} with {len(labels)} profiles exists under {out_dir}")
        scene = hits[-1]
        return scene, None, sorted((scene / "individual_profiles").glob("front_*.png"))
    before = {p.name for p in out_dir.glob("plot-3d_*")}
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html

    hexv = A04.BRAIN_MESH_HEX[col].lstrip("#")
    vs = VisualizeSkeleton(
        dataset=DATASETS[col], token="", output_dir=str(out_dir),
        neuron_layers=[[int(b) for b in g] for g in layers],
        custom_layer_names=labels, neuron_colors=hues,
        legend_mode="layer", skip_synapse=True, neuron_alpha=NEURON_ALPHA,
        skeleton_mode="tube", synapse_mode="cone", brain_mesh="native",
        brain_mesh_color=(int(hexv[0:2], 16), int(hexv[2:4], 16), int(hexv[4:6], 16),
                          A04.mesh_alpha(col)),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=SCALE)
    started = time.time()
    vs.plot_neurons()
    fresh = sorted({p.name for p in out_dir.glob("plot-3d_*")} - before)
    if not fresh:
        raise SystemExit(f"[45] {tag}: plot_neurons() wrote no new scene folder in {out_dir}")
    scene = out_dir / fresh[-1]
    pages = sorted(scene.glob("*.html"))
    if not pages:
        raise SystemExit(f"[45] {tag}: {scene.name} holds no page HTML")
    w, h = (int(v) for v in VIEWPORT.lower().split("x"))
    export_individuals_from_html(str(pages[0]),
                                 output_dir=str(scene / "individual_profiles"),
                                 granularity=granularity, views=["front"], scale=SCALE,
                                 width=w, height=h, auto_crop=True, background_color=None,
                                 verbose=True)
    pngs = sorted((scene / "individual_profiles").glob("front_*.png"))
    if len(pngs) != len(labels):
        raise SystemExit(f"[45] {tag}: {len(pngs)} profiles for {len(labels)} layers — a skeleton "
                         "fetch failed silently; do not cite the scene")
    secs = round(time.time() - started, 1)
    (scene / "render_params.json").write_text(json.dumps(
        {"column": col, "tag": tag, "layers": len(labels), "granularity": granularity,
         "dataset": DATASETS[col], "neuron_alpha": NEURON_ALPHA, "viewport": VIEWPORT,
         "scale": SCALE, "seconds": secs, "drocat_rendered_at": time.strftime("%F %T")},
        indent=2) + "\n", encoding="utf-8")
    print(f"[45] {tag}: {scene.name} | {len(pngs)} profiles | {secs} s")
    return scene, pages[0], pngs


def match_png(pngs: list, label: str) -> Path:
    """The exporter names each profile from its layer label; match on its word tokens (`22`)."""
    toks = [t for t in re.split(r"\W+", label) if t]
    hits = [p for p in pngs if all(t in p.name for t in toks)]
    if len(hits) != 1:
        raise SystemExit(f"[45] {label!r} matched {len(hits)} profiles "
                         f"({[h.name for h in hits][:3]}) — a cell that cannot be attributed "
                         "cannot be captioned")
    return hits[0]


def build_addition_page(items, out_pptx, *, title, note, prs, slide_start, save=True,
                        px_per_mm=8):
    """One neuron, framed twice: whole brain (WHERE it sits) above content crop (WHAT it is).

    `22` has no builder for a population of one — its portrait page assumes a grid of many neurons
    and its aggregate page assumes FAFB-type rows with a count each. Two STACKED rows at the full
    text width is the shape this page needs: the frames are ~3:1 wide, so side by side they are two
    short strips and the page is mostly air (measured on the first compose: 88 mm slots gave 29 mm
    pictures centred in a 255 mm band). Each row is a heading, the picture at its own aspect, and a
    detail line, and the page ENDS where the last caption does — filling the band is not a property
    to preserve (`22`'s own lesson, recorded for its panel page). Every constant comes from `22`/`05`
    so this page cannot drift from the pages above it.
    """
    from PIL import Image, ImageDraw
    from pptx.dml.color import RGBColor
    from pptx.util import Mm, Pt

    usable_w = A22.PAGE_W_MM - 2 * A22.MARGIN_X_MM
    label_w = A22.LABEL_MM_GLOBAL
    pic_w = usable_w - label_w - 2.0
    head_h, cap_h, row_gap = 6.0, A22.CAPTION_MM, 6.0
    usable_h = A22.PAGE_H_MM - A22.TOP_BAND_MM - A22.BOTTOM_MM
    fit = A22.header_fits(usable_w, A22.TOP_BAND_MM - 4, title, note)
    if not fit["fits"]:
        raise SystemExit(f"[45] the addition page's header needs {fit['need_mm']} mm of the "
                         f"{fit['box_mm']} mm band ({fit['title_lines']} title + "
                         f"{fit['note_lines']} note lines) — shorten the note")
    heights = []
    for it in items:
        with Image.open(it["path"]) as im:
            heights.append(pic_w * im.height / im.width)
    need = sum(head_h + h + cap_h for h in heights) + row_gap * (len(items) - 1)
    if need > usable_h:
        # Shrink the PICTURES, never the captions: two frames of one neuron must both stay legible,
        # and a page that cannot hold them at all is the refusal's job, not a silent overflow.
        scale = (usable_h - (head_h + cap_h) * len(items) - row_gap * (len(items) - 1)) \
            / sum(heights)
        if scale <= 0:
            raise SystemExit(f"[45] the addition page's headings and captions alone need "
                             f"{(head_h + cap_h) * len(items):.0f} mm of the {usable_h:.0f} mm band")
        heights = [h * scale for h in heights]
        need = sum(head_h + h + cap_h for h in heights) + row_gap * (len(items) - 1)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    head = slide.shapes.add_textbox(Mm(A22.MARGIN_X_MM), Mm(3), Mm(usable_w),
                                    Mm(A22.TOP_BAND_MM - 4)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(A22.HEADER_TITLE_PT)
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(A22.HEADER_NOTE_PT)
    preview = Image.new("RGB", (int(A22.PAGE_W_MM * px_per_mm), int(A22.PAGE_H_MM * px_per_mm)),
                        "white")
    draw = ImageDraw.Draw(preview)
    draw.text((A22.MARGIN_X_MM * px_per_mm, 4 * px_per_mm), title, fill="black")
    placed, cursor = [], A22.TOP_BAND_MM
    for it, h in zip(items, heights):
        hx = A22.MARGIN_X_MM
        hb = slide.shapes.add_textbox(Mm(hx), Mm(cursor), Mm(label_w + 4), Mm(head_h - 1)).text_frame
        hb.text = it["subject"]
        hb.paragraphs[0].font.size = Pt(SUBJECT_CAPTION_PT)
        hb.paragraphs[0].font.bold = True
        hb.paragraphs[0].font.color.rgb = RGBColor.from_string(it["hue"].lstrip("#").upper())
        draw.text((hx * px_per_mm, cursor * px_per_mm), it["subject"],
                  fill=tuple(int(it["hue"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)))
        top = cursor + head_h
        with Image.open(it["path"]) as im:
            w_px, h_px = im.width, im.height
        w, hh = A05.fit(w_px, h_px, pic_w, h)
        left = A22.MARGIN_X_MM + label_w + (pic_w - w) / 2
        slide.shapes.add_picture(str(it["path"]), Mm(left), Mm(top), width=Mm(w), height=Mm(hh))
        placed.append((round(w, 2), round(hh, 2)))
        with Image.open(it["path"]) as im:
            preview.paste(im.resize((max(1, int(w * px_per_mm)), max(1, int(hh * px_per_mm)))),
                          (int(left * px_per_mm), int(top * px_per_mm)))
        cap = slide.shapes.add_textbox(Mm(A22.MARGIN_X_MM), Mm(top + hh + 0.5), Mm(usable_w),
                                       Mm(cap_h)).text_frame
        cap.text = it["detail"]
        cap.paragraphs[0].font.size = Pt(DETAIL_CAPTION_PT)
        draw.text((A22.MARGIN_X_MM * px_per_mm, (top + hh + 1) * px_per_mm), it["detail"],
                  fill=(90, 90, 90))
        cursor = top + hh + cap_h + row_gap
    bottom = cursor - row_gap
    if bottom > A22.PAGE_H_MM - A22.BOTTOM_MM:
        raise SystemExit(f"[45] the addition page overflows: its last caption ends at "
                         f"{bottom:.1f} mm against the {A22.PAGE_H_MM - A22.BOTTOM_MM:.1f} mm band")
    target = A05.preview_file(out_pptx, slide_start)
    preview.save(target)
    if save:
        prs.save(str(out_pptx))
    return {"kind": "the verified addition, framed twice", "slides": 1,
            "picture_w_mm": round(pic_w, 2), "placed_mm": placed,
            "content_bottom_mm": round(bottom, 1),
            "previews": [A05.display_path(target)]}


A47 = load_mod("dc47", "47_5thslnv_lnd6_double_claim_network.py")

def read_double_claim() -> dict:
    """The `47` population, read through `47` itself — one derivation, two deliverables.

    The deck page and the network must not be two readings of the same double claim, so this
    calls `47.read_rows()`, which gates the four ids across `15`'s pair table, `16`'s roster,
    `26`'s table and `03`'s curated assignment before returning anything.
    """
    rows, table, claimed = A47.read_rows()
    letters = list(A47.LETTERS)
    hues = A04.load_palette(letters)
    # deck-scoped double-claim override (04.TYPE_HUE_OVERRIDE): 5th-LNv's palette peach reads as the
    # same ink as LNd_CRY+_ITP+'s orange on the MCNS pages; the override separates them.
    hues = {l: A04.TYPE_HUE_OVERRIDE.get(l, hues[l]) for l in letters}
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv", dtype=str,
                        keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    letters.sort(key=lambda x: rank[x])
    groups = {l: sorted((r["bodyId"] for r in rows if r["claimed"] == l), key=int) for l in letters}
    other = {r["bodyId"]: r["unclaimed"] for r in rows}
    claimed_of = {r["bodyId"]: r["claimed"] for r in rows}
    inst = {r["bodyId"]: r["instance"] for r in rows}
    print(f"[45] double claim {A47.SUBJECT}: {len(rows)} neurons, each named by both "
          f"{letters}; claims { {k: len(v) for k, v in groups.items()} }")
    return {"subject": A47.SUBJECT, "rows": rows, "letters": letters, "hues": hues,
            "groups": groups, "other": other, "claimed_of": claimed_of, "inst": inst}


A41 = A47.A41          # the ONE loaded `41` module — the same gated read the network ran through
A16 = load_mod("p16", "16_native_and_mapper_tables.py")


def read_smp227() -> dict:
    """The `41` population, read through `41` itself — one derivation, two deliverables.

    `41.read_rows()` gates the curated edge list against `26`'s `settled_type`, the §0 axiom and the
    weight rule before it returns anything, so the deck cannot show a neuron the network omits or
    wire one to a letter the published table does not settle.

    What this reader adds is the part a settled letter hides (§9): FOUR of the six neurons are
    named by more than one FAFB type — `42274`/`94735`/`124307` by `s-CPDN3C` AND `s-CPDN3D`, and
    `105297` by three letters — and each settles on a curator's `custom_annotation`, not on the
    first token of its cell. A caption that printed only the settled letter would report one name
    where the mapper named two, so the other names go in the caption, as `47` puts them on its
    faint edges. `105297` is additionally `pooled`, not `claimed`: five of the six are claims.
    """
    got = A41.read_rows(EDGELIST_41)
    rows, settle = got["rows"], got["settle"]
    letters = sorted(set(settle.values()))
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv", dtype=str,
                        keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    missing = [l for l in letters if l not in rank]
    if missing:
        raise SystemExit(f"[45] {missing} is not in the curated plate row order — the panels would "
                         "have no order to be drawn in")
    letters.sort(key=lambda x: rank[x])
    axioms = A41.fafb_clock_types()
    if not set(letters) <= axioms:
        raise SystemExit(f"[45] letters outside §0: {sorted(set(letters) - axioms)}")
    hues = A04.load_palette(letters)

    named, other, basis, inst, status = {}, {}, {}, {}, {}
    for b, letter in settle.items():
        cell = str(rows.loc[b, "fafb_mapped_type"])
        types = sorted({t.strip() for t in cell.split(";") if t.strip()})
        if letter not in types:
            raise SystemExit(f"[45] {b}: the figure settles it on {letter!r}, which the mapper never "
                             f"named ({types}) — that is a retype, and this population has none")
        rest = [t for t in types if t != letter]
        named[b], other[b] = types, rest
        value, why = A16.settled_type(rows.loc[b, "custom_annotation"], cell)
        if value != letter:
            raise SystemExit(f"[45] {b}: `16.settled_type()` says {value!r} but the table publishes "
                             f"{letter!r} — the rule and the published column disagree")
        basis[b], inst[b], status[b] = why, str(rows.loc[b, "instance"]), str(rows.loc[b, "mapper_status"])
    groups = {l: sorted((b for b, letter in settle.items() if letter == l), key=int) for l in letters}
    if {k: len(v) for k, v in groups.items()} != got["settled_census"]:
        raise SystemExit(f"[45] the panels {groups} do not reproduce the table's settled split "
                         f"{got['settled_census']}")
    census = Counter(status.values())
    print(f"[45] SMP227: {len(settle)} neurons over {letters}; settled split "
          f"{ {k: len(v) for k, v in groups.items()} }; mapper named more than one letter for "
          f"{sum(1 for v in other.values() if v)} of them; mapper_status {dict(census)}")
    if census.get("claimed", 0) + census.get("pooled", 0) != len(settle):
        raise SystemExit(f"[45] SMP227 rows carry a mapper_status this reading cannot name: "
                         f"{dict(census)}")
    return {"subject": got["subject"], "letters": letters, "hues": hues, "groups": groups,
            "settle": settle, "other": other, "basis": basis, "inst": inst, "status": status,
            "claimed_of": settle, "edgelist_sha256": got["edgelist_sha256"],
            "table_sha256": got["table_sha256"], "status_census": dict(census)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--framing", default="full", choices=["full", "content"],
                    help="full = the exporter's whole-brain frame, which is how annot12's portrait "
                         "page is framed; content = 12.content_crop, the arbor alone")
    ap.add_argument("--grid", default="4x4", help="the route_added portrait page's per-band grid")
    ap.add_argument("--blocks", default="route,addition,double,smp227",
                    help="comma list of the expansion blocks to draw: route (male-CNS's 26 "
                         "route_added), addition (BANC's SMP540), double (the 5thsLNv_LNd6 "
                         "double claim), smp227 (the SMP227 validated split). A block whose "
                         "titles are already in the deck is SKIPPED, so a later block can be "
                         "appended without re-drawing an earlier one.")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse this --stamp's own scenes and recompose the pages")
    ap.add_argument("--no-page", action="store_true", help="render only; touch no deck")
    ap.add_argument("--render-only", action="store_true",
                    help="draw the scenes and their cells and stop: the scenes do not depend on "
                         "the deck, and the deck may be open in PowerPoint when this runs. A "
                         "later run with the SAME --stamp and --skip-render composes the pages "
                         "from these pixels, and the manifest still reports the seconds the "
                         "render took (render_params.json lives in the scene folder)")
    ap.add_argument("--out-deck", default=None,
                    help="append to THIS deck file instead of the live one. It exists so a page "
                         "path can be executed rather than merely written: with the live deck "
                         "already carrying a block's pages, the dup gate (correctly) refuses it, "
                         "and the only way to prove the compose still works is to run it against "
                         "a copy. Nothing about the live deck's own bytes is read or written "
                         "when this flag is set.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    blocks = [b.strip() for b in args.blocks.split(",") if b.strip()]
    unknown = sorted(set(blocks) - set(BLOCK_KEYS))
    if unknown:
        raise SystemExit(f"[45] --blocks: unknown {unknown} (any of {list(BLOCK_KEYS)})")
    # resolved: the builders name their previews relative to the deck path and then take
    # `relative_to(be.PROJECT)`, which a relative --out-deck would break.
    deck = Path(args.out_deck).resolve() if args.out_deck else A22.deck_path("annotated")
    old = be.FIGURES / OLD_DECK_NAME
    locks = [p for p in (deck, old) if (p.parent / f"~${p.name}").is_file()]
    data = {}
    if "route" in blocks or "addition" in blocks:
        data["route"] = read_expansion()
    if "double" in blocks:
        data["double"] = read_double_claim()
    if "smp227" in blocks:
        data["smp227"] = read_smp227()

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-validation-expansion-{args.stamp}"
    run_dir = be.PROCESSED / f"{be.PRODUCER}-validation-expansion-{args.stamp}"
    def rel(q):
        # One rule, in `05`: project-relative where a project path exists, absolute otherwise.
        # This script had its own copy keyed on `--out-deck` being passed, and `22`'s builder had a
        # third copy that only ever assumed the project — which is the call that crashed first.
        return A05.display_path(q)

    manifest = {"script": "analysis/45_validation_expansion_pages.py", "stamp": args.stamp,
                "deck": rel(deck), "blocks": blocks,
                "framing": args.framing, "scenes": [], "pages": [], "inputs": {
                    "mcns_table_26": {"path": str(TABLE_MCNS.relative_to(be.PROJECT)),
                                      "sha256": sha256(TABLE_MCNS)},
                    "edgelist_42": {"path": str(EDGELIST_42.relative_to(be.PROJECT)),
                                    "sha256": sha256(EDGELIST_42)},
                    "edgelist_41": {"path": str(EDGELIST_41.relative_to(be.PROJECT)),
                                    "sha256": sha256(EDGELIST_41),
                                    "note": "read through 41.read_rows(), the same gated read the "
                                            "network ran — deck and view are one derivation"},
                    "pack_25": {"path": str(PACK_25.relative_to(be.PROJECT)),
                                "sha256": sha256(PACK_25)},
                    "manifest_26": {"path": str(MANIFEST_26.relative_to(be.PROJECT)),
                                    "sha256": sha256(MANIFEST_26)},
                    "banc_table_35": {"path": str(TABLE_BANC.relative_to(be.PROJECT)),
                                      "sha256": sha256(TABLE_BANC)},
                    "verified_additions": {"path": str(ADDITIONS.relative_to(be.PROJECT)),
                                           "sha256": sha256(ADDITIONS)},
                    "pairs_15": {"path": str(A47.PAIRS_15.relative_to(be.PROJECT)),
                                 "sha256": sha256(A47.PAIRS_15)},
                    "roster_16_mcns": {"path": str(A47.ROSTER_16.relative_to(be.PROJECT)),
                                       "sha256": sha256(A47.ROSTER_16)},
                    "curated_double_claims": {"path": str(A47.CURATED.relative_to(be.PROJECT)),
                                              "sha256": sha256(A47.CURATED)},
                }}
    if args.dry_run:
        print(f"[45] would render blocks {blocks} -> {out_root.relative_to(be.PROJECT)}")
        print(f"[45] would append to {deck.name}: " + ", ".join(BLOCK_SUMMARY[b] for b in blocks))
        print(f"[45] deck present: {deck.is_file()} | old name still filed: {old.is_file()} | "
              f"PowerPoint locks: {[l.name for l in locks] or 'none'}")
        return 0

    if args.render_only:
        args.no_page = True
    if not deck.is_file() and not args.render_only:
        raise SystemExit(f"[45] {deck.name} is not in figures/ — rename it first (`22.deck_path` "
                         "is the single owner of the name), and do not run this against the old "
                         "file: it would leave two live decks")
    if old.exists() and not args.render_only:
        raise SystemExit(f"[45] {old.name} still sits beside {deck.name} — one deck, two names "
                         "(AGENTS §7's two-live-copies trap). git mv it first.")
    if locks and not args.render_only:
        raise SystemExit(f"[45] {', '.join(p.name for p in locks)} is open in PowerPoint — a save "
                         "from that window overwrites whatever this run places (AGENTS §7, the "
                         "lock `22` already records). Close the deck and re-run.")

    from PIL import Image

    dirs = {k: run_dir / k for k in ("portraits", "bytype", "addition", "double_portraits",
                                     "double_bytype", "smp227_portraits", "smp227_bytype")}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    def scene_for_col(col, key, labels, layers, hues, granularity):
        return scene_for(col, layers, labels, hues, out_root / col, granularity, key,
                         args.stamp, args.skip_render)

    built = {}

    # ---- block: route (male-CNS's 26 route_added) ------------------------------------------
    if "route" in blocks:
        r = data["route"]
        rows, letters, hues, rank = r["rows"], r["letters"], r["hues"], r["rank"]
        groups = {k: sorted((x.bodyId for x in rows.itertuples() if x.settled_type == k), key=int)
                  for k in letters}
        sc_agg, page_agg, agg_pngs = scene_for_col(
            "MCNS", "aggregate-by-settled_type", letters, [groups[k] for k in letters],
            [hues[k] for k in letters], "layer")
        order_rows = sorted(rows.itertuples(),
                            key=lambda x: (rank[x.settled_type], int(x.bodyId)))
        p_labels = [f"{x.settled_type} {x.bodyId}" for x in order_rows]
        sc_p, page_p, p_pngs = scene_for_col(
            "MCNS", "per-neuron", p_labels, [[x.bodyId] for x in order_rows],
            [hues[x.settled_type] for x in order_rows], "legend")
        manifest["scenes"] += [
            {"column": "MCNS", "block": "route", "key": "aggregate-by-settled_type",
             "scene": sc_agg.name, "page": (str(page_agg.relative_to(be.PROJECT)) if page_agg else None),
             "layers": len(letters), "profiles": len(agg_pngs)},
            {"column": "MCNS", "block": "route", "key": "per-neuron", "scene": sc_p.name,
             "page": (str(page_p.relative_to(be.PROJECT)) if page_p else None), "layers": len(p_labels),
             "profiles": len(p_pngs)}]
        for k in letters:
            with Image.open(match_png(agg_pngs, k)) as im:
                im.convert("RGB").save(dirs["bytype"] / f"{k}.png")
        crops = {}
        for x in order_rows:
            tgt = dirs["portraits"] / f"px_{x.bodyId}.png"
            with Image.open(match_png(p_pngs, f"{x.settled_type} {x.bodyId}")) as im:
                (A12.content_crop(im) if args.framing == "content" else im.convert("RGB")).save(tgt)
            crops[x.bodyId] = tgt
        built["route"] = {"letters": letters, "groups": groups, "rows": order_rows,
                          "cells": {k: dirs["bytype"] / f"{k}.png" for k in letters},
                          "crops": crops, "hues": hues, "rank": rank, "graded": r["graded"]}

    # ---- block: addition (BANC's verified SMP540) ------------------------------------------
    if "addition" in blocks:
        r = data["route"]
        arow, crow, hues = r["addition"][0], r["addition"][1], r["hues"]
        sc_a, page_a, a_pngs = scene_for_col(
            "BANC", "verified-addition", [f"{arow.settled_type} {arow.bodyId}"], [[arow.bodyId]],
            [hues[arow.settled_type]], "legend")
        manifest["scenes"].append(
            {"column": "BANC", "block": "addition", "key": "verified-addition",
             "scene": sc_a.name, "page": (str(page_a.relative_to(be.PROJECT)) if page_a else None), "layers": 1,
             "profiles": len(a_pngs)})
        with Image.open(a_pngs[0]) as im:
            im.convert("RGB").save(dirs["addition"] / "full.png")
            A12.content_crop(im).save(dirs["addition"] / "crop.png")
        built["addition"] = {"arow": arow, "crow": crow, "hues": hues}

    # ---- block: double (the 5thsLNv_LNd6 two-way claim) ------------------------------------
    if "double" in blocks:
        d = data["double"]
        sc_dagg, page_dagg, dagg = scene_for_col(
            "MCNS", "double-claim-by-letter", d["letters"], [d["groups"][k] for k in d["letters"]],
            [d["hues"][k] for k in d["letters"]], "layer")
        ids = sorted(d["claimed_of"], key=lambda b: (list(d["letters"]).index(d["claimed_of"][b]),
                                                     int(b)))
        dlabels = [f"{d['claimed_of'][b]} {b}" for b in ids]
        sc_dp, page_dp, dpngs = scene_for_col(
            "MCNS", "double-claim-per-neuron", dlabels, [[b] for b in ids],
            [d["hues"][d["claimed_of"][b]] for b in ids], "legend")
        for k in d["letters"]:
            with Image.open(match_png(dagg, k)) as im:
                im.convert("RGB").save(dirs["double_bytype"] / f"{k}.png")
        dcrops = {}
        manifest["scenes"] += [
            {"column": "MCNS", "block": "double", "key": "double-claim-by-letter",
             "scene": sc_dagg.name, "page": (str(page_dagg.relative_to(be.PROJECT)) if page_dagg else None),
             "layers": len(d["letters"]), "profiles": len(dagg)},
            {"column": "MCNS", "block": "double", "key": "double-claim-per-neuron",
             "scene": sc_dp.name, "page": (str(page_dp.relative_to(be.PROJECT)) if page_dp else None),
             "layers": len(ids), "profiles": len(dpngs)}]
        for b in ids:
            tgt = dirs["double_portraits"] / f"px_{b}.png"
            with Image.open(match_png(dpngs, f"{d['claimed_of'][b]} {b}")) as im:
                (A12.content_crop(im) if args.framing == "content" else im.convert("RGB")).save(tgt)
            dcrops[b] = tgt
        built["double"] = {**d, "cells": {k: dirs["double_bytype"] / f"{k}.png"
                                          for k in d["letters"]}, "crops": dcrops, "ids": ids}

    # ---- block: smp227 (the validated SMP227 split, 41's population) ------------------------
    if "smp227" in blocks:
        d = data["smp227"]
        sc_sagg, page_sagg, sagg = scene_for_col(
            "MCNS", "smp227-by-letter", d["letters"], [d["groups"][k] for k in d["letters"]],
            [d["hues"][k] for k in d["letters"]], "layer")
        sids = sorted(d["settle"], key=lambda b: (d["letters"].index(d["settle"][b]), int(b)))
        slabels = [f"{d['settle'][b]} {b}" for b in sids]
        sc_sp, page_sp, spngs = scene_for_col(
            "MCNS", "smp227-per-neuron", slabels, [[b] for b in sids],
            [d["hues"][d["settle"][b]] for b in sids], "legend")
        manifest["scenes"] += [
            {"column": "MCNS", "block": "smp227", "key": "smp227-by-letter",
             "scene": sc_sagg.name,
             "page": (str(page_sagg.relative_to(be.PROJECT)) if page_sagg else None),
             "layers": len(d["letters"]), "profiles": len(sagg)},
            {"column": "MCNS", "block": "smp227", "key": "smp227-per-neuron", "scene": sc_sp.name,
             "page": (str(page_sp.relative_to(be.PROJECT)) if page_sp else None),
             "layers": len(sids), "profiles": len(spngs)}]
        for k in d["letters"]:
            with Image.open(match_png(sagg, k)) as im:
                im.convert("RGB").save(dirs["smp227_bytype"] / f"{k}.png")
        scrops = {}
        for b in sids:
            tgt = dirs["smp227_portraits"] / f"px_{b}.png"
            with Image.open(match_png(spngs, f"{d['settle'][b]} {b}")) as im:
                (A12.content_crop(im) if args.framing == "content" else im.convert("RGB")).save(tgt)
            scrops[b] = tgt
        built["smp227"] = {**d, "cells": {k: dirs["smp227_bytype"] / f"{k}.png"
                                          for k in d["letters"]}, "crops": scrops, "ids": sids}

    if args.no_page:
        rec = be.new_record(f"{be.PRODUCER}-validation-expansion-pages-{args.stamp}"
                            + ("-render-only" if args.render_only else ""))
        prior = be.preserve_prior_manifest(rec, "expansion_pages_manifest.json")
        if prior:
            manifest["same_folder_previous_run"] = prior
        (rec / "expansion_pages_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                            encoding="utf-8")
        be.write_provenance(rec)
        print(f"[45] --no-page: scenes and cells only; record -> {rec.name}")
        return 0

    # ---- the append -----------------------------------------------------------------------
    from pptx import Presentation

    if not deck.is_file():
        raise SystemExit(f"[45] {deck.name} vanished mid-run")
    before = Presentation(str(deck))
    n_before = len(before.slides)
    pics_before = page_pictures(before)
    titles_before = first_lines(before)
    prev_dir = A05.preview_dir(deck)
    previews_before = {p.name: sha256(p) for p in sorted(prev_dir.glob("*.png"))} if \
        prev_dir.is_dir() else {}

    prov = be.provenance()
    # The note line names the act that DREW the pixels, not the act that placed them. On a
    # `--skip-render` recompose those are two different runs on (possibly) two different trees, and
    # "pixels rendered here" would be false — `22` records the same defect as "one grade word on a
    # two-grade figure". The alpha and the palette join it because the deck is multi-alpha now
    # (`22`'s three pages stay at 0.5 by the user's decision), so a reader comparing densities on
    # one deck needs the page itself to say what its pixels were drawn at.
    drawn = []
    for s in manifest["scenes"]:
        rp = out_root / s["column"] / s["scene"] / "render_params.json"
        if rp.is_file():
            drawn.append(json.loads(rp.read_text(encoding="utf-8")))
    alphas = sorted({d.get("neuron_alpha") for d in drawn})
    if len(alphas) != 1:
        raise SystemExit(f"[45] this run's scenes were drawn at {alphas} — a page pair whose "
                         "neurons differ in alpha with nothing on the page saying so reads as a "
                         "difference in the neurons, so one run refuses rather than captioning both")
    alpha = alphas[0]
    stamps = sorted({str(d.get("drocat_rendered_at"))[:10] for d in drawn})
    grade = (f"pixels rendered here at neuron alpha {alpha:g} in the plate's 21-type palette"
             if not args.skip_render else
             f"pixels from the {args.stamp} render ({'/'.join(stamps)}) at neuron alpha "
             f"{alpha:g} in the plate's 21-type palette")
    grade += f" | composed on DROCAT {str(prov['drocat_sha'])[:7]} " \
             f"{'dirty' if prov['drocat_dirty'] else 'clean'}"
    usable_w = A22.PAGE_W_MM - 2 * A22.MARGIN_X_MM

    prs = Presentation(str(deck))
    page = n_before + 1
    grid = parse_grid(args.grid)
    planned = []                      # (block, [(title, note), ...]) for the pre-flight header gate

    if "route" in built:
        b = built["route"]
        r_census = ", ".join("%s %d" % (k, len(b["groups"][k])) for k in b["letters"])
        b["note_agg"] = (f"26 route_added rows of MCNS_validated_245.csv, merged and drawn one "
                         f"panel per settled FAFB letter ({r_census}) | letters gated three ways "
                         f"by 42 | no FAFB flow reaches these ({grade})")
        b["note_port"] = (f"one portrait per neuron, {len(b['letters'])} bands by settled letter "
                          f"in plate order | CB4091 and SMP217 merged, the source name and 26's "
                          f"grade in each caption | {'whole-brain frame' if args.framing == 'full' else 'content crop'} | {grade}")
        planned += [("route", [(TITLES["aggregate"], b["note_agg"]),
                               (TITLES["portraits"], b["note_port"])])]
    if "addition" in built:
        b = built["addition"]
        arow, crow = b["arow"], b["crow"]
        evd = data["route"]["evidence"]
        b["note"] = (f"{arow.bodyId} | BANC {crow.banc_type} | settles {arow.settled_type} "
                     f"(adopt {evd['adopt']}; backward top-1 unanimous, connectivity rank "
                     f"{evd['connectivity_rank']}) | the window is never strong (best rank_union "
                     f"{evd['best_rank_union']:.2f}) | in no pool and no claim (§9) | {grade}")
        planned += [("addition", [(TITLES["addition"], b["note"])])]
    if "double" in built:
        d = built["double"]
        d_census = ", ".join("%s %d" % (k, len(d["groups"][k])) for k in d["letters"])
        d["note_agg"] = (f"the four neurons 15 names for BOTH letters, one panel per letter "
                         f"holding the neurons that letter CLAIMS ({d_census}) | the other "
                         f"letter's edge is drawn faint in 47's view, not here | {grade}")
        d["note_port"] = (f"one portrait per neuron, banded by the letter that claims it | every "
                          f"caption names the OTHER letter the mapper validly claims too (§9: "
                          f"named twice, claimed once) | {'whole-brain frame' if args.framing == 'full' else 'content crop'} | {grade}")
        planned += [("double", [(TITLES["double_agg"], d["note_agg"]),
                                (TITLES["double_portraits"], d["note_port"])])]

    if "smp227" in built:
        d = built["smp227"]
        s_census = ", ".join("%s %d" % (k, len(d["groups"][k])) for k in d["letters"])
        multi = sorted(b for b, v in d["other"].items() if v)
        bases = Counter(d["basis"].values())
        pooled = sorted(b for b, s in d["status"].items() if s != "claimed")
        d["multi"], d["pooled"], d["bases"] = multi, pooled, dict(bases)
        d["note_agg"] = (f"the six neurons SMP227 covers, one panel per letter the table settles "
                         f"them on ({s_census}) | the same split 41's view draws, gated to "
                         f"MCNS_validated_245.csv's settled_type | "
                         f"{d['status_census'].get('claimed')} claimed + "
                         f"{d['status_census'].get('pooled', 0)} pooled (§9: only the claims are "
                         f"the mapping's) | {grade}")
        d["note_port"] = (f"one portrait per neuron, banded by its settled letter | the mapper named "
                          f"more than one letter for {len(multi)} of {len(d['settle'])}, and each "
                          f"settles on {', '.join('%s x%d' % kv for kv in sorted(bases.items()))}, "
                          f"so every caption names the other valid letters too (§9) | "
                          f"{'whole-brain frame' if args.framing == 'full' else 'content crop'} | "
                          f"{grade}")
        planned += [("smp227", [(TITLES["smp227_agg"], d["note_agg"]),
                                (TITLES["smp227_portraits"], d["note_port"])])]

    dup = [t for t, _n in [p for _b, ps in planned for p in ps] if t in titles_before]
    if dup:
        # Only a block whose EVERY page is already present is skipped; a half-present block is a
        # bug and refuses, because appending its second page alone would split the argument.
        raise SystemExit(f"[45] the deck already carries page(s) {dup} — `22` owns the rebuild of "
                         "its own pages and a re-run of this script would append a second copy")
    for title, note in [(t, n) for _b, ps in planned for t, n in ps]:
        f = A22.header_fits(usable_w, A22.TOP_BAND_MM - 5, title, note)
        if not f["fits"]:
            raise SystemExit(f"[45] {title[:44]}… needs {f['need_mm']} mm of the "
                             f"{f['box_mm']} mm band ({f['title_lines']} title + "
                             f"{f['note_lines']} note lines) — shorten the note")

    want_pics = sum(len(p) for p in pics_before)

    if "route" in built:
        b = built["route"]
        n_agg, agg_h, prev_agg = A22.build_bytype_deck(
            b["letters"], b["cells"], {k: len(b["groups"][k]) for k in b["letters"]}, deck,
            title=TITLES["aggregate"], note=b["note_agg"], prs=prs, save=False,
            slide_start=page, column="MCNS")
        manifest["pages"].append({"block": "route", "kind": "merged expansion by settled letter",
                                  "slides": n_agg, "first_slide": page,
                                  "panel_h_mm": round(agg_h, 2),
                                  "rows": [{k: len(b["groups"][k])} for k in b["letters"]],
                                  "previews": prev_agg})
        page += n_agg
        want_pics += len(b["letters"])

        band_defs = []
        for k in b["letters"]:
            members = [x for x in b["rows"] if x.settled_type == k]
            band_defs.append({
                "heading": f"{k} - {len(members)} neurons, settled by 24's window rule "
                           f"(from {'/'.join(sorted({m.type for m in members}))})",
                "hue": b["hues"][k],
                "items": [{"path": b["crops"][m.bodyId], "code": "", "group": k,
                           "branch": m.type, "banc_type": m.instance, "body_id": m.bodyId,
                           "correction": f" [{b['graded'][m.bodyId]['adopt']}]"}
                          for m in members]})
        flat = [it for bd in band_defs for it in bd["items"]]
        n_port, cw, ct, prev_port, cell_box = A22.build_portrait_deck(
            flat, deck, title=TITLES["portraits"], note=b["note_port"], prs=prs, slide_start=page,
            save=False, grid=grid, bands=band_defs,
            short={k: k for k in b["letters"]}, hue={k: b["hues"][k] for k in b["letters"]})
        manifest["pages"].append({"block": "route", "kind": "individual portraits",
                                  "slides": n_port, "first_slide": page,
                                  "grid": f"{cw} x {ct} per band", "cell_mm": list(cell_box),
                                  "portraits": len(flat),
                                  "bands": [{"heading": bd["heading"], "items": len(bd["items"])}
                                            for bd in band_defs], "previews": prev_port})
        page += n_port
        want_pics += len(flat)

    if "addition" in built:
        b = built["addition"]
        arow, crow = b["arow"], b["crow"]
        add = build_addition_page(
            [{"path": dirs["addition"] / "full.png",
              "subject": f"BANC {crow.banc_type} {arow.bodyId}",
              "detail": "whole-brain frame — where the arbor sits",
              "hue": A04.BRAIN_MESH_HEX["BANC"]},
             {"path": dirs["addition"] / "crop.png",
              "subject": f"settles {arow.settled_type} (adopt {data['route']['evidence']['adopt']})",
              "detail": "content crop — what the arbor looks like",
              "hue": b["hues"][arow.settled_type]}],
            deck, title=TITLES["addition"], note=b["note"], prs=prs, slide_start=page, save=False)
        manifest["pages"].append({"block": "addition", **add, "first_slide": page})
        page += add["slides"]
        want_pics += 2

    if "double" in built:
        d = built["double"]
        n_dagg, dh, dprev = A22.build_bytype_deck(
            d["letters"], d["cells"], {k: len(d["groups"][k]) for k in d["letters"]}, deck,
            title=TITLES["double_agg"], note=d["note_agg"], prs=prs, save=False,
            slide_start=page, column="MCNS")
        manifest["pages"].append({"block": "double",
                                  "kind": "the double claim, one panel per claiming letter",
                                  "slides": n_dagg, "first_slide": page, "panel_h_mm": round(dh, 2),
                                  "rows": [{k: len(d["groups"][k])} for k in d["letters"]],
                                  "previews": dprev})
        page += n_dagg
        want_pics += len(d["letters"])

        dbands = [{"heading": f"{k} - claims {len(d['groups'][k])} of the 4 "
                              f"(all 4 are named by both letters)",
                   "hue": d["hues"][k],
                   "items": [{"path": d["crops"][b], "code": "", "group": k,
                              "branch": d["subject"], "banc_type": d["inst"][b], "body_id": b,
                              "correction": f" [also validly: {d['other'][b]}]"}
                             for b in d["groups"][k]]} for k in d["letters"]]
        dflat = [it for bd in dbands for it in bd["items"]]
        dgrid = (max(len(bd["items"]) for bd in dbands), 1)
        n_dport, dcw, dct, dprev2, dcell = A22.build_portrait_deck(
            dflat, deck, title=TITLES["double_portraits"], note=d["note_port"], prs=prs,
            slide_start=page, save=False, grid=dgrid, bands=dbands,
            short={k: k for k in d["letters"]}, hue={k: d["hues"][k] for k in d["letters"]})
        manifest["pages"].append({"block": "double", "kind": "the four double-claimed neurons",
                                  "slides": n_dport, "first_slide": page,
                                  "grid": f"{dcw} x {dct} per band", "cell_mm": list(dcell),
                                  "portraits": len(dflat),
                                  "bands": [{"heading": bd["heading"], "items": len(bd["items"])}
                                            for bd in dbands],
                                  "also_valid_letter_in_caption": True, "previews": dprev2})
        page += n_dport
        want_pics += len(dflat)

    if "smp227" in built:
        d = built["smp227"]
        n_sagg, sh, sprev = A22.build_bytype_deck(
            d["letters"], d["cells"], {k: len(d["groups"][k]) for k in d["letters"]}, deck,
            title=TITLES["smp227_agg"], note=d["note_agg"], prs=prs, save=False,
            slide_start=page, column="MCNS")
        manifest["pages"].append({"block": "smp227",
                                  "kind": "the SMP227 split, one panel per settled letter",
                                  "slides": n_sagg, "first_slide": page, "panel_h_mm": round(sh, 2),
                                  "rows": [{k: len(d["groups"][k])} for k in d["letters"]],
                                  "previews": sprev})
        page += n_sagg
        want_pics += len(d["letters"])

        # The caption carries what a settled letter hides: the other FAFB types that validly named
        # this neuron, and the one neuron that is a pool member rather than a claim.
        def smp227_clause(b):
            bits = []
            if d["other"][b]:
                bits.append("also validly: " + "; ".join(d["other"][b]))
            if d["status"][b] != "claimed":
                bits.append(f"{d['status'][b]}, not a claim")
            return f" [{'; '.join(bits)}]" if bits else ""

        sbands = [{"heading": f"{k} - settles {len(d['groups'][k])} of the {len(d['settle'])} "
                              f"neurons named by {k}"
                              + (f" ({sum(1 for b in d['groups'][k] if d['other'][b])} of them "
                                 "named by more than one letter)"
                                 if any(d["other"][b] for b in d["groups"][k]) else ""),
                   "hue": d["hues"][k],
                   "items": [{"path": d["crops"][b], "code": "", "group": k,
                              "branch": d["subject"], "banc_type": d["inst"][b], "body_id": b,
                              "correction": smp227_clause(b)}
                             for b in d["groups"][k]]} for k in d["letters"]]
        sflat = [it for bd in sbands for it in bd["items"]]
        sgrid = (max(len(bd["items"]) for bd in sbands), 1)
        n_sport, scw, sct, sprev2, scell = A22.build_portrait_deck(
            sflat, deck, title=TITLES["smp227_portraits"], note=d["note_port"], prs=prs,
            slide_start=page, save=False, grid=sgrid, bands=sbands,
            short={k: k for k in d["letters"]}, hue={k: d["hues"][k] for k in d["letters"]})
        manifest["pages"].append({"block": "smp227", "kind": "the six SMP227 neurons",
                                  "slides": n_sport, "first_slide": page,
                                  "grid": f"{scw} x {sct} per band", "cell_mm": list(scell),
                                  "portraits": len(sflat),
                                  "bands": [{"heading": bd["heading"], "items": len(bd["items"])}
                                            for bd in sbands],
                                  "also_valid_letters_in_caption": d["multi"],
                                  "pooled_rows_in_caption": d["pooled"],
                                  "settled_basis_census": d["bases"], "previews": sprev2})
        page += n_sport
        want_pics += len(sflat)

    staged = deck.with_name(deck.stem + ".staged.pptx")
    prs.save(str(staged))
    after = Presentation(str(staged))
    pics_after = page_pictures(after)
    moved = [i + 1 for i in range(n_before) if pics_after[i] != pics_before[i]]
    if moved:
        raise SystemExit(f"[45] the append changed pre-existing page(s) {moved} — this script adds "
                         "pages, it does not redraw `22`'s")
    got_pics = sum(len(p) for p in pics_after)
    if got_pics != want_pics:
        raise SystemExit(f"[45] the deck embeds {got_pics} pictures for {want_pics} — a cell was "
                         "dropped between the crop folder and a page")
    bad = A05.check_geometry(staged)
    if bad:
        raise SystemExit(f"[45] geometry overruns A4: {bad[:3]}")

    # A scratch deck has no prior generation in the deliverable tree to preserve, and archiving a
    # path outside the project would drop a /tmp file into archive/.
    archive = be.archive_superseded(deck) if not args.out_deck else None
    staged.replace(deck)
    live = Presentation(str(deck))
    if len(live.slides) != page - 1:
        raise SystemExit(f"[45] the placed deck has {len(live.slides)} pages, expected {page - 1}")
    if page_pictures(live)[:n_before] != pics_before:
        raise SystemExit("[45] the placed deck's pre-existing pages differ from the ones read "
                         "before the append")
    #: The invariant is "a preview this run did NOT write is byte-identical", not "no preview
    #: changed". Measured 2026-10-10 on the 0.5 → 0.8 rebuild: the deck was reset to `22`'s three
    #: pages and this script re-appended its own seven, so `10.png` was rewritten with the new
    #: pixels and the check that exists to catch an append disturbing a FOREIGN page refused the run
    #: for redrawing its own. It never bit before because every earlier run appended at positions
    #: beyond the old last page, where its previews were new files rather than overwritten ones.
    mine = {f"{n}.png" for n in range(n_before + 1, page)}
    for name, digest in sorted(previews_before.items()):
        if name in mine:
            continue
        now = prev_dir / name
        if not now.is_file() or sha256(now) != digest:
            raise SystemExit(f"[45] the append disturbed page {name}, which this run does not own — "
                             "the previews of pages a reader already cites must not change")
    redrawn = sorted(n for n in mine if n in previews_before and (prev_dir / n).is_file()
                     and sha256(prev_dir / n) != previews_before[n])
    gone = A05.prune_previews(deck, len(live.slides))
    new_previews = sorted(p.name for p in prev_dir.glob("*.png") if p.name not in previews_before)
    manifest["deck_entry"] = {
        "scratch_deck": bool(args.out_deck),
        "path": str(deck) if args.out_deck else str(deck.relative_to(be.PROJECT)), "sha256": sha256(deck),
        "pages_before": n_before, "pages_after": len(live.slides), "pictures": got_pics,
        "appended_titles": first_lines(live)[n_before:],
        "pre_pages_untouched": not moved,
        "replaced_deck": (str(archive.relative_to(be.PROJECT)) if archive else None),
        "previews_this_run_wrote": sorted(mine), "previews_redrawn": redrawn,
        "previews_foreign_unchanged": sorted(set(previews_before) - mine),
        "previews_new": new_previews, "pruned_previews": gone}
    manifest["grade"] = {
        "composed_on": str(prov["drocat_sha"])[:7], "drocat_dirty": bool(prov["drocat_dirty"]),
        "note": "the appended pages are rendered and composed on the tree named here; the pages "
                "already in the deck keep their own render's grade, and their embedded picture "
                "digests are unchanged by this run — the deck is multi-grade and each page's own "
                "note line says which act drew it (AGENTS §7)"}
    manifest["pages_before_digests"] = [
        {"slide": i + 1, "title": titles_before[i],
         "pictures": [dd for dd, _, _ in pics_before[i]]} for i in range(n_before)]
    # A scratch run must not land in a real run's record folder: the first probe did
    # exactly that, because it reused the composed run's --stamp and new_record keyed
    # on it.
    rec = be.new_record(f"{be.PRODUCER}-validation-expansion-pages-{args.stamp}"
                        + ("-scratch-compose" if args.out_deck else ""))
    # `be.new_record` keys on date + topic, so a rebuild of the same stamp on the same day writes
    # into the run whose manifest is already there — the folder must say it was updated.
    prior = be.preserve_prior_manifest(rec, "expansion_pages_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (rec / "expansion_pages_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                        encoding="utf-8")
    be.write_provenance(rec)
    pv = json.loads((rec / "provenance.json").read_text())
    print(f"[45] {deck.name}: {n_before} -> {len(live.slides)} pages, {got_pics} pictures, "
          f"pre-pages {'unchanged' if not moved else 'CHANGED'}")
    print("[45] appended: " + ", ".join(f"{p['block']}/{p['kind']} ({p['slides']} page(s))"
                                        for p in manifest["pages"]))
    print(f"[45] previews new {new_previews}, redrawn {redrawn or []}, "
          f"foreign-unchanged {len(manifest['deck_entry']['previews_foreign_unchanged'])}, "
          f"pruned {gone or []}")
    print(f"[45] record -> {rec.relative_to(be.PROJECT)}  "
          f"drocat {pv['drocat_sha'][:7]} dirty={pv['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
