#!/usr/bin/env python
"""220 — render the upstream groups through visualization → skeleton.

Question
    What do the DN1pA, 5th-LNv+LNd_CRY+_ITP+ and other-clock bilateral
    upstream populations look like, in each volume's own brain space — and
    what are the individual upstream types' skeletons that the deck pages
    will crop?

Inputs
    data/clock-upstream-2hop/bilateral/groups/tables/24_upstream_type_groups.csv
    data/clock-upstream-2hop/bilateral/groups/tables/25_group_membership.csv

Outputs
    data/clock-upstream-2hop/bilateral/groups/
      scenes/<VOL>_groups.html              (the shipped interactive scene)
      scenes/profiles_<VOL>.json            (every exported profile, by path)
      scenes/groups_manifest.json
    data/processed/clock-upstream-group-scenes-<stamp>/<VOL>/{types,groups}/
      (renders and per-layer front profiles; ignored)
    records/<date>_type_mapper-clock-upstream-group-scenes/

Backend
    `visualize_skeleton.VisualizeSkeleton`, built the way the tab's runner and
    `04`/`202` build it: one scene per volume per granularity, layers passed
    through `neuron_layers` + `custom_layer_names` + `neuron_colors`,
    `skip_synapse=True`, `brain_mesh='native'` with the volume's own mesh hue
    at `04`'s per-column alpha, `mesh_roi=[]`, and `vnc_mesh` **on for male-CNS
    and BANC** (their native template's second half is the nerve cord, which is
    where the descending and ascending upstream cells project) and **off for
    FAFB** (its native template is brain-only and has no second half to show),
    `skeleton_mode='tube'` — **always tube**: `line` mode bakes DROCAT's
    advisory banner into every exported profile, and no ink threshold tells a
    banner from neurons. Export is `export_individuals_from_html` at
    `granularity='layer'`, `views=['front']`, **1600x900** — a 900x900 viewport
    cuts wide arbors at both side edges and a crop cannot recover that.

    `--brain-only` renders a second type scene per VNC-bearing volume with
    `vnc_mesh=False` and patches `type_profiles_brain` into the same profiles
    JSON; the deck's full-mesh pages use it where no AN*/DN* cell is plotted.
    The shipped scene and `type_profiles` stay VNC-on, because the skeleton
    pages still use them.

Rule
    Three scenes per volume: one type layer per scoped upstream type (the
    deck's per-type rows), one layer per group (the overview page) and ONE layer
    holding every cell of the 14 types, exported in **front, bottom and
    left**. **A type layer carries its own hue** — the per-type palette in
    `24`'s `type_color` (the user's rule: one type, one colour) — while the
    group layer keeps the group's hue for the overview page; the all-types
    panel is neutral
    `#4A4A4A`, dark enough that a single tube reads as skeleton ink rather
    than as the mesh band. Types with no cell in a volume (BANC lacks PRW041,
    SMP082 and aMe12) are skipped and counted.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

SPEC04 = importlib.util.spec_from_file_location(
    "p04_for220", be.ANALYSIS / "04_export_clock_profiles.py")
P04 = importlib.util.module_from_spec(SPEC04)
sys.modules["p04_for220"] = P04
SPEC04.loader.exec_module(P04)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
BIL = ROOT
OUT = ROOT / "groups"
SCENES = OUT / "scenes"
DATASET = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
           "BANC": "banc_v888"}

#: the group order comes from `219`'s definition table, so a new hub
#: group flows through the scenes and the deck without an edit here
GROUP_ORDER = list(pd.read_csv(OUT / "tables" /
                              "23_group_definition.csv").group)
VIEWPORT = (1600, 900)
ALL_LAYER = "all_14_types"
#: every panel of the sheet is drawn in front AND bottom; only the all-types
#: page adds the left projection.
PAGE_VIEWS = ["front", "bottom"]
ALL_VIEWS = ["front", "bottom", "left"]
ALL_COLOR = "#4A4A4A"
#: male-CNS and BANC render their native template's other half — the nerve
#: cord — so the descending and ascending upstream cells have an outline to
#: sit in. FAFB's native template is brain-only and has no second half, so
#: asking for the cord there draws nothing.
VNC_MESH = {"FAFB": False, "MCNS": True, "BANC": True}
NEURON_ALPHA = 0.85
SHIP_MAX_BYTES = 95 * 1024 * 1024


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[220 GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def expected_cells(vol: str, keys):
    """Unique strict bilateral cells of the scoped types, read from `01`."""
    safe = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}[vol]
    d = pd.read_csv(BIL / "tables" / f"01_bilateral_neurons_{safe}.csv",
                    dtype=str)
    return int(d[d.pre_key.isin(keys)].bodyId_pre.nunique())


def layers_of(vol: str):
    """(type layers, group layers) for one volume, in the deck's row order."""
    t = pd.read_csv(OUT / "tables" / "24_upstream_type_groups.csv")
    m = pd.read_csv(OUT / "tables" / "25_group_membership.csv", dtype=str)
    m = m[m.dataset == vol]
    want = expected_cells(vol, set(t.pre_key))
    if m.bodyId_pre.nunique() != want:
        fail(f"{vol}: {m.bodyId_pre.nunique()} cells, expected {want} from `01`")
    color = dict(zip(t.group, t.group_color))
    type_hue = dict(zip(t.pre_key, t.type_color))
    #: bodyId -> its type's hue, so the group and all-types scenes can draw
    #: every cell in the colour of the type it belongs to
    cell_hue = {int(b): type_hue[k] for k, b in
                zip(m.pre_key, m.bodyId_pre)}
    type_layers, type_names, type_colors, skipped = [], [], [], []
    for r in t.itertuples():
        ids = sorted(m.loc[m.pre_key == r.pre_key, "bodyId_pre"])
        if not ids:
            skipped.append(r.pre_key)
            continue
        type_layers.append([int(x) for x in ids])
        type_names.append(r.pre_key)
        #: one hue per type (the deck is coloured by type, not by group)
        type_colors.append(r.type_color)
    group_layers, group_names, group_colors = [], [], []
    for g in GROUP_ORDER:
        ids = sorted(m.loc[m.group == g, "bodyId_pre"])
        if not ids:
            fail(f"{vol}: group {g} has no cell")
        group_layers.append([int(x) for x in ids])
        group_names.append(g)
        group_colors.append(color[g])
    if sum(len(x) for x in type_layers) != want:
        fail(f"{vol}: type layers hold "
             f"{sum(len(x) for x in type_layers)} neurons")
    if sum(len(x) for x in group_layers) != want:
        fail(f"{vol}: group layers partition differs from {want}")
    all_ids = sorted({b for layer in group_layers for b in layer})
    if len(all_ids) != want:
        fail(f"{vol}: all-types layer has {len(all_ids)} of {want} cells")
    for b in all_ids:
        if b not in cell_hue:
            fail(f"{vol}: cell {b} has no type hue")
    return (type_names, type_layers, type_colors, skipped,
            group_names, group_layers, group_colors, want,
            [ALL_LAYER], [all_ids], [ALL_COLOR], cell_hue)


