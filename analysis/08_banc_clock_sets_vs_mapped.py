#!/usr/bin/env python
"""08: BANC's own circadian_neuron class vs the neurons FAFB's clock maps onto it.

Question
    AGENTS.md §0's clock population reaches BANC two ways: BANC annotates 162 neurons
    with its own ``Class == 'circadian_neuron'``, and the type mapper claims 198 BANC
    bodyIds for FAFB's 242 ``circadian_clock`` neurons. How do those two sets differ,
    neuron by neuron, and what does each one look like in the volume?

Inputs
    ``datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet`` (read through the
    DROCAT path, never copied here) for set A, and
    ``data/processed/<producer>-clock_profile_groups.json`` (03's claim set, built with
    DROCAT's ``flow_is_claimed``) for set B. The mapping CSV is read only to attribute
    each claimed neuron to its flow — its pool columns are NOT used as the claim set,
    because they union to 207 (AGENTS.md §9).

Outputs
    ``data/processed/<producer>-banc_clock_sets-<stamp>.json``   the five sets + provenance
    ``records/<date>_<producer>-banc-clock-sets-<stamp>/``
        ``banc_clock_set_membership.csv``  one row per BANC neuron in A∪B: bodyId, its
            BANC type/Class/cell_type/fafb_cell_type/status/proofread/region, in_A,
            in_B, belonged_set, and the FAFB clock type + flow that claimed it
        ``banc_clock_set_summary.csv``     per-type counts across the sets
        ``run_manifest.json`` / ``provenance.json``
    ``data/raw/skeleton_profiles/<producer>-banc-sets-<stamp>/<SET>.png`` five panels,
    and a new LAST page on ``figures/<producer>-clock_profile_plate.pptx``.

Render parameters — the ones the plate settled on (AGENTS.md §7)
    banc_v888, tube mode, ``brain_mesh='native'`` with ``vnc_mesh=False`` and
    ``mesh_roi=[]``, BANC's own outline hue ``rgba(44,160,44,0.02)`` (#2CA02C),
    ``skip_synapse=True``, 1600x900 viewport at scale 2, ``neuron_alpha=0.2`` as in the
    population page. Each set is drawn in ONE hue (its own), because the figure's job is
    the set comparison; the per-neuron types are in the CSV, not in the picture.
    All five panels share ONE crop box — the union of their content extents plus 05's
    CROP_MARGIN — so they are mutually comparable in scale and position.
"""

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

_SPEC04 = importlib.util.spec_from_file_location("render04", be.ANALYSIS / "04_export_clock_profiles.py")
p04 = importlib.util.module_from_spec(_SPEC04); _SPEC04.loader.exec_module(p04)
_SPEC05 = importlib.util.spec_from_file_location("plate05", be.ANALYSIS / "05_profile_plate_pptx.py")
p05 = importlib.util.module_from_spec(_SPEC05); _SPEC05.loader.exec_module(p05)

DATASET = "banc_v888"
# Order reads as an argument: the two definitions, what they say together, then the two
# residues that explain where they disagree.
SETS = ("A_native", "B_mapped", "A_or_B", "A_and_B", "B_only", "A_only")
SET_HUE = {"A_native": "#1F77B4", "B_mapped": "#D62728", "A_or_B": "#393B79",
           "A_and_B": "#2CA02C", "B_only": "#9467BD", "A_only": "#E377C2"}
SET_LABEL = {"A_native": "A — BANC native circadian_neuron",
             "B_mapped": "B — mapped from FAFB circadian_clock",
             "A_or_B": "A ∪ B — union of both",
             "A_and_B": "A ∩ B — both", "B_only": "B − A — mapped only",
             "A_only": "A − B — native only"}

# PIL's built-in bitmap font has no glyphs for — ∩ −, and silently substitutes them
# (measured: "A ∩ B — both" came out "A B∩B both"). The deck's text boxes render
# Unicode fine, so only the preview canvas needs the ASCII form.
ASCII_LABEL = {k: v.replace("—", "-").replace("∩", "&").replace("−", "-")
               for k, v in SET_LABEL.items()}



def load_sets():
    d = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet")
    d["bodyId"] = d.bodyId.astype(str)
    d["pf"] = d.proofread.astype(str).str.upper().str.startswith("TRUE")
    A = set(d.loc[d.Class == "circadian_neuron", "bodyId"])
    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    B = {str(b) for v in groups.values() for b in v["FAFB-to-BANC"]}
    return d, A, B, groups


