#!/usr/bin/env python
"""09 — ingest the type-mapper BRIDGE FLOW NETWORK run into this repo.

Question it serves: how does the cross-dataset type mapper's bridge vocabulary connect
the datasets — as the interactive flow-network view the visualization tab rendered from a
hand-assembled edge list plus a saved node layout. The view is an article-facing figure, so
AGENTS.md §3 requires the inputs that produced it to be versioned beside it: this run is
not regenerable from DROCAT, because the edge list and the layout are curated inputs.

Inputs (read-only, outside this repo by default):
    <DROCAT_data>/plot-network_type-mapper-bridges_<stamp>/   the run folder:
        plot-network_<stem>_<stamp>_network.html   the flow network  (the deliverable)
        plot-network_<stem>_<stamp>_Sankey.html    the Sankey view   (4.9 MB, sibling)
        plot-network_<stem>_<stamp>_heatmap.html   the connection matrix
        plot-network_<stem>_<stamp>_data.xlsx      the tabular input as parsed
        _UserGuide_please_read_me.html             what the tab recorded about the run
    ~/Downloads/type_mapper_bridges-edgelist.csv   44 edges / 14 nodes, weight 1
    ~/Downloads/type_mapper_bridges-layout-*.json  vispath network-state v2.0 (positions,
        colors, groups) — the 14 keys must equal the edge list's node set, or the layout
        belongs to a different graph and this script refuses.

Outputs (AGENTS.md §2, §3, §5):
    figures/type_mapper-flow_network-<stamp>.html                     tracked, the view
    data/type_mapping/bridges/type_mapper-flow_network-<stamp>/   ignored; siblings + guide
    user_data/type_mapper_bridges_edgelist.csv                        tracked input
    user_data/type_mapper_bridges_layout.json                         tracked input
    records/<date>_type_mapper-flow_network-<stamp>/{record.md, run_manifest.json, provenance.json}

Rules enforced here: refuse when the layout's node set != the edge list's; copy by
`shutil.copy2` then re-hash (SHA-256) every file against its source; never overwrite a
file whose bytes differ (that would break §3's append-only raw rule).

One interaction to know before blaming the gate: this machine normalizes CRLF on commit, so
the edge list's stored blob is LF while the Downloads copy is CRLF. A fresh checkout
therefore restores LF, and the next run will report that file as "DIFFERENT bytes" — the
gate working, not a bug. Delete the local copy and re-run to re-ingest it byte-for-byte, or
keep the external source stable. (CSV writers here use `lineterminator="\n"` for exactly
this reason.)

Usage:  python analysis/09_bridge_flow_network.py [--stamp 20260928_113705]
        [--run-dir <path>] [--edgelist <path>] [--layout <path>]
        [--layout-dest user_data|figures] [--dry-run]

Two source shapes, one ingest path (the invariant is the same: an exported view plus the
curated state that makes it reprovable — copy, re-hash, refuse a differing overwrite, gate
the layout against the graph, and record both):

  A. Net-Viz run folder (`--kind flow_network`, default). Needs the run folder AND the
     edge list; the gate compares the edge list's node set with the layout's.
  B. A type-mapping **panel** export (`--network-html <path> --kind mapping_graph`): the
     composed `mapping_graph_<stamp>.html` (AGENTS.md §2) that the user renamed on download.
     No run folder and no edge list; the stamp comes from the file's own mtime, and the gate
     compares the node ids embedded in the HTML (`html_node_ids`) with the layout's.
     `--layout-dest figures` files the layout beside the view as
     `<stem>-<stamp>-layout-bak.json` — the pair a reader of the figure opens — instead of
     as a `user_data/` curated input.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E404

#: The run folder this ingest was first written against; `--stamp` overrides it.
DEFAULT_STAMP = "20260928_113705"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def nodes_of(edgelist: Path) -> set[str]:
    rows = list(csv.DictReader(open(edgelist, newline="", encoding="utf-8")))
    if not rows:
        raise SystemExit(f"[09] {edgelist} holds no edges")
    return {r["source"] for r in rows} | {r["target"] for r in rows}


def copy(src: Path, dest: Path, written: dict) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.read_bytes() != src.read_bytes():
        raise SystemExit(f"[09] {dest} already exists with DIFFERENT bytes — §3 forbids "
                         "overwriting a raw file; pick a new --stamp instead")
    if not dest.is_file():
        shutil.copy2(src, dest)
    if sha256(src) != sha256(dest):
        raise SystemExit(f"[09] {dest} does not match its source after copy")
    written[str(dest.relative_to(be.PROJECT))] = {
        "source": str(src), "bytes": dest.stat().st_size, "sha256": sha256(dest)}
    print(f"[09] {dest.relative_to(be.PROJECT)}  {dest.stat().st_size/1e6:.2f} MB  "
          f"sha256 {sha256(dest)[:12]}")


def html_node_ids(html_path: Path) -> set[str]:
    """The graph's node ids as cytoscape writes them: `{"data": {"id": "<n>|<dataset>|<type>"`.

    Used as the layout gate when the source is a type-mapping **panel** export (a composed
    `mapping_graph_<stamp>.html`, AGENTS.md §2) instead of a Net-Viz run folder, where there
    is no edge-list file to compare against.
    """
    return set(re.findall(r'\{\s*"data":\s*\{\s*"id":\s*"([^"]+)"',
                          html_path.read_text(encoding="utf-8", errors="replace")))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=DEFAULT_STAMP)
    ap.add_argument("--run-dir", default="",
                    help="the plot-network_ run folder (default: under output_root())")
    ap.add_argument("--network-html", default="",
                    help="ingest a single exported view instead of a run folder (a panel "
                         "mapping_graph_ export); takes <stamp> from the file's own mtime")
    ap.add_argument("--kind", default="flow_network",
                    help="the view's producer-side kind, used in the filename: "
                         "flow_network (Net-Viz) or mapping_graph (type-mapping panel)")
    ap.add_argument("--edgelist", default="~/Downloads/type_mapper_bridges-edgelist.csv")
    ap.add_argument("--layout", default="~/Downloads/type_mapper_bridges-layout-3.json")
    ap.add_argument("--layout-dest", default="user_data", choices=("user_data", "figures"),
                    help="where the saved layout is filed: user_data (the tracked curated "
                         "input, default) or figures, beside the view as "
                         "<stem>-<stamp>-layout-bak.json — the shape a reader of the figure "
                         "opens, which is where the viewer itself wrote the 09-28 arrangement")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.network_html:
        src_html = Path(args.network_html).expanduser()
        if not src_html.is_file():
            raise SystemExit(f"[09] no exported view at {src_html}")
        stamp = args.stamp if args.stamp != DEFAULT_STAMP else (
            __import__("datetime").datetime.fromtimestamp(src_html.stat().st_mtime)
            .strftime("%Y%m%d_%H%M%S"))
        outs = {"network": src_html}
        run = src_html.parent
    else:
        stamp = args.stamp
        run = Path(args.run_dir) if args.run_dir else (
            be.output_root() / f"plot-network_type-mapper-bridges_{stamp}")
        if not run.is_dir():
            raise SystemExit(f"[09] no run folder at {run}")
        # The DROCAT-side files carry the tab's own stem, so find them by suffix, not by name.
        outs = {}
        for kind, suffix in (("network", "_network.html"), ("sankey", "_Sankey.html"),
                             ("heatmap", "_heatmap.html"), ("xlsx", "_data.xlsx"),
                             ("guide", "_UserGuide_please_read_me.html")):
            hits = sorted(run.glob(f"*{suffix}")) if kind != "guide" else sorted(run.glob(suffix))
            if not hits:
                raise SystemExit(f"[09] {run} holds no {suffix} — wrong run folder?")
            outs[kind] = hits[0]

    el = Path(args.edgelist).expanduser()
    ly = Path(args.layout).expanduser()
    if not ly.is_file():
        raise SystemExit(f"[09] missing layout {ly}")
    if not args.network_html and not el.is_file():
        raise SystemExit(f"[09] missing input {el}")


    stem = f"{be.PRODUCER}-{args.kind}"
    lkeys = set(json.loads(ly.read_text(encoding="utf-8"))["layout"])
    if args.network_html:
        nodes = html_node_ids(outs["network"])
        edges = None
    else:
        nodes = nodes_of(el)
        edges = sum(1 for _ in csv.DictReader(open(el, newline="", encoding="utf-8")))
    if nodes != lkeys:
        raise SystemExit(f"[09] layout is not this graph: only-in-view "
                         f"{sorted(nodes - lkeys)[:6]} only-in-layout {sorted(lkeys - nodes)[:6]}"
                         f" (view {len(nodes)} nodes, layout {len(lkeys)})")
    embedded = {k: len(re.findall(r"flywireType", v.read_text(encoding='utf-8',
                                                          errors='replace')))
                for k, v in outs.items() if v.suffix == ".html"}
    print(f"[09] kind={args.kind} stamp={stamp} nodes={len(nodes)} edges={edges} "
          f"layout matches=1  bridge-node mentions per html={embedded}")

    fig = be.PROJECT / "figures" / f"{stem}-{stamp}.html"
    raw = be.TYPE_MAPPING / "bridges" / f"{stem}-{stamp}"
    ud_ed = be.PROJECT / "user_data" / "type_mapper_bridges_edgelist.csv"
    ly_name = (f"type_mapper_{args.kind}_{stamp}_layout.json" if args.network_html
               else "type_mapper_bridges_layout.json")
    ly_out = (fig.parent / f"{stem}-{stamp}-layout-bak.json" if args.layout_dest == "figures"
              else be.PROJECT / "user_data" / ly_name)
    record = be.new_record(f"{be.PRODUCER}-{args.kind}-{stamp}")

    if args.dry_run:
        for k, v in outs.items():
            dest = fig if k == "network" else raw / f"{stem}-{stamp}_{k}{v.suffix}"
            print(f"[09] would copy {v.name} -> {dest}")
        print(f"[09] would copy {ly.name} -> {ly_out}"
              + ("" if args.network_html else f", {el.name} -> {ud_ed}"))
        print(f"[09] record -> {record.relative_to(be.PROJECT)}")
        return 0

    written: dict = {}
    copy(outs["network"], fig, written)
    for kind in (() if args.network_html else ("sankey", "heatmap", "xlsx", "guide")):
        # One suffix for three HTML views, so the KIND has to be in the name — keying on
        # `.suffix` alone would land network, Sankey, heatmap and the guide on one path.
        copy(outs[kind], raw / f"{stem}-{stamp}_{kind}{outs[kind].suffix}", written)
    if not args.network_html:
        copy(el, ud_ed, written)
    copy(ly, ly_out, written)

    manifest = {
        "script": "analysis/09_bridge_flow_network.py",
        "kind": args.kind,
        "stamp": stamp,
        "layout_dest": args.layout_dest,
        "run_folder": str(run),
        "run_stem": outs["network"].name[: -len("_network.html")]
        if outs["network"].name.endswith("_network.html") else outs["network"].name,
        "graph": {"edges": edges, "nodes": sorted(nodes), "node_count": len(nodes),
                  "datasets": sorted({i.split("|")[1] for i in nodes if "|" in i}),
                  "layout_node_count": len(lkeys)},
        "inputs": {"edgelist": None if args.network_html else
                   {"path": str(el), "sha256": sha256(el)},
                   "layout": {"path": str(ly), "sha256": sha256(ly),
                              "version": json.loads(ly.read_text(encoding="utf-8"))["version"]}},
        "files": written,
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    total = sum(v["bytes"] for v in written.values())
    print(f"[09] {len(written)} files {total/1e6:.2f} MB, all re-hashed against source")
    print(f"[09] view -> {fig.relative_to(be.PROJECT)}")
    if not args.network_html:
        print(f"[09] siblings -> {raw.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[09] layout -> {ly_out.relative_to(be.PROJECT)} (tracked)   "
          f"record -> {record.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
