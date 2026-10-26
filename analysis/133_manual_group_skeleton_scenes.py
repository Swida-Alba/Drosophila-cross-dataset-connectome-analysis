#!/usr/bin/env python
"""133 — manual-group skeleton scenes (MCNS, FAFB, BANC), legend_mode=tree.

Question
    Visualize the current manual MCNS groups in each dataset with the
    visualization>skeleton backend, using a tree legend: MCNS manual groups,
    filled FAFB groups, filled BANC groups.

Backend
    DROCAT `src/visualize_skeleton.py::VisualizeSkeleton` with
    `legend_mode="tree"`, `skip_synapse=True`, `skeleton_mode="tube"`, native
    brain mesh, one layer per manual group and one colour per group. This is
    the same backend/kwargs pattern as `analysis/40` and the visualization
    skill (`skills/drocat-usage/tabs/visualization.md`).

Inputs
    data/annotations.csv                              MCNS 171 manual group labels
    .../bodyid_jaccard_apdn3_cpdn3ae/manual_group_assignment_filled.csv
                                                       FAFB 169 / BANC 126
    FAFB and BANC reference bodyIds from that assignment.

Outputs
    data/profiling_and_comparison/figures/manual_group_scenes/
        manual_groups_MCNS.html
        manual_groups_FAFB.html
        manual_groups_BANC.html
        README.md
    records/<date>_type_mapper-manual-group-skeleton-scenes/
        scenes_manifest.json, record.md, provenance.json

Gates
    Each dataset has the expected neuron count and no unassigned row; one
    scene HTML per dataset, above 1 MB, containing every active group label;
    the backend visualization manifest records legend_mode=tree when present.
    The scene HTMLs are left out of git (large renders); the record stores
    their sha256 and byte sizes.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
WS = PROJECT / "workspaces/mcns_combined_isolate_20261026"
DATA = WS / "data"
FIG = (PROJECT / "data/profiling_and_comparison/figures"
       / "manual_group_scenes")
FILLED = (PROJECT / "data/profiling_and_comparison/figures"
          / "bodyid_jaccard_apdn3_cpdn3ae/manual_group_assignment_filled.csv")
sys.path.insert(0, str(PROJECT))

import drocat_backend as be  # noqa: E402

GROUP_COLORS = {
    "APDN3a": "#1f77b4", "APDN3b": "#aec7e8", "APDN3c": "#ff7f0e",
    "APDN3d": "#ffbb78", "a1": "#2ca02c", "a2": "#98df8a",
    "ab1": "#d62728", "b1": "#ff9896", "c1": "#9467bd",
    "cd1": "#c5b0d5", "cd2": "#8c564b", "d1": "#e377c2",
    "d2": "#f7b6d2", "e1": "#7f7f7f", "e2": "#bcbd22",
}
NEURON_ALPHA = 0.45
DATASETS = (
    ("MCNS", "MCNS", "male-cns:v1.0", 171),
    ("FAFB", "FAFB", "flywire_FAFB_v783", 169),
    ("BANC", "BANC", "banc_v888", 126),
)


def fail(msg: str):
    raise SystemExit(f"[133 GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_p04():
    spec = importlib.util.spec_from_file_location(
        "p04_for133", be.ANALYSIS / "04_export_clock_profiles.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["p04_for133"] = mod
    spec.loader.exec_module(mod)
    return mod


def read_assignments():
    ann = pd.read_csv(DATA / "annotations.csv", dtype=str,
                      keep_default_na=False)
    filled = pd.read_csv(FILLED, dtype=str, keep_default_na=False)
    group_order = list(dict.fromkeys(ann["user_group"]))
    # MCNS: current manual labels, all 171 cells.
    mcns = ann[["bodyId", "user_group"]].copy()
    mcns["bodyId"] = mcns["bodyId"].str.split("_").str[0]
    mcns["group"] = mcns["user_group"]
    # FAFB/BANC: filled 132 assignment, every row assigned.
    fa = filled[filled["dataset"] == "FAFB"][["bodyId", "manual_group"]].copy()
    fa["group"] = fa["manual_group"]
    ba = filled[filled["dataset"] == "BANCv888"][
        ["bodyId", "manual_group"]].copy()
    ba["group"] = ba["manual_group"]
    return {
        "MCNS": (mcns[["bodyId", "group"]], group_order),
        "FAFB": (fa[["bodyId", "group"]], group_order),
        "BANC": (ba[["bodyId", "group"]], group_order),
    }


def main() -> int:
    assignments = read_assignments()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_root = be.PROJECT / "data/raw/skeleton_profiles" / (
        f"manual-group-scenes-{stamp}")
    work_root.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton
    p04 = load_p04()

    manifest = {
        "stamp": stamp,
        "backend": "visualize_skeleton.VisualizeSkeleton",
        "legend_mode": "tree",
        "neuron_alpha": NEURON_ALPHA,
        "skeleton_mode": "tube",
        "skip_synapse": True,
        "datasets": {},
    }
    for label, theme, dataset, expected in DATASETS:
        frame, group_order = assignments[label]
        if frame["bodyId"].duplicated().any():
            fail(f"{label}: duplicate bodyIds")
        groups = [g for g in group_order
                  if (frame["group"] == g).any()]
        layers = []
        names = []
        colors = []
        for group in groups:
            ids = sorted(frame.loc[frame["group"] == group, "bodyId"])
            if not ids:
                continue
            try:
                layers.append([int(x) for x in ids])
            except ValueError as exc:
                fail(f"{label}/{group}: non-integer bodyId ({exc})")
            names.append(group)
            colors.append(GROUP_COLORS.get(group, "#333333"))
        n_neurons = sum(len(x) for x in layers)
        if n_neurons != expected:
            fail(f"{label}: {n_neurons} neurons, expected {expected}")
        if any(len(x) == 0 for x in layers):
            fail(f"{label}: empty layer")
        work_dir = work_root / label
        work_dir.mkdir(parents=True, exist_ok=True)
        started = time.time()
        print(f"[133] {label}: {len(layers)} groups, {n_neurons} neurons "
              f"({dataset})")
        vs = VisualizeSkeleton(
            dataset=dataset, token="", output_dir=str(work_dir),
            neuron_layers=layers, custom_layer_names=names,
            neuron_colors=colors, legend_mode="tree",
            skip_synapse=True, neuron_alpha=NEURON_ALPHA,
            skeleton_mode="tube", synapse_mode="cone",
            brain_mesh="native",
            brain_mesh_color=p04.rgba(
                p04.BRAIN_MESH_HEX[theme], p04.mesh_alpha(theme)),
            vnc_mesh=False, mesh_roi=[], cache_neurons=True,
            cache_synapses=True, export_views=False, show_fig=False,
            verbose="simple")
        vs.plot_neurons()
        pages = sorted(work_dir.glob("plot-3d_*/*.html"))
        if len(pages) != 1:
            fail(f"{label}: expected one scene HTML, got {pages}")
        page = pages[0]
        text = page.read_text(encoding="utf-8", errors="ignore")
        for group in names:
            if group not in text:
                fail(f"{label}: scene is missing group label {group}")
        vm_paths = sorted(work_dir.glob("plot-3d_*/visualization_manifest.json"))
        if vm_paths:
            vm = json.loads(vm_paths[0].read_text(encoding="utf-8"))
            if vm.get("legend_mode") not in (None, "tree"):
                fail(f"{label}: visualization manifest legend_mode is "
                     f"{vm.get('legend_mode')}")
        dest = FIG / f"manual_groups_{label}.html"
        shutil.copy2(page, dest)
        size = dest.stat().st_size
        if size < 1 << 20:
            fail(f"{label}: scene HTML is only {size} bytes")
        secs = round(time.time() - started, 1)
        manifest["datasets"][label] = {
            "dataset": dataset, "neurons": n_neurons,
            "groups": {g: len(x) for g, x in zip(names, layers)},
            "html": str(dest.relative_to(be.PROJECT)),
            "sha256": sha256(dest), "bytes": size, "seconds": secs,
            "legend_mode": "tree",
            "work_dir": str(work_dir.relative_to(be.PROJECT)),
        }
        print(f"[133] {label}: {dest} ({size:,} bytes, {secs}s)")

    (FIG / "README.md").write_text(
        "# Manual-group skeleton scenes\n\n"
        "Three interactive DROCAT visualization>skeleton scenes, one per "
        "dataset, coloured by the current manual MCNS groups. All use "
        "`legend_mode='tree'`, tube skeletons, native brain mesh, "
        "synapses skipped and neuron alpha "
        f"{NEURON_ALPHA}.\n\n"
        "| scene | neurons | groups |\n"
        "|---|---:|---:|\n"
        + "\n".join(
            f"| `manual_groups_{label}.html` | "
            f"{manifest['datasets'][label]['neurons']} | "
            f"{len(manifest['datasets'][label]['groups'])} |"
            for label in ("MCNS", "FAFB", "BANC"))
        + "\n\n"
        "MCNS uses the current annotation groups; FAFB and BANC use the "
        "filled 132 assignment (FAFB nearest for formerly unmapped cells, "
        "BANC via FAFB-BANC mapper rows). Open the HTML files directly; the "
        "tree legend is the permanent page's collapsible group panel. These "
        "large renders are deliberately left untracked in git; the record "
        "stores their sha256 and sizes.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-manual-group-skeleton-scenes")
    (record / "scenes_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "run_manifest.json").write_text(
        json.dumps({
            "script": "analysis/133_manual_group_skeleton_scenes.py",
            "stamp": stamp,
            "backend": "VisualizeSkeleton",
            "legend_mode": "tree",
            "outputs": {
                label: manifest["datasets"][label]["html"]
                for label in manifest["datasets"]},
            "gates": [
                "expected neuron counts per dataset",
                "one scene HTML above 1 MB per dataset",
                "all active group labels present in each scene",
                "visualization manifest legend_mode tree when present",
            ],
            "caveats": [
                "Scene HTMLs are untracked large renders; sha256 and bytes "
                "are in scenes_manifest.json.",
                "FAFB/BANC groups use the filled 132 assignment.",
                "The tree panel is client-side; headless WebDriver hides it "
                "by design, but it is present in the permanent HTML.",
            ],
        }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[133] record: {record}")
    print("[133] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
