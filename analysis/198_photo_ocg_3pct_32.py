#!/usr/bin/env python
"""198 — merge photo and OCG paths into the photo-to-clock 3 % lane.

The two 3 % productions use disjoint source labels and the same target set,
threshold, scope rule and per-pair top-1000 budget. The combined accepted
path set is therefore the exact union of the two stored path sets; no
pathfinding is rerun. Photo BANC paths keep their parent (R1-6/HBeyelet)
prefix; OCG BANC paths stay on their native OCG labels.
"""
import importlib.util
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
    "m115", Path(__file__).with_name("115_photo_3pct_production.py"))
m115 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m115)
m101, m113 = m115.m101, m115.m113

PHOTO_ROOT = cs32.PROCESSED_RUNS / "photo3pct"
OCG_ROOT = cs32.PROCESSED_RUNS / "ocg3pct"
COMBINED_ROOT = cs32.PROCESSED_RUNS / "photo_ocg3pct"
LANE = cs32.CLOCK_PATHS / "photo-to-clock" / "3pct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
SRC = LANE / "source_data"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0", "BANC": "banc_v888"}
OCG = ["OCG01a", "OCG01b", "OCG01c", "OCG01d", "OCG01e", "OCG01f",
       "OCG02a", "OCG02b", "OCG02c", "OCG08"]
PHOTO = set(m113.PHOTO_SOURCES)


def log(*a):
    print(*a, flush=True)


def load_lane(prod, mapper):
    m101.PROD = prod
    raw = {lab: m101.load_photo(lab, mapper) for lab in LABELS}
    first = m101.first_edges(raw)
    combined = dict(raw)
    combined["BANC"] = m101.combine_banc(raw["BANC"], first)
    return raw, combined


def merge_frames(frames):
    out = pd.concat(frames, ignore_index=True)
    return (out.sort_values(["path", "min_ratio_adj", "min_weight",
                             "native_path"],
                            ascending=[True, False, False, True])
            .drop_duplicates("path").reset_index(drop=True))


def configure():
    m115.ROOT = COMBINED_ROOT
    m115.PROD = COMBINED_ROOT / "production"
    m115.LANE = LANE
    m115.TABLES = TABLES
    m115.FIGS = FIGS
    m115.SRC = SRC
    m115.cs = cs32
    m115.SLUG = "photo-to-clock"
    m115.FORCE_ROLES = True
    m115.PHOTO = PHOTO | set(OCG)
    m115.m113.MAPPING = (PHOTO_ROOT / "mappings"
                         / "clock_32types_photo3pct_flywire_FAFB_v783.json")
    m115.CLOCK = set(cs32.CLOCK_TYPES)
    colors = cs32.normalized_clock_colors()
    m115.m86.clock_color_map = lambda: colors
    m115.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m115.m86.set_alpha_rules(0.03)
    m115.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m115.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    for d in (TABLES, FIGS, SRC, TABLES / "5pct"):
        d.mkdir(parents=True, exist_ok=True)


