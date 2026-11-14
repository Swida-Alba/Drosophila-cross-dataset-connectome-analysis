#!/usr/bin/env python
"""219 — split the bilateral clock upstream into four groups.

Question
    Of the top-10 + hub bilateral upstream types, which feed DN1pA, which
    feed 5th-LNv + LNd_CRY+_ITP+, which feed s-CPDN3d1, and which feed none
    of the three — and per volume, how many cells of each type carry those
    routes?

Inputs
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    data/clock-upstream-2hop/bilateral/tables/01_bilateral_neurons_<ds>.csv
    data/clock-upstream-2hop/bilateral/top10/tables/13_top10_type_coverage.csv
    data/clock-upstream-2hop/bilateral/top10_hub/tables/15_top10_hub_nodes.csv
    data/clock-upstream-2hop/bilateral/top10_hub/symmetry/tables/20_symmetry_by_type_merged.csv

Outputs
    data/clock-upstream-2hop/bilateral/groups/
      README.md, manifest.json
      tables/23_group_definition.csv
      tables/24_upstream_type_groups.csv
      tables/25_group_membership.csv
      tables/26_group_summary_by_volume.csv
    records/<date>_type_mapper-clock-upstream-groups/

Rule
    The population is the 14 upstream nodes of the `top10_hub` network
    (`15`) — the 10 global top-10 types by clock-target coverage (`13`) plus
    each hub's top-3 by synapses — kept where they carry an FM-shared edge.
    A group is a set of those UPSTREAM TYPES. Membership is by the clock
    type the type reaches, in this priority order:
      `DN1pA`                 — an FM-shared edge into DN1pA
      `5th-LNv+LNd_CRY+_ITP+` — an FM-shared edge into 5th-LNv or
                                LNd_CRY+_ITP+ (the two hub types Zandawala
                                et al. name as the morning-startle pair)
      `s-CPDN3d1`             — an FM-shared edge into s-CPDN3d1, the third
                                hub `205` began selecting on 2026-11-05
      `others`                — every remaining FM-shared upstream type
    The first two groups are disjoint (`09` measured that no type feeds
    both); this script re-derives that and refuses if it ever breaks. The
    s-CPDN3d1 group is NOT disjoint from DN1pA — SMP523 feeds both and stays
    with DN1pA by the priority above, which is recorded in `23` so the
    overlap is visible rather than silent.
    The cell counts are gated against `20`'s per-type FAFB/MCNS neuron
    counts, so the rendered population cannot drift from the published
    symmetry population. A type's
    CELLS are its strict bilateral bodies in each volume (`01`), with the
    soma side carried from that table's `pre_soma_side` (FAFB `hemisphere`,
    male-CNS `somaSide` with the `rootSide` fallback, BANC `Soma side`).
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "groups"
TABLES = OUT / "tables"
EDGES = ROOT / "network" / "tables" / "10_fmshared_edges.csv"
VOL_LABEL = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
             "BANC": "banc_v888"}
DN1PA = "DN1pA"
HUB_5TH = ["5th-LNv", "LNd_CRY+_ITP+"]
HUB_D1 = ["s-CPDN3d1"]
GROUPS = {
    "DN1pA": dict(label="DN1pA upstream",
                  color="#7fc080", rule="FM-shared edge into DN1pA"),
    "5th-LNv+LNd_CRY+_ITP+": dict(
        label="5th-LNv + LNd_CRY+_ITP+ upstream", color="#c09d7f",
        rule="FM-shared edge into 5th-LNv or LNd_CRY+_ITP+"),
    "s-CPDN3d1": dict(
        label="s-CPDN3d1 upstream", color="#8A6FB0",
        rule="FM-shared edge into s-CPDN3d1, not already in a hub group "
             "above it"),
    "others": dict(label="Other clock upstream", color="#6E7B8B",
                   rule="FM-shared upstream type with no hub edge"),
}
ORDER = list(GROUPS)
#: one hue per upstream type, in the deck's row order. Every hue must clear the
#: same white-distance test as the group colours (mean channel below ~150, so
#: `50`'s ink classifier reads a single tube as skeleton), and all 14 must be
#: distinct — the deck is coloured by type now, not by group.
TYPE_PALETTE = ["#FF7F0E", "#2CA02C", "#9B1B4B", "#1C39BB", "#17BECF",
                "#173F8A", "#8E24AA", "#BCBD22", "#D62728", "#9467BD",
                "#0F6E6E", "#1F77B4", "#1B5E20", "#B8860B"]


def lab76(hexv):
    """sRGB hex -> CIE76 Lab (D65), for the palette-separation floors."""
    r, g, b = [int(hexv[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = lin(r), lin(g), lin(b)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = (0.2126 * r + 0.7152 * g + 0.0722 * b)
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda v: v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116
    return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))


def de76(a, b):
    return sum((p - q) ** 2 for p, q in zip(lab76(a), lab76(b))) ** 0.5


def palette_floors(t):
    """Closest CIE76 pair per group, and across the whole 14-type palette."""
    floors = {g: min(de76(a, b) for a, b in itertools.combinations(
        sub.type_color, 2)) for g, sub in t.groupby("group")}
    glob = min(de76(a, b) for a, b in itertools.combinations(t.type_color, 2))
    return floors, glob
# Every group hue must sit far enough from white that `50`'s ink classifier reads
# a single tube as skeleton (`dev > 90`) rather than as the mesh band; a pale
# grey like #BFBFBF only clears 64, which crops the population box to a fragment.


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[219 GATE FAIL] {msg}")


NODES = (ROOT / "top10_hub" / "tables" / "15_top10_hub_nodes.csv")
SYM = (ROOT / "top10_hub" / "symmetry" / "tables"
       / "20_symmetry_by_type_merged.csv")
EXPECTED_TYPES = 14


def hub_groups_of(clock_types):
    """Every hub group a type feeds, in priority order."""
    cs = set(clock_types)
    out = []
    if DN1PA in cs:
        out.append("DN1pA")
    if cs & set(HUB_5TH):
        out.append("5th-LNv+LNd_CRY+_ITP+")
    if cs & set(HUB_D1):
        out.append("s-CPDN3d1")
    return out


def assign():
    """Upstream type -> group, over the top-10 + hub nodes only."""
    scope = list(pd.read_csv(NODES).query("role == 'upstream'").node)
    if len(scope) != EXPECTED_TYPES:
        fail(f"{len(scope)} top10_hub upstream nodes, expected "
             f"{EXPECTED_TYPES}")
    e = pd.read_csv(EDGES)
    shared = e[e.pre_key.isin(scope)].copy()
    dropped = [k for k in scope if k not in set(shared.pre_key)]
    if dropped:
        fail(f"hub types with no FM-shared edge: {dropped}")
    dn = set(shared.loc[shared.clock_type == DN1PA, "pre_key"])
    hub = set(shared.loc[shared.clock_type.isin(HUB_5TH), "pre_key"])
    d1 = set(shared.loc[shared.clock_type.isin(HUB_D1), "pre_key"])
    both = dn & hub
    if both:
        fail(f"types feed both hub groups: {sorted(both)} — `09` said none")
    if not d1:
        fail("no upstream type reaches s-CPDN3d1 on an FM-shared edge")
    #: priority: DN1pA > 5th-LNv+LNd_CRY+_ITP+ > s-CPDN3d1 > others, so a
    #: type feeding two hubs lands in the earlier group and the overlap is
    #: reported rather than hidden
    overlap = sorted((d1 & (dn | hub)))
    grp = {k: ("DN1pA" if k in dn else
               "5th-LNv+LNd_CRY+_ITP+" if k in hub else
               "s-CPDN3d1" if k in d1 else "others")
           for k in shared.pre_key}
    return shared, grp, overlap


def gate_against_symmetry(mem):
    """`20` is the published per-type neuron census of this same population."""
    s = pd.read_csv(SYM).set_index("pre_key")
    per = (mem.groupby(["pre_key", "dataset"]).bodyId_pre.nunique()
           .unstack(fill_value=0))
    bad = []
    for k, row in s.iterrows():
        for lab, col in (("FAFB", "n_FAFB"), ("MCNS", "n_MCNS")):
            if int(per.loc[k, lab]) != int(row[col]):
                bad.append(f"{k}/{lab} {int(per.loc[k, lab])}!={row[col]}")
    if bad:
        fail("cell counts differ from `20`: " + "; ".join(bad))
    return int(s.neurons.sum())


def membership(grp):
    """Each group's strict bilateral cells, per volume, from `01`."""
    rows = []
    for lab, safe in VOL_LABEL.items():
        d = pd.read_csv(ROOT / "tables" / f"01_bilateral_neurons_{safe}.csv",
                        dtype=str)
        cells = (d[["bodyId_pre", "pre_key", "pre_display", "pre_class",
                    "pre_soma_side", "pre_nt"]]
                 .drop_duplicates("bodyId_pre"))
        cells = cells[cells.pre_key.isin(grp)].copy()
        if cells.pre_key.nunique() != len(cells.pre_key.unique()):
            fail(f"{lab}: display drift within one pre_key")
        cells["group"] = cells.pre_key.map(grp)
        cells["dataset"] = lab
        for t, x in cells.groupby("pre_key"):
            if x.pre_display.nunique() != 1:
                fail(f"{lab}/{t}: {sorted(x.pre_display.unique())}")
        rows.append(cells[["dataset", "group", "pre_key", "pre_display",
                           "pre_class", "bodyId_pre", "pre_soma_side",
                           "pre_nt"]])
    m = pd.concat(rows, ignore_index=True)
    m["pre_soma_side"] = m.pre_soma_side.fillna("U").replace("", "U")
    return m.sort_values(["group", "pre_key", "dataset", "bodyId_pre"])


