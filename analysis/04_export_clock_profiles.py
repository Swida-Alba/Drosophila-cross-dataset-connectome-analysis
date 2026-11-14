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
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import pandas as pd  # noqa: E402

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

#: The two opacities the whole figure set shares, in one place. `05` prints the neuron alpha into
#: the deck's own provenance note and `07`/`08`/`13` draw the same template outline, so a literal
#: in each script is how the four pages quietly stop matching each other — and how a note can
#: state an alpha the pixels were not drawn with.
MESH_ALPHA = 0.02
#: BANC's outline is drawn heavier than the other two columns' (user decision, 2026-10-10):
#: the green template sits behind green-hued neuron work, so it reads at 0.03. Read it through
#: `mesh_alpha()` / `mesh_alpha_for()` — never retype the number.
MESH_ALPHA_BANC = 0.03
NEURON_ALPHA = 0.6

#: Per-column mesh alpha as one table, for params files and notes.
MESH_ALPHA_ALL = {"FAFB": MESH_ALPHA, "MCNS": MESH_ALPHA, "BANC": MESH_ALPHA_BANC}

#: The ink cut `05.content_bbox` crops and clip-gates at, per column — the threshold decides
#: what the crop CONTAINS, and for every column that is neurons PLUS the visible brain mesh.
#: 12 goes back to `05`'s original cut: at BANC's 0.03 the mesh measures dev 10–40 with the
#: bbox stable at cols 710–2554 / rows 614–1182 from threshold 8 through 12 (measured on
#: full5-banc03's tube renders), so a 12 cut crops to the FULL mesh outline — the same framing
#: the 0.02 renders' tolerance-10 cut produced (cols 713–2551), 4 px apart. A higher cut (60 was
#: tried on 2026-10-10) crops to the neuron extent alone and shears the mesh's lateral lobes off
#: the plate — the user caught it. The one thing a higher cut ever guarded against was the
#: line-mode banner, and the cure for that is `--skeleton-mode tube`, not the threshold.
CONTENT_THRESHOLD = {"FAFB": 12, "MCNS": 12, "BANC": 12}


def content_threshold(column):
    """The column's content-ink cut for crops and clip gates, matching its mesh alpha.

    A view-suffixed key ("MCNS.top") is that dataset's own cut — same camera, same mesh.
    """
    return CONTENT_THRESHOLD[column.split(".")[0]]


def mesh_alpha(column, override=None):
    """The column's brain-mesh alpha: 0.02 for FAFB and MCNS, 0.03 for BANC.

    `override` is `--mesh-alpha`'s pass-through: an explicit CLI value applies to every
    column rendered; None takes the per-column default. A view-suffixed key ("MCNS.top")
    is that dataset's own alpha — the top view draws the same mesh.
    """
    if override is not None:
        return override
    return MESH_ALPHA_ALL[column.split(".")[0]]


#: dataset version string -> column, so render helpers that take a `dataset` (08.render_panel,
#: 12, 22) pick up the right alpha without knowing the column word.
DATASET_COLUMN = {v[0]: c for c, v in COLUMN_OF_DATASET.items()}


def mesh_alpha_for(dataset, override=None):
    """`mesh_alpha()` keyed the way render helpers receive their volume: as a dataset string."""
    return mesh_alpha(DATASET_COLUMN[dataset], override)


def mesh_alpha_text(per_column):
    """The note-line form of a `mesh_alpha` params value: '0.02', or '0.02, BANC 0.03' when the
    columns split. Accepts the old scalar shape so a note can never crash on a historic stamp."""
    if not isinstance(per_column, dict):
        return str(per_column)
    base = per_column.get("FAFB", per_column.get("MCNS"))
    others = sorted((c, a) for c, a in per_column.items() if a != base)
    return ", ".join([str(base)] + [f"{c} {a}" for c, a in others])


def rgba(hex_color, alpha):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'


PALETTE_FILE = "clock_neuron_palette.csv"


