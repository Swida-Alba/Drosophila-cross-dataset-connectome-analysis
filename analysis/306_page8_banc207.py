#!/usr/bin/env python
"""306: page 8's BANC portrait at its 207 MAPPED clock neurons (the 213 roster minus SMP217).

Question
    Page 8 of `figures/type_mapper-clock_profile_plate_banc03_32types.pptx` grids nine
    population snapshots in three rows: mapper claims, each volume's roster, validated
    populations. The roster row's BANC panel is the 213-neuron native annotation; 6 of
    those neurons (`type == SMP217`, mapper_status `not_mapped`) carry no mapper evidence.
    What does that row's BANC panel look like on the **207 mapped** neurons only, and what
    do the row's label and counts become?

How
    Membership is `data/clock_native_and_mapper/BANC_native_and_mapper.csv` minus every
    `type == SMP217` row (asserted: 6 rows, all `not_mapped`; 207 remain, 42 native
    labels, and the remaining tiers are exactly 198 claimed + 7 evidence_reached +
    2 pooled). Row placement is `21.row_type_of` — the same law the 213 panel used — so
    only s-CPDN3A changes (36 -> 30) and every other row keeps its neurons and colour.
    The portrait is `21.render_overlay` at the 213 panel's own settings (tube, native
    BANC mesh 0.03, neuron alpha 0.2, 1600x900 at scale 2, one legend label), cropped
    with page 1's BANC unified crop box read from the 213 record's plate manifest.
    The deck patch replaces the BANC row-2 picture in place and updates the row label
    (`Each volume's roster` -> `Mapped populations`, per the user 2026-11-18), the row
    counts (219 / 242 / 213 -> 219 / 242 / 207), the BANC caption (213 / 43 ->
    207 / 42) and the page note's BANC type count (43 -> 42). Page 8's other eight
    pictures and every other page stay byte-identical.

Inputs
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (16),
    `data/processed/type_mapper-clock_profile_groups.json` (plate row order and §0 types),
    `user_data/clock_plate_row_order.csv`, `user_data/clock_neuron_palette.csv`,
    `data/raw/skeleton_profiles/type_mapper-population-banc213-banc03/BANC/BANC.png`
    (the panel being replaced; its pixels are the "213 version"),
    `records/2026-10-11_type_mapper-banc-213-pages-banc213-banc03/plate_manifest.json`
    (page 1's BANC crop box), and the live deck.

Outputs
    `data/raw/skeleton_profiles/type_mapper-population-banc207-banc03/BANC/`
        (scene, `profiles/`, `render_params.json`, and the cropped `BANC.png`),
    `figures/type_mapper-clock_profile_plate_banc03_32types.pptx` (page 8 patched),
    `figures/type_mapper-clock_profile_plate_banc03_32types/8.png` (preview re-emitted),
    `archive/<date>_page8-banc207/figures/` (the pre-run deck and preview 8),
    `records/<date>_type_mapper-page8-banc207/{record.md, run_manifest.json,
    provenance.json, BANC_207_mapped_rows.csv}`.

Versions
    `banc_v888`; DROCAT sha recorded in `provenance.json`. A `drocat_dirty` run is a
    working figure, not a quotable one (AGENTS.md §5).
"""

import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

DECK_NAME = "type_mapper-clock_profile_plate_banc03_32types.pptx"
GRID_TITLE = "Nine population snapshots: three bases, three volumes, one scale"
TABLE = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
STAMP = "banc207-banc03"
PANEL_213 = (be.RAW / "skeleton_profiles" / "type_mapper-population-banc213-banc03"
             / "BANC" / "BANC.png")
MANIFEST_213 = (be.PROJECT / "records"
                / "2026-10-11_type_mapper-banc-213-pages-banc213-banc03"
                / "plate_manifest.json")
DECK_SHA_BEFORE = "0b11e6fd6cd3fc551dd8c863146344a14dbd675651719050bce1b4c54da3655b"
OUTLINE_GATE_PX = 6


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def blob_digest(shape) -> str:
    return hashlib.sha256(shape.image.blob).hexdigest()


