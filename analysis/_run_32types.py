#!/usr/bin/env python
"""Run a clock-paths lane script with the 32-type support injected.

Usage:
    python analysis/_run_32types.py analysis/105_module_type_paths.py --threshold 0.03 ...

The target script imports `_clock_network_support`; this launcher puts
`_clock_paths_32types_support` under that name first, then executes the target
as `__main__` with the remaining argv.
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402

sys.modules["_clock_network_support"] = cs32

script = Path(sys.argv[1]).resolve()
sys.argv = [str(script)] + sys.argv[2:]
runpy.run_path(str(script), run_name="__main__")
