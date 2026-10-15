"""Shared registries, quantiles and manifests for the clock-candidate study.

Support module for `60_clock_similar_candidates.py` and
`61_clock_morphology_benchmark.py` (plan
`todo-list/plan-2026-10-14-clock-similar-candidates.md`, protocol
`drocat_clock_candidates/v2`, document revision 4). It holds no DROCAT
algorithm: acquisition, profile building, similarity scoring and morphology
qualification are called through DROCAT, and this module only prepares
registries, computes the study's own weighted quantiles and gates, and writes
the manifests the plan's stage table requires.

Inputs  `analysis/config/clock_similar_candidates_v2.json`, the settled rosters
        under `data/`, `user_data/mcns_native_clock_types.csv`, the neuron
        indexes and caches behind `drocat_backend`.
Outputs tables and manifests under the study folder named by the config.
Versions DROCAT at the sha `backend_snapshot()` records; datasets
        `flywire_FAFB_v783`, `male-cns:v1.0` (and `banc_v888` as an extension).
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import inspect
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SCHEMA = "drocat_clock_candidates/v2"
PROTOCOL = "clock-similar-candidates-v2r4"

#: The seven files Section 8 of the plan traced, so revision 4 can report which
#: inspection hashes the live tree no longer matches instead of inheriting them.
TRACED_FILES = [
    "ui/tabs/connectivity.py",
    "ui/tabs/morphology.py",
    "ui/runner.py",
    "src/comparison/profile_comparator.py",
    "src/comparison/connectivity_profiler.py",
    "src/comparison/morph_cross_dataset.py",
    "src/morphology.py",
]

TZ_SHANGHAI = timezone(timedelta(hours=8))

#: Settled label vocabulary (AGENTS.md §0 order).
CLOCK_TYPES = [
    "5th-LNv", "APDN3", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE",
    "DN2", "LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-", "LPN", "l-CPDN3", "l-LNv",
    "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E", "s-LNv",
]

#: Per-volume column conventions, measured on the rosters on disk: FAFB's settled
#: label IS its native `type`, the mapped volumes carry `settled_type` beside a
#: finer native `type` (42 and 44 values against 21 settled labels).
ROSTER = {
    "flywire_FAFB_v783": {
        "csv": "data/clock_native/fafb_circadian_clock.csv",
        "label_col": "type", "n": 242,
        "index_dir": "flywire_FAFB_v783",
        "side_col": "hemisphere",
        # The assertion is the dataset's own annotation, not a curation.
        "prior_kind": "dataset_annotation",
        "prior_column": "cell_type", "prior_value": "circadian_clock",
    },
    "male-cns:v1.0": {
        "csv": "data/clock_validated_expanded/MCNS_validated_245.csv",
        "label_col": "settled_type", "n": 245,
        "index_dir": "male-cns_v1_0",
        "side_col": "somaSide",
        # male-CNS carries no clock value in any index column (user_data/README).
        "prior_kind": "curated_vocabulary",
        "prior_column": None, "prior_value": None,
    },
    "banc_v888": {
        "csv": "data/clock_validated_expanded/BANC_validated_198.csv",
        "label_col": "settled_type", "n": 198,
        "index_dir": "banc_v888",
        "side_col": "somaSide",
        "prior_kind": "curated_vocabulary",
        "prior_column": None, "prior_value": None,
    },
}


# --------------------------------------------------------------------------- ids
def canon_id(value: Any) -> str:
    """Canonical decimal string for a bodyId, never a float.

    FAFB ids are 18 digits; a float widen rounds them (AGENTS.md §9), so every
    join key in this study is the decimal string and integers appear only at the
    backend boundary.
    """
    if value is None or (isinstance(value, float) and np.isnan(value)):
        raise ValueError("bodyId is missing")
    if isinstance(value, str):
        text = value.strip()
        if not re.fullmatch(r"\d+", text):
            raise ValueError(f"bodyId {value!r} is not a decimal string")
        return str(int(text))
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    raise ValueError(f"unsupported bodyId type {type(value).__name__}: {value!r}")


def id_column(series: pd.Series) -> pd.Series:
    return series.map(canon_id).astype("string")


def ids_to_int(ids: Iterable[Any]) -> List[int]:
    return [int(canon_id(i)) for i in ids]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------ config
def load_config(path: Path) -> Dict[str, Any]:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if cfg.get("schema") != SCHEMA:
        raise SystemExit(f"config schema {cfg.get('schema')!r} != {SCHEMA!r}")
    for key in ("seed", "datasets", "inputs", "output", "background_n",
                "connectivity", "morphology", "benchmark"):
        if key not in cfg:
            raise SystemExit(f"config is missing required key {key!r}")
    missing = [k for k in cfg["inputs"] if not (be.PROJECT / cfg["inputs"][k]).is_file()]
    if missing:
        raise SystemExit(f"config inputs absent on disk: {missing}")
    cfg["_config_path"] = str(Path(path).resolve())
    cfg["_config_sha256"] = sha256_file(Path(path))
    cfg["_study_root"] = str(be.PROJECT / cfg["output"])
    return cfg


def study_paths(cfg: Dict[str, Any]) -> Dict[str, Path]:
    root = Path(cfg["_study_root"])
    paths = {
        "root": root,
        "manifests": root / "manifests",
        "tables": root / "tables",
        "csv": root / "tables" / "csv",
        "figures": root / "figures",
        "backend_runs": root / "backend_runs",
    }
    for key in ("root", "manifests", "tables", "csv", "figures", "backend_runs"):
        paths[key].mkdir(parents=True, exist_ok=True)
    return paths


def run_id(cfg: Dict[str, Any], extra: Sequence[str] = ()) -> str:
    """Stable across resumes: a timestamp would open a new record folder every day
    and split one run's evidence across two of them."""
    basis = json.dumps(
        [cfg["_config_sha256"], sorted(cfg["datasets"]), list(extra)],
        ensure_ascii=False)
    return f"{PROTOCOL}-{digest_text(basis)[:10]}"


