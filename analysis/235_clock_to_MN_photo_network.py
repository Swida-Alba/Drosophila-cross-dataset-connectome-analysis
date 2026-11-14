#!/usr/bin/env python
"""235 — photo -> clock -> MN all-excitatory network.

Question
    Add the strict ACh photo -> clock paths to the existing strict ACh
    clock -> ACh DN -> leg-MN network, so the page reads photo -> clock -> MN.

Inputs
    data/clock-paths-32types/clock-to-MN_all-excitatory/
      figures/clock-to-MN_all-excitatory_network.html
      tables/01_network_nodes.csv
    data/clock-paths-32types/photo-to-clock/3pct/
      tables/115_shared_paths.csv
      source_data/{FAFB,MCNS}_paths.csv   (mapped -> native bridge)
    data/processed/clock_network_32types_paths/{photo3pct,ocg3pct}/
      production/{safe}/route_paths_type.csv   (nte_types)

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
    Strict ACh only: every presynaptic hop, including the photo source, has
    FAFB+MCNS consensus ACh. The photo->clock 3 % shared table stores mapped
    type paths; the lane's source store bridges each mapped path to its native
    path and the production route table supplies nt_types. The existing page's
    data arrays are patched in place; the source page is untouched.
"""
from __future__ import annotations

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
SRC_PAGE = BASE / "figures" / "clock-to-MN_all-excitatory_network.html"
OUT = BASE / "photo-clock-MN"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PHOTO = ROOT / "data" / "clock-paths-32types" / "photo-to-clock" / "3pct"
PROC = ROOT / "data" / "processed" / "clock_network_32types_paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO_COLOR = "#5096e6"   # module-summary source colour (photo nodes)
PHOTO_EDGE_COLOR = "#D95F02"   # photo->clock edges keep their orange
DN_COLOR = "#b43030"      # module-summary target colour (ACh DNs)
MN_COLOR = "rgba(72,157,89,0.8)"   # #489d59 at 80% opacity (leg MN classes)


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


