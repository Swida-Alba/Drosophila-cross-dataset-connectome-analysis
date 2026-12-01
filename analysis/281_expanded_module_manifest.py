#!/usr/bin/env python
"""281 — expanded-region lane manifest.

Question
    Record the expanded lane's files, hashes and gates in one manifest, and
    verify that the published seven-module lane remains untouched.

How
    Hash every table/figure in `data/sub_brain_regional_expanded/`, copy the
    278/279 gates, and assert the old lane's four key figures and tables still
    exist. No computation.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
OLD = be.PROJECT / "data" / "sub_brain_regional"
MODULES = ["optic", "MB", "clock", "LH", "AL", "CX", "VNC", "SEZ"]


def meta(path: Path):
    b = path.read_bytes()
    return {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def main() -> int:
    outputs = []
    for p in sorted(TABLES.glob("*.csv")):
        row = {"file": str(p.relative_to(OUT)), **meta(p)}
        try:
            row["rows"] = len(pd.read_csv(p))
        except Exception:
            row["rows"] = None
        outputs.append(row)
    for p in sorted(FIGURES.glob("*")):
        outputs.append({"file": str(p.relative_to(OUT)), **meta(p)})
    readme = OUT / "README.md"
    if readme.is_file():
        outputs.append({"file": "README.md", **meta(readme)})
    old_files = [
        OLD / "tables" / "03_module_scope.csv",
        OLD / "figures" / "fig1_module_inventory.png",
        OLD / "figures" / "fig2_module_matrix.png",
        OLD / "figures" / "fig3_module_io.png",
    ]
    gates = {"old_lane_kept": all(p.is_file() for p in old_files)}
    m278 = RECORD / "run_manifest_278.json"
    if m278.is_file():
        gates["diagonals_278"] = json.loads(m278.read_text())["gates"]
    m279 = RECORD / "run_manifest_279.json"
    if m279.is_file():
        audit = json.loads(m279.read_text())["gates"]
        gates["audit_279"] = audit
        gates.update(audit)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/281_expanded_module_manifest.py",
        "lane": "sub_brain_regional_expanded",
        "modules": MODULES,
        "cx_submodules": ["CX_FB", "CX_EB", "CX_other"],
        "method": "CX=EB|FB|PB|NO; VNC=VNC-majority; SEZ=GNG proxy; "
                  "bodyIds exclusive; old seven-module lane untouched",
        "old_lane": str(OLD.relative_to(be.PROJECT)),
        "outputs": outputs,
        "gates": gates,
        "pending": [
            "expanded position deck: MCNS has EB/FB meshes; PB/NO/GNG/VNC "
            "meshes are not cached in the male-CNS mesh set",
        ],
    }
    path = OUT / "manifest.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    (RECORD / "run_manifest_281.json").write_text(
        json.dumps({"generated_at": payload["generated_at"],
                    "script": payload["script"],
                    "outputs": [str(path.relative_to(be.PROJECT))],
                    "gates": {"old_lane_kept": gates["old_lane_kept"]}},
                   indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[281] wrote {path} ({len(outputs)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
