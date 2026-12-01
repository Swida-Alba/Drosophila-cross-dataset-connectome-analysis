#!/usr/bin/env python
"""235 — photo -> clock -> MN network, photo and clock transmitters ignored.

Question
    Add the all-excitatory photo -> clock paths to the shared-leg network so
    the page reads photo -> clock -> MN, with BOTH the photoreceptor source
    and the clock neurons' own transmitters ignored. Only the descending
    output is constrained: a DN must be ACh (excitatory) to reach a leg-MN
    class. Non-ACh clocks (s-LNv, LNd_CRY-, APDN3*, DN1*, DN2, s-CPDN3*) are
    therefore included, unlike the strict ACh-clock variant.

Inputs
    data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/
      figures/shared_leg_excitatory_output_network.html   (all-clock core)
    data/clock-paths-32types/photo-to-clock/3pct/
      tables/115_shared_paths.csv
      source_data/{FAFB,MCNS}_paths.csv   (mapped -> native bridge)
    data/processed/clock_network_32types_paths/{photo3pct,ocg3pct}/
      production/{safe}/route_paths_type.csv   (nt_types)

Outputs
    data/clock-paths-32types/clock-to-MN_all-excitatory/photo-clock-MN/
      figures/clock-to-MN_all-excitatory_photo-clock-MN_network.html
      figures/..._preview.png
      tables/16_photo_clock_paths.csv
      tables/17_photo_clock_edges.csv
      tables/18_photo_clock_nodes.csv
      README.md, manifest.json
    records/<date>_type_mapper-clock-to-MN-photo-network/

Rule
    Core: the `195` shared-leg excitatory network (clock -> ACh DN -> leg-MN),
    whose clock->DN edges keep every clock with a typed path to an ACh DN
    (clock and relay transmitters ignored; DN must be ACh). Photo layer: every
    non-clock presynaptic hop AFTER the photo source has FAFB+MCNS consensus
    ACh; the photoreceptor source and clock hops are ignored. The photo shared
    table stores mapped type paths; the lane's source store bridges each
    mapped path to its native path and the production route table supplies
    nt_types. The `195` page's Photo layer is replaced by this all-excitatory
    set; its Clock/DN/MN nodes and Clock->DN / DN->MN edges are kept.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_paths_32types_support as cs32  # noqa: E402

BASE = ROOT / "data" / "clock-paths-32types" / "clock-to-MN_all-excitatory"
# Core = the all-clock excitatory-DN shared-leg network (`195`): every clock
# that has a typed path to an ACh DN is kept, so the clock's own transmitter
# is ignored (only the DN must be ACh). The strict ACh-clock page (`197`)
# would drop the non-ACh clocks, which is what this variant must NOT do.
LEG = (ROOT / "data" / "clock-paths-32types" / "aMe12-masking"
       / "shared-leg-excitatory-network")
SRC_PAGE = LEG / "figures" / "shared_leg_excitatory_output_network.html"
OUT = BASE / "photo-clock-MN"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PHOTO = ROOT / "data" / "clock-paths-32types" / "photo-to-clock" / "3pct"
PROC = ROOT / "data" / "processed" / "clock_network_32types_paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
CLOCK = set(cs32.CLOCK_TYPES)
ACH_COLOR = "#FFA500"   # article ACh colour; all edges unified to it
METRIC_COLORS = cs32.normalized_clock_colors()
PHOTO_COLOR = "#5096e6"   # module-summary source colour (photo nodes)
PHOTO_EDGE_COLOR = ACH_COLOR   # photo->clock edges: ACh colour, dashed
DN_COLOR = "#b43030"      # module-summary target colour (ACh DNs)
MN_COLOR = "rgba(72,157,89,0.8)"   # #489d59 at 80% opacity (merged MNs)
MN_FAMILIES = 5           # 25 leg-MN types collapsed to the 5 leg families
TAG = ""                  # variant suffix (e.g. _adj3pct)
ADJ = 0.01                # clock->DN adjusted-ratio gate
SUPPORT_COLORS = False    # colour DN->MN edges as MCNS+BANC
LAYOUT_FILE = ""          # optional exported network layout to bake
MB_COLOR = "#2CA02C"      # MCNS+BANC support colour
TYPED = ROOT / "data" / "processed" / "clock_ame12_glutI" / "typed_paths_glutI.csv"
# Same clock merge as the module-summary merged page (`238`).
MERGE_LABEL = {"s-CPDN3": "s-CPDN3 (merged)", "DN1p": "DN1pB-E",
               "APDN3": "APDN3 (merged)"}


def merge_clock(t):
    if t.startswith("s-CPDN3") and t != "s-CPDN3d1":
        return MERGE_LABEL["s-CPDN3"]
    if t in {"DN1pB", "DN1pC", "DN1pD", "DN1pE"}:
        return MERGE_LABEL["DN1p"]
    if t.startswith("APDN3"):
        return MERGE_LABEL["APDN3"]
    return t


def log(*a):
    print("[235]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[235] {msg}")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def strict_photo_paths(clock_targets: set[str]) -> pd.DataFrame:
    shared = pd.read_csv(PHOTO / "tables" / "115_shared_paths.csv",
                         dtype={"path": str})
    source, prod = {}, {}
    for lab, safe in SAFES.items():
        d = pd.read_csv(PHOTO / "source_data" / f"{lab}_paths.csv",
                        usecols=["path", "native_path"],
                        dtype={"path": str, "native_path": str})
        d = d.drop_duplicates("path")
        source[lab] = dict(zip(d.path, d.native_path))
        frames = []
        for lane in ("photo3pct", "ocg3pct"):
            p = PROC / lane / "production" / safe / "route_paths_type.csv"
            if not p.is_file():
                fail(f"missing photo production {p}")
            frames.append(pd.read_csv(
                p, usecols=["path", "nt_types"], dtype={"path": str}))
        x = pd.concat(frames, ignore_index=True).drop_duplicates("path")
        prod[lab] = {
            path: json.loads(nts) for path, nts in zip(x.path, x.nt_types)}
    rows = []
    for r in shared.to_dict("records"):
        if r["target"] not in clock_targets:
            continue
        nts = {}
        for lab in ("FAFB", "MCNS"):
            native = source[lab].get(r["path"])
            if native is None or native not in prod[lab]:
                fail(f"{lab} photo path not resolved: {r['path']}")
            nts[lab] = prod[lab][native]
        toks = r["path"].split("->")
        f, m = nts["FAFB"], nts["MCNS"]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"NT/hop length mismatch: {r['path']}")
        # Clock-presynaptic hops are ignored, and the photoreceptor source
        # transmitter is ignored too (the module-input convention). The test
        # covers every non-clock hop AFTER the photo source.
        keep = [i for i in range(len(f))
                if toks[i] not in CLOCK and i != 0]
        cons = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
                for i in keep]
        if all(x == "acetylcholine" for x in cons):
            rows.append({
                "path": r["path"], "source": r["source"],
                "target": r["target"], "hops": len(toks) - 1,
                "min_weight": float(r["mean_min_weight"]),
                "min_ratio_adj": float(r["shared_min_ratio_adj"]),
                "banc_complete_path": bool(r["banc_complete_path"]),
                "all_hops": "ACh after source (photo source ignored)",
            })
    if not rows:
        fail("no all-excitatory photo -> clock paths reach the existing clocks")
    return pd.DataFrame(rows)


def build_clock_dn(adj):
    """Aggregated clock->ACh-DN typed paths at an explicit adjusted-ratio gate."""
    typed = pd.read_csv(TYPED)
    dn = pd.read_csv(LEG / "tables" / "03_excitatory_DN_MN_edges.csv")
    ach = set(dn.source_dn.unique())
    e = typed[typed.target_dn.isin(ach) & (typed.min_ratio_adj >= adj)]
    if e.empty:
        fail(f"no clock->DN typed path at adj >= {adj}")
    out = []
    for (clk, tgt), g in e.groupby(["source_clock", "target_dn"], sort=True):
        h0, h1 = int(g.n_hops.min()), int(g.n_hops.max())
        hops = f"{h0}" if h0 == h1 else f"{h0}\u2013{h1}"
        out.append({"data": {
            "source": clk, "target": tgt,
            "weight": float(len(g)), "original_weight": float(len(g)),
            "is_negative": 0, "nt_type": "", "color": ACH_COLOR,
            "edge_alpha": None, "ratio": 0,
            "ratio_adj": float(g.min_ratio_adj.min()),
            "refilled": None, "probability": 0,
            "tooltip": (f"Weight: {len(g)} typed paths (adj >= {adj*100:g}%)\n"
                        f"Group: Clock->DN ({adj*100:g}% adj)\n"
                        f"{clk} -> {tgt}\n hops: {hops}"),
            "custom_labels": {"paths": len(g), "hops": hops,
                              "adj gate": f">= {adj*100:g}%"},
            "direction": "Clock->DN", "line_style": "solid",
            "scaled_width": math.log1p(float(len(g))),
            "id": f"clk_dn_{clk}_{tgt}",
        }})
    return out


def patch_page(rows: pd.DataFrame, clock_dn=None):
    rows = rows.copy()
    rows["target_m"] = rows["target"].map(merge_clock)
    edges = (rows.groupby(["source", "target_m"], as_index=False)
             .agg(paths=("path", "size"),
                  hops_min=("hops", "min"), hops_max=("hops", "max"),
                  min_weight=("min_weight", "mean"),
                  min_ratio_adj=("min_ratio_adj", "mean"),
                  path_list=("path", lambda x: " | ".join(sorted(x)))))
    edges = edges.rename(columns={"target_m": "target"})
    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)
    html = SRC_PAGE.read_text(encoding="utf-8")
    m = re.search(r"const elements = \{\s*nodes: (\[.*?\]),\s*edges: "
                  r"(\[.*?\])\s*\};", html, re.S)
    if not m:
        fail("elements anchor missing")
    nodes = json.loads(m.group(1))
    old_edges = json.loads(m.group(2))
    # Core = every non-Photo node/edge of the `195` all-clock network. The
    # clock's own transmitter is ignored there (only the DN must be ACh), so
    # non-ACh clocks stay in. Replace only the Photo layer.
    photo_ids = {n["data"]["id"] for n in nodes
                 if n["data"].get("group") == "Photo"}
    clocks = {n["data"]["id"] for n in nodes
              if n["data"].get("group") == "Clock"}
    nodes = [n for n in nodes if n["data"].get("group") != "Photo"]
    old_edges = [e for e in old_edges
                 if e["data"]["source"] not in photo_ids]
    dn_ids = {n["data"]["id"] for n in nodes
              if n["data"].get("group") == "Excitatory_DN"}
    # Optional stricter clock->DN layer: replace the page's aggregated 1 %
    # clock->DN edges by a re-derived set (used by the 3 % variant), and drop
    # DNs that lose every clock edge.
    if clock_dn is not None:
        old_edges = [e for e in old_edges
                     if not (e["data"]["source"] in clocks
                             and e["data"]["target"] in dn_ids)]
        old_edges += clock_dn
        used_dn = {e["data"]["target"] for e in clock_dn}
        nodes = [n for n in nodes
                 if not (n["data"].get("group") == "Excitatory_DN"
                         and n["data"]["id"] not in used_dn)]
        old_edges = [e for e in old_edges
                     if not (e["data"]["source"] in dn_ids
                             and e["data"]["source"] not in used_dn)]
    # Merge clock nodes like the module-summary merged page (`238`):
    # s-CPDN3* (except d1) -> one, DN1pB-E -> one, APDN3* -> one. Re-aggregate
    # the clock->DN edges per (merged clock, DN).
    merged_clocks = {merge_clock(c) for c in clocks}
    nodes = [n for n in nodes if n["data"].get("group") != "Clock"]
    for mc in sorted(merged_clocks):
        members = sorted(c for c in clocks if merge_clock(c) == mc)
        ccolor = METRIC_COLORS.get(members[0],
                                   METRIC_COLORS.get(mc, "#9CA3AF"))
        nodes.append({"data": {
            "id": mc, "label": mc, "node_type": "Clock", "group": "Clock",
            "role": "intermediate", "assigned_group": "Clock",
            "hemisphere": "", "base_name": mc, "color": ccolor,
            "dataset_info": {"Merged clock types": "; ".join(members)}},
            "position": {}, "classes": ""})
    cagg, ckept = {}, []
    for e in old_edges:
        d = e["data"]
        if d["source"] in clocks:
            mc = merge_clock(d["source"])
            a = cagg.setdefault((mc, d["target"]), dict(d))
            a["weight"] = float(a.get("weight", 0)) + float(d.get("weight", 0))
            a["original_weight"] = a["weight"]
            a["source"] = mc
            a["id"] = f"clk_dn_{mc}_{d['target']}"
            a["scaled_width"] = math.log1p(a["weight"])
        else:
            ckept.append(e)
    old_edges = ckept + [{"data": a} for a in cagg.values()]
    clocks = merged_clocks
    # Prune merged clocks that have no photo input OR no MN output path: keep
    # only those that receive a photo path AND reach a leg-MN (clock->DN->MN).
    dn_with_mn = {e["data"]["source"] for e in old_edges
                  if e["data"]["source"] in dn_ids}
    clocks_with_mn = {e["data"]["source"] for e in old_edges
                      if e["data"]["source"] in clocks
                      and e["data"]["target"] in dn_with_mn}
    keep = set(rows.target_m) & clocks_with_mn
    removed_clocks = sorted(clocks - keep)
    drop = clocks - keep
    nodes = [n for n in nodes
             if not (n["data"].get("group") == "Clock"
                     and n["data"]["id"] in drop)]
    old_edges = [e for e in old_edges if e["data"]["source"] not in drop]
    # Photo edges must only point at kept clocks (otherwise they dangle).
    edges = edges[edges["target"].isin(keep)].reset_index(drop=True)
    # Collapse the 25 leg-MN types into the 5 leg families (Coxa/thorax,
    # Femur, Tibia, Tarsus, Unassigned) using the class->family table, and
    # aggregate the DN->MN edges per (DN, family). Unify every edge colour to
    # the article ACh hue.
    mn_ids = {n["data"]["id"] for n in nodes
              if n["data"].get("group") == "Shared_leg_MN"}
    fam_tbl = pd.read_csv(BASE / "tables" / "07_leg_MN_classes.csv")
    member2fam, families = {}, []
    for r in fam_tbl.itertuples(index=False):
        families.append(r.mn_class)
        for mem in str(r.members).split(";"):
            member2fam[mem.strip()] = r.mn_class
    missing = mn_ids - set(member2fam)
    if missing:
        fail(f"MN types without a family: {sorted(missing)}")
    nodes = [n for n in nodes
             if n["data"].get("group") != "Shared_leg_MN"]
    agg, kept = {}, []
    for e in old_edges:
        d = e["data"]
        if d["target"] in mn_ids:
            fam = member2fam[d["target"]]
            a = agg.setdefault((d["source"], fam), dict(d))
            a["weight"] = float(a.get("weight", 0)) + float(d.get("weight", 0))
            a["original_weight"] = a["weight"]
            a["target"] = fam
            a["id"] = f"dn_mn_{d['source']}_{fam}"
            a["scaled_width"] = math.log1p(a["weight"])
            a["tooltip"] = (f"Weight: {int(a['weight'])} connections / paths\n"
                            f"Group: DN->MN family (ACh)\n"
                            f"{d['source']} -> {fam}")
        else:
            kept.append(e)
    old_edges = kept + [{"data": a} for a in agg.values()]
    for e in old_edges:
        e["data"]["color"] = ACH_COLOR
        e["data"]["line_style"] = "solid"
        if SUPPORT_COLORS and e["data"]["source"] in dn_ids:
            e["data"]["color"] = MB_COLOR
    used_fams = {a["target"] for a in agg.values()}
    for fam in families:
        if fam not in used_fams:
            continue
        members = sorted(m for m in mn_ids if member2fam[m] == fam)
        nodes.append({"data": {
            "id": fam, "label": fam, "node_type": "Shared_leg_MN",
            "group": "Shared_leg_MN", "role": "target",
            "assigned_group": "Shared_leg_MN", "hemisphere": "",
            "base_name": fam, "color": MN_COLOR,
            "dataset_info": {"Family": fam,
                             "Merged MN types": str(len(members)),
                             "members": "; ".join(members)}},
            "position": {}, "classes": ""})
    core_nodes, core_edges = len(nodes), len(old_edges)
    for n in nodes:
        g = n["data"].get("group")
        if g == "Excitatory_DN":
            n["data"]["color"] = DN_COLOR
        elif g == "Shared_leg_MN":
            n["data"]["color"] = MN_COLOR
    for src in sorted(rows.source.unique()):
        sub = rows[rows.source == src]
        nodes.append({
            "data": {
                "id": src, "label": src,
                "node_type": "Photo", "group": "Photo",
                "role": "source", "assigned_group": "Photo",
                "hemisphere": "", "base_name": src, "color": PHOTO_COLOR,
                "dataset_info": {
                    "Photo source": src,
                    "All-excitatory paths": f"{len(sub)} to "
                                           f"{sub.target.nunique()} clocks",
                },
            },
            "position": {}, "classes": "",
        })
    new_edges = []
    for i, e in enumerate(edges.itertuples(index=False)):
        hops = (f"{int(e.hops_min)}" if e.hops_min == e.hops_max
                else f"{int(e.hops_min)}\u2013{int(e.hops_max)}")
        tooltip = (
            f"Weight: {int(e.paths)} count (all-excitatory paths)\n"
            f"Group: Photo->clock\n"
            f"paths: {int(e.paths)}\n"
            f"hops: {hops}\n"
            f"conservation: FAFB+MCNS (no BANC complete path)\n"
            f"all hops: ACh after source (photo source ignored)\n"
            f"paths: {e.path_list}")
        new_edges.append({"data": {
            "source": e.source, "target": e.target,
            "weight": float(e.paths),
            "original_weight": float(e.paths),
            "is_negative": 0, "nt_type": "",
            "color": PHOTO_EDGE_COLOR, "edge_alpha": None,
            "ratio": 0, "ratio_adj": None, "refilled": None,
            "probability": 0, "tooltip": tooltip,
            "custom_labels": {
                "paths": int(e.paths), "hops": hops,
                "conservation": "FAFB+MCNS (no BANC complete path)",
                "all hops": "ACh after source (photo source ignored)",
                "path list": e.path_list},
            "direction": "Photo->clock", "line_style": "solid",
            "scaled_width": math.log1p(float(e.paths)),
            "id": f"photo_edge_{i}",
        }})
    elements = "const elements = {\n            nodes: " + \
        json.dumps(nodes, ensure_ascii=False, separators=(",", ":")) + \
        ",\n            edges: " + \
        json.dumps(old_edges + new_edges, ensure_ascii=False,
                   separators=(",", ":")) + "\n};"
    html = html[:m.start()] + elements + html[m.end():]
    # node group legend / selector
    m2 = re.search(r"const extraNodeGroups = (\[.*?\]);", html)
    if not m2:
        fail("extraNodeGroups anchor missing")
    groups = json.loads(m2.group(1))
    if not any(g["name"] == "Photo" for g in groups):
        groups.append({"name": "Photo", "label": "Photo",
                       "color": PHOTO_COLOR})
    for g in groups:
        if g["name"] == "Photo":
            g["color"] = PHOTO_COLOR
        elif g["name"] == "Excitatory_DN":
            g["color"] = DN_COLOR
        elif g["name"] == "Shared_leg_MN":
            g["color"] = MN_COLOR
            g["label"] = "Leg MN families"
    html = html[:m2.start()] + "const extraNodeGroups = " + \
        json.dumps(groups, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m2.end():]
    # edge legend: unified ACh colour; photo layer distinguished by dash.
    m3 = re.search(r"const edgeLegendSpec = (\[.*?\]);", html)
    if not m3:
        fail("edgeLegendSpec anchor missing")
    spec = [
        {"title": "ACh (FAFB+MCNS)",
         "items": [{"label": f"photo -> clock / clock -> DN (ACh, adj >= "
                            f"{ADJ*100:g}%; FAFB+MCNS; solid)",
                    "color": ACH_COLOR, "opacity": 1.0,
                    "line_style": "solid"}]},
    ]
    if SUPPORT_COLORS:
        spec.append({"title": "ACh (MCNS+BANC)",
                     "items": [{"label": "DN -> MN families (ACh; MCNS+BANC; "
                                         "solid)",
                                "color": MB_COLOR, "opacity": 1.0,
                                "line_style": "solid"}]})
    html = html[:m3.start()] + "const edgeLegendSpec = " + \
        json.dumps(spec, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m3.end():]
    html = re.sub(r"<title>[^<]*</title>",
                  "<title>Photo \u2192 clock \u2192 MN "
                  f"(photo + clock transmitters ignored; clock->DN adj >= "
                  f"{ADJ*100:g}%)</title>", html, count=1)
    html = re.sub(r"const LAYOUT_STORAGE_KEY = '[^']*';",
                  "const LAYOUT_STORAGE_KEY = "
                  f"'cytoscape_layout_clock-to-MN-photo#{datetime.now():%Y%m%d%H%M%S}';",
                  html, count=1)
    # Put the photo source left of the clock column, in the saved layout map.
    m4 = re.search(r"const PRESERVED_NODE_POSITIONS = (\{.*?\});", html)
    if not m4:
        fail("preserved-position anchor missing")
    # refined deterministic layout: photo sources left, clocks in two central
    # columns, ACh DNs then MN families on the right.
    clock_nodes = sorted(n["data"]["id"] for n in nodes
                         if n["data"].get("group") == "Clock")
    dn_nodes = sorted(n["data"]["id"] for n in nodes
                      if n["data"].get("group") == "Excitatory_DN")
    positions = {}
    if LAYOUT_FILE:
        raw = json.loads(Path(LAYOUT_FILE).read_text(encoding="utf-8"))
        items = (raw.get("state", {}).get("positions")
                 or [{"id": k, "position": v}
                     for k, v in raw.get("layout", {}).items()])
        present = {n["data"]["id"] for n in nodes}
        positions = {e["id"]: e["position"] for e in items
                     if e["id"] in present}
    else:
        def col(items, x, step):
            for i, it in enumerate(items):
                positions[it] = {"x": x,
                                 "y": (i - (len(items) - 1) / 2) * step}

        col(sorted(set(rows.source)), -900.0, 150.0)
        rows_n = (len(clock_nodes) + 1) // 2
        for i, cm in enumerate(clock_nodes):
            positions[cm] = {"x": -200.0 if i % 2 == 0 else 200.0,
                             "y": (i // 2 - (rows_n - 1) / 2) * 95.0}
        col(dn_nodes, 640.0, 120.0)
        col(list(families), 900.0, 140.0)
    html = html[:m4.start()] + "const PRESERVED_NODE_POSITIONS = " + \
        json.dumps(positions, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m4.end():]
    html = re.sub(r"<strong>\d+</strong> nodes,",
                  f"<strong>{len(nodes)}</strong> nodes,", html, count=1)
    page = FIGURES / (
        f"clock-to-MN_all-excitatory_photo-clock-MN_network{TAG}.html")
    page.write_text(html, encoding="utf-8")
    return (page, nodes, old_edges + new_edges, edges, core_nodes, core_edges,
            removed_clocks)


def render_preview(page: Path) -> Path | None:
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if not chrome.is_file():
        log("Chrome not found; preview skipped")
        return None
    preview = page.with_name(page.stem + "_preview.png")
    user_dir = tempfile.mkdtemp(prefix="chrome-photo-clock-mn-")
    subprocess.run([
        str(chrome), "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--user-data-dir={user_dir}", "--window-size=1800,1250",
        "--virtual-time-budget=20000", f"--screenshot={preview}",
        page.resolve().as_uri()], check=True, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    return preview if preview.is_file() else None


def main():
    global TAG, ADJ, SUPPORT_COLORS, LAYOUT_FILE
    ap = argparse.ArgumentParser()
    ap.add_argument("--adj", type=float, default=0.01,
                    help="clock->DN adjusted-ratio gate (default 1 %%)")
    ap.add_argument("--tag", default="",
                    help="variant suffix for page/tables/README/record")
    ap.add_argument("--support-colors", action="store_true",
                    help="colour DN->MN edges as MCNS+BANC, the rest FAFB+MCNS")
    ap.add_argument("--layout", default="",
                    help="exported vispath network layout JSON to bake")
    args = ap.parse_args()
    TAG = f"_{args.tag}" if args.tag else ""
    ADJ = args.adj
    SUPPORT_COLORS = args.support_colors
    LAYOUT_FILE = args.layout
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    log(f"photo -> clock -> MN (clock->DN adj >= {args.adj*100:g}%) — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    core_nodes_tbl = pd.read_csv(LEG / "tables" / "06_network_nodes.csv")
    clocks = set(core_nodes_tbl.query("layer == 'Clock'").node)
    mn_classes = int((core_nodes_tbl.layer == "Shared leg MN").sum())
    mn_families = pd.read_csv(BASE / "tables" / "07_leg_MN_classes.csv").mn_class.tolist()
    rows = strict_photo_paths(clocks)
    rows = rows.sort_values(["source", "target", "path"])
    clock_dn = build_clock_dn(args.adj) if args.adj > 0.0100001 else None
    rows.to_csv(TABLES / f"16_photo_clock_paths{TAG}.csv", index=False)
    page, nodes, edges, eagg, core_nodes, core_edges, removed_clocks = \
        patch_page(rows, clock_dn)
    eagg.to_csv(TABLES / f"17_photo_clock_edges{TAG}.csv", index=False)
    node_rows = []
    for src in sorted(rows.source.unique()):
        sub = rows[rows.source == src]
        node_rows.append({"node": src, "layer": "Photo input",
                          "paths": len(sub),
                          "targets": ";".join(sorted(sub.target.unique()))})
    pd.DataFrame(node_rows).to_csv(
        TABLES / f"18_photo_clock_nodes{TAG}.csv", index=False)
    preview = render_preview(page)
    log(f"page {page.relative_to(ROOT)}: {len(nodes)} nodes / "
        f"{len(edges)} edges; photo {len(rows)} paths / "
        f"{len(eagg)} edges")
    photo_nodes = rows.source.nunique()
    n_clock = sum(1 for x in nodes if x["data"].get("group") == "Clock")
    photo_sources = sorted(rows.source.unique().tolist())
    photo_targets = sorted(rows.target.unique().tolist())
    source_list = ", ".join(photo_sources)
    readme = f"""# Photo -> clock -> MN network (photo + clock transmitters ignored)

