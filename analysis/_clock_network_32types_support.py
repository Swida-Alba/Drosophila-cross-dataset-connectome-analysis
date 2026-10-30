"""Shared support for the 32-type mirror of the clock-network lanes.

The 21-type study lives in `_clock_network_support.py` (63-79, 108). This
module re-points the same code at the 32-type regrouping: the label map, the
32 labels in `clock_32types_dictionary` order, and the deliverable/bulk paths
under `data/clock-network-32types/`. It does not fork any DROCAT call — the
lane wrappers import the 21-type module and swap its `cs` for this one.

`gate_label_map` re-pivots the 32-label map against
`data/clock_validated_32types/combined_32types_per-dataset.csv` (242/245/197,
every bodyId in exactly one label), the same basis `140` used to derive it.
"""

from __future__ import annotations

import colorsys
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as base  # noqa: E402

VALIDATED = be.PROJECT / "data" / "clock_validated_32types"
COMBINED = VALIDATED / "combined_32types_per-dataset.csv"
LABEL_MAP = VALIDATED / "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
DELIVERABLE = be.PROJECT / "data" / "clock-network-32types"
TABLES = DELIVERABLE / "tables"
PROCESSED_RUNS = be.PROCESSED / "clock_network_32types"

DATASETS = list(base.DATASETS)
SAFE = dict(base.SAFE)

#: The regrouping order = the label map's own order (14 non-DN3, l-CPDN3,
#: APDN3a-d, the 12 s-CPDN3 subtypes). One list for every lane.
TYPE32 = list(json.loads(LABEL_MAP.read_text(encoding="utf-8"))
              ["source_mapping"]["custom_label"])
if len(TYPE32) != 32 or len(set(TYPE32)) != 32:
    raise SystemExit(f"[32-support] label map carries {len(TYPE32)} labels")
CLOCK_TYPES = TYPE32
CLOCK_TYPE_SET = frozenset(TYPE32)

EXPECTED_NEURONS = {"flywire_FAFB_v783": 242, "male-cns:v1.0": 245,
                    "banc_v888": 197}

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
    if list(d["type32"]) != TYPE32:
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
                fail(f"{r.type32}/{ds}: bodyId list does not match its count")
            members[r.type32] = ids
        out[ds] = members
    return out


def gate_label_map(*, log=print):
    """Re-pivot the 32-label map against the combined table.

    Returns (labels, per_dataset_members{ds:{label:[bodyId,...]}}, counts)."""
    truth = _combined_members()
    mapping = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    if mapping.get("format") != "drocat_custom_groups/v1":
        fail(f"{LABEL_MAP.name}: format tag is not drocat_custom_groups/v1")
    src = mapping["source_mapping"]
    labels = list(src["custom_label"])
    if labels != TYPE32:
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
        fail("a bodyId appears in more than one 32-type label")
    log(f"[32-support] label map OK: {counts}")
    return labels, per_ds, counts


def _hue_families(hues: dict, gap: float) -> list:
    """Single-linkage groups of hues no more than `gap` apart (wrap-aware)."""
    items = sorted(hues.items(), key=lambda kv: kv[1])
    groups, cur = [], [items[0]]
    for kv in items[1:]:
        if kv[1] - cur[-1][1] > gap:
            groups.append(cur)
            cur = [kv]
        else:
            cur.append(kv)
    groups.append(cur)
    if len(groups) > 1 and (groups[0][0][1] + 1.0) - groups[-1][-1][1] <= gap:
        groups[0] = groups.pop() + groups[0]
    return groups


def _spread_family_hues(hues: dict, step: float) -> dict:
    """Give each shared-hue family at least `step` between adjacent members.

    Members are re-laid evenly over max(the family's own circular spread,
    (n - 1) * step) around its circular mean, so a family keeps its colour
    name and a lone hue is untouched.
    """
    out = {}
    for group in _hue_families(hues, gap=8 / 360):
        if len(group) == 1:
            out[group[0][0]] = group[0][1]
            continue
        ordered = sorted(group, key=lambda kv: (kv[1] - group[0][1]) % 1.0)
        vx = sum(math.cos(2 * math.pi * h) for _t, h in ordered)
        vy = sum(math.sin(2 * math.pi * h) for _t, h in ordered)
        mean = (math.atan2(vy, vx) / (2 * math.pi)) % 1.0
        span = max((ordered[-1][1] - ordered[0][1]) % 1.0,
                   (len(ordered) - 1) * step)
        for i, (t, _h) in enumerate(ordered):
            out[t] = (mean + (i - (len(ordered) - 1) / 2)
                      * span / (len(ordered) - 1)) % 1.0
    return out


def normalized_clock_colors(step_deg: float = 4.0) -> dict:
    """The 32-type palette flattened to one tone: mean S 0.673, mean L 0.521.

    With only hue left, the types whose production hues coincide (the four
    s-CPDN3 blues, the red/orange triples, ...) would collapse to identical
    fills. `_spread_family_hues` opens each such family to at least 4 deg
    between members; 2 deg still left pairs at 5/765 RGB distance. A family's
    own wider spread is kept, a lone hue is untouched.
    """
    p = pd.read_csv(VALIDATED / "type32_palette.csv", dtype=str)
    hls = {}
    for t, c in zip(p["type32"], p["hex"]):
        rgb = [int(str(c).lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        hls[str(t)] = colorsys.rgb_to_hls(*rgb)
    sat = sum(s for _h, _l, s in hls.values()) / len(hls)
    light = sum(l for _h, l, _s in hls.values()) / len(hls)
    hues = _spread_family_hues({t: h for t, (h, _l, _s) in hls.items()},
                               step=step_deg / 360)
    out = {}
    for t, h in hues.items():
        r, g, b = colorsys.hls_to_rgb(h, light, sat)
        out[t] = "#%02x%02x%02x" % tuple(round(v * 255) for v in (r, g, b))
    if len(set(out.values())) != len(out):
        fail("normalized 32-type palette has duplicate hexes")
    return out


def clock_intermediates_removed(df: pd.DataFrame, inter_col: str):
    """True where an intermediate chain uses a 32-type clock label."""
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
