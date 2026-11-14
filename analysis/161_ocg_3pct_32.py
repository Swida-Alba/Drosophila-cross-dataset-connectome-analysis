#!/usr/bin/env python
"""161 — 32-type OCG-to-clock 3 % lane (mirror of `157`/`115`).

Sources are the ocellar-ganglion projection neurons at native type level
(OCG01a-f, OCG02a-c; BANC adds OCG08). The production is `153 --lane
ocg3pct`; this script builds the per-dataset source stores, the FAFB+MCNS
shared network, BANC direct-edge support and the 5 % summary.
"""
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

ROOT = cs32.PROCESSED_RUNS / "ocg3pct"
LANE = cs32.CLOCK_PATHS / "ocg-to-clock" / "3pct"
OCG = ["OCG01a", "OCG01b", "OCG01c", "OCG01d", "OCG01e", "OCG01f",
       "OCG02a", "OCG02b", "OCG02c", "OCG08"]


def configure():
    m115.ROOT = ROOT
    m115.PROD = ROOT / "production"
    m115.LANE = LANE
    m115.TABLES = LANE / "tables"
    m115.FIGS = LANE / "figures"
    m115.SRC = LANE / "source_data"
    m115.cs = cs32
    m115.SLUG = "ocg-to-clock"
    m115.FORCE_ROLES = True
    m115.PHOTO = set(OCG)
    m115.m113.MAPPING = ROOT / "mappings" / "clock_32types_ocg3pct_flywire_FAFB_v783.json"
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