def type_table(e, grp, mem):
    """One row per FM-shared upstream type with its group and its reach."""
    e = e.copy()
    e["tF"] = e.n_targets_L_FAFB + e.n_targets_R_FAFB
    e["tM"] = e.n_targets_L_MCNS + e.n_targets_R_MCNS
    # a type's display spells its native members per volume, so the three
    # volumes get three columns and the row label stays the atomic pre_key
    disp = {lab: mem[mem.dataset == lab].drop_duplicates("pre_key")
                 .set_index("pre_key").pre_display.to_dict()
            for lab in VOL_LABEL}
    first = next((disp[lab] for lab in VOL_LABEL if disp[lab]), {})
    cls = mem.groupby("pre_key").pre_class.first()
    rows = []
    for k, g in e.groupby("pre_key"):
        per = mem[mem.pre_key == k].groupby("dataset").bodyId_pre.nunique()
        side = (mem[mem.pre_key == k]
                .groupby(["dataset", "pre_soma_side"]).size().unstack()
                .reindex(columns=["L", "R", "U"], fill_value=0).fillna(0))
        rows.append({
            "group": grp[k], "group_label": GROUPS[grp[k]]["label"],
            "group_color": GROUPS[grp[k]]["color"],
            "pre_key": k,
            "pre_display_FAFB": disp["FAFB"].get(k, ""),
            "pre_display_MCNS": disp["MCNS"].get(k, ""),
            "pre_display_BANC": disp["BANC"].get(k, ""),
            "pre_class": cls.get(k, first.get(k, "")),
            "clock_types_shared": int(g.clock_type.nunique()),
            "clock_types": ";".join(sorted(g.clock_type.unique(),
                                           key=m193.TYPE32.index)),
            "into_DN1pA": int(DN1PA in set(g.clock_type)),
            "into_5th_LNd": int(len({*g.clock_type} & set(HUB_5TH))),
            "into_s_CPDN3d1": int(len({*g.clock_type} & set(HUB_D1))),
            #: EVERY hub group this type feeds, and the ones that lost it to
            #: priority — so a group's roster never silently omits a member
            "hub_groups_fed": ";".join(hub_groups_of(set(g.clock_type))),
            "hub_groups_lost": ";".join(
                c for c in hub_groups_of(set(g.clock_type)) if c != grp[k]),
            "hub_overlap": ("yes" if len(hub_groups_of(set(g.clock_type))) > 1
                            else "no"),
            "synapses_fm_mean": float(g.weight.sum()),
            "syn_FAFB": float(g.syn_FAFB.sum()),
            "syn_MCNS": float(g.syn_MCNS.sum()),
            "syn_BANC": float(g.banc_direct_syn.sum()),
            "targets_FAFB": int(g.tF.sum()), "targets_MCNS": int(g.tM.sum()),
            "banc_direct_edges": int(g.banc_direct.sum()),
            "cells_FAFB": int(per.get("FAFB", 0)),
            "cells_MCNS": int(per.get("MCNS", 0)),
            "cells_BANC": int(per.get("BANC", 0)),
            **{f"{lab}_{s}": int(side.loc[lab, s]) if lab in side.index else 0
               for lab in VOL_LABEL for s in ("L", "R")},
        })
    t = pd.DataFrame(rows)
    t["_o"] = t.group.map({g: i for i, g in enumerate(ORDER)})
    t = (t.sort_values(["_o", "targets_FAFB", "targets_MCNS", "pre_key"],
                       ascending=[True, False, False, True])
         .drop(columns="_o").reset_index(drop=True))
    if len(t) != EXPECTED_TYPES:
        fail(f"{len(t)} types, expected {EXPECTED_TYPES}")
    t["type_color"] = TYPE_PALETTE[:len(t)]
    if t.type_color.nunique() != len(t):
        fail("the per-type palette repeats a colour")
    for c in t.type_color:
        rgb = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        if 255 - sum(rgb) / 3.0 < 105:
            fail(f"type colour {c} is too pale for the ink classifier")
    #: the palette is chosen for separation, not just for being 14 hues:
    #: types sharing a hub group sit in the same panels, so their colours must
    #: be far apart (CIE76 dE >= 45); across the whole deck >= 25 keeps the
    #: all-14 page legible. Both floors are measured here, not assumed.
    floors, glob = palette_floors(t)
    for g, worst in floors.items():
        if worst < 45:
            fail(f"{g}: two type colours only dE {worst:.1f} apart")
    if glob < 25:
        fail(f"the deck palette's closest pair is only dE {glob:.1f}")
    log(f"[219] palette: within-group min dE >= 45, deck-wide {glob:.1f}")
    return t


