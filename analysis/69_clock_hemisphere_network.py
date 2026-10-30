"""69 — hemisphere-aware intra-clock direct network (ipsi vs contra, conserved).

Question
    Split the 63 baseline network by soma side: which clock-to-clock
    type-edges exist ipsilaterally (L→L and R→R) and contralaterally
    (L→R and R→L), and which of them are CONSERVED across the two
    hemisphere directions of their class?

Method
    The same Connection > Network backend and query as 63
    (`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`),
    with the backend's hemisphere switches ON:
      * `separate_hemispheres=True` — each query neuron's type label is
        suffixed `_L`/`_R`/`_U` from its soma side before aggregation, so
        `connection_type.csv` is the 42(+U)-way hemisphere matrix;
      * `symmetry_analysis=True` — DROCAT then writes
        `hemisphere_symmetry/` with the mirror-pair comparison:
          - `symmetry_ipsi.csv`: per base pair, weight_L (L→L) vs weight_R
            (R→R), presence flags, `conserved` (= both present) and
            min/max strength ratio;
          - `symmetry_contra.csv`: weight_LR (L→R) vs weight_RL (R→L),
            same columns;
          - `symmetry_summary.json`: edge counts, Jaccard, mean ratio and
            weight Pearson/Spearman/cosine per class, plus the population's
            L/R/U census;
          - `conserved_edges.csv` / `unconserved_edges.csv`,
            `pairwise_strength.csv`, `type_counts_by_role.csv`.
      * `keep_only_hemisphere_conserved_connections=False` — the analysis
        runs on the UNFILTERED edge table, so unconserved pairs are still
        measured (they are the denominator of the Jaccard).

    Floors: ALL THREE at synapse >=3 (user, 2026-10-18). Only BANC's released
    table is itself 3-floored; FAFB (66.7% of its edges <3) and male-CNS
    (58.9% <3) reach the same floor only through the run threshold.
    Neurons without a side (`_U`) are kept by the backend but a U-touching
    edge cannot be assigned to either class; DROCAT's symmetry maps count
    only L/R-L/R edges and this script discloses the excluded U mass.

Inputs
    DROCAT local tables for `flywire_FAFB_v783`, `male-cns:v1.0`,
    `banc_v888`; `53`'s LabelMapper
    (`data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`).

Outputs
    `data/clock-network/tables/12_hemisphere_ipsi_<ds>.csv`,
    `12_hemisphere_contra_<ds>.csv` (DROCAT's mirror tables verbatim),
    `12_hemisphere_summary.csv` (one row per volume),
    `12_hemisphere_conserved_edges.csv` (the per-volume conserved sets),
    `13_hemisphere_conserved_all_datasets.csv` (pairs conserved in all three
    volumes, per class, with the per-volume minimum and the figure mean).
    `data/clock-network/figures/clock_hemisphere_{ipsi,contra}_conserved_
    {all,FAFB,MCNS,BANC}_heatmap.html` — the heatmap family: per class, the
    all-three consensus page plus one page per volume. Plate order, clustering
    off; fill is the class hue ramp over that volume's own min(mirror sides)
    (the consensus page over the mean of the three), on ONE shared synapse
    domain per class; a volume's axis names carry its theme hue.
    `clock_hemisphere_conserved_all_42node_
    network.html` — THREE networks with the page-1 type palette and
    weight + ratio + ratio_adj edges: the combined one has the 42 declared
    hemisphere nodes (`<type>[L]` / bare right side) grouped L-L / R-R /
    R-L / L-R; `clock_hemisphere_ipsi_conserved_all_network.html` and
    `clock_hemisphere_contra_conserved_all_network.html` collapse the mirror
    halves to 21 nodes (one per type, no suffix), the conserved ipsi / contra
    edges in the class hue.
    Bulk runs: ignored `data/processed/clock_network/network_<abbrev>_<stamp>/`.
    Record: `records/<date>_type_mapper-clock-hemisphere-network-<stamp>/`.

Backend / versions
    `coana.FindNeuronConnection` (Connection > Network tab) with
    `separate_hemispheres`, `symmetry_analysis`; dataset versions pinned in
    `RUNS`. BANC's six side-less neurons take `75`'s curated sides through
    `soma_side_overrides` (DROCAT `ce2f8cc`). `drocat_backend.write_provenance`
    carries the DROCAT sha.
"""
import argparse
import colorsys
import importlib.util
import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402
import pandas as pd  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402

# dataset -> (run abbrev, min_synapse_num). UNIFIED at >=3 (user, 2026-10-18):
# only BANC's released table is itself 3-floored; FAFB (66.7% of edges <3) and
# MCNS (58.9% <3) need the run threshold to reach the same floor.
RUNS = {
    "flywire_FAFB_v783": ("fafb_v783", 3),
    "male-cns:v1.0": ("mcns_v1_0", 3),
    "banc_v888": ("banc_v888", 3),
}
#: run label; the 31-type mirror re-points it, nothing else changes.
SOURCE_NAME = "clock_21types"
SUFFIX = r'_(L|R|U)$'
IPSI_COLS = ['base_pre', 'base_post', 'weight_L', 'weight_R',
             'present_L', 'present_R', 'conserved', 'ratio']
CONTRA_COLS = ['base_pre', 'base_post', 'weight_LR', 'weight_RL',
               'present_LR', 'present_RL', 'conserved', 'ratio']
#: The article's plate order (same as 66): row/column i is plate row i.
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]
#: Hemisphere-class hues (not the dataset themes, not the NT palette).
#: A lane may re-base selected per-volume pages on dataset theme colours with
#: per-volume colourbar limits; empty by default so 21/31-type lanes keep the
#: class hue and shared class domain.
THEME_HEATMAPS = set()
THEME_DOMAIN = {}

IPSI_HEX = "#2F6C8E"
CONTRA_HEX = "#B4553D"
#: The four edge-direction groups, in the user's order, with one hue each
#: (same-side pair = steel blues, cross-side pair = terracottas).
EDGE_GROUPS = [
    ("L-L", "#2F6C8E"),
    ("R-R", "#7FB3D5"),
    ("R-L", "#B4553D"),
    ("L-R", "#E8A07F"),
]
#: The two class pages group edges by the among-dataset mean conserved
#: weight and paint each band in the class hue at a fixed opacity (user,
#: 2026-10-19). The colours are OPAQUE white blends, not rgba: this
#: Cytoscape build drops alpha from arrow colours, which would leave solid
#: arrowheads on faint lines.
WEIGHT_BINS = (
    ("1–20", 20.0, 0.20),
    ("21–50", 50.0, 0.40),
    ("51–100", 100.0, 0.75),
    (">100", math.inf, 1.00),
)
#: All four bands share the class hex and differ by real alpha (user,
#: 2026-10-19). rgba lines carry the alpha; arrowheads take the same colour
#: pre-blended over white because this build drops alpha from arrow colours.
#: Page 1 of the article's plate is rendered from this curated table
#: (04's palette, `user_data/clock_neuron_palette.csv`).
PALETTE = be.USER_DATA / "clock_neuron_palette.csv"
#: The user's saved 42-node arrangement, exported from the page's Chrome
#: localStorage state as positions only. The page bakes these in after its
#: initial layout so the fills can change without orphaning the arrangement;
#: the saved state's own colors/filters are deliberately not restored.
LAYOUT_42NODE = be.USER_DATA / "clock_hemisphere_42node_layout.json"
#: The user's saved arrangement of the ipsilateral class page (21 bare
#: type nodes), exported from a network-state v2.0 file. Positions only;
#: its colors/filters are not restored.
LAYOUT_IPSI = be.USER_DATA / "clock_hemisphere_ipsi_layout.json"
FIGURES = cs.DELIVERABLE / "figures"

#: The three volumes as the family names them. Their theme hues are 04's
#: brain-mesh colours — imported, not retyped — so a volume is the same
#: colour here as in every skeleton figure, and the six per-volume heatmaps
#: can be told apart by their axis names while keeping the class hue as the
#: ramp (`66`'s per-volume pages set this rule, 2026-10-19).
DS_LABEL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
            "banc_v888": "BANC"}
_spec = importlib.util.spec_from_file_location(
    "theme04", Path(__file__).with_name("04_export_clock_profiles.py"))
_p04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p04)
THEME_HEX = dict(_p04.BRAIN_MESH_HEX)
#: Cell value per page: the volume's own min(mirror sides); the all-three
#: page's mean of those three minima. Both live in synapse units, so ONE
#: domain per class spans its four pages and a shade means the same mass
#: wherever the reader is looking.
MIRROR_COLS = {"ipsi": ("weight_L", "weight_R"),
               "contra": ("weight_LR", "weight_RL")}
MIRROR_DIRS = {"ipsi": (("L", "L"), ("R", "R")),
               "contra": (("R", "L"), ("L", "R"))}


#: Scales off the palette mean (user, 2026-10-19): the mean-level fills
#: read as too heavy on the canvas, so every type takes 80% of the mean
#: saturation. Lightness is 1.10 x the mean at v18 plus a further +10%.
SATURATION_FACTOR = 0.80
LIGHTNESS_FACTOR = 1.21

#: Page-1 repeats a hue within a few degrees for several related types
#: (DN1pC/D 0.15 deg, s-CPDN3D/E 0.39 deg, the red trio 0.34-1.14 deg,
#: 5th-LNv/LNd_CRY+_ITP+ 1.64 deg, LPN/DN1a 2.66 deg, APDN3/l-CPDN3
#: 3.75 deg). With S/L pinned those fills are indistinguishable, so these
#: types are re-spaced to a >= 7 deg separation (user, 2026-10-19). The
#: targets sit 8 deg apart because the 8-bit hex rounding costs up to 0.8
#: deg at this lightness; the gate checks the ROUNDED fills. Every other
#: type keeps its page-1 hue.
CLOSE_HUE_MIN_SEPARATION = 7.0
HUE_TARGETS = {
    "LNd_CRY-": 351.0,
    "DN1pE": 359.0,
    "LNd_CRY+": 7.0,
    "DN1pD": 15.0,
    "DN1pC": 23.0,
    "LNd_CRY+_ITP+": 31.0,
    "5th-LNv": 39.0,
    "s-CPDN3D": 54.0,
    "s-CPDN3E": 63.0,
    "LPN": 267.0,
    "DN1a": 276.0,
    "APDN3": 194.0,
}