Standalone variant that adds the **all-excitatory photo -> clock** paths ahead
of the shared-leg **clock -> ACh DN -> leg-MN** network (`195`). Both the
photoreceptor source and the **clock neurons' own transmitters are ignored**:
the core keeps every clock with a typed path to an ACh DN (so non-ACh clocks
such as s-LNv, LNd_CRY-, APDN3*, DN1*, DN2 and s-CPDN3* are included), and only
the descending output is constrained (the DN must be ACh).

- **Rule (core):** the `195` shared-leg excitatory network — clock -> ACh DN ->
  leg-MN, with clock and relay transmitters ignored and the DN required ACh.
- **Rule (photo):** every non-clock presynaptic hop after the photo source has
  FAFB+MCNS consensus ACh; the photoreceptor source and clock hops are ignored.
  The photo shared table stores mapped type paths; the lane's source store
  bridges each mapped path to its native path, and the `photo3pct`/`ocg3pct`
  production rows supply `nt_types`.
- **Counts:** **{len(nodes)} nodes / {len(edges)} edges**; the clock->DN->MN
  core is **{core_nodes} nodes / {core_edges} edges** (all clocks); the photo
  addition is **{photo_nodes} nodes / {len(rows)} paths / {len(eagg)}
  source->clock edges**. Sources: **{source_list}**; targets:
  **{", ".join(photo_targets)}**.
