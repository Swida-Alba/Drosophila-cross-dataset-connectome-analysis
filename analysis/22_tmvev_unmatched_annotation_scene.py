#!/usr/bin/env python
"""22: render the hand-annotated `unmatched` BANC pool targets as scenes, labelled by branch.

Question
    The 2026-10-03 family/curated FAFB->banc_v888 cell leaves 77 of its 198 pool targets with
    `pool_categories.csv -> category == 'unmatched'`. The curator graded 17 of them by eye
    (`f` fragment, `s` soma, `x` excluded — `user_data/tmvev_banc_unmatched_annotations.csv`).
    Can those 17 be shown the way the run itself shows neurons — one labelled layer per neuron,
    grouped and named by the branch they failed on — so the codes are reviewable rather than
    asserted?

Inputs
    `user_data/tmvev_banc_unmatched_annotations.csv` (the hand codes, versioned) and the run
    folder `data/raw/type_mapping/full-map TM VEV/
    type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/validation/
    pool_categories_annotation.csv` (the same codes on the export's own rows). The script reads
    BOTH and refuses if they disagree — the run folder is where the annotation was made, the
    user_data file is where it is versioned, and a silent divergence between them would put a
    published curation on top of a different table than the one it was read from.
    `neuron_indexes/banc_v888` supplies the native `type`/`Class` and `Cable length (nm)`.

Outputs
    `data/raw/skeleton_profiles/<producer>-unmatched-annot-<stamp>/BANC/plot-3d_*/` — the scene
    pages plus `individual_profiles/*.png` — and
    `data/processed/<producer>-unmatched_annotation_sheet-<stamp>{,-tight}.png`.
    `records/<date>_<producer>-tmvev-unmatched-annotation-scene/{annotation_scene_manifest.json,
    record.md,provenance.json}`.

Versions
    Dataset `banc_v888`; source run = the 2026-10-03 grid cell (DROCAT `dc24a1d`, dirty; see
    `records/2026-10-03_tmvev-grid2x2-family/`). DROCAT side: `visualize_skeleton.
    VisualizeSkeleton` -> `plot_neurons()`, then module-level `export_individuals_from_html` —
    the same route `04`/`12` use, with `12.build_sheet` imported rather than restated.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

CELL = ("data/raw/type_mapping/full-map TM VEV/"
        "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849")
HAND = "user_data/tmvev_banc_unmatched_annotations.csv"
CODE_LABEL = {"f": "fragment", "s": "soma", "x": "excluded"}
# Keyed to the CODE, not the type: the point of the picture is which failure mode a neuron shows.
CODE_HUE = {"f": "#d62728", "s": "#1f77b4", "x": "#7f7f7f"}


def load_12():
    """Reuse 12's contact-sheet builder and content crop instead of duplicating them."""
    p = Path(__file__).resolve().parent / "12_route_lookalike_scene.py"
    spec = importlib.util.spec_from_file_location("lookalike12", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def agree(hand, run):
    """The two copies of the curator's codes must be the same 17 (bodyId, branch, code)."""
    k = lambda d: {(r["target_bodyId"], r["source_type"] if "source_type" in r else r["branch_source_type"],
                    r["unmatched_annotation"]) for _, r in d.iterrows()}
    h, r = k(hand), k(run)
    if h != r:
        raise SystemExit(
            f"[22] the versioned table and the run folder disagree: "
            f"only-in-user_data={sorted(h - r)[:3]} only-in-run={sorted(r - h)[:3]}")
    return sorted(h)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--mode", default="both", choices=["per-neuron", "by-branch", "both"])
    ap.add_argument("--views", default="front,left")
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--skip-render", action="store_true",
                    help="rebuild the sheets and the manifest from this stamp's own pixels")
    args = ap.parse_args()

    be.use_drocat()
    import pandas as pd

    hand = pd.read_csv(be.PROJECT / HAND, dtype=str, keep_default_na=False)
    run = pd.read_csv(be.PROJECT / CELL / "validation/pool_categories_annotation.csv",
                      dtype=str, keep_default_na=False)
    run = run[run.unmatched_annotation != ""]
    print(f"[22] hand table {len(hand)} rows | run annotation {len(run)} rows "
          f"| codes {dict(hand.unmatched_annotation.value_counts())}")
    keys = agree(hand, run)
    if len({b for b, _, _ in keys}) != len(keys):
        print("[22] note: a bodyId is annotated on more than one branch — expected, "
              "unmatched is a (branch, neuron) verdict")

    idx = pd.read_parquet(be.NEURON_INDEXES / "banc_v888/neuron_index.parquet")
    idx["bodyId"] = idx["bodyId"].astype(str)
    k = idx.set_index("bodyId")
    ids = list(hand.target_bodyId)
    missing = [b for b in ids if b not in k.index]
    if missing:
        raise SystemExit(f"[22] {len(missing)} annotated bodyIds are not in banc_v888: {missing[:3]}")

    rows = []
    for _, x in hand.iterrows():
        b = x.target_bodyId
        size = float(x.size_as_published_in_pool_categories or 0)
        rows.append({**x.to_dict(),
                     "banc_type": str(k.at[b, "type"]),
                     "banc_Class": str(k.at[b, "Class"]) if "Class" in k.columns else "",
                     "cable_nm": float(k.at[b, "Cable length (nm)"]),
                     "size_flag": "size<=0 in the export" if size <= 0 else "ok"})
    bad = [r for r in rows if r["size_flag"] != "ok"]
    print(f"[22] {len(rows)} neurons resolved | {len(bad)} carry a published size of 0 or negative "
          f"while their cable length is {min(r['cable_nm'] for r in bad):.0f}-"
          f"{max(r['cable_nm'] for r in bad):.0f} nm — the spatial-caliber gate reads that column")

    views = [v.strip() for v in args.views.split(",") if v.strip()]
    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-unmatched-annot-{args.stamp}"
    manifest = {"stamp": args.stamp, "cell": CELL, "views": views, "codes": CODE_LABEL,
                "colors": CODE_HUE, "neurons": rows, "scenes": [], "sheets": []}
    modes = ["per-neuron", "by-branch"] if args.mode == "both" else [args.mode]

    for mode in modes:
        if mode == "per-neuron":
            labels = [f"{CODE_LABEL[r['unmatched_annotation']]} "
                      f"{r['branch_source_type']}->{r['branch_target_type']} "
                      f"{r['target_bodyId']}" for r in rows]
            by_label = {l: [r["target_bodyId"]] for l, r in zip(labels, rows)}
            colors = [CODE_HUE[r["unmatched_annotation"]] for r in rows]
            granularity = "legend"
        else:
            labels = sorted({f"{r['branch_source_type']}->{r['branch_target_type']} "
                             f"({CODE_LABEL[r['unmatched_annotation']]})" for r in rows})
            by_label = {l: [r["target_bodyId"] for r in rows
                            if l == f"{r['branch_source_type']}->{r['branch_target_type']} "
                                    f"({CODE_LABEL[r['unmatched_annotation']]})"] for l in labels}
            # Colour is read back off the label rather than looked up by target type: one target
            # type can carry two codes in the same cell (s-CPDN3D->CB3508 has both an `f` and an
            # `s`), so a type-keyed lookup would silently paint one layer the other's hue.
            colors = [CODE_HUE[next(c for c, lab in CODE_LABEL.items() if f"({lab})" in l)]
                      for l in labels]
            granularity = "layer"
        layers = [[int(b) for b in by_label[l]] for l in labels]
        want = (len(rows) if mode == "per-neuron" else len(labels)) * len(views)
        print(f"[22] {mode}: {len(labels)} layer(s), {want} profile PNGs expected")

        out_dir = out_root / "BANC"
        page = None
        pngs = []
        if args.skip_render:
            # Rebuild from THIS mode's scene only. Taking every plot-3d_* under the stamp pooled the
            # per-neuron and by-branch profiles into one 62-cell sheet whose by-branch half could not
            # be captioned at all -- a skip path must reproduce the same pixels the render path made.
            scenes = [sc for sc in sorted(out_root.glob("BANC/plot-3d_*"))
                      if (sc / "viz_layer_info.csv").is_file()
                      and pd.read_csv(sc / "viz_layer_info.csv", dtype=str,
                                      keep_default_na=False).layer.nunique() == len(labels)]
            if not scenes:
                raise SystemExit(f"[22] --skip-render, but no {mode} scene with {len(labels)} "
                                 f"layers exists under {out_root}")
            sc = scenes[-1]
            htmls = sorted(sc.glob("*.html"))
            pool = sorted(sc.rglob("individual_profiles/*.png"))
            if not htmls:
                raise SystemExit(f"[22] {sc.name} holds no page HTML")
            manifest["scenes"].append({"scene": str(sc.relative_to(be.PROJECT)),
                                       "page": str(htmls[0].relative_to(be.PROJECT)),
                                       "granularity": granularity, "layers": len(labels),
                                       "profiles": len(pool), "expected": want, "rebuilt": True})
            pngs = pool
            print(f"[22] {mode}: rebuilt from {sc.name} | {len(pngs)} profiles (expected {want})")
            if len(pngs) < want:
                raise SystemExit(f"[22] {mode}: {len(pngs)} PNGs on disk for {want} expected")
        else:
            out_dir.mkdir(parents=True, exist_ok=True)
            # DROCAT names the scene folder from its own clock and a layer-name digest, never from
            # --stamp, and the digest sorts by the FIRST label: `plot-3d_BANC_LPN--…` sorts before
            # `plot-3d_BANC_excluded-…` because uppercase < lowercase. So the new scene is found by
            # diffing the directory, not by taking sorted(...)[-1] — that picked the per-neuron page
            # for the by-branch run and silently re-exported its 17 profiles instead of the 14 layers.
            before = {p.name for p in out_dir.glob("plot-3d_*")}
            from visualize_skeleton import VisualizeSkeleton

            vs = VisualizeSkeleton(
                dataset="banc_v888", token="", output_dir=str(out_dir),
                neuron_layers=layers, custom_layer_names=labels, neuron_colors=colors,
                legend_mode="layer", skip_synapse=True, neuron_alpha=0.5,
                skeleton_mode="tube", synapse_mode="cone", brain_mesh="native",
                brain_mesh_color=(44, 160, 44, 0.02), vnc_mesh=False, mesh_roi=[],
                cache_neurons=True, cache_synapses=True,
                export_views=False, show_fig=False, verbose="simple",
                export_method="webdriver", export_scale=args.scale)
            vs.plot_neurons()
            fresh = sorted({p.name for p in out_dir.glob("plot-3d_*")} - before)
            if not fresh:
                raise SystemExit(f"[22] {mode}: plot_neurons() wrote no new scene folder in {out_dir}")
            scene = out_dir / fresh[-1]
            htmls = sorted(scene.glob("*.html"))
            if not htmls:
                raise SystemExit(f"[22] {mode}: {scene.name} holds no page HTML")
            page = htmls[0]
            w, h = (int(v) for v in args.viewport.lower().split("x"))
            from visualize_skeleton import export_individuals_from_html
            export_individuals_from_html(
                str(page), output_dir=str(page.parent / "individual_profiles"),
                granularity=granularity, views=views, scale=args.scale, width=w, height=h,
                auto_crop=True, background_color=None, verbose=True)
            pngs = sorted((page.parent / "individual_profiles").rglob("*.png"))
            if want and len(pngs) < want:
                raise SystemExit(f"[22] exported {len(pngs)} PNGs for {want} — a skeleton fetch "
                                 "failed silently; do not cite the scene until that is resolved")
            layers_drawn = len({r.get("layer") for r in
                                pd.read_csv(scene / "viz_layer_info.csv",
                                            dtype=str, keep_default_na=False).to_dict("records")}) \
                if (scene / "viz_layer_info.csv").is_file() else None
            manifest["scenes"].append({"scene": str(scene.relative_to(be.PROJECT)),
                                       "page": str(page.relative_to(be.PROJECT)),
                                       "granularity": granularity, "layers": len(labels),
                                       "layers_in_page_export": layers_drawn,
                                       "profiles": len(pngs), "expected": want})
            print(f"[22] {mode}: page {page.relative_to(be.PROJECT)} | {len(pngs)} profiles "
                  f"(expected {want}) | layers in page {layers_drawn}")

        m12 = load_12()
        # 12's builder captions a cell `{banc_type} / {banc_Class}`, so those two keys are pointed at
        # what a reader of THIS sheet needs: the curator's code and the branch it failed on first,
        # BANC's own type second. Without this the sheet shows only a cluster name, and the code that
        # is the whole subject of the picture appears nowhere but in the colour.
        rows_by_id = {r["target_bodyId"]: {
            "banc_type": f"{CODE_LABEL[r['unmatched_annotation']]} "
                         f"{r['branch_source_type']}->{r['branch_target_type']}",
            "banc_Class": r["banc_type"]} for r in rows}
        if mode == "per-neuron":
            # The contact sheet is per-neuron's: export_individuals_from_html names a layer-mode PNG
            # after the LAYER, and a by-branch label carries no bodyId, so every caption would read
            # "?" . By-branch is inspected through its page HTML, and its inventory is written out
            # as a CSV so the grouping is checkable without opening the scene.
            for tight, tag in ((False, ""), (True, "-tight")):
                if not pngs:
                    continue
                sheet, n, size = m12.build_sheet(
                    pngs, rows_by_id,
                    be.PROCESSED / f"{be.PRODUCER}-unmatched_annotation_sheet-{args.stamp}{tag}.png",
                    view_order=views, tight=tight, cell_w=900 if not tight else 700,
                    cell_h=320 if not tight else 420)
                manifest["sheets"].append({"mode": mode, "path": str(sheet.relative_to(be.PROJECT)),
                                           "cells": n, "pixels": list(size), "tight_crop": tight})
                print(f"[22] sheet {tag or ' (whole-brain)'}: {n} cells {size[0]}x{size[1]} -> "
                      f"{sheet.relative_to(be.PROJECT)}")
        else:
            inv = be.PROCESSED / f"{be.PRODUCER}-unmatched_annotation_layers-{args.stamp}.csv"
            inv.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame([{"layer": l, "n_neurons": len(by_label[l]),
                           "body_ids": ";".join(by_label[l]),
                           "color": colors[labels.index(l)]} for l in labels]
                         ).to_csv(inv, index=False, lineterminator="\n")
            manifest["layer_inventory"] = str(inv.relative_to(be.PROJECT))
            print(f"[22] layer inventory -> {inv.relative_to(be.PROJECT)} ({len(labels)} layers)")

    # The topic carries the stamp: a fixed topic makes a second run of the day overwrite the first's
    # manifest inside an already-described folder -- the same defect 01 carried until 2026-10-02.
    rec = be.new_record(f"{be.PRODUCER}-tmvev-unmatched-annotation-scene-{args.stamp}")
    (rec / "annotation_scene_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(rec)
    print(f"[22] record -> {rec.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
