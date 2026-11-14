#!/usr/bin/env python
"""157 — 32-type photo-to-clock 3 % sub-lane (mirror of `115`)."""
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
    "m115", Path(__file__).with_name("115_photo_3pct_production.py"))
m115 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m115)

ROOT = cs32.PROCESSED_RUNS / "photo3pct"
LANE = cs32.CLOCK_PATHS / "photo-to-clock" / "3pct"


def configure():
    m115.ROOT = ROOT
    m115.PROD = ROOT / "production"
    m115.LANE = LANE
    m115.TABLES = LANE / "tables"
    m115.FIGS = LANE / "figures"
    m115.SRC = LANE / "source_data"
    m115.cs = cs32
    m115.m113.MAPPING = ROOT / "mappings" / "clock_32types_photo3pct.json"
    m115.CLOCK = set(cs32.CLOCK_TYPES)
    colors = cs32.normalized_clock_colors()
    m115.m86.clock_color_map = lambda: colors
    m115.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m115.m86.set_alpha_rules(0.03)
    m115.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m115.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    for d in (m115.TABLES, m115.FIGS, m115.SRC):
        d.mkdir(parents=True, exist_ok=True)
    (m115.TABLES / "5pct").mkdir(parents=True, exist_ok=True)


def main():
    configure()
    m115.main()


if __name__ == "__main__":
    main()
