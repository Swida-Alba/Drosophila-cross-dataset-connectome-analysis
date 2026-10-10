#!/usr/bin/env python
"""40: the nine page-4 population panels as rendered HTML scenes — legend mode tree, synapses skipped.

Question
    Page 4's nine panels are PNG overlays that `21.render_overlay` produced with
    `legend_mode='layer'` — the scene HTMLs behind them exist but carry the flat layer legend.
    The user wants the INSPECTABLE versions: the same nine neuron sets, the same per-type colours,
    rendered by the UI's visualization>skeleton backend (`VisualizeSkeleton` — the same class, the
    same kwargs) but with `legend_mode='tree'` and `skip_synapse=True`, saved as HTML files in
    `figures/` so each panel can be opened, rotated and read.

The nine sets (identical to the panels and to `36`'s memberships, same sources, cited)
    page1  claims basis    — `03`'s profile groups: MCNS 204 / FAFB 242 / BANC 198
    page2  roster basis    — `21`'s plated membership CSVs: MCNS 219 / FAFB 242 / BANC 213
    page3  validated basis — the published validated tables by `settled_type`: MCNS 245 / BANC 198
    (FAFB is §0's 242 on every page — the three FAFB panels are the same neuron set; the files
    exist so all nine panels have their own scene, as the user asked.)

Outputs
    `figures/type_mapper-page4-population-scenes/{page1,page2,page3}_{MCNS,FAFB,BANC}.html`
    (9 self-contained scene HTMLs; ~40 MB each — left UNTRACKED on purpose, the record cites their
    sha256. Working directory per scene + neuron_info/viz_layer_info CSVs stay behind in
    `data/raw/skeleton_profiles/type_mapper-population-scenes-<stamp>/`, git-ignored as renders.)
    `records/<date>_<producer>-page4-population-scenes/{scenes_manifest.json, record.md,
    provenance.json}`

Usage: python analysis/40_page4_population_scene_htmls.py [--dry-run] [--only <page>_<VOL> ...]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

GROUPS_JSON = "data/processed/type_mapper-clock_profile_groups.json"
ROWS_219 = "records/2026-10-04_type_mapper-banc-213-pages-banc213/mcns219_rows.csv"
ROWS_213 = "records/2026-10-04_type_mapper-banc-213-pages-banc213/banc213_rows.csv"
MCNS_VALIDATED = "data/clock_validated_expanded/MCNS_validated_245.csv"
BANC_VALIDATED = "data/clock_validated_expanded/BANC_validated_198.csv"
FIG_DIR = be.PROJECT / "figures" / "type_mapper-page4-population-scenes"
NEURON_ALPHA = 0.2  # the overlay pages' own alpha (07/21/28)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def memberships() -> dict[tuple[str, str], tuple[str, dict[str, list[str]]]]:
    """The nine (page, volume) neuron sets — the same sources `36` cited, verbatim."""
    groups = json.loads((be.PROJECT / GROUPS_JSON).read_text(encoding="utf-8"))["groups"]
    types = sorted(groups)
    out: dict[tuple[str, str], tuple[str, dict[str, list[str]]]] = {}
    fafb = {t: sorted(str(b) for b in groups[t]["fafb_bodyIds"]) for t in types}
    for page in ("page1", "page2", "page3"):
        src = ("03's profile groups fafb_bodyIds (§0 population)" if page == "page1"
               else "same §0 population — the FAFB column is page 1's bytes on every page")
        out[(page, "FAFB")] = (src, fafb)
    out[("page1", "MCNS")] = ("03's profile groups, FAFB-to-MCNS claimed_body_ids",
                              {t: sorted(str(b) for b in groups[t]["FAFB-to-MCNS"])
                               for t in types})
    out[("page1", "BANC")] = ("03's profile groups, FAFB-to-BANC claimed_body_ids",
                              {t: sorted(str(b) for b in groups[t]["FAFB-to-BANC"])
                               for t in types})
    r219 = read(ROWS_219)
    m219: dict[str, list[str]] = {}
    for r in r219.itertuples():
        m219.setdefault(r.fafb_row, []).append(r.bodyId)
    out[("page2", "MCNS")] = ("21's plated membership (mcns219_rows.csv, placed by fafb_row)", m219)
    r213 = read(ROWS_213)
    b213: dict[str, list[str]] = {}
    for r in r213.itertuples():
        b213.setdefault(r.fafb_row, []).append(r.bodyId)
    out[("page2", "BANC")] = ("21's plated membership (banc213_rows.csv, placed by fafb_row)", b213)
    v245 = read(MCNS_VALIDATED)
    m245: dict[str, list[str]] = {}
    for r in v245.itertuples():
        m245.setdefault(r.settled_type, []).append(r.bodyId)
    out[("page3", "MCNS")] = ("MCNS_validated_245.csv, placed by settled_type", m245)
    v198 = read(BANC_VALIDATED)
    b198: dict[str, list[str]] = {}
    for r in v198.itertuples():
        b198.setdefault(r.settled_type, []).append(r.bodyId)
    out[("page3", "BANC")] = ("BANC_validated_198.csv, placed by settled_type", b198)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="verify the memberships and print the plan; render nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--only", nargs="*", default=[],
                    help="subset of <page>_<VOL> renders, e.g. page3_BANC")
    args = ap.parse_args()
    print(f"[40] stamp={args.stamp} dry_run={args.dry_run}")

    p04 = load("p04_for40", "04_export_clock_profiles.py")

    members = memberships()
    totals = {k: sum(len(v) for v in m[1].values()) for k, m in members.items()}
    print("[40] the nine sets: " + ", ".join(
        f"{p}_{v}={totals[(p, v)]}" for (p, v) in sorted(totals, key=str)))

    todo = [(p, v) for p in ("page1", "page2", "page3") for v in ("MCNS", "FAFB", "BANC")]
    if args.only:
        todo = [k for k in todo if f"{k[0]}_{k[1]}" in args.only]
        if not todo:
            raise SystemExit(f"[40] --only matched nothing: {args.only}")

    if args.dry_run:
        for (p, v) in todo:
            src, by_type = members[(p, v)]
            print(f"[40] would render {p}_{v} ({totals[(p, v)]} neurons, {len(by_type)} types) "
                  f"— legend_mode='tree', skip_synapse=True, colours per type")
        print("[40] --dry-run: nothing rendered")
        return 0

    work_root = be.PROJECT / "data" / "raw" / "skeleton_profiles" / \
        f"type_mapper-population-scenes-{args.stamp}"
    work_root.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton

    results = {}
    for (page, vol) in todo:
        src, by_type = members[(page, vol)]
        names = [t for t in sorted(by_type) if by_type[t]]
        layers = [[int(b) for b in by_type[t]] for t in names]
        n_neurons = sum(len(l) for l in layers)
        colors = p04.load_palette(names)
        dataset = p04.COLUMN_OF_DATASET[vol][0]
        out_dir = work_root / f"{page}_{vol}"
        out_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        kw = dict(
            dataset=dataset, token="", output_dir=str(out_dir),
            neuron_layers=layers, custom_layer_names=names,
            neuron_colors=[colors[t] for t in names],
            legend_mode="tree", skip_synapse=True,
            skeleton_mode="tube", synapse_mode="cone",
            brain_mesh="native",
            brain_mesh_color=p04.rgba(p04.BRAIN_MESH_HEX[vol], p04.mesh_alpha(vol)),
            vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
            export_views=False, show_fig=False, verbose="simple",
            neuron_alpha=NEURON_ALPHA)
        VisualizeSkeleton(**kw).plot_neurons()
        htmls = sorted(out_dir.glob("plot-3d_*/*.html"))
        if len(htmls) != 1:
            raise SystemExit(f"[40] {page}_{vol}: expected ONE scene html, got {htmls}")
        dest = FIG_DIR / f"{page}_{vol}.html"
        shutil.copy2(htmls[0], dest)
        size = dest.stat().st_size
        if size < 1 << 20:
            raise SystemExit(f"[40] {dest.name} is only {size} bytes -- the scene data did not "
                             "inline; refusing to publish a hollow page")
        secs = round(time.time() - t0, 1)
        results[f"{page}_{vol}"] = {
            "html": str(dest.relative_to(be.PROJECT)), "sha256": sha256(dest),
            "bytes": size, "neurons": n_neurons, "types": len(names),
            "seconds": secs, "source": src,
            "scene_dir": str(out_dir.relative_to(be.PROJECT))}
        print(f"[40] {page}_{vol}: {n_neurons} neurons, {len(names)} types -> "
              f"{dest.name} ({size/1e6:.1f} MB, {secs}s)")

    record = be.new_record(f"{be.PRODUCER}-page4-population-scenes")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "outputs": results,
        "backend": ("the UI's visualization>skeleton backend: VisualizeSkeleton, the same kwargs "
                    "as 21.render_overlay's scene pass except legend_mode='tree' (the overlays "
                    "used 'layer') -- same neuron sets as page 4's nine panels, same per-type "
                    "colours (04's palette), skip_synapse=True, tube mode, native brain mesh at "
                    "the overlay alpha 0.2"),
        "tracked": False,
        "why_untracked": ("nine ~40 MB self-contained HTMLs (~380 MB) are inspection aids, not "
                          "deliverables; the record cites every sha256, and `git add -f` publishes "
                          "any of them on request"),
        "inputs": {GROUPS_JSON: sha256(be.PROJECT / GROUPS_JSON),
                   ROWS_219: sha256(be.PROJECT / ROWS_219),
                   ROWS_213: sha256(be.PROJECT / ROWS_213),
                   MCNS_VALIDATED: sha256(be.PROJECT / MCNS_VALIDATED),
                   BANC_VALIDATED: sha256(be.PROJECT / BANC_VALIDATED)},
        "not_claimed": "an inspection aid for page 4's nine populations; no count, claim or table "
                       "moves",
    }
    (record / "scenes_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[40] {len(results)} scene html(s) -> {FIG_DIR.relative_to(be.PROJECT)} "
          f"| record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
