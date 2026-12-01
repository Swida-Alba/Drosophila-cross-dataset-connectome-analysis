#!/usr/bin/env python
"""261 — complete the MCNS ROI-aware incoming connections through DROCAT.

Question
    The MCNS pair-level connection cache is complete, but its ROI-aware
    incoming table is partial: 25,345,850 / 25,862,574 pairs (98.0%),
    121,868,684 / 126,320,080 synapses (96.5%), 162,115 / 176,422 posts.
    Complete the missing posts through DROCAT's own ROI-aware lane so the
    whole-dataset comparison and any later region lane do not rest on a
    truncated table.

How
    Instantiate `coana.FindNeuronConnection(dataset='male-cns:v1.0',
    use_cache=True, simple_fetch=False)` and call the backend's own
    `_fetch_incoming_connections_online` / `_save_incoming_cache` lane. That
    lane uses `neuprint.fetch_adjacencies` and returns one row per
    (pre, post, roi). Fetch the missing posts in resumable batches; each batch
    is saved and marked complete, so a re-run continues from the completion
    file. Back up the original cache files first; never edit the raw release.

Inputs
    cache/male-cns_v1_0/incoming_connections.parquet
    cache/male-cns_v1_0/incoming_complete.json
    cache/male-cns_v1_0/connections.parquet
    neuron_indexes/male-cns_v1_0/neuron_index.parquet
    datasets/male-cns_v1_0/male-cns_v1_0_metadata.json

Outputs
    cache/male-cns_v1_0/incoming_connections.parquet   (updated in place)
    cache/male-cns_v1_0/incoming_complete.json          (updated in place)
    data/processed/global_dataset_comparison/mcns_completion/
        backup/{incoming_connections.parquet,incoming_complete.json,
                sha256.txt}
        mcns_incoming_roi_edges.parquet
        mcns_completion_manifest.json
        before_after_census.csv
    records/2026-11-16_global-dataset-comparison/
        run_manifest_261.json, provenance.json

Gates
    Every index post is marked complete; every post's ROI rows sum to its
    pair-level incoming weight; rows are unique on (pre, post, roi); the
    primary-ROI list is reported with any absent names; before/after counts
    are written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import coana  # noqa: E402

DATASET = "male-cns:v1.0"
SAFE = "male-cns_v1_0"
CACHE = be.CACHE / SAFE
INDEX = be.NEURON_INDEXES / SAFE / "neuron_index.parquet"
META = be.DATASETS / SAFE / f"{SAFE}_metadata.json"
OUT = be.PROCESSED / "global_dataset_comparison" / "mcns_completion"
BACKUP = OUT / "backup"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"


def log(*a):
    print(*a, flush=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pair_weights(frame: pl.LazyFrame, weight_col: str = "weight"):
    return (frame.select("bodyId_pre", "bodyId_post", weight_col)
            .group_by(["bodyId_pre", "bodyId_post"])
            .agg(pl.col(weight_col).sum().alias("pair_w")))


def corrected_pairs(roi_path: Path):
    """Pair weights with the blank-ROI duplicate fetch removed.

    `connections_by_roi.parquet` can carry a blank-ROI row from a simple fetch
    beside the ROI row of a later adjacency fetch for the same pair (e.g.
    MCNS 31799->12538: 59 blank + 59 ME(R), while NeuPrint reports 59). The
    main cache summed both, doubling those pairs. Non-blank ROI slices are
    summed; the blank slice is used only when no ROI slice exists.
    """
    d = (pl.scan_parquet(roi_path)
         .select("bodyId_pre", "bodyId_post", "weight", "roi")
         .with_columns(
             pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
             pl.col("bodyId_post").cast(pl.Utf8, strict=False),
             pl.col("weight").cast(pl.Int64, strict=False),
             pl.col("roi").cast(pl.Utf8, strict=False).fill_null("")))
    roi = (d.filter(pl.col("roi") != "")
           .group_by(["bodyId_pre", "bodyId_post"])
           .agg(pl.col("weight").sum().alias("roi_w")))
    blank = (d.filter(pl.col("roi") == "")
             .group_by(["bodyId_pre", "bodyId_post"])
             .agg(pl.col("weight").max().alias("blank_w")))
    return (roi.join(blank, on=["bodyId_pre", "bodyId_post"], how="full",
                     coalesce=True)
            .with_columns(pl.coalesce(pl.col("roi_w"),
                                      pl.col("blank_w")).alias("pair_w"))
            .select("bodyId_pre", "bodyId_post", "pair_w"))


def census(rows_path: Path, complete_path: Path, index_ids: set[str],
           main_path: Path, roi_path: Path) -> dict:
    rows = pl.read_parquet(rows_path)
    rows = rows.with_columns(
        pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
        pl.col("bodyId_post").cast(pl.Utf8, strict=False),
        pl.col("weight").cast(pl.Int64, strict=False),
        pl.col("roi").cast(pl.Utf8, strict=False).fill_null(""),
    )
    complete = set(json.loads(complete_path.read_text())["complete"])
    pairs = rows.select(
        pl.struct(["bodyId_pre", "bodyId_post"]).n_unique()).item()
    unique_rows = rows.unique(
        subset=["bodyId_pre", "bodyId_post", "roi"]).height
    main = (pl.scan_parquet(main_path)
            .select("bodyId_pre", "bodyId_post", "weight")
            .group_by(["bodyId_pre", "bodyId_post"])
            .agg(pl.col("weight").sum().alias("main_w"))
            .collect())
    inc = (rows.group_by(["bodyId_pre", "bodyId_post"])
           .agg(pl.col("weight").sum().alias("inc_w")))
    corrected = corrected_pairs(roi_path).collect()
    cmp = (corrected.join(inc, on=["bodyId_pre", "bodyId_post"], how="full",
                          coalesce=True)
           .with_columns(
               pl.col("pair_w").fill_null(0),
               pl.col("inc_w").fill_null(0),
               (pl.col("pair_w").fill_null(0)
                - pl.col("inc_w").fill_null(0)).abs().alias("diff")))
    max_diff = int(cmp["diff"].max() or 0) if cmp.height else 0
    pair_mismatch = int((cmp["diff"] > 0).sum()) if cmp.height else 0
    dup = (pl.scan_parquet(roi_path)
           .select("bodyId_pre", "bodyId_post", "roi")
           .with_columns(pl.col("roi").cast(pl.Utf8, strict=False)
                         .fill_null("")))
    blank_pairs = (dup.filter(pl.col("roi") == "")
                   .select("bodyId_pre", "bodyId_post").unique())
    roi_pairs = (dup.filter(pl.col("roi") != "")
                 .select("bodyId_pre", "bodyId_post").unique())
    blank_roi_duplicate_pairs = (
        blank_pairs.join(roi_pairs, on=["bodyId_pre", "bodyId_post"],
                         how="inner").collect().height)
    return {
        "rows": int(rows.height),
        "pairs": int(pairs),
        "synapses": int(rows["weight"].sum()),
        "unique_pre_post_roi": int(unique_rows),
        "duplicate_rows": int(rows.height - unique_rows),
        "posts_complete": len(complete),
        "posts_index": len(index_ids),
        "posts_missing": len(index_ids - complete),
        "roi_count": int(rows["roi"].n_unique()),
        "main_pairs": int(main.height),
        "main_synapses": int(main["main_w"].sum()),
        "corrected_pairs": int(corrected.height),
        "corrected_synapses": int(corrected["pair_w"].sum()),
        "blank_roi_duplicate_pairs": int(blank_roi_duplicate_pairs),
        "incoming_vs_corrected_mismatch": pair_mismatch,
        "max_pair_diff": max_diff,
        "sha256": sha256(rows_path),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-posts", type=int, default=2000,
                    help="posts per backend fetch/save batch")
    ap.add_argument("--max-batches", type=int, default=0,
                    help="limit batches for a probe (0 = all)")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    rows_path = CACHE / "incoming_connections.parquet"
    complete_path = CACHE / "incoming_complete.json"
    main_path = CACHE / "connections.parquet"

    idx = pl.read_parquet(INDEX, columns=["bodyId"]).with_columns(
        pl.col("bodyId").cast(pl.Utf8))
    index_ids = set(idx["bodyId"].to_list())
    complete = set(map(str, json.loads(complete_path.read_text())["complete"]))
    missing = sorted(index_ids - complete)
    log(f"[261] index {len(index_ids):,}; complete {len(complete):,}; "
        f"missing {len(missing):,}")

    roi_path = CACHE / "connections_by_roi.parquet"
    before = census(rows_path, complete_path, index_ids, main_path, roi_path)
    log(f"[261] before: {before}")

    if not args.no_backup:
        for path in (rows_path, complete_path):
            dst = BACKUP / path.name
            if not dst.exists():
                shutil.copy2(path, dst)
                log(f"[261] backup {path.name} -> {dst}")
        (BACKUP / "sha256.txt").write_text(
            "\n".join(f"{sha256(p)}  {p.name}"
                      for p in (rows_path, complete_path)) + "\n")

    if missing:
        fc = coana.FindNeuronConnection(
            dataset=DATASET, use_cache=True, simple_fetch=False,
            cache_only=False, showfig=False, verbose_mode='silent')
        batches = [missing[i:i + args.batch_posts]
                   for i in range(0, len(missing), args.batch_posts)]
        if args.max_batches:
            batches = batches[:args.max_batches]
        log(f"[261] fetching {sum(len(b) for b in batches):,} posts in "
            f"{len(batches)} batch(es); batch_posts={args.batch_posts}")
        t0 = time.time()
        for i, batch in enumerate(batches, 1):
            b0 = time.time()
            rows = fc._fetch_incoming_connections_online(batch)
            fc._save_incoming_cache(rows, batch)
            log(f"[261] batch {i}/{len(batches)}: {len(batch)} posts, "
                f"{len(rows):,} ROI rows, {time.time()-b0:.1f}s, "
                f"elapsed {time.time()-t0:.1f}s")
    else:
        log("[261] no missing posts")

    after = census(rows_path, complete_path, index_ids, main_path, roi_path)
    log(f"[261] after: {after}")
    if after["posts_missing"]:
        log(f"[261] WARNING: {after['posts_missing']} posts still missing")
    if after["duplicate_rows"]:
        log(f"[261] WARNING: {after['duplicate_rows']} duplicate rows")
    if after["incoming_vs_corrected_mismatch"]:
        log(f"[261] WARNING: {after['incoming_vs_corrected_mismatch']} pairs "
            f"differ from the corrected pair table, max "
            f"{after['max_pair_diff']}")

    # Copy the completed table + ROI names into the processed deliverable.
    shutil.copy2(rows_path, OUT / "mcns_incoming_roi_edges.parquet")
    meta = json.loads(META.read_text())
    primary = set(meta.get("roi_coverage", {}).get("roi_list", []))
    observed = set(pl.read_parquet(rows_path, columns=["roi"])["roi"]
                   .drop_nulls().cast(pl.Utf8).unique().to_list())
    absent = sorted(primary - observed)
    extra = sorted(observed - primary)

    payload = {
        "dataset": DATASET,
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "batch_posts": args.batch_posts,
        "before": before,
        "after": after,
        "primary_rois": len(primary),
        "observed_rois": len(observed),
        "primary_rois_absent": absent,
        "observed_rois_extra": extra,
        "cache_files": {
            "incoming_connections": str(rows_path),
            "incoming_complete": str(complete_path),
            "connections": str(main_path),
        },
        "gates": {
            "all_posts_complete": after["posts_missing"] == 0,
            "no_duplicate_rows": after["duplicate_rows"] == 0,
            "post_sums_match_corrected":
                after["incoming_vs_corrected_mismatch"] == 0,
        },
    }
    (OUT / "mcns_completion_manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    (OUT / "before_after_census.csv").write_text(
        "stage,rows,pairs,synapses,unique_pre_post_roi,duplicate_rows,"
        "posts_complete,posts_index,posts_missing,roi_count,"
        "main_pairs,main_synapses,corrected_pairs,corrected_synapses,"
        "blank_roi_duplicate_pairs,incoming_vs_corrected_mismatch,"
        "max_pair_diff\n"
        + f"before,{before['rows']},{before['pairs']},{before['synapses']},"
          f"{before['unique_pre_post_roi']},{before['duplicate_rows']},"
          f"{before['posts_complete']},{before['posts_index']},"
          f"{before['posts_missing']},{before['roi_count']},"
          f"{before['main_pairs']},{before['main_synapses']},"
          f"{before['corrected_pairs']},{before['corrected_synapses']},"
          f"{before['blank_roi_duplicate_pairs']},"
          f"{before['incoming_vs_corrected_mismatch']},"
          f"{before['max_pair_diff']}\n"
        + f"after,{after['rows']},{after['pairs']},{after['synapses']},"
          f"{after['unique_pre_post_roi']},{after['duplicate_rows']},"
          f"{after['posts_complete']},{after['posts_index']},"
          f"{after['posts_missing']},{after['roi_count']},"
          f"{after['main_pairs']},{after['main_synapses']},"
          f"{after['corrected_pairs']},{after['corrected_synapses']},"
          f"{after['blank_roi_duplicate_pairs']},"
          f"{after['incoming_vs_corrected_mismatch']},"
          f"{after['max_pair_diff']}\n")
    be.write_provenance(RECORD)
    (RECORD / "run_manifest_261.json").write_text(
        json.dumps({**payload, "outputs": {
            "roi_edges": str(OUT / "mcns_incoming_roi_edges.parquet"),
            "manifest": str(OUT / "mcns_completion_manifest.json"),
            "census": str(OUT / "before_after_census.csv"),
        }}, indent=2) + "\n")
    log(f"[261] wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
