#!/usr/bin/env python
"""313 — images for the upstream expansion deck.

Question
    Produce the image set for a new A4 deck expanding pages 29-31:
    (1) PRW041 and SMP582 pre/post site distributions on their skeletons,
        front view; merged, presynaptic-only and postsynaptic-only, MCNS
        and FAFB rendered separately (12 images);
    (2) MeVPMe12 contralateral intra-type connections, front and bottom,
        MCNS and FAFB rendered separately, left/right neurons coloured
        differently, with only the contralateral paired synapses drawn
        at their midpoints in one colour (4 images).

Inputs
    DROCAT flywire_FAFB_v783 skeleton zip and raw synapse table
    DROCAT male-cns_v1_0 skeleton cache
    data/.../pre_post_dv/tables/00_mcns_synapse_sites_raw.csv
    DROCAT neuron indexes and connection caches for the MeVPMe12 pairs

Outputs
    figures/type_mapper-clock-upstream-expansion/images/*.png
    figures/type_mapper-clock-upstream-expansion/tables/mevpm e12_contra_pairs.csv
    figures/type_mapper-clock-upstream-expansion/tables/captions.json
    records/2026-11-18_type_mapper-clock-upstream-expansion/

Rule
    Sites: presynaptic orange (#E69F00), postsynaptic blue (#0072B2),
    skeleton black; all annotated cells of the type; MCNS and FAFB are
    separate renders. Full brain mesh crop; no VNC; FAFB mesh #FF7F0E,
    MCNS mesh #1F77B4. MeVPMe12: L skeleton pink (#CC79A7), R green
    (#009E73), pre/post site colours as above, full brain mesh, no VNC.
    No BANC.
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import time
import zipfile
import zstandard
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch
import numpy as np
import pandas as pd
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import visualize_skeleton as vsk  # noqa: E402
from visualize_skeleton import VisualizeSkeleton  # noqa: E402
from utils.token_manager import token_manager  # noqa: E402

ROOT = be.PROJECT
FIG = ROOT / "figures" / "type_mapper-clock-upstream-expansion"
IMAGES = FIG / "images"
TABLES = FIG / "tables"
RECORD = ROOT / "records" / "2026-11-19_type_mapper-clock-upstream-expansion"
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
MCNS_CACHE = LANE / "pre_post_dv" / "tables" / "00_mcns_synapse_sites_raw.csv"
MEVPM_CACHE = FIG / "tables" / "mevpm e12_sites_raw.csv"
MEVPM_CONTRA_CACHE = FIG / "tables" / "mevpm e12_contra_synapses_raw.csv"
FAFB_DS = "flywire_FAFB_v783"
MCNS_DS = "male-cns_v1_0"
FAFB = be.DATASETS / FAFB_DS
MCNS = be.DATASETS / MCNS_DS
TYPES = {"PRW041": {"FAFB": "CB1230", "MCNS": "PRW041"},
         "SMP582": {"FAFB": "SMP582", "MCNS": "SMP582"}}
VOLUMES = ("MCNS", "FAFB")
PRE = "#E69F00"
POST = "#0072B2"
SKEL = "#202020"
GNG = "rgba(148,103,189,0.08)"
THEME = {"FAFB": "rgba(255,127,14,0.02)",
         "MCNS": "rgba(31,119,180,0.02)"}
LCOL = "#CC79A7"
RCOL = "#009E73"
CONTRA = "#333333"
MEVPM = "MeVPMe12"
NEUPRINT_API = "https://neuprint.janelia.org/api/custom/custom"
NEUPRINT_DATASET = "male-cns:v1.0"


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[313 GATE FAIL] {msg}")


def norm_id(value) -> str:
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def load_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


M309 = load_module("m309_311", "309_pre_post_dv_skeleton.py")
M193 = load_module("m193_311", "193_clock_upstream_bilateral.py")


def _offline_client(*args, **kwargs):
    raise RuntimeError("offline: sites are injected")


def fafb_frames(cells: list[dict]) -> dict:
    ids = [cell["bodyId"] for cell in cells]
    path = FAFB / f"{FAFB_DS}_synapse_table.parquet"
    # Use the parquet schema via polars to avoid reading the table.
    import polars as pl
    names = pl.scan_parquet(path).collect_schema().names()
    pre_id = next(n for n in names if n.startswith("pre_root_id"))
    post_id = next(n for n in names if n.startswith("post_root_id"))
    frame = (
        pl.scan_parquet(path)
        .filter(pl.col(pre_id).is_in(ids) | pl.col(post_id).is_in(ids))
        .collect()
    )
    pre = frame.filter(pl.col(pre_id).is_in(ids)).select([
        pl.col("pre_x").alias("x"), pl.col("pre_y").alias("y"),
        pl.col("pre_z").alias("z"), pl.col(pre_id).alias("neuron_id"),
    ]).to_pandas()
    post = frame.filter(pl.col(post_id).is_in(ids)).select([
        pl.col("post_x").alias("x"), pl.col("post_y").alias("y"),
        pl.col("post_z").alias("z"), pl.col(post_id).alias("neuron_id"),
    ]).to_pandas()
    pre["bodyId"] = pre.neuron_id.astype(str)
    post["bodyId"] = post.neuron_id.astype(str)
    return {"pre": pre, "post": post}


def mcns_frames(cells: list[dict], all_sites: pd.DataFrame) -> dict:
    out = {}
    ids = {cell["bodyId"] for cell in cells}
    d = all_sites[all_sites.bodyId.isin(ids)]
    for role in ("pre", "post"):
        part = d[d.role == role]
        out[role] = pd.DataFrame({
            "x": part.x_raw.to_numpy(),
            "y": part.y_raw.to_numpy(),
            "z": part.z_raw.to_numpy(),
            "neuron_id": part.bodyId.astype(str).to_numpy(),
        })
    return out


def crop_box(path: Path):
    im = Image.open(path).convert("RGB")
    a = np.array(im)
    h, w, _ = a.shape
    a[:220, :, :] = 255
    a[-80:, :, :] = 255
    a[:, -450:, :] = 255
    low = a.min(2)
    spread = a.max(2) - low
    mask = (low < 190) | (spread > 45)
    ys, xs = np.where(mask)
    if not len(xs):
        fail(f"no ink in {path}")
    pad = 80
    return im, (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(w, int(xs.max()) + pad),
        min(h, int(ys.max()) + pad),
    )


def crop_box_full(path: Path):
    im = Image.open(path).convert("RGB")
    a = np.array(im)
    h, w, _ = a.shape
    a[:220, :, :] = 255
    a[-220:, :, :] = 255
    a[:, -450:, :] = 255
    mask = a.min(2) < 252
    ys, xs = np.where(mask)
    if not len(xs):
        fail(f"no full-mesh ink in {path}")
    pad = 30
    return im, (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(w, int(xs.max()) + pad),
        min(h, int(ys.max()) + pad),
    )


def fetch_mevpm_mcns_sites(info: pd.DataFrame) -> pd.DataFrame:
    if MEVPM_CACHE.exists():
        cached = pd.read_csv(MEVPM_CACHE, dtype={"bodyId": str})
        if set(cached.bodyId) == set(info.bodyId):
            return cached
    token = token_manager.get_neuprint_token()
    if not token:
        fail("no NeuPrint token for MeVPMe12 sites")
    rows = []
    for body_id in info.bodyId:
        query = (
            "MATCH (s:Synapse {bodyId:" + str(int(float(body_id))) + "}) "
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
                log(f"[313] MeVPMe12 {body_id} attempt {attempt + 1} "
                    f"failed: {type(exc).__name__}")
                time.sleep(3)
        if data is None:
            fail(f"MeVPMe12 site fetch failed for {body_id}")
        for owner, role, loc in data:
            if role not in ("pre", "post"):
                fail(f"unexpected synapse role {role}")
            x, y, z = loc["coordinates"]
            rows.append({
                "bodyId": norm_id(owner), "role": role,
                "x_raw": x, "y_raw": y, "z_raw": z,
            })
        log(f"[313] MeVPMe12 {body_id}: {len(data)} sites")
    frame = pd.DataFrame(rows)
    frame.to_csv(MEVPM_CACHE, index=False)
    return frame


def save_crop(source: Path, box, target: Path):
    im = Image.open(source).convert("RGB")
    im.crop(box).save(target)


def render_site_state(volume, key, state, pre, post, ids, crop=None, site_size=5.5):
    scene_dir = IMAGES / "_scenes" / f"{volume}_{key}_{state}"
    scene_dir.mkdir(parents=True, exist_ok=True)
    map_path = scene_dir / "layer_map.csv"
    M309.write_layer_map(map_path, key, ids)
    visual = VisualizeSkeleton(
        dataset=FAFB_DS if volume == "FAFB" else MCNS_DS,
        token="", client=None, output_dir=str(scene_dir),
        layer_map_csv=str(map_path), legend_mode="layer",
        skip_synapse=False, synapse_mode="pre_post",
        pre_post_scatter=True, synapse_size=site_size, synapse_alpha=0.7,
        skeleton_mode="line", neuron_alpha=0.85,
        brain_mesh="native", brain_mesh_color=THEME[volume],
        vnc_mesh=False, mesh_roi=["GNG"], mesh_color=[GNG],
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
        fail(f"{volume}/{key}/{state}: front views {len(fronts)}")
    return fronts[0]


def parse_swc(text: str, scale: float) -> pd.DataFrame:
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        p = s.split()
        if len(p) < 7:
            continue
        rows.append([int(p[0]), int(p[1]), float(p[2]), float(p[3]),
                     float(p[4]), float(p[5]), int(p[6])])
    d = pd.DataFrame(rows, columns=[
        "id", "type", "x", "y", "z", "r", "parent"])
    d[["x", "y", "z"]] *= scale
    return d


def load_swc(volume: str, body_id: str) -> pd.DataFrame:
    if volume == "FAFB":
        z = zipfile.ZipFile(
            FAFB / "sk_lod1_783_healed.zip")
        text = z.read(f"{body_id}.swc").decode()
        return parse_swc(text, 1 / 1000.0)
    text = zstandard.ZstdDecompressor().stream_reader(
        (be.CACHE / MCNS_DS / "skeletons" / "raw_skeletons" /
         f"{body_id}.swc.zst").open("rb")
    ).read().decode()
    return parse_swc(text, 8 / 1000.0)


def mevpm_pairs(volume: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    snap = M193.get_mapper_snapshot()
    if not snap.loaded:
        fail("type mapper unavailable")
    meta = M193.META[volume]
    cols = ["bodyId", "type", meta["side_col"]] + (
        ["rootSide"] if volume == "MCNS" else [])
    idx = pd.read_parquet(
        be.NEURON_INDEXES / meta["safe"] / "neuron_index.parquet",
        columns=cols)
    idx["bodyId"] = idx.bodyId.astype(str)
    idx["type"] = idx.type.fillna("").astype(str)
    side = [M193._side(v, volume) for v in idx[meta["side_col"]]]
    if volume == "MCNS":
        side = [s if s != "U" else M193._side(r, volume)
                for s, r in zip(side, idx["rootSide"])]
    side_of = dict(zip(idx.bodyId, side))
    native_of = dict(zip(idx.bodyId, idx.type))
    canon = M193._canon_maker(volume, meta["dsid"], snap)
    key_of = {b: (canon(t) if t else "") for b, t in native_of.items()}
    members = {b for b, k in key_of.items() if k == MEVPM}
    cache = pd.read_parquet(
        be.CACHE / meta["safe"] / "connections.parquet",
        columns=["bodyId_pre", "bodyId_post", "weight"])
    cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
    cache["bodyId_post"] = cache.bodyId_post.astype(str)
    c = cache.groupby(["bodyId_pre", "bodyId_post"], as_index=False).weight.sum()
    c = c[(c.weight >= 3) & (c.bodyId_pre != c.bodyId_post)]
    c["pre_key"] = c.bodyId_pre.map(key_of)
    c["post_key"] = c.bodyId_post.map(key_of)
    c = c[(c.pre_key == MEVPM) & (c.post_key == MEVPM)].copy()
    c["pre_side"] = c.bodyId_pre.map(side_of).fillna("U")
    c["post_side"] = c.bodyId_post.map(side_of).fillna("U")
    contra = c[(
        ((c.pre_side == "L") & (c.post_side == "R"))
        | ((c.pre_side == "R") & (c.post_side == "L"))
    )].copy()
    info = pd.DataFrame([
        {"bodyId": norm_id(b), "side": side_of[b],
         "native_type": native_of[b]}
        for b in sorted(members)
    ])
    contra["bodyId_pre"] = contra.bodyId_pre.map(norm_id)
    contra["bodyId_post"] = contra.bodyId_post.map(norm_id)
    return info, contra


def plot_mevpm(volume: str, view: str, info: pd.DataFrame,
               pairs: pd.DataFrame, target: Path):
    colors = {"L": "#D55E00", "R": "#0072B2"}
    labels = {}
    for side in ("L", "R"):
        ids = info[info.side == side].bodyId.tolist()
        for i, body_id in enumerate(ids, 1):
            labels[body_id] = f"{side}{i}"
    sweep = {}
    for body_id in info.bodyId:
        sweep[body_id] = load_swc(volume, body_id)
    fig, ax = plt.subplots(figsize=(5.4, 2.7))
    for body_id, d in sweep.items():
        side = info.loc[info.bodyId == body_id, "side"].iloc[0]
        by_id = d.set_index("id")
        segs = []
        for row in d.itertuples(index=False):
            if row.parent > 0 and row.parent in by_id.index:
                p = by_id.loc[row.parent]
                if view == "front":
                    segs.append([[p.x, p.y], [row.x, row.y]])
                else:
                    segs.append([[p.x, p.z], [row.x, row.z]])
        ax.add_collection(LineCollection(
            segs, colors=colors[side], linewidths=0.27, alpha=0.75))
    soma = {}
    for body_id, d in sweep.items():
        s = d[d.type == 1]
        if s.empty:
            s = d[d.parent == -1]
        s = s.iloc[0]
        soma[body_id] = (s.x, s.y) if view == "front" else (s.x, s.z)
        side = info.loc[info.bodyId == body_id, "side"].iloc[0]
        ax.scatter(*soma[body_id], s=34, color=colors[side],
                   edgecolor="white", linewidth=0.6, zorder=8)
    # Undirected pair: sum the two directions, draw one arc.
    und = pairs.copy()
    und["bodyId_pre"] = und.bodyId_pre.map(norm_id)
    und["bodyId_post"] = und.bodyId_post.map(norm_id)
    und["lo"] = [
        a if a < b else b
        for a, b in zip(und.bodyId_pre, und.bodyId_post)
    ]
    und["hi"] = [
        b if a < b else a
        for a, b in zip(und.bodyId_pre, und.bodyId_post)
    ]
    und = und.groupby(["lo", "hi"], as_index=False).weight.sum()
    for i, row in und.iterrows():
        if row.lo not in soma or row.hi not in soma:
            fail(f"MeVPMe12 edge endpoint missing: {row.lo}/{row.hi}")
        rad = 0.16 if i % 2 == 0 else -0.16
        ax.add_patch(FancyArrowPatch(
            soma[row.lo], soma[row.hi],
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-", color="#4D4D4D",
            linewidth=0.8 + float(row.weight) / 28.0,
            alpha=0.8, zorder=6,
        ))
    ax.set_aspect("equal")
    ax.axis("off")
    ax.margins(0.04)
    fig.savefig(target, dpi=300, bbox_inches="tight",
                pad_inches=0.04, facecolor="white")
    plt.close(fig)


def fafb_contra_synapses(info: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    pair_set = {
        (norm_id(a), norm_id(b))
        for a, b in zip(pairs.bodyId_pre, pairs.bodyId_post)
    }
    ids = set(info.bodyId)
    path = FAFB / f"{FAFB_DS}_synapse_table.parquet"
    import polars as pl
    names = pl.scan_parquet(path).collect_schema().names()
    pre_id = next(n for n in names if n.startswith("pre_root_id"))
    post_id = next(n for n in names if n.startswith("post_root_id"))
    frame = (
        pl.scan_parquet(path)
        .filter(pl.col(pre_id).is_in(ids) & pl.col(post_id).is_in(ids))
        .collect()
    )
    rows = []
    for row in frame.iter_rows(named=True):
        pre, post = norm_id(row[pre_id]), norm_id(row[post_id])
        if (pre, post) not in pair_set:
            continue
        rows.append({
            "bodyId_pre": pre, "bodyId_post": post,
            "x_pre": row["pre_x"], "y_pre": row["pre_y"],
            "z_pre": row["pre_z"], "x_post": row["post_x"],
            "y_post": row["post_y"], "z_post": row["post_z"],
            "weight": 1,
        })
    out = pd.DataFrame(rows)
    if len(out) != int(pairs.weight.sum()):
        fail(f"FAFB contra synapses {len(out)} vs 304 "
             f"{int(pairs.weight.sum())}")
    return out


def mcns_contra_synapses(info: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    pair_set = {
        (norm_id(a), norm_id(b))
        for a, b in zip(pairs.bodyId_pre, pairs.bodyId_post)
    }
    if MEVPM_CONTRA_CACHE.exists():
        cached = pd.read_csv(
            MEVPM_CONTRA_CACHE, dtype={"bodyId_pre": str,
                                       "bodyId_post": str})
        if len(cached) == int(pairs.weight.sum()):
            return cached
    token = token_manager.get_neuprint_token()
    if not token:
        fail("no NeuPrint token for MeVPMe12 contralateral synapses")
    rows = []
    for source in info.bodyId:
        side = info.loc[info.bodyId == source, "side"].iloc[0]
        targets = info.loc[info.side != side, "bodyId"].tolist()
        query = (
            "MATCH (s:Synapse {bodyId:" + str(int(float(source))) +
            ", type:'pre'})-[:SynapsesTo]->(t:Synapse {type:'post'}) "
            "WHERE t.bodyId IN [" +
            ",".join(str(int(float(t))) for t in targets) + "] "
            "RETURN s.bodyId AS pre, t.bodyId AS post, "
            "s.location AS sloc, t.location AS tloc"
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
                log(f"[313] MeVPMe12 synapse {source} attempt "
                    f"{attempt + 1} failed: {type(exc).__name__}")
                time.sleep(3)
        if data is None:
            fail(f"MeVPMe12 synapse query failed for {source}")
        for pre, post, sloc, tloc in data:
            pre, post = norm_id(pre), norm_id(post)
            if (pre, post) not in pair_set:
                continue
            rows.append({
                "bodyId_pre": pre, "bodyId_post": post,
                "x_pre": sloc["coordinates"][0],
                "y_pre": sloc["coordinates"][1],
                "z_pre": sloc["coordinates"][2],
                "x_post": tloc["coordinates"][0],
                "y_post": tloc["coordinates"][1],
                "z_post": tloc["coordinates"][2],
                "weight": 1,
            })
        log(f"[313] MeVPMe12 synapse source {source}: {len(data)} rows")
    out = pd.DataFrame(rows)
    if len(out) != int(pairs.weight.sum()):
        fail(f"MCNS contra synapses {len(out)} vs 304 "
             f"{int(pairs.weight.sum())}")
    out.to_csv(MEVPM_CONTRA_CACHE, index=False)
    return out


def render_mevpm_scene(volume: str, info: pd.DataFrame,
                       syn: pd.DataFrame) -> dict:
    scene_dir = IMAGES / "_scenes" / f"{volume}_MeVPMe12"
    scene_dir.mkdir(parents=True, exist_ok=True)
    map_path = scene_dir / "layer_map.csv"
    lines = [
        "layer,neuron,color,pre_synaptic_color,post_synaptic_color"
    ]
    for row in info.itertuples(index=False):
        color = LCOL if row.side == "L" else RCOL
        lines.append(
            f"{row.side},{row.bodyId},{color},{color},{color}")
    map_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    visual = VisualizeSkeleton(
        dataset=FAFB_DS if volume == "FAFB" else MCNS_DS,
        token="", client=None, output_dir=str(scene_dir),
        layer_map_csv=str(map_path), legend_mode="layer",
        skip_synapse=False, synapse_mode="scatter",
        synapse_colors=[CONTRA], synapse_alpha=0.95,
        synapse_size=10.0,
        min_synapse_num=1, skeleton_mode="tube", neuron_alpha=0.75,
        brain_mesh="native", brain_mesh_color=THEME[volume],
        vnc_mesh=False, mesh_roi=[],
        cache_neurons=True, cache_synapses=True,
        export_views=["front", "bottom"], export_method="webdriver",
        export_scale=2, show_fig=False, verbose="full",
    )
    if volume == "FAFB":
        visual._read_flywire_connection_frame = (
            lambda *args, **kwargs: syn.copy())
    else:
        visual._load_cached_synapses = (
            lambda *args, **kwargs: (syn.copy(), []))
    visual.plot_neurons()
    outs = {}
    for view in ("front", "bottom"):
        matches = sorted(scene_dir.glob(
            f"plot-3d_*/exported_views/*_{view}.png"))
        if len(matches) != 1:
            fail(f"{volume} MeVPMe12 {view}: {len(matches)} views")
        im, box = crop_box_full(matches[0])
        target = IMAGES / f"{volume}_MeVPMe12_{view}.png"
        im.crop(box).save(target)
        outs[view] = target
    return {
        "front": outs["front"],
        "bottom": outs["bottom"],
        "synapses": int(len(syn)),
    }


def main() -> int:
    log(f"[313] expansion images — {datetime.now():%Y-%m-%d %H:%M:%S}")
    for folder in (IMAGES, TABLES, RECORD):
        folder.mkdir(parents=True, exist_ok=True)
    cells = M309.load_cells()
    expected = M309.expected_counts()
    if not MCNS_CACHE.exists():
        fail(f"MCNS site cache missing: {MCNS_CACHE}")
    mcns_all = pd.read_csv(MCNS_CACHE, dtype={"bodyId": str})
    if not M309.validate_mcns_cache(mcns_all, expected):
        fail("MCNS site cache does not match 308")
    captions = {"part1": {}, "part2": {}}
    vsk.Client = _offline_client

    for volume in VOLUMES:
        for key in TYPES:
            ids = [cell["bodyId"] for cell in cells[(volume, key)]]
            if volume == "FAFB":
                frames = fafb_frames(cells[(volume, key)])
            else:
                frames = mcns_frames(cells[(volume, key)], mcns_all)
            pre, post = frames["pre"], frames["post"]
            want = expected[(volume, key)]
            if (len(pre), len(post)) != want:
                fail(f"{volume}/{key} sites {(len(pre), len(post))} "
                     f"vs 308 {want}")
            merged_src = render_site_state(
                volume, key, "merged", pre, post, ids)
            merge_im, box = crop_box_full(merged_src)
            merged_out = IMAGES / f"{volume}_{key}_merged.png"
            merge_im.crop(box).save(merged_out)
            for state in ("pre", "post"):
                src = render_site_state(
                    volume, key, state, pre, post, ids)
                out = IMAGES / f"{volume}_{key}_{state}.png"
                save_crop(src, box, out)
            captions["part1"][f"{volume}_{key}"] = {
                "pre": len(pre), "post": len(post),
                "merged": merged_out.name,
            }
            log(f"[313] {volume}/{key}: pre {len(pre)}, post {len(post)}")

    pair_rows = []
    for volume in VOLUMES:
        info, pairs = mevpm_pairs(volume)
        pairs.insert(0, "volume", volume)
        pair_rows.append(pairs)
        if volume == "FAFB":
            syn = fafb_contra_synapses(info, pairs)
        else:
            syn = mcns_contra_synapses(info, pairs)
        scene = render_mevpm_scene(volume, info, syn)
        captions["part2"][volume] = {
            "n_neurons": int(len(info)),
            "n_L": int((info.side == "L").sum()),
            "n_R": int((info.side == "R").sum()),
            "contra_pairs": int(len(pairs)),
            "contra_synapses": float(pairs.weight.sum()),
            "synapses": int(scene["synapses"]),
            "front": f"{volume}_MeVPMe12_front.png",
            "bottom": f"{volume}_MeVPMe12_bottom.png",
        }
        log(f"[313] {volume} MeVPMe12: {len(info)} neurons, "
            f"{len(pairs)} contra pairs / {scene['synapses']} synapses")
    pd.concat(pair_rows, ignore_index=True).to_csv(
        TABLES / "mevpm e12_contra_pairs.csv", index=False)
    (TABLES / "captions.json").write_text(
        json.dumps(captions, indent=2) + "\n", encoding="utf-8")

    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/313_expansion_images.py",
        "images": sorted(p.name for p in IMAGES.glob("*.png")),
        "captions": captions,
        "gates": {
            "part1_images": 12,
            "part2_images": 4,
            "site_counts_match_308": True,
        },
        "provenance": be.provenance(),
    }
    (FIG / "image_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    images = sorted(IMAGES.glob("*.png"))
    if len(images) != 16:
        fail(f"expected 16 images, got {len(images)}")
    log(f"[313] wrote {len(images)} images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())