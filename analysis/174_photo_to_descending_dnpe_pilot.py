#!/usr/bin/env python
"""174 — photo→descending exact-type pilot (DNpe033/048), top-2000 per pair.

Pilot for the exact-DN-type strategy: targets are the common exact DNpe
labels (`DNpe033`, `DNpe048`), sources are the four FAFB/MCNS photo groups.
The mapping is the 2k type mapping (all DN types + 32 auxiliary clock
labels); the target list and scope are subset to those two DNpe types.  Typed lane,
top-2000 per pair, 1 %, common FAFB 5–9 hop scope.

Outputs
    data/processed/clock_network_32types_paths/photo_to_descending_2k_v1/
      pilot_dnpe/scope_<safe>.csv
      pilot_dnpe/runs/<safe>/parameters.txt
      pilot_dnpe/production/<safe>/route_paths_type.csv
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_2k_v1"
ALL_DNPE = False
PILOT = ROOT / "pilot_dnpe"
TARGETS = ["descending_DNpe::DNpe033", "descending_DNpe::DNpe048"]
PHOTO = ["R7", "R8", "R1-6", "HBeyelet"]

TOPK = 2000
THRESHOLD = 0.01


def log(*a):
    print("[172]", *a, flush=True)


def prepare(lab):
    safe = SAFES[lab]
    scope = pd.read_csv(
        ROOT / "scope" / "type" / f"scope_common_{safe}.csv")
    if ALL_DNPE:
        scope = scope[scope.target_type.str.startswith("descending_DNpe::")].copy()
        scope["max_hops"] = scope.max_hops.clip(lower=10)
        scope["status"] = "validation_cap"
    else:
        scope = scope[scope.target_type.isin(TARGETS)].copy()
    if scope.empty:
        cs32.fail(f"{lab}: no DNpe pilot scope rows")
    scope.to_csv(PILOT / f"scope_{safe}.csv", index=False)
    targets = sorted(scope.target_type.unique())
    mapping = ROOT / "mappings" / f"type_{safe}.json"
    if not mapping.is_file():
        cs32.fail(f"missing type mapping: {mapping}")
    run = PILOT / "runs" / safe
    out = PILOT / "production" / safe
    run.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        f"dataset: {'flywire_FAFB_v783' if lab == 'FAFB' else 'male-cns:v1.0'}",
        f"source neurons: {PHOTO!r}",
        f"target neurons: {targets!r}",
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
        "type walk cap: 50000000",
        "per pair scope: True",
        "scope lt mode: external",
        "scope pad: 1",
        "scope hard cap: 0",
        "scope discovery cap: 12",
        f"custom mapping file: {mapping}",
        f"scope table: {PILOT / f'scope_{safe}.csv'}",
    ]
    (run / "parameters.txt").write_text("\n".join(lines) + "\n")
    return safe, targets, run, out


def run(lab):
    safe, targets, run, out = prepare(lab)
    if (out / "route_paths_type.csv").is_file():
        log(f"skip {lab}: exists")
        return
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"), str(run),
        "--out", str(out), "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(THRESHOLD)),
        "--type-top-k", str(TOPK), "--type-walk-cap", "50000000",
        "--scope-pad", "1", "--scope-hard-cap", "0",
        "--scope-discovery-cap", "12", "--time-budget", "0",
        "--asked", "3", "--trigger", "photo-to-descending-dnpe-pilot",
        "--scope-lt-mode", "external",
        "--scope-table", str(PILOT / f"scope_{safe}.csv"),
    ]
    log(f"{lab}: {len(PHOTO)} sources x {len(targets)} targets")
    p = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    (out / "run.log").write_text(
        p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    if p.returncode != 0:
        cs32.fail(f"{lab}: run failed {p.returncode}; see {out}/run.log")


ALL_DNPE = False


def main():
    global ALL_DNPE, PILOT
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="FAFB,MCNS")
    ap.add_argument("--all-dnpe", action="store_true")
    args = ap.parse_args()
    ALL_DNPE = bool(args.all_dnpe)
    PILOT = ROOT / ("pilot_dnpe_all" if ALL_DNPE else "pilot_dnpe")
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    PILOT.mkdir(parents=True, exist_ok=True)
    for lab in only:
        run(lab)


if __name__ == "__main__":
    main()