- **Pruning:** clock nodes with no photo input or no MN output path are
  removed; only clocks that have both a photo input and a clock->DN->MN path
  are kept. Removed: **{", ".join(removed_clocks) if removed_clocks else "none"}**.
- **Merged clocks:** as in the module-summary merged page (`238`), s-CPDN3*
  (except s-CPDN3d1) merge to one node, DN1pB-E to one, and APDN3* to one;
  photo->clock and clock->DN edges are re-aggregated per merged clock.
- **Merged MNs:** the 25 leg-MN types are collapsed into the **5 leg families**
  (Coxa/thorax, Femur, Tibia, Tarsus, Unassigned) using
  `tables/07_leg_MN_classes.csv`; each ACh DN gets one aggregated edge per
  family (weight = summed connections).
- **Encoding:** every edge is **solid**. Photo->clock and clock->DN use the
  article ACh colour `#FFA500` (FAFB+MCNS); DN->MN family edges use
  `#2CA02C` (MCNS+BANC) when `--support-colors` is on, else the same ACh
  colour. Photo nodes blue, ACh DNs red, MN families green. Hover carries
  paths, hops, conservation and `all hops: ACh after source`.
- **Thresholds:** photo->clock from the photo-to-clock **3 %** shared table
  (adjusted ratio > 3 %, >=3 synapses, top-1000 per pair, exact FAFB+MCNS);
  clock->DN from the aMe12 typed multihop lane (adjusted ratio >= {ADJ*100:g} %,
  >=3 synapses, top-100 per pair); DN->MN and the families are annotation
  joins, no ratio gate.