def find_slide(prs, title):
    hits = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            lines = shape.text_frame.text.strip().splitlines()
            if lines and lines[0].strip() == title:
                hits.append(slide)
                break
    if len(hits) != 1:
        raise SystemExit(f"[306] {len(hits)} pages carry {title!r}")
    return hits[0]


def find_text(slide, text):
    hits = [s for s in slide.shapes if s.has_text_frame
            and any(p.text == text for p in s.text_frame.paragraphs)]
    if len(hits) != 1:
        raise SystemExit(f"[306] {len(hits)} text shapes carry a paragraph {text!r}")
    return hits[0]


def find_containing(slide, needle):
    hits = [s for s in slide.shapes if s.has_text_frame and needle in s.text_frame.text]
    if len(hits) != 1:
        raise SystemExit(f"[306] {len(hits)} text shapes contain {needle!r}")
    return hits[0]


def set_para(shape, old, new):
    hits = [p for p in shape.text_frame.paragraphs if p.text == old]
    if len(hits) != 1:
        raise SystemExit(f"[306] {len(hits)} paragraphs read {old!r} in {shape.text_frame.text!r}")
    para = hits[0]
    if not para.runs:
        raise SystemExit(f"[306] {old!r} has no run to carry its font")
    para.runs[0].text = new
    for run in para.runs[1:]:
        run.text = ""


def replace_in_para(shape, old, new):
    hits = 0
    for para in shape.text_frame.paragraphs:
        for run in para.runs:
            if old in run.text:
                run.text = run.text.replace(old, new)
                hits += 1
    if hits != 1:
        raise SystemExit(f"[306] {hits} runs carry {old!r} in {shape.text_frame.text!r}")


def membership():
    import pandas as pd

    frame = pd.read_csv(be.PROJECT / TABLE, dtype=str, keep_default_na=False)
    if len(frame) != 213 or frame.bodyId.nunique() != 213:
        raise SystemExit(f"[306] {TABLE}: {len(frame)} rows / {frame.bodyId.nunique()} ids, "
                         "want the 213-row roster")
    smp = frame[frame["type"] == "SMP217"]
    if len(smp) != 6 or set(smp.mapper_status) != {"not_mapped"}:
        raise SystemExit(f"[306] SMP217 is {len(smp)} rows at {sorted(set(smp.mapper_status))}, "
                         "want the six not_mapped neurons")
    mapped = frame[frame["type"] != "SMP217"].copy()
    if len(mapped) != 207 or mapped.bodyId.nunique() != 207:
        raise SystemExit(f"[306] the mapped set is {len(mapped)} rows, want 207")
    census = mapped.mapper_status.value_counts().to_dict()
    if census != {"claimed": 198, "evidence_reached": 7, "pooled": 2}:
        raise SystemExit(f"[306] mapped tiers {census}, want 198 claimed + 7 evidence_reached "
                         "+ 2 pooled")
    if mapped["type"].nunique() != 42:
        raise SystemExit(f"[306] mapped native types {mapped['type'].nunique()}, want 42")
    return frame, mapped


def per_type_of(mapped, groups, p21):
    per_type, rows = {}, []
    for r in mapped.to_dict("records"):
        row = p21.row_type_of(r)
        if row not in groups:
            raise SystemExit(f"[306] {r['bodyId']}: {row!r} is not one of §0's 21 types")
        per_type.setdefault(row, []).append(r["bodyId"])
        rows.append({"bodyId": r["bodyId"], "native_type": r["type"],
                     "mapper_status": r["mapper_status"], "fafb_row": row,
                     "custom_annotation": r["custom_annotation"],
                     "fafb_mapped_type": r["fafb_mapped_type"]})
    for bucket in per_type.values():
        bucket.sort(key=int)
    if len(per_type) != 21 or len(per_type.get("s-CPDN3A", [])) != 30:
        raise SystemExit(f"[306] per-row split is {len(per_type)} rows, s-CPDN3A "
                         f"{len(per_type.get('s-CPDN3A', []))} — want 21 / 30")
    return per_type, rows


