"""32-type support for the clock-paths mirror (`data/clock-paths-32types`).

Import this module in place of `_clock_network_support` when loading a
clock-paths lane script. It delegates every unset name to the 21-type module
and overrides only the population, label map and deliverable/run roots. The
canonical 32-type map is never rewritten; `gate_label_map` re-pivots it against
`data/clock_validated_32types/combined_32types_per-dataset.csv`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[0]))

import drocat_backend as be  # noqa: E402

be.use_drocat()

import _clock_network_support as base  # noqa: E402
import _clock_network_32types_support as net32  # noqa: E402

VALIDATED = net32.VALIDATED
LABEL_MAP = net32.LABEL_MAP
TYPE32 = list(net32.TYPE32)
CLOCK_TYPES = TYPE32
CLOCK_TYPE_SET = frozenset(TYPE32)
EXPECTED_NEURONS = dict(net32.EXPECTED_NEURONS)
normalized_clock_colors = net32.normalized_clock_colors
gate_label_map = net32.gate_label_map

DELIVERABLE = be.PROJECT / "data" / "clock-paths-32types"
CLOCK_PATHS = DELIVERABLE
PROCESSED_RUNS = be.PROCESSED / "clock_network_32types_paths"
TABLES = DELIVERABLE / "tables"
PATH_LANE = DELIVERABLE / "R7_R8-to-clock"
PATH_TABLES = PATH_LANE / "tables"
PATH_FIGURES = PATH_LANE / "figures"
PATH_REPORTS = PATH_LANE / "reports"

BANC_CSV = VALIDATED / "BANC_validated_197_32types.csv"
MCNS_CSV = VALIDATED / "MCNS_validated_245_32types.csv"
FAFB_CSV = base.FAFB_CSV

#: Base `SOURCES` carries the 21-type published counts; the 32-type roster is
#: 242 / 245 / 197 and the BANC CSV above drops the CB3767 fragment.
SOURCES = {
    "flywire_FAFB_v783": (FAFB_CSV, "type", 242),
    "male-cns:v1.0": (MCNS_CSV, "settled_type", 245),
    "banc_v888": (BANC_CSV, "settled_type", 197),
}

MIN_SYNAPSE = base.MIN_SYNAPSE
DATASETS = list(base.DATASETS)
SAFE = dict(base.SAFE)
fail = base.fail
sha256 = base.sha256
live_nt_map = base.live_nt_map
canon_nt = base.canon_nt
filter_kwargs = base.filter_kwargs
queried_ids = base.queried_ids

#: Provenance labels used in lane READMEs and records.
CLOCK_POPULATION = {"FAFB": 242, "MCNS": 245, "BANC": 197}
CLOCK_LABEL_COUNT = len(TYPE32)


def write_path_table(name, frame):
    """Base writes through its own globals; re-point it at the 32-type lane."""
    PATH_TABLES.mkdir(parents=True, exist_ok=True)
    out = PATH_TABLES / name
    frame.to_csv(out, index=False)
    return out


def __getattr__(name):
    return getattr(base, name)