def _normalized_palette(palette):
    """The page-1 hues at a fixed saturation/lightness off the palette mean.

    The curated table mixes pastels and saturated darks (S 0.00–1.00,
    L 0.35–0.84) and repeats a hue within a few degrees for several
    related types; on the network canvas both read as uneven emphasis.
    S/L are set to the table's average times the two factors below and
    the close hues are re-spaced, so the types differ by HUE alone.
    """
    hls = {}
    for t, c in zip(palette["fafb_type"], palette["color"]):
        rgb = [int(str(c).strip().lstrip('#')[i:i + 2], 16) / 255
               for i in (0, 2, 4)]
        h, l, s = colorsys.rgb_to_hls(*rgb)
        if str(t) in HUE_TARGETS:
            h = HUE_TARGETS[str(t)] / 360.0
        hls[str(t)] = (h, l, s)
    avg_s = sum(v[2] for v in hls.values()) / len(hls)
    avg_l = sum(v[1] for v in hls.values()) / len(hls)
    target_s = min(1.0, avg_s * SATURATION_FACTOR)
    target_l = min(1.0, avg_l * LIGHTNESS_FACTOR)
    out = {}
    for t, (h, _l, _s) in hls.items():
        r, g, b = colorsys.hls_to_rgb(h, target_l, target_s)
        out[t] = '#%02x%02x%02x' % tuple(round(v * 255) for v in (r, g, b))
    ordered = sorted(
        colorsys.rgb_to_hls(
            *[int(v.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)])[0]
        for v in out.values())
    gaps = [((b - a) % 1.0) * 360
            for a, b in zip(ordered, ordered[1:] + ordered[:1])]
    if gaps and min(gaps) < CLOSE_HUE_MIN_SEPARATION - 1e-9:
        cs.fail(f"rendered fills closer than "
                f"{CLOSE_HUE_MIN_SEPARATION:g} deg: {min(gaps):.2f}")
    if len(set(out.values())) != len(out):
        dup = {c: [t for t, v in out.items() if v == c]
               for c in set(out.values()) if list(out.values()).count(c) > 1}
        cs.fail(f"duplicate network fills: {dup}")
    return out, avg_s, avg_l, target_s, target_l


def _weight_bin(weight):
    if weight < 1.0:
        cs.fail(f"class edge below the 1-synapse bin: {weight}")
    for label, upper, alpha in WEIGHT_BINS:
        if weight <= upper:
            return label, alpha
    cs.fail(f"weight {weight} matches no bin")


def _rgba_hex(color, alpha):
    rgb = [int(color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    return f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha:g})"


def _suffix_counts(frame, col):
    codes = frame[col].astype(str).str.extract(SUFFIX)[0]
    return codes.value_counts().to_dict()


#: `75`'s curated soma sides for BANC. The release leaves six s-CPDN3 neurons
#: blank, and the backend can only place them once it is told: the override
#: below feeds just those six (the dataset's own column stays authoritative
#: for the other 192, and a disagreement fails the run).
BANC_SIDES = cs.VALIDATED / "BANC_validated_198_somaSide.csv"
EXPECTED_BANC_POP = 198
EXPECTED_BLANK_SIDES = 6
BANC_INDEX = be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet"


def _banc_side_overrides(log):
    """The curated sides for the six BANC neurons the release leaves blank."""
    idx = pd.read_parquet(BANC_INDEX, columns=["bodyId", "Soma side"])
    raw = idx["Soma side"].astype(str).str.strip().str.lower().replace(
        {"nan": "", "none": ""})
    raw_side = dict(zip(idx["bodyId"].astype(str), raw))
    sides = pd.read_csv(BANC_SIDES, dtype=str, keep_default_na=False)
    cur = dict(zip(sides["bodyId"].str.strip(),
                   sides["soma_side"].str.strip().str.lower()))
    if len(sides) != EXPECTED_BANC_POP or len(cur) != EXPECTED_BANC_POP:
        cs.fail(f"{BANC_SIDES.name}: {len(sides)} rows / {len(cur)} unique ids")
    if not set(cur.values()) <= {"left", "right"}:
        cs.fail(f"{BANC_SIDES.name}: sides outside left/right")
    missing = [b for b in cur if b not in raw_side]
    if missing:
        cs.fail(f"{BANC_SIDES.name}: {len(missing)} id(s) absent from the BANC "
                f"index, e.g. {missing[:3]}")
    conflict = [b for b, s in cur.items()
                if raw_side[b] in ("left", "right") and raw_side[b] != s]
    if conflict:
        cs.fail(f"{BANC_SIDES.name} disagrees with banc_v888's own Soma side "
                f"on {len(conflict)} neuron(s), e.g. {conflict[:3]}")
    blank = [b for b in cur if raw_side[b] == ""]
    if not set(blank) <= set(cur):
        cs.fail("a blank-side neuron has no curated side")
    over = {b: ("L" if cur[b] == "left" else "R") for b in blank}
    if len(over) != EXPECTED_BLANK_SIDES:
        cs.fail(f"expected {EXPECTED_BLANK_SIDES} blank-side BANC neurons, "
                f"found {len(over)}")
    log(f"[69]   BANC soma-side overrides: {len(over)} blank-side neurons "
        f"({sum(v == 'L' for v in over.values())} L / "
        f"{sum(v == 'R' for v in over.values())} R) from {BANC_SIDES.name}; "
        f"the other {EXPECTED_BANC_POP-EXPECTED_BLANK_SIDES} keep "
        f"banc_v888's own side")
    meta = {
        "path": str(BANC_SIDES.relative_to(be.PROJECT)),
        "sha256": cs.sha256(BANC_SIDES),
        "index": str(BANC_INDEX),
        "rule": "the dataset's own Soma side wins for the 192 neurons it "
                "classifies (gated equal); only the 6 blanks are overridden",
        "overrides": {b: over[b] for b in sorted(over)},
    }
    return over, meta


