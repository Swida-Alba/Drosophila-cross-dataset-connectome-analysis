#!/usr/bin/env python
"""160 — 32-type module 1 % sparse retry views (mirror of `122`)."""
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
    "m122", Path(__file__).with_name("122_module_1pct_sparse.py"))
m122 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m122)


def configure():
    colors = cs32.normalized_clock_colors()
    m122.m119.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m119.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m119.m86.clock_color_map = lambda: colors
    m122.m119.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m119.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    m122.m119.THRESHOLD = 0.01
    m122.m119.SRC = m122.SRC
    m122.m120.m119.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m120.m119.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m120.m119.m86.clock_color_map = lambda: colors
    m122.m120.m119.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m122.m120.m119.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)


def main():
    configure()
    m122.main()


if __name__ == "__main__":
    main()