def claim_map(groups, csv_path):
    """Which FAFB clock type and which flow each claimed BANC neuron came from."""
    by_id = {}
    for tname, v in groups.items():
        for b in v["FAFB-to-BANC"]:
            by_id.setdefault(str(b), []).append(tname)
    flows = {}
    f = Path(csv_path)
    if f.is_file():
        m = pd.read_csv(f, dtype=str, keep_default_na=False)
        for _, x in m.iterrows():
            ids = x.target_body_ids.strip("{}")
            for i in (s.strip() for s in ids.split(",") if s.strip()):
                flows.setdefault(i, []).append(
                    f"{x.source_type}->{x.target_type}[{x.mapping_status}]")
    return by_id, flows


def render_panel(ids, hue, out_dir, neuron_alpha, view, scale):
    """One BANC scene holding `ids`, exported exactly the way 04/07 do it."""
    out_dir.mkdir(parents=True, exist_ok=True)
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html
    name = "clock set"
    kwargs = dict(
        dataset=DATASET, token="", output_dir=str(out_dir),
        neuron_layers=[[int(i) for i in ids]], custom_layer_names=[name],
        neuron_colors=[hue], legend_mode="layer", skip_synapse=True,
        neuron_alpha=neuron_alpha, skeleton_mode="tube", synapse_mode="cone",
        brain_mesh="native", brain_mesh_color=p04.rgba("2CA02C", 0.02),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=scale)
    t0 = time.time()
    VisualizeSkeleton(**kwargs).plot_neurons()
    pages = sorted(out_dir.glob("plot-3d_*/*.html"))
    if not pages:
        raise SystemExit(f"[08] {name}: no page HTML under {out_dir}")
    src = out_dir / "profiles"
    export_individuals_from_html(str(pages[-1]), output_dir=str(src), granularity="legend",
                                 views=["front"], scale=scale, width=view[0],
                                 height=view[1], auto_crop=False, verbose=False)
    wrote = sorted(src.glob("*.png"))
    if len(wrote) != 1:
        raise SystemExit(f"[08] expected one profile PNG, got {[p.name for p in wrote]}")
    with Image.open(wrote[0]) as im:
        if list(im.size) != [view[0] * scale, view[1] * scale]:
            raise SystemExit(f"[08] profile {im.size} != {view[0]*scale}x{view[1]*scale}")
    return wrote[0], round(time.time() - t0, 1)


