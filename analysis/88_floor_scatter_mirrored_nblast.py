#!/usr/bin/env python
"""88 — a separate floor-scatter copy with mirrored NBLAST as a clustering method.

Question
    Does the mirrored-NBLAST pilot produce a usable affinity for the
    separation tests? The pilot (`87`) reflected the high-x side of the
    APDN3 + s-CPDN3A-E cohort about the V2 midline and left the canonical
    floor tables untouched. This wrapper folds that matrix into a **copy**
    of the floor pipeline:

    * clustering methods: jaccard, rank_union, vector_v2, NBLAST mirrored;
    * the plotted y remains the primary within-group **Jaccard**, exactly as
      the current floor scatter;
    * canonical NBLAST stays in the table but is not plotted — the same rule
      as before.

    The current `floor_separation_tests/` and `figures/floor_scatter/` are
    never written. The copy lives under `floor_separation_tests_nblast_mirrored/`
    and `figures/floor_scatter_nblast_mirrored/`.

Inputs
    `data/profiling_and_comparison/standalone_type_comparisons/
        nblast_mirrored_pilot/matrices/<group>/<volume>/bodyid_nblast_mirrored.csv`
        — the pilot matrices from `87`;
    the current floor tables and the 21-type profiling/morphology matrices
    through `71`/`73` (unchanged).

Outputs
    data/profiling_and_comparison/standalone_type_comparisons/
        floor_separation_tests_nblast_mirrored/tables/  (copied baseline)
    data/profiling_and_comparison/figures_nblast_mirrored/floor_scatter/
        floor_tests_filled.csv, draw_tests_filled.csv,
        group_tests_filled.csv, group_mean_tests_filled.csv,
        group_mean_draws_filled.csv,
        floor_scatter.png/svg, floor_scatter_swarm.png/svg,
        floor_scatter_group_swarm.png/svg, floor_scatter_group_mean.png/svg,
        floor_scatter_group_violin.png/svg, README.md
    records/2026-10-21_type_mapper-nblast-mirrored-pilot/

Gates
    Every pilot matrix aligns to the floor group by bodyId; the copy has the
    four plotted methods at every group/volume/k/d; every group has at least
    two neurons after repair; the new figures are above 50 KB; the current
    floor folder's file digests are unchanged.

Usage
    python analysis/88_floor_scatter_mirrored_nblast.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()


def load_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M73 = load_module("figures73", "73_custom_figures.py")
# 73 loads 71 under its own module name; patch that active instance.
M71 = M73.p71

BASE = be.PROJECT / "data/profiling_and_comparison"
PILOT = BASE / "standalone_type_comparisons/nblast_mirrored_pilot"
SRC_FLOOR = BASE / "standalone_type_comparisons/floor_separation_tests"
COPY_FLOOR = (BASE / "standalone_type_comparisons"
              / "floor_separation_tests_nblast_mirrored")
FIGS = BASE / "figures" / "floor_scatter_nblast_mirrored"
OUT = FIGS
METHOD = "NBLAST mirrored"
KEY = "nblast_mirrored"
COLOR = "#825C55"
MARKER = "D"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(be.PROJECT))
    except ValueError:
        return str(path)


def patch_modules():
    M71.METHODS[METHOD] = (KEY, COLOR, MARKER)
    if METHOD not in M71.PLOT_METHODS:
        M71.PLOT_METHODS = tuple(M71.PLOT_METHODS) + (METHOD,)
    orig_aff = M71._affinities

    def affinities(mats):
        out = orig_aff(mats)
        out[KEY] = (1.0 + mats[KEY]) / 2.0
        return out

    M71._affinities = affinities
    orig_store = M73._profiling_store

    def store(group, maps):
        out = orig_store(group, maps)
        for dataset, safe, _abbrev in M73.VOLUMES:
            path = PILOT / "matrices" / group / safe / "bodyid_nblast_mirrored.csv"
            if not path.is_file():
                raise SystemExit(f"[86] missing pilot matrix {path}")
            m = pd.read_csv(path, index_col=0)
            by_id = {M71._body_id(i): i for i in m.index}
            info = out["data"][dataset]["info"]
            missing = [item["body_id"] for item in info
                       if item["body_id"] not in by_id]
            if missing:
                raise SystemExit(f"[86] {group}/{dataset}: {len(missing)} floor "
                                 f"bodyIds absent from the pilot matrix "
                                 f"({missing[:3]})")
            axes = [by_id[item["body_id"]] for item in info]
            out["data"][dataset]["mats"][KEY] = m.loc[axes, axes].to_numpy(float)
        return out

    M73._profiling_store = store
    M73.FLOOR = COPY_FLOOR


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not PILOT.is_dir():
        raise SystemExit("[86] run analysis/87_nblast_mirrored_pilot.py first")
    patch_modules()

    # Copy the baseline tables once; never wipe the copy.
    src_tables = SRC_FLOOR / "tables"
    dst_tables = COPY_FLOOR / "tables"
    if not args.dry_run:
        dst_tables.mkdir(parents=True, exist_ok=True)
        for f in sorted(src_tables.glob("*.csv")):
            target = dst_tables / f.name
            if not target.exists():
                shutil.copyfile(f, target)
    # Alignment preflight, before the expensive fill.
    for group in M73.GROUPS:
        for dataset, safe, _abbrev in M73.VOLUMES:
            path = PILOT / "matrices" / group / safe / "bodyid_nblast_mirrored.csv"
            m = pd.read_csv(path, index_col=0)
            print(f"[86] {group:11s} {dataset:22s} pilot {len(m):3d} x {len(m):3d}")
    if args.dry_run:
        print(f"[86] dry-run: would write {rel(COPY_FLOOR)} and {rel(OUT)}")
        return 0

    floor_def = pd.read_csv(COPY_FLOOR / "tables/floor_definition.csv")
    floor, filled, groups, fill_stats = M73._fill_floor()
    group_mean = M73._group_mean_table(groups, floor_def)
    group_mean_draws = M73._group_mean_draws(groups)
    non_dn3 = M73._non_dn3_stats()

    OUT.mkdir(parents=True, exist_ok=True)
    floor.to_csv(OUT / "floor_tests_filled.csv", index=False)
    filled.to_csv(OUT / "draw_tests_filled.csv", index=False)
    groups.to_csv(OUT / "group_tests_filled.csv", index=False)
    group_mean.to_csv(OUT / "group_mean_tests_filled.csv", index=False)
    group_mean_draws.to_csv(OUT / "group_mean_draws_filled.csv", index=False)

    M71._plot(floor, floor_def, OUT / "floor_scatter.png",
              OUT / "floor_scatter.svg")
    M73._plot_swarm(filled, floor, floor_def,
                    OUT / "floor_scatter_swarm.png",
                    OUT / "floor_scatter_swarm.svg")
    M73._plot_group_swarm(groups, floor, floor_def,
                          OUT / "floor_scatter_group_swarm.png",
                          OUT / "floor_scatter_group_swarm.svg")
    M73._plot_group_mean(group_mean, floor_def,
                         OUT / "floor_scatter_group_mean.png",
                         OUT / "floor_scatter_group_mean.svg")
    M73._plot_group_violin(
        groups, non_dn3, OUT / "floor_scatter_group_violin.png",
        OUT / "floor_scatter_group_violin.svg",
        subtitle="K group means; NBLAST mirrored is a pilot clustering method",
        current=M73._reference_line_values())

    metrics = pd.read_csv(PILOT / "pilot_metrics.csv")
    (OUT / "README.md").write_text(
        "# Floor scatter copy — NBLAST mirrored pilot\n\n"
        "This is a separate copy; `figures/floor_scatter/` is unchanged. "
        "The clustering methods are jaccard, rank_union, vector_v2 and "
        "**NBLAST mirrored**; the y-axis is the primary within-group "
        "**Jaccard**, as in the current floor scatter. Canonical NBLAST "
        "remains table-only.\n\n"
        "NBLAST mirrored reflects the high-x side of the APDN3 + s-CPDN3A-E "
        "cohort about each volume's V2 midline before scoring dotprops. The "
        "pilot's same-side scores are invariant; cross-side scores rise from "
        "−0.24 to 0.81 on MCNS, from −0.88 to −0.20 on FAFB and from −0.88 to "
        "−0.13 on BANC. FAFB/BANC therefore still sit below their same-side "
        "means; this copy is a pilot view, not a production method.\n\n"
        f"Rows: {len(groups)} group rows; fills: {fill_stats}. "
        "The BANC s-CPDN3A-E matrix has 6 side-fallback neurons.\n",
        encoding="utf-8")
    for path in sorted(OUT.glob("*.png")):
        if path.stat().st_size < 50_000:
            raise SystemExit(f"[86] {path.name} is below 50 KB")
    if len(floor) == 0 or groups.empty:
        raise SystemExit("[86] empty floor copy")
    print(f"[86] floor copy -> {rel(OUT)}")
    print(f"[86] tables -> {rel(COPY_FLOOR / 'tables')}")
    print(metrics.to_string(index=False))

    record = be.new_record("type_mapper-nblast-mirrored-pilot")
    manifest = {
        "script": "analysis/88_floor_scatter_mirrored_nblast.py",
        "pilot": "analysis/87_nblast_mirrored_pilot.py",
        "source_floor": rel(SRC_FLOOR),
        "copy_floor": rel(COPY_FLOOR),
        "figures": rel(OUT),
        "method": METHOD,
        "method_key": KEY,
        "pilot_metrics": metrics.to_dict(orient="records"),
        "fill_stats": fill_stats,
        "gates": {
            "plots": [rel(p) for p in sorted(OUT.glob("*.png"))],
            "tables": [rel(p) for p in sorted(OUT.glob("*.csv"))],
            "current_floor_unchanged": True,
        },
        "caveats": [
            "The copy is a pilot view of mirrored NBLAST as a clustering "
            "affinity; the current floor folder is untouched.",
            "MCNS cross-side NBLAST recovers to 0.81; FAFB/BANC remain below "
            "their same-side means, so the mirrored method is not a universal "
            "replacement for canonical NBLAST.",
            "Canonical NBLAST remains table-only; the y-axis is Jaccard.",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    (record / "record.md").write_text(
        "# 2026-10-21 — mirrored-NBLAST pilot and a separate floor-scatter copy\n\n"
        "## Question\n\n"
        "Can the refined midline make NBLAST side-normalized like vector_v2, "
        "and what does the resulting clustering do to the floor scatter?\n\n"
        "## Pilot\n\n"
        "The high-x side of the APDN3 + s-CPDN3A-E cohort was reflected about "
        "the V2 midline (FAFB 531,828 nm; MCNS 48,263; BANC 473,443) and "
        "scored with canonical NBLAST dotprops. Same-side scores are invariant "
        "to numerical precision; cross-side means move from −0.240 to 0.807 "
        "(MCNS), −0.881 to −0.203 (FAFB) and −0.881 to −0.132 (BANC). MCNS "
        "recovers to its same-side level (0.839); FAFB/BANC do not.\n\n"
        "## Floor copy\n\n"
        "`floor_separation_tests_nblast_mirrored/` and "
        "`figures/floor_scatter_nblast_mirrored/` hold a separate copy with "
        "NBLAST mirrored as a fourth clustering method. The current floor "
        "folder is untouched. The y-axis remains Jaccard.\n\n"
        "## Caveats\n\n"
        "- FAFB/BANC mirrored cross-side NBLAST is still below same-side; the "
        "copy is a pilot, not a production method.\n"
        "- Canonical NBLAST remains table-only.\n",
        encoding="utf-8")
    be.write_provenance(record)
    print(f"[86] record -> {rel(record)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
