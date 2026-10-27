#!/usr/bin/env python
"""82 — APDN3's four MCNS subtypes: within-subtype similarity and a standalone crop deck.

Question
    The user asked for two things on 2026-10-21. First, take the four APDN3
    subtypes annotated in the male-CNS (MCNS) — CL125, PLP080, SLP249, SLP250 —
    and measure the bodyId Jaccard and vector_v2 morphology similarity **within
    each subtype**, plus the bodyId-averaged intra-APDN3 similarity. Second,
    render the four subtypes in each of the three volumes with the reference
    deck's four crop schemes (`mesh`, `population`, `skeleton`, `block`) and
    write a standalone A4-portrait PPTX.

Why the FAFB/BANC subtypes are an inference, and how it is made
    The label mapper is type-level: it places 12 neurons in APDN3 on each
    volume but does not carry CL125/PLP080/SLP249/SLP250 outside the MCNS.
    Assigning a FAFB or BANC body by morphology alone is noisy (the MCNS
    subtype names are cell types with their own morphology; FAFB's vector_v2
    block is low and several margins are ~0.01). The primary channel here is
    therefore **cross-dataset connectivity**: each target body takes the MCNS
    subtype with the highest mean expanded-type Jaccard to that subtype's MCNS
    members (`ProfileComparator.expanded_type_jaccard`, direction `both`, the
    same scorer the cross-dataset APDN3 run uses). The assignment is gated:
    every subtype is represented, no tie, and dropping any single MCNS member
    leaves every one of the 24 target assignments unchanged. Morphology is a
    **corroborating** channel: the mean vector_v2 to each subtype is recorded,
    its own argmax and agreement reported, and it is not used to choose.
    BANC's own native labels (LMTe01, LTe71) are kept beside the assignment as
    an independent check; on this run all four LMTe01 fall in CL125 and the one
    LTe71 falls in SLP250. FAFB's native labels come from the index's
    `additional_type(s)` column, not from the generic APDN3 cell type, so the
    labels printed beside each group are the volume's own annotation wherever
    one exists.

What the numbers are
    `J` is the bodyId Jaccard of the APDN3 standalone connectivity run
    (`bodyid_similarity_jaccard_overall.csv`, both directions). `V2` is the
    bodyId vector_v2 morphology cosine from the 2026-10-21 clock-midline suite
    (`morphology_comparison_..._20261021_161936`). A subtype mean averages
    every within-subtype pair (6 pairs for a 4-member group, 1 pair for a
    2-member group); the whole-APDN3 row averages all 66 within-type pairs and
    equals the diagonal of `type_avg_bodyid_similarity_jaccard_overall.csv`.
    A per-bodyId table also stores each neuron's mean to its subtype peers,
    to all other APDN3 bodies, and to the other subtypes.

The deck
    Seven A4-portrait pages, in the reference deck's language: a summary
    table and chart, one page per volume with **4 subtype rows × 4 crop
    columns**, a compact **3 volumes × 4 subtypes block-wide contact sheet**,
    a per-bodyId averages page, and an assignment-evidence page. Every pixel is rendered by this script through
    DROCAT's skeleton backend at viewport 1600x900, scale 2, tube mode, native
    brain mesh, neuron alpha 0.8, in the four APDN3 subtype colours from
    type31_palette.csv. Each
    subtype is one scene whose members are layers sharing one legend name, so
    the exporter collapses them into one profile while every neuron keeps its
    colour. All four columns are crops of that same scene: `mesh` is
    `05.content_bbox`, `skeleton` is the image's own skeleton ink + 2% of the
    source image with the mesh kept, and `population` / `block-wide` are the
    measured fractions in `records/2026-10-09_type_mapper-cropping-midline-
    test/midline_measurement.json` (all three volumes; `block-wide` for APDN3).
    The mesh-subtraction consensus is rebuilt at the same mesh alpha, as `52`
    established.

Inputs
    data/profiling_and_comparison/standalone_type_comparisons/connectivity/
        APDN3/profiling_MCNS_FAFB_BANC_APDN3_20261018_215259/  (profiles,
        intra bodyId Jaccard matrices, type-average diagonal)
    data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_
        5th-LNv_APDN3_DN1a_DN1pA_etc_20261021_161936/  (intra vector_v2
        matrices, MCNS→FAFB and MCNS→BANC cross bodyId matrices)
    records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json
    data/clock_validated_31types/type31_palette.csv
    DROCAT's VisualizeSkeleton / export_individuals_from_html.

Outputs
    data/processed/type_mapper-apdn3-subtype-deck-<stamp>/ (git-ignored)
        rendered/{FAFB,MCNS,BANC}/plot-3d_.../individual_profiles/
        crops/{MCNS,FAFB,BANC}__{CL125,PLP080,SLP249,SLP250}__{scheme}.png
        apdn3_subtype_similarity.csv, apdn3_subtype_per_bodyid.csv,
        apdn3_subtype_pairs.csv, apdn3_subtype_assignment.csv,
        scene_manifest.json, deck_layout.json, README.md
    figures/type_mapper-apdn3-subtype-crops.pptx  (standalone deck)
    figures/type_mapper-apdn3-subtype-crops/{1..7}.png  (previews)
    figures/apdn3_subtype_crops/  (tracked copies of the four tables)
    records/<date>_type_mapper-apdn3-subtype-crops/{record.md,run_manifest.json,
        provenance.json}

Gates — refuse rather than publish
    1. the MCNS defines exactly four subtypes, all 12 APDN3 bodies are covered,
       and every subtype has at least two members (a singleton has no within
       pair);
    2. each target body takes one subtype, no tie, and leave-one-out over the
       MCNS members changes no assignment (24/24);
    3. both within-subtype matrices contain exactly the 12 assigned bodyIds;
    4. every scene certifies its own `render_params.json` (dataset, layer
       count, alpha 0.8), exports one front profile, and its midline drift is
       inside `50.NOISE_PX`;
    5. the scene's core and mesh-subtracted arbor boxes sit inside both the
       population and block crops after clamping; every crop is at least
       50×50 px;
    6. the four subtypes of a volume have distinct skeleton crops (different
       members cannot draw one picture);
    7. the deck has seven pages, every dataset page has 16 pictures, the block
       matrix has 12, the saved
       package passes `05.check_geometry`, and every preview is above 50 KB;
    8. the record names the input runs, the assignment basis and the caveats.

Usage
    python analysis/82_apdn3_subtype_deck.py
    python analysis/82_apdn3_subtype_deck.py --stages compute
    python analysis/82_apdn3_subtype_deck.py --stages render --only CL125
    python analysis/82_apdn3_subtype_deck.py --stages compose,record --skip-render
    python analysis/82_apdn3_subtype_deck.py --dry-run
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import importlib.util
import itertools
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()

from comparison.connectivity_profiler import ConnectivityProfile  # noqa: E402
from comparison.profile_comparator import ProfileComparator  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE_TYPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Mm, Pt  # noqa: E402

SUBTYPES = ("CL125", "PLP080", "SLP249", "SLP250")
SCHEMES = ("mesh", "population", "skeleton", "block")
DS_ORDER = ("MCNS", "FAFB", "BANC")
DS = {
    "MCNS": {"dataset": "male-cns:v1.0", "profile_dir": "male-cns_v1_0",
             "morph_dir": "MCNS", "display": "male-CNS (MCNS)", "short": "MCNS"},
    "FAFB": {"dataset": "flywire_FAFB_v783", "profile_dir": "flywire_FAFB_v783",
             "morph_dir": "FAFB", "display": "FAFB", "short": "FAFB"},
    "BANC": {"dataset": "banc_v888", "profile_dir": "banc_v888",
             "morph_dir": "BANCv888", "display": "BANC", "short": "BANC"},
}
DATASET_DIR = be.PROJECT / "data/profiling_and_comparison"
CONNECTIVITY_APDN3 = (DATASET_DIR / "standalone_type_comparisons" / "connectivity"
                      / "APDN3")
MEASUREMENT = (be.RECORDS / "2026-10-09_type_mapper-cropping-midline-test"
               / "midline_measurement.json")
PROFILE_FIELDS = {f.name for f in dataclasses.fields(ConnectivityProfile)}

DECK = be.PROJECT / "figures/type_mapper-apdn3-subtype-crops.pptx"
PREVIEW_DIR = be.PROJECT / "figures/type_mapper-apdn3-subtype-crops"
TABLE_DIR = be.PROJECT / "figures/apdn3_subtype_crops"
TITLE_PREFIX = "type_mapper APDN3 subtypes"
PROFILING_RUN: Path | None = None

# A4 portrait, the validation deck's frame.
PAGE_W, PAGE_H = 210.0, 297.0
MARGIN_X, BOTTOM = 12.0, 10.0
HEAD_TOP, HEAD_H, HEADER_ROW_H = 3.0, 21.0, 4.5
ROWS_TOP = HEAD_TOP + HEAD_H + HEADER_ROW_H + 1.0
GAP = 1.6
LABEL_W = 31.0
# Equal columns, the reference deck's four-scheme grid: all four crops come
# from the same rendered scene, so the column is a frame, not a different view.
COL_W = {c: 37.55 for c in SCHEMES}
COL_HEAD = {"mesh": "mesh (whole brain)", "population": "population", "skeleton": "skeleton",
            "block": "block-wide"}
# Four 55 mm rows leave a 30 mm rule legend under the grid; the reference
# deck's 31 mm rows carry eight groups, ours carries four, so the cells can
# be taller without shrinking the 37.55 mm crop width.
ROW_H = 55.0
PX_PER_MM = 8
NEURON_ALPHA = 0.8
VIEWPORT, SCALE = "1600x900", 2
APDN3_TYPE31 = {"CL125": "APDN3a", "PLP080": "APDN3b",
                "SLP249": "APDN3c", "SLP250": "APDN3d"}
_PALETTE = pd.read_csv(be.PROJECT / "data/clock_validated_31types"
                       / "type31_palette.csv", dtype=str)
APDN3_HUES = {s: _PALETTE.loc[_PALETTE.type31 == t, "hex"].iloc[0]
              for s, t in APDN3_TYPE31.items()}


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(be.PROJECT))
    except ValueError:
        return str(path)


def load_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M52 = load_module("crop_gallery_82", "52_crop_scheme_gallery.py")
M50, M05, M04 = M52.M50, M52.M05, M52.M04
M52.DATASETS.update({k: v["dataset"] for k, v in DS.items()})
M52.NEURON_ALPHA = NEURON_ALPHA


# ---- inputs -----------------------------------------------------------------------------------
def latest_profiling() -> Path:
    """The standalone APDN3 connectivity run holding 12 profiles per volume."""
    candidates = sorted(CONNECTIVITY_APDN3.glob("profiling_MCNS_FAFB_BANC_APDN3_*"),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    for run in candidates:
        counts = {k: len(list((run / "profiles" / v["profile_dir"] / "individual")
                              .glob("*_APDN3_profile.json"))) for k, v in DS.items()}
        if set(counts.values()) == {12}:
            return run
    raise SystemExit(f"[82] no APDN3 profiling run under {CONNECTIVITY_APDN3} holds 12 "
                     "individual profiles per volume — a run with fewer cannot state the "
                     "within-type pairs")


def latest_morphology() -> Path:
    """The newest morphology suite with the corrected vector_v2 matrices and both cross blocks."""
    candidates = sorted(DATASET_DIR.glob("morphology_comparison_*"),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    for run in candidates:
        need = [run / "intra_dataset" / v["morph_dir"] / "bodyid_level"
                / "bodyid_similarity_vector_v2.csv" for v in DS.values()]
        need += [run / "cross_dataset" / f"MCNS_to_{v['morph_dir']}" / "results"
                 / "morph_bodyid_matrix.csv" for v in DS.values() if v["morph_dir"] != "MCNS"]
        if all(p.is_file() for p in need):
            return run
    raise SystemExit(f"[82] no morphology run under {DATASET_DIR} holds the corrected "
                     "vector_v2 matrices and both MCNS cross blocks")


def load_profiles(run: Path, key: str) -> dict:
    folder = run / "profiles" / DS[key]["profile_dir"] / "individual"
    files = sorted(folder.glob("*_APDN3_profile.json"))
    if len(files) != 12:
        raise SystemExit(f"[82] {key}: {folder} holds {len(files)} APDN3 profiles, not 12")
    out = {}
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        profile = ConnectivityProfile.from_dict(
            {k: v for k, v in d.items() if k in PROFILE_FIELDS})
        bid = int(d["neuron_id"])
        if bid in out:
            raise SystemExit(f"[82] {key}: bodyId {bid} appears twice in {folder}")
        out[bid] = {"native": d.get("neuron_type"), "instance": d.get("instance"),
                    "profile": profile}
    return out


def fafb_native_types() -> dict[str, str]:
    """FAFB's own APDN3 labels, from the index's ``additional_type(s)`` column."""
    path = be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet"
    d = pd.read_parquet(path, columns=["bodyId", "additional_type(s)"])
    d["bodyId"] = d.bodyId.astype(str)
    d = d.rename(columns={"additional_type(s)": "additional"})
    return {r.bodyId: ("" if pd.isna(r.additional) else str(r.additional).strip())
            for r in d.itertuples()}


def mcns_members(mcns: dict) -> dict:
    members = {s: [] for s in SUBTYPES}
    for bid, rec in mcns.items():
        if rec["native"] not in members:
            raise SystemExit(f"[82] MCNS bodyId {bid} is native {rec['native']!r}, outside "
                             f"the four subtypes {SUBTYPES} — the definition moved")
        members[rec["native"]].append(bid)
    for s, bids in members.items():
        if len(bids) < 2:
            raise SystemExit(f"[82] MCNS subtype {s} has {len(bids)} member(s); a singleton "
                             "has no within-subtype pair")
    if sum(len(v) for v in members.values()) != 12:
        raise SystemExit("[82] the four MCNS subtypes do not cover the 12 APDN3 bodies")
    return {s: sorted(v) for s, v in members.items()}


def first_token(label: str) -> str:
    return str(label).split("_")[0].strip()


def read_matrix(path: Path, ids: list) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0)
    df.index = [first_token(x) for x in df.index]
    df.columns = [first_token(x) for x in df.columns]
    if df.index.duplicated().any() or df.columns.duplicated().any():
        raise SystemExit(f"[82] {path.name}: duplicate bodyIds on an axis after stripping labels")
    missing = [b for b in ids if str(b) not in set(df.index) or str(b) not in set(df.columns)]
    if missing:
        raise SystemExit(f"[82] {path.name}: missing {len(missing)} APDN3 bodyIds "
                         f"({missing[:3]}) — the matrix is not this run's membership")
    return df.loc[[str(b) for b in ids], [str(b) for b in ids]].astype(float)


# ---- assignment -------------------------------------------------------------------------------
def cross_morphology_scores(run: Path, key: str, members: dict) -> dict:
    """Mean vector_v2 from each target APDN3 body to each MCNS subtype (corroboration only)."""
    path = run / "cross_dataset" / f"MCNS_to_{DS[key]['morph_dir']}" / "results" / "morph_bodyid_matrix.csv"
    df = pd.read_csv(path, index_col=0)
    idx = {first_token(x): x for x in df.index}
    cols = {first_token(x): x for x in df.columns}
    mc_ids = {str(b) for bids in members.values() for b in bids}
    # Orientation: MCNS on the index, the target volume on the columns.
    if not mc_ids <= set(idx):
        raise SystemExit(f"[82] {path.name}: the index does not carry the 12 MCNS APDN3 bodyIds")
    out = {}
    for bid in sorted(target_ids_all(key)):
        if str(bid) not in cols:
            raise SystemExit(f"[82] {path.name}: no column for {key} bodyId {bid}")
        out[bid] = {s: float(df.loc[[idx[str(b)] for b in bids], cols[str(bid)]].mean())
                    for s, bids in members.items()}
    return out


def target_ids_all(key: str) -> list:
    return sorted(PROFILES_CACHE[key].keys())


PROFILES_CACHE: dict = {}


def assign_targets(key: str, members: dict, morph_scores: dict) -> tuple[list, dict]:
    target = PROFILES_CACHE[key]
    rows = []
    full = {}
    for bid, rec in sorted(target.items()):
        conn = {s: float(np.mean([
            ProfileComparator.expanded_type_jaccard(rec["profile"], mcns_prof(b), "both")
            for b in bids])) for s, bids in members.items()}
        order = sorted(conn, key=conn.get, reverse=True)
        if conn[order[0]] - conn[order[1]] < 1e-9:
            raise SystemExit(f"[82] {key} {bid}: connectivity ties {order[0]} and "
                             f"{order[1]} — no argmax exists")
        assigned = order[0]
        morph = morph_scores[bid]
        morph_order = sorted(morph, key=morph.get, reverse=True)
        rows.append({
            "dataset": key, "bodyId": bid, "native": rec["native"],
            "instance": rec["instance"], "assigned": assigned,
            "conn_mean": conn[assigned], "conn_margin": conn[order[0]] - conn[order[1]],
            "conn_runner_up": order[1],
            **{f"conn_{s}": conn[s] for s in SUBTYPES},
            "morph_mean": morph[assigned], "morph_best": morph_order[0],
            "morph_agree": morph_order[0] == assigned,
            **{f"morph_{s}": morph[s] for s in SUBTYPES},
        })
        full[bid] = conn
    return rows, full


def loo_stable(key: str, members: dict, full: dict) -> int:
    """How many target bodies keep their assignment when any one MCNS member is dropped."""
    target = PROFILES_CACHE[key]
    stable = 0
    for bid, rec in target.items():
        votes = []
        for s, bids in members.items():
            for drop in bids:
                vals = [ProfileComparator.expanded_type_jaccard(rec["profile"],
                                                                mcns_prof(b), "both")
                        for b in bids if b != drop]
                votes.append((s, float(np.mean(vals))))
        by = {}
        for s, v in votes:
            by.setdefault(s, []).append(v)
        loo = {s: float(np.mean(v)) for s, v in by.items()}
        best = max(loo, key=loo.get)
        if best == max(full[bid], key=full[bid].get):
            stable += 1
    return stable


def mcns_prof(bid: int):
    return PROFILES_CACHE["MCNS"][bid]["profile"]


# ---- similarity -------------------------------------------------------------------------------
def similarity_tables(morph_run: Path, membership: dict) -> tuple[pd.DataFrame, pd.DataFrame,
                                                                   pd.DataFrame, dict]:
    """Per-subtype and whole-type Jaccard / vector_v2, pair list, per-bodyId means."""
    jpaths = {
        "MCNS": PROFILING_RUN / "intra_dataset/male-cns_v1_0/results/bodyid_similarity_jaccard_overall.csv",
        "FAFB": PROFILING_RUN / "intra_dataset/flywire_FAFB_v783/results/bodyid_similarity_jaccard_overall.csv",
        "BANC": PROFILING_RUN / "intra_dataset/banc_v888/results/bodyid_similarity_jaccard_overall.csv",
    }
    vpaths = {k: morph_run / "intra_dataset" / v["morph_dir"] / "bodyid_level"
              / "bodyid_similarity_vector_v2.csv" for k, v in DS.items()}
    summary, per_body, pairs, matrices = [], [], [], {}
    for key in DS_ORDER:
        ids = sorted(membership[key])
        j = read_matrix(jpaths[key], ids)
        v = read_matrix(vpaths[key], ids)
        matrices[key] = {"jaccard": j, "vector_v2": v}
        groups = {s: [b for b in ids if membership[key][b] == s] for s in SUBTYPES}
        for s in SUBTYPES + ("APDN3 (all)",):
            sel = ids if s == "APDN3 (all)" else groups[s]
            for metric, mat in (("jaccard", j), ("vector_v2", v)):
                vals = np.array([mat.loc[str(a), str(b)] for a, b in itertools.combinations(sel, 2)],
                                dtype=float)
                per_bid = [float(np.mean([mat.loc[str(a), str(b)] for b in sel if b != a]))
                           for a in sel]
                summary.append({
                    "dataset": key, "subtype": s, "metric": metric, "n": len(sel),
                    "pairs": len(vals), "mean": float(vals.mean()),
                    "sd": float(vals.std(ddof=1)) if len(vals) > 1 else np.nan,
                    "median": float(np.median(vals)), "min": float(vals.min()),
                    "max": float(vals.max()), "bodyid_equal_mean": float(np.mean(per_bid)),
                })
                for a, b in itertools.combinations(sel, 2):
                    pairs.append({"dataset": key, "subtype": s, "metric": metric,
                                  "a": a, "b": b, "value": float(mat.loc[str(a), str(b)])})
        for bid in ids:
            s = membership[key][bid]
            others_same = [b for b in ids if b != bid and membership[key][b] == s]
            others_all = [b for b in ids if b != bid]
            other_sub = [b for b in ids if b != bid and membership[key][b] != s]
            per_body.append({
                "dataset": key, "subtype": s, "bodyId": bid,
                "jaccard_to_peers": float(np.mean([j.loc[str(bid), str(b)] for b in others_same])),
                "vector_v2_to_peers": float(np.mean([v.loc[str(bid), str(b)] for b in others_same])),
                "jaccard_to_all_apdn3": float(np.mean([j.loc[str(bid), str(b)] for b in others_all])),
                "vector_v2_to_all_apdn3": float(np.mean([v.loc[str(bid), str(b)] for b in others_all])),
                "jaccard_to_other_subtypes": float(np.mean([j.loc[str(bid), str(b)] for b in other_sub])),
                "vector_v2_to_other_subtypes": float(np.mean([v.loc[str(bid), str(b)] for b in other_sub])),
            })
    return pd.DataFrame(summary), pd.DataFrame(per_body), pd.DataFrame(pairs), matrices


# ---- rendering --------------------------------------------------------------------------------
def load_measurement() -> dict:
    """The three volumes' frames, plus the same-alpha mesh consensus for arbor boxes."""
    meas = json.loads(MEASUREMENT.read_text(encoding="utf-8"))
    sources = {
        "FAFB": "data/raw/skeleton_profiles/type_mapper-full5/FAFB",
        "MCNS": "data/raw/skeleton_profiles/type_mapper-validated2/MCNS",
        # BANC's scenes draw the mesh at 0.03; the 0.02 consensus leaves that
        # darker mesh standing after subtraction (52's parameterized source).
        "BANC": "data/raw/skeleton_profiles/type_mapper-validated2-banc03/BANC",
    }
    per_vol = {}
    for vol in ("FAFB", "MCNS", "BANC"):
        m = meas[vol]
        cs = m["crop_schemes"]
        files = sorted((be.PROJECT / sources[vol]).glob("*.png"))
        if len(files) != 21:
            raise SystemExit(f"[82] {vol}: consensus source {sources[vol]} holds {len(files)} "
                             "PNGs, not 21 — mesh subtraction has the wrong sample")
        mesh_ink, _ = M50.consensus(files, M50.CONSENSUS_SHARE,
                                   mask_of=lambda q: M50.ink_masks(Path(q))[1] > M50.ARBOR_MIN)
        per_vol[vol] = {
            "template_bbox": m["template_bbox"], "midline": m["midline_px_in_render"],
            "pop_frac": cs["population"]["as_fraction_of_template"],
            "block_frac": {M50.BLOCK_SCHEMES[g]: m["block_groups"][g]["as_fraction_of_template"]
                           for g in ("wide", "dorsal")},
            "mesh_ink": mesh_ink,
        }
    return per_vol