def now_stamp() -> str:
    return datetime.now(TZ_SHANGHAI).strftime("%Y-%m-%dT%H:%M:%S%z")


# ----------------------------------------------------------------------- rosters
def _column_or_none(frame: pd.DataFrame, name: str) -> pd.Series:
    """A column that a given roster may not carry, at the roster's own length.

    The three volumes share no fixed schema — male-CNS's index has no `cell_type`
    at all, which is the fact behind §9.1's curated-vocabulary rule.
    """
    if name in frame.columns:
        return frame[name]
    return pd.Series([None] * len(frame), dtype="object", name=name)


def read_core(cfg: Dict[str, Any], dataset: str) -> pd.DataFrame:
    """The settled population as one row per cell, with native and settled labels kept
    apart and the clock prior preserved per plan §9.1."""
    spec = ROSTER[dataset]
    csv = be.PROJECT / spec["csv"]
    df = pd.read_csv(csv, dtype=str)
    if "bodyId" not in df.columns:
        raise SystemExit(f"{csv.name} has no bodyId column")
    label_col = spec["label_col"]
    if label_col not in df.columns:
        raise SystemExit(f"{csv.name} has no {label_col!r} column")
    out = pd.DataFrame({
        "dataset": dataset,
        "bodyId": id_column(df["bodyId"]),
        "native_type": _column_or_none(df, "type"),
        "settled_label": df[label_col],
        "instance": _column_or_none(df, "instance"),
        "cell_type": _column_or_none(df, "cell_type"),
    })
    # A settled label can hold several native types; a native pool can split across
    # settled labels (MCNS `5thsLNv_LNd6` -> 5th-LNv + LNd_CRY+_ITP+). Keep both.
    out["clock_prior_status"] = True
    out["clock_prior_kind"] = spec["prior_kind"]
    out["clock_prior_source"] = spec["csv"]
    out["is_core"] = True
    if len(out) != spec["n"]:
        raise SystemExit(f"{dataset}: roster has {len(out)} rows, the study expects {spec['n']}")
    if out["bodyId"].duplicated().any():
        raise SystemExit(f"{dataset}: duplicate bodyId in {csv.name}")
    labels = set(out["settled_label"].dropna())
    if not labels <= set(CLOCK_TYPES):
        raise SystemExit(f"{dataset}: unknown settled labels {sorted(labels - set(CLOCK_TYPES))}")
    return out.reset_index(drop=True)