def summary(t, mem):
    rows = []
    for g in ORDER:
        sub = t[t.group == g]
        for lab in VOL_LABEL:
            c = mem[(mem.group == g) & (mem.dataset == lab)]
            rows.append({
                "group": g, "group_label": GROUPS[g]["label"],
                "dataset": lab,
                "types": int(sub.pre_key.nunique()),
                "cells": int(len(c)),
                "cells_L": int((c.pre_soma_side == "L").sum()),
                "cells_R": int((c.pre_soma_side == "R").sum()),
                "cells_U": int((~c.pre_soma_side.isin(["L", "R"])).sum()),
                "fmshared_edges": int(sub.clock_types_shared.sum()),
                "banc_supported_edges": int(sub.banc_direct_edges.sum()),
                "synapses_to_clock": float(sub[f"syn_{lab}"].sum()),
                "targets_FAFB": int(sub.targets_FAFB.sum()),
                "targets_MCNS": int(sub.targets_MCNS.sum()),
            })
    return pd.DataFrame(rows)


def definition(t):
    rows = []
    for g in ORDER:
        sub = t[t.group == g]
        rows.append({
            "group": g, "group_label": GROUPS[g]["label"],
            "rule": GROUPS[g]["rule"], "color": GROUPS[g]["color"],
            "types": int(len(sub)),
            "keys": ";".join(sorted(sub.pre_key)),
            "fm_edges": int(sub.clock_types_shared.sum()),
            "banc_direct_edges": int(sub.banc_direct_edges.sum()),
            "cells_FAFB": int(sub.cells_FAFB.sum()),
            "cells_MCNS": int(sub.cells_MCNS.sum()),
            "cells_BANC": int(sub.cells_BANC.sum()),
            "clock_types_reached": int(len(set(
                ";".join(sub.clock_types).split(";")))),
            #: types that feed this hub group but sit in an earlier-priority
            #: group, so the group's missing member is named rather than lost
            "priority_overlaps": ";".join(
                sorted(f"{r.pre_key}->{r.group}" for r in t.itertuples()
                       if g in str(r.hub_groups_lost).split(";"))),
        })
    return pd.DataFrame(rows)


