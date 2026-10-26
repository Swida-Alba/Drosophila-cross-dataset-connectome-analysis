"""Shared support for the 31-type mirror of the clock-network lanes.

The 21-type study lives in `_clock_network_support.py` (63-79, 108). This
module re-points the same code at the 31-type regrouping: the label map, the
31 labels in `clock_31types_dictionary` order, and the deliverable/bulk paths
under `data/clock-network-31types/`. It does not fork any DROCAT call — the
lane wrappers import the 21-type module and swap its `cs` for this one.

`gate_label_map` re-pivots the 31-label map against
`data/clock_validated_31types/combined_31types_per-dataset.csv` (242/245/198,
every bodyId in exactly one label), the same basis `131` used to derive it.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as base  # noqa: E402

VALIDATED = be.PROJECT / "data" / "clock_validated_31types"
COMBINED = VALIDATED / "combined_31types_per-dataset.csv"
LABEL_MAP = VALIDATED / "LabelMapper_clock_31types_FAFB-MCNS-BANC.json"
DELIVERABLE = be.PROJECT / "data" / "clock-network-31types"
TABLES = DELIVERABLE / "tables"
PROCESSED_RUNS = be.PROCESSED / "clock_network_31types"

DATASETS = list(base.DATASETS)
SAFE = dict(base.SAFE)

#: The regrouping order = the label map's own order (14 non-DN3, l-CPDN3,
#: APDN3a-d, the 12 s-CPDN3 subtypes). One list for every lane.
TYPE31 = list(json.loads(LABEL_MAP.read_text(encoding="utf-8"))
              ["source_mapping"]["custom_label"])
if len(TYPE31) != 31 or len(set(TYPE31)) != 31:
    raise SystemExit(f"[31-support] label map carries {len(TYPE31)} labels")
CLOCK_TYPES = TYPE31
CLOCK_TYPE_SET = frozenset(TYPE31)

EXPECTED_NEURONS = {"flywire_FAFB_v783": 242, "male-cns:v1.0": 245,
                    "banc_v888": 198}

fail = base.fail
sha256 = base.sha256
filter_kwargs = base.filter_kwargs
live_nt_map = base.live_nt_map
canon_nt = base.canon_nt
queried_ids = base.queried_ids


def _combined_members() -> dict:
    """{ds: {label: [bodyId]}} from the regrouping's combined table."""
    d = pd.read_csv(COMBINED, dtype=str)
    d["_order"] = d["order"].astype(int)
    d = d.sort_values("_order")
    if list(d["type31"]) != TYPE31:
        fail(f"{COMBINED.name}: labels differ from the label map")
    cols = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
            "banc_v888": "BANC"}
    out = {}
    for ds, col in cols.items():
        members = {}
        for r in d.itertuples():
            ids = [x.strip() for x in
                   str(getattr(r, f"{col}_bodyIds")).split(";") if x.strip()]
            if len(ids) != int(getattr(r, f"{col}_n")):
                fail(f"{r.type31}/{ds}: bodyId list does not match its count")
            members[r.type31] = ids
        out[ds] = members
    return out


def gate_label_map(*, log=print):
    """Re-pivot the 31-label map against the combined table.

    Returns (labels, per_dataset_members{ds:{label:[bodyId,...]}}, counts)."""
    truth = _combined_members()
    mapping = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    if mapping.get("format") != "drocat_custom_groups/v1":
        fail(f"{LABEL_MAP.name}: format tag is not drocat_custom_groups/v1")
    src = mapping["source_mapping"]
    labels = list(src["custom_label"])
    if labels != TYPE31:
        fail(f"{LABEL_MAP.name}: label order differs from the combined table")
    per_ds, counts = {}, {}
    for ds in DATASETS:
        got = {t: sorted(map(str, ids))
               for t, ids in zip(labels, src[ds])}
        for t in labels:
            if got[t] != sorted(truth[ds][t]):
                fail(f"{LABEL_MAP.name}: member drift at ({t}, {ds}): "
                     f"map {len(got[t])} vs source {len(truth[ds][t])}")
        per_ds[ds] = got
        n = sum(len(v) for v in got.values())
        if n != EXPECTED_NEURONS[ds]:
            fail(f"{ds}: {n} neurons, expected {EXPECTED_NEURONS[ds]}")
        counts[ds] = n
    everything = [b for ds in per_ds for ids in per_ds[ds].values()
                  for b in ids]
    if len(everything) != len(set(everything)):
        fail("a bodyId appears in more than one 31-type label")
    log(f"[31-support] label map OK: {counts}")
    return labels, per_ds, counts


def clock_intermediates_removed(df: pd.DataFrame, inter_col: str):
    """True where an intermediate chain uses a 31-type clock label."""
    def uses_clock(cell) -> bool:
        toks = [t.strip() for t in str(cell or "").replace("→", "->")
                .split("->") if t.strip()]
        return any(t in CLOCK_TYPE_SET for t in toks)
    return df[inter_col].map(uses_clock)


def ensure_dirs() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)


def write_deliverable(name: str, frame: pd.DataFrame) -> Path:
    ensure_dirs()
    out = TABLES / name
    frame.to_csv(out, index=False)
    return out


def write_record(topic: str, manifest: dict, *, record_md_lines: list[str],
                 dropped_kwargs: dict | None = None) -> Path:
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
