#!/usr/bin/env python
"""13: the male-CNS conventional clock nuclei vs what FAFB's clock maps onto male-CNS.

Question
    male-CNS carries **no clock annotation**: no value in any of the 53 columns of
    `neuron_indexes/male-cns_v1_0/neuron_index.parquet` contains `clock` or `circadian`
    (re-verified 2026-09-30; BANC by contrast annotates `Class == 'circadian_neuron'` on 162
    neurons and `Sub Class` on more). So the conventional clock population of this volume can only
    be assembled from its type names — the 10 curated in `user_data/mcns_native_clock_types.csv`
    (l-LNv, s-LNv, 5thsLNv_LNd6, LNd_b/c, LPN_a/b, DN1a, DN1pA/B), which is 52 neurons and stops at
    DN1p because male-CNS has no `DN2` and no `DN3` type at all (0 and 0).
    How does that curated set M relate to the 204 male-CNS bodyIds the type mapper claims for FAFB's
    242 `circadian_clock` neurons? **M is entirely inside the mapping** (M − B = 0): the mirror image
    of BANC, where the mapping reaches 45 neurons beyond BANC's own annotation (analysis/08).

Inputs
    `neuron_indexes/male-cns_v1_0/neuron_index.parquet` for M's name resolution,
    `data/processed/<producer>-clock_profile_groups.json` (03's claim set, key `FAFB-to-MCNS`) for B,
    `user_data/mcns_native_clock_types.csv` for M, and the newest
    `data/raw/type_mapping/FAFB-to-MCNS/type_mapper_results/mapping_*_male-cns_v1.0_*.csv` only to
    attribute each claimed neuron to the flow that claimed it.

Outputs
    `records/<date>_<producer>-mcns-clock-sets-<stamp>/`
        `mcns_clock_set_membership.csv`  one row per male-CNS neuron in M ∪ B (= B, since M ⊆ B)
        `mcns_clock_set_summary.csv`     per-type counts across the `belonged_set` codes
        `run_manifest.json` / `provenance.json`
    `data/raw/skeleton_profiles/<producer>-mcns-sets-<stamp>/<SET>.png` three panels, and a new LAST
    page on `figures/<producer>-clock_profile_plate.pptx` (deck order: 05 → 07 → 08 → 13).

Why three panels and not five
    `M ∩ B ≡ M` and `M ∪ B ≡ B` because M ⊆ B, and `M − B = ∅`. Those are measured here, not
    assumed: the run proves each collapse against the sets and refuses to plate a duplicate or an
    empty panel (analysis/08's `gate_panels`), so the grid's fourth cell carries the per-name
    correspondence table instead of a repeated picture.

Backend
    Everything structural is imported from `analysis/08` the way 08 imports 04 and 05 —
    `curated_ids`, `claim_map`, `gate_panels`, `render_panel`, `place`, `draw_preview`,
    `ASCII_SUBSTITUTE`. Only the vocabulary differs: `dataset='male-cns:v1.0'` and the male-CNS
    outline hue `#1F77B4` (both from `04.COLUMN_OF_DATASET` / `04.BRAIN_MESH_HEX`), and male-CNS has
    **no `proofread` and no `region` column**, so this manifest records `status` where 08 records
    `proofread_share` — a missing column must not be published as a measurement of zero.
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

_SPEC08 = importlib.util.spec_from_file_location("sets08", be.ANALYSIS / "08_banc_clock_sets_vs_mapped.py")
p08 = importlib.util.module_from_spec(_SPEC08); _SPEC08.loader.exec_module(p08)
_SPEC04 = importlib.util.spec_from_file_location("render04", be.ANALYSIS / "04_export_clock_profiles.py")
p04 = importlib.util.module_from_spec(_SPEC04); _SPEC04.loader.exec_module(p04)
_SPEC05 = importlib.util.spec_from_file_location("plate05", be.ANALYSIS / "05_profile_plate_pptx.py")
p05 = importlib.util.module_from_spec(_SPEC05); _SPEC05.loader.exec_module(p05)

DATASET = p04.COLUMN_OF_DATASET["MCNS"][0]          # 'male-cns:v1.0'
GROUP_KEY = p04.COLUMN_OF_DATASET["MCNS"][1]        # 'FAFB-to-MCNS'
MESH_HEX = p04.BRAIN_MESH_HEX["MCNS"]               # '#1F77B4'
CURATION = "mcns_native_clock_types.csv"
PAGE_TITLE = "male-CNS clock: the conventional nuclei vs the FAFB mapping"

SETS = ("M_native", "B_mapped", "B_not_native")
SET_HUE = {"M_native": "#D62728", "B_mapped": "#393B79", "B_not_native": "#8C564B"}
SET_LABEL = {"M_native": "M — curation: 10 male-CNS clock type names",
             "B_mapped": "B — mapper claim: FAFB circadian_clock → male-CNS",
             "B_not_native": "B − M — mapped beyond the conventional nuclei"}


def load_sets():
    d = pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet")
    d["bodyId"] = d.bodyId.astype(str)
    M, m_names = p08.curated_ids(d, CURATION, dataset_name="male-cns_v1_0")
    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    B = {str(b) for v in groups.values() for b in v[GROUP_KEY]}
    # A `contains` match on these names would also sweep in LN-DN1 (2) and LN-DN2 (4), which are
    # LN-D group names, not clock DN1/DN2 — the exact-match rule of AGENTS.md §0, in a new column.
    near = {v: int((d.type.astype(str) == v).sum())
            for v in ["DN2", "DN3", "LN-DN1", "LN-DN2", "LNd6", "5th-LNv"]}
    return d, M, B, groups, m_names, near


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--neuron-alpha", type=float, default=0.2)
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    d, M, B, groups, m_names, near = load_sets()
    sets = {"M_native": M, "B_mapped": B, "B_not_native": B - M}
    print(f"[13] M={len(M)} (unique bodyIds {len(M)}) B={len(B)} | M∩B={len(M&B)} M∪B={len(M|B)} "
          f"M−B={len(M-B)} B−M={len(B-M)}")
    print(f"[13] names that a contains-match would have added, and did not: {near}")
    print("[13] set M by name: " + ", ".join(f"{r['value']}={r['neurons']}" for r in m_names))

    # The scoping claim, measured: every other relation is already on the page.
    collapse = [{"relation": "M ∩ B", "equals": "M_native", "n": len(M & B)} if (M & B) == M else None,
                {"relation": "M ∪ B", "equals": "B_mapped", "n": len(M | B)} if (M | B) == B else None,
                {"relation": "M − B", "equals": "empty", "n": len(M - B)} if not (M - B) else None]
    collapse = [c for c in collapse if c]
    if len(M - B):
        raise SystemExit(f"[13] M − B is not empty ({len(M - B)}) — the page's premise changed; "
                         f"add the panel deliberately rather than shipping a wrong caption")
    print(f"[13] relations already drawn by another panel, so not plated: "
          + "; ".join(f"{c['relation']} ≡ {c['equals']} ({c['n']})" for c in collapse))
    gate = p08.gate_panels(sets, SETS)

    results = be.RAW / "type_mapping" / "FAFB-to-MCNS" / "type_mapper_results"
    exports = sorted(results.glob("mapping_flywire_FAFB_v783_male-cns_v1.0_*.csv"))
    if not exports:
        raise SystemExit(f"[13] no mapping export in {results} — run 01 first")
    by_id, flows = p08.claim_map(groups, exports[-1], key=GROUP_KEY)
    print(f"[13] claiming flows from {exports[-1].name}")

    r = d.set_index("bodyId")
    rows = []
    for bid in sorted(M | B):
        rec = r.loc[bid]
        rows.append({"bodyId": bid,
                     "mcns_type": rec.type if pd.notna(rec.type) else "",
                     "mcns_instance": rec.instance if pd.notna(rec.instance) else "",
                     "mcns_class": rec["class"] if pd.notna(rec["class"]) else "",
                     "mcns_status": rec.status if pd.notna(rec.status) else "",
                     "in_M_native_clock_types": bid in M,
                     "in_B_mapped_from_FAFB_clock": bid in B,
                     "belonged_set": "".join(k for k, bit in (("M", bid in M), ("B", bid in B)) if bit),
                     "mapped_from_FAFB_clock_types": ";".join(sorted(set(by_id.get(bid, [])))),
                     "claiming_flows": ";".join(sorted(set(flows.get(bid, []))))})
    out = pd.DataFrame(rows)
    record = be.new_record(f"{be.PRODUCER}-mcns-clock-sets-{args.stamp}")
    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not deck.is_file():
        raise SystemExit(f"[13] {deck} is missing — restore it or re-run 05 → 07 → 08 first")
    csv_path = record / "mcns_clock_set_membership.csv"
    out.to_csv(csv_path, index=False)
    summary = (out.assign(n=1).pivot_table(index=["mapped_from_FAFB_clock_types", "mcns_type"],
                                          columns="belonged_set", values="n", aggfunc="sum",
                                          fill_value=0).reset_index())
    summary.to_csv(record / "mcns_clock_set_summary.csv", index=False)
    print(f"[13] {len(out)} rows -> {csv_path.name}; {len(summary)} type rows -> summary")

    # the text cell: which FAFB clock type claims each male-CNS name
    note_lines = [f"M = {len(M)} neurons from {len(m_names)} male-CNS type names,"]
    note_lines.append("all of them inside the mapper's claims.")
    for x in m_names:
        ids = set(x["bodyIds"])
        tags = {}
        for b in ids:
            for t in by_id.get(b, []):
                tags[t] = tags.get(t, 0) + 1
        claim = ", ".join(f"{t} {n}" for t, n in sorted(tags.items(), key=lambda kv: (-kv[1], kv[0])))
        note_lines.append(f"  {x['value']} {x['neurons']} -> {claim or '(unclaimed)'}")

    manifest = {"stamp": args.stamp, "dataset": DATASET, "neuron_alpha": args.neuron_alpha,
                "viewport": args.viewport, "brain_mesh_color": p04.rgba(MESH_HEX.lstrip("#"), 0.02),
                "sets": {k: len(v) for k, v in sets.items()},
                "curated_M_by_name": m_names, "contains_would_have_added": near,
                "relations_not_plated": collapse, "panel_gate": gate,
                "status_share": {k: r.loc[[i for i in v if i in r.index], "status"].astype(str)
                                  .value_counts(normalize=True).round(3).to_dict()
                                 for k, v in sets.items()},
                "membership_csv": csv_path.name, "panels": {}}

    view = tuple(int(v) for v in args.viewport.lower().split("x"))
    root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-mcns-sets-{args.stamp}"
    raw = {}
    for name in SETS:
        png, secs = p08.render_panel(sorted(sets[name]), SET_HUE[name], root / name,
                                     args.neuron_alpha, view, args.export_scale,
                                     dataset=DATASET, mesh_hex=MESH_HEX.lstrip("#"))
        raw[name] = png
        manifest["panels"][name] = {"n": len(sets[name]), "seconds": secs, "raw": str(png)}
        print(f"[13] {name:14s} n={len(sets[name]):3d} rendered in {secs}s")

    boxes = [p05.content_bbox(Image.open(p)) for p in raw.values()]
    m = p05.CROP_MARGIN
    box = (max(min(b[0] for b in boxes) - m, 0), max(min(b[1] for b in boxes) - m, 0),
           min(max(b[2] for b in boxes) + m, view[0] * args.export_scale),
           min(max(b[3] for b in boxes) + m, view[1] * args.export_scale))
    panels = {}
    for name in SETS:
        p = root / f"{name}.png"
        with Image.open(raw[name]) as im:
            im.convert("RGB").crop(box).save(p)
        panels[name] = p
        manifest["panels"][name]["panel_px"] = list(Image.open(p).size)
        manifest["panels"][name]["clipped"] = p05.check_clipped([p])
    manifest["shared_crop_box"] = list(box)

    aspects = {tuple(Image.open(panels[k]).size) for k in SETS}
    if len(aspects) != 1:
        raise SystemExit(f"[13] panels are not all one size ({aspects}) — the shared crop broke")
    pw, ph = aspects.pop()
    layout = p08.place(len(SETS), pw / ph, reserve=1)   # the 4th grid cell holds the name table
    manifest["layout"] = layout
    manifest["text_cell"] = {"slot": layout["slots"][len(SETS)], "lines": note_lines}
    print(f"[13] layout: {layout['rows']} rows x 2, panel {layout['w_mm']} x {layout['h_mm']} mm, "
          f"bottom {layout['bottom_mm']} mm" + ("  OVERFLOWS" if layout["overflows"] else ""))
    if layout["overflows"]:
        raise SystemExit("[13] the grid does not fit the page — not writing a spilling figure")

    from pptx import Presentation
    from pptx.util import Mm, Pt
    prs = Presentation(str(deck))

    def page_title(slide):
        return next((s.text_frame.text for s in slide.shapes if s.has_text_frame), "") \
            .strip().split("\n")[0]

    existing = [i for i, s in enumerate(prs.slides) if page_title(s) == PAGE_TITLE]
    if existing and existing != [len(prs.slides._sldIdLst) - 1]:
        raise SystemExit(f"[13] this page is at index {existing}, not last — refusing to reorder "
                         f"the deck; the order is 05 -> 07 -> 08 -> 13")
    if existing:
        sldId = list(prs.slides._sldIdLst)[existing[0]]
        prs.part.drop_rel(sldId.rId)
        prs.slides._sldIdLst.remove(sldId)

    prov = be.provenance()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    head = slide.shapes.add_textbox(Mm(p05.MARGIN_X_MM), Mm(3),
                                    Mm(p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM), Mm(20)).text_frame
    head.text = PAGE_TITLE
    head.paragraphs[0].font.size = Pt(14); head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = (f"male-CNS carries no clock annotation in any of its 53 index columns, so M is a "
                 f"curation of {len(m_names)} type names ({', '.join(x['value'] for x in m_names)}) "
                 f"— not a dataset label, and it stops at DN1p because this volume has no DN2 or DN3 "
                 f"type. All {len(M)} of M sit inside the mapper's {len(B)} claims, so the two other "
                 f"relations (M ∩ B, M ∪ B) would repeat a panel already here and M − B is empty: the "
                 f"fourth cell lists M name by name. {DATASET} tube, native outline "
                 f"{manifest['brain_mesh_color']}, neuron alpha {args.neuron_alpha}. DROCAT "
                 f"{prov['drocat_sha'][:7]}{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}.")
    para.font.size = Pt(8)

    for i, name in enumerate(SETS):
        s = layout["slots"][i]
        slide.shapes.add_picture(str(panels[name]), Mm(s["x"]), Mm(s["y"]),
                                 width=Mm(s["w"]), height=Mm(s["h"]))
        cap = slide.shapes.add_textbox(Mm(s["cap_x"]), Mm(s["cap_y"]), Mm(s["cap_w"]),
                                       Mm(s["cap_h"])).text_frame
        cap.text = SET_LABEL[name]
        cap.paragraphs[0].font.size = Pt(7)
        sub = cap.add_paragraph()
        sub.text = f"{len(sets[name])} neurons"
        sub.font.size = Pt(7); sub.font.bold = True

    cell = manifest["text_cell"]["slot"]
    box_tf = slide.shapes.add_textbox(Mm(cell["x"]), Mm(cell["y"]), Mm(cell["w"]),
                                      Mm(cell["h"] + p08.CAPTION_H_MM)).text_frame
    box_tf.text = note_lines[0]
    box_tf.paragraphs[0].font.size = Pt(7); box_tf.paragraphs[0].font.bold = True
    for line in note_lines[1:]:
        q = box_tf.add_paragraph(); q.text = line; q.font.size = Pt(6)

    prs.save(str(deck))
    preview_path = deck.with_name(f"{deck.stem}_{len(list(prs.slides))}.png")
    manifest.update(p08.draw_preview(panels, sets, layout, preview_path, order=SETS,
                                     labels=SET_LABEL, title=PAGE_TITLE, note=note_lines))
    manifest["deck"] = str(deck.relative_to(be.PROJECT))
    manifest["deck_pages"] = len(list(prs.slides))
    manifest["overflowing_shapes"] = p05.check_geometry(deck)
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[13] {deck.name}: {manifest['deck_pages']} pages, preview {manifest['preview']}, "
          f"clip gate {[k for k, v in manifest['panels'].items() if v['clipped']] or 'clean'}, "
          f"overflow {manifest['overflowing_shapes'] or 'none'}, record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