def draw_preview(panels, sets, path):
    """Render page 3 the way the deck holds it — INCLUDING the captions.

    05's preview canvas deliberately draws only the title line, but here the labels
    carry the set identity and count, so an unlabeled contact sheet cannot be reviewed
    at all.
    """
    from PIL import ImageDraw
    px_per_mm = 8
    canvas = Image.new("RGB", (int(p05.PAGE_W_MM * px_per_mm),
                               int(p05.PAGE_H_MM * px_per_mm)), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((12 * px_per_mm, 4 * px_per_mm),
              "BANC clock: its own annotation vs the FAFB mapping", fill="black")
    n = len(SETS)
    h_mm = min(34.0, (297.0 - 26.0 - 10.0 - (n - 1) * 3.0) / n)
    with Image.open(panels[SETS[0]]) as im:
        w_mm = h_mm * im.width / im.height
    left = (p05.PAGE_W_MM - w_mm) / 2
    top = 26.0
    for name in SETS:
        with Image.open(panels[name]) as im:
            canvas.paste(im.resize((int(w_mm * px_per_mm), int(h_mm * px_per_mm))),
                         (int(left * px_per_mm), int(top * px_per_mm)))
        draw.text(((left + w_mm + 2) * px_per_mm, (top + h_mm / 2 - 4) * px_per_mm),
                  f"{ASCII_LABEL[name]}  ({len(sets[name])} neurons)", fill=(20, 20, 120))
        top += h_mm + 3.0
    canvas.save(path)
    return path.name


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--neuron-alpha", type=float, default=0.2)
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-figures", action="store_true", help="data only, no rendering")
    ap.add_argument("--no-page", action="store_true", help="render panels, skip the deck")
    args = ap.parse_args()

    d, A, B, groups = load_sets()
    sets = {"A_native": A, "B_mapped": B, "A_or_B": A | B,
            "A_and_B": A & B, "B_only": B - A, "A_only": A - B}
    print(f"[08] A={len(A)} B={len(B)} A∪B={len(A|B)} A∩B={len(A&B)} "
          f"B−A={len(B-A)} A−B={len(A-B)}")

    # The newest export, not a pinned stamp: 01 re-stamps on every run and the older
    # generations get archived, so a hardcoded name would silently age out and leave
    # claiming_flows empty (the `if f.is_file()` guard hides it).
    results = be.RAW / "type_mapping" / "FAFB-to-BANC" / "type_mapper_results"
    exports = sorted(results.glob("mapping_flywire_FAFB_v783_banc_v888_*.csv"))
    if not exports:
        raise SystemExit(f"[08] no mapping export in {results} — run 01 first")
    by_id, flows = claim_map(groups, exports[-1])
    print(f"[08] claiming flows from {exports[-1].name}")

    r = d.set_index("bodyId")
    rows = []
    for bid in sorted(A | B):
        rec = r.loc[bid]
        rows.append({
            "bodyId": bid,
            "banc_type": rec.type if pd.notna(rec.type) else "",
            "banc_Class": rec.Class if pd.notna(rec.Class) else "",
            "banc_cell_type": rec.cell_type if pd.notna(rec.cell_type) else "",
            "fafb_cell_type": rec.fafb_cell_type if pd.notna(rec.fafb_cell_type) else "",
            "status": rec.status if pd.notna(rec.status) else "",
            "region": rec.region if pd.notna(rec.region) else "",
            "proofread": bool(rec.pf),
            "in_A_native_circadian": bid in A,
            "in_B_mapped_from_FAFB_clock": bid in B,
            "belonged_set": ("A_and_B" if bid in A and bid in B else
                             "B_only_mapped" if bid in B else "A_only_native"),
            "mapped_from_FAFB_clock_types": ";".join(sorted(set(by_id.get(bid, [])))),
            "claiming_flows": ";".join(sorted(set(flows.get(bid, [])))),
        })
    out = pd.DataFrame(rows)

    record = be.new_record(f"{be.PRODUCER}-banc-clock-sets-{args.stamp}")
    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not args.no_figures and not args.no_page and not deck.is_file():
        # Checked BEFORE the ~12 min of rendering: this script once spent all of it and
        # then died at the deck step because the file had been deleted underneath it.
        raise SystemExit(f"[08] {deck} is missing — restore it (git checkout) or re-run "
                         f"05 → 07 first; not rendering {len(SETS)} panels to fail at the end")

    csv_path = record / "banc_clock_set_membership.csv"
    out.to_csv(csv_path, index=False)
    summary = (out.assign(n=1)
                  .pivot_table(index=["mapped_from_FAFB_clock_types", "banc_type"],
                               columns="belonged_set", values="n", aggfunc="sum",
                               fill_value=0)
                  .reset_index())
    summary.to_csv(record / "banc_clock_set_summary.csv", index=False)
    print(f"[08] {len(out)} rows -> {csv_path.name}; {len(summary)} type rows -> summary")

    manifest = {"stamp": args.stamp, "dataset": DATASET,
                "neuron_alpha": args.neuron_alpha, "viewport": args.viewport,
                "brain_mesh_color": p04.rgba("2CA02C", 0.02),
                "sets": {k: len(v) for k, v in sets.items()},
                "jaccard": round(len(A & B) / len(A | B), 4),
                "proofread_share": {k: round(float(r.loc[[i for i in v if i in r.index], "pf"].mean()), 3)
                                    for k, v in sets.items()},
                "membership_csv": csv_path.name, "panels": {}}

    if args.no_figures:
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        print(f"[08] --no-figures: record -> {record.name}")
        return 0

    view = tuple(int(v) for v in args.viewport.lower().split("x"))
    root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-banc-sets-{args.stamp}"
    raw = {}
    for name in SETS:
        png, secs = render_panel(sorted(sets[name]), SET_HUE[name], root / name,
                                 args.neuron_alpha, view, args.export_scale)
        raw[name] = png
        manifest["panels"][name] = {"n": len(sets[name]), "seconds": secs, "raw": str(png)}
        print(f"[08] {name:9s} n={len(sets[name]):3d} rendered in {secs}s")

    # one shared crop box across all five panels, so scale and position compare
    boxes = [p05.content_bbox(Image.open(p)) for p in raw.values()]
    lo_r = min(b[1] for b in boxes); hi_r = max(b[3] for b in boxes)
    lo_c = min(b[0] for b in boxes); hi_c = max(b[2] for b in boxes)
    m = p05.CROP_MARGIN
    box = (max(lo_c - m, 0), max(lo_r - m, 0),
           min(hi_c + m, view[0] * args.export_scale), min(hi_r + m, view[1] * args.export_scale))
    panels = {}
    for name in SETS:
        p = root / f"{name}.png"
        with Image.open(raw[name]) as im:
            im.convert("RGB").crop(box).save(p)
        panels[name] = p
        manifest["panels"][name]["panel_px"] = list(Image.open(p).size)
        clipped = p05.check_clipped([p])
        manifest["panels"][name]["clipped"] = clipped
        print(f"[08] {name:9s} panel {Image.open(p).size} shared crop {box} "
              f"clip gate {clipped or 'clean'}")
    manifest["shared_crop_box"] = list(box)

    if args.no_page:
        # A labelled contact sheet beside the panels, so the set comparison can be
        # reviewed without touching the deck.
        manifest["preview"] = draw_preview(panels, sets, root / "preview.png").name
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        print(f"[08] --no-page: record -> {record.name}; preview -> {root/'preview.png'}")
        return 0


    from pptx import Presentation
    from pptx.util import Mm, Pt
    title = "BANC clock: its own annotation vs the FAFB mapping"
    prs = Presentation(str(deck))

    def page_title(slide):
        return next((s.text_frame.text for s in slide.shapes if s.has_text_frame), "") \
            .strip().split("\n")[0]

    # Re-running 08 replaces ITS OWN page rather than refusing, because the panel set is
    # data this script owns and a change to it must not force a 05→07 rebuild. Only ever
    # true for the last page, which is where add_slide puts it again.
    existing = [i for i, s in enumerate(prs.slides) if page_title(s) == title]
    dropped = 0
    if existing:
        if existing != [len(prs.slides._sldIdLst) - 1]:
            raise SystemExit(f"[08] this page is at index {existing}, not last — refusing "
                             f"to reorder the deck; re-run 05, then 07, then 08")
        sldId = list(prs.slides._sldIdLst)[existing[0]]
        prs.part.drop_rel(sldId.rId)
        prs.slides._sldIdLst.remove(sldId)
        dropped = 1
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    prov = be.provenance()
    head = slide.shapes.add_textbox(Mm(12), Mm(3), Mm(186), Mm(16)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(14); head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = (f"One shared crop box and one shared scale, so the five panels compare "
                 f"position as well as extent. Each panel is a single set, drawn in one "
                 f"hue; per-neuron types are in banc_clock_set_membership.csv. "
                 f"banc_v888 tube, native outline rgba(44,160,44,0.02), neuron alpha "
                 f"{args.neuron_alpha}. DROCAT {prov['drocat_sha'][:7]}"
                 f"{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}.")
    para.font.size = Pt(8)

    n = len(SETS)
    h_mm = min(34.0, (297.0 - 26.0 - 10.0 - (n - 1) * 3.0) / n)
    aspect = Image.open(panels[SETS[0]]).size
    w_mm = h_mm * aspect[0] / aspect[1]
    left = (p05.PAGE_W_MM - w_mm) / 2
    top = 26.0
    for name in SETS:
        slide.shapes.add_picture(str(panels[name]), Mm(left), Mm(top),
                                 width=Mm(w_mm), height=Mm(h_mm))
        cap = slide.shapes.add_textbox(Mm(left + w_mm + 2), Mm(top + h_mm / 2 - 5),
                                       Mm(46), Mm(10)).text_frame
        cap.text = SET_LABEL[name]
        cap.paragraphs[0].font.size = Pt(8)
        sub = cap.add_paragraph()
        sub.text = f"{len(sets[name])} neurons"
        sub.font.size = Pt(8); sub.font.bold = True
        top += h_mm + 3.0
    prs.save(str(deck))
    preview_path = deck.with_name(f"{deck.stem}_{len(list(prs.slides))}.png")
    draw_preview(panels, sets, preview_path)
    manifest["deck"] = str(deck.relative_to(be.PROJECT))
    manifest["preview"] = preview_path.name
    manifest["overflowing_shapes"] = p05.check_geometry(deck)
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    print(f"[08] {deck.name}: {len(list(prs.slides))} pages, preview {preview_path.name}, "
          f"record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