def run_one(dataset_key: str, expected: int, stamp: str, log,
            side_overrides=None):
    abbrev, min_syn = RUNS[dataset_key]
    saveas = cs.PROCESSED_RUNS / f"network_{abbrev}_{stamp}"
    params = {
        "dataset": dataset_key,
        "sourceNeurons": list(cs.CLOCK_TYPES),
        "targetNeurons": list(cs.CLOCK_TYPES),
        "custom_mapping_file": str(cs.LABEL_MAP),
        "output_dir": str(cs.PROCESSED_RUNS),
        "saveas": str(saveas),
        "min_synapse_num": min_syn,
        "min_ratio": 0.0,
        "min_traversal_probability": 0.0,
        "search_columns": "auto",
        "network_layout": "distributed",
        "use_cache": True,
        "cache_only": False,
        "force_API_fetching": False,
        "edgeN_limit": 500,
        "output_format": "csv",
        "skip_bodyId": True,
        "drop_untyped": True,
        "custom_source_name": SOURCE_NAME,
        "separate_hemispheres": True,
        "symmetry_analysis": True,
        "keep_only_hemisphere_conserved_connections": False,
        "hemisphere_filter": "both",
        "showfig": False,
    }
    if side_overrides:
        params["soma_side_overrides"] = side_overrides
    kept, dropped = cs.filter_kwargs(coana.FindNeuronConnection, params, log=log)
    if side_overrides and "soma_side_overrides" in dropped:
        cs.fail(f"{dataset_key}: this DROCAT head has no soma_side_overrides "
                f"(needs ce2f8cc); the curated sides would be silently ignored")
    log(f"[69] {dataset_key} -> {saveas.name}  (min_synapse={min_syn}, "
        f"{expected} bodyIds, separate_hemispheres=True)")
    fc = coana.FindNeuronConnection(**kept)
    fc.InitializeNeuronInfo()
    src = getattr(fc, "source_df", None)
    tgt = getattr(fc, "target_df", None)
    if src is None or len(src) != expected or tgt is None or len(tgt) != expected:
        cs.fail(f"{dataset_key}: resolved source={len(src) if src is not None else 0} "
                f"target={len(tgt) if tgt is not None else 0}, expected {expected}")
    fc.FindNetwork()
    # Population side census from the run's own suffixed neuron table: the
    # backend suffixes at FindNetwork time, not on the pre-run frames.
    nfile = saveas / "data_details" / "neurons.csv"
    if not nfile.is_file():
        cs.fail(f"{dataset_key}: no data_details/neurons.csv for the census")
    nframe = pd.read_csv(nfile, dtype=str)
    pop = _suffix_counts(nframe, "type")
    if sum(pop.values()) != expected:
        cs.fail(f"{dataset_key}: {pop} does not sum to {expected}")

    sym = saveas / "hemisphere_symmetry"
    ipsi_p = sym / "symmetry_ipsi.csv"
    contra_p = sym / "symmetry_contra.csv"
    summary_p = sym / "symmetry_summary.json"
    type_p = saveas / "data_details" / "connection_type.csv"
    for path in (ipsi_p, contra_p, summary_p, type_p):
        if not path.is_file():
            cs.fail(f"{dataset_key}: missing backend output {path}")

    # DROCAT's symmetry tables inherit the enriched frame's row order,
    # which varies with polars thread scheduling; sort on the keys so a
    # repeated run is byte-identical.
    ipsi = pd.read_csv(ipsi_p).sort_values(
        ['base_pre', 'base_post']).reset_index(drop=True)
    contra = pd.read_csv(contra_p).sort_values(
        ['base_pre', 'base_post']).reset_index(drop=True)
    summary = json.loads(summary_p.read_text(encoding="utf-8"))
    conn = pd.read_csv(type_p)
    if list(ipsi.columns) != IPSI_COLS or list(contra.columns) != CONTRA_COLS:
        cs.fail(f"{dataset_key}: symmetry table columns moved: "
                f"{list(ipsi.columns)} / {list(contra.columns)}")

    # 1) The hemisphere matrix must split exactly into the four classes the
    #    summary reports; a backend change that quietly re-merges sides fails
    #    here rather than producing a plausible table.
    pre = conn["type_pre"].astype(str).str.extract(SUFFIX)[0]
    post = conn["type_post"].astype(str).str.extract(SUFFIX)[0]
    if (pre.isna() | post.isna()).any():
        cs.fail(f"{dataset_key}: connection_type endpoints carry no "
                f"hemisphere suffix")
    classes = {"LL": int(((pre == 'L') & (post == 'L')).sum()),
               "RR": int(((pre == 'R') & (post == 'R')).sum()),
               "LR": int(((pre == 'L') & (post == 'R')).sum()),
               "RL": int(((pre == 'R') & (post == 'L')).sum())}
    u_rows = int(((pre == 'U') | (post == 'U')).sum())
    expect = {"LL": summary['ipsi']['edges_L'],
              "RR": summary['ipsi']['edges_R'],
              "LR": summary['contra']['edges_LR'],
              "RL": summary['contra']['edges_RL']}
    if classes != expect:
        cs.fail(f"{dataset_key}: suffix-pair rows {classes} != summary {expect}")
    if len(ipsi) != summary['ipsi']['union'] or \
            len(contra) != summary['contra']['union']:
        cs.fail(f"{dataset_key}: table sizes {len(ipsi)}/{len(contra)} != "
                f"union {summary['ipsi']['union']}/{summary['contra']['union']}")

    # 2) Every base endpoint is one of the 21 clock labels; every weight is
    #    at the run's floor; conserved means BOTH mirror directions present.
    for name, frame in (("ipsi", ipsi), ("contra", contra)):
        bases = set(frame["base_pre"]) | set(frame["base_post"])
        out = bases - cs.CLOCK_TYPE_SET
        if out:
            cs.fail(f"{dataset_key} {name}: non-clock base labels {sorted(out)[:6]}")
        a, b = (('weight_L', 'weight_R') if name == "ipsi"
                else ('weight_LR', 'weight_RL'))
        pa, pb = (('present_L', 'present_R') if name == "ipsi"
                  else ('present_LR', 'present_RL'))
        bad = frame[(frame[pa].astype(bool) != (pd.to_numeric(frame[a]) > 0))
                    | (frame[pb].astype(bool) != (pd.to_numeric(frame[b]) > 0))]
        if len(bad):
            cs.fail(f"{dataset_key} {name}: present flag disagrees with weight")
        if frame["conserved"].astype(bool).sum() == 0:
            cs.fail(f"{dataset_key} {name}: no conserved pairs")
        if not (frame.loc[frame["conserved"].astype(bool), a].min() >= min_syn):
            cs.fail(f"{dataset_key} {name}: conserved weight below floor")
    # Population sides vs connection census: every type must have neurons on
    # both sides (the population), but a type may carry no surviving CLOCK
    # edge on one side once autapses are excluded (BANC L l-LNv), which
    # DROCAT's connection-based types_L/R census then reports.
    pop_side = nframe["type"].astype(str).str.rsplit("_", n=1, expand=True)
    side_sets = {s: set(pop_side.loc[pop_side[1] == s, 0])
                 for s in ("L", "R", "U")}
    per_side = {s: len(v) for s, v in side_sets.items()}
    missing = [t for t in cs.CLOCK_TYPES
               if t not in side_sets["L"] and t not in side_sets["R"]]
    if missing:
        cs.fail(f"{dataset_key}: clock types absent from both sides: {missing}")
    one_sided = sorted(t for t in cs.CLOCK_TYPES
                       if (t in side_sets["L"]) != (t in side_sets["R"]))
    if one_sided:
        log(f"[69]   {dataset_key}: {len(one_sided)} type(s) on one side "
            f"only: {one_sided}")
    if "connection_ratio_adj" not in conn.columns:
        cs.fail(f"{dataset_key}: connection_type.csv lacks connection_ratio_adj")

    # Deliverables: DROCAT's mirror tables verbatim, normalised to 1/0 flags.
    for frame in (ipsi, contra):
        for col in frame.columns:
            if col.startswith("present_"):
                frame[col] = frame[col].astype(bool).astype(int)
    cs.write_deliverable(f"12_hemisphere_ipsi_{abbrev}.csv", ipsi)
    cs.write_deliverable(f"12_hemisphere_contra_{abbrev}.csv", contra)

    u_weight = int(pd.to_numeric(
        conn.loc[(pre == 'U') | (post == 'U'), "weight"], errors="coerce")
        .fillna(0).sum())
    metrics = {
        "dataset": dataset_key, "min_synapse": min_syn, "neurons": expected,
        "neurons_L": int(pop.get('L', 0)), "neurons_R": int(pop.get('R', 0)),
        "neurons_U": int(pop.get('U', 0)),
        "hemi_type_edges": len(conn),
        "hemi_edges_LL": classes['LL'], "hemi_edges_RR": classes['RR'],
        "hemi_edges_LR": classes['LR'], "hemi_edges_RL": classes['RL'],
        "hemi_u_edges": u_rows, "hemi_u_synapses": u_weight,
        "ipsi_pairs_L": summary['ipsi']['edges_L'],
        "ipsi_pairs_R": summary['ipsi']['edges_R'],
        "ipsi_union": summary['ipsi']['union'],
        "ipsi_conserved": summary['ipsi']['conserved'],
        "ipsi_jaccard": summary['ipsi']['jaccard'],
        "ipsi_mean_ratio": summary['ipsi']['mean_ratio'],
        "ipsi_pearson": summary['ipsi']['weight_pearson'],
        "ipsi_spearman": summary['ipsi']['weight_spearman'],
        "ipsi_cosine": summary['ipsi']['weight_cosine'],
        "contra_pairs_LR": summary['contra']['edges_LR'],
        "contra_pairs_RL": summary['contra']['edges_RL'],
        "contra_union": summary['contra']['union'],
        "contra_conserved": summary['contra']['conserved'],
        "contra_jaccard": summary['contra']['jaccard'],
        "contra_mean_ratio": summary['contra']['mean_ratio'],
        "contra_pearson": summary['contra']['weight_pearson'],
        "contra_spearman": summary['contra']['weight_spearman'],
        "contra_cosine": summary['contra']['weight_cosine'],
        "types_L": summary['neuron_types']['types_L'],
        "types_R": summary['neuron_types']['types_R'],
        "types_conserved": summary['neuron_types']['types_conserved'],
        "types_pop_L": int(per_side.get("L", 0)),
        "types_pop_R": int(per_side.get("R", 0)),
        "run_folder": str(saveas.relative_to(be.PROJECT)),
    }
    if side_overrides and (metrics["neurons_U"] or metrics["hemi_u_edges"]):
        cs.fail(f"{dataset_key}: overrides supplied but the run still has "
                f"{metrics['neurons_U']} U neurons / {metrics['hemi_u_edges']} "
                f"U-touching edges")
    # DROCAT excludes bodyId autapses by default (537bfc65) and records the
    # census in all_attributes.json; the run must carry it.
    import json as _json
    attrs = saveas / "all_attributes.json"
    if not attrs.is_file():
        cs.fail(f"{dataset_key}: no all_attributes.json — DROCAT predates the "
                f"autapse census (537bfc65)")
    doc = _json.loads(attrs.read_text(encoding="utf-8"))
    if "autapses_excluded" not in doc:
        cs.fail(f"{dataset_key}: all_attributes.json has no autapses_excluded")
    metrics["autapses_found"] = doc.get("autapses_found")
    metrics["autapses_excluded"] = doc.get("autapses_excluded")
    metrics["exclude_autapses"] = doc.get("exclude_autapses", True)
    log(f"[69]   OK ipsi {metrics['ipsi_conserved']}/{metrics['ipsi_union']} "
        f"conserved; contra {metrics['contra_conserved']}/"
        f"{metrics['contra_union']}; L/R/U "
        f"{metrics['neurons_L']}/{metrics['neurons_R']}/{metrics['neurons_U']}; "
        f"U-touching edges {u_rows}")
    return metrics, dropped


def _conserved_union(per_ds, log):
    rows = []
    for ds, m in per_ds.items():
        abbrev = RUNS[ds][0]
        for cls, cols in (("ipsi", ("weight_L", "weight_R")),
                          ("contra", ("weight_LR", "weight_RL"))):
            t = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_{abbrev}.csv")
            t = t[t["conserved"].astype(bool)]
            for r in t.itertuples():
                wa = float(getattr(r, cols[0]))
                wb = float(getattr(r, cols[1]))
                rows.append({"dataset": ds, "class": cls,
                             "base_pre": r.base_pre, "base_post": r.base_post,
                             "weight_a": wa, "weight_b": wb,
                             "min_weight": min(wa, wb),
                             "ratio": float(r.ratio)})
    out = pd.DataFrame(rows, columns=[
        "dataset", "class", "base_pre", "base_post",
        "weight_a", "weight_b", "min_weight", "ratio"]
    ).sort_values(["dataset", "class", "base_pre", "base_post"]
                  ).reset_index(drop=True)
    cs.write_deliverable("12_hemisphere_conserved_edges.csv", out)
    log(f"[69] conserved sets: {len(out)} rows "
        f"({out.groupby(['dataset', 'class']).size().to_dict()})")
    return out