def pdf_preview(deck: Path, page_no: int, target: Path):
    """The deck's preview style: LibreOffice -> PDF -> pdftoppm at 150 dpi, one page.

    The folder's previews are 150-dpi rasterizations of the real page (1241x1754 at A4),
    not the PIL canvas `28.preview_slide` draws — measured on preview 7 and the
    pre-run preview 8, both 149.987 dpi. A page-8 PIL canvas would be the only
    off-style preview in the folder, and a canvas cannot show a clipped note.
    """
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        # An isolated profile: a running/default-profile soffice exits 0 without writing,
        # measured here on the first attempt (the same command in a shell had just worked).
        run = subprocess.run(["soffice", "--headless",
                              f"-env:UserInstallation=file://{out / 'lo-profile'}",
                              "--convert-to", "pdf", "--outdir", str(out), str(deck)],
                             capture_output=True, text=True)
        pdf = out / f"{deck.stem}.pdf"
        if run.returncode != 0 or not pdf.is_file():
            raise SystemExit(f"[306] soffice wrote no PDF for {deck.name} (rc {run.returncode}): "
                             f"{run.stderr[-300:]}")
        subprocess.run(["pdftoppm", "-r", "150", "-png", "-f", str(page_no), "-l", str(page_no),
                        str(pdf), str(out / "slide")], check=True)
        produced = sorted(out.glob("slide*.png"))
        if len(produced) != 1:
            raise SystemExit(f"[306] pdftoppm wrote {len(produced)} pages, want page {page_no}")
        with Image.open(produced[0]) as im:
            got = list(im.size)
            dpi = im.info.get("dpi")
        if got != [1241, 1754] or not dpi or abs(dpi[0] - 150) > 1:
            raise SystemExit(f"[306] preview is {got} at {dpi} dpi, not the folder's "
                             "1241x1754 at 150 dpi")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(produced[0], target)