- **Caveats:** photoreceptor and clock transmitters are deliberately ignored.
  Photo paths can pass clock relays; the edge endpoint is the target clock and
  the full typed path is in the tables/hover. BANC has no complete photo path
  for these paths.

Tables: `tables/16_photo_clock_paths.csv` ({len(rows)} paths),
`tables/17_photo_clock_edges.csv` ({len(eagg)} aggregated edges),
`tables/18_photo_clock_nodes.csv` ({photo_nodes} sources). Page:
`figures/clock-to-MN_all-excitatory_photo-clock-MN_network.html`.
"""
    (OUT / f"README{TAG}.md").write_text(readme, encoding="utf-8")
    files = {}
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[str(p.relative_to(OUT))] = {
                "bytes": p.stat().st_size, "sha256": sha256(p)}
    prov = be.provenance()
    manifest = {
        "script": "analysis/235_clock_to_MN_photo_network.py",
        "operation": "photo -> clock -> MN network (photo + clock transmitters ignored)",
        "source_page": str(SRC_PAGE.relative_to(ROOT)),
        "source_photo_table": str((PHOTO / "tables" / "115_shared_paths.csv").relative_to(ROOT)),
        "counts": {
            "nodes": len(nodes), "edges": len(edges),
            "core_nodes": core_nodes, "core_edges": core_edges,
            "removed_clocks": removed_clocks,
            "merged_MN_classes": mn_classes, "MN_families": mn_families,
            "edge_color": ACH_COLOR,
            "photo_nodes": photo_nodes, "photo_paths": len(rows),
            "photo_edges": len(eagg),
            "photo_sources": photo_sources,
            "photo_targets": photo_targets,
        },
        "rule": ("core = 195 all-clock excitatory-DN shared-leg network (clock + relay "
                 "transmitters ignored, DN ACh); photo layer = all-excitatory over "
                 "non-clock hops after the photo source (source + clock ignored); "
                 "mapped->native bridge"),
        "layout_file": ({"path": LAYOUT_FILE, "sha256": sha256(Path(LAYOUT_FILE))}
                        if LAYOUT_FILE else None),
        "provenance": prov,
        "page": str(page.relative_to(ROOT)),
        "preview": (str(preview.relative_to(ROOT)) if preview else None),
        "files": files,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    record = be.new_record(
        f"type_mapper-clock-to-MN-photo-network{TAG}")
    be.write_provenance(record)
    rec = [
        "# 235 — photo -> clock -> MN (photo + clock transmitters ignored)",
        "",
        "**Question.** Add the all-excitatory photo -> clock paths to the "
        "shared-leg clock -> ACh DN -> leg-MN network, with BOTH the "
        "photoreceptor source and the clock neurons' own transmitters ignored "
        "(non-ACh clocks included).",
        "",
        "**Method.** Core = the `195` all-clock excitatory-DN shared-leg page "
        "(its Clock/DN nodes and Clock->DN edges kept; its Photo layer "
        "replaced). The 25 leg-MN types are merged into the 5 leg families "
        "(Coxa/thorax, Femur, Tibia, Tarsus, Unassigned) with one aggregated "
        "DN->family edge per ACh DN, and all edges are recoloured "
        "to the article ACh hue `#FFA500` (photo->clock dashed, the rest "
        "solid). Photo layer = the photo-to-clock 3 % shared paths "
        "filtered to ALL clock nodes, keeping paths whose every non-clock "
        "presynaptic hop AFTER the photo source is consensus ACh. The shared "
        "table stores mapped paths; `source_data/<lab>_paths.csv` bridges "
        "mapped -> native and the photo3pct/ocg3pct production rows supply "
        "`nt_types`. Page elements and the preserved layout map are patched; "
        "the `195` source page is untouched.",
        "",
        f"**Counts.** {len(nodes)} nodes / {len(edges)} edges; core "
        f"{core_nodes}/{core_edges} ({n_clock} merged clocks + 4 ACh DNs + "
        f"5 MN families); "
        f"photo **{photo_nodes} "
        f"sources / {len(rows)} paths / {len(eagg)} edges** ({source_list} to "
        f"{', '.join(photo_targets)}). Clocks with no photo input or no MN "
        f"output path removed: {', '.join(removed_clocks) or 'none'}. Preview: "
        f"`{preview.relative_to(ROOT) if preview else 'not rendered'}`.",
        "",
        "**Caveats.** Photoreceptor and clock transmitters are ignored, so "
        "R1-6/R7/R8/OCG02c/HBeyelet contribute and non-ACh clocks appear. "
        "Photo paths may pass clock relays; the endpoint is the target clock.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"record {record.relative_to(ROOT)}")
    return page


if __name__ == "__main__":
    main()