def read_labelmap(cfg: Dict[str, Any]) -> Dict[str, Dict[str, List[str]]]:
    """`{dataset: {label: [bodyId strings]}}` from `53`'s deliverable.

    `source_mapping[dataset]` is a LIST of 21 id-lists aligned to `custom_label`,
    which is why this reads the two lists together rather than treating the value
    as a dict.
    """
    data = json.loads((be.PROJECT / cfg["inputs"]["labels"]).read_text(encoding="utf-8"))
    labels = data["source_mapping"]["custom_label"]
    out: Dict[str, Dict[str, List[str]]] = {}
    for direction in ("source_mapping", "target_mapping"):
        for dataset in [d for d in data[direction] if d != "custom_label"]:
            groups = data[direction][dataset]
            if len(groups) != len(labels):
                raise SystemExit(f"{direction}/{dataset}: {len(groups)} groups vs {len(labels)} labels")
            mapping = {lab: [canon_id(b) for b in ids] for lab, ids in zip(labels, groups)}
            prev = out.get(dataset)
            if prev is not None and prev != mapping:
                raise SystemExit(f"{dataset}: source_mapping and target_mapping disagree")
            out[dataset] = mapping
    return out


def index_frame(index_dir: str) -> pd.DataFrame:
    """The dataset's own neuron index (DROCAT-side data, read-only)."""
    path = be.DROCAT / "neuron_indexes" / index_dir / "neuron_index.parquet"
    if not path.is_file():
        raise SystemExit(f"neuron index absent: {path}")
    # dtype=str on bodyId: the index stores object ids and a float widen loses digits.
    df = pd.read_parquet(path)
    df["bodyId"] = df["bodyId"].map(canon_id)
    return df


def derive_fafb_indexed(cfg: Dict[str, Any]) -> pd.DataFrame:
    """Re-derive the §0 axiom from the index rather than trusting the CSV."""
    df = index_frame(ROSTER["flywire_FAFB_v783"]["index_dir"])
    clock = df[df["cell_type"].astype("object") == "circadian_clock"]
    return clock


# --------------------------------------------------------------- parent + background
def parent_roster(cfg: Dict[str, Any], dataset: str,
                  core_ids: Sequence[str]) -> pd.DataFrame:
    """The full indexed release as the declared parent universe, independent of
    skeleton/vector availability (plan §3 requirement 2).

    `morph_cross_dataset.dataset_bodyids()` is NOT the parent: it returns the
    already-vectorized cache population (measured 2026-10-15: 2,623 FAFB and
    3,511 male-CNS ids). Availability is recorded here as a column so a
    measurement gap can never be read as evidence against a cell.
    """
    from comparison import morph_cross_dataset as mcd
    idx = index_frame(ROSTER[dataset]["index_dir"])
    core = set(core_ids)
    side_col = ROSTER[dataset]["side_col"]
    out = pd.DataFrame({
        "dataset": dataset,
        "bodyId": idx["bodyId"],
        "is_core": idx["bodyId"].isin(core),
        "side": idx[side_col] if side_col in idx.columns else None,
        "annotated_type": idx["type"] if "type" in idx.columns else None,
        "cell_type": idx["cell_type"] if "cell_type" in idx.columns else None,
        "connection_count": idx["connection_count"] if "connection_count" in idx.columns else None,
    })
    for col, source in (("hemilineage", "hemilineage"), ("super_class", "super_class")):
        out[col] = idx[source] if source in idx.columns else None
    universe = set(mcd.dataset_bodyids(dataset, project_root=str(be.DROCAT)))
    cached = set(mcd._skeleton_cached_ids(dataset, project_root=str(be.DROCAT)))
    out["in_vector_cache"] = out["bodyId"].map(lambda b: int(b) in universe)
    out["skeleton_cached"] = out["bodyId"].map(lambda b: int(b) in cached)
    return out.reset_index(drop=True)


def sample_background(parent: pd.DataFrame, seed: int, n: int) -> pd.DataFrame:
    """Uniform without replacement from the outside-core parent, before any ranking
    (plan §9.1 definition 1)."""
    outside = parent[~parent["is_core"]].reset_index(drop=True)
    take = min(int(n), len(outside))
    if take < len(outside):
        order = np.random.default_rng(int(seed)).permutation(len(outside))[:take]
        chosen = outside.iloc[np.sort(order)].copy()
    else:
        chosen = outside.copy()
    chosen["background_sample"] = True
    chosen["parent_size"] = len(outside)
    chosen["sample_requested"] = int(n)
    chosen["sample_actual"] = take
    return chosen.reset_index(drop=True)


