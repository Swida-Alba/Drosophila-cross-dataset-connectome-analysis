#!/usr/bin/env python
"""199 — split-GAL4-only NB Find Lines table per clock type.

Question
    The previous per-type runs downloaded images for the top 10 lines of any
    library. The user now wants only split-GAL4 lines, top 30 per clock type,
    and an editable CSV table; the large image/PDF data from the previous run
    is to be deleted.

Method
    One `NeuronBridgeFinder.find_lines_batch` per type (FAFB bodyIds,
    `match_type='cds'`, region Brain, no image download). The per-bodyId
    `*_lines.csv` tables carry the FlyLight `library`; a line is kept when any
    library string contains `Split-GAL4` (Omnibus Broad / Drivers). The line
    summary is ranked by weighted score, split lines are re-ranked within the
    type, and the top 30 are flagged. No images are downloaded, so the run is
    small; the run folders are removed after the CSV tables are written.

Inputs
    data/clock_validated_32types/FAFB_validated_242_32types.csv
    data/clock_validated_32types/driver_lines/clock_32types_driver_lines.csv
    NeuronBridge v3_10_0 via DROCAT `src/neuronbridge_finder.py`

Outputs
    data/NB_clock-lines/clock_type_split_lines_all.csv
    data/NB_clock-lines/clock_type_split_lines_top30.csv
    data/NB_clock-lines/README.md
    data/NB_clock-lines/provenance.json
    working (deleted at end): data/processed/clock_driver_lines/nb_splitgal4_by_type/

Run
    python analysis/199_nb_splitgal4_table.py --workers 4
    python analysis/199_nb_splitgal4_table.py --keep-runs
"""
from __future__ import annotations

import argparse
import contextlib
import json
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
FINAL = TYPE_DIR / "driver_lines" / "clock_32types_driver_lines.csv"
BASE = be.PROCESSED / "clock_driver_lines" / "nb_splitgal4_by_type"
OUT = be.PROJECT / "data" / "NB_clock-lines"
DATASET = "flywire_FAFB_v783"


def _types() -> list[str]:
    return pd.read_csv(FINAL).type32.tolist()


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
        return {"type": type32, "status": "ok",
                "run": str(runs[-1].parent),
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
        s = s[s.library.str.contains("Split-GAL4", case=False, na=False)].copy()
        s = s.sort_values(["weighted_score", "line"], ascending=[False, True])
        s["rank_split"] = range(1, len(s) + 1)
        s["top30"] = s.rank_split <= 30
        s["keep"] = ""
        s["clock_type"] = type32
        s["n_queries"] = int((f.type32 == type32).sum())
        s["matched_cells"] = s.matched_bodyIds.fillna("").map(
            lambda x: 0 if not str(x) else len(str(x).split(",")))
        s["source_run"] = str(run)
        rows.append(s)
    cols = ["clock_type", "rank_split", "top30", "keep", "line", "library",
            "weighted_score", "coverage_ratio", "match_count", "matched_cells",
            "agg_mean_score", "agg_max_score", "rank_all", "n_queries",
            "matched_bodyIds", "source_run"]
    return pd.concat(rows, ignore_index=True)[cols]


def _readme(all_df: pd.DataFrame, top: pd.DataFrame, n_types: int) -> str:
    return f"""# NB clock-lines — split-GAL4 candidates per clock type

One row per split-GAL4 driver line per validated clock type, ranked by the
NeuronBridge Find Lines weighted score. No images are included; the run data
from the previous image pass was deleted.

## Source

- Script: `analysis/199_nb_splitgal4_table.py --workers 4` (DROCAT
  `e087fd53` clean; env `drocat-4.5.0`).
- Per-type run folders (deleted after this table was written):
  `data/processed/clock_driver_lines/nb_splitgal4_by_type/<type>/NB-find-lines_.../`.
- Queries: each type's FAFB bodyIds (`flywire_FAFB_v783`); `match_type='cds'`,
  region Brain, no image download.
- Split filter: the per-bodyId `*_lines.csv` `library` must contain
  `Split-GAL4` (`FlyLight Split-GAL4 Omnibus Broad` or
  `FlyLight Split-GAL4 Drivers`).

## Tables

- `clock_type_split_lines_all.csv` — **{len(all_df):,}** split-GAL4 lines across
  **{n_types}** clock types; every split line, ranked within its type.
- `clock_type_split_lines_top30.csv` — **{len(top):,}** rows: the top 30 split
  lines per type.

Columns: `clock_type, rank_split, top30, keep, line, library, weighted_score,
coverage_ratio, match_count, matched_cells, agg_mean_score, agg_max_score,
rank_all, n_queries, matched_bodyIds, source_run`.

- `rank_split` — rank among the type's split-GAL4 lines.
- `rank_all` — rank among all lines before the split filter (useful to see
  whether a split line is also a strong line overall).
- `top30` — TRUE for the first 30 split lines of the type.
- `keep` — **blank for editing**: write `TRUE`/`yes` for the lines to keep.
- `source_run` — the deleted working run folder; re-run `199` to regenerate.

## Counts

- Types: {n_types}; split lines per type:
  {', '.join(f"{t}:{n}" for t, n in all_df.clock_type.value_counts().reindex(all_df.clock_type.drop_duplicates()).items())}
- The previous image/PDF data (`data/processed/clock_driver_lines/nb_findlines_by_type/`
  and `data/NB_clock-lines/*.pdf`) was deleted per request; only the records and
  these tables are kept.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--keep-runs", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    types = [t.strip() for t in args.types.split(",") if t.strip()] or _types()
    recs = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, t, args.force): t for t in types}
        for i, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            recs[r["type"]] = r
            print(f"[199] {i}/{len(types)} {r['type']}: {r['status']}", flush=True)
    bad = [r for r in recs.values() if r["status"] not in ("ok", "cached")]
    if bad:
        raise SystemExit(f"[199] failed: {bad}")
    runs = {t: Path(recs[t]["run"]) for t in types}
    all_df = _table(types, runs)
    top = all_df[all_df.top30].copy()
    all_df.to_csv(OUT / "clock_type_split_lines_all.csv", index=False)
    top.to_csv(OUT / "clock_type_split_lines_top30.csv", index=False)
    (OUT / "README.md").write_text(_readme(all_df, top, len(types)))
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "dataset": DATASET,
        "parameters": {"match_type": "cds", "region": "Brain",
                       "download_images": None, "split_filter": "library contains Split-GAL4",
                       "top_n": 30, "sort_by": "max"},
        "types": types,
    }
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[199] {len(all_df):,} split lines, {len(top):,} top-30 rows")
    if not args.keep_runs:
        shutil.rmtree(BASE)
        print(f"[199] removed working runs {BASE}")


if __name__ == "__main__":
    main()
