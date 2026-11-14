#!/usr/bin/env python
"""155 — 32-type R1-6/HBeyelet→clock views (mirror of `100`)."""
import importlib.util
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m100", Path(__file__).with_name("100_visual_combined_network.py"))
m100 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m100)

BASE = cs32.PROCESSED_RUNS / "r1r6"
LANE = cs32.CLOCK_PATHS / "R1_R6_HBeyelet-to-clock"


def configure():
    cs32.PATH_LANE = LANE
    cs32.PATH_TABLES = LANE / "tables"
    cs32.PATH_FIGURES = LANE / "figures"
    cs32.PATH_REPORTS = LANE / "reports"
    m100.BASE = BASE
    m100.PROD = BASE / "production"
    m100.LANE = LANE
    m100.TABLES = LANE / "tables"
    m100.FIGS = LANE / "figures"
    m100.cs = cs32
    colors = cs32.normalized_clock_colors()
    m100.m86.clock_color_map = lambda: colors
    m100.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m100.m86.set_alpha_rules(0.01)
    m100.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m100.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    orig_render = m100.m86.render_network

    def render(edges, nodes, labels, sel, fig, *a, **k):
        if edges is None or len(edges) == 0:
            fig.parent.mkdir(parents=True, exist_ok=True)
            fig.write_text(
                "<html><body style='font-family:sans-serif;padding:2rem'>"
                "<h2>No downstream-conserved paths at 32 types</h2>"
                "<p>No exact suffix after the BANC layer-2 node is shared by "
                "FAFB, male-CNS and BANC for any 32-type clock target.</p>"
                "</body></html>")
            return
        return orig_render(edges, nodes, labels, sel, fig, *a, **k)

    m100.m86.render_network = render
    orig_build = m100.build_page

    def build(selected, view, *a, **k):
        if view == "conserved" and not selected:
            e = pd.DataFrame(columns=[
                "source", "target", "ratio_adj", "intra_clock",
                "first_layer_edge", "line_style", "banc_supported"])
            n = pd.DataFrame(columns=["node", "role", "target"])
            p = pd.DataFrame(columns=["path", "source", "target"])
            return (e, n, {}, set(), p,
                    "No downstream-conserved paths at 32 types.")
        return orig_build(selected, view, *a, **k)

    m100.build_page = build
    m100.coverage_rows = lambda *a, **k: []
    ext = BASE / "external"
    ext.mkdir(parents=True, exist_ok=True)
    for lab, name in (("FAFB", "scope_max_flywire_FAFB_v783.csv"),
                      ("MCNS", "scope_max_male-cns_v1_0.csv"),
                      ("BANC", "scope_banc_v888.csv")):
        src = BASE / "scope" / f"scope_common_{m100.SAFES[lab]}.csv"
        if src.is_file():
            shutil.copy(src, ext / name)
    (LANE / "tables").mkdir(parents=True, exist_ok=True)
    (LANE / "figures").mkdir(parents=True, exist_ok=True)


def main():
    configure()
    m100.main()


if __name__ == "__main__":
    main()