def load_palette(types):
    """type -> colour, read from the curated table.

    Colours are keyed to the **type name**, never to a row position: a subset run and a full run
    agree, and re-ordering the plate repaints nothing (AGENTS.md §7). The old code sliced a 21-hue
    list by sorted index, which scattered the anatomical families — DN1pA-E landed on red/purple/
    brown/pink/grey, and s-LNv landed on black. The table keeps those same 20 values and only
    reassigns them, so the plate's ink is unchanged apart from the retired black.
    """
    f = be.USER_DATA / PALETTE_FILE
    if not f.is_file():
        raise SystemExit(f"[04] {f} is missing — the clock palette is curated data, not a constant")
    t = pd.read_csv(f, dtype=str, keep_default_na=False)
    m = {r.fafb_type.strip(): r.color.strip().lower() for r in t.itertuples()}
    unknown = sorted(set(types) - set(m))
    if unknown:
        raise SystemExit(f"[04] {f.name} has no entry for {unknown} — a type with no colour would "
                         f"be rendered in whatever the backend defaults to")
    black = sorted(k for k, v in m.items() if v in ("", "#000", "#000000"))
    if black:
        raise SystemExit(f"[04] {f.name}: {black} are black")
    seen = {}
    for k, v in m.items():
        seen.setdefault(v, []).append(k)
    clash = {v: names for v, names in seen.items() if len(names) > 1}
    if clash:
        raise SystemExit(f"[04] {f.name}: one colour serves two types {clash}")
    return m


#: Deck-scoped type-hue override for the validation-expansion deck's double claim (user 2026-11-11):
#: `5th-LNv` (#ffbb78) and `LNd_CRY+_ITP+` (#ff7f0e) are both orange and read as one ink on the MCNS
#: crop-scheme pages. `5th-LNv` moves to `219`'s purple #9467bd — CIE76 dE 111.8 from the orange,
#: L* 51, dark enough that `50`'s `dev > 90` classifier reads the tubes as skeleton — while
#: `LNd_CRY+_ITP+` keeps its orange. Applied by `45`/`52` AFTER `load_palette`; the plate and every
#: other consumer do NOT apply it, so this is a deck-scoped override, not a palette change.
TYPE_HUE_OVERRIDE = {"5th-LNv": "#9467bd"}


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
    parser.add_argument("--mesh-alpha", type=float, default=None,
                        help="opacity of the per-dataset brain outline; default is per column — "
                             "0.02 for FAFB and MCNS, 0.03 for BANC. An explicit value applies "
                             "to every column rendered.")
    parser.add_argument("--neuron-alpha", type=float, default=NEURON_ALPHA,
                        help="0.6 per the article's plate spec (the tab defaults to 0.3, the "
                             "backend to 0.2); the overlay pages run 0.2 because ~200 arbors "
                             "share one frame there")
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
    color_of = load_palette(all_types)

    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    run = {"stamp": args.stamp, "types": wanted, "views": views,
           "brain_mesh": args.brain_mesh, "skeleton_mode": args.skeleton_mode,
           "neuron_alpha": args.neuron_alpha,
           "mesh_alpha": {c: mesh_alpha(c, args.mesh_alpha) for c in BRAIN_MESH_HEX},
           "brain_mesh_color": {c: rgba(h, mesh_alpha(c, args.mesh_alpha))
                                for c, h in BRAIN_MESH_HEX.items()},
           "columns": {}}
    # The directory that holds the pixels also states how they were drawn, so the consumer that
    # already reads this path (05) can put the real numbers in the deck's provenance note instead
    # of restating them. Written before the first render: a failed pass still says what it tried.
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "render_params.json").write_text(json.dumps({
        "stamp": args.stamp, "skeleton_mode": args.skeleton_mode, "brain_mesh": args.brain_mesh,
        "neuron_alpha": args.neuron_alpha, "mesh_alpha": run["mesh_alpha"],
        "viewport": args.viewport, "export_scale": args.export_scale,
        "palette_file": PALETTE_FILE,
        "palette_sha1": hashlib.sha1((be.USER_DATA / PALETTE_FILE).read_bytes()).hexdigest(),
        "brain_mesh_color": run["brain_mesh_color"],
    }, indent=2) + "\n", encoding="utf-8")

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
            brain_mesh_color=rgba(BRAIN_MESH_HEX[column], mesh_alpha(column, args.mesh_alpha)),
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