def crop_box():
    plate = json.loads(MANIFEST_213.read_text(encoding="utf-8"))
    bounds = plate["columns"]["BANC"]["unified_crop_bounds"]
    want = plate["columns"]["BANC"]["shared_crop_box"]
    return tuple(bounds), tuple(want)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="membership and crop-box gates only")
    ap.add_argument("--force-render", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    be.use_drocat()

    p04 = _load("p306_04", "04_export_clock_profiles.py")
    p05 = _load("p306_05", "05_profile_plate_pptx.py")
    p07 = _load("p306_07", "07_clock_population_panels.py")
    p21 = _load("p306_21", "21_banc_full_clock_pages.py")

    deck = be.FIGURES / DECK_NAME
    if sha(deck) != DECK_SHA_BEFORE:
        raise SystemExit(f"[306] {deck.name} is {sha(deck)[:12]}…, not the pre-run "
                         f"{DECK_SHA_BEFORE[:12]}… — the deck changed under this script")
    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    frame, mapped = membership()
    per_type, rows_out = per_type_of(mapped, groups, p21)
    rows = p21.plate_order(set(per_type))
    bounds, want_box = crop_box()
    row_min, row_max, col_min, col_max = bounds
    margin = p05.CROP_MARGIN
    view = 1600 * 2, 900 * 2
    box = (max(col_min - margin, 0), max(row_min - margin, 0),
           min(col_max + margin, view[0]), min(row_max + margin, view[1]))
    if box != want_box:
        raise SystemExit(f"[306] crop box {box} != the 213 manifest's {want_box}")
    with Image.open(PANEL_213) as old:
        old_size = list(old.size)
    print(f"[306] BANC mapped {len(mapped)} neurons, 42 native labels; per row: "
          + ", ".join(f"{t} {len(per_type[t])}" for t in rows))
    print(f"[306] crop {box} -> {box[2]-box[0]}x{box[3]-box[1]} (213 panel {old_size})")
    if (box[2] - box[0], box[3] - box[1]) != tuple(old_size):
        raise SystemExit(f"[306] the crop is {box[2]-box[0]}x{box[3]-box[1]}, not the 213 "
                         f"panel's {old_size}")
    if args.dry_run:
        print("[306] --dry-run: membership and crop-box gates passed, nothing written")
        return 0

    pop_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-population-{STAMP}"
    render_args = argparse.Namespace(stamp=STAMP, overlay_alpha=0.2, neuron_alpha=0.6,
                                     viewport="1600x900", export_scale=2,
                                     force_render=args.force_render,
                                     skip_render=args.skip_render)
    whole, secs, drew = p21.render_overlay(
        per_type, rows, pop_root, render_args, column="BANC",
        basis=("BANC's 207 MAPPED clock neurons: 16's 213-neuron roster minus the six "
               "not_mapped SMP217"), tag="[306]")
    with Image.open(whole) as im:
        if list(im.size) != list(view):
            raise SystemExit(f"[306] the profile is {im.size}, expected {list(view)}")
    panel = pop_root / "BANC" / "BANC.png"
    with Image.open(whole) as im:
        im.convert("RGB").crop(box).save(panel)
    with Image.open(panel) as im:
        if list(im.size) != old_size:
            raise SystemExit(f"[306] the cropped panel is {im.size}, not {old_size}")
    clip = p05.check_clipped([panel], threshold=p04.content_threshold("BANC"))
    if clip:
        raise SystemExit(f"[306] the 207 panel is clipped by its own crop box: {clip}")
    with Image.open(panel) as new_im, Image.open(PANEL_213) as old_im:
        bn, bo = p07.outline_bbox(new_im.convert("RGB")), p07.outline_bbox(old_im.convert("RGB"))
    outline = [abs(a - b) for a, b in zip(bn, bo)] if bn and bo else [999, 999, 999, 999]
    print(f"[306] panel {panel.relative_to(be.PROJECT)}: {old_size[0]}x{old_size[1]}, "
          f"outline delta vs the 213 panel {outline} px, clip 0, render {secs}s "
          f"({'drawn' if drew else 'reused'})")
    if max(outline) > OUTLINE_GATE_PX:
        print(f"[306] WARNING: the drawn content sits {max(outline)} px from the 213 panel's "
              "content; the crop box is unchanged, so the framing is the same — reported, "
              "not refused")

    # --- archive the pre-run deck and preview, then patch -----------------------------
    preview = be.FIGURES / deck.stem / "8.png"
    archive = be.ARCHIVE / "2026-11-18_page8-banc207" / "figures"
    (archive / deck.stem).mkdir(parents=True, exist_ok=True)
    shutil.copy2(deck, archive / deck.name)
    if sha(archive / deck.name) != DECK_SHA_BEFORE:
        raise SystemExit("[306] the archived deck copy is not the pre-run bytes")
    if preview.is_file():
        shutil.copy2(preview, archive / deck.stem / preview.name)
    print(f"[306] archived the pre-run deck (and preview 8) -> "
          f"{archive.relative_to(be.PROJECT)}")

    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation(str(deck))
    before = {i + 1: [blob_digest(x) for x in s.shapes if x.shape_type == 13]
              for i, s in enumerate(prs.slides)}
    slide = find_slide(prs, GRID_TITLE)
    page_no = [s.part.partname for s in prs.slides].index(slide.part.partname) + 1
    if page_no != 8:
        raise SystemExit(f"[306] the grid page sits at {page_no}, not 8")
    pics = [s for s in slide.shapes if s.shape_type == 13]
    if len(pics) != 9:
        raise SystemExit(f"[306] page 8 holds {len(pics)} pictures, expected 9")
    old_digest = sha(PANEL_213)
    old_hits = [p for p in pics if blob_digest(p) == old_digest]
    if len(old_hits) != 1:
        raise SystemExit(f"[306] {len(old_hits)} page-8 pictures embed the 213 BANC panel")
    old_pic = old_hits[0]
    new_pic = slide.shapes.add_picture(str(panel), Emu(old_pic.left), Emu(old_pic.top),
                                       Emu(old_pic.width), Emu(old_pic.height))
    old_pic._element.addnext(new_pic._element)
    old_pic._element.getparent().remove(old_pic._element)

    label = find_text(slide, "Each volume's roster")
    set_para(label, "Each volume's roster", "Mapped populations")
    set_para(label, "219 / 242 / 213", "219 / 242 / 207")
    caption = find_text(slide, "213 neurons / 43 native types")
    set_para(caption, "213 neurons / 43 native types", "207 neurons / 42 native types")
    note = find_containing(slide, "BANC 43")
    replace_in_para(note, "BANC 43", "BANC 42")

    prs.save(str(deck))
    after_prs = Presentation(str(deck))
    after = {i + 1: [blob_digest(x) for x in s.shapes if x.shape_type == 13]
             for i, s in enumerate(after_prs.slides)}
    if len(after_prs.slides) != len(before):
        raise SystemExit(f"[306] the deck is {len(after_prs.slides)} pages, was {len(before)}")
    for p in before:
        if p == page_no:
            continue
        if before[p] != after[p]:
            raise SystemExit(f"[306] page {p} changed; only page 8 may change")
    want_page = list(before[page_no])
    want_page[want_page.index(old_digest)] = sha(panel)
    if sorted(after[page_no]) != sorted(want_page):
        raise SystemExit("[306] page 8's pictures are not the eight unchanged plus the 207 panel")
    slide8 = after_prs.slides[page_no - 1]
    texts = {sh.text_frame.text for sh in slide8.shapes if sh.has_text_frame}
    for want in ("Mapped populations\n219 / 242 / 207", "207 neurons / 42 native types"):
        if want not in texts:
            raise SystemExit(f"[306] page 8 does not read {want!r}")
    if not any("BANC 42" in t and "FAFB 21" in t for t in texts):
        raise SystemExit("[306] the page note does not carry 'BANC 42'")
    overflow = p05.check_geometry(deck)
    pre_overflow = p05.check_geometry(archive / deck.name)
    added = sorted(set(overflow) - set(pre_overflow))
    if added:
        raise SystemExit(f"[306] the patch added overflowing shape(s): {added[:4]}")
    print(f"[306] overflow: pre-run {pre_overflow}, after {overflow} — no shape added")

    pdf_preview(deck, page_no, preview)
    with Image.open(preview) as im:
        preview_px = list(im.size)
    print(f"[306] deck {len(after_prs.slides)} pages; page 8 nine pictures, one replaced; "
          f"preview {preview.relative_to(be.PROJECT)} {preview_px[0]}x{preview_px[1]}")

    # --- record -----------------------------------------------------------------------
    record = be.new_record(f"{be.PRODUCER}-page8-banc207")
    with (record / "BANC_207_mapped_rows.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["bodyId", "native_type", "mapper_status",
                                                "fafb_row", "custom_annotation",
                                                "fafb_mapped_type"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows_out, key=lambda r: (r["fafb_row"], int(r["bodyId"]))))
    run = {
        "stamp": STAMP, "deck": DECK_NAME, "page": page_no,
        "deck_sha256_before": DECK_SHA_BEFORE, "deck_sha256_after": sha(deck),
        "membership": {"source": TABLE, "rows_in": 213, "dropped": 6,
                       "dropped_type": "SMP217", "kept": 207, "native_types": 42,
                       "tiers": {"claimed": 198, "evidence_reached": 7, "pooled": 2},
                       "per_row": {t: len(per_type[t]) for t in rows}},
        "render": {"panel": str(panel.relative_to(be.PROJECT)), "sha256": sha(panel),
                   "px": old_size, "crop_box": list(box),
                   "crop_box_source": str(MANIFEST_213.relative_to(be.PROJECT)),
                   "settings": {"skeleton_mode": "tube", "brain_mesh": "native",
                                "mesh_alpha_BANC": 0.03, "neuron_alpha": 0.2,
                                "viewport": "1600x900", "export_scale": 2,
                                "legend_name": p07.POP_NAME, "granularity": "legend"},
                   "seconds": secs, "drawn_this_run": drew,
                   "outline_delta_vs_213_px": outline},
        "page8": {"pictures": 9, "replaced_digest": old_digest,
                  "new_digest": sha(panel),
                  "texts": ["Mapped populations", "219 / 242 / 207",
                            "207 neurons / 42 native types", "BANC 42 in the page note"],
                  "other_pages_unchanged": True},
        "preview": {"path": str(preview.relative_to(be.PROJECT)), "sha256": sha(preview),
                    "px": preview_px, "dpi": 150},
        "archive": str(archive.relative_to(be.PROJECT)),
        "overflow": {"pre_run": pre_overflow, "after": overflow, "added": added},
        "provenance": be.provenance(),
    }
    (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    print(f"[306] record -> {record.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())