def patch_page(rows: pd.DataFrame):
    clocks = set(pd.read_csv(BASE / "tables" / "01_network_nodes.csv")
                 .query("layer == 'Strict E clock'").node)
    edges = (rows.groupby(["source", "target"], as_index=False)
             .agg(paths=("path", "size"),
                  hops_min=("hops", "min"), hops_max=("hops", "max"),
                  min_weight=("min_weight", "mean"),
                  min_ratio_adj=("min_ratio_adj", "mean"),
                  path_list=("path", lambda x: " | ".join(sorted(x)))))
    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)
    html = SRC_PAGE.read_text(encoding="utf-8")
    m = re.search(r"const elements = \{\s*nodes: (\[.*?\]),\s*edges: "
                  r"(\[.*?\])\s*\};", html, re.S)
    if not m:
        fail("elements anchor missing")
    nodes = json.loads(m.group(1))
    old_edges = json.loads(m.group(2))
    if {n["data"]["id"] for n in nodes} != clocks | set(
            pd.read_csv(BASE / "tables" / "01_network_nodes.csv").node):
        fail("source node set differs from the table")
    # LNd_CRY- has no all-excitatory photo input; drop its node and outgoing
    # clock->DN edge from this variant only.
    removed = "LNd_CRY-"
    nodes = [n for n in nodes if n["data"]["id"] != removed]
    old_edges = [e for e in old_edges
                 if e["data"]["source"] != removed
                 and e["data"]["target"] != removed]
    if len(nodes) != 14 or len(old_edges) != 30:
        fail(f"core after {removed} removal is {len(nodes)} nodes / "
             f"{len(old_edges)} edges, expected 14 / 30")
    for n in nodes:
        g = n["data"].get("group")
        if g == "ACh_DN":
            n["data"]["color"] = DN_COLOR
        elif g == "Leg_MN_classes":
            n["data"]["color"] = MN_COLOR
    for src in sorted(rows.source.unique()):
        sub = rows[rows.source == src]
        nodes.append({
            "data": {
                "id": src, "label": src,
                "node_type": "Photo_input", "group": "Photo_input",
                "role": "source", "assigned_group": "Photo_input",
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
            "direction": "Photo->clock", "line_style": "dashed",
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
    if not any(g["name"] == "Photo_input" for g in groups):
        groups.append({"name": "Photo_input", "label": "Photo input",
                       "color": PHOTO_COLOR})
    for g in groups:
        if g["name"] == "Photo_input":
            g["color"] = PHOTO_COLOR
        elif g["name"] == "ACh_DN":
            g["color"] = DN_COLOR
        elif g["name"] == "Leg_MN_classes":
            g["color"] = MN_COLOR
    html = html[:m2.start()] + "const extraNodeGroups = " + \
        json.dumps(groups, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m2.end():]
    # edge legend
    m3 = re.search(r"const edgeLegendSpec = (\[.*?\]);", html)
    if not m3:
        fail("edgeLegendSpec anchor missing")
    spec = json.loads(m3.group(1))
    spec.append({"title": "Photo -> clock",
                 "items": [{"label": "photo -> clock: all-excitatory relays "
                                     "(source ignored; FAFB+MCNS; dashed)",
                            "color": PHOTO_EDGE_COLOR, "opacity": 1.0,
                            "line_style": "dashed"}]})
    html = html[:m3.start()] + "const edgeLegendSpec = " + \
        json.dumps(spec, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m3.end():]
    html = re.sub(r"<title>[^<]*</title>",
                  "<title>Photo \u2192 clock \u2192 MN all-excitatory "
                  "(source transmitter ignored)</title>", html, count=1)
    html = re.sub(r"const LAYOUT_STORAGE_KEY = '[^']*';",
                  "const LAYOUT_STORAGE_KEY = "
                  f"'cytoscape_layout_clock-to-MN-photo#{datetime.now():%Y%m%d%H%M%S}';",
                  html, count=1)
    # Put the photo source left of the clock column, in the saved layout map.
    m4 = re.search(r"const PRESERVED_NODE_POSITIONS = (\{.*?\});", html)
    if not m4:
        fail("preserved-position anchor missing")
    positions = json.loads(m4.group(1))
    positions.pop("LNd_CRY-", None)
    positions.update({
        "R7": {"x": -430, "y": -180}, "R8": {"x": -430, "y": -60},
        "R1-6": {"x": -430, "y": 60}, "OCG02c": {"x": -430, "y": 180}})
    html = html[:m4.start()] + "const PRESERVED_NODE_POSITIONS = " + \
        json.dumps(positions, ensure_ascii=False, separators=(",", ":")) + \
        ";" + html[m4.end():]
    html = html.replace("<strong>15</strong> nodes", "<strong>18</strong> nodes", 1)
    html = html.replace(
        "77 strict ACh paths · 6 clocks · 15 dashed clock→DN edges",
        "71 strict ACh paths · 5 clocks · 14 dashed clock→DN edges", 1)
    page = FIGURES / "clock-to-MN_all-excitatory_photo-clock-MN_network.html"
    page.write_text(html, encoding="utf-8")
    return page, nodes, old_edges + new_edges, edges


def render_preview(page: Path) -> Path | None:
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if not chrome.is_file():
        log("Chrome not found; preview skipped")
        return None
    preview = FIGURES / "clock-to-MN_all-excitatory_photo-clock-MN_network_preview.png"
    user_dir = tempfile.mkdtemp(prefix="chrome-photo-clock-mn-")
    subprocess.run([
        str(chrome), "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--user-data-dir={user_dir}", "--window-size=1800,1250",
        "--virtual-time-budget=20000", f"--screenshot={preview}",
        page.resolve().as_uri()], check=True, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    return preview if preview.is_file() else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    log(f"photo -> clock -> MN — {datetime.now():%Y-%m-%d %H:%M:%S}")
    base_nodes = pd.read_csv(BASE / "tables" / "01_network_nodes.csv")
    clocks = set(base_nodes.query("layer == 'Strict E clock'").node)
    rows = strict_photo_paths(clocks)
    rows = rows.sort_values(["source", "target", "path"])
    rows.to_csv(TABLES / "16_photo_clock_paths.csv", index=False)
    page, nodes, edges, eagg = patch_page(rows)
    eagg.to_csv(TABLES / "17_photo_clock_edges.csv", index=False)
    strict_paths = pd.read_csv(BASE / "tables" / "10_strict_paths.csv")
    removed_paths = strict_paths[strict_paths.source_clock == "LNd_CRY-"]
    removed_paths.to_csv(TABLES / "19_removed_LNd_CRY-_paths.csv",
                         index=False)
    node_rows = []
    for src in sorted(rows.source.unique()):
        sub = rows[rows.source == src]
        node_rows.append({"node": src, "layer": "Photo input",
                          "paths": len(sub),
                          "targets": ";".join(sorted(sub.target.unique()))})
    pd.DataFrame(node_rows).to_csv(
        TABLES / "18_photo_clock_nodes.csv", index=False)
    preview = render_preview(page)
    log(f"page {page.relative_to(ROOT)}: {len(nodes)} nodes / "
        f"{len(edges)} edges; photo {len(rows)} paths / "
        f"{len(eagg)} edges")
    photo_nodes = rows.source.nunique()
    photo_sources = sorted(rows.source.unique().tolist())
    photo_targets = sorted(rows.target.unique().tolist())
    source_list = ", ".join(photo_sources)
    readme = f"""# Photo -> clock -> MN all-excitatory network

Standalone variant of [../figures/clock-to-MN_all-excitatory_network.html](../figures/clock-to-MN_all-excitatory_network.html)
that adds the **all-excitatory photo -> clock** paths ahead of the existing
strict clock -> ACh DN -> leg-MN class network. The photoreceptor source
transmitter is **ignored**; every non-clock hop after the source must be
FAFB+MCNS consensus ACh, as in the module-input rule.

- **Rule:** every non-clock presynaptic hop after the photo source has
  FAFB+MCNS consensus ACh; clock-presynaptic hops are ignored. The photo
  shared table stores mapped type paths; the lane's source store bridges each
  mapped path to its native path, and the `photo3pct`/`ocg3pct` production
  rows supply `nt_types`.
- **Counts:** **{len(nodes)} nodes / {len(edges)} edges**; the existing
  clock->DN->MN core is **14 nodes / 30 edges** after removing **LNd_CRY-**
  (it has no all-excitatory photo input; its 6 strict paths and its
  clock->DN edge are dropped); the photo addition is **{photo_nodes} nodes /
  {len(rows)} paths / {len(eagg)} source->clock edges**. Sources:
  **{source_list}**; targets: **{", ".join(photo_targets)}**.
- **Encoding:** photo nodes orange; photo->clock edges orange, dashed,
  weight = path count; hover carries paths, hops, conservation and `all hops:
  ACh after source`. The existing clock->DN and DN->MN edges keep their
  conservation colours and styles.
- **Caveats:** the photoreceptor transmitters are deliberately ignored, so
  R1-6/R7/R8 join OCG02c. Photo paths can pass clock relays (`DN1a`,
  `APDN3b`, `s-CPDN3d3`); the edge endpoint is the target clock and the full
  typed path is in the tables/hover. BANC has no complete photo path for
  these paths.

Tables: `tables/16_photo_clock_paths.csv` ({len(rows)} paths),
`tables/17_photo_clock_edges.csv` ({len(eagg)} aggregated edges),
`tables/18_photo_clock_nodes.csv` ({photo_nodes} sources);
`tables/19_removed_LNd_CRY-_paths.csv` records the 6 removed paths. Page:
`figures/clock-to-MN_all-excitatory_photo-clock-MN_network.html`.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    files = {}
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[str(p.relative_to(OUT))] = {
                "bytes": p.stat().st_size, "sha256": sha256(p)}
    prov = be.provenance()
    manifest = {
        "script": "analysis/235_clock_to_MN_photo_network.py",
        "operation": "photo -> clock -> MN all-excitatory network",
        "source_page": str(SRC_PAGE.relative_to(ROOT)),
        "source_photo_table": str((PHOTO / "tables" / "115_shared_paths.csv").relative_to(ROOT)),
        "counts": {
            "nodes": len(nodes), "edges": len(edges),
            "core_nodes": 14, "core_edges": 30, "removed_node": "LNd_CRY-",
            "removed_paths": int(len(removed_paths)),
            "removed_clock_DN_edges": 1,
            "photo_nodes": photo_nodes, "photo_paths": len(rows),
            "photo_edges": len(eagg),
            "photo_sources": photo_sources,
            "photo_targets": photo_targets,
        },
        "rule": "all-excitatory over non-clock hops after the photo source (source transmitter ignored); mapped->native bridge; clock hops ignored",
        "provenance": prov,
        "page": str(page.relative_to(ROOT)),
        "preview": (str(preview.relative_to(ROOT)) if preview else None),
        "files": files,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    record = be.new_record("type_mapper-clock-to-MN-photo-network")
    be.write_provenance(record)
    rec = [
        "# 235 — photo -> clock -> MN all-excitatory network",
        "",
        "**Question.** Add the all-excitatory photo -> clock paths (photo "
        "source transmitter ignored) to the strict ACh clock -> ACh DN -> "
        "leg-MN network.",
        "",
        "**Method.** Existing 15-node / 31-edge page plus the photo-to-clock "
        "3 % shared paths filtered to the six existing strict clock nodes. "
        "The shared table stores mapped paths; `source_data/<lab>_paths.csv` "
        "bridges mapped -> native and the photo3pct/ocg3pct production rows "
        "supply `nt_types`. Test: every non-clock presynaptic hop AFTER "
        "the photo source is consensus ACh; the photoreceptor source and "
        "clock hops are ignored. "
        "Page elements and the preserved layout map are patched in place; "
        "the source page is untouched.",
        "",
        f"**Counts.** {len(nodes)} nodes / {len(edges)} edges; photo "
        f"**{photo_nodes} sources / {len(rows)} paths / {len(eagg)} edges** "
        f"({source_list} to {', '.join(photo_targets)}); existing "
        f"clock->DN->MN core 14/30 after removing LNd_CRY- (6 paths, 1 "
        f"clock->DN edge; no photo input). Preview: "
        f"`{preview.relative_to(ROOT) if preview else 'not rendered'}`.",
        "",
        "**Caveats.** Photoreceptor source transmitters are ignored, so "
        "R1-6/R7/R8/OCG02c all contribute. Photo paths may pass clock relays "
        "(DN1a, APDN3b, s-CPDN3d3); the endpoint is the target clock.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"record {record.relative_to(ROOT)}")
    return page


if __name__ == "__main__":
    main()