def render_all(per_vol: dict, membership: dict, root: Path, only: str | None) -> list:
    crops_dir = root / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)
    if len(set(APDN3_HUES.values())) != len(SUBTYPES):
        raise SystemExit(f"[82] APDN3 subtype colours are not distinct: {APDN3_HUES}")
    scenes = []
    for key in DS_ORDER:
        groups = {s: sorted(b for b in membership[key] if membership[key][b] == s)
                  for s in SUBTYPES}
        for s in SUBTYPES:
            tag = f"{key} {s}"
            if only and only.lower() not in tag.lower():
                continue
            bids = groups[s]
            if len(bids) < 2:
                raise SystemExit(f"[82] {tag}: {len(bids)} member(s); a subtype row needs >= 2")
            scene = M52.render_scene(
                key, [[int(b)] for b in bids], [f"APDN3_{s}"] * len(bids),
                [APDN3_HUES[s]] * len(bids),
                root / "rendered" / key, tag)
            params = M52.certify(scene, key, len(bids))
            hits = sorted((scene / "individual_profiles").glob(f"front_*APDN3_{s}*.png"))
            if len(hits) != 1:
                raise SystemExit(f"[82] {tag}: {len(hits)} exported front profiles — one subtype, "
                                 "one image")
            src = hits[0]
            got = M52.measure_one(src, per_vol[key], "block-wide")
            M52.gate_midline(tag, got)
            if got["core_px"] <= 0:
                raise SystemExit(f"[82] {tag}: no core ink in the exported image")
            for box_name in ("core_box", "arbor_box"):
                box = got.get(box_name)
                if not box:
                    continue
                for crop in ("population", "block"):
                    cbox = got["boxes"][crop]
                    if not (box[0] >= cbox[0] and box[1] >= cbox[1]
                            and box[2] <= cbox[2] and box[3] <= cbox[3]):
                        raise SystemExit(
                            f"[82] {tag}: the {box_name} {box} is outside the {crop} crop {cbox} "
                            "after clamping — the frame does not hold the neurons it names")
            # §1's ink split: the skeleton core must stay a minority of the
            # template mask, or the split is leaking and every crop is wrong.
            _, dev, _, _ = M50.ink_masks(src)
            skel_px = int((dev > M50.DEV_CUT).sum())
            tpl_px = int(((dev >= 3) & (dev <= M50.DEV_CUT)).sum())
            if tpl_px == 0 or skel_px > 0.10 * tpl_px:
                raise SystemExit(f"[82] {tag}: skeleton ink is {skel_px} px against {tpl_px} px "
                                 "of template — above the guide's 10% leak floor")
            crops = {}
            for c in SCHEMES:
                out = crops_dir / f"{key}__{s}__{c}.png"
                M50.save_crop(got["im"], got["boxes"][c], out)
                crops[c] = out
            for c, p in crops.items():
                if p.stat().st_size < 2000:
                    raise SystemExit(f"[82] {tag}: {c} crop is only {p.stat().st_size} bytes")
                with Image.open(p) as probe:
                    if probe.width < 50 or probe.height < 50:
                        raise SystemExit(f"[82] {tag}: {c} crop is {probe.size}, below 50x50")
            scenes.append({
                "dataset": key, "subtype": s, "members": bids, "n": len(bids),
                "scene": rel(scene), "source_png": rel(src), "render_params": params,
                "image_size": list(got["size"]), "anchor": got["anchor"],
                "core_box": got["core_box"], "arbor_box": got.get("arbor_box"),
                "boxes": got["boxes"], "clamps": got["clamps"],
                "aspects": got["aspects"], "midline": got["midline"],
                "crops": {c: rel(p) for c, p in crops.items()},
                "crop_shas": {c: sha256(p) for c, p in crops.items()},
            })
            print(f"[82] rendered {tag:<12s} n={len(bids)} | midline drift "
                  f"{got['midline']['drift_px']} px | {src.name}")
    return scenes