def readme(defn, t, summ):
    d = defn.set_index("group")
    floors, glob = palette_floors(t)
    floors_txt = ", ".join(
        f"{d.loc[g, 'group_label'].removesuffix(' upstream')} {floors[g]:.1f}"
        for g in t.group.drop_duplicates())
    lines = [
        "# `groups/` — the bilateral upstream in four groups",
        "",
        "The 14 top-10 + hub bilateral upstream types (`15`) split by the",
        "clock type they reach, in priority order: **DN1pA's**, **5th-LNv +",
        "LNd_CRY+_ITP+**'s, **s-CPDN3d1**'s, then **others** (no hub edge).",
        "Cells are",
        "the strict bilateral bodies of each type in each volume, gated",
        "against `20`'s published per-type neuron counts.",
        "",
        "## The four groups",
        "",
        "| group | rule | types | FAFB cells | MCNS cells | BANC cells | edges | BANC-supported |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for g in ORDER:
        r = d.loc[g]
        lines.append(
            f"| **{r.group_label}** ({g}) | {r.rule} | {int(r.types)} | "
            f"{int(r.cells_FAFB)} | {int(r.cells_MCNS)} | "
            f"{int(r.cells_BANC)} | {int(r.fm_edges)} | "
            f"{int(r.banc_direct_edges)} |")
    lines += [
        "",
        "- DN1pA and 5th-LNv+LNd_CRY+_ITP+ are disjoint (`09`'s finding, "
        "re-derived at every build). The other groups overlap it: "
        + ("; ".join(
            f"**{r.pre_key}** feeds {r.hub_groups_fed.replace(';', ' and ')}"
            + f" and sits in `{r.group}`"
            for r in t[t.hub_overlap == "yes"].itertuples())
           or "no type feeds two hub groups") + ".",
        "`23`'s `priority_overlaps` column names each displaced type on the",
        "  group that lost it, so no hub roster is quietly short a member.",
        f"- `others` reaches {int(d.loc['others'].clock_types_reached)} of the "
        "32 clock types without touching DN1pA,",
        "  5th-LNv, LNd_CRY+_ITP+ or s-CPDN3d1.",
        "",
        "## Types per group",
        "",
    ]
    for g in ORDER:
        sub = t[t.group == g]
        lines += [f"### {GROUPS[g]['label']} — {len(sub)} types", ""]
        lines += ["| upstream type | class | clock types | F/M targets | "
                  "BANC edges | cells F/M/B |",
                  "| --- | --- | ---: | --- | ---: | --- |"]
        for r in sub.itertuples():
            lines.append(
                f"| {r.pre_key} | {r.pre_class} | "
                f"{int(r.clock_types_shared)} | {int(r.targets_FAFB)} / "
                f"{int(r.targets_MCNS)} | {int(r.banc_direct_edges)}/"
                f"{int(r.clock_types_shared)} | {int(r.cells_FAFB)} / "
                f"{int(r.cells_MCNS)} / {int(r.cells_BANC)} |")
        lines.append("")
    lines += [
        "## Companion artifacts",
        "",
        "- `220` renders these groups through the visualization → skeleton",
        "  backend into `scenes/` (one interactive group scene per volume plus",
        "  every per-type front profile).",
        "- `221` crops those profiles into "
        "`figures/type_mapper-clock-upstream-groups.pptx` — the A4 portrait",
        "  sheet: group overview, per-type rows, counts pages, then a second",
        "  copy of the group and per-type pages cropped to the FULL MESH box",
        "  instead of the cell's own ink (the ink box is the skeleton unioned",
        "  with the pixels that exceed the per-pixel median of that volume's",
        "  type profiles, which is what recovered AN05B101's truncated ventral",
        "  twigs). Its crop and count tables land in `tables/27` and",
        "  `tables/28` beside these.",
        "- `230` audits **every** cell of these 14 types in each volume —",
        "  `tables/39` and `tables/40` — so a panel note of `2 (1|1)` can be",
        "  read against the full roster: the cells the deck leaves out are",
        "  unilateral (clock contact on one side only), gated out (strict but",
        "  every clock type it reaches fails the 1 % type edge), or carry no",
        "  >= 3-synapse clock edge at all.",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `tables/23_group_definition.csv` | the four groups, their rules and the priority overlaps |",
        "| `tables/24_upstream_type_groups.csv` | one row per upstream type, including its `type_color` (one hue per type, `TYPE_PALETTE`) |",
        "| `tables/25_group_membership.csv` | one row per cell (volume × bodyId) |",
        "| `tables/26_group_summary_by_volume.csv` | group × volume counts |",
        "",
        "## Type colours",
        "",
        "`24.type_color` gives every upstream type its own hue, so a panel that",
        "holds several types can be told apart cell by cell; the group colour",
        "(`24.group_color`) survives only as the section tag. The palette is",
        "picked for separation and measured at run time: within a group (types",
        "that share panels) the closest pair is at least CIE76 dE 45 — "
        + floors_txt + " —",
        f"and across all 14 types {glob:.1f}. Types are drawn as one layer each",
        "and the panels are composited per type (`221`) so that every pixel",
        "keeps one type's hue: the merge picks the darker tube per pixel",
        "instead of taking the per-channel minimum, which used to blend",
        "overlapping arbors into a third, muddy colour.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "PYTHONNOUSERSITE=1 PYTHONPATH=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit/src:/Users/apple/",
        "Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/219_upstream_bilateral_groups.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[219] upstream groups — {datetime.now():%Y-%m-%d %H:%M:%S}")
    e, grp, overlap = assign()
    log(f"[219] {len(grp)} types; "
        + ", ".join(f"{g}={sum(1 for v in grp.values() if v == g)}"
                    for g in ORDER) + f"; overlaps {overlap}")
    mem = membership(grp)
    t = type_table(e, grp, mem)
    summ = summary(t, mem)
    defn = definition(t)
    for name, frame in (("23_group_definition.csv", defn),
                        ("24_upstream_type_groups.csv", t),
                        ("25_group_membership.csv", mem),
                        ("26_group_summary_by_volume.csv", summ)):
        frame.to_csv(TABLES / name, index=False)
        log(f"[219] wrote {name}: {len(frame)} rows")
    didx = defn.set_index("group")
    #: the priority keeps a two-hub type in one group, so the group that lost
    #: it must name it — otherwise a hub roster reads as short by one member
    for r in t.itertuples():
        for g in str(r.hub_groups_lost).split(";"):
            if g and r.pre_key not in str(didx.loc[g].priority_overlaps):
                fail(f"`23` row {g} does not record {r.pre_key} as displaced")
    total = defn[["cells_FAFB", "cells_MCNS", "cells_BANC"]].sum()
    n_sym = gate_against_symmetry(mem)
    if int(total.cells_FAFB + total.cells_MCNS) != n_sym:
        fail(f"group cells {int(total.cells_FAFB)}+{int(total.cells_MCNS)} "
             f"!= `20`'s {n_sym} neurons")
    if int(defn.types.sum()) != EXPECTED_TYPES:
        fail(f"{defn.types.sum()} types grouped, expected {EXPECTED_TYPES}")
    (OUT / "README.md").write_text(readme(defn, t, summ), encoding="utf-8")
    manifest = {
        "script": "analysis/219_upstream_bilateral_groups.py",
        "operation": "219 — bilateral upstream in four groups",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "group = FM-shared upstream type by the clock type it reaches,"
                " in priority order DN1pA > 5th-LNv+LNd_CRY+_ITP+ >"
                " s-CPDN3d1 > others; cells = strict bilateral bodies of"
                " the type per volume",
        "counts": {g: {"types": int(didx.loc[g].types),
                       "cells_FAFB": int(didx.loc[g].cells_FAFB),
                       "cells_MCNS": int(didx.loc[g].cells_MCNS),
                       "cells_BANC": int(didx.loc[g].cells_BANC)}
                   for g in ORDER},
        "files": [str((TABLES / n).relative_to(be.PROJECT))
                  for n in ("23_group_definition.csv",
                            "24_upstream_type_groups.csv",
                            "25_group_membership.csv",
                            "26_group_summary_by_volume.csv")]
        + [str((OUT / "README.md").relative_to(be.PROJECT))],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    floors, glob = palette_floors(t)
    floor_txt = ", ".join(
        f"{GROUPS[g]['label'].removesuffix(' upstream')} {floors[g]:.1f}"
        for g in ORDER)
    record = be.new_record("type_mapper-clock-upstream-groups")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 219 — bilateral upstream in four groups "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Of the top-10 + hub bilateral upstream types, which",
        "feed DN1pA, which feed 5th-LNv + LNd_CRY+_ITP+, which feed",
        "s-CPDN3d1, and which none of the three?",
        "",
        "**Result.** " + "; ".join(
            f"{GROUPS[g]['label']} {int(didx.loc[g].types)} types / "
            f"{int(didx.loc[g].cells_FAFB)}+"
            f"{int(didx.loc[g].cells_MCNS)}+"
            f"{int(didx.loc[g].cells_BANC)} cells (FAFB/MCNS/BANC)"
            for g in ORDER) + ".",
        "",
        "**Method.** Groups over the 14 `15` nodes that carry an FM-shared",
        "edge; the two hub groups are disjoint (asserted); cells from `01`",
        "with the volume's own soma side, gated against `20`.",
        "",
        "**Colour.** One hue per type (`24.type_color`), not one per group:",
        "a group panel holds several types at once, so the hue has to separate",
        "cells inside it. Measured CIE76 floors — within a group " + floor_txt
        + ";",
        f"across all 14 types {glob:.1f}. `220` renders one layer per type and",
        "`221` composites the layer pictures with a per-pixel darker-tube pick,",
        "so every pixel keeps one type's hue (no per-channel blending) and no",
        "colour is assigned by renderer row order.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']};",
        "script `analysis/219_upstream_bilateral_groups.py`. Next: `220`",
        "renders the groups through the skeleton backend, `221` builds the deck.",
    ]) + "\n", encoding="utf-8")
    log(f"[219] record: {record}")
    log("[219] ALL GATES GREEN")


if __name__ == "__main__":
    main()