def render(vol: str, kind: str, names, layers, colors, work: Path,
           views=PAGE_VIEWS, per_neuron=False, vnc: bool | None = None):
    """One VisualizeSkeleton scene + its per-layer profiles in `views`.

    `per_neuron` switches the colour mode: the group and all-types panels pass
    one colour per cell (its type's hue), so a single layer still shows many
    types; the type scene keeps one colour per layer. `vnc` overrides the
    volume's mesh choice for a second, brain-only scene: the mesh pages of the
    deck draw the nerve cord only where an AN*/DN* cell is plotted.
    """
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html
    if per_neuron and len(colors) != sum(len(x) for x in layers):
        fail(f"{vol}/{kind}: per-neuron colours {len(colors)} != "
             f"{sum(len(x) for x in layers)} cells")
    out = work / kind
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    vs = VisualizeSkeleton(
        dataset=DATASET[vol], token="", output_dir=str(out),
        neuron_layers=layers, custom_layer_names=list(names),
        neuron_colors=list(colors), legend_mode="layer",
        color_mode="per_neuron" if per_neuron else "per_layer",
        skip_synapse=True, neuron_alpha=NEURON_ALPHA,
        skeleton_mode="tube", synapse_mode="cone",
        brain_mesh="native",
        brain_mesh_color=P04.rgba(P04.BRAIN_MESH_HEX[vol],
                                  P04.mesh_alpha(vol)),
        vnc_mesh=VNC_MESH[vol] if vnc is None else vnc, mesh_roi=[],
        cache_neurons=True, cache_synapses=True, export_views=False,
        show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=2)
    vs.plot_neurons()
    pages = sorted(out.glob("plot-3d_*/*.html"))
    if len(pages) != 1:
        fail(f"{vol}/{kind}: expected one scene page, got {pages}")
    page = pages[0]
    text = page.read_text(encoding="utf-8", errors="ignore")
    for n in names:
        if n not in text:
            fail(f"{vol}/{kind}: scene missing layer {n}")
    prof = out / "front_profiles"
    prof.mkdir(parents=True, exist_ok=True)
    w, h = VIEWPORT
    export_individuals_from_html(
        str(page), output_dir=str(prof), granularity="layer",
        views=list(views), scale=2, width=w, height=h,
        auto_crop=False, verbose=False)
    imgs = {}
    for n, ids in zip(names, layers):
        per_view = {}
        for view in views:
            p = prof / f"{view}_{n}.png"
            if not p.is_file():
                fail(f"{vol}/{kind}: no {view} profile for layer {n}")
            if p.stat().st_size < 20_000:
                fail(f"{vol}/{kind}: {p.name} only {p.stat().st_size} B")
            per_view[view] = {"path": str(p), "bytes": p.stat().st_size,
                              "sha256": sha256(p)[:16]}
        imgs[n] = {"views": per_view, "neurons": len(ids),
                   "path": per_view[views[0]]["path"],
                   "bytes": per_view[views[0]]["bytes"],
                   "sha256": per_view[views[0]]["sha256"]}
    return {"page": str(page), "profiles": imgs, "views": list(views),
            "seconds": round(time.time() - started, 1)}


