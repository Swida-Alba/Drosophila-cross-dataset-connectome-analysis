#!/usr/bin/env python
"""215 — GAL4 (Gen1 R/VT) driver lines for a chosen subset of clock types.

Question
    Which plain GAL4 (Gen1 R/VT enhancer-trap) lines do NeuronBridge return for
    a given set of validated clock types? `199`/`200` covered split-GAL4 only;
    this pass covers the other half of the FlyLight driver space and stores it
    in its own folder.

Method
    One `NeuronBridgeFinder.find_lines_batch` per type over that type's FAFB
    bodyIds (`flywire_FAFB_v783`, `match_type='cds'`, region Brain, no image
    download). The per-bodyId `*_lines.csv` tables carry the NeuronBridge
    `library`. NB does NOT spell GAL4 in the Gen1 library names: the classic
    drivers match as `FlyLight Gen1 MCFO v1.1` / `FlyLight Annotator Gen1 MCFO
    v1.1`, while split lines match as `FlyLight Split-GAL4 Drivers` /
    `… Omnibus Broad`. A line is therefore kept when none of its libraries
    contains `Split-GAL4`, and `driver` is read from the line-name prefix
    (`R`/`VT` = Gen1 GAL4, `A` = LexA, other = other). Lines are ranked by
    weighted score within the type; the top 30 are flagged. Run folders are
    removed after the CSVs are written unless `--keep-runs`.

Inputs
    data/clock_validated_32types/FAFB_validated_242_32types.csv
    data/clock_validated_32types/driver_lines/clock_32types_driver_lines.csv

Outputs
    data/NB_clock-lines-gal4/clock_type_gal4_lines_all.csv
    data/NB_clock-lines-gal4/clock_type_gal4_lines_top30.csv
    data/NB_clock-lines-gal4/library_counts.csv
    data/NB_clock-lines-gal4/README.md
    data/NB_clock-lines-gal4/provenance.json
    working (deleted at end): data/processed/clock_driver_lines/nb_gal4_subset/

Run
    python analysis/215_nb_gal4_lines_subset.py --workers 4
    python analysis/215_nb_gal4_lines_subset.py --types DN1pE,s-CPDN3c1 --keep-runs
"""
from __future__ import annotations

import argparse
import contextlib
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
FINAL = TYPE_DIR / "driver_lines" / "clock_32types_driver_lines.csv"
BASE = be.PROCESSED / "clock_driver_lines" / "nb_gal4_subset"
OUT = be.PROJECT / "data" / "NB_clock-lines-gal4"
DATASET = "flywire_FAFB_v783"
DEFAULT_TYPES = ["s-CPDN3c1", "s-CPDN3c2", "s-CPDN3cd1", "s-CPDN3d1",
                 "s-CPDN3d2", "s-CPDN3d3", "DN1pE"]
TOP_N = 30


def _run_one(type32: str, force: bool) -> dict:
    out = BASE / type32
    out.mkdir(parents=True, exist_ok=True)
    f = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv",
                    dtype={"bodyId": str})
    ids = [int(x) for x in f[f.type32 == type32].bodyId]
    if not ids:
        return {"type": type32, "status": "no FAFB cells"}
    existing = sorted(out.glob("NB-find-lines_*/line_summary.csv"))
    if existing and not force:
        return {"type": type32, "status": "cached",
                "run": str(existing[-1].parent)}
    log = out / "run.log"
    t0 = time.time()
    try:
        from neuronbridge_finder import NeuronBridgeFinder
        nbf = NeuronBridgeFinder(verbose=False, region="Brain", max_workers=4)
        with open(log, "w") as fh, contextlib.redirect_stdout(fh), \
                contextlib.redirect_stderr(fh):
            nbf.find_lines_batch(
                queries=ids, dataset=DATASET, match_type="cds",
                output_dir=str(out), download_images=None,
                summary_format=None, sort_by="max",
                keep_per_match_csv=True,
            )
        runs = sorted(out.glob("NB-find-lines_*/line_summary.csv"))
        if not runs:
            return {"type": type32, "status": "no run folder"}
        return {"type": type32, "status": "ok", "run": str(runs[-1].parent),
                "elapsed_s": round(time.time() - t0, 1)}
    except Exception as exc:
        log.write_text(traceback.format_exc())
        return {"type": type32, "status": "error",
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.time() - t0, 1)}