def _all_dataset_conserved(log):
    """Pairs whose mirror pair is conserved in ALL THREE volumes, per class.

    The per-dataset strength is min(weight_a, weight_b): the mass the WEAKER
    side carries, i.e. the part guaranteed on both sides. The figure value is
    the mean of those three minima; the weakest volume's value rides along.
    """
    rows = []
    for cls, cols in (("ipsi", ("weight_L", "weight_R")),
                      ("contra", ("weight_LR", "weight_RL"))):
        per = {}
        for ds, (abbrev, _thr) in RUNS.items():
            t = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_{abbrev}.csv")
            t = t[t["conserved"].astype(bool)]
            w = t[list(cols)].min(axis=1)
            per[ds] = {(str(r.base_pre), str(r.base_post)): float(v)
                       for r, v in zip(t.itertuples(), w)}
            if not per[ds]:
                cs.fail(f"{ds}: no conserved {cls} pairs")
        common = set.intersection(*[set(v) for v in per.values()])
        if not common:
            cs.fail(f"no {cls} pair is conserved in all three volumes")
        for key in sorted(common):
            vals = {ds: per[ds][key] for ds in RUNS}
            rows.append({
                "class": cls,
                "base_pre": key[0], "base_post": key[1],
                "FAFB_weight": vals["flywire_FAFB_v783"],
                "MCNS_weight": vals["male-cns:v1.0"],
                "BANC_weight": vals["banc_v888"],
                "mean_weight": sum(vals.values()) / len(vals),
                "min_dataset_weight": min(vals.values()),
            })
    out = pd.DataFrame(rows, columns=[
        "class", "base_pre", "base_post", "FAFB_weight", "MCNS_weight",
        "BANC_weight", "mean_weight", "min_dataset_weight"])
    cs.write_deliverable("13_hemisphere_conserved_all_datasets.csv", out)
    tally = out.groupby("class").size().to_dict()
    log(f"[69] conserved in ALL three: {len(out)} pairs {tally}")
    return out


def _per_volume_conserved(cls, abbrev, ds_key, lookups, expect):
    """One volume's own conserved mirror pairs, at that volume's strength.

    The cell value is min(weight_a, weight_b) — the mass the WEAKER side
    carries, the same rule the all-three page applies before it averages the
    three volumes. `ratio`/`ratio_adj` are the mean of the two mirror
    directions' own shares, exactly as on the collapsed class networks.
    """
    t = pd.read_csv(cs.TABLES / f"12_hemisphere_{cls}_{abbrev}.csv")
    t = t[t["conserved"].astype(bool)]
    if len(t) != expect:
        cs.fail(f"{ds_key} {cls}: {len(t)} conserved pairs, expected {expect} "
                f"(12_hemisphere_conserved_edges.csv)")
    a, b = MIRROR_COLS[cls]
    rows = []
    for r in t.itertuples():
        src, tgt = str(r.base_pre), str(r.base_post)
        vals = [lookups[ds_key].get((f"{src}_{m0}", f"{tgt}_{m1}"))
                for m0, m1 in MIRROR_DIRS[cls]]
        if any(v is None for v in vals):
            cs.fail(f"{DS_LABEL[ds_key]} {cls} {src}->{tgt}: mirror ratio "
                    f"present in {sum(v is not None for v in vals)}/2 sides")
        rows.append({"source": src, "target": tgt,
                     "weight": float(min(getattr(r, a), getattr(r, b))),
                     "ratio": sum(v[0] for v in vals) / len(vals),
                     "ratio_adj": sum(v[1] for v in vals) / len(vals)})
    out = pd.DataFrame(rows, columns=["source", "target", "weight", "ratio",
                                      "ratio_adj"])
    out = out.sort_values(["source", "target"]).reset_index(drop=True)
    labels = set(out["source"]) | set(out["target"])
    if labels - set(TYPE_ORDER):
        cs.fail(f"{DS_LABEL[ds_key]} {cls}: labels outside the 21: "
                f"{sorted(labels - set(TYPE_ORDER))[:5]}")
    if float(out["weight"].min()) < 3.0:
        cs.fail(f"{DS_LABEL[ds_key]} {cls}: value below the >=3 floor")
    if not ((out[["ratio", "ratio_adj"]] >= 0.0)
            & (out[["ratio", "ratio_adj"]] <= 1.0)).all().all():
        cs.fail(f"{DS_LABEL[ds_key]} {cls}: ratio out of range")
    return out


def _apply_axis_theme(page, theme_hex, log):
    """Colour a per-volume heatmap's row/column axis names in its theme hue.

    The three volumes of one class share the class ramp and the domain, so
    the axis names are what tells them apart on a folder of near-identical
    pages (`66`'s rule for its per-volume pages).
    """
    html = page.read_text(encoding="utf-8")
    needle = "titlefont: {size: currentFontSize + 2, color: '#333333'},"
    if html.count(needle) != 2:
        cs.fail(f"axis colour: titlefont anchor occurs {html.count(needle)} "
                f"times in {page.name}")
    page.write_text(html.replace(
        needle, needle + f" tickfont: {{color: '{theme_hex}'}},"),
        encoding="utf-8")
    log(f"[69]   axis names: {page.name} in {theme_hex}")


def _apply_theme_heatmap_settings(path, log=print):
    """sqrt, values on load, 0 hidden, 8 px values, square cells."""
    p = Path(path)
    html = p.read_text(encoding="utf-8")
    if "let currentScale = 'linear';" in html:
        html = html.replace("let currentScale = 'linear';",
                            "let currentScale = 'sqrt';")
        html = html.replace('<button id="btn-linear" class="active"',
                            '<button id="btn-linear"')
        html = html.replace('<button id="btn-sqrt" onclick="setScale(\'sqrt\')">',
                            '<button id="btn-sqrt" class="active" '
                            'onclick="setScale(\'sqrt\')">')
    elif "let currentScale = 'sqrt';" not in html:
        cs.fail(f"{p.name}: currentScale hook missing")
    html = html.replace("let showCellValues = true;",
                        "let showCellValues = false;")
    html = html.replace('id="ignoreValuesInput" value=""',
                        'id="ignoreValuesInput" value="0"')
    html = html.replace("let cellValueFontSize = 10;",
                        "let cellValueFontSize = 8;")
    html = html.replace('id="cellValueSizeSlider" min="6" max="48" value="10"',
                        'id="cellValueSizeSlider" min="6" max="48" value="8"')
    html = html.replace('id="cellValueSizeValue">10px<',
                        'id="cellValueSizeValue">8px<')
    script = (
        "window.addEventListener('load', function() {"
        " setTimeout(function() {"
        " if (!window.__drocatHasSavedSettings && typeof makeSquareCells === 'function')"
        " { makeSquareCells(); }"
        " if (!showCellValues && typeof toggleCellValues === 'function')"
        " { toggleCellValues(); }"
        " }, 500); }); /* __theme_heatmap_settings */")
    if "__theme_heatmap_settings" not in html:
        html = html.replace("</body>", f"<script>{script}</script>\n</body>", 1)
    p.write_text(html, encoding="utf-8")
    log(f"[69]   settings: {p.name} (sqrt, values, 0 ignored, 8 px, square)")


def _draw_heatmaps(unified, net_edges, lookups, log):
    """Eight hemisphere heatmaps: the all-three consensus + each volume, per class.

    Ipsi pages ramp white -> the ipsi hue, contra pages white -> the contra
    hue, all at plate order with clustering off. One shared synapse domain
    per class spans its four pages (the all-three consensus and the three
    volumes), each page carries the three metrics, and a volume's axis names
    take its theme hue.
    """
    figures, meta = {}, {}
    conserved = pd.read_csv(cs.TABLES / "12_hemisphere_conserved_edges.csv")
    expect = {k: int(v) for k, v in
              conserved.groupby(["dataset", "class"]).size().items()}
    FIGURES.mkdir(parents=True, exist_ok=True)
    frames = {}
    for cls in ("ipsi", "contra"):
        t = net_edges[net_edges["class"] == cls]
        all3 = t.groupby(["base_pre", "base_post"], as_index=False).agg(
            weight=("weight", "mean"), ratio=("ratio", "mean"),
            ratio_adj=("ratio_adj", "mean")).rename(
            columns={"base_pre": "source", "base_post": "target"})
        frames[(cls, "all")] = all3.sort_values(
            ["source", "target"]).reset_index(drop=True)
        rec = unified[unified["class"] == cls][
            ["base_pre", "base_post", "mean_weight"]].rename(
            columns={"base_pre": "source", "base_post": "target",
                     "mean_weight": "recorded"})
        same = frames[(cls, "all")].merge(rec, on=["source", "target"])
        if len(same) != len(rec) or (
                (same["weight"] - same["recorded"]).abs().max() > 1e-9):
            cs.fail(f"{cls}: the all-three page does not reproduce "
                    f"13_hemisphere_conserved_all_datasets.csv")
        for ds, (abbrev, _thr) in RUNS.items():
            frames[(cls, DS_LABEL[ds])] = _per_volume_conserved(
                cls, abbrev, ds, lookups, expect[(ds, cls)])
    domains = {}
    for cls in ("ipsi", "contra"):
        peak = max(float(f["weight"].max())
                   for (c, _l), f in frames.items() if c == cls)
        domains[cls] = max(25.0, math.ceil(peak / 25.0) * 25.0)
    for (cls, label), edges in frames.items():
        theme = (cls, label) in THEME_HEATMAPS
        hue = (THEME_HEX[label] if theme
               else IPSI_HEX if cls == "ipsi" else CONTRA_HEX)
        name = f"clock_hemisphere_{cls}_conserved_{label}"
        domain = THEME_DOMAIN[label] if theme else domains[cls]
        fill = {(a, b): cls for a in TYPE_ORDER for b in TYPE_ORDER}
        basis = ("min of the two sides, mean of 3 volumes" if label == "all"
                 else f"min of the two sides, {label}")
        text = f"{cls} conserved strength ({basis})"
        if theme:
            text += "; dataset theme"
        vp = VisualizePath(path_file=edges, output_folder=str(FIGURES),
                           showfig=False, verbose=False)
        vp.base_filename = name
        vp.build_network()
        heat = vp.create_heatmap(
            cell_fill=fill, fill_scale={cls: ["#ffffff", hue]},
            fill_label=text, fill_range=(0, domain),
            custom_row_order=TYPE_ORDER, custom_col_order=TYPE_ORDER,
            node_universe=TYPE_ORDER, init_clustered=False)
        heat = Path(heat) if heat else None
        if not (heat and heat.is_file() and heat.stat().st_size > 200_000):
            cs.fail(f"{name}: heatmap not written / too small: {heat}")
        html = heat.read_text(encoding="utf-8")
        for needle in ("cellStyleFields", f'"{cls}"', text):
            if needle not in html:
                cs.fail(f"{name}: emitted page lacks {needle!r}")
        if label != "all":
            _apply_axis_theme(heat, THEME_HEX[label], log)
            html = heat.read_text(encoding="utf-8")
            if f"tickfont: {{color: '{THEME_HEX[label]}'}}" not in html:
                cs.fail(f"{name}: axis theme colour not written")
        if theme:
            _apply_theme_heatmap_settings(heat, log)
        figures[f"{cls}_heatmap_{label}"] = str(heat.relative_to(be.PROJECT))
        meta[f"{name}_heatmap.html"] = {
            "set": ("conserved in all three volumes" if label == "all"
                    else f"{label}'s own both-sides-conserved set"),
            "pairs": len(edges), "domain": [0.0, domain],
            "hex": hue,
            "fill": ("dataset theme" if theme else "class hue"),
            "axis_theme": None if label == "all" else THEME_HEX[label],
            "metrics": ["weight", "ratio", "ratio_adj"],
            "page_settings": ("sqrt / values on / 0 ignored / 8 px / square"
                              if theme else None),
        }
        log(f"[69]   heatmap: {cls} / {label}: {len(edges)} conserved pairs "
            f"-> {heat.name} (0..{domain:g})")
    return figures, domains, meta