#: the deck's full-mesh pages draw the nerve cord only where an AN*/DN* cell
#: is plotted; every other plot takes the brain-only profiles below
VNC_PREFIXES = ("AN", "DN")
BRAIN_ONLY_RULE = ("the nerve-cord mesh is drawn only where an AN*/DN* cell "
                   "is plotted")


def brain_only(vols) -> None:
    """Render the brain-only per-type profiles the deck's mesh pages need.

    A second scene per VNC-bearing volume, with `vnc_mesh=False`, from the
    SAME type layers as the shipped scene: profile cameras are scene-wide, so
    the brain-only images are mutually aligned (a group composite must never
    mix the two scenes). FAFB needs no render — its native template is
    brain-only already — so its existing profile map is copied under the new
    key. The shipped VNC scene and profiles stay untouched, because the
    skeleton pages still use them.
    """
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_root = be.PROCESSED / f"clock-upstream-group-scenes-brain-{stamp}"
    manifest_path = SCENES / "groups_manifest.json"
    manifest = (json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest_path.is_file() else {"volumes": {}})
    log(f"[220] brain-only mesh profiles — {datetime.now():%Y-%m-%d %H:%M:%S}")
    done = []
    for vol in vols:
        rec_path = SCENES / f"profiles_{vol}.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        if not VNC_MESH[vol]:
            rec["type_profiles_brain"] = rec["type_profiles"]
            rec["type_profiles_brain_meta"] = {
                "vnc_mesh": False,
                "source": ("the existing profiles: vnc_mesh is off for this "
                           "volume's native template")}
            done.append(f"{vol} (already brain-only, {len(rec['type_profiles'])} "
                        "profiles reused)")
        else:
            tn, tl, tc, skipped = layers_of(vol)[:4]
            work = work_root / vol
            work.mkdir(parents=True, exist_ok=True)
            run = render(vol, "types_brain", tn, tl, tc, work,
                         views=ALL_VIEWS, vnc=False)
            if set(run["profiles"]) != set(rec["type_profiles"]):
                fail(f"{vol}: brain-only profiles "
                     f"{sorted(run['profiles'])} do not match the VNC set "
                     f"{sorted(rec['type_profiles'])}")
            rec["type_profiles_brain"] = run["profiles"]
            rec["type_profiles_brain_meta"] = {
                "vnc_mesh": False, "views": run["views"],
                "seconds": run["seconds"], "scene": run["page"],
                "rule": BRAIN_ONLY_RULE}
            done.append(f"{vol} {len(run['profiles'])} type profiles × "
                        f"{len(run['views'])} views in {run['seconds']}s")
            log(f"[220] {vol}/types_brain done in {run['seconds']}s "
                f"(vnc_mesh=False)")
        rec_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False)
                            + "\n", encoding="utf-8")
        manifest.setdefault("volumes", {})[vol] = rec
    manifest["written_at"] = f"{datetime.now():%Y-%m-%dT%H:%M:%S}"
    manifest["brain_only"] = {"rule": BRAIN_ONLY_RULE,
                              "vnc_prefixes": list(VNC_PREFIXES),
                              "work": str(work_root)}
    manifest_path.write_text(json.dumps(manifest, indent=2,
                                        ensure_ascii=False) + "\n",
                             encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-group-scenes-brain-only")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 220 — upstream group scenes, brain-only profiles "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The deck's full-mesh pages should not carry the nerve",
        "cord where no AN*/DN* cell is plotted. Which profiles do they need?",
        "",
        "**Result.** " + "; ".join(done) + ".",
        "",
        f"**Rule.** {BRAIN_ONLY_RULE[0].upper() + BRAIN_ONLY_RULE[1:]}: "
        "the mesh pages draw the VNC only for",
        "the AN* and DN* upstream rows (DNpe053, AN05B101) and for a group",
        "whose membership contains one (s-CPDN3d1 via DNpe053, Other clock",
        "via AN05B101). Every other mesh plot uses the brain-only profiles.",
        "The profiles come from one extra scene per VNC-bearing volume with",
        "`vnc_mesh=False`, so a group composite never mixes two camera fits;",
        "FAFB reuses its existing (already brain-only) profiles. The shipped",
        "VNC scene and `type_profiles` are untouched — the skeleton pages",
        "still use them.",
        "",
        f"**Outputs.** `scenes/profiles_<VOL>.json` gains",
        "`type_profiles_brain` and `type_profiles_brain_meta`;",
        f"`scenes/groups_manifest.json` records the rule. Work renders under",
        f"`data/processed/clock-upstream-group-scenes-brain-{stamp}/` "
        "(ignored).",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/220_upstream_group_scenes.py`. Deck: `221`.",
    ]) + "\n", encoding="utf-8")
    log(f"[220] record: {record}")
    log("[220] ALL GATES GREEN")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--volume", default="all",
                    help="FAFB | MCNS | BANC | all")
    ap.add_argument("--brain-only", action="store_true",
                    help="render only the brain-only per-type profiles for "
                         "the deck's full-mesh pages and patch "
                         "profiles_<VOL>.json; the VNC scenes are untouched")
    args = ap.parse_args()
    vols = list(DATASET) if args.volume == "all" else [args.volume]
    for v in vols:
        if v not in DATASET:
            fail(f"unknown volume {v}")
    if args.brain_only:
        brain_only(vols)
        return
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_root = be.PROCESSED / f"clock-upstream-group-scenes-{stamp}"
    SCENES.mkdir(parents=True, exist_ok=True)
    log(f"[220] upstream group scenes — {datetime.now():%Y-%m-%d %H:%M:%S}")
    merged = SCENES / "groups_manifest.json"
    manifest = {"script": "analysis/220_upstream_group_scenes.py",
                "stamp": stamp, "backend": "VisualizeSkeleton",
                "skeleton_mode": "tube", "brain_mesh": "native",
                "vnc_mesh": VNC_MESH,
                "neuron_alpha": NEURON_ALPHA, "viewport": "1600x900",
                "views": ["front"], "export_scale": 2,
                "mesh_color": {v: P04.rgba(P04.BRAIN_MESH_HEX[v],
                                           P04.mesh_alpha(v)) for v in vols},
                "volumes": {}}
    for vol in vols:
        (tn, tl, tc, skipped, gn, gl, gc, want, an, al, ac,
         hue) = layers_of(vol)
        #: the group and all-types panels are one layer each, drawn per cell so
        #: every type keeps its own colour inside them
        work = work_root / vol
        work.mkdir(parents=True, exist_ok=True)
        log(f"[220] {vol}: {len(tn)} type layers "
            f"[vnc_mesh={VNC_MESH[vol]}] "
            f"({sum(len(x) for x in tl)} neurons) + {len(gn)} group layers"
            + (f"; skipped {len(skipped)} empty" if skipped else ""))
        #: three views: pages 1–2 composite the per-type pictures, and the
        #: all-types page shows front, bottom and left
        types_run = render(vol, "types", tn, tl, tc, work, views=ALL_VIEWS)
        log(f"[220] {vol}/types done in {types_run['seconds']}s")
        groups_run = render(vol, "groups", gn, gl, gc, work,
                            views=PAGE_VIEWS)
        log(f"[220] {vol}/groups done in {groups_run['seconds']}s")
        all_run = render(vol, "all", an, al, ac, work, views=ALL_VIEWS)
        log(f"[220] {vol}/all done in {all_run['seconds']}s "
            f"({', '.join(ALL_VIEWS)})")
        scene = SCENES / f"{vol}_groups.html"
        raw = Path(groups_run["page"])
        # §3: never commit a file over 100 MB — GitHub rejects the push and only
        # a history rewrite gets it out. BANC's tube meshes cross that line, so
        # its scene stays in the ignored work root and the manifest names it.
        if raw.stat().st_size > SHIP_MAX_BYTES:
            if scene.is_file():
                scene.unlink()
            shipped, ship_bytes = str(raw), raw.stat().st_size
            log(f"[220] {vol}: scene {ship_bytes:,} B exceeds the "
                f"{SHIP_MAX_BYTES:,} B ship ceiling — kept at {raw}")
        else:
            shutil.copy2(raw, scene)
            if scene.stat().st_size < 1 << 20:
                fail(f"{vol}: shipped scene only {scene.stat().st_size} B")
            shipped, ship_bytes = str(scene.relative_to(be.PROJECT)), \
                scene.stat().st_size
        rec = {
            "dataset": DATASET[vol], "cells": want,
            "vnc_mesh": VNC_MESH[vol],
            "types_rendered": len(tn), "types_skipped_empty": skipped,
            "scene": shipped,
            "scene_bytes": ship_bytes,
            "scene_sha256": sha256(raw),
            "scene_shipped": shipped == str(scene.relative_to(be.PROJECT)),
            "types_seconds": types_run["seconds"],
            "groups_seconds": groups_run["seconds"],
            "all_seconds": all_run["seconds"],
            "group_profiles": groups_run["profiles"],
            "type_profiles": types_run["profiles"],
            "all_profiles": all_run["profiles"],
            "all_layer": ALL_LAYER, "all_views": all_run["views"],
        }
        (SCENES / f"profiles_{vol}.json").write_text(
            json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        manifest["volumes"][vol] = rec
        total_s = (types_run["seconds"] + groups_run["seconds"]
                   + all_run["seconds"])
        n_prof = (len(tn) * len(ALL_VIEWS) + len(gn) * len(PAGE_VIEWS)
                  + len(an) * len(ALL_VIEWS))
        log(f"[220] {vol}: {shipped} ({ship_bytes:,} B), "
            f"{n_prof} profiles in {total_s:.0f}s")
    if merged.is_file():
        prior = json.loads(merged.read_text(encoding="utf-8"))
        for v, r in prior.get("volumes", {}).items():
            if v not in manifest["volumes"] and (be.PROJECT / r["scene"]).is_file():
                manifest["volumes"][v] = r
                log(f"[220] {v}: kept the earlier volume's record")
    manifest["written_at"] = f"{datetime.now():%Y-%m-%dT%H:%M:%S}"
    (SCENES / "groups_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-group-scenes")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    done = ", ".join(
        f"{v} {r['types_rendered']}+{len(r['group_profiles'])} layers / "
        f"{r['cells']} cells" for v, r in manifest["volumes"].items())
    (record / "record.md").write_text("\n".join([
        f"# 220 — upstream group scenes ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Render the three bilateral upstream groups, and each",
        "type's own cells, through the visualization → skeleton backend.",
        "",
        f"**Result.** {done}. Tube skeletons, native mesh per volume,",
        "synapses skipped, one PNG per layer. The type scene draws one layer "
        "per type in `24.type_color` (front, bottom and left views), so the "
        "deck's pages 1-2 can composite the per-type pictures; the group "
        "scene keeps one layer per group in the group hue (front and "
        "bottom), and the all-types scene is one neutral layer in the three "
        "views.",
        f"Work renders under `data/processed/"
        f"clock-upstream-group-scenes-{stamp}/` (ignored).",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/220_upstream_group_scenes.py`. Deck: `221`.",
    ]) + "\n", encoding="utf-8")
    log(f"[220] record: {record}")
    log("[220] ALL GATES GREEN")


if __name__ == "__main__":
    main()
