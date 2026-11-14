#!/usr/bin/env python
"""159 — 32-type module diagnostics (mirror of `120`)."""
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
    "m120", Path(__file__).with_name("120_module_type_diagnostics.py"))
m120 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m120)


def configure():
    colors = cs32.normalized_clock_colors()
    m120.m119.CLOCK = set(cs32.CLOCK_TYPES)
    m120.m119.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m120.m119.m86.clock_color_map = lambda: colors
    m120.m119.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m120.m119.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)


def main():
    configure()
    m120.main()


if __name__ == "__main__":
    main()
