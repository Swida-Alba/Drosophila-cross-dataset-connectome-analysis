#!/usr/bin/env python
"""175 — batched exact-DN-type photo→descending pathfinding.

The single 12-hop / top-2000 all-type run hit DROCAT's 50M type-walk cap
after HBeyelet and returned a partial table.  This runner splits the same
contract by **source × DN family × 10 target types**, so each run has a
small walk universe, then merges the accepted paths.

Contract per batch is unchanged: typed lane, 12-hop per-pair scope,
top-2000 per pair, 1 % realized gate, ≥3 synapses, simple revisits,
32 clock labels as auxiliary mapping groups.

Outputs
    data/processed/clock_network_32types_paths/photo_to_descending_2k_v1/
      type_batched/<safe>/jobs/<source>__<family>__<idx>/
      type_batched/<safe>/route_paths_type.csv
      type_batched/<safe>/route_topk_pairs.csv
      type_batched/<safe>/batch_manifest.csv
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_2k_v1"
BATCH = ROOT / "type_batched"
PHOTO = ["R7", "R8", "R1-6", "HBeyelet"]
FAMILIES = ["DNc", "DNd", "DN_other", "DNg", "DNge", "DNp", "DNpe"]
CHUNK = 10
TOPK = 2000
WALK_CAP = 50_000_000
THRESHOLD = 0.01


def log(*a):
    print("[175]", *a, flush=True)


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield i // n, seq[i:i + n]


def jobs_for(lab):
    safe = SAFES[lab]
    scope_path = ROOT / "scope" / "type" / f"scope_common_{safe}.csv"
    scope = pd.read_csv(scope_path)
    out = []
    for family in FAMILIES:
        prefix = f"descending_{family}::"
        targets = sorted({
            x for x in scope.target_type.astype(str).unique()
            if x.startswith(prefix)})
        for idx, chunk in chunks(targets, CHUNK):
            for source in PHOTO:
                out.append({
                    "lab": lab, "safe": safe, "source": source,
                    "family": family, "idx": idx, "targets": chunk,
                })
    return out


def write_batch(job):
    safe = job["safe"]
    tag = f"{job['source']}__{job['family']}__{job['idx']:02d}"
    run = BATCH / safe / "jobs" / tag / "run"
    out = BATCH / safe / "jobs" / tag / "out"
    run.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    scope_all = pd.read_csv(
        ROOT / "scope" / "type" / f"scope_common_{safe}.csv")
    sub = scope_all[
        (scope_all.source_type == job["source"])
        & scope_all.target_type.isin(job["targets"])].copy()
    if len(sub) != len(job["targets"]):
        cs32.fail(f"{safe}/{tag}: scope subset {len(sub)} != "
                  f"{len(job['targets'])} targets")
    sub.to_csv(run.parent / "scope.csv", index=False)
    mapping = ROOT / "mappings" / f"type_{safe}.json"
    lines = [
        f"dataset: {'flywire_FAFB_v783' if job['lab'] == 'FAFB' else 'male-cns:v1.0'}",
        f"source neurons: {[job['source']]!r}",
        f"target neurons: {job['targets']!r}",
        "min synapse number: 3",
        "max interlayer: 3",
        "path_mode: all",
        "type_pruned: True",
        "type prune basis: ratio_adj",
        f"type min ratio adj: {THRESHOLD}",
        "type min synapse: 0",
        "type min wmax: 0",
        f"type top k: {TOPK}",
        "type revisit policy: simple",
        f"type walk cap: {WALK_CAP}",
        "per pair scope: True",
        "scope lt mode: external",
        "scope pad: 1",
        "scope hard cap: 0",
        "scope discovery cap: 12",
        f"custom mapping file: {mapping}",
        f"scope table: {run.parent / 'scope.csv'}",
    ]
    (run / "parameters.txt").write_text("\n".join(lines) + "\n")
    return run, out


def run_job(job):
    run, out = write_batch(job)
    if (out / "route_paths_type.csv").is_file():
        return job, "skip", 0
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"), str(run),
        "--out", str(out), "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(THRESHOLD)),
        "--type-top-k", str(TOPK), "--type-walk-cap", str(WALK_CAP),
        "--scope-pad", "1", "--scope-hard-cap", "0",
        "--scope-discovery-cap", "12", "--time-budget", "0",
        "--asked", "3", "--trigger", "photo-to-descending-type-batch",
        "--scope-lt-mode", "external",
        "--scope-table", str(run.parent / "scope.csv"),
    ]
    t0 = time.monotonic()
    p = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    dt = time.monotonic() - t0
    (out / "run.log").write_text(
        p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    return job, ("ok" if p.returncode == 0 else f"fail:{p.returncode}"), dt


def merge(lab):
    safe = SAFES[lab]
    base = BATCH / safe
    files = sorted(base.glob("jobs/*/out/route_paths_type.csv"))
    tables = []
    for f in files:
        d = pd.read_csv(f, dtype={"path": str})
        if not d.empty:
            tables.append(d)
    if not tables:
        cs32.fail(f"{lab}: no batch path tables")
    allp = (pd.concat(tables, ignore_index=True)
            .drop_duplicates("path")
            .sort_values("path"))
    allp.to_csv(base / "route_paths_type.csv", index=False)
    tk = []
    for f in sorted(base.glob("jobs/*/out/route_topk_pairs.csv")):
        d = pd.read_csv(f)
        d["batch"] = f.parent.parent.name
        tk.append(d)
    if tk:
        pd.concat(tk, ignore_index=True).to_csv(
            base / "route_topk_pairs.csv", index=False)
    manifest = []
    for f in sorted(base.glob("jobs/*/out/route_paths_type.csv")):
        tag = f.parent.parent.name
        d = pd.read_csv(f, dtype={"path": str})
        source = tag.split("__")[0]
        family = tag.split("__")[1]
        manifest.append({
            "batch": tag, "source_type": source, "family": family,
            "paths": len(d),
            "targets": d.path.str.split("->").str[-1].nunique(),
        })
    pd.DataFrame(manifest).to_csv(base / "batch_manifest.csv", index=False)
    return allp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="FAFB,MCNS")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    BATCH.mkdir(parents=True, exist_ok=True)
    jobs = []
    for lab in only:
        jobs.extend(jobs_for(lab))
    log(f"jobs {len(jobs)}; workers {args.workers}; "
        f"chunk {CHUNK}; top-k {TOPK}; walk cap {WALK_CAP}")
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_job, j): j for j in jobs}
        for k, fut in enumerate(as_completed(futs), 1):
            j = futs[fut]
            try:
                j, status, dt = fut.result()
            except Exception as exc:  # noqa: BLE001
                status, dt = f"fail:{exc}", 0
            results.append((j, status, dt))
            if k % 10 == 0 or str(status).startswith("fail"):
                log(f"{k}/{len(jobs)} {j['safe']} {j['source']} "
                    f"{j['family']} {j['idx']} {status} {dt:.0f}s")
    fails = [r for r in results if str(r[1]).startswith("fail")]
    if fails:
        pd.DataFrame([{"safe": r[0]["safe"], "source": r[0]["source"],
                       "family": r[0]["family"], "idx": r[0]["idx"],
                       "status": r[1]} for r in fails]).to_csv(
            BATCH / "batch_failures.csv", index=False)
        log(f"WARNING {len(fails)} batch failures; see batch_failures.csv")
    for lab in only:
        allp = merge(lab)
        log(f"{lab}: merged {len(allp):,} paths / "
            f"{allp.path.str.split('->').str[-1].nunique()} targets / "
            f"{allp.path.str.split('->').str[0].nunique()} sources")


if __name__ == "__main__":
    main()
