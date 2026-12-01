#!/usr/bin/env python
"""259 — render the 12-type (500-synapse) profile scenes.

Question
    Render the 12 upstream types above 500 FM-mean synapses through the
    visualization -> skeleton backend, with one scene per volume so every
    per-type profile shares a camera, and a brain-only variant for the
    deck's mesh pages.

Inputs
    data/clock-upstream-2hop/bilateral/selection_500/tables/01_selection.csv
    data/clock-upstream-2hop/bilateral/selection_500/tables/02_membership.csv
    data/clock-upstream-2hop/bilateral/selection_500/tables/06_type_colors.csv

Outputs
    data/clock-upstream-2hop/bilateral/selection_500/scenes/profiles_<VOL>.json
    data/processed/clock-upstream-500-scenes-<stamp>/  (ignored renders)
    records/<date>_type_mapper-clock-upstream-500-scenes/

Rule
    Tube skeletons, native mesh, synapses skipped, 1600x900, front/bottom/
    left. VNC is on for the skeleton-page profiles and off for the
    brain-only mesh profiles (MCNS/BANC); FAFB has no VNC mesh, so its two
    profile sets are the same files. The 12-type layer order is coverage
    rank; types absent from a volume are skipped and counted.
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


def load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m220 = load("m220_259", "220_upstream_group_scenes.py")

BIL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
SEL = BIL / "selection_500"
SCENES = SEL / "scenes"
VOLS = ["FAFB", "MCNS", "BANC"]


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[259 GATE FAIL] {msg}")


def main():
    log(f"[259] 12-type scenes — {datetime.now():%Y-%m-%d %H:%M:%S}")
    SCENES.mkdir(parents=True, exist_ok=True)
    sel = pd.read_csv(SEL / "tables" / "01_selection.csv",
                      dtype={"pre_key": str})
    mem = pd.read_csv(SEL / "tables" / "02_membership.csv",
                      dtype={"pre_key": str, "bodyId_pre": str})
    colors = pd.read_csv(SEL / "tables" / "06_type_colors.csv",
                         dtype={"pre_key": str})
    hue = dict(zip(colors.pre_key, colors.type_color))
    order = list(sel.sort_values("rank_coverage").pre_key)
    if len(order) != 12:
        fail("selection is not 12 types")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_root = be.PROCESSED / f"clock-upstream-500-scenes-{stamp}"
    manifest = {"script": "analysis/259_bilateral_500_scenes.py",
                "stamp": stamp, "views": list(m220.ALL_VIEWS),
                "skeleton_mode": "tube", "viewport": "1600x900",
                "vnc_mesh": {"FAFB": False, "MCNS": True, "BANC": True},
                "volumes": {}}
    for vol in VOLS:
        m = mem[mem.dataset == vol]
        names = [k for k in order if k in set(m.pre_key)]
        layers = [sorted(m.loc[m.pre_key == k, "bodyId_pre"])
                  for k in names]
        if sum(len(x) for x in layers) != m.bodyId_pre.nunique():
            fail(f"{vol}: layers do not partition the membership")
        if not names:
            fail(f"{vol}: no 12-type cells")
        log(f"[259] {vol}: {len(names)} types, "
            f"{sum(len(x) for x in layers)} cells; missing "
            f"{sorted(set(order) - set(names))}")
        work = work_root / vol
        work.mkdir(parents=True, exist_ok=True)
        run = m220.render(vol, "types", names, layers,
                          [hue[k] for k in names], work,
                          views=m220.ALL_VIEWS, vnc=m220.VNC_MESH[vol])
        if vol == "FAFB":
            brain = run
            brain_kind = "types"
        else:
            brain = m220.render(vol, "types_brain", names, layers,
                                [hue[k] for k in names], work,
                                views=m220.ALL_VIEWS, vnc=False)
            brain_kind = "types_brain"
        if set(run["profiles"]) != set(names) or \
                set(brain["profiles"]) != set(names):
            fail(f"{vol}: profile keys do not match the layer names")
        rec = {
            "dataset": m220.DATASET[vol], "cells": int(len(m)),
            "types_rendered": len(names),
            "types_skipped": sorted(set(order) - set(names)),
            "views": list(m220.ALL_VIEWS),
            "vnc_mesh": m220.VNC_MESH[vol],
            "type_profiles": run["profiles"],
            "type_profiles_brain": brain["profiles"],
            "brain_only": (brain_kind == "types_brain"),
            "types_seconds": run["seconds"],
            "brain_seconds": (0.0 if brain is run else brain["seconds"]),
            "scene": run["page"], "brain_scene": brain["page"],
        }
        (SCENES / f"profiles_{vol}.json").write_text(
            json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        manifest["volumes"][vol] = rec
        log(f"[259] {vol}: {len(run['profiles'])} profiles, "
            f"{run['seconds']}s + brain {rec['brain_seconds']}s")
    manifest["written_at"] = f"{datetime.now():%Y-%m-%dT%H:%M:%S}"
    (SCENES / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-500-scenes")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 259 — 12-type 500-synapse scenes "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Render the 12 upstream types above 500 FM-mean",
        "synapses for the deck's new pages.",
        "",
        "**Result.** " + "; ".join(
            f"{v}: {r['types_rendered']} types, {r['cells']} cells, "
            f"VNC={r['vnc_mesh']}, brain-only={r['brain_only']}"
            for v, r in manifest["volumes"].items()) + ".",
        "",
        "One type scene per volume (12 layers, coverage-rank order) so the",
        "profiles share a camera; MCNS/BANC also render a brain-only scene",
        "for the mesh pages. Front/bottom/left, 1600x900, tube skeletons.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/259_bilateral_500_scenes.py`. Deck: `221`.",
    ]) + "\n", encoding="utf-8")
    log(f"[259] record: {record}")
    log("[259] ALL GATES GREEN")


if __name__ == "__main__":
    main()
