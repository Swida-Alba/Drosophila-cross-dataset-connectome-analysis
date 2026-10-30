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


#: Hue classes. Every member of a class sits on that class's hue slot, 3°
#: from its neighbours; each type outside these five groups is its own slot.
HUE_CLASSES = [
    ("5th-LNv", "LNd_CRY+_ITP+"),
    ("LNd_CRY+", "LNd_CRY-"),
    ("DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE"),
    tuple(t for t in TYPE32 if t.startswith("s-CPDN3")),
    ("APDN3a", "APDN3b", "APDN3c", "APDN3d"),
]
_CLASSED = {t for cls in HUE_CLASSES for t in cls}
_SINGLES = [t for t in TYPE32 if t not in _CLASSED]
if len(_SINGLES) != 6:
    raise SystemExit(f"[32-support] expected 6 single-type hue slots, got "
                     f"{len(_SINGLES)}")
#: Single-type slots are interleaved between the classes: DN1p, s-CPDN3 and
#: APDN3 each get a single-type neighbour on both sides, so the three wide
#: classes clear >40 deg instead of sitting next to each other.
HUE_SLOTS = [
    HUE_CLASSES[0], HUE_CLASSES[1], (_SINGLES[0],), HUE_CLASSES[2],
    (_SINGLES[1],), HUE_CLASSES[3], (_SINGLES[2],), HUE_CLASSES[4],
    *((t,) for t in _SINGLES[3:]),
]
if sorted(t for slot in HUE_SLOTS for t in slot) != sorted(TYPE32):
    raise SystemExit("[32-support] hue slots do not cover the 32 labels once")

#: The 32-lane strength ladder (user, 2026-10-30): the 21/31-type lanes keep
#: `69.WEIGHT_BINS` at 0.20/0.40/0.75/1.00 for their rendered pages.
WEIGHT_BINS = (
    ("1–20", 20.0, 0.10),
    ("21–50", 50.0, 0.40),
    ("51–100", 100.0, 0.70),
    (">100", math.inf, 1.00),
)

#: Strength-band opacity ladder (same bins as `69`).
STRENGTH_NOTE = ("strength bands 1-20 / 21-50 / 51-100 / >100 synapses at "
                 "10 / 40 / 70 / 100 % edge opacity")

#: The same two facts as record.md prose.
NODE_COLORS_MD = (
    "**Node colours.** Clock nodes use eleven class hue slots evenly "
    "spaced around the wheel (360/11°), single-type slots interleaved "
    "so DN1p, s-CPDN3 and APDN3 clear >40°; members of a class are "
    "3° apart. Saturation is half the palette mean (0.336) and "
    "lightness 1.20× its mean (0.625); relay nodes stay light grey.")
STRENGTH_MD = (
    "**Edge opacity.** Strength bands 1–20 / 21–50 / 51–100 / >100 "
    "synapses render at 10 / 40 / 70 / 100 % line opacity.")

NODE_HOVER_MD = (
    "**Node hover.** Every one-interlayer relay node carries its "
    "per-dataset names in the hover box (`Names by dataset`: FAFB / "
    "MCNS / BANC; a dataset with no resolved equivalent is omitted); "
    "class nodes also report how many volumes route through them.")
NODE_LABEL_MD = (
    "**Node labels.** A resolved relay class reads `MCNS(FAFB)` when "
    "the two names differ and plain `MCNS` when they agree; BANC's "
    "spelling and any multi-name sets stay in the hover.")

#: The one-interlayer path networks use a slightly stronger ladder than the
#: other 32-type networks (user, 2026-10-30).
PATH_WEIGHT_BINS = (
    ("1–20", 20.0, 0.20),
    ("21–50", 50.0, 0.45),
    ("51–100", 100.0, 0.70),
    (">100", math.inf, 1.00),
)
PATH_STRENGTH_NOTE = (
    "one-interlayer path networks: strength bands 1-20 / 21-50 / 51-100 / "
    ">100 synapses at 20 / 45 / 70 / 100 % edge opacity; other 32-type "
    "networks keep 10 / 40 / 70 / 100 %")

#: One-line provenance string every lane's run manifest carries.
NODE_COLORS_NOTE = (
    "class hues: 11 slots 360/11 deg apart, single-type slots interleaved so "
    "DN1p/s-CPDN3/APDN3 clear >40 deg, 3 deg between members of a class, "
    "flat L 0.625 (palette mean x 1.20) and S 0.336 (half the palette mean); "
    "relay nodes grey")


def normalized_clock_colors() -> dict:
    """Class hues: eleven slots evenly around the wheel, 3° inside a class.

    Saturation is half the production palette's mean (0.336) and lightness is
    1.20x its mean (0.625), so the tone stays flat. The five named classes each take
    one slot; every other type is a slot of one, giving eleven slots spaced
    360/11° apart. Single-type slots sit between the classes, so the wide
    DN1p, s-CPDN3 and APDN3 classes clear >40° of hue from each other. Members
    step 3° around their slot centre, so a class reads as one hue and its
    members stay nominally distinct. The wheel is anchored on the 5th-LNv/ITP
    class's production mean hue, preserving its orange.
    """
    p = pd.read_csv(VALIDATED / "type32_palette.csv", dtype=str)
    hls = {}
    for t, c in zip(p["type32"], p["hex"]):
        rgb = [int(str(c).lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        hls[str(t)] = colorsys.rgb_to_hls(*rgb)
    sat = sum(s for _h, _l, s in hls.values()) / len(hls) * 0.5
    light = sum(l for _h, l, _s in hls.values()) / len(hls) * 1.2
    first = HUE_SLOTS[0]
    vx = sum(math.cos(2 * math.pi * hls[t][0]) for t in first)
    vy = sum(math.sin(2 * math.pi * hls[t][0]) for t in first)
    anchor = (math.atan2(vy, vx) / (2 * math.pi)) % 1.0
    out = {}
    for k, slot in enumerate(HUE_SLOTS):
        base = (anchor + k / len(HUE_SLOTS)) % 1.0
        for i, t in enumerate(slot):
            h = (base + (i - (len(slot) - 1) / 2) * (3 / 360)) % 1.0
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