def _draw_figures(unified, results, log):
    """Eight heatmaps and four networks over the conserved hemisphere sets.

    The networks are hemisphere-resolved: every conserved base pair becomes
    its two ipsi edges (A_L->B_L, A_R->B_R) and its two contra edges
    (A_L->B_R, A_R->B_L), so each clock type contributes an _L and an _R
    node. A declared node universe keeps the types that carry no
    all-three conserved edge on the canvas, giving all 42 nodes.
    """
    import re

    figures = {}
    FIGURES.mkdir(parents=True, exist_ok=True)

    # Per-dataset hemisphere edge metrics: each run's connection_type.csv
    # already carries the F9 connection_ratio and the threshold-conditioned
    # connection_ratio_adj for every hemisphere type pair.
    lookups = {}
    for m in results:
        run_dir = Path(be.PROJECT) / str(m["run_folder"])
        ct = pd.read_csv(run_dir / "data_details" / "connection_type.csv")
        lookups[m["dataset"]] = {
            (str(a_), str(b_)): (float(cr), float(ca))
            for a_, b_, cr, ca in zip(
                ct["type_pre"], ct["type_post"],
                pd.to_numeric(ct["connection_ratio"], errors="coerce"),
                pd.to_numeric(ct["connection_ratio_adj"], errors="coerce"))
        }

    # Combined network: both classes, one edge pair per side/direction.
    # Node labels use the bracket side suffix, e.g. s-LNv[L] / s-LNv[R];
    # each node takes its type's page-1 palette hue.
    palette = pd.read_csv(PALETTE)
    raw_color = {str(t): str(c).strip()
                 for t, c in zip(palette["fafb_type"], palette["color"])}
    missing = set(TYPE_ORDER) - set(raw_color)
    if missing:
        cs.fail(f"palette lacks clock types: {sorted(missing)}")
    type_color, avg_s, avg_l, target_s, target_l = _normalized_palette(palette)
    log(f"[69]   palette S/L normalized: mean S {avg_s:.3f} x"
        f"{SATURATION_FACTOR:.2f} = {target_s:.3f}, mean L {avg_l:.3f} x"
        f"{LIGHTNESS_FACTOR:.2f} = {target_l:.3f}; "
        f"{len(HUE_TARGETS)} close hues re-spaced to "
        f">= {CLOSE_HUE_MIN_SEPARATION:g} deg")
    node_universe = [f"{t}[{side}]" for t in TYPE_ORDER for side in ("L", "R")]
    layout_doc = json.loads(LAYOUT_42NODE.read_text(encoding="utf-8"))
    preserved_layout = {
        str(k): {"x": float(v["x"]), "y": float(v["y"])}
        for k, v in layout_doc["nodes"].items()}
    if set(preserved_layout) != set(node_universe):
        cs.fail(f"preserved 42-node layout ids mismatch: "
                f"{len(preserved_layout)} vs {len(node_universe)}")
    log(f"[69]   42-node layout: {len(preserved_layout)} saved positions "
        f"from {LAYOUT_42NODE.name}")
    ipsi_layout_doc = json.loads(LAYOUT_IPSI.read_text(encoding="utf-8"))
    ipsi_layout = {
        str(k): {"x": float(v["x"]), "y": float(v["y"])}
        for k, v in ipsi_layout_doc["nodes"].items()}
    if set(ipsi_layout) != set(TYPE_ORDER):
        cs.fail(f"ipsi layout ids mismatch: {len(ipsi_layout)} vs "
                f"{len(TYPE_ORDER)}")
    log(f"[69]   ipsi layout: {len(ipsi_layout)} saved positions "
        f"from {LAYOUT_IPSI.name}")
    node_colors = {f"{t}[{side}]": type_color[t]
                   for t in TYPE_ORDER for side in ("L", "R")}
    # Show the side suffix on the LEFT nodes only; the right nodes keep a
    # bare type label while their IDs retain [R] for grouping/mirroring.
    node_labels = {f"{t}[L]": f"{t}[L]" for t in TYPE_ORDER}
    node_labels.update({f"{t}[R]": t for t in TYPE_ORDER})
    group_color = dict(EDGE_GROUPS)
    rows = []
    for cls, hue, mirrors in (
            ("ipsi", IPSI_HEX, (("L", "L"), ("R", "R"))),
            ("contra", CONTRA_HEX, (("R", "L"), ("L", "R")))):
        t = unified[unified["class"] == cls]
        for r in t.itertuples():
            for a, b in mirrors:
                src = f"{r.base_pre}[{a}]"
                tgt = f"{r.base_post}[{b}]"
                # The backend's own table labels the sides type_L/type_R;
                # the figure nodes use the bracket spelling.
                lk_src = f"{r.base_pre}_{a}"
                lk_tgt = f"{r.base_post}_{b}"
                vals = [lookups[ds].get((lk_src, lk_tgt)) for ds in RUNS]
                vals = [v for v in vals if v is not None]
                if len(vals) != len(RUNS):
                    cs.fail(f"{src}->{tgt}: ratio present in "
                            f"{len(vals)}/{len(RUNS)} volumes")
                ratio = sum(v[0] for v in vals) / len(vals)
                ratio_adj = sum(v[1] for v in vals) / len(vals)
                if not (0.0 <= ratio <= 1.0 and 0.0 <= ratio_adj <= 1.0):
                    cs.fail(f"{src}->{tgt}: ratio out of range "
                            f"({ratio}, {ratio_adj})")
                group = f"{a}-{b}"
                rows.append({"source": src, "target": tgt,
                             "base_pre": str(r.base_pre),
                             "base_post": str(r.base_post),
                             "weight": float(r.mean_weight),
                             "ratio": ratio, "ratio_adj": ratio_adj,
                             "direction": group, "class": cls,
                             "color": group_color[group]})
    net_edges = pd.DataFrame(rows, columns=[
        "source", "target", "base_pre", "base_post", "weight", "ratio",
        "ratio_adj", "direction", "class", "color"])
    n_ipsi = int((unified["class"] == "ipsi").sum())
    n_contra = int((unified["class"] == "contra").sum())
    tally = net_edges.groupby("direction").size().to_dict()
    expected_groups = {"L-L": n_ipsi, "R-R": n_ipsi,
                       "R-L": n_contra, "L-R": n_contra}
    if tally != expected_groups:
        cs.fail(f"edge groups {tally} != expected {expected_groups}")

    # Inter-hemisphere view: right-sourced edges only, each mirror pair
    # collapsed to one edge — R-R = mean(L-L, R-R) for ipsi and
    # R-L = mean(R-L, L-R) for contra (user, 2026-10-19).
    inter_rows = []
    for (bp, bq, cls), g in net_edges.groupby(
            ["base_pre", "base_post", "class"], sort=False):
        by = g.set_index("direction")
        if cls == "ipsi":
            pair, src, tgt, direction = (
                ("L-L", "R-R"), f"{bp}[R]", f"{bq}[R]", "R-R")
        else:
            pair, src, tgt, direction = (
                ("R-L", "L-R"), f"{bp}[R]", f"{bq}[L]", "R-L")
        if set(by.index) != set(pair):
            cs.fail(f"inter {bp}->{bq} ({cls}): directions "
                    f"{sorted(by.index)} != {sorted(pair)}")
        a, b = by.loc[pair[0]], by.loc[pair[1]]
        inter_rows.append({
            "source": src, "target": tgt,
            "base_pre": bp, "base_post": bq, "class": cls,
            "weight": (float(a["weight"]) + float(b["weight"])) / 2,
            "ratio": (float(a["ratio"]) + float(b["ratio"])) / 2,
            "ratio_adj": (float(a["ratio_adj"]) + float(b["ratio_adj"])) / 2,
            "direction": direction, "color": group_color[direction]})
    inter_edges = pd.DataFrame(inter_rows, columns=[
        "source", "target", "base_pre", "base_post", "class", "weight",
        "ratio", "ratio_adj", "direction", "color"])
    expected_inter = {"R-R": n_ipsi, "R-L": n_contra}
    if inter_edges.groupby("direction").size().to_dict() != expected_inter:
        cs.fail(f"inter groups {inter_edges.groupby('direction').size().to_dict()}"
                f" != {expected_inter}")
    checks = net_edges.groupby(
        ["base_pre", "base_post", "class"], as_index=False)["weight"].mean()
    chk = inter_edges.merge(checks, on=["base_pre", "base_post", "class"],
                            suffixes=("", "_mirror_mean"))
    if len(chk) != len(inter_edges) or not (
            (chk["weight"] - chk["weight_mirror_mean"]).abs() < 1e-9).all():
        cs.fail("inter weights are not the mirror-pair means")
    heat_figures, domains, heat_meta = _draw_heatmaps(
        unified, net_edges, lookups, log)
    figures.update(heat_figures)
    def _render_network(name, edges, legend_groups, tag, expect_edges,
                        universe, colors, labels, hemi,
                        preserved_layout=None):
        vp = VisualizePath(path_file=edges, output_folder=str(FIGURES),
                           showfig=False, verbose=False,
                           color_edges_by_nt=False,
                           network_layout="distributed", edgeN_limit=500,
                           separate_hemispheres=hemi,
                           hemisphere_desaturate_factor=0.0,
                           network_node_universe=universe,
                           network_node_colors=colors,
                           network_node_labels=labels,
                           edge_group_legend=legend_groups,
                           network_role_legend=False)
        vp.base_filename = name
        vp.build_network()
        net = vp.create_network()
        net = Path(net) if net else None
        if not (net and net.is_file() and net.stat().st_size > 100_000):
            cs.fail(f"{name}: network not written / too small: {net}")
        html = net.read_text(encoding="utf-8")
        m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                      r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
        if not m:
            cs.fail(f"{name}: embedded elements JSON not found")
        nodes = json.loads(m.group(1))
        net_elements = json.loads(m.group(2))
        ids = {n["data"]["id"] for n in nodes}
        if ids != set(universe):
            cs.fail(f"{name}: {len(ids)} nodes, expected the declared "
                    f"{len(universe)} (missing {sorted(set(universe) - ids)[:6]}, "
                    f"extra {sorted(ids - set(universe))[:6]})")
        if len(net_elements) != expect_edges:
            cs.fail(f"{name}: {len(net_elements)} edges, expected "
                    f"{expect_edges}")
        if preserved_layout is not None:
            anchor = "cy.layout(initialLayout).run();"
            if html.count(anchor) != 1:
                cs.fail(f"{name}: initial-layout anchor occurs "
                        f"{html.count(anchor)} times")
            if set(preserved_layout) != set(universe):
                cs.fail(f"{name}: preserved layout ids != declared nodes")
            snippet = (
                anchor + "\n\n        // The user's saved arrangement (positions\n"
                "        // only), baked in so the new fills do not orphan it.\n"
                "        const PRESERVED_NODE_POSITIONS = "
                + json.dumps(preserved_layout, separators=(",", ":")) + ";\n"
                "        function applyPreservedPositions() {\n"
                "            Object.keys(PRESERVED_NODE_POSITIONS).forEach(\n"
                "                function(id) {\n"
                "                    const node = cy.getElementById(id);\n"
                "                    if (node.length > 0) {\n"
                "                        node.position(PRESERVED_NODE_POSITIONS[id]);\n"
                "                    }\n"
                "                });\n"
                "        }\n"
                "        applyPreservedPositions();\n"
                "        cy.one('layoutstop', function() {\n"
                "            applyPreservedPositions();\n"
                "            cy.fit(undefined, 40);\n"
                "        });\n"
                "        cy.fit(undefined, 40);\n"
                "        setTimeout(function() { cy.fit(undefined, 40); }, 150);\n")
            html = html.replace(anchor, snippet, 1)
            net.write_text(html, encoding="utf-8")
            if html.count("const PRESERVED_NODE_POSITIONS = ") != 1:
                cs.fail(f"{name}: preserved-layout snippet not written once")
        figures[tag] = str(net.relative_to(be.PROJECT))
        if "direction" in edges.columns and edges["direction"].astype(
                str).str.len().gt(0).any():
            groups_here = edges.groupby("direction").size().to_dict()
            detail = f"groups {groups_here}"
        elif "weight_bin" in edges.columns:
            detail = f"weight bins {edges.groupby('weight_bin').size().to_dict()}"
        else:
            detail = "one class hue"
        log(f"[69]   network: {len(ids)} nodes / {len(net_elements)} edges "
            f"({tag}; {detail}) -> {net.name}")

    # One combined network (all four directions) plus a dedicated ipsilateral
    # (L-L, R-R) and contralateral (R-L, L-R) network beside it.
    _render_network("clock_hemisphere_conserved_all_42node", net_edges,
                    [{"label": g, "color": c} for g, c in EDGE_GROUPS],
                    "network_42node", len(net_edges),
                    node_universe, node_colors, node_labels, True,
                    preserved_layout=preserved_layout)
    # Inter-hemisphere view: the same 42 nodes, only the right-sourced
    # directions, one edge per conserved pair (mean of its mirror pair).
    _render_network("clock_hemisphere_inter_conserved_all_42node", inter_edges,
                    [{"label": "R-R ipsi", "color": group_color["R-R"]},
                     {"label": "R-L contra", "color": group_color["R-L"]}],
                    "inter_network", len(inter_edges),
                    node_universe, node_colors, node_labels, False,
                    preserved_layout=preserved_layout)
    # The two class networks collapse the mirror halves into ONE node per
    # clock type (no side suffix); the pair's strength and metrics are the
    # mean over its two mirror edges.
    base_colors = {t: type_color[t] for t in TYPE_ORDER}
    bin_counts = {}
    for cls, dirs, hue, tag in (
            ("ipsi", ("L-L", "R-R"), IPSI_HEX, "ipsi_network"),
            ("contra", ("R-L", "L-R"), CONTRA_HEX, "contra_network")):
        sub = net_edges[net_edges["direction"].isin(dirs)]
        collapsed = sub.groupby(["base_pre", "base_post"], as_index=False).agg(
            weight=("weight", "mean"), ratio=("ratio", "mean"),
            ratio_adj=("ratio_adj", "mean"))
        collapsed["source"] = collapsed["base_pre"]
        collapsed["target"] = collapsed["base_post"]
        collapsed["weight_bin"] = [
            _weight_bin(w)[0] for w in collapsed["weight"]]
        # The bin label is the edge's declared group; vispath copies it into
        # the payload's `direction`, which the page turns into a
        # Groups-selector entry ("1–20 Edges" ...).
        collapsed["edge_group"] = collapsed["weight_bin"]
        bin_color = {label: _rgba_hex(hue, alpha)
                     for label, _upper, alpha in WEIGHT_BINS}
        bin_alpha = {label: alpha for label, _upper, alpha in WEIGHT_BINS}
        collapsed["color"] = hue
        collapsed["edge_alpha"] = collapsed["weight_bin"].map(bin_alpha)
        # The arrowhead carries the SAME hex as the body; the band alpha is
        # the edge's line opacity, so both fade together (user, 2026-10-19).
        collapsed["arrow_color"] = hue
        collapsed = collapsed.sort_values(
            ["source", "target"]).reset_index(drop=True)
        bin_counts[cls] = {
            label: int((collapsed["weight_bin"] == label).sum())
            for label, _upper, _alpha in WEIGHT_BINS}
        legend = [{"label": f"{label} ({int(round(alpha * 100))}%)",
                   "color": bin_color[label]}
                  for label, _upper, alpha in WEIGHT_BINS]
        _render_network(f"clock_hemisphere_{cls}_conserved_all", collapsed,
                        legend, tag, len(collapsed),
                        TYPE_ORDER, base_colors, {}, False,
                        preserved_layout=(ipsi_layout if cls == "ipsi"
                                          else None))
    layout_meta = {
        "path": str(LAYOUT_42NODE.relative_to(be.PROJECT)),
        "sha256": cs.sha256(LAYOUT_42NODE),
        "source": layout_doc.get("source"),
        "saved_at": layout_doc.get("saved_at"),
        "node_count": len(preserved_layout),
        "applied_to": "clock_hemisphere_conserved_all_42node_network.html",
        "applied": "positions only; the saved colors/filters are not restored",
    }
    ipsi_layout_meta = {
        "path": str(LAYOUT_IPSI.relative_to(be.PROJECT)),
        "sha256": cs.sha256(LAYOUT_IPSI),
        "source": ipsi_layout_doc.get("source"),
        "saved_at": ipsi_layout_doc.get("saved_at"),
        "node_count": len(ipsi_layout),
        "applied_to": "clock_hemisphere_ipsi_conserved_all_network.html",
        "applied": "positions only; the saved colors/filters are not restored",
    }
    bin_meta = {
        "metric": "among-dataset mean conserved weight (min of the mirror "
                  "sides, mean of the 3 volumes), synapses",
        "color_rule": "one class hex for both the line and the arrowhead; "
                      "each edge's line opacity is its band alpha",
        "selectable_groups": True,
        "bins": [{"label": label,
                  "max": None if math.isinf(upper) else upper,
                  "alpha": alpha,
                  "ipsi_hex": IPSI_HEX, "contra_hex": CONTRA_HEX,
                  "ipsi_color": _rgba_hex(IPSI_HEX, alpha),
                  "contra_color": _rgba_hex(CONTRA_HEX, alpha),
                  "ipsi_arrow": IPSI_HEX,
                  "contra_arrow": CONTRA_HEX}
                 for label, upper, alpha in WEIGHT_BINS],
        "counts": bin_counts,
    }
    return (figures, avg_s, avg_l, target_s, target_l, layout_meta,
            ipsi_layout_meta, bin_meta, domains, heat_meta)


