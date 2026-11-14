#!/usr/bin/env python
"""158 — 32-type module 3 % views (mirror of `119`)."""
import gzip
import importlib.util
import shutil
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
    "m119", Path(__file__).with_name("119_module_type_3pct_views.py"))
m119 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m119)


def configure():
    colors = cs32.normalized_clock_colors()
    m119.CLOCK = set(cs32.CLOCK_TYPES)
    m119.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m119.m86.clock_color_map = lambda: colors
    m119.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m119.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    m119.THRESHOLD = 0.03
    m119.SRC = m119.LANE / "source_data"


def main():
    configure()
    m119.main()
    # Keep the two large input path stores under GitHub's 100 MB limit.
    for name in ("FAFB_paths.csv", "MCNS_paths.csv"):
        plain = m119.SRC / "input" / name
        if plain.is_file():
            with gzip.open(str(plain) + ".gz", "wb") as fh,                     plain.open("rb") as src:
                shutil.copyfileobj(src, fh)
            plain.unlink()


if __name__ == "__main__":
    main()
