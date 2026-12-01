#!/usr/bin/env python
"""308 — GNG distribution of pre- and postsynaptic sites for PRW041 and SMP582.

Question
    PRW041 and SMP582 have neurites arborizing the gnathal ganglion (GNG).
    Are their inputs mainly received in GNG? For every annotated cell in
    MCNS and FAFB, count presynaptic and postsynaptic sites by region.

Inputs
    DROCAT datasets/flywire_FAFB_v783/flywire_FAFB_v783_synapse_table.parquet
    DROCAT datasets/flywire_FAFB_v783/flywire_FAFB_v783_allneurons_neuron_df.parquet
    DROCAT cache/flywire_FAFB_v783/meshes_transformed/FLYWIRE/*.json
    DROCAT datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv
    DROCAT datasets/male-cns_v1_0/male-cns_v1_0_allneurons_roi_count_df.parquet
    data/clock-upstream-2hop/bilateral-upstream-300synpases/tables/12_bilateral_cell_population.csv

Outputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/gng_site_distribution/
      README.md
      tables/01_cell_site_counts.csv
      tables/02_type_site_summary.csv
      tables/03_site_distribution_by_region.csv
      tables/04_fafb_fine_roi_distribution.csv
      tables/05_mcns_fine_roi_rows.csv
      figures/fig1_gng_site_share.png|svg
      manifest.json
    records/2026-11-18_type_mapper-gng-site-distribution/

Rule
    FAFB: one row per synapse; presynaptic sites use pre_x/y/z and
    postsynaptic sites use post_x/y/z. ROI labels come from the
    FLYWIRE-transformed meshes; GNG is the `GNG` mesh. FAFB PRW041 is the
    native type CB1230, the FAFB side of the PRW041(CB1230) key.
    MCNS: pre/post are the ROI table's site counts; GNG is a child of
    CentralBrain, so central brain excluding GNG is CentralBrain - GNG.
    All annotated cells of each type are reported, with the 300-lane
    strict-bilateral subset as a second scope where it differs.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import open3d as o3d
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT
BIL = ROOT / "data" / "clock-upstream-2hop" / "bilateral"
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
OUT = LANE / "gng_site_distribution"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = ROOT / "records" / "2026-11-18_type_mapper-gng-site-distribution"

FAFB_DS = "flywire_FAFB_v783"
MCNS_DS = "male-cns_v1_0"
FAFB = be.DATASETS / FAFB_DS
MCNS = be.DATASETS / MCNS_DS
MESH_DIR = be.CACHE / FAFB_DS / "meshes_transformed" / "FLYWIRE"
POP = LANE / "tables" / "12_bilateral_cell_population.csv"

VOLUMES = ("FAFB", "MCNS")
TYPES = {
    "PRW041": {"FAFB": "CB1230", "MCNS": "PRW041"},
    "SMP582": {"FAFB": "SMP582", "MCNS": "SMP582"},
}
GNG = "GNG"
CENTRAL = "C_e_n_t_r_a_lB_r_a_i_n"
MESH_SKIP = {CENTRAL, "CBNOGNG"}
PARENT_MCNS_ROIS = {"CentralBrain", "CentralBrain-unspecified", "NotPrimary"}
OPTIC_PREFIXES = ("ME", "LO", "LOP", "AME", "LA")
VALIDATION_CELL = "720575940617787963"  # FAFB CB0587, a GNG-heavy landmark


def log(*args):
    print(*args, flush=True)


def fail(message: str):
    raise SystemExit(f"[308 GATE FAIL] {message}")


def short_side(value) -> str:
    text = str(value or "").strip().lower()
    if text.startswith("l"):
        return "L"
    if text.startswith("r"):
        return "R"
    return ""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_scene(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    vertices = np.asarray(data["vertices"], dtype=float)
    faces = np.asarray(data["faces"], dtype=np.int32)
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(
        o3d.t.geometry.TriangleMesh.from_legacy(
            o3d.geometry.TriangleMesh(
                o3d.utility.Vector3dVector(vertices),
                o3d.utility.Vector3iVector(faces),
            )
        )
    )
    lo = vertices.min(0)
    hi = vertices.max(0)
    return scene, lo, hi, float(np.prod(hi - lo))


def inside(scene, lo, hi, points: np.ndarray) -> np.ndarray:
    result = np.zeros(len(points), dtype=bool)
    if not len(points):
        return result
    candidate = ((points >= lo) & (points <= hi)).all(axis=1)
    if candidate.any():
        tensor = o3d.core.Tensor(
            points[candidate].astype(np.float32, copy=False),
            dtype=o3d.core.Dtype.Float32,
        )
        result[candidate] = (
            scene.compute_occupancy(tensor).numpy().astype(bool)
        )
    return result


def load_meshes():
    names = sorted(path.stem for path in MESH_DIR.glob("*.json"))
    if GNG not in names:
        fail(f"GNG mesh missing from {MESH_DIR}")
    if CENTRAL not in names:
        fail(f"central-brain mesh missing from {MESH_DIR}")
    gng_scene, gng_lo, gng_hi, _ = load_scene(MESH_DIR / f"{GNG}.json")
    central_scene, central_lo, central_hi, _ = load_scene(
        MESH_DIR / f"{CENTRAL}.json"
    )
    fine = []
    for name in names:
        if name in MESH_SKIP or name == GNG:
            continue
        scene, lo, hi, bbox_volume = load_scene(MESH_DIR / f"{name}.json")
        fine.append({
            "name": name,
            "scene": scene,
            "lo": lo,
            "hi": hi,
            "bbox_volume": bbox_volume,
        })
    fine.sort(key=lambda item: item["bbox_volume"])
    return {
        "gng": (gng_scene, gng_lo, gng_hi),
        "central": (central_scene, central_lo, central_hi),
        "fine": fine,
    }


def classify_fafb(points: np.ndarray, meshes):
    gng_scene, gng_lo, gng_hi = meshes["gng"]
    central_scene, central_lo, central_hi = meshes["central"]
    gng = inside(gng_scene, gng_lo, gng_hi, points)
    central = inside(central_scene, central_lo, central_hi, points)
    fine = meshes["fine"]
    hits = np.column_stack([
        inside(item["scene"], item["lo"], item["hi"], points)
        for item in fine
    ]) if fine else np.zeros((len(points), 0), dtype=bool)

    labels = np.full(len(points), "outside_central_brain", dtype=object)
    labels[central] = "central_brain_unnamed"
    chosen = np.full(len(points), -1, dtype=int)
    for index in range(hits.shape[1]):
        mask = hits[:, index] & (chosen < 0)
        chosen[mask] = index
    has_fine = chosen >= 0
    labels[has_fine] = [fine[index]["name"] for index in chosen[has_fine]]
    labels[gng] = GNG
    in_central = central | gng
    return labels, in_central


def fafb_group(label: str) -> str:
    if label == GNG:
        return GNG
    if label == "central_brain_unnamed":
        return "central_brain_unnamed"
    if label == "outside_central_brain":
        return "outside_central_brain"
    if label.startswith("PRW"):
        return "PRW"
    if label.startswith("SMP"):
        return "SMP"
    if label.startswith("FLA"):
        return "FLA"
    return "other_named"


def is_optic_label(label: str) -> bool:
    return label.startswith(OPTIC_PREFIXES)


def top_label(labels: np.ndarray) -> str:
    if not len(labels):
        return ""
    values, counts = np.unique(labels, return_counts=True)
    return str(values[int(np.argmax(counts))])


def fafb_cell_table() -> pd.DataFrame:
    path = FAFB / f"{FAFB_DS}_allneurons_neuron_df.parquet"
    columns = ["bodyId", "type", "instance", "hemisphere"]
    index = pl.read_parquet(path, columns=columns).with_columns(
        pl.col("bodyId").cast(pl.Utf8)
    )
    rows = []
    for key_type, natives in TYPES.items():
        native = natives["FAFB"]
        subset = index.filter(pl.col("type") == native)
        if subset.height == 0:
            fail(f"FAFB has no cells for native type {native}")
        for row in subset.iter_rows(named=True):
            rows.append({
                "volume": "FAFB",
                "key_type": key_type,
                "native_type": native,
                "bodyId": str(row["bodyId"]),
                "instance": row["instance"] or "",
                "side": short_side(row["hemisphere"]),
            })
    return pd.DataFrame(rows)


def mcns_cell_table() -> pd.DataFrame:
    path = MCNS / f"{MCNS_DS}_allneurons_neuron_df.csv"
    index = pl.read_csv(path, infer_schema_length=10000).with_columns(
        pl.col("bodyId").cast(pl.Utf8)
    )
    rows = []
    for key_type, natives in TYPES.items():
        native = natives["MCNS"]
        subset = index.filter(pl.col("type") == native)
        if subset.height == 0:
            fail(f"MCNS has no cells for native type {native}")
        for row in subset.iter_rows(named=True):
            rows.append({
                "volume": "MCNS",
                "key_type": key_type,
                "native_type": native,
                "bodyId": str(row["bodyId"]),
                "instance": row["instance"] or "",
                "side": short_side(row.get("somaSide") or row.get("somaLocation")),
            })
    return pd.DataFrame(rows)


def strict_ids() -> dict:
    pop = pd.read_csv(POP, dtype={"bodyId_pre": str, "pre_key": str})
    pop = pop[pop.dataset.isin(VOLUMES)]
    out = {}
    for volume in VOLUMES:
        for key_type in TYPES:
            values = pop[
                (pop.dataset == volume) & (pop.pre_key == key_type)
            ].bodyId_pre.astype(str).tolist()
            out[(volume, key_type)] = set(values)
    return out


def fafb_sites(cells: pd.DataFrame, meshes) -> tuple[pd.DataFrame, pd.DataFrame]:
    synapse_path = FAFB / f"{FAFB_DS}_synapse_table.parquet"
    schema = pl.scan_parquet(synapse_path).collect_schema().names()
    pre_id = next(name for name in schema if name.startswith("pre_root_id"))
    post_id = next(name for name in schema if name.startswith("post_root_id"))
    ids = cells.bodyId.tolist()
    frame = (
        pl.scan_parquet(synapse_path)
        .filter(
            pl.col(pre_id).is_in(ids) | pl.col(post_id).is_in(ids)
        )
        .collect()
    )
    site_rows = []
    cell_rows = []
    for row in cells.itertuples(index=False):
        body_id = row.bodyId
        pre = frame.filter(pl.col(pre_id) == body_id)
        post = frame.filter(pl.col(post_id) == body_id)
        for direction, sub, coordinate_columns in (
            ("pre", pre, ["pre_x", "pre_y", "pre_z"]),
            ("post", post, ["post_x", "post_y", "post_z"]),
        ):
            points = sub.select(coordinate_columns).to_numpy()
            labels, in_central = classify_fafb(points, meshes)
            groups = np.asarray([fafb_group(label) for label in labels])
            site_rows.append(pd.DataFrame({
                "volume": "FAFB",
                "key_type": row.key_type,
                "native_type": row.native_type,
                "bodyId": body_id,
                "direction": direction,
                "label": labels,
                "group": groups,
                "in_central": in_central,
            }))
            if direction == "pre":
                pre_labels = labels
            else:
                post_labels = labels
        cell_rows.append({
            "volume": "FAFB",
            "key_type": row.key_type,
            "native_type": row.native_type,
            "bodyId": body_id,
            "instance": row.instance,
            "side": row.side,
            "n_pre_sites": int(pre.height),
            "n_post_sites": int(post.height),
            "gng_pre_sites": int((pre_labels == GNG).sum()),
            "gng_post_sites": int((post_labels == GNG).sum()),
            "top_pre_roi": top_label(pre_labels),
            "top_post_roi": top_label(post_labels),
        })
    sites = pd.concat(site_rows, ignore_index=True)
    cell_counts = pd.DataFrame(cell_rows)
    for direction, total_col, gng_col in (
        ("pre", "n_pre_sites", "gng_pre_sites"),
        ("post", "n_post_sites", "gng_post_sites"),
    ):
        counted = sites[sites.direction == direction].groupby(
            "bodyId", sort=False
        ).size()
        for row in cell_counts.itertuples(index=False):
            if int(counted.loc[row.bodyId]) != getattr(row, total_col):
                fail(f"FAFB {direction} site count changed for {row.bodyId}")
    return sites, cell_counts


def validate_fafb_gng(meshes):
    synapse_path = FAFB / f"{FAFB_DS}_synapse_table.parquet"
    schema = pl.scan_parquet(synapse_path).collect_schema().names()
    pre_id = next(name for name in schema if name.startswith("pre_root_id"))
    post_id = next(name for name in schema if name.startswith("post_root_id"))
    frame = (
        pl.scan_parquet(synapse_path)
        .filter(
            (pl.col(pre_id) == VALIDATION_CELL)
            | (pl.col(post_id) == VALIDATION_CELL)
        )
        .collect()
    )
    gng_scene, gng_lo, gng_hi = meshes["gng"]
    for direction, mask, columns in (
        ("pre", pl.col(pre_id) == VALIDATION_CELL,
         ["pre_x", "pre_y", "pre_z"]),
        ("post", pl.col(post_id) == VALIDATION_CELL,
         ["post_x", "post_y", "post_z"]),
    ):
        points = frame.filter(mask).select(columns).to_numpy()
        share = inside(gng_scene, gng_lo, gng_hi, points).mean()
        if share < 0.5:
            fail(
                f"FAFB GNG mesh validation failed for {VALIDATION_CELL} "
                f"{direction}: {share:.3f} inside"
            )
        log(f"[308] FAFB GNG landmark {VALIDATION_CELL} {direction}: "
            f"{share:.1%} inside")


def mcns_tables(cells: pd.DataFrame):
    roi_path = MCNS / f"{MCNS_DS}_allneurons_roi_count_df.parquet"
    roi = pl.read_parquet(roi_path).with_columns(
        pl.col("bodyId").cast(pl.Utf8)
    )
    index = pl.read_csv(
        MCNS / f"{MCNS_DS}_allneurons_neuron_df.csv",
        infer_schema_length=10000,
    ).with_columns(pl.col("bodyId").cast(pl.Utf8))
    cell_rows = []
    region_rows = []
    fine_rows = []
    for row in cells.itertuples(index=False):
        body_id = row.bodyId
        totals = index.filter(pl.col("bodyId") == body_id)
        if totals.height != 1:
            fail(f"MCNS total row missing for {body_id}")
        total_pre = int(totals["pre"][0] or 0)
        total_post = int(totals["post"][0] or 0)
        subset = roi.filter(pl.col("bodyId") == body_id)
        counts = {
            item["roi"]: (int(item["pre"]), int(item["post"]))
            for item in subset.iter_rows(named=True)
        }
        if "CentralBrain" not in counts:
            fail(f"MCNS CentralBrain row missing for {body_id}")
        cb_pre, cb_post = counts["CentralBrain"]
        if cb_pre != total_pre or cb_post != total_post:
            fail(
                f"MCNS CentralBrain != neuron total for {body_id}: "
                f"{cb_pre}/{cb_post} vs {total_pre}/{total_post}"
            )
        gng_pre, gng_post = counts.get(GNG, (0, 0))
        if gng_pre > cb_pre or gng_post > cb_post:
            fail(f"MCNS GNG exceeds CentralBrain for {body_id}")
        optic_pre = sum(counts.get(name, (0, 0))[0]
                        for name in ("Optic(L)", "Optic(R)"))
        optic_post = sum(counts.get(name, (0, 0))[1]
                         for name in ("Optic(L)", "Optic(R)"))
        vnc_pre, vnc_post = counts.get("VNC", (0, 0))
        other_pre = total_pre - cb_pre - optic_pre - vnc_pre
        other_post = total_post - cb_post - optic_post - vnc_post
        if other_pre < 0 or other_post < 0:
            fail(f"MCNS top-level ROI partition is negative for {body_id}")
        fine = subset.filter(~pl.col("roi").is_in(PARENT_MCNS_ROIS)).sort(
            "post", descending=True
        )
        top_pre = subset.filter(
            ~pl.col("roi").is_in(PARENT_MCNS_ROIS)
        ).sort("pre", descending=True)
        top_post = fine
        cell_rows.append({
            "volume": "MCNS",
            "key_type": row.key_type,
            "native_type": row.native_type,
            "bodyId": body_id,
            "instance": row.instance,
            "side": row.side,
            "n_pre_sites": total_pre,
            "n_post_sites": total_post,
            "gng_pre_sites": gng_pre,
            "gng_post_sites": gng_post,
            "top_pre_roi": top_pre["roi"][0] if top_pre.height else "",
            "top_post_roi": top_post["roi"][0] if top_post.height else "",
        })
        region_rows.append({
            "volume": "MCNS",
            "key_type": row.key_type,
            "native_type": row.native_type,
            "bodyId": body_id,
            "total_pre": total_pre,
            "total_post": total_post,
            "gng_pre": gng_pre,
            "gng_post": gng_post,
            "central_rest_pre": cb_pre - gng_pre,
            "central_rest_post": cb_post - gng_post,
            "optic_pre": optic_pre,
            "optic_post": optic_post,
            "vnc_pre": vnc_pre,
            "vnc_post": vnc_post,
            "other_pre": other_pre,
            "other_post": other_post,
        })
        for item in subset.iter_rows(named=True):
            fine_rows.append({
                "volume": "MCNS",
                "key_type": row.key_type,
                "bodyId": body_id,
                "roi": item["roi"],
                "pre": int(item["pre"]),
                "post": int(item["post"]),
                "hierarchical_or_overlapping": (
                    "yes; not additive across rows"
                ),
            })
    return pd.DataFrame(cell_rows), pd.DataFrame(region_rows), pd.DataFrame(fine_rows)


def fafb_region_tables(sites: pd.DataFrame):
    coarse_rows = []
    fine_rows = []
    for (key_type, direction), subset in sites.groupby(
        ["key_type", "direction"], sort=False
    ):
        total = len(subset)
        gng = int((subset.group == GNG).sum())
        central_rest = int(
            (subset.in_central & (subset.group != GNG)).sum()
        )
        optic = int(subset.label.map(is_optic_label).sum())
        if optic:
            central_rest -= optic
        outside = int((~subset.in_central).sum())
        coarse = {
            GNG: gng,
            "central_brain_excluding_GNG": central_rest,
            "optic_lobe": optic,
            "VNC": 0,
            "outside_central_brain": outside,
        }
        if sum(coarse.values()) != total:
            fail(
                f"FAFB coarse partition does not sum for {key_type} "
                f"{direction}: {sum(coarse.values())} vs {total}"
            )
        counts = subset.group.value_counts()
        fine = {
            GNG: int(counts.get(GNG, 0)),
            "PRW": int(counts.get("PRW", 0)),
            "SMP": int(counts.get("SMP", 0)),
            "FLA": int(counts.get("FLA", 0)),
            "other_named": int(counts.get("other_named", 0)),
            "central_brain_unnamed": int(
                counts.get("central_brain_unnamed", 0)
            ),
            "outside_central_brain": int(
                counts.get("outside_central_brain", 0)
            ),
        }
        if sum(fine.values()) != total:
            fail(
                f"FAFB fine partition does not sum for {key_type} "
                f"{direction}: {sum(fine.values())} vs {total}"
            )
        for region, value in coarse.items():
            coarse_rows.append({
                "volume": "FAFB",
                "key_type": key_type,
                "native_type": TYPES[key_type]["FAFB"],
                "direction": direction,
                "region": region,
                "n_sites": value,
                "total_sites": total,
                "share": value / total if total else None,
            })
        for region, value in fine.items():
            fine_rows.append({
                "volume": "FAFB",
                "key_type": key_type,
                "native_type": TYPES[key_type]["FAFB"],
                "direction": direction,
                "region": region,
                "n_sites": value,
                "total_sites": total,
                "share": value / total if total else None,
            })
    return pd.DataFrame(coarse_rows), pd.DataFrame(fine_rows)


def mcns_region_table(regions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key_type, subset in regions.groupby("key_type", sort=False):
        for direction in ("pre", "post"):
            total = int(subset[f"total_{direction}"].sum())
            values = {
                GNG: int(subset[f"gng_{direction}"].sum()),
                "central_brain_excluding_GNG": int(
                    subset[f"central_rest_{direction}"].sum()
                ),
                "optic_lobe": int(subset[f"optic_{direction}"].sum()),
                "VNC": int(subset[f"vnc_{direction}"].sum()),
                "outside_central_brain": int(
                    subset[f"other_{direction}"].sum()
                ),
            }
            if sum(values.values()) != total:
                fail(
                    f"MCNS partition does not sum for {key_type} "
                    f"{direction}: {sum(values.values())} vs {total}"
                )
            for region, value in values.items():
                rows.append({
                    "volume": "MCNS",
                    "key_type": key_type,
                    "native_type": TYPES[key_type]["MCNS"],
                    "direction": direction,
                    "region": region,
                    "n_sites": value,
                    "total_sites": total,
                    "share": value / total if total else None,
                })
    return pd.DataFrame(rows)


def summary_table(
    fafb_cells: pd.DataFrame,
    fafb_sites: pd.DataFrame,
    mcns_cells: pd.DataFrame,
    mcns_regions: pd.DataFrame,
    strict: dict,
    fafb_regions: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for volume in VOLUMES:
        cells = fafb_cells if volume == "FAFB" else mcns_cells
        for key_type in TYPES:
            for scope in ("all_annotated_cells", "300_strict_bilateral"):
                subset_ids = (
                    set(cells[cells.key_type == key_type].bodyId)
                    if scope == "all_annotated_cells"
                    else strict[(volume, key_type)]
                )
                if not subset_ids:
                    continue
                cell_part = cells[
                    (cells.key_type == key_type)
                    & (cells.bodyId.isin(subset_ids))
                ]
                if volume == "FAFB":
                    sites = fafb_sites[
                        (fafb_sites.key_type == key_type)
                        & (fafb_sites.bodyId.isin(subset_ids))
                    ]
                    pre = sites[sites.direction == "pre"]
                    post = sites[sites.direction == "post"]
                    n_pre, n_post = len(pre), len(post)
                    gng_pre = int((pre.group == GNG).sum())
                    gng_post = int((post.group == GNG).sum())
                    named = {GNG, "PRW", "SMP", "FLA", "other_named"}
                    pre_named = pre[pre.group.isin(named)]
                    post_named = post[post.group.isin(named)]
                    top_pre = (
                        top_label(pre_named.group.to_numpy())
                        if len(pre_named) else "central_brain_unnamed"
                    )
                    top_post = (
                        top_label(post_named.group.to_numpy())
                        if len(post_named) else "central_brain_unnamed"
                    )
                    basis = "mesh family"
                else:
                    part = mcns_regions[
                        (mcns_regions.key_type == key_type)
                        & (mcns_regions.bodyId.isin(subset_ids))
                    ]
                    n_pre = int(part.total_pre.sum())
                    n_post = int(part.total_post.sum())
                    gng_pre = int(part.gng_pre.sum())
                    gng_post = int(part.gng_post.sum())
                    top_pre = (
                        cell_part.sort_values("n_pre_sites", ascending=False)
                        .top_pre_roi.iloc[0]
                    )
                    top_post = (
                        cell_part.sort_values("n_post_sites", ascending=False)
                        .top_post_roi.iloc[0]
                    )
                    basis = "ROI-table row (overlapping)"
                rows.append({
                    "volume": volume,
                    "key_type": key_type,
                    "native_type": TYPES[key_type][volume],
                    "scope": scope,
                    "n_cells": len(subset_ids),
                    "n_pre_sites": n_pre,
                    "n_post_sites": n_post,
                    "gng_pre_sites": gng_pre,
                    "gng_post_sites": gng_post,
                    "gng_pre_share": gng_pre / n_pre if n_pre else None,
                    "gng_post_share": gng_post / n_post if n_post else None,
                    "top_pre_region": top_pre,
                    "top_post_region": top_post,
                    "top_region_basis": basis,
                })
    return pd.DataFrame(rows)


def cell_output(
    fafb_cells: pd.DataFrame,
    mcns_cells: pd.DataFrame,
    strict: dict,
) -> pd.DataFrame:
    cells = pd.concat([fafb_cells, mcns_cells], ignore_index=True)
    cells["in_300_strict_bilateral"] = [
        (row.volume, row.bodyId) in {
            (volume, body_id)
            for (volume, key), ids in strict.items() if key == row.key_type
            for body_id in ids
        }
        for row in cells.itertuples(index=False)
    ]
    cells["gng_pre_share"] = (
        cells.gng_pre_sites / cells.n_pre_sites.replace(0, np.nan)
    )
    cells["gng_post_share"] = (
        cells.gng_post_sites / cells.n_post_sites.replace(0, np.nan)
    )
    return cells


def plot_summary(summary: pd.DataFrame):
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "font.size": 8,
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
        "axes.facecolor": "white",
        "figure.facecolor": "white",
    })
    data = summary[summary.scope == "all_annotated_cells"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
    colors = {"pre": "#7F7F7F", "post": "#1F77B4"}
    for ax, volume in zip(axes, VOLUMES):
        part = data[data.volume == volume]
        keys = [key for key in TYPES if key in set(part.key_type)]
        x = np.arange(len(keys))
        width = 0.36
        for offset, direction, column in (
            (-width / 2, "pre", "gng_pre_share"),
            (width / 2, "post", "gng_post_share"),
        ):
            values = [
                float(part[part.key_type == key][column].iloc[0]) * 100
                for key in keys
            ]
            bars = ax.bar(
                x + offset, values, width=width, color=colors[direction],
                edgecolor="none", label=direction,
            )
            for bar, key in zip(bars, keys):
                value = float(part[part.key_type == key][column].iloc[0]) * 100
                total = int(
                    part[part.key_type == key][
                        "n_post_sites" if direction == "post"
                        else "n_pre_sites"
                    ].iloc[0]
                )
                count = int(
                    part[part.key_type == key][
                        "gng_post_sites" if direction == "post"
                        else "gng_pre_sites"
                    ].iloc[0]
                )
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    max(value, 0.06) + 0.04,
                    f"{count}/{total:,}",
                    ha="center", va="bottom", fontsize=5.5,
                )
        labels = [
            key + (f" ({TYPES[key][volume]})"
                   if TYPES[key][volume] != key else "")
            for key in keys
        ]
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=7)
        ax.set_ylim(0, 3.0)
        ax.set_yticks([0, 1, 2, 3])
        ax.set_title(volume, fontsize=9)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", bottom=True, labelbottom=True)
        ax.tick_params(axis="y", left=True)
    axes[0].set_ylabel("GNG share of sites (%)")
    axes[1].legend(
        ["presynaptic", "postsynaptic"], frameon=False, fontsize=6,
        loc="upper right",
    )
    fig.suptitle(
        "GNG is a minor compartment for both types; post = input",
        fontsize=9, y=1.02,
    )
    fig.text(
        0.01, -0.02,
        "All annotated cells. FAFB PRW041 is native CB1230; "
        "MCNS PRW041 is native PRW041.",
        fontsize=5.5, ha="left", va="top",
    )
    fig.subplots_adjust(left=0.09, right=0.99, bottom=0.20, top=0.84,
                        wspace=0.18)
    base = FIGURES / "fig1_gng_site_share"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def readme_text(summary: pd.DataFrame, cell_counts: pd.DataFrame) -> str:
    all_cells = summary[summary.scope == "all_annotated_cells"]
    strict = summary[summary.scope == "300_strict_bilateral"]
    lines = [
        "# GNG pre- and postsynaptic site distribution — PRW041 and SMP582",
        "",
        "Question: do PRW041 and SMP582 receive most of their input in the",
        "gnathal ganglion (GNG)? Every annotated cell in MCNS and FAFB is",
        "counted; the 300-lane strict-bilateral subset is reported separately.",
        "",
        "## Answer",
        "",
        "No. GNG carries only a small minority of the postsynaptic (input)",
        "sites in both volumes. PRW041 has a small input-biased GNG arbor",
        "(post > pre); SMP582 has no GNG sites at all in either volume.",
        "",
        "Within GNG, PRW041 sites are overwhelmingly postsynaptic: 21/22",
        "in FAFB and 63/64 in MCNS. The small GNG branch is input-biased;",
        "it is simply not where most input arrives.",
        "",
        "| volume | type | native | cells | pre sites | post sites | GNG pre | GNG post | GNG post share |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in all_cells.sort_values(["volume", "key_type"]).itertuples(
        index=False
    ):
        lines.append(
            f"| {row.volume} | {row.key_type} | {row.native_type} | "
            f"{row.n_cells} | {row.n_pre_sites:,} | {row.n_post_sites:,} | "
            f"{row.gng_pre_sites:,} | {row.gng_post_sites:,} | "
            f"{row.gng_post_share:.2%} |"
        )
    lines += [
        "",
        "Strict 300 subset:",
        "",
        "| volume | type | cells | pre sites | post sites | GNG pre | GNG post | GNG post share |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in strict.sort_values(["volume", "key_type"]).itertuples(
        index=False
    ):
        lines.append(
            f"| {row.volume} | {row.key_type} | {row.n_cells} | "
            f"{row.n_pre_sites:,} | {row.n_post_sites:,} | "
            f"{row.gng_pre_sites:,} | {row.gng_post_sites:,} | "
            f"{row.gng_post_share:.2%} |"
        )
    lines += [
        "",
        "## Where the sites are",
        "",
        "- **FAFB**: the named neuropils are PRW, SMP and FLA. "
        "`04_fafb_fine_roi_distribution.csv` gives the shares; the",
        "  central-brain mesh contains 96-100% of all sites, and the rest",
        "  is outside the central-brain mesh (unassigned).",
        "- **MCNS**: all sites are in the central brain; GNG is a small",
        "  child ROI. The largest single ROI-table rows are PENP/PRW/FLA",
        "  for PRW041 and SMP/SNP/PRW/FLA for SMP582; these rows overlap",
        "  and are not additive (`05_mcns_fine_roi_rows.csv`).",
        "",
        "## Methods and caveats",
        "",
        "- FAFB uses one row per synapse from the 80,215,790-row raw",
        "  synapse table; presynaptic sites use `pre_x/y/z` and",
        "  postsynaptic sites use `post_x/y/z`.",
        "- FAFB ROI labels use the `meshes_transformed/FLYWIRE` meshes.",
        "  GNG is the `GNG` mesh; `C_e_n_t_r_a_lB_r_a_i_n` supplies the",
        "  central-brain envelope; fine neuropils are assigned by the",
        "  smallest containing mesh.",
        "- The GNG mesh was checked on FAFB `CB0587` bodyId",
        f"  `{VALIDATION_CELL}`: >60% of its pre and post sites fall",
        "  inside GNG, so the coordinate frame is aligned.",
        "- MCNS `pre`/`post` are the ROI count table's site counts.",
        "  `CentralBrain` equals the neuron table total; GNG is a child of",
        "  CentralBrain, so central brain excluding GNG is",
        "  `CentralBrain - GNG`. MCNS has no raw synapse-coordinate table.",
        "- FAFB PRW041 is the native type CB1230, the FAFB side of the",
        "  `PRW041(CB1230)` key. MCNS PRW041 is native PRW041.",
        "- The all-cell scope includes every annotated cell of the type; the",
        "  300 scope keeps only the strict-bilateral cells in",
        "  `12_bilateral_cell_population.csv`.",
        "",
        "## Files",
        "",
        "- `tables/01_cell_site_counts.csv` — per cell, total and GNG",
        "  pre/post counts, shares, top ROI, 300-subset flag.",
        "- `tables/02_type_site_summary.csv` — per volume/type/scope.",
        "- `tables/03_site_distribution_by_region.csv` — coarse partition",
        "  (GNG, central brain excluding GNG, optic, VNC, outside).",
        "- `tables/04_fafb_fine_roi_distribution.csv` — FAFB fine ROI",
        "  families (PRW, SMP, FLA, other named, central unnamed, outside).",
        "- `tables/05_mcns_fine_roi_rows.csv` — MCNS ROI-table rows; rows",
        "  overlap and are not additive.",
        "- `figures/fig1_gng_site_share.png|svg` — GNG shares, pre vs post.",
        "",
        "Producer: `analysis/308_gng_site_distribution.py`.",
        "Record: `records/2026-11-18_type_mapper-gng-site-distribution/`.",
        "",
    ]
    return "\n".join(lines)


def record_text(summary: pd.DataFrame) -> str:
    all_cells = summary[summary.scope == "all_annotated_cells"]
    strict = summary[summary.scope == "300_strict_bilateral"]
    def line(row):
        return (
            f"- {row.volume} {row.key_type} ({row.native_type}), "
            f"{row.n_cells} cells: **{row.gng_post_sites:,}/"
            f"{row.n_post_sites:,} postsynaptic sites in GNG "
            f"({row.gng_post_share:.2%})**, {row.gng_pre_sites:,}/"
            f"{row.n_pre_sites:,} presynaptic ({row.gng_pre_share:.2%})."
        )
    lines = [
        "# 2026-11-18 — GNG pre/postsynaptic site distribution (PRW041, SMP582)",
        "",
        "## Question",
        "",
        "PRW041 and SMP582 have neurites arborizing the gnathal ganglion",
        "(GNG). Do they mainly receive inputs at GNG? MCNS and FAFB only.",
        "",
        "## Run",
        "",
        "- Script: `analysis/308_gng_site_distribution.py`",
        "- Datasets: `flywire_FAFB_v783`, `male-cns_v1_0`",
        "- FAFB: raw synapse table, pre coordinates for presynaptic sites",
        "  and post coordinates for postsynaptic sites; FLYWIRE-transformed",
        "  ROI meshes.",
        "- MCNS: ROI count table (pre/post per ROI); `CentralBrain` is the",
        "  total and GNG is a child of it.",
        "- All annotated cells; the 300-lane strict-bilateral subset is a",
        "  second scope.",
        "",
        "## Main results",
        "",
        "All annotated cells:",
        "",
    ]
    lines += [line(row) for row in all_cells.sort_values(
        ["volume", "key_type"]).itertuples(index=False)]
    lines += ["", "300 strict-bilateral subset:", ""]
    lines += [line(row) for row in strict.sort_values(
        ["volume", "key_type"]).itertuples(index=False)]
    lines += [
        "",
        "The GNG compartment is input-biased for PRW041: 21/22 FAFB and",
        "63/64 MCNS GNG sites are postsynaptic. It is still only ~2-3%",
        "of all input; SMP582 has no GNG sites.",
        "In FAFB the named input regions are PRW, SMP and FLA; in MCNS",
        "the largest ROI-table rows are PENP/PRW/FLA (PRW041) and",
        "SMP/SNP/PRW/FLA (SMP582). The MCNS rows overlap and are not",
        "additive.",
        "",
        "## Gates",
        "",
        "- FAFB GNG mesh landmark CB0587 >50% inside GNG.",
        "- FAFB coarse and fine partitions sum to the raw site totals.",
        "- MCNS `CentralBrain` equals the neuron-table pre/post totals;",
        "  GNG never exceeds CentralBrain; the top-level partition sums.",
        "- No BANC row enters any output.",
        "",
        "## Next steps",
        "",
        "If this becomes a figure, the GNG fraction is small enough that",
        "the axis must stay at 0-3%; a 0-100% axis would hide the result.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    log(f"[308] GNG site distribution — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    meshes = load_meshes()
    validate_fafb_gng(meshes)
    fafb_cells = fafb_cell_table()
    mcns_cells = mcns_cell_table()
    strict = strict_ids()
    if set(fafb_cells.key_type) != set(TYPES):
        fail("FAFB type set changed")
    if set(mcns_cells.key_type) != set(TYPES):
        fail("MCNS type set changed")
    log(f"[308] cells: FAFB {len(fafb_cells)}, MCNS {len(mcns_cells)}")
    fafb_site_rows, fafb_cell_counts = fafb_sites(fafb_cells, meshes)
    mcns_cell_counts, mcns_regions, mcns_fine = mcns_tables(mcns_cells)
    fafb_coarse, fafb_fine = fafb_region_tables(fafb_site_rows)
    mcns_coarse = mcns_region_table(mcns_regions)
    summary = summary_table(
        fafb_cells, fafb_site_rows, mcns_cell_counts, mcns_regions,
        strict, fafb_coarse,
    )
    cell_counts = cell_output(
        fafb_cell_counts, mcns_cell_counts, strict
    )
    if set(cell_counts.volume) != set(VOLUMES):
        fail("a non-MCNS/FAFB volume entered the cell table")
    if set(fafb_site_rows.volume) != {"FAFB"}:
        fail("a non-FAFB volume entered the FAFB site table")

    #: exact key counts — a change here means the dataset or mesh moved
    exact = {
        ("FAFB", "PRW041", "all_annotated_cells"): (1, 21),
        ("FAFB", "SMP582", "all_annotated_cells"): (0, 0),
        ("MCNS", "PRW041", "all_annotated_cells"): (1, 63),
        ("MCNS", "SMP582", "all_annotated_cells"): (0, 0),
    }
    for (volume, key_type, scope), (want_pre, want_post) in exact.items():
        row = summary[
            (summary.volume == volume)
            & (summary.key_type == key_type)
            & (summary.scope == scope)
        ].iloc[0]
        if (int(row.gng_pre_sites), int(row.gng_post_sites)) != (
            want_pre, want_post
        ):
            fail(
                f"{volume} {key_type} GNG counts changed: "
                f"{row.gng_pre_sites}/{row.gng_post_sites} "
                f"(expected {want_pre}/{want_post})"
            )
    if summary.gng_post_share.max() > 0.05:
        fail("a type now receives more than 5% of input in GNG")
    if len(cell_counts) != len(fafb_cells) + len(mcns_cells):
        fail("cell table lost a row")
    if cell_counts.gng_post_sites.sum() != 84:
        fail("GNG postsynaptic total changed")

    cell_counts.to_csv(TABLES / "01_cell_site_counts.csv", index=False)
    summary.to_csv(TABLES / "02_type_site_summary.csv", index=False)
    pd.concat([fafb_coarse, mcns_coarse], ignore_index=True).to_csv(
        TABLES / "03_site_distribution_by_region.csv", index=False
    )
    fafb_fine.to_csv(
        TABLES / "04_fafb_fine_roi_distribution.csv", index=False
    )
    mcns_fine.to_csv(TABLES / "05_mcns_fine_roi_rows.csv", index=False)
    plot_summary(summary)
    (OUT / "README.md").write_text(
        readme_text(summary, cell_counts), encoding="utf-8"
    )
    (RECORD / "record.md").write_text(
        record_text(summary), encoding="utf-8"
    )
    be.write_provenance(RECORD)

    inputs = [
        FAFB / f"{FAFB_DS}_synapse_table.parquet",
        FAFB / f"{FAFB_DS}_allneurons_neuron_df.parquet",
        MCNS / f"{MCNS_DS}_allneurons_neuron_df.csv",
        MCNS / f"{MCNS_DS}_allneurons_roi_count_df.parquet",
        POP,
        MESH_DIR / f"{GNG}.json",
        MESH_DIR / f"{CENTRAL}.json",
    ]
    outputs = [
        TABLES / "01_cell_site_counts.csv",
        TABLES / "02_type_site_summary.csv",
        TABLES / "03_site_distribution_by_region.csv",
        TABLES / "04_fafb_fine_roi_distribution.csv",
        TABLES / "05_mcns_fine_roi_rows.csv",
        FIGURES / "fig1_gng_site_share.png",
        FIGURES / "fig1_gng_site_share.svg",
        OUT / "README.md",
        RECORD / "record.md",
    ]
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/308_gng_site_distribution.py",
        "datasets": {"FAFB": FAFB_DS, "MCNS": MCNS_DS},
        "types": TYPES,
        "mesh_space": str(MESH_DIR),
        "rule": "GNG mesh membership for FAFB; MCNS ROI table; all "
                "annotated cells plus 300-strict subset",
        "inputs": [
            {
                "path": str(path.relative_to(be.DROCAT))
                if path.is_relative_to(be.DROCAT) else str(path),
                "bytes": path.stat().st_size,
                **({"sha256": sha256(path)} if path.stat().st_size < 50_000_000 else {}),
            }
            for path in inputs
        ],
        "outputs": [
            {
                "path": str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in outputs
        ],
        "gates": {
            "fafb_cells": len(fafb_cells),
            "mcns_cells": len(mcns_cells),
            "gng_counts": {
                f"{row.volume}|{row.key_type}|{row.scope}": [
                    int(row.gng_pre_sites), int(row.gng_post_sites)
                ]
                for row in summary.itertuples(index=False)
                if row.scope == "all_annotated_cells"
            },
            "gng_post_total": int(cell_counts.gng_post_sites.sum()),
            "max_gng_post_share": float(summary.gng_post_share.max()),
        },
        "provenance": be.provenance(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    (RECORD / "run_manifest_308.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    log("[308] wrote " + str(OUT))
    for row in summary[summary.scope == "all_annotated_cells"].itertuples(
        index=False
    ):
        log(
            f"[308] {row.volume} {row.key_type}: GNG post "
            f"{row.gng_post_sites}/{row.n_post_sites} "
            f"({row.gng_post_share:.2%}); GNG pre "
            f"{row.gng_pre_sites}/{row.n_pre_sites} "
            f"({row.gng_pre_share:.2%})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