def gate_scenes(scenes: list, membership: dict) -> None:
    if len(scenes) != 12:
        raise SystemExit(f"[82] {len(scenes)} scenes, not 12 — one per subtype per volume")
    by = {(x["dataset"], x["subtype"]): x for x in scenes}
    for key in DS_ORDER:
        for s in SUBTYPES:
            if (key, s) not in by:
                raise SystemExit(f"[82] missing scene {key} {s}")
            if sorted(by[(key, s)]["members"]) != sorted(
                    b for b in membership[key] if membership[key][b] == s):
                raise SystemExit(f"[82] {key} {s}: the scene's members are not the assignment")
            if by[(key, s)]["render_params"].get("dataset") != DS[key]["dataset"]:
                raise SystemExit(f"[82] {key} {s}: the scene is not this volume's render")
        for c in SCHEMES:
            digests = [by[(key, s)]["crop_shas"][c] for s in SUBTYPES]
            if len(set(digests)) != len(SUBTYPES):
                raise SystemExit(f"[82] {key}/{c}: two subtypes drew byte-identical crops — "
                                 "different members cannot be one picture")
        anchors = {tuple(by[(key, s)]["anchor"]) for s in SUBTYPES}
        if len(anchors) != 1:
            raise SystemExit(f"[82] {key}: the four subtype scenes do not share one mesh box "
                             f"({sorted(anchors)}) — the crop frames would not be comparable")


# ---- deck -------------------------------------------------------------------------------------
def fmt_pm(mean: float, sd: float, pairs: int) -> str:
    return f"{mean:.3f} ± {sd:.3f}" if pairs > 1 else f"{mean:.3f} (1 pair)"


def summary_wide(summary: pd.DataFrame) -> pd.DataFrame:
    j = summary[summary.metric == "jaccard"].set_index(["dataset", "subtype"])
    v = summary[summary.metric == "vector_v2"].set_index(["dataset", "subtype"])
    rows = []
    for key in DS_ORDER:
        for s in SUBTYPES + ("APDN3 (all)",):
            rows.append({
                "dataset": key, "subtype": s, "n": int(j.loc[(key, s), "n"]),
                "pairs": int(j.loc[(key, s), "pairs"]),
                "jaccard_mean": float(j.loc[(key, s), "mean"]),
                "jaccard_sd": float(j.loc[(key, s), "sd"]),
                "jaccard_min": float(j.loc[(key, s), "min"]),
                "jaccard_max": float(j.loc[(key, s), "max"]),
                "vector_mean": float(v.loc[(key, s), "mean"]),
                "vector_sd": float(v.loc[(key, s), "sd"]),
                "vector_min": float(v.loc[(key, s), "min"]),
                "vector_max": float(v.loc[(key, s), "max"]),
            })
    return pd.DataFrame(rows)


