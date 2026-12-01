"""276 — bilateral edge share per module and threshold.

Question
    For each module at every synapse or connection-ratio threshold, what
    fraction of its type-level edges are shared by left- and right-soma
    presynaptic neurons? A shared edge has at least one known L and one known R
    presynaptic bodyId; unknown-side-only edges count in the denominator but
    not as shared.  This fraction is the *bilateral edge share*, not a
    left/right balance: 0.5 has no special meaning.

Inputs
    data/processed/sub_brain_regional/module_sweeps_<volume>.parquet (273)
    neuron indexes for presynaptic soma side
Outputs
    data/sub_brain_regional/tables/18_module_symmetry_ratio.csv
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_276.json

The share is count-based, not weight-based: n_shared / n_type_edges. The
"ALL" row pools the seven modules' counts (modules are disjoint by type).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
OUT = be.PROJECT / "data" / "sub_brain_regional"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"


def load_273():
    spec = importlib.util.spec_from_file_location(
        "m273", Path(__file__).with_name("273_module_user_selection_figures.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol: str) -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]])
    return (d.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("side_raw"))
        .with_columns(
            pl.when(pl.col("side_raw").is_in(["left", "L"])).then(pl.lit("L"))
            .when(pl.col("side_raw").is_in(["right", "R"])).then(pl.lit("R"))
            .otherwise(pl.lit("U")).alias("pre_side"))
        .select("bodyId", "pre_side"))


def counts(g: pl.DataFrame) -> pl.DataFrame:
    g = g.with_columns(
        (pl.col("has_L") & pl.col("has_R")).alias("shared"),
        (pl.col("has_L") & ~pl.col("has_R")).alias("l_only"),
        (~pl.col("has_L") & pl.col("has_R")).alias("r_only"),
        (~pl.col("has_L") & ~pl.col("has_R")).alias("unknown_only"))
    return g.group_by("module_pre").agg(
        pl.len().alias("n_type_edges"),
        pl.col("shared").sum().alias("n_shared"),
        pl.col("l_only").sum().alias("n_left_only"),
        pl.col("r_only").sum().alias("n_right_only"),
        pl.col("unknown_only").sum().alias("n_unknown_only"),
    )


def row(vol, module, axis, threshold, c):
    return {
        "volume": vol, "module": module, "axis": axis,
        "threshold": int(threshold),
        "n_type_edges": int(c["n_type_edges"]),
        "n_shared": int(c["n_shared"]),
        "n_left_only": int(c["n_left_only"]),
        "n_right_only": int(c["n_right_only"]),
        "n_unknown_only": int(c["n_unknown_only"]),
        "bilateral_edge_share": (
            float(c["n_shared"]) / float(c["n_type_edges"])
            if c["n_type_edges"] else None),
    }


def emit(rows, vol, axis, threshold, c):
    total = {
        "n_type_edges": sum(int(x["n_type_edges"]) for x in c),
        "n_shared": sum(int(x["n_shared"]) for x in c),
        "n_left_only": sum(int(x["n_left_only"]) for x in c),
        "n_right_only": sum(int(x["n_right_only"]) for x in c),
        "n_unknown_only": sum(int(x["n_unknown_only"]) for x in c),
    }
    by_module = {x["module_pre"]: x for x in c}
    for mod in MODULES:
        z = by_module.get(mod, {
            "n_type_edges": 0, "n_shared": 0, "n_left_only": 0,
            "n_right_only": 0, "n_unknown_only": 0})
        rows.append(row(vol, mod, axis, threshold, z))
    rows.append(row(vol, "ALL", axis, threshold, total))


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    m273 = load_273()
    rows = []
    for vol in VOLS:
        print(f"[276] {vol}")
        x = m273.build_edges(vol)
        s = side_frame(vol)
        x = (x.join(s.rename({"bodyId": "bodyId_pre"}),
                    on="bodyId_pre", how="left")
             .with_columns(pl.col("pre_side").fill_null("U")))
        # Synapse axis: re-prune bodyId edges at every t.
        for t in FLOORS:
            g = (x.filter(pl.col("weight") >= t)
                 .group_by(["module_pre", "key_pre", "key_post"])
                 .agg(
                     pl.col("weight").sum().alias("weight"),
                     (pl.col("pre_side") == "L").any().alias("has_L"),
                     (pl.col("pre_side") == "R").any().alias("has_R")))
            emit(rows, vol, "synapse", t, counts(g).to_dicts())
        # Ratio axis: the 273 base is the t=3 type-edge set.
        base = (x.filter(pl.col("weight") >= 3)
                .group_by(["module_pre", "key_pre", "key_post"])
                .agg(
                    pl.col("weight").sum().alias("weight"),
                    (pl.col("pre_side") == "L").any().alias("has_L"),
                    (pl.col("pre_side") == "R").any().alias("has_R")))
        den = (x.filter(pl.col("weight") >= 3)
               .group_by("key_post")
               .agg(pl.col("weight").sum().alias("den")))
        base = (base.join(den, on="key_post", how="left")
                .with_columns((pl.col("weight") / pl.col("den")).alias("ratio")))
        for bp in RATIOS_BP:
            g = base.filter(pl.col("ratio") >= bp / 1000)
            emit(rows, vol, "ratio", bp, counts(g).to_dicts())
        print(f"[276] {vol}: {len(rows)} rows")

    df = pl.DataFrame(rows)
    df.write_csv(TABLES / "18_module_symmetry_ratio.csv")
    gate = {
        "rows": df.height,
        "axes": {a: df.filter(pl.col("axis") == a).height
                 for a in ("synapse", "ratio")},
        "counts_sum": bool((df["n_shared"] + df["n_left_only"] +
                            df["n_right_only"] + df["n_unknown_only"]
                            == df["n_type_edges"]).all()),
        "share_in_0_1": bool(((df["bilateral_edge_share"] >= 0) &
                              (df["bilateral_edge_share"] <= 1)).all()),
        "all_pooled": True,
    }
    for v in VOLS:
        for a in ("synapse", "ratio"):
            allr = (df.filter((pl.col("volume") == v) & (pl.col("axis") == a)
                              & (pl.col("module") == "ALL"))
                    .select("threshold", "bilateral_edge_share"))
            sums = (df.filter((pl.col("volume") == v) & (pl.col("axis") == a)
                              & (pl.col("module") != "ALL"))
                    .group_by("threshold")
                    .agg(pl.col("n_shared").sum().alias("n_shared"),
                         pl.col("n_type_edges").sum().alias("n_type_edges")))
            joined = allr.join(sums, on="threshold", how="inner")
            for r in joined.iter_rows(named=True):
                if not r["n_type_edges"]:
                    continue
                if abs(float(r["bilateral_edge_share"])
                       - float(r["n_shared"]) / float(r["n_type_edges"])) >= 1e-12:
                    gate["all_pooled"] = False
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/276_module_symmetry_ratio.py",
        "definition": "bilateral_edge_share = n_shared / n_type_edges; shared "
                      "= type edge with both L and R presynaptic bodyIds; "
                      "unknown-only stays in denominator",
        "outputs": [str(TABLES / "18_module_symmetry_ratio.csv")],
        "gates": gate,
    }
    (RECORD / "run_manifest_276.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    print(f"[276] wrote {TABLES / '18_module_symmetry_ratio.csv'}")
    print(f"[276] gates {gate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