def _line_libraries(run: Path) -> dict[str, str]:
    libs: dict[str, set[str]] = {}
    for p in run.glob("*_lines.csv"):
        d = pd.read_csv(p, usecols=["line", "library"])
        for line, lib in d.drop_duplicates().itertuples(index=False):
            libs.setdefault(line, set()).add(str(lib))
    return {k: " | ".join(sorted(v)) for k, v in libs.items()}


def _is_split(library: str) -> bool:
    return "split-gal4" in library.lower()


def _driver(line: str) -> str:
    m = re.match(r"([A-Za-z]+)", str(line))
    prefix = (m.group(1) if m else "").upper()
    if prefix in ("R", "VT"):
        return "GAL4"
    if prefix == "A":
        return "LexA"
    return prefix or "other"


def _table(types: list[str], runs: dict[str, Path]) -> pd.DataFrame:
    f = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv",
                    dtype={"bodyId": str})
    rows = []
    for type32 in types:
        run = runs[type32]
        s = pd.read_csv(run / "line_summary.csv").drop_duplicates("line")
        s["rank_all"] = s.weighted_score.rank(ascending=False,
                                              method="first").astype(int)
        libs = _line_libraries(run)
        s["library"] = s.line.map(lambda x: libs.get(x, ""))
        s = s[~s.library.map(_is_split)].copy()
        s["driver"] = s.line.map(_driver)
        s["clock_type"] = type32
        s["n_queries"] = int((f.type32 == type32).sum())
        s["matched_cells"] = s.matched_bodyIds.fillna("").map(
            lambda x: 0 if not str(x) else len(str(x).split(",")))
        s["source_run"] = str(run)
        s = s.sort_values(["weighted_score", "line"], ascending=[False, True])
        s["rank_gal4"] = range(1, len(s) + 1)
        s["top30"] = s.rank_gal4 <= TOP_N
        s["keep"] = ""
        rows.append(s)
    cols = ["clock_type", "driver", "rank_gal4", "top30", "keep", "line",
            "library", "weighted_score", "coverage_ratio", "match_count",
            "matched_cells", "agg_mean_score", "agg_max_score", "rank_all",
            "n_queries", "matched_bodyIds", "source_run"]
    return pd.concat(rows, ignore_index=True)[cols]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default=",".join(DEFAULT_TYPES))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--keep-runs", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    types = [t.strip() for t in args.types.split(",") if t.strip()]
    print(f"[215] {len(types)} types {types}; dataset {DATASET}; "
          f"cds match; region Brain; no images; top {TOP_N}")
    recs = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, t, args.force): t for t in types}
        for i, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            recs[r["type"]] = r
            print(f"[215] {i}/{len(types)} {r['type']}: {r['status']}", flush=True)
    bad = [r for r in recs.values() if r["status"] not in ("ok", "cached")]
    if bad:
        raise SystemExit(f"[215] failed: {bad}")
    runs = {t: Path(recs[t]["run"]) for t in types}
    all_df = _table(types, runs)
    top = all_df[all_df.top30].copy()
    libs = (all_df.groupby(["driver", "library"]).size()
            .rename("rows").reset_index().sort_values(["driver", "rows"],
                                                      ascending=[True, False]))
    all_df.to_csv(OUT / "clock_type_gal4_lines_all.csv", index=False)
    top.to_csv(OUT / "clock_type_gal4_lines_top30.csv", index=False)
    libs.to_csv(OUT / "library_counts.csv", index=False)
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "dataset": DATASET,
        "parameters": {"match_type": "cds", "region": "Brain",
                       "download_images": None,
                       "gal4_filter": "exclude lines whose libraries are all Split-GAL4",
                       "driver_from_line_prefix": True,
                       "top_n": TOP_N, "sort_by": "max"},
        "types": types,
    }
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[215] {len(all_df):,} non-split lines, {len(top):,} top-{TOP_N} rows")
    print(all_df.groupby(["clock_type", "driver"]).size().to_string())
    print(libs.to_string(index=False))
    if not args.keep_runs:
        shutil.rmtree(BASE)
        print(f"[215] removed working runs {BASE}")


if __name__ == "__main__":
    main()