# ------------------------------------------------------------------- quantiles
def weighted_quantile(pairs: pd.DataFrame, value_col: str, weight_col: str,
                     q: float) -> Tuple[float | None, Dict[str, Any]]:
    """Smallest observed value whose cumulative normalized weight reaches `q`,
    keeping whole ties (plan §9.1 definition 2).

    Returns the quantile and the audit of how it was formed, because the floor is
    a published number and must be reproducible from the persisted weights alone.
    """
    frame = pairs[[value_col, weight_col]].dropna()
    frame = frame[np.isfinite(frame[value_col].astype(float))]
    if frame.empty:
        return None, {"n_finite": 0}
    values = frame[value_col].astype(float).to_numpy()
    weights = frame[weight_col].astype(float).to_numpy()
    order = np.argsort(values, kind="mergesort")
    values, weights = values[order], weights[order]
    uniq, inverse = np.unique(values, return_inverse=True)
    agg = np.zeros(len(uniq), dtype=float)
    np.add.at(agg, inverse, weights)
    total = float(agg.sum())
    if total <= 0:
        return None, {"n_finite": int(len(values)), "total_weight": total}
    cumulative = np.cumsum(agg) / total
    index = int(np.clip(np.searchsorted(cumulative, q, side="left"), 0, len(uniq) - 1))
    value = float(uniq[index])
    return value, {
        "n_finite": int(len(values)),
        "total_weight": total,
        "quantile": float(q),
        "value": value,
        "cumulative_weight_at_value": float(cumulative[index]),
        "n_ties_at_value": int(np.sum(values == value)),
        "distinct_values": int(len(uniq)),
    }


def linear_percentile(values: Sequence[float], q: float) -> float | None:
    """Unweighted NumPy linear percentile — the convention the plan pins for the
    background and null distributions."""
    arr = np.asarray([v for v in values if v is not None and np.isfinite(v)], dtype=float)
    if arr.size == 0:
        return None
    return float(np.percentile(arr, q, method="linear"))


def label_weights(frame: pd.DataFrame, label_col: str, value_col: str) -> pd.DataFrame:
    """Per-pair weight `1/(L x n_l)`: L labels represented other than the query's,
    `n_l` that label's finite pair count. Large groups cannot dominate (plan §4
    Phase A, §9.1 definition 2)."""
    finite = frame[frame[value_col].notna() & np.isfinite(frame[value_col].astype(float))]
    counts = finite.groupby(label_col)[value_col].count()
    n_labels = int(len(counts))
    if n_labels == 0:
        return finite.assign(pair_weight=0.0, n_reference_labels=0)
    denom = counts.to_dict()
    out = finite.copy()
    out["pair_weight"] = out[label_col].map(
        lambda lab: 1.0 / (n_labels * float(denom[lab])))
    out["n_reference_labels"] = n_labels
    return out


