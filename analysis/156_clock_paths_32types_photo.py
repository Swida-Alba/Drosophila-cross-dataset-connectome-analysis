#!/usr/bin/env python
"""156 — 32-type photo-to-clock merged views (mirror of `101`, 1 %)."""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m101", Path(__file__).with_name("101_photo_to_clock.py"))
m101 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m101)

PHOTO = cs32.PROCESSED_RUNS / "photo1pct"
LANE = cs32.CLOCK_PATHS / "photo-to-clock"


def configure():
    cs32.PATH_LANE = LANE
    cs32.PATH_TABLES = LANE / "tables"
    cs32.PATH_FIGURES = LANE / "figures"
    cs32.PATH_REPORTS = LANE / "reports"
    m101.PHOTO = PHOTO
    m101.PROD = PHOTO / "production"
    m101.LANE = LANE
    m101.TABLES = LANE / "tables"
    m101.FIGS = LANE / "figures"
    m101.cs = cs32
    colors = cs32.normalized_clock_colors()
    m101.m86.clock_color_map = lambda: colors
    m101.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m101.m86.set_alpha_rules(0.01)
    m101.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m101.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    (LANE / "tables").mkdir(parents=True, exist_ok=True)
    (LANE / "figures").mkdir(parents=True, exist_ok=True)


def main():
    configure()
    m101.main()


if __name__ == "__main__":
    main()