def main():
    configure()
    m86 = m115.m86
    m86.apply_nt_palette()
    log(f"[198] photo+OCG 3 % merge — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
    snap = m115.m89.get_mapper_snapshot()
    if not snap.loaded:
        cs32.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper = snap.mapper
    photo_raw, photo_combined = load_lane(PHOTO_ROOT / "production", mapper)
    ocg_raw, ocg_combined = load_lane(OCG_ROOT / "production", mapper)
    raw = {lab: merge_frames([photo_raw[lab], ocg_raw[lab]]) for lab in LABELS}
    combined = {lab: merge_frames([photo_combined[lab], ocg_combined[lab]])
                for lab in LABELS}
    raw_counts = {lab: (len(pd.read_csv(
        PHOTO_ROOT / "production" / SAFES[lab] / "route_paths_type.csv"))
        + len(pd.read_csv(
            OCG_ROOT / "production" / SAFES[lab] / "route_paths_type.csv")))
        for lab in LABELS}
    log(f"[198] raw photo+OCG paths: {raw_counts}")

    # Per-dataset source stores
    src_counts = {}
    for lab in LABELS:
        df = raw[lab]
        pt = m115.source_path_table(lab, df)
        et = m115.source_edge_table(lab, df)
        nt = m115.node_names(
            set(et.source) | set(et.target),
            {lab: df.drop_duplicates("path").set_index("path")}, mapper)
        nn = m115.source_nodes(lab, et, nt)
        pt.to_csv(SRC / f"{lab}_paths.csv", index=False)
        et.to_csv(SRC / f"{lab}_edges.csv", index=False)
        nn.to_csv(SRC / f"{lab}_nodes.csv", index=False)
        src_counts[lab] = (len(pt), len(et), len(nn))
        log(f"[198] source {lab}: {len(pt)} paths / {len(et)} edges / {len(nn)} nodes")
    with (SRC / "README.md").open("w") as fh:
        fh.write("# photo-to-clock 3 % source data (photo + OCG)\n\n"
                 "Per-dataset accepted paths, edges and nodes at the 3 % "
                 "adjusted-ratio gate. `native_path` preserves the DROCAT "
                 "spelling; `path` is the mapped path. This lane is the exact "
                 "union of the photo and OCG 3 % productions; the source "
                 "labels are disjoint. BANC photo paths keep their parent "
                 "prefix; BANC OCG paths use their native OCG labels.\n\n"
                 "| Dataset | Paths | Edges | Nodes |\n| --- | ---: | ---: | ---: |\n")
        for lab, (np_, ne, nn_) in src_counts.items():
            fh.write(f"| {lab} | {np_} | {ne} | {nn_} |\n")
        fh.write("\n`<ds>_paths.csv`: path, native_path, source, target, n_hops, "
                 "min_ratio_adj, min_weight, intra_clock_edges.\n"
                 "`<ds>_edges.csv`: per-hop mean weight/ratio/adj, path count, NT.\n"
                 "`<ds>_nodes.csv`: canonical node, per-dataset names, role, degree.\n")

    # Shared topology
    path_sets = {lab: set(combined[lab].path) for lab in LABELS}
    shared = sorted(path_sets["FAFB"] & path_sets["MCNS"])
    if not shared:
        cs32.fail("no FAFB+MCNS shared path")
    bodies = m113._banc_body_types()
    base_pairs = list({(a, b) for p in shared
                       for a, b in zip(p.split("->"), p.split("->")[1:])})
    log(f"[198] shared {len(shared)} paths / {len(base_pairs)} edges; "
        "direct BANC finding")
    m113.DIRECT_ROOT = COMBINED_ROOT / "banc_direct_finding"
    m113.THRESHOLD = 0.03
    direct = m113.banc_direct_edges_finddirect(
        base_pairs, {n for p in shared for n in p.split("->")}, bodies)
    for table in direct:
        for (a, b), rec in table.items():
            rec["target"] = b
    m115.add_banc_metrics(direct, bodies)
    paths_df = m115.shared_path_table(shared, combined)
    paths_df.to_csv(TABLES / "115_shared_paths.csv", index=False)
    main_edges, main_nodes = m115.render_view(
        shared, paths_df, combined, raw, direct, mapper, "3pct",
        FIGS / "photo-to-clock_3pct_shared.html",
        f"3 % main shared network: {len(shared):,} FAFB+MCNS paths from "
        "photo and OCG sources. Solid = BANC direct edge support at >=3 "
        "synapses; dashed = shared without BANC support. NT hue, strength "
        "alpha, per-dataset values in hover.")
    main_edges.to_csv(TABLES / "115_shared_edges.csv", index=False)
    main_nodes.to_csv(TABLES / "115_shared_nodes.csv", index=False)

    direct_rows = []
    for name, table in (("canonical", direct[0]), ("visual", direct[1])):
        for (a, b), r in table.items():
            direct_rows.append({"table": name, "source": a, "target": b,
                                **{k: r.get(k) for k in (
                                    "banc_direct_weight", "banc_direct_n_edges",
                                    "banc_direct_weight_max", "banc_direct_nt",
                                    "banc_direct_ratio", "banc_direct_adj")}})
    pd.DataFrame(direct_rows).to_csv(TABLES / "115_direct_edges.csv", index=False)

    # Pair budget is the concatenation of the two per-pair budgets; source
    # labels are disjoint, so no pair is double-counted. Rebuild the photo
    # budget from its production (its old lane table was archived with the
    # photo-only generation); the OCG budget table is still live.
    m113.PROD = PHOTO_ROOT / "production"
    m113.THRESHOLD = 0.03
    photo_budget = m113.pair_budget()
    ocg_budget = pd.read_csv(
        Path("data/clock-paths-32types/ocg-to-clock/3pct/tables"
             "/115_pair_budget.csv"))
    budget = pd.concat([photo_budget, ocg_budget], ignore_index=True)
    budget.to_csv(TABLES / "115_pair_budget.csv", index=False)

    # 5 % summary
    p5 = paths_df[paths_df.shared_min_ratio_adj > m115.SUMMARY].copy()
    if p5.empty:
        cs32.fail("no shared path above 5 %")
    m86.set_alpha_rules(m115.SUMMARY)
    e5, n5 = m115.render_view(
        p5.path.tolist(), p5, combined, raw, direct, mapper, "5pct",
        FIGS / "photo-to-clock_5pct_shared.html",
        f"5 % summary of the 3 % shared paths: {len(p5):,} paths from "
        "photo and OCG sources. Same direct-only topology rules.")
    t5 = TABLES / "5pct"
    p5.to_csv(t5 / "115_shared_paths.csv", index=False)
    e5.to_csv(t5 / "115_shared_edges.csv", index=False)
    n5.to_csv(t5 / "115_shared_nodes.csv", index=False)

    summary = pd.DataFrame([
        ("threshold", 0.03), ("summary_threshold", 0.05),
        ("photo_FAFB_raw", len(pd.read_csv(
            PHOTO_ROOT / "production" / "flywire_FAFB_v783" / "route_paths_type.csv"))),
        ("photo_MCNS_raw", len(pd.read_csv(
            PHOTO_ROOT / "production" / "male-cns_v1_0" / "route_paths_type.csv"))),
        ("photo_BANC_raw", len(pd.read_csv(
            PHOTO_ROOT / "production" / "banc_v888" / "route_paths_type.csv"))),
        ("ocg_FAFB_raw", len(pd.read_csv(
            OCG_ROOT / "production" / "flywire_FAFB_v783" / "route_paths_type.csv"))),
        ("ocg_MCNS_raw", len(pd.read_csv(
            OCG_ROOT / "production" / "male-cns_v1_0" / "route_paths_type.csv"))),
        ("ocg_BANC_raw", len(pd.read_csv(
            OCG_ROOT / "production" / "banc_v888" / "route_paths_type.csv"))),
        ("raw_FAFB", raw_counts["FAFB"]), ("raw_MCNS", raw_counts["MCNS"]),
        ("raw_BANC", raw_counts["BANC"]),
        ("shared_paths", len(shared)), ("shared_edges", len(main_edges)),
        ("shared_nodes", len(main_nodes)),
        ("3pct_direct_supported", int(main_edges.banc_direct_support.sum())),
        ("5pct_paths", len(p5)), ("5pct_edges", len(e5)),
        ("5pct_nodes", len(n5)),
        ("5pct_direct_supported", int(e5.banc_direct_support.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "115_summary.csv", index=False)
    log("[198]\n" + summary.to_string(index=False))
    log("[198] DONE")


if __name__ == "__main__":
    main()
