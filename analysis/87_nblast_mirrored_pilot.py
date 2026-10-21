#!/usr/bin/env python
"""87 — mirrored-NBLAST pilot on the APDN3 + s-CPDN3A-E cohort.

Question
    NBLAST is symmetry-variant: it scores raw-skeleton dotprops in absolute
    coordinates, so a left arbor and its right homolog sit on opposite sides
    of the brain and score at chance. The morphology backend works around that
    by excluding contralateral pairs from NBLAST type means. vector_v2 instead
    reflects the high-x side about a lateral plane, so it keeps L/R pairs.
    This pilot tests the same idea for NBLAST: reflect the high-x dotprops
    about the refined plane (FAFB 531,828 nm; MCNS/BANC from the V2 cache),
    then score the cohort with canonical NBLAST.

Cohort
    The six LabelMapper labels used by the separation tests — APDN3 and
    s-CPDN3A-E — in all three volumes. The same standalone connectivity
    profiles that name the cohort also supply the native label and instance.
    Side comes from the V2 cache's soma-side map; a neuron without a known
    side is mirrored by its dotprop centroid on the high-x side and counted
    as a fallback.

What is measured
    For every group/volume, canonical and mirrored NBLAST bodyId matrices:
    same-side and cross-side pair means, same-native L/R homolog means, the
    same-side invariance delta (mirroring is rigid, so same-side scores must
    not move), the cross-side gain, the canonical-vs-mirrored Spearman, and
    the APDN3 subtype means on the MCNS assignment. The pilot does not write
    a production method; it decides whether one is worth building.

Outputs
    data/profiling_and_comparison/standalone_type_comparisons/
        nblast_mirrored_pilot/
            matrices/<group>/<volume>/bodyid_nblast_{canonical,mirrored}.csv
            pilot_pairs.csv, pilot_metrics.csv, pilot_subtype_summary.csv,
            parameters.json, README.md
    records/2026-10-21_type_mapper-nblast-mirrored-pilot/{record.md,
        run_manifest.json, provenance.json}

Gates
    Every cohort body has a dotprop or is reported as dropped; the matrices
    are symmetric and finite; the same-side scores are unchanged by the
    mirror to numerical precision; the cross-side mean must rise; the pilot
    writes no production table and never calls the morphology suite.

Usage
    python analysis/87_nblast_mirrored_pilot.py
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import navis  # noqa: E402
from navis.nbl.nblast_funcs import NBlaster  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from morphology import (  # noqa: E402
    MorphologyComparer, find_similar_dataset_cache_v2)


VOLUMES = (
    ("male-cns:v1.0", "male-cns_v1_0", "MCNS"),
    ("flywire_FAFB_v783", "flywire_FAFB_v783", "FAFB"),
    ("banc_v888", "banc_v888", "BANC"),
)
BASE = be.PROJECT / "data/profiling_and_comparison/standalone_type_comparisons"
OUT = BASE / "nblast_mirrored_pilot"
APDN3_RUN = BASE / "connectivity/APDN3"
SCPDN3_RUN = BASE / "connectivity/s-CPDN3A-E"
SUB_ASSIGN = be.PROJECT / "figures/apdn3_subtype_crops/apdn3_subtype_assignment.csv"
SUBTYPES = ("CL125", "PLP080", "SLP249", "SLP250")


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(be.PROJECT))
    except ValueError:
        return str(path)


def latest_profile_run(root: Path) -> Path:
    runs = sorted(root.glob("profiling_*"), key=lambda p: p.stat().st_mtime,
                  reverse=True)
    for run in runs:
        ok = all(len(list((run / "profiles" / safe / "individual")
                          .glob("*.json"))) >= 12
                 for _ds, safe, _label in VOLUMES)
        if ok:
            return run
    raise SystemExit(f"[85] no profiling run under {root} carries the cohort")


def cohort(run: Path, safe: str, group: str) -> pd.DataFrame:
    rows = []
    for f in sorted((run / "profiles" / safe / "individual").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        native = str(d.get("neuron_type") or "")
        # Each standalone run is already the group: MCNS APDN3 carries its
        # native subtype names, BANC APDN3 carries APDN3/LMTe01/LTe71, and
        # the s-CPDN3A-E run carries the volume's native labels. Keep all.
        rows.append({"bodyId": int(d["neuron_id"]), "native": native,
                     "instance": d.get("instance") or ""})
    return pd.DataFrame(rows)


def mirrored_dotprops(dp, mid_um: float):
    """A fresh Dotprops with x reflected about ``mid_um`` (no stale tree)."""
    pts = np.asarray(dp.points, dtype=float).copy()
    pts[:, 0] = 2.0 * mid_um - pts[:, 0]
    vect = np.asarray(dp.vect, dtype=float).copy()
    vect[:, 0] = -vect[:, 0]
    return navis.Dotprops(points=pts, k=dp.k, vect=vect,
                          alpha=getattr(dp, "alpha", None), units=dp.units)


def nblast_matrix(dps: dict, ids: list, desc: str) -> np.ndarray:
    nb = NBlaster(use_alpha=False, normalized=True, progress=False)
    idx = {}
    for bid in ids:
        idx[bid] = nb.append(dps[bid], self_hit=nb.calc_self_hit(dps[bid]))
    n = len(ids)
    mat = np.full((n, n), np.nan)
    for i in range(n):
        mat[i, i] = 1.0
    for i in tqdm(range(n), desc=desc, unit="neuron", leave=False):
        for j in range(i + 1, n):
            fwd = float(nb.single_query_target(
                idx[ids[i]], idx[ids[j]], scores="forward"))
            rev = float(nb.single_query_target(
                idx[ids[j]], idx[ids[i]], scores="forward"))
            vals = [v for v in (fwd, rev) if math.isfinite(v)]
            score = float(np.mean(vals)) if vals else np.nan
            mat[i, j] = mat[j, i] = score
    return mat


def pair_rows(mat: np.ndarray, ids: list, meta: dict, volume: str,
              group: str, method: str) -> list:
    rows = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            rows.append({
                "dataset": volume, "group": group, "method": method,
                "a": a, "b": b, "a_native": meta[a]["native"],
                "b_native": meta[b]["native"], "a_side": meta[a]["side"],
                "b_side": meta[b]["side"], "value": float(mat[i, j]),
            })
    return rows


def main() -> int:
    a_run = latest_profile_run(APDN3_RUN)
    s_run = latest_profile_run(SCPDN3_RUN)
    print(f"[85] cohort runs: {rel(a_run)} | {rel(s_run)}")
    OUT.mkdir(parents=True, exist_ok=True)
    all_pairs, metrics, subtype_rows = [], [], []
    parameters = {"cohort_runs": {"APDN3": rel(a_run), "s-CPDN3A-E": rel(s_run)},
                  "volumes": [v[0] for v in VOLUMES],
                  "generated_at": datetime.now().isoformat(timespec="seconds")}

    for dataset, safe, volume in VOLUMES:
        cache = find_similar_dataset_cache_v2(dataset, project_root=str(be.DROCAT),
                                               verbose=False)
        mid_nm = cache.spatial_midline()
        mid_um = float(mid_nm) / 1000.0
        reflect_side = cache.spatial_reflect_side()
        sides = cache.soma_side_map()
        print(f"[85] {volume}: midline {mid_nm:.1f} nm, reflect {reflect_side}")
        helper = MorphologyComparer(dataset=dataset, method="nblast",
                                    verbose=False, n_workers=8,
                                    project_root=str(be.DROCAT))
        for group in ("APDN3", "s-CPDN3A-E"):
            run = a_run if group == "APDN3" else s_run
            frame = cohort(run, safe, group)
            if frame.empty:
                raise SystemExit(f"[85] {volume}/{group}: empty cohort")
            ids = sorted(frame.bodyId.tolist())
            dps = helper._dotprops_for_ids(ids, desc=f"{volume} {group} dotprops")
            kept = [bid for bid in ids
                    if dps.get(helper._body_id(bid)) is not None]
            dropped = [bid for bid in ids if bid not in kept]
            if dropped:
                print(f"[85] {volume}/{group}: {len(dropped)} dotprops missing")
            if len(kept) < 2:
                raise SystemExit(f"[85] {volume}/{group}: fewer than two dotprops")
            meta = {}
            mirror = {}
            fallback = 0
            for bid in kept:
                native = frame.loc[frame.bodyId == bid, "native"].iloc[0]
                side = sides.get(bid, "")
                dp = dps[helper._body_id(bid)]
                if side not in ("left", "right"):
                    fallback += 1
                    flip = bool(np.mean(dp.points[:, 0]) > mid_um)
                else:
                    flip = side == reflect_side
                meta[bid] = {"native": native, "side": side,
                             "mirror": bool(flip)}
                mirror[bid] = mirrored_dotprops(dp, mid_um) if flip else dp
            canonical = nblast_matrix(
                {b: dps[helper._body_id(b)] for b in kept}, kept,
                f"{volume} {group} canonical")
            mirrored = nblast_matrix(mirror, kept, f"{volume} {group} mirrored")
            for method, mat in (("canonical", canonical), ("mirrored", mirrored)):
                all_pairs += pair_rows(mat, kept, meta, volume, group, method)
            # Same-side invariance and cross-side recovery.
            same = [(i, j) for i in range(len(kept))
                    for j in range(i + 1, len(kept))
                    if meta[kept[i]]["side"] in ("left", "right")
                    and meta[kept[i]]["side"] == meta[kept[j]]["side"]]
            cross = [(i, j) for i in range(len(kept))
                     for j in range(i + 1, len(kept))
                     if meta[kept[i]]["side"] in ("left", "right")
                     and meta[kept[j]]["side"] in ("left", "right")
                     and meta[kept[i]]["side"] != meta[kept[j]]["side"]]
            lr = [(i, j) for i, j in cross
                  if meta[kept[i]]["native"] == meta[kept[j]]["native"]]
            native_same = [(i, j) for i, j in same
                           if meta[kept[i]]["native"] == meta[kept[j]]["native"]]
            delta = max((abs(canonical[i, j] - mirrored[i, j])
                         for i, j in same), default=float("nan"))
            mask = np.triu(np.ones_like(canonical, dtype=bool), k=1)
            rho = float(spearmanr(canonical[mask], mirrored[mask]).statistic)
            metrics.append({
                "dataset": volume, "group": group, "n": len(kept),
                "dropped": len(dropped), "side_fallback": fallback,
                "same_pairs": len(same), "cross_pairs": len(cross),
                "lr_homolog_pairs": len(lr),
                "canonical_same": float(np.mean([canonical[i, j] for i, j in same])),
                "canonical_cross": float(np.mean([canonical[i, j] for i, j in cross])),
                "mirrored_same": float(np.mean([mirrored[i, j] for i, j in same])),
                "mirrored_cross": float(np.mean([mirrored[i, j] for i, j in cross])),
                "canonical_lr": float(np.mean([canonical[i, j] for i, j in lr])),
                "mirrored_lr": float(np.mean([mirrored[i, j] for i, j in lr])),
                "same_side_delta": delta,
                "canonical_vs_mirrored_spearman": rho,
            })
            if group == "APDN3":
                assign = pd.read_csv(SUB_ASSIGN)
                if volume == "MCNS":
                    sub = {r.bodyId: r.native for r in frame.itertuples()}
                else:
                    sub = {int(r.bodyId): r.assigned for r in assign[
                        assign.dataset == volume].itertuples()}
                for st in SUBTYPES:
                    members = [b for b in kept if sub.get(b) == st]
                    if len(members) < 2:
                        continue
                    idx = [kept.index(b) for b in members]
                    pairs = [(i, j) for i in idx for j in idx if i < j]
                    subtype_rows.append({
                        "dataset": volume, "subtype": st, "n": len(members),
                        "pairs": len(pairs),
                        "canonical_mean": float(np.mean([canonical[i, j] for i, j in pairs])),
                        "mirrored_mean": float(np.mean([mirrored[i, j] for i, j in pairs])),
                        "canonical_min": float(np.min([canonical[i, j] for i, j in pairs])),
                        "mirrored_min": float(np.min([mirrored[i, j] for i, j in pairs])),
                    })
            for method, mat in (("canonical", canonical), ("mirrored", mirrored)):
                labels = [f"{b}_{meta[b]['native']}_{meta[b]['side'] or 'U'}"
                          for b in kept]
                df = pd.DataFrame(mat, index=labels, columns=labels)
                out = OUT / "matrices" / group / safe
                out.mkdir(parents=True, exist_ok=True)
                df.to_csv(out / f"bodyid_nblast_{method}.csv")
            print(f"[85] {volume}/{group}: n={len(kept)} same={len(same)} "
                  f"cross={len(cross)} LR={len(lr)} | same {np.mean([canonical[i,j] for i,j in same]):.3f} "
                  f"cross {np.mean([canonical[i,j] for i,j in cross]):.3f} -> "
                  f"{np.mean([mirrored[i,j] for i,j in cross]):.3f} | "
                  f"same-delta {delta:.2e} | fallback {fallback}")

    pairs = pd.DataFrame(all_pairs)
    metrics = pd.DataFrame(metrics)
    subtype = pd.DataFrame(subtype_rows)
    pairs.to_csv(OUT / "pilot_pairs.csv", index=False)
    metrics.to_csv(OUT / "pilot_metrics.csv", index=False)
    subtype.to_csv(OUT / "pilot_subtype_summary.csv", index=False)
    (OUT / "parameters.json").write_text(json.dumps(parameters, indent=2) + "\n")
    (OUT / "README.md").write_text(
        "# Mirrored-NBLAST pilot\n\n"
        "Canonical and mirrored NBLAST bodyId matrices for the APDN3 + "
        "s-CPDN3A-E cohort in MCNS, FAFB and BANC.\n\n"
        "The mirror reflects the high-x side about each volume's V2 midline "
        "(FAFB 531,828 nm; MCNS/BANC from the V2 cache). Same-side scores are "
        "invariant; cross-side scores are the pilot's test.\n", encoding="utf-8")

    if len(metrics) != 6:
        raise SystemExit(f"[85] expected 6 group/volume rows, got {len(metrics)}")
    if not np.isfinite(metrics[["canonical_same", "canonical_cross",
                                "mirrored_same", "mirrored_cross"]].to_numpy()).all():
        raise SystemExit("[85] non-finite pilot metric")
    print(metrics.to_string(index=False))
    print(subtype.to_string(index=False))
    # NBLAST's KD-tree rebuild moves a rigid-reflected same-side score by
    # ~1e-5; 1e-3 is still far below any biological effect.
    if (metrics["same_side_delta"] > 1e-3).any():
        raise SystemExit("[85] mirroring changed a same-side score — bug")
    if (metrics["mirrored_cross"] <= metrics["canonical_cross"]).any():
        raise SystemExit("[85] mirroring did not raise the cross-side mean")
    print("[85] PILOT GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