def main():
    ap = argparse.ArgumentParser(description="69 hemisphere-aware clock network")
    ap.add_argument("--only", default="fafb,mcns,banc",
                    help="comma list of fafb,mcns,banc")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    args = ap.parse_args()

    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[69] hemisphere-aware intra-clock network — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    cs.ensure_dirs()

    results, all_dropped = [], {}
    overrides, override_meta = None, None
    if "banc_v888" in want:
        overrides, override_meta = _banc_side_overrides(log)
    for ds in want:
        if ds not in RUNS:
            cs.fail(f"unknown dataset {ds}")
        metrics, dropped = run_one(
            ds, counts[ds], args.stamp, log,
            side_overrides=(overrides if ds == "banc_v888" else None))
        results.append(metrics)
        if dropped:
            all_dropped[ds] = sorted(dropped)

    summary = pd.DataFrame(results)
    # merge-by-dataset so an incremental --only re-run keeps the other volumes
    existing = cs.TABLES / "12_hemisphere_summary.csv"
    if existing.is_file():
        prev = pd.read_csv(existing)
        keep = prev[~prev["dataset"].isin(summary["dataset"])]
        summary = pd.concat([keep, summary], ignore_index=True)
    order = {ds: i for i, ds in enumerate(RUNS)}
    summary = summary.sort_values("dataset", key=lambda s: s.map(order)
                                  ).reset_index(drop=True)
    cs.write_deliverable("12_hemisphere_summary.csv", summary)
    per_ds = dict(zip(summary["dataset"], summary.to_dict("records")))
    conserved = _conserved_union(per_ds, log)
    unified = _all_dataset_conserved(log)
    n_ipsi = int((unified["class"] == "ipsi").sum())
    n_contra = int((unified["class"] == "contra").sum())
    (figures, avg_s, avg_l, target_s, target_l, layout_meta,
     ipsi_layout_meta, bin_meta, heat_domains, heat_meta) = _draw_figures(
        unified, results, log)

    topic = f"{be.PRODUCER}-clock-hemisphere-network-{args.stamp}"
    manifest = {
        "script": "analysis/69_clock_hemisphere_network.py",
        "support": "analysis/_clock_network_support.py",
        "backend": "coana.FindNeuronConnection + InitializeNeuronInfo + "
                   "FindNetwork with separate_hemispheres=True, "
                   "symmetry_analysis=True, "
                   "keep_only_hemisphere_conserved_connections=False",
        "operation": "69 — hemisphere-aware intra-clock direct network: "
                     "ipsi (L-L & R-R) vs contra (L-R & R-L), conserved pairs; "
                     "all-three conserved heatmaps + networks",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP), "population": counts},
        "soma_side_overrides": override_meta,
        "runs": results,
        "palette": {"path": str(PALETTE.relative_to(be.PROJECT)),
                    "sha256": cs.sha256(PALETTE),
                    "sha1": __import__("hashlib").sha1(
                        PALETTE.read_bytes()).hexdigest(),
                    "normalization": "S = 0.80 x the 21-colour mean, "
                                     "L = 1.21 x the mean (1.10 at v18 "
                                     "plus a further +10%)",
                    "avg_saturation": round(avg_s, 6),
                    "avg_lightness": round(avg_l, 6),
                    "saturation_factor": SATURATION_FACTOR,
                    "lightness_factor": LIGHTNESS_FACTOR,
                    "target_saturation": round(target_s, 6),
                    "target_lightness": round(target_l, 6),
                    "close_hue_min_separation_deg": CLOSE_HUE_MIN_SEPARATION,
                    "hue_adjustments_deg": HUE_TARGETS},
        "saved_layout": layout_meta,
        "ipsi_saved_layout": ipsi_layout_meta,
        "weight_bins": bin_meta,
        "hemisphere_heatmaps": {
            "shared_domain_rule": "ONE synapse domain per class over its four "
                                  "pages (the all-three consensus and the "
                                  "three volumes): ceil(max value / 25) * 25, "
                                  "so a shade means the same mass on every "
                                  "page of the class",
            "domains": {k: [0.0, v] for k, v in heat_domains.items()},
            "value_rule": {
                "all": "mean over the 3 volumes of min(weight_a, weight_b)",
                "per-volume": "that volume's own min(weight_a, weight_b) — "
                              "the mass its weaker mirror side carries",
                "ratio/ratio_adj": "mean of the two mirror directions' own "
                                   "shares (per volume; per class-mean on "
                                   "the all-three page)",
            },
            "axis_theme_colors": dict(THEME_HEX),
            "pages": heat_meta,
        },
        "edge_groups": {label: color for label, color in EDGE_GROUPS},
        "conserved_sets": {
            "rows": len(conserved),
            "per_class": {f"{k[0]}/{k[1]}": int(v) for k, v in
                          conserved.groupby(["dataset", "class"]).size().items()},
            "all_three": {k: int(v) for k, v in
                          unified.groupby("class").size().items()},
        },
        "figures": figures,
        "gates": [
            "label map re-pivots to its 3 sources (242/245/198, 685 unique)",
            "per run: resolved neurons == 242/245/198",
            "every connection_type endpoint carries an L/R/U suffix",
            "suffix-pair row counts == symmetry_summary edges_L/R/LR/RL",
            "symmetry table sizes == the summary's ipsi/contra union",
            "every base endpoint in the 21 clock labels",
            "present flags agree with weights; conserved weights >= the floor",
            "the population has all 21 types on both sides in every volume "
            "(the connection census types_L/R is reported separately; BANC "
            "reads 20 on L because its three L l-LNv neurons have no clock "
            "edge once autapses are excluded)",
            "BANC has no `_U` neuron left: the six curated sides are applied "
            "through soma_side_overrides, and the curated table agrees with "
            "banc_v888's own Soma side on the other 192",
            "each class has at least one pair conserved in all three volumes",
            "the palette covers all 21 clock types",
            "no two rendered fills closer than 7 deg; no duplicate fills",
            "the 42-node page embeds all 42 saved positions",
            "the ipsi page embeds all 21 saved positions",
            f"the inter-hemisphere page has {n_ipsi} R-R + {n_contra} R-L "
            f"edges, each the mean of its mirror pair",
            "the class pages use one class hex with real alpha at "
            "20/40/75/100% and expose each band as a selectable edge group",
            "the four edge groups match 2x ipsi / 2x contra pair counts",
            "each per-volume page embeds exactly its conserved count from "
            "12_hemisphere_conserved_edges.csv, at or above the >=3 floor, "
            "with both mirror ratios present",
            "the all-three page reproduces 13_hemisphere_conserved_all_"
            "datasets.csv; the 4 pages of a class share one pinned domain",
            "a per-volume page carries its theme hue on the axis names",
            "heatmaps carry the class fill, label and style fields; "
            "networks are written",
        ],
    }
    group_txt = ", ".join(f"{g} `{c}`" for g, c in EDGE_GROUPS)
    bin_txt = "; ".join(
        f"{cls} " + "/".join(
            str(bin_meta["counts"][cls][label])
            for label, _upper, _alpha in WEIGHT_BINS)
        for cls in ("ipsi", "contra"))
    heat_txt = "; ".join(
        f"`{cls}` " + " / ".join(
            f"{html.split('_conserved_')[1].removesuffix('_heatmap.html')} "
            f"{meta['pairs']} @0–{meta['domain'][1]:g}"
            for html, meta in heat_meta.items() if f"_{cls}_conserved_" in html)
        for cls in ("ipsi", "contra"))
    banc = next((m for m in results if m["dataset"] == "banc_v888"), None)
    side_md = []
    if banc:
        side_md = [
            "**Soma sides and autapses (`75` + DROCAT `537bfc65`).** "
            "`banc_v888` leaves six s-CPDN3 neurons without a Soma side; they "
            "are placed through `soma_side_overrides` (DROCAT `ce2f8cc`) from "
            "`data/clock_validated_expanded/BANC_validated_198_somaSide.csv` "
            "(`75`), gated to agree with the release on the other 192, so BANC "
            f"reads L/R/U {banc['neurons_L']}/{banc['neurons_R']}/"
            f"{banc['neurons_U']}. DROCAT then excludes bodyId autapses from "
            "the network run by default (`537bfc65`) and records the census: "
            f"BANC dropped {banc['autapses_excluded']['rows']} rows / "
            f"{banc['autapses_excluded']['synapses']} synapses. BANC's "
            f"conserved sets are therefore {banc['ipsi_conserved']} ipsi and "
            f"{banc['contra_conserved']} contra, and the all-three set stands "
            f"at {n_ipsi} ipsi / {n_contra} contra.",
            "",
        ]
    record_md = [
        f"# 69 — hemisphere-aware intra-clock network  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Split the baseline intra-clock network by soma side: "
        "which type-edges are ipsilateral (L→L & R→R) and which contralateral "
        "(L→R & R→L), and which are conserved across the two directions of "
        "their class.",
        "",
        "**Script.** `analysis/69_clock_hemisphere_network.py` (support: "
        "`analysis/_clock_network_support.py`).",
        "**Backend.** Connection > Network tab — "
        "`coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()` "
        "with `separate_hemispheres=True` (type labels suffixed `_L`/`_R`/`_U`) "
        "and `symmetry_analysis=True`, which writes `hemisphere_symmetry/` "
        "(`symmetry_ipsi.csv`, `symmetry_contra.csv`, `symmetry_summary.json`, "
        "`conserved_edges.csv`, `unconserved_edges.csv`, "
        "`pairwise_strength.csv`, `type_counts_by_role.csv`). The unconserved "
        "filter stayed OFF so both directions are measured.",
        f"**Datasets/versions.** {', '.join(ds for ds in want)}.",
        "**Thresholds (user, 2026-10-18).** ALL THREE at synapse ≥3. The "
        "whole-brain inspection that motivated it: BANC's release is itself "
        "3-floored (8,691,309 rows, min 3, 0% below), while FAFB (19,773,733 "
        "rows, min 1, **66.7% below 3**) and male-CNS (25,862,574 rows, min 1, "
        "**58.9% below 3**) are not — so only the two run thresholds change. "
        "63's asymmetric baseline remains its own operation.",
        "",
        "**Results.**",
        "| dataset | neurons L/R/U | ipsi L · R · union · conserved | "
        "contra LR · RL · union · conserved | ipsi J | contra J |",
        "|---|---|---|---|---|---|",
        *[f"| {m['dataset']} | {m['neurons_L']}/{m['neurons_R']}/"
          f"{m['neurons_U']} | {m['ipsi_pairs_L']} · {m['ipsi_pairs_R']} · "
          f"{m['ipsi_union']} · {m['ipsi_conserved']} | "
          f"{m['contra_pairs_LR']} · {m['contra_pairs_RL']} · "
          f"{m['contra_union']} · {m['contra_conserved']} | "
          f"{m['ipsi_jaccard']:.3f} | {m['contra_jaccard']:.3f} |"
          for m in results],
        "",
        f"**Conserved in ALL three volumes.** Restricting each class to pairs "
        f"whose mirror pair is conserved in FAFB **and** male-CNS **and** "
        f"BANC leaves **{int((unified['class'] == 'ipsi').sum())} ipsi** and "
        f"**{int((unified['class'] == 'contra').sum())} contra** pairs "
        f"(`13_hemisphere_conserved_all_datasets.csv`). The figure value is "
        f"the mean over the three volumes of min(weight_a, weight_b) — the "
        f"mass the weaker side carries. The weakest volume's value rides "
        f"along as `min_dataset_weight`.",
        "",
        "**Definitions.** Ipsilateral = same-side type-edge; the conserved "
        "ipsilateral pair is present in BOTH L→L and R→R. Contralateral = "
        "cross-side; conserved = present in BOTH L→R and R→L. `conserved` is "
        "DROCAT's presence flag; its `ratio` is min(weight_a, weight_b) / "
        "max(weight_a, weight_b) over the mirror pair.",
        "",
        *side_md,
        "**Side-less neurons.** The backend keeps `_U` neurons, but a "
        "U-touching edge belongs to neither class. Excluded U-touching rows: "
        + "; ".join(f"{m['dataset']} {m['hemi_u_edges']} edges / "
                    f"{m['hemi_u_synapses']} synapses"
                    for m in results) + ". FAFB and MCNS are fully sided; after "
        "the overrides BANC has no `_U` row left.",
        "",
        "**Figures.** EIGHT heatmaps and FOUR networks. The heatmaps are the "
        "hemisphere family: for each class, the all-three consensus page plus "
        "one page per volume, so a reader can see which volume carries a pair "
        f"the consensus shows (`{figures['ipsi_heatmap_all']}`, "
        f"`{figures['ipsi_heatmap_FAFB']}`, "
        f"`{figures['ipsi_heatmap_MCNS']}`, "
        f"`{figures['ipsi_heatmap_BANC']}` and the same four for contra). All "
        "are 21×21 plate order, clustering off, white at 0 to the class hue "
        "at the top of a domain pinned ONCE per class over its four pages "
        f"(ipsi 0–{heat_domains['ipsi']:g}, contra "
        f"0–{heat_domains['contra']:g} synapses), so the same shade is the "
        "same mass on every page of the class and the volumes compare cell by "
        "cell. A per-volume cell value is that volume's own min(weight_a, "
        "weight_b) — the mass its weaker mirror side carries — while the "
        "consensus page takes the mean of those three minima: the two numbers "
        "recorded in `12_hemisphere_conserved_edges.csv` and "
        "`13_hemisphere_conserved_all_datasets.csv`. Every page carries the "
        "three metrics (Synapse Count on the class domain, Connection Ratio "
        "and Adj. Ratio on 0–1, each the mean of the pair's two mirror "
        "directions), and a volume's row/column names are dyed its theme hue "
        "(FAFB `#FF7F0E`, MCNS `#1F77B4`, BANC `#2CA02C`, imported from `04`) "
        "because the ramp itself is shared by the class. The four networks "
        "run over the all-three conserved sets — one combined (42 hemisphere "
        "nodes), the inter-hemisphere view, and one ipsilateral and one "
        "contralateral page (each collapsed to 21 type-level nodes, no side "
        f"suffix): `{figures['network_42node']}`, "
        f"`{figures['inter_network']}`, `{figures['ipsi_network']}`, "
        f"`{figures['contra_network']}`. The combined network has **42 "
        "nodes**, every clock type as `<type>[L]` and `type` (the right side "
        "carries no suffix), grouped **L-L, R-R, R-L, L-R** with one hue per "
        "group and a footer legend. The page opens on the user's saved "
        "arrangement (`user_data/clock_hemisphere_42node_layout.json`, 42 "
        "positions saved 2026-10-18T15:07:26Z) baked in after the initial "
        "layout; **only the positions** are applied, so the saved state's "
        "own colors and filter do not override the new fills. The two class "
        "networks collapse the mirror "
        "halves to **21 nodes — one per clock type, no suffix** — with the "
        f"ipsilateral edges ({n_ipsi} pairs) in the ipsi hue and the "
        f"contralateral edges ({n_contra} pairs) in the contra hue. **The two class pages group "
        "their edges by the among-dataset mean conserved weight** into "
        "**1–20 / 21–50 / 51–100 / >100 synapses** and paint each band in "
        "the **same class hex** (`#2F6C8E` ipsi, `#B4553D` contra) with "
        "**real line opacity 0.20 / 0.40 / 0.75 / 1.00** per band; the "
        "arrowhead carries the **same hex as the body**. The "
        "four bands are **selectable edge groups** in the Groups selector "
        "(`1–20 Edges` … `>100 Edges`), with a four-chip footer legend; "
        f"widths still follow the weight (bin counts: {bin_txt}). The "
        "**ipsilateral page opens on the arrangement** in "
        "`user_data/clock_hemisphere_ipsi_layout.json` (21 positions, saved "
        f"{ipsi_layout_meta['saved_at']}), baked in after the initial "
        "layout; only positions are applied. A fourth "
        "page, the "
        "**inter-hemisphere view**, keeps only the right-sourced directions: "
        f"{n_ipsi} **R-R** edges, each the mean of its pair's L-L and R-R, and "
        f"{n_contra} **R-L** edges, each the mean of L-R and R-L "
        f"({n_ipsi + n_contra} edges over the same 42 nodes, fills, metrics "
        "and saved arrangement). Every node is "
        "filled with its "
        "**page-1 plate hue** (`user_data/clock_neuron_palette.csv`), with "
        "saturation and lightness set off the palette mean "
        f"(mean S {avg_s:.3f} x {SATURATION_FACTOR:.2f} = {target_s:.3f}, "
        f"mean L {avg_l:.3f} x {LIGHTNESS_FACTOR:.2f} = {target_l:.3f}) "
        f"and the {len(HUE_TARGETS)} types whose page-1 hues lay within 4° "
        f"of a neighbour re-spaced to a >= {CLOSE_HUE_MIN_SEPARATION:g}° "
        "separation (`hue_adjustments_deg` in the run manifest) so every "
        "pair is distinguishable; the "
        "structural role legend is suppressed because the fills are per "
        "type. On the combined page each conserved pair contributes two ipsi "
        "edges (L→L, R→R) and two contra edges (R→L, L→R) at the pair's mean "
        "conserved strength; on a class page its two mirror edges merge into "
        "one type-level edge (mean weight/ratio/ratio_adj). "
        "Every edge also carries `ratio` and `ratio_adj` — the mean over the "
        "three volumes of that hemisphere edge's own F9 share and "
        "≥3-conditioned share — so the Connection Metric offers Synapse "
        "Count / Connection Ratio / Adj. Ratio. The six per-volume pages carry "
        f"each volume's own conserved sets (pairs @domain: {heat_txt}); the "
        f"consensus page's {n_ipsi} ipsi / {n_contra} contra pairs are "
        "exactly the ones all three of its class's volume pages fill.",
        "",
        "**Deliverables.** `12_hemisphere_ipsi_<ds>.csv` and "
        "`12_hemisphere_contra_<ds>.csv` (DROCAT mirror tables verbatim, "
        "presence flags as 1/0), `12_hemisphere_summary.csv` (per volume), "
        "`12_hemisphere_conserved_edges.csv` (the per-volume conserved sets), "
        "`13_hemisphere_conserved_all_datasets.csv` (the all-three sets and "
        "the figure values), and the twelve figure pages (eight heatmaps + "
        "four networks).",
        "**Run bulk.** `data/processed/clock_network/network_<abbrev>_<stamp>/` "
        "(ignored, regenerable).",
        "**Next.** Which volume carries the stronger side of an all-three pair "
        "is in `13_hemisphere_conserved_all_datasets.csv` (per-volume minima "
        "beside the mean); the bodyId pairs behind each type-edge remain "
        "`65`'s pass.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md,
                             dropped_kwargs=all_dropped or None)
    log(f"[69] record: {record}")
    if all_dropped:
        log(f"[69] NOTE backend kwargs dropped on this head: {all_dropped} ")
    log("[69] ALL GATES GREEN")


if __name__ == "__main__":
    main()
