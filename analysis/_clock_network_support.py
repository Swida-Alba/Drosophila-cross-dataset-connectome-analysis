"""Shared support for the intra-clock network operations `63`/`64`/`65`.

This repo's clock-to-clock network study drives two DROCAT backends — the
Connection > Network tab (`coana.FindNeuronConnection`) and the Cross-dataset >
Paths tab (`comparison.ComparisonAnalyzer`) — over one population: the 21 settled
clock labels from `53`'s LabelMapper (FAFB 242 on native `type`, MCNS 245 and
BANC 198 on `settled_type`; 685 bodyIds).

Those backends are still being refined in DROCAT, so this module exists for ONE
reason: make the three scripts re-runnable after a DROCAT change without editing
each of them. It centralises the parts a backend edit can disturb —

  * the label map + its three sources (re-pivoted, gated; §0/§3),
  * the neurotransmitter canonicalisation map, imported LIVE from
    `ComparisonAnalyzer._NT_NORMALIZATION_MAP` so a DROCAT rename is followed
    (a frozen copy here would drift — the same trap the `drocat-skills.md`
    contract warns about);
  * `filter_kwargs` — pass a constructor only the keyword arguments it still
    accepts, and LOUDLY record any it dropped, instead of a future `TypeError`
    killing a re-run mid-campaign.

Everything here is read-only over DROCAT (AGENTS.md §1: never edit the pipeline
from an article session). It writes nothing; the calling script does.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

# drocat_backend lives at the project root (one level above analysis/).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

# --------------------------------------------------------------------------- #
# Paths and the §0 / 53 population (the single source of truth for all three)
# --------------------------------------------------------------------------- #
VALIDATED = be.PROJECT / "data" / "clock_validated_expanded"
LABEL_MAP = VALIDATED / "LabelMapper_clock_FAFB-MCNS-BANC.json"
FAFB_CSV = be.PROJECT / "data" / "clock_native" / "fafb_circadian_clock.csv"
MCNS_CSV = VALIDATED / "MCNS_validated_245.csv"
BANC_CSV = VALIDATED / "BANC_validated_198.csv"

#: repo column order (the reference volume in the middle — 54:121)
DATASETS = ["male-cns:v1.0", "flywire_FAFB_v783", "banc_v888"]
#: dataset key -> (source table, the column that carries the settled label,
#: expected row count). The label column differs: FAFB is native, the other two
#: are the derived `settled_type` (26 / 35).
SOURCES = {
    "flywire_FAFB_v783": (FAFB_CSV, "type", 242),
    "male-cns:v1.0": (MCNS_CSV, "settled_type", 245),
    "banc_v888": (BANC_CSV, "settled_type", 198),
}
#: the Network / Paths backends key folders on a filesystem-safe dataset name.
SAFE = {ds: ds.replace(":", "_").replace(".", "_") for ds in DATASETS}

#: AGENTS.md §0 order — the 21 clock types, fixed so every deliverable sorts alike.
CLOCK_TYPES = [
    "5th-LNv", "APDN3", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE",
    "DN2", "LNd_CRY+", "LNd_CRY+_ITP+", "LNd_CRY-", "LPN", "l-CPDN3", "l-LNv",
    "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E", "s-LNv",
]
CLOCK_TYPE_SET = frozenset(CLOCK_TYPES)

#: The tracked deliverable folder (a sibling of `clock_validated_expanded/`).
DELIVERABLE = be.PROJECT / "data" / "clock-network"
TABLES = DELIVERABLE / "tables"
#: Path-to-clock deliverables (the R7/R8 lane now; R1-6 and other source
#: populations later). The bulk runs stay under PROCESSED_RUNS.
CLOCK_PATHS = be.PROJECT / "data" / "clock-paths"
#: One source→target lane per subfolder. The R7/R8→clock lane is the first.
PATH_LANE = CLOCK_PATHS / "R7_R8-to-clock"
PATH_TABLES = PATH_LANE / "tables"
PATH_FIGURES = PATH_LANE / "figures"
PATH_REPORTS = PATH_LANE / "reports"
#: The backends' own bulk run folders: regenerable, under the ignored `data/processed/*`
#: prefix (AGENTS.md §3), never committed — only the small finals reach TABLES.
PROCESSED_RUNS = be.PROCESSED / "clock_network"

MIN_SYNAPSE = 3  # Network tab built-in default (ui/config DEFAULTS); BANC's tier


def fail(msg: str) -> None:
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------- #
# Neurotransmitter canonicalisation — imported LIVE so a DROCAT edit is followed
# --------------------------------------------------------------------------- #
def live_nt_map() -> dict:
    """The canonicaliser DROCAT itself uses when it names an edge's transmitter.

    Imported from `ComparisonAnalyzer._NT_NORMALIZATION_MAP` at call time. If a
    future DROCAT removes/relocates the attribute the caller gets a loud gate
    failure, not a silent wrong-conservation number."""
    from comparison.comparison_analyzer import ComparisonAnalyzer

    nt = getattr(ComparisonAnalyzer, "_NT_NORMALIZATION_MAP", None)
    if not isinstance(nt, dict) or "GLUT" not in nt:
        fail("_NT_NORMALIZATION_MAP is unavailable or changed shape on the "
             "current DROCAT head; do NOT fall back to a frozen copy — re-read "
             "the backend before quoting a transmitter-conservation number.")
    return nt


def canon_nt(value: object, nt_map: dict) -> str:
    s = str(value or "").strip()
    if not s:
        return "unknown"
    return nt_map.get(s.upper(), s.lower())


# --------------------------------------------------------------------------- #
# filter_kwargs — the reusability shim
# --------------------------------------------------------------------------- #
def filter_kwargs(cls, kwargs: dict, *, log=print) -> tuple[dict, dict]:
    """Split `kwargs` into what `cls` (a dataclass backend) still accepts and
    what it no longer does. A re-run against a refined DROCAT then drops stale
    keys and records them instead of raising `TypeError`."""
    valid = {f.name for f in dataclasses.fields(cls)}
    kept = {k: v for k, v in kwargs.items() if k in valid}
    dropped = {k: v for k, v in kwargs.items() if k not in valid}
    if dropped:
        log(f"[support] WARNING dropped {len(dropped)} unsupported "
            f"{cls.__name__} kwarg(s): {sorted(dropped)} — the backend API "
            f"moved; re-check the composition.")
    return kept, dropped


# --------------------------------------------------------------------------- #
# Label map + its three sources: re-pivot, then gate (mirrors 54:164-208)
# --------------------------------------------------------------------------- #
def _pivot_one(path: Path, label_col: str, expected_rows: int, ds_key: str) -> dict:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected_rows:
        fail(f"{path.name}: {len(df)} rows, expected {expected_rows}")
    if df["bodyId"].duplicated().any():
        fail(f"{path.name}: duplicate bodyIds")
    observed = set(df[label_col].str.strip())
    if observed - CLOCK_TYPE_SET:
        fail(f"{path.name}: labels outside the 21 clock types: "
             f"{sorted(observed - CLOCK_TYPE_SET)}")
    if CLOCK_TYPE_SET - observed:
        fail(f"{ds_key}: clock types absent from {label_col}: "
             f"{sorted(CLOCK_TYPE_SET - observed)}")
    groups: dict[str, set] = {t: set() for t in CLOCK_TYPES}
    for body_id, label in zip(df["bodyId"], df[label_col]):
        groups[str(label).strip()].add(str(body_id).strip())
    return {t: sorted(m) for t, m in groups.items()}


def gate_label_map(*, log=print) -> tuple[list[str], dict, dict]:
    """The deliverable map must reproduce its three sources, cell for cell.

    Returns (labels, per_dataset_members{ds:{label:[bodyId,...]}}, counts)."""
    mapping = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    if mapping.get("format") != "drocat_custom_groups/v1":
        fail(f"{LABEL_MAP.name}: format tag is "
             f"{mapping.get('format')!r}, not 'drocat_custom_groups/v1'")
    src = mapping["source_mapping"]
    labels = src["custom_label"]
    if sorted(labels) != sorted(CLOCK_TYPES):
        fail(f"{LABEL_MAP.name}: label list is not the 21 clock types")
    per_ds: dict[str, dict] = {}
    for ds_key, (path, col, expected) in SOURCES.items():
        truth = _pivot_one(path, col, expected, ds_key)
        got = {t: sorted(map(str, m)) for t, m in zip(labels, src[ds_key])}
        for t in CLOCK_TYPES:
            if got[t] != truth[t]:
                fail(f"{LABEL_MAP.name}: member drift at ({t}, {ds_key}): "
                     f"map {len(got[t])} vs source {len(truth[t])}")
        per_ds[ds_key] = got
    all_ids = [b for got in per_ds.values() for m in got.values() for b in m]
    if len(all_ids) != 685 or len(set(all_ids)) != 685:
        fail(f"label map carries {len(all_ids)} rows / {len(set(all_ids))} "
             "unique bodyIds, expected 685/685")
    counts = {ds: sum(len(m) for m in per_ds[ds].values()) for ds in DATASETS}
    log(f"[support] label map OK: {counts}")
    return labels, per_ds, counts


def queried_ids(per_ds: dict, datasets: list[str]) -> list[str]:
    """The flat bodyId pool the Paths tab queries (each dataset resolves only its own)."""
    return [b for ds in datasets for lst in per_ds[ds].values() for b in lst]


def clock_intermediates_removed(df: pd.DataFrame, inter_col: str) -> pd.DataFrame:
    """Boolean mask: True where the row's intermediate chain uses a clock label.

    `inter_col` holds arrow- or `->`-separated intermediate names (a row with no
    intermediate is a direct edge -> all False). Used by `64` to enforce the
    one-interlayer-through-NON-clock-only rule (§7 register)."""
    def uses_clock(cell) -> bool:
        toks = [t.strip() for t in str(cell or "").replace("→", "->").split("->")
                if t.strip()]
        return any(t in CLOCK_TYPE_SET for t in toks)
    return df[inter_col].map(uses_clock)


# --------------------------------------------------------------------------- #
# Deliverable + record writing (mirrors 54's record tail + §5)
# --------------------------------------------------------------------------- #
def ensure_dirs() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)


def write_deliverable(name: str, frame: pd.DataFrame) -> Path:
    """Put one small final table into the tracked deliverable folder."""
    ensure_dirs()
    out = TABLES / name
    frame.to_csv(out, index=False)
    return out


def write_path_table(name: str, frame: pd.DataFrame) -> Path:
    """Put one small path-lane final into the lane's `tables/`."""
    PATH_TABLES.mkdir(parents=True, exist_ok=True)
    out = PATH_TABLES / name
    frame.to_csv(out, index=False)
    return out


def write_record(topic: str, manifest: dict, *, record_md_lines: list[str],
                 dropped_kwargs: dict | None = None) -> Path:
    """Create `records/<date>_<topic>/` and write record.md + run_manifest.json
    + provenance.json. A prior same-folder manifest is preserved, not clobbered (§5)."""
    record = be.new_record(topic)
    manifest["written_at"] = f"{datetime.now():%Y-%m-%dT%H:%M:%S}"
    if dropped_kwargs:
        manifest["dropped_backend_kwargs"] = dropped_kwargs
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text("\n".join(record_md_lines) + "\n",
                                      encoding="utf-8")
    be.write_provenance(record)
    return record
