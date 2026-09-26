#!/usr/bin/env python
"""04: render the clock profile PNGs through the skeleton tab's backend.

Question
    Produce, for each of the 21 §0 clock types, one profile image per volume —
    FAFB (all members of the type) and the claimed targets in male-CNS and BANC —
    so 05 can assemble the 21x3 plate.

Inputs
    ``data/processed/<producer>-clock_profile_groups.json`` (from 03).

Outputs
    ``data/raw/skeleton_profiles/<producer>-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png``
    plus
    ``run_manifest.json`` (per-dataset timing, group sizes, the exact kwargs used).

Backend
    ``VisualizeSkeleton`` constructed exactly as the tab's runner does
    (``ui/runner.py:700-711``) and as ``profile_comparator`` groups bodyIds into
    layers (``src/comparison/profile_comparator.py:9416-9423``), then
    ``plot_individuals(granularity='layer')`` — one render per layer.

    Deliberate choices, all re-configurable from the CLI below:
      * ``skeleton_mode='line'`` — tube meshing of ~650 neurons is the multi-hour
        path; line is what profile_comparator forces.
      * ``brain_mesh='native'`` (the tab's own default) + ``vnc_mesh=False`` +
        ``mesh_roi=[]`` — each
        dataset stays in its own native space with no VNC mesh. Note
        ``export_individuals_webdriver`` cannot hide a mesh at export time
        (background traces stay visible in every profile), so the envelope you
        see is decided here, not in 05. Pass ``--brain-mesh none`` for no
        outline at all.
      * ``auto_crop=False`` — every PNG comes back at one fixed viewport size;
        the shared crop is applied across the whole plate in 05.
      * ``neuron_alpha`` — 0.5 by default here (the tab ships 0.3, the backend 0.2);
        profiles inherit the figure's alpha unless it is passed again to the export.
      * ``summary_format=[]`` — DROCAT's own deck is widescreen only; the A4
        portrait plate is 05's job.
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

COLUMN_OF_DATASET = {
    "FAFB": ("flywire_FAFB_v783", "fafb_bodyIds"),
    "MCNS": ("male-cns:v1.0", "FAFB-to-MCNS"),
    "BANC": ("banc_v888", "FAFB-to-BANC"),
}
# The brain outline is the column's identity, so each dataset gets its own hue
# at a fixed alpha. brain_mesh_color takes the alpha embedded (an rgba() string or
# an (r, g, b, a) tuple) -- there is no separate brain_mesh_alpha field.
BRAIN_MESH_HEX = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4", "BANC": "#2CA02C"}


def rgba(hex_color, alpha):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'


# 20 distinguishable hues plus one dark; positional per layer, so a subset run
# keeps each type's colour by slicing this list in the same order.
PALETTE = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
    "#7f7f7f", "#bcbd22", "#17becf", "#aec7e8", "#ffbb78", "#98df8a", "#ff9896",
    "#c5b0d5", "#c49c94", "#f7b6d2", "#dbdb8d", "#9edae5", "#393b79", "#000000",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--types", default="", help="comma list; empty = all 21")
    parser.add_argument("--columns", default="FAFB,MCNS,BANC")
    parser.add_argument("--views", default="front")
    parser.add_argument("--export-scale", type=int, default=2)
    parser.add_argument("--size", type=int, default=900, help="viewport px per profile")
    parser.add_argument("--viewport", default="1600x900",
                        help="WxH browser viewport for each profile render. "
                             "900x900 clips wide arbors at both side edges "
                             "(measured: content bbox L=0 R=0); 1600x900 leaves "
                             "the standard 30px margin all round")
    parser.add_argument("--brain-mesh", default="native",
                        help="the visualization>skeleton default (ui/config.py:539) is "
                             "'native': the dataset's own template outline in its own "
                             "space. 'none' = neurons only, native space still set by "
                             "dataset. A mesh that is shown cannot be hidden at export "
                             "time, so this decides what every profile contains.")
    parser.add_argument("--skeleton-mode", default="line", choices=["line", "tube"])
    parser.add_argument("--mesh-alpha", type=float, default=0.02,
                        help="opacity of the per-dataset brain outline")
    parser.add_argument("--neuron-alpha", type=float, default=0.5,
                        help="0.5 per the article's plate spec (the tab defaults "
                             "to 0.3, the backend to 0.2)")
    parser.add_argument("--auto-crop", action="store_true",
                        help="let DROCAT crop each profile to its own content "
                             "(cells then differ in size; 05 squares them anyway)")
    parser.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = parser.parse_args()

    manifest = json.loads(
        (be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json").read_text(encoding="utf-8"))
    all_types = sorted(manifest["groups"])
    wanted = [t.strip() for t in args.types.split(",") if t.strip()] or all_types
    missing = sorted(set(wanted) - set(all_types))
    if missing:
        raise SystemExit(f"unknown types in --types: {missing}")
    columns = [c.strip() for c in args.columns.split(",") if c.strip()]
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    colors = PALETTE[:len(all_types)]
    color_of = {t: colors[i] for i, t in enumerate(all_types)}

    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    run = {"stamp": args.stamp, "types": wanted, "views": views,
           "brain_mesh": args.brain_mesh, "skeleton_mode": args.skeleton_mode,
           "brain_mesh_color": {c: rgba(h, args.mesh_alpha)
                                for c, h in BRAIN_MESH_HEX.items()},
           "columns": {}}

    for column in columns:
        dataset, key = COLUMN_OF_DATASET[column]
        layers, names, layer_colors = [], [], []
        for name in wanted:
            ids = [int(b) for b in manifest["groups"][name][key]]
            if not ids:
                print(f"[04] {column}/{name}: empty group, skipped")
                continue
            layers.append(ids)
            names.append(name)
            layer_colors.append(color_of[name])

        out_dir = out_root / column
        out_dir.mkdir(parents=True, exist_ok=True)
        kwargs = dict(
            dataset=dataset, token="", output_dir=str(out_dir),
            neuron_layers=layers, custom_layer_names=names,
            neuron_colors=layer_colors, legend_mode="layer",
            skip_synapse=True, neuron_alpha=args.neuron_alpha,
            skeleton_mode=args.skeleton_mode, synapse_mode="cone",
            brain_mesh=args.brain_mesh,
            brain_mesh_color=rgba(BRAIN_MESH_HEX[column], args.mesh_alpha),
            vnc_mesh=False, mesh_roi=[],
            cache_neurons=True, cache_synapses=True,
            export_views=False, show_fig=False, verbose="simple",
            export_method="webdriver", export_scale=args.export_scale,
        )
        print(f"[04] {column} ({dataset}): {len(layers)} layers, "
              f"{sum(len(l) for l in layers)} neurons")
        started = time.time()
        vs = VisualizeSkeleton(**kwargs)
        vs.plot_neurons()
        plotted = time.time() - started

        # plot_individuals() hardcodes a 900x900 viewport, which clips any arbor
        # wider than the frame; the module-level exporter takes the viewport, so
        # drive that instead (same page, same granularity, no DROCAT change).
        pages = sorted(out_dir.glob("plot-3d_*/*.html"))
        if not pages:
            raise SystemExit(f"no page HTML under {out_dir} — nothing to export")
        page = pages[-1]
        src_dir = page.parent / "individual_profiles"
        view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
        started = time.time()
        from visualize_skeleton import export_individuals_from_html
        export_individuals_from_html(str(page), output_dir=str(src_dir),
                                     granularity="layer", views=views,
                                     scale=args.export_scale, width=view_w,
                                     height=view_h, auto_crop=args.auto_crop,
                                     verbose=False)
        exported = time.time() - started
        renamed = {}
        for view in views:
            for name in names:
                candidate = src_dir / f"{view}_{name}.png"
                if candidate.is_file():
                    stem = name if len(views) == 1 else f"{name}__{view}"
                    target = (out_dir / stem).with_suffix(".png")
                    shutil.copyfile(candidate, target)
                    renamed[name] = target.name
        run["columns"][column] = {
            "dataset": dataset, "layers": len(layers),
            "neurons": sum(len(l) for l in layers),
            "plot_neurons_s": round(plotted, 1),
            "plot_individuals_s": round(exported, 1),
            "png_dir": str(out_dir), "pngs": len(renamed),
            "expected_pngs": len(names) * len(views),
        }
        print(f"[04] {column}: plot_neurons {run['columns'][column]['plot_neurons_s']}s, "
              f"export {run['columns'][column]['plot_individuals_s']}s, "
              f"pngs {len(renamed)}/{len(names) * len(views)}")

    record = be.new_record(f"clock-profile-plates-{args.stamp}")
    be.write_provenance(record)
    (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    print(f"[04] out={out_root} record={record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