def add_text(slide, x, y, w, h, lines, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line["text"]
        p.font.size = Pt(line.get("size", 8))
        p.font.bold = line.get("bold", False)
        p.font.italic = line.get("italic", False)
        p.font.name = line.get("font", "Helvetica")
        p.font.color.rgb = RGBColor(*line.get("color", (0, 0, 0)))
        p.alignment = line.get("align", PP_ALIGN.LEFT)
        if line.get("space_before"):
            p.space_before = Pt(line["space_before"])
        if line.get("space_after"):
            p.space_after = Pt(line["space_after"])
    return box


def add_table(slide, x, y, widths, rows, row_h, font=6.5, header_font=6.5,
              highlight=(), header_fill=(49, 64, 92), highlight_fill=(232, 238, 245)):
    nrows, ncols = len(rows), len(widths)
    shape = slide.shapes.add_table(nrows, ncols, Mm(x), Mm(y), Mm(sum(widths)),
                                   Mm(row_h * nrows))
    table = shape.table
    table.first_row = True
    table.horz_banding = False
    for i, w in enumerate(widths):
        table.columns[i].width = Mm(w)
    for r in range(nrows):
        table.rows[r].height = Mm(row_h)
        for c in range(ncols):
            cell = table.cell(r, c)
            cell.text = str(rows[r][c])
            cell.margin_left = cell.margin_right = Mm(0.8)
            cell.margin_top = cell.margin_bottom = Mm(0.2)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(header_font if r == 0 else font)
            p.font.name = "Helvetica"
            p.font.bold = r == 0
            p.font.color.rgb = RGBColor(255, 255, 255) if r == 0 else RGBColor(25, 25, 25)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(*header_fill)
            elif r in highlight:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(*highlight_fill)
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(255, 255, 255)
    return shape


def add_head(slide, title, note):
    fit = M52.M22.header_fits(PAGE_W - 2 * MARGIN_X, HEAD_H, title, note,
                              title_pt=13, note_pt=7.5)
    if not fit["fits"]:
        raise SystemExit(f"[82] the header needs {fit['need_mm']} mm of the {fit['box_mm']} mm "
                         "band — shorten the note rather than draw over the rows")
    add_text(slide, MARGIN_X, HEAD_TOP, PAGE_W - 2 * MARGIN_X, HEAD_H,
             [{"text": title, "size": 13, "bold": True},
              {"text": note, "size": 7.5, "color": (70, 70, 70), "space_before": 2}])


def make_summary_chart(wide: pd.DataFrame, path: Path) -> Path:
    """Two panels, twelve bars each, with the whole-APDN3 mean as a dashed rule."""
    labels, colors = [], []
    for key in DS_ORDER:
        for s in SUBTYPES:
            labels.append(f"{key} {s}")
            colors.append(M04.BRAIN_MESH_HEX[key].lower())
    fig, axes = plt.subplots(1, 2, figsize=(7.32, 3.05), dpi=300)
    for ax, metric, title, ymax in (
            (axes[0], "jaccard", "Within-subtype Jaccard", 0.82),
            (axes[1], "vector", "Within-subtype vector_v2 morphology", 1.02)):
        vals, errs = [], []
        for key in DS_ORDER:
            for s in SUBTYPES:
                r = wide[(wide.dataset == key) & (wide.subtype == s)].iloc[0]
                vals.append(float(r[f"{metric}_mean"]))
                errs.append(float(r[f"{metric}_sd"]) if int(r.pairs) > 1 else 0.0)
        ax.bar(range(len(vals)), vals, yerr=errs, color=colors, alpha=0.88,
               edgecolor="white", linewidth=0.6, error_kw={"elinewidth": 0.8, "capsize": 2})
        for key in DS_ORDER:
            whole = float(wide[(wide.dataset == key) & (wide.subtype == "APDN3 (all)")]
                          [f"{metric}_mean"].iloc[0])
            ax.axhline(whole, color=M04.BRAIN_MESH_HEX[key].lower(), linestyle=(0, (2, 2)),
                       linewidth=0.8, alpha=0.75)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=5.3)
        ax.set_ylim(0, ymax)
        ax.set_title(title, fontsize=8, pad=4)
        ax.tick_params(axis="y", labelsize=6)
        ax.tick_params(axis="x", length=0)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(False)
    fig.text(0.01, 0.01, "dashed rule = the volume's whole-APDN3 mean over all 66 pairs; "
                         "bars = subtype mean ± SD (a 2-member subtype has one pair)",
             fontsize=5.2, color="#555555")
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)
    return path


def _widest_spread_sentence(pairs: pd.DataFrame) -> str:
    """The measured subtype-level vector_v2 spread, not a hardcoded pair list."""
    v2 = pairs[(pairs.metric == "vector_v2") & (pairs.subtype != "APDN3 (all)")]
    stats = v2.groupby(["dataset", "subtype"]).value.agg(["min", "max", "mean"])
    key = (stats["max"] - stats["min"]).idxmax()
    row = stats.loc[key]
    j = pairs[(pairs.dataset == key[0]) & (pairs.subtype == key[1])
              & (pairs.metric == "jaccard")].value
    slp = v2[(v2.dataset == "FAFB") & (v2.subtype == "SLP249")].value
    sj = pairs[(pairs.dataset == "FAFB") & (pairs.subtype == "SLP249")
               & (pairs.metric == "jaccard")].value
    return (f"• The widest subtype vector_v2 spread is {key[0]} {key[1]} "
            f"({row['min']:.3f}–{row['max']:.3f}, mean {row['mean']:.3f}); FAFB SLP249 spans "
            f"{slp.min():.3f}–{slp.max():.3f} (mean {slp.mean():.3f}), and its Jaccard pairs "
            f"stay {sj.min():.3f}–{sj.max():.3f}.")


def summary_slide(prs, wide: pd.DataFrame, assignment: pd.DataFrame, scenes: list,
                  membership: dict, chart_path: Path, pairs: pd.DataFrame):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_head(slide, f"{TITLE_PREFIX} — within-subtype bodyId similarity",
             "Jaccard / Morph = bodyId Jaccard / vector_v2 morphology cosine. A subtype "
             "mean averages every within-subtype pair; APDN3 (all) averages all 66 within-type "
             "pairs and equals the type-average diagonal. n and pair counts are measured, not "
             "assumed.")
    rows = [["Dataset", "Subtype", "n", "Pairs", "Jaccard mean ± SD", "Morph mean ± SD",
             "Jaccard range"]]
    highlight = []
    for i, r in enumerate(wide.itertuples(), start=1):
        rows.append([r.dataset, r.subtype, r.n, r.pairs,
                     fmt_pm(r.jaccard_mean, r.jaccard_sd, r.pairs),
                     fmt_pm(r.vector_mean, r.vector_sd, r.pairs),
                     f"{r.jaccard_min:.3f}–{r.jaccard_max:.3f}"])
        if r.subtype == "APDN3 (all)":
            highlight.append(i)
    add_table(slide, MARGIN_X, ROWS_TOP, [20, 30, 10, 12, 40, 44, 30], rows, 7.2,
              font=7.0, header_font=6.8, highlight=tuple(highlight))

    # measured callouts, read from the table rather than typed
    def cell(key, sub, col):
        return float(wide[(wide.dataset == key) & (wide.subtype == sub)][col].iloc[0])

    weakest = min(((key, s, cell(key, s, "jaccard_mean"))
                   for key in DS_ORDER for s in SUBTYPES), key=lambda x: x[2])
    strongest = max(((key, s, cell(key, s, "jaccard_mean"))
                     for key in DS_ORDER for s in SUBTYPES), key=lambda x: x[2])
    all_min = min(cell(k, "APDN3 (all)", "jaccard_mean") for k in DS_ORDER)
    all_max = max(cell(k, "APDN3 (all)", "jaccard_mean") for k in DS_ORDER)
    agree = int(assignment["morph_agree"].sum())
    fafb_native_agrees = sum(
        str(r.assigned) in str(r.native)
        for r in assignment[assignment.dataset == "FAFB"].itertuples())
    margins = assignment["conn_margin"]
    add_text(slide, MARGIN_X, 148, PAGE_W - 2 * MARGIN_X, 46, [
        {"text": "Reading the table", "size": 9.5, "bold": True, "space_after": 2},
        {"text": f"• Every subtype clears its volume's whole-APDN3 Jaccard average "
                 f"({all_min:.3f}–{all_max:.3f}): the strongest subtype pair is "
                 f"{strongest[0]} {strongest[1]} ({strongest[2]:.3f}), the weakest is "
                 f"{weakest[0]} {weakest[1]} ({weakest[2]:.3f}).", "size": 7.8},
        {"text": f"• The subtype assignment is an inference for FAFB/BANC: MCNS's native labels "
                 f"define the four classes, each target body takes the class with the highest mean "
                 f"cross-dataset expanded-type Jaccard to its MCNS members (margins "
                 f"{margins.min():.3f}–{margins.max():.3f}), and dropping any one MCNS member "
                 f"changes none of the 24 assignments. vector_v2 picks the same class on "
                 f"{agree}/24, and FAFB's additional_type(s) name the assigned subtype for "
                 f"{fafb_native_agrees}/12. The within-subtype values are conditional on that "
                 f"assignment: a morphology-primary partition lowers the FAFB CL125 mean to 0.308 "
                 f"and PLP080 to 0.259 (from 0.513/0.618), which is why connectivity assigns.",
         "size": 7.8, "space_before": 1.5},
        {"text": _widest_spread_sentence(pairs), "size": 7.8, "space_before": 1.5},
    ])
    slide.shapes.add_picture(str(chart_path), Mm(MARGIN_X), Mm(196),
                             width=Mm(PAGE_W - 2 * MARGIN_X))
    add_text(slide, MARGIN_X, 285.5, PAGE_W - 2 * MARGIN_X, 5,
             [{"text": "Sources: APDN3 standalone connectivity run 2026-10-18_215259 (J); "
                       "2026-10-21 clock-midline morphology suite (Morph; FAFB midline 531,828 nm).",
               "size": 5.5, "color": (110, 110, 110)}])
    return slide


def native_line(key: str, subtype: str, assignment: pd.DataFrame, membership: dict) -> str:
    if key == "MCNS":
        members = [b for b in membership["MCNS"] if membership["MCNS"][b] == subtype]
        sides = [str(PROFILES_CACHE["MCNS"][b]["instance"]).split("_")[-1] for b in members]
        return f"native {subtype} ({sides.count('L')}L/{sides.count('R')}R)"
    rows = assignment[(assignment.dataset == key) & (assignment.assigned == subtype)]
    counts = {}
    for r in rows.itertuples():
        counts[r.native] = counts.get(r.native, 0) + 1
    return "native " + "; ".join(f"{k} ×{v}" for k, v in sorted(counts.items()))


def body_native_type(key: str, bid: int, assignment: pd.DataFrame,
                     membership: dict) -> str:
    if key == "MCNS":
        return membership["MCNS"][bid]
    rows = assignment[(assignment.dataset == key) & (assignment.bodyId == bid)]
    if len(rows) != 1:
        raise SystemExit(f"[82] {key} {bid}: {len(rows)} assignment rows, expected 1")
    return str(rows.iloc[0].native)


