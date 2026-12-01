#!/usr/bin/env python
"""309 — pre/post synaptic sites on the PRW041 and SMP582 skeletons.

Question
    PRW041 and SMP582 arborize and project dorsoventrally. Where are their
    presynaptic (output) and postsynaptic (input) sites along that axis?
    Show each type's skeletons with both site classes, in a lateral
    (DV-AP) and a frontal (LR-DV) view, plus a DV profile.

Inputs
    DROCAT dataset flywire_FAFB_v783 (skeleton and raw synapse table)
    DROCAT dataset male-cns_v1_0 (skeleton cache and neuron table)
    DROCAT NeuPrint male-cns:v1.0 synapses (per-cell Cypher; cached locally)
    DROCAT GNG meshes (native / transformed)
    data/.../gng_site_distribution/tables/02_type_site_summary.csv
    data/.../bilateral-upstream-300synpases/tables/12_bilateral_cell_population.csv

Outputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/pre_post_dv/
      README.md
      tables/00_mcns_synapse_sites_raw.csv
      tables/01_site_counts.csv
      tables/02_dv_profile.csv
      tables/03_site_coordinates.csv
      figures/fig1_pre_post_dv_skeleton.png|svg
      figures/panels/*.png
      scenes/FAFB_PRW041/...html
      scenes/FAFB_SMP582/...html
      scenes/MCNS_PRW041/...html
      scenes/MCNS_SMP582/...html
      manifest.json
    records/2026-11-18_type_mapper-pre-post-dv-skeleton/

Rule
    One scene per volume x type, all annotated cells of that type as one
    layer. Skeletons are black lines; presynaptic sites are orange diamonds;
    postsynaptic sites are blue circles. FAFB sites come from the local raw
    synapse table. MCNS sites come from NeuPrint `Synapse` nodes
    (`bodyId` is the owner; `location.coordinates` is the site), fetched
    per cell and cached in `00_mcns_synapse_sites_raw.csv`; the renderer
    applies the same MCNS transform it applies to the skeletons.
    No BANC data is used.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import types
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
import polars as pl
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import visualize_skeleton as vsk  # noqa: E402
from visualize_skeleton import VisualizeSkeleton  # noqa: E402
from utils.token_manager import token_manager  # noqa: E402

ROOT = be.PROJECT
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
GNG_DIR = LANE / "gng_site_distribution"
OUT = LANE / "pre_post_dv"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PANELS = FIGURES / "panels"
SCENES = OUT / "scenes"
RECORD = ROOT / "records" / "2026-11-18_type_mapper-pre-post-dv-skeleton"

FAFB_DS = "flywire_FAFB_v783"
MCNS_DS = "male-cns_v1_0"
FAFB = be.DATASETS / FAFB_DS
MCNS = be.DATASETS / MCNS_DS

VOLUMES = ("FAFB", "MCNS")
TYPES = {
    "PRW041": {"FAFB": "CB1230", "MCNS": "PRW041"},
    "SMP582": {"FAFB": "SMP582", "MCNS": "SMP582"},
}
NATIVE = TYPES
PRE_COLOR = "#E69F00"
POST_COLOR = "#0072B2"
SKELETON_COLOR = "#202020"
GNG_COLOR = "rgba(148,103,189,0.10)"
NEUPRINT_SERVER = "https://neuprint.janelia.org"
NEUPRINT_DATASET = "male-cns:v1.0"
NEUPRINT_API = f"{NEUPRINT_SERVER}/api/custom/custom"
MCNS_CACHE = TABLES / "00_mcns_synapse_sites_raw.csv"


def log(*args):
    print(*args, flush=True)


def fail(message: str):
    raise SystemExit(f"[309 GATE FAIL] {message}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def side_short(value) -> str:
    text = str(value or "").strip().lower()
    if text.startswith("l"):
        return "L"
    if text.startswith("r"):
        return "R"
    return ""


def load_cells() -> dict:
    cells = {}
    fafb_index = pl.read_parquet(
        FAFB / f"{FAFB_DS}_allneurons_neuron_df.parquet",
        columns=["bodyId", "type", "instance", "hemisphere"],
    ).with_columns(pl.col("bodyId").cast(pl.Utf8))
    for key, natives in TYPES.items():
        subset = fafb_index.filter(pl.col("type") == natives["FAFB"])
        cells[("FAFB", key)] = [
            {
                "bodyId": str(row["bodyId"]),
                "instance": row["instance"] or "",
                "side": side_short(row["hemisphere"]),
            }
            for row in subset.iter_rows(named=True)
        ]
    mcns_index = pl.read_csv(
        MCNS / f"{MCNS_DS}_allneurons_neuron_df.csv",
        infer_schema_length=10000,
    ).with_columns(pl.col("bodyId").cast(pl.Utf8))
    for key, natives in TYPES.items():
        subset = mcns_index.filter(pl.col("type") == natives["MCNS"])
        cells[("MCNS", key)] = [
            {
                "bodyId": str(row["bodyId"]),
                "instance": row["instance"] or "",
                "side": side_short(
                    row.get("somaSide") or row.get("somaLocation")
                ),
            }
            for row in subset.iter_rows(named=True)
        ]
    for key in cells:
        if not cells[key]:
            fail(f"{key} has no cells")
    return cells


def expected_counts() -> dict:
    path = GNG_DIR / "tables" / "02_type_site_summary.csv"
    summary = pd.read_csv(path)
    summary = summary[summary.scope == "all_annotated_cells"]
    # The site totals are the n_ columns, not the GNG-only columns.
    out = {}
    for row in summary.itertuples(index=False):
        out[(row.volume, row.key_type)] = (
            int(row.n_pre_sites), int(row.n_post_sites)
        )
    if len(out) != 4:
        fail(f"expected four type/volume rows in 308, got {len(out)}")
    return out


def write_layer_map(path: Path, layer: str, ids: list[str]):
    lines = [
        "layer,neuron,color,pre_synaptic_color,post_synaptic_color"
    ]
    lines += [
        f"{layer},{body_id},{SKELETON_COLOR},{PRE_COLOR},{POST_COLOR}"
        for body_id in ids
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def fetch_mcns_sites(cells: dict, expected: dict) -> pd.DataFrame:
    if MCNS_CACHE.exists():
        cached = pd.read_csv(
            MCNS_CACHE, dtype={"bodyId": str, "role": str}
        )
        if validate_mcns_cache(cached, expected):
            log(f"[309] MCNS site cache: {len(cached)} rows")
            return cached
        log("[309] MCNS site cache is incomplete; refetching")
    token = token_manager.get_neuprint_token()
    if not token:
        fail("no NeuPrint token; cannot fetch MCNS pre/post sites")
    rows = []
    for key in TYPES:
        ids = [cell["bodyId"] for cell in cells[("MCNS", key)]]
        for body_id in ids:
            query = (
                "MATCH (s:Synapse {bodyId:" + str(int(body_id)) + "}) "
                "RETURN s.bodyId AS bodyId, s.type AS type, "
                "s.location AS loc"
            )
            data = None
            for attempt in range(5):
                try:
                    response = requests.post(
                        NEUPRINT_API,
                        json={"cypher": query, "dataset": NEUPRINT_DATASET},
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=60,
                    )
                    response.raise_for_status()
                    data = response.json()["data"]
                    break
                except Exception as exc:
                    log(f"[309] MCNS {body_id} attempt {attempt + 1} "
                        f"failed: {type(exc).__name__} {exc}")
                    time.sleep(3)
            if data is None:
                fail(f"MCNS site fetch failed for {body_id} after retries")
            for item in data:
                owner, role, loc = item
                if role not in ("pre", "post"):
                    fail(f"unexpected MCNS synapse type {role}")
                coordinates = loc["coordinates"]
                rows.append({
                    "volume": "MCNS",
                    "key_type": key,
                    "bodyId": str(owner),
                    "role": role,
                    "x_raw": coordinates[0],
                    "y_raw": coordinates[1],
                    "z_raw": coordinates[2],
                })
            log(f"[309] MCNS {body_id}: {len(data)} sites")
    frame = pd.DataFrame(rows)
    if not validate_mcns_cache(frame, expected):
        fail("fetched MCNS site counts do not match 308")
    frame.to_csv(MCNS_CACHE, index=False)
    return frame


def validate_mcns_cache(frame: pd.DataFrame, expected: dict) -> bool:
    if frame.empty:
        return False
    required = {"volume", "key_type", "bodyId", "role",
                "x_raw", "y_raw", "z_raw"}
    if not required.issubset(frame.columns):
        return False
    if set(frame.volume) != {"MCNS"}:
        return False
    if not set(frame.role).issubset({"pre", "post"}):
        return False
    for (volume, key), (want_pre, want_post) in expected.items():
        if volume != "MCNS":
            continue
        part = frame[frame.key_type == key]
        got = (
            int((part.role == "pre").sum()),
            int((part.role == "post").sum()),
        )
        if got != (want_pre, want_post):
            log(f"[309] MCNS {key}: cache {got} vs 308 "
                f"{(want_pre, want_post)}")
            return False
    return True


def _offline_client(*args, **kwargs):
    raise RuntimeError("offline: site coordinates are injected")


def render_scene(
    volume: str,
    key: str,
    cells: list[dict],
    mcns_sites: pd.DataFrame | None,
):
    scene_dir = SCENES / f"{volume}_{key}"
    scene_dir.mkdir(parents=True, exist_ok=True)
    map_path = scene_dir / "layer_map.csv"
    write_layer_map(map_path, key, [cell["bodyId"] for cell in cells])
    if volume == "MCNS":
        pre = mcns_sites[
            (mcns_sites.key_type == key) & (mcns_sites.role == "pre")
        ].copy()
        post = mcns_sites[
            (mcns_sites.key_type == key) & (mcns_sites.role == "post")
        ].copy()
        pre = pre.rename(columns={
            "x_raw": "x", "y_raw": "y", "z_raw": "z",
            "bodyId": "neuron_id",
        })[["x", "y", "z", "neuron_id"]]
        post = post.rename(columns={
            "x_raw": "x", "y_raw": "y", "z_raw": "z",
            "bodyId": "neuron_id",
        })[["x", "y", "z", "neuron_id"]]
    visual = VisualizeSkeleton(
        dataset=FAFB_DS if volume == "FAFB" else MCNS_DS,
        token="",
        client=None,
        output_dir=str(scene_dir),
        layer_map_csv=str(map_path),
        legend_mode="layer",
        skip_synapse=False,
        synapse_mode="pre_post",
        pre_post_scatter=True,
        synapse_size=3,
        synapse_alpha=0.6,
        skeleton_mode="line",
        neuron_alpha=0.9,
        brain_mesh="native",
        vnc_mesh=(volume == "MCNS"),
        mesh_roi=["GNG"],
        mesh_color=[GNG_COLOR],
        cache_neurons=True,
        cache_synapses=True,
        export_views=["front", "left"],
        export_method="webdriver",
        export_scale=2,
        show_fig=False,
        verbose="simple",
    )
    if volume == "MCNS":
        def collect(self, layer_idx):
            if layer_idx != 0:
                return None, None
            return pre.copy(), post.copy()
        visual._collect_layer_sites = types.MethodType(collect, visual)
        visual._pre_post_real_synapse_distance = 40.0
    started = time.time()
    visual.plot_neurons()
    htmls = sorted(scene_dir.glob("plot-3d_*/*.html"))
    if len(htmls) != 1:
        fail(f"{volume}/{key}: expected one HTML, got {len(htmls)}")
    views = sorted(scene_dir.glob("plot-3d_*/exported_views/*.png"))
    if len(views) != 2:
        fail(f"{volume}/{key}: expected front+left views, got {views}")
    synapse_csv = htmls[0].with_name(htmls[0].stem + "_synapses.csv")
    if not synapse_csv.exists():
        fail(f"{volume}/{key}: site CSV missing")
    return {
        "volume": volume,
        "key_type": key,
        "scene_dir": scene_dir,
        "html": htmls[0],
        "views": views,
        "synapse_csv": synapse_csv,
        "seconds": time.time() - started,
        "n_cells": len(cells),
    }


def crop_ink(source: Path, target: Path):
    image = Image.open(source).convert("RGB")
    array = np.array(image)
    height, width, _ = array.shape
    array[:220, :, :] = 255
    array[-80:, :, :] = 255
    array[:, -450:, :] = 255
    low = array.min(axis=2)
    spread = array.max(axis=2) - low
    mask = (low < 190) | (spread > 45)
    ys, xs = np.where(mask)
    if not len(xs):
        fail(f"no ink found in {source}")
    pad = 60
    box = (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(width, int(xs.max()) + pad),
        min(height, int(ys.max()) + pad),
    )
    image.crop(box).save(target)


def scene_sites(record: dict) -> pd.DataFrame:
    frame = pd.read_csv(
        record["synapse_csv"], dtype={"neuron_id": str}
    )
    frame["role"] = frame.viz_layer.str.split(":").str[-1]
    if not set(frame.role).issubset({"pre", "post"}):
        fail(f"{record['volume']}/{record['key_type']}: bad role")
    frame["volume"] = record["volume"]
    frame["key_type"] = record["key_type"]
    frame["bodyId"] = frame.neuron_id.astype(str)
    return frame


def build_tables(records: list[dict], expected: dict):
    all_sites = []
    count_rows = []
    profile_rows = []
    for record in records:
        frame = scene_sites(record)
        got = (
            int((frame.role == "pre").sum()),
            int((frame.role == "post").sum()),
        )
        want = expected[(record["volume"], record["key_type"])]
        if got != want:
            fail(
                f"{record['volume']}/{record['key_type']} scene sites "
                f"{got} vs 308 {want}"
            )
        frame["x_um"] = frame.x / 1000.0
        frame["y_um"] = frame.y / 1000.0
        frame["z_um"] = frame.z / 1000.0
        all_sites.append(frame[[
            "volume", "key_type", "bodyId", "role",
            "x_um", "y_um", "z_um",
        ]])
        values = frame.y_um.to_numpy()
        bins = np.linspace(float(values.min()), float(values.max()), 51)
        count_row = {
            "volume": record["volume"],
            "key_type": record["key_type"],
            "native_type": NATIVE[record["key_type"]][record["volume"]],
            "n_cells": record["n_cells"],
            "n_pre_sites": got[0],
            "n_post_sites": got[1],
            "scene_html": str(record["html"].relative_to(OUT)),
            "seconds": round(record["seconds"], 1),
        }
        for role, prefix in (("pre", "pre"), ("post", "post")):
            part = frame[frame.role == role].y_um.to_numpy()
            count_row[f"dv_{prefix}_median_um"] = round(
                float(np.median(part)), 1
            )
            count_row[f"dv_{prefix}_q1_um"] = round(
                float(np.quantile(part, 0.25)), 1
            )
            count_row[f"dv_{prefix}_q3_um"] = round(
                float(np.quantile(part, 0.75)), 1
            )
            hist, edges = np.histogram(part, bins=bins)
            for index, value in enumerate(hist):
                profile_rows.append({
                    "volume": record["volume"],
                    "key_type": record["key_type"],
                    "role": role,
                    "bin_left_um": round(float(edges[index]), 2),
                    "bin_right_um": round(float(edges[index + 1]), 2),
                    "n_sites": int(value),
                    "share_pct": 100.0 * value / len(part),
                })
        count_rows.append(count_row)
    counts = pd.DataFrame(count_rows).sort_values(
        ["volume", "key_type"]
    )
    profiles = pd.DataFrame(profile_rows)
    sites = pd.concat(all_sites, ignore_index=True)
    return counts, profiles, sites


def plot_composite(counts: pd.DataFrame, panels: dict):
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
    order = [
        ("FAFB", "PRW041"), ("FAFB", "SMP582"),
        ("MCNS", "PRW041"), ("MCNS", "SMP582"),
    ]
    fig = plt.figure(figsize=(8.2, 10.4))
    grid = fig.add_gridspec(
        4, 3, left=0.165, right=0.985, top=0.895, bottom=0.075,
        hspace=0.22, wspace=0.10,
        width_ratios=[1.0, 1.0, 1.55],
    )
    top_axes = []
    for row_index, (volume, key) in enumerate(order):
        row = counts[
            (counts.volume == volume) & (counts.key_type == key)
        ].iloc[0]
        image_axes = []
        for col, view in enumerate(("left", "front")):
            ax = fig.add_subplot(grid[row_index, col])
            path = panels[(volume, key, view)]
            ax.imshow(Image.open(path))
            ax.set_axis_off()
            image_axes.append(ax)
            if row_index == 0:
                ax.set_title(
                    "Lateral (DV-AP)" if view == "left"
                    else "Front (LR-DV)",
                    fontsize=8, pad=3,
                )
        profile_ax = fig.add_subplot(grid[row_index, 2])
        frame = pd.read_csv(
            TABLES / "02_dv_profile.csv"
        )
        part = frame[
            (frame.volume == volume) & (frame.key_type == key)
        ]
        for role, color, label in (
            ("pre", PRE_COLOR, "presynaptic"),
            ("post", POST_COLOR, "postsynaptic"),
        ):
            sub = part[part.role == role]
            edges = np.r_[
                sub.bin_left_um.to_numpy(),
                sub.bin_right_um.to_numpy()[-1],
            ]
            profile_ax.stairs(
                sub.share_pct.to_numpy(), edges,
                color=color, linewidth=1.2,
            )
            profile_ax.plot(
                [], [], color=color, lw=1.2,
                label=f"{label} (n={int(sub.n_sites.sum()):,})",
            )
        profile_ax.set_xlim(
            part.bin_left_um.min(), part.bin_right_um.max()
        )
        profile_ax.set_ylim(bottom=0)
        profile_ax.set_xlabel("DV axis (scene y, um)", fontsize=7)
        profile_ax.set_ylabel("sites per bin (%)", fontsize=7)
        profile_ax.tick_params(labelsize=6)
        profile_ax.spines["top"].set_visible(False)
        profile_ax.spines["right"].set_visible(False)
        profile_ax.legend(frameon=False, fontsize=5.5,
                          loc="upper right")
        if row_index == 0:
            profile_ax.set_title("DV profile", fontsize=8, pad=3)
        fig.text(
            0.012,
            0.895 - (row_index + 0.5) * (0.895 - 0.075) / 4,
            f"{volume} - {key}\n{NATIVE[key][volume]} - "
            f"{int(row.n_cells)} cells\n"
            f"pre {int(row.n_pre_sites):,} | "
            f"post {int(row.n_post_sites):,}",
            fontsize=6.8, va="center", ha="left",
        )
    handles = [
        Line2D([0], [0], marker="D", linestyle="none",
               markerfacecolor=PRE_COLOR, markeredgecolor=PRE_COLOR,
               markersize=5, label="presynaptic (orange diamond)"),
        Line2D([0], [0], marker="o", linestyle="none",
               markerfacecolor=POST_COLOR, markeredgecolor=POST_COLOR,
               markersize=5, label="postsynaptic (blue circle)"),
        Line2D([0], [0], color="#666666", lw=1.0,
               label="skeleton (black); purple mesh = GNG"),
    ]
    fig.legend(
        handles=handles, loc="upper right",
        bbox_to_anchor=(0.985, 0.955), frameon=False,
        fontsize=6.5, handlelength=1.2,
    )
    fig.suptitle(
        "PRW041 and SMP582: pre/post sites on the dorsal-ventral projection",
        fontsize=10, y=0.955,
    )
    fig.text(
        0.012, 0.035,
        "All annotated cells. Sites are scene coordinates; "
        "FAFB uses the local synapse table, MCNS the NeuPrint "
        "male-cns:v1.0 Synapse nodes. No BANC data.",
        fontsize=5.5, ha="left", va="bottom",
    )
    base = FIGURES / "fig1_pre_post_dv_skeleton"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.06)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return base


def readme_text(counts: pd.DataFrame, records: list[dict]) -> str:
    lines = [
        "# Pre/post synaptic sites on the PRW041 and SMP582 skeletons",
        "",
        "Each type is drawn as one DROCAT skeleton scene (all annotated",
        "cells), with presynaptic sites as orange diamonds and postsynaptic",
        "sites as blue circles. The lateral view is the dorsal-ventral",
        "projection; the front view is the LR-DV projection. The purple",
        "mesh is GNG.",
        "",
        "| volume | type | native | cells | pre | post | DV pre median (um) | DV post median (um) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in counts.itertuples(index=False):
        lines.append(
            f"| {row.volume} | {row.key_type} | {row.native_type} | "
            f"{row.n_cells} | {row.n_pre_sites:,} | "
            f"{row.n_post_sites:,} | {row.dv_pre_median_um:.1f} | "
            f"{row.dv_post_median_um:.1f} |"
        )
    lines += [
        "",
        "## Scenes",
        "",
    ]
    for record in records:
        lines.append(
            f"- [{record['volume']} {record['key_type']}]"
            f"({record['html'].relative_to(OUT)})"
        )
    lines += [
        "",
        "## Files",
        "",
        "- `tables/01_site_counts.csv` - counts, DV medians/IQRs and scene links.",
        "- `tables/02_dv_profile.csv` - 50-bin DV histograms for pre and post.",
        "- `tables/03_site_coordinates.csv` - every site in scene coordinates (um).",
        "- `tables/00_mcns_synapse_sites_raw.csv` - MCNS sites as fetched, before the scene transform.",
        "- `figures/fig1_pre_post_dv_skeleton.png|svg` - the four-row composite.",
        "- `figures/panels/` - the cropped lateral/front panels used in the composite.",
        "",
        "## Methods and caveats",
        "",
        "- FAFB sites come from `flywire_FAFB_v783_synapse_table.parquet`;",
        "  presynaptic uses `pre_x/y/z`, postsynaptic `post_x/y/z`.",
        "- MCNS has no local per-site table. `Synapse` nodes in NeuPrint",
        "  `male-cns:v1.0` carry the owner `bodyId`, the `type` (`pre`/`post`)",
        "  and `location.coordinates`. They were fetched per cell, cached in",
        "  `00_mcns_synapse_sites_raw.csv`, and injected into DROCAT's",
        "  `synapse_mode='pre_post'` renderer; the renderer applies the same",
        "  transform as the MCNS skeletons.",
        "- Counts are gated against `gng_site_distribution/tables/02_type_site_summary.csv`:",
        "  FAFB 2,365/1,138 (PRW041) and 1,657/1,213 (SMP582); MCNS",
        "  2,128/2,377 (PRW041) and 1,520/2,537 (SMP582).",
        "- The DV profile uses scene `y`, which is the vertical axis of the",
        "  front/lateral exports. The profile does not impose a sign.",
        "- FAFB PRW041 is native type CB1230; MCNS PRW041 is native PRW041.",
        "- No BANC row enters any output.",
        "",
        "Producer: `analysis/309_pre_post_dv_skeleton.py`.",
        "Record: `records/2026-11-18_type_mapper-pre-post-dv-skeleton/`.",
        "",
    ]
    return "\n".join(lines)


def record_text(counts: pd.DataFrame) -> str:
    lines = [
        "# 2026-11-18 - pre/post sites on the PRW041/SMP582 skeletons",
        "",
        "## Question",
        "",
        "PRW041 and SMP582 project dorsoventrally. Where are their",
        "presynaptic and postsynaptic sites along that projection?",
        "MCNS and FAFB only.",
        "",
        "## Run",
        "",
        "- Script: `analysis/309_pre_post_dv_skeleton.py`",
        "- DROCAT datasets: `flywire_FAFB_v783`, `male-cns_v1_0`",
        "- Renderer: `VisualizeSkeleton`, `synapse_mode='pre_post'`,",
        "  line skeletons, all annotated cells per type.",
        "- FAFB sites: local raw synapse table (`pre` and `post` coordinates).",
        "- MCNS sites: NeuPrint `male-cns:v1.0` `Synapse` nodes",
        "  (`bodyId` owner, `type`, `location.coordinates`), fetched per",
        "  cell with retries and cached before rendering.",
        "- Four scenes: FAFB/MCNS x PRW041/SMP582; front and left views.",
        "",
        "## Main results",
        "",
    ]
    for row in counts.itertuples(index=False):
        lines.append(
            f"- {row.volume} {row.key_type} ({row.native_type}), "
            f"{row.n_cells} cells: pre {row.n_pre_sites:,}, "
            f"post {row.n_post_sites:,}; DV medians "
            f"{row.dv_pre_median_um:.1f} / "
            f"{row.dv_post_median_um:.1f} um."
        )
    lines += [
        "",
        "Both types show a dorsal arbor and a ventral arbor at the",
        "GNG end, joined by a long stalk. Pre- and post-synaptic sites are",
        "not uniformly mixed: the DV profiles and the lateral panels show",
        "where each class concentrates. The scenes are interactive; the",
        "composite gives the static four-row view.",
        "",
        "## Gates",
        "",
        "- MCNS raw site counts match the 308 ROI totals per type and role.",
        "- FAFB scene site counts match the 308 raw totals.",
        "- Each scene has one HTML and two exported views.",
        "- No BANC data.",
        "",
        "## Next steps",
        "",
        "If the pair needs a paper panel, use the lateral column as the",
        "main DV view; the front column is the LR-DV control.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    log(f"[309] pre/post DV skeletons - {datetime.now():%Y-%m-%d %H:%M:%S}")
    for folder in (TABLES, FIGURES, PANELS, SCENES, RECORD):
        folder.mkdir(parents=True, exist_ok=True)
    cells = load_cells()
    expected = expected_counts()
    log("[309] cells: " + ", ".join(
        f"{vol}/{key}={len(cells[(vol, key)])}"
        for vol in VOLUMES for key in TYPES
    ))
    mcns_sites = fetch_mcns_sites(cells, expected)

    #: MCNS skeleton loading must stay local; site coordinates are injected.
    vsk.Client = _offline_client
    records = []
    for volume in VOLUMES:
        for key in TYPES:
            log(f"[309] rendering {volume}/{key}")
            record = render_scene(
                volume, key, cells[(volume, key)], mcns_sites
            )
            records.append(record)
            log(f"[309] {volume}/{key}: {record['seconds']:.1f}s, "
                f"{record['html'].name}")

    panels = {}
    for record in records:
        for view in ("front", "left"):
            matches = [
                path for path in record["views"]
                if path.stem.endswith(f"_{view}")
            ]
            if len(matches) != 1:
                fail(
                    f"{record['volume']}/{record['key_type']}: "
                    f"view {view} has {len(matches)} files"
                )
            target = PANELS / (
                f"{record['volume']}_{record['key_type']}_{view}.png"
            )
            crop_ink(matches[0], target)
            panels[(record["volume"], record["key_type"], view)] = target
            if target.stat().st_size < 10_000:
                fail(f"cropped panel too small: {target}")

    counts, profiles, sites = build_tables(records, expected)
    counts.to_csv(TABLES / "01_site_counts.csv", index=False)
    profiles.to_csv(TABLES / "02_dv_profile.csv", index=False)
    sites.to_csv(TABLES / "03_site_coordinates.csv", index=False)
    base = plot_composite(counts, panels)
    (OUT / "README.md").write_text(
        readme_text(counts, records), encoding="utf-8"
    )
    (RECORD / "record.md").write_text(
        record_text(counts), encoding="utf-8"
    )
    be.write_provenance(RECORD)

    inputs = [
        FAFB / f"{FAFB_DS}_synapse_table.parquet",
        FAFB / f"{FAFB_DS}_allneurons_neuron_df.parquet",
        MCNS / f"{MCNS_DS}_allneurons_neuron_df.csv",
        MCNS / f"{MCNS_DS}_allneurons_roi_count_df.parquet",
        GNG_DIR / "tables" / "02_type_site_summary.csv",
        LANE / "tables" / "12_bilateral_cell_population.csv",
        be.CACHE / FAFB_DS / "meshes_transformed" / "FLYWIRE" / "GNG.json",
        MCNS_CACHE,
    ]
    outputs = [
        TABLES / "00_mcns_synapse_sites_raw.csv",
        TABLES / "01_site_counts.csv",
        TABLES / "02_dv_profile.csv",
        TABLES / "03_site_coordinates.csv",
        base.with_suffix(".png"),
        base.with_suffix(".svg"),
        OUT / "README.md",
        RECORD / "record.md",
    ] + [record["html"] for record in records]
    outputs += sorted(PANELS.glob("*.png"))
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/309_pre_post_dv_skeleton.py",
        "datasets": {"FAFB": FAFB_DS, "MCNS": MCNS_DS},
        "types": TYPES,
        "render": {
            "synapse_mode": "pre_post",
            "pre_post_scatter": True,
            "skeleton_mode": "line",
            "views": ["front", "left"],
            "pre_color": PRE_COLOR,
            "post_color": POST_COLOR,
            "gng_mesh": True,
            "all_annotated_cells": True,
        },
        "mcns_fetch": {
            "server": NEUPRINT_SERVER,
            "dataset": NEUPRINT_DATASET,
            "query": "MATCH (s:Synapse {bodyId:<id>}) RETURN "
                     "s.bodyId, s.type, s.location",
            "cache": str(MCNS_CACHE.relative_to(ROOT)),
            "rows": int(len(mcns_sites)),
        },
        "inputs": [
            {
                "path": str(path.relative_to(be.DROCAT))
                if path.is_relative_to(be.DROCAT)
                else str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                **({"sha256": sha256(path)}
                   if path.stat().st_size < 50_000_000 else {}),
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
            "scene_count": len(records),
            "scene_html": len(records),
            "panels": len(panels),
            "site_counts": {
                f"{row.volume}|{row.key_type}": [
                    int(row.n_pre_sites), int(row.n_post_sites)
                ]
                for row in counts.itertuples(index=False)
            },
            "no_banc": True,
        },
        "provenance": be.provenance(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    (RECORD / "run_manifest_309.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    log(f"[309] wrote {OUT}")
    log(counts[[
        "volume", "key_type", "n_cells", "n_pre_sites", "n_post_sites",
        "dv_pre_median_um", "dv_post_median_um",
    ]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