# ----------------------------------------------------------------- C decision
def c_gate(cosine: float | None, profile_ok: bool, background_values: Sequence[float],
           reference_pairs: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
    """`tau_C(q) = max(Q95(B_q), Q25(R_q))` with the assessability rules of §9.1
    definitions 3 and 9. A thin reference basis makes the gate unassessable; it
    never lowers the floor silently."""
    conn = config["connectivity"]
    min_bg = int(config.get("min_finite_background_per_query", 1))
    min_labels = int(config.get("min_other_reference_labels", 1))
    values = [float(v) for v in background_values if v is not None and np.isfinite(v)]
    bg_floor = linear_percentile(values, float(conn["background_percentile"]))
    bg_finite = len(values)
    weighted = pd.DataFrame({"reference_label": [], "cosine": [], "pair_weight": []})
    if reference_pairs is not None and len(reference_pairs):
        weighted = label_weights(reference_pairs, "reference_label", "cosine")
    n_labels = int(weighted["reference_label"].nunique()) if len(weighted) else 0
    # The config spells every floor as a percentile (0-100); the weighted quantile
    # works in cumulative weight (0-1). Passing 25 where 0.25 belongs walks straight
    # off the end of the distribution — measured on the 2026-10-15 smoke pass.
    ref_fraction = float(conn["reference_percentile"]) / 100.0
    ref_floor, ref_audit = weighted_quantile(weighted, "cosine", "pair_weight", ref_fraction)
    reasons: List[str] = []
    if bg_floor is None or bg_finite < min_bg:
        reasons.append(f"background_finite={bg_finite}<{min_bg}")
    if ref_floor is None or n_labels < min_labels:
        reasons.append(f"reference_labels={n_labels}<{min_labels}")
    # Assessability is a property of the two BASES. A missing cosine is not a thin
    # basis: the driver calls this function once per query with `cosine=None` precisely
    # to obtain the floors, and reading that as a failure marked every pair
    # unassessable — measured on the 2026-10-15 batch check, where 1,200 finite
    # background scores passed the >=1,000 rule yet 26,400 pairs came back unassessable.
    assessable = not reasons
    threshold = max(float(bg_floor), float(ref_floor)) if assessable else None
    passed: bool | None = None
    if not assessable:
        reason = "unassessable:" + ";".join(reasons)
    elif cosine is None:
        reason = "floors_computed"
    elif not profile_ok:
        passed, reason = False, "profile_absent_or_empty"
    elif not np.isfinite(cosine):
        passed, reason = False, "cosine_not_finite"
    elif cosine <= 0.0:
        passed, reason = False, "cosine_not_positive"
    else:
        passed = bool(cosine >= threshold)
        reason = "pass" if passed else "below_threshold"
    return {
        "cosine": cosine,
        "background_p": float(conn["background_percentile"]),
        "background_floor": bg_floor,
        "background_finite_n": bg_finite,
        "reference_q": float(conn["reference_percentile"]),
        "reference_floor": ref_floor,
        "reference_label_count": n_labels,
        "reference_audit": ref_audit,
        "threshold": threshold,
        "margin": (None if threshold is None or cosine is None else float(cosine - threshold)),
        "c_pass": passed,
        "assessable": assessable,
        "reason": reason,
    }


# ------------------------------------------------------------------ availability
def straddling_native_types(dataset: str, core: pd.DataFrame) -> set:
    """Native types whose cells split across more than one settled label.

    male-CNS has exactly three (`5thsLNv_LNd6`, `CB4091`, `SMP227`, measured
    2026-10-15), and they are why a settled group cannot simply be queried by its
    native type names there: one name would answer for two settled groups at once.
    """
    if "native_type" not in core.columns:
        return set()
    counts = core.groupby("native_type")["settled_label"].nunique()
    return {str(t) for t, n in counts.items() if n > 1}


def group_query_plan(core: pd.DataFrame, label: str, members: Sequence[str],
                     straddling: set) -> Tuple[List[str], List[str]]:
    """Split one settled group into name-queryable and bodyId-only parts.

    A native type wholly inside the group is a sound name query — and the name path
    is the cheap one: measured 2026-10-15, a FAFB type-name group cost 126-190 s
    whatever its member count, while the same cells passed as a bodyId list cost
    ~134 s PER cell (12 cells took 1,604 s), because the numeric path re-expands the
    candidate neighbourhood per unit. So: names where wholly inside, exact bodyIds
    only for the straddling cells, which is 30 units of male-CNS's 245.
    """
    subset = core[core["settled_label"] == label]
    natives = sorted({str(t) for t in subset["native_type"].dropna()})
    names = [t for t in natives if t not in straddling]
    ids = sorted({canon_id(b) for b in subset.loc[
        subset["native_type"].astype(str).isin(straddling), "bodyId"]}) if straddling else []
    covered = {canon_id(b) for b in subset.loc[
        ~subset["native_type"].astype(str).isin(straddling), "bodyId"]}
    missing = sorted({canon_id(b) for b in members} - covered - set(ids))
    ids = sorted(set(ids) | set(missing))
    return names, ids


def cache_inventory(dataset: str) -> Dict[str, Any]:
    """What the connectivity lane can read without the network.

    Measured 2026-10-15: the profile cache already holds one row per neuron of the
    release (FAFB 139,255 and male-CNS 176,422), so a background of thousands is a
    cache read at milliseconds per neuron — the acquisition risk in this study is
    morphology, not connectivity, and this is the function that proves it.
    """
    safe = dataset.replace(":", "_").replace(".", "_")
    root = be.DROCAT / "cache" / safe
    out: Dict[str, Any] = {"cache_dir": str(root), "exists": root.is_dir(),
                           "safe_name": safe}
    for name in ("connections.parquet", "connectivity_profiles.parquet"):
        path = root / name
        entry: Dict[str, Any] = {"exists": path.is_file(),
                                 "bytes": path.stat().st_size if path.is_file() else None,
                                 "rows": None}
        if path.is_file():
            try:
                import pyarrow.parquet as pq
                entry["rows"] = int(pq.ParquetFile(str(path)).metadata.num_rows)
            except Exception as exc:                       # noqa: BLE001
                entry["rows_error"] = f"{type(exc).__name__}: {exc}"
        out[name] = entry
    index_path = be.DROCAT / "neuron_indexes" / safe / "neuron_index.parquet"
    out["neuron_index"] = {"exists": index_path.is_file(),
                           "bytes": index_path.stat().st_size if index_path.is_file() else None}
    out["skeleton_files"] = {
        sub: (len(list((root / "skeletons" / sub).glob("*")))
              if (root / "skeletons" / sub).is_dir() else 0)
        for sub in ("raw_skeletons", "cave_skeletons")}
    return out


def morph_availability(dataset: str, ids: Sequence[str]) -> Dict[str, int]:
    """How many of `ids` already have morphology material, per the sampler's own view."""
    from comparison import morph_cross_dataset as mcd
    universe = set(mcd.dataset_bodyids(dataset, project_root=str(be.DROCAT)))
    cached = set(mcd._skeleton_cached_ids(dataset, project_root=str(be.DROCAT)))
    ints = [int(canon_id(i)) for i in ids]
    return {
        "requested": len(ints),
        "in_vector_cache": int(sum(1 for b in ints if b in universe)),
        "skeleton_cached": int(sum(1 for b in ints if b in cached)),
        "needs_acquisition": int(sum(1 for b in ints
                                     if b not in universe and b not in cached)),
    }


def write_scoped_frame(frame: pd.DataFrame, paths: Dict[str, Path], name: str,
                       datasets: Sequence[str]) -> Dict[str, Any]:
    """Write a table for the datasets in scope, keeping the other datasets' rows.

    A per-dataset pass (`--dataset X`) must not clobber the sibling dataset's rows:
    the study's tables are one row set per dataset, so each pass replaces only its
    own scope. Measured need: the revision 5 chain ran FAFB then MCNS as two scoped
    passes, and the plain second write dropped the first one's 16,037 rows.
    """
    csv_view = paths["tables"] / "csv" / f"{name}.csv"
    parquet = paths["tables"] / f"{name}.parquet"
    merged = frame
    if csv_view.is_file() or parquet.is_file():
        try:
            existing = (pd.read_parquet(parquet) if parquet.is_file()
                        else pd.read_csv(csv_view, dtype={"source_bodyId": str,
                                                          "target_bodyId": str,
                                                          "bodyId": str}))
            if "dataset" in existing.columns:
                keep = existing[~existing["dataset"].isin(list(datasets))]
                merged = pd.concat([keep, frame], ignore_index=True) if len(keep) else frame
        except Exception:                                  # noqa: BLE001
            merged = frame
    return write_frame(merged, parquet)


def probe_parquet(path: Path) -> Dict[str, Any]:
    """Does this interpreter actually write Parquet? Nothing else in the repo does."""
    frame = pd.DataFrame({"bodyId": ["1"], "value": [1.0]})
    try:
        frame.to_parquet(path, index=False)
        back = pd.read_parquet(path)
        ok = bool(len(back) == 1 and str(back["bodyId"].iloc[0]) == "1")
        return {"writable": ok, "roundtrip_lossless": ok, "error": None}
    except Exception as exc:                               # noqa: BLE001
        return {"writable": False, "roundtrip_lossless": False,
                "error": f"{type(exc).__name__}: {exc}"}
    finally:
        if path.exists():
            path.unlink()


# ------------------------------------------------------------------ pilot bank
def select_pilot_bank(core: pd.DataFrame, seed: int,
                      per_label: int = 1,
                      always: Sequence[str] = ()) -> pd.DataFrame:
    """Deterministic hash selection, one eligible cell per settled label, plus the
    prespecified cases. Selection uses the seed and the bodyId only — never a
    score — because the pilot must not pick favorable cells (plan §4 Phase A)."""
    picked: List[str] = []
    for label, group in core.groupby("settled_label", dropna=False):
        ordered = sorted(group["bodyId"].tolist(),
                         key=lambda b: digest_text(f"{seed}|{label}|{b}"))
        picked.extend(ordered[:max(1, int(per_label))])
    for body in always:
        text = canon_id(body)
        if text not in picked:
            picked.append(text)
    bank = core[core["bodyId"].isin(picked)].copy()
    bank["pilot_reason"] = bank["bodyId"].map(
        lambda b: "prespecified" if b in {canon_id(x) for x in always} else "hash_per_label")
    return bank.sort_values(["settled_label", "bodyId"]).reset_index(drop=True)


# ------------------------------------------------------------------- manifests
CSV_VIEW_MAX_BYTES = 1_500_000


def mixed_object_columns(frame: pd.DataFrame) -> List[str]:
    """Object columns that hold text and non-text values together.

    This is exactly what pyarrow refuses: it infers one type per column from the
    values it samples, then raises on the first value of the other kind. Measured
    2026-10-16 on the pair tables — `query_type` (int native types from one volume,
    string from the other) and `query` (a group named by bodyId vs one named by
    type). Both spellings are already text in the CSV view, so naming the column a
    string is the faithful repair, not a lossy one.
    """
    out = []
    for name in frame.columns:
        if frame[name].dtype != object:
            continue
        values = frame[name].tolist()
        has_text = any(isinstance(v, str) for v in values)
        has_other = any(not isinstance(v, str) and not pd.isna(v) for v in values)
        if has_text and has_other:
            out.append(str(name))
    return out


def write_frame(frame: pd.DataFrame, path: Path) -> Dict[str, Any]:
    """Parquet on disk plus a CSV view, the view only while it stays committable.

    The CSV is the versionable form: `*.parquet` is git-ignored here and no
    committed file in this repo is one, so the CSV is what a record can pin (plan
    §7 revision 4). A full-size CSV mirror of a per-pair table is neither compact
    nor committable — the cohort pass wrote 105 MB of mirrors for 21 MB of tables —
    so above `CSV_VIEW_MAX_BYTES` the Parquet stays on disk alone and the published
    core is the summary table beside it, named in the record. Parquet itself is
    probed by `preflight` because nothing else in this repo writes it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    csv_dir = path.parent / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    csv_path = csv_dir / (path.stem + ".csv")
    tmp = path.with_suffix(path.suffix + ".tmp")
    coerced = mixed_object_columns(frame)
    if coerced:
        frame = frame.copy()
        for name in coerced:
            frame[name] = [None if pd.isna(v) else str(v) for v in frame[name]]
    error = None
    try:
        frame.to_parquet(tmp, index=False)
    except Exception as exc:                                # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
        tmp.unlink(missing_ok=True)
    if error is not None:
        # Loud, not quiet: this branch used to look like a successful run while the
        # Parquet the record cites simply did not exist on disk.
        frame.to_csv(csv_path, index=False)
        print(f"[support] PARQUET WRITE FAILED for {path.name}: {error[:200]} — CSV view only")
        return {"path": str(csv_path), "format": "csv", "rows": int(len(frame)),
                "sha256": sha256_file(csv_path), "parquet_error": error,
                "parquet_coerced_columns": coerced}
    tmp.replace(path)
    result = {"path": str(path), "format": "parquet", "rows": int(len(frame)),
              "sha256": sha256_file(path)}
    if coerced:
        result["parquet_coerced_columns"] = coerced
        print(f"[support] {path.name}: stringified mixed-type column(s) "
              f"{', '.join(coerced)} so Parquet can hold them")
    if path.stat().st_size <= CSV_VIEW_MAX_BYTES:
        frame.to_csv(csv_path, index=False)
        result.update({"format": "parquet+csv", "csv_path": str(csv_path),
                       "csv_sha256": sha256_file(csv_path)})
    else:
        result["csv_view"] = ("skipped: parquet above the commit-size gate; the "
                              "summary tables are the published core")
        if csv_path.exists():
            csv_path.unlink()
    return result


def manifest_name(prefix: str, datasets: Sequence[str]) -> str:
    """One manifest name for one dataset scope, spelled with index dirs, not ids.

    A dataset identifier like `male-cns:v1.0` puts a colon in a tracked filename, which a
    Windows checkout of this repo cannot have — and both homologs modes (searched,
    rebuilt) must land on the same name for the same scope, so a rebuild replaces its
    own generation instead of opening a second description of it.
    """
    safe = "-".join(ROSTER[d]["index_dir"] for d in datasets)
    return f"{prefix}_{safe}.json" if safe else f"{prefix}.json"


def write_json(path: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=False, default=str) + "\n",
                   encoding="utf-8")
    tmp.replace(path)
    return {"path": str(path), "sha256": sha256_file(path)}


def read_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def checkpoint_path(paths: Dict[str, Path], run: str, stage: str) -> Path:
    return paths["manifests"] / f"checkpoint_{run}_{stage}.json"


def write_checkpoint(paths: Dict[str, Path], run: str, stage: str,
                     payload: Dict[str, Any]) -> Path:
    payload = dict(payload)
    payload.update({"protocol": PROTOCOL, "run_id": run, "stage": stage,
                    "finished_at": now_stamp()})
    path = checkpoint_path(paths, run, stage)
    write_json(path, payload)
    return path


def resume_ok(paths: Dict[str, Path], run: str, stage: str,
              config_sha: str, inputs: Dict[str, str]) -> bool:
    """Resume a completed stage only when the config and the input digests match;
    anything else re-runs it rather than mixing generations."""
    path = checkpoint_path(paths, run, stage)
    if not path.is_file():
        return False
    prior = read_json(path)
    return (prior.get("config_sha256") == config_sha
            and prior.get("input_digests") == inputs
            and prior.get("status") == "complete")


# ------------------------------------------------------------------ provenance
def _git(*args: str) -> str:
    run = subprocess.run(("git", "-C", str(be.DROCAT), *args),
                         capture_output=True, text=True, check=False)
    return run.stdout.strip()


def backend_snapshot(callables: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Live backend state, because the plan's §8 hashes are historical.

    `drocat_dirty` here decides whether a run's numbers are quotable (AGENTS.md
    §5), so it is measured per run and never copied from the plan.
    """
    snap = {
        "captured_at": now_stamp(),
        "drocat_sha": _git("rev-parse", "HEAD"),
        "drocat_branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "drocat_dirty": bool(_git("status", "--porcelain")),
        "drocat_dirty_paths": _git("status", "--porcelain").splitlines()[:40],
        "commits_past_inspection": None,
        "traced_files": {},
        "python": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "packages": {},
        "signatures": {},
    }
    for rel in TRACED_FILES:
        path = be.DROCAT / rel
        snap["traced_files"][rel] = {
            "exists": path.is_file(),
            "sha256": sha256_file(path) if path.is_file() else None,
        }
    count = subprocess.run(("git", "-C", str(be.DROCAT), "rev-list", "--count",
                            "7e60742..HEAD"), capture_output=True, text=True, check=False)
    if count.returncode == 0:
        snap["commits_past_inspection"] = int(count.stdout.strip())
    for pkg in ("numpy", "pandas", "navis", "pyarrow", "requests"):
        try:
            snap["packages"][pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            snap["packages"][pkg] = None
    for name, obj in (callables or {}).items():
        try:
            snap["signatures"][name] = str(inspect.signature(obj))
        except (TypeError, ValueError) as exc:
            snap["signatures"][name] = f"unintrospectable: {exc}"
    return snap


#: The plan's §8 recorded digests, kept here so a re-measurement can name which
#: ones the live tree no longer matches.
INSPECTION_HASHES = {
    "ui/tabs/connectivity.py": "65fae11aeaa49f0d24defb78bf5b356bdd57d63fcfef38744bb7591ff936e554",
    "ui/tabs/morphology.py": "948261e62fe1e15b0f320211ea44bb77469b0f1d45ca9f7552de201c0d6ae207",
    "ui/runner.py": "64fa9107cb2a9b7bbbd91df1a1070cb2a5e7bb84284ec82deef5cbdc20de6394",
    "src/comparison/profile_comparator.py": "a347e76d311bb98d2ab13eaad7fb519c39977d3a9c6dd4c645dee708a2f0b5ee",
    "src/comparison/connectivity_profiler.py": "2b9db18e92aa8c9a9928f4d99bb393aa18c36f3232264b050aa037abf6ace4ff",
    "src/comparison/morph_cross_dataset.py": "bb354d857ba2548a8148f972a5f552f407458a3d348e5d7f3b4ae40aa61b4b3d",
    "src/morphology.py": "0d04119039d7f9fb362c2113d7b099735b171c8e2be7b364050855f67e26d5d2",
}


def hash_drift(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    drifted, matched = [], []
    for rel, entry in snapshot["traced_files"].items():
        want = INSPECTION_HASHES.get(rel)
        (matched if want and entry["sha256"] == want else drifted).append(rel)
    return {"matched": matched, "drifted": drifted,
            "drifted_count": len(drifted), "traced_count": len(TRACED_FILES)}


def registry_entry(paths: Dict[str, Path], run: str) -> Dict[str, Any]:
    """A run's record folder is registered once and reused on resume, so one run
    does not scatter across two dated folders when it crosses midnight."""
    path = paths["manifests"] / "run_registry.json"
    reg = read_json(path) if path.is_file() else {}
    return reg.get(run, {})


def register_run(paths: Dict[str, Path], run: str, record_dir: Path,
                 config_sha: str) -> Dict[str, Any]:
    path = paths["manifests"] / "run_registry.json"
    reg = read_json(path) if path.is_file() else {}
    reg[run] = {"record_dir": str(record_dir), "config_sha256": config_sha,
                "registered_at": now_stamp()}
    write_json(path, reg)
    return reg[run]


def env_declared() -> Dict[str, str]:
    return {k: os.environ[k] for k in ("TZ", "PYTHONNOUSERSITE", "DROCAT_ROOT")
            if k in os.environ}