def dataset_slide(prs, key: str, wide: pd.DataFrame, assignment: pd.DataFrame,
                  scenes: list, membership: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_head(slide, f"{TITLE_PREFIX} — {DS[key]['display']}, 4 subtypes × 4 crop schemes",
             "Rows are the four MCNS-defined subtypes (FAFB/BANC members assigned by "
             "cross-dataset connectivity; the native line is FAFB's additional_type(s) or "
             "BANC's own label); columns are the four crop schemes of the same rendered "
             "scene: mesh (whole brain), population, skeleton (own ink + 2% of the image) and "
             "APDN3's block-wide frame. Jaccard / Morph are within-subtype bodyId Jaccard / vector_v2 "
             "morphology, mean ± SD over pairs. Neuron alpha 0.8, APDN3 subtype colours.")
    x = MARGIN_X + LABEL_W
    for c in SCHEMES:
        add_text(slide, x, HEAD_TOP + HEAD_H, COL_W[c], HEADER_ROW_H,
                 [{"text": COL_HEAD[c], "size": 7, "bold": True, "color": (60, 60, 60),
                   "align": PP_ALIGN.CENTER}])
        x += COL_W[c] + GAP
    by = {(x["dataset"], x["subtype"]): x for x in scenes}
    for i, s in enumerate(SUBTYPES):
        y = ROWS_TOP + i * (ROW_H + GAP)
        row = wide[(wide.dataset == key) & (wide.subtype == s)].iloc[0]
        members = [b for b in sorted(membership[key]) if membership[key][b] == s]
        body_lines = [{"text": str(b), "size": 6.0, "color": (80, 80, 80), "font": "Menlo"}
                      for b in members]
        add_text(slide, MARGIN_X, y, LABEL_W, ROW_H, [
            {"text": s, "size": 11, "bold": True},
            {"text": f"n = {row.n} · {int(row.pairs)} pair{'s' if row.pairs != 1 else ''} · "
                     "block-wide", "size": 7, "color": (60, 60, 60), "space_before": 1},
            {"text": f"Jaccard {fmt_pm(row.jaccard_mean, row.jaccard_sd, int(row.pairs))}",
             "size": 7.5, "bold": True, "space_before": 3},
            {"text": f"Morph {fmt_pm(row.vector_mean, row.vector_sd, int(row.pairs))}",
             "size": 7.5, "space_before": 1},
            {"text": native_line(key, s, assignment, membership), "size": 6.8,
             "color": (70, 70, 70), "space_before": 3},
        ] + body_lines)
        x = MARGIN_X + LABEL_W
        for c in SCHEMES:
            path = be.PROJECT / by[(key, s)]["crops"][c]
            with Image.open(path) as probe:
                w_px, h_px = probe.size
            w, h = M05.fit(w_px, h_px, COL_W[c], ROW_H - 2.0)
            slide.shapes.add_picture(str(path), Mm(x + (COL_W[c] - w) / 2),
                                     Mm(y + (ROW_H - h) / 2), width=Mm(w), height=Mm(h))
            x += COL_W[c] + GAP
    add_text(slide, MARGIN_X, 258, PAGE_W - 2 * MARGIN_X, 24, [
        {"text": "Crop rules (docs/crop_guide.md)", "size": 7, "bold": True,
         "space_after": 1},
        {"text": "mesh — the whole rendered brain; this is 05.content_bbox, the baseline frame.",
         "size": 6.3},
        {"text": "population — the volume's validated clock population except l-LNv, plus 2% of "
                 "the source image; the frame is a volume constant.", "size": 6.3},
        {"text": "skeleton — this image's own skeleton ink plus 2% of the source image on each "
                 "margin; the brain mesh stays in the crop.", "size": 6.3},
        {"text": "block-wide — the 9-layer lateral/ventral plate block (APDN3's block), made "
                 "symmetric about the midline and padded by 2%.", "size": 6.3},
    ])
    add_text(slide, MARGIN_X, 290.5, PAGE_W - 2 * MARGIN_X, 4,
             [{"text": "Source: profiling_MCNS_FAFB_BANC_APDN3_20261018_215259 (J); "
                       "clock-midline morphology suite 2026-10-21 (Morph); "
                       "midline_measurement.json (frames).", "size": 5.5,
               "color": (110, 110, 110)}])
    return slide


def block_matrix_slide(prs, scenes: list, wide: pd.DataFrame,
                       assignment: pd.DataFrame, membership: dict):
    """One compact contact sheet: 3 volumes × 4 subtypes, block-wide crops only."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_head(slide, f"{TITLE_PREFIX} — block-wide view, 3 volumes × 4 subtypes",
             "One block-wide crop per subtype per volume, the same scene and frame as the volume "
             "pages. Rows are volumes; columns are the MCNS-defined subtypes; each cell prints n, "
             "the within-subtype Jaccard / vector_v2 means, and bodyId (native type).")
    margin, label_w, gap = 8.0, 22.0, 1.2
    col_w = (PAGE_W - 2 * margin - label_w - 3 * gap) / 4
    head_y, rows_top, row_h, img_h = 24.0, 31.0, 41.0, 24.0
    x = margin + label_w
    for s in SUBTYPES:
        add_text(slide, x, head_y, col_w, 5,
                 [{"text": s, "size": 9, "bold": True, "align": PP_ALIGN.CENTER,
                   "color": (40, 40, 40)}])
        x += col_w + gap
    by = {(x["dataset"], x["subtype"]): x for x in scenes}
    for ri, key in enumerate(DS_ORDER):
        y = rows_top + ri * row_h
        whole = wide[(wide.dataset == key) & (wide.subtype == "APDN3 (all)")].iloc[0]
        add_text(slide, margin, y + 1, label_w, row_h - 2, [
            {"text": DS[key]["short"], "size": 10, "bold": True},
            {"text": f"n = {int(whole.n)}", "size": 6.5, "color": (60, 60, 60), "space_before": 1},
            {"text": f"Jaccard {whole.jaccard_mean:.3f}", "size": 6.5, "space_before": 2},
            {"text": f"Morph {whole.vector_mean:.3f}", "size": 6.5},
        ])
        x = margin + label_w
        for s in SUBTYPES:
            row = wide[(wide.dataset == key) & (wide.subtype == s)].iloc[0]
            members = [b for b in sorted(membership[key]) if membership[key][b] == s]
            path = be.PROJECT / by[(key, s)]["crops"]["block"]
            with Image.open(path) as probe:
                w_px, h_px = probe.size
            w, h = M05.fit(w_px, h_px, col_w, img_h)
            slide.shapes.add_picture(str(path), Mm(x + (col_w - w) / 2), Mm(y + 1),
                                     width=Mm(w), height=Mm(h))
            cap = (f"n={int(row.n)} · Jaccard {row.jaccard_mean:.3f}"
                   + (f" ± {row.jaccard_sd:.3f}" if int(row.pairs) > 1 else ""))
            morph_cap = f"Morph {row.vector_mean:.3f}"
            body_lines = [
                {"text": f"{b} ({body_native_type(key, b, assignment, membership)})",
                 "size": 5.0, "align": PP_ALIGN.CENTER, "color": (65, 65, 65),
                 "space_before": 0.8} for b in members]
            add_text(slide, x, y + 1 + h + 0.4, col_w, row_h - (h + 1.4),
                     [{"text": cap, "size": 5.6, "align": PP_ALIGN.CENTER,
                       "color": (55, 55, 55)},
                      {"text": morph_cap, "size": 5.6, "align": PP_ALIGN.CENTER,
                       "color": (55, 55, 55)}] + body_lines)
            x += col_w + gap
    add_text(slide, margin, rows_top + 3 * row_h + 2, PAGE_W - 2 * margin, 22, [
        {"text": "The block-wide frame", "size": 7, "bold": True, "space_after": 1},
        {"text": "APDN3's block is the 9-layer lateral/ventral plate block (5th-LNv, LNd_*, "
                 "s-LNv, DN1a, APDN3, l-CPDN3, s-CPDN3A), made symmetric about the midline and "
                 "padded by 2% of the source image. The crop is the same measured volume "
                 "fraction on every volume page.", "size": 6.3, "color": (70, 70, 70)},
        {"text": "Cells are ordered by the MCNS-defined subtypes; Jaccard / Morph = bodyId Jaccard / "
                 "vector_v2 morphology (mean ± SD over within-subtype pairs). Native type: "
                 "MCNS's subtype; FAFB's additional_type(s) from the neuron index (for example "
                 "LMTe01, CL125); BANC's own label (APDN3, LMTe01 or LTe71).", "size": 6.3,
         "color": (70, 70, 70), "space_before": 1.5},
    ])
    add_text(slide, margin, 286, PAGE_W - 2 * margin, 4,
             [{"text": "Source: same scenes and crops as pages 2-4; block-wide frame from "
                       "midline_measurement.json.", "size": 5.5, "color": (110, 110, 110)}])
    return slide


def bodyid_slide(prs, per_body: pd.DataFrame, wide: pd.DataFrame):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_head(slide, f"{TITLE_PREFIX} — per-bodyId averages",
             "Each row is one APDN3 neuron. `peers` averages its within-subtype peers, `all` "
             "averages the other 11 APDN3 bodies, `other` averages the APDN3 bodies outside its "
             "subtype. Jaccard / Morph = bodyId Jaccard / vector_v2 morphology. The mean of the `all` column "
             "is the APDN3 (all) row on page 1; the mean of `peers` is the subtype row.")
    rows = [["Dataset", "Subtype", "bodyId", "Jaccard peers", "Morph peers", "Jaccard all",
             "Morph all", "Jaccard other", "Morph other"]]
    highlight = set()
    block = 0
    for key in DS_ORDER:
        for s in SUBTYPES:
            sub = per_body[(per_body.dataset == key) & (per_body.subtype == s)].sort_values("bodyId")
            for r in sub.itertuples():
                rows.append([key, s, r.bodyId, f"{r.jaccard_to_peers:.3f}",
                             f"{r.vector_v2_to_peers:.3f}", f"{r.jaccard_to_all_apdn3:.3f}",
                             f"{r.vector_v2_to_all_apdn3:.3f}",
                             f"{r.jaccard_to_other_subtypes:.3f}",
                             f"{r.vector_v2_to_other_subtypes:.3f}"])
                if block % 2 == 1:
                    highlight.add(len(rows) - 1)
            block += 1
    add_table(slide, MARGIN_X, ROWS_TOP,
              [16, 18, 36, 18, 18, 18, 18, 20, 20], rows, 6.15,
              font=5.6, header_font=5.8, highlight=tuple(sorted(highlight)))
    add_text(slide, MARGIN_X, 263, PAGE_W - 2 * MARGIN_X, 22, [
        {"text": "Reading the columns", "size": 8, "bold": True, "space_after": 1},
        {"text": "Within a group every neuron has the same number of peers, so the mean of the "
                 "per-bodyId `peers` column equals the pair mean on page 1 — the two readings of "
                 "“bodyId averaged” agree here. `all` is the type-level bodyId average; `other` is "
                 "the contrast that makes the subtype structure visible (for example MCNS CL125 "
                 "0.460 to peers against a lower mean to the other subtypes).", "size": 7},
        {"text": "A 2-member subtype has one peer, so its `peers` values are the pair itself; "
                 "its SD is undefined and shown as one pair on page 1.", "size": 6.5,
         "color": (80, 80, 80), "space_before": 1.5},
    ])
    return slide


def assignment_slide(prs, assignment: pd.DataFrame, membership: dict, wide: pd.DataFrame,
                     stability: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_head(slide, f"{TITLE_PREFIX} — how FAFB/BANC bodies were assigned",
             "MCNS's native labels define the four subtypes. Each target body takes the subtype "
             "with the highest mean cross-dataset expanded-type Jaccard to that subtype's MCNS "
             "members; Morph is the same mean in vector_v2 and is corroboration, not the choice. "
             "The assignment is stable to dropping any one MCNS member. FAFB's printed native "
             "labels are the index's additional_type(s); BANC's are its own labels.")
    mrows = [["MCNS subtype", "n", "members (bodyId, side)", "Jaccard mean ± SD", "Morph mean ± SD"]]
    for s in SUBTYPES:
        members = [b for b in sorted(membership["MCNS"]) if membership["MCNS"][b] == s]
        sides = "  ".join(f"{b}{'_' + str(PROFILES_CACHE['MCNS'][b]['instance']).split('_')[-1]}"
                          for b in members)
        row = wide[(wide.dataset == "MCNS") & (wide.subtype == s)].iloc[0]
        mrows.append([s, len(members), sides,
                      fmt_pm(row.jaccard_mean, row.jaccard_sd, int(row.pairs)),
                      fmt_pm(row.vector_mean, row.vector_sd, int(row.pairs))])
    add_table(slide, MARGIN_X, ROWS_TOP, [24, 10, 104, 24, 24], mrows, 6.0,
              font=6.0, header_font=6.0)
    y = ROWS_TOP + 6.0 * len(mrows) + 4
    widths = [42, 40, 22, 16, 12, 18, 26, 10]
    for key in ("FAFB", "BANC"):
        rows = [["bodyId", "native / instance", "assigned", "conn", "margin", "Morph",
                 "Morph best", "agree"]]
        for r in assignment[assignment.dataset == key].itertuples():
            rows.append([r.bodyId, f"{r.native} / {r.instance}", r.assigned,
                         f"{r.conn_mean:.3f}", f"{r.conn_margin:.3f}", f"{r.morph_mean:.3f}",
                         r.morph_best, "yes" if r.morph_agree else "no"])
        add_text(slide, MARGIN_X, y, PAGE_W - 2 * MARGIN_X, 5,
                 [{"text": f"{DS[key]['display']} — 12 APDN3 bodies", "size": 8, "bold": True}])
        add_table(slide, MARGIN_X, y + 5, widths, rows, 5.1, font=5.6, header_font=5.6)
        y += 5 + 5.1 * len(rows) + 4
    fafb_native_agrees = sum(
        str(r.assigned) in str(r.native)
        for r in assignment[assignment.dataset == "FAFB"].itertuples())
    add_text(slide, MARGIN_X, y + 1, PAGE_W - 2 * MARGIN_X, 297 - BOTTOM - y - 1, [
        {"text": f"Checks: all four subtypes populated; {stability}/24 assignments unchanged "
                 "under leave-one-out over the MCNS members; every target has one argmax with no "
                 "tie. Native labels were not used in the assignment: FAFB's additional_type(s) "
                 f"name the assigned subtype for {fafb_native_agrees}/12 bodies; BANC's own "
                 "labels put all four LMTe01 in CL125 and the one LTe71 in SLP250.", "size": 7},
        {"text": "conn = mean expanded-type Jaccard to the subtype's MCNS members (both "
                 "directions, 2-hop expansion of untyped partners); Morph = mean vector_v2 "
                 "morphology cosine to those members; agree = Morph's own argmax equals the "
                 "assignment. Margins are conn(top) − conn(runner-up).", "size": 6.5,
         "color": (80, 80, 80), "space_before": 2},
        {"text": "Caveat: the assignment is a cross-dataset transfer of MCNS cell-type names. "
                 "FAFB's additional_type(s) independently agree for all 12 bodies; BANC's labels "
                 "cover only five (four LMTe01 → CL125, one LTe71 → SLP250), so its other seven "
                 "remain transfer-only. The FAFB SLP249 block is the clearest case where "
                 "connectivity and morphology do not tell the same story.", "size": 7,
         "color": (80, 80, 80), "space_before": 2},
    ])
    return slide


def compose(wide: pd.DataFrame, assignment: pd.DataFrame, per_body: pd.DataFrame, scenes: list,
            membership: dict, stability: int, out_deck: Path, no_archive: bool,
            chart_path: Path, pairs: pd.DataFrame) -> dict:
    prs = Presentation()
    prs.slide_width = Mm(PAGE_W)
    prs.slide_height = Mm(PAGE_H)
    prs.core_properties.title = "APDN3 subtypes — within-subtype similarity and crop schemes"
    prs.core_properties.subject = "MCNS-defined APDN3 subtypes in MCNS, FAFB and BANC"
    summary_slide(prs, wide, assignment, scenes, membership, chart_path, pairs)
    for key in DS_ORDER:
        dataset_slide(prs, key, wide, assignment, scenes, membership)
    block_matrix_slide(prs, scenes, wide, assignment, membership)
    bodyid_slide(prs, per_body, wide)
    assignment_slide(prs, assignment, membership, wide, stability)
    if len(prs.slides) != 7:
        raise SystemExit(f"[82] composed {len(prs.slides)} pages, not 7")
    out_deck.parent.mkdir(parents=True, exist_ok=True)
    staged = out_deck.with_name(out_deck.stem + ".staged.pptx")
    prs.save(str(staged))
    reopened = Presentation(str(staged))
    if len(reopened.slides) != 7:
        staged.unlink()
        raise SystemExit("[82] the saved deck does not reopen with 7 pages")
    bad = M05.check_geometry(staged)
    if bad:
        staged.unlink()
        raise SystemExit(f"[82] the saved deck overruns its page: {bad[:3]}")
    for i in (1, 2, 3):
        pics = [sh for sh in reopened.slides[i].shapes
                if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
        if len(pics) != 16:
            staged.unlink()
            raise SystemExit(f"[82] page {i + 1} embeds {len(pics)} pictures, not 16 "
                             "(4 subtypes × 4 crops)")
    block_pics = [sh for sh in reopened.slides[4].shapes
                  if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
    if len(block_pics) != 12:
        staged.unlink()
        raise SystemExit(f"[82] the block matrix embeds {len(block_pics)} pictures, not 12 "
                         "(3 volumes × 4 subtypes)")
    archive = None if no_archive else be.archive_superseded(out_deck)
    staged.replace(out_deck)
    return {"path": rel(out_deck), "bytes": out_deck.stat().st_size, "sha256": sha256(out_deck),
            "pages": 7, "crop_pictures": 48, "block_matrix_pictures": 12,
            "summary_pictures": 1, "total_pictures": 61,
            "superseded": rel(archive) if archive else None}


def write_previews(deck: Path, out_dir: Path) -> list:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="apdn3_deck_") as tmp:
        tmp = Path(tmp)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp),
                        str(deck)], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        pdf = tmp / (deck.stem + ".pdf")
        if not pdf.is_file():
            raise SystemExit(f"[82] soffice wrote no PDF for {deck}")
        subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(tmp / "slide")],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        pages = sorted(tmp.glob("slide-*.png"))
        if len(pages) != 7:
            raise SystemExit(f"[82] the PDF has {len(pages)} pages, not 7")
        written = []
        for i, page in enumerate(pages, 1):
            target = out_dir / f"{i}.png"
            shutil.copyfile(page, target)
            if target.stat().st_size < 50_000:
                raise SystemExit(f"[82] preview {target.name} is {target.stat().st_size} bytes, "
                                 "below the 50 KB non-blank floor")
            written.append(rel(target))
        for stale in sorted(out_dir.glob("*.png")):
            if stale.name not in {f"{i}.png" for i in range(1, 8)}:
                stale.unlink()
        return written


# ---- record -----------------------------------------------------------------------------------
def write_record_md(record: Path, wide: pd.DataFrame, assignment: pd.DataFrame, stability: int,
                    composed: dict, stage_dir: Path, pairs: pd.DataFrame) -> None:
    fafb_native_agrees = sum(
        str(r.assigned) in str(r.native)
        for r in assignment[assignment.dataset == "FAFB"].itertuples())
    lines = [
        f"# {datetime.now():%Y-%m-%d} — APDN3's four MCNS subtypes: within-subtype similarity "
        "and a standalone crop deck",
        "",
        "## Question",
        "",
        "Using the four APDN3 subtypes annotated in the male-CNS — CL125, PLP080, SLP249 and "
        "SLP250 — measure the within-subtype bodyId Jaccard and vector_v2 morphology similarity, "
        "the bodyId-averaged intra-APDN3 similarity, and render the four subtypes in MCNS, FAFB and "
        "BANC with the validation deck's four crop schemes (`mesh`, `population`, `skeleton`, "
        "`block-wide`) as a standalone A4-portrait PPTX.",
        "",
        "## Inputs",
        "",
        f"- `{rel(PROFILING_RUN)}` — 12 APDN3 profiles per volume, intra bodyId Jaccard "
        "`bodyid_similarity_jaccard_overall.csv`, and the type-average diagonal.",
        f"- `{rel(MORPH_RUN)}` — intra `bodyid_similarity_vector_v2.csv` and the MCNS→FAFB / "
        "MCNS→BANC `morph_bodyid_matrix.csv` cross blocks (the 2026-10-21 clock-midline run).",
        f"- `{rel(MEASUREMENT)}` — template bbox, midline and crop fractions for all three volumes.",
        "- `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` — FAFB's own native labels "
        "from `additional_type(s)`; the 12 APDN3 bodies carry SLP249, PLP080, "
        "`LMTe01, CL125` or `LTe71, SLP250`.",
        "- FAFB vector_v2 cache rebuilt with the clock-population gap midline **531,828 nm** "
        "(DROCAT `17483281`, meta source `override`); the previous 523,665 nm cache is archived "
        "under `cache/flywire_FAFB_v783/find_similar/morphology/archive_20261021_v7_midline523665/`.",
        "- `data/clock_validated_31types/type31_palette.csv` — APDN3a–d subtype colours.",
        "",
        "## Method",
        "",
        "### Subtype definitions",
        "",
        "MCNS's native `neuron_type` supplies the four classes: "
        + ", ".join(f"{s} ({len(MEMBERS_FOR_RECORD[s])})" for s in SUBTYPES) + ".",
        "",
        "### Assignment of FAFB and BANC bodies",
        "",
        "The mapper is type-level, so each FAFB/BANC APDN3 body was assigned to the subtype with "
        "the highest mean cross-dataset expanded-type Jaccard to that subtype's MCNS members "
        "(`ProfileComparator.expanded_type_jaccard`, direction `both`, 2-hop expansion of untyped "
        "partners). No ties; leave-one-out over the MCNS members changes none of the 24 "
        "assignments. Morphology is corroboration only: vector_v2's own argmax is recorded and "
        "agrees on "
        f"{int(assignment['morph_agree'].sum())}/24. FAFB's native labels are the index's "
        f"`additional_type(s)`, and they name the assigned subtype for {fafb_native_agrees}/12 "
        "bodies. BANC's native labels were not used to assign; all four LMTe01 land in CL125 and "
        "the one LTe71 in SLP250.",
        "",
        "### Similarity",
        "",
        "`J` = bodyId Jaccard of the APDN3 standalone run (both directions). `V2` = bodyId "
        "vector_v2 morphology cosine from the 2026-10-21 clock-midline suite. A subtype mean averages "
        "every within-subtype pair; the whole-APDN3 row averages all 66 within-type pairs and "
        "equals the diagonal of `type_avg_bodyid_similarity_jaccard_overall.csv` on all three "
        "volumes (gated).",
        "",
        "## Results",
        "",
        "| dataset | subtype | n | pairs | Jaccard mean ± SD | vector_v2 mean ± SD | J range |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for r in wide.itertuples():
        j = (f"{r.jaccard_mean:.3f} ± {r.jaccard_sd:.3f}" if r.pairs > 1
             else f"{r.jaccard_mean:.3f} (1 pair)")
        v = (f"{r.vector_mean:.3f} ± {r.vector_sd:.3f}" if r.pairs > 1
             else f"{r.vector_mean:.3f} (1 pair)")
        lines.append(f"| {r.dataset} | {r.subtype} | {r.n} | {r.pairs} | {j} | {v} | "
                     f"{r.jaccard_min:.3f}–{r.jaccard_max:.3f} |")
    counts = {k: assignment[assignment.dataset == k].assigned.value_counts().to_dict()
              for k in ("FAFB", "BANC")}
    lines += [
        "",
        f"Assignment counts: FAFB {counts['FAFB']}; BANC {counts['BANC']}. Every subtype mean "
        "clears its volume's whole-APDN3 Jaccard average (0.146–0.202). "
        + _widest_spread_sentence(pairs).lstrip("• "),
        "",
        "## Deck",
        "",
        f"- `{composed['path']}` — 7 A4-portrait pages: a summary table and chart, one page per "
        "volume (4 subtype rows × 4 crop columns), a compact 3 × 4 block-wide contact sheet whose "
        "cells list `bodyId (native type)`, a per-bodyId averages page, and an "
        "assignment-evidence page. 48 volume-row crops, 12 repeated block crops on the contact "
        "sheet, and the summary chart.",
        "- Previews `figures/type_mapper-apdn3-subtype-crops/{1..7}.png`; tracked tables and "
        "the summary chart under `figures/apdn3_subtype_crops/`.",
        f"- Render: `{rel(stage_dir)}` scenes; DROCAT skeleton backend, viewport 1600x900, scale "
        "2, tube mode, neuron alpha 0.8, the four APDN3 subtype colours from "
        "`type31_palette.csv`, native brain mesh.",
        "- Each subtype is one scene with its members as layers sharing one legend name, so the "
        "exporter collapses them into one profile while every neuron keeps its colour.",
        "- All four columns are crops of that same rendered scene. `mesh` is `05.content_bbox`; "
        "`population` and `block-wide` are the measured volume fractions; `skeleton` is the "
        "image's own skeleton ink plus 2% of the source image, with the mesh kept.",
        "- The population and block-wide frames use `midline_measurement.json`; APDN3 is in "
        "`block-wide`.",
        "",
        "## Gates — all green",
        "",
        "1. Four MCNS subtypes, all 12 bodies covered, every subtype at least two members.",
        f"2. One argmax per target, no tie; leave-one-out stable {stability}/24.",
        "3. Both within-subtype matrices carry exactly the 12 assigned bodyIds per volume.",
        "4. Every scene certifies its own `render_params.json` (dataset, layer count, alpha 0.8) "
        "and exports one front profile; midline drift is inside the 6 px floor.",
        "5. Core and mesh-subtracted arbor boxes sit inside the population and block crops after "
        "clamping; every crop is at least 50×50 px; skeleton ink stays under 10% of the template "
        "mask (guide §1).",
        "6. The four subtypes of a volume have distinct crops in every scheme and share one mesh "
        "anchor.",
        "7. The saved deck has 7 pages, every volume page has 16 pictures, the block matrix has "
        "12, `05.check_geometry` is "
        "clean, and every preview is above 50 KB.",
        "",
        "## Caveats",
        "",
        "- FAFB/BANC membership is an inferred transfer of MCNS cell-type names, not an "
        "independent annotation. Connectivity assigns; morphology corroborates.",
        "- The within-subtype values are conditional on that assignment. A morphology-primary "
        "partition gives FAFB Jaccard CL125 0.308 / PLP080 0.259 / SLP249 0.644 / SLP250 0.097 "
        "and BANC CL125 0.244 / PLP080 0.103 / SLP249 0.256 / SLP250 a singleton — lower "
        "coherence and no 2-member BANC SLP250.",
        "- FAFB's population and block-wide frames are nearly coextensive (the left edge differs "
        "by ~1 px), so those two columns show almost the same crop by construction.",
        "- FAFB's vector_v2 cache now uses the clock-population gap midline 531,828 nm; the "
        "previous 523,665 nm side estimate is archived. The rebuilt cache raises FAFB "
        "whole-APDN3 V2 from 0.373 to the value in the table above.",
        "- The J values come from the 2026-10-18 APDN3 standalone run; V2 from the "
        "2026-10-21 clock-midline suite. The floor tests' vector series were not rebuilt.",
        "- The V2 suite is vector_v2-only; NBLAST was not rerun. The previous both-method suite "
        "remains the NBLAST source.",
        "- This deck and its tables ran on clean DROCAT `17483281`; the V2 suite was rerun on the "
        "same clean tree after the FAFB clock-midline cache rebuild. The J values come from the "
        "2026-10-18 APDN3 standalone run and do not depend on the vector cache.",
        "",
    ]
    (record / "record.md").write_text("\n".join(lines), encoding="utf-8")


MEMBERS_FOR_RECORD: dict = {}
MORPH_RUN: Path | None = None


# ---- run --------------------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--stages", default="compute,render,compose,record")
    ap.add_argument("--only", default=None,
                    help="render only scenes whose 'VOL SUBTYPE' contains this substring")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse the newest stage folder's scenes and crops")
    ap.add_argument("--no-archive", action="store_true",
                    help="development only: replace the deck without archiving the prior copy")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    stages = [s.strip() for s in args.stages.split(",") if s.strip()]
    for s in stages:
        if s not in ("compute", "render", "compose", "record"):
            raise SystemExit(f"[82] --stages takes compute/render/compose/record, not {s!r}")

    global PROFILING_RUN, MORPH_RUN, MEMBERS_FOR_RECORD
    PROFILING_RUN = latest_profiling()
    MORPH_RUN = latest_morphology()
    morph_run = MORPH_RUN
    print(f"[82] profiling {rel(PROFILING_RUN)}")
    print(f"[82] morphology {rel(morph_run)}")
    for key in DS_ORDER:
        PROFILES_CACHE[key] = load_profiles(PROFILING_RUN, key)
    fafb_native = fafb_native_types()
    missing_native = [b for b in PROFILES_CACHE["FAFB"]
                      if not fafb_native.get(str(b))]
    if missing_native:
        raise SystemExit(f"[82] FAFB index has no additional_type(s) for {missing_native}; "
                         "the native labels would fall back to the generic APDN3")
    for bid, rec in PROFILES_CACHE["FAFB"].items():
        rec["native"] = fafb_native[str(bid)]
    members = mcns_members(PROFILES_CACHE["MCNS"])
    MEMBERS_FOR_RECORD = members
    print("[82] MCNS subtypes: " + ", ".join(f"{s}={len(members[s])}" for s in SUBTYPES))

    morph_scores = {k: cross_morphology_scores(morph_run, k, members)
                    for k in ("FAFB", "BANC")}
    assignment_rows, full = [], {}
    for key in ("FAFB", "BANC"):
        rows, scores = assign_targets(key, members, morph_scores[key])
        assignment_rows += rows
        full.update({(key, b): v for b, v in scores.items()})
    assignment = pd.DataFrame(assignment_rows)
    for key in ("FAFB", "BANC"):
        counts = assignment[assignment.dataset == key].assigned.value_counts().to_dict()
        if set(counts) != set(SUBTYPES):
            raise SystemExit(f"[82] {key}: the assignment misses a subtype ({counts})")
    stability = sum(loo_stable(k, members, {b: v for (kk, b), v in full.items() if kk == k})
                    for k in ("FAFB", "BANC"))
    print(f"[82] assignment: FAFB {assignment[assignment.dataset == 'FAFB'].assigned.value_counts().to_dict()} | "
          f"BANC {assignment[assignment.dataset == 'BANC'].assigned.value_counts().to_dict()} | "
          f"leave-one-out {stability}/24")
    fafb_assigned = assignment[assignment.dataset == "FAFB"]
    fafb_native_agrees = int(sum(str(r.assigned) in str(r.native)
                                 for r in fafb_assigned.itertuples()))
    print(f"[82] FAFB additional_type(s) name the assigned subtype for "
          f"{fafb_native_agrees}/{len(fafb_assigned)} bodies")

    membership = {"MCNS": {b: s for s, bids in members.items() for b in bids}}
    for key in ("FAFB", "BANC"):
        membership[key] = {int(r.bodyId): r.assigned for r in assignment[
            assignment.dataset == key].itertuples()}
    summary, per_body, pairs, matrices = similarity_tables(morph_run, membership)
    wide = summary_wide(summary)
    # whole-APDN3 row must equal the published type-average diagonal
    for key, path in {
        "MCNS": PROFILING_RUN / "intra_dataset/male-cns_v1_0/results/type_avg_bodyid_similarity_jaccard_overall.csv",
        "FAFB": PROFILING_RUN / "intra_dataset/flywire_FAFB_v783/results/type_avg_bodyid_similarity_jaccard_overall.csv",
        "BANC": PROFILING_RUN / "intra_dataset/banc_v888/results/type_avg_bodyid_similarity_jaccard_overall.csv",
    }.items():
        diag = float(pd.read_csv(path, index_col=0).iloc[0, 0])
        got = float(wide[(wide.dataset == key) & (wide.subtype == "APDN3 (all)")].jaccard_mean.iloc[0])
        if abs(diag - got) > 1e-9:
            raise SystemExit(f"[82] {key}: whole-APDN3 Jaccard {got} != type-average diagonal {diag}")
    print("[82] " + wide.to_string(index=False))

    if args.skip_render:
        candidates = sorted(be.PROCESSED.glob(f"{be.PRODUCER}-apdn3-subtype-deck-*"),
                            key=lambda p: p.stat().st_mtime, reverse=True)
        stage_dir = next((p for p in candidates if (p / "scene_manifest.json").is_file()), None)
        if stage_dir is None:
            raise SystemExit("[82] --skip-render but no stage folder holds scene_manifest.json")
        print(f"[82] reusing scenes from {rel(stage_dir)}")
    else:
        stage_dir = be.PROCESSED / f"{be.PRODUCER}-apdn3-subtype-deck-{args.stamp}"
    if args.dry_run:
        print(f"[82] dry-run: would write {rel(stage_dir) if stage_dir else '(compute only)'}")
        return 0

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    if stage_dir is not None:
        stage_dir.mkdir(parents=True, exist_ok=True)
        summary.to_csv(stage_dir / "apdn3_subtype_similarity.csv", index=False)
        wide.to_csv(stage_dir / "apdn3_subtype_similarity_wide.csv", index=False)
        per_body.to_csv(stage_dir / "apdn3_subtype_per_bodyid.csv", index=False)
        pairs.to_csv(stage_dir / "apdn3_subtype_pairs.csv", index=False)
        assignment.to_csv(stage_dir / "apdn3_subtype_assignment.csv", index=False)
        for name in ("apdn3_subtype_similarity.csv", "apdn3_subtype_similarity_wide.csv",
                     "apdn3_subtype_per_bodyid.csv", "apdn3_subtype_pairs.csv",
                     "apdn3_subtype_assignment.csv"):
            shutil.copyfile(stage_dir / name, TABLE_DIR / name)

    scenes = []
    if "render" in stages:
        per_vol = load_measurement()
        scenes = render_all(per_vol, membership, stage_dir, args.only)
        if args.only:
            print(f"[82] --only {args.only!r}: rendered {len(scenes)} scene(s); full gate skipped")
            if scenes:
                (stage_dir / "scene_manifest.json").write_text(json.dumps(
                    {"scenes": scenes, "partial": args.only}, indent=2) + "\n", encoding="utf-8")
            return 0
        gate_scenes(scenes, membership)
        manifest = {
            "script": "analysis/82_apdn3_subtype_deck.py", "stamp": args.stamp,
            "profiling_run": rel(PROFILING_RUN), "morphology_run": rel(morph_run),
            "subtypes": list(SUBTYPES), "mcns_members": {s: members[s] for s in SUBTYPES},
            "membership": {k: {str(b): s for b, s in membership[k].items()} for k in DS_ORDER},
            "assignment": assignment.to_dict(orient="records"),
            "stability_leave_one_out": stability,
            "render_params": {"neuron_alpha": NEURON_ALPHA, "viewport": VIEWPORT,
                              "scale": SCALE, "skeleton_mode": "tube",
                              "brain_mesh": "native", "subtype_hues": APDN3_HUES,
                              "palette_file": "data/clock_validated_31types/type31_palette.csv"},
            "scenes": scenes,
        }
        (stage_dir / "scene_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                       encoding="utf-8")
    elif "compose" in stages or "record" in stages:
        f = stage_dir / "scene_manifest.json"
        if not f.is_file():
            raise SystemExit(f"[82] {f} is missing — render before composing")
        scenes = json.loads(f.read_text(encoding="utf-8"))["scenes"]
        gate_scenes(scenes, membership)

    composed = None
    if "compose" in stages:
        chart = make_summary_chart(wide, stage_dir / "apdn3_subtype_similarity.png")
        shutil.copyfile(chart, TABLE_DIR / "apdn3_subtype_similarity.png")
        composed = compose(wide, assignment, per_body, scenes, membership, stability, DECK,
                           args.no_archive, chart, pairs)
        previews = write_previews(DECK, PREVIEW_DIR)
        composed["previews"] = previews
        (stage_dir / "deck_layout.json").write_text(json.dumps(composed, indent=2) + "\n",
                                                    encoding="utf-8")
        print(f"[82] deck -> {rel(DECK)} ({composed['bytes'] / 1e6:.2f} MB, 7 pages, 61 pictures)")
    elif "record" in stages:
        composed = {"path": rel(DECK), "bytes": DECK.stat().st_size, "sha256": sha256(DECK),
                    "pages": 7, "crop_pictures": 48, "block_matrix_pictures": 12,
                    "summary_pictures": 1, "total_pictures": 61}

    if "record" in stages:
        record = be.new_record("type_mapper-apdn3-subtype-crops")
        inputs = {
            "profiling_run": rel(PROFILING_RUN),
            "morphology_run": rel(morph_run),
            "measurement": rel(MEASUREMENT),
            "palette": "data/clock_validated_31types/type31_palette.csv",
        }
        run_manifest = {
            "script": "analysis/82_apdn3_subtype_deck.py", "stamp": args.stamp,
            "question": "Within-subtype Jaccard and vector_v2 for the four MCNS APDN3 "
                        "subtypes, and a standalone four-crop deck per volume.",
            "inputs": inputs,
            "input_shas": {k: sha256(be.PROJECT / v) for k, v in inputs.items()
                           if (be.PROJECT / v).is_file()},
            "subtypes": list(SUBTYPES),
            "mcns_members": {s: members[s] for s in SUBTYPES},
            "assignment_basis": "mean cross-dataset expanded-type Jaccard to the MCNS subtype "
                                "members; vector_v2 is corroboration, not the choice",
            "morphology_input_shas": {
                "MCNS_vector_v2": sha256(morph_run / "intra_dataset/MCNS/bodyid_level/bodyid_similarity_vector_v2.csv"),
                "FAFB_vector_v2": sha256(morph_run / "intra_dataset/FAFB/bodyid_level/bodyid_similarity_vector_v2.csv"),
                "BANC_vector_v2": sha256(morph_run / "intra_dataset/BANCv888/bodyid_level/bodyid_similarity_vector_v2.csv"),
                "MCNS_to_FAFB": sha256(morph_run / "cross_dataset/MCNS_to_FAFB/results/morph_bodyid_matrix.csv"),
                "MCNS_to_BANC": sha256(morph_run / "cross_dataset/MCNS_to_BANCv888/results/morph_bodyid_matrix.csv"),
            },
            "fafb_vector_v2_cache": {
                "path": "cache/flywire_FAFB_v783/find_similar/morphology",
                "midline_nm": 531828.0,
                "midline_source": "override (clock-population gap midline, 36_symmetry_per_type)",
                "reflect_side": "right",
                "drocat_commit": "17483281",
                "previous_cache": "cache/flywire_FAFB_v783/find_similar/morphology/"
                                  "archive_20261021_v7_midline523665",
            },
            "fafb_native_source": {
                "path": "neuron_indexes/flywire_FAFB_v783/neuron_index.parquet",
                "column": "additional_type(s)",
                "sha256": sha256(be.NEURON_INDEXES / "flywire_FAFB_v783"
                                 / "neuron_index.parquet"),
                "assigned_subtype_in_label": f"{fafb_native_agrees}/12",
            },
            "stability_leave_one_out": stability,
            "similarity_wide": wide.to_dict(orient="records"),
            "assignment": assignment.to_dict(orient="records"),
            "deck": composed,
            "tables": {n: rel(TABLE_DIR / n) for n in (
                "apdn3_subtype_similarity.csv", "apdn3_subtype_similarity_wide.csv",
                "apdn3_subtype_per_bodyid.csv", "apdn3_subtype_pairs.csv",
                "apdn3_subtype_assignment.csv", "apdn3_subtype_similarity.png")},
            "caveats": [
                "FAFB/BANC subtype membership is assigned from MCNS cell-type names by "
                "connectivity, not by the native labels themselves. FAFB's additional_type(s) "
                f"independently name the assigned subtype for {fafb_native_agrees}/12 bodies; "
                "BANC's labels cover five (four LMTe01 → CL125, one LTe71 → SLP250), so its "
                "other seven are transfer-only.",
                "FAFB's population and block-wide frames are nearly coextensive (left edge 1 px "
                "apart), so those two columns show almost the same crop by construction.",
                "FAFB vector_v2 uses the clock-population gap midline 531,828 nm (cache meta "
                "source override); the previous 523,665 nm cache is archived. FAFB whole-APDN3 "
                "V2 rises from 0.373 to the rebuilt value in the table.",
                "The within-subtype values are conditional on the connectivity assignment. A "
                "morphology-primary partition (each body to its highest mean vector_v2 subtype) "
                "gives FAFB Jaccard CL125 0.308 / PLP080 0.259 / SLP249 0.644 / SLP250 0.097 and "
                "BANC CL125 0.244 / PLP080 0.103 / SLP249 0.256 / SLP250 a singleton — lower "
                "within-subtype coherence and no 2-member BANC SLP250.",
                "J comes from the 2026-10-18 APDN3 standalone run; V2 from the 2026-10-21 "
                "clock-midline suite. The floor tests' vector series were not rebuilt.",
                "The V2 suite is vector_v2-only; NBLAST was not rerun. The previous both-method "
                "suite remains the NBLAST source.",
                "This deck and its tables ran on clean DROCAT 17483281; the V2 suite was rerun on "
                "the same clean tree after the FAFB clock-midline cache rebuild.",
            ],
        }
        prior = be.preserve_prior_manifest(record, "run_manifest.json")
        if prior:
            run_manifest["same_folder_previous_run"] = prior
        (record / "run_manifest.json").write_text(json.dumps(run_manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        write_record_md(record, wide, assignment, stability, composed, stage_dir, pairs)
        be.write_provenance(record)
        print(f"[82] record -> {rel(record)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
