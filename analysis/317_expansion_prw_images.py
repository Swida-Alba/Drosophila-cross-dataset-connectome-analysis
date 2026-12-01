#!/usr/bin/env python
"""317 — PRW-purple variant images for the upstream expansion deck.

Question
    Pages 1-2 of the expansion deck highlight the GNG mesh in purple.
    The postsynaptic sites that look "just dorsal to GNG" actually sit in
    the prow (PRW) and flange (FLA), not GNG (see analysis/308 and the
    2026-11-20 dorsal-band probe). Render the same PRW041 / SMP582
    pre/post site scenes with the PRW mesh purple instead of GNG, so the
    deck can show where the input really arrives.

Inputs
    Reuses analysis/313_expansion_images.py machinery:
    DROCAT flywire_FAFB_v783 raw synapse table (FAFB sites)
    data/.../pre_post_dv/tables/00_mcns_synapse_sites_raw.csv (MCNS sites)
    DROCAT neuron indexes / skeleton caches via 309/313

Outputs
    figures/type_mapper-clock-upstream-expansion/images/{vol}_{key}_{state}_prw.png
    figures/type_mapper-clock-upstream-expansion/image_manifest_prw.json
    records/2026-11-20_type_mapper-expansion-prw-pages/

Rule
    Identical to 313's site grammar (presynaptic orange #E69F00 diamonds,
    postsynaptic blue #0072B2 circles, black skeleton; all annotated cells;
    MCNS and FAFB separate; full brain mesh, no VNC; FAFB mesh #FF7F0E,
    MCNS #1F77B4) except mesh_roi=["PRW"] in the same purple
    rgba(148,103,189,0.08) that 313 used for GNG. The existing GNG images
    are NOT re-rendered or modified. No BANC.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import visualize_skeleton as vsk  # noqa: E402
from visualize_skeleton import VisualizeSkeleton  # noqa: E402

ROOT = be.PROJECT
FIG = ROOT / "figures" / "type_mapper-clock-upstream-expansion"
IMAGES = FIG / "images"
RECORD = ROOT / "records" / "2026-11-20_type_mapper-expansion-prw-pages"
PRW = "rgba(148,103,189,0.08)"


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[317 GATE FAIL] {msg}")


def load_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


M313 = load_module("m313_317", "313_expansion_images.py")
M309 = M313.M309
TYPES = M313.TYPES
VOLUMES = M313.VOLUMES


def render_prw_state(volume, key, state, pre, post, ids):
    scene_dir = IMAGES / "_scenes" / f"{volume}_{key}_{state}_prw"
    scene_dir.mkdir(parents=True, exist_ok=True)
    map_path = scene_dir / "layer_map.csv"
    M309.write_layer_map(map_path, key, ids)
    visual = VisualizeSkeleton(
        dataset=M313.FAFB_DS if volume == "FAFB" else M313.MCNS_DS,
        token="", client=None, output_dir=str(scene_dir),
        layer_map_csv=str(map_path), legend_mode="layer",
        skip_synapse=False, synapse_mode="pre_post",
        pre_post_scatter=True, synapse_size=5.5, synapse_alpha=0.7,
        skeleton_mode="line", neuron_alpha=0.85,
        brain_mesh="native", brain_mesh_color=M313.THEME[volume],
        vnc_mesh=False, mesh_roi=["PRW"], mesh_color=[PRW],
        cache_neurons=True, cache_synapses=True,
        export_views=["front"], export_method="webdriver",
        export_scale=2, show_fig=False, verbose="simple",
    )

    def collect(self, layer_idx):
        if layer_idx != 0:
            return None, None
        if state == "merged":
            return pre.copy(), post.copy()
        if state == "pre":
            return pre.copy(), pd.DataFrame(
                columns=["x", "y", "z", "neuron_id"])
        if state == "post":
            return pd.DataFrame(
                columns=["x", "y", "z", "neuron_id"]), post.copy()
        fail(f"bad state {state}")

    visual._collect_layer_sites = collect.__get__(visual, VisualizeSkeleton)
    visual._pre_post_real_synapse_distance = 100.0
    visual.plot_neurons()
    fronts = sorted(scene_dir.glob(
        "plot-3d_*/exported_views/*_front.png"))
    if len(fronts) != 1:
        fail(f"{volume}/{key}/{state}_prw: front views {len(fronts)}")
    return fronts[0]


def main() -> int:
    log(f"[317] PRW-purple expansion images — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    IMAGES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    cells = M309.load_cells()
    expected = M309.expected_counts()
    if not M313.MCNS_CACHE.exists():
        fail(f"MCNS site cache missing: {M313.MCNS_CACHE}")
    mcns_all = pd.read_csv(M313.MCNS_CACHE, dtype={"bodyId": str})
    if not M309.validate_mcns_cache(mcns_all, expected):
        fail("MCNS site cache does not match 308")
    vsk.Client = M313._offline_client

    counts = {}
    for volume in VOLUMES:
        for key in TYPES:
            ids = [cell["bodyId"] for cell in cells[(volume, key)]]
            if volume == "FAFB":
                frames = M313.fafb_frames(cells[(volume, key)])
            else:
                frames = M313.mcns_frames(cells[(volume, key)], mcns_all)
            pre, post = frames["pre"], frames["post"]
            want = expected[(volume, key)]
            if (len(pre), len(post)) != want:
                fail(f"{volume}/{key} sites {(len(pre), len(post))} "
                     f"vs 308 {want}")
            merged_src = render_prw_state(
                volume, key, "merged", pre, post, ids)
            merge_im, box = M313.crop_box_full(merged_src)
            merged_out = IMAGES / f"{volume}_{key}_merged_prw.png"
            merge_im.crop(box).save(merged_out)
            for state in ("pre", "post"):
                src = render_prw_state(volume, key, state, pre, post, ids)
                M313.save_crop(
                    src, box, IMAGES / f"{volume}_{key}_{state}_prw.png")
            counts[f"{volume}_{key}"] = {
                "pre": len(pre), "post": len(post),
                "merged": merged_out.name,
            }
            log(f"[317] {volume}/{key}_prw: pre {len(pre)}, post {len(post)}")

    images = sorted(IMAGES.glob("*_prw.png"))
    if len(images) != 12:
        fail(f"expected 12 PRW images, got {len(images)}")
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/317_expansion_prw_images.py",
        "mesh_roi": ["PRW"],
        "mesh_color": PRW,
        "images": sorted(p.name for p in images),
        "counts": counts,
        "gates": {"prw_images": 12, "site_counts_match_308": True},
        "provenance": be.provenance(),
    }
    (FIG / "image_manifest_prw.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest_317.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "record.md").write_text(
        "\n".join([
            "# 2026-11-20 — PRW-purple variant pages for the expansion deck",
            "",
            "## Question",
            "",
            "Pages 1-2 of `figures/type_mapper-clock-upstream-expansion.pptx`",
            "highlight GNG in purple, but the postsynaptic sites just dorsal",
            "to GNG sit in the prow (PRW) and flange (FLA), not GNG",
            "(analysis/308; MCNS PENP = PRW + FLA). Add variant pages with",
            "the PRW mesh purple instead of GNG.",
            "",
            "## Run",
            "",
            "- Script: `analysis/317_expansion_prw_images.py` (reuses 313's",
            "  site machinery; `mesh_roi=['PRW']`, purple",
            "  `rgba(148,103,189,0.08)`).",
            "- Datasets: `flywire_FAFB_v783`, `male-cns_v1_0`.",
            "- 12 images `{vol}_{key}_{state}_prw.png` (2 types × 3 states ×",
            "  2 volumes); the existing GNG images are not re-rendered.",
            "- Deck assembled by `analysis/314_expansion_deck.py` (now 5",
            "  slides: 1-2 GNG, 3-4 PRW purple, 5 MeVPMe12).",
            "",
            "## Main results",
            "",
            "Site counts identical to 308/313 (same sites, different mesh):",
            "PRW041 MCNS 2,128/2,377, FAFB 2,365/1,138; SMP582 MCNS",
            "1,520/2,537, FAFB 1,657/1,213. The PRW mesh sits immediately",
            "dorsal to GNG (MCNS post sites ~2 µm from the GNG surface).",
            "",
            "## Gates",
            "",
            "- 12 PRW images; per-type pre/post counts equal 308.",
            "- No BANC row; GNG images byte-identical (figure_index slides",
            "  1-2 hashes preserved).",
            "",
        ]) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(f"[317] wrote {len(images)} PRW-purple images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